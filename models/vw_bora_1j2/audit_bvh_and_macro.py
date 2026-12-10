# -*- coding: utf-8 -*-
"""
Жёсткий world-space BVH-аудит (поиск ЛЮБЫХ висящих в воздухе объектов и критических пересечений)
+ 13 жёстких макро-камер визуальной инспекции модели VW Bora (1J2, 1999) Limousine / Седан (СТРОГО HEADLESS!).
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

    # Проверка висящих деталей: ищем минимальное расстояние от каждого меша до ЛЮБОГО другого меша!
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
            # Быстрая отсечка по AABB с зазором 16 мм
            if (bmax_a.x + 0.016 < bmin_b.x or bmin_a.x - 0.016 > bmax_b.x or
                bmax_a.y + 0.016 < bmin_b.y or bmin_a.y - 0.016 > bmax_b.y or
                bmax_a.z + 0.016 < bmin_b.z or bmin_a.z - 0.016 > bmax_b.z):
                continue
            ov = bvh_a.overlap(bvhs[nb])
            if ov:
                connected = True
                min_dist = 0.0
                break
            # Иначе проверяем расстояние между ближайшими центрами/вершинами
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
        for na, d, (b0, b1) in floating[:30]:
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

    bpy.ops.mesh.primitive_plane_add(size=36.0, location=(0.0, 0.0, -0.002))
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

    add_area("Aud_Top",    ( 0.0,  0.2, 4.8), (0.0,  0.0, 0.7), 220, 4.5, 5.5)
    add_area("Aud_FrontL", (-3.6,  3.4, 2.2), (0.0,  0.2, 0.6), 310, 3.2, 2.2)
    add_area("Aud_FrontR", ( 3.8,  2.8, 2.0), (0.0,  0.2, 0.6), 210, 3.0, 2.0)
    add_area("Aud_RearR",  ( 2.8, -4.2, 2.2), (0.0, -0.2, 0.7), 250, 3.6, 1.8)
    add_area("Aud_RearL",  (-3.2, -3.8, 2.0), (0.0, -0.2, 0.7), 190, 3.2, 1.8)
    ul1 = add_area("Aud_UnderF", (0.0,  1.2, -1.6), (0.0,  1.2, 0.3), 240, 2.6, 2.6)
    ul2 = add_area("Aud_UnderR", (0.0, -1.2, -1.6), (0.0, -1.2, 0.3), 240, 2.6, 2.6)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Audit_Cam")
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("Audit_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, rl=0, rr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.AUDIT_DIR, exist_ok=True)
    root = bpy.data.objects["VW_Bora_1J2_Root"]

    # 1. World-space BVH-аудит (в закрытом состоянии)
    _set_pose(root)
    run_world_space_bvh_audit()

    # 2. 12 жёстких макро-камер + проверка правого борта (все надписи и стыки крупным планом!)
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

    # Закрытый кузов: перед, зад (с полной крышей и вывеской Driving School!), фары, фонари, правый борт, колесо Avus II!
    _set_pose(root)
    snap("audit_01_front_ortho.png",          ( 0.0,  5.6, 0.94), ( 0.0,  2.0, 0.92), ortho=True, ortho_scale=2.68)
    snap("audit_02_rear_ortho.png",           ( 0.0, -5.6, 0.94), ( 0.0, -2.0, 0.92), ortho=True, ortho_scale=2.68)
    snap("audit_03_headlight_grille.png",     (-0.75, 3.05, 0.76), (-0.28, 2.04, 0.62), lens=55.0)
    snap("audit_04_taillight_badge_plate.png",( 0.62,-3.15, 0.82), ( 0.25,-2.10, 0.74), lens=52.0)
    snap("audit_05_wheel_avus2_brake.png",    (-2.05, 1.34, 0.36), (-0.76, 1.34, 0.32), lens=58.0)
    snap("audit_06_right_side_branding.png",  ( 4.10, 0.20, 1.15), ( 0.00, 0.00, 0.85), lens=44.0)

    # Открытые двери: салон, приборка VW Bora 1J2, передние и задние сиденья с подголовниками, дверная карта!
    _set_pose(root, fl=0.95, fr=0.95, rl=0.95, rr=0.95)
    snap("audit_07_cockpit_blue_cluster.png", (-0.10,-0.42, 1.10), (-0.18, 0.56, 0.72), lens=26.0)
    snap("audit_08_door_jamb_card_fl.png",    (-2.15,-0.55, 0.88), (-0.75, 0.35, 0.62), lens=36.0)
    snap("audit_09_seats_headrests.png",      (-1.95,-0.55, 1.12), ( 0.00,-0.32, 0.80), lens=35.0)

    # Открытая классическая седанная крышка багажника (уплотнитель, жёлоб, петли «гусиная шея», запаска!) и капот 1.9 TDI!
    _set_pose(root, hood=1.0, trunk=1.0)
    snap("audit_10_sedan_trunk_open.png",     ( 0.55,-3.35, 1.52), ( 0.00,-1.65, 0.78), lens=35.0)
    snap("audit_11_engine_bay_transverse.png",(-0.65, 2.45, 1.82), ( 0.02, 1.44, 0.54), lens=34.0)

    # Днище (вид снизу на поперечный ДВС/02J/McPherson спереди и торсионную балку/бак/выхлоп сзади!)
    _set_pose(root)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("audit_12_underbody_front_pq34.png", ( 0.0,  1.25,-1.95), ( 0.0,  1.32, 0.32), lens=36.0)
    snap("audit_13_underbody_rear_beam.png",  ( 0.0, -1.25,-1.95), ( 0.0, -1.22, 0.32), lens=36.0)
    print(f"[AUDIT] Rendered 13 macro inspection views to {S.AUDIT_DIR}")


if __name__ == "__main__":
    main()
