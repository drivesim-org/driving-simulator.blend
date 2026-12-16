#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Detailed FSB probe for arterial corridors: extracts asphalt edge polylines,
verge strips (mat 9), sidewalk strips (mat 7), and median gap candidates.
Strictly ASCII / English.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import redzone_common as rc
import baunatal_core_fsb_utils as fsu

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"


def scan_vertical_slices(g, GX0, GZ0, RES, x_list, z0, z1, step=2.0):
    """For each x in x_list, scan z from z0 to z1 and report contiguous runs of mats."""
    print(f"\n--- Vertical slices z=[{z0},{z1}] ---")
    for x in x_list:
        ix = int((x - GX0) / RES)
        runs = []
        cur = None
        st = None
        for z in range(int(z0), int(z1), 2):
            iz = int((z - GZ0) / RES)
            m = int(g[iz, ix])
            if m != cur:
                if cur is not None and cur != 255:
                    runs.append((cur, st, z))
                cur = m
                st = z
        if cur is not None and cur != 255:
            runs.append((cur, st, int(z1)))
        # merge tiny runs < 4m unless asphalt
        print(f"x={x}: " + ", ".join(f"{m}[{a}..{b}]" for m, a, b in runs if (b - a) >= 4 or m in (0, 9)))


def main():
    g = np.load(os.path.join(OUT_DIR, "fsb_mat_grid_2m.npy"))
    GX0, GZ0, RES = -460.0, -820.0, 2.0
    # Nordhoff diagonal? scan x slices 1080..1220
    scan_vertical_slices(g, GX0, GZ0, RES, [1080, 1100, 1120, 1140, 1160, 1180, 1200, 1220], -640, -340, 4)
    # Kirchbaunaer/Birkenallee vertical slices x=960..1080
    scan_vertical_slices(g, GX0, GZ0, RES, [940, 960, 980, 1000, 1020, 1040, 1060, 1080], -360, -150, 4)
    # Altenritter East horizontal slices at z=-600..-700
    print("\n--- Horizontal slices z=-700..-580 ---")
    for z in [-700, -680, -660, -640, -620, -600]:
        iz = int((z - GZ0) / RES)
        runs = []
        cur = None; st = None
        for x in range(640, 1240, 2):
            ix = int((x - GX0) / RES)
            m = int(g[iz, ix])
            if m != cur:
                if cur is not None and cur != 255:
                    runs.append((cur, st, x))
                cur = m; st = x
        if cur is not None and cur != 255:
            runs.append((cur, st, 1240))
        print(f"z={z}: " + ", ".join(f"{m}[{a}..{b}]" for m, a, b in runs if (b - a) >= 4 or m in (0, 9)))


if __name__ == "__main__":
    main()
