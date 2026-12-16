# -*- coding: utf-8 -*-
"""
Shared DriveSim coordinate helpers, exact 3-zone .fsb terrain interpolation,
materials palette, and genuine 3D architectural primitives for Wave 23:
  1. Edertalsperre 1914 Masonry Gravity Dam & Kraftwerk Hemfurth
  2. Schloss Waldeck & Historic Cliffside Town above Lake Edersee
  3. Bad Wildungen Baroque Schloss Friedrichstein & Alt-Wildungen

Strictly English/German identifiers and comments (ZERO Cyrillic).
Strictly baseline JPEG / PNG textures (0 WebP, 0 Draco, 0 SOF2, 0 stick-trees, 0 static cars).
"""

import os
import sys
import json
import math
import shutil

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
EXPORTS_DIR = os.path.join(SCRIPT_DIR, "exports")
GAME_LANDMARKS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wave23_terrain_grids.json")
OBBS_JSON = os.path.join(SCRIPT_DIR, "wave23_obbs.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "wave23_roads_rails.json")

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
from build_baunatal_buildings import ArchBuilder as _BaseArchBuilder, clear_scene

sys.path.insert(0, SCRIPT_DIR)
from gen_wave23_textures import W23_ATLAS_UVS, generate_all_textures

os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(GAME_LANDMARKS, exist_ok=True)

ANCHORS = {
    "edersee_edertalsperre_dam":            (-23880.0,  7760.0),
    "edersee_schloss_waldeck":              (-24020.0,  5420.0),
    "bad_wildungen_schloss_friedrichstein": (-19080.0, 14290.0),
}

MASKS = {
    "edersee_edertalsperre_dam":            {"minX": -24020.0, "maxX": -23755.0, "minZ":  7565.0, "maxZ":  7945.0},
    "edersee_schloss_waldeck":              {"minX": -24185.0, "maxX": -23650.0, "minZ":  5145.0, "maxZ":  5575.0},
    "bad_wildungen_schloss_friedrichstein": {"minX": -19240.0, "maxX": -18995.0, "minZ": 14135.0, "maxZ": 14415.0},
}

RADII = {
    "edersee_edertalsperre_dam":            2800.0,
    "edersee_schloss_waldeck":              3000.0,
    "bad_wildungen_schloss_friedrichstein": 2400.0,
}


class ArchBuilder(_BaseArchBuilder):
    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        return self.add_poly([p0, p1, p2], uvs, mat_idx, smooth=smooth)

    def add_beam(self, p0, p1, width, height, mat_idx):
        dv = p1 - p0
        length = dv.length
        if length < 1e-4:
            return
        t = dv / length
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.95 else Vector((1.0, 0.0, 0.0))
        r = t.cross(ref).normalized() * (width * 0.5)
        u = r.cross(t).normalized() * (height * 0.5)
        c0, c1, c2, c3 = p0 - r - u, p0 + r - u, p0 + r + u, p0 - r + u
        d0, d1, d2, d3 = p1 - r - u, p1 + r - u, p1 + r + u, p1 - r + u
        uvs = [(0, 0), (max(1.0, length * 0.5), 0), (max(1.0, length * 0.5), 1), (0, 1)]
        uve = [(0, 0), (1, 0), (1, 1), (0, 1)]
        self.add_quad(c0, c1, d1, d0, uvs, mat_idx)
        self.add_quad(c1, c2, d2, d1, uvs, mat_idx)
        self.add_quad(c2, c3, d3, d2, uvs, mat_idx)
        self.add_quad(c3, c0, d0, d3, uvs, mat_idx)
        self.add_quad(c3, c2, c1, c0, uve, mat_idx)
        self.add_quad(d0, d1, d2, d3, uve, mat_idx)

    def add_textured_cyl(self, p0, p1, r0, r1, segs, mat_side, mat_cap=None, uv_scale=4.0, cap_top=True, cap_bot=False, smooth=True):
        dv = p1 - p0
        h = dv.length
        if h < 1e-4 or segs < 3:
            return
        t = dv / h
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.95 else Vector((1.0, 0.0, 0.0))
        u_ax = ref.cross(t).normalized()
        v_ax = t.cross(u_ax).normalized()
        circ = 2.0 * math.pi * max(r0, r1, 0.25)
        u_tot = max(1.0, circ / uv_scale)
        v_tot = max(0.25, h / uv_scale)
        ring0, ring1 = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            dvec = u_ax * math.cos(ang) + v_ax * math.sin(ang)
            ring0.append(p0 + dvec * r0)
            ring1.append(p1 + dvec * r1)
        for i in range(segs):
            j = (i + 1) % segs
            ua = (i / segs) * u_tot
            ub = ((i + 1) / segs) * u_tot
            if r1 < 0.05:
                self.add_tri(ring0[i], ring0[j], p1, [(ua, 0.0), (ub, 0.0), (0.5 * (ua + ub), v_tot)], mat_side, smooth=smooth)
            else:
                self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], [(ua, 0.0), (ub, 0.0), (ub, v_tot), (ua, v_tot)], mat_side, smooth=smooth)
        if mat_cap is None:
            mat_cap = mat_side
        if cap_top and r1 >= 0.05:
            uvs_t = [(0.5 + math.cos(2.0 * math.pi * i / segs) * r1 / uv_scale,
                      0.5 + math.sin(2.0 * math.pi * i / segs) * r1 / uv_scale) for i in range(segs)]
            self.add_poly(ring1, uvs_t, mat_cap, smooth=False)
        if cap_bot and r0 >= 0.05:
            uvs_b = [(0.5 + math.cos(2.0 * math.pi * i / segs) * r0 / uv_scale,
                      0.5 + math.sin(2.0 * math.pi * i / segs) * r0 / uv_scale) for i in range(segs)]
            self.add_poly(list(reversed(ring0)), list(reversed(uvs_b)), mat_cap, smooth=False)

    def add_lathe(self, base_pt, profile_rz, segs, mat_side, uv_scale=3.0, smooth=True):
        rings = []
        for r, dz in profile_rz:
            ring = [base_pt + Vector((math.cos(2.0 * math.pi * i / segs) * r,
                                      math.sin(2.0 * math.pi * i / segs) * r, dz)) for i in range(segs)]
            rings.append((r, dz, ring))
        for k in range(len(rings) - 1):
            r0, z0, ring0 = rings[k]
            r1, z1, ring1 = rings[k + 1]
            v0, v1 = z0 / uv_scale, z1 / uv_scale
            u_tot = max(1.0, 2.0 * math.pi * max(r0, r1, 0.3) / uv_scale)
            for i in range(segs):
                j = (i + 1) % segs
                ua, ub = (i / segs) * u_tot, ((i + 1) / segs) * u_tot
                if r1 < 0.05:
                    self.add_tri(ring0[i], ring0[j], base_pt + Vector((0, 0, z1)), [(ua, v0), (ub, v0), (0.5 * (ua + ub), v1)], mat_side, smooth=smooth)
                elif r0 < 0.05:
                    self.add_tri(base_pt + Vector((0, 0, z0)), ring1[j], ring1[i], [(0.5 * (ua + ub), v0), (ub, v1), (ua, v1)], mat_side, smooth=smooth)
                else:
                    self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], mat_side, smooth=smooth)


