"""The second calibration sheet: finer steps, longer lines and repeats for what the first sheet left open.

    uv run --locked --python 3.13 python src/v2.py

This writes print/H3C-V2.3mf and print/H3C-V2-guide.html. It does not touch the files of the first sheet.
"""
from dataclasses import dataclass, field
from math import pi
from pathlib import Path

from manifold3d import CrossSection as Section, Manifold, OpType

import build
from catalog import PATTERNS, ironing, vector
from geometry import FRAME, MARKS, RAIL_H as RAIL, box, union
import guide

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "print/H3C-V2.3mf"
GUIDE = ROOT / "print/H3C-V2-guide.html"

# Positions are mm from the sheet's top left corner, with y pointing down. Swatches stand on rails.
WIDTH, ORIGIN = 324, (3, 264)
LEFT, MID, RIGHT = 3, 132, 198  # Where the three columns start. A 3 mm upright stands before each one.
POST, GAP, DEPTH = 3, 3, 18
ROOM = 3.2  # Below each rail, for the row shapes and the numbers
HEAD = (5.4, 4.8)
BAR, SLIT = 1.6, .8  # Straight edge above the line-end swatches, and its distance from them
TIE = 1.2
FRAME_Z = .8
CORNER = .2*(1-pi/4)  # Lines overlap this much, so their spacing is that much less than their width.
# Grid infill repeats along X and Y after ROOF mm at 5%, and in a half and a third of it at 10% and 15%.
ROOF = (.45-CORNER)/.05*2*2**.5
STEP = RAIL + ROOM + DEPTH

# The top edge of each rail
BRIDGE = 10.4
TOP = BRIDGE + RAIL + ROOM + BAR + SLIT + DEPTH
GRID = [TOP + STEP*i for i in range(1, 6)]
MIDDLE = GRID[-1] - STEP
ROOFS = [MIDDLE - STEP - ROOF*i for i in (2, 1, 0)]
OVERLAP = GRID[-1] + STEP
BOTTOM = OVERLAP + STEP + BAR + SLIT + .2
STRIP = GRID[-1] - TOP - 2*RAIL - ROOM

DOT = Section.circle(.75, 24)
ICONS = {k: MARKS[k] for k in ("square", "diamond", "cross", "flat bar", "upright bar")} | {
    "triangle": MARKS["triangle up"], "x": MARKS["cross"].rotate(45),
    "two dots": DOT.translate((-1.2, 0)) + DOT.translate((1.2, 0)),
    "stacked dots": DOT.translate((0, -1.2)) + DOT.translate((0, 1.2)),
}
IDENTICAL = 0  # These swatches carry a triangle where the others have their number.

# Every swatch is solid, except under the roofs. Those get Studio's own grid infill.
PROCESS = {k: v for k, v in build.PROCESS.items() if not k.startswith("sparse")} | {
    "bottom_shell_layers": "2", "infill_direction": "90"}


@dataclass(frozen=True)
class Swatch:
    code: str
    value: str
    icon: str
    mark: int | None
    x: float  # Left edge
    y: float  # Rail that carries it
    w: float
    settings: dict = field(default_factory=dict)
    d: float = DEPTH
    layers: int = 5
    inset: float = 0

    @property
    def test(self):
        return self.code.rstrip("0123456789")

    @property
    def middle(self):
        return self.x + self.w/2


def fit(x, w, line):
    """Nudge a pad so that whole lines fill it.

    Studio lays Monotonic lines on one grid for the whole sheet. A pad that is out of step with the grid
    gets a filler strip along one side, and then identical swatches would not look alike.
    """
    step, edge = line - CORNER, .42 - CORNER/2
    count = round((w-2*edge)/step)
    w = count*step + 2*edge + .03
    half = count % 2/2
    return WIDTH/2 + (round((x+w/2-WIDTH/2)/step - half) + half)*step - w/2, w


