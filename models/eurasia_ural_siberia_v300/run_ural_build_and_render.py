#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single-session Blender 5.3.1 runner for:
  1. Ural & Western Siberia (lon <= 82.5 deg E, excluding Novosibirsk): 4 GLBs + 4 QHD previews
  2. European Russia (Moscow-City, Moscow Kremlin, Kazan Kremlin): 6 QHD previews from deployed GLBs
Run ONLY via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 --python run_ural_build_and_render.py
"""

import gc
import os
import sys

URAL_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ural_siberia_v300"
RU_WEST_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300"
for d in (URAL_DIR, RU_WEST_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_eurasia_ural_siberia
import render_eurasia_previews
import render_ru_west_previews


def main():
    print("=== [1/3] Building 4 Ural & Western Siberia GLBs ===", flush=True)
    build_eurasia_ural_siberia.main()
    gc.collect()
    print("=== [2/3] Rendering 4 Ural & Western Siberia QHD Previews ===", flush=True)
    render_eurasia_previews.main()
    gc.collect()
    print("=== [3/3] Rendering 6 European Russia QHD Previews ===", flush=True)
    render_ru_west_previews.main()
    gc.collect()
    print("=== DONE: Ural & Western Siberia + European Russia ===", flush=True)


if __name__ == "__main__":
    main()