with open(TERRAIN_JSON, "r") as _tf:
    _TGRIDS = json.load(_tf)


def _sample_grid(tg, wx, wz):
    fx = (wx - tg["x0"]) / tg["step"]
    fz = (wz - tg["z0"]) / tg["step"]
    nx, nz = tg["nx"], tg["nz"]
    ix = max(0, min(nx - 2, int(math.floor(fx))))
    iz = max(0, min(nz - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - ix))
    tz = max(0.0, min(1.0, fz - iz))
    H = tg["heights"]
    h00, h10 = H[iz][ix], H[iz][ix + 1]
    h01, h11 = H[iz + 1][ix], H[iz + 1][ix + 1]
    if tx + tz <= 1.0:
        return h00 + (h10 - h00) * tx + (h01 - h00) * tz
    return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


def terrain_h(wx, wz, zone=None):
    if zone and zone in _TGRIDS:
        return _sample_grid(_TGRIDS[zone], wx, wz)
    for tg in _TGRIDS.values():
        x1 = tg["x0"] + (tg["nx"] - 1) * tg["step"]
        z1 = tg["z0"] + (tg["nz"] - 1) * tg["step"]
        if tg["x0"] <= wx <= x1 and tg["z0"] <= wz <= z1:
            return _sample_grid(tg, wx, wz)
    return 250.0


