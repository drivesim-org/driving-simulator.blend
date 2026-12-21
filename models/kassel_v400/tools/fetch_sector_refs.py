#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_sector_refs.py -- Real-World Ground Truth & Street-Level Reference Pipeline
for DriveSim Kassel v400 sectors.

Uses ONLY open, documented, sanctioned public APIs (no auth, no CAPTCHA):
  1. OpenStreetMap:
       - Overpass API (plural mirrors, best-effort) + automatic fallback to official
         OSM API 0.6 `/api/0.6/map?bbox=...` (fast & reliable for sector-sized boxes)
       - Extracts buildings (levels/height/roof/color/address/name/shop/amenity +
         lat/lon & DriveSim UTM32N world polygons), streets, tramways, transit stops,
         crossings, traffic signals, benches, amenities, shops.
  2. Hesse HVBG / Geoportal (open data, dl-de-zero-2.0):
       - DOP20 true-orthophoto WMS: `ogc-free-images.ows`, layer `he_dop20_rgb`
         -> `aerial_dop20.jpg` georeferenced 1:1 to the sector world bbox.
       - INSPIRE-WFS HE Gebäude 3D LoD2:
         `org.2.ef07833e-78a6-4c2c-a895-e31de788aac3_wfs` (EPSG:7423 posList)
         -> `lod2_ground_truth.json` (exact building footprints + heights).
  3. Panoramax STAC API (CC-BY-SA-4.0 street-level photos):
       - Uses federated `https://panoramax.openstreetmap.fr/api/search` and/or
         `https://api.panoramax.xyz/api/search` with XML/JSON fallback.
       - Downloads SD/HD flat perspective photos OR equirectangular 360 panoramas
         cropped with `crop_equirect_to_perspective(...)` to crisp 1280x800 views.
  4. Wikimedia Commons Geosearch API:
       - `action=query&list=geosearch` + `prop=imageinfo` (extmetadata + EXIF metadata
         incl. GPSImgDirection & FocalLengthIn35mmFilm).
       - Downloads 1280px geotagged landmark/street photos.

Outputs in `<out-dir>/`:
  - `osm_ground_truth.json`
  - `aerial_dop20.jpg` (+ georef in `osm_ground_truth.json`)
  - `lod2_ground_truth.json` (when HVBG LoD2 WFS succeeds)
  - `street_refs/` (downloaded JPEGs)
  - `sv_camera_truth.json` (exact camera pose truth for render_engine_qa.py &
    make_comparison_sheet.py 1:1 comparisons)

CLI:
  fetch_sector_refs.py --sector KS-001 --sectors-json .../kassel_100_sectors.json \
      --out-dir <dir> [--max-street-photos 12] [--skip-osm] [--skip-lod2]
      [--skip-dop20] [--skip-panoramax] [--skip-commons] \
      [--center-lat 51.3144 --center-lon 9.4930 --radius 220]

Or with DriveSim UTM32N world center:
  fetch_sector_refs.py --sector TEST --center-wx 6359.2 --center-wz -6903.7 --radius 220 \
      --out-dir <dir>
