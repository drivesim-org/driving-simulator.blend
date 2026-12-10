# -*- coding: utf-8 -*-
"""
Automated world-space BVH floating-part audit, pivot check, ground-plane check,
and triangle-count report across all 4 saved `.blend` models in `roadwork_machinery`.
"""

import os
import sys

import bpy

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import common as C

MODELS = [
    ("mini_excavator", "mini_excavator.blend", ["Turret", "Boom", "Arm", "Bucket"]),
    ("road_roller",    "road_roller.blend",    ["Drum_F", "Drum_R", "Articulation_Pivot"]),
    ("bauwagen",       "bauwagen.blend",       ["Door"]),
    ("pallet_jack",    "pallet_jack.blend",    ["Tiller"]),
]


def main():
    summary = []
    any_fail = False
    for label, blend_file, required_pivots in MODELS:
        blend_path = os.path.join(BASE_DIR, blend_file)
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        missing_pivots = [p for p in required_pivots if p not in bpy.data.objects]
        floating, components, stats = C.run_world_space_bvh_audit(label)
        ground_ok = abs(stats["bbox_min"].z) <= 0.005
        passed = (len(floating) == 0 and len(components) == 1 and not missing_pivots and ground_ok)
        if not passed:
            any_fail = True
        summary.append((label, stats, len(floating), len(components), missing_pivots, ground_ok, passed))

    print("\n================ ROADWORK MACHINERY AUDIT SUMMARY ================")
    for label, stats, n_fl, n_comp, miss, g_ok, ok in summary:
        status = "PASS" if ok else "FAIL"
        print(
            f"  [{status}] {label:16s} | meshes={stats['meshes']:3d} | tris={stats['tris']:6,d} | "
            f"Z_min={stats['bbox_min'].z:+.4f}m | floating={n_fl} | islands={n_comp} | "
            f"missing_pivots={miss}"
        )
    print("==================================================================\n")
    if any_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
