#!/usr/bin/env python3
"""
EMP-Guardian - KiCad schematic generator for the sensor conditioning circuit
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

See symbols.py for the reusable symbol builders. This file places
instances, computes exact pin coordinates (including rotation), and
wires the circuit:

  Rogowski coil -> overvoltage protection (BAV99-style diode pairs)
  -> series input resistors -> AD8421 instrumentation amplifier
  -> RC anti-aliasing filter -> ADC output connector

Matches hardware/bom.csv. Run: python3 generate_schematic.py
"""

import math
import uuid as uuid_module

from kiutils.schematic import Schematic, SchematicSymbol, SymbolProjectInstance, SymbolProjectPath
from kiutils.items.common import Position, Effects, Font, Property, TitleBlock, PageSettings
from kiutils.items.schitems import Connection, Junction, LocalLabel

from symbols import (
    make_resistor_symbol, make_capacitor_symbol, make_diode_symbol,
    make_connector_2pin_symbol, make_ad8421_symbol, make_power_symbol,
    std_effects,
)


def uid():
    return str(uuid_module.uuid4())


# Standard footprints, verified present in the kicad-footprints package
# (7.0.11-1) - see hardware/schematics/README.md's "PCB footprints" section
# for how that was checked, and for the honesty note on what's NOT a
# precise match (BAV99 is really a dual-diode SOT-23, simplified here to
# two independent SOD-123 diode footprints; the supercapacitor's real
# footprint depends on the exact part chosen and is left unset).
FP_RESISTOR_0805 = "Resistor_SMD:R_0805_2012Metric"
FP_CAPACITOR_0805 = "Capacitor_SMD:C_0805_2012Metric"
FP_DIODE_SOD123 = "Diode_SMD:D_SOD-123"
FP_CONN_2PIN_THT = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
FP_SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
FP_SOT223_3 = "Package_TO_SOT_SMD:SOT-223-3_TabPin2"
FP_TO220_3 = "Package_TO_SOT_THT:TO-220-3_Vertical"
FP_INDUCTOR_7X7 = "Inductor_SMD:L_7.3x7.3_H4.5"


def rotate(x, y, angle):
    """Rotates a local pin offset by the symbol's placement angle (degrees,
    KiCad convention: counterclockwise). Only right-angle rotations are
    used in this schematic."""
    a = int(angle or 0) % 360
    if a == 0:
        return (x, y)
    if a == 90:
        return (-y, x)
    if a == 180:
        return (-x, -y)
    if a == 270:
        return (y, -x)
    raise ValueError(f"unsupported angle {angle}")


