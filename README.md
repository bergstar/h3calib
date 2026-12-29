# H3C calibration sheets

Two sheets for the **Bambu Lab H3C with a standard 0.4 mm nozzle**. Print them in this order:

| | 1. Filament test | 2. Calibration sheet |
| --- | --- | --- |
| When | First, with any PLA you have no tuned preset for | Next, with the preset from the first sheet |
| Finds | Nozzle temperature, maximum flow, flow ratio | Print settings for the best surfaces |
| Files | [**Project**](print/H3C-filament.3mf) · [**Guide**](print/H3C-filament-guide.html) · [**A4 worksheet**](output/pdf/H3C-filament-map.pdf) | [**Project**](print/H3C-04.3mf) · [**Guide**](print/H3C-guide.html) · [**A4 worksheet**](output/pdf/H3C-map.pdf) · [**CSV**](print/H3C-values.csv) |
| Size | 269.0 × 103.2 × 2.4 mm, 12 layers of 0.20 mm | 256.7 × 123.4 × 2.0 mm, 10 layers of 0.20 mm |
| Studio estimate | 22.21 g · 46 min including startup | 23.80 g · 1 h 13 min including startup |

These are slice estimates from Bambu Studio 02.09.02.65. Neither sheet has been test printed yet, so print quality, adhesion and one-piece removal still need a bench test.

## Filament test

![Top view of the filament test: five temperature rows, each with a comb, a bridge and six patches, above a row of seven flow ratio tiles](docs/filament.png)

Studio's presets for other brands start out careful. Generic PLA is set to 12 mm³/s, for example, and you can change that. This sheet shows what your spool can really do.

- **Five temperature rows**, printed from 240 °C at the bottom to 200 °C at the top. Each has a string comb, a bridge and six patches that print at 9 to 24 mm³/s.
- **Seven flow ratio tiles**, from 0.92 to 1.04.

K is left to the printer's own flow dynamics calibration.

### Print it

1. Open the 3MF from your disk **as a project**. Keep its filament setting, Generic PLA, and only assign your spool to it. Another preset, or a sync from the AMS, brings its own flow limit back and slows the fast patches down.
2. Slice it and check two views in the preview. **Temperature** shows 240 °C from layer 3, then 10 °C less every two layers. **Flow** reaches about 27.5 mm³/s. If it is lower, the preset was swapped.
3. Turn on bed leveling and flow dynamics calibration when you send it.
4. Stay near the printer. At layer 3 its screen should show the nozzle heating to 240 °C. If it stays at 220 °C, stop, because all rows would be alike. The fastest patches are meant to fail, so clicking there is normal. If the printer stops with a clog or extruder message, that patch is too fast. Finished rows still count. For a full sheet, set the project's **Max volumetric speed** to the last flow that worked and print again. Faster patches then repeat that flow.

### Read it

The shape at the start of a row gives the temperature. The ticks under a patch give its place in the row. One wide tick is 5. The [worksheet](output/pdf/H3C-filament-map.pdf) shows both at actual size.

1. **Temperature.** Compare all five rows: the combs, and the bridges from both sides. Choose the row with the fewest hairs and the flattest bridge. If two look alike, take the hotter one, because its layers bond better. Hairs in every row usually mean damp filament.
2. **Maximum flow.** Stay in that row and go right. Stop at the first patch with gaps between its lines or a rough, thin surface. Turning from shiny to dull is fine. Take the patch before it and enter 10% less. The worksheet prints that number on each patch.
3. **Flow ratio.** In the bottom row, choose the smoothest tile. Judge it halfway between the edge and the center. Its number is the flow ratio.

Start a new project, choose Generic PLA and open its settings. Enter the three numbers, with the temperature in both **Initial layer** and **Other layers**, and save it under your filament's name. Then print the calibration sheet with that preset.

### Limits

- It covers PLA on a standard 0.4 mm nozzle. PETG and other materials need other temperatures, and a high-flow nozzle needs faster patches.
- If even the first patch is poor, use a limit below 9 mm³/s. Studio uses 7.5 for generic silk PLA.
- Each patch layer lasts 3 to 9 seconds. A long print is harder on the hotend, which is one reason to enter 10% less.
- Cooling and retraction stay at the preset's values.

## Calibration sheet

One connected sheet. The 100 marked positions cover 19 comparisons and four dimensional gauges. A three-layer frame holds the samples together. A shape starts each row and tick marks number each sample, readable from either face. There is no lettering to print.

![Top view of the connected H3C sheet, with IT1 by the corner eyelet and the gauges at bottom right](docs/plate.png)

### Print it

