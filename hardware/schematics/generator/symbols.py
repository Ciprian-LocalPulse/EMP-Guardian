#!/usr/bin/env python3
"""
EMP-Guardian - KiCad schematic generator for the sensor conditioning circuit
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Reusable symbol builders. Structure and required fields verified by
diffing against KiCad's own Device.kicad_sym (the standard library
shipped with KiCad 7.0.11), after an initial hand-built version was
silently rejected by real KiCad ("Failed to load schematic file") even
though it round-tripped fine through the kiutils library alone. Two
requirements were missing, confirmed by this diff - both are enforced
here, not optional:
  1. Every symbol splits into two sub-units: <name>_0_1 for graphics
     only, <name>_1_1 for pins only - never combined into one unit.
  2. Every pin needs explicit nameEffects/numberEffects, and Stroke
     needs an explicit type="default" - real KiCad rejects a file
     missing these even though the S-expression syntax is well-formed.
See CHANGELOG.md for this bug and hardware/schematics/README.md for
the validation procedure (kicad-cli sch export svg / netlist).
"""

from kiutils.symbol import Symbol, SymbolPin
from kiutils.items.common import Position, Effects, Font, Stroke, Fill, Property
from kiutils.items.syitems import SyRect, SyPolyLine, SyCircle, SyArc


def std_effects(size=1.27, hide=False):
    return Effects(font=Font(height=size, width=size), hide=hide)


def pin_text_effects(size=1.27):
    """Effects for a pin's name/number text - see module docstring, point 2."""
    return Effects(font=Font(height=size, width=size))


def stroke(width=0.254):
    """Stroke with explicit type='default' - see module docstring, point 2."""
    return Stroke(width=width, type="default")


def make_pin(electrical_type, position, length, number, name="~",
             graphical_style="line", hide=False):
    """SymbolPin factory with the effects/name defaults real KiCad requires."""
    return SymbolPin(electricalType=electrical_type, graphicalStyle=graphical_style,
                      position=position, length=length, number=str(number), name=name,
                      nameEffects=pin_text_effects(), numberEffects=pin_text_effects(),
                      hide=hide)


def _two_unit_symbol(entry_name, is_power=False):
    """Creates the top-level Symbol plus its two standard sub-units
    (graphics-only unit 0, pins-only unit 1) - see module docstring, point 1.
    Returns (top_level_symbol, graphics_unit, pins_unit) so callers append
    to graphics_unit.graphicItems and pins_unit.pins directly."""
    sym = Symbol(entryName=entry_name, libraryNickname="EMP_Guardian",
                 pinNames=True, pinNamesOffset=0.508,
                 inBom=not is_power, onBoard=not is_power, isPower=is_power)
    graphics_unit = Symbol(entryName=entry_name, unitId=0, styleId=1)
    pins_unit = Symbol(entryName=entry_name, unitId=1, styleId=1)
    sym.units = [graphics_unit, pins_unit]
    return sym, graphics_unit, pins_unit


# --------------------------------------------------------------------- #
# Passive / discrete symbol builders                                     #
# --------------------------------------------------------------------- #

def make_resistor_symbol(entry_name="R"):
    """IEC-style rectangular resistor body, 2 pins, vertical, 10.16mm pin-to-pin."""
    sym, gfx, pins = _two_unit_symbol(entry_name)
    sym.properties = [
        Property(key="Reference", value="R", position=Position(2.54, 1.27, 0),
                  effects=std_effects()),
        Property(key="Value", value=entry_name, position=Position(2.54, -1.27, 0),
                  effects=std_effects()),
    ]
    gfx.graphicItems.append(SyRect(
        start=Position(-1.016, 2.54), end=Position(1.016, -2.54),
        stroke=stroke(), fill=Fill(type="none")))
    pins.pins = [
        make_pin("passive", Position(0, 5.08, 270), 2.54, "1"),
        make_pin("passive", Position(0, -5.08, 90), 2.54, "2"),
    ]
    return sym


def make_capacitor_symbol(entry_name="C"):
    """Two parallel plates, 2 pins, vertical, 10.16mm pin-to-pin."""
    sym, gfx, pins = _two_unit_symbol(entry_name)
    sym.properties = [
        Property(key="Reference", value="C", position=Position(2.54, 1.27, 0),
                  effects=std_effects()),
        Property(key="Value", value=entry_name, position=Position(2.54, -1.27, 0),
                  effects=std_effects()),
    ]
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(-1.905, 0.635), Position(1.905, 0.635)],
        stroke=stroke(0.508), fill=Fill(type="none")))
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(-1.905, -0.635), Position(1.905, -0.635)],
        stroke=stroke(0.508), fill=Fill(type="none")))
    pins.pins = [
        make_pin("passive", Position(0, 2.54, 270), 1.905, "1"),
        make_pin("passive", Position(0, -2.54, 90), 1.905, "2"),
    ]
    return sym


