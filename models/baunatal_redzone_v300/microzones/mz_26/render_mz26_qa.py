#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz26_qa.py -- Render 2 driver eye-level (H=1.75 m) daylight QA views of MZ-26
from the exported GLB plus live FSB context and native tree proxies, and optionally
include adjacent existing Z4 landmarks in context.

Invoke via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 --python render_mz26_qa.py
"""
import json
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
for _p in (BASE_DIR, os.path.join(REDZONE_DIR, "mapkit"), REDZONE_DIR,
           "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_mz26 as B
from mapkit import render_qa_preview

QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz26"
OUT1 = os.path.join(QA_DIR, "qa_mz26_day1_eye.jpg")
OUT2 = os.path.join(QA_DIR, "qa_mz26_day2_eye.jpg")
GLB = B.OUT_GLB


def sample_ground(wx, wz):
    from mapkit import MapScene
    # placeholder replaced below by scene.fsb in main
    return 0.0


def main():
    scene = B.build_scene()
    fsb = scene.fsb
    os.makedirs(QA_DIR, exist_ok=True)
    # View 1: West approach along L3219 toward 4-way junction, eye height 1.75 m above local road
    # Verify road height at camera
    cam1_xz = (1048.0, -638.0)
    tgt1_xz = (1092.0, -627.0)
    cam1 = (cam1_xz[0], float(fsb.hgt_at(*cam1_xz)) + 1.75, cam1_xz[1])
    tgt1 = (tgt1_xz[0], float(fsb.hgt_at(*tgt1_xz)) + 1.55, tgt1_xz[1])
    print(f"[QA] View1 cam={cam1} tgt={tgt1}")
    render_qa_preview(scene, OUT1, cam_pos_world=cam1, cam_target_world=tgt1,
                      res_x=1280, res_y=720, sun_azim_deg=235.0, sun_elev_deg=34.0,
                      lens=26.0, glb_path=GLB)
    # Rebuild scene object isn't needed for second preview? render_qa_preview resets bpy each call; scene accumulators intact.
    # View 2: South-east approach along L3219 looking NW toward junctions & hillside houses
    cam2_xz = (1136.0, -611.0)
    tgt2_xz = (1097.0, -629.0)
    cam2 = (cam2_xz[0], float(fsb.hgt_at(*cam2_xz)) + 1.75, cam2_xz[1])
    tgt2 = (tgt2_xz[0], float(fsb.hgt_at(*tgt2_xz)) + 1.75, tgt2_xz[1])
    print(f"[QA] View2 cam={cam2} tgt={tgt2}")
    render_qa_preview(scene, OUT2, cam_pos_world=cam2, cam_target_world=tgt2,
                      res_x=1280, res_y=720, sun_azim_deg=235.0, sun_elev_deg=34.0,
                      lens=26.0, glb_path=GLB)
    print("[QA] wrote", OUT1, OUT2)


if __name__ == "__main__":
    main()
