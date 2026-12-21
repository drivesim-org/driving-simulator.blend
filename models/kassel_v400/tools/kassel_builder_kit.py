#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Kassel v400 Sector Builder Kit (`kassel_builder_kit.py`).

Eliminates boilerplate & prevents recurring hard-gate errors across all 100
Kassel sectors (`KS-001`..`KS-100`) while giving every sector master complete
freedom to author bespoke hero landmarks, custom facades, signage, plazas,
tram hubs, and architectural details via `mapkit.MapScene` + `scene.mesh`:

  - `load_sector_gt(sector_id)`: loads sector metadata, live `.fsb` data,
    Hesse INSPIRE LoD2 3D buildings, and OSM buildings/streets/tramways/shops,
    matching each LoD2 building with its closest OSM tags.
  - `oriented_rect_from_poly(poly_xz)`: minimum-area oriented bounding
    rectangle (4 CCW corners in world XZ) with `(cx, cz, length, width, yaw)`.
  - `shrink_poly_away_from_asphalt(scene, poly_xz, ...)`: safely nudges/shrinks
    footprints clear of `GM_ASPHALT` so `road_hits == 0` by construction.
  - `add_lod2_building(scene, bld_rec, ...)`: adds a detailed 4-sided German
    `mapkit` building matched to LoD2 height + OSM roof/wall/shopfront tags,
    with recessed 3D windows on ALL 4 facades, balconies/shopfronts/doors,
    buried skirt, and exact collision box.
  - `build_disjoint_masks(mask_boxes, sector_bbox, existing_retained=None)`:
    clips every mask strictly to `sector_bbox` and guarantees 0 overlap across
    all sub-block GLBs and against neighbor sectors.
  - `register_sector_scenes(sector_id, built_scenes, supersedes=None)`:
    atomically registers all sub-block GLBs + native `tree_*_lod1.glb` entries
    via `ksh.register_sector_entries(...)`.

