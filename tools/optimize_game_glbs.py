#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Progressive LOD0/LOD1/LOD2 game GLB pack builder for driving-simulator.cpp 2.7.0.

Exports every modeled vehicle, emergency vehicle, truck, trailer, bus, tram,
crane, forklift, roadworks machine, aircraft, European human archetype,
3D umbrella, and live drivetrain cutaway into `game_assets/` with:
  - Stripped studio floors/cameras/lights/backdrops
  - Normalized primary car body paint material ("Paint") for varied traffic colors
  - Preserved named articulation pivots (doors, wheels, steering, booms, cranes,
    pantographs, landing legs, human limbs, umbrella pivot, drivetrain shafts/gears)
  - Joined static sibling meshes per pivot (cuts 500+ draw calls -> ~10-20 draw calls!)
  - Progressive detail tiers:
      * <id>_lod0.glb  (Full detail, joined per pivot, textures <= 1024 px, <= 55k tris)
      * <id>_lod1.glb  (Medium distance, interior stripped, joined per pivot, ~11k tris, ~200-450 KB)
      * <id>_lod2.glb  (Far silhouette, 1 merged mesh, flat PBR colors, ~2.5k tris, ~40-100 KB!)
      * Single-LOD assets (`cutaway_manual.glb`, `cutaway_auto.glb`, `umbrella_3d.glb`)
  - Baseline JPEG/PNG images (no WebP, no Draco) for 100% Native + WASM compatibility
  - Parallel worker support (`--worker <idx>/<total>`) and `manifest.json` generation

Usage (headless Blender):
  blender --background --python tools/optimize_game_glbs.py -- --worker 0/4
  blender --background --python tools/optimize_game_glbs.py -- --merge-manifest
