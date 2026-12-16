#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Single-session batched Blender runner to upgrade kastenwagen, bus_citaro, bus_setra
(and optionally offroad_6x6) plus render all 16 QHD showcase panels in one fair-queue slot!
"""

import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import build_offroad_6x6
import build_kastenwagen
import upgrade_bus_citaro
import upgrade_bus_setra
import render_fleet_v300_qhd


def main():
    p6 = os.path.join(BASE_DIR, "offroad_6x6_lod0.glb")
    # Build offroad_6x6 if not freshly updated in the last 10 minutes
    if not os.path.exists(p6) or (time.time() - os.path.getmtime(p6)) > 600:
        print("=== [0/4] Building 6x6 Timber Logging Truck ===")
        build_offroad_6x6.build_offroad_6x6()
    print("=== [1/4] Building Kastenwagen Sprinter 901 ===")
    build_kastenwagen.build_kastenwagen()
    print("=== [2/4] Upgrading Mercedes-Benz Citaro O530 (1998) ===")
    upgrade_bus_citaro.upgrade_bus_citaro()
    print("=== [3/4] Upgrading Setra S315NF (1996) ===")
    upgrade_bus_setra.upgrade_bus_setra()
    print("=== [4/4] Rendering 16 QHD Panels for All 4 Vehicles ===")
    for vid, sc, shots in render_fleet_v300_qhd.VEHICLE_SHOTS:
        render_fleet_v300_qhd.render_vehicle(vid, sc, shots)
    print("=== BATCH FLEET UPGRADE & RENDER COMPLETE ===")


if __name__ == "__main__":
    main()
