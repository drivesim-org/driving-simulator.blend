#!/usr/bin/env python3
"""
Shared Blender 5.3+ 3D architectural geometry, PBR material factory,
Russian GOST street furniture builders (overhead highway gantries,
yellow-bordered 5.19.1 crosswalk signs, dark-glass Moscow transit shelters),
and strict DriveSim 3.0.0 GLB binary validator for European Russia landmarks.

ZERO literal Cyrillic characters (strict EN/DE source compliance).
ZERO baked geometric trees.
"""
import json
import math
import os
import struct
import bpy
import bmesh
from mathutils import Matrix, Vector

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_BLEND = os.path.join(BASE_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_west"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

Z_UP = Vector((0.0, 0.0, 1.0))


def uv_rect(x0, y0, x1, y1, W=1024, H=1024, pad=2.0):
    return ((x0 + pad) / W, 1.0 - (y1 - pad) / H, (x1 - pad) / W, 1.0 - (y0 + pad) / H)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_image_packed(path: str, colorspace: str = "sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_mat(name: str, diff_name: str, nor_name: str = None,
                 normal_str: float = 0.60, rough_val: float = 0.78,
                 metallic: float = 0.0, spec: float = 0.32,
                 emission_str: float = 0.0, alpha: float = 1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    diff_path = os.path.join(TEX_DIR, diff_name)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_packed(diff_path, "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_name:
        nor_path = os.path.join(TEX_DIR, nor_name)
        if os.path.exists(nor_path):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_image_packed(nor_path, "Non-Color")
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = normal_str
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission_str > 0.0 and "Emission Strength" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_str
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def make_solid_mat(name: str, rgb, roughness: float = 0.55, metallic: float = 0.0,
                   spec: float = 0.40, emission_rgb=None, emission_str: float = 0.0,
                   alpha: float = 1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission_str > 0.0 and "Emission Strength" in bsdf.inputs:
        ec = emission_rgb if emission_rgb else rgb
        bsdf.inputs["Emission Color"].default_value = (ec[0], ec[1], ec[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_str
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


class MeshBuilder:
    """High-precision BMesh architectural geometry builder with clean UV mapping."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

    def add_poly(self, pts, uvs, mat_id: int, smooth: bool = False):
        if len(pts) < 3:
            return None
        verts = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = mat_id
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv_layer].uv = uv
        return f

    def add_quad(self, p0, p1, p2, p3, uvs, mat_id: int, smooth: bool = False):
        return self.add_poly((p0, p1, p2, p3), uvs, mat_id, smooth=smooth)

    def add_box(self, center: Vector, size: Vector, yaw: float, mat_id: int,
                uv_scale: float = 4.0, pitch: float = 0.0, roll: float = 0.0):
        hx, hy, hz = size.x * 0.5, size.y * 0.5, size.z * 0.5
        rot = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y")

        def c(x, y, z):
            return center + rot @ Vector((x, y, z))

        p = [
            c(-hx, -hy, -hz), c(+hx, -hy, -hz), c(+hx, +hy, -hz), c(-hx, +hy, -hz),
            c(-hx, -hy, +hz), c(+hx, -hy, +hz), c(+hx, +hy, +hz), c(-hx, +hy, +hz),
        ]
        sx, sy, sz = size.x / uv_scale, size.y / uv_scale, size.z / uv_scale
        self.add_quad(p[0], p[1], p[5], p[4], [(0, 0), (sx, 0), (sx, sz), (0, sz)], mat_id)
        self.add_quad(p[2], p[3], p[7], p[6], [(0, 0), (sx, 0), (sx, sz), (0, sz)], mat_id)
        self.add_quad(p[1], p[2], p[6], p[5], [(0, 0), (sy, 0), (sy, sz), (0, sz)], mat_id)
        self.add_quad(p[3], p[0], p[4], p[7], [(0, 0), (sy, 0), (sy, sz), (0, sz)], mat_id)
        self.add_quad(p[4], p[5], p[6], p[7], [(0, 0), (sx, 0), (sx, sy), (0, sy)], mat_id)
        self.add_quad(p[3], p[2], p[1], p[0], [(0, 0), (sx, 0), (sx, sy), (0, sy)], mat_id)

    def add_prism(self, ring_xy, z0: float, z1: float, mat_side: int, mat_top: int = None,
                  uv_scale: float = 6.0, cap_bottom: bool = False):
        """Extrude an arbitrary 2D CCW ring [(x,y), ...] from z0 to z1."""
        if mat_top is None:
            mat_top = mat_side
        n = len(ring_xy)
        b_pts = [Vector((x, y, z0)) for x, y in ring_xy]
        t_pts = [Vector((x, y, z1)) for x, y in ring_xy]
        h = z1 - z0
        for i in range(n):
            ni = (i + 1) % n
            L = (b_pts[ni] - b_pts[i]).length
            self.add_quad(
                b_pts[i], b_pts[ni], t_pts[ni], t_pts[i],
                [(0, 0), (L / uv_scale, 0), (L / uv_scale, h / uv_scale), (0, h / uv_scale)],
                mat_side,
            )
        cx = sum(x for x, _ in ring_xy) / n
        cy = sum(y for _, y in ring_xy) / n
        self.add_poly(t_pts, [((x - cx) / uv_scale, (y - cy) / uv_scale) for x, y in ring_xy], mat_top)
        if cap_bottom:
            self.add_poly(list(reversed(b_pts)), [(0, 0)] * n, mat_top)

    def add_cyl(self, p0: Vector, p1: Vector, r0: float, r1: float, segs: int,
                mat_id: int, cap0: bool = True, cap1: bool = True, smooth: bool = True,
                uv_v_scale: float = 0.25):
        axis = p1 - p0
        L = axis.length
        if L < 1e-5:
            return
        ez = axis / L
        ref = Vector((1.0, 0.0, 0.0)) if abs(ez.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        ex = ez.cross(ref).normalized()
        ey = ez.cross(ex).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = ex * math.cos(a) + ey * math.sin(a)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(segs):
            ni = (i + 1) % segs
            u0, u1 = i / segs, (i + 1) / segs
            self.add_quad(
                ring0[i], ring0[ni], ring1[ni], ring1[i],
                [(u0, 0.0), (u1, 0.0), (u1, L * uv_v_scale), (u0, L * uv_v_scale)],
                mat_id, smooth=smooth,
            )
        if cap0 and r0 > 1e-4:
            self.add_poly(list(reversed(ring0)), [(0.5, 0.5)] * segs, mat_id, smooth=False)
        if cap1 and r1 > 1e-4:
            self.add_poly(ring1, [(0.5, 0.5)] * segs, mat_id, smooth=False)

    def add_lathe(self, base: Vector, axis: Vector, profile, segs: int, mat_id: int,
                  smooth: bool = True, uv_u_rep: float = 1.0, uv_v_scale: float = 1.0):
        """Revolve (z_along_axis, radius) profile around axis — ideal for onion domes, spires, minarets."""
        ez = axis.normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(ez.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        ex = ez.cross(ref).normalized()
        ey = ez.cross(ex).normalized()
        rings = []
        z_min = profile[0][0]
        z_span = max(0.01, profile[-1][0] - z_min)
        for z_off, rad in profile:
            ring = []
            c = base + ez * z_off
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(c + (ex * math.cos(a) + ey * math.sin(a)) * max(0.003, rad))
            rings.append(((z_off - z_min) / z_span * uv_v_scale, ring))
        for k in range(len(rings) - 1):
            v0, r0 = rings[k]
            v1, r1 = rings[k + 1]
            for i in range(segs):
                ni = (i + 1) % segs
                u0 = (i / segs) * uv_u_rep
                u1 = ((i + 1) / segs) * uv_u_rep
                self.add_quad(r0[i], r0[ni], r1[ni], r1[i],
                              [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_id, smooth=smooth)
        if profile[0][1] > 0.01:
            self.add_poly(list(reversed(rings[0][1])), [(0.5, 0.5)] * segs, mat_id, smooth=False)
        if profile[-1][1] > 0.01:
            self.add_poly(rings[-1][1], [(0.5, 0.5)] * segs, mat_id, smooth=False)

    def add_onion_dome(self, base: Vector, radius: float, height: float, mat_id: int,
                       mat_gold: int, segs: int = 20, add_cross: bool = True):
        """Sculpt authentic Russian bulbous onion cupola with gilded finial."""
        prof = [
            (0.00 * height, 0.72 * radius),
            (0.14 * height, 0.96 * radius),
            (0.32 * height, 1.05 * radius),
            (0.50 * height, 0.94 * radius),
            (0.66 * height, 0.68 * radius),
            (0.80 * height, 0.34 * radius),
            (0.92 * height, 0.12 * radius),
            (1.00 * height, 0.03 * radius),
        ]
        self.add_lathe(base, Z_UP, prof, segs, mat_id, smooth=True, uv_u_rep=2.0, uv_v_scale=1.5)
        if add_cross:
            top = base + Vector((0, 0, height))
            self.add_cyl(top, top + Vector((0, 0, height * 0.34)), 0.08 * radius, 0.04 * radius, 8, mat_gold)
            self.add_box(top + Vector((0, 0, height * 0.24)), Vector((0.36 * radius, 0.06 * radius, 0.06 * radius)), 0.0, mat_gold)

    def add_sign_panel(self, center: Vector, face_dir: Vector, w: float, h: float,
                       u_rect, mat_atlas: int, mat_back: int, depth: float = 0.08,
                       double_sided: bool = False):
        fn = face_dir.normalized()
        rv = Z_UP.cross(fn)
        if rv.length < 1e-4:
            rv = Vector((1.0, 0.0, 0.0))
        rv.normalize()
        u0, v0, u1, v1 = u_rect
        hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

        def _face(fd, rvec, mid, use_uv):
            c = center + fd * hd
            p0 = c - rvec * hw - Z_UP * hh
            p1 = c + rvec * hw - Z_UP * hh
            p2 = c + rvec * hw + Z_UP * hh
            p3 = c - rvec * hw + Z_UP * hh
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
            self.add_quad(p0, p1, p2, p3, uvs, mid)

        _face(fn, rv, mat_atlas, True)
        _face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
        for sr in (-1.0, 1.0):
            ec = center + rv * (sr * hw)
            p0, p1 = ec - fn * hd - Z_UP * hh, ec + fn * hd - Z_UP * hh
            p2, p3 = ec + fn * hd + Z_UP * hh, ec - fn * hd + Z_UP * hh
            if sr > 0:
                self.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
            else:
                self.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
        for su in (-1.0, 1.0):
            ec = center + Z_UP * (su * hh)
            p0, p1 = ec - rv * hw - fn * hd, ec + rv * hw - fn * hd
            p2, p3 = ec + rv * hw + fn * hd, ec - rv * hw + fn * hd
            if su > 0:
                self.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
            else:
                self.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)

    def add_gost_gantry(self, center: Vector, span: float, road_dir: Vector, height: float,
                        uv_front, uv_back, mat_atlas: int, mat_steel: int, mat_conc: int):
        """Authentic Russian tubular-truss overhead highway gantry spanning multi-lane avenue."""
        fd = road_dir.normalized()
        rv = Z_UP.cross(fd).normalized()
        hs = span * 0.5
        # Twin vertical truss legs on concrete plinths
        for sgn in (-1.0, 1.0):
            base = center + rv * (sgn * hs)
            self.add_box(base + Vector((0, 0, 0.45)), Vector((1.1, 1.1, 0.9)), math.atan2(fd.y, fd.x), mat_conc, uv_scale=2.0)
            for dy in (-0.32, 0.32):
                p0 = base + fd * dy + Vector((0, 0, 0.85))
                p1 = base + fd * dy + Vector((0, 0, height + 1.1))
                self.add_cyl(p0, p1, 0.14, 0.13, 8, mat_steel)
            for zk in range(5):
                z_a = 1.4 + zk * ((height - 0.6) / 5.0)
                z_b = z_a + ((height - 0.6) / 5.0)
                self.add_cyl(base - fd * 0.32 + Vector((0, 0, z_a)), base + fd * 0.32 + Vector((0, 0, z_b)), 0.05, 0.05, 6, mat_steel)
        # Overhead horizontal space-frame truss beam
        for dz in (height - 0.35, height + 0.75):
            for dy in (-0.32, 0.32):
                p0 = center - rv * hs + fd * dy + Vector((0, 0, dz))
                p1 = center + rv * hs + fd * dy + Vector((0, 0, dz))
                self.add_cyl(p0, p1, 0.11, 0.11, 8, mat_steel)
        n_bays = max(6, int(span / 2.6))
        for k in range(n_bays):
            t0 = -hs + k * (span / n_bays)
            t1 = -hs + (k + 1) * (span / n_bays)
            self.add_cyl(center + rv * t0 + Vector((0, 0, height - 0.35)),
                         center + rv * t1 + Vector((0, 0, height + 0.75)), 0.045, 0.045, 6, mat_steel)
        # Huge crisp Russian GOST highway sign board mounted cleanly on the gantry
        sign_w = min(span * 0.62, 11.5)
        sign_h = 2.75
        self.add_sign_panel(
            center + fd * 0.45 + Vector((0, 0, height + 0.20)),
            fd, sign_w, sign_h, uv_front, mat_atlas, mat_steel, depth=0.14, double_sided=False,
        )
        if uv_back:
            self.add_sign_panel(
                center - fd * 0.45 + Vector((0, 0, height + 0.20)),
                -fd, sign_w, sign_h, uv_back, mat_atlas, mat_steel, depth=0.14, double_sided=False,
            )

    def add_gost_crosswalk_post(self, base: Vector, face_dir: Vector, uv_5191, mat_atlas: int, mat_steel: int):
        """Authentic Russian pole with yellow-bordered GOST 5.19.1 pedestrian crosswalk sign."""
        self.add_cyl(base, base + Vector((0, 0, 3.35)), 0.045, 0.042, 8, mat_steel)
        self.add_sign_panel(base + Vector((0, 0, 2.75)), face_dir, 0.92, 0.92, uv_5191, mat_atlas, mat_steel, depth=0.04, double_sided=True)

    def add_moscow_transit_shelter(self, center: Vector, face_dir: Vector, uv_board,
                                   mat_atlas: int, mat_dark_metal: int, mat_glass: int, mat_bench: int):
        """Authentic dark-charcoal-steel & tempered-glass modern Moscow Mosgortrans transit shelter."""
        fd = face_dir.normalized()
        rv = Z_UP.cross(fd).normalized()
        yaw = math.atan2(rv.y, rv.x)
        L, D, H = 5.4, 1.85, 2.72
        # Cantilever dark-steel roof canopy with slim fascia
        self.add_box(center + Vector((0, 0, H)), Vector((L, D, 0.16)), yaw, mat_dark_metal, uv_scale=2.0)
        # Back & side structural dark-steel columns
        for sx in (-L * 0.46, -L * 0.12, L * 0.22, L * 0.46):
            p = center + rv * sx - fd * (D * 0.42)
            self.add_box(p + Vector((0, 0, H * 0.5)), Vector((0.11, 0.11, H)), yaw, mat_dark_metal, uv_scale=2.0)
        # Tempered dark-tinted glass back wall
        self.add_box(center - fd * (D * 0.42) + Vector((0, 0, H * 0.52)), Vector((L * 0.90, 0.04, H * 0.84)), yaw, mat_glass, uv_scale=2.0)
        # Side dark-glass windbreak + illuminated timetable/route display totem
        self.add_box(center - rv * (L * 0.46) + Vector((0, 0, H * 0.52)), Vector((0.05, D * 0.82, H * 0.84)), yaw, mat_glass, uv_scale=2.0)
        # Illuminated Mosgortrans route/arrival board on the right end glass showcase
        self.add_sign_panel(
            center + rv * (L * 0.34) - fd * (D * 0.36) + Vector((0, 0, 1.55)),
            fd, 1.75, 1.02, uv_board, mat_atlas, mat_dark_metal, depth=0.10, double_sided=False,
        )
        # Slatted warm timber bench
        self.add_box(center - rv * 0.65 - fd * (D * 0.22) + Vector((0, 0, 0.48)), Vector((2.6, 0.44, 0.07)), yaw, mat_bench, uv_scale=2.0)
        for bx in (-1.65, 0.35):
            self.add_box(center + rv * bx - fd * (D * 0.22) + Vector((0, 0, 0.24)), Vector((0.08, 0.36, 0.48)), yaw, mat_dark_metal, uv_scale=2.0)


def validate_glb(glb_path: str, max_mb: float = 3.45):
    """Strict DriveSim 3.0.0 binary compliance check: size <= 3.45 MB, 0 SOF2, 0 WebP, 0 Draco."""
    data = open(glb_path, "rb").read()
    size_mb = len(data) / (1024.0 * 1024.0)
    assert data[:4] == b"glTF", "Invalid GLB magic"
    jlen = struct.unpack_from("<I", data, 12)[0]
    jtxt = data[20: 20 + jlen].decode("utf-8")
    assert "KHR_draco_mesh_compression" not in jtxt, "FORBIDDEN Draco compression detected!"
    assert "EXT_texture_webp" not in jtxt, "FORBIDDEN WebP extension detected!"
    bin_off = 20 + jlen
    if bin_off + 8 < len(data):
        bchunk = data[bin_off + 8:]
        assert b"WEBP" not in bchunk[:4096], "FORBIDDEN WEBP payload!"
        gltf = json.loads(jtxt)
        bviews = gltf.get("bufferViews", [])
        for img in gltf.get("images", []):
            mt = img.get("mimeType", "")
            assert mt in ("image/jpeg", "image/png"), f"Forbidden image mimeType: {mt}"
            if "bufferView" in img and mt == "image/jpeg":
                bv = bviews[img["bufferView"]]
                o = bv.get("byteOffset", 0)
                seg = bchunk[o: o + bv["byteLength"]]
                pos = 2
                while pos + 4 < len(seg):
                    if seg[pos] != 0xFF:
                        break
                    marker = seg[pos + 1]
                    pos += 2
                    if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                        continue
                    if marker == 0xDA:
                        break
                    assert marker != 0xC2, f"FORBIDDEN progressive SOF2 JPEG in {img.get('name', '?')}!"
                    seglen = (seg[pos] << 8) | seg[pos + 1]
                    pos += seglen
    assert size_mb <= max_mb, f"GLB exceeds {max_mb:.2f} MB limit: {size_mb:.2f} MB!"
    print(f"  [VALIDATE] PASS {os.path.basename(glb_path)}: {size_mb:.2f} MB <= {max_mb:.2f} MB | 0 SOF2 | 0 WebP | 0 Draco", flush=True)
    return size_mb


def export_glb(mb: MeshBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    bmesh.ops.remove_doubles(mb.bm, verts=mb.bm.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(mb.bm, faces=mb.bm.faces)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(OUT_BLEND, f"{file_stem}.blend")
    glb_path = os.path.join(OUT_GAME, f"{file_stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT] {file_stem:38s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB)", flush=True)
    validate_glb(glb_path, max_mb=3.45)
    return tris, kb
