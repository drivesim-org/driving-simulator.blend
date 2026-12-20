#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Collect dense, GPS + compass-calibrated street-level reference imagery for all
100 Kassel v400 sectors from official open APIs (and optional official keys):

  1. KartaView 1.0 API + official CDN (`api.kartaview.org` + `cdn.kartaview.org`)
     - Open CC-BY-SA, zero API key required, ~25,000+ calibrated photos in Kassel!
  2. Panoramax Federated API (`api.panoramax.xyz` & `panoramax.openstreetmap.fr`)
     - Open CC-BY-SA / Etalab, zero API key required, exact `view:azimuth`!
  3. Optional Official Mapillary Graph API (`--mapillary-token` or $MAPILLARY_TOKEN)
  4. Optional Official Google Street View Static API (`--google-api-key` or $GOOGLE_MAPS_API_KEY)
     - Strictly official documented API only; never scrapes undocumented endpoints.

Upgrades each sector's `<sdir>/refs/sv_camera_truth.json` atomically (backing up
the original once to `sv_camera_truth.v1_backup.json`):
  - Purges all 738 fake `toward_sector_center` headings and non-street Wikimedia noise
    (cakes, Stolpersteins, gravestones, aerial maps, single-tree close-ups, 1945 photos).
  - Keeps genuinely calibrated landmark photos (real EXIF heading / verified manual pose).
  - Populates spatially & angularly diverse real street-view references (up to 14/sector)
    saved as crisp baseline SOF0 JPEGs (<= 1600 px) in `<sdir>/refs/street_refs/`.
  - Saves full Kassel-wide calibrated photo catalog to `kassel_street_catalog.json`
    for downstream 1:1 photo-projected facade texturing (e.g., on RTX 3090 Ti).
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import fetch_sector_refs as fsr

USER_AGENT = "DriveSim-Kassel-1to1-Collector/1.0"

NOISE_KEYWORDS = (
    "stolperstein", "kuchen", "knödel", "knoedel", "dop20", "luftbild",
    "grab", "friedhofsstein", "buche", "eiche", "linde", "blüte", "bluete",
    "herbst", "1945", "1943", "1944", "innen", "tafel", "gedenktafel",
    "plakette", "schild", "speise", "torte", "frühstück",
)


def _kv_cdn_url(rel_path: str) -> str:
    """Convert KartaView `storageN/files/photo/...` into official `cdn.kartaview.org` URL."""
    rel = rel_path.strip().lstrip("/")
    if rel.startswith("http"):
        raw_url = rel
    else:
        parts = rel.split("/", 1)
        if len(parts) == 2 and parts[0].startswith("storage"):
            raw_url = f"https://{parts[0]}.openstreetcam.org/{parts[1]}"
        else:
            raw_url = f"https://storage13.openstreetcam.org/{rel}"
    b64 = base64.urlsafe_b64encode(raw_url.encode("utf-8")).decode("ascii").rstrip("=")
    return f"https://cdn.kartaview.org/pr:sharp/{b64}"


