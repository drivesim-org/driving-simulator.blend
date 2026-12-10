# -*- coding: utf-8 -*-
"""
Макро-аудит из 14 жёстких диагностических ракурсов в Blender (EEVEE),
чтобы выявить малейшие щели, пересечения, угловатость, оверлапинги и
несоответствия реальному VW Passat B5 GP (3BG, 10/2000) 1.9 TDI Highline.
"""

import os
import sys
import math
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import specs as S
from geom_utils import get_or_create_collection

AUDIT_DIR = os.path.join(S.PROJECT_DIR, "audit_renders")


def setup_audit_studio():
    # Удаляем встроенную студию из .blend перед созданием аудит-студии (чтобы свет и пол не дублировались!)
    old_st = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if old_st is not None:
        for o in list(old_st.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old_st)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = -0.55

    col_st = get_or_create_collection("99_Audit_Studio")
    world = bpy.data.worlds.new("AuditWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (0.30, 0.36, 0.44, 1.0)
    ramp.color_ramp.elements[-1].position = 0.90
    ramp.color_ramp.elements[-1].color = (0.70, 0.76, 0.84, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Audit_Floor"
    mat_fl = bpy.data.materials.new("AuditFloorMat")
    bsdf = mat_fl.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.115, 0.125, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    floor.data.materials.append(mat_fl)
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)

    lights = [
        ("KeyL",    "AREA",  ( 4.2,  4.8, 3.6), (4.5, 2.2), 1200, (1.0, 0.98, 0.95)),
        ("FillL",   "AREA",  (-4.8,  2.5, 2.4), (4.0, 2.0),  620, (0.88, 0.93, 1.0)),
        ("RimL",    "AREA",  (-3.2, -5.2, 3.2), (5.0, 1.8), 1050, (0.96, 0.98, 1.0)),
        ("TopL",    "AREA",  ( 0.0,  0.2, 4.2), (1.8, 5.5),  580, (1.0, 1.0, 1.0)),
        ("CabinL",  "POINT", ( 0.0, -0.1, 1.25),(0.2, 0.2),   55, (1.0, 0.96, 0.90)),
        ("Under1",  "AREA",  ( 0.0,  1.2,-1.5), (2.2, 2.8),  700, (0.95, 0.97, 1.0)),
        ("Under2",  "AREA",  ( 0.0, -1.2,-1.5), (2.2, 2.8),  700, (0.95, 0.97, 1.0)),
    ]
    ulights = []
    for lname, ltype, loc, sz, energy, col_rgb in lights:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = col_rgb
        if ltype == "AREA":
            ld.shape = "RECTANGLE"
            ld.size, ld.size_y = sz
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        if ltype == "AREA":
            tgt = Vector((0, loc[1] if lname.startswith("Under") else 0.0, 0.65))
            lo.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        if lname.startswith("Under"):
            lo.hide_render = True
            ulights.append(lo)

    cam_d = bpy.data.cameras.new("AuditCam")
    cam_d.clip_start = 0.02
    cam_d.clip_end = 100.0
    cam_o = bpy.data.objects.new("AuditCam", cam_d)
    col_st.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o, floor, ulights


def shoot(cam_o, loc, target, fname, lens=50.0, ortho_scale=None, roll_up="Y"):
    cam_o.location = loc
    cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", roll_up).to_euler()
    if ortho_scale is not None:
        cam_o.data.type = "ORTHO"
        cam_o.data.ortho_scale = ortho_scale
    else:
        cam_o.data.type = "PERSP"
        cam_o.data.lens = lens
    bpy.context.view_layer.update()
    bpy.context.scene.render.filepath = os.path.join(AUDIT_DIR, fname)
    bpy.ops.render.render(write_still=True)
    print(f"[audit] Saved {fname}")


def set_open(root, fl=0, fr=0, rl=0, rr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"]    = float(hood)
    root["open_trunk"]   = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def show_all(floor, ulights, under_mode=False):
    for c in bpy.data.collections:
        c.hide_render = False
    for o in bpy.data.objects:
        o.hide_render = False
    floor.hide_render = under_mode
    for ul in ulights:
        ul.hide_render = not under_mode


def hide_cols(names):
    for n in names:
        c = bpy.data.collections.get(n)
        if c:
            c.hide_render = True


def hide_prefs(prefs):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefs):
            o.hide_render = True


def main():
    os.makedirs(AUDIT_DIR, exist_ok=True)
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else set()
    want = lambda k: (not only) or (k in only)

    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    root = bpy.data.objects["VW_Passat_B5_3B_Root"]
    cam_o, floor, ulights = setup_audit_studio()

    # 01. Чистый вид спереди (ортография)
    if want("01"):
        show_all(floor, ulights)
        set_open(root)
        shoot(cam_o, (0.0, 5.5, 0.72), (0.0, 0.0, 0.72), "audit_01_front_ortho.png", ortho_scale=2.35)

    # 02. Чистый вид сзади (ортография)
    if want("02"):
        show_all(floor, ulights)
        set_open(root)
        shoot(cam_o, (0.0, -5.5, 0.72), (0.0, 0.0, 0.72), "audit_02_rear_ortho.png", ortho_scale=2.35)

    # 03. Макро: передняя левая фара + решётка + стык крыло/капот/бампер
    if want("03"):
        show_all(floor, ulights)
        set_open(root)
        shoot(cam_o, (-1.15, 3.35, 0.86), (-0.38, 2.15, 0.56), "audit_03_headlight_closeup.png", lens=55)

    # 04. Макро: задний левый фонарь + C-стойка + багажник + бампер
    if want("04"):
        show_all(floor, ulights)
        set_open(root)
        shoot(cam_o, (-1.35, -3.35, 0.98), (-0.42, -2.05, 0.72), "audit_04_taillight_closeup.png", lens=52)

    # 05. Макро: колесо Road America 16" + арка + вентилируемый тормоз + суппорт
    if want("05"):
        show_all(floor, ulights)
        set_open(root, steer=-18.0)
        shoot(cam_o, (-1.85, 1.55, 0.46), (-0.75, 1.35, 0.34), "audit_05_wheel_brake_closeup.png", lens=55)

    # 06. Макро: салон — руль, приборка, торпедо, Climatronic, MFD, КПП
    if want("06"):
        show_all(floor, ulights)
        set_open(root, fl=0.95, fr=0.95)
        shoot(cam_o, (-0.02, -0.35, 1.04), (-0.14, 0.55, 0.74), "audit_06_cockpit_closeup.png", lens=24)

    # 07. Макро: открытая водительская дверь — петли, проём, карта, торец торпедо, порог
    if want("07"):
        show_all(floor, ulights)
        set_open(root, fl=0.98)
        shoot(cam_o, (-1.85, -0.45, 0.88), (-0.70, 0.45, 0.62), "audit_07_door_jamb_closeup.png", lens=34)

    # 08. Макро: передние и задние сиденья Highline (сверху-сбоку через открытую дверь и крышу!)
    if want("08"):
        show_all(floor, ulights)
        set_open(root, fl=0.98, rl=0.98)
        shoot(cam_o, (-1.65, 0.65, 1.52), (0.05, -0.45, 0.58), "audit_08_seats_front_closeup.png", lens=32)

    # 09. Макро: открытый багажник (обшивка, запаска, знак аварийной остановки, петли!)
    if want("09"):
        show_all(floor, ulights)
        set_open(root, trunk=0.98)
        hide_prefs(["Trunk_Liftable_FloorCarpet"])
        shoot(cam_o, (-0.65, -3.25, 1.38), (0.0, -1.78, 0.55), "audit_09_trunk_open_closeup.png", lens=38)

    # 10. Макро: открытый моторный отсек 1.9 TDI (вид сверху-спереди)
    if want("10"):
        show_all(floor, ulights)
        set_open(root, hood=0.98)
        shoot(cam_o, (-0.95, 2.65, 1.48), (0.0, 1.60, 0.55), "audit_10_engine_bay_closeup.png", lens=36)

    # 11. Макро: переднее днище (4-рычажная подвеска, подрамник, ШРУСы, поддон, КПП 01E, даунпайп)
    if want("11"):
        show_all(floor, ulights, under_mode=True)
        set_open(root)
        shoot(cam_o, (-0.85, 1.95, -1.35), (0.0, 1.35, 0.28), "audit_11_underbody_front.png", lens=36)

    # 12. Макро: заднее днище (торсионная балка, пружины, амортизаторы, бак, выхлоп TDI, запаска)
    if want("12"):
        show_all(floor, ulights, under_mode=True)
        set_open(root)
        shoot(cam_o, (-0.95, -2.15, -1.35), (0.0, -1.45, 0.30), "audit_12_underbody_rear.png", lens=36)

    print("[audit] Macro audit renders complete!")


if __name__ == "__main__":
    main()
