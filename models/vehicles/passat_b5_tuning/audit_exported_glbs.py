#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Аудит экспортированных GLB Passat B5.5 (3BG): размер, SOF0/PNG, 0 SOF2/WebP/Draco/Cyrillic, узлы загрузчика."""
import json, os, re, struct, sys

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, "export")
MAX_BYTES = int(2.5 * 1048576)

def check_jpeg_sof(data):
    """Возвращает список маркеров SOF (C0=SOF0, C2=SOF2 и т.д.) в JPEG."""
    sof = []
    i = 2
    n = len(data)
    while i + 4 <= n:
        if data[i] != 0xFF:
            break
        m = data[i + 1]
        if m in (0xD8, 0xD9):
            i += 2
            continue
        if i + 4 > n:
            break
        ln = struct.unpack_from(">H", data, i + 2)[0]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            sof.append(thex := f"0x{m:02X}")
        if m == 0xDA:  # SOS - после него уже энтропийные данные
            break
        i += 2 + ln
    return sof

def audit(path):
    data = open(path, "rb").read()
    size_mib = len(data) / 1048576.0
    magic, ver, total = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF", path
    jlen, jtype = struct.unpack_from("<II", data, 12)
    jbytes = data[20:20 + jlen]
    j = json.loads(jbytes.decode("utf-8"))
    cyr = bool(re.search(r"[^\x00-\x7F]", jbytes.decode("utf-8", errors="ignore")))
    # точнее: только кириллица
    cyr = bool(re.search(r"[\u0400-\u04FF]", jbytes.decode("utf-8", errors="ignore")))
    exts = j.get("extensionsUsed", []) + j.get("extensionsRequired", [])
    draco = any("draco" in e.lower() for e in exts)
    webp = any("webp" in e.lower() for e in exts)
    bin_off = 20 + jlen + 8
    imgs = []
    bad_sof = []
    for im in j.get("images", []):
        mime = (im.get("mimeType") or "").lower()
        if "webp" in mime:
            webp = True
        if "bufferView" in im:
            bv = j["bufferViews"][im["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0)
            blob = data[off:off + bv.get("byteLength", 0)]
            if blob[:2] == b"\xff\xd8":
                sofs = check_jpeg_sof(blob)
                imgs.append((im.get("name", "?"), mime, len(blob), sofs))
                if any(s != "0xC0" for s in sofs):
                    bad_sof.append((im.get("name", "?"), sofs))
            elif blob[:8] == b"\x89PNG\r\n\x1a\n":
                imgs.append((im.get("name", "?"), mime, len(blob), ["PNG"]))
            else:
                imgs.append((im.get("name", "?"), mime, len(blob), ["RAW"]))
    return dict(path=path, size_mib=size_mib, ok_size=len(data) <= MAX_BYTES, nodes=len(j.get("nodes", [])),
                mats=len(j.get("materials", [])), ext=exts, cyr=cyr, draco=draco, webp=webp, bad_sof=bad_sof,
                imgs=imgs, j=j)

def main():
    all_ok = True
    files = []
    for sub in ("clusters", "bumpers"):
        d = os.path.join(ROOT, sub)
        if os.path.isdir(d):
            for fn in sorted(os.listdir(d)):
                if fn.endswith(".glb"):
                    files.append(os.path.join(d, fn))
    if not files:
        print("NO GLBS FOUND in", ROOT)
        return 1
    for p in files:
        r = audit(p)
        status = "OK" if (r["ok_size"] and not r["cyr"] and not r["draco"] and not r["webp"] and not r["bad_sof"]) else "FAIL"
        if status != "OK":
            all_ok = False
        print(f"[{status}] {os.path.relpath(p, ROOT):36s} {r['size_mib']*1024:7.1f} KiB nodes={r['nodes']:3d} mats={r['mats']:2d} "
              f"SOF2={len(r['bad_sof'])} WebP={r['webp']} Draco={r['draco']} Cyr={r['cyr']} imgs={len(r['imgs'])}")
        for name, mime, sz, sofs in r["imgs"]:
            print(f"       tex {name:32s} {mime:11s} {sz//1024:4d} KiB markers={sofs}")
        if r["bad_sof"]:
            print("       BAD SOF:", r["bad_sof"])
        # loader contract checks
        j = r["j"]
        names = {n.get("name", "") for n in j.get("nodes", [])}
        mats = {m.get("name", "") for m in j.get("materials", [])}
        bn = os.path.basename(p)
        if bn.startswith("passat3bg_"):
            if bn.endswith("_front.glb") or bn.endswith("_rear.glb"):
                if "body_paint" not in mats:
                    print("       [WARN] no body_paint material!"); all_ok = False
                if "pdc_ring_rubber" not in mats:
                    print("       [WARN] no pdc_ring_rubber material!"); all_ok = False
            else:
                if "Cluster_Root" not in names:
                    print("       [WARN] no Cluster_Root!"); all_ok = False
                for req in ("Needle_RPM", "Needle_Speed", "Needle_Temp", "Needle_Fuel", "Cluster_MFD_Screen"):
                    if req not in names:
                        print(f"       [WARN] missing {req}"); all_ok = False
                if "cluster_telemetry_screen" not in mats:
                    print("       [WARN] no cluster_telemetry_screen!"); all_ok = False
    print("=== AUDIT", "PASS" if all_ok else "FAIL", "===")
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())
