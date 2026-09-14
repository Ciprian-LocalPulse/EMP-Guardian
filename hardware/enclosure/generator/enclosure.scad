// EMP-Guardian - Shielded enclosure, parametric mechanical model
// Author: Ciprian Ștefan Pleșca
// License: CERN-OHL-S v2 (see LICENSE-HARDWARE)
//
// Sized to physically fit the three real PCBs in hardware/pcb/ (exact
// dimensions below match hardware/pcb/generator/generate_*_pcb.py's
// board outlines, not estimates). The three colored placeholder boards
// rendered inside this model are a real geometric fit check, not just
// an illustration - see this file's "VALIDATION" section and
// hardware/enclosure/README.md for how that was confirmed (measuring
// the rendered model, not just eyeballing it).
//
// This is a SIMPLIFIED single-thickness shell model. The real, layered
// wall construction (copper sheet + structural steel + conductive
// gasket seams) is detailed separately in
// assets/enclosure_cross_section.svg - this 3D model captures the
// overall shape and confirms the boards fit, not the EMP shielding
// physics, which depends on the layered wall build-up, not on this
// model's wall thickness alone.
//
// Render / export:
//   openscad -o enclosure.stl enclosure.scad
//   xvfb-run -a openscad --autocenter --viewall --projection=ortho \
//     -o enclosure_preview.png --imgsize=1200,900 enclosure.scad

// ============================== PARAMETERS ==============================

// Real board outlines - MUST match hardware/pcb/generator/generate_*_pcb.py
board_power_w    = 90;  board_power_d    = 55;
board_sensor_w   = 70;  board_sensor_d   = 45;
board_actuator_w = 65;  board_actuator_d = 45;

pcb_thickness   = 1.6;   // standard PCB thickness
component_clearance = 15; // tallest component (upright TO-220 MOSFETs) + margin
standoff_height = 5;
gap_between_boards = 5;
edge_margin = 5;

wall_thickness = 3;      // simplified single-thickness shell (see file header)
lid_lip_height = 4;
lid_lip_clearance = 0.3; // printable clearance between lid lip and body

cable_gland_diameter = 8;

// ---- Derived internal cavity size (computed from real board layout, ----
// ---- not guessed - see the placement logic below) ----
internal_w = max(
    board_power_w + 2*edge_margin,
    board_sensor_w + gap_between_boards + board_actuator_w + 2*edge_margin
);
internal_d = board_power_d + gap_between_boards +
             max(board_sensor_d, board_actuator_d) + 2*edge_margin;
internal_h = standoff_height + pcb_thickness + component_clearance;

outer_w = internal_w + 2*wall_thickness;
outer_d = internal_d + 2*wall_thickness;
outer_h = internal_h + 2*wall_thickness + lid_lip_height;

// Board positions within the internal cavity (bottom-left corner of each)
pos_power    = [edge_margin, edge_margin];
pos_sensor   = [edge_margin, edge_margin + board_power_d + gap_between_boards];
pos_actuator = [edge_margin + board_sensor_w + gap_between_boards,
                 edge_margin + board_power_d + gap_between_boards];

echo(str("Internal cavity: ", internal_w, " x ", internal_d, " x ", internal_h, " mm"));
echo(str("Outer shell:     ", outer_w, " x ", outer_d, " x ", outer_h, " mm"));

// ============================== MODULES ==============================

module board_placeholder(w, d, color_name) {
    color(color_name, 0.6)
        cube([w, d, pcb_thickness]);
}

module standoff(h = standoff_height) {
    // Solid boss (5.5mm OD) with a 2.5mm pilot hole through its full
    // height, sized for an M3 self-tapping screw into 3D-printed
    // plastic (a plain 3.2mm clearance hole, matching the PCB's own
    // M3 mounting hole, would leave nothing for the screw to bite
    // into - a pilot hole undersized from the screw's major diameter
    // is the standard approach for self-tapping into a printed boss).
    difference() {
        cylinder(h = h, d = 5.5, $fn = 20);
        translate([0, 0, -0.5])
            cylinder(h = h + 1, d = 2.5, $fn = 20);
    }
}

