#!/usr/bin/env python3
"""
DriveSim 3.0.0 — Big-4 German Hero Landmarks Builder (Seamless All-Germany Map).
Builds 4 standalone photorealistic PBR GLB landmarks in exact lcc_eurasia orientation:
  1. de_berlin_brandenburger_tor.glb   (Brandenburger Tor & Pariser Platz)
  2. de_berlin_fernsehturm.glb         (368 m Berliner Fernsehturm & Urania-Weltzeituhr)
  3. de_frankfurt_skyline_main.glb     (Commerzbank 259 m, Main Tower 200 m, Eurotower 148 m, Euro-Skulptur)
  4. de_koeln_dom_hohenzollern.glb     (157.4 m Koelner Dom & Hohenzollernbruecke West Portal)

Run headless via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/germany_hero_landmarks/build_germany_hero_landmarks.py
"""

import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/germany_hero_landmarks"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "out")
os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Scene & Material Helpers
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def load_image(rel_name: str, is_non_color: bool = False):
    path = os.path.join(TEX_DIR, rel_name)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Missing texture: {path}")
    img = bpy.data.images.load(path, check_existing=True)
    if is_non_color:
        img.colorspace_settings.name = "Non-Color"
    else:
        img.colorspace_settings.name = "sRGB"
    img.pack()
    return img


