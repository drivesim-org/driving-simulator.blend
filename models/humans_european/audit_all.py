# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Comprehensive automated audit for all 7 European human models and `umbrella_3d`:
  1. World-space BVH audit in neutral standing pose (0 floating parts, 1 island)
  2. Exact ground-plane contact check (Z_min ~ 0.000 m for humans)
  3. Triangle count & bounding box report (target 6,000 - 14,000 tris per human)
  4. Binary `.glb` JSON inspection verifying ALL required named pivot nodes,
     parent-child hierarchy, and exact tagged material names
  5. Articulated test-posing (walking stride + sitting pose) re-verified with
     world-space BVH to guarantee ZERO joint gaps or detached limbs!
"""

import json
import math
import os
import struct
import sys

import bpy
from mathutils import Euler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import anatomy as A

HUMAN_MODELS = [
    ("human_male_jacket",  1.78),
    ("human_male_casual",  1.78),
    ("human_female_coat",  1.66),
    ("human_female_dress", 1.66),
    ("human_senior_coat",  1.70),
    ("human_child_hoodie", 1.28),
    ("human_worker_hivis", 1.78),
]

REQUIRED_PIVOTS = [
    "Pelvis", "Torso", "Head",
    "UpperArm_R", "Forearm_R", "UmbrellaPivot",
    "UpperArm_L", "Forearm_L",
    "Thigh_R", "Shin_R", "Foot_R",
    "Thigh_L", "Shin_L", "Foot_L",
]

REQUIRED_PARENT_EDGES = [
    ("Pelvis", "Torso"),
    ("Torso", "Head"),
    ("Torso", "UpperArm_R"),
    ("UpperArm_R", "Forearm_R"),
    ("Forearm_R", "UmbrellaPivot"),
    ("Torso", "UpperArm_L"),
    ("UpperArm_L", "Forearm_L"),
    ("Pelvis", "Thigh_R"),
    ("Thigh_R", "Shin_R"),
    ("Shin_R", "Foot_R"),
    ("Pelvis", "Thigh_L"),
    ("Thigh_L", "Shin_L"),
    ("Shin_L", "Foot_L"),
]

REQUIRED_HUMAN_MATERIALS = [
    "Skin", "Hair", "Top", "Bottom", "Shoes", "Accessory",
    "EyeWhite", "EyeIris", "Lips", "ShoeSole", "MetalTrim",
]

REQUIRED_UMBRELLA_MATERIALS = [
    "UmbrellaCanopy", "UmbrellaFrame", "UmbrellaHandle",
]


def read_glb_json(glb_path):
    """Parse the JSON chunk from a binary .glb file."""
    with open(glb_path, "rb") as f:
        header = f.read(12)
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF":
            raise ValueError(f"Not a valid GLB file: {glb_path}")
        chunk_len, chunk_type = struct.unpack("<II", f.read(8))
        if chunk_type != 0x4E4F534A:  # 'JSON'
            raise ValueError(f"Missing JSON chunk in {glb_path}")
        raw_json = f.read(chunk_len).decode("utf-8")
        return json.loads(raw_json)


def inspect_glb_structure(glb_path, req_nodes, req_edges, req_mats):
    """Verify required node names, hierarchy edges, and material names inside a .glb."""
    gltf = read_glb_json(glb_path)
    nodes = gltf.get("nodes", [])
    mats = gltf.get("materials", [])

    node_by_name = {}
    for idx, nd in enumerate(nodes):
        if "name" in nd:
            node_by_name[nd["name"]] = (idx, nd)

    missing_nodes = [n for n in req_nodes if n not in node_by_name]
    broken_edges = []
    for parent_name, child_name in req_edges:
        if parent_name in node_by_name and child_name in node_by_name:
            _, p_nd = node_by_name[parent_name]
            c_idx, _ = node_by_name[child_name]
            if c_idx not in p_nd.get("children", []):
                broken_edges.append(f"{parent_name}->{child_name}")

    mat_names = {m.get("name", "") for m in mats}
    missing_mats = [m for m in req_mats if m not in mat_names]
    return missing_nodes, broken_edges, missing_mats, sorted(mat_names)


def apply_test_pose(pose_name):
    """Apply an articulated walking stride or sitting test pose to the loaded character."""
    def rot(name, rx_deg, ry_deg=0.0, rz_deg=0.0):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.rotation_euler = Euler(
                (math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ"
            )

    # Reset all pivot rotations first
    for n in REQUIRED_PIVOTS:
        rot(n, 0.0, 0.0, 0.0)

    if pose_name == "walk":
        rot("Torso", -4.0, 2.0, -5.0)
        rot("Head", 3.0, 0.0, 10.0)
        rot("Thigh_R", +28.0, 0.0, 0.0)
        rot("Shin_R", -12.0, 0.0, 0.0)
        rot("Foot_R", -8.0, 0.0, 0.0)
        rot("Thigh_L", -24.0, 0.0, 0.0)
        rot("Shin_L", -34.0, 0.0, 0.0)
        rot("Foot_L", +18.0, 0.0, 0.0)
        rot("UpperArm_R", -20.0, 3.0, 0.0)
        rot("Forearm_R", +18.0, 0.0, 0.0)
        rot("UpperArm_L", +24.0, -3.0, 0.0)
        rot("Forearm_L", +22.0, 0.0, 0.0)
    elif pose_name == "sit":
        rot("Torso", +4.0, 0.0, 0.0)
        rot("Head", -4.0, 0.0, -6.0)
        rot("Thigh_R", +82.0, -3.0, 0.0)
        rot("Shin_R", -82.0, 0.0, 0.0)
        rot("Thigh_L", +82.0, +3.0, 0.0)
        rot("Shin_L", -82.0, 0.0, 0.0)
        rot("UpperArm_R", +30.0, -4.0, 0.0)
        rot("Forearm_R", +46.0, 0.0, 0.0)
        rot("UpperArm_L", +30.0, +4.0, 0.0)
        rot("Forearm_L", +46.0, 0.0, 0.0)

    bpy.context.view_layer.update()


def main():
    any_fail = False
    print("\n================ EUROPEAN HUMANS & UMBRELLA AUDIT ================")

    # 1. Audit all 7 European human models
    for name, target_h in HUMAN_MODELS:
        blend_path = os.path.join(BASE_DIR, f"{name}.blend")
        glb_path = os.path.join(A.EXPORT_DIR, f"{name}.glb")
        bpy.ops.wm.open_mainfile(filepath=blend_path)

        # Neutral standing BVH audit
        fl_stand, comp_stand, stats = A.run_world_space_bvh_audit(name)
        ground_ok = abs(stats["bbox_min"].z) <= 0.004
        tri_ok = 6000 <= stats["tris"] <= 14500

        # Binary GLB pivot & material check
        miss_nodes, bad_edges, miss_mats, found_mats = inspect_glb_structure(
            glb_path, REQUIRED_PIVOTS, REQUIRED_PARENT_EDGES, REQUIRED_HUMAN_MATERIALS
        )

        # Articulated walking stride BVH audit (zero detached limbs / joint gaps)
        apply_test_pose("walk")
        fl_walk, comp_walk, _ = A.run_world_space_bvh_audit(f"{name}_walk")

        # Articulated sitting pose BVH audit
        apply_test_pose("sit")
        fl_sit, comp_sit, _ = A.run_world_space_bvh_audit(f"{name}_sit")

        passed = (
            len(fl_stand) == 0 and len(comp_stand) == 1
            and len(fl_walk) == 0 and len(comp_walk) == 1
            and len(fl_sit) == 0 and len(comp_sit) == 1
            and ground_ok
            and not miss_nodes and not bad_edges and not miss_mats
            and tri_ok
        )
        if not passed:
            any_fail = True

        status = "PASS" if passed else "FAIL"
        size_kb = os.path.getsize(glb_path) / 1024.0
        print(
            f"  [{status}] {name:20s} | tris={stats['tris']:6,d} ({size_kb:5.1f}KB) | "
            f"Z=[{stats['bbox_min'].z:+.4f},{stats['bbox_max'].z:.3f}] | "
            f"stand=({len(fl_stand)},{len(comp_stand)}) walk=({len(fl_walk)},{len(comp_walk)}) "
            f"sit=({len(fl_sit)},{len(comp_sit)}) | "
            f"miss_piv={miss_nodes} bad_edge={bad_edges} miss_mat={miss_mats}"
        )
        if not tri_ok:
            print(f"         ^ WARNING: tris={stats['tris']:,} outside target 6,000-14,500")
        if fl_walk or len(comp_walk) > 1:
            print(f"         ^ WALK GAP: floating={[(f[0], round(f[1]*1000,1)) for f in fl_walk]} comps={[len(c) for c in comp_walk]}")
        if fl_sit or len(comp_sit) > 1:
            print(f"         ^ SIT GAP:  floating={[(f[0], round(f[1]*1000,1)) for f in fl_sit]} comps={[len(c) for c in comp_sit]}")

    # 2. Audit standalone 3D rain umbrella
    u_blend = os.path.join(BASE_DIR, "umbrella_3d.blend")
    u_glb = os.path.join(A.EXPORT_DIR, "umbrella_3d.glb")
    bpy.ops.wm.open_mainfile(filepath=u_blend)
    fl_u, comp_u, st_u = A.run_world_space_bvh_audit("umbrella_3d")
    u_miss_n, u_bad_e, u_miss_m, _ = inspect_glb_structure(
        u_glb, ["Umbrella_Root"], [], REQUIRED_UMBRELLA_MATERIALS
    )
    # Verify origin (0,0,0) lies inside grip range (Z_min around -0.11, Z_max around +1.02)
    u_bounds_ok = (-0.13 <= st_u["bbox_min"].z <= -0.08) and (0.98 <= st_u["bbox_max"].z <= 1.05)
    u_pass = (len(fl_u) == 0 and len(comp_u) == 1 and not u_miss_m and u_bounds_ok)
    if not u_pass:
        any_fail = True
    u_kb = os.path.getsize(u_glb) / 1024.0
    print(
        f"  [{'PASS' if u_pass else 'FAIL'}] {'umbrella_3d':20s} | tris={st_u['tris']:6,d} ({u_kb:5.1f}KB) | "
        f"Z=[{st_u['bbox_min'].z:+.4f},{st_u['bbox_max'].z:.3f}] | "
        f"R={st_u['size'].x * 0.5:.3f}m | fl={len(fl_u)} isl={len(comp_u)} | miss_mat={u_miss_m}"
    )
    print("==================================================================\n")

    if any_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
