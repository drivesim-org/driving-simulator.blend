#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
High-craft PBR builder for DriveSim v3.0.0 `offroad_6x6`:
  Heavy 6x6 Off-Road Forestry Timber Logging Truck (Holztransporter — MAN KAT1 / TGS 6x6
  European forestry cab, open twin-beam sub-frame, ExTe D10 stanchions, 14 organically
  packed Poly Haven CC0 bark spruce/pine timber logs with 4-variant sawn end-grain atlas,
  contoured hi-vis Spanngurte + 3D forged link chain, and Palfinger Epsilon Q150Z hydraulic crane).

Preserves 100% exact ExpVehicleRig pivot names & world coordinates:
  Wheel_FL_Steer_Pivot / Wheel_FL_Spin_Pivot
  Wheel_FR_Steer_Pivot / Wheel_FR_Spin_Pivot
  Wheel_ML_Spin_Pivot, Wheel_MR_Spin_Pivot
  Wheel_RL_Spin_Pivot, Wheel_RR_Spin_Pivot
  Door_FL_Pivot, Door_FR_Pivot
  SteeringWheel_Pivot, Headlight_L, Headlight_R, NavScreen
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from common_pbr import (
    BASE_DIR,
    add_bolstered_seat,
    add_box,
    add_cyl,
    add_d_shackle,
    add_decal_quad,
    add_loft_sections,
    add_round_lamp_disc,
    add_tube_path,
    add_winch_assembly,
    apply_decimate,
    build_common_palette,
    build_detailed_wheel,
    build_steering_wheel_detailed,
    clear_scene,
    collapse_to_single_mesh,
    export_glb,
    finish_mesh_obj,
    is_pivot_obj,
    join_static_by_parent,
    make_empty,
    make_pbr_mat,
    make_plate_mat,
    purge_unused_materials_and_images,
    resize_images,
    strip_interior_for_lod,
    strip_textures,
    total_triangles,
)

# Exact offroad_6x6 dimensions matching ExpVehicleRig axles & bounding box
L = 6.850
W = 2.380
HW = W * 0.5          # 1.190
Y_FRONT = L * 0.5     # +3.425
Y_REAR = -L * 0.5     # -3.425
WR = 0.560
W_TIRE = 0.380
HX_WHEEL = 0.992
Z_FRAME = WR + 0.340  # 0.900
Z_CAB_FLOOR = Z_FRAME + 0.260  # 1.160

AXLES = [
    ("FL", "FR", +2.200, True),
    ("ML", "MR", -1.150, False),
    ("RL", "RR", -2.500, False),
]


def add_tapered_box(name, p0, p1, w0, h0, w1, h1, mat, parent=None, uv_scale=1.0):
    """Build a crisp tapered structural steel box-section beam between 3D points p0 and p1."""
    v0, v1 = Vector(p0), Vector(p1)
    ctr = (v0 + v1) * 0.5
    d = v1 - v0
    length = d.length
    if length < 1e-5:
        return None
    fwd = d / length
    ref = Vector((0, 0, 1)) if abs(fwd.z) < 0.92 else Vector((1, 0, 0))
    right = fwd.cross(ref).normalized()
    up = right.cross(fwd).normalized()

    bm = bmesh.new()
    lp0 = v0 - ctr
    lp1 = v1 - ctr
    hw0, hh0 = w0 * 0.5, h0 * 0.5
    hw1, hh1 = w1 * 0.5, h1 * 0.5
    r0 = [
        bm.verts.new(lp0 - right * hw0 - up * hh0),
        bm.verts.new(lp0 + right * hw0 - up * hh0),
        bm.verts.new(lp0 + right * hw0 + up * hh0),
        bm.verts.new(lp0 - right * hw0 + up * hh0),
    ]
    r1 = [
        bm.verts.new(lp1 - right * hw1 - up * hh1),
        bm.verts.new(lp1 + right * hw1 - up * hh1),
        bm.verts.new(lp1 + right * hw1 + up * hh1),
        bm.verts.new(lp1 - right * hw1 + up * hh1),
    ]
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    for k in range(4):
        k2 = (k + 1) % 4
        bm.faces.new((r0[k], r1[k], r1[k2], r0[k2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(w0, h0, w1, h1) * 0.08, segments=1, affect="EDGES", clamp_overlap=True)
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=34.0, uv_scale=uv_scale)


def add_cyl_between(name, p0, p1, r0, r1, mat, parent=None, segs=14):
    """Build a cylinder/piston rod spanning cleanly from p0 to p1."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-5:
        return None
    ctr = (v0 + v1) * 0.5
    quat = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=quat.to_matrix(), verts=bm.verts)
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=44.0, uv_scale=1.2)


def add_flat_strap_path(name, pts, width, thick, mat, parent=None, uv_repeat=5.0):
    """Sweep a flat woven Spanngurt lashing strap tightly along a 3D contour with clean UVs."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    wpts = [Vector(p) for p in pts]
    ctr = sum(wpts, Vector((0, 0, 0))) / len(wpts)
    lpts = [p - ctr for p in wpts]
    n_p = len(lpts)
    hw = width * 0.5
    ht = thick * 0.5

    # Compute cumulative arc length for clean non-stretched strap UVs
    arc = [0.0]
    for i in range(1, n_p):
        arc.append(arc[-1] + (lpts[i] - lpts[i - 1]).length)
    tot_len = max(arc[-1], 1e-4)

    rings = []
    for i, p in enumerate(lpts):
        if i == 0:
            tang = (lpts[1] - lpts[0]).normalized()
        elif i == n_p - 1:
            tang = (lpts[-1] - lpts[-2]).normalized()
        else:
            t_in = (lpts[i] - lpts[i - 1]).normalized()
            t_out = (lpts[i + 1] - lpts[i]).normalized()
            tang = (t_in + t_out)
            tang = tang.normalized() if tang.length > 1e-4 else t_out
        # Strap runs across the X-Z plane, so strap width is along truck Y axis!
        side = Vector((0.0, 1.0, 0.0))
        normal = side.cross(tang)
        if normal.length < 1e-4:
            normal = Vector((0.0, 0.0, 1.0))
        normal.normalize()
        # Ensure normal points outward (away from stack center (0, p.y, 0))
        if normal.dot(Vector((p.x, 0.0, p.z + 0.5))) < 0.0:
            normal = -normal
        r = [
            bm.verts.new(p - side * hw - normal * ht),
            bm.verts.new(p + side * hw - normal * ht),
            bm.verts.new(p + side * hw + normal * ht),
            bm.verts.new(p - side * hw + normal * ht),
        ]
        rings.append(r)

    for i in range(n_p - 1):
        u0 = (arc[i] / tot_len) * uv_repeat
        u1 = (arc[i + 1] / tot_len) * uv_repeat
        r0, r1 = rings[i], rings[i + 1]
        for k, (va, vb) in enumerate([(0.0, 1.0), (0.95, 1.0), (1.0, 0.0), (0.0, 0.05)]):
            k2 = (k + 1) % 4
            f = bm.faces.new((r0[k], r1[k], r1[k2], r0[k2]))
            for lp, uv in zip(f.loops, [(u0, va), (u1, va), (u1, vb), (u0, vb)]):
                lp[uv_layer].uv = uv
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=50.0, skip_auto_uv=True)


def add_forged_link_chain(name, pts, mat, link_len=0.072, link_w=0.036, wire_r=0.0080, parent=None):
    """Build a genuine 3D interlocking forged steel link chain (alternating 90-deg oval links) in one mesh."""
    bm = bmesh.new()
    wpts = [Vector(p) for p in pts]
    ctr = sum(wpts, Vector((0, 0, 0))) / len(wpts)
    lpts = [p - ctr for p in wpts]

    # Resample polyline at uniform link pitch
    step = link_len * 0.72
    samples = []
    tangents = []
    acc = 0.0
    for i in range(len(lpts) - 1):
        a, b = lpts[i], lpts[i + 1]
        seg = b - a
        slen = seg.length
        if slen < 1e-5:
            continue
        tdir = seg / slen
        dist = acc
        while dist <= slen:
            samples.append(a + tdir * dist)
            tangents.append(tdir)
            dist += step
        acc = dist - slen

    # Build oval torus link geometry at each sample, alternating 90-deg roll (lean 8x4 cross-section)
    n_maj = 8
    n_min = 4
    a_rad = link_len * 0.48
    b_rad = link_w * 0.45
    for idx, (pos, tang) in enumerate(zip(samples, tangents)):
        ref = Vector((0, 1, 0)) if abs(tang.y) < 0.9 else Vector((0, 0, 1))
        u_ax = tang.cross(ref).normalized()
        v_ax = tang.cross(u_ax).normalized()
        if idx % 2 == 1:
            u_ax, v_ax = v_ax, -u_ax

        l_rings = []
        for i in range(n_maj):
            ang = 2.0 * math.pi * i / n_maj
            ca, sa = math.cos(ang), math.sin(ang)
            cp = pos + tang * (a_rad * ca) + u_ax * (b_rad * sa)
            out_dir = (tang * (b_rad * ca) + u_ax * (a_rad * sa)).normalized()
            ring = []
            for j in range(n_min):
                ba = 2.0 * math.pi * j / n_min
                vp = cp + out_dir * (wire_r * math.cos(ba)) + v_ax * (wire_r * math.sin(ba))
                ring.append(bm.verts.new(vp))
            l_rings.append(ring)
        for i in range(n_maj):
            i2 = (i + 1) % n_maj
            for j in range(n_min):
                j2 = (j + 1) % n_min
                bm.faces.new((l_rings[i][j], l_rings[i2][j], l_rings[i2][j2], l_rings[i][j2]))

    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=55.0)