def ensure_textures():
    if not os.path.exists(os.path.join(TEX_DIR, "w23_signage_atlas.png")):
        generate_all_textures()


class LocalFrame:
    def __init__(self, anchor_x, anchor_z, zone):
        self.ax = anchor_x
        self.az = anchor_z
        self.zone = zone
        self.ay = terrain_h(anchor_x, anchor_z, zone)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx, wz, extra_y=0.0):
        return self.pt(wx, wz, terrain_h(wx, wz, self.zone) + extra_y)


class LocalRot:
    def __init__(self, fr, cx, cz, deg=0.0):
        self.fr = fr
        self.cx = cx
        self.cz = cz
        rad = math.radians(deg)
        self.ux, self.uz = math.cos(rad), math.sin(rad)
        self.vx, self.vz = -math.sin(rad), math.cos(rad)
        self.eu = Vector((self.ux, -self.uz, 0.0)).normalized()
        self.ev = Vector((self.vx, -self.vz, 0.0)).normalized()
        self.ez = Vector((0.0, 0.0, 1.0))

    def wxz(self, u, v):
        return (self.cx + u * self.ux + v * self.vx,
                self.cz + u * self.uz + v * self.vz)

    def pt(self, u, v, wy):
        wx, wz = self.wxz(u, v)
        return self.fr.pt(wx, wz, wy)

    def min_max_h(self, u0, u1, v0, v1):
        hs = [terrain_h(*self.wxz(u, v), self.fr.zone)
              for u in (u0, 0.5 * (u0 + u1), u1)
              for v in (v0, 0.5 * (v0 + v1), v1)]
        return min(hs), max(hs), sum(hs) / len(hs)

    def box(self, ab, u0, u1, v0, v1, y_bot, y_top, mat_side, mat_top=None, uv_scale=4.5, skip_bot=True, skip_top=False):
        if mat_top is None:
            mat_top = mat_side
        p00_b, p10_b, p11_b, p01_b = self.pt(u0, v0, y_bot), self.pt(u1, v0, y_bot), self.pt(u1, v1, y_bot), self.pt(u0, v1, y_bot)
        p00_t, p10_t, p11_t, p01_t = self.pt(u0, v0, y_top), self.pt(u1, v0, y_top), self.pt(u1, v1, y_top), self.pt(u0, v1, y_top)
        du, dv, dh = abs(u1 - u0) / uv_scale, abs(v1 - v0) / uv_scale, abs(y_top - y_bot) / uv_scale
        ab.add_quad(p10_b, p00_b, p00_t, p10_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)
        ab.add_quad(p01_b, p11_b, p11_t, p01_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)
        ab.add_quad(p11_b, p10_b, p10_t, p11_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)
        ab.add_quad(p00_b, p01_b, p01_t, p00_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)
        if not skip_top:
            ab.add_quad(p01_t, p11_t, p10_t, p00_t, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)
        if not skip_bot:
            ab.add_quad(p00_b, p10_b, p11_b, p01_b, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)


