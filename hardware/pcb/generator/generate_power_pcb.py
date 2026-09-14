#!/usr/bin/env python3
"""
EMP-Guardian - KiCad PCB generator for the power supply circuit
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Component placement only, no copper routing yet - see
hardware/schematics/generator/pcb_common.py's docstring and
hardware/schematics/README.md for the validation procedure applied here.

BT1 (the backup supercapacitor) is deliberately NOT physically placed on
this board, same as its footprint being deliberately unset in
power_supply.kicad_sch - its real footprint depends on the specific part
chosen. The nets it connects to (Net-(D2-A)) are still defined and
present on D2/RCHG's pads, ready for BT1 once a part is picked.

Net assignments below are copied 1:1 from power_supply.kicad_sch's
already-validated `kicad-cli sch export netlist` output, not re-derived
by hand.

Run: python3 generate_power_pcb.py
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

    add_board_outline(board, 0, 0, 90, 55)

    net_names = [
        "+3V3", "+12V", "GND",
        "Net-(D1-A)", "Net-(D1-K)", "Net-(D2-A)", "Net-(D3-A)",
        "Net-(U2-CT)", "Net-(U2-FB)", "Net-(U2-IPK)",
    ]
    board.nets = [Net(number=0, name="")]
    board.nets += [Net(number=i + 1, name=n) for i, n in enumerate(net_names)]
    net_by_name = {n.name: n for n in board.nets}

    # ---- Placement: main input + backup (left) -> VSYS -> LDO branch ----
    # ---- (upper right, +3V3) and boost branch (lower right, +12V) ----
    j1 = place_footprint(board, FOOTPRINT_FILES["CONN_2_THT"], "J1", "MAIN_5V_IN", 8, 10)
    d1 = place_footprint(board, FOOTPRINT_FILES["DIODE_SOD123"], "D1", "1N5819", 20, 10, rot=90)
    rchg = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RCHG", "100", 20, 20, rot=90)
    d2 = place_footprint(board, FOOTPRINT_FILES["DIODE_SOD123"], "D2", "1N5819", 20, 30, rot=90)
    # BT1 intentionally not placed - see module docstring
    cvsys = place_footprint(board, FOOTPRINT_FILES["C_0805"], "CVSYS", "10uF", 32, 15, rot=90)

    u1 = place_footprint(board, FOOTPRINT_FILES["SOT223_3"], "U1", "AMS1117-3.3", 48, 8)
    cin1 = place_footprint(board, FOOTPRINT_FILES["C_0805"], "CIN1", "10uF", 40, 8, rot=90)
    cout1 = place_footprint(board, FOOTPRINT_FILES["C_0805"], "COUT1", "22uF", 58, 8, rot=90)

    u2 = place_footprint(board, FOOTPRINT_FILES["SOIC8"], "U2", "MC34063", 48, 30)
    ct = place_footprint(board, FOOTPRINT_FILES["C_0805"], "CT", "330pF", 38, 24, rot=90)
    rsc = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RSC", "0.33", 38, 36, rot=90)
    l1 = place_footprint(board, FOOTPRINT_FILES["INDUCTOR_7X7"], "L1", "100uH", 62, 22, rot=90)
    d3 = place_footprint(board, FOOTPRINT_FILES["DIODE_SOD123"], "D3", "SS34", 72, 22)
    cout2 = place_footprint(board, FOOTPRINT_FILES["C_0805"], "COUT2", "47uF", 80, 22, rot=90)
    rfb1 = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RFB1", "36k", 80, 32, rot=90)
    rfb2 = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RFB2", "4.7k", 80, 40, rot=90)

    # ---- Net assignment - copied verbatim from the validated schematic netlist ----
    assign_pad_net(j1, {"1": "Net-(D1-A)", "2": "GND"}, net_by_name)
    assign_pad_net(d1, {"1": "Net-(D1-A)", "2": "Net-(D1-K)"}, net_by_name)
    assign_pad_net(rchg, {"1": "Net-(D1-K)", "2": "Net-(D2-A)"}, net_by_name)
    assign_pad_net(d2, {"1": "Net-(D2-A)", "2": "Net-(D1-K)"}, net_by_name)
    assign_pad_net(cvsys, {"1": "Net-(D1-K)", "2": "GND"}, net_by_name)

    assign_pad_net(u1, {"1": "GND", "2": "+3V3", "3": "Net-(D1-K)"}, net_by_name)
    assign_pad_net(cin1, {"1": "Net-(D1-K)", "2": "GND"}, net_by_name)
    assign_pad_net(cout1, {"1": "+3V3", "2": "GND"}, net_by_name)

    assign_pad_net(u2, {
        "1": "Net-(D3-A)",    # SWC
        "2": "Net-(U2-IPK)",  # SWE
        "3": "Net-(U2-CT)",   # CT
        "4": "GND",           # GND
        "5": "Net-(U2-FB)",   # FB
        "6": "Net-(D1-K)",    # VCC
        "7": "Net-(U2-IPK)",  # IPK
        "8": "Net-(D3-A)",    # DRC
    }, net_by_name)
    assign_pad_net(ct, {"1": "Net-(U2-CT)", "2": "GND"}, net_by_name)
    assign_pad_net(rsc, {"1": "Net-(U2-IPK)", "2": "GND"}, net_by_name)
    assign_pad_net(l1, {"1": "Net-(D1-K)", "2": "Net-(D3-A)"}, net_by_name)
    assign_pad_net(d3, {"1": "Net-(D3-A)", "2": "+12V"}, net_by_name)
    assign_pad_net(cout2, {"1": "+12V", "2": "GND"}, net_by_name)
    assign_pad_net(rfb1, {"1": "+12V", "2": "Net-(U2-FB)"}, net_by_name)
    assign_pad_net(rfb2, {"1": "Net-(U2-FB)", "2": "GND"}, net_by_name)

    # ---- Mounting holes (4x M3, corner-inset) + rough collision check ----
    all_components = [j1, d1, rchg, d2, cvsys, u1, cin1, cout1, u2, ct, rsc,
                       l1, d3, cout2, rfb1, rfb2]
    holes = place_mounting_holes(board, 90, 55)
    problems = check_no_collision(holes, all_components)
    if problems:
        raise RuntimeError("Mounting hole collision check failed:\n" + "\n".join(problems))

    board.to_file("power_supply.kicad_pcb")
    print("Wrote power_supply.kicad_pcb")


if __name__ == "__main__":
    main()
