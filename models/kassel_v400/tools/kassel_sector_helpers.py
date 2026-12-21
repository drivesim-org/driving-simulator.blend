#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared modeling, FSB extraction, registration, camera QA, and progress ledger
helpers for the DriveSim 3.0.0 Kassel 100-sector campaign (KS-001 .. KS-100).

Public API:
  - load_sector(sector_id) -> dict
  - sector_dir(sector_id) -> str (auto-creates directories and RAM-disk renders symlink)
  - extract_fsb_sector_data(sector_id, out_json=None) -> dict
  - register_sector_entries(sector_id, entries, collision_boxes=None, supersedes=None) -> dict
  - build_sector_cameras(sector_id, cycle, out_cameras_json) -> dict
  - update_sector_board(sector_id, cycle, score, status, notes="", glbs=None, latest_sheet=None) -> dict

Strictly ASCII / English (zero Cyrillic).
"""

from __future__ import annotations

import fcntl
import gzip
import json
import math
import os
import struct
import sys
import tempfile
import time
from datetime import datetime, timezone
from typing import Any

# Ensure DriveSim virtualenv site-packages are importable even when python follows a symlink.
def _ensure_venv_paths() -> None:
    import glob as _glob

    for sp in _glob.glob("/home/user/.local/opt/drivesim-venv/lib/python*/site-packages"):
        if sp not in sys.path:
            sys.path.insert(0, sp)
    for extra in (
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
        "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    ):
        if os.path.isdir(extra) and extra not in sys.path:
            sys.path.insert(0, extra)


_ensure_venv_paths()

import numpy as np

import baunatal_core_fsb_utils as fsu
from baunatal_core_fsb_utils import (
    _decode_section,
    _read_fsb,
    FSBSurfaceSampler,
    GM_ASPHALT,
    GM_KERB,
    GM_PAVING,
    GM_SETT,
    GM_SIDEWALK,
    GM_VERGE,
)

# ==============================================================================
# Constants
# ==============================================================================

BLEND_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
if not os.path.isdir(BLEND_ROOT) and os.path.isdir("/home/user/Documents/driving-simulator.blend"):
    BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"

KASSEL_ROOT = os.path.join(BLEND_ROOT, "models", "kassel_v400")
SECTORS_JSON = os.path.join(KASSEL_ROOT, "kassel_100_sectors.json")
SECTORS_DIR = os.path.join(KASSEL_ROOT, "sectors")
SECTOR_BOARD_JSON = os.path.join(KASSEL_ROOT, "SECTOR_BOARD.json")
BOARD_LOCK = "/tmp/drivesim_kassel_board.lock"

ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
LANDMARKS_DIR = os.path.join(ASSETS_DIR, "landmarks")
LANDMARKS_JSON = os.path.join(ASSETS_DIR, "landmarks.json")
LANDMARKS_LOCK = "/tmp/drivesim_landmarks.lock"

FSB_CACHE = "/home/user/.cache/drivesim-map/tiles"
MAP_DIR = "/home/user/.cache/drivesim-map"
REGION_HE_DIR = os.path.join(MAP_DIR, "regions", "he")
NET_BIN_GZ = os.path.join(REGION_HE_DIR, "net.bin.gz")
STOPS_JSON_GZ = os.path.join(REGION_HE_DIR, "stops.json.gz")
RAILS_JSON_GZ = os.path.join(REGION_HE_DIR, "rails.json.gz")

RAMDISK_RENDERS_ROOT = "/dev/shm/antigravity-ramdisk-1000/cache/kassel_v400_renders"
RAMDISK_REFS_ROOT = "/dev/shm/antigravity-ramdisk-1000/cache/kassel_v400_refs"

TARGET_CYCLES_DEFAULT = 15

# Baunatal exclusion / sacred zone constants
BAUNATAL_REDZONE_BBOX = (-460.0, 1260.0, -820.0, 345.0)
BAUNATAL_PREFIXES = (
    "baunatal_",
    "bz_",
    "uf1_",
    "uf2_",
    "uf3_",
    "zob_",
    "theodor_heuss_allee_",
    "park_",
    "mz",
    "vw_werk",
    "rudolf_",
    "z1_",
    "z2_",
    "z3_",
    "z4_",
    "z5_",
    "z6_",
    "z7_",
    "altenritter_",
)
SACRED_THA_IDS = [
    "theodor_heuss_allee_5_7",
    "baunatal_garage_row_west",
    "baunatal_garage_row_east",
    "theodor_heuss_allee_1_3_block",
    "theodor_heuss_allee_7_waste_bins",
    "theodor_heuss_allee_streetscape",
]

# Road class names matching DriveSim src/world/types.h RoadClass enum
ROAD_CLASS_NAMES = [
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential",
    "living_street", "service", "track",
]
ROAD_CLASS_DEFAULT_WIDTH_M = [
    11.0, 6.5, 10.0, 6.0, 9.0, 5.5, 8.0, 5.0,
    6.5, 4.5, 5.0, 5.0, 4.0, 4.0, 3.0,
]

# Ground material names matching baunatal_core_fsb_utils
GROUND_MAT_NAMES = {
    0: "GM_ASPHALT",
    1: "GM_CONCRETE",
    2: "GM_PAVING",
    3: "GM_SETT",
    4: "GM_GRAVEL",
    5: "GM_DIRT",
    6: "GM_GRASS",
    7: "GM_SIDEWALK",
    8: "GM_KERB",
    9: "GM_VERGE",
    10: "GM_ASPHALT_OLD",
    11: "GM_RAIL_BALLAST",
    12: "GM_PATH",
    13: "GM_CYCLE",
    14: "GM_BAY",
    20: "GM_PAINT_WHITE",
    21: "GM_PAINT_YELLOW",
    22: "GM_PAINT_RED",
    23: "GM_PAINT_BLUE",
}

SECTOR_CACHE: dict[str, dict[str, Any]] = {}
_SECTORS_FILE_CACHE: dict[str, Any] | None = None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write_json(path: str, payload: Any, indent: int = 2) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    serialized = json.dumps(payload, indent=indent, ensure_ascii=True)
    # Enforce zero Cyrillic on serialized JSON
    if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
        raise ValueError(f"Refusing to write Cyrillic characters to {path}")
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_kassel_", suffix=".json", dir=parent or ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def _load_all_sectors() -> dict[str, Any]:
    global _SECTORS_FILE_CACHE
    if _SECTORS_FILE_CACHE is None:
        with open(SECTORS_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        _SECTORS_FILE_CACHE = data
        for s in data.get("sectors", []):
            SECTOR_CACHE[str(s["id"])] = s
    return _SECTORS_FILE_CACHE


def list_sectors() -> list[dict[str, Any]]:
    """Return all 100 sector metadata dicts in ID order."""
    data = _load_all_sectors()
    return list(data.get("sectors", []))


def load_sector(sector_id: str) -> dict[str, Any]:
    """Load sector metadata dict (id, tier, district, name, bbox_world, anchor_xz, tiles, ...)."""
    sid = str(sector_id).strip().upper()
    _load_all_sectors()
    if sid not in SECTOR_CACHE:
        # Try exact match without upper if custom ID
        sid = str(sector_id).strip()
    if sid not in SECTOR_CACHE:
        raise KeyError(f"Unknown sector_id '{sector_id}'. Expected KS-001 .. KS-100")
    return dict(SECTOR_CACHE[sid])


def sector_dir(sector_id: str) -> str:
    """Return and auto-create:
      /home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/<sector_id>/
    with bulky render outputs stored on the RAM disk under
      /dev/shm/antigravity-ramdisk-1000/cache/kassel_v400_renders/<sector_id>/
    and symlinked at <sector_dir>/renders -> RAM disk dir.
    """
    sid = str(sector_id).strip().upper()
    sdir = os.path.join(SECTORS_DIR, sid)
    os.makedirs(sdir, exist_ok=True)
    os.makedirs(os.path.join(sdir, "build"), exist_ok=True)
    os.makedirs(os.path.join(sdir, "exports"), exist_ok=True)
    os.makedirs(os.path.join(sdir, "qa"), exist_ok=True)

    # Link refs -> RAM-disk ground-truth cache (excluded from 5-min HDD snapshots)
    ram_refs_dir = os.path.join(RAMDISK_REFS_ROOT, sid)
    os.makedirs(ram_refs_dir, exist_ok=True)
    refs_link = os.path.join(sdir, "refs")
    if os.path.islink(refs_link):
        try:
            cur_refs = os.path.realpath(refs_link)
        except OSError:
            cur_refs = ""
        if cur_refs != os.path.realpath(ram_refs_dir):
            os.unlink(refs_link)
            os.symlink(ram_refs_dir, refs_link)
    elif os.path.isdir(refs_link) and not os.listdir(refs_link):
        os.rmdir(refs_link)
        os.symlink(ram_refs_dir, refs_link)
    elif not os.path.exists(refs_link):
        os.symlink(ram_refs_dir, refs_link)

    ram_dir = os.path.join(RAMDISK_RENDERS_ROOT, sid)
    os.makedirs(ram_dir, exist_ok=True)

    link_path = os.path.join(sdir, "renders")
    if os.path.islink(link_path):
        try:
            cur = os.path.realpath(link_path)
        except OSError:
            cur = ""
        if cur != os.path.realpath(ram_dir):
            os.unlink(link_path)
            os.symlink(ram_dir, link_path)
    elif not os.path.exists(link_path):
        os.symlink(ram_dir, link_path)
    # If a real directory already exists, preserve it untouched to avoid clobbering user data.
    return sdir


def sector_renders_dir(sector_id: str) -> str:
    """Return the RAM-backed renders directory accessible via <sector_dir>/renders."""
    sdir = sector_dir(sector_id)
    sid = str(sector_id).strip().upper()
    ram_dir = os.path.join(RAMDISK_RENDERS_ROOT, sid)
    os.makedirs(ram_dir, exist_ok=True)
    return os.path.join(sdir, "renders")


# ==============================================================================
# Geometry helpers
# ==============================================================================

def _rect_overlap_area(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax0, ax1, az0, az1 = a
    bx0, bx1, bz0, bz1 = b
    ox = min(ax1, bx1) - max(ax0, bx0)
    oz = min(az1, bz1) - max(az0, bz0)
    if ox <= 1e-4 or oz <= 1e-4:
        return 0.0
    return float(ox * oz)


def _clip_polygon_to_rect(
    pts: list[tuple[float, float]], xmin: float, xmax: float, zmin: float, zmax: float
) -> list[tuple[float, float]]:
    """Sutherland-Hodgman polygon clip against an axis-aligned rectangle in (x, z)."""
    def clip_edge(poly, inside_fn, intersect_fn):
        if not poly:
            return []
        out = []
        prev = poly[-1]
        prev_in = inside_fn(prev)
        for cur in poly:
            cur_in = inside_fn(cur)
            if cur_in:
                if not prev_in:
                    out.append(intersect_fn(prev, cur))
                out.append(cur)
            elif prev_in:
                out.append(intersect_fn(prev, cur))
            prev = cur
            prev_in = cur_in
        return out

    def ix_x(p, q, xval):
        dx = q[0] - p[0]
        t = 0.0 if abs(dx) < 1e-12 else (xval - p[0]) / dx
        return (xval, p[1] + t * (q[1] - p[1]))

    def ix_z(p, q, zval):
        dz = q[1] - p[1]
        t = 0.0 if abs(dz) < 1e-12 else (zval - p[1]) / dz
        return (p[0] + t * (q[0] - p[0]), zval)

    poly = list(pts)
    poly = clip_edge(poly, lambda p: p[0] >= xmin - 1e-9, lambda p, q: ix_x(p, q, xmin))
    poly = clip_edge(poly, lambda p: p[0] <= xmax + 1e-9, lambda p, q: ix_x(p, q, xmax))
    poly = clip_edge(poly, lambda p: p[1] >= zmin - 1e-9, lambda p, q: ix_z(p, q, zmin))
    poly = clip_edge(poly, lambda p: p[1] <= zmax + 1e-9, lambda p, q: ix_z(p, q, zmax))
    return poly


def _poly_area(pts: list[tuple[float, float]]) -> float:
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * abs(s)


def _clip_polyline_to_rect(
    pts3: list[list[float]], xmin: float, xmax: float, zmin: float, zmax: float
) -> list[list[list[float]]]:
    """Clip a 3D polyline (list of [x, y, z]) to an axis-aligned XZ rectangle.

    Returns a list of contiguous clipped polyline pieces (each a list of [x, y, z]).
    """
    if len(pts3) < 2:
        return []

    pieces: list[list[list[float]]] = []
    cur: list[list[float]] = []

    def t_enter_rect(p, q):
        # Liang-Barsky / slab intersection parameter t in [0, 1]
        t0, t1 = 0.0, 1.0
        dx = q[0] - p[0]
        dz = q[2] - p[2]
        for pv, dv, lo, hi in ((p[0], dx, xmin, xmax), (p[2], dz, zmin, zmax)):
            if abs(dv) < 1e-12:
                if pv < lo or pv > hi:
                    return None
            else:
                ta = (lo - pv) / dv
                tb = (hi - pv) / dv
                if ta > tb:
                    ta, tb = tb, ta
                t0 = max(t0, ta)
                t1 = min(t1, tb)
                if t0 > t1:
                    return None
        if t1 < 0.0 or t0 > 1.0:
            return None
        t0 = max(0.0, t0)
        t1 = min(1.0, t1)
        if t1 < t0:
            return None
        return (t0, t1)

    def lerp3(p, q, t):
        return [
            p[0] + t * (q[0] - p[0]),
            p[1] + t * (q[1] - p[1]),
            p[2] + t * (q[2] - p[2]),
        ]

    for i in range(len(pts3) - 1):
        p = pts3[i]
        q = pts3[i + 1]
        seg = t_enter_rect(p, q)
        if seg is None:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = []
            continue
        t0, t1 = seg
        if t0 > 1e-9:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = []
            cur.append(lerp3(p, q, t0))
        elif not cur:
            cur.append(p)
        if len(cur) == 0:
            cur.append(lerp3(p, q, t0))
        q_in = lerp3(p, q, t1) if t1 < 1.0 - 1e-9 else q
        cur.append(q_in)
        if t1 < 1.0 - 1e-9:
            if len(cur) >= 2:
                pieces.append(cur)
            cur = []

    if len(cur) >= 2:
        pieces.append(cur)
    return pieces


def _polyline_len_3d(pts3: list[list[float]]) -> float:
    total = 0.0
    for i in range(len(pts3) - 1):
        a = pts3[i]
        b = pts3[i + 1]
        total += math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2)
    return total


def _tiles_for_bbox(xmin: float, xmax: float, zmin: float, zmax: float, pad_m: float = 50.0) -> list[tuple[int, int]]:
    ix0 = int(math.floor((xmin - pad_m) / 500.0)) + 400
    ix1 = int(math.floor((xmax + pad_m) / 500.0)) + 400
    iz0 = int(math.floor((zmin - pad_m) / 500.0)) + 400
    iz1 = int(math.floor((zmax + pad_m) / 500.0)) + 400
    tiles: list[tuple[int, int]] = []
    for ix in range(ix0, ix1 + 1):
        for iz in range(iz0, iz1 + 1):
            p = os.path.join(FSB_CACHE, f"{ix}_{iz}.fsb")
            if os.path.exists(p):
                tiles.append((ix, iz))
    return tiles


# ==============================================================================
# Live net.bin.gz / stops.json.gz / rails.json.gz readers
# ==============================================================================

_NET_CACHE: dict[str, Any] | None = None


def _load_net_bin() -> dict[str, Any]:
    """Decode regions/he/net.bin.gz into numpy arrays (exact DriveSim netfile.cpp parity)."""
    global _NET_CACHE
    if _NET_CACHE is not None:
        return _NET_CACHE
    with open(NET_BIN_GZ, "rb") as f:
        raw = gzip.decompress(f.read())
    if len(raw) < 8 or raw[:4] != b"FSB1":
        raise ValueError(f"Bad net.bin.gz magic: {NET_BIN_GZ}")
    jlen = struct.unpack_from("<I", raw, 4)[0]
    hdr = json.loads(raw[8: 8 + jlen].decode("utf-8"))
    payload = raw[8 + jlen:]
    secs = hdr.get("sections", {}) or {}

    def dec(name: str, dtype=None):
        arr = _decode_section(payload, secs[name])
        return arr if dtype is None else arr.astype(dtype)

    data = {
        "nodeX": dec("nodeX", np.float64),
        "nodeZ": dec("nodeZ", np.float64),
        "edgeA": dec("edgeA", np.int64),
        "edgeB": dec("edgeB", np.int64),
        "edgeLen": dec("edgeLen", np.float64),
        "edgeCls": dec("edgeCls", np.int32),
        "wayKind": dec("wayKind", np.int32),
        "waySpeed": dec("waySpeed", np.int32),
        "first": dec("first", np.int64),
        "to": dec("to", np.int64),
        "turn": dec("turn", np.int32),
        "across": dec("across", np.float64) if "across" in secs else np.zeros((0,), dtype=np.float64),
        "polyFirst": dec("polyFirst", np.int64),
        "poly": dec("poly", np.float64) if "poly" in secs else np.zeros((0,), dtype=np.float64),
    }

    # Vectorized polyline expansion for all edges:
    # Each edge e starts at (nodeX[edgeA[e]], nodeZ[edgeA[e]]) and adds i16 delta pairs * 0.25 m,
    # ending at (nodeX[edgeB[e]], nodeZ[edgeB[e]]).
    E = len(data["edgeA"])
    pf = data["polyFirst"]
    poly = data["poly"]
    n_pts = len(poly) // 2 if len(poly) else 0
    if n_pts > 0 and E > 0:
        dx = poly[0::2] * 0.25
        dz = poly[1::2] * 0.25
        cumx = np.cumsum(dx)
        cumz = np.cumsum(dz)
        counts = (pf[1:] - pf[:-1]).astype(np.int64)
        # Base offset at start of each edge's slice in global cumulative array
        base = np.zeros(E, dtype=np.float64)
        nz_mask = pf[:-1] > 0
        base[nz_mask] = cumx[pf[:-1][nz_mask] - 1]
        # Same for z
        basez = np.zeros(E, dtype=np.float64)
        basez[nz_mask] = cumz[pf[:-1][nz_mask] - 1]
        # Expand base per poly point
        base_per_pt = np.repeat(base, counts)
        basez_per_pt = np.repeat(basez, counts)
        x_start = data["nodeX"][data["edgeA"]]
        z_start = data["nodeZ"][data["edgeA"]]
        x_start_pt = np.repeat(x_start, counts)
        z_start_pt = np.repeat(z_start, counts)
        rel_x = x_start_pt + (cumx - base_per_pt)
        rel_z = z_start_pt + (cumz - basez_per_pt)
        edge_idx_pt = np.repeat(np.arange(E, dtype=np.int64), counts)
        # Append final endpoint per edge (index n_pts + e)
        final_x = data["nodeX"][data["edgeB"]]
        final_z = data["nodeZ"][data["edgeB"]]
        all_x = np.concatenate([rel_x, final_x])
        all_z = np.concatenate([rel_z, final_z])
        all_e = np.concatenate([edge_idx_pt, np.arange(E, dtype=np.int64)])
        # Order by edge then point (already sorted by edge because counts non-negative)
        # Compute per-edge polyline point start/end offsets into all_x/all_z
        pt_first = np.zeros(E + 1, dtype=np.int64)
        np.cumsum(counts, out=pt_first[1:])
        pt_first += np.arange(E + 1, dtype=np.int64)  # each edge also has its final endpoint appended
        # Note: all_x layout is [all poly points for edge0, edge1, ...] + [final0, final1, ...]
        # We build per-edge index arrays on demand using pf[e] and final index n_pts + e.
    else:
        all_x = np.zeros((0,), dtype=np.float64)
        all_z = np.zeros((0,), dtype=np.float64)
        all_e = np.zeros((0,), dtype=np.int64)
        n_pts = 0

    data["_poly_x"] = all_x
    data["_poly_z"] = all_z
    data["_poly_e"] = all_e
    data["_n_poly_pts"] = n_pts

    # Compute per-edge effective width from `across` (decimetres) if available
    E = len(data["edgeA"])
    widths = np.zeros(E, dtype=np.float64)
    first = data["first"]
    across = data["across"]
    if len(across) > 0 and len(first) >= 2 * E + 1:
        for e in range(E):
            w_idx = int(2 * e)
            a0, a1 = int(first[w_idx]), int(first[w_idx + 1])
            if a0 < a1 and a0 < len(across):
                val = float(across[a0]) / 10.0
                if 1.5 <= val <= 30.0:
                    widths[e] = val
    cls_arr = np.clip(data["edgeCls"], 0, len(ROAD_CLASS_DEFAULT_WIDTH_M) - 1)
    default_w = np.array(ROAD_CLASS_DEFAULT_WIDTH_M, dtype=np.float64)[cls_arr]
    zero_w = widths <= 0.0
    widths[zero_w] = default_w[zero_w]
    data["edgeWidth"] = widths
    _NET_CACHE = data
    return data


def _decode_edge_polyline(net: dict[str, Any], e: int) -> list[list[float]]:
    """Return [[x, 0.0, z], ...] polyline for edge e from net arrays."""
    pf = net["polyFirst"]
    n_pts = net["_n_poly_pts"]
    s = int(pf[e])
    t = int(pf[e + 1])
    pts_x: list[float] = []
    pts_z: list[float] = []
    if t > s:
        # Slice from flattened poly points
        pts_x = net["_poly_x"][s:t].tolist()
        pts_z = net["_poly_z"][s:t].tolist()
    # Start node
    a = int(net["edgeA"][e])
    b = int(net["edgeB"][e])
    x0 = float(net["nodeX"][a])
    z0 = float(net["nodeZ"][a])
    x1 = float(net["nodeX"][b])
    z1 = float(net["nodeZ"][b])
    if not pts_x:
        return [[x0, 0.0, z0], [x1, 0.0, z1]]
    out = [[x0, 0.0, z0]]
    for px, pz in zip(pts_x, pts_z):
        out.append([float(px), 0.0, float(pz)])
    out.append([x1, 0.0, z1])
    return out


# ==============================================================================
# extract_fsb_sector_data
# ==============================================================================

def extract_fsb_sector_data(sector_id: str, out_json: str | None = None) -> dict[str, Any]:
    """Extract live .fsb terrain, roads, buildings, signs, stops, tram rails strictly
    clipped to the sector's bbox.
    """
    sec = load_sector(sector_id)
    sid = sec["id"]
    xmin, xmax, zmin, zmax = [float(v) for v in sec["bbox_world"]]
    anc_x, anc_z = [float(v) for v in sec["anchor_xz"]]
    tiles = _tiles_for_bbox(xmin, xmax, zmin, zmax, pad_m=60.0)
    if not tiles:
        tiles = [tuple(t) for t in sec.get("tiles", [])]

    # Build FSBSurfaceSampler with ROI covering sector
    sampler = FSBSurfaceSampler(
        tiles,
        anchor_x=anc_x,
        anchor_z=anc_z,
        roi=(xmin, xmax, zmin, zmax),
        cell_size=4.0,
    )

    # ------------------------------------------------------------------
    # 1. Terrain elevation + adaptive grid
    # ------------------------------------------------------------------
    w = xmax - xmin
    h = zmax - zmin
    max_dim = max(w, h)
    step = max(4.0, float(math.ceil(max_dim / 48.0)))
    nx = int(math.floor(w / step)) + 1
    nz = int(math.floor(h / step)) + 1
    grid: list[list[float]] = []
    gmin = 1e9
    gmax = -1e9
    gsum = 0.0
    gcount = 0
    for j in range(nz):
        wz = zmin + j * step
        row: list[float] = []
        for i in range(nx):
            wx = xmin + i * step
            yv = float(sampler.hgt_at(wx, wz))
            row.append(round(yv, 3))
            if yv < gmin:
                gmin = yv
            if yv > gmax:
                gmax = yv
            gsum += yv
            gcount += 1
        grid.append(row)
    anchor_y = float(sampler.hgt_at(anc_x, anc_z))
    # Include anchor inside bbox check
    elevation = {
        "anchor_xz": [anc_x, anc_z],
        "anchor_y": round(anchor_y, 3),
        "min_y": round(gmin, 3),
        "max_y": round(gmax, 3),
        "mean_y": round(gsum / max(1, gcount), 3),
        "relief_m": round(gmax - gmin, 3),
        "tiles_loaded": [f"{ix}_{iz}" for ix, iz in tiles],
        "tile_count": len(tiles),
        "use_local_y": False,
        "local_origin_y": round(anchor_y, 3),
        "note": "World Y is metres ASL; local Blender Z = world_Y - anchor_y (or groundAnchor height).",
    }
    terrain_grid = {
        "x0": xmin,
        "z0": zmin,
        "x1": xmax,
        "z1": zmax,
        "step": step,
        "nx": nx,
        "nz": nz,
        "grid": grid,
    }

    # ------------------------------------------------------------------
    # 2. FSB ground material summary inside bbox
    # ------------------------------------------------------------------
    mat_counts: dict[int, int] = {}
    if len(sampler.tris) > 0:
        cx = sampler.tris[:, :, 0].mean(axis=1)
        cz = sampler.tris[:, :, 2].mean(axis=1)
        keep = (cx >= xmin) & (cx <= xmax) & (cz >= zmin) & (cz <= zmax)
        sel = sampler.tri_mats[keep]
        vals, counts = np.unique(sel, return_counts=True)
        mat_counts = {int(v): int(c) for v, c in zip(vals.tolist(), counts.tolist())}
    fsb_materials = {
        "triangle_counts": mat_counts,
        "named": {GROUND_MAT_NAMES.get(k, f"GM_{k}"): v for k, v in sorted(mat_counts.items())},
        "asphalt_triangles": int(mat_counts.get(GM_ASPHALT, 0)),
        "sidewalk_triangles": int(mat_counts.get(GM_SIDEWALK, 0)),
        "verge_triangles": int(mat_counts.get(GM_VERGE, 0)),
        "kerb_triangles": int(mat_counts.get(GM_KERB, 0)),
    }

    # ------------------------------------------------------------------
    # 3. Roads from net.bin.gz strictly clipped to bbox
    # ------------------------------------------------------------------
    roads: list[dict[str, Any]] = []
    junctions: list[dict[str, Any]] = []
    try:
        net = _load_net_bin()
        E = len(net["edgeA"])
        xa = net["nodeX"][net["edgeA"]]
        za = net["nodeZ"][net["edgeA"]]
        xb = net["nodeX"][net["edgeB"]]
        zb = net["nodeZ"][net["edgeB"]]
        ex0 = np.minimum(xa, xb)
        ex1 = np.maximum(xa, xb)
        ez0 = np.minimum(za, zb)
        ez1 = np.maximum(za, zb)
        # Broad prefilter: edge endpoint bbox overlapping sector bbox (can miss curved long edges
        # whose endpoints are far outside, so also include edges with a poly point in bbox).
        broad = (ex1 >= xmin - 60.0) & (ex0 <= xmax + 60.0) & (ez1 >= zmin - 60.0) & (ez0 <= zmax + 60.0)
        cand_ids = np.nonzero(broad)[0]
        # Also check intermediate poly vertices for long edges whose endpoints miss
        if len(net["_poly_x"]) > 0:
            in_pt = (net["_poly_x"] >= xmin - 5.0) & (net["_poly_x"] <= xmax + 5.0) & \
                    (net["_poly_z"] >= zmin - 5.0) & (net["_poly_z"] <= zmax + 5.0)
            if np.any(in_pt):
                poly_edges = np.unique(net["_poly_e"][in_pt])
                cand_ids = np.unique(np.concatenate([cand_ids, poly_edges]))

        degree: dict[int, int] = {}
        for e in cand_ids:
            e_int = int(e)
            cls = int(net["edgeCls"][e_int])
            if cls < 0 or cls >= len(ROAD_CLASS_NAMES):
                cls = 10
            raw_pts = _decode_edge_polyline(net, e_int)
            pieces = _clip_polyline_to_rect(raw_pts, xmin, xmax, zmin, zmax)
            if not pieces:
                continue
            # Sample Y from live FSB on clipped points
            for piece in pieces:
                for pt in piece:
                    pt[1] = round(float(sampler.surface_y(pt[0], pt[2], mode="road")), 3)
            # Keep longest piece plus any other piece >= 2m
            for piece in pieces:
                plen = _polyline_len_3d(piece)
                if len(piece) < 2 or plen < 0.8:
                    continue
                speed = int(net["waySpeed"][min(2 * e_int, len(net["waySpeed"]) - 1)]) if len(net["waySpeed"]) else 0
                wkind = int(net["wayKind"][min(2 * e_int, len(net["wayKind"]) - 1)]) if len(net["wayKind"]) else 0
                roads.append({
                    "edge_id": e_int,
                    "cls": cls,
                    "road_class": ROAD_CLASS_NAMES[cls],
                    "width_m": round(float(net["edgeWidth"][e_int]), 2),
                    "speed_kmh": speed,
                    "way_kind": wkind,
                    "length_m": round(plen, 2),
                    "pts": [[round(p[0], 2), round(p[1], 3), round(p[2], 2)] for p in piece],
                })
            # Track junction degree on node endpoints inside bbox
            a = int(net["edgeA"][e_int])
            b = int(net["edgeB"][e_int])
            for nid in (a, b):
                nx_w = float(net["nodeX"][nid])
                nz_w = float(net["nodeZ"][nid])
                if xmin - 2.0 <= nx_w <= xmax + 2.0 and zmin - 2.0 <= nz_w <= zmax + 2.0:
                    degree[nid] = degree.get(nid, 0) + 1
        for nid, deg in degree.items():
            if deg >= 3:
                junctions.append({
                    "node_id": int(nid),
                    "x": round(float(net["nodeX"][nid]), 2),
                    "z": round(float(net["nodeZ"][nid]), 2),
                    "y": round(float(sampler.surface_y(float(net["nodeX"][nid]), float(net["nodeZ"][nid]), mode="road")), 3),
                    "degree": int(deg),
                })
        junctions.sort(key=lambda j: (-j["degree"], j["x"], j["z"]))
    except Exception as exc:
        roads = []
        junctions = []
        elevation["net_error"] = str(exc)

    roads.sort(key=lambda r: (-r["length_m"], r["edge_id"]))
    road_edges = roads  # alias

    # ------------------------------------------------------------------
    # 4. Buildings from live FSB collQ/collCnt + bldg mesh eave heights
    # ------------------------------------------------------------------
    buildings: list[dict[str, Any]] = []
    try:
        raw_bldgs = sampler.extract_buildings(xmin - 50.0, xmax + 50.0, zmin - 50.0, zmax + 50.0)
        for i, b in enumerate(raw_bldgs):
            clipped = _clip_polygon_to_rect([(float(p[0]), float(p[1])) for p in b["poly"]], xmin, xmax, zmin, zmax)
            if len(clipped) < 3:
                continue
            # Remove near-duplicate consecutive points
            clean: list[tuple[float, float]] = []
            for p in clipped:
                if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.05:
                    clean.append(p)
            if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.05:
                clean.pop()
            if len(clean) < 3:
                continue
            area = _poly_area(clean)
            if area < 4.0:
                continue
            xs = [p[0] for p in clean]
            zs = [p[1] for p in clean]
            cx = sum(xs) / len(xs)
            cz = sum(zs) / len(zs)
            ground_y = float(sampler.hgt_at(cx, cz))
            eave_y = float(b.get("eave_y", ground_y + 9.0))
            eave_h = max(2.5, eave_y - ground_y)
            # Recompute width/length from bbox
            buildings.append({
                "idx": len(buildings),
                "tile": b.get("tile", ""),
                "cx": round(cx, 2),
                "cz": round(cz, 2),
                "min_x": round(min(xs), 2),
                "max_x": round(max(xs), 2),
                "min_z": round(min(zs), 2),
                "max_z": round(max(zs), 2),
                "width_m": round(max(xs) - min(xs), 2),
                "depth_m": round(max(zs) - min(zs), 2),
                "area_m2": round(area, 1),
                "ground_y": round(ground_y, 2),
                "eave_y": round(eave_y, 2),
                "eave_h": round(eave_h, 2),
                "poly": [[round(p[0], 2), round(p[1], 2)] for p in clean],
            })
    except Exception:
        buildings = []

    # ------------------------------------------------------------------
    # 5. Signs from FSB tile headers strictly inside bbox
    # ------------------------------------------------------------------
    signs: list[dict[str, Any]] = []
    for sg in sampler.extract_tile_signs(xmin - 1.0, xmax + 1.0, zmin - 1.0, zmax + 1.0):
        sx, sz = float(sg["x"]), float(sg["z"])
        if xmin <= sx <= xmax and zmin <= sz <= zmax:
            signs.append({
                "x": round(sx, 2),
                "y": round(float(sg.get("y", sampler.hgt_at(sx, sz))), 2),
                "z": round(sz, 2),
                "yaw": round(float(sg.get("yaw", 0.0)), 3),
                "codes": [str(c) for c in sg.get("s", [])],
                "height_m": round(float(sg.get("h", 2.0)), 2),
                "big": int(sg.get("big", 0)),
                "tile": sg.get("tile", ""),
            })

    # ------------------------------------------------------------------
    # 6. Transit stops from stops.json.gz strictly clipped to bbox
    # ------------------------------------------------------------------
    places_out: list[dict[str, Any]] = []
    poles_out: list[dict[str, Any]] = []
    platforms_out: list[dict[str, Any]] = []
    try:
        with gzip.open(STOPS_JSON_GZ, "rt", encoding="utf-8") as f:
            sd = json.load(f)
        towns = sd.get("towns", [])
        place_by_idx: dict[int, dict[str, Any]] = {}
        for idx, p in enumerate(sd.get("places", [])):
            # [name, town_idx, kind, x, z]
            px, pz = float(p[3]), float(p[4])
            if xmin <= px <= xmax and zmin <= pz <= zmax:
                town_idx = int(p[1])
                town_name = str(towns[town_idx]) if 0 <= town_idx < len(towns) else ""
                rec = {
                    "place_idx": idx,
                    "name": str(p[0]),
                    "town": town_name,
                    "kind": int(p[2]),
                    "x": round(px, 2),
                    "z": round(pz, 2),
                    "y": round(float(sampler.hgt_at(px, pz)), 2),
                    "poles": [],
                    "platforms": [],
                }
                place_by_idx[idx] = rec
                places_out.append(rec)
        for pl in sd.get("poles", []):
            # [place_idx, x, z, flags]
            pid = int(pl[0])
            px, pz = float(pl[1]), float(pl[2])
            if pid in place_by_idx and xmin <= px <= xmax and zmin <= pz <= zmax:
                rec = {
                    "place_idx": pid,
                    "x": round(px, 2),
                    "z": round(pz, 2),
                    "y": round(float(sampler.hgt_at(px, pz)), 2),
                    "flags": int(pl[3]),
                }
                poles_out.append(rec)
                place_by_idx[pid]["poles"].append(rec)
        for pf_rec in sd.get("platforms", []):
            # [place_idx, flags, width, [x0,z0,x1,z1,...]]
            pid = int(pf_rec[0])
            if pid not in place_by_idx:
                continue
            pts_flat = pf_rec[3] if len(pf_rec) > 3 else []
            pts_2d = [(float(pts_flat[k]), float(pts_flat[k + 1])) for k in range(0, len(pts_flat) - 1, 2)]
            if not pts_2d:
                continue
            clipped = _clip_polygon_to_rect(pts_2d, xmin, xmax, zmin, zmax)
            if len(clipped) < 2:
                continue
            rec = {
                "place_idx": pid,
                "flags": int(pf_rec[1]),
                "width_m": float(pf_rec[2]),
                "pts": [[round(p[0], 2), round(p[1], 2)] for p in clipped],
            }
            platforms_out.append(rec)
            place_by_idx[pid]["platforms"].append(rec)
    except Exception:
        pass

    # ------------------------------------------------------------------
    # 7. Tram rails from rails.json.gz strictly clipped to bbox
    # ------------------------------------------------------------------
    tram_rails: list[dict[str, Any]] = []
    try:
        with gzip.open(RAILS_JSON_GZ, "rt", encoding="utf-8") as f:
            rdata = json.load(f)
        for ri, r in enumerate(rdata.get("rails", [])):
            p = r.get("p", [])
            if len(p) < 6:
                continue
            pts3 = [[float(p[k]), float(p[k + 1]), float(p[k + 2])] for k in range(0, len(p) - 2, 3)]
            pieces = _clip_polyline_to_rect(pts3, xmin, xmax, zmin, zmax)
            for bi, piece in enumerate(pieces):
                plen = _polyline_len_3d(piece)
                if len(piece) < 2 or plen < 1.0:
                    continue
                tram_rails.append({
                    "rail_idx": int(ri),
                    "piece": int(bi),
                    "kind": int(r.get("k", 0)),
                    "electrified": int(r.get("e", 0) or 0),
                    "length_m": round(plen, 2),
                    "pts": [[round(q[0], 2), round(q[1], 3), round(q[2], 2)] for q in piece],
                })
    except Exception:
        pass

    result = {
        "sector_id": sid,
        "generated_at": _now_iso(),
        "sector": sec,
        "elevation": elevation,
        "terrain_grid": terrain_grid,
        "fsb_materials": fsb_materials,
        "roads": roads,
        "road_edges": road_edges,
        "junctions": junctions,
        "buildings": buildings,
        "signs": signs,
        "stops": {
            "places": places_out,
            "poles": poles_out,
            "platforms": platforms_out,
        },
        "tram_rails": tram_rails,
        "summary": {
            "road_segments": len(roads),
            "junctions": len(junctions),
            "buildings": len(buildings),
            "signs": len(signs),
            "stops_places": len(places_out),
            "stop_poles": len(poles_out),
            "stop_platforms": len(platforms_out),
            "tram_rail_pieces": len(tram_rails),
            "terrain_min_y": elevation["min_y"],
            "terrain_max_y": elevation["max_y"],
            "terrain_anchor_y": elevation["anchor_y"],
        },
    }
    if out_json:
        _atomic_write_json(out_json, result, indent=2)
    return result


# ==============================================================================
# register_sector_entries (locked, validated, atomic landmarks.json update)
# ==============================================================================

def _is_baunatal_id(bid: str) -> bool:
    low = str(bid).lower()
    if low in SACRED_THA_IDS:
        return True
    return any(low.startswith(p) for p in BAUNATAL_PREFIXES)


def _extract_entry_masks(entry: dict[str, Any]) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Return list of (field_name, (x0, x1, z0, z1)) for mask/masks/groundMask/groundMasks."""
    out: list[tuple[str, tuple[float, float, float, float]]] = []

    def add_box(field: str, m: Any):
        if isinstance(m, dict):
            if all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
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

    if "mask" in entry:
        add_box("mask", entry["mask"])
    for m in entry.get("masks", []) or []:
        add_box("masks", m)
    if "groundMask" in entry:
        add_box("groundMask", entry["groundMask"])
    for m in entry.get("groundMasks", []) or []:
        add_box("groundMasks", m)
    return out


