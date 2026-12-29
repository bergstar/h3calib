"""The sheet to print first with an unknown PLA: nozzle temperature, maximum flow and flow ratio.

The nozzle temperature can only change between layers. So the rows end at different heights,
and the last two layers of each row are printed at that row's temperature. All coordinates
are bed mm.
"""
from dataclasses import dataclass
from math import pi, sqrt

from manifold3d import CrossSection as Section, Manifold, OpType

from catalog import vector
from geometry import MARKS, box, union

# Rows from the top. The hottest row is the lowest one and prints first.
TEMPERATURES = {200: "circle", 210: "square", 220: "diamond", 230: "cross", 240: "triangle up"}
FLOWS = (9, 12, 15, 18, 21, 24)  # mm³/s
RATIOS = (.92, .94, .96, .98, 1, 1.02, 1.04)
STOCK_RATIO = .98  # Studio multiplies the filament's flow ratio by a part's own.

LAYER = .2
DEPTH = 14
PATCH, TILE, GAP = 32, 24, 1.2
UPRIGHT, RAIL, EDGE = 6, 3, .84
TICK = (.84, 1.4)
TOOTH, TOOTH_PITCH, TEETH, NOTCH = .84, 3.6, 7, 2
PIER, SPAN, STRIP = 4, 14, 6
PITCH = DEPTH + EDGE + TICK[1] + 1.16
COMB, BRIDGE = 23, SPAN + 2*PIER
BLOCK = 6*PATCH + 5*GAP
TILES = 7*TILE + 6*GAP
LEFT = 165 - (2*UPRIGHT + COMB + BRIDGE + 6 + BLOCK)/2
RIGHT = 330 - LEFT
TOP = 160 + (5*PITCH + DEPTH)/2

LINE = .6  # Wide lines need less speed for the same flow.
ACCELERATION = 20000  # Stock sparse infill
SAFE_FLOW = 12  # Everything that is not a test stays at or below Studio's Generic PLA limit.

# Raise the filament's own limit, or Studio slows the fast patches down.
FILAMENT = {"filament_max_volumetric_speed": ["40", "40"]}
PROCESS = {
    "top_shell_layers": "0", "top_shell_thickness": "0",
    "bottom_shell_layers": "0", "bottom_shell_thickness": "0",
    "wall_generator": "arachne", "wall_loops": "1",
    "outer_wall_speed": ["120"]*3, "inner_wall_speed": ["140"]*3, "gap_infill_speed": ["120"]*3,
    "sparse_infill_speed": ["140"]*3, "internal_solid_infill_speed": ["135"]*3,
    "top_surface_speed": ["100"]*3,
    "sparse_infill_pattern": "zig-zag", "sparse_infill_density": "15%",
    "minimum_sparse_infill_area": "0", "detect_narrow_internal_solid_infill": "0",
    "elefant_foot_compensation": "0", "ironing_type": "no ironing",
    "brim_type": "no_brim", "skirt_loops": "0", "enable_support": "0",
    "enable_prime_tower": "0", "print_sequence": "by layer",
    "seam_position": "back",  # Loops end at the open end of each comb tooth, so strings hang in clear air
}
SOLID = dict(bottom_shell_layers=20)
# One closed layer over the sparse base, the same under every patch.
# Its thick strands carry a lot of plastic, so 90 mm/s is already 11.4 mm³/s.
DECK_SPEED = vector(90)
DECK = dict(minimum_sparse_infill_area=99999, bridge_speed=DECK_SPEED)


@dataclass(frozen=True)
class Cell:
    kind: str  # strings, bridge, flow or ratio
    row: int
    value: float
    x: float
    width: float
    mark: int = 0


def front(row):
    """The edge of a row that stands on its rail."""
    return TOP - DEPTH - row*PITCH


def height(row):
    """Layers in a row. The last two are the row's own, the one below them is the deck."""
    return 12 - 2*row if row < 5 else 8


def steps():
    """Nozzle temperature by the first layer that uses it."""
    return {height(row)-1: t for row, t in reversed(list(enumerate(TEMPERATURES)))}


def cells():
    comb = LEFT + UPRIGHT + 2
    block = RIGHT - UPRIGHT - BLOCK
    for row, t in enumerate(TEMPERATURES):
        yield Cell("strings", row, t, comb, COMB)
        yield Cell("bridge", row, t, comb+COMB+2, BRIDGE)
        for i, flow in enumerate(FLOWS):
            yield Cell("flow", row, flow, block + i*(PATCH+GAP), PATCH, i+1)
    for i, ratio in enumerate(RATIOS):
        yield Cell("ratio", 5, ratio, RIGHT-UPRIGHT-TILES + i*(TILE+GAP), TILE, i+1)


def speed(flow):
    """The speed at which a patch averages a flow, with every line starting and ending at rest."""
    bead = LAYER*(LINE - LAYER*(1-pi/4))
    run, turn = PATCH - 1.27, LINE - .02
    time = (run+turn)*bead/flow - 2*sqrt(turn/ACCELERATION)
    return round((time - sqrt(time**2 - 4*run/ACCELERATION))*ACCELERATION/2, 1)


def limit(flow):
    """The limit to enter in Studio when a patch is the last good one: 10% less, in half steps."""
    return int(flow*.9*2)/2


