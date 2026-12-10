# SPDX-License-Identifier: AGPL-3.0-only
"""
Comprehensive automated audit for all 3 German rigid box trucks
(box_truck_7t5, box_truck_12t, box_truck_26t):

  1. World-space BVH floating-part audit (threshold 8 mm -> MUST be 0 floating parts)
  2. Exact game physics dimensions check (body Y_min/Y_max, length, body width, roof Z, Z_min ~= 0)
  3. Exact wheel axle positions, track, wheel radius & ground contact per axle
  4. Required pivot presence, unit scale check, and exported GLB node/material verification
  5. Live 266-degree rear door open swing clearance check (0 box wall clipping)
  6. Mesh/triangle counts & GLB file size report

Usage:
  blender --background --python audit_all.py
"""

import json
import os
import struct
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "export")


AUDIT_SPECS = [
    {
        "id": "box_truck_7t5",
        "root": "BoxTruck_7t5_Root",
        "y_rear": -4.05,
        "y_front": 3.35,
        "half_w": 1.20,
        "roof_z": 3.35,
        "y_front_axle": 1.95,
        "rear_axles": [(-1.95, "Wheel_RL_Spin", "Wheel_RR_Spin")],
        "track": 1.90,
        "wheel_r": 0.42,
        "rear_hinge_x": 1.19,
        "rear_hinge_y": -4.05,
        "has_hitch": False,
        "pivots": [
            "Door_FL", "Door_FR", "SteeringWheel", "RearDoor_L", "RearDoor_R",
            "Wheel_FL_Steer", "Wheel_FR_Steer", "Wheel_FL_Spin", "Wheel_FR_Spin",
            "Wheel_RL_Spin", "Wheel_RR_Spin",
        ],
    },
    {
        "id": "box_truck_12t",
        "root": "BoxTruck_12t_Root",
        "y_rear": -4.45,
        "y_front": 3.75,
        "half_w": 1.25,
        "roof_z": 3.65,
        "y_front_axle": 2.35,
        "rear_axles": [(-2.35, "Wheel_RL_Spin", "Wheel_RR_Spin")],
        "track": 2.20,
        "wheel_r": 0.48,
        "rear_hinge_x": 1.24,
        "rear_hinge_y": -4.45,
        "has_hitch": True,
        "pivots": [
            "Door_FL", "Door_FR", "SteeringWheel", "RearDoor_L", "RearDoor_R",
            "Wheel_FL_Steer", "Wheel_FR_Steer", "Wheel_FL_Spin", "Wheel_FR_Spin",
            "Wheel_RL_Spin", "Wheel_RR_Spin",
        ],
    },
    {
        "id": "box_truck_26t",
        "root": "BoxTruck_26t_Root",
        "y_rear": -4.70,
        "y_front": 4.00,
        "half_w": 1.25,
        "roof_z": 3.85,
        "y_front_axle": 2.60,
        "rear_axles": [
            (-1.92, "Wheel_RL1_Spin", "Wheel_RR1_Spin"),
            (-3.28, "Wheel_RL2_Spin", "Wheel_RR2_Spin"),
        ],
        "track": 2.20,
        "wheel_r": 0.48,
        "rear_hinge_x": 1.24,
        "rear_hinge_y": -4.70,
        "has_hitch": False,
        "pivots": [
            "Door_FL", "Door_FR", "SteeringWheel", "RearDoor_L", "RearDoor_R",
            "Wheel_FL_Steer", "Wheel_FR_Steer", "Wheel_FL_Spin", "Wheel_FR_Spin",
            "Wheel_RL1_Spin", "Wheel_RR1_Spin", "Wheel_RL2_Spin", "Wheel_RR2_Spin",
        ],
    },
]

REQUIRED_MATERIALS = ["Paint", "TailLight", "BrakeLight", "Blinker_L", "Blinker_R", "ReverseLight"]