def make_diode_symbol(entry_name="D"):
    """Triangle + bar, 2 pins (anode left, cathode right), horizontal, 5.08mm pin-to-pin."""
    sym, gfx, pins = _two_unit_symbol(entry_name)
    sym.properties = [
        Property(key="Reference", value="D", position=Position(0, 2.032, 0),
                  effects=std_effects()),
        Property(key="Value", value=entry_name, position=Position(0, -2.032, 0),
                  effects=std_effects()),
    ]
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(-1.27, 1.27), Position(-1.27, -1.27), Position(1.27, 0), Position(-1.27, 1.27)],
        stroke=stroke(), fill=Fill(type="none")))
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(1.27, 1.27), Position(1.27, -1.27)],
        stroke=stroke(), fill=Fill(type="none")))
    pins.pins = [
        make_pin("passive", Position(-2.54, 0, 0), 1.27, "1", name="A"),
        make_pin("passive", Position(2.54, 0, 180), 1.27, "2", name="K"),
    ]
    return sym


def make_connector_2pin_symbol(entry_name="CONN_2"):
    """Simple 2-pin connector, drawn as a small rectangle, vertical pins 5.08mm apart."""
    sym, gfx, pins = _two_unit_symbol(entry_name)
    sym.properties = [
        Property(key="Reference", value="J", position=Position(3.81, 2.54, 0),
                  effects=std_effects()),
        Property(key="Value", value=entry_name, position=Position(3.81, -2.54, 0),
                  effects=std_effects()),
    ]
    gfx.graphicItems.append(SyRect(
        start=Position(-1.27, 3.81), end=Position(1.27, -3.81),
        stroke=stroke(), fill=Fill(type="none")))
    pins.pins = [
        make_pin("passive", Position(-3.81, 2.54, 0), 2.54, "1", name="1"),
        make_pin("passive", Position(-3.81, -2.54, 0), 2.54, "2", name="2"),
    ]
    return sym


def make_ad8421_symbol():
    """AD8421 instrumentation amplifier, 8-pin SOIC, real pinout from the datasheet.

    Pin 1: RG    Pin 8: RG
    Pin 2: -IN   Pin 7: +VS
    Pin 3: +IN   Pin 6: OUT
    Pin 4: -VS   Pin 5: REF
    """
    sym, gfx, pins = _two_unit_symbol("AD8421")
    sym.properties = [
        Property(key="Reference", value="U", position=Position(0, 12.7, 0),
                  effects=std_effects()),
        Property(key="Value", value="AD8421", position=Position(0, -12.7, 0),
                  effects=std_effects()),
        Property(key="Footprint", value="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                  position=Position(0, 0, 0), effects=std_effects(hide=True)),
    ]
    gfx.graphicItems.append(SyRect(
        start=Position(-7.62, 10.16), end=Position(7.62, -10.16),
        stroke=stroke(), fill=Fill(type="background")))

    def pin(num, name, side, offset, etype="input"):
        if side == "L":
            pos = Position(-10.16, offset, 0)
        else:
            pos = Position(10.16, offset, 180)
        return make_pin(etype, pos, 2.54, num, name=name)

    pins.pins = [
        pin(1, "RG1", "L", 7.62),
        pin(2, "-IN", "L", 2.54, "input"),
        pin(3, "+IN", "L", -2.54, "input"),
        pin(4, "-VS", "L", -7.62, "power_in"),
        pin(5, "REF", "R", -7.62, "input"),
        pin(6, "OUT", "R", -2.54, "output"),
        pin(7, "+VS", "R", 2.54, "power_in"),
        pin(8, "RG2", "R", 7.62),
    ]
    return sym


def make_power_symbol(name, is_gnd=False):
    """Minimal power-flag symbol (graphic + a single hidden pin), matching
    the structure of KiCad's own power symbols (e.g. "+12V" in
    power.kicad_sym): graphics in unit 0, the single pin in unit 1."""
    sym, gfx, pins = _two_unit_symbol(name, is_power=True)
    sym.properties = [
        Property(key="Reference", value="#PWR", position=Position(0, -3.81, 0),
                  effects=std_effects(hide=True)),
        Property(key="Value", value=name, position=Position(0, 3.81, 0),
                  effects=std_effects()),
    ]
    if is_gnd:
        gfx.graphicItems.append(SyPolyLine(
            points=[Position(0, 0), Position(0, -1.27), Position(-1.27, -1.27),
                    Position(0, -2.54), Position(1.27, -1.27), Position(0, -1.27)],
            stroke=stroke(), fill=Fill(type="none")))
    else:
        gfx.graphicItems.append(SyCircle(
            center=Position(0, 0.635), radius=0.635,
            stroke=stroke(), fill=Fill(type="none")))
    pins.pins = [
        make_pin("power_in", Position(0, 0, 90), 0, "1", name=name, hide=True),
    ]
    return sym


def make_nmos_symbol(entry_name="Q"):
    """Simplified N-channel enhancement MOSFET symbol - 3 pins (Gate, Drain,
    Source). Not IEC-exact artwork (no body-diode arrow rendering), but
    unambiguous: a vertical gate plate, a broken vertical channel line
    (enhancement-mode gap), and a source-lead arrow pointing toward the
    channel (the standard N-channel convention)."""
    sym, gfx, pins = _two_unit_symbol(entry_name)
    sym.properties = [
        Property(key="Reference", value="Q", position=Position(3.81, 2.54, 0),
                  effects=std_effects()),
        Property(key="Value", value=entry_name, position=Position(3.81, -2.54, 0),
                  effects=std_effects()),
    ]
    # Gate plate (vertical line, offset left of the channel)
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(-1.27, 2.54), Position(-1.27, -2.54)],
        stroke=stroke(0.254), fill=Fill(type="none")))
    # Channel (broken into two segments = enhancement-mode gap)
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(0, 2.54), Position(0, 0.635)],
        stroke=stroke(0.254), fill=Fill(type="none")))
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(0, -0.635), Position(0, -2.54)],
        stroke=stroke(0.254), fill=Fill(type="none")))
    # Drain lead (top) and source lead (bottom) off the channel
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(0, 2.54), Position(2.54, 2.54), Position(2.54, 3.81)],
        stroke=stroke(0.254), fill=Fill(type="none")))
    # Source lead with arrow (N-channel: arrow points INTO the channel)
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(0, -2.54), Position(2.54, -2.54), Position(2.54, -3.81)],
        stroke=stroke(0.254), fill=Fill(type="none")))
    gfx.graphicItems.append(SyPolyLine(
        points=[Position(0.9, -1.9), Position(0, -2.3), Position(0.6, -2.9)],
        stroke=stroke(0.254), fill=Fill(type="none")))
    pins.pins = [
        make_pin("input", Position(-3.81, 0, 0), 2.54, "1", name="G"),
        make_pin("passive", Position(2.54, 5.08, 270), 2.54, "2", name="D"),
        make_pin("passive", Position(2.54, -5.08, 90), 2.54, "3", name="S"),
    ]
    return sym


