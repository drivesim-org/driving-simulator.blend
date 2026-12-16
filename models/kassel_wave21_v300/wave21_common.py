# -*- coding: utf-8 -*-
"""
Shared DriveSim coordinate helpers, exact 3-zone .fsb terrain interpolation,
materials palette, and genuine 3D Hessian architectural primitives for Wave 21:
  1. Hofgeismar Historic Old Town (Altstaedter Kirche St. Marien, 1595 Rathaus, Marktplatz, Apothekenmuseum)
  2. Wolfhagen Historic Half-Timbered Town (1657 Renaissance Rathaus, Gothic St. Anna, Maerchenbrunnen)
  3. Niestetal-Sandershausen (Ev. Kirche Sandershausen Welsche Haube, Rathaus Niestetal, NVV Bus 30/32/52)

Strictly English/German identifiers and comments (ZERO Cyrillic).
Strictly baseline JPEG / PNG textures (0 WebP, 0 Draco, 0 SOF2, 0 placeholder vehicles).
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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wave21_terrain_grids.json")
OBBS_JSON = os.path.join(SCRIPT_DIR, "wave21_obbs.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "wave21_roads_rails.json")

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models")
import kvg_dfi_helper as kdfi
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
from build_baunatal_buildings import ArchBuilder as _BaseArchBuilder, clear_scene

sys.path.insert(0, SCRIPT_DIR)
from gen_wave21_textures import W21_ATLAS_UVS, generate_all_textures

os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(GAME_LANDMARKS, exist_ok=True)

ANCHORS = {
    "hofgeismar_altstadt_marktplatz": (-1685.0, -27045.0),
    "wolfhagen_altstadt_rathaus":     (-16250.0,  -7990.0),
    "niestetal_sandershausen_fulda":  ( 10390.0,  -7738.0),
    "niestetal_rathaus_plaza":        ( 10120.0,  -7530.0),
}

MASKS = {
    "hofgeismar_altstadt_marktplatz": {"minX":  -1825.0, "maxX":  -1555.0, "minZ": -27175.0, "maxZ": -26935.0},
    "wolfhagen_altstadt_rathaus":     {"minX": -16375.0, "maxX": -16115.0, "minZ":  -8125.0, "maxZ":  -7865.0},
    "niestetal_sandershausen_fulda":  {"minX":  10315.0, "maxX":  10465.0, "minZ":  -7795.0, "maxZ":  -7680.0},
    "niestetal_rathaus_plaza":        {"minX":  10065.0, "maxX":  10162.0, "minZ":  -7578.0, "maxZ":  -7482.0},
}

RADII = {
    "hofgeismar_altstadt_marktplatz": 1350.0,
    "wolfhagen_altstadt_rathaus":     1350.0,
    "niestetal_sandershausen_fulda":  1200.0,
    "niestetal_rathaus_plaza":        1100.0,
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
        """Revolved architectural profile [(r, dz), ...] for Baroque Welsche Haube onion domes & bells!"""
        rings = []
        for r, dz in profile_rz:
            ring = []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ring.append(base_pt + Vector((math.cos(ang) * r, math.sin(ang) * r, dz)))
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
    return 180.0


_ROAD_SEGS_BY_ZONE = {}
if os.path.exists(ROADS_RAILS_JSON):
    with open(ROADS_RAILS_JSON, "r") as _rf:
        _RR = json.load(_rf)
        for _zk, _rds in _RR.get("roads", {}).items():
            segs = []
            for _rd in _rds:
                _pts = _rd.get("pts", [])
                for _k in range(len(_pts) - 1):
                    segs.append((_pts[_k][0], _pts[_k][2], _pts[_k + 1][0], _pts[_k + 1][2], float(_rd.get("w", 6.0))))
            _ROAD_SEGS_BY_ZONE[_zk] = segs


def min_road_dist(wx, wz, zone):
    best = 1e9
    for x0, z0, x1, z1, rw in _ROAD_SEGS_BY_ZONE.get(zone, []):
        dx, dz = x1 - x0, z1 - z0
        l2 = dx * dx + dz * dz
        if l2 < 1e-4 or l2 > 250000.0:
            continue
        t = max(0.0, min(1.0, ((wx - x0) * dx + (wz - z0) * dz) / l2))
        d = math.hypot(wx - (x0 + t * dx), wz - (z0 + t * dz)) - rw * 0.5
        if d < best:
            best = d
    return best


def ensure_textures():
    if not os.path.exists(os.path.join(TEX_DIR, "w21_signage_atlas.png")):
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

    def g_pt(self, u, v, extra=0.0):
        wx, wz = self.wxz(u, v)
        return self.fr.terrain_pt(wx, wz, extra)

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
(M_FW_BURG, M_FW_DARK, M_GOTHIC, M_REDSTONE, M_HOF_OCHRE, M_BAROQUE, M_CREAM, M_SAGE,
 M_RCLAY, M_RSLATE, M_COPPER, M_COBBLE, M_CONC, M_GRASS, M_ATLAS,
 M_WHITE, M_DARK, M_STEEL, M_GLASS, M_GOLD, M_WATER, M_WOOD, M_RED,
 M_BLUE, M_YELLOW, M_BARK, M_LEAF1, M_LEAF2, M_PINE) = range(29)


def _img_mat(name, diff_file, nor_file=None, roughness=0.76, metallic=0.0, spec=0.34, alpha=False, nor_strength=0.7):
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
    if alpha:
        nt.links.new(t_diff.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.blend_method = "CLIP" if hasattr(mat, "blend_method") else "HASHED"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.45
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


def make_w21_materials():
    return [
        _img_mat("W21_FWBurg",      "w21_fachwerk_burgundy.jpg", "w21_fachwerk_nor.jpg",         0.78, 0.0, 0.24, False, 0.72),
        _img_mat("W21_FWDark",      "w21_fachwerk_dark.jpg",     "w21_fachwerk_dark_nor.jpg",    0.78, 0.0, 0.24, False, 0.72),
        _img_mat("W21_GothicStone", "w21_gothic_sandstone.jpg",  "w21_gothic_sandstone_nor.jpg", 0.85, 0.0, 0.22, False, 0.80),
        _img_mat("W21_RedStone",    "w21_red_sandstone.jpg",     "w21_red_sandstone_nor.jpg",    0.84, 0.0, 0.22, False, 0.78),
        _img_mat("W21_HofOchre",    "w21_hof_ochre.jpg",         "w21_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("W21_BaroqueYel",  "w21_baroque_yellow.jpg",    "w21_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("W21_Cream",       "w21_cream.jpg",             "w21_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("W21_Sage",        "w21_sage.jpg",              "w21_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("W21_RoofClay",    "w21_roof_clay.jpg",         "w21_roof_nor.jpg",             0.74, 0.0, 0.28, False, 0.80),
        _img_mat("W21_RoofSlate",   "w21_roof_slate.jpg",        "w21_roof_nor.jpg",             0.66, 0.05, 0.36, False, 0.80),
        _img_mat("W21_Copper",      "w21_copper.jpg",            None,                           0.40, 0.50, 0.56),
        _img_mat("W21_Cobble",      "w21_cobble.jpg",            "w21_concrete_nor.jpg",         0.86, 0.0, 0.22, False, 0.65),
        _img_mat("W21_Concrete",    "w21_concrete.jpg",          "w21_concrete_nor.jpg",         0.84, 0.0, 0.22, False, 0.60),
        _img_mat("W21_Grass",       "w21_grass.jpg",             None,                           0.92, 0.0, 0.12),
        _img_mat("W21_Atlas",       "w21_signage_atlas.png",     None,                           0.38, 0.0, 0.44),
        _solid_mat("W21_White",     (0.94, 0.94, 0.92, 1.0),     0.46, 0.0, 0.40),
        _solid_mat("W21_Dark",      (0.11, 0.12, 0.14, 1.0),     0.50, 0.35, 0.42),
        _solid_mat("W21_Steel",     (0.68, 0.70, 0.73, 1.0),     0.32, 0.78, 0.60),
        _solid_mat("W21_Glass",     (0.08, 0.16, 0.26, 1.0),     0.08, 0.18, 0.88),
        _solid_mat("W21_Gold",      (0.88, 0.70, 0.18, 1.0),     0.26, 0.85, 0.68),
        _solid_mat("W21_Water",     (0.10, 0.38, 0.48, 1.0),     0.10, 0.0, 0.88),
        _solid_mat("W21_Wood",      (0.38, 0.22, 0.12, 1.0),     0.80, 0.0, 0.18),
        _solid_mat("W21_Red",       (0.76, 0.14, 0.14, 1.0),     0.44, 0.0, 0.44),
        _solid_mat("W21_Blue",      (0.08, 0.32, 0.68, 1.0),     0.40, 0.0, 0.46),
        _solid_mat("W21_Yellow",    (0.94, 0.76, 0.10, 1.0),     0.42, 0.0, 0.44),
        _img_mat("W21_Bark",        "w21_bark.jpg",              None,                           0.92, 0.0, 0.10),
        _img_mat("W21_LeafDeep",    "w21_leaf_deep.png",         None,                           0.76, 0.0, 0.18, alpha=True),
        _img_mat("W21_LeafSun",     "w21_leaf_sun.png",          None,                           0.76, 0.0, 0.18, alpha=True),
        _img_mat("W21_Pine",        "w21_pine.png",              None,                           0.80, 0.0, 0.15, alpha=True),
    ]


def export_w21_glb(ab, mats, obj_name, stem, jpeg_q=76):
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
    print(f"[EXPORT] {stem:38s}: {tris:6d} tris | {len(used):2d} mats | {kb:7.1f} KB -> {glb_game}")
    if kb > 3500.0:
        print(f"  [ERROR] {stem}.glb exceeds 3.5 MB limit ({kb:.1f} KB)!")
    return tris, kb


def add_sign_plate(ab, center, face_dir, up_vec, w, h, key, mat_atlas=M_ATLAS, mat_back=M_DARK, thickness=0.06, double_sided=False):
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized() * (w * 0.5)
    uh = u * (h * 0.5)
    u0, v0, u1, v1 = W21_ATLAS_UVS[key]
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


def add_hessian_fachwerk_house(ab, fr, obb, rng, fachwerk_prob=0.72, burgundy_prob=0.38, shop_key=None, max_floors=4):
    """Authentic medieval stone-base + overhanging 3D Hessian Fachwerk (burgundy or dark oak) or town house."""
    cx, cz, lu, lv, deg = obb["cx"], obb["cz"], obb["lu"], obb["lv"], obb["deg"]
    if lv > lu:
        lu, lv = lv, lu
        deg = deg + 90.0
    lr = LocalRot(fr, cx, cz, deg)
    hu, hv = lu * 0.5, lv * 0.5
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)

    h_eave = max(3.6, min(max_floors * 3.05, obb["h_med"]))
    floors = max(1, min(max_floors, int(round(h_eave / 3.05))))
    eave_y = y_avg + floors * 3.05 + 0.55
    plinth_y = y_max + 0.72
    is_fw = (rng.random() < fachwerk_prob and floors <= 4 and lu <= 30.0)

    fw_mat = M_FW_BURG if rng.random() < burgundy_prob else M_FW_DARK
    mat_wall = fw_mat if is_fw else rng.choice([M_CREAM, M_HOF_OCHRE, M_BAROQUE, M_SAGE])
    mat_roof = M_RCLAY if (is_fw or rng.random() < 0.70) else M_RSLATE
    mat_fr = M_WHITE if is_fw else M_WHITE

    if is_fw and floors >= 2:
        # Stone ground story + overhanging cantilevered timber jetty belt + Fachwerk upper stories!
        st_m = M_GOTHIC if rng.random() < 0.6 else M_REDSTONE
        lr.box(ab, -hu - 0.08, hu + 0.08, -hv - 0.08, hv + 0.08, y_min - 4.0, plinth_y + 2.85, st_m, M_CONC, 4.5)
        lr.box(ab, -hu - 0.22, hu + 0.22, -hv - 0.22, hv + 0.22, plinth_y + 2.75, plinth_y + 3.12, M_WOOD, M_WOOD, 3.0)
        lr.box(ab, -hu - 0.14, hu + 0.14, -hv - 0.14, hv + 0.14, plinth_y + 3.05, eave_y, fw_mat, mat_roof, 4.0)
    else:
        lr.box(ab, -hu - 0.10, hu + 0.10, -hv - 0.10, hv + 0.10, y_min - 4.0, plinth_y, M_GOTHIC, M_CONC, 4.5)
        lr.box(ab, -hu, hu, -hv, hv, plinth_y, eave_y, mat_wall, mat_roof, 4.6)

    win_pitch = 5.6 if lu >= 18.0 else 4.5
    n_wu = max(1, min(4, int((lu - 2.0) / win_pitch)))
    step_u = (lu - 2.0) / n_wu
    win_w = min(1.55, step_u * 0.42)
    fl_h = (eave_y - plinth_y) / float(floors)
    ov = 0.14 if (is_fw and floors >= 2) else 0.0
    for fl in range(floors):
        wz0 = plinth_y + fl * fl_h + 0.72
        wz1 = min(plinth_y + (fl + 1) * fl_h - 0.42, wz0 + 1.48)
        if wz1 - wz0 < 0.60:
            continue
        wc_n = -(hv + (ov if fl >= 1 else 0.0))
        wc_s = hv + (ov if fl >= 1 else 0.0)
        for k in range(n_wu):
            uk = -hu + 1.0 + (k + 0.5) * step_u
            add_recessed_window(ab, lr, "N", uk, wz0, wz1, win_w, wc_n, mat_fr, M_GLASS, M_CONC, 0.20, proud_box=True)
            add_recessed_window(ab, lr, "S", uk, wz0, wz1, win_w, wc_s, mat_fr, M_GLASS, M_CONC, 0.20, proud_box=True)
        if lv >= 7.5 and floors <= 3:
            add_recessed_window(ab, lr, "W", 0.0, wz0, wz1, min(1.25, lv * 0.24), -(hu + (ov if fl >= 1 else 0.0)), mat_fr, M_GLASS, M_CONC, 0.20, proud_box=True)
            add_recessed_window(ab, lr, "E", 0.0, wz0, wz1, min(1.25, lv * 0.24), hu + (ov if fl >= 1 else 0.0), mat_fr, M_GLASS, M_CONC, 0.20, proud_box=True)

    if shop_key and lu >= 9.0:
        sw = min(9.4, lu * 0.62)
        for sgn_v in (-1.0, 1.0):
            nv = lr.ev * sgn_v
            add_sign_plate(ab, lr.pt(0.0, sgn_v * (hv + 0.22), plinth_y + 2.55), nv, lr.ez, sw, 1.32, shop_key, M_ATLAS, M_DARK, 0.08)
            u0_a, v0_a, u1_a, v1_a = W21_ATLAS_UVS["striped_awning"]
            a0, a1 = lr.pt(-sw * 0.44, sgn_v * (hv + 0.10), plinth_y + 1.98), lr.pt(sw * 0.44, sgn_v * (hv + 0.10), plinth_y + 1.98)
            a2, a3 = lr.pt(sw * 0.44, sgn_v * (hv + 1.55), plinth_y + 1.45), lr.pt(-sw * 0.44, sgn_v * (hv + 1.55), plinth_y + 1.45)
            if sgn_v > 0:
                ab.add_quad(a3, a2, a1, a0, [(u0_a, v0_a), (u1_a, v0_a), (u1_a, v1_a), (u0_a, v1_a)], M_ATLAS)
            else:
                ab.add_quad(a0, a1, a2, a3, [(u0_a, v0_a), (u1_a, v0_a), (u1_a, v1_a), (u0_a, v1_a)], M_ATLAS)

    # Steep Hessian Pitched Gable Roof
    ridge_h = max(2.4, min(5.4, lv * 0.38))
    ru, rv = hu + ov + 0.48, hv + ov + 0.48
    n0, n1 = lr.pt(-ru, -rv, eave_y - 0.14), lr.pt(ru, -rv, eave_y - 0.14)
    s0, s1 = lr.pt(-ru, rv, eave_y - 0.14), lr.pt(ru, rv, eave_y - 0.14)
    r0, r1 = lr.pt(-ru, 0.0, eave_y + ridge_h), lr.pt(ru, 0.0, eave_y + ridge_h)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (lu / 3.0, 0), (lu / 3.0, 2.4), (0, 2.4)], mat_roof)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (lu / 3.0, 0), (lu / 3.0, 2.4), (0, 2.4)], mat_roof)
    ab.add_tri(lr.pt(-(hu + ov), -(hv + ov), eave_y), lr.pt(-(hu + ov), hv + ov, eave_y), lr.pt(-(hu + ov), 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_wall)
    ab.add_tri(lr.pt(hu + ov, hv + ov, eave_y), lr.pt(hu + ov, -(hv + ov), eave_y), lr.pt(hu + ov, 0.0, eave_y + ridge_h), [(0, 0), (2, 0), (1, 1)], mat_wall)


def add_nvv_bus_shelter(ab, fr, wx, wz, deg, dfi_key="nvv_bus_sandershausen"):
    """Authentic North Hesse NVV/KVG blue-framed glass bus shelter w/ wooden benches & LED DFI (06_wiki_sandershausen_kirche!)."""
    lr = LocalRot(fr, wx, wz, deg)
    y0 = terrain_h(wx, wz, fr.zone) + 0.10
    lr.box(ab, -5.2, 5.2, -1.2, 1.2, y0 - 1.2, y0 + 0.16, M_CONC, M_CONC, 3.0)
    lr.box(ab, -3.4, 3.4, -0.95, 0.95, y0 + 2.52, y0 + 2.70, M_STEEL, M_GLASS, 2.0)
    lr.box(ab, -3.2, 3.2, 0.74, 0.86, y0 + 0.18, y0 + 2.52, M_GLASS, M_STEEL, 2.0)
    # Signature NVV royal-blue timetable cabinet & warm wooden benches
    lr.box(ab, -0.75, 0.75, 0.56, 0.74, y0 + 0.72, y0 + 2.28, M_BLUE, M_BLUE, 1.5)
    for bu in (-1.95, 1.95):
        lr.box(ab, bu - 0.85, bu + 0.85, 0.15, 0.62, y0 + 0.54, y0 + 0.66, M_WOOD, M_WOOD, 1.5)
        lr.box(ab, bu - 0.85, bu + 0.85, 0.54, 0.64, y0 + 0.66, y0 + 1.04, M_WOOD, M_WOOD, 1.5)
    for up in (-3.2, -0.8, 0.8, 3.2):
        ab.add_cyl(lr.pt(up, 0.78, y0), lr.pt(up, 0.78, y0 + 2.60), 0.055, 0.055, 6, M_STEEL)
    # ONE authentic 1.08 x 0.88 m cantilevered silver-post flag-mounted NVV/KVG DFI facing ALONG platform (-lr.eu, cantilever -lr.ev)!
    kdfi.add_kvg_dfi_pole(
        ab, lr.pt(-4.4, 0.72, y0 + 0.16), -lr.eu, -lr.ev,
        lambda c, fd, w, h, th: add_sign_plate(ab, c, fd, lr.ez, w, h, dfi_key, M_ATLAS, M_DARK, th, double_sided=True),
        mat_silver=M_STEEL, mat_dark=M_DARK, mat_blue=M_BLUE, mat_yellow=M_YELLOW,
        mat_white=M_WHITE, mat_red=M_RED, cab_w=1.08, cab_h=0.88, with_tram_pill=False,
    )


def add_deciduous_tree(ab, base_pt, height, crown_r, rng, mat_leaf=M_LEAF1, n_cards=10):
    trunk_h = height * 0.36
    ab.add_cyl(base_pt - Vector((0, 0, 0.6)), base_pt + Vector((0, 0, trunk_h)),
               max(0.16, crown_r * 0.08), max(0.09, crown_r * 0.05), 6, M_BARK)
    crown_c = base_pt + Vector((0, 0, height * 0.62))
    for k in range(n_cards):
        ang = (math.pi * k / n_cards) + rng.uniform(-0.18, 0.18)
        off = Vector((rng.uniform(-0.40, 0.40) * crown_r, rng.uniform(-0.40, 0.40) * crown_r, rng.uniform(-0.32, 0.36) * crown_r))
        c = crown_c + off
        rad = crown_r * rng.uniform(0.58, 0.88)
        ca, sa = math.cos(ang), math.sin(ang)
        rx = Vector((ca, sa, 0.0)) * rad
        tilt = Vector((-sa * 0.22, ca * 0.22, 0.96)).normalized() * rad
        ab.add_quad(c - rx - tilt, c + rx - tilt, c + rx + tilt, c - rx + tilt, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_leaf)


def add_conifer_tree(ab, base_pt, height, base_r, rng, mat_pine=M_PINE):
    ab.add_cyl(base_pt - Vector((0, 0, 0.8)), base_pt + Vector((0, 0, height * 0.85)), max(0.20, base_r * 0.09), 0.06, 6, M_BARK)
    for k in range(5):
        t = k / 5.0
        z_bot = height * (0.18 + t * 0.68)
        z_top = z_bot + height * 0.24
        rad = base_r * (1.0 - t * 0.72)
        for j in range(4):
            ang = math.pi * (j / 4.0) + k * 0.45
            rx = Vector((math.cos(ang), math.sin(ang), 0.0)) * rad
            c_b, c_t = base_pt + Vector((0, 0, z_bot)), base_pt + Vector((0, 0, z_top))
            ab.add_tri(c_b - rx, c_b + rx, c_t, [(0, 0), (1, 0), (0.5, 1)], mat_pine)
            ab.add_tri(c_b + rx, c_b - rx, c_t, [(0, 0), (1, 0), (0.5, 1)], mat_pine)
