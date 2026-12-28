"""Regression checks for this editable project and a fresh Bambu Studio slice."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from math import hypot, pi
from pathlib import Path
import re
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw

from build import PROCESS, PROJECT, STUDIO, models
from catalog import catalog, SPEEDS, FLOWS
from geometry import center, LABEL_OFFSET, parts, validate


@dataclass(frozen=True, slots=True)
class Move:
    layer: int
    role: str
    speed: float
    width: float
    x0: float
    y0: float
    x: float
    y: float
    length: float
    extrusion: float


def moves(path):
    """Read model XY moves only. Stock Studio uses relative E and linear extrusion."""
    x = y = feed = width = layer = 0
    role = None
    words = re.compile(r"([XYEF])(-?[.\d]+)")
    with path.open(encoding="utf-8") as gcode:
        for line in gcode:
            if line.startswith("; Z_HEIGHT:"):
                layer = round(float(line.split()[-1])*5)
            elif line.startswith("; FEATURE:"):
                role = line.partition(":")[2].strip()
            elif line.startswith("; LINE_WIDTH:"):
                width = float(line.split()[-1])
            elif layer and line.startswith(("G0 ", "G1 ")):
                params = {k: float(v) for k, v in words.findall(line.partition(";")[0])}
                feed = params.get("F", feed)
                a, b = x, y
                x, y = params.get("X", x), params.get("Y", y)
                distance = hypot(a-x, b-y)
                if distance and role and role != "Custom":
                    yield Move(layer, role, feed/60, width, a, b, x, y, distance, params.get("E", 0))


def structural():
    with ZipFile(PROJECT) as z:
        assert not any(p.endswith(".gcode") for p in z.namelist())
        preset = json.loads(z.read("Metadata/project_settings.config"))
        assert preset["printer_settings_id"] == "Bambu Lab H3C 0.4 nozzle"
        assert preset["layer_height"] == preset["initial_layer_print_height"] == "0.2"
        assert all(preset[k] == v for k, v in PROCESS.items())
        assert preset["enable_arc_fitting"] == "0" and preset["use_relative_e_distances"] == "1"
        items = list(parts())
        validate(items)
        model, config = models(items, preset["version"])
        assert z.read("3D/3dmodel.model") == model, "Rebuild the project after editing the geometry"
        assert z.read("Metadata/model_settings.config") == config, "Stale part settings"
        assert len(ET.fromstring(config).findall("plate/model_instance")) == 1
    matrix = [(s.settings["ironing_speed"], s.settings["ironing_flow"])
              for s in catalog() if s.family == "IT"]
    assert matrix == [(v, f"{f}%") for f in FLOWS for v in SPEEDS]
    assert len(FLOWS) == len(SPEEDS) == 4 and min(SPEEDS) == 25 and max(SPEEDS) == 45
    return float(preset["filament_flow_ratio"][0]) / (pi*(float(preset["filament_diameter"][0])/2)**2)


def slice_project(studio, work, source=PROJECT):
    (work/"data").mkdir()
    cmd = [studio.resolve(), "--datadir", work/"data", "--outputdir", work,
           "--arrange", "0", "--orient", "0", "--slice", "0", "--export-3mf", "saved.3mf", source]
    run = subprocess.run(cmd, cwd=work, text=True, capture_output=True, timeout=180)
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    if "T65535" in run.stdout + run.stderr:
        print("Studio reports T65535 in the stock H3C end macro (also seen on the stock probe).")
    result = json.loads((work/"result.json").read_bytes())
    plate, = result["sliced_plates"]
    assert result["return_code"] == 0 and not plate["warning_message"], result
    assert len(plate["objects"]) == 1 and plate["filament_change_times"] == 0
    path = work/"plate_1.gcode"
    print(*path.read_text().splitlines()[1:7], sep="\n")
    print(f"Estimated travel time {plate['feature_type_times']['Travel']:.1f} s")
    return path


def per_mm(paths):
    return sum(p.extrusion for p in paths) / sum(p.length for p in paths)


def check_first_layer(paths):
    """Rasterize nominal bead widths as a connectivity check, not an adhesion model."""
    scale = 12
    mask = Image.new("L", (330*scale, 320*scale))
    draw = ImageDraw.Draw(mask)
    for p in paths:
        if p.layer != 1 or p.extrusion <= 0:
            continue
        points = [(round(u*scale), round(v*scale)) for u, v in ((p.x0, p.y0), (p.x, p.y))]
        width = round(p.width*scale)
        draw.line(points, fill=255, width=width)
        r = (width-1)/2
        for x, y in points:
            draw.ellipse((x-r, y-r, x+r, y+r), fill=255)
    # Flood from the middle of a label rail, then look for unreached first-layer material.
    x, y = center(next(s for s in catalog() if s.code == "EF3"))
    seed = (round(x*scale), round((y-LABEL_OFFSET)*scale))
    assert mask.getpixel(seed) == 255
    ImageDraw.floodfill(mask, seed, 80)
    assert mask.histogram()[255] == 0, "Disconnected layer-one paths at nominal width"
    print("First-layer extrusion footprint connected at 12 pixels/mm.")


def check_paths(path, factor):
    all_moves = list(moves(path))
    assert max(p.layer for p in all_moves) == 10
    check_first_layer(all_moves)
    series = defaultdict(list)
    for s in catalog():
        x, y = center(s)
        half = 6 if s.bank == 1 else 8
        nearby = [p for p in all_moves if abs((p.x0+p.x)/2-x) < half+.01
                  and abs((p.y0+p.y)/2-y) < 5.22]
        def at(layer, role):
            return [p for p in nearby if p.layer == layer and p.role == role and p.extrusion > 0]

        # Check every code has actual raised lettering in the rail, and material
        # on the first and last layers of its swatch.
        assert any(p.layer == 5 and abs(p.x-x) < 6 and abs(p.y-y+LABEL_OFFSET) < 1.8
                   and p.extrusion > 0 for p in all_moves), s.code
        assert at(1, "Outer wall") and at(s.layers, "Outer wall"), s.code
        st, f = s.settings, s.family
        iron = at(s.layers, "Ironing")
        assert bool(iron) == ("ironing_type" in st), s.code
        if iron:
            height = .2*float(st["ironing_flow"].rstrip("%"))/100
            assert abs(per_mm(iron)/(factor*height*st["ironing_spacing"]) - 1) < .005, s.code
            assert abs(median(p.speed for p in iron)-st["ironing_speed"]) < .01, s.code
            if f == "IS":
                series["IS path (mm)"].append(sum(p.length for p in iron))
        if f in ("SI", "SS", "SP"):
            face = at(s.layers, "Internal solid infill")
            assert face and not at(s.layers, "Top surface"), s.code
        elif f in ("BF", "BS"):
            face = at(8, "Bridge")
            assert any(abs(p.x-p.x0) >= 10 for p in face), s.code
            series[f].append(per_mm(face) if f == "BF" else median(p.speed for p in face))
        elif f in ("FL", "BP"):
            face = at(1, "Bottom surface")
        elif f == "DT":
            continue
        else:
            face = at(s.layers, "Top surface")
        assert face, s.code
        if f in ("FL", "TF"):
            # Flat bead cross-section is a rectangle with two semicircular ends.
            measured = median(p.extrusion/p.length/(factor*.2*(p.width-.2*(1-pi/4)))
                              for p in face if p.length > 4)
            expected = st["initial_layer_flow_ratio"] if f == "FL" else float(
                st["top_solid_infill_flow_ratio"].split(",")[0])
            assert abs(measured-expected) < .003, (s.code, measured, expected)
            series[f].append(measured)
        if f in ("SS", "TS", "BS", "BF"):
            key = {"SS": "internal_solid_infill_speed", "TS": "top_surface_speed"}.get(f, "bridge_speed")
            assert abs(median(p.speed for p in face)-float(st[key].split(",")[0])) < .01, s.code
        if f in ("SI", "TW"):
            key = "internal_solid_infill_line_width" if f == "SI" else "top_surface_line_width"
            assert abs(median(p.width for p in face)-st[key]) < .02, s.code
        if f == "EF":
            reach = max(p.x-x for p in at(1, "Outer wall"))
            assert abs(reach - (6-.25-s.inset)) < .01, (s.code, reach)
        if f == "ML":
            series[f].append(max(p.x-x for p in nearby if p.role == "Top surface"
                                 and p.layer == s.layers and p.extrusion == 0 and p.length < 2))
        if f == "OL":
            for layer, role in [(1, "Bottom surface"), (s.layers, "Top surface")]:
                series[role].append(max(max(p.y, p.y0)-y for p in at(layer, role) if p.length > 5))
        if f == "IB":
            assert at(7, "Bridge"), s.code
            series[f].append(sum(p.length for p in at(4, "Sparse infill")))
        if f == "TL":
            n = st["top_shell_layers"]
            assert at(s.layers-n, "Sparse infill") and (n == 1 or at(s.layers-n+1, "Bridge")), s.code
    for key, values in series.items():
        trend = -1 if key == "IS path (mm)" else 1
        assert all(trend*a < trend*b for a, b in zip(values, values[1:])), (key, values)
        print(key, *[round(v, 4) for v in values])
    print("Sliced settings and coverage passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", type=Path, default=STUDIO)
    parser.add_argument("--geometry-only", action="store_true")
    args = parser.parse_args()
    factor = structural()
    if not args.geometry_only:
        with TemporaryDirectory() as temp:
            work = Path(temp)
            check_paths(slice_project(args.studio, work), factor)
            # Studio reserializes numbers on save. Check its saved project again
            # without cached toolpaths to catch precision loss and merged regions.
            saved = work / "reopened.3mf"
            with ZipFile(work/"saved.3mf") as src, ZipFile(saved, "w") as dst:
                for file in src.namelist():
                    if ".gcode" not in file and "slice_info" not in file:
                        dst.writestr(file, src.read(file))
            print("Re-slicing after Studio serialization")
            second = work / "second"
            second.mkdir()
            check_paths(slice_project(args.studio, second, saved), factor)
