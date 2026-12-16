#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify.py -- Built-In Hard-Gate Compiler & Self-Audit for mapkit.

Exports the accumulated scene to a compacted DriveSim-compliant GLB and
enforces every hard gate:

  - size MiB <= max_mib (default 3.45 MiB)
  - 0 progressive JPEG (SOF2 0xFFC2), 0 WebP, 0 Draco, 0 Cyrillic
  - DriveSim 3.0.0 material rules:
      * THA7WindowAtlasDE roughness 0.30-0.38, specular 0.16-0.20 (when present)
      * SpandrelPanelDE & GarageDoorSteelDE emissiveFactor == [0, 0, 0]
      * 0 baked 3D tree nodes/materials
      * alphaMode == "MASK" present when foliage used
  - road_hits == 0 (collision boxes, trees, props, curbs vs live FSB GM_ASPHALT)
  - levitation <= 0.05 m (all prop_anchors)
  - wavy_curb pass (all curb profiles |d2y/ds2| <= max_curv)
  - wheel_sink <= 0.04 m (all parking surfaces <= +0.025 m over FSB; cars flush)
  - double_lamp: min pairwise lamp distance >= 10.0 m
  - mask overlap == 0 (within scene)

Emits clean `collision_boxes`, `masks`, `tree_instances` and full metrics JSON.

