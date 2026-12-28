"""Watertight parts on a shared 0.6 mm lattice. All coordinates are bed mm."""
from manifold3d import CrossSection as Section, Manifold, OpType

from catalog import COLUMNS, catalog

PITCH = 18.4
RAIL_H = 5.2
RAIL_Z = .6
DEPTH = 10.4
LABEL_OFFSET = 9.0
CENTER = (165, 160)


def center(s):
    x = CENTER[0] + (s.bank-1)*82 + ((s.col+.5)/COLUMNS[s.bank]-.5)*78
    y = CENTER[1] + (3.5-s.row)*PITCH + 3.0
    return round(x, 4), round(y, 4)


def box(w, d, x=0, y=0):
    return Section.square((w, d), center=True).translate((x, y))


def union(sections):
    return Section.batch_boolean(sections, OpType.Add)


# Single stroke alphabet. Each point is xy in half-millimetre units, y up.
# Flat terminals, generous counters and square joints keep the marks printable.
GLYPHS = {
    "0": "00 30 35 05 00", "1": "04 15 10 / 00 20",
    "2": "05 35 33 03 00 30", "3": "05 35 30 00 / 03 33",
    "4": "05 02 32 / 35 30", "5": "35 05 03 33 30 00",
    "6": "35 05 00 30 33 03", "7": "05 35 10",
    "8": "00 30 35 05 00 / 03 33", "9": "00 30 35 05 03 33",
    "B": "00 05 25 34 33 23 03 / 23 32 31 20 00",
    "D": "00 05 25 34 31 20 00", "E": "35 05 00 30 / 03 23",
    "F": "35 05 00 / 03 23", "I": "05 25 / 15 10 / 00 20",
    "L": "05 00 30", "M": "00 05 22 45 40",
    "O": "00 30 35 05 00", "P": "00 05 35 32 02",
    "S": "35 05 03 33 30 00", "T": "05 45 / 25 20",
    "W": "05 00 22 40 45"
}


def glyph(char):
    lines = []
    for chain in GLYPHS[char].split("/"):
        pts = [(.55*int(p[0]), .53*int(p[1])) for p in chain.split()]
        for a, b in zip(pts, pts[1:]):
            lines.append(Section.hull_points([(x+i, y+j) for x, y in (a, b)
                                              for i in (-.30, .30) for j in (-.30, .30)]))
    return union(lines)


def tag(s):
    letters, start = [], 0
    for ch in s.code:
        g = glyph(ch)
        left, _, right, _ = g.bounds()
        letters.append(g.translate((start-left, -1.325)))
        start += right-left+.68
    span = start-.68+4.05
    letters = union(letters).translate((4.05-span/2, 0))
    icon = {
        "circle": Section.circle(1.39, 24),
        "square": box(2.55, 2.55),
        "triangle": Section([(-1.62, -1.24), (1.62, -1.24), (0, 1.57)]),
        "cross": box(1.12, 2.94) + box(2.94, 1.12),
        "diamond": box(2.25, 2.25).rotate(45),
        "hexagon": Section.circle(1.54, 6),
    }[s.icon].translate((1.5-span/2, 0))
    return letters, icon


def pad(s):
    """Local origin at the sample center. Attachment edge is y = -DEPTH/2."""
    h = s.layers / 5
    w = 12 if s.bank == 1 else (16 if s.family in ("BF","BS","DT") else 15)
    d = DEPTH
    if s.family in ("BF", "BS"):
        # An open tunnel. Both piers have their own neck on layer one.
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
        # Keep the rail-side edge fixed for an uninterrupted neck on layer one.
        base = box(w-2*v, d-v, 0, -v/2).extrude(.2)
        return base + box(w, d).extrude(h-.2).translate((0, 0, .2))
    return box(w-1.6, d-1.6).offset(.8, quality=12).extrude(h)


def carrier(samples):
    rails, lettering, holes = [], [], []
    for s in samples:
        x, y = center(s)
        rail = y-LABEL_OFFSET
        if s.bank == s.col == 0:
            rails.append(box(248.4, RAIL_H, CENTER[0], rail))
        neck_bottom = rail + RAIL_H/2
        length = y-DEPTH/2-neck_bottom
        for shift in ([-6.5, 6.5] if s.family in ("BS", "BF") else [0]):
            rails.append(box(3 if shift else 4, length+.4, x+shift, neck_bottom+length/2-.2))
        mark, hole = tag(s)
        lettering.append(mark.translate((x, rail)))
        holes.append(hole.translate((x, rail)))
    start = center(samples[-1])[1] - LABEL_OFFSET
    end = center(samples[0])[1] - LABEL_OFFSET
    for i in range(4):
        rails.append(box(2.4, end-start, CENTER[0]-123+i*82, (start+end)/2))
    # A single asymmetric eyelet indicates the IT1 corner on either face.
    x, y = CENTER[0]-126, end+9
    rails.extend([box(2.4, 9, x+3, end+4.5), Section.circle(4.5, 40).translate((x, y))])
    holes.append(Section.circle(2.35, 36).translate((x, y)))
    base = (union(rails) - union(holes)).extrude(RAIL_Z)
    return base + union(lettering).extrude(.4).translate((0, 0, RAIL_Z))


def tongue(s):
    """Lap layer two under pads whose separate wall settings interrupt the seam."""
    x, y = center(s)
    if s.family in ("BS", "BF"):
        contour = box(3, 2.4, 6.5) + box(3, 2.4, -6.5)
    else:
        contour = box(4, 2.4)
    return contour.extrude(.2).translate((x, y-DEPTH/2+1.2, .2))


def parts():
    samples = catalog()
    frame = carrier(samples)
    keys = {s.code: tongue(s) for s in samples if s.family in ("OL", "BS", "BF")}
    frame += Manifold.batch_boolean(list(keys.values()), OpType.Add)
    yield "H3C | carrier + key", dict(infill_direction=0, top_surface_pattern="monotonic"), frame
    for s in samples:
        name = f"{s.code} | {s.title} | {s.value}"
        solid = pad(s).translate((*center(s), 0))
        yield name, s.settings, solid - keys[s.code] if s.code in keys else solid


def validate(items):
    """Check a positive, continuous one-piece union and no overlapping volumes."""
    shapes = [m for _, _, m in items]
    for name, _, m in items:
        assert m.volume() > 0 and len(m.decompose()) == 1, name
    sheet = Manifold.batch_boolean(shapes, OpType.Add)
    assert len(sheet.decompose()) == 1, "Disconnected sample or label"
    assert abs(sheet.volume() - sum(m.volume() for m in shapes)) < 1e-4, "Intersecting parts"
    assert len(sheet.slice(.1).decompose()) == 1, "Loose first-layer islands"
    x, y, z, X, Y, Z = sheet.bounding_box()
    assert 0 < x < X < 330 and 0 < y < Y < 320 and z == 0
    print(f"{len(items)-1} samples on one connected sheet, {X-x:g} × {Y-y:g} × {Z:g} mm")
    return sheet


if __name__ == "__main__":
    validate(list(parts()))
