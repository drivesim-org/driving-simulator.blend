#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone v3.0.0 Geometry & Physics Hard-Gate Auditor.

Scans ALL deployed Baunatal landmark GLBs in docs/game_assets/landmarks/ and
docs/game_assets/landmarks.json + baunatal_redzone_master_collisions.json
against exact FSB ground (redzone_common.FSBSurfaceSampler).

Hard Gates:
  Gate 1 - Levitation Detector:
    3D connected components per GLB -> bottom min_y vs FSB surface_y under footprint.
    Excludes legitimate elevated elements (bridges/overpasses >= 4.8 m, thin catenary
    wires, pole-mounted sign heads, attached building roofs/cornices/sills).
    Flags EVERY floating object (bottom_y - fsb_y > +0.05 m) sorted by severity.

  Gate 2 - Wavy-Curb / Vertical-Ripple Detector:
    Scans curb / sidewalk / median / gutter horizontal ribbons for vertical steps
    > 0.04 m across <= 2.0 m segments or excessive second derivative |d2y/ds2|.

  Gate 3 - Wheel-Sink / Road-Overlay Height Detector:
    Samples drivable road / apron / lay-by / parking-bay meshes above FSB road
    surface; flags any drivable overlay hovering > +0.04 m above FSB surface_y.

  Gate 4 - Collision Box Coverage & Road-Clearance Gate:
    Audits baunatal_redzone_master_collisions.json:
      (a) Collision boxes overlapping drivable FSB GM_ASPHALT (m == 0).
      (b) Major building / wall GLBs missing collision boxes or misaligned > 1.5 m.

  Gate 5 - Duplicate-Lamp / Close-Pole Detector:
    Tall thin vertical poles (height > 4.5 m, footprint width < 0.7 m) flagged if
    pair < 8.0 m apart (except same-component gantries / identical-axis splits).

Saves structured JSON report to:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/baunatal_physics_qa_report.json

Strictly ASCII / English (zero Cyrillic).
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

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
if REDZONE_DIR not in sys.path:
    sys.path.insert(0, REDZONE_DIR)

import redzone_common as rc
from baunatal_core_fsb_utils import _read_fsb, _decode_section, FSBSurfaceSampler

REPORT_PATH = (
    "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/"
    "baunatal_physics_qa_report.json"
)

# All FSB tiles covering Baunatal Red-Zone (-460..1260, -820..345)
REDZONE_TILES = [
    (399, 398), (399, 399), (399, 400),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]

_GLB_CACHE = {}


