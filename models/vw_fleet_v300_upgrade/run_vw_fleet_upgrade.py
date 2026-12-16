# -*- coding: utf-8 -*-
"""
Главный апгрейдер линейки VW v3.0.0 (Golf IV Variant 1J5, Bora 1J2, Polo III Facelift 6N2).
Загружает исходный .blend (ТОЛЬКО ЧТЕНИЕ!), глубоко перестраивает салон и ключевые узлы экстерьера,
сохраняет .blend и игровой LOD0 .glb (~28k–31.8k tris) строго в models/vw_fleet_v300_upgrade/.
НИКОГДА не перезаписывает docs/game_assets/!

Запуск:
  nice -n 15 blender --background --python run_vw_fleet_upgrade.py -- --car golf4v
"""
import argparse
import importlib
import json
import os
import sys
import bpy

UPGRADE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.dirname(UPGRADE_DIR)
REPO_DIR = os.path.dirname(MODELS_DIR)
GAME_ASSETS_DIR = os.path.join(REPO_DIR, "docs", "game_assets")

if UPGRADE_DIR not in sys.path:
    sys.path.insert(0, UPGRADE_DIR)

from vw_v300_common import (
    setup_v300_materials, purge_broken_bump_nodes, get_mat,
    count_tris, apply_modifiers_on, join_mesh_list_bmesh,
)
from vw_v300_interior import build_interior_1j, build_interior_polo6n2
from vw_v300_exterior import (
    upgrade_vw_emblems, upgrade_side_mirrors,
    upgrade_wheels_and_brakes, upgrade_exterior_trim_and_exhaust,
)

CAR_CONFIGS = {
    "golf4v": {
        "model_dir": os.path.join(MODELS_DIR, "vw_golf_iv_variant_1j5"),
        "src_blend": os.path.join(MODELS_DIR, "vw_golf_iv_variant_1j5", "VW_Golf_IV_Variant_1999_19TDI.blend"),
        "src_glb":   os.path.join(GAME_ASSETS_DIR, "golf4v_lod0.glb"),
        "out_blend": os.path.join(UPGRADE_DIR, "VW_Golf_IV_Variant_v300.blend"),
        "out_glb":   os.path.join(UPGRADE_DIR, "golf4v_lod0_v300.glb"),
        "root_name": "VW_Golf_IV_Variant_Root",
        "before_tris": 55390,
        "target_max_tris": 31600,
    },
    "bora": {
        "model_dir": os.path.join(MODELS_DIR, "vw_bora_1j2"),
        "src_blend": os.path.join(MODELS_DIR, "vw_bora_1j2", "VW_Bora_1J2_1999_19TDI.blend"),
        "src_glb":   os.path.join(GAME_ASSETS_DIR, "bora_lod0.glb"),
        "out_blend": os.path.join(UPGRADE_DIR, "VW_Bora_1J2_v300.blend"),
        "out_glb":   os.path.join(UPGRADE_DIR, "bora_lod0_v300.glb"),
        "root_name": "VW_Bora_1J2_Root",
        "before_tris": 54506,
        "target_max_tris": 31600,
    },
    "polo3": {
        "model_dir": os.path.join(MODELS_DIR, "vw_polo_iii_6n2"),
        "src_blend": os.path.join(MODELS_DIR, "vw_polo_iii_6n2", "VW_Polo_III_6N2_2000_14TDI.blend"),
        "src_glb":   os.path.join(GAME_ASSETS_DIR, "polo3_lod0.glb"),
        "out_blend": os.path.join(UPGRADE_DIR, "VW_Polo_III_6N2_v300.blend"),
        "out_glb":   os.path.join(UPGRADE_DIR, "polo3_lod0_v300.glb"),
        "root_name": "VW_Polo_III_6N2_Root",
        "before_tris": 53949,
        "target_max_tris": 31600,
    },
}

SEPARATE_NODE_EXACT = {
    "Interior_Mirror_Housing", "Interior_Mirror_Glass",
    "Door_FL_Mirror_Glass", "Door_FR_Mirror_Glass",
}

