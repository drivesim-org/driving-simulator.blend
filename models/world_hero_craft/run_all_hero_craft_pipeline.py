#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single-Session Blender Pipeline for DriveSim 3.0.0 World Hero Craft:
  1. Build & verify kassel_barge_ms_fulda.glb
  2. Build & verify reinhardshagen_weser_ferry_boat.glb
  3. Build & verify kassel_fulda_excursion_ship.glb
  4. Build & verify kassel_christoph7_h135.glb
  5. Atomically register kassel_barge_ms_fulda + reinhardshagen_weser_ferry_boat in landmarks.json
  6. Render ALL 5 QHD (2560x1440) EEVEE preview images into world_hero_craft_preview/

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender -b -t 2 --python run_all_hero_craft_pipeline.py
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from build_barge_ms_fulda import build_ms_fulda_barge
from build_bonus_hero_craft import (
    build_weser_ferry,
    build_ms_hessen_excursion_ship,
    build_christoph7_h135,
)
from register_world_hero_craft import register_entries
from render_world_hero_previews import render_all
from craft_geom import verify_glb_quality

LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"


def main():
    print("\n=== STEP A: Building 4 Standalone World Hero Craft GLBs ===")
    build_ms_fulda_barge()
    build_weser_ferry()
    build_ms_hessen_excursion_ship()
    build_christoph7_h135()

    print("\n=== STEP B: Registering MS Fulda & Weserfaehre atomically in landmarks.json ===")
    register_entries()

    print("\n=== STEP C: Auditing ALL 5 Hero Craft GLBs against strict DriveSim gates ===")
    for fn in [
        "kassel_calden_airport_ksf.glb",
        "kassel_barge_ms_fulda.glb",
        "reinhardshagen_weser_ferry_boat.glb",
        "kassel_fulda_excursion_ship.glb",
        "kassel_christoph7_h135.glb",
    ]:
        verify_glb_quality(os.path.join(LM_DIR, fn))

    print("\n=== STEP D: Rendering ALL 5 QHD (2560x1440) EEVEE Hero Previews ===")
    render_all()
    print("\n=== WORLD HERO CRAFT PIPELINE COMPLETE ===")


if __name__ == "__main__":
    main()