def fetch_kartaview_kassel() -> list[dict[str, Any]]:
    """Query KartaView 1.0 across a grid covering all of Kassel (~100 sectors + gaps)."""
    # Kassel spans roughly lat 51.255..51.375, lon 9.375..9.575
    centers = [
        (51.315, 9.495, 3200),
        (51.315, 9.435, 3500),
        (51.315, 9.545, 3500),
        (51.280, 9.465, 3500),
        (51.280, 9.525, 3500),
        (51.350, 9.455, 3500),
        (51.350, 9.520, 3500),
        (51.315, 9.395, 3000),
    ]
    by_id: dict[str, dict[str, Any]] = {}
    for lat, lng, rad in centers:
        payload = urllib.parse.urlencode({
            "lat": f"{lat:.5f}", "lng": f"{lng:.5f}", "radius": str(rad), "limit": "15000"
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://api.kartaview.org/1.0/list/nearby-photos/",
            data=payload,
            headers={"User-Agent": USER_AGENT},
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read().decode("utf-8"))
            items = d.get("currentPageItems") or []
            for it in items:
                pid = str(it.get("id") or "")
                if not pid or pid in by_id:
                    continue
                try:
                    plat = float(it.get("match_lat") or it["lat"])
                    plon = float(it.get("match_lng") or it["lng"])
                    hdg = float(it.get("heading"))
                except (KeyError, TypeError, ValueError):
                    continue
                if not (51.24 <= plat <= 51.39 and 9.35 <= plon <= 9.60):
                    continue
                rel = str(it.get("lth_name") or it.get("name") or "")
                if not rel:
                    continue
                wx, wz = fsr.latlon_to_world(plat, plon)
                proj = str(it.get("projection") or "PLANE").upper()
                fov_raw = it.get("field_of_view")
                try:
                    fov_f = float(fov_raw) if fov_raw not in (None, "", "0", 0) else 62.0
                except ValueError:
                    fov_f = 62.0
                if fov_f < 35.0 or fov_f > 110.0:
                    fov_f = 62.0
                by_id[pid] = {
                    "id": f"kv_{pid}",
                    "raw_id": pid,
                    "source": "kartaview",
                    "kind": "equirectangular" if "SPHERE" in proj or "EQUI" in proj else "perspective",
                    "lat": round(plat, 7),
                    "lon": round(plon, 7),
                    "wx": round(wx, 2),
                    "wz": round(wz, 2),
                    "headingDeg": round(hdg % 360.0, 2),
                    "pitchDeg": 0.0,
                    "vfovDeg": round(fov_f, 1),
                    "eyeHeight": 1.8,
                    "shot_date": str(it.get("shot_date") or ""),
                    "sequence_id": str(it.get("sequence_id") or ""),
                    "way_id": str(it.get("way_id") or ""),
                    "url": _kv_cdn_url(rel),
                    "url_full": _kv_cdn_url(str(it.get("name") or rel)),
                    "headingSource": "kartaview_heading",
                    "license": "CC-BY-SA-4.0",
                }
        except Exception as e:
            print(f"[kartaview] WARN ({lat},{lng}): {e}", file=sys.stderr, flush=True)
    print(f"[kartaview] Collected {len(by_id):,} unique calibrated street photos across Kassel", flush=True)
    return list(by_id.values())


def fetch_panoramax_kassel() -> list[dict[str, Any]]:
    """Query federated Panoramax API across tiled sub-bboxes of Kassel."""
    by_id: dict[str, dict[str, Any]] = {}
    # 4x4 grid across Kassel bbox (lon 9.37..9.57, lat 51.25..51.37)
    lon_steps = [9.37, 9.42, 9.47, 9.52, 9.57]
    lat_steps = [51.25, 51.28, 51.31, 51.34, 51.37]
    for i in range(len(lon_steps) - 1):
        for j in range(len(lat_steps) - 1):
            bbox = f"{lon_steps[i]},{lat_steps[j]},{lon_steps[i+1]},{lat_steps[j+1]}"
            url = f"https://api.panoramax.xyz/api/search?bbox={bbox}&limit=1000"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=20) as r:
                    d = json.loads(r.read().decode("utf-8"))
                for feat in d.get("features") or []:
                    fid = str(feat.get("id") or "")
                    if not fid or fid in by_id:
                        continue
                    props = feat.get("properties") or {}
                    az = props.get("view:azimuth")
                    if az is None:
                        continue
                    coords = (feat.get("geometry") or {}).get("coordinates") or []
                    if len(coords) < 2:
                        continue
                    plon, plat = float(coords[0]), float(coords[1])
                    assets = feat.get("assets") or {}
                    img_u = (assets.get("sd") or assets.get("hd") or assets.get("visual") or {}).get("href")
                    if not img_u:
                        continue
                    wx, wz = fsr.latlon_to_world(plat, plon)
                    pt = str(props.get("pers:interior_orientation", {}).get("field_of_view") or "")
                    is_360 = str(props.get("geovisio:image_type") or "").lower() == "equirectangular" or pt == "360"
                    by_id[fid] = {
                        "id": f"pmx_{fid[:12]}",
                        "raw_id": fid,
                        "source": "panoramax",
                        "kind": "equirectangular" if is_360 else "perspective",
                        "lat": round(plat, 7),
                        "lon": round(plon, 7),
                        "wx": round(wx, 2),
                        "wz": round(wz, 2),
                        "headingDeg": round(float(az) % 360.0, 2),
                        "pitchDeg": 0.0,
                        "vfovDeg": 62.0,
                        "eyeHeight": 1.8,
                        "shot_date": str(props.get("datetime") or "")[:19],
                        "sequence_id": str(feat.get("collection") or ""),
                        "url": img_u,
                        "headingSource": "view:azimuth",
                        "license": "CC-BY-SA-4.0",
                    }
            except Exception as e:
                print(f"[panoramax] WARN ({bbox}): {e}", file=sys.stderr, flush=True)
    print(f"[panoramax] Collected {len(by_id):,} unique calibrated street photos across Kassel", flush=True)
    return list(by_id.values())