def ticks(mark, x, y):
    """Marks below a sample. A wide one counts as 5, so 7 is a wide one and two narrow ones."""
    widths = [5]*(mark//5) + [TICK[0]]*(mark%5)
    x -= (sum(widths) + 1.36*(len(widths)-1))/2
    out = []
    for w in widths:
        out.append(box(w, TICK[1], x+w/2, y-TICK[1]/2))
        x += w + 1.36
    return out


def slab(x, w, y, d, bottom, top):
    """A box from its left and front edges, with its height in layers."""
    return box(w, d, x+w/2, y+d/2).extrude((top-bottom)*LAYER).translate((0, 0, bottom*LAYER))


def stubs(cell):
    """Front edges and length of the two stubs on each comb tooth. Neither touches the rail."""
    start, end = front(cell.row) - EDGE + RAIL + NOTCH, front(cell.row) + DEPTH
    length = (end-start-NOTCH)/2
    return (start, end-length), length


def teeth(cell):
    """Middle of each comb tooth."""
    return [cell.x + cell.width/2 + (i-(TEETH-1)/2)*TOOTH_PITCH for i in range(TEETH)]


def comb(cell):
    """Teeth on a common spine. Each ends in two free stubs, so the nozzle has to jump between them."""
    y, top = front(cell.row) - EDGE, height(cell.row)
    starts, length = stubs(cell)
    solids = [slab(cell.x, COMB, y+RAIL/2, RAIL/2, 0, top-2)]
    for x in teeth(cell):
        solids.append(slab(x-TOOTH/2, TOOTH, y+RAIL-.1, DEPTH+EDGE-RAIL+.1, 0, top-2))
        solids += [slab(x-TOOTH/2, TOOTH, start, length, 0, top) for start in starts]
    return Manifold.batch_boolean(solids, OpType.Add)


def bridge(cell):
    """One layer across an open span, printed last so that both faces stay visible."""
    y, top = front(cell.row) - EDGE + RAIL, height(cell.row)
    solids = [slab(cell.x, BRIDGE, y, STRIP, top-1, top)]
    for x in (cell.x, cell.x+PIER+SPAN):
        solids += [slab(x, PIER, y, STRIP, 0, top), slab(x, PIER, y-RAIL, RAIL, 3, top)]
    return Manifold.batch_boolean(solids, OpType.Add)


def deck(row):
    """The closed layer below the patches, with a small tab in each gap.

    Separate patches print in whatever order Studio likes. Joined by tabs they print in the
    order of the parts, slow to fast, so a patch that fails cannot spoil an easier one.
    """
    y, top = front(row), height(row)
    solids = [slab(RIGHT-UPRIGHT-BLOCK, BLOCK, y, DEPTH, top-3, top-2)]
    for c in cells():
        if c.kind == "flow" and c.row == row and c.mark > 1:
            solids.append(slab(c.x-GAP, GAP, y+DEPTH/2-.6, 1.2, top-3, top))
    return Manifold.batch_boolean(solids, OpType.Add)


def frame():
    """Uprights with the row shapes, and one rail per row with the ticks."""
    bottom = front(5) - EDGE
    solid = [box(UPRIGHT, TOP-bottom, x, (TOP+bottom)/2) for x in (LEFT+UPRIGHT/2, RIGHT-UPRIGHT/2)]
    solid.append(Section.circle(4.5, 40).translate((LEFT-3.5, TOP-6)))  # Marks the upper left corner
    holes = [Section.circle(2.35, 36).translate((LEFT-3.5, TOP-6))]
    for row, icon in enumerate([*TEMPERATURES.values(), "flat bar"]):
        y, start = front(row), RIGHT-UPRIGHT-(BLOCK if row < 5 else TILES)
        solid.append(box(start-LEFT, RAIL, (start+LEFT)/2, y-EDGE+RAIL/2))
        solid.append(box(RIGHT-start+1, EDGE, (RIGHT+start-1)/2, y-EDGE/2))
        holes += [MARKS[icon].translate((x, y+DEPTH/2)) for x in (LEFT+UPRIGHT/2, RIGHT-UPRIGHT/2)]
    for c in cells():
        solid += ticks(c.mark, c.x+c.width/2, front(c.row)-EDGE)
    return (union(solid) - union(holes)).extrude(3*LAYER)


def parts():
    combs = {c.row: comb(c) for c in cells() if c.kind == "strings"}
    yield "Filament | frame", dict(SOLID, infill_direction=0), frame() - Manifold.batch_boolean(
        list(combs.values()), OpType.Add)
    for row, t in enumerate(TEMPERATURES):
        yield f"{t} °C | base", {}, slab(RIGHT-UPRIGHT-BLOCK, BLOCK, front(row), DEPTH, 0, height(row)-3)
        yield f"{t} °C | deck", DECK, deck(row)
    yield "Flow ratio | base", {}, slab(RIGHT-UPRIGHT-TILES, TILES, front(5), DEPTH, 0, height(5)-5)
    for c in cells():
        t, top = [*TEMPERATURES, None][c.row], height(c.row)
        if c.kind == "strings":
            yield f"{t} °C | strings", SOLID, combs[c.row]
        elif c.kind == "bridge":
            yield f"{t} °C | bridge", SOLID, bridge(c)
        elif c.kind == "flow":
            yield f"{t} °C | {c.value} mm³/s", dict(
                sparse_infill_density="100%", sparse_infill_pattern="alignedrectilinear", infill_direction=0,
                sparse_infill_line_width=LINE, sparse_infill_speed=vector(speed(c.value)),
            ), slab(c.x, PATCH, front(c.row), DEPTH, top-2, top)
        else:
            # Studio merges tiles that differ only in flow. A 0.001 mm/s step keeps them apart.
            v = vector(100 + c.mark/1000)
            yield f"Flow ratio | {c.value:.2f}", dict(
                print_flow_ratio=round(c.value/STOCK_RATIO, 5), top_shell_layers=5, bridge_speed=DECK_SPEED,
                top_surface_pattern="archimedeanchords", top_surface_line_width=.48, top_surface_speed=v,
                internal_solid_infill_line_width=.48, internal_solid_infill_speed=v,
            ), slab(c.x, TILE, front(5), DEPTH, top-5, top)