1. Set K-factor and global filament flow for the spool first. Keep both fixed. The sheet varies **local** first-layer, top, bridge and ironing flow.
2. Download the 3MF and open it **as a project** in Studio. Expect one plate, one assembly and 101 parts including the frame. Importing geometry alone loses the test settings. Leave the parts together at 100% scale.
3. Choose your calibrated filament preset and actual plate. The project starts with Bambu PLA Matte and Textured PEI. If the preset's maximum flow is below 19 mm³/s, SS4 prints slower than its label. Below 15 TS4 does too, and below 14 also SS3. Keep the project process changes, including 0.20 mm first and normal layers, Arachne, one wall, zero elephant foot compensation, and no supports, brim, skirt or prime tower. Keep global ironing off. It is enabled on individual parts.
4. Slice by layer. Check the **Line Type** preview for the connected first layer, exposed solid infill on layer 4, ironing on layer 7 and open bridges on layer 8. In **Speed**, verify BS1–BS4 differ. A filament bridge-speed override can flatten this sweep. Filament cooling and volumetric limits can also cap speeds.
5. Let the plate cool, flex it gently and support the long rails as the sheet releases. The frame is 0.6 mm thick and bends between the samples, so lift it evenly. Avoid pulling by the small eyelet or a sample. Printer startup purge lines are separate from the model.

### Read it

Hold the sheet with the eyelet at the upper left. The long uprights divide it into three blocks. Two marks name every sample:

- **The shape at the start of the row** names the test. No two tests in a block share a shape. IT has four, one per flow.
- **The ticks hanging below the sample** give its place in the row. One to four ticks count as they look. One wide tick is 5.

For example, the square row in the left block with three ticks is IT7. TS runs over two square rows, so its second row has three and four ticks.

The [worksheet](output/pdf/H3C-map.pdf) shows the same marks at actual size when printed at 100%, so you can lay the sheet next to it. You can also open the HTML guide locally, click a pad, then pick your preferred result in each group. Export the picks before starting a different spool. For the underside, flip left to right and choose **Underside** in the guide. The eyelet moves to the upper right and the marks stay the same.

Start with the plate side, then check the exposed infill, bridges, plain top surfaces and finally ironing. Use low, angled light to see ridges. Compare against the reference sample before changing a process setting.

TF3, TW3, TP4, ML3 and IP1 are the same recipe printed in five places. If those five look different from each other, treat differences of that size elsewhere as noise.

| Block | Row shape | Samples | What to compare |
| --- | --- | --- | --- |
| Left | ● ■ ✚ ▮ | IT1–16 | Ironing speed × flow. Each shape is one flow. Compare to IP1 with ironing off. |
| Left | ▬ ◆ | IS1–4, IP1–4 | Ironing spacing and pattern. IS3 uses the H3C Standard ironing values. |
| Left | ▲ ▼ | BF1–4, BS1–4 | Inspect the underside of the 10 mm spans. BF varies flow at 35 mm/s. BF1 (0.85×) has finer, closer strands with the same total plastic as BF2 (1.00×). BF3 and BF4 add 20% and 40%. BS varies speed at 1.00× flow. Reject sag, broken strands and weak ends. |
| Center | ● ▬ | TF1–5, TW1–5 | Top flow and width over infill. TF3 is 1.00×. Check centers before edges. |
| Center | ✚ | OL1–5 | Infill/wall overlap from 5% to 45% in 10-point steps. Both faces use Monotonic. Look for a closed joint without a bead. |
| Center | ◆ ▮ ▲ | TP1–5, ML1–5, TL1–5 | Top pattern, Monotonic line travel extension, and one to five roof layers. Separate edge pinholes from dips over infill. |
| Center | ▼ | FL1–5 | First-layer ratio 0.92–1.08×. Inspect the underside for open seams or ploughed lines. |
| Center | ■ | EF1–5 | First-layer insets of 0, 0.05, 0.10, 0.15 and 0.20 mm per side. Feel the three free sides. Pick the smallest correction that removes the lip. |
| Right | ▬ ● ◆ | SI1–4, SS1–4, SP1–4 | Internal solid infill width, speed and pattern. The last layer is exposed solid infill. Check for gaps, scars and rough turns. |
| Right | ▲ | IB1–4 | A two-layer roof over 8%, 14%, 20% and 26% sparse rectilinear infill. Choose the lightest support that hides the spans. |
| Right | ▼ | BP1–4 | Four bottom patterns. Inspect the underside. |
| Right | ■ | TS1–4 | Top speed on double-width pads. Judge the middle third, where the nozzle has reached 60, 100, 150 or 200 mm/s. |
| Right | ✚ | DT1–4 | Measure the 10 mm exteriors and 6 mm openings above the rail. Read the 0.20–0.50 mm slots and 0.42–1.20 mm fins left to right. |