def swatches():
    out = []

    def row(test, icon, x, y, w, variants, mark=1, pitch=None, line=None, **shape):
        """Place swatches from left to right and return where the next one can start."""
        pitch = pitch or w+GAP
        for i, (value, settings) in enumerate(variants):
            left, wide = fit(x+i*pitch, w, line) if line else (x+i*pitch, w)
            out.append(Swatch(f"{test}{1 + sum(s.test == test for s in out)}", value, icon, mark and mark+i,
                              round(left, 3), y, round(wide, 3), settings, **shape))
        return x + len(variants)*pitch

    def identical(x, y):
        return row("C", "", x, y, 12, [("Identical", {})], IDENTICAL, line=.42)

    def line_ends(icon, x, y, order):
        # Studio merges fills that differ only in this setting. A tiny speed step keeps them apart.
        n = sum(s.test == "ML" for s in out)
        row("ML", icon, x, y, 10.8, [
            (f"{v}%", dict(monotonic_travel_into_wall=f"{v}%", top_surface_line_width=.36,
                           top_surface_speed=vector(100 + (n+i)/1000))) for i, v in enumerate(order, 1)], line=.36)

    def first_layer(icon, x, y):
        return row("FL", icon, x, y, 10.2, [(f"{v:.2f}×", dict(initial_layer_flow_ratio=v))
                                            for v in (.98, 1, 1.02, 1.04, 1.06, 1.08, 1.1)], line=.42, layers=2)

    def overlaps(x, y, order):
        row("OL", "stacked dots", x, y, 8, [
            (f"{v}%", dict(solid, infill_direction=0, infill_wall_overlap=f"{v}%")) for v in order])

    left, mid, right = (v + GAP/2 for v in (LEFT, MID, RIGHT))
    solid = dict(top_shell_layers=0, bottom_shell_layers=5)  # Leaves the internal solid infill in view
    ends = (0, 25, 35, 45, 55, 65, 75, 90)
    steps = (0, 10, 20, 25, 30, 35, 40, 50, 60, 70)

    # The bridges stand on the top edge, where a camera can look through them.
    gap = (WIDTH-20-12*22)/13
    for i, (icon, flow) in enumerate(zip(("square", "diamond", "cross"), (.8, .9, 1))):
        row("BR", icon, 10+gap + 4*i*(22+gap), BRIDGE, 22, [
            (f"{flow:.2f}× · {v} mm/s", dict(bridge_flow=flow, bridge_speed=vector(v), bottom_shell_layers=7))
            for v in (10, 20, 30, 50)], pitch=22+gap, layers=10, d=BRIDGE)

    line_ends("square", identical(left, TOP), TOP, ends)
    row("TP", "square", identical(mid, TOP), TOP, 13,
        [(v, dict(top_surface_pattern=PATTERNS[v])) for v in ("Monotonic line", "Monotonic", "Concentric")], line=.42)
    first_layer("square", right, TOP)
    identical(WIDTH-POST-GAP/2-12, TOP)

    widths = zip(GRID, ("diamond", "cross", "flat bar", "upright bar", "two dots"), (.30, .33, .36, .39, .42))
    for i, (y, icon, w) in enumerate(widths):
        x = row("TF", icon, left+15, y, 15, [
            (f"{w:.2f} mm · {f:.2f}×", dict(top_surface_line_width=w, top_solid_infill_flow_ratio=vector(f),
                                            top_surface_speed=vector(100 + (20+5*i+j)/1000)))
            for j, f in enumerate((.95, 1, 1.05, 1.1, 1.15))], line=w)
        row("TW", icon, x, y, 18, [(f"{w:.2f} mm · 45°", dict(top_surface_line_width=w, infill_direction=45))], 6)
    identical(left, GRID[2])
    for i, (y, v) in enumerate(zip((GRID[0], GRID[1], GRID[3], GRID[4]), (150, 200, 250, 300)), 1):
        row("SS", "triangle", left, y, 12, [(f"{v} mm/s", dict(solid, internal_solid_infill_speed=vector(v)))], i)

    x = mid
    for mark, w in (1, .36), (4, .42):
        x = row("TS", "diamond", x, GRID[-1], 7.5, [
            (f"{w:.2f} mm · {v} mm/s", dict(top_surface_line_width=w, top_surface_speed=vector(v)))
            for v in (100, 200, 300)], mark, line=w, d=STRIP)

    # Where a pad sits on the infill grid decides which way Studio lays its first roof layer. Starting 6.3 mm in,
    # that is the same for all roofs in a row. Look at layer 6 in Studio's preview after moving anything.
    # Lines turn 90° with every layer, so the two-layer roof starts turned to keep the top lines in a row alike.
    # The 5% row is a mirror image of the other two.
    for icon, y, q in zip(("diamond", "cross", "flat bar"), ROOFS, (5, 10, 15)):
        turn = 135 if q == 5 else 45
        x = RIGHT + 6.3
        for mark, n in enumerate((0, 1, 2, 3, 5), 1):
            x = row("RF" if n else "RX", icon, x, y, ROOF-GAP, [
                (f"{q}% · {n} layer{'s'*(n > 1)}" if n else f"{q}% · open",
                 dict(sparse_infill_density=f"{q}%", bottom_shell_layers=1, top_shell_layers=n,
                      infill_direction=180-turn if n == 2 else turn))],
                mark, pitch=ROOF, d=ROOF-RAIL-ROOM, layers=5+n)
    identical(first_layer("upright bar", identical(right, MIDDLE), MIDDLE), MIDDLE)
    row("IR", "two dots", right, GRID[-1], 12.3, [
        (f"{v} mm/s · {s:.2f} mm", ironing(v, spacing=s)) for s in (.19, .27) for v in (45, 60, 80, 100)], line=.42)

    overlaps(identical(left, OVERLAP), OVERLAP, steps)
    out.append(Swatch("EF", "Light gauge", "", None, MID, OVERLAP, RIGHT-POST-MID))
    overlaps(right, OVERLAP, steps[::-1])

    line_ends("x", 13, BOTTOM, ends[::-1])
    identical(mid, BOTTOM)
    x = RIGHT-POST-GAP/2-2*13-10
    for i, v in enumerate((0, .1, .2), 1):
        x = row("EX", "cross", x, BOTTOM, 10, [(f"{v:.2f} mm", {})], i, layers=12, d=8, inset=v)
    identical(first_layer("x", right, BOTTOM), BOTTOM)
    return out