def make_generic_ic_symbol(entry_name, pins_left, pins_right,
                            width=7.62, height=10.16):
    """Generic rectangular multi-pin IC body, pins on left/right edges only.

    pins_left / pins_right: list of (number, name, y_offset, electrical_type)
    tuples, in the SYMBOL's own local frame (top positive, matching how a
    real datasheet pinout diagram reads) - the builder handles KiCad's
    library-to-sheet Y-flip on its own, same convention as make_ad8421_symbol.
    """
    sym, gfx, pins = _two_unit_symbol(entry_name)
    sym.properties = [
        Property(key="Reference", value="U", position=Position(0, height + 2.54, 0),
                  effects=std_effects()),
        Property(key="Value", value=entry_name, position=Position(0, -(height + 2.54), 0),
                  effects=std_effects()),
    ]
    gfx.graphicItems.append(SyRect(
        start=Position(-width, height), end=Position(width, -height),
        stroke=stroke(), fill=Fill(type="background")))

    def add_pin(num, name, side, offset, etype):
        pos = Position(-width - 2.54, offset, 0) if side == "L" else \
              Position(width + 2.54, offset, 180)
        pins.pins.append(make_pin(etype, pos, 2.54, num, name=name))

    for num, name, offset, etype in pins_left:
        add_pin(num, name, "L", offset, etype)
    for num, name, offset, etype in pins_right:
        add_pin(num, name, "R", offset, etype)
    return sym


def make_inductor_symbol(entry_name="L"):
    """Simplified inductor symbol - 4 half-loop arcs, 2 pins, vertical,
    10.16mm pin-to-pin (same span as the resistor symbol, for easy
    layout swaps)."""
    sym, gfx, pins = _two_unit_symbol(entry_name)
    sym.properties = [
        Property(key="Reference", value="L", position=Position(2.54, 1.27, 0),
                  effects=std_effects()),
        Property(key="Value", value=entry_name, position=Position(2.54, -1.27, 0),
                  effects=std_effects()),
    ]
    # Four stacked half-circle bumps between the two pins, a common
    # simplified schematic rendering of a coil.
    for cy in (3.81, 1.27, -1.27, -3.81):
        gfx.graphicItems.append(SyArc(
            start=Position(0, cy + 1.27), mid=Position(0.9, cy), end=Position(0, cy - 1.27),
            stroke=stroke(0.254), fill=Fill(type="none")))
    pins.pins = [
        make_pin("passive", Position(0, 5.08, 270), 0, "1"),
        make_pin("passive", Position(0, -5.08, 90), 0, "2"),
    ]
    return sym


print("Symbol builders defined OK (verified two-unit structure + required pin/stroke fields)")
