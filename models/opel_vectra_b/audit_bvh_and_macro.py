# -*- coding: utf-8 -*-
"""
Жёсткий world-space BVH-аудит (0 висящих деталей!) + проверка габаритов, ниши запаски и выхлопа
модели Opel Vectra B (1999 Facelift) Caravan · 2.0 DTI 16V (X20DTH, GM2900).
"""

import os
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def run_world_space_bvh_audit():
    """Проверяет КАЖДЫЙ меш модели в мировых координатах на наличие висящих (изолированных) деталей."""
    deps = bpy.context.evaluated_depsgraph_get()
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if o.name.startswith("Studio_"):
            continue
        objs.append(o)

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

    # Проверка габаритов и заднего свеса (ниша запаски и глушитель строго внутри заднего бампера!)
    all_min_y = min(b[0].y for b in bboxes.values())
    all_max_y = max(b[1].y for b in bboxes.values())
    all_min_x = min(b[0].x for b in bboxes.values())
    all_max_x = max(b[1].x for b in bboxes.values())
    print(f"[BOUNDS] Length Y: {all_min_y:+.3f} .. {all_max_y:+.3f} ({all_max_y - all_min_y:.3f} m)")
    print(f"[BOUNDS] Width  X (incl. mirrors): {all_min_x:+.3f} .. {all_max_x:+.3f} ({all_max_x - all_min_x:.3f} m)")
    for check_nm in ("Underbody_SpareWheel_Well", "Exhaust_RearMuffler", "Exhaust_Tailpipe_VectraDTI", "Roof_Rail_Bar_L", "Roof_Main_Panel"):
        if check_nm in bboxes:
            b0, b1 = bboxes[check_nm]
            print(f"  [CHECK] {check_nm:30s} Y=[{b0.y:+.3f}..{b1.y:+.3f}] Z=[{b0.z:+.3f}..{b1.z:+.3f}]")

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

    print(f"\n========== WORLD-SPACE BVH AUDIT ({len(names)} MESHES) ==========")
    if not floating:
        print("  [PASS] 0 floating/disconnected objects! Every mesh is solidly attached.")
    else:
        floating.sort(key=lambda t: -t[1])
        print(f"  [WARN] Found {len(floating)} potentially floating objects (dist > 8 mm):")
        for na, d, (b0, b1) in floating[:40]:
            c = 0.5 * (b0 + b1)
            print(f"    - {na:40s} dist={d*1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")
    print("===================================================================\n")
    return floating


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    root = bpy.data.objects["Opel_Vectra_B_Root"]
    for prop in ("open_door_FL", "open_door_FR", "open_door_RL", "open_door_RR", "open_hood", "open_trunk", "steer_angle_deg"):
        root[prop] = 0.0
    bpy.context.view_layer.update()
    run_world_space_bvh_audit()


if __name__ == "__main__":
    main()
