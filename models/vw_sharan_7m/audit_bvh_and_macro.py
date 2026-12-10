# -*- coding: utf-8 -*-
"""
Жёсткий world-space BVH-аудит (поиск ЛЮБЫХ висящих в воздухе объектов)
+ 13 жёстких макро-камер визуальной инспекции модели VW Sharan I (7M, 1995–1999 Original Shape) (HEADLESS!).
"""

import os
import sys
import math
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
            ov = bvh_a.overlap(bvhs[nb])
            if ov:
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


def _prepare_clean_audit_studio():
    """Удаляет встроенную студию из .blend и строит контролируемую чистую студию для макро-кадров."""
    col_old = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if col_old:
        for o in list(col_old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(col_old)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.55

    col_st = bpy.data.collections.new("Audit_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, -0.002))
    fl = bpy.context.active_object
    fl.name = "Audit_Floor"
    for c in list(fl.users_collection):
        c.objects.unlink(fl)
    col_st.objects.link(fl)
    fm = bpy.data.materials.new("AuditFloor_Mat")
    fm.use_backface_culling = True
    bsdf = fm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    fl.data.materials.append(fm)

    def add_area(name, loc, tgt, energy, sx, sy, col_rgb=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = col_rgb
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    add_area("Aud_Top",    ( 0.0,  0.2, 5.4), (0.0,  0.0, 0.9), 240, 4.8, 6.0)
    add_area("Aud_FrontL", (-4.0,  3.8, 2.5), (0.0,  0.2, 0.8), 320, 3.4, 2.4)
    add_area("Aud_FrontR", ( 4.2,  3.2, 2.3), (0.0,  0.2, 0.8), 215, 3.2, 2.2)
    add_area("Aud_RearR",  ( 3.2, -4.6, 2.5), (0.0, -0.2, 0.9), 260, 3.8, 2.0)
    add_area("Aud_RearL",  (-3.6, -4.2, 2.2), (0.0, -0.2, 0.8), 195, 3.4, 2.0)
    ul1 = add_area("Aud_UnderF", (0.0,  1.4, -1.7), (0.0,  1.4, 0.3), 250, 2.8, 2.8)
    ul2 = add_area("Aud_UnderR", (0.0, -1.4, -1.7), (0.0, -1.4, 0.3), 250, 2.8, 2.8)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Audit_Cam")
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("Audit_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, rl=0, rr=0, hood=0, tail=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_tailgate"] = float(tail)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.AUDIT_DIR, exist_ok=True)
    root = bpy.data.objects["VW_Sharan_7M_Root"]

    # 1. World-space BVH-аудит (в закрытом состоянии)
    _set_pose(root)
    run_world_space_bvh_audit()

    # 2. 13 жёстких макро-камер для визуальной проверки Sharan I (7M)!
    cam, floor, under_lights = _prepare_clean_audit_studio()

    def snap(fname, loc, tgt, lens=50.0, ortho=False, ortho_scale=3.0):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = os.path.join(S.AUDIT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # Закрытый кузов: перед, зад (полная высота 1.76 м + короб Driving School!), фары, бленда, 9-спиц. колесо!
    _set_pose(root)
    snap("audit_01_front_ortho.png",          ( 0.0,  6.0, 1.04), ( 0.0,  2.1, 1.04), ortho=True, ortho_scale=3.15)
    snap("audit_02_rear_ortho.png",           ( 0.0, -6.0, 1.04), ( 0.0, -2.1, 1.04), ortho=True, ortho_scale=3.15)
    snap("audit_03_headlight_grille.png",     (-0.82, 3.25, 0.82), (-0.28, 2.14, 0.66), lens=54.0)
    snap("audit_04_taillight_blende_plate.png",( 0.68,-3.35, 0.96), ( 0.18,-2.22, 0.88), lens=48.0)
    snap("audit_05_wheel_9spoke_brake.png",   (-2.08, 1.405, 0.36), (-0.76, 1.405, 0.32), lens=56.0)
    snap("audit_06_right_side_branding.png",  ( 4.65, 0.25, 1.35), ( 0.00, 0.00, 0.96), lens=40.0)

    # Открытые двери: зелёный кокпит Sharan 1997, дверная карта, 3 ряда 7-местного салона!
    _set_pose(root, fl=0.95, fr=0.95, rl=0.95, rr=0.95)
    snap("audit_07_cockpit_green_cluster.png",(-0.10, -0.14, 1.24), (-0.18, 0.78, 0.88), lens=25.0)
    snap("audit_08_door_jamb_card_fl.png",    (-2.35, -0.45, 1.00), (-0.80, 0.45, 0.70), lens=35.0)
    snap("audit_09_7seats_3rows_headrests.png",(-2.45, -0.65, 1.42), ( 0.00,-0.55, 0.88), lens=32.0)

    # Открытая высокая 5-я дверь (вид на 3-й ряд и багажник!) и открытый короткий капот 1.9 TDI (AFN)!
    _set_pose(root, hood=1.0, tail=1.0)
    snap("audit_10_tailgate_row3_trunk.png",  ( 0.55, -3.95, 1.40), ( 0.00, -1.65, 0.88), lens=32.0)
    snap("audit_11_engine_bay_19tdi_afn.png", (-0.56,  2.88, 1.56), ( 0.02,  1.66, 0.62), lens=34.0)

    # Днище 7M (передний McPherson/поперечный 1.9 TDI и задние независимые косые рычаги + запаска!)
    _set_pose(root)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("audit_12_underbody_front_7m.png",   ( 0.0,  1.38, -2.10), ( 0.0,  1.42, 0.34), lens=36.0)
    snap("audit_13_underbody_rear_7m.png",    ( 0.0, -1.45, -2.15), ( 0.0, -1.45, 0.34), lens=36.0)
    print(f"[AUDIT] Rendered 13 macro inspection views to {S.AUDIT_DIR}")


if __name__ == "__main__":
    main()
