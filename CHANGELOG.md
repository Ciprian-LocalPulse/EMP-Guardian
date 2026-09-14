# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/) once a
first tagged release exists.

## [Unreleased]

### Added
- M3 mounting holes (4x per board, corner-inset) added to all three PCBs
  in `hardware/pcb/`, via `pcb_common.py`'s new `place_mounting_holes()`
  and a coarse `check_no_collision()` heuristic (center-to-center
  distance against every placed component - not real DRC, see
  `hardware/pcb/README.md`). `hardware/enclosure/generator/enclosure.scad`'s
  standoffs were updated to match the same 4mm inset (previously 3mm,
  uncoordinated - each was picked independently before either mounting
  holes or standoffs referenced the other), and each standoff now has a
  pilot hole sized for an M3 self-tapping screw rather than being a
  solid boss.
- `hardware/enclosure/enclosure.stl` — a real, dimensionally-validated
  shielded enclosure shell, generated from parametric OpenSCAD source
  (`hardware/enclosure/generator/enclosure.scad`). Sized from the actual
  board outlines in `hardware/pcb/generator/generate_*_pcb.py` (not
  estimated), with `assert()` checks in the model itself confirming all
  three boards fit within the internal cavity, plus a visual fit-check
  render (`enclosure_fit_check.png`) showing all three board footprints
  inside the cavity outline with no overlap. This is a simplified
  single-thickness shell confirming shape and fit - the real layered
  shielding wall construction remains the separate conceptual drawing at
  `assets/enclosure_cross_section.svg`; see `hardware/enclosure/README.md`
  for exactly what is and isn't covered by this 3D model.
- `hardware/pcb/sensor_conditioning.kicad_pcb`, `actuator_drive.kicad_pcb`,
  `power_supply.kicad_pcb` — real component footprints (loaded from the
  actual `kicad-footprints` package, not hand-drawn) placed on a board
  outline for all three circuits, with every pad's net assigned by
  copying verbatim from each circuit's already-validated schematic
  netlist. No copper routing yet - see `hardware/pcb/README.md` for
  exactly what "placement only" does and doesn't mean here, including a
  real, currently-unsolved gap: there is no `kicad-cli` command yet to
  export a PCB's net assignments back out for an automated diff against
  the schematic netlist, so the pad-to-net copying above was checked by
  manual review, not by the same tooling-backed diff used everywhere
  else in this project.
- Footprint properties added to every component in all three circuit
  schematics that didn't already have one (the sensor conditioning and
  power supply files previously only had footprints on their ICs) -
  needed as a prerequisite for the PCB work above. Verified this didn't
  change any schematic's netlist (same net count and membership before
  and after, re-checked with `kicad-cli sch export netlist`).
- `hardware/schematics/EMP-Guardian.kicad_sch` — the top-level hierarchical
  root sheet combining the three circuit schematics as sub-sheets, generated
  via `hardware/schematics/generator/generate_root_sheet.py`. Confirmed,
  via `kicad-cli`, that KiCad recursively exports all three sub-sheets from
  the root and that power nets (`+3V3`, `+12V`, `GND`) correctly span sheet
  boundaries through plain power-symbol name matching, with no hierarchical
  labels needed - e.g. the exported `GND` net contains components from all
  three sheets at once. No `.kicad_pro` project file is included - see
  `hardware/schematics/README.md` for why that's a deliberate omission,
  not an oversight.
- `hardware/schematics/power_supply.kicad_sch` — a real, KiCad-7-verified
  schematic for the power supply circuit (5V main input, diode-OR'd
  supercapacitor backup, AMS1117-3.3 LDO for +3V3, MC34063 boost converter
  for +12V), generated via `hardware/schematics/generator/generate_power_schematic.py`.
  Component values for the boost converter's external parts (inductor,
  timing cap, current-sense resistor, feedback divider) are representative
  starting points, explicitly not computed from datasheet design equations
  for a specific load current - see `hardware/schematics/README.md`.
- `hardware/schematics/actuator_drive.kicad_sch` — a real, KiCad-7-verified
  schematic for the shielding actuator drive circuit (MCU control signal →
  inverting TC4429 gate driver → back-to-back N-MOSFET bidirectional
  disconnect switch → protected line in/out), generated via
  `hardware/schematics/generator/generate_actuator_schematic.py`. Polarity
  (inverting driver) and the gate pull-down's reference node (the switch's
  own common-source node, not chassis GND) are both deliberate design
  choices tied to `firmware/src/shield_control.c`'s GPIO polarity and to
  the fail-safe-defaults-to-protected principle - see
  `hardware/schematics/README.md` for the reasoning.
- `hardware/schematics/sensor_conditioning.kicad_sch` — a real, KiCad-7-verified
  schematic for the sensor conditioning circuit (Rogowski coil input →
  overvoltage protection → AD8421 instrumentation amplifier → RC anti-aliasing
  filter → ADC output), generated programmatically via
  `hardware/schematics/generator/` (Python + `kiutils`) so it's reproducible.
- `firmware/include/hal.h` — a single hardware-abstraction contract
  (`emp_hal_board_init`, `emp_detector_hal_read_adc`, `emp_hal_gpio_write`,
  `emp_hal_delay_ms`, `emp_hal_uart_init`, `emp_hal_uart_write`) that every
  board port now implements against.
- `firmware/src/app.c` / `app.h` — the portable init/step application loop,
  identical across every board. `firmware/src/main.c` is now board-agnostic
  and simply drives this loop.
