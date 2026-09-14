#!/usr/bin/env python3
"""
EMP-Guardian - KiCad PCB generator for the actuator drive circuit
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Component placement only, no copper routing yet - see
hardware/schematics/generator/pcb_common.py's docstring and
hardware/schematics/README.md for the validation procedure applied here.

Net assignments below are copied 1:1 from actuator_drive.kicad_sch's
already-validated `kicad-cli sch export netlist` output, not re-derived
by hand - re-deriving from memory is exactly what introduced bugs
earlier in this project (see CHANGELOG.md).

Run: python3 generate_actuator_pcb.py
Requires: pip install kiutils
"""

import sys
sys.path.insert(0, ".")

from kiutils.board import Board, Net

from pcb_common import (
    STANDARD_LAYERS, place_footprint, add_board_outline, assign_pad_net,
    FOOTPRINT_FILES, place_mounting_holes, check_no_collision,
)


def main():
    board = Board.create_new()
    board.layers = STANDARD_LAYERS

    add_board_outline(board, 0, 0, 65, 45)

    net_names = [
        "+12V", "/SHIELD_CTRL", "GND",
        "Net-(Q1-D)", "Net-(Q1-G)", "Net-(Q1-S)", "Net-(Q2-D)", "Net-(U1-OUT)",
    ]
    board.nets = [Net(number=0, name="")]
    board.nets += [Net(number=i + 1, name=n) for i, n in enumerate(net_names)]
    net_by_name = {n.name: n for n in board.nets}

    # ---- Placement: control in (left) -> driver -> gate network -> ----
    # ---- back-to-back MOSFETs -> protected line connectors (right) ----
    j1 = place_footprint(board, FOOTPRINT_FILES["CONN_2_THT"], "J1", "FROM_MCU_CTRL", 8, 22)
    u1 = place_footprint(board, FOOTPRINT_FILES["SOIC8"], "U1", "TC4429", 22, 15)
    c1 = place_footprint(board, FOOTPRINT_FILES["C_0805"], "C1", "100nF", 22, 30, rot=90)
    rgate = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RGATE", "10", 35, 15, rot=90)
    rpd = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RPD", "100k", 35, 30, rot=90)
    q1 = place_footprint(board, FOOTPRINT_FILES["TO220_3"], "Q1", "IRFZ44N", 48, 10, rot=90)
    q2 = place_footprint(board, FOOTPRINT_FILES["TO220_3"], "Q2", "IRFZ44N", 48, 35, rot=90)
    j2 = place_footprint(board, FOOTPRINT_FILES["CONN_2_THT"], "J2", "PROTECTED_LINE_IN", 58, 10)
    j3 = place_footprint(board, FOOTPRINT_FILES["CONN_2_THT"], "J3", "PROTECTED_LINE_OUT", 58, 35)

    # ---- Net assignment - copied verbatim from the validated schematic netlist ----
    assign_pad_net(j1, {"1": "/SHIELD_CTRL", "2": "GND"}, net_by_name)
    assign_pad_net(u1, {
        "1": "",             # NC
        "2": "/SHIELD_CTRL", # IN
        "3": "GND",          # GND
        "4": "",             # NC
        "5": "",             # NC
        "6": "+12V",         # VDD
        "7": "Net-(U1-OUT)", # OUT
        "8": "",             # NC
    }, net_by_name)
    assign_pad_net(c1, {"1": "+12V", "2": "GND"}, net_by_name)
    assign_pad_net(rgate, {"1": "Net-(U1-OUT)", "2": "Net-(Q1-G)"}, net_by_name)
    assign_pad_net(rpd, {"1": "Net-(Q1-G)", "2": "Net-(Q1-S)"}, net_by_name)
    # TO-220-3 THT MOSFET: the footprint only knows physical pad
    # positions (1/2/3 left-to-right), not which is Gate/Drain/Source -
    # that mapping comes from the IRFZ44N datasheet's standard TO-220
    # pinout (front view, tab facing away: 1=Gate, 2=Drain, 3=Source).
    # Verify against the datasheet before fabrication, same as every
    # other IC pinout assumption in this project.
    assign_pad_net(q1, {"1": "Net-(Q1-G)", "2": "Net-(Q1-D)", "3": "Net-(Q1-S)"}, net_by_name)
    assign_pad_net(q2, {"1": "Net-(Q1-G)", "2": "Net-(Q2-D)", "3": "Net-(Q1-S)"}, net_by_name)
    assign_pad_net(j2, {"1": "Net-(Q1-D)", "2": "Net-(Q1-S)"}, net_by_name)
    assign_pad_net(j3, {"1": "Net-(Q2-D)", "2": "Net-(Q1-S)"}, net_by_name)

    # ---- Mounting holes (4x M3, corner-inset) + rough collision check ----
    all_components = [j1, u1, c1, rgate, rpd, q1, q2, j2, j3]
    holes = place_mounting_holes(board, 65, 45)
    problems = check_no_collision(holes, all_components)
    if problems:
        raise RuntimeError("Mounting hole collision check failed:\n" + "\n".join(problems))

    board.to_file("actuator_drive.kicad_pcb")
    print("Wrote actuator_drive.kicad_pcb")


if __name__ == "__main__":
    main()
