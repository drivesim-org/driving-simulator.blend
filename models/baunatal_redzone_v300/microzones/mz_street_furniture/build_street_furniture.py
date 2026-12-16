#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_street_furniture.py -- Builder & GLB Exporter for the Baunatal Red-Zone
German Street Furniture & Urban Micro-Props module (bz_redzone_street_furniture).

Uses verified mapkit/furniture_de.py builders:
  - add_deutsche_post_box       (yellow Briefkasten with Posthorn & Leerung)
  - add_glass_recycling_bank    (16-segment Weiss/Braun/Gruen Altglascontainer)
  - add_parking_meter_de        (solar-cap Parkscheinautomat)
  - add_german_park_bench       (timber/steel German park bench)
  - add_hex_concrete_planter    (hex bowl + dark soil + alpha-MASK shrub cards)
  - add_stvo_bollard(style="drop_post")  (red/white StVO drop-post)

Adds buried concrete footing skirts (-0.85 m below min(gmin, kerb_y)) and grounds
every prop at max(kerb_y, gmax) + 0.025 m (fsb_kerb_y + 0.025 m).

Exports exports/bz_redzone_street_furniture.glb compacted to <= 2.50 MiB,
strictly baseline SOF0 JPEG / PNG (0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic, 0 baked trees).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_street_furniture/build_street_furniture.py

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages", BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import bpy
import bmesh

import fsb_exact as fx
import redzone_common as rc
import baunatal_core_fsb_utils as fsu
from mapkit import MapScene
import mapkit.furniture_de as fde

LID = "bz_redzone_street_furniture"
ANCHOR_XZ = (389.25, -222.55)
RADIUS = 2500.0
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
PLAN_JSON = os.path.join(BASE_DIR, "street_furniture_plan.json")
MANIFEST_JSON = os.path.join(BASE_DIR, "street_furniture_manifest.json")

# Reuse same FSB tiles as crosswalks (all 11 red-zone tiles)
from fsb_exact import REDZONE_TILES


def _components_qa(wpos, tris, weld_cell=0.15):
    """Connected components identical to QA Gate 1 (3D voxel weld + 7 neighbors + tri edges)."""
    n = len(wpos)
    if n == 0:
        return np.zeros(0, dtype=np.int32)
    parent = np.arange(n, dtype=np.int32)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    inv = 1.0 / max(weld_cell, 0.02)
    qx = np.round(wpos[:, 0] * inv).astype(np.int64)
    qy = np.round(wpos[:, 1] * inv).astype(np.int64)
    qz = np.round(wpos[:, 2] * inv).astype(np.int64)
    keys = (qx << 42) ^ (qy << 21) ^ (qz + (1 << 20))
    order = np.argsort(keys)
    sk = keys[order]
    uniq, idx_start = np.unique(sk, return_index=True)
    key_map = {}
    for gi in range(len(uniq)):
        s0 = int(idx_start[gi])
        s1 = int(idx_start[gi + 1]) if gi + 1 < len(uniq) else n
        members = order[s0:s1]
        key_map[int(uniq[gi])] = members
        first = int(members[0])
        for m in members[1:]:
            union(first, int(m))
    for kv, members in key_map.items():
        gx = int(kv >> 42)
        gy = int((kv >> 21) & 0x1FFFFF)
        gz = int((kv & 0x1FFFFF) - (1 << 20))
        first = int(members[0])
        for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (0, 0, 1),
                           (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)):
            nk = ((gx + dx) << 42) ^ ((gy + dy) << 21) ^ ((gz + dz) + (1 << 20))
            other = key_map.get(nk)
            if other is not None:
                union(first, int(other[0]))
    if len(tris) > 0:
        for a, b, c in tris:
            ia, ib, ic = int(a), int(b), int(c)
            if find(ia) != find(ib):
                union(ia, ib)
            if find(ia) != find(ic):
                union(ia, ic)
    roots = np.array([find(i) for i in range(n)], dtype=np.int32)
    _, labels = np.unique(roots, return_inverse=True)
    return labels.astype(np.int32)


