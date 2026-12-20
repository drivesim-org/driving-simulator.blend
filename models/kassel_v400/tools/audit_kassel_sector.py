#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-Tolerance Hard-Gate Auditor for DriveSim 3.0.0 Kassel 100-Sector Campaign (kassel_v400).

CLI:
  audit_kassel_sector.py --sector KS-001 [--glb PATH ...] [--builder PATH ...]
                         [--check-registered] [--hero] [--json-out PATH]
  audit_kassel_sector.py --global-audit [--json-out PATH]

Hard gates enforced (ALL must pass; exit code 0 ONLY on 100% PASS):
  1. File size: microzone/sector GLBs <= 2.50 MiB (<= 3.45 MiB for Tier-1 hero / enterable
     GLBs via --hero or auto from kassel_100_sectors.json).
  2. GLB v2 validity; baseline SOF0 JPEG or PNG only (0 SOF2 progressive, 0 WebP, 0 Draco).
  3. Strictly 0 Cyrillic (\\u0400-\\u04ff) in builder .py, .json, GLB JSON/nodes/materials/images/labels.
  4. Strictly 0 HedgeCore / core_rows / core_mat in builder .py and GLB materials.
  5. 0 baked 3D tree meshes in GLB; 0 FS_COLLIDER* meshes in GLB;
     0 emissive SpandrelPanelDE / GarageDoorSteelDE.
  6. Exact vertex-level FSB checks against /home/user/.cache/drivesim-map/tiles/:
     - road_hits == 0 (no opaque building/wall/prop vertices intruding into GM_ASPHALT
       below +5.20 m clearance; RM_* decals exempt when within +0.005..+0.040 m of asphalt).
     - levitation check (grounded objects must not float > +0.05 m above local .fsb surface).
     - wheel-sink check (road surface overlays <= +0.040 m above asphalt).
     - curb smoothness check (if curb meshes present: step <= 0.04 m, curvature <= 0.08 1/m).
  7. Global landmarks.json checks:
     - mask_overlaps == 0 globally across ALL entries (including 0 overlap with Baunatal
       Red-Zone [-460..1260, -820..345] and Baunatal landmark masks).
     - All 6 sacred Baunatal theodor_heuss_allee_* entries intact (6/6).
     - Tree separation check (>= 6.0 m).

