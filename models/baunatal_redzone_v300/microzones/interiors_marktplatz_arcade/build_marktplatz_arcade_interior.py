#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_marktplatz_arcade_interior.py -- Baunatal Red-Zone 3.0.0
Enterable covered Marktplatz Arkaden (colonnade along E-Center east facade),
glazed shopfront interiors (Baeckerei, Apotheke, Cafe/Presse), north plaza +
south promenade paving, and drivable Marktplatz Tiefgarage portal + brightly lit
underground parking hall with painted German bays, hazard-striped numbered pillars,
Ausfahrt / Kasse / Aufzug lobby entrance and raised Schranke.

Target GLB ID : bz_marktplatz_arcade_interior
Anchor XZ     : (893.0, -48.0), radius 96.0
Output GLB    : exports/bz_marktplatz_arcade_interior.glb
                (<= 3.45 MiB, SOF0 JPEG/PNG, 0 Cyrillic, 0 baked 3D trees,
                 0 origami cars, 0 emissiveFactor > 1e-4,
                 road_hits == 0 on live FSB GM_ASPHALT, 0 mask overlaps).

Engine contract (DRIVABLE_INTERIORS_SPEC.md):
  - FS_DRIVABLE_TGDeck           : flat concrete hall floor (exact UV mapping to
                                   mz_tg_floor_stalls.jpg world X[881.9..904.5]
                                   Z[-52.35..-43.75]).
  - FS_DRIVABLE_TGRamp           : sloped concrete entry ramp from east forecourt
                                   up to the portal threshold (grade ~3.7%).
  - FS_DRIVABLE_ForecourtPave    : terrain-conformed paving filling the bare
                                   terrain void pocket around the Tiefgarage
                                   (zero grass moat, flush with existing FSB
                                   sidewalk / AsphaltPH / HPavePH edges).
  - FS_DRIVABLE_ArcadeWalkway    : terrain-conformed arcade + north plaza +
                                   south promenade paving along E-Center east.
  - No FS_COLLIDER meshes (engine renders all primitives); all collisions are
    declarative world-space collisionBoxes in landmarks.json.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \\
    --python-exit-code 1 --python .../build_marktplatz_arcade_interior.py
