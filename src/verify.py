"""Regression checks for both editable projects and a fresh Bambu Studio slice of each."""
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

from build import SHEETS, STUDIO, models, nozzle_changes
from catalog import catalog, SPEEDS, FLOWS
import filament
from geometry import RAIL_H, TICK, center, head, rail, validate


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
    accel: float


def moves(path):
    """Read model XY moves only. Stock Studio uses relative E and linear extrusion."""
    x = y = feed = width = layer = accel = 0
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
            elif line.startswith("M204 S"):
                accel = float(line[6:].split()[0])
            elif layer and line.startswith(("G0 ", "G1 ")):
                params = {k: float(v) for k, v in words.findall(line.partition(";")[0])}
                feed = params.get("F", feed)
                a, b = x, y
                x, y = params.get("X", x), params.get("Y", y)
                distance = hypot(a-x, b-y)
                if distance and role and role != "Custom":
                    yield Move(layer, role, feed/60, width, a, b, x, y, distance, params.get("E", 0), accel)


def structural(sheet):
    with ZipFile(sheet.project) as z:
        assert not any(p.endswith(".gcode") for p in z.namelist())
        preset = json.loads(z.read("Metadata/project_settings.config"))
        assert preset["printer_settings_id"] == "Bambu Lab H3C 0.4 nozzle"
        assert preset["layer_height"] == preset["initial_layer_print_height"] == "0.2"
        assert preset["filament_settings_id"] == [sheet.preset]
        assert all(preset[k] == v for k, v in (sheet.process | sheet.filament).items())
        assert preset["enable_arc_fitting"] == "0" and preset["use_relative_e_distances"] == "1"
        items = list(sheet.parts())
        validate(items)
        model, config = models(items, preset["version"], sheet.title)
        assert z.read("3D/3dmodel.model") == model, "Rebuild the project after editing the geometry"
        assert z.read("Metadata/model_settings.config") == config, "Stale part settings"
        assert len(ET.fromstring(config).findall("plate/model_instance")) == 1
        steps = "Metadata/custom_gcode_per_layer.xml"
        assert (z.read(steps) if steps in z.namelist() else None) == (
            nozzle_changes(sheet.temperatures) if sheet.temperatures else None), "Stale nozzle temperatures"
    return float(preset["filament_flow_ratio"][0]) / (pi*(float(preset["filament_diameter"][0])/2)**2)


def check_matrix():
    matrix = [(s.settings["ironing_speed"], s.settings["ironing_flow"])
              for s in catalog() if s.family == "IT"]
    assert matrix == [(v, f"{f}%") for f in FLOWS for v in SPEEDS]
    assert len(FLOWS) == len(SPEEDS) == 4 and min(SPEEDS) == 25 and max(SPEEDS) == 45


def slice_project(studio, work, source):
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


def seconds(paths):
    """Time when each pass starts and ends at rest."""
    return sum(p.length/p.speed + p.speed/p.accel if p.length > p.speed**2/p.accel
               else 2*(p.length/p.accel)**.5 for p in paths)


def reached(paths):
    """Mean speed over whole passes. Short pads never see fast commands."""
    return sum(p.length for p in paths) / seconds(paths)


def bead(p):
    """Flat bead cross-section: a rectangle with two semicircular ends."""
    return .2*(p.width-.2*(1-pi/4))


def strokes(paths, x, y):
    """Offsets of the diagonal sparse infill lines from a pad's center."""
    offsets = []
    for p in paths:
        dx, dy = p.x-p.x0, p.y-p.y0
        if p.length > 3 and abs(abs(dx)-abs(dy)) < .02:
            offsets.append((p.x0+p.x)/2-x - (1 if dx*dy > 0 else -1)*((p.y0+p.y)/2-y))
    return sorted(offsets)


