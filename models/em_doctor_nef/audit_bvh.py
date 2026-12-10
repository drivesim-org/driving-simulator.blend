# -*- coding: utf-8 -*-
"""
Standalone automated world-space BVH floating-part audit for `em_doctor_nef`.

Checks every vehicle mesh in EM_Doctor_NEF.blend (excluding studio floor/lights)
and verifies:
1. Overall floating-part count == 0 (max nearest-neighbor gap <= 8 mm).
2. Explicit contact breakdown for critical NEF sub-assemblies:
   - Roof lightbar mounting feet & roof rail clamps
   - Rear roof corner blue beacons
   - Twin front kidney-grille blue flashers
   - Conformal NEF livery decals & stripes
   - Trunk medical emergency gear on the cargo load floor
"""

import os
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(PROJECT_DIR, "EM_Doctor_NEF.blend")


def run_bvh_audit(max_gap_m=0.008):
    """Run exhaustive world-space BVH connectivity check on all vehicle meshes."""
    deps = bpy.context.evaluated_depsgraph_get()
    objs = [
        o for o in bpy.data.objects
        if o.type == "MESH"
        and not o.hide_render
        and not o.name.startswith("Studio_")
        and not o.name.startswith("Audit_")
    ]

    bboxes = {}
    bvhs = {}
    for o in objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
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

    names = list(bvhs.keys())
    pad = max_gap_m * 2.0
    floating = []
    nef_report = []

    nef_prefixes = (
        "NEF_", "Lightbar_", "BlueBeacon_", "RearBeacon_", "GrilleFlash_",
        "Notfallkoffer", "Defibrillator", "Oxygen_", "FirstAid_",
    )

    for i, na in enumerate(names):
        bmin_a, bmax_a = bboxes[na]
        bvh_a = bvhs[na]
        connected = False
        min_dist = 999.0
        nearest_neighbor = None

        for j, nb in enumerate(names):
            if i == j:
                continue
            bmin_b, bmax_b = bboxes[nb]
            if (
                bmax_a.x + pad < bmin_b.x or bmin_a.x - pad > bmax_b.x
                or bmax_a.y + pad < bmin_b.y or bmin_a.y - pad > bmax_b.y
                or bmax_a.z + pad < bmin_b.z or bmin_a.z - pad > bmax_b.z
            ):
                continue
            if bvh_a.overlap(bvhs[nb]):
                connected = True
                min_dist = 0.0
                nearest_neighbor = nb
                break
            ca = 0.5 * (bmin_a + bmax_a)
            hit = bvhs[nb].find_nearest(ca)
            if hit[0] is not None:
                hit2 = bvh_a.find_nearest(hit[0])
                if hit2[0] is not None:
                    d = (hit[0] - hit2[0]).length
                    if d < min_dist:
                        min_dist = d
                        nearest_neighbor = nb
                    if d <= max_gap_m:
                        connected = True
                        break

        if na.startswith(nef_prefixes):
            nef_report.append((na, min_dist, nearest_neighbor))
        if not connected and min_dist > max_gap_m:
            floating.append((na, min_dist, bboxes[na]))

    print(f"\n========== STANDALONE BVH AUDIT ({len(names)} MESHES) ==========")
    print(f"  NEF-specific added meshes audited: {len(nef_report)}")
    max_nef_dist = max((d for _, d, _ in nef_report), default=0.0)
    print(f"  Worst NEF mesh nearest-contact gap: {max_nef_dist * 1000.0:.2f} mm")
    for na, d, nb in sorted(nef_report, key=lambda t: -t[1])[:12]:
        print(f"    {na:40s} -> {str(nb):34s} gap={d*1000:4.2f} mm")
    if not floating:
        print("  [PASS] 0 floating parts across the entire EM_Doctor_NEF model!")
    else:
        floating.sort(key=lambda t: -t[1])
        print(f"  [FAIL] {len(floating)} floating parts detected (gap > {max_gap_m*1000:.1f} mm):")
        for na, d, (b0, b1) in floating[:40]:
            c = 0.5 * (b0 + b1)
            print(f"    - {na:40s} dist={d*1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")
    print("================================================================\n")
    return floating


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    root = bpy.data.objects["BMW_E39_Touring_Root"]
    for k in ("open_door_FL", "open_door_FR", "open_door_RL", "open_door_RR", "open_hood", "open_trunk", "steer_angle_deg"):
        if k in root.keys():
            root[k] = 0.0
    bpy.context.view_layer.update()
    floating = run_bvh_audit(max_gap_m=0.008)
    if floating:
        sys.exit(2)


if __name__ == "__main__":
    main()
