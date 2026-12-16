#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Strict GLB binary validator (<= 3.45 MB, baseline JPEG/PNG ONLY, 0 Draco, 0 WebP, 0 SOF2)
and lcc_eurasia landmark manifest generator for DriveSim 3.0.0 Ural & Western Siberia:
  /home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_ural_siberia_landmarks.json
Strictly enforces lon <= 82.5 deg E (excluding Novosibirsk) and zero literal Cyrillic.
"""

import json
import math
import os
import struct
import subprocess
import sys

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_ural_siberia"
MANIFEST_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_ural_siberia_landmarks.json"
PROJ_SCRIPT = "/home/user/Documents/driving-simulator.cpp/tools/germany/projection.mjs"
MAX_GLB_BYTES = int(3.45 * 1024 * 1024)
EURASIA_EAST_LIMIT_LON = 82.5


def check_jpeg_baseline(data: bytes):
    """Scan JPEG markers to verify SOF0 (baseline) and ZERO SOF2 (progressive)."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return False, "not valid SOI"
    i = 2
    has_sof0 = False
    while i + 3 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker in (0xD9, 0xDA):  # EOI or SOS (scan data follows)
            break
        if marker in (0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7):
            continue
        if i + 2 > len(data):
            break
        seg_len = struct.unpack_from(">H", data, i)[0]
        if marker == 0xC2:
            return False, "forbidden progressive JPEG (SOF2)"
        if marker == 0xC0:
            has_sof0 = True
        i += seg_len
    return (has_sof0, "baseline SOF0" if has_sof0 else "no SOF0 marker found")


def validate_glb(path: str) -> dict:
    size_bytes = os.path.getsize(path)
    size_mb = size_bytes / (1024.0 * 1024.0)
    if size_bytes > MAX_GLB_BYTES:
        raise ValueError(f"{os.path.basename(path)}: {size_mb:.2f} MB exceeds 3.45 MB budget!")

    raw = open(path, "rb").read()
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"{os.path.basename(path)}: invalid glTF2 magic/version")

    # Parse JSON & BIN chunks
    pos = 12
    gltf_json = None
    bin_chunk = b""
    while pos + 8 <= len(raw):
        clen, ctype = struct.unpack_from("<I4s", raw, pos)
        cdata = raw[pos + 8 : pos + 8 + clen]
        pos += 8 + clen
        if ctype == b"JSON":
            gltf_json = json.loads(cdata.decode("utf-8"))
        elif ctype == b"BIN\x00":
            bin_chunk = cdata

    if not gltf_json:
        raise ValueError(f"{os.path.basename(path)}: missing JSON chunk")

    exts = set(gltf_json.get("extensionsUsed", [])) | set(gltf_json.get("extensionsRequired", []))
    for bad in ("KHR_draco_mesh_compression", "EXT_texture_webp", "KHR_texture_basisu"):
        if bad in exts:
            raise ValueError(f"{os.path.basename(path)}: forbidden glTF extension {bad}")

    bvs = gltf_json.get("bufferViews", [])
    imgs = gltf_json.get("images", [])
    jpeg_count = 0
    png_count = 0
    for idx, img in enumerate(imgs):
        mime = img.get("mimeType", "")
        if mime not in ("image/jpeg", "image/png"):
            raise ValueError(f"{os.path.basename(path)}: image[{idx}] forbidden mimeType={mime}")
        bv = bvs[img["bufferView"]]
        off = bv.get("byteOffset", 0)
        blen = bv["byteLength"]
        ibytes = bin_chunk[off : off + blen]
        if mime == "image/jpeg":
            ok, msg = check_jpeg_baseline(ibytes)
            if not ok:
                raise ValueError(f"{os.path.basename(path)}: image[{idx}] JPEG check failed: {msg}")
            jpeg_count += 1
        elif mime == "image/png":
            if ibytes[:8] != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"{os.path.basename(path)}: image[{idx}] invalid PNG magic")
            png_count += 1

    # Count total triangles from accessors
    tris = 0
    accs = gltf_json.get("accessors", [])
    for m in gltf_json.get("meshes", []):
        for prim in m.get("primitives", []):
            if "indices" in prim:
                tris += accs[prim["indices"]]["count"] // 3

    return {
        "file": os.path.basename(path),
        "bytes": size_bytes,
        "mb": round(size_mb, 3),
        "tris": tris,
        "materials": len(gltf_json.get("materials", [])),
        "images": len(imgs),
        "jpegs": jpeg_count,
        "pngs": png_count,
        "extensions": sorted(exts),
    }


