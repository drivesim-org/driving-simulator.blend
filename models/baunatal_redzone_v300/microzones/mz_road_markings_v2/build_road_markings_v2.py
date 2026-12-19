#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_road_markings_v2.py -- Blender GLB builder for bz_redzone_road_markings_v2.

Reads road_markings_v2_plan.json (exact FSB-conforming world-space geometry for
Z294 stop lines, Z341 shark teeth, Z297 lane arrows, flush circular cast-iron
Kanaldeckel manholes, flush Regeneinlauf storm-drain gullies, and subtle tar-seam
repair strips), builds one compact single-mesh GLB with PBR materials (baseline
SOF0 JPEG diff/nor/rough textures), and compacts to <= 2.50 MiB.

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background \
    --python-exit-code 1 --python .../mz_road_markings_v2/build_road_markings_v2.py
"""

import json
import os
import sys
import time
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

PLAN_JSON = os.path.join(BASE_DIR, "road_markings_v2_plan.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_redzone_road_markings_v2.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "road_markings_v2_manifest.json")
LID = "bz_redzone_road_markings_v2"

# Wave 18: RM geometry superseded by later dense microzone road/street decks.
# MZ-37 resurfaced Kirchbaunaer deck (all RM items inside this union are buried
# under MZ37_AsphaltResurfaceDE) plus tight clip boxes for partial conflicts.
RM_CLIP_BOXES = [
    (990.0, 1052.0, 24.0, 144.0),      # MZ-37 resurfaced asphalt deck
    (-315.05, -314.60, -361.20, -360.15),  # Z1 SDS/FEA stop-line tail on court paving
    (-286.60, -286.00, -241.35, -240.60),  # Z1 arrow on park grass
    (855.70, 856.40, -357.90, -357.45),    # Z4 FEA roundabout gutter paint
    (-91.20, -90.70, -676.60, -676.10),    # Z1 shark teeth on basalt sett
    (267.90, 271.50, -312.50, -311.70),    # UF2 west tar seam on road paint
    (-293.80, -293.10, -257.00, -256.20),  # Z1 tar seam on park grass
    (-292.00, -291.40, -251.80, -251.20),  # Z1 tar seam on park grass
]


def in_clip_box(cx, cz):
    for x0, x1, z0, z1 in RM_CLIP_BOXES:
        if x0 <= cx <= x1 and z0 <= cz <= z1:
            return True
    return False


# RZ29: FSB tile ground mesh already contains baked white road-marking triangles
# (material marks20 = GM_MARK). RM white paint sitting exactly on top of those
# baked triangles causes z-fighting/double thickness (all 23 stop lines, several
# arrows and shark teeth). Skip any RM_WhiteThermoPaintMarking triangle whose
# centroid falls inside a baked FSB marks20 triangle.
class _FsbMarks20Index:
    def __init__(self, cache_npz, cell=4.0):
        z = np.load(cache_npz)
        t = z["marks20"].astype(np.float64)  # (N,3,3)
        self.t = t
        self.cell = cell
        self.grid = {}
        for i in range(len(t)):
            x0 = float(min(t[i, 0, 0], t[i, 1, 0], t[i, 2, 0]))
            x1 = float(max(t[i, 0, 0], t[i, 1, 0], t[i, 2, 0]))
            z0 = float(min(t[i, 0, 2], t[i, 1, 2], t[i, 2, 2]))
            z1 = float(max(t[i, 0, 2], t[i, 1, 2], t[i, 2, 2]))
            for gx in range(int(np.floor(x0 / cell)), int(np.floor(x1 / cell)) + 1):
                for gz in range(int(np.floor(z0 / cell)), int(np.floor(z1 / cell)) + 1):
                    self.grid.setdefault((gx, gz), []).append(i)

    def inside(self, qx, qz):
        key = (int(np.floor(qx / self.cell)), int(np.floor(qz / self.cell)))
        ids = self.grid.get(key)
        if not ids:
            return False
        t = self.t[ids]
        x0, z0 = t[:, 0, 0], t[:, 0, 2]
        x1, z1 = t[:, 1, 0], t[:, 1, 2]
        x2, z2 = t[:, 2, 0], t[:, 2, 2]
        den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        ok = np.abs(den) > 1e-12
        w0 = np.zeros_like(den)
        w1 = np.zeros_like(den)
        w0[ok] = ((z1[ok] - z2[ok]) * (qx - x2[ok]) + (x2[ok] - x1[ok]) * (qz - z2[ok])) / den[ok]
        w1[ok] = ((z2[ok] - z0[ok]) * (qx - x2[ok]) + (x0[ok] - x2[ok]) * (qz - z2[ok])) / den[ok]
        w2 = 1.0 - w0 - w1
        return bool(np.any(ok & (w0 >= -0.01) & (w1 >= -0.01) & (w2 >= -0.01)))


def make_pbr_mat(name, tex_stem, roughness=0.64, metallic=0.0, normal_strength=1.0, spec=0.40):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    d_path = os.path.join(TEX_DIR, tex_stem + "_diff.jpg")
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(d_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    n_path = os.path.join(TEX_DIR, tex_stem + "_nor.jpg")
    if os.path.exists(n_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    r_path = os.path.join(TEX_DIR, tex_stem + "_rough.jpg")
    if os.path.exists(r_path):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def compact_glb_baseline(src_path, dst_path, max_mb=2.50, max_opaque_side=512, jpeg_quality=82):
    """Compact GLB images to baseline SOF0 JPEG/PNG cleanly without optimize=True."""
    import io, struct
    from PIL import Image
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    json_len, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(data[20:20 + json_len].decode("utf-8"))
    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = data[bin_hdr + 8:bin_hdr + 8 + bin_len]
    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}
    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        raw = bin_data[orig_off:orig_off + orig_len]
        new_bv = dict(bv)
        if bv_idx in img_bv:
            im = images[img_bv[bv_idx]]
            name = im.get("name", "")
            pil = Image.open(io.BytesIO(raw))
            rgb = pil.convert("RGB")
            if max(rgb.size) > max_opaque_side:
                rgb.thumbnail((max_opaque_side, max_opaque_side), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=jpeg_quality, optimize=False, progressive=False, subsampling=0)
            raw = buf.getvalue()
            im["mimeType"] = "image/jpeg"
            assert b"\xff\xc2" not in raw, f"Progressive SOF2 detected in {name}"
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["byteLength"] = len(raw)
        new_bin.extend(raw)
        new_bvs.append(new_bv)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)
    gltf["bufferViews"] = new_bvs
    gltf["buffers"][0]["byteLength"] = len(new_bin)
    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    total_out = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    assert total_out <= int(max_mb * 1024 * 1024), f"GLB exceeds {max_mb} MiB: {total_out/1048576:.3f}"
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp = dst_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp, dst_path)
    return len(data), total_out


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    plan = json.load(open(PLAN_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in plan["anchor_xz"]]
    # Compute exact anchor_y matching fsb_exact.hgt_at(ax, az)
    cache = np.load(os.path.join(BASE_DIR, "fsb12_cache.npz"))
    # Use same exact hgt_at from crosswalks fsb_exact (already verified 213.5804)
    CROSS_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
    if CROSS_DIR not in sys.path:
        sys.path.insert(0, CROSS_DIR)
    import fsb_exact as fx
    TILES12 = [
        (399, 398), (399, 399), (399, 400),
        (400, 398), (400, 399), (400, 400),
        (401, 398), (401, 399), (401, 400),
        (402, 398), (402, 399), (402, 400),
    ]
    idx = fx.ExactFSBIndex(tiles=TILES12)
    ay = float(idx.hgt_at(ax, az))
    print(f"[build] anchor=({ax}, {az}, y={ay:.5f}) total_tris={plan['total_tris']}")

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "RM_WhiteThermoPaintMarking": make_pbr_mat(
            "RM_WhiteThermoPaintMarking", "rm_white_thermo",
            roughness=0.60, metallic=0.0, normal_strength=0.90, spec=0.45),
        "RM_TarSeamMarking": make_pbr_mat(
            "RM_TarSeamMarking", "rm_tar_seam",
            roughness=0.66, metallic=0.0, normal_strength=0.95, spec=0.38),
        "RM_ManholeCastIron": make_pbr_mat(
            "RM_ManholeCastIron", "rm_cast_iron_manhole",
            roughness=0.56, metallic=0.62, normal_strength=1.35, spec=0.48),
        "RM_GullyCastIron": make_pbr_mat(
            "RM_GullyCastIron", "rm_gully_grate",
            roughness=0.58, metallic=0.58, normal_strength=1.35, spec=0.46),
    }

    # Build single mesh from plan geoms in local Blender coordinates relative to anchor.
    # Weld vertices by (material, local position, UV) so the fine <=0.40 m road-decal grid
    # stays compact (<= 2.50 MiB total GLB) with smooth shared normals instead of per-face splits.
    verts = []
    faces = []
    face_mats = []
    face_uvs = []
    vert_map = {}

    uniq_mats = []
    mat_to_idx = {}
    marks_idx = _FsbMarks20Index(os.path.join(BASE_DIR, "fsb12_cache.npz"))
    dup_white_skipped = 0
    for mname in ("RM_WhiteThermoPaintMarking", "RM_GullyCastIron", "RM_ManholeCastIron", "RM_TarSeamMarking"):
        g = plan["geoms"].get(mname)
        if not g or not g["tris"]:
            continue
        mat_to_idx[mname] = len(uniq_mats)
        uniq_mats.append(mname)
        tris = g["tris"]
        uvs = g["uvs"]
        for tri, tuv in zip(tris, uvs):
            cx_m = (float(tri[0][0]) + float(tri[1][0]) + float(tri[2][0])) / 3.0
            cz_m = (float(tri[0][2]) + float(tri[1][2]) + float(tri[2][2])) / 3.0
            if mname == "RM_ManholeCastIron":
                if 915.0 <= cx_m <= 935.0 and 168.0 <= cz_m <= 180.0:
                    continue
            if in_clip_box(cx_m, cz_m):
                continue
            if mname == "RM_WhiteThermoPaintMarking" and marks_idx.inside(cx_m, cz_m):
                dup_white_skipped += 1
                continue
            vids = []
            for p, (u, v) in zip(tri, tuv):
                wx, wy, wz = p
                key = (mname,
                       round(float(wx - ax), 4),
                       round(float(wy - ay), 4),
                       round(float(-(wz - az)), 4),
                       round(float(u), 4),
                       round(float(v), 4))
                vi = vert_map.get(key)
                if vi is None:
                    vi = len(verts)
                    vert_map[key] = vi
                    verts.append((float(wx - ax), float(-(wz - az)), float(wy - ay)))
                vids.append(vi)
            if vids[0] == vids[1] or vids[1] == vids[2] or vids[2] == vids[0]:
                continue
            faces.append((vids[0], vids[1], vids[2]))
            face_mats.append(mat_to_idx[mname])
            face_uvs.append(tuv)

    print(f"[build] mesh: verts={len(verts)} tris={len(faces)} mats={uniq_mats} dup_white_on_fsb_skipped={dup_white_skipped}")

    mesh = bpy.data.meshes.new(LID + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    for mn in uniq_mats:
        mesh.materials.append(mats[mn])

    uv_layer = mesh.uv_layers.new(name="UVMap")
    mesh.polygons.foreach_set("material_index", face_mats)
    mesh.polygons.foreach_set("use_smooth", [True] * len(face_mats))
    loop_uvs = []
    for tuv in face_uvs:
        for (u, v) in tuv:
            loop_uvs.extend((float(u), float(v)))
    uv_layer.data.foreach_set("uv", loop_uvs)
    mesh.update()
    mesh.validate(clean_customdata=False)

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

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
    final_sz = None
    last_err = None
    for jq, max_op in ((84, 512), (80, 512), (76, 512), (72, 512), (66, 384)):
        try:
            _, final_sz = compact_glb_baseline(
                raw_glb, OUT_GLB, max_mb=2.50,
                max_opaque_side=max_op, jpeg_quality=jq,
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
    print(f"[build] exported {OUT_GLB}: raw={orig_sz/1048576.0:.3f} MiB final={final_sz/1048576.0:.3f} MiB (<= 2.50 MiB)")

    # Write manifest (drop meta entries whose centers lie inside superseded RM clip boxes)
    meta_f = {}
    for k, arr in plan["meta"].items():
        meta_f[k] = [it for it in arr if not in_clip_box(float(it.get("x", 0.0)), float(it.get("z", 0.0)))]
    counts_f = {k: len(v) for k, v in meta_f.items()}
    total_items_f = sum(counts_f.values())
    manifest = {
        "id": LID,
        "module": "mz_road_markings_v2",
        "title": plan["title"],
        "anchor_xz": [ax, az],
        "anchor_y": round(ay, 5),
        "radius": 2500.0,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": counts_f,
        "total_items": total_items_f,
        "vertices": len(verts),
        "triangles": len(faces),
        "materials": uniq_mats,
        "meta": meta_f,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=True)
    print(f"[build] manifest written -> {OUT_MANIFEST} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
