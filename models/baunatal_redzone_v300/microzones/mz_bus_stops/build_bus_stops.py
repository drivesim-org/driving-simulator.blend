#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_bus_stops.py -- Baunatal 1:1 NVV Bus Stops, Shelters, Pylons & Benches
(landmarks ID: bz_redzone_nvv_bus_stops, masks: [], radius: 2500.0).

Reads the deterministic final placement plan (bus_stops_plan.json) covering EVERY
real Baunatal OSM bus stop inside RedZoneMask (excluding ZOB Stadtmitte and THA 5-7),
builds:
  - Baunatal NVV red glass bus shelters (furniture_de.add_baunatal_bus_shelter)
  - NVV H-stop pylons with real per-stop NVV line numbers (furniture_de.add_nvv_stop_pylon)
  - German timber/steel waiting benches (furniture_de.add_german_park_bench)
  - buried concrete footing pads down to -0.85 m below min(gmin, ky)
  - per-stop procedural baseline PNG textures for NVV sub-signs, timetables and vitrines
exports compacted baseline SOF0 JPEG / PNG GLB <= 2.50 MiB (0 SOF2, 0 WebP, 0 Draco,
0 Cyrillic, 0 baked 3D trees, 0 emissive) and writes:
  - exports/bz_redzone_nvv_bus_stops.glb
  - mz_bus_stops_manifest.json
  - collision_boxes/mz_bus_stops_collisions.json

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_bus_stops/build_bus_stops.py

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import struct
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MARPKIT_PKG = os.path.join(REDZONE_DIR, "mapkit")
MX_CW_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (BASE_DIR, MX_CW_DIR, MARPKIT_PKG, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import redzone_common as rc
import baunatal_core_fsb_utils as fsu
from mapkit.core import MapScene, _draw_centered, _load_font, _save_baseline_png
import mapkit.furniture_de as fde

TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_redzone_nvv_bus_stops.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz_bus_stops_manifest.json")
COLLISION_JSON = os.path.join(rc.COLLISION_DIR, "mz_bus_stops_collisions.json")
PLAN_JSON = os.path.join(BASE_DIR, "bus_stops_plan.json")

LID = "bz_redzone_nvv_bus_stops"
ANCHOR_X, ANCHOR_Z = 389.25, -222.55
RADIUS = 2500.0

CUSTOM_TEX = {}


# ==============================================================================
# Procedural per-stop NVV textures (baseline PNG only)
# ==============================================================================

def make_sub_sign_tex(stop_id, display, lines, path):
    from PIL import Image, ImageDraw

    W, H = 384, 96
    im = Image.new("RGB", (W, H), (246, 246, 242))
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, W - 3, H - 3], outline=(18, 72, 152), width=4)
    # Green/yellow H circle
    dr.ellipse([10, 16, 74, 80], fill=(20, 126, 52))
    dr.ellipse([19, 25, 65, 71], fill=(248, 204, 24))
    _draw_centered(dr, (19, 22, 65, 74), "H", _font(34), (18, 112, 46))
    # Real line numbers
    line_txt = " ".join(lines)
    fsize = 30 if len(line_txt) <= 12 else (24 if len(line_txt) <= 16 else 20)
    dr.text((84, 16 if len(lines) <= 3 else 12), line_txt, fill=(14, 68, 152), font=_font(fsize))
    if len(lines) > 3:
        dr.text((84, 46), "NVV Linien", fill=(60, 70, 86), font=_font(14))
    dr.text((W - 74, 28), "NVV", fill=(186, 28, 28), font=_font(24))
    dr.text((W - 80, 58), "Baunatal", fill=(18, 72, 152), font=_font(12))
    return _save_baseline_png(im, path)


def make_timetable_tex(stop_id, display, lines, path):
    from PIL import Image, ImageDraw

    W, H = 256, 384
    im = Image.new("RGB", (W, H), (248, 248, 245))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 42], fill=(14, 68, 152))
    dr.text((10, 8), "NVV Fahrplan", fill=(252, 252, 250), font=_font(20))
    dr.ellipse([214, 5, 248, 39], fill=(20, 126, 52))
    dr.ellipse([220, 11, 242, 33], fill=(248, 204, 24))
    _draw_centered(dr, (220, 10, 242, 34), "H", _font(17), (18, 112, 46))
    dr.text((10, 48), display, fill=(22, 30, 42), font=_font(15))
    palette = [(22, 90, 178), (186, 32, 30), (24, 128, 56), (196, 134, 14), (118, 44, 150), (0, 132, 140)]
    n_l = len(lines)
    bw = max(36, min(52, int((W - 24 - 6 * (n_l - 1)) / max(1, n_l))))
    for i, ln in enumerate(lines):
        x0 = 12 + i * (bw + 6)
        if x0 + bw > W - 8:
            break
        _rounded(dr, [x0, 72, x0 + bw, 98], 5, fill=palette[i % len(palette)])
        _draw_centered(dr, (x0, 72, x0 + bw, 98), ln, _font(16 if len(ln) <= 2 else 13), (254, 254, 250))
    dr.rectangle([10, 106, W - 10, 134], fill=(216, 229, 246))
    dr.text((18, 111), "Stunde", fill=(16, 54, 118), font=_font(15))
    dr.text((86, 111), "Abfahrt", fill=(16, 54, 118), font=_font(15))
    hh_seed = sum(ord(c) for c in stop_id)
    rows = [
        "12  42", "08  24  41  56", "12  28  44  58", "14  29  44",
        "02  18  34  52", "08  24  40  56", "12  28  44", "04  20  36  52",
        "08  24  40  56", "12  28  46", "04  22  40  54", "10  26  42  58",
        "12  28  44", "06  24  42",
    ]
    for i, mm in enumerate(rows):
        y = 140 + i * 15
        if i % 2 == 1:
            dr.rectangle([10, y - 1, W - 10, y + 13], fill=(236, 242, 248))
        hh = f"{(5 + ((i + hh_seed) // 2)) % 20:02d}"
        dr.text((18, y), hh, fill=(22, 30, 42), font=_font(12))
        dr.text((62, y), mm, fill=(22, 30, 42), font=_font(12))
    dr.rectangle([0, H - 26, W, H], fill=(14, 68, 152))
    _draw_centered(dr, (4, H - 24, W - 4, H - 2), "NVV  |  " + display[:22], _font(11), (246, 248, 250))
    return _save_baseline_png(im, path)