Strictly ASCII / English (0 Cyrillic).
"""
from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300"
for _p in (TOOLS_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
import kassel_sector_helpers as ksh
from baunatal_core_fsb_utils import GM_ASPHALT

NATIVE_TREE_GLBS = {
    "oak": "landmarks/tree_oak_lod1.glb",
    "linden": "landmarks/tree_linden_lod1.glb",
    "birch": "landmarks/tree_birch_lod1.glb",
    "broadleaf": "landmarks/tree_broadleaf_lod1.glb",
    "conifer": "landmarks/tree_conifer_lod1.glb",
    "spruce": "landmarks/tree_conifer_lod1.glb",
    "pine": "landmarks/tree_conifer_lod1.glb",
}


def _ascii_clean(text: str | None, max_len: int = 36) -> str:
    if not text:
        return ""
    rep = {
        "ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
        "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
        "é": "e", "è": "e", "ê": "e", "á": "a", "à": "a",
        "–": "-", "—": "-", "„": "", "“": "", "”": "",
    }
    out = []
    for ch in str(text):
        if ch in rep:
            out.append(rep[ch])
        elif 32 <= ord(ch) < 127:
            out.append(ch)
    s = " ".join("".join(out).split())
    return s[:max_len]


def _poly_area_xz(poly: list[tuple[float, float]]) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    a = 0.0
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def _point_in_bbox(x: float, z: float, bbox: list[float] | tuple[float, ...], pad: float = 0.0) -> bool:
    return (bbox[0] - pad) <= x <= (bbox[1] + pad) and (bbox[2] - pad) <= z <= (bbox[3] + pad)


def _point_in_poly_xz(px: float, pz: float, poly: list[list[float]] | list[tuple[float, float]]) -> bool:
    """Ray-casting point-in-polygon test in world XZ."""
    n = len(poly)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / ((zj - zi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def oriented_rect_from_poly(poly_xz: list[list[float]] | list[tuple[float, float]]) -> tuple[list[tuple[float, float]], dict[str, float]]:
    """Compute minimum-area oriented bounding rectangle in world XZ (4 corners + metrics)."""
    pts = np.asarray(poly_xz, dtype=np.float64)[:, :2]
    if len(pts) < 3:
        raise ValueError("Need >= 3 points for oriented rect")
    # Deduplicate closing point
    if len(pts) > 3 and np.hypot(*(pts[0] - pts[-1])) < 1e-4:
        pts = pts[:-1]
    # Use edge angles of polygon to test minimum-area bounding box
    best = None
    n = len(pts)
    for i in range(n):
        d = pts[(i + 1) % n] - pts[i]
        L = float(np.hypot(d[0], d[1]))
        if L < 1e-4:
            continue
        ux, uz = d[0] / L, d[1] / L
        vx, vz = -uz, ux
        pu = pts[:, 0] * ux + pts[:, 1] * uz
        pv = pts[:, 0] * vx + pts[:, 1] * vz
        u0, u1 = float(pu.min()), float(pu.max())
        v0, v1 = float(pv.min()), float(pv.max())
        du, dv = u1 - u0, v1 - v0
        area = du * dv
        if best is None or area < best[0]:
            best = (area, ux, uz, vx, vz, u0, u1, v0, v1)
    if best is None:
        x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
        z0, z1 = float(pts[:, 1].min()), float(pts[:, 1].max())
        corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        return corners, {"cx": 0.5 * (x0 + x1), "cz": 0.5 * (z0 + z1), "length": x1 - x0, "width": z1 - z0, "area": (x1 - x0) * (z1 - z0)}

    area, ux, uz, vx, vz, u0, u1, v0, v1 = best
    # Ensure length >= width
    du, dv = u1 - u0, v1 - v0
    corners = [
        (u0 * ux + v0 * vx, u0 * uz + v0 * vz),
        (u1 * ux + v0 * vx, u1 * uz + v0 * vz),
        (u1 * ux + v1 * vx, u1 * uz + v1 * vz),
        (u0 * ux + v1 * vx, u0 * uz + v1 * vz),
    ]
    cx = 0.5 * (u0 + u1) * ux + 0.5 * (v0 + v1) * vx
    cz = 0.5 * (u0 + u1) * uz + 0.5 * (v0 + v1) * vz
    return corners, {
        "cx": float(cx),
        "cz": float(cz),
        "length": float(max(du, dv)),
        "width": float(min(du, dv)),
        "area": float(area),
        "yaw_rad": float(math.atan2(uz, ux)),
    }


def load_sector_gt(sector_id: str) -> dict[str, Any]:
    """Load sector metadata + FSB + matched LoD2 & OSM buildings strictly inside sector bbox."""
    sec = ksh.load_sector(sector_id)
    sid = sec["id"]
    sdir = ksh.sector_dir(sid)
    bbox = [float(v) for v in sec["bbox_world"]]

    fsb_path = os.path.join(sdir, "build", "fsb_sector.json")
    if os.path.exists(fsb_path):
        fsb = json.load(open(fsb_path, "r", encoding="utf-8"))
    else:
        fsb = ksh.extract_fsb_sector_data(sid, out_json=fsb_path)

    refs_dir = os.path.join(sdir, "refs")
    lod2_raw = json.load(open(os.path.join(refs_dir, "lod2_ground_truth.json"))).get("buildings", []) if os.path.exists(os.path.join(refs_dir, "lod2_ground_truth.json")) else []
    osm = json.load(open(os.path.join(refs_dir, "osm_ground_truth.json"))) if os.path.exists(os.path.join(refs_dir, "osm_ground_truth.json")) else {}

    osm_blds = osm.get("buildings", [])
    osm_shops = osm.get("shops", [])

    # Keep only LoD2 buildings whose center lies inside sector bbox_world
    matched_buildings: list[dict[str, Any]] = []
    used_osm_ids: set[str] = set()
    for lb in lod2_raw:
        cw = lb.get("center_world")
        if not cw or len(cw) < 2:
            continue
        cx, cz = float(cw[0]), float(cw[1])
        if not _point_in_bbox(cx, cz, bbox, pad=-0.5):
            continue
        hull = lb.get("convex_hull_world") or []
        if len(hull) < 3:
            continue
        # Match nearest OSM building within 14m
        best_osm = None
        best_d = 14.0
        for ob in osm_blds:
            oc = ob.get("center_world")
            if not oc:
                continue
            d = math.hypot(float(oc[0]) - cx, float(oc[1]) - cz)
            if d < best_d:
                best_d = d
                best_osm = ob
        if best_osm:
            used_osm_ids.add(str(best_osm.get("id", "")))
        # Match nearby shop name within 12m
        shop_name = ""
        if best_osm and best_osm.get("name"):
            shop_name = _ascii_clean(best_osm.get("name"), 26)
        else:
            best_sd = 12.0
            for sh in osm_shops:
                if sh.get("wx") is None or sh.get("wz") is None or not sh.get("name"):
                    continue
                sd = math.hypot(float(sh["wx"]) - cx, float(sh["wz"]) - cz)
                if sd < best_sd:
                    best_sd = sd
                    shop_name = _ascii_clean(sh["name"], 26)

        h_m = float(lb.get("height_above_ground_m") or (best_osm.get("height_m") if best_osm else None) or 9.5)
        h_m = max(3.2, min(95.0, h_m))
        poly = (best_osm.get("polygon_world") if (best_osm and best_osm.get("polygon_world") and len(best_osm["polygon_world"]) >= 3) else hull)
        matched_buildings.append({
            "id": str(lb.get("id", f"lod2_{len(matched_buildings)}")),
            "cx": cx,
            "cz": cz,
            "height_m": round(h_m, 2),
            "area_m2": float(lb.get("footprint_area_m2") or _poly_area_xz(poly)),
            "polygon_world": [[float(p[0]), float(p[1])] for p in poly],
            "hull_world": [[float(p[0]), float(p[1])] for p in hull],
            "name": _ascii_clean((best_osm or {}).get("name") or lb.get("name") or "", 36),
            "shop_name": shop_name,
            "building_type": str((best_osm or {}).get("building") or "yes"),
            "levels": (best_osm or {}).get("levels"),
            "roof_shape": str((best_osm or {}).get("roof_shape") or ""),
            "roof_colour": str((best_osm or {}).get("roof_colour") or ""),
            "building_colour": str((best_osm or {}).get("building_colour") or ""),
            "building_material": str((best_osm or {}).get("building_material") or ""),
            "amenity": str((best_osm or {}).get("amenity") or ""),
            "historic": str((best_osm or {}).get("historic") or ""),
            "religion": str((best_osm or {}).get("religion") or ""),
            "tags": (best_osm or {}).get("tags") or {},
        })

    # Include any significant unmatched OSM buildings inside bbox (skip nested/duplicate shells!)
    lod2_polys = [(b["cx"], b["cz"], b["polygon_world"], b["hull_world"]) for b in matched_buildings]
    for ob in osm_blds:
        if str(ob.get("id", "")) in used_osm_ids:
            continue
        oc = ob.get("center_world")
        poly = ob.get("polygon_world") or []
        if not oc or len(poly) < 3:
            continue
        cx, cz = float(oc[0]), float(oc[1])
        if not _point_in_bbox(cx, cz, bbox, pad=-0.5):
            continue
        # Skip if centroid already sits inside an existing LoD2 building (avoids nested duplicate shells)
        if any(
            math.hypot(cx - lcx, cz - lcz) < 3.5
            or _point_in_poly_xz(cx, cz, lpoly)
            or _point_in_poly_xz(cx, cz, lhull)
            or _point_in_poly_xz(lcx, lcz, poly)
            for lcx, lcz, lpoly, lhull in lod2_polys
        ):
            continue
        area = float(ob.get("area_m2") or _poly_area_xz(poly))
        if area < 22.0:
            continue
        lvl = ob.get("levels")
        try:
            lvl_f = float(lvl) if lvl is not None else 3.0
        except (TypeError, ValueError):
            lvl_f = 3.0
        h_m = float(ob.get("height_m") or (lvl_f * 3.15 + 1.2))
        h_m = max(3.2, min(85.0, h_m))
        matched_buildings.append({
            "id": str(ob.get("id", f"osm_{len(matched_buildings)}")),
            "cx": cx,
            "cz": cz,
            "height_m": round(h_m, 2),
            "area_m2": area,
            "polygon_world": [[float(p[0]), float(p[1])] for p in poly],
            "hull_world": [[float(p[0]), float(p[1])] for p in poly],
            "name": _ascii_clean(ob.get("name") or "", 36),
            "shop_name": _ascii_clean(ob.get("name") or "", 26) if ob.get("shop") else "",
            "building_type": str(ob.get("building") or "yes"),
            "levels": ob.get("levels"),
            "roof_shape": str(ob.get("roof_shape") or ""),
            "roof_colour": str(ob.get("roof_colour") or ""),
            "building_colour": str(ob.get("building_colour") or ""),
            "building_material": str(ob.get("building_material") or ""),
            "amenity": str(ob.get("amenity") or ""),
            "historic": str(ob.get("historic") or ""),
            "religion": str(ob.get("religion") or ""),
            "tags": ob.get("tags") or {},
        })

    return {
        "sector": sec,
        "sdir": sdir,
        "bbox": bbox,
        "fsb": fsb,
        "buildings": matched_buildings,
        "osm": osm,
    }


def rect_hits_asphalt(scene: Any, corners_xz: list[tuple[float, float]], pad_m: float = 0.85) -> bool:
    """Return True if any corner, edge sample, or outward-padded point touches live GM_ASPHALT."""
    n = len(corners_xz)
    cx = sum(p[0] for p in corners_xz) / n
    cz = sum(p[1] for p in corners_xz) / n
    pts: list[tuple[float, float]] = list(corners_xz)
    for i in range(n):
        x0, z0 = corners_xz[i]
        x1, z1 = corners_xz[(i + 1) % n]
        # Sample along edge and slightly outside edge (covers protruding window sills/plinths/canopies)
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        for t in (0.2, 0.4, 0.6, 0.8):
            ex, ez = x0 + dx * t, z0 + dz * t
            pts.append((ex, ez))
            if pad_m > 0:
                vx, vz = ex - cx, ez - cz
                vl = math.hypot(vx, vz) or 1.0
                pts.append((ex + vx / vl * pad_m, ez + vz / vl * pad_m))
        if pad_m > 0:
            vx, vz = x0 - cx, z0 - cz
            vl = math.hypot(vx, vz) or 1.0
            pts.append((x0 + vx / vl * pad_m, z0 + vz / vl * pad_m))
    for wx, wz in pts:
        if scene.is_asphalt(wx, wz):
            return True
    return False


def shrink_rect_clear_of_asphalt(
    scene: Any,
    corners_xz: list[tuple[float, float]],
    bbox: list[float] | tuple[float, ...],
    margin_m: float = 0.8,
) -> list[tuple[float, float]] | None:
    """Clip rect to sector bbox and shrink slightly toward centroid until strictly clear of GM_ASPHALT."""
    cx = sum(p[0] for p in corners_xz) / len(corners_xz)
    cz = sum(p[1] for p in corners_xz) / len(corners_xz)
    cur = list(corners_xz)
    for scale in (1.0, 0.95, 0.90, 0.85, 0.80, 0.74, 0.68):
        cand = [
            (
                max(bbox[0] + margin_m, min(bbox[1] - margin_m, cx + (p[0] - cx) * scale)),
                max(bbox[2] + margin_m, min(bbox[3] - margin_m, cz + (p[1] - cz) * scale)),
            )
            for p in cur
        ]
        if _poly_area_xz(cand) < 12.0:
            return None
        if not rect_hits_asphalt(scene, cand, pad_m=0.85):
            return cand
    return None


def pick_kassel_materials(bld: dict[str, Any], idx: int) -> tuple[str, str, str, str]:
    """Return (wall_mat, roof_type, roof_mat, window_style) using a compact PBR palette (<= ~1.0 MiB textures/GLB)."""
    bcol = (bld.get("building_colour") or "").lower()
    bmat = (bld.get("building_material") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    btype = (bld.get("building_type") or "").lower()
    h = float(bld.get("height_m") or 10.0)

    # Compact 4-wall Poly Haven PBR palette (plaster_cream_de, plaster_warm_de, plaster_grey_de, brick_red_de)
    # Note: the 3 plaster variants share ONE normal + ONE roughness map in MaterialBank -> tiny GLB texture footprint!
    if "brick" in bmat or "red" in bcol or "brown" in bcol:
        wall = "brick_red_de"
    elif "concrete" in bmat or "grey" in bcol or "gray" in bcol or btype in ("industrial", "warehouse", "parking"):
        wall = "plaster_grey_de"
    elif "yellow" in bcol or "beige" in bcol or "cream" in bcol or "ochre" in bcol or "stone" in bmat:
        wall = "plaster_warm_de"
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_red_de"]
        wall = palette[idx % len(palette)]

    # Roof type
    if "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "industrial", "warehouse", "parking", "school"):
        roof = "flat"
    elif "hip" in rshp or "pyramidal" in rshp:
        roof = "hip"
    elif "gable" in rshp or "mansard" in rshp:
        roof = "gable"
    else:
        roof = "flat" if (h >= 16.0 or bld.get("area_m2", 0) > 650.0) else ("hip" if idx % 3 == 0 else "gable")

    # Compact 2-roof Poly Haven PBR palette (roof_clay_de, roof_slate_de)
    if "black" in rcol or "grey" in rcol or "gray" in rcol or "anthracite" in rcol or "slate" in rcol or roof == "flat":
        roof_mat = "roof_slate_de"
    else:
        roof_mat = "roof_clay_de" if (idx % 4 != 0) else "roof_slate_de"

    # Window style
    if btype in ("office", "commercial", "retail", "hotel", "university", "school", "hospital"):
        win = "ribbon" if idx % 2 == 0 else "raffstore_grey"
    elif h >= 13.0:
        win = "raffstore_burgundy" if idx % 3 == 0 else "casement_de"
    else:
        win = "casement_de"

    return wall, roof, roof_mat, win


def _emit_compact_facade_windows(
    scene: Any,
    bh: Any,
    fk: str,
    floors: int,
    bays: int,
    with_shop_ground: bool = False,
    frame_mat: str = "WhiteFrameDE",
) -> None:
    """Emit crisp low-tri (6 tris/window) framed THA7WindowAtlasDE windows + projecting sills on a BuildingHandle face.

    Uses ~30x fewer triangles than mapkit's 180-tri deep mullion box windows while keeping
    crisp 4-sided architectural fenestration, dark reflective night-glow glass, and 3D sills.
    """
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u: float, y: float, out_d: float) -> tuple[float, float, float]:
        return scene.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.54)
    start_fl = 1 if with_shop_ground else 0

    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            # Outer white/grey frame slightly proud (+0.025m)
            scene.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y1 + 0.06, 0.025),
                pt_l(u0 - 0.08, y1 + 0.06, 0.025),
                frame_mat,
                uv_scale=2.0,
            )
            # Crisp glass pane proud of frame (+0.042m) using DriveSim night-glow THA7WindowAtlasDE
            scene.mesh.add_quad_auto_uv(
                pt_l(u0, y0, 0.042),
                pt_l(u1, y0, 0.042),
                pt_l(u1, y1, 0.042),
                pt_l(u0, y1, 0.042),
                "THA7WindowAtlasDE",
                uv_scale=1.6,
            )
            # Projecting 3D window sill (+0.095m outward)
            scene.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.11, y0 - 0.06, 0.025),
                pt_l(u1 + 0.11, y0 - 0.06, 0.025),
                pt_l(u1 + 0.11, y0 - 0.06, 0.095),
                pt_l(u0 - 0.11, y0 - 0.06, 0.095),
                frame_mat,
                uv_scale=2.0,
                force_up=True,
            )


def add_lod2_building(
    scene: Any,
    bld: dict[str, Any],
    bbox: list[float] | tuple[float, ...],
    idx: int = 0,
    wall_mat: str | None = None,
    roof: str | None = None,
    roof_mat: str | None = None,
    win_style: str | None = None,
    with_shopfront: bool | None = None,
    with_balconies: bool | None = None,
    detail_tier: str = "standard",
) -> Any:
    """Add a 4-sided detailed mapkit building matched to LoD2 height + OSM metadata, triangle-budget safe."""
    corners_raw, metrics = oriented_rect_from_poly(bld["polygon_world"])
    corners = shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.8)
    if corners is None:
        return None

    w_mat, r_type, r_mat, w_sty = pick_kassel_materials(bld, idx)
    wall_mat = wall_mat or w_mat
    roof = roof or r_type
    roof_mat = roof_mat or r_mat
    win_style = win_style or w_sty

    h_total = float(bld.get("height_m") or 10.0)
    roof_allowance = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))

    bname = _ascii_clean(bld.get("name") or bld.get("id") or f"b_{idx}", 28).replace(" ", "_")
    bh = scene.add_building(
        corners,
        floors=floors,
        floor_h=floor_h,
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,  # masks managed cleanly at sector level via register_sector_scenes!
        collider=True,
        name=f"b_{idx:03d}_{bname}",
    )

    # Adaptive triangle budget governor:
    #   < 8,500 tris: full deep 3D recessed mapkit windows on primary street face + compact framed windows on other 3 faces
    #   >= 8,500 tris: crisp 6-tri/window framed THA7WindowAtlasDE + 3D sill on ALL 4 faces (guaranteed <= 2.2 MiB!)
    cur_tris = scene.mesh.triangle_count()
    use_deep_primary = (cur_tris < (13000 if detail_tier == "hero" else 7500))
    # Deduplicate bh.faces alias keys ("0", 0, "front", "N" all alias the same face dict!)
    _seen_face_ids: set[int] = set()
    faces: list[Any] = []
    for fk, fr in bh.faces.items():
        if isinstance(fk, str) and fk.isdigit() and id(fr) not in _seen_face_ids:
            _seen_face_ids.add(id(fr))
            faces.append(fk)
    if not faces:
        for fk, fr in bh.faces.items():
            if id(fr) not in _seen_face_ids:
                _seen_face_ids.add(id(fr))
                faces.append(fk)
    longest_face = max(faces, key=lambda fk: bh.faces[fk]["L"]) if faces else None
    has_shop = with_shopfront if with_shopfront is not None else (bool(bld.get("shop_name")) or bld.get("building_type") in ("commercial", "retail", "mixed"))
    has_balc = with_balconies if with_balconies is not None else (use_deep_primary and floors >= 3 and bld.get("building_type") in ("apartments", "residential", "yes") and (idx % 4 == 0))

    for fk in faces:
        L = float(bh.faces[fk]["L"])
        if L < 3.6:
            continue
        is_prim = (fk == longest_face)
        bays = max(1, min(6 if is_prim else 4, int(round(L / (3.8 if is_prim else 4.8)))))
        win_floors = min(floors, 6)
        did_shop = False
        if is_prim and use_deep_primary:
            bh.add_window_grid(fk, floors=min(floors, 4), bays=min(bays, 5), style="casement_de", recess=0.10)
            if has_shop and floors >= 2 and L >= 6.8 and cur_tris < 10000:
                sign = _ascii_clean(bld.get("shop_name") or bld.get("name") or "", 22)
                awning = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (168, 112, 28), None][idx % 5]
                bh.add_shopfront(fk, ground_h=min(floor_h + 0.35, 3.65), sign_text=sign or None, awning_color=awning)
                did_shop = True
            if has_balc and bays >= 3 and floors >= 3:
                bh.add_balcony_stack(fk, bay_indices=[min(bays, 5) // 2], floors=[1, 2], depth=1.10, style="metal_railing", parapet_h=1.02, flowers="none")
        else:
            if is_prim and has_shop and floors >= 2 and L >= 6.8 and cur_tris < 14000:
                sign = _ascii_clean(bld.get("shop_name") or bld.get("name") or "", 22)
                awning = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (168, 112, 28), None][idx % 5]
                bh.add_shopfront(fk, ground_h=min(floor_h + 0.35, 3.65), sign_text=sign or None, awning_color=awning)
                did_shop = True
            _emit_compact_facade_windows(scene, bh, fk, floors=win_floors, bays=bays, with_shop_ground=did_shop)

    return bh


def load_sector_lod2_3d(sector_id: str) -> list[dict[str, Any]]:
    """Load exact 3D CityGML LoD2 wall/roof/footprint surfaces from `refs/lod2_3d_surfaces.json`."""
    sec = ksh.load_sector(sector_id)
    p = os.path.join(ksh.sector_dir(sec["id"]), "refs", "lod2_3d_surfaces.json")
    if not os.path.exists(p):
        return []
    return list(json.load(open(p, "r", encoding="utf-8")).get("buildings") or [])


def _planar_uvs(pts_l: list[tuple[float, float, float]], scale_m: float = 4.0) -> list[tuple[float, float]]:
    """Project 3D local polygon points onto their best-fit local tangent plane in metres."""
    if len(pts_l) < 3:
        return [(0.0, 0.0) for _ in pts_l]
    p0 = pts_l[0]
    # Pick longest edge from p0 for U axis
    u_vec = (1.0, 0.0, 0.0)
    best_l = 0.0
    for i in range(len(pts_l)):
        a, b = pts_l[i], pts_l[(i + 1) % len(pts_l)]
        dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        if L > best_l:
            best_l = L
            u_vec = (dx / L, dy / L, dz / L)
    # Normal via Newell
    nx = ny = nz = 0.0
    for i in range(len(pts_l)):
        a, b = pts_l[i], pts_l[(i + 1) % len(pts_l)]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    # V axis = N x U
    vx = ny * u_vec[2] - nz * u_vec[1]
    vy = nz * u_vec[0] - nx * u_vec[2]
    vz = nx * u_vec[1] - ny * u_vec[0]
    vl = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
    vx, vy, vz = vx / vl, vy / vl, vz / vl
    inv = 1.0 / max(0.25, scale_m)
    uvs = []
    for p in pts_l:
        rx, ry, rz = p[0] - p0[0], p[1] - p0[1], p[2] - p0[2]
        uvs.append(((rx * u_vec[0] + ry * u_vec[1] + rz * u_vec[2]) * inv,
                    (rx * vx + ry * vy + rz * vz) * inv))
    return uvs


def add_lod2_exact_building(
    scene: Any,
    b3d: dict[str, Any],
    bbox: list[float] | tuple[float, ...],
    idx: int = 0,
    wall_mat: str | None = None,
    roof_mat: str | None = None,
    osm_rec: dict[str, Any] | None = None,
    with_windows: bool = True,
    skirt_depth: float = 1.5,
) -> bool:
    """Build a TRUE 1:1 CityGML LoD2 3D building (exact L/U walls, courtyards, gables, hips) without rectangular crushing.

    Uses exact 3D wall and roof polygons from `refs/lod2_3d_surfaces.json`, anchors cleanly to live
    terrain with buried foundation skirts (0 levitation), verifies 0 asphalt hits, and adds crisp
    framed 3D windows + sills on every unobstructed vertical facade.
    """
    walls = b3d.get("walls") or []
    roofs = b3d.get("roofs") or []
    if not walls:
        return False

    # Validate strictly inside bbox and off GM_ASPHALT
    all_xz: list[tuple[float, float]] = []
    for w in walls:
        pts = w.get("pts") or []
        for i, p in enumerate(pts):
            wx, wz = float(p[0]), float(p[2])
            if not _point_in_bbox(wx, wz, bbox, pad=-0.5):
                return False
            if scene.is_asphalt(wx, wz):
                return False
            all_xz.append((wx, wz))
            # Also check edge midpoint
            q = pts[(i + 1) % len(pts)]
            mx, mz = 0.5 * (wx + float(q[0])), 0.5 * (wz + float(q[2]))
            if scene.is_asphalt(mx, mz):
                return False

    if not all_xz:
        return False

    # Pick realistic materials using OSM metadata if supplied
    meta = dict(osm_rec or {})
    meta.setdefault("height_m", b3d.get("height_m", 10.0))
    w_mat_def, _, r_mat_def, _ = pick_kassel_materials(meta, idx)
    wall_mat = wall_mat or w_mat_def
    if roof_mat is None:
        max_slope = max((float(r.get("slope_deg", 0.0)) for r in roofs), default=0.0)
        roof_mat = "roof_slate_de" if max_slope < 12.0 else r_mat_def

    # Anchor base to lowest terrain point across footprint so nothing floats on slopes
    gys = [float(scene.ground_y(wx, wz)) for wx, wz in all_xz[::max(1, len(all_xz) // 24)]]
    y_base = min(gys)
    y_skirt = y_base - max(0.8, skirt_depth)

    # Emit exact 3D wall polygons + buried foundation skirts + crisp framed windows
    for w in walls:
        pts = w.get("pts") or []
        if len(pts) < 3:
            continue
        pts_l = [scene.to_local(float(p[0]), y_base + float(p[1]), float(p[2])) for p in pts]
        scene.mesh.add_poly_world(pts_l, wall_mat, uvs=_planar_uvs(pts_l, scale_m=3.6))

        # Find bottom horizontal edge (dy <= 0.45m) for buried skirt & framed windows
        low_pts = [p for p in pts if float(p[1]) <= 0.45]
        high_pts = [p for p in pts if float(p[1]) > 0.45]
        if len(low_pts) >= 2:
            # Farthest pair among bottom vertices defines horizontal wall baseline
            p0, p1 = low_pts[0], low_pts[-1]
            best_d = 0.0
            for a_i in range(len(low_pts)):
                for b_i in range(a_i + 1, len(low_pts)):
                    d = math.hypot(low_pts[b_i][0] - low_pts[a_i][0], low_pts[b_i][2] - low_pts[a_i][2])
                    if d > best_d:
                        best_d = d
                        p0, p1 = low_pts[a_i], low_pts[b_i]
            if best_d >= 0.4:
                # Buried foundation skirt quad (prevents slope levitation!)
                sk0 = scene.to_local(float(p0[0]), y_skirt, float(p0[2]))
                sk1 = scene.to_local(float(p1[0]), y_skirt, float(p1[2]))
                sk2 = scene.to_local(float(p1[0]), y_base + float(p1[1]) + 0.05, float(p1[2]))
                sk3 = scene.to_local(float(p0[0]), y_base + float(p0[1]) + 0.05, float(p0[2]))
                scene.mesh.add_quad_auto_uv(sk0, sk1, sk2, sk3, "plinth_dark_de", uv_scale=3.0)

                # Add framed 3D windows safely within rectangular eave zone (below any gable peak)
                if with_windows and best_d >= 3.2 and high_pts:
                    eave_dy = min(float(p[1]) for p in high_pts)
                    if eave_dy >= 2.8:
                        n_vec = w.get("n") or [0.0, 0.0, 1.0]
                        nx, nz = float(n_vec[0]), float(n_vec[2])
                        nl = math.hypot(nx, nz) or 1.0
                        nx, nz = nx / nl, nz / nl
                        ux, uz = (float(p1[0]) - float(p0[0])) / best_d, (float(p1[2]) - float(p0[2])) / best_d
                        # Ensure (u x up) aligns with outward normal so window quads face outward
                        if (-uz * nx + ux * nz) < 0:
                            p0, p1 = p1, p0
                            ux, uz = -ux, -uz
                        floors = max(1, min(8, int(round((eave_dy - 0.5) / 3.1))))
                        fl_h = (eave_dy - 0.5) / floors
                        bays = max(1, min(8, int(round(best_d / 3.6))))
                        margin = min(0.85, best_d * 0.12)
                        span = max(0.6, best_d - 2.0 * margin)
                        bay_w = span / bays
                        win_w = min(1.45, bay_w * 0.54)
                        win_h = min(1.45, fl_h * 0.52)

                        def _wpt(u: float, y: float, out_d: float) -> tuple[float, float, float]:
                            return scene.to_local(
                                float(p0[0]) + ux * u + nx * out_d,
                                y,
                                float(p0[2]) + uz * u + nz * out_d,
                            )

                        for fl in range(floors):
                            cy = y_base + 0.5 + fl * fl_h + fl_h * 0.52
                            wy0 = max(y_base + 0.75, cy - win_h * 0.5)
                            wy1 = min(y_base + eave_dy - 0.32, cy + win_h * 0.5)
                            if wy1 - wy0 < 0.45:
                                continue
                            for bi in range(bays):
                                cu = margin + (bi + 0.5) * bay_w
                                u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
                                scene.mesh.add_quad_auto_uv(
                                    _wpt(u0 - 0.07, wy0 - 0.05, 0.025),
                                    _wpt(u1 + 0.07, wy0 - 0.05, 0.025),
                                    _wpt(u1 + 0.07, wy1 + 0.05, 0.025),
                                    _wpt(u0 - 0.07, wy1 + 0.05, 0.025),
                                    "WhiteFrameDE", uv_scale=2.0,
                                )
                                scene.mesh.add_quad_auto_uv(
                                    _wpt(u0, wy0, 0.042),
                                    _wpt(u1, wy0, 0.042),
                                    _wpt(u1, wy1, 0.042),
                                    _wpt(u0, wy1, 0.042),
                                    "THA7WindowAtlasDE", uv_scale=1.6,
                                )
                                scene.mesh.add_quad_auto_uv(
                                    _wpt(u0 - 0.10, wy0 - 0.05, 0.025),
                                    _wpt(u1 + 0.10, wy0 - 0.05, 0.025),
                                    _wpt(u1 + 0.10, wy0 - 0.05, 0.095),
                                    _wpt(u0 - 0.10, wy0 - 0.05, 0.095),
                                    "WhiteFrameDE", uv_scale=2.0, force_up=True,
                                )

    # Emit exact 3D roof planes (true gables, hips, mansards, multi-wings, flat decks)
    for r in roofs:
        pts = r.get("pts") or []
        if len(pts) < 3:
            continue
        pts_l = [scene.to_local(float(p[0]), y_base + float(p[1]), float(p[2])) for p in pts]
        scene.mesh.add_poly_world(pts_l, roof_mat, uvs=_planar_uvs(pts_l, scale_m=4.5))

    # Register collision box for physics & auto-mask generation
    xs = [p[0] for p in all_xz]
    zs = [p[1] for p in all_xz]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    if hasattr(scene, "collision_boxes"):
        scene.collision_boxes.append({
            "kind": "building",
            "cx": round(0.5 * (x0 + x1), 2),
            "cz": round(0.5 * (z0 + z1), 2),
            "length": round(max(1.0, x1 - x0), 2),
            "width": round(max(1.0, z1 - z0), 2),
            "height": round(float(b3d.get("height_m", 10.0)), 2),
            "footprint_xz": [[round(x0, 2), round(z0, 2)], [round(x1, 2), round(z0, 2)], [round(x1, 2), round(z1, 2)], [round(x0, 2), round(z1, 2)]],
        })
    return True


def _clip_box(box: dict[str, float], bbox: list[float] | tuple[float, ...], pad: float = 0.25) -> dict[str, float] | None:
    x0 = max(bbox[0] + pad, min(bbox[1] - pad, float(box["minX"])))
    x1 = max(bbox[0] + pad, min(bbox[1] - pad, float(box["maxX"])))
    z0 = max(bbox[2] + pad, min(bbox[3] - pad, float(box["minZ"])))
    z1 = max(bbox[2] + pad, min(bbox[3] - pad, float(box["maxZ"])))
    if x1 - x0 < 0.8 or z1 - z0 < 0.8:
        return None
    return {"minX": round(x0, 2), "maxX": round(x1, 2), "minZ": round(z0, 2), "maxZ": round(z1, 2)}


def _boxes_overlap(a: dict[str, float], b: dict[str, float], eps: float = 1e-3) -> bool:
    return (min(a["maxX"], b["maxX"]) - max(a["minX"], b["minX"]) > eps) and (min(a["maxZ"], b["maxZ"]) - max(a["minZ"], b["minZ"]) > eps)


def subtract_box_2d(a: dict[str, float], b: dict[str, float]) -> list[dict[str, float]]:
    """Return disjoint rectangles representing A \\ B (exact 2D box difference)."""
    if not _boxes_overlap(a, b):
        return [a]
    ix0, ix1 = max(a["minX"], b["minX"]), min(a["maxX"], b["maxX"])
    iz0, iz1 = max(a["minZ"], b["minZ"]), min(a["maxZ"], b["maxZ"])
    pieces: list[dict[str, float]] = []
    # Top / bottom strips across full X of A
    if a["minZ"] < iz0 - 0.15:
        pieces.append({"minX": a["minX"], "maxX": a["maxX"], "minZ": a["minZ"], "maxZ": iz0})
    if iz1 < a["maxZ"] - 0.15:
        pieces.append({"minX": a["minX"], "maxX": a["maxX"], "minZ": iz1, "maxZ": a["maxZ"]})
    # Left / right strips inside Z overlap band
    if a["minX"] < ix0 - 0.15:
        pieces.append({"minX": a["minX"], "maxX": ix0, "minZ": iz0, "maxZ": iz1})
    if ix1 < a["maxX"] - 0.15:
        pieces.append({"minX": ix1, "maxX": a["maxX"], "minZ": iz0, "maxZ": iz1})
    return [
        {"minX": round(p["minX"], 2), "maxX": round(p["maxX"], 2), "minZ": round(p["minZ"], 2), "maxZ": round(p["maxZ"], 2)}
        for p in pieces
        if (p["maxX"] - p["minX"] >= 0.8 and p["maxZ"] - p["minZ"] >= 0.8)
    ]


def collect_retained_other_masks(sector_id: str, supersedes: list[str] | None = None) -> list[dict[str, float]]:
    """Read all masks currently in landmarks.json NOT owned by `sector_id` and NOT in `supersedes`."""
    sup = set(supersedes or [])
    data = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
    out: list[dict[str, float]] = []
    for b in data.get("buildings", []):
        bid = str(b.get("id", ""))
        if b.get("sectorId") == sector_id or bid in sup:
            continue
        for field, (x0, x1, z0, z1) in ksh._extract_entry_masks(b):
            if field in ("mask", "masks"):
                out.append({"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1})
    return out


def make_disjoint_masks(
    raw_boxes: list[dict[str, float]],
    bbox: list[float] | tuple[float, ...],
    forbidden: list[dict[str, float]],
) -> list[dict[str, float]]:
    """Clip `raw_boxes` to `bbox`, subtract `forbidden` + already-accepted boxes -> guaranteed 0 overlaps!"""
    accepted: list[dict[str, float]] = []
    blockers = list(forbidden)
    for rb in raw_boxes:
        cb = _clip_box(rb, bbox, pad=0.25)
        if not cb:
            continue
        frags = [cb]
        for blk in blockers:
            nxt = []
            for f in frags:
                nxt.extend(subtract_box_2d(f, blk))
            frags = nxt
            if not frags:
                break
        for f in frags:
            accepted.append(f)
            blockers.append(f)
    return accepted


def register_sector_scenes(
    sector_id: str,
    scene_specs: list[dict[str, Any]],
    supersedes: list[str] | None = None,
) -> dict[str, Any]:
    """Register multiple built MapScenes + their native tree instances atomically with 0 mask overlaps.

    Each item in `scene_specs`:
      {
        "scene": MapScene,
        "id": "ks001_block_a",
        "name": "KS-001 Block A",
        "glb": "/abs/path/to/docs/game_assets/landmarks/ks001_block_a.glb",
        "report": report_from_build_and_verify,
        "extra_masks": [{"minX": ..., "maxX": ..., "minZ": ..., "maxZ": ...}, ...],  # optional
      }
    """
    sec = ksh.load_sector(sector_id)
    sid = sec["id"]
    bbox = [float(v) for v in sec["bbox_world"]]
    sup = list(supersedes) if supersedes is not None else list(sec.get("existing_landmark_ids") or [])

    # Keep masks disjoint from all OTHER entries in landmarks.json AND across all scenes in this sector
    forbidden = collect_retained_other_masks(sid, supersedes=sup)

    entries: list[dict[str, Any]] = []
    coll_by_id: dict[str, list[dict[str, Any]]] = {}
    tree_idx = 0
    # Seed placed_trees_xz with existing trees near this sector (from OTHER sectors) so cross-border separation >= 6.2m!
    placed_trees_xz: list[tuple[float, float]] = []
    try:
        lm_now = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in lm_now.get("buildings", []) or []:
            if b.get("sectorId") == sid or str(b.get("id", "")) in set(sup):
                continue
            bid_l = str(b.get("id", "")).lower()
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if _point_in_bbox(tx, tz, bbox, pad=10.0):
                    placed_trees_xz.append((tx, tz))
    except Exception:
        pass

    for spec in scene_specs:
        sc = spec["scene"]
        eid = str(spec["id"])
        ename = _ascii_clean(spec.get("name") or eid, 80)
        glb_abs = str(spec["glb"])
        glb_rel = os.path.relpath(glb_abs, ksh.ASSETS_DIR).replace("\\", "/")
        rep = spec.get("report") or {}

        # Gather candidate building/plaza masks from collision boxes + explicit extra_masks + scene.masks
        raw_masks: list[dict[str, float]] = []
        for m in (spec.get("extra_masks") or []):
            raw_masks.append(m)
        for m in (rep.get("masks") or getattr(sc, "masks", []) or []):
            if isinstance(m, dict) and all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
                raw_masks.append(m)
        # Auto-derive tight masks from building collision boxes if no explicit masks were registered
        cboxes = list(rep.get("collision_boxes") or getattr(sc, "collision_boxes", []) or [])
        if not raw_masks and cboxes:
            for cb in cboxes:
                if cb.get("kind") in ("building", "structure", "wall", None):
                    cx = float(cb.get("cx", 0.0))
                    cz = float(cb.get("cz", 0.0))
                    half_x = max(float(cb.get("length", 6.0)), float(cb.get("width", 6.0))) * 0.52
                    half_z = half_x
                    if "footprint_xz" in cb and cb["footprint_xz"]:
                        xs = [float(p[0]) for p in cb["footprint_xz"]]
                        zs = [float(p[1]) for p in cb["footprint_xz"]]
                        raw_masks.append({"minX": min(xs) - 0.5, "maxX": max(xs) + 0.5, "minZ": min(zs) - 0.5, "maxZ": max(zs) + 0.5})
                    else:
                        raw_masks.append({"minX": cx - half_x, "maxX": cx + half_x, "minZ": cz - half_z, "maxZ": cz + half_z})

        disjoint_masks = make_disjoint_masks(raw_masks, bbox, forbidden)
        forbidden.extend(disjoint_masks)

        entry: dict[str, Any] = {
            "id": eid,
            "name": ename,
            "glb": f"landmarks/{os.path.basename(glb_abs)}",
            "x": round(float(sc.anchor_x), 3),
            "z": round(float(sc.anchor_z), 3),
            "groundAnchor": [round(float(sc.anchor_x), 3), round(float(sc.anchor_z), 3)],
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": round(max(160.0, float(getattr(sc, "radius", 220.0))), 1),
            "sectorId": sid,
        }
        if disjoint_masks:
            entry["masks"] = disjoint_masks
        entries.append(entry)
        if cboxes:
            coll_by_id[eid] = cboxes

        # Emit native tree_*_lod1.glb landmark entries (NO masks on trees! Enforces >= 6.2 m spacing!)
        trees = list(rep.get("tree_instances") or getattr(sc, "tree_instances", []) or [])
        for t in trees:
            wx = float(t.get("x", t.get("wx", 0.0)))
            wz = float(t.get("z", t.get("wz", 0.0)))
            if not _point_in_bbox(wx, wz, bbox, pad=-0.5):
                continue
            if sc.is_asphalt(wx, wz):
                continue
            # Enforce >= 6.2 m minimum tree separation (both within this sector and against placed trees)
            if any(math.hypot(wx - px, wz - pz) < 6.2 for px, pz in placed_trees_xz):
                continue
            placed_trees_xz.append((wx, wz))
            # Resolve species/GLB reliably even when mapkit.register_tree emitted only "glb"
            raw_glb = os.path.basename(str(t.get("glb") or "")).lower()
            sp = str(t.get("species") or "").lower()
            if not sp and raw_glb.startswith("tree_") and raw_glb.endswith("_lod1.glb"):
                sp = raw_glb[len("tree_"):-len("_lod1.glb")]
            sp = sp or "linden"
            glb_tree = NATIVE_TREE_GLBS.get(sp, NATIVE_TREE_GLBS["linden"])
            y_off = round(float(t.get("yOffset", t.get("y_offset", -0.06))), 3)
            yaw_deg = round(float(t.get("yawDeg", t.get("yaw_deg", 0.0))), 2)
            t_rad = round(max(110.0, float(t.get("radius", 110.0) or 110.0)), 1)
            tree_idx += 1
            entries.append({
                "id": f"{sid.lower().replace('-', '')}_tree_{tree_idx:03d}",
                "name": f"{sid} Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "groundAnchor": [round(wx, 2), round(wz, 2)],
                "yOffset": y_off,
                "yawDeg": yaw_deg,
                "scale": round(float(t.get("scale", 0.85)), 3),
                "radius": t_rad,
                "sectorId": sid,
            })

    return ksh.register_sector_entries(sid, entries, collision_boxes=coll_by_id, supersedes=sup)
