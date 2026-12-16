#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender 3D geometry builder, PBR material palette, asphalt safety guard,
collision-box tracker, and authentic North Hessian building generator for Z1.
Strictly 0 Cyrillic, 0 baked 3D trees, 0 baked emissive, mandatory THA-7 window kit.
"""

import json
import math
import os
import random
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

for _p in (SHARED_DIR, V300_DIR, REDZONE_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import redzone_common as rc

os.makedirs(EXPORT_DIR, exist_ok=True)
UP = Vector((0.0, 0.0, 1.0))


class AsphaltGuard:
    """Fast O(1) live FSB asphalt collision checker built from z1_asph_grid.npy."""

    def __init__(self):
        self.grid = np.load(os.path.join(BASE_DIR, "z1_asph_grid.npy"))
        with open(os.path.join(BASE_DIR, "z1_asph_meta.json"), "r", encoding="utf-8") as f:
            m = json.load(f)
        self.x0 = float(m["x0"])
        self.z0 = float(m["z0"])
        self.res = float(m["res"])
        self.nx = int(m["nx"])
        self.nz = int(m["nz"])

    def hits(self, wx, wz, pad_m=0.0):
        ix = int(round((wx - self.x0) / self.res))
        iz = int(round((wz - self.z0) / self.res))
        r = int(math.ceil(pad_m / self.res))
        x0, x1 = max(0, ix - r), min(self.nx - 1, ix + r)
        z0, z1 = max(0, iz - r), min(self.nz - 1, iz + r)
        if x0 > x1 or z0 > z1:
            return False
        return bool(self.grid[z0 : z1 + 1, x0 : x1 + 1].any())

    def quad_hits(self, pts_xz, pad_m=0.15):
        for wx, wz in pts_xz:
            if self.hits(wx, wz, pad_m=pad_m):
                return True
        if len(pts_xz) == 4:
            p0, p1, p2, p3 = pts_xz
            for u in (0.25, 0.50, 0.75):
                for v in (0.25, 0.50, 0.75):
                    wx = (1 - u) * ((1 - v) * p0[0] + v * p3[0]) + u * ((1 - v) * p1[0] + v * p2[0])
                    wz = (1 - u) * ((1 - v) * p0[1] + v * p3[1]) + u * ((1 - v) * p1[1] + v * p2[1])
                    if self.hits(wx, wz, pad_m=pad_m):
                        return True
            return False
        cx = sum(p[0] for p in pts_xz) / len(pts_xz)
        cz = sum(p[1] for p in pts_xz) / len(pts_xz)
        return self.hits(cx, cz, pad_m=pad_m)


class ArchBuilder:
    """Exact-winding bmesh geometry builder with UV mapping."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        v3 = self.bm.verts.new(p3)
        f = self.bm.faces.new((v0, v1, v2, v3))
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        f = self.bm.faces.new((v0, v1, v2))
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0, skip_bottom=True, skip_top=False):
        """Oriented box in orthonormal frame (u, n, UP) where n = u x UP. Strictly outward CCW normals."""
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        self.add_quad(
            pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        self.add_quad(
            pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        self.add_quad(
            pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        self.add_quad(
            pt(x0, y0, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x0, y0, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        if not skip_top:
            self.add_quad(
                pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y0, z1), pt(x0, y0, z1),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)], mat_idx,
            )
        if not skip_bottom:
            self.add_quad(
                pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)], mat_idx,
            )

    def add_cylinder(self, base_c, r_bot, r_top, h, segs, mat_idx, uv_u=2.0, uv_v=2.0, cap_top=True, smooth=True):
        """Vertical tapered cylinder with outward CCW normals."""
        ring_b = []
        ring_t = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring_b.append(base_c + Vector((r_bot * ca, r_bot * sa, 0.0)))
            ring_t.append(base_c + Vector((r_top * ca, r_top * sa, h)))
        circ = 2.0 * math.pi * max(r_bot, r_top)
        for i in range(segs):
            j = (i + 1) % segs
            u0 = (i / segs) * circ / max(uv_u, 0.1)
            u1 = ((i + 1) / segs) * circ / max(uv_u, 0.1)
            self.add_quad(
                ring_b[i], ring_b[j], ring_t[j], ring_t[i],
                [(u0, 0.0), (u1, 0.0), (u1, h / max(uv_v, 0.1)), (u0, h / max(uv_v, 0.1))],
                mat_idx, smooth=smooth,
            )
        if cap_top and r_top > 1e-4:
            top_c = base_c + Vector((0.0, 0.0, h))
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(top_c, ring_t[i], ring_t[j], [(0.5, 0.5), (1.0, 0.5), (0.5, 1.0)], mat_idx, smooth=False)

    def add_sign_plate(self, center, u, n, w, h, uv_box, mat_sign, mat_back, thick=0.03):
        """Double-sided crisp German sign plate facing +n (uv_box = u0,v0,u1,v1)."""
        u0, v0, u1, v1 = uv_box
        hw, hh, ht = 0.5 * w, 0.5 * h, 0.5 * thick
        p0 = center - u * hw - UP * hh + n * ht
        p1 = center + u * hw - UP * hh + n * ht
        p2 = center + u * hw + UP * hh + n * ht
        p3 = center - u * hw + UP * hh + n * ht
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_sign)
        b0 = center + u * hw - UP * hh - n * ht
        b1 = center - u * hw - UP * hh - n * ht
        b2 = center - u * hw + UP * hh - n * ht
        b3 = center + u * hw + UP * hh - n * ht
        self.add_quad(b0, b1, b2, b3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)

    def to_object(self, name, materials):
        # Compact unused materials so each GLB only embeds textures it actually uses!
        used = sorted({f.material_index for f in self.bm.faces})
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        for f in self.bm.faces:
            f.material_index = remap[f.material_index]
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for old_i in used:
            mesh.materials.append(materials[old_i])
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_solid(name, rgb, roughness=0.75, metallic=0.0, spec=0.32):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def _make_img(name, fname, roughness=0.84, metallic=0.0, spec=0.22, tint=None, force_png_name=None):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    p = os.path.join(TEX_DIR, fname)
    if not os.path.exists(p):
        raise FileNotFoundError(f"Missing Z1 texture: {p}")
    tex = nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(p, check_existing=True)
    if force_png_name:
        img.name = force_png_name
    if not img.packed_file:
        img.pack()
    tex.image = img
    if tint is not None:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        links.new(tex.outputs["Color"], mix.inputs[6])
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def create_z1_materials():
    """Creates full Z1 PBR material library (0.0 baked emissive, 0 tree materials)."""
    mats = []
    M = {}

    def add(k, mat):
        M[k] = len(mats)
        mats.append(mat)

    # Mandatory DriveSim 3.0.0 shared materials
    add("WIN_THA7", twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.22, spec=0.64))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.062, 0.072), roughness=0.48, metallic=0.12))
    add("GARAGE_DOOR", _make_img("GarageDoorSteelDE", "z1_garage_door_steel.jpg", roughness=0.48, metallic=0.14, spec=0.38))
    add("ENT_DOOR", _make_img("EntranceDoorWoodDE", "z1_entrance_door.jpg", roughness=0.46, metallic=0.05, spec=0.38))

    # Stucco variants (all share z1_stucco_base.jpg via tint multiply!)
    add("STUCCO_WHITE", _make_img("Z1StuccoWhite", "z1_stucco_base.jpg", roughness=0.86, spec=0.18, tint=(0.90, 0.90, 0.88)))
    add("STUCCO_CREAM", _make_img("Z1StuccoCream", "z1_stucco_base.jpg", roughness=0.88, spec=0.16, tint=(0.82, 0.77, 0.65)))
    add("STUCCO_OCHRE", _make_img("Z1StuccoOchre", "z1_stucco_base.jpg", roughness=0.88, spec=0.16, tint=(0.78, 0.62, 0.34)))
    add("STUCCO_MINT", _make_img("Z1StuccoPaleMint", "z1_stucco_base.jpg", roughness=0.88, spec=0.16, tint=(0.66, 0.74, 0.64)))
    add("STUCCO_TAN", _make_img("Z1StuccoPaleTan", "z1_stucco_base.jpg", roughness=0.88, spec=0.16, tint=(0.74, 0.67, 0.56)))
    add("STUCCO_GREY", _make_img("Z1StuccoWarmGrey", "z1_stucco_base.jpg", roughness=0.88, spec=0.16, tint=(0.64, 0.63, 0.60)))

    # Brick, Siding & Roofs
    add("RED_BRICK", _make_img("Z1RedKlinkerBrick", "z1_red_brick.jpg", roughness=0.86, spec=0.20))
    add("RED_WOOD", _make_img("Z1TerracottaWoodSiding", "z1_red_wood_siding.jpg", roughness=0.78, spec=0.20))
    add("DARK_WOOD", _make_img("Z1DarkBrownWoodSiding", "z1_red_wood_siding.jpg", roughness=0.80, spec=0.18, tint=(0.38, 0.34, 0.30)))
    add("ROOF_DARK", _make_img("Z1RoofDarkTile", "z1_roof_dark_tile.jpg", roughness=0.74, spec=0.28))
    add("ROOF_CLAY", _make_img("Z1RoofClayRed", "z1_roof_clay_red.jpg", roughness=0.76, spec=0.26))
    add("SGT_ROOF", _make_img("Z1SGTRibbedMetalRoof", "z1_sgt_ribbed_roof.jpg", roughness=0.58, metallic=0.28, spec=0.40))
    add("SOLAR_PV", _make_img("Z1SolarPVArray", "z1_solar_pv.jpg", roughness=0.28, metallic=0.25, spec=0.62))

    # Hero Architectural Claddings & Structural Solids
    add("EKS_RED_ORANGE", _make_solid("Z1EKSRedOrangeClad", (0.72, 0.15, 0.08), roughness=0.54, metallic=0.08, spec=0.38))
    add("CHARCOAL_CLAD", _make_solid("Z1CharcoalPanelClad", (0.12, 0.13, 0.145), roughness=0.56, metallic=0.16, spec=0.34))
    add("DARK_RED_FASCIA", _make_solid("Z1DarkRedFascia", (0.36, 0.09, 0.07), roughness=0.60, metallic=0.12, spec=0.32))
    add("WHITE_FASCIA", _make_solid("Z1WhiteArchitecturalFascia", (0.91, 0.91, 0.89), roughness=0.42, spec=0.42))
    add("RED_FRAME", _make_solid("Z1RedWindowFrame", (0.56, 0.14, 0.10), roughness=0.45, spec=0.38))
    add("PYLON_SILVER", _make_solid("Z1BrushedSilverMetal", (0.58, 0.61, 0.64), roughness=0.34, metallic=0.76, spec=0.52))
    add("GALV_STEEL", _make_solid("Z1GalvanizedSteel", (0.52, 0.54, 0.56), roughness=0.38, metallic=0.74, spec=0.48))
    add("BRIDGE_BLUE", _make_solid("Z1BridgeParapetBlue", (0.24, 0.36, 0.48), roughness=0.46, metallic=0.52, spec=0.42))
    add("CONC_LIGHT", _make_solid("Z1PrecastConcreteLight", (0.58, 0.58, 0.55), roughness=0.84, spec=0.18))
    add("CONC_DARK", _make_solid("Z1ConcretePlinthDark", (0.34, 0.35, 0.34), roughness=0.88, spec=0.16))
    add("ROOF_GRAVEL", _make_solid("Z1FlatRoofGravel", (0.32, 0.33, 0.34), roughness=0.92, spec=0.12))
    add("STAD_ORANGE", _make_solid("Z1ParkstadionOrangeSeat", (0.76, 0.28, 0.08), roughness=0.55, spec=0.35))
    add("REFLECTOR_MET", _make_solid("Z1FloodlightReflector", (0.82, 0.84, 0.86), roughness=0.22, metallic=0.82, spec=0.65))

    # Ground, Sports & Streetscape Surfaces
    add("TURF_PITCH", _make_img("Z1StadiumTurfPitch", "z1_turf_pitch.jpg", roughness=0.90, spec=0.12))
    add("TARTAN_TRACK", _make_img("Z1TartanTrackRed", "z1_tartan_track.jpg", roughness=0.86, spec=0.16))
    add("CLAY_COURT", _make_img("Z1TennisClayCourt", "z1_clay_court.jpg", roughness=0.92, spec=0.12))
    add("LAWN_GREEN", _make_solid("Z1SmoothGrassLawn", (0.19, 0.34, 0.11), roughness=0.92, spec=0.12))
    add("MULCH_SOIL", _make_solid("Z1GardenMulchSoil", (0.18, 0.13, 0.09), roughness=0.95, spec=0.08))
    add("BOULDER_DARK", _make_solid("Z1BasaltBoulderDark", (0.18, 0.19, 0.20), roughness=0.88, spec=0.18))
    add("PAVER_COURT", _make_img("Z1InterlockPavers", "z1_pavers_courtyard.jpg", roughness=0.84, spec=0.18))
    add("ASPH_PARK", _make_img("Z1ParkingAsphalt", "z1_asphalt_parking.jpg", roughness=0.86, spec=0.18))
    add("COBBLE", _make_img("Z1CobbleApron", "z1_cobble_apron.jpg", roughness=0.84, spec=0.20))
    add("STONE_WALL", _make_img("Z1DryStoneWall", "z1_stone_wall.jpg", roughness=0.88, spec=0.16))
    add("NOISE_WALL", _make_img("Z1NoiseBarrierWall", "z1_noise_wall.jpg", roughness=0.86, spec=0.16))
    add("HEDGE_IVY", _make_img("Z1ClippedHedgeIvy", "z1_hedge_ivy.jpg", roughness=0.90, spec=0.12))
    add("STRIPE_WHITE", _make_solid("Z1MarkingWhite", (0.90, 0.90, 0.87), roughness=0.72, spec=0.20))
    add("CYCLE_RED", _make_solid("Z1CycleCrossingRed", (0.64, 0.16, 0.14), roughness=0.78, spec=0.18))
    add("CURB_GRANITE", _make_solid("Z1GraniteCurb", (0.56, 0.57, 0.56), roughness=0.80, spec=0.22))
    add("SIGN_ATLAS", _make_img("Z1SignageAtlas", "z1_signage_atlas.png", roughness=0.40, spec=0.35, force_png_name="z1_sign_atlas"))

    # VW Beetle Roundabout Sculpture Paints & Traffic Signals (strictly 0 emissive!)
    add("BEETLE_YELLOW", _make_solid("Z1BeetleCreamYellow", (0.86, 0.72, 0.22), roughness=0.32, metallic=0.18, spec=0.60))
    add("BEETLE_SILVER", _make_solid("Z1BeetleSilverWhite", (0.82, 0.84, 0.86), roughness=0.30, metallic=0.35, spec=0.62))
    add("BEETLE_BLUE", _make_solid("Z1BeetleSkyBlue", (0.16, 0.44, 0.76), roughness=0.32, metallic=0.22, spec=0.60))
    add("SAFETY_RED", _make_solid("Z1BollardRed", (0.76, 0.10, 0.08), roughness=0.45, spec=0.38))
    add("EV_GREEN", _make_solid("Z1EVChargerGreen", (0.14, 0.58, 0.24), roughness=0.40, spec=0.42))
    add("FENCE_GREY", _make_solid("Z1SlattedFenceGrey", (0.38, 0.40, 0.42), roughness=0.72, spec=0.22))

    return mats, M


