#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Visual QA Renderer for Baunatal Main Corridors & Inner Courtyards.
Mounts deployed GLB sectors onto the exact live FSB terrain & asphalt road mesh
and renders 3 crisp EEVEE QHD verification views into:
  /home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_corridors_courtyards_qa/

Shots:
  1. 01_day_main_corridor_streetview.png  (Kasseler Strasse main arterial + corner shops + roofs)
  2. 02_day_innenhof_garages_parking.png  (Rudolf-Diesel West / Nikolaus-Otto-Ring Innenhof + garages + parking)
  3. 03_dusk_night_tha7_lighting.png      (Altenritter S / Am Erlenbach dusk/night glass-only THA-7 + dark garages/spandrels)

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python render_qa_previews.py -- 1
"""

import gc
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

BAU_V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
if BAU_V300_DIR not in sys.path:
    sys.path.insert(0, BAU_V300_DIR)

from baunatal_core_fsb_utils import FSB_CACHE, FSBSurfaceSampler, _decode_section, _read_fsb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SECTORS_JSON = os.path.join(BASE_DIR, "sectors_data.json")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
THA7_MASK_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de_mask.png"
QA_OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_corridors_courtyards_qa"

os.makedirs(QA_OUT_DIR, exist_ok=True)


def setup_eevee_scene(mode="day", sun_rot=(44, 0, 128), sun_energy=4.8, exposure=-0.12, samples=10):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    scene = bpy.context.scene
    engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    for attr, val in {
        "taa_render_samples": samples,
        "use_raytracing": False,
        "use_shadows": True,
        "shadow_pool_size": "128",
        "shadow_resolution_scale": 0.5,
        "volumetric_tile_size": "16",
        "use_volumetric_shadows": False,
        "use_gtao": False,
        "use_ssr": False,
        "use_bloom": False,
    }.items():
        if hasattr(scene.eevee, attr):
            try:
                setattr(scene.eevee, attr, val)
            except Exception:
                pass

    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = exposure

    world = bpy.data.worlds.new("QAWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if mode == "dusk":
        bg.inputs["Color"].default_value = (0.045, 0.068, 0.145, 1.0)
        bg.inputs["Strength"].default_value = 0.42
    else:
        bg.inputs["Color"].default_value = (0.38, 0.58, 0.86, 1.0)
        bg.inputs["Strength"].default_value = 1.12
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", type="SUN")
    sun.energy = sun_energy
    sun.color = (0.55, 0.68, 1.0) if mode == "dusk" else (1.0, 0.96, 0.88)
    sun.angle = math.radians(2.2)
    sobj = bpy.data.objects.new("Sun", sun)
    sobj.rotation_euler = tuple(math.radians(a) for a in sun_rot)
    scene.collection.objects.link(sobj)
    return scene


def make_simple_mat(name, rgba, rough=0.88):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    return m


def build_live_fsb_context(tiles, ax, az, ay, roi_x0, roi_x1, roi_z0, roi_z1):
    """Builds exact live FSB terrain heightfield + asphalt roads + sidewalks + road markings in Blender local coords."""
    # 1. Smooth FSB terrain grid mesh
    sampler = FSBSurfaceSampler(tiles, ax, az, roi=(roi_x0, roi_x1, roi_z0, roi_z1), cell_size=4.0)
    bm_t = bmesh.new()
    step = 4.0
    nx = int((roi_x1 - roi_x0) / step) + 1
    nz = int((roi_z1 - roi_z0) / step) + 1
    verts = [[None] * nx for _ in range(nz)]
    for j in range(nz):
        wz = roi_z0 + j * step
        for i in range(nx):
            wx = roi_x0 + i * step
            wy = sampler.hgt_at(wx, wz)
            verts[j][i] = bm_t.verts.new((wx - ax, -(wz - az), (wy - ay) - 0.04))
    for j in range(nz - 1):
        for i in range(nx - 1):
            bm_t.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    tm = bpy.data.meshes.new("FSB_Terrain")
    bm_t.to_mesh(tm)
    bm_t.free()
    tobj = bpy.data.objects.new("FSB_Terrain", tm)
    tobj.data.materials.append(make_simple_mat("FSB_GrassLawn", (0.14, 0.22, 0.09, 1.0), 0.92))
    bpy.context.collection.objects.link(tobj)

    # 2. Live FSB ground_pos roads (mat==0), sidewalks (mat==2), plazas/parking (other)
    m_asph = make_simple_mat("FSB_RoadAsphalt", (0.095, 0.098, 0.105, 1.0), 0.84)
    m_side = make_simple_mat("FSB_Sidewalk", (0.34, 0.34, 0.33, 1.0), 0.86)
    m_pave = make_simple_mat("FSB_OtherGround", (0.24, 0.24, 0.23, 1.0), 0.88)
    m_mark = make_simple_mat("FSB_RoadMark", (0.86, 0.86, 0.84, 1.0), 0.72)

    bm_g = bmesh.new()
    for ix, iz in tiles:
        p = os.path.join(FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = _read_fsb(p)
        secs = hdr["sections"]
        gp = _decode_section(payload, secs["ground_pos"]).astype(np.float64).reshape(-1, 3)
        gi = _decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga = _decode_section(payload, secs["ground_a8"])
        gpos = np.column_stack([hdr["cx"] + gp[:, 0] * 0.02, float(hdr["yBase"]) + gp[:, 1] * 0.01, hdr["cz"] + gp[:, 2] * 0.02])
        gtris = gpos[gi]
        gmats = ga[gi[:, 0]]
        cen = gtris.mean(axis=1)
        inb = (cen[:, 0] >= roi_x0) & (cen[:, 0] <= roi_x1) & (cen[:, 2] >= roi_z0) & (cen[:, 2] <= roi_z1)
        for tri, code in zip(gtris[inb], gmats[inb]):
            c = int(code)
            mi = 0 if c == 0 else (1 if c == 2 else 2)
            dz = 0.025 if c == 0 else 0.015
            vs = [bm_g.verts.new((float(v[0]) - ax, -(float(v[2]) - az), (float(v[1]) - ay) + dz)) for v in tri]
            try:
                f = bm_g.faces.new(vs)
                f.material_index = mi
            except ValueError:
                pass

        # Road markings
        if "mark_pos" in secs and "mark_idx" in secs:
            mp = _decode_section(payload, secs["mark_pos"]).astype(np.float64).reshape(-1, 3)
            mi_arr = _decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            if len(mi_arr) > 0:
                mpos = np.column_stack([hdr["cx"] + mp[:, 0] * 0.02, float(hdr["yBase"]) + mp[:, 1] * 0.01, hdr["cz"] + mp[:, 2] * 0.02])
                mtris = mpos[mi_arr]
                mcen = mtris.mean(axis=1)
                mm = (mcen[:, 0] >= roi_x0) & (mcen[:, 0] <= roi_x1) & (mcen[:, 2] >= roi_z0) & (mcen[:, 2] <= roi_z1)
                for tri in mtris[mm]:
                    vs = [bm_g.verts.new((float(v[0]) - ax, -(float(v[2]) - az), (float(v[1]) - ay) + 0.055)) for v in tri]
                    try:
                        f = bm_g.faces.new(vs)
                        f.material_index = 3
                    except ValueError:
                        pass

    gm = bpy.data.meshes.new("FSB_Roads")
    bm_g.to_mesh(gm)
    bm_g.free()
    gobj = bpy.data.objects.new("FSB_Roads", gm)
    for m in (m_asph, m_side, m_pave, m_mark):
        gobj.data.materials.append(m)
    bpy.context.collection.objects.link(gobj)
    return sampler


def import_sector_glb(glb_path, dx=0.0, dy=0.0, dz=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]
    for o in added:
        if o.parent is None:
            o.location.x += dx
            o.location.y += dy
            o.location.z += dz
    return added


def enable_dusk_tha7_glass_only_lighting():
    """
    Reproduces DriveSim C++ LandmarkRenderer's exact pixel-level glass-only night shader:
    - Applies warm golden-amber interior emission ONLY on `THA7WindowAtlasDE` masked strictly
      by `window_atlas_de_mask.png` (glass panes = lit, PVC frames/walls = 0).
    - Keeps `GarageDoorSteelDE`, `SpandrelPanelDE`, walls, and roofs strictly 0.0 emissive!
    """
    mask_img = bpy.data.images.load(THA7_MASK_PATH, check_existing=True)
    mask_img.colorspace_settings.name = "Non-Color"

    lit_count = 0
    for mat in bpy.data.materials:
        if "THA7WindowAtlasDE" not in mat.name or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
                break
        if bsdf is None:
            continue
        tex_m = nt.nodes.new("ShaderNodeTexImage")
        tex_m.image = mask_img
        # Warm interior golden-amber glow modulated strictly by pixel-exact glass mask!
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (1.0, 0.78, 0.42, 1.0)
        nt.links.new(tex_m.outputs["Color"], mix.inputs[6])
        if "Emission Color" in bsdf.inputs:
            nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            # Multiply mask scalar by 3.6 so frames stay strictly 0.000 and glass panes glow warmly!
            math_n = nt.nodes.new("ShaderNodeMath")
            math_n.operation = "MULTIPLY"
            math_n.inputs[1].default_value = 3.8
            nt.links.new(tex_m.outputs["Color"], math_n.inputs[0])
            nt.links.new(math_n.outputs["Value"], bsdf.inputs["Emission Strength"])
        lit_count += 1
    print(f"  [DUSK] Enabled pixel-exact glass-only THA-7 night glow on {lit_count} THA7WindowAtlasDE material(s)")


def place_camera(scene, cam_loc, target_loc, lens=32.0):
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = 1200.0
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    cam_obj.location = Vector(cam_loc)
    direction = Vector(target_loc) - Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def add_street_lamp_light(scene, loc, energy=260.0):
    ld = bpy.data.lights.new("StreetLamp", type="POINT")
    ld.energy = energy
    ld.color = (1.0, 0.84, 0.58)
    ld.shadow_soft_size = 0.65
    lo = bpy.data.objects.new("StreetLamp", ld)
    lo.location = Vector(loc)
    scene.collection.objects.link(lo)


def render_shot(shot_num, sectors_by_id):
    if shot_num == 1:
        # SHOT 1: Daytime Main Corridor Street View along Kasseler Strasse (Grossenritte)
        sec = sectors_by_id["baunatal_kasseler_str_courtyards"]
        ax, az = sec["anchor"]
        tiles = [tuple(t) for t in sec["tiles"]]
        scene = setup_eevee_scene("day", sun_rot=(42, 0, 142), sun_energy=4.8, exposure=-0.10, samples=10)
        sampler = build_live_fsb_context(tiles, ax, az, sec["anchor_y"], ax - 170, ax + 190, az - 130, az + 120)
        import_sector_glb(os.path.join(GAME_LANDMARKS_DIR, "baunatal_kasseler_str_courtyards.glb"))

        # Camera perched at eye-level/low-dashcam right above Kasseler Strasse looking East along both frontages!
        cam_wx, cam_wz = -674.0, 557.0
        tgt_wx, tgt_wz = -575.0, 576.0
        cam_y = sampler.surface_y(cam_wx, cam_wz, "road") + 2.8
        tgt_y = sampler.surface_y(tgt_wx, tgt_wz, "road") + 4.8
        place_camera(scene, (cam_wx - ax, -(cam_wz - az), cam_y - sampler.anc_y), (tgt_wx - ax, -(tgt_wz - az), tgt_y - sampler.anc_y), lens=30.0)
        out_p = os.path.join(QA_OUT_DIR, "01_day_main_corridor_streetview.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"  [RENDER] Saved {out_p}", flush=True)

    elif shot_num == 2:
        # SHOT 2: Daytime Residential Innenhof (Garages + Paved Aprons + Interlocking Paver Parking + Wheel Stops)
        sec = sectors_by_id["baunatal_rudolf_diesel_west_courtyards"]
        ax, az = sec["anchor"]
        tiles = [tuple(t) for t in sec["tiles"]]
        scene = setup_eevee_scene("day", sun_rot=(46, 0, 218), sun_energy=4.8, exposure=-0.12, samples=10)
        sampler = build_live_fsb_context(tiles, ax, az, sec["anchor_y"], ax - 130, ax + 120, -210, 120)
        import_sector_glb(os.path.join(GAME_LANDMARKS_DIR, "baunatal_rudolf_diesel_west_courtyards.glb"))

        # Unobstructed courtyard camera framing the 5-bay garage row + paved apron + interlocking-paver parking bays + wheel stops + waste bins + benches!
        cam_wx, cam_wz = 403.5, -101.8
        tgt_wx, tgt_wz = 428.0, -116.5
        cam_y = sampler.surface_y(cam_wx, cam_wz) + 4.2
        tgt_y = sampler.surface_y(tgt_wx, tgt_wz) + 1.8
        place_camera(scene, (cam_wx - ax, -(cam_wz - az), cam_y - sampler.anc_y), (tgt_wx - ax, -(tgt_wz - az), tgt_y - sampler.anc_y), lens=26.0)
        out_p = os.path.join(QA_OUT_DIR, "02_day_innenhof_garages_parking.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"  [RENDER] Saved {out_p}", flush=True)

    elif shot_num == 3:
        # SHOT 3: Dusk/Night THA-7 Glass-Only Window Lighting + Dark Opaque Garages & Stairwell Spandrels!
        sec = sectors_by_id["baunatal_altenritter_erlenbach_courtyards"]
        ax, az = sec["anchor"]
        tiles = [tuple(t) for t in sec["tiles"]]
        scene = setup_eevee_scene("dusk", sun_rot=(76, 0, 248), sun_energy=0.35, exposure=0.25, samples=12)
        sampler = build_live_fsb_context(tiles, ax, az, sec["anchor_y"], 760, 1140, -640, -430)
        import_sector_glb(os.path.join(GAME_LANDMARKS_DIR, "baunatal_altenritter_erlenbach_courtyards.glb"))
        enable_dusk_tha7_glass_only_lighting()

        # Subtle warm streetlamp fills near courtyard driveway so dark opaque garage doors & stairwell spandrels read crisply!
        for lx, lz in [(856.0, -574.0), (885.0, -552.0), (912.0, -568.0)]:
            ly = sampler.surface_y(lx, lz) + 5.8
            add_street_lamp_light(scene, (lx - ax, -(lz - az), ly - sampler.anc_y), energy=320.0)

        # Frame BOTH foreground 4-bay/3-bay garage rows (strictly dark!) AND tall Zeilenbau slabs & Punkthaus towers (lit glass-only THA-7 + dark stairwell spandrels!)
        cam_wx, cam_wz = 838.0, -579.0
        tgt_wx, tgt_wz = 895.0, -546.0
        cam_y = sampler.surface_y(cam_wx, cam_wz) + 4.4
        tgt_y = sampler.surface_y(tgt_wx, tgt_wz) + 6.4
        place_camera(scene, (cam_wx - ax, -(cam_wz - az), cam_y - sampler.anc_y), (tgt_wx - ax, -(tgt_wz - az), tgt_y - sampler.anc_y), lens=28.0)
        out_p = os.path.join(QA_OUT_DIR, "03_dusk_night_tha7_lighting.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"  [RENDER] Saved {out_p}", flush=True)


def main():
    with open(SECTORS_JSON, "r", encoding="utf-8") as f:
        sectors = json.load(f)["sectors"]
    sectors_by_id = {s["id"]: s for s in sectors}

    shots = [1, 2, 3]
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            shots = [int(x) for x in args]
    for sh in shots:
        render_shot(sh, sectors_by_id)


if __name__ == "__main__":
    main()