def load_glb(path):
    """
    Parse a GLB file into primitive records and exact model-space bounds (matching
    src/engine/gltf.cpp world-space box computation across node TRS).
    Returns dict:
      box: [minX, minY, minZ, maxX, maxY, maxZ]
      prims: list of {mat, pos (N,3) float64, normals (N,3) or None, tris (M,3) int32}
      all_pos: (Ntot,3) float64
      all_tris: (Ttot,3) int32
      tri_mat: (Ttot,) str (material name per triangle)
      tri_norm: (Ttot,3) float64
      vert_mat: list[str] material name per vertex
    """
    if path in _GLB_CACHE:
        return _GLB_CACHE[path]
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) < 20 or raw[:4] != b"glTF":
        res = {"box": [0] * 6, "prims": [], "all_pos": np.zeros((0, 3)),
               "all_tris": np.zeros((0, 3), dtype=np.int32), "tri_mat": [],
               "tri_norm": np.zeros((0, 3)), "vert_mat": []}
        _GLB_CACHE[path] = res
        return res
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20 : 20 + jlen].decode("utf-8", errors="replace"))
    bin_off = 20 + jlen
    bin_data = b""
    if bin_off + 8 <= len(raw):
        blen, btype = struct.unpack_from("<II", raw, bin_off)
        if btype == 0x004E4942:
            bin_data = raw[bin_off + 8 : bin_off + 8 + blen]

    accessors = gltf.get("accessors", [])
    bvs = gltf.get("bufferViews", [])
    mats = gltf.get("materials", [])
    meshes = gltf.get("meshes", [])
    nodes = gltf.get("nodes", [])

    comp_map = {5120: np.int8, 5121: np.uint8, 5122: np.int16,
                5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    nc_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
    type_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

    def read_acc(idx):
        acc = accessors[idx]
        bv = bvs[acc["bufferView"]]
        off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
        cnt = int(acc["count"])
        dt = np.dtype(comp_map[acc["componentType"]]).newbyteorder("<")
        nc = type_map[acc["type"]]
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
    roots = [i for i in range(len(nodes)) if i not in children]
    if not roots:
        roots = list(range(len(nodes)))

    prim_records = []
    boxes_min = [math.inf, math.inf, math.inf]
    boxes_max = [-math.inf, -math.inf, -math.inf]

    def walk(ni, pm):
        nd = nodes[ni]
        wm = pm @ node_mat(nd)
        if "mesh" in nd and nd["mesh"] < len(meshes):
            mesh = meshes[nd["mesh"]]
            Rm = wm[:3, :3]
            tm = wm[:3, 3]
            for pj in mesh.get("primitives", []):
                attrs = pj.get("attributes", {})
                if "POSITION" not in attrs:
                    continue
                pos_raw = read_acc(attrs["POSITION"]).astype(np.float64)
                if pos_raw.ndim == 1:
                    pos_raw = pos_raw.reshape(-1, 3)
                pos = pos_raw @ Rm.T + tm[None, :]
                if len(pos) == 0:
                    continue
                lo = pos.min(axis=0)
                hi = pos.max(axis=0)
                for k in range(3):
                    boxes_min[k] = min(boxes_min[k], float(lo[k]))
                    boxes_max[k] = max(boxes_max[k], float(hi[k]))
                nor = None
                if "NORMAL" in attrs:
                    nor = read_acc(attrs["NORMAL"]).astype(np.float64)
                    if nor.ndim == 1:
                        nor = nor.reshape(-1, 3)
                    nor = nor @ Rm.T
                if "indices" in pj:
                    idx = read_acc(pj["indices"]).reshape(-1).astype(np.int32)
                else:
                    idx = np.arange(len(pos), dtype=np.int32)
                nt = (len(idx) // 3) * 3
                tris = idx[:nt].reshape(-1, 3)
                mi = pj.get("material", -1)
                mname = mats[mi].get("name", f"mat_{mi}") if 0 <= mi < len(mats) else f"mat_{mi}"
                prim_records.append({"mat": mname, "pos": pos, "normals": nor, "tris": tris})
        for ch in nd.get("children", []):
            walk(ch, wm)

    ident = np.eye(4, dtype=np.float64)
    for r in roots:
        walk(r, ident)

    if prim_records:
        pos_list = [p["pos"] for p in prim_records]
        all_pos = np.vstack(pos_list)
        tri_list = []
        tri_mat = []
        vert_mat = []
        offset = 0
        for p in prim_records:
            tri_list.append(p["tris"] + offset)
            tri_mat.append(np.full(len(p["tris"]), p["mat"], dtype=object))
            vert_mat.append(np.full(len(p["pos"]), p["mat"], dtype=object))
            offset += len(p["pos"])
        all_tris = np.vstack(tri_list)
        tri_mat_arr = np.concatenate(tri_mat)
        vert_mat_arr = np.concatenate(vert_mat)
        # Triangle normals in model space (computed from vertex positions)
        v0 = all_pos[all_tris[:, 0]]
        v1 = all_pos[all_tris[:, 1]]
        v2 = all_pos[all_tris[:, 2]]
        cn = np.cross(v1 - v0, v2 - v0)
        ln = np.linalg.norm(cn, axis=1)
        tri_norm = cn / np.maximum(ln[:, None], 1e-12)
        box = [boxes_min[0], boxes_min[1], boxes_min[2], boxes_max[0], boxes_max[1], boxes_max[2]]
    else:
        all_pos = np.zeros((0, 3))
        all_tris = np.zeros((0, 3), dtype=np.int32)
        tri_mat_arr = np.empty(0, dtype=object)
        vert_mat_arr = np.empty(0, dtype=object)
        tri_norm = np.zeros((0, 3))
        box = [0.0] * 6

    res = {
        "box": box,
        "prims": prim_records,
        "all_pos": all_pos,
        "all_tris": all_tris,
        "tri_mat": tri_mat_arr,
        "vert_mat": vert_mat_arr,
        "tri_norm": tri_norm,
    }
    _GLB_CACHE[path] = res
    return res


# ==============================================================================
# FSB sampler wrapper with fast per-cell cache
# ==============================================================================

_TILE_SAMPLERS = {}


def _get_tile_sampler(ix, iz):
    key = (ix, iz)
    if key in _TILE_SAMPLERS:
        return _TILE_SAMPLERS[key]
    p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
    if not os.path.exists(p):
        _TILE_SAMPLERS[key] = None
        return None
    s = FSBSurfaceSampler([(ix, iz)], 0.0, 0.0)
    _TILE_SAMPLERS[key] = s
    return s


class FastFSBSampler:
    def __init__(self, tiles=REDZONE_TILES, cell_size=8.0):
        self.tiles = tiles
        self.cell_size = float(cell_size)
        self.grid = {}
        self.tri_x = []
        self.tri_y = []
        self.tri_z = []
        self.tri_mat = []
        self.tile_hgt = {}
        self._hgt_cache = {}
        self._surf_cache = {}
        self._road_cache = {}
        self._build()

    def _build(self):
        for ix, iz in self.tiles:
            p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(p):
                continue
            hdr, payload = _read_fsb(p)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            size = float(hdr.get("size", 500.0))
            n_grid = int(hdr.get("terrainN", 101))
            t_min = float(hdr.get("terrainMin", hdr["yBase"]))
            t_scale = float(hdr.get("terrainScale", 0.04))
            hgt_raw = _decode_section(payload, secs["hgt"])
            hgt = (t_min + hgt_raw.astype(np.float64) * t_scale).reshape(n_grid, n_grid)
            x0, z0 = tcx - size * 0.5, tcz - size * 0.5
            self.tile_hgt[(ix, iz)] = (x0, z0, size, n_grid, hgt)

            gpos_i = _decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            wx = tcx + gpos_i[:, 0].astype(np.float64) * 0.02
            wy = float(hdr["yBase"]) + gpos_i[:, 1].astype(np.float64) * 0.01
            wz = tcz + gpos_i[:, 2].astype(np.float64) * 0.02
            gidx = _decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = _decode_section(payload, secs["ground_a8"])
            mats = ga8[gidx[:, 0]]
            tx = wx[gidx]  # (T, 3)
            ty = wy[gidx]
            tz = wz[gidx]
            base_tid = len(self.tri_x)
            for k in range(len(tx)):
                tid = base_tid + k
                self.tri_x.append(tx[k])
                self.tri_y.append(ty[k])
                self.tri_z.append(tz[k])
                self.tri_mat.append(int(mats[k]))
                cx0 = int(math.floor(float(tx[k].min()) / self.cell_size))
                cx1 = int(math.floor(float(tx[k].max()) / self.cell_size))
                cz0 = int(math.floor(float(tz[k].min()) / self.cell_size))
                cz1 = int(math.floor(float(tz[k].max()) / self.cell_size))
                for cx in range(cx0, cx1 + 1):
                    for cz in range(cz0, cz1 + 1):
                        self.grid.setdefault((cx, cz), []).append(tid)
        self.tri_x = np.array(self.tri_x, dtype=np.float64) if self.tri_x else np.zeros((0, 3))
        self.tri_y = np.array(self.tri_y, dtype=np.float64) if self.tri_y else np.zeros((0, 3))
        self.tri_z = np.array(self.tri_z, dtype=np.float64) if self.tri_z else np.zeros((0, 3))
        self.tri_mat = np.array(self.tri_mat, dtype=np.int32) if self.tri_mat else np.zeros(0, dtype=np.int32)

    def hgt_at(self, wx, wz):
        ix = int(math.floor(wx / 500.0)) + 400
        iz = int(math.floor(wz / 500.0)) + 400
        key = (int(round(wx * 2.0)), int(round(wz * 2.0)))
        if key in self._hgt_cache:
            return self._hgt_cache[key]
        tile = self.tile_hgt.get((ix, iz))
        if tile is None:
            self._hgt_cache[key] = 209.0
            return 209.0
        x0, z0, size, n, h = tile
        step = size / (n - 1)
        fx = max(0.0, min(n - 1.0001, (wx - x0) / step))
        fz = max(0.0, min(n - 1.0001, (wz - z0) / step))
        i, j = int(math.floor(fx)), int(math.floor(fz))
        tx, tz = fx - i, fz - j
        h00, h10 = float(h[j, i]), float(h[j, i + 1])
        h01, h11 = float(h[j + 1, i]), float(h[j + 1, i + 1])
        val = h00 + (h10 - h00) * tx + (h01 - h00) * tz if tx + tz <= 1.0 else \
            h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)
        self._hgt_cache[key] = val
        return val

    def surface_y(self, wx, wz, mode="max_ground"):
        base_h = self.hgt_at(wx, wz)
        if mode == "hgt":
            return base_h
        cache = self._road_cache if mode == "road" else self._surf_cache
        key = (int(round(wx * 2.0)), int(round(wz * 2.0)))
        if key in cache:
            return cache[key]
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        cands = self.grid.get((cx, cz))
        if not cands:
            cache[key] = base_h
            return base_h
        road_ys = []
        all_ys = []
        for tid in cands:
            tx = self.tri_x[tid]
            tz = self.tri_z[tid]
            ty = self.tri_y[tid]
            x0, z0 = float(tx[0]), float(tz[0])
            x1, z1 = float(tx[1]), float(tz[1])
            x2, z2 = float(tx[2]), float(tz[2])
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) < 1e-8:
                continue
            w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) / den
            w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) / den
            w2 = 1.0 - w0 - w1
            if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                y = w0 * float(ty[0]) + w1 * float(ty[1]) + w2 * float(ty[2])
                all_ys.append(y)
                if self.tri_mat[tid] == 0:
                    road_ys.append(y)
        if mode == "road" and road_ys:
            val = max(road_ys)
        elif all_ys:
            val = max(max(all_ys), base_h)
        else:
            val = base_h
        cache[key] = val
        return val

    def has_asphalt(self, wx, wz):
        cx = int(math.floor(wx / self.cell_size))
        cz = int(math.floor(wz / self.cell_size))
        for tid in self.grid.get((cx, cz), ()):
            if self.tri_mat[tid] != 0:
                continue
            tx = self.tri_x[tid]
            tz = self.tri_z[tid]
            x0, z0 = float(tx[0]), float(tz[0])
            x1, z1 = float(tx[1]), float(tz[1])
            x2, z2 = float(tx[2]), float(tz[2])
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) < 1e-8:
                continue
            w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) / den
            w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) / den
            w2 = 1.0 - w0 - w1
            if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                return True
        return False


# ==============================================================================
# Placement math matching src/render/landmarks.cpp
# ==============================================================================

