# Calibration print references

The first three sections cover the calibration sheet. The last covers the [filament test](#filament-test).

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

The target is Bambu Lab H3C, standard 0.4 mm nozzle, 0.20 mm layers. Its installed Standard process starts at 40 mm/s, 24% and 0.19 mm for ironing. Use those values for the spacing control. Start each row with a hole in the frame and hang tick marks from the rail below each sample. The test faces stay clear, the marks read from both faces, and there is no lettering to print.

- [Bambu Studio 02.09.02.65 configuration scopes](https://github.com/bambulab/BambuStudio/blob/v02.09.02.65/src/libslic3r/PrintConfig.hpp#L1081-L1321) put elephant foot compensation at object scope. A single assembly can compare first-layer insets directly in the geometry with compensation disabled. This approximates the correction on straight edges. Narrow features may behave differently under the slicer's own algorithm.
- Ticks are part of the rail's outline and add about two minutes to this sheet. The same numbers as round holes add about six, because each hole is a separate loop with its own travel on every layer. Holes also take away the narrowest part of the rail.
- Bambu exposes bridge flow and speed. To test internal roof support, vary the sparse infill density below equal roofs. That percentage describes the supporting material, a different quantity from the Kobra preview's internal bridge density.
- Studio 02.09.02.65 keeps the total plastic of a bridge constant below 1.00× bridge flow. It narrows the strands and packs them closer (0.389 mm pitch at 1.00×, 0.324 mm at 0.85×). Above 1.00× the pitch stays fixed and plastic follows the ratio. A flow sweep therefore needs values above 1.00×.
- Top surfaces accelerate at 2000 mm/s², and Studio ignores that setting on individual parts. A 200 mm/s pass needs 20 mm just to start and stop, so the speed samples are 36 mm wide with lengthwise lines.
- Sparse infill follows one grid across the whole plate. Pads share the same infill below only when their spacing is a multiple of its period, here 3.9 mm along X and Y.
- [Fill grouping](https://github.com/bambulab/BambuStudio/blob/v02.09.02.65/src/libslic3r/Fill/Fill.cpp#L89-L126) can combine surfaces with different requested top flow ratios. Verify the extrusion per millimetre in the exported toolpaths. Check the feature type on exposed solid infill and the speed of each ironing patch too.

## Filament test

One print finds nozzle temperature, maximum flow and flow ratio for a PLA without a tuned preset. The published tests below measure these one at a time.

### Changing the temperature during a print

- [Craft & Hue’s PLA tower](https://makerworld.com/en/models/2049019-pla-temperature-tower-185-230degc) publishes its code: `M104 S230` at layer 6, `M104 S225` at layer 69 and so on. The [Bambu Studio temperature tower](https://makerworld.com/en/models/384722-bambu-studio-temperature-tower-all) puts `{if layer_z>=1.05} M104 S250 M109 S250 {endif}` into the printer’s layer change code. [Bambu Studio’s own tower](https://github.com/bambulab/BambuStudio/blob/v02.09.02.65/src/libslic3r/GCode.cpp) writes a plain `M104 S…` too.
- This project stores the same command as custom layer G-code, so it stays in the 3MF and shows in Studio’s preview.
- [KojotE](https://makerworld.com/en/models/666596-temp-speed-tower-calibration-tower) reports that MakerWorld removes temperature code from print profiles. [Another author](https://makerworld.com/en/models/18683-bambulab-p3-h3-x2-a2-p2-etc-temp-towers) asks people to download the 3MF and open it in Studio without changes. Do the same here.
- One [H2D owner](https://forum.bambulab.com/t/slicer-h2d-not-obeying-layer-temps/177581) reported in June 2025 that layer temperatures were ignored. The thread shows no solution. That is why the guide asks you to watch the nozzle temperature on the printer’s screen at layer 3.

### Maximum flow and flow ratio

- The [surface finish strips](https://makerworld.com/en/models/1952832-surface-finish-test-strips-multi-speed) point out that a temperature tower prints nowhere near maximum flow. Testing flow at every temperature on one sheet avoids that gap.
- Authors of flow tests advise staying below the measured limit: [15 to 20%](https://makerworld.com/en/models/1649483-volumetric-flow-calibration-max-performance-test) in one, about [15%](https://makerworld.com/en/models/944709-maximum-volume-speed-quick-test) in the comments of another. Those tests find the point of failure. This sheet asks for the last good patch, up to 3 mm³/s lower, and takes off 10% more.
- Bambu explains [volumetric speed](https://wiki.bambulab.com/en/knowledge-sharing/volumetric-speed) and why an H2 pauses on [extruder overload](https://wiki.bambulab.com/en/h2/troubleshooting/extruder-motor-overload).
- The [Yolo flow ratio test](https://makerworld.com/en/models/1695567-yolo-flow-ratio-calibration-for-bambu-studio) uses Archimedean chords because they are easier to judge, and ignores edges, corners and the exact center.
- A comment on a [silk tower](https://makerworld.com/en/models/711083-silk-pla-speed-temperature-tower-interlocking) found a mislabelled speed section. Every label here is read back from the sliced paths.

### Implementation decisions

- The nozzle temperature can only change between layers, so the rows end at different heights. The last two layers of each row are its own. The hottest row prints first, which leaves the patches most likely to jam for the end.
- A label is the average flow over a patch, including the start and stop of every line. The nozzle moves faster than the label suggests, up to 28 mm³/s for the 24 patch. Wide 0.6 mm lines keep that within reach.
- Separate patches print in whatever order Studio finds. Small tabs join them into one island, and then Studio follows the order of the parts, slow to fast.
- A closed layer lies under every patch. Without it the first fast layer would bridge open infill and look bad for the wrong reason. Its strands are thick, so it prints at only 90 mm/s to stay below 12 mm³/s.
- Loops on the combs end at the open end of each tooth. With Studio’s default seam the nozzle crossed most gaps next to the rail, where hairs are hard to see.
- `print_flow_ratio` multiplies the filament’s own ratio. Each tile divides its label by Generic PLA’s 0.98, so the labels are only right with that preset.
