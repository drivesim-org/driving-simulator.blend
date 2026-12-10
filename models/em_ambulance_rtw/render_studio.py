# -*- coding: utf-8 -*-
"""
Рендеринг 4 контрольных студийных кадров (1280x720 EEVEE, строго headless)
в папку `renders/` для модели немецкого Koffer-RTW (`em_ambulance_rtw`):
  1. 01_front34.png                    — передний 3/4 ракурс (кабина, альков NOTRUF 112, маяки, левый борт);
  2. 02_rear34.png                     — задний 3/4 ракурс (правый борт, боковая дверь, задние шевроны, ступень);
  3. 03_rear_doors_open_stretcher.png  — широко открытые задние двери с каталкой Ferno, ЭКГ, O₂ и шкафами;
  4. 04_side.png                       — чистый ортогональный вид сбоку (профиль 5.85 м x 2.75 м).
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def _set_pose(root, fl=0, fr=0, hood=0, rl=0, rr=0, side=0, steer=0):
    root["open_door_FL"]     = float(fl)
    root["open_door_FR"]     = float(fr)
    root["open_hood"]        = float(hood)
    root["open_rear_door_L"] = float(rl)
    root["open_rear_door_R"] = float(rr)
    root["open_side_door_R"] = float(side)
    root["steer_angle_deg"]  = float(steer)
    bpy.context.view_layer.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    root = bpy.data.objects["EM_Ambulance_RTW_Root"]
    cam = bpy.data.objects["Cam_01_Front34"]
    scene.camera = cam

    def snap(fname, loc, tgt, lens=40.0, ortho=False, ortho_scale=6.7):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(S.RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # 1. Передний 3/4 (с лёгким поворотом передних колёс +16° для живости!)
    _set_pose(root, steer=16.0)
    snap("01_front34.png", (-6.10, 5.85, 2.35), (0.0, 0.05, 1.32), lens=40.0)

    # 2. Задний 3/4 (правый борт + боковая дверь + задние двери и шевроны + ступень)
    _set_pose(root)
    snap("02_rear34.png", (6.10, -5.95, 2.38), (0.0, -0.10, 1.32), lens=40.0)

    # 3. Широко открытые задние двери (135°): каталка Ferno, ЭКГ-монитор, кислородные баллоны, шкафы, кресло медика!
    _set_pose(root, rl=1.0, rr=1.0)
    # Усилим чуть мягкую внутреннюю подсветку салона для кристальной читаемости интерьера
    bay_l = bpy.data.objects.get("Studio_PatientBay_LED")
    if bay_l:
        bay_l.data.energy = 85.0
    snap("03_rear_doors_open_stretcher.png", (0.20, -4.95, 1.66), (-0.04, -1.55, 1.38), lens=25.0)
    if bay_l:
        bay_l.data.energy = 48.0

    # 4. Чистый ортогональный вид сбоку (левый борт RETTUNGSDIENST 112 + Star of Life)
    _set_pose(root)
    snap("04_side.png", (-9.00, 0.00, 1.38), (0.0, 0.00, 1.38), ortho=True, ortho_scale=6.75)

    print(f"[RENDER] Saved 4 studio PNGs to {S.RENDER_DIR}")


if __name__ == "__main__":
    main()
