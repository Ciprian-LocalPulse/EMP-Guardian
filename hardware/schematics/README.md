# Schematics

**Author:** Ciprian Ștefan Pleșca
**License:** CERN-OHL-S v2 (see `../../LICENSE-HARDWARE`)

## What's here

- **`EMP-Guardian.kicad_sch`** — the top-level hierarchical root sheet. Open this one first: it places the three circuit schematics below as sub-sheets, and is the file to use if you want to see (or eventually build) the whole system as one project.
- **`sensor_conditioning.kicad_sch`** — Rogowski coil input → overvoltage protection (BAV99-style diode clamps) → AD8421 instrumentation amplifier → RC anti-aliasing filter → ADC output connector.
- **`actuator_drive.kicad_sch`** — MCU control signal → inverting gate driver (TC4429) → back-to-back N-channel MOSFET bidirectional disconnect switch → protected line in/out. Drives the shielding actuator that `firmware/src/shield_control.c` commands via `emp_hal_gpio_write()`.
- **`power_supply.kicad_sch`** — 5V DC main input, diode-OR'd supercapacitor backup, feeding an AMS1117-3.3 LDO (+3V3 rail, for the MCU and the sensor conditioning circuit) and an MC34063 boost converter (+12V rail, for the actuator drive circuit's gate driver).
- **`*_preview.svg`** — rendered previews of each schematic above, so you can see them without installing KiCad. The `.kicad_sch` files are the source of truth; regenerate previews after any edit (see below).
- **`generator/`** — the Python scripts (`symbols.py`, `generate_schematic.py`, `generate_actuator_schematic.py`, `generate_power_schematic.py`, `generate_root_sheet.py`, using the [`kiutils`](https://github.com/mvnmgrx/kiutils) library) that produced all four files. Kept in the repo so they're reproducible and so the symbol library (resistor, capacitor, diode, connector, MOSFET, inductor, and a generic multi-pin IC builder) can be reused for future work (PCB layout, for one - still not started).

Each of the three circuit sheets uses reference designators starting from U1/C1/J1/J2 independently - see `../bom.csv`, which lists components grouped by which schematic file they belong to, to avoid ambiguity. Power nets (`+3V3`, `+12V`, `GND`) are the same net across all three sheets automatically, via KiCad's project-wide power-symbol name matching - confirmed by exporting the netlist from the root sheet and checking that e.g. `GND` contains components from all three files at once (see "How this was validated" below). No hierarchical labels were needed for this to work.

**No `.kicad_pro` project file is included.** Every other file in this directory was validated against real KiCad via `kicad-cli` (see below) - a `.kicad_pro` can't be validated that way (there's no `kicad-cli project ...` command), and this project doesn't yet have a PCB, which is most of what a project file configures. Opening `EMP-Guardian.kicad_sch` directly in the KiCad GUI works and will offer to create a project file for you - that's normal, standard KiCad behavior, not a gap here.

## Status

Electrically complete and verified for all three circuits (sensor conditioning, actuator drive, power supply) and for the hierarchical root sheet combining them. **Not yet done:** PCB layout, and a `.kicad_pro` project file (see above for why that's not just an oversight).

## Why the actuator drive circuit is wired the way it is

This isn't an arbitrary MOSFET-and-driver circuit - two design decisions are load-bearing and worth understanding before changing anything:

1. **The gate driver is inverting (TC4429), not non-inverting.** `shield_control.c` drives the control GPIO **low** at idle (`shield_control_init()`) and **high** to activate protection (`shield_control_activate()`). The disconnect switch needs to be **closed** (protected equipment connected, normal operation) when idle, and **open** (disconnected) when activated. An inverting driver is what makes GPIO-low → switch-closed and GPIO-high → switch-open line up correctly. Swapping in a non-inverting driver would silently invert this - the equipment would be disconnected during normal operation and connected during an actual event, which is backwards.

2. **The gate pull-down resistor (RPD) is referenced to the switch's own common-source node (`SW_COM`), not to chassis GND.** This was an actual bug in an earlier version of this script, caught by the same netlist-diffing procedure described below - an extra wire accidentally tied `SW_COM` straight to GND, which would have permanently grounded the protected line's return path through the switch, defeating the point of an isolating disconnect switch. With the bug fixed, the fail-safe behavior still holds: if the driver's own +12V supply is lost, the driver output goes high-impedance, RPD pulls the gate to `SW_COM`'s own potential (not to some external GND), giving Vgs = 0 and both MOSFETs OFF - disconnected, protected - independent of where `SW_COM` itself happens to float relative to chassis ground.

**Two MOSFETs, not one:** a single N-channel MOSFET's body diode still conducts in one direction even with the channel fully off. Since this switch needs to block a transient of unknown polarity, two MOSFETs are wired back-to-back (common source, gates tied together) so the pair blocks current in both directions - standard practice for bidirectional disconnect/load-switch circuits, not over-engineering.

## Why the power supply circuit is wired the way it is

- **The supercapacitor backup is diode-OR'd onto VSYS, not switched.** Two Schottky diodes (D1 from the main 5V input, D2 from the supercap) both feed the same VSYS node; whichever source is at the higher voltage supplies the load automatically, with no active switching logic to fail. This is deliberately simple over deliberately efficient - the diode drops cost a bit of voltage margin, which is why VSYS feeds a boost converter (tolerant of a lower, sagging input) rather than assuming a clean, fixed 5V downstream.
- **The backup charge path is passive** (VSYS → RCHG → supercap), with no overcharge protection beyond the supercap's own tolerance and RCHG's current limiting. This is a real, load-bearing limitation, not an oversight - see `../bom.csv`'s note on BT1 and check your specific supercapacitor's datasheet before relying on this circuit as-is.
- **The MC34063 boost converter's external component values (L1, CT, RSC, the RFB1/RFB2 divider) are representative starting points**, not values computed from the datasheet's design equations for a specific load current - see this circuit's generator script docstring (`generator/generate_power_schematic.py`) for exactly what that means before you build this.

## How these were validated

None of these schematics were hand-written and eyeballed - all were generated programmatically and then checked against a real, locally-installed copy of KiCad 7.0.11 (`kicad-cli`), not just round-tripped through the Python library that generated them. That distinction mattered in practice, four times: building the sensor conditioning circuit surfaced three bugs that only showed up in the exported netlist (not in a visual read of the diagram), building the actuator drive circuit surfaced a fourth (a stray wire that would have grounded a node that needed to stay isolated), building the power supply circuit surfaced a fifth (a real IC pin left entirely unconnected), and combining all three into `EMP-Guardian.kicad_sch` needed the same rigor applied to a different question - not "is this circuit wired correctly" but "do the three separately-correct circuits actually connect to each other correctly across sheet boundaries." See `CHANGELOG.md` for the full list.

The validation procedure, in order, for any schematic in this directory:

1. `kicad-cli sch export svg <file>.kicad_sch -o preview.svg` — confirms the file actually **loads** in real KiCad. Not guaranteed just because a Python library was able to write and re-read the file. Run on `EMP-Guardian.kicad_sch`, this recursively exports all three sub-sheets too - a working sign that the hierarchy itself is intact, not just the root page.
2. Visual inspection of the rendered SVG.
3. `kicad-cli sch export netlist <file>.kicad_sch -o check.net` — confirms every net contains exactly the components it should, pin by pin. This is the step that actually caught every bug found so far; a schematic can look correct in a diagram while being electrically wrong. Run on `EMP-Guardian.kicad_sch`, this is what actually confirms cross-sheet connectivity - e.g. checking that the exported `GND` net contains components from all three sheets at once, and that `+3V3`/`+12V` correctly span the sheet that generates each rail and the sheet(s) that consume it, with no hierarchical labels involved.

KiCad 7.0.11 does not include a command-line ERC (electrical rules check) — that was added in KiCad 8. If you have KiCad 8+, running a full ERC pass (`kicad-cli sch erc`, or **Inspect → Electrical Rules Checker** in the GUI) before trusting any of this further is a reasonable next step, and genuinely still worth doing - the netlist check above confirms connectivity, not the fuller set of rules ERC covers (e.g. driver conflicts, missing power-input flags, unconnected no-connect pins that aren't actually marked as such).

## Known cosmetic limitations

Some component reference/value text labels overlap their own symbol body, particularly for rotated (horizontal) parts and for the multi-pin IC symbols (AD8421, TC4429) - the label offset used by the generator script is fixed and doesn't account for rotation. This is visual only, confirmed **not** to affect the actual netlist (see the validation procedure above) - but it does mean the diagrams are less pleasant to read than hand-placed ones. Fixing label placement per rotation is a reasonable first contribution if you want to help (see `CONTRIBUTING.md`).

The MOSFET symbol drawn by `symbols.py`'s `make_nmos_symbol()` is simplified (no body-diode arrow, unlike IEC-standard artwork) - functionally unambiguous (3 clearly labeled pins: G, D, S) but not datasheet-style artwork.

## Regenerating or extending these schematics

```bash
cd generator
pip install -r requirements.txt
python3 generate_schematic.py            # writes ../sensor_conditioning.kicad_sch
python3 generate_actuator_schematic.py   # writes ../actuator_drive.kicad_sch
python3 generate_power_schematic.py      # writes ../power_supply.kicad_sch
python3 generate_root_sheet.py           # writes ../EMP-Guardian.kicad_sch
```

Regenerate the root sheet after regenerating any of the three sub-sheets - it references them by filename only, but re-running it also gets you fresh sheet UUIDs, and any future addition to the hierarchy (a fourth sub-sheet, say) belongs in `generator/generate_root_sheet.py`, following the same `make_sheet()` pattern already there. For a genuinely new circuit (not yet one of the four files here), reuse the symbol builders in `generator/symbols.py` (including `make_generic_ic_symbol()` for any new multi-pin part) and the `SchematicBuilder` helper class in `generator/generate_schematic.py` - it handles pin-position math (including KiCad's library-to-sheet Y-axis flip) so new circuits don't have to rediscover that the hard way. **Always re-run the full validation procedure above on any new or edited schematic before trusting it** - "the Python library could read it back" is not sufficient evidence that real KiCad can, and "the diagram looks right" is not sufficient evidence that the netlist is correct.

## Contributions

Contributions with a fix for the label-overlap issue, a real ERC pass under KiCad 8+, PCB layout work, or a `.kicad_pro` project file someone has actually opened in the KiCad GUI to confirm it works are welcome — see [`CONTRIBUTING.md`](../../CONTRIBUTING.md) in the project root.
