# Calibration print references

## Anycubic Kobra S1

Yuanboshe’s [All-in-One Flow Calibration](https://www.makeronline.com/en/model/all-in-one-flow-calibration/271327.html) lists a 0.4 mm nozzle, PETG and 0.20 mm layers. The [ten-plate overview](https://cdn-acop.makeronline.com/asop/2026-02/28/png/177225003320617400-69a263b13256_thumbnail.png) shows how the author groups tests. The numbers below are labels read from the published slicer previews. They describe that project only. The original 3MF settings were unavailable for inspection.

| Plates | What the previews show | Lesson for a connected plate |
| --- | --- | --- |
| 1–3 | One coarse and two fine material flow tests | Leave global flow and K to manual calibration. Keep that baseline fixed across the print. |
| [4](https://cdn-acop.makeronline.com/asop/2026-02/27/png/177220278903914800-69a1ab25098f_thumbnail.png) and [5](https://cdn-acop.makeronline.com/asop/2026-02/27/png/177220279201108300-69a1ab2802b5_thumbnail.png) | Triangles labelled 80–100% for internal bridge density and 1.2–2.0 for external bridge flow | A roof over infill and the underside of a free span reveal different faults. Check each in the sliced preview before interpreting the result. |
| [6](https://cdn-acop.makeronline.com/asop/2026-02/27/png/177220278634809300-69a1ab2254fc_thumbnail.png) | Top flow over infill from 0.96 to 1.04 in 0.02 steps | Include 1.00 and leave the comparison surfaces un-ironed so gaps and ridges remain visible. |
| [7](https://cdn-acop.makeronline.com/asop/2026-02/27/png/177220279108847700-69a1ab27159a_thumbnail.png) and [8](https://cdn-acop.makeronline.com/asop/2026-02/27/png/177220279119242500-69a1ab272efb_thumbnail.png) | Coarse overlap from 5–85% and fine overlap from 5–45% | The listing leaves the exact setting unclear. Name the Bambu parameter explicitly and inspect where infill ends at the wall. |
| [9](https://cdn-acop.makeronline.com/asop/2026-02/27/png/177220278879145900-69a1ab24c13a_thumbnail.png) | Five ironing flow labels from 10% to 50% | Cross flow with speed on a 4 × 4 grid. Hold spacing and the underlying print settings steady. |
| 10 | One large first-layer sheet | Inspect the connected samples from below to save material. This checks the occupied area only. |

## Bambu Studio and other comparisons

- [Leonix97’s two-sided test](https://polyzon.org/fr/model/makerworld/mw-2943250) uses the underside for first-layer flow and the top for ironing. Its speed and flow axes make a grid easy to read. A fixed orientation mark also helps identify samples after flipping the print.
- [Myzaree’s calibration cards](https://3dgo.app/models/makerworld/1864188) join the samples, put infill under the test faces and recommend checking the sliced flow preview for speed limits. A label alone cannot establish that the toolpaths differ.
- [Criticalprint3d’s top surface guide](https://3dgo.app/models/makerworld/2083080) separates top line width, pattern, speed, flow and the solid infill below. Compare one at a time, then confirm the chosen combination on a larger part.
- [PEX_3D’s overlap test](https://3dgo.app/models/makerworld/192070) focuses on visible joints on the bed side. A [Bambu Studio contributor](https://github.com/bambulab/BambuStudio/issues/8784) explains why Monotonic line can leave gaps at upper wall junctions even when infill/wall overlap increases. Use a consistent, overlap-sensitive pattern for comparisons.
- [Prusa’s elephant foot guide](https://help.prusa3d.com/article/elephant-foot-compensation_114487) explains first-layer widening and the effect of shrinking the outline on narrow connections. Compare the first-layer edge with the upright wall above it away from tabs. Check that the connectors survive slicing at the largest correction.

## H3C implementation decisions

The target is Bambu Lab H3C, standard 0.4 mm nozzle, 0.20 mm layers. Its installed Standard process starts at 40 mm/s, 24% and 0.19 mm for ironing. Use those values for the spacing control. Place the codes on the carrier to leave the test faces clear.

- [Bambu Studio 02.09.02.65 configuration scopes](https://github.com/bambulab/BambuStudio/blob/v02.09.02.65/src/libslic3r/PrintConfig.hpp#L1081-L1321) put elephant foot compensation at object scope. A single assembly can compare first-layer insets directly in the geometry with compensation disabled. This approximates the correction on straight edges. Narrow features may behave differently under the slicer's own algorithm.
- Bambu exposes bridge flow and speed. To test internal roof support, vary the sparse infill density below equal roofs. That percentage describes the supporting material, a different quantity from the Kobra preview's internal bridge density.
- [Fill grouping](https://github.com/bambulab/BambuStudio/blob/v02.09.02.65/src/libslic3r/Fill/Fill.cpp#L89-L126) can combine surfaces with different requested top flow ratios. Verify the extrusion per millimetre in the exported toolpaths. Check the feature type on exposed solid infill and the speed of each ironing patch too.
