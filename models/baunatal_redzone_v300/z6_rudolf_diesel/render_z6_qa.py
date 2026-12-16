#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mandatory QHD (2560x1440) Blender EEVEE Visual QA Renderer for Baunatal Red-Zone Z6.
Loads the ACTUAL deployed GLBs from docs/game_assets/landmarks/ seated over live FSB
terrain, roads, sidewalks, markings, tram rails, and retained neighbor GLBs.

Renders into /home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_z6_qa/:
  1. 01_z6_car_pov_gethsemane_junction.png
  2. 02_z6_car_pov_lindenhof_tram.png
  3. 03_z6_aerial_rudolf_diesel.png
  4. 04_z6_dusk_night_glass.png
  5. 05_z6_car_pov_tram_crossing_rd15.png   (bonus car POV verifying tram barriers & #11-15!)
  6. 06_z6_car_pov_tha51_59_embankment.png  (bonus car POV verifying THA #51-59 & garages!)

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/z6_rudolf_diesel/render_z6_qa.py
"""

import fcntl
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
OUT_QA_DIR = "/home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_z6_qa"
os.makedirs(OUT_QA_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

TILES = [(400, 399), (400, 400), (401, 399), (401, 400)]
REF_X, REF_Z = 540.0, 140.0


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


def _setup_eevee(scene, width=2560, height=1440, samples=20, exposure=-1.20):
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


def _setup_day_lighting(scene, sun_elev_deg=35.0, sun_azim_deg=210.0):
    world = bpy.data.worlds.new("Z6DayWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.88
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
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev_deg), 0.0, math.radians(sun_azim_deg))


def _setup_dusk_lighting(scene):
    world = bpy.data.worlds.new("Z6DuskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.045, 0.068, 0.140, 1.0)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.012, 0.022, 0.055, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_d = bpy.data.lights.new("MoonKey", type="SUN")
    moon_d.energy = 0.45
    moon_d.color = (0.60, 0.74, 1.0)
    moon_o = bpy.data.objects.new("MoonKey", moon_d)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(58.0), 0.0, math.radians(215.0))


def _apply_glass_only_night_shader():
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
        occ.inputs[1].default_value = 0.32
        nt.links.new(sep_c.outputs["Red"], occ.inputs[0])

        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        nt.links.new(glass_mask.outputs["Result"], m1.inputs[0])
        nt.links.new(occ.outputs["Value"], m1.inputs[1])

        m_str = nt.nodes.new("ShaderNodeMath")
        m_str.operation = "MULTIPLY"
        m_str.inputs[1].default_value = 4.8
        nt.links.new(m1.outputs["Value"], m_str.inputs[0])

        col_ramp = nt.nodes.new("ShaderNodeValToRGB")
        col_ramp.color_ramp.elements[0].position = 0.0
        col_ramp.color_ramp.elements[0].color = (1.0, 0.68, 0.28, 1.0)
        col_ramp.color_ramp.elements[1].position = 1.0
        col_ramp.color_ramp.elements[1].color = (1.0, 0.85, 0.56, 1.0)
        nt.links.new(sep_c.outputs["Green"], col_ramp.inputs["Fac"])

        nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(m_str.outputs["Value"], bsdf.inputs["Emission Strength"])
        applied += 1
    print(f"Applied glass-only night shader strictly to {applied} THA7WindowAtlasDE material(s)")


def _build_fsb_context(scene, ts, ref_x, ref_z, ref_y, roi, all_masks):
    rx0, rx1, rz0, rz1 = roi
    mat_grass = _make_solid("FSB_Grass", (0.20, 0.30, 0.14), rough=0.92, spec=0.12)
    mat_asph = _make_solid("FSB_Asphalt", (0.11, 0.12, 0.13), rough=0.84, spec=0.22)
    mat_side = _make_solid("FSB_Sidewalk", (0.40, 0.40, 0.38), rough=0.86, spec=0.18)
    mat_mark = _make_solid("FSB_Mark", (0.86, 0.86, 0.84), rough=0.72, spec=0.20)
    mat_rail = _make_solid("FSB_TramRail", (0.26, 0.24, 0.22), rough=0.55, spec=0.40)
    mat_bg = _make_solid("FSB_BgBldg", (0.64, 0.62, 0.58), rough=0.90, spec=0.14)

    def to_b(wx, wy, wz):
        return Vector((wx - ref_x, -(wz - ref_z), wy - ref_y))

    # 1. Terrain mesh
    bm_t = bmesh.new()
    for ix, iz in TILES:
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

    # 2. Roads, sidewalks, road markings, tram structs, and unmasked background buildings
    bm_r = bmesh.new()
    bm_bg = bmesh.new()
    road_mats = [mat_asph, mat_side, mat_mark, mat_rail]

    def in_masks(wx, wz):
        for m in all_masks:
            if m["minX"] <= wx <= m["maxX"] and m["minZ"] <= wz <= m["maxZ"]:
                return True
        return False

    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])

        # Ground (asphalt + sidewalks)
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

        # Road markings
        if "mark_pos" in secs and secs["mark_pos"]["n"] > 0:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_idx = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            mpos = np.column_stack([tcx + mp[:, 0] * 0.02, yb + mp[:, 1] * 0.01 + 0.028, tcz + mp[:, 2] * 0.02])
            mtris = mpos[mi_idx]
            mcen = mtris.mean(axis=1)
            msel = (mcen[:, 0] >= rx0) & (mcen[:, 0] <= rx1) & (mcen[:, 2] >= rz0) & (mcen[:, 2] <= rz1)
            for tri in mtris[msel]:
                vs = [bm_r.verts.new(to_b(float(tri[k, 0]), float(tri[k, 1]), float(tri[k, 2]))) for k in range(3)]
                try:
                    f = bm_r.faces.new(vs)
                    f.material_index = 2
                except ValueError:
                    pass

        # Tram tracks (struct_pos)
        if "struct_pos" in secs and secs["struct_pos"]["n"] > 0:
            sp = fsu._decode_section(payload, secs["struct_pos"]).reshape(-1, 3)
            si = fsu._decode_section(payload, secs["struct_idx"]).reshape(-1, 3)
            spos = np.column_stack([tcx + sp[:, 0] * 0.02, yb + sp[:, 1] * 0.01 + 0.02, tcz + sp[:, 2] * 0.02])
            stris = spos[si]
            scen = stris.mean(axis=1)
            ssel = (scen[:, 0] >= rx0) & (scen[:, 0] <= rx1) & (scen[:, 2] >= rz0) & (scen[:, 2] <= rz1)
            for tri in stris[ssel]:
                vs = [bm_r.verts.new(to_b(float(tri[k, 0]), float(tri[k, 1]), float(tri[k, 2]))) for k in range(3)]
                try:
                    f = bm_r.faces.new(vs)
                    f.material_index = 3
                except ValueError:
                    pass

        # Unmasked background buildings outside our GLBs
        bp = fsu._decode_section(payload, secs["bldg_pos"]).reshape(-1, 3)
        bi = fsu._decode_section(payload, secs["bldg_idx"]).reshape(-1, 3)
        bpos = np.column_stack([tcx + bp[:, 0] * 0.02, yb + bp[:, 1] * 0.01, tcz + bp[:, 2] * 0.02])
        btris = bpos[bi]
        bcen = btris.mean(axis=1)
        bsel = (bcen[:, 0] >= rx0) & (bcen[:, 0] <= rx1) & (bcen[:, 2] >= rz0) & (bcen[:, 2] <= rz1)
        for tri, c_pt in zip(btris[bsel], bcen[bsel]):
            if in_masks(float(c_pt[0]), float(c_pt[2])):
                continue
            vs = [bm_bg.verts.new(to_b(float(tri[k, 0]), float(tri[k, 1]), float(tri[k, 2]))) for k in range(3)]
            try:
                bm_bg.faces.new(vs)
            except ValueError:
                pass

    mr = bpy.data.meshes.new("FSB_Roads")
    bm_r.to_mesh(mr)
    bm_r.free()
    for m in road_mats:
        mr.materials.append(m)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Roads", mr))

    mbg = bpy.data.meshes.new("FSB_BgBuildings")
    bm_bg.to_mesh(mbg)
    bm_bg.free()
    mbg.materials.append(mat_bg)
    scene.collection.objects.link(bpy.data.objects.new("FSB_BgBuildings", mbg))


def _import_glb_at(glb_rel, wx, wz, ts, ref_x, ref_z, ref_y, yaw_deg=0.0, y_off=0.0):
    path = os.path.join(GAME_ASSETS_DIR, glb_rel)
    if not os.path.exists(path):
        print("WARN missing GLB:", path)
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    wy = ts.hgt_at(wx, wz) + y_off
    loc = Vector((wx - ref_x, -(wz - ref_z), wy - ref_y))
    for r in roots:
        r.location += loc
        if abs(yaw_deg) > 1e-4:
            r.rotation_euler[2] += math.radians(yaw_deg)


def _place_camera(scene, name, eye_xyz, tgt_xyz, lens_mm=30.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens_mm
    cd.clip_start = 0.2
    cd.clip_end = 1500.0
    co = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(co)
    co.location = eye_xyz
    direction = (tgt_xyz - eye_xyz).normalized()
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = co
    return co


def main():
    with open(rc.LANDMARKS_LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_SH)
        try:
            lm_data = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)

    roi = (360.0, 670.0, -145.0, 340.0)
    ts = fsu.FSBSurfaceSampler(TILES, REF_X, REF_Z, roi=roi)
    ref_y = ts.anc_y

    # Gather all landmark masks inside ROI + list of GLBs to import
    all_masks = []
    glbs_to_load = []
    wanted_ids = {
        "bz_z6_gethsemane_south_blocks",
        "bz_z6_lindenhof_north_blocks",
        "bz_z6_rudolf_diesel_streetscape",
        "baunatal_rudolf_diesel_west_courtyards",
        "baunatal_stadtmitte_lindenhof_courtyards",
        "zob_kiosk_am_zob",
    }
    for b in lm_data.get("buildings", []):
        bid = b.get("id", "")
        ms = ([b["mask"]] if b.get("mask") else []) + b.get("masks", [])
        hit = any(m["maxX"] > roi[0] and m["minX"] < roi[1] and m["maxZ"] > roi[2] and m["minZ"] < roi[3] for m in ms)
        if hit:
            all_masks.extend(ms)
        if bid in wanted_ids:
            glbs_to_load.append(b)

    def build_base_scene(dusk=False):
        _clear_scene()
        scene = bpy.context.scene
        _setup_eevee(scene, width=2560, height=1440, samples=12, exposure=-0.50 if dusk else -1.25)
        if dusk:
            _setup_dusk_lighting(scene)
        else:
            # Sun shining FROM South-Southeast toward North-Northwest so Gethsemane Kirche,
            # Lindenhof 3, and THA #51-59 facades are richly sunlit with crisp architectural shadows!
            _setup_day_lighting(scene, sun_elev_deg=36.0, sun_azim_deg=32.0)
        _build_fsb_context(scene, ts, REF_X, REF_Z, ref_y, roi, all_masks)
        for b in glbs_to_load:
            ga = b.get("groundAnchor")
            if isinstance(ga, list) and len(ga) == 2:
                wx, wz = float(ga[0]), float(ga[1])
            else:
                wx, wz = float(b["x"]), float(b["z"])
            _import_glb_at(b["glb"], wx, wz, ts, REF_X, REF_Z, ref_y, yaw_deg=float(b.get("yawDeg", 0.0)), y_off=float(b.get("yOffset", 0.0)))
        if dusk:
            _apply_glass_only_night_shader()
        return scene

    def wpt(wx, wz, h_above, mode="road"):
        wy = ts.road_y_near(wx, wz) if mode == "road" else ts.surface_y(wx, wz, mode="max_ground")
        return Vector((wx - REF_X, -(wz - REF_Z), (wy - ref_y) + h_above))

    # Optional CLI shot filter after "--" (e.g. -- 1 2 3 4 5 6)
    cli_shots = set()
    if "--" in sys.argv:
        cli_shots = set(sys.argv[sys.argv.index("--") + 1 :])

    # --- DAY RENDERS (1, 2, 3, 5, 6) ---
    shots_day = [
        ("1", "01_z6_car_pov_gethsemane_junction.png", wpt(614.0, 223.5, 1.55), wpt(575.5, 211.0, 3.6, "max"), 24.0),
        ("2", "02_z6_car_pov_lindenhof_tram.png", wpt(573.5, 127.0, 1.45), wpt(542.0, 156.0, 5.2, "max"), 26.0),
        ("3", "03_z6_aerial_rudolf_diesel.png", wpt(675.0, 345.0, 145.0, "max"), wpt(515.0, 115.0, 0.0, "max"), 28.0),
        ("5", "05_z6_car_pov_tram_crossing_rd15.png", wpt(559.5, -24.0, 1.45), wpt(555.0, 28.0, 2.2, "max"), 28.0),
        ("6", "06_z6_car_pov_tha51_59_embankment.png", wpt(559.0, 250.5, 1.50), wpt(528.0, 288.0, 5.0, "max"), 26.0),
    ]
    run_day = [s for s in shots_day if (not cli_shots or s[0] in cli_shots)]
    if run_day:
        scene = build_base_scene(dusk=False)
        for sid, fn, eye, tgt, lens in run_day:
            _place_camera(scene, "Cam_" + fn, eye, tgt, lens_mm=lens)
            out_p = os.path.join(OUT_QA_DIR, fn)
            scene.render.filepath = out_p
            bpy.ops.render.render(write_still=True)
            print("Rendered DAY QHD:", out_p, flush=True)

    # --- DUSK / NIGHT GLASS-ONLY RENDER (4, 7) ---
    shots_dusk = [
        ("4", "04_z6_dusk_night_glass.png", wpt(593.0, 232.0, 1.65), wpt(565.5, 219.0, 4.4, "max"), 24.0),
        ("7", "07_z6_dusk_tha_garages.png", wpt(561.0, 258.0, 1.85), wpt(530.0, 289.0, 4.2, "max"), 26.0),
    ]
    run_dusk = [s for s in shots_dusk if (not cli_shots or s[0] in cli_shots)]
    if run_dusk:
        scene_d = build_base_scene(dusk=True)
        for sid, fn, eye, tgt, lens in run_dusk:
            _place_camera(scene_d, "Cam_" + fn, eye, tgt, lens_mm=lens)
            out_d = os.path.join(OUT_QA_DIR, fn)
            scene_d.render.filepath = out_d
            bpy.ops.render.render(write_still=True)
            print("Rendered DUSK QHD:", out_d, flush=True)


if __name__ == "__main__":
    main()
