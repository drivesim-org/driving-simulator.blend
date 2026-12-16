#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_and_render_stadtpark.py -- Single Blender queue-invocation wrapper:
  1. Runs build_stadtpark.main() to build and export bz_redzone_stadtpark_paths.glb
  2. Runs render_stadtpark_qa.main() to render both eye-level QA views in context.

Strictly ASCII / English identifiers (zero Cyrillic).
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import build_stadtpark
import render_stadtpark_qa

if __name__ == "__main__":
    print("=== [combined] running build_stadtpark ===", flush=True)
    build_stadtpark.main()
    print("=== [combined] running render_stadtpark_qa ===", flush=True)
    render_stadtpark_qa.main()
    print("=== [combined] DONE ===", flush=True)
