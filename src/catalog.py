"""The coordinates, settings, inspection notes and printed marks come from the same rows."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    code: str
    family: str
    title: str
    group: str
    icon: str
    row: int
    bank: int
    col: int
    value: str
    side: str
    note: str
    key: str
    layers: int
    settings: dict
    inset: float = 0
    span: int = 1
    mark: int = 1


SPEEDS = (25, 32, 38, 45)
FLOWS = (12, 18, 24, 30)
PATTERNS = {"Monotonic": "monotonic", "Rectilinear": "zig-zag",
            "Concentric": "concentric", "Monotonic line": "monotonicline",
            "Archimedean Chords": "archimedeanchords"}
COLUMNS = (4, 5, 4)


def vector(value):
    """Bambu's Standard, High Flow and TPU285 process slots, in XML syntax."""
    return ",".join([str(value)] * 3)


def ironing(speed=40, flow=24, spacing=0.19, pattern="zig-zag", direction=45):
    return dict(ironing_type="top", ironing_pattern=pattern, ironing_speed=speed,
                ironing_flow=f"{flow}%", ironing_spacing=spacing, ironing_direction=direction)


def catalog():
    samples = []

    def row(bank, y, prefix, group, icon, title, side, key, note, layers, variants, start=1, span=1):
        assert len(variants)*span == COLUMNS[bank]
        for i, (value, settings) in enumerate(variants):
            inset = settings.pop("inset", 0)
            mark = 1 + sum((s.bank, s.icon) == (bank, icon) for s in samples)
            samples.append(Sample(f"{prefix}{start+i}", prefix, title, group, icon, y, bank, i*span,
                                  value, side, note, key, layers, settings, inset, span, mark))

    # West. The control and all ironing samples have exactly the same substrate.
    # The pad pitch is a multiple of the infill period (see geometry.LATTICE).
    for r, flow in enumerate(FLOWS):
        row(0, r, "IT", "ironing", ("circle", "square", "cross", "upright bar")[r],
            "Ironing matrix", "Top", "Ironing speed × flow",
            "Tilt under a low light. Pick even sheen with no grooves, raised edges or drag marks. "
            "Each row holds flow constant. Spacing is 0.19 mm. Compare with IP1.", 7,
            [(f"{s} mm/s · {flow}%", ironing(s, flow)) for s in SPEEDS], 1 + 4*r)
    row(0, 4, "IS", "ironing", "flat bar", "Ironing spacing", "Top", "Ironing line spacing",
        "Use the widest spacing that still hides individual passes. Speed is 40 mm/s and flow is 24%. "
        "IS3 is the H3C Standard reference.", 7,
        [(f"{v:.2f} mm", ironing(spacing=v)) for v in (.13, .16, .19, .22)])
    row(0, 5, "IP", "ironing", "diamond", "Ironing pattern", "Top", "Ironing pattern and direction",
        "Compare plain, rectilinear, curved and concentric paths. IS3 gives a second rectilinear angle (45°). "
        "Angles are the direction setting relative to infill. All ironed samples use 40 mm/s, 24%, 0.19 mm.", 7,
        [("Off", {}), ("Rectilinear 0°", ironing(direction=0)),
         ("Archimedean Chords", ironing(pattern="ironingarchimedeanspiral")),
         ("Concentric", ironing(pattern="concentric"))])
    row(0, 6, "BF", "bridge", "triangle up", "Bridge flow", "Underside", "Bridge flow",
        "Check the 10 mm open span between the two feet. Look for straight, joined strands without "
        "droop or torn anchors. Speed is 35 mm/s. Below 1.00× Studio lays finer, closer strands "
        "with the same total plastic, so BF1 compares strand width. BF3 and BF4 add plastic.", 10,
        [(f"{v:.2f}×", dict(bridge_flow=v, bridge_speed=vector(35))) for v in (.85, 1, 1.2, 1.4)])
    row(0, 7, "BS", "bridge", "triangle down", "Bridge speed", "Underside", "Bridge speed",
        "Compare the same 10 mm span at 1.00× bridge flow. Check underside sag, adhesion at each "
        "end and missing lines. A filament overhang override can mask these speeds.", 10,
        [(f"{v} mm/s", dict(bridge_speed=vector(v))) for v in (20, 30, 40, 50)])

    # Centre. Tiny speed differences prevent Studio grouping distinct top fills.
    # Use 0.001 mm/s steps so each value survives Studio’s six-digit serialization.
    row(1, 0, "TF", "top", "circle", "Top flow", "Top", "Top surface flow ratio",
        "Look across the middle of the un-ironed roof. Choose closed lines without raised ridges. "
        "Keep the calibrated filament flow unchanged.", 7,
        [(f"{v:.2f}×", dict(top_solid_infill_flow_ratio=vector(v),
                           top_surface_speed=vector(100 + i/1000)))
         for i, v in enumerate((.96, .98, 1, 1.02, 1.04), 1)])
    row(1, 1, "OL", "bed", "cross", "Wall overlap", "Both", "Infill/wall overlap",
        "Inspect the wall joint on both faces. Choose the smallest percentage that closes "
        "the joint without a bead. Both surfaces use Monotonic for this test.", 3,
        [(f"{v}%", dict(infill_wall_overlap=f"{v}%", top_surface_pattern="monotonic",
                       bottom_surface_pattern="monotonic")) for v in range(5, 46, 10)])
    row(1, 2, "TW", "top", "flat bar", "Top width", "Top", "Top surface line width",
        "Choose the line width with complete coverage at both the center and the wall. "
        "Look for rough ridges along adjacent passes.", 7,
        [(f"{v:.2f} mm", dict(top_surface_line_width=v)) for v in (.36, .40, .42, .46, .50)])
    row(1, 3, "TP", "top", "diamond", "Top pattern", "Top", "Top surface pattern",
        "Compare finish in several lighting directions. Check for pinholes at the walls, "
        "turn marks and uneven highlights.", 7,
        [(v, dict(top_surface_pattern=p)) for v, p in PATTERNS.items()])
    row(1, 4, "ML", "top", "upright bar", "Line ends", "Top", "Monotonic line travel extend",
        "Compare where Monotonic line turns near the wall. Choose the smallest extension that "
        "closes pinholes without leaving a raised rim. Values are percentages of line width.", 7,
        [(f"{v}%", dict(monotonic_travel_into_wall=f"{v}%", top_surface_pattern="monotonicline",
                       top_surface_speed=vector(100 + i/1000)))
         for i, v in enumerate((0, 20, 45, 65, 85), 6)])
    row(1, 5, "TL", "top", "triangle up", "Roof depth", "Top", "Top shell layers",
        "Choose the fewest 0.20 mm layers that hide the 15% infill without pillowing. "
        "The minimum top shell thickness is zero for this comparison.", 8,
        [(f"{v} layer" + ("s" if v > 1 else ""), dict(top_shell_layers=v)) for v in range(1, 6)])
    row(1, 6, "FL", "bed", "triangle down", "First layer", "Underside", "Initial layer flow ratio",
        "On the plate side, choose touching lines with no seams or furrows. This is the local "
        "first-layer multiplier. Inspect after the sheet cools.", 2,
        [(f"{v:.2f}×", dict(initial_layer_flow_ratio=v)) for v in (.92, .96, 1, 1.04, 1.08)])
    row(1, 7, "EF", "bed", "square", "Elephant foot", "Edge", "Modeled first-layer inset per side",
        "Feel along the three free sides. Choose the smallest inset that "
        "removes the lip without an undercut. Transfer it to elephant foot compensation on a normal "
        "part and confirm. Keep compensation at zero for this sheet.", 5,
        [(f"{v:.2f} mm", dict(inset=v)) for v in (0, .05, .10, .15, .20)])

    # East. Force the last layer of the SI, SS and SP pads to be exposed internal solid infill.
    solid = dict(top_shell_layers=0, bottom_shell_layers=4)
    row(2, 0, "SI", "solid", "flat bar", "Solid width", "Top", "Internal solid infill line width",
        "The last layer exposes internal solid infill. Check the center for ridges or gaps "
        "and the edges for excess material.", 4,
        [(f"{v:.2f} mm", dict(solid, internal_solid_infill_line_width=v)) for v in (.38, .42, .46, .50)])
    row(2, 1, "SS", "solid", "circle", "Solid speed", "Top", "Internal solid infill speed",
        "Choose the fastest consistent solid fill without skipped lines, nozzle scars or "
        "roughness near turns. Layer four is exposed.", 4,
        [(f"{v} mm/s", dict(solid, internal_solid_infill_speed=vector(v))) for v in (70, 120, 180, 250)])
    row(2, 2, "SP", "solid", "diamond", "Solid pattern", "Top", "Internal solid infill pattern",
        "Look for even internal fill and few starts, gaps or piled-up turns. "
        "These surfaces have no cosmetic top skin.", 4,
        [(v, dict(solid, internal_solid_infill_pattern=PATTERNS[v]))
         for v in ("Rectilinear", "Monotonic", "Concentric", "Archimedean Chords")])
    row(2, 3, "IB", "bridge", "triangle up", "Internal bridges", "Top", "Sparse infill density under the roof",
        "A two-layer roof covers rectilinear infill. Choose the lightest support that avoids dips "
        "and open lines. The percentage controls sparse support beneath the internal bridge.", 8,
        [(f"{v}%", dict(sparse_infill_density=f"{v}%", top_shell_layers=2)) for v in (8, 14, 20, 26)])
    row(2, 4, "BP", "bed", "triangle down", "Bed pattern", "Underside", "Bottom surface pattern",
        "Compare the bed-side texture, corner closure and perimeter junction. Use the same "
        "build plate as your intended print.", 2,
        [(v, dict(bottom_surface_pattern=PATTERNS[v]))
         for v in ("Rectilinear", "Monotonic", "Concentric", "Archimedean Chords")])
    # Top surfaces accelerate at 2000 mm/s², so 200 mm/s needs 20 mm just to start and stop.
    # Double-width pads with lengthwise lines leave a middle section at the commanded speed.
    for i, pair in enumerate(((60, 100), (150, 200))):
        row(2, 5+i, "TS", "top", "square", "Top speed", "Top", "Top surface speed",
            "Judge the middle third of the long pad. The nozzle is still speeding up or slowing "
            "down near both ends. Compare sheen and line continuity. Choose the fastest clean finish.", 7,
            [(f"{v} mm/s", dict(top_surface_speed=vector(v), infill_direction=0)) for v in pair],
            1+2*i, span=2)
    row(2, 7, "DT", "gauge", "cross", "Detail gauges", "Edge", "Dimensions and resolution",
        "DT1: 10 mm square, 6 mm bore. DT2: 10 mm circle, 6 mm square opening. Measure above the "
        "rail. DT3 slots: 0.2, 0.3, 0.4, 0.5 mm. DT4 fins: 0.42, 0.60, 0.84, 1.20 mm. Read left to "
        "right from above.", 6,
        [("Ø6 bore", {}), ("6 mm square", {}), ("Slots", {}), ("Fins", {})])
    assert len({s.code for s in samples}) == len(samples)
    assert sum(s.span for s in samples) == sum(COLUMNS)*8
    # The sheet has no lettering. Block, row shape and tick count must name one sample.
    assert len({(s.bank, s.icon, s.mark) for s in samples}) == len(samples)
    assert max(s.mark for s in samples) <= 5
    return sorted(samples, key=lambda s: (s.row, s.bank, s.col))