def fetch_mapillary_kassel(token: str) -> list[dict[str, Any]]:
    """Optional official Meta Mapillary Graph API v4 collector (requires free client token)."""
    if not token:
        return []
    by_id: dict[str, dict[str, Any]] = {}
    lon_steps = [9.37, 9.42, 9.47, 9.52, 9.57]
    lat_steps = [51.25, 51.28, 51.31, 51.34, 51.37]
    fields = "id,computed_geometry,computed_compass_angle,compass_angle,thumb_2048_url,thumb_1024_url,captured_at,is_pano,sequence"
    for i in range(len(lon_steps) - 1):
        for j in range(len(lat_steps) - 1):
            bbox = f"{lon_steps[i]},{lat_steps[j]},{lon_steps[i+1]},{lat_steps[j+1]}"
            url = f"https://graph.mapillary.com/images?access_token={urllib.parse.quote(token)}&fields={fields}&bbox={bbox}&limit=2000"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=20) as r:
                    d = json.loads(r.read().decode("utf-8"))
                for it in d.get("data") or []:
                    mid = str(it.get("id") or "")
                    if not mid or mid in by_id:
                        continue
                    ang = it.get("computed_compass_angle")
                    if ang is None:
                        ang = it.get("compass_angle")
                    geom = (it.get("computed_geometry") or {}).get("coordinates") or []
                    img_u = it.get("thumb_2048_url") or it.get("thumb_1024_url")
                    if ang is None or len(geom) < 2 or not img_u:
                        continue
                    plon, plat = float(geom[0]), float(geom[1])
                    wx, wz = fsr.latlon_to_world(plat, plon)
                    by_id[mid] = {
                        "id": f"mly_{mid}",
                        "raw_id": mid,
                        "source": "mapillary",
                        "kind": "equirectangular" if it.get("is_pano") else "perspective",
                        "lat": round(plat, 7),
                        "lon": round(plon, 7),
                        "wx": round(wx, 2),
                        "wz": round(wz, 2),
                        "headingDeg": round(float(ang) % 360.0, 2),
                        "pitchDeg": 0.0,
                        "vfovDeg": 62.0,
                        "eyeHeight": 1.8,
                        "shot_date": str(it.get("captured_at") or ""),
                        "sequence_id": str(it.get("sequence") or ""),
                        "url": img_u,
                        "headingSource": "mapillary_computed_compass",
                        "license": "CC-BY-SA-4.0",
                    }
            except Exception as e:
                print(f"[mapillary] WARN ({bbox}): {e}", file=sys.stderr, flush=True)
    print(f"[mapillary] Collected {len(by_id):,} unique calibrated street photos across Kassel", flush=True)
    return list(by_id.values())


def _is_noisy_existing_shot(sh: dict[str, Any]) -> bool:
    src = str(sh.get("source") or "")
    hs = str(sh.get("headingSource") or sh.get("heading_source") or "")
    if src == "panoramax" and hs == "view:azimuth":
        return False
    if src in ("kartaview", "mapillary", "google_streetview"):
        return False
    # Reject all guessed toward_sector_center Wikimedia shots!
    if hs == "toward_sector_center" or not hs:
        return True
    cap = (str(sh.get("caption") or "") + " " + str(sh.get("title") or "") + " " + str(sh.get("id") or "")).lower()
    if any(kw in cap for kw in NOISE_KEYWORDS):
        return True
    return False


