#!/usr/bin/env python3
"""Рендер пар BEFORE | AFTER (1920x540) для сравнения заводских рулей и колонок VW / Audi."""

import json
import math
import os
import subprocess
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from build_vw_audi_wheels import VEHICLE_SPECS, build_steering_assembly, save_standalone_blend

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
COMPARE_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/steering_wheels_compare"
TMP_RENDER_DIR = os.path.join(SCRIPT_DIR, "renders_tmp")
os.makedirs(COMPARE_DIR, exist_ok=True)
os.makedirs(TMP_RENDER_DIR, exist_ok=True)


def _setup_render_engine(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    # Чистая цветопередача для салона
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.15

    # Мягкий естественный дневной фон салона (без пересвета тёмного пластика!)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("CockpitStudioWorld")
    nt = scene.world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value = (0.28, 0.32, 0.38, 1.0)
        bg.inputs[1].default_value = 0.22


def _look_at(obj, target_world: Vector):
    direction = (target_world - obj.location).normalized()
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def _setup_camera_and_lights(scene, sw_piv):
    """Ставит камеру и студийный свет салона в локальной системе SteeringWheel_Pivot."""
    mw = sw_piv.matrix_world

    # Камера: чуть правее и выше оси руля (обзор всего руля с чистыми полями сверху и снизу, подрулевых, ключа и приборки!)
    cam_data = bpy.data.cameras.new("CockpitCompareCam")
    cam_data.lens = 20.5
    cam_data.clip_start = 0.02
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("CockpitCompareCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = mw @ Vector((0.055, -0.475, 0.056))
    target_w = mw @ Vector((0.002, 0.018, 0.010))
    _look_at(cam_obj, target_w)
    scene.camera = cam_obj

    # Удаляем старые источники света из GLB (если были)
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    def add_area(name, loc_local, aim_local, energy, size, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = mw @ Vector(loc_local)
        _look_at(lo, mw @ Vector(aim_local))
        return lo

    # Сбалансированный студийно-салонный свет (глубокая тёмная кожа + живые блики хрома, дерева и шелкографии!)
    add_area("KeyLight_Cockpit", (0.30, -0.44, 0.36), (0.0, 0.02, 0.0), energy=5.2, size=0.42, color=(1.0, 0.97, 0.93))
    add_area("FillLight_WindowL", (-0.38, -0.34, 0.24), (0.0, 0.06, 0.01), energy=3.4, size=0.40, color=(0.86, 0.93, 1.0))
    add_area("RimLight_Column", (0.26, -0.20, -0.16), (0.04, 0.08, -0.01), energy=2.4, size=0.28, color=(0.95, 0.97, 1.0))
    add_area("Cluster_Accent", (0.0, -0.10, 0.22), (0.0, 0.22, 0.08), energy=2.2, size=0.30, color=(0.94, 0.96, 1.0))

    return cam_obj


def _delete_hierarchy(root_obj, delete_root=False):
    children = list(root_obj.children)
    for ch in children:
        _delete_hierarchy(ch, delete_root=True)
    if delete_root:
        bpy.data.objects.remove(root_obj, do_unlink=True)


def _prune_old_merged_column_and_stalks(sw_piv):
    """Аккуратно удаляет старые впаянные примитивные подрулевые и кожух из Merged_*_Root, не трогая торпедо и приборы."""
    inv_piv = sw_piv.matrix_world.inverted()
    removed_faces_total = 0

    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.parent == sw_piv or "steeringwheel" in obj.name.lower():
            continue
        if len(obj.data.vertices) < 1000:
            continue  # интересует только объединённый меш интерьера Merged_*_Root

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        mw = obj.matrix_world
        # Предвычисляем локальные координаты вершин в системе SteeringWheel_Pivot
        lpos = [inv_piv @ (mw @ v.co) for v in bm.verts]
        bm.verts.ensure_lookup_table()

        del_faces = []
        for f in bm.faces:
            pts = [lpos[v.index] for v in f.verts]
            # 1) Старые примитивные подрулевые рычаги по бокам от колонки
            in_stalk_zone = all(
                (0.032 < abs(p.x) < 0.172) and (0.025 < p.y < 0.118) and (-0.036 < p.z < 0.048)
                for p in pts
            )
            # 2) Старый кожух рулевой колонки и вал (строго ниже приборной панели z < 0.050)
            in_col_zone = all(
                (abs(p.x) < 0.059) and (0.004 < p.y < 0.215) and (-0.056 < p.z < 0.050)
                for p in pts
            )
            if in_stalk_zone or in_col_zone:
                del_faces.append(f)

        if del_faces:
            removed_faces_total += len(del_faces)
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            bm.to_mesh(obj.data)
            obj.data.update()
        bm.free()

    return removed_faces_total


def _stitch_comparison(vid: str, before_path: str, after_path: str, out_path: str, asm_info: dict):
    """Вызывает внешний python3 + PIL для сшивки пары 960x540 -> 1920x540."""
    payload = json.dumps({
        "vid": vid,
        "before": before_path,
        "after": after_path,
        "out": out_path,
        "title": asm_info["title"],
        "tris": asm_info["tris"],
        "pivots": asm_info["pivots"],
    })
    stitch_py = os.path.join(SCRIPT_DIR, "stitch_compare.py")
    subprocess.run(["python3", stitch_py, payload], check=True)


def process_vehicle(vid: str) -> dict:
    """Рендерит BEFORE, заменяет руль/колонку/подрулевые, рендерит AFTER, сохраняет .blend и compare_<vid>.png."""
    glb_path = os.path.join(GLB_DIR, f"{vid}_lod0.glb")
    if not os.path.exists(glb_path):
        raise FileNotFoundError(f"GLB not found: {glb_path}")

    # 1. Сохраняем чистую автономную сборку .blend
    standalone_info = save_standalone_blend(vid)

    # 2. Открываем чистую сцену и импортируем заводской GLB автомобиля
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    scene = bpy.context.scene
    _setup_render_engine(scene)

    sw_piv = bpy.data.objects["SteeringWheel_Pivot"]
    _setup_camera_and_lights(scene, sw_piv)

    before_png = os.path.join(TMP_RENDER_DIR, f"before_{vid}.png")
    after_png = os.path.join(TMP_RENDER_DIR, f"after_{vid}.png")
    compare_png = os.path.join(COMPARE_DIR, f"compare_{vid}.png")

    # 3. Рендер BEFORE (до замены)
    scene.render.filepath = before_png
    bpy.ops.render.render(write_still=True)

    # 4. Замена руля + аккуратная очистка старых впаянных примитивных рычагов/кожуха + монтаж новой колонки
    _delete_hierarchy(sw_piv, delete_root=False)
    pruned = _prune_old_merged_column_and_stalks(sw_piv)
    asm_info = build_steering_assembly(
        vid,
        col=scene.collection,
        wheel_parent=sw_piv,
        column_parent=sw_piv.parent,
        transform_matrix=sw_piv.matrix_world.copy(),
    )

    # 5. Рендер AFTER с тем же светом и камерой!
    scene.render.filepath = after_png
    bpy.ops.render.render(write_still=True)

    # 6. Сшивка BEFORE | AFTER (1920x540)
    _stitch_comparison(vid, before_png, after_png, compare_png, asm_info)

    return {
        "vid": vid,
        "tris": asm_info["tris"],
        "pivots": asm_info["pivots"],
        "pruned_old_faces": pruned,
        "blend_path": standalone_info["blend_path"],
        "compare_path": compare_png,
    }


if __name__ == "__main__":
    targets = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(VEHICLE_SPECS.keys())
    for vid in targets:
        res = process_vehicle(vid)
        print(
            f"[DONE] {res['vid']:10s} | tris={res['tris']:4d} | pruned={res['pruned_old_faces']:3d} "
            f"| compare={res['compare_path']}"
        )
