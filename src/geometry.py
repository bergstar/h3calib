"""Watertight parts on a shared 0.6 mm frame. All coordinates are bed mm."""
from manifold3d import CrossSection as Section, Manifold, OpType

from catalog import COLUMNS, catalog, vector

# Diagonal infill repeats every 3.9 mm along X and Y at build.PROCESS's density. Column
# (15.6, 19.5), row and bank pitches are multiples, so like pads get the same infill below.
LATTICE = 3.9
PITCH = 4*LATTICE
BANK = 21*LATTICE
CENTER = (165, 160)
DEPTH = 10.4
RAIL_H = 2.4
RAIL_Z = .6
POST = 3
HEAD = (5.4, 5.2)
INDENT = 1.2  # Pads sit toward the far side of their bank to leave room for the row shapes.
TICK = (.84, 1.4)  # Two wall lines wide
# The frame is never judged. Print it as plain solid infill at the stock speed.
FRAME = dict(infill_direction=0, top_shell_layers=0, bottom_shell_layers=3,
             internal_solid_infill_speed=vector(250))


def center(s):
    x = CENTER[0] + (s.bank-1)*BANK + ((s.col+s.span/2)/COLUMNS[s.bank]-.5)*78 + INDENT
    y = CENTER[1] + (3.5-s.row)*PITCH + RAIL_H/2
    return round(x, 4), round(y, 4)


def rail(s):
    """Height of the rail that carries a sample. Pads stand directly on it."""
    return center(s)[1] - (DEPTH+RAIL_H)/2


def post(i):
    return CENTER[0] + (i-1.5)*BANK


def head(s):
    """Center of the shape that starts a row. It sits on the upright, toward its own bank."""
    return post(s.bank) + (HEAD[0]-POST)/2, center(s)[1]


def width(s):
    return 36 if s.span == 2 else 12 if s.bank == 1 else 16 if s.family in ("BF", "BS", "DT") else 15


def box(w, d, x=0, y=0):
    return Section.square((w, d), center=True).translate((x, y))


def union(sections):
    return Section.batch_boolean(sections, OpType.Add)


# One hole starts each row. The shapes are symmetric, so both faces look the same.
MARKS = {
    "circle": Section.circle(1.39, 24),
    "square": box(2.55, 2.55),
    "diamond": box(2.2, 2.2).rotate(45),
    "cross": box(1.12, 2.94) + box(2.94, 1.12),
    "triangle up": Section([(-1.55, -1.24), (1.55, -1.24), (0, 1.5)]),
    "triangle down": Section([(1.55, 1.24), (-1.55, 1.24), (0, -1.5)]),
    "flat bar": box(3, 1.2),
    "upright bar": box(1.2, 3),
}


def ticks(s):
    """Marks that hang from the rail below a sample. One wide mark is 5, so nobody counts past four.

    They belong to the rail's outline. Holes would each need their own loop and travel on
    every layer. That takes four minutes longer and weakens the rail.
    """
    x, y = center(s)[0], rail(s)-(RAIL_H+TICK[1])/2
    if s.mark == 5:
        return [box(5, TICK[1], x, y)]
    return [box(*TICK, x + (i-(s.mark-1)/2)*2.2, y) for i in range(s.mark)]


def pad(s):
    """Local origin at the sample center. The edge at y = -DEPTH/2 stands on the rail."""
    h, w, d = s.layers/5, width(s), DEPTH
    if s.family in ("BF", "BS"):
        # An open tunnel. Both piers stand on the rail.
        return box(w, d).extrude(h) - box(10, d+1).extrude(h-.6)
    if s.family == "DT":
        if s.code == "DT1":
            p = box(10, 10) - Section.circle(3, 72)
        elif s.code == "DT2":
            p = (Section.circle(5, 96) - box(6, 6)) + box(4, 1, 0, -4.5)
        elif s.code == "DT3":
            p = box(w, 10) - union([box(v, 9, -4.8+i*3.2, 1.5)
                                    for i, v in enumerate((.2, .3, .4, .5))])
        else:
            p = box(w, 2, 0, -4) + union([box(v, 9, -6+i*4, .5)
                                         for i, v in enumerate((.42, .60, .84, 1.2))])
        return p.translate((0, (10-d)/2)).extrude(h)
    if s.family == "EF":
        v = s.inset
        # Keep the rail-side edge fixed so the first layer stays joined to the frame.
        base = box(w-2*v, d-v, 0, -v/2).extrude(.2)
        return base + box(w, d).extrude(h-.2).translate((0, 0, .2))
    return (box(w-1.6, d-1.6).offset(.8, quality=12) + box(w, d/2, 0, -d/4)).extrude(h)


def carrier(samples):
    top, bottom = rail(samples[0]), rail(samples[-1])
    solid = [box(3*BANK+POST, RAIL_H, CENTER[0], top-row*PITCH) for row in range(8)]
    for i in range(4):
        # The first three uprights rise past the top rail to hold the first row's shapes.
        end = top + ((DEPTH+RAIL_H)/2 if i < 3 else 0)
        solid.append(box(POST, end-bottom, post(i), (end+bottom)/2))
    # A single asymmetric ring marks the IT1 corner on either face.
    solid.append(Section.circle(4.5, 40).translate((post(0)-5, top)))
    holes = [Section.circle(2.35, 36).translate((post(0)-5, top))]
    for s in samples:
        solid.extend(ticks(s))
        if s.col == 0:
            solid.append(box(*HEAD, *head(s)))
            holes.append(MARKS[s.icon].translate(head(s)))
    return (union(solid) - union(holes)).extrude(RAIL_Z)


def tongue(s):
    """Lap layer two under pads whose separate wall settings interrupt the seam."""
    x, y = center(s)
    if s.family in ("BS", "BF"):
        contour = box(3, 2.4, 6.5) + box(3, 2.4, -6.5)
    else:
        contour = box(width(s)-2, 2.4)
    return contour.extrude(.2).translate((x, y-DEPTH/2+1.2, .2))


def parts():
    samples = catalog()
    frame = carrier(samples)
    keys = {s.code: tongue(s) for s in samples if s.family in ("OL", "BS", "BF")}
    frame += Manifold.batch_boolean(list(keys.values()), OpType.Add)
    yield "H3C | frame", FRAME, frame
    for s in samples:
        name = f"{s.code} | {s.title} | {s.value}"
        solid = pad(s).translate((*center(s), 0))
        yield name, s.settings, solid - keys[s.code] if s.code in keys else solid


def validate(items):
    """Check a positive, continuous one-piece union and no overlapping volumes. Both sheets use it."""
    shapes = [m for _, _, m in items]
    for name, _, m in items:
        assert m.volume() > 0 and len(m.decompose()) == 1, name
    sheet = Manifold.batch_boolean(shapes, OpType.Add)
    assert len(sheet.decompose()) == 1, "Disconnected sample"
    assert abs(sheet.volume() - sum(m.volume() for m in shapes)) < 1e-4, "Intersecting parts"
    assert len(sheet.slice(.1).decompose()) == 1, "Loose first-layer islands"
    x, y, z, X, Y, Z = sheet.bounding_box()
    assert 0 < x < X < 330 and 0 < y < Y < 320 and z == 0
    print(f"{len(items)} parts in one connected sheet, {X-x:.1f} × {Y-y:.1f} × {Z:.1f} mm")
    return sheet


if __name__ == "__main__":
    validate(list(parts()))
