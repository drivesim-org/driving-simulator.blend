#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_glb_pure.py -- Pure-Python GLB builder (no Blender needed) for
bz_redzone_street_furniture, using exact mapkit/furniture_de.py builders.

Produces a valid glTF 2.0 binary (GLB) with:
  - One node + one mesh, one primitive per material (21 materials)
  - POSITION / NORMAL / TEXCOORD_0 attributes, uint16/uint32 indices
  - Flat & smooth normals computed from face winding (matching Blender exporter)
  - Baseline SOF0 JPEG / PNG textures already cached by furniture_de.py and
    MaterialBank (no SOF2, no WebP, no Draco)
  - All custom/JSON keys strictly ASCII, zero Cyrillic

Output: exports/bz_redzone_street_furniture.glb (<= 2.50 MiB), plus a manifest.
Strictly ASCII / English (zero Cyrillic).
"""

import io
import json
import math
import os
import struct
import sys
import time

for _p in (
    "/home/user/.local/lib/python3.13/site-packages",
    "/usr/lib/python3/dist-packages",
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in ("/usr/lib/python3/dist-packages", BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
from PIL import Image

# Stub bpy/bmesh so mapkit + furniture_de and build_street_furniture import cleanly
import types
if "bpy" not in sys.modules:
    sys.modules["bpy"] = types.ModuleType("bpy")
if "bmesh" not in sys.modules:
    sys.modules["bmesh"] = types.ModuleType("bmesh")

import mapkit.core as mcore
import mapkit.furniture_de as fde
import build_street_furniture as bsf

LID = "bz_redzone_street_furniture"
ANCHOR_XZ = (389.25, -222.55)
RADIUS = 2500.0
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
PLAN_JSON = os.path.join(BASE_DIR, "street_furniture_plan.json")
MANIFEST_JSON = os.path.join(BASE_DIR, "street_furniture_manifest.json")


class PureScene:
    """Minimal MapScene-compatible accumulator for pure-Python building."""

    def __init__(self, name, tiles, anchor_xz, radius=2500.0):
        self.name = name
        self.anchor_x = float(anchor_xz[0])
        self.anchor_z = float(anchor_xz[1])
        self.anchor_y = 213.5804
        self.mesh = mcore.MeshAccumulator(uv_meters=2.0)
        self.prop_anchors = []
        self.collision_boxes = []
        self.mat_bank = None
        self.fsb = None

    def to_local(self, wx, wy, wz):
        return (wx - self.anchor_x, -(wz - self.anchor_z), wy - self.anchor_y)


def compute_normals_and_tris(mesh):
    """Convert MeshAccumulator faces to indexed GLB primitives grouped by material.

    Returns: pos_all, nrm_all, uv_all, idx_all (uint32), mat_ids, prims_by_mat
    Vertex dedup key: (quantized position 0.1mm, material, quantized UV 0.1mm, smooth flag)
    For smooth faces flat normals would seam; we share by position+material when smooth.
    """
    # Step 1: expand polygons to triangles with their face material/smooth/uv
    tri_v = []      # (i0,i1,i2) into mesh.verts
    tri_uv = []     # ((u0,v0),(u1,v1),(u2,v2))
    tri_mat = []
    tri_smooth = []
    for fi, f in enumerate(mesh.faces):
        m = mesh.face_mats[fi]
        uvs = mesh.face_uvs[fi]
        sm = mesh.face_smooth[fi]
        if len(f) == 3:
            tri_v.append((f[0], f[1], f[2]))
            tri_uv.append((uvs[0], uvs[1], uvs[2]))
            tri_mat.append(m)
            tri_smooth.append(sm)
        elif len(f) == 4:
            tri_v.append((f[0], f[1], f[2]))
            tri_uv.append((uvs[0], uvs[1], uvs[2]))
            tri_mat.append(m)
            tri_smooth.append(sm)
            tri_v.append((f[0], f[2], f[3]))
            tri_uv.append((uvs[0], uvs[2], uvs[3]))
            tri_mat.append(m)
            tri_smooth.append(sm)
        else:
            for k in range(1, len(f) - 1):
                tri_v.append((f[0], f[k], f[k + 1]))
                tri_uv.append((uvs[0], uvs[k], uvs[k + 1]))
                tri_mat.append(m)
                tri_smooth.append(sm)
    V = np.array(mesh.verts, dtype=np.float64)
    nt = len(tri_v)
    tv = np.array(tri_v, dtype=np.int32)
    p0 = V[tv[:, 0]]; p1 = V[tv[:, 1]]; p2 = V[tv[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    farea = np.linalg.norm(fn, axis=1)
    fn_unit = np.zeros_like(fn)
    ok = farea > 1e-12
    fn_unit[ok] = fn[ok] / farea[ok, None]

    # Accumulate smooth vertex normals per source vertex (only across smooth faces)
    v_acc = np.zeros((len(V), 3), dtype=np.float64)
    smooth_tri = np.array(tri_smooth, dtype=bool)
    for k in np.where(smooth_tri)[0]:
        if farea[k] <= 1e-12:
            continue
        a = fn[k]  # area-weighted cross product
        v_acc[tv[k, 0]] += a
        v_acc[tv[k, 1]] += a
        v_acc[tv[k, 2]] += a

    # Build per-material primitive arrays with dedup:
    # Dedup key: (rounded vertex idx, rounded uv, smooth?, mat, rounded corner normal if smooth)
    mats_sorted = []
    mat_index = {}
    for m in mesh.face_mats:
        if m not in mat_index:
            mat_index[m] = len(mats_sorted)
            mats_sorted.append(m)
    prim_data = {m: {"pos": [], "nrm": [], "uv": [], "idx": []} for m in mats_sorted}
    # For flat faces normals differ per face -> must key by quantized normal too
    # Simpler & exact: key by (vi, u_q, v_q, nx_q, ny_q, nz_q) -> dedups identical corners
    key_map = {}  # (mat, vi, u_q, v_q, nx_q, ny_q, nz_q) -> per-mat local index
    for k in range(nt):
        m = tri_mat[k]
        pd = prim_data[m]
        kmap = key_map.setdefault(m, {})
        sm = tri_smooth[k]
        for c in range(3):
            vi = int(tv[k, c])
            u, v = tri_uv[k][c]
            if sm:
                n = v_acc[vi]
                ln = float(np.linalg.norm(n))
                if ln > 1e-12:
                    n = n / ln
                else:
                    n = fn_unit[k]
            else:
                n = fn_unit[k]
            u_q = int(round(u * 2000.0))
            v_q = int(round(v * 2000.0))
            nx_q = int(round(n[0] * 2000.0))
            ny_q = int(round(n[1] * 2000.0))
            nz_q = int(round(n[2] * 2000.0))
            key = (vi, u_q, v_q, nx_q, ny_q, nz_q)
            li = kmap.get(key)
            if li is None:
                li = len(pd["pos"])
                kmap[key] = li
                p = V[vi]
                pd["pos"].append((float(p[0]), float(p[1]), float(p[2])))
                pd["nrm"].append((float(n[0]), float(n[1]), float(n[2])))
                pd["uv"].append((float(u), float(v)))
            pd["idx"].append(li)
    return mats_sorted, prim_data


def load_texture_for_material(mat_name):
    """Return (mime, bytes, img_payload_for_pbr_name) for a material name.

    Returns list of (tex_role, pil_image_or_bytes) entries needed by material.
    For PolyHaven materials, returns diff/nor/rough (cached baseline SOF0 JPEG).
    For furniture_de textured materials, returns the single texture.
    For solid materials, returns None (baseColorFactor only).
    """
    mb = mcore.MaterialBank()
    # 1) Solid color?
    if mat_name in fde.SOLID_MATS:
        rgb, rough, metallic, spec = fde.SOLID_MATS[mat_name]
        return {"kind": "solid", "rgb": rgb, "rough": rough, "metal": metallic, "spec": spec}
    if mat_name in mb._solid_specs:
        rgb, rough, metallic, spec = mb._solid_specs[mat_name]
        return {"kind": "solid", "rgb": rgb, "rough": rough, "metal": metallic, "spec": spec}
    # 2) Furniture textured procedural
    fde._ensure_all_furnde_textures()
    if mat_name in fde._TEX_MAT_DEFS:
        info = fde._TEX_MAT_DEFS[mat_name]
        path, rough, metallic, spec, ds = info[:5]
        mode = info[5] if len(info) > 5 else "opaque"
        return {"kind": "tex", "path": path, "rough": rough, "metal": metallic, "spec": spec,
                "doubleSided": bool(ds), "mode": mode}
    # 3) PolyHaven spec from MaterialBank
    if mat_name in mb._tex_specs:
        sp = mb._tex_specs[mat_name]
        max_dim = int(sp.get("max_dim", 512))
        d_path = mb._cached_polyhaven(sp["diff"], max_dim=max_dim, tint=sp.get("tint"))
        n_path = None; r_path = None
        if sp.get("nor") and os.path.exists(os.path.join(mcore.PBR_LIB_DIR, sp["nor"])):
            n_path = mb._cached_polyhaven(sp["nor"], max_dim=max_dim, quality=86)
        if sp.get("rough") and os.path.exists(os.path.join(mcore.PBR_LIB_DIR, sp["rough"])):
            r_path = mb._cached_polyhaven(sp["rough"], max_dim=max_dim, quality=82)
        return {"kind": "pbr", "diff": d_path, "nor": n_path, "rough": r_path,
                "roughness": sp.get("roughness", 0.82), "metallic": sp.get("metallic", 0.0),
                "nor_strength": sp.get("nor_strength", 0.75), "doubleSided": True}
    # 4) Proc special (GalvSteelDE etc.)
    proc = mb.ensure_procedural_textures()
    if mat_name in proc:
        return {"kind": "tex", "path": proc[mat_name], "rough": 0.42, "metal": 0.62, "spec": 0.4,
                "doubleSided": False, "mode": "opaque"}
    raise ValueError(f"Unmapped material: {mat_name}")


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    items = plan["items"]

    scene = PureScene(LID, bsf.REDZONE_TILES, ANCHOR_XZ, RADIUS)
    exact_ay = 213.5804
    scene.anchor_y = exact_ay

    # Dummy material bank for furniture_de registration calls
    class DummyMB:
        _proc_files = {}
        _solid_specs = {}
        def register_solid_mat(self, *a, **k):
            pass
        def get(self, n):
            return n
    scene.mat_bank = DummyMB()
    class DummyFSB:
        def hgt_at(self, x, z):
            return exact_ay
    scene.fsb = DummyFSB()

    counts = {}
    for i, it in enumerate(items):
        ptype = it["type"]
        wx, wz = float(it["x"]), float(it["z"])
        yaw = float(it["yaw"])
        seat_y = float(it["seat_y"])
        y_bot = float(it["skirt_bot_y"])
        hl, hw = float(it["hl"]), float(it["hw"])
        if ptype == "deutsche_post_box":
            res = fde.add_deutsche_post_box(scene, (wx, wz), yaw, base_y=seat_y, add_collider=False)
        elif ptype == "glass_recycling_bank":
            res = fde.add_glass_recycling_bank(scene, (wx, wz), yaw, base_y=seat_y, bins=("weiss", "braun", "gruen"), add_collider=False)
        elif ptype == "parking_meter_de":
            res = fde.add_parking_meter_de(scene, (wx, wz), yaw, base_y=seat_y, with_solar=True, add_collider=False)
        elif ptype == "german_park_bench":
            res = fde.add_german_park_bench(scene, (wx, wz), yaw, base_y=seat_y, length=1.80, add_collider=False)
        elif ptype == "hex_concrete_planter":
            res = fde.add_hex_concrete_planter(scene, (wx, wz), yaw, base_y=seat_y, radius=0.78, height=0.60, with_shrub=True, seed=42 + i, add_collider=False)
        elif ptype == "stvo_bollard_drop":
            res = fde.add_stvo_bollard(scene, (wx, wz), yaw, base_y=seat_y, style="drop_post", height=0.95, add_collider=False)
        else:
            raise ValueError(ptype)
        counts[ptype] = counts.get(ptype, 0) + 1
        bsf.add_buried_skirt(scene, wx, wz, seat_y, y_bot, yaw, hl, hw, ptype)
        it["top_y"] = round(seat_y + float(res.get("height", 1.0)), 3)
        it["tris"] = int(res.get("tris", 0))

    stitched = bsf.stitch_floating_components(scene, plan, ANCHOR_XZ[0], ANCHOR_XZ[1], exact_ay)
    mesh = scene.mesh
    print(f"[PURE] built verts={len(mesh.verts)} faces={len(mesh.faces)} tris={mesh.triangle_count()} stitched={stitched} in {time.time()-t0:.1f}s")

    mats_sorted, prim_data = compute_normals_and_tris(mesh)

    # Convert Blender local (X East, Y North, Z Up) to glTF Y-up (x, y=Z, z=-Y) -- but note
    # our local coords already are x=wx-ax, y=-(wz-az), z=wy-ay.
    # glTF Y-up export (export_yup=True) maps Blender (x,y,z)->glTF (x,z,-y):
    # => gltf_x = x (East), gltf_y = z (Up), gltf_z = -y = (wz-az) (South/+Z) -> matches register audit
    # register audit expects wx=ax+pos[:,0], wy=ay+pos[:,1], wz=az+pos[:,2].

    # Build binary buffers
    bin_parts = []
    cur_len = 0
    bufferViews = []
    accessors = []

    def add_bv(data_bytes, target=None):
        nonlocal cur_len
        while cur_len % 4 != 0:
            bin_parts.append(b"\x00")
            cur_len += 1
        off = cur_len
        bin_parts.append(data_bytes)
        cur_len += len(data_bytes)
        bv = {"buffer": 0, "byteOffset": off, "byteLength": len(data_bytes)}
        if target is not None:
            bv["target"] = target
        bufferViews.append(bv)
        return len(bufferViews) - 1

    def add_acc(bv_idx, comp_type, count, acc_type, minmax=None):
        acc = {"bufferView": bv_idx, "componentType": comp_type, "count": int(count), "type": acc_type}
        if minmax is not None:
            acc["min"] = [float(minmax[0]), float(minmax[1]), float(minmax[2])]
            acc["max"] = [float(minmax[3]), float(minmax[4]), float(minmax[5])]
        accessors.append(acc)
        return len(accessors) - 1

    primitives = []
    for m in mats_sorted:
        pd = prim_data[m]
        n = len(pd["pos"])
        if n == 0:
            continue
        # Convert coords to glTF Y-up
        P = np.array(pd["pos"], dtype=np.float32)
        N = np.array(pd["nrm"], dtype=np.float32)
        UV = np.array(pd["uv"], dtype=np.float32)
        # Blender UVs use bottom-left origin (v up); glTF uses top-left origin (v down).
        UV[:, 1] = 1.0 - UV[:, 1]
        Pg = np.column_stack([P[:, 0], P[:, 2], -P[:, 1]])
        Ng = np.column_stack([N[:, 0], N[:, 2], -N[:, 1]])
        pos_b = Pg.astype("<f4").tobytes()
        nrm_b = Ng.astype("<f4").tobytes()
        uv_b = UV.astype("<f4").tobytes()
        pmin = Pg.min(axis=0); pmax = Pg.max(axis=0)
        bv_p = add_bv(pos_b, 34962)
        bv_n = add_bv(nrm_b, 34962)
        bv_u = add_bv(uv_b, 34962)
        acc_p = add_acc(bv_p, 5126, n, "VEC3", (pmin[0], pmin[1], pmin[2], pmax[0], pmax[1], pmax[2]))
        acc_n = add_acc(bv_n, 5126, n, "VEC3")
        acc_u = add_acc(bv_u, 5126, n, "VEC2")
        idx = np.array(pd["idx"], dtype=np.uint32)
        if n <= 65535:
            idx16 = idx.astype("<u2")
            bv_i = add_bv(idx16.tobytes(), 34963)
            acc_i = add_acc(bv_i, 5123, len(idx), "SCALAR")
        else:
            bv_i = add_bv(idx.astype("<u4").tobytes(), 34963)
            acc_i = add_acc(bv_i, 5125, len(idx), "SCALAR")
        primitives.append((m, acc_p, acc_n, acc_u, acc_i))

    # Materials & textures/images
    images = []
    textures = []
    materials = []
    img_cache = {}

    def add_image_file(path, name):
        if path in img_cache:
            return img_cache[path]
        pil = Image.open(path)
        has_alpha = False
        if pil.mode in ("RGBA", "LA", "PA"):
            has_alpha = pil.getchannel("A").getextrema()[0] < 255
        if has_alpha:
            buf = io.BytesIO()
            pil.save(buf, format="PNG", optimize=True, compress_level=9)
            data = buf.getvalue()
            mime = "image/png"
        else:
            rgb = pil.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=82, optimize=False, progressive=False, subsampling=0)
            data = buf.getvalue()
            mime = "image/jpeg"
            assert b"\xff\xc2" not in data, f"SOF2 in {path}"
        bv = add_bv(data)
        images.append({"bufferView": bv, "mimeType": mime, "name": name})
        textures.append({"sampler": 0, "source": len(images) - 1})
        img_cache[path] = len(textures) - 1
        return len(textures) - 1

    for m, acc_p, acc_n, acc_u, acc_i in primitives:
        info = load_texture_for_material(m)
        mat = {"name": m, "doubleSided": True}
        if info["kind"] == "solid":
            rgb = info["rgb"]
            mat["pbrMetallicRoughness"] = {
                "baseColorFactor": [float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0],
                "metallicFactor": float(info["metal"]),
                "roughnessFactor": float(info["rough"]),
            }
        elif info["kind"] == "tex":
            ti = add_image_file(info["path"], os.path.splitext(os.path.basename(info["path"]))[0])
            mat["doubleSided"] = bool(info.get("doubleSided", False)) or (info.get("mode") == "mask")
            mat["pbrMetallicRoughness"] = {
                "baseColorTexture": {"index": ti},
                "metallicFactor": float(info["metal"]),
                "roughnessFactor": float(info["rough"]),
            }
            if info.get("mode") == "mask":
                mat["alphaMode"] = "MASK"
                mat["alphaCutoff"] = 0.45
        else:  # pbr
            di = add_image_file(info["diff"], "diff_" + m)
            pmr = {"baseColorTexture": {"index": di},
                   "metallicFactor": float(info["metallic"]),
                   "roughnessFactor": float(info["roughness"])}
            mat["pbrMetallicRoughness"] = pmr
            if info["nor"]:
                ni = add_image_file(info["nor"], "nor_" + m)
                mat["normalTexture"] = {"index": ni, "scale": float(info["nor_strength"])}
        materials.append(mat)

    mesh_prims = []
    for pi, (m, acc_p, acc_n, acc_u, acc_i) in enumerate(primitives):
        mesh_prims.append({
            "attributes": {"POSITION": acc_p, "NORMAL": acc_n, "TEXCOORD_0": acc_u},
            "indices": acc_i,
            "material": pi,
        })

    while cur_len % 4 != 0:
        bin_parts.append(b"\x00")
        cur_len += 1
    bin_blob = b"".join(bin_parts)

    gltf = {
        "asset": {"version": "2.0", "generator": "DriveSim-PureGLB-1.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": LID, "mesh": 0}],
        "meshes": [{"name": LID + "_Mesh", "primitives": mesh_prims}],
        "materials": materials,
        "textures": textures,
        "images": images,
        "accessors": accessors,
        "bufferViews": bufferViews,
        "samplers": [{"magFilter": 9729, "minFilter": 9987}],
        "buffers": [{"byteLength": len(bin_blob)}],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    total = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    print(f"[PURE] total={total/1048576.0:.3f} MiB (json={len(json_bytes)/1048576.0:.3f}, bin={len(bin_blob)/1048576.0:.3f}, imgs={len(images)}, mats={len(materials)}, prims={len(mesh_prims)})")
    assert total <= int(2.50 * 1048576), f"Exceeds 2.50 MiB: {total/1048576.0:.3f}"
    tmp = OUT_GLB + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_blob), 0x004E4942))
        f.write(bin_blob)
    os.replace(tmp, OUT_GLB)
    print(f"[PURE] wrote {OUT_GLB} in {time.time()-t0:.1f}s")

    # Validate hard gates
    sys.path.insert(0, REDZONE_DIR)
    import redzone_common as rc
    ok_rc, rep_rc = rc.validate_glb_hard_gates(OUT_GLB, max_mib=2.50)
    print(f"[PURE] validate_glb_hard_gates ok={ok_rc} errors={rep_rc['errors']}")
    if not ok_rc:
        raise RuntimeError(f"Hard gate failure: {rep_rc['errors']}")

    # Write manifest
    total_verts = sum(len(prim_data[m]["pos"]) for m in mats_sorted if len(prim_data[m]["pos"]))
    total_tris = sum(len(prim_data[m]["idx"]) // 3 for m in mats_sorted if len(prim_data[m]["pos"]))
    manifest = {
        "id": LID,
        "module": "mz_street_furniture",
        "title": "Baunatal Red-Zone German Street Furniture & Urban Micro-Props",
        "anchor_xz": [ANCHOR_XZ[0], ANCHOR_XZ[1]],
        "anchor_y": round(exact_ay, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(total / 1048576.0, 4),
        "counts": counts,
        "total_items": len(items),
        "vertices": total_verts,
        "triangles": total_tris,
        "items": items,
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print(f"[PURE] manifest written: {MANIFEST_JSON}")


if __name__ == "__main__":
    main()
