#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Realistic Sunlit PBR + Side-by-Side Google Street View QA Renderer for UF-2
(Friedrich-Ebert-Allee Central Boulevard).

Renders 4 QHD (2560x1440) PNGs into ART/redzone_uf2_qa/ with crisp directional sunlight,
real cast shadows, Ambient Occlusion, and full Poly Haven PBR Normal/Roughness shading:
  1. 01_uf2_side_by_side_pin_9fea.png       - 2560x1440 SIDE-BY-SIDE (LEFT: real step_32_shot_1.png,
                                              RIGHT: our 3D render from exact same camera pose!)
  2. 02_uf2_side_by_side_eam_boulevard.png  - 2560x1440 SIDE-BY-SIDE (TOP: real step_58_shot_1.png vs
                                              3D EAM boulevard + low median + U-guards + shrubs;
                                              BOTTOM: real step_58_shot_4.png vs 3D Musikschule
                                              with REAL 3D angled burgundy Raffstore louvers!)
  3. 03_uf2_car_pov_bus_shelters_junction.png - 2560x1440 Split Showcase (LEFT: opposing red glass
                                              bus shelters + #20 Wintergarten; RIGHT: Rudolf-Diesel
                                              junction w/ 3D German traffic lights + red cycle crossing!)
  4. 04_uf2_dusk_night_pbr.png              - 2560x1440 Dusk/Night proving glass-only warm THA7 glow!

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf2_fea_boulevard/render_uf2_qa.py [-- --only=1,2,3,4]
"""

import gc
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import bmesh
import bpy
from mathutils import Vector

UF2_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
SV_DIR = "/home/user/baunatal_sv_refs/03_center_friedrich_ebert_allee"
QA_DIR = "/home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_uf2_qa"
TMP_DIR = os.path.join(UF2_DIR, "exports", "qa_tmp")
os.makedirs(QA_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, UF2_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import ultra_pbr_kit as upk
import baunatal_core_fsb_utils as fsu
import uf2_common as uc

TILES = [(400, 399), (401, 399)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 485.0, -320.0, 213.0

ANCHORS = {
    "uf2_fea_west_heroes.glb":      (280.0, -295.0),
    "uf2_fea_west_residential.glb": (280.0, -230.0),
    "uf2_fea_east_civic.glb":       (665.0, -295.0),
    "uf2_fea_streetscape_west.glb": (330.0, -310.0),
    "uf2_fea_streetscape_east.glb": (645.0, -328.0),
}


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def build_fsb_context(roi):
    """Build realistic PBR-textured live FSB road asphalt, sidewalks, markings & grass terrain."""
    rx0, rx1, rz0, rz1 = roi
    m_asph = uc.pbr_mat("QA_FSB_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", tint=(0.66, 0.68, 0.72), roughness=0.78, normal_strength=0.75, max_dim=512)
    m_path = uc.pbr_mat("QA_FSB_Sidewalk", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", None, tint=(0.76, 0.76, 0.74), roughness=0.86, normal_strength=0.45, max_dim=512)
    m_shld = uc.pbr_mat("QA_FSB_Shoulder", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", None, tint=(0.78, 0.78, 0.76), roughness=0.86, normal_strength=0.55, max_dim=256)
    m_grass = uc.pbr_mat("QA_FSB_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None, tint=(0.82, 0.92, 0.68), roughness=0.92, normal_strength=0.75, max_dim=512)
    m_mark = uc.solid_mat("QA_FSB_Marking", (0.88, 0.88, 0.85), roughness=0.70, spec=0.22)
    mats = [m_asph, m_path, m_shld, m_grass, m_mark]

    ts_bg = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=roi, cell_size=6.0)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def add_tri_uv(p0, p1, p2, mi, uv_s=4.0):
        try:
            f = bm.faces.new((bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2)))
            f.material_index = mi
            for lp, p in zip(f.loops, (p0, p1, p2)):
                lp[uv].uv = (p.x / uv_s, p.y / uv_s)
        except ValueError:
            pass

    # Base grass terrain (-0.06m below FSB ground triangles)
    nx = max(14, min(64, int((rx1 - rx0) / 8.0)))
    nz = max(12, min(44, int((rz1 - rz0) / 8.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2b(float(x), float(z), ts_bg.hgt_at(float(x), float(z)) - 0.06)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 3
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x / 5.0, lp.vert.co.y / 5.0)

    # FSB asphalt roads, sidewalks, shoulders & white lane markings
    for ix, iz in TILES:
        hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wy = yb + gp[:, 1] * 0.01
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats_g[k])
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            if m == 0:
                mi, zo = 0, 0.0
            elif m == 2:
                mi, zo = 1, -0.008
            elif m == 10:
                mi, zo = 2, -0.010
            else:
                mi, zo = 3, -0.018
            add_tri_uv(
                w2b(float(xs[0]), float(zs[0]), float(ys[0]) + zo),
                w2b(float(xs[1]), float(zs[1]), float(ys[1]) + zo),
                w2b(float(xs[2]), float(zs[2]), float(ys[2]) + zo),
                mi, uv_s=4.2,
            )

        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            if len(mi_arr) > 0:
                mwx = tcx + mp[:, 0] * 0.02
                mwy = yb + mp[:, 1] * 0.01 + 0.024
                mwz = tcz + mp[:, 2] * 0.02
                for tri in mi_arr:
                    xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                    if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                        continue
                    add_tri_uv(
                        w2b(float(xs[0]), float(zs[0]), float(ys[0])),
                        w2b(float(xs[1]), float(zs[1]), float(ys[1])),
                        w2b(float(xs[2]), float(zs[2]), float(ys[2])),
                        4, uv_s=2.0,
                    )

    mesh = bpy.data.meshes.new("FSB_Context_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("FSB_Context", mesh))
    return ts_bg


def import_glbs(ts, glb_list):
    for fname in glb_list:
        ax, az = ANCHORS[fname]
        p = os.path.join(GAME_LANDMARKS_DIR, fname)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=p)
        new_objs = [o for o in bpy.data.objects if o not in before]
        wy = ts.hgt_at(ax, az)
        off = w2b(ax, az, wy)
        for o in new_objs:
            if o.parent is None:
                o.location += off


def setup_eevee_pbr(scene, width, height, exposure=-1.20, samples=28):
    """High-quality sunlit PBR EEVEE with crisp cast shadows & Ambient Occlusion."""
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        ee = scene.eevee
        if hasattr(ee, "taa_render_samples"):
            ee.taa_render_samples = samples
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True
        if hasattr(ee, "shadow_pool_size"):
            try:
                ee.shadow_pool_size = "1024"
            except Exception:
                pass
        if hasattr(ee, "shadow_resolution_scale"):
            ee.shadow_resolution_scale = 1.0
        if hasattr(ee, "use_gtao"):
            ee.use_gtao = True
        if hasattr(ee, "gtao_distance"):
            ee.gtao_distance = 1.4
        if hasattr(ee, "use_raytracing"):
            ee.use_raytracing = True
        if hasattr(ee, "fast_gi_resolution"):
            try:
                ee.fast_gi_resolution = "4"
            except Exception:
                pass
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = exposure


def setup_sunlit_world(scene, sun_elev_deg=34.0, sun_azim_deg=135.0, sun_energy=5.8, sky_strength=0.68):
    world = bpy.data.worlds.new("UF2_SunlitWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = sky_strength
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
    sun_d.energy = sun_energy
    sun_d.color = (1.0, 0.95, 0.86)
    sun_d.angle = math.radians(0.95)
    if hasattr(sun_d, "use_shadow"):
        sun_d.use_shadow = True
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    # In Blender: (0,0,0) sun shines straight -Z; rotating X by +(90-elev) tilts ray toward +Y (North);
    # rotating Z by azim swings the sun azimuth cleanly!
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev_deg), 0.0, math.radians(sun_azim_deg))


def setup_dusk_world(scene):
    world = bpy.data.worlds.new("UF2_DuskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.045, 0.075, 0.16, 1.0)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.008, 0.018, 0.052, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.68
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_d = bpy.data.lights.new("MoonKey", type="SUN")
    moon_d.energy = 0.42
    moon_d.color = (0.60, 0.74, 1.0)
    moon_o = bpy.data.objects.new("MoonKey", moon_d)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(48.0), 0.0, math.radians(145.0))


def apply_glass_only_night_shader():
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        if mat.name.startswith("THA7WindowAtlasDE"):
            nt = mat.node_tree
            tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
            if tex is not None:
                bw = nt.nodes.new("ShaderNodeRGBToBW")
                ramp = nt.nodes.new("ShaderNodeValToRGB")
                ramp.color_ramp.elements[0].position = 0.36
                ramp.color_ramp.elements[0].color = (1.0, 0.70, 0.32, 1.0)
                ramp.color_ramp.elements[1].position = 0.54
                ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
                nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
                nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])
                if "Emission Color" in bsdf.inputs:
                    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 4.6
        else:
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0


def _render_view(roi, glb_list, cam_w, cam_dz, tgt_w, tgt_dz, lens, width, height, out_path,
                 mode_c="road", dusk=False, sun_elev=34.0, sun_azim=135.0, exposure=-1.20):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    sc = bpy.context.scene
    ts = build_fsb_context(roi)
    import_glbs(ts, glb_list)
    setup_eevee_pbr(sc, width, height, exposure=(-0.08 if dusk else exposure), samples=24)
    if dusk:
        setup_dusk_world(sc)
        apply_glass_only_night_shader()
    else:
        setup_sunlit_world(sc, sun_elev_deg=sun_elev, sun_azim_deg=sun_azim)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.lens = lens
    cam_d.clip_start = 0.15
    cam_d.clip_end = 1500.0
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    cy = ts.surface_y(cam_w[0], cam_w[1], mode=mode_c) + cam_dz
    ty = ts.surface_y(tgt_w[0], tgt_w[1], mode="max_ground") + tgt_dz
    p_cam = w2b(cam_w[0], cam_w[1], cy)
    p_tgt = w2b(tgt_w[0], tgt_w[1], ty)
    cam.location = p_cam
    cam.rotation_euler = (p_tgt - p_cam).to_track_quat("-Z", "Y").to_euler()

    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"  [RAW RENDER] {out_path} ({os.path.getsize(out_path)//1024} KB)")


def _fit_crop(im, tw, th):
    """Aspect-preserving cover-crop resize to exact (tw, th)."""
    sw, sh = im.size
    scale = max(tw / float(sw), th / float(sh))
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    im2 = im.resize((nw, nh), Image.LANCZOS)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return im2.crop((x0, y0, x0 + tw, y0 + th))


def _draw_banner(dr, x0, y0, w, h, text, bg=(18, 22, 28, 220)):
    dr.rectangle([x0, y0, x0 + w, y0 + h], fill=bg)
    dr.text((x0 + 18, y0 + 10), text, font=_font(24), fill=(246, 248, 250, 255))


def render_shot_1():
    """01_uf2_side_by_side_pin_9fea.png — 2560x1440 SIDE-BY-SIDE (real step_32_shot_1.png vs 3D same camera!)."""
    raw_3d = os.path.join(TMP_DIR, "shot1_9fea_3d.png")
    # Street View car at 9 FEA (x=296.4, z=-307.6, h=2.35m) looking straight SOUTH down the footpath!
    # Sun from East-Southeast (azim=65 deg in Blender -> shines WNW casting left-hedge shadow onto footpath!)
    _render_view(
        roi=(230.0, 390.0, -350.0, -210.0),
        glb_list=["uf2_fea_west_heroes.glb", "uf2_fea_west_residential.glb", "uf2_fea_streetscape_west.glb"],
        cam_w=(296.4, -307.4), cam_dz=2.35, tgt_w=(296.8, -276.0), tgt_dz=2.55,
        lens=26.0, width=1280, height=1440, out_path=raw_3d,
        mode_c="road", sun_elev=32.0, sun_azim=58.0, exposure=-1.28,
    )
    canvas = Image.new("RGB", (2560, 1440), (14, 16, 20))
    im_real = _fit_crop(Image.open(os.path.join(SV_DIR, "step_32_shot_1.png")).convert("RGB"), 1280, 1440)
    im_3d = Image.open(raw_3d).convert("RGB")
    canvas.paste(im_real, (0, 0))
    canvas.paste(im_3d, (1280, 0))
    dr = ImageDraw.Draw(canvas, "RGBA")
    dr.rectangle([1277, 0, 1283, 1440], fill=(240, 240, 240, 255))
    _draw_banner(dr, 0, 1390, 1280, 50, "REAL GOOGLE STREET VIEW (Sept 2023)  |  9 Friedrich-Ebert-Allee (Looking South)")
    _draw_banner(dr, 1283, 1390, 1277, 50, "UF-2 ULTRA-FIDELITY 3D PBR  |  #9 Lunette, Organic Hedges, Bollard, Dark Row")
    out_p = os.path.join(QA_DIR, "01_uf2_side_by_side_pin_9fea.png")
    canvas.save(out_p, format="PNG")
    print(f"[QA SAVED] {out_p} ({os.path.getsize(out_p)//1024} KB)")


def render_shot_2():
    """02_uf2_side_by_side_eam_boulevard.png — 2560x1440 SIDE-BY-SIDE (Top: step_58_shot_1 vs EAM/Median; Bottom: step_58_shot_4 vs Musikschule 3D Raffstore!)."""
    raw_eam = os.path.join(TMP_DIR, "shot2_eam_3d.png")
    raw_mus = os.path.join(TMP_DIR, "shot2_musik_3d.png")

    # Top-Right: EXACT same camera as step_58_shot_1.png (south carriageway x=599.5, z=-319.4 looking ENE along EAM & median!)
    _render_view(
        roi=(540.0, 825.0, -405.0, -210.0),
        glb_list=["uf2_fea_east_civic.glb", "uf2_fea_streetscape_east.glb"],
        cam_w=(599.2, -319.3), cam_dz=2.35, tgt_w=(642.0, -323.5), tgt_dz=2.65,
        lens=24.0, width=1280, height=960, out_path=raw_eam,
        mode_c="road", sun_elev=30.0, sun_azim=52.0, exposure=-1.28,
    )
    # Bottom-Right: EXACT same camera as step_58_shot_4.png (standing on FEA x=604, z=-321 looking straight NORTH at Musikschule!)
    _render_view(
        roi=(545.0, 710.0, -395.0, -295.0),
        glb_list=["uf2_fea_east_civic.glb", "uf2_fea_streetscape_east.glb"],
        cam_w=(603.0, -323.5), cam_dz=2.30, tgt_w=(603.0, -349.0), tgt_dz=3.40,
        lens=26.0, width=1280, height=480, out_path=raw_mus,
        mode_c="road", sun_elev=34.0, sun_azim=145.0, exposure=-1.25,
    )

    canvas = Image.new("RGB", (2560, 1440), (14, 16, 20))
    im_sv1 = _fit_crop(Image.open(os.path.join(SV_DIR, "step_58_shot_1.png")).convert("RGB"), 1280, 960)
    im_3d1 = Image.open(raw_eam).convert("RGB")
    # Crop central band of step_58_shot_4 showing Musikschule ochre wall + Raffstore louvers + sidewalk + U-guard
    im_sv4_full = Image.open(os.path.join(SV_DIR, "step_58_shot_4.png")).convert("RGB")
    w4, h4 = im_sv4_full.size
    im_sv4 = _fit_crop(im_sv4_full.crop((0, int(h4 * 0.22), w4, int(h4 * 0.85))), 1280, 480)
    im_3d4 = Image.open(raw_mus).convert("RGB")

    canvas.paste(im_sv1, (0, 0))
    canvas.paste(im_3d1, (1280, 0))
    canvas.paste(im_sv4, (0, 960))
    canvas.paste(im_3d4, (1280, 960))

    dr = ImageDraw.Draw(canvas, "RGBA")
    dr.rectangle([1277, 0, 1283, 1440], fill=(240, 240, 240, 255))
    dr.rectangle([0, 957, 2560, 963], fill=(240, 240, 240, 255))
    _draw_banner(dr, 0, 908, 1280, 49, "REAL STREET VIEW (step_58_shot_1)  |  3 FEA EAM, Low Beige Median, Tree Pits & Shrubs")
    _draw_banner(dr, 1283, 908, 1277, 49, "UF-2 ULTRA-FIDELITY 3D PBR  |  Low Bevel Median, 4x4 Curtain Wall, Berm & Shrubs")
    _draw_banner(dr, 0, 1392, 1280, 48, "REAL STREET VIEW (step_58_shot_4)  |  Musikschule Ochre Facade & Burgundy Raffstore")
    _draw_banner(dr, 1283, 1392, 1277, 48, "UF-2 ULTRA-FIDELITY 3D PBR  |  Musikschule Real 3D Angled Burgundy Raffstore Louvers")

    out_p = os.path.join(QA_DIR, "02_uf2_side_by_side_eam_boulevard.png")
    canvas.save(out_p, format="PNG")
    print(f"[QA SAVED] {out_p} ({os.path.getsize(out_p)//1024} KB)")


def render_shot_3():
    """03_uf2_car_pov_bus_shelters_junction.png — 2560x1440 Split Showcase (Bus Shelters/#20 + Rudolf-Diesel Junction)."""
    raw_bus = os.path.join(TMP_DIR, "shot3_bus_3d.png")
    raw_jct = os.path.join(TMP_DIR, "shot3_jct_3d.png")

    # Left panel: Opposing red glass bus shelters + #20 Wintergarten + #18 dormer + PVC fence (matches step_23_shot_2!)
    _render_view(
        roi=(145.0, 310.0, -415.0, -250.0),
        glb_list=["uf2_fea_west_heroes.glb", "uf2_fea_west_residential.glb", "uf2_fea_streetscape_west.glb"],
        cam_w=(192.0, -321.5), cam_dz=1.95, tgt_w=(228.0, -315.5), tgt_dz=2.10,
        lens=26.0, width=1280, height=1440, out_path=raw_bus,
        mode_c="road", sun_elev=36.0, sun_azim=138.0, exposure=-1.24,
    )
    # Right panel: Rudolf-Diesel-Strasse signalized junction w/ 3D cantilevered & pole traffic lights, red cycle crossing, Musikschule & EAM!
    _render_view(
        roi=(480.0, 720.0, -395.0, -245.0),
        glb_list=["uf2_fea_east_civic.glb", "uf2_fea_streetscape_west.glb", "uf2_fea_streetscape_east.glb"],
        cam_w=(508.0, -309.5), cam_dz=2.05, tgt_w=(565.0, -318.5), tgt_dz=3.20,
        lens=26.0, width=1280, height=1440, out_path=raw_jct,
        mode_c="road", sun_elev=34.0, sun_azim=142.0, exposure=-1.24,
    )
    canvas = Image.new("RGB", (2560, 1440), (14, 16, 20))
    canvas.paste(Image.open(raw_bus).convert("RGB"), (0, 0))
    canvas.paste(Image.open(raw_jct).convert("RGB"), (1280, 0))
    dr = ImageDraw.Draw(canvas, "RGBA")
    dr.rectangle([1277, 0, 1283, 1440], fill=(240, 240, 240, 255))
    _draw_banner(dr, 0, 1390, 1280, 50, "CAR POV WEST (20 FEA)  |  Opposing Red Glass Bus Shelters, #20 Wintergarten, PVC Fence")
    _draw_banner(dr, 1283, 1390, 1277, 50, "CAR POV JUNCTION (5 FEA)  |  3D German Traffic Lights, Red Cycle Crossing, Musikschule & EAM")
    out_p = os.path.join(QA_DIR, "03_uf2_car_pov_bus_shelters_junction.png")
    canvas.save(out_p, format="PNG")
    print(f"[QA SAVED] {out_p} ({os.path.getsize(out_p)//1024} KB)")


def render_shot_4():
    """04_uf2_dusk_night_pbr.png — 2560x1440 Dusk/Night proving glass-only warm THA7WindowAtlasDE glow!"""
    out_p = os.path.join(QA_DIR, "04_uf2_dusk_night_pbr.png")
    _render_view(
        roi=(535.0, 825.0, -405.0, -210.0),
        glb_list=["uf2_fea_east_civic.glb", "uf2_fea_streetscape_east.glb"],
        cam_w=(588.0, -317.8), cam_dz=1.85, tgt_w=(648.0, -327.0), tgt_dz=3.20,
        lens=24.0, width=2560, height=1440, out_path=out_p,
        mode_c="road", dusk=True,
    )
    print(f"[QA SAVED] {out_p} ({os.path.getsize(out_p)//1024} KB)")


def main():
    only = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
    shots = [int(x) for x in only[0].split(",")] if only else [1, 2, 3, 4]
    fns = {1: render_shot_1, 2: render_shot_2, 3: render_shot_3, 4: render_shot_4}
    for sid in shots:
        if sid in fns:
            fns[sid]()


if __name__ == "__main__":
    main()