#### Ironing matrix

All 16 pads use rectilinear ironing at 0.19 mm spacing. For example, **IT11** means 38 mm/s and 24% flow. Start with the smoothest even sheen and check edges for buildup.

| Flow ↓ / Speed → | 25 mm/s | 32 mm/s | 38 mm/s | 45 mm/s |
| --- | --- | --- | --- | --- |
| ● 12% | IT1 | IT2 | IT3 | IT4 |
| ■ 18% | IT5 | IT6 | IT7 | IT8 |
| ✚ 24% | IT9 | IT10 | IT11 | IT12 |
| ▮ 30% | IT13 | IT14 | IT15 | IT16 |

IS1–4 compare 0.13, 0.16, 0.19 and 0.22 mm spacing at 40 mm/s and 24% flow. IP2–4 compare Rectilinear at a 0° direction setting, Archimedean Chords and Concentric. IS3 supplies the 45° rectilinear comparison. Combine your picks in a copy of your normal process and check a representative part. Changing spacing, top flow or roof thickness can change the best ironing result.

#### What transfers to a normal profile

- **EF** uses modeled insets on the exposed first-layer edges because Studio applies compensation to an entire object. Transfer the winning inset as a starting value for elephant foot compensation. Narrow features may respond differently. Do not apply it to the test sheet itself.
- **IB** changes the density supporting the roof. Studio does not offer the same independent internal bridge density sweep shown in the Kobra S1 example.
- **FL, TF and ML** can require Develop mode for manual entry. The project already contains the overrides. Studio can merge regions with different top flow or travel extension. The TF and ML speeds span 100.001–100.010 mm/s so each remains distinct after saving. Round to 100 mm/s on ordinary parts.
- The selected settings are candidates. Short paths may never reach full commanded speed. TS4 holds 200 mm/s for about half of each line, and SS4 holds 250 mm/s for about two thirds. Temperature and maximum flow come from the filament test. Cooling, retraction and first-layer speed need separate controlled tests. This sheet samples the area it occupies and cannot measure bed leveling across the entire plate.

See [the references](docs/references.md) for the sources behind both sheets, their limitations and implementation choices.

## Rebuild and verify

The ready-made 3MFs need no generator. To modify the calibration sheet, edit [the catalog](src/catalog.py) and [the geometry](src/geometry.py). The filament test is described in [one file](src/filament.py). The following commands use [uv](https://docs.astral.sh/uv/) and the installed Bambu Studio macOS bundle. Elsewhere, pass `--studio` with the executable path and `--profiles` with the BBL profile directory to the builder. The verifier accepts `--studio` too.

```sh
uv run --locked --python 3.13 python src/build.py
uv run --locked --python 3.13 python src/guide.py
uv run --locked --python 3.13 python src/verify.py
```

Each command handles both sheets. Add `--sheet filament` or `--sheet quality` to the builder or the verifier for just one. The builder uses a temporary, isolated Studio data directory and a small virtual probe to populate stock H3C nozzle slots. It writes editable projects without sliced toolpaths. The guides are standalone and need no server. Their maps are drawn from the model geometry, so the markings always match the print. To regenerate the PDFs, print each guide at A4 landscape and 100% scale or run `uv run --python 3.13 --with playwright python src/guide.py --pdf --browser /path/to/chromium`.

The verifier checks the mesh union, first-layer cross section, bed bounds and part metadata. It slices each project, reads the actual paths and repeats after a Studio save with cached toolpaths removed. It reads the row shapes and tick marks back from the paths on both faces of the frame.

For the calibration sheet, checks include the nominal first-layer footprint, local extrusion ratios, overlap, bridge spans, roof layers, ironing and exposed solid infill. It also checks that each speed step is reached and not only commanded, that BF3 and BF4 really add plastic, and that like pads sit on identical infill.

For the filament test, it checks that each nozzle temperature starts with its own layer, that every patch averages its labelled flow with lengthwise lines on a closed layer, and that patches print slow to fast. It also checks the seven tile ratios, the open bridges and that the nozzle crosses every comb gap. Everything that is not a test must stay at or below 12 mm³/s, so a slow filament fails only where you look for it. Use `--geometry-only` to skip Studio.

Studio 02.09.02.65 logged `Invalid T command (T65535)` for the stock H3C machine end sequence on a control model and both sheets. Both sheet slices returned success with an empty plate warning field. The project retains the stock machine sequence. Review your own Studio preview before printing.