class SchematicBuilder:
    def __init__(self):
        self.sch = Schematic.create_new()
        self.sch.titleBlock = TitleBlock(
            title="EMP-Guardian - Sensor Conditioning Circuit",
            date="2026",
            revision="v1",
            company="EMP-Guardian (Ciprian Ștefan Pleșca)",
            comments={
                1: "Rogowski coil front-end: overvoltage protection + AD8421",
                2: "instrumentation amplifier + RC anti-aliasing filter.",
                3: "See docs/hardware_specs.md and hardware/bom.csv.",
                4: "NOT validated against physical hardware - see MANIFESTO.md.",
            },
        )
        self._lib_symbols = {}   # entryName -> Symbol (library definition)
        self._instances = {}     # ref -> dict(symbol_def, position=(x,y), angle)
        self._used_refs = set()

    # -- library + placement -------------------------------------------------

    def register_symbol(self, symbol_def):
        self._lib_symbols[symbol_def.entryName] = symbol_def

    # All hand-picked coordinates in main() use a convenient local frame
    # (including negative Y); this offset shifts the whole drawing into
    # the visible A4 page area (KiCad's Y axis increases downward, with
    # very little margin above Y=0).
    PAGE_OFFSET_X = 20
    PAGE_OFFSET_Y = 100

    def place(self, entry_name, ref, value, x, y, angle=0, extra_props=None,
              footprint=None):
        x += self.PAGE_OFFSET_X
        y += self.PAGE_OFFSET_Y
        if ref in self._used_refs:
            raise ValueError(f"duplicate reference {ref}")
        self._used_refs.add(ref)

        symbol_def = self._lib_symbols[entry_name]
        pins_unit = next(u for u in symbol_def.units if u.pins)
        inst = SchematicSymbol(
            libraryNickname="EMP_Guardian",
            entryName=entry_name,
            position=Position(x, y, angle),
            unit=1,
            inBom=True,
            onBoard=True,
            uuid=uid(),
            # Real KiCad lists every pin's own UUID on the placed instance
            # (not just the library definition) - this, plus the
            # `instances` project-path block below, turned out to be
            # required for the netlist tool to associate wires with the
            # correct pin; coordinates alone were not sufficient. See
            # CHANGELOG.md for how this was diagnosed.
            pins={p.number: uid() for p in pins_unit.pins},
            instances=[SymbolProjectInstance(
                name="EMP-Guardian",
                paths=[SymbolProjectPath(sheetInstancePath="/", reference=ref, unit=1)],
            )],
        )
        inst.properties = [
            Property(key="Reference", value=ref,
                     position=Position(x + 2.54, y + 1.27, 0), effects=std_effects()),
            Property(key="Value", value=value,
                     position=Position(x + 2.54, y - 1.27, 0), effects=std_effects()),
        ]
        if footprint:
            inst.properties.append(Property(key="Footprint", value=footprint,
                                             position=Position(x, y, 0), effects=std_effects(hide=True)))
        if extra_props:
            for k, v in extra_props.items():
                inst.properties.append(Property(key=k, value=v,
                                                 position=Position(x, y, 0), effects=std_effects(hide=True)))

        self.sch.schematicSymbols.append(inst)
        self._instances[ref] = {"symbol_def": symbol_def, "x": x, "y": y, "angle": angle}
        return ref

    def pin_pos(self, ref, pin_number):
        """Absolute (x, y) of a placed instance's pin, accounting for rotation
        AND for KiCad's library-to-sheet Y-axis flip: a symbol's pins are
        defined in the library with a Y-up convention, but placed on a
        sheet using screen Y-down coordinates. For symmetric two-pin parts
        (resistors, diodes, connectors) this flip is invisible - swapping
        which physical pin is "top" vs "bottom" doesn't change what the
        circuit means. It is NOT invisible for an asymmetric multi-pin IC
        (different named pins at different offsets): without this flip,
        wires silently land on the wrong physical pin, confirmed by
        comparing the generated netlist against the intended connections
        (VREF landed on the AD8421's RG pin instead of REF). See
        CHANGELOG.md for this bug and how it was diagnosed."""
        inst = self._instances[ref]
        symbol_def = inst["symbol_def"]
        pins_unit = next(u for u in symbol_def.units if u.pins)
        pin = next(p for p in pins_unit.pins if p.number == str(pin_number))
        local_x, local_y = pin.position.X, pin.position.Y
        rx, ry = rotate(local_x, local_y, inst["angle"])
        return (round(inst["x"] + rx, 3), round(inst["y"] - ry, 3))

    # -- wiring ---------------------------------------------------------------

    def wire(self, p1, p2):
        self.sch.graphicalItems.append(Connection(
            type="wire", points=[Position(*p1), Position(*p2)], uuid=uid()))

    def wire_path(self, *points):
        """Convenience: wire through a sequence of >=2 points, segment by segment."""
        for a, b in zip(points, points[1:]):
            self.wire(a, b)

    def junction(self, p):
        self.sch.junctions.append(Junction(position=Position(*p), diameter=0, uuid=uid()))

    def label(self, text, p, angle=0):
        self.sch.labels.append(LocalLabel(text=text, position=Position(p[0], p[1], angle),
                                           effects=std_effects(), uuid=uid()))

    def connect_pins(self, a, b, via=None):
        """Wires pin `a`=(ref,pinnum) to pin `b`=(ref,pinnum), optionally through
        one or more intermediate waypoints `via`=[(x,y), ...] for clean routing."""
        p1 = self.pin_pos(*a)
        p2 = self.pin_pos(*b)
        pts = [p1] + (via or []) + [p2]
        self.wire_path(*pts)

    def save(self, path):
        self.sch.libSymbols = list(self._lib_symbols.values())
        self.sch.to_file(path)


