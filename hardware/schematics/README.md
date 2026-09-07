# Schematics

**Author:** Ciprian Ștefan Pleșca
**License:** CERN-OHL-S v2 (see `../../LICENSE-HARDWARE`)

## What's here

- **`sensor_conditioning.kicad_sch`** — the sensor signal-conditioning circuit: Rogowski coil input → overvoltage protection (BAV99-style diode clamps) → AD8421 instrumentation amplifier → RC anti-aliasing filter → ADC output connector. Matches the components in `../bom.csv`.
- **`sensor_conditioning_preview.svg`** — a rendered preview of the schematic above, so you can see it without installing KiCad. The `.kicad_sch` file is the source of truth; regenerate the preview after any edit (see below).
- **`generator/`** — the Python scripts (`symbols.py`, `generate_schematic.py`, using the [`kiutils`](https://github.com/mvnmgrx/kiutils) library) that produced `sensor_conditioning.kicad_sch`. Kept in the repo so the schematic is reproducible and so the symbol definitions can be extended (e.g. for the shielding actuator drive circuit or the power supply circuit, both still not started - see below).

## Status

Electrically complete and verified for the sensor conditioning circuit. **Not yet started:** the shielding actuator drive circuit and the power supply circuit schematics.

## How this was validated

This schematic was not hand-written and eyeballed - it was generated programmatically and then checked against a real, locally-installed copy of KiCad 7.0.11 (`kicad-cli`), not just round-tripped through the Python library that generated it. That distinction mattered in practice: an early version parsed back fine through the generator library but was rejected outright by real KiCad ("Failed to load schematic file"), and a later version loaded fine but had three silent wiring bugs that only showed up in the exported netlist, not in a visual read of the diagram. See `CHANGELOG.md` for the specific bugs (a missing angle field in a coordinate token, a missing per-instance pin/project-path block, and two wires that geometrically passed through the "wrong" pin of a component on their way to the right one, silently shorting nets).

The validation procedure, in order:

1. `kicad-cli sch export svg sensor_conditioning.kicad_sch -o preview.svg` — confirms the file actually **loads** in real KiCad. This is not guaranteed just because a Python library was able to write and re-read the file.
2. Visual inspection of the rendered SVG.
3. `kicad-cli sch export netlist sensor_conditioning.kicad_sch -o check.net` — confirms every net contains exactly the components it should, pin by pin. This is the step that actually caught the wiring bugs; a schematic can look correct in a diagram while being electrically wrong.

KiCad 7.0.11 does not include a command-line ERC (electrical rules check) — that was added in KiCad 8. If you have KiCad 8+, running a full ERC pass (`kicad-cli sch erc`, or **Inspect → Electrical Rules Checker** in the GUI) before trusting this file further is a reasonable next step, and genuinely still worth doing - the netlist check above confirms connectivity, not the fuller set of rules ERC covers (e.g. driver conflicts, missing power-input flags).

## Known cosmetic limitations

Some component reference/value text labels overlap their own symbol body, particularly for rotated (horizontal) parts - the label offset used by the generator script is fixed and doesn't account for rotation. This is visual only, confirmed **not** to affect the actual netlist (see the validation procedure above) - but it does mean the diagram is less pleasant to read than a hand-placed one. Fixing label placement per rotation is a reasonable first contribution if you want to help (see `CONTRIBUTING.md`).

## Regenerating or extending this schematic

```bash
cd generator
pip install kiutils --break-system-packages
python3 generate_schematic.py
# writes ../sensor_conditioning.kicad_sch
```

To add a new schematic (e.g. the shielding actuator drive circuit), reuse the symbol builders in `generator/symbols.py` and the `SchematicBuilder` helper class in `generator/generate_schematic.py` - it handles pin-position math (including KiCad's library-to-sheet Y-axis flip) so new circuits don't have to rediscover that the hard way. Always re-run the validation procedure above on any new or edited schematic before trusting it - "the Python library could read it back" is not sufficient evidence that real KiCad can.

## Contributions

Contributions with additional schematics (shielding actuator drive, power supply), a fix for the label-overlap issue, or a real ERC pass under KiCad 8+ are welcome — see [`CONTRIBUTING.md`](../../CONTRIBUTING.md) in the project root.