- `firmware/boards/stm32/hal_stm32.c`, `firmware/boards/rp2040/hal_rp2040.c`,
  and `firmware/boards/esp32/hal_esp32.c` — reference HAL ports for STM32
  (STM32Cube HAL), RP2040 (Pico SDK), and ESP32 (ESP-IDF).
- `software/calculator/emp_calculator.py` — a dependency-free engineering
  calculator (skin depth, shielding effectiveness across multiple named
  materials, Rogowski coil sensitivity, latency budget, E1-style waveform
  modeling), unit-tested against known reference values.
- `assets/system_block_diagram.svg`, `assets/enclosure_cross_section.svg`,
  `assets/rogowski_sensor_mount.svg` — technical reference diagrams,
  cross-linked from the relevant docs and from the calculator's functions.
- `docs/WHITEPAPER.md` — a publication-style paper documenting the system's
  design rationale, governing physics, and detection theory, with an
  explicit distinction between what is implemented/verified and what
  remains a design assumption.
- `docs/future_work.md` — tracks research directions (ML-based classifiers,
  fleet-level correlation, the SE "B" correction term) explicitly marked
  as not implemented, so scope discussions don't inflate what the current
  firmware actually does.
- `firmware/tests/hal_mock.c` — a shared HAL mock for host-side unit tests.
- `firmware/tests/test_shield_control.c` and `firmware/tests/test_app.c` —
  new unit/integration tests covering the shielding actuator and the full
  init/step orchestration (detector → shield → comms).
- `firmware/Makefile` — reworked to build per-board (`make BOARD=stm32`,
  `make BOARD=rp2040`) and to run the full host test suite (`make test`).
- `CHANGELOG.md`, `SUPPORT.md`, `.gitignore`, `.editorconfig`,
  `.github/ISSUE_TEMPLATE/`, `.github/PULL_REQUEST_TEMPLATE.md`,
  `.github/workflows/ci.yml`.

### Changed
- `firmware/src/emp_detector.c`, `firmware/src/shield_control.c`,
  `firmware/src/comms.c` — now call exclusively through `hal.h` instead of
  ad-hoc `extern` declarations.
- `README.md` — repository structure and quick-start sections updated to
  reflect `firmware/boards/`, `firmware/include/`, and the new test targets.

### Fixed
- The repository structure diagram in `README.md` referenced
  `.github/workflows/ci.yml` before that file actually existed; it now does.
- Four distinct bugs found while generating `sensor_conditioning.kicad_sch`,
  each caught only by validating against a real, locally-installed KiCad
  7.0.11 (`kicad-cli`) rather than trusting that the Python generator
  library could read back its own output:
  1. Symbol library entries need graphics and pins in two separate
     sub-units (`<name>_0_1` graphics-only, `<name>_1_1` pins-only) - a
     single combined unit round-tripped through the library fine but was
     silently rejected by real KiCad ("Failed to load schematic file").
  2. Every `(at X Y ...)` position token for a symbol property needs an
     explicit angle value (even `0`) - omitting it (letting it default to
     "no angle") produced a 2-number token that also failed to load,
     despite being syntactically valid S-expression.
  3. KiCad flips the Y-axis when placing a library symbol onto a sheet
     (library Y-up vs. sheet Y-down). Invisible for symmetric 2-pin parts
     (resistors, diodes) since it just swaps which numbered pin ends up
     "on top" without changing what the circuit means; not invisible for
     an asymmetric multi-pin IC (AD8421), where it silently routed wires
     to the wrong physical pin. Caught by diffing the exported netlist
     against the intended connections, not by looking at the diagram.
  4. Two wire paths geometrically passed directly through a component's
     *other* pin on their way to the intended one (both pins on the same
     row/column), silently shorting that pin to the wrong net. Fixed by
     routing to the nearer pin first and by reordering an L-shaped wire's
     horizontal/vertical segments so the path no longer crosses the other
     pin's exact coordinate.
- A fifth bug, of the same "looks right, isn't" kind, found while
  generating `actuator_drive.kicad_sch`: an extra wire meant to give the
  gate pull-down resistor a ground reference instead tied the MOSFET
  switch's own common-source node (`SW_COM`) directly to chassis GND,
  which would have permanently grounded the protected line's return path
  through the switch - defeating the point of an isolating disconnect
  switch. Caught the same way as the others: by diffing the exported
  netlist against the intended connections, not by looking at the
  diagram. See `hardware/schematics/README.md` for why `SW_COM` needs to
  stay un-grounded and what the pull-down is actually referenced to
  instead.
- A sixth bug, found while generating `power_supply.kicad_sch`: the
  MC34063 boost converter's current-sense comparator input (pin 7, IPK)
  was left completely unconnected - a real pin, needed for the current
  limit to function, simply forgotten rather than miswired. Fixed by
  tying it to the same node as the switch-emitter/current-sense-resistor
  junction (pin 2), which is where it belongs per the datasheet's
  standard application circuit. Same detection method as the other five:
  the netlist showed an `unconnected-(...)` entry for a pin that should
  never be unconnected in a working design.

## [0.1.0] — initial public release

- Initial detection firmware (dual-criterion state machine: adaptive
  amplitude threshold + rate-of-rise), shielding actuator control, and
  UART event reporting.
- Monitoring application and REST API (`software/monitor`, `software/api`).
- Hardware documentation: schematics/PCB/enclosure placeholders, BOM.
- SPICE simulation of a representative EMP pulse
  (`simulation/spice/emp_pulse_sim.sp`).
- Project documentation: architecture, theory of operation, hardware specs,
  threat model, test procedures, compliance notes, user manual.