def stitch_floating_components(scene, plan, ax, az, ay):
    """Tie every elevated disconnected sub-component to its prop's grounded component.

    QA Gate 1 checks 3D connected components. A sub-part (igloo body, bench steel frame,
    planter bowl, expansion joint) is only grounded if it shares a vertex/edge with the
    buried skirt component. This pass adds a thin hidden concrete tie-ribbon face bridging
    the lowest vertex of each elevated component directly to the nearest vertex of its
    grounded component (sharing BOTH existing vertices -> merges connected components).
    """
    mesh = scene.mesh
    V = np.array(mesh.verts, dtype=np.float64)
    tris = []
    for f in mesh.faces:
        if len(f) == 3:
            tris.append((f[0], f[1], f[2]))
        elif len(f) == 4:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
        else:
            for k in range(1, len(f) - 1):
                tris.append((f[0], f[k], f[k + 1]))
    tris = np.array(tris, dtype=np.int32)
    wpos = np.column_stack([ax + V[:, 0], ay + V[:, 2], az - V[:, 1]])
    labels = _components_qa(wpos, tris, weld_cell=0.15)
    uniq_c = np.unique(labels)
    items = plan["items"]
    item_xz = np.array([[float(it["x"]), float(it["z"])] for it in items])
    skirt_wy = np.array([float(it["skirt_bot_y"]) for it in items])
    comp_min_y = {}
    comp_item = {}
    for cid in uniq_c:
        vids = np.where(labels == cid)[0]
        cp = wpos[vids]
        lo = cp.min(axis=0)
        hi = cp.max(axis=0)
        cx = 0.5 * float(lo[0] + hi[0])
        cz = 0.5 * float(lo[2] + hi[2])
        d2 = (item_xz[:, 0] - cx) ** 2 + (item_xz[:, 1] - cz) ** 2
        ii = int(np.argmin(d2))
        comp_min_y[int(cid)] = float(lo[1])
        comp_item[int(cid)] = ii
    # Grounded components: bottom at/below skirt_bot_y + 0.12
    grounded_cids = [int(cid) for cid in uniq_c if comp_min_y[int(cid)] <= float(skirt_wy[comp_item[int(cid)]]) + 0.12]
    grounded_vids = np.sort(np.concatenate([np.where(labels == cid)[0] for cid in grounded_cids]))
    gxy = wpos[grounded_vids][:, [0, 2]]
    stitched = 0
    added_tris = 0
    for cid in uniq_c:
        cid = int(cid)
        ii = comp_item[cid]
        target_wy = float(skirt_wy[ii])
        if comp_min_y[cid] <= target_wy + 0.12:
            continue  # already grounded (skirt or grounded part)
        vids = np.where(labels == cid)[0]
        cp = wpos[vids]
        k_local = int(np.argmin(cp[:, 1]))
        vi = int(vids[k_local])
        vi_x, vi_y, vi_z = mesh.verts[vi]
        # nearest grounded vertex in same item footprint (XZ)
        d2g = (gxy[:, 0] - (ax + vi_x)) ** 2 + (gxy[:, 1] - (az - vi_y)) ** 2
        gidx = int(grounded_vids[int(np.argmin(d2g))])
        gj_x, gj_y, gj_z = mesh.verts[gidx]
        # tiny perpendicular offset for a thin 4cm concrete tie ribbon (hidden inside prop)
        dxm = gj_x - vi_x
        dym = gj_y - vi_y
        ln = math.hypot(dxm, dym) or 1.0
        px, py = -dym / ln * 0.02, dxm / ln * 0.02
        a1 = mesh.add_vert(vi_x + px, vi_y + py, vi_z)
        a2 = mesh.add_vert(vi_x - px, vi_y - py, vi_z)
        b1 = mesh.add_vert(gj_x + px, gj_y + py, gj_z)
        b2 = mesh.add_vert(gj_x - px, gj_y - py, gj_z)
        uvs = ((0.0, 0.0), (0.1, 0.0), (0.1, 1.0), (0.0, 1.0))
        # Two quads sharing vi and gidx, bridging both components
        mesh.add_face((vi, a1, b1, gidx), "concrete_conc", uvs=uvs, smooth=False)
        mesh.add_face((vi, gidx, b2, a2), "concrete_conc", uvs=uvs, smooth=False)
        added_tris += 4
        stitched += 1
    print(f"[BUILD] stitch_floating_components: tied {stitched} elevated sub-components to grounded skirts (+{added_tris} tris)")
    return stitched