def project_lcc_eurasia(points):
    """Query tools/germany/projection.mjs directly for exact 1:1 C++/JS coordinate parity."""
    js_code = f"""
import {{ lccEurasiaLatLonToWorld, macroOfLatLon, EURASIA_EAST_LIMIT_LON }} from {json.dumps(PROJ_SCRIPT)};
const pts = {json.dumps(points)};
const out = pts.map(p => {{
  if (p.lon > EURASIA_EAST_LIMIT_LON) throw new Error('East limit exceeded: ' + p.id);
  const w = lccEurasiaLatLonToWorld(p.lat, p.lon);
  const m = macroOfLatLon(p.lat, p.lon, 'lcc_eurasia');
  return {{ id: p.id, lat: p.lat, lon: p.lon, x: Math.round(w.x * 10) / 10, z: Math.round(w.z * 10) / 10, macroCell: m.key }};
}});
console.log(JSON.stringify(out));
"""
    res = subprocess.run(["node", "--input-type=module", "-e", js_code], check=True, capture_output=True, text=True)
    return {item["id"]: item for item in json.loads(res.stdout)}


def main():
    expected_glbs = [
        "ru_ural_europe_asia_obelisk.glb",
        "ru_yekaterinburg_iset_plotinka.glb",
        "ru_omsk_uspensky_metrobridge.glb",
        "eurasia_ru_pl_style_kit.glb",
    ]
    print("=== Strict GLB Binary & PBR Texture Audit ===")
    stats = {}
    for fname in expected_glbs:
        full = os.path.join(GLB_DIR, fname)
        if not os.path.isfile(full):
            raise FileNotFoundError(f"Missing GLB: {full}")
        info = validate_glb(full)
        stats[fname] = info
        print(
            f"[GLB OK] {info['file']:38s} | {info['mb']:5.3f} MB (<=3.45) | "
            f"{info['tris']:6d} tris | {info['materials']:2d} mats | "
            f"imgs={info['images']} (jpeg={info['jpegs']}, png={info['pngs']}, webp=0, sof2=0, draco=0)"
        )

    # Exact WGS84 locations for Ural & Western Siberia landmarks (strictly lon <= 82.5 deg E, excluding Novosibirsk!)
    placements = [
        {"id": "ru_ural_europe_asia_obelisk", "lat": 56.8318, "lon": 60.3536},
        {"id": "ru_yekaterinburg_iset_plotinka", "lat": 56.8389, "lon": 60.6057},
        {"id": "ru_omsk_uspensky_metrobridge", "lat": 54.9912, "lon": 73.3666},
        {"id": "eurasia_ru_pl_style_kit_tyumen", "lat": 57.1558, "lon": 65.5315},
    ]
    proj = project_lcc_eurasia(placements)

    def make_mask(wx, wz, rx, rz):
        return {
            "minX": round(wx - rx, 1),
            "maxX": round(wx + rx, 1),
            "minZ": round(wz - rz, 1),
            "maxZ": round(wz + rz, 1),
        }

    p_ob = proj["ru_ural_europe_asia_obelisk"]
    p_ekb = proj["ru_yekaterinburg_iset_plotinka"]
    p_omsk = proj["ru_omsk_uspensky_metrobridge"]
    p_kit = proj["eurasia_ru_pl_style_kit_tyumen"]

    manifest = {
        "version": 2,
        "projection": "lcc_eurasia",
        "shard": "world-ru-ural-siberia",
        "country": "RU",
        "eastLimitLon": EURASIA_EAST_LIMIT_LON,
        "excludedCities": ["Novosibirsk"],
        "region": "ru_ural_western_siberia_p242_p351_p402_p254",
        "buildings": [
            {
                "id": "ru_ural_europe_asia_obelisk",
                "name": "Europe-Asia Border Monument (P242 17 km, Yekaterinburg)",
                "glb": "landmarks_eurasia/ru_ural_siberia/ru_ural_europe_asia_obelisk.glb",
                "lat": p_ob["lat"],
                "lon": p_ob["lon"],
                "macroCell": p_ob["macroCell"],
                "x": p_ob["x"],
                "z": p_ob["z"],
                "yOffset": 0.0,
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 650.0,
                "mask": make_mask(p_ob["x"], p_ob["z"], 26.0, 24.0),
                "stats": stats["ru_ural_europe_asia_obelisk.glb"],
            },
            {
                "id": "ru_yekaterinburg_iset_plotinka",
                "name": "Yekaterinburg Iset Tower, Vysotsky Skyscraper & Plotinka Embankment",
                "glb": "landmarks_eurasia/ru_ural_siberia/ru_yekaterinburg_iset_plotinka.glb",
                "lat": p_ekb["lat"],
                "lon": p_ekb["lon"],
                "macroCell": p_ekb["macroCell"],
                "x": p_ekb["x"],
                "z": p_ekb["z"],
                "yOffset": 0.0,
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 1800.0,
                "mask": make_mask(p_ekb["x"], p_ekb["z"], 68.0, 50.0),
                "stats": stats["ru_yekaterinburg_iset_plotinka.glb"],
            },
            {
                "id": "ru_omsk_uspensky_metrobridge",
                "name": "Omsk Dormition Cathedral & Irtysh Metro Bridge",
                "glb": "landmarks_eurasia/ru_ural_siberia/ru_omsk_uspensky_metrobridge.glb",
                "lat": p_omsk["lat"],
                "lon": p_omsk["lon"],
                "macroCell": p_omsk["macroCell"],
                "x": p_omsk["x"],
                "z": p_omsk["z"],
                "yOffset": 0.0,
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 1500.0,
                "mask": make_mask(p_omsk["x"], p_omsk["z"], 68.0, 50.0),
                "stats": stats["ru_omsk_uspensky_metrobridge.glb"],
            },
            {
                "id": "eurasia_ru_pl_style_kit_showcase",
                "name": "Eastern Europe & Russia Regional Authenticity Style Kit",
                "glb": "landmarks_eurasia/ru_ural_siberia/eurasia_ru_pl_style_kit.glb",
                "lat": p_kit["lat"],
                "lon": p_kit["lon"],
                "macroCell": p_kit["macroCell"],
                "x": p_kit["x"],
                "z": p_kit["z"],
                "yOffset": 0.0,
                "yawDeg": 0.0,
                "scale": 1.0,
                "radius": 750.0,
                "mask": make_mask(p_kit["x"], p_kit["z"], 40.0, 26.0),
                "archetypes": [
                    "p44t_panel_apartment_10f",
                    "khrushchyovka_1_464_panel_5f",
                    "po2_diamond_concrete_fence",
                    "gost_5_19_1_yellow_frame_crosswalk_sign",
                    "gost_blue_m7_p254_overhead_gantry",
                    "gost_green_m11_m12_overhead_gantry",
                    "siberian_corrugated_highway_bus_shelter",
                    "russian_red_white_rail_level_crossing_barrier",
                ],
                "stats": stats["eurasia_ru_pl_style_kit.glb"],
            },
        ],
    }

    os.makedirs(os.path.dirname(MANIFEST_PATH), exist_ok=True)
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(f"[MANIFEST OK] Wrote {MANIFEST_PATH} ({len(manifest['buildings'])} entries, lcc_eurasia, <= 82.5E)")


if __name__ == "__main__":
    main()