"""
import argparse
import json
import math
import os
import shutil
import sys
import traceback

import bpy
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(REPO, "models")
OUT_DIR = os.path.join(REPO, "docs", "game_assets")

ASSETS = [
    # 20 Base Passenger Cars (+ 5 paired aliases = all 25 carModels())
    ("passat3bg", "vw_passat_b5_gp_3bg/VW_Passat_B5_GP_3BG_19TDI_Highline.blend", "car"),
    ("passat3b", "vw_passat_b5_3b/VW_Passat_B5_3B_1998_19TDI.blend", "car"),
    ("golf4v", "vw_golf_iv_variant_1j5/VW_Golf_IV_Variant_1999_19TDI.blend", "car"),
    ("bora", "vw_bora_1j2/VW_Bora_1J2_1999_19TDI.blend", "car"),
    ("polo3", "vw_polo_iii_6n2/VW_Polo_III_6N2_2000_14TDI.blend", "car"),
    ("lupo", "vw_lupo_6x/VW_Lupo_6X_1998_14TDI.blend", "car"),
    ("t4", "vw_t4_1995/VW_T4_1995_Multivan_25TDI.blend", "car"),
    ("kastenwagen", "v300_vehicles/kastenwagen.blend", "car"),
    ("offroad_4x4", "v300_vehicles/offroad_4x4.blend", "car"),
    ("offroad_6x6", "v300_vehicles/offroad_6x6.blend", "fleet"),
    ("offroad_8x8", "v300_vehicles/offroad_8x8.blend", "fleet"),
    ("sharan", "vw_sharan_7m/VW_Sharan_I_7M_1997_19TDI.blend", "car"),
    ("a3", "audi_a3_8l/Audi_A3_8L_1999_19TDI.blend", "car"),
    ("a4avant", "audi_a4_b5_avant/Audi_A4_B5_Avant_1999_19TDI.blend", "car"),
    ("e39t", "bmw_e39_touring/BMW_E39_Touring_2000_530d.blend", "car"),
    ("e38", "bmw_e38/BMW_E38_1998_740i.blend", "car"),
    ("w202", "mb_w202/MB_W202_1997_C220CDI.blend", "car"),
    ("w210", "mb_w210/MB_W210_1999_E270CDI.blend", "car"),
    ("w140", "mb_w140/MB_W140_1998_S500.blend", "car"),
    ("astragc", "opel_astra_g_caravan/Opel_Astra_G_Caravan_1998_20DTI.blend", "car"),
    ("zafira", "opel_zafira_a/Opel_Zafira_A_1999_20DTI.blend", "car"),
    ("vectrab", "opel_vectra_b/Opel_Vectra_B_1999_20DTI.blend", "car"),
    ("corsab", "opel_corsa_b/Opel_Corsa_B_1997_15TD.blend", "car"),
    ("omegab", "opel_omega_b/Opel_Omega_B_1999_25V6.blend", "car"),
    # 4 Emergency Vehicles
    ("em_police_passat_3bg", "em_police_passat_3bg/export/em_police_passat_3bg.glb", "emergency"),
    ("em_doctor_nef", "em_doctor_nef/export/em_doctor_nef.glb", "emergency"),
    ("em_ambulance_rtw", "em_ambulance_rtw/export/em_ambulance_rtw.glb", "emergency"),
    ("em_fire_hlf", "em_fire_hlf/export/em_fire_hlf.glb", "emergency"),
    # Commercial Trucks & Trailers
    ("semi_tractor", "mb_actros_mp1/MB_Actros_MP1_1996_1843.blend", "fleet"),
    ("box_truck_7t5", "mb_actros_box_trucks/export/box_truck_7t5.glb", "fleet"),
    ("box_truck_12t", "mb_actros_box_trucks/export/box_truck_12t.glb", "fleet"),
    ("box_truck_26t", "mb_actros_box_trucks/export/box_truck_26t.glb", "fleet"),
    ("car_trailer", "generic_trailers/export/car_trailer.glb", "fleet"),
    ("drawbar_trailer", "generic_trailers/export/drawbar_trailer.glb", "fleet"),
    ("semi_trailer", "generic_trailers/export/semi_trailer.glb", "fleet"),
    # Buses, Trams, Tractor, Bike, Plane, Forklift, Cranes
    ("bus_citaro", "mb_citaro_o530/MB_Citaro_O530_1998.blend", "fleet"),
    ("bus_setra", "setra_s315nf/Setra_S315NF_1996.blend", "fleet"),
    ("tram_ngt6c", "duewag_ngt6c/DUEWAG_NGT6C_1996_Tram.blend", "fleet"),
    ("tram_n8c", "duewag_n8c/DUEWAG_N8C_1986_Tram.blend", "fleet"),
    ("tram_trailer", "duewag_nb4_trailer/DUEWAG_NB4_1998_Trailer.blend", "fleet"),
    ("motorcycle_650", "generic_motorcycle/Generic_Road_Motorcycle_650.blend", "fleet"),
    ("tractor_fendt", "generic_tractor_trailer/Generic_Tractor_Trailer.blend", "fleet"),
    ("plane_c172", "generic_aircraft/Generic_Light_Aircraft.blend", "fleet"),
    ("forklift_25", "generic_forklift/Generic_Forklift_25t.blend", "fleet"),
    ("mobile_crane", "generic_mobile_crane/Generic_Mobile_Crane_50t.blend", "fleet"),
    ("loader_crane_truck", "generic_cranes_extra/export/loader_crane_truck.glb", "fleet"),
    ("tower_crane", "generic_cranes_extra/export/tower_crane.glb", "fleet"),
    # Roadworks & Warehouse Machinery
    ("mini_excavator", "roadwork_machinery/export/mini_excavator.glb", "fleet"),
    ("road_roller", "roadwork_machinery/export/road_roller.glb", "fleet"),
    ("bauwagen", "roadwork_machinery/export/bauwagen.glb", "fleet"),
    ("pallet_jack", "roadwork_machinery/export/pallet_jack.glb", "fleet"),
    # 7 Articulated European Humans
    ("human_male_jacket", "humans_european/export/human_male_jacket.glb", "human"),
    ("human_male_casual", "humans_european/export/human_male_casual.glb", "human"),
    ("human_female_coat", "humans_european/export/human_female_coat.glb", "human"),
    ("human_female_dress", "humans_european/export/human_female_dress.glb", "human"),
    ("human_senior_coat", "humans_european/export/human_senior_coat.glb", "human"),
    ("human_child_hoodie", "humans_european/export/human_child_hoodie.glb", "human"),
    ("human_worker_hivis", "humans_european/export/human_worker_hivis.glb", "human"),
    # Single-LOD Assets
    ("umbrella_3d", "humans_european/export/umbrella_3d.glb", "single"),
    ("cutaway_manual", "drivetrain_cutaways/export/cutaway_manual.glb", "single"),
    ("cutaway_auto", "drivetrain_cutaways/export/cutaway_auto.glb", "single"),
]

ALIASES = {
    "golf4": "golf4v",
    "a4": "a4avant",
    "e39": "e39t",
    "astrag": "astragc",
    "omegabc": "omegab",
    "minibus_sprinter": "t4",
}

STUDIO_NAME_PATTERNS = (
    "studio", "backdrop", "cyclorama", "groundplane", "ground_plane",
    "shadowcatcher", "floor_plane", "turntable", "stage", "sweep",
)

PIVOT_PREFIXES = (
    "door_", "hood", "trunk", "tailgate", "reardoor", "landinglegs",
    "wheel_", "steeringwheel", "navscreen", "pantograph", "turret",
    "boom", "innerboom", "outerboom", "trolley", "anemometer",
    "outrigger", "jack_", "mast", "forks", "propeller", "flap_",
    "aileron_", "elevator", "rudder", "lightbar", "bluebeacon",
    "stopsign", "pelvis", "torso", "head", "upperarm_", "forearm_",
    "thigh_", "shin_", "foot_", "umbrellapivot", "crankshaft",
    "camshaft", "piston_", "rod_", "glow_", "flywheel", "clutch",
    "pressureplate", "throwout", "inputshaft", "layshaft", "outputshaft",
    "synchro_", "torqueconverter", "planetary_", "drum_", "articulation",
    "tiller", "arm", "bucket",
)

INTERIOR_STRIP_PATTERNS = (
    "abs_", "ac_", "accessory_", "airfilter", "airintake", "alternator",
    "aux_electric", "battery", "engine", "piston", "crank", "camshaft",
    "cylinder", "exhaust", "muffler", "catalytic", "suspension", "wishbone",
    "spring", "shock", "strut", "brake_pad", "brakepipe", "caliper", "pedal",
    "floor_mat", "carpet", "headliner", "seat_rail", "glovebox", "ash_tray",
    "radio", "speaker", "wiring", "hose", "radiator", "intercooler", "turbo",
    "gearbox", "clutch", "flywheel", "driveshaft", "differential", "axle_shaft",
    "fuel_tank", "underbody", "subframe", "steering_rack", "door_card",
    "armrest", "console", "shifter", "handbrake", "sunvisor", "dome_light",
    "spare_wheel", "trunk_floor", "toolkit", "stretcher", "cabinet", "oxygen",
    "defib", "scba", "pump_", "manifold", "storz", "coolant", "oil_", "ecu",
    "wiper_motor", "intake", "injector", "timing", "belt", "pulley",
)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--worker", default="", help="Worker slice <idx>/<total>, e.g. 0/4")
    p.add_argument("--only", default="", help="Comma-separated asset IDs to export")
    p.add_argument("--merge-manifest", action="store_true", help="Merge partial manifests + create aliases")
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_source(src_path):
    clear_scene()
    if src_path.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=src_path)
    elif src_path.endswith(".glb") or src_path.endswith(".gltf"):
        bpy.ops.import_scene.gltf(filepath=src_path)
    else:
        raise ValueError(f"Unsupported source: {src_path}")


def is_pivot_obj(obj):
    if obj is None:
        return False
    lo = obj.name.lower()
    if obj.type == "EMPTY":
        return True
    if lo == "navscreen" or "navscreen" in lo or "nav_screen" in lo or "mfd_screen" in lo:
        return True
    return any(lo.startswith(p) for p in PIVOT_PREFIXES)


def world_bbox_of_obj(obj):
    if obj.type != "MESH" or not obj.data or not obj.data.vertices:
        return None
    deps = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(deps)
    pts = [eo.matrix_world @ Vector(c) for c in eo.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def strip_studio_and_non_render(category):
    to_remove = []
    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER"):
            to_remove.append(obj)
            continue
        lname = obj.name.lower()
        if any(pat in lname for pat in STUDIO_NAME_PATTERNS):
            to_remove.append(obj)
            continue
        if obj.type == "MESH":
            if lname in ("floor", "plane", "ground", "backdrop") or lname.startswith("studio_"):
                to_remove.append(obj)
                continue
            bb = world_bbox_of_obj(obj)
            if bb:
                span_x = bb[3] - bb[0]
                span_y = bb[4] - bb[1]
                span_z = bb[5] - bb[2]
                max_span = 70.0 if category == "fleet" else 14.0
                if (span_x > max_span or span_y > max_span) and span_z < 0.25:
                    to_remove.append(obj)
                    continue
        if (obj.hide_render or obj.hide_viewport) and obj.type == "MESH":
            to_remove.append(obj)
    for obj in to_remove:
        try:
            bpy.data.objects.remove(obj, do_unlink=True)
        except Exception:
            pass


def normalize_car_paint():
    for m in bpy.data.materials:
        if m.name.lower() == "paint":
            return
    best_mat = None
    best_score = -1.0
    exclude_words = (
        "glass", "window", "chrome", "rubber", "tire", "tyre", "wheel", "rim", "brake",
        "interior", "seat", "carpet", "dash", "trim", "plastic", "grille", "grill",
        "lamp", "light", "lens", "mirror", "plate", "badge", "logo", "emblem", "decal",
        "text", "stripe", "unpainted", "black", "dark", "steel", "alu", "metal", "wood",
        "leather", "fabric", "engine", "exhaust", "caliper", "disc",
    )
    usage = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.data:
            continue
        poly_cnt = len(obj.data.polygons)
        for slot in obj.material_slots:
            if slot.material:
                usage[slot.material] = usage.get(slot.material, 0) + poly_cnt

    for mat, cnt in usage.items():
        lo = mat.name.lower()
        if any(w in lo for w in exclude_words) and "paint" not in lo and "body" not in lo:
            continue
        score = float(cnt)
        if "paint" in lo or "carpaint" in lo or "body_paint" in lo or "lacquer" in lo or "clearcoat" in lo:
            score += 1e6
        elif "body" in lo or "exterior" in lo or "white" in lo or "silver" in lo or "blue" in lo or "red" in lo:
            score += 2e5
        if score > best_score:
            best_score = score
            best_mat = mat

    if best_mat is not None and best_score > 0:
        best_mat.name = "Paint"


def total_triangles():
    deps = bpy.context.evaluated_depsgraph_get()
    tris = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        eo = obj.evaluated_get(deps)
        mesh = eo.to_mesh()
        mesh.calc_loop_triangles()
        tris += len(mesh.loop_triangles)
        eo.to_mesh_clear()
    return tris


def scene_bounds():
    deps = bpy.context.evaluated_depsgraph_get()
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    found = False
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.data or not obj.data.vertices:
            continue
        eo = obj.evaluated_get(deps)
        for c in eo.bound_box:
            p = eo.matrix_world @ Vector(c)
            lo[0] = min(lo[0], p.x); lo[1] = min(lo[1], p.y); lo[2] = min(lo[2], p.z)
            hi[0] = max(hi[0], p.x); hi[1] = max(hi[1], p.y); hi[2] = max(hi[2], p.z)
            found = True
    return lo + hi if found else [0, 0, 0, 0, 0, 0]


def apply_all_modifiers_on_meshes():
    """Convert modifiers to real geometry cleanly before joining (single depsgraph eval!)."""
    mod_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.modifiers]
    if not mod_objs:
        return
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in mod_objs:
        try:
            eo = obj.evaluated_get(deps)
            new_mesh = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=deps)
            old_mesh = obj.data
            obj.modifiers.clear()
            obj.data = new_mesh
            if old_mesh.users == 0:
                bpy.data.meshes.remove(old_mesh)
        except Exception:
            pass


def join_mesh_list(meshes, target_name=None):
    """Join a list of Blender MESH objects cleanly in O(N) via pure bmesh merge (no slow ops.join!)."""
    import bmesh
    from mathutils import Matrix

    valid = [o for o in meshes if o and o.name in bpy.data.objects and o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    if len(valid) <= 1:
        return valid[0] if valid else None

    active = valid[0]
    inv_active = active.matrix_world.inverted_safe()

    # Build unified material table across all meshes in the group
    mat_list = []
    mat_idx_map = {}
    for o in valid:
        for slot in o.material_slots:
            m = slot.material
            if m and m not in mat_idx_map:
                mat_idx_map[m] = len(mat_list)
                mat_list.append(m)

    bm = bmesh.new()
    for o in valid:
        me = o.data
        rel = inv_active @ o.matrix_world
        local_to_global = []
        for slot in o.material_slots:
            m = slot.material
            local_to_global.append(mat_idx_map.get(m, 0) if m else 0)
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(rel)
        if local_to_global:
            for f in tmp.faces:
                if 0 <= f.material_index < len(local_to_global):
                    f.material_index = local_to_global[f.material_index]
        tmp_me = bpy.data.meshes.new("_tmp_merge")
        tmp.to_mesh(tmp_me)
        tmp.free()
        bm.from_mesh(tmp_me)
        bpy.data.meshes.remove(tmp_me)

    if target_name == "LOD2_Silhouette":
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.006)
    new_me = bpy.data.meshes.new(target_name or active.name)
    for m in mat_list:
        new_me.materials.append(m)
    bm.to_mesh(new_me)
    bm.free()

    old_me = active.data
    active.data = new_me
    if target_name:
        active.name = target_name
    if old_me and old_me.users == 0:
        bpy.data.meshes.remove(old_me)

    for o in valid[1:]:
        old = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if old and old.users == 0:
            bpy.data.meshes.remove(old)
    return active


def join_static_by_parent(category):
    """
    Join non-pivot sibling mesh children that share the same parent object!
    Preserves ALL named pivots (doors, wheels, booms, human limbs, cutaway gears, NavScreen)
    while reducing draw calls from 500+ down to ~10-20!
    """
    if category == "single":
        return
    apply_all_modifiers_on_meshes()
    groups = {}
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or not obj.data or len(obj.data.polygons) == 0:
            continue
        # Never merge a mesh that IS a pivot or has children of its own
        if obj.children or is_pivot_obj(obj):
            continue
        parent_key = obj.parent.name if obj.parent else "__ROOT__"
        groups.setdefault(parent_key, []).append(obj)

    for parent_key, meshes in groups.items():
        if len(meshes) > 1:
            join_mesh_list(meshes, target_name=f"Merged_{parent_key}")


def collapse_all_to_single_mesh():
    """For LOD2 far silhouettes (cars/fleet/emergency): collapse entire static exterior into 1 mesh!"""
    apply_all_modifiers_on_meshes()
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    if not meshes:
        return
    # Clear parent keeping world transform so all parts sit at their exact world positions
    for o in meshes:
        mat = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mat
    merged = join_mesh_list(meshes, target_name="LOD2_Silhouette")
    # Remove unused empty pivots
    for o in list(bpy.data.objects):
        if o != merged:
            try:
                bpy.data.objects.remove(o, do_unlink=True)
            except Exception:
                pass


def strip_interior_for_distant_lod(lod_idx, category):
    if category in ("human", "single"):
        return
    to_remove = []
    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            continue
        lname = obj.name.lower()
        if any(p in lname for p in INTERIOR_STRIP_PATTERNS):
            to_remove.append(obj)
            continue
        if lod_idx >= 2:
            bb = world_bbox_of_obj(obj)
            if bb:
                diag = math.sqrt((bb[3] - bb[0]) ** 2 + (bb[4] - bb[1]) ** 2 + (bb[5] - bb[2]) ** 2)
                if diag < 0.10:
                    to_remove.append(obj)
    for obj in to_remove:
        try:
            bpy.data.objects.remove(obj, do_unlink=True)
        except Exception:
            pass


def strip_textures(keep_base_color_only=False, strip_all=False):
    for mat in bpy.data.materials:
        nt = getattr(mat, "node_tree", None)
        if not nt:
            continue
        for link in list(nt.links):
            if link.from_node.type == "TEX_IMAGE":
                if strip_all or (keep_base_color_only and link.to_socket.name != "Base Color"):
                    nt.links.remove(link)


def resize_images(max_dim):
    for img in list(bpy.data.images):
        if img.source not in ("FILE", "GENERATED") or img.size[0] == 0 or img.size[1] == 0:
            continue
        w, h = img.size[0], img.size[1]
        if max(w, h) <= max_dim:
            continue
        scale = max_dim / float(max(w, h))
        nw = max(32, int(round(w * scale)))
        nh = max(32, int(round(h * scale)))
        try:
            img.scale(nw, nh)
            img.pack()
        except Exception:
            pass


def apply_decimate(target_tris, min_polys=16):
    cur = total_triangles()
    if cur <= target_tris or cur <= 0:
        return
    ratio = max(0.01, min(0.95, float(target_tris) / float(cur)))
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or not obj.data:
            continue
        if len(obj.data.polygons) < min_polys:
            continue
        mod = obj.modifiers.new(name="GameLOD_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.012, ratio)
        mod.use_collapse_triangulate = True


def export_glb(filepath, image_format="JPEG", jpeg_quality=80, export_texcoords=True):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    kwargs = dict(
        filepath=filepath,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_texcoords=export_texcoords,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format=image_format,
        export_image_quality=jpeg_quality,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )
    valid = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    filtered = {k: v for k, v in kwargs.items() if k in valid}
    bpy.ops.export_scene.gltf(**filtered)


def collect_pivots():
    names = [obj.name for obj in bpy.data.objects if is_pivot_obj(obj)]
    return sorted(set(names))


def process_asset(asset_id, rel_src, category):
    src_path = os.path.join(MODELS_DIR, rel_src)
    if not os.path.exists(src_path):
        print(f"[SKIP] Missing source for {asset_id}: {src_path}")
        return None

    info = {"id": asset_id, "category": category, "source": rel_src, "lods": {}}

    if category == "single":
        load_source(src_path)
        strip_studio_and_non_render(category)
        resize_images(1024)
        out_path = os.path.join(OUT_DIR, f"{asset_id}.glb")
        export_glb(out_path, image_format="AUTO", jpeg_quality=85)
        info["pivots"] = collect_pivots()
        info["bounds"] = [round(v, 3) for v in scene_bounds()]
        info["lods"]["0"] = {
            "file": f"{asset_id}.glb",
            "bytes": os.path.getsize(out_path),
            "tris": total_triangles(),
        }
        print(f"[OK] {asset_id}.glb ({info['lods']['0']['bytes']//1024} KB, {info['lods']['0']['tris']} tris)")
        return info

    lod_targets = {
        "car":       [(0, 52000, 1024, "JPEG", 82), (1, 11000, 256, "JPEG", 74), (2, 2600, 128, "JPEG", 68)],
        "emergency": [(0, 60000, 1024, "JPEG", 84), (1, 13000, 384, "JPEG", 76), (2, 3000, 256, "JPEG", 70)],
        "fleet":     [(0, 58000, 1024, "JPEG", 82), (1, 12000, 256, "JPEG", 74), (2, 2800, 128, "JPEG", 68)],
        "human":     [(0, 15000,  512, "JPEG", 84), (1,  5000, 256, "JPEG", 76), (2, 1600, 128, "JPEG", 68)],
    }[category]

    for lod_idx, tri_cap, img_max, img_fmt, jpg_q in lod_targets:
        load_source(src_path)
        strip_studio_and_non_render(category)
        if category == "car":
            normalize_car_paint()
        if lod_idx == 0:
            info["pivots"] = collect_pivots()
            info["bounds"] = [round(v, 3) for v in scene_bounds()]
        if lod_idx >= 1:
            strip_interior_for_distant_lod(lod_idx, category)
        if lod_idx == 1:
            strip_textures(keep_base_color_only=(category == "emergency"), strip_all=(category == "car"))
            join_static_by_parent(category)
        elif lod_idx == 2:
            strip_textures(keep_base_color_only=(category == "emergency"), strip_all=(category != "emergency"))
            if category == "human":
                join_static_by_parent(category)
            else:
                collapse_all_to_single_mesh()
        else:
            join_static_by_parent(category)

        resize_images(img_max)
        apply_decimate(tri_cap)
        fname = f"{asset_id}_lod{lod_idx}.glb"
        out_path = os.path.join(OUT_DIR, fname)
        keep_uv = not (lod_idx == 2 and category != "emergency")
        export_glb(out_path, image_format=img_fmt, jpeg_quality=jpg_q, export_texcoords=keep_uv)
        sz = os.path.getsize(out_path)
        tr = total_triangles()
        info["lods"][str(lod_idx)] = {"file": fname, "bytes": sz, "tris": tr}
        print(f"[OK] {fname} ({sz//1024} KB, ~{tr} tris)")

    return info


def merge_manifests_and_aliases():
    os.makedirs(OUT_DIR, exist_ok=True)
    merged = {}
    for fn in sorted(os.listdir(OUT_DIR)):
        if fn.startswith(".part_") and fn.endswith(".json"):
            p = os.path.join(OUT_DIR, fn)
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged.update(data)
            os.remove(p)

    for alias_id, target_id in ALIASES.items():
        if target_id not in merged:
            continue
        entry = json.loads(json.dumps(merged[target_id]))
        entry["id"] = alias_id
        entry["aliasOf"] = target_id
        for lod_k, lod_info in entry["lods"].items():
            src_f = os.path.join(OUT_DIR, lod_info["file"])
            dst_name = f"{alias_id}_lod{lod_k}.glb"
            dst_f = os.path.join(OUT_DIR, dst_name)
            if os.path.exists(src_f):
                shutil.copy2(src_f, dst_f)
                lod_info["file"] = dst_name
        merged[alias_id] = entry

    total_bytes = sum(
        lod["bytes"]
        for item in merged.values()
        for lod in item["lods"].values()
    )
    manifest = {
        "version": "2.7.0",
        "assetCount": len(merged),
        "totalBytes": total_bytes,
        "assets": merged,
    }
    mpath = os.path.join(OUT_DIR, "manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    print(f"[MANIFEST] Wrote {mpath}: {len(merged)} assets, {total_bytes / (1024*1024):.1f} MB total")


def main():
    args = parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    if args.merge_manifest:
        merge_manifests_and_aliases()
        return

    selected = list(ASSETS)
    if args.only:
        want = {x.strip() for x in args.only.split(",") if x.strip()}
        selected = [a for a in selected if a[0] in want]

    part_tag = "all"
    if args.worker:
        idx_s, tot_s = args.worker.split("/")
        idx, tot = int(idx_s), int(tot_s)
        selected = [a for i, a in enumerate(selected) if i % tot == idx]
        part_tag = f"w{idx}"

    results = {}
    for asset_id, rel_src, category in selected:
        try:
            res = process_asset(asset_id, rel_src, category)
            if res:
                results[asset_id] = res
        except Exception as exc:
            print(f"[ERROR] {asset_id}: {exc}")
            traceback.print_exc()

    part_path = os.path.join(OUT_DIR, f".part_{part_tag}.json")
    with open(part_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"[DONE] Worker {part_tag}: exported {len(results)}/{len(selected)} assets")


if __name__ == "__main__":
    main()
