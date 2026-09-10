#!/usr/bin/env python3
"""
EMP-Guardian - KiCad schematic generator for the power supply circuit
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Circuit: 5V DC main input -> diode-OR'd with a supercapacitor backup ->
VSYS node -> two independent regulators:
  - AMS1117-3.3 LDO -> +3V3 (MCU digital rail + sensor conditioning circuit)
  - MC34063 boost converter -> +12V (actuator drive circuit's gate driver)

Matches docs/hardware_specs.md's "Power supply" section (5V main, backup
sized for a few seconds of autonomous operation) and hardware/bom.csv's
BT1 supercapacitor entry.

BACKUP TOPOLOGY: the supercapacitor is trickle-charged from VSYS through
a series resistor (Rchg) and diode-ORs back onto VSYS through D2 when
main power drops below the capacitor's stored voltage. This is a simple,
standard passive backup scheme - it does NOT include active charge
management (no overcharge protection, no controlled charge current
beyond Rchg's passive limiting). For a real build, check the
supercapacitor's datasheet for its own overvoltage tolerance before
relying on this circuit as-is.

MC34063 PINOUT AND EXTERNAL COMPONENT VALUES: the pinout used here
(1:SWC 2:SWE 3:Ct 4:GND 5:FB 6:VCC 7:IPK 8:DRC) reflects the standard,
widely-published MC34063 pinout, and pins 1 and 8 are tied together
here (a common technique in boost applications to increase switch
current capacity) - but per this project's standard practice, verify
against the manufacturer datasheet before fabrication. External
component values (Ct, R_sc, feedback divider, inductor) are
representative starting points for a 5V->12V boost at a modest current,
NOT computed from the datasheet's design equations for a specific load
current - recompute them for your actual application before building.

Run: python3 generate_power_schematic.py
Requires: pip install kiutils
"""

import sys
sys.path.insert(0, ".")

from kiutils.items.common import TitleBlock

from symbols import (
    make_resistor_symbol, make_capacitor_symbol, make_diode_symbol,
    make_connector_2pin_symbol, make_inductor_symbol, make_generic_ic_symbol,
    make_power_symbol,
)
from generate_schematic import (
    SchematicBuilder,
    FP_RESISTOR_0805, FP_CAPACITOR_0805, FP_DIODE_SOD123, FP_CONN_2PIN_THT,
    FP_INDUCTOR_7X7,
)


def make_ams1117_symbol():
    """AMS1117-3.3 fixed 3.3V LDO regulator, 3-pin (SOT-223 electrically,
    drawn here as a generic 3-pin box - see make_generic_ic_symbol's
    docstring: schematic topology, not physical footprint layout).
    Verify against the datasheet before fabrication."""
    pins_left = [(1, "GND", 0, "power_in")]
    pins_right = [(2, "VOUT", 2.54, "output"), (3, "VIN", -2.54, "input")]
    return make_generic_ic_symbol("AMS1117-3.3", pins_left, pins_right,
                                   width=5.08, height=5.08)


def make_mc34063_symbol():
    """MC34063 boost/buck/inverting switching regulator controller,
    8-pin. Pinout per the widely-published standard MC34063 datasheet
    pin assignment - verify against the manufacturer datasheet before
    fabrication, per this project's standard practice (see this file's
    module docstring)."""
    pins_left = [
        (1, "SWC", 7.62, "passive"),
        (2, "SWE", 2.54, "passive"),
        (3, "CT", -2.54, "passive"),
        (4, "GND", -7.62, "power_in"),
    ]
    pins_right = [
        (5, "FB", -7.62, "input"),
        (6, "VCC", -2.54, "power_in"),
        (7, "IPK", 2.54, "input"),
        (8, "DRC", 7.62, "passive"),
    ]
    return make_generic_ic_symbol("MC34063", pins_left, pins_right,
                                   width=6.35, height=10.16)