def world_to_local(ts, wx, wz, dz=0.0, mode="hgt"):
    wy = ts.surface_y(wx, wz, mode=mode)
    return Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), (wy - ts.anc_y) + dz))


def yaw_axes(yaw_rad):
    """Returns Blender local horizontal unit vectors (u, n) where n = u x UP."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    # World (dx, dz) = (ca, sa) -> Blender (bx, by) = (ca, -sa)
    u = Vector((ca, -sa, 0.0)).normalized()
    n = u.cross(UP).normalized()
    return u, n


def min_corner_y(ts, cx, cz, L, W, yaw_rad):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hl, hw = 0.5 * L, 0.5 * W
    ys = [ts.hgt_at(cx, cz)]
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            wx = cx + su * hl * ca - sv * hw * sa
            wz = cz + su * hl * sa + sv * hw * ca
            ys.append(ts.hgt_at(wx, wz))
    return min(ys), max(ys)


def record_collision(boxes, cid, kind, cx, cz, L, W, yaw_rad, base_y, height):
    boxes.append({
        "id": cid,
        "kind": kind,
        "cx": round(float(cx), 2),
        "cz": round(float(cz), 2),
        "length": round(float(L), 2),
        "width": round(float(W), 2),
        "yawDeg": round(math.degrees(yaw_rad), 2),
        "baseY": round(float(base_y), 2),
        "height": round(float(height), 2),
    })


def add_pitched_gable_roof(ab, c_base, u, n, L, W, z_eave, z_ridge, mat_roof, mat_gable, mat_trim, ov_l=0.45, ov_w=0.52):
    """Clean German gable roof with overhanging eaves, gable wall triangles, fascia & ridge cap."""
    hl = 0.5 * L
    hw = 0.5 * W
    hlo = hl + ov_l
    hwo = hw + ov_w
    rise = max(0.35, z_ridge - z_eave)
    # Drop eave edge along slope
    slope_drop = rise * (ov_w / max(hw, 0.5))
    ze_out = z_eave - slope_drop
    t_slab = 0.18

    def pt(x, y, z):
        return c_base + u * x + n * y + UP * z

    # Gable end triangles (+u and -u)
    ab.add_tri(pt(hl, hw, z_eave), pt(hl, -hw, z_eave), pt(hl, 0.0, z_ridge), [(0, 0), (W / 3.0, 0), (W / 6.0, rise / 3.0)], mat_gable)
    ab.add_tri(pt(-hl, -hw, z_eave), pt(-hl, hw, z_eave), pt(-hl, 0.0, z_ridge), [(0, 0), (W / 3.0, 0), (W / 6.0, rise / 3.0)], mat_gable)

    # Two pitched roof slopes (+n slope and -n slope) with exact outward normals!
    s_len = math.hypot(hwo, rise + slope_drop)
    uv_l = (2.0 * hlo) / 3.2
    uv_s = s_len / 3.0
    # +n slope (faces +n and +Z)
    ab.add_quad(
        pt(-hlo, hwo, ze_out + t_slab), pt(hlo, hwo, ze_out + t_slab),
        pt(hlo, 0.0, z_ridge + t_slab), pt(-hlo, 0.0, z_ridge + t_slab),
        [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], mat_roof,
    )
    # -n slope (faces -n and +Z)
    ab.add_quad(
        pt(hlo, -hwo, ze_out + t_slab), pt(-hlo, -hwo, ze_out + t_slab),
        pt(-hlo, 0.0, z_ridge + t_slab), pt(hlo, 0.0, z_ridge + t_slab),
        [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], mat_roof,
    )
    # Roof eave fascia bands (+n and -n)
    ab.add_quad(
        pt(-hlo, hwo, ze_out), pt(hlo, hwo, ze_out),
        pt(hlo, hwo, ze_out + t_slab), pt(-hlo, hwo, ze_out + t_slab),
        [(0, 0), (uv_l, 0), (uv_l, 0.2), (0, 0.2)], mat_trim,
    )
    ab.add_quad(
        pt(hlo, -hwo, ze_out), pt(-hlo, -hwo, ze_out),
        pt(-hlo, -hwo, ze_out + t_slab), pt(hlo, -hwo, ze_out + t_slab),
        [(0, 0), (uv_l, 0), (uv_l, 0.2), (0, 0.2)], mat_trim,
    )
    # Gable bargeboard edge bands (+u and -u)
    ab.add_quad(
        pt(hlo, hwo, ze_out), pt(hlo, 0.0, z_ridge),
        pt(hlo, 0.0, z_ridge + t_slab), pt(hlo, hwo, ze_out + t_slab),
        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim,
    )
    ab.add_quad(
        pt(hlo, 0.0, z_ridge), pt(hlo, -hwo, ze_out),
        pt(hlo, -hwo, ze_out + t_slab), pt(hlo, 0.0, z_ridge + t_slab),
        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim,
    )
    ab.add_quad(
        pt(-hlo, -hwo, ze_out), pt(-hlo, 0.0, z_ridge),
        pt(-hlo, 0.0, z_ridge + t_slab), pt(-hlo, -hwo, ze_out + t_slab),
        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim,
    )
    ab.add_quad(
        pt(-hlo, 0.0, z_ridge), pt(-hlo, hwo, ze_out),
        pt(-hlo, hwo, ze_out + t_slab), pt(-hlo, 0.0, z_ridge + t_slab),
        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_trim,
    )
    # Soffit undersides so eaves look solid from street eye-level
    ab.add_quad(
        pt(hlo, hwo, ze_out), pt(-hlo, hwo, ze_out),
        pt(-hl, hw, z_eave), pt(hl, hw, z_eave),
        [(0, 0), (uv_l, 0), (uv_l, 0.3), (0, 0.3)], mat_trim,
    )
    ab.add_quad(
        pt(-hlo, -hwo, ze_out), pt(hlo, -hwo, ze_out),
        pt(hl, -hw, z_eave), pt(-hl, -hw, z_eave),
        [(0, 0), (uv_l, 0), (uv_l, 0.3), (0, 0.3)], mat_trim,
    )


def add_lean_tha7_window(ab, origin, u_dir, x0, x1, z0, z1, win_mat, frame_mat, sill_mat, seed=101, floor_idx=0, col_idx=0, kind="residential"):
    """
    Lean 3D shadow-reveal THA-7 window (6 quads = 24 verts vs 72 verts in full casing).
    Preserves exact THA7WindowAtlasDE 4x2 UVs (pixel-exact glass-only night glow),
    3D depth frame surround, and projecting sloped aluminum sill!
    """
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.20 or h < 0.20:
        return
    v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, width=w, height=h, kind=kind)
    u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]

    def pt(x, z, d_out):
        return origin + u_vec * x + UP * z + n_out * d_out

    # Glass pane proud 0.02m of wall, framed by proud 0.07m lintel/jambs + projecting sill!
    ab.add_quad(pt(x0, z0, 0.022), pt(x1, z0, 0.022), pt(x1, z1, 0.022), pt(x0, z1, 0.022), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat))
    # Top shadow lintel underside + front face
    ab.add_quad(pt(x0 - 0.04, z1, 0.075), pt(x1 + 0.04, z1, 0.075), pt(x1 + 0.04, z1 + 0.055, 0.075), pt(x0 - 0.04, z1 + 0.055, 0.075), [(0, 0), (1, 0), (1, 1), (0, 1)], int(frame_mat))
    ab.add_quad(pt(x0, z1, 0.075), pt(x0, z1, 0.020), pt(x1, z1, 0.020), pt(x1, z1, 0.075), [(0, 0), (0, 1), (1, 1), (1, 0)], int(frame_mat))
    # Left & right 3D reveal jambs
    ab.add_quad(pt(x0, z0, 0.075), pt(x0, z0, 0.020), pt(x0, z1, 0.020), pt(x0, z1, 0.075), [(0, 0), (1, 0), (1, 1), (0, 1)], int(frame_mat))
    ab.add_quad(pt(x1, z0, 0.020), pt(x1, z0, 0.075), pt(x1, z1, 0.075), pt(x1, z1, 0.020), [(0, 0), (1, 0), (1, 1), (0, 1)], int(frame_mat))
    # Projecting aluminum Fensterbank sill
    if sill_mat is not None:
        ab.add_quad(pt(x0 - 0.05, z0 - 0.03, 0.11), pt(x1 + 0.05, z0 - 0.03, 0.11), pt(x1 + 0.05, z0 + 0.015, 0.11), pt(x0 - 0.05, z0 + 0.015, 0.11), [(0, 0), (1, 0), (1, 1), (0, 1)], int(sill_mat))
        ab.add_quad(pt(x0 - 0.05, z0 + 0.015, 0.0), pt(x0 - 0.05, z0 + 0.015, 0.11), pt(x1 + 0.05, z0 + 0.015, 0.11), pt(x1 + 0.05, z0 + 0.015, 0.0), [(0, 0), (0, 1), (1, 1), (1, 0)], int(sill_mat))


def add_german_building(ab, ts, M, bldg, seed, boxes, idx_in_group=0):
    """
    Builds a detailed Street View-accurate German residential house, rowhouse, or garage
    with -1.85 m foundation skirt, recessed THA-7 windows, opaque SpandrelPanelDE stair bays,
    and opaque GarageDoorSteelDE doors!
    """
    rng = random.Random(seed)
    style = bldg["style"]
    w = bldg["wings"][0]
    cx, cz = float(w["cx"]), float(w["cz"])
    L, W = float(w["L"]), float(w["W"])
    yaw = float(w["yaw"])
    h_tot = float(w["h_tot"])
    h_eave = float(w["h_eave"])

    # Street View 1:1 fix: FEA #27/#25/#21 and #20 rowhouses run East-West parallel to Friedrich-Ebert-Allee
    # (ridge runs E-W so long windowed eave facades face North toward FEA, matching step_88_shot_3 & step_93_shot_3!)
    if style in ("fea_27_rowhouse", "fea_20_redwood"):
        if abs(math.sin(yaw)) > abs(math.cos(yaw)):
            L, W = W, L
            yaw = yaw - math.pi * 0.5
        # Normalize yaw into [-pi/4 .. +pi/4] so +u points East (+X) and -n points North toward FEA!
        while yaw > math.pi * 0.5:
            yaw -= math.pi
        while yaw < -math.pi * 0.5:
            yaw += math.pi

    u, n = yaw_axes(yaw)
    y_min, y_max = min_corner_y(ts, cx, cz, L, W, yaw)
    z_base_loc = (y_min - ts.anc_y)
    z_skirt = z_base_loc - 1.85
    c_base = Vector((cx - ts.anc_wx, -(cz - ts.anc_wz), 0.0))
    z_plinth_top = (y_max - ts.anc_y) + (0.75 if style in ("glatzer_house", "glatzer_wood_gable") else 0.45)

    # 1. Flat-roofed German Garage (opaque GarageDoorSteelDE, 0 emissive!)
    if style == "garage_flat":
        h_g = max(2.65, min(3.4, h_tot))
        z_top = (y_max - ts.anc_y) + h_g
        wall_m = M["STUCCO_WHITE"] if (seed % 3 != 0) else M["STUCCO_GREY"]
        ab.add_obox(c_base, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_skirt, z_top, wall_m, uv=3.0)
        # Roof parapet coping
        ab.add_obox(c_base, u, n, -0.5 * L - 0.08, 0.5 * L + 0.08, -0.5 * W - 0.08, 0.5 * W + 0.08, z_top, z_top + 0.18, M["CHARCOAL_CLAD"], uv=2.0)
        # Garage door(s) on one or both short/long faces
        if L >= 5.2 and W <= 4.2:
            # Row of garages along L -> doors along +n face
            n_bays = max(1, int(round(L / 3.0)))
            bay_w = L / n_bays
            for bi in range(n_bays):
                bx0 = -0.5 * L + bi * bay_w + 0.25
                bx1 = bx0 + min(2.45, bay_w - 0.50)
                if bx1 - bx0 >= 1.7:
                    p0 = c_base + u * bx0 + n * (0.5 * W + 0.025) + UP * (y_max - ts.anc_y + 0.04)
                    p1 = c_base + u * bx1 + n * (0.5 * W + 0.025) + UP * (y_max - ts.anc_y + 0.04)
                    p2 = p1 + UP * 2.18
                    p3 = p0 + UP * 2.18
                    ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
        else:
            # Single/double garage door on +u face
            dw = min(2.6, W - 0.6)
            if dw >= 1.6:
                p0 = c_base + u * (0.5 * L + 0.025) + n * (0.5 * dw) + UP * (y_max - ts.anc_y + 0.04)
                p1 = c_base + u * (0.5 * L + 0.025) - n * (0.5 * dw) + UP * (y_max - ts.anc_y + 0.04)
                p2 = p1 + UP * 2.18
                p3 = p0 + UP * 2.18
                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
        record_collision(boxes, bldg["id"], "garage", cx, cz, L, W, yaw, y_min, h_g)
        return

    # 2. Residential House / Rowhouse / Zeilenbau tailored to exact Street View styles!
    if style == "fea_27_rowhouse":
        # step_88_shot_3.png: crisp white, warm ochre-yellow, pale sage-mint 2-story gabled rowhouses!
        palette = [M["STUCCO_WHITE"], M["STUCCO_OCHRE"], M["STUCCO_MINT"]]
        wall_m = palette[(idx_in_group // 2) % 3]
        upper_m = wall_m
        plinth_m = M["CONC_DARK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        n_floors = 2
        eave_h = max(5.6, min(6.6, h_eave if h_eave > 4.5 else 6.0))
        ridge_h = eave_h + min(3.4, max(2.2, W * 0.28))
    elif style == "fea_20_redwood":
        # step_93_shot_3.png: terracotta/rust-red upper wood siding + red window frames over pale tan stucco!
        wall_m = M["STUCCO_TAN"]
        upper_m = M["RED_WOOD"]
        plinth_m = M["CONC_DARK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["RED_FRAME"]
        n_floors = 2
        eave_h = max(5.5, min(6.5, h_eave if h_eave > 4.5 else 5.8))
        ridge_h = eave_h + min(3.2, max(2.0, W * 0.26))
    elif style == "glatzer_wood_gable":
        # Dark-brown wood gable corner house (51.2553, 9.3966)
        wall_m = M["STUCCO_CREAM"]
        upper_m = M["DARK_WOOD"]
        plinth_m = M["RED_BRICK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["DARK_WOOD"]
        n_floors = 2
        eave_h = max(5.0, min(6.2, h_eave))
        ridge_h = eave_h + min(3.6, max(2.5, W * 0.30))
    elif style == "glatzer_house":
        # step_63_shot_1/2.png: 1.5-story cream/white stucco or red-brick with dark-brown roofs & brick plinths!
        wall_m = M["RED_BRICK"] if (seed % 5 == 0) else (M["STUCCO_WHITE"] if (seed % 2 == 0) else M["STUCCO_CREAM"])
        upper_m = wall_m
        plinth_m = M["RED_BRICK"]
        roof_m = M["ROOF_CLAY"] if (seed % 6 == 0) else M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        n_floors = 1 if h_eave < 4.8 else 2
        eave_h = max(3.6, min(6.2, h_eave))
        ridge_h = eave_h + min(3.6, max(2.2, W * 0.32))
    elif style == "fea_zeilenbau":
        wall_m = M["STUCCO_CREAM"] if (seed % 2 == 0) else M["STUCCO_WHITE"]
        upper_m = wall_m
        plinth_m = M["CONC_DARK"]
        roof_m = M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        n_floors = max(2, min(4, int(round(h_eave / 2.85))))
        eave_h = max(6.2, n_floors * 2.85)
        ridge_h = eave_h + min(3.2, max(1.8, W * 0.22))
    else:
        # North Altenritter / Krauthoefe / Kieler Str / FEA inner courtyards
        w_opts = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_TAN"], M["STUCCO_OCHRE"], M["RED_BRICK"]]
        wall_m = w_opts[seed % len(w_opts)]
        upper_m = wall_m
        plinth_m = M["RED_BRICK"] if (seed % 3 == 0) else M["CONC_DARK"]
        roof_m = M["ROOF_CLAY"] if (seed % 3 == 1) else M["ROOF_DARK"]
        frame_m = M["WHITE_FASCIA"]
        n_floors = 1 if h_eave < 4.7 else min(3, max(2, int(round(h_eave / 2.85))))
        eave_h = max(3.6, min(9.2, h_eave))
        ridge_h = eave_h + min(3.6, max(2.0, W * 0.28))

    z_eave = (y_max - ts.anc_y) + eave_h
    z_ridge = (y_max - ts.anc_y) + ridge_h

    # Deep foundation skirt + plinth
    ab.add_obox(c_base, u, n, -0.5 * L - 0.04, 0.5 * L + 0.04, -0.5 * W - 0.04, 0.5 * W + 0.04, z_skirt, z_plinth_top, plinth_m, uv=3.0)

    # Lower & upper wall volumes (supports 2-tone FEA #20 terracotta wood over tan stucco!)
    if upper_m != wall_m and n_floors >= 2:
        z_split = (y_max - ts.anc_y) + 3.05
        ab.add_obox(c_base, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_plinth_top, z_split, wall_m, uv=3.5)
        ab.add_obox(c_base, u, n, -0.5 * L - 0.03, 0.5 * L + 0.03, -0.5 * W - 0.03, 0.5 * W + 0.03, z_split, z_eave, upper_m, uv=3.0)
    else:
        ab.add_obox(c_base, u, n, -0.5 * L, 0.5 * L, -0.5 * W, 0.5 * W, z_plinth_top, z_eave, wall_m, uv=3.5)

    # Pitched roof + gable ends + brick/slate chimney!
    # Flush party-wall roof overhang (ov_l=0.02) on attached FEA rowhouses so adjacent units form 1 seamless roof!
    gable_m = upper_m if style == "glatzer_wood_gable" else wall_m
    ov_l_use = 0.02 if style in ("fea_27_rowhouse", "fea_20_redwood") else 0.45
    add_pitched_gable_roof(ab, c_base, u, n, L, W, z_eave, z_ridge, roof_m, gable_m, M["CHARCOAL_CLAD"], ov_l=ov_l_use)
    # Authentic German chimney stack near ridge
    ch_x = rng.uniform(-0.25 * L, 0.25 * L)
    ab.add_obox(c_base, u, n, ch_x - 0.42, ch_x + 0.42, 0.18, 0.96, z_eave, z_ridge + 0.95, M["CHARCOAL_CLAD"], uv=2.0)

    # Recessed THA-7 Windows on facades (full 3D casing on street-facing hero rowhouses, lean 3D shadow-reveal on inner blocks!)
    use_full_win = style in ("fea_27_rowhouse", "fea_20_redwood", "glatzer_wood_gable")
    z_gnd = y_max - ts.anc_y
    floor_h = (eave_h - 0.55) / max(1, n_floors)
    # Long facades (+n and -n)
    for side_sign, f_u, f_n in [(1.0, u, n), (-1.0, -u, -n)]:
        origin = c_base + f_n * (0.5 * W + 0.01) + UP * z_gnd
        n_cols = max(2, min(7, int(round(L / 3.6))))
        step_x = (L - 1.4) / max(1, n_cols)
        for fi in range(n_floors):
            wz0 = 0.85 + fi * floor_h
            wz1 = min(eave_h - 0.35, wz0 + 1.38)
            if wz1 - wz0 < 0.85:
                continue
            for ci in range(n_cols):
                cx_w = -0.5 * L + 0.7 + (ci + 0.5) * step_x
                # Entrance door on ground floor center-left on +n side
                if side_sign > 0 and fi == 0 and ci == n_cols // 2 and L >= 6.0:
                    dp0 = origin + f_u * (cx_w - 0.58) + f_n * 0.02 + UP * 0.10
                    dp1 = origin + f_u * (cx_w + 0.58) + f_n * 0.02 + UP * 0.10
                    ab.add_quad(dp0, dp1, dp1 + UP * 2.15, dp0 + UP * 2.15, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ENT_DOOR"])
                    ab.add_obox(c_base, u, n, cx_w - 0.85, cx_w + 0.85, 0.5 * W, 0.5 * W + 0.85, z_gnd + 2.28, z_gnd + 2.40, M["WHITE_FASCIA"], uv=1.5)
                    continue
                # Stairwell vertical bay with opaque SpandrelPanelDE on multi-story blocks!
                if style == "fea_zeilenbau" and fi == 0 and ci == n_cols // 2 and n_floors >= 3:
                    twk.add_tha7_recessed_window(
                        ab, origin, f_u, cx_w - 0.75, cx_w + 0.75, 0.85, eave_h - 0.45,
                        M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + ci, floor_idx=0, col_idx=ci,
                        kind="stairwell", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=frame_m,
                        n_bays_x=1, n_bays_z=n_floors,
                    )
                    continue
                if style == "fea_zeilenbau" and fi > 0 and ci == n_cols // 2 and n_floors >= 3:
                    continue
                ww = min(1.55, step_x * 0.54)
                if use_full_win and side_sign < 0:
                    twk.add_tha7_recessed_window(
                        ab, origin, f_u, cx_w - 0.5 * ww, cx_w + 0.5 * ww, wz0, wz1,
                        M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + int(side_sign * 17), floor_idx=fi, col_idx=ci,
                        kind="residential", mode="surface", spandrel_mat=M["SPANDREL"], frame_mat=frame_m,
                    )
                else:
                    add_lean_tha7_window(
                        ab, origin, f_u, cx_w - 0.5 * ww, cx_w + 0.5 * ww, wz0, wz1,
                        M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + int(side_sign * 17), floor_idx=fi, col_idx=ci,
                        kind="residential",
                    )
    # Gable end windows (+u and -u) when wide enough (detached Glatzer / Krauthoefe houses!)
    if W >= 6.4 and style not in ("fea_27_rowhouse", "fea_20_redwood"):
        for side_sign, f_u, f_n in [(1.0, -n, u), (-1.0, n, -u)]:
            origin = c_base + f_n * (0.5 * L + 0.01) + UP * z_gnd
            add_lean_tha7_window(
                ab, origin, f_u, -0.75, 0.75, 1.05, 2.38,
                M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + 31, floor_idx=0, col_idx=0,
                kind="residential",
            )
            if ridge_h - eave_h >= 2.0:
                add_lean_tha7_window(
                    ab, origin, f_u, -0.58, 0.58, eave_h + 0.35, eave_h + 1.48,
                    M["WIN_THA7"], frame_m, M["GALV_STEEL"], seed=seed + 47, floor_idx=2, col_idx=0,
                    kind="residential",
                )

    record_collision(boxes, bldg["id"], style, cx, cz, L, W, yaw, y_min, ridge_h)


def export_and_validate_sector_glb(sector_id, max_mb=3.45, max_opaque_side=1024):
    raw_path = os.path.join(EXPORT_DIR, f"{sector_id}_raw.glb")
    final_path = os.path.join(rc.LANDMARKS_DIR, f"{sector_id}.glb")
    bpy.ops.export_scene.gltf(
        filepath=raw_path,
        export_format="GLB",
        use_selection=False,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    raw_sz, out_sz = fsu.compact_and_validate_glb(
        raw_path, final_path, max_mb=max_mb, max_opaque_side=max_opaque_side, max_alpha_side=1024, jpeg_quality=80
    )
    ok, rep = rc.validate_glb_hard_gates(final_path, max_mib=max_mb)
    if not ok:
        raise RuntimeError(f"Hard-gate validation FAILED for {sector_id}: {rep}")
    print(f"  [EXPORT OK] {sector_id}.glb: {raw_sz/1048576:.2f} -> {out_sz/1048576:.3f} MiB | imgs={rep['image_count']} mats={rep['material_count']} meshes={rep['mesh_count']}")
    return final_path, rep
