# H3C calibration sheet

[**Bambu Studio project**](print/H3C-04.3mf) · [**Offline inspection guide**](print/H3C-guide.html) · [**A4 worksheet**](output/pdf/H3C-map.pdf) · [**All values as CSV**](print/H3C-values.csv)

One connected sheet for the **Bambu Lab H3C with a standard 0.4 mm nozzle**. The 104 marked positions cover 19 comparisons and four dimensional gauges. A three-layer frame holds the samples together. The raised codes sit on the rails so the test faces stay clear.

![Top view of the connected H3C sheet, with IT1 by the corner eyelet and the gauges at bottom right](docs/plate.png)

| Sheet | Layers | Studio estimate with Bambu PLA Matte |
| --- | --- | --- |
| 254.7 × 145.6 × 2.0 mm | 10 × 0.20 mm | 27.34 g · 1 h 23 min model · 1 h 30 min including startup |

These are slice estimates from Bambu Studio 02.09.02.65. Physical print quality, adhesion and one-piece removal still need a bench test.

## Print

1. Set K-factor and global filament flow manually for the spool. Keep both fixed. The sheet varies **local** first-layer, top, bridge and ironing flow.
2. Download the 3MF and open it **as a project** in Studio. Expect one plate, one assembly and 105 parts including the frame. Importing geometry alone loses the test settings. Leave the parts together at 100% scale.
3. Choose your calibrated filament preset and actual plate. The project starts with Bambu PLA Matte and Textured PEI. Keep the project process changes, including 0.20 mm first and normal layers, Arachne, one wall, zero elephant foot compensation, and no supports, brim, skirt or prime tower. Keep global ironing off. It is enabled on individual parts.
4. Slice by layer. Check the **Line Type** preview for the connected first layer, exposed solid infill on layer 4, ironing on layer 7 and open bridges on layer 8. In **Speed**, verify BS1–BS4 differ. A filament bridge-speed override can flatten this sweep. Filament cooling and volumetric limits can also cap speeds.
5. Let the plate cool, flex it gently and support the long rails as the sheet releases. Avoid pulling by the small eyelet or a sample. Printer startup purge lines are separate from the model.

## Read the sheet

With the codes upright, the eyelet is at the upper left. Each code identifies the pad **directly above it**. Download and open the HTML guide locally, enter a code or click a pad, then pick your preferred result in each group. Export the picks before starting a different spool. For the underside, flip left to right and choose **Underside** in the guide. The eyelet moves to the upper right.

Start with the plate side, then check the exposed infill, bridges, plain top surfaces and finally ironing. Use low, angled light to see ridges. Compare against the reference sample before changing a process setting.

| Mark | Codes | What to compare |
| --- | --- | --- |
| Cross | FL1–5, BP1–4 | First-layer ratio 0.92–1.08× and four bottom patterns. Inspect the underside for open seams or ploughed lines. |
| Cross | EF1–5 | First-layer insets of 0, 0.05, 0.10, 0.15 and 0.20 mm per side. Feel the straight sides away from the connector. Pick the smallest correction that removes the lip. |
| Cross | OL1–8 | Infill/wall overlap from 5% to 40% in 5-point steps. Both faces use Monotonic. Look for a closed joint without a bead. |
| Diamond | SI1–4, SS1–4, SP1–4 | Internal solid infill width, speed and pattern. The last layer is exposed solid infill. Check for gaps, scars and rough turns. |
| Triangle | IB1–4 | A two-layer roof over 8%, 14%, 20% and 26% sparse rectilinear infill. Choose the lightest support that hides the spans. |
| Triangle | BF1–4, BS1–4 | Inspect the underside of the 10 mm spans. BF varies flow at 35 mm/s. BS varies speed at 1.00× flow. Reject sag, broken strands and weak ends. |
| Square | TF1–5, TS1–5, TW1–5 | Top flow, speed and width over infill. TF3 is 1.00×. Check centers before edges. |
| Square | TP1–5, ML1–5, TL1–5 | Top pattern, Monotonic line travel extension, and one to five roof layers. Separate edge pinholes from dips over infill. |
| Circle | IT1–16, IS1–4, IP1–4 | Ironing speed × flow, spacing and pattern. Compare to IP1 with ironing off. IS3 uses the H3C Standard ironing values. |
| Hexagon | DT1–4 | Measure the 10 mm exteriors and 6 mm openings above the first layer. Read the 0.20–0.50 mm slots and 0.42–1.20 mm fins left to right. |

