#!/usr/bin/env python3
"""
Unified RAM-safe single-session Blender runner for European Russia landmarks (DriveSim 3.0.0):
  1. Exports ru_moscow_city_kutuzovsky_hub.glb (validated <= 3.45 MB, 0 SOF2/WebP/Draco)
  2. Exports ru_moscow_kremlin_embankment.glb (validated <= 3.45 MB, 0 SOF2/WebP/Draco)
  3. Exports ru_kazan_kremlin_millennium_bridge.glb (validated <= 3.45 MB, 0 SOF2/WebP/Draco)
  4. Writes docs/game_assets/landmarks_eurasia/ru_west_landmarks.json
  5. Renders all 6 QHD (2560x1440) verification previews from the exported GLBs.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python run_all_and_render.py
"""
import gc
import os
import sys

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_moscow_city_kutuzovsky
import build_moscow_kremlin_embankment
import build_kazan_kremlin_millennium
import write_ru_west_manifest
import render_ru_west_previews


def main():
    print("=== [1/5] Building Moscow-City & Kutuzovsky Hub ===", flush=True)
    build_moscow_city_kutuzovsky.main()
    gc.collect()

    print("=== [2/5] Building Moscow Kremlin & Bolshoy Moskvoretsky Embankment ===", flush=True)
    build_moscow_kremlin_embankment.main()
    gc.collect()

    print("=== [3/5] Building Kazan Kremlin & Millennium Bridge ===", flush=True)
    build_kazan_kremlin_millennium.main()
    gc.collect()

    print("=== [4/5] Writing ru_west_landmarks.json manifest ===", flush=True)
    write_ru_west_manifest.main()

    print("=== [5/5] Rendering 6 QHD (2560x1440) verification previews ===", flush=True)
    render_ru_west_previews.main()
    print("=== ALL EUROPEAN RUSSIA LANDMARKS BUILT, VALIDATED & RENDERED! ===", flush=True)


if __name__ == "__main__":
    main()
