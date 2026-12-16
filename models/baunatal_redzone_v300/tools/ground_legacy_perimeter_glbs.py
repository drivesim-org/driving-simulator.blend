#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Non-destructive grounding pass for legacy Baunatal perimeter GLBs (baunatal_*),
excluding strict keep-out THA 5-7 / ZOB / Z* landmarks.

What it does:
  1. Removes unreferenced (orphan) vertices from GLB buffers (for example, after
     Z7 trimming baunatal_maximilian_kolbe_south.glb still had 25k+ dangling
     vertices that QA counted as floating components).
  2. Snaps genuinely floating ground objects to the exact FSBSurfaceSampler
     terrain (12 tiles including 399_400):
       - flat paint markings (ParkingLineWhiteDE, WhiteStallMarkDE): per-vertex
         conform to local FSB + 0.012 m;
       - concrete wheel stops (ConcretePlinthDE, h<=0.16, span<=2.5): bottom
         conforms to local FSB + 0.012 m, top follows rigidly;
       - garage doors/trims (GarageDoorSteelDE, WhiteTrimDE door shells) and
         standalone bin bodies (AnthraciteTrimDE): rigid downward shift by
         (QA gap - 0.015 m).
  3. Leaves architectural overhangs (roofs, balconies, eaves, canopies, entrance
     stairs, bins on enclosures, benches/fences with embedded posts, overhead
     catenary hardware and bridge spans) untouched.