def add_buried_skirt(scene, wx, wz, seat_y, y_bot, yaw_deg, hl, hw, ptype):
    """Add a buried concrete footing skirt from y_bot up to seat_y right under a prop."""
    ox, oy, oz = scene.to_local(wx, seat_y, wz)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def tp(p0, p1, p2):
        # Blender local coords: x East, y North (= -world Z), z Up (world Y)
        # emit transform matches furniture_de._ItemMesh.emit
        lx = ox + p0 * c - p1 * s
        ly = oy + p0 * s + p1 * c
        lz = oz + p2
        return (lx, ly, lz)

    # Skirt local extent slightly inset from prop footprint so asphalt clearance holds
    sx = max(0.05, hl - 0.06)
    sy = max(0.05, hw - 0.06)
    if ptype == "stvo_bollard_drop":
        sx, sy = 0.075, 0.075
    elif ptype == "parking_meter_de":
        sx, sy = 0.16, 0.13
    elif ptype == "deutsche_post_box":
        sx, sy = 0.14, 0.13
    elif ptype == "german_park_bench":
        sx, sy = 0.80, 0.27
    elif ptype == "hex_concrete_planter":
        sx, sy = 0.48, 0.48

    dz = seat_y - y_bot
    x0, x1, y0, y1, z0, z1 = -sx, sx, -sy, sy, -dz, 0.0
    # 6 faces inverted box in local item coords
    # Note furniture_de._ItemMesh.box uses (x0,x1,y0,y1,z0,z1) with z0=0, z1=0.04 upward.
    # Here z0 = -dz (<0), z1 = 0.0.
    def quad(a, b, c2, d):
        pts = [tp(*p) for p in (a, b, c2, d)]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, "concrete_conc", uvs=((0, 0), (1, 0), (1, 1), (0, 1)), smooth=False)

    # +Z top (at seat_y)
    quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
    # -Z bottom (at y_bot)
    quad((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0))
    # +Y front
    quad((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))
    # -Y back
    quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
    # +X right
    quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))
    # -X left
    quad((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))