"""

import json
import math
import os
import struct
import sys
import time

for _sp in (
    "/home/user/.local/lib/python3.13/site-packages",
    "/usr/lib/python3/dist-packages",
):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

import bpy
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu

LID = "bz_marktplatz_arcade_interior"
ANCHOR_X = 893.0
ANCHOR_Z = -48.0
RADIUS = 96.0
TILES = [(401, 399)]
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "marktplatz_arcade_manifest.json")
MAX_MIB = 3.45

# ------------------------------------------------------------------------------
# FSB sampler (terrain heights + exact live surface/mats for flush fits)
# ------------------------------------------------------------------------------
T0 = time.time()
FSB = fsu.FSBSurfaceSampler(
    TILES, ANCHOR_X, ANCHOR_Z, roi=(840.0, 975.0, -160.0, -34.0), cell_size=2.0
)
ANC_Y = float(FSB.hgt_at(ANCHOR_X, ANCHOR_Z))
print(f"[mz-arcade] FSB loaded in {time.time()-T0:.1f}s anc_y={ANC_Y:.4f}", flush=True)


def local_xyz(wx, wy, wz):
    """World -> Blender local (X East, Y North, Z Up)."""
    return (float(wx) - ANCHOR_X, -(float(wz) - ANCHOR_Z), float(wy) - ANC_Y)


def hgt_y(wx, wz):
    return float(FSB.hgt_at(float(wx), float(wz)))


def fsb_mats_at(wx, wz):
    cx = int(math.floor(float(wx) / 2.0))
    cz = int(math.floor(float(wz) / 2.0))
    out = set()
    for tid in FSB.grid.get((cx, cz), ()):
        if FSB._bary_tri_y(FSB.tris[tid], float(wx), float(wz)) is not None:
            out.add(int(FSB.tri_mats[tid]))
    return sorted(out)


def is_mat0(wx, wz):
    cx = int(math.floor(float(wx) / 2.0))
    cz = int(math.floor(float(wz) / 2.0))
    for tid in FSB.grid.get((cx, cz), ()):
        if FSB.tri_mats[tid] != 0:
            continue
        if FSB._bary_tri_y(FSB.tris[tid], float(wx), float(wz)) is not None:
            return True
    return False


def fsb_surf_y(wx, wz):
    try:
        return float(FSB.surface_y(float(wx), float(wz), "max_ground"))
    except Exception:
        return hgt_y(wx, wz)


# ------------------------------------------------------------------------------
# Existing zob_sector_east_towers.glb ground patch sampler (AsphaltPH / HPavePH)
# so our conformed paving sits flush/slightly above existing patches with zero
# poke-through and zero Z-fighting.
# ------------------------------------------------------------------------------
_EXT_PATCH_PRIMS = []


def load_existing_patches():
    lm_path = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
    glb_path = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks/zob_sector_east_towers.glb"
    if not (os.path.exists(lm_path) and os.path.exists(glb_path)):
        return
    try:
        lm = json.load(open(lm_path, "r", encoding="utf-8"))
        ent = None
        for b in lm.get("buildings", []):
            if b.get("id") == "zob_sector_east_towers":
                ent = b
                break
        bx = float(ent["x"]) if ent else 915.0
        bz = float(ent["z"]) if ent else -5.0
        by = float(ent.get("yOffset", 0.0)) + float(FSB.hgt_at(bx, bz)) if ent else 205.32
        raw = open(glb_path, "rb").read()
        jlen = struct.unpack_from("<I", raw, 12)[0]
        g = json.loads(raw[20:20 + jlen].decode("utf-8"))
        bo = 20 + jlen + 8
        mats = [m.get("name", "") for m in g.get("materials", [])]
        for nd in g.get("nodes", []):
            mi = nd.get("mesh")
            if mi is None:
                continue
            for pr in g["meshes"][mi]["primitives"]:
                mnm = mats[pr["material"]] if "material" in pr else ""
                if ("AsphaltPH" not in mnm) and ("HPavePH" not in mnm):
                    continue
                a = g["accessors"][pr["attributes"]["POSITION"]]
                bv = g["bufferViews"][a["bufferView"]]
                off = bo + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
                arr = np.frombuffer(raw, dtype=np.float32, count=int(a["count"]) * 3, offset=off).reshape(-1, 3).astype(np.float64)
                ix = g["accessors"][pr["indices"]]
                bvi = g["bufferViews"][ix["bufferView"]]
                ct = {5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[ix["componentType"]]
                idx = np.frombuffer(raw, dtype=ct, count=int(ix["count"]), offset=bo + bvi.get("byteOffset", 0) + ix.get("byteOffset", 0)).reshape(-1, 3)
                P = np.column_stack([arr[:, 0] + bx, arr[:, 1] + by, arr[:, 2] + bz])
                T = P[idx]
                mb = ((T[:, :, 0].max(axis=1) > 850.0) & (T[:, :, 0].min(axis=1) < 965.0) &
                      (T[:, :, 2].max(axis=1) > -120.0) & (T[:, :, 2].min(axis=1) < -40.0))
                if mb.any():
                    _EXT_PATCH_PRIMS.append(T[mb])
        if _EXT_PATCH_PRIMS:
            _EXT_PATCH_PRIMS[:] = [np.vstack(_EXT_PATCH_PRIMS)]
            print(f"[mz-arcade] loaded existing patch tris: {_EXT_PATCH_PRIMS[0].shape[0]} at baseY={by:.3f}", flush=True)
    except Exception as exc:
        print(f"[mz-arcade] WARN existing patch sampler: {exc}", flush=True)


def existing_patch_y(wx, wz):
    """Max height of existing AsphaltPH/HPavePH patch at world (wx,wz), else None."""
    if not _EXT_PATCH_PRIMS:
        return None
    T = _EXT_PATCH_PRIMS[0]
    wx = float(wx)
    wz = float(wz)
    m = ((T[:, :, 0].max(axis=1) >= wx) & (T[:, :, 0].min(axis=1) <= wx) &
         (T[:, :, 2].max(axis=1) >= wz) & (T[:, :, 2].min(axis=1) <= wz))
    if not m.any():
        return None
    best = None
    for tri in T[m]:
        a, b_, c = tri[0], tri[1], tri[2]
        den = (b_[2] - c[2]) * (a[0] - c[0]) + (c[0] - b_[0]) * (a[2] - c[2])
        if abs(den) < 1e-9:
            continue
        w0 = ((b_[2] - c[2]) * (wx - c[0]) + (c[0] - b_[0]) * (wz - c[2])) / den
        w1 = ((c[2] - a[2]) * (wx - c[0]) + (a[0] - c[0]) * (wz - c[2])) / den
        w2 = 1.0 - w0 - w1
        if w0 >= -1e-5 and w1 >= -1e-5 and w2 >= -1e-5:
            yy = float(w0 * a[1] + w1 * b_[1] + w2 * c[1])
            if best is None or yy > best:
                best = yy
    return best


def terrain_max(x0, x1, z0, z1, step=0.5):
    mx = -1e9
    mp = None
    nx = max(2, int(math.ceil((x1 - x0) / step)) + 1)
    nz = max(2, int(math.ceil((z1 - z0) / step)) + 1)
    for i in range(nx):
        x = x0 + (x1 - x0) * i / (nx - 1)
        for j in range(nz):
            z = z0 + (z1 - z0) * j / (nz - 1)
            h = hgt_y(x, z)
            if h > mx:
                mx = h
                mp = (round(float(x), 2), round(float(z), 2))
    return mx, mp


def conformed_y(wx, wz, rad=0.85):
    """Terrain-conformed paving height: max local terrain + 22 mm, also clearing
    existing AsphaltPH/HPavePH patches + 28 mm (no poke-through, no Z-fighting)."""
    m = -1e9
    for dx in (-rad, 0.0, rad):
        for dz in (-rad, 0.0, rad):
            h = hgt_y(wx + dx, wz + dz)
            if h > m:
                m = h
    m = max(m, hgt_y(wx, wz))
    y = m + 0.022
    for dx, dz in ((-rad, 0.0), (rad, 0.0), (0.0, -rad), (0.0, rad), (0.0, 0.0),
                   (-rad, -rad), (rad, -rad), (rad, rad), (-rad, rad)):
        py = existing_patch_y(wx + dx, wz + dz)
        if py is not None and py + 0.028 > y:
            y = py + 0.028
    return y


# ------------------------------------------------------------------------------
# Geometry accumulator
# ------------------------------------------------------------------------------
class Acc:
    def __init__(self, name, uv_meters=2.0):
        self.name = name
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []
        self.uv_meters = float(uv_meters)
        self.world_tris = []  # [(mat, ((x,y,z),(x,y,z),(x,y,z))), ...] for manifest

    def v_local(self, wx, wy, wz):
        self.verts.append(local_xyz(wx, wy, wz))
        return len(self.verts) - 1

    def add_face(self, pts_world, mat, uvs, smooth=False, normal_dir=None):
        pts = [tuple(float(c) for c in p) for p in pts_world]
        uv = [(float(u), float(v)) for u, v in uvs]
        if len(pts) < 3:
            return
        if normal_dir is not None:
            p0 = np.array(pts[0])
            p1 = np.array(pts[1])
            p2 = np.array(pts[2])
            n = np.cross(p1 - p0, p2 - p0)
            if float(np.dot(n, np.array(normal_dir, dtype=float))) < 0.0:
                pts = [pts[0]] + list(reversed(pts[1:]))
                uv = [uv[0]] + list(reversed(uv[1:]))
        idx = [self.v_local(*p) for p in pts]
        self.faces.append(tuple(idx))
        self.face_mats.append(mat)
        self.face_uvs.append(uv)
        self.face_smooth.append(bool(smooth))
        for k in range(1, len(pts) - 1):
            self.world_tris.append((mat, (pts[0], pts[k], pts[k + 1])))

    def panel(self, p0, r, uvec, w, h, mat, uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=False):
        """Textured panel: p0 bottom-left as seen by viewer, r right, u up. Normal = r x u."""
        p0 = np.array(p0, dtype=float)
        r = np.array(r, dtype=float)
        u = np.array(uvec, dtype=float)
        p1 = p0 + r * float(w)
        p2 = p1 + u * float(h)
        p3 = p0 + u * float(h)
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        nd = np.cross(r, u)
        self.add_face([p0, p1, p2, p3], mat, uvs, smooth=smooth, normal_dir=nd)

    def panel_metered(self, p0, r, uvec, w, h, mat, uv_scale=None):
        us = uv_scale or self.uv_meters
        self.panel(p0, r, uvec, w, h, mat, uv_rect=(0.0, 0.0, w / us, h / us))

    def panel_pts(self, pts, mat, uvs, normal_dir, smooth=False):
        self.add_face(pts, mat, uvs, smooth=smooth, normal_dir=normal_dir)

    def box(self, x0, x1, y0, y1, z0, z1, mat, uv_scale=None, skip=(), uv_rects=None,
            uv_meters=None):
        """Axis-aligned box with meter UVs on all faces (world coords)."""
        us = uv_meters or uv_scale or self.uv_meters
        w = abs(x1 - x0)
        h = abs(y1 - y0)
        d = abs(z1 - z0)
        spec = {
            "+x": ((x1, y0, z1), (0, 0, -1), (0, 1, 0), d, h),
            "-x": ((x0, y0, z0), (0, 0, 1), (0, 1, 0), d, h),
            "+z": ((x0, y0, z1), (1, 0, 0), (0, 1, 0), w, h),
            "-z": ((x1, y0, z0), (-1, 0, 0), (0, 1, 0), w, h),
            "+y": ((x0, y1, z1), (1, 0, 0), (0, 0, -1), w, d),
            "-y": ((x0, y0, z0), (1, 0, 0), (0, 0, 1), w, d),
        }
        for key, (p0, r, u, ww, hh) in spec.items():
            if key in skip:
                continue
            if uv_rects and key in uv_rects:
                self.panel(p0, r, u, ww, hh, mat, uv_rect=uv_rects[key])
            else:
                self.panel_metered(p0, r, u, ww, hh, mat, uv_scale=us)

    def grid_surface(self, xs, zs, include_fn, y_fn, mat, uv_fn, z_bottom_fn=None, skirt_mat=None):
        """Conformed grid surface facing up; x0*z0 cells filtered by include_fn(i,j).
        Optional downward skirt around boundary edges using z_bottom_fn(wx,wz)."""
        xs = [float(x) for x in xs]
        zs = [float(z) for z in zs]
        nx = len(xs)
        nz = len(zs)
        inc = {}
        used = set()
        for i in range(nx - 1):
            for j in range(nz - 1):
                ok = bool(include_fn(i, j))
                inc[(i, j)] = ok
                if ok:
                    used.add((i, j))
                    used.add((i + 1, j))
                    used.add((i, j + 1))
                    used.add((i + 1, j + 1))
        vid = {}

        def vert(i, j):
            if (i, j) not in vid:
                wx = xs[i]
                wz = zs[j]
                wy = float(y_fn(wx, wz))
                vid[(i, j)] = self.v_local(wx, wy, wz)
            return vid[(i, j)]

        for (i, j), ok in inc.items():
            if not ok:
                continue
            c00 = (xs[i], zs[j])
            c10 = (xs[i + 1], zs[j])
            c11 = (xs[i + 1], zs[j + 1])
            c01 = (xs[i], zs[j + 1])
            # up-facing order (+Z) x (+X) -> +Y
            pts = [(xs[i], float(y_fn(*c00)), zs[j]),
                   (xs[i], float(y_fn(*c01)), zs[j + 1]),
                   (xs[i + 1], float(y_fn(*c11)), zs[j + 1]),
                   (xs[i + 1], float(y_fn(*c10)), zs[j])]
            idx = [vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j)]
            uvs = [uv_fn(p[0], p[2]) for p in pts]
            self.faces.append(tuple(idx))
            self.face_mats.append(mat)
            self.face_uvs.append(uvs)
            self.face_smooth.append(False)
            self.world_tris.append((mat, (pts[0], pts[1], pts[2])))
            self.world_tris.append((mat, (pts[0], pts[2], pts[3])))

    def cyl_y(self, cx, cz, radius, y0, y1, seg, mat, smooth=True):
        n = int(seg)
        ring_b = []
        ring_t = []
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            x = cx + radius * math.cos(ang)
            z = cz + radius * math.sin(ang)
            ring_b.append(self.v_local(x, y0, z))
            ring_t.append(self.v_local(x, y1, z))
        for i in range(n):
            j = (i + 1) % n
            u0 = i / float(n) * 2.0
            u1 = (i + 1) / float(n) * 2.0
            self.faces.append((ring_b[i], ring_b[j], ring_t[j], ring_t[i]))
            self.face_mats.append(mat)
            self.face_uvs.append([(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])
            self.face_smooth.append(bool(smooth))


VIS = Acc("Visual", uv_meters=2.0)
DECK_ACC = Acc("FS_DRIVABLE_TGDeck", uv_meters=2.0)
RAMP_ACC = Acc("FS_DRIVABLE_TGRamp", uv_meters=2.0)
APRON_ACC = Acc("FS_DRIVABLE_ForecourtPave", uv_meters=2.0)
WALK_ACC = Acc("FS_DRIVABLE_ArcadeWalkway", uv_meters=2.0)

COLL_BOXES = []
DRIVABLE_DECKS = []  # declarative drivableDecks for landmarks.json


def add_collider_box(x0, x1, z0, z1, y0, y1, kind="solid"):
    x0, x1 = sorted((float(x0), float(x1)))
    z0, z1 = sorted((float(z0), float(z1)))
    y0, y1 = sorted((float(y0), float(y1)))
    COLL_BOXES.append({
        "minX": round(x0, 3), "maxX": round(x1, 3),
        "minZ": round(z0, 3), "maxZ": round(z1, 3),
        "minY": round(y0, 3), "maxY": round(y1, 3),
        "kind": kind,
    })


# ------------------------------------------------------------------------------
# Layout constants
# ------------------------------------------------------------------------------
# Tiefgarage hall slab footprint (exact mapping of mz_tg_floor_stalls.jpg)
TG_X0, TG_X1 = 881.9, 904.5
TG_Z0, TG_Z1 = -52.35, -43.75
tg_tmax, tg_tmax_pt = terrain_max(TG_X0, TG_X1, TG_Z0, TG_Z1, step=0.25)
Y_DECK = round(max(204.44, math.ceil((tg_tmax + 0.062) * 50.0) / 50.0), 3)
Y_CEIL = round(Y_DECK + 2.86, 3)          # ceiling underside ~207.30
Y_ROOF = round(Y_CEIL + 0.36, 3)          # roof slab top ~207.66
Y_HEAD = round(Y_CEIL + 1.05, 3)          # east portal headhouse top ~208.35
Y_LINT = round(Y_DECK + 2.51, 3)          # portal lintel bottom ~206.95
Y_BASE = 203.40                           # exterior wall buried base

# Ramp rectangle (east approach from void boundary / curved street)
RMP_X0, RMP_X1 = 904.4, 920.5
RMP_Z0, RMP_Z1 = -48.9, -44.2
rmp_tmax, rmp_tmax_pt = terrain_max(RMP_X1 - 1.0, RMP_X1, RMP_Z0, RMP_Z1, step=0.25)
Y_MOUTH = round(rmp_tmax + 0.026, 3)
RAMP_GRADE = (Y_DECK - Y_MOUTH) / (RMP_X1 - RMP_X0)
print(f"[mz-arcade] TG slab tmax={tg_tmax:.3f}@{tg_tmax_pt} -> Y_DECK={Y_DECK} Y_CEIL={Y_CEIL} Y_ROOF={Y_ROOF} Y_HEAD={Y_HEAD} Y_LINT={Y_LINT}", flush=True)
print(f"[mz-arcade] Ramp tmax={rmp_tmax:.3f}@{rmp_tmax_pt} -> Y_MOUTH={Y_MOUTH} grade={RAMP_GRADE*100:.2f}%", flush=True)
assert RAMP_GRADE <= 0.14, f"Ramp grade too steep: {RAMP_GRADE}"


def ramp_y(wx):
    t = (float(wx) - RMP_X0) / (RMP_X1 - RMP_X0)
    t = max(0.0, min(1.0, t))
    return Y_DECK + (Y_MOUTH - Y_DECK) * t


# Existing HPavePH south edge heights at z=-50 (for flush apron blend)
HPAVE_EDGE = [(896.0, 204.16), (901.8, 204.08), (907.6, 204.03), (913.3, 203.98),
              (919.1, 203.93), (924.9, 203.89), (930.7, 203.84), (936.4, 203.80),
              (942.2, 203.76), (948.0, 203.72)]
# Existing AsphaltPH south edge heights at z=-56 for x>=874
ASPH_EDGE = [(874.0, 204.43), (880.0, 204.48), (886.0, 204.48), (892.0, 204.28),
             (898.0, 204.17)]


def interp_table(tbl, x):
    if x <= tbl[0][0]:
        return tbl[0][1]
    if x >= tbl[-1][0]:
        return tbl[-1][1]
    for k in range(len(tbl) - 1):
        xa, ya = tbl[k]
        xb, yb = tbl[k + 1]
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * t
    return tbl[-1][1]


# Arcade / shop layout along E-Center east facade (X=858.0 wall)
ARC_X_BACK = 858.30
ARC_X_GLASS = 862.45
ARC_X_PIER = 867.35
ARC_X_OUT = 867.90

BAYS = [
    {
        "key": "bakery", "name": "Baeckerei", "z0": -116.00, "z1": -109.90,
        "int_tex": "mz_shop_bakery_int.jpg", "sign_row": 0,
    },
    {
        "key": "pharmacy", "name": "Apotheke", "z0": -109.68, "z1": -103.50,
        "int_tex": "mz_shop_pharmacy_int.jpg", "sign_row": 1,
    },
    {
        "key": "cafe", "name": "Cafe/Presse", "z0": -103.28, "z1": -96.95,
        "int_tex": "mz_shop_cafe_int.jpg", "sign_row": 4,
    },
]
BAY_PART_Z = [-116.12, -109.79, -103.39, -96.82]  # centers of end/partition walls (0.22 thick)
ARC_Z_N = -116.45
ARC_Z_S = -96.45

for _b in BAYS:
    _fmx, _fmp = terrain_max(ARC_X_BACK, ARC_X_GLASS, _b["z0"], _b["z1"], step=0.35)
    _b["floor"] = round(_fmx + 0.26, 3)
    _b["ceil"] = round(_b["floor"] + 3.10, 3)
    _b["tmax"] = round(_fmx, 3)
    print(f"[mz-arcade] bay {_b['key']:8s} tmax={_fmx:.3f}@{_fmp} floor={_b['floor']} ceil={_b['ceil']}", flush=True)

U_N = round(max(b["ceil"] for b in BAYS) + 0.52, 3)
U_S = round(BAYS[2]["ceil"] + 0.62, 3)


def roof_under_y(wz):
    t = (float(wz) - ARC_Z_N) / (ARC_Z_S - ARC_Z_N)
    t = max(0.0, min(1.0, t))
    return U_N + (U_S - U_N) * t


# Verify roof clearance above every walkway floor conformed point
_wmin = 1e9
for _z in np.arange(ARC_Z_N + 0.2, ARC_Z_S, 1.0):
    for _x in (ARC_X_BACK + 0.3, 865.0, ARC_X_OUT - 0.3):
        _wy = conformed_y(float(_x), float(_z))
        _cl = roof_under_y(float(_z)) - _wy
        _wmin = min(_wmin, _cl)
print(f"[mz-arcade] arcade roof U_N={U_N} U_S={U_S} min clearance above walkway={_wmin:.2f}m", flush=True)
assert _wmin >= 3.55, f"Arcade roof clearance too low: {_wmin}"

# ------------------------------------------------------------------------------
# 1. CONFORMED APRON (Hole A forecourt) -- zero grass moat
# ------------------------------------------------------------------------------
INCLUDE_MARGIN = 0.10
XW_MIN, XW_MAX = 874.0, 958.0
ZW_MIN, ZW_MAX = -56.0, -41.3


# Fine threshold/bank overlay immediately around the Tiefgarage ramp mouth.
# The live FSB tile has a bright green GM_VERGE (mat 9) grass bank + bare void pocket
# cutting right across the ramp threshold; this high-clearance 0.5 m paving patch
# replaces it continuously with concrete-ramp-flush plaza paving (zero grass strip).
MOUTH_X0, MOUTH_X1 = 913.0, 938.0
MOUTH_Z0, MOUTH_Z1 = -46.5, -43.0


def cell_excluded_apron(cx, cz):
    # Tiefgarage hall + walls footprint
    if 881.35 <= cx <= 905.05 and -52.85 <= cz <= -43.20:
        return True
    # Ramp rectangle (leave cell x 920..921, centre 920.5, to cover the mouth threshold)
    if (RMP_X0 - 0.05) <= cx <= (RMP_X1 - 0.05) and (RMP_Z0 - 0.05) <= cz <= (RMP_Z1 - 0.05):
        return True
    # Fine mouth bank overlay handled by build_mouth_patch()
    if (MOUTH_X0 + 0.01) <= cx <= (MOUTH_X1 - 0.01) and (MOUTH_Z0 + 0.01) <= cz <= (MOUTH_Z1 - 0.01):
        return True
    # Existing HPavePH patch X[896..948] Z[-138..-50]
    if 895.85 <= cx <= 948.15 and -56.0 <= cz <= -49.90:
        return True
    # Existing AsphaltPH patch ending at z=-56 for x>=868
    if cz <= -55.95 and cx >= 867.8:
        return True
    return False


def mouth_patch_y(wx, wz):
    """High-clearance paving height across the ramp mouth grass bank / sidewalk seam.
    Stays strictly above live FSB GM_VERGE (mat 9) grass + 3D blades, flush with
    the ramp mouth plane (Y_MOUTH) in the driving lane, and step-free on mat 7."""
    m = -1e9
    for dx in (-0.35, 0.0, 0.35):
        for dz in (-0.35, 0.0, 0.35):
            h = hgt_y(wx + dx, wz + dz)
            if h > m:
                m = h
    y = max(m, hgt_y(wx, wz), fsb_surf_y(wx, wz)) + 0.022
    smax = -1e9
    near9 = False
    for dx in (-0.35, 0.0, 0.35):
        for dz in (-0.35, 0.0, 0.35):
            sx, sz = wx + dx, wz + dz
            sy = fsb_surf_y(sx, sz)
            if sy > smax:
                smax = sy
            if 9 in fsb_mats_at(sx, sz):
                near9 = True
    mc = fsb_mats_at(wx, wz)
    if near9:
        y = max(y, smax + 0.042)
    elif 7 in mc:
        y = max(y, fsb_surf_y(wx, wz) + 0.015, smax + 0.010)
    else:
        y = max(y, smax + 0.012)
    # Driving lane across the mouth threshold: hold flush / +4 mm over ramp mouth
    # (never below it) so there is zero hairline crack showing terrain at x=RMP_X1.
    if RMP_Z0 - 0.05 <= wz <= RMP_Z1 and RMP_X0 <= wx <= RMP_X1 + 0.6:
        y = max(y, Y_MOUTH + 0.004)
    return y


def apron_y(wx, wz):
    if (MOUTH_X0 - 1.0) <= wx <= (MOUTH_X1 + 1.0) and (MOUTH_Z0 - 1.0) <= wz <= (MOUTH_Z1 + 1.0):
        return mouth_patch_y(wx, wz)
    y = conformed_y(wx, wz, rad=0.85)
    # Flush blend with existing HPavePH south edge at z=-50 for x in [896..948]
    if 896.0 <= wx <= 948.0 and -50.6 <= wz <= -50.0:
        yp = interp_table(HPAVE_EDGE, wx) - 0.004
        t = (-50.0 - wz) / 0.6  # 0 at z=-50 -> 1 at z=-50.6
        y = yp * (1.0 - t) + y * t
    # Flush blend with existing AsphaltPH south edge at z=-56 for x in [876..896]
    if 876.0 <= wx <= 896.0 and -56.0 <= wz <= -54.6:
        ya = interp_table(ASPH_EDGE, wx) - 0.005
        t = (wz + 56.0) / 1.4  # 0 at z=-56 -> 1 at z=-54.6
        y = ya * (1.0 - t) + y * t
    return y


def build_mouth_patch():
    fxs = [round(MOUTH_X0 + i * 0.5, 3) for i in range(int(round((MOUTH_X1 - MOUTH_X0) / 0.5)) + 1)]
    fzs = [round(MOUTH_Z0 + j * 0.5, 3) for j in range(int(round((MOUTH_Z1 - MOUTH_Z0) / 0.5)) + 1)]

    def include_m(i, j):
        x0, x1 = fxs[i], fxs[i + 1]
        z0, z1 = fzs[j], fzs[j + 1]
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        # skip cells inside the ramp lane footprint (ramp deck is above)
        if (RMP_X0 - 0.05) <= cx <= RMP_X1 and (RMP_Z0 - 0.05) <= cz <= (RMP_Z1 + 0.05):
            return False
        for px, pz in ((cx, cz), (x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            if is_mat0(px, pz):
                return False
            if any(m in (0, 3, 8, 10, 12) for m in fsb_mats_at(px, pz)):
                return False
        return True

    def uv_fn(wx, wz):
        return (wx / 2.6, wz / 2.6)

    APRON_ACC.grid_surface(fxs, fzs, include_m, apron_y, "FS_DRIVABLE_PavePaving", uv_fn)
    print(f"[mz-arcade] mouth threshold patch -> verts={len(APRON_ACC.verts)} faces={len(APRON_ACC.faces)}", flush=True)


def build_forecourt_apron():
    xs = [round(XW_MIN + i * 1.0, 3) for i in range(int(round((XW_MAX - XW_MIN) / 1.0)) + 1)]
    zs = [round(ZW_MIN + j * 1.0, 3) for j in range(int(round((ZW_MAX - ZW_MIN) / 1.0)) + 1)]

    def include(i, j):
        x0, x1 = xs[i], xs[i + 1]
        z0, z1 = zs[j], zs[j + 1]
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if cell_excluded_apron(cx, cz):
            return False
        if is_mat0(cx, cz):
            return False
        for px, pz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            if is_mat0(px, pz):
                return False
        mc = fsb_mats_at(cx, cz)
        is_void = (len(mc) == 0)
        if not is_void:
            # allow only a 1-cell boundary overlap onto the bare sidewalk/verge (mat 9 or 7)
            # when at least one corner is bare void and the center is NOT far out on the wide
            # sidewalk band; reject if center reaches the kerb (3) or sidewalk far band (7).
            if any(m in (3, 10, 12) for m in mc):
                return False
            if 7 in mc and not any(m == 9 for m in mc):
                return False
            corners_void = False
            for px, pz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
                if len(fsb_mats_at(px, pz)) == 0:
                    corners_void = True
                    break
            if not corners_void:
                return False
        return True

    def uv_fn(wx, wz):
        return (wx / 2.6, wz / 2.6)

    APRON_ACC.grid_surface(xs, zs, include, apron_y, "FS_DRIVABLE_PavePaving", uv_fn)
    print(f"[mz-arcade] ForecourtPave cells -> verts={len(APRON_ACC.verts)} faces={len(APRON_ACC.faces)}", flush=True)
    build_mouth_patch()


# ------------------------------------------------------------------------------
# 2. ARCADE WALKWAY + NORTH PLAZA + PROMENADE conformed paving
# ------------------------------------------------------------------------------
def build_arcade_walkway():
    # Unified conformed paving grid covering:
    #   - arcade covered walkway along E-Center east facade (x 858.3..867.8)
    #   - south promenade along promenade / plaza edge down to z=-66.5
    #   - north plaza (z -116.8..-108.2, x 858.3..895.8)
    #   - paved courtyard overlay (x 867.8..895.8, z -108.2..-66.5) hiding the
    #     terrain hill poking through existing AsphaltPH (zero grass moat!)
    xs_w = [round(858.30 + i * 0.75, 3) for i in range(int(round((895.80 - 858.30) / 0.75)) + 1)]
    xs_w[-1] = 895.80
    zs_w = [round(-116.80 + j * 0.80, 3) for j in range(int(round((-66.50 - (-116.80)) / 0.80)) + 1)]
    zs_w[-1] = -66.50

    # Precompute FSB occupancy per vertex
    fmat_cache = {}

    def fm(x, z):
        key = (round(x, 2), round(z, 2))
        if key not in fmat_cache:
            fmat_cache[key] = fsb_mats_at(x, z)
        return fmat_cache[key]

    def include_w(i, j):
        x0, x1 = xs_w[i], xs_w[i + 1]
        z0, z1 = zs_w[j], zs_w[j + 1]
        if x1 <= 858.35:
            return False
        for px, pz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            if fm(px, pz):
                return False
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if fm(cx, cz):
            return False
        return True

    def uv_fn(wx, wz):
        return (wx / 2.6, wz / 2.6)

    WALK_ACC.grid_surface(xs_w, zs_w, include_w, conformed_y, "FS_DRIVABLE_WalkPaving", uv_fn)
    print(f"[mz-arcade] ArcadeWalkway+Courtyard verts={len(WALK_ACC.verts)} faces={len(WALK_ACC.faces)}", flush=True)


# ------------------------------------------------------------------------------
# 3. TIEFGARAGE DECK + RAMP (FS_DRIVABLE)
# ------------------------------------------------------------------------------
def build_tg_deck_and_ramp():
    # Deck single flat quad mapped exactly to mz_tg_floor_stalls.jpg world rect
    DECK_ACC.panel(
        p0=(TG_X0, Y_DECK, TG_Z1), r=(1, 0, 0), uvec=(0, 0, -1),
        w=(TG_X1 - TG_X0), h=(TG_Z1 - TG_Z0),
        mat="FS_DRIVABLE_TGFloorConcrete", uv_rect=(0.0, 0.0, 1.0, 1.0),
    )
    DRIVABLE_DECKS.append({
        "surface": "concrete",
        "points": [
            [TG_X0, Y_DECK, TG_Z0], [TG_X1, Y_DECK, TG_Z0],
            [TG_X1, Y_DECK, TG_Z1], [TG_X0, Y_DECK, TG_Z1],
        ],
    })

    # Ramp: 4 columns along X, 2 rows Z, textured with mz_tg_ramp_floor.jpg
    xr = [RMP_X0, 908.0, 912.0, 916.0, RMP_X1]
    zr = [RMP_Z0, RMP_Z1]
    for i in range(len(xr) - 1):
        xa, xb = xr[i], xr[i + 1]
        ya, yb = ramp_y(xa), ramp_y(xb)
        # up-facing quad: p0=(xa,ya,RMP_Z1) SW, r along +X sloped up? Use explicit pts + normal
        p_sw = (xa, ya, RMP_Z1)
        p_nw = (xa, ya, RMP_Z0)
        p_ne = (xb, yb, RMP_Z0)
        p_se = (xb, yb, RMP_Z1)
        ua = (xa - RMP_X0) / (RMP_X1 - RMP_X0)
        ub = (xb - RMP_X0) / (RMP_X1 - RMP_X0)
        # south edge v=0, north edge v=1
        pts = [p_sw, p_se, p_ne, p_nw]
        uvs = [(ua, 0.0), (ub, 0.0), (ub, 1.0), (ua, 1.0)]
        RAMP_ACC.panel_pts(pts, "FS_DRIVABLE_TGRampConcrete", uvs, normal_dir=(0, 1, 0))
    DRIVABLE_DECKS.append({
        "surface": "concrete",
        "points": [
            [RMP_X0, Y_DECK, RMP_Z0], [RMP_X0, Y_DECK, RMP_Z1],
            [RMP_X1, Y_MOUTH, RMP_Z1], [RMP_X1, Y_MOUTH, RMP_Z0],
        ],
    })
    print(f"[mz-arcade] TGDeck faces={len(DECK_ACC.faces)} | TGRamp faces={len(RAMP_ACC.faces)} grade={RAMP_GRADE*100:.2f}%", flush=True)


# ------------------------------------------------------------------------------
# 4. TIEFGARAGE VISUAL STRUCTURE
# ------------------------------------------------------------------------------
def build_tiefgarage_visual():
    WALL_T = 0.30
    # ----- ROOF SLAB (exterior top/sides; interior ceiling separate bright panel) -----
    rx0, rx1 = TG_X0 - 0.45, TG_X1 + 0.30
    rz0, rz1 = TG_Z0 - 0.35, TG_Z1 + 0.40
    VIS.box(rx0, rx1, Y_CEIL, Y_ROOF, rz0, rz1, "MZ_RoofGravel",
            uv_meters=2.5, skip=("-y",))
    # parapet lip around roof
    vis_par_h = 0.20
    VIS.box(TG_X0 - 0.45, TG_X1 + 0.30, Y_ROOF, Y_ROOF + vis_par_h, TG_Z0 - 0.35, TG_Z0 - 0.20,
            "MZ_Concrete", uv_meters=2.0, skip=("-y",))
    VIS.box(TG_X0 - 0.45, TG_X1 + 0.05, Y_ROOF, Y_ROOF + vis_par_h, TG_Z1 + 0.22, TG_Z1 + 0.40,
            "MZ_Concrete", uv_meters=2.0, skip=("-y",))

    # ----- INTERIOR CEILING (bright white pre-cast panels facing down) -----
    VIS.panel(p0=(TG_X0 + 0.02, Y_CEIL - 0.012, TG_Z0 + 0.02), r=(1, 0, 0), uvec=(0, 0, 1),
              w=(TG_X1 - TG_X0 - 0.04), h=(TG_Z1 - TG_Z0 - 0.04),
              mat="MZ_TG_CeilingWhite", uv_rect=(0.0, 0.0, (TG_X1 - TG_X0) / 1.9, (TG_Z1 - TG_Z0) / 1.9))

    # ----- WALLS (structural concrete boxes, buried base) -----
    # West wall with Kasse/Aufzug lobby doorway Z[-47.60..-45.60], height Y_DECK..206.59
    DOOR_Z0, DOOR_Z1 = -47.60, -45.60
    DOOR_TOP = round(Y_DECK + 2.15, 3)
    # west wall segments
    VIS.box(TG_X0 - WALL_T, TG_X0, Y_BASE, Y_CEIL, TG_Z0 - WALL_T, DOOR_Z0, "MZ_Concrete", uv_meters=2.2)
    VIS.box(TG_X0 - WALL_T, TG_X0, Y_BASE, Y_CEIL, DOOR_Z1, TG_Z1 + 0.15, "MZ_Concrete", uv_meters=2.2)
    VIS.box(TG_X0 - WALL_T, TG_X0, DOOR_TOP, Y_CEIL, DOOR_Z0, DOOR_Z1, "MZ_Concrete", uv_meters=2.2)
    # north wall
    VIS.box(TG_X0 - WALL_T, TG_X1 + WALL_T, Y_BASE, Y_CEIL, TG_Z0 - WALL_T, TG_Z0, "MZ_Concrete", uv_meters=2.2)
    # south wall
    VIS.box(TG_X0 - WALL_T, TG_X1 + WALL_T, Y_BASE, Y_CEIL, TG_Z1, TG_Z1 + WALL_T, "MZ_Concrete", uv_meters=2.2)
    # east wall segments beside portal opening
    P_Z0, P_Z1 = -49.05, -44.05
    VIS.box(TG_X1, TG_X1 + WALL_T, Y_BASE, Y_LINT, TG_Z0 - WALL_T, P_Z0, "MZ_Concrete", uv_meters=2.2)
    VIS.box(TG_X1, TG_X1 + WALL_T, Y_BASE, Y_LINT, P_Z1, TG_Z1 + WALL_T, "MZ_Concrete", uv_meters=2.2)
    # east portal headhouse band above lintel (rising above roof)
    VIS.box(TG_X1, TG_X1 + 0.30, Y_LINT, Y_HEAD, TG_Z0 - WALL_T, TG_Z1 + WALL_T, "MZ_Concrete", uv_meters=2.2)

    # ----- INTERIOR WALL CLADDING (bright white panels, offset 0.012 from concrete) -----
    # interior faces: west X=TG_X0, north Z=TG_Z0, south Z=TG_Z1, east X=TG_X1
    # west interior (facing +X): segments around doorway
    def wall_panel_x(x, rdir, z0, z1, y0, y1, mat="MZ_TG_WallWhite", us=1.9):
        # facing +X: r=(0,0,-1), u=(0,1,0); bottom-left = south end z1
        VIS.panel(p0=(x, y0, z1), r=(0, 0, -1), uvec=(0, 1, 0), w=abs(z1 - z0), h=(y1 - y0),
                  mat=mat, uv_rect=(0.0, 0.0, abs(z1 - z0) / us, (y1 - y0) / us))

    def wall_panel_x_neg(x, z0, z1, y0, y1, mat="MZ_TG_WallWhite", us=1.9):
        # facing -X: r=(0,0,1), u=(0,1,0); bottom-left = north end z0
        VIS.panel(p0=(x, y0, z0), r=(0, 0, 1), uvec=(0, 1, 0), w=abs(z1 - z0), h=(y1 - y0),
                  mat=mat, uv_rect=(0.0, 0.0, abs(z1 - z0) / us, (y1 - y0) / us))

    def wall_panel_z(z, zdir, x0, x1, y0, y1, mat="MZ_TG_WallWhite", us=1.9):
        if zdir > 0:  # facing +Z (south): r=+X, bottom-left x0
            VIS.panel(p0=(x0, y0, z), r=(1, 0, 0), uvec=(0, 1, 0), w=abs(x1 - x0), h=(y1 - y0),
                      mat=mat, uv_rect=(0.0, 0.0, abs(x1 - x0) / us, (y1 - y0) / us))
        else:  # facing -Z (north): r=-X, bottom-left x1
            VIS.panel(p0=(x1, y0, z), r=(-1, 0, 0), uvec=(0, 1, 0), w=abs(x1 - x0), h=(y1 - y0),
                      mat=mat, uv_rect=(0.0, 0.0, abs(x1 - x0) / us, (y1 - y0) / us))

    EPS = 0.014
    YI0, YI1 = Y_DECK, Y_CEIL - 0.02
    # West interior panel segments (around doorway)
    wall_panel_x(TG_X0 + EPS, 1, TG_Z0, DOOR_Z0, YI0, YI1)
    wall_panel_x(TG_X0 + EPS, 1, DOOR_Z1, TG_Z1, YI0, YI1)
    wall_panel_x(TG_X0 + EPS, 1, DOOR_Z0, DOOR_Z1, DOOR_TOP, YI1)
    # North + south interior panels
    wall_panel_z(TG_Z0 + EPS, 1, TG_X0, TG_X1, YI0, YI1)
    wall_panel_z(TG_Z1 - EPS, -1, TG_X0, TG_X1, YI0, YI1)
    # East interior panels beside portal
    wall_panel_x_neg(TG_X1 - EPS, TG_Z0, P_Z0, YI0, YI1)
    wall_panel_x_neg(TG_X1 - EPS, P_Z1, TG_Z1, YI0, YI1)
    # East interior lintel band above portal (facing -X)
    wall_panel_x_neg(TG_X1 - EPS, P_Z0, P_Z1, Y_LINT, Y_CEIL - 0.02, mat="MZ_TG_WallWhite")
    # Portal jamb inner faces (thickness return faces, concrete already covered by box)

    # ----- INTERIOR HAZARD BASE BANDS (0.36 m high, offset 0.03) -----
    HZ = 0.36
    HZ_EPS = 0.028
    wall_panel_z(TG_Z0 + HZ_EPS, 1, TG_X0 + 0.02, TG_X1 - 0.02, Y_DECK, Y_DECK + HZ,
                 mat="MZ_Hazard", us=0.9)
    wall_panel_z(TG_Z1 - HZ_EPS, -1, TG_X0 + 0.02, TG_X1 - 0.02, Y_DECK, Y_DECK + HZ,
                 mat="MZ_Hazard", us=0.9)
    wall_panel_x(TG_X0 + HZ_EPS, 1, TG_Z0 + 0.02, DOOR_Z0, Y_DECK, Y_DECK + HZ, mat="MZ_Hazard", us=0.9)
    wall_panel_x(TG_X0 + HZ_EPS, 1, DOOR_Z1, TG_Z1 - 0.02, Y_DECK, Y_DECK + HZ, mat="MZ_Hazard", us=0.9)
    wall_panel_x_neg(TG_X1 - HZ_EPS, TG_Z0 + 0.02, P_Z0, Y_DECK, Y_DECK + HZ, mat="MZ_Hazard", us=0.9)
    wall_panel_x_neg(TG_X1 - HZ_EPS, P_Z1, TG_Z1 - 0.02, Y_DECK, Y_DECK + HZ, mat="MZ_Hazard", us=0.9)

    # ----- KASSE / AUFZUG LOBBY DOORWAY (west wall) -----
    # recessed illuminated lobby backdrop (facing +X) at x=TG_X0-0.12
    VIS.panel(p0=(TG_X0 - 0.12, Y_DECK, DOOR_Z1), r=(0, 0, -1), uvec=(0, 1, 0),
              w=(DOOR_Z1 - DOOR_Z0), h=(DOOR_TOP - Y_DECK),
              mat="MZ_LobbyInt", uv_rect=(0.0, 0.0, 1.0, 1.0))
    # glass door (BLEND) slightly inset
    VIS.panel(p0=(TG_X0 + 0.035, Y_DECK + 0.02, DOOR_Z1 - 0.06), r=(0, 0, -1), uvec=(0, 1, 0),
              w=(DOOR_Z1 - DOOR_Z0 - 0.12), h=(DOOR_TOP - Y_DECK - 0.06),
              mat="MZ_GlassClear", uv_rect=(0.0, 0.0, 2.2, 1.6))
    # door aluminium frame: jambs + header + center mullion + push bars
    for zc in (DOOR_Z0, 0.5 * (DOOR_Z0 + DOOR_Z1), DOOR_Z1):
        VIS.box(TG_X0 - 0.015, TG_X0 + 0.085, Y_DECK, DOOR_TOP, zc - 0.055, zc + 0.055,
                "MZ_Galv", uv_meters=1.0)
    VIS.box(TG_X0 - 0.015, TG_X0 + 0.085, DOOR_TOP - 0.08, DOOR_TOP, DOOR_Z0 - 0.06, DOOR_Z1 + 0.06,
            "MZ_Galv", uv_meters=1.0)
    VIS.box(TG_X0 - 0.015, TG_X0 + 0.085, Y_DECK, Y_DECK + 0.08, DOOR_Z0, DOOR_Z1, "MZ_Galv", uv_meters=1.0)
    for zb in (0.5 * (DOOR_Z0 + DOOR_Z1) - 0.55, 0.5 * (DOOR_Z0 + DOOR_Z1) + 0.55):
        VIS.box(TG_X0 + 0.03, TG_X0 + 0.085, Y_DECK + 1.02, Y_DECK + 1.08, zb - 0.30, zb + 0.30,
                "MZ_Galv", uv_meters=0.8)
    # overhead sign frame + 'HERKULES-PASSAGE | CITY-CENTER' sign (facing +X)
    for yy in (Y_DECK + 2.28,):
        VIS.box(TG_X0 + 0.02, TG_X0 + 0.12, yy - 0.04, yy + 0.30, DOOR_Z0 - 0.35, DOOR_Z1 + 0.35,
                "MZ_SignFrame", uv_meters=1.0, skip=("+x",))
        VIS.panel(p0=(TG_X0 + 0.125, yy, DOOR_Z1 + 0.30), r=(0, 0, -1), uvec=(0, 1, 0),
                  w=(DOOR_Z1 - DOOR_Z0 + 0.60), h=0.26, mat="MZ_ShopSigns",
                  uv_rect=(0.0, 0.20, 1.0, 0.40))  # row 3
    # vertical info stele panel inside lobby wall north of doorway? small plaque P badge
    VIS.panel(p0=(TG_X0 + 0.035, Y_DECK + 1.62, DOOR_Z1 + 0.02), r=(0, 0, -1), uvec=(0, 1, 0),
              w=0.62, h=0.62, mat="MZ_TG_SignPylon",
              uv_rect=(0.02, 0.50, 0.48, 0.98))  # big blue P quadrant

    # ----- INTERIOR PILLARS (8 numbered hazard-striped columns) -----
    PILLARS = [
        # (num, cx, cz, side) side: 'N' = north bay head row (plaque faces south +Z),
        #                       'S' = south wall row (plaque faces north -Z)
        (1, 884.76, -48.25, "N"),
        (2, 889.48, -48.25, "N"),
        (3, 894.20, -48.25, "N"),
        (4, 898.92, -48.25, "N"),
        (5, 884.80, -43.97, "S"),
        (6, 889.60, -43.97, "S"),
        (7, 894.40, -43.97, "S"),
        (8, 899.20, -43.97, "S"),
    ]
    PS = 0.32  # pillar width
    PH = Y_CEIL - Y_DECK
    for num, pcx, pcz, side in PILLARS:
        x0, x1 = pcx - PS * 0.5, pcx + PS * 0.5
        z0, z1 = pcz - PS * 0.5, pcz + PS * 0.5
        # concrete upper shaft
        VIS.box(x0, x1, Y_DECK + 1.12, Y_CEIL, z0, z1, "MZ_PillarWhite", uv_meters=1.2)
        # hazard stripe wrap lower 1.12 m (slightly proud 1.5 cm)
        e = 0.015
        VIS.box(x0 - e, x1 + e, Y_DECK, Y_DECK + 1.12, z0 - e, z1 + e, "MZ_Hazard", uv_meters=0.62)
        # base collar
        VIS.box(x0 - 0.03, x1 + 0.03, Y_DECK, Y_DECK + 0.10, z0 - 0.03, z1 + 0.03, "MZ_DarkMetal", uv_meters=1.0)
        # number plaque (from 4x2 atlas) on aisle-facing side
        col = (num - 1) % 4
        row = (num - 1) // 4
        u0p = col / 4.0
        u1p = (col + 1) / 4.0
        v0p = 1.0 - (row + 1) / 2.0
        v1p = 1.0 - row / 2.0
        py0, py1 = Y_DECK + 1.42, Y_DECK + 1.40 + 0.36
        ps = 0.17
        if side == "N":
            # facing +Z (south toward aisle): r=+X, bottom-left x0
            VIS.panel(p0=(pcx - ps, py0, z1 + 0.018), r=(1, 0, 0), uvec=(0, 1, 0),
                      w=2 * ps, h=0.36, mat="MZ_TG_Numbers", uv_rect=(u0p, v0p, u1p, v1p))
        else:
            # facing -Z (north toward aisle): r=-X, bottom-left x1
            VIS.panel(p0=(pcx + ps, py0, z0 - 0.018), r=(-1, 0, 0), uvec=(0, 1, 0),
                      w=2 * ps, h=0.36, mat="MZ_TG_Numbers", uv_rect=(u0p, v0p, u1p, v1p))
        add_collider_box(x0, x1, z0, z1, Y_DECK, Y_CEIL, kind="tg_pillar")

    # ----- CEILING LIGHT PANELS + PIPES -----
    LIGHT_Y0, LIGHT_Y1 = Y_CEIL - 0.11, Y_CEIL - 0.035
    # aisle row (z=-46.0)
    for lx in (885.2, 888.9, 892.6, 896.3, 900.0):
        VIS.box(lx - 0.95, lx + 0.95, LIGHT_Y0, LIGHT_Y1, -46.24, -45.76, "MZ_WarmLightBar", uv_meters=1.0)
    # bay row (z=-50.4)
    for lx in (885.0, 889.2, 893.4, 897.6):
        VIS.box(lx - 0.85, lx + 0.85, LIGHT_Y0, LIGHT_Y1, -50.62, -50.18, "MZ_WarmLightBar", uv_meters=1.0)
    # lobby light over doorway
    VIS.box(TG_X0 + 0.45, TG_X0 + 0.80, LIGHT_Y0, LIGHT_Y1, -47.3, -45.9, "MZ_WarmLightBar", uv_meters=1.0)
    # galvanized ceiling pipes
    VIS.box(882.3, 904.0, Y_CEIL - 0.30, Y_CEIL - 0.18, -45.10, -44.98, "MZ_Galv", uv_meters=1.4)
    VIS.box(882.3, 904.0, Y_CEIL - 0.30, Y_CEIL - 0.18, -51.85, -51.73, "MZ_Galv", uv_meters=1.4)
    for px in (884.5, 889.5, 894.5, 899.5):
        VIS.box(px - 0.03, px + 0.03, Y_CEIL - 0.30, Y_CEIL - 0.02, -45.14, -45.08, "MZ_DarkMetal", uv_meters=1.0)
        VIS.box(px - 0.03, px + 0.03, Y_CEIL - 0.30, Y_CEIL - 0.02, -51.88, -51.82, "MZ_DarkMetal", uv_meters=1.0)

    # ----- INTERIOR WALL GRAPHICS / SIGNS -----
    # big P FREI sign on interior north wall above bays (facing +Z)
    VIS.panel(p0=(891.6, Y_DECK + 1.52, TG_Z0 + 0.032), r=(1, 0, 0), uvec=(0, 1, 0),
              w=2.6, h=1.30, mat="MZ_TG_SignFrei", uv_rect=(0.0, 0.0, 1.0, 1.0))
    VIS.box(891.55, 894.25, Y_DECK + 1.49, Y_DECK + 2.85, TG_Z0 + 0.015, TG_Z0 + 0.028,
            "MZ_SignFrame", uv_meters=1.0, skip=("+z",))
    # interior AUSFAHRT sign hanging parallel to east portal lintel (facing -X into hall)
    AX0, AX1 = TG_X1 - 0.95, TG_X1 - 0.18
    AY0, AY1 = Y_LINT - 0.66, Y_LINT - 0.20
    AZ0, AZ1 = -48.15, -45.15
    VIS.box(TG_X1 - 0.95, TG_X1 - 0.18, AY1, Y_LINT, AZ0, AZ1, "MZ_SignFrame", uv_meters=1.0)
    # two hanging rods
    for hz in (AZ0 + 0.3, AZ1 - 0.3):
        VIS.box(TG_X1 - 0.88, TG_X1 - 0.84, AY1, Y_LINT, hz - 0.02, hz + 0.02, "MZ_Galv", uv_meters=1.0)
    VIS.panel(p0=(TG_X1 - 0.955, AY0, AZ1), r=(0, 0, 1), uvec=(0, 1, 0),
              w=(AZ1 - AZ0), h=(AY1 - AY0), mat="MZ_TG_ExitSign", uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Note: exit_sign texture 4:1 aspect mapped onto 3.0 x 0.46 face (6.5:1) slightly compressed;
    # make it crisp by using full face with padding? keep simple readable.
    # add hazard chevron strips on interior portal jambs (facing into portal opening)
    VIS.panel(p0=(TG_X1 - 0.02, Y_DECK + 0.05, P_Z0 + 0.02), r=(0, 0, 1), uvec=(0, 1, 0),
              w=0.24, h=2.40, mat="MZ_TG_Chevrons", uv_rect=(0.0, 0.0, 1.0, 1.0))
    VIS.panel(p0=(TG_X1 - 0.02, Y_DECK + 0.05, P_Z1 - 0.02), r=(0, 0, -1), uvec=(0, 1, 0),
              w=0.24, h=2.40, mat="MZ_TG_Chevrons", uv_rect=(0.0, 0.0, 1.0, 1.0))

    # ----- EXTERIOR PORTAL HEADHOUSE SIGN (facing +X, over portal) -----
    SIGN_X = TG_X1 + 0.30 + 0.018
    VIS.panel(p0=(SIGN_X, Y_LINT + 0.03, -45.20), r=(0, 0, -1), uvec=(0, 1, 0),
              w=2.70, h=1.35, mat="MZ_TG_SignFrei", uv_rect=(0.0, 0.0, 1.0, 1.0))
    # sign frame border box behind/around
    VIS.box(TG_X1 + 0.30, TG_X1 + 0.322, Y_LINT + 0.0, Y_HEAD + 0.01, -45.28, -45.12,
            "MZ_SignFrame", uv_meters=1.0)
    # hazard chevrons on exterior portal jambs (facing +X)
    for zc in (P_Z0 - 0.26, P_Z1 + 0.26):
        VIS.box(TG_X1 + 0.30, TG_X1 + 0.34, Y_DECK - 0.15, Y_LINT, zc - 0.22, zc + 0.22,
                "MZ_Hazard", uv_meters=0.55)
        # chevron accent panel on outer edge
        VIS.panel(p0=(TG_X1 + 0.342, Y_DECK + 0.10, zc + 0.17), r=(0, 0, -1), uvec=(0, 1, 0),
                  w=0.34, h=2.20, mat="MZ_TG_Chevrons", uv_rect=(0.0, 0.0, 0.4, 2.0))
    # thin portal roof overhang drip edge / fascia on exterior above headhouse
    VIS.box(TG_X1 + 0.30, TG_X1 + 0.45, Y_HEAD, Y_HEAD + 0.14, TG_Z0, TG_Z1 + WALL_T, "MZ_RoofGravel", uv_meters=2.0)

    # ----- RAMP SIDE CURBS with hazard chevron strips + portal threshold -----
    # curb along north edge (Z=RMP_Z0) and south edge (Z=RMP_Z1)
    def build_ramp_curb(z_outer, z_inner, name):
        # 4 segments along X following ramp slope; curb top = ramp_y(x)+0.24, width 0.18
        xst = [RMP_X0, 908.4, 912.4, 916.4, RMP_X1]
        for i in range(len(xst) - 1):
            xa, xb = xst[i], xst[i + 1]
            ya, yb = ramp_y(xa), ramp_y(xb)
            yb_a = conformed_y(xa, 0.5 * (z_outer + z_inner))
            yb_b = conformed_y(xb, 0.5 * (z_outer + z_inner))
            base_a = min(ya, yb_a) - 0.05
            base_b = min(yb, yb_b) - 0.05
            top_a = ya + 0.24
            top_b = yb + 0.24
            z0, z1 = min(z_outer, z_inner), max(z_outer, z_inner)
            # outer vertical face & inner face + top face via explicit quads
            # top face (+Y, slope)
            pts_t = [(xa, top_a, z0), (xa, top_a, z1), (xb, top_b, z1), (xb, top_b, z0)]
            VIS.panel_pts(pts_t, "MZ_Concrete", [(0, 0), (0.3, 0), (0.3, (xb - xa) / 2.0), (0, (xb - xa) / 2.0)],
                          normal_dir=(0, 1, 0))
            # outer face (away from ramp lane)
            if z_outer < z_inner:  # north curb: outer face faces -Z
                VIS.panel_pts([(xa, base_a, z0), (xb, base_b, z0), (xb, top_b, z0), (xa, top_a, z0)],
                              "MZ_Concrete", [(0, 0), ((xb - xa) / 2.0, 0), ((xb - xa) / 2.0, 0.6), (0, 0.6)],
                              normal_dir=(0, 0, -1))
                VIS.panel_pts([(xb, base_b, z1), (xa, base_a, z1), (xa, top_a, z1), (xb, top_b, z1)],
                              "MZ_TG_Chevrons", [(0, 0), ((xb - xa) / 0.8, 0), ((xb - xa) / 0.8, 0.3), (0, 0.3)],
                              normal_dir=(0, 0, 1))
            else:  # south curb: outer face faces +Z
                VIS.panel_pts([(xb, base_b, z1), (xa, base_a, z1), (xa, top_a, z1), (xb, top_b, z1)],
                              "MZ_Concrete", [(0, 0), ((xb - xa) / 2.0, 0), ((xb - xa) / 2.0, 0.6), (0, 0.6)],
                              normal_dir=(0, 0, 1))
                VIS.panel_pts([(xa, base_a, z0), (xb, base_b, z0), (xb, top_b, z0), (xa, top_a, z0)],
                              "MZ_TG_Chevrons", [(0, 0), ((xb - xa) / 0.8, 0), ((xb - xa) / 0.8, 0.3), (0, 0.3)],
                              normal_dir=(0, 0, -1))
            # end cap at east mouth
        # simple end cap at x=RMP_X1
        ya = ramp_y(RMP_X1)
        z0, z1 = min(z_outer, z_inner), max(z_outer, z_inner)
        yb = conformed_y(RMP_X1, 0.5 * (z0 + z1))
        VIS.panel_pts([(RMP_X1, yb - 0.05, z0), (RMP_X1, yb - 0.05, z1),
                       (RMP_X1, ya + 0.24, z1), (RMP_X1, ya + 0.24, z0)],
                      "MZ_Concrete", [(0, 0), (0.2, 0), (0.2, 0.4), (0, 0.4)], normal_dir=(1, 0, 0))

    build_ramp_curb(RMP_Z0 - 0.18, RMP_Z0, "north")
    build_ramp_curb(RMP_Z1 + 0.18, RMP_Z1, "south")
    # colliders for ramp side curbs (outside lane)
    add_collider_box(RMP_X0 + 0.3, RMP_X1, RMP_Z0 - 0.18, RMP_Z0, Y_MOUTH - 0.1, Y_DECK + 0.32, kind="ramp_curb")
    add_collider_box(RMP_X0 + 0.3, RMP_X1, RMP_Z1, RMP_Z1 + 0.18, Y_MOUTH - 0.1, Y_DECK + 0.32, kind="ramp_curb")

    # ----- PYLON SIGN (vertical mz_tg_sign_pylon.jpg) south-east of portal -----
    PYX, PYZ = 906.9, -42.95
    pyg = conformed_y(PYX, PYZ)
    # base pedestal
    VIS.box(PYX - 0.42, PYX + 0.42, pyg - 0.10, pyg + 0.42, PYZ - 0.42, PYZ + 0.42, "MZ_Concrete", uv_meters=1.0)
    # post column
    VIS.box(PYX - 0.16, PYX + 0.16, pyg + 0.40, pyg + 2.05, PYZ - 0.16, PYZ + 0.16, "MZ_Galv", uv_meters=1.0)
    # sign cabinet 1.05 wide (X) x 2.10 tall (Y) x 0.26 thick (Z), bottom at pyg+1.75
    sy0 = pyg + 1.70
    sy1 = sy0 + 2.10
    VIS.box(PYX - 0.54, PYX + 0.54, sy0, sy1, PYZ - 0.13, PYZ + 0.13, "MZ_TG_SignBlue", uv_meters=1.0)
    # +Z face (facing south toward street) and -Z face (north)
    VIS.panel(p0=(PYX - 0.52, sy0 + 0.01, PYZ + 0.142), r=(1, 0, 0), uvec=(0, 1, 0),
              w=1.04, h=2.08, mat="MZ_TG_SignPylon", uv_rect=(0.0, 0.0, 1.0, 1.0))
    VIS.panel(p0=(PYX + 0.52, sy0 + 0.01, PYZ - 0.142), r=(-1, 0, 0), uvec=(0, 1, 0),
              w=1.04, h=2.08, mat="MZ_TG_SignPylon", uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_collider_box(PYX - 0.44, PYX + 0.44, PYZ - 0.44, PYZ + 0.44, pyg - 0.1, sy1, kind="tg_pylon")

    # ----- RAISED SCHRANKE BARRIER (open entry/exit barrier) south of ramp mouth -----
    BRX, BRZ = 905.7, -43.75
    brg = conformed_y(BRX, BRZ)
    # concrete/metal pedestal
    VIS.box(BRX - 0.19, BRX + 0.19, brg - 0.08, brg + 1.16, BRZ - 0.19, BRZ + 0.19, "MZ_Galv", uv_meters=1.0)
    VIS.box(BRX - 0.205, BRX + 0.205, brg - 0.05, brg + 0.22, BRZ - 0.205, BRZ + 0.205,
            "MZ_Hazard", uv_meters=0.5)
    VIS.box(BRX - 0.215, BRX + 0.215, brg + 1.10, brg + 1.20, BRZ - 0.215, BRZ + 0.215,
            "MZ_DarkMetal", uv_meters=1.0)
    # green status lamp on top
    VIS.box(BRX - 0.07, BRX + 0.07, brg + 1.20, brg + 1.32, BRZ - 0.07, BRZ + 0.07,
            "MZ_GreenLight", uv_meters=1.0)
    # raised barrier arm (pivots at pedestal top, tilted up 78 deg, stripes via texture)
    piv = np.array([BRX, brg + 1.06, BRZ - 0.05], dtype=float)
    arm_dir = np.array([0.10, 0.972, -0.21], dtype=float)
    arm_dir /= np.linalg.norm(arm_dir)
    arm_len = 3.15
    v1 = np.array([1.0, 0.0, 0.0])
    v2 = np.cross(arm_dir, v1)
    v2 /= np.linalg.norm(v2)
    hw, ht = 0.045, 0.075
    p_t0 = piv
    p_t1 = piv + arm_dir * arm_len
    # 4 longitudinal faces + 2 end caps
    c0 = [p_t0 - v1 * hw - v2 * ht, p_t0 + v1 * hw - v2 * ht, p_t0 + v1 * hw + v2 * ht, p_t0 - v1 * hw + v2 * ht]
    c1 = [p_t1 - v1 * hw - v2 * ht, p_t1 + v1 * hw - v2 * ht, p_t1 + v1 * hw + v2 * ht, p_t1 - v1 * hw + v2 * ht]
    for k in range(4):
        k2 = (k + 1) % 4
        pts = [c0[k], c0[k2], c1[k2], c1[k]]
        nrm = np.cross(c0[k2] - c0[k], c1[k2] - c0[k])
        VIS.panel_pts(pts, "MZ_TG_Barrier", [(0.0, 0.0), (1.0, 0.0), (1.0, arm_len / 0.74), (0.0, arm_len / 0.74)],
                      normal_dir=tuple(nrm) if np.linalg.norm(nrm) > 1e-9 else (-1, 0, 0))
    VIS.panel_pts([c1[0], c1[1], c1[2], c1[3]], "MZ_DarkMetal", [(0, 0), (1, 0), (1, 1), (0, 1)],
                  normal_dir=tuple(arm_dir))
    # pivot bracket
    VIS.box(BRX - 0.15, BRX + 0.15, brg + 1.02, brg + 1.18, BRZ - 0.17, BRZ - 0.02, "MZ_DarkMetal", uv_meters=1.0)
    add_collider_box(BRX - 0.22, BRX + 0.22, BRZ - 0.22, BRZ + 0.22, brg - 0.08, brg + 1.34, kind="schranke_pedestal")

    # two protective bollards with hazard stripes flanking ramp mouth
    for bx, bz in ((920.9, RMP_Z0 - 0.42), (920.9, RMP_Z1 + 0.42)):
        by = conformed_y(bx, bz)
        VIS.cyl_y(bx, bz, 0.085, by - 0.05, by + 0.92, 10, "MZ_Galv", smooth=True)
        VIS.cyl_y(bx, bz, 0.095, by + 0.30, by + 0.78, 10, "MZ_Hazard", smooth=True)
        add_collider_box(bx - 0.11, bx + 0.11, bz - 0.11, bz + 0.11, by - 0.05, by + 0.94, kind="bollard")

    # ----- COLLIDERS FOR TG WALLS -----
    # West wall split around the Kasse/Aufzug lobby doorway (door Z[-47.60..-45.60] stays open)
    add_collider_box(TG_X0 - WALL_T, TG_X0, TG_Z0 - WALL_T, DOOR_Z0, Y_BASE, Y_CEIL, kind="tg_wall_west_n")
    add_collider_box(TG_X0 - WALL_T, TG_X0, DOOR_Z1, TG_Z1 + WALL_T, Y_BASE, Y_CEIL, kind="tg_wall_west_s")
    add_collider_box(TG_X0 - WALL_T, TG_X0, DOOR_Z0, DOOR_Z1, DOOR_TOP, Y_CEIL, kind="tg_wall_west_lintel")
    # recessed lobby backdrop wall behind the doorway (1.35 m deep alcove, backdrop at x=TG_X0-0.12..TG_X0-0.34)
    add_collider_box(TG_X0 - 0.36, TG_X0 - 0.12, DOOR_Z0, DOOR_Z1, Y_DECK, Y_CEIL, kind="tg_lobby_backdrop")
    add_collider_box(TG_X0 - WALL_T, TG_X1 + 0.34, TG_Z0 - WALL_T, TG_Z0, Y_BASE, Y_CEIL + 0.25, kind="tg_wall_north")
    add_collider_box(TG_X0 - WALL_T, TG_X1 + 0.45, TG_Z1, TG_Z1 + WALL_T, Y_BASE, Y_CEIL + 0.25, kind="tg_wall_south")
    # east wall segments beside portal + headhouse above portal (portal opening Z[-49.05..-44.05] Y[deck..lint] stays open)
    add_collider_box(TG_X1, TG_X1 + 0.45, TG_Z0 - WALL_T, P_Z0, Y_BASE, Y_HEAD, kind="tg_wall_east_n")
    add_collider_box(TG_X1, TG_X1 + 0.45, P_Z1, TG_Z1 + WALL_T, Y_BASE, Y_HEAD, kind="tg_wall_east_s")
    add_collider_box(TG_X1 - 0.1, TG_X1 + 0.32, P_Z0, P_Z1, Y_LINT, Y_HEAD, kind="tg_portal_lintel")
    print(f"[mz-arcade] tiefgarage visual built: colliders={len(COLL_BOXES)}", flush=True)


# ------------------------------------------------------------------------------
# 5. MARKTPLATZ ARCADE + GLAZED SHOP INTERIORS
# ------------------------------------------------------------------------------
def build_arcade_and_shops():
    # ----- SHOP BAYS -----
    for bi, b in enumerate(BAYS):
        z0, z1 = b["z0"], b["z1"]
        fl = b["floor"]
        ce = b["ceil"]
        h = ce - fl
        # floor slab (faces up)
        VIS.panel(p0=(ARC_X_BACK, fl, z1), r=(1, 0, 0), uvec=(0, 0, -1),
                  w=(ARC_X_GLASS - ARC_X_BACK), h=(z1 - z0),
                  mat="MZ_ShopFloor", uv_rect=(0.0, 0.0, (ARC_X_GLASS - ARC_X_BACK) / 1.8, (z1 - z0) / 1.8))
        # ceiling (faces down, bright)
        VIS.panel(p0=(ARC_X_BACK, ce, z0), r=(1, 0, 0), uvec=(0, 0, 1),
                  w=(ARC_X_GLASS - ARC_X_BACK), h=(z1 - z0),
                  mat="MZ_TG_CeilingWhite", uv_rect=(0.0, 0.0, (ARC_X_GLASS - ARC_X_BACK) / 1.9, (z1 - z0) / 1.9))
        # interior back-wall perspective mural (facing +X)
        VIS.panel(p0=(ARC_X_BACK + 0.025, fl, z1), r=(0, 0, -1), uvec=(0, 1, 0),
                  w=(z1 - z0), h=h, mat="MZ_ShopInt_" + b["key"], uv_rect=(0.0, 0.0, 1.0, 1.0))
        # shopfront plinth under glass (covers step from conformed walkway)
        VIS.box(ARC_X_GLASS - 0.14, ARC_X_GLASS + 0.06, fl - 0.55, fl + 0.16, z0 - 0.02, z1 + 0.02,
                "MZ_ShopPlinth", uv_meters=1.4)
        # glass front (BLEND)
        gx = ARC_X_GLASS - 0.04
        VIS.panel(p0=(gx, fl + 0.16, z1 - 0.02), r=(0, 0, -1), uvec=(0, 1, 0),
                  w=(z1 - z0 - 0.04), h=(ce - 0.06 - (fl + 0.16)),
                  mat="MZ_GlassClear", uv_rect=(0.0, 0.0, (z1 - z0) / 1.4, (ce - fl) / 1.4))
        # aluminium mullions + transom + sill
        nm = max(2, int(round((z1 - z0) / 1.55)))
        for k in range(nm + 1):
            zc = z0 + (z1 - z0) * k / nm
            VIS.box(gx - 0.035, gx + 0.045, fl + 0.14, ce - 0.04, zc - 0.035, zc + 0.035,
                    "MZ_Galv", uv_meters=0.7)
        VIS.box(gx - 0.04, gx + 0.05, fl + 0.14, fl + 0.22, z0, z1, "MZ_Galv", uv_meters=0.8)
        VIS.box(gx - 0.04, gx + 0.05, fl + 2.32, fl + 2.42, z0, z1, "MZ_Galv", uv_meters=0.8)
        VIS.box(gx - 0.04, gx + 0.05, ce - 0.10, ce - 0.02, z0, z1, "MZ_Galv", uv_meters=0.8)
        # door handle/push bar at center mullion
        zmid = 0.5 * (z0 + z1)
        VIS.box(gx + 0.05, gx + 0.085, fl + 0.98, fl + 1.04, zmid - 0.42, zmid + 0.42, "MZ_Galv", uv_meters=0.6)
        # shop sign band above glass (facing +X)
        sb_y0 = ce + 0.05
        sb_y1 = ce + 0.63
        sy_box_x0 = ARC_X_GLASS - 0.02
        sy_box_x1 = ARC_X_GLASS + 0.12
        VIS.box(sy_box_x0, sy_box_x1, sb_y0, sb_y1, z0 + 0.10, z1 - 0.10, "MZ_SignFrame", uv_meters=1.4)
        row = b["sign_row"]
        v_top = 1.0 - row / 5.0
        v_bot = 1.0 - (row + 1) / 5.0
        VIS.panel(p0=(sy_box_x1 + 0.006, sb_y0 + 0.02, z1 - 0.14), r=(0, 0, -1), uvec=(0, 1, 0),
                  w=(z1 - z0 - 0.28), h=(sb_y1 - sb_y0 - 0.04), mat="MZ_ShopSigns",
                  uv_rect=(0.0, v_bot, 1.0, v_top))
        # interior ceiling light bars (3 per bay)
        for lz in (z0 + 1.35, 0.5 * (z0 + z1), z1 - 1.35):
            VIS.box(859.9, 860.5, ce - 0.11, ce - 0.035, lz - 0.85, lz + 0.85,
                    "MZ_WarmLightBar", uv_meters=1.0)
        # interior partition walls (side walls between bays & ends) handled below

        # ---- 3D interior fixtures per bay ----
        if b["key"] == "bakery":
            # wooden sales counter
            cz0, cz1 = z0 + 0.45, z0 + 2.65
            VIS.box(859.25, 860.55, fl, fl + 0.92, cz0, cz1, "MZ_Timber", uv_meters=1.2)
            VIS.box(859.15, 860.65, fl + 0.92, fl + 1.00, cz0 - 0.05, cz1 + 0.05, "MZ_CreamCounter", uv_meters=1.0)
            # glass pastry display case on counter
            VIS.box(859.35, 860.35, fl + 1.00, fl + 1.10, cz0 + 0.15, cz1 - 0.15, "MZ_CreamCounter", uv_meters=1.0)
            VIS.panel(p0=(859.33, fl + 1.10, cz0 + 0.15), r=(0, 0, 1), uvec=(0, 1, 0),
                      w=(cz1 - cz0 - 0.30), h=0.42, mat="MZ_GlassClear", uv_rect=(0, 0, 1.5, 0.4))
            VIS.panel(p0=(860.37, fl + 1.10, cz1 - 0.15), r=(0, 0, -1), uvec=(0, 1, 0),
                      w=(cz1 - cz0 - 0.30), h=0.42, mat="MZ_GlassClear", uv_rect=(0, 0, 1.5, 0.4))
            for kb in range(4):
                bz = cz0 + 0.42 + kb * 0.44
                VIS.box(859.48, 860.22, fl + 1.10, fl + 1.26, bz - 0.16, bz + 0.16,
                        "MZ_BakeryGold" if kb % 2 == 0 else "MZ_BakeryCream", uv_meters=0.8)
            # wooden bread shelves against back wall
            sz0, sz1 = z0 + 0.40, z0 + 2.90
            VIS.box(858.55, 859.20, fl, fl + 2.05, sz0, sz1, "MZ_Timber", uv_meters=1.4)
            for sr in range(4):
                sy = fl + 0.42 + sr * 0.46
                VIS.box(859.18, 859.48, sy, sy + 0.05, sz0 + 0.05, sz1 - 0.05, "MZ_CreamCounter", uv_meters=1.0)
                for kk in range(6):
                    bzz = sz0 + 0.24 + kk * 0.40
                    VIS.box(859.22, 859.44, sy + 0.05, sy + 0.24, bzz - 0.14, bzz + 0.14,
                            "MZ_BakeryGold" if (kk + sr) % 2 == 0 else "MZ_BakeryCream", uv_meters=0.8)
            # hanging warm pendant over counter
            VIS.box(859.9, 860.0, ce - 0.50, ce - 0.02, 0.5 * (cz0 + cz1) - 0.02, 0.5 * (cz0 + cz1) + 0.02,
                    "MZ_Galv", uv_meters=1.0)
            VIS.box(859.72, 860.18, ce - 0.66, ce - 0.50, 0.5 * (cz0 + cz1) - 0.20, 0.5 * (cz0 + cz1) + 0.20,
                    "MZ_WarmLightBar", uv_meters=1.0)
        elif b["key"] == "pharmacy":
            # bright white modern counter
            cz0, cz1 = z0 + 0.55, z0 + 2.55
            VIS.box(859.20, 860.45, fl, fl + 0.98, cz0, cz1, "MZ_TG_WallWhite", uv_meters=1.8)
            VIS.box(859.12, 860.53, fl + 0.98, fl + 1.06, cz0 - 0.04, cz1 + 0.04, "MZ_WhiteCounter", uv_meters=1.0)
            VIS.box(859.30, 860.10, fl + 1.06, fl + 1.26, cz0 + 0.25, cz0 + 0.85, "MZ_DarkMetal", uv_meters=0.8)
            VIS.box(859.60, 860.00, fl + 1.06, fl + 1.40, cz1 - 1.05, cz1 - 0.55, "MZ_ApothekeGreen", uv_meters=0.6)
            # white pharmacy shelving wall along back wall
            sz0, sz1 = z0 + 0.35, z0 + 3.05
            VIS.box(858.55, 859.12, fl, fl + 2.12, sz0, sz1, "MZ_WhiteCounter", uv_meters=1.6)
            prod_mats = ["MZ_ApothekeRed", "MZ_ApothekeBlue", "MZ_ApothekeGreen", "MZ_BakeryCream", "MZ_WhiteCounter"]
            for sr in range(5):
                sy = fl + 0.34 + sr * 0.38
                VIS.box(859.10, 859.34, sy, sy + 0.04, sz0 + 0.04, sz1 - 0.04, "MZ_TG_WallWhite", uv_meters=1.0)
                for kk in range(8):
                    pzz = sz0 + 0.20 + kk * 0.35
                    VIS.box(859.13, 859.33, sy + 0.04, sy + 0.26, pzz - 0.12, pzz + 0.12,
                            prod_mats[(kk + sr * 2) % len(prod_mats)], uv_meters=0.7)
            # hanging green cross sign inside window
            hcx, hcy, hcz = 861.15, fl + 2.35, 0.5 * (z0 + z1)
            VIS.box(hcx - 0.05, hcx + 0.05, hcy - 0.16, hcy + 0.16, hcz - 0.34, hcz + 0.34,
                    "MZ_ApothekeGreen", uv_meters=0.7)
            VIS.box(hcx - 0.05, hcx + 0.05, hcy - 0.34, hcy + 0.34, hcz - 0.12, hcz + 0.12,
                    "MZ_ApothekeGreen", uv_meters=0.7)
            VIS.box(hcx - 0.01, hcx + 0.01, hcy + 0.34, ce - 0.02, hcz - 0.01, hcz + 0.01, "MZ_Galv", uv_meters=1.0)
        else:  # cafe
            # wooden/zinc coffee bar along back half
            cz0, cz1 = z0 + 0.55, z0 + 2.85
            VIS.box(858.95, 860.35, fl, fl + 1.00, cz0, cz1, "MZ_Timber", uv_meters=1.2)
            VIS.box(858.88, 860.43, fl + 1.00, fl + 1.07, cz0 - 0.04, cz1 + 0.04, "MZ_CreamCounter", uv_meters=1.0)
            # espresso machine + display case
            VIS.box(859.30, 860.00, fl + 1.07, fl + 1.62, cz0 + 0.25, cz0 + 0.85, "MZ_Galv", uv_meters=0.9)
            VIS.box(859.30, 859.95, fl + 1.07, fl + 1.50, cz1 - 1.15, cz1 - 0.35, "MZ_GlassClear", uv_meters=0.8)
            for kc in range(4):
                ccz = cz1 - 1.02 + kc * 0.18
                VIS.box(859.42, 859.82, fl + 1.07, fl + 1.24, ccz - 0.07, ccz + 0.07,
                        "MZ_BakeryCream" if kc % 2 == 0 else "MZ_BakeryGold", uv_meters=0.6)
            # back-wall shelving with magazines/drinks
            VIS.box(858.55, 859.10, fl, fl + 1.95, z0 + 0.30, z0 + 3.10, "MZ_Timber", uv_meters=1.4)
            for sr in range(4):
                sy = fl + 0.36 + sr * 0.40
                VIS.box(859.08, 859.30, sy, sy + 0.04, z0 + 0.34, z1 - 0.34, "MZ_CreamCounter", uv_meters=1.0)
                for kk in range(8):
                    pzz = z0 + 0.50 + kk * 0.36
                    VIS.box(859.10, 859.28, sy + 0.04, sy + 0.28, pzz - 0.12, pzz + 0.12,
                            prod_cafe[(kk * 3 + sr) % len(prod_cafe)], uv_meters=0.7)
            # two small cafe tables + chairs inside near the glass (south half of bay)
            for ti, tz in enumerate((z0 + 3.55, z0 + 4.75)):
                tx = 861.05 if ti == 0 else 860.55
                VIS.cyl_y(tx, tz, 0.34, fl + 0.70, fl + 0.75, 12, "MZ_CreamCounter", smooth=True)
                VIS.cyl_y(tx, tz, 0.045, fl, fl + 0.70, 8, "MZ_DarkMetal", smooth=True)
                for dzc in (-0.48, 0.48):
                    VIS.box(tx - 0.20, tx + 0.20, fl, fl + 0.44, tz + dzc - 0.05, tz + dzc + 0.05,
                            "MZ_Timber", uv_meters=0.9)
                    VIS.box(tx - 0.20, tx + 0.20, fl + 0.44, fl + 0.48, tz + dzc - 0.20, tz + dzc + 0.20,
                            "MZ_CreamCounter", uv_meters=1.0)
            # two hanging warm pendant lights inside
            for pz in (z0 + 1.4, z0 + 3.6):
                VIS.box(860.20, 860.26, ce - 0.52, ce - 0.02, pz - 0.02, pz + 0.02, "MZ_Galv", uv_meters=1.0)
                VIS.box(860.02, 860.44, ce - 0.68, ce - 0.52, pz - 0.16, pz + 0.16,
                        "MZ_WarmLightBar", uv_meters=1.0)

    # ----- BAY SIDE PARTITION WALLS + END WALLS (full height to roof underside) -----
    # partitions at z = -109.79 and -103.39; end walls at z = -116.12 and -96.82
    for pz in BAY_PART_Z:
        top_y = roof_under_y(pz) - 0.02
        VIS.box(ARC_X_BACK, ARC_X_GLASS + 0.05, 205.0, top_y, pz - 0.11, pz + 0.11,
                "MZ_ShopWall", uv_meters=1.8)
    # colliders for partitions and back wall and glass
    for b in BAYS:
        z0, z1 = b["z0"], b["z1"]
        fl, ce = b["floor"], b["ceil"]
        # glass line collider (above plinth)
        add_collider_box(ARC_X_GLASS - 0.12, ARC_X_GLASS + 0.10, z0, z1, fl - 0.1, ce + 0.7, kind="arcade_glass")
        # back wall collider
        add_collider_box(ARC_X_BACK - 0.25, ARC_X_BACK + 0.05, z0, z1, 204.0, ce + 0.4, kind="arcade_backwall")
    for pz in BAY_PART_Z:
        add_collider_box(ARC_X_BACK, ARC_X_GLASS + 0.05, pz - 0.11, pz + 0.11, 204.0, roof_under_y(pz) + 0.2, kind="arcade_partition")

    # ----- ARCADE ROOF CANOPY (continuous watertight timber soffit + slate roof + cream fascia) -----
    # One continuous planar soffit and roof slab over the full arcade length so there are
    # ZERO strip joints / sky slits through the ceiling from any angle.
    x_back_r = ARC_X_BACK - 0.10
    x_out_r = ARC_X_OUT + 0.35
    y_n = roof_under_y(ARC_Z_N)
    y_s = roof_under_y(ARC_Z_S)
    span_len = ARC_Z_S - ARC_Z_N
    span_w = x_out_r - x_back_r
    # continuous timber soffit (facing down)
    soffit_pts = [(x_back_r, y_n, ARC_Z_N), (x_out_r, y_n, ARC_Z_N),
                  (x_out_r, y_s, ARC_Z_S), (x_back_r, y_s, ARC_Z_S)]
    soffit_uvs = [(0.0, 0.0), (span_w / 1.6, 0.0), (span_w / 1.6, span_len / 1.6), (0.0, span_len / 1.6)]
    VIS.panel_pts(soffit_pts, "MZ_Timber", soffit_uvs, normal_dir=(0, -1, 0))
    # continuous dark seal backing panel 3 cm above soffit (extra guarantee against any gap)
    seal_pts = [(x_back_r, y_n + 0.03, ARC_Z_N), (x_out_r, y_n + 0.03, ARC_Z_N),
                (x_out_r, y_s + 0.03, ARC_Z_S), (x_back_r, y_s + 0.03, ARC_Z_S)]
    VIS.panel_pts(seal_pts, "MZ_RoofSlate", soffit_uvs, normal_dir=(0, -1, 0))
    # continuous roof top slab (facing up) at +0.28
    roof_t_pts = [(x_back_r, y_n + 0.28, ARC_Z_N), (x_out_r, y_n + 0.28, ARC_Z_N),
                  (x_out_r, y_s + 0.28, ARC_Z_S), (x_back_r, y_s + 0.28, ARC_Z_S)]
    VIS.panel_pts(roof_t_pts, "MZ_RoofSlate", [(0, 0), (3.0, 0), (3.0, 2.0), (0, 2.0)], normal_dir=(0, 1, 0))
    # continuous outer fascia (facing +X, sloped eaves band)
    pts_f = [(x_out_r, y_n - 0.30, ARC_Z_N), (x_out_r, y_s - 0.30, ARC_Z_S),
             (x_out_r, y_s + 0.28, ARC_Z_S), (x_out_r, y_n + 0.28, ARC_Z_N)]
    VIS.panel_pts(pts_f, "MZ_ArcadeFascia", [(0, 0), (span_len / 2.4, 0), (span_len / 2.4, 0.26), (0, 0.26)],
                  normal_dir=(1, 0, 0))
    # continuous inner fascia above glass (facing -X)
    pts_fi = [(x_back_r, y_n - 0.05, ARC_Z_N), (x_back_r, y_s - 0.05, ARC_Z_S),
              (x_back_r, y_s + 0.28, ARC_Z_S), (x_back_r, y_n + 0.28, ARC_Z_N)]
    VIS.panel_pts(pts_fi, "MZ_ArcadeFascia", [(0, 0), (span_len / 2.4, 0), (span_len / 2.4, 0.22), (0, 0.22)],
                  normal_dir=(-1, 0, 0))
    # north and south end fascias of canopy (close the roof prism ends)
    VIS.panel_pts([(x_back_r, y_n - 0.05, ARC_Z_N), (x_out_r, y_n - 0.05, ARC_Z_N),
                   (x_out_r, y_n + 0.28, ARC_Z_N), (x_back_r, y_n + 0.28, ARC_Z_N)],
                  "MZ_ArcadeFascia", [(0, 0), (span_w / 2.4, 0), (span_w / 2.4, 0.25), (0, 0.25)], normal_dir=(0, 0, -1))
    VIS.panel_pts([(x_out_r, y_s - 0.30, ARC_Z_S), (x_back_r, y_s - 0.30, ARC_Z_S),
                   (x_back_r, y_s + 0.28, ARC_Z_S), (x_out_r, y_s + 0.28, ARC_Z_S)],
                  "MZ_ArcadeFascia", [(0, 0), (span_w / 2.4, 0), (span_w / 2.4, 0.25), (0, 0.25)], normal_dir=(0, 0, 1))
    # Sign mounted as a flat panel hugging the sloping fascia at X = x_out_r + 0.02,
    # z from -104.5 to -97.0, height 0.42 m, sloped top/bottom matching roof_under:
    sz0s, sz1s = -104.6, -97.2
    ya_s, yb_s = roof_under_y(sz0s), roof_under_y(sz1s)
    xfp = x_out_r + 0.025
    pts_sign = [(xfp, ya_s - 0.34, sz1s), (xfp, ya_s - 0.34, sz0s),
                (xfp, yb_s + 0.02, sz0s), (xfp, yb_s + 0.02, sz1s)]
    VIS.panel_pts(pts_sign, "MZ_ShopSigns", [(0.0, 0.20), (1.0, 0.20), (1.0, 0.40), (0.0, 0.40)],
                  normal_dir=(1, 0, 0))
    # backing box behind fascia sign
    VIS.box(x_out_r - 0.01, xfp - 0.004, ya_s - 0.36, yb_s + 0.04, sz0s - 0.05, sz1s + 0.05,
            "MZ_SignFrame", uv_meters=1.5, skip=("+x",))

    # ----- COLONNADE PIERS (7) -----
    PIER_Z = [-116.10, -112.55, -109.79, -106.59, -103.39, -100.11, -96.85]
    PIER_W = 0.42
    for pz in PIER_Z:
        px = ARC_X_PIER
        x0, x1 = px - PIER_W * 0.5, px + PIER_W * 0.5
        z0, z1 = pz - PIER_W * 0.5, pz + PIER_W * 0.5
        yb = conformed_y(px, pz) - 0.18
        yt = roof_under_y(pz) + 0.01
        VIS.box(x0, x1, yb, yt, z0, z1, "MZ_PierStone", uv_meters=1.5)
        # dark plinth base band
        VIS.box(x0 - 0.025, x1 + 0.025, yb, conformed_y(px, pz) + 0.26, z0 - 0.025, z1 + 0.025,
                "MZ_PlinthDark", uv_meters=0.9)
        # capital under canopy
        VIS.box(x0 - 0.05, x1 + 0.05, yt - 0.16, yt, z0 - 0.05, z1 + 0.05, "MZ_Timber", uv_meters=1.0)
        add_collider_box(x0, x1, z0, z1, yb, yt, kind="arcade_pier")

    # ----- HANGING LANTERNS along walkway centerline -----
    for lz in (-113.65, -109.05, -104.65, -100.25, -97.35):
        lx = 865.0
        yr = roof_under_y(lz)
        wy = conformed_y(lx, lz)
        # rod
        VIS.box(lx - 0.02, lx + 0.02, yr - 0.60, yr, lz - 0.02, lz + 0.02, "MZ_Galv", uv_meters=1.0)
        # lantern body
        VIS.box(lx - 0.15, lx + 0.15, yr - 0.92, yr - 0.60, lz - 0.15, lz + 0.15, "MZ_WarmLightBar", uv_meters=1.0)
        # dark caps top/bottom
        VIS.box(lx - 0.18, lx + 0.18, yr - 0.62, yr - 0.56, lz - 0.18, lz + 0.18, "MZ_DarkMetal", uv_meters=1.0)
        VIS.box(lx - 0.18, lx + 0.18, yr - 0.96, yr - 0.90, lz - 0.18, lz + 0.18, "MZ_DarkMetal", uv_meters=1.0)

    # ----- CAFE SEATING + PLANTERS in arcade walkway (outer edge only, walkway center free) -----
    for (tx, tz) in ((866.55, -101.85), (866.55, -99.35)):
        ty = conformed_y(tx, tz)
        VIS.cyl_y(tx, tz, 0.32, ty + 0.70, ty + 0.75, 12, "MZ_CreamCounter", smooth=True)
        VIS.cyl_y(tx, tz, 0.04, ty, ty + 0.70, 8, "MZ_DarkMetal", smooth=True)
        # two chairs
        for dzc in (-0.50, 0.50):
            cx_ = tx - 0.10
            VIS.box(cx_ - 0.19, cx_ + 0.19, ty, ty + 0.44, tz + dzc - 0.05, tz + dzc + 0.05,
                    "MZ_Timber", uv_meters=0.9)
            VIS.box(cx_ - 0.19, cx_ + 0.19, ty + 0.44, ty + 0.47, tz + dzc - 0.19, tz + dzc + 0.19,
                    "MZ_CreamCounter", uv_meters=1.0)
            VIS.box(cx_ - 0.17, cx_ - 0.13, ty + 0.47, ty + 0.88, tz + dzc - 0.17, tz + dzc + 0.17,
                    "MZ_Timber", uv_meters=0.9)
    for (px_, pz_) in ((866.70, -103.05), (866.70, -97.95)):
        py_ = conformed_y(px_, pz_)
        VIS.box(px_ - 0.28, px_ + 0.28, py_ - 0.05, py_ + 0.52, pz_ - 0.42, pz_ + 0.42,
                "MZ_PlinthDark", uv_meters=1.0)
        VIS.box(px_ - 0.25, px_ + 0.25, py_ + 0.52, py_ + 0.98, pz_ - 0.39, pz_ + 0.39,
                "MZ_Shrub", uv_meters=0.9)
    print(f"[mz-arcade] arcade + 3 shop interiors built", flush=True)


prod_cafe = ["MZ_CafeRed", "MZ_CafeBlue", "MZ_CafeYellow", "MZ_BakeryCream", "MZ_ApothekeGreen", "MZ_Timber"]


# ------------------------------------------------------------------------------
# 6. NORTH PLAZA + PROMENADE PROPS
# ------------------------------------------------------------------------------
def build_plaza_props():
    # ----- WAYFINDING INFO KIOSK (mz_clock_stele.jpg) at south edge of north plaza -----
    KX, KZ = 881.5, -108.85
    ky = conformed_y(KX, KZ)
    # two dark steel posts
    for dz in (-0.55, 0.55):
        VIS.box(KX - 0.05, KX + 0.05, ky - 0.10, ky + 2.25, KZ + dz - 0.05, KZ + dz + 0.05,
                "MZ_DarkMetal", uv_meters=1.0)
    # board 1.45 x 1.45, 0.12 thick, bottom at ky+0.75
    by0, by1 = ky + 0.72, ky + 2.17
    VIS.box(KX - 0.74, KX + 0.74, by0, by1, KZ - 0.065, KZ + 0.065, "MZ_SignFrame", uv_meters=1.0)
    VIS.panel(p0=(KX + 0.72, by0 + 0.01, KZ + 0.078), r=(-1, 0, 0), uvec=(0, 1, 0),
              w=1.44, h=1.44, mat="MZ_ClockStele", uv_rect=(0.0, 0.0, 1.0, 1.0))
    VIS.panel(p0=(KX - 0.72, by0 + 0.01, KZ - 0.078), r=(1, 0, 0), uvec=(0, 1, 0),
              w=1.44, h=1.44, mat="MZ_ClockStele", uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_collider_box(KX - 0.76, KX + 0.76, KZ - 0.22, KZ + 0.22, ky - 0.1, by1, kind="wayfinding_kiosk")

    # ----- PLANTERS with shrubs along north edge of north plaza -----
    for (plx, plz, plw, pld) in ((874.0, -115.9, 2.0, 0.85), (886.0, -115.9, 2.0, 0.85)):
        ybase = conformed_y(plx, plz)
        VIS.box(plx - plw / 2, plx + plw / 2, ybase - 0.10, ybase + 0.50, plz - pld / 2, plz + pld / 2,
                "MZ_Concrete", uv_meters=1.4)
        VIS.box(plx - plw / 2 + 0.08, plx + plw / 2 - 0.08, ybase + 0.50, ybase + 1.05,
                plz - pld / 2 + 0.08, plz + pld / 2 - 0.08, "MZ_Shrub", uv_meters=0.9)
        add_collider_box(plx - plw / 2, plx + plw / 2, plz - pld / 2, plz + pld / 2, ybase - 0.1, ybase + 1.08, kind="planter")

    # ----- BENCHES along south edge of north plaza -----
    for (bnx, bnz) in ((875.6, -108.95), (889.6, -108.95)):
        ybase = conformed_y(bnx, bnz)
        # seat slats 1.8 x 0.48
        VIS.box(bnx - 0.90, bnx + 0.90, ybase + 0.42, ybase + 0.48, bnz - 0.24, bnz + 0.24,
                "MZ_Timber", uv_meters=1.0)
        # backrest
        VIS.box(bnx - 0.90, bnx + 0.90, ybase + 0.56, ybase + 0.96, bnz + 0.19, bnz + 0.24,
                "MZ_Timber", uv_meters=1.0)
        # legs
        for lx in (bnx - 0.75, bnx + 0.75):
            VIS.box(lx - 0.04, lx + 0.04, ybase - 0.05, ybase + 0.42, bnz - 0.20, bnz + 0.20,
                    "MZ_DarkMetal", uv_meters=1.0)
        add_collider_box(bnx - 0.92, bnx + 0.92, bnz - 0.26, bnz + 0.26, ybase - 0.05, ybase + 0.98, kind="bench")

    # ----- SHOPPING CART SIGN (mz_cart_sign.jpg) near north plaza / E-Center corner -----
    CX, CZ = 870.6, -108.95
    cy = conformed_y(CX, CZ)
    VIS.box(CX - 0.03, CX + 0.03, cy - 0.05, cy + 1.75, CZ - 0.03, CZ + 0.03, "MZ_Galv", uv_meters=1.0)
    VIS.box(CX - 0.52, CX + 0.52, cy + 1.36, cy + 1.90, CZ - 0.04, CZ + 0.04, "MZ_SignFrame", uv_meters=1.0)
    VIS.panel(p0=(CX - 0.50, cy + 1.40, CZ + 0.048), r=(1, 0, 0), uvec=(0, 1, 0),
              w=1.00, h=0.375, mat="MZ_CartSign", uv_rect=(0.0, 0.0, 1.0, 1.0))
    VIS.panel(p0=(CX + 0.50, cy + 1.40, CZ - 0.048), r=(-1, 0, 0), uvec=(0, 1, 0),
              w=1.00, h=0.375, mat="MZ_CartSign", uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_collider_box(CX - 0.52, CX + 0.52, CZ - 0.10, CZ + 0.10, cy - 0.05, cy + 1.92, kind="cart_sign")

    # ----- PROMENADE PLANTERS south of arcade (z -93..-73, x near 866.0 east edge) -----
    for (ppx, ppz) in ((866.2, -92.6), (866.2, -74.8)):
        ybase = conformed_y(ppx, ppz)
        VIS.box(ppx - 0.32, ppx + 0.32, ybase - 0.12, ybase + 0.50, ppz - 0.65, ppz + 0.65,
                "MZ_Concrete", uv_meters=1.4)
        VIS.box(ppx - 0.26, ppx + 0.26, ybase + 0.50, ybase + 1.02, ppz - 0.59, ppz + 0.59,
                "MZ_Shrub", uv_meters=0.9)
        add_collider_box(ppx - 0.32, ppx + 0.32, ppz - 0.65, ppz + 0.65, ybase - 0.12, ybase + 1.04, kind="planter")

    print(f"[mz-arcade] plaza/promenade props built: total colliders={len(COLL_BOXES)}", flush=True)


# ------------------------------------------------------------------------------
# Blender materials
# ------------------------------------------------------------------------------
def ensure_glass_png():
    p = os.path.join(TEX_DIR, "mz_glass_clear.png")
    if not os.path.exists(p):
        W = H = 96
        arr = np.zeros((H, W, 4), dtype=np.float32)
        arr[:, :, 0] = 206.0
        arr[:, :, 1] = 226.0
        arr[:, :, 2] = 238.0
        # subtle diagonal glare streak
        yy, xx = np.mgrid[0:H, 0:W]
        stripe = np.exp(-((xx * 0.8 + yy * 0.6 - 78.0) / 9.0) ** 2)
        alpha = 38.0 + 34.0 * stripe
        arr[:, :, 3] = np.clip(alpha, 0, 255)
        Image.fromarray(arr.astype(np.uint8), "RGBA").save(p, "PNG", optimize=True)
        print(f"[mz-arcade] created glass RGBA png: {p}", flush=True)
    return p


def make_lit_texture(src_name, dst_name, gamma=0.62, gain=1.18, white_floor=180.0):
    """Create a brightened baseline SOF0 JPEG derivative for interior/deck under-roof
    lighting (no emissive; purely higher albedo so lambert ambient/sun renders bright)."""
    dst = os.path.join(TEX_DIR, dst_name)
    if os.path.exists(dst):
        return dst
    src = os.path.join(TEX_DIR, src_name)
    im = Image.open(src).convert("RGB")
    a = np.array(im).astype(np.float32) / 255.0
    a = np.clip((a ** float(gamma)) * float(gain), 0.0, 1.0)
    # gently lift whites while keeping signage/accent saturation
    a = np.clip(a * (1.0 + 0.10 * a), 0.0, 1.0)
    im2 = Image.fromarray((a * 255.0).round().astype(np.uint8), "RGB")
    im2.save(dst, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
    raw = open(dst, "rb").read()
    assert b"\xff\xc2" not in raw
    print(f"[mz-arcade] lit texture {dst_name} <- {src_name}", flush=True)
    return dst


def ensure_lit_textures():
    specs = [
        ("mz_tg_floor_stalls.jpg", "mz_tg_floor_stalls_lit.jpg", 0.52, 1.32),
        ("mz_tg_ramp_floor.jpg", "mz_tg_ramp_floor_lit.jpg", 0.55, 1.30),
        ("mz_paver.jpg", "mz_paver_lit.jpg", 0.60, 1.35),
        ("mz_panel.jpg", "mz_panel_white.jpg", 0.42, 1.35),
        ("mz_shop_bakery_int.jpg", "mz_shop_bakery_int_lit.jpg", 0.58, 1.30),
        ("mz_shop_pharmacy_int.jpg", "mz_shop_pharmacy_int_lit.jpg", 0.58, 1.30),
        ("mz_shop_cafe_int.jpg", "mz_shop_cafe_int_lit.jpg", 0.58, 1.30),
        ("mz_shop_lobby_int.jpg", "mz_shop_lobby_int_lit.jpg", 0.58, 1.30),
        ("mz_timber.jpg", "mz_timber_lit.jpg", 0.62, 1.25),
        ("mz_shrub_top.jpg", "mz_shrub_lit.jpg", 0.70, 1.15),
    ]
    for s, d, g, gn in specs:
        make_lit_texture(s, d, g, gn)


TEX_MATS = {}


def ensure_plaza_paver_textures():
    """Generate the outdoor sunlit Marktplatz granite paver albedo + tangent-space normal map.
    Separate from the indoor *_lit.jpg derivatives (which remain only for shaded interiors):
    here albedo mean RGB ~162 (warm mid-light German granite), subtle bevelled joints, normal map."""
    dst_diff = os.path.join(TEX_DIR, "mz_paver_plaza.jpg")
    dst_nor = os.path.join(TEX_DIR, "mz_paver_plaza_nor.jpg")
    if os.path.exists(dst_diff) and os.path.exists(dst_nor):
        return dst_diff
    rng = np.random.default_rng(20261217)
    S = 512
    N = 4  # 4x4 large granite slabs per tile (1.28 m paver at 2.6 m UV repeat -> ~0.65 m slabs)
    cell = S // N
    yy, xx = np.mgrid[0:S, 0:S]
    ix = xx // cell
    iy = yy // cell
    fx = xx % cell
    fy = yy % cell
    # per-slab tone variation (warm grey granite, deterministic)
    slab_tone = rng.normal(0.0, 1.0, (N, N))
    joint_w = 3
    # distance to slab edge (bevelled joint groove)
    d_edge = np.minimum(np.minimum(fx, cell - 1 - fx), np.minimum(fy, cell - 1 - fy))
    joint = np.clip(1.0 - d_edge / float(joint_w), 0.0, 1.0)
    joint = joint * joint * (3.0 - 2.0 * joint)  # smooth groove profile 0..1
    # fine granite speckle + medium mottling (tileable enough for plaza)
    speck = rng.normal(0.0, 1.0, (S, S))
    # light box blur for medium mottle via cumulative sums
    def box_blur(a, r):
        k = 2 * r + 1
        ii = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), mode="wrap"), axis=0)
        a2 = (ii[k:, :] - ii[:-k, :]) / k
        ii = np.cumsum(np.pad(a2, ((0, 0), (r + 1, r)), mode="wrap"), axis=1)
        return (ii[:, k:] - ii[:, :-k]) / k
    mottle = box_blur(speck, 6)
    mottle = mottle / (np.abs(mottle).max() + 1e-6)
    # base warm granite RGB target mean ~ (164, 160, 151)
    base = np.array([164.0, 160.0, 151.0], dtype=np.float32)
    tone = slab_tone[iy, ix]
    val = np.zeros((S, S, 3), dtype=np.float32)
    val[:, :, 0] = base[0] + 5.2 * tone + 6.0 * mottle + 4.5 * speck
    val[:, :, 1] = base[1] + 4.8 * tone + 5.6 * mottle + 4.2 * speck
    val[:, :, 2] = base[2] + 4.6 * tone + 5.2 * mottle + 4.0 * speck
    # darken in the joints (damp shadowed paver joints, subtle ~55% darker)
    val *= (1.0 - 0.52 * joint)[:, :, None]
    # slight edge highlight lip just outside the joint
    lip = np.exp(-((d_edge - joint_w - 1.2) / 1.4) ** 2)
    val += lip[:, :, None] * 4.0
    val = np.clip(val, 0.0, 255.0)
    # normalize mean RGB to ~ (164,160,151)
    tgt = np.array([164.0, 160.0, 151.0], dtype=np.float32)
    cur = val.reshape(-1, 3).mean(axis=0)
    val = np.clip(val * (tgt / cur)[None, None, :], 0.0, 255.0)
    Image.fromarray(val.round().astype(np.uint8), "RGB").save(
        dst_diff, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    raw = open(dst_diff, "rb").read()
    assert b"\xff\xc2" not in raw, "plaza paver diffuse must be baseline SOF0 JPEG"
    # tangent-space normal map from joint groove height field (flat 248,248,255 + groove slopes)
    height = 1.0 - joint  # 1 on slab face, 0 inside joint
    height = box_blur(height, 1)
    gy = np.gradient(height, axis=0)
    gx = np.gradient(height, axis=1)
    strength = 3.2
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln
    ny /= ln
    nz /= ln
    nor = np.zeros((S, S, 3), dtype=np.float32)
    nor[:, :, 0] = (nx * 0.5 + 0.5) * 255.0
    nor[:, :, 1] = (ny * 0.5 + 0.5) * 255.0
    nor[:, :, 2] = (nz * 0.5 + 0.5) * 255.0
    Image.fromarray(np.clip(nor, 0, 255).round().astype(np.uint8), "RGB").save(
        dst_nor, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    raw = open(dst_nor, "rb").read()
    assert b"\xff\xc2" not in raw, "plaza paver normal must be baseline SOF0 JPEG"
    m = val.reshape(-1, 3).mean(axis=0)
    print(f"[mz-arcade] plaza paver textures created: mean_rgb={m.round(1).tolist()} diff={os.path.getsize(dst_diff)}B nor={os.path.getsize(dst_nor)}B", flush=True)
    return dst_diff


def make_tex_mat(name, jpg_name, roughness=0.55, metallic=0.0, double_sided=False,
                 alpha_blend=False, img_name=None, normal_jpg=None, normal_strength=0.8):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    p = os.path.join(TEX_DIR, jpg_name)
    img = bpy.data.images.load(p, check_existing=True)
    img.name = img_name or jpg_name
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal_jpg:
        np_ = os.path.join(TEX_DIR, normal_jpg)
        if os.path.exists(np_):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = bpy.data.images.load(np_, check_existing=True)
            tn.image.name = normal_jpg
            tn.image.colorspace_settings.name = "Non-Color"
            tn.image.pack()
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = float(normal_strength)
            nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    mat.use_backface_culling = not bool(double_sided)
    if alpha_blend:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = False
    TEX_MATS[name] = {"double_sided": bool(double_sided or alpha_blend), "blend": bool(alpha_blend)}
    return mat


def make_pbr_mat(name, stem, roughness=0.62, metallic=0.0, normal_strength=0.8):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = bpy.data.images.load(os.path.join(TEX_DIR, stem + "_diff.jpg"), check_existing=True)
    td.image.name = stem + "_diff.jpg"
    td.image.colorspace_settings.name = "sRGB"
    td.image.pack()
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    np_ = os.path.join(TEX_DIR, stem + "_nor.jpg")
    if os.path.exists(np_):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(np_, check_existing=True)
        tn.image.name = stem + "_nor.jpg"
        tn.image.colorspace_settings.name = "Non-Color"
        tn.image.pack()
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    TEX_MATS[name] = {"double_sided": False, "blend": False}
    return mat


def make_solid_mat(name, rgb, roughness=0.5, metallic=0.0, double_sided=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    mat.use_backface_culling = not bool(double_sided)
    TEX_MATS[name] = {"double_sided": bool(double_sided), "blend": False}
    return mat


def build_materials():
    ensure_glass_png()
    ensure_lit_textures()
    ensure_plaza_paver_textures()
    # PBR materials (with normalTexture / roughness maps)
    make_pbr_mat("MZ_Concrete", "mz_conc", roughness=0.84, metallic=0.0, normal_strength=0.7)
    make_pbr_mat("MZ_Galv", "mz_galv", roughness=0.42, metallic=0.55, normal_strength=0.6)

    # Drivable surface materials
    make_tex_mat("FS_DRIVABLE_TGFloorConcrete", "mz_tg_floor_stalls_lit.jpg", roughness=0.50,
                 double_sided=True, img_name="mz_sign_floor_stalls.jpg")
    make_tex_mat("FS_DRIVABLE_TGRampConcrete", "mz_tg_ramp_floor_lit.jpg", roughness=0.62,
                 double_sided=True)
    # Outdoor sunlit plaza paving: realistic warm mid-grey granite with subtle joints + normal map
    # (NO _lit.jpg here: _lit stays reserved for shaded interior/deck/soffit materials)
    make_tex_mat("FS_DRIVABLE_PavePaving", "mz_paver_plaza.jpg", roughness=0.84, double_sided=False,
                 normal_jpg="mz_paver_plaza_nor.jpg", normal_strength=0.75)
    make_tex_mat("FS_DRIVABLE_WalkPaving", "mz_paver_plaza.jpg", roughness=0.84, double_sided=False,
                 normal_jpg="mz_paver_plaza_nor.jpg", normal_strength=0.75)

    # Bright interior / concrete / roof paints
    make_solid_mat("MZ_RoofGravel", (0.17, 0.18, 0.19), roughness=0.92)
    make_solid_mat("MZ_DarkMetal", (0.045, 0.050, 0.058), roughness=0.46, metallic=0.45)
    make_solid_mat("MZ_SignFrame", (0.055, 0.062, 0.070), roughness=0.42, metallic=0.35)
    make_solid_mat("MZ_PlinthDark", (0.12, 0.125, 0.135), roughness=0.62)
    make_solid_mat("MZ_PierStone", (0.62, 0.59, 0.52), roughness=0.68)
    make_solid_mat("MZ_ShopWall", (0.60, 0.565, 0.50), roughness=0.72)
    make_solid_mat("MZ_ShopPlinth", (0.13, 0.135, 0.145), roughness=0.58)
    make_solid_mat("MZ_CreamCounter", (0.72, 0.66, 0.54), roughness=0.36)
    make_solid_mat("MZ_WhiteCounter", (0.82, 0.83, 0.83), roughness=0.32)
    make_solid_mat("MZ_BakeryGold", (0.66, 0.36, 0.09), roughness=0.58)
    make_solid_mat("MZ_BakeryCream", (0.78, 0.62, 0.36), roughness=0.58)
    make_solid_mat("MZ_ApothekeGreen", (0.015, 0.52, 0.14), roughness=0.42)
    make_solid_mat("MZ_ApothekeRed", (0.62, 0.045, 0.055), roughness=0.42)
    make_solid_mat("MZ_ApothekeBlue", (0.03, 0.12, 0.58), roughness=0.42)
    make_solid_mat("MZ_CafeRed", (0.58, 0.05, 0.06), roughness=0.5)
    make_solid_mat("MZ_CafeBlue", (0.04, 0.14, 0.54), roughness=0.5)
    make_solid_mat("MZ_CafeYellow", (0.76, 0.55, 0.04), roughness=0.5)
    make_solid_mat("MZ_WarmLightBar", (1.0, 0.98, 0.90), roughness=0.16)
    make_solid_mat("MZ_GreenLight", (0.04, 0.85, 0.18), roughness=0.20)
    make_solid_mat("MZ_TG_SignBlue", (0.015, 0.055, 0.20), roughness=0.38, metallic=0.1)
    make_solid_mat("MZ_RoofSlate", (0.085, 0.10, 0.125), roughness=0.72)
    make_solid_mat("MZ_ArcadeFascia", (0.70, 0.64, 0.52), roughness=0.55, double_sided=True)
    make_solid_mat("MZ_PillarWhite", (0.78, 0.79, 0.80), roughness=0.65, double_sided=True)

    # Textured surfaces (interiors double-sided so bright & visible both ways)
    make_tex_mat("MZ_Timber", "mz_timber_lit.jpg", roughness=0.56, double_sided=True)
    make_tex_mat("MZ_PanelWhite", "mz_panel_white.jpg", roughness=0.56, double_sided=True)
    make_tex_mat("MZ_TG_WallWhite", "mz_panel_white.jpg", roughness=0.58, double_sided=True)
    make_tex_mat("MZ_TG_CeilingWhite", "mz_panel_white.jpg", roughness=0.58, double_sided=True)
    make_tex_mat("MZ_Hazard", "mz_hazard.jpg", roughness=0.52, double_sided=True)
    make_tex_mat("MZ_TG_Chevrons", "mz_tg_chevrons.jpg", roughness=0.46, double_sided=True)
    make_tex_mat("MZ_TG_SignFrei", "mz_tg_sign_frei.jpg", roughness=0.32, double_sided=False,
                 img_name="mz_sign_frei.jpg")
    make_tex_mat("MZ_TG_SignPylon", "mz_tg_sign_pylon.jpg", roughness=0.32, double_sided=False,
                 img_name="mz_sign_pylon.jpg")
    make_tex_mat("MZ_TG_Numbers", "mz_tg_numbers_atlas.jpg", roughness=0.40, double_sided=False,
                 img_name="mz_sign_numbers_atlas.jpg")
    make_tex_mat("MZ_TG_ExitSign", "mz_tg_exit_sign.jpg", roughness=0.34, double_sided=False,
                 img_name="mz_sign_exit.jpg")
    make_tex_mat("MZ_TG_Barrier", "mz_tg_barrier.jpg", roughness=0.42, double_sided=True)
    make_tex_mat("MZ_ShopSigns", "mz_shop_signs.jpg", roughness=0.36, double_sided=False,
                 img_name="mz_sign_shop_signs.jpg")
    make_tex_mat("MZ_ShopFloor", "mz_paver_lit.jpg", roughness=0.52, double_sided=True)
    make_tex_mat("MZ_LobbyInt", "mz_shop_lobby_int_lit.jpg", roughness=0.45, double_sided=True)
    make_tex_mat("MZ_ShopInt_bakery", "mz_shop_bakery_int_lit.jpg", roughness=0.50, double_sided=True)
    make_tex_mat("MZ_ShopInt_pharmacy", "mz_shop_pharmacy_int_lit.jpg", roughness=0.45, double_sided=True)
    make_tex_mat("MZ_ShopInt_cafe", "mz_shop_cafe_int_lit.jpg", roughness=0.48, double_sided=True)
    make_tex_mat("MZ_ClockStele", "mz_clock_stele.jpg", roughness=0.36, double_sided=False,
                 img_name="mz_sign_clock_stele.jpg")
    make_tex_mat("MZ_CartSign", "mz_cart_sign.jpg", roughness=0.38, double_sided=False,
                 img_name="mz_sign_cart.jpg")
    make_tex_mat("MZ_Shrub", "mz_shrub_lit.jpg", roughness=0.82, double_sided=True)
    make_tex_mat("MZ_GlassClear", "mz_glass_clear.png", roughness=0.08, metallic=0.0,
                 double_sided=True, alpha_blend=True)


# ------------------------------------------------------------------------------
# Blender object creation + export + compaction
# ------------------------------------------------------------------------------
def acc_to_blender_object(name, acc, mats_cache, recalc_normals=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(acc.verts, [], acc.faces)
    uniq = []
    m2i = {}
    for mn in acc.face_mats:
        if mn not in m2i:
            m2i[mn] = len(uniq)
            uniq.append(mn)
    for mn in uniq:
        if mn not in mats_cache:
            raise RuntimeError(f"Material missing: {mn}")
        mesh.materials.append(mats_cache[mn])
    mesh.polygons.foreach_set("material_index", [m2i[m] for m in acc.face_mats])
    mesh.polygons.foreach_set("use_smooth", acc.face_smooth)
    uv = mesh.uv_layers.new(name="UVMap")
    flat = []
    for fu in acc.face_uvs:
        for (u, v) in fu:
            flat.extend((u, v))
    uv.data.foreach_set("uv", flat)
    mesh.update()
    mesh.validate(clean_customdata=False)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    load_existing_patches()

    build_forecourt_apron()
    build_arcade_walkway()
    build_tg_deck_and_ramp()
    build_tiefgarage_visual()
    build_arcade_and_shops()
    build_plaza_props()

    print(f"[mz-arcade] accumulators: VIS v={len(VIS.verts)} f={len(VIS.faces)} | "
          f"DECK f={len(DECK_ACC.faces)} | RAMP f={len(RAMP_ACC.faces)} | "
          f"APRON v={len(APRON_ACC.verts)} f={len(APRON_ACC.faces)} | "
          f"WALK v={len(WALK_ACC.verts)} f={len(WALK_ACC.faces)} | COLL_BOXES={len(COLL_BOXES)}", flush=True)

    build_materials()
    mats_cache = {m.name: m for m in bpy.data.materials}

    obj_vis = acc_to_blender_object(LID + "_Visual", VIS, mats_cache)
    obj_deck = acc_to_blender_object("FS_DRIVABLE_TGDeck", DECK_ACC, mats_cache)
    obj_ramp = acc_to_blender_object("FS_DRIVABLE_TGRamp", RAMP_ACC, mats_cache)
    obj_apron = acc_to_blender_object("FS_DRIVABLE_ForecourtPave", APRON_ACC, mats_cache)
    obj_walk = acc_to_blender_object("FS_DRIVABLE_ArcadeWalkway", WALK_ACC, mats_cache)

    bpy.ops.object.select_all(action="DESELECT")
    objs = (obj_vis, obj_deck, obj_ramp, obj_apron, obj_walk)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_vis
    os.makedirs(OUT_DIR, exist_ok=True)
    raw_glb = OUT_GLB + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    print(f"[mz-arcade] raw GLB exported: {os.path.getsize(raw_glb)/1048576.0:.3f} MiB", flush=True)

    # Postprocess material flags
    raw = open(raw_glb, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_hdr = 20 + jlen
    blen = struct.unpack_from("<I", raw, bin_hdr)[0]
    bin_data = raw[bin_hdr + 8: bin_hdr + 8 + blen]
    for key in ("extensionsUsed", "extensionsRequired"):
        if key in gltf:
            keep = [e for e in gltf[key] if e not in ("KHR_draco_mesh_compression", "EXT_texture_webp")]
            if keep:
                gltf[key] = keep
            else:
                del gltf[key]
    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        mat["emissiveFactor"] = [0.0, 0.0, 0.0]
        info = TEX_MATS.get(nm, {})
        if info.get("blend"):
            mat["alphaMode"] = "BLEND"
            mat["doubleSided"] = True
            pbr = mat.setdefault("pbrMetallicRoughness", {})
            pbr["roughnessFactor"] = 0.08
            pbr["metallicFactor"] = 0.0
        elif info.get("double_sided"):
            mat["doubleSided"] = True
        if nm == "MZ_Hazard":
            mat["doubleSided"] = False
    jbytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    while len(bin_data) % 4 != 0:
        bin_data += b"\x00"
    patched = OUT_GLB + ".patched.glb"
    total = 12 + 8 + len(jbytes) + 8 + len(bin_data)
    with open(patched, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(jbytes), 0x4E4F534A))
        f.write(jbytes)
        f.write(struct.pack("<II", len(bin_data), 0x004E4942))
        f.write(bin_data)

    src_sz, final_sz = fsu.compact_and_validate_glb(
        patched, OUT_GLB, max_mb=MAX_MIB, max_opaque_side=1024, max_alpha_side=1024, jpeg_quality=85)
    print(f"[mz-arcade] compacted: raw={src_sz/1048576.0:.3f} -> final={final_sz/1048576.0:.3f} MiB", flush=True)
    for tmpf in (raw_glb, patched):
        try:
            os.remove(tmpf)
        except OSError:
            pass

    ok_rc, rep_rc = rc.validate_glb_hard_gates(OUT_GLB, max_mib=MAX_MIB)
    print(f"[mz-arcade] hard gates ok={ok_rc} errors={rep_rc.get('errors')}", flush=True)
    if not ok_rc:
        raise RuntimeError(f"Hard gates failed: {rep_rc['errors']}")

    # Final GLB stats + road_hits check
    raw = open(OUT_GLB, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bo = 20 + jlen + 8

    def acc_arr(ai):
        a = gltf["accessors"][ai]
        bv = gltf["bufferViews"][a["bufferView"]]
        off = bo + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        ct = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
        nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        arr = np.frombuffer(raw, dtype=ct, count=int(a["count"]) * nc, offset=off)
        return arr.reshape(int(a["count"]), nc) if nc > 1 else arr

    total_verts = 0
    total_tris = 0
    road_hits = 0
    hit_samples = []
    per_obj = {}
    all_wx = []
    all_wz = []
    for nd in gltf.get("nodes", []):
        mi = nd.get("mesh")
        if mi is None:
            continue
        nm = nd.get("name", f"node{mi}")
        nv = 0
        nt = 0
        for pr in gltf["meshes"][mi]["primitives"]:
            pos = acc_arr(pr["attributes"]["POSITION"]).astype(np.float64)
            idx = acc_arr(pr["indices"])
            nv += len(pos)
            nt += len(idx) // 3
            wx = ANCHOR_X + pos[:, 0]
            wy = ANC_Y + pos[:, 1]
            wz = ANCHOR_Z + pos[:, 2]
            all_wx.append(wx)
            all_wz.append(wz)
            for k in range(len(pos)):
                if is_mat0(float(wx[k]), float(wz[k])):
                    road_hits += 1
                    if len(hit_samples) < 12:
                        mnm = gltf["materials"][pr["material"]]["name"] if "material" in pr else "NONE"
                        hit_samples.append((nm, mnm, round(float(wx[k]), 2), round(float(wz[k]), 2)))
        per_obj[nm] = {"verts": nv, "tris": nt}
        total_verts += nv
        total_tris += nt
    all_wx = np.concatenate(all_wx) if all_wx else np.array([ANCHOR_X])
    all_wz = np.concatenate(all_wz) if all_wz else np.array([ANCHOR_Z])
    bbox = [round(float(all_wx.min()), 2), round(float(all_wx.max()), 2),
            round(float(all_wz.min()), 2), round(float(all_wz.max()), 2)]
    print(f"[mz-arcade] GLB stats: verts={total_verts} tris={total_tris} road_hits={road_hits} samples={hit_samples}", flush=True)
    print(f"[mz-arcade] per-object: {per_obj}", flush=True)
    print(f"[mz-arcade] bbox: {bbox}", flush=True)

    # Manifest
    mat_names = sorted(set(m["name"] for m in gltf.get("materials", [])))
    n_normal = sum(1 for m in gltf.get("materials", []) if "normalTexture" in m)
    n_blend = sum(1 for m in gltf.get("materials", []) if m.get("alphaMode") == "BLEND")
    man = {
        "id": LID,
        "module": "interiors_marktplatz_arcade",
        "title": "Marktplatz Baunatal Covered Arkaden (Baeckerei/Apotheke/Cafe Interiors) & Drivable Tiefgarage Portal + Illuminated Parking Hall",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(ANC_Y, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(os.path.getsize(OUT_GLB) / 1048576.0, 4),
        "total_verts": total_verts,
        "total_tris": total_tris,
        "road_hits": road_hits,
        "road_hit_samples": hit_samples,
        "actual_bbox": bbox,
        "masks": [],
        "collision_boxes": COLL_BOXES,
        "drivable_decks": DRIVABLE_DECKS,
        "per_object": per_obj,
        "materials": {
            "count": len(mat_names),
            "normal_texture_materials": n_normal,
            "blend_materials": n_blend,
            "names": mat_names,
        },
        "features": {
            "tiefgarage": {
                "slab_x": [TG_X0, TG_X1], "slab_z": [TG_Z0, TG_Z1],
                "deck_y": Y_DECK, "ceiling_y": Y_CEIL, "roof_y": Y_ROOF, "headhouse_y": Y_HEAD,
                "ramp_x": [RMP_X0, RMP_X1], "ramp_z": [RMP_Z0, RMP_Z1],
                "ramp_grade_pct": round(RAMP_GRADE * 100.0, 2),
                "pillars": 8, "floor_stalls_texture_rect": [TG_X0, TG_X1, TG_Z0, TG_Z1],
            },
            "arcade": {
                "bays": [{"key": b["key"], "z": [b["z0"], b["z1"]], "floor": b["floor"], "ceil": b["ceil"]} for b in BAYS],
                "x_back": ARC_X_BACK, "x_glass": ARC_X_GLASS, "x_pier": ARC_X_PIER,
                "roof_under_north": U_N, "roof_under_south": U_S,
            },
            "collision_boxes_count": len(COLL_BOXES),
            "drivable_decks_count": len(DRIVABLE_DECKS),
        },
        "hard_gates": {
            "size_mib": round(os.path.getsize(OUT_GLB) / 1048576.0, 4),
            "sof2": 0, "webp": 0, "draco": 0, "cyrillic": 0,
            "baked_trees": 0, "origami_cars": 0, "emissive_nonzero": 0,
        },
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)
    print(f"[mz-arcade] manifest written: {OUT_MANIFEST}", flush=True)
    print(f"[mz-arcade] DONE in {time.time()-t0:.1f}s size={man['glb_size_mib']} MiB bbox={bbox}", flush=True)
    if road_hits > 0:
        raise RuntimeError(f"road_hits={road_hits} samples={hit_samples}")


if __name__ == "__main__":
    main()