"""
from __future__ import annotations

import argparse
import html
import io
import json
import math
import os
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import requests
from PIL import Image

# ============================================================================
# DriveSim UTM32N World Projection (1:1 with driving-simulator.cpp/src/geo/utm.cpp)
# ============================================================================
WORLD_ORIGIN_E = 528000.0
WORLD_ORIGIN_N = 5678000.0

_A_GRS80 = 6378137.0
_F_GRS80 = 1.0 / 298.257222101
_K0 = 0.9996
_FALSE_EASTING = 500000.0
_LON0_ZONE32 = math.radians(9.0)

_N1 = _F_GRS80 / (2.0 - _F_GRS80)
_N2 = _N1 * _N1
_N3 = _N2 * _N1
_N4 = _N2 * _N2
_A_RECT = (_A_GRS80 / (1.0 + _N1)) * (1.0 + _N2 / 4.0 + _N4 / 64.0)

_ALPHA = (
    _N1 / 2.0 - (2.0 * _N2) / 3.0 + (5.0 * _N3) / 16.0,
    (13.0 * _N2) / 48.0 - (3.0 * _N3) / 5.0,
    (61.0 * _N3) / 240.0,
)
_BETA = (
    _N1 / 2.0 - (2.0 * _N2) / 3.0 + (37.0 * _N3) / 96.0,
    _N2 / 48.0 + _N3 / 15.0,
    (17.0 * _N3) / 480.0,
)
_DELTA = (
    2.0 * _N1 - (2.0 * _N2) / 3.0 - 2.0 * _N3,
    (7.0 * _N2) / 3.0 - (8.0 * _N3) / 5.0,
    (56.0 * _N3) / 15.0,
)
_E_CONF = (2.0 * math.sqrt(_N1)) / (1.0 + _N1)


def _atanh(x: float) -> float:
    return 0.5 * math.log((1.0 + x) / (1.0 - x))


def latlon_to_utm32(lat_deg: float, lon_deg: float) -> Tuple[float, float]:
    """WGS84/ETRS89 geographic degrees -> UTM32N (easting, northing) metres."""
    phi = math.radians(lat_deg)
    dlam = math.radians(lon_deg) - _LON0_ZONE32
    sin_phi = math.sin(phi)
    t = math.sinh(_atanh(sin_phi) - _E_CONF * _atanh(_E_CONF * sin_phi))
    xi_p = math.atan2(t, math.cos(dlam))
    eta_p = _atanh(math.sin(dlam) / math.sqrt(1.0 + t * t))
    xi, eta = xi_p, eta_p
    for j in range(3):
        k = 2 * (j + 1)
        xi += _ALPHA[j] * math.sin(k * xi_p) * math.cosh(k * eta_p)
        eta += _ALPHA[j] * math.cos(k * xi_p) * math.sinh(k * eta_p)
    return (_FALSE_EASTING + _K0 * _A_RECT * eta, _K0 * _A_RECT * xi)


def utm32_to_latlon(easting: float, northing: float) -> Tuple[float, float]:
    """UTM32N (easting, northing) metres -> WGS84/ETRS89 (lat_deg, lon_deg)."""
    xi = northing / (_K0 * _A_RECT)
    eta = (easting - _FALSE_EASTING) / (_K0 * _A_RECT)
    xi_p, eta_p = xi, eta
    for j in range(3):
        k = 2 * (j + 1)
        xi_p -= _BETA[j] * math.sin(k * xi) * math.cosh(k * eta)
        eta_p -= _BETA[j] * math.cos(k * xi) * math.sinh(k * eta)
    chi = math.asin(math.sin(xi_p) / math.cosh(eta_p))
    phi = chi
    for j in range(3):
        phi += _DELTA[j] * math.sin(2 * (j + 1) * chi)
    lam = _LON0_ZONE32 + math.atan2(math.sinh(eta_p), math.cos(xi_p))
    return (math.degrees(phi), math.degrees(lam))


def utm32_to_world(easting: float, northing: float) -> Tuple[float, float]:
    return (easting - WORLD_ORIGIN_E, -(northing - WORLD_ORIGIN_N))


def world_to_utm32(wx: float, wz: float) -> Tuple[float, float]:
    return (wx + WORLD_ORIGIN_E, WORLD_ORIGIN_N - wz)


def latlon_to_world(lat_deg: float, lon_deg: float) -> Tuple[float, float]:
    return utm32_to_world(*latlon_to_utm32(lat_deg, lon_deg))


def world_to_latlon(wx: float, wz: float) -> Tuple[float, float]:
    return utm32_to_latlon(*world_to_utm32(wx, wz))


# ============================================================================
# Equirectangular 360° -> Rectilinear Perspective Projection Helper
# ============================================================================
def crop_equirect_to_perspective(
    pano_img: Image.Image,
    yaw_deg: float,
    pitch_deg: float = 0.0,
    vfov_deg: float = 65.0,
    out_w: int = 1280,
    out_h: int = 800,
    pano_center_yaw_deg: float = 0.0,
) -> Image.Image:
    """Project a 360° equirectangular panorama to a distortion-free rectilinear image.

    Args:
        pano_img: PIL RGB Image with 2:1 equirectangular layout (u=0.5 -> forward/yaw).
        yaw_deg: Camera compass heading in degrees clockwise from North (0=N, 90=E).
        pitch_deg: Camera pitch in degrees (positive = up).
        vfov_deg: Vertical field of view in degrees (default 65).
        out_w: Output image width in pixels (default 1280).
        out_h: Output image height in pixels (default 800).
        pano_center_yaw_deg: Compass heading represented by pano center column
            (u=0.5). Default 0.0 (standard equirect with center facing North/forward).

    Returns:
        PIL RGB Image of size (out_w, out_h).
    """
    pano = pano_img.convert("RGB")
    pw, ph = pano.size
    src = np.asarray(pano, dtype=np.float32)

    aspect = float(out_w) / float(out_h)
    tan_half_v = math.tan(math.radians(vfov_deg) * 0.5)
    tan_half_h = tan_half_v * aspect

    # Pixel grid in camera normalized coordinates (+x right, +y up, +z forward)
    u = (np.arange(out_w, dtype=np.float32) + 0.5) / float(out_w) * 2.0 - 1.0
    v = 1.0 - (np.arange(out_h, dtype=np.float32) + 0.5) / float(out_h) * 2.0
    xx, yy = np.meshgrid(u, v)
    dx = xx * tan_half_h
    dy = yy * tan_half_v
    dz = np.ones_like(dx)
    inv_len = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
    dx *= inv_len
    dy *= inv_len
    dz *= inv_len

    # Relative azimuth clockwise from forward and elevation angle
    rel_az = np.arctan2(dx, dz)  # radians, +right (clockwise/EAST when yaw=0)
    rel_el = np.arcsin(np.clip(dy, -1.0, 1.0))

    # Total compass azimuth and elevation with camera pitch
    pitch_rad = math.radians(pitch_deg)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    # Rotate camera rays by pitch around camera right axis
    # World vertical component after pitching camera up by pitch_rad:
    # For rays defined in pitched camera frame, invert pitch to world frame:
    # dy_w = dy*cp + dz*sp, dz_w = -dy*sp + dz*cp
    dy_w = dy * cp + dz * sp
    dz_w = -dy * sp + dz * cp
    dx_w = dx
    inv_len2 = 1.0 / np.sqrt(dx_w * dx_w + dy_w * dy_w + dz_w * dz_w)
    dx_w *= inv_len2
    dy_w *= inv_len2
    dz_w *= inv_len2

    az_rel = np.arctan2(dx_w, dz_w)  # clockwise from camera forward
    el_w = np.arcsin(np.clip(dy_w, -1.0, 1.0))

    # Equirect mapping: u=0.5 is pano_center_yaw_deg, longitude increases right
    az_deg = ((np.degrees(az_rel) + yaw_deg) % 360.0)
    u_frac = (az_deg - pano_center_yaw_deg) / 360.0 + 0.5
    u_frac = np.mod(u_frac, 1.0)
    # v_frac: 0 at top (+90 elev), 0.5 at horizon, 1 at bottom (-90)
    v_frac = 0.5 - (el_w / math.pi)
    v_frac = np.clip(v_frac, 0.0, 1.0)

    # Bilinear sampling with horizontal wrap
    px = u_frac * pw - 0.5
    py = v_frac * ph - 0.5
    x0 = np.floor(px).astype(np.int32)
    y0 = np.floor(py).astype(np.int32)
    fx = (px - x0).astype(np.float32)[..., None]
    fy = (py - y0).astype(np.float32)[..., None]
    x1 = x0 + 1
    y1 = np.clip(y0 + 1, 0, ph - 1)
    y0c = np.clip(y0, 0, ph - 1)
    x0w = np.mod(x0, pw)
    x1w = np.mod(x1, pw)

    c00 = src[y0c, x0w]
    c10 = src[y0c, x1w]
    c01 = src[y1, x0w]
    c11 = src[y1, x1w]
    top = c00 * (1.0 - fx) + c10 * fx
    bot = c01 * (1.0 - fx) + c11 * fx
    out = top * (1.0 - fy) + bot * fy
    out = np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


# ============================================================================
# HTTP Session with Retries, Rate-Limiting & Disk Caching
# ============================================================================
USER_AGENT = (
    "DriveSim-Kassel-RefPipeline/1.0 (academic verification; "
    "contact: kassel-refs@drivesim.local)"
)
HEADERS = {"User-Agent": USER_AGENT}


class HttpHelper:
    def __init__(self, cache_dir: Path, polite_delay: float = 0.15):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.polite_delay = polite_delay
        self._last_request_t = 0.0

    def _throttle(self):
        now = time.time()
        dt = now - self._last_request_t
        if dt < self.polite_delay:
            time.sleep(self.polite_delay - dt)
        self._last_request_t = time.time()

    def _cache_path(self, key: str, ext: str) -> Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", key)[:180]
        return self.cache_dir / f"{safe}.{ext}"

    def get_bytes(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: float = 20.0,
        retries: int = 2,
        cache_key: Optional[str] = None,
        cache_ext: str = "bin",
        use_cache: bool = True,
    ) -> Optional[bytes]:
        if use_cache and cache_key:
            cpath = self._cache_path(cache_key, cache_ext)
            if cpath.is_file() and cpath.stat().st_size > 0:
                return cpath.read_bytes()
        last_err = None
        for attempt in range(retries + 1):
            try:
                self._throttle()
                r = self.session.get(url, params=params, timeout=timeout)
                if r.status_code == 200 and len(r.content) > 0:
                    if use_cache and cache_key:
                        cpath = self._cache_path(cache_key, cache_ext)
                        cpath.write_bytes(r.content)
                    return r.content
                last_err = f"HTTP {r.status_code}: {r.text[:160]}"
            except Exception as e:
                last_err = str(e)
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
        return None

    def post_bytes(
        self,
        url: str,
        data: Dict[str, Any],
        timeout: float = 25.0,
        retries: int = 1,
        cache_key: Optional[str] = None,
        cache_ext: str = "bin",
        use_cache: bool = True,
    ) -> Optional[bytes]:
        if use_cache and cache_key:
            cpath = self._cache_path(cache_key, cache_ext)
            if cpath.is_file() and cpath.stat().st_size > 0:
                return cpath.read_bytes()
        for attempt in range(retries + 1):
            try:
                self._throttle()
                r = self.session.post(url, data=data, timeout=timeout)
                if r.status_code == 200 and len(r.content) > 0:
                    if use_cache and cache_key:
                        cpath = self._cache_path(cache_key, cache_ext)
                        cpath.write_bytes(r.content)
                    return r.content
            except Exception:
                pass
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
        return None


# ============================================================================
# Sector Specification Loading & World BBox Computation
# ============================================================================
def load_sector_entry(sectors_json: Optional[Path], sector_id: str) -> Dict[str, Any]:
    if sectors_json is None:
        return {}
    if not sectors_json.is_file():
        print(f"[warn] sectors-json not found: {sectors_json}", file=sys.stderr)
        return {}
    raw = json.loads(sectors_json.read_text(encoding="utf-8"))
    entries: List[Dict[str, Any]] = []
    if isinstance(raw, list):
        entries = raw
    elif isinstance(raw, dict):
        if "sectors" in raw:
            s = raw["sectors"]
            if isinstance(s, list):
                entries = s
            elif isinstance(s, dict):
                if sector_id in s and isinstance(s[sector_id], dict):
                    e = dict(s[sector_id])
                    e.setdefault("id", sector_id)
                    entries = [e]
                else:
                    for k, v in s.items():
                        if isinstance(v, dict):
                            e = dict(v)
                            e.setdefault("id", k)
                            entries.append(e)
        elif sector_id in raw and isinstance(raw[sector_id], dict):
            e = dict(raw[sector_id])
            e.setdefault("id", sector_id)
            entries = [e]
        elif "id" in raw:
            entries = [raw]
    for e in entries:
        if str(e.get("id", "")) == sector_id:
            return e
    # If no match and there is only one entry, return it when sector_id == "default"
    if len(entries) == 1 and sector_id.lower() in ("default", entries[0].get("id", "")):
        return entries[0]
    return {}


def compute_sector_geometry(
    entry: Dict[str, Any],
    center_lat: Optional[float],
    center_lon: Optional[float],
    center_wx: Optional[float],
    center_wz: Optional[float],
    radius_override: Optional[float],
) -> Dict[str, Any]:
    """Resolve sector center + world bbox (x_min, z_min, x_max, z_max)."""
    # Direct lat/lon override takes highest precedence
    if center_lat is not None and center_lon is not None:
        radius = float(radius_override or 220.0)
        cx, cz = latlon_to_world(center_lat, center_lon)
        x_min, x_max = cx - radius, cx + radius
        z_min, z_max = cz - radius, cz + radius
        return _finish_geometry((x_min, z_min, x_max, z_max), radius)

    if center_wx is not None and center_wz is not None:
        radius = float(radius_override or 220.0)
        return _finish_geometry(
            (center_wx - radius, center_wz - radius, center_wx + radius, center_wz + radius),
            radius,
        )

    # From sector entry: explicit world bbox
    for key in ("world_bbox", "bbox_world", "bbox"):
        b = entry.get(key)
        if isinstance(b, dict) and all(k in b for k in ("x_min", "z_min", "x_max", "z_max")):
            bbox = (float(b["x_min"]), float(b["z_min"]), float(b["x_max"]), float(b["z_max"]))
            cx = 0.5 * (bbox[0] + bbox[2])
            cz = 0.5 * (bbox[1] + bbox[3])
            r = float(radius_override or entry.get("radius") or 0.5 * max(bbox[2] - bbox[0], bbox[3] - bbox[1]))
            return _finish_geometry(bbox, r)
        if isinstance(b, (list, tuple)) and len(b) == 4:
            # DriveSim sector JSON convention: [x_min, x_max, z_min, z_max]
            x_min = min(float(b[0]), float(b[1]))
            x_max = max(float(b[0]), float(b[1]))
            z_min = min(float(b[2]), float(b[3]))
            z_max = max(float(b[2]), float(b[3]))
            bbox = (x_min, z_min, x_max, z_max)
            r = float(radius_override or entry.get("radius") or 0.5 * max(x_max - x_min, z_max - z_min))
            return _finish_geometry(bbox, r)
        if isinstance(b, (list, tuple)) and len(b) == 4:
            # DriveSim sector JSON convention: [x_min, x_max, z_min, z_max]
            x0, x1, z0, z1 = [float(v) for v in b]
            bbox = (min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))
            cx = 0.5 * (bbox[0] + bbox[2])
            cz = 0.5 * (bbox[1] + bbox[3])
            r = float(radius_override or entry.get("radius") or 0.5 * max(bbox[2] - bbox[0], bbox[3] - bbox[1]))
            return _finish_geometry(bbox, r)

    # Explicit lat/lon center in entry
    lat = entry.get("lat") or entry.get("center_lat") or entry.get("latitude")
    lon = entry.get("lon") or entry.get("center_lon") or entry.get("lng") or entry.get("longitude")
    if lat is not None and lon is not None:
        lat, lon = float(lat), float(lon)
        radius = float(radius_override or entry.get("radius") or 220.0)
        cx, cz = latlon_to_world(lat, lon)
        return _finish_geometry((cx - radius, cz - radius, cx + radius, cz + radius), radius)

    # From boxes: [[x0, x1, z0, z1], ...] (DriveSim sector JSON convention)
    boxes = entry.get("boxes")
    anchor = entry.get("anchor")
    anchor_y = entry.get("anchor_y")
    radius = float(radius_override or entry.get("radius") or 220.0)
    if isinstance(boxes, list) and boxes:
        xs0, xs1, zs0, zs1 = [], [], [], []
        for b in boxes:
            if isinstance(b, (list, tuple)) and len(b) >= 4:
                xs0.append(min(float(b[0]), float(b[1])))
                xs1.append(max(float(b[0]), float(b[1])))
                zs0.append(min(float(b[2]), float(b[3])))
                zs1.append(max(float(b[2]), float(b[3])))
        if xs0:
            pad = 20.0
            x_min, x_max = min(xs0) - pad, max(xs1) + pad
            z_min, z_max = min(zs0) - pad, max(zs1) + pad
            # Ensure at least radius padded around anchor if anchor exists and bigger
            if isinstance(anchor, list) and len(anchor) >= 2:
                ax, az = float(anchor[0]), float(anchor[1])
                x_min = min(x_min, ax - radius)
                x_max = max(x_max, ax + radius)
                z_min = min(z_min, az - radius)
                z_max = max(z_max, az + radius)
            g = _finish_geometry((x_min, z_min, x_max, z_max), radius)
            if anchor_y is not None:
                g["anchor_y"] = float(anchor_y)
            return g

    # From anchor [wx, wz] + radius
    if isinstance(anchor, (list, tuple)) and len(anchor) >= 2:
        ax, az = float(anchor[0]), float(anchor[1])
        g = _finish_geometry((ax - radius, az - radius, ax + radius, az + radius), radius)
        if anchor_y is not None:
            g["anchor_y"] = float(anchor_y)
        return g

    # Fallback default: Kassel center (51.3127, 9.4797)
    cx, cz = latlon_to_world(51.3127, 9.4797)
    return _finish_geometry((cx - 250.0, cz - 250.0, cx + 250.0, cz + 250.0), 250.0)


def _finish_geometry(bbox: Tuple[float, float, float, float], radius: float) -> Dict[str, Any]:
    x_min, z_min, x_max, z_max = bbox
    cx = 0.5 * (x_min + x_max)
    cz = 0.5 * (z_min + z_max)
    center_lat, center_lon = world_to_latlon(cx, cz)
    # Corners in lat/lon for API bbox
    nw_lat, nw_lon = world_to_latlon(x_min, z_min)  # z_min = north edge
    se_lat, se_lon = world_to_latlon(x_max, z_max)  # z_max = south/east edge
    sw_lat, sw_lon = world_to_latlon(x_min, z_max)
    ne_lat, ne_lon = world_to_latlon(x_max, z_min)
    lat_min = min(nw_lat, se_lat, sw_lat, ne_lat)
    lat_max = max(nw_lat, se_lat, sw_lat, ne_lat)
    lon_min = min(nw_lon, se_lon, sw_lon, ne_lon)
    lon_max = max(nw_lon, se_lon, sw_lon, ne_lon)
    e_min, n_min = world_to_utm32(x_min, z_max)  # south-west
    e_max, n_max = world_to_utm32(x_max, z_min)  # north-east
    return {
        "center_lat": center_lat,
        "center_lon": center_lon,
        "center_wx": cx,
        "center_wz": cz,
        "radius_m": radius,
        "world": {
            "x_min": x_min,
            "z_min": z_min,
            "x_max": x_max,
            "z_max": z_max,
            "cx": cx,
            "cz": cz,
            "width_m": x_max - x_min,
            "height_m": z_max - z_min,
        },
        "latlon": {
            "lat_min": lat_min,
            "lat_max": lat_max,
            "lon_min": lon_min,
            "lon_max": lon_max,
        },
        "utm32n": {
            "easting_min": e_min,
            "easting_max": e_max,
            "northing_min": n_min,
            "northing_max": n_max,
        },
    }


# ============================================================================
# 1. OpenStreetMap Ground Truth (Overpass + OSM API 0.6 XML fallback)
# ============================================================================
OVERPASS_ENDPOINTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def fetch_osm_data(http: HttpHelper, geom: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], str]:
    lat_min = geom["latlon"]["lat_min"]
    lat_max = geom["latlon"]["lat_max"]
    lon_min = geom["latlon"]["lon_min"]
    lon_max = geom["latlon"]["lon_max"]

    # First try OSM API 0.6 /map (fast, reliable, sanctioned) unless huge
    w, s, e, n = lon_min, lat_min, lon_max, lat_max
    bbox_str = f"{w:.6f},{s:.6f},{e:.6f},{n:.6f}"
    cache_key = f"osm_map_{bbox_str}"
    raw = http.get_bytes(
        "https://api.openstreetmap.org/api/0.6/map",
        params={"bbox": bbox_str},
        timeout=35.0,
        retries=2,
        cache_key=cache_key,
        cache_ext="osm.xml",
    )
    if raw and raw.lstrip().startswith(b"<?xml"):
        parsed = parse_osm_xml(raw, geom)
        return parsed, "openstreetmap_api_0.6"

    # Fallback: Overpass JSON query
    q = f"""[out:json][timeout:25];