Hard gates preserved: <= 3.45 MiB, baseline JPEG/PNG (SOF0), 0 Draco, 0 WebP,
0 Cyrillic in GLB JSON, 0 asphalt road hits.
"""
import argparse
import collections
import json
import os
import shutil
import struct
import sys
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
if REDZONE_DIR not in sys.path:
    sys.path.insert(0, REDZONE_DIR)
import redzone_common as rc
import qa_levitation_curb_collision_audit as qa

LANDMARKS_DIR = rc.LANDMARKS_DIR
BACKUP_DIR = os.environ.get(
    "LEGACY_GROUND_BACKUP_DIR",
    "/home/user/.gemini/antigravity/brain/82a15044-e18a-4cf3-a505-d56cd01b21cb/scratch/orig_backups",
)
TARGETS = [
    "baunatal_maximilian_kolbe_south.glb",
    "baunatal_max_planck_courtyards.glb",
    "baunatal_altenritter_north_courtyards.glb",
    "baunatal_altenritter_erlenbach_courtyards.glb",
    "baunatal_rudolf_diesel_west_courtyards.glb",
    "baunatal_stadtmitte_west_courtyards.glb",
    "baunatal_stadtmitte_lindenhof_courtyards.glb",
    "baunatal_grossenritte_mid_bridge.glb",
    "baunatal_stadtmitte_south_courtyards.glb",
    "baunatal_altenbauna_east_courtyards.glb",
    "baunatal_altenritte_historic.glb",
]


def load_entries():
    lms = json.load(open(rc.LANDMARKS_JSON))["buildings"]
    ents = {}
    for b in lms:
        glb = b.get("glb") or f"landmarks/{b['id']}.glb"
        bn = os.path.basename(glb)
        if bn in TARGETS and bn not in ents:
            e = dict(b)
            e["_glb_path"] = os.path.join(LANDMARKS_DIR, bn)
            ents[bn] = e
    return ents


class ParsedGLB:
    """Minimal GLB v2 parser/writer for targeted POSITION edits and repacking."""
    def __init__(self, path):
        self.path = path
        raw = open(path, "rb").read()
        magic, ver, length = struct.unpack_from("<III", raw, 0)
        assert magic == 0x46546C67 and ver == 2, f"Not GLB v2: {path}"
        jlen, jtype = struct.unpack_from("<II", raw, 12)
        assert jtype == 0x4E4F534A
        self.gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
        bh = 20 + jlen
        blen, btype = struct.unpack_from("<II", raw, bh)
        assert btype == 0x004E4942
        self.bin = raw[bh + 8:bh + 8 + blen]
        self.raw_size = len(raw)
        self._validate_layout()

    def _validate_layout(self):
        g = self.gltf
        assert len(g.get("nodes", [])) == 1, "Expected single node"
        nd = g["nodes"][0]
        for k in ("translation", "rotation", "scale", "matrix"):
            assert k not in nd, f"Unexpected node TRS: {k}"
        assert len(g.get("meshes", [])) == 1, "Expected single mesh"
        self.bvs = g["bufferViews"]
        self.accs = g["accessors"]
        used = {}
        for ai, a in enumerate(self.accs):
            bi = a.get("bufferView")
            if bi is None:
                continue
            assert bi not in used, f"bufferView {bi} shared by multiple accessors"
            used[bi] = ai
        self.bv_to_acc = used
        for im in g.get("images", []):
            if "bufferView" in im:
                assert im["bufferView"] not in self.bv_to_acc, "Image shares bufferView with accessor"

    def acc_info(self, idx):
        a = self.accs[idx]
        bv = self.bvs[a["bufferView"]]
        off = int(bv.get("byteOffset", 0)) + int(a.get("byteOffset", 0))
        stride = int(bv.get("byteStride", 0))
        comp = {5120: np.int8, 5121: np.uint8, 5122: np.int16,
                5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        cnt = int(a["count"])
        dt = np.dtype(comp).newbyteorder("<")
        if stride and stride != dt.itemsize * ncomp:
            arr = np.empty((cnt, ncomp), dtype=dt)
            for i in range(cnt):
                arr[i] = np.frombuffer(self.bin, dtype=dt, count=ncomp, offset=off + i * stride)
        else:
            arr = np.frombuffer(self.bin, dtype=dt, count=cnt * ncomp, offset=off).reshape(cnt, ncomp).copy()
        return arr, a["bufferView"]

    def set_bv_bytes(self, bv_idx, raw_bytes):
        if not hasattr(self, "_overrides"):
            self._overrides = {}
        self._overrides[bv_idx] = bytes(raw_bytes)

    def write(self, dst_path, max_mib=3.45):
        g = self.gltf
        ov = getattr(self, "_overrides", {})
        new_bin = bytearray()
        new_bvs = []
        for bi, bv in enumerate(self.bvs):
            if bi in ov:
                raw = ov[bi]
            else:
                off = int(bv.get("byteOffset", 0))
                ln = int(bv["byteLength"])
                raw = self.bin[off:off + ln]
            while len(new_bin) % 4 != 0:
                new_bin.append(0)
            nb = dict(bv)
            nb["byteOffset"] = len(new_bin)
            nb["byteLength"] = len(raw)
            if bi in ov:
                nb.pop("byteStride", None)
            new_bin.extend(raw)
            new_bvs.append(nb)
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        g["bufferViews"] = new_bvs
        g["buffers"][0]["byteLength"] = len(new_bin)
        jbytes = json.dumps(g, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        while len(jbytes) % 4 != 0:
            jbytes += b" "
        total = 12 + 8 + len(jbytes) + 8 + len(new_bin)
        assert total <= int(max_mib * 1048576), f"{dst_path} exceeds {max_mib} MiB: {total/1048576:.2f}"
        tmp = dst_path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total))
            f.write(struct.pack("<II", len(jbytes), 0x4E4F534A))
            f.write(jbytes)
            f.write(struct.pack("<II", len(new_bin), 0x004E4942))
            f.write(new_bin)
        os.replace(tmp, dst_path)
        return total

    def write_modified_bv(self, acc_idx, arr):
        """Write typed array into this accessor's bufferView and update accessor."""
        a = self.accs[acc_idx]
        bi = a["bufferView"]
        arr = np.ascontiguousarray(arr)
        dt = np.dtype({5120: np.int8, 5121: np.uint8, 5122: np.int16,
                       5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]).newbyteorder("<")
        out = arr.astype(dt, copy=False)
        self.set_bv_bytes(bi, out.tobytes())
        a["count"] = int(out.shape[0])
        if a.get("type") == "VEC3" and a["componentType"] == 5126:
            arr64 = out.astype(np.float64)
            a["min"] = [float(x) for x in arr64.min(axis=0)]
            a["max"] = [float(x) for x in arr64.max(axis=0)]
        return out