def gap(p, x, y):
    """Distance from a point to the edge of an extruded line."""
    t = ((x-p.x0)*(p.x-p.x0) + (y-p.y0)*(p.y-p.y0)) / p.length**2
    t = min(1, max(0, t))
    return hypot(p.x0+t*(p.x-p.x0)-x, p.y0+t*(p.y-p.y0)-y) - p.width/2


def spans(paths, x, y, half=5.5):
    """Widths of the printed runs along a horizontal line centered on a point."""
    row = [p for p in paths if min(p.y0, p.y) < y+.6 and max(p.y0, p.y) > y-.6
           and min(p.x0, p.x) < x+half+.6 and max(p.x0, p.x) > x-half-.6]
    runs, step = [0], .05
    for i in range(round(2*half/step)+1):
        if any(gap(p, x-half+i*step, y) < 0 for p in row):
            runs[-1] += step
        elif runs[-1]:
            runs.append(0)
    return [w for w in runs if w]


def count_ticks(paths, x, y, half=5.5):
    """Read a tick mark back from its printed ends. One wide end counts as 5."""
    seen = spans(paths, x, y, half)
    assert all(.6 < w < 1.3 or 4.5 < w < 5.5 for w in seen), seen
    return sum(5 if w > 4.5 else 1 for w in seen)


def check_open(paths, x, y):
    """The middle of a row shape is a hole with a printed rim."""
    rim = min(gap(p, x, y) for p in paths)
    assert .4 < rim < 1.6, (x, y, rim)


def check_first_layer(paths, x, y):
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
        for u, v in points:
            draw.ellipse((u-r, v-r, u+r, v+r), fill=255)
    # Flood from a point on a rail, then look for unreached first-layer material.
    seed = (round(x*scale), round(y*scale))
    assert mask.getpixel(seed) == 255
    ImageDraw.floodfill(mask, seed, 80)
    assert mask.histogram()[255] == 0, "Disconnected layer-one paths at nominal width"
    print("First-layer extrusion footprint connected at 12 pixels/mm.")


def check_quality(path, factor):
    all_moves = list(moves(path))
    assert max(p.layer for p in all_moves) == 10
    reference = next(s for s in catalog() if s.code == "EF3")
    check_first_layer(all_moves, center(reference)[0], rail(reference))
    series, plastic, below = defaultdict(list), {}, {}
    faces = {n: [p for p in all_moves if p.layer == n and p.extrusion > 0] for n in (1, 3)}
    for s in catalog():
        x, y = center(s)
        half = 18 if s.span == 2 else 6 if s.bank == 1 else 8
        nearby = [p for p in all_moves if abs((p.x0+p.x)/2-x) < half+.01
                  and abs((p.y0+p.y)/2-y) < 5.22]
        def at(layer, role):
            return [p for p in nearby if p.layer == layer and p.role == role and p.extrusion > 0]

        # Read the marks back from both faces of the frame: an open shape with a printed rim
        # at the start of the row, and the right number of separate tick ends below the pad.
        for layer, printed in faces.items():
            if s.col == 0:
                check_open(printed, *head(s))
            seen = count_ticks(printed, x, rail(s)-RAIL_H/2-TICK[1]+.25)
            assert seen == s.mark, (s.code, layer, seen)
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
            if f == "BF":
                plastic[st["bridge_flow"]] = sum(p.extrusion for p in face)
        elif f in ("FL", "BP"):
            face = at(1, "Bottom surface")
        elif f == "DT":
            continue
        else:
            face = at(s.layers, "Top surface")
        assert face, s.code
        if f in ("FL", "TF"):
            measured = median(p.extrusion/p.length/(factor*bead(p)) for p in face if p.length > 4)
            expected = st["initial_layer_flow_ratio"] if f == "FL" else float(
                st["top_solid_infill_flow_ratio"].split(",")[0])
            assert abs(measured-expected) < .003, (s.code, measured, expected)
            series[f].append(measured)
        if f in ("SS", "TS", "BS", "BF"):
            key = {"SS": "internal_solid_infill_speed", "TS": "top_surface_speed"}.get(f, "bridge_speed")
            assert abs(median(p.speed for p in face)-float(st[key].split(",")[0])) < .01, s.code
            if f != "BF":
                series[f"{f} mm/s reached"].append(reached(face))
        if f in ("IT", "IS", "IP", "TF", "TW", "TP", "ML"):
            mine = strokes(at(2, "Sparse infill"), x, y)
            code, first = below.setdefault(s.bank, (s.code, mine))
            assert len(mine) == len(first) and all(abs(a-b) < .05 for a, b in zip(mine, first)), (
                f"{s.code} and {code} sit on different infill", mine, first)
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
        step = 1.1 if "reached" in key else 1
        assert all(trend*a*step < trend*b for a, b in zip(values, values[1:])), (key, values)
        print(key, *[round(v, 4) for v in values])
    # Below 1.00x Studio packs finer strands at the same plastic. Above it, plastic follows the ratio.
    for flow, used in plastic.items():
        assert abs(used/plastic[1]-max(1, flow)) < .02, ("BF", flow, used/plastic[1])
    assert len({round(used/plastic[1], 1) for used in plastic.values()}) >= 3, "BF pads get the same plastic"
    print("BF plastic", *[f"{flow:g}x:{used/plastic[1]:.0%}" for flow, used in plastic.items()])
    print("Sliced settings and coverage passed.")


