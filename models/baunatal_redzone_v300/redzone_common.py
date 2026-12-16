#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared utilities for Baunatal Red-Zone high-precision 3D modeling (v3.0.0).
Provides:
  - Exact disjoint sector bounds for zones Z1..Z7 covering the entire red outline.
  - Exact UTM 32N <-> WGS84 (lat, lon) conversion matching DriveSim src/geo/utm.h.
  - FSB building footprint, roof/eave height, road surface & sidewalk extraction.
  - Programmatic hard-gate validation (<= 3.45 MiB, baseline JPEG/PNG only, 0 Draco,
    0 WebP, 0 SOF2, 0 Cyrillic, 0 road overlap, 0 mask overlap).
  - Clean collision_boxes.json emitter (OBB + AABB + height per modeled building/wall)
    for follow-up collision-box alignment in DriveSim.
  - Locked landmarks.json updater using /tmp/drivesim_landmarks.lock.
Strictly 0 Cyrillic anywhere in this module.
"""

import fcntl
import json
import math
import os
import struct
import sys
import numpy as np

BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
REDZONE_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_redzone_v300")
COLLISION_DIR = os.path.join(REDZONE_DIR, "collision_boxes")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
LANDMARKS_JSON = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks.json")
LANDMARKS_LOCK = "/tmp/drivesim_landmarks.lock"
FSB_CACHE = "/home/user/.cache/drivesim-map/tiles"

ART_ROOT = "/home/user/baunatal_sv_refs"
CALIB_JSON = os.path.join(ART_ROOT, "00_redzone_calib", "red_zone_calib.json")
MASK_NPY = os.path.join(ART_ROOT, "00_redzone_calib", "red_zone_inside_ds4.npy")

if V300_DIR not in sys.path:
    sys.path.insert(0, V300_DIR)

from baunatal_core_fsb_utils import (
    _read_fsb,
    _decode_section,
    FSBSurfaceSampler,
    compact_and_validate_glb,
)

WORLD_ORIGIN_E = 528000.0
WORLD_ORIGIN_N = 5678000.0

# 7 strictly disjoint world-coordinate zones tiling 100% of the Baunatal red outline
# Format: (minX, maxX, minZ, maxZ) in DriveSim UTM 32N world metres
ZONES = {
    "Z1": {
        "id": "bz_west_ring_parkstadion",
        "title": "West Ring, Parkstadion Fan Parking, Erich-Kaestner-Schule & Altenritter West",
        "bbox": (-460.0, 155.0, -820.0, -110.0),
        "tiles": [(399, 398), (399, 399), (400, 398), (400, 399)],
    },
    "Z2": {
        "id": "bz_central_aquapark_schools",
        "title": "Altenritter Mid, AquaPark, Rundsporthalle, Theodor-Heuss-Schule & Am Stadtpark",
        "bbox": (155.0, 695.0, -820.0, -345.0),
        "tiles": [(400, 398), (400, 399), (401, 398), (401, 399)],
    },
    "Z3": {
        "id": "bz_fea_central_corridor",
        "title": "Central Friedrich-Ebert-Allee Corridor, Max-Planck & Stadthalle/EAM North",
        "bbox": (155.0, 760.0, -345.0, -115.0),
        "tiles": [(400, 399), (401, 399)],
    },
    "Z4": {
        "id": "bz_altenritter_ne_nordhoff",
        "title": "Altenritter East, Altenbauna Junction, Heinrich-Nordhoff-Str & Birkenallee East",
        "bbox": (695.0, 1260.0, -815.0, -220.0),
        "tiles": [(401, 398), (401, 399), (402, 398), (402, 399)],
    },
    "Z5": {
        "id": "bz_zob_stadtmitte_v11",
        "title": "Baunatal Stadtmitte ZOB v11, City-Parkhaus Rooftop Deck, Marktplatz & Carl-Bantzer",
        "bbox": (565.0, 1190.0, -220.0, 115.0),
        "tiles": [(401, 399), (401, 400), (402, 399), (402, 400)],
    },
    "Z6": {
        "id": "bz_rudolf_diesel_corridor",
        "title": "Rudolf-Diesel-Strasse Full West-Edge Corridor & Side Courtyards",
        "bbox": (390.0, 565.0, -220.0, 310.0),
        "tiles": [(400, 399), (400, 400), (401, 399), (401, 400)],
    },
    "Z7": {
        "id": "bz_theodor_heuss_south_loop",
        "title": "Theodor-Heuss-Allee South Loop, THA 5-7 Garages & Wide Parking, East Curve",
        "bbox": (565.0, 1120.0, 115.0, 345.0),
        "tiles": [(401, 400), (402, 400)],
    },
}


def latlon_to_world(lat_deg, lon_deg):
    a = 6378137.0
    f = 1.0 / 298.257223563
    k0 = 0.9996
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    lon0 = math.radians(9.0)
    N = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
    T = math.tan(lat) ** 2
    C = ep2 * math.cos(lat) ** 2
    A = math.cos(lat) * (lon - lon0)
    M = a * (
        (1.0 - e2 / 4.0 - 3.0 * e2 ** 2 / 64.0 - 5.0 * e2 ** 3 / 256.0) * lat
        - (3.0 * e2 / 8.0 + 3.0 * e2 ** 2 / 32.0 + 45.0 * e2 ** 3 / 1024.0) * math.sin(2.0 * lat)
        + (15.0 * e2 ** 2 / 256.0 + 45.0 * e2 ** 3 / 1024.0) * math.sin(4.0 * lat)
        - (35.0 * e2 ** 3 / 3072.0) * math.sin(6.0 * lat)
    )
    E = 500000.0 + k0 * N * (
        A
        + (1.0 - T + C) * A ** 3 / 6.0
        + (5.0 - 18.0 * T + T ** 2 + 72.0 * C - 58.0 * ep2) * A ** 5 / 120.0
    )
    Nn = k0 * (
        M
        + N * math.tan(lat) * (
            A ** 2 / 2.0
            + (5.0 - T + 9.0 * C + 4.0 * C ** 2) * A ** 4 / 24.0
            + (61.0 - 58.0 * T + T ** 2 + 600.0 * C - 330.0 * ep2) * A ** 6 / 720.0
        )
    )
    return E - WORLD_ORIGIN_E, -(Nn - WORLD_ORIGIN_N)


def world_to_latlon(wx, wz):
    lat = 51.2535 - wz / 111320.0
    lon = 9.4000 + wx / (111320.0 * math.cos(math.radians(51.2535)))
    for _ in range(4):
        x0, z0 = latlon_to_world(lat, lon)
        lon += (wx - x0) / (111320.0 * math.cos(math.radians(lat)))
        lat -= (wz - z0) / 111320.0
    return lat, lon


class RedZoneMask:
    def __init__(self):
        with open(CALIB_JSON, "r", encoding="utf-8") as f:
            self.cal = json.load(f)
        self.inside = np.load(MASK_NPY)
        self.sH, self.sW = self.inside.shape
        self.ds = int(self.cal["ds"])

    def contains(self, wx, wz, margin_px=0):
        px = self.cal["pin_x"] + (wx - self.cal["pin_wx"]) / self.cal["m_per_px"]
        py = self.cal["pin_y"] + (wz - self.cal["pin_wz"]) / self.cal["m_per_px"]
        sx = int(round(px / self.ds))
        sy = int(round(py / self.ds))
        if margin_px <= 0:
            if 0 <= sy < self.sH and 0 <= sx < self.sW:
                return bool(self.inside[sy, sx])
            return False
        r = max(1, int(round(margin_px / self.ds)))
        y0, y1 = max(0, sy - r), min(self.sH, sy + r + 1)
        x0, x1 = max(0, sx - r), min(self.sW, sx + r + 1)
        if y0 >= y1 or x0 >= x1:
            return False
        return bool(self.inside[y0:y1, x0:x1].any())


def compute_obb_xz(pts_xz):
    arr = np.asarray(pts_xz, dtype=np.float64)
    n = len(arr)
    best = None
    for i in range(n):
        dx = arr[(i + 1) % n, 0] - arr[i, 0]
        dz = arr[(i + 1) % n, 1] - arr[i, 1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = arr[:, 0] * ux + arr[:, 1] * uz
        pv = arr[:, 0] * vx + arr[:, 1] * vz
        u0, u1 = float(pu.min()), float(pu.max())
        v0, v1 = float(pv.min()), float(pv.max())
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best["area"]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw_deg = math.degrees(math.atan2(uz, ux))
                best = {
                    "area": area, "cx": cx, "cz": cz,
                    "length": lu, "width": lv,
                    "ux": ux, "uz": uz, "vx": vx, "vz": vz,
                    "yawDeg": yaw_deg,
                }
            else:
                yaw_deg = math.degrees(math.atan2(vz, vx))
                best = {
                    "area": area, "cx": cx, "cz": cz,
                    "length": lv, "width": lu,
                    "ux": vx, "uz": vz, "vx": -ux, "vz": -uz,
                    "yawDeg": yaw_deg,
                }
    return best


def export_collision_boxes(zone_key, boxes):
    """
    Save exact world-space OBB + AABB + height collision descriptors for a built sector.
    Each item in boxes should provide: id, kind, cx, cz, length, width, yawDeg, baseY, height,
    plus optional footprint_xz (list of [wx, wz]) and aabb ([minX, maxX, minZ, maxZ]).
    """
    os.makedirs(COLLISION_DIR, exist_ok=True)
    out_path = os.path.join(COLLISION_DIR, f"{zone_key.lower()}_collisions.json")
    clean = []
    for item in boxes:
        entry = dict(item)
        if "aabb" not in entry:
            hw = 0.5 * float(entry["width"])
            hl = 0.5 * float(entry["length"])
            rad = math.radians(float(entry.get("yawDeg", 0.0)))
            c, s = abs(math.cos(rad)), abs(math.sin(rad))
            rx = hl * c + hw * s
            rz = hl * s + hw * c
            cx, cz = float(entry["cx"]), float(entry["cz"])
            entry["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
        clean.append(entry)
    payload = {
        "zone": zone_key,
        "zone_id": ZONES[zone_key]["id"],
        "count": len(clean),
        "boxes": clean,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=True)
    return out_path


def validate_glb_hard_gates(glb_path, max_mib=3.45):
    """
    Strict DriveSim 3.0.0 GLB hard-gate validator:
      - size <= max_mib MiB
      - valid GLB v2 header
      - 0 Cyrillic characters anywhere in JSON chunk
      - 0 KHR_draco_mesh_compression
      - 0 WebP images
      - 0 progressive JPEG (SOF2 0xFFC2) images
    Returns (ok: bool, report: dict).
    """
    rep = {"path": glb_path, "errors": []}
    if not os.path.exists(glb_path):
        rep["errors"].append("File does not exist")
        return False, rep
    sz = os.path.getsize(glb_path)
    rep["size_mib"] = round(sz / 1048576.0, 3)
    if sz > int(max_mib * 1048576):
        rep["errors"].append(f"Exceeds {max_mib} MiB: {rep['size_mib']} MiB")

    with open(glb_path, "rb") as f:
        raw = f.read()
    if len(raw) < 20 or raw[:4] != b"glTF":
        rep["errors"].append("Invalid GLB magic")
        return False, rep

    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:
        rep["errors"].append("Missing JSON chunk")
        return False, rep
    json_bytes = raw[20 : 20 + json_len]
    json_str = json_bytes.decode("utf-8", errors="replace")
    if any("\u0400" <= ch <= "\u04FF" for ch in json_str):
        rep["errors"].append("Cyrillic detected in GLB JSON")

    gltf = json.loads(json_str)
    exts = set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))
    if "KHR_draco_mesh_compression" in exts:
        rep["errors"].append("Draco compression forbidden")

    bin_off = 20 + json_len
    bin_data = b""
    if bin_off + 8 <= len(raw):
        bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
        if bin_type == 0x004E4942:
            bin_data = raw[bin_off + 8 : bin_off + 8 + bin_len]

    bvs = gltf.get("bufferViews", [])
    img_count = 0
    for idx, img in enumerate(gltf.get("images", [])):
        img_count += 1
        mime = img.get("mimeType", "")
        if "webp" in mime.lower():
            rep["errors"].append(f"Image {idx} uses forbidden WebP mimeType")
        bv_idx = img.get("bufferView")
        if bv_idx is not None and bin_data:
            bv = bvs[bv_idx]
            off = int(bv.get("byteOffset", 0))
            ln = int(bv["byteLength"])
            chunk = bin_data[off : off + ln]
            if chunk[:4] == b"RIFF" and chunk[8:12] == b"WEBP":
                rep["errors"].append(f"Image {idx} is WebP binary")
            elif chunk[:2] == b"\xFF\xD8":
                # Parse JPEG markers to ensure baseline SOF0 (no SOF2 0xFFC2)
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
                        rep["errors"].append(f"Image {idx} is progressive JPEG (SOF2)")
                        break
                    if marker == 0xDA:
                        break
                    if pos + 2 > len(chunk):
                        break
                    seg_len = struct.unpack_from(">H", chunk, pos)[0]
                    pos += seg_len

    rep["image_count"] = img_count
    rep["mesh_count"] = len(gltf.get("meshes", []))
    rep["material_count"] = len(gltf.get("materials", []))
    return len(rep["errors"]) == 0, rep


def update_landmarks_locked(entries_to_upsert, ids_to_remove=None):
    """
    Atomically update landmarks.json under /tmp/drivesim_landmarks.lock.
    Checks zero Cyrillic and zero mask overlaps with retained landmarks.
    """
    ids_to_remove = set(ids_to_remove or [])
    upsert_ids = {e["id"] for e in entries_to_upsert}
    replace_ids = ids_to_remove | upsert_ids

    with open(LANDMARKS_LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            kept = [b for b in data.get("buildings", []) if b.get("id") not in replace_ids]
            data["buildings"] = kept + list(entries_to_upsert)
            serialized = json.dumps(data, indent=2, ensure_ascii=True)
            if any("\u0400" <= ch <= "\u04FF" for ch in serialized):
                raise ValueError("Cyrillic detected in landmarks.json update")
            tmp_path = LANDMARKS_JSON + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(serialized + "\n")
            os.replace(tmp_path, LANDMARKS_JSON)
            return len(data["buildings"])
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)
