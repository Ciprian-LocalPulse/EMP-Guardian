#!/usr/bin/env python3
"""
EMP-Guardian - KiCad PCB generator (component placement, no routing yet)
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Places real footprints (loaded from the kicad-footprints package, not
hand-drawn) on a board outline, with net assignments matching the
already-validated netlist from the corresponding schematic - so the
board is ready for autorouting/manual routing later, but contains no
copper traces yet (that's a deliberately separate, not-yet-done step -
see hardware/pcb/README.md).

This board covers sensor_conditioning.kicad_sch. Run:
    python3 generate_sensor_pcb.py
Requires: pip install kiutils
"""

import sys
sys.path.insert(0, ".")

from kiutils.board import Board, Net
from kiutils.footprint import Footprint
from kiutils.items.common import Position
from kiutils.items.gritems import GrRect
from kiutils.items.brditems import LayerToken

from pcb_common import (
    STANDARD_LAYERS, place_footprint, add_board_outline, assign_pad_net,
    FOOTPRINT_FILES, place_mounting_holes, check_no_collision,
)


def main():
    board = Board.create_new()
    board.layers = STANDARD_LAYERS

    add_board_outline(board, 0, 0, 70, 45)

    # Net table - names match sensor_conditioning.kicad_sch's validated
    # netlist EXACTLY (copied from the confirmed-correct kicad-cli netlist
    # export - see hardware/schematics/README.md's validation procedure).
    # Net 0 is always the implicit "no net" in KiCad.
    net_names = [
        "+3V3", "ADC_IN", "COIL_N", "COIL_P", "VREF", "GND",
        "Net-(U1-+IN)", "Net-(U1--IN)", "Net-(U1-OUT)",
        "Net-(U1-RG1)", "Net-(U1-RG2)",
    ]
    board.nets = [Net(number=0, name="")]
    board.nets += [Net(number=i + 1, name=n) for i, n in enumerate(net_names)]
    net_by_name = {n.name: n for n in board.nets}

    # ---- Component placement (mm, board-relative) ----
    # Layout mirrors the schematic's left-to-right signal flow:
    # coil input -> protection -> amp -> VREF/filter -> ADC output.
    j1 = place_footprint(board, FOOTPRINT_FILES["CONN_2_THT"], "J1", "ROGOWSKI_COIL", 8, 22)
    d1 = place_footprint(board, FOOTPRINT_FILES["DIODE_SOD123"], "D1", "BAV99", 18, 12, rot=90)
    d2 = place_footprint(board, FOOTPRINT_FILES["DIODE_SOD123"], "D2", "BAV99", 18, 18, rot=90)
    d3 = place_footprint(board, FOOTPRINT_FILES["DIODE_SOD123"], "D3", "BAV99", 18, 28, rot=90)
    d4 = place_footprint(board, FOOTPRINT_FILES["DIODE_SOD123"], "D4", "BAV99", 18, 34, rot=90)
    r1 = place_footprint(board, FOOTPRINT_FILES["R_0805"], "R1", "1k", 27, 15, rot=90)
    r2 = place_footprint(board, FOOTPRINT_FILES["R_0805"], "R2", "1k", 27, 31, rot=90)
    u1 = place_footprint(board, FOOTPRINT_FILES["SOIC8"], "U1", "AD8421", 38, 22)
    rg = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RG", "2.49k", 38, 10, rot=90)
    r3 = place_footprint(board, FOOTPRINT_FILES["R_0805"], "R3", "10k", 48, 8, rot=90)
    r4 = place_footprint(board, FOOTPRINT_FILES["R_0805"], "R4", "10k", 48, 13, rot=90)
    c1 = place_footprint(board, FOOTPRINT_FILES["C_0805"], "C1", "100nF", 53, 10, rot=90)
    c2 = place_footprint(board, FOOTPRINT_FILES["C_0805"], "C2", "100nF", 38, 34, rot=90)
    rf = place_footprint(board, FOOTPRINT_FILES["R_0805"], "RF", "1k", 52, 22, rot=90)
    cf = place_footprint(board, FOOTPRINT_FILES["C_0805"], "CF", "1nF", 58, 26, rot=90)
    j2 = place_footprint(board, FOOTPRINT_FILES["CONN_2_THT"], "J2", "TO_MCU_ADC", 64, 22)

    # ---- Net assignment per pad - copied 1:1 from the validated schematic
    # netlist, not re-derived by hand here (that's exactly the kind of
    # re-derivation that introduced bugs earlier in this project - see
    # CHANGELOG.md). Every (ref, pin): net pair below has a corresponding
    # line in the confirmed-correct `kicad-cli sch export netlist` output.
    assign_pad_net(j1, {"1": "COIL_P", "2": "COIL_N"}, net_by_name)
    assign_pad_net(d1, {"1": "COIL_P", "2": "+3V3"}, net_by_name)
    assign_pad_net(d2, {"1": "GND", "2": "COIL_P"}, net_by_name)
    assign_pad_net(d3, {"1": "COIL_N", "2": "+3V3"}, net_by_name)
    assign_pad_net(d4, {"1": "GND", "2": "COIL_N"}, net_by_name)
    assign_pad_net(r1, {"1": "Net-(U1-+IN)", "2": "COIL_P"}, net_by_name)
    assign_pad_net(r2, {"1": "Net-(U1--IN)", "2": "COIL_N"}, net_by_name)
    assign_pad_net(u1, {
        "1": "Net-(U1-RG1)",   # RG1
        "2": "Net-(U1--IN)",   # -IN
        "3": "Net-(U1-+IN)",   # +IN
        "4": "GND",            # -VS (single-supply)
        "5": "VREF",           # REF
        "6": "Net-(U1-OUT)",   # OUT (note: NOT the same net as ADC_IN - RF sits in between)
        "7": "+3V3",           # +VS
        "8": "Net-(U1-RG2)",   # RG2
    }, net_by_name)
    assign_pad_net(rg, {"1": "Net-(U1-RG1)", "2": "Net-(U1-RG2)"}, net_by_name)
    assign_pad_net(r3, {"1": "+3V3", "2": "VREF"}, net_by_name)
    assign_pad_net(r4, {"1": "VREF", "2": "GND"}, net_by_name)
    assign_pad_net(c1, {"1": "VREF", "2": "GND"}, net_by_name)
    assign_pad_net(c2, {"1": "+3V3", "2": "GND"}, net_by_name)
    assign_pad_net(rf, {"1": "ADC_IN", "2": "Net-(U1-OUT)"}, net_by_name)
    assign_pad_net(cf, {"1": "ADC_IN", "2": "GND"}, net_by_name)
    assign_pad_net(j2, {"1": "ADC_IN", "2": "GND"}, net_by_name)

    # ---- Mounting holes (4x M3, corner-inset) + rough collision check ----
    all_components = [j1, d1, d2, d3, d4, r1, r2, u1, rg, r3, r4, c1, c2, rf, cf, j2]
    holes = place_mounting_holes(board, 70, 45)
    problems = check_no_collision(holes, all_components)
    if problems:
        raise RuntimeError("Mounting hole collision check failed:\n" + "\n".join(problems))

    board.to_file("sensor_conditioning.kicad_pcb")
    print("Wrote sensor_conditioning.kicad_pcb")


if __name__ == "__main__":
    main()