def main():
    b = SchematicBuilder()
    b.sch.titleBlock = TitleBlock(
        title="EMP-Guardian - Power Supply Circuit",
        date="2026",
        revision="v1",
        company="EMP-Guardian (Ciprian Ștefan Pleșca)",
        comments={
            1: "5V main input, diode-OR'd supercap backup, VSYS node feeds",
            2: "an AMS1117-3.3 LDO (+3V3 rail) and an MC34063 boost",
            3: "converter (+12V rail for the actuator drive circuit).",
            4: "Component values are representative - see this file's",
            5: "generator docstring before fabrication. NOT validated on hardware.",
        },
    )

    for name, factory in [
        ("R", make_resistor_symbol), ("C", make_capacitor_symbol),
        ("D", make_diode_symbol), ("CONN_2", make_connector_2pin_symbol),
        ("L", make_inductor_symbol),
    ]:
        b.register_symbol(factory(name))
    b.register_symbol(make_ams1117_symbol())
    b.register_symbol(make_mc34063_symbol())
    b.register_symbol(make_power_symbol("+3V3"))
    b.register_symbol(make_power_symbol("+12V"))
    b.register_symbol(make_power_symbol("GND", is_gnd=True))

    # ---- Main input and backup ----
    b.place("CONN_2", "J1", "MAIN_5V_IN", x=20, y=0, footprint=FP_CONN_2PIN_THT)
    b.place("D", "D1", "1N5819", x=45, y=0, footprint=FP_DIODE_SOD123)             # main power OR-diode
    b.place("R", "RCHG", "100", x=45, y=-20, angle=90, footprint=FP_RESISTOR_0805)   # supercap charge-current limit
    b.place("C", "BT1", "5.5V/1F SUPERCAP", x=45, y=-40, angle=90)  # footprint intentionally unset - depends on the exact part chosen, see README
    b.place("D", "D2", "1N5819", x=65, y=-20, footprint=FP_DIODE_SOD123)            # backup OR-diode
    b.place("C", "CVSYS", "10uF", x=80, y=0, angle=90, footprint=FP_CAPACITOR_0805)    # VSYS bulk cap

    # ---- +3V3 LDO branch ----
    b.place("AMS1117-3.3", "U1", "AMS1117-3.3", x=110, y=0,
            footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2")
    b.place("C", "CIN1", "10uF", x=100, y=15, angle=90, footprint=FP_CAPACITOR_0805)
    b.place("C", "COUT1", "22uF", x=125, y=15, angle=90, footprint=FP_CAPACITOR_0805)

    # ---- +12V boost branch (MC34063) ----
    b.place("MC34063", "U2", "MC34063", x=110, y=-40,
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
    b.place("L", "L1", "100uH", x=140, y=-55, angle=90, footprint=FP_INDUCTOR_7X7)
    b.place("D", "D3", "SS34", x=155, y=-55, footprint=FP_DIODE_SOD123)
    b.place("C", "COUT2", "47uF", x=170, y=-40, angle=90, footprint=FP_CAPACITOR_0805)
    b.place("R", "RFB1", "36k", x=170, y=-55, angle=90, footprint=FP_RESISTOR_0805)
    b.place("R", "RFB2", "4.7k", x=170, y=-65, angle=90, footprint=FP_RESISTOR_0805)
    b.place("R", "RSC", "0.33", x=125, y=-65, angle=90, footprint=FP_RESISTOR_0805)
    b.place("C", "CT", "330pF", x=95, y=-55, angle=90, footprint=FP_CAPACITOR_0805)

    # ---- Power symbols ----
    b.place("GND", "#PWR01", "GND", x=45, y=-55)
    b.place("GND", "#PWR02", "GND", x=80, y=-15)
    b.place("+3V3", "#PWR03", "+3V3", x=125, y=20)
    b.place("GND", "#PWR04", "GND", x=110, y=-15)
    b.place("GND", "#PWR05", "GND", x=95, y=-65)
    b.place("+12V", "#PWR06", "+12V", x=170, y=-35)
    b.place("GND", "#PWR07", "GND", x=170, y=-70)

    # ===================== Wiring ===================== #

    # --- Main input -> D1 -> VSYS ---
    j1_1 = b.pin_pos("J1", 1)
    d1_a = b.pin_pos("D1", 1)
    b.wire(j1_1, d1_a)
    b.wire(b.pin_pos("J1", 2), b.pin_pos("#PWR01", 1))

    vsys = b.pin_pos("D1", 2)
    b.junction(vsys)
    b.label("VSYS", (vsys[0] + 1, vsys[1] - 1), angle=0)

    # --- Backup: VSYS -> RCHG -> BT1(+) ; BT1(-) -> GND ; BT1(+) -> D2 -> VSYS ---
    rchg_top = b.pin_pos("RCHG", 1)
    b.wire_path(vsys, (rchg_top[0], vsys[1]), rchg_top)
    bt_p = b.pin_pos("RCHG", 2)
    b.junction(bt_p)
    bt1_top = b.pin_pos("BT1", 1)
    b.wire_path(bt_p, (bt1_top[0], bt_p[1]), bt1_top)
    b.wire(b.pin_pos("BT1", 2), b.pin_pos("#PWR01", 1))
    d2_a = b.pin_pos("D2", 1)
    b.wire_path(bt_p, (d2_a[0], bt_p[1]), d2_a)
    d2_k = b.pin_pos("D2", 2)
    b.wire_path(d2_k, (d2_k[0], vsys[1]), vsys)

    # --- VSYS bulk cap ---
    cvsys_top = b.pin_pos("CVSYS", 1)
    b.wire_path(vsys, (cvsys_top[0], vsys[1]), cvsys_top)
    b.wire(b.pin_pos("CVSYS", 2), b.pin_pos("#PWR02", 1))

    # --- +3V3 LDO branch: VSYS -> U1.VIN(3) ; U1.VOUT(2) -> +3V3 ; U1.GND(1) -> GND ---
    u1_vin = b.pin_pos("U1", 3)
    b.wire_path(vsys, (u1_vin[0], vsys[1]), u1_vin)
    cin1_top = b.pin_pos("CIN1", 1)
    b.wire_path(u1_vin, (cin1_top[0], u1_vin[1]), cin1_top)
    b.wire(b.pin_pos("CIN1", 2), b.pin_pos("#PWR04", 1))
    u1_vout = b.pin_pos("U1", 2)
    pwr03 = b.pin_pos("#PWR03", 1)
    b.wire_path(u1_vout, (u1_vout[0], pwr03[1]), pwr03)
    cout1_top = b.pin_pos("COUT1", 1)
    b.wire_path(pwr03, (cout1_top[0], pwr03[1]), cout1_top)
    b.junction(pwr03)
    b.wire(b.pin_pos("COUT1", 2), b.pin_pos("#PWR04", 1))
    b.wire(b.pin_pos("U1", 1), b.pin_pos("#PWR04", 1))

    # --- +12V MC34063 boost branch ---
    # VSYS -> U2.VCC(6) ; U2.GND(4) -> GND
    u2_vcc = b.pin_pos("U2", 6)
    b.wire_path(vsys, (vsys[0], -40), (u2_vcc[0], -40), u2_vcc)
    b.wire(b.pin_pos("U2", 4), b.pin_pos("#PWR05", 1))

    # Timing cap: U2.CT(3) -> CT -> GND
    u2_ct = b.pin_pos("U2", 3)
    ct_top = b.pin_pos("CT", 1)
    b.wire_path(u2_ct, (ct_top[0], u2_ct[1]), ct_top)
    b.wire(b.pin_pos("CT", 2), b.pin_pos("#PWR05", 1))

    # Current sense: U2.SWE(2) -> RSC -> GND ; U2.IPK(7) senses the same
    # node as SWE (both reference the voltage across RSC) - a real
    # omission in an earlier version of this script, caught by the same
    # netlist check described in hardware/schematics/README.md.
    u2_swe = b.pin_pos("U2", 2)
    rsc_top = b.pin_pos("RSC", 1)
    b.wire_path(u2_swe, (rsc_top[0], u2_swe[1]), rsc_top)
    b.wire(b.pin_pos("RSC", 2), b.pin_pos("#PWR05", 1))
    u2_ipk = b.pin_pos("U2", 7)
    b.wire_path(u2_ipk, (rsc_top[0], u2_ipk[1]), rsc_top)

    # Switch node: U2.SWC(1) + U2.DRC(8) tied together, -> L1 -> VSYS ;
    # and -> D3 -> +12V output
    u2_swc = b.pin_pos("U2", 1)
    u2_drc = b.pin_pos("U2", 8)
    b.wire(u2_swc, u2_drc)
    b.junction(u2_swc)
    l1_bottom = b.pin_pos("L1", 2)
    b.wire_path(u2_swc, (l1_bottom[0], u2_swc[1]), l1_bottom)
    l1_top = b.pin_pos("L1", 1)
    b.wire_path(l1_top, (l1_top[0], vsys[1]), vsys)
    d3_a = b.pin_pos("D3", 1)
    b.wire_path(u2_swc, (d3_a[0], u2_swc[1]), d3_a)

    d3_k = b.pin_pos("D3", 2)
    pwr06 = b.pin_pos("#PWR06", 1)
    b.wire_path(d3_k, (pwr06[0], d3_k[1]), pwr06)
    b.junction(d3_k)
    cout2_top = b.pin_pos("COUT2", 1)
    b.wire_path(d3_k, (cout2_top[0], d3_k[1]), cout2_top)
    b.wire(b.pin_pos("COUT2", 2), b.pin_pos("#PWR07", 1))

    # Feedback divider: +12V -> RFB1 -> FB node -> RFB2 -> GND ; FB node -> U2.FB(5)
    rfb1_top = b.pin_pos("RFB1", 1)
    b.wire_path(d3_k, (rfb1_top[0], d3_k[1]), rfb1_top)
    fb_node = b.pin_pos("RFB1", 2)
    b.junction(fb_node)
    rfb2_top = b.pin_pos("RFB2", 1)
    b.wire(fb_node, rfb2_top)
    b.wire(b.pin_pos("RFB2", 2), b.pin_pos("#PWR07", 1))
    u2_fb = b.pin_pos("U2", 5)
    b.wire_path(fb_node, (u2_fb[0], fb_node[1]), u2_fb)
    b.label("+12V", (pwr06[0] + 1, pwr06[1] - 1), angle=0)

    out_path = "power_supply.kicad_sch"
    b.save(out_path)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
