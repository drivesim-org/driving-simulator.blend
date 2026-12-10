# -*- coding: utf-8 -*-
"""
Студийный рендер 4 контрольных PNG-ракурсов (1280x720, EEVEE) немецкого пожарного автомобиля
HLF 20/16 (em_fire_hlf, FEUERWEHR 112) в каталог renders/:
  01_front34.png        — Геройский 3/4 спереди-слева (RAL 3000, белый бампер, маяки, Martin-Horn, рольставни)
  02_rear34.png         — 3/4 сзади-справа (насосный отсек FPN 10-2000, Storz, шевроны, откидная ступенька, лестница)
  03_open_doors.png     — Открытые все 4 двери (Door_FL/FR/RL/RR -> кокпит + кресла расчёта с жёлтыми SCBA!)
  04_top_roof_ladder.png— Верхний ракурс 3/4 на крышу (3-коленная выдвижная лестница, пеналы, ящик, трап, маяки)
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def _set_pose(root, fl=0.0, fr=0.0, rl=0.0, rr=0.0, steer=0.0, beacon=25.0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["steer_angle_deg"] = float(steer)
    root["beacon_spin_deg"] = float(beacon)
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
    scene.render.image_settings.color_mode = "RGB"

    root = bpy.data.objects["EM_Fire_HLF_Root"]

    cd = bpy.data.cameras.new("CheckRender_Cam")
    cd.clip_start = 0.05
    cd.clip_end = 200.0
    cam = bpy.data.objects.new("CheckRender_Cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam

    def snap(fname, loc, tgt, lens=36.0):
        cam.data.type = "PERSP"
        cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(S.RENDER_DIR, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER] Saved {out_path}")

    # 1. Геройский 3/4 спереди-слева (поворот передних колёс +14°!)
    _set_pose(root, steer=14.0, beacon=25.0)
    snap("01_front34.png", (-7.85, 7.65, 2.70), (0.0, 0.15, 1.52), lens=36.0)

    # 2. 3/4 сзади-справа (насосный отсек, манометры, латунные Storz, шевроны, задняя лестница!)
    _set_pose(root, steer=0.0, beacon=65.0)
    snap("02_rear34.png", (6.50, -8.35, 2.38), (0.0, -0.75, 1.48), lens=38.0)

    # 3. Все 4 двери широко открыты -> 100% видны кокпит (SteeringWheel, приборы), карты дверей И жёлтые SCBA в отсеке расчёта!
    _set_pose(root, fl=0.95, fr=0.95, rl=0.95, rr=0.95, steer=-12.0, beacon=15.0)
    snap("03_open_doors.png", (-5.25, 1.58, 2.32), (0.15, 1.85, 1.82), lens=28.0)

    # 4. Верхний 3/4 ракурс на крышу (вся 3-коленная Schiebleiter, пеналы, ящик, мачта, трап, задняя лестница, маяки!)
    _set_pose(root, steer=0.0, beacon=40.0)
    snap("04_top_roof_ladder.png", (6.10, -6.90, 7.65), (0.0, -0.35, 2.25), lens=30.0)

    print("[RENDER] All 4 studio check PNG renders complete!")


if __name__ == "__main__":
    main()
