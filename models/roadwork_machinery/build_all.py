# -*- coding: utf-8 -*-
"""
Master builder script: builds all 4 roadwork & warehouse machinery models
(`mini_excavator`, `road_roller`, `bauwagen`, `pallet_jack`), verifies
BVH floating-part audits, exports clean GLBs, and saves `.blend` files.
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import build_mini_excavator
import build_road_roller
import build_bauwagen
import build_pallet_jack


def main():
    build_mini_excavator.build()
    build_road_roller.build()
    build_bauwagen.build()
    build_pallet_jack.build()
    print("[ALL DONE] Built and audited all 4 roadwork_machinery models.")


if __name__ == "__main__":
    main()
