#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single-session Blender 5.3.1 builder + rich-context QHD preview renderer for:
  - lv_riga_vansu_oldtown.glb
  - ee_tallinn_viru_oldtown.glb
  - ua_kyiv_maidan_independence.glb
  - 3 QHD previews in eurasia_baltics_north_preview/
  - 1 rich-environment QHD re-render of Brest M1/E30 KPP in eurasia_by_ua_preview/

Run ONLY via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python build_all_baltics_north.py
"""

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import build_riga_vansu_oldtown
import build_tallinn_viru_oldtown
import build_kyiv_maidan_independence
import render_baltics_north_previews


def main():
    print("=== [1/4] Building Riga Vansu Bridge & Old Town (LV) ===")
    build_riga_vansu_oldtown.main()
    print("=== [2/4] Building Tallinn Viru Gate & Old Town (EE) ===")
    build_tallinn_viru_oldtown.main()
    print("=== [3/4] Building Kyiv Maidan Nezalezhnosti (UA) ===")
    build_kyiv_maidan_independence.main()
    print("=== [4/4] Rendering 4 Rich-Context QHD Previews (Riga, Tallinn, Kyiv + Brest KPP) ===")
    render_baltics_north_previews.main()
    print("=== DONE: world-baltics-north landmarks + 4 rich QHD previews ===")


if __name__ == "__main__":
    main()