def _inspect_glb_json(glb_path):
    """Read node names and material names directly from a binary .glb file's JSON chunk."""
    with open(glb_path, "rb") as fh:
        magic, version, total_len = struct.unpack("<4sII", fh.read(12))
        if magic != b"glTF":
            raise ValueError(f"Not a valid GLB file: {glb_path}")
        chunk_len, chunk_type = struct.unpack("<I4s", fh.read(8))
        if chunk_type != b"JSON":
            raise ValueError(f"Missing JSON chunk in GLB: {glb_path}")
        gltf = json.loads(fh.read(chunk_len).decode("utf-8"))
    nodes = {n.get("name", "") for n in gltf.get("nodes", [])}
    mats = {m.get("name", "") for m in gltf.get("materials", [])}
    return nodes, mats


def _run_bvh_audit(label):
    """Check every vehicle mesh in world space for floating parts (dist > 8 mm)."""
    deps = bpy.context.evaluated_depsgraph_get()
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if o.name.startswith("Studio_") or o.name.startswith("Audit_"):
            continue
        objs.append(o)

    bboxes = {}
    bvhs = {}
    total_tris = 0
    for o in objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
        total_tris += sum(len(p.vertices) - 2 for p in me.polygons)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(eo.matrix_world)
        eo.to_mesh_clear()
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        bboxes[o.name] = (Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs))))
        bvhs[o.name] = BVHTree.FromBMesh(bm)
        bm.free()

    floating = []
    names = list(bvhs.keys())
    for i, na in enumerate(names):
        bmin_a, bmax_a = bboxes[na]
        bvh_a = bvhs[na]
        connected = False
        min_dist = 999.0
        for j, nb in enumerate(names):
            if i == j:
                continue
            bmin_b, bmax_b = bboxes[nb]
            if (bmax_a.x + 0.016 < bmin_b.x or bmin_a.x - 0.016 > bmax_b.x or
                bmax_a.y + 0.016 < bmin_b.y or bmin_a.y - 0.016 > bmax_b.y or
                bmax_a.z + 0.016 < bmin_b.z or bmin_a.z - 0.016 > bmax_b.z):
                continue
            if bvh_a.overlap(bvhs[nb]):
                connected = True
                min_dist = 0.0
                break
            ca = 0.5 * (bmin_a + bmax_a)
            hit = bvhs[nb].find_nearest(ca)
            if hit[0] is not None:
                hit2 = bvh_a.find_nearest(hit[0])
                if hit2[0] is not None:
                    d = (hit[0] - hit2[0]).length
                    if d < min_dist:
                        min_dist = d
                    if d < 0.008:
                        connected = True
                        break
        if not connected and min_dist > 0.008:
            floating.append((na, min_dist, bboxes[na]))

    return len(names), total_tris, bboxes, floating