# Material palette indices
(M_DAM_STONE, M_CASTLE, M_FACHWERK, M_BAROQUE, M_OCHRE, M_CREAM, M_TERRA,
 M_RSLATE, M_RCLAY, M_COPPER, M_FOAM, M_COBBLE, M_CONC, M_ATLAS,
 M_WHITE, M_DARK, M_STEEL, M_GLASS, M_GOLD, M_WATER, M_WOOD, M_RED, M_BLUE) = range(23)


def _img_mat(name, diff_file, nor_file=None, roughness=0.78, metallic=0.0, spec=0.34, nor_strength=0.72):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    t_diff = nt.nodes.new("ShaderNodeTexImage")
    t_diff.image = bpy.data.images.load(os.path.join(TEX_DIR, diff_file), check_existing=True)
    nt.links.new(t_diff.outputs["Color"], bsdf.inputs["Base Color"])
    if nor_file:
        np_p = os.path.join(TEX_DIR, nor_file)
        if os.path.exists(np_p):
            t_n = nt.nodes.new("ShaderNodeTexImage")
            t_n.image = bpy.data.images.load(np_p, check_existing=True)
            t_n.image.colorspace_settings.name = "Non-Color"
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = nor_strength
            nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _solid_mat(name, rgba, roughness=0.55, metallic=0.0, spec=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def make_w23_materials():
    return [
        _img_mat("W23_DamStone",   "w23_dam_greywacke.jpg",  "w23_dam_greywacke_nor.jpg", 0.86, 0.0, 0.22, 0.85),
        _img_mat("W23_CastleStone","w23_castle_stone.jpg",   "w23_castle_stone_nor.jpg",  0.86, 0.0, 0.22, 0.82),
        _img_mat("W23_Fachwerk",   "w23_fachwerk.jpg",       "w23_fachwerk_nor.jpg",      0.78, 0.0, 0.24, 0.72),
        _img_mat("W23_Baroque",    "w23_baroque_gold.jpg",   "w23_stucco_nor.jpg",        0.78, 0.0, 0.24, 0.45),
        _img_mat("W23_Ochre",      "w23_waldeck_ochre.jpg",  "w23_stucco_nor.jpg",        0.80, 0.0, 0.24, 0.45),
        _img_mat("W23_Cream",      "w23_cream.jpg",          "w23_stucco_nor.jpg",        0.80, 0.0, 0.24, 0.45),
        _img_mat("W23_Terra",      "w23_terra_brick.jpg",    "w23_stucco_nor.jpg",        0.80, 0.0, 0.24, 0.55),
        _img_mat("W23_RoofSlate",  "w23_roof_slate.jpg",     "w23_roof_nor.jpg",          0.66, 0.05, 0.36, 0.80),
        _img_mat("W23_RoofClay",   "w23_roof_clay.jpg",      "w23_roof_nor.jpg",          0.74, 0.0, 0.28, 0.80),
        _img_mat("W23_Copper",     "w23_copper.jpg",         None,                        0.40, 0.50, 0.56),
        _img_mat("W23_Foam",       "w23_waterfall_foam.jpg", None,                        0.26, 0.0, 0.65),
        _img_mat("W23_Cobble",     "w23_cobble.jpg",         "w23_concrete_nor.jpg",      0.86, 0.0, 0.22, 0.65),
        _img_mat("W23_Concrete",   "w23_concrete.jpg",       "w23_concrete_nor.jpg",      0.84, 0.0, 0.22, 0.60),
        _img_mat("W23_Atlas",      "w23_signage_atlas.png",  None,                        0.38, 0.0, 0.44),
        _solid_mat("W23_White",    (0.95, 0.95, 0.93, 1.0),  0.46, 0.0, 0.40),
        _solid_mat("W23_Dark",     (0.10, 0.11, 0.13, 1.0),  0.50, 0.35, 0.42),
        _solid_mat("W23_Steel",    (0.68, 0.70, 0.73, 1.0),  0.32, 0.78, 0.60),
        _solid_mat("W23_Glass",    (0.08, 0.16, 0.26, 1.0),  0.08, 0.18, 0.88),
        _solid_mat("W23_Gold",     (0.88, 0.70, 0.18, 1.0),  0.26, 0.85, 0.68),
        _solid_mat("W23_Water",    (0.08, 0.28, 0.34, 1.0),  0.09, 0.0, 0.90),
        _solid_mat("W23_Wood",     (0.38, 0.22, 0.12, 1.0),  0.80, 0.0, 0.18),
        _solid_mat("W23_Red",      (0.76, 0.14, 0.14, 1.0),  0.44, 0.0, 0.44),
        _solid_mat("W23_Blue",     (0.08, 0.32, 0.68, 1.0),  0.40, 0.0, 0.46),
    ]


def export_w23_glb(ab, mats, obj_name, stem, jpeg_q=76):
    glb_game = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
    glb_local = os.path.join(EXPORTS_DIR, f"{stem}.glb")
    blend_local = os.path.join(EXPORTS_DIR, f"{stem}.blend")

    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()

    used = sorted({p.material_index for p in mesh.polygons})
    remap = {old: new for new, old in enumerate(used)}
    for idx in used:
        mesh.materials.append(mats[idx])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]

    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.wm.save_as_mainfile(filepath=blend_local)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=glb_game,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_image_quality=jpeg_q,
        export_apply=True,
    )
    shutil.copy2(glb_game, glb_local)
    kb = os.path.getsize(glb_game) / 1024.0
    print(f"[EXPORT] {stem:42s}: {tris:6d} tris | {len(used):2d} mats | {kb:7.1f} KB -> {glb_game}")
    if kb > 3450.0:
        print(f"  [ERROR] {stem}.glb exceeds 3.45 MB limit ({kb:.1f} KB)!")
    return tris, kb


