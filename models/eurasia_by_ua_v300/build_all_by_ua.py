#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single-session Blender 5.3.1 (-t 2) runner that builds all 3 Belarus, Baltics & Ukraine
iconic landmarks (GLB <= 3.45 MB, PolyHaven PBR, baseline JPEG, 0 Draco/WebP/SOF2)
and renders their QHD (2560x1440) EEVEE hero previews.
"""

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import build_brest_border_gateway
import build_minsk_city_gates
import build_vilnius_gediminas_bridge
import render_by_ua_previews


def main():
    print("=== [1/3] Rebuilding polished BY Minsk City Gates (Privokzalnaya Sq) ===")
    build_minsk_city_gates.main()
    print("=== [2/3] Rebuilding polished LT Vilnius Gediminas Tower & Mindaugas Bridge ===")
    build_vilnius_gediminas_bridge.main()
    print("=== [3/3] Rendering QHD 2560x1440 EEVEE Previews (02 & 03) ===")
    render_by_ua_previews.main(only=("02", "03"))
    print("=== POLISHED MINSK & VILNIUS LANDMARKS & PREVIEWS COMPLETE ===")


if __name__ == "__main__":
    main()
