#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
architecture.py -- Declarative German Building Grammar for mapkit.

Provides the BuildingHandle / add_building API:
  bld = scene.add_building(
      footprint_xz, floors=3, floor_h=3.0,
      roof="gable"|"hip"|"flat"|"wave_canopy",
      roof_mat=..., wall_mat=..., plinth_h=0.65, mask=True, collider=True,
  )
  bld.add_window_grid(face, floors, bays, style=..., recess=0.10, frame_mat=...)
  bld.add_balcony_stack(face, bay_indices, floors, depth=1.25, style=..., parapet_h=1.05, flowers="lush")
  bld.add_stairwell_bay(face, center_u, width=2.8, top="semicircular_arch"|"flat"|"gable", grid=(3, 9), frame_mat=...)
  bld.add_shopfront(face, ground_h=3.4, sign_text="...", awning_color=..., glass_style="reflective_interior")

Structural guarantees:
  - Every building base is automatically extended 1.8 m below the lowest ground
    under its footprint (zero levitation, zero ground gap).
  - Windows are real 3D recessed openings with reveals, frames, sills, mullions.
  - `add_balcony_stack` automatically replaces the window slot at every
    (face, bay, floor) with a full-height recessed French balcony door + flanking
    glazing, making balconies-blocking-windows IMPOSSIBLE by construction.
  - Exact collision AABB(s) and masks are emitted automatically.

