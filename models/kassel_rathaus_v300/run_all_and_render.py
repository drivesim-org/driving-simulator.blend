#!/usr/bin/env python3
"""Single-pass Blender builder & QHD verification renderer for all 3 Kassel Rathaus GLBs."""
import sys

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_rathaus_main as bm
import build_rathaus_plaza_junction as bpj
import build_rathaus_surroundings as bsu
import render_rathaus_previews as rpv

if __name__ == "__main__":
    bm.build_rathaus_main()
    bpj.build_plaza_junction()
    bsu.build_surroundings()
    rpv.main()