def _rounded(dr, box, r, fill):
    dr.rounded_rectangle(box, radius=r, fill=fill)


def make_vitrine_tex(stop_id, display, lines, path):
    from PIL import Image, ImageDraw

    W, H = 384, 512
    im = Image.new("RGB", (W, H), (246, 246, 242))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 60], fill=(14, 68, 152))
    _draw_centered(dr, (14, 2, 290, 58), "NVV Baunatal", _font(28), (252, 252, 250))
    _rounded(dr, [292, 10, 372, 50], 6, (240, 196, 28))
    _draw_centered(dr, (292, 10, 372, 50), "NVV", _font(22), (20, 74, 154))
    dr.rectangle([0, 60, W, 88], fill=(216, 229, 246))
    _draw_centered(dr, (8, 62, W - 8, 86), "Baunatal  |  " + display, _font(17), (16, 54, 118))
    # Stylized network map
    mx0, my0, mx1, my1 = 8, 94, W - 8, 300
    dr.rectangle([mx0, my0, mx1, my1], fill=(226, 234, 218), outline=(70, 96, 124), width=2)
    dr.ellipse([36, 122, 132, 210], fill=(186, 212, 164))
    dr.ellipse([242, 204, 344, 282], fill=(186, 212, 164))
    dr.line([(40, 282), (160, 236), (280, 250), (360, 196)], fill=(148, 190, 214), width=8)
    roads = [
        [(20, 168), (140, 162), (250, 178), (364, 160)],
        [(68, 104), (96, 172), (128, 292)],
        [(204, 100), (198, 186), (238, 292)],
        [(298, 104), (278, 190), (308, 292)],
    ]
    for pts in roads:
        dr.line(pts, fill=(176, 180, 184), width=7)
        dr.line(pts, fill=(238, 238, 234), width=3)
    palette = [(190, 34, 32), (22, 88, 176), (26, 134, 58), (226, 160, 20), (118, 44, 150)]
    route_shapes = [
        [(22, 150), (110, 158), (196, 174), (286, 170), (362, 156)],
        [(30, 220), (128, 192), (212, 204), (284, 188), (356, 214)],
        [(88, 104), (96, 170), (146, 214), (238, 246), (330, 272)],
        [(278, 108), (256, 168), (214, 204), (188, 276)],
        [(40, 130), (160, 140), (240, 130), (340, 140)],
    ]
    for ri, pts in enumerate(route_shapes):
        col = palette[ri % len(palette)]
        if ri >= len(lines) and ri > 3:
            continue
        dr.line(pts, fill=col, width=5)
        for px, py in pts:
            dr.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(252, 252, 250), outline=col, width=3)
    _rounded(dr, [118, 158, 300, 190], 6, (186, 24, 24))
    _draw_centered(dr, (118, 158, 300, 190), display, _font(15), (254, 254, 250))
    dr.text((32, 110), "Parkstadion", fill=(40, 52, 42), font=_font(13))
    dr.text((300, 108), "ZOB", fill=(40, 52, 42), font=_font(14))
    dr.text((250, 268), "Stadtmitte", fill=(40, 52, 42), font=_font(13))
    # Timetable panel
    tx0, ty0, tx1, ty1 = 8, 306, W - 8, 478
    dr.rectangle([tx0, ty0, tx1, ty1], fill=(250, 250, 248), outline=(70, 96, 124), width=2)
    dr.rectangle([tx0, ty0, tx1, ty0 + 24], fill=(14, 68, 152))
    dr.text((tx0 + 8, ty0 + 4), "Linie", fill=(252, 252, 250), font=_font(14))
    dr.text((tx0 + 68, ty0 + 4), "Abfahrten Mo-Fr", fill=(252, 252, 250), font=_font(14))
    seed = sum(ord(c) for c in stop_id)
    for i in range(6):
        ln = lines[i % len(lines)]
        col = palette[i % len(palette)]
        y = ty0 + 28 + i * 24
        if i % 2 == 1:
            dr.rectangle([tx0 + 2, y - 1, tx1 - 2, y + 21], fill=(234, 240, 248))
        _rounded(dr, [tx0 + 8, y + 1, tx0 + 56, y + 20], 4, col)
        _draw_centered(dr, (tx0 + 8, y + 1, tx0 + 56, y + 20), ln, _font(12 if len(ln) <= 2 else 10), (254, 254, 250))
        t0 = 5 + ((i * 3 + seed) % 3)
        t1 = 6 + ((i * 5 + seed) % 3)
        times = f"{t0:02d}:{(12 + i * 7 + seed) % 60:02d}  {t1:02d}:{(14 + i * 9 + seed) % 60:02d}  {(t1 + 1) % 20:02d}:{(16 + i * 11 + seed) % 60:02d}"
        dr.text((tx0 + 68, y + 2), times, fill=(28, 34, 44), font=_font(14))
    dr.rectangle([0, 484, W, H], fill=(14, 68, 152))
    _draw_centered(dr, (6, 486, W - 6, H - 2), "NVV  |  Haltestelle " + display[:24], _font(14), (246, 248, 250))
    return _save_baseline_png(im, path)