def audit_one(spec):
    sid = spec["id"]
    blend_path = os.path.join(BASE_DIR, f"{sid}.blend")
    glb_path = os.path.join(EXPORT_DIR, f"{sid}.glb")
    issues = []

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    root = bpy.data.objects.get(spec["root"])
    if root is None:
        return False, [f"Missing root object {spec['root']}"], {}

    for p in ("open_door_FL", "open_door_FR", "open_rear_doors", "steer_angle_deg", "wheel_spin_deg"):
        if p in root:
            root[p] = 0.0
    bpy.context.view_layer.update()

    # 1. BVH floating-part audit
    n_meshes, total_tris, bboxes, floating = _run_bvh_audit(sid)
    if floating:
        floating.sort(key=lambda t: -t[1])
        issues.append(f"BVH: {len(floating)} floating mesh(es) > 8 mm")
        for na, d, (b0, b1) in floating[:25]:
            c = 0.5 * (b0 + b1)
            print(f"    [FLOAT] {sid}: {na:42s} dist={d * 1000:6.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")

    # 2. Compute body envelope (excluding mirrors, side markers, hitch, and front ramp mirror)
    all_z_min = min(b0.z for b0, _ in bboxes.values())
    all_z_max = max(b1.z for _, b1 in bboxes.values())
    body_xs, body_ys = [], []
    for name, (b0, b1) in bboxes.items():
        if any(k in name for k in ("Mirror", "SideMarker", "DoorStopBuffer", "RearOutlineLamp", "FrontOutlineLamp", "Hitch_", "LicensePlate_Front", "PlateHolderStrip_Front")):
            continue
        body_xs.extend([b0.x, b1.x])
        body_ys.extend([b0.y, b1.y])
    by_min, by_max = min(body_ys), max(body_ys)
    bx_min, bx_max = min(body_xs), max(body_xs)

    if abs(all_z_min) > 0.005:
        issues.append(f"Ground Z_min={all_z_min:+.4f}m (expected 0.000 ±0.005m)")
    if abs(all_z_max - spec["roof_z"]) > 0.025:
        issues.append(f"Roof Z_max={all_z_max:.3f}m (expected {spec['roof_z']:.3f} ±0.025m)")
    if abs(by_min - spec["y_rear"]) > 0.025:
        issues.append(f"Body Y_min={by_min:+.3f}m (expected {spec['y_rear']:+.3f} ±0.025m)")
    if abs(by_max - spec["y_front"]) > 0.025:
        issues.append(f"Body Y_max={by_max:+.3f}m (expected {spec['y_front']:+.3f} ±0.025m)")
    if abs((bx_max - bx_min) - 2.0 * spec["half_w"]) > 0.030:
        issues.append(f"Body width={bx_max - bx_min:.3f}m (expected {2.0 * spec['half_w']:.3f} ±0.030m)")

    # 3. Pivot presence, positions, wheel radii & unit scale check
    missing_blend_pivots = []
    for pname in spec["pivots"]:
        po = bpy.data.objects.get(pname)
        if po is None:
            missing_blend_pivots.append(pname)
        else:
            sc = po.matrix_world.to_scale()
            if max(abs(sc.x - 1.0), abs(sc.y - 1.0), abs(sc.z - 1.0)) > 0.005:
                issues.append(f"Non-unit scale on pivot {pname}: {tuple(round(v, 3) for v in sc)}")
    if missing_blend_pivots:
        issues.append(f"Missing blend pivots: {missing_blend_pivots}")

    # Verify front & rear axle positions + tire Z_min and radius
    for ax_lbl, y_exp, pl_name, pr_name in (
        [("Front", spec["y_front_axle"], "Wheel_FL_Spin", "Wheel_FR_Spin")]
        + [(f"Rear{i + 1}", y_r, pl, pr) for i, (y_r, pl, pr) in enumerate(spec["rear_axles"])]
    ):
        pl = bpy.data.objects.get(pl_name)
        pr = bpy.data.objects.get(pr_name)
        if pl and pr:
            wl = pl.matrix_world.translation
            wr = pr.matrix_world.translation
            if abs(wl.y - y_exp) > 0.015 or abs(wr.y - y_exp) > 0.015:
                issues.append(f"{ax_lbl} axle Y=({wl.y:+.3f},{wr.y:+.3f}) != {y_exp:+.3f}")
            trk = wr.x - wl.x
            if abs(trk - spec["track"]) > 0.02:
                issues.append(f"{ax_lbl} track={trk:.3f}m != {spec['track']:.3f}m")
            # Check actual tire radius & ground contact
            for wp in (pl, pr):
                t_zs = []
                for ch in wp.children:
                    if ch.type == "MESH" and "Tire_" in ch.name:
                        for v in ch.data.vertices:
                            t_zs.append((ch.matrix_world @ v.co).z)
                if t_zs:
                    tz0, tz1 = min(t_zs), max(t_zs)
                    rad = 0.5 * (tz1 - tz0)
                    if abs(tz0) > 0.005:
                        issues.append(f"{wp.name} tire Z_min={tz0:+.4f}m != 0")
                    if abs(rad - spec["wheel_r"]) > 0.012:
                        issues.append(f"{wp.name} tire R={rad:.3f}m != {spec['wheel_r']:.3f}m")

    # Verify RearDoor_L / RearDoor_R hinge positions
    for side, sign in (("L", -1), ("R", +1)):
        rd = bpy.data.objects.get(f"RearDoor_{side}")
        if rd:
            pos = rd.matrix_world.translation
            if abs(pos.x - sign * spec["rear_hinge_x"]) > 0.005 or abs(pos.y - spec["rear_hinge_y"]) > 0.005:
                issues.append(
                    f"RearDoor_{side} hinge=({pos.x:+.3f},{pos.y:+.3f}) != ({sign * spec['rear_hinge_x']:+.3f},{spec['rear_hinge_y']:+.3f})"
                )

    # 4. Live 266-degree Rear Door Open Swing Clearance Check!
    root["open_rear_doors"] = 1.0
    root.update_tag()
    bpy.context.view_layer.update()
    rd_l = bpy.data.objects.get("RearDoor_L")
    rd_r = bpy.data.objects.get("RearDoor_R")
    if rd_l and abs(rd_l.rotation_euler.z + 4.6426) > 0.05:
        issues.append(f"RearDoor_L driver did not open to -4.6426 rad (got {rd_l.rotation_euler.z:.3f})")
    if rd_r and abs(rd_r.rotation_euler.z - 4.6426) > 0.05:
        issues.append(f"RearDoor_R driver did not open to +4.6426 rad (got {rd_r.rotation_euler.z:.3f})")
    hw = spec["half_w"]
    for side, sign, rd in (("L", -1, rd_l), ("R", +1, rd_r)):
        if rd:
            # Check panel & lock-bar vertices do not clip inside box side wall ±hw
            # Exclude hinge pins/straps which wrap onto the corner post at Y ~ y_rear
            min_clearance = 999.0
            for ch in rd.children_recursive:
                if ch.type != "MESH" or "Hinge" in ch.name:
                    continue
                for v in ch.data.vertices:
                    w = ch.matrix_world @ v.co
                    clearance = (-w.x - hw) if sign < 0 else (w.x - hw)
                    if clearance < min_clearance:
                        min_clearance = clearance
            if min_clearance < -0.004:
                issues.append(f"RearDoor_{side} clips box side wall when open 266 deg (clearance={min_clearance * 1000:+.1f} mm)")
    root["open_rear_doors"] = 0.0
    root.update_tag()
    bpy.context.view_layer.update()

    # 5. Exported GLB check (pivots, materials, file exists & non-empty, no studio leaks)
    if not os.path.isfile(glb_path):
        issues.append(f"Missing GLB export: {glb_path}")
        glb_mb = 0.0
    else:
        glb_mb = os.path.getsize(glb_path) / (1024 * 1024)
        glb_nodes, glb_mats = _inspect_glb_json(glb_path)
        miss_glb_piv = [p for p in spec["pivots"] if p not in glb_nodes]
        if miss_glb_piv:
            issues.append(f"Missing GLB pivots: {miss_glb_piv}")
        miss_glb_mat = [m for m in REQUIRED_MATERIALS if m not in glb_mats]
        if miss_glb_mat:
            issues.append(f"Missing GLB materials: {miss_glb_mat}")
        studio_leaks = [n for n in glb_nodes if n.startswith("Studio_") or n.startswith("Cam_")]
        if studio_leaks:
            issues.append(f"Studio objects leaked into GLB: {studio_leaks}")

    stats = {
        "meshes": n_meshes,
        "tris": total_tris,
        "floating": len(floating),
        "y_min": by_min,
        "y_max": by_max,
        "width": bx_max - bx_min,
        "z_min": all_z_min,
        "z_max": all_z_max,
        "glb_mb": glb_mb,
    }
    return len(issues) == 0, issues, stats


def main():
    all_ok = True
    print("\n================ MB ACTROS BOX TRUCKS FULL AUDIT ================")
    for spec in AUDIT_SPECS:
        ok, issues, st = audit_one(spec)
        tag = "PASS" if ok else "FAIL"
        print(
            f"  [{tag}] {spec['id']:14s} | meshes={st.get('meshes', 0):3d} | tris={st.get('tris', 0):7,d} | "
            f"float={st.get('floating', -1)} | Y[{st.get('y_min', 0):+.3f}..{st.get('y_max', 0):+.3f}] "
            f"(L={st.get('y_max', 0) - st.get('y_min', 0):.3f}m) | W={st.get('width', 0):.3f}m | "
            f"Z[{st.get('z_min', 0):+.4f}..{st.get('z_max', 0):.3f}] | GLB={st.get('glb_mb', 0):.2f}MB"
        )
        for iss in issues:
            print(f"         -> ISSUE: {iss}")
        if not ok:
            all_ok = False
    print("=================================================================\n")
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