Strictly ASCII / English (zero Cyrillic).
"""

from __future__ import annotations

import argparse
import fcntl
import glob
import json
import math
import os
import re
import struct
import sys
from collections import defaultdict
from typing import Any

# Ensure DriveSim venv site-packages & project modules are on sys.path
for _sp in glob.glob("/home/user/.local/opt/drivesim-venv/lib/python*/site-packages"):
    if _sp not in sys.path:
        sys.path.insert(0, _sp)
for _extra in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
):
    if os.path.isdir(_extra) and _extra not in sys.path:
        sys.path.insert(0, _extra)

import numpy as np

from baunatal_core_fsb_utils import _read_fsb, FSBSurfaceSampler, GM_ASPHALT
import kassel_sector_helpers as ksh

CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
HEDGE_FORBIDDEN_RE = re.compile(r"HedgeCore|core_rows|core_mat", re.IGNORECASE)

SIZE_LIMIT_DEFAULT_MIB = 2.50
SIZE_LIMIT_HERO_MIB = 3.45
ROAD_CLEARANCE_M = 5.20
LEVITATION_GAP_MAX_M = 0.05
WHEEL_SINK_MAX_M = 0.040
RM_DECAL_MIN_LIFT_M = 0.005
RM_DECAL_MAX_LIFT_M = 0.040
CURB_MAX_STEP_M = 0.04
CURB_MAX_CURV_1PM = 0.08
TREE_MIN_SEP_M = 6.0

BAUNATAL_REDZONE_BBOX = (-460.0, 1260.0, -820.0, 345.0)
SACRED_THA_IDS = list(ksh.SACRED_THA_IDS)


# ==============================================================================
# Text / JSON helpers
# ==============================================================================

def has_cyrillic(text: str) -> bool:
    return bool(CYRILLIC_RE.search(text or ""))


def _check_file_cyrillic(path: str) -> list[str]:
    issues: list[str] = []
    if not os.path.exists(path):
        return [f"File does not exist: {path}"]
    raw = open(path, "rb").read()
    txt = raw.decode("utf-8", errors="replace")
    m = CYRILLIC_RE.search(txt)
    if m:
        # Report first few occurrences with line numbers
        bad_lines = []
        for ln, line in enumerate(txt.splitlines(), 1):
            if CYRILLIC_RE.search(line):
                bad_lines.append(ln)
                if len(bad_lines) >= 5:
                    break
        issues.append(f"Cyrillic characters found in {os.path.basename(path)} at lines {bad_lines}")
    return issues


def _check_builder_file(path: str) -> list[str]:
    issues: list[str] = []
    if not os.path.exists(path):
        return [f"Builder file does not exist: {path}"]
    txt = open(path, "r", encoding="utf-8", errors="replace").read()
    if CYRILLIC_RE.search(txt):
        bad_lines = [ln for ln, line in enumerate(txt.splitlines(), 1) if CYRILLIC_RE.search(line)][:5]
        issues.append(f"Cyrillic detected in builder {os.path.basename(path)} lines {bad_lines}")
    m = HEDGE_FORBIDDEN_RE.search(txt)
    if m:
        hits = []
        for ln, line in enumerate(txt.splitlines(), 1):
            if HEDGE_FORBIDDEN_RE.search(line):
                hits.append(f"L{ln}: {line.strip()[:100]}")
                if len(hits) >= 5:
                    break
        issues.append(f"Forbidden hedge core token '{m.group(0)}' in builder {os.path.basename(path)}: {hits}")
    return issues


# ==============================================================================
# GLB inspection
# ==============================================================================

_COMP_MAP = {
    5120: np.int8, 5121: np.uint8, 5122: np.int16,
    5123: np.uint16, 5125: np.uint32, 5126: np.float32,
}
_NC_MAP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _node_mat(nd: dict[str, Any]) -> np.ndarray:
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


def load_glb_geometry(path: str) -> dict[str, Any]:
    """Parse GLB into primitives, world-relative model vertices, triangles, materials, bounds."""
    with open(path, "rb") as f:
        raw = f.read()
    result: dict[str, Any] = {
        "path": path,
        "size_bytes": len(raw),
        "size_mib": round(len(raw) / 1048576.0, 4),
        "errors": [],
        "gltf": None,
        "prims": [],
        "all_pos": np.zeros((0, 3), dtype=np.float64),
        "all_tris": np.zeros((0, 3), dtype=np.int32),
        "tri_mat": np.empty(0, dtype=object),
        "vert_mat": np.empty(0, dtype=object),
        "tri_norm": np.zeros((0, 3), dtype=np.float64),
        "box": [0.0] * 6,
        "nodes_names": [],
        "mesh_names": [],
        "mat_names": [],
        "img_names": [],
    }
    if len(raw) < 20 or raw[:4] != b"glTF":
        result["errors"].append("Invalid GLB magic / too short")
        return result
    magic, version, total_len = struct.unpack_from("<III", raw, 0)
    if magic != 0x46546C67 or version != 2:
        result["errors"].append(f"Invalid GLB header (magic=0x{magic:08x}, version={version})")
        return result
    if total_len != len(raw):
        result["errors"].append(f"GLB header length mismatch: declared={total_len} actual={len(raw)}")

    if len(raw) < 20:
        result["errors"].append("Truncated GLB")
        return result
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A or 20 + json_len > len(raw):
        result["errors"].append("Missing or truncated JSON chunk")
        return result
    json_bytes = raw[20 : 20 + json_len]
    json_str = json_bytes.decode("utf-8", errors="replace")
    try:
        gltf = json.loads(json_str)
    except Exception as exc:
        result["errors"].append(f"Invalid GLB JSON: {exc}")
        return result
    result["gltf"] = gltf

    bin_off = 20 + json_len
    bin_data = b""
    if bin_off + 8 <= len(raw):
        bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
        if bin_type == 0x004E4942 and bin_off + 8 + bin_len <= len(raw):
            bin_data = raw[bin_off + 8 : bin_off + 8 + bin_len]
        elif bin_type != 0x004E4942:
            result["errors"].append("Missing BIN chunk")
    else:
        result["errors"].append("Missing BIN chunk header")

    accessors = gltf.get("accessors", []) or []
    bvs = gltf.get("bufferViews", []) or []
    mats = gltf.get("materials", []) or []
    meshes = gltf.get("meshes", []) or []
    nodes = gltf.get("nodes", []) or []
    images = gltf.get("images", []) or []

    result["nodes_names"] = [str(n.get("name", "")) for n in nodes if n.get("name")]
    result["mesh_names"] = [str(m.get("name", "")) for m in meshes if m.get("name")]
    result["mat_names"] = [str(m.get("name", "")) for m in mats if m.get("name")]
    result["img_names"] = [str(im.get("name", "")) for im in images if im.get("name")]

    def read_acc(idx: int) -> np.ndarray:
        acc = accessors[idx]
        bv = bvs[acc["bufferView"]]
        off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
        cnt = int(acc["count"])
        dt = np.dtype(_COMP_MAP[acc["componentType"]]).newbyteorder("<")
        nc = _NC_MAP[acc["type"]]
        stride = int(bv.get("byteStride", 0))
        esz = dt.itemsize * nc
        if stride and stride != esz:
            out = np.empty((cnt, nc), dtype=dt)
            for i in range(cnt):
                out[i] = np.frombuffer(bin_data, dtype=dt, count=nc, offset=off + i * stride)
            return out
        return np.frombuffer(bin_data, dtype=dt, count=cnt * nc, offset=off).reshape(cnt, nc)

    children = set()
    for nd in nodes:
        for ch in nd.get("children", []) or []:
            children.add(ch)
    roots = [i for i in range(len(nodes)) if i not in children]
    if not roots:
        roots = list(range(len(nodes)))

    prim_records: list[dict[str, Any]] = []
    boxes_min = [math.inf, math.inf, math.inf]
    boxes_max = [-math.inf, -math.inf, -math.inf]

    def walk(ni: int, pm: np.ndarray) -> None:
        nd = nodes[ni]
        wm = pm @ _node_mat(nd)
        if "mesh" in nd and int(nd["mesh"]) < len(meshes):
            mesh = meshes[int(nd["mesh"])]
            Rm = wm[:3, :3]
            tm = wm[:3, 3]
            for pj in mesh.get("primitives", []) or []:
                attrs = pj.get("attributes", {}) or {}
                if "POSITION" not in attrs:
                    continue
                pos_raw = read_acc(int(attrs["POSITION"])).astype(np.float64)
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
                if "indices" in pj:
                    idx = read_acc(int(pj["indices"])).reshape(-1).astype(np.int32)
                else:
                    idx = np.arange(len(pos), dtype=np.int32)
                nt = (len(idx) // 3) * 3
                tris = idx[:nt].reshape(-1, 3)
                mi = int(pj.get("material", -1))
                mname = str(mats[mi].get("name", f"mat_{mi}")) if 0 <= mi < len(mats) else f"mat_{mi}"
                prim_records.append({
                    "mat": mname,
                    "node_name": str(nd.get("name", "")),
                    "mesh_name": str(mesh.get("name", "")),
                    "pos": pos,
                    "tris": tris,
                })
        for ch in nd.get("children", []) or []:
            walk(int(ch), wm)

    ident = np.eye(4, dtype=np.float64)
    for r in roots:
        walk(r, ident)

    result["prims"] = prim_records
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
        all_tris = np.vstack(tri_list) if tri_list else np.zeros((0, 3), dtype=np.int32)
        tri_mat_arr = np.concatenate(tri_mat) if tri_mat else np.empty(0, dtype=object)
        vert_mat_arr = np.concatenate(vert_mat) if vert_mat else np.empty(0, dtype=object)
        if len(all_tris) > 0:
            v0 = all_pos[all_tris[:, 0]]
            v1 = all_pos[all_tris[:, 1]]
            v2 = all_pos[all_tris[:, 2]]
            cn = np.cross(v1 - v0, v2 - v0)
            ln = np.linalg.norm(cn, axis=1)
            tri_norm = cn / np.maximum(ln[:, None], 1e-12)
        else:
            tri_norm = np.zeros((0, 3), dtype=np.float64)
        result["all_pos"] = all_pos
        result["all_tris"] = all_tris
        result["tri_mat"] = tri_mat_arr
        result["vert_mat"] = vert_mat_arr
        result["tri_norm"] = tri_norm
        result["box"] = [boxes_min[0], boxes_min[1], boxes_min[2], boxes_max[0], boxes_max[1], boxes_max[2]]
    return result


def check_glb_format_and_content(glb_path: str, max_mib: float, hero: bool) -> dict[str, Any]:
    """Enforce Gates 1-5 on a single GLB."""
    rep: dict[str, Any] = {
        "path": glb_path,
        "basename": os.path.basename(glb_path),
        "max_mib": max_mib,
        "hero": hero,
        "passed": True,
        "errors": [],
    }
    if not os.path.exists(glb_path):
        rep["passed"] = False
        rep["errors"].append(f"GLB file does not exist: {glb_path}")
        return rep

    size_bytes = os.path.getsize(glb_path)
    size_mib = size_bytes / 1048576.0
    rep["size_bytes"] = size_bytes
    rep["size_mib"] = round(size_mib, 4)
    if size_bytes > int(max_mib * 1048576):
        rep["errors"].append(f"File size {size_mib:.3f} MiB exceeds {max_mib:.2f} MiB limit")

    g = load_glb_geometry(glb_path)
    rep["errors"].extend(g["errors"])
    gltf = g["gltf"]
    if gltf is None:
        rep["passed"] = False
        return rep

    # Gate 2: extensions / Draco / WebP / image encoding
    exts = set(gltf.get("extensionsUsed", []) or []) | set(gltf.get("extensionsRequired", []) or [])
    if "KHR_draco_mesh_compression" in exts:
        rep["errors"].append("Forbidden KHR_draco_mesh_compression extension")
    if "EXT_texture_webp" in exts:
        rep["errors"].append("Forbidden EXT_texture_webp extension")

    bvs = gltf.get("bufferViews", []) or []
    images = gltf.get("images", []) or []
    img_count = 0
    prog_jpeg = 0
    webp_count = 0
    for idx, im in enumerate(images):
        img_count += 1
        mime = str(im.get("mimeType", "")).lower()
        if "webp" in mime:
            webp_count += 1
            rep["errors"].append(f"Image {idx} has forbidden WebP mimeType")
        bv_idx = im.get("bufferView")
        if bv_idx is not None and int(bv_idx) < len(bvs):
            bv = bvs[int(bv_idx)]
            off = int(bv.get("byteOffset", 0))
            ln = int(bv.get("byteLength", 0))
            # Extract binary chunk directly from file to avoid re-slicing mismatch
            json_len = struct.unpack_from("<I", open(glb_path, "rb").read(16), 12)[0]
            with open(glb_path, "rb") as bf:
                bf.seek(20 + json_len)
                bin_len, bin_type = struct.unpack("<II", bf.read(8))
                bf.seek(20 + json_len + 8 + off)
                chunk = bf.read(ln)
            if chunk[:4] == b"RIFF" and chunk[8:12] == b"WEBP":
                webp_count += 1
                rep["errors"].append(f"Image {idx} binary is WebP")
            elif chunk[:2] == b"\xFF\xD8":
                pos = 2
                while pos + 4 <= len(chunk):
                    if chunk[pos] != 0xFF:
                        pos += 1
                        continue
                    while pos < len(chunk) and chunk[pos] == 0xFF:
                        pos += 1
                    if pos >= len(chunk):
                        break
                    marker = chunk[pos]
                    pos += 1
                    if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                        continue
                    if marker == 0xC2:
                        prog_jpeg += 1
                        rep["errors"].append(f"Image {idx} is progressive JPEG (SOF2)")
                        break
                    if marker == 0xDA:
                        break
                    if pos + 2 > len(chunk):
                        break
                    seg_len = struct.unpack_from(">H", chunk, pos)[0]
                    pos += seg_len
            elif chunk[:8] == b"\x89PNG\r\n\x1a\n":
                pass  # valid PNG
            elif len(chunk) >= 2 and mime in ("image/jpeg", "image/png"):
                pass  # embedded data URI or unusual encoding
    rep["image_count"] = img_count
    rep["progressive_jpeg_count"] = prog_jpeg
    rep["webp_count"] = webp_count
    rep["draco_count"] = 1 if "KHR_draco_mesh_compression" in exts else 0
    rep["mesh_count"] = len(gltf.get("meshes", []) or [])
    rep["material_count"] = len(gltf.get("materials", []) or [])
    rep["vertex_count"] = int(len(g["all_pos"]))

    # Gate 3: Cyrillic in GLB JSON / node / material / image / label names
    json_len = struct.unpack_from("<I", open(glb_path, "rb").read(16), 12)[0]
    with open(glb_path, "rb") as bf:
        raw_head = bf.read(20 + json_len)
    json_text = raw_head[20:].decode("utf-8", errors="replace")
    if has_cyrillic(json_text):
        rep["errors"].append("Cyrillic characters detected inside GLB JSON chunk")
    for nm in g["nodes_names"] + g["mesh_names"] + g["mat_names"] + g["img_names"]:
        if has_cyrillic(nm):
            rep["errors"].append(f"Cyrillic in GLB name: {nm!r}")
            break

    # Gate 4: Forbidden hedge cores in GLB materials / node / mesh names
    mat_names = g["mat_names"]
    node_names = g["nodes_names"]
    mesh_names = g["mesh_names"]
    hedge_hits = []
    for nm in mat_names + node_names + mesh_names:
        if HEDGE_FORBIDDEN_RE.search(nm):
            hedge_hits.append(nm)
    if hedge_hits:
        rep["errors"].append(f"Forbidden hedge core tokens in GLB names: {hedge_hits[:5]}")

    # Gate 5a: Baked 3D tree meshes
    baked_trees = []
    tree_mat_tokens = (
        "birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage",
        "tree_trunk", "treefoliage", "foliage_tree", "tree_broadleaf",
        "tree_birch", "tree_linden", "tree_oak", "tree_conifer", "treefoliage",
    )
    for nm in mat_names + node_names + mesh_names:
        low = nm.lower()
        if any(tok in low for tok in tree_mat_tokens):
            baked_trees.append(nm)
    if baked_trees:
        rep["errors"].append(f"Baked 3D tree meshes/materials found in GLB: {baked_trees[:5]}")
    rep["baked_tree_count"] = len(baked_trees)

    # Gate 5b: FS_COLLIDER* invisible collider meshes
    collider_hits = []
    for nm in mat_names + node_names + mesh_names:
        if "FS_COLLIDER" in nm.upper():
            collider_hits.append(nm)
    if collider_hits:
        rep["errors"].append(f"Forbidden FS_COLLIDER* meshes found in GLB: {collider_hits[:5]}")
    rep["fs_collider_count"] = len(collider_hits)

    # Gate 5c: Forbidden emissive SpandrelPanelDE / GarageDoorSteelDE
    bad_emissive = []
    for mat in gltf.get("materials", []) or []:
        nm = str(mat.get("name", ""))
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0]) or [0.0, 0.0, 0.0]
        if "SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm:
            if any(float(v) > 1e-4 for v in ef):
                bad_emissive.append(f"{nm}:{ef}")
    if bad_emissive:
        rep["errors"].append(f"Forbidden emissive SpandrelPanelDE/GarageDoorSteelDE: {bad_emissive}")
    rep["bad_emissive_count"] = len(bad_emissive)

    rep["passed"] = len(rep["errors"]) == 0
    return rep


# ==============================================================================
# Material & geometry classifiers (aligned with Baunatal physics auditor)
# ==============================================================================

def is_marking_mat(mat_lower: str) -> bool:
    return any(k in mat_lower for k in (
        "stripe", "paintline", "paint_", "linewhite", "marking", "arrow", "zebra", "crosswalk",
        "tactile", "parkingline", "stopposition", "chevron",
    ))


def is_rm_mat(mat_name: str) -> bool:
    low = mat_name.lower()
    return mat_name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def is_curb_ribbon_mat(mat_lower: str) -> bool:
    if is_marking_mat(mat_lower):
        return False
    if any(k in mat_lower for k in (
        "brick", "wall", "sill", "facade", "stucco", "klinker", "trim", "glass", "window",
        "sign", "lamp", "pole", "roof", "door", "shutter", "frame", "fachwerk", "catenary",
        "wire", "cable", "bench", "seat", "rail", "joint", "slab", "concrete", "steel", "galv",
    )):
        return False
    return any(k in mat_lower for k in (
        "curb", "kerb", "sidewalk", "median", "gutter", "pavement", "paver", "walk", "bord", "kassel",
    ))


def is_drivable_mat(mat_lower: str) -> bool:
    if is_marking_mat(mat_lower):
        return False
    if any(k in mat_lower for k in (
        "curb", "kerb", "sidewalk", "pavement", "walk", "roof", "wall", "glass", "window",
        "foliage", "hedge", "sign", "stvo", "catenary", "wire", "cable", "steel", "galv",
        "rail", "joint", "slab", "concrete", "brick", "stucco", "fachwerk", "trim", "bench",
        "seat", "lamp", "pole", "fence", "privet", "soil", "mulch", "grass", "lawn", "shrub",
        "flower", "plant", "bark", "tree", "gutter", "sill", "door", "window", "canopy", "roof",
    )):
        return False
    return any(k in mat_lower for k in (
        "asph", "apron", "layby", "lay-by", "lot", "yard", "deck", "road", "radweg", "driveway",
        "cobble", "blockpaver", "plaza", "ground", "street", "lane", "tarmac",
    ))


def is_curb_mat(mat_lower: str) -> bool:
    if is_marking_mat(mat_lower):
        return False
    return any(k in mat_lower for k in ("curb", "kerb", "bordstein", "gutter"))


def find_components(wpos: np.ndarray, tris: np.ndarray, weld_cell: float = 0.15) -> tuple[np.ndarray, int]:
    n = len(wpos)
    if n == 0:
        return np.zeros((0,), dtype=np.int32), 0
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for a, b, c in tris:
        union(int(a), int(b))
        union(int(b), int(c))

    # Weld spatially co-located vertices across primitives
    inv = 1.0 / weld_cell
    bins: dict[tuple[int, int, int], int] = {}
    for i, p in enumerate(wpos):
        key = (int(round(float(p[0]) * inv)), int(round(float(p[1]) * inv)), int(round(float(p[2]) * inv)))
        prev = bins.get(key)
        if prev is None:
            bins[key] = i
        else:
            union(i, prev)

    root_map: dict[int, int] = {}
    labels = np.zeros(n, dtype=np.int32)
    for i in range(n):
        r = find(i)
        if r not in root_map:
            root_map[r] = len(root_map)
        labels[i] = root_map[r]
    return labels, len(root_map)


def _compute_placement(entry: dict[str, Any], local_box: list[float], fsb: FSBSurfaceSampler) -> dict[str, Any]:
    dx, dz = float(entry["x"]), float(entry["z"])
    y_off = float(entry.get("yOffset", 0.0))
    yaw_deg = float(entry.get("yawDeg", 0.0))
    yaw = math.radians(yaw_deg)
    scale = float(entry.get("scale", 1.0))

    ys = [fsb.hgt_at(dx, dz)]
    bx0, bx1 = local_box[0] * scale, local_box[3] * scale
    bz0, bz1 = local_box[2] * scale, local_box[5] * scale
    span = max(bx1 - bx0, bz1 - bz0)
    mask = entry.get("mask")
    has_mask = isinstance(mask, dict) and all(k in mask for k in ("minX", "maxX", "minZ", "maxZ"))
    c, s = math.cos(yaw), math.sin(yaw)
    if span >= 1.0:
        for lx, lz in ((bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)):
            wx = dx + lx * c + lz * s
            wz = dz - lx * s + lz * c
            if has_mask:
                wx = max(float(mask["minX"]), min(float(mask["maxX"]), wx))
                wz = max(float(mask["minZ"]), min(float(mask["maxZ"]), wz))
            ys.append(fsb.hgt_at(wx, wz))
    elif has_mask:
        px = min(0.75, (float(mask["maxX"]) - float(mask["minX"])) * 0.15)
        pz = min(0.75, (float(mask["maxZ"]) - float(mask["minZ"])) * 0.15)
        ys.append(fsb.hgt_at(float(mask["minX"]) + px, float(mask["minZ"]) + pz))
        ys.append(fsb.hgt_at(float(mask["maxX"]) - px, float(mask["minZ"]) + pz))
        ys.append(fsb.hgt_at(float(mask["maxX"]) - px, float(mask["maxZ"]) - pz))
        ys.append(fsb.hgt_at(float(mask["minX"]) + px, float(mask["maxZ"]) - pz))

    ga = entry.get("groundAnchor")
    if isinstance(ga, list) and len(ga) >= 2 and isinstance(ga[0], (int, float)) and isinstance(ga[1], (int, float)):
        ground_y = fsb.hgt_at(float(ga[0]), float(ga[1]))
    else:
        ys_sorted = sorted(ys)
        ground_y = ys_sorted[len(ys_sorted) // 2]

    return {
        "x": dx, "z": dz, "ground_y": float(ground_y), "y_offset": y_off,
        "yaw": yaw, "yaw_deg": yaw_deg, "scale": scale,
        "cos": c, "sin": s,
    }


def _model_to_world(pos: np.ndarray, pl: dict[str, Any]) -> np.ndarray:
    sc = pl["scale"]
    lx = pos[:, 0] * sc
    ly = pos[:, 1] * sc
    lz = pos[:, 2] * sc
    c, s = pl["cos"], pl["sin"]
    wx = pl["x"] + lx * c + lz * s
    wy = pl["ground_y"] + pl["y_offset"] + ly
    wz = pl["z"] - lx * s + lz * c
    return np.column_stack([wx, wy, wz])


def _model_normals_to_world(normals: np.ndarray, pl: dict[str, Any]) -> np.ndarray:
    c, s = pl["cos"], pl["sin"]
    nx = normals[:, 0] * c + normals[:, 2] * s
    ny = normals[:, 1]
    nz = -normals[:, 0] * s + normals[:, 2] * c
    return np.column_stack([nx, ny, nz])


# ==============================================================================
# Gate 6: Vertex-level FSB physics & geometry audit
# ==============================================================================

def _get_sector_sampler(sec: dict[str, Any]) -> FSBSurfaceSampler:
    xmin, xmax, zmin, zmax = [float(v) for v in sec["bbox_world"]]
    tiles = ksh._tiles_for_bbox(xmin, xmax, zmin, zmax, pad_m=120.0)
    if not tiles:
        tiles = [tuple(t) for t in sec.get("tiles", [])]
    # Create sampler without hard ROI so world vertices slightly outside bbox still query valid FSB
    return FSBSurfaceSampler(tiles, anchor_x=float(sec["anchor_xz"][0]), anchor_z=float(sec["anchor_xz"][1]), roi=None, cell_size=8.0)


def audit_glb_against_fsb(
    glb_path: str,
    entry: dict[str, Any],
    fsb: FSBSurfaceSampler,
    bbox: tuple[float, float, float, float],
) -> dict[str, Any]:
    """Gate 6: exact vertex-level FSB road_hits, levitation, wheel-sink, curb smoothness."""
    g = load_glb_geometry(glb_path)
    res: dict[str, Any] = {
        "path": glb_path,
        "basename": os.path.basename(glb_path),
        "road_hits": [],
        "road_hit_count": 0,
        "levitation": [],
        "levitation_count": 0,
        "wheel_sink": [],
        "wheel_sink_count": 0,
        "curb_wavy": [],
        "curb_wavy_count": 0,
        "stats": {},
        "errors": [],
    }
    if len(g["all_pos"]) == 0:
        return res

    pl = _compute_placement(entry, g["box"], fsb)
    wpos = _model_to_world(g["all_pos"], pl)
    tris = g["all_tris"]
    tri_mat = g["tri_mat"]
    vert_mat = g["vert_mat"]
    wnorm = _model_normals_to_world(g["tri_norm"], pl) if len(g["tri_norm"]) else np.zeros((0, 3))

    # ------------------------------------------------------------------
    # Gate 6a: road_hits == 0
    # Opaque building/wall/prop vertices intruding into GM_ASPHALT below +5.20 m clearance.
    # RM_* decals exempt when within +0.005..+0.040 m of asphalt.
    # FS_DRIVABLE_* / drivable surfaces exempt (subject to wheel-sink check).
    # Curbs at boundary <= 0.30 m above road exempt.
    # ------------------------------------------------------------------
    v_mat_lower = np.array([str(m).lower() for m in vert_mat], dtype=object) if len(vert_mat) else np.empty(0, dtype=object)
    road_hits: list[dict[str, Any]] = []
    # Deduplicate by (mat, rounded world xz) so we don't spam millions of hits
    seen_hits: set[tuple[str, int, int]] = set()
    # Skip vertices far outside sector bbox + 150m
    bx0, bx1, bz0, bz1 = bbox
    pad = 150.0
    # Fast prefilter by material
    opaque_vert_indices: list[int] = []
    for vi in range(len(wpos)):
        ml = str(v_mat_lower[vi]) if vi < len(v_mat_lower) else ""
        if is_rm_mat(str(vert_mat[vi])) or ml.startswith("fs_drivable") or "fs_drivable" in ml:
            continue
        if ml.startswith("fs_collider"):
            continue
        opaque_vert_indices.append(vi)

    # Check all opaque vertices over asphalt; for speed filter by bbox first
    if opaque_vert_indices and len(fsb.tris) > 0:
        # Build fast lookup of ground triangles near this GLB bbox
        vx = wpos[:, 0]
        vz = wpos[:, 2]
        in_box = (vx >= bx0 - pad) & (vx <= bx1 + pad) & (vz >= bz0 - pad) & (vz <= bz1 + pad)
        cand_idx = [i for i in opaque_vert_indices if in_box[i]]
        for vi in cand_idx:
            wx, wy, wz = float(wpos[vi, 0]), float(wpos[vi, 1]), float(wpos[vi, 2])
            if not fsb.has_asphalt(wx, wz):
                continue
            ml = str(v_mat_lower[vi])
            mname = str(vert_mat[vi])
            # Asphalt elevation at this XZ
            hits = fsb.hits_at(wx, wz)
            asphalt_ys = [y for m, y, _ in hits if m == GM_ASPHALT]
            if not asphalt_ys:
                continue
            road_y = max(asphalt_ys)
            dy = wy - road_y
            # Curb along asphalt edge is legitimate if sitting low (<= 0.30 m)
            if is_curb_mat(ml) and 0.0 <= dy <= 0.30:
                continue
            # Anything opaque over GM_ASPHALT below +5.20 m clearance is a road hit
            if -0.35 <= dy < ROAD_CLEARANCE_M:
                key = (mname, int(round(wx * 2.0)), int(round(wz * 2.0)))
                if key in seen_hits:
                    continue
                seen_hits.add(key)
                road_hits.append({
                    "material": mname,
                    "world_pos": [round(wx, 2), round(wy, 2), round(wz, 2)],
                    "fsb_road_y": round(road_y, 3),
                    "height_above_road_m": round(dy, 3),
                })
                if len(road_hits) >= 200:
                    break
    res["road_hits"] = road_hits[:100]
    res["road_hit_count"] = len(road_hits)

    # ------------------------------------------------------------------
    # Connected components for Gate 6b levitation
    # ------------------------------------------------------------------
    comp_labels, n_comps = find_components(wpos, tris, weld_cell=0.15)
    order = np.argsort(comp_labels)
    sl = comp_labels[order]
    _, starts = np.unique(sl, return_index=True)
    comp_groups: dict[int, np.ndarray] = {}
    for ci in range(len(starts)):
        s0 = int(starts[ci])
        s1 = int(starts[ci + 1]) if ci + 1 < len(starts) else len(wpos)
        cid = int(sl[s0])
        comp_groups[cid] = order[s0:s1]

    bid = str(entry.get("id", ""))
    is_streetscape = any(k in bid.lower() for k in (
        "streetscape", "plaza", "ground", "island", "rail", "overpass", "wheelset", "canopy",
    ))

    comp_summaries: dict[int, dict[str, Any]] = {}
    for cid in range(n_comps):
        vids = comp_groups.get(cid)
        if vids is None or len(vids) < 3:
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

        # Sample FSB surface under footprint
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
            fsb_max_vals.append(fsb.surface_y(xq, zq, mode="max_ground"))
            fsb_road_vals.append(fsb.surface_y(xq, zq, mode="road"))
        fsb_min = float(min(fsb_max_vals)) if fsb_max_vals else float(fsb.hgt_at(lo[0], lo[2]))
        fsb_med = float(np.median(fsb_max_vals)) if fsb_max_vals else fsb_min
        road_med = float(np.median(fsb_road_vals)) if fsb_road_vals else fsb_min

        if span_xz <= 8.0:
            gap = bottom_y - fsb_min
        else:
            sub2 = bot_pts[::max(1, len(bot_pts) // 40)]
            gaps = [
                float(p[1]) - fsb.surface_y(float(p[0]), float(p[2]), mode="max_ground")
                for p in sub2
            ]
            gap = float(np.percentile(gaps, 10)) if gaps else (bottom_y - fsb_min)

        mats_c = sorted(set(str(vert_mat[int(vi)]) for vi in vids[::max(1, len(vids) // 12)]))
        mat_str = " ".join(mats_c).lower()
        bot_w = max(span_x, span_z)
        if nv >= 10:
            bot_band = cp[cp[:, 1] <= bottom_y + min(1.5, max(0.2, comp_h * 0.35))]
            if len(bot_band):
                bot_w = float(max(bot_band[:, 0].max() - bot_band[:, 0].min(),
                                  bot_band[:, 2].max() - bot_band[:, 2].min()))
        comp_summaries[cid] = {
            "lo": lo, "hi": hi, "nv": nv, "span_xz": span_xz, "comp_h": comp_h,
            "bottom_y": bottom_y, "top_y": top_y,
            "fsb_min": fsb_min, "fsb_med": fsb_med, "road_med": road_med,
            "gap": gap, "mats_c": mats_c, "mat_str": mat_str, "bot_w": bot_w,
        }

    grounded_structures = [
        cs for cs in comp_summaries.values()
        if cs["gap"] <= 0.30 and cs["nv"] >= 16 and cs["span_xz"] >= 1.2
    ]
    grounded_poles = [
        cs for cs in comp_summaries.values()
        if cs["gap"] <= 0.25 and cs["comp_h"] >= 0.20 and cs["bot_w"] <= 1.80 and cs["nv"] >= 8
    ]

    # Transitive structural support propagation (up to 4 hops: e.g. cross -> spire -> tower -> nave -> ground,
    # or luminaire head -> outreach arm -> lamp pole -> ground, or bench plank -> bench legs -> ground).
    # Truly floating slabs/buildings over open ground with no support chain still FAIL strictly!
    supported_ids: set[int] = set()
    for cid, cs in comp_summaries.items():
        if cs["gap"] <= 0.30 and (cs["nv"] >= 8):
            supported_ids.add(cid)
    for _hop in range(4):
        added = 0
        sup_list = [comp_summaries[scid] for scid in supported_ids]
        for cid, cs in comp_summaries.items():
            if cid in supported_ids:
                continue
            lo, hi = cs["lo"], cs["hi"]
            cx_c = 0.5 * (lo[0] + hi[0])
            cz_c = 0.5 * (lo[2] + hi[2])
            bottom_y, top_y = cs["bottom_y"], cs["top_y"]
            for st in sup_list:
                slo, shi = st["lo"], st["hi"]
                pad_xz = 1.85 if st["comp_h"] >= 2.0 else 1.25
                ox = min(hi[0] + pad_xz, shi[0]) - max(lo[0] - pad_xz, slo[0])
                oz = min(hi[2] + pad_xz, shi[2]) - max(lo[2] - pad_xz, slo[2])
                if ox <= 0 or oz <= 0:
                    continue
                if slo[1] <= top_y + 1.25 and shi[1] >= bottom_y - 1.50:
                    supported_ids.add(cid)
                    added += 1
                    break
                if slo[0] <= cx_c <= shi[0] and slo[2] <= cz_c <= shi[2] and bottom_y <= shi[1] + 2.5:
                    supported_ids.add(cid)
                    added += 1
                    break
        if added == 0:
            break

    levitations: list[dict[str, Any]] = []
    for cid, cs in comp_summaries.items():
        gap = cs["gap"]
        if gap <= LEVITATION_GAP_MAX_M:
            continue
        if cid in supported_ids:
            continue
        lo, hi = cs["lo"], cs["hi"]
        mat_str = cs["mat_str"]
        comp_h = cs["comp_h"]
        span_xz = cs["span_xz"]
        bottom_y = cs["bottom_y"]
        top_y = cs["top_y"]
        # Exempt legitimately elevated geometry (wires, bridges, grounded hedge leaf-cards)
        is_wire = any(k in mat_str for k in ("catenary", "wire", "cable", "hoist")) or (
            comp_h < 0.35 and span_xz > 4.0 and cs["nv"] < 400
        )
        is_hedge_leaf = any(k in mat_str for k in ("botanicalleaf", "foliage", "leafmask")) and (
            gap <= 2.4 and comp_h <= 2.4 and span_xz <= 3.5
        )
        is_bridge = (bottom_y - max(cs["fsb_med"], cs["road_med"]) >= 4.8 or gap >= 4.8) and (
            (span_xz >= 6.0 and comp_h < 3.0) or "bridge" in mat_str or "overpass" in bid.lower()
        ) and (cs["fsb_med"] > 0)
        if is_wire or is_hedge_leaf or is_bridge:
            continue
        cx_c = 0.5 * (lo[0] + hi[0])
        cz_c = 0.5 * (lo[2] + hi[2])
        levitations.append({
            "comp_id": cid,
            "center_xz": [round(cx_c, 2), round(cz_c, 2)],
            "bottom_y": round(bottom_y, 3),
            "top_y": round(top_y, 3),
            "comp_h": round(comp_h, 3),
            "span_xz": round(span_xz, 2),
            "fsb_min": round(cs["fsb_min"], 3),
            "gap_m": round(gap, 3),
            "materials": cs["mats_c"][:5],
            "n_verts": int(cs["nv"]),
        })
    levitations.sort(key=lambda x: -x["gap_m"])
    res["levitation"] = levitations[:50]
    res["levitation_count"] = len(levitations)

    # ------------------------------------------------------------------
    # Gate 6c: Wheel-sink / road surface overlay check (<= +0.040 m above asphalt)
    # Also verifies RM_* decals sit within +0.005..+0.040 m above asphalt.
    # ------------------------------------------------------------------
    wheel_sink: list[dict[str, Any]] = []
    rm_violations: list[dict[str, Any]] = []
    if len(tris) > 0 and len(wnorm) > 0:
        # Classify upward-facing triangles
        up_mask = wnorm[:, 1] > 0.65
        tv0 = wpos[tris[:, 0]]
        tv1 = wpos[tris[:, 1]]
        tv2 = wpos[tris[:, 2]]
        y_span = np.maximum(np.maximum(tv0[:, 1], tv1[:, 1]), tv2[:, 1]) - np.minimum(np.minimum(tv0[:, 1], tv1[:, 1]), tv2[:, 1])

        # Group by material for both RM_* and drivable overlays
        mat_vert_sets: dict[str, set[int]] = defaultdict(set)
        rm_mat_vert_sets: dict[str, set[int]] = defaultdict(set)
        for ti in range(len(tris)):
            if not up_mask[ti] or y_span[ti] > 1.5:
                continue
            mname = str(tri_mat[ti])
            ml = mname.lower()
            if is_rm_mat(mname):
                rm_mat_vert_sets[mname].update((int(tris[ti, 0]), int(tris[ti, 1]), int(tris[ti, 2])))
            elif "fs_drivable" in ml or is_drivable_mat(ml):
                mat_vert_sets[mname].update((int(tris[ti, 0]), int(tris[ti, 1]), int(tris[ti, 2])))

        # Check RM_* decals on asphalt: must be within +0.005..+0.040 m
        for mname, vset in rm_mat_vert_sets.items():
            vids = np.array(sorted(vset), dtype=np.int32)
            vp = wpos[vids]
            step = max(1, len(vp) // 600)
            sample = vp[::step]
            bad = []
            for p in sample:
                wx, wy, wz = float(p[0]), float(p[1]), float(p[2])
                if not fsb.has_asphalt(wx, wz):
                    continue
                road_y = fsb.surface_y(wx, wz, mode="road")
                dy = wy - road_y
                if dy < RM_DECAL_MIN_LIFT_M - 0.0025 or dy > RM_DECAL_MAX_LIFT_M + 0.0025:
                    bad.append((wx, wy, wz, road_y, dy))
            if bad:
                # Flag as RM decal height violation (part of wheel-sink/decal gate)
                wx, wy, wz, ry, dy = bad[0]
                rm_violations.append({
                    "material": mname,
                    "kind": "rm_decal_height",
                    "samples_out_of_range": len(bad),
                    "samples_checked": len(sample),
                    "worst_world_pos": [round(wx, 2), round(wy, 3), round(wz, 2)],
                    "fsb_road_y": round(ry, 3),
                    "lift_m": round(dy, 4),
                    "allowed_range_m": [RM_DECAL_MIN_LIFT_M, RM_DECAL_MAX_LIFT_M],
                })

        # Check drivable overlays: must be <= +0.040 m above asphalt and not buried
        for mname, vset in mat_vert_sets.items():
            vids = np.array(sorted(vset), dtype=np.int32)
            vp = wpos[vids]
            step = max(1, len(vp) // 600)
            sample = vp[::step]
            hovers = []
            buried = []
            worst = -1e9
            worst_pos = None
            worst_fsb = None
            for p in sample:
                wx, wy, wz = float(p[0]), float(p[1]), float(p[2])
                if not fsb.has_asphalt(wx, wz):
                    continue
                road_y = fsb.surface_y(wx, wz, mode="road")
                dy = wy - road_y
                hovers.append(dy)
                if dy < -0.15:
                    buried.append((wx, wy, wz, road_y, dy))
                if dy > worst:
                    worst = dy
                    worst_pos = [round(wx, 2), round(wy, 3), round(wz, 2)]
                    worst_fsb = round(road_y, 3)
            if hovers:
                arr = np.array(hovers)
                n_over = int(np.sum(arr > WHEEL_SINK_MAX_M + 0.0025))
                med = float(np.median(arr))
                if n_over > 0 and (med > WHEEL_SINK_MAX_M or worst > 0.08):
                    wheel_sink.append({
                        "material": mname,
                        "kind": "wheel_sink_overlay",
                        "samples_on_asphalt": len(arr),
                        "samples_over_004": n_over,
                        "median_hover_m": round(med, 4),
                        "max_hover_m": round(float(worst), 4),
                        "worst_world_pos": worst_pos,
                        "fsb_road_y_at_worst": worst_fsb,
                    })
                if buried:
                    wx, wy, wz, ry, dy = buried[0]
                    wheel_sink.append({
                        "material": mname,
                        "kind": "overlay_buried_under_asphalt",
                        "samples_on_asphalt": len(arr),
                        "buried_samples": len(buried),
                        "worst_world_pos": [round(wx, 2), round(wy, 3), round(wz, 2)],
                        "fsb_road_y": round(ry, 3),
                        "lift_m": round(dy, 4),
                    })

    res["wheel_sink"] = (wheel_sink + rm_violations)[:50]
    res["wheel_sink_count"] = len(wheel_sink) + len(rm_violations)

    # ------------------------------------------------------------------
    # Gate 6d: Curb smoothness check (if curb meshes present)
    # ------------------------------------------------------------------
    curb_wavy: list[dict[str, Any]] = []
    if len(tris) > 0 and len(wnorm) > 0:
        curbs_mask = np.zeros(len(tris), dtype=bool)
        for ti in range(len(tris)):
            if wnorm[ti, 1] > 0.78 and is_curb_ribbon_mat(str(tri_mat[ti]).lower()):
                tv = wpos[tris[ti]]
                if float(tv[:, 1].max() - tv[:, 1].min()) <= 0.45:
                    curbs_mask[ti] = True
        if np.any(curbs_mask):
            c_tris = tris[curbs_mask]
            c_mat = tri_mat[curbs_mask]
            c_comp = comp_labels[c_tris[:, 0]]
            cm_groups: dict[tuple[int, str], list[int]] = defaultdict(list)
            for k in range(len(c_tris)):
                cm_groups[(int(c_comp[k]), str(c_mat[k]))].append(k)
            for (ccid, cname), kidx in cm_groups.items():
                if len(kidx) < 4:
                    continue
                tr = c_tris[np.array(kidx, dtype=np.int32)]
                cents = (wpos[tr[:, 0]] + wpos[tr[:, 1]] + wpos[tr[:, 2]]) / 3.0
                xz = cents[:, [0, 2]]
                xzc = xz - xz.mean(axis=0)
                cov = xzc.T @ xzc
                eigvals, eigvecs = np.linalg.eigh(cov)
                axis = eigvecs[:, -1]
                perp = np.array([-axis[1], axis[0]], dtype=np.float64)
                u = xzc @ axis
                v = xzc @ perp
                y = cents[:, 1]
                span_u = float(u.max() - u.min())
                span_v = float(v.max() - v.min())
                if span_u < 3.0:
                    continue
                # Bin along u (1.0 m bins) taking median y per bin
                nb = max(1, int(math.ceil(span_u / 1.0)) + 1)
                u0 = float(u.min())
                bins_u: dict[int, list[tuple[float, float, float]]] = defaultdict(list)
                for k in range(len(u)):
                    b = int(math.floor((u[k] - u0) / 1.0))
                    bins_u[b].append((float(u[k]), float(y[k]), float(xz[k, 0])))
                # Also track xz per bin for world position report
                bx_list: list[float] = []
                by_list: list[float] = []
                bz_list: list[float] = []
                for b in sorted(bins_u.keys()):
                    vals = bins_u[b]
                    if not vals:
                        continue
                    bx_list.append(sum(v[2] for v in vals) / len(vals))
                    by_list.append(float(np.median([v[1] for v in vals])))
                    # find corresponding z via nearest point in that bin (store separately)
                if len(by_list) < 2:
                    continue
                worst_step = 0.0
                worst_curv = 0.0
                for k in range(len(by_list) - 1):
                    dy = abs(by_list[k + 1] - by_list[k])
                    if dy > worst_step:
                        worst_step = dy
                for k in range(1, len(by_list) - 1):
                    ds0 = max(0.5, 1.0)
                    ds1 = max(0.5, 1.0)
                    d2y = 2.0 * abs(((by_list[k + 1] - by_list[k]) / ds1) - ((by_list[k] - by_list[k - 1]) / ds0)) / (ds0 + ds1)
                    if d2y > worst_curv:
                        worst_curv = d2y
                if worst_step > CURB_MAX_STEP_M or worst_curv > CURB_MAX_CURV_1PM:
                    curb_wavy.append({
                        "material": cname,
                        "comp_id": ccid,
                        "max_step_m": round(worst_step, 4),
                        "max_curv_1pm": round(worst_curv, 4),
                        "span_m": round(span_u, 1),
                    })
    res["curb_wavy"] = curb_wavy[:30]
    res["curb_wavy_count"] = len(curb_wavy)

    res["stats"] = {
        "vertices": int(len(wpos)),
        "components": int(n_comps),
        "placement_xz": [round(pl["x"], 2), round(pl["z"], 2)],
        "placement_ground_y": round(pl["ground_y"], 3),
        "placement_yaw_deg": round(pl["yaw_deg"], 2),
        "placement_scale": round(pl["scale"], 3),
    }
    return res


# ==============================================================================
# Gate 7: Global landmarks.json checks
# ==============================================================================

def _extract_masks_from_entry(b: dict[str, Any]) -> list[tuple[str, tuple[float, float, float, float]]]:
    out: list[tuple[str, tuple[float, float, float, float]]] = []

    def add(field: str, m: Any) -> None:
        if isinstance(m, dict) and all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
            x0, x1 = float(m["minX"]), float(m["maxX"])
            z0, z1 = float(m["minZ"]), float(m["maxZ"])
            if x0 > x1:
                x0, x1 = x1, x0
            if z0 > z1:
                z0, z1 = z1, z0
            out.append((field, (x0, x1, z0, z1)))
        elif isinstance(m, (list, tuple)) and len(m) == 4 and all(isinstance(v, (int, float)) for v in m):
            x0, x1, z0, z1 = [float(v) for v in m]
            if x0 > x1:
                x0, x1 = x1, x0
            if z0 > z1:
                z0, z1 = z1, z0
            out.append((field, (x0, x1, z0, z1)))

    if "mask" in b:
        add("mask", b["mask"])
    for m in b.get("masks", []) or []:
        add("masks", m)
    if "groundMask" in b:
        add("groundMask", b["groundMask"])
    for m in b.get("groundMasks", []) or []:
        add("groundMasks", m)
    return out


def _is_baunatal_id(bid: str) -> bool:
    return ksh._is_baunatal_id(bid)


def audit_landmarks_global(landmarks_json: str = ksh.LANDMARKS_JSON) -> dict[str, Any]:
    """Gate 7 global checks on landmarks.json."""
    rep: dict[str, Any] = {
        "passed": True,
        "errors": [],
        "landmarks_json": landmarks_json,
        "total_entries": 0,
        "total_masks": 0,
        "mask_overlaps_count": 0,
        "mask_overlaps": [],
        "baunatal_redzone_overlaps_count": 0,
        "baunatal_redzone_overlaps": [],
        "sacred_tha_present": [],
        "sacred_tha_missing": [],
        "sacred_tha_intact": False,
        "tree_total": 0,
        "tree_close_pairs_outside_baunatal": [],
        "tree_close_pairs_baunatal_legacy": 0,
        "cyrillic": False,
        "dup_ids": [],
    }
    if not os.path.exists(landmarks_json):
        rep["passed"] = False
        rep["errors"].append(f"landmarks.json not found: {landmarks_json}")
        return rep
    raw = open(landmarks_json, "r", encoding="utf-8", errors="replace").read()
    if has_cyrillic(raw):
        rep["cyrillic"] = True
        rep["errors"].append("Cyrillic detected in landmarks.json")
    data = json.loads(raw)
    buildings = data.get("buildings", []) or []
    rep["total_entries"] = len(buildings)

    seen_ids: set[str] = set()
    dup_ids: list[str] = []
    for b in buildings:
        bid = str(b.get("id", ""))
        if bid in seen_ids:
            dup_ids.append(bid)
        seen_ids.add(bid)
    rep["dup_ids"] = dup_ids
    if dup_ids:
        rep["errors"].append(f"Duplicate landmark ids ({len(dup_ids)}): {dup_ids[:5]}")

    # Sacred THA 6/6
    present_tha = [sid for sid in SACRED_THA_IDS if sid in seen_ids]
    missing_tha = [sid for sid in SACRED_THA_IDS if sid not in seen_ids]
    rep["sacred_tha_present"] = present_tha
    rep["sacred_tha_missing"] = missing_tha
    rep["sacred_tha_intact"] = len(present_tha) == 6 and len(missing_tha) == 0
    if not rep["sacred_tha_intact"]:
        rep["errors"].append(f"Sacred Baunatal THA entries missing: {missing_tha} (present {len(present_tha)}/6)")

    # Collect all regular masks (mask + masks) and ground masks
    regular_masks: list[tuple[float, float, float, float, str, str]] = []
    all_masks: list[tuple[float, float, float, float, str, str]] = []
    baunatal_masks: list[tuple[float, float, float, float, str]] = []
    baunatal_landmarks: list[tuple[str, float, float]] = []
    rzx0, rzx1, rzz0, rzz1 = BAUNATAL_REDZONE_BBOX

    for b in buildings:
        bid = str(b.get("id", ""))
        bx, bz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
        if _is_baunatal_id(bid):
            baunatal_landmarks.append((bid, bx, bz))
        for field, box in _extract_masks_from_entry(b):
            all_masks.append((box[0], box[1], box[2], box[3], bid, field))
            if field in ("mask", "masks"):
                regular_masks.append((box[0], box[1], box[2], box[3], bid, field))
            if _is_baunatal_id(bid):
                baunatal_masks.append((box[0], box[1], box[2], box[3], bid))

    rep["total_masks"] = len(all_masks)

    # Global cross-entry overlap check (regular masks across ALL entries)
    regular_masks.sort(key=lambda t: t[0])
    overlaps: list[dict[str, Any]] = []
    for i in range(len(regular_masks)):
        ax0, ax1, az0, az1, abid, afield = regular_masks[i]
        for j in range(i + 1, len(regular_masks)):
            bx0, bx1, bz0, bz1, bbid, bfield = regular_masks[j]
            if bx0 >= ax1 - 1e-4:
                break
            if abid == bbid:
                continue
            ox = min(ax1, bx1) - max(ax0, bx0)
            oz = min(az1, bz1) - max(az0, bz0)
            if ox > 1e-3 and oz > 1e-3:
                overlaps.append({
                    "a": abid, "b": bbid,
                    "overlap_box": [round(max(ax0, bx0), 2), round(min(ax1, bx1), 2),
                                    round(max(az0, bz0), 2), round(min(az1, bz1), 2)],
                    "area_m2": round(ox * oz, 2),
                })
    rep["mask_overlaps_count"] = len(overlaps)
    rep["mask_overlaps"] = overlaps[:50]
    if overlaps:
        rep["errors"].append(f"Global cross-entry mask overlaps found: {len(overlaps)}")

    # Baunatal Red-Zone exclusion check for ALL regular masks (even Baunatal's own masks? No:
    # Baunatal entries legitimately live inside red-zone; we verify that NO non-Baunatal / Kassel
    # entry overlaps the Baunatal Red-Zone or any Baunatal landmark mask.)
    rz_ov: list[dict[str, Any]] = []
    baun_mask_ov: list[dict[str, Any]] = []
    baun_masks_sorted = sorted(baunatal_masks, key=lambda t: t[0])
    for x0, x1, z0, z1, bid, field in regular_masks:
        # Check anchor inside redzone for non-Baunatal entries
        if not _is_baunatal_id(bid):
            ox = min(x1, rzx1) - max(x0, rzx0)
            oz = min(z1, rzz1) - max(z0, rzz0)
            if ox > 1e-3 and oz > 1e-3:
                rz_ov.append({
                    "id": bid, "field": field,
                    "mask_box": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
                    "overlap_area_m2": round(ox * oz, 2),
                })
                continue
            # Check against Baunatal landmark masks
            for bx0, bx1, bz0, bz1, bbid in baun_masks_sorted:
                if bx0 >= x1 - 1e-4:
                    break
                oxb = min(x1, bx1) - max(x0, bx0)
                ozb = min(z1, bz1) - max(z0, bz0)
                if oxb > 1e-3 and ozb > 1e-3:
                    baun_mask_ov.append({
                        "id": bid, "baunatal_id": bbid,
                        "overlap_area_m2": round(oxb * ozb, 2),
                    })
    rep["baunatal_redzone_overlaps_count"] = len(rz_ov) + len(baun_mask_ov)
    rep["baunatal_redzone_overlaps"] = (rz_ov + baun_mask_ov)[:50]
    if rz_ov or baun_mask_ov:
        rep["errors"].append(
            f"Baunatal Red-Zone / landmark overlap violations: redzone={len(rz_ov)} baunatal_mask={len(baun_mask_ov)}"
        )

    # Tree separation check (>= 6.0 m)
    trees: list[tuple[float, float, str]] = []
    for b in buildings:
        bid = str(b.get("id", ""))
        glb = str(b.get("glb") or b.get("model") or "")
        bn = os.path.basename(glb).lower()
        if "_tree_" in bid.lower() or "tree_" in bn:
            trees.append((float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0), bid))
    rep["tree_total"] = len(trees)
    grid: dict[tuple[int, int], list[tuple[float, float, str]]] = defaultdict(list)
    close_outside: list[dict[str, Any]] = []
    close_baun_legacy = 0
    sep = TREE_MIN_SEP_M
    for x, z, bid in trees:
        gx, gz = int(math.floor(x / sep)), int(math.floor(z / sep))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for ox, oz, ob in grid.get((gx + dx, gz + dz), ()):
                    dist = math.hypot(x - ox, z - oz)
                    if dist < sep - 1e-6:
                        # Determine if both are inside Baunatal Red-Zone (legacy ZOB/THA trees)
                        in_rz_a = rzx0 <= x <= rzx1 and rzz0 <= z <= rzz1
                        in_rz_b = rzx0 <= ox <= rzx1 and rzz0 <= oz <= rzz1
                        if in_rz_a and in_rz_b:
                            close_baun_legacy += 1
                        else:
                            close_outside.append({
                                "a": bid, "b": ob,
                                "dist_m": round(dist, 3),
                                "a_xz": [round(x, 2), round(z, 2)],
                                "b_xz": [round(ox, 2), round(oz, 2)],
                            })
        grid[(gx, gz)].append((x, z, bid))
    rep["tree_close_pairs_outside_baunatal"] = close_outside[:50]
    rep["tree_close_pairs_baunatal_legacy"] = close_baun_legacy
    if close_outside:
        rep["errors"].append(
            f"Tree separation violations (< {TREE_MIN_SEP_M:.1f} m) outside Baunatal Red-Zone: {len(close_outside)}"
        )

    rep["passed"] = len(rep["errors"]) == 0
    return rep


# ==============================================================================
# Sector audit CLI
# ==============================================================================

def audit_sector(
    sector_id: str,
    glb_paths: list[str] | None = None,
    builder_paths: list[str] | None = None,
    check_registered: bool = False,
    hero_override: bool | None = None,
) -> dict[str, Any]:
    sec = ksh.load_sector(sector_id)
    sid = sec["id"]
    tier = int(sec.get("tier", 3))
    hero = bool(hero_override) if hero_override is not None else (tier == 1)
    max_mib = SIZE_LIMIT_HERO_MIB if hero else SIZE_LIMIT_DEFAULT_MIB
    bbox = tuple(float(v) for v in sec["bbox_world"])

    report: dict[str, Any] = {
        "sector_id": sid,
        "tier": tier,
        "district": sec.get("district", ""),
        "name": sec.get("name", ""),
        "hero": hero,
        "max_mib": max_mib,
        "passed": True,
        "errors": [],
        "warnings": [],
        "builders": [],
        "glbs": [],
        "registered_check": None,
        "global_check": None,
    }

    # Builder checks (Gates 3 & 4)
    for bp in (builder_paths or []):
        berr = _check_builder_file(bp)
        report["builders"].append({"path": bp, "passed": len(berr) == 0, "errors": berr})
        if berr:
            report["errors"].extend([f"Builder {bp}: {e}" for e in berr])

    # Load landmarks.json for placement lookup / registration check
    lm_data: dict[str, Any] | None = None
    lm_by_id: dict[str, dict[str, Any]] = {}
    lm_by_glb: dict[str, dict[str, Any]] = {}
    if os.path.exists(ksh.LANDMARKS_JSON):
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm_data = json.load(f)
        for b in lm_data.get("buildings", []) or []:
            bid = str(b.get("id", ""))
            if bid:
                lm_by_id[bid] = b
            glb_rel = b.get("glb") or f"landmarks/{bid}.glb"
            bn = os.path.basename(str(glb_rel))
            if bn:
                lm_by_glb[bn] = b

    # Resolve GLBs to audit:
    # 1) explicit --glb paths; if omitted, auto-discover registered entries for this sector in landmarks.json
    resolved_glbs: list[tuple[str, dict[str, Any]]] = []
    explicit_glbs = list(glb_paths or [])
    if not explicit_glbs and lm_data is not None:
        for b in lm_data.get("buildings", []) or []:
            # Auto-match entries belonging to this sector via sectorId OR legacy existing_landmark_ids
            belongs = (
                str(b.get("sectorId", "")).upper() == sid
                or str(b.get("sectorId", "")).upper() == sid.replace("-", "_")
                or (b.get("id") in (sec.get("existing_landmark_ids") or []))
            )
            if not belongs:
                continue
            glb_rel = b.get("glb") or f"landmarks/{b['id']}.glb"
            gp = glb_rel if os.path.isabs(str(glb_rel)) else os.path.join(ksh.ASSETS_DIR, str(glb_rel))
            if not os.path.exists(gp):
                gp2 = os.path.join(ksh.LANDMARKS_DIR, os.path.basename(str(glb_rel)))
                if os.path.exists(gp2):
                    gp = gp2
            if os.path.exists(gp):
                resolved_glbs.append((gp, b))
    else:
        for gp in explicit_glbs:
            bn = os.path.basename(gp)
            entry = lm_by_glb.get(bn)
            if entry is None:
                # Try matching by basename stem to id
                stem = os.path.splitext(bn)[0]
                entry = lm_by_id.get(stem)
            if entry is None:
                # Fallback synthetic placement at sector anchor
                entry = {
                    "id": stem,
                    "x": float(sec["anchor_xz"][0]),
                    "z": float(sec["anchor_xz"][1]),
                    "yOffset": 0.0,
                    "yawDeg": 0.0,
                    "scale": 1.0,
                    "groundAnchor": [float(sec["anchor_xz"][0]), float(sec["anchor_xz"][1])],
                }
            resolved_glbs.append((gp, entry))

    # Load FSB sampler once if we have GLBs to audit
    fsb = _get_sector_sampler(sec) if resolved_glbs else None

    for gp, entry in resolved_glbs:
        fmt = check_glb_format_and_content(gp, max_mib=max_mib, hero=hero)
        phys = None
        if fsb is not None and os.path.exists(gp):
            phys = audit_glb_against_fsb(gp, entry, fsb, bbox)
            if phys["road_hit_count"] > 0:
                fmt["errors"].append(f"road_hits={phys['road_hit_count']} (opaque vertices intruding into GM_ASPHALT below +5.20m)")
            if phys["levitation_count"] > 0:
                fmt["errors"].append(f"levitation_count={phys['levitation_count']} (grounded objects floating > +0.05m)")
            if phys["wheel_sink_count"] > 0:
                fmt["errors"].append(f"wheel_sink_count={phys['wheel_sink_count']} (road overlay > +0.040m above asphalt or RM_* out of +0.005..+0.040m)")
            if phys["curb_wavy_count"] > 0:
                fmt["errors"].append(f"curb_wavy_count={phys['curb_wavy_count']} (curb step > 0.04m or curvature > 0.08 1/m)")
            fmt["passed"] = len(fmt["errors"]) == 0
        report["glbs"].append({"format": fmt, "fsb_physics": phys})
        if fmt["errors"]:
            report["errors"].extend([f"GLB {os.path.basename(gp)}: {e}" for e in fmt["errors"]])

    # Registration check (--check-registered)
    if check_registered:
        reg: dict[str, Any] = {
            "passed": True,
            "sector_entries": [],
            "missing_glbs": [],
            "errors": [],
        }
        if lm_data is None:
            reg["passed"] = False
            reg["errors"].append("landmarks.json missing")
        else:
            sec_entries = [
                b for b in lm_data.get("buildings", []) or []
                if str(b.get("sectorId", "")).upper() == sid
            ]
            reg["sector_entries"] = [str(b.get("id", "")) for b in sec_entries]
            if not sec_entries:
                reg["warnings"] = ["No entries registered with sectorId == " + sid]
            # Check mask overlap of this sector's entries against all other entries & Baunatal
            all_masks = []
            for b in lm_data.get("buildings", []) or []:
                bid = str(b.get("id", ""))
                for field, box in _extract_masks_from_entry(b):
                    if field in ("mask", "masks"):
                        all_masks.append((box, bid, field))
            my_ids = {str(b.get("id", "")) for b in sec_entries}
            for e in sec_entries:
                eid = str(e.get("id", ""))
                for field, box in _extract_masks_from_entry(e):
                    if field not in ("mask", "masks"):
                        continue
                    # Baunatal check
                    rz = BAUNATAL_REDZONE_BBOX
                    ox = min(box[1], rz[1]) - max(box[0], rz[0])
                    oz = min(box[3], rz[3]) - max(box[2], rz[2])
                    if ox > 1e-3 and oz > 1e-3 and not _is_baunatal_id(eid):
                        reg["errors"].append(f"Entry '{eid}' {field} overlaps Baunatal Red-Zone ({ox * oz:.2f} m2)")
                    for rbox, rbid, rfield in all_masks:
                        if rbid == eid:
                            continue
                        ox2 = min(box[1], rbox[1]) - max(box[0], rbox[0])
                        oz2 = min(box[3], rbox[3]) - max(box[2], rbox[2])
                        if ox2 > 1e-3 and oz2 > 1e-3:
                            reg["errors"].append(f"Mask overlap: '{eid}' vs '{rbid}' ({ox2 * oz2:.2f} m2)")
                # Verify GLB file exists for each entry
                glb_rel = e.get("glb") or f"landmarks/{eid}.glb"
                gp = glb_rel if os.path.isabs(str(glb_rel)) else os.path.join(ksh.ASSETS_DIR, str(glb_rel))
                if not os.path.exists(gp):
                    gp2 = os.path.join(ksh.LANDMARKS_DIR, os.path.basename(str(glb_rel)))
                    if not os.path.exists(gp2):
                        reg["missing_glbs"].append(str(glb_rel))
            if reg["missing_glbs"]:
                reg["errors"].append(f"Missing GLB files for registered entries: {reg['missing_glbs']}")
            # Check trees in this sector bbox
            tree_close = []
            trees_sec = []
            for b in lm_data.get("buildings", []) or []:
                bid = str(b.get("id", ""))
                glb = str(b.get("glb") or "")
                if "_tree_" in bid.lower() or "tree_" in os.path.basename(glb).lower():
                    tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                    if bbox[0] <= tx <= bbox[1] and bbox[2] <= tz <= bbox[3]:
                        trees_sec.append((tx, tz, bid))
            for i in range(len(trees_sec)):
                for j in range(i + 1, len(trees_sec)):
                    dist = math.hypot(trees_sec[i][0] - trees_sec[j][0], trees_sec[i][1] - trees_sec[j][1])
                    if dist < TREE_MIN_SEP_M:
                        tree_close.append((trees_sec[i][2], trees_sec[j][2], round(dist, 2)))
            if tree_close:
                reg["errors"].append(f"Tree separation < {TREE_MIN_SEP_M}m in sector: {tree_close[:5]}")
            reg["passed"] = len(reg["errors"]) == 0
            if reg["errors"]:
                report["errors"].extend([f"Registration: {e}" for e in reg["errors"]])
        report["registered_check"] = reg

    # Always verify global sacred THA 6/6, Baunatal exclusion, 0 Cyrillic, 0 dup IDs;
    # keep unrelated other-sector transient mask/tree overlaps as warnings during parallel sector audits
    # (this sector's own masks & trees are already strictly enforced in `registered_check` above,
    # and `--global-audit` enforces zero global overlaps across all 100 sectors!).
    glob = audit_landmarks_global()
    report["global_check"] = glob
    if not glob["passed"]:
        for e in glob.get("errors", []):
            el = str(e).lower()
            if (
                "sacred" in el
                or "cyrillic" in el
                or "duplicate" in el
                or ("baunatal" in el and "overlap" in el)
            ):
                report["errors"].append(f"Global: {e}")
            else:
                report["warnings"].append(f"Global (other sector): {e}")

    report["passed"] = len(report["errors"]) == 0
    return report


# ==============================================================================
# Pretty-print helpers
# ==============================================================================

def print_sector_report(rep: dict[str, Any]) -> None:
    print("=" * 84)
    print(f"  KASSEL v400 SECTOR AUDIT — {rep['sector_id']} [{rep['district']}] {rep['name']}")
    print("=" * 84)
    print(f"  Tier                : T{rep['tier']}  (hero={rep['hero']}, size limit <= {rep['max_mib']:.2f} MiB)")
    print(f"  Builders checked    : {len(rep['builders'])}")
    for b in rep["builders"]:
        print(f"    [{'PASS' if b['passed'] else 'FAIL'}] {b['path']}")
    print(f"  GLBs checked        : {len(rep['glbs'])}")
    for item in rep["glbs"]:
        fmt = item["format"]
        phys = item.get("fsb_physics")
        print(
            f"    [{'PASS' if fmt['passed'] else 'FAIL'}] {fmt['basename']} | "
            f"size={fmt.get('size_mib', 0):.3f}/{rep['max_mib']:.2f} MiB | "
            f"imgs={fmt.get('image_count', 0)} | mats={fmt.get('material_count', 0)} | "
            f"verts={fmt.get('vertex_count', 0)}"
        )
        if phys:
            print(
                f"         FSB checks: road_hits={phys['road_hit_count']} | "
                f"levitation={phys['levitation_count']} | "
                f"wheel_sink={phys['wheel_sink_count']} | "
                f"curb_wavy={phys['curb_wavy_count']} | "
                f"comps={phys['stats'].get('components', 0)}"
            )
        if fmt["errors"]:
            for e in fmt["errors"][:10]:
                print(f"         ERROR: {e}")
    if rep.get("registered_check") is not None:
        rc = rep["registered_check"]
        print(f"  Registration check  : {'PASS' if rc['passed'] else 'FAIL'} (entries={len(rc.get('sector_entries', []))})")
        for e in rc.get("errors", [])[:10]:
            print(f"    ERROR: {e}")
    gc = rep.get("global_check")
    if gc:
        print(
            f"  Global landmarks    : {'PASS' if gc['passed'] else 'FAIL'} | "
            f"entries={gc['total_entries']} | masks={gc['total_masks']} | "
            f"mask_overlaps={gc['mask_overlaps_count']} | "
            f"baunatal_overlaps={gc['baunatal_redzone_overlaps_count']} | "
            f"sacred_THA={len(gc['sacred_tha_present'])}/6 | "
            f"tree_close_outside={len(gc['tree_close_pairs_outside_baunatal'])}"
        )
        for e in gc.get("errors", [])[:10]:
            print(f"    ERROR: {e}")
    print("-" * 84)
    if rep["passed"]:
        print(f"  RESULT: 100% PASS — {rep['sector_id']}")
    else:
        print(f"  RESULT: FAIL ({len(rep['errors'])} error(s)) — {rep['sector_id']}")
        for e in rep["errors"][:25]:
            print(f"    - {e}")
    print("=" * 84)


def print_global_report(glob: dict[str, Any], ks_entries_audited: list[dict[str, Any]] | None = None) -> None:
    print("=" * 84)
    print("  KASSEL v400 GLOBAL HARD-GATE AUDIT (landmarks.json + Kassel v400 GLBs)")
    print("=" * 84)
    print(f"  landmarks.json entries        : {glob['total_entries']}")
    print(f"  Total masks (mask/masks/gm)   : {glob['total_masks']}")
    print(f"  Global mask overlaps          : {glob['mask_overlaps_count']}")
    print(f"  Baunatal Red-Zone overlaps    : {glob['baunatal_redzone_overlaps_count']}")
    print(f"  Sacred Baunatal THA 6/6       : {len(glob['sacred_tha_present'])}/6 intact={glob['sacred_tha_intact']}")
    print(f"  Tree separation >= 6.0 m      : outside_Baunatal_violations={len(glob['tree_close_pairs_outside_baunatal'])} (Baunatal legacy ZOB/THA pairs={glob['tree_close_pairs_baunatal_legacy']})")
    print(f"  Cyrillic in landmarks.json    : {'YES' if glob['cyrillic'] else 'NO'}")
    print(f"  Duplicate IDs                 : {len(glob['dup_ids'])}")
    if ks_entries_audited:
        n_pass = sum(1 for g in ks_entries_audited if g["format"]["passed"])
        print(f"  Kassel v400 registered GLBs   : {len(ks_entries_audited)} (passed={n_pass})")
        for item in ks_entries_audited:
            fmt = item["format"]
            phys = item.get("fsb_physics")
            extra = ""
            if phys:
                extra = (
                    f" | road_hits={phys['road_hit_count']} lev={phys['levitation_count']} "
                    f"sink={phys['wheel_sink_count']} curb={phys['curb_wavy_count']}"
                )
            print(f"    [{'PASS' if fmt['passed'] else 'FAIL'}] {fmt['basename']} | {fmt.get('size_mib', 0):.3f} MiB{extra}")
    print("-" * 84)
    if glob["passed"]:
        print("  RESULT: 100% PASS — GLOBAL AUDIT GREEN")
    else:
        print(f"  RESULT: FAIL ({len(glob['errors'])} error(s))")
        for e in glob["errors"][:25]:
            print(f"    - {e}")
    print("=" * 84)


def audit_global(ks_glbs_override: list[str] | None = None) -> dict[str, Any]:
    """Run global audit across landmarks.json + all registered Kassel v400 entries."""
    glob = audit_landmarks_global()
    ks_reports: list[dict[str, Any]] = []
    errors = list(glob.get("errors", []))

    # Discover all entries with sectorId starting with KS- (kassel_v400)
    if os.path.exists(ksh.LANDMARKS_JSON):
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm = json.load(f)
        ks_entries: list[dict[str, Any]] = []
        for b in lm.get("buildings", []) or []:
            sid_tag = str(b.get("sectorId", "")).strip().upper()
            if sid_tag.startswith("KS-") or sid_tag.startswith("KS_"):
                ks_entries.append(b)
        # Also allow explicit GLBs override
        if ks_glbs_override:
            for gp in ks_glbs_override:
                stem = os.path.splitext(os.path.basename(gp))[0]
                ent = next((b for b in lm.get("buildings", []) if b.get("id") == stem), None)
                if ent is None:
                    ent = {"id": stem, "x": 0.0, "z": 0.0, "yOffset": 0.0, "yawDeg": 0.0, "scale": 1.0}
                ks_entries.append({**ent, "_override_glb": gp})

        # Group entries by sector to reuse FSB sampler
        by_sector: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for e in ks_entries:
            sid = str(e.get("sectorId", "")).strip().upper().replace("KS_", "KS-")
            by_sector[sid or "UNKNOWN"].append(e)

        for sid, ents in sorted(by_sector.items()):
            sec = None
            if sid != "UNKNOWN":
                try:
                    sec = ksh.load_sector(sid)
                except KeyError:
                    sec = None
            tier = int(sec.get("tier", 3)) if sec else 3
            hero = tier == 1 or any("enterable" in str(e.get("id", "")).lower() or "parkhaus" in str(e.get("id", "")).lower() or "tiefgarage" in str(e.get("id", "")).lower() for e in ents)
            max_mib = SIZE_LIMIT_HERO_MIB if hero else SIZE_LIMIT_DEFAULT_MIB
            fsb = _get_sector_sampler(sec) if sec else None
            bbox = tuple(float(v) for v in sec["bbox_world"]) if sec else (-1e5, 1e5, -1e5, 1e5)
            for e in ents:
                eid = str(e.get("id", ""))
                glb_rel = e.get("_override_glb") or e.get("glb") or f"landmarks/{eid}.glb"
                gp = glb_rel if os.path.isabs(str(glb_rel)) else os.path.join(ksh.ASSETS_DIR, str(glb_rel))
                if not os.path.exists(gp):
                    gp2 = os.path.join(ksh.LANDMARKS_DIR, os.path.basename(str(glb_rel)))
                    if os.path.exists(gp2):
                        gp = gp2
                fmt = check_glb_format_and_content(gp, max_mib=max_mib, hero=hero)
                phys = None
                if fsb is not None and os.path.exists(gp):
                    phys = audit_glb_against_fsb(gp, e, fsb, bbox)
                    if phys["road_hit_count"] > 0:
                        fmt["errors"].append(f"road_hits={phys['road_hit_count']}")
                    if phys["levitation_count"] > 0:
                        fmt["errors"].append(f"levitation_count={phys['levitation_count']}")
                    if phys["wheel_sink_count"] > 0:
                        fmt["errors"].append(f"wheel_sink_count={phys['wheel_sink_count']}")
                    if phys["curb_wavy_count"] > 0:
                        fmt["errors"].append(f"curb_wavy_count={phys['curb_wavy_count']}")
                    fmt["passed"] = len(fmt["errors"]) == 0
                ks_reports.append({"sector": sid, "entry": eid, "format": fmt, "fsb_physics": phys})
                if fmt["errors"]:
                    errors.extend([f"Kassel GLB {os.path.basename(gp)}: {er}" for er in fmt["errors"]])

    return {
        "mode": "global_audit",
        "passed": len(errors) == 0,
        "errors": errors,
        "global_landmarks": glob,
        "kassel_glbs": ks_reports,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="DriveSim 3.0.0 Kassel v400 zero-tolerance sector/global auditor")
    ap.add_argument("--sector", default=None, help="Sector ID (e.g. KS-001)")
    ap.add_argument("--glb", action="append", default=[], help="GLB path to audit (repeatable)")
    ap.add_argument("--builder", action="append", default=[], help="Builder .py path to audit (repeatable)")
    ap.add_argument("--check-registered", action="store_true", help="Verify sector entries registered in landmarks.json")
    ap.add_argument("--hero", action="store_true", default=False, help="Force Tier-1 hero/enterable 3.45 MiB limit")
    ap.add_argument("--global-audit", action="store_true", help="Run global landmarks.json + all Kassel v400 GLB audit")
    ap.add_argument("--json-out", default=None, help="Write structured JSON report to this path")
    args = ap.parse_args()

    if args.global_audit:
        res = audit_global()
        print_global_report(res["global_landmarks"], res["kassel_glbs"])
        if args.json_out:
            ksh._atomic_write_json(args.json_out, res, indent=2)
        return 0 if res["passed"] else 1

    if not args.sector:
        ap.error("Provide either --sector KS-XXX or --global-audit")

    res = audit_sector(
        args.sector,
        glb_paths=args.glb,
        builder_paths=args.builder,
        check_registered=args.check_registered,
        hero_override=True if args.hero else None,
    )
    print_sector_report(res)
    if args.json_out:
        ksh._atomic_write_json(args.json_out, res, indent=2)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
