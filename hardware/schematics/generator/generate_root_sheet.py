#!/usr/bin/env python3
"""
EMP-Guardian - KiCad hierarchical root sheet generator
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Combines the three existing, independently-validated schematics
(sensor_conditioning.kicad_sch, actuator_drive.kicad_sch,
power_supply.kicad_sch) into a single hierarchical KiCad project by
placing each as a sub-sheet on a new root sheet (EMP-Guardian.kicad_sch).

Power nets (+3V3, +12V, GND) connect across sheets automatically via
KiCad's project-wide power-symbol matching by name - no hierarchical
labels are needed for those. Everything else (sensor input, MCU control
signal, ADC output, protected line, main power input) is meant to leave
the PCB/enclosure entirely via the connectors already on each sheet, so
nothing else needs to cross sheet boundaries either.

Run: python3 generate_root_sheet.py
Requires: pip install kiutils
"""

import uuid as uuid_module

from kiutils.schematic import Schematic
from kiutils.items.common import Position, Effects, Font, Stroke, Fill, ColorRGBA, TitleBlock, Property
from kiutils.items.schitems import HierarchicalSheet, HierarchicalSheetProjectInstance, HierarchicalSheetProjectPath, HierarchicalSheetInstance


def uid():
    return str(uuid_module.uuid4())


def make_sheet(filename, sheet_name, x, y, width=60, height=40):
    sheet_uuid = uid()
    sh = HierarchicalSheet(
        position=Position(x, y),
        width=width,
        height=height,
        stroke=Stroke(width=0.254, type="default"),
        fill=ColorRGBA(0, 0, 0, 0),
        uuid=sheet_uuid,
        sheetName=Property(key="Sheetname", value=sheet_name,
                            position=Position(x, y - 1.27, 0),
                            effects=Effects(font=Font(height=1.27, width=1.27))),
        fileName=Property(key="Sheetfile", value=filename,
                           position=Position(x, y + height + 1.27, 0),
                           effects=Effects(font=Font(height=1.27, width=1.27))),
        instances=[HierarchicalSheetProjectInstance(
            name="EMP-Guardian",
            paths=[HierarchicalSheetProjectPath(sheetInstancePath="/", page="1")],
        )],
    )
    return sh, sheet_uuid


def main():
    sch = Schematic.create_new()
    sch.titleBlock = TitleBlock(
        title="EMP-Guardian - Top-Level Hierarchy",
        date="2026",
        revision="v1",
        company="EMP-Guardian (Ciprian Ștefan Pleșca)",
        comments={
            1: "Root sheet combining the three independently-validated",
            2: "circuit schematics. Power nets cross sheets via KiCad's",
            3: "project-wide power-symbol name matching (+3V3, +12V, GND) -",
            4: "no hierarchical labels needed. NOT validated on hardware.",
        },
    )

    sheet1, uuid1 = make_sheet("sensor_conditioning.kicad_sch", "Sensor Conditioning", x=20, y=20)
    sheet2, uuid2 = make_sheet("actuator_drive.kicad_sch", "Actuator Drive", x=120, y=20)
    sheet3, uuid3 = make_sheet("power_supply.kicad_sch", "Power Supply", x=20, y=90)

    sch.sheets = [sheet1, sheet2, sheet3]
    sch.sheetInstances = [HierarchicalSheetInstance(instancePath="/", page="1")]

    sch.to_file("EMP-Guardian.kicad_sch")
    print("Wrote EMP-Guardian.kicad_sch")
    print(f"sensor_conditioning sheet uuid: {uuid1}")
    print(f"actuator_drive sheet uuid:      {uuid2}")
    print(f"power_supply sheet uuid:        {uuid3}")


if __name__ == "__main__":
    main()