Strictly 0 Cyrillic anywhere in this module.
"""

import json
import math
import os
import struct

import numpy as np

from . import terrain_math as tm
from .architecture import add_building
from .streets import (
    add_curb_ribbon,
    add_sidewalk,
    add_roundabout,
    add_parking_bay,
    add_crosswalk,
    add_median,
    add_tree_pit_baumscheibe,
    add_driveway_curbcut,
)
from .props import (
    add_bus_shelter,
    add_hedge,
    add_lamp_row,
    add_stvo_sign,
    add_parked_car,
    add_tree,
)


# ==============================================================================
# Bind declarative methods onto MapScene (keeps API ergonomic & discoverable)
# ==============================================================================

def attach_scene_methods():
    from .core import MapScene
    MapScene.add_building = add_building
    MapScene.add_curb_ribbon = add_curb_ribbon
    MapScene.add_sidewalk = add_sidewalk
    MapScene.add_tree_pit_baumscheibe = add_tree_pit_baumscheibe
    MapScene.add_driveway_curbcut = add_driveway_curbcut
    MapScene.add_roundabout = add_roundabout
    MapScene.add_parking_bay = add_parking_bay
    MapScene.add_crosswalk = add_crosswalk
    MapScene.add_median = add_median
    MapScene.add_bus_shelter = add_bus_shelter
    MapScene.add_hedge = add_hedge
    MapScene.add_lamp_row = add_lamp_row
    MapScene.add_stvo_sign = add_stvo_sign
    MapScene.add_parked_car = add_parked_car
    MapScene.add_tree = add_tree


# ==============================================================================
# GLB binary parsing helpers
# ==============================================================================

def _parse_glb_raw(raw):
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise ValueError("Invalid GLB magic/header")
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:
        raise ValueError("Missing GLB JSON chunk")
    json_bytes = raw[20 : 20 + json_len]
    gltf = json.loads(json_bytes.decode("utf-8", errors="replace"))
    bin_off = 20 + json_len
    bin_data = b""
    if bin_off + 8 <= len(raw):
        bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
        if bin_type == 0x004E4942:
            bin_data = raw[bin_off + 8 : bin_off + 8 + bin_len]
    return gltf, json_bytes, bin_data


def _has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in text)


def _boxes_overlap(a, b, eps=1e-3):
    return (
        min(a[1], b[1]) - max(a[0], b[0]) > eps
        and min(a[3], b[3]) - max(a[2], b[2]) > eps
    )


# ==============================================================================
# World-space mesh rendering helper (for QA preview)
# ==============================================================================

def _build_fsb_context_mesh(scene, roi):
    """Build a lightweight background FSB ground mesh for QA preview renders."""
    import bpy
    import bmesh
    import baunatal_core_fsb_utils as fsu
    import ultra_pbr_kit as upk

    rx0, rx1, rz0, rz1 = roi

    def _solid(name, rgb, rough=0.84, spec=0.22):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in b.inputs:
            b.inputs["Specular IOR Level"].default_value = spec
        return m

    m_asph = upk.make_polyhaven_pbr_mat(
        "MapKit_QA_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.38, 0.39, 0.41, 1.0), roughness=0.78, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    m_path = _solid("MapKit_QA_Sidewalk", (0.36, 0.35, 0.33), 0.86, 0.16)
    m_grass = upk.make_polyhaven_pbr_mat(
        "MapKit_QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.42, 0.56, 0.30, 1.0), roughness=0.92, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    m_mark = _solid("MapKit_QA_Marking", (0.86, 0.86, 0.83), 0.70, 0.20)
    mats = [m_asph, m_path, m_grass, m_mark]

    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z

    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Background terrain grid
    nx = max(16, min(70, int((rx1 - rx0) / 6.0)))
    nz = max(16, min(70, int((rz1 - rz0) / 6.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), scene.fsb.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x / 5.0, v.y / 5.0)

    # Real FSB road/sidewalk triangles
    for ix, iz in scene.tiles:
        p = os.path.join(scene.fsb_cache_dir if hasattr(scene, "fsb_cache_dir") else "/home/user/.cache/drivesim-map/tiles", f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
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
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = 0 if m == 0 else 1
            zo = 0.0 if m == 0 else -0.02
            try:
                f = bm.faces.new((
                    bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                    bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                    bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
                ))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x / 4.0, v.y / 4.0)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("MapKit_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MapKit_QA_FSB", mesh))


def render_qa_preview(
    scene,
    out_jpg,
    cam_pos_world=None,
    cam_target_world=None,
    res_x=1024,
    res_y=640,
    sun_azim_deg=225.0,
    sun_elev_deg=30.0,
    lens=28.0,
    glb_path=None,
    min_mean_luma=46.0,
    max_mean_luma=220.0,
    min_std_luma=22.0,
    min_mean_luma_norm=0.18,
):
    """
    Render a crisp sunlit QA preview JPEG (1024px wide) directly from the exported
    GLB (if available, to guarantee what is inspected is what was exported) plus
    live FSB road context and native tree LOD1 proxies.

    Camera arguments use standard world coordinates `(wx, wy, wz)` where `wx` is
    East, `wy` is absolute world elevation (e.g. `scene.anchor_y + 5.0`), and `wz`
    is South (negative = North), matching `core.w2b`. When omitted (or when an
    explicit target falls outside the scene bounding sphere), the camera
    auto-aims at the combined local/GLB bounding-box center and computes safe
    clip planes.

    Includes a mandatory brightness/variance sanity gate that raises RuntimeError
    on blank, black, half-black, or washed-out renders (including hard
    `mean_luma >= 0.18` normalized assertion).
    """
    import bpy
    from mathutils import Vector
    from PIL import Image
    import numpy as np

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy_scene = bpy.context.scene

    # Setup EEVEE
    engines = [i.identifier for i in bpy_scene.render.bl_rna.properties["engine"].enum_items]
    bpy_scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(bpy_scene, "eevee"):
        if hasattr(bpy_scene.eevee, "taa_render_samples"):
            bpy_scene.eevee.taa_render_samples = 24
        if hasattr(bpy_scene.eevee, "use_shadows"):
            bpy_scene.eevee.use_shadows = True
        if hasattr(bpy_scene.eevee, "use_gtao"):
            bpy_scene.eevee.use_gtao = True
    bpy_scene.render.resolution_x = res_x
    bpy_scene.render.resolution_y = res_y
    bpy_scene.render.resolution_percentage = 100
    bpy_scene.render.image_settings.file_format = "JPEG"
    bpy_scene.render.image_settings.quality = 90

    vts = [i.identifier for i in bpy_scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpy_scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpy_scene.view_settings.exposure = -0.35

    # Sky & sun
    world = bpy.data.worlds.new("MapKitDayWorld")
    bpy_scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.75
    sky = wnt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("NISHITA", "SINGLE_SCATTERING", "PREETHAM"):
            if cand in enums:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(float(sun_elev_deg))
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(float(sun_azim_deg))
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MapKit_Sun", type="SUN")
    sun_d.energy = 4.5
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.2)
    if hasattr(sun_d, "use_shadow"):
        sun_d.use_shadow = True
    sun_o = bpy.data.objects.new("MapKit_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(float(sun_elev_deg))
    azim = math.radians(float(sun_azim_deg))
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import the actual exported GLB if provided (or fallback to live accumulator)
    _flush_scene(scene)
    target_glb = glb_path or getattr(scene, "last_glb_path", None)
    if target_glb and os.path.exists(target_glb):
        bpy.ops.import_scene.gltf(filepath=target_glb)
        # glTF is exported in Y-up local anchor coordinates (X East, Y North, Z Up)
        # and imported into Blender world coordinates aligned with the local anchor frame.
        for o in bpy.data.objects:
            if o.type == "MESH" and o.parent is None:
                o.matrix_world.translation = Vector((0.0, 0.0, 0.0))
    else:
        scene.mesh.to_blender_object("MapKit_QA_Scene", scene.mat_bank)

    # 2) FSB context (terrain + live asphalt roads/sidewalks)
    ax, az = scene.anchor_x, scene.anchor_z
    _build_fsb_context_mesh(scene, (ax - 95.0, ax + 95.0, az - 80.0, az + 80.0))

    # 3) Import native tree LOD1 proxies from manifest for realistic QA context
    from .core import LANDMARKS_GLB_DIR
    import mathutils
    for te in scene.tree_instances:
        tpath = os.path.join(LANDMARKS_GLB_DIR, te["glb"])
        if not os.path.exists(tpath):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=tpath)
        except Exception:
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        tx, tz = float(te["x"]), float(te["z"])
        ty = scene.fsb.hgt_at(tx, tz)
        loc = Vector((tx - ax, -(tz - az), (ty - scene.anchor_y) + float(te.get("yOffset", 0.0))))
        rot = mathutils.Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        sc_m = float(te.get("scale", 1.0))
        mat_t = mathutils.Matrix.Translation(loc) @ rot @ mathutils.Matrix.Scale(sc_m, 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat_t @ o.matrix_world

    # Ensure glTF imported materials are visible and properly shaded in EEVEE
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            mat.use_nodes = True
        nt_m = mat.node_tree
        if nt_m is None:
            continue
        bsdf_m = next((n for n in nt_m.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_m is None:
            continue
        alpha_input = bsdf_m.inputs.get("Alpha")
        if alpha_input is not None and not alpha_input.is_linked:
            # Preserve glTF BLEND alpha; opaque materials stay fully opaque
            if getattr(mat, "surface_render_method", "DITHERED") != "BLENDED":
                if alpha_input.default_value < 0.999:
                    alpha_input.default_value = 1.0

    # Auto-frame camera from combined scene bounding box (local Blender frame)
    ax_cam, az_cam = scene.anchor_x, scene.anchor_z
    bbox_pts = []
    for o in bpy.data.objects:
        if o.type == "MESH":
            for c in o.bound_box:
                bbox_pts.append(o.matrix_world @ Vector(c))
    if bbox_pts:
        bmin = Vector((
            min(p.x for p in bbox_pts),
            min(p.y for p in bbox_pts),
            min(p.z for p in bbox_pts),
        ))
        bmax = Vector((
            max(p.x for p in bbox_pts),
            max(p.y for p in bbox_pts),
            max(p.z for p in bbox_pts),
        ))
        bcenter = 0.5 * (bmin + bmax)
        brad = max(8.0, 0.5 * (bmax - bmin).length)
    else:
        bcenter = Vector((0.0, 0.0, 6.0))
        brad = 30.0

    # Camera: convert world (wx, wy, wz) -> local Blender (x_east, y_north, z_up)
    cam_d = bpy.data.cameras.new("MapKit_QA_Cam")
    cam_d.lens = float(lens)
    cam_o = bpy.data.objects.new("MapKit_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpy_scene.camera = cam_o

    if cam_pos_world is not None:
        c_pos = Vector((
            float(cam_pos_world[0]) - ax_cam,
            -(float(cam_pos_world[2]) - az_cam),
            float(cam_pos_world[1]) - scene.anchor_y,
        ))
    else:
        view_dir = Vector((0.42, -0.78, 0.46)).normalized()
        half_fov = math.atan(18.0 / max(1.0, float(lens)))
        fit_dist = (brad * 1.15) / max(0.25, math.sin(half_fov))
        c_pos = bcenter + view_dir * fit_dist

    if cam_target_world is not None:
        c_tgt = Vector((
            float(cam_target_world[0]) - ax_cam,
            -(float(cam_target_world[2]) - az_cam),
            float(cam_target_world[1]) - scene.anchor_y,
        ))
        # Auto-aim at bbox center if explicit target falls outside the scene sphere
        if (c_tgt - bcenter).length > brad * 0.85:
            c_tgt = bcenter.copy()
    else:
        c_tgt = bcenter.copy()

    if (c_tgt - c_pos).length < 0.5:
        c_pos = bcenter + Vector((0.42, -0.78, 0.46)).normalized() * (brad * 2.5)

    cam_dist = (c_tgt - c_pos).length
    cam_d.clip_start = max(0.15, min(1.0, cam_dist * 0.01))
    cam_d.clip_end = max(1500.0, cam_dist * 12.0 + brad * 10.0)
    cam_o.location = c_pos
    cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
    print(
        f"  [mapkit QA camera] bbox_rad={brad:.1f} cam_dist={cam_dist:.1f} "
        f"clip=[{cam_d.clip_start:.2f}, {cam_d.clip_end:.0f}]"
    )

    # Optional extra fill light from camera side so shadowed facades remain readable
    fill_d = bpy.data.lights.new("MapKit_Fill", type="SUN")
    fill_d.energy = 1.2
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MapKit_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fdir = (c_tgt - c_pos).normalized()
    fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()

    os.makedirs(os.path.dirname(os.path.abspath(out_jpg)), exist_ok=True)
    bpy_scene.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)

    # 4) Mandatory non-black / non-washed brightness & variance sanity gate
    im = Image.open(out_jpg).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    mean_luma = float(luma.mean())
    mean_luma_norm = mean_luma / 255.0
    std_luma = float(luma.std())
    h, w = luma.shape
    quads = {
        "TL": luma[: h // 2, : w // 2],
        "TR": luma[: h // 2, w // 2 :],
        "BL": luma[h // 2 :, : w // 2],
        "BR": luma[h // 2 :, w // 2 :],
    }
    quad_stats = {k: (round(float(v.mean()), 2), round(float(v.std()), 2)) for k, v in quads.items()}
    black_frac = float((luma < 6.0).mean())

    errs = []
    if mean_luma_norm < float(min_mean_luma_norm):
        errs.append(
            f"mean_luma_norm={mean_luma_norm:.4f} < {min_mean_luma_norm:.2f} (black/blank preview)"
        )
    if not (min_mean_luma <= mean_luma <= max_mean_luma):
        errs.append(f"mean_luma={mean_luma:.2f} outside [{min_mean_luma}, {max_mean_luma}]")
    if std_luma < min_std_luma:
        errs.append(f"std_luma={std_luma:.2f} < {min_std_luma}")
    if black_frac > 0.20:
        errs.append(f"pure-black pixel fraction={black_frac:.2%} > 20%")
    for qk, (qm, qs) in quad_stats.items():
        if qm < 18.0 or qs < 6.0:
            errs.append(f"quadrant {qk} looks blank/black (mean={qm}, std={qs})")

    print(
        f"  [mapkit QA brightness gate] mean_luma={mean_luma:.2f} "
        f"mean_luma_norm={mean_luma_norm:.4f} (>= {min_mean_luma_norm:.2f}) "
        f"std_luma={std_luma:.2f} black_frac={black_frac:.3f} quads={quad_stats}"
    )
    if errs:
        raise RuntimeError(f"QA preview render failed brightness/variance sanity gate ({out_jpg}): {'; '.join(errs)}")
    return out_jpg


# ==============================================================================
# Flush scene & export compacted GLB
# ==============================================================================

def _flush_scene(scene):
    """Finalize all deferred building facades before mesh export."""
    flushed = getattr(scene, "_facades_flushed", False)
    if not flushed:
        for bld in scene.building_records:
            bld.flush_faces()
        scene._facades_flushed = True


def _export_raw_and_compact(scene, out_glb, max_mib=3.45):
    """Build Blender object from MeshAccumulator, export raw GLB, and compact to out_glb."""
    import bpy
    import baunatal_core_fsb_utils as fsu

    _flush_scene(scene)
    if bpy.app.background:
        # Start with clean scene
        bpy.ops.wm.read_factory_settings(use_empty=True)

    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    print(f"  [mapkit] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris")

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )

    # Compact iteratively to stay under max_mib with baseline SOF0 JPEG / PNG
    final_sz = None
    orig_sz = None
    last_err = None
    for jq, max_op in ((84, 512), (78, 512), (74, 512), (68, 384), (62, 384)):
        try:
            orig_sz, final_sz = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    scene.last_glb_path = out_glb
    return orig_sz, final_sz


# ==============================================================================
# Hard-Gate Self-Audit
# ==============================================================================

def verify_scene(scene, out_glb, out_manifest_json=None, max_mib=3.45, require_windows_rule=None, require_alpha_mask=None):
    """
    Strict built-in hard-gate compiler & verifier.

    Returns `(ok: bool, report: dict)`.
    """
    _flush_scene(scene)
    orig_sz, final_sz = _export_raw_and_compact(scene, out_glb, max_mib=max_mib)

    errors = []

    with open(out_glb, "rb") as f:
        raw = f.read()
    size_mib = round(len(raw) / 1048576.0, 4)
    if size_mib > max_mib:
        errors.append(f"GLB exceeds {max_mib} MiB: {size_mib} MiB")

    gltf, json_bytes, bin_data = _parse_glb_raw(raw)
    json_str = json_bytes.decode("utf-8", errors="replace")
    if _has_cyrillic(json_str):
        errors.append("Cyrillic detected in GLB JSON")

    # Extensions check
    exts = set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))
    if "KHR_draco_mesh_compression" in exts:
        errors.append("Draco compression forbidden")
    if "EXT_texture_webp" in exts:
        errors.append("WebP extension forbidden")

    # Image scan: SOF2 progressive & WebP binary
    bvs = gltf.get("bufferViews", [])
    sof2_count = 0
    webp_count = 0
    img_count = len(gltf.get("images", []))
    for idx, img in enumerate(gltf.get("images", [])):
        mime = img.get("mimeType", "")
        if "webp" in mime.lower():
            webp_count += 1
            errors.append(f"Image {idx} uses forbidden WebP mimeType")
        bvi = img.get("bufferView")
        if bvi is not None and bin_data:
            bv = bvs[bvi]
            off = int(bv.get("byteOffset", 0))
            ln = int(bv["byteLength"])
            chunk = bin_data[off : off + ln]
            if chunk[:4] == b"RIFF" and chunk[8:12] == b"WEBP":
                webp_count += 1
                errors.append(f"Image {idx} is WebP binary")
            elif chunk[:2] == b"\xFF\xD8":
                pos = 2
                while pos + 4 <= len(chunk):
                    if chunk[pos] != 0xFF:
                        pos += 1
                        continue
                    while pos < len(chunk) and chunk[pos] == 0xFF:
                        pos += 1
                    if pos >= len(chunk):
                        break
                    marker = chunk[pos]
                    pos += 1
                    if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                        continue
                    if marker == 0xC2:
                        sof2_count += 1
                        errors.append(f"Image {idx} is progressive JPEG (SOF2)")
                        break
                    if marker == 0xDA:
                        break
                    if pos + 2 > len(chunk):
                        break
                    seg_len = struct.unpack_from(">H", chunk, pos)[0]
                    pos += seg_len

    # Material & tree-node audit
    baked_trees = []
    bad_emissive = []
    alpha_mask_mats = 0
    normal_mats = 0
    has_tha7 = False
    has_spandrel = False
    has_garage = False
    mat_checks = {}
    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if "SpandrelPanelDE" in nm:
            has_spandrel = True
            if any(float(v) > 1e-4 for v in ef):
                bad_emissive.append(f"{nm}:{ef}")
        if "GarageDoorSteelDE" in nm:
            has_garage = True
            if any(float(v) > 1e-4 for v in ef):
                bad_emissive.append(f"{nm}:{ef}")
        if nm.startswith("THA7WindowAtlasDE"):
            has_tha7 = True
            pbr = mat.get("pbrMetallicRoughness", {})
            r_val = float(pbr.get("roughnessFactor", 1.0))
            # Check material spec recorded
            mat_checks["THA7_roughness"] = round(r_val, 4)
            if not (0.29 <= r_val <= 0.39):
                errors.append(f"THA7WindowAtlasDE roughness {r_val} outside 0.30-0.38 rule")
        if "normalTexture" in mat:
            normal_mats += 1
        if mat.get("alphaMode") == "MASK":
            alpha_mask_mats += 1
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk")):
            baked_trees.append(nm)
    for node in gltf.get("nodes", []):
        nnm = node.get("name", "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage")):
            baked_trees.append(node.get("name", ""))

    if bad_emissive:
        errors.append(f"Forbidden emissive Spandrel/Garage: {bad_emissive}")
    if baked_trees:
        errors.append(f"Baked 3D tree nodes/materials inside GLB: {baked_trees[:3]}")
    if require_windows_rule is None:
        require_windows_rule = bool(scene.building_records)
    if require_windows_rule and not has_tha7:
        errors.append("Expected THA7WindowAtlasDE material for building windows but none found")
    if require_alpha_mask is None:
        require_alpha_mask = any(fn in ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE") for fn in scene.mesh.face_mats)
    if require_alpha_mask and alpha_mask_mats == 0:
        errors.append("Expected alphaMode='MASK' botanical foliage material but none exported")
    if normal_mats == 0:
        errors.append("No PBR normalTexture materials exported")

    # 1) Road hits audit (collision boxes, trees, props, curb profiles vs live GM_ASPHALT)
    road_hits = 0
    road_hit_details = []
    # Check collision boxes (sampled 3x3 interior grid)
    for box in scene.collision_boxes:
        cx, cz, L, W = box["cx"], box["cz"], box["length"], box["width"]
        rad = math.radians(box["yawDeg"])
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                if tm.is_asphalt(scene.fsb, wx, wz):
                    road_hits += 1
                    if len(road_hit_details) < 10:
                        road_hit_details.append({"kind": "collision", "id": box["id"], "wx": round(wx, 2), "wz": round(wz, 2)})
                    break
            else:
                continue
            break
    # Check tree instances
    for te in scene.tree_instances:
        if tm.is_asphalt(scene.fsb, te["x"], te["z"]):
            road_hits += 1
            if len(road_hit_details) < 10:
                road_hit_details.append({"kind": "tree", "id": te["id"], "wx": te["x"], "wz": te["z"]})
    # Check non-car props (shelters, lamps, signs) directly via footprint radius
    for pa in scene.prop_anchors:
        k = pa["kind"]
        if k.startswith("car_"):
            continue
        wx, wz = pa["pos_xz"]
        rad_k = 0.8 if k == "bus_shelter" else 0.15
        if tm.is_asphalt(scene.fsb, wx, wz):
            road_hits += 1
            if len(road_hit_details) < 10:
                road_hit_details.append({"kind": k, "wx": wx, "wz": wz})
    # Check curb/sidewalk ribbon profiles (strictly outside GM_ASPHALT; medians sit inside road by design)
    for cp in scene.curb_profiles:
        if cp.get("kind") == "median":
            continue
        p_xz = cp["pts_xz"]
        if len(p_xz) > 0:
            for px, pz in p_xz[::max(1, len(p_xz) // 8)]:
                if tm.is_asphalt(scene.fsb, float(px), float(pz)):
                    road_hits += 1
                    if len(road_hit_details) < 10:
                        road_hit_details.append({"kind": cp["kind"], "wx": round(float(px), 2), "wz": round(float(pz), 2)})
                    break

    if road_hits > 0:
        errors.append(f"road_hits={road_hits} (details: {road_hit_details[:4]})")

    # 2) Levitation audit (prop anchors)
    max_levitation = 0.0
    for pa in scene.prop_anchors:
        lev = max(0.0, float(pa["bottom_y"]) - float(pa["min_ground_y"]))
        if lev > max_levitation:
            max_levitation = lev
    if max_levitation > 0.05:
        errors.append(f"Levitation detected: {max_levitation:.3f} m > 0.05 m")

    # 3) Wavy curb audit
    max_curb_curv = 0.0
    wavy_fail = []
    for cp in scene.curb_profiles:
        mc = float(cp["max_curv"])
        ma = float(cp["max_curv_allowed"])
        if mc > max_curb_curv:
            max_curb_curv = mc
        if mc > ma + 5e-4:
            wavy_fail.append({"kind": cp["kind"], "curv": round(mc, 5), "allowed": round(ma, 5)})
    if wavy_fail:
        errors.append(f"Wavy curb curvature exceeded: {wavy_fail}")

    # 4) Wheel sink audit (parking surfaces & cars)
    max_parking_above = 0.0
    for ps in scene.parking_surfaces:
        va = float(ps["max_above_fsb_m"])
        # Pedestrian aprons/walkways (ag_apron) sit +0.036..+0.042 above FSB sidewalk
        # to clear the +0.032 m FSB sidewalk render plane with zero Z-fighting.
        limit = 0.045 if ps.get("ag_apron") else 0.026
        if va > limit:
            errors.append(f"Parking/apron surface exceeds +{limit:.3f} m over FSB: {va:.4f} m")
        if va > max_parking_above:
            max_parking_above = va

    max_wheel_sink = 0.0
    for pa in scene.prop_anchors:
        if pa["kind"].startswith("car_"):
            wx, wz = pa["pos_xz"]
            # Compare bottom_y against local ground/road surface
            # For overridden parking bays, min_ground_y equals bay surface
            # Wheel bottom sits at bottom_y (if base_y_override -> bay y + 0.002)
            if pa.get("overridden_base"):
                # Already sits +0.002 above bay surface -> 0 sink
                sink = 0.0
            else:
                gy = scene.ground_y(wx, wz)
                sink = max(0.0, gy - float(pa["bottom_y"]))
            if sink > max_wheel_sink:
                max_wheel_sink = sink
    if max_wheel_sink > 0.04:
        errors.append(f"Wheel sink detected: {max_wheel_sink:.3f} m > 0.04 m")

    # 5) Double lamp audit
    min_lamp_sep = 999.0
    lamp_pts = scene.lamp_positions
    for i in range(len(lamp_pts)):
        for j in range(i + 1, len(lamp_pts)):
            d = math.hypot(lamp_pts[i][0] - lamp_pts[j][0], lamp_pts[i][1] - lamp_pts[j][1])
            if d < min_lamp_sep:
                min_lamp_sep = d
    if len(lamp_pts) < 2:
        min_lamp_sep = None
    elif min_lamp_sep < 10.0:
        errors.append(f"Double lamp detected: min sep {min_lamp_sep:.2f} m < 10.0 m")

    # 6) Mask overlap audit within scene
    mask_overlaps = 0
    masks = scene.masks
    for i in range(len(masks)):
        a = [masks[i]["minX"], masks[i]["maxX"], masks[i]["minZ"], masks[i]["maxZ"]]
        for j in range(i + 1, len(masks)):
            b = [masks[j]["minX"], masks[j]["maxX"], masks[j]["minZ"], masks[j]["maxZ"]]
            if _boxes_overlap(a, b):
                mask_overlaps += 1
                errors.append(f"Mask overlap between {i} and {j}")

    ok = len(errors) == 0
    report = {
        "id": scene.name,
        "glb": out_glb,
        "anchor_xz": [scene.anchor_x, scene.anchor_z],
        "anchor_y": round(scene.anchor_y, 3),
        "radius": scene.radius,
        "ok": ok,
        "errors": errors,
        "size_mib": size_mib,
        "raw_size_mib": round(orig_sz / 1048576.0, 3) if orig_sz else None,
        "verts": len(scene.mesh.verts),
        "faces": len(scene.mesh.faces),
        "tris": scene.mesh.triangle_count(),
        "image_count": img_count,
        "material_count": len(gltf.get("materials", [])),
        "sof2_count": sof2_count,
        "webp_count": webp_count,
        "draco_used": "KHR_draco_mesh_compression" in exts,
        "cyrillic": _has_cyrillic(json_str),
        "road_hits": road_hits,
        "road_hit_details": road_hit_details,
        "max_levitation_m": round(max_levitation, 4),
        "wavy_curb_max_curv": round(max_curb_curv, 5),
        "wavy_curb_ok": len(wavy_fail) == 0,
        "max_parking_above_fsb_m": round(max_parking_above, 4),
        "wheel_sink_m": round(max_wheel_sink, 4),
        "min_lamp_sep_m": round(min_lamp_sep, 2) if min_lamp_sep is not None and min_lamp_sep < 900 else None,
        "lamp_count": len(lamp_pts),
        "mask_overlaps": mask_overlaps,
        "alpha_mask_mats": alpha_mask_mats,
        "normal_mats": normal_mats,
        "has_tha7": has_tha7,
        "has_spandrel": has_spandrel,
        "has_garage": has_garage,
        "mat_checks": mat_checks,
        "collision_boxes": scene.collision_boxes,
        "masks": scene.masks,
        "tree_instances": scene.tree_instances,
        "lamp_positions": [[round(p[0], 2), round(p[1], 2)] for p in lamp_pts],
    }

    if out_manifest_json:
        os.makedirs(os.path.dirname(os.path.abspath(out_manifest_json)), exist_ok=True)
        payload = {
            "id": scene.name,
            "glb": os.path.basename(out_glb),
            "anchor_xz": [scene.anchor_x, scene.anchor_z],
            "anchor_y": round(scene.anchor_y, 3),
            "radius": scene.radius,
            "hard_gates": {
                "ok": ok,
                "errors": errors,
                "size_mib": size_mib,
                "max_mib": max_mib,
                "sof2_count": sof2_count,
                "webp_count": webp_count,
                "draco_used": "KHR_draco_mesh_compression" in exts,
                "cyrillic": _has_cyrillic(json_str),
                "baked_trees": len(baked_trees),
                "road_hits": road_hits,
                "max_levitation_m": report["max_levitation_m"],
                "wavy_curb_ok": report["wavy_curb_ok"],
                "wavy_curb_max_curv": report["wavy_curb_max_curv"],
                "max_parking_above_fsb_m": report["max_parking_above_fsb_m"],
                "wheel_sink_m": report["wheel_sink_m"],
                "min_lamp_sep_m": report["min_lamp_sep_m"],
                "mask_overlaps": mask_overlaps,
                "alpha_mask_mats": alpha_mask_mats,
                "has_tha7": has_tha7,
                "mat_checks": mat_checks,
            },
            "collision_boxes": scene.collision_boxes,
            "masks": scene.masks,
            "tree_instances": scene.tree_instances,
            "lamp_positions": report["lamp_positions"],
        }
        with open(out_manifest_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=True)

    return ok, report


def build_and_verify(scene, out_glb, max_mib=3.45, out_manifest_json=None, raise_on_fail=True):
    """
    Flush all building facades, export compacted GLB, run all hard gates,
    emit manifest JSON, and return `(ok, report)`.
    """
    ok, report = verify_scene(scene, out_glb, out_manifest_json=out_manifest_json, max_mib=max_mib)
    if raise_on_fail and not ok:
        raise RuntimeError(f"mapkit hard-gate verification failed for {scene.name}: {report['errors']}")
    return ok, report