def register_sector_entries(
    sector_id: str,
    entries: list[dict[str, Any]],
    collision_boxes: Any = None,
    supersedes: list[str] | None = None,
) -> dict[str, Any]:
    """Atomically register sector entries into docs/game_assets/landmarks.json under flock.

    - Replaces ONLY previous entries with sectorId == sector_id, entries with the same IDs,
      and legacy existing_landmark_ids explicitly listed in `supersedes=[...]`.
    - Validates:
        * 0 Cyrillic in new entries
        * 0 overlap with Baunatal Red-Zone [-460..1260, -820..345] and Baunatal landmark masks
        * 0 mask overlap against all retained OTHER entries
        * sacred Baunatal THA 6/6 entries remain intact
    - collision_boxes:
        * dict mapping entry_id -> list of collision box dicts
        * list of box dicts when len(entries) == 1 (or boxes carry an entry_id/target field)
    """
    sec = load_sector(sector_id)
    sid = sec["id"]
    xmin, xmax, zmin, zmax = [float(v) for v in sec["bbox_world"]]
    sup_set = {str(s) for s in (supersedes or [])}
    # Protect sacred Baunatal entries: never allow superseding them
    protected = sup_set.intersection(SACRED_THA_IDS)
    if protected:
        raise ValueError(f"Refusing to supersede sacred Baunatal THA entries: {sorted(protected)}")

    # Normalize and deep-copy entries
    clean_entries: list[dict[str, Any]] = []
    seen_new_ids: set[str] = set()
    for e in entries:
        if not isinstance(e, dict) or not e.get("id"):
            raise ValueError(f"Invalid landmark entry (missing id) in sector {sid}")
        rec = json.loads(json.dumps(e, ensure_ascii=True))
        eid = str(rec["id"])
        if eid in seen_new_ids:
            raise ValueError(f"Duplicate landmark id '{eid}' in register_sector_entries({sid})")
        if _is_baunatal_id(eid):
            raise ValueError(f"Sector {sid} cannot register Baunatal-prefixed landmark id '{eid}'")
        seen_new_ids.add(eid)

        # Attach sectorId metadata unless explicitly set differently
        rec.setdefault("sectorId", sid)

        # Attach collision boxes
        if isinstance(collision_boxes, dict) and eid in collision_boxes:
            boxes = list(collision_boxes[eid] or [])
            if boxes:
                rec["collisionBoxes"] = boxes
        elif isinstance(collision_boxes, list) and collision_boxes:
            if len(entries) == 1:
                rec["collisionBoxes"] = list(collision_boxes)
            else:
                mine = [
                    b for b in collision_boxes
                    if isinstance(b, dict) and str(b.get("entry_id", b.get("landmark_id", ""))) == eid
                ]
                if mine:
                    rec["collisionBoxes"] = [
                        {k: v for k, v in b.items() if k not in ("entry_id", "landmark_id")}
                        for b in mine
                    ]

        # Basic coordinate validation + guarantee exact groundAnchor/yOffset/yawDeg for DriveSim C++ LandmarkRenderer!
        for req in ("x", "z"):
            if req not in rec or not isinstance(rec[req], (int, float)):
                raise ValueError(f"Landmark '{eid}' missing numeric '{req}'")
        ex, ez = float(rec["x"]), float(rec["z"])
        rec.setdefault("groundAnchor", [round(ex, 3), round(ez, 3)])
        rec.setdefault("yOffset", 0.0)
        if "yawDeg" not in rec:
            if isinstance(rec.get("rotY"), (int, float)):
                rec["yawDeg"] = round(float(rec["rotY"]) * 180.0 / math.pi, 2)
            else:
                rec["yawDeg"] = 0.0
        # Ensure canonical landmarks/<file>.glb prefix matching Baunatal & LandmarkRenderer
        if isinstance(rec.get("glb"), str) and rec["glb"] and not rec["glb"].startswith("landmarks/"):
            rec["glb"] = f"landmarks/{os.path.basename(rec['glb'])}"

        # Baunatal Red-Zone anchor check
        rzx0, rzx1, rzz0, rzz1 = BAUNATAL_REDZONE_BBOX
        if rzx0 <= ex <= rzx1 and rzz0 <= ez <= rzz1:
            raise ValueError(f"Landmark '{eid}' anchor ({ex:.1f}, {ez:.1f}) inside Baunatal Red-Zone")

        # Baunatal Red-Zone mask overlap check
        masks = _extract_entry_masks(rec)
        for field, box in masks:
            area = _rect_overlap_area(box, BAUNATAL_REDZONE_BBOX)
            if area > 1e-3:
                raise ValueError(
                    f"Landmark '{eid}' {field} overlaps Baunatal Red-Zone by {area:.2f} m2: {box}"
                )

        # Zero Cyrillic check on serialized entry
        ser = json.dumps(rec, ensure_ascii=True)
        if any("\u0400" <= ch <= "\u04FF" for ch in ser):
            raise ValueError(f"Cyrillic detected in landmark entry '{eid}'")

        clean_entries.append(rec)

    # Acquire lock and perform atomic read-validate-update-write
    with open(LANDMARKS_LOCK, "a+") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            buildings = list(data.get("buildings", []))

            # Determine entries to remove:
            # 1) previous entries owned by this sector (sectorId == sid)
            # 2) any entry whose id is in clean_entries (upsert)
            # 3) legacy superseded ids explicitly listed in supersedes
            removed_sector: list[str] = []
            removed_legacy: list[str] = []
            kept: list[dict[str, Any]] = []
            for b in buildings:
                bid = str(b.get("id", ""))
                if bid in SACRED_THA_IDS:
                    kept.append(b)
                    continue
                if b.get("sectorId") == sid and bid not in seen_new_ids:
                    removed_sector.append(bid)
                    continue
                if bid in sup_set:
                    removed_legacy.append(bid)
                    continue
                if bid in seen_new_ids:
                    # replaced by upsert
                    continue
                kept.append(b)

            # Validate masks of new entries against ALL retained entries
            retained_masks: list[tuple[tuple[float, float, float, float], str, str]] = []
            baunatal_masks: list[tuple[tuple[float, float, float, float], str]] = []
            for b in kept:
                bid = str(b.get("id", ""))
                for field, box in _extract_entry_masks(b):
                    # Only hard-check regular mask/masks for cross-entry overlap
                    if field in ("mask", "masks"):
                        retained_masks.append((box, bid, field))
                    if _is_baunatal_id(bid):
                        baunatal_masks.append((box, bid))

            for e in clean_entries:
                eid = str(e["id"])
                for field, box in _extract_entry_masks(e):
                    if field not in ("mask", "masks"):
                        continue
                    for rbox, rbid, rfield in retained_masks:
                        if rbid == eid:
                            continue
                        area = _rect_overlap_area(box, rbox)
                        if area > 1e-3:
                            raise ValueError(
                                f"Mask overlap ({area:.2f} m2): '{eid}'.{field} {box} vs "
                                f"retained '{rbid}'.{rfield} {rbox}"
                            )
                    for bbox, bbid in baunatal_masks:
                        area = _rect_overlap_area(box, bbox)
                        if area > 1e-3:
                            raise ValueError(
                                f"Baunatal landmark mask overlap ({area:.2f} m2): "
                                f"'{eid}'.{field} {box} vs '{bbid}' {bbox}"
                            )
                    retained_masks.append((box, eid, field))

            new_buildings = kept + clean_entries

            # Confirm sacred THA 6/6 intact after update
            present_ids = {str(b.get("id", "")) for b in new_buildings}
            missing_sacred = [s for s in SACRED_THA_IDS if s not in present_ids]
            if missing_sacred:
                raise ValueError(f"Sacred Baunatal THA entries missing after update: {missing_sacred}")

            # Confirm no duplicate ids
            ids = [str(b.get("id", "")) for b in new_buildings]
            if len(ids) != len(set(ids)):
                raise ValueError("Duplicate landmark ids detected after update")

            data["buildings"] = new_buildings
            serialized = json.dumps(data, indent=2, ensure_ascii=True)
            if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
                raise ValueError("Cyrillic detected in landmarks.json after update")

            parent = os.path.dirname(os.path.abspath(LANDMARKS_JSON))
            fd, tmp_path = tempfile.mkstemp(prefix=".tmp_landmarks_", suffix=".json", dir=parent)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as wf:
                    wf.write(serialized + "\n")
                    wf.flush()
                    os.fsync(wf.fileno())
                os.replace(tmp_path, LANDMARKS_JSON)
            finally:
                if os.path.exists(tmp_path):
                    try:
                        os.unlink(tmp_path)
                    except OSError:
                        pass

            return {
                "sector_id": sid,
                "total_buildings": len(new_buildings),
                "registered": [str(e["id"]) for e in clean_entries],
                "replaced_sector_entries": sorted(removed_sector),
                "removed_legacy_superseded": sorted(removed_legacy),
                "sacred_tha_intact": len(SACRED_THA_IDS),
            }
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


