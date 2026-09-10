#!/usr/bin/env python3
"""
EMP-Guardian - KiCad schematic generator for the shielding actuator drive circuit
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Circuit: MCU control signal (from firmware/src/shield_control.c's
emp_hal_gpio_write()) -> inverting gate driver -> back-to-back N-channel
MOSFET bidirectional disconnect switch -> protected line in/out.

Polarity is deliberate, not arbitrary - see shield_control.c:
  shield_control_init()     -> GPIO LOW  (idle: protected line stays connected)
  shield_control_activate() -> GPIO HIGH (threat detected: line disconnects)

An INVERTING driver (TC4429) is required to make this work correctly:
  GPIO LOW  (idle)     -> driver OUT HIGH -> MOSFETs ON  -> line connected
  GPIO HIGH (activate) -> driver OUT LOW  -> MOSFETs OFF -> line disconnected
A gate pull-down resistor, referenced to the switch's common-source node
(not to the driver output), then also gives the correct fail-safe default
if the actuator's own +12V supply is lost: gate pulled low -> MOSFETs OFF
-> line disconnected -> protected, independent of MCU/GPIO state. See
docs/theory_of_operation.md and the project wiki's "Detection and
Response" page for the fail-safe design principle this implements.

Two N-channel MOSFETs are used back-to-back (common source, gates tied)
rather than one, so the switch blocks current in BOTH directions - a
single MOSFET's body diode would still conduct one polarity even with
the channel off, which would defeat the purpose of a disconnect switch
protecting against a transient of unknown polarity.

Run: python3 generate_actuator_schematic.py
Requires: pip install kiutils
"""

import sys
sys.path.insert(0, ".")

from kiutils.items.common import TitleBlock

from symbols import (
    make_resistor_symbol, make_capacitor_symbol, make_connector_2pin_symbol,
    make_nmos_symbol, make_generic_ic_symbol, make_power_symbol,
)
from generate_schematic import (
    SchematicBuilder, uid,
    FP_RESISTOR_0805, FP_CAPACITOR_0805, FP_CONN_2PIN_THT, FP_SOIC8, FP_TO220_3,
)


def make_tc4429_symbol():
    """TC4429 inverting MOSFET gate driver, 8-pin SOIC.
    Pinout per Microchip TC4429 datasheet - verify against the datasheet
    before fabrication, per this project's standard practice of not
    treating a generated symbol as authoritative without that check."""
    pins_left = [
        (1, "NC", 7.62, "no_connect"),
        (2, "IN", 2.54, "input"),
        (3, "GND", -2.54, "power_in"),
        (4, "NC", -7.62, "no_connect"),
    ]
    pins_right = [
        (5, "NC", -7.62, "no_connect"),
        (6, "VDD", -2.54, "power_in"),
        (7, "OUT", 2.54, "output"),
        (8, "NC", 7.62, "no_connect"),
    ]
    return make_generic_ic_symbol("TC4429", pins_left, pins_right,
                                   width=6.35, height=10.16)


