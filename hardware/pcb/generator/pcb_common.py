#!/usr/bin/env python3
"""
EMP-Guardian - shared PCB generation helpers
Author: Ciprian Ștefan Pleșca
License: CERN-OHL-S v2 (see LICENSE-HARDWARE)

Common building blocks for hardware/schematics/generator/generate_*_pcb.py
scripts: the standard 2-layer layer stack (copied from a real KiCad demo
board rather than hand-typed, for the same reason symbols.py loads real
library symbols instead of hand-drawing them - see that file's docstring),
a footprint-loading/placement helper, a board-outline helper, and a
per-pad net assignment helper.
"""

from kiutils.board import Net
from kiutils.footprint import Footprint
from kiutils.items.common import Position
from kiutils.items.gritems import GrRect
from kiutils.items.brditems import LayerToken


# Standard KiCad 2-layer stack (F.Cu/B.Cu plus the usual non-copper
# layers). Matches a real KiCad-authored board exactly - see this
# project's hardware/schematics/README.md "PCB footprints" section for
# how this was obtained (not hand-typed).
STANDARD_LAYERS = [
    LayerToken(ordinal=0, name="F.Cu", type="signal", userName=None),
    LayerToken(ordinal=31, name="B.Cu", type="signal", userName=None),
    LayerToken(ordinal=32, name="B.Adhes", type="user", userName="B.Adhesive"),
    LayerToken(ordinal=33, name="F.Adhes", type="user", userName="F.Adhesive"),
    LayerToken(ordinal=34, name="B.Paste", type="user", userName=None),
    LayerToken(ordinal=35, name="F.Paste", type="user", userName=None),
    LayerToken(ordinal=36, name="B.SilkS", type="user", userName="B.Silkscreen"),
    LayerToken(ordinal=37, name="F.SilkS", type="user", userName="F.Silkscreen"),
    LayerToken(ordinal=38, name="B.Mask", type="user", userName=None),
    LayerToken(ordinal=39, name="F.Mask", type="user", userName=None),
    LayerToken(ordinal=40, name="Dwgs.User", type="user", userName="User.Drawings"),
    LayerToken(ordinal=41, name="Cmts.User", type="user", userName="User.Comments"),
    LayerToken(ordinal=42, name="Eco1.User", type="user", userName="User.Eco1"),
    LayerToken(ordinal=43, name="Eco2.User", type="user", userName="User.Eco2"),
    LayerToken(ordinal=44, name="Edge.Cuts", type="user", userName=None),
    LayerToken(ordinal=45, name="Margin", type="user", userName=None),
    LayerToken(ordinal=46, name="B.CrtYd", type="user", userName="B.Courtyard"),
    LayerToken(ordinal=47, name="F.CrtYd", type="user", userName="F.Courtyard"),
    LayerToken(ordinal=48, name="B.Fab", type="user", userName=None),
    LayerToken(ordinal=49, name="F.Fab", type="user", userName=None),
]

# Real footprint files from the kicad-footprints package (7.0.11-1),
# confirmed present on disk before being referenced here - see
# hardware/schematics/README.md for the exact verification commands.
FOOTPRINT_FILES = {
    "R_0805": "/usr/share/kicad/footprints/Resistor_SMD.pretty/R_0805_2012Metric.kicad_mod",
    "C_0805": "/usr/share/kicad/footprints/Capacitor_SMD.pretty/C_0805_2012Metric.kicad_mod",
    "DIODE_SOD123": "/usr/share/kicad/footprints/Diode_SMD.pretty/D_SOD-123.kicad_mod",
    "CONN_2_THT": "/usr/share/kicad/footprints/Connector_PinHeader_2.54mm.pretty/PinHeader_1x02_P2.54mm_Vertical.kicad_mod",
    "SOIC8": "/usr/share/kicad/footprints/Package_SO.pretty/SOIC-8_3.9x4.9mm_P1.27mm.kicad_mod",
    "SOT223_3": "/usr/share/kicad/footprints/Package_TO_SOT_SMD.pretty/SOT-223-3_TabPin2.kicad_mod",
    "TO220_3": "/usr/share/kicad/footprints/Package_TO_SOT_THT.pretty/TO-220-3_Vertical.kicad_mod",
    "INDUCTOR_7X7": "/usr/share/kicad/footprints/Inductor_SMD.pretty/L_7.3x7.3_H4.5.kicad_mod",
}


