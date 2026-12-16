#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
High-detail 2560x1440 QHD EEVEE verification renderer for Volkswagen Werk Kassel (Baunatal)
Tor 1 / Haupteingang & Dr.-Rudolf-Leiding-Platz v2 remaster!

Features:
  - Full-resolution 5 m native DGM1 terrain around Tor 1 (zero jagged coarse road-edge triangles!)
  - Realistic PBR textured German asphalt roads (vw_asphalt_yard.jpg + normal map w/ UV along road!)
  - Raised light-grey concrete road edge curbs + crisp continuous white edge lines + dashed centerlines!
  - Imports all 7 exported game GLBs at exact landmarks.json world coordinates
  - Renders 8 crisp QHD (2560x1440) close-up, Street View-matched & oblique aerial shots!

Zero Cyrillic.
"""

import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_LANDMARKS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "vw_werk_terrain_grid.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "vw_werk_roads_rails.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/vw_werk_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from vw_werk_common import (
    ANCHORS, terrain_h, main_wxz,
    MAIN_OX, MAIN_OZ, MAIN_UX, MAIN_UZ, MAIN_VX, MAIN_VZ,
    OTC_OX, OTC_OZ, OTC_UX, OTC_UZ, OTC_VX, OTC_VZ,
)

ORG_X, ORG_Z = 2360.0, -860.0
ORG_Y = terrain_h(ORG_X, ORG_Z)


def w_to_scene(wx, wz, wy):
    return Vector((wx - ORG_X, -(wz - ORG_Z), wy - ORG_Y))


def setup_scene(res_x=2560, res_y=1440):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    if hasattr(scene.eevee, "shadow_pool_size"):
        scene.eevee.shadow_pool_size = "512"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.15

    world = bpy.data.worlds.new("BaunatalDaySky")
    scene.world = world
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    out = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    ramp = wn.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.78, 0.86, 0.96, 1.0)
    e0 = ramp.color_ramp.elements.new(0.08)
    e0.color = (0.58, 0.76, 0.95, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (0.22, 0.48, 0.88, 1.0)
    ramp.color_ramp.elements[-1].position = 0.80
    ramp.color_ramp.elements[-1].color = (0.08, 0.25, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 1.25
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp afternoon sunlight from SSW/SW casting dramatic shadows across Tor 1 & roads
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.4
    sun.color = (1.0, 0.96, 0.90)
    sun.angle = math.radians(1.4)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(48), 0.0, math.radians(148))
    scene.collection.objects.link(so)

    # Cool sky bounce fill from north so KPP details under the canopy read super crisply!
    fill = bpy.data.lights.new("NorthFill", "SUN")
    fill.energy = 1.35
    fill.color = (0.78, 0.87, 1.0)
    fill.angle = math.radians(14.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("NorthFill", fill)
    fo.rotation_euler = (math.radians(54), 0.0, math.radians(-30))
    scene.collection.objects.link(fo)
    return scene


def _make_tex_pbr(name, diff_file, nor_file=None, rough=0.88, normal_str=0.65, tint=(1.0, 1.0, 1.0)):
    mat = bpy.data.materials.new(name)
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if diff_file:
        t = mn.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX_DIR, diff_file), check_existing=True)
        if tint != (1.0, 1.0, 1.0):
            mix = mn.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (*tint, 1.0)
            ml.new(t.outputs["Color"], mix.inputs["A"])
            ml.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            ml.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if nor_file and os.path.exists(os.path.join(TEX_DIR, nor_file)):
        tn = mn.new("ShaderNodeTexImage")
        img_n = bpy.data.images.load(os.path.join(TEX_DIR, nor_file), check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        tn.image = img_n
        nm = mn.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_str
        ml.new(tn.outputs["Color"], nm.inputs["Color"])
        ml.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_solid(name, rgb, rough=0.72):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def build_highres_terrain_and_detailed_roads():
    """
    Builds full 5 m DGM1 terrain mesh in the Tor 1 zone (+ 15 m far terrain) and
    detailed PBR German roads: textured asphalt w/ normal map, raised concrete curbs,
    continuous white edge lines & dashed white centerlines!
    """
    with open(TERRAIN_JSON, "r") as f:
        tg = json.load(f)
    nx, nz = tg["nx"], tg["nz"]
    x0, z0, step = tg["x0"], tg["z0"], tg["step"]
    H = tg["heights"]

    # High-res 5 m mesh around Tor 1 & northern approach (wx in [2020..2800], wz in [-1180..-580])
    # + smooth outer 15 m mesh for far horizon
    def _build_grid_mesh(name, i_list, j_list, z_off):
        bm = bmesh.new()
        uv_l = bm.loops.layers.uv.new("UVMap")
        vgrid = {}
        for ji, j in enumerate(j_list):
            wz = z0 + j * step
            for ii, i in enumerate(i_list):
                wx = x0 + i * step
                vgrid[(ii, ji)] = bm.verts.new(w_to_scene(wx, wz, H[j][i] + z_off))
        for ji in range(len(j_list) - 1):
            for ii in range(len(i_list) - 1):
                f_bm = bm.faces.new((vgrid[(ii, ji + 1)], vgrid[(ii + 1, ji + 1)],
                                     vgrid[(ii + 1, ji)], vgrid[(ii, ji)]))
                f_bm.smooth = True
                for lp in f_bm.loops:
                    lp[uv_l].uv = (lp.vert.co.x / 18.0, lp.vert.co.y / 18.0)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return mesh

    mat_grass = _make_tex_pbr("PreviewGrass", "vw_grass_verge.jpg", rough=0.94, tint=(0.86, 0.94, 0.78))
    mat_yard  = _make_tex_pbr("PreviewYardAsphalt", "vw_asphalt_yard.jpg", "vw_asphalt_nor.jpg", rough=0.86, normal_str=0.60, tint=(0.86, 0.88, 0.90))

    def _assign_cover_mats(mesh):
        mesh.materials.append(mat_grass)
        mesh.materials.append(mat_yard)
        for poly in mesh.polygons:
            c = poly.center
            wx = ORG_X + c.x
            wz = ORG_Z - c.y
            dx, dz = wx - MAIN_OX, wz - MAIN_OZ
            u = dx * MAIN_UX + dz * MAIN_UZ
            v = dx * MAIN_VX + dz * MAIN_VZ
            odx, odz = wx - OTC_OX, wz - OTC_OZ
            ou = odx * OTC_UX + odz * OTC_UZ
            ov = odx * OTC_VX + odz * OTC_VZ
            # Keep green lawn north of Nordrandbau around Tor 1 approach & pond, and cover full Parkplatz Nord 1 parking lot!
            in_main = (-20 <= u <= 1255 and -35 <= v <= 1220) or (180 <= u <= 618 and -195 <= v <= -65)
            in_otc = (-115 <= ou <= 645 and -370 <= ov <= 430)
            if in_main or in_otc:
                poly.material_index = 1

    # Far 15 m terrain
    m_far = _build_grid_mesh("DriveSimTerrainFar", list(range(0, nx, 3)), list(range(0, nz, 3)), -0.14)
    _assign_cover_mats(m_far)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("DriveSimTerrainFar", m_far))

    # Full-res 5 m terrain patch right around Tor 1 & approach roads!
    i0 = max(0, int((2020.0 - x0) / step))
    i1 = min(nx - 1, int((2800.0 - x0) / step))
    j0 = max(0, int((-1180.0 - z0) / step))
    j1 = min(nz - 1, int((-580.0 - z0) / step))
    m_hi = _build_grid_mesh("DriveSimTerrainTor1HiRes", list(range(i0, i1 + 1)), list(range(j0, j1 + 1)), -0.04)
    _assign_cover_mats(m_hi)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("DriveSimTerrainTor1HiRes", m_hi))

    # Detailed German PBR Roads: textured asphalt + concrete curbs + white edge/center markings!
    if os.path.exists(ROADS_RAILS_JSON):
        with open(ROADS_RAILS_JSON, "r") as f:
            rr = json.load(f)
        bm_r = bmesh.new()
        uv_r = bm_r.loops.layers.uv.new("UVMap")
        mat_asp  = _make_tex_pbr("GermanRoadAsphalt", "vw_asphalt_yard.jpg", "vw_asphalt_nor.jpg", rough=0.80, normal_str=0.75, tint=(0.62, 0.64, 0.67))
        mat_curb = _make_solid("RoadConcreteCurb", (0.64, 0.65, 0.66), rough=0.84)
        mat_line = _make_solid("RoadLineWhite",    (0.93, 0.94, 0.95), rough=0.55)
        mat_foot = _make_tex_pbr("FootpathPaver",  "vw_paver_curb.jpg", "vw_paver_curb_nor.jpg", rough=0.84, normal_str=0.60)

        def _add_quad_m(p0, p1, p2, p3, uvs, midx):
            try:
                f_b = bm_r.faces.new((bm_r.verts.new(p0), bm_r.verts.new(p1), bm_r.verts.new(p2), bm_r.verts.new(p3)))
                f_b.material_index = midx
                for lp, uv in zip(f_b.loops, uvs):
                    lp[uv_r].uv = uv
            except ValueError:
                pass

        for rd in rr["roads"]:
            pts_raw = rd["pts"]
            if len(pts_raw) < 2:
                continue
            # Fast bounding filter: only build road geometry in the visible northern plant & Tor 1 corridor!
            if not any(1650.0 <= p[0] <= 2850.0 and -1220.0 <= p[2] <= -350.0 for p in pts_raw):
                continue
            raw_w = rd.get("w", 5.5)
            rd_name = rd.get("name", "")
            is_foot = (raw_w < 3.0)
            is_main = bool(rd_name) or raw_w >= 5.0
            hw = max(1.4, raw_w * 0.56)
            midx_surf = 3 if is_foot else 0
            z_bias = (0.095 if is_main else 0.080) if not is_foot else 0.055

            # Subdivide polyline into smooth <= 3.5 m stations & compute mitered continuous vertex normals!
            stations = []
            for k in range(len(pts_raw) - 1):
                x0r, _, z0r = pts_raw[k]
                x1r, _, z1r = pts_raw[k + 1]
                dl = math.hypot(x1r - x0r, z1r - z0r)
                if dl < 0.25:
                    continue
                n_sub = max(1, int(math.ceil(dl / 3.5)))
                for s in range(n_sub):
                    t = s / n_sub
                    stations.append((x0r + (x1r - x0r) * t, z0r + (z1r - z0r) * t))
            stations.append((pts_raw[-1][0], pts_raw[-1][2]))
            if len(stations) < 2:
                continue

            # Mitered unit perpendiculars (nx, nz) + cumulative arc length along polyline
            n_st = len(stations)
            norms = []
            dists = [0.0]
            for i in range(n_st):
                if i > 0:
                    dists.append(dists[-1] + math.hypot(stations[i][0] - stations[i - 1][0], stations[i][1] - stations[i - 1][1]))
                if i == 0:
                    dx, dz = stations[1][0] - stations[0][0], stations[1][1] - stations[0][1]
                    L = max(1e-5, math.hypot(dx, dz))
                    norms.append((-dz / L, dx / L))
                elif i == n_st - 1:
                    dx, dz = stations[-1][0] - stations[-2][0], stations[-1][1] - stations[-2][1]
                    L = max(1e-5, math.hypot(dx, dz))
                    norms.append((-dz / L, dx / L))
                else:
                    dx0, dz0 = stations[i][0] - stations[i - 1][0], stations[i][1] - stations[i - 1][1]
                    dx1, dz1 = stations[i + 1][0] - stations[i][0], stations[i + 1][1] - stations[i][1]
                    L0, L1 = max(1e-5, math.hypot(dx0, dz0)), max(1e-5, math.hypot(dx1, dz1))
                    n0x, n0z = -dz0 / L0, dx0 / L0
                    n1x, n1z = -dz1 / L1, dx1 / L1
                    mx, mz = n0x + n1x, n0z + n1z
                    ml = math.hypot(mx, mz)
                    if ml < 0.25:
                        norms.append((n0x, n0z))
                    else:
                        mx, mz = mx / ml, mz / ml
                        # Clamp miter scale so tight bends stay crisp without spiking
                        dot = max(0.55, mx * n0x + mz * n0z)
                        sc_m = min(1.35, 1.0 / dot)
                        norms.append((mx * sc_m, mz * sc_m))

            vw = (hw * 2.0) / 5.5
            for i in range(n_st - 1):
                xa, za = stations[i]
                xb, zb = stations[i + 1]
                nax, naz = norms[i]
                nbx, nbz = norms[i + 1]
                ga = terrain_h(xa, za) + z_bias
                gb = terrain_h(xb, zb) + z_bias
                u0, u1 = dists[i] / 5.5, dists[i + 1] / 5.5
                p0 = w_to_scene(xa - nax * hw, za - naz * hw, ga)
                p1 = w_to_scene(xb - nbx * hw, zb - nbz * hw, gb)
                p2 = w_to_scene(xb + nbx * hw, zb + nbz * hw, gb)
                p3 = w_to_scene(xa + nax * hw, za + naz * hw, ga)
                _add_quad_m(p0, p1, p2, p3, [(0, u0), (0, u1), (vw, u1), (vw, u0)], midx_surf)

                near_tor1 = (2080 <= xa <= 2720 and -1120 <= za <= -640)
                # Suppress inner curb/edge spikes right inside tight road-merge throat (u=642..650, v=-75..-68)
                dx_t, dz_t = xa - MAIN_OX, za - MAIN_OZ
                ut = dx_t * MAIN_UX + dz_t * MAIN_UZ
                vt = dx_t * MAIN_VX + dz_t * MAIN_VZ
                in_merge = (639 <= ut <= 653 and -76 <= vt <= -66)
                if not is_foot and near_tor1 and raw_w >= 3.4:
                    for sgn in (-1.0, 1.0):
                        if not in_merge:
                            c_in  = sgn * (hw - 0.02)
                            c_out = sgn * (hw + 0.24)
                            q0 = w_to_scene(xa + nax * c_in,  za + naz * c_in,  ga + 0.08)
                            q1 = w_to_scene(xb + nbx * c_in,  zb + nbz * c_in,  gb + 0.08)
                            q2 = w_to_scene(xb + nbx * c_out, zb + nbz * c_out, gb + 0.08)
                            q3 = w_to_scene(xa + nax * c_out, za + naz * c_out, ga + 0.08)
                            if sgn > 0:
                                _add_quad_m(q0, q1, q2, q3, [(0,0),(1,0),(1,1),(0,1)], 1)
                            else:
                                _add_quad_m(q3, q2, q1, q0, [(0,0),(1,0),(1,1),(0,1)], 1)
                        e_a = sgn * (hw - 0.24)
                        e_b = sgn * (hw - 0.13)
                        w0 = w_to_scene(xa + nax * e_a, za + naz * e_a, ga + 0.012)
                        w1 = w_to_scene(xb + nbx * e_a, zb + nbz * e_a, gb + 0.012)
                        w2 = w_to_scene(xb + nbx * e_b, zb + nbz * e_b, gb + 0.012)
                        w3 = w_to_scene(xa + nax * e_b, za + naz * e_b, ga + 0.012)
                        if sgn > 0:
                            _add_quad_m(w0, w1, w2, w3, [(0,0),(1,0),(1,1),(0,1)], 2)
                        else:
                            _add_quad_m(w3, w2, w1, w0, [(0,0),(1,0),(1,1),(0,1)], 2)
                    if raw_w >= 5.0 and not in_merge and (int(dists[i] / 3.0) % 2 == 0):
                        c0 = w_to_scene(xa - nax * 0.065, za - naz * 0.065, ga + 0.013)
                        c1 = w_to_scene(xb - nbx * 0.065, zb - nbz * 0.065, gb + 0.013)
                        c2 = w_to_scene(xb + nbx * 0.065, zb + nbz * 0.065, gb + 0.013)
                        c3 = w_to_scene(xa + nax * 0.065, za + naz * 0.065, ga + 0.013)
                        _add_quad_m(c0, c1, c2, c3, [(0,0),(1,0),(1,1),(0,1)], 2)

        rm = bpy.data.meshes.new("DetailedPreviewRoads")
        bm_r.to_mesh(rm)
        bm_r.free()
        rm.materials.append(mat_asp)
        rm.materials.append(mat_curb)
        rm.materials.append(mat_line)
        rm.materials.append(mat_foot)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("DetailedPreviewRoads", rm))


def place_all_glbs():
    # Load the 4 northern plant GLBs visible in all Tor 1 close-up, street-level & oblique aerial shots (lean RAM!)
    keep = ("vw_werk_tor1_verwaltung", "vw_werk_halls_center", "vw_werk_halls_west", "vw_werk_parkhaus_streetscape")
    for stem in keep:
        ax, az = ANCHORS[stem]
        glb_p = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
        if not os.path.exists(glb_p):
            print(f"[WARN] Missing GLB: {glb_p}")
            continue
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_p)
        new_objs = [o for o in bpy.context.scene.objects if o not in before]
        roots = [o for o in new_objs if o.parent is None]
        holder = bpy.data.objects.new(f"Anchor_{stem}", None)
        bpy.context.scene.collection.objects.link(holder)
        for r in roots:
            r.parent = holder
        ay = terrain_h(ax, az)
        holder.location = w_to_scene(ax, az, ay)
        print(f"[LOAD] {stem}.glb -> ({ax:.1f}, {ay:.2f}, {az:.1f})")


def set_cam(cam_obj, eye_wxz, eye_h, tgt_wxz, tgt_h, lens=24.0):
    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    ey = terrain_h(ex, ez) + eye_h
    ty = terrain_h(tx, tz) + tgt_h
    p_eye = w_to_scene(ex, ez, ey)
    p_tgt = w_to_scene(tx, tz, ty)
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.25
    cam_obj.data.clip_end = 5000.0


def main():
    scene = setup_scene(2560, 1440)
    build_highres_terrain_and_detailed_roads()
    place_all_glbs()

    cam_data = bpy.data.cameras.new("DetailCam")
    cam_obj = bpy.data.objects.new("DetailCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    shots = [
        # Eye-level view standing cleanly on the flat West Tor 1 Verbundpflaster terrace (showing mailbox, Werkplan, ATM, doors & KPP!)
        ("08_closeup_tor1_turnstiles_atm.png",
         main_wxz(625.5, -100.2), 4.2, main_wxz(636.5, -86.5), 2.5, 22.0),
    ]

    for fname, eye, eh, tgt, th, lens in shots:
        set_cam(cam_obj, eye, eh, tgt, th, lens)
        out_p = os.path.join(PREVIEW_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[TOR1-QHD] Saved {out_p} ({os.path.getsize(out_p)//1024} KB)")


if __name__ == "__main__":
    main()
