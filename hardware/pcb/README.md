# PCB Layouts

**Author:** Ciprian Ștefan Pleșca
**License:** CERN-OHL-S v2 (see `../../LICENSE-HARDWARE`)

## What's here

Three PCB files, one per circuit schematic in [`hardware/schematics/`](../schematics/), each with **real component footprints placed on a board outline** — not just a schematic-level BOM. **No copper routing yet** — that's a deliberately separate, not-yet-done step (see "Status" below).

- **`sensor_conditioning.kicad_pcb`** — 15 component footprints + 4 M3 mounting holes, 70×45mm outline.
- **`actuator_drive.kicad_pcb`** — 9 component footprints + 4 M3 mounting holes, 65×45mm outline.
- **`power_supply.kicad_pcb`** — 14 component footprints + 4 M3 mounting holes, 90×55mm outline. Does **not** include BT1 (the backup supercapacitor) — see "Known limitations" below for why.
- **`*_preview.svg`** — rendered previews of each board above, so you can see them without installing KiCad.
- **`generator/`** — the Python scripts (`pcb_common.py`, `generate_sensor_pcb.py`, `generate_actuator_pcb.py`, `generate_power_pcb.py`, using [`kiutils`](https://github.com/mvnmgrx/kiutils)) that produced all three boards. Self-contained — no dependency on `hardware/schematics/generator/`, despite living in a sibling directory to it.

## Status

Component placement is complete and verified for all three boards (see "How this was validated" below). **Not yet done:** copper routing, ground plane / power plane strategy, silkscreen/courtyard collision review, a routed Gerber export, and DRC (design rule check) under KiCad 8+ (KiCad 7.0.11's `kicad-cli` doesn't include DRC — same situation as ERC for schematics).

## Real footprints, not placeholders

Every footprint placed here was **loaded from the actual `kicad-footprints` package** (version 7.0.11-1, confirmed installed and the specific `.kicad_mod` files confirmed present before being referenced), the same way `hardware/schematics/generator/symbols.py` loads real library symbols instead of hand-drawing approximations. Concretely:

| Component type | Real KiCad footprint used |
|---|---|
| Resistors, most capacitors | `Resistor_SMD:R_0805_2012Metric`, `Capacitor_SMD:C_0805_2012Metric` |
| Small diodes | `Diode_SMD:D_SOD-123` |
| 2-pin connectors | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` |
| 8-pin ICs (AD8421, TC4429, MC34063) | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` |
| LDO regulator (AMS1117-3.3) | `Package_TO_SOT_SMD:SOT-223-3_TabPin2` |
| Power MOSFETs (IRFZ44N) | `Package_TO_SOT_THT:TO-220-3_Vertical` |
| Boost inductor | `Inductor_SMD:L_7.3x7.3_H4.5` |

## Known limitations

- **BAV99 simplification carries over from the schematic:** D1-D4 on the sensor conditioning board are each placed as an independent SOD-123 footprint. A real BAV99 is a single SOT-23 package containing two diodes — this board doesn't reflect that physical packaging, same simplification already documented in `hardware/schematics/README.md`.
- **BT1 (supercapacitor) is not physically placed** on `power_supply.kicad_pcb`. Its footprint depends entirely on the specific part chosen (supercapacitor packages vary widely in size), which hasn't been picked yet — see `../bom.csv`'s note on BT1. The nets it connects to are still defined and present on D2's and RCHG's pads, ready for it once a part is chosen.
- **TO-220 MOSFET pad-to-pin mapping is a datasheet assumption, not something the footprint file itself confirms** — see `generator/generate_actuator_pcb.py`'s comment on this for exactly what to verify before fabrication.
- **Mounting hole collision checking is a coarse heuristic, not real DRC.** Each board's 4 M3 mounting holes (4mm corner inset) are checked against every component's center point with a flat 3mm minimum-distance rule (`pcb_common.py`'s `check_no_collision()`) - it caught nothing on any of the three boards, but a center-to-center distance check can miss a real courtyard overlap between an off-center pad and a hole, or a large component whose body extends well past its center point. Confirmed additionally by eye in each board's rendered SVG, but neither check is a substitute for real DRC (see below).
- **Placement is not yet routing-optimized.** Components are laid out to mirror each schematic's logical left-to-right signal flow (for readability when comparing board to schematic), not to minimize trace length or crossing count. Expect to move things around once routing starts.

## How this was validated

Same discipline as the schematics, adapted to what's actually checkable without routed copper: every board was checked against a real, locally-installed copy of KiCad 7.0.11 (`kicad-cli`), not just round-tripped through the Python library that generated it.

1. `kicad-cli pcb export svg <file>.kicad_pcb -o preview.svg --layers F.Cu,Edge.Cuts,F.SilkS,F.Fab` — confirms the file **loads** in real KiCad. Note `--layers` is required for this command (unlike the schematic equivalent) — omitting it fails with "At least one or more layers must be specified", which is about the export command, not a defect in the file.
2. Visual inspection of the rendered SVG — confirms footprints render with sane courtyards, silkscreen reference designators, and no obviously overlapping parts.
3. `kicad-cli pcb export pos <file>.kicad_pcb -o check.pos` — confirms every footprint is recognized with its correct real package name, position, and value; a quick way to catch a wrong or missing footprint reference.
4. Net assignments on every pad were **copied verbatim from each schematic's already-validated netlist** (see `hardware/schematics/README.md`), not re-derived by hand — re-deriving connectivity from memory is exactly the kind of step that introduced bugs earlier in this project's schematic work (see `CHANGELOG.md`). There is currently no `kicad-cli` command to export a PCB's net assignments back out for an automated diff against the schematic netlist the way there is for schematics — this is a real gap in this project's validation coverage, not a solved problem, and manual review remains the only check until DRC/netlist-compare tooling is available (KiCad 8+).

## Regenerating or extending these boards

```bash
cd generator
pip install -r requirements.txt
python3 generate_sensor_pcb.py     # writes ../sensor_conditioning.kicad_pcb
python3 generate_actuator_pcb.py   # writes ../actuator_drive.kicad_pcb
python3 generate_power_pcb.py      # writes ../power_supply.kicad_pcb
```

To add a new board, reuse `generator/pcb_common.py`'s `place_footprint()` and `assign_pad_net()` helpers, and pull net names/pad assignments directly from the corresponding schematic's validated `kicad-cli sch export netlist` output — not from re-reading the schematic diagram. **Always re-run the full validation procedure above on any new or edited board before trusting it.**

## Contributions

Contributions with copper routing, a ground plane strategy, a DRC pass under KiCad 8+, an automated netlist-vs-PCB comparison tool (see the gap noted above), or a chosen BT1 part (and its footprint) are welcome — see [`CONTRIBUTING.md`](../../CONTRIBUTING.md) in the project root.
