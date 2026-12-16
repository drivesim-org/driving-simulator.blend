#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run both landmark GLB export and QHD preview rendering in one Blender session."""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import build_eurasia_pl_cz
import render_pl_cz_previews

if __name__ == "__main__":
    build_eurasia_pl_cz.main()
    render_pl_cz_previews.main()