def make_pbr_mat(
    name: str,
    diff_tex: str = None,
    nor_tex: str = None,
    base_color=(0.7, 0.7, 0.7, 1.0),
    roughness: float = 0.65,
    metallic: float = 0.0,
    nor_strength: float = 0.75,
    emission_color=None,
    emission_strength: float = 0.0,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission_color is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if diff_tex:
        t_node = nt.nodes.new("ShaderNodeTexImage")
        t_node.image = load_image(diff_tex, is_non_color=False)
        t_node.extension = "REPEAT"
        nt.links.new(t_node.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_tex:
        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = load_image(nor_tex, is_non_color=True)
        n_tex.extension = "REPEAT"
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = nor_strength
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ---------------------------------------------------------------------------
# BMesh Geometry & UV Primitives (Consistent Outward Normals + Box/Cyl UVs)
# ---------------------------------------------------------------------------

class MeshBuilder:
    def __init__(self, name: str, materials: list):
        self.name = name
        self.materials = materials
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

    def _apply_box_uvs(self, faces, scale: float = 0.25):
        uv = self.uv_layer
        for f in faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    u, v = co.x * scale, co.y * scale
                elif ax >= ay:
                    u, v = co.y * scale, co.z * scale
                else:
                    u, v = co.x * scale, co.z * scale
                loop[uv].uv = (u, v)

    def add_box(self, center, size, mat_idx: int = 0, yaw_deg: float = 0.0,
                pitch_deg: float = 0.0, roll_deg: float = 0.0, uv_scale: float = 0.22):
        sx, sy, sz = size
        m_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
        m_rot = (
            Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
            @ Matrix.Rotation(math.radians(pitch_deg), 4, "Y")
            @ Matrix.Rotation(math.radians(roll_deg), 4, "X")
        )
        m_trans = Matrix.Translation(Vector(center))
        mat = m_trans @ m_rot @ m_scale
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
        verts = res["verts"]
        vset = set(verts)
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            f.material_index = mat_idx
        self._apply_box_uvs(faces, scale=uv_scale)
        return faces

    def add_uv_quad(self, p0, p1, p2, p3, mat_idx: int = 0,
                    uvs=((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        """Create a single oriented quad with explicit UV corners (p0->p1->p2->p3 CCW looking from front)."""
        vs = [self.bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
        f = self.bm.faces.new(vs)
        f.material_index = mat_idx
        for loop, uv_c in zip(f.loops, uvs):
            loop[self.uv_layer].uv = uv_c
        return f

    def add_frustum(self, center_xy, z0: float, z1: float, r0: float, r1: float,
                    segs: int = 24, mat_idx: int = 0, cap_bottom: bool = True,
                    cap_top: bool = True, u_tiles: float = 4.0, v_tiles: float = 1.0,
                    rot_deg: float = 0.0, smooth: bool = False, flute_amp: float = 0.0):
        cx, cy = center_xy
        rot0 = math.radians(rot_deg)
        ring0 = []
        ring1 = []
        for i in range(segs):
            ang = rot0 + 2.0 * math.pi * i / segs
            f_mul = 1.0 - flute_amp * (1.0 if (i % 2 == 1) else 0.0)
            x0 = cx + math.cos(ang) * r0 * f_mul
            y0 = cy + math.sin(ang) * r0 * f_mul
            x1 = cx + math.cos(ang) * r1 * f_mul
            y1 = cy + math.sin(ang) * r1 * f_mul
            ring0.append(self.bm.verts.new((x0, y0, z0)))
            ring1.append(self.bm.verts.new((x1, y1, z1)))

        uv = self.uv_layer
        side_faces = []
        for i in range(segs):
            j = (i + 1) % segs
            u0 = (i / segs) * u_tiles
            u1 = ((i + 1) / segs) * u_tiles
            if r1 > 1e-4 and r0 > 1e-4:
                f = self.bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
                f.material_index = mat_idx
                f.smooth = smooth
                coords = [(u0, 0.0), (u1, 0.0), (u1, v_tiles), (u0, v_tiles)]
                for loop, c in zip(f.loops, coords):
                    loop[uv].uv = c
                side_faces.append(f)
            elif r1 <= 1e-4:
                apex = self.bm.verts.new((cx, cy, z1)) if i == 0 else ring1[0]
                if i == 0:
                    ring1[0] = apex
                f = self.bm.faces.new((ring0[i], ring0[j], ring1[0]))
                f.material_index = mat_idx
                f.smooth = smooth
                for loop, c in zip(f.loops, [(u0, 0.0), (u1, 0.0), (0.5 * (u0 + u1), v_tiles)]):
                    loop[uv].uv = c
                side_faces.append(f)

        if cap_bottom and r0 > 1e-4:
            fb = self.bm.faces.new(list(reversed(ring0)))
            fb.material_index = mat_idx
            self._apply_box_uvs([fb], scale=0.2)
        if cap_top and r1 > 1e-4:
            ft = self.bm.faces.new(ring1)
            ft.material_index = mat_idx
            self._apply_box_uvs([ft], scale=0.2)
        return side_faces

    def add_polygon_prism(self, pts_xy, z0: float, z1: float, mat_idx: int = 0,
                          cap_bottom: bool = True, cap_top: bool = True,
                          u_scale: float = 0.08, v_scale: float = 0.08,
                          top_mat_idx: int = None):
        """Extrude an ordered CCW 2D polygon from z0 to z1 with clean perimeter UVs."""
        if top_mat_idx is None:
            top_mat_idx = mat_idx
        n = len(pts_xy)
        bot = [self.bm.verts.new((x, y, z0)) for x, y in pts_xy]
        top = [self.bm.verts.new((x, y, z1)) for x, y in pts_xy]
        uv = self.uv_layer
        acc_u = 0.0
        for i in range(n):
            j = (i + 1) % n
            dx = pts_xy[j][0] - pts_xy[i][0]
            dy = pts_xy[j][1] - pts_xy[i][1]
            seg_len = math.hypot(dx, dy)
            u0 = acc_u * u_scale
            u1 = (acc_u + seg_len) * u_scale
            acc_u += seg_len
            f = self.bm.faces.new((bot[i], bot[j], top[j], top[i]))
            f.material_index = mat_idx
            vh = (z1 - z0) * v_scale
            for loop, c in zip(f.loops, [(u0, 0.0), (u1, 0.0), (u1, vh), (u0, vh)]):
                loop[uv].uv = c
        if cap_bottom:
            fb = self.bm.faces.new(list(reversed(bot)))
            fb.material_index = mat_idx
            self._apply_box_uvs([fb], scale=u_scale)
        if cap_top:
            ft = self.bm.faces.new(top)
            ft.material_index = top_mat_idx
            self._apply_box_uvs([ft], scale=u_scale)

    def add_tube(self, p0, p1, r0: float, r1: float = None, segs: int = 8,
                 mat_idx: int = 0, cap: bool = True, smooth: bool = True):
        if r1 is None:
            r1 = r0
        v0 = Vector(p0)
        v1 = Vector(p1)
        d = v1 - v0
        ln = d.length
        if ln < 1e-5:
            return
        axis = d / ln
        ref = Vector((0, 0, 1)) if abs(axis.z) < 0.92 else Vector((1, 0, 0))
        u_ax = axis.cross(ref).normalized()
        v_ax = axis.cross(u_ax).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            off = u_ax * ca + v_ax * sa
            ring0.append(self.bm.verts.new(v0 + off * r0))
            ring1.append(self.bm.verts.new(v1 + off * r1))
        uv = self.uv_layer
        for i in range(segs):
            j = (i + 1) % segs
            f = self.bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
            f.material_index = mat_idx
            f.smooth = smooth
            for loop, c in zip(f.loops, [(i / segs, 0), ((i + 1) / segs, 0), ((i + 1) / segs, ln * 0.5), (i / segs, ln * 0.5)]):
                loop[uv].uv = c
        if cap:
            fb = self.bm.faces.new(list(reversed(ring0)))
            fb.material_index = mat_idx
            ft = self.bm.faces.new(ring1)
            ft.material_index = mat_idx

    def add_sphere(self, center, radius: float, segs: int = 12, rings: int = 8,
                   mat_idx: int = 0, scale_xyz=(1.0, 1.0, 1.0), smooth: bool = True):
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale_xyz[0], scale_xyz[1], scale_xyz[2], 1.0))
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=radius, matrix=m)
        vset = set(res["verts"])
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            f.material_index = mat_idx
            f.smooth = smooth
        self._apply_box_uvs(faces, scale=0.4)

    def add_gable_roof(self, center_xy, length_x: float, width_y: float,
                       z_eave: float, z_ridge: float, mat_idx: int = 0,
                       gable_mat_idx: int = 0, ridge_along_x: bool = True, uv_scale: float = 0.14):
        cx, cy = center_xy
        hx, hy = length_x * 0.5, width_y * 0.5
        if ridge_along_x:
            v_sw = self.bm.verts.new((cx - hx, cy - hy, z_eave))
            v_se = self.bm.verts.new((cx + hx, cy - hy, z_eave))
            v_ne = self.bm.verts.new((cx + hx, cy + hy, z_eave))
            v_nw = self.bm.verts.new((cx - hx, cy + hy, z_eave))
            v_rw = self.bm.verts.new((cx - hx, cy, z_ridge))
            v_re = self.bm.verts.new((cx + hx, cy, z_ridge))
            f_s = self.bm.faces.new((v_sw, v_se, v_re, v_rw))
            f_n = self.bm.faces.new((v_ne, v_nw, v_rw, v_re))
            f_w = self.bm.faces.new((v_nw, v_sw, v_rw))
            f_e = self.bm.faces.new((v_se, v_ne, v_re))
        else:
            v_sw = self.bm.verts.new((cx - hx, cy - hy, z_eave))
            v_se = self.bm.verts.new((cx + hx, cy - hy, z_eave))
            v_ne = self.bm.verts.new((cx + hx, cy + hy, z_eave))
            v_nw = self.bm.verts.new((cx - hx, cy + hy, z_eave))
            v_rs = self.bm.verts.new((cx, cy - hy, z_ridge))
            v_rn = self.bm.verts.new((cx, cy + hy, z_ridge))
            f_s = self.bm.faces.new((v_se, v_ne, v_rn, v_rs))
            f_n = self.bm.faces.new((v_nw, v_sw, v_rs, v_rn))
            f_w = self.bm.faces.new((v_sw, v_se, v_rs))
            f_e = self.bm.faces.new((v_ne, v_nw, v_rn))
        for f in (f_s, f_n):
            f.material_index = mat_idx
        for f in (f_w, f_e):
            f.material_index = gable_mat_idx
        self._apply_box_uvs([f_s, f_n, f_w, f_e], scale=uv_scale)

    def add_hip_roof(self, center_xy, length_x: float, width_y: float,
                     z_eave: float, z_ridge: float, inset: float,
                     mat_idx: int = 0, uv_scale: float = 0.16):
        cx, cy = center_xy
        hx, hy = length_x * 0.5, width_y * 0.5
        rx = max(0.05, hx - inset)
        ry = max(0.05, hy - inset)
        b0 = self.bm.verts.new((cx - hx, cy - hy, z_eave))
        b1 = self.bm.verts.new((cx + hx, cy - hy, z_eave))
        b2 = self.bm.verts.new((cx + hx, cy + hy, z_eave))
        b3 = self.bm.verts.new((cx - hx, cy + hy, z_eave))
        t0 = self.bm.verts.new((cx - rx, cy - ry, z_ridge))
        t1 = self.bm.verts.new((cx + rx, cy - ry, z_ridge))
        t2 = self.bm.verts.new((cx + rx, cy + ry, z_ridge))
        t3 = self.bm.verts.new((cx - rx, cy + ry, z_ridge))
        fs = [
            self.bm.faces.new((b0, b1, t1, t0)),
            self.bm.faces.new((b1, b2, t2, t1)),
            self.bm.faces.new((b2, b3, t3, t2)),
            self.bm.faces.new((b3, b0, t0, t3)),
            self.bm.faces.new((t0, t1, t2, t3)),
        ]
        for f in fs:
            f.material_index = mat_idx
        self._apply_box_uvs(fs, scale=uv_scale)

    def rotate_z(self, yaw_deg: float):
        if abs(yaw_deg) > 1e-4:
            bmesh.ops.rotate(
                self.bm,
                cent=(0.0, 0.0, 0.0),
                matrix=Matrix.Rotation(math.radians(yaw_deg), 3, "Z"),
                verts=self.bm.verts,
            )

    def finalize(self):
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.materials:
            me.materials.append(m)
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(obj)
        tri_count = sum(max(1, len(p.vertices) - 2) for p in me.polygons)
        return obj, tri_count


def export_glb(filepath: str):
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=True,
        export_image_format="JPEG",
        export_jpeg_quality=85,
        export_draco_mesh_compression_enable=False,
    )
    sz_mb = os.path.getsize(filepath) / (1024 * 1024)
    print(f"Exported {os.path.basename(filepath)} ({sz_mb:.2f} MiB)")


# ---------------------------------------------------------------------------
# 1. BRANDENBURGER TOR & PARISER PLATZ (Berlin)
# ---------------------------------------------------------------------------

def build_brandenburger_tor():
    reset_scene()
    m_sand = make_pbr_mat("BT_Sandstone", "de_bt_sandstone_diff.jpg", "ph_sandstone_nor.jpg",
                          roughness=0.72, nor_strength=0.65)
    m_sand_dark = make_pbr_mat("BT_Sandstone_Trim", "de_bt_sandstone_diff.jpg", "ph_sandstone_nor.jpg",
                               roughness=0.78, nor_strength=0.70)
    # Darken trim via shader multiply node
    m_relief = make_pbr_mat("BT_Relief", "de_bt_relief_frieze.jpg", "ph_sandstone_nor.jpg",
                            roughness=0.70, nor_strength=0.65)
    m_bronze = make_pbr_mat("BT_Quadriga_Bronze", "de_bt_quadriga_bronze.jpg", "ph_verdigris_nor.jpg",
                            roughness=0.38, metallic=0.78, nor_strength=0.55)
    m_gold = make_pbr_mat("BT_Gold_Accent", base_color=(0.82, 0.68, 0.28, 1.0),
                          roughness=0.28, metallic=0.88)
    m_cobble = make_pbr_mat("BT_Pariser_Cobble", "ph_cobble_diff.jpg", "ph_cobble_nor.jpg",
                            roughness=0.82, nor_strength=0.75)
    m_granite = make_pbr_mat("BT_Granite_Curb", "ph_granite_diff.jpg", "ph_sandstone_nor.jpg",
                             roughness=0.75, nor_strength=0.45)
    m_glass = make_pbr_mat("BT_Wachhaus_Glass", base_color=(0.10, 0.14, 0.18, 1.0),
                           roughness=0.14, metallic=0.25)
    m_roof = make_pbr_mat("BT_Copper_Roof", "de_koeln_roof_patina.jpg", "ph_verdigris_nor.jpg",
                          roughness=0.55, metallic=0.35, nor_strength=0.45)

    mats = [m_sand, m_sand_dark, m_relief, m_bronze, m_gold, m_cobble, m_granite, m_glass, m_roof]
    M_SAND, M_TRIM, M_REL, M_BRZ, M_GLD, M_COB, M_GRN, M_GLS, M_ROOF = range(9)

    mb = MeshBuilder("Brandenburger_Tor", mats)

    # 1. Pariser Platz Cobblestone Apron & Deep Foundation Skirt (-4.0 m)
    mb.add_box((1.5, 0.0, -1.98), (22.0, 71.0, 4.08), mat_idx=M_COB, uv_scale=0.32)
    # Granite curb trims along north/south edges and pedestrian walkways under outer arches
    for sgn in (-1.0, 1.0):
        mb.add_box((1.5, sgn * 35.8, -1.94), (22.6, 0.9, 4.18), mat_idx=M_GRN, uv_scale=0.3)
        # Raised stone plinths under Wachhaeuser pavilions
        mb.add_box((0.0, sgn * 23.6, 0.18), (15.4, 18.8, 0.36), mat_idx=M_GRN, uv_scale=0.25)
        # Raised stone sidewalks flanking central royal archway
        mb.add_box((0.0, sgn * 10.8, 0.16), (12.4, 5.2, 0.32), mat_idx=M_GRN, uv_scale=0.28)
        mb.add_box((0.0, sgn * 6.2, 0.14), (12.4, 3.6, 0.28), mat_idx=M_GRN, uv_scale=0.28)

    # 2. 12 Fluted Doric Columns (2 rows of 6 -> 5 passageways, royal center 5.5 m wide!)
    col_ys = [-13.0, -8.5, -3.9, 3.9, 8.5, 13.0]
    col_xs = [-4.25, 4.25]
    for cy in col_ys:
        for cx in col_xs:
            # Square column base step
            mb.add_box((cx, cy, 0.22), (2.05, 2.05, 0.44), mat_idx=M_SAND, uv_scale=0.25)
            # 20-fluted tapered Doric shaft (40 segs with alternating flute indent)
            mb.add_frustum((cx, cy), 0.44, 14.05, 0.88, 0.72, segs=32, mat_idx=M_SAND,
                           cap_bottom=False, cap_top=True, u_tiles=4.0, v_tiles=3.0,
                           smooth=False, flute_amp=0.055)
            # Necking astragal rings
            mb.add_frustum((cx, cy), 14.05, 14.22, 0.75, 0.75, segs=20, mat_idx=M_SAND, u_tiles=2.0, v_tiles=0.3)
            # Flared Doric echinus capital
            mb.add_frustum((cx, cy), 14.22, 14.68, 0.74, 1.06, segs=20, mat_idx=M_SAND, u_tiles=2.0, v_tiles=0.5, smooth=True)
            # Square Doric abacus slab
            mb.add_box((cx, cy, 14.88), (2.06, 2.06, 0.40), mat_idx=M_SAND, uv_scale=0.25)

        # Interior passage dividing walls with classical pilasters & recessed relief niches
        # connecting East & West columns on each column axis
        mb.add_box((0.0, cy, 7.65), (6.9, 1.08, 14.6), mat_idx=M_SAND, uv_scale=0.20)
        # Pilaster base & cornice bands inside passageways
        mb.add_box((0.0, cy, 0.55), (7.1, 1.32, 0.65), mat_idx=M_SAND, uv_scale=0.25)
        mb.add_box((0.0, cy, 14.55), (7.1, 1.34, 0.70), mat_idx=M_SAND, uv_scale=0.25)
        # Recessed sculptural niche frames on passage walls
        for sgn_n in (-1.0, 1.0):
            if abs(cy) < 12.5 or (cy * sgn_n < 0):
                ny = cy + sgn_n * 0.56
                mb.add_box((0.0, ny, 6.4), (2.8, 0.14, 4.6), mat_idx=M_TRIM, uv_scale=0.25)
                mb.add_box((0.0, ny, 8.95), (3.1, 0.24, 0.35), mat_idx=M_SAND, uv_scale=0.25)

    # Coffered ceiling beams spanning across all 5 passageways
    mb.add_box((0.0, 0.0, 14.82), (9.6, 27.6, 0.48), mat_idx=M_SAND, uv_scale=0.20)
    for y_beam in (-10.75, -6.2, -1.6, 1.6, 6.2, 10.75):
        mb.add_box((0.0, y_beam, 14.50), (9.2, 0.42, 0.32), mat_idx=M_SAND, uv_scale=0.25)

    # 3. Classical Doric Entablature (Architrave, 3D Triglyph/Metope Frieze, Dentil Cornice)
    # Architrave (z = 15.05..16.10)
    mb.add_box((0.0, 0.0, 15.58), (11.2, 28.4, 1.06), mat_idx=M_SAND, uv_scale=0.18)
    mb.add_box((0.0, 0.0, 16.16), (11.55, 28.7, 0.18), mat_idx=M_SAND, uv_scale=0.20)

    # Frieze core (z = 16.25..17.42)
    mb.add_box((0.0, 0.0, 16.84), (11.1, 28.3, 1.18), mat_idx=M_SAND, uv_scale=0.18)
    # Front (East +X) and Back (West -X) textured Triglyph/Metope frieze quads (lower half of relief atlas v=0..0.5)
    mb.add_uv_quad((5.58, -14.1, 16.25), (5.58, 14.1, 16.25), (5.58, 14.1, 17.42), (5.58, -14.1, 17.42),
                   mat_idx=M_REL, uvs=((0.0, 0.0), (4.0, 0.0), (4.0, 0.49), (0.0, 0.49)))
    mb.add_uv_quad((-5.58, 14.1, 16.25), (-5.58, -14.1, 16.25), (-5.58, -14.1, 17.42), (-5.58, 14.1, 17.42),
                   mat_idx=M_REL, uvs=((0.0, 0.0), (4.0, 0.0), (4.0, 0.49), (0.0, 0.49)))
    # Physical 3D projecting triglyph blocks on East & West facades
    for i in range(19):
        ty = -13.5 + i * 1.50
        for sx in (-5.62, 5.62):
            mb.add_box((sx, ty, 16.84), (0.20, 0.46, 1.14), mat_idx=M_SAND, uv_scale=0.4)

    # Projecting Dentil & Mutule Cornice (z = 17.42..18.32)
    mb.add_box((0.0, 0.0, 17.60), (11.9, 29.2, 0.36), mat_idx=M_SAND, uv_scale=0.18)
    mb.add_box((0.0, 0.0, 17.98), (12.85, 30.2, 0.42), mat_idx=M_SAND, uv_scale=0.18)
    mb.add_box((0.0, 0.0, 18.26), (12.45, 29.8, 0.22), mat_idx=M_SAND, uv_scale=0.18)

    # 4. Stepped Neoclassical Attic Pedestal & Sculpted Bas-Relief (z = 18.35..20.95)
    # Full-width lower parapet step
    mb.add_box((0.0, 0.0, 18.92), (10.6, 27.8, 1.16), mat_idx=M_SAND, uv_scale=0.18)
    # Central elevated Attic podium for the Quadriga
    mb.add_box((0.0, 0.0, 19.88), (8.8, 14.6, 2.02), mat_idx=M_SAND, uv_scale=0.18)
    # Carved Classical Relief Panel ("Triumphal Procession of Peace") on East & West Attic faces (upper half v=0.52..0.98)
    mb.add_uv_quad((4.44, -6.6, 18.95), (4.44, 6.6, 18.95), (4.44, 6.6, 20.62), (4.44, -6.6, 20.62),
                   mat_idx=M_REL, uvs=((0.0, 0.52), (1.0, 0.52), (1.0, 0.98), (0.0, 0.98)))
    mb.add_uv_quad((-4.44, 6.6, 18.95), (-4.44, -6.6, 18.95), (-4.44, -6.6, 20.62), (-4.44, 6.6, 20.62),
                   mat_idx=M_REL, uvs=((0.0, 0.52), (1.0, 0.52), (1.0, 0.98), (0.0, 0.98)))
    # Attic capping cornice
    mb.add_box((0.0, 0.0, 20.96), (9.4, 15.2, 0.34), mat_idx=M_SAND, uv_scale=0.18)
    # Flanking sandstone roof pedestals/acroteria at north/south ends of parapet
    for sgn in (-1.0, 1.0):
        mb.add_box((0.0, sgn * 12.6, 19.72), (3.4, 2.2, 0.64), mat_idx=M_SAND, uv_scale=0.25)

    # 5. 3D Sculpted Verdigris-Bronze QUADRIGA (facing EAST +X toward Pariser Platz, z = 21.1..26.3 m!)
    mb.add_box((0.2, 0.0, 21.42), (6.4, 4.6, 0.62), mat_idx=M_BRZ, uv_scale=0.35)
    mb.add_box((0.2, 0.0, 21.78), (5.8, 4.1, 0.16), mat_idx=M_BRZ, uv_scale=0.35)

    # Helper to sculpt one prancing bronze horse facing local +X (yawed outward slightly)
    def add_bronze_horse(hx: float, hy: float, base_z: float, yaw_d: float, phase: int):
        rad = math.radians(yaw_d)
        ca, sa = math.cos(rad), math.sin(rad)

        def pt(dx, dy, dz):
            return (hx + dx * ca - dy * sa, hy + dx * sa + dy * ca, base_z + dz)

        # Muscular barrel torso (3 overlapping organic spheres/tubes)
        mb.add_sphere(pt(0.0, 0.0, 1.48), 0.44, segs=10, rings=7, mat_idx=M_BRZ, scale_xyz=(1.55, 0.85, 0.92))
        mb.add_sphere(pt(0.62, 0.0, 1.56), 0.42, segs=10, rings=7, mat_idx=M_BRZ, scale_xyz=(1.05, 0.88, 1.00))
        mb.add_sphere(pt(-0.62, 0.0, 1.46), 0.41, segs=10, rings=7, mat_idx=M_BRZ, scale_xyz=(1.05, 0.86, 0.96))
        # Arched neck & sculpted head
        mb.add_tube(pt(0.74, 0.0, 1.66), pt(1.22, 0.0, 2.38), 0.30, 0.19, segs=10, mat_idx=M_BRZ)
        mb.add_sphere(pt(1.25, 0.0, 2.42), 0.21, segs=8, rings=6, mat_idx=M_BRZ, scale_xyz=(1.2, 0.78, 0.9))
        mb.add_tube(pt(1.28, 0.0, 2.42), pt(1.66, 0.0, 2.08), 0.16, 0.10, segs=8, mat_idx=M_BRZ)
        # Pricked ears & flowing mane crest
        for es in (-0.09, 0.09):
            mb.add_tube(pt(1.20, es, 2.55), pt(1.24, es * 1.15, 2.75), 0.04, 0.015, segs=6, mat_idx=M_BRZ)
        mb.add_tube(pt(1.10, 0.0, 2.52), pt(0.55, 0.0, 1.92), 0.08, 0.06, segs=6, mat_idx=M_BRZ)
        # Sweeping arched tail
        mb.add_tube(pt(-0.96, 0.0, 1.58), pt(-1.35, 0.0, 1.25), 0.09, 0.07, segs=7, mat_idx=M_BRZ)
        mb.add_tube(pt(-1.35, 0.0, 1.25), pt(-1.52, 0.0, 0.58), 0.07, 0.03, segs=7, mat_idx=M_BRZ)

        # Articulated 4 legs (dynamic prancing stride!)
        lift_l = 0.42 if (phase % 2 == 0) else 0.08
        lift_r = 0.08 if (phase % 2 == 0) else 0.42
        # Front left & right legs
        mb.add_tube(pt(0.68, 0.20, 1.38), pt(0.92, 0.20, 0.78 + lift_l * 0.7), 0.11, 0.08, segs=7, mat_idx=M_BRZ)
        mb.add_tube(pt(0.92, 0.20, 0.78 + lift_l * 0.7), pt(1.14 if lift_l > 0.2 else 0.78, 0.20, lift_l), 0.075, 0.065, segs=7, mat_idx=M_BRZ)
        mb.add_tube(pt(0.68, -0.20, 1.38), pt(0.92, -0.20, 0.78 + lift_r * 0.7), 0.11, 0.08, segs=7, mat_idx=M_BRZ)
        mb.add_tube(pt(0.92, -0.20, 0.78 + lift_r * 0.7), pt(1.14 if lift_r > 0.2 else 0.78, -0.20, lift_r), 0.075, 0.065, segs=7, mat_idx=M_BRZ)
        # Hind left & right legs
        mb.add_tube(pt(-0.66, 0.22, 1.36), pt(-0.88, 0.22, 0.72), 0.12, 0.085, segs=7, mat_idx=M_BRZ)
        mb.add_tube(pt(-0.88, 0.22, 0.72), pt(-0.74, 0.22, 0.0), 0.08, 0.065, segs=7, mat_idx=M_BRZ)
        mb.add_tube(pt(-0.66, -0.22, 1.36), pt(-0.84, -0.22, 0.74), 0.12, 0.085, segs=7, mat_idx=M_BRZ)
        mb.add_tube(pt(-0.84, -0.22, 0.74), pt(-0.98, -0.22, 0.0), 0.08, 0.065, segs=7, mat_idx=M_BRZ)
        # Reins back to Victoria's hand
        mb.add_tube(pt(1.45, 0.0, 2.18), (-1.55, hy * 0.25, base_z + 2.35), 0.025, 0.025, segs=5, mat_idx=M_BRZ)

    horse_specs = [
        (1.35, -1.85, -11.0, 0),
        (1.65, -0.62, -3.5, 1),
        (1.65, 0.62, 3.5, 0),
        (1.35, 1.85, 11.0, 1),
    ]
    for hx, hy, hyaw, ph in horse_specs:
        add_bronze_horse(hx, hy, 21.86, hyaw, ph)

    # Classical 2-Wheeled Bronze Chariot (x = -1.75)
    cz = 21.86
    mb.add_tube((-1.75, -1.32, cz + 0.78), (-1.75, 1.32, cz + 0.78), 0.08, 0.08, segs=8, mat_idx=M_BRZ)
    # Central chariot draw-pole
    mb.add_tube((-1.50, 0.0, cz + 0.78), (1.75, 0.0, cz + 1.48), 0.065, 0.055, segs=8, mat_idx=M_BRZ)
    mb.add_tube((1.45, -1.95, cz + 1.48), (1.45, 1.95, cz + 1.48), 0.055, 0.055, segs=8, mat_idx=M_BRZ)
    # Spoked bronze wheels (left & right)
    for wy in (-1.22, 1.22):
        r_wh = 0.78
        w_segs = 16
        for k in range(w_segs):
            a0 = 2.0 * math.pi * k / w_segs
            a1 = 2.0 * math.pi * (k + 1) / w_segs
            p0 = (-1.75 + math.cos(a0) * r_wh, wy, cz + r_wh + math.sin(a0) * r_wh)
            p1 = (-1.75 + math.cos(a1) * r_wh, wy, cz + r_wh + math.sin(a1) * r_wh)
            mb.add_tube(p0, p1, 0.065, 0.065, segs=6, mat_idx=M_BRZ)
        for k in range(8):
            ang = 2.0 * math.pi * k / 8
            mb.add_tube((-1.75, wy, cz + r_wh),
                        (-1.75 + math.cos(ang) * r_wh, wy, cz + r_wh + math.sin(ang) * r_wh),
                        0.035, 0.035, segs=5, mat_idx=M_BRZ)
    # Chariot curved shell
    mb.add_frustum((-1.65, 0.0), cz + 0.72, cz + 1.85, 0.92, 1.02, segs=14, mat_idx=M_BRZ, u_tiles=2.0, v_tiles=1.0, smooth=True)

    # Winged Goddess Victoria standing in chariot + Prussian Eagle/Iron Cross Staff (z up to 26.35 m!)
    vx = -1.78
    mb.add_frustum((vx, 0.0), cz + 1.20, cz + 2.55, 0.42, 0.28, segs=10, mat_idx=M_BRZ, smooth=True)
    mb.add_sphere((vx, 0.0, cz + 2.75), 0.24, segs=10, rings=7, mat_idx=M_BRZ, scale_xyz=(0.95, 1.15, 1.2))
    mb.add_sphere((vx + 0.04, 0.0, cz + 3.16), 0.16, segs=8, rings=6, mat_idx=M_BRZ)
    # Dramatic swept-back feathered bronze wings!
    for ws in (-1.0, 1.0):
        wing_pts = [
            (vx - 0.10, ws * 0.20, cz + 2.75),
            (vx - 0.85, ws * 0.88, cz + 3.65),
            (vx - 1.55, ws * 1.15, cz + 3.18),
            (vx - 0.92, ws * 0.42, cz + 2.15),
        ]
        for k in range(3):
            mb.add_tube(wing_pts[k], wing_pts[k + 1], 0.12 - k * 0.02, 0.09 - k * 0.015, segs=6, mat_idx=M_BRZ)
        # Inner feathered wing membrane box
        mb.add_box((vx - 0.78, ws * 0.65, cz + 2.95), (1.35, 0.10, 0.95), mat_idx=M_BRZ,
                   yaw_deg=ws * 28.0, pitch_deg=-26.0, uv_scale=0.5)
    # Outstretched right arm holding tall Triumphal Staff crowned with Wreath + Iron Cross + Eagle
    mb.add_tube((vx, -0.24, cz + 2.75), (vx + 0.45, -0.42, cz + 3.05), 0.075, 0.06, segs=6, mat_idx=M_BRZ)
    mb.add_tube((vx + 0.45, -0.42, cz + 1.70), (vx + 0.45, -0.42, cz + 4.35), 0.045, 0.035, segs=8, mat_idx=M_BRZ)
    # Wreath ring + Iron Cross + Eagle finial (z = 25.5..26.4 m)
    w_cx, w_cy, w_cz = vx + 0.45, -0.42, cz + 3.92
    for k in range(12):
        a0, a1 = 2.0 * math.pi * k / 12, 2.0 * math.pi * (k + 1) / 12
        mb.add_tube((w_cx, w_cy + math.cos(a0) * 0.34, w_cz + math.sin(a0) * 0.34),
                    (w_cx, w_cy + math.cos(a1) * 0.34, w_cz + math.sin(a1) * 0.34),
                    0.05, 0.05, segs=6, mat_idx=M_GLD)
    mb.add_box((w_cx, w_cy, w_cz), (0.06, 0.42, 0.14), mat_idx=M_GLD)
    mb.add_box((w_cx, w_cy, w_cz), (0.06, 0.14, 0.42), mat_idx=M_GLD)
    # Perched Eagle with spread wings atop wreath
    mb.add_sphere((w_cx, w_cy, w_cz + 0.46), 0.13, segs=8, rings=6, mat_idx=M_BRZ)
    for ws in (-1.0, 1.0):
        mb.add_tube((w_cx, w_cy, w_cz + 0.48), (w_cx - 0.06, w_cy + ws * 0.44, w_cz + 0.68), 0.06, 0.03, segs=6, mat_idx=M_BRZ)

    # 6. Flanking Classical Wachhaeuser Gatehouse Pavilions (North & South, total span = 65.5 m!)
    for sgn in (-1.0, 1.0):
        wy = sgn * 23.6
        # Core ashlar pavilion volume
        mb.add_box((0.0, wy, 5.15), (9.4, 17.6, 9.7), mat_idx=M_SAND, uv_scale=0.18)
        # 6 slender Doric portico columns on East (+5.8) and West (-5.8) pavilion fronts
        for p_x in (-5.75, 5.75):
            for c_off in (-7.4, -4.44, -1.48, 1.48, 4.44, 7.4):
                cy_c = wy + c_off
                mb.add_box((p_x, cy_c, 0.48), (1.08, 1.08, 0.28), mat_idx=M_SAND, uv_scale=0.3)
                mb.add_frustum((p_x, cy_c), 0.62, 8.20, 0.44, 0.36, segs=18, mat_idx=M_SAND,
                               u_tiles=3.0, v_tiles=2.5, flute_amp=0.05)
                mb.add_frustum((p_x, cy_c), 8.20, 8.52, 0.38, 0.56, segs=16, mat_idx=M_SAND, smooth=True)
                mb.add_box((p_x, cy_c, 8.66), (1.12, 1.12, 0.28), mat_idx=M_SAND, uv_scale=0.3)
        # Recessed tall windows along East/West pavilion walls behind portico
        for w_off in (-5.9, -2.95, 0.0, 2.95, 5.9):
            for p_x in (-4.72, 4.72):
                mb.add_box((p_x, wy + w_off, 4.4), (0.14, 1.45, 3.8), mat_idx=M_GLS, uv_scale=0.3)
                mb.add_box((p_x + (0.08 if p_x > 0 else -0.08), wy + w_off, 6.45), (0.24, 1.75, 0.28), mat_idx=M_SAND, uv_scale=0.3)
        # Classical Doric entablature & cornice crowning each Wachhaus
        mb.add_box((0.0, wy, 9.48), (13.4, 18.2, 1.38), mat_idx=M_SAND, uv_scale=0.18)
        mb.add_box((0.0, wy, 10.35), (14.4, 19.2, 0.40), mat_idx=M_SAND, uv_scale=0.18)
        # Low hipped patinated copper roof
        mb.add_hip_roof((0.0, wy), 13.4, 18.2, 10.55, 12.10, inset=4.2, mat_idx=M_ROOF, uv_scale=0.18)

    # Rotate whole monument to exact Berlin Unter den Linden East axis (+15.15 deg CCW in Blender!)
    mb.rotate_z(15.15)
    _, tris = mb.finalize()
    out_path = os.path.join(OUT_DIR, "de_berlin_brandenburger_tor.glb")
    export_glb(out_path)
    print(f"[1/4] Brandenburger Tor built: {tris:,} tris")
    return tris


# ---------------------------------------------------------------------------
# 2. 368 m BERLINER FERNSEHTURM & URANIA-WELTZEITUHR (Berlin Alexanderplatz)
# ---------------------------------------------------------------------------

def build_fernsehturm():
    reset_scene()
    m_conc = make_pbr_mat("FT_Concrete", "de_fernsehturm_concrete.jpg", "ph_concrete_nor.jpg",
                          roughness=0.76, nor_strength=0.60)
    m_sphere = make_pbr_mat("FT_Sphere_Steel", "de_fernsehturm_sphere_steel.jpg", "ph_metal_nor.jpg",
                            roughness=0.22, metallic=0.86, nor_strength=0.55)
    m_win = make_pbr_mat("FT_Panoramic_Glass", "de_fernsehturm_window_belt.jpg",
                         roughness=0.14, metallic=0.30)
    m_red = make_pbr_mat("FT_Aviation_Red", base_color=(0.76, 0.10, 0.08, 1.0), roughness=0.40)
    m_white = make_pbr_mat("FT_Aviation_White", base_color=(0.90, 0.91, 0.92, 1.0), roughness=0.42)
    m_clinker = make_pbr_mat("FT_Base_Clinker", base_color=(0.50, 0.22, 0.16, 1.0),
                             nor_tex="ph_sandstone_nor.jpg", roughness=0.80, nor_strength=0.55)
    m_dark_steel = make_pbr_mat("FT_Dark_Steel", "ph_bridge_steel_diff.jpg", "ph_bridge_steel_nor.jpg",
                                roughness=0.45, metallic=0.72, nor_strength=0.45)
    m_granite = make_pbr_mat("FT_Granite_Plaza", "ph_granite_diff.jpg", "ph_concrete_nor.jpg",
                             roughness=0.74, nor_strength=0.40)
    m_welt = make_pbr_mat("FT_Weltzeituhr_Cities", "de_weltzeituhr_cities.jpg",
                          roughness=0.35, metallic=0.55)
    m_gold = make_pbr_mat("FT_Orrery_Gold", base_color=(0.86, 0.68, 0.26, 1.0),
                          roughness=0.26, metallic=0.88)
    m_beacon = make_pbr_mat("FT_Beacon_Glow", base_color=(0.95, 0.15, 0.10, 1.0),
                            roughness=0.25, emission_color=(1.0, 0.12, 0.08, 1.0), emission_strength=3.5)

    mats = [m_conc, m_sphere, m_win, m_red, m_white, m_clinker, m_dark_steel, m_granite, m_welt, m_gold, m_beacon]
    M_CONC, M_SPH, M_WIN, M_RED, M_WHT, M_CLNK, M_STL, M_GRN, M_WLT, M_GLD, M_BCN = range(11)

    mb = MeshBuilder("Berliner_Fernsehturm_Weltzeituhr", mats)

    # --- A. BASE TERRACE & STARBURST PAVILION (Fussumbauung, z = -4.5..11.5 m) ---
    mb.add_frustum((0.0, 0.0), -4.5, 0.35, 29.5, 29.0, segs=36, mat_idx=M_GRN, u_tiles=10.0, v_tiles=1.5)
    # Recessed dark tinted glass foyer cylinder
    mb.add_frustum((0.0, 0.0), 0.35, 7.6, 20.5, 20.5, segs=36, mat_idx=M_WIN, u_tiles=8.0, v_tiles=1.0)
    # Red-clinker architectural wing wall segments around base pavilion
    for k in range(6):
        ang = math.radians(k * 60.0 + 30.0)
        wx, wy = math.cos(ang) * 21.8, math.sin(ang) * 21.8
        mb.add_box((wx, wy, 3.6), (3.4, 7.2, 6.8), mat_idx=M_CLNK, yaw_deg=k * 60.0 + 30.0, uv_scale=0.35)
    # Iconic 12-petal radial starburst folded concrete roof (signature 1969 Berlin silhouette!)
    n_petals = 12
    for k in range(n_petals):
        a0 = 2.0 * math.pi * k / n_petals
        a_mid = 2.0 * math.pi * (k + 0.5) / n_petals
        a1 = 2.0 * math.pi * (k + 1) / n_petals
        # Inner concrete ring points & outer peaked starburst tips
        r_in, r_val, r_tip = 14.2, 22.8, 26.8
        p_in0 = (math.cos(a0) * r_in, math.sin(a0) * r_in, 8.8)
        p_inm = (math.cos(a_mid) * r_in, math.sin(a_mid) * r_in, 10.6)
        p_in1 = (math.cos(a1) * r_in, math.sin(a1) * r_in, 8.8)
        p_out0 = (math.cos(a0) * r_val, math.sin(a0) * r_val, 6.8)
        p_tip = (math.cos(a_mid) * r_tip, math.sin(a_mid) * r_tip, 11.4)
        p_out1 = (math.cos(a1) * r_val, math.sin(a1) * r_val, 6.8)
        # Two folded concrete petal slopes + underside thickness
        mb.add_uv_quad(p_in0, p_out0, p_tip, p_inm, mat_idx=M_CONC, uvs=((0, 0), (2, 0), (2, 2), (0, 2)))
        mb.add_uv_quad(p_inm, p_tip, p_out1, p_in1, mat_idx=M_CONC, uvs=((0, 0), (2, 0), (2, 2), (0, 2)))
        # Underside soffit (-0.55 m)
        mb.add_uv_quad((p_inm[0], p_inm[1], p_inm[2] - 0.55), (p_tip[0], p_tip[1], p_tip[2] - 0.55),
                       (p_out0[0], p_out0[1], p_out0[2] - 0.55), (p_in0[0], p_in0[1], p_in0[2] - 0.55),
                       mat_idx=M_CONC, uvs=((0, 0), (2, 0), (2, 2), (0, 2)))
        mb.add_uv_quad((p_in1[0], p_in1[1], p_in1[2] - 0.55), (p_out1[0], p_out1[1], p_out1[2] - 0.55),
                       (p_tip[0], p_tip[1], p_tip[2] - 0.55), (p_inm[0], p_inm[1], p_inm[2] - 0.55),
                       mat_idx=M_CONC, uvs=((0, 0), (2, 0), (2, 2), (0, 2)))
        # Triangular fascia closing outer gable tip
        mb.add_tube(p_out0, p_tip, 0.26, 0.26, segs=6, mat_idx=M_CONC)
        mb.add_tube(p_tip, p_out1, 0.26, 0.26, segs=6, mat_idx=M_CONC)
        # Support pier at each valley
        mb.add_tube((math.cos(a0) * 21.6, math.sin(a0) * 21.6, 0.35),
                    (math.cos(a0) * 22.4, math.sin(a0) * 22.4, 6.75), 0.42, 0.36, segs=8, mat_idx=M_CONC)

    # --- B. TAPERED FLUTED CONCRETE SHAFT (z = 0..200.0 m) ---
    shaft_profile = [
        (0.0, 15.6),
        (12.0, 11.8),
        (28.0, 9.2),
        (52.0, 7.6),
        (95.0, 6.4),
        (145.0, 5.4),
        (188.0, 4.55),
        (197.0, 4.55),
        (200.5, 6.10),  # structural flare under sphere
    ]
    for i in range(len(shaft_profile) - 1):
        z0, r0 = shaft_profile[i]
        z1, r1 = shaft_profile[i + 1]
        vt = max(1.0, (z1 - z0) / 14.0)
        mb.add_frustum((0.0, 0.0), z0, z1, r0, r1, segs=32, mat_idx=M_CONC,
                       cap_bottom=(i == 0), cap_top=(i == len(shaft_profile) - 2),
                       u_tiles=6.0, v_tiles=vt, smooth=True, flute_amp=0.012 if z1 < 195 else 0.0)
    # 12 radial steel gusset fins supporting underside of sphere
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        p0 = (math.cos(ang) * 4.5, math.sin(ang) * 4.5, 195.5)
        p1 = (math.cos(ang) * 8.4, math.sin(ang) * 8.4, 201.5)
        mb.add_tube(p0, p1, 0.36, 0.28, segs=6, mat_idx=M_STL)

    # --- C. ICONIC 32 m DIAMETER FACETED STAINLESS-STEEL SPHERE (z = 200.0..232.0 m, center z = 216.0, R = 16.0) ---
    z_cen, R_sph = 216.0, 16.0

    def sph_r(z_val: float) -> float:
        dz = max(-R_sph + 0.01, min(R_sph - 0.01, z_val - z_cen))
        return math.sqrt(max(0.01, R_sph * R_sph - dz * dz))

    # Latitude rings split cleanly for Lower Steel Bowl -> Observation Deck Windows -> Spandrel -> Tele-Cafe Windows -> Upper Faceted Steel Dome
    sphere_bands = [
        (200.05, 201.4, M_SPH, 6.0, 0.4, False),
        (201.4, 203.2, M_SPH, 6.0, 0.5, False),
        (203.2, 206.5, M_WIN, 2.0, 1.0, True),   # Sloped Panoramic Observation Deck (Aussichtsetage!)
        (206.5, 207.8, M_SPH, 6.0, 0.3, False),  # Steel divider ring
        (207.8, 210.4, M_WIN, 2.0, 1.0, True),   # Revolving Tele-Cafe panoramic windows!
        (210.4, 213.5, M_SPH, 6.0, 0.6, False),
        (213.5, 217.0, M_SPH, 6.0, 0.7, False),
        (217.0, 220.5, M_SPH, 6.0, 0.7, False),
        (220.5, 224.0, M_SPH, 6.0, 0.7, False),
        (224.0, 227.2, M_SPH, 6.0, 0.6, False),
        (227.2, 229.8, M_SPH, 5.0, 0.5, False),
        (229.8, 231.5, M_SPH, 4.0, 0.4, False),
        (231.5, 232.2, M_STL, 4.0, 0.3, True),
    ]
    for z0, z1, mi, ut, vt, sm in sphere_bands:
        mb.add_frustum((0.0, 0.0), z0, z1, sph_r(z0), sph_r(z1), segs=32, mat_idx=mi,
                       cap_bottom=False, cap_top=(z1 >= 232.0), u_tiles=ut, v_tiles=vt, smooth=sm)

    # Physical 3D stainless-steel mullions across panoramic window rings
    for k in range(32):
        ang = 2.0 * math.pi * k / 32.0
        ca, sa = math.cos(ang), math.sin(ang)
        r_a = sph_r(203.2) + 0.10
        r_b = sph_r(210.4) + 0.10
        mb.add_tube((ca * r_a, sa * r_a, 203.2), (ca * r_b, sa * r_b, 210.4), 0.11, 0.11, segs=5, mat_idx=M_STL)

    # --- D. 136 m RED-AND-WHITE STRIPED BROADCAST ANTENNA MAST (z = 232.0..368.0 m) ---
    # Lower steel technical shaft + 3 circular microwave dish maintenance platforms
    mb.add_frustum((0.0, 0.0), 232.0, 256.0, 3.3, 2.15, segs=20, mat_idx=M_STL, u_tiles=3.0, v_tiles=3.0, smooth=True)
    for pz, pr in ((234.0, 6.6), (242.0, 5.8), (250.0, 5.0)):
        mb.add_frustum((0.0, 0.0), pz, pz + 0.65, pr, pr, segs=24, mat_idx=M_STL, u_tiles=4.0, v_tiles=0.2)
        # Perimeter safety rail ring
        for k in range(24):
            a0, a1 = 2.0 * math.pi * k / 24, 2.0 * math.pi * (k + 1) / 24
            mb.add_tube((math.cos(a0) * pr, math.sin(a0) * pr, pz + 1.65),
                        (math.cos(a1) * pr, math.sin(a1) * pr, pz + 1.65), 0.07, 0.07, segs=5, mat_idx=M_STL)
            if k % 3 == 0:
                mb.add_tube((math.cos(a0) * pr, math.sin(a0) * pr, pz + 0.65),
                            (math.cos(a0) * pr, math.sin(a0) * pr, pz + 1.65), 0.07, 0.07, segs=5, mat_idx=M_STL)
        # 4 Directional white microwave relay drums on each gallery
        for d_k in range(4):
            da = math.radians(d_k * 90.0 + pz * 3.0)
            mb.add_tube((math.cos(da) * (pr - 1.2), math.sin(da) * (pr - 1.2), pz + 1.5),
                        (math.cos(da) * (pr + 0.35), math.sin(da) * (pr + 0.35), pz + 1.5),
                        0.62, 0.58, segs=10, mat_idx=M_WHT)

    # Alternating Vivid Red & White Antenna Cylinder Bands (z = 256.0..368.0 m = 112 m -> 11 crisp stripes!)
    ant_bands = [
        (256.0, 267.0, 1.80, 1.65, M_RED),
        (267.0, 278.0, 1.65, 1.50, M_WHT),
        (278.0, 289.0, 1.50, 1.35, M_RED),
        (289.0, 300.0, 1.35, 1.20, M_WHT),
        (300.0, 311.0, 1.20, 1.04, M_RED),
        (311.0, 322.0, 1.04, 0.88, M_WHT),
        (322.0, 333.0, 0.88, 0.72, M_RED),
        (333.0, 344.0, 0.72, 0.56, M_WHT),
        (344.0, 355.0, 0.56, 0.40, M_RED),
        (355.0, 363.0, 0.40, 0.26, M_WHT),
        (363.0, 368.0, 0.26, 0.14, M_RED),
    ]
    for z0, z1, r0, r1, mi in ant_bands:
        mb.add_frustum((0.0, 0.0), z0, z1, r0, r1, segs=16, mat_idx=mi, smooth=True)
    # Glowing red aviation warning beacons
    for bz, br in ((289.0, 1.65), (333.0, 0.95), (368.0, 0.36)):
        mb.add_sphere((0.0, 0.0, bz), br * 0.42 if bz < 360 else 0.45, segs=10, rings=6, mat_idx=M_BCN)

    # --- E. URANIA-WELTZEITUHR at Exact Real Alexanderplatz Coordinate (+260.46, +53.69) ---
    wx, wy = 260.46, 53.69
    # Circular stepped granite compass-rose plaza (-3.5 m skirt)
    mb.add_frustum((wx, wy), -3.5, 0.22, 5.8, 5.6, segs=24, mat_idx=M_GRN, u_tiles=4.0, v_tiles=1.0)
    mb.add_frustum((wx, wy), 0.22, 0.48, 3.6, 3.4, segs=24, mat_idx=M_GRN, u_tiles=3.0, v_tiles=0.4)
    # Dark fluted mosaic support column
    mb.add_frustum((wx, wy), 0.48, 2.75, 0.92, 0.84, segs=24, mat_idx=M_STL, u_tiles=3.0, v_tiles=1.5)
    # Flared aluminum under-dish
    mb.add_frustum((wx, wy), 2.75, 3.10, 0.86, 1.68, segs=24, mat_idx=M_SPH, u_tiles=2.0, v_tiles=0.4)
    # 24-SIDED ALUMINUM WORLD TIME CLOCK DRUM (z = 3.10..5.55 m, exact 1-wrap city atlas!)
    mb.add_frustum((wx, wy), 3.10, 5.55, 1.68, 1.68, segs=24, mat_idx=M_WLT,
                   cap_bottom=False, cap_top=True, u_tiles=1.0, v_tiles=1.0, smooth=False)
    # Overhanging chamfered aluminum roof cap
    mb.add_frustum((wx, wy), 5.55, 5.95, 1.82, 1.38, segs=24, mat_idx=M_SPH, u_tiles=2.0, v_tiles=0.4)
    # Crowning Solar-System Orrery (z = 5.95..10.0 m): slender central mast + 5 tilted planetary orbit rings + spheres!
    mb.add_frustum((wx, wy), 5.95, 10.05, 0.12, 0.05, segs=10, mat_idx=M_STL)
    mb.add_sphere((wx, wy, 7.85), 0.34, segs=12, rings=8, mat_idx=M_GLD)  # Central sun sphere
    orbits = [
        (1.05, 22.0, 15.0, 0.14, 0.7),
        (1.48, -28.0, 55.0, 0.17, 2.3),
        (1.92, 34.0, 110.0, 0.20, 4.1),
        (2.34, -18.0, 160.0, 0.16, 5.4),
        (2.68, 26.0, 210.0, 0.15, 1.5),
    ]
    for rad_o, tilt_d, yaw_d, p_rad, p_ang in orbits:
        m_orb = Matrix.Translation((wx, wy, 7.85)) @ Matrix.Rotation(math.radians(yaw_d), 4, "Z") @ Matrix.Rotation(math.radians(tilt_d), 4, "X")
        n_seg = 24
        for k in range(n_seg):
            a0, a1 = 2.0 * math.pi * k / n_seg, 2.0 * math.pi * (k + 1) / n_seg
            q0 = m_orb @ Vector((math.cos(a0) * rad_o, math.sin(a0) * rad_o, 0.0))
            q1 = m_orb @ Vector((math.cos(a1) * rad_o, math.sin(a1) * rad_o, 0.0))
            mb.add_tube(q0, q1, 0.032, 0.032, segs=5, mat_idx=M_STL)
        # Planet sphere along the orbit
        p_pos = m_orb @ Vector((math.cos(p_ang) * rad_o, math.sin(p_ang) * rad_o, 0.0))
        mb.add_sphere(p_pos, p_rad, segs=10, rings=6, mat_idx=M_GLD)

    _, tris = mb.finalize()
    out_path = os.path.join(OUT_DIR, "de_berlin_fernsehturm.glb")
    export_glb(out_path)
    print(f"[2/4] Berliner Fernsehturm & Weltzeituhr built: {tris:,} tris")
    return tris


# ---------------------------------------------------------------------------
# 3. FRANKFURT AM MAIN BANKING SKYLINE TRIO + EURO-SKULPTUR
# ---------------------------------------------------------------------------

def build_frankfurt_skyline():
    reset_scene()
    m_cb_glass = make_pbr_mat("FFM_Commerzbank_Glass", "de_ffm_commerzbank_glass.jpg",
                              roughness=0.16, metallic=0.35)
    m_cb_alum = make_pbr_mat("FFM_Silver_Aluminum", base_color=(0.74, 0.77, 0.80, 1.0),
                             nor_tex="ph_metal_nor.jpg", roughness=0.30, metallic=0.72, nor_strength=0.30)
    m_cb_crown = make_pbr_mat("FFM_Commerzbank_Yellow_Glow", base_color=(0.98, 0.80, 0.14, 1.0),
                              roughness=0.25, emission_color=(1.0, 0.82, 0.12, 1.0), emission_strength=2.2)
    m_skygarden = make_pbr_mat("FFM_Skygarden_Foliage", base_color=(0.14, 0.36, 0.16, 1.0), roughness=0.85)
    m_atrium_warm = make_pbr_mat("FFM_Atrium_Warm", base_color=(0.82, 0.76, 0.62, 1.0),
                                 roughness=0.28, emission_color=(0.95, 0.84, 0.58, 1.0), emission_strength=0.65)
    m_mt_glass = make_pbr_mat("FFM_MainTower_Glass", "de_ffm_maintower_glass.jpg",
                              roughness=0.12, metallic=0.38)
    m_et_glass = make_pbr_mat("FFM_Eurotower_Glass", "de_ffm_eurotower_glass.jpg",
                              roughness=0.18, metallic=0.30)
    m_granite = make_pbr_mat("FFM_Granite_Podium", "ph_granite_diff.jpg", "ph_concrete_nor.jpg",
                             roughness=0.68, nor_strength=0.45)
    m_dark_stl = make_pbr_mat("FFM_Dark_Steel", "ph_bridge_steel_diff.jpg", "ph_bridge_steel_nor.jpg",
                              roughness=0.42, metallic=0.78, nor_strength=0.40)
    m_eu_blue = make_pbr_mat("FFM_Euro_Blue", base_color=(0.04, 0.24, 0.76, 1.0),
                             roughness=0.25, metallic=0.15, emission_color=(0.08, 0.35, 0.95, 1.0), emission_strength=0.85)
    m_eu_gold = make_pbr_mat("FFM_Euro_Star_Gold", base_color=(0.98, 0.80, 0.08, 1.0),
                             roughness=0.22, metallic=0.35, emission_color=(1.0, 0.84, 0.10, 1.0), emission_strength=1.25)
    m_red = make_pbr_mat("FFM_Spire_Red", base_color=(0.82, 0.12, 0.10, 1.0), roughness=0.38)

    mats = [m_cb_glass, m_cb_alum, m_cb_crown, m_skygarden, m_atrium_warm,
            m_mt_glass, m_et_glass, m_granite, m_dark_stl, m_eu_blue, m_eu_gold, m_red]
    (M_CBG, M_ALU, M_YEL, M_GRN_GARD, M_WARM, M_MTG, M_ETG, M_PAV, M_STL, M_EUB, M_EUG, M_RED) = range(12)

    mb = MeshBuilder("Frankfurt_Skyline_Main", mats)

    # ------------------------------------------------------------------
    # 1. COMMERZBANK TOWER (259 m roof / 300.1 m spire) at (+10.15, +17.61)
    # ------------------------------------------------------------------
    cbx, cby = 10.15, 17.61
    # Rounded equilateral triangle helper (3 vertices at radius R, corner fillet radius r_c)
    def tri_pts(cx, cy, R_tri, rot_deg=22.0, corner_fillet=5.2):
        pts = []
        for k in range(3):
            a_c = math.radians(rot_deg + k * 120.0)
            vx = cx + math.cos(a_c) * (R_tri - corner_fillet)
            vy = cy + math.sin(a_c) * (R_tri - corner_fillet)
            for s in (-38.0, -12.0, 12.0, 38.0):
                ar = a_c + math.radians(s)
                pts.append((vx + math.cos(ar) * corner_fillet, vy + math.sin(ar) * corner_fillet))
        return pts

    # Granite base podium & foundation skirt (-4.5..18 m)
    mb.add_polygon_prism(tri_pts(cbx, cby, 38.5, 22.0, 6.0), -4.5, 18.0, mat_idx=M_PAV, u_scale=0.08, v_scale=0.08)

    # Central stepped glass-and-aluminum triangular tower stacked in 4-story bands (12 floors per skygarden cycle!)
    # Core shaft rises to 220 m across full triangle, then steps cleanly to 240 m & 259 m!
    base_tri = tri_pts(cbx, cby, 33.5, 22.0, 5.5)
    # Inner dark-warm recessed atrium core visible inside skygarden cutouts!
    inner_tri = tri_pts(cbx, cby, 24.5, 22.0, 4.0)
    mb.add_polygon_prism(inner_tri, 16.0, 218.0, mat_idx=M_WARM, u_scale=0.06, v_scale=0.06, top_mat_idx=M_ALU)

    # Build the 3 outer structural corner cores (massive silver-aluminum clad corner masts rising to 222 / 242 / 259 m!)
    corner_heights = [259.0, 240.0, 220.0]
    corner_centers = []
    for k in range(3):
        ac = math.radians(22.0 + k * 120.0)
        kx = cbx + math.cos(ac) * 26.8
        ky = cby + math.sin(ac) * 26.8
        corner_centers.append((kx, ky))
        mb.add_frustum((kx, ky), 0.0, corner_heights[k], 7.4, 7.2, segs=12, mat_idx=M_ALU,
                       u_tiles=3.0, v_tiles=14.0, smooth=False)
        # Vertical silver aluminum edge pilasters flanking each corner core
        for sd in (-25.0, 25.0):
            as2 = ac + math.radians(sd)
            mb.add_box((cbx + math.cos(as2) * 29.8, cby + math.sin(as2) * 29.8, corner_heights[k] * 0.5),
                       (2.4, 2.4, corner_heights[k]), mat_idx=M_ALU, yaw_deg=22.0 + k * 120.0)

    # Build the 3 Curtain-Wall Facade Wings with REAL 9 Spiraling 4-Story Recessed Skygarden Cutouts!
    # Each wing spans between corner k and corner (k+1)%3, height 18..220 m (plus higher setback wings to 240 & 259 m)
    for k in range(3):
        pA = Vector((corner_centers[k][0], corner_centers[k][1], 0.0))
        pB = Vector((corner_centers[(k + 1) % 3][0], corner_centers[(k + 1) % 3][1], 0.0))
        mid = (pA + pB) * 0.5
        edge = pB - pA
        elen = edge.length
        yaw_e = math.degrees(math.atan2(edge.y, edge.x))
        # Outward normal of edge (pA->pB CCW -> outward is right-hand = (edge.y, -edge.x))
        out_n = Vector((edge.y, -edge.x, 0.0)).normalized()

        # Skygarden cutout bands for face k (staggered 3 per face spiraling upward!)
        # 12 bands of 16.5 m each from z = 20 to z = 218 m
        garden_bands = {k + 1, k + 4, k + 7}
        wing_max_z = min(corner_heights[k], corner_heights[(k + 1) % 3])
        z_cur = 18.0
        band_idx = 0
        while z_cur < wing_max_z - 1.0:
            z_nxt = min(wing_max_z, z_cur + 16.5)
            bh = z_nxt - z_cur
            z_mid = 0.5 * (z_cur + z_nxt)
            if band_idx in garden_bands and z_nxt <= 216.0:
                # OPEN RECESSED 4-STORY SKYGARDEN ATRIUM CUTOUT!
                # Horizontal top/bottom silver steel Vierendeel truss headers
                mb.add_box((mid.x + out_n.x * 5.2, mid.y + out_n.y * 5.2, z_cur + 0.9),
                           (elen - 5.0, 2.2, 1.8), mat_idx=M_ALU, yaw_deg=yaw_e)
                mb.add_box((mid.x + out_n.x * 5.2, mid.y + out_n.y * 5.2, z_nxt - 0.9),
                           (elen - 5.0, 2.2, 1.8), mat_idx=M_ALU, yaw_deg=yaw_e)
                # Deep recessed dark steel skylight mullions spanning the skygarden opening
                for mu in (-0.32, 0.0, 0.32):
                    mp = mid + edge * mu + out_n * 4.8
                    mb.add_box((mp.x, mp.y, z_mid), (0.65, 0.85, bh), mat_idx=M_STL, yaw_deg=yaw_e)
                # Terraced green skygarden planter bed sitting visibly inside the open notch!
                mb.add_box((mid.x + out_n.x * 1.4, mid.y + out_n.y * 1.4, z_cur + 2.4),
                           (elen - 10.0, 6.2, 3.0), mat_idx=M_GRN_GARD, yaw_deg=yaw_e)
            else:
                # Solid Curtain-Wall Office Wing (outer curved-flat facade + crisp silver truss bands)
                fc = mid + out_n * 3.4
                mb.add_box((fc.x, fc.y, z_mid), (elen - 4.0, 7.6, bh), mat_idx=M_CBG, yaw_deg=yaw_e, uv_scale=0.045)
                # Signature horizontal silver-aluminum Vierendeel belt band every 4 floors
                mb.add_box((mid.x + out_n.x * 7.25, mid.y + out_n.y * 7.25, z_cur + 0.55),
                           (elen - 3.6, 0.75, 1.15), mat_idx=M_ALU, yaw_deg=yaw_e)
            z_cur = z_nxt
            band_idx += 1

    # Upper stepped asymmetric summit prism (220..259 m) + Iconic Illuminated Yellow Crown Band!
    top_tri_1 = tri_pts(cbx + 4.0, cby + 2.0, 24.0, 22.0, 4.0)
    mb.add_polygon_prism(top_tri_1, 218.0, 240.0, mat_idx=M_CBG, u_scale=0.05, v_scale=0.05, top_mat_idx=M_ALU)
    apex_x, apex_y = corner_centers[0]
    # Crown lantern wrapping the upper 259 m peak (signature golden-yellow Commerzbank beacon!)
    mb.add_frustum((apex_x, apex_y), 240.0, 250.5, 11.5, 10.8, segs=12, mat_idx=M_CBG, u_tiles=3.0, v_tiles=1.5)
    mb.add_frustum((apex_x, apex_y), 250.5, 259.0, 10.8, 9.8, segs=12, mat_idx=M_YEL, u_tiles=3.0, v_tiles=1.0)
    # 41 m Steel Truss & Red/White Aviation Antenna Spire peaking at 300.1 m!
    mb.add_frustum((apex_x, apex_y), 259.0, 276.0, 2.2, 1.25, segs=10, mat_idx=M_ALU)
    mb.add_frustum((apex_x, apex_y), 276.0, 286.0, 1.25, 0.85, segs=10, mat_idx=M_RED)
    mb.add_frustum((apex_x, apex_y), 286.0, 294.0, 0.85, 0.50, segs=10, mat_idx=M_ALU)
    mb.add_frustum((apex_x, apex_y), 294.0, 300.1, 0.50, 0.16, segs=10, mat_idx=M_RED)

    # ------------------------------------------------------------------
    # 2. MAIN TOWER (200 m roof / 240 m mast) at (-146.31, +176.45)
    # ------------------------------------------------------------------
    mtx, mty = -146.31, 176.45
    # Polished dark-granite base podium (-4.5..18 m)
    mb.add_box((mtx + 6.0, mty - 5.0, 6.75), (46.0, 44.0, 22.5), mat_idx=M_PAV, yaw_deg=-24.0, uv_scale=0.09)
    # Iconic 200 m Cylindrical Sapphire-Blue Glass Tower
    mb.add_frustum((mtx, mty), 0.0, 200.0, 16.5, 16.5, segs=32, mat_idx=M_MTG,
                   u_tiles=5.0, v_tiles=9.0, smooth=True)
    # Vertical brushed-aluminum curtain-wall fins along cylinder
    for k in range(16):
        ang = 2.0 * math.pi * k / 16.0
        mb.add_box((mtx + math.cos(ang) * 16.65, mty + math.sin(ang) * 16.65, 100.0),
                   (0.32, 0.32, 200.0), mat_idx=M_ALU, yaw_deg=math.degrees(ang))
    # Interlocking 170 m Rectangular Sapphire-Blue Glass Cuboid Wing (signature Main Tower twin profile!)
    mb.add_box((mtx + 11.5, mty - 9.5, 85.0), (26.0, 30.0, 170.0), mat_idx=M_MTG, yaw_deg=-24.0, uv_scale=0.045)
    mb.add_box((mtx + 11.5, mty - 9.5, 170.8), (26.6, 30.6, 1.6), mat_idx=M_ALU, yaw_deg=-24.0)
    # Rooftop Public Observation Platform & Parapet Ring (z = 200..203.2 m)
    mb.add_frustum((mtx, mty), 200.0, 202.8, 16.8, 16.8, segs=32, mat_idx=M_ALU, u_tiles=6.0, v_tiles=0.4)
    mb.add_frustum((mtx, mty), 200.0, 206.5, 7.2, 6.4, segs=16, mat_idx=M_STL)
    # 40 m Steel Broadcast Spire (z = 200..240.0 m)
    mb.add_frustum((mtx, mty), 206.5, 224.0, 1.45, 0.85, segs=12, mat_idx=M_ALU)
    mb.add_frustum((mtx, mty), 224.0, 232.0, 0.85, 0.50, segs=12, mat_idx=M_RED)
    mb.add_frustum((mtx, mty), 232.0, 240.0, 0.50, 0.16, segs=12, mat_idx=M_ALU)

    # ------------------------------------------------------------------
    # 3. EUROTOWER (148 m, Former ECB HQ) at (-10.61, -132.77)
    # ------------------------------------------------------------------
    etx, ety = -10.61, -132.77
    # 6-story granite-and-glass Willy-Brandt-Platz podium (-4.5..22 m)
    mb.add_box((etx, ety, 8.75), (48.0, 40.0, 26.5), mat_idx=M_PAV, yaw_deg=18.0, uv_scale=0.09)
    # Chamfered octagonal skyscraper body (signature pale-silver horizontal spandrels + navy ribbon glass!)
    oct_base = [
        (-19.5, -9.5), (-11.0, -16.5), (11.0, -16.5), (19.5, -9.5),
        (19.5, 9.5), (11.0, 16.5), (-11.0, 16.5), (-19.5, 9.5),
    ]
    ry = math.radians(18.0)
    cr, sr = math.cos(ry), math.sin(ry)
    oct_pts = [(etx + px * cr - py * sr, ety + px * sr + py * cr) for px, py in oct_base]
    mb.add_polygon_prism(oct_pts, 18.0, 148.0, mat_idx=M_ETG, u_scale=0.042, v_scale=0.042, top_mat_idx=M_STL)
    # Crown parapet & dark mechanical rooftop penthouse (148..155 m)
    mb.add_polygon_prism(oct_pts, 148.0, 150.2, mat_idx=M_ALU, u_scale=0.05, v_scale=0.05)
    pent_pts = [(etx + (px * 0.68) * cr - (py * 0.68) * sr, ety + (px * 0.68) * sr + (py * 0.68) * cr) for px, py in oct_base]
    mb.add_polygon_prism(pent_pts, 150.2, 156.0, mat_idx=M_STL, u_scale=0.05, v_scale=0.05)

    # ------------------------------------------------------------------
    # 4. ICONIC 14.0 m ILLUMINATED EURO-SKULPTUR (Willy-Brandt-Platz) at (+38.33, -152.09)
    # ------------------------------------------------------------------
    esx, esy = 38.33, -152.09
    es_yaw = math.radians(24.0)
    ec, es = math.cos(es_yaw), math.sin(es_yaw)

    def es_pt(lx, ly, lz):
        return (esx + lx * ec - ly * es, esy + lx * es + ly * ec, lz)

    # Stepped granite pedestrian plaza pedestal (-4.0..1.15 m)
    mb.add_box((esx, esy, -1.65), (14.5, 6.2, 5.1), mat_idx=M_PAV, yaw_deg=24.0, uv_scale=0.22)
    mb.add_box((esx, esy, 1.05), (11.2, 3.8, 0.50), mat_idx=M_PAV, yaw_deg=24.0, uv_scale=0.25)

    # Bold 3D Extruded Royal-Blue '€' Symbol (14 m total height: z = 1.3..13.9 m, spanning local X = -4.5..+4.5 m)
    c_cx, c_cz = 0.45, 7.65
    r_mid = 4.65
    n_arc = 24
    # Sweeping C-arc from +42 deg around 180 deg to +318 deg (open on right +lx!)
    a_start = math.radians(42.0)
    a_end = math.radians(318.0)
    for k in range(n_arc):
        t0 = a_start + (a_end - a_start) * (k / n_arc)
        t1 = a_start + (a_end - a_start) * ((k + 1) / n_arc)
        tm = 0.5 * (t0 + t1)
        seg_len = r_mid * (t1 - t0) + 0.25
        lx_m = c_cx + math.cos(tm) * r_mid
        lz_m = c_cz + math.sin(tm) * r_mid
        # Build oriented solid royal-blue arc block
        dx = math.cos(t1) - math.cos(t0)
        dz = math.sin(t1) - math.sin(t0)
        tang_deg = math.degrees(math.atan2(dz, dx))
        mb.add_box(es_pt(lx_m, 0.0, lz_m), (seg_len, 1.18, 1.48), mat_idx=M_EUB,
                   yaw_deg=24.0, pitch_deg=-tang_deg)

    # Two parallel bold horizontal Euro bars piercing the left side of the C!
    mb.add_box(es_pt(-1.85, 0.0, c_cz + 1.38), (8.2, 1.26, 1.15), mat_idx=M_EUB, yaw_deg=24.0)
    mb.add_box(es_pt(-2.15, 0.0, c_cz - 1.38), (7.6, 1.26, 1.15), mat_idx=M_EUB, yaw_deg=24.0)
    # Dark steel support legs anchoring Euro-Skulptur into granite plinth
    mb.add_box(es_pt(-0.6, 0.0, 2.0), (1.1, 0.9, 1.8), mat_idx=M_STL, yaw_deg=24.0)
    mb.add_box(es_pt(1.9, 0.0, 2.0), (1.1, 0.9, 1.8), mat_idx=M_STL, yaw_deg=24.0)

    # 12 Iconic Golden-Yellow 5-Pointed EU Stars arrayed in an oval halo around the '€'!
    def add_5_star(sx_loc, sy_loc, sz_loc, r_out=0.68, depth=0.34):
        r_in = r_out * 0.40
        pts_2d = []
        for i in range(10):
            ang = math.radians(90.0 + i * 36.0)
            rr = r_out if (i % 2 == 0) else r_in
            pts_2d.append((math.cos(ang) * rr, math.sin(ang) * rr))
        # Build 3D extruded 5-pointed star perpendicular to local Y (facing +Y / -Y of Willy-Brandt-Platz)
        front_v = [mb.bm.verts.new(Vector(es_pt(sx_loc + px, sy_loc + depth * 0.5, sz_loc + pz))) for px, pz in pts_2d]
        back_v = [mb.bm.verts.new(Vector(es_pt(sx_loc + px, sy_loc - depth * 0.5, sz_loc + pz))) for px, pz in pts_2d]
        c_f = mb.bm.verts.new(Vector(es_pt(sx_loc, sy_loc + depth * 0.55, sz_loc)))
        c_b = mb.bm.verts.new(Vector(es_pt(sx_loc, sy_loc - depth * 0.55, sz_loc)))
        for i in range(10):
            j = (i + 1) % 10
            f1 = mb.bm.faces.new((c_f, front_v[j], front_v[i]))
            f2 = mb.bm.faces.new((c_b, back_v[i], back_v[j]))
            f3 = mb.bm.faces.new((front_v[i], front_v[j], back_v[j], back_v[i]))
            for ff in (f1, f2, f3):
                ff.material_index = M_EUG

    for k in range(12):
        ang = math.radians(k * 30.0 + 15.0)
        rx_s = 6.95
        rz_s = 6.75
        sx_l = math.cos(ang) * rx_s
        sz_l = c_cz + math.sin(ang) * rz_s
        if sz_l < 2.2:
            sz_l = 2.2
        add_5_star(sx_l, 0.0, sz_l, r_out=0.72, depth=0.36)
        # Slender steel mounting strut linking star to Euro sculpture
        mb.add_tube(es_pt(sx_l * 0.65, 0.0, c_cz + (sz_l - c_cz) * 0.65),
                    es_pt(sx_l, 0.0, sz_l), 0.06, 0.05, segs=6, mat_idx=M_STL)

    _, tris = mb.finalize()
    out_path = os.path.join(OUT_DIR, "de_frankfurt_skyline_main.glb")
    export_glb(out_path)
    print(f"[3/4] Frankfurt am Main Banking Skyline Trio + Euro-Skulptur built: {tris:,} tris")
    return tris


# ---------------------------------------------------------------------------
# 4. KOELNER DOM (157.4 m) & HOHENZOLLERNBRUECKE WEST PORTAL (Cologne)
# ---------------------------------------------------------------------------

def build_koelner_dom():
    reset_scene()
    m_dom_dark = make_pbr_mat("KD_Dark_Gothic_Stone", "de_koeln_dark_gothic_stone.jpg", "ph_sandstone_nor.jpg",
                              roughness=0.84, nor_strength=0.78)
    m_dom_carv = make_pbr_mat("KD_Carved_Stone", "de_koeln_carved_stone.jpg", "ph_sandstone_nor.jpg",
                              roughness=0.80, nor_strength=0.72)
    m_tracery = make_pbr_mat("KD_Gothic_Tracery", "de_koeln_tracery_window.jpg",
                             roughness=0.22, metallic=0.15)
    m_openwork = make_pbr_mat("KD_Spire_Openwork", "de_koeln_spire_openwork.jpg", "ph_sandstone_nor.jpg",
                              roughness=0.80, nor_strength=0.65)
    m_roof = make_pbr_mat("KD_Roof_Patina", "de_koeln_roof_patina.jpg", "ph_verdigris_nor.jpg",
                          roughness=0.58, metallic=0.35, nor_strength=0.45)
    m_door = make_pbr_mat("KD_Oak_Portal", base_color=(0.14, 0.11, 0.09, 1.0), roughness=0.82)
    m_granite = make_pbr_mat("KD_Domplatte", "ph_granite_diff.jpg", "ph_concrete_nor.jpg",
                             roughness=0.78, nor_strength=0.45)
    m_br_steel = make_pbr_mat("KD_Hohenzollern_Steel", "ph_bridge_steel_diff.jpg", "ph_bridge_steel_nor.jpg",
                              roughness=0.48, metallic=0.72, nor_strength=0.60)
    m_ballast = make_pbr_mat("KD_Rail_Ballast", "ph_cobble_diff.jpg", "ph_cobble_nor.jpg",
                             roughness=0.90, nor_strength=0.75)
    m_bronze = make_pbr_mat("KD_Equestrian_Bronze", "de_bt_quadriga_bronze.jpg", "ph_verdigris_nor.jpg",
                            roughness=0.38, metallic=0.78, nor_strength=0.50)

    mats = [m_dom_dark, m_dom_carv, m_tracery, m_openwork, m_roof, m_door, m_granite, m_br_steel, m_ballast, m_bronze]
    M_DARK, M_CARV, M_WIN, M_OPEN, M_ROOF, M_DOOR, M_PLAT, M_STL, M_BAL, M_BRZ = range(10)

    mb = MeshBuilder("Koelner_Dom_Hohenzollernbruecke", mats)

    # Helper: Gothic stepped Pinnacle / Fiale
    def add_pinnacle(px: float, py: float, z0: float, h_shaft: float, h_spire: float, w: float, mat_i: int = M_CARV):
        mb.add_box((px, py, z0 + h_shaft * 0.5), (w, w, h_shaft), mat_idx=mat_i, uv_scale=0.3)
        mb.add_frustum((px, py), z0 + h_shaft, z0 + h_shaft + h_spire, w * 0.62, 0.06,
                       segs=4, mat_idx=mat_i, rot_deg=45.0, u_tiles=2.0, v_tiles=2.0)

    # Helper: Pointed Gothic Wimperg triangular gable
    def add_wimperg(x_face: float, cy: float, z_base: float, width: float, height: float,
                    facing_x: float = -1.0, thickness: float = 1.2):
        # Triangular lacy gable facing -X (West) or +Y/-Y (Transepts)
        hw = width * 0.5
        mb.add_tube((x_face, cy - hw, z_base), (x_face, cy, z_base + height), thickness * 0.42, thickness * 0.34, segs=6, mat_idx=M_CARV)
        mb.add_tube((x_face, cy + hw, z_base), (x_face, cy, z_base + height), thickness * 0.42, thickness * 0.34, segs=6, mat_idx=M_CARV)
        # Inner triangular gable stone infill
        v0 = mb.bm.verts.new((x_face - facing_x * 0.25, cy - hw * 0.9, z_base))
        v1 = mb.bm.verts.new((x_face - facing_x * 0.25, cy + hw * 0.9, z_base))
        v2 = mb.bm.verts.new((x_face - facing_x * 0.25, cy, z_base + height * 0.92))
        f = mb.bm.faces.new((v0, v1, v2) if facing_x > 0 else (v1, v0, v2))
        f.material_index = M_OPEN
        mb._apply_box_uvs([f], scale=0.14)
        # Apex finial Kreuzblume
        add_pinnacle(x_face, cy, z_base + height, 1.2, 3.2, 0.75, M_CARV)

    # --- A. DOMPLATTE GRANITE TERRACE PLINTH (-4.5..0.5 m) ---
    mb.add_box((8.0, 0.0, -2.0), (144.0, 68.0, 5.0), mat_idx=M_PLAT, uv_scale=0.12)
    mb.add_box((16.0, 0.0, -2.0), (34.0, 94.0, 5.0), mat_idx=M_PLAT, uv_scale=0.12)

    # --- B. GRAND TRIPLE-PORTAL WEST FACADE & TWIN 157.4 m GOTHIC SPIRES (x_west = -51 m) ---
    xw = -51.0
    # Central West Nave Bay connecting North & South Towers (y in -9.5..+9.5, z = 0..61 m)
    mb.add_box((xw + 7.5, 0.0, 30.5), (15.0, 19.2, 61.0), mat_idx=M_DARK, uv_scale=0.12)

    # Grand Central Dreikoenigenportal (y=0, z=0..24 m) + Flanking Tower Portals (y=+-19.2, z=0..18 m)
    for py, pw, ph, wh in ((0.0, 11.4, 19.5, 16.0), (-19.2, 8.2, 15.5, 12.0), (19.2, 8.2, 15.5, 12.0)):
        # Stepped recessed Gothic portal archivolts (3 nested depth orders)
        for ord_i in range(3):
            ox = xw - 1.4 + ord_i * 0.85
            ow = pw - ord_i * 1.4
            oh = ph - ord_i * 1.3
            mb.add_box((ox, py - ow * 0.5, oh * 0.42), (0.95, 0.95, oh * 0.84), mat_idx=M_CARV, uv_scale=0.2)
            mb.add_box((ox, py + ow * 0.5, oh * 0.42), (0.95, 0.95, oh * 0.84), mat_idx=M_CARV, uv_scale=0.2)
            mb.add_tube((ox, py - ow * 0.5, oh * 0.78), (ox, py, oh), 0.52, 0.45, segs=6, mat_idx=M_CARV)
            mb.add_tube((ox, py + ow * 0.5, oh * 0.78), (ox, py, oh), 0.52, 0.45, segs=6, mat_idx=M_CARV)
        # Deep dark cathedral door & sculpted tympanum backing
        mb.add_box((xw + 0.5, py, ph * 0.36), (0.8, pw * 0.58, ph * 0.72), mat_idx=M_DOOR)
        add_wimperg(xw - 1.5, py, ph - 1.5, pw + 1.8, wh, facing_x=-1.0, thickness=1.1)

    # Colossal Central West Gothic Tracery Window (z = 27..55 m, 13.5 m wide!)
    mb.add_uv_quad((xw - 0.18, 6.8, 27.0), (xw - 0.18, -6.8, 27.0),
                   (xw - 0.18, -6.8, 55.0), (xw - 0.18, 6.8, 55.0),
                   mat_idx=M_WIN, uvs=((0, 0), (1, 0), (1, 1), (0, 1)))
    # Towering Central West Gable Wimperg (z = 55..75 m!)
    add_wimperg(xw - 0.6, 0.0, 54.0, 18.2, 21.0, facing_x=-1.0, thickness=1.45)

    # TWIN 157.4 m NORTH & SOUTH GOTHIC TOWERS (centers at x = -41.0, y = +-19.2 m)
    tx_c = xw + 10.2
    for sgn_t, apex_h in ((-1.0, 157.31), (1.0, 157.38)):
        ty_c = sgn_t * 19.2
        # 3 Stepped Square Gothic Tower Shafts (z = 0..34, 34..66, 66..97 m)
        tiers = [
            (0.0, 34.0, 21.0, 21.0),
            (34.0, 66.0, 19.4, 19.4),
            (66.0, 97.5, 17.6, 17.6),
        ]
        for z0, z1, twx, twy in tiers:
            zm = 0.5 * (z0 + z1)
            th = z1 - z0
            mb.add_box((tx_c, ty_c, zm), (twx, twy, th), mat_idx=M_DARK, uv_scale=0.10)
            # Horizontal Gothic cornice gallery molding at top of each tier
            mb.add_box((tx_c, ty_c, z1 - 0.8), (twx + 1.4, twy + 1.4, 1.6), mat_idx=M_CARV, uv_scale=0.15)
            # Tall pointed Gothic lancet tracery windows on all 4 faces of tier 2 & 3 (and outer faces of tier 1)
            if z0 >= 30.0:
                hwx, hwy = twx * 0.5 + 0.12, twy * 0.5 + 0.12
                wb, wt = z0 + 3.0, z1 - 3.5
                ww = twx * 0.28
                # West (-X) and East (+X) twin lancets
                for off_y in (-twy * 0.21, twy * 0.21):
                    mb.add_uv_quad((tx_c - hwx, ty_c + off_y + ww * 0.5, wb), (tx_c - hwx, ty_c + off_y - ww * 0.5, wb),
                                   (tx_c - hwx, ty_c + off_y - ww * 0.5, wt), (tx_c - hwx, ty_c + off_y + ww * 0.5, wt),
                                   mat_idx=M_WIN, uvs=((0, 0), (0.5, 0), (0.5, 1), (0, 1)))
                    mb.add_uv_quad((tx_c + hwx, ty_c + off_y - ww * 0.5, wb), (tx_c + hwx, ty_c + off_y + ww * 0.5, wb),
                                   (tx_c + hwx, ty_c + off_y + ww * 0.5, wt), (tx_c + hwx, ty_c + off_y - ww * 0.5, wt),
                                   mat_idx=M_WIN, uvs=((0, 0), (0.5, 0), (0.5, 1), (0, 1)))
                # North (+Y) and South (-Y) twin lancets
                for off_x in (-twx * 0.21, twx * 0.21):
                    mb.add_uv_quad((tx_c + off_x - ww * 0.5, ty_c - hwy, wb), (tx_c + off_x + ww * 0.5, ty_c - hwy, wb),
                                   (tx_c + off_x + ww * 0.5, ty_c - hwy, wt), (tx_c + off_x - ww * 0.5, ty_c - hwy, wt),
                                   mat_idx=M_WIN, uvs=((0, 0), (0.5, 0), (0.5, 1), (0, 1)))
                    mb.add_uv_quad((tx_c + off_x + ww * 0.5, ty_c + hwy, wb), (tx_c + off_x - ww * 0.5, ty_c + hwy, wb),
                                   (tx_c + off_x - ww * 0.5, ty_c + hwy, wt), (tx_c + off_x + ww * 0.5, ty_c + hwy, wt),
                                   mat_idx=M_WIN, uvs=((0, 0), (0.5, 0), (0.5, 1), (0, 1)))

            # 8 Projecting Stepped Buttress Piers & Corner Pinnacles around each tower tier!
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    bx_p = tx_c + sx * (twx * 0.5 + 0.65)
                    by_p = ty_c + sy * (twy * 0.5 + 0.65)
                    mb.add_box((bx_p, by_p, zm), (2.5, 2.5, th), mat_idx=M_CARV, uv_scale=0.14)
                    # Pinnacle at setback ledge
                    add_pinnacle(bx_p, by_p, z1, 2.5, 7.5, 1.45, M_CARV)

        # Belfry Crown Wimperg Gables on all 4 sides at z = 96..110 m
        for ang_g in (0, 90, 180, 270):
            rg = math.radians(ang_g)
            gx = tx_c + math.cos(rg) * 9.0
            gy = ty_c + math.sin(rg) * 9.0
            add_pinnacle(gx, gy, 97.5, 4.0, 10.5, 1.6, M_CARV)

        # 4 Dramatic Tall Corner Tabernacle Turrets (Ecktuermchen, z = 97.5..124 m!) surrounding the octagon base
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                ex = tx_c + sx * 8.4
                ey = ty_c + sy * 8.4
                mb.add_frustum((ex, ey), 97.5, 114.0, 2.35, 1.85, segs=8, mat_idx=M_CARV, u_tiles=2.0, v_tiles=3.0)
                mb.add_frustum((ex, ey), 114.0, 125.5, 1.85, 0.14, segs=8, mat_idx=M_OPEN, u_tiles=2.0, v_tiles=2.0)
                # Flying buttress arch linking corner turret to main octagon drum
                mb.add_tube((ex, ey, 111.0), (tx_c + sx * 5.2, ty_c + sy * 5.2, 115.0), 0.55, 0.45, segs=6, mat_idx=M_CARV)

        # Octagonal Openwork Belfry Drum (z = 97.5..112.0 m)
        mb.add_frustum((tx_c, ty_c), 97.5, 112.0, 8.8, 8.4, segs=8, mat_idx=M_OPEN,
                       rot_deg=22.5, u_tiles=4.0, v_tiles=2.0)

        # SOARING TAPERED OCTAGONAL OPENWORK GOTHIC SPIRE (z = 112.0..151.5 m!)
        mb.add_frustum((tx_c, ty_c), 112.0, 151.5, 8.3, 0.65, segs=8, mat_idx=M_OPEN,
                       rot_deg=22.5, u_tiles=4.0, v_tiles=6.0)
        # 8 Prominent 3D Stone Spire Ribs studded with 3D Gothic Crockets (Krabben)!
        for k in range(8):
            ang = math.radians(22.5 + k * 45.0)
            ca, sa = math.cos(ang), math.sin(ang)
            mb.add_tube((tx_c + ca * 8.4, ty_c + sa * 8.4, 112.0),
                        (tx_c + ca * 0.72, ty_c + sa * 0.72, 151.5), 0.58, 0.22, segs=5, mat_idx=M_CARV)
            # 10 projecting Gothic crocket teeth ascending each rib!
            for c_i in range(10):
                t = (c_i + 0.5) / 10.0
                cz = 113.0 + t * 37.5
                cr = 8.4 * (1.0 - t) + 0.72 * t + 0.38
                cs = 0.65 * (1.0 - t * 0.55)
                mb.add_box((tx_c + ca * cr, ty_c + sa * cr, cz), (cs, cs, cs * 0.9),
                           mat_idx=M_CARV, yaw_deg=math.degrees(ang))

        # Monumental Sculpted Stone KREUZBLUME (Cruciform Finial Blossom reaching 157.38 m!)
        mb.add_frustum((tx_c, ty_c), 151.5, apex_h, 0.78, 0.12, segs=8, mat_idx=M_CARV)
        for cz_b, r_b in ((153.2, 2.05), (155.2, 1.35)):
            for k in range(4):
                ak = math.radians(k * 90.0)
                mb.add_tube((tx_c, ty_c, cz_b - 0.5),
                            (tx_c + math.cos(ak) * r_b, ty_c + math.sin(ak) * r_b, cz_b + 0.45),
                            0.36, 0.22, segs=5, mat_idx=M_CARV)

    # --- C. HIGH-GOTHIC CRUCIFORM NAVE, TRANSEPTS & POLYGONAL EAST CHOIR ---
    # High Clerestory Nave (bx = -31..+56 m, width = 16.4 m, walls = 43.3 m, steep gable roof = 61.0 m!)
    mb.add_box((12.5, 0.0, 21.65), (87.0, 16.4, 43.3), mat_idx=M_DARK, uv_scale=0.10)
    mb.add_gable_roof((12.5, 0.0), 87.0, 17.6, 43.3, 61.2, mat_idx=M_ROOF, gable_mat_idx=M_DARK, ridge_along_x=True)

    # Lower Double Side Aisles flanking Nave & Choir (width = 45.0 m, z = 0..20.8 m)
    mb.add_box((12.0, 0.0, 10.4), (84.0, 45.0, 20.8), mat_idx=M_DARK, uv_scale=0.11)
    # Sloped lean-to side aisle roofs
    for sgn in (-1.0, 1.0):
        mb.add_box((12.0, sgn * 15.6, 22.8), (84.0, 15.2, 1.1), mat_idx=M_ROOF, roll_deg=-sgn * 16.0, uv_scale=0.14)

    # Tall pointed Clerestory Gothic windows along North & South high nave walls
    for wx_bay in (-24, -15, -6, 3, 29, 38, 47):
        for sgn in (-1.0, 1.0):
            wy_w = sgn * 8.32
            if sgn < 0:
                mb.add_uv_quad((wx_bay - 2.6, wy_w, 25.0), (wx_bay + 2.6, wy_w, 25.0),
                               (wx_bay + 2.6, wy_w, 41.2), (wx_bay - 2.6, wy_w, 41.2),
                               mat_idx=M_WIN, uvs=((0, 0), (0.65, 0), (0.65, 1), (0, 1)))
            else:
                mb.add_uv_quad((wx_bay + 2.6, wy_w, 25.0), (wx_bay - 2.6, wy_w, 25.0),
                               (wx_bay - 2.6, wy_w, 41.2), (wx_bay + 2.6, wy_w, 41.2),
                               mat_idx=M_WIN, uvs=((0, 0), (0.65, 0), (0.65, 1), (0, 1)))

    # GRAND 86 m WIDE NORTH & SOUTH TRANSEPTS (bx = +6..+26 m, by = -43..+43 m)
    tr_x = 16.0
    mb.add_box((tr_x, 0.0, 21.65), (17.2, 85.0, 43.3), mat_idx=M_DARK, uv_scale=0.10)
    mb.add_gable_roof((tr_x, 0.0), 18.4, 85.8, 43.3, 61.2, mat_idx=M_ROOF, gable_mat_idx=M_DARK, ridge_along_x=False)
    # Transept side aisles
    mb.add_box((tr_x, 0.0, 10.4), (34.0, 82.0, 20.8), mat_idx=M_DARK, uv_scale=0.11)
    # Ornate North & South Transept End Facades (massive tracery windows, triple portals, twin corner turrets!)
    for sgn in (-1.0, 1.0):
        ty_e = sgn * 42.65
        # Giant Transept Tracery Window (z = 20..44 m)
        if sgn < 0:
            mb.add_uv_quad((tr_x - 6.2, ty_e - 0.1, 20.0), (tr_x + 6.2, ty_e - 0.1, 20.0),
                           (tr_x + 6.2, ty_e - 0.1, 44.0), (tr_x - 6.2, ty_e - 0.1, 44.0),
                           mat_idx=M_WIN, uvs=((0, 0), (1, 0), (1, 1), (0, 1)))
        else:
            mb.add_uv_quad((tr_x + 6.2, ty_e + 0.1, 20.0), (tr_x - 6.2, ty_e + 0.1, 20.0),
                           (tr_x - 6.2, ty_e + 0.1, 44.0), (tr_x + 6.2, ty_e + 0.1, 44.0),
                           mat_idx=M_WIN, uvs=((0, 0), (1, 0), (1, 1), (0, 1)))
        # Flanking buttressed corner pinnacle turrets on each transept facade
        for sx in (-1.0, 1.0):
            mb.add_box((tr_x + sx * 10.2, ty_e, 26.0), (3.4, 3.6, 52.0), mat_idx=M_CARV, uv_scale=0.14)
            add_pinnacle(tr_x + sx * 10.2, ty_e, 52.0, 5.0, 16.0, 2.5, M_CARV)
        # Transept central apex finial
        add_pinnacle(tr_x, ty_e, 61.2, 2.5, 8.5, 1.4, M_CARV)

    # POLYGONAL EAST CHOIR CHEVET & RADIATING AMBULATORY CHAPELS (Kapellenkranz, bx = +55..+77 m)
    ch_x = 57.0
    mb.add_frustum((ch_x, 0.0), 0.0, 43.3, 10.5, 10.5, segs=10, mat_idx=M_DARK, u_tiles=5.0, v_tiles=4.0)
    mb.add_frustum((ch_x, 0.0), 43.3, 61.2, 11.2, 0.35, segs=10, mat_idx=M_ROOF, u_tiles=5.0, v_tiles=2.0)
    # 7 Radiating Apse Chapels around East Choir with conical lead roofs!
    for k in range(7):
        ang = math.radians(-90.0 + k * 30.0)
        cx_c = ch_x + math.cos(ang) * 16.2
        cy_c = math.sin(ang) * 16.2
        mb.add_frustum((cx_c, cy_c), 0.0, 20.5, 5.2, 5.2, segs=8, mat_idx=M_DARK, u_tiles=3.0, v_tiles=2.0)
        mb.add_frustum((cx_c, cy_c), 20.5, 29.5, 5.6, 0.25, segs=8, mat_idx=M_ROOF, u_tiles=3.0, v_tiles=1.5)
        # Choir flying buttress pier & pinnacle
        bx_c = ch_x + math.cos(ang) * 20.8
        by_c = math.sin(ang) * 20.8
        mb.add_box((bx_c, by_c, 19.0), (2.4, 2.4, 38.0), mat_idx=M_CARV, yaw_deg=math.degrees(ang))
        add_pinnacle(bx_c, by_c, 38.0, 3.0, 9.5, 1.7, M_CARV)
        # Double-tiered flying buttresses reaching into East Choir clerestory!
        for fz0, fz1 in ((27.0, 34.0), (35.0, 41.5)):
            mb.add_tube((bx_c, by_c, fz0), (ch_x + math.cos(ang) * 10.2, math.sin(ang) * 10.2, fz1),
                        0.55, 0.48, segs=6, mat_idx=M_CARV)

    # DOUBLE-TIERED EXTERNAL FLYING BUTTRESS FOREST (Strebewerk) ALONG BOTH FLANKS OF NAVE & CHOIR!
    buttress_xs = [-27.5, -19.5, -11.5, -3.5, 32.5, 40.5, 48.5]
    for bx_b in buttress_xs:
        for sgn in (-1.0, 1.0):
            # Outer massive stone buttress pier (y = +-23.2 m, h = 38 m + tall Fiale pinnacle!)
            mb.add_box((bx_b, sgn * 23.2, 18.5), (2.5, 3.2, 37.0), mat_idx=M_CARV, uv_scale=0.14)
            add_pinnacle(bx_b, sgn * 23.2, 37.0, 3.5, 11.5, 1.85, M_CARV)
            # Intermediate aisle pier pinnacle (y = +-15.8 m)
            mb.add_box((bx_b, sgn * 15.8, 22.0), (2.1, 2.2, 24.0), mat_idx=M_CARV, uv_scale=0.15)
            add_pinnacle(bx_b, sgn * 15.8, 34.0, 3.0, 9.5, 1.55, M_CARV)
            # Double-tiered 3D stone flying buttress arches (Strebebogen) spanning from outer pier -> mid pier -> clerestory!
            for fz_out, fz_mid, fz_in in ((24.0, 29.0, 34.0), (32.5, 37.2, 41.8)):
                mb.add_tube((bx_b, sgn * 23.0, fz_out), (bx_b, sgn * 15.8, fz_mid), 0.62, 0.56, segs=6, mat_idx=M_CARV)
                mb.add_tube((bx_b, sgn * 15.8, fz_mid), (bx_b, sgn * 8.2, fz_in), 0.62, 0.56, segs=6, mat_idx=M_CARV)

    # ICONIC 109.0 m SLENDER GOTHIC CROSSING FLECHE (Vierungsturm) at bx = +16.0, by = 0.0!
    mb.add_frustum((tr_x, 0.0), 58.0, 74.0, 4.4, 3.6, segs=8, mat_idx=M_ROOF, u_tiles=3.0, v_tiles=2.5)
    mb.add_frustum((tr_x, 0.0), 74.0, 82.0, 3.6, 2.8, segs=8, mat_idx=M_OPEN, u_tiles=3.0, v_tiles=1.5)
    mb.add_frustum((tr_x, 0.0), 82.0, 109.0, 2.75, 0.14, segs=8, mat_idx=M_ROOF, u_tiles=3.0, v_tiles=4.0)
    # 4 delicate corner pinnacles around the crossing fleche base
    for k in range(4):
        ak = math.radians(45.0 + k * 90.0)
        add_pinnacle(tr_x + math.cos(ak) * 4.2, math.sin(ak) * 4.2, 62.0, 5.0, 10.0, 1.1, M_ROOF)

    # --- D. HOHENZOLLERNBRUECKE WEST PORTAL & FIRST RHINE STEEL-ARCH SPAN (bx = +238..+358 m, by = -4.9 m) ---
    # Exact real-world coordinate right behind the Dom Choir at the West Rhine embankment!
    hx0 = 238.4
    hy0 = -4.9
    span_len = 118.2
    deck_z = 11.2

    # 1. West Bank Neo-Romanesque Castellated Sandstone Bridge Approach Abutment & Twin Portal Pylons
    mb.add_box((hx0 - 8.0, hy0, 2.5), (20.0, 31.0, 17.5), mat_idx=M_DARK, uv_scale=0.14)
    # Twin Neo-Romanesque sandstone rampart portal pylons flanking the railway tracks (+ pedestrian tunnels)
    for sgn in (-1.0, 1.0):
        py_p = hy0 + sgn * 15.8
        mb.add_box((hx0 + 0.5, py_p, 8.0), (10.5, 6.2, 28.0), mat_idx=M_CARV, uv_scale=0.14)
        mb.add_box((hx0 + 0.5, py_p, 22.6), (11.5, 7.0, 1.8), mat_idx=M_DARK, uv_scale=0.16)
        # Turret parapet crenellations
        for cx_c in (-3.8, -1.2, 1.4, 4.0):
            mb.add_box((hx0 + 0.5 + cx_c, py_p + sgn * 3.0, 24.1), (1.4, 0.9, 1.4), mat_idx=M_CARV)
        # Famous Equestrian Monument Pedestal & Bronze Rider Silhouette flanking West Portal (Kaiser Wilhelm II / Friedrich Wilhelm IV)
        ep_x = hx0 - 11.5
        mb.add_box((ep_x, py_p, 9.2), (6.4, 4.2, 13.5), mat_idx=M_CARV, uv_scale=0.18)
        mb.add_box((ep_x, py_p, 16.3), (5.0, 3.0, 1.2), mat_idx=M_DARK, uv_scale=0.2)
        # Bronze equestrian rider statue silhouette atop pedestal
        mb.add_sphere((ep_x, py_p, 18.2), 0.75, segs=8, rings=6, mat_idx=M_BRZ, scale_xyz=(1.7, 0.7, 0.9))
        mb.add_tube((ep_x + 0.9, py_p, 18.5), (ep_x + 1.5, py_p, 19.6), 0.34, 0.22, segs=6, mat_idx=M_BRZ)
        mb.add_tube((ep_x - 0.1, py_p, 18.7), (ep_x - 0.1, py_p, 20.6), 0.32, 0.24, segs=6, mat_idx=M_BRZ)
        for lx_e in (-0.8, 0.8):
            for ly_e in (-0.32, 0.32):
                mb.add_tube((ep_x + lx_e, py_p + ly_e, 18.0), (ep_x + lx_e, py_p + ly_e, 16.9), 0.14, 0.12, segs=5, mat_idx=M_BRZ)

    # 2. East River Pier Cutwater Abutment at bx = hx0 + span_len (deep Rhine pier foundation -7.0..+12.0 m)
    hx1 = hx0 + span_len
    mb.add_box((hx1, hy0, 2.2), (9.5, 31.0, 19.0), mat_idx=M_DARK, uv_scale=0.14)
    for sgn in (-1.0, 1.0):
        mb.add_frustum((hx1, hy0 + sgn * 16.8), -7.0, 11.8, 4.4, 3.8, segs=6, mat_idx=M_CARV, u_tiles=2.0, v_tiles=2.0)

    # 3. Steel Railway Deck & 6-Track Ballast Bed + Flanking Love-Lock Pedestrian Walkways
    mb.add_box((hx0 + span_len * 0.5, hy0, deck_z - 0.9), (span_len + 4.0, 29.8, 1.8), mat_idx=M_STL, uv_scale=0.10)
    mb.add_box((hx0 + span_len * 0.5, hy0, deck_z + 0.15), (span_len + 2.0, 23.6, 0.35), mat_idx=M_BAL, uv_scale=0.22)
    # 6 Parallel Dark-Steel Railway Tracks
    for ty_tr in (-9.6, -6.4, -1.8, 1.4, 6.0, 9.2):
        mb.add_box((hx0 + span_len * 0.5, hy0 + ty_tr, deck_z + 0.42), (span_len + 12.0, 1.45, 0.16), mat_idx=M_STL)
    # Side pedestrian promenade railings
    for sgn in (-1.0, 1.0):
        mb.add_box((hx0 + span_len * 0.5, hy0 + sgn * 14.7, deck_z + 0.72), (span_len, 0.16, 1.25), mat_idx=M_STL)

    # 4. THREE PARALLEL RIVETED STEEL PARABOLIC RAILWAY ARCHES (Signature Hohenzollernbruecke silhouette!)
    arch_ys = [hy0 - 12.8, hy0, hy0 + 12.8]
    arch_rise = 19.8
    n_arch = 16
    for ay in arch_ys:
        # Upper & lower parabolic riveted arch chords (trussed arch depth = 2.6 m!)
        for k in range(n_arch):
            t0 = k / n_arch
            t1 = (k + 1) / n_arch
            x0_a = hx0 + t0 * span_len
            x1_a = hx0 + t1 * span_len
            z0_lo = deck_z + 4.0 * arch_rise * t0 * (1.0 - t0)
            z1_lo = deck_z + 4.0 * arch_rise * t1 * (1.0 - t1)
            z0_hi = z0_lo + 2.65
            z1_hi = z1_lo + 2.65
            mb.add_tube((x0_a, ay, z0_lo), (x1_a, ay, z1_lo), 0.52, 0.52, segs=6, mat_idx=M_STL)
            mb.add_tube((x0_a, ay, z0_hi), (x1_a, ay, z1_hi), 0.55, 0.55, segs=6, mat_idx=M_STL)
            # Truss web diagonals between arch chords
            mb.add_tube((x0_a, ay, z0_lo), (x0_a, ay, z0_hi), 0.30, 0.30, segs=5, mat_idx=M_STL)
            mb.add_tube((x0_a, ay, z0_lo), (x1_a, ay, z1_hi), 0.24, 0.24, segs=5, mat_idx=M_STL)
            # Vertical steel deck tension hanger dropping to railway deck
            if 1 <= k <= n_arch - 1:
                mb.add_tube((x0_a, ay, z0_lo), (x0_a, ay, deck_z), 0.22, 0.22, segs=6, mat_idx=M_STL)

    # Overhead transverse steel wind-bracing X-portal struts connecting the 3 parallel arches above train clearance!
    for k in range(3, n_arch - 2):
        t0 = k / n_arch
        t1 = (k + 1) / n_arch
        x0_a = hx0 + t0 * span_len
        x1_a = hx0 + t1 * span_len
        z0_b = deck_z + 4.0 * arch_rise * t0 * (1.0 - t0) + 1.8
        z1_b = deck_z + 4.0 * arch_rise * t1 * (1.0 - t1) + 1.8
        for idx_pair in ((0, 1), (1, 2)):
            yA, yB = arch_ys[idx_pair[0]], arch_ys[idx_pair[1]]
            mb.add_tube((x0_a, yA, z0_b), (x0_a, yB, z0_b), 0.26, 0.26, segs=5, mat_idx=M_STL)
            mb.add_tube((x0_a, yA, z0_b), (x1_a, yB, z1_b), 0.18, 0.18, segs=5, mat_idx=M_STL)
            mb.add_tube((x0_a, yB, z0_b), (x1_a, yA, z1_b), 0.18, 0.18, segs=5, mat_idx=M_STL)

    # Rotate whole Cologne ensemble to exact cathedral real-world East axis (-1.97 deg in Blender)
    mb.rotate_z(-1.97)
    _, tris = mb.finalize()
    out_path = os.path.join(OUT_DIR, "de_koeln_dom_hohenzollern.glb")
    export_glb(out_path)
    print(f"[4/4] Koelner Dom & Hohenzollernbruecke West Portal built: {tris:,} tris")
    return tris


if __name__ == "__main__":
    t1 = build_brandenburger_tor()
    t2 = build_fernsehturm()
    t3 = build_frankfurt_skyline()
    t4 = build_koelner_dom()
    print(f"=== ALL 4 BIG-4 GERMAN HERO LANDMARKS BUILT: {t1 + t2 + t3 + t4:,} total tris ===")