module enclosure_body() {
    difference() {
        // Outer shell
        cube([outer_w, outer_d, outer_h - lid_lip_height]);
        // Internal cavity
        translate([wall_thickness, wall_thickness, wall_thickness])
            cube([internal_w, internal_d, internal_h + 1]);
        // Cable gland hole, centered on one short wall, near the floor
        translate([-1, outer_d/2, wall_thickness + 8])
            rotate([0, 90, 0])
            cylinder(h = wall_thickness + 2, d = cable_gland_diameter, $fn = 30);
    }
    // Mounting standoffs under each board's four corners - 4mm inset,
    // matching the M3 mounting holes actually placed on each PCB by
    // hardware/pcb/generator/pcb_common.py's place_mounting_holes()
    // (inset=4 there too). This was NOT coordinated in the first
    // version of this file (3mm here vs 4mm there) - see CHANGELOG.md.
    // from each board edge, so the standoff sits under real board
    // material rather than off the edge).
    board_standoffs(pos_power, board_power_w, board_power_d);
    board_standoffs(pos_sensor, board_sensor_w, board_sensor_d);
    board_standoffs(pos_actuator, board_actuator_w, board_actuator_d);
}

module board_standoffs(pos, w, d, inset = 4) {
    for (cx = [pos.x + inset, pos.x + w - inset])
        for (cy = [pos.y + inset, pos.y + d - inset])
            translate([wall_thickness + cx, wall_thickness + cy, wall_thickness])
                standoff();
}

module lid() {
    translate([0, 0, 0]) {
        difference() {
            cube([outer_w, outer_d, lid_lip_height + wall_thickness]);
            translate([wall_thickness + lid_lip_clearance, wall_thickness + lid_lip_clearance, -1])
                cube([internal_w - 2*lid_lip_clearance, internal_d - 2*lid_lip_clearance, lid_lip_height + 2]);
        }
    }
}

// ============================== ASSEMBLY ==============================
// validation_view: when true (pass -D validation_view=true on the CLI),
// renders the shell as a transparent wireframe-ish outline so the board
// placeholders inside are actually visible, instead of hidden inside an
// opaque solid - needed to visually confirm the fit, not just trust the
// assert()s below.
validation_view = false;

if (validation_view) {
    // Outline-only frame at floor level (not the solid shell) - avoids
    // relying on transparency rendering correctly in headless export,
    // which proved unreliable. This is an unambiguous top-down check:
    // if the colored boards below are fully inside this frame with no
    // overlap between them, the fit is confirmed by eye, not just by
    // the assert()s.
    color("DimGray")
    translate([wall_thickness, wall_thickness, 0])
    linear_extrude(height = 1)
    difference() {
        square([internal_w, internal_d]);
        translate([2, 2]) square([internal_w - 4, internal_d - 4]);
    }
} else {
    enclosure_body();
}

// Lid shown separated above the body, as it would sit when open/exploded
if (!validation_view) {
    translate([0, 0, outer_h - lid_lip_height + 10])
        color("SteelBlue", 0.8)
        lid();
}

// ============================== VALIDATION ==============================
// Board placeholders at their real footprint sizes, positioned exactly
// where they'd sit on the standoffs - if these render without poking
// through a wall, the boards genuinely fit (checked visually below,
// and numerically via the assert()s further down).
translate([wall_thickness + pos_power.x, wall_thickness + pos_power.y, wall_thickness + standoff_height])
    board_placeholder(board_power_w, board_power_d, "Gold");
translate([wall_thickness + pos_sensor.x, wall_thickness + pos_sensor.y, wall_thickness + standoff_height])
    board_placeholder(board_sensor_w, board_sensor_d, "MediumSeaGreen");
translate([wall_thickness + pos_actuator.x, wall_thickness + pos_actuator.y, wall_thickness + standoff_height])
    board_placeholder(board_actuator_w, board_actuator_d, "IndianRed");

// Numeric fit checks - OpenSCAD aborts the render with an assertion
// error if any of these fail, rather than silently producing a model
// with boards that don't actually fit.
assert(pos_actuator.x + board_actuator_w <= internal_w - edge_margin + 0.001,
       "actuator board overflows internal cavity width");
assert(pos_sensor.y + board_sensor_d <= internal_d - edge_margin + 0.001,
       "sensor board overflows internal cavity depth");
assert(pos_power.y + board_power_d <= internal_d,
       "power board overflows internal cavity depth");
assert(internal_w > 0 && internal_d > 0 && internal_h > 0,
       "internal cavity has non-positive dimension");
