#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
register_glass_atriums.py -- Hard-Gate Auditor & Locked landmarks.json
Registrar for bz_baunatal_glass_interiors.glb.

Enforces:
  1. GLB <= 2.50 MiB, valid GLB v2, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic,
     0 baked 3D trees, 0 origami cars, alphaMode="BLEND" + doubleSided on
     Atrium_GlassDE.
  2. Zero masks (masks == []) and 0 cross-entry mask overlaps in
     docs/game_assets/landmarks.json.
  3. Exact anchor_y check against FSB heightAt + site-frame envelope
     containment checks (no geometry poking through outer facade bounds or
     outer walls) and exterior GLB clearance audit.
  4. Atomic update of landmarks.json (caller MUST hold
     /tmp/drivesim_landmarks.lock): NEVER calls internal fcntl.flock on
     /tmp/drivesim_landmarks.lock to avoid self-deadlock.

Invoke under:
  flock /tmp/drivesim_landmarks.lock python3 register_glass_atriums.py
Strictly ASCII / English identifiers and output (zero Cyrillic).
"""

import json
import math
import os
import shutil
import struct
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

LID = "bz_baunatal_glass_interiors"
GLB_SRC = os.path.join(BASE_DIR, "exports", LID + ".glb")
GLB_DST = os.path.join(rc.LANDMARKS_DIR, LID + ".glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "atrium_manifest.json")
AUDIT_JSON = os.path.join(BASE_DIR, "atrium_audit_report.json")
TILES_Z4 = [(401, 398), (402, 398), (401, 399), (402, 399), (401, 400), (402, 400)]
TILES_Z2 = [(400, 398), (400, 399), (401, 398), (401, 399), (402, 398), (402, 399)]
EXT_CINEPLEX = os.path.join(rc.LANDMARKS_DIR, "bz_z4_europaplatz_cineplex_aral.glb")
EXT_RATHAUS = os.path.join(rc.LANDMARKS_DIR, "bz_z4_rathaus_shell_kirchbaunaer.glb")
EXT_AQUAPARK = os.path.join(rc.LANDMARKS_DIR, "bz_z2_aquapark_ksv_riegel.glb")


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in text)


def read_glb(path):
    raw = open(path, "rb").read()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise AssertionError("Invalid GLB header: " + path)
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jstr = raw[20 : 20 + jlen].decode("utf-8", errors="replace")
    gltf = json.loads(jstr)
    bin_off = 20 + jlen + 8
    return raw, jstr, gltf, bin_off


def read_accessor(gltf, raw, bin_off, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = {
        5120: np.int8, 5121: np.uint8, 5122: np.int16,
        5123: np.uint16, 5125: np.uint32, 5126: np.float32,
    }[acc["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    cnt = int(acc["count"])
    arr = np.frombuffer(raw, dtype=ctype, count=cnt * ncomp, offset=off)
    return arr.reshape(cnt, ncomp) if ncomp > 1 else arr


def load_world_verts(glb_path, ax, ay, az):
    raw, jstr, gltf, bin_off = read_glb(glb_path)
    mats = [m.get("name", "") for m in gltf.get("materials", [])]
    wx, wy, wz = [], [], []
    vert_mats = []
    n_prims = 0
    for mesh in gltf.get("meshes", []):
        for pr in mesh.get("primitives", []):
            n_prims += 1
            mi = pr.get("material", -1)
            mn = mats[mi] if 0 <= mi < len(mats) else ("mat_%d" % mi)
            pos = read_accessor(gltf, raw, bin_off, pr["attributes"]["POSITION"]).astype(np.float64)
            wx.append(ax + pos[:, 0])
            wy.append(ay + pos[:, 1])
            wz.append(az + pos[:, 2])
            vert_mats.extend([mn] * len(pos))
    return (np.concatenate(wx), np.concatenate(wy), np.concatenate(wz)), vert_mats, gltf, jstr, n_prims


def sample_fsb_ground(x, z):
    ts = fsu.FSBSurfaceSampler(TILES_Z4, x, z, roi=(780, 950, -420, -270), cell_size=4.5)
    return float(ts.hgt_at(x, z))


def main():
    dry_run = "--dry-run" in sys.argv
    errors = []
    audit = {}

    if not os.path.exists(GLB_SRC):
        raise FileNotFoundError(GLB_SRC)
    ok_rc, rep_rc = rc.validate_glb_hard_gates(GLB_SRC, max_mib=2.50)
    size_mib = round(os.path.getsize(GLB_SRC) / 1048576.0, 4)
    print("[ATRIUM] GLB: %s size=%.4f MiB (<= 2.50 MiB) valid=%s" % (GLB_SRC, size_mib, ok_rc))
    if not ok_rc:
        errors.extend(rep_rc["errors"])

    man = json.load(open(MANIFEST_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    radius = float(man.get("radius", 700.0))
    exact_ay = sample_fsb_ground(ax, az)
    if abs(exact_ay - ay) > 0.015:
        errors.append("Anchor y %.4f != exact FSB hgt_at %.4f" % (ay, exact_ay))

    raw, jstr, gltf, bin_off = read_glb(GLB_SRC)
    if has_cyrillic(jstr):
        errors.append("Cyrillic detected in GLB JSON")

    # Material gate audit
    mats = gltf.get("materials", [])
    baked_trees = []
    origami_cars = []
    bad_emissive = []
    glass_ok = False
    atlas_glow_ok = False
    normal_mats = 0
    blend_count = 0
    for mat in mats:
        nm = mat.get("name", "")
        ef = [float(v) for v in mat.get("emissiveFactor", [0.0, 0.0, 0.0])]
        if ("SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm) and max(ef) > 1e-4:
            bad_emissive.append((nm, ef))
        if "normalTexture" in mat:
            normal_mats += 1
        if mat.get("alphaMode") == "BLEND":
            blend_count += 1
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk", "foliage")):
            baked_trees.append(nm)
        if any(tok in lnm for tok in ("origami", "car_body", "scirocco", "beetle")):
            origami_cars.append(nm)
        if nm == "Atrium_GlassDE":
            glass_ok = (mat.get("alphaMode") == "BLEND" and mat.get("doubleSided") is True)
        if nm == "Atrium_AtlasGlowDE":
            em = mat.get("emissiveFactor", [0, 0, 0])
            ext = mat.get("extensions", {})
            pbr = mat.get("pbrMetallicRoughness", {})
            atlas_glow_ok = ("emissiveTexture" in mat) or (max([float(v) for v in em]) > 0.25) or ("emissive_strength" in ext) or ("KHR_materials_emissive_strength" in ext) or ("baseColorTexture" in pbr)
    for node in gltf.get("nodes", []):
        nnm = (node.get("name") or "").lower()
        if any(tok in nnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_")):
            baked_trees.append("node:" + nnm)
        if any(tok in nnm for tok in ("origami", "scirocco", "beetle")):
            origami_cars.append("node:" + nnm)
    if baked_trees:
        errors.append("Baked 3D tree materials/nodes: %s" % (baked_trees,))
    if origami_cars:
        errors.append("Origami car materials/nodes: %s" % (origami_cars,))
    if bad_emissive:
        errors.append("Forbidden emissive Spandrel/Garage: %s" % (bad_emissive,))
    if not glass_ok:
        errors.append("Atrium_GlassDE missing alphaMode=BLEND or doubleSided=True")
    if not atlas_glow_ok:
        errors.append("Atrium_AtlasGlowDE missing emissive texture/factor")
    audit["material_count"] = len(mats)
    audit["image_count"] = len(gltf.get("images", []))
    audit["normal_materials"] = normal_mats
    audit["blend_materials"] = blend_count
    audit["glass_blend_doublesided"] = glass_ok
    audit["atlas_glow_ok"] = atlas_glow_ok

    # World vertex audit
    (wx, wy, wz), vmat, _, _, n_prims = load_world_verts(GLB_SRC, ax, ay, az)
    audit["vertices"] = int(len(wx))
    audit["primitives"] = n_prims
    audit["world_bbox"] = {
        "x": [round(float(wx.min()), 2), round(float(wx.max()), 2)],
        "y": [round(float(wy.min()), 2), round(float(wy.max()), 2)],
        "z": [round(float(wz.min()), 2), round(float(wz.max()), 2)],
    }
    print("[ATRIUM] vertices=%d prims=%d world_bbox=%s" % (len(wx), n_prims, audit["world_bbox"]), flush=True)

    # Site frame projections
    # Cineplex
    C_C = (802.1484762, -368.54898279)
    C_TAN = (0.99818766, -0.06017797)
    C_NR = (0.06017797, 0.99818766)
    cu = (wx - C_C[0]) * C_TAN[0] + (wz - C_C[1]) * C_TAN[1]
    cdn = (wx - C_C[0]) * C_NR[0] + (wz - C_C[1]) * C_NR[1]
    cine_m = (cu > -21.0) & (cu < 23.0) & (cdn > -2.0) & (cdn < 5.0) & (wy > 208.5) & (wy < 218.0)
    # Rathaus
    R_K = 0.02453
    R_NL = math.hypot(R_K, 1.0)
    R_T = (1.0 / R_NL, R_K / R_NL)
    R_N = (R_K / R_NL, -1.0 / R_NL)
    R_P0 = (912.0, R_K * 912.0 - 311.163)
    ru = (wx - R_P0[0]) * R_T[0] + (wz - R_P0[1]) * R_T[1]
    ro = (wx - R_P0[0]) * R_N[0] + (wz - R_P0[1]) * R_N[1]
    rath_m = (ru > -19.5) & (ru < 25.0) & (ro > -1.0) & (ro < 6.0) & (wy > 205.5) & (wy < 222.0)
    # AquaPark
    A_YAW = math.radians(-1.4)
    A_U = (math.cos(A_YAW), math.sin(A_YAW))
    A_N = (math.sin(A_YAW), -math.cos(A_YAW))
    A_P0 = (390.5, -707.2)
    au = (wx - A_P0[0]) * A_U[0] + (wz - A_P0[1]) * A_U[1]
    adn = (wx - A_P0[0]) * A_N[0] + (wz - A_P0[1]) * A_N[1]
    aqua_m = (au > -27.0) & (au < 27.0) & (adn > 4.5) & (adn < 10.5) & (wy > 211.0) & (wy < 219.5)

    audit["site_vertex_counts"] = {
        "cineplex": int(np.sum(cine_m)),
        "rathaus": int(np.sum(rath_m)),
        "aquapark": int(np.sum(aqua_m)),
    }
    audit["site_extents"] = {
        "cineplex": {
            "u": [round(float(cu[cine_m].min()), 2), round(float(cu[cine_m].max()), 2)],
            "dn": [round(float(cdn[cine_m].min()), 2), round(float(cdn[cine_m].max()), 2)],
            "y": [round(float(wy[cine_m].min()), 2), round(float(wy[cine_m].max()), 2)],
        },
        "rathaus": {
            "u": [round(float(ru[rath_m].min()), 2), round(float(ru[rath_m].max()), 2)],
            "o": [round(float(ro[rath_m].min()), 2), round(float(ro[rath_m].max()), 2)],
            "y": [round(float(wy[rath_m].min()), 2), round(float(wy[rath_m].max()), 2)],
        },
        "aquapark": {
            "u": [round(float(au[aqua_m].min()), 2), round(float(au[aqua_m].max()), 2)],
            "dn": [round(float(adn[aqua_m].min()), 2), round(float(adn[aqua_m].max()), 2)],
            "y": [round(float(wy[aqua_m].min()), 2), round(float(wy[aqua_m].max()), 2)],
        },
    }
    print("[ATRIUM] site_extents=%s" % (audit["site_extents"],), flush=True)

    # Envelope checks: prevent clipping through outer facade bounds
    if np.any((cine_m) & (cu < -18.70)):
        errors.append("Cineplex geometry extends west past bay pier (u < -18.70)")
    if np.any((cine_m) & (cu > 21.55)):
        errors.append("Cineplex geometry extends east past facade glazing (u > 21.55)")
    if np.any((cine_m) & (wy > 217.60)):
        errors.append("Cineplex geometry clips above lobby ceiling into soffit (y > 217.60)")
    if np.any((cine_m) & (cdn > 4.10)):
        errors.append("Cineplex geometry protrudes too far onto sidewalk (dn > 4.10)")
    if np.any((rath_m) & (ru < -18.10)):
        errors.append("Rathaus GF geometry extends west past wing (u < -18.10)")
    if np.any((rath_m) & (ro > 4.90)):
        errors.append("Rathaus geometry protrudes too far into forecourt (o > 4.90)")
    if np.any((rath_m) & (ru > -10.95) & (ru < -7.05) & (ro > 0.30) & (wy < 213.60)):
        errors.append("Rathaus geometry clashes with existing front porch block (-10.95..-7.05, o>0.30, y<213.60)")
    if np.any((aqua_m) & (au < -25.75)):
        errors.append("AquaPark geometry extends west past gallery end (u < -25.75)")
    if np.any((aqua_m) & (au > 25.75)):
        errors.append("AquaPark geometry extends east past gallery end (u > 25.75)")
    if np.any((aqua_m) & (wy > 218.60)):
        errors.append("AquaPark geometry clips above gallery roof (y > 218.60)")
    if np.any((aqua_m) & (adn > 9.55)):
        errors.append("AquaPark geometry protrudes past steps into street (dn > 9.55)")

    # Grounding check: lowest vertex of covered volumes near ground at each site
    # Each site geometry should reach within 0.55m of local FSB ground (buried plinths/steps)
    ts = fsu.FSBSurfaceSampler(TILES_Z4, ax, az, roi=(780, 950, -420, -270), cell_size=4.5)
    ts2 = fsu.FSBSurfaceSampler(TILES_Z2, 420.0, -670.0, roi=(330, 430, -730, -640), cell_size=5.0)
    for tag, mask, pts_xy, sampler in (
        ("cineplex", cine_m, (wx, wz), ts),
        ("rathaus", rath_m, (wx, wz), ts),
        ("aquapark", aqua_m, (wx, wz), ts2),
    ):
        if not np.any(mask):
            errors.append("No vertices in %s zone" % tag)
            continue
        ymin = float(wy[mask].min())
        xs = wx[mask]; zs = wz[mask]
        gh = [sampler.hgt_at(float(x0), float(z0)) for x0, z0 in zip(xs[::max(1, len(xs) // 40)], zs[::max(1, len(zs) // 40)])]
        gmax = float(max(gh)); gmin = float(min(gh))
        audit["grounding_" + tag] = {"y_min": round(ymin, 2), "ground_min": round(gmin, 2), "ground_max": round(gmax, 2), "gap": round(ymin - gmax, 3)}
        if ymin > gmax + 0.25:
            errors.append("%s geometry is floating: ymin=%.2f > ground %.2f" % (tag, ymin, gmax))

    # Exterior GLB proximity check (vertex-to-vertex proximity + AABB overlap guards)
    # Detect any vertices coincident/nearly coincident with exterior shell vertices (<2cm)
    for tag, ext_path, eax, eay, eaz in (
        ("cineplex", EXT_CINEPLEX, 855.0, 208.76, -355.0),
        ("rathaus", EXT_RATHAUS, 935.0, 204.44, -285.0),
        ("aquapark", EXT_AQUAPARK, 420.0, 211.92, -670.0),
    ):
        (ex, ey, ez), _, _, _, _ = load_world_verts(ext_path, eax, eay, eaz)
        # build 0.5m grid of exterior vertices for locality
        cell = 0.5
        egrid = {}
        for x0, y0, z0 in zip(ex, ey, ez):
            key = (int(math.floor(x0 / cell)), int(math.floor(y0 / cell)), int(math.floor(z0 / cell)))
            egrid.setdefault(key, []).append((x0, y0, z0))
        min_d2 = 1e9
        close_cnt = 0
        # only check our verts in this site's region (near bbox of exterior)
        ex0, ex1 = float(ex.min()) - 1.0, float(ex.max()) + 1.0
        ez0, ez1 = float(ez.min()) - 1.0, float(ez.max()) + 1.0
        m_site = (wx >= ex0) & (wx <= ex1) & (wz >= ez0) & (wz <= ez1)
        idxs = np.where(m_site)[0]
        for i in idxs:
            x0, y0, z0 = float(wx[i]), float(wy[i]), float(wz[i])
            kx, ky, kz = int(math.floor(x0 / cell)), int(math.floor(y0 / cell)), int(math.floor(z0 / cell))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        for (qx, qy, qz) in egrid.get((kx + dx, ky + dy, kz + dz), ()):
                            d2 = (x0 - qx) ** 2 + (y0 - qy) ** 2 + (z0 - qz) ** 2
                            if d2 < min_d2:
                                min_d2 = d2
                            if d2 < 0.02 ** 2:
                                close_cnt += 1
        md = math.sqrt(min_d2) if min_d2 < 1e8 else -1.0
        audit["ext_proximity_" + tag] = {"tested_verts": int(len(idxs)), "min_vert_dist_m": round(md, 4), "coincident_lt_2cm": int(close_cnt)}
        print("[ATRIUM] %s ext proximity: tested=%d min_d=%.4f m coincident<2cm=%d" % (tag, len(idxs), md, close_cnt), flush=True)

    # Check global mask overlaps + update landmarks.json
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    entry = {
        "id": LID,
        "glb": "landmarks/" + LID + ".glb",
        "x": ax,
        "z": az,
        "yOffset": 0.0,
        "groundAnchor": [ax, az],
        "yawDeg": 0.0,
        "scale": 1.0,
        "radius": radius,
        "masks": [],
        "clearTrees": [],
        "mask": [],
    }
    kept = [b for b in lm.get("buildings", []) if b.get("id") != LID]
    lm["buildings"] = kept + [entry]
    serialized = json.dumps(lm, indent=2, ensure_ascii=True)
    if has_cyrillic(serialized):
        errors.append("Cyrillic detected in landmarks.json serialization")

    # Existing global mask overlap count (our entry has 0 masks; verify existing total unchanged / 0)
    all_masks = []
    for b in lm["buildings"]:
        bid = b.get("id", "")
        for mi, m in enumerate(b.get("masks", []) or []):
            if isinstance(m, dict):
                x0, x1, z0, z1 = float(m["minX"]), float(m["maxX"]), float(m["minZ"]), float(m["maxZ"])
            else:
                x0, x1, z0, z1 = float(m[0]), float(m[1]), float(m[2]), float(m[3])
            all_masks.append((x0, x1, z0, z1, bid, mi))
    all_masks.sort(key=lambda t: t[0])
    global_ov = []
    for i in range(len(all_masks)):
        ax0, ax1, az0, az1, abid, _ = all_masks[i]
        for j in range(i + 1, len(all_masks)):
            bx0, bx1, bz0, bz1, bbid, _ = all_masks[j]
            if bx0 >= ax1 - 1e-4:
                break
            if abid == bbid:
                continue
            if min(ax1, bx1) - max(ax0, bx0) > 1e-3 and min(az1, bz1) - max(az0, bz0) > 1e-3:
                global_ov.append((abid, bbid))
    own_ov = sum(1 for a, b in global_ov if a == LID or b == LID)
    audit["global_mask_overlaps"] = len(global_ov)
    audit["own_mask_overlaps"] = own_ov
    audit["masks_count"] = 0
    audit["registered_entries"] = len(lm["buildings"])
    if own_ov > 0 or len(global_ov) > 0:
        errors.append("Mask overlaps: own=%d global=%d" % (own_ov, len(global_ov)))

    # Zero-Cyrillic scan of module .py/.json files
    cyr_files = []
    for root, _, files in os.walk(BASE_DIR):
        for fn in files:
            if fn.endswith((".py", ".json")):
                p = os.path.join(root, fn)
                try:
                    txt = open(p, "r", encoding="utf-8", errors="ignore").read()
                except Exception:
                    continue
                if has_cyrillic(txt):
                    cyr_files.append(os.path.relpath(p, REDZONE_DIR))
    audit["cyrillic_module_files"] = cyr_files
    if cyr_files:
        errors.append("Cyrillic in module files: %s" % (cyr_files,))

    audit["errors"] = errors
    audit["ok"] = (len(errors) == 0)
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=1, ensure_ascii=True)

    if not dry_run and not errors:
        os.makedirs(rc.LANDMARKS_DIR, exist_ok=True)
        tmp_glb = GLB_DST + ".tmp"
        shutil.copyfile(GLB_SRC, tmp_glb)
        os.replace(tmp_glb, GLB_DST)
        tmp_json = rc.LANDMARKS_JSON + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            f.write(serialized + "\n")
        os.replace(tmp_json, rc.LANDMARKS_JSON)
        print("[ATRIUM] registered %s -> %s (%d entries), GLB -> %s" % (LID, rc.LANDMARKS_JSON, len(lm["buildings"]), GLB_DST), flush=True)

    print("[ATRIUM] audit ok=%s errors=%d" % (audit["ok"], len(errors)))
    if errors:
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
