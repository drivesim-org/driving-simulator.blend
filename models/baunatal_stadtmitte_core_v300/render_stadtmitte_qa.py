#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Renders 3 crisp QHD (2560x1440) Blender EEVEE QA previews for Baunatal Stadtmitte Core v3.0.0:
  1. 01_marktplatz_rathaus_day.png      - Daytime Marktplatz East / Rathausplatz street-level view
  2. 02_innenhof_courtyard_garages_day.png - Daytime Innenhof parking court + garage row + apartments
  3. 03_stadtmitte_dusk_night_lighting.png - Dusk/Night view proving glass-only THA-7 lighting & dark garages/spandrels

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python render_stadtmitte_qa.py
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
BAUNATAL_V300 = os.path.join(MODELS_ROOT, "baunatal_v300")
for _p in (MODELS_ROOT, BAUNATAL_V300):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu

EXPORT_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_stadtmitte_core_v300/exports"
GAME_LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
WIN_MASK_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de_mask.png"
QA_OUT = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_stadtmitte_core_qa"
os.makedirs(QA_OUT, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_eevee_qhd(scene):
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    # Keep headless Mesa llvmpipe RAM ultra-low while delivering sharp QHD shadows & materials
    eevee_opts = {
        "taa_render_samples": 12,
        "use_raytracing": False,
        "use_shadows": True,
        "shadow_pool_size": "128",
        "shadow_resolution_scale": 0.5,
        "volumetric_tile_size": "16",
        "use_volumetric_shadows": False,
        "use_gtao": False,
        "use_ssr": False,
        "use_bloom": False,
    }
    if hasattr(scene, "eevee"):
        for k, v in eevee_opts.items():
            if hasattr(scene.eevee, k):
                try:
                    setattr(scene.eevee, k, v)
                except Exception:
                    pass
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = -1.35


def add_fsb_ground_mesh(ts, roi, ref_ax, ref_az, ref_ay):
    """Imports real FSB heightfield terrain AND road/sidewalk triangles for seamless ground-truth QA."""
    x0, x1, z0, z1 = roi
    mat_road = bpy.data.materials.new("FSB_AsphaltRoad")
    mat_road.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.11, 0.115, 0.125, 1.0)
    mat_road.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.86

    mat_foot = bpy.data.materials.new("FSB_Sidewalk")
    mat_foot.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.34, 0.34, 0.32, 1.0)
    mat_foot.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88

    mat_grass = bpy.data.materials.new("FSB_TerrainGrass")
    mat_grass.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.22, 0.09, 1.0)
    mat_grass.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94

    bm = bmesh.new()
    # 1. Continuous FSB heightfield terrain base (-0.06 m under road/sidewalk polygons -> zero void!)
    step = 4.0
    nx = max(2, int((x1 - x0) / step))
    nz = max(2, int((z1 - z0) / step))
    vgrid = []
    for j in range(nz + 1):
        wz = z0 + (z1 - z0) * j / nz
        row = []
        for i in range(nx + 1):
            wx = x0 + (x1 - x0) * i / nx
            wy = ts.hgt_at(wx, wz) - 0.06
            row.append(bm.verts.new((wx - ref_ax, -(wz - ref_az), wy - ref_ay)))
        vgrid.append(row)
    for j in range(nz):
        for i in range(nx):
            try:
                f = bm.faces.new((vgrid[j + 1][i], vgrid[j + 1][i + 1], vgrid[j][i + 1], vgrid[j][i]))
                f.material_index = 2
            except ValueError:
                pass

    # 2. Exact FSB rendered asphalt roads & sidewalks on top
    for tri, mcode in zip(ts.tris, ts.tri_mats):
        if tri[:, 0].max() < x0 or tri[:, 0].min() > x1 or tri[:, 2].max() < z0 or tri[:, 2].min() > z1:
            continue
        vs = []
        for k in range(3):
            wx, wy, wz = float(tri[k, 0]), float(tri[k, 1]), float(tri[k, 2])
            vs.append(bm.verts.new((wx - ref_ax, -(wz - ref_az), wy - ref_ay)))
        try:
            f = bm.faces.new(vs)
            f.material_index = 0 if mcode == 0 else (1 if mcode == 1 else 2)
        except ValueError:
            pass

    mesh = bpy.data.meshes.new("FSB_Ground_QA")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("FSB_Ground_QA", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_road)
    obj.data.materials.append(mat_foot)
    obj.data.materials.append(mat_grass)
    return obj