def validate_glb(path):
    ok, rep = rc.validate_glb_hard_gates(path, max_mib=3.45)
    assert ok, f"Hard gate fail {path}: {rep['errors']}"
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jtxt = raw[20:20 + jlen].decode("utf-8")
    assert not any("\u0400" <= ch <= "\u04ff" for ch in jtxt), f"Cyrillic in {path}"
    assert "KHR_draco_mesh_compression" not in jtxt and "EXT_texture_webp" not in jtxt
    g = json.loads(jtxt)
    for im in g.get("images", []):
        assert im.get("mimeType") in ("image/jpeg", "image/png"), im
    return rep


def parse_primitives(pg):
    prims = []
    mats = pg.gltf.get("materials", [])
    mesh = pg.gltf["meshes"][0]
    v_off = 0
    for pj in mesh.get("primitives", []):
        attrs = pj.get("attributes", {})
        assert "POSITION" in attrs and "NORMAL" in attrs and "TEXCOORD_0" in attrs and "indices" in pj
        pos, pb = pg.acc_info(attrs["POSITION"])
        nor, nb = pg.acc_info(attrs["NORMAL"])
        uv, ub = pg.acc_info(attrs["TEXCOORD_0"])
        idx, ib = pg.acc_info(pj["indices"])
        mi = pj.get("material", -1)
        mname = mats[mi]["name"] if 0 <= mi < len(mats) else f"mat_{mi}"
        prims.append(dict(
            pos=pos.reshape(-1, 3), nor=nor.reshape(-1, 3), uv=uv.reshape(-1, 2),
            idx=idx.reshape(-1), pos_acc=attrs["POSITION"], nor_acc=attrs["NORMAL"],
            uv_acc=attrs["TEXCOORD_0"], idx_acc=pj["indices"], mat=mname,
            v_off=v_off, nv=len(pos),
        ))
        v_off += len(pos)
    return prims


def compact_unreferenced(pg, prims, backup_path, dst_path):
    """Remove vertices not referenced by triangles and repack index/attributes."""
    removed = 0
    changed = False
    for pi, pr in enumerate(prims):
        idx = pr["idx"].astype(np.int64)
        if len(idx):
            used = np.zeros(pr["nv"], dtype=bool)
            used[idx[idx < pr["nv"]]] = True
        else:
            used = np.zeros(pr["nv"], dtype=bool)
        n_unused = int((~used).sum())
        if n_unused > 0:
            changed = True
            removed += n_unused
            mapping = np.full(pr["nv"], -1, dtype=np.int64)
            mapping[used] = np.arange(int(used.sum()))
            new_pos = pr["pos"][used]
            new_nor = pr["nor"][used]
            new_uv = pr["uv"][used]
            new_idx = mapping[idx]
            assert new_idx.max(initial=0) < 65535 and new_idx.min(initial=0) >= 0
            pg.write_modified_bv(pr["pos_acc"], new_pos)
            pg.write_modified_bv(pr["nor_acc"], new_nor)
            pg.write_modified_bv(pr["uv_acc"], new_uv)
            pg.write_modified_bv(pr["idx_acc"], new_idx.astype(np.uint16))
            pr["pos"] = new_pos
            pr["nor"] = new_nor
            pr["uv"] = new_uv
            pr["idx"] = new_idx.astype(np.uint16)
            pr["nv"] = len(new_pos)
    off = 0
    for pr in prims:
        pr["v_off"] = off
        off += pr["nv"]
    if changed:
        total = pg.write(dst_path)
    else:
        total = pg.raw_size
    return removed, total


