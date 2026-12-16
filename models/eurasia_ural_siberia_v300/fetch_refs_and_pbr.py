#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fetch real Wikimedia Commons reference photos and PolyHaven 1K PBR textures
(converted to baseline JPEG, 0 progressive SOF2, 0 WebP, 0 Cyrillic) for
DriveSim 3.0.0 Ural & Western Siberia landmarks and regional style kit.
"""

import io
import json
import os
import shutil
import time
import urllib.parse
import urllib.request
from PIL import Image

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ural_siberia_v300"
REFS_DIR = os.path.join(BASE_DIR, "refs")
PH_DIR = os.path.join(BASE_DIR, "textures", "polyhaven")
EXISTING_PH_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300/textures/polyhaven"

os.makedirs(REFS_DIR, exist_ok=True)
os.makedirs(PH_DIR, exist_ok=True)

UA = "DriveSimEurasiaAssetBuilder/3.0 (https://github.com/drivesim; non-commercial architectural reference)"


def http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def search_wikimedia_image(queries, max_results=8):
    """Search Wikimedia Commons for a real photo matching one of the query strings."""
    for q in queries:
        params = urllib.parse.urlencode({
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": "6",
            "gsrsearch": q,
            "gsrlimit": str(max_results),
            "prop": "imageinfo",
            "iiprop": "url|size|mime",
            "iiurlwidth": "1280",
        })
        url = f"https://commons.wikimedia.org/w/api.php?{params}"
        try:
            data = json.loads(http_get(url, timeout=25).decode("utf-8"))
        except Exception as exc:
            print(f"[WIKI WARN] query '{q}' failed: {exc}")
            continue
        pages = list((data.get("query", {}).get("pages", {}) or {}).values())
        pages.sort(key=lambda p: p.get("index", 999))
        for page in pages:
            title = page.get("title", "")
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            ii = infos[0]
            mime = ii.get("mime", "")
            if mime not in ("image/jpeg", "image/png"):
                continue
            w = ii.get("width", 0)
            h = ii.get("height", 0)
            if w < 500 or h < 350:
                continue
            thumb = ii.get("thumburl") or ii.get("url")
            if not thumb:
                continue
            return title, thumb, w, h
        time.sleep(0.4)
    return None


def download_ref(out_name, queries):
    out_path = os.path.join(REFS_DIR, out_name)
    if os.path.isfile(out_path) and os.path.getsize(out_path) > 15000:
        print(f"[REF CACHED] {out_name}")
        return True
    hit = search_wikimedia_image(queries)
    if not hit:
        print(f"[REF MISS] {out_name} (queries={queries})")
        return False
    title, url, w, h = hit
    try:
        raw = http_get(url, timeout=35)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        img.thumbnail((1280, 960), Image.Resampling.LANCZOS)
        img.save(out_path, "JPEG", quality=86, progressive=False, optimize=False)
        print(f"[REF OK] {out_name:38s} <- {title} ({w}x{h})")
        time.sleep(0.4)
        return True
    except Exception as exc:
        print(f"[REF ERR] {out_name}: {exc}")
        return False


def save_baseline_jpg(raw_bytes, out_path, size=512, quality=82, is_gray=False):
    img = Image.open(io.BytesIO(raw_bytes))
    img = img.convert("L" if is_gray else "RGB")
    if img.size != (size, size):
        img = img.resize((size, size), Image.Resampling.LANCZOS)
    img.save(out_path, "JPEG", quality=quality, progressive=False, optimize=False)


def download_polyhaven(asset_id, size=512):
    """Download 1K diffuse, normal (gl), and roughness from PolyHaven API and store as baseline JPEG."""
    diff_out = os.path.join(PH_DIR, f"{asset_id}_diff.jpg")
    nor_out = os.path.join(PH_DIR, f"{asset_id}_nor.jpg")
    rough_out = os.path.join(PH_DIR, f"{asset_id}_rough.jpg")

    # Reuse from local cache if already downloaded in kassel_rathaus_v300
    if os.path.isdir(EXISTING_PH_DIR):
        for suffix, dst in (("_diff.jpg", diff_out), ("_nor.jpg", nor_out), ("_rough.jpg", rough_out)):
            src = os.path.join(EXISTING_PH_DIR, f"{asset_id}{suffix}")
            if not os.path.isfile(dst) and os.path.isfile(src):
                im = Image.open(src)
                if im.size != (size, size):
                    im = im.resize((size, size), Image.Resampling.LANCZOS)
                im.convert("L" if suffix == "_rough.jpg" else "RGB").save(
                    dst, "JPEG", quality=82, progressive=False, optimize=False
                )

    if os.path.isfile(diff_out) and os.path.isfile(nor_out) and os.path.isfile(rough_out):
        print(f"[PH CACHED] {asset_id}")
        return True

    api_url = f"https://api.polyhaven.com/files/{asset_id}"
    try:
        meta = json.loads(http_get(api_url, timeout=25).decode("utf-8"))
    except Exception as exc:
        print(f"[PH ERR] {asset_id} metadata failed: {exc}")
        return False

    def pick_url(key_candidates):
        for k in key_candidates:
            node = meta.get(k)
            if not isinstance(node, dict):
                continue
            res = node.get("1k") or node.get("2k")
            if not isinstance(res, dict):
                continue
            for fmt in ("jpg", "png"):
                entry = res.get(fmt)
                if isinstance(entry, dict) and entry.get("url"):
                    return entry["url"]
        return None

    u_diff = pick_url(["Diffuse", "col", "Albedo"])
    u_nor = pick_url(["nor_gl", "Normal"])
    u_rough = pick_url(["Rough", "roughness"])

    ok = True
    for label, url, dst, is_gray in (
        ("diff", u_diff, diff_out, False),
        ("nor", u_nor, nor_out, False),
        ("rough", u_rough, rough_out, True),
    ):
        if os.path.isfile(dst):
            continue
        if not url:
            print(f"[PH MISS] {asset_id} missing {label}")
            ok = False
            continue
        try:
            raw = http_get(url, timeout=35)
            save_baseline_jpg(raw, dst, size=size, quality=82 if label != "rough" else 78, is_gray=is_gray)
        except Exception as exc:
            print(f"[PH ERR] {asset_id} {label}: {exc}")
            ok = False
    if ok:
        print(f"[PH OK] {asset_id}")
    time.sleep(0.25)
    return ok


def main():
    print("=== 1. Fetching Real Wikimedia Commons Reference Photos ===")
    ref_jobs = [
        ("01_ref_europe_asia_obelisk.jpg", [
            "Europe Asia border monument Yekaterinburg 17 km",
            "Europe Asia obelisk Ekaterinburg Novo-Moskovsky",
            "Border between Europe and Asia Yekaterinburg obelisk",
        ]),
        ("02_ref_yekaterinburg_iset_tower.jpg", [
            "Iset Tower Yekaterinburg",
            "Yekaterinburg City Iset Tower river",
        ]),
        ("03_ref_yekaterinburg_vysotsky_plotinka.jpg", [
            "Yekaterinburg Vysotsky skyscraper Iset river Plotinka",
            "Plotinka Yekaterinburg Iset river embankment",
        ]),
        ("04_ref_omsk_uspensky_cathedral.jpg", [
            "Dormition Cathedral Omsk",
            "Assumption Cathedral Omsk Uspensky",
        ]),
        ("05_ref_omsk_metro_bridge.jpg", [
            "Omsk Metro Bridge Irtysh",
            "Metrobridge Omsk 60 years of Victory",
        ]),
        ("06_ref_p44t_panel_building.jpg", [
            "P-44T Moscow apartment building",
            "P-44T house panel building Russia",
        ]),
        ("07_ref_khrushchyovka_5story.jpg", [
            "Khrushchyovka 5-story panel apartment Russia",
            "1-464 apartment building Russia",
        ]),
        ("08_ref_po2_concrete_fence.jpg", [
            "PO-2 concrete fence Russia",
            "Concrete fence diamond pattern Russia USSR",
        ]),
    ]
    for fname, qs in ref_jobs:
        download_ref(fname, qs)

    print("\n=== 2. Fetching Authentic PolyHaven 1K PBR Textures ===")
    ph_assets = [
        "granite_tile_02",        # Obelisk granite base / embankment stonework
        "asphalt_02",             # Highway P242 layby / bridge deck road
        "painted_plaster_wall",   # White/cream Russian plaster facades & cathedral walls
        "brick_wall_001",         # Red/terracotta P-44T / cathedral red brick
        "concrete_wall_006",      # Precast concrete panels (Khrushchyovka, PO-2 fence, bridge piers)
        "concrete_layers_02",     # Weathered concrete embankment / abutments
        "rusty_metal_02",         # Bridge steel trusses / industrial accents
        "corrugated_iron",        # Siberian bus shelter / industrial roof sheeting
        "cobblestone_02",         # Obelisk plaza & Plotinka promenade paving
        "sandstone_blocks_04",    # Embankment retaining wall & podium masonry
    ]
    for aid in ph_assets:
        download_polyhaven(aid, size=512)

    print("\n=== Summary ===")
    print("Refs:", sorted(os.listdir(REFS_DIR)))
    print("PolyHaven:", len(os.listdir(PH_DIR)), "files")


if __name__ == "__main__":
    main()