# --------------------------------------------------------------------- #
# Build the circuit                                                      #
# --------------------------------------------------------------------- #

def main():
    b = SchematicBuilder()

    for name, factory in [
        ("R", make_resistor_symbol), ("C", make_capacitor_symbol),
        ("D", make_diode_symbol), ("CONN_2", make_connector_2pin_symbol),
    ]:
        b.register_symbol(factory(name))
    b.register_symbol(make_ad8421_symbol())
    b.register_symbol(make_power_symbol("+3V3"))
    b.register_symbol(make_power_symbol("GND", is_gnd=True))

    # ---- Rogowski coil input connector ----
    b.place("CONN_2", "J1", "ROGOWSKI_COIL", x=20, y=0, footprint=FP_CONN_2PIN_THT)

    # ---- Overvoltage protection (2x BAV99-style clamp pairs) ----
    # COIL_P line
    b.place("D", "D1", "BAV99", x=45, y=10, footprint=FP_DIODE_SOD123)     # clamp high: A=COIL_P, K=+3V3
    b.place("D", "D2", "BAV99", x=45, y=-5, footprint=FP_DIODE_SOD123)     # clamp low:  A=GND,    K=COIL_P
    # COIL_N line
    b.place("D", "D3", "BAV99", x=45, y=-25, footprint=FP_DIODE_SOD123)    # clamp high: A=COIL_N, K=+3V3
    b.place("D", "D4", "BAV99", x=45, y=-40, footprint=FP_DIODE_SOD123)    # clamp low:  A=GND,    K=COIL_N

    # ---- Series input resistors (current limit + pole with amp input C) ----
    b.place("R", "R1", "1k", x=65, y=-10.16, angle=90, footprint=FP_RESISTOR_0805)     # COIL_P -> U1.+IN (row aligned with pin 3)
    b.place("R", "R2", "1k", x=65, y=-15.24, angle=90, footprint=FP_RESISTOR_0805)     # COIL_N -> U1.-IN (row aligned with pin 2)

    # ---- Instrumentation amplifier ----
    b.place("AD8421", "U1", "AD8421", x=100, y=-12.7,
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")

    # ---- Gain-setting resistor (across pins 1 and 8) ----
    b.place("R", "RG", "2.49k", x=100, y=-20.32, angle=90, footprint=FP_RESISTOR_0805)   # row aligned with pins 1 & 8

    # ---- Reference voltage divider (VREF = VCC/2, single-supply operation) ----
    b.place("R", "R3", "10k", x=130, y=15, angle=90, footprint=FP_RESISTOR_0805)   # +3V3 -> VREF
    b.place("R", "R4", "10k", x=130, y=0, angle=90, footprint=FP_RESISTOR_0805)    # VREF -> GND
    b.place("C", "C1", "100nF", x=140, y=7.5, angle=90, footprint=FP_CAPACITOR_0805)  # VREF bypass

    # ---- Supply decoupling ----
    b.place("C", "C2", "100nF", x=100, y=-30, angle=90, footprint=FP_CAPACITOR_0805)  # +3V3 decoupling near U1

    # ---- Output anti-aliasing filter ----
    b.place("R", "RF", "1k", x=130, y=-10.16, angle=90, footprint=FP_RESISTOR_0805)   # row aligned with pin 6 (OUT)
    b.place("C", "CF", "1nF", x=145, y=-20, angle=90, footprint=FP_CAPACITOR_0805)

    # ---- ADC output connector ----
    b.place("CONN_2", "J2", "TO_MCU_ADC", x=165, y=-12.7, footprint=FP_CONN_2PIN_THT)

    # ---- Power symbols ----
    b.place("+3V3", "#PWR01", "+3V3", x=45, y=20)
    b.place("GND", "#PWR02", "GND", x=45, y=-50)
    b.place("+3V3", "#PWR03", "+3V3", x=130, y=25)
    b.place("GND", "#PWR04", "GND", x=130, y=-10)
    b.place("+3V3", "#PWR05", "+3V3", x=100, y=-20)
    b.place("GND", "#PWR06", "GND", x=140, y=0)
    b.place("GND", "#PWR07", "GND", x=145, y=-27)
    b.place("GND", "#PWR08", "GND", x=165, y=-20)

    # ===================== Wiring ===================== #

    # --- Coil to protection diodes to series resistors ---
    coil_p = b.pin_pos("J1", 1)
    coil_n = b.pin_pos("J1", 2)

    d1_a = b.pin_pos("D1", 1)   # anode
    d2_k = b.pin_pos("D2", 2)   # cathode
    d3_a = b.pin_pos("D3", 1)
    d4_k = b.pin_pos("D4", 2)

    # COIL_P node: J1.1 -- D1.anode -- D2.cathode -- R1.pin2(bottom)
    b.wire_path(coil_p, (d1_a[0], coil_p[1]), d1_a)
    b.junction(d1_a)
    b.wire(d1_a, d2_k)
    r1_bottom = b.pin_pos("R1", 2)
    b.wire_path(d2_k, (d2_k[0], r1_bottom[1]), r1_bottom)
    b.junction(d2_k)

    # COIL_N node: J1.2 -- D3.anode -- D4.cathode -- R2.pin2(bottom)
    b.wire_path(coil_n, (d3_a[0], coil_n[1]), d3_a)
    b.junction(d3_a)
    b.wire(d3_a, d4_k)
    r2_bottom = b.pin_pos("R2", 2)
    b.wire_path(d4_k, (d4_k[0], r2_bottom[1]), r2_bottom)
    b.junction(d4_k)

    # D1 cathode -> +3V3 ; D2 anode -> GND
    b.wire(b.pin_pos("D1", 2), b.pin_pos("#PWR01", 1))
    b.wire(b.pin_pos("D2", 1), b.pin_pos("#PWR02", 1))
    # D3 cathode -> +3V3 ; D4 anode -> GND
    b.wire(b.pin_pos("D3", 2), b.pin_pos("#PWR01", 1))
    b.wire(b.pin_pos("D4", 1), b.pin_pos("#PWR02", 1))

    # R1.pin1(top) -> U1.+IN (pin 3) ; R2.pin1(top) -> U1.-IN (pin 2)
    r1_top = b.pin_pos("R1", 1)
    r2_top = b.pin_pos("R2", 1)
    u1_plus_in = b.pin_pos("U1", 3)
    u1_minus_in = b.pin_pos("U1", 2)
    b.connect_pins(("R1", 1), ("U1", 3), via=[(r1_top[0], u1_plus_in[1])])
    b.connect_pins(("R2", 1), ("U1", 2), via=[(r2_top[0], u1_minus_in[1])])
    b.label("COIL_P", (r1_top[0] + 1, r1_top[1]), angle=90)
    b.label("COIL_N", (r2_top[0] + 1, r2_top[1]), angle=90)

    # --- Gain resistor across pins 1 (RG) and 8 (RG) ---
    u1_rg1 = b.pin_pos("U1", 1)
    u1_rg8 = b.pin_pos("U1", 8)
    rg_top = b.pin_pos("RG", 1)
    rg_bottom = b.pin_pos("RG", 2)
    b.wire_path(u1_rg1, (rg_top[0], u1_rg1[1]), rg_top)
    b.wire_path(u1_rg8, (rg_bottom[0], u1_rg8[1]), rg_bottom)

    # --- REF divider: +3V3 -> R3 -> VREF node -> R4 -> GND, VREF -> C1 -> GND, VREF -> U1.REF(5) ---
    b.wire(b.pin_pos("R3", 1), b.pin_pos("#PWR03", 1))
    vref = b.pin_pos("R3", 2)
    r4_top = b.pin_pos("R4", 1)
    b.wire(vref, r4_top)
    b.junction(vref)
    b.wire(b.pin_pos("R4", 2), b.pin_pos("#PWR04", 1))
    c1_top = b.pin_pos("C1", 1)
    b.wire_path(vref, (c1_top[0], vref[1]), c1_top)
    b.wire(b.pin_pos("C1", 2), b.pin_pos("#PWR06", 1))
    u1_ref = b.pin_pos("U1", 5)
    b.wire_path(vref, (vref[0], u1_ref[1]), u1_ref)
    b.label("VREF", (vref[0] + 1, vref[1]), angle=0)

    # --- Supply pins: U1.+VS(7) -> +3V3 (with decoupling cap C2) ; U1.-VS(4) -> GND ---
    u1_vs_plus = b.pin_pos("U1", 7)
    b.wire(u1_vs_plus, b.pin_pos("#PWR05", 1))
    c2_top = b.pin_pos("C2", 1)
    b.wire_path(b.pin_pos("#PWR05", 1), (c2_top[0], b.pin_pos("#PWR05", 1)[1]), c2_top)
    b.wire(b.pin_pos("C2", 2), (c2_top[0], b.pin_pos("D4", 2)[1] - 10))  # route down to a GND stitch point
    b.wire((c2_top[0], b.pin_pos("D4", 2)[1] - 10), b.pin_pos("#PWR02", 1))
    u1_vs_minus = b.pin_pos("U1", 4)
    gnd_for_vs_minus = b.pin_pos("#PWR02", 1)
    b.wire_path(u1_vs_minus, (u1_vs_minus[0] - 5, u1_vs_minus[1]),
                (u1_vs_minus[0] - 5, gnd_for_vs_minus[1]), gnd_for_vs_minus)

    # --- Output filter: U1.OUT(6) -> RF -> ADC_IN node -> CF -> GND ; ADC_IN -> J2.1 ---
    # RF.pin1 is the pin nearer U1 (X=144.92 vs U1.OUT at X=130.16) and RF.pin2
    # is nearer the ADC_IN side (X=155.08) - wiring it this way round means the
    # direct U1.OUT->RF wire never has to cross over RF's OTHER pin along the
    # way (it would if routed to the far pin, since both RF pins share the same
    # Y row - confirmed by inspecting the generated netlist, see CHANGELOG.md).
    u1_out = b.pin_pos("U1", 6)
    rf_near = b.pin_pos("RF", 1)
    b.wire_path(u1_out, (rf_near[0], u1_out[1]), rf_near)
    adc_in = b.pin_pos("RF", 2)
    b.junction(adc_in)
    cf_bottom = b.pin_pos("CF", 2)
    b.wire_path(adc_in, (cf_bottom[0], adc_in[1]), cf_bottom)
    b.wire(b.pin_pos("CF", 1), b.pin_pos("#PWR07", 1))
    # J2's two pins are close together (5.08mm) at the same X - route vertically
    # first (matching J2.pin1's own row) rather than horizontally first, so the
    # path never touches J2.pin2's coordinate on the way to J2.pin1.
    j2_1 = b.pin_pos("J2", 1)
    b.wire_path(adc_in, (adc_in[0], j2_1[1]), j2_1)
    b.label("ADC_IN", (adc_in[0] + 1, adc_in[1]), angle=90)

    # J2.2 -> GND
    b.wire(b.pin_pos("J2", 2), b.pin_pos("#PWR08", 1))

    b.save("sensor_conditioning.kicad_sch")
    print("Wrote sensor_conditioning.kicad_sch")


if __name__ == "__main__":
    main()