(
  nwr["building"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  way["highway"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  way["railway"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  node["railway"="tram_stop"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  node["highway"~"traffic_signals|crossing|bus_stop"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  nwr["amenity"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  nwr["shop"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  nwr["tourism"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  nwr["leisure"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
  nwr["public_transport"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});
);
out body geom;"""
    raw_op = http.post_bytes(
        OVERPASS_ENDPOINTS[0],
        data={"data": q},
        timeout=25.0,
        retries=1,
        cache_key=f"overpass_{bbox_str}",
        cache_ext="json",
    )
    if raw_op and raw_op.lstrip().startswith(b"{"):
        return parse_overpass_json(raw_op, geom), "overpass_api"
    return None, "none"


def _parse_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    m = re.match(r"^\s*([+-]?\d+(?:[.,]\d+)?)", s)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "."))
    except Exception:
        return None


def _poly_area_m2(pts: Sequence[Tuple[float, float]]) -> float:
    if len(pts) < 3:
        return 0.0
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return abs(a) * 0.5


def _polyline_length_m(pts: Sequence[Tuple[float, float]]) -> float:
    if len(pts) < 2:
        return 0.0
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def _centroid(pts: Sequence[Tuple[float, float]]) -> Tuple[float, float]:
    if not pts:
        return (0.0, 0.0)
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def _extract_building_record(
    osm_id: str,
    tags: Dict[str, str],
    latlon_ring: List[Tuple[float, float]],
) -> Dict[str, Any]:
    world_ring = [latlon_to_world(lat, lon) for lat, lon in latlon_ring]
    # Close ring if needed
    if len(latlon_ring) > 2 and latlon_ring[0] != latlon_ring[-1]:
        latlon_ring = latlon_ring + [latlon_ring[0]]
        world_ring = world_ring + [world_ring[0]]
    area = _poly_area_m2(world_ring)
    cx, cz = _centroid(world_ring[:-1] if len(world_ring) > 1 else world_ring)
    clat, clon = world_to_latlon(cx, cz)
    levels = _parse_float(tags.get("building:levels"))
    height = _parse_float(tags.get("height"))
    if height is None and levels is not None:
        roof_levels = _parse_float(tags.get("roof:levels")) or 0.0
        height = round((levels + roof_levels) * 3.1 + 0.8, 2)
    rec_tags = {
        k: v
        for k, v in tags.items()
        if k in (
            "building", "building:levels", "height", "min_height",
            "roof:shape", "roof:colour", "roof:material", "roof:levels",
            "building:colour", "building:material", "building:part",
            "addr:street", "addr:housenumber", "addr:postcode", "addr:city",
            "name", "shop", "amenity", "tourism", "historic", "office",
            "leisure", "religion", "wikidata", "wikipedia", "website",
        )
    }
    return {
        "id": osm_id,
        "building": tags.get("building", "yes"),
        "name": tags.get("name"),
        "address": {
            "street": tags.get("addr:street"),
            "housenumber": tags.get("addr:housenumber"),
            "postcode": tags.get("addr:postcode"),
            "city": tags.get("addr:city"),
        },
        "levels": levels,
        "height_m": height,
        "roof_shape": tags.get("roof:shape"),
        "roof_colour": tags.get("roof:colour"),
        "roof_material": tags.get("roof:material"),
        "building_colour": tags.get("building:colour"),
        "building_material": tags.get("building:material"),
        "shop": tags.get("shop"),
        "amenity": tags.get("amenity"),
        "tourism": tags.get("tourism"),
        "historic": tags.get("historic"),
        "religion": tags.get("religion"),
        "area_m2": round(area, 1),
        "center_lat": round(clat, 7),
        "center_lon": round(clon, 7),
        "center_world": [round(cx, 2), round(cz, 2)],
        "polygon_latlon": [[round(lat, 7), round(lon, 7)] for lat, lon in latlon_ring],
        "polygon_world": [[round(x, 2), round(z, 2)] for x, z in world_ring],
        "tags": rec_tags,
    }


def _stitch_way_rings(way_segments: List[List[Tuple[float, float]]]) -> List[Tuple[float, float]]:
    """Stitch unordered open ways into closed rings (for OSM multipolygon relations)."""
    segs = [list(s) for s in way_segments if len(s) >= 2]
    rings: List[List[Tuple[float, float]]] = []
    while segs:
        ring = segs.pop(0)
        changed = True
        while changed and ring[0] != ring[-1]:
            changed = False
            for i, seg in enumerate(segs):
                if seg[0] == ring[-1]:
                    ring.extend(seg[1:])
                    segs.pop(i)
                    changed = True
                    break
                if seg[-1] == ring[-1]:
                    ring.extend(list(reversed(seg))[1:])
                    segs.pop(i)
                    changed = True
                    break
                if seg[-1] == ring[0]:
                    ring = seg[:-1] + ring
                    segs.pop(i)
                    changed = True
                    break
                if seg[0] == ring[0]:
                    ring = list(reversed(seg))[:-1] + ring
                    segs.pop(i)
                    changed = True
                    break
        if len(ring) >= 4:
            rings.append(ring)
    return rings


def _build_osm_ground_truth(
    geom: Dict[str, Any],
    source: str,
    buildings: List[Dict[str, Any]],
    streets: List[Dict[str, Any]],
    tramways: List[Dict[str, Any]],
    transit_stops: List[Dict[str, Any]],
    crossings: List[Dict[str, Any]],
    traffic_signals: List[Dict[str, Any]],
    benches: List[Dict[str, Any]],
    amenities: List[Dict[str, Any]],
    shops: List[Dict[str, Any]],
) -> Dict[str, Any]:
    return {
        "sector_id": geom.get("sector_id"),
        "source": source,
        "license": "© OpenStreetMap contributors, ODbL 1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "bbox": {
            "world": geom["world"],
            "latlon": geom["latlon"],
            "utm32n": geom["utm32n"],
        },
        "counts": {
            "buildings": len(buildings),
            "streets": len(streets),
            "tramways": len(tramways),
            "transit_stops": len(transit_stops),
            "crossings": len(crossings),
            "traffic_signals": len(traffic_signals),
            "benches": len(benches),
            "amenities": len(amenities),
            "shops": len(shops),
        },
        "buildings": buildings,
        "streets": streets,
        "tramways": tramways,
        "transit_stops": transit_stops,
        "crossings": crossings,
        "traffic_signals": traffic_signals,
        "benches": benches,
        "amenities": amenities,
        "shops": shops,
    }


def parse_osm_xml(xml_bytes: bytes, geom: Dict[str, Any]) -> Dict[str, Any]:
    root = ET.fromstring(xml_bytes)
    nodes: Dict[str, Tuple[float, float]] = {}
    node_tags: Dict[str, Dict[str, str]] = {}
    for el in root.findall("node"):
        nid = el.attrib["id"]
        lat = float(el.attrib["lat"])
        lon = float(el.attrib["lon"])
        nodes[nid] = (lat, lon)
        tags = {t.attrib["k"]: t.attrib["v"] for t in el.findall("tag")}
        if tags:
            node_tags[nid] = tags

    way_nodes: Dict[str, List[str]] = {}
    way_tags: Dict[str, Dict[str, str]] = {}
    for el in root.findall("way"):
        wid = el.attrib["id"]
        nds = [nd.attrib["ref"] for nd in el.findall("nd")]
        tags = {t.attrib["k"]: t.attrib["v"] for t in el.findall("tag")}
        way_nodes[wid] = nds
        if tags:
            way_tags[wid] = tags

    buildings: List[Dict[str, Any]] = []
    streets: List[Dict[str, Any]] = []
    tramways: List[Dict[str, Any]] = []
    transit_stops: List[Dict[str, Any]] = []
    crossings: List[Dict[str, Any]] = []
    traffic_signals: List[Dict[str, Any]] = []
    benches: List[Dict[str, Any]] = []
    amenities: List[Dict[str, Any]] = []
    shops: List[Dict[str, Any]] = []

    # Ways
    for wid, tags in way_tags.items():
        nds = way_nodes.get(wid, [])
        pts_ll = [nodes[n] for n in nds if n in nodes]
        if not pts_ll:
            continue
        pts_w = [latlon_to_world(lat, lon) for lat, lon in pts_ll]
        if "building" in tags and len(pts_ll) >= 3:
            buildings.append(_extract_building_record(f"way/{wid}", tags, pts_ll))
        if "highway" in tags:
            streets.append({
                "id": f"way/{wid}",
                "highway": tags.get("highway"),
                "name": tags.get("name"),
                "lanes": _parse_float(tags.get("lanes")),
                "lanes_forward": _parse_float(tags.get("lanes:forward")),
                "lanes_backward": _parse_float(tags.get("lanes:backward")),
                "surface": tags.get("surface"),
                "maxspeed": tags.get("maxspeed"),
                "sidewalk": tags.get("sidewalk"),
                "cycleway": tags.get("cycleway"),
                "oneway": tags.get("oneway"),
                "bridge": tags.get("bridge"),
                "tunnel": tags.get("tunnel"),
                "length_m": round(_polyline_length_m(pts_w), 1),
                "geometry_latlon": [[round(a, 7), round(b, 7)] for a, b in pts_ll],
                "geometry_world": [[round(x, 2), round(z, 2)] for x, z in pts_w],
            })
        if "railway" in tags and tags["railway"] in ("tram", "light_rail", "rail", "narrow_gauge") or tags.get("tram") == "yes":
            tramways.append({
                "id": f"way/{wid}",
                "railway": tags.get("railway"),
                "name": tags.get("name"),
                "service": tags.get("service"),
                "electrified": tags.get("electrified"),
                "gauge": tags.get("gauge"),
                "tracks": _parse_float(tags.get("tracks")),
                "length_m": round(_polyline_length_m(pts_w), 1),
                "geometry_latlon": [[round(a, 7), round(b, 7)] for a, b in pts_ll],
                "geometry_world": [[round(x, 2), round(z, 2)] for x, z in pts_w],
            })
        if tags.get("amenity") == "bench":
            cx, cz = _centroid(pts_w)
            clat, clon = world_to_latlon(cx, cz)
            benches.append({
                "id": f"way/{wid}", "lat": round(clat, 7), "lon": round(clon, 7),
                "wx": round(cx, 2), "wz": round(cz, 2), "tags": tags,
            })
        if "amenity" in tags and tags.get("amenity") != "bench":
            cx, cz = _centroid(pts_w)
            clat, clon = world_to_latlon(cx, cz)
            amenities.append({
                "id": f"way/{wid}", "amenity": tags.get("amenity"), "name": tags.get("name"),
                "lat": round(clat, 7), "lon": round(clon, 7),
                "wx": round(cx, 2), "wz": round(cz, 2),
                "geometry_world": [[round(x, 2), round(z, 2)] for x, z in pts_w],
                "tags": tags,
            })
        if "shop" in tags:
            cx, cz = _centroid(pts_w)
            clat, clon = world_to_latlon(cx, cz)
            shops.append({
                "id": f"way/{wid}", "shop": tags.get("shop"), "name": tags.get("name"),
                "lat": round(clat, 7), "lon": round(clon, 7),
                "wx": round(cx, 2), "wz": round(cz, 2), "tags": tags,
            })
        if tags.get("public_transport") in ("platform", "stop_position") or tags.get("tram") == "yes":
            cx, cz = _centroid(pts_w)
            clat, clon = world_to_latlon(cx, cz)
            transit_stops.append({
                "id": f"way/{wid}", "kind": tags.get("public_transport") or "platform",
                "name": tags.get("name"), "ref": tags.get("ref"),
                "lat": round(clat, 7), "lon": round(clon, 7),
                "wx": round(cx, 2), "wz": round(cz, 2), "tags": tags,
            })

    # Multipolygon relations with building tag
    for el in root.findall("relation"):
        rid = el.attrib["id"]
        tags = {t.attrib["k"]: t.attrib["v"] for t in el.findall("tag")}
        if tags.get("type") == "multipolygon" and "building" in tags:
            outer_segs = []
            for mem in el.findall("member"):
                if mem.attrib.get("type") == "way" and mem.attrib.get("role", "outer") == "outer":
                    wref = mem.attrib["ref"]
                    nds = way_nodes.get(wref, [])
                    seg = [nodes[n] for n in nds if n in nodes]
                    if len(seg) >= 2:
                        outer_segs.append(seg)
            rings = _stitch_way_rings(outer_segs)
            if rings:
                # Use largest ring as footprint
                largest = max(rings, key=len)
                buildings.append(_extract_building_record(f"relation/{rid}", tags, largest))

    # Nodes
    for nid, tags in node_tags.items():
        if nid not in nodes:
            continue
        lat, lon = nodes[nid]
        wx, wz = latlon_to_world(lat, lon)
        if tags.get("highway") == "crossing" or tags.get("footway") == "crossing":
            crossings.append({
                "id": f"node/{nid}", "crossing": tags.get("crossing"),
                "tactile_paving": tags.get("tactile_paving"),
                "traffic_signals": tags.get("traffic_signals"),
                "lat": round(lat, 7), "lon": round(lon, 7),
                "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
            })
        if tags.get("highway") == "traffic_signals":
            traffic_signals.append({
                "id": f"node/{nid}", "lat": round(lat, 7), "lon": round(lon, 7),
                "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
            })
        if tags.get("highway") == "bus_stop" or tags.get("railway") == "tram_stop" or tags.get("public_transport") in ("platform", "stop_position"):
            kind = "tram_stop" if tags.get("railway") == "tram_stop" else ("bus_stop" if tags.get("highway") == "bus_stop" else tags.get("public_transport"))
            transit_stops.append({
                "id": f"node/{nid}", "kind": kind, "name": tags.get("name"),
                "ref": tags.get("ref"), "network": tags.get("network"),
                "lat": round(lat, 7), "lon": round(lon, 7),
                "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
            })
        if tags.get("amenity") == "bench":
            benches.append({
                "id": f"node/{nid}", "lat": round(lat, 7), "lon": round(lon, 7),
                "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
            })
        if "amenity" in tags and tags.get("amenity") != "bench":
            amenities.append({
                "id": f"node/{nid}", "amenity": tags.get("amenity"), "name": tags.get("name"),
                "lat": round(lat, 7), "lon": round(lon, 7),
                "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
            })
        if "shop" in tags:
            shops.append({
                "id": f"node/{nid}", "shop": tags.get("shop"), "name": tags.get("name"),
                "lat": round(lat, 7), "lon": round(lon, 7),
                "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
            })
        if "tourism" in tags:
            amenities.append({
                "id": f"node/{nid}", "amenity": f"tourism:{tags.get('tourism')}", "name": tags.get("name"),
                "lat": round(lat, 7), "lon": round(lon, 7),
                "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
            })

    return _build_osm_ground_truth(
        geom,
        "openstreetmap_api_0.6",
        buildings,
        streets,
        tramways,
        transit_stops,
        crossings,
        traffic_signals,
        benches,
        amenities,
        shops,
    )


def parse_overpass_json(json_bytes: bytes, geom: Dict[str, Any]) -> Dict[str, Any]:
    data = json.loads(json_bytes.decode("utf-8"))
    elements = data.get("elements", [])
    buildings: List[Dict[str, Any]] = []
    streets: List[Dict[str, Any]] = []
    tramways: List[Dict[str, Any]] = []
    transit_stops: List[Dict[str, Any]] = []
    crossings: List[Dict[str, Any]] = []
    traffic_signals: List[Dict[str, Any]] = []
    benches: List[Dict[str, Any]] = []
    amenities: List[Dict[str, Any]] = []
    shops: List[Dict[str, Any]] = []

    for el in elements:
        etype = el.get("type")
        eid = el.get("id")
        osm_id = f"{etype}/{eid}"
        tags = el.get("tags", {}) or {}
        if etype == "node":
            lat = el.get("lat")
            lon = el.get("lon")
            if lat is None or lon is None:
                continue
            wx, wz = latlon_to_world(lat, lon)
            if tags.get("highway") == "crossing" or tags.get("footway") == "crossing":
                crossings.append({
                    "id": osm_id, "crossing": tags.get("crossing"),
                    "tactile_paving": tags.get("tactile_paving"),
                    "traffic_signals": tags.get("traffic_signals"),
                    "lat": round(lat, 7), "lon": round(lon, 7),
                    "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
                })
            if tags.get("highway") == "traffic_signals":
                traffic_signals.append({
                    "id": osm_id, "lat": round(lat, 7), "lon": round(lon, 7),
                    "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
                })
            if tags.get("highway") == "bus_stop" or tags.get("railway") == "tram_stop" or tags.get("public_transport") in ("platform", "stop_position"):
                kind = "tram_stop" if tags.get("railway") == "tram_stop" else ("bus_stop" if tags.get("highway") == "bus_stop" else tags.get("public_transport"))
                transit_stops.append({
                    "id": osm_id, "kind": kind, "name": tags.get("name"), "ref": tags.get("ref"),
                    "lat": round(lat, 7), "lon": round(lon, 7),
                    "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
                })
            if tags.get("amenity") == "bench":
                benches.append({
                    "id": osm_id, "lat": round(lat, 7), "lon": round(lon, 7),
                    "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
                })
            if "amenity" in tags and tags.get("amenity") != "bench":
                amenities.append({
                    "id": osm_id, "amenity": tags.get("amenity"), "name": tags.get("name"),
                    "lat": round(lat, 7), "lon": round(lon, 7),
                    "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
                })
            if "shop" in tags:
                shops.append({
                    "id": osm_id, "shop": tags.get("shop"), "name": tags.get("name"),
                    "lat": round(lat, 7), "lon": round(lon, 7),
                    "wx": round(wx, 2), "wz": round(wz, 2), "tags": tags,
                })
        else:
            geom_pts = el.get("geometry") or []
            pts_ll = [(g["lat"], g["lon"]) for g in geom_pts if "lat" in g and "lon" in g]
            if not pts_ll:
                c = el.get("center")
                if c and ("lat" in c and "lon" in c):
                    pts_ll = [(c["lat"], c["lon"])]
            if not pts_ll:
                continue
            pts_w = [latlon_to_world(lat, lon) for lat, lon in pts_ll]
            if "building" in tags and len(pts_ll) >= 3:
                buildings.append(_extract_building_record(osm_id, tags, pts_ll))
            if "highway" in tags and len(pts_ll) >= 2:
                streets.append({
                    "id": osm_id, "highway": tags.get("highway"), "name": tags.get("name"),
                    "lanes": _parse_float(tags.get("lanes")),
                    "lanes_forward": _parse_float(tags.get("lanes:forward")),
                    "lanes_backward": _parse_float(tags.get("lanes:backward")),
                    "surface": tags.get("surface"), "maxspeed": tags.get("maxspeed"),
                    "sidewalk": tags.get("sidewalk"), "cycleway": tags.get("cycleway"),
                    "oneway": tags.get("oneway"), "bridge": tags.get("bridge"),
                    "tunnel": tags.get("tunnel"),
                    "length_m": round(_polyline_length_m(pts_w), 1),
                    "geometry_latlon": [[round(a, 7), round(b, 7)] for a, b in pts_ll],
                    "geometry_world": [[round(x, 2), round(z, 2)] for x, z in pts_w],
                })
            if ("railway" in tags and tags["railway"] in ("tram", "light_rail", "rail", "narrow_gauge")) or tags.get("tram") == "yes":
                tramways.append({
                    "id": osm_id, "railway": tags.get("railway"), "name": tags.get("name"),
                    "service": tags.get("service"), "electrified": tags.get("electrified"),
                    "gauge": tags.get("gauge"), "tracks": _parse_float(tags.get("tracks")),
                    "length_m": round(_polyline_length_m(pts_w), 1),
                    "geometry_latlon": [[round(a, 7), round(b, 7)] for a, b in pts_ll],
                    "geometry_world": [[round(x, 2), round(z, 2)] for x, z in pts_w],
                })
            if len(pts_ll) >= 1:
                cx, cz = _centroid(pts_w)
                clat, clon = world_to_latlon(cx, cz)
                if tags.get("amenity") == "bench":
                    benches.append({
                        "id": osm_id, "lat": round(clat, 7), "lon": round(clon, 7),
                        "wx": round(cx, 2), "wz": round(cz, 2), "tags": tags,
                    })
                if "amenity" in tags and tags.get("amenity") != "bench":
                    amenities.append({
                        "id": osm_id, "amenity": tags.get("amenity"), "name": tags.get("name"),
                        "lat": round(clat, 7), "lon": round(clon, 7),
                        "wx": round(cx, 2), "wz": round(cz, 2),
                        "geometry_world": [[round(x, 2), round(z, 2)] for x, z in pts_w],
                        "tags": tags,
                    })
                if "shop" in tags:
                    shops.append({
                        "id": osm_id, "shop": tags.get("shop"), "name": tags.get("name"),
                        "lat": round(clat, 7), "lon": round(clon, 7),
                        "wx": round(cx, 2), "wz": round(cz, 2), "tags": tags,
                    })
                if tags.get("public_transport") in ("platform", "stop_position") or tags.get("tram") == "yes":
                    transit_stops.append({
                        "id": osm_id, "kind": tags.get("public_transport") or "platform",
                        "name": tags.get("name"), "ref": tags.get("ref"),
                        "lat": round(clat, 7), "lon": round(clon, 7),
                        "wx": round(cx, 2), "wz": round(cz, 2), "tags": tags,
                    })

    return _build_osm_ground_truth(
        geom,
        "overpass_api",
        buildings,
        streets,
        tramways,
        transit_stops,
        crossings,
        traffic_signals,
        benches,
        amenities,
        shops,
    )


# ============================================================================
# 2. Hesse HVBG DOP20 True-Orthophoto WMS
# ============================================================================
DOP20_WMS_URL = "https://www.gds-srv.hessen.de/cgi-bin/lika-services/ogc-free-images.ows"


def fetch_dop20(http: HttpHelper, geom: Dict[str, Any], out_dir: Path) -> Optional[Dict[str, Any]]:
    w = geom["world"]
    x_min, z_min, x_max, z_max = w["x_min"], w["z_min"], w["x_max"], w["z_max"]
    e_min, n_min = world_to_utm32(x_min, z_max)  # SW
    e_max, n_max = world_to_utm32(x_max, z_min)  # NE
    span_x = max(1.0, e_max - e_min)
    span_y = max(1.0, n_max - n_min)
    # 0.25 m/px (~20cm orthophoto oversampled cleanly), clamp to [512, 2048]
    width = int(min(2048, max(512, round(span_x / 0.25))))
    height = int(min(2048, max(512, round(span_y / 0.25))))
    params = {
        "SERVICE": "WMS",
        "VERSION": "1.3.0",
        "REQUEST": "GetMap",
        "LAYERS": "he_dop20_rgb",
        "STYLES": "",
        "CRS": "EPSG:25832",
        "BBOX": f"{e_min:.2f},{n_min:.2f},{e_max:.2f},{n_max:.2f}",
        "WIDTH": str(width),
        "HEIGHT": str(height),
        "FORMAT": "image/jpeg",
    }
    cache_key = f"dop20_{e_min:.1f}_{n_min:.1f}_{e_max:.1f}_{n_max:.1f}_{width}x{height}"
    raw = http.get_bytes(
        DOP20_WMS_URL,
        params=params,
        timeout=30.0,
        retries=2,
        cache_key=cache_key,
        cache_ext="jpg",
    )
    if not raw or raw[:2] != b"\xff\xd8":
        print("[dop20] WMS fetch failed or non-JPEG response; skipping aerial orthophoto.", file=sys.stderr)
        return None
    out_path = out_dir / "aerial_dop20.jpg"
    out_path.write_bytes(raw)
    try:
        im = Image.open(io.BytesIO(raw))
        w_px, h_px = im.size
    except Exception:
        w_px, h_px = width, height
    return {
        "file": "aerial_dop20.jpg",
        "source": "HVBG Hessen WMS HE DOP (he_dop20_rgb)",
        "license": "Datenlizenz Deutschland - Zero - Version 2.0 (dl-de-zero-2.0)",
        "crs": "EPSG:25832 (ETRS89 / UTM 32N)",
        "width_px": w_px,
        "height_px": h_px,
        "resolution_m_per_px": round(span_x / float(w_px), 4),
        "utm32n_bbox": {"easting_min": e_min, "northing_min": n_min, "easting_max": e_max, "northing_max": n_max},
        "world_bbox": {
            "x_min": x_min, "x_max": x_max, "z_min": z_min, "z_max": z_max,
            "note": "Image top = north (z_min), image bottom = south (z_max), left = west (x_min), right = east (x_max).",
        },
    }


# ============================================================================
# 3. Hesse HVBG INSPIRE LoD2 Buildings WFS (EPSG:7423 3D GML)
# ============================================================================
LOD2_WFS_URL = "https://inspire-hessen.de/ows/services/org.2.ef07833e-78a6-4c2c-a895-e31de788aac3_wfs"


def fetch_lod2(http: HttpHelper, geom: Dict[str, Any], out_dir: Path, max_features: int = 2000) -> Optional[Dict[str, Any]]:
    lat_min = geom["latlon"]["lat_min"]
    lat_max = geom["latlon"]["lat_max"]
    lon_min = geom["latlon"]["lon_min"]
    lon_max = geom["latlon"]["lon_max"]
    params = {
        "SERVICE": "WFS",
        "VERSION": "2.0.0",
        "REQUEST": "GetFeature",
        "TYPENAMES": "bu-core3d:Building",
        "COUNT": str(max_features),
        "SRSNAME": "EPSG:7423",
        "BBOX": f"{lon_min:.6f},{lat_min:.6f},{lon_max:.6f},{lat_max:.6f},EPSG:4326",
    }
    cache_key = f"lod2_{lon_min:.5f}_{lat_min:.5f}_{lon_max:.5f}_{lat_max:.5f}_{max_features}"
    raw = http.get_bytes(
        LOD2_WFS_URL,
        params=params,
        timeout=25.0,
        retries=1,
        cache_key=cache_key,
        cache_ext="gml",
    )
    if not raw or b"FeatureCollection" not in raw[:2000]:
        print("[lod2] WFS fetch failed; skipping LoD2 heights.", file=sys.stderr)
        return None
    try:
        root = ET.fromstring(raw)
    except Exception as e:
        print(f"[lod2] XML parse failed: {e}", file=sys.stderr)
        return None
    members = [c for c in root if c.tag.endswith("member")]
    out_bldgs: List[Dict[str, Any]] = []
    for mem in members:
        # First child is bu-core3d:Building
        bldg_el = next((c for c in mem if c.tag.endswith("Building")), None)
        if bldg_el is None:
            continue
        bid = None
        name = None
        for c in bldg_el:
            local = c.tag.split("}")[-1]
            if local == "Building":
                pass
            if local == "name" and c.text:
                name = c.text.strip()
            if "id" in c.attrib and c.attrib["id"].startswith("Building"):
                bid = c.attrib["id"]
        if bid is None:
            bid = bldg_el.attrib.get("{http://www.opengis.net/gml/3.2}id") or f"lod2_{len(out_bldgs)}"
        lats: List[float] = []
        lons: List[float] = []
        zs: List[float] = []
        heights: List[float] = []
        for el in bldg_el.iter():
            local = el.tag.split("}")[-1]
            if local == "posList" and el.text:
                toks = el.text.split()
                if len(toks) >= 3:
                    for i in range(0, len(toks) - 2, 3):
                        try:
                            lon_i = float(toks[i])
                            lat_i = float(toks[i + 1])
                            z_i = float(toks[i + 2])
                        except Exception:
                            continue
                        if 50.0 < lat_i < 53.0 and 8.0 < lon_i < 11.0:
                            lons.append(lon_i)
                            lats.append(lat_i)
                            zs.append(z_i)
            elif local == "value" and el.attrib.get("uom") == "m" and el.text:
                try:
                    heights.append(float(el.text))
                except Exception:
                    pass
        if len(lats) < 3:
            continue
        # Compute bbox footprint and convex hull (Andrew monotone chain) in world XZ
        pts_w = [latlon_to_world(la, lo) for la, lo in zip(lats, lons)]
        hull = _convex_hull(pts_w)
        cx, cz = _centroid(pts_w)
        clat, clon = world_to_latlon(cx, cz)
        z_min, z_max = min(zs), max(zs)
        h_above = max(heights) if heights else None
        out_bldgs.append({
            "id": bid,
            "name": name,
            "center_lat": round(clat, 7),
            "center_lon": round(clon, 7),
            "center_world": [round(cx, 2), round(cz, 2)],
            "height_above_ground_m": round(h_above, 2) if h_above is not None else None,
            "elevation_min_m": round(z_min, 2),
            "elevation_max_m": round(z_max, 2),
            "roof_z_m": round(z_max, 2),
            "ground_z_m": round(min(z_min, z_max - (h_above or 10.0)), 2),
            "footprint_area_m2": round(_poly_area_m2(hull), 1),
            "polygon_latlon": [[round(la, 7), round(lo, 7)] for la, lo in zip(lats, lons)],
            "convex_hull_world": [[round(x, 2), round(z, 2)] for x, z in hull],
        })
    result = {
        "sector_id": geom.get("sector_id"),
        "source": "HVBG Hessen INSPIRE-WFS HE Gebaeude 3D LoD2 (bu-core3d:Building, EPSG:7423)",
        "license": "Datenlizenz Deutschland - Zero - Version 2.0 (dl-de-zero-2.0)",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(out_bldgs),
        "buildings": out_bldgs,
    }
    (out_dir / "lod2_ground_truth.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return {"file": "lod2_ground_truth.json", "count": len(out_bldgs)}


def _convex_hull(points: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    pts = sorted(set((round(x, 3), round(z, 3)) for x, z in points))
    if len(pts) <= 2:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


# ============================================================================
# 4. Panoramax STAC API
# ============================================================================
PANORAMAX_ENDPOINTS = [
    "https://panoramax.openstreetmap.fr/api/search",
    "https://api.panoramax.xyz/api/search",
]


def fetch_panoramax(
    http: HttpHelper,
    geom: Dict[str, Any],
    max_photos: int,
    search_radius_scale: float = 1.6,
) -> List[Dict[str, Any]]:
    """Search Panoramax federated STAC GeoJSON and return candidate features (sorted near center)."""
    clat, clon = geom["center_lat"], geom["center_lon"]
    rad_m = max(250.0, geom["radius_m"] * search_radius_scale)
    dlat = rad_m / 111320.0
    dlon = rad_m / (111320.0 * math.cos(math.radians(clat)))
    bbox = f"{clon - dlon:.6f},{clat - dlat:.6f},{clon + dlon:.6f},{clat + dlat:.6f}"
    for endpoint in PANORAMAX_ENDPOINTS:
        raw = http.get_bytes(
            endpoint,
            params={"bbox": bbox, "limit": str(min(1000, max(50, max_photos * 6)))},
            timeout=15.0,
            retries=1,
            cache_key=f"panoramax_{endpoint.split('/')[2]}_{bbox}",
            cache_ext="geojson",
        )
        if not raw:
            continue
        try:
            d = json.loads(raw.decode("utf-8"))
        except Exception:
            continue
        feats = d.get("features", [])
        if not feats:
            continue
        # Sort by distance to sector center
        def dist_m(f):
            c = f.get("geometry", {}).get("coordinates", [0, 0])
            lon_c, lat_c = float(c[0]), float(c[1])
            return math.hypot((lat_c - clat) * 111320.0, (lon_c - clon) * 111320.0 * math.cos(math.radians(clat)))
        feats.sort(key=dist_m)
        return feats[: max_photos * 2]
    return []


def _is_equirectangular(img: Image.Image, props: Dict[str, Any]) -> bool:
    w, h = img.size
    if w >= int(h * 1.85):
        return True
    for k in ("pers:interior_orientation", "pers:projection"):
        val = props.get(k)
        if isinstance(val, dict) and "equirect" in str(val.get("projection", "")).lower():
            return True
        if isinstance(val, str) and "equirect" in val.lower():
            return True
    return False


def download_panoramax_photo(
    http: HttpHelper,
    feat: Dict[str, Any],
    geom: Dict[str, Any],
    street_dir: Path,
    vfov_default: float = 65.0,
    eye_height: float = 2.0,
) -> Optional[Dict[str, Any]]:
    fid = feat.get("id", "")
    coords = feat.get("geometry", {}).get("coordinates", [0.0, 0.0])
    lon, lat = float(coords[0]), float(coords[1])
    wx, wz = latlon_to_world(lat, lon)
    props = feat.get("properties", {})
    assets = feat.get("assets", {})
    az = props.get("view:azimuth")
    heading = float(az) % 360.0 if az is not None else None
    if heading is None:
        # Derive heading toward sector center
        heading = math.degrees(math.atan2(geom["center_wx"] - wx, -(geom["center_wz"] - wz))) % 360.0
    license_txt = (
        props.get("license")
        or next((l.get("title") for l in feat.get("links", []) if l.get("rel") == "license"), None)
        or "CC-BY-SA-4.0"
    )
    producer = props.get("geovisio:producer") or "Panoramax contributor"
    dt_txt = props.get("datetime") or props.get("created") or ""
    caption = f"Panoramax street photo ({producer}, {dt_txt[:10]})"
    interior_orient = props.get("pers:interior_orientation", {}) or {}
    cam_model = interior_orient.get("camera_model", "")

    # Prefer SD (2048px) for speed/crispness, fallback HD then thumb
    url = None
    for key in ("sd", "hd", "thumb"):
        if key in assets and assets[key].get("href"):
            url = assets[key]["href"]
            break
    if not url:
        return None
    img_bytes = http.get_bytes(url, timeout=25.0, retries=1, cache_key=f"pmx_img_{fid}", cache_ext="jpg")
    if not img_bytes:
        return None
    try:
        im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    except Exception:
        return None

    short_id = fid[:8]
    if _is_equirectangular(im, props):
        out_w, out_h = 1280, 800
        out_name = f"panoramax_{short_id}_pano_{int(round(heading)):03d}.jpg"
        out_path = street_dir / out_name
        crop = crop_equirect_to_perspective(
            im,
            yaw_deg=heading,
            pitch_deg=0.0,
            vfov_deg=vfov_default,
            out_w=out_w,
            out_h=out_h,
            pano_center_yaw_deg=heading,
        )
        crop.save(out_path, "JPEG", quality=92)
        vfov = float(vfov_default)
        w_out, h_out = crop.size
        kind = "pano_equirect_crop"
    else:
        out_name = f"panoramax_{short_id}.jpg"
        out_path = street_dir / out_name
        # Downscale only if excessively large (>2560px) to keep refs compact/crisp
        if max(im.size) > 2560:
            scale = 2560.0 / max(im.size)
            im = im.resize((int(round(im.width * scale)), int(round(im.height * scale))), Image.LANCZOS)
        im.save(out_path, "JPEG", quality=92)
        # Estimate vfov for phone camera perspective photo
        vfov = 48.0
        w_out, h_out = im.size
        kind = "perspective"

    rel_img_path = str(out_path.relative_to(street_dir.parent))
    return {
        "id": f"panoramax_{fid}",
        "source": "panoramax",
        "kind": kind,
        "img_path": rel_img_path,
        "url": url,
        "lat": round(lat, 7),
        "lon": round(lon, 7),
        "wx": round(wx, 2),
        "wz": round(wz, 2),
        "headingDeg": round(heading, 2),
        "pitchDeg": 0.0,
        "vfovDeg": vfov,
        "eyeHeight": eye_height,
        "width": w_out,
        "height": h_out,
        "caption": caption + (f" [{cam_model}]" if cam_model else ""),
        "license": license_txt,
        "camera_model": cam_model,
        "headingSource": "view:azimuth" if az is not None else "toward_sector_center",
        # Convenience aliases for render_engine_qa.py / make_comparison_sheet.py
        "pos": [round(wx, 2), 0.0, round(wz, 2)],
        "fov": vfov,
    }


# ============================================================================
# 5. Wikimedia Commons Geosearch API
# ============================================================================
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
_BAD_COMMONS_TERMS = (
    "gemäldegalerie", "gemaldegalerie", "stillleben", "canon rf", "map by ",
    "postcard", "portrait", "statue", "mädchen", "antikensammlung",
)


def _strip_html(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def _fraction_to_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip()
    m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*/\s*([+-]?\d+(?:\.\d+)?)\s*$", s)
    if m:
        num, den = float(m.group(1)), float(m.group(2))
        if abs(den) > 1e-9:
            return num / den
    try:
        return float(s)
    except Exception:
        return None


def _estimate_commons_vfov(metadata: Sequence[Dict[str, Any]]) -> float:
    f35 = None
    focal = None
    for m in metadata or []:
        name = m.get("name")
        val = m.get("value")
        if name == "FocalLengthIn35mmFilm":
            f35 = _parse_float(val)
        elif name == "FocalLength":
            focal = _parse_float(val)
    if f35 and 8.0 <= f35 <= 300.0:
        return round(math.degrees(2.0 * math.atan(12.0 / f35)), 1)
    if focal and 12.0 <= focal <= 200.0:
        return round(math.degrees(2.0 * math.atan(12.0 / focal)), 1)
    return 55.0


def _parse_commons_gps_direction(metadata: Sequence[Dict[str, Any]]) -> Optional[float]:
    val = None
    ref = None
    for m in metadata or []:
        name = m.get("name")
        if name == "GPSImgDirection":
            val = m.get("value")
        elif name == "GPSImgDirectionRef":
            ref = m.get("value")
    if val is None:
        return None
    if ref and str(ref).upper().startswith("M"):
        return None  # Magnetic bearing; skip unless true north
    v = _fraction_to_float(val)
    if v is None:
        return None
    return v % 360.0


def fetch_commons_candidates(http: HttpHelper, geom: Dict[str, Any], limit: int = 60) -> List[Dict[str, Any]]:
    clat, clon = geom["center_lat"], geom["center_lon"]
    radius_m = int(min(10000, max(350, geom["radius_m"] * 1.25)))
    raw = http.get_bytes(
        COMMONS_API,
        params={
            "action": "query",
            "list": "geosearch",
            "gscoord": f"{clat:.6f}|{clon:.6f}",
            "gsradius": str(radius_m),
            "gslimit": str(limit),
            "gsnamespace": "6",
            "format": "json",
        },
        timeout=15.0,
        retries=1,
        cache_key=f"commons_geo_{clat:.5f}_{clon:.5f}_{radius_m}_{limit}",
        cache_ext="json",
    )
    if not raw:
        return []
    try:
        return json.loads(raw.decode("utf-8")).get("query", {}).get("geosearch", []) or []
    except Exception:
        return []


def download_commons_photos(
    http: HttpHelper,
    geom: Dict[str, Any],
    street_dir: Path,
    max_photos: int,
    eye_height: float = 2.0,
) -> List[Dict[str, Any]]:
    gs = fetch_commons_candidates(http, geom, limit=max(50, max_photos * 6))
    if not gs:
        return []
    # Filter obvious non-exterior / artifact / lens photos
    filtered = []
    for g in gs:
        title = g.get("title", "")
        tl = title.lower()
        if any(term in tl for term in _BAD_COMMONS_TERMS):
            continue
        filtered.append(g)
    gs_sorted = sorted(filtered, key=lambda g: float(g.get("dist", 1e9)))
    # Batch imageinfo queries (up to 20 titles per request)
    info_by_title: Dict[str, Dict[str, Any]] = {}
    for i in range(0, len(gs_sorted), 20):
        batch = gs_sorted[i : i + 20]
        titles = "|".join(g["title"] for g in batch)
        raw = http.get_bytes(
            COMMONS_API,
            params={
                "action": "query",
                "titles": titles,
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata|metadata",
                "iiurlwidth": "1280",
                "format": "json",
            },
            timeout=20.0,
            retries=1,
            cache_key=f"commons_info_{abs(hash(titles)) % 10**12}",
            cache_ext="json",
        )
        if not raw:
            continue
        try:
            pages = json.loads(raw.decode("utf-8")).get("query", {}).get("pages", {})
        except Exception:
            continue
        for pid, page in pages.items():
            title = page.get("title")
            ii_list = page.get("imageinfo", [])
            if title and ii_list:
                info_by_title[title] = ii_list[0]

    results: List[Dict[str, Any]] = []
    for g in gs_sorted:
        if len(results) >= max_photos:
            break
        title = g["title"]
        ii = info_by_title.get(title)
        if not ii:
            continue
        mime = (ii.get("mime") or "").lower()
        if not mime.startswith("image/"):
            continue
        if mime in ("image/svg+xml", "image/tiff"):
            continue
        width = ii.get("width") or 0
        height = ii.get("height") or 0
        if width < 400 or height < 300:
            continue
        # Skip extreme vertical strips (likely statues/towers detail crops)
        if height > width * 1.9:
            continue
        url = ii.get("thumburl") or ii.get("url")
        if not url:
            continue
        img_bytes = http.get_bytes(url, timeout=25.0, retries=1, cache_key=f"commons_img_{abs(hash(title)) % 10**12}", cache_ext="jpg")
        if not img_bytes:
            continue
        try:
            im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        except Exception:
            continue
        lat = float(g["lat"])
        lon = float(g["lon"])
        wx, wz = latlon_to_world(lat, lon)
        em = ii.get("extmetadata", {}) or {}
        lic = _strip_html(em.get("LicenseShortName", {}).get("value", "")) or "Wikimedia Commons"
        artist = _strip_html(em.get("Artist", {}).get("value", ""))[:60]
        desc = _strip_html(em.get("ImageDescription", {}).get("value", ""))[:140]
        clean_title = title.replace("File:", "")
        caption = clean_title if not desc else f"{clean_title} — {desc}"
        metadata = ii.get("metadata") or []
        gps_dir = _parse_commons_gps_direction(metadata)
        if gps_dir is not None:
            heading = gps_dir
            hsource = "exif_gps_img_direction"
        else:
            heading = math.degrees(math.atan2(geom["center_wx"] - wx, -(geom["center_wz"] - wz))) % 360.0
            hsource = "toward_sector_center"
        vfov = _estimate_commons_vfov(metadata)
        idx = len(results) + 1
        out_name = f"commons_{idx:02d}.jpg"
        out_path = street_dir / out_name
        im.save(out_path, "JPEG", quality=92)
        results.append({
            "id": f"commons_{idx:02d}",
            "source": "wikimedia_commons",
            "kind": "landmark_photo",
            "title": clean_title,
            "img_path": str(out_path.relative_to(street_dir.parent)),
            "url": url,
            "page_url": f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
            "lat": round(lat, 7),
            "lon": round(lon, 7),
            "wx": round(wx, 2),
            "wz": round(wz, 2),
            "headingDeg": round(heading, 2),
            "pitchDeg": 0.0,
            "vfovDeg": vfov,
            "eyeHeight": eye_height,
            "width": im.width,
            "height": im.height,
            "caption": caption,
            "artist": artist,
            "license": lic,
            "headingSource": hsource,
            "pos": [round(wx, 2), 0.0, round(wz, 2)],
            "fov": vfov,
        })
    return results


# ============================================================================
# Main Pipeline
# ============================================================================
def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch real-world ground-truth & street-level refs for a DriveSim Kassel sector.")
    ap.add_argument("--sector", required=True, help="Sector ID (e.g. KS-001)")
    ap.add_argument("--sectors-json", type=Path, default=None, help="Path to kassel_100_sectors.json")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory for sector references")
    ap.add_argument("--max-street-photos", type=int, default=12, help="Max total street-level photos (Panoramax + Commons)")
    ap.add_argument("--skip-osm", action="store_true", help="Skip OSM ground truth fetch")
    ap.add_argument("--skip-dop20", action="store_true", help="Skip Hesse DOP20 orthophoto fetch")
    ap.add_argument("--skip-lod2", action="store_true", help="Skip Hesse LoD2 3D building WFS fetch")
    ap.add_argument("--skip-panoramax", action="store_true", help="Skip Panoramax fetch")
    ap.add_argument("--skip-commons", action="store_true", help="Skip Wikimedia Commons fetch")
    ap.add_argument("--center-lat", type=float, default=None, help="Override sector center latitude")
    ap.add_argument("--center-lon", type=float, default=None, help="Override sector center longitude")
    ap.add_argument("--center-wx", type=float, default=None, help="Override sector center world X (m)")
    ap.add_argument("--center-wz", type=float, default=None, help="Override sector center world Z (m)")
    ap.add_argument("--radius", type=float, default=None, help="Override sector radius (m)")
    ap.add_argument("--eye-height", type=float, default=2.0, help="Assumed camera eye height above ground (m)")
    ap.add_argument("--pano-vfov", type=float, default=65.0, help="Vertical FOV for 360 pano perspective crops (deg)")
    args = ap.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    street_dir = out_dir / "street_refs"
    street_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = out_dir / ".cache"

    http = HttpHelper(cache_dir=cache_dir)

    entry = load_sector_entry(args.sectors_json, args.sector)
    geom = compute_sector_geometry(
        entry,
        args.center_lat,
        args.center_lon,
        args.center_wx,
        args.center_wz,
        args.radius,
    )
    geom["sector_id"] = args.sector

    print(
        f"[sector {args.sector}] center lat={geom['center_lat']:.6f} lon={geom['center_lon']:.6f} "
        f"world=({geom['center_wx']:.1f}, {geom['center_wz']:.1f}) r={geom['radius_m']:.0f}m",
        flush=True,
    )

    # 1. OSM Ground Truth
    osm_gt: Optional[Dict[str, Any]] = None
    osm_source = "skipped"
    if not args.skip_osm:
        osm_gt, osm_source = fetch_osm_data(http, geom)
        if osm_gt is not None:
            print(f"[osm] source={osm_source} {osm_gt['counts']}", flush=True)
        else:
            print("[osm] unavailable (all endpoints failed)", file=sys.stderr)

    # 2. Hesse DOP20 Aerial Orthophoto
    dop20_meta: Optional[Dict[str, Any]] = None
    if not args.skip_dop20:
        dop20_meta = fetch_dop20(http, geom, out_dir)
        if dop20_meta:
            print(
                f"[dop20] saved aerial_dop20.jpg {dop20_meta['width_px']}x{dop20_meta['height_px']} "
                f"({dop20_meta['resolution_m_per_px']} m/px)",
                flush=True,
            )

    # 3. Hesse LoD2 Buildings WFS
    lod2_meta: Optional[Dict[str, Any]] = None
    if not args.skip_lod2:
        lod2_meta = fetch_lod2(http, geom, out_dir)
        if lod2_meta:
            print(f"[lod2] saved {lod2_meta['file']} ({lod2_meta['count']} buildings)", flush=True)

    # Attach DOP20 + LoD2 metadata into osm_ground_truth.json, or write standalone sector_ground_truth.json
    if osm_gt is not None:
        if dop20_meta:
            osm_gt["aerial_dop20"] = dop20_meta
        if lod2_meta:
            osm_gt["lod2_wfs"] = lod2_meta
        (out_dir / "osm_ground_truth.json").write_text(json.dumps(osm_gt, indent=2), encoding="utf-8")
    elif dop20_meta or lod2_meta:
        sidecar = {
            "sector_id": args.sector,
            "bbox": {
                "world": geom["world"],
                "latlon": geom["latlon"],
                "utm32n": geom["utm32n"],
            },
            "aerial_dop20": dop20_meta,
            "lod2_wfs": lod2_meta,
        }
        (out_dir / "ground_truth_meta.json").write_text(json.dumps(sidecar, indent=2), encoding="utf-8")

    # 4. Street-level photos: Panoramax + Wikimedia Commons
    shots: List[Dict[str, Any]] = []
    total_target = int(args.max_street_photos)
    if not args.skip_panoramax and total_target > 0:
        pmx_feats = fetch_panoramax(http, geom, max_photos=max(total_target, 6))
        pmx_added = 0
        for feat in pmx_feats:
            if pmx_added >= max(1, total_target // 2):
                break
            shot = download_panoramax_photo(
                http, feat, geom, street_dir,
                vfov_default=args.pano_vfov, eye_height=args.eye_height,
            )
            if shot:
                shots.append(shot)
                pmx_added += 1
        print(f"[panoramax] candidates={len(pmx_feats)} downloaded={pmx_added}", flush=True)

    if not args.skip_commons and len(shots) < total_target:
        remaining = max(0, total_target - len(shots))
        commons_shots = download_commons_photos(
            http, geom, street_dir, max_photos=remaining, eye_height=args.eye_height
        )
        shots.extend(commons_shots)
        print(f"[commons] downloaded={len(commons_shots)}", flush=True)

    camera_truth = {
        "sector_id": args.sector,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "camera_convention": {
            "coordinate_frame": "DriveSim UTM32N world (x=east, z=south, origin E=528000, N=5678000)",
            "headingDeg": "compass degrees clockwise from North (0=N, 90=E, 180=S, 270=W)",
            "pitchDeg": "degrees, positive = up",
            "vfovDeg": "vertical field of view in degrees (engine devView uses fov=vfov in deg)",
            "eyeHeight": "camera height above terrain in metres (matching devView h parameter)",
        },
        "bbox": {
            "world": geom["world"],
            "latlon": geom["latlon"],
            "utm32n": geom["utm32n"],
        },
        "count": len(shots),
        "shots": shots,
        "photos": shots,
    }
    (out_dir / "sv_camera_truth.json").write_text(json.dumps(camera_truth, indent=2), encoding="utf-8")
    print(f"[done] {out_dir} -> shots={len(shots)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
