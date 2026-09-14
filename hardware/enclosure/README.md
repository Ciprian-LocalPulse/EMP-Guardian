# Enclosure / Shielded Housing

**Author:** Ciprian Ștefan Pleșca
**License:** CERN-OHL-S v2 (see `../../LICENSE-HARDWARE`)

## What's here

- **`enclosure.stl`** — a real, watertight 3D solid (confirmed manifold by OpenSCAD/CGAL, not just "didn't crash" — see "How this was validated" below), sized to physically fit all three PCBs in [`hardware/pcb/`](../pcb/) with standoffs and a cable entry.
- **`enclosure_preview.png`** — rendered preview of the closed enclosure with its lid shown separated above (as it would sit when open).
- **`enclosure_fit_check.png`** — the actual fit validation: a top-down view showing all three board footprints (gold = power supply, green = sensor conditioning, red = actuator drive) inside the internal cavity outline, confirming visually that they fit without overlapping.
- **`generator/enclosure.scad`** — the parametric [OpenSCAD](https://openscad.org/) source that produced the STL. Every board dimension in this file is copied from `hardware/pcb/generator/generate_*_pcb.py`'s actual board outlines, not estimated separately — if a board's size changes, this file's dimensions need to be updated to match, and re-validated (see below).

## Status

A real, dimensionally-validated shell (outer box + separate lid, standoffs, one cable gland hole) exists and is confirmed to fit all three PCBs. **This is a first-pass mechanical concept, not a finished enclosure design.** Explicitly not done yet: the layered shielding wall construction shown conceptually in [`assets/enclosure_cross_section.svg`](../../assets/enclosure_cross_section.svg) (this STL is a single-thickness simplified shell — see "What this model is and isn't" below), a lid latch/fastening mechanism, ventilation (if needed), mounting the enclosure itself to anything, and — like everything else in `hardware/` — physical fabrication and hardware validation. See `docs/future_work.md` and `MANIFESTO.md` for this project's general stance on what "not yet done" means here.

## What this model is and isn't

This is a genuine, dimensionally-checked mechanical model — not a placeholder. But it captures **shape and fit**, not **shielding performance**:

- The wall is modeled as a single 3mm thickness for the 3D shape. The real shielding wall construction — copper sheet + structural steel + conductive gasket at every seam — is detailed separately in `assets/enclosure_cross_section.svg`, cross-referenced from `docs/hardware_specs.md`. This STL does not attempt to model that layered construction in 3D; treat the two documents together, not this one alone, when reasoning about actual EMP attenuation.
- The single cable gland hole is a plain round cutout — it does **not** model the waveguide-below-cutoff bushing detailed in the cross-section drawing. A real build needs that detail at the cable entry, not a bare hole.
- Standoff positions (4mm inset from each board's corners, with a 2.5mm pilot hole for an M3 self-tapping screw) are coordinated with the real M3 mounting holes placed on each PCB in `hardware/pcb/` — both use the same 4mm inset constant, kept in sync manually across the two generator scripts (`hardware/pcb/generator/pcb_common.py`'s `place_mounting_holes()` and this file's `board_standoffs()`), not automatically derived from a single shared source. If one changes, the other needs a matching edit and re-validation.
- Wall thickness, standoff height, and clearances are reasonable starting assumptions for a 3D-printed prototype shell, not values derived from a structural or thermal analysis.

## How this was validated

Same discipline as the rest of `hardware/`, adapted to what OpenSCAD's CLI actually offers to check:

1. **The three real board dimensions are hard-coded constants at the top of `enclosure.scad`**, copied from the PCB generator scripts, not re-measured or estimated by eye — the same "copy the source of truth verbatim" discipline used when copying netlists into the PCB net-assignment scripts (see `hardware/pcb/README.md`).
2. **The internal cavity size is computed from those constants** (not chosen first and hoped to be big enough), by summing the actual board layout with fixed margins.
3. **`assert()` statements in the model itself** check that every board's computed position stays within the internal cavity bounds — OpenSCAD aborts the render with an error, rather than silently producing a model where a board pokes through a wall, if a future edit breaks the fit. This is the closest equivalent, for a mechanical model, to the fail-loud pattern already used in the Python generator scripts (`pcb_common.py`'s `assign_pad_net()`, for instance).
4. **The rendered STL was confirmed manifold** — OpenSCAD's CGAL backend reports geometry as "Simple: yes" for this model, meaning the solid is well-formed (no self-intersections, no non-manifold edges) - a real geometric validity check, not just successful file generation.
5. **The fit was confirmed visually, not just numerically** — `enclosure_fit_check.png` renders the internal cavity boundary alongside all three board footprints at their real positions (see "What's here" above), specifically because a passing `assert()` only proves the numbers are internally consistent, not that a human would agree the layout makes sense.

**What this validation does NOT cover:** wall thickness adequate for 3D-printing or structural loads, whether components mounted on the boards (tall parts like the TO-220 MOSFETs or the boost inductor) actually clear the lid at the assumed `component_clearance` height, thread engagement for any real fastener, or manufacturability of the standoff/lid-lip geometry on a specific printer. Treat this as a checked concept model, not a print-ready file.

## Regenerating or extending this model

```bash
cd generator
openscad -o ../enclosure.stl enclosure.scad

# Closed-enclosure preview (requires Xvfb in a headless environment - see below)
xvfb-run -a openscad --autocenter --viewall --projection=ortho \
    -o ../enclosure_preview.png --imgsize=1400,1000 enclosure.scad

# Fit-check view (pass validation_view=true to render the internal cavity
# outline and board placeholders instead of the solid shell)
xvfb-run -a openscad -D "validation_view=true" --autocenter --viewall \
    --projection=ortho -o ../enclosure_fit_check.png --imgsize=1400,1000 enclosure.scad
```

**Headless rendering note:** `openscad -o file.stl` (pure geometry export) works without a display. PNG export needs OpenGL and will segfault with "Unable to open a connection to the X server" without one — that's what `xvfb-run -a` (a virtual framebuffer) is for; install it with `apt-get install xvfb` if it's not already present. This isn't unique to this file — it applies to any OpenSCAD PNG export in a headless/CI environment.

If a PCB's dimensions change, update the matching constant at the top of `enclosure.scad` (`board_power_w`/`_d`, etc.) to match `hardware/pcb/generator/generate_*_pcb.py` exactly, then re-run the full sequence above — the `assert()`s will catch a fit that no longer works, but only if the constants are actually kept in sync, which is a manual step, not automatic.

## Contributions

Contributions with the layered shielding wall actually modeled in 3D (not just cross-section), a waveguide-below-cutoff cable entry, a lid fastening/latch design, or a first physical print are welcome — see [`CONTRIBUTING.md`](../../CONTRIBUTING.md) in the project root. Mounting-hole coordination between the PCBs and this enclosure is done (see "What this model is and isn't" above) - the remaining gap there is a real courtyard-level collision check, not just the coarse center-distance heuristic currently used.
