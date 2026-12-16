# -*- coding: utf-8 -*-
"""
Shared DriveSim coordinate conversion, exact .fsb terrain bilinear interpolation,
materials palette, and lean 3D architectural primitives for Wave 6:
  - ICE Bahnhof Kassel-Wilhelmshoehe
  - Wilhelmshoeher Allee West & Bad Wilhelmshoehe Gruenderzeit Boulevard
  - Schloss Wilhelmshoehe (UNESCO World Heritage)
  - Herkules Monument, Oktogon & Baroque Wasserkaskaden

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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wilhelmshoehe_terrain_grid.json")
OBBS_JSON = os.path.join(SCRIPT_DIR, "wilhelmshoehe_obbs.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "wilhelmshoehe_roads_rails.json")

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
from build_baunatal_buildings import ArchBuilder as _BaseArchBuilder, clear_scene

sys.path.insert(0, SCRIPT_DIR)
from gen_wilhelmshoehe_textures import KW_ATLAS_UVS, generate_all_textures

os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(GAME_LANDMARKS, exist_ok=True)

# Exact anchors, radii & zero-overlap masks for all 4 Wave 6 hero sectors
ANCHORS = {
    "kassel_bahnhof_wilhelmshoehe":     (3140.0, -6720.0),
    "kassel_wilhelmshoeher_allee_west": (2390.0, -6830.0),
    "kassel_schloss_wilhelmshoehe":     (1015.0, -6935.0),
    "kassel_herkules_oktogon_kaskaden": (-597.5, -7050.0),
}

MASKS = {
    "kassel_bahnhof_wilhelmshoehe":     {"minX": 2990.0, "maxX": 3290.0, "minZ": -6890.0, "maxZ": -6500.0},
    "kassel_wilhelmshoeher_allee_west": {"minX": 2150.0, "maxX": 2630.0, "minZ": -6895.0, "maxZ": -6770.0},
    "kassel_schloss_wilhelmshoehe":     {"minX":  880.0, "maxX": 1320.0, "minZ": -7120.0, "maxZ": -6755.0},
    "kassel_herkules_oktogon_kaskaden": {"minX": -795.0, "maxX":  -65.0, "minZ": -7205.0, "maxZ": -6920.0},
}

RADII = {
    "kassel_bahnhof_wilhelmshoehe":     1200.0,
    "kassel_wilhelmshoeher_allee_west": 1050.0,
    "kassel_schloss_wilhelmshoehe":     1500.0,
    "kassel_herkules_oktogon_kaskaden": 4500.0,  # Visible across ALL Kassel & Baunatal!
}

# Exact Imperial Axis angle: Herkules (-597.5, -7050.0) -> Schloss (1013.9, -6930.9) = +4.23 deg
AXIS_DEG = 4.23


class ArchBuilder(_BaseArchBuilder):
    """Extends ArchBuilder with add_tri and add_beam."""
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


# Exact bilinear terrain height sampler matching TileManager::heightAt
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
    h00 = _TG_H[iz][ix]
    h10 = _TG_H[iz][ix + 1]
    h01 = _TG_H[iz + 1][ix]
    h11 = _TG_H[iz + 1][ix + 1]
    if tx + tz <= 1.0:
        return h00 + (h10 - h00) * tx + (h01 - h00) * tz
    return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


# Preload road centerline segments for zero-encroachment street furniture placement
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
        if l2 < 1e-4:
            continue
        t = max(0.0, min(1.0, ((wx - x0) * dx + (wz - z0) * dz) / l2))
        d = math.hypot(wx - (x0 + t * dx), wz - (z0 + t * dz))
        if d < best:
            best = d
    return best


def ensure_textures():
    if not os.path.exists(os.path.join(TEX_DIR, "kw_signage_atlas.png")) or \
       not os.path.exists(os.path.join(TEX_DIR, "kw_concrete.jpg")):
        generate_all_textures()


class LocalFrame:
    """DriveSim world (wx, wy, wz) -> Blender local (+X=East, +Y=North=-Z, +Z=Up=Y) relative to anchor."""
    def __init__(self, anchor_x, anchor_z):
        self.ax = anchor_x
        self.az = anchor_z
        self.ay = terrain_h(anchor_x, anchor_z)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx, wz, extra_y=0.0):
        return self.pt(wx, wz, terrain_h(wx, wz) + extra_y)


class LocalRot:
    """Right-handed local rotated frame centered at DriveSim world (cx, cz), rotated deg clockwise from +X."""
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
        ab.add_quad(p10_b, p00_b, p00_t, p10_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)  # -ev (North)
        ab.add_quad(p01_b, p11_b, p11_t, p01_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)  # +ev (South)
        ab.add_quad(p11_b, p10_b, p10_t, p11_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)  # +eu (East)
        ab.add_quad(p00_b, p01_b, p01_t, p00_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)  # -eu (West)
        if not skip_top:
            ab.add_quad(p01_t, p11_t, p10_t, p00_t, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)
        if not skip_bot:
            ab.add_quad(p00_b, p10_b, p11_b, p01_b, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)


# ==============================================================================
# MATERIAL PALETTE (strictly baseline JPEG & compact RGBA PNG!)
# ==============================================================================
M_SANDSTONE  = 0   # Schloss Wilhelmshoehe rose-ochre ashlar sandstone
M_TUFF       = 1   # Herkules & Oktogon weathered dark volcanic tuff stone
M_COPPER     = 2   # Patinated verdigris copper-green (Herkules statue, cupola, turrets)
M_WATER      = 3   # Foaming turquoise-white cascade & basin water
M_OCHRE_ST   = 4   # Bahnhof Kassel-Wilhelmshoehe golden-ochre facade panels
M_CANOPY     = 5   # Ribbed brushed silver-bronze ICE platform canopy metal
M_CREAM      = 6   # Bad Wilhelmshoehe Gruenderzeit warm cream stucco
M_ROSE       = 7   # Bad Wilhelmshoehe heritage pale rose stucco
M_OCHRE      = 8   # Bad Wilhelmshoehe warm ochre stucco
M_RCLAY      = 9   # Hessian red-clay roof tiles
M_RSLATE     = 10  # Mansard dark slate roof tiles
M_COBBLE     = 11  # Central KVG Tram 1 cobblestone trackbed
M_GRAVEL     = 12  # Bergpark crushed limestone gravel forecourt/paths
M_CONC       = 13  # Concrete plinths, platforms, ramps
M_ASP        = 14  # Dark tarmac/canopy roof slab
M_GRASS      = 15  # Bergpark meadow turf
M_ATLAS      = 16  # 1024px Signage, Schloss frieze & ICE train livery atlas
M_WHITE      = 17  # Crisp white architectural trim, mullions, ICE fuselage
M_DARK       = 18  # Dark anthracite steel frames, catenary, mullions
M_STEEL      = 19  # Brushed silver galvanized steel columns & railings
M_GLASS      = 20  # Reflective architectural blue-grey glazing
M_SKYGL      = 21  # Translucent milky skylight domes & station glass vaults
M_RED        = 22  # DB traffic-red accent / ICE stripe
M_YELLOW     = 23  # Tactile platform strip / KVG yellow accents
M_GOLD       = 24  # Gilded neoclassical pediment/crest accents
M_LAC        = 25  # Deep reflecting emerald-blue Lac lake water
M_BRICK      = 26  # Warm red brick chimneys & retaining accents
M_BARK       = 27  # Tree trunk bark
M_LEAF1      = 28  # Bergpark deep emerald oak/linden foliage (alpha PNG)
M_LEAF2      = 29  # Bergpark sunlit maple/linden foliage (alpha PNG)
M_PINE       = 30  # Habichtswald dark evergreen spruce/pine foliage (alpha PNG)
M_LAMP       = 31  # Warm glowing streetlamp/platform luminaire
M_KVG_BLUE   = 32  # Royal-blue KVG/NVV DFI cabinet & platform sector sign
M_KVG_GREEN  = 33  # Deep green German (H) Haltestellenzeichen ring & letter


def _img_mat(name, diff_file, nor_file=None, roughness=0.75, metallic=0.0, spec=0.35, alpha=False, nor_strength=0.7):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    dp = os.path.join(TEX_DIR, diff_file)
    t_diff = nt.nodes.new("ShaderNodeTexImage")
    t_diff.image = bpy.data.images.load(dp, check_existing=True)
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


def make_kw_materials():
    return [
        _img_mat("KW_Sandstone",  "kw_sandstone_schloss.jpg", "kw_sandstone_schloss_nor.jpg", 0.78, 0.0, 0.25, False, 0.75),
        _img_mat("KW_Tuff",       "kw_tuff_herkules.jpg",     "kw_tuff_herkules_nor.jpg",     0.86, 0.0, 0.20, False, 0.90),
        _img_mat("KW_Copper",     "kw_copper_patina.jpg",     None,                           0.42, 0.48, 0.55),
        _img_mat("KW_Water",      "kw_cascade_water.jpg",     None,                           0.14, 0.0, 0.85),
        _img_mat("KW_OchreSt",    "kw_ochre_station.jpg",     "kw_stucco_nor.jpg",            0.72, 0.0, 0.30, False, 0.45),
        _img_mat("KW_CanopyMet",  "kw_canopy_metal.jpg",      None,                           0.38, 0.65, 0.55),
        _img_mat("KW_Cream",      "kw_stucco_cream.jpg",      "kw_stucco_nor.jpg",            0.80, 0.0, 0.24, False, 0.45),
        _img_mat("KW_Rose",       "kw_stucco_rose.jpg",       "kw_stucco_nor.jpg",            0.80, 0.0, 0.24, False, 0.45),
        _img_mat("KW_Ochre",      "kw_stucco_ochre.jpg",      "kw_stucco_nor.jpg",            0.80, 0.0, 0.24, False, 0.45),
        _img_mat("KW_RoofClay",   "kw_roof_clay.jpg",         "kw_roof_nor.jpg",              0.74, 0.0, 0.28, False, 0.80),
        _img_mat("KW_RoofSlate",  "kw_roof_slate.jpg",        "kw_roof_nor.jpg",              0.66, 0.05, 0.36, False, 0.80),
        _img_mat("KW_Cobble",     "kw_cobble_tram.jpg",       "kw_concrete_nor.jpg",          0.86, 0.0, 0.22, False, 0.70),
        _img_mat("KW_Gravel",     "kw_gravel_park.jpg",       None,                           0.92, 0.0, 0.14),
        _img_mat("KW_Concrete",   "kw_concrete.jpg",          "kw_concrete_nor.jpg",          0.84, 0.0, 0.22, False, 0.65),
        _img_mat("KW_Asphalt",    "kw_asphalt.jpg",           None,                           0.86, 0.0, 0.22),
        _img_mat("KW_Grass",      "kw_grass.jpg",             None,                           0.92, 0.0, 0.12),
        _img_mat("KW_Atlas",      "kw_signage_atlas.png",     None,                           0.40, 0.0, 0.44),
        _solid_mat("KW_White",    (0.92, 0.92, 0.91, 1.0),    0.48, 0.0, 0.40),
        _solid_mat("KW_Dark",     (0.11, 0.12, 0.14, 1.0),    0.50, 0.35, 0.42),
        _solid_mat("KW_Steel",    (0.66, 0.68, 0.70, 1.0),    0.34, 0.78, 0.58),
        _solid_mat("KW_Glass",    (0.08, 0.15, 0.24, 1.0),    0.09, 0.18, 0.88),
        _solid_mat("KW_SkyGlass", (0.74, 0.82, 0.88, 1.0),    0.16, 0.05, 0.76),
        _solid_mat("KW_Red",      (0.76, 0.06, 0.09, 1.0),    0.42, 0.05, 0.48),
        _solid_mat("KW_Yellow",   (0.90, 0.72, 0.08, 1.0),    0.46, 0.0, 0.40),
        _solid_mat("KW_Gold",     (0.84, 0.66, 0.22, 1.0),    0.30, 0.82, 0.65),
        _solid_mat("KW_Lac",      (0.06, 0.18, 0.20, 1.0),    0.08, 0.08, 0.90),
        _solid_mat("KW_Brick",    (0.48, 0.20, 0.14, 1.0),    0.84, 0.0, 0.20),
        _img_mat("KW_Bark",       "kw_bark.jpg",              None,                           0.92, 0.0, 0.10),
        _img_mat("KW_LeafDeep",   "kw_leaf_deep.png",         None,                           0.76, 0.0, 0.18, alpha=True),
        _img_mat("KW_LeafSun",    "kw_leaf_sun.png",          None,                           0.76, 0.0, 0.18, alpha=True),
        _img_mat("KW_Pine",       "kw_pine_needle.png",       None,                           0.80, 0.0, 0.15, alpha=True),
        _solid_mat("KW_Lamp",     (0.98, 0.94, 0.80, 1.0),    0.20, 0.0, 0.50, (1.0, 0.95, 0.82, 1.0)),
        _solid_mat("KW_KvgBlue",  (0.04, 0.16, 0.44, 1.0),    0.36, 0.20, 0.45),
        _solid_mat("KW_KvgGreen", (0.03, 0.34, 0.14, 1.0),    0.45, 0.0, 0.30),
    ]


def export_kw_glb(ab, mats, obj_name, stem, jpeg_q=80):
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
    print(f"[EXPORT] {stem:36s}: {tris:6d} tris | {len(used):2d} mats | {kb:7.1f} KB -> {glb_game}")
    if kb > 3500.0:
        print(f"  [ERROR] {stem}.glb exceeds 3.5 MB limit ({kb:.1f} KB)!")
    return tris, kb


# ==============================================================================
# GENUINE 3D ARCHITECTURAL PRIMITIVES (22-28 cm recessed windows, arches, villas, ICE train, trees)
# ==============================================================================
def add_sign_plate(ab, center, face_dir, up_vec, w, h, key, mat_atlas=M_ATLAS, mat_back=M_DARK, thickness=0.06, double_sided=False):
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized() * (w * 0.5)
    uh = u * (h * 0.5)
    u0, v0, u1, v1 = KW_ATLAS_UVS[key]
    f0 = center - r - uh + n * (thickness * 0.5)
    f1 = center + r - uh + n * (thickness * 0.5)
    f2 = center + r + uh + n * (thickness * 0.5)
    f3 = center - r + uh + n * (thickness * 0.5)
    ab.add_quad(f0, f1, f2, f3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    b0 = center + r - uh - n * (thickness * 0.5)
    b1 = center - r - uh - n * (thickness * 0.5)
    b2 = center - r + uh - n * (thickness * 0.5)
    b3 = center + r + uh - n * (thickness * 0.5)
    ab.add_quad(b0, b1, b2, b3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if double_sided else [(0, 0), (1, 0), (1, 1), (0, 1)],
                mat_atlas if double_sided else mat_back)
    ab.add_quad(b1, f0, f3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f1, b0, b3, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f3, f2, b3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(b1, b0, f1, f0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def add_recessed_window(ab, lr, side, pos_along, z0, z1, win_w, wall_coord,
                        mat_frame=M_WHITE, mat_glass=M_GLASS, mat_sill=M_CONC, reveal=0.22,
                        proud_box=False, add_pediment=False):
    """Lean 22-28 cm recessed 3D window (verified outward normals via right-handed T x U = +N)."""
    hw = win_w * 0.5
    h = z1 - z0
    fr_t = 0.09
    if side == "N":
        p0 = lr.pt(pos_along, wall_coord, z0); nv = -lr.ev
    elif side == "S":
        p0 = lr.pt(pos_along, wall_coord, z0); nv = lr.ev
    elif side == "W":
        p0 = lr.pt(wall_coord, pos_along, z0); nv = -lr.eu
    else:
        p0 = lr.pt(wall_coord, pos_along, z0); nv = lr.eu

    uv = lr.ez
    tv = uv.cross(nv).normalized()

    def q(dt, du, dn):
        return p0 + tv * dt + uv * du + nv * dn

    def face_n(t0, t1, u0, u1, n_val, mat):
        ab.add_quad(q(t0, u0, n_val), q(t1, u0, n_val), q(t1, u1, n_val), q(t0, u1, n_val), [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_tp(t_val, u0, u1, n0, n1, mat):
        ab.add_quad(q(t_val, u0, n1), q(t_val, u0, n0), q(t_val, u1, n0), q(t_val, u1, n1), [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_tn(t_val, u0, u1, n0, n1, mat):
        ab.add_quad(q(t_val, u0, n0), q(t_val, u0, n1), q(t_val, u1, n1), q(t_val, u1, n0), [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_up(t0, t1, u_val, n0, n1, mat):
        ab.add_quad(q(t0, u_val, n1), q(t1, u_val, n1), q(t1, u_val, n0), q(t0, u_val, n0), [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_un(t0, t1, u_val, n0, n1, mat):
        ab.add_quad(q(t0, u_val, n0), q(t1, u_val, n0), q(t1, u_val, n1), q(t0, u_val, n1), [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    if proud_box:
        n_back, n_gl, n_fr, n_sill = 0.0, 0.03, reveal + 0.03, reveal + 0.14
    else:
        n_back, n_gl, n_fr, n_sill = -reveal, -reveal + 0.04, 0.03, 0.14

    face_n(-hw + fr_t, hw - fr_t, 0.02, h - fr_t, n_gl, mat_glass)
    face_n(-hw, -hw + fr_t, 0.02, h, n_fr, mat_frame)
    face_tp(-hw + fr_t, 0.02, h - fr_t, n_back, n_fr, mat_frame)
    face_n(hw - fr_t, hw, 0.02, h, n_fr, mat_frame)
    face_tn(hw - fr_t, 0.02, h - fr_t, n_back, n_fr, mat_frame)
    if proud_box:
        face_tn(-hw, 0.02, h, n_back, n_fr, mat_frame)
        face_tp(hw, 0.02, h, n_back, n_fr, mat_frame)
        face_up(-hw, hw, h, n_back, n_fr, mat_frame)
    face_n(-hw + fr_t, hw - fr_t, h - fr_t, h, n_fr, mat_frame)
    face_un(-hw + fr_t, hw - fr_t, h - fr_t, n_back, n_fr, mat_frame)
    # 3D center vertical mullion + horizontal transom bar
    face_n(-0.04, 0.04, 0.02, h - fr_t, n_fr - 0.02, mat_frame)
    if h >= 1.8:
        face_n(-hw + fr_t, hw - fr_t, h * 0.62, h * 0.62 + 0.06, n_fr - 0.02, mat_frame)
    # Protruding stone sill
    sw = hw + 0.09
    face_up(-sw, sw, 0.02, n_back, n_sill, mat_sill)
    face_n(-sw, sw, -0.11, 0.02, n_sill, mat_sill)
    # Optional classical stone lintel cornice hood (Schloss & Gruenderzeit villas!)
    if add_pediment:
        face_up(-sw - 0.06, sw + 0.06, h + 0.16, n_back, n_sill + 0.06, mat_sill)
        face_n(-sw - 0.06, sw + 0.06, h + 0.02, h + 0.16, n_sill + 0.06, mat_sill)
        face_un(-sw - 0.06, sw + 0.06, h + 0.02, n_back, n_sill + 0.06, mat_sill)


def add_gruenderzeit_villa(ab, fr, obb, rng, commercial=False, add_erker=True):
    """
    Converts an HVBG LoD2 footprint into an authentic Bad Wilhelmshoehe Gruenderzeit
    or Jugendstil villa / boulevard townhouse:
      - Rusticated sandstone plinth (-3.2 m grounding skirt)
      - 22 cm recessed 3D windows with mullions, stone sills & classical lintel hoods
      - Optional 3D protruding bay window (Erker) & balconies on boulevard-facing buildings
      - Steep slate mansard OR clay-tile hipped/gable roof w/ overhangs, gutters & chimneys
    """
    cx, cz, lu, lv, deg = obb["cx"], obb["cz"], obb["lu"], obb["lv"], obb["deg"]
    if lv > lu:
        lu, lv = lv, lu
        deg = deg + 90.0
    lr = LocalRot(fr, cx, cz, deg)
    hu, hv = lu * 0.5, lv * 0.5
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)

    h_eave = max(4.2, min(16.5, obb["h_med"]))
    floors = max(1, min(5, int(round(h_eave / 3.15))))
    eave_y = y_avg + floors * 3.15 + 0.65
    is_outbuilding = (obb["area"] < 80.0 and h_eave < 4.8)
    is_flat = (commercial and obb["area"] >= 700.0) or (is_outbuilding and rng.random() < 0.5)

    mat_wall = rng.choice([M_CREAM, M_CREAM, M_ROSE, M_OCHRE]) if not commercial else rng.choice([M_CREAM, M_OCHRE_ST, M_WHITE])
    mat_roof = rng.choice([M_RSLATE, M_RSLATE, M_RCLAY]) if not is_flat else M_DARK
    mat_plinth = M_SANDSTONE if rng.random() < 0.72 else M_CONC

    plinth_y = y_max + 0.85
    lr.box(ab, -hu - 0.10, hu + 0.10, -hv - 0.10, hv + 0.10, y_min - 3.4, plinth_y, mat_plinth, mat_plinth, 4.0)
    lr.box(ab, -hu + 0.22, hu - 0.22, -hv + 0.22, hv - 0.22, plinth_y, eave_y, mat_wall, M_DARK, 5.0)

    # Outer stucco spandrels + continuous corner pilasters (22 cm deep!)
    fl_h = (eave_y - plinth_y) / float(floors)
    for fl in range(floors + 1):
        zb = plinth_y + fl * fl_h
        z0 = zb - (0.52 if fl > 0 else 0.0)
        z1 = zb + (0.85 if fl < floors else 0.0)
        if z1 > z0 + 0.05:
            lr.box(ab, -hu, hu, -hv, hv, z0, z1, mat_wall, mat_wall, 5.0, skip_top=True)
    # Classical cornice belt at top of facade
    lr.box(ab, -hu - 0.16, hu + 0.16, -hv - 0.16, hv + 0.16, eave_y - 0.30, eave_y + 0.06, M_WHITE, M_WHITE, 4.0)

    cw = min(1.35, hu * 0.26, hv * 0.26)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            u_a, u_b = (su * hu - cw, su * hu) if su > 0 else (-hu, -hu + cw)
            v_a, v_b = (sv * hv - cw, sv * hv) if sv > 0 else (-hv, -hv + cw)
            lr.box(ab, u_a, u_b, v_a, v_b, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)

    # Genuine 22 cm recessed Gruenderzeit windows along North & South walls
    win_pitch = 5.9 if lu >= 16.0 else 4.7
    n_wu = 1 if is_outbuilding else max(1, min(4, int((lu - 2.4) / win_pitch)))
    win_w = min(1.80, (lu - 2.4) / max(1, n_wu) * 0.52)
    step_u = (lu - 2.4) / n_wu
    for k in range(n_wu - 1):
        up_mid = -hu + 1.2 + (k + 1.0) * step_u
        pw_h = max(0.24, (step_u - win_w) * 0.5)
        lr.box(ab, up_mid - pw_h, up_mid + pw_h, -hv, -hv + 0.22, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)
        lr.box(ab, up_mid - pw_h, up_mid + pw_h, hv - 0.22, hv, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)
    ped = (commercial and floors >= 2 and not is_outbuilding)
    for fl in range(floors):
        wz0 = plinth_y + fl * fl_h + 0.85
        wz1 = plinth_y + (fl + 1) * fl_h - 0.52
        if wz1 - wz0 < 0.7:
            continue
        for k in range(n_wu):
            uk = -hu + 1.2 + (k + 0.5) * step_u
            add_recessed_window(ab, lr, "N", uk, wz0, wz1, win_w, -hv, M_WHITE, M_GLASS, M_SANDSTONE, 0.22, add_pediment=(ped and fl == 1))
            add_recessed_window(ab, lr, "S", uk, wz0, wz1, win_w, hv, M_WHITE, M_GLASS, M_SANDSTONE, 0.22, add_pediment=(ped and fl == 1))

    if not is_outbuilding:
        n_wv = 1
        step_v = (lv - 2.4) / n_wv
        for fl in range(floors):
            wz0 = plinth_y + fl * fl_h + 0.85
            wz1 = plinth_y + (fl + 1) * fl_h - 0.52
            if wz1 - wz0 < 0.7:
                continue
            for k in range(n_wv):
                vk = -hv + 1.2 + (k + 0.5) * step_v
                add_recessed_window(ab, lr, "W", vk, wz0, wz1, min(1.50, lv * 0.28), -hu, M_WHITE, M_GLASS, M_SANDSTONE, 0.22)
                add_recessed_window(ab, lr, "E", vk, wz0, wz1, min(1.50, lv * 0.28), hu, M_WHITE, M_GLASS, M_SANDSTONE, 0.22)

    # Signature 3D Gruenderzeit Protruding Bay Window (Erker) w/ copper-green pyramid cap on prominent villas!
    if add_erker and not is_outbuilding and floors >= 2 and lu >= 12.0 and rng.random() < 0.55:
        esgn = 1.0 if rng.random() < 0.5 else -1.0
        v_in = esgn * hv
        v_out = esgn * (hv + 1.35)
        eu_w = min(2.4, hu * 0.34)
        ez0 = plinth_y + fl_h * 0.85
        ez1 = eave_y + 0.15
        lr.box(ab, -eu_w, eu_w, min(v_in, v_out), max(v_in, v_out), ez0, ez1, mat_wall, M_COPPER, 4.0)
        # Recessed window on protruding Erker face!
        add_recessed_window(ab, lr, "S" if esgn > 0 else "N", 0.0, ez0 + 0.65, ez1 - 0.55, eu_w * 1.1, v_out, M_WHITE, M_GLASS, M_SANDSTONE, 0.18, proud_box=True)
        # Small patinated copper turret roof atop Erker
        ep0 = lr.pt(-eu_w - 0.15, v_in, ez1)
        ep1 = lr.pt(eu_w + 0.15, v_in, ez1)
        ep2 = lr.pt(eu_w + 0.15, v_out + esgn * 0.15, ez1)
        ep3 = lr.pt(-eu_w - 0.15, v_out + esgn * 0.15, ez1)
        e_tip = lr.pt(0.0, 0.5 * (v_in + v_out), ez1 + 2.35)
        for pa, pb in ((ep0, ep1), (ep1, ep2), (ep2, ep3), (ep3, ep0)):
            if esgn > 0:
                ab.add_tri(pa, pb, e_tip, [(0, 0), (1, 0), (0.5, 1)], M_COPPER)
            else:
                ab.add_tri(pb, pa, e_tip, [(0, 0), (1, 0), (0.5, 1)], M_COPPER)

    # Boulevard cafe/boutique ground-floor storefront on commercial corners
    if commercial and lu >= 13.0 and rng.random() < 0.55:
        add_sign_plate(ab, lr.pt(0.0, hv + 0.08, plinth_y + 1.65), lr.ev, lr.ez, min(9.0, lu * 0.62), 2.9, "cafe_allee", M_ATLAS, M_DARK, 0.08)

    # Roof: Steep Slate Mansard Roof (classic Kassel Gruenderzeit!) OR Overhanging Pitched Gable Roof OR Flat Parapet
    if is_flat:
        lr.box(ab, -hu - 0.15, hu + 0.15, -hv - 0.15, hv + 0.15, eave_y, eave_y + 0.78, M_DARK, M_ASP, 4.0)
    elif mat_roof == M_RSLATE and floors >= 3 and lu >= 12.0:
        # True 3D Mansard Roof: steep lower slate slope rising +2.8 m, capped by upper hipped terrace + dormers!
        oh = 0.45
        ru, rv = hu + oh, hv + oh
        mu, mv = max(1.5, hu - 1.5), max(1.5, hv - 1.5)
        ym = eave_y + 2.85
        n0, n1 = lr.pt(-ru, -rv, eave_y), lr.pt(ru, -rv, eave_y)
        s0, s1 = lr.pt(-ru, rv, eave_y), lr.pt(ru, rv, eave_y)
        mn0, mn1 = lr.pt(-mu, -mv, ym), lr.pt(mu, -mv, ym)
        ms0, ms1 = lr.pt(-mu, mv, ym), lr.pt(mu, mv, ym)
        ab.add_quad(n1, n0, mn0, mn1, [(0, 0), (lu / 3.5, 0), (lu / 3.5, 1), (0, 1)], M_RSLATE)
        ab.add_quad(s0, s1, ms1, ms0, [(0, 0), (lu / 3.5, 0), (lu / 3.5, 1), (0, 1)], M_RSLATE)
        ab.add_quad(n0, s0, ms0, mn0, [(0, 0), (lv / 3.5, 0), (lv / 3.5, 1), (0, 1)], M_RSLATE)
        ab.add_quad(s1, n1, mn1, ms1, [(0, 0), (lv / 3.5, 0), (lv / 3.5, 1), (0, 1)], M_RSLATE)
        ab.add_quad(ms0, ms1, mn1, mn0, [(0, 0), (lu / 4.0, 0), (lu / 4.0, lv / 4.0), (0, lv / 4.0)], M_DARK)
        # Brick chimney + mansard dormer window (Gaube)
        lr.box(ab, hu * 0.3 - 0.35, hu * 0.3 + 0.35, -0.35, 0.35, ym - 0.3, ym + 1.55, M_BRICK, M_DARK, 2.0)
    else:
        ridge_h = max(2.4, min(5.0, lv * 0.30))
        oh = 0.52
        ru, rv = hu + oh, hv + oh
        n0, n1 = lr.pt(-ru, -rv, eave_y - 0.16), lr.pt(ru, -rv, eave_y - 0.16)
        s0, s1 = lr.pt(-ru, rv, eave_y - 0.16), lr.pt(ru, rv, eave_y - 0.16)
        r0, r1 = lr.pt(-ru, 0.0, eave_y + ridge_h), lr.pt(ru, 0.0, eave_y + ridge_h)
        du_r, ds_r = (2 * ru) / 3.6, math.hypot(rv, ridge_h) / 3.6
        ab.add_quad(n1, n0, r0, r1, [(0, 0), (du_r, 0), (du_r, ds_r), (0, ds_r)], mat_roof)
        ab.add_quad(s0, s1, r1, r0, [(0, 0), (du_r, 0), (du_r, ds_r), (0, ds_r)], mat_roof)
        ab.add_quad(n0, n1, r1, r0, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
        ab.add_quad(s1, s0, r0, r1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
        ab.add_tri(lr.pt(-hu, -hv, eave_y), lr.pt(-hu, hv, eave_y), lr.pt(-hu, 0.0, eave_y + ridge_h), [(0, 0), (1, 0), (0.5, 1)], mat_wall)
        ab.add_tri(lr.pt(hu, hv, eave_y), lr.pt(hu, -hv, eave_y), lr.pt(hu, 0.0, eave_y + ridge_h), [(0, 0), (1, 0), (0.5, 1)], mat_wall)
        ab.add_beam(n0, n1, 0.13, 0.13, M_STEEL)
        ab.add_beam(s0, s1, 0.13, 0.13, M_STEEL)
        if not is_outbuilding:
            lr.box(ab, hu * 0.25 - 0.36, hu * 0.25 + 0.36, -0.36, 0.36, eave_y + ridge_h - 0.5, eave_y + ridge_h + 1.2, M_BRICK, M_DARK, 2.0)


def add_ice_train(ab, fr, wx_start, wz_start, deg, length=110.0, rail_y=None):
    """
    Constructs an unmistakable sleek white DB ICE 4 high-speed train:
      - Tapered aerodynamic front & rear nose cones with swept tinted cockpit windshields
      - Full-length white fuselage with iconic traffic-red DB stripe & ribbon passenger windows
      - Articulated dark inter-car bellows, bogie skirts & roof pantographs!
    """
    lr = LocalRot(fr, wx_start, wz_start, deg)
    y0 = rail_y if rail_y is not None else terrain_h(wx_start, wz_start)
    hw = 1.46
    h_bot = y0 + 0.55
    h_top = y0 + 3.85
    nose_l = 8.5
    body_l = max(24.0, length - 2 * nose_l)
    n_cars = max(3, int(round(body_l / 24.5)))
    car_l = body_l / n_cars

    # Main passenger coaches with ICE side livery atlas UVs
    u0_a, v0_a, u1_a, v1_a = KW_ATLAS_UVS["ice_side"]
    for kc in range(n_cars):
        ua = nose_l + kc * car_l + 0.35
        ub = nose_l + (kc + 1) * car_l - 0.35
        # Sleek car shell
        lr.box(ab, ua, ub, -hw, hw, h_bot, h_top, M_WHITE, M_WHITE, 4.0)
        # Side ICE livery decals slightly proud on both sides (-v and +v!)
        p_n0, p_n1, p_n2, p_n3 = lr.pt(ub, -hw - 0.03, h_bot), lr.pt(ua, -hw - 0.03, h_bot), lr.pt(ua, -hw - 0.03, h_top - 0.2), lr.pt(ub, -hw - 0.03, h_top - 0.2)
        ab.add_quad(p_n0, p_n1, p_n2, p_n3, [(u0_a, v0_a), (u1_a, v0_a), (u1_a, v1_a), (u0_a, v1_a)], M_ATLAS)
        p_s0, p_s1, p_s2, p_s3 = lr.pt(ua, hw + 0.03, h_bot), lr.pt(ub, hw + 0.03, h_bot), lr.pt(ub, hw + 0.03, h_top - 0.2), lr.pt(ua, hw + 0.03, h_top - 0.2)
        ab.add_quad(p_s0, p_s1, p_s2, p_s3, [(u0_a, v0_a), (u1_a, v0_a), (u1_a, v1_a), (u0_a, v1_a)], M_ATLAS)
        # Dark inter-car vestibule bellows & roof HVAC fairing
        if kc < n_cars - 1:
            lr.box(ab, ub, ub + 0.72, -hw + 0.14, hw - 0.14, h_bot + 0.2, h_top - 0.15, M_DARK, M_DARK, 2.0)
        lr.box(ab, ua + 3.0, ub - 3.0, -0.85, 0.85, h_top, h_top + 0.28, M_STEEL, M_WHITE, 3.0)
        # Roof pantograph on car 1 and last-1
        if kc == 0 or kc == n_cars - 1:
            pm = 0.5 * (ua + ub)
            ab.add_beam(lr.pt(pm, 0.0, h_top + 0.25), lr.pt(pm + 1.4, 0.0, h_top + 1.25), 0.10, 0.10, M_DARK)
            ab.add_beam(lr.pt(pm + 1.4, 0.0, h_top + 1.25), lr.pt(pm + 0.1, 0.0, h_top + 2.05), 0.10, 0.10, M_DARK)
            ab.add_beam(lr.pt(pm + 0.1, -0.95, h_top + 2.05), lr.pt(pm + 0.1, 0.95, h_top + 2.05), 0.12, 0.08, M_STEEL)

    # Sculpted aerodynamic front (u = 0..nose_l) & rear (u = nose_l+body_l..length) ICE nose cones!
    for end_u, sgn in ((nose_l, -1.0), (nose_l + body_l, 1.0)):
        u_mid = end_u + sgn * 4.2
        u_tip = end_u + sgn * nose_l
        # Rear cabin section -> mid windshield -> pointed aerodynamic nose
        sec = [
            (end_u, hw,      h_bot,        h_top),
            (u_mid, hw * 0.86, h_bot + 0.05, h_top - 0.65),
            (u_tip, hw * 0.28, h_bot + 0.25, h_bot + 1.15),
        ]
        for k in range(2):
            ua_s, wa, ba, ta = sec[k]
            ub_s, wb, bb, tb = sec[k + 1]
            # Order so outward normals always point out
            if sgn > 0:
                p00, p10 = lr.pt(ua_s, -wa, ba), lr.pt(ub_s, -wb, bb)
                p01, p11 = lr.pt(ua_s, wa, ba),  lr.pt(ub_s, wb, bb)
                q00, q10 = lr.pt(ua_s, -wa, ta), lr.pt(ub_s, -wb, tb)
                q01, q11 = lr.pt(ua_s, wa, ta),  lr.pt(ub_s, wb, tb)
            else:
                p00, p10 = lr.pt(ub_s, -wb, bb), lr.pt(ua_s, -wa, ba)
                p01, p11 = lr.pt(ub_s, wb, bb),  lr.pt(ua_s, wa, ba)
                q00, q10 = lr.pt(ub_s, -wb, tb), lr.pt(ua_s, -wa, ta)
                q01, q11 = lr.pt(ub_s, wb, tb),  lr.pt(ua_s, wa, ta)
            ab.add_quad(p10, p00, q00, q10, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)  # North side
            ab.add_quad(p01, p11, q11, q01, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)  # South side
            ab.add_quad(q01, q11, q10, q00, [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS if k == 0 else M_WHITE)  # Windshield / nose hood
        # Red stripe accent along nose flanks + rounded nose tip cap
        lr.box(ab, min(end_u, u_mid), max(end_u, u_mid), -hw * 0.92, hw * 0.92, h_bot + 0.55, h_bot + 0.95, M_RED, M_RED, 2.0)
        # Tip nose front face
        ut, wt, bt, tt = sec[2]
        t0, t1, t2, t3 = lr.pt(ut, -wt, bt), lr.pt(ut, wt, bt), lr.pt(ut, wt, tt), lr.pt(ut, -wt, tt)
        if sgn > 0:
            ab.add_quad(t1, t0, t3, t2, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
        else:
            ab.add_quad(t0, t1, t2, t3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)


def add_deciduous_tree(ab, base_pt, height, crown_r, rng, mat_leaf=M_LEAF1, n_cards=12):
    trunk_h = height * 0.36
    ab.add_cyl(base_pt - Vector((0, 0, 0.6)), base_pt + Vector((0, 0, trunk_h)),
               max(0.16, crown_r * 0.08), max(0.09, crown_r * 0.05), 6, M_BARK)
    crown_c = base_pt + Vector((0, 0, height * 0.62))
    for k in range(n_cards):
        ang = (math.pi * k / n_cards) + rng.uniform(-0.18, 0.18)
        off = Vector((rng.uniform(-0.40, 0.40) * crown_r,
                      rng.uniform(-0.40, 0.40) * crown_r,
                      rng.uniform(-0.32, 0.36) * crown_r))
        c = crown_c + off
        rad = crown_r * rng.uniform(0.58, 0.88)
        ca, sa = math.cos(ang), math.sin(ang)
        rx = Vector((ca, sa, 0.0)) * rad
        tilt = Vector((-sa * 0.22, ca * 0.22, 0.96)).normalized() * rad
        ab.add_quad(c - rx - tilt, c + rx - tilt, c + rx + tilt, c - rx + tilt,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat_leaf)


def add_conifer_tree(ab, base_pt, height, base_r, rng, mat_pine=M_PINE):
    """Tall dark Habichtswald spruce/fir conifer flanking the Bergpark Wasserkaskaden."""
    ab.add_cyl(base_pt - Vector((0, 0, 0.8)), base_pt + Vector((0, 0, height * 0.85)),
               max(0.18, base_r * 0.09), 0.06, 6, M_BARK)
    tiers = 5
    for k in range(tiers):
        t = k / float(tiers)
        z_bot = height * (0.20 + t * 0.68)
        z_top = z_bot + height * 0.24
        rad = base_r * (1.0 - t * 0.72)
        n_c = 4
        for j in range(n_c):
            ang = math.pi * (j / float(n_c)) + k * 0.45
            ca, sa = math.cos(ang), math.sin(ang)
            rx = Vector((ca, sa, 0.0)) * rad
            c_b = base_pt + Vector((0, 0, z_bot))
            c_t = base_pt + Vector((0, 0, z_top))
            ab.add_tri(c_b - rx, c_b + rx, c_t, [(0, 0), (1, 0), (0.5, 1)], mat_pine)
            ab.add_tri(c_b + rx, c_b - rx, c_t, [(0, 0), (1, 0), (0.5, 1)], mat_pine)


def add_streetlamp(ab, base_pt, height=8.4, arm_dir=Vector((0, 1, 0)), double_arm=False):
    ad = arm_dir.normalized()
    top = base_pt + Vector((0, 0, height))
    ab.add_cyl(base_pt - Vector((0, 0, 0.4)), top, 0.10, 0.055, 7, M_DARK)
    dirs = [ad, -ad] if double_arm else [ad]
    for d in dirs:
        tip = top + d * 1.4 + Vector((0, 0, 0.12))
        ab.add_beam(top - Vector((0, 0, 0.15)), tip, 0.06, 0.06, M_DARK)
        ab.add_beam(tip - d * 0.22, tip + d * 0.34, 0.22, 0.10, M_DARK)
        ab.add_beam(tip - d * 0.16, tip + d * 0.26, 0.18, 0.04, M_LAMP)
