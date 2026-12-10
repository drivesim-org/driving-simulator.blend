# SPDX-License-Identifier: AGPL-3.0-only
"""
Automated audit for `generic_cranes_extra`:
  - World-space BVH floating-part check (0 floating parts, 1 connected island)
  - Ground-plane check (Z_min ~ 0.000 m)
  - Exact physics dimensions, pivot names, parent hierarchy & coordinates check
  - Clean GLB export verification (no studio meshes, all articulated pivots preserved)
"""

import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import crane_common as C


def _vec_ok(actual, expected, tol=0.02):
    return (Vector(actual) - Vector(expected)).length <= tol


def audit_loader_crane():
    blend_path = os.path.join(BASE_DIR, "loader_crane_truck.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    floating, components, stats = C.run_world_space_bvh_audit("loader_crane_truck", threshold=0.012)

    errors = []
    if len(floating) != 0:
        errors.append(f"floating parts: {len(floating)}")
    if len(components) != 1:
        errors.append(f"connected islands: {len(components)} (expected 1)")
    if abs(stats["bbox_min"].z) > 0.005:
        errors.append(f"Z_min={stats['bbox_min'].z:+.4f} (expected 0.000)")

    # Verify required articulated pivots & world coordinates
    expected_world = {
        "Outrigger_L":    (-1.20,  1.45, 0.85),
        "Outrigger_R":    ( 1.20,  1.45, 0.85),
        "Jack_L":         (-1.20,  1.45, 0.50),
        "Jack_R":         ( 1.20,  1.45, 0.50),
        "Turret":         ( 0.00,  1.45, 0.00),
        "InnerBoom":      ( 0.00,  1.60, 1.95),
        "OuterBoom":      ( 0.00,  3.75, 1.95),
        "BoomExt_1":      ( 0.00,  6.25, 1.95),
        "BoomExt_2":      ( 0.00,  6.35, 1.95),
        "BoomExt_3":      ( 0.00,  6.45, 1.95),
        "Wheel_FL_Steer": (-0.95,  2.40, 0.50),
        "Wheel_FR_Steer": ( 0.95,  2.40, 0.50),
        "Wheel_FL_Spin":  (-0.95,  2.40, 0.50),
        "Wheel_FR_Spin":  ( 0.95,  2.40, 0.50),
        "Wheel_RL_Spin":  (-0.90, -2.40, 0.50),
        "Wheel_RR_Spin":  ( 0.90, -2.40, 0.50),
    }
    expected_present = [
        "Door_FL", "Door_FR", "SteeringWheel",
        "Wheel_FL_Steer_Pivot", "Wheel_FR_Steer_Pivot",
        "Wheel_FL_Spin_Pivot", "Wheel_FR_Spin_Pivot",
        "Wheel_RL_Spin_Pivot", "Wheel_RR_Spin_Pivot",
    ]
    expected_parents = {
        "Jack_L": "Outrigger_L",
        "Jack_R": "Outrigger_R",
        "InnerBoom": "Turret",
        "OuterBoom": "InnerBoom",
        "BoomExt_1": "OuterBoom",
        "BoomExt_2": "OuterBoom",
        "BoomExt_3": "OuterBoom",
    }

    bpy.context.view_layer.update()
    for pname, exp_pos in expected_world.items():
        obj = bpy.data.objects.get(pname)
        if obj is None:
            errors.append(f"missing pivot: {pname}")
            continue
        wpos = obj.matrix_world.translation
        if not _vec_ok(wpos, exp_pos, tol=0.015):
            errors.append(f"pivot {pname} world={tuple(round(v, 3) for v in wpos)} != {exp_pos}")
    for pname in expected_present:
        if pname not in bpy.data.objects:
            errors.append(f"missing pivot: {pname}")
    for child_n, parent_n in expected_parents.items():
        ch = bpy.data.objects.get(child_n)
        if ch and (ch.parent is None or ch.parent.name != parent_n):
            errors.append(f"pivot {child_n} parent={ch.parent.name if ch.parent else None} != {parent_n}")

    # Verify required lamp materials exist
    for mat_n in ("HeadLight", "TailLight", "BrakeLight", "Blinker_L", "Blinker_R"):
        if mat_n not in bpy.data.materials:
            errors.append(f"missing lamp material: {mat_n}")

    # Verify timber deck height & flatbed bounds
    deck = bpy.data.objects.get("Flatbed_TimberDeck")
    if deck:
        zs = [(deck.matrix_world @ Vector(v)).z for v in deck.bound_box]
        ys = [(deck.matrix_world @ Vector(v)).y for v in deck.bound_box]
        if abs(max(zs) - 1.280) > 0.005:
            errors.append(f"flatbed deck top Z={max(zs):.3f} != 1.280")
        if abs(min(ys) - (-5.175)) > 0.05 or abs(max(ys) - 0.825) > 0.05:
            errors.append(f"flatbed Y=[{min(ys):.2f}, {max(ys):.2f}] out of spec")

    return "loader_crane_truck", stats, len(floating), len(components), errors


def audit_tower_crane():
    blend_path = os.path.join(BASE_DIR, "tower_crane.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    floating, components, stats = C.run_world_space_bvh_audit("tower_crane", threshold=0.012)

    errors = []
    if len(floating) != 0:
        errors.append(f"floating parts: {len(floating)}")
    if len(components) != 1:
        errors.append(f"connected islands: {len(components)} (expected 1)")
    if abs(stats["bbox_min"].z) > 0.005:
        errors.append(f"Z_min={stats['bbox_min'].z:+.4f} (expected 0.000)")
    if abs(stats["bbox_min"].y - (-15.0)) > 0.35 or abs(stats["bbox_max"].y - 50.1) > 0.35:
        errors.append(f"Y bounds=[{stats['bbox_min'].y:.2f}, {stats['bbox_max'].y:.2f}] expected ~[-15.0, +50.1]")
    if abs(stats["bbox_max"].z - 40.66) > 0.25:
        errors.append(f"Z_max={stats['bbox_max'].z:.2f} expected ~40.66")

    expected_world = {
        "Turret":     (0.0, 0.0, 0.0),
        "Trolley":    (0.0, 0.0, 0.0),
        "Anemometer": (0.0, 0.0, 40.60),
    }
    expected_parents = {
        "Trolley": "Turret",
        "Anemometer": "Turret",
    }
    bpy.context.view_layer.update()
    for pname, exp_pos in expected_world.items():
        obj = bpy.data.objects.get(pname)
        if obj is None:
            errors.append(f"missing pivot: {pname}")
            continue
        wpos = obj.matrix_world.translation
        if not _vec_ok(wpos, exp_pos, tol=0.015):
            errors.append(f"pivot {pname} world={tuple(round(v, 3) for v in wpos)} != {exp_pos}")
    for child_n, parent_n in expected_parents.items():
        ch = bpy.data.objects.get(child_n)
        if ch and (ch.parent is None or ch.parent.name != parent_n):
            errors.append(f"pivot {child_n} parent={ch.parent.name if ch.parent else None} != {parent_n}")

    return "tower_crane", stats, len(floating), len(components), errors


def audit_glb(glb_name, required_nodes):
    glb_path = os.path.join(C.EXPORT_DIR, glb_name)
    errors = []
    if not os.path.isfile(glb_path):
        return glb_name, 0, 0, [f"missing GLB: {glb_path}"]
    kb = os.path.getsize(glb_path) / 1024.0
    C.reset_scene()
    bpy.ops.import_scene.gltf(filepath=glb_path)
    stats = C.compute_model_stats(skip_prefixes=())
    studio_leaks = [o.name for o in bpy.data.objects if o.name.startswith("Studio_")]
    if studio_leaks:
        errors.append(f"studio objects leaked into GLB: {studio_leaks}")
    if abs(stats["bbox_min"].z) > 0.008:
        errors.append(f"GLB Z_min={stats['bbox_min'].z:+.4f} != 0.000")
    for n in required_nodes:
        if n not in bpy.data.objects:
            errors.append(f"missing GLB node: {n}")
    return glb_name, kb, stats["tris"], errors


def main():
    results = [
        audit_loader_crane(),
        audit_tower_crane(),
    ]
    glb_results = [
        audit_glb(
            "loader_crane_truck.glb",
            ["Outrigger_L", "Outrigger_R", "Jack_L", "Jack_R", "Turret",
             "InnerBoom", "OuterBoom", "BoomExt_1", "BoomExt_2", "BoomExt_3",
             "Wheel_FL_Steer", "Wheel_FR_Steer", "Wheel_FL_Spin", "Wheel_FR_Spin",
             "Wheel_RL_Spin", "Wheel_RR_Spin", "Door_FL", "Door_FR", "SteeringWheel"],
        ),
        audit_glb(
            "tower_crane.glb",
            ["Turret", "Trolley", "Anemometer"],
        ),
    ]

    any_fail = False
    print("\n================ GENERIC CRANES EXTRA AUDIT SUMMARY ================")
    for label, stats, n_fl, n_comp, errs in results:
        ok = len(errs) == 0
        if not ok:
            any_fail = True
        status = "PASS" if ok else "FAIL"
        print(
            f"  [{status}] {label:20s} | meshes={stats['meshes']:3d} | tris={stats['tris']:6,d} | "
            f"Z=[{stats['bbox_min'].z:+.3f},{stats['bbox_max'].z:+.2f}] | "
            f"Y=[{stats['bbox_min'].y:+.2f},{stats['bbox_max'].y:+.2f}] | "
            f"floating={n_fl} | islands={n_comp}"
        )
        for e in errs:
            print(f"         ERR: {e}")

    for glb_name, kb, tris, errs in glb_results:
        ok = len(errs) == 0
        if not ok:
            any_fail = True
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] GLB {glb_name:22s} | size={kb:7.1f} KB | tris={tris:6,d}")
        for e in errs:
            print(f"         ERR: {e}")
    print("====================================================================\n")

    if any_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