def nozzle_temperatures(path):
    """Nozzle commands after the start sequence, by the layer they open. None may come mid-layer."""
    layer, printing, found = 0, False, {}
    with path.open(encoding="utf-8") as gcode:
        for line in gcode:
            if line.startswith("; Z_HEIGHT:"):
                layer, printing = round(float(line.split()[-1])*5), False
            elif re.match(r"G1 [XY].* E\.?\d", line):
                printing = True
            elif layer and (command := re.match(r"M10[49]\b.* S(\d+)", line)) and command[1] != "0":
                assert not printing and layer not in found, line
                found[layer] = int(command[1])
    return found


def check_filament(path, factor):
    f = filament
    every = list(moves(path))
    assert max(p.layer for p in every) == f.height(0) == 12
    check_first_layer(every, 165, f.front(0)-f.EDGE/2)
    assert nozzle_temperatures(path) == f.steps(), "Nozzle temperature steps are missing or misplaced"
    print("Nozzle", *[f"layer {n}: {t} °C" for n, t in f.steps().items()])
    faces = {n: [p for p in every if p.layer == n and p.extrusion > 0] for n in (1, 3)}
    for row in range(6):
        for x in (f.LEFT+f.UPRIGHT/2, f.RIGHT-f.UPRIGHT/2):
            for printed in faces.values():
                check_open(printed, x, f.front(row)+f.DEPTH/2)

    when = {p: i for i, p in enumerate(every)}
    fast, ratios, jumps, flows, turns = set(), [], [], defaultdict(list), defaultdict(list)
    for c in f.cells():
        top, x, y = f.height(c.row), c.x+c.width/2, f.front(c.row)
        inside = [p for p in every if c.x < (p.x0+p.x)/2 < c.x+c.width
                  and y-f.EDGE-.3 < (p.y0+p.y)/2 < y+f.DEPTH]
        def at(layer, role):
            return [p for p in inside if p.layer == layer and p.role == role and p.extrusion > 0]

        if c.mark:
            for layer, printed in faces.items():
                seen = count_ticks(printed, x, y-f.EDGE-f.TICK[1]+.25, 8)
                assert seen == c.mark, (c, layer, seen)
        if c.kind == "flow":
            for layer in (top-1, top):
                fill = at(layer, "Sparse infill")
                fast.update(fill)
                flow = sum(p.extrusion for p in fill)/factor/seconds(fill)
                assert abs(flow/c.value-1) < .02, (c, layer, flow)
                assert seconds(fill) > 3, "Too short to load the hotend"
                assert all(abs(p.y-p.y0) < .02 for p in fill if p.length > 2), "Lines must run lengthwise"
                turns[layer] += [when[fill[0]], when[fill[-1]]]
            flows[c.row].append(flow)
            assert at(top-2, "Bridge") and not at(top-3, "Bridge"), "Every patch needs the same closed deck"
        elif c.kind == "ratio":
            for layer, role in ((top-1, "Internal solid infill"), (top, "Top surface")):
                measured = median(p.extrusion/p.length/(factor*bead(p)) for p in at(layer, role) if p.length > .5)
                assert abs(measured*f.STOCK_RATIO-c.value) < .003, (c, role, measured)
            ratios.append(measured*f.STOCK_RATIO)
        elif c.kind == "strings":
            # Both last layers are separate stubs. The nozzle has to cross every gap in the open.
            starts, length = f.stubs(c)
            for layer in (top-1, top):
                own = [p for p in inside if p.layer == layer]
                for start in starts:
                    seen = spans([p for p in own if p.extrusion > 0], x, start+length/2, f.COMB/2+1)
                    assert len(seen) == f.TEETH and max(seen) < 1, (c, layer, seen)
                for a, b in zip(f.teeth(c), f.teeth(c)[1:]):
                    crossings = [p for p in own if p.extrusion == 0 and abs(p.x-p.x0) > f.TOOTH_PITCH/2
                                 and min(p.x0, p.x) < (a+b)/2 < max(p.x0, p.x)
                                 and starts[0]+1 < p.y0+(p.y-p.y0)*((a+b)/2-p.x0)/(p.x-p.x0) < y+f.DEPTH]
                    jumps.append(len(crossings))
                    assert len(crossings) >= 2, (c, layer, a, len(crossings))
        else:
            strands = [p for p in at(top, "Bridge") if abs(p.x-p.x0) > f.SPAN]
            assert len(strands) > 9 and {p.speed for p in strands} == {50}, (c, len(strands))
            assert not any(p.extrusion > 0 and p.layer < top and abs((p.x0+p.x)/2-x) < f.SPAN/2-.5
                           and (p.y0+p.y)/2 > y+f.RAIL-f.EDGE+.3 for p in inside), (c, "Filled below the bridge")
    assert all(t == sorted(t) for t in turns.values()), "Patches must print one by one, slow to fast"
    for row, reached_flows in flows.items():
        layer = f.height(row)-1
        settle = seconds([p for p in every if p.layer == layer])
        assert settle > 20, (row, settle)
        print(f"{[*f.TEMPERATURES][row]} °C averages", *[f"{v:.1f}" for v in reached_flows],
              f"mm³/s in the visible layer, {settle:.0f} s or more after the temperature change")
    print("Flow ratio tiles", *[f"{v:.3f}" for v in ratios])
    print(f"The nozzle jumps {sum(jumps)/len(f.TEMPERATURES):.0f} open gaps per temperature.")
    other = max(p.extrusion/factor/p.length*p.speed for p in every if p.extrusion > 0 and p not in fast)
    assert other < f.SAFE_FLOW*1.01, other
    print(f"Everything else stays at or below {other:.1f} mm³/s.")


CHECKS = {"quality": check_quality, "filament": check_filament}


def main(name, studio, geometry_only):
    print(f"--- {SHEETS[name].title}")
    factor = structural(SHEETS[name])
    if name == "quality":
        check_matrix()
    if geometry_only:
        return
    with TemporaryDirectory() as temp:
        work = Path(temp)
        CHECKS[name](slice_project(studio, work, SHEETS[name].project), factor)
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
        CHECKS[name](slice_project(studio, second, saved), factor)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", type=Path, default=STUDIO)
    parser.add_argument("--geometry-only", action="store_true")
    parser.add_argument("--sheet", choices=SHEETS, help="Check one sheet instead of both")
    args = parser.parse_args()
    for name in [args.sheet] if args.sheet else SHEETS:
        main(name, args.studio, args.geometry_only)
