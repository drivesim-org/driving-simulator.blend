#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract exact 3D CityGML LoD2 wall, roof, and footprint polygons for all 100
Kassel v400 sectors from the cached Hesse HVBG INSPIRE WFS `.gml` files.

Preserves true 1:1 L/U-shapes, courtyards, building wings, gables, hips,
mansards, and exact 3D wall/roof faces instead of flattening to convex hulls
or 4-corner rectangles.

Output per sector: `<sdir>/refs/lod2_3d_surfaces.json` (written atomically).
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import fetch_sector_refs as fsr  # exact DriveSim UTM32N latlon_to_world


def _poly_normal_world(pts_w: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    """Compute Newell's method unit normal in DriveSim (x=east, y=up, z=south)."""
    nx = ny = nz = 0.0
    n = len(pts_w)
    if n < 3:
        return (0.0, 1.0, 0.0)
    for i in range(n):
        x1, y1, z1 = pts_w[i]
        x2, y2, z2 = pts_w[(i + 1) % n]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    L = math.sqrt(nx * nx + ny * ny + nz * nz)
    if L < 1e-9:
        return (0.0, 1.0, 0.0)
    return (nx / L, ny / L, nz / L)


def _poly_area_3d(pts_w: list[tuple[float, float, float]]) -> float:
    n = len(pts_w)
    if n < 3:
        return 0.0
    x0, y0, z0 = pts_w[0]
    ax = ay = az = 0.0
    for i in range(1, n - 1):
        ux, uy, uz = pts_w[i][0] - x0, pts_w[i][1] - y0, pts_w[i][2] - z0
        vx, vy, vz = pts_w[i + 1][0] - x0, pts_w[i + 1][1] - y0, pts_w[i + 1][2] - z0
        ax += uy * vz - uz * vy
        ay += uz * vx - ux * vz
        az += ux * vy - uy * vx
    return 0.5 * math.sqrt(ax * ax + ay * ay + az * az)


def _dedup_ring(pts: list[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
    if not pts:
        return []
    out = [pts[0]]
    for p in pts[1:]:
        q = out[-1]
        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 > 1e-6:
            out.append(p)
    if len(out) > 1:
        p, q = out[-1], out[0]
        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 <= 1e-6:
            out.pop()
    return out


def parse_gml_3d_buildings(gml_path: Path, bbox_world: list[float] | None = None) -> list[dict[str, Any]]:
    raw = gml_path.read_bytes()
    root = ET.fromstring(raw)
    members = [c for c in root if c.tag.endswith("member")]
    buildings: list[dict[str, Any]] = []

    for mem in members:
        bldg_el = next((c for c in mem if c.tag.endswith("Building")), None)
        if bldg_el is None:
            continue

        bid = bldg_el.attrib.get("{http://www.opengis.net/gml/3.2}id")
        name = None
        heights: list[float] = []
        raw_polys: list[list[tuple[float, float, float]]] = []

        for el in bldg_el.iter():
            local = el.tag.split("}")[-1]
            if local == "name" and el.text and not name:
                name = el.text.strip()
            elif local == "value" and el.attrib.get("uom") == "m" and el.text:
                try:
                    heights.append(float(el.text))
                except ValueError:
                    pass
            elif local == "Polygon":
                # Grab exterior LinearRing posList
                ext = next((c for c in el if c.tag.endswith("exterior")), el)
                pl_el = next((c for c in ext.iter() if c.tag.endswith("posList") and c.text), None)
                if pl_el is None or not pl_el.text:
                    continue
                toks = pl_el.text.split()
                if len(toks) < 9:
                    continue
                ring: list[tuple[float, float, float]] = []
                for i in range(0, len(toks) - 2, 3):
                    try:
                        lon_i = float(toks[i])
                        lat_i = float(toks[i + 1])
                        z_i = float(toks[i + 2])
                    except ValueError:
                        continue
                    if 50.0 < lat_i < 53.0 and 8.0 < lon_i < 11.0:
                        wx, wz = fsr.latlon_to_world(lat_i, lon_i)
                        ring.append((wx, z_i, wz))  # (x=east, y=asl_m, z=south)
                ring = _dedup_ring(ring)
                if len(ring) >= 3:
                    raw_polys.append(ring)

        if not raw_polys:
            continue
        if not bid:
            bid = f"lod2_{len(buildings)}"

        all_pts = [p for ring in raw_polys for p in ring]
        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        zs = [p[2] for p in all_pts]
        cx = 0.5 * (min(xs) + max(xs))
        cz = 0.5 * (min(zs) + max(zs))
        if bbox_world is not None:
            if not (bbox_world[0] - 8.0 <= cx <= bbox_world[1] + 8.0 and bbox_world[2] - 8.0 <= cz <= bbox_world[3] + 8.0):
                continue

        z_min = min(ys)
        z_max = max(ys)
        h_above = max(heights) if heights else max(0.0, z_max - z_min)
        ground_z = z_min

        walls: list[dict[str, Any]] = []
        roofs: list[dict[str, Any]] = []
        ground_polys: list[list[list[float]]] = []

        for ring in raw_polys:
            area = _poly_area_3d(ring)
            if area < 0.25:
                continue
            nx, ny, nz = _poly_normal_world(ring)
            ry_min = min(p[1] for p in ring)
            ry_max = max(p[1] for p in ring)
            pts_rel = [[round(p[0], 3), round(p[1] - ground_z, 3), round(p[2], 3)] for p in ring]
            if abs(ny) < 0.25:
                # Vertical wall surface
                walls.append({
                    "pts": pts_rel,
                    "n": [round(nx, 4), round(ny, 4), round(nz, 4)],
                    "area_m2": round(area, 2),
                })
            elif (ry_max - ry_min) < 0.20 and (ry_min - ground_z) < 0.40:
                # Ground footprint polygon (exact non-convex footprint!)
                ground_polys.append([[round(p[0], 3), round(p[2], 3)] for p in ring])
            else:
                # Roof surface (sloped or flat upper deck)
                if ny < 0:
                    pts_rel = list(reversed(pts_rel))
                    nx, ny, nz = -nx, -ny, -nz
                roofs.append({
                    "pts": pts_rel,
                    "n": [round(nx, 4), round(ny, 4), round(nz, 4)],
                    "area_m2": round(area, 2),
                    "slope_deg": round(math.degrees(math.acos(max(-1.0, min(1.0, ny)))), 1),
                })

        buildings.append({
            "id": str(bid),
            "name": name,
            "cx": round(cx, 2),
            "cz": round(cz, 2),
            "ground_z_asl": round(ground_z, 2),
            "roof_z_asl": round(z_max, 2),
            "height_m": round(max(h_above, z_max - z_min), 2),
            "bbox_xz": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
            "ground_polys": ground_polys,
            "walls": walls,
            "roofs": roofs,
        })

    return buildings


def process_sector(sec: dict[str, Any]) -> dict[str, Any]:
    sid = sec["id"]
    sdir = ROOT_DIR / "sectors" / sid
    cache_dir = sdir / "refs" / ".cache"
    gmls = sorted(cache_dir.glob("lod2_*.gml"), key=lambda p: p.stat().st_size, reverse=True) if cache_dir.exists() else []
    if not gmls:
        return {"sector": sid, "ok": False, "reason": "no_gml"}
    gml_path = gmls[0]
    bbox = [float(v) for v in sec["bbox_world"]]
    bldgs = parse_gml_3d_buildings(gml_path, bbox_world=bbox)
    total_walls = sum(len(b["walls"]) for b in bldgs)
    total_roofs = sum(len(b["roofs"]) for b in bldgs)
    total_gnd = sum(len(b["ground_polys"]) for b in bldgs)

    payload = {
        "sector_id": sid,
        "source": "HVBG Hessen INSPIRE-WFS HE Gebaeude 3D LoD2 (exact 3D Wall/Roof/Ground MultiSurface)",
        "license": "Datenlizenz Deutschland - Zero - Version 2.0 (dl-de-zero-2.0)",
        "gml_file": gml_path.name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "building_count": len(bldgs),
        "total_wall_faces": total_walls,
        "total_roof_faces": total_roofs,
        "total_ground_polys": total_gnd,
        "truncated_at_180": len(bldgs) >= 175,
        "buildings": bldgs,
    }
    out_path = sdir / "refs" / "lod2_3d_surfaces.json"
    tmp_path = out_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp_path, out_path)
    return {
        "sector": sid,
        "ok": True,
        "buildings": len(bldgs),
        "walls": total_walls,
        "roofs": total_roofs,
        "ground": total_gnd,
        "hit_180_cap": len(bldgs) >= 175,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract exact 3D LoD2 wall/roof polygons for Kassel v400 sectors")
    ap.add_argument("--sector", default="", help="Single sector ID (e.g. KS-001), or empty for all 100")
    args = ap.parse_args()

    defs = json.loads((ROOT_DIR / "kassel_100_sectors.json").read_text(encoding="utf-8"))
    sectors = defs.get("sectors", defs) if isinstance(defs, dict) else defs
    if args.sector:
        sectors = [s for s in sectors if s["id"] == args.sector]

    ok_n = 0
    tot_b = tot_w = tot_r = 0
    capped = []
    missing = []
    for sec in sectors:
        res = process_sector(sec)
        if res["ok"]:
            ok_n += 1
            tot_b += res["buildings"]
            tot_w += res["walls"]
            tot_r += res["roofs"]
            if res["hit_180_cap"]:
                capped.append(res["sector"])
        else:
            missing.append(res["sector"])

    print(f"Extracted 3D LoD2 surfaces for {ok_n}/{len(sectors)} sectors:")
    print(f"  Total buildings: {tot_b:,} | Exact 3D wall faces: {tot_w:,} | Exact 3D roof faces: {tot_r:,}")
    print(f"  Missing GML: {len(missing)} {missing[:10]}")
    print(f"  Sectors hitting old 180-building WFS cap: {len(capped)} {capped[:20]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