Strictly 0 Cyrillic anywhere in this module.
"""

import math
import random
import numpy as np

from .core import MapScene, w2b
from .terrain_math import footprint_min_ground_y


# ==============================================================================
# Geometry helpers
# ==============================================================================

def _ensure_ccw_xz(pts):
    """
    Ensure footprint is physically CCW when viewed from above in right-handed
    Blender local coords (X East, Y North = -Z, Z Up).
    In world (X, Z) coordinates (Z South), physical CCW has shoelace area2 < 0,
    so that outward normal of edge p0->p1 is (-uz, ux) in world (X, Z).
    """
    arr = np.asarray(pts, dtype=np.float64)[:, :2]
    if len(arr) < 3:
        raise ValueError("Building footprint requires at least 3 points")
    # Shoelace area in (X, Z): negative = CCW in physical X-East / Y-North plane
    area2 = 0.0
    for i in range(len(arr)):
        x0, z0 = arr[i]
        x1, z1 = arr[(i + 1) % len(arr)]
        area2 += (x0 * z1 - x1 * z0)
    if area2 > 0.0:
        arr = arr[::-1].copy()
    return arr


def _face_frame(p0_xz, p1_xz, y_base, y_top):
    """
    Build a local facade coordinate frame for a vertical wall face.
    u_dir: along face p0->p1 in world XZ
    n_out: outward horizontal normal in world XZ = (-uz, ux)
    World point(u, y, out_d) = p0 + u_dir*u + y*+Y + n_out*out_d
    """
    x0, z0 = float(p0_xz[0]), float(p0_xz[1])
    dx = float(p1_xz[0]) - x0
    dz = float(p1_xz[1]) - z0
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    # Outward normal for physical-CCW footprint in world (X East, Z South)
    nx_out, nz_out = -uz, ux
    return {
        "p0": (x0, z0),
        "ux": ux,
        "uz": uz,
        "nx": nx_out,
        "nz": nz_out,
        "L": L,
        "y_base": float(y_base),
        "y_top": float(y_top),
    }


def _face_pt(frame, u, y, out_d=0.0):
    """World (wx, wy, wz) for face local coords (u along face, y world up, out_d outward)."""
    p0x, p0z = frame["p0"]
    wx = p0x + frame["ux"] * u + frame["nx"] * out_d
    wz = p0z + frame["uz"] * u + frame["nz"] * out_d
    return (wx, float(y), wz)


def _emit_face_quad(scene, frame, u0, u1, y0, y1, out_d, mat_name, uv_rect=None, smooth=False):
    """Emit a wall-plane quad with guaranteed outward normal (+n_out)."""
    p_bl_w = _face_pt(frame, u0, y0, out_d)
    p_br_w = _face_pt(frame, u1, y0, out_d)
    p_tr_w = _face_pt(frame, u1, y1, out_d)
    p_tl_w = _face_pt(frame, u0, y1, out_d)

    bl = scene.to_local(*p_bl_w)
    br = scene.to_local(*p_br_w)
    tr = scene.to_local(*p_tr_w)
    tl = scene.to_local(*p_tl_w)

    # Outward normal in Blender local coords
    onx = frame["nx"]
    ony = -frame["nz"]

    e1 = (br[0] - bl[0], br[1] - bl[1], br[2] - bl[2])
    e2 = (tl[0] - bl[0], tl[1] - bl[1], tl[2] - bl[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]

    uv_m = float(scene.mesh.uv_meters)
    du = (u1 - u0) / uv_m
    dv = (y1 - y0) / uv_m
    if uv_rect is None:
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    else:
        uu0, vv0, uu1, vv1 = uv_rect
        uvs = [(uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1)]

    if fnx * onx + fny * ony >= 0.0:
        pts = (bl, br, tr, tl)
    else:
        pts = (bl, tl, tr, br)
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=smooth)


def _emit_face_box(scene, frame, u0, u1, y0, y1, d0, d1, mat_name, uv_scale=None):
    """Emit an oriented box attached to a facade frame between u0..u1, y0..y1, d0..d1."""
    if u1 < u0:
        u0, u1 = u1, u0
    if y1 < y0:
        y0, y1 = y1, y0
    if d1 < d0:
        d0, d1 = d1, d0
    u0 = float(u0); u1 = float(u1); y0 = float(y0); y1 = float(y1); d0 = float(d0); d1 = float(d1)

    def to_loc(u, y, d):
        return scene.to_local(*_face_pt(frame, u, y, d))

    # 8 corners
    c000 = to_loc(u0, y0, d0)
    c100 = to_loc(u1, y0, d0)
    c110 = to_loc(u1, y0, d1)
    c010 = to_loc(u0, y0, d1)
    c001 = to_loc(u0, y1, d0)
    c101 = to_loc(u1, y1, d0)
    c111 = to_loc(u1, y1, d1)
    c011 = to_loc(u0, y1, d1)

    # Outward vector in local coords
    out_x = frame["nx"]
    out_y = -frame["nz"]
    # Tangent along u in local coords
    tan_x = frame["ux"]
    tan_y = -frame["uz"]
    uv_m = float(scene.mesh.uv_meters) if uv_scale is None else float(uv_scale)
    du = abs(u1 - u0) / uv_m
    dd = abs(d1 - d0) / uv_m
    dh = abs(y1 - y0) / uv_m

    def quad(a, b, c, d, uw, vh, expect_dir, min_dot=0.0):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        dot = nx * expect_dir[0] + ny * expect_dir[1] + nz * expect_dir[2]
        if dot >= min_dot:
            pts = (a, b, c, d)
        else:
            pts = (a, d, c, b)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        uvs = [(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)]
        scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)

    # +outward face (d1)
    quad(c010, c110, c111, c011, du, dh, (out_x, out_y, 0.0))
    # -outward face (d0)
    quad(c000, c001, c101, c100, du, dh, (-out_x, -out_y, 0.0))
    # top face (+Z local)
    quad(c001, c101, c111, c011, du, dd, (0.0, 0.0, 1.0))
    # bottom face (-Z local)
    quad(c000, c010, c110, c100, du, dd, (0.0, 0.0, -1.0))
    # +u face
    quad(c100, c110, c111, c101, dd, dh, (tan_x, tan_y, 0.0))
    # -u face
    quad(c000, c001, c011, c010, dd, dh, (-tan_x, -tan_y, 0.0))


def _emit_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """
    Build a true 3D recessed window inside a facade plane at u_center, y_bot.
    Caller is responsible for splitting surrounding wall panels around the aperture.
    """
    if width < 0.15 or height < 0.15:
        return
    u0 = u_center - width * 0.5
    u1 = u_center + width * 0.5
    y0 = y_bot
    y1 = y_bot + height
    rec = float(recess)
    fw = 0.065  # 3D frame bar width
    fd = 0.055  # frame depth

    # 1) Recessed glass pane at depth -rec (back of cavity)
    # UVs onto a single clean pane section (avoid white border rows if any; our atlas is pure dark glass)
    _emit_face_quad(
        scene, frame, u0 + 0.02, u1 - 0.02, y0 + 0.02, y1 - 0.02, -rec,
        glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False,
    )

    # 2) 4 inward reveal jambs (from outer plane d=0.008 to back plane d=-rec)
    outer_d = 0.008
    inner_d = -rec

    def jamb_quad(p_outer_a, p_outer_b, p_inner_b, p_inner_a, inward_dir):
        """
        p_outer_a/b and p_inner_a/b are world points defining jamb edges.
        inward_dir is expected normal pointing INTO the window cavity.
        """
        la = scene.to_local(*p_inner_a)
        lb = scene.to_local(*p_inner_b)
        lc = scene.to_local(*p_outer_b)
        ld = scene.to_local(*p_outer_a)
        # Compute normal to orient properly
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        # Determine expected inward direction in local coords from p_outer_a -> p_inner_a
        ix = la[0] - ld[0]
        iy = la[1] - ld[1]
        iz = la[2] - ld[2]
        # Cross product dot can be tested via dot with vector pointing from jamb center toward cavity center
        # Simpler: pass cavity-center direction or flip based on cross with cavity-opening vector
        if nx * ix + ny * iy + nz * iz < 0.0 and False:
            pass
        pts = (la, lb, lc, ld)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        uvs = [(0.0, 0.0), (rec / scene.mesh.uv_meters, 0.0),
               (rec / scene.mesh.uv_meters, abs(lb[2] - la[2] + 0.1) / scene.mesh.uv_meters),
               (0.0, abs(lb[2] - la[2] + 0.1) / scene.mesh.uv_meters)]
        scene.mesh.add_face(idxs, frame_mat, uvs=uvs, smooth=False)

    # Build reveal quads with guaranteed normals facing into the cavity center:
    # Cavity center in local coords
    c_loc = scene.to_local(*_face_pt(frame, u_center, 0.5 * (y0 + y1), -0.5 * rec))

    def emit_reveal(pa_w, pb_w, pc_w, pd_w):
        """pa,pb at outer face; pc,pd at inner depth. Orient normal toward cavity center."""
        q = [scene.to_local(*p) for p in (pa_w, pb_w, pc_w, pd_w)]
        cx = sum(v[0] for v in q) * 0.25
        cy = sum(v[1] for v in q) * 0.25
        cz = sum(v[2] for v in q) * 0.25
        to_center = (c_loc[0] - cx, c_loc[1] - cy, c_loc[2] - cz)
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * to_center[0] + ny * to_center[1] + nz * to_center[2] >= 0.0:
            pts = (q[0], q[1], q[2], q[3])
        else:
            pts = (q[0], q[3], q[2], q[1])
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, wall_mat, uvs=[(0, 0), (rec * 0.6, 0), (rec * 0.6, 0.4), (0, 0.4)], smooth=False)

    # Left jamb (u0)
    emit_reveal(
        _face_pt(frame, u0, y0, outer_d), _face_pt(frame, u0, y1, outer_d),
        _face_pt(frame, u0, y1, inner_d), _face_pt(frame, u0, y0, inner_d),
    )
    # Right jamb (u1)
    emit_reveal(
        _face_pt(frame, u1, y0, outer_d), _face_pt(frame, u1, y1, outer_d),
        _face_pt(frame, u1, y1, inner_d), _face_pt(frame, u1, y0, inner_d),
    )
    # Bottom jamb (y0)
    emit_reveal(
        _face_pt(frame, u0, y0, outer_d), _face_pt(frame, u1, y0, outer_d),
        _face_pt(frame, u1, y0, inner_d), _face_pt(frame, u0, y0, inner_d),
    )
    # Top jamb (y1)
    emit_reveal(
        _face_pt(frame, u0, y1, outer_d), _face_pt(frame, u1, y1, outer_d),
        _face_pt(frame, u1, y1, inner_d), _face_pt(frame, u0, y1, inner_d),
    )

    # 3) 3D projecting sill (drops slightly below y0, extends outward +sill_out)
    sill_d_out = 0.14
    _emit_face_box(
        scene, frame,
        u0 - 0.06, u1 + 0.06, y0 - 0.055, y0 + 0.015,
        -rec * 0.7, sill_d_out,
        frame_mat,
    )

    # 4) 3D outer frame bars (4 sides around aperture, sitting near outer plane)
    fd0, fd1 = -0.045, 0.035
    # Left bar
    _emit_face_box(scene, frame, u0, u0 + fw, y0, y1, fd0, fd1, frame_mat)
    # Right bar
    _emit_face_box(scene, frame, u1 - fw, u1, y0, y1, fd0, fd1, frame_mat)
    # Top bar
    _emit_face_box(scene, frame, u0, u1, y1 - fw, y1, fd0, fd1, frame_mat)
    # Bottom bar
    _emit_face_box(scene, frame, u0, u1, y0, y0 + fw, fd0, fd1, frame_mat)

    # 5) Style-specific mullions / sub-divisions
    inner_u0, inner_u1 = u0 + fw, u1 - fw
    inner_y0, inner_y1 = y0 + fw, y1 - fw
    iw = max(0.05, inner_u1 - inner_u0)
    ih = max(0.05, inner_y1 - inner_y0)
    mw = 0.042

    if style in ("casement_de", "raffstore_burgundy"):
        # Classic German 2-leaf casement window + optional top transom
        u_mid = u_center
        _emit_face_box(scene, frame, u_mid - mw * 0.5, u_mid + mw * 0.5, inner_y0, inner_y1, fd0 + 0.01, fd1 - 0.01, frame_mat)
        if height > 1.55:
            # Transom bar at 78% height
            y_tr = inner_y0 + ih * 0.78
            _emit_face_box(scene, frame, inner_u0, inner_u1, y_tr - mw * 0.5, y_tr + mw * 0.5, fd0 + 0.01, fd1 - 0.01, frame_mat)
    elif style == "ribbon":
        # Horizontal ribbon window: vertical mullions every ~1.3 m + thin center transom
        n_mull = max(2, int(round(iw / 1.35)))
        for k in range(1, n_mull):
            um = inner_u0 + iw * k / n_mull
            _emit_face_box(scene, frame, um - mw * 0.5, um + mw * 0.5, inner_y0, inner_y1, fd0 + 0.01, fd1 - 0.01, frame_mat)
        y_mid = 0.5 * (inner_y0 + inner_y1)
        _emit_face_box(scene, frame, inner_u0, inner_u1, y_mid - mw * 0.5, y_mid + mw * 0.5, fd0 + 0.01, fd1 - 0.01, frame_mat)
    elif style == "curtain_wall":
        # Floor-to-ceiling curtain wall: dense vertical mullions + 2 horizontal transoms
        n_mull = max(2, int(round(iw / 1.10)))
        for k in range(1, n_mull):
            um = inner_u0 + iw * k / n_mull
            _emit_face_box(scene, frame, um - mw * 0.45, um + mw * 0.45, inner_y0, inner_y1, fd0 + 0.01, fd1 - 0.01, frame_mat)
        for frac in (0.34, 0.68):
            yt = inner_y0 + ih * frac
            _emit_face_box(scene, frame, inner_u0, inner_u1, yt - mw * 0.45, yt + mw * 0.45, fd0 + 0.01, fd1 - 0.01, frame_mat)
        # Non-emissive SpandrelPanelDE lower transom for curtain wall style
        _emit_face_quad(
            scene, frame, inner_u0, inner_u1, y0 + fw, y0 + min(0.38, ih * 0.22), -rec + 0.012,
            "SpandrelPanelDE",
        )

    # 6) Raffstore burgundy exterior blind / roller shutter box above window
    if style == "raffstore_burgundy":
        # Burgundy RAL 3005/3004 external blind box + visible horizontal slats over top 22%
        blind_mat = "RedSteelDE"
        # Roll box (Kasten) above lintel
        _emit_face_box(
            scene, frame,
            u0 - 0.04, u1 + 0.04, y1, y1 + 0.22,
            -rec * 0.5, 0.12,
            blind_mat,
        )
        # Partial lowered slats covering upper 20% of pane
        slat_top = inner_y1 - 0.01
        slat_bot = inner_y1 - ih * 0.22
        _emit_face_quad(
            scene, frame, inner_u0, inner_u1, slat_bot, slat_top, fd0 - 0.015,
            blind_mat,
        )

    # 7) Optional French balcony safety railing (full-height balcony door)
    if railing:
        rail_d0, rail_d1 = 0.02, 0.055
        # Two vertical side stiles
        _emit_face_box(scene, frame, u0 + 0.06, u0 + 0.11, y0, y0 + 0.92, rail_d0, rail_d1, "GalvSteelDE")
        _emit_face_box(scene, frame, u1 - 0.11, u1 - 0.06, y0, y0 + 0.92, rail_d0, rail_d1, "GalvSteelDE")
        # Middle bars
        for frac in (0.33, 0.67):
            um = u0 + (u1 - u0) * frac
            _emit_face_box(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.90, rail_d0, rail_d1, "GalvSteelDE")
        # Handrail
        _emit_face_box(scene, frame, u0 + 0.04, u1 - 0.04, y0 + 0.88, y0 + 0.93, rail_d0, rail_d1 + 0.015, "GalvSteelDE")


# ==============================================================================
# BuildingHandle
# ==============================================================================

class BuildingHandle:
    """
    Declarative handle returned by `scene.add_building(...)`.
    Supports chaining `add_window_grid`, `add_balcony_stack`, `add_stairwell_bay`,
    `add_shopfront`.
    """

    def __init__(
        self, scene, name, footprint_xz, floors=3, floor_h=3.0,
        roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, mask=True, collider=True,
    ):
        self.scene = scene
        self.name = name
        self.footprint = _ensure_ccw_xz(footprint_xz)
        self.n_edges = len(self.footprint)
        self.floors = max(1, int(floors))
        self.floor_h = float(floor_h)
        self.roof = str(roof)
        self.roof_mat = str(roof_mat)
        self.wall_mat = str(wall_mat)
        self.plinth_h = float(plinth_h)
        self.plinth_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"

        # Grounding: compute lowest ground under footprint and bury skirt 1.8 m
        cx = float(self.footprint[:, 0].mean())
        cz = float(self.footprint[:, 1].mean())
        # Sample footprint corners + centroid + midpoints
        samp_pts = [(float(p[0]), float(p[1])) for p in self.footprint] + [(cx, cz)]
        for i in range(len(self.footprint)):
            a, b = self.footprint[i], self.footprint[(i + 1) % len(self.footprint)]
            samp_pts.append((0.5 * (float(a[0]) + float(b[0])), 0.5 * (float(a[1]) + float(b[1]))))
        gmin = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
        for px, pz in samp_pts:
            gy = footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8)
            if gy < gmin:
                gmin = gy

        self.ground_y_min = gmin
        self.skirt_depth = 1.8
        self.y_base = gmin - self.skirt_depth
        self.plinth_top_y = gmin + self.plinth_h
        self.eave_y = self.plinth_top_y + self.floors * self.floor_h

        # Build face frames first (needed for roof span/height)
        self.faces = {}
        self.face_aliases = {}
        for i in range(self.n_edges):
            p0 = self.footprint[i]
            p1 = self.footprint[(i + 1) % self.n_edges]
            fr = _face_frame(p0, p1, self.plinth_top_y, self.eave_y)
            edge_names = [str(i), i, ("front", "right", "back", "left")[i] if self.n_edges == 4 else f"edge_{i}"]
            for nm in edge_names:
                self.faces[nm] = fr
            # Cardinal alias based on outward normal
            nx_out, nz_out = fr["nx"], fr["nz"]
            if abs(nz_out) >= abs(nx_out):
                card = "S" if nz_out > 0 else "N"
            else:
                card = "E" if nx_out > 0 else "W"
            self.face_aliases[card] = fr
            self.faces[card] = fr

        self.roof_h = self._compute_roof_height()

        # Feature records per canonical face (keyed by id(frame))
        self._windows = {}
        self._balconies = {}
        self._stairwells = {}
        self._shopfronts = {}
        self._flushed = False

        # Build solid structural shell immediately (plinth, roof, collision, mask)
        self._build_plinth()
        self._build_roof()

        if collider:
            self._register_collision()
        if mask:
            self._register_mask()

    def _resolve_face(self, face):
        fr = self.faces.get(face)
        if fr is None:
            fr = self.face_aliases.get(face)
        if fr is None:
            raise KeyError(f"Unknown building face '{face}'. Available: {list(self.faces.keys())}")
        return fr

    def _compute_roof_height(self):
        # Span perpendicular to longest edge
        if self.n_edges != 4:
            return 1.2 if self.roof == "flat" else 2.6
        # Edges 0 and 2 are opposite; 1 and 3 opposite
        e0_len = self.faces["0"]["L"]
        e1_len = self.faces["1"]["L"]
        short_span = min(e0_len, e1_len)
        if self.roof == "flat":
            return 0.55
        if self.roof == "wave_canopy":
            return 0.95
        if self.roof == "gable":
            return min(3.6, max(1.6, short_span * 0.30))
        if self.roof == "hip":
            return min(3.4, max(1.5, short_span * 0.28))
        return 2.2

    # --------------------------------------------------------------------------
    # Building shell: plinth, collision, mask
    # --------------------------------------------------------------------------

    def _build_plinth(self):
        """Build recessed/extended plinth around footprint from y_base (-1.8m) to plinth_top_y."""
        sc = self.scene
        n = self.n_edges
        # Slight 0.025 m outward reveal on plinth
        out_shift = 0.025
        for i in range(n):
            fr = self.faces[str(i)]
            _emit_face_quad(
                sc, fr, -out_shift, fr["L"] + out_shift,
                self.y_base, self.plinth_top_y, out_shift,
                self.plinth_mat,
            )
        # Plinth top cap lip (coping around base)
        for i in range(n):
            fr = self.faces[str(i)]
            p_a_in = _face_pt(fr, 0.0, self.plinth_top_y, 0.0)
            p_b_in = _face_pt(fr, fr["L"], self.plinth_top_y, 0.0)
            p_a_out = _face_pt(fr, 0.0, self.plinth_top_y, out_shift + 0.01)
            p_b_out = _face_pt(fr, fr["L"], self.plinth_top_y, out_shift + 0.01)
            la = sc.to_local(*p_a_in)
            lb = sc.to_local(*p_b_in)
            lc = sc.to_local(*p_b_out)
            ld = sc.to_local(*p_a_out)
            e1 = (lb[0] - la[0], lb[1] - la[1])
            e2 = (ld[0] - la[0], ld[1] - la[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts = (la, lb, lc, ld)
            else:
                pts = (la, ld, lc, lb)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "granite_de", smooth=False)

    def _register_collision(self):
        # Compute OBB from footprint
        arr = self.footprint
        n = len(arr)
        # Use longest edge as primary axis
        best = None
        for i in range(n):
            dx = float(arr[(i + 1) % n, 0] - arr[i, 0])
            dz = float(arr[(i + 1) % n, 1] - arr[i, 1])
            L = math.hypot(dx, dz)
            if L < 1e-4:
                continue
            ux, uz = dx / L, dz / L
            vx, vz = -uz, ux
            pu = arr[:, 0] * ux + arr[:, 1] * uz
            pv = arr[:, 0] * vx + arr[:, 1] * vz
            u0, u1 = float(pu.min()), float(pu.max())
            v0, v1 = float(pv.min()), float(pv.max())
            lu, lv = u1 - u0, v1 - v0
            area = lu * lv
            if best is None or area < best["area"]:
                uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
                cx = uc * ux + vc * vx
                cz = uc * uz + vc * vz
                if lu >= lv:
                    yaw = math.degrees(math.atan2(uz, ux))
                    best = {"area": area, "cx": cx, "cz": cz, "length": lu, "width": lv, "yaw": yaw}
                else:
                    yaw = math.degrees(math.atan2(vz, vx))
                    best = {"area": area, "cx": cx, "cz": cz, "length": lv, "width": lu, "yaw": yaw}
        if best is not None:
            self.collision = self.scene.register_collision_box(
                box_id=self.name,
                kind="building",
                cx=best["cx"], cz=best["cz"],
                length=best["length"], width=best["width"],
                yaw_deg=best["yaw"],
                base_y=self.ground_y_min,
                height=(self.plinth_h + self.floors * self.floor_h + self.roof_h),
                footprint_xz=self.footprint.tolist(),
            )
        else:
            self.collision = None

    def _register_mask(self):
        xs = self.footprint[:, 0]
        zs = self.footprint[:, 1]
        pad = 0.15
        self.mask = self.scene.register_mask(
            float(xs.min()) - pad, float(xs.max()) + pad,
            float(zs.min()) - pad, float(zs.max()) + pad,
            label=self.name,
        )

    # --------------------------------------------------------------------------
    # Declarative feature registration methods
    # --------------------------------------------------------------------------

    def add_window_grid(
        self, face, floors, bays, style="casement_de",
        recess=0.10, frame_mat="WhiteFrameDE", floor_ids=None,
    ):
        """
        Register a grid of recessed 3D windows on `face`.

        Parameters
        ----------
        face : str or int
            Face identifier: "front"/"back"/"left"/"right", "S"/"N"/"E"/"W", or edge index.
        floors : int or list/slice
            Number of floors (starting from floor index 0) or explicit list of floor indices.
        bays : int
            Number of bays evenly spaced along the face.
        style : str
            "casement_de" | "ribbon" | "raffstore_burgundy" | "curtain_wall"
        recess : float
            Recess depth in meters (default 0.10 m).
        """
        fr = self._resolve_face(face)
        fid = id(fr)
        if isinstance(floors, int):
            f_list = list(range(floors))
        elif isinstance(floors, slice):
            f_list = list(range(floors.start or 0, floors.stop, floors.step or 1))
        else:
            f_list = [int(x) for x in floors]
        if floor_ids is not None:
            f_list = [int(x) for x in floor_ids]
        self._windows.setdefault(fid, []).append({
            "floors": sorted(set(f_list)),
            "bays": max(1, int(bays)),
            "style": str(style),
            "recess": float(recess),
            "frame_mat": str(frame_mat),
        })
        return self

    def add_balcony_stack(
        self, face, bay_indices, floors, depth=1.25,
        style="chamfered_concrete", parapet_h=1.05, flowers="lush",
        frame_mat="WhiteFrameDE",
    ):
        """
        Register structurally collision-safe balcony stacks on `face`.

        Automatically replaces the window slot at every (bay, floor) with a true
        recessed full-height French balcony door + flanking glazing so balconies
        NEVER cover or overlap windows!
        """
        fr = self._resolve_face(face)
        fid = id(fr)
        if isinstance(floors, int):
            f_list = list(range(floors))
        elif isinstance(floors, slice):
            f_list = list(range(floors.start or 0, floors.stop, floors.step or 1))
        else:
            f_list = [int(x) for x in floors]
        if isinstance(bay_indices, int):
            b_list = [bay_indices]
        else:
            b_list = [int(b) for b in bay_indices]
        self._balconies.setdefault(fid, []).append({
            "bays": b_list,
            "floors": sorted(set(f_list)),
            "depth": float(depth),
            "style": str(style),
            "parapet_h": float(parapet_h),
            "flowers": str(flowers),
            "frame_mat": str(frame_mat),
        })
        return self

    def add_stairwell_bay(
        self, face, center_u=None, width=2.8,
        top="semicircular_arch", grid=(3, 9), frame_mat="WhiteFrameDE",
    ):
        """
        Register a real 3D recessed stairwell glass bay spanning from ground to roof.
        `center_u` defaults to face midpoint if None.
        """
        fr = self._resolve_face(face)
        fid = id(fr)
        if center_u is None:
            center_u = fr["L"] * 0.5
        self._stairwells[fid] = {
            "center_u": float(center_u),
            "width": float(width),
            "top": str(top),
            "grid": (max(1, int(grid[0])), max(1, int(grid[1]))),
            "frame_mat": str(frame_mat),
        }
        return self

    def add_shopfront(
        self, face, ground_h=3.4, sign_text=None,
        awning_color=(156, 34, 34), glass_style="reflective_interior",
        frame_mat="DarkMetalFrameDE", margin_ratio=0.06,
    ):
        """
        Register a ground-floor glazed storefront with optional PIL-generated sign fascia
        and awning.
        """
        fr = self._resolve_face(face)
        fid = id(fr)
        sign_key = None
        if sign_text:
            bg = (28, 36, 44) if awning_color is None else (36, 44, 52)
            sign_key = self.scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236))
        self._shopfronts[fid] = {
            "ground_h": float(ground_h),
            "sign_key": sign_key,
            "awning_color": awning_color,
            "glass_style": str(glass_style),
            "frame_mat": str(frame_mat),
            "margin_ratio": float(margin_ratio),
        }
        return self

    # --------------------------------------------------------------------------
    # Roof builder
    # --------------------------------------------------------------------------

    def _build_roof(self):
        sc = self.scene
        eave_y = self.eave_y
        overhang = 0.32
        if self.roof == "flat":
            self._build_flat_roof(eave_y, parapet_h=0.55)
        elif self.roof == "wave_canopy":
            self._build_flat_roof(eave_y, parapet_h=0.35)
            self._build_wave_canopy(eave_y)
        elif self.roof in ("gable", "hip") and self.n_edges == 4:
            self._build_pitched_roof(eave_y, hip=(self.roof == "hip"), overhang=overhang)
        else:
            self._build_flat_roof(eave_y, parapet_h=0.45)

        # Roof cornice band / gutter fascia just under eave on all faces
        for i in range(self.n_edges):
            fr = self.faces[str(i)]
            _emit_face_quad(
                sc, fr, 0.0, fr["L"], eave_y - 0.14, eave_y, 0.07,
                "plinth_dark_de",
            )

    def _build_flat_roof(self, eave_y, parapet_h=0.55):
        sc = self.scene
        n = self.n_edges
        top_y = eave_y + parapet_h
        # Roof deck plane slightly below parapet top
        deck_y = eave_y + 0.16
        inset = 0.28
        # Inner footprint polygon shifted inward along edge normals
        # For clean quad, inset corners by averaging adjacent face normals
        inner_pts = []
        for i in range(n):
            fr = self.faces[str(i)]
            fr_prev = self.faces[str((i - 1) % n)]
            # Inward normal = -outward normal
            # Offset p0 of face i inward along normal and along previous face normal
            px, pz = fr["p0"]
            # Inset along both adjoining face inward normals
            ix = -fr["nx"] * inset - fr_prev["nx"] * inset
            iz = -fr["nz"] * inset - fr_prev["nz"] * inset
            inner_pts.append(sc.to_local(px + ix, deck_y, pz + iz))

        # Outer parapet top & outer parapet faces
        for i in range(n):
            fr = self.faces[str(i)]
            # Parapet outer face
            _emit_face_quad(sc, fr, 0.0, fr["L"], eave_y, top_y, 0.14, self.wall_mat)
            # Coping top strip
            p0_o = _face_pt(fr, 0.0, top_y, 0.14)
            p1_o = _face_pt(fr, fr["L"], top_y, 0.14)
            p0_i = _face_pt(fr, 0.0, top_y, -inset + 0.02)
            p1_i = _face_pt(fr, fr["L"], top_y, -inset + 0.02)
            lo0 = sc.to_local(*p0_o); lo1 = sc.to_local(*p1_o)
            li1 = sc.to_local(*p1_i); li0 = sc.to_local(*p0_i)
            e1 = (lo1[0] - lo0[0], lo1[1] - lo0[1])
            e2 = (li0[0] - lo0[0], li0[1] - lo0[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts = (lo0, lo1, li1, li0)
            else:
                pts = (lo0, li0, li1, lo1)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "granite_de", smooth=False)
            # Parapet inner face
            _emit_face_quad(sc, fr, -inset + 0.02, fr["L"] + inset - 0.02, deck_y, top_y, -inset + 0.02, self.wall_mat)

        # Flat roof deck polygon(s)
        if self.n_edges == 4:
            l0, l1, l2, l3 = inner_pts
            e1 = (l1[0] - l0[0], l1[1] - l0[1])
            e2 = (l3[0] - l0[0], l3[1] - l0[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts = (l0, l1, l2, l3)
            else:
                pts = (l0, l3, l2, l1)
            idxs = [sc.mesh.add_vert(*p) for p in pts]
            uvs = [(p[0] / sc.mesh.uv_meters, p[1] / sc.mesh.uv_meters) for p in pts]
            sc.mesh.add_face(idxs, "concrete_conc", uvs=uvs, smooth=False)
        else:
            # Fan from centroid
            cx = sum(p[0] for p in inner_pts) / n
            cy = sum(p[1] for p in inner_pts) / n
            cz = sum(p[2] for p in inner_pts) / n
            c_idx = sc.mesh.add_vert(cx, cy, cz)
            for i in range(n):
                jn = (i + 1) % n
                sc.mesh.add_face((c_idx, sc.mesh.add_vert(*inner_pts[i]), sc.mesh.add_vert(*inner_pts[jn])), "concrete_conc", smooth=False)

    def _build_wave_canopy(self, eave_y):
        """Add architectural curved wave canopy / parapet on front face (edge 0)."""
        sc = self.scene
        fr = self.faces["0"]
        L = fr["L"]
        n_seg = 16
        over = 1.35
        h_amp = 0.55
        y0 = eave_y + 0.15
        thick = 0.16
        # Cantilever wave canopy slabs along front face
        for i in range(n_seg):
            u_a = L * i / n_seg
            u_b = L * (i + 1) / n_seg
            t_a = (i + 0.5) / n_seg * math.pi * 3.0
            t_b = (i + 1.5) / n_seg * math.pi * 3.0
            ya = y0 + h_amp * (0.5 + 0.5 * math.sin(t_a))
            yb = y0 + h_amp * (0.5 + 0.5 * math.sin(t_b))
            pa_t = sc.to_local(*_face_pt(fr, u_a, ya + thick * 0.5, 0.05))
            pb_t = sc.to_local(*_face_pt(fr, u_b, yb + thick * 0.5, 0.05))
            pc_t = sc.to_local(*_face_pt(fr, u_b, yb + thick * 0.5, over))
            pd_t = sc.to_local(*_face_pt(fr, u_a, ya + thick * 0.5, over))
            # Top face (upward)
            e1 = (pb_t[0] - pa_t[0], pb_t[1] - pa_t[1])
            e2 = (pd_t[0] - pa_t[0], pd_t[1] - pa_t[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts = (pa_t, pb_t, pc_t, pd_t)
            else:
                pts = (pa_t, pd_t, pc_t, pb_t)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "roof_metal_de", smooth=True)
            # Bottom face
            pa_b = sc.to_local(*_face_pt(fr, u_a, ya - thick * 0.5, 0.05))
            pb_b = sc.to_local(*_face_pt(fr, u_b, yb - thick * 0.5, 0.05))
            pc_b = sc.to_local(*_face_pt(fr, u_b, yb - thick * 0.5, over))
            pd_b = sc.to_local(*_face_pt(fr, u_a, ya - thick * 0.5, over))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (pa_b, pd_b, pc_b, pb_b)], "roof_metal_de", smooth=True)
            # Front lip face
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (pd_b, pc_b, pc_t, pd_t)], "roof_metal_de", smooth=False)
        # Canopy support columns (2 slender steel posts)
        for frac in (0.14, 0.86):
            uw = L * frac
            p_bot_w = _face_pt(fr, uw, self.plinth_top_y, over - 0.18)
            p_top_w = _face_pt(fr, uw, y0 + 0.15, over - 0.18)
            lb = sc.to_local(*p_bot_w)
            lt = sc.to_local(*p_top_w)
            sc.mesh.add_cylinder_world(lb[0], lb[1], lb[2], lt[2], 0.075, "GalvSteelDE", segs=10)

    def _build_pitched_roof(self, eave_y, hip=False, overhang=0.32):
        sc = self.scene
        # Footprint edges 0..3 in world XZ
        # Expand roof eaves outward by overhang
        pts_w = []
        n = 4
        for i in range(n):
            fr = self.faces[str(i)]
            fr_prev = self.faces[str((i - 1) % n)]
            px, pz = fr["p0"]
            ox = fr["nx"] * overhang + fr_prev["nx"] * overhang
            oz = fr["nz"] * overhang + fr_prev["nz"] * overhang
            pts_w.append((px + ox, pz + oz))

        # Determine long and short edges
        L0 = self.faces["0"]["L"]
        L2 = self.faces["2"]["L"]
        L1 = self.faces["1"]["L"]
        L3 = self.faces["3"]["L"]
        # Eave overhang slightly below eave_y
        y_e = eave_y - 0.08
        y_r = eave_y + self.roof_h

        if not hip:
            # Gable roof: ridge runs parallel to longer pair (edges 0/2 or 1/3)
            if L0 >= L1:
                # Ridge along face 0 direction (parallel to edge 0)
                m01 = (0.5 * (pts_w[0][0] + pts_w[1][0]), 0.5 * (pts_w[0][1] + pts_w[1][1]))
                m23 = (0.5 * (pts_w[2][0] + pts_w[3][0]), 0.5 * (pts_w[2][1] + pts_w[3][1]))
                r0 = (m01[0], m01[1])
                r1 = (m23[0], m23[1])
                # Gable end positions are actually the wall edge midpoints shifted?
                # For rectangle aligned with edge 0: ridge endpoints lie mid-way between edge 3 and edge 1
                # Better: compute from footprint corners projected
                # Ridge runs along u of face 0, centered between face 0 and face 2
                fr0 = self.faces["0"]
                p_center_x = 0.25 * sum(p[0] for p in pts_w)
                p_center_z = 0.25 * sum(p[1] for p in pts_w)
                # Use footprint edge 1 mid and edge 3 mid for ends
                m1_in = (0.5 * (self.footprint[1, 0] + self.footprint[2, 0]), 0.5 * (self.footprint[1, 1] + self.footprint[2, 1]))
                m3_in = (0.5 * (self.footprint[3, 0] + self.footprint[0, 0]), 0.5 * (self.footprint[3, 1] + self.footprint[0, 1]))
                # Extend ridge ends slightly over gable walls
                r0 = (m3_in[0] - fr0["ux"] * 0.05, m3_in[1] - fr0["uz"] * 0.05)
                r1 = (m1_in[0] + fr0["ux"] * 0.05, m1_in[1] + fr0["uz"] * 0.05)
                # Build two roof slopes (edge 0/1 side and edge 2/3 side)
                # Slope A: pts_w[0] -> pts_w[1] -> r1 -> r0
                # Slope B: pts_w[2] -> pts_w[3] -> r0 -> r1
                def emit_roof_quad(w_pts, mat):
                    locs = [sc.to_local(px, py, pz) for px, py, pz in w_pts]
                    # Ensure upward normal
                    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
                    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
                    nz = e1[0] * e2[1] - e1[1] * e2[0]
                    if nz < 0.0:
                        locs = [locs[0], locs[3], locs[2], locs[1]]
                    w_u = math.hypot(w_pts[1][0] - w_pts[0][0], w_pts[1][1] - w_pts[0][1]) / sc.mesh.uv_meters
                    w_v = math.sqrt((w_pts[3][0] - w_pts[0][0]) ** 2 + (w_pts[3][1] - w_pts[0][1]) ** 2 + (w_pts[3][2] - w_pts[0][2]) ** 2) / sc.mesh.uv_meters
                    idxs = [sc.mesh.add_vert(*p) for p in locs]
                    sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], smooth=False)

                emit_roof_quad([(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]),
                                (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])], self.roof_mat)
                emit_roof_quad([(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]),
                                (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])], self.roof_mat)

                # Gable triangles on faces 1 and 3 (walls up to ridge)
                # Face 1 goes from corner 1 to corner 2; outward normal faces +edge1
                fr1 = self.faces["1"]
                fr3 = self.faces["3"]
                # Base of gable triangle: wall top at eave_y across face 1 length
                for fr_g in (fr1, fr3):
                    p_l = _face_pt(fr_g, 0.0, eave_y, 0.0)
                    p_r = _face_pt(fr_g, fr_g["L"], eave_y, 0.0)
                    p_m = _face_pt(fr_g, fr_g["L"] * 0.5, y_r, 0.0)
                    ll = sc.to_local(*p_l); lr = sc.to_local(*p_r); lm = sc.to_local(*p_m)
                    onx, ony = fr_g["nx"], -fr_g["nz"]
                    e1 = (lr[0] - ll[0], lr[1] - ll[1], lr[2] - ll[2])
                    e2 = (lm[0] - ll[0], lm[1] - ll[1], lm[2] - ll[2])
                    nx = e1[1] * e2[2] - e1[2] * e2[1]
                    ny = e1[2] * e2[0] - e1[0] * e2[2]
                    uv_m = float(sc.mesh.uv_meters)
                    u_r = fr_g["L"] / uv_m
                    u_m = 0.5 * u_r
                    v_m = (y_r - eave_y) / uv_m
                    if nx * onx + ny * ony >= 0.0:
                        pts = (ll, lr, lm)
                        uvs = [(0.0, 0.0), (u_r, 0.0), (u_m, v_m)]
                    else:
                        pts = (ll, lm, lr)
                        uvs = [(0.0, 0.0), (u_m, v_m), (u_r, 0.0)]
                    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], self.wall_mat,
                                     uvs=uvs, smooth=False)

                # Roof fascia / bargeboards + ridge trim
                for fr_f in (self.faces["0"], self.faces["2"]):
                    p0 = _face_pt(fr_f, 0.0, y_e, overhang + 0.02)
                    p1 = _face_pt(fr_f, fr_f["L"], y_e, overhang + 0.02)
                    # Use _emit_face_box for clean eave fascia
                    _emit_face_box(sc, fr_f, 0.0, fr_f["L"], y_e - 0.10, y_e + 0.05, overhang - 0.06, overhang + 0.04, "plinth_dark_de")
            else:
                # Ridge parallel to edge 1/3 (swap roles)
                fr1 = self.faces["1"]
                m0 = (0.5 * (self.footprint[0, 0] + self.footprint[1, 0]), 0.5 * (self.footprint[0, 1] + self.footprint[1, 1]))
                m2 = (0.5 * (self.footprint[2, 0] + self.footprint[3, 0]), 0.5 * (self.footprint[2, 1] + self.footprint[3, 1]))
                r0 = (m0[0], m0[1])
                r1 = (m2[0], m2[1])
                # Face 1 base is pts_w[1]->pts_w[2]? Wait pts_w[i] is corner i.
                # Corner 0 -> 1 is edge 0; corner 1 -> 2 is edge 1.
                def emit_roof_quad(w_pts):
                    locs = [sc.to_local(px, py, pz) for px, py, pz in w_pts]
                    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
                    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1])
                    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                        locs = [locs[0], locs[3], locs[2], locs[1]]
                    w_u = math.hypot(w_pts[1][0] - w_pts[0][0], w_pts[1][1] - w_pts[0][1]) / sc.mesh.uv_meters
                    w_v = math.sqrt((w_pts[3][0] - w_pts[0][0]) ** 2 + (w_pts[3][1] - w_pts[0][1]) ** 2 + (w_pts[3][2] - w_pts[0][2]) ** 2) / sc.mesh.uv_meters
                    idxs = [sc.mesh.add_vert(*p) for p in locs]
                    sc.mesh.add_face(idxs, self.roof_mat, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], smooth=False)

                emit_roof_quad([(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]),
                                (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])])
                emit_roof_quad([(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]),
                                (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])])
                for fr_g in (self.faces["0"], self.faces["2"]):
                    p_l = _face_pt(fr_g, 0.0, eave_y, 0.0)
                    p_r = _face_pt(fr_g, fr_g["L"], eave_y, 0.0)
                    p_m = _face_pt(fr_g, fr_g["L"] * 0.5, y_r, 0.0)
                    ll = sc.to_local(*p_l); lr = sc.to_local(*p_r); lm = sc.to_local(*p_m)
                    onx, ony = fr_g["nx"], -fr_g["nz"]
                    e1 = (lr[0] - ll[0], lr[1] - ll[1], lr[2] - ll[2])
                    e2 = (lm[0] - ll[0], lm[1] - ll[1], lm[2] - ll[2])
                    nx = e1[1] * e2[2] - e1[2] * e2[1]
                    ny = e1[2] * e2[0] - e1[0] * e2[2]
                    uv_m = float(sc.mesh.uv_meters)
                    u_r = fr_g["L"] / uv_m
                    u_m = 0.5 * u_r
                    v_m = (y_r - eave_y) / uv_m
                    if nx * onx + ny * ony >= 0.0:
                        pts = (ll, lr, lm)
                        uvs = [(0.0, 0.0), (u_r, 0.0), (u_m, v_m)]
                    else:
                        pts = (ll, lm, lr)
                        uvs = [(0.0, 0.0), (u_m, v_m), (u_r, 0.0)]
                    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], self.wall_mat,
                                     uvs=uvs, smooth=False)
                for fr_f in (self.faces["1"], self.faces["3"]):
                    _emit_face_box(sc, fr_f, 0.0, fr_f["L"], y_e - 0.10, y_e + 0.05, overhang - 0.06, overhang + 0.04, "plinth_dark_de")
        else:
            # Hip roof: 4 triangular/trapezoidal slopes meeting at center ridge (or apex)
            cx = 0.25 * sum(p[0] for p in pts_w)
            cz = 0.25 * sum(p[1] for p in pts_w)
            ridge_frac = 0.22 if L0 >= L1 else 0.0
            fr0 = self.faces["0"]
            half_r = max(0.0, (max(L0, L1) * 0.5 - min(L0, L1) * 0.5 + 0.4))
            if L0 >= L1:
                r0 = (cx - fr0["ux"] * half_r, cz - fr0["uz"] * half_r)
                r1 = (cx + fr0["ux"] * half_r, cz + fr0["uz"] * half_r)
            else:
                fr1 = self.faces["1"]
                r0 = (cx - fr1["ux"] * half_r, cz - fr1["uz"] * half_r)
                r1 = (cx + fr1["ux"] * half_r, cz + fr1["uz"] * half_r)

            def emit_hip_quad(w_pts):
                locs = [sc.to_local(px, py, pz) for px, py, pz in w_pts]
                e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
                e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1])
                if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                    locs = [locs[0], locs[3], locs[2], locs[1]]
                idxs = [sc.mesh.add_vert(*p) for p in locs]
                sc.mesh.add_face(idxs, self.roof_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

            # Triangle / trapezoid slopes based on aspect
            if L0 >= L1:
                emit_hip_quad([(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])])
                emit_hip_quad([(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])])
                # End triangles (degenerate quad -> triangle)
                for w_a, w_b, r_pt in ((pts_w[1], pts_w[2], r1), (pts_w[3], pts_w[0], r0)):
                    locs = [sc.to_local(w_a[0], y_e, w_a[1]), sc.to_local(w_b[0], y_e, w_b[1]), sc.to_local(r_pt[0], y_r, r_pt[1])]
                    uv_m = float(sc.mesh.uv_meters)
                    span_u = math.hypot(w_b[0] - w_a[0], w_b[1] - w_a[1]) / uv_m
                    v_m = (y_r - y_e) / uv_m
                    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], self.roof_mat,
                                     uvs=[(0.0, 0.0), (span_u, 0.0), (0.5 * span_u, v_m)], smooth=False)
            else:
                # Pyramid / hip along edge 1
                apex = (cx, y_r, cz)
                emit_hip_quad([(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])])
                emit_hip_quad([(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])])
                for w_a, w_b, r_pt in ((pts_w[1], pts_w[2], r1), (pts_w[3], pts_w[0], r0)):
                    locs = [sc.to_local(w_a[0], y_e, w_a[1]), sc.to_local(w_b[0], y_e, w_b[1]), sc.to_local(r_pt[0], y_r, r_pt[1])]
                    uv_m = float(sc.mesh.uv_meters)
                    span_u = math.hypot(w_b[0] - w_a[0], w_b[1] - w_a[1]) / uv_m
                    v_m = (y_r - y_e) / uv_m
                    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], self.roof_mat,
                                     uvs=[(0.0, 0.0), (span_u, 0.0), (0.5 * span_u, v_m)], smooth=False)

        # Simple gutter/downspout on corners for pitched roofs
        for idx in (0, 2):
            fr_d = self.faces[str(idx)]
            _emit_face_box(sc, fr_d, 0.06, 0.16, self.plinth_top_y - 0.05, eave_y, 0.04, 0.13, "GalvSteelDE")

    # --------------------------------------------------------------------------
    # Facade builder (called lazily once all features are registered)
    # --------------------------------------------------------------------------

    def flush_faces(self):
        """Build all 4 facade walls incorporating windows, balconies, stairwells, shopfronts."""
        if self._flushed:
            return
        self._flushed = True
        sc = self.scene
        for i in range(self.n_edges):
            fr = self.faces[str(i)]
            fid = id(fr)
            self._build_single_face(fr, fid)

    def _build_single_face(self, fr, fid):
        sc = self.scene
        L = fr["L"]
        y_bot = self.plinth_top_y
        y_top = self.eave_y
        stairs = self._stairwells.get(fid)
        shop = self._shopfronts.get(fid)
        balcs = self._balconies.get(fid, [])
        wins = self._windows.get(fid, [])

        # Determine stairwell horizontal span (cuts wall completely top-to-bottom if present)
        stair_u0 = L + 10.0
        stair_u1 = -10.0
        stair_h = y_top - y_bot
        if stairs is not None:
            sw = float(stairs["width"])
            cu = float(stairs["center_u"])
            stair_u0 = max(0.25, cu - sw * 0.5)
            stair_u1 = min(L - 0.25, cu + sw * 0.5)
            stair_h = y_top - y_bot

        # Ground floor height override for shopfront
        ground_h = float(shop["ground_h"]) if shop else (self.floor_h * 0.82)
        shop_top_y = y_bot + ground_h if shop else y_bot

        # Build wall panels + openings per floor band
        # Collect window slots by floor: list of (u0, u1, y0, y1, win_cfg) and balcony slots
        # First determine for each bay (0..max_bays) x floor which feature occupies it.
        # We use a unified grid where bay boundaries exclude stairwell strip.

        # Helper: emit wall base strip outside stairwell
        def emit_wall_band(u0, u1, ya, yb, mat=None):
            if u1 - u0 > 1e-3 and yb - ya > 1e-3:
                _emit_face_quad(sc, fr, u0, u1, ya, yb, 0.0, mat or self.wall_mat)

        # Build per-floor window/balcony apertures and surrounding wall quads cleanly:
        # We compute per-bay span: full face split into `bays` bays (clamped outside stairwell).
        max_bays = 1
        for w in wins:
            max_bays = max(max_bays, w["bays"])
        for b in balcs:
            max_bays = max(max_bays, (max(b["bays"]) + 1) if b["bays"] else 1)

        if max_bays > 1 or wins or balcs:
            bay_w = L / float(max_bays)
        else:
            bay_w = L

        # Map (bay_idx, floor_idx) -> ("balcony" | ("window", cfg) | None)
        slot_map = {}

        # 1) Windows first
        for w in wins:
            nb = w["bays"]
            w_bay_w = L / float(nb)
            for fl in w["floors"]:
                for b in range(nb):
                    u_c = (b + 0.5) * w_bay_w
                    # Suppress inside stairwell or shopfront zone
                    if stairs is not None and (stair_u0 - w_bay_w * 0.3) <= u_c <= (stair_u1 + w_bay_w * 0.3):
                        continue
                    if shop is not None and fl == 0:
                        continue
                    slot_map[(b, fl)] = ("window", w)

        # 2) Balconies override windows at exact (bay, floor) -> structurally collision-safe!
        balcony_slabs = []
        for bc in balcs:
            for fl in bc["floors"]:
                for b in bc["bays"]:
                    slot_map[(b, fl)] = ("balcony", bc)

        # Now emit wall surface + openings for each floor band
        n_bays_total = max([max_bays] + [len(x["bays"]) for x in balcs] + [w["bays"] for w in wins] + [1])
        # To handle different bay counts cleanly, compute per (b_max, fl): if multiple bay layouts exist,
        # take the finest grid bay indices for wall subdivision but place openings per slot_map.
        # Simpler & exact: collect all opening rectangles (u0, u1, y0, y1, kind) then tile wall around them!
        openings = []  # list of (u0, u1, y0, y1, meta)

        # Windows openings:
        win_sills_h = 0.88
        win_h_std = min(1.50, self.floor_h - 1.15)
        # Pre-compute window bay layout per bay count
        win_rects_done = set()
        for (b, fl), (kind, cfg) in slot_map.items():
            # floor vertical bounds
            if kind == "window":
                nb = cfg["bays"]
                bw = L / float(nb)
                uc = (b + 0.5) * bw
                ww = min(bw * 0.56, 1.55)
                if cfg["style"] == "ribbon":
                    ww = bw * 0.88
                elif cfg["style"] == "curtain_wall":
                    ww = bw * 0.86
                elif cfg["style"] == "raffstore_burgundy":
                    ww = min(bw * 0.56, 1.50)
                fl_y0 = y_bot + fl * self.floor_h
                if cfg["style"] == "curtain_wall":
                    wh = self.floor_h - 0.35
                    wy0 = fl_y0 + 0.18
                elif cfg["style"] == "ribbon":
                    wh = min(1.15, self.floor_h - 1.3)
                    wy0 = fl_y0 + (self.floor_h - wh) * 0.52
                else:
                    wh = win_h_std
                    wy0 = fl_y0 + win_sills_h
                if wy0 + wh > y_top - 0.30:
                    wy0 = max(fl_y0 + 0.2, y_top - 0.30 - wh)
                if stairs is not None and (uc - ww * 0.5) < stair_u1 and (uc + ww * 0.5) > stair_u0:
                    continue
                openings.append((uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh, ("window", cfg, uc, wy0, ww, wh)))
            elif kind == "balcony":
                # Collision-safe replacement: full-height French balcony door + flanking glazing!
                # Use the bay grid of max_bays if possible, else compute bay from cfg? Use overall n_bays_total.
                bw = L / float(n_bays_total)
                uc = (b + 0.5) * bw
                ww = min(bw * 0.66, 1.85)
                fl_y0 = y_bot + fl * self.floor_h
                # Full-height door starting right above floor slab (0.06m) to 2.30m (or floor_h - 0.42)
                dh = min(2.32, self.floor_h - 0.38)
                dy0 = fl_y0 + 0.08
                if fl == 0:
                    # Ground floor balcony door also steps up slightly above plinth
                    dy0 = y_bot + 0.12
                openings.append((uc - ww * 0.5, uc + ww * 0.5, dy0, dy0 + dh, ("balcony", cfg, uc, dy0, ww, dh)))

        # Shopfront opening on ground floor
        if shop is not None:
            m_u = L * float(shop["margin_ratio"])
            s_u0 = max(0.25, m_u)
            s_u1 = min(L - 0.25, L - m_u)
            # Avoid stairwell if on same face
            if stairs is not None:
                # Keep shopfront outside stairwell span
                if (s_u0 + s_u1) * 0.5 < stairs["center_u"]:
                    s_u1 = min(s_u1, stair_u0 - 0.15)
                else:
                    s_u0 = max(s_u0, stair_u1 + 0.15)
            if s_u1 - s_u0 > 1.2:
                openings.append((s_u0, s_u1, y_bot + 0.05, y_bot + ground_h - 0.55, ("shop", shop, s_u0, s_u1, y_bot + 0.05, ground_h - 0.60)))

        # Now build wall surface around all openings (rectangular decomposition in wall face plane u x y)
        # Build a sorted set of u cuts and y cuts covering wall minus openings?
        # For clean topology & robust results, decompose wall into horizontal strips:
        # Use all opening u-intervals to partition u into non-overlapping vertical columns where active y-spans are constant!
        u_edges_set = {0.0, L}
        if stairs is not None:
            u_edges_set.add(stair_u0)
            u_edges_set.add(stair_u1)
        for (u0, u1, y0, y1, _meta) in openings:
            u_edges_set.add(max(0.0, min(L, u0)))
            u_edges_set.add(max(0.0, min(L, u1)))
        u_edges = sorted(u_edges_set)
        # Remove near-duplicates
        u_clean = [u_edges[0]]
        for ue in u_edges[1:]:
            if ue - u_clean[-1] > 0.03:
                u_clean.append(ue)
        if L - u_clean[-1] > 0.03:
            u_clean.append(L)
        else:
            u_clean[-1] = L

        for ui in range(len(u_clean) - 1):
            ua, ub = u_clean[ui], u_clean[ui + 1]
            u_mid = 0.5 * (ua + ub)
            # Skip column if inside stairwell strip
            if stairs is not None and stair_u0 <= u_mid <= stair_u1:
                continue
            # Find openings overlapping this column
            col_open = []
            for (o_u0, o_u1, oy0, oy1, meta) in openings:
                if o_u1 > ua + 0.01 and o_u0 < ub - 0.01:
                    col_open.append((oy0, oy1))
            col_open.sort()
            # Merge overlapping y spans
            merged = []
            for ya, yb in col_open:
                if not merged or ya > merged[-1][1] + 0.01:
                    merged.append([ya, yb])
                else:
                    merged[-1][1] = max(merged[-1][1], yb)
            # Emit solid wall segments in gaps between merged openings
            cur_y = y_bot
            for ya, yb in merged:
                if ya > cur_y + 0.005:
                    emit_wall_band(ua, ub, cur_y, ya)
                cur_y = max(cur_y, yb)
            if y_top > cur_y + 0.005:
                emit_wall_band(ua, ub, cur_y, y_top)

        # Now build every opening geometry!
        # 1) Windows
        for (u0, u1, y0, y1, meta) in openings:
            kind = meta[0]
            if kind == "window":
                _, cfg, uc, wy0, ww, wh = meta
                _emit_window_recessed(
                    sc, fr, uc, wy0, ww, wh,
                    recess=cfg["recess"],
                    style=cfg["style"],
                    frame_mat=cfg["frame_mat"],
                    wall_mat=self.wall_mat,
                )
            elif kind == "balcony":
                _, cfg, uc, dy0, ww, dh = meta
                self._emit_balcony_door_and_slab(fr, uc, dy0, ww, dh, cfg)
            elif kind == "shop":
                _, shop_cfg, su0, su1, sy0, sh = meta
                self._emit_shopfront_opening(fr, su0, su1, sy0, sh, shop_cfg)

        # 2) Stairwell bay (cuts full height from ground to roof)
        if stairs is not None:
            self._emit_stairwell_bay(fr, stairs)

    # --------------------------------------------------------------------------
    # Proud visible German entry portal / Haustuer (MAP-03)
    # --------------------------------------------------------------------------

    def add_entry_door(
        self, face, center_u=None, width=1.05, height=2.22,
        frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True,
    ):
        """Add a proud, visible 3D German Haustuer portal on `face` (MAP-03)."""
        _emit_face_entry_portal(
            self.scene, self, face, center_u=center_u, width=width, height=height,
            frame_mat=frame_mat, door_mat=door_mat, with_canopy=with_canopy,
        )
        return self

    # --------------------------------------------------------------------------
    # Balcony builder (collision-safe French balcony door + slab + railing + flowers)
    # --------------------------------------------------------------------------

    def _emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
        sc = self.scene
        rec = 0.11
        fmat = cfg["frame_mat"]
        # 1) Full-height recessed French balcony door + flanking narrow glazing panes
        # Door width ~ 0.92 m centered at uc; flanking glazing panes on left/right inside ww
        door_w = min(0.92, ww * 0.58)
        door_u0 = uc - door_w * 0.5
        door_u1 = uc + door_w * 0.5

        _emit_window_recessed(
            sc, fr, uc, dy0, door_w, dh,
            recess=rec, style="casement_de", frame_mat=fmat, railing=False, wall_mat=self.wall_mat,
        )
        # Flanking glazing on both sides if ww sufficiently wide
        flank_w = (ww - door_w) * 0.5 - 0.06
        if flank_w > 0.16:
            uc_l = uc - door_w * 0.5 - 0.06 - flank_w * 0.5
            uc_r = uc + door_w * 0.5 + 0.06 + flank_w * 0.5
            _emit_window_recessed(
                sc, fr, uc_l, dy0, flank_w, dh,
                recess=rec, style="casement_de", frame_mat=fmat, railing=False, wall_mat=self.wall_mat,
            )
            _emit_window_recessed(
                sc, fr, uc_r, dy0, flank_w, dh,
                recess=rec, style="casement_de", frame_mat=fmat, railing=False, wall_mat=self.wall_mat,
            )

        # 2) Balcony slab projecting `depth` outward from wall face
        depth = float(cfg["depth"])
        slab_w = ww + 0.55
        slab_u0 = max(0.05, uc - slab_w * 0.5)
        slab_u1 = min(fr["L"] - 0.05, uc + slab_w * 0.5)
        floor_level_y = dy0 - 0.06
        slab_thick = 0.16
        slab_d0 = -0.05
        slab_d1 = depth

        slab_mat = "concrete_conc" if "concrete" in cfg["style"] else "plinth_dark_de"
        _emit_face_box(
            sc, fr,
            slab_u0, slab_u1, floor_level_y - slab_thick, floor_level_y,
            slab_d0, slab_d1, slab_mat,
        )
        # Chamfered corbels under slab if chamfered_concrete style
        if cfg["style"] == "chamfered_concrete":
            corb_w = 0.28
            corb_h = 0.34
            for cu in (slab_u0 + 0.14, slab_u1 - 0.14):
                # Tapered/corbel concrete bracket
                _emit_face_box(
                    sc, fr,
                    cu - corb_w * 0.5, cu + corb_w * 0.5,
                    floor_level_y - slab_thick - corb_h, floor_level_y - slab_thick,
                    0.0, min(0.75, depth * 0.65),
                    slab_mat,
                )

        # 3) Parapet / railing
        ph = float(cfg["parapet_h"])
        y_rail_bot = floor_level_y
        y_rail_top = floor_level_y + ph
        if cfg["style"] == "chamfered_concrete":
            # Solid chamfered concrete parapet walls on 3 sides (left, right, outer)
            pw_t = 0.14
            # Outer parapet
            _emit_face_box(sc, fr, slab_u0, slab_u1, y_rail_bot, y_rail_top, slab_d1 - pw_t, slab_d1, slab_mat)
            # Top coping rail
            _emit_face_box(sc, fr, slab_u0 - 0.02, slab_u1 + 0.02, y_rail_top, y_rail_top + 0.05, slab_d1 - pw_t - 0.03, slab_d1 + 0.03, "granite_de")
            # Left & right side parapets
            _emit_face_box(sc, fr, slab_u0, slab_u0 + pw_t, y_rail_bot, y_rail_top, slab_d0, slab_d1, slab_mat)
            _emit_face_box(sc, fr, slab_u1 - pw_t, slab_u1, y_rail_bot, y_rail_top, slab_d0, slab_d1, slab_mat)
        else:
            # Metal railing (GalvSteelDE): vertical bars + top & mid horizontal rails
            rmat = "GalvSteelDE"
            rail_t = 0.035
            # Top & mid horizontal rails along outer edge
            _emit_face_box(sc, fr, slab_u0, slab_u1, y_rail_top - 0.04, y_rail_top, slab_d1 - 0.04, slab_d1, rmat)
            _emit_face_box(sc, fr, slab_u0, slab_u1, y_rail_bot + 0.12, y_rail_bot + 0.16, slab_d1 - 0.03, slab_d1 - 0.005, rmat)
            # Vertical balusters along outer edge
            n_bars = max(4, int((slab_u1 - slab_u0) / 0.16))
            for k in range(n_bars + 1):
                ub = slab_u0 + (slab_u1 - slab_u0) * k / n_bars
                _emit_face_box(sc, fr, ub - 0.016, ub + 0.016, y_rail_bot, y_rail_top, slab_d1 - 0.03, slab_d1 - 0.005, rmat)
            # Side railings (left/right)
            for su in (slab_u0, slab_u1 - 0.03):
                _emit_face_box(sc, fr, su, su + 0.03, y_rail_top - 0.04, y_rail_top, 0.0, slab_d1, rmat)
                for frac in (0.33, 0.67):
                    dd = slab_d1 * frac
                    _emit_face_box(sc, fr, su + 0.005, su + 0.025, y_rail_bot, y_rail_top, dd - 0.015, dd + 0.015, rmat)

        # 4) Lush flower boxes / planter foliage on outer parapet
        if cfg["flowers"] in ("lush", "normal", "planters"):
            planter_len = (slab_u1 - slab_u0) * 0.72
            p0 = uc - planter_len * 0.5
            p1 = uc + planter_len * 0.5
            # Planter trough
            _emit_face_box(
                sc, fr, p0, p1, y_rail_top - 0.14, y_rail_top + 0.06,
                slab_d1 - 0.26, slab_d1 - 0.04, "plinth_dark_de",
            )
            # Organic botanical leaf cards rising out of planter box
            rng = random.Random(int(abs(uc * 713 + floor_level_y * 97)) % 100000)
            n_cards = max(4, int(planter_len / 0.38)) if cfg["flowers"] == "lush" else max(2, int(planter_len / 0.55))
            for k in range(n_cards):
                uf = p0 + 0.12 + (planter_len - 0.24) * k / max(1, n_cards - 1)
                d_off = slab_d1 - 0.15 + rng.uniform(-0.05, 0.05)
                y_c = y_rail_top + rng.uniform(0.10, 0.24)
                yaw = rng.uniform(0, math.tau)
                tilt = rng.uniform(-0.35, 0.35)
                u_vec = (math.cos(yaw), math.sin(yaw), tilt)
                v_vec = (-math.sin(yaw) * 0.6, math.cos(yaw) * 0.6, 0.95)
                c_loc = sc.to_local(*_face_pt(fr, uf, y_c, d_off))
                sc.add_foliage_card(c_loc, u_vec, v_vec, 0.24, 0.22, mat_name="BotanicalLeafMaskDE")

    # --------------------------------------------------------------------------
    # Stairwell glass bay (real 3D recessed arched/flat/gable bay)
    # --------------------------------------------------------------------------

    def _emit_stairwell_bay(self, fr, cfg):
        sc = self.scene
        u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
        u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
        w = u1 - u0
        uc = 0.5 * (u0 + u1)
        y0 = self.plinth_top_y
        y1 = self.eave_y
        top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.50
        fmat = cfg["frame_mat"]
        cols, rows = cfg["grid"]
        rec = 0.14  # deep stairwell recess

        # Glass backdrop recessed by 0.14m (THA7WindowAtlasDE)
        _emit_face_quad(sc, fr, u0 + 0.05, u1 - 0.05, y0 + 0.08, y1 - 0.05, -rec, "THA7WindowAtlasDE")

        # Visible interior stairwell landings behind the glazing (dark concrete slabs)
        for fl in range(self.floors + 1):
            ly = y0 + fl * self.floor_h
            if ly < y1 - 0.2:
                _emit_face_quad(sc, fr, u0 + 0.12, u1 - 0.12, ly + 0.08, ly + 0.24, -rec + 0.025, "plinth_dark_de")

        # Deep 3D side reveals & lintel of stairwell bay
        # Side jambs
        for su in (u0, u1):
            p_a = _face_pt(fr, su, y0, 0.02)
            p_b = _face_pt(fr, su, y1, 0.02)
            p_c = _face_pt(fr, su, y1, -rec)
            p_d = _face_pt(fr, su, y0, -rec)
            la, lb, lc, ld = [sc.to_local(*p) for p in (p_a, p_b, p_c, p_d)]
            c_loc = sc.to_local(*_face_pt(fr, uc, 0.5 * (y0 + y1), -rec * 0.5))
            cx = (la[0] + lb[0] + lc[0] + ld[0]) * 0.25
            cy = (la[1] + lb[1] + lc[1] + ld[1]) * 0.25
            cz = (la[2] + lb[2] + lc[2] + ld[2]) * 0.25
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nx * (c_loc[0] - cx) + ny * (c_loc[1] - cy) + nz * (c_loc[2] - cz) >= 0.0:
                pts = (la, lb, lc, ld)
            else:
                pts = (la, ld, lc, lb)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], self.wall_mat, smooth=False)

        # Header (top trim & ceiling reveal)
        _emit_face_quad(sc, fr, u0, u1, y1 - 0.12, y1, 0.06, fmat)
        _emit_face_box(sc, fr, u0, u1, y1 - 0.12, y1 + 0.08, -rec, 0.08, fmat)

        # Vertical mullions & horizontal transoms (real 3D white/stucco/aluminum frame)
        mw = 0.08
        for c in range(1, cols):
            um = u0 + w * c / cols
            _emit_face_box(sc, fr, um - mw * 0.5, um + mw * 0.5, y0, y1, -rec * 0.7, 0.04, fmat)
        for r in range(1, rows + 1):
            yr = y0 + (y1 - y0) * r / (rows + 1)
            _emit_face_box(sc, fr, u0, u1, yr - mw * 0.42, yr + mw * 0.42, -rec * 0.7, 0.04, fmat)
        # Outer side frame posts
        _emit_face_box(sc, fr, u0, u0 + mw, y0, y1, -rec * 0.6, 0.06, fmat)
        _emit_face_box(sc, fr, u1 - mw, u1, y0, y1, -rec * 0.6, 0.06, fmat)

        # Top treatment: semicircular_arch | flat | gable
        if cfg["top"] == "semicircular_arch":
            # Semicircular arched stone/stucco header + radial arch ribs
            r_arch = w * 0.5
            arch_cx = uc
            arch_base_y = y1
            n_arc = 14
            # Arch spandrel blocks filling corners between arch semicircle and top_y
            # Build arch frame outer + inner radius
            arch_mat = "plaster_cream_de"
            thick_r = 0.24
            for k in range(n_arc):
                a0 = math.pi * k / n_arc
                a1 = math.pi * (k + 1) / n_arc
                # Inner arc point
                iu0 = arch_cx + math.cos(a0) * r_arch
                iy0 = arch_base_y + math.sin(a0) * r_arch
                iu1 = arch_cx + math.cos(a1) * r_arch
                iy1 = arch_base_y + math.sin(a1) * r_arch
                # Outer arc point
                ou0 = arch_cx + math.cos(a0) * (r_arch + thick_r)
                oy0 = arch_base_y + math.sin(a0) * (r_arch + thick_r)
                ou1 = arch_cx + math.cos(a1) * (r_arch + thick_r)
                oy1 = arch_base_y + math.sin(a1) * (r_arch + thick_r)
                # Arch top face (front wall plane)
                p_in0 = sc.to_local(*_face_pt(fr, iu0, iy0, 0.04))
                p_in1 = sc.to_local(*_face_pt(fr, iu1, iy1, 0.04))
                p_out1 = sc.to_local(*_face_pt(fr, ou1, oy1, 0.04))
                p_out0 = sc.to_local(*_face_pt(fr, ou0, oy0, 0.04))
                # Outward normal check
                onx, ony = fr["nx"], -fr["nz"]
                e1 = (p_in1[0] - p_in0[0], p_in1[1] - p_in0[1], p_in1[2] - p_in0[2])
                e2 = (p_out0[0] - p_in0[0], p_out0[1] - p_in0[1], p_out0[2] - p_in0[2])
                nx = e1[1] * e2[2] - e1[2] * e2[1]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                if nx * onx + ny * ony >= 0.0:
                    pts = (p_in0, p_in1, p_out1, p_out0)
                else:
                    pts = (p_in0, p_out0, p_out1, p_in1)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], arch_mat, smooth=True)
                # Arch soffit (underside of arch)
                p_in0_r = sc.to_local(*_face_pt(fr, iu0, iy0, -rec))
                p_in1_r = sc.to_local(*_face_pt(fr, iu1, iy1, -rec))
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_in0, p_in0_r, p_in1_r, p_in1)], fmat, smooth=True)
            # Glass semicircular tympanum inside arch
            for k in range(n_arc):
                a0 = math.pi * k / n_arc
                a1 = math.pi * (k + 1) / n_arc
                g0 = sc.to_local(*_face_pt(fr, arch_cx + math.cos(a0) * (r_arch - 0.06), arch_base_y + math.sin(a0) * (r_arch - 0.06), -rec + 0.02))
                g1 = sc.to_local(*_face_pt(fr, arch_cx + math.cos(a1) * (r_arch - 0.06), arch_base_y + math.sin(a1) * (r_arch - 0.06), -rec + 0.02))
                gc = sc.to_local(*_face_pt(fr, arch_cx, arch_base_y, -rec + 0.02))
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (gc, g1, g0)], "THA7WindowAtlasDE", smooth=False)
            # Masonry spandrel triangles turning the arch square up to top_y
            sp_h = max(0.0, top_y - (arch_base_y + r_arch))
            if sp_h > 0.05:
                for (x_a, x_b) in ((u0, u0 + arch_cx - (u0 + u1) * 0.5 + uc - (u0 + u1) * 0.5), ):
                    pass
                # Fill left & right of arch to top_y with clean vertical pilasters
                _emit_face_box(sc, fr, u0, u1, arch_base_y + r_arch - 0.02, top_y, 0.02, 0.28, arch_mat)
            # Keystone + arch ring trim
            _emit_face_box(sc, fr, uc - 0.14, uc + 0.14, arch_base_y + r_arch - 0.12, arch_base_y + r_arch + 0.24, -0.02, 0.14, fmat)
        elif cfg["top"] == "gable":
            # Triangular glass/masonry gable pediment
            apex_h = min(1.4, w * 0.42)
            p_l = sc.to_local(*_face_pt(fr, u0, y1, 0.04))
            p_r = sc.to_local(*_face_pt(fr, u1, y1, 0.04))
            p_m = sc.to_local(*_face_pt(fr, uc, y1 + apex_h, 0.04))
            onx, ony = fr["nx"], -fr["nz"]
            e1 = (p_r[0] - p_l[0], p_r[1] - p_l[1], p_r[2] - p_l[2])
            e2 = (p_m[0] - p_l[0], p_m[1] - p_l[1], p_m[2] - p_l[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if nx * onx + ny * ony >= 0.0:
                pts = (p_l, p_r, p_m)
            else:
                pts = (p_l, p_m, p_r)
            # Gable glass triangle inset
            gl = sc.to_local(*_face_pt(fr, u0 + 0.25, y1 + 0.08, -0.05))
            gr = sc.to_local(*_face_pt(fr, u1 - 0.25, y1 + 0.08, -0.05))
            gm = sc.to_local(*_face_pt(fr, uc, y1 + apex_h - 0.15, -0.05))
            uv_m = float(sc.mesh.uv_meters)
            u_r = w / uv_m
            u_m = 0.5 * u_r
            v_m = apex_h / uv_m
            if nx * onx + ny * ony >= 0.0:
                pts_g = (p_l, p_r, p_m)
                uvs_g = [(0.0, 0.0), (u_r, 0.0), (u_m, v_m)]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_g], self.wall_mat, uvs=uvs_g, smooth=False)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (gl, gr, gm)], "THA7WindowAtlasDE", smooth=False)
            else:
                pts_g = (p_l, p_m, p_r)
                uvs_g = [(0.0, 0.0), (u_m, v_m), (u_r, 0.0)]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_g], self.wall_mat, uvs=uvs_g, smooth=False)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (gl, gm, gr)], "THA7WindowAtlasDE", smooth=False)
        else:
            # Flat parapet header with granite coping
            _emit_face_box(sc, fr, u0 - 0.08, u1 + 0.08, y1, top_y, -rec, 0.12, fmat)
            _emit_face_box(sc, fr, u0 - 0.10, u1 + 0.10, top_y, top_y + 0.06, -rec - 0.02, 0.15, "granite_de")

    # --------------------------------------------------------------------------
    # Shopfront (glazed ground floor + PIL sign fascia + optional awning)
    # --------------------------------------------------------------------------

    def _emit_shopfront_opening(self, fr, su0, su1, sy0, sh, cfg):
        sc = self.scene
        w = su1 - su0
        uc = 0.5 * (su0 + su1)
        fmat = cfg["frame_mat"]
        rec = 0.14

        # Recessed reflective glass interior (THA7WindowAtlasDE)
        _emit_face_quad(sc, fr, su0 + 0.04, su1 - 0.04, sy0 + 0.04, sy0 + sh - 0.04, -rec, "THA7WindowAtlasDE")

        # Dark shopfront reveal jambs
        for su in (su0, su1):
            p_a = _face_pt(fr, su, sy0, 0.02)
            p_b = _face_pt(fr, su, sy0 + sh, 0.02)
            p_c = _face_pt(fr, su, sy0 + sh, -rec)
            p_d = _face_pt(fr, su, sy0, -rec)
            la, lb, lc, ld = [sc.to_local(*p) for p in (p_a, p_b, p_c, p_d)]
            c_loc = sc.to_local(*_face_pt(fr, uc, sy0 + sh * 0.5, -rec * 0.5))
            cx = (la[0] + lb[0] + lc[0] + ld[0]) * 0.25
            cy = (la[1] + lb[1] + lc[1] + ld[1]) * 0.25
            cz = (la[2] + lb[2] + lc[2] + ld[2]) * 0.25
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nx * (c_loc[0] - cx) + ny * (c_loc[1] - cy) + nz * (c_loc[2] - cz) >= 0.0:
                pts = (la, lb, lc, ld)
            else:
                pts = (la, ld, lc, lb)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], fmat, smooth=False)

        # Top & bottom dark aluminum transoms
        _emit_face_box(sc, fr, su0, su1, sy0, sy0 + 0.08, -rec * 0.6, 0.06, fmat)
        _emit_face_box(sc, fr, su0, su1, sy0 + sh - 0.08, sy0 + sh, -rec * 0.6, 0.06, fmat)
        # Vertical storefront mullions every ~1.9 m
        n_v = max(2, int(round(w / 1.9)))
        for k in range(1, n_v):
            um = su0 + w * k / n_v
            _emit_face_box(sc, fr, um - 0.04, um + 0.04, sy0, sy0 + sh, -rec * 0.6, 0.055, fmat)

        # Sign fascia band above glazing (crisp PIL-generated texture if sign_text given)
        fascia_h = 0.62
        fascia_y0 = sy0 + sh + 0.02
        fascia_y1 = fascia_y0 + fascia_h
        if cfg["sign_key"]:
            _emit_face_quad(
                sc, fr, su0, su1, fascia_y0, fascia_y1, 0.09,
                cfg["sign_key"], uv_rect=(0.0, 0.0, 1.0, 1.0),
            )
            _emit_face_box(sc, fr, su0 - 0.04, su1 + 0.04, fascia_y0 - 0.04, fascia_y1 + 0.04, -0.02, 0.075, fmat)

        # Fabric awning sloping outward directly above shopfront glazing (below sign fascia)
        if cfg["awning_color"] is not None:
            aw_d = 0.90
            aw_h = 0.34
            aw_y = sy0 + sh + 0.02
            p0_t = sc.to_local(*_face_pt(fr, su0 + 0.1, aw_y, 0.08))
            p1_t = sc.to_local(*_face_pt(fr, su1 - 0.1, aw_y, 0.08))
            p2_b = sc.to_local(*_face_pt(fr, su1 - 0.1, aw_y - aw_h, 0.08 + aw_d))
            p3_b = sc.to_local(*_face_pt(fr, su0 + 0.1, aw_y - aw_h, 0.08 + aw_d))
            # Top awning slope
            e1 = (p1_t[0] - p0_t[0], p1_t[1] - p0_t[1], p1_t[2] - p0_t[2])
            e2 = (p3_b[0] - p0_t[0], p3_b[1] - p0_t[1], p3_b[2] - p0_t[2])
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nz >= 0.0:
                pts = (p0_t, p1_t, p2_b, p3_b)
            else:
                pts = (p0_t, p3_b, p2_b, p1_t)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "RedSteelDE", smooth=False)
            # Underside of awning
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p0_t, p1_t, p2_b, p3_b)[::-1]], "RedSteelDE", smooth=False)
            # Front valance
            p2_v = sc.to_local(*_face_pt(fr, su1 - 0.1, aw_y - aw_h - 0.14, 0.08 + aw_d))
            p3_v = sc.to_local(*_face_pt(fr, su0 + 0.1, aw_y - aw_h - 0.14, 0.08 + aw_d))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p3_b, p2_b, p2_v, p3_v)], "RedSteelDE", smooth=False)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p3_b, p2_b, p2_v, p3_v)][::-1], "RedSteelDE", smooth=False)


# ==============================================================================
# Proud German Entry Door Portal (MAP-03)
# ==============================================================================

def _emit_face_entry_portal(
    scene, bld, face, center_u=None, width=1.05, height=2.22,
    frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True,
    portal_mat="granite_de",
):
    """Emit a prominent, proud 3D German Haustuer entry portal (never coplanar or hidden):
    - Protruding granite/anthracite portal surround (+0.11 m)
    - Dark anthracite/timber door panel sitting cleanly proud (+0.035..+0.055 m)
      with raised panel frames, aluminum kickplate, stainless pull handle
    - Frosted glass sidelight (THA7WindowAtlasDE) with anthracite frame
    - Compact centered Vordach canopy
    - Grounded stone steps extending down into terrain (never floating)
    """
    fr = bld._resolve_face(face)
    u_c = float(fr["L"] * 0.5 if center_u is None else center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * float(width), u_c + 0.5 * float(width)
    dw = 0.042  # proud door plane strictly in front of wall plane

    # Protruding granite/anthracite portal jambs + lintel (+0.11 m proud)
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, 0.0, 0.11, portal_mat)
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.19, 0.0, 0.14, portal_mat)

    # Door panel cleanly proud in front of wall plane
    door_w = float(width) * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, dw, door_mat)
    # Door perimeter frame & raised panel boxes
    _emit_face_box(scene, fr, door_u0, door_u0 + 0.05, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.05, door_u1, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y1 - 0.07, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.02, y0 + 0.07, dw, dw + 0.028, frame_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, dw, dw + 0.035, frame_mat)
    # Aluminum kickplate + stainless pull handle
    _emit_face_box(scene, fr, door_u0 + 0.08, door_u1 - 0.08, y0 + 0.07, y0 + 0.24, dw + 0.006, dw + 0.024, "GalvSteelDE")
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.085, y0 + 0.88, y0 + 1.18, dw + 0.020, dw + 0.085, "GalvSteelDE")

    # Frosted glass sidelight (THA7WindowAtlasDE)
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, dw, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, dw, dw + 0.028, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, dw, dw + 0.028, frame_mat)
    # Outer frame strips along door aperture
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, dw, dw + 0.024, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, dw, dw + 0.024, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, dw, dw + 0.024, frame_mat)
    # Threshold slab
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.05, y0 + 0.045, 0.0, 0.26, "granite_de")

    # Grounded stone steps (buried down to ground_y_min - 0.30)
    gy_base = float(getattr(bld, "ground_y_min", y0 - 0.5)) - 0.30
    for step_i, (dz0, dz1, dy) in enumerate(((0.04, 0.34, -0.14), (0.34, 0.64, -0.28))):
        if y0 + dy > gy_base + 0.02:
            _emit_face_box(scene, fr, u0 - 0.16 - 0.12 * step_i, u1 + 0.16 + 0.12 * step_i,
                           gy_base, y0 + dy, dz0, dz1, "granite_de")

    # Compact centered Vordach canopy
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)


# ==============================================================================
# Public factory attached to MapScene
# ==============================================================================

def add_building(
    scene, footprint_xz, floors=3, floor_h=3.0,
    roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
    plinth_h=0.65, mask=True, collider=True, name=None,
):
    """
    Create a declarative German building on `scene`.

    Automatically grounds with -1.8 m buried skirt, emits collision box & mask,
    and returns a `BuildingHandle` for fluent window/balcony/stairwell/shopfront calls.
    """
    bld_name = name or f"{scene.name}_bld_{len(scene.building_records) + 1:02d}"
    bld = BuildingHandle(
        scene=scene,
        name=bld_name,
        footprint_xz=footprint_xz,
        floors=floors,
        floor_h=floor_h,
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=plinth_h,
        mask=mask,
        collider=collider,
    )
    scene.building_records.append(bld)
    # If caller builds chained methods immediately, faces flush before export.
    return bld