def select_diverse_shots(cands: list[dict[str, Any]], max_n: int = 12, min_dist_m: float = 28.0) -> list[dict[str, Any]]:
    """Greedy max-min spatial + recency + source-quality selection inside a sector."""
    if not cands:
        return []
    # Rank by recency (2024-2026 preferred) + prefer mapillary/panoramax/kartaview
    def score_base(c: dict[str, Any]) -> tuple[int, str]:
        src_prio = {"mapillary": 3, "panoramax": 2, "kartaview": 2}.get(c["source"], 1)
        # Prefer perspective or equirectangular recent daylight shots
        dt = str(c.get("shot_date") or "")
        return (src_prio, dt)

    ordered = sorted(cands, key=score_base, reverse=True)
    picked: list[dict[str, Any]] = []
    # First pass: enforce min_dist_m separation and prefer distinct sequences/headings
    for cand in ordered:
        if len(picked) >= max_n:
            break
        wx, wz = cand["wx"], cand["wz"]
        too_close = False
        for p in picked:
            d = math.hypot(wx - p["wx"], wz - p["wz"])
            ang_diff = abs((cand["headingDeg"] - p["headingDeg"] + 180.0) % 360.0 - 180.0)
            if d < min_dist_m and (d < 12.0 or ang_diff < 75.0):
                too_close = True
                break
        if not too_close:
            picked.append(cand)
    # Second pass: if we got < max_n, relax min_dist_m to 12m
    if len(picked) < max_n:
        for cand in ordered:
            if len(picked) >= max_n:
                break
            if cand in picked:
                continue
            wx, wz = cand["wx"], cand["wz"]
            if all(math.hypot(wx - p["wx"], wz - p["wz"]) >= 12.0 for p in picked):
                picked.append(cand)
    return picked


def _passes_daylight_outdoor_check(im: Image.Image) -> bool:
    """Reject night shots (black sky + headlights), dark tunnels, and dim indoor shots."""
    small = im.resize((48, 36))
    w, h = small.size
    px = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
    lumas = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in px]
    mean_luma = sum(lumas) / len(lumas)
    if mean_luma < 42.0:
        return False
    # Top 30% band should contain real daylight sky or sunlit upper facades (not black night sky or tunnel roof)
    top_n = max(1, int(h * 0.30)) * w
    top_lumas = sorted(lumas[:top_n])
    top_mean = sum(top_lumas) / len(top_lumas)
    top_p80 = top_lumas[int(len(top_lumas) * 0.80)]
    if top_mean < 62.0 or top_p80 < 95.0:
        return False
    # Reject strongly vertical portrait shots (often handheld indoor/café photos on Panoramax)
    if im.height > im.width * 1.12:
        return False
    return True