# ==============================================================================
# build_sector_cameras
# ==============================================================================

def _compass_heading(dx: float, dz: float) -> float:
    """Compass heading in degrees clockwise from North (0=N=-z, 90=E=+x, 180=S=+z, 270=W=-x)."""
    return (math.degrees(math.atan2(dx, -dz)) + 360.0) % 360.0


def build_sector_cameras(sector_id: str, cycle: int, out_cameras_json: str) -> dict[str, Any]:
    """Build a comprehensive camera batch JSON for render_engine_qa.py:
      1) Every real photo in <sector_dir>/refs/sv_camera_truth.json with known heading/azimuth,
         matched 1:1 (lat, lon, headingDeg, pitchDeg, vfovDeg, eyeHeight=2.4).
      2) 4-6 structured diagnostic cameras:
         - street-level main corridor views along road centerlines
         - junction curb / driveway close-up views
         - elevated 45-degree oblique overview looking down at the entire sector
    """
    sec = load_sector(sector_id)
    sid = sec["id"]
    sdir = sector_dir(sector_id)
    rdir = sector_renders_dir(sector_id)
    cycle_dir = os.path.join(rdir, f"cycle_{int(cycle):02d}")
    os.makedirs(cycle_dir, exist_ok=True)

    xmin, xmax, zmin, zmax = [float(v) for v in sec["bbox_world"]]
    anc_x, anc_z = [float(v) for v in sec["anchor_xz"]]
    w = xmax - xmin
    h = zmax - zmin
    diag = math.hypot(w, h)

    # Resolve refs directory: support <sector_dir>/refs/... and RAMDISK_REFS_ROOT fallback
    truth_path = None
    for cand in (
        os.path.join(sdir, "refs", "sv_camera_truth.json"),
        os.path.join(RAMDISK_REFS_ROOT, sid, "sv_camera_truth.json"),
        os.path.join(sdir, "sv_camera_truth.json"),
    ):
        if os.path.exists(cand):
            truth_path = cand
            break
    refs_base = os.path.dirname(truth_path) if truth_path else os.path.join(RAMDISK_REFS_ROOT, sid)

    cameras: list[dict[str, Any]] = []
    sv_count = 0

    if truth_path:
        with open(truth_path, "r", encoding="utf-8") as f:
            truth = json.load(f)
        shots = truth.get("shots") or truth.get("photos") or []
        for idx, sh in enumerate(shots):
            # Determine heading/azimuth; skip photos with unknown heading
            hdg = None
            for key in ("headingDeg", "azimuthDeg", "heading", "azimuth"):
                if sh.get(key) is not None:
                    try:
                        hdg = float(sh[key])
                        break
                    except (TypeError, ValueError):
                        pass
            if hdg is None:
                # Maybe nested in view/pose or headingSource missing
                view = sh.get("view") if isinstance(sh.get("view"), dict) else {}
                if view.get("azimuth") is not None:
                    try:
                        hdg = float(view["azimuth"])
                    except (TypeError, ValueError):
                        hdg = None
            if hdg is None:
                continue

            shot_id = str(sh.get("id") or f"sv_{idx:02d}")
            safe_id = "".join(ch if (ch.isalnum() or ch in ("_", "-")) else "_" for ch in shot_id)
            cam: dict[str, Any] = {
                "id": f"sv_{safe_id}",
                "kind": "street_view_match",
                "out": os.path.join(cycle_dir, f"sv_{safe_id}.jpg"),
                "headingDeg": round(float(hdg) % 360.0, 2),
                "pitchDeg": round(float(sh.get("pitchDeg", 0.0) or 0.0), 2),
                "vfovDeg": round(float(sh.get("vfovDeg", sh.get("fov", 65.0)) or 65.0), 2),
                "eyeHeight": round(max(1.5, min(4.0, float(sh.get("eyeHeight", 2.2) or 2.2))), 2),
                "width": 1280,
                "height": 800,
                "hour": round(float(sh.get("hour", 11.5) or 11.5), 2),
            }
            if sh.get("lat") is not None and sh.get("lon") is not None:
                cam["lat"] = float(sh["lat"])
                cam["lon"] = float(sh["lon"])
            elif sh.get("x") is not None and sh.get("z") is not None:
                cam["x"] = float(sh["x"])
                cam["z"] = float(sh["z"])
            elif sh.get("wx") is not None and sh.get("wz") is not None:
                cam["x"] = float(sh["wx"])
                cam["z"] = float(sh["wz"])
            else:
                continue

            # Resolve ref_img path for comparison sheets
            img_rel = sh.get("img_path") or sh.get("file") or sh.get("image")
            if img_rel:
                p = str(img_rel)
                if not os.path.isabs(p):
                    cand1 = os.path.join(refs_base, p)
                    cand2 = os.path.join(sdir, p)
                    cam["ref_img"] = cand1 if os.path.exists(cand1) else cand2
                else:
                    cam["ref_img"] = p
            if sh.get("caption"):
                cam["label"] = str(sh["caption"])[:160]
            cameras.append(cam)
            sv_count += 1

    # Extract FSB roads/junctions for diagnostic cameras
    try:
        fsb_data = extract_fsb_sector_data(sid)
    except Exception:
        fsb_data = {"roads": [], "junctions": [], "buildings": []}
    roads = fsb_data.get("roads", [])
    junctions = fsb_data.get("junctions", [])

    # ------------------------------------------------------------------
    # Diagnostic 1 & 2: street-level corridor views along road centerlines
    # ------------------------------------------------------------------
    # Pick longest distinct major/medium road segments inside sector
    corridor_roads = [
        r for r in roads
        if r.get("length_m", 0.0) >= 25.0 and r.get("cls", 13) <= 12
    ]
    selected_corridors: list[dict[str, Any]] = []
    for r in corridor_roads:
        pts = r["pts"]
        if len(pts) < 2:
            continue
        p0 = pts[0]
        p1 = pts[-1]
        # Pick start point ~20% along polyline so camera views down the street
        mid_idx = max(0, min(len(pts) - 1, int(round(len(pts) * 0.12))))
        pos = pts[mid_idx]
        # Ensure camera position offset slightly to the road side (+2.0m) to avoid centerline clipping
        dx = p1[0] - p0[0]
        dz = p1[2] - p0[2]
        seg_len = math.hypot(dx, dz)
        if seg_len < 15.0:
            continue
        # Check distance from already selected corridors to keep spatial diversity
        if any(math.hypot(pos[0] - sc["pos"][0], pos[2] - sc["pos"][2]) < 0.35 * min(w, h) for sc in selected_corridors):
            continue
        hdg = _compass_heading(dx, dz)
        # Offset slightly right of centerline (perpendicular right = (-dz, dx) with south=+z, east=+x; right of heading)
        nlen = seg_len
        rx = (-dz) / nlen * 1.8
        rz = (dx) / nlen * 1.8
        cx_w = max(xmin + 2.0, min(xmax - 2.0, pos[0] + rx))
        cz_w = max(zmin + 2.0, min(zmax - 2.0, pos[2] + rz))
        selected_corridors.append({
            "road_edge_id": r.get("edge_id"),
            "road_class": r.get("road_class"),
            "pos": [cx_w, pos[1], cz_w],
            "headingDeg": hdg,
            "length_m": r.get("length_m", 0.0),
        })
        if len(selected_corridors) >= 3:
            break

    # Fallback corridor cameras along principal bbox axes if no roads extracted
    if not selected_corridors:
        selected_corridors.append({
            "road_edge_id": None, "road_class": "fallback_east", "pos": [xmin + 0.15 * w, 0.0, zmin + 0.5 * h],
            "headingDeg": 90.0, "length_m": 0.8 * w,
        })
        selected_corridors.append({
            "road_edge_id": None, "road_class": "fallback_north", "pos": [xmin + 0.5 * w, 0.0, zmax - 0.15 * h],
            "headingDeg": 0.0, "length_m": 0.8 * h,
        })

    for ci, sc in enumerate(selected_corridors[:3]):
        cameras.append({
            "id": f"diag_corridor_{ci + 1:02d}",
            "kind": "diagnostic_corridor",
            "road_edge_id": sc.get("road_edge_id"),
            "road_class": sc.get("road_class"),
            "out": os.path.join(cycle_dir, f"diag_corridor_{ci + 1:02d}.jpg"),
            "x": round(sc["pos"][0], 2),
            "z": round(sc["pos"][2], 2),
            "eyeHeight": 2.4,
            "headingDeg": round(sc["headingDeg"], 2),
            "pitchDeg": -2.0,
            "vfovDeg": 65.0,
            "width": 1280,
            "height": 800,
            "hour": 11.5,
        })

    # ------------------------------------------------------------------
    # Diagnostic: junction curb / driveway close-up view
    # ------------------------------------------------------------------
    junc_cam = None
    if junctions:
        # Pick a high-degree junction near the center or first available
        cands = sorted(
            junctions,
            key=lambda j: (-j["degree"], math.hypot(j["x"] - (xmin + 0.5 * w), j["z"] - (zmin + 0.5 * h))),
        )
        j = cands[0]
        # Place camera 18m south-east-ish looking toward junction center, pitch -8 deg
        # Find an approach direction from a nearby road if possible
        best_dir = None
        for r in roads:
            pts = r["pts"]
            for pt in pts:
                d = math.hypot(pt[0] - j["x"], pt[2] - j["z"])
                if 10.0 <= d <= 45.0:
                    best_dir = (j["x"] - pt[0], j["z"] - pt[2])
                    break
            if best_dir:
                break
        if best_dir is None:
            best_dir = (-0.7071, -0.7071)
        bl = math.hypot(best_dir[0], best_dir[1]) or 1.0
        # Camera stands 18m back along opposite direction and looks toward junction
        cam_x = j["x"] - best_dir[0] / bl * 18.0
        cam_z = j["z"] - best_dir[1] / bl * 18.0
        cam_x = max(xmin + 1.0, min(xmax - 1.0, cam_x))
        cam_z = max(zmin + 1.0, min(zmax - 1.0, cam_z))
        hdg = _compass_heading(j["x"] - cam_x, j["z"] - cam_z)
        junc_cam = {
            "id": "diag_junction_curb_01",
            "kind": "diagnostic_junction",
            "junction_xz": [j["x"], j["z"]],
            "junction_degree": j["degree"],
            "out": os.path.join(cycle_dir, "diag_junction_curb_01.jpg"),
            "x": round(cam_x, 2),
            "z": round(cam_z, 2),
            "eyeHeight": 2.4,
            "headingDeg": round(hdg, 2),
            "pitchDeg": -8.0,
            "vfovDeg": 60.0,
            "width": 1280,
            "height": 800,
            "hour": 11.5,
        }
    else:
        # Fallback close-up looking at sector center from 25m away
        cx_s = xmin + 0.5 * w
        cz_s = zmin + 0.5 * h
        cam_x = max(xmin + 2.0, cx_s - 15.0)
        cam_z = min(zmax - 2.0, cz_s + 15.0)
        junc_cam = {
            "id": "diag_junction_curb_01",
            "kind": "diagnostic_junction",
            "out": os.path.join(cycle_dir, "diag_junction_curb_01.jpg"),
            "x": round(cam_x, 2),
            "z": round(cam_z, 2),
            "eyeHeight": 2.4,
            "headingDeg": round(_compass_heading(cx_s - cam_x, cz_s - cam_z), 2),
            "pitchDeg": -8.0,
            "vfovDeg": 60.0,
            "width": 1280,
            "height": 800,
            "hour": 11.5,
        }
    cameras.append(junc_cam)

    # ------------------------------------------------------------------
    # Diagnostic: elevated 45-degree oblique overview shot looking down at sector
    # ------------------------------------------------------------------
    # Position at south-west corner, look toward sector center at pitch -45 deg,
    # eyeHeight scaled to cover entire sector diagonal.
    ov_x = xmin + 0.05 * w
    ov_z = zmax - 0.05 * h
    cx_s = xmin + 0.5 * w
    cz_s = zmin + 0.5 * h
    ov_hdg = _compass_heading(cx_s - ov_x, cz_s - ov_z)
    ov_eye_h = max(65.0, min(1450.0, 0.72 * diag))
    cameras.append({
        "id": "diag_overview_45deg",
        "kind": "diagnostic_overview",
        "out": os.path.join(cycle_dir, "diag_overview_45deg.jpg"),
        "x": round(ov_x, 2),
        "z": round(ov_z, 2),
        "eyeHeight": round(ov_eye_h, 1),
        "headingDeg": round(ov_hdg, 2),
        "pitchDeg": -45.0,
        "vfovDeg": 60.0,
        "width": 1280,
        "height": 800,
        "hour": 11.5,
    })

    # ------------------------------------------------------------------
    # Cycle 3+ extra close diagnostic cameras (KS-100 hero & corridor detail)
    # ------------------------------------------------------------------
    if sid == "KS-015":
        # Cycle 4: close-ups for Goethestern stepped star apron, Annastrasse twin platforms + ticket machines,
        # Parkstrasse 43 hero frontage/facade & Querallee platform ticket machine.
        extra_diags = [
            ("diag_goethestern_star_close", 5312.5, -7011.5, 230.0, 4.0, 3.2, 64.0),
            ("diag_annastrasse_platform_tvm", 5396.0, -6995.0, 152.0, 2.0, 2.6, 62.0),
            ("diag_querallee_platform_tvm", 4984.0, -7058.5, 292.0, 2.0, 2.6, 62.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": round(epitch, 2),
                "vfovDeg": round(efov, 2),
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    if sid == "KS-100":
        extra_diags = [
            ("diag_friedhofskapelle_01", 9529.8, -2610.9, 20.0, 5.0, 2.4, 65.0),
            ("diag_friedhofskapelle_02", 9545.9, -2622.2, 294.2, 10.0, 2.6, 62.0),
            ("diag_logistics_dock_01", 9384.0, -3540.0, 271.7, -1.0, 2.4, 65.0),
            ("diag_logistics_yard_01", 9422.9, -3484.6, 292.5, -2.0, 2.4, 65.0),
            ("diag_logistics_fence_01", 9669.4, -3484.6, 290.1, 0.0, 2.4, 65.0),
            ("diag_hauptstrasse_bay_01", 9546.7, -2453.7, 228.2, -5.0, 2.4, 65.0),
            ("diag_talstrasse_bay_01", 9476.0, -2932.0, 51.1, -4.0, 2.4, 65.0),
            ("diag_fressnapf_01", 9283.8, -3322.1, 309.9, 1.0, 2.4, 65.0),
            ("diag_fressnapf_02", 9221.9, -3376.7, 100.0, 1.0, 2.4, 65.0),
            ("diag_winkler_01", 9645.6, -3448.2, 270.0, 1.0, 2.4, 65.0),
            ("diag_atc_autoteile_01", 9441.0, -3446.1, 299.4, 0.0, 2.4, 65.0),
            ("diag_crosswalk_haupt_01", 9548.0, -2455.0, 230.2, -8.0, 2.4, 65.0),
        ]
        if int(cycle) >= 4:
            # Cycle 4: perpendicular close framing of SCHENKER east sign, GEILERT & KANSTEIN south sign,
            # TECHNOFORM east sign, plus stacked ISO container yard close-up.
            extra_diags = extra_diags + [
                ("diag_sign_schenker_east_01", 9380.0, -3540.0, 270.4, 12.6, 2.4, 55.0),
                ("diag_sign_geilert_south_01", 9467.5, -3466.5, 23.3, 19.0, 2.4, 62.0),
                ("diag_sign_technoform_east_01", 9663.2, -3498.3, 226.9, 21.1, 2.4, 64.0),
                ("diag_yard_stack_01", 9436.0, -3472.0, 319.4, -2.0, 2.4, 65.0),
                ("diag_yard_west_01", 9252.0, -3256.0, 124.0, 0.0, 2.4, 65.0),
            ]
        if int(cycle) >= 5:
            # Cycle 5: lychgate roof over Friedhofskapelle cemetery gate + slim 1-bay NVV
            # shelters (Talstrasse, Bachstrasse) + dark basalt parking bay contrast check.
            extra_diags = extra_diags + [
                ("diag_friedhofskapelle_gate_01", 9524.0, -2600.0, 24.0, 4.5, 2.4, 58.0),
                ("diag_shelter_talstrasse_01", 9472.0, -2932.0, 240.3, -4.7, 2.4, 58.0),
                ("diag_shelter_bachstrasse_01", 9270.5, -2456.5, 37.3, -2.0, 2.4, 58.0),
            ]
        if int(cycle) >= 6:
            # Cycle 6: close-up of lychgate wing piers + warm soffit/finials, Talstrasse-Sued slim
            # shelter (H header + manifestation band), and south logistics hall rooftop hatches/vents.
            extra_diags = extra_diags + [
                ("diag_friedhofskapelle_gate_close_01", 9525.5, -2613.0, 42.4, 5.6, 2.4, 58.0),
                ("diag_shelter_talstrasse_sued_01", 9613.87, -2889.14, 130.0, -3.8, 2.4, 58.0),
                ("diag_roof_south_halls_01", 9610.0, -3530.0, 185.4, -5.8, 22.0, 68.0),
            ]
        if int(cycle) >= 7:
            # Cycle 7: enlarged NVV station name board, overhead-catenary mast/span wire,
            # grounded granite Baumscheibe, wayside cross forecourt & shop-window display strips.
            extra_diags = extra_diags + [
                ("diag_station_board_bach_01", 9275.1, -2463.0, 61.2, -2.0, 2.4, 58.0),
                ("diag_span_wire_schoene_01", 9465.0, -2404.0, 129.7, 8.0, 2.4, 62.0),
                ("diag_baumscheibe_west_01", 9226.5, -2939.0, 231.3, -8.0, 2.4, 58.0),
                ("diag_chapel_cross_forecourt_01", 9539.0, -2609.0, 319.7, -2.0, 2.4, 58.0),
                ("diag_shop_display_atc_01", 9435.7, -3449.0, 299.4, 0.0, 2.4, 62.0),
            ]
        if int(cycle) >= 8:
            # Cycle 8: sidewalk goods plinths + A-frames at Fressnapf, street-name sign at Talstrasse.
            extra_diags = extra_diags + [
                ("diag_goods_plinth_fressnapf_01", 9265.2, -3328.3, 180.0, -4.0, 2.4, 62.0),
                ("diag_roadsign_talstrasse_01", 9450.2, -2936.2, 61.0, 8.0, 2.4, 58.0),
            ]
        if int(cycle) >= 9:
            # Cycle 9: hex stop planter, DFI totem, cart corral at Fressnapf, delivery van.
            extra_diags = extra_diags + [
                ("diag_stop_planter_dfI_schoene_01", 9490.0, -2398.0, 125.0, -3.0, 2.4, 62.0),
                ("diag_cart_corral_fressnapf_01", 9268.0, -3326.5, 180.0, -4.0, 2.4, 62.0),
                ("diag_delivery_van_yard_01", 9295.0, -3489.0, 270.0, -3.0, 2.4, 62.0),
            ]
        if int(cycle) >= 10:
            # Cycle 10: stop litter bin, Fressnapf front-lot parked cars, chapel wall benches.
            extra_diags = extra_diags + [
                ("diag_stop_litter_bin_schoene_01", 9487.0, -2398.0, 100.0, -4.0, 2.4, 60.0),
                ("diag_fressnapf_lot_cars_01", 9288.0, -3304.0, 210.0, -4.0, 2.4, 62.0),
                ("diag_chapel_bench_01", 9528.5, -2613.0, 320.0, -2.0, 2.4, 60.0),
            ]
        if int(cycle) >= 11:
            # Cycle 11: pallet stacks in south_w yard + relocated Bachstrasse bike rack.
            extra_diags = extra_diags + [
                ("diag_pallet_stacks_yard_01", 9321.0, -3445.0, 170.0, -4.0, 2.4, 62.0),
                ("diag_bike_rack_bach_01", 9272.0, -2484.5, 45.0, -2.0, 2.4, 62.0),
            ]
        if int(cycle) >= 12:
            # Cycle 12: stop benches at Schoene west & Talstrasse.
            extra_diags = extra_diags + [
                ("diag_stop_bench_schoene_01", 9461.5, -2382.0, 260.0, -4.0, 2.4, 60.0),
                ("diag_stop_bench_talstrasse_01", 9459.5, -2933.5, 90.0, -4.0, 2.4, 60.0),
            ]
        if int(cycle) >= 13:
            # Cycle 13: cast-iron curb gutter grates along Talstrasse.
            extra_diags = extra_diags + [
                ("diag_gutter_grate_talstrasse_01", 9449.0, -2928.5, 300.0, -12.0, 2.4, 58.0),
                ("diag_gutter_grate_talstrasse_02", 9457.0, -2922.5, 300.0, -14.0, 2.4, 58.0),
            ]
        if int(cycle) >= 14:
            # Cycle 14: street-name signs at Talstrasse-Sued and Freibad stops.
            extra_diags = extra_diags + [
                ("diag_roadsign_talstrasse_sued_01", 9615.0, -2890.0, 55.0, -2.0, 2.4, 60.0),
                ("diag_roadsign_freibad_01", 9642.5, -3575.5, 230.0, -2.0, 2.4, 60.0),
            ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })
    elif sid == "KS-019":
        # Cycle 5: fix Commons 03/04 forecourt (Willy-Brandt-Platz) photo headings (true photos look ESE
        # toward the iconic cantilevered canopy and ICE-Bahnhof concourse, not west along the Allee)
        # and add dedicated close-up diagnostic cameras verifying canopy/buses/refuge/allee frontage.
        for _c in cameras:
            _cid = _c.get("id")
            if _cid in ("sv_commons_03", "sv_commons_04"):
                _c.pop("lat", None)
                _c.pop("lon", None)
                if _cid == "sv_commons_03":
                    _c["x"], _c["z"] = 3030.0, -6782.0
                    _c["headingDeg"], _c["pitchDeg"], _c["vfovDeg"], _c["eyeHeight"] = 120.0, 3.0, 67.4, 2.0
                else:
                    _c["x"], _c["z"] = 3033.0, -6784.0
                    _c["headingDeg"], _c["pitchDeg"], _c["vfovDeg"], _c["eyeHeight"] = 119.0, 2.5, 67.4, 2.0
            elif _cid == "sv_commons_02":
                # True telephoto west Allee vista from south curb in front of Bahnhof
                _c["pitchDeg"] = 0.5
        if int(cycle) >= 5:
            extra_diags = [
                ("diag_willy_brandt_canopy", 3016.0, -6786.0, 120.0, 4.0, 2.2, 68.0),
                ("diag_forecourt_refuge", 3093.5, -6789.0, 258.0, -13.0, 2.6, 62.0),
                ("diag_allee_frontage", 3076.0, -6785.5, 282.0, 2.0, 2.2, 34.0),
                ("diag_hub_kvg", 3126.0, -6772.0, 105.0, 2.0, 1.8, 64.0),
                ("diag_forecourt_kvg_bus", 3091.0, -6772.0, 260.0, 1.0, 2.0, 56.0),
                ("diag_allee_intersection_signals", 3038.0, -6797.0, 80.0, 3.0, 2.2, 64.0),
            ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })
    elif sid == "KS-004":
        # Cycle 5: dedicated close-ups proving Lutherkirche west portal archivolts & chancel apse/rose,
        # Parkhaus Vaterland SE blade signs + P pylon + aligned south barrier, Zeughaus crown ivy,
        # Sternhochhaus CAFE AM STERN secondary bays & edges 4/5 balconies, Am Stern block 6 signal span.
        if int(cycle) >= 5:
            extra_diags = [
                ("diag_lutherkirche_portal", 6605.8, -7349.8, 90.0, 14.0, 2.4, 68.0),
                ("diag_lutherkirche_apse", 6657.0, -7355.0, 231.0, 12.0, 2.4, 66.0),
                ("diag_parkhaus_corner", 6381.8, -7342.8, 198.6, 7.0, 2.4, 70.0),
                ("diag_parkhaus_retail", 6374.5, -7346.5, 229.2, 7.0, 2.4, 74.0),
                ("diag_tram_switch_b5", 6881.0, -7300.0, 325.7, 6.0, 2.4, 68.0),
                ("diag_zeughaus_ivy", 7225.5, -7302.5, 123.0, 24.0, 2.4, 68.0),
                ("diag_sternhochhaus_east", 7004.0, -7475.0, 251.6, 14.0, 2.4, 68.0),
                ("diag_am_stern_span_b6", 6890.0, -7318.0, 129.0, 8.0, 2.4, 68.0),
            ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })
    elif sid == "KS-095":
        # Cycle 3: close-up diagnostics for Friedhofskapelle, Staedtischer Bauhof & Demme Kuechen
        # frontage aprons, Udenhaeuser Markt zebra/curb-drop pads, glasshouse interior, Rothwesten dock hall & annex.
        extra_diags = [
            ("diag_friedhofskapelle_01", 5858.0, -11624.0, 293.8, 4.0, 2.4, 62.0),
            ("diag_friedhofskapelle_02", 5858.0, -11654.0, 246.2, 4.0, 2.4, 62.0),
            ("diag_bauhof_apron_01", 5868.0, -11514.0, 45.0, -4.0, 2.4, 64.0),
            ("diag_demme_north_01", 6434.0, -11566.0, 188.0, -2.0, 2.4, 64.0),
            ("diag_demme_forecourt_01", 6426.0, -11501.0, 30.0, 2.0, 2.4, 64.0),
            ("diag_markt_zebra_01", 6548.0, -11500.8, 0.0, -3.0, 2.4, 64.0),
            ("diag_markt_piazza_01", 6534.0, -11499.5, 25.0, -2.0, 2.4, 64.0),
            ("diag_glasshouse_01", 7224.0, -11005.0, 301.0, 2.0, 2.4, 62.0),
            ("diag_glasshouse_02", 7166.0, -10994.0, 12.0, -2.0, 2.4, 62.0),
            ("diag_glasshouse_03", 7120.0, -11034.0, 90.0, 2.0, 2.4, 62.0),
            ("diag_rothwesten_hall_01", 7272.0, -11603.0, 90.0, 5.0, 2.4, 64.0),
            ("diag_rothwesten_hall_02", 7274.0, -11640.0, 90.0, 5.0, 2.4, 64.0),
            ("diag_rothwesten_annex_01", 7340.0, -11318.0, 0.0, 2.0, 2.4, 64.0),
            ("diag_skillion_nord_01", 7175.0, -10914.0, 355.0, 2.0, 2.4, 64.0),
            ("diag_bp_busstop_01", 6794.0, -11742.0, 221.0, -2.0, 2.4, 64.0),
            ("diag_west_busstop_01", 7082.0, -11430.0, 22.0, -2.0, 2.4, 64.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": round(epitch, 2),
                "vfovDeg": round(efov, 2),
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-007":
        # Cycle 5: closer sunlit Karlskirche framing with pale cobble forecourt apron,
        # sunlit Obere Koenigsstrasse 3/4 view of Galeria curved corner drum + facade,
        # plus new KVG Tram 4 diagnostic on Obere Koenigsstrasse.
        extra_diags = [
            ("diag_rathaus_ehrenhof", 6312.0, -6676.0, 123.0, 12.0, 2.4, 70.0),
            ("diag_karlskirche", 6455.5, -6629.0, 118.0, 13.5, 2.4, 68.0),
            ("diag_galeria", 6418.0, -6778.0, 262.0, 12.0, 2.4, 68.0),
            ("diag_tram_kvg", 6386.0, -6754.0, 211.0, 2.5, 2.2, 62.0),
            ("diag_tram_side", 6381.58, -6735.16, 271.2, 3.0, 2.2, 64.0),
        ]
        diag_hours = {"diag_karlskirche": 14.5}
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": diag_hours.get(eid, 11.5),
            })

    elif sid == "KS-071":
        # Cycle 6: Kirchhof plaza camera moved off the adjacent apartment footprint (2765,-8885 was 0.7 m
        # from the plain grey gable wall) to a clear south-east corner vantage framing hall, plaza & cross.
        extra_diags = [
            ("diag_herz_mariae_hero", 2688.2, -8979.6, 180.0, 9.0, 2.4, 68.0),
            ("diag_herz_mariae_portal", 2687.6, -8958.5, 180.0, 8.0, 2.2, 65.0),
            ("diag_herz_mariae_campanile", 2688.0, -8957.0, 301.0, 18.0, 2.4, 68.0),
            ("diag_herz_kirchhof_plaza", 2787.4, -8878.0, 330.4, 5.5, 2.4, 68.0),
            ("diag_wolfhager_east_curb", 3505.0, -8802.2, 281.0, -1.0, 2.3, 65.0),
            ("diag_hillside_lerchenfeld", 1738.0, -8813.4, 271.5, 0.0, 2.4, 65.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-075":
        # Cycle 5: close-up diagnostic cameras for hillside retaining-edge sidewalks,
        # Dehner commercial hall, commercial rear loading bays, street-name signs & roof/plinth richness.
        extra_diags = [
            # Steep hillside retaining-edge sidewalk connectors (Erfurter Str / Steffensbreite / Eisenbahnweg)
            ("diag_hillside_cheek_01", 4348.0, -10350.0, 1.7, -3.0, 2.4, 65.0),
            ("diag_hillside_cheek_02", 4476.0, -10287.6, 273.6, -2.0, 2.4, 65.0),
            ("diag_hillside_cheek_03", 4252.0, -10360.0, 351.0, -2.0, 2.4, 65.0),
            # Dehner garden centre & tram node (service road east of hall)
            ("diag_dehner_01", 5153.0, -10156.0, 270.0, 11.0, 2.4, 68.0, 9.0),
            ("diag_dehner_02", 5117.5, -10191.5, 180.0, 11.0, 2.6, 60.0, 17.6),
            # Commercial hall rear loading bays with yellow dock bumpers (se_center)
            ("diag_commercial_rear_01", 5215.0, -10464.0, 0.0, 5.0, 2.4, 70.0),
            # Triftstrasse tram stop / street-name signs
            ("diag_trift_signs_01", 4875.0, -10682.0, 255.0, 0.0, 2.4, 65.0),
            # Dense residential roof & plinth material richness (Bei den Weidenbaeumen row)
            ("diag_res_plinth_01", 4745.0, -10537.0, 0.0, 2.0, 2.4, 68.0),
            ("diag_res_plinth_02", 4750.0, -10540.0, 180.0, 2.0, 2.4, 68.0),
            # Cycle 6: large 9,377 m2 hall fascia/ribs/signage & residential hilltop plinths
            ("diag_se_hall_fascia_01", 5272.0, -10587.0, 270.0, 4.5, 2.4, 70.0, 16.5),
            ("diag_nw_res_plinth_01", 4482.0, -10272.0, 250.0, 2.0, 2.4, 68.0),
            # Cycle 7: Dehner nursery yard & cart bay, 9,377 m2 hall dock/roof ducts, Berliner tram & residential canopies
            ("diag_dehner_yard_01", 5136.0, -10204.0, 255.0, 1.5, 2.8, 70.0),
            ("diag_dehner_yard_02", 5114.0, -10186.0, 285.0, 1.5, 2.4, 68.0),
            ("diag_hall_dock_01", 5238.0, -10661.0, 180.0, 5.0, 2.4, 70.0, 4.8),
            ("diag_hall_roof_01", 5266.0, -10634.0, 305.1, -18.0, 22.0, 70.0),
            ("diag_berliner_tram_01", 5152.0, -10318.0, 153.0, 2.0, 2.4, 68.0),
            ("diag_res_canopy_01", 4476.0, -10254.0, 195.0, 2.0, 2.4, 68.0),
            # Cycle 8: Dehner terrace/stairs, hall north parapet rail, compact tactile pad & sv07 residential windows
            ("diag_dehner_terrace_01", 5085.5, -10191.5, 25.0, 6.0, 2.4, 68.0),
            ("diag_hall_parapet_01", 5260.0, -10638.0, 302.5, -8.0, 14.0, 62.0),
            ("diag_tactile_compact_01", 5440.5, -10630.5, 348.0, -18.0, 2.2, 60.0),
            ("diag_sw07_windows_01", 4202.81, -10660.92, 109.25, 6.0, 2.0, 55.0, 9.0),
            # Cycle 10: industrial portal-frame relief on Rohrwiesenstrasse & upper-floor shutter boxes
            ("diag_gewerbe_rohrwiesen_01", 5455.0, -10302.0, 50.0, 4.0, 2.4, 68.0, 9.5),
            ("diag_gewerbe_rohrwiesen_02", 5611.5, -10220.5, 221.0, 5.0, 2.4, 68.0, 10.5),
            ("diag_upper_shutters_01", 4480.0, -10174.1, 270.0, 12.0, 2.4, 60.0, 10.0),
            ("diag_garage_roof_01", 4868.8, -10638.0, 180.0, -12.0, 9.0, 64.0, 10.0),
            ("diag_dehner_yard_closer_01", 5117.6, -10189.0, 180.0, 15.0, 2.6, 64.0, 17.6),
        ]
        for ed in extra_diags:
            eid, ex, ez, ehdg, epitch, eeye, efov = ed[:7]
            ehour = ed[7] if len(ed) > 7 else 11.5
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": ehour,
            })

    elif sid == "KS-087":
        # Cycle 6: dedicated close-up diagnostic cameras proving the two 7 m Stuttgarter junction
        # commercial pylons, cabinet + Z229 cycleway sign cluster, B18/B19/B29 secondary shopfronts,
        # JOKA SE loading apron/arrows/bollards/chamfers, east parking bays and farm-track culvert grates.
        # Cycle 7 adds dedicated rooftop billboard, active freight yard, culvert guardrail/boulder and north frontage views.
        extra_diags = [
            ("/diag_c6_pylons", 5273.3, -1815.1, 170.5, 3.0, 2.8, 68.0),
            ("/diag_c6_pylon1", 5345.0, -1775.0, 205.0, 4.0, 2.4, 62.0),
            ("/diag_c6_pylon2", 5245.7, -1750.7, 241.0, 2.0, 2.4, 62.0),
            ("/diag_c6_sh_b18", 5255.0, -1779.0, 329.9, 2.0, 2.2, 60.0),
            ("/diag_c6_sh_b19", 5219.0, -1755.0, 330.3, 2.0, 2.2, 60.0),
            ("/diag_c6_sh_b29", 5511.0, -1789.5, 329.2, 2.0, 2.2, 60.0),
            ("/diag_c6_joka_se", 5420.0, -1868.0, 346.0, -3.0, 2.8, 68.0),
            ("/diag_c6_joka_aerial", 5425.0, -1815.0, 343.6, -28.0, 30.0, 62.0),
            ("/diag_c6_culvert", 4585.3, -1908.8, 157.6, -14.0, 2.2, 55.0),
            ("/diag_c6_culvert2", 4544.0, -2102.0, 37.6, -11.0, 2.2, 58.0),
            ("/diag_c6_bays", 5380.0, -1725.0, 118.6, -2.0, 2.4, 65.0),
            # Cycle 7: glowing rooftop JOKA billboards, docked freight trailers/tractors/forks/pallets,
            # yellow apron lane banding, aerial-oblique culvert guardrail/boulder/sedge views, north frontage furniture.
            ("/diag_c7_joka_roof", 5538.0, -1872.0, 309.3, -22.0, 78.0, 62.0),
            ("/diag_c7_joka_freight", 5498.0, -1868.0, 336.0, -20.0, 36.0, 64.0),
            ("/diag_c7_dock_trailers", 5508.0, -1902.0, 316.8, -8.0, 5.5, 68.0),
            ("/diag_c7_dock_close", 5496.0, -1930.0, 294.8, -6.0, 2.6, 68.0),
            ("/diag_c7_culvert_c0", 4582.5, -1916.0, 155.8, -24.0, 8.5, 60.0),
            ("/diag_c7_culvert_c1", 4556.2, -2104.2, 326.7, -22.0, 7.8, 60.0),
            ("/diag_c7_north_furniture", 5216.0, -1688.0, 34.0, -10.0, 5.0, 66.0),
            ("/diag_c7_north_bays", 5392.0, -1712.0, 105.1, -14.0, 11.0, 64.0),
            ("/diag_c7_north_bike", 5038.0, -1661.0, 81.5, -7.0, 3.0, 64.0),
            # Cycle 8: billboard rear truss lattice/catwalk/ladder close-up, docked trailer u=62.17
            # canopy clearance low-angle proof, cart corral wire-basket detail, NW yard props, culvert post bevels & tall reeds.
            ("/diag_c8_joka_billboard", 5468.8, -1941.9, 111.7, -6.0, 12.5, 62.0),
            ("/diag_c8_dock_u62", 5489.2, -1926.4, 289.3, 5.0, 2.4, 68.0),
            ("/diag_c8_cart_corral", 5242.5, -1690.5, 60.5, -8.0, 1.8, 60.0),
            ("/diag_c8_joka_nw_yard", 5476.0, -2086.0, 236.3, -14.0, 14.0, 64.0),
            ("/diag_c8_culvert_posts", 4577.0, -1914.0, 139.0, -8.0, 4.2, 62.0),
            # Cycle 9: oblique roof view of the 5 large dark PV array blocks, billboard ladder cage/brackets,
            # north-frontage green buffer swale+scrub+trees, and west_rural timber duckboard approach pad.
            ("/diag_c9_joka_pv", 5382.1, -1927.1, 27.3, -24.0, 44.0, 64.0),
            ("/diag_c9_billboard_cage", 5465.65, -1936.22, 86.8, -6.0, 11.5, 58.0),
            ("/diag_c9_north_swale", 5242.0, -1692.0, 45.0, -10.0, 2.4, 64.0),
            ("/diag_c9_north_green", 5392.0, -1706.0, 113.4, -10.0, 2.4, 64.0),
            ("/diag_c9_swale_pad", 4582.46, -1906.23, 101.4, -12.0, 2.6, 62.0),
            # Cycle 10: concrete bollards along north swale edge, JOKA east-corner roof access hatch + vent stacks.
            ("/diag_c10_swale_bollards", 5288.0, -1722.0, 27.8, -4.1, 2.2, 64.0),
            ("/diag_c10_swale_bollards_b", 5306.5, -1734.0, 328.7, -4.4, 1.8, 64.0),
            ("/diag_c10_joka_hatch", 5283.0, -1898.0, 45.6, -12.0, 22.0, 60.0),
            ("/diag_c10_joka_vents", 5276.0, -1930.0, 30.8, -12.4, 22.0, 58.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            eid_clean = eid.lstrip("/")
            cameras.append({
                "id": eid_clean,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid_clean}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-081":
        # Cycle 3: close-up diagnostics for the unified Kraftzentrale pipe bridge,
        # Henschel loading-dock yards, Fraunhofer bus stop and Rothenditmold station edge.
        extra_diags = [
            ("diag_kraftzentrale_bridge", 5170.0, -7805.0, 93.1, 4.0, 3.0, 68.0),
            ("diag_kraftzentrale_45", 5128.0, -7762.0, 71.2, 12.0, 30.0, 64.0),
            ("diag_henschel_hall_dock", 5708.0, -7845.5, 289.1, 3.0, 3.0, 68.0),
            ("diag_fraunhofer_stop", 5678.0, -7536.0, 317.1, 2.0, 2.4, 68.0),
            ("diag_rothenditmold_station", 5848.0, -7862.0, 227.1, 2.0, 2.4, 68.0),
            ("diag_rothenditmold_hall", 5800.0, -7640.0, 287.6, 12.0, 28.0, 64.0),
        ]
        if int(cycle) >= 5:
            # Cycle 5: rooftop boiler stacks, brightened pipe-bridge plinths, Zone D truck yard &
            # stacked ISO containers, plus direct street-level facades of xneX and xng3.
            extra_diags = extra_diags + [
                ("diag_uLl7_boiler_stacks", 5200.0, -7847.0, 100.7, 15.0, 3.0, 64.0),
                ("diag_zoneD_truck_yard", 5552.0, -7737.0, 229.0, -2.0, 2.8, 68.0),
                ("diag_zoneD_containers", 5568.0, -7739.0, 81.7, 2.0, 2.6, 66.0),
                ("diag_xneX_facade", 5710.0, -7782.0, 176.0, 6.0, 2.4, 68.0),
                ("diag_xng3_street", 5740.0, -7755.0, 62.9, 6.0, 2.4, 68.0),
            ]
        if int(cycle) >= 5:
            # Cycle 6: replace the shaded west-facing bridge cam & xneX cam with sunlit southern
            # approaches; add boiler-stack close-up and Zone D container-yard detail.
            diag_override = {
                "diag_kraftzentrale_bridge": (5180.0, -7801.8, 81.9, 5.0, 2.6, 68.0),
                "diag_xneX_facade": (5712.0, -7668.0, 0.0, 9.0, 2.4, 68.0),
            }
            extra_diags = [((e[0],) + diag_override[e[0]] + e[7:]) if e[0] in diag_override else e for e in extra_diags]
            extra_diags = extra_diags + [
                ("diag_kraftzentrale_stack", 5168.0, -7798.0, 143.1, 11.0, 24.0, 66.0),
                ("diag_zoneD_yard_detail", 5558.0, -7738.0, 221.0, -1.0, 2.6, 66.0),
            ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-061":
        # Cycle 3: dedicated close-up diagnostics proving documenta urbana 1982 postmodern sculpting
        # (glazed stairwell cylinders, teal/terracotta balcony stacks, stepped terraces, deck bridges),
        # Dreifaltigkeitskirche Gothic tracery/rose window/campanile, Rhoenplatz retail shopfronts &
        # awnings, flush RM zebra crossings and the embedded tram corridor.
        extra_diags = [
            ("diag_documenta_urbana", 3156.9, -4566.3, 200.1, 14.0, 2.4, 68.0),
            ("diag_documenta_terraces", 3182.3, -4703.9, 255.0, 6.0, 2.4, 68.0),
            ("diag_documenta_bridge", 3470.0, -4630.0, 220.4, 10.0, 2.4, 64.0),
            ("diag_documenta_courtyard", 3016.0, -4716.0, 0.0, -1.5, 2.4, 66.0),
            ("diag_dreifaltigkeitskirche", 3445.0, -5126.0, 218.7, 10.0, 2.4, 68.0),
            ("diag_kirche_rose_portal", 3428.0, -5130.5, 191.6, 9.0, 2.4, 64.0),
            ("diag_dreifaltigkeitskirche_tower", 3449.0, -5086.0, 278.7, 14.0, 2.4, 68.0),
            ("diag_rhoenplatz_retail", 3508.1, -4762.5, 58.8, 4.0, 2.4, 66.0),
            ("diag_rhoenplatz_shops", 3516.8, -4745.9, 169.0, 4.0, 2.4, 66.0),
            ("diag_tram_corridor", 3416.4, -5071.4, 331.2, -2.5, 2.6, 64.0),
            ("diag_crosswalk_rhonplatz", 3568.0, -4786.0, 148.2, -8.0, 2.4, 64.0),
        ]
        if int(cycle) >= 8:
            # Cycle 8: eye-level close-up of the recessed south portal + flanking lancet sidelights,
            # and a tight upward view of the polygon-conforming documenta 25.6m tower crown.
            extra_diags = extra_diags + [
                ("diag_kirche_portal_close", 3426.6, -5124.4, 192.1, 10.5, 2.1, 64.0),
                ("diag_documenta_tower_crown", 3172.0, -4545.0, 225.7, 19.0, 2.4, 68.0),
            ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-070":
        # Cycle 4: close-up hero & streetscape diagnostic cameras (Klosterkirche, Hallenbad planted lot,
        # kerbside parking in village core, dropped-kerb zebra ramps, flower beds, Schwaelmer Fachwerk).
        extra_diags = [
            ("diag_klosterkirche", 2170.0, -3063.0, 46.3, 9.0, 2.4, 68.0),
            ("diag_hallenbad", 2538.0, -2970.0, 110.6, 6.0, 2.4, 70.0),
            ("diag_hallenbad_islands", 2478.0, -2992.0, 116.0, 9.0, 5.5, 68.0),
            ("diag_kerbside_n2", 2095.0, -2906.0, 200.0, 5.0, 2.4, 68.0),
            ("diag_zebra_ramp_n1", 1820.0, -3070.0, 140.0, -7.0, 2.4, 68.0),
            ("diag_schwaelmer_haus", 466.0, -2803.0, 129.1, 7.0, 2.4, 65.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-091":
        # Cycle 3: dedicated close-up hero cameras (12-sided Habichtswald lookout tower & Klinik
        # Harleshausen entrance) plus zebra crossings, retail frontages, campus furniture & hillside stairs.
        extra_diags = [
            ("diag_lookout_tower", 267.5, -8372.0, 143.1, 14.0, 2.6, 68.0),
            ("diag_lookout_tower_portal", 278.6, -8378.0, 180.0, -12.0, 2.6, 68.0),
            ("diag_clinic_hero", 1427.5, -8642.0, 1.3, 6.0, 2.4, 58.0),
            ("diag_clinic_furniture", 1416.0, -8653.0, 297.8, -2.0, 2.4, 65.0),
            ("diag_school_crossing", 777.0, -8647.5, 43.7, -8.0, 2.4, 64.0),
            ("diag_rasenallee_crossing", 729.0, -8744.5, 149.5, -6.0, 2.4, 64.0),
            ("diag_wilhelm_retail", 1084.5, -8887.5, 243.4, 2.0, 2.4, 66.0),
            ("diag_rasenallee_retail", 764.0, -8809.0, 93.4, 2.0, 2.4, 66.0),
            ("diag_awo_furniture", 1002.0, -8666.0, 259.7, -2.0, 2.4, 66.0),
            ("diag_hillside_stairs", 775.5, -9325.5, 17.6, -2.0, 2.4, 64.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-040":
        # Cycle 5: dedicated hero framing of the rebuilt silver-white Rothenbach-Halle north facade
        # (blue Rothenbach-Halle lettering wing + glazed portal + crimson panels + 2-row glass ribbon +
        # interlocking Betonpflaster forecourt) plus a close-up of the Giesewiesen agricultural meadow.
        if int(cycle) >= 5:
            extra_diags = [
                ("hero_rothenbach_halle", 6700.0, -4110.0, 170.0, 3.5, 3.5, 50.0),
                ("diag_giesewiesen_meadow", 6028.3, -3733.0, 203.6, 0.0, 2.2, 55.0),
            ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 16.2 if "rothenbach" in eid else 13.5,
                })

    elif sid == "KS-029":
        # Cycle 5: dedicated close-up cameras framing Park Schoenfeld pond basin & jetty,
        # Kreuzkirche hero silhouette/porch, hotel courtyard, Allee recessed facades,
        # rooftop solar/skylight additions, and Luisenstr/Seitenstr street life.
        extra_diags = [
            ("diag_park_schoenfeld_playground", 4999.0, -6798.0, 309.1, -8.0, 3.2, 65.0),
            ("diag_park_schoenfeld_pond", 5076.0, -6752.0, 240.3, -8.0, 3.0, 65.0),
            ("diag_kreuzkirche_hero", 5014.0, -6719.0, 45.0, 12.0, 2.4, 68.0),
            ("diag_kreuzkirche_porch", 5036.0, -6716.5, 2.2, 4.0, 2.0, 62.0),
            ("diag_hotel_courtyard", 5402.0, -6651.0, 353.8, 2.0, 5.0, 68.0),
            ("diag_allee_recessed_facades", 5286.0, -6624.0, 55.6, 4.0, 2.2, 64.0),
            ("diag_rooftop_solar_skylights", 5276.0, -6628.0, 24.0, -24.0, 26.0, 62.0),
            ("diag_luisenstrasse_street", 5151.0, -6771.0, 118.0, -2.0, 2.2, 65.0),
            # Cycle 6: 3D recessed storefront close-ups + B2 campus & B5 Sporthalle street-life views + green roof check
            ("diag_storefront_recessed", 5292.0, -6614.0, 152.0, 1.0, 2.2, 64.0),
            ("diag_storefront_luisen", 5222.0, -6624.0, 138.8, 1.0, 2.2, 64.0),
            ("diag_streetlife_campus_b2", 5046.0, -6628.0, 105.0, 0.0, 2.4, 68.0),
            ("diag_streetlife_sporthalle_b5", 5416.0, -6794.0, 245.0, 1.0, 2.4, 68.0),
            ("diag_rooftop_green_sedum", 5420.0, -6788.0, 23.0, -19.0, 20.0, 64.0),
            # Cycle 7: dedicated tall framing of full 43.6m Kreuzkirche tower + 5-spire crown + lucarnes
            ("diag_kreuzkirche_tower_spire", 5058.0, -6775.0, 197.8, 22.0, 2.4, 72.0),
            # Cycle 8: dedicated Koenigstor commercial delivery bay + van camera & Park Schoenfeld pond loop/spur view
            ("diag_koenigstor_delivery", 5215.5, -6697.5, 145.6, -3.0, 2.2, 62.0),
            ("diag_park_schoenfeld_spur", 5076.0, -6708.5, 315.0, -16.0, 7.0, 68.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-005":
        # Cycle 3: dedicated hero close-up cameras for Markthalle volute gables, Martinskirche west twin towers,
        # Brüderkirche apse/turret, Zisselbrunnen sculpture, Hansa-Haus pale travertine ribbon, Finanzamt west wings.
        extra_diags = [
            ("diag_markthalle_hero", 7114.0, -7076.0, 230.9, 7.0, 2.4, 68.0),
            ("diag_martinskirche_hero", 6906.0, -7162.0, 26.3, 14.0, 2.4, 68.0),
            ("diag_bruederkirche_hero", 7140.0, -6940.0, 30.8, 10.0, 2.4, 66.0),
            ("diag_hansa_altmarkt", 7168.0, -7125.0, 331.8, 7.0, 2.4, 66.0),
            ("diag_zisselbrunnen", 7161.0, -7073.0, 40.2, -1.0, 2.2, 62.0),
            ("diag_finanzamt_west", 7178.0, -7072.0, 91.0, 5.0, 2.4, 65.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-027":
        # Cycle 3: dedicated hero close-ups for dark-basalt St. Familia & Pauluskirche,
        # unified Alte Hauptpost, cantilevered Sparkassen complex, Staendeplatz & Karthaeuserstrasse stops.
        if int(cycle) >= 3:
            extra_diags = [
                ("diag_st_familia", 5882.0, -7162.0, 146.0, 10.0, 2.4, 66.0),
                ("diag_alte_hauptpost", 5852.0, -6940.0, 11.3, 12.0, 2.4, 66.0),
                ("diag_pauluskirche", 5724.0, -7056.0, 277.5, 12.0, 2.4, 66.0),
                ("diag_sparkassen", 5966.0, -7152.0, 25.4, 14.0, 2.4, 68.0),
                ("diag_staendeplatz", 6009.0, -6908.0, 146.0, 3.0, 2.4, 68.0),
                ("diag_karthaeuserstrasse_stop", 5772.0, -6938.0, 265.8, 1.0, 2.4, 68.0),
            ]
            if int(cycle) >= 4:
                extra_diags += [
                    ("diag_facade_windows", 5691.8, -6949.0, 0.0, 15.0, 2.3, 64.0),
                    ("diag_tram_catenary", 5731.7, -6942.9, 100.7, 3.0, 2.4, 68.0),
                    ("diag_platform_detail", 6002.0, -6896.0, 119.4, 3.0, 2.4, 66.0),
                    ("diag_arkaden_streetlife", 5934.0, -7162.0, 57.2, 6.0, 2.4, 68.0),
                ]
            if int(cycle) >= 5:
                extra_diags += [
                    ("diag_ad_column_racks", 5750.8, -6946.6, 66.0, 4.0, 2.2, 62.0),
                    ("diag_blind_facade", 5691.8, -6953.0, 16.0, 17.0, 2.3, 58.0),
                    ("diag_bike_racks", 5771.8, -6942.8, 45.0, -6.0, 2.0, 60.0),
                ]
            if int(cycle) >= 6:
                extra_diags += [
                    ("diag_ad_drum_close", 5752.8, -6947.5, 66.0, 5.0, 2.1, 55.0),
                    ("diag_n3_rack2", 5886.5, -6958.0, 225.0, -6.0, 2.0, 60.0),
                ]
            if int(cycle) >= 7:
                extra_diags += [
                    ("diag_catenary_portal", 6000.0, -6903.0, 279.0, 9.0, 7.5, 70.0),
                    ("diag_tower_crown", 6008.0, -7138.0, 50.0, 32.0, 2.4, 72.0),
                ]
            if int(cycle) >= 9:
                # Cycle 9: street-level close-up of deepened portal gantry girder & mitered ad-drum ribs
                extra_diags += [
                    ("diag_gantry_close", 5812.5, -6930.5, 67.3, 14.0, 2.4, 66.0),
                ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-011":
        # Cycle 6: dedicated close-up diagnostics proving moored MVZ MS Fulda barge flush against
        # north harbor quay wall + gangway/mooring/nameplates, rebuilt sandstone Unterneustaedter Kirche
        # East gable oculus & railed curved wall, 3D shop lightbox frames, and double-tier park rims.
        if int(cycle) >= 6:
            extra_diags = [
                ("diag_hafen_barge_close", 7769.0, -7070.0, 332.0, -8.0, 2.4, 68.0),
                ("diag_hafen_barge_west", 7755.5, -7069.8, 58.0, -7.0, 2.4, 68.0),
                ("diag_kirche_east_close", 7665.5, -6951.5, 303.8, 8.0, 2.5, 66.0),
                ("diag_shop_lightbox_close", 7414.8, -6931.8, 23.1, 4.0, 2.4, 68.0),
                ("diag_park_rim_close", 7545.0, -7131.5, 269.0, -6.0, 2.5, 66.0),
            ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-039":
        # Cycle 4: dedicated close-up diagnostics for Gartnerplatzbruecke (steel-tube truss over Fulda),
        # Bootshaus Ruderverein river facade/quay/jetty, Parkwaechterhaus garden gate/fence, Cafe Siebenbergen
        # terrace, Auespeisung canal towpath, Heckerswiesen commercial storefront, junction refuge markings,
        # Ruderverein Friedrichsgymnasium boat dock and lakeside reed fringes.
        if int(cycle) >= 4:
            extra_diags = [
                ("diag_gartnerplatz_truss_01", 6470.0, -4840.0, 109.2, 4.0, 4.0, 62.0),
                ("diag_gartnerplatz_truss_02", 6594.0, -4741.0, 328.3, -2.0, 4.5, 62.0),
                ("diag_gartnerplatz_truss_03", 6445.0, -4795.0, 80.8, -4.0, 9.0, 65.0),
                ("diag_bootshaus_river_01", 6212.0, -4682.0, 299.3, 2.0, 3.2, 62.0),
                ("diag_bootshaus_river_02", 6235.0, -4748.0, 240.5, 1.0, 3.6, 62.0),
                ("diag_bootshaus_river_03", 6218.0, -4672.0, 305.2, 1.0, 3.0, 64.0),
                ("diag_parkwaechter_gate_01", 6092.0, -4689.5, 267.3, 7.0, 3.0, 64.0),
                ("diag_parkwaechter_garden_02", 6118.0, -4720.0, 228.6, 2.0, 4.5, 64.0),
                ("diag_siebenbergen_terrace_01", 6079.0, -4724.5, 207.5, 0.0, 2.4, 68.0),
                ("diag_canal_towpath_01", 6050.0, -4750.5, 214.9, -2.0, 2.8, 66.0),
                ("diag_comm_discountreifen_01", 5556.0, -4636.0, 247.2, 5.0, 2.6, 66.0),
                ("diag_junction_refuge_01", 6003.5, -4552.0, 114.7, -12.8, 2.3, 58.0),
                ("diag_junction_refuge_02", 5984.5, -4530.0, 24.4, -7.0, 2.3, 58.0),
                ("diag_rv_fg_dock_01", 6058.0, -4436.0, 306.0, 2.0, 3.2, 64.0),
                ("diag_aue_reeds_01", 6298.0, -4800.0, 206.6, -4.0, 3.4, 64.0),
            ]
            if int(cycle) >= 5:
                # Cycle 5: taller reed fringe, re-aimed café terrace, wide aerial junction refuge paving/kerb,
                # water-focused Sierra Water views (Fulda + Aueteich + Gärtnerplatz), south car lot,
                # dusk-lighting checks (hour 20.65) at Damaschkebrücke / Bootshaus / Siebenbergen / Gärtnerplatz.
                extra_diags += [
                    ("diag_aue_reeds_02", 6270.0, -4790.0, 97.1, -8.2, 2.6, 64.0),
                    ("diag_siebenbergen_terrace_02", 6086.5, -4708.0, 308.3, -7.2, 2.2, 68.0),
                    ("diag_junction_refuge_03", 6000.0, -4522.0, 7.8, -24.3, 10.0, 66.0),
                    ("diag_water_fulda_01", 6152.0, -4570.0, 225.9, 0.5, 2.6, 64.0),
                    ("diag_water_aueteich_01", 6220.0, -4750.0, 95.1, -0.5, 2.8, 66.0),
                    ("diag_water_gartner_01", 6525.0, -4850.0, 144.5, 1.1, 2.6, 64.0),
                    ("diag_south_parking_01", 5776.0, -4790.0, 319.7, -5.3, 2.6, 64.0),
                ]
            if int(cycle) >= 6:
                # Cycle 6: Gartnerplatz pier dark cap + cutwater + plaque close-ups, west rear service-wall shots,
                # close-up slender reed blade cards, and a 3rd café terrace angle verifying zero parasol/blade overlap.
                extra_diags += [
                    ("diag_gartner_pier_01", 6550.1, -4836.1, 180.0, 0.4, 2.4, 60.0),
                    ("diag_gartner_pier_02", 6550.1, -4836.1, 177.3, 1.5, 2.4, 28.0),
                    ("diag_gartner_plaque_01", 6600.0, -4738.0, 327.4, -0.5, 2.4, 58.0),
                    ("diag_west_service_01", 5461.9, -4718.8, 140.4, 2.0, 2.2, 62.0),
                    ("diag_west_service_02", 5447.38, -4457.18, 117.3, 2.0, 2.2, 62.0),
                    ("diag_west_service_03", 5526.6, -4501.0, 331.1, 2.0, 2.2, 62.0),
                    ("diag_west_service_04", 5763.0, -4815.7, 239.3, 2.0, 2.2, 62.0),
                    ("diag_reeds_close_01", 6280.1, -4776.0, 135.0, -8.0, 1.8, 64.0),
                    ("diag_siebenbergen_terrace_03", 6090.0, -4705.0, 312.0, -6.0, 2.4, 64.0),
                ]
            if int(cycle) >= 7:
                # Cycle 7: tighter 2.5 m stele plaque close-up + approach framing, closer reed card detail,
                # extra café terrace angle, service-bay header sign/bay paint close-up, parked-car detail, and
                # dusk portal shots moved to real civil twilight (hour 19.88 -> sun elev -2.35 deg, warm horizon).
                extra_diags += [
                    ("diag_gartner_plaque_close_01", 6591.97, -4745.77, 20.0, -4.5, 1.55, 56.0),
                    ("diag_gartner_plaque_02", 6600.0, -4738.0, 327.4, 0.0, 2.2, 44.0),
                    ("diag_reeds_close_02", 6282.8, -4770.4, 120.0, -6.0, 1.55, 58.0),
                    ("diag_west_service_bay_01", 5544.5, -4514.3, 331.1, -4.0, 2.4, 58.0),
                    ("diag_cars_close_01", 5565.0, -4638.0, 106.0, -2.0, 1.6, 56.0),
                    ("diag_siebenbergen_terrace_04", 6093.5, -4722.5, 305.0, -3.0, 2.3, 64.0),
                ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })
            if int(cycle) >= 5:
                # Cycle 7: moved from 20.65 (sun -7.15 deg, near-black) to 19.88 (sun -2.35 deg, golden civil
                # twilight band on NW horizon + nightFactor ~0.84 so emissive lamp lenses glow while scene reads).
                # Cycle 8: earlier 19.50 h (sun +0.37 deg on horizon, warm golden-purple sky, nightFactor ~0.52)
                _dh8 = 19.50 if int(cycle) >= 8 else 19.88
                dusk_diags = [
                    ("diag_dusk_damaschkebruecke_01", 5990.0, -4514.0, 64.7, -0.2, 2.6, 66.0, _dh8),
                    ("diag_dusk_bootshaus_01", 6212.0, -4682.0, 296.6, 2.0, 3.2, 64.0, _dh8),
                    ("diag_dusk_siebenbergen_01", 6086.5, -4708.0, 308.3, -6.0, 2.4, 68.0, _dh8),
                    ("diag_dusk_gartnerplatz_01", 6470.0, -4840.0, 109.3, 0.1, 4.0, 64.0, _dh8),
                ]
                if int(cycle) >= 6:
                    # Cycle 6: close-up dusk lamp-pool portal shots aiming directly at the twin-arm Damaschkebrücke
                    # lantern head 14-24 m away (now emissive LampLensWarmDE) from bank + bridge-deck approaches.
                    if int(cycle) >= 7:
                        # Cycle 7: real civil twilight (19.88 h) framing the NW twin-arm bridge lantern heads
                        # 14-20 m ahead against the warm sunset horizon; eyes kept at pedestrian height.
                        dusk_diags += [
                            ("diag_dusk_portal_01", 6052.0, -4522.0, 312.0, 19.0, 2.4, 66.0, _dh8),
                            ("diag_dusk_portal_02", 6045.7, -4525.4, 294.0, 20.0, 2.4, 66.0, _dh8),
                            ("diag_dusk_portal_03", 6050.0, -4527.0, 297.2, 17.0, 2.4, 60.0, _dh8),
                        ]
                    else:
                        dusk_diags += [
                            ("diag_dusk_portal_01", 6031.4, -4545.1, 174.0, 21.0, 2.4, 66.0, 20.65),
                            ("diag_dusk_portal_02", 6045.7, -4525.4, 294.0, 23.6, 2.4, 66.0, 20.65),
                            ("diag_dusk_portal_03", 6008.0, -4539.0, 107.5, 8.3, 2.4, 66.0, 20.65),
                        ]
                for eid, ex, ez, ehdg, epitch, eeye, efov, ehour in dusk_diags:
                    cameras.append({
                        "id": eid,
                        "kind": "diagnostic_detail",
                        "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                        "x": round(ex, 2),
                        "z": round(ez, 2),
                        "eyeHeight": eeye,
                        "headingDeg": round(ehdg, 2),
                        "pitchDeg": epitch,
                        "vfovDeg": efov,
                        "width": 1280,
                        "height": 800,
                        "hour": ehour,
                    })
            if int(cycle) >= 8:
                # Cycle 8: dedicated 4.6 m river-level camera directly facing the +n (SE stream) central-pier
                # plaque of Gärtnerplatzbrücke. Uses absolute world Y (140.70 m) via "y" with NO eyeHeight key
                # so the camera floats ~0.25 m above the plaque centre over the Fulda (not snapped to bank ground).
                # Plaque face centre = (6551.21, 140.45, -4812.75), outward normal +n = (0.8506, -0.5258).
                cameras.append({
                    "id": "diag_gartner_pier_plaque_01",
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, "diag_gartner_pier_plaque_01.jpg"),
                    "x": 6555.12,
                    "z": -4815.17,
                    "y": 140.70,
                    "headingDeg": 238.28,
                    "pitchDeg": -3.1,
                    "vfovDeg": 28.0,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-031":
        # Cycle 6: dedicated Lidl/Aral/Starke/Autohaus/Kirche detail diagnostics + paved lot,
        # shop/awnings/framed corner, Starke yard fence and dock placard close-ups.
        extra_diags = [
            ("diag_lidl_forecourt_01", 3910.0, -6290.5, 177.17, -3.0, 3.2, 64.0),
            ("diag_lidl_roof_01", 3956.0, -6252.0, 255.0, -20.0, 22.0, 68.0),
            ("diag_lidl_forecourt_02", 3938.0, -6250.0, 286.0, -4.0, 3.0, 66.0),
            ("diag_lidl_lot_01", 3941.5, -6216.0, 16.4, -5.0, 3.6, 68.0),
            ("diag_lidl_dock_close", 3940.4, -6246.95, 300.09, 3.2, 2.5, 60.0),
            ("diag_autohaus_forecourt_01", 3810.0, -6238.0, 183.47, -3.0, 3.2, 64.0),
            ("diag_autohaus_forecourt_02", 3836.0, -6210.0, 258.23, -3.0, 3.0, 64.0),
            ("diag_aral_forecourt_01", 4202.0, -6356.0, 182.86, -2.0, 3.2, 64.0),
            ("diag_aral_forecourt_02", 4180.5, -6318.5, 147.4, -2.5, 3.0, 66.0),
            ("diag_aral_pumps_close", 4179.5, -6316.5, 134.28, -5.8, 2.2, 62.0),
            ("diag_starke_yard_01", 4214.0, -6236.0, 270.0, -3.0, 3.0, 64.0),
            ("diag_starke_dock_close", 4179.0, -6219.5, 51.69, -2.4, 2.4, 60.0),
            ("diag_streetside_shops_01", 3910.0, -5880.5, 87.0, -1.0, 2.4, 66.0),
            ("diag_car_close_01", 3906.2, -6281.2, 185.37, -3.8, 1.6, 56.0),
            ("diag_kirche_hero_01", 3508.0, -6398.0, 155.22, 8.0, 2.4, 66.0),
            ("diag_kirche_hero_02", 3546.0, -6340.0, 315.0, 6.0, 2.4, 66.0),
            ("diag_kirche_churchyard_01", 3505.0, -6343.0, 37.87, -1.0, 2.2, 68.0),
            ("diag_signal_junction_01", 4088.0, -6300.0, 167.47, 4.0, 2.2, 68.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-042":
        # Cycle 6: dedicated close-ups for Bergshaeuser Str. Fachwerk farmstead + sandstone wall/gate,
        # Wahlebach timber footbridge (stone pads, bench, signpost), Offene Schule covered bike shed,
        # plus retail parking lots (REWE / Penny / Netto).
        if int(cycle) >= 6:
            extra_diags = [
                ("diag_c6_bergshaeuser_fachwerk", 7803.0, -4171.5, 122.0, 4.0, 2.2, 68.0),
                ("diag_c6_bergshaeuser_street", 7800.5, -4171.5, 102.0, 2.0, 2.2, 65.0),
                ("diag_c6_wahlebach_bridge", 7640.0, -4308.0, 0.0, -5.0, 2.5, 70.0),
                ("diag_c6_school_bikeshed", 9027.5, -4140.0, 133.0, -2.0, 2.0, 66.0),
                ("diag_c6_retail_parking", 8818.0, -3952.0, 190.0, -8.0, 8.0, 66.0),
            ]
            if int(cycle) >= 7:
                extra_diags += [
                    ("diag_c7_bergshaeuser_fachwerk", 7814.0, -4171.3, 124.0, 3.5, 2.0, 66.0),
                    ("diag_c7_bergshaeuser_village", 7798.5, -4172.5, 96.0, 2.0, 1.9, 64.0),
                    ("diag_c7_wahlebach_bridge", 7640.5, -4309.0, 4.0, -5.0, 2.4, 68.0),
                    ("diag_c7_school_bikeshed", 9034.0, -4139.0, 180.0, 1.5, 1.9, 66.0),
                    ("diag_c7_retail_parking", 8815.0, -3952.0, 192.0, -9.0, 8.0, 66.0),
                ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-065":
        # Cycle 3: dedicated close-up hero + corridor cameras (true recessed windows,
        # continuous hillside curbs, striped zebra crossings, campus facade rhythm).
        extra_diags = [
            ("diag_svlfg_campus", 1882.3, -7249.3, 106.3, 9.0, 2.4, 64.0),
            ("diag_svlfg_atrium", 1876.0, -7238.0, 79.6, 7.0, 2.4, 66.0),
            ("diag_svlfg_haupt", 1940.0, -7168.0, 40.9, 8.0, 2.4, 64.0),
            ("diag_weissenstein70", 1930.0, -7130.0, 55.8, 12.0, 2.4, 64.0),
            ("diag_stamm_wilhelm", 2045.0, -7255.0, 228.6, 6.0, 2.4, 62.0),
            ("diag_katharinenhaus", 2332.0, -8020.0, 161.0, 16.0, 2.4, 68.0),
            ("diag_katharinenhaus_east", 2378.0, -8008.0, 235.4, 16.0, 2.4, 68.0),
            ("diag_katharinenhaus_sw", 2329.44, -7994.43, 127.9, 6.0, 2.0, 64.0),
            ("diag_herkulesblick", 2171.0, -7509.0, 173.1, 7.0, 2.4, 64.0),
            ("diag_herkulesblick_road", 2172.0, -7524.0, 177.5, 3.0, 2.4, 64.0),
            ("diag_gartenbetriebshof", 1578.0, -7232.0, 305.0, 7.0, 2.4, 64.0),
            ("diag_eiscafe", 1534.0, -7130.0, 292.7, 3.0, 2.4, 62.0),
            ("diag_curb_ochsenallee", 1885.0, -7955.0, 111.8, -4.0, 2.4, 64.0),
            ("diag_curb_schanzenstrasse", 2075.0, -8058.5, 101.3, -4.0, 2.4, 64.0),
            ("diag_curb_stahlbergstrasse", 2296.8, -8149.0, 307.0, -3.0, 2.4, 64.0),
            ("diag_zebra_prinzenquelle", 1985.0, -8070.5, 281.2, -9.0, 2.6, 62.0),
            ("diag_zebra_herkulesblick", 2160.0, -7516.5, 92.4, -9.0, 2.6, 62.0),
            ("diag_zebra_stahlberg", 2287.0, -8045.0, 192.2, -9.0, 2.6, 62.0),
            ("diag_zebra_hessenschanze", 1660.0, -8128.0, 90.7, -9.0, 2.6, 62.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-079":
        # Cycle 5: dedicated hero close-up views verifying:
        #  (a) Fulda riverside promenade retaining wall on true dry bank, balusters, bench + live Sierra Water
        #  (b) Alexander-Schmorell-Schule relocated sports court, hoops, curved path, courtyard & wings
        #  (c) NVV glass shelter open-front orientation + H-stop pylon close-up
        extra_diags = [
            ("diag_fulda_promenade", 9806.0, -8464.0, 57.8, -4.0, 1.9, 68.0),
            ("diag_school_courtyard", 9336.61, -9019.23, 349.5, -1.5, 1.9, 74.0),
            ("diag_nvv_shelter", 9710.89, -8420.39, 160.0, 0.5, 1.75, 74.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    # Cycle 6: KS-082 dedicated GVZ/POCO/Hornbach/IKEA/medium-hall diagnostic cameras
    if sid == "KS-082" and int(cycle) >= 6:
        extra_diags = [
            ("diag_gvz_yard_elev", 8350.0, -3200.0, 24.0, 337.38, -9.8, 68.0),
            ("diag_gvz_rig_close", 8315.0, -3252.0, 2.6, 63.43, 1.0, 62.0),
            ("diag_gvz_dock_apron", 8405.0, -3085.0, 2.4, 112.07, 2.0, 66.0),
            ("diag_se_autohof_rigs", 8920.0, -3405.0, 2.4, 353.48, 1.0, 64.0),
            ("diag_poco_entrance_blades", 9017.1, -3002.9, 2.4, 249.44, 4.0, 66.0),
            ("diag_hornbach_entrance_blades", 8814.8, -3107.0, 2.4, 64.04, 4.0, 66.0),
            ("diag_ikea_ev_island", 8606.0, -2754.0, 2.4, 164.36, -1.0, 66.0),
            ("diag_medium_hall_aXO8", 9066.0, -3360.0, 2.4, 6.0, 6.0, 66.0),
        ]
        for eid, ex, ez, eeye, ehdg, epitch, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    # Cycle 13: KS-082 dedicated roof-board, shelter light-box and IKEA entrance views
    if sid == "KS-082" and int(cycle) >= 13:
        extra_diags2 = [
            ("diag_roof_brand_board", 8700.0, -2292.0, 9.6, 98.52, 13.4, 62.0),
            ("diag_shelter_lightbox", 8900.0, -3062.0, 2.4, 232.4, 1.0, 66.0),
            ("diag_ikea_entrance_lobby", 8619.8, -2925.7, 2.4, 138.36, 4.0, 66.0),
        ]
        for eid, ex, ez, eeye, ehdg, epitch, efov in extra_diags2:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    # Cycle 5+: KS-043 dedicated hero church + foreground Leipziger Strasse close-ups
    if sid == "KS-043" and int(cycle) >= 5:
        extra_diags = [
            ("diag_marienkirche_hero", 8784.0, -6005.0, 97.1, 9.0, 2.4, 64.0),
            ("diag_marienkirche_tower", 8789.0, -6022.0, 43.0, 16.0, 2.4, 58.0),
            ("diag_kunigundis_hero", 8562.0, -6173.0, 199.7, 8.0, 2.4, 62.0),
            ("diag_kunigundis_nave", 8572.0, -6180.0, 209.7, 7.0, 2.4, 62.0),
            ("diag_salzmann_fabrik", 8495.0, -6255.0, 19.7, 14.0, 2.4, 62.0),
            ("diag_leipziger_facades", 8574.0, -6042.0, 28.7, 2.0, 2.4, 66.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": round(epitch, 2),
                "vfovDeg": round(efov, 2),
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-034":
        # Cycle 8: dedicated street-level close-up diagnostic cameras proving:
        #  - coach staging lot (2 sculpted coaches, yellow bay frames, BUS stencil, REISEBUS idling sign, blue P totem)
        #  - Damaschke / Haydn curbside parked cars & curb stubs
        #  - Eissporthalle annex roof skylights/vents, HVAC box & exposed SW loading-dock doors
        #  - Vorplatz C/D crisp DFI LED platform indicator, anthracite curb bollards & tactile connector pads
        #  - Auepark east promenade e-bike rental dock, locked bikes/scooter & trail furniture
        extra_diags = [
            ("diag_c8_coach_lot_close", 5806.0, -5018.5, 75.2, -1.0, 2.5, 84.0),
            ("diag_c8_damaschke_bays", 5762.0, -5374.0, 293.8, -2.5, 2.4, 64.0),
            ("diag_c8_eiss_annex_roof", 5706.0, -5142.0, 214.2, -8.0, 20.0, 64.0),
            ("diag_c8_vorplatz_led", 5644.2, -5215.8, 161.0, -1.0, 2.4, 64.0),
            ("diag_c8_auepark_ebike", 5895.5, -5095.5, 44.1, -1.5, 2.4, 68.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    elif sid == "KS-003":
        # Cycle 6: widen the ultra-narrow 6.5 deg tele SV shots of the arch hall (commons_08/10) to 16 deg
        # so the real hall context (timber vault, platforms, trains) is visible instead of a 1/10 sliver.
        if int(cycle) >= 6:
            for _c in cameras:
                if _c.get("id") in ("sv_commons_08", "sv_commons_10") and float(_c.get("vfovDeg", 0)) < 12.0:
                    _c["vfovDeg"] = 16.0
        # Cycle 4: hero/plaza, vault PBR, RegioTram UV sign and DB BR642 Desiro close-ups
        if int(cycle) >= 4:
            extra_diags = [
                ("diag_bahnhofsplatz_hero", 6228.0, -7288.0, 284.4, 12.0, 2.4, 60.0),
                ("diag_vault_pbr_01", 5995.7, -7371.4, 279.0, 8.0, 2.4, 68.0),
                ("diag_regiotram_sign_01", 5989.4, -7371.2, 196.6, 0.0, 2.6, 46.0),
                ("diag_br642_01", 5983.6, -7378.2, 314.5, 3.0, 2.4, 55.0),
                ("diag_br642_side_01", 5996.4, -7373.8, 293.4, 1.0, 2.4, 62.0),
            ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-006":
        # Cycle 3: dedicated hero close-up cameras + 1:1 hero comparison cameras for KS-006
        extra_diags = [
            ("diag_fridericianum_hero", 6662.35, -6737.68, 358.3, 4.0, 2.0, 46.4),
            ("diag_fridericianum_close", 6650.0, -6764.0, 14.0, 12.0, 2.2, 55.0),
            ("diag_zwehrenturm_hero", 6728.0, -6764.0, 18.0, 16.0, 2.2, 55.0),
            ("diag_staatstheater_foyer", 6752.0, -6768.0, 160.0, 12.0, 2.2, 64.0),
            ("diag_staatstheater_fins", 6756.0, -6771.0, 162.4, 10.0, 2.2, 55.0),
            ("diag_staatstheater_podium", 6778.0, -6792.0, 152.0, 6.0, 2.2, 58.0),
            ("diag_documentahalle_arc", 6772.0, -6700.0, 150.0, 10.0, 2.2, 62.0),
            ("diag_documentahalle_glass", 6788.0, -6698.0, 158.0, 12.0, 2.2, 52.0),
            ("diag_documentahalle_monitor", 6775.0, -6712.0, 150.6, 18.0, 2.2, 46.0),
            ("diag_ottoneum_portico", 6742.0, -6804.0, 112.0, 8.0, 2.2, 62.0),
            ("diag_friedrichsplatz_panorama", 6712.0, -6746.0, 55.0, 10.0, 2.2, 58.0),
            ("diag_aok_hero", 6674.0, -6554.0, 316.5, 14.0, 2.0, 52.0),
            ("diag_aok_entrance", 6657.0, -6574.0, 315.8, 4.0, 2.0, 34.0),
            ("diag_aok_close", 6668.0, -6562.0, 316.0, 13.0, 2.0, 44.0),
            ("diag_aok_plaza", 6658.0, -6658.0, 225.8, 16.0, 2.0, 58.0),
            ("diag_stelisabeth_hero", 6655.0, -6662.0, 246.7, 16.0, 2.0, 50.0),
            ("diag_stelisabeth_tower", 6646.0, -6660.0, 237.3, 30.0, 2.0, 34.0),
        ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            ekw = {"width": 1280, "height": 720} if eid == "diag_fridericianum_hero" else {}
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": ekw.get("width", 1280),
                "height": ekw.get("height", 800),
                "hour": 11.5,
            })
        # Dedicated 1:1 hero comparison cameras paired against matching real street photos
        hero_pairs = [
            ("hero_fridericianum_06", 6662.35, -6737.68, 358.3, 4.0, 2.0, 46.4, "street_refs/commons_06.jpg",
             "Fridericianum + Zwehrenturm front (hero match to asv2022-02 img25)"),
            ("hero_ottoneum_03", 6710.75, -6738.01, 52.5, 8.0, 2.0, 55.0, "street_refs/commons_03.jpg",
             "Ottoneum NW gable portico (hero match to Naturkundemuseum photo)"),
            ("hero_zwehrenturm_02", 6712.89, -6707.13, 347.0, 7.0, 2.0, 30.5, "street_refs/commons_02.jpg",
             "Fridericianum & Zwehrenturm from north (hero match)"),
            ("hero_aok_05", 6730.44, -6734.93, 216.9, 9.0, 2.0, 55.0, "street_refs/commons_05.jpg",
             "AOK Kassel & St. Elisabeth tower across Friedrichsplatz (hero match to commons_05)"),
            ("hero_stelisabeth_09", 6714.47, -6759.66, 291.0, 3.0, 2.0, 55.0, "street_refs/commons_09.jpg",
             "St. Elisabeth Kirche & bell tower from Friedrichsplatz (hero match to commons_09)"),
        ]
        for hid, hx, hz, hhdg, hpitch, heye, hfov, rel_ref, hlabel in hero_pairs:
            ref_abs = os.path.join(refs_base, rel_ref)
            cameras.append({
                "id": hid,
                "kind": "street_view_match",
                "out": os.path.join(cycle_dir, f"sv_{hid}.jpg"),
                "x": round(hx, 2),
                "z": round(hz, 2),
                "eyeHeight": heye,
                "headingDeg": round(hhdg, 2),
                "pitchDeg": hpitch,
                "vfovDeg": hfov,
                "width": 1280,
                "height": 720 if "fridericianum" in hid else 800,
                "hour": 11.5,
                "ref_img": ref_abs,
                "label": hlabel,
            })

    elif sid == "KS-025":
        # Cycle 4: hero & campus diagnostics (Hauptpost portal/bridges/NW, Bibliothek + reading pavilion,
        # Giesshaus, Hollaendischer Platz hub, CC terrace, Mensa ramp, campus promenade, east terraces)
        if int(cycle) >= 4:
            extra_diags = [
                ("diag_hauptpost_portal", 6926.0, -7616.0, 202.6, 10.0, 2.8, 66.0),
                ("diag_hauptpost_bridge", 6791.0, -7580.6, 113.2, 9.0, 2.6, 66.0),
                ("diag_hauptpost_nw", 6838.0, -7520.0, 41.0, 10.0, 2.8, 66.0),
                ("diag_bibliothek", 7194.0, -7650.0, 12.4, 8.0, 2.6, 66.0),
                ("diag_bibliothek_pavilion", 7152.0, -7724.0, 72.8, 4.0, 2.4, 66.0),
                ("diag_giesshaus", 7328.0, -7604.0, 84.6, 8.0, 2.4, 66.0),
                ("diag_hopla_hub", 6986.0, -7618.0, 200.0, 0.0, 2.6, 68.0),
                ("diag_hopla_hub_n", 6954.0, -7574.0, 47.5, 0.0, 2.6, 68.0),
                ("diag_tram_platform", 6952.0, -7580.0, 57.3, -1.0, 2.4, 66.0),
                ("diag_cc_terrace", 7102.0, -7894.0, 108.4, 0.0, 2.6, 68.0),
                ("diag_mensa_ramp", 7310.0, -7840.0, 39.3, 0.0, 2.6, 68.0),
                ("diag_campus_promenade", 7106.0, -7688.0, 49.9, 0.0, 2.6, 68.0),
                ("diag_east_terrace", 7314.0, -7866.0, 59.0, 0.0, 2.6, 68.0),
                ("diag_east_slope", 7420.0, -7698.0, 323.7, 0.0, 2.6, 68.0),
            ]
            if int(cycle) >= 5:
                extra_diags = extra_diags + [
                    ("diag_promenade_strip", 7290.0, -7944.2, 268.8, -2.0, 2.4, 68.0),
                    ("diag_parking_bay", 7090.0, -7538.0, 236.3, 4.0, 2.4, 68.0),
                    ("diag_seam_heinrich", 6922.0, -7848.7, 268.0, 0.0, 2.4, 68.0),
                ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-092":
        # Cycle 3: close-up diagnostics for Daspel/Ahnatal hero landmarks & Cycle-2/3 upgrades:
        # Grimm-Huette, Roter Pfahl / Nekropole trailhead, Pflegeheim portico, Blindenwanderweg bridge,
        # RM zebra crossing on Rasenallee, Buchenweg residential frontage, Erlenloch board, Geilebach riffles.
        if int(cycle) >= 3:
            extra_diags = [
                ("diag_grimm_huette_01", 213.5, -10222.0, 317.6, 4.0, 2.4, 62.0),
                ("diag_grimm_huette_02", 204.0, -10213.0, 328.6, 5.0, 2.4, 62.0),
                ("diag_roter_pfahl_01", 576.5, -9438.5, 147.9, 3.0, 2.4, 62.0),
                ("diag_nekropole_board_01", 553.0, -9462.0, 142.6, 2.0, 2.4, 64.0),
                ("diag_pflegeheim_portal_01", 1187.5, -9554.0, 180.0, 5.0, 2.4, 62.0),
                ("diag_bridge_geilebach_01", 442.5, -9756.0, 211.2, -3.0, 2.4, 62.0),
                ("diag_zebra_rasenallee_01", 919.9, -9405.0, 180.0, -6.0, 2.4, 65.0),
                ("diag_buchenweg_01", 775.5, -9530.0, 176.7, -1.0, 2.4, 65.0),
                ("diag_erlenloch_board_01", 172.0, -10462.0, 222.2, 2.0, 2.4, 64.0),
                ("diag_stream_mid_01", 526.0, -9746.0, 294.0, -5.0,2.4, 64.0),
            ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-051":
        # Cycle 9: dedicated close-ups of west_n / kron_e mixed-use shop bands (poster backdrops,
        # awnings, fascia bands) plus a hub boundary anchor pole (mast cap + insulators + clamp).
        if int(cycle) >= 9:
            extra_diags = [
                ("diag_shopband_westn_01", 2434.0, -1904.0, 173.3, 6.0, 2.4, 62.0),
                ("diag_shopband_westn_02", 2422.0, -1906.0, 134.4, 6.0, 2.4, 62.0),
                ("diag_shopband_krone_01", 2859.0, -2010.5, 173.2, 6.0, 2.4, 62.0),
                ("diag_shopband_krone_02", 2860.0, -1804.0, 0.0, 6.0, 2.4, 62.0),
                ("diag_hub_anchor_pole_01", 2860.0, -2288.0, 47.4, 8.0, 2.4, 58.0),
            ]
            if int(cycle) >= 10:
                extra_diags = extra_diags + [
                    ("diag_poster_kiosk_01", 2336.5, -1910.5, 2.0, 6.0, 2.2, 60.0),
                    ("diag_poster_kiosk_02", 2315.5, -1745.0, 6.0, 6.0, 2.2, 60.0),
                    ("diag_car_profile_01", 2164.0, -1813.0, 180.0, 2.0, 1.6, 50.0),
                ]
            if int(cycle) >= 11:
                extra_diags = extra_diags + [
                    ("diag_locker_bank_01", 2817.0, -1861.0, 78.0, 3.0, 2.2, 60.0),
                ]
            if int(cycle) >= 18:
                # Cycle 18: dedicated views for bespoke churches, commercial rooftops and mosque facade
                # Cycle 19: re-aimed nikolaus_apse (east apse), stephanus_portal (25 m back) & roof_rewe (clear of house)
                extra_diags = extra_diags + [
                    ("diag_nikolaus_apse_01", 2800.0, -2319.8, 285.0, 8.0, 3.0, 62.0),
                    ("diag_nikolaus_south_01", 2766.0, -2352.0, 197.4, 10.0, 3.0, 62.0),
                    ("diag_stephanus_portal_01", 2505.0, -1886.5, 105.1, 10.0, 3.0, 62.0),
                    ("diag_stephanus_turret_01", 2514.0, -1896.0, 139.4, 10.0, 3.0, 62.0),
                    ("diag_roof_rewe_01", 2758.0, -2384.0, 75.5, -16.0, 26.0, 64.0),
                    ("diag_roof_tp_01", 2472.0, -2388.0, 39.3, -14.0, 17.0, 64.0),
                    ("diag_mosque_south_01", 2630.0, -2432.0, 0.0, 10.0, 3.0, 62.0),
                ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    elif sid == "KS-032":
        # Cycle 9: permanent street-level diagnostic camera at Glashaus Speck storefront
        # (Tischbeinstraße south facade, green fascia/valance, awning arms, planter troughs & box, totem).
        if int(cycle) >= 9:
            extra_diags = [
                ("diag_glashaus_speck_forecourt", 4751.3, -6317.6, 147.4, 4.0, 2.3, 62.0),
            ]
            if int(cycle) >= 10:
                # Cycle 10: dedicated framing of SW/NW DeepLite Main-Face conversions and both
                # hero churches (Adventsgemeinde east gable/coping/benches, St. Michael forecourt).
                extra_diags = extra_diags + [
                    ("diag_adventsgemeinde_east", 4677.8, -6266.2, 252.9, 4.0, 2.4, 62.0),
                    ("diag_st_michael_forecourt", 4756.2, -5857.2, 321.5, 4.0, 2.4, 62.0),
                    ("diag_deeplite_sw_main", 4464.9, -6203.7, 170.8, 3.0, 2.2, 60.0),
                    ("diag_deeplite_nw_main", 4641.2, -6050.1, 87.7, 3.0, 2.2, 60.0),
                ]
            if int(cycle) >= 12:
                extra_diags = extra_diags + [
                    ("diag_hospitals_forecourt", 4857.0, -5961.5, 51.3, 4.0, 2.4, 62.0),
                    ("diag_deeplite_sw_main2", 4538.5, -6239.0, 90.0, 3.0, 2.2, 60.0),
                    ("diag_deeplite_nw_main2", 4515.0, -5928.0, 308.5, 3.0, 2.2, 60.0),
                ]
            if int(cycle) >= 14:
                extra_diags = extra_diags + [
                    ("diag_heinrich_heine_ne", 4856.0, -6019.5, 81.2, 2.0, 2.4, 62.0),
                    ("diag_nw_roof_caps", 4494.0, -6030.0, 20.0, 12.0, 5.5, 62.0),
                ]
            for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
                cameras.append({
                    "id": eid,
                    "kind": "diagnostic_detail",
                    "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                    "x": round(ex, 2),
                    "z": round(ez, 2),
                    "eyeHeight": eeye,
                    "headingDeg": round(ehdg, 2),
                    "pitchDeg": epitch,
                    "vfovDeg": efov,
                    "width": 1280,
                    "height": 800,
                    "hour": 11.5,
                })

    # Cycle 5: KS-046 dedicated close-ups verifying:
    #  (a) AVZ campus courtyards: border bands, compass-star central motifs, benches/planters/bikes/totems
    #  (b) Hub shelter integrated KVG lightbox header + enlarged 384x512 timetable vitrine
    #  (c) Junction: refuge islands on zebra crossings, mid-asphalt signal nodes, painted lane arrows
    #  (d) South-loop retaining/ramp granite curb on rail 637 & 866; uXoj stair-core overrun
    if sid == "KS-046" and int(cycle) >= 5:
        # Cycle 6: re-aimed hub SW refuge, AVZ III courtyard motif + meeting, arrow close-up
        extra_diags = [
            ("diag_campus_plaza_avz", 3345.0, -3255.0, 122.5, 2.0, 2.4, 66.0),
            ("diag_campus_avz3_court", 3333.0, -3438.5, 163.5, -6.0, 2.3, 68.0),
            ("diag_campus_avz_overview", 3389.0, -3308.0, 316.6, -22.0, 34.0, 62.0),
            ("diag_hub_shelter_timetable", 3136.8, -3109.2, 42.4, -2.0, 2.2, 62.0),
            ("diag_hub_signal_refuge", 3134.0, -3094.5, 323.4, -13.0, 2.5, 64.0),
            ("diag_hub_arrows_crossing", 3111.5, -3091.0, 148.4, -10.0, 2.6, 64.0),
            ("diag_south_loop_curb", 2940.0, -3402.0, 312.7, -6.0, 2.4, 66.0),
            ("diag_tower_uxoj", 3322.0, -3164.0, 95.9, 22.0, 2.4, 60.0),
            ("diag_schul_refuge_arrows", 3043.0, -3283.5, 320.7, -8.0, 2.6, 66.0),
        ]
        if int(cycle) >= 6:
            # Cycle 6: slim east-kerb ped-signal mast + south-loop stepped retaining wall close-up
            extra_diags = extra_diags + [
                ("diag_junction_east_mast", 3141.0, -3097.8, 148.5, -4.0, 2.2, 60.0),
                ("diag_south_loop_retaining", 2938.0, -3443.0, 267.3, -2.0, 2.7, 68.0),
            ]
        for eid, ex, ez, ehdg, epitch, eeye, efov in extra_diags:
            cameras.append({
                "id": eid,
                "kind": "diagnostic_detail",
                "out": os.path.join(cycle_dir, f"{eid}.jpg"),
                "x": round(ex, 2),
                "z": round(ez, 2),
                "eyeHeight": eeye,
                "headingDeg": round(ehdg, 2),
                "pitchDeg": epitch,
                "vfovDeg": efov,
                "width": 1280,
                "height": 800,
                "hour": 11.5,
            })

    # Emit companion comparison_pairs.json ready for make_comparison_sheet.py
    pairs_path = os.path.join(os.path.dirname(os.path.abspath(out_cameras_json)), f"comparison_pairs_cycle_{int(cycle):02d}.json")
    comp_pairs: list[dict[str, Any]] = []
    for c in cameras:
        if c.get("kind") == "street_view_match" and c.get("ref_img") and os.path.exists(c["ref_img"]):
            comp_pairs.append({
                "id": c["id"],
                "ref_img": c["ref_img"],
                "engine_img": c["out"],
                "label": c.get("label") or c["id"],
                "sector": sid,
                "cycle": int(cycle),
                "lat": c.get("lat"),
                "lon": c.get("lon"),
                "headingDeg": c.get("headingDeg"),
                "pitchDeg": c.get("pitchDeg"),
                "vfovDeg": c.get("vfovDeg"),
                "eyeHeight": c.get("eyeHeight"),
            })
    _atomic_write_json(pairs_path, comp_pairs, indent=2)

    payload = {
        "sector_id": sid,
        "cycle": int(cycle),
        "generated_at": _now_iso(),
        "render_dir": cycle_dir,
        "sv_count": sv_count,
        "diagnostic_count": len(cameras) - sv_count,
        "total_cameras": len(cameras),
        "refs_truth_path": truth_path,
        "comparison_pairs_path": pairs_path,
        "comparison_pairs_count": len(comp_pairs),
        "cameras": cameras,
        # Aliases for render_engine_qa compatibility
        "diagnostic_cameras": [c for c in cameras if str(c.get("id", "")).startswith("diag_")],
    }
    _atomic_write_json(out_cameras_json, payload, indent=2)
    return payload


# ==============================================================================
# Sector Board progress ledger (locked, atomic updates)
# ==============================================================================

def _default_board() -> dict[str, Any]:
    sectors: dict[str, Any] = {}
    for s in list_sectors():
        sid = s["id"]
        sectors[sid] = {
            "id": sid,
            "tier": int(s.get("tier", 3)),
            "district": s.get("district", ""),
            "name": s.get("name", ""),
            "cycle": 0,
            "target_cycles": int(s.get("target_cycles", TARGET_CYCLES_DEFAULT)),
            "score": 0.0,
            "status": "queued",
            "notes": "",
            "glbs": [],
            "latest_sheet": None,
            "updated_at": _now_iso(),
        }
    return {
        "version": "1.0.0",
        "project": "kassel_v400",
        "city": "Kassel",
        "target_cycles": TARGET_CYCLES_DEFAULT,
        "total_sectors": len(sectors),
        "updated_at": _now_iso(),
        "summary": {
            "total": len(sectors),
            "queued": len(sectors),
            "in_progress": 0,
            "qa": 0,
            "accepted": 0,
            "rejected": 0,
            "average_score": 0.0,
        },
        "sectors": sectors,
    }


def initialize_sector_board() -> dict[str, Any]:
    """Initialize SECTOR_BOARD.json with all 100 sectors if not present; returns board."""
    with open(BOARD_LOCK, "a+") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            if os.path.exists(SECTOR_BOARD_JSON):
                with open(SECTOR_BOARD_JSON, "r", encoding="utf-8") as f:
                    board = json.load(f)
            else:
                board = _default_board()
                _atomic_write_json(SECTOR_BOARD_JSON, board, indent=2)
            return board
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def update_sector_board(
    sector_id: str,
    cycle: int,
    score: float,
    status: str,
    notes: str = "",
    glbs: list[str] | None = None,
    latest_sheet: str | None = None,
) -> dict[str, Any]:
    """Acquire flock /tmp/drivesim_kassel_board.lock and atomically update SECTOR_BOARD.json."""
    sec = load_sector(sector_id)
    sid = sec["id"]
    with open(BOARD_LOCK, "a+") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            if os.path.exists(SECTOR_BOARD_JSON):
                with open(SECTOR_BOARD_JSON, "r", encoding="utf-8") as f:
                    board = json.load(f)
            else:
                board = _default_board()
            sectors = board.setdefault("sectors", {})
            if sid not in sectors:
                sectors[sid] = {
                    "id": sid,
                    "tier": int(sec.get("tier", 3)),
                    "district": sec.get("district", ""),
                    "name": sec.get("name", ""),
                    "cycle": 0,
                    "target_cycles": int(sec.get("target_cycles", TARGET_CYCLES_DEFAULT)),
                    "score": 0.0,
                    "status": "queued",
                    "notes": "",
                    "glbs": [],
                    "latest_sheet": None,
                    "updated_at": _now_iso(),
                }
            rec = sectors[sid]
            rec["cycle"] = int(cycle)
            rec["score"] = round(float(score), 3)
            rec["status"] = str(status)
            rec["notes"] = str(notes)
            if glbs is not None:
                rec["glbs"] = [str(g) for g in glbs]
            if latest_sheet is not None:
                rec["latest_sheet"] = str(latest_sheet)
            rec["updated_at"] = _now_iso()
            rec["target_cycles"] = int(sec.get("target_cycles", rec.get("target_cycles", TARGET_CYCLES_DEFAULT)))

            # Recompute summary
            counts: dict[str, int] = {}
            scores: list[float] = []
            for r in sectors.values():
                st = str(r.get("status", "queued"))
                counts[st] = counts.get(st, 0) + 1
                try:
                    scores.append(float(r.get("score", 0.0) or 0.0))
                except (TypeError, ValueError):
                    pass
            summary = {
                "total": len(sectors),
                "queued": counts.get("queued", 0),
                "in_progress": counts.get("in_progress", 0) + counts.get("modeling", 0) + counts.get("rendering", 0),
                "qa": counts.get("qa", 0) + counts.get("qa_review", 0),
                "accepted": counts.get("accepted", 0) + counts.get("done", 0),
                "rejected": counts.get("rejected", 0) + counts.get("needs_fix", 0),
                "average_score": round(sum(scores) / max(1, len(scores)), 3),
            }
            # Preserve any custom status buckets too
            for k, v in counts.items():
                if k not in ("queued",):
                    summary[k] = v
            board["summary"] = summary
            board["updated_at"] = _now_iso()
            _atomic_write_json(SECTOR_BOARD_JSON, board, indent=2)
            return {"sector": sid, "record": rec, "summary": summary}
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


__all__ = [
    "BLEND_ROOT",
    "KASSEL_ROOT",
    "SECTORS_JSON",
    "SECTORS_DIR",
    "SECTOR_BOARD_JSON",
    "ASSETS_DIR",
    "LANDMARKS_DIR",
    "LANDMARKS_JSON",
    "RAMDISK_RENDERS_ROOT",
    "BAUNATAL_REDZONE_BBOX",
    "BAUNATAL_PREFIXES",
    "SACRED_THA_IDS",
    "list_sectors",
    "load_sector",
    "sector_dir",
    "sector_renders_dir",
    "extract_fsb_sector_data",
    "register_sector_entries",
    "build_sector_cameras",
    "update_sector_board",
    "initialize_sector_board",
]