def at(shape, x, y):
    """Move a shape drawn around zero to its place on the bed."""
    return shape.translate((ORIGIN[0]+x, ORIGIN[1]-y))


def plate(x0, y0, x1, y1):
    return at(box(x1-x0, y1-y0), (x0+x1)/2, (y0+y1)/2)


def number(s):
    """The marks that hang below a swatch. One wide mark is 5 and the small ones add to it."""
    x, y, n = s.middle, s.y+RAIL, s.mark
    if n is None:
        return []
    if n == IDENTICAL:
        return [at(Section([(-1.9, 0), (0, -2.1), (1.9, 0)]), x, y)]
    if s.w < 9 and n > 5:  # Too narrow to put the small marks beside the wide one, so they hang from it.
        small = [x + (i-(n-6)/2)*1.85 for i in range(n-5)] if n < 10 else []
        return [plate(x-3.2, y, x+3.2, y + (1.2 if small else 2.6)), *(plate(v-.42, y, v+.42, y+2.4) for v in small)]
    marks = [5]*(n//5) + [.84]*(n % 5)
    size = sum(marks) + 1.36*(len(marks)-1)
    x -= size/2
    for start in (MID, RIGHT):  # Move aside if an upright would hide a mark.
        if x < start+1 and x+size > start-POST-1:
            x = start+1
    out = []
    for w in marks:
        out.append(plate(x, y, x+w, y+1.4))
        x += w+1.36
    return out


def gauge():
    """Two slots that narrow from 0.70 to 0.10 mm. The first layer alone closes one, the layers above it the other."""
    def slot(y, extra):
        a, b = .35+extra, .05+extra
        return Section([(-30, y-a), (30, y-b), (30, y+b), (-30, y+a)])
    # One hole every 10 mm. The wide one is where 0.15 mm of growth on each side closes a slot.
    scale = union([box(1.7 if i == 4 else .84, 1.6, 10*i-30, DEPTH/2) for i in range(7)])
    whole = box(RIGHT-POST-MID, DEPTH, 0, DEPTH/2) - scale
    upper, lower = 13.2, 4.8
    first = whole - slot(upper, 0) - slot(lower, .2)
    rest = whole - slot(upper, .2) - slot(lower, 0)
    return first.extrude(.2) + rest.extrude(.8).translate((0, 0, .2))


def pad(s):
    """A swatch around x = 0 that stands on y = 0."""
    h, w, d = s.layers/5, s.w, s.d
    whole = box(w, d, 0, d/2)
    if s.test == "BR":
        return whole.extrude(h) - box(16, d+1, 0, d/2).extrude(h-.6)
    if s.test == "EF":
        return gauge()
    if s.test == "EX":  # Studio only compensates whole objects, so the inset is part of the model.
        i = s.inset
        return box(w-2*i, d-i, 0, (d-i)/2).extrude(.2) + whole.extrude(h-.2).translate((0, 0, .2))
    if s.test == "TS":
        return whole.extrude(h)
    return (box(w-1.6, d-1.6, 0, d/2).offset(.8, quality=12) + box(w, d/2, 0, d/4)).extrude(h)


def tongue(s):
    """The frame laps under pads whose own wall settings would leave a seam."""
    width, places = (3, (-9.5, 9.5)) if s.test == "BR" else (s.w-2, (0,))
    return at(union([box(width, RAIL, x, RAIL/2) for x in places]), s.middle, s.y).extrude(.2).translate((0, 0, .2))


def ties(items):
    """One thin post near the middle of each long row, in a gap where it touches no number."""
    for x0, x1, rails in ((0, MID, (TOP, *GRID, OVERLAP)),
                          (RIGHT, WIDTH, (BRIDGE, TOP, *ROOFS, MIDDLE, GRID[-1], OVERLAP, BOTTOM))):
        for above, y in zip(rails, rails[1:]):
            row = sorted((s for s in items if s.y == y and x0 <= s.x < x1), key=lambda s: s.x)
            marks = [union(number(s)).bounds() for s in items if s.y == above and number(s)]
            gaps = [(a.x+a.w+b.x)/2 for a, b in zip(row, row[1:])]
            x = min((x for x in gaps if all(x+1.6 < m[0]-ORIGIN[0] or m[2]-ORIGIN[0] < x-1.6 for m in marks)),
                    key=lambda x: abs(x-(x0+x1)/2))
            yield plate(x-TIE/2, above, x+TIE/2, y)


def carrier(items):
    end = WIDTH-POST
    solid = [plate(0, y, WIDTH, y+RAIL) for y in (BRIDGE, TOP, GRID[-1], OVERLAP, BOTTOM)]
    solid += [plate(0, y, MID, y+RAIL) for y in GRID[:-1]]
    solid += [plate(RIGHT-POST, y, WIDTH, y+RAIL) for y in (*ROOFS, MIDDLE)]
    solid += [plate(x, BRIDGE, x+POST, BOTTOM+RAIL) for x in (0, MID-POST, RIGHT-POST, end)]
    solid.append(plate(MID, GRID[-1]-STRIP-RAIL, RIGHT-POST, GRID[-1]-STRIP))
    for above, y, stubs in (BRIDGE, TOP, (36.6, 61.7, 86.8)), (OVERLAP, BOTTOM, (40, 73, 106)):
        edge = y-DEPTH-SLIT
        solid += [plate(0, edge-BAR, MID, edge), *(plate(x-TIE/2, above, x+TIE/2, edge) for x in stubs)]
    solid += ties(items)
    # A hole for hanging in each corner. One is a diamond, so the sheet has only one way up.
    solid += [plate(x, y, x+10, y+BRIDGE) for x in (0, WIDTH-10) for y in (0, BOTTOM-10)]
    holes = [at(Section.circle(2.75, 48), x, y) for x, y in ((WIDTH-5, 5.2), (5, BOTTOM-5), (WIDTH-5, BOTTOM-5))]
    holes.append(at(box(4.4, 4.4).rotate(45), 5, 5.2))
    # Five smaller holes between them complete a 3 × 3 pattern for lining up photos.
    for x, y in ((130.5, BRIDGE), (2.7, GRID[2]), (129.3, GRID[2]), (WIDTH-2.7, ROOFS[2]), (130.5, BOTTOM)):
        solid.append(at(box(*HEAD), x, y+HEAD[1]/2))
        holes.append(at(Section.circle(1.8, 36), x, y+HEAD[1]/2))
    for s in items:
        solid += number(s)
        if s.mark == 1 or s.test == "SS":
            x = max(s.x-GAP/2 if s.x > 6 else 0, HEAD[0]/2)
            solid.append(at(box(*HEAD), x, s.y+HEAD[1]/2))
            holes.append(at(ICONS[s.icon], x, s.y+HEAD[1]/2))
    return (union(solid) - union(holes)).extrude(FRAME_Z)


def parts():
    items = swatches()
    laps = {s.code: tongue(s) for s in items if s.test in ("OL", "BR")}
    yield "H3C V2 | frame", FRAME | dict(bottom_shell_layers=4), \
        carrier(items) + Manifold.batch_boolean(list(laps.values()), OpType.Add)
    for s in items:
        body = pad(s).translate((ORIGIN[0]+s.middle, ORIGIN[1]-s.y, 0))
        yield f"{s.code} | {s.value}", s.settings, body-laps[s.code] if s.code in laps else body


def write_guide():
    """Fill the guide with outlines and positions from the model."""
    items = swatches()

    def cell(s):
        marks = union(number(s))
        x0, _, x1, _ = marks.bounds() if number(s) else (0, 0, 0, 0)
        return dict(code=s.code, test=s.test, value=s.value, icon=s.icon, mark=s.mark, wide=round(x1-x0, 2),
                    x=round(s.x, 2), y=round(s.y-s.d, 2), w=round(s.w, 2), h=round(s.d, 2),
                    number=guide.path(marks, (x0+x1)/2, ORIGIN[1]-s.y-RAIL))

    frame, light = carrier(items).slice(.1), next(s for s in items if s.test == "EF")
    left, bottom, right, top = frame.bounds()
    guide.fill("v2.html", GUIDE, dict(
        PLATE=dict(w=round(right-left, 2), h=round(top-bottom, 2), frame=guide.path(frame, *ORIGIN),
                   gauge=guide.path(at(gauge().slice(.1), light.middle, light.y), *ORIGIN),
                   icons={k: guide.path(v, 0, 0) for k, v in ICONS.items()}),
        SWATCHES=[cell(s) for s in items]))


if __name__ == "__main__":
    build.build(build.Sheet("H3C calibration V2", PROJECT, None, parts, PROCESS), destination=PROJECT)
    write_guide()
    print(GUIDE)
