# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Build the standalone 3D European rain umbrella (`umbrella_3d.glb` & `umbrella_3d.blend`).

Origin (0, 0, 0) is strictly at the ergonomic grip handle center so it mounts
directly into a character's `UmbrellaPivot` node!

Geometry highlights:
  - Curved ergonomic wooden J-handle (Z = -0.10 to +0.025 m)
  - Slender metallic shaft rising to Z = +0.96 m with tapered ferrule tip to Z = +1.02 m
  - Open-mechanism runner collar (Z = 0.72..0.76 m) + 8 radial steel stretcher ribs
  - 8 arched steel main ribs underneath the canopy terminating in perimeter safety beads
  - Sculpted 8-panel double-sided dome canopy (radius 0.52 m, Z = 0.78..0.96 m)
    with realistic scalloped catenary edges between ribs and crisp radial gore seams

Exact required materials:
  - UmbrellaCanopy
  - UmbrellaFrame
  - UmbrellaHandle
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import anatomy as A
import clothing as CL


def create_umbrella_materials(canopy_hex="#8E1F2E", prefix=""):
    """Create the exact 3 tagged PBR materials for `umbrella_3d`."""
    return {
        "UmbrellaCanopy": A.make_pbr_material(
            f"{prefix}UmbrellaCanopy", canopy_hex,
            roughness=0.34, metallic=0.0, sheen=0.40, coat=0.12, coat_rough=0.28
        ),
        "UmbrellaFrame": A.make_pbr_material(
            f"{prefix}UmbrellaFrame", "#343940",
            roughness=0.25, metallic=0.88, coat=0.15, coat_rough=0.10
        ),
        "UmbrellaHandle": A.make_pbr_material(
            f"{prefix}UmbrellaHandle", "#4A2A18",
            roughness=0.26, metallic=0.0, coat=0.50, coat_rough=0.10
        ),
    }


def _dome_point(r_norm, theta, n_panels=8, r_max=0.52, z_edge=0.78, z_crown=0.96):
    """
    Evaluate a point on the sculpted 8-panel umbrella dome.
    r_norm in [0, 1] from crown (0) to rim (1).
    Includes realistic parabolic curvature along each rib and subtle catenary
    scalloping & inter-rib tension sag between adjacent ribs.
    """
    panel_ang = 2.0 * math.pi / n_panels
    # Local position within current panel: u in [0, 1], 0 & 1 are ribs, 0.5 is mid-panel
    rem = (theta % panel_ang) / panel_ang
    mid_fac = math.sin(rem * math.pi)  # 0 at ribs, 1 at mid-panel

    # Slight polygonal chord shortening + subtle scalloped rim arch between ribs
    chord_pull = 1.0 - 0.032 * mid_fac * (r_norm ** 1.6)
    r = r_max * r_norm * chord_pull

    # Parabolic dome drop from crown (0.96) to rim (0.78), with subtle catenary scallop lift at rim
    z_rib = z_crown - (z_crown - z_edge) * (r_norm ** 1.82)
    # Subtle scalloped edge lift (~11 mm at mid-panel rim) + gentle inter-panel sag at mid-radius
    scallop_z = 0.011 * mid_fac * (r_norm ** 3.2) - 0.005 * mid_fac * math.sin(r_norm * math.pi)
    z = z_rib + scallop_z

    return Vector((r * math.cos(theta), r * math.sin(theta), z))