def add_sign_plate(ab, center, face_dir, up_vec, w, h, key, mat_atlas=M_ATLAS, mat_back=M_DARK, thickness=0.06, double_sided=False):
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized() * (w * 0.5)
    uh = u * (h * 0.5)
    u0, v0, u1, v1 = W23_ATLAS_UVS[key]
    f0, f1, f2, f3 = (center - r - uh + n * (thickness * 0.5), center + r - uh + n * (thickness * 0.5),
                      center + r + uh + n * (thickness * 0.5), center - r + uh + n * (thickness * 0.5))
    ab.add_quad(f0, f1, f2, f3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    b0, b1, b2, b3 = (center + r - uh - n * (thickness * 0.5), center - r - uh - n * (thickness * 0.5),
                      center - r + uh - n * (thickness * 0.5), center + r + uh - n * (thickness * 0.5))
    ab.add_quad(b0, b1, b2, b3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if double_sided else [(0, 0), (1, 0), (1, 1), (0, 1)],
                mat_atlas if double_sided else mat_back)
    ab.add_quad(b1, f0, f3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f1, b0, b3, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f3, f2, b3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(b1, b0, f1, f0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def add_recessed_window(ab, lr, side, pos_along, z0, z1, win_w, wall_coord,
                        mat_frame=M_WHITE, mat_glass=M_GLASS, mat_sill=M_CONC, reveal=0.22,
                        proud_box=False):
    hw, h, fr_t = win_w * 0.5, z1 - z0, 0.09
    if side == "N":
        p0, nv = lr.pt(pos_along, wall_coord, z0), -lr.ev
    elif side == "S":
        p0, nv = lr.pt(pos_along, wall_coord, z0), lr.ev
    elif side == "W":
        p0, nv = lr.pt(wall_coord, pos_along, z0), -lr.eu
    else:
        p0, nv = lr.pt(wall_coord, pos_along, z0), lr.eu
    uv = lr.ez
    tv = uv.cross(nv).normalized()

    def q(dt, du, dn):
        return p0 + tv * dt + uv * du + nv * dn

    def fn(t0, t1, u0, u1, n_v, m):
        ab.add_quad(q(t0, u0, n_v), q(t1, u0, n_v), q(t1, u1, n_v), q(t0, u1, n_v), [(0, 0), (1, 0), (1, 1), (0, 1)], m)

    def ftp(t_v, u0, u1, n0, n1, m):
        ab.add_quad(q(t_v, u0, n1), q(t_v, u0, n0), q(t_v, u1, n0), q(t_v, u1, n1), [(0, 0), (1, 0), (1, 1), (0, 1)], m)

    def ftn(t_v, u0, u1, n0, n1, m):
        ab.add_quad(q(t_v, u0, n0), q(t_v, u0, n1), q(t_v, u1, n1), q(t_v, u1, n0), [(0, 0), (1, 0), (1, 1), (0, 1)], m)

    def fup(t0, t1, u_v, n0, n1, m):
        ab.add_quad(q(t0, u_v, n1), q(t1, u_v, n1), q(t1, u_v, n0), q(t0, u_v, n0), [(0, 0), (1, 0), (1, 1), (0, 1)], m)

    def fun(t0, t1, u_v, n0, n1, m):
        ab.add_quad(q(t0, u_v, n0), q(t1, u_v, n0), q(t1, u_v, n1), q(t0, u_v, n1), [(0, 0), (1, 0), (1, 1), (0, 1)], m)

    n_back, n_gl, n_fr, n_sill = (0.0, 0.03, reveal + 0.03, reveal + 0.14) if proud_box else (-reveal, -reveal + 0.04, 0.03, 0.14)
    fn(-hw + fr_t, hw - fr_t, 0.02, h - fr_t, n_gl, mat_glass)
    fn(-hw, -hw + fr_t, 0.02, h, n_fr, mat_frame)
    ftp(-hw + fr_t, 0.02, h - fr_t, n_back, n_fr, mat_frame)
    fn(hw - fr_t, hw, 0.02, h, n_fr, mat_frame)
    ftn(hw - fr_t, 0.02, h - fr_t, n_back, n_fr, mat_frame)
    if proud_box:
        ftn(-hw, 0.02, h, n_back, n_fr, mat_frame)
        ftp(hw, 0.02, h, n_back, n_fr, mat_frame)
        fup(-hw, hw, h, n_back, n_fr, mat_frame)
    fn(-hw + fr_t, hw - fr_t, h - fr_t, h, n_fr, mat_frame)
    fun(-hw + fr_t, hw - fr_t, h - fr_t, n_back, n_fr, mat_frame)
    fn(-0.04, 0.04, 0.02, h - fr_t, n_fr - 0.02, mat_frame)
    sw = hw + 0.09
    fup(-sw, sw, 0.02, n_back, n_sill, mat_sill)
    fn(-sw, sw, -0.11, 0.02, n_sill, mat_sill)


def add_hillside_house(ab, fr, obb, rng, fachwerk_prob=0.58, shop_key=None, max_floors=4, skirt=6.5):
    """Hillside Hessian Fachwerk or spa villa w/ deep slope skirts (-6.5m) & 22cm 3D recessed windows."""
    cx, cz, lu, lv, deg = obb["cx"], obb["cz"], obb["lu"], obb["lv"], obb["deg"]
    if lv > lu:
        lu, lv = lv, lu
        deg = deg + 90.0
    lr = LocalRot(fr, cx, cz, deg)
    hu, hv = lu * 0.5, lv * 0.5
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)

    h_eave = max(3.6, min(max_floors * 3.05, obb["h_med"]))
    floors = max(1, min(max_floors, int(round(h_eave / 3.05))))
    eave_y = y_avg + floors * 3.05 + 0.60
    plinth_y = y_max + 0.72
    is_fw = (rng.random() < fachwerk_prob and floors <= 3 and lu <= 28.0)

    mat_wall = M_FACHWERK if is_fw else rng.choice([M_CREAM, M_OCHRE, M_BAROQUE])
    mat_roof = M_RSLATE if rng.random() < 0.55 else M_RCLAY
    if is_fw and floors >= 2:
        lr.box(ab, -hu - 0.08, hu + 0.08, -hv - 0.08, hv + 0.08, y_min - skirt, plinth_y + 2.75, M_CASTLE, M_CONC, 4.5)
        lr.box(ab, -hu - 0.20, hu + 0.20, -hv - 0.20, hv + 0.20, plinth_y + 2.65, plinth_y + 3.02, M_WOOD, M_WOOD, 3.0)
        lr.box(ab, -hu - 0.12, hu + 0.12, -hv - 0.12, hv + 0.12, plinth_y + 2.95, eave_y, M_FACHWERK, mat_roof, 4.0)
    else:
        lr.box(ab, -hu - 0.10, hu + 0.10, -hv - 0.10, hv + 0.10, y_min - skirt, plinth_y, M_CASTLE, M_CONC, 4.5)
        lr.box(ab, -hu, hu, -hv, hv, plinth_y, eave_y, mat_wall, mat_roof, 4.6)

    win_pitch = 5.6 if lu >= 18.0 else 4.5
    n_wu = max(1, min(4, int((lu - 2.0) / win_pitch)))
    step_u = (lu - 2.0) / n_wu
    win_w = min(1.55, step_u * 0.42)
    fl_h = (eave_y - plinth_y) / float(floors)
    ov = 0.12 if (is_fw and floors >= 2) else 0.0
    for fl in range(floors):
        wz0 = plinth_y + fl * fl_h + 0.72
        wz1 = min(plinth_y + (fl + 1) * fl_h - 0.42, wz0 + 1.48)
        if wz1 - wz0 < 0.60:
            continue
        wc_n = -(hv + (ov if fl >= 1 else 0.0))
        wc_s = hv + (ov if fl >= 1 else 0.0)
        for k in range(n_wu):
            uk = -hu + 1.0 + (k + 0.5) * step_u
            add_recessed_window(ab, lr, "N", uk, wz0, wz1, win_w, wc_n, M_WHITE, M_GLASS, M_CONC, 0.20, proud_box=True)
            add_recessed_window(ab, lr, "S", uk, wz0, wz1, win_w, wc_s, M_WHITE, M_GLASS, M_CONC, 0.20, proud_box=True)

    if shop_key and lu >= 9.0:
        sw = min(9.0, lu * 0.62)
        add_sign_plate(ab, lr.pt(0.0, hv + 0.22, plinth_y + 2.55), lr.ev, lr.ez, sw, 1.32, shop_key, M_ATLAS, M_DARK, 0.08)

    ridge_h = max(2.4, min(5.0, lv * 0.36))
    ru, rv = hu + ov + 0.46, hv + ov + 0.46
    n0, n1 = lr.pt(-ru, -rv, eave_y - 0.14), lr.pt(ru, -rv, eave_y - 0.14)
    s0, s1 = lr.pt(-ru, rv, eave_y - 0.14), lr.pt(ru, rv, eave_y - 0.14)
    r0, r1 = lr.pt(-ru, 0.0, eave_y + ridge_h), lr.pt(ru, 0.0, eave_y + ridge_h)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (lu / 3.0, 0), (lu / 3.0, 2.4), (0, 2.4)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (lu / 3.0, 0), (lu / 3.0, 2.4), (0, 2.4)], mat_roof)
    ab.add_tri(lr.pt(-(hu + ov), -(hv + ov), eave_y), lr.pt(-(hu + ov), hv + ov, eave_y), lr.pt(-(hu + ov), 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_wall)
    ab.add_tri(lr.pt(hu + ov, hv + ov, eave_y), lr.pt(hu + ov, -(hv + ov), eave_y), lr.pt(hu + ov, 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_wall)
