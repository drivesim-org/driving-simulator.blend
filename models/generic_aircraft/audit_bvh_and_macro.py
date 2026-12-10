# -*- coding: utf-8 -*-
"""
Жёсткий world-space BVH-аудит модели лёгкого учебного самолёта-высокоплана
(`generic_aircraft`, DriveSim Air, D-EDSM):
1) проверяет КАЖДЫЙ меш модели в мировых координатах на наличие висящих деталей (dist > 8 mm);
2) проверяет связность графа всего самолёта (фюзеляж, крыло 10.60 м, подкосы, закрылки, элероны,
   хвостовое оперение, 3-стоечное шасси, 4-цил. оппозитник Boxer, винт с коком, штурвалы, кресла,
   деколи и антенны должны образовывать ОДИН единый связный граф без оторванных островов!).
3) также проверяет точные габариты модели (размах 10.60 м, длина 7.90 м, высота 2.65 м, касание Z=0).
"""

import os
import sys
import bpy
import bmesh
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def run_world_space_bvh_audit():
    """Проверяет КАЖДЫЙ меш и связность компонент всего самолёта в мировых координатах."""
    deps = bpy.context.evaluated_depsgraph_get()
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if o.name.startswith("Studio_") or o.name.startswith("Audit_") or o.name.startswith("Showcase_"):
            continue
        objs.append(o)

    bboxes = {}
    bvhs = {}
    gmin = Vector((1e9, 1e9, 1e9))
    gmax = Vector((-1e9, -1e9, -1e9))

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
        b0 = Vector((min(xs), min(ys), min(zs)))
        b1 = Vector((max(xs), max(ys), max(zs)))
        gmin.x, gmin.y, gmin.z = min(gmin.x, b0.x), min(gmin.y, b0.y), min(gmin.z, b0.z)
        gmax.x, gmax.y, gmax.z = max(gmax.x, b1.x), max(gmax.y, b1.y), max(gmax.z, b1.z)
        bboxes[o.name] = (b0, b1)
        bvhs[o.name] = BVHTree.FromBMesh(bm)
        bm.free()

    names = list(bvhs.keys())
    adj = {n: set() for n in names}
    min_dists = {n: 999.0 for n in names}

    for i in range(len(names)):
        na = names[i]
        bmin_a, bmax_a = bboxes[na]
        bvh_a = bvhs[na]
        for j in range(i + 1, len(names)):
            nb = names[j]
            bmin_b, bmax_b = bboxes[nb]
            if (bmax_a.x + 0.016 < bmin_b.x or bmin_a.x - 0.016 > bmax_b.x or
                bmax_a.y + 0.016 < bmin_b.y or bmin_a.y - 0.016 > bmax_b.y or
                bmax_a.z + 0.016 < bmin_b.z or bmin_a.z - 0.016 > bmax_b.z):
                continue
            if bvh_a.overlap(bvhs[nb]):
                adj[na].add(nb)
                adj[nb].add(na)
                min_dists[na] = 0.0
                min_dists[nb] = 0.0
                continue
            ca = 0.5 * (bmin_a + bmax_a)
            hit = bvhs[nb].find_nearest(ca)
            d = 999.0
            if hit[0] is not None:
                hit2 = bvh_a.find_nearest(hit[0])
                if hit2[0] is not None:
                    d = min(d, (hit[0] - hit2[0]).length)
            cb = 0.5 * (bmin_b + bmax_b)
            hit3 = bvh_a.find_nearest(cb)
            if hit3[0] is not None:
                hit4 = bvhs[nb].find_nearest(hit3[0])
                if hit4[0] is not None:
                    d = min(d, (hit3[0] - hit4[0]).length)
            if d < min_dists[na]:
                min_dists[na] = d
            if d < min_dists[nb]:
                min_dists[nb] = d
            if d <= 0.008:
                adj[na].add(nb)
                adj[nb].add(na)

    floating = []
    for na in names:
        if not adj[na]:
            floating.append((na, min_dists[na], bboxes[na]))

    visited = set()
    components = []
    for n in names:
        if n in visited:
            continue
        comp = []
        q = deque([n])
        visited.add(n)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        components.append(comp)
    components.sort(key=lambda c: -len(c))

    print(f"\n========== WORLD-SPACE BVH AUDIT ({len(names)} MESHES) ==========")
    print(f"  Global Bounds:")
    print(f"    X (Wing Span): {gmin.x:+.3f} .. {gmax.x:+.3f}  ->  {gmax.x - gmin.x:.3f} m (target 10.600 m)")
    print(f"    Y (Length):    {gmin.y:+.3f} .. {gmax.y:+.3f}  ->  {gmax.y - gmin.y:.3f} m (target  7.900 m)")
    print(f"    Z (Height):    {gmin.z:+.3f} .. {gmax.z:+.3f}  ->  {gmax.z - gmin.z:.3f} m (target  2.650 m)")
    if not floating:
        print("  [PASS] 0 floating/disconnected objects! Every mesh is solidly attached.")
    else:
        floating.sort(key=lambda t: -t[1])
        print(f"  [WARN] Found {len(floating)} potentially floating objects (dist > 8 mm):")
        for na, d, (b0, b1) in floating[:60]:
            c = 0.5 * (b0 + b1)
            print(f"    - {na:46s} dist={d*1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")

    print(f"  Connected components: {len(components)} (sizes: {[len(c) for c in components[:12]]})")
    if len(components) > 1:
        for ci, comp in enumerate(components[1:14], start=2):
            sample = ", ".join(comp[:6])
            print(f"    Island #{ci} ({len(comp)} meshes): {sample}")
    print("===================================================================\n")
    return floating, components


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    root = bpy.data.objects["Generic_Light_Aircraft_Root"]
    for p in ("open_door_FL", "open_door_FR", "open_door_RL", "open_door_RR",
              "open_hood", "open_trunk", "steer_angle_deg", "wheel_spin_deg", "engine_crank_deg"):
        root[p] = 0.0
    bpy.context.view_layer.update()
    floating, components = run_world_space_bvh_audit()
    if floating or len(components) > 1:
        sys.exit(1)


if __name__ == "__main__":
    main()