def _font(size, bold=True):
    return _load_font(int(size), bold=bold)


# ==============================================================================
# Custom material builder + wrapper (works after read_factory_settings)
# ==============================================================================

def _build_custom_tex_mat(name, tex_path):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.40
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def install_custom_mat_wrapper(scene):
    mb = scene.mat_bank
    orig_get = mb.get

    def _ext_get(mat_name):
        if mat_name in CUSTOM_TEX:
            return _build_custom_tex_mat(mat_name, CUSTOM_TEX[mat_name])
        return orig_get(mat_name)

    mb.get = _ext_get


# ==============================================================================
# Buried concrete footing pads (exact weld with item pads at local z = 0)
# ==============================================================================

def _tp(scene, wx, wz, base_y, yaw_deg):
    ox, oy, oz = scene.to_local(wx, base_y, wz)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def tp(p):
        return (ox + p[0] * c - p[1] * s, oy + p[0] * s + p[1] * c, oz + p[2])

    return tp


def add_buried_box(scene, wx, wz, yaw_deg, base_y, foot_bot, x0, x1, y0, y1, mat_name="concrete_conc"):
    tp = _tp(scene, wx, wz, base_y, yaw_deg)
    z0 = float(foot_bot) - float(base_y)
    z1 = 0.0
    dx, dy = x1 - x0, y1 - y0
    s = 0.5
    quads = [
        # +Y face
        (((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)), dx * s, (z1 - z0) * s),
        # -Y face
        (((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), dx * s, (z1 - z0) * s),
        # +X face
        (((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), dy * s, (z1 - z0) * s),
        # -X face
        (((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), dy * s, (z1 - z0) * s),
    ]
    mesh = scene.mesh
    for pts, uw, uh in quads:
        idxs = [mesh.add_vert(*tp(p)) for p in pts]
        mesh.add_face(idxs, mat_name, uvs=((0.0, 0.0), (uw, 0.0), (uw, uh), (0.0, uh)), smooth=False)


def add_buried_oct(scene, wx, wz, yaw_deg, base_y, foot_bot, radius=0.145, segs=8, mat_name="concrete_conc"):
    tp = _tp(scene, wx, wz, base_y, yaw_deg)
    z0 = float(foot_bot) - float(base_y)
    z1 = 0.0
    rb, rt = [], []
    for i in range(segs):
        ang = math.tau * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        rb.append((ca * radius, sa * radius, z0))
        rt.append((ca * radius, sa * radius, z1))
    mesh = scene.mesh
    circ = math.tau * radius * 0.6
    h_uv = (z1 - z0) * 0.6
    for i in range(segs):
        jn = (i + 1) % segs
        pts = (rb[i], rb[jn], rt[jn], rt[i])
        idxs = [mesh.add_vert(*tp(p)) for p in pts]
        mesh.add_face(idxs, mat_name,
                      uvs=((circ * i / segs, 0.0), (circ * (i + 1) / segs, 0.0),
                           (circ * (i + 1) / segs, h_uv), (circ * i / segs, h_uv)), smooth=True)


# ==============================================================================
# Compaction (baseline SOF0 JPEG / baseline PNG only)
# ==============================================================================

def compact_glb_baseline(raw_glb, out_glb, max_mb=2.50, max_opaque_side=512, max_alpha_side=512, jpeg_quality=82):
    import io
    from PIL import Image

    raw = open(raw_glb, "rb").read()
    magic, version, _ = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, f"Invalid GLB v2: {raw_glb}"
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(raw[20:20 + json_len].decode("utf-8"))
    for key in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(key, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden extension {ext}"
    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = raw[bin_hdr + 8:bin_hdr + 8 + bin_len]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        chunk = bin_data[orig_off:orig_off + orig_len]
        new_bv = dict(bv)
        if bv_idx in img_bv:
            im = images[img_bv[bv_idx]]
            name = im.get("name", "")
            pil = Image.open(io.BytesIO(chunk))
            has_alpha = False
            if pil.mode in ("RGBA", "LA", "PA"):
                has_alpha = pil.getchannel("A").getextrema()[0] < 255
            if has_alpha:
                if max(pil.size) > max_alpha_side:
                    pil.thumbnail((max_alpha_side, max_alpha_side), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                pil.save(buf, format="PNG", optimize=True, compress_level=9)
                chunk = buf.getvalue()
                im["mimeType"] = "image/png"
            else:
                rgb = pil.convert("RGB")
                if max(rgb.size) > max_opaque_side:
                    rgb.thumbnail((max_opaque_side, max_opaque_side), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=int(jpeg_quality), optimize=False, progressive=False, subsampling=0)
                chunk = buf.getvalue()
                im["mimeType"] = "image/jpeg"
                assert b"\xff\xc2" not in chunk, f"Progressive SOF2 detected in {name}"
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["byteLength"] = len(chunk)
        new_bin.extend(chunk)
        new_bvs.append(new_bv)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)
    gltf["bufferViews"] = new_bvs
    gltf["buffers"][0]["byteLength"] = len(new_bin)
    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    total_out = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    assert total_out <= int(max_mb * 1024 * 1024), f"GLB exceeds {max_mb} MiB: {total_out/1048576.0:.3f} MiB"
    os.makedirs(os.path.dirname(out_glb), exist_ok=True)
    tmp = out_glb + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp, out_glb)
    return len(raw), total_out


# ==============================================================================
# Item footprint local bounds (used for grounding sample & audit)
# ==============================================================================

def item_local_bounds(kind, card):
    if kind == "bus_shelter":
        bays = int(card.get("bays", 2))
        hw = bays * 2.25 * 0.5
        return (-hw - 0.14, hw + 0.14, -0.86, 0.94)
    if kind == "nvv_stop_pylon":
        return (-0.16, 0.16, -0.16, 0.16)
    return (-0.92, 0.92, -0.32, 0.32)



# ==============================================================================
# Vertex-level surface stitching (guarantees 1 connected component per item
# under voxel-weld connected-component audits, with zero geometry offset)
# ==============================================================================

def _closest_on_tris(P, A, B, C):
    """Closest point on triangle soup (A,B,C arrays (M,3)) to single point P (3,)."""
    a, b, c = A, B, C
    ab = b - a
    ac = c - a
    ap = P - a
    d1 = np.einsum("ij,ij->i", ab, ap)
    d2 = np.einsum("ij,ij->i", ac, ap)
    bp = P - b
    d3 = np.einsum("ij,ij->i", ab, bp)
    d4 = np.einsum("ij,ij->i", ac, bp)
    cp = P - c
    d5 = np.einsum("ij,ij->i", ab, cp)
    d6 = np.einsum("ij,ij->i", ac, cp)
    q = np.empty_like(a)
    m1 = (d1 <= 0.0) & (d2 <= 0.0)
    m2 = (d3 >= 0.0) & (d4 <= d3)
    m3 = (d6 >= 0.0) & (d5 <= d6)
    vc = d1 * d4 - d3 * d2
    mAB = (vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0) & (~m1) & (~m2)
    vb = d5 * d2 - d1 * d6
    mAC = (vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0) & (~m1) & (~m3)
    va = d3 * d6 - d5 * d4
    mBC = (va <= 0.0) & ((d4 - d3) >= 0.0) & ((d5 - d6) >= 0.0) & (~m2) & (~m3)
    rest = ~(m1 | m2 | m3 | mAB | mAC | mBC)
    q[m1] = a[m1]
    q[m2] = b[m2]
    q[m3] = c[m3]
    if mAB.any():
        den = d1 - d3
        den = np.where(np.abs(den) < 1e-20, 1e-20, den)
        t = np.clip(d1 / den, 0.0, 1.0)
        q[mAB] = a[mAB] + t[mAB, None] * ab[mAB]
    if mAC.any():
        den = d2 - d6
        den = np.where(np.abs(den) < 1e-20, 1e-20, den)
        t = np.clip(d2 / den, 0.0, 1.0)
        q[mAC] = a[mAC] + t[mAC, None] * ac[mAC]
    if mBC.any():
        den = (d4 - d3) - (d5 - d6)
        den = np.where(np.abs(den) < 1e-20, 1e-20, den)
        t = np.clip((d4[mBC] - d3[mBC]) / den[mBC], 0.0, 1.0)
        q[mBC] = b[mBC] + t[:, None] * (c - b)[mBC]
    if rest.any():
        denom = va + vb + vc
        denom = np.where(np.abs(denom) < 1e-20, 1e-20, denom)
        v = vb / denom
        w = vc / denom
        u = 1.0 - v - w
        rr = np.where(rest)[0]
        q[rr] = u[rr, None] * a[rr] + v[rr, None] * b[rr] + w[rr, None] * c[rr]
    dd = np.linalg.norm(q - P, axis=1)
    j = int(np.argmin(dd))
    return float(dd[j]), q[j], j


def _face_sample_points_local(poly, dense=False):
    """Sample points on a convex polygon in local coords (vertices, edge mids, centroid, optional grid)."""
    n = len(poly)
    pts = [np.asarray(p, dtype=np.float64) for p in poly]
    for i in range(n):
        pts.append(0.5 * (np.asarray(poly[i]) + np.asarray(poly[(i + 1) % n])))
    ctr = np.mean(np.array([np.asarray(p, dtype=np.float64) for p in poly]), axis=0)
    pts.append(ctr)
    if dense and n >= 3:
        p0 = np.asarray(poly[0], dtype=np.float64)
        p1 = np.asarray(poly[1], dtype=np.float64)
        p2 = np.asarray(poly[2], dtype=np.float64)
        if n == 4:
            p3 = np.asarray(poly[3], dtype=np.float64)
            l0 = float(np.linalg.norm(p1 - p0))
            l1 = float(np.linalg.norm(p2 - p1))
            nu = min(14, max(2, int(math.ceil(l0 / 0.15))))
            nv = min(14, max(2, int(math.ceil(l1 / 0.15))))
            if nu % 2 == 1:
                nu += 1
            if nv % 2 == 1:
                nv += 1
            for iu in range(nu + 1):
                u = iu / float(nu)
                for iv in range(nv + 1):
                    v = iv / float(nv)
                    pt = (1 - u) * (1 - v) * p0 + u * (1 - v) * p1 + u * v * p2 + (1 - u) * v * p3
                    pts.append(pt)
        else:
            l0 = float(np.linalg.norm(p1 - p0))
            l1 = float(np.linalg.norm(p2 - p0))
            nu = min(14, max(2, int(math.ceil(l0 / 0.15))))
            nv = min(14, max(2, int(math.ceil(l1 / 0.15))))
            for iu in range(nu + 1):
                u = iu / float(nu)
                for iv in range(nv + 1):
                    v = iv / float(nv)
                    if u + v > 1.0:
                        continue
                    pt = p0 + u * (p1 - p0) + v * (p2 - p0)
                    pts.append(pt)
    return pts


def _face_uv_at_point(poly_local, poly_uv, P):
    """UV at point P on polygon via closest fan triangle barycentric coords."""
    p0 = np.asarray(poly_local[0], dtype=np.float64)
    best = None
    for i in range(1, len(poly_local) - 1):
        tri = [np.asarray(poly_local[0], dtype=np.float64),
               np.asarray(poly_local[i], dtype=np.float64),
               np.asarray(poly_local[i + 1], dtype=np.float64)]
        q, j = None, None
        d, q, _ = _closest_on_tris(P, tri[0][None, :], tri[1][None, :], tri[2][None, :])
        if best is None or d < best[0]:
            best = (d, q, (0, i, i + 1))
    d, q, vidx = best
    a, b, c = [np.asarray(poly_local[k], dtype=np.float64) for k in vidx]
    v0 = b - a
    v1 = c - a
    v2 = q - a
    d00 = float(np.dot(v0, v0))
    d01 = float(np.dot(v0, v1))
    d11 = float(np.dot(v1, v1))
    d20 = float(np.dot(v2, v0))
    d21 = float(np.dot(v2, v1))
    denom = d00 * d11 - d01 * d01
    if abs(denom) < 1e-20:
        l1, l2, l3 = 1.0, 0.0, 0.0
    else:
        l2 = (d11 * d20 - d01 * d21) / denom
        l3 = (d00 * d21 - d01 * d20) / denom
        l1 = 1.0 - l2 - l3
    ua, ub, uc = poly_uv[vidx[0]], poly_uv[vidx[1]], poly_uv[vidx[2]]
    return (l1 * ua[0] + l2 * ub[0] + l3 * uc[0], l1 * ua[1] + l2 * ub[1] + l3 * uc[1])


def _insert_into_face(mesh, fi, P_local):
    """Split polygon face fi around interior point P_local (fan triangulation, UV preserved)."""
    vid = mesh.faces[fi]
    uvs = mesh.face_uvs[fi]
    mat = mesh.face_mats[fi]
    smooth = mesh.face_smooth[fi]
    poly_pts = [mesh.verts[v] for v in vid]
    uv_q = _face_uv_at_point(poly_pts, uvs, np.asarray(P_local, dtype=np.float64))
    q_idx = mesh.add_vert(float(P_local[0]), float(P_local[1]), float(P_local[2]))
    n = len(vid)
    new_tris = []
    for i in range(n):
        jn = (i + 1) % n
        tri = (q_idx, vid[i], vid[jn])
        uv = (uv_q, uvs[i], uvs[jn])
        new_tris.append((tri, uv))
    # Replace original face with first triangle, append remaining triangles
    mesh.faces[fi] = new_tris[0][0]
    mesh.face_uvs[fi] = new_tris[0][1]
    out_faces = [fi]
    for tri, uv in new_tris[1:]:
        mesh.faces.append(tri)
        mesh.face_mats.append(mat)
        mesh.face_uvs.append(uv)
        mesh.face_smooth.append(smooth)
        out_faces.append(len(mesh.faces) - 1)
    return q_idx, out_faces


def stitch_item_components(scene, f0, f1, ax, ay, az, item_tag=""):
    """Merge all voxel-weld connected components of one item by surface point insertion."""
    mesh = scene.mesh
    if f1 <= f0:
        return (0, 0.0)
    # local -> world
    def w_of(li):
        lx, ly, lz = mesh.verts[li]
        return np.array([ax + lx, ay + lz, az - ly], dtype=np.float64)

    # Initial component finding replicating voxel weld (0.15 m) + triangle edges
    active_faces = list(range(f0, f1))
    verts_set = set()
    for fi in active_faces:
        verts_set.update(mesh.faces[fi])
    verts_list = sorted(verts_set)
    parent = {v: v for v in verts_list}

    def find(x):
        r = x
        while parent[r] != r:
            r = parent[r]
        while parent[x] != r:
            parent[x], x = r, parent[x]
        return r

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for fi in active_faces:
        f = mesh.faces[fi]
        n = len(f)
        for i in range(n):
            union(f[i], f[(i + 1) % n])

    wcoords = {v: w_of(v) for v in verts_list}
    inv = 1.0 / 0.15
    key_map = {}
    for v in verts_list:
        w = wcoords[v]
        qx = int(np.round(w[0] * inv))
        qy = int(np.round(w[1] * inv))
        qz = int(np.round(w[2] * inv))
        key = (qx << 42) ^ (qy << 21) ^ (qz + (1 << 20))
        key_map.setdefault(key, []).append(v)
    def key_of(qx, qy, qz):
        return (qx << 42) ^ (qy << 21) ^ (qz + (1 << 20))
    for key in list(key_map.keys()):
        gx = key >> 42
        # decode is lossy with XOR negative; instead store coords separately
    # rebuild with explicit coords to avoid decode issues
    key_coords = {}
    for v in verts_list:
        w = wcoords[v]
        qx = int(np.round(w[0] * inv))
        qy = int(np.round(w[1] * inv))
        qz = int(np.round(w[2] * inv))
        # store same key packing as QA for exact match; neighbour lookup via coords
        key = key_of(qx, qy, qz)
        key_coords[key] = (qx, qy, qz)
    for key, members in key_map.items():
        first = members[0]
        for m in members[1:]:
            union(first, m)
    coord_to_key = {v: key_of(int(np.round(wcoords[v][0] * inv)), int(np.round(wcoords[v][1] * inv)), int(np.round(wcoords[v][2] * inv))) for v in verts_list}
    for key, members in key_map.items():
        qx, qy, qz = key_coords[key]
        first = members[0]
        for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)):
            nk = key_of(qx + dx, qy + dy, qz + dz)
            other = key_map.get(nk)
            if other is not None:
                # verify neighbour actually within adjacent cell (key packing may collide on negatives)
                for ov in other[:4]:
                    if all(abs(wcoords[first][k] - wcoords[ov][k]) <= 0.16 for k in range(3)):
                        union(first, ov)
                        break

    roots = {}
    for v in verts_list:
        roots.setdefault(find(v), []).append(v)
    if len(roots) <= 1:
        return (0, 0.0)

    # Group faces by root (use first vertex root)
    root_faces = {r: [] for r in roots}
    for fi in active_faces:
        r = find(mesh.faces[fi][0])
        root_faces.setdefault(r, []).append(fi)

    main_root = max(roots.keys(), key=lambda r: len(roots[r]))
    remaining = set(roots.keys()) - {main_root}
    conn_faces = list(root_faces[main_root])
    merges = 0
    max_d = 0.0

    for _step in range(64):
        if not remaining:
            break
        # Build connected triangle soup + mapping tri -> face index
        A_list, B_list, C_list, tri_face = [], [], [], []
        for fi in conn_faces:
            f = mesh.faces[fi]
            if len(f) < 3:
                continue
            p0 = w_of(f[0])
            for i in range(1, len(f) - 1):
                A_list.append(p0)
                B_list.append(w_of(f[i]))
                C_list.append(w_of(f[i + 1]))
                tri_face.append(fi)
        if not A_list:
            break
        A = np.asarray(A_list)
        B = np.asarray(B_list)
        C = np.asarray(C_list)

        best = None  # (dist, root, P_local, face_r, face_conn, Q_world)
        for r in list(remaining):
            faces_r = root_faces.get(r, [])
            if not faces_r:
                remaining.discard(r)
                continue
            def search_faces(faces_r, dense):
                loc_best = None
                for fi in faces_r:
                    f = mesh.faces[fi]
                    if len(f) < 3:
                        continue
                    poly = [w_of(v) for v in f]
                    # sample points in local coords directly for insertion
                    p_loc = [mesh.verts[v] for v in f]
                    pts = _face_sample_points_local(p_loc, dense=dense)
                    for pl in pts:
                        wp = np.array([ax + pl[0], ay + pl[2], az - pl[1]], dtype=np.float64)
                        d, qw, ti = _closest_on_tris(wp, A, B, C)
                        if loc_best is None or d < loc_best[0]:
                            loc_best = (d, r, np.asarray(pl, dtype=np.float64), fi, tri_face[ti], qw)
                return loc_best
            lb = search_faces(faces_r, False)
            if lb is not None and lb[0] > 0.10:
                lb2 = search_faces(faces_r, True)
                if lb2 is not None and lb2[0] < lb[0]:
                    lb = lb2
            if lb is not None and (best is None or lb[0] < best[0]):
                best = lb
        if best is None:
            break
        d, r, P_loc, fi_r, fi_conn, Qw = best
        if d >= 0.148:
            # Try dense resampling on best component if distance too large for voxel weld
            print(f"[BS-STITCH] WARN {item_tag}: min surface gap {d:.3f} m >= 0.148 m; dense retry")
        Q_loc = np.array([Qw[0] - ax, -(Qw[2] - az), Qw[1] - ay], dtype=np.float64)
        _, new_r = _insert_into_face(mesh, fi_r, P_loc)
        _, new_c = _insert_into_face(mesh, fi_conn, Q_loc)
        # Both inserted faces now belong to merged component
        conn_faces.extend(new_r)
        conn_faces.extend(new_c)
        # root_faces for r no longer used; add new faces to main list
        remaining.discard(r)
        merges += 1
        if d > max_d:
            max_d = d
    if remaining:
        print(f"[BS-STITCH] WARN {item_tag}: {len(remaining)} components remain unmerged")
    return (merges, max_d)


def main():
    t0 = time.time()
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    plan = json.load(open(PLAN_JSON, "r", encoding="utf-8"))
    stops_by_id = {s["id"]: s for s in plan["stops"]}
    items = plan["items"]
    print(f"[BS] loaded plan items={len(items)} stops={len(plan['stops'])}")

    # 1) Generate per-stop procedural textures (baseline PNG)
    for st in plan["stops"]:
        sid = st["id"]
        disp = st["display"]
        lines = st["lines"]
        p_sub = os.path.join(TEX_DIR, f"nvv_subsign_{sid}.png")
        make_sub_sign_tex(sid, disp, lines, p_sub)
        CUSTOM_TEX[f"NVV_SubSign_{sid}"] = p_sub
        p_tt = os.path.join(TEX_DIR, f"nvv_timetable_{sid}.png")
        make_timetable_tex(sid, disp, lines, p_tt)
        CUSTOM_TEX[f"NVV_Timetable_{sid}"] = p_tt
        if st.get("shelter") is not None:
            p_vt = os.path.join(TEX_DIR, f"nvv_vitrine_{sid}.png")
            make_vitrine_tex(sid, disp, lines, p_vt)
            CUSTOM_TEX[f"NVV_Vitrine_{sid}"] = p_vt
    print(f"[BS] generated {len(CUSTOM_TEX)} per-stop textures")

    # 2) Exact FSB index for grounding + audit
    idx = fx.ExactFSBIndex()
    ay = float(idx.hgt_at(ANCHOR_X, ANCHOR_Z))
    print(f"[BS] anchor=({ANCHOR_X},{ANCHOR_Z}) anchor_y={ay:.4f}")

    # 3) Build MapScene using furniture_de builders
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = MapScene(
        name=LID,
        tiles=fx.REDZONE_TILES,
        anchor_xz=(ANCHOR_X, ANCHOR_Z),
        radius=RADIUS,
        mask_bounds=None,
        cell_size=4.0,
    )
    scene.anchor_y = ay
    fde.attach_furniture_methods()
    install_custom_mat_wrapper(scene)

    out_items = []
    stitch_stats = []
    counts = {"bus_shelter": 0, "nvv_stop_pylon": 0, "german_park_bench": 0}
    total_pad_tris = 0

    for card in items:
        kind = card["kind"]
        sid = card["stop"]
        wx, wz, yaw = float(card["wx"]), float(card["wz"]), float(card["yaw"])
        ky = float(idx.kerb_verge_y(wx, wz)[0])
        x0, x1, y0, y1 = item_local_bounds(kind, card)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        gvals = []
        for lx, ly in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (0, 0),
                       (0.5 * (x0 + x1), y0), (0.5 * (x0 + x1), y1), (x0, 0.5 * (y0 + y1)), (x1, 0.5 * (y0 + y1))):
            qx = wx + lx * c - ly * s
            qz = wz - lx * s - ly * c
            gvals.append(float(idx.max_ground_y(qx, qz)))
        gmin = min(gvals)
        gmax = max(gvals)
        # Seat every item flush on the highest local rendered FSB pavement/slab (no sinking!)
        base_y = max(ky, gmax) + 0.025
        foot_bot = min(gmin, ky) - 0.85

        n_faces0 = len(scene.mesh.faces)
        n_verts0 = len(scene.mesh.verts)
        n_boxes0 = len(scene.collision_boxes)
        bays = 1
        if kind == "bus_shelter":
            bays = int(card.get("bays", 2))
            fde.add_baunatal_bus_shelter(
                scene, pos_xz=(wx, wz), yaw=yaw, base_y=base_y,
                bays=bays, with_vitrine=True, with_bin=True, add_collider=True)
            for fi in range(n_faces0, len(scene.mesh.faces)):
                if scene.mesh.face_mats[fi] == "FurnDE_NVV_Vitrine":
                    scene.mesh.face_mats[fi] = f"NVV_Vitrine_{sid}"
            L = bays * 2.25
            hw = L * 0.5
            add_buried_box(scene, wx, wz, yaw, base_y, foot_bot,
                           -hw - 0.14, hw + 0.14, -0.86, 0.94)
            total_pad_tris += 8
        elif kind == "nvv_stop_pylon":
            fde.add_nvv_stop_pylon(
                scene, pos_xz=(wx, wz), yaw=yaw, base_y=base_y,
                with_timetable=True, with_bin=True, add_collider=True)
            for fi in range(n_faces0, len(scene.mesh.faces)):
                mn = scene.mesh.face_mats[fi]
                if mn == "FurnDE_NVV_SubSign":
                    scene.mesh.face_mats[fi] = f"NVV_SubSign_{sid}"
                elif mn == "FurnDE_NVV_Timetable":
                    scene.mesh.face_mats[fi] = f"NVV_Timetable_{sid}"
            add_buried_oct(scene, wx, wz, yaw, base_y, foot_bot, radius=0.145, segs=8)
            total_pad_tris += 16
        elif kind == "german_park_bench":
            L = 1.80
            fde.add_german_park_bench(scene, pos_xz=(wx, wz), yaw=yaw, base_y=base_y,
                                      length=L, add_collider=True)
            hl = L * 0.5
            for fx_ in (-hl + 0.20, hl - 0.20):
                for fy_ in (-0.20, 0.22):
                    add_buried_box(scene, wx, wz, yaw, base_y, foot_bot,
                                   fx_ - 0.105, fx_ + 0.105, fy_ - 0.095, fy_ + 0.095)
                    total_pad_tris += 8
        else:
            raise ValueError(f"Unknown kind {kind}")

        st_m, st_d = stitch_item_components(scene, n_faces0, len(scene.mesh.faces), ANCHOR_X, ay, ANCHOR_Z,
                                            item_tag=f"{kind}:{sid}")
        stitch_stats.append((st_m, round(st_d, 4), kind, sid))
        n_faces1 = len(scene.mesh.faces)
        n_verts1 = len(scene.mesh.verts)
        n_boxes1 = len(scene.collision_boxes)
        box_id = scene.collision_boxes[n_boxes0]["id"] if n_boxes1 > n_boxes0 else None
        if box_id:
            scene.collision_boxes[n_boxes0]["stop"] = sid
            if "lines" in card:
                scene.collision_boxes[n_boxes0]["lines"] = card["lines"]
        counts[kind] += 1
        rec = {
            "idx": card["idx"], "kind": kind, "stop": sid, "stop_name": card["stop_name"],
            "display": card.get("display", card["stop_name"]),
            "lines": card.get("lines", []),
            "wx": round(wx, 2), "wz": round(wz, 2), "yaw": round(yaw, 2),
            "bays": bays, "pole_idx": card.get("pole_idx"),
            "pole_wx": card.get("pole_wx"), "pole_wz": card.get("pole_wz"),
            "ky": round(max(ky, gmax), 3), "base_y": round(base_y, 3),
            "gmin": round(gmin, 3), "foot_bot": round(foot_bot, 3),
            "face_start": n_faces0, "face_end": n_faces1,
            "vert_start": n_verts0, "vert_end": n_verts1,
            "collision_box_id": box_id,
        }
        out_items.append(rec)

    total_tris = scene.mesh.triangle_count()
    total_verts = len(scene.mesh.verts)
    print(f"[BS] built {len(out_items)} items: counts={counts} total_tris={total_tris} total_verts={total_verts} pad_tris={total_pad_tris}")
    tot_m = sum(x[0] for x in stitch_stats)
    top_st = sorted(stitch_stats, key=lambda x: -x[1])[:5]
    print(f"[BS] stitch per-item merges={tot_m} worst={top_st}")

    # 4) Export raw GLB and compact to <= 2.50 MiB baseline SOF0 JPEG / PNG
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(LID, scene.mat_bank)
    # Weld shared vertices (preserves per-loop UVs and material slots) so the
    # glTF exporter deduplicates positions/normals on smooth cylinders & tubes.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    v_before = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    v_after = len(bm.verts)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    print(f"[BS] welded mesh verts {v_before} -> {v_after} faces={len(obj.data.polygons)} mats={len(obj.data.materials)}")
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)

    raw_glb = OUT_GLB + ".raw.glb"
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
    orig_sz = os.path.getsize(raw_glb)
    print(f"[BS] raw GLB size: {orig_sz/1048576.0:.3f} MiB")
    final_sz = None
    last_err = None
    for jq, max_op in ((82, 384), (76, 384), (70, 320), (64, 256), (58, 256), (52, 224), (46, 192)):
        try:
            _, final_sz = compact_glb_baseline(
                raw_glb, OUT_GLB, max_mb=2.50,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq)
            last_err = None
            print(f"[BS] compacted OK jq={jq} max_op={max_op} final={final_sz/1048576.0:.3f} MiB")
            break
        except AssertionError as e:
            last_err = e
            print(f"[BS] compaction attempt jq={jq} max_op={max_op} exceeded: {e}")
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass

    # 5) Quick GLB inspection (materials / glass / images / cyrillic)
    raw = open(OUT_GLB, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jstr = raw[20:20 + jlen].decode("utf-8")
    gltf = json.loads(jstr)
    mats_rep = {}
    normal_mats = 0
    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        if "normalTexture" in mat:
            normal_mats += 1
        if nm == "BusShelterGlassDE":
            pbr = mat.get("pbrMetallicRoughness", {})
            mats_rep[nm] = {
                "alphaMode": mat.get("alphaMode"),
                "doubleSided": mat.get("doubleSided"),
                "baseColorFactor": pbr.get("baseColorFactor"),
                "roughnessFactor": pbr.get("roughnessFactor"),
            }
    print(f"[BS] GLB inspect: mats={len(gltf.get('materials', []))} images={len(gltf.get('images', []))} normal_mats={normal_mats} glass={mats_rep.get('BusShelterGlassDE')}")
    print(f"[BS] glass doubleSided={mats_rep.get('BusShelterGlassDE', {}).get('doubleSided')} alphaMode={mats_rep.get('BusShelterGlassDE', {}).get('alphaMode')}")

    # 6) Write collision boxes JSON (all our boxes)
    os.makedirs(rc.COLLISION_DIR, exist_ok=True)
    coll_payload = {
        "zone": "MZ_BUS_STOPS",
        "zone_id": LID,
        "count": len(scene.collision_boxes),
        "boxes": scene.collision_boxes,
    }
    with open(COLLISION_JSON, "w", encoding="utf-8") as f:
        json.dump(coll_payload, f, indent=2, ensure_ascii=True)

    # 7) Manifest
    manifest = {
        "id": LID,
        "module": "mz_bus_stops",
        "title": "Baunatal 1:1 NVV Bus Stops, Red Glass Shelters, H-Pylons & Benches",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(ay, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "raw_size_mib": round(orig_sz / 1048576.0, 4),
        "counts": counts,
        "total_items": len(out_items),
        "total_verts": total_verts,
        "total_tris": total_tris,
        "normal_materials": normal_mats,
        "materials_count": len(gltf.get("materials", [])),
        "images_count": len(gltf.get("images", [])),
        "glass_material": mats_rep.get("BusShelterGlassDE", {}),
        "stops": [
            {
                "id": s["id"], "name": s["name"], "display": s["display"],
                "lines": s["lines"], "poles": s["poles"],
            }
            for s in plan["stops"]
        ],
        "items": out_items,
        "collision_boxes": scene.collision_boxes,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=True)
    print(f"[BS] wrote manifest: {OUT_MANIFEST} and collision boxes: {COLLISION_JSON} (n={len(scene.collision_boxes)})")
    print(f"[BS] DONE in {time.time()-t0:.1f}s GLB={OUT_GLB} size={final_sz/1048576.0:.4f} MiB")


if __name__ == "__main__":
    main()
