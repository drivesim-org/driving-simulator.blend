# -*- coding: utf-8 -*-
"""
Shared DriveSim coordinate helpers, exact .fsb terrain interpolation,
materials palette, and lean 3D architectural primitives for Wave 8:
  - Loewenburg Castle (Bergpark Wilhelmshoehe)
  - Kongress Palais Kassel / Stadthalle + Stadtgarten + Kirchweg
  - Bebelplatz & Friedrich-Ebert-Strasse (Kassel-Vorderer Westen)

Strictly English/German identifiers and comments (ZERO Cyrillic).
Strictly baseline JPEG / PNG textures (0 WebP, 0 Draco, 0 SOF2, 0 placeholder cars).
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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "vorderer_westen_terrain_grid.json")
OBBS_JSON = os.path.join(SCRIPT_DIR, "vorderer_westen_obbs.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "vorderer_westen_roads_rails.json")

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
from build_baunatal_buildings import ArchBuilder as _BaseArchBuilder, clear_scene

sys.path.insert(0, SCRIPT_DIR)
from gen_vorderer_westen_textures import VW8_ATLAS_UVS, generate_all_textures

os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(GAME_LANDMARKS, exist_ok=True)

ANCHORS = {
    "kassel_loewenburg_bergpark":        ( 488.0, -6540.0),
    "kassel_kongress_palais_wehlheiden": (4145.0, -7080.0),
    "kassel_vorderer_westen_bebelplatz": (4655.0, -7065.0),
}

MASKS = {
    "kassel_loewenburg_bergpark":        {"minX":  415.0, "maxX":  560.0, "minZ": -6590.0, "maxZ": -6465.0},
    "kassel_kongress_palais_wehlheiden": {"minX": 4020.0, "maxX": 4280.0, "minZ": -7195.0, "maxZ": -6960.0},
    "kassel_vorderer_westen_bebelplatz": {"minX": 4495.0, "maxX": 4815.0, "minZ": -7145.0, "maxZ": -6975.0},
}

RADII = {
    "kassel_loewenburg_bergpark":        1800.0,
    "kassel_kongress_palais_wehlheiden": 1050.0,
    "kassel_vorderer_westen_bebelplatz": 1050.0,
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
        """Outward-facing tapered cylinder or cone with proper metric wrap UVs (for masonry turrets, columns, spires)."""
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
            ca, sa = math.cos(ang), math.sin(ang)
            dvec = u_ax * ca + v_ax * sa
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


with open(TERRAIN_JSON, "r") as _tf:
    _TG = json.load(_tf)
_TG_X0, _TG_Z0, _TG_STEP = _TG["x0"], _TG["z0"], _TG["step"]
_TG_NX, _TG_NZ, _TG_H = _TG["nx"], _TG["nz"], _TG["heights"]


def terrain_h(wx, wz):
    fx = (wx - _TG_X0) / _TG_STEP
    fz = (wz - _TG_Z0) / _TG_STEP
    ix = max(0, min(_TG_NX - 2, int(math.floor(fx))))
    iz = max(0, min(_TG_NZ - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - ix))
    tz = max(0.0, min(1.0, fz - iz))
    h00, h10 = _TG_H[iz][ix], _TG_H[iz][ix + 1]
    h01, h11 = _TG_H[iz + 1][ix], _TG_H[iz + 1][ix + 1]
    if tx + tz <= 1.0:
        return h00 + (h10 - h00) * tx + (h01 - h00) * tz
    return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


_ROAD_SEGS = []
if os.path.exists(ROADS_RAILS_JSON):
    with open(ROADS_RAILS_JSON, "r") as _rf:
        for _rd in json.load(_rf).get("roads", []):
            _pts = _rd.get("pts", [])
            for _k in range(len(_pts) - 1):
                _ROAD_SEGS.append((_pts[_k][0], _pts[_k][2], _pts[_k + 1][0], _pts[_k + 1][2]))


def min_road_dist(wx, wz):
    best = 1e9
    for x0, z0, x1, z1 in _ROAD_SEGS:
        dx, dz = x1 - x0, z1 - z0
        l2 = dx * dx + dz * dz
        if l2 < 1e-4 or l2 > 10000.0:
            continue
        t = max(0.0, min(1.0, ((wx - x0) * dx + (wz - z0) * dz) / l2))
        d = math.hypot(wx - (x0 + t * dx), wz - (z0 + t * dz))
        if d < best:
            best = d
    return best


def ensure_textures():
    if not os.path.exists(os.path.join(TEX_DIR, "vw8_signage_atlas.png")):
        generate_all_textures()


class LocalFrame:
    def __init__(self, anchor_x, anchor_z):
        self.ax = anchor_x
        self.az = anchor_z
        self.ay = terrain_h(anchor_x, anchor_z)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx, wz, extra_y=0.0):
        return self.pt(wx, wz, terrain_h(wx, wz) + extra_y)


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
        hs = [terrain_h(*self.wxz(u, v)) for u in (u0, 0.5 * (u0 + u1), u1) for v in (v0, 0.5 * (v0 + v1), v1)]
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
(M_CASTLE, M_LIMESTONE, M_CREAM, M_OCHRE, M_TERRA, M_ROSE, M_RCLAY, M_RSLATE,
 M_COPPER, M_STAINED, M_COBBLE, M_GRAVEL, M_CONC, M_ASP, M_GRASS, M_ATLAS,
 M_WHITE, M_DARK, M_STEEL, M_GLASS, M_KVG_BLUE, M_YELLOW, M_WATER, M_WOOD,
 M_BRICK, M_ROSE_BED, M_BARK, M_LEAF1, M_LEAF2, M_PINE, M_LAMP) = range(31)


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


def _solid_mat(name, rgba, roughness=0.55, metallic=0.0, spec=0.45, emission=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = 2.0
    return mat


def make_vw8_materials():
    return [
        _img_mat("VW8_CastleStone", "vw8_castle_stone.jpg",     "vw8_castle_stone_nor.jpg",     0.86, 0.0, 0.22, False, 0.85),
        _img_mat("VW8_Limestone",   "vw8_stadthalle_stone.jpg", "vw8_stadthalle_stone_nor.jpg", 0.76, 0.0, 0.26, False, 0.65),
        _img_mat("VW8_Cream",       "vw8_gruender_cream.jpg",   "vw8_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("VW8_Ochre",       "vw8_gruender_ochre.jpg",   "vw8_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("VW8_Terra",       "vw8_gruender_terra.jpg",   "vw8_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("VW8_Rose",        "vw8_gruender_rose.jpg",    "vw8_stucco_nor.jpg",           0.80, 0.0, 0.24, False, 0.45),
        _img_mat("VW8_RoofClay",    "vw8_roof_clay.jpg",        "vw8_roof_nor.jpg",             0.74, 0.0, 0.28, False, 0.80),
        _img_mat("VW8_RoofSlate",   "vw8_roof_slate.jpg",       "vw8_roof_nor.jpg",             0.66, 0.05, 0.36, False, 0.80),
        _img_mat("VW8_Copper",      "vw8_copper.jpg",           None,                           0.40, 0.50, 0.56),
        _img_mat("VW8_StainedGl",   "vw8_stained_glass.jpg",    None,                           0.16, 0.0, 0.78),
        _img_mat("VW8_Cobble",      "vw8_cobble.jpg",           "vw8_concrete_nor.jpg",         0.86, 0.0, 0.22, False, 0.65),
        _img_mat("VW8_Gravel",      "vw8_gravel.jpg",           None,                           0.92, 0.0, 0.14),
        _img_mat("VW8_Concrete",    "vw8_concrete.jpg",         "vw8_concrete_nor.jpg",         0.84, 0.0, 0.22, False, 0.60),
        _img_mat("VW8_Asphalt",     "vw8_asphalt.jpg",          None,                           0.86, 0.0, 0.22),
        _img_mat("VW8_Grass",       "vw8_grass.jpg",            None,                           0.92, 0.0, 0.12),
        _img_mat("VW8_Atlas",       "vw8_signage_atlas.png",    None,                           0.40, 0.0, 0.44),
        _solid_mat("VW8_White",     (0.92, 0.92, 0.91, 1.0),    0.48, 0.0, 0.40),
        _solid_mat("VW8_Dark",      (0.11, 0.12, 0.14, 1.0),    0.50, 0.35, 0.42),
        _solid_mat("VW8_Steel",     (0.66, 0.68, 0.70, 1.0),    0.34, 0.78, 0.58),
        _solid_mat("VW8_Glass",     (0.08, 0.15, 0.24, 1.0),    0.09, 0.18, 0.88),
        _solid_mat("VW8_KvgBlue",   (0.12, 0.48, 0.82, 1.0),    0.34, 0.15, 0.52),
        _solid_mat("VW8_Yellow",    (0.92, 0.74, 0.08, 1.0),    0.44, 0.0, 0.42),
        _solid_mat("VW8_Water",     (0.12, 0.44, 0.56, 1.0),    0.10, 0.0, 0.88),
        _solid_mat("VW8_Wood",      (0.36, 0.22, 0.12, 1.0),    0.82, 0.0, 0.18),
        _solid_mat("VW8_Brick",     (0.48, 0.20, 0.14, 1.0),    0.84, 0.0, 0.20),
        _solid_mat("VW8_RoseBed",   (0.66, 0.16, 0.24, 1.0),    0.82, 0.0, 0.16),
        _img_mat("VW8_Bark",        "vw8_bark.jpg",             None,                           0.92, 0.0, 0.10),
        _img_mat("VW8_LeafDeep",    "vw8_leaf_deep.png",        None,                           0.76, 0.0, 0.18, alpha=True),
        _img_mat("VW8_LeafSun",     "vw8_leaf_sun.png",         None,                           0.76, 0.0, 0.18, alpha=True),
        _img_mat("VW8_Pine",        "vw8_pine.png",             None,                           0.80, 0.0, 0.15, alpha=True),
        _solid_mat("VW8_Lamp",      (0.98, 0.94, 0.80, 1.0),    0.20, 0.0, 0.50, (1.0, 0.95, 0.82, 1.0)),
    ]


def export_vw8_glb(ab, mats, obj_name, stem, jpeg_q=80):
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
    u0, v0, u1, v1 = VW8_ATLAS_UVS[key]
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
                        mat_frame=M_WHITE, mat_glass=M_GLASS, mat_sill=M_LIMESTONE, reveal=0.22,
                        proud_box=False, add_pediment=False):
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
    if add_pediment:
        fup(-sw - 0.06, sw + 0.06, h + 0.16, n_back, n_sill + 0.06, mat_sill)
        fn(-sw - 0.06, sw + 0.06, h + 0.02, h + 0.16, n_sill + 0.06, mat_sill)


def add_vorderer_westen_block(ab, fr, obb, rng, on_boulevard=False):
    """
    Ornate 4-5 story Kassel-Vorderer Westen Gruenderzeit / Jugendstil perimeter block:
      - Rusticated sandstone/limestone plinth (-3.5 m skirt)
      - 22 cm recessed 3D windows with mullions, stone sills & classical lintels
      - Protruding 3D bay windows (Erker) w/ copper-green pyramid turrets & wrought balconies
      - Steep dark-slate mansard OR clay-tile roof w/ brick chimneys
      - Ground-floor Bebelplatz cafe/apotheke storefronts + red-and-cream striped awnings!
    """
    cx, cz, lu, lv, deg = obb["cx"], obb["cz"], obb["lu"], obb["lv"], obb["deg"]
    if lv > lu:
        lu, lv = lv, lu
        deg = deg + 90.0
    lr = LocalRot(fr, cx, cz, deg)
    hu, hv = lu * 0.5, lv * 0.5
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)

    h_eave = max(4.5, min(18.5, obb["h_med"]))
    floors = max(1, min(5, int(round(h_eave / 3.25))))
    eave_y = y_avg + floors * 3.25 + 0.70
    is_small = (obb["area"] < 85.0 and h_eave < 5.0)

    mat_wall = rng.choice([M_CREAM, M_OCHRE, M_TERRA, M_ROSE])
    mat_roof = rng.choice([M_RSLATE, M_RCLAY, M_RSLATE])
    plinth_y = y_max + 0.90

    lr.box(ab, -hu - 0.10, hu + 0.10, -hv - 0.10, hv + 0.10, y_min - 3.6, plinth_y, M_LIMESTONE, M_LIMESTONE, 4.0)
    lr.box(ab, -hu + 0.22, hu - 0.22, -hv + 0.22, hv - 0.22, plinth_y, eave_y, mat_wall, M_DARK, 5.0)
    fl_h = (eave_y - plinth_y) / float(floors)
    for fl in range(floors + 1):
        zb = plinth_y + fl * fl_h
        z0 = zb - (0.52 if fl > 0 else 0.0)
        z1 = zb + (0.85 if fl < floors else 0.0)
        if z1 > z0 + 0.05:
            lr.box(ab, -hu, hu, -hv, hv, z0, z1, mat_wall, mat_wall, 5.0, skip_top=True)
    lr.box(ab, -hu - 0.18, hu + 0.18, -hv - 0.18, hv + 0.18, eave_y - 0.32, eave_y + 0.08, M_LIMESTONE, M_LIMESTONE, 4.0)

    cw = min(1.4, hu * 0.25, hv * 0.25)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            u_a, u_b = (su * hu - cw, su * hu) if su > 0 else (-hu, -hu + cw)
            v_a, v_b = (sv * hv - cw, sv * hv) if sv > 0 else (-hv, -hv + cw)
            lr.box(ab, u_a, u_b, v_a, v_b, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)

    win_pitch = 6.0 if lu >= 18.0 else 4.8
    n_wu = 1 if is_small else max(1, min(4, int((lu - 2.4) / win_pitch)))
    win_w = min(1.80, (lu - 2.4) / max(1, n_wu) * 0.50)
    step_u = (lu - 2.4) / n_wu
    for k in range(n_wu - 1):
        up_mid = -hu + 1.2 + (k + 1.0) * step_u
        pw_h = max(0.24, (step_u - win_w) * 0.5)
        lr.box(ab, up_mid - pw_h, up_mid + pw_h, -hv, -hv + 0.22, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)
        lr.box(ab, up_mid - pw_h, up_mid + pw_h, hv - 0.22, hv, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)
    for fl in range(floors):
        wz0, wz1 = plinth_y + fl * fl_h + 0.85, plinth_y + (fl + 1) * fl_h - 0.52
        if wz1 - wz0 < 0.7:
            continue
        for k in range(n_wu):
            uk = -hu + 1.2 + (k + 0.5) * step_u
            ped = (on_boulevard and fl == 1)
            add_recessed_window(ab, lr, "N", uk, wz0, wz1, win_w, -hv, M_WHITE, M_GLASS, M_LIMESTONE, 0.22, add_pediment=ped)
            add_recessed_window(ab, lr, "S", uk, wz0, wz1, win_w, hv, M_WHITE, M_GLASS, M_LIMESTONE, 0.22, add_pediment=ped)
    if not is_small:
        for fl in range(floors):
            wz0, wz1 = plinth_y + fl * fl_h + 0.85, plinth_y + (fl + 1) * fl_h - 0.52
            if wz1 - wz0 >= 0.7:
                add_recessed_window(ab, lr, "W", 0.0, wz0, wz1, min(1.5, lv * 0.28), -hu, M_WHITE, M_GLASS, M_LIMESTONE, 0.22)
                add_recessed_window(ab, lr, "E", 0.0, wz0, wz1, min(1.5, lv * 0.28), hu, M_WHITE, M_GLASS, M_LIMESTONE, 0.22)

    # Ornate Gruenderzeit 3D Erker bay window + copper turret & wrought balcony on boulevard fronts!
    if on_boulevard and floors >= 3 and lu >= 13.0 and rng.random() < 0.65:
        esgn = 1.0 if rng.random() < 0.5 else -1.0
        v_in, v_out = esgn * hv, esgn * (hv + 1.40)
        eu_w = min(2.3, hu * 0.30)
        ez0, ez1 = plinth_y + fl_h * 0.9, eave_y + 0.15
        lr.box(ab, -eu_w, eu_w, min(v_in, v_out), max(v_in, v_out), ez0, ez1, mat_wall, M_COPPER, 4.0)
        add_recessed_window(ab, lr, "S" if esgn > 0 else "N", 0.0, ez0 + 0.7, ez1 - 0.6, eu_w * 1.1, v_out, M_WHITE, M_GLASS, M_LIMESTONE, 0.18, proud_box=True)
        ep0, ep1 = lr.pt(-eu_w - 0.15, v_in, ez1), lr.pt(eu_w + 0.15, v_in, ez1)
        ep2, ep3 = lr.pt(eu_w + 0.15, v_out + esgn * 0.15, ez1), lr.pt(-eu_w - 0.15, v_out + esgn * 0.15, ez1)
        etip = lr.pt(0.0, 0.5 * (v_in + v_out), ez1 + 2.65)
        for pa, pb in ((ep0, ep1), (ep1, ep2), (ep2, ep3), (ep3, ep0)):
            ab.add_tri(pa if esgn > 0 else pb, pb if esgn > 0 else pa, etip, [(0, 0), (1, 0), (0.5, 1)], M_COPPER)

    # Ground-floor Bebelplatz cafe/apotheke storefront + striped red-and-cream awning!
    if on_boulevard and lu >= 12.0 and rng.random() < 0.55:
        sw_shop = min(9.2, lu * 0.58)
        key_s = "bebelplatz_cafe" if rng.random() < 0.55 else "apotheke_shop"
        add_sign_plate(ab, lr.pt(0.0, hv + 0.08, plinth_y + 1.65), lr.ev, lr.ez, sw_shop, 2.95, key_s, M_ATLAS, M_DARK, 0.08)
        # Angled striped European cafe awning projecting +1.75 m over sidewalk!
        u0_a, v0_a, u1_a, v1_a = VW8_ATLAS_UVS["striped_awning"]
        a0, a1 = lr.pt(-sw_shop * 0.48, hv + 0.05, plinth_y + 2.95), lr.pt(sw_shop * 0.48, hv + 0.05, plinth_y + 2.95)
        a2, a3 = lr.pt(sw_shop * 0.48, hv + 1.80, plinth_y + 2.25), lr.pt(-sw_shop * 0.48, hv + 1.80, plinth_y + 2.25)
        ab.add_quad(a3, a2, a1, a0, [(u0_a, v0_a), (u1_a, v0_a), (u1_a, v1_a), (u0_a, v1_a)], M_ATLAS)

    # Steep Slate Mansard Roof OR Pitched Clay-Tile Roof
    if floors >= 3 and lu >= 12.0:
        oh = 0.42
        ru, rv = hu + oh, hv + oh
        mu, mv = max(1.5, hu - 1.5), max(1.5, hv - 1.5)
        ym = eave_y + 3.05
        n0, n1 = lr.pt(-ru, -rv, eave_y), lr.pt(ru, -rv, eave_y)
        s0, s1 = lr.pt(-ru, rv, eave_y), lr.pt(ru, rv, eave_y)
        mn0, mn1 = lr.pt(-mu, -mv, ym), lr.pt(mu, -mv, ym)
        ms0, ms1 = lr.pt(-mu, mv, ym), lr.pt(mu, mv, ym)
        ab.add_quad(n1, n0, mn0, mn1, [(0, 0), (lu / 3.5, 0), (lu / 3.5, 1), (0, 1)], mat_roof)
        ab.add_quad(s0, s1, ms1, ms0, [(0, 0), (lu / 3.5, 0), (lu / 3.5, 1), (0, 1)], mat_roof)
        ab.add_quad(n0, s0, ms0, mn0, [(0, 0), (lv / 3.5, 0), (lv / 3.5, 1), (0, 1)], mat_roof)
        ab.add_quad(s1, n1, mn1, ms1, [(0, 0), (lv / 3.5, 0), (lv / 3.5, 1), (0, 1)], mat_roof)
        ab.add_quad(ms0, ms1, mn1, mn0, [(0, 0), (lu / 4.0, 0), (lu / 4.0, lv / 4.0), (0, lv / 4.0)], M_DARK)
        lr.box(ab, hu * 0.25 - 0.35, hu * 0.25 + 0.35, -0.35, 0.35, ym - 0.3, ym + 1.5, M_BRICK, M_DARK, 2.0)
    else:
        ridge_h = max(2.2, min(4.6, lv * 0.28))
        ru, rv = hu + 0.48, hv + 0.48
        n0, n1 = lr.pt(-ru, -rv, eave_y - 0.14), lr.pt(ru, -rv, eave_y - 0.14)
        s0, s1 = lr.pt(-ru, rv, eave_y - 0.14), lr.pt(ru, rv, eave_y - 0.14)
        r0, r1 = lr.pt(-ru, 0.0, eave_y + ridge_h), lr.pt(ru, 0.0, eave_y + ridge_h)
        ab.add_quad(n1, n0, r0, r1, [(0, 0), (lu / 3.5, 0), (lu / 3.5, 2), (0, 2)], mat_roof)
        ab.add_quad(s0, s1, r1, r0, [(0, 0), (lu / 3.5, 0), (lu / 3.5, 2), (0, 2)], mat_roof)
        ab.add_tri(lr.pt(-hu, -hv, eave_y), lr.pt(-hu, hv, eave_y), lr.pt(-hu, 0.0, eave_y + ridge_h), [(0, 0), (1, 0), (0.5, 1)], mat_wall)
        ab.add_tri(lr.pt(hu, hv, eave_y), lr.pt(hu, -hv, eave_y), lr.pt(hu, 0.0, eave_y + ridge_h), [(0, 0), (1, 0), (0.5, 1)], mat_wall)


def add_kvg_tram(ab, fr, wx, wz, deg, length=26.5):
    """Authentic Kassel KVG DUEWAG N8C sky-blue & yellow-door articulated tram (04_wiki_kongress_palais_2.jpg!)."""
    lr = LocalRot(fr, wx, wz, deg)
    y0 = terrain_h(wx, wz) + 0.18
    hw, hb, ht = 1.22, y0 + 0.42, y0 + 3.45
    hl = length * 0.5
    u0, v0, u1, v1 = VW8_ATLAS_UVS["kvg_tram_side"]
    lr.box(ab, -hl, hl, -hw, hw, hb, ht, M_KVG_BLUE, M_STEEL, 4.0)
    # Side tram livery plates (sky blue, yellow folding doors, dark windows!)
    ab.add_quad(lr.pt(hl, -hw - 0.03, hb), lr.pt(-hl, -hw - 0.03, hb), lr.pt(-hl, -hw - 0.03, ht - 0.15), lr.pt(hl, -hw - 0.03, ht - 0.15),
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_ATLAS)
    ab.add_quad(lr.pt(-hl, hw + 0.03, hb), lr.pt(hl, hw + 0.03, hb), lr.pt(hl, hw + 0.03, ht - 0.15), lr.pt(-hl, hw + 0.03, ht - 0.15),
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_ATLAS)
    # Front & rear panoramic dark cab windshields + dark steel bumpers
    for sgn in (-1.0, 1.0):
        lr.box(ab, sgn * hl - 0.04, sgn * hl + 0.04, -hw + 0.12, hw - 0.12, hb + 1.0, ht - 0.25, M_GLASS, M_DARK, 2.0)
        lr.box(ab, sgn * hl - 0.18, sgn * hl + 0.18, -hw - 0.04, hw + 0.04, hb - 0.15, hb + 0.32, M_DARK, M_DARK, 2.0)
    # Roof diamond pantograph reaching up to +5.75 m catenary!
    ab.add_beam(lr.pt(-4.0, 0.0, ht), lr.pt(-2.5, 0.0, ht + 1.25), 0.09, 0.09, M_DARK)
    ab.add_beam(lr.pt(-2.5, 0.0, ht + 1.25), lr.pt(-3.8, 0.0, ht + 2.25), 0.09, 0.09, M_DARK)
    ab.add_beam(lr.pt(-3.8, -0.85, ht + 2.25), lr.pt(-3.8, 0.85, ht + 2.25), 0.10, 0.07, M_STEEL)


def add_deciduous_tree(ab, base_pt, height, crown_r, rng, mat_leaf=M_LEAF1, n_cards=11):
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


def add_streetlamp(ab, base_pt, height=8.2, arm_dir=Vector((0, 1, 0))):
    ad = arm_dir.normalized()
    top = base_pt + Vector((0, 0, height))
    ab.add_cyl(base_pt - Vector((0, 0, 0.4)), top, 0.10, 0.055, 7, M_DARK)
    tip = top + ad * 1.35 + Vector((0, 0, 0.12))
    ab.add_beam(top - Vector((0, 0, 0.15)), tip, 0.06, 0.06, M_DARK)
    ab.add_beam(tip - ad * 0.20, tip + ad * 0.30, 0.20, 0.09, M_DARK)
    ab.add_beam(tip - ad * 0.14, tip + ad * 0.24, 0.16, 0.04, M_LAMP)
