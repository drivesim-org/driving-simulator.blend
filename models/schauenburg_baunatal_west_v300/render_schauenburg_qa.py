#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Renderer for Zone A: Schauenburg v3.0.0.

Renders 3 crisp QHD previews directly from the ACTUAL deployed GLBs in
docs/game_assets/landmarks/ seated over live FSB terrain, asphalt roads,
sidewalks & road markings to:
  /home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/schauenburg_west_qa/
    1. 01_elgershausen_street_day.png      - Daytime Nordhessen main-street corridor (Fachwerk, retail plinth, roofs, live FSB road)
    2. 02_hoof_courtyard_garages_day.png   - Daytime Hoof Innenhof (4-bay Reihengarage, parking bays, bike rack, 4-bin Muellbox, stone wall, shed)
    3. 03_schauenburg_dusk_night_glass.png - Blue-hour dusk/night proving glass-only THA7WindowAtlasDE emission vs dark SpandrelPanelDE & GarageDoorSteelDE

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/schauenburg_baunatal_west_v300/render_schauenburg_qa.py
"""

import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "schauenburg_data.json")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
OUT_QA_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/schauenburg_west_qa"
os.makedirs(OUT_QA_DIR, exist_ok=True)

BAUNATAL_V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
if BAUNATAL_V300_DIR not in sys.path:
    sys.path.insert(0, BAUNATAL_V300_DIR)
import baunatal_core_fsb_utils as fsu


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_solid(name, rgb, rough=0.82, spec=0.22):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def _setup_eevee(scene, width=2560, height=1440, samples=24, exposure=-1.45):
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = exposure


def _setup_day_lighting(scene, sun_elev_deg=34.0, sun_azim_deg=215.0):
    world = bpy.data.worlds.new("DayWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        sky_enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "PREETHAM"):
            if cand in sky_enums:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elev_deg)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_azim_deg)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("SunKey", type="SUN")
    sun_d.energy = 4.6
    sun_d.color = (1.0, 0.96, 0.89)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev_deg), 0.0, math.radians(sun_azim_deg))


def _setup_dusk_night_lighting(scene):
    """Deep blue-hour dusk lighting so ONLY THA7WindowAtlasDE glass panes glow warmly."""
    world = bpy.data.worlds.new("DuskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.048, 0.072, 0.140, 1.0)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.012, 0.022, 0.058, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_d = bpy.data.lights.new("MoonKey", type="SUN")
    moon_d.energy = 0.44
    moon_d.color = (0.60, 0.74, 1.0)
    moon_o = bpy.data.objects.new("MoonKey", moon_d)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(56.0), 0.0, math.radians(220.0))


def _apply_drivesim_glass_only_night_shader():
    """
    Replicates DriveSim C++ LandmarkRenderer's glass-only night emission shader
    STRICTLY on THA7WindowAtlasDE materials:
      - Bright white PVC frames/sills -> 0.0 emission
      - Dark interior glass panes -> warm tungsten glow (~64% lit rooms)
      - SpandrelPanelDE, GarageDoorSteelDE, walls, roofs, eaves -> 0.0 emission!
    """
    applied = 0
    for mat in bpy.data.materials:
        if not (mat.name == "THA7WindowAtlasDE" or mat.name.startswith("THA7WindowAtlasDE.")):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        img_node = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if bsdf is None or img_node is None:
            continue

        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(img_node.outputs["Color"], bw.inputs["Color"])
        glass_mask = nt.nodes.new("ShaderNodeMapRange")
        glass_mask.clamp = True
        glass_mask.inputs["From Min"].default_value = 0.40
        glass_mask.inputs["From Max"].default_value = 0.24
        glass_mask.inputs["To Min"].default_value = 0.0
        glass_mask.inputs["To Max"].default_value = 1.0
        nt.links.new(bw.outputs["Val"], glass_mask.inputs["Value"])

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 0.34
        vor.inputs["Randomness"].default_value = 0.15
        nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

        sep_c = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(vor.outputs["Color"], sep_c.inputs["Color"])

        occ = nt.nodes.new("ShaderNodeMath")
        occ.operation = "GREATER_THAN"
        occ.inputs[1].default_value = 0.36
        nt.links.new(sep_c.outputs["Red"], occ.inputs[0])

        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        nt.links.new(glass_mask.outputs["Result"], m1.inputs[0])
        nt.links.new(occ.outputs["Value"], m1.inputs[1])

        m_str = nt.nodes.new("ShaderNodeMath")
        m_str.operation = "MULTIPLY"
        m_str.inputs[1].default_value = 4.6
        nt.links.new(m1.outputs["Value"], m_str.inputs[0])

        col_ramp = nt.nodes.new("ShaderNodeValToRGB")
        col_ramp.color_ramp.elements[0].position = 0.0
        col_ramp.color_ramp.elements[0].color = (1.0, 0.68, 0.30, 1.0)
        col_ramp.color_ramp.elements[1].position = 1.0
        col_ramp.color_ramp.elements[1].color = (1.0, 0.84, 0.56, 1.0)
        nt.links.new(sep_c.outputs["Green"], col_ramp.inputs["Fac"])

        nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(m_str.outputs["Value"], bsdf.inputs["Emission Strength"])
        applied += 1
    print(f"  Applied DriveSim glass-only night shader strictly to {applied} THA7WindowAtlasDE material(s).")


def _build_fsb_context(scene, tiles, anc_x, anc_z, anc_y, roi, masks):
    """Reconstructs live FSB terrain, asphalt roads, sidewalks, markings & unmasked background buildings."""
    rx0, rx1, rz0, rz1 = roi

    mat_grass = _make_solid("FSB_Grass", (0.20, 0.30, 0.14), rough=0.92, spec=0.12)
    mat_asph = _make_solid("FSB_Asphalt", (0.12, 0.13, 0.14), rough=0.84, spec=0.22)
    mat_side = _make_solid("FSB_Sidewalk", (0.42, 0.42, 0.40), rough=0.86, spec=0.18)
    mat_mark = _make_solid("FSB_RoadMark", (0.86, 0.86, 0.84), rough=0.72, spec=0.20)
    mat_bg_wall = _make_solid("FSB_BgWall", (0.68, 0.65, 0.59), rough=0.90, spec=0.14)
    mat_bg_roof = _make_solid("FSB_BgRoof", (0.42, 0.24, 0.19), rough=0.82, spec=0.20)

    def to_b(wx, wy, wz):
        return Vector((wx - anc_x, -(wz - anc_z), wy - anc_y))

    bm_t = bmesh.new()
    for ix, iz in tiles:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        size = float(hdr.get("size", 500.0))
        ng = int(hdr.get("terrainN", 101))
        step = size / (ng - 1)
        tmin = float(hdr.get("terrainMin", hdr["yBase"]))
        tscale = float(hdr.get("terrainScale", 0.04))
        hgt = (tmin + fsu._decode_section(payload, secs["hgt"]).astype(np.float64) * tscale).reshape(ng, ng)
        tx0, tz0 = tcx - size * 0.5, tcz - size * 0.5
        i0 = max(0, int(math.floor((rx0 - tx0) / step)) - 1)
        i1 = min(ng - 1, int(math.ceil((rx1 - tx0) / step)) + 1)
        j0 = max(0, int(math.floor((rz0 - tz0) / step)) - 1)
        j1 = min(ng - 1, int(math.ceil((rz1 - tz0) / step)) + 1)
        if i1 <= i0 or j1 <= j0:
            continue
        vgrid = {}
        for j in range(j0, j1 + 1):
            wz = tz0 + j * step
            for i in range(i0, i1 + 1):
                wx = tx0 + i * step
                vgrid[(i, j)] = bm_t.verts.new(to_b(wx, float(hgt[j, i]) - 0.04, wz))
        for j in range(j0, j1):
            for i in range(i0, i1):
                try:
                    bm_t.faces.new((vgrid[(i, j)], vgrid[(i + 1, j)], vgrid[(i + 1, j + 1)], vgrid[(i, j + 1)]))
                except ValueError:
                    pass
    mt = bpy.data.meshes.new("FSB_Terrain")
    bm_t.to_mesh(mt)
    bm_t.free()
    mt.materials.append(mat_grass)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Terrain", mt))

    bm_r = bmesh.new()
    bm_bg = bmesh.new()
    road_mats = [mat_asph, mat_side, mat_mark]

    def in_masks(wx, wz):
        for m in masks:
            if m["minX"] <= wx <= m["maxX"] and m["minZ"] <= wz <= m["maxZ"]:
                return True
        return False

    for ix, iz in tiles:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])

        if "ground_pos" in secs and "ground_idx" in secs:
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga = fsu._decode_section(payload, secs["ground_a8"])
            pos = np.column_stack([tcx + gp[:, 0] * 0.02, yb + gp[:, 1] * 0.01 + 0.015, tcz + gp[:, 2] * 0.02])
            tris = pos[gi]
            cen = tris.mean(axis=1)
            sel = (cen[:, 0] >= rx0) & (cen[:, 0] <= rx1) & (cen[:, 2] >= rz0) & (cen[:, 2] <= rz1)
            for tri, c_code in zip(tris[sel], ga[gi[sel, 0]]):
                code = int(c_code)
                if code not in (0, 2):
                    continue
                mi = 0 if code == 0 else 1
                vs = [bm_r.verts.new(to_b(float(tri[k, 0]), float(tri[k, 1]), float(tri[k, 2]))) for k in range(3)]
                try:
                    f = bm_r.faces.new(vs)
                    f.material_index = mi
                except ValueError:
                    pass

        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            if len(mi_arr) > 0:
                mpos = np.column_stack([tcx + mp[:, 0] * 0.02, yb + mp[:, 1] * 0.01 + 0.04, tcz + mp[:, 2] * 0.02])
                mtris = mpos[mi_arr]
                mcen = mtris.mean(axis=1)
                sel = (mcen[:, 0] >= rx0) & (mcen[:, 0] <= rx1) & (mcen[:, 2] >= rz0) & (mcen[:, 2] <= rz1)
                for tri in mtris[sel]:
                    vs = [bm_r.verts.new(to_b(float(tri[k, 0]), float(tri[k, 1]), float(tri[k, 2]))) for k in range(3)]
                    try:
                        f = bm_r.faces.new(vs)
                        f.material_index = 2
                    except ValueError:
                        pass

        if "bldg_pos" in secs and "bldg_idx" in secs:
            bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
            bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
            if len(bi) > 0:
                bpos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
                btris = bpos[bi]
                bcen = btris.mean(axis=1)
                sel = (bcen[:, 0] >= rx0) & (bcen[:, 0] <= rx1) & (bcen[:, 2] >= rz0) & (bcen[:, 2] <= rz1)
                for tri, c in zip(btris[sel], bcen[sel]):
                    if in_masks(float(c[0]), float(c[2])):
                        continue
                    e1 = tri[1] - tri[0]
                    e2 = tri[2] - tri[0]
                    ny = abs(float(e1[2] * e2[0] - e1[0] * e2[2]))
                    nlen = math.sqrt(float((e1[1]*e2[2]-e1[2]*e2[1])**2 + ny*ny + (e1[0]*e2[1]-e1[1]*e2[0])**2))
                    is_roof = (nlen > 1e-6) and ((ny / nlen) > 0.50)
                    vs = [bm_bg.verts.new(to_b(float(tri[k, 0]), float(tri[k, 1]), float(tri[k, 2]))) for k in range(3)]
                    try:
                        f = bm_bg.faces.new(vs)
                        f.material_index = 1 if is_roof else 0
                    except ValueError:
                        pass

    mr = bpy.data.meshes.new("FSB_Roads")
    bm_r.to_mesh(mr)
    bm_r.free()
    for m in road_mats:
        mr.materials.append(m)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Roads", mr))

    mb = bpy.data.meshes.new("FSB_BgBuildings")
    bm_bg.to_mesh(mb)
    bm_bg.free()
    mb.materials.append(mat_bg_wall)
    mb.materials.append(mat_bg_roof)
    scene.collection.objects.link(bpy.data.objects.new("FSB_BgBuildings", mb))


def _place_camera(scene, cam_pos, target_pos, lens=28.0):
    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = lens
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1500.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = Vector(cam_pos)
    direction = Vector(target_pos) - Vector(cam_pos)
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o


def render_view(sec, cam_w, tgt_w, cam_dz, tgt_dz, lens, out_png, mode="day"):
    sid = sec["id"]
    glb_path = os.path.join(GAME_LANDMARKS_DIR, f"{sid}.glb")
    assert os.path.exists(glb_path), f"Missing deployed GLB: {glb_path}"

    _clear_scene()
    scene = bpy.context.scene
    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    roi = (
        min(cam_w[0], tgt_w[0]) - 160.0,
        max(cam_w[0], tgt_w[0]) + 160.0,
        min(cam_w[1], tgt_w[1]) - 160.0,
        max(cam_w[1], tgt_w[1]) + 160.0,
    )
    ts = fsu.FSBSurfaceSampler(sec["tiles"], anc_x, anc_z, roi=roi, cell_size=4.0)
    anc_y = ts.anc_y

    _build_fsb_context(scene, sec["tiles"], anc_x, anc_z, anc_y, roi, sec["masks"])
    bpy.ops.import_scene.gltf(filepath=glb_path)

    if mode == "dusk":
        _setup_eevee(scene, width=2560, height=1440, samples=28, exposure=-0.30)
        _setup_dusk_night_lighting(scene)
        _apply_drivesim_glass_only_night_shader()
    else:
        _setup_eevee(scene, width=2560, height=1440, samples=24, exposure=-1.48)
        _setup_day_lighting(scene, sun_elev_deg=34.0, sun_azim_deg=218.0)

    cy_cam = ts.surface_y(cam_w[0], cam_w[1], mode="max_ground")
    cy_tgt = ts.surface_y(tgt_w[0], tgt_w[1], mode="max_ground")
    p_cam = (cam_w[0] - anc_x, -(cam_w[1] - anc_z), (cy_cam - anc_y) + cam_dz)
    p_tgt = (tgt_w[0] - anc_x, -(tgt_w[1] - anc_z), (cy_tgt - anc_y) + tgt_dz)
    _place_camera(scene, p_cam, p_tgt, lens=lens)

    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"  Rendered QHD QA preview: {out_png} ({os.path.getsize(out_png) / 1024:.0f} KiB)")


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    by_id = {s["id"]: s for s in data["sectors"]}

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = set(argv) if argv else {"1", "2", "3"}

    # VIEW 1: Daytime Schauenburg Main-Street Corridor (Breitenbach Langenbergstrasse:
    # historic Fachwerk village houses, retail plinth, warm stucco/klinker homes, dormers & live FSB road!)
    if "1" in only:
        render_view(
            by_id["schauenburg_breitenbach_core"],
            cam_w=(-6124.2, -2947.5),
            tgt_w=(-6150.1, -2981.8),
            cam_dz=5.2,
            tgt_dz=5.0,
            lens=28.0,
            out_png=os.path.join(OUT_QA_DIR, "01_elgershausen_street_day.png"),
            mode="day",
        )

    # VIEW 2: Daytime Hoof East Corridor Innenhof + 4-Bay Reihengarage + Parking Court + Bike Rack + Muellboxen!
    if "2" in only:
        render_view(
            by_id["schauenburg_hoof_east_corridor"],
            cam_w=(-3524.9, -3106.3),
            tgt_w=(-3512.5, -3095.4),
            cam_dz=6.8,
            tgt_dz=2.0,
            lens=26.0,
            out_png=os.path.join(OUT_QA_DIR, "02_hoof_courtyard_garages_day.png"),
            mode="day",
        )

    # VIEW 3: Dusk/Night Glass-Only Illumination Proof (Breitenbach Yards: apartment_block b003 stairwell
    # with opaque dark SpandrelPanelDE bands + glowing THA7WindowAtlasDE glass + dark ribbed-steel GarageDoorSteelDE!)
    if "3" in only:
        render_view(
            by_id["schauenburg_breitenbach_yards"],
            cam_w=(-6257.3, -2714.4),
            tgt_w=(-6263.0, -2735.7),
            cam_dz=5.6,
            tgt_dz=4.5,
            lens=26.0,
            out_png=os.path.join(OUT_QA_DIR, "03_schauenburg_dusk_night_glass.png"),
            mode="dusk",
        )

    print("\nQHD VISUAL QA RENDERING COMPLETE.")


if __name__ == "__main__":
    main()