def main():
    b = SchematicBuilder()
    b.sch.titleBlock = TitleBlock(
        title="EMP-Guardian - Shielding Actuator Drive Circuit",
        date="2026",
        revision="v1",
        company="EMP-Guardian (Ciprian Ștefan Pleșca)",
        comments={
            1: "MCU control signal -> inverting gate driver -> back-to-back",
            2: "N-MOSFET bidirectional disconnect switch. Polarity and",
            3: "fail-safe default are deliberate - see this file's docstring",
            4: "and docs/theory_of_operation.md. NOT validated on hardware.",
        },
    )

    for name, factory in [
        ("R", make_resistor_symbol), ("C", make_capacitor_symbol),
        ("CONN_2", make_connector_2pin_symbol), ("Q", make_nmos_symbol),
    ]:
        b.register_symbol(factory(name))
    b.register_symbol(make_tc4429_symbol())
    b.register_symbol(make_power_symbol("+12V"))
    b.register_symbol(make_power_symbol("GND", is_gnd=True))

    # ---- Control input from MCU ----
    b.place("CONN_2", "J1", "FROM_MCU_CTRL", x=20, y=0, footprint=FP_CONN_2PIN_THT)

    # ---- Inverting gate driver ----
    b.place("TC4429", "U1", "TC4429", x=60, y=-12.7,
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
    b.place("C", "C1", "100nF", x=60, y=-30, angle=90, footprint=FP_CAPACITOR_0805)   # VDD decoupling

    # ---- Gate network ----
    b.place("R", "RGATE", "10", x=90, y=-15.24, angle=90, footprint=FP_RESISTOR_0805)   # series damping
    b.place("R", "RPD", "100k", x=105, y=0, angle=90, footprint=FP_RESISTOR_0805)       # fail-safe pull-down

    # ---- Back-to-back N-MOSFET disconnect switch ----
    b.place("Q", "Q1", "IRFZ44N", x=130, y=-15, footprint=FP_TO220_3)
    b.place("Q", "Q2", "IRFZ44N", x=130, y=15, footprint=FP_TO220_3)

    # ---- Protected line connectors ----
    b.place("CONN_2", "J2", "PROTECTED_LINE_IN", x=165, y=-15, footprint=FP_CONN_2PIN_THT)
    b.place("CONN_2", "J3", "PROTECTED_LINE_OUT", x=165, y=15, footprint=FP_CONN_2PIN_THT)

    # ---- Power symbols ----
    b.place("+12V", "#PWR01", "+12V", x=60, y=20)
    b.place("GND", "#PWR02", "GND", x=60, y=-45)
    b.place("GND", "#PWR03", "GND", x=20, y=-15)

    # ===================== Wiring ===================== #

    # --- Control input: J1.1 -> U1.IN(2) ; J1.2 -> GND ---
    j1_1 = b.pin_pos("J1", 1)
    u1_in = b.pin_pos("U1", 2)
    b.wire_path(j1_1, (u1_in[0], j1_1[1]), u1_in)
    b.label("SHIELD_CTRL", (j1_1[0] + 1, j1_1[1]), angle=0)
    b.wire(b.pin_pos("J1", 2), b.pin_pos("#PWR03", 1))

    # --- Driver supply: U1.VDD(6) -> +12V (with C1 decoupling) ; U1.GND(3) -> GND ---
    u1_vdd = b.pin_pos("U1", 6)
    pwr01 = b.pin_pos("#PWR01", 1)
    b.wire_path(u1_vdd, (u1_vdd[0], pwr01[1]), pwr01)
    c1_top = b.pin_pos("C1", 1)
    b.wire_path(pwr01, (c1_top[0], pwr01[1]), c1_top)
    b.junction(pwr01)
    pwr02 = b.pin_pos("#PWR02", 1)
    c1_bottom = b.pin_pos("C1", 2)
    b.wire_path(c1_bottom, (c1_bottom[0], pwr02[1]), pwr02)
    u1_gnd = b.pin_pos("U1", 3)
    b.wire_path(u1_gnd, (u1_gnd[0] - 8, u1_gnd[1]), (u1_gnd[0] - 8, pwr02[1]), pwr02)

    # --- Gate network: U1.OUT(7) -> RGATE -> gate node -> RPD -> SW_COM ; gate node -> Q1.G, Q2.G ---
    u1_out = b.pin_pos("U1", 7)
    rgate_top = b.pin_pos("RGATE", 1)
    b.wire_path(u1_out, (rgate_top[0], u1_out[1]), rgate_top)
    gate_node = b.pin_pos("RGATE", 2)
    b.junction(gate_node)
    q1_g = b.pin_pos("Q1", 1)
    b.wire_path(gate_node, (q1_g[0], gate_node[1]), q1_g)
    q2_g = b.pin_pos("Q2", 1)
    b.wire_path(gate_node, (q2_g[0], gate_node[1]), q2_g)
    rpd_top = b.pin_pos("RPD", 1)
    b.wire_path(gate_node, (rpd_top[0], gate_node[1]), rpd_top)
    b.label("GATE", (gate_node[0], gate_node[1] - 1), angle=0)

    # --- Common source node: Q1.S(3), Q2.S(3), RPD bottom -> SW_COM ---
    # SW_COM is deliberately NOT tied to chassis GND here - it's the
    # switch's own internal reference node, floating with whatever the
    # protected line's return actually is. RPD pulls the gate down
    # relative to THIS node (guaranteeing Vgs=0, i.e. OFF, when undriven)
    # - not relative to chassis GND, which would defeat the point of an
    # isolating series disconnect switch. An earlier version of this
    # script mistakenly wired SW_COM straight to GND here as well
    # (through RPD's own pin, external to the resistor body) - caught by
    # the same netlist-diffing check described in
    # hardware/schematics/README.md. See CHANGELOG.md.
    q1_s = b.pin_pos("Q1", 3)
    q2_s = b.pin_pos("Q2", 3)
    b.wire(q1_s, q2_s)
    b.junction(q1_s)
    rpd_bottom = b.pin_pos("RPD", 2)
    b.wire_path(q1_s, (rpd_bottom[0], q1_s[1]), rpd_bottom)
    b.label("SW_COM", (q1_s[0] + 1, q1_s[1] + 3), angle=0)

    # --- Drains to protected-line connectors: Q1.D(2) -> J2.1 ; Q2.D(2) -> J3.1 ---
    q1_d = b.pin_pos("Q1", 2)
    j2_1 = b.pin_pos("J2", 1)
    b.wire_path(q1_d, (j2_1[0], q1_d[1]), j2_1)
    q2_d = b.pin_pos("Q2", 2)
    j3_1 = b.pin_pos("J3", 1)
    b.wire_path(q2_d, (j3_1[0], q2_d[1]), j3_1)

    # J2.2 / J3.2 (line return) tied to the common switch reference (SW_COM),
    # NOT to chassis GND directly - the disconnect switch sits in series in
    # the signal/return path itself; see hardware/schematics/README.md for
    # the topology note on this choice.
    j2_2 = b.pin_pos("J2", 2)
    b.wire_path(j2_2, (q1_s[0], j2_2[1]), q1_s)
    j3_2 = b.pin_pos("J3", 2)
    b.wire_path(j3_2, (q2_s[0], j3_2[1]), q2_s)

    out_path = "actuator_drive.kicad_sch"
    b.save(out_path)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