def build_umbrella_asset(col, parent=None, prefix="", canopy_hex="#8E1F2E"):
    """
    Build the complete detailed 3D rain umbrella with origin (0, 0, 0) at the grip handle.
    Returns (root_empty, created_objects_list, mats_dict).
    """
    mats = create_umbrella_materials(canopy_hex=canopy_hex, prefix=prefix)
    root = A.make_empty(f"{prefix}Umbrella_Root", (0.0, 0.0, 0.0), col=col, parent=parent, size=0.06)
    objs = [root]

    # ------------------------------------------------------------------
    # 1. Curved Ergonomic Wooden J-Handle (Z = -0.10 to +0.035 m)
    # ------------------------------------------------------------------
    bm_h = bmesh.new()
    # Straight grip section around Z = 0 -> curves into classic J-hook toward -Y
    hook_r = 0.034
    z_bend_start = -0.066
    pts_h = [
        Vector((0.0, 0.0, +0.038)),
        Vector((0.0, 0.0, +0.015)),
        Vector((0.0, 0.0, -0.015)),
        Vector((0.0, 0.0, -0.045)),
        Vector((0.0, 0.0, z_bend_start)),
    ]
    # 180-degree smooth semicircular hook curving down to Z = -0.100 and curling back toward -Y
    n_arc = 12
    for i in range(1, n_arc + 1):
        ang = math.pi * (i / float(n_arc))  # 0 -> pi
        hy = -hook_r * (1.0 - math.cos(ang))
        hz = z_bend_start - hook_r * math.sin(ang)
        pts_h.append(Vector((0.0, hy, hz)))
    # Short upward curved tip on the back end of the J-hook
    pts_h.append(Vector((0.0, -2.0 * hook_r, z_bend_start + 0.014)))

    rads_h = [0.0115] * 4 + [0.0122] * (len(pts_h) - 5) + [0.0108]
    CL._add_tube_curve(bm_h, pts_h, rads_h, segs=14, cap_ends=True)

    # Rounded wooden end-cap dome at hook tip
    res_tip = bmesh.ops.create_uvsphere(bm_h, u_segments=12, v_segments=8, radius=0.0108)
    bmesh.ops.translate(bm_h, vec=pts_h[-1], verts=res_tip["verts"])

    objs.append(A.finish_mesh_object(f"{prefix}Umbrella_Handle", bm_h, mats["UmbrellaHandle"], col, root))

    # ------------------------------------------------------------------
    # 2. Metallic Shaft, Decorative Handle Collar, Ferrule Tip, Runner,
    #    8 Radial Stretcher Ribs & 8 Curved Main Ribs + Tip Beads
    # ------------------------------------------------------------------
    bm_f = bmesh.new()

    # Decorative metallic collar ring at handle-to-shaft transition
    collar_secs = [
        {"z": 0.028, "rx": 0.0126, "ry": 0.0126},
        {"z": 0.044, "rx": 0.0124, "ry": 0.0124},
        {"z": 0.052, "rx": 0.0085, "ry": 0.0085},
    ]
    CL._append_bmesh(bm_f, A.build_loft_bmesh(collar_secs, n_seg=16, cap_bottom=True, cap_top=True))

    # Slender metallic central shaft from Z = 0.032 up to Z = 0.962
    shaft_secs = [
        {"z": 0.032, "rx": 0.0056, "ry": 0.0056},
        {"z": 0.500, "rx": 0.0055, "ry": 0.0055},
        {"z": 0.962, "rx": 0.0054, "ry": 0.0054},
    ]
    CL._append_bmesh(bm_f, A.build_loft_bmesh(shaft_secs, n_seg=14, cap_bottom=True, cap_top=True))

    # Top notch cap (where main ribs hinge) & tapered metallic ferrule spike (Z = 0.955..1.020)
    ferrule_secs = [
        {"z": 0.946, "rx": 0.0145, "ry": 0.0145},  # top notch collar under crown
        {"z": 0.962, "rx": 0.0155, "ry": 0.0155},  # outer washer above canopy
        {"z": 0.972, "rx": 0.0085, "ry": 0.0085},
        {"z": 1.008, "rx": 0.0046, "ry": 0.0046},
        {"z": 1.020, "rx": 0.0032, "ry": 0.0032},
    ]
    CL._append_bmesh(bm_f, A.build_loft_bmesh(ferrule_secs, n_seg=16, cap_bottom=True, cap_top=True,
                                              cap_round_top=0.003))

    # Runner sliding sleeve & spring latch button (Z = 0.72..0.76 m)
    runner_secs = [
        {"z": 0.716, "rx": 0.0108, "ry": 0.0108},
        {"z": 0.722, "rx": 0.0128, "ry": 0.0128},
        {"z": 0.754, "rx": 0.0128, "ry": 0.0128},
        {"z": 0.762, "rx": 0.0155, "ry": 0.0155},  # stretcher hinge flange
        {"z": 0.768, "rx": 0.0110, "ry": 0.0110},
    ]
    CL._append_bmesh(bm_f, A.build_loft_bmesh(runner_secs, n_seg=16, cap_bottom=True, cap_top=True))
    # Tiny spring push-button on runner
    CL._add_beveled_box(bm_f, (0.013, 0.0, 0.734), (0.006, 0.007, 0.014), bevel_w=0.001)

    # 8 Arched Main Steel Ribs + 8 Diagonal Radial Stretcher Ribs + Perimeter Safety Tip Beads
    n_panels = 8
    for i in range(n_panels):
        ang = 2.0 * math.pi * i / n_panels
        # Curved main rib tucked cleanly 4 mm underneath the canopy gore ridge
        rib_pts = []
        n_rs = 10
        for j in range(n_rs):
            rn = 0.025 + 0.99 * (j / (n_rs - 1.0))  # extends slightly past edge for tip bead
            p_dome = _dome_point(min(1.0, rn), ang, n_panels=n_panels)
            if rn > 1.0:
                p_prev = _dome_point(0.95, ang, n_panels=n_panels)
                p_dome = p_dome + (p_dome - p_prev).normalized() * 0.008
            rib_pts.append(p_dome + Vector((0.0, 0.0, -0.0045)))
        CL._add_tube_curve(bm_f, rib_pts, [0.0028] * len(rib_pts), segs=6, cap_ends=True)

        # Safety tip bead at perimeter end of each rib
        res_b = bmesh.ops.create_uvsphere(bm_f, u_segments=8, v_segments=6, radius=0.0046)
        bmesh.ops.translate(bm_f, vec=rib_pts[-1], verts=res_b["verts"])

        # Diagonal steel stretcher rib from runner flange (Z = 0.760) to mid-rib joint (rn = 0.50)
        p_run = Vector((0.012 * math.cos(ang), 0.012 * math.sin(ang), 0.760))
        p_mid = _dome_point(0.50, ang, n_panels=n_panels) + Vector((0.0, 0.0, -0.006))
        CL._add_tube_curve(bm_f, [p_run, 0.5 * (p_run + p_mid), p_mid],
                           [0.0025, 0.0024, 0.0025], segs=6, cap_ends=True)
        # Tiny hinge bracket sleeve at stretcher-to-rib joint
        res_j = bmesh.ops.create_uvsphere(bm_f, u_segments=8, v_segments=6, radius=0.0042)
        bmesh.ops.translate(bm_f, vec=p_mid, verts=res_j["verts"])

    objs.append(A.finish_mesh_object(f"{prefix}Umbrella_Frame", bm_f, mats["UmbrellaFrame"], col, root))

    # ------------------------------------------------------------------
    # 3. Sculpted 8-Panel Double-Sided Dome Canopy (R = 0.52 m, Z = 0.78..0.96 m)
    # ------------------------------------------------------------------
    bm_c = bmesh.new()
    uv_layer = bm_c.loops.layers.uv.new("UVMap")
    sub_per_panel = 5  # 5 angular steps per gore -> 40 segments around circumference
    n_ang = n_panels * sub_per_panel
    n_rad = 10
    thick = 0.0020  # crisp 2.0 mm double-sided fabric thickness

    # Build top (outer) and bottom (inner) canopy shells
    outer_rings = []
    inner_rings = []
    top_pole = bm_c.verts.new(Vector((0.0, 0.0, 0.9615)))
    bot_pole = bm_c.verts.new(Vector((0.0, 0.0, 0.9615 - thick)))

    for ir in range(1, n_rad + 1):
        rn = ir / float(n_rad)
        ro, ri = [], []
        for ia in range(n_ang):
            th = 2.0 * math.pi * ia / n_ang
            p = _dome_point(rn, th, n_panels=n_panels)
            # Subtle radial rib seam bead (+1.0 mm) right along the 8 rib lines
            if ia % sub_per_panel == 0:
                p.z += 0.0010 * rn
            ro.append(bm_c.verts.new(p))
            ri.append(bm_c.verts.new(p + Vector((0.0, 0.0, -thick))))
        outer_rings.append(ro)
        inner_rings.append(ri)

    # Crown fans (outer facing up, inner facing down)
    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        bm_c.faces.new((top_pole, outer_rings[0][ia], outer_rings[0][ian]))
        bm_c.faces.new((bot_pole, inner_rings[0][ian], inner_rings[0][ia]))

    # Dome quads (outer & inner surfaces)
    for ir in range(n_rad - 1):
        v0 = (ir + 1) / float(n_rad)
        v1 = (ir + 2) / float(n_rad)
        for ia in range(n_ang):
            ian = (ia + 1) % n_ang
            u0 = ia / float(n_ang)
            u1 = (ia + 1) / float(n_ang)
            f_out = bm_c.faces.new((outer_rings[ir][ia], outer_rings[ir + 1][ia],
                                    outer_rings[ir + 1][ian], outer_rings[ir][ian]))
            for loop, uv in zip(f_out.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                loop[uv_layer].uv = uv
            f_in = bm_c.faces.new((inner_rings[ir][ian], inner_rings[ir + 1][ian],
                                   inner_rings[ir + 1][ia], inner_rings[ir][ia]))
            for loop, uv in zip(f_in.loops, ((u1, v0), (u1, v1), (u0, v1), (u0, v0))):
                loop[uv_layer].uv = uv

    # Stitch crisp hem rim around all 40 perimeter edges so canopy is a clean watertight shell!
    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        bm_c.faces.new((outer_rings[-1][ia], inner_rings[-1][ia],
                        inner_rings[-1][ian], outer_rings[-1][ian]))

    objs.append(A.finish_mesh_object(f"{prefix}Umbrella_Canopy", bm_c, mats["UmbrellaCanopy"], col, root))
    return root, objs, mats


def main():
    A.reset_scene()
    col = A.get_or_create_collection("umbrella_3d")
    root, objs, _ = build_umbrella_asset(col, canopy_hex="#8E1F2E")

    # Export clean GLB before adding any studio objects
    A.export_clean_glb("umbrella_3d.glb")

    # Quick self-audit print
    floating, comps, stats = A.run_world_space_bvh_audit("umbrella_3d")
    print(f"[UMBRELLA] meshes={stats['meshes']} tris={stats['tris']:,} "
          f"Z=[{stats['bbox_min'].z:+.3f}, {stats['bbox_max'].z:+.3f}] "
          f"floating={len(floating)} islands={len(comps)}")

    # Save .blend with studio lighting for easy inspection
    A.setup_studio(cam_loc=(1.15, 1.35, 0.72), cam_tgt=(0.0, 0.0, 0.48), lens=48.0)
    blend_path = os.path.join(BASE_DIR, "umbrella_3d.blend")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SAVED] {blend_path}")


if __name__ == "__main__":
    main()
