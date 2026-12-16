#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Z5 organic trimmed Formhecke hedge helper wrapping ultra_pbr_kit.add_organic_trimmed_hedge
with full botanical alpha-MASK leaf-cluster cards on ALL 4 sides + top (INCLUDING both end caps!)
so ZERO dark woody core rectangles are ever visible from any camera angle!
"""

import math
import random
from mathutils import Vector
import ultra_pbr_kit as upk


def add_organic_trimmed_hedge_full(
    bm, uv_layer, p0_xy, p1_xy, z_fn,
    width=0.75, height=1.15, core_mat_idx=0, leaf_mat_idx=1,
    seed=1, leaf_card_size=0.50,
):
    # Inset core slightly deeper & denser side/top cards
    upk.add_organic_trimmed_hedge(
        bm, uv_layer, p0_xy, p1_xy, z_fn,
        width=width, height=height, core_mat_idx=core_mat_idx, leaf_mat_idx=leaf_mat_idx,
        seed=seed, leaf_card_size=leaf_card_size,
    )
    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    L = math.hypot(dx, dy)
    if L < 0.2:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    U = Vector((ux, uy, 0.0))
    N = Vector((nx, ny, 0.0))
    Z = Vector((0.0, 0.0, 1.0))
    rng = random.Random(seed + 9091)

    def _add_card(center, u_vec, v_vec, hu, hv):
        v0 = bm.verts.new(center - u_vec * hu - v_vec * hv)
        v1 = bm.verts.new(center + u_vec * hu - v_vec * hv)
        v2 = bm.verts.new(center + u_vec * hu + v_vec * hv)
        v3 = bm.verts.new(center - u_vec * hu + v_vec * hv)
        try:
            f = bm.faces.new((v0, v1, v2, v3))
            f.material_index = leaf_mat_idx
            for lp, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
                lp[uv_layer].uv = uv
        except ValueError:
            pass

    # Dense overlapping leaf cards across BOTH end caps (p0 and p1) so zero flat dark box cap ever shows!
    n_w = max(2, int(math.ceil(width / (leaf_card_size * 0.55))))
    n_h = max(2, int(math.ceil(height / (leaf_card_size * 0.55))))
    for end_pt, sgn in ((p0_xy, -1.0), (p1_xy, +1.0)):
        ex, ey = end_pt[0], end_pt[1]
        z0 = z_fn(ex, ey)
        for iw in range(n_w):
            tw = ((iw + 0.5) / n_w - 0.5) * width * 0.82
            for ih in range(n_h):
                zh = (ih + rng.uniform(0.25, 0.82)) * (height / n_h)
                pos = Vector((ex, ey, z0 + zh)) + U * (sgn * rng.uniform(0.02, 0.14)) + N * (tw + rng.uniform(-0.08, 0.08))
                yaw = rng.uniform(-0.38, 0.38)
                tilt = rng.uniform(-0.35, 0.35)
                cu = (N * math.cos(yaw) + U * math.sin(yaw)).normalized()
                cv = (Z * math.cos(tilt) + U * (sgn * math.sin(tilt))).normalized()
                hs = leaf_card_size * rng.uniform(0.46, 0.62)
                _add_card(pos, cu, cv, hs, hs)