# -------------------- QA Gate 1 compatible logic --------------------

def qa_component_stats(wpos, tris, vert_mat, pl, fsb):
    cl, ncomp = qa.find_components(wpos, tris, weld_cell=0.15)
    order = np.argsort(cl)
    sl = cl[order]
    uniq, starts = np.unique(sl, return_index=True)
    groups = {}
    for i in range(len(uniq)):
        s0 = int(starts[i])
        s1 = int(starts[i + 1]) if i + 1 < len(uniq) else len(wpos)
        groups[int(uniq[i])] = order[s0:s1]
    summaries = {}
    for cid, vids in groups.items():
        if len(vids) < 3:
            continue
        cp = wpos[vids]
        lo = cp.min(axis=0)
        hi = cp.max(axis=0)
        span = float(max(hi[0] - lo[0], hi[2] - lo[2]))
        ch = float(hi[1] - lo[1])
        by = float(lo[1])
        ty = float(hi[1])
        yt = by + max(0.05, min(0.5, ch * 0.1))
        bm = cp[:, 1] <= yt
        bp = cp[bm] if np.any(bm) else cp
        step = max(1, len(bp) // 12)
        sub = bp[::step]
        sx = np.concatenate([sub[:, 0], [lo[0], hi[0], lo[0], hi[0], (lo[0] + hi[0]) * 0.5]])
        sz = np.concatenate([sub[:, 2], [lo[2], lo[2], hi[2], hi[2], (lo[2] + hi[2]) * 0.5]])
        fv = []
        rv = []
        for xq, zq in zip(sx, sz):
            xq, zq = float(xq), float(zq)
            if -460.0 <= xq <= 1260.0 and -820.0 <= zq <= 345.0:
                fv.append(fsb.surface_y(xq, zq, mode="max_ground"))
                rv.append(fsb.surface_y(xq, zq, mode="road"))
        if not fv:
            continue
        fmin = min(fv)
        fmed = float(np.median(fv))
        rmed = float(np.median(rv))
        if span <= 8.0:
            gap = by - fmin
        else:
            s2 = bp[::max(1, len(bp) // 40)]
            gs = [float(p[1]) - fsb.surface_y(float(p[0]), float(p[2]), mode="max_ground")
                  for p in s2 if -460.0 <= p[0] <= 1260.0 and -820.0 <= p[2] <= 345.0]
            gap = float(np.percentile(gs, 10)) if gs else (by - fmin)
        mats_sampled = sorted(set(str(vert_mat[int(vi)]) for vi in vids[::max(1, len(vids) // 12)]))
        botw = max(hi[0] - lo[0], hi[2] - lo[2])
        if len(vids) >= 10:
            bb = cp[cp[:, 1] <= by + min(1.5, max(0.2, ch * 0.35))]
            if len(bb):
                botw = float(max(bb[:, 0].max() - bb[:, 0].min(), bb[:, 2].max() - bb[:, 2].min()))
        summaries[int(cid)] = dict(
            cid=int(cid), vids=vids, lo=lo, hi=hi, nv=len(vids), span=span,
            ch=ch, by=by, ty=ty, fmin=fmin, fmed=fmed, rmed=rmed, gap=float(gap),
            mats=mats_sampled, mstr=" ".join(mats_sampled).lower(), botw=botw,
        )
    return groups, summaries


def qa_floating_ids(entry, summaries, fsb, all_mats_by_cid):
    is_streetscape = any(k in entry["id"].lower() for k in (
        "streetscape", "plaza", "ground", "island", "rail", "overpass", "wheelset", "canopy"))
    grounded_structures = [cs for cs in summaries.values()
                           if cs["gap"] <= 0.30 and cs["nv"] >= 20 and cs["span"] >= 1.5]
    grounded_poles = [cs for cs in summaries.values()
                      if cs["gap"] <= 0.25 and cs["ch"] >= 2.0 and cs["botw"] <= 0.75]
    floating = {}
    for cid, cs in summaries.items():
        lo, hi = cs["lo"], cs["hi"]
        span, ch, by, ty = cs["span"], cs["ch"], cs["by"], cs["ty"]
        gap, fmed, rmed = cs["gap"], cs["fmed"], cs["rmed"]
        mstr = cs["mstr"]
        if gap <= 0.05:
            continue
        is_wire = any(k in mstr for k in ("catenary", "wire", "cable", "hoist")) or (
            ch < 0.35 and span > 4.0 and cs["nv"] < 400)
        is_bridge = (by - max(fmed, rmed) >= 4.8 or gap >= 4.8) and (
            (span >= 6.0 and ch < 3.0) or "bridge" in mstr or "overpass" in entry["id"].lower()) and (fmed > 0)
        pole_sup = False
        if ch < 3.0 and span < 3.0 and gap > 0.20:
            for ps in grounded_poles:
                ox = min(hi[0] + 0.85, ps["hi"][0]) - max(lo[0] - 0.85, ps["lo"][0])
                oz = min(hi[2] + 0.85, ps["hi"][2]) - max(lo[2] - 0.85, ps["lo"][2])
                if ox > 0 and oz > 0 and (ps["hi"][1] >= by - 1.0 and ps["lo"][1] <= by + 0.5):
                    pole_sup = True
                    break
        b_att = False
        if not is_streetscape and not pole_sup and gap > 0.20:
            cxc = 0.5 * (lo[0] + hi[0])
            czc = 0.5 * (lo[2] + hi[2])
            for st in grounded_structures:
                slo, shi = st["lo"], st["hi"]
                ox = min(hi[0] + 0.85, shi[0]) - max(lo[0] - 0.85, slo[0])
                oz = min(hi[2] + 0.85, shi[2]) - max(lo[2] - 0.85, slo[2])
                if ox <= 0 or oz <= 0:
                    continue
                if slo[1] <= ty + 0.85 and shi[1] >= by - 0.85:
                    b_att = True
                    break
                if slo[0] <= cxc <= shi[0] and slo[2] <= czc <= shi[2]:
                    b_att = True
                    break
        if is_wire or is_bridge or pole_sup or b_att:
            continue
        floating[cid] = cs
    return floating


def compute_gap_for_cp(wpos, vids, fsb):
    cp = wpos[vids]
    lo, hi = cp.min(axis=0), cp.max(axis=0)
    span = float(max(hi[0] - lo[0], hi[2] - lo[2]))
    ch = float(hi[1] - lo[1])
    by = float(lo[1])
    yt = by + max(0.05, min(0.5, ch * 0.1))
    bm = cp[:, 1] <= yt
    bp = cp[bm] if np.any(bm) else cp
    step = max(1, len(bp) // 12)
    sub = bp[::step]
    sx = np.concatenate([sub[:, 0], [lo[0], hi[0], lo[0], hi[0], (lo[0] + hi[0]) * 0.5]])
    sz = np.concatenate([sub[:, 2], [lo[2], lo[2], hi[2], hi[2], (lo[2] + hi[2]) * 0.5]])
    fv = []
    for xq, zq in zip(sx, sz):
        xq, zq = float(xq), float(zq)
        if -460.0 <= xq <= 1260.0 and -820.0 <= zq <= 345.0:
            fv.append(fsb.surface_y(xq, zq, mode="max_ground"))
    if not fv:
        return 0.0
    fmin = min(fv)
    if span <= 8.0:
        return by - fmin
    s2 = bp[::max(1, len(bp) // 40)]
    gs = [float(p[1]) - fsb.surface_y(float(p[0]), float(p[2]), mode="max_ground")
          for p in s2 if -460.0 <= p[0] <= 1260.0 and -820.0 <= p[2] <= 345.0]
    return float(np.percentile(gs, 10)) if gs else (by - fmin)


def classify_component(full_mats, span, ch):
    low = " ".join(str(m).lower() for m in full_mats)
    norm = set(str(m) for m in full_mats)
    if "garagedoorsteelde" in low:
        # individual leaves, leaves with trim, and welded multi-bay rows
        if 1.6 <= span <= 20.0 and 1.8 <= ch <= 2.7:
            return "garage_door"
        return None
    if "whitetrimde" in low and 1.5 <= span <= 3.6 and 1.8 <= ch <= 3.0:
        return "garage_door"
    if "parkinglinewhitede" in low or "whitestallmarkde" in low:
        if "wastebin" in low or "garagedoor" in low or "entrancedoor" in low:
            return None
        return "paint"
    if norm == {"AnthraciteTrimDE"} and 0.6 <= ch <= 1.2 and 0.4 <= span <= 1.8:
        # wheelie bin bodies without lids on pads
        return "bin_body"
    if "concreteplinthde" in low and "wastebin" not in low:
        if 0.08 <= ch <= 0.16 and 1.0 <= span <= 2.5:
            return "wheel_stop"
        return None
    return None


def apply_grounding(entry, glb_path, fsb, apply_writes=True, dry_run=False):
    qa._GLB_CACHE.pop(glb_path, None)
    g = qa.load_glb(glb_path)
    pl = qa.compute_placement(entry, g["box"], fsb)
    assert abs(pl["scale"] - 1.0) < 1e-9 and abs(pl["yaw"]) < 1e-9 and abs(pl["y_offset"]) < 1e-9, \
        f"Unexpected placement for {glb_path}: {pl}"
    wpos0 = qa.model_to_world(g["all_pos"], pl)
    tris = g["all_tris"]
    vert_mat = g["vert_mat"]
    pg = ParsedGLB(glb_path)
    prims = parse_primitives(pg)
    assert sum(p["nv"] for p in prims) == len(wpos0), "Vertex count mismatch on parse"
    mat_by_gid = np.empty(len(wpos0), dtype=object)
    prim_of_gid = np.empty(len(wpos0), dtype=np.int32)
    local_idx_of_gid = np.empty(len(wpos0), dtype=np.int32)
    for pi, pr in enumerate(prims):
        s, e = pr["v_off"], pr["v_off"] + pr["nv"]
        mat_by_gid[s:e] = pr["mat"]
        prim_of_gid[s:e] = pi
        local_idx_of_gid[s:e] = np.arange(pr["nv"], dtype=np.int32)

    wpos = wpos0.copy()
    groups, summaries = qa_component_stats(wpos, tris, vert_mat, pl, fsb)
    full_mats_by_cid = {}
    for cid, cs in summaries.items():
        vids = summaries[cid]["vids"]
        full_mats_by_cid[cid] = sorted(set(str(mat_by_gid[int(v)]) for v in vids))
    floating = qa_floating_ids(entry, summaries, fsb, full_mats_by_cid)

    to_fix = {}
    actions = collections.Counter()
    skipped = collections.Counter()
    for cid, cs in summaries.items():
        fset = full_mats_by_cid.get(cid, cs["mats"])
        kind = classify_component(fset, cs["span"], cs["ch"])
        if kind is None:
            continue
        if kind in ("paint", "wheel_stop", "bin_body"):
            if cs["gap"] > 0.045:
                to_fix[cid] = kind
        elif kind == "garage_door":
            if cid in floating:
                to_fix[cid] = kind
            elif cs["gap"] > 0.045 and cs["span"] > 4.5:
                # welded multi-bay door rows (QA uses 10th-percentile gap along length)
                to_fix[cid] = kind
            elif cs["gap"] > 0.045:
                skipped["garage_door_building_attached"] += 1

    modified_world_gids = set()
    delta_info = []
    for cid, kind in sorted(to_fix.items()):
        cs = summaries[cid]
        vids = cs["vids"]
        if kind in ("garage_door", "bin_body"):
            gap0 = compute_gap_for_cp(wpos, vids, fsb)
            if gap0 <= 0.045:
                skipped[kind] += 1
                continue
            delta = -(gap0 - 0.015)
            wpos[vids, 1] += delta
            gap1 = compute_gap_for_cp(wpos, vids, fsb)
            if gap1 > 0.045:
                delta2 = -(gap1 - 0.01)
                wpos[vids, 1] += delta2
                delta += delta2
                gap1 = compute_gap_for_cp(wpos, vids, fsb)
            actions[kind] += 1
            delta_info.append((kind, cid, gap0, gap1, delta))
            modified_world_gids.update(int(v) for v in vids)
        elif kind == "paint":
            for vi in vids:
                x, z = float(wpos[vi, 0]), float(wpos[vi, 2])
                if -460.0 <= x <= 1260.0 and -820.0 <= z <= 345.0:
                    wpos[vi, 1] = fsb.surface_y(x, z, mode="max_ground") + 0.012
            gap1 = compute_gap_for_cp(wpos, vids, fsb)
            for _ in range(4):
                if gap1 <= 0.042:
                    break
                d2 = -(gap1 - 0.012)
                wpos[vids, 1] += d2
                gap1 = compute_gap_for_cp(wpos, vids, fsb)
            actions[kind] += 1
            delta_info.append((kind, cid, cs["gap"], gap1, 0.0))
            modified_world_gids.update(int(v) for v in vids)
        elif kind == "wheel_stop":
            cp0 = wpos[vids]
            lo0, hi0 = cp0.min(axis=0), cp0.max(axis=0)
            by0 = float(lo0[1])
            ch0 = float(hi0[1] - lo0[1])
            yt = by0 + max(0.05, min(0.5, ch0 * 0.1))
            bm = cp0[:, 1] <= yt
            bp_idx = vids[bm] if np.any(bm) else vids
            keys = {}
            for vi in bp_idx:
                k = (round(float(wpos[vi, 0]), 3), round(float(wpos[vi, 2]), 3))
                keys.setdefault(k, []).append(int(vi))
            col_keys = list(keys.keys())
            col_vals = []
            for k in col_keys:
                ys = np.array([wpos[vi, 1] for vi in keys[k]], dtype=np.float64)
                xy = float(np.median(ys))
                sy = fsb.surface_y(k[0], k[1], mode="max_ground") + 0.012
                col_vals.append(sy - xy)
            col_vals = np.array(col_vals, dtype=np.float64)
            ck = np.array(col_keys, dtype=np.float64)
            for vi in vids:
                x, z = float(wpos[vi, 0]), float(wpos[vi, 2])
                d2 = (ck[:, 0] - x) ** 2 + (ck[:, 1] - z) ** 2
                j = int(np.argmin(d2))
                wpos[vi, 1] += col_vals[j]
            gap1 = compute_gap_for_cp(wpos, vids, fsb)
            for _ in range(4):
                if gap1 <= 0.042:
                    break
                d2 = -(gap1 - 0.012)
                wpos[vids, 1] += d2
                gap1 = compute_gap_for_cp(wpos, vids, fsb)
            actions[kind] += 1
            delta_info.append((kind, cid, cs["gap"], gap1, float(col_vals.mean())))
            modified_world_gids.update(int(v) for v in vids)

    road_hits = 0
    for cid in to_fix:
        vids = summaries[cid]["vids"]
        for vi in vids[::max(1, len(vids) // 40)]:
            x, z = float(wpos[vi, 0]), float(wpos[vi, 2])
            if -460.0 <= x <= 1260.0 and -820.0 <= z <= 345.0 and fsb.has_asphalt(x, z):
                road_hits += 1
                break

    if modified_world_gids and apply_writes and not dry_run:
        ground_y = float(pl["ground_y"] + pl["y_offset"])
        per_prim_modified = collections.defaultdict(list)
        for gid in modified_world_gids:
            pi = int(prim_of_gid[gid])
            li = int(local_idx_of_gid[gid])
            per_prim_modified[pi].append(li)
        for pi, lis in per_prim_modified.items():
            pr = prims[pi]
            lis = np.array(lis, dtype=np.int64)
            gids = pr["v_off"] + lis
            new_local_y = (wpos[gids, 1] - ground_y).astype(np.float32)
            new_pos = pr["pos"].copy()
            new_pos[lis, 1] = new_local_y
            pg.write_modified_bv(pr["pos_acc"], new_pos)
            pr["pos"] = new_pos
        total = pg.write(glb_path)
    else:
        total = pg.raw_size

    groups2, summaries2 = qa_component_stats(wpos, tris, vert_mat, pl, fsb)
    floating2 = qa_floating_ids(entry, summaries2, fsb, full_mats_by_cid)
    return dict(
        before=len(floating), after=len(floating2), actions=dict(actions),
        skipped=dict(skipped), road_hits=road_hits, size_mib=total / 1048576.0,
        moved_components=len(delta_info), fixed_cids=sorted(to_fix.keys()),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="Write changes to GLB files")
    ap.add_argument("--only", default="", help="Single GLB basename")
    args = ap.parse_args()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ents = load_entries()
    # 12 FSB tiles including 399_400 (x -500..0, z 0..500), omitted by old QA list
    tiles = list(dict.fromkeys(qa.REDZONE_TILES + [(399, 400)]))
    fsb = qa.FastFSBSampler(tiles, cell_size=8.0)
    targets = [args.only] if args.only else TARGETS
    results = {}
    for bn in targets:
        if bn not in ents:
            print(f"SKIP unknown {bn}")
            continue
        path = os.path.join(LANDMARKS_DIR, bn)
        backup = os.path.join(BACKUP_DIR, bn + ".orig")
        if args.apply and not os.path.exists(backup):
            shutil.copy2(path, backup)
        # Stage 1: remove orphan vertices (relevant for MK after Z7 trimming)
        pg = ParsedGLB(path)
        prims = parse_primitives(pg)
        total_unref = 0
        for pr in prims:
            if len(pr["idx"]):
                used = np.zeros(pr["nv"], dtype=bool)
                used[pr["idx"].astype(np.int64)] = True
                total_unref += int((~used).sum())
            else:
                total_unref += pr["nv"]
        removed = 0
        if total_unref > 0 and args.apply:
            removed, _ = compact_unreferenced(pg, prims, backup, path)
            res_compact = f"orphan_removed={removed}"
        elif total_unref > 0:
            res_compact = f"would_remove_orphans={total_unref}"
        else:
            res_compact = "orphan_removed=0"
        # Stage 2: grounding (up to 3 iterations; shifting can rebuild welded components)
        res = None
        first_before = None
        for it in range(3):
            r = apply_grounding(ents[bn], path, fsb, apply_writes=args.apply, dry_run=not args.apply)
            if res is None:
                res = r
                first_before = r["before"]
            if r["after"] == 0 or r["moved_components"] == 0:
                res["after"] = r["after"]
                break
            if it == 2:
                res["after"] = r["after"]
                res["actions"] = r["actions"]
        res["before"] = first_before if first_before is not None else res["before"]
        res["orphans"] = res_compact
        if args.apply:
            rep = validate_glb(path)
            res["size_mib"] = rep["size_mib"]
            res["validated"] = True
        results[bn] = res
        print(f"{bn:44s} floating {res['before']:5d} -> {res['after']:4d} | {res_compact:28s} "
              f"| actions={res['actions']} skipped={res['skipped']} road={res['road_hits']} "
              f"size={res['size_mib']:.2f}MiB", flush=True)
    if args.apply:
        out_json = os.path.join(REDZONE_DIR, "tools", "ground_legacy_perimeter_report.json")
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=True)
        print("Saved", out_json)


if __name__ == "__main__":
    main()