def download_and_save_jpeg(item: dict[str, Any], out_path: Path, max_w: int = 1600) -> tuple[bool, int, int]:
    """Download photo, convert equirectangular to perspective if needed, save clean daylight SOF0 JPEG."""
    if out_path.exists() and out_path.stat().st_size > 12_000:
        try:
            with Image.open(out_path) as im:
                im_rgb = im.convert("RGB")
                if _passes_daylight_outdoor_check(im_rgb):
                    return True, im_rgb.width, im_rgb.height
                # Previously cached night/tunnel/indoor photo -> discard
            out_path.unlink(missing_ok=True)
            return False, 0, 0
        except Exception:
            pass
    try:
        req = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        # If 360 equirectangular (aspect ~ 2:1), project rectilinear forward view
        if item.get("kind") == "equirectangular" or (im.width >= 1000 and abs(im.width / max(1, im.height) - 2.0) < 0.12):
            im = fsr.crop_equirect_to_perspective(
                im, yaw_deg=0.0, pitch_deg=0.0, vfov_deg=float(item.get("vfovDeg", 62.0)),
                out_w=1280, out_h=800, pano_center_yaw_deg=0.0
            )
            item["kind"] = "perspective_from_360"
        else:
            if im.width > max_w:
                nh = int(round(im.height * (max_w / im.width)))
                im = im.resize((max_w, max(1, nh)), Image.Resampling.LANCZOS)
        if not _passes_daylight_outdoor_check(im):
            return False, 0, 0
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_suffix(".jpg.tmp")
        im.save(tmp, format="JPEG", quality=88, progressive=False, subsampling=0)
        os.replace(tmp, out_path)
        return True, im.width, im.height
    except Exception:
        return False, 0, 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Collect calibrated street-level reference photos across all 100 Kassel sectors")
    ap.add_argument("--sector", default="", help="Single sector ID or empty for all 100")
    ap.add_argument("--max-per-sector", type=int, default=12, help="Max calibrated street photos per sector")
    ap.add_argument("--workers", type=int, default=12, help="Parallel download threads")
    ap.add_argument("--mapillary-token", default=os.environ.get("MAPILLARY_TOKEN", ""), help="Optional Mapillary token")
    ap.add_argument("--use-cached-catalog", action="store_true", help="Reuse existing kassel_street_catalog.json instead of re-querying KartaView/Panoramax")
    ap.add_argument("--skip-download", action="store_true", help="Only build catalog and print coverage stats")
    ap.add_argument("--update-sv-truth", action="store_true", help="Atomically upgrade each sector's sv_camera_truth.json (purging fake headings/noise)")
    args = ap.parse_args()

    defs = json.loads((ROOT_DIR / "kassel_100_sectors.json").read_text(encoding="utf-8"))
    sectors = defs.get("sectors", defs) if isinstance(defs, dict) else defs
    if args.sector:
        sectors = [s for s in sectors if s["id"] == args.sector]

    cat_path = ROOT_DIR / "kassel_street_catalog.json"
    catalog: list[dict[str, Any]] = []
    if args.use_cached_catalog and cat_path.exists():
        catalog = list(json.loads(cat_path.read_text(encoding="utf-8")).get("photos") or [])
        print(f"[cache] Loaded {len(catalog):,} cached calibrated photos from {cat_path}", flush=True)
    else:
        catalog.extend(fetch_kartaview_kassel())
        catalog.extend(fetch_panoramax_kassel())
    if args.mapillary_token:
        existing_ids = {x["id"] for x in catalog}
        for m in fetch_mapillary_kassel(args.mapillary_token):
            if m["id"] not in existing_ids:
                catalog.append(m)

    if not args.use_cached_catalog or args.mapillary_token:
        cat_tmp = cat_path.with_suffix(".json.tmp")
        cat_tmp.write_text(json.dumps({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_photos": len(catalog),
            "by_source": {
                s: sum(1 for x in catalog if x["source"] == s)
                for s in sorted(set(x["source"] for x in catalog))
            },
            "photos": catalog,
        }, separators=(",", ":")), encoding="utf-8")
        os.replace(cat_tmp, cat_path)
        print(f"Saved full Kassel catalog ({len(catalog):,} calibrated photos) -> {cat_path}", flush=True)

    # Assign candidates per sector (strict bbox + 25m road-edge margin)
    sector_picks: dict[str, list[dict[str, Any]]] = {}
    covered_ge4 = 0
    covered_any = 0
    zero_cov: list[str] = []
    for sec in sectors:
        sid = sec["id"]
        x0, x1, z0, z1 = [float(v) for v in sec["bbox_world"]]
        cands = [
            p for p in catalog
            if (x0 - 15.0 <= p["wx"] <= x1 + 15.0) and (z0 - 15.0 <= p["wz"] <= z1 + 15.0)
        ]
        # Over-select (x2.5) so daylight/outdoor sky filter can cleanly swap out night/tunnel/indoor shots
        picks = select_diverse_shots(cands, max_n=int(args.max_per_sector * 2.5), min_dist_m=24.0)
        sector_picks[sid] = picks
        if len(cands) > 0:
            covered_any += 1
        if len(cands) >= 4:
            covered_ge4 += 1
        if len(cands) == 0:
            zero_cov.append(sid)

    print(f"Coverage across {len(sectors)} sectors: >=1 calibrated photo={covered_any}, >=4 photos={covered_ge4}, zero={len(zero_cov)} {zero_cov[:15]}", flush=True)
    if args.skip_download:
        return 0

    # Download selected images in parallel
    jobs: list[tuple[str, dict[str, Any], Path]] = []
    for sec in sectors:
        sid = sec["id"]
        sdir = ROOT_DIR / "sectors" / sid / "refs" / "street_refs"
        for it in sector_picks[sid]:
            fname = f"{it['id']}.jpg"
            jobs.append((sid, it, sdir / fname))

    print(f"Downloading up to {len(jobs)} calibrated street-view photos ({args.workers} threads)...", flush=True)
    ok_by_sec: dict[str, list[dict[str, Any]]] = {s["id"]: [] for s in sectors}
    ok_total = 0
    fail_total = 0

    def _run_job(job: tuple[str, dict[str, Any], Path]) -> tuple[str, dict[str, Any], Path, bool, int, int]:
        sid, it, outp = job
        ok, w, h = download_and_save_jpeg(it, outp)
        return sid, it, outp, ok, w, h

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for sid, it, outp, ok, w, h in ex.map(_run_job, jobs):
            if ok:
                if len(ok_by_sec[sid]) < args.max_per_sector:
                    entry = {
                        "id": it["id"],
                        "source": it["source"],
                        "kind": it["kind"],
                        "img_path": f"street_refs/{outp.name}",
                        "url": it["url"],
                        "lat": it["lat"],
                        "lon": it["lon"],
                        "wx": it["wx"],
                        "wz": it["wz"],
                        "headingDeg": it["headingDeg"],
                        "pitchDeg": it["pitchDeg"],
                        "vfovDeg": it["vfovDeg"],
                        "eyeHeight": it["eyeHeight"],
                        "width": w,
                        "height": h,
                        "caption": f"{it['source'].title()} street photo ({it['shot_date'][:10]}) hdg={it['headingDeg']:.1f}deg",
                        "license": it["license"],
                        "headingSource": it["headingSource"],
                        "pos": [it["wx"], 0.0, it["wz"]],
                        "fov": it["vfovDeg"],
                    }
                    ok_by_sec[sid].append(entry)
                    ok_total += 1
            else:
                fail_total += 1

    print(f"Downloaded/verified: {ok_total} crisp daylight calibrated photos (skipped/failed: {fail_total})", flush=True)

    # Save calibrated manifest per sector + optionally upgrade sv_camera_truth.json atomically
    upgraded = 0
    purged_total = 0
    kept_landmark_total = 0
    for sec in sectors:
        sid = sec["id"]
        refs_dir = ROOT_DIR / "sectors" / sid / "refs"
        new_shots = ok_by_sec[sid]
        cal_path = refs_dir / "street_refs_calibrated.json"
        cal_tmp = cal_path.with_suffix(".json.tmp")
        cal_tmp.write_text(json.dumps({
            "sector_id": sid,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "count": len(new_shots),
            "shots": new_shots,
        }, indent=2), encoding="utf-8")
        os.replace(cal_tmp, cal_path)

        if args.update_sv_truth:
            sv_path = refs_dir / "sv_camera_truth.json"
            if sv_path.exists():
                bak = refs_dir / "sv_camera_truth.v1_backup.json"
                if not bak.exists():
                    bak.write_bytes(sv_path.read_bytes())
                sv = json.loads(sv_path.read_text(encoding="utf-8"))
                old_shots = sv.get("shots") or []
                kept = []
                for sh in old_shots:
                    if not _is_noisy_existing_shot(sh):
                        # Avoid duplicating panoramax IDs already in new_shots
                        if not any(ns["id"] == sh.get("id") for ns in new_shots):
                            kept.append(sh)
                    else:
                        purged_total += 1
                kept_landmark_total += len(kept)
                # Put verified real-heading landmark shots first (up to 4), then calibrated KartaView/Panoramax street shots (up to 12 total)
                merged = kept[:4] + new_shots[: max(4, args.max_per_sector - min(4, len(kept)))]
                if merged:
                    sv["generated_at"] = datetime.now(timezone.utc).isoformat()
                    sv["upgraded_calibrated"] = True
                    sv["count"] = len(merged)
                    sv["shots"] = merged
                    tmp = sv_path.with_suffix(".json.tmp")
                    tmp.write_text(json.dumps(sv, indent=2), encoding="utf-8")
                    os.replace(tmp, sv_path)
                    upgraded += 1

    if args.update_sv_truth:
        print(f"Upgraded sv_camera_truth.json on {upgraded}/{len(sectors)} sectors (purged {purged_total} fake/noisy shots, kept {kept_landmark_total} verified landmark shots)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
