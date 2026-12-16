#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_pole_dedup_and_roadblocks.py -- Read-only global audit of ALL deployed
Baunatal Red-Zone GLBs and collision boxes across ALL 12 FSB tiles including
(399, 400).

Outputs:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/global_pole_dedup_and_roadblock_audit.json

Reports:
  1. Every duplicate lamp/pole pair < 3.0 m apart (exact GLB, node/component
     name, world (x, z), height, materials, distance) with a deterministic
     surgical-removal recommendation (keep taller/primary, remove duplicate).
  2. Every roadblock collision box intersecting live GM_ASPHALT (12-tile exact
     FSB check) with center_on_asphalt, asphalt_samples_hit, hit_points,
     source collision file, and surgical action.

Strictly read-only (does NOT modify any GLB or landmarks.json). Strictly ASCII.
"""
import gzip
import json
import math
import os
import struct
import sys
import time
from collections import defaultdict
import numpy as np

OUT_PATH = (
    "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/"
    "global_pole_dedup_and_roadblock_audit.json"
)

BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
LANDMARKS_JSON = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks.json")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
REDZONE_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_redzone_v300")
COLLISION_DIR = os.path.join(REDZONE_DIR, "collision_boxes")
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
CROSS_DIR = os.path.join(REDZONE_DIR, "microzones", "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx

# ALL 12 red-zone FSB tiles including (399, 400)
TILES12 = [
    (399, 398), (399, 399), (399, 400),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]


def load_glb_components(path):
    """Parse GLB into primitives with node names, world positions, welded components."""
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) < 20 or raw[:4] != b"glTF":
        return []
    jlen, _ = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8", errors="replace"))
    bin_off = 20 + jlen
    bin_data = b""
    if bin_off + 8 <= len(raw):
        blen, btype = struct.unpack_from("<II", raw, bin_off)
        if btype == 0x004E4942:
            bin_data = raw[bin_off + 8:bin_off + 8 + blen]

    accessors = gltf.get("accessors", [])
    bvs = gltf.get("bufferViews", [])
    mats = gltf.get("materials", [])
    meshes = gltf.get("meshes", [])
    nodes = gltf.get("nodes", [])
    comp_map = {5120: np.int8, 5121: np.uint8, 5122: np.int16,
                5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    nc_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

    def read_acc(idx):
        acc = accessors[idx]
        bv = bvs[acc["bufferView"]]
        off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
        cnt = int(acc["count"])
        dt = np.dtype(comp_map[acc["componentType"]]).newbyteorder("<")
        nc = nc_map[acc["type"]]
        stride = int(bv.get("byteStride", 0))
        esz = dt.itemsize * nc
        if stride and stride != esz:
            out = np.empty((cnt, nc), dtype=dt)
            for i in range(cnt):
                out[i] = np.frombuffer(bin_data, dtype=dt, count=nc, offset=off + i * stride)
            return out
        return np.frombuffer(bin_data, dtype=dt, count=cnt * nc, offset=off).reshape(cnt, nc)

    def node_mat(nd):
        if "matrix" in nd:
            return np.array(nd["matrix"], dtype=np.float64).reshape(4, 4).T
        t = np.array(nd.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64)
        q = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
        s = np.array(nd.get("scale", [1.0, 1.0, 1.0]), dtype=np.float64)
        x, y, z, w = [float(v) for v in q]
        n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
        x, y, z, w = x / n, y / n, z / n, w / n
        R = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ], dtype=np.float64)
        m = np.eye(4, dtype=np.float64)
        m[:3, :3] = R * s[None, :]
        m[:3, 3] = t
        return m

    children = set()
    for nd in nodes:
        for ch in nd.get("children", []):
            children.add(ch)
    roots = [i for i in range(len(nodes)) if i not in children] or list(range(len(nodes)))

    prims = []
    boxes_min = [math.inf] * 3
    boxes_max = [-math.inf] * 3

    def walk(ni, pm, pname):
        nd = nodes[ni]
        nm = nd.get("name") or pname or f"node_{ni}"
        wm = pm @ node_mat(nd)
        if "mesh" in nd and nd["mesh"] < len(meshes):
            mesh = meshes[nd["mesh"]]
            Rm = wm[:3, :3]; tm = wm[:3, 3]
            for pj in mesh.get("primitives", []):
                attrs = pj.get("attributes", {})
                if "POSITION" not in attrs:
                    continue
                pos = read_acc(attrs["POSITION"]).astype(np.float64)
                if pos.ndim == 1:
                    pos = pos.reshape(-1, 3)
                pos = pos @ Rm.T + tm[None, :]
                if len(pos) == 0:
                    continue
                lo = pos.min(axis=0); hi = pos.max(axis=0)
                for k in range(3):
                    boxes_min[k] = min(boxes_min[k], float(lo[k]))
                    boxes_max[k] = max(boxes_max[k], float(hi[k]))
                if "indices" in pj:
                    idx = read_acc(pj["indices"]).reshape(-1).astype(np.int32)
                else:
                    idx = np.arange(len(pos), dtype=np.int32)
                nt = (len(idx) // 3) * 3
                tris = idx[:nt].reshape(-1, 3)
                mi = pj.get("material", -1)
                mname = mats[mi].get("name", f"mat_{mi}") if 0 <= mi < len(mats) else f"mat_{mi}"
                prims.append({"node_name": nm, "mesh_name": mesh.get("name", ""), "mat": mname, "pos": pos, "tris": tris})
        for ch in nd.get("children", []):
            walk(ch, wm, nm)

    ident = np.eye(4, dtype=np.float64)
    for r in roots:
        walk(r, ident, nodes[r].get("name", f"node_{r}"))

    if not prims:
        return None
    all_pos = np.vstack([p["pos"] for p in prims])
    tri_list, tri_mat, vert_mat, vert_node = [], [], [], []
    offset = 0
    for p in prims:
        tri_list.append(p["tris"] + offset)
        tri_mat.append(np.full(len(p["tris"]), p["mat"], dtype=object))
        vert_mat.append(np.full(len(p["pos"]), p["mat"], dtype=object))
        vert_node.append(np.full(len(p["pos"]), p["node_name"], dtype=object))
        offset += len(p["pos"])
    all_tris = np.vstack(tri_list)
    box = [boxes_min[0], boxes_min[1], boxes_min[2], boxes_max[0], boxes_max[1], boxes_max[2]]
    return {
        "box": box,
        "all_pos": all_pos,
        "all_tris": all_tris,
        "tri_mat": np.concatenate(tri_mat),
        "vert_mat": np.concatenate(vert_mat),
        "vert_node": np.concatenate(vert_node),
    }


def find_components(wpos, tris, weld_cell=0.15):
    n = len(wpos)
    if n == 0:
        return np.zeros(0, dtype=np.int32), 0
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

    # 1) Spatial weld
    inv = 1.0 / weld_cell
    buckets = {}
    quant = np.floor(wpos * inv).astype(np.int64)
    for i in range(n):
        kx, ky, kz = int(quant[i, 0]), int(quant[i, 1]), int(quant[i, 2])
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    lst = buckets.get((kx + dx, ky + dy, kz + dz))
                    if lst:
                        px, py, pz = wpos[i, 0], wpos[i, 1], wpos[i, 2]
                        for j in lst:
                            if abs(px - wpos[j, 0]) < weld_cell and abs(py - wpos[j, 1]) < weld_cell and abs(pz - wpos[j, 2]) < weld_cell:
                                union(i, j)
        buckets.setdefault((kx, ky, kz), []).append(i)
    # 2) Triangle edges
    for a, b, c in tris:
        union(int(a), int(b))
        union(int(b), int(c))
    roots = np.array([find(i) for i in range(n)], dtype=np.int32)
    uniq, labels = np.unique(roots, return_inverse=True)
    return labels.astype(np.int32), len(uniq)


def compute_placement(entry, local_box, hgt_fn):
    dx, dy = float(entry["x"]), float(entry["z"])
    y_off = float(entry.get("yOffset", 0.0))
    yaw_deg = float(entry.get("yawDeg", 0.0))
    yaw = math.radians(yaw_deg)
    scale = float(entry.get("scale", 1.0))
    ga = entry.get("groundAnchor")
    if isinstance(ga, list) and len(ga) >= 2:
        ground_y = hgt_fn(float(ga[0]), float(ga[1]))
    else:
        ground_y = hgt_fn(dx, dy)
    c, s = math.cos(yaw), math.sin(yaw)
    return {"x": dx, "z": dy, "ground_y": ground_y, "y_offset": y_off,
            "yaw": yaw, "scale": scale, "cos": c, "sin": s}


def model_to_world(pos, pl):
    sc = pl["scale"]
    lx = pos[:, 0] * sc; ly = pos[:, 1] * sc; lz = pos[:, 2] * sc
    c, s = pl["cos"], pl["sin"]
    wx = pl["x"] + lx * c + lz * s
    wy = pl["ground_y"] + pl["y_offset"] + ly
    wz = pl["z"] - lx * s + lz * c
    return np.column_stack([wx, wy, wz])


def main():
    t0 = time.time()
    print("[audit] Loading 12-tile exact FSB index (including 399,400)...", flush=True)
    idx12 = fx.ExactFSBIndex(tiles=TILES12)
    hgt_fn = idx12.hgt_at
    print(f"[audit] 12-tile FSB loaded: tris={len(idx12.tris)} in {time.time()-t0:.1f}s", flush=True)

    lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    entries = lm.get("buildings", [])

    red_entries = []
    seen_keys = set()
    for b in entries:
        bid = b.get("id", "")
        glb_rel = b.get("glb") or f"landmarks/{bid}.glb"
        bn = os.path.basename(glb_rel)
        if "_tree_" in bid or "tree_" in bn.lower():
            continue
        if not bid.startswith(("bz_", "uf", "zob_", "baunatal_", "theodor_heuss_allee", "w6")):
            continue
        glb_path = os.path.join(LANDMARKS_DIR, bn)
        if not os.path.exists(glb_path):
            continue
        key = (bid, bn, round(float(b["x"]), 2), round(float(b["z"]), 2))
        if key in seen_keys:
            continue
        seen_keys.add(key)
        ent = dict(b)
        ent["_glb_path"] = glb_path
        ent["_glb_bn"] = bn
        red_entries.append(ent)
    red_entries.sort(key=lambda e: e["id"])
    print(f"[audit] Deployed red-zone non-tree GLBs: {len(red_entries)}", flush=True)

    poles = []
    n_glb_loaded = 0
    for ei, ent in enumerate(red_entries):
        bid = ent["id"]
        g = load_glb_components(ent["_glb_path"])
        if g is None or len(g["all_pos"]) == 0:
            continue
        n_glb_loaded += 1
        pl = compute_placement(ent, g["box"], hgt_fn)
        wpos = model_to_world(g["all_pos"], pl)
        tris = g["all_tris"]
        comp_labels, n_comps = find_components(wpos, tris, weld_cell=0.15)
        order = np.argsort(comp_labels)
        sl = comp_labels[order]
        uniq, starts = np.unique(sl, return_index=True)
        v_mat = g["vert_mat"]
        v_node = g["vert_node"]

        for ci in range(len(uniq)):
            s0 = int(starts[ci])
            s1 = int(starts[ci + 1]) if ci + 1 < len(uniq) else len(wpos)
            vids = order[s0:s1]
            if len(vids) < 10:
                continue
            cp = wpos[vids]
            ymin, ymax = float(cp[:, 1].min()), float(cp[:, 1].max())
            h = ymax - ymin
            if h < 4.5:
                continue
            bot = cp[cp[:, 1] <= ymin + min(1.5, h * 0.35)]
            if len(bot) == 0:
                continue
            bw_x = float(bot[:, 0].max() - bot[:, 0].min())
            bw_z = float(bot[:, 2].max() - bot[:, 2].min())
            if max(bw_x, bw_z) <= 0.85:
                cx = float(0.5 * (bot[:, 0].min() + bot[:, 0].max()))
                cz = float(0.5 * (bot[:, 2].min() + bot[:, 2].max()))
                mats_c = sorted(set(str(v_mat[int(vids[min(len(vids) - 1, k * max(1, len(vids) // 8))])]) for k in range(9)))
                # node name from most bottom vertices
                node_names = sorted(set(str(v_node[int(v)]) for v in vids[::max(1, len(vids) // 16)]))
                poles.append({
                    "glb": bid,
                    "glb_bn": ent["_glb_bn"],
                    "node_name": node_names[0] if len(node_names) == 1 else ",".join(node_names[:3]),
                    "comp_id": int(uniq[ci]),
                    "x": round(cx, 2), "y": round(ymin, 2), "z": round(cz, 2),
                    "height_m": round(h, 2),
                    "materials": mats_c[:4],
                })
        if (ei + 1) % 20 == 0 or (ei + 1) == len(red_entries):
            print(f"[audit] {ei+1}/{len(red_entries)} GLBs scanned, poles={len(poles)} ({time.time()-t0:.1f}s)", flush=True)

    print(f"[audit] Tall thin poles (>4.5m, w<=0.85m) scanned: {len(poles)}", flush=True)

    # Spatial pairwise check < 3.0 m
    cell_p = 3.0
    grid = defaultdict(list)
    for i, p in enumerate(poles):
        grid[(int(math.floor(p["x"] / cell_p)), int(math.floor(p["z"] / cell_p)))].append(i)

    dup_pairs = []
    pair_seen = set()
    is_arch = lambda m: any(k in m for k in ("stucco", "fachwerk", "oak", "frame", "window", "brick", "klinker", "concrete", "trim", "balcony", "facade", "wood"))
    is_lamp_mat = lambda m: any(k in m for k in ("galv", "steel", "metal", "anthracite", "lamp", "sign", "pole", "curb"))

    for (gx, gz), idxs in grid.items():
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                other = grid.get((gx + dx, gz + dz))
                if not other:
                    continue
                for i in idxs:
                    for j in other:
                        if j <= i:
                            continue
                        key = (i, j)
                        if key in pair_seen:
                            continue
                        pair_seen.add(key)
                        pi, pj = poles[i], poles[j]
                        dist = math.hypot(pi["x"] - pj["x"], pi["z"] - pj["z"])
                        if dist >= 3.0:
                            continue
                        if pi["glb"] == pj["glb"] and pi["comp_id"] == pj["comp_id"]:
                            continue
                        # Keep dual-post gantry/identical-split filter consistent with Gate 5,
                        # but still list all true duplicate pairs < 3.0m except same-height <0.9m splits
                        mat_i = " ".join(pi["materials"]).lower()
                        mat_j = " ".join(pj["materials"]).lower()
                        if pi["glb"] == pj["glb"] and is_arch(mat_i) and is_arch(mat_j) and not is_lamp_mat(mat_i):
                            continue
                        same_height_split = (dist < 0.9 and abs(pi["height_m"] - pj["height_m"]) < 0.6)
                        same_h_30 = (dist < 3.0 and abs(pi["height_m"] - pj["height_m"]) < 0.4)
                        # Decide keep/remove: prefer taller/main lamp, cross-GLB prefer new microzone or taller; same GLB higher comp_id
                        if pi["glb"] == pj["glb"]:
                            keep_is_a = (pi["height_m"] >= pj["height_m"]) or (abs(pi["height_m"] - pj["height_m"]) < 0.1 and pi["comp_id"] < pj["comp_id"])
                        else:
                            # cross-GLB: keep the one with higher pole/lamp material specificity or newer
                            keep_is_a = (pi["height_m"] >= pj["height_m"])
                        keep_p, rem_p = (pi, pj) if keep_is_a else (pj, pi)
                        dup_pairs.append({
                            "dist_m": round(dist, 2),
                            "sector": (int(math.floor(rem_p["x"] / 500.0)), int(math.floor(rem_p["z"] / 500.0)) + 400),
                            "same_glb": pi["glb"] == pj["glb"],
                            "same_height_split_lt_0_9m": same_height_split,
                            "gantry_like_lt_3m_same_h": same_h_30,
                            "pole_a": {"glb": pi["glb"], "node": pi["node_name"], "comp_id": pi["comp_id"], "x": pi["x"], "z": pi["z"], "height_m": pi["height_m"], "materials": pi["materials"]},
                            "pole_b": {"glb": pj["glb"], "node": pj["node_name"], "comp_id": pj["comp_id"], "x": pj["x"], "z": pj["z"], "height_m": pj["height_m"], "materials": pj["materials"]},
                            "surgical_action": {
                                "keep_glb": keep_p["glb"], "keep_comp_id": keep_p["comp_id"], "keep_xz": [keep_p["x"], keep_p["z"]],
                                "remove_glb": rem_p["glb"], "remove_node": rem_p["node_name"], "remove_comp_id": rem_p["comp_id"], "remove_xz": [rem_p["x"], rem_p["z"]],
                            },
                        })
    dup_pairs.sort(key=lambda x: x["dist_m"])

    # By GLB summary
    dup_by_glb = defaultdict(int)
    for dp in dup_pairs:
        rem = dp["surgical_action"]["remove_glb"]
        dup_by_glb[rem] += 1
    # Also count total involvements
    involv_by_glb = defaultdict(int)
    for dp in dup_pairs:
        involv_by_glb[dp["pole_a"]["glb"]] += 1
        involv_by_glb[dp["pole_b"]["glb"]] += 1

    print(f"[audit] Duplicate pole pairs < 3.0m: {len(dup_pairs)} (closest={dup_pairs[0]['dist_m'] if dup_pairs else None}m)", flush=True)

    # ==========================================================================
    # ROADBLOCK COLLISION BOXES intersecting live GM_ASPHALT (all 12 tiles)
    # ==========================================================================
    print("[audit] Auditing collision boxes against 12-tile GM_ASPHALT...", flush=True)
    master_path = os.path.join(COLLISION_DIR, "baunatal_redzone_master_collisions.json")
    cdata = json.load(open(master_path, "r", encoding="utf-8"))
    boxes = cdata.get("boxes", [])
    # Also track which sector file owns each box
    box_source_file = {}
    for cf in sorted(os.listdir(COLLISION_DIR)):
        if not cf.endswith("_collisions.json") or cf == "baunatal_redzone_master_collisions.json":
            continue
        try:
            cd = json.load(open(os.path.join(COLLISION_DIR, cf), "r", encoding="utf-8"))
            for bx in cd.get("boxes", []):
                box_source_file[bx.get("id", "")] = cf
        except Exception:
            pass

    roadblocks = []
    for bx in boxes:
        kind = str(bx.get("kind", "")).lower()
        if kind in ("pipe", "cable", "line"):
            continue
        cx, cz = float(bx["cx"]), float(bx["cz"])
        L, W = float(bx["length"]), float(bx["width"])
        yaw = math.radians(float(bx.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)
        hit_pts = []
        center_hit = False
        # Sample 3x3 interior points (plus dense edge/center check for small boxes)
        for fu in (0.0, -0.3, 0.3):
            for fv in (0.0, -0.3, 0.3):
                u, v = fu * L, fv * W
                wx = cx + u * ca + v * sa
                wz = cz - u * sa + v * ca
                if idx12.has_asphalt(wx, wz):
                    hit_pts.append([round(wx, 2), round(wz, 2)])
                    if fu == 0.0 and fv == 0.0:
                        center_hit = True
        if hit_pts:
            roadblocks.append({
                "id": bx.get("id", "?"),
                "kind": bx.get("kind", "?"),
                "source_collision_file": box_source_file.get(bx.get("id", ""), "unknown"),
                "cx": round(cx, 2), "cz": round(cz, 2),
                "length": round(L, 2), "width": round(W, 2),
                "yawDeg": round(float(bx.get("yawDeg", 0.0)), 2),
                "height": round(float(bx.get("height", 0.0)), 2),
                "center_on_asphalt": center_hit,
                "asphalt_samples_hit": len(hit_pts),
                "asphalt_samples_total": 9,
                "hit_points": hit_pts[:9],
                "surgical_action": "DELETE_OR_TRIM_OFF_ASPHALT" if center_hit else "TRIM_OVERHANG_OFF_ASPHALT",
            })
    roadblocks.sort(key=lambda r: (-int(r["center_on_asphalt"]), -r["asphalt_samples_hit"], r["id"]))
    print(f"[audit] Total collision boxes: {len(boxes)} | Roadblocks intersecting GM_ASPHALT: {len(roadblocks)} (center on asphalt={sum(1 for r in roadblocks if r['center_on_asphalt'])})", flush=True)

    # Also verify tile (399, 400) coverage explicitly
    tile_399_400_boxes = [r for r in roadblocks if r["cx"] < 0 and r["cz"] > 0]
    tile_399_400_poles = [p for p in poles if p["x"] < 0 and p["z"] > 0]

    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "tiles_checked": TILES12,
        "tiles_checked_count": len(TILES12),
        "includes_tile_399_400": True,
        "glbs_scanned": n_glb_loaded,
        "tall_poles_scanned": len(poles),
        "duplicate_pole_pairs_lt_3m": len(dup_pairs),
        "closest_pole_pair_m": dup_pairs[0]["dist_m"] if dup_pairs else None,
        "duplicate_pairs_same_glb": sum(1 for d in dup_pairs if d["same_glb"]),
        "duplicate_pairs_cross_glb": sum(1 for d in dup_pairs if not d["same_glb"]),
        "duplicate_pairs_excluding_gantry_same_h": sum(1 for d in dup_pairs if not d["gantry_like_lt_3m_same_h"]),
        "dup_pairs_removal_count_by_glb": dict(sorted(dup_by_glb.items(), key=lambda kv: -kv[1])),
        "dup_pairs_involvement_by_glb": dict(sorted(involv_by_glb.items(), key=lambda kv: -kv[1])),
        "total_collision_boxes": len(boxes),
        "roadblock_boxes_count": len(roadblocks),
        "roadblock_boxes_center_on_asphalt": sum(1 for r in roadblocks if r["center_on_asphalt"]),
        "tile_399_400_poles_count": len(tile_399_400_poles),
        "tile_399_400_roadblocks_count": len(tile_399_400_boxes),
        "elapsed_sec": round(time.time() - t0, 1),
    }
    out = {
        "version": "1.0.0",
        "read_only_audit": True,
        "summary": summary,
        "duplicate_pole_pairs_lt_3m": dup_pairs,
        "roadblock_boxes_on_asphalt": roadblocks,
        "tile_399_400_entries": {
            "poles": tile_399_400_poles,
            "roadblocks": tile_399_400_boxes,
        },
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=True)
    print(f"[audit] Wrote {OUT_PATH} in {time.time()-t0:.1f}s", flush=True)

    # Print top summary
    print("\n=== GLOBAL POLE DEDUP & ROADBLOCK AUDIT SUMMARY ===")
    print(f"  Tiles audited          : {len(TILES12)} (incl. 399,400)")
    print(f"  GLBs audited           : {n_glb_loaded}")
    print(f"  Tall poles scanned     : {len(poles)}")
    print(f"  Dup pairs < 3.0 m      : {len(dup_pairs)} (closest={summary['closest_pole_pair_m']}m)")
    print(f"  Roadblock boxes        : {len(roadblocks)} (center on asphalt={summary['roadblock_boxes_center_on_asphalt']})")
    print(f"  Top removal GLBs       : {list(summary['dup_pairs_removal_count_by_glb'].items())[:12]}")
    print(f"  Top roadblocks         :")
    for rb in roadblocks[:10]:
        print(f"    - {rb['id']:34s} kind={rb['kind']:16s} ({rb['cx']:7.1f},{rb['cz']:7.1f}) center={rb['center_on_asphalt']} hits={rb['asphalt_samples_hit']}/9")


if __name__ == "__main__":
    main()