def add_board_outline(board, x0, y0, x1, y1, width=0.15):
    board.graphicItems.append(GrRect(
        start=Position(x0, y0), end=Position(x1, y1),
        layer="Edge.Cuts", width=width))


def place_footprint(board, footprint_file, reference, value, x, y, rot=0):
    """Loads a real footprint file, sets its reference/value silkscreen
    text and board position, appends it to the board, and returns the
    Footprint object (so callers can then assign nets to its pads)."""
    fp = Footprint.from_file(footprint_file)
    fp.position = Position(x, y, rot)
    for item in fp.graphicItems:
        if getattr(item, "type", None) == "reference":
            item.text = reference
        elif getattr(item, "type", None) == "value":
            item.text = value
    board.footprints.append(fp)
    return fp


def assign_pad_net(footprint, pad_to_netname, net_by_name):
    """pad_to_netname: {pad_number: net_name}. Raises KeyError loudly if
    a referenced net name or pad number doesn't exist, rather than
    silently leaving a pad unconnected - the same "fail loud" preference
    used throughout this project's schematic generators.

    Pad numbers are compared as strings regardless of how kiutils parsed
    them - some footprint files store bare numeric pad refs that kiutils
    turns into int, others store quoted strings; comparing str(...) on
    both sides avoids depending on which one a given .kicad_mod uses."""
    pads_by_number = {str(p.number): p for p in footprint.pads}
    for pad_num, net_name in pad_to_netname.items():
        pad_num = str(pad_num)
        if pad_num not in pads_by_number:
            raise KeyError(f"footprint has no pad '{pad_num}' (has: {list(pads_by_number)})")
        if net_name not in net_by_name:
            raise KeyError(f"unknown net name '{net_name}'")
        net = net_by_name[net_name]
        pad = pads_by_number[pad_num]
        pad.net = net
        pad.pinFunction = None


MOUNTING_HOLE_FILE = "/usr/share/kicad/footprints/MountingHole.pretty/MountingHole_3.2mm_M3.kicad_mod"


def place_mounting_holes(board, board_w, board_d, inset=4, ref_prefix="MH"):
    """Places 4 M3 clearance mounting holes at (inset, inset) from each
    corner of a board_w x board_d board. No net assignment needed - a
    plain mechanical clearance hole (np_thru_hole) carries no signal.
    Returns the list of placed Footprint objects, so callers can check
    their positions against component placements (see
    check_no_collision) before trusting the layout."""
    holes = []
    positions = [
        (inset, inset), (board_w - inset, inset),
        (inset, board_d - inset), (board_w - inset, board_d - inset),
    ]
    for i, (x, y) in enumerate(positions, start=1):
        fp = Footprint.from_file(MOUNTING_HOLE_FILE)
        fp.position = Position(x, y, 0)
        for item in fp.graphicItems:
            if getattr(item, "type", None) == "reference":
                item.text = f"{ref_prefix}{i}"
            elif getattr(item, "type", None) == "value":
                item.text = "M3"
        board.footprints.append(fp)
        holes.append(fp)
    return holes


def check_no_collision(holes, placed_components, min_clearance=3.0):
    """Rough heuristic collision check: flags any mounting hole whose
    center is closer than min_clearance (mm) to any placed component's
    center. This is NOT a real courtyard/clearance DRC (see
    hardware/pcb/README.md on why that's not available in this KiCad
    version) - it's a coarse, better-than-nothing sanity check, and
    every flagged pair should still be confirmed by eye in the rendered
    SVG, not trusted on this check alone."""
    problems = []
    for hole in holes:
        hx, hy = hole.position.X, hole.position.Y
        for comp in placed_components:
            cx, cy = comp.position.X, comp.position.Y
            dist = ((hx - cx) ** 2 + (hy - cy) ** 2) ** 0.5
            if dist < min_clearance:
                ref = next((it.text for it in comp.graphicItems
                            if getattr(it, "type", None) == "reference"), "?")
                problems.append(f"hole at ({hx},{hy}) is {dist:.1f}mm from {ref} at ({cx},{cy})")
    return problems