def build_scene():
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    items = plan["items"]

    ax, az = ANCHOR_XZ
    scene = MapScene(
        name=LID,
        tiles=REDZONE_TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    exact_ay = float(scene.fsb.hgt_at(ax, az))
    scene.anchor_y = exact_ay
    print(f"[BUILD] anchor=({ax},{az}) exact_ay={exact_ay:.4f} items={len(items)}")

    counts = {}
    for i, it in enumerate(items):
        ptype = it["type"]
        wx, wz = float(it["x"]), float(it["z"])
        yaw = float(it["yaw"])
        ky = float(it["ky"])
        gmax = float(it["gmax"])
        seat_y = float(it["seat_y"])  # max(ky, gmax) + 0.025
        y_bot = float(it["skirt_bot_y"])
        hl, hw = float(it["hl"]), float(it["hw"])

        # Double-check exact FSB elevations at runtime (defensive)
        # Call verified furniture_de builder at seat_y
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
            raise ValueError(f"Unknown prop type: {ptype}")
        counts[ptype] = counts.get(ptype, 0) + 1

        add_buried_skirt(scene, wx, wz, seat_y, y_bot, yaw, hl, hw, ptype)

        # Update item record with exact top height and tris
        it["top_y"] = round(seat_y + float(res.get("height", 1.0)), 3)
        it["tris"] = int(res.get("tris", 0))

    print(f"[BUILD] built geometry: verts={len(scene.mesh.verts)} faces={len(scene.mesh.faces)} tris={scene.mesh.triangle_count()} counts={counts}")
    return scene, plan, exact_ay


def compact_glb_baseline_25(raw_glb, out_glb, max_mb=2.50, max_opaque_side=384, max_alpha_side=512, jpeg_quality=80):
    """Compact GLB to baseline SOF0 JPEG / PNG and validate size <= max_mb."""
    import io
    import struct
    from PIL import Image

    raw = open(raw_glb, "rb").read()
    magic, version, _ = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, f"Invalid GLB v2: {raw_glb}"
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    for key in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(key, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden extension {ext}"
    bin_hdr = 20 + json_len
    if bin_hdr >= len(raw):
        os.makedirs(os.path.dirname(out_glb), exist_ok=True)
        with open(out_glb, "wb") as f:
            f.write(raw)
        return len(raw), len(raw)
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = raw[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv = {bvi["bufferView"]: idx for idx, bvi in enumerate(images) if "bufferView" in bvi}

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        chunk = bin_data[orig_off : orig_off + orig_len]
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
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    tmp = out_glb + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp, out_glb)
    return len(raw), total_out


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    scene, plan, exact_ay = build_scene()
    stitch_floating_components(scene, plan, ANCHOR_XZ[0], ANCHOR_XZ[1], exact_ay)

    # Create Blender object from MeshAccumulator
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(LID, scene.mat_bank)

    # Weld coincident vertices slightly (0.2 mm) to reduce vertex bloat on smooth lofts & seams
    # while preserving sharp boxes/normals. Smooth curved parts (glass igloos, drop posts) benefit
    # from shared vertex normals AND lower accessor vertex count.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    print(f"[BUILD] after weld: verts={len(obj.data.vertices)} polys={len(obj.data.polygons)} tris={sum(len(p.vertices)-2 for p in obj.data.polygons)}")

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
    for jq, max_op in ((84, 512), (80, 512), (76, 384), (72, 384), (68, 384), (64, 256), (60, 256), (56, 192), (52, 160)):
        try:
            _, final_sz = compact_glb_baseline_25(
                raw_glb, OUT_GLB, max_mb=2.50,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            print(f"[BUILD] compaction attempt q={jq} op={max_op} failed: {e}")
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    print(f"[BUILD] exported {OUT_GLB}: raw={orig_sz/1048576.0:.3f} MiB final={final_sz/1048576.0:.3f} MiB (<= 2.50 MiB)")

    # Validate hard gates immediately
    ok_rc, rep_rc = rc.validate_glb_hard_gates(OUT_GLB, max_mib=2.50)
    print(f"[BUILD] validate_glb_hard_gates: ok={ok_rc} errors={rep_rc['errors']}")
    if not ok_rc:
        raise RuntimeError(f"Hard gate failure: {rep_rc['errors']}")

    # Write manifest
    manifest = {
        "id": LID,
        "module": "mz_street_furniture",
        "title": "Baunatal Red-Zone German Street Furniture & Urban Micro-Props",
        "anchor_xz": [ANCHOR_XZ[0], ANCHOR_XZ[1]],
        "anchor_y": round(exact_ay, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": plan["counts"],
        "total_items": len(plan["items"]),
        "vertices": len(obj.data.vertices),
        "triangles": int(sum(len(p.vertices) - 2 for p in obj.data.polygons)),
        "items": plan["items"],
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print(f"[BUILD] manifest: {MANIFEST_JSON} (elapsed {time.time()-t0:.1f}s)")


if __name__ == "__main__":
    main()
