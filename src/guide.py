"""Compile the offline guides, printable worksheets and CSV from the models."""
import argparse
import csv
import json
from pathlib import Path
import re

from manifold3d import Manifold, OpType

from catalog import catalog
import filament
from geometry import DEPTH, box, carrier, center, union, width

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "print/H3C-guide.html"
PDF = ROOT / "output/pdf/H3C-map.pdf"
FILAMENT_GUIDE = ROOT / "print/H3C-filament-guide.html"
FILAMENT_PDF = ROOT / "output/pdf/H3C-filament-map.pdf"


def path(section, left, top):
    """SVG outline in mm from the top left corner."""
    return "".join("M" + "L".join(f"{x-left:.2f} {top-y:.2f}" for x, y in ring) + "Z"
                   for ring in section.to_polygons())


def drawing(samples):
    """The printed frame with its marks and the swatch positions, in mm from the top left corner."""
    frame = carrier(samples).slice(.1)
    left, bottom, right, _ = frame.bounds()
    top = center(samples[0])[1] + DEPTH/2

    def place(s):
        x, y = center(s)
        return dict(x=round(x-width(s)/2-left, 2), y=round(top-y-DEPTH/2, 2), w=width(s), h=DEPTH)

    return (dict(w=round(right-left, 2), h=round(top-bottom, 2), outline=path(frame, left, top)),
            [vars(s) | place(s) for s in samples])


def filament_drawing():
    """The silhouette of the filament sheet, its three tests and everything you can pick on it."""
    f, headroom = filament, 7
    shape = Manifold.batch_boolean([m for _, _, m in f.parts()], OpType.Add).project()
    left, bottom, right, top = shape.bounds()
    top += headroom
    picks, icons = [], [*f.TEMPERATURES.values(), "flat bar"]
    for c in f.cells():
        if c.kind == "bridge":
            continue  # One pick covers the comb and the bridge.
        kind, wide, extra = c.kind, c.width, {}
        t = [*f.TEMPERATURES, None][c.row]
        if kind == "strings":
            kind, wide, label = "temperature", f.COMB+2+f.BRIDGE, f"{t} °C"
        elif kind == "flow":
            label, extra = f"{c.value} mm³/s", dict(enter=f"{f.limit(c.value):g}")
        else:
            label = f"{c.value:.2f}"
        picks.append(dict(kind=kind, temperature=t, value=c.value, label=label, icon=icons[c.row], mark=c.mark,
                          x=round(c.x-left, 2), y=round(top-f.front(c.row)-f.DEPTH, 2), w=wide, h=f.DEPTH, **extra))
    first = {kind: next(p for p in picks if p["kind"] == kind) for kind in ("temperature", "flow", "ratio")}
    heads = [dict(kind=kind, text=text, x=first[kind]["x"], y=0, w=60, h=headroom-1)
             for kind, text in (("temperature", "Temperature"), ("flow", "Maximum flow, slow to fast"))]
    heads.append(dict(kind="ratio", text="Flow ratio", x=round(first["ratio"]["x"]-28, 2), y=first["ratio"]["y"],
                      w=26, h=f.DEPTH))
    spans = union([box(f.SPAN, f.STRIP, c.x+c.width/2, f.front(c.row)-f.EDGE+f.RAIL+f.STRIP/2)
                   for c in f.cells() if c.kind == "bridge"])
    return (dict(w=round(right-left, 2), h=round(top-bottom, 2), outline=path(shape, left, top),
                 spans=path(spans, left, top), heads=heads), picks)


def fill(template, target, slots):
    page = Path(__file__).with_name(template).read_text(encoding="utf-8")
    target.parent.mkdir(exist_ok=True)
    for slot, value in slots.items():
        data = json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        page = page.replace(f"/*{slot}*/", data)
    target.write_text(page, encoding="utf-8")


def generate():
    fill("guide.html", GUIDE, dict(zip(("PLATE", "CATALOG"), drawing(catalog()))))
    fill("filament.html", FILAMENT_GUIDE, dict(zip(("PLATE", "CELLS"), filament_drawing())))
    with GUIDE.with_name("H3C-values.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Code", "Test", "Setting", "Value", "Inspect", "Row shape", "Ticks", "Row", "Column",
                    "Height (mm)", "Notes", "Bambu part overrides (JSON)"])
        for s in catalog():
            w.writerow([s.code, s.title, s.key, s.value, s.side, s.icon, s.mark, s.row+1,
                        (1, 5, 10)[s.bank] + s.col, s.layers/5, s.note,
                        json.dumps(s.settings, sort_keys=True)])


def worksheets(browser):
    from playwright.sync_api import sync_playwright

    PDF.parent.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=browser)
        for guide, target, cell, count in ((GUIDE, PDF, ".spot", len(catalog())),
                                           (FILAMENT_GUIDE, FILAMENT_PDF, ".cell", 42)):
            page = chrome.new_page()
            page.goto(guide.as_uri())
            assert page.locator(cell).count() == count
            pdf = page.pdf(prefer_css_page_size=True, print_background=True)
            assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1, "The worksheet spills onto a second page"
            target.write_bytes(pdf)
        chrome.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="Also render the A4 maps with Playwright")
    parser.add_argument("--browser", help="Optional Chromium executable")
    args = parser.parse_args()
    generate()
    if args.pdf:
        worksheets(args.browser)