### Ironing matrix

All 16 pads use rectilinear ironing at 0.19 mm spacing. For example, **IT11** means 38 mm/s and 24% flow. Start with the smoothest even sheen and check edges for buildup.

| Flow ↓ / Speed → | 25 mm/s | 32 mm/s | 38 mm/s | 45 mm/s |
| --- | --- | --- | --- | --- |
| 12% | IT1 | IT2 | IT3 | IT4 |
| 18% | IT5 | IT6 | IT7 | IT8 |
| 24% | IT9 | IT10 | IT11 | IT12 |
| 30% | IT13 | IT14 | IT15 | IT16 |

IS1–4 compare 0.13, 0.16, 0.19 and 0.22 mm spacing at 40 mm/s and 24% flow. IP2–4 compare Rectilinear at a 0° direction setting, Archimedean Chords and Concentric. IS3 supplies the 45° rectilinear comparison. Combine your picks in a copy of your normal process and check a representative part. Changing spacing, top flow or roof thickness can change the best ironing result.

### What transfers to a normal profile

- **EF** uses modeled insets on the exposed first-layer edges because Studio applies compensation to an entire object. Transfer the winning inset as a starting value for elephant foot compensation. Narrow features may respond differently. Do not apply it to the test sheet itself.
- **IB** changes the density supporting the roof. Studio does not offer the same independent internal bridge density sweep shown in the Kobra S1 example.
- **FL, TF and ML** can require Develop mode for manual entry. The project already contains the overrides. Studio can merge regions with different top flow or travel extension. The TF and ML speeds span 100.001–100.010 mm/s so each remains distinct after saving. Round to 100 mm/s on ordinary parts.
- The selected settings are candidates. Short paths may never reach full commanded speed. Temperature, cooling, retraction, maximum volumetric rate and first-layer speed need separate controlled tests. This sheet samples the area it occupies and cannot measure bed leveling across the entire plate.

See [the Kobra S1 and Bambu design comparison](docs/references.md) for the source previews, limitations and implementation choices.

## Rebuild and verify

The ready-made 3MF needs no generator. To modify it, edit [the catalog](src/catalog.py) and [the geometry](src/geometry.py). The following commands use [uv](https://docs.astral.sh/uv/) and the installed Bambu Studio macOS bundle. Elsewhere, pass `--studio` with the executable path and `--profiles` with the BBL profile directory to the builder. The verifier accepts `--studio` too.

```sh
uv run --locked --python 3.13 python src/build.py
uv run --locked --python 3.13 python src/guide.py
uv run --locked --python 3.13 python src/verify.py
```

The builder uses a temporary, isolated Studio data directory and a small virtual probe to populate stock H3C nozzle slots. It writes an editable project without sliced toolpaths. The guide is standalone and needs no server. To regenerate the PDF, print the guide at A4 landscape or run `uv run --python 3.13 --with playwright python src/guide.py --pdf --browser /path/to/chromium`.

The verifier checks the mesh union, first-layer cross section, bed bounds, part metadata and 4 × 4 matrix. It slices the project, reads the actual paths and repeats after a Studio save with cached toolpaths removed. Checks include the nominal first-layer footprint, label locations, local extrusion ratios, overlap, bridge spans, roof layers, ironing and exposed solid infill. Use `--geometry-only` to skip Studio.

Studio 02.09.02.65 logged `Invalid T command (T65535)` for the stock H3C machine end sequence on a control model and this sheet. Both sheet slices returned success with an empty plate warning field. The project retains the stock machine sequence. Review your own Studio preview before printing.