HIDDEN_DOOR_PARTS = (
    "Side_Impact_Beam", "Window_Carrier_Plate", "Wiring_Boot", "Check_Strap",
    "Hinge_", "HingePin_", "Latch_Mechanism", "Inner_Shell", "Window_RunChannel",
    "Hood_Inner_Reinforcement", "Hood_PropRod", "Hood_Striker", "Hood_Latch",
    "Tailgate_Inner_TrimPanel", "Tailgate_Latch", "Trunk_Inner_",
)

HEAVY_MECH_COLS = (
    "05_Chassis_Suspension_",
    "06_Engine_",
    "07_Engine_Bay_",
    "08_Drivetrain_Clutch_",
)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--car", required=True, choices=["golf4v", "bora", "polo3", "all"])
    return p.parse_args(argv)


def _load_car_modules(model_dir):
    """Загружает specs и body_surface конкретного автомобиля (чистит кэш sys.modules!)."""
    for mname in ("specs", "body_surface"):
        if mname in sys.modules:
            del sys.modules[mname]
    if model_dir in sys.path:
        sys.path.remove(model_dir)
    sys.path.insert(0, model_dir)
    S = importlib.import_module("specs")
    BS = importlib.import_module("body_surface")
    return S, BS


def _get_or_create_col(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def _import_untouched_steering_wheel(src_glb, root):
    """Импортирует SteeringWheel_Pivot и всю его геометрию 100% НЕТРОНУТОЙ из docs/game_assets/*_lod0.glb."""
    old_sw = bpy.data.objects.get("SteeringWheel_Pivot")
    if old_sw is not None:
        for ch in list(old_sw.children_recursive):
            bpy.data.objects.remove(ch, do_unlink=True)
        bpy.data.objects.remove(old_sw, do_unlink=True)

    pre_objs = set(bpy.data.objects.keys())
    pre_mats = set(bpy.data.materials.keys())
    bpy.ops.import_scene.gltf(filepath=src_glb)
    imported_objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in pre_objs]

    sw_piv, keep = None, set()
    for o in imported_objs:
        if o.name.startswith("SteeringWheel_Pivot"):
            sw_piv = o
            keep.add(o)
            keep.update(o.children_recursive)
            break

    for o in imported_objs:
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)

    # Перепривязываем материалы руля к чистым исправленным v300 материалам (0 камуфляжа на коже руля!)
    if sw_piv is not None:
        mw = sw_piv.matrix_world.copy()
        sw_piv.parent = root
        sw_piv.matrix_world = mw
        sw_piv.name = "SteeringWheel_Pivot"
        for ch in sw_piv.children_recursive:
            ch["keep_separate_node"] = True
            ch["v300_hero"] = True
            if ch.type == "MESH" and ch.data:
                for idx, m in enumerate(ch.data.materials):
                    if m is None:
                        continue
                    base_n = m.name.split(".")[0]
                    if base_n in ("black_leather", "interior_dash_top", "chrome", "trim_black_matte"):
                        ch.data.materials[idx] = get_mat(base_n)

    # Чистим лишние импортированные материалы от glTF
    for mn in list(bpy.data.materials.keys()):
        if mn not in pre_mats:
            m = bpy.data.materials.get(mn)
            if m and m.users == 0:
                bpy.data.materials.remove(m)