def import_glb_at(glb_path, wx, wz, ts, ref_ax, ref_az, ref_ay, yaw_deg=0.0, scale=1.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    wy = ts.hgt_at(wx, wz)
    loc = Vector((wx - ref_ax, -(wz - ref_az), wy - ref_ay))
    for r in roots:
        r.location = loc
        r.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        r.scale = (scale, scale, scale)
    return added


def point_camera(name, pos_w, target_w, ts, ref_ax, ref_az, ref_ay, dz_pos, dz_tgt, lens=32.0):
    px, pz = pos_w
    tx, tz = target_w
    py = ts.surface_y(px, pz) + dz_pos
    ty = ts.surface_y(tx, tz) + dz_tgt
    p_loc = Vector((px - ref_ax, -(pz - ref_az), py - ref_ay))
    t_loc = Vector((tx - ref_ax, -(tz - ref_az), ty - ref_ay))

    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = 1500.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = p_loc
    direction = (t_loc - p_loc).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    return cam_obj


def setup_day_lighting(scene):
    world = bpy.data.worlds.new("DayWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        sky_types = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
            if cand in sky_types:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(34.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(145.0)
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("SunDay", type="SUN")
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SunDay", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(-38.0))


def setup_dusk_lighting_and_glass_only_emission(scene):
    """
    Sets up rich deep-blue European dusk/night environment AND wires DriveSim C++'s exact
    pixel-accurate glass-only window emission mask onto THA7WindowAtlasDE ONLY!
    SpandrelPanelDE and GarageDoorSteelDE stay strictly 0.0 emissive!
    """
    world = bpy.data.worlds.new("DuskWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.032, 0.052, 0.115, 1.0)
    bg.inputs["Strength"].default_value = 0.75
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Soft cool twilight key sun low on horizon so silhouettes, roofs, dark garages & spandrels read crisply
    sun_d = bpy.data.lights.new("DuskKey", type="SUN")
    sun_d.energy = 0.55
    sun_d.color = (0.58, 0.70, 1.0)
    sun_o = bpy.data.objects.new("DuskKey", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(74.0), math.radians(8.0), math.radians(-115.0))

    # Apply glass-only night emission mask strictly to THA7WindowAtlasDE!
    mask_img = bpy.data.images.load(WIN_MASK_PATH, check_existing=True)
    mask_img.colorspace_settings.name = "Non-Color"

    lit_count = 0
    for mat in bpy.data.materials:
        if mat.name.startswith("THA7WindowAtlasDE") and mat.use_nodes:
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            tm = nt.nodes.new("ShaderNodeTexImage")
            tm.image = mask_img
            # Multiply mask by warm tungsten interior glow (2.8 strength ONLY on white glass pixels!)
            m_col = nt.nodes.new("ShaderNodeMix")
            m_col.data_type = "RGBA"
            m_col.blend_type = "MULTIPLY"
            m_col.inputs["Factor"].default_value = 1.0
            m_col.inputs[7].default_value = (1.0, 0.74, 0.38, 1.0)
            nt.links.new(tm.outputs["Color"], m_col.inputs[6])
            nt.links.new(m_col.outputs[2], bsdf.inputs["Emission Color"])
            # Drive Emission Strength cleanly via mask luminance * 3.0 so black frame/blinds = 0.0!
            m_str = nt.nodes.new("ShaderNodeMath")
            m_str.operation = "MULTIPLY"
            m_str.inputs[1].default_value = 3.2
            nt.links.new(tm.outputs["Color"], m_str.inputs[0])
            nt.links.new(m_str.outputs["Value"], bsdf.inputs["Emission Strength"])
            lit_count += 1
        elif mat.name.startswith(("SpandrelPanelDE", "GarageDoorSteelDE")) and mat.use_nodes:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0

    print(f"  Dusk lighting wired: {lit_count} THA7WindowAtlasDE materials glass-only lit; SpandrelPanelDE & GarageDoorSteelDE strictly 0.0!")


def render_view_1_marktplatz_day():
    print("\n--- Rendering View 1: 01_marktplatz_rathaus_day.png ---")
    clear_scene()
    scene = bpy.context.scene
    setup_eevee_qhd(scene)
    setup_day_lighting(scene)

    ref_ax, ref_az = 935.0, -350.0
    ts = fsu.FSBSurfaceSampler([(401, 399), (402, 399)], ref_ax, ref_az, roi=(740, 1100, -520, -200), cell_size=5.0)
    ref_ay = ts.anc_y
    add_fsb_ground_mesh(ts, (740, 1100, -520, -200), ref_ax, ref_az, ref_ay)

    # Load existing Rathaus/Europaplatz/Cineplex context + our new Marktplatz East & Courtyards sector
    import_glb_at(os.path.join(GAME_LM_DIR, "baunatal_cineplex_europaplatz.glb"), 875.0, -330.0, ts, ref_ax, ref_az, ref_ay)
    import_glb_at(os.path.join(EXPORT_DIR, "baunatal_marktplatz_east_courtyards.glb"), 935.0, -350.0, ts, ref_ax, ref_az, ref_ay)

    point_camera("CamMarktplatz", (1028.0, -365.0), (965.0, -335.0), ts, ref_ax, ref_az, ref_ay, dz_pos=3.6, dz_tgt=6.5, lens=28.0)
    scene.render.filepath = os.path.join(QA_OUT, "01_marktplatz_rathaus_day.png")
    bpy.ops.render.render(write_still=True)


def render_view_2_innenhof_day():
    print("\n--- Rendering View 2: 02_innenhof_courtyard_garages_day.png ---")
    clear_scene()
    scene = bpy.context.scene
    setup_eevee_qhd(scene)
    setup_day_lighting(scene)

    ref_ax, ref_az = 355.0, 235.0
    ts = fsu.FSBSurfaceSampler([(400, 400), (401, 400)], ref_ax, ref_az, roi=(150, 540, 110, 360), cell_size=5.0)
    ref_ay = ts.anc_y
    add_fsb_ground_mesh(ts, (150, 540, 110, 360), ref_ax, ref_az, ref_ay)

    import_glb_at(os.path.join(EXPORT_DIR, "baunatal_stadtmitte_lindenhof_courtyards.glb"), 355.0, 235.0, ts, ref_ax, ref_az, ref_ay)

    # Looking cleanly across Innenhof HOF (258, 268) (29x17m parking + stepped 6-bay GarageDoorSteelDE row +
    # white stall stripes + granite curb + walkway + sculpted hedge planter + Lindenhof #55 4-story THA-7 & SpandrelPanelDE block!)
    point_camera("CamInnenhof", (272.0, 281.0), (249.0, 258.0), ts, ref_ax, ref_az, ref_ay, dz_pos=3.6, dz_tgt=4.2, lens=25.0)
    scene.render.filepath = os.path.join(QA_OUT, "02_innenhof_courtyard_garages_day.png")
    bpy.ops.render.render(write_still=True)


def render_view_3_dusk_night():
    print("\n--- Rendering View 3: 03_stadtmitte_dusk_night_lighting.png ---")
    clear_scene()
    scene = bpy.context.scene
    setup_eevee_qhd(scene)
    scene.view_settings.exposure = 0.05

    ref_ax, ref_az = 355.0, 235.0
    ts = fsu.FSBSurfaceSampler([(400, 400), (401, 400)], ref_ax, ref_az, roi=(150, 540, 110, 360), cell_size=5.0)
    ref_ay = ts.anc_y
    add_fsb_ground_mesh(ts, (150, 540, 110, 360), ref_ax, ref_az, ref_ay)

    import_glb_at(os.path.join(EXPORT_DIR, "baunatal_stadtmitte_lindenhof_courtyards.glb"), 355.0, 235.0, ts, ref_ax, ref_az, ref_ay)

    setup_dusk_lighting_and_glass_only_emission(scene)
    # Unobstructed Innenhof dusk view proving glass-only THA-7 lighting + dark stairwell SpandrelPanelDE + dark GarageDoorSteelDE!
    point_camera("CamDusk", (272.0, 281.0), (249.0, 257.0), ts, ref_ax, ref_az, ref_ay, dz_pos=3.4, dz_tgt=5.2, lens=25.0)
    scene.render.filepath = os.path.join(QA_OUT, "03_stadtmitte_dusk_night_lighting.png")
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv
    shot = argv[argv.index("--") + 1] if "--" in argv and len(argv) > argv.index("--") + 1 else "all"
    if shot in ("1", "all"):
        render_view_1_marktplatz_day()
    if shot in ("2", "all"):
        render_view_2_innenhof_day()
    if shot in ("3", "all"):
        render_view_3_dusk_night()
    print(f"\nQHD (2560x1440) EEVEE QA RENDER COMPLETE (shot={shot})!")


if __name__ == "__main__":
    main()
