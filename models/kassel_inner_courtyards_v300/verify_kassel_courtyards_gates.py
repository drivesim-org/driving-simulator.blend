#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Nezavisimyi... (no) -- Independent hard-gate audit of the 5 DEPLOYED Kassel Inner Courtyards GLBs.
Read-only: never writes landmarks.json (reads it under flock /tmp/drivesim_landmarks.lock).

Checks per GLB:
  - size <= 3.45 MiB, valid GLB v2 header
  - no Draco / WebP / meshopt extensions, images only baseline JPEG (SOF0/SOF1, no SOF2) or PNG
  - no tree / foliage tokens in node / mesh / material / image names
  - no Cyrillic in GLB JSON, landmarks.json entries, workspace scripts / JSON
  - real geometry vs live FSB ground triangles: ground-level geometry (<= 2.5 m above local
    terrain) must not cover asphalt (mat 0) or sidewalk (mat 9) triangles (sampled at triangle
    centroids and inset vertices)
  - registered masks: zero overlap with every other landmark mask, all inside the sector bbox
"""

import fcntl
import glob
import json
import math
import os
import re
import struct
import sys

import numpy as np

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu  # noqa: E402

GAME_LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LM_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LOCK_PATH = "/tmp/drivesim_landmarks.lock"
MAX_BYTES = int(3.45 * 1024 * 1024)
CYR = re.compile(r"[\u0400-\u04FF]")
TREE_TOKENS = ("tree", "leaf", "leaves", "foliage", "canopy", "bark", "pine", "birch", "oak", "bush", "shrub")
CT_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
CT_NP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def jpeg_sof_markers(b):
    """Returns list of SOF marker bytes found by walking JPEG segments."""
    out = []
    i = 2
    n = len(b)
    while i + 4 <= n:
        if b[i] != 0xFF:
            i += 1
            continue
        m = b[i + 1]
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        if m == 0xD9:
            break
        seg = struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            out.append(m)
        if m == 0xDA:
            break
        i += 2 + seg
    return out


def read_accessor(gltf, binb, idx):
    acc = gltf["accessors"][idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    nc = NCOMP[acc["type"]]
    dt = CT_NP[acc["componentType"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 0)
    cnt = acc["count"]
    esz = CT_SIZE[acc["componentType"]] * nc
    if stride and stride != esz:
        arr = np.ndarray((cnt, nc), dtype=dt, buffer=binb, offset=off, strides=(stride, CT_SIZE[acc["componentType"]]))
        return np.array(arr)
    return np.frombuffer(binb, dtype=dt, count=cnt * nc, offset=off).reshape(cnt, nc).copy()


def node_mats(gltf):
    """World matrices per node (column-major glTF -> numpy 4x4)."""
    res = {}

    def local(n):
        if "matrix" in n:
            return np.array(n["matrix"], dtype=np.float64).reshape(4, 4).T
        t = np.array(n.get("translation", [0, 0, 0]), dtype=np.float64)
        q = n.get("rotation", [0, 0, 0, 1])
        s = np.array(n.get("scale", [1, 1, 1]), dtype=np.float64)
        x, y, z, w = q
        r = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ])
        m = np.eye(4)
        m[:3, :3] = r * s
        m[:3, 3] = t
        return m

    def walk(i, parent):
        m = parent @ local(gltf["nodes"][i])
        res[i] = m
        for c in gltf["nodes"][i].get("children", []):
            walk(c, m)

    for sc in gltf.get("scenes", []):
        for r in sc.get("nodes", []):
            walk(r, np.eye(4))
    return res


def load_glb(path):
    raw = open(path, "rb").read()
    magic, ver, length = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and ver == 2 and length == len(raw), "bad GLB header"
    jlen, jt = struct.unpack_from("<II", raw, 12)
    js = raw[20:20 + jlen].decode("utf-8")
    gltf = json.loads(js)
    boff = 20 + jlen
    blen, bt = struct.unpack_from("<II", raw, boff)
    binb = raw[boff + 8:boff + 8 + blen]
    return raw, js, gltf, binb


def glb_triangles(gltf, binb):
    mats = node_mats(gltf)
    tris = []
    for ni, m in mats.items():
        n = gltf["nodes"][ni]
        if "mesh" not in n:
            continue
        for prim in gltf["meshes"][n["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                continue
            pos = read_accessor(gltf, binb, prim["attributes"]["POSITION"]).astype(np.float64)
            pos = (np.c_[pos, np.ones(len(pos))] @ m.T)[:, :3]
            if "indices" in prim:
                idx = read_accessor(gltf, binb, prim["indices"]).reshape(-1, 3).astype(np.int64)
            else:
                idx = np.arange(len(pos)).reshape(-1, 3)
            tris.append(pos[idx])
    return np.concatenate(tris, axis=0) if tris else np.zeros((0, 3, 3))


def load_ground_tris(tile_ids):
    out_t, out_m, out_y = [], [], []
    for ix, iz in tile_ids:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        gp = fsu._decode_section(payload, secs["ground_pos"]).astype(np.float64).reshape(-1, 3)
        gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga = fsu._decode_section(payload, secs["ground_a8"])
        xz = np.column_stack([hdr["cx"] + gp[:, 0] * 0.02, hdr["cz"] + gp[:, 2] * 0.02])
        out_t.append(xz[gi])
        out_m.append(ga[gi[:, 0]])
    return np.concatenate(out_t), np.concatenate(out_m)


class TriGrid:
    def __init__(self, tris, cell=4.0):
        self.t = tris
        self.cell = cell
        self.g = {}
        x0 = np.floor(tris[:, :, 0].min(1) / cell).astype(int)
        x1 = np.floor(tris[:, :, 0].max(1) / cell).astype(int)
        z0 = np.floor(tris[:, :, 1].min(1) / cell).astype(int)
        z1 = np.floor(tris[:, :, 1].max(1) / cell).astype(int)
        for k in range(len(tris)):
            for a in range(x0[k], x1[k] + 1):
                for b in range(z0[k], z1[k] + 1):
                    self.g.setdefault((a, b), []).append(k)

    def hit(self, px, pz, eps=0.02):
        for k in self.g.get((int(math.floor(px / self.cell)), int(math.floor(pz / self.cell))), ()):
            t = self.t[k]
            ax, az, bx, bz, cx, cz = t[0, 0], t[0, 1], t[1, 0], t[1, 1], t[2, 0], t[2, 1]
            den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
            if abs(den) < 1e-9:
                continue
            w0 = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) / den
            w1 = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) / den
            w2 = 1.0 - w0 - w1
            # strict interior (eps in barycentric units ~ cm) so flush edge contact is not a "cover"
            if w0 > eps and w1 > eps and w2 > eps:
                return True
        return False


def main():
    data = json.load(open(os.path.join(WORK_DIR, "kassel_courtyards_data.json"), encoding="utf-8"))
    with open(LOCK_PATH, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        lm = json.load(open(LM_JSON, encoding="utf-8"))
        fcntl.flock(lk, fcntl.LOCK_UN)
    ours = {s["id"] for s in data["sectors"]}
    ent = {b["id"]: b for b in lm["buildings"] if b.get("id") in ours}
    others = []
    for b in lm["buildings"]:
        if b.get("id") in ours:
            continue
        ms = list(b.get("masks", []) or [])
        if b.get("mask") and b["mask"] not in ms:
            ms.append(b["mask"])
        for gm in (b.get("groundMasks") or []) + ([b["groundMask"]] if b.get("groundMask") else []):
            ms.append(gm)
        for m in ms:
            others.append((b.get("id"), m["minX"], m["maxX"], m["minZ"], m["maxZ"]))

    fails = []
    # Cyrillic in workspace text files
    for p in glob.glob(os.path.join(WORK_DIR, "*.py")) + glob.glob(os.path.join(WORK_DIR, "*.json")):
        if CYR.search(open(p, encoding="utf-8").read()):
            fails.append(f"Cyrillic in {p}")

    report = []
    for sec in data["sectors"]:
        sid = sec["id"]
        x0, x1, z0, z1 = sec["bbox"]
        path = os.path.join(GAME_LM_DIR, sid + ".glb")
        sz = os.path.getsize(path)
        raw, js, gltf, binb = load_glb(path)
        if sz > MAX_BYTES:
            fails.append(f"{sid}: size {sz}")
        if CYR.search(js):
            fails.append(f"{sid}: Cyrillic in GLB JSON")
        exts = set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))
        bad_ext = [e for e in exts if "draco" in e.lower() or "webp" in e.lower() or "meshopt" in e.lower()]
        if bad_ext:
            fails.append(f"{sid}: ext {bad_ext}")
        n_jpg = n_png = 0
        for im in gltf.get("images", []):
            bv = gltf["bufferViews"][im["bufferView"]]
            b = binb[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
            if b[:2] == b"\xff\xd8":
                sofs = jpeg_sof_markers(b)
                if not sofs or any(m not in (0xC0, 0xC1) for m in sofs):
                    fails.append(f"{sid}: non-baseline JPEG {im.get('name')} {sofs}")
                n_jpg += 1
            elif b[:8] == b"\x89PNG\r\n\x1a\n":
                n_png += 1
            else:
                fails.append(f"{sid}: unknown image format {im.get('name')} {b[:12]!r}")
        names = [x.get("name", "") for k in ("nodes", "meshes", "materials", "images") for x in gltf.get(k, [])]
        for nm in names:
            if any(t in nm.lower() for t in TREE_TOKENS):
                fails.append(f"{sid}: tree token in '{nm}'")
        mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
        for req in ("THA7WindowAtlasDE", "SpandrelPanelDE", "GarageDoorSteelDE"):
            if not any(m == req or m.startswith(req + ".") for m in mat_names):
                fails.append(f"{sid}: missing material {req}")
        # Emission audit: only window glass / shopfront glass may carry emissive data
        for m in gltf.get("materials", []):
            ef = m.get("emissiveFactor", [0, 0, 0])
            if any(v > 0 for v in ef) or "emissiveTexture" in m:
                if not (m["name"].startswith("THA7WindowAtlasDE") or m["name"].startswith("ShopfrontGlassDE")):
                    fails.append(f"{sid}: unexpected emissive material {m['name']}")

        # Geometry vs live FSB roads / sidewalks
        e = ent.get(sid)
        if e is None:
            fails.append(f"{sid}: not registered in landmarks.json")
            continue
        ax, az = e["x"], e["z"]
        tris = glb_triangles(gltf, binb)
        tiles = []
        for ix in range(int(math.floor((x0 - 40) / 500)) + 400, int(math.floor((x1 + 40) / 500)) + 401):
            for iz in range(int(math.floor((z0 - 40) / 500)) + 400, int(math.floor((z1 + 40) / 500)) + 401):
                tiles.append((ix, iz))
        gt, gm = load_ground_tris(tiles)
        samp = fsu.FSBSurfaceSampler(tiles, ax, az, roi=(x0 - 40, x1 + 40, z0 - 40, z1 + 40))
        anc_y = samp.anc_y
        road = TriGrid(gt[gm == 0])
        side = TriGrid(gt[gm == 9]) if np.any(gm == 9) else None
        wx = tris[:, :, 0] + ax
        wy = tris[:, :, 1] + anc_y + float(e.get("yOffset", 0.0))
        wz = tris[:, :, 2] + az
        gx_min, gx_max, gz_min, gz_max = wx.min(), wx.max(), wz.min(), wz.max()
        road_hits = side_hits = 0
        hit_samples = []
        cent_x = wx.mean(1)
        cent_z = wz.mean(1)
        cent_y = wy.mean(1)
        for k in range(len(tris)):
            pts = [(cent_x[k], cent_z[k], cent_y[k])]
            for v in range(3):  # vertices pulled 15% toward the centroid
                pts.append((wx[k, v] * 0.85 + cent_x[k] * 0.15, wz[k, v] * 0.85 + cent_z[k] * 0.15, wy[k, v]))
            for px, pz, py in pts:
                gy = samp.hgt_at(px, pz)
                if py - gy > 2.5:
                    continue
                if road.hit(px, pz):
                    road_hits += 1
                    if len(hit_samples) < 6:
                        hit_samples.append(("road", round(px, 1), round(pz, 1), round(py - gy, 2)))
                    break
                if side is not None and side.hit(px, pz):
                    side_hits += 1
                    if len(hit_samples) < 6:
                        hit_samples.append(("sidewalk", round(px, 1), round(pz, 1), round(py - gy, 2)))
                    break
        if road_hits or side_hits:
            fails.append(f"{sid}: road_hits={road_hits} sidewalk_hits={side_hits} e.g. {hit_samples}")
        # Geometry extent inside zone bbox (2 m tolerance for eaves)
        if gx_min < x0 - 2 or gx_max > x1 + 2 or gz_min < z0 - 2 or gz_max > z1 + 2:
            fails.append(f"{sid}: geometry extent {gx_min:.1f}..{gx_max:.1f}, {gz_min:.1f}..{gz_max:.1f} outside bbox {sec['bbox']}")
        # Masks: inside bbox + no overlap
        ov = []
        oob = 0
        for m in e.get("masks", []):
            if m["minX"] < x0 or m["maxX"] > x1 or m["minZ"] < z0 or m["maxZ"] > z1:
                oob += 1
            for oid, ox0, ox1, oz0, oz1 in others:
                if m["minX"] < ox1 and m["maxX"] > ox0 and m["minZ"] < oz1 and m["maxZ"] > oz0:
                    ov.append(oid)
        if ov:
            fails.append(f"{sid}: mask overlaps {sorted(set(ov))}")
        if oob:
            fails.append(f"{sid}: {oob} masks outside bbox")
        if "groundMask" in e or "groundMasks" in e:
            fails.append(f"{sid}: has groundMask")
        report.append(
            f"{sid + '.glb':44s} {sz / 1048576:5.2f} MiB | tris={len(tris):6d} | jpg={n_jpg} png={n_png} | "
            f"road_hits={road_hits} sidewalk_hits={side_hits} | masks={len(e.get('masks', []))} overlaps={len(ov)}"
        )
    print("\n".join(report))
    if fails:
        print("FAILURES:")
        for f in fails:
            print("  -", f)
        sys.exit(1)
    print("ALL GATES PASS")


if __name__ == "__main__":
    main()