def add_organic_timber_log(
    name, cx, cy, cz, r_butt, r_tip, length, seed,
    mat_bark, mat_end, end_quad=(0, 0), flip_taper=False, yaw_rad=0.0, parent=None,
):
    """
    Build a hyper-realistic organically sculpted European spruce/pine timber log:
      - Varied butt-to-tip taper + subtle flared butt-end root fluting
      - Natural S-bow / crook along trunk length + slight yaw jitter
      - 2-3 localized 3D pruned branch stub knots / burls along trunk
      - Multi-harmonic 3D bark furrow ridge displacement for rugged silhouette
      - Randomized seamless cylindrical bark UV offsets (zero cloning across logs!)
      - Crisp bevel-chamfered cut-face bark collar + 2x2 UV-atlas mapped sawn end-grain caps
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    n_circ = 22
    n_len = 14
    half_l = length * 0.5

    r_start, r_end = (r_tip, r_butt) if flip_taper else (r_butt, r_tip)
    # Deterministic pruned branch knot sites (t_pos, angle, bump_amp)
    knots = [
        (0.24 + (seed % 5) * 0.04, (seed * 1.9) % (2.0 * math.pi), 0.11),
        (0.56 + (seed % 4) * 0.05, (seed * 3.1 + 1.4) % (2.0 * math.pi), 0.095),
        (0.78 - (seed % 3) * 0.04, (seed * 4.7 + 2.8) % (2.0 * math.pi), 0.085),
    ]

    # Slight organic axial curve & micro-yaw
    cos_y, sin_y = math.cos(yaw_rad), math.sin(yaw_rad)
    rings = []
    t_vals = []
    # Add extra bevel edge rings right near t=0 and t=1 for realistic saw-cut bark lip!
    raw_ts = [0.0, 0.015] + [0.04 + (0.92 * k / (n_len - 2)) for k in range(n_len - 1)] + [0.985, 1.0]
    for idx_t, t in enumerate(raw_ts):
        yy_raw = -half_l + t * length
        r_base = r_start * (1.0 - t) + r_end * t
        # Subtle flared butt-end swell near butt side
        t_butt = (1.0 - t) if flip_taper else t
        butt_flare = math.exp(-((1.0 - t_butt) / 0.10) ** 2.0) * 0.085
        # Slight lip inset at exact sawn face edges (idx 0 and -1) for natural cut rim
        lip_scale = 0.965 if idx_t in (0, len(raw_ts) - 1) else 1.0

        # Organic S-bow along trunk (zeroed at ends for tidy stacking)
        bow_env = math.sin(t * math.pi)
        bow_x = bow_env * (0.022 * math.sin(t * math.pi * 1.4 + seed * 1.3))
        bow_z = bow_env * (0.016 * math.cos(t * math.pi * 1.2 + seed * 2.1))

        ring = []
        for j in range(n_circ):
            a = 2.0 * math.pi * j / n_circ
            # Non-circular fluted organic cross-section + deep longitudinal bark furrows (no inward pinch)
            wob = (
                0.034 * math.sin(a * 2.0 + seed * 0.9 + t * 0.8)
                + 0.020 * math.cos(a * 3.0 - seed * 1.6 + t * 1.3)
                + 0.016 * math.sin(a * 5.0 + seed * 2.7 - t * 2.2)
                + 0.014 * math.cos(a * 9.0 + t * 4.5 + seed * 3.5)
                + butt_flare * (0.55 + 0.45 * math.cos(a * 4.0 + seed * 1.1))
            )
            # Add raised organic pruned branch knot bumps
            for kt, ka, kamp in knots:
                dt = (t - kt) / 0.055
                da = math.atan2(math.sin(a - ka), math.cos(a - ka)) / 0.42
                d2 = dt * dt + da * da
                if d2 < 4.5:
                    wob += kamp * math.exp(-d2)

            rr = r_base * (1.0 + wob) * lip_scale
            lx = bow_x + rr * math.cos(a)
            lz = bow_z + rr * math.sin(a)
            # Apply slight yaw around Z
            rx = lx * cos_y - yy_raw * sin_y
            ry = lx * sin_y + yy_raw * cos_y
            ring.append(bm.verts.new((rx, ry, lz)))
        rings.append(ring)
        t_vals.append(t)

    # Bark side faces (material slot 0) with unique per-log UV offset
    u_off = ((seed * 0.317) % 1.0)
    v_off = ((seed * 0.471) % 1.0)
    v_tiles = length / 1.15
    for i in range(len(rings) - 1):
        v0 = v_off + t_vals[i] * v_tiles
        v1 = v_off + t_vals[i + 1] * v_tiles
        for j in range(n_circ):
            j2 = (j + 1) % n_circ
            u0 = u_off + (j / n_circ) * 2.0
            u1 = u_off + ((j + 1) / n_circ) * 2.0
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
            f.material_index = 0
            for lp, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                lp[uv_layer].uv = uv

    # Sawn annual-ring end caps (material slot 1) mapped cleanly into 2x2 atlas quadrant!
    qx, qy = end_quad
    for cap_idx, rev, q_shift in ((0, True, 0), (-1, False, 1)):
        # Give front & rear end caps different quadrants & rotations so ends never look duplicated
        qqx = (qx + q_shift) % 2
        qqy = (qy + (q_shift if (seed % 2 == 0) else 0)) % 2
        # Pillow paste (qx, qy) with qy=0 at top corresponds to UV v in [0.5..1.0], qy=1 -> v in [0.0..0.5]
        uc = 0.25 + qqx * 0.50
        vc = 0.75 - qqy * 0.50
        uv_rad = 0.242  # Reaches straight into dark gnarly outer bark collar rim at r=0.84..1.00!
        rot_cap = (seed * 1.37 + q_shift * 2.1)

        ring = rings[cap_idx]
        c_co = sum((v.co for v in ring), Vector((0, 0, 0))) / len(ring)
        # Subtle chainsaw cut concavity/roughness at pith center (2mm)
        c_v = bm.verts.new(c_co)
        for j in range(n_circ):
            j2 = (j + 1) % n_circ
            a0 = 2.0 * math.pi * j / n_circ + rot_cap
            a1 = 2.0 * math.pi * j2 / n_circ + rot_cap
            uv0 = (uc + uv_rad * math.cos(a0), vc + uv_rad * math.sin(a0))
            uv1 = (uc + uv_rad * math.cos(a1), vc + uv_rad * math.sin(a1))
            if rev:
                f = bm.faces.new((c_v, ring[j2], ring[j]))
                uvs = [(uc, vc), uv1, uv0]
            else:
                f = bm.faces.new((c_v, ring[j], ring[j2]))
                uvs = [(uc, vc), uv0, uv1]
            f.material_index = 1
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv

    return finish_mesh_obj(
        name, bm, (cx, cy, cz), [mat_bark, mat_end], parent,
        smooth=True, edge_split_deg=48.0, skip_auto_uv=True,
    )


def add_coil_spring(name, cx, cy, z_bot, z_top, radius, wire_r, turns, mat):
    pts = []
    total = int(turns * 10)
    for k in range(total + 1):
        t = k / total
        ang = t * turns * 2.0 * math.pi
        pts.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang), z_bot + (z_top - z_bot) * t))
    return add_tube_path(name, pts, wire_r, mat, segs=6)


def compute_log_stack_hull(logs_meta, y_query, z_bed, x_anchor=1.06, clearance=0.022):
    """
    Compute the exact tight upper convex-hull polyline from ACTUAL deformed world-space
    bark vertices of all Cargo_TimberLog_* meshes near y_query so Spanngurt straps and
    forged steel chains hug the real outer bark contour with ZERO clipping anywhere!
    """
    bpy.context.view_layer.update()
    pts_raw = [(-x_anchor, z_bed + 0.16), (+x_anchor, z_bed + 0.16)]
    cx_ref, cz_ref = 0.0, z_bed + 0.45

    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.name.startswith("Cargo_TimberLog_"):
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            wp = mw @ v.co
            if abs(wp.y - y_query) <= 0.18:
                dx = wp.x - cx_ref
                dz = wp.z - cz_ref
                d = math.hypot(dx, dz)
                if d > 1e-4:
                    px = wp.x + (dx / d) * clearance
                    pz = wp.z + (dz / d) * clearance
                else:
                    px, pz = wp.x, wp.z + clearance
                pts_raw.append((px, pz))

    # Sort left-to-right (breaking ties by highest Z first) for Andrew's upper convex hull
    pts_raw.sort(key=lambda p: (round(p[0], 4), -p[1]))

    # Keep only highest Z per x-bucket to avoid collinear noise
    pts_2d = []
    for p in pts_raw:
        if pts_2d and abs(p[0] - pts_2d[-1][0]) < 1e-3:
            if p[1] > pts_2d[-1][1]:
                pts_2d[-1] = p
        else:
            pts_2d.append(p)

    # Andrew's upper convex hull: moving left->right, turns must be clockwise (cross <= 0)
    upper = []
    for p in pts_2d:
        while len(upper) >= 2:
            o, a = upper[-2], upper[-1]
            cross = (a[0] - o[0]) * (p[1] - o[1]) - (a[1] - o[1]) * (p[0] - o[0])
            if cross >= -1e-6:
                upper.pop()
            else:
                break
        upper.append(p)

    # Ensure endpoints attach cleanly to bolster winch / tie-down anchors
    if upper[0][0] > -x_anchor + 1e-3:
        upper.insert(0, (-x_anchor, z_bed + 0.16))
    if upper[-1][0] < x_anchor - 1e-3:
        upper.append((+x_anchor, z_bed + 0.16))

    # Subdivide long spans slightly so strap wraps smoothly over curved log crowns
    out = []
    for i in range(len(upper) - 1):
        p0, p1 = upper[i], upper[i + 1]
        out.append((p0[0], y_query, p0[1]))
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if dist > 0.24:
            mx = 0.5 * (p0[0] + p1[0])
            mz = 0.5 * (p0[1] + p1[1]) + 0.008
            out.append((mx, y_query, mz))
    out.append((upper[-1][0], y_query, upper[-1][1]))
    return out


def resize_images_smart(max_albedo, max_normal):
    """Keep hero albedo crisp (up to max_albedo) while capping normal/bump/rough maps cleanly for <=3.45 MiB budget."""
    for img in list(bpy.data.images):
        if img.source not in ("FILE", "GENERATED") or img.size[0] == 0 or img.size[1] == 0:
            continue
        w, h = img.size[0], img.size[1]
        lo = img.name.lower()
        is_aux = any(k in lo for k in ("_nor", "_bump", "_rough"))
        cap = max_normal if is_aux else max_albedo
        if max(w, h) <= cap:
            continue
        sc = cap / float(max(w, h))
        img.scale(max(32, int(round(w * sc))), max(32, int(round(h * sc))))
        try:
            img.pack()
        except Exception:
            pass


def save_and_export_holz_lods(asset_id, lod_caps=(34500, 14500, 3800)):
    """Pack active textures, save master .blend, and export budget-clean <=3.45 MiB LOD0/LOD1/LOD2 GLBs."""
    purge_unused_materials_and_images()
    bpy.ops.file.pack_all()
    blend_path = os.path.join(BASE_DIR, f"{asset_id}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    raw_tris = total_triangles()
    pivots = sorted({o.name for o in bpy.data.objects if is_pivot_obj(o)})
    active_imgs = sorted(img.name for img in bpy.data.images)
    print(f"[BLEND] {asset_id}.blend saved ({raw_tris} raw tris, {len(active_imgs)} packed textures, {len(pivots)} pivots)")

    stats = {"id": asset_id, "raw_tris": raw_tris, "textures": active_imgs, "pivots": pivots, "lods": {}}
    # Careful resolution & quality tiering so LOD0 stays ultra-sharp AND strictly <= 3.45 MiB!
    lod_specs = [
        (0, lod_caps[0], 1024, 512, "JPEG", 78, False, False, True),
        (1, lod_caps[1], 512,  256, "JPEG", 74, True,  False, True),
        (2, lod_caps[2], 128,  128, "JPEG", 68, False, True,  False),
    ]
    for lod_idx, tri_cap, img_alb, img_nor, img_fmt, jpg_q, keep_base_only, strip_all, keep_uv in lod_specs:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        if lod_idx >= 1:
            strip_interior_for_lod(lod_idx)
        if lod_idx == 0:
            join_static_by_parent()
        elif lod_idx == 1:
            strip_textures(keep_base_only=keep_base_only, strip_all=strip_all)
            join_static_by_parent()
        else:
            strip_textures(keep_base_only=False, strip_all=True)
            collapse_to_single_mesh()
        resize_images_smart(img_alb, img_nor)
        apply_decimate(tri_cap)
        out_glb = os.path.join(BASE_DIR, f"{asset_id}_lod{lod_idx}.glb")
        export_glb(out_glb, image_format=img_fmt, jpeg_quality=jpg_q, export_texcoords=keep_uv)
        tris_out = total_triangles()
        sz_bytes = os.path.getsize(out_glb)
        stats["lods"][str(lod_idx)] = {"file": os.path.basename(out_glb), "tris": tris_out, "bytes": sz_bytes}
        print(f"  [LOD{lod_idx}] {os.path.basename(out_glb):28s} {tris_out:6d} tris | {sz_bytes / 1048576:.2f} MiB ({sz_bytes // 1024} KB)")

    with open(os.path.join(BASE_DIR, f"stats_{asset_id}.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    return stats


def build_offroad_6x6():
    clear_scene()
    mats = build_common_palette(
        (0.68, 0.25, 0.055),  # Weathered RAL 2011 European Forestry Orange-Ochre Steel
        paint_tex="holz_paint_albedo.png",
        paint_rough_tex="holz_paint_rough.png",
        paint_metallic=0.18,
        paint_roughness=0.44,
        paint_coat=0.22,
    )
    mat_plate = make_plate_mat("ks_or_606")
    mat_cluster = make_pbr_mat(
        "HeavyTruck_Cluster", (0.9, 0.9, 0.9), roughness=0.22,
        albedo_tex="heavy_truck_cluster.png", emit_from_albedo=True, emission_strength=0.60,
    )
    # Dedicated upgraded logging-truck PBR materials (genuine Poly Haven CC0 bark & 2x2 endgrain atlas!)
    mat_pine_bark = make_pbr_mat(
        "Timber_Pine_Bark_PH", (0.38, 0.25, 0.16), metallic=0.0, roughness=0.92,
        albedo_tex="holz_pine_bark_albedo.png",
        normal_tex="holz_pine_bark_nor.png", normal_strength=1.55,
        rough_tex="holz_pine_bark_rough.png",
    )
    mat_spruce_debark = make_pbr_mat(
        "Timber_Spruce_Debarked_PH", (0.34, 0.26, 0.18), metallic=0.0, roughness=0.90,
        albedo_tex="holz_spruce_bark_albedo.png",
        normal_tex="holz_spruce_bark_nor.png", normal_strength=1.55,
        rough_tex="holz_spruce_bark_rough.png",
    )
    mat_endgrain = make_pbr_mat(
        "Timber_EndGrain_Atlas", (0.76, 0.58, 0.36), metallic=0.0, roughness=0.86,
        albedo_tex="holz_endgrain_atlas_albedo.png",
        normal_tex="holz_endgrain_atlas_nor.png", normal_strength=1.25,
    )
    mat_strap = make_pbr_mat(
        "Lashing_Spanngurt_Orange", (0.90, 0.34, 0.04), metallic=0.0, roughness=0.78,
        albedo_tex="holz_strap_albedo.png",
    )
    mat_cab_decal = make_pbr_mat(
        "Decal_Forstbetrieb_Kassel", (0.92, 0.92, 0.92), metallic=0.08, roughness=0.34, coat=0.28,
        albedo_tex="holz_cab_decal.png",
    )
    mat_crane_decal = make_pbr_mat(
        "Decal_Epsilon_Crane", (0.85, 0.12, 0.10), metallic=0.14, roughness=0.30, coat=0.30,
        albedo_tex="holz_crane_decal.png",
    )
    mat_crane_red = make_pbr_mat("Crane_Epsilon_Red", (0.64, 0.055, 0.045), metallic=0.26, roughness=0.32, coat=0.35)
    mat_stanchion_alu = make_pbr_mat("ExTe_Stanchion_Alu", (0.68, 0.71, 0.75), metallic=0.82, roughness=0.28)
    mat_reflector_red = make_pbr_mat("Reflector_Triangle_Red", (0.82, 0.04, 0.03), metallic=0.12, roughness=0.12, coat=0.90, emission=(0.65, 0.03, 0.02), emission_strength=0.30)
    mat_hyd_oil = make_pbr_mat("Hydraulic_Tank_Anthracite", (0.09, 0.10, 0.115), metallic=0.58, roughness=0.44)
    mat_cab_dark = make_pbr_mat("Cab_Anthracite_Lower", (0.075, 0.082, 0.092), metallic=0.22, roughness=0.52)

    # =========================================================================
    # 1. HEAVY TWIN-RAIL LADDER CHASSIS, 3 LIVE PORTAL AXLES, BOGIE & TANKS
    # =========================================================================
    for sx in (-0.46, 0.46):
        st = "R" if sx > 0 else "L"
        add_box(f"Chassis_Rail_{st}", (sx, -0.02, Z_FRAME), (0.14, L - 0.30, 0.25), mats["steel"], bevel=0.014)
        # Tandem walking-beam bogie leaf spring pack bridging middle & rear axles
        add_box(f"Bogie_LeafPack_{st}", (sx * 1.18, -1.825, WR + 0.19), (0.12, 1.56, 0.14), mats["steel"], bevel=0.012)
        add_cyl(f"Bogie_PivotTrunnion_{st}", (sx * 1.18, -1.825, WR + 0.16), 0.105, 0.18, mat_crane_red, segs=14, axis="X", bevel=0.010)
        add_tube_path(f"Bogie_TorqueRod_M{st}", [(sx * 0.95, -1.825, WR + 0.28), (sx * 0.95, -1.15, WR + 0.12)], 0.023, mats["steel_bright"], segs=8)
        add_tube_path(f"Bogie_TorqueRod_R{st}", [(sx * 0.95, -1.825, WR + 0.28), (sx * 0.95, -2.50, WR + 0.12)], 0.023, mats["steel_bright"], segs=8)

    for cy in (Y_REAR + 0.26, -2.50, -1.82, -1.15, -0.25, 0.70, 1.50, 2.20, Y_FRONT - 0.42):
        add_box(f"Chassis_Cross_{int((cy + 5) * 10)}", (0.0, cy, Z_FRAME), (1.06, 0.12, 0.17), mats["steel"], bevel=0.010)

    for pL, pR, ay, is_steer in AXLES:
        add_cyl(f"Axle_Tube_{pL}", (0.0, ay, WR), 0.090, W - 0.56, mats["steel"], segs=16, axis="X")
        add_cyl(f"Diff_Housing_{pL}", (0.0, ay, WR), 0.205, 0.34, mats["steel"], segs=18, axis="Y", bevel=0.040)
        for sx in (-1.0, 1.0):
            add_box(f"Portal_DropBox_{pL}_{'R' if sx > 0 else 'L'}", (sx * 0.76, ay, WR + 0.04), (0.14, 0.18, 0.24), mats["steel"], bevel=0.014)
        if is_steer:
            for sx in (-0.54, 0.54):
                st = "R" if sx > 0 else "L"
                add_coil_spring(f"Front_Coil_{st}", sx, ay, WR + 0.08, WR + 0.42, 0.080, 0.015, 5.5, mat_crane_red)
                add_cyl(f"Front_Shock_{st}", (sx * 1.24, ay - 0.16, WR + 0.26), 0.032, 0.36, mats["yellow_accent"], segs=12, axis="Z", bevel=0.005)
            add_tube_path("Front_TieRod", [(-0.82, ay - 0.18, WR + 0.02), (0.82, ay - 0.18, WR + 0.02)], 0.024, mats["steel_bright"], segs=8)

    # Central heavy transfer case + 3 visible steel driveshafts
    add_box("Transfer_Case_6x6", (0.0, 0.55, Z_FRAME - 0.10), (0.48, 0.62, 0.36), mats["engine_alu"], bevel=0.026)
    add_tube_path("Driveshaft_Front", [(0.0, 0.84, Z_FRAME - 0.12), (0.0, 2.04, WR + 0.04)], 0.044, mats["steel"], segs=10)
    add_tube_path("Driveshaft_Mid", [(0.0, 0.24, Z_FRAME - 0.12), (0.0, -0.98, WR + 0.04)], 0.046, mats["steel"], segs=10)
    add_tube_path("Driveshaft_Rear", [(0.0, -1.32, WR + 0.10), (0.0, -2.34, WR + 0.06)], 0.042, mats["steel"], segs=10)

    # Stepped brushed-aluminum 350L diesel tank (right), hydraulic oil tank, wheel chocks & left steel toolbox + air tanks!
    add_box("FuelTank_Right", (HW - 0.34, 0.26, Z_FRAME - 0.10), (0.48, 1.10, 0.44), mats["steel_bright"], bevel=0.028, segs=2)
    add_box("FuelTank_StepTread", (HW - 0.10, 0.26, Z_FRAME - 0.10), (0.04, 0.82, 0.14), mats["diamond_plate"], bevel=0.005)
    add_cyl("FuelTank_Cap", (HW - 0.24, 0.64, Z_FRAME + 0.14), 0.044, 0.055, mats["chrome"], segs=14, axis="Z", bevel=0.006)
    for sy in (-0.12, 0.26, 0.64):
        add_box(f"FuelTank_Strap_{int((sy + 2) * 10)}", (HW - 0.34, sy, Z_FRAME - 0.10), (0.50, 0.040, 0.46), mats["dark_trim"], bevel=0.004)

    # Under-frame yellow forestry wheel chocks (Unterlegkeile) in steel bracket on right flank
    for k, wy in enumerate((-0.42, -0.62)):
        add_box(f"WheelChock_R_{k}", (HW - 0.18, wy, Z_FRAME - 0.14), (0.16, 0.14, 0.18), mats["yellow_accent"], rot=(0.28, 0, 0), bevel=0.008)

    # Left flank: heavy steel forestry toolbox (chains/wedges/saws) + battery box + twin air-brake tanks
    add_box("Forestry_Toolbox_L", (-HW + 0.32, 0.42, Z_FRAME - 0.08), (0.46, 0.72, 0.42), mat_hyd_oil, bevel=0.018)
    add_box("Forestry_Toolbox_Latch", (-HW + 0.085, 0.42, Z_FRAME - 0.06), (0.022, 0.12, 0.08), mats["chrome"], bevel=0.004)
    for az in (Z_FRAME - 0.20, Z_FRAME + 0.02):
        add_cyl(f"AirBrake_Tank_{int(az * 100)}", (-HW + 0.36, -0.26, az), 0.102, 0.62, mats["steel"], segs=16, axis="Y", bevel=0.020)

    # Side underrun protection bars (Seitenunterfahrschutz) + 3 amber LED side-marker lamps per flank
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"SideUnderrun_Rail_{st}", (sx * (HW - 0.05), 0.18, Z_FRAME - 0.36), (0.04, 1.56, 0.085), mats["steel_bright"], bevel=0.008)
        for my in (0.72, -0.18, -3.02):
            add_box(f"SideMarker_{st}_{int((my + 5) * 10)}", (sx * (HW - 0.02), my, Z_FRAME + 0.16), (0.025, 0.10, 0.042), mats["amber"], bevel=0.005)

    # Contoured wrap-around steel & ribbed tandem wheel mudguards (Kotfluegel) + heavy rubber mudflaps!
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # Front wheel arch surround + heavy rubber fender lip
        add_tube_path(
            f"Fender_FrontArch_{st}",
            [(sx * (HW - 0.12), 2.86, WR + 0.18), (sx * (HW - 0.12), 2.68, WR + 0.56),
             (sx * (HW - 0.12), 2.20, WR + 0.64), (sx * (HW - 0.12), 1.72, WR + 0.56),
             (sx * (HW - 0.12), 1.54, WR + 0.18)],
            0.030, mat_cab_dark, segs=8,
        )
        add_box(f"Fender_Front_{st}", (sx * (HW - 0.11), 2.20, WR + 0.60), (0.48, 1.22, 0.052), mat_cab_dark, bevel=0.015)
        add_box(f"Mudflap_Front_{st}", (sx * HX_WHEEL, 1.54, 0.48), (0.42, 0.024, 0.48), mats["rubber_seal"], bevel=0.005)
        # Tandem heavy checkered steel mudguards over ML & RL axles with sloped drops & anti-spray mudflaps
        add_box(f"Fender_Tandem_{st}", (sx * (HW - 0.11), -1.825, WR + 0.61), (0.48, 2.58, 0.050), mats["diamond_plate"], bevel=0.012)
        add_box(f"Fender_TandemLip_{st}", (sx * (HW + 0.12), -1.825, WR + 0.58), (0.028, 2.58, 0.085), mat_cab_dark, bevel=0.006)
        add_box(f"Fender_TandemDropF_{st}", (sx * (HW - 0.11), -0.54, WR + 0.36), (0.48, 0.048, 0.50), mat_cab_dark, rot=(0.34, 0, 0), bevel=0.010)
        add_box(f"Fender_TandemDropR_{st}", (sx * (HW - 0.11), -3.11, WR + 0.36), (0.48, 0.048, 0.50), mat_cab_dark, rot=(-0.34, 0, 0), bevel=0.010)
        add_box(f"Mudflap_Rear_{st}", (sx * HX_WHEEL, -3.19, 0.44), (0.44, 0.026, 0.48), mats["rubber_seal"], bevel=0.005)

    # =========================================================================
    # 2. SCULPTED EUROPEAN 6x6 FORESTRY CAB, LIVERY, VISOR, MIRRORS & STACKS
    # =========================================================================
    y_cab_f = Y_FRONT - 0.18   # +3.245
    cab_len = 2.250
    y_cab_r = y_cab_f - cab_len  # +0.995
    z_cab_top = Z_CAB_FLOOR + 1.58  # 2.740
    y_cab_mid = 0.5 * (y_cab_f + y_cab_r)

    add_box("Cab_Floor", (0.0, y_cab_mid, Z_CAB_FLOOR), (W - 0.14, cab_len, 0.12), mats["interior"], bevel=0.014)
    # Lower anthracite protective steel cab skirt / rocker trim wrapping cab nose & flanks
    add_box("Cab_LowerSkirt_Front", (0.0, y_cab_f - 0.08, Z_CAB_FLOOR + 0.08), (W - 0.14, 0.36, 0.22), mat_cab_dark, bevel=0.018)

    # Sculpted chamfered front nose hood/mask loft with cleaner faceted European KAT1/TGS shoulder
    nose_secs = []
    for x_off in (-HW + 0.05, -HW + 0.14, -0.82, 0.0, +0.82, +HW - 0.14, +HW - 0.05):
        tuck = 0.075 if abs(x_off) > 1.06 else (0.025 if abs(x_off) > 0.90 else 0.0)
        nose_secs.append([
            (x_off, y_cab_f - 0.36, Z_CAB_FLOOR + 0.14),
            (x_off, y_cab_f + 0.03 - tuck, Z_CAB_FLOOR + 0.18),
            (x_off, y_cab_f + 0.07 - tuck, Z_CAB_FLOOR + 0.58),
            (x_off, y_cab_f - 0.03 - tuck, Z_CAB_FLOOR + 0.89),
            (x_off, y_cab_f - 0.36, Z_CAB_FLOOR + 0.89),
        ])
    add_loft_sections("Cab_SculptedNose", nose_secs, mats["paint"], smooth=True, edge_split_deg=32.0, uv_scale=0.65)
    # Front cowl panel crease & corner aero air-deflector gills
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        for gi in range(3):
            add_box(f"Cab_CornerGill_{st}_{gi}", (sx * 0.96, y_cab_f + 0.025, Z_CAB_FLOOR + 0.34 + gi * 0.11), (0.14, 0.035, 0.032), mat_cab_dark, rot=(0, 0, sx * -0.25), bevel=0.005)
        # Windshield bottom access grab handles
        add_tube_path(f"Cab_FrontGrab_{st}", [(sx * 0.44, y_cab_f + 0.03, Z_CAB_FLOOR + 0.78), (sx * 0.44, y_cab_f + 0.08, Z_CAB_FLOOR + 0.78), (sx * 0.76, y_cab_f + 0.08, Z_CAB_FLOOR + 0.78), (sx * 0.76, y_cab_f + 0.03, Z_CAB_FLOOR + 0.78)], 0.011, mat_cab_dark, segs=8)

    add_box("Cab_RearWall", (0.0, y_cab_r + 0.08, Z_CAB_FLOOR + 0.78), (W - 0.10, 0.14, 1.56), mats["paint"], bevel=0.022)
    for kz in range(4):
        add_box(f"Cab_RearRib_{kz}", (0.0, y_cab_r + 0.005, Z_CAB_FLOOR + 0.25 + kz * 0.18), (1.92, 0.025, 0.045), mats["paint"], bevel=0.005)
    add_box("Cab_RearWindowSeal", (0.0, y_cab_r + 0.008, Z_CAB_FLOOR + 1.18), (1.04, 0.042, 0.44), mats["rubber_seal"], bevel=0.008)
    add_box("Cab_RearWindow", (0.0, y_cab_r + 0.006, Z_CAB_FLOOR + 1.18), (0.96, 0.035, 0.36), mats["glass_tint"])

    # Chamfered cab roof + armored roof hatch + roof grab rails + chrome air horns + LED beacon rack
    roof_secs = []
    for yy in (y_cab_r + 0.04, y_cab_r + 0.55, y_cab_mid, y_cab_f - 0.42, y_cab_f - 0.20):
        roof_secs.append([
            (-HW + 0.06, yy, z_cab_top - 0.08),
            (-HW + 0.16, yy, z_cab_top + 0.02),
            ( 0.00,      yy, z_cab_top + 0.058),
            (+HW - 0.16, yy, z_cab_top + 0.02),
            (+HW - 0.06, yy, z_cab_top - 0.08),
        ])
    add_loft_sections("Cab_Roof_Chamfered", roof_secs, mats["paint"], smooth=True, edge_split_deg=32.0, uv_scale=0.65)
    add_cyl("Cab_RoofHatch", (0.40, y_cab_mid - 0.12, z_cab_top + 0.068), 0.28, 0.065, mat_cab_dark, segs=18, axis="Z", bevel=0.012)
    for sx in (-0.54, 0.54):
        add_cyl(f"Cab_AirHorn_{'R' if sx > 0 else 'L'}", (sx, y_cab_f - 0.66, z_cab_top + 0.095), 0.045, 0.44, mats["chrome"], segs=14, axis="Y", r2=0.015, bevel=0.007)

    # Heavy recessed slatted radiator grille + brushed chrome FORST 6x6 badge bar
    add_box("Front_Grille_Frame", (0.0, y_cab_f + 0.055, Z_CAB_FLOOR + 0.45), (1.58, 0.065, 0.52), mat_cab_dark, bevel=0.016)
    add_box("Front_Grille_Mesh", (0.0, y_cab_f + 0.045, Z_CAB_FLOOR + 0.45), (1.46, 0.030, 0.43), mats["radiator"])
    for k in range(6):
        add_box(f"Front_Grille_Slat_{k}", (0.0, y_cab_f + 0.084, Z_CAB_FLOOR + 0.28 + k * 0.068), (1.46, 0.028, 0.020), mats["steel"], bevel=0.004)
    add_box("Front_BadgeBar_Back", (0.0, y_cab_f + 0.094, Z_CAB_FLOOR + 0.48), (0.68, 0.020, 0.072), mat_cab_dark, bevel=0.005)
    add_box("Front_BadgeBar_Chrome", (0.0, y_cab_f + 0.104, Z_CAB_FLOOR + 0.48), (0.62, 0.014, 0.042), mats["chrome"], bevel=0.004)

    # Split windshield with heavy rubber gasket, center mullion & pantograph truck wipers
    add_box("Windscreen_Seal", (0.0, y_cab_f - 0.155, Z_CAB_FLOOR + 1.18), (W - 0.26, 0.060, 0.67), mats["rubber_seal"], rot=(+0.15, 0, 0), bevel=0.010)
    add_box("Windscreen_Glass", (0.0, y_cab_f - 0.152, Z_CAB_FLOOR + 1.18), (W - 0.35, 0.022, 0.59), mats["glass"], rot=(+0.15, 0, 0))
    add_box("Windscreen_CenterBar", (0.0, y_cab_f - 0.145, Z_CAB_FLOOR + 1.18), (0.048, 0.046, 0.63), mat_cab_dark, rot=(+0.15, 0, 0))
    for wx in (-0.54, 0.22):
        add_tube_path(f"WiperArm_{'R' if wx > 0 else 'L'}", [(wx, y_cab_f - 0.04, Z_CAB_FLOOR + 0.90), (wx + 0.22, y_cab_f - 0.11, Z_CAB_FLOOR + 1.13), (wx + 0.44, y_cab_f - 0.12, Z_CAB_FLOOR + 1.17)], 0.010, mats["dark_trim"], segs=6)
        add_box(f"WiperBlade_{'R' if wx > 0 else 'L'}", (wx + 0.36, y_cab_f - 0.125, Z_CAB_FLOOR + 1.16), (0.44, 0.014, 0.016), mats["rubber_seal"], rot=(0.15, 0.12, 0))

    # Aerodynamic steel sun visor + 5 amber clearance lamps + forestry branch guard rack & twin caged beacons!
    add_box("Cab_SunVisor", (0.0, y_cab_f - 0.01, z_cab_top - 0.04), (W - 0.20, 0.32, 0.065), mat_cab_dark, rot=(0.24, 0, 0), bevel=0.014, segs=2)
    for k in range(5):
        mx = -0.78 + k * 0.39
        add_box(f"Roof_ClearanceLamp_{k}", (mx, y_cab_f + 0.09, z_cab_top - 0.01), (0.082, 0.040, 0.034), mats["amber"], bevel=0.007)
    add_tube_path("Roof_BeaconRack", [(-0.92, y_cab_f - 0.44, z_cab_top + 0.04), (-0.86, y_cab_f - 0.44, z_cab_top + 0.11), (0.86, y_cab_f - 0.44, z_cab_top + 0.11), (0.92, y_cab_f - 0.44, z_cab_top + 0.04)], 0.018, mats["steel"], segs=8)
    for sx in (-0.76, 0.76):
        st = "R" if sx > 0 else "L"
        add_cyl(f"Roof_BeaconBase_{st}", (sx, y_cab_f - 0.44, z_cab_top + 0.13), 0.080, 0.055, mats["dark_trim"], segs=16, axis="Z", bevel=0.008)
        add_cyl(f"Roof_BeaconDome_{st}", (sx, y_cab_f - 0.44, z_cab_top + 0.22), 0.070, 0.135, mats["amber"], segs=18, axis="Z", r2=0.056, bevel=0.020)
        add_cyl(f"Roof_BeaconGuard_{st}", (sx, y_cab_f - 0.44, z_cab_top + 0.21), 0.094, 0.014, mats["steel"], segs=14, axis="Z")

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"Cab_APillar_{st}", (sx * (HW - 0.09), y_cab_f - 0.16, Z_CAB_FLOOR + 1.18), (0.13, 0.15, 0.76), mats["paint"], rot=(+0.15, 0, 0), bevel=0.015)
        add_box(f"Cab_RearSide_{st}", (sx * (HW - 0.09), y_cab_r + 0.42, Z_CAB_FLOOR + 0.78), (0.14, 0.68, 1.50), mats["paint"], bevel=0.016)
        add_box(f"Cab_RearSideLower_{st}", (sx * (HW - 0.08), y_cab_r + 0.42, Z_CAB_FLOOR + 0.08), (0.15, 0.68, 0.22), mat_cab_dark, bevel=0.010)
        add_box(f"Cab_RearSideGlassSeal_{st}", (sx * (HW - 0.04), y_cab_r + 0.42, Z_CAB_FLOOR + 1.16), (0.04, 0.42, 0.50), mats["rubber_seal"], bevel=0.006)
        add_box(f"Cab_RearSideGlass_{st}", (sx * (HW - 0.032), y_cab_r + 0.42, Z_CAB_FLOOR + 1.16), (0.03, 0.36, 0.44), mats["glass_tint"])
        add_tube_path(
            f"Cab_EntryGrab_{st}",
            [(sx * (HW + 0.01), y_cab_r + 0.68, Z_CAB_FLOOR + 0.20), (sx * (HW + 0.065), y_cab_r + 0.68, Z_CAB_FLOOR + 0.25),
             (sx * (HW + 0.065), y_cab_r + 0.68, Z_CAB_FLOOR + 0.88), (sx * (HW + 0.01), y_cab_r + 0.68, Z_CAB_FLOOR + 0.92)],
            0.015, mats["steel_bright"], segs=8,
        )
        # Serrated diamond-plate 2-step entry ladder with rubber hang straps
        for sz_i, sz in enumerate((Z_CAB_FLOOR - 0.26, Z_CAB_FLOOR - 0.54)):
            add_box(f"Cab_Step_{st}_{sz_i}", (sx * (HW - 0.04), y_cab_f - 0.84, sz), (0.18, 0.56, 0.042), mats["diamond_plate"], bevel=0.007)
        add_box(f"Cab_StepStrutF_{st}", (sx * (HW - 0.04), y_cab_f - 0.58, Z_CAB_FLOOR - 0.40), (0.032, 0.032, 0.38), mats["steel"])
        add_box(f"Cab_StepStrutR_{st}", (sx * (HW - 0.04), y_cab_f - 1.10, Z_CAB_FLOOR - 0.40), (0.032, 0.032, 0.38), mats["steel"])

    # Heavy Steel Front Bumper + Wrap-Around Forestry Bullbar + Winch + Crystal Headlights + Stone Guards!
    add_box("Bumper_Front_HD", (0.0, Y_FRONT - 0.02, Z_FRAME + 0.06), (W + 0.08, 0.38, 0.36), mat_cab_dark, bevel=0.020, segs=2)
    add_box("Front_Skidplate_HD", (0.0, Y_FRONT - 0.22, Z_FRAME - 0.20), (1.14, 0.64, 0.048), mats["diamond_plate"], rot=(0.40, 0, 0), bevel=0.007)
    add_winch_assembly("Winch_Front_6x6", (0.0, Y_FRONT + 0.08, Z_FRAME + 0.12), 0.56, 0.102, mats)
    add_box("Plate_Holder_Front", (0.0, Y_FRONT + 0.18, Z_FRAME - 0.04), (0.52, 0.018, 0.12), mats["dark_trim"], bevel=0.004)
    add_decal_quad("Plate_Front_KSOR606", (0.0, Y_FRONT + 0.194, Z_FRAME - 0.04), 0.50, 0.108, (0, 1, 0), mat_plate)
    # Heavy wrap-around tubular forestry bullbar protecting grille & corners
    add_tube_path(
        "Bullbar_MainFrame",
        [(-0.80, Y_FRONT + 0.12, Z_FRAME + 0.22), (-0.74, Y_FRONT + 0.12, Z_CAB_FLOOR + 0.80),
         ( 0.74, Y_FRONT + 0.12, Z_CAB_FLOOR + 0.80), ( 0.80, Y_FRONT + 0.12, Z_FRAME + 0.22)],
        0.038, mats["steel"], segs=12,
    )
    for bz in (Z_CAB_FLOOR + 0.24, Z_CAB_FLOOR + 0.52):
        add_cyl(f"Bullbar_Cross_{int(bz * 100)}", (0.0, Y_FRONT + 0.12, bz), 0.026, 1.52, mats["steel"], segs=10, axis="X")
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_d_shackle(f"TowShackle_F{st}", (sx * 0.66, Y_FRONT + 0.19, Z_FRAME + 0.06), mats, scale=1.35)
        add_decal_quad(f"Bumper_Chevron_{st}", (sx * 1.05, Y_FRONT + 0.175, Z_FRAME + 0.06), 0.25, 0.24, (0, 1, 0), mats["chevron_rw"])
        # Exact Headlight_L/R coordinates preserved!
        hx = sx * 0.843
        add_cyl(f"Headlight_Pod_{st}", (hx, Y_FRONT - 0.02, Z_FRAME + 0.06), 0.125, 0.12, mats["dark_trim"], segs=18, axis="Y", bevel=0.010)
        add_round_lamp_disc(f"Headlight_{st}", (hx, Y_FRONT + 0.042, Z_FRAME + 0.06), 0.110, (0, 1, 0), mats["headlight_crystal"], segs=20)
        for gi in (-1, 0, 1):
            add_cyl(f"Headlight_Grid_{st}_{gi + 1}", (hx, Y_FRONT + 0.075, Z_FRAME + 0.06 + gi * 0.052), 0.007, 0.25, mats["steel"], segs=6, axis="X")
        add_box(f"Front_TurnLamp_{st}", (sx * 1.06, Y_FRONT + 0.02, Z_FRAME + 0.18), (0.14, 0.06, 0.065), mats["amber"], bevel=0.007)

    # Vertical Chrome Exhaust Stack with Perforated Heat Shield (Left) & Cyclone Snorkel (Right)
    ex_x, ex_y = -HW + 0.24, y_cab_r - 0.14
    add_cyl("Exhaust_Stack_Inner", (ex_x, ex_y, z_cab_top - 0.22), 0.055, 2.25, mats["chrome"], segs=14, axis="Z")
    add_cyl("Exhaust_CurvedTip", (ex_x, ex_y - 0.04, z_cab_top + 0.92), 0.055, 0.16, mats["chrome"], segs=14, axis="Z", rot=(0.55, 0, 0))
    add_cyl("Exhaust_HeatShield", (ex_x, ex_y, z_cab_top - 0.30), 0.088, 1.38, mats["diamond_plate"], segs=16, axis="Z", bevel=0.007)
    for hz in (z_cab_top - 0.85, z_cab_top - 0.30, z_cab_top + 0.25):
        add_cyl(f"Exhaust_Clamp_{int(hz * 100)}", (ex_x, ex_y, hz), 0.094, 0.030, mats["steel"], segs=14, axis="Z")

    sn_x, sn_y = +HW - 0.24, y_cab_r - 0.15
    add_cyl("AirFilter_Canister", (sn_x, sn_y, Z_CAB_FLOOR + 0.56), 0.172, 0.62, mat_cab_dark, segs=18, axis="Z", bevel=0.020)
    add_cyl("Snorkel_Stack_R", (sn_x, sn_y, z_cab_top - 0.12), 0.070, 1.48, mat_cab_dark, segs=14, axis="Z")
    add_cyl("Snorkel_CycloneCap", (sn_x, sn_y, z_cab_top + 0.66), 0.142, 0.16, mat_cab_dark, segs=16, axis="Z", bevel=0.018)

    # =========================================================================
    # 3. OPEN FORESTRY SUB-FRAME, HEAVY HEADBOARD, EXTE STANCHIONS & 14 TIMBER LOGS!
    # =========================================================================
    bed_f = y_cab_r - 0.24   # +0.755
    bed_r = Y_REAR + 0.08    # -3.345
    bed_l = bed_f - bed_r    # 4.100
    bed_mid = 0.5 * (bed_f + bed_r)  # -1.295
    z_bed = Z_FRAME + 0.28   # 1.180

    # Authentic open European forestry twin-beam sub-frame (Hilfsrahmen) + central diamond-plate spine catwalk
    for sx in (-0.46, 0.46):
        st = "R" if sx > 0 else "L"
        add_box(f"Subframe_Beam_{st}", (sx, bed_mid, z_bed - 0.02), (0.16, bed_l, 0.18), mat_hyd_oil, bevel=0.012)
        add_box(f"Subframe_FlangeTop_{st}", (sx, bed_mid, z_bed + 0.075), (0.20, bed_l, 0.028), mats["steel"], bevel=0.005)
    add_box("Subframe_CenterCatwalk", (0.0, bed_mid, z_bed + 0.068), (0.76, bed_l - 0.12, 0.032), mats["diamond_plate"], bevel=0.006, uv_scale=0.7)
    # Front crane mounting deck apron (behind cab headboard)
    add_box("Crane_MountDeck", (0.0, bed_f - 0.38, z_bed + 0.04), (W - 0.08, 0.78, 0.12), mats["diamond_plate"], bevel=0.012, uv_scale=0.6)

    # Heavy Tubular & Louvered Cab Protection Bulkhead (Stirnwand / Schutzgitter) + 4 LED Work Floodlights!
    hb_y = bed_f - 0.05
    add_box("Headboard_BaseBeam", (0.0, hb_y, z_bed + 0.16), (W - 0.10, 0.12, 0.16), mat_hyd_oil, bevel=0.012)
    add_box("Headboard_TopBeam", (0.0, hb_y, z_bed + 1.54), (W - 0.12, 0.10, 0.11), mat_hyd_oil, bevel=0.012)
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"Headboard_OuterPost_{st}", (sx * (HW - 0.10), hb_y, z_bed + 0.85), (0.10, 0.11, 1.44), mat_hyd_oil, bevel=0.010)
        add_box(f"Headboard_MidPost_{st}", (sx * 0.48, hb_y, z_bed + 0.85), (0.075, 0.09, 1.38), mat_hyd_oil, bevel=0.008)
        # Diagonal reinforcement struts bracing headboard to sub-frame
        add_tapered_box(f"Headboard_Brace_{st}", (sx * (HW - 0.12), hb_y, z_bed + 1.15), (sx * (HW - 0.12), hb_y - 0.42, z_bed + 0.12), 0.06, 0.07, 0.06, 0.07, mat_hyd_oil)
    for k in range(7):
        add_box(f"Headboard_GuardBar_{k}", (0.0, hb_y, z_bed + 0.34 + k * 0.175), (W - 0.24, 0.045, 0.036), mats["steel"], bevel=0.005)
    add_box("Headboard_MeshPlate", (0.0, hb_y + 0.022, z_bed + 0.86), (W - 0.28, 0.018, 1.24), mats["radiator"])
    # 4 Rear-facing high-output forestry LED work floodlights on headboard crown
    for wx in (-0.82, -0.32, +0.32, +0.82):
        add_box(f"WorkFlood_Housing_{int((wx + 1) * 100)}", (wx, hb_y - 0.08, z_bed + 1.63), (0.14, 0.075, 0.10), mats["dark_trim"], bevel=0.010)
        add_box(f"WorkFlood_Lens_{int((wx + 1) * 100)}", (wx, hb_y - 0.122, z_bed + 1.63), (0.11, 0.014, 0.074), mats["headlight_led"])

    # 3 Heavy ExTe D10 Timber Bolsters (Schemel) & 6 Tapered Stanchions (Rungen) with Serrated Log Teeth!
    bolster_ys = (bed_f - 1.14, bed_f - 2.30, bed_r + 0.56)  # (-0.385, -1.545, -2.785)
    z_bolster_top = z_bed + 0.19  # 1.370 (bottom logs seat onto teeth right at z ~ 1.39!)
    for bi, by in enumerate(bolster_ys):
        tag_b = f"{bi}"
        add_box(f"ExTe_BolsterCross_{tag_b}", (0.0, by, z_bed + 0.12), (W - 0.08, 0.17, 0.15), mat_crane_red, bevel=0.012)
        # Heavy U-bolt frame clamp brackets tying bolster to twin I-beams
        for sx in (-0.46, 0.46):
            add_box(f"ExTe_FrameClamp_{tag_b}_{'R' if sx > 0 else 'L'}", (sx, by, z_bed + 0.04), (0.24, 0.21, 0.14), mats["steel"], bevel=0.008)
        # 11 sharp serrated steel anti-slip log grip teeth (Zahnleiste)
        for ti in range(11):
            tx = -0.90 + ti * 0.18
            add_box(f"ExTe_Tooth_{tag_b}_{ti}", (tx, by, z_bolster_top + 0.020), (0.042, 0.045, 0.042), mats["steel_bright"], rot=(0, math.pi * 0.25, 0))
        for sx in (-1.0, 1.0):
            st = "R" if sx > 0 else "L"
            px = sx * (HW - 0.11)
            # Red bolted ExTe D10 tapered lower socket + angled reinforcement gusset
            add_tapered_box(f"ExTe_Socket_{tag_b}_{st}", (px, by, z_bed + 0.14), (px, by, z_bed + 0.88), 0.135, 0.145, 0.110, 0.120, mat_crane_red)
            add_box(f"ExTe_Collar_{tag_b}_{st}", (px, by, z_bed + 0.88), (0.126, 0.136, 0.048), mats["steel"], bevel=0.006)
            add_tapered_box(f"ExTe_Gusset_{tag_b}_{st}", (sx * (HW - 0.26), by, z_bed + 0.19), (sx * (HW - 0.15), by, z_bed + 0.44), 0.09, 0.11, 0.08, 0.10, mat_crane_red)
            # Brushed aluminum tapered upper telescopic stake (Runge)
            add_tapered_box(f"ExTe_PostAlu_{tag_b}_{st}", (px, by, z_bed + 0.88), (px, by, z_bed + 1.66), 0.098, 0.106, 0.072, 0.078, mat_stanchion_alu)
            # High-visibility orange-red/white safety tip collar & beveled cap
            add_box(f"ExTe_TipRefl_{tag_b}_{st}", (px, by, z_bed + 1.56), (0.084, 0.090, 0.16), mats["chevron_rw"], bevel=0.004)
            add_box(f"ExTe_TipCap_{tag_b}_{st}", (px, by, z_bed + 1.67), (0.076, 0.082, 0.036), mats["orange_rescue"], bevel=0.008)

    # =========================================================================
    # 4. 14 PHOTOREALISTIC ORGANICALLY PACKED SPRUCE & PINE TIMBER LOGS!
    #    Exact circle-saddle placement so EVERY log rests solidly with ZERO gaps!
    # =========================================================================
    # Tier 0: 4 heavy bottom butt logs resting solidly on ExTe serrated teeth
    # Format: (lx, r_butt, r_tip, y_center, length, seed, bark_mat_idx, end_quad, flip_taper, yaw_deg)
    # Logs sit cleanly behind crane pedestal (y <= +0.02) to staggered natural rear cut ends (y >= -3.48)!
    logs_meta = []

    def add_log_entry(idx, lx, cz, rb, rt, yc, llen, sd, bark_idx, eq, flip, yaw_deg):
        bmat = mat_pine_bark if bark_idx == 0 else mat_spruce_debark
        add_organic_timber_log(
            f"Cargo_TimberLog_{idx:02d}", lx, yc, cz, rb, rt, llen, sd,
            bmat, mat_endgrain, end_quad=eq, flip_taper=flip, yaw_rad=math.radians(yaw_deg),
        )
        logs_meta.append({"cx": lx, "cz": cz, "rb": rb, "rt": rt, "cy": yc, "len": llen, "flip": flip})

    def settle_z(lx, r_mid, supports, min_z):
        """Place log center Z cleanly in the physical contact saddle of supporting lower logs."""
        z_best = min_z
        for si in supports:
            s = logs_meta[si]
            rs = 0.5 * (s["rb"] + s["rt"])
            dx = lx - s["cx"]
            # Bark compression overlap of 14mm gives natural snug timber contact
            rsum = max(0.05, r_mid + rs - 0.014)
            if abs(dx) < rsum:
                z_cand = s["cz"] + math.sqrt(rsum * rsum - dx * dx)
                if z_cand > z_best:
                    z_best = z_cand
        return z_best

    # Tier 0 (4 heavy bottom logs across x in [-0.75..+0.75], resting directly on bolster teeth at z_bolster_top)
    t0_specs = [
        (-0.74, 0.228, 0.194, -1.70, 3.36, 11, 1, (0, 0), False, +0.4),
        (-0.26, 0.244, 0.208, -1.74, 3.52, 23, 0, (1, 0), True,  -0.3),
        (+0.24, 0.236, 0.200, -1.67, 3.30, 37, 1, (0, 1), False, +0.5),
        (+0.73, 0.222, 0.188, -1.72, 3.44, 41, 0, (1, 1), True,  -0.4),
    ]
    for i, (lx, rb, rt, yc, llen, sd, bi_m, eq, fl, yd) in enumerate(t0_specs):
        rm = 0.5 * (rb + rt)
        cz = z_bolster_top + rm + 0.006
        add_log_entry(i, lx, cz, rb, rt, yc, llen, sd, bi_m, eq, fl, yd)

    # Tier 1 (4 logs nestled cleanly into Tier 0 saddles + outer stanchion pockets)
    t1_specs = [
        (-0.80, 0.176, 0.152, -1.65, 3.24, 53, 0, (1, 1), False, -0.6, [0]),
        (-0.46, 0.214, 0.182, -1.75, 3.48, 61, 1, (0, 1), True,  +0.3, [0, 1]),
        (-0.01, 0.224, 0.190, -1.69, 3.38, 73, 0, (0, 0), False, -0.4, [1, 2]),
        (+0.47, 0.210, 0.178, -1.73, 3.46, 83, 1, (1, 0), True,  +0.5, [2, 3]),
    ]
    for k, (lx, rb, rt, yc, llen, sd, bi_m, eq, fl, yd, sup) in enumerate(t1_specs):
        rm = 0.5 * (rb + rt)
        cz = settle_z(lx, rm, sup, z_bolster_top + rm)
        add_log_entry(4 + k, lx, cz, rb, rt, yc, llen, sd, bi_m, eq, fl, yd)

    # Tier 2 (4 varied medium logs nestled cleanly into Tier 1 saddles & right stanchion pocket)
    t2_specs = [
        (-0.66, 0.184, 0.158, -1.71, 3.34, 97,  1, (1, 0), True,  +0.4, [4, 5]),
        (-0.24, 0.202, 0.172, -1.76, 3.54, 107, 0, (1, 1), False, -0.3, [5, 6]),
        (+0.22, 0.196, 0.168, -1.66, 3.28, 113, 1, (0, 0), True,  +0.6, [6, 7]),
        (+0.75, 0.180, 0.154, -1.70, 3.36, 127, 0, (0, 1), False, -0.5, [3, 7]),
    ]
    for k, (lx, rb, rt, yc, llen, sd, bi_m, eq, fl, yd, sup) in enumerate(t2_specs):
        rm = 0.5 * (rb + rt)
        cz = settle_z(lx, rm, sup, z_bolster_top + rm)
        add_log_entry(8 + k, lx, cz, rb, rt, yc, llen, sd, bi_m, eq, fl, yd)

    # Tier 3 (2 upper crown logs — top crown log #13 sits directly inside Palfinger grapple jaws!)
    t3_specs = [
        (-0.44, 0.172, 0.148, -1.68, 3.32, 139, 0, (0, 1), False, +0.4, [8, 9]),
        (+0.02, 0.184, 0.158, -1.72, 3.44, 151, 1, (0, 0), True,  -0.2, [9, 10]),
    ]
    for k, (lx, rb, rt, yc, llen, sd, bi_m, eq, fl, yd, sup) in enumerate(t3_specs):
        rm = 0.5 * (rb + rt)
        cz = settle_z(lx, rm, sup, z_bolster_top + rm)
        add_log_entry(12 + k, lx, cz, rb, rt, yc, llen, sd, bi_m, eq, fl, yd)

    # Contoured High-Vis Orange Woven Forestry Lashing Straps (Spanngurte) + Ratchet Winches on Front & Rear Bolsters
    # PLUS Genuine 3D Forged Link Steel Binder Chain (Zurrkette) + Load Binder on Center Bolster!
    for bi, by in enumerate(bolster_ys):
        strap_y = by + (0.14 if bi == 0 else (-0.14 if bi == 2 else 0.14))
        hull_pts = compute_log_stack_hull(logs_meta, strap_y, z_bed, x_anchor=HW - 0.16, clearance=0.022)
        if bi in (0, 2):
            add_flat_strap_path(f"LogStrap_Spanngurt_{bi}", hull_pts, width=0.056, thick=0.010, mat=mat_strap, uv_repeat=6.5)
            # Heavy steel ratchet tension winch (Ratschenspanner) bolted to right bolster rail
            add_box(f"StrapWinch_Frame_{bi}", (HW - 0.08, strap_y, z_bed + 0.16), (0.095, 0.095, 0.12), mats["steel"], bevel=0.008)
            add_cyl(f"StrapWinch_Spool_{bi}", (HW - 0.07, strap_y, z_bed + 0.16), 0.036, 0.072, mat_strap, segs=12, axis="Y")
            add_cyl(f"StrapWinch_Ratchet_{bi}", (HW - 0.04, strap_y + 0.04, z_bed + 0.24), 0.013, 0.22, mats["chrome"], segs=8, axis="Z", rot=(0, 0.35, 0))
            # Left tie-down hook clevis
            add_box(f"StrapAnchor_L_{bi}", (-HW + 0.10, strap_y, z_bed + 0.16), (0.065, 0.070, 0.085), mats["steel"], bevel=0.006)
        else:
            # Center bolster: authentic forged steel 3D oval link chain + red lever load-binder!
            add_forged_link_chain(f"LogChain_SteelLinks_{bi}", hull_pts, mats["steel_bright"], link_len=0.072, link_w=0.036, wire_r=0.0080)
            add_box(f"ChainBinder_Body_{bi}", (HW - 0.07, strap_y, z_bed + 0.38), (0.065, 0.065, 0.24), mat_crane_red, bevel=0.009)
            add_cyl(f"ChainBinder_Lever_{bi}", (HW - 0.04, strap_y, z_bed + 0.56), 0.013, 0.34, mat_crane_red, segs=10, axis="Z", rot=(0, 0.32, 0))

    # =========================================================================
    # 5. MUSCULAR PALFINGER EPSILON Q150Z HYDRAULIC TIMBER CRANE + HIGH-SEAT!
    # =========================================================================
    yc = bed_f - 0.44   # +0.315
    xc_cr = -0.06       # Centered slewing column behind headboard
    # Heavy outrigger beam + telescoping hydraulic stabilizer legs (Abstuetzung)
    add_box("LogCrane_OutriggerBeam", (0.0, yc, z_bed - 0.02), (W - 0.08, 0.30, 0.26), mat_crane_red, bevel=0.016)
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        ox = sx * (HW - 0.11)
        add_box(f"LogCrane_OutriggerBox_{st}", (ox, yc, z_bed + 0.04), (0.18, 0.22, 0.54), mat_crane_red, bevel=0.012)
        add_cyl(f"LogCrane_OutriggerRod_{st}", (ox, yc, z_bed - 0.26), 0.052, 0.32, mats["chrome"], segs=12, axis="Z")
        add_box(f"LogCrane_OutriggerPad_{st}", (ox, yc, z_bed - 0.42), (0.28, 0.28, 0.046), mats["chevron_yb"], bevel=0.007)

    # Hydraulic oil reservoir tank with brass level sight glass & filter cap on left crane deck
    add_box("LogCrane_HydOilTank", (-0.78, yc, z_bed + 0.38), (0.48, 0.44, 0.54), mat_hyd_oil, bevel=0.018)
    add_cyl("LogCrane_HydFilterCap", (-0.78, yc, z_bed + 0.68), 0.062, 0.085, mats["steel_bright"], segs=14, axis="Z", bevel=0.006)
    add_box("LogCrane_HydSightGlass", (-1.025, yc, z_bed + 0.42), (0.016, 0.045, 0.24), mats["amber"], bevel=0.004)
    add_box("LogCrane_OilCooler", (-0.78, yc + 0.23, z_bed + 0.42), (0.38, 0.045, 0.34), mats["radiator"], bevel=0.006)

    # Heavy ribbed slewing pedestal + dual hydraulic slewing cylinders + turret crown
    add_cyl("LogCrane_SlewingBase", (xc_cr, yc, z_bed + 0.22), 0.25, 0.28, mat_hyd_oil, segs=18, axis="Z", bevel=0.016)
    for sx in (-0.18, +0.18):
        add_cyl(f"LogCrane_SlewCyl_{'R' if sx > 0 else 'L'}", (xc_cr + sx, yc + 0.14, z_bed + 0.24), 0.058, 0.42, mat_hyd_oil, segs=12, axis="Y", bevel=0.008)
    add_cyl("LogCrane_TurretColumn", (xc_cr, yc, z_bed + 0.68), 0.195, 0.86, mat_crane_red, segs=18, axis="Z", bevel=0.018)
    add_box("LogCrane_TurretYoke", (xc_cr, yc, z_bed + 1.16), (0.36, 0.42, 0.30), mat_crane_red, bevel=0.018)
    add_cyl("LogCrane_MainPin", (xc_cr, yc - 0.04, z_bed + 1.22), 0.044, 0.42, mats["steel_bright"], segs=14, axis="X", bevel=0.005)

    # Crane Operator High-Seat (Hochsitz) on right flank with safety rail, valve block, twin joysticks, pedals & ladder!
    hs_x, hs_y, hs_z = 0.56, yc - 0.02, z_bed + 1.04
    add_box("LogCrane_SeatPlatform", (hs_x, hs_y, hs_z - 0.08), (0.58, 0.56, 0.045), mats["diamond_plate"], bevel=0.007)
    add_tube_path("LogCrane_SeatGuardRail", [(hs_x + 0.27, hs_y + 0.24, hs_z - 0.06), (hs_x + 0.27, hs_y + 0.24, hs_z + 0.48), (hs_x - 0.20, hs_y + 0.24, hs_z + 0.48), (hs_x - 0.20, hs_y + 0.24, hs_z - 0.06)], 0.015, mats["steel"], segs=8)
    add_box("LogCrane_SeatBase", (hs_x, hs_y + 0.06, hs_z - 0.01), (0.34, 0.34, 0.10), mats["dark_trim"], bevel=0.010)
    add_box("LogCrane_SeatCush", (hs_x, hs_y + 0.06, hs_z + 0.08), (0.40, 0.38, 0.095), mats["seat"], bevel=0.024)
    add_box("LogCrane_SeatBack", (hs_x, hs_y + 0.24, hs_z + 0.32), (0.38, 0.085, 0.42), mats["seat"], rot=(-0.14, 0, 0), bevel=0.024)
    for ax in (-0.22, +0.22):
        add_box(f"LogCrane_Armrest_{'R' if ax > 0 else 'L'}", (hs_x + ax, hs_y + 0.04, hs_z + 0.24), (0.06, 0.30, 0.055), mats["dark_trim"], bevel=0.012)
    # Multi-spool hydraulic valve bank + twin cross-lever joysticks + foot slewing pedals
    add_box("LogCrane_ValveBank", (hs_x, hs_y - 0.20, hs_z + 0.14), (0.38, 0.15, 0.16), mat_hyd_oil, bevel=0.010)
    for jx in (-0.12, +0.12):
        st = "R" if jx > 0 else "L"
        add_cyl(f"LogCrane_Joystick_{st}", (hs_x + jx, hs_y - 0.19, hs_z + 0.34), 0.010, 0.28, mats["chrome"], segs=8, axis="Z", rot=(0.18, 0, 0))
        add_cyl(f"LogCrane_JoyGrip_{st}", (hs_x + jx, hs_y - 0.21, hs_z + 0.46), 0.020, 0.075, mats["dark_trim"], segs=10, axis="Z", bevel=0.008)
        add_box(f"LogCrane_Pedal_{st}", (hs_x + jx, hs_y - 0.24, hs_z - 0.03), (0.08, 0.13, 0.022), mats["steel_bright"], rot=(0.35, 0, 0), bevel=0.004)
    # Side tubular ladder with 5 non-slip rungs climbing up to Hochsitz
    for ly in (yc - 0.20, yc + 0.10):
        add_cyl(f"LogCrane_LadderRail_{int((ly + 5) * 10)}", (HW - 0.07, ly, z_bed + 0.50), 0.013, 1.04, mats["steel"], segs=8, axis="Z")
    for k in range(5):
        add_cyl(f"LogCrane_LadderRung_{k}", (HW - 0.07, yc - 0.05, z_bed + 0.10 + k * 0.22), 0.010, 0.30, mats["steel_bright"], segs=8, axis="Y")

    # Compute exact top crown log (#13) target so the grapple jaws clamp directly onto its bark!
    crown = logs_meta[-1]
    gx = crown["cx"]
    gy = -1.96
    t_cr = (gy - (crown["cy"] - crown["len"] * 0.5)) / max(crown["len"], 1e-4)
    r_cr = (crown["rt"] if crown["flip"] else crown["rb"]) * (1.0 - t_cr) + (crown["rb"] if crown["flip"] else crown["rt"]) * t_cr
    gz_log = crown["cz"]  # Center of crown timber log!

    # Sculpted Box-Section Tapered Main Boom + Stick Boom + Telescoping Yellow Jib + Cylinders + Hose Loops!
    p_base = Vector((xc_cr, yc - 0.04, z_bed + 1.22))
    p_knuckle = Vector((0.00, yc - 1.12, z_bed + 2.26))
    p_jib_mid = Vector((gx, yc - 1.92, z_bed + 2.12))
    p_jib_tip = Vector((gx, gy, gz_log + r_cr + 0.42))

    add_tapered_box("LogCrane_MainBoom", p_base, p_knuckle, 0.20, 0.24, 0.15, 0.18, mat_crane_red)
    # EPSILON Q150Z boom livery decal aligned cleanly along main boom top flank, clear of hoses!
    b_mid = p_base.lerp(p_knuckle, 0.50)
    add_decal_quad("LogCrane_Decal_R", (b_mid.x + 0.095, b_mid.y, b_mid.z), 0.54, 0.125, (1, 0, 0), mat_crane_decal)
    add_decal_quad("LogCrane_Decal_L", (b_mid.x - 0.095, b_mid.y, b_mid.z), 0.54, 0.125, (-1, 0, 0), mat_crane_decal)
    add_cyl("LogCrane_KnucklePin", p_knuckle, 0.040, 0.24, mats["steel_bright"], segs=12, axis="X", bevel=0.005)

    # Main hydraulic lift cylinder (dark steel barrel + gleaming chrome piston rod)
    p_lc0 = Vector((xc_cr, yc - 0.14, z_bed + 0.72))
    p_lc1 = p_base.lerp(p_knuckle, 0.46) - Vector((0, 0, 0.12))
    p_lcm = p_lc0.lerp(p_lc1, 0.58)
    add_cyl_between("LogCrane_LiftCyl_Barrel", p_lc0, p_lcm, 0.068, 0.068, mat_hyd_oil, segs=14)
    add_cyl_between("LogCrane_LiftCyl_Rod", p_lcm, p_lc1, 0.038, 0.038, mats["chrome"], segs=12)

    # Outer box-section stick boom + safety-yellow hydraulic telescoping jib extension + secondary cylinder
    add_tapered_box("LogCrane_StickBoom", p_knuckle, p_jib_mid, 0.15, 0.17, 0.13, 0.14, mat_crane_red)
    add_tapered_box("LogCrane_JibExt", p_jib_mid - Vector((0, -0.06, 0)), p_jib_tip, 0.105, 0.115, 0.088, 0.096, mats["yellow_accent"])
    p_sc0 = p_base.lerp(p_knuckle, 0.62) + Vector((0, 0, 0.16))
    p_sc1 = p_knuckle.lerp(p_jib_mid, 0.40) + Vector((0, 0, 0.12))
    p_scm = p_sc0.lerp(p_sc1, 0.54)
    add_cyl_between("LogCrane_StickCyl_Barrel", p_sc0, p_scm, 0.052, 0.052, mat_hyd_oil, segs=12)
    add_cyl_between("LogCrane_StickCyl_Rod", p_scm, p_sc1, 0.030, 0.030, mats["chrome"], segs=10)

    # Draped twin braided black rubber hydraulic hose loops routed neatly over the top of the boom (clear of decals!)
    for hx_off in (-0.075, +0.075):
        st = "R" if hx_off > 0 else "L"
        add_tube_path(
            f"LogCrane_HydHose_{st}",
            [(xc_cr + hx_off, yc - 0.02, z_bed + 1.32),
             (hx_off * 1.10, yc - 0.56, z_bed + 2.18),
             (hx_off * 1.15, yc - 1.14, z_bed + 2.52),
             (hx_off * 1.00, yc - 1.66, z_bed + 2.34),
             (gx + hx_off * 0.65, gy, p_jib_tip.z + 0.08)],
            0.014, mats["rubber_seal"], segs=8,
        )

    # Dual-pin pendulum link + 360-deg hydraulic rotator + Heavy Curved-Plate Timber Grapple (Holzgreifer)
    # clamping solidly onto the top crown timber log (ZERO floating!)
    p_rot_top = p_jib_tip - Vector((0, 0, 0.06))
    p_rot_bot = Vector((gx, gy, gz_log + r_cr + 0.15))
    add_cyl_between("LogCrane_PendulumLink", p_jib_tip, p_rot_top - Vector((0, 0, 0.08)), 0.038, 0.038, mats["steel"], segs=10)
    add_cyl_between("LogCrane_Rotator", p_rot_top - Vector((0, 0, 0.06)), p_rot_bot, 0.072, 0.068, mat_hyd_oil, segs=14)
    # Grapple yoke body + horizontal closing hydraulic cylinder
    add_box("LogCrane_GrappleYoke", (gx, gy, p_rot_bot.z - 0.04), (0.34, 0.24, 0.11), mat_crane_red, bevel=0.014)
    add_cyl("LogCrane_GrappleCyl", (gx, gy, p_rot_bot.z - 0.04), 0.034, 0.30, mats["chrome"], segs=10, axis="X")
    # Heavy sculpted curved pincer grapple jaws wrapping tightly around crown log circumference (r_cr)!
    rg = r_cr + 0.025
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        for ji, dy in enumerate((-0.085, +0.085)):
            jaw_pts = [
                (gx + sx * 0.11, gy + dy, p_rot_bot.z - 0.05),
                (gx + sx * (rg + 0.12), gy + dy, gz_log + rg * 0.62),
                (gx + sx * (rg + 0.11), gy + dy, gz_log - rg * 0.10),
                (gx + sx * (rg * 0.56), gy + dy, gz_log - rg * 0.72),
            ]
            add_tube_path(f"LogCrane_GrappleJaw_{st}_{ji}", jaw_pts, 0.024, mat_crane_red, segs=8)
        # Cross tie plate joining twin jaw tines on each side
        add_box(f"LogCrane_GrapplePlate_{st}", (gx + sx * (rg + 0.10), gy, gz_log + rg * 0.25), (0.035, 0.20, 0.14), mat_crane_red, bevel=0.006)
        add_box(f"LogCrane_GrappleTip_{st}", (gx + sx * (rg * 0.56), gy, gz_log - rg * 0.70), (0.045, 0.19, 0.036), mats["steel_bright"], bevel=0.005)

    # =========================================================================
    # 6. HEAVY REAR UNDERRUN BUMPER, 5-CHAMBER HELLA TAILLIGHTS, TOW PINTLE & PLATE!
    # =========================================================================
    add_box("Bumper_Rear_HD", (0.0, Y_REAR + 0.04, Z_FRAME - 0.02), (W - 0.08, 0.19, 0.24), mat_cab_dark, bevel=0.015)
    add_box("Rear_PlateHolder", (-0.36, Y_REAR - 0.058, Z_FRAME - 0.02), (0.50, 0.016, 0.118), mats["dark_trim"], bevel=0.004)
    add_decal_quad("Plate_Rear_KSOR606", (-0.36, Y_REAR - 0.070, Z_FRAME - 0.02), 0.48, 0.104, (0, -1, 0), mat_plate)
    # Heavy Rockinger trailer tow pintle coupling (Maulkupplung) + red/yellow air-brake gladhand couplings!
    add_box("Rear_TowCrossPlate", (0.0, Y_REAR - 0.06, Z_FRAME - 0.02), (0.24, 0.04, 0.20), mats["steel"], bevel=0.008)
    add_cyl("Rear_PintleMouth", (0.0, Y_REAR - 0.14, Z_FRAME - 0.02), 0.062, 0.14, mats["steel_bright"], segs=14, axis="Y", bevel=0.012)
    add_cyl("Rear_PintlePin", (0.0, Y_REAR - 0.15, Z_FRAME + 0.04), 0.018, 0.16, mat_crane_red, segs=10, axis="Z", bevel=0.004)
    add_cyl("Rear_AirGladhand_Red", (+0.18, Y_REAR - 0.08, Z_FRAME + 0.04), 0.022, 0.055, mat_crane_red, segs=10, axis="Y")
    add_cyl("Rear_AirGladhand_Yellow", (+0.26, Y_REAR - 0.08, Z_FRAME + 0.04), 0.022, 0.055, mats["yellow_accent"], segs=10, axis="Y")

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # 5-Chamber European Hella Truck Taillight Cluster + Steel Protection Cage + Red Retro-Reflector!
        add_box(f"Taillight_Housing_{st}", (sx * 0.90, Y_REAR - 0.035, Z_FRAME + 0.01), (0.46, 0.085, 0.155), mats["dark_trim"], bevel=0.010)
        add_box(f"Taillight_Red_{st}", (sx * 0.85, Y_REAR - 0.078, Z_FRAME + 0.01), (0.19, 0.026, 0.115), mats["taillight"], bevel=0.005)
        add_box(f"Taillight_Amber_{st}", (sx * 1.03, Y_REAR - 0.078, Z_FRAME + 0.01), (0.12, 0.026, 0.115), mats["amber"], bevel=0.005)
        add_box(f"Taillight_Rev_{st}", (sx * 0.71, Y_REAR - 0.078, Z_FRAME + 0.01), (0.072, 0.026, 0.115), mats["reverse"], bevel=0.005)
        # Protective steel wire bars across rear truck lamps
        for gi in (-1, 1):
            add_cyl(f"Taillight_Guard_{st}_{gi + 1}", (sx * 0.90, Y_REAR - 0.098, Z_FRAME + 0.01 + gi * 0.042), 0.006, 0.46, mats["steel"], segs=6, axis="X")
        # Clear red retro-reflector strip & DIN 30710 red-white rear chevron plates on rear subframe ends
        add_box(f"Rear_Reflector_{st}", (sx * 0.96, Y_REAR - 0.068, Z_FRAME - 0.11), (0.16, 0.018, 0.045), mat_reflector_red, bevel=0.004)
        add_decal_quad(f"Rear_Chevron_{st}", (sx * 0.88, Y_REAR + 0.02, z_bed + 0.04), 0.46, 0.12, (0, -1, 0), mats["chevron_rw"])

    # =========================================================================
    # 7. ARTICULATED CAB DOORS (Door_FL_Pivot, Door_FR_Pivot) + LIVERY & MIRRORS
    # =========================================================================
    for tag, sx in (("FL", -1.0), ("FR", 1.0)):
        dp = make_empty(f"Door_{tag}_Pivot", (sx * 1.110, 2.985, 1.880))
        add_box(f"Door_{tag}_Skin", (sx * 1.110, y_cab_f - 0.80, Z_CAB_FLOOR + 0.44), (0.092, 1.05, 0.82), mats["paint"], dp, bevel=0.016, segs=2)
        add_box(f"Door_{tag}_LowerTrim", (sx * 1.118, y_cab_f - 0.80, Z_CAB_FLOOR + 0.08), (0.096, 1.05, 0.16), mat_cab_dark, dp, bevel=0.008)
        for rz in (Z_CAB_FLOOR + 0.24, Z_CAB_FLOOR + 0.72):
            add_box(f"Door_{tag}_Rib_{int(rz * 100)}", (sx * 1.158, y_cab_f - 0.80, rz), (0.018, 0.94, 0.036), mats["paint"], dp, bevel=0.004)
        # Authentic German Forstbetrieb Kassel door crest decal on both cab doors!
        add_decal_quad(f"Door_{tag}_ForstLivery", (sx * 1.164, y_cab_f - 0.78, Z_CAB_FLOOR + 0.48), 0.66, 0.25, (sx, 0, 0), mat_cab_decal, dp)
        add_box(f"Door_{tag}_InnerCard", (sx * 1.050, y_cab_f - 0.80, Z_CAB_FLOOR + 0.44), (0.034, 0.96, 0.74), mats["interior"], dp, bevel=0.010)
        add_box(f"Door_{tag}_FrameTop", (sx * 1.110, y_cab_f - 0.80, z_cab_top - 0.08), (0.080, 1.05, 0.080), mats["paint"], dp, bevel=0.009)
        add_box(f"Door_{tag}_FrameRear", (sx * 1.110, y_cab_f - 1.29, Z_CAB_FLOOR + 1.18), (0.078, 0.075, 0.74), mats["paint"], dp, bevel=0.009)
        add_box(f"Door_{tag}_GlassSeal", (sx * 1.110, y_cab_f - 0.80, Z_CAB_FLOOR + 1.18), (0.036, 0.94, 0.69), mats["rubber_seal"], dp)
        add_box(f"Door_{tag}_Glass", (sx * 1.110, y_cab_f - 0.80, Z_CAB_FLOOR + 1.18), (0.016, 0.88, 0.64), mats["glass"], dp)
        add_box(f"Door_{tag}_Handle", (sx * 1.180, y_cab_f - 1.18, Z_CAB_FLOOR + 0.56), (0.044, 0.16, 0.052), mats["dark_trim"], dp, bevel=0.008)
        # Heavy truck tubular double-bar mirror frame + heated main mirror + wide-angle spotter mirror
        add_tube_path(
            f"Door_{tag}_MirrorFrame",
            [(sx * 1.14, y_cab_f - 0.34, Z_CAB_FLOOR + 1.46), (sx * 1.38, y_cab_f - 0.32, Z_CAB_FLOOR + 1.46),
             (sx * 1.38, y_cab_f - 0.32, Z_CAB_FLOOR + 0.90), (sx * 1.14, y_cab_f - 0.34, Z_CAB_FLOOR + 0.90)],
            0.014, mats["steel"], dp, segs=8,
        )
        add_box(f"Door_{tag}_MirrorMain", (sx * 1.40, y_cab_f - 0.32, Z_CAB_FLOOR + 1.24), (0.078, 0.078, 0.36), mats["dark_trim"], dp, bevel=0.014)
        add_box(f"Door_{tag}_MirrorMainGlass", (sx * 1.40, y_cab_f - 0.364, Z_CAB_FLOOR + 1.24), (0.066, 0.010, 0.32), mats["mirror"], dp)
        add_box(f"Door_{tag}_MirrorWide", (sx * 1.40, y_cab_f - 0.32, Z_CAB_FLOOR + 0.98), (0.076, 0.072, 0.14), mats["dark_trim"], dp, bevel=0.012)
        add_box(f"Door_{tag}_MirrorWideGlass", (sx * 1.40, y_cab_f - 0.360, Z_CAB_FLOOR + 0.98), (0.064, 0.010, 0.115), mats["mirror"], dp)
        if sx > 0:
            # Passenger-side European curb/ramp mirror (Rampenspiegel) angled down over right front wheel!
            add_tube_path("Door_FR_CurbMirrorArm", [(1.14, y_cab_f - 0.62, z_cab_top - 0.08), (1.30, y_cab_f - 0.62, z_cab_top - 0.04)], 0.010, mats["steel"], dp, segs=6)
            add_box("Door_FR_CurbMirror", (1.30, y_cab_f - 0.62, z_cab_top - 0.06), (0.14, 0.18, 0.055), mats["dark_trim"], dp, rot=(0.0, 0.55, 0.0), bevel=0.012)

    # =========================================================================
    # 8. HEAVY TRUCK CAB INTERIOR, MULTI-GAUGE CLUSTER, STEERING & AIR SEATS
    # =========================================================================
    y_dash = y_cab_f - 0.34
    add_box("Interior_Dash_Truck", (0.0, y_dash, Z_CAB_FLOOR + 0.68), (W - 0.24, 0.46, 0.36), mats["interior"], bevel=0.022, segs=2)
    add_box("Interior_ClusterHood", (-0.56, y_dash - 0.06, Z_CAB_FLOOR + 0.90), (0.56, 0.32, 0.18), mats["interior"], bevel=0.020)
    add_decal_quad("Interior_Cluster_Truck", (-0.56, y_dash - 0.22, Z_CAB_FLOOR + 0.89), 0.50, 0.18, (0.0, -0.99, 0.14), mat_cluster)
    add_box("Interior_EngineDoghouse", (0.0, y_cab_mid + 0.10, Z_CAB_FLOOR + 0.26), (0.58, 1.38, 0.42), mats["interior_slate"], bevel=0.026)
    add_box("NavScreen_Bezel", (0.0, 2.695, 1.850), (0.28, 0.04, 0.18), mats["dark_trim"], bevel=0.007)
    add_decal_quad("NavScreen", (0.0, 2.673, 1.850), 0.25, 0.155, (0, -1, 0), mats["navscreen"])
    add_cyl("Interior_GearLever", (-0.18, y_dash - 0.48, Z_CAB_FLOOR + 0.48), 0.013, 0.52, mats["steel_bright"], segs=8, axis="Z", rot=(-0.18, 0, 0))
    add_cyl("Interior_GearKnob", (-0.18, y_dash - 0.53, Z_CAB_FLOOR + 0.74), 0.030, 0.065, mats["dark_trim"], segs=12, axis="Z", bevel=0.014)
    add_box("Interior_AirBrakeValve", (-0.06, y_dash - 0.26, Z_CAB_FLOOR + 0.64), (0.06, 0.05, 0.08), mat_crane_red, bevel=0.007)

    build_steering_wheel_detailed((-0.560, 2.545, 1.880), tilt_rad=-0.42, mats=mats, radius=0.225, spokes=4)
    add_bolstered_seat("FL", -0.58, y_dash - 0.82, Z_CAB_FLOOR, mats, width=0.52, heavy_air=True)
    add_bolstered_seat("FR", +0.58, y_dash - 0.82, Z_CAB_FLOOR, mats, width=0.52, heavy_air=True)

    # =========================================================================
    # 9. 6 OVERSIZED DEEP-CHEVRON FORESTRY MUD TIRES ON 10-LUG PORTAL RIMS
    # =========================================================================
    for pL, pR, ay, is_steer in AXLES:
        build_detailed_wheel(pL, (-HX_WHEEL, ay, WR), WR, W_TIRE, mats, steer=is_steer, style="heavy", rim_mat=mats["wheel_dark"])
        build_detailed_wheel(pR, (+HX_WHEEL, ay, WR), WR, W_TIRE, mats, steer=is_steer, style="heavy", rim_mat=mats["wheel_dark"])

    save_and_export_holz_lods("offroad_6x6", lod_caps=(34500, 14500, 3800))


if __name__ == "__main__":
    build_offroad_6x6()