def _decimate_obj(obj, ratio):
    if obj.type != "MESH" or not obj.data or len(obj.data.polygons) < 12:
        return
    mod = obj.modifiers.new(name="SmartLOD", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = max(0.03, min(0.95, ratio))
    mod.use_collapse_triangulate = True
    apply_modifiers_on([obj])


def _planar_dissolve_obj(obj, angle_deg=3.5):
    """Удаляет избыточные копланарные рёбра на плоских гранях, НЕ ломая ни нормали, ни UV, ни швы!"""
    if obj.type != "MESH" or not obj.data or len(obj.data.polygons) < 20:
        return
    mod = obj.modifiers.new(name="PlanarClean", type="DECIMATE")
    mod.decimate_type = "DISSOLVE"
    mod.angle_limit = angle_deg * 3.14159265 / 180.0
    mod.delimit = {"NORMAL", "MATERIAL", "SHARP", "UV"}
    apply_modifiers_on([obj])


def upgrade_single_car(car_tag):
    cfg = CAR_CONFIGS[car_tag]
    print(f"\n================ UPGRADING {car_tag.upper()} ================")
    S, BS = _load_car_modules(cfg["model_dir"])

    bpy.ops.wm.open_mainfile(filepath=cfg["src_blend"])

    # 1. Удаляем студийное окружение/камеры/свет
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER") or o.name == "Studio_Floor":
            bpy.data.objects.remove(o, do_unlink=True)
    col_st = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if col_st:
        bpy.data.collections.remove(col_st)

    root = bpy.data.objects.get(cfg["root_name"])
    if root is None:
        raise RuntimeError(f"Missing root {cfg['root_name']}")

    door_pivots = {
        t: bpy.data.objects.get(f"{t}_Pivot")
        for t in ("Door_FL", "Door_FR", "Door_RL", "Door_RR")
    }

    # 2. Удаляем старый салон и старые дверные карты (кроме руля — его возьмём нетронутым из GLB!)
    for cname in ("09_Interior_DoorCards", "10_Interior_Cabin_Trunk"):
        c = bpy.data.collections.get(cname)
        if c:
            for o in list(c.objects):
                if o.name.startswith("SteeringWheel"):
                    continue
                bpy.data.objects.remove(o, do_unlink=True)

    # 3. Полная настройка чистых PBR-материалов v3.0.0 (0 серых bump->NORMAL_MAP!)
    setup_v300_materials(car_tag)

    # 4. Сборка нового шоурум-интерьера v3.0.0 (100% БЕЗ децимации!)
    col_cabin = _get_or_create_col("10_Interior_Cabin_Trunk")
    col_doors = _get_or_create_col("09_Interior_DoorCards")
    if car_tag in ("golf4v", "bora"):
        build_interior_1j(car_tag, col_cabin, col_doors, root, door_pivots, S, BS)
    else:
        build_interior_polo6n2(col_cabin, col_doors, root, door_pivots, S, BS)

    # 5. Глубокий апгрейд экстерьера v3.0.0 (эмблемы, 3D-зеркала, OEM-диски, ручки, оптика, выхлоп!)
    col_ext = _get_or_create_col("03_Exterior_Details_Optics")
    col_wheels = (bpy.data.collections.get("04_Wheels_Brakes")
                  or bpy.data.collections.get("09_Wheels_Brakes_Polo6N2")
                  or _get_or_create_col("04_Wheels_Brakes"))
    upgrade_vw_emblems(car_tag, col_ext)
    upgrade_side_mirrors(car_tag, col_ext, door_pivots, S, BS)
    upgrade_wheels_and_brakes(car_tag, col_wheels, S)
    upgrade_exterior_trim_and_exhaust(car_tag, col_ext, root, door_pivots, S, BS)

    # 6. Импортируем 100% НЕТРОНУТУЮ геометрию рулевого колеса из оригинального *_lod0.glb
    _import_untouched_steering_wheel(cfg["src_glb"], root)

    # Убираем все оставшиеся сломанные Bump-ноды на любых материалах и пакуем текстуры
    purge_broken_bump_nodes()
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass

    # Сохраняем полную апгрейд-сборку .blend ДО игровой оптимизации скрытых узлов
    bpy.ops.wm.save_as_mainfile(filepath=cfg["out_blend"])
    print(f"Saved upgraded .blend: {cfg['out_blend']} ({os.path.getsize(cfg['out_blend'])/1024/1024:.2f} MB)")

    # =========================================================================
    # 7. УМНАЯ ОПТИМИЗАЦИЯ LOD0 (~24k–31.6k tris, НОЛЬ АРТЕФАКТОВ НА ДВЕРЯХ/КАПОТЕ!)
    # =========================================================================
    # 7a. На всех кузовных панелях снимаем SUBSURF и СТАВИМ EDGE_SPLIT 35° (0 тёмных полос на дверях!)
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        had_subsurf = False
        for m in list(o.modifiers):
            if m.type == "SUBSURF":
                o.modifiers.remove(m)
                had_subsurf = True
        if had_subsurf and not o.get("v300_hero", False):
            if not any(m.type == "EDGE_SPLIT" for m in o.modifiers):
                es = o.modifiers.new(name="CrispSeam_EdgeSplit", type="EDGE_SPLIT")
                es.use_edge_angle = True
                es.split_angle = 0.62  # ~35.5°

    # 7b. Скрытая механика (05..08): сохраняем пивоты Engine_*_Root / Engine_Crank_Pivot,
    #     видимую крышку мотора TDI, глушитель и герметичный моторный щит/арки (0 просветов колёс из салона!)
    for c in list(bpy.data.collections):
        if any(c.name.startswith(p) for p in HEAVY_MECH_COLS):
            for o in list(c.objects):
                if o.type == "EMPTY":
                    continue
                keep_vis = any(k in o.name for k in ("Engine_Cover", "TDI_Cover", "Exhaust_RearMuffler",
                                                     "Firewall", "WheelWell", "Wheel_Well", "Floorpan"))
                if keep_vis:
                    _decimate_obj(o, 0.16)
                else:
                    bpy.data.objects.remove(o, do_unlink=True)

    # 7c. Скрытая начинка дверей/капота, невидимые внутренние дверные уплотнители и плотные шильдики
    DROP_HIDDEN = HIDDEN_DOOR_PARTS + (
        "Door_Opening_Seal_", "QuarterWindow_Opening_Seal_", "Sunroof_Opening_Seal",
        "Tailgate_Opening_Seal", "Trunk_Opening_Seal",
        "Bumper_Beam", "Radiator_Support", "CrashBox",
        "Headlight_HousingWalls", "Taillight_HousingWalls", "Taillight_ChamberDivider",
    )
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        nm = o.name
        if any(h in nm for h in DROP_HIDDEN):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if nm.startswith("Badge_"):
            _decimate_obj(o, 0.035)
        elif any(k in nm for k in ("Firewall", "WheelWell", "Wheel_Well", "Floorpan")):
            _decimate_obj(o, 0.16)
        elif any(k in nm for k in ("Window_Seal", "RearWindow_Seal", "Windshield_Opening_Seal",
                                   "Headlight_Backplate", "Headlight_HousingBack", "Taillight_HousingBack",
                                   "Headlight_Seal", "Taillight_Seal", "Grille_Inner_Backing",
                                   "Grille_Black_SubSlat", "Roof_Rail_Bar")):
            _decimate_obj(o, 0.22)
        elif nm.startswith("HL_") or nm.startswith("Headlight_Lens") or nm.startswith("Headlight_Crystal") or nm.startswith("Headlight_Dual"):
            if len(o.data.polygons) > 48:
                _decimate_obj(o, 0.36)
        elif nm.startswith("Taillight_") and len(o.data.polygons) > 48:
            _decimate_obj(o, 0.42)

    # Применяем все EDGE_SPLIT модификаторы (безупречные резкие швы кузова!)
    apply_modifiers_on([o for o in bpy.data.objects if o.type == "MESH" and o.modifiers])

    # 7d. Безопасное копланарное сжатие (DISSOLVE с защитой NORMAL/MATERIAL/SHARP/UV).
    #     На бамперах и декалях ограничиваем угол 1.2°, чтобы конформные наклейки DriveSim.org НЕ клипились!
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.data:
            continue
        if o.parent and o.parent.name == "SteeringWheel_Pivot":
            continue
        if o.name in SEPARATE_NODE_EXACT or "Decal" in o.name:
            continue
        if not o.get("v300_hero", False):
            ang = 1.2 if "Bumper" in o.name else 5.0
            _planar_dissolve_obj(o, angle_deg=ang)
        elif o.get("v300_group") in ("v300_int", "v300_door"):
            if "Ring" not in o.name and "Boot" not in o.name and "Pod" not in o.name:
                _planar_dissolve_obj(o, angle_deg=2.2)

    # 7e. Проверяем итоговый бюджет (< 31 600 tris — строго внутри 18k–32k LOD0!)
    cur_total = count_tris()
    print(f"  Post-planar tris: total={cur_total}")
    target_max = cfg["target_max_tris"]
    if cur_total > target_max:
        # Мягкая доводка второстепенных не-скиновых узлов (никогда не трогаем Outer_Skin / Hood / Mirror / Cluster!)
        NEVER_TOUCH = (
            "Outer_Skin", "OuterSkin", "Hood_", "Fender_", "Rear_Quarter_",
            "Mirror_", "SteeringWheel_", "Cluster_", "Shifter_", "VW_",
            "Radio_", "Climatronic_", "HVAC", "HeadlightSwitch", "UpperSwitches",
            "Hazard", "License_Plate", "Plate", "Decal", "Driving_School",
        )
        soft_pool = [
            o for o in bpy.data.objects
            if o.type == "MESH" and o.data and len(o.data.polygons) > 60
            and not any(k in o.name for k in NEVER_TOUCH)
            and o.get("v300_group") not in ("v300_wheel",)
        ]
        sp_tris = count_tris(soft_pool)
        if sp_tris > 0:
            need = cur_total - target_max
            ratio = max(0.52, min(0.92, float(max(sp_tris - need, int(sp_tris * 0.52))) / float(sp_tris)))
            print(f"  Soft pool budget trim: {sp_tris} tris -> ratio={ratio:.3f}")
            for o in soft_pool:
                _decimate_obj(o, ratio)

    # 8. Склейка однородных мешей по родительским пивотам (СОХРАНЯЯ ВСЕ пивоты и раздельные зеркала!)
    groups = {}
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.data or len(o.data.polygons) == 0:
            continue
        if o.children or o.get("keep_separate_node", False) or o.name in SEPARATE_NODE_EXACT:
            continue
        if o.parent and o.parent.name == "SteeringWheel_Pivot":
            continue
        pkey = o.parent.name if o.parent else "__ROOT__"
        gtag = o.get("v300_group", "body")
        groups.setdefault((pkey, gtag), []).append(o)

    for (pkey, gtag), mlist in groups.items():
        if len(mlist) > 1:
            join_mesh_list_bmesh(mlist, target_name=f"Merged_{pkey}_{gtag}")

    # Масштабируем текстуры <= 1024px для лёгкого быстрого GLB
    for img in list(bpy.data.images):
        if img.size[0] > 1024 or img.size[1] > 1024:
            sc = 1024.0 / float(max(img.size[0], img.size[1]))
            try:
                img.scale(max(32, int(round(img.size[0] * sc))), max(32, int(round(img.size[1] * sc))))
                img.pack()
            except Exception:
                pass

    # Финальная проверка: 0 серых bump-карт и наличие всех пивотов!
    purge_broken_bump_nodes()
    final_tris = count_tris()
    empties = sorted(o.name for o in bpy.data.objects if o.type == "EMPTY")
    sep_mirrors = [n for n in SEPARATE_NODE_EXACT if bpy.data.objects.get(n) is not None]

    # 9. Экспорт чистого игрового GLB v3.0.0 строго в models/vw_fleet_v300_upgrade/!
    bpy.ops.export_scene.gltf(
        filepath=cfg["out_glb"],
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_image_quality=88,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )

    stats = {
        "car": car_tag,
        "before_tris": cfg["before_tris"],
        "after_tris": final_tris,
        "delta_tris": final_tris - cfg["before_tris"],
        "glb_path": cfg["out_glb"],
        "glb_bytes": os.path.getsize(cfg["out_glb"]),
        "blend_path": cfg["out_blend"],
        "empties_preserved": empties,
        "separate_mirror_nodes": sep_mirrors,
    }
    stats_path = os.path.join(UPGRADE_DIR, f"stats_{car_tag}.json")
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    print(f"=== {car_tag.upper()} DONE: {cfg['before_tris']} -> {final_tris} tris ({stats['glb_bytes']/1024/1024:.2f} MB) ===")
    print(f"  Empties ({len(empties)}): {empties}")
    print(f"  Separate mirrors: {sep_mirrors}")
    return stats


def main():
    args = parse_args()
    cars = ["golf4v", "bora", "polo3"] if args.car == "all" else [args.car]
    for c in cars:
        upgrade_single_car(c)


if __name__ == "__main__":
    main()