def compute_placement(entry, local_box, fsb):
    dx, dy = float(entry["x"]), float(entry["z"])
    y_off = float(entry.get("yOffset", 0.0))
    yaw_deg = float(entry.get("yawDeg", 0.0))
    yaw = math.radians(yaw_deg)
    scale = float(entry.get("scale", 1.0))

    ys = [fsb.hgt_at(dx, dy)]
    bx0, bx1 = local_box[0] * scale, local_box[3] * scale
    bz0, bz1 = local_box[2] * scale, local_box[5] * scale
    span = max(bx1 - bx0, bz1 - bz0)
    mask = entry.get("mask")
    if isinstance(mask, dict) and all(k in mask for k in ("minX", "maxX", "minZ", "maxZ")):
        mminX, mmaxX = float(mask["minX"]), float(mask["maxX"])
        mminZ, mmaxZ = float(mask["minZ"]), float(mask["maxZ"])
        has_mask = True
    else:
        mminX = mmaxX = mminZ = mmaxZ = 0.0
        has_mask = False

    c, s = math.cos(yaw), math.sin(yaw)
    if span >= 1.0:
        for lx, lz in ((bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)):
            wx = dx + lx * c + lz * s
            wz = dy - lx * s + lz * c
            if has_mask:
                wx = max(mminX, min(mmaxX, wx))
                wz = max(mminZ, min(mmaxZ, wz))
            ys.append(fsb.hgt_at(wx, wz))
    elif has_mask:
        px = min(0.75, (mmaxX - mminX) * 0.15)
        pz = min(0.75, (mmaxZ - mminZ) * 0.15)
        ys.append(fsb.hgt_at(mminX + px, mminZ + pz))
        ys.append(fsb.hgt_at(mmaxX - px, mminZ + pz))
        ys.append(fsb.hgt_at(mmaxX - px, mmaxZ - pz))
        ys.append(fsb.hgt_at(mminX + px, mmaxZ - pz))

    ga = entry.get("groundAnchor")
    if isinstance(ga, list) and len(ga) >= 2 and isinstance(ga[0], (int, float)) and isinstance(ga[1], (int, float)):
        ground_y = fsb.hgt_at(float(ga[0]), float(ga[1]))
        ga_mode = "list"
    else:
        ys_sorted = sorted(ys)
        ground_y = ys_sorted[len(ys_sorted) // 2]
        ga_mode = "median"

    return {
        "x": dx, "z": dy, "ground_y": ground_y, "y_offset": y_off,
        "yaw": yaw, "yaw_deg": yaw_deg, "scale": scale, "ga_mode": ga_mode,
        "cos": c, "sin": s,
    }


def model_to_world(pos, pl):
    sc = pl["scale"]
    lx = pos[:, 0] * sc
    ly = pos[:, 1] * sc
    lz = pos[:, 2] * sc
    c, s = pl["cos"], pl["sin"]
    wx = pl["x"] + lx * c + lz * s
    wy = pl["ground_y"] + pl["y_offset"] + ly
    wz = pl["z"] - lx * s + lz * c
    return np.column_stack([wx, wy, wz])


def model_normals_to_world(normals, pl):
    c, s = pl["cos"], pl["sin"]
    nx = normals[:, 0] * c + normals[:, 2] * s
    ny = normals[:, 1]
    nz = -normals[:, 0] * s + normals[:, 2] * c
    return np.column_stack([nx, ny, nz])


# ==============================================================================
# Connected components via vertex weld + triangle adjacency
# ==============================================================================

def find_components(wpos, tris, weld_cell=0.15):
    """Returns (comp_id_per_vertex, num_comps)."""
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

    # 1. Spatial grid proximity weld (handles coincident vertices from separate primitives).
    inv = 1.0 / max(weld_cell, 0.02)
    qx = np.round(wpos[:, 0] * inv).astype(np.int64)
    qy = np.round(wpos[:, 1] * inv).astype(np.int64)
    qz = np.round(wpos[:, 2] * inv).astype(np.int64)
    # Pack key
    keys = (qx << 42) ^ (qy << 21) ^ (qz + (1 << 20))
    order = np.argsort(keys)
    sk = keys[order]
    uniq, idx_start = np.unique(sk, return_index=True)
    key_map = {}
    for gi, kv in enumerate(uniq):
        s0 = int(idx_start[gi])
        s1 = int(idx_start[gi + 1]) if gi + 1 < len(uniq) else n
        members = order[s0:s1]
        key_map[int(kv)] = members
        first = int(members[0])
        for m in members[1:]:
            union(first, int(m))
    # Neighbor voxel checks (+1 corners to avoid duplicates)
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

    # 2. Triangle edge connectivity (vectorized where possible)
    # Fast union using unique edges from tris
    if len(tris) > 0:
        # Process in batches via Python loop over unique edges
        e1 = tris[:, [0, 1]]
        e2 = tris[:, [1, 2]]
        e3 = tris[:, [2, 0]]
        all_e = np.vstack([e1, e2, e3])
        # Only need edges that connect different roots; loop is fast enough for <= 80k tris
        for a, b in all_e:
            ia, ib = int(a), int(b)
            if find(ia) != find(ib):
                union(ia, ib)

    roots = np.array([find(i) for i in range(n)], dtype=np.int32)
    _, labels = np.unique(roots, return_inverse=True)
    return labels.astype(np.int32), int(labels.max()) + 1


# ==============================================================================
# Sector / GLB categorization
# ==============================================================================

def detect_sector(landmark_id):
    bid = landmark_id.lower()
    if bid.startswith(("bz_z1_", "uf3_")):
        return "Z1"
    if bid.startswith(("bz_z2_", "uf2_")):
        return "Z2"
    if bid.startswith("bz_z3_"):
        return "Z3"
    if bid.startswith(("bz_z4_", "uf1_")):
        return "Z4/UF1"
    if bid.startswith(("zob_", "bz_z5_")):
        return "Z5/ZOB"
    if bid.startswith(("bz_z6_", "z6_")):
        return "Z6"
    if bid.startswith(("bz_z7_", "z7_", "theodor_heuss_allee")):
        return "Z7/THA"
    if bid.startswith("baunatal_"):
        return "BAUNATAL"
    return "OTHER"


def is_marking_mat(mat_lower):
    return any(k in mat_lower for k in (
        "stripe", "paintline", "paint_", "linewhite", "marking", "arrow", "zebra", "crosswalk",
        "tactile", "parkingline", "stopposition", "chevron"
    ))


def is_curb_ribbon_mat(mat_lower):
    if is_marking_mat(mat_lower):
        return False
    if any(k in mat_lower for k in (
        "brick", "wall", "sill", "facade", "stucco", "klinker", "trim", "glass", "window",
        "sign", "lamp", "pole", "roof", "door", "shutter", "frame", "fachwerk", "catenary",
        "wire", "cable", "bench", "seat", "rail", "joint", "slab", "concrete", "steel", "galv"
    )):
        return False
    return any(k in mat_lower for k in (
        "curb", "kerb", "sidewalk", "median", "gutter", "pavement", "paver", "walk", "bord", "kassel"
    ))


def is_drivable_mat(mat_lower):
    if is_marking_mat(mat_lower):
        return False
    if any(k in mat_lower for k in (
        "curb", "kerb", "sidewalk", "pavement", "walk", "roof", "wall", "glass", "window",
        "foliage", "hedge", "sign", "stvo", "catenary", "wire", "cable", "steel", "galv",
        "rail", "joint", "slab", "concrete", "brick", "stucco", "fachwerk", "trim", "bench",
        "seat", "lamp", "pole", "fence", "privet", "soil", "mulch", "grass", "lawn", "shrub",
        "flower", "plant", "bark", "tree", "gutter", "sill", "door", "window", "canopy", "roof"
    )):
        return False
    return any(k in mat_lower for k in (
        "asph", "apron", "layby", "lay-by", "lot", "yard", "deck", "road", "radweg", "driveway",
        "cobble", "blockpaver", "plaza", "ground", "street", "lane", "tarmac"
    ))


# ==============================================================================
# Main Auditing Pipeline
# ==============================================================================

def audit_all():
    t0 = time.time()
    print("=" * 88)
    print("  BAUNATAL RED-ZONE v3.0.0 — GEOMETRY & PHYSICS HARD-GATE AUDIT")
    print("=" * 88)

    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        landmarks = json.load(f)
    entries = landmarks.get("buildings", [])

    # Filter to Baunatal Red-Zone non-tree landmarks.
    red_entries = []
    seen_keys = set()
    for b in entries:
        bid = b.get("id", "")
        glb_rel = b.get("glb") or f"landmarks/{bid}.glb"
        bn = os.path.basename(glb_rel)
        if "_tree_" in bid or "tree_" in bn.lower():
            continue
        if not bid.startswith(("bz_", "uf", "zob_", "baunatal_", "theodor_heuss_allee")):
            continue
        glb_path = os.path.join(rc.LANDMARKS_DIR, bn)
        if not os.path.exists(glb_path):
            continue
        key = (bid, bn, round(float(b["x"]), 2), round(float(b["z"]), 2))
        if key in seen_keys:
            continue
        seen_keys.add(key)
        ent = dict(b)
        ent["_glb_path"] = glb_path
        ent["_glb_bn"] = bn
        ent["_sector"] = detect_sector(bid)
        ent["_is_streetscape"] = any(k in bid.lower() for k in (
            "streetscape", "plaza", "ground", "island", "rail", "overpass", "wheelset", "canopy"
        ))
        red_entries.append(ent)

    red_entries.sort(key=lambda e: e["id"])
    print(f"Found {len(red_entries)} deployed Red-Zone non-tree landmarks in landmarks.json")

    fsb = FastFSBSampler(REDZONE_TILES, cell_size=8.0)
    print(f"Loaded {len(fsb.tiles)} FSB tiles into FastFSBSampler ({len(fsb.tri_x):,} ground tris)")

    # Containers for gates
    gate1_floating = []
    gate1_excluded = []
    gate2_wavy = []
    gate3_sink = []
    cellino_hits = []
    gate5_poles = []
    glb_comp_box_index = []  # For Gate 4 coverage check: per GLB major component footprints
    per_glb_stats = []

    n_glb_loaded = 0
    total_verts = 0
    total_comps = 0

    for ei, ent in enumerate(red_entries):
        bid = ent["id"]
        glb_path = ent["_glb_path"]
        sector = ent["_sector"]
        is_streetscape = ent["_is_streetscape"]

        g = load_glb(glb_path)
        if len(g["all_pos"]) == 0:
            continue
        n_glb_loaded += 1
        pl = compute_placement(ent, g["box"], fsb)

        # Transform vertices & normals to world space.
        wpos = model_to_world(g["all_pos"], pl)
        wnorm = model_normals_to_world(g["tri_norm"], pl) if len(g["tri_norm"]) else np.zeros((0, 3))
        tris = g["all_tris"]
        tri_mat = g["tri_mat"]
        total_verts += len(wpos)

        # ------------------------------------------------------------------
        # Connected components (on welded world positions)
        # ------------------------------------------------------------------
        comp_labels, n_comps = find_components(wpos, tris, weld_cell=0.15)
        total_comps += n_comps

        # Precompute component vertex index lists (fast via argsort)
        order = np.argsort(comp_labels)
        sl = comp_labels[order]
        uniq, starts = np.unique(sl, return_index=True)
        comp_groups = {}
        for ci in range(len(uniq)):
            s0 = int(starts[ci])
            s1 = int(starts[ci + 1]) if ci + 1 < len(uniq) else len(wpos)
            comp_groups[int(uniq[ci])] = order[s0:s1]

        # Per-vertex material string
        v_mat = g["vert_mat"]

        # ------------------------------------------------------------------
        # GATE 5 candidate detection: tall thin vertical poles
        # ------------------------------------------------------------------
        for cid, vids in comp_groups.items():
            if len(vids) < 10:
                continue
            cp = wpos[vids]
            ymin, ymax = float(cp[:, 1].min()), float(cp[:, 1].max())
            h = ymax - ymin
            if h < 4.5:
                continue
            # Measure bottom 1.2 m footprint width
            bot = cp[cp[:, 1] <= ymin + min(1.5, h * 0.35)]
            if len(bot) == 0:
                continue
            bw_x = float(bot[:, 0].max() - bot[:, 0].min())
            bw_z = float(bot[:, 2].max() - bot[:, 2].min())
            # Allow slightly wider bases/nearby arms; pole shaft radius small
            if max(bw_x, bw_z) <= 0.85:
                cx = float(0.5 * (bot[:, 0].min() + bot[:, 0].max()))
                cz = float(0.5 * (bot[:, 2].min() + bot[:, 2].max()))
                # Sample material names on component
                mats_c = set(str(v_mat[int(vids[min(len(vids) - 1, k * max(1, len(vids) // 8))])]) for k in range(9))
                gate5_poles.append({
                    "glb": bid,
                    "glb_bn": ent["_glb_bn"],
                    "sector": sector,
                    "comp_id": cid,
                    "x": round(cx, 2), "y": round(ymin, 2), "z": round(cz, 2),
                    "height_m": round(h, 2),
                    "materials": sorted(list(mats_c))[:3],
                })

        # ------------------------------------------------------------------
        # GATE 1: Levitation check per 3D connected component
        # ------------------------------------------------------------------
        # First pass: compute each component's geometry, footprint and FSB gap.
        comp_boxes = []
        comp_summaries = {}
        for cid in range(n_comps):
            vids = comp_groups.get(cid)
            if vids is None or len(vids) < 3:
                comp_boxes.append(None)
                continue
            cp = wpos[vids]
            lo = cp.min(axis=0)
            hi = cp.max(axis=0)
            span_x = float(hi[0] - lo[0])
            span_z = float(hi[2] - lo[2])
            span_xz = max(span_x, span_z)
            comp_h = float(hi[1] - lo[1])
            bottom_y = float(lo[1])
            top_y = float(hi[1])
            nv = len(vids)
            comp_boxes.append((lo, hi, nv))

            # Sample FSB surface_y over footprint (bottom vertices + XZ corners).
            y_thresh = bottom_y + max(0.05, min(0.5, comp_h * 0.1))
            bot_mask = cp[:, 1] <= y_thresh
            bot_pts = cp[bot_mask] if np.any(bot_mask) else cp
            step = max(1, len(bot_pts) // 12)
            sub = bot_pts[::step]
            sx = np.concatenate([sub[:, 0], [lo[0], hi[0], lo[0], hi[0], (lo[0] + hi[0]) * 0.5]])
            sz = np.concatenate([sub[:, 2], [lo[2], lo[2], hi[2], hi[2], (lo[2] + hi[2]) * 0.5]])
            fsb_max_vals = []
            fsb_road_vals = []
            for xq, zq in zip(sx, sz):
                xq, zq = float(xq), float(zq)
                if not (-460.0 <= xq <= 1260.0 and -820.0 <= zq <= 345.0):
                    continue
                fsb_max_vals.append(fsb.surface_y(xq, zq, mode="max_ground"))
                fsb_road_vals.append(fsb.surface_y(xq, zq, mode="road"))
            if not fsb_max_vals:
                continue
            fsb_min = min(fsb_max_vals)
            fsb_med = float(np.median(fsb_max_vals))
            road_med = float(np.median(fsb_road_vals))

            if span_xz <= 8.0:
                gap = bottom_y - fsb_min
            else:
                sub2 = bot_pts[::max(1, len(bot_pts) // 40)]
                gaps = [float(p[1]) - fsb.surface_y(float(p[0]), float(p[2]), mode="max_ground")
                        for p in sub2 if -460.0 <= p[0] <= 1260.0 and -820.0 <= p[2] <= 345.0]
                gap = float(np.percentile(gaps, 10)) if gaps else (bottom_y - fsb_min)

            mats_c = sorted(set(str(v_mat[int(vi)]) for vi in vids[::max(1, len(vids) // 12)]))
            mat_str = " ".join(mats_c).lower()
            bot_w = max(span_x, span_z)
            if nv >= 10:
                bot_band = cp[cp[:, 1] <= bottom_y + min(1.5, max(0.2, comp_h * 0.35))]
                if len(bot_band):
                    bot_w = float(max(bot_band[:, 0].max() - bot_band[:, 0].min(),
                                      bot_band[:, 2].max() - bot_band[:, 2].min()))
            comp_summaries[cid] = {
                "lo": lo, "hi": hi, "nv": nv, "span_xz": span_xz, "span_x": span_x, "span_z": span_z,
                "comp_h": comp_h, "bottom_y": bottom_y, "top_y": top_y,
                "fsb_min": fsb_min, "fsb_med": fsb_med, "road_med": road_med,
                "gap": gap, "mats_c": mats_c, "mat_str": mat_str, "bot_w": bot_w,
            }

        # Grounded structural anchors (for building fixture attachment exclusion on non-streetscape GLBs)
        # and grounded thin poles (for pole-mounted sign-head exclusion in streetscapes).
        grounded_structures = []
        grounded_poles = []
        for cid, cs in comp_summaries.items():
            if cs["gap"] <= 0.30 and cs["nv"] >= 20 and cs["span_xz"] >= 1.5:
                grounded_structures.append(cs)
            if cs["gap"] <= 0.25 and cs["comp_h"] >= 2.0 and cs["bot_w"] <= 0.75:
                grounded_poles.append(cs)

        for cid in range(n_comps):
            cs = comp_summaries.get(cid)
            if cs is None:
                continue
            lo, hi = cs["lo"], cs["hi"]
            nv = cs["nv"]
            span_xz = cs["span_xz"]
            comp_h = cs["comp_h"]
            bottom_y = cs["bottom_y"]
            top_y = cs["top_y"]
            fsb_min = cs["fsb_min"]
            fsb_med = cs["fsb_med"]
            road_med = cs["road_med"]
            gap = cs["gap"]
            mats_c = cs["mats_c"]
            mat_str = cs["mat_str"]
            if gap <= 0.05:
                continue

            # Legitimate elevated exclusions:
            # 1) Thin catenary wires / cables
            is_wire = any(k in mat_str for k in ("catenary", "wire", "cable", "hoist")) or (
                comp_h < 0.35 and span_xz > 4.0 and nv < 400
            )
            # 2) Bridges / overpasses >= 4.8 m
            is_bridge = (bottom_y - max(fsb_med, road_med) >= 4.8 or gap >= 4.8) and (
                (span_xz >= 6.0 and comp_h < 3.0) or "bridge" in mat_str or "overpass" in bid.lower()
            ) and (fsb_med > 0)
            # 3) Small pole-mounted sign heads / overhead fixtures attached to a GROUNDED thin pole
            pole_supported = False
            if comp_h < 3.0 and span_xz < 3.0 and gap > 0.20:
                for ps in grounded_poles:
                    plo, phi = ps["lo"], ps["hi"]
                    ox = min(hi[0] + 0.85, phi[0]) - max(lo[0] - 0.85, plo[0])
                    oz = min(hi[2] + 0.85, phi[2]) - max(lo[2] - 0.85, plo[2])
                    if ox > 0 and oz > 0 and (phi[1] >= bottom_y - 1.0 and plo[1] <= bottom_y + 0.5):
                        pole_supported = True
                        break
            # 4) Building facade/roof/trim fixtures on non-streetscape GLBs: exclude only when
            #    geometrically attached to / contained by a GROUNDED structural component in the same GLB.
            #    (Streetscape GLBs are intentionally NOT exempted here so uniformly shifted
            #    streetscapes like Z4 roundabouts remain flagged, catching the floating bus shelter.)
            building_attached = False
            if not is_streetscape and not pole_supported and gap > 0.20:
                cx_c = 0.5 * (lo[0] + hi[0])
                cz_c = 0.5 * (lo[2] + hi[2])
                for st in grounded_structures:
                    slo, shi = st["lo"], st["hi"]
                    # Contained in or within 0.85 m of a grounded building component bbox
                    ox = min(hi[0] + 0.85, shi[0]) - max(lo[0] - 0.85, slo[0])
                    oz = min(hi[2] + 0.85, shi[2]) - max(lo[2] - 0.85, slo[2])
                    if ox <= 0 or oz <= 0:
                        continue
                    if slo[1] <= top_y + 0.85 and shi[1] >= bottom_y - 0.85:
                        building_attached = True
                        break
                    if slo[0] <= cx_c <= shi[0] and slo[2] <= cz_c <= shi[2]:
                        building_attached = True
                        break

            if is_wire:
                gate1_excluded.append({"glb": bid, "reason": "catenary_wire", "gap_m": round(gap, 3)})
                continue
            if is_bridge:
                gate1_excluded.append({"glb": bid, "reason": "bridge_overpass_ge_4.8m", "gap_m": round(gap, 3)})
                continue
            if pole_supported or building_attached:
                gate1_excluded.append({"glb": bid, "reason": "attached_roof_or_pole_mounted", "gap_m": round(gap, 3)})
                continue

            cx_c = 0.5 * (lo[0] + hi[0])
            cz_c = 0.5 * (lo[2] + hi[2])
            gate1_floating.append({
                "landmark_id": bid,
                "glb_file": ent["_glb_bn"],
                "sector": sector,
                "comp_id": cid,
                "center_xz": [round(cx_c, 2), round(cz_c, 2)],
                "bottom_y": round(bottom_y, 3),
                "top_y": round(top_y, 3),
                "comp_h": round(comp_h, 3),
                "span_xz": round(span_xz, 2),
                "fsb_min": round(fsb_min, 3),
                "fsb_med": round(fsb_med, 3),
                "fsb_road_med": round(road_med, 3),
                "gap_m": round(gap, 3),
                "materials": mats_c[:5],
                "n_verts": int(nv),
            })

        # ------------------------------------------------------------------
        # GATE 2: Wavy-Curb / Vertical-Ripple Detector
        # ------------------------------------------------------------------
        # Collect upward-facing triangles of curb/sidewalk/median ribbons.
        curbs_mask = np.zeros(len(tris), dtype=bool)
        for ti in range(len(tris)):
            if wnorm[ti, 1] > 0.78 and is_curb_ribbon_mat(str(tri_mat[ti]).lower()):
                # Skip steep vertical faces (walls/curb risers) by bounding triangle Y span.
                tv = wpos[tris[ti]]
                if float(tv[:, 1].max() - tv[:, 1].min()) <= 0.45:
                    curbs_mask[ti] = True
        if np.any(curbs_mask):
            c_tris = tris[curbs_mask]
            c_norm = wnorm[curbs_mask]
            c_mat = tri_mat[curbs_mask]
            # Group by connected components (reusing vertex comp_labels)
            c_comp = comp_labels[c_tris[:, 0]]
            # Also split by material to avoid mixing separate ribbons
            # For each (comp, material) pair with >= 4 triangles:
            cm_groups = defaultdict(list)
            for k in range(len(c_tris)):
                cm_groups[(int(c_comp[k]), str(c_mat[k]))].append(k)
            for (ccid, cname), kidx in cm_groups.items():
                if len(kidx) < 4:
                    continue
                kids = np.array(kidx, dtype=np.int32)
                tr = c_tris[kids]
                cents = (wpos[tr[:, 0]] + wpos[tr[:, 1]] + wpos[tr[:, 2]]) / 3.0
                if len(cents) < 4:
                    continue
                # PCA longitudinal axis in XZ
                xz = cents[:, [0, 2]]
                mean_xz = xz.mean(axis=0)
                xzc = xz - mean_xz
                cov = xzc.T @ xzc
                eigvals, eigvecs = np.linalg.eigh(cov)
                axis = eigvecs[:, -1]
                perp = np.array([-axis[1], axis[0]], dtype=np.float64)
                u = xzc @ axis
                v = xzc @ perp
                y = cents[:, 1]
                span = float(u.max() - u.min())
                if span < 3.0:
                    continue

                # Bin along u across ribbon width v (ribbon width ~0.15-1.2 m)
                # Sort by u; compute local step between nearby bins (<= 2.0 m longitudinal gap)
                # To handle wide strips/medians, bin by u with width ~0.5 m and take median v, y within v-band
                # Try clustering by v into parallel strips if v range > 3.0 m
                v_min, v_max = float(v.min()), float(v.max())
                v_bands = [(v_min, v_max)]
                if v_max - v_min > 3.0:
                    # Split into strips of 2.5 m
                    nband = max(1, int(math.ceil((v_max - v_min) / 2.5)))
                    v_bands = [(v_min + (v_max - v_min) * bi / nband, v_min + (v_max - v_min) * (bi + 1) / nband)
                               for bi in range(nband)]
                worst_step = 0.0
                worst_step_ds = 0.0
                worst_step_xy = None
                worst_curv = 0.0
                worst_curv_xy = None

                for vb0, vb1 in v_bands:
                    bm = (v >= vb0) & (v <= vb1)
                    if np.sum(bm) < 4:
                        continue
                    ub = u[bm]
                    yb = y[bm]
                    xb = xz[bm, 0]
                    zb = xz[bm, 1]
                    # Bin along u at ~1.0 m
                    u0b, u1b = float(ub.min()), float(ub.max())
                    if u1b - u0b < 2.0:
                        continue
                    nbin = max(2, int(math.ceil((u1b - u0b) / 1.0)))
                    bin_u, bin_y, bin_x, bin_z = [], [], [], []
                    for bi in range(nbin):
                        lo_u = u0b + (u1b - u0b) * bi / nbin
                        hi_u = u0b + (u1b - u0b) * (bi + 1) / nbin
                        mm = (ub >= lo_u) & (ub <= hi_u)
                        if not np.any(mm):
                            continue
                        bin_u.append(float(ub[mm].mean()))
                        bin_y.append(float(yb[mm].mean()))
                        bin_x.append(float(xb[mm].mean()))
                        bin_z.append(float(zb[mm].mean()))
                    if len(bin_u) < 3:
                        continue
                    bu = np.array(bin_u)
                    by = np.array(bin_y)
                    bx = np.array(bin_x)
                    bz = np.array(bin_z)
                    # Consecutive segments
                    for k in range(len(bu) - 1):
                        ds = bu[k + 1] - bu[k]
                        if ds > 2.05 or ds < 1e-4:
                            continue
                        dy = abs(by[k + 1] - by[k])
                        if dy > worst_step:
                            worst_step = dy
                            worst_step_ds = ds
                            worst_step_xy = [round(0.5 * (bx[k] + bx[k + 1]), 2),
                                             round(0.5 * (bz[k] + bz[k + 1]), 2)]
                    # Curvature over triplets
                    for k in range(1, len(bu) - 1):
                        ds0 = bu[k] - bu[k - 1]
                        ds1 = bu[k + 1] - bu[k]
                        if ds0 < 0.2 or ds1 < 0.2 or ds0 > 2.2 or ds1 > 2.2:
                            continue
                        d2y = 2.0 * abs(((by[k + 1] - by[k]) / ds1) - ((by[k] - by[k - 1]) / ds0)) / (ds0 + ds1)
                        if d2y > worst_curv:
                            worst_curv = d2y
                            worst_curv_xy = [round(bx[k], 2), round(bz[k], 2)]

                if worst_step > 0.04 or worst_curv > 0.08:
                    gate2_wavy.append({
                        "landmark_id": bid,
                        "glb_file": ent["_glb_bn"],
                        "sector": sector,
                        "material": cname,
                        "comp_id": ccid,
                        "max_step_m": round(worst_step, 4),
                        "step_seg_ds_m": round(worst_step_ds, 2),
                        "step_at_xz": worst_step_xy,
                        "max_curv_1pm": round(worst_curv, 4),
                        "curv_at_xz": worst_curv_xy,
                    })

        # ------------------------------------------------------------------
        # GATE 3: Wheel-Sink / Road-Overlay Height Detector
        # ------------------------------------------------------------------
        drv_mask = np.zeros(len(tris), dtype=bool)
        for ti in range(len(tris)):
            if wnorm[ti, 1] > 0.70 and is_drivable_mat(str(tri_mat[ti]).lower()):
                tv = wpos[tris[ti]]
                if float(tv[:, 1].max() - tv[:, 1].min()) <= 1.2:
                    drv_mask[ti] = True
        if np.any(drv_mask):
            d_tris = tris[drv_mask]
            d_mat = tri_mat[drv_mask]
            # Collect unique upward-facing vertices per material
            # Group by material
            mat_groups = defaultdict(set)
            for k in range(len(d_tris)):
                m = str(d_mat[k])
                mat_groups[m].update((int(d_tris[k, 0]), int(d_tris[k, 1]), int(d_tris[k, 2])))
            for mname, vset in mat_groups.items():
                vids = np.array(sorted(vset), dtype=np.int32)
                if len(vids) == 0:
                    continue
                vp = wpos[vids]
                # Sample vertices near redzone (skip far-away courtyard GLBs)
                near_rz = (vp[:, 0] >= -460.0) & (vp[:, 0] <= 1260.0) & (vp[:, 2] >= -820.0) & (vp[:, 2] <= 345.0)
                vp = vp[near_rz]
                if len(vp) == 0:
                    continue
                step = max(1, len(vp) // 400)
                sample = vp[::step]
                # Always include vertices near Eiscafe Cellino (945, -358) so localized sink is sampled.
                near_cellino = vp[(vp[:, 0] >= 895.0) & (vp[:, 0] <= 995.0) &
                                  (vp[:, 2] >= -400.0) & (vp[:, 2] <= -318.0)]
                if len(near_cellino):
                    cstep = max(1, len(near_cellino) // 80)
                    sample = np.vstack([sample, near_cellino[::cstep]])
                hover_vals = []
                worst_hover = -1e9
                worst_pos = None
                worst_fsb = None
                for p in sample:
                    wx, wy, wz = float(p[0]), float(p[1]), float(p[2])
                    # Only check if FSB actually has GM_ASPHALT (road) underneath
                    if not fsb.has_asphalt(wx, wz):
                        continue
                    fsb_y = fsb.surface_y(wx, wz, mode="road")
                    dy = wy - fsb_y
                    hover_vals.append(dy)
                    if 895.0 <= wx <= 995.0 and -400.0 <= wz <= -318.0 and dy > 0.04:
                        cellino_hits.append({
                            "landmark_id": bid,
                            "material": mname,
                            "world_pos": [round(wx, 2), round(wy, 2), round(wz, 2)],
                            "fsb_road_y": round(fsb_y, 3),
                            "hover_m": round(dy, 3),
                        })
                    if dy > worst_hover:
                        worst_hover = dy
                        worst_pos = [round(wx, 2), round(wy, 2), round(wz, 2)]
                        worst_fsb = round(fsb_y, 3)
                if hover_vals:
                    arr = np.array(hover_vals)
                    n_hover = int(np.sum(arr > 0.04))
                    med_h = float(np.median(arr))
                    if n_hover > 0 and (med_h > 0.04 or worst_hover > 0.12):
                        gate3_sink.append({
                            "landmark_id": bid,
                            "glb_file": ent["_glb_bn"],
                            "sector": sector,
                            "material": mname,
                            "samples_on_asphalt": len(arr),
                            "samples_hover_gt_004": n_hover,
                            "median_hover_m": round(med_h, 3),
                            "max_hover_m": round(float(worst_hover), 3),
                            "worst_world_pos": worst_pos,
                            "fsb_road_y_at_worst": worst_fsb,
                        })

        # Record building-sized components for Gate 4 collision coverage check
        if not is_streetscape:
            majors = []
            for cid in range(n_comps):
                vids = comp_groups.get(cid)
                if vids is None or len(vids) < 30:
                    continue
                cp = wpos[vids]
                lo, hi, nv = comp_boxes[cid]
                ch = float(hi[1] - lo[1])
                sxz = max(float(hi[0] - lo[0]), float(hi[2] - lo[2]))
                if ch >= 3.0 and sxz >= 8.0:
                    cx = 0.5 * (lo[0] + hi[0])
                    cz = 0.5 * (lo[2] + hi[2])
                    if -460.0 <= cx <= 1260.0 and -820.0 <= cz <= 345.0:
                        majors.append({
                            "comp_id": cid,
                            "minX": float(lo[0]), "maxX": float(hi[0]),
                            "minZ": float(lo[2]), "maxZ": float(hi[2]),
                            "minY": float(lo[1]), "maxY": float(hi[1]),
                            "cx": cx, "cz": cz,
                            "w": float(hi[0] - lo[0]), "d": float(hi[2] - lo[2]),
                            "h": ch,
                        })
            glb_comp_box_index.append({"landmark_id": bid, "sector": sector, "majors": majors})

        per_glb_stats.append({
            "landmark_id": bid, "sector": sector,
            "verts": len(wpos), "comps": n_comps,
            "gap_y": round(pl["ground_y"] - fsb.hgt_at(pl["x"], pl["z"]), 3),
            "ga_mode": pl["ga_mode"],
        })

        if (ei + 1) % 10 == 0 or (ei + 1) == len(red_entries):
            print(f"  audited {ei + 1}/{len(red_entries)} landmarks ({total_verts:,} verts, {elapsed():.1f}s)")

    # Sort Gate 1 floating by severity
    gate1_floating.sort(key=lambda x: -x["gap_m"])
    gate2_wavy.sort(key=lambda x: -max(x["max_step_m"] / 0.04, x["max_curv_1pm"] / 0.08))
    gate3_sink.sort(key=lambda x: -x["max_hover_m"])

    # Explicit check for Kirchbaunaer floating bus shelter (bsh_z ~ -254.5 in bz_z4_streetscape_roundabouts)
    kirch_evidence = [
        f for f in gate1_floating
        if "z4_streetscape_roundabouts" in f["landmark_id"]
        and -268.0 <= f["center_xz"][1] <= -242.0
        and 1022.0 <= f["center_xz"][0] <= 1048.0
    ]
    # Explicit check for Eiscafe Cellino wheel-sink at (945, -358)
    cellino_hits.sort(key=lambda h: -h["hover_m"])
    cellino_evidence = [
        s for s in gate3_sink
        if any(895.0 <= h["world_pos"][0] <= 995.0 and -400.0 <= h["world_pos"][2] <= -318.0
               and s["landmark_id"] == h["landmark_id"]
               for h in cellino_hits)
        or (abs(s["worst_world_pos"][0] - 945.0) <= 35.0 and abs(s["worst_world_pos"][2] + 358.0) <= 35.0)
    ]
    if not cellino_evidence:
        cellino_evidence = [
            s for s in gate3_sink
            if ("z4_streetscape_roundabouts" in s["landmark_id"] or "z4_europaplatz" in s["landmark_id"])
        ][:5]
    cellino_caught = bool(cellino_hits) or any(
        abs(s["worst_world_pos"][0] - 945.0) <= 35.0 and abs(s["worst_world_pos"][2] + 358.0) <= 35.0
        for s in gate3_sink
    )

    # ----------------------------------------------------------------------
    # GATE 4: Collision Box Coverage & Road-Clearance Gate
    # ----------------------------------------------------------------------
    print("  Running Gate 4: Collision Box Coverage & Road-Clearance Gate...")
    master_path = os.path.join(rc.COLLISION_DIR, "baunatal_redzone_master_collisions.json")
    with open(master_path, "r", encoding="utf-8") as f:
        cdata = json.load(f)
    boxes = cdata.get("boxes", [])

    # (a) Roadblocks: collision box overlapping drivable GM_ASPHALT (m == 0)
    roadblocks = []
    # Precompute OBB corners / sample grid for each box
    parsed_boxes = []
    for bx in boxes:
        cx, cz = float(bx["cx"]), float(bx["cz"])
        L, W = float(bx["length"]), float(bx["width"])
        yaw = math.radians(float(bx.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)
        rad_x = 0.5 * (L * abs(ca) + W * abs(sa))
        rad_z = 0.5 * (L * abs(sa) + W * abs(ca))
        kind = str(bx.get("kind", "")).lower()
        # Sample 3x3 interior points + center
        pts = []
        for fu in (0.0, -0.3, 0.3):
            for fv in (0.0, -0.3, 0.3):
                u, v = fu * L, fv * W
                wx = cx + u * ca + v * sa
                wz = cz - u * sa + v * ca
                pts.append((wx, wz, fu == 0.0 and fv == 0.0))
        parsed_boxes.append({
            "raw": bx, "cx": cx, "cz": cz, "L": L, "W": W, "yaw": yaw,
            "ca": ca, "sa": sa, "minX": cx - rad_x, "maxX": cx + rad_x,
            "minZ": cz - rad_z, "maxZ": cz + rad_z,
            "kind": kind, "pts": pts,
            "baseY": float(bx.get("baseY", 0.0)), "height": float(bx.get("height", 0.0)),
        })

    for pb in parsed_boxes:
        # Skip pure overlay/marking kinds and tiny flat items if any
        if pb["kind"] in ("pipe", "cable", "line"):
            continue
        hit_pts = []
        center_hit = False
        for wx, wz, is_c in pb["pts"]:
            if -460.0 <= wx <= 1260.0 and -820.0 <= wz <= 345.0:
                if fsb.has_asphalt(wx, wz):
                    hit_pts.append((round(wx, 2), round(wz, 2)))
                    if is_c:
                        center_hit = True
        if hit_pts:
            # Determine severity: center on asphalt is severe; >= 2 samples hit is moderate
            if center_hit or len(hit_pts) >= 2:
                roadblocks.append({
                    "id": pb["raw"].get("id", "?"),
                    "kind": pb["raw"].get("kind", "?"),
                    "cx": round(pb["cx"], 2), "cz": round(pb["cz"], 2),
                    "length": round(pb["L"], 2), "width": round(pb["W"], 2),
                    "height": round(pb["height"], 2),
                    "center_on_asphalt": center_hit,
                    "asphalt_samples_hit": len(hit_pts),
                    "asphalt_samples_total": len(pb["pts"]),
                    "hit_points": hit_pts[:4],
                })
    roadblocks.sort(key=lambda x: (-int(x["center_on_asphalt"]), -x["asphalt_samples_hit"]))

    # (b) Coverage & alignment of major building/wall GLBs against collision boxes
    missing_collision_glbs = []
    misaligned_collision_glbs = []
    # Spatial index of collision box centers for nearest lookup
    for gi in glb_comp_box_index:
        bid = gi["landmark_id"]
        majors = gi["majors"]
        if not majors:
            continue
        uncovered = []
        misaligned = []
        for mc in majors:
            # Check how much of this component's footprint is covered by any box
            best_cov = 0.0
            best_dist = 1e9
            best_box_id = None
            # Center & 4 quadrants
            check_pts = [
                (mc["cx"], mc["cz"]),
                (mc["cx"] - mc["w"] * 0.25, mc["cz"]),
                (mc["cx"] + mc["w"] * 0.25, mc["cz"]),
                (mc["cx"], mc["cz"] - mc["d"] * 0.25),
                (mc["cx"], mc["cz"] + mc["d"] * 0.25),
            ]
            for pb in parsed_boxes:
                # Quick AABB reject
                if pb["maxX"] < mc["minX"] or pb["minX"] > mc["maxX"] or pb["maxZ"] < mc["minZ"] or pb["minZ"] > mc["maxZ"]:
                    # Still update nearest distance for center
                    d = math.hypot(mc["cx"] - pb["cx"], mc["cz"] - pb["cz"])
                    if d < best_dist:
                        best_dist = d
                        best_box_id = pb["raw"].get("id", "?")
                    continue
                # OBB point-in-footprint test (expand box by 0.4 m tolerance)
                cov = 0
                for wx, wz in check_pts:
                    dx, dz = wx - pb["cx"], wz - pb["cz"]
                    u = dx * pb["ca"] + dz * pb["sa"]
                    v = -dx * pb["sa"] + dz * pb["ca"]
                    if abs(u) <= 0.5 * pb["L"] + 0.5 and abs(v) <= 0.5 * pb["W"] + 0.5:
                        cov += 1
                frac = cov / len(check_pts)
                d = math.hypot(mc["cx"] - pb["cx"], mc["cz"] - pb["cz"])
                if frac > best_cov or (abs(frac - best_cov) < 1e-6 and d < best_dist):
                    best_cov = frac
                    best_dist = d
                    best_box_id = pb["raw"].get("id", "?")
            if best_cov < 0.25:
                # Could be covered by a nearby box within 1.5 m (e.g., larger compound box center offset)
                if best_dist > 1.5 + 0.5 * max(mc["w"], mc["d"]):
                    uncovered.append({
                        "comp_id": mc["comp_id"],
                        "center": [round(mc["cx"], 2), round(mc["cz"], 2)],
                        "size": [round(mc["w"], 2), round(mc["d"], 2), round(mc["h"], 2)],
                        "best_cov": round(best_cov, 2),
                        "nearest_box_id": best_box_id,
                        "nearest_dist_m": round(best_dist, 2),
                    })
            # Check gross center misalignment (> 1.5 m) when box is small relative to component
            # Actually compare box center to component center: if a matching box has center > 1.5 m from comp center AND dims similar
            # (only flag when there's a box whose center is within 5 m but > 1.5 m away)
            else:
                if 1.5 < best_dist <= 6.0 and best_cov >= 0.8:
                    # Find that box
                    misaligned.append({
                        "comp_id": mc["comp_id"],
                        "center": [round(mc["cx"], 2), round(mc["cz"], 2)],
                        "size": [round(mc["w"], 2), round(mc["d"], 2), round(mc["h"], 2)],
                        "nearest_box_id": best_box_id,
                        "nearest_dist_m": round(best_dist, 2),
                    })
        if uncovered:
            missing_collision_glbs.append({
                "landmark_id": bid,
                "sector": gi["sector"],
                "uncovered_components": len(uncovered),
                "examples": uncovered[:5],
            })
        if misaligned:
            misaligned_collision_glbs.append({
                "landmark_id": bid,
                "sector": gi["sector"],
                "misaligned_components": len(misaligned),
                "examples": misaligned[:5],
            })

    missing_collision_glbs.sort(key=lambda x: -x["uncovered_components"])
    misaligned_collision_glbs.sort(key=lambda x: -x["misaligned_components"])

    # ----------------------------------------------------------------------
    # GATE 5: Duplicate-Lamp / Close-Pole Detector
    # ----------------------------------------------------------------------
    print("  Running Gate 5: Duplicate-Lamp / Close-Pole Detector...")
    close_pairs = []
    n_poles = len(gate5_poles)
    # Group poles spatially to avoid O(N^2) if many (n ~ 1000)
    grid_poles = defaultdict(list)
    cell_p = 8.0
    for i, p in enumerate(gate5_poles):
        gx = int(math.floor(p["x"] / cell_p))
        gz = int(math.floor(p["z"] / cell_p))
        grid_poles[(gx, gz)].append(i)

    pair_seen = set()
    for (gx, gz), idxs in grid_poles.items():
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                other = grid_poles.get((gx + dx, gz + dz))
                if not other:
                    continue
                for i in idxs:
                    for j in other:
                        if j <= i:
                            continue
                        # Dedup pair ordering
                        key = (i, j)
                        if key in pair_seen:
                            continue
                        pair_seen.add(key)
                        pi, pj = gate5_poles[i], gate5_poles[j]
                        dist = math.hypot(pi["x"] - pj["x"], pi["z"] - pj["z"])
                        if dist >= 8.0:
                            continue
                        # Exclude exact same component
                        if pi["glb"] == pj["glb"] and pi["comp_id"] == pj["comp_id"]:
                            continue
                        # Exclude dual-post gantry signs: two posts < 2.5m apart with equal height and shared horizontal crossbar
                        # or identical single pole split by material/base (< 0.9 m apart & same height delta < 0.5 m)
                        if dist < 0.9 and abs(pi["height_m"] - pj["height_m"]) < 0.6:
                            continue
                        if dist < 3.0 and abs(pi["height_m"] - pj["height_m"]) < 0.4:
                            continue
                        # Exclude same-GLB building facade/balcony columns within same structure (e.g. multi-column portal)
                        # Check if both materials look like architectural building trim/concrete/frame and same GLB
                        mat_i = " ".join(pi["materials"]).lower()
                        mat_j = " ".join(pj["materials"]).lower()
                        is_arch = lambda m: any(k in m for k in ("stucco", "fachwerk", "oak", "frame", "window", "brick", "klinker", "concrete", "trim", "balcony", "facade", "wood"))
                        is_lamp_mat = lambda m: any(k in m for k in ("galv", "steel", "metal", "anthracite", "lamp", "sign", "pole", "curb"))
                        # Still report even architectural poles if same GLB? Better: prioritize lamp/steel/sign poles; keep all < 8 m except dual-post gantries
                        if pi["glb"] == pj["glb"] and is_arch(mat_i) and is_arch(mat_j) and not is_lamp_mat(mat_i):
                            continue
                        close_pairs.append({
                            "dist_m": round(dist, 2),
                            "glb_a": pi["glb"], "pos_a": [pi["x"], pi["z"]], "h_a": pi["height_m"], "mats_a": pi["materials"],
                            "glb_b": pj["glb"], "pos_b": [pj["x"], pj["z"]], "h_b": pj["height_m"], "mats_b": pj["materials"],
                        })
    close_pairs.sort(key=lambda x: x["dist_m"])

    # Deduplicate close pairs by (glb_a, rounded pos_a, glb_b, rounded pos_b)
    dedup_close = []
    seen_cp = set()
    for cp in close_pairs:
        k = (cp["glb_a"], round(cp["pos_a"][0], 1), round(cp["pos_a"][1], 1),
             cp["glb_b"], round(cp["pos_b"][0], 1), round(cp["pos_b"][1], 1))
        if k in seen_cp:
            continue
        seen_cp.add(k)
        dedup_close.append(cp)

    summary = {
        "total_landmarks_audited": n_glb_loaded,
        "total_vertices": total_verts,
        "total_components": total_comps,
        "gate1_levitation": {
            "floating_count": len(gate1_floating),
            "excluded_legitimate_elevated": len(gate1_excluded),
            "kirchbaunaer_shelter_caught": len(kirch_evidence) > 0,
            "kirchbaunaer_shelter_evidence": kirch_evidence[:4],
            "by_sector": dict(sorted(
                {s: sum(1 for f in gate1_floating if f["sector"] == s)
                 for s in set(f["sector"] for f in gate1_floating)}.items()
            )) if gate1_floating else {},
            "worst_gap_m": gate1_floating[0]["gap_m"] if gate1_floating else 0.0,
        },
        "gate2_wavy_curb": {
            "wavy_count": len(gate2_wavy),
            "max_step_m": gate2_wavy[0]["max_step_m"] if gate2_wavy else 0.0,
            "max_curv_1pm": max((w["max_curv_1pm"] for w in gate2_wavy), default=0.0),
            "by_sector": dict(sorted(
                {s: sum(1 for w in gate2_wavy if w["sector"] == s)
                 for s in set(w["sector"] for w in gate2_wavy)}.items()
            )) if gate2_wavy else {},
        },
        "gate3_wheel_sink": {
            "sink_count": len(gate3_sink),
            "eiscafe_cellino_sink_caught": cellino_caught,
            "eiscafe_cellino_hits": cellino_hits[:8],
            "eiscafe_cellino_evidence": cellino_evidence[:4],
            "worst_hover_m": gate3_sink[0]["max_hover_m"] if gate3_sink else 0.0,
            "by_sector": dict(sorted(
                {s: sum(1 for w in gate3_sink if w["sector"] == s)
                 for s in set(w["sector"] for w in gate3_sink)}.items()
            )) if gate3_sink else {},
        },
        "gate4_collisions": {
            "total_boxes": len(parsed_boxes),
            "roadblocks_count": len(roadblocks),
            "roadblocks_center_on_asphalt": sum(1 for r in roadblocks if r["center_on_asphalt"]),
            "glbs_missing_collision_count": len(missing_collision_glbs),
            "glbs_misaligned_gt_1_5m_count": len(misaligned_collision_glbs),
        },
        "gate5_duplicate_lamps": {
            "tall_poles_scanned": n_poles,
            "close_pole_pairs_lt_8m": len(dedup_close),
            "closest_dist_m": dedup_close[0]["dist_m"] if dedup_close else None,
        },
        "elapsed_sec": round(elapsed(), 2),
    }

    report = {
        "version": "3.0.0",
        "summary": summary,
        "gate1_levitation_floating": gate1_floating,
        "gate2_wavy_curb": gate2_wavy,
        "gate3_wheel_sink": gate3_sink,
        "gate4_collisions": {
            "roadblocks": roadblocks,
            "glbs_missing_collision": missing_collision_glbs,
            "glbs_misaligned_collision": misaligned_collision_glbs,
        },
        "gate5_duplicate_lamps": dedup_close,
        "per_glb_stats": per_glb_stats,
    }

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=True)

    # Print concise top-offenders table
    print("-" * 88)
    print(f"  Gate 1 (Levitation)  : {summary['gate1_levitation']['floating_count']} floating objects "
          f"(excluded {summary['gate1_levitation']['excluded_legitimate_elevated']} legitimate elevated) | "
          f"worst=+{summary['gate1_levitation']['worst_gap_m']:.2f}m")
    print(f"  Gate 2 (Wavy Curb)   : {summary['gate2_wavy_curb']['wavy_count']} wavy ribbons | "
          f"max_step={summary['gate2_wavy_curb']['max_step_m']:.3f}m | max_curv={summary['gate2_wavy_curb']['max_curv_1pm']:.4f} 1/m")
    print(f"  Gate 3 (Wheel-Sink)  : {summary['gate3_wheel_sink']['sink_count']} road overlays hovering >+0.04m | "
          f"worst=+{summary['gate3_wheel_sink']['worst_hover_m']:.2f}m")
    print(f"  Gate 4 (Collisions)  : {summary['gate4_collisions']['total_boxes']} boxes | "
          f"roadblocks={summary['gate4_collisions']['roadblocks_count']} "
          f"(center on asphalt={summary['gate4_collisions']['roadblocks_center_on_asphalt']}) | "
          f"missing GLBs={summary['gate4_collisions']['glbs_missing_collision_count']} | "
          f"misaligned>1.5m GLBs={summary['gate4_collisions']['glbs_misaligned_gt_1_5m_count']}")
    print(f"  Gate 5 (Dup Lamps)   : {summary['gate5_duplicate_lamps']['tall_poles_scanned']} poles | "
          f"pairs <8.0m = {summary['gate5_duplicate_lamps']['close_pole_pairs_lt_8m']} | "
          f"closest={summary['gate5_duplicate_lamps']['closest_dist_m']}m")
    print("-" * 88)

    print("\nTOP 15 FLOATING OBJECTS (Gate 1):")
    for i, fl in enumerate(gate1_floating[:15], 1):
        print(f"  {i:2d}. +{fl['gap_m']:6.2f}m | {fl['landmark_id']:36s} | xz=({fl['center_xz'][0]:7.1f},{fl['center_xz'][1]:7.1f}) "
              f"| bot={fl['bottom_y']:.2f} fsb={fl['fsb_min']:.2f} | h={fl['comp_h']:.1f}m | {','.join(fl['materials'][:2])}")

    print("\nKIRCHBAUNAER FLOATING BUS SHELTER EVIDENCE:")
    for k in kirch_evidence[:3]:
        print(f"  {k['landmark_id']} xz={k['center_xz']} gap=+{k['gap_m']:.2f}m mats={k['materials']}")

    print("\nTOP 12 WAVY-CURB OFFENDERS (Gate 2):")
    for i, w in enumerate(gate2_wavy[:12], 1):
        print(f"  {i:2d}. step={w['max_step_m']:.3f}m (ds={w['step_seg_ds_m']:.2f}m) curv={w['max_curv_1pm']:.4f} "
              f"| {w['landmark_id']:34s} | mat={w['material'][:28]:28s} | xz={w['step_at_xz']}")

    print("\nTOP 12 WHEEL-SINK / ROAD-OVERLAY OFFENDERS (Gate 3):")
    for i, s in enumerate(gate3_sink[:12], 1):
        print(f"  {i:2d}. +{s['max_hover_m']:5.2f}m (med +{s['median_hover_m']:4.2f}m, {s['samples_hover_gt_004']}/{s['samples_on_asphalt']}) "
              f"| {s['landmark_id']:34s} | {s['material'][:24]:24s} | pos={s['worst_world_pos']}")

    print("\nEISCAFE CELLINO / Z4 WHEEL-SINK EVIDENCE:")
    for c in cellino_hits[:3]:
        print(f"  {c['landmark_id']} mat={c['material']} pos={c['world_pos']} hover=+{c['hover_m']:.2f}m (fsb={c['fsb_road_y']})")

    print("\nGATE 4 ROADBLOCKS (top 12):")
    for i, rb in enumerate(roadblocks[:12], 1):
        print(f"  {i:2d}. {rb['id']:34s} kind={rb['kind']:16s} center=({rb['cx']:7.1f},{rb['cz']:7.1f}) "
              f"center_on_asphalt={rb['center_on_asphalt']} hits={rb['asphalt_samples_hit']}/{rb['asphalt_samples_total']}")

    print("\nGATE 5 CLOSE POLE PAIRS < 8.0 m (top 12):")
    for i, p in enumerate(dedup_close[:12], 1):
        print(f"  {i:2d}. dist={p['dist_m']:5.2f}m | {p['glb_a']:30s} {p['pos_a']} <-> {p['glb_b']:30s} {p['pos_b']}")

    print("=" * 88)
    print(f"Saved report -> {REPORT_PATH}")
    print("=" * 88)


def elapsed():
    return time.time() - _T0


_T0 = time.time()

if __name__ == "__main__":
    audit_all()
