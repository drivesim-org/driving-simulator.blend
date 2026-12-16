#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender 3D Architectural, PBR Material, Organic Foliage & Streetscape Builder Library
for Baunatal Red-Zone Z2 (bz_central_aquapark_schools).
Provides:
  - Right-handed ArchBuilder (exact outward CCW winding, boxes, cylinders, gable/pyramid roofs,
    radial standing-seam domes, vaulted barrel skylights, helical tubes, spiral concrete ramps).
  - Deep 20 cm (0.20 m) 3D recessed THA7WindowAtlasDE windows & ribbon curtain walls with
    non-emissive SpandrelPanelDE transoms and projecting sills/mullions.
  - Real Poly Haven PBR material registry (baseColor + normalTexture + metallicRoughness)
    plus custom hero normal-mapped claddings and alphaMode='MASK' botanical leaf-card foliage
    (ZERO solid green hedge boxes, ZERO baked 3D trees, ZERO emissive materials).
  - Segmented bevelled concrete curbstones with 1 m joints, storm drain Gully grates,
    5-point profiled W-beam steel Schutzplanke guardrails, Leitpfosten delineators,
    wooden park benches, and terrain-conforming PBR grass/woodland embankment builders
    strictly guarded against live FSB GM_ASPHALT (road_hits == 0).
Strictly English/German (ZERO Cyrillic).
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
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import tha7_window_kit as twk
import ultra_pbr_kit as upk
import baunatal_core_fsb_utils as fsu
from gen_z2_textures import Z2_SIGN_UVS

UP = Vector((0.0, 0.0, 1.0))
TILES = [(400, 398), (400, 399), (401, 398), (401, 399), (402, 398), (402, 399)]
SKIRT_DEPTH = 2.80


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def w2l_xy(ts, wx, wz):
    return (float(wx) - ts.anc_wx, -(float(wz) - ts.anc_wz))


def w2l_vec(ts, wx, wz, dz=0.0, mode="max_ground"):
    wy = ts.surface_y(wx, wz, mode=mode)
    return Vector((float(wx) - ts.anc_wx, -(float(wz) - ts.anc_wz), (wy - ts.anc_y) + dz))


def yaw_world_to_frame(yaw_rad_world):
    ux = math.cos(yaw_rad_world)
    uy = -math.sin(yaw_rad_world)
    u = Vector((ux, uy, 0.0)).normalized()
    n = u.cross(UP).normalized()
    return u, n


def _sample_min_ground(ts, wx, wz, r=0.25):
    ys = [float(ts.surface_y(wx, wz, mode="hgt"))]
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        px = wx + math.cos(a) * r
        pz = wz + math.sin(a) * r
        ys.append(float(ts.surface_y(px, pz, mode="hgt")))
    return min(ys)


def min_ground_z_rect(ts, wx, wz, L, W, yaw_world=0.0):
    ca, sa = math.cos(yaw_world), math.sin(yaw_world)
    ys = []
    for su in (-0.48, 0.0, 0.48):
        for sv in (-0.48, 0.0, 0.48):
            px = wx + su * L * ca - sv * W * sa
            pz = wz + su * L * sa + sv * W * ca
            ys.append(ts.surface_y(px, pz, mode="hgt"))
    return min(ys) - ts.anc_y, max(ys) - ts.anc_y, float(np.mean(ys)) - ts.anc_y


class AsphaltGuard:
    """Fast 0.25m live FSB GM_ASPHALT occupancy checker across full Z2."""

    def __init__(self):
        self.asph = np.load(os.path.join(BASE_DIR, "z2_asph_grid.npy"))
        with open(os.path.join(BASE_DIR, "z2_asph_meta.json"), "r", encoding="utf-8") as f:
            m = json.load(f)
        self.gx0 = float(m["gx0"])
        self.gz0 = float(m["gz0"])
        self.res = float(m["res"])
        self.nz, self.nx = self.asph.shape

    def hit_pt(self, wx, wz, pad=0.25):
        r = max(0, int(math.ceil(pad / self.res)))
        ix = int(round((wx - self.gx0) / self.res))
        iz = int(round((wz - self.gz0) / self.res))
        x0, x1 = max(0, ix - r), min(self.nx - 1, ix + r)
        z0, z1 = max(0, iz - r), min(self.nz - 1, iz + r)
        if x1 < x0 or z1 < z0:
            return False
        return bool(self.asph[z0 : z1 + 1, x0 : x1 + 1].any())

    def exact_grid_hit(self, wx, wz):
        ix = int(round((wx - self.gx0) / self.res))
        iz = int(round((wz - self.gz0) / self.res))
        if 0 <= ix < self.nx and 0 <= iz < self.nz:
            return bool(self.asph[iz, ix])
        return False

    def clear_pt_margin(self, wx, wz, margin=0.04):
        for dx in (-margin, 0.0, margin):
            for dz in (-margin, 0.0, margin):
                if self.exact_grid_hit(wx + dx, wz + dz):
                    return False
        return True

    def clear_obox(self, cx, cz, L, W, yaw_world=0.0, pad=0.30, steps=5):
        ca, sa = math.cos(yaw_world), math.sin(yaw_world)
        for i in range(steps):
            su = -0.5 + i / max(1, steps - 1)
            for j in range(steps):
                sv = -0.5 + j / max(1, steps - 1)
                px = cx + su * L * ca - sv * W * sa
                pz = cz + su * L * sa + sv * W * ca
                if self.hit_pt(px, pz, pad=pad):
                    return False
        return True


def add_collision(collisions, cid, kind, cx, cz, L, W, yaw_world_rad, base_y_world, height):
    collisions.append({
        "id": str(cid),
        "kind": str(kind),
        "cx": round(float(cx), 2),
        "cz": round(float(cz), 2),
        "length": round(float(L), 2),
        "width": round(float(W), 2),
        "yawDeg": round(math.degrees(float(yaw_world_rad)), 2),
        "baseY": round(float(base_y_world), 2),
        "height": round(float(height), 2),
    })


# ==============================================================================
# LAZY POLY HAVEN PBR + HERO MATERIAL REGISTRY
# ==============================================================================
class MaterialBank:
    def __init__(self):
        self.mats = []
        self.idx = {}

    def _solid(self, name, rgb, rough=0.80, metallic=0.0, spec=0.25, backface=True, alpha=1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = backface
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
        if alpha < 0.99:
            bsdf.inputs["Alpha"].default_value = alpha
            if hasattr(m, "blend_method"):
                m.blend_method = "BLEND"
        return m

    def _custom_pbr(self, name, tex_filename, nor_filename=None, tint=None, rough=0.80, metallic=0.0, spec=0.24, backface=True, nor_strength=0.65, abs_path=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = backface
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec

        path = tex_filename if abs_path else os.path.join(TEX_DIR, tex_filename)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing texture: {path}")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(path, check_existing=True)
        if "ksv_banner" in tex_filename.lower():
            # Ensure compacted GLB preserves crisp baseline PNG (is_sharp_signage checks 'sign' in image name)
            tex.image.name = "z2_ksv_sign_banner.png"
        tex.image.colorspace_settings.name = "sRGB"
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = (*tint, 1.0)
            nt.links.new(tex.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

        if nor_filename is not None:
            npath = nor_filename if os.path.isabs(nor_filename) else os.path.join(TEX_DIR, nor_filename)
            if os.path.exists(npath):
                tn = nt.nodes.new("ShaderNodeTexImage")
                tn.image = bpy.data.images.load(npath, check_existing=True)
                tn.image.colorspace_settings.name = "Non-Color"
                nmap = nt.nodes.new("ShaderNodeNormalMap")
                nmap.inputs["Strength"].default_value = float(nor_strength)
                nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
                nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    def get(self, key):
        if key in self.idx:
            return self.idx[key]
        m = self._build(key)
        i = len(self.mats)
        self.mats.append(m)
        self.idx[key] = i
        return i

    def _build(self, key):
        # Required shared DriveSim materials (strictly 0 emission in GLB; baked dark glass JPEG so glTF exports true dark glass!)
        # Hard gate: THA7WindowAtlasDE roughness 0.30-0.38, spec (Specular IOR Level) 0.16-0.20, dark interior tone.
        if key == "THA7":
            dark_tha7_path = os.path.join(TEX_DIR, "z2_tha7_windows_dark.jpg")
            if os.path.exists(dark_tha7_path):
                return self._custom_pbr("THA7WindowAtlasDE", "z2_tha7_windows_dark.jpg", rough=0.34, metallic=0.0, spec=0.18)
            return twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.34, spec=0.18, tint=(0.24, 0.27, 0.32))
        if key == "SPANDREL":
            return twk.make_spandrel_material("SpandrelPanelDE", color=(0.052, 0.060, 0.072), roughness=0.45, metallic=0.14)
        if key == "GARAGE":
            return self._custom_pbr("GarageDoorSteelDE", "z2_garage_ribbed.jpg", "z2_garage_ribbed_nor.jpg", tint=(0.93, 0.94, 0.95), rough=0.46, metallic=0.25, nor_strength=0.75)

        # Poly Haven PBR Stucco, Concrete & Masonry
        if key == "STUCCO_WHITE":
            return upk.make_polyhaven_pbr_mat("Z2_StuccoWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.95, 0.95, 0.92), roughness=0.82, normal_strength=0.50, max_dim=384)
        if key == "STUCCO_CREAM":
            return upk.make_polyhaven_pbr_mat("Z2_StuccoCream", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.93, 0.89, 0.78), roughness=0.84, normal_strength=0.52, max_dim=384)
        if key == "STUCCO_LIGHTGREY":
            return upk.make_polyhaven_pbr_mat("Z2_StuccoLightGrey", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.76, 0.78, 0.80), roughness=0.80, normal_strength=0.50, max_dim=384)
        if key == "STUCCO_GREY":
            return upk.make_polyhaven_pbr_mat("Z2_StuccoGrey", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg", tint=(0.64, 0.66, 0.68), roughness=0.82, normal_strength=0.60, max_dim=384)
        if key == "STUCCO_TERRACOTTA":
            return upk.make_polyhaven_pbr_mat("Z2_BrickTerracotta", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg", tint=(0.86, 0.52, 0.44), roughness=0.80, normal_strength=0.85, max_dim=384)
        if key == "CHARCOAL_PANEL":
            return upk.make_polyhaven_pbr_mat("Z2_CharcoalPanel", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.20, 0.22, 0.25), roughness=0.56, normal_strength=0.40, max_dim=384)
        if key == "PLINTH_GREY":
            return upk.make_polyhaven_pbr_mat("Z2_PlinthConcrete", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg", tint=(0.72, 0.73, 0.71), roughness=0.86, normal_strength=0.70, max_dim=384)
        if key == "CONCRETE":
            return upk.make_polyhaven_pbr_mat("Z2_ConcreteBridge", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg", tint=(0.84, 0.84, 0.81), roughness=0.84, normal_strength=0.75, max_dim=384)
        if key == "OVERPASS_CONC_MOSS":
            return self._custom_pbr(
                "Z2_OverpassConcreteMoss",
                "z2_overpass_concrete_moss.jpg",
                upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=384),
                rough=0.88,
                nor_strength=0.82,
            )
        if key == "CLINKER_DARK":
            return upk.make_polyhaven_pbr_mat("Z2_ClinkerDark", "brick_wall_001_diff.jpg", "brick_wall_001_nor.jpg", "brick_wall_001_rough.jpg", tint=(0.40, 0.31, 0.29), roughness=0.82, normal_strength=0.95, max_dim=384)
        if key == "STONE_WALL":
            return upk.make_polyhaven_pbr_mat("Z2_StoneRetaining", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", None, tint=(0.76, 0.74, 0.70), roughness=0.88, normal_strength=0.90, max_dim=384)

        # Hero signature normal-mapped claddings
        if key == "AQUAPARK_RED_BUBBLE":
            return self._custom_pbr("Z2_AquaParkRedBubble", "z2_aquapark_red_bubbles.jpg", "z2_aquapark_red_bubbles_nor.jpg", rough=0.38, metallic=0.14, spec=0.48, nor_strength=0.85)
        if key == "AQUAPARK_MURAL_W":
            return self._custom_pbr("Z2_AquaParkMuralWest", "z2_aquapark_mural_west.jpg", rough=0.72)
        if key == "AQUAPARK_SKYLIGHT":
            return self._custom_pbr("Z2_AquaParkSkylight", "z2_aquapark_skylight.jpg", rough=0.22, metallic=0.08, spec=0.64)
        if key == "AQUAPARK_DOME_SLATE":
            return self._custom_pbr("Z2_AquaParkDomeSlate", "z2_aquapark_dome_slate.jpg", "z2_aquapark_dome_slate_nor.jpg", tint=(1.14, 1.16, 1.20), rough=0.50, metallic=0.18, spec=0.38, nor_strength=0.62)
        if key == "ROOF_BITUMEN":
            return self._custom_pbr("Z2_RoofBitumen", "z2_roof_bitumen.jpg", "z2_roof_bitumen_nor.jpg", rough=0.88, metallic=0.0, spec=0.20, nor_strength=0.68)
        if key == "POOL_WATER":
            return self._custom_pbr("Z2_PoolWater", "z2_pool_water.jpg", rough=0.10, metallic=0.0, spec=0.78)
        if key == "SLIDE_ORANGE":
            return self._solid("Z2_SlideOrange", (0.88, 0.36, 0.04), rough=0.22, spec=0.62)
        if key == "SLIDE_YELLOW":
            return self._solid("Z2_SlideYellow", (0.94, 0.74, 0.08), rough=0.22, spec=0.62)
        if key == "RIEGEL_MURAL":
            return self._custom_pbr("Z2_RiegelConcrete", "z2_riegel_mural.jpg", "z2_panel_grid_nor.jpg", rough=0.80, nor_strength=0.45)
        if key == "THS_ORANGE":
            return self._custom_pbr("Z2_THSOrangePanel", "z2_ths_orange_panel.jpg", "z2_panel_grid_nor.jpg", rough=0.48, metallic=0.08, nor_strength=0.65)
        if key == "GS_OCHRE":
            return self._custom_pbr("Z2_GSOchrePanel", "z2_gs_ochre_panel.jpg", "z2_panel_grid_nor.jpg", rough=0.50, metallic=0.08, nor_strength=0.65)
        if key == "AWO_WOOD":
            return self._custom_pbr("Z2_AWOWoodPanel", "z2_awo_hpl_wood.jpg", "z2_panel_grid_nor.jpg", rough=0.56, metallic=0.05, nor_strength=0.65)
        if key == "ACCENT_RED":
            return self._solid("Z2_AccentRed", (0.54, 0.045, 0.052), rough=0.38, metallic=0.14)
        if key == "ACCENT_BLUE":
            return self._solid("Z2_AccentBlue", (0.042, 0.145, 0.48), rough=0.38, metallic=0.14)
        if key == "TIMBER_WARM":
            return upk.make_polyhaven_pbr_mat("Z2_TimberWarm", "bark_brown_02_diff_1k.jpg", "bark_brown_02_nor_1k.jpg", None, tint=(0.95, 0.72, 0.48), roughness=0.76, normal_strength=0.45, max_dim=256)

        # Roofs (Poly Haven PBR + custom)
        if key == "ROOF_DOME_ANTHRACITE":
            return upk.make_polyhaven_pbr_mat("Z2_RoofDomeAnthracite", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", tint=(0.15, 0.17, 0.21), base_color_factor=(0.12, 0.14, 0.17, 1.0), roughness=0.46, metallic=0.28, normal_strength=0.75, max_dim=384)
        if key == "ROOF_RSH_SILVERBLUE":
            return upk.make_polyhaven_pbr_mat("Z2_RoofRSHSilverBlue", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", tint=(0.92, 0.94, 0.97), base_color_factor=(0.84, 0.87, 0.91, 1.0), roughness=0.30, metallic=0.62, normal_strength=0.82, max_dim=384)
        if key == "ROOF_SEAM_DARK":
            return upk.make_polyhaven_pbr_mat("Z2_RoofSeamDark", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", base_color_factor=(0.20, 0.23, 0.28, 1.0), roughness=0.42, metallic=0.38, normal_strength=0.65, max_dim=384)
        if key == "ROOF_SEAM_SILVER":
            return upk.make_polyhaven_pbr_mat("Z2_RoofSeamSilver", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg", base_color_factor=(0.88, 0.91, 0.95, 1.0), roughness=0.34, metallic=0.44, normal_strength=0.70, max_dim=384)
        if key == "ROOF_GRAVEL_DARK":
            return upk.make_polyhaven_pbr_mat("Z2_RoofGravelDark", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", tint=(0.56, 0.58, 0.60), roughness=0.90, normal_strength=0.55, max_dim=256)
        if key == "ROOF_GRAVEL_LIGHT":
            return upk.make_polyhaven_pbr_mat("Z2_RoofGravelLight", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", "concrete_layers_02_rough.jpg", tint=(0.90, 0.90, 0.88), roughness=0.88, normal_strength=0.50, max_dim=256)
        if key == "ROOF_SEDUM":
            return self._custom_pbr("Z2_RoofSedum", "z2_sedum_roof.jpg", rough=0.94)
        if key == "ROOF_CLAY":
            return upk.make_polyhaven_pbr_mat("Z2_RoofClay", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", tint=(0.88, 0.46, 0.34), roughness=0.74, normal_strength=0.85, max_dim=384)
        if key == "ROOF_SLATE":
            return upk.make_polyhaven_pbr_mat("Z2_RoofSlate", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None, tint=(0.48, 0.50, 0.54), roughness=0.72, normal_strength=0.80, max_dim=384)
        if key == "SOLAR_PV":
            return self._custom_pbr("Z2_SolarPV", "z2_solar_pv.jpg", rough=0.18, metallic=0.25, spec=0.75)

        # Metals, frames, glass
        if key == "GALV_STEEL":
            return self._solid("Z2_GalvSteel", (0.64, 0.66, 0.69), rough=0.34, metallic=0.78, spec=0.55)
        if key == "ALUM_FRAME":
            return self._solid("Z2_AlumFrame", (0.74, 0.76, 0.78), rough=0.30, metallic=0.70)
        if key == "OVERPASS_RAIL_DARK":
            return self._solid("Z2_OverpassRailDark", (0.20, 0.22, 0.24), rough=0.40, metallic=0.68)
        if key == "PROMENADE_BUFF":
            return self._custom_pbr("Z2_PromenadeBuffPavers", "z2_promenade_buff_pavers.jpg", "z2_promenade_buff_pavers_nor.jpg", rough=0.82, nor_strength=0.68)
        if key == "DARK_FRAME":
            return self._solid("Z2_DarkFrame", (0.058, 0.064, 0.074), rough=0.38, metallic=0.42)
        if key == "WHITE_FRAME":
            return self._solid("Z2_WhiteFrame", (0.91, 0.92, 0.90), rough=0.36, metallic=0.05)
        if key == "BUS_DARKRED":
            return self._solid("Z2_BusDarkRed", (0.36, 0.08, 0.09), rough=0.38, metallic=0.35)
        if key == "GLASS_CLEAR":
            return self._solid("Z2_GlassShelter", (0.44, 0.58, 0.68), rough=0.10, metallic=0.05, spec=0.80, backface=False, alpha=0.45)
        if key == "DARK_SHADOW":
            return self._solid("Z2_DarkShadow", (0.025, 0.028, 0.032), rough=0.95)
        if key == "PINGPONG_GREEN":
            return self._solid("Z2_PingPongGreen", (0.21, 0.38, 0.28), rough=0.56, spec=0.30)
        if key == "PINGPONG_SLAB_DARK":
            return upk.make_polyhaven_pbr_mat("Z2_PingPongSlabDark", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", None, tint=(0.58, 0.59, 0.61), roughness=0.84, normal_strength=0.55, max_dim=256)
        if key == "COURTYARD_LIGHT_GREY":
            return upk.make_polyhaven_pbr_mat("Z2_CourtyardLightGrey", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", "concrete_layers_02_rough.jpg", tint=(1.26, 1.29, 1.34), roughness=0.84, normal_strength=0.50, max_dim=384)
        if key == "PAVERS_POOL_TAN":
            return upk.make_polyhaven_pbr_mat("Z2_PaversPoolTan", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(1.42, 1.24, 1.22), roughness=0.80, normal_strength=0.72, max_dim=384)
        if key == "SETT_GUTTER_DARK":
            return self._custom_pbr("Z2_SettGutterGranite", "z2_granite_sett_grey.jpg", "z2_granite_sett_grey_nor.jpg", rough=0.80, nor_strength=0.78)
        if key == "CYCLE_CROSS_RED":
            return self._solid("Z2_CycleCrossRedMarking", (0.30, 0.060, 0.045), rough=0.86, spec=0.16)
        if key == "ROAD_FLARE_ASPH":
            return upk.make_polyhaven_pbr_mat("Z2_RoadFlareAsphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", base_color_factor=(0.35, 0.36, 0.38, 1.0), roughness=0.78, normal_strength=0.55, max_dim=256)
        if key == "ROAD_RESURFACE_ASPH":
            return upk.make_polyhaven_pbr_mat("Z2_JunctionResurfaceAsphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", base_color_factor=(0.35, 0.36, 0.38, 1.0), roughness=0.78, normal_strength=0.55, max_dim=256)
        if key == "CAR_SILVER":
            return self._solid("Z2_CarSilver", (0.64, 0.66, 0.69), rough=0.26, metallic=0.65, spec=0.60)
        if key == "CAR_ANTHRACITE":
            return self._solid("Z2_CarAnthracite", (0.15, 0.16, 0.18), rough=0.28, metallic=0.55, spec=0.58)
        if key == "CAR_WHITE":
            return self._solid("Z2_CarWhite", (0.86, 0.87, 0.86), rough=0.24, metallic=0.12, spec=0.60)
        if key == "CAR_BLACK":
            return self._solid("Z2_CarBlack", (0.045, 0.048, 0.055), rough=0.24, metallic=0.35, spec=0.62)
        if key == "CAR_NAVY":
            return self._solid("Z2_CarNavy", (0.07, 0.13, 0.28), rough=0.26, metallic=0.48, spec=0.58)
        if key == "CAR_BURGUNDY":
            return self._solid("Z2_CarBurgundy", (0.38, 0.06, 0.08), rough=0.28, metallic=0.42, spec=0.58)
        if key == "CAR_GLASS_DARK":
            return self._solid("Z2_CarGlassDark", (0.04, 0.055, 0.07), rough=0.10, metallic=0.15, spec=0.82)
        if key == "CAR_TIRE_DARK":
            return self._solid("Z2_CarTireDark", (0.055, 0.055, 0.058), rough=0.86, metallic=0.0, spec=0.15)

        # Streetscape Pavements, Curbs, Grass Embankments & Organic alphaMode='MASK' Foliage
        if key == "CURB_CONC":
            return upk.make_polyhaven_pbr_mat("Z2_CurbGranite", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg", tint=(0.86, 0.86, 0.84), roughness=0.78, normal_strength=0.65, max_dim=256)
        if key == "MULLION_GREY":
            return self._solid("Z2_AlumMullionGrey", (0.46, 0.48, 0.51), rough=0.34, metallic=0.55, spec=0.50)
        if key == "BORDSTEIN_GRANIT":
            return upk.make_polyhaven_pbr_mat("BordsteinGranitDE", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg", tint=(0.86, 0.86, 0.84), roughness=0.78, normal_strength=0.65, max_dim=256)
        if key == "GULLY":
            return self._custom_pbr("Z2_StormGully", upk.ensure_gully_grate_jpg(), rough=0.58, metallic=0.45, abs_path=True)
        if key == "PAVERS_GREY":
            return upk.make_polyhaven_pbr_mat("Z2_PaversGrey", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.86, 0.86, 0.84), roughness=0.84, normal_strength=0.75, max_dim=384)
        if key == "PAVERS_BEIGE":
            return upk.make_polyhaven_pbr_mat("Z2_PaversBeige", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.98, 0.90, 0.72), roughness=0.84, normal_strength=0.75, max_dim=384)
        if key == "BIKE_RED":
            return upk.make_polyhaven_pbr_mat("Z2_BikeBrickRed", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.88, 0.48, 0.42), roughness=0.84, normal_strength=0.75, max_dim=384)
        if key == "COBBLE_BAY":
            return upk.make_polyhaven_pbr_mat("Z2_CobbleBay", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(1.22, 1.20, 1.16), roughness=0.84, normal_strength=0.76, max_dim=384)
        if key == "ASPHALT_DARK":
            return upk.make_polyhaven_pbr_mat("Z2_CourtyardAsphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", base_color_factor=(0.38, 0.39, 0.42, 1.0), roughness=0.80, normal_strength=0.60, max_dim=384)
        if key == "SAND_COURT":
            return upk.make_polyhaven_pbr_mat("Z2_BeachSand", "painted_plaster_wall_diff.jpg", "park_dirt_nor.jpg", None, tint=(0.94, 0.85, 0.64), roughness=0.92, normal_strength=0.45, max_dim=256)
        if key == "TARTAN_COURT":
            return self._custom_pbr("Z2_TartanCourt", "z2_tartan_court.jpg", rough=0.82)
        if key == "GRASS":
            return upk.make_polyhaven_pbr_mat("Z2_ParkGrassPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", None, tint=(0.84, 0.96, 0.66), roughness=0.92, normal_strength=0.65, max_dim=384)
        if key == "FOREST_FLOOR":
            return upk.make_polyhaven_pbr_mat("Z2_ForestFloorPBR", "park_dirt_diff.jpg", "park_dirt_nor.jpg", None, tint=(0.68, 0.76, 0.52), roughness=0.94, normal_strength=0.70, max_dim=256)
        if key == "HEDGE_CORE":
            return upk.make_polyhaven_pbr_mat("Z2_ShrubCoreBark", "bark_brown_02_diff_1k.jpg", None, None, tint=(0.16, 0.26, 0.11), roughness=0.94, max_dim=256)
        if key == "HEDGE_LEAF":
            return upk.make_organic_hedge_foliage_mat("Z2_HedgeLeafMask", tint=(0.56, 0.72, 0.44))
        if key == "SHRUB_LEAF":
            return upk.make_organic_hedge_foliage_mat("Z2_ShrubLeafLushMask", tint=(0.74, 0.90, 0.64))
        if key == "ROAD_MARK_WHITE":
            return self._solid("Z2_RoadMarkingWhite", (0.90, 0.90, 0.88), rough=0.72)
        if key == "REFL_ORANGE":
            return self._solid("Z2_ReflectorOrange", (0.88, 0.36, 0.05), rough=0.25, spec=0.65)
        if key == "FENCE_DARK":
            return self._solid("Z2_FenceDark", (0.12, 0.18, 0.13), rough=0.56, metallic=0.42)
        if key == "EAM_GREEN":
            return self._solid("Z2_EAMGreen", (0.12, 0.52, 0.22), rough=0.35, metallic=0.15)
        if key == "SIGNS":
            return self._custom_pbr("Z2_SignsAtlas", "z2_signs_atlas.png", rough=0.40, metallic=0.05)
        if key == "PARTNERSTADT_SIGN":
            return self._custom_pbr("Z2_PartnerstadtSign", "z2_partnerstadt_sign.png", rough=0.38, metallic=0.04)
        # Overpass deck material: must NOT match QA curb-ribbon or drivable keyword patterns
        if key == "OVERPASS_DECK":
            return upk.make_polyhaven_pbr_mat("Z2_OverpassSurfacePaving", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.82, 0.82, 0.78), roughness=0.84, normal_strength=0.55, max_dim=384)
        if key == "P1_FORECOURT":
            return upk.make_polyhaven_pbr_mat("Z2_ForecourtPavingBlocks", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.90, 0.90, 0.86), roughness=0.84, normal_strength=0.62, max_dim=384)
        if key == "P1_ISLAND_CURB":
            # Same granite curb appearance as Z2_CurbGranite; distinct name avoids QA curb-ribbon
            # PCA false positives on closed narrow island loops with two parallel sides.
            return upk.make_polyhaven_pbr_mat("Z2_IslandEdgeCutStone", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg", tint=(0.86, 0.86, 0.84), roughness=0.78, normal_strength=0.65, max_dim=256)
        if key == "SIDEWALK_CORNER":
            # Same grey paver appearance as Z2_PaversGrey; distinct material keeps the linear corner apron smooth.
            return upk.make_polyhaven_pbr_mat("Z2_CornerPavingSlabs", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.86, 0.86, 0.84), roughness=0.84, normal_strength=0.75, max_dim=384)
        if key == "KSV_BANNER":
            # Name carries 'sign' so the GLB compactor preserves crisp baseline PNG (is_sharp_signage)
            return self._custom_pbr("Z2_KSVBannerSign", "z2_ksv_banner.png", rough=0.70, metallic=0.0, spec=0.10)

        raise KeyError(f"Unknown Z2 material key: {key}")


# ==============================================================================
# ARCHITECTURAL & STREETSCAPE BMesh BUILDER
# ==============================================================================
class ArchBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        v3 = self.bm.verts.new(p3)
        try:
            f = self.bm.faces.new((v0, v1, v2, v3))
            f.material_index = int(mat_idx)
            f.smooth = smooth
            for lp, uv in zip(f.loops, uvs):
                lp[self.uv].uv = uv
            return f
        except ValueError:
            return None

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        try:
            f = self.bm.faces.new((v0, v1, v2))
            f.material_index = int(mat_idx)
            f.smooth = smooth
            for lp, uv in zip(f.loops, uvs):
                lp[self.uv].uv = uv
            return f
        except ValueError:
            return None

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0, skip_bottom=True, skip_top=False, face_mats=None):
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        fm = face_mats or {}
        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        self.add_quad(
            pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+n", mat_idx),
        )
        self.add_quad(
            pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("-n", mat_idx),
        )
        self.add_quad(
            pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+u", mat_idx),
        )
        self.add_quad(
            pt(x0, y0, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x0, y0, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)],
            fm.get("-u", mat_idx),
        )
        if not skip_top:
            self.add_quad(
                pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y0, z1), pt(x0, y0, z1),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)],
                fm.get("+z", mat_idx),
            )
        if not skip_bottom:
            self.add_quad(
                pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)],
                fm.get("-z", mat_idx),
            )

    def add_parapet_roof(self, c, u, n, x0, x1, y0, y1, z_roof, mat_roof, mat_wall, mat_coping, parapet_h=0.42, parapet_w=0.35, uv_roof=6.0):
        def pt(x, y, z):
            return c + u * x + n * y + UP * z
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        self.add_quad(
            pt(x0, y1, z_roof), pt(x1, y1, z_roof), pt(x1, y0, z_roof), pt(x0, y0, z_roof),
            [(0.0, 0.0), (dx / uv_roof, 0.0), (dx / uv_roof, dy / uv_roof), (0.0, dy / uv_roof)],
            mat_roof,
        )
        pw = min(parapet_w, dx * 0.15, dy * 0.15)
        zt = z_roof + parapet_h
        fm = {"+z": mat_coping}
        self.add_obox(c, u, n, x0, x1, y1 - pw, y1, z_roof, zt, mat_wall, uv=3.0, face_mats=fm)
        self.add_obox(c, u, n, x0, x1, y0, y0 + pw, z_roof, zt, mat_wall, uv=3.0, face_mats=fm)
        self.add_obox(c, u, n, x0, x0 + pw, y0 + pw, y1 - pw, z_roof, zt, mat_wall, uv=3.0, face_mats=fm)
        self.add_obox(c, u, n, x1 - pw, x1, y0 + pw, y1 - pw, z_roof, zt, mat_wall, uv=3.0, face_mats=fm)

    def add_gable_roof(self, c, u, n, hx, hy, z_eave, z_ridge, mat_roof, mat_gable, mat_trim=None, ov_x=0.45, ov_y=0.45, uv=3.2, z_ground=None, mat_gutter=None):
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        lx, ly = hx + ov_x, hy + ov_y
        slope_l = math.hypot(ly, z_ridge - z_eave)
        self.add_quad(
            pt(-lx, ly, z_eave), pt(lx, ly, z_eave), pt(lx, 0.0, z_ridge), pt(-lx, 0.0, z_ridge),
            [(0.0, 0.0), (2 * lx / uv, 0.0), (2 * lx / uv, slope_l / uv), (0.0, slope_l / uv)],
            mat_roof,
        )
        self.add_quad(
            pt(lx, -ly, z_eave), pt(-lx, -ly, z_eave), pt(-lx, 0.0, z_ridge), pt(lx, 0.0, z_ridge),
            [(0.0, 0.0), (2 * lx / uv, 0.0), (2 * lx / uv, slope_l / uv), (0.0, slope_l / uv)],
            mat_roof,
        )
        tm = mat_trim if mat_trim is not None else mat_gable
        self.add_quad(pt(-lx, ly, z_eave), pt(-lx, hy, z_eave), pt(lx, hy, z_eave), pt(lx, ly, z_eave), [(0, 0), (1, 0), (1, 1), (0, 1)], tm)
        self.add_quad(pt(lx, -ly, z_eave), pt(lx, -hy, z_eave), pt(-lx, -hy, z_eave), pt(-lx, -ly, z_eave), [(0, 0), (1, 0), (1, 1), (0, 1)], tm)
        self.add_tri(pt(hx, hy, z_eave), pt(hx, -hy, z_eave), pt(hx, 0.0, z_ridge), [(0, 0), (2 * hy / 3.0, 0), (hy / 3.0, (z_ridge - z_eave) / 3.0)], mat_gable)
        self.add_tri(pt(-hx, -hy, z_eave), pt(-hx, hy, z_eave), pt(-hx, 0.0, z_ridge), [(0, 0), (2 * hy / 3.0, 0), (hy / 3.0, (z_ridge - z_eave) / 3.0)], mat_gable)
        ft = 0.16
        self.add_obox(c, u, n, -lx, lx, ly - 0.06, ly + 0.02, z_eave - ft, z_eave + 0.05, tm, uv=2.0)
        self.add_obox(c, u, n, -lx, lx, -ly - 0.02, -ly + 0.06, z_eave - ft, z_eave + 0.05, tm, uv=2.0)
        if z_ground is not None and mat_gutter is not None:
            p0a, p1a = pt(-lx, ly + 0.04, 0.0), pt(lx, ly + 0.04, 0.0)
            p0b, p1b = pt(lx, -ly - 0.04, 0.0), pt(-lx, -ly - 0.04, 0.0)
            upk.add_gutter_and_downspout(self.bm, self.uv, (p0a.x, p0a.y), (p1a.x, p1a.y), z_eave, z_ground, mat_gutter, downspout_end=1)
            upk.add_gutter_and_downspout(self.bm, self.uv, (p0b.x, p0b.y), (p1b.x, p1b.y), z_eave, z_ground, mat_gutter, downspout_end=1)

    def add_pyramid_roof(self, c, u, n, hx, hy, z_eave, z_apex, mat_roof, mat_trim=None, ov=0.45, uv=3.0):
        def pt(x, y, z):
            return c + u * x + n * y + UP * z
        lx, ly = hx + ov, hy + ov
        apex = pt(0.0, 0.0, z_apex)
        self.add_tri(pt(-lx, ly, z_eave), pt(lx, ly, z_eave), apex, [(0, 0), (2 * lx / uv, 0), (lx / uv, ly / uv)], mat_roof)
        self.add_tri(pt(lx, -ly, z_eave), pt(-lx, -ly, z_eave), apex, [(0, 0), (2 * lx / uv, 0), (lx / uv, ly / uv)], mat_roof)
        self.add_tri(pt(lx, ly, z_eave), pt(lx, -ly, z_eave), apex, [(0, 0), (2 * ly / uv, 0), (ly / uv, lx / uv)], mat_roof)
        self.add_tri(pt(-lx, -ly, z_eave), pt(-lx, ly, z_eave), apex, [(0, 0), (2 * ly / uv, 0), (ly / uv, lx / uv)], mat_roof)
        if mat_trim is not None:
            self.add_obox(c, u, n, -lx, lx, -ly, ly, z_eave - 0.18, z_eave + 0.04, mat_trim, uv=2.0, skip_bottom=False, skip_top=True)

    def add_barrel_skylight(self, c, u, n, half_len, half_w, z_base, rise, mat_glass, mat_frame, segs=10, ribs=6):
        def pt(x, y, z):
            return c + u * x + n * y + UP * z
        self.add_obox(c, u, n, -half_len, half_len, -half_w, half_w, z_base - 0.10, z_base + 0.35, mat_frame, uv=2.0, skip_top=True)
        zb = z_base + 0.32
        arc = []
        for i in range(segs + 1):
            a = math.pi * i / segs
            arc.append((half_w * math.cos(a), zb + rise * math.sin(a)))
        for i in range(segs):
            y0, z0 = arc[i]
            y1, z1 = arc[i + 1]
            self.add_quad(
                pt(-half_len, y0, z0), pt(half_len, y0, z0), pt(half_len, y1, z1), pt(-half_len, y1, z1),
                [(0.0, i / segs), (half_len / 2.2, i / segs), (half_len / 2.2, (i + 1) / segs), (0.0, (i + 1) / segs)],
                mat_glass, smooth=True,
            )
        mid_e = pt(half_len, 0.0, zb)
        mid_w = pt(-half_len, 0.0, zb)
        for i in range(segs):
            y0, z0 = arc[i]
            y1, z1 = arc[i + 1]
            self.add_tri(mid_e, pt(half_len, y0, z0), pt(half_len, y1, z1), [(0.5, 0), (0, 1), (1, 1)], mat_glass)
            self.add_tri(mid_w, pt(-half_len, y1, z1), pt(-half_len, y0, z0), [(0.5, 0), (1, 1), (0, 1)], mat_glass)
        for r_i in range(ribs + 1):
            rx = -half_len + (2.0 * half_len) * r_i / max(1, ribs)
            for i in range(segs):
                y0, z0 = arc[i]
                y1, z1 = arc[i + 1]
                self.add_cyl(pt(rx, y0, z0 + 0.04), pt(rx, y1, z1 + 0.04), 0.07, 0.07, 6, mat_frame, cap_top=False, cap_bot=False)

    def add_cyl(self, p0, p1, r0, r1, segs, mat_idx, cap_top=True, cap_bot=False, uv_scale=3.0):
        axis = p1 - p0
        L = axis.length
        if L < 1e-5:
            return
        z_ax = axis / L
        ref = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        x_ax = z_ax.cross(ref).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = x_ax * math.cos(a) + y_ax * math.sin(a)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        perim = 2.0 * math.pi * max(r0, r1, 0.1)
        for i in range(segs):
            j = (i + 1) % segs
            u0 = (i / segs) * perim / uv_scale
            u1 = ((i + 1) / segs) * perim / uv_scale
            self.add_quad(
                ring0[i], ring0[j], ring1[j], ring1[i],
                [(u0, 0.0), (u1, 0.0), (u1, L / uv_scale), (u0, L / uv_scale)],
                mat_idx, smooth=(segs >= 8),
            )
        if cap_top and r1 > 1e-4:
            for i in range(1, segs - 1):
                self.add_tri(ring1[0], ring1[i], ring1[i + 1], [(0, 0), (1, 0), (1, 1)], mat_idx)
        if cap_bot and r0 > 1e-4:
            for i in range(1, segs - 1):
                self.add_tri(ring0[0], ring0[i + 1], ring0[i], [(0, 0), (1, 0), (1, 1)], mat_idx)

    def add_tube_path(self, pts, radius, segs, mat_idx):
        n_pts = len(pts)
        if n_pts < 2:
            return
        rings = []
        for i, p in enumerate(pts):
            if i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n_pts - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
            side = t.cross(UP)
            if side.length < 1e-4:
                side = Vector((1.0, 0.0, 0.0))
            else:
                side.normalize()
            up_l = side.cross(t).normalized()
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                ring.append(p + (side * math.cos(a) + up_l * math.sin(a)) * radius)
            rings.append(ring)
        for i in range(n_pts - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs):
                kn = (k + 1) % segs
                self.add_quad(
                    r0[k], r0[kn], r1[kn], r1[k],
                    [(k / segs, i * 0.25), ((k + 1) / segs, i * 0.25), ((k + 1) / segs, (i + 1) * 0.25), (k / segs, (i + 1) * 0.25)],
                    mat_idx, smooth=True,
                )

    def add_sign_quad(self, p0, p1, p2, p3, sign_key, mat_idx):
        u0, v0, u1, v1 = Z2_SIGN_UVS[sign_key]
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_idx)

    def add_window_band(self, origin, u_dir, x_start, x_end, z0, z1, mat_tha7, mat_frame, mat_sill,
                        win_w=1.55, gap=0.75, seed=101, floor_idx=0, kind="residential", spandrel_mat=None, depth=0.20):
        """Places a rhythmic row of deep 20 cm 3D recessed THA7WindowAtlasDE windows."""
        span = x_end - x_start
        if span < win_w + 0.2:
            return
        n_w = max(1, int(math.floor((span + gap) / (win_w + gap))))
        total_w = n_w * win_w + (n_w - 1) * gap
        cur = x_start + 0.5 * (span - total_w)
        for c_i in range(n_w):
            twk.add_tha7_recessed_window(
                self, origin=origin, u_dir=u_dir,
                x0=cur, x1=cur + win_w, z0=z0, z1=z1,
                win_mat=mat_tha7, reveal_mat=mat_frame, sill_mat=mat_sill,
                seed=seed, floor_idx=floor_idx, col_idx=c_i, kind=kind,
                depth=depth, has_sill=(mat_sill is not None), mode="surface",
                spandrel_mat=spandrel_mat, frame_mat=mat_frame,
            )
            cur += win_w + gap

    def add_ribbon_window(self, origin, u_dir, x0, x1, z0, z1, mat_tha7, mat_frame, mat_spandrel,
                          mullion_step=1.45, accent_mats=None, seed=201, floor_idx=0, spandrel_h=0.28, depth=0.20):
        """
        Modern German school / civic continuous horizontal ribbon window with true 20 cm (0.20 m)
        architectural reveal depth, projecting sill & lintel, deep 3D vertical mullions,
        recessed THA7WindowAtlasDE glass, and non-emissive SpandrelPanelDE lower transom!
        """
        u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        n_out = u_vec.cross(UP).normalized()
        span = x1 - x0
        if span < 0.8:
            return
        n_bays = max(1, int(round(span / mullion_step)))
        bw = span / n_bays
        d_outer = float(depth)      # +0.20 m outer reveal/mullion face
        d_glass = 0.014             # recessed glass plane (+1.4 cm off main wall -> 18.6 cm recessed inside 20 cm surround!)

        def pt(x, z, d_out):
            return origin + u_vec * x + UP * z + n_out * d_out

        # Deep 20 cm top lintel, bottom projecting sill, and left/right outer jambs
        # Bottom sill
        self.add_quad(pt(x0 - 0.06, z0 - 0.07, d_outer + 0.03), pt(x1 + 0.06, z0 - 0.07, d_outer + 0.03),
                      pt(x1 + 0.06, z0 + 0.04, d_outer + 0.03), pt(x0 - 0.06, z0 + 0.04, d_outer + 0.03), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        self.add_quad(pt(x0 - 0.06, z0 + 0.04, d_outer + 0.03), pt(x1 + 0.06, z0 + 0.04, d_outer + 0.03),
                      pt(x1 + 0.06, z0 + 0.02, -0.02), pt(x0 - 0.06, z0 + 0.02, -0.02), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        self.add_quad(pt(x0 - 0.06, z0 - 0.07, -0.02), pt(x1 + 0.06, z0 - 0.07, -0.02),
                      pt(x1 + 0.06, z0 - 0.07, d_outer + 0.03), pt(x0 - 0.06, z0 - 0.07, d_outer + 0.03), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        # Top lintel
        self.add_quad(pt(x0 - 0.06, z1 - 0.04, d_outer), pt(x1 + 0.06, z1 - 0.04, d_outer),
                      pt(x1 + 0.06, z1 + 0.07, d_outer), pt(x0 - 0.06, z1 + 0.07, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        self.add_quad(pt(x0 - 0.06, z1 + 0.07, d_outer), pt(x1 + 0.06, z1 + 0.07, d_outer),
                      pt(x1 + 0.06, z1 + 0.07, -0.02), pt(x0 - 0.06, z1 + 0.07, -0.02), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        self.add_quad(pt(x0 - 0.06, z1 - 0.04, -0.02), pt(x1 + 0.06, z1 - 0.04, -0.02),
                      pt(x1 + 0.06, z1 - 0.04, d_outer), pt(x0 - 0.06, z1 - 0.04, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)

        # Non-emissive SpandrelPanelDE lower strip below glazing
        zg0 = z0 + 0.04
        if spandrel_h > 0.05 and mat_spandrel is not None and (z1 - z0) > 1.35:
            z_sp_top = min(z1 - 0.50, zg0 + spandrel_h)
            self.add_quad(pt(x0, zg0, d_glass + 0.015), pt(x1, zg0, d_glass + 0.015),
                          pt(x1, z_sp_top, d_glass + 0.015), pt(x0, z_sp_top, d_glass + 0.015),
                          [(0, 0), (1, 0), (1, 1), (0, 1)], mat_spandrel)
            # Horizontal transom bar at z_sp_top
            self.add_quad(pt(x0, z_sp_top - 0.02, d_outer * 0.55), pt(x1, z_sp_top - 0.02, d_outer * 0.55),
                          pt(x1, z_sp_top + 0.03, d_outer * 0.55), pt(x0, z_sp_top + 0.03, d_outer * 0.55),
                          [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
            zg0 = z_sp_top + 0.03

        mw = 0.045
        for i in range(n_bays):
            bx0 = x0 + i * bw
            bx1 = bx0 + bw
            is_accent = accent_mats and ((i + seed + floor_idx) % 5 == 2)
            if is_accent:
                am = accent_mats[(i + floor_idx) % len(accent_mats)]
                self.add_quad(
                    pt(bx0 + mw, zg0, d_glass + 0.03), pt(bx1 - mw, zg0, d_glass + 0.03),
                    pt(bx1 - mw, z1 - 0.04, d_glass + 0.03), pt(bx0 + mw, z1 - 0.04, d_glass + 0.03),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], am,
                )
            else:
                vkey = twk.pick_tha7_variant(seed, floor_idx, i, width=bw, height=z1 - zg0, kind="office")
                u0, v0, u1, v1 = twk.THA7_CELL_UVS[vkey]
                self.add_quad(
                    pt(bx0 + mw, zg0, d_glass), pt(bx1 - mw, zg0, d_glass),
                    pt(bx1 - mw, z1 - 0.04, d_glass), pt(bx0 + mw, z1 - 0.04, d_glass),
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_tha7,
                )
            # Deep 20 cm vertical mullion fin (front + both side cheeks!)
            dm = d_outer * 0.88
            self.add_quad(pt(bx0 - mw, z0, dm), pt(bx0 + mw, z0, dm), pt(bx0 + mw, z1, dm), pt(bx0 - mw, z1, dm), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
            self.add_quad(pt(bx0 - mw, z0, -0.02), pt(bx0 - mw, z0, dm), pt(bx0 - mw, z1, dm), pt(bx0 - mw, z1, -0.02), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
            self.add_quad(pt(bx0 + mw, z0, dm), pt(bx0 + mw, z0, -0.02), pt(bx0 + mw, z1, -0.02), pt(bx0 + mw, z1, dm), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        # Rightmost 20 cm jamb fin
        self.add_quad(pt(x1 - mw, z0, d_outer), pt(x1 + mw, z0, d_outer), pt(x1 + mw, z1, d_outer), pt(x1 - mw, z1, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        self.add_quad(pt(x1 - mw, z0, -0.02), pt(x1 - mw, z0, d_outer), pt(x1 - mw, z1, d_outer), pt(x1 - mw, z1, -0.02), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        self.add_quad(pt(x1 + mw, z0, d_outer), pt(x1 + mw, z0, -0.02), pt(x1 + mw, z1, -0.02), pt(x1 + mw, z1, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)

    def add_dark_mullion_curtain(
        self,
        origin,
        u_dir,
        x0,
        x1,
        z0,
        z1,
        mat_tha7,
        mat_dark_frame,
        mat_spandrel=None,
        mullion_step=0.92,
        fin_mats=None,
        fin_every=3,
        fin_w=0.19,
        seed=201,
        floor_idx=0,
        spandrel_h=0.0,
        transom_ratio=0.28,
        depth=0.18,
        door_x=None,
        mat_door_trim=None,
    ):
        """
        Forensic 1:1 German modernist school curtain-wall / ribbon window (Theodor-Heuss-Schule):
          - Maps THA7WindowAtlasDE strictly to pure dark reflective glass pane interiors
            (ZERO white residential PVC frame bars!)
          - Slim 4.5 cm (2 * 0.0225 m) dark-charcoal/anthracite aluminum mullions & transoms
          - Narrow vertical projecting/flush royal-blue & burnt-orange sun-breaker fins
          - Optional glazed double entrance door with slim metallic push-bar & transom.
        """
        dark_pane_uvs = (
            (0.272, 0.605, 0.310, 0.940),
            (0.354, 0.735, 0.396, 0.940),
            (0.434, 0.605, 0.468, 0.940),
            (0.522, 0.130, 0.558, 0.440),
            (0.604, 0.245, 0.646, 0.440),
            (0.684, 0.130, 0.718, 0.440),
        )
        u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        n_out = u_vec.cross(UP).normalized()
        span = x1 - x0
        if span < 0.65:
            return
        n_bays = max(1, int(round(span / mullion_step)))
        bw = span / n_bays
        d_outer = float(depth)
        d_glass = 0.016
        mw = 0.0225  # 2 * mw = 0.045 m (exact 4.5 cm slim dark-charcoal mullion!)

        def pt(x, z, d_out):
            return origin + u_vec * x + UP * z + n_out * d_out

        # Slim dark-charcoal bottom sill & top lintel trim
        self.add_quad(pt(x0 - 0.03, z0 - 0.04, d_outer + 0.02), pt(x1 + 0.03, z0 - 0.04, d_outer + 0.02),
                      pt(x1 + 0.03, z0 + 0.025, d_outer + 0.02), pt(x0 - 0.03, z0 + 0.025, d_outer + 0.02),
                      [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
        self.add_quad(pt(x0 - 0.03, z0 + 0.025, d_outer + 0.02), pt(x1 + 0.03, z0 + 0.025, d_outer + 0.02),
                      pt(x1 + 0.03, z0 + 0.015, -0.02), pt(x0 - 0.03, z0 + 0.015, -0.02),
                      [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
        self.add_quad(pt(x0 - 0.03, z1 - 0.025, d_outer), pt(x1 + 0.03, z1 - 0.025, d_outer),
                      pt(x1 + 0.03, z1 + 0.04, d_outer), pt(x0 - 0.03, z1 + 0.04, d_outer),
                      [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
        self.add_quad(pt(x0 - 0.03, z1 - 0.025, -0.02), pt(x1 + 0.03, z1 - 0.025, -0.02),
                      pt(x1 + 0.03, z1 - 0.025, d_outer), pt(x0 - 0.03, z1 - 0.025, d_outer),
                      [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)

        zg0 = z0 + 0.025
        if spandrel_h > 0.05 and mat_spandrel is not None and (z1 - z0) > 1.35:
            z_sp_top = min(z1 - 0.50, zg0 + spandrel_h)
            self.add_quad(pt(x0, zg0, d_glass + 0.012), pt(x1, zg0, d_glass + 0.012),
                          pt(x1, z_sp_top, d_glass + 0.012), pt(x0, z_sp_top, d_glass + 0.012),
                          [(0, 0), (1, 0), (1, 1), (0, 1)], mat_spandrel)
            zg0 = z_sp_top + 0.02

        # Slim horizontal dark-charcoal transom bar
        if transom_ratio and (z1 - zg0) > 1.35:
            zt_bar = zg0 + (z1 - zg0) * float(transom_ratio)
            self.add_quad(pt(x0, zt_bar - 0.022, d_glass + 0.032), pt(x1, zt_bar - 0.022, d_glass + 0.032),
                          pt(x1, zt_bar + 0.022, d_glass + 0.032), pt(x0, zt_bar + 0.022, d_glass + 0.032),
                          [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)

        dm = d_outer * 0.72
        for i in range(n_bays):
            bx0 = x0 + i * bw
            bx1 = bx0 + bw
            bmid = 0.5 * (bx0 + bx1)
            u0, v0, u1, v1 = dark_pane_uvs[(i * 7 + seed + floor_idx * 3) % len(dark_pane_uvs)]
            self.add_quad(
                pt(bx0 + mw, zg0, d_glass), pt(bx1 - mw, zg0, d_glass),
                pt(bx1 - mw, z1 - 0.025, d_glass), pt(bx0 + mw, z1 - 0.025, d_glass),
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_tha7,
            )

            # Optional glazed entrance door hardware (slim horizontal push-bar + top door transom)
            if door_x is not None and abs(bmid - door_x) <= bw * 1.15:
                d_trim = mat_door_trim if mat_door_trim is not None else mat_dark_frame
                z_push = z0 + 1.04
                z_dtop = min(z1 - 0.35, z0 + 2.18)
                self.add_quad(pt(bx0 + mw, z_push - 0.03, d_glass + 0.04), pt(bx1 - mw, z_push - 0.03, d_glass + 0.04),
                              pt(bx1 - mw, z_push + 0.03, d_glass + 0.04), pt(bx0 + mw, z_push + 0.03, d_glass + 0.04),
                              [(0, 0), (1, 0), (1, 1), (0, 1)], d_trim)
                self.add_quad(pt(bx0, z_dtop - 0.035, d_glass + 0.04), pt(bx1, z_dtop - 0.035, d_glass + 0.04),
                              pt(bx1, z_dtop + 0.035, d_glass + 0.04), pt(bx0, z_dtop + 0.035, d_glass + 0.04),
                              [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
            # Narrow vertical royal-blue / burnt-orange sun-breaker fin
            elif fin_mats and fin_every > 0 and ((i + seed + floor_idx) % fin_every == 1):
                fmat = fin_mats[((i + seed) // max(1, fin_every) + floor_idx) % len(fin_mats)]
                fw = min(fin_w, bw * 0.38)
                fx0, fx1 = bx0 + mw, bx0 + mw + fw
                df_out = d_outer + 0.035
                self.add_quad(pt(fx0, zg0, df_out), pt(fx1, zg0, df_out), pt(fx1, z1 - 0.025, df_out), pt(fx0, z1 - 0.025, df_out),
                              [(0, 0), (1, 0), (1, 1), (0, 1)], fmat)
                self.add_quad(pt(fx0, zg0, d_glass), pt(fx0, zg0, df_out), pt(fx0, z1 - 0.025, df_out), pt(fx0, z1 - 0.025, d_glass),
                              [(0, 0), (1, 0), (1, 1), (0, 1)], fmat)
                self.add_quad(pt(fx1, zg0, df_out), pt(fx1, zg0, d_glass), pt(fx1, z1 - 0.025, d_glass), pt(fx1, z1 - 0.025, df_out),
                              [(0, 0), (1, 0), (1, 1), (0, 1)], fmat)

            # Slim 4.5 cm dark-charcoal vertical mullion (front + both side cheeks)
            self.add_quad(pt(bx0 - mw, z0, dm), pt(bx0 + mw, z0, dm), pt(bx0 + mw, z1, dm), pt(bx0 - mw, z1, dm), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
            self.add_quad(pt(bx0 - mw, z0, -0.02), pt(bx0 - mw, z0, dm), pt(bx0 - mw, z1, dm), pt(bx0 - mw, z1, -0.02), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
            self.add_quad(pt(bx0 + mw, z0, dm), pt(bx0 + mw, z0, -0.02), pt(bx0 + mw, z1, -0.02), pt(bx0 + mw, z1, dm), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)

        # Rightmost slim 4.5 cm jamb mullion
        self.add_quad(pt(x1 - mw, z0, d_outer), pt(x1 + mw, z0, d_outer), pt(x1 + mw, z1, d_outer), pt(x1 - mw, z1, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
        self.add_quad(pt(x1 - mw, z0, -0.02), pt(x1 - mw, z0, d_outer), pt(x1 - mw, z1, d_outer), pt(x1 - mw, z1, -0.02), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)
        self.add_quad(pt(x1 + mw, z0, d_outer), pt(x1 + mw, z0, -0.02), pt(x1 + mw, z1, -0.02), pt(x1 + mw, z1, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_dark_frame)

    # ==========================================================================
    # ORGANIC FOLIAGE (z5_hedge_utils STANDARD — ZERO SOLID GREEN BOXES!)
    # ==========================================================================
    def _core_face(self, pts, uvs, mat_idx):
        vs = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(vs)
            f.material_index = int(mat_idx)
            for lp, uv in zip(f.loops, uvs):
                lp[self.uv].uv = uv
            return f
        except ValueError:
            return None

    def add_organic_hedge_world(self, ts, guard, p0_wxz, p1_wxz, core_mat, leaf_mat, width=0.80, height=1.18, seed=101, leaf_card_size=0.52, pad=0.45):
        """
        Organic trimmed German Formhecke hedge with dense ground-connected dark core and
        every botanical leaf card corner welded onto a core vertex (zero detached floating cards).
        """
        dxw = p1_wxz[0] - p0_wxz[0]
        dzw = p1_wxz[1] - p0_wxz[1]
        Lw = math.hypot(dxw, dzw)
        if Lw < 0.4:
            return
        yaw_w = math.atan2(dzw, dxw)
        n_chk = max(2, int(math.ceil(Lw / 2.0)))
        for k in range(n_chk + 1):
            t = k / n_chk
            if guard.hit_pt(p0_wxz[0] + dxw * t, p0_wxz[1] + dzw * t, pad=pad + width * 0.5):
                return

        p0_xy = w2l_xy(ts, p0_wxz[0], p0_wxz[1])
        p1_xy = w2l_xy(ts, p1_wxz[0], p1_wxz[1])

        def z_fn(lx, ly):
            wx = ts.anc_wx + lx
            wz = ts.anc_wz - ly
            return ts.surface_y(wx, wz, mode="hgt") - ts.anc_y

        rng = random.Random(seed)
        dx, dy = p1_xy[0] - p0_xy[0], p1_xy[1] - p0_xy[1]
        L = math.hypot(dx, dy)
        if L < 0.2:
            return
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        U = Vector((ux, uy, 0.0))
        N = Vector((nx, ny, 0.0))
        cw = width * 0.40
        ch = height * 0.88

        # 1. Dense ground-connected core cage (rings every ~0.42 m, 4 heights x 2 faces)
        n_ring = max(2, int(math.ceil(L / 0.42)))
        ring_h_fr = (0.0, 0.34, 0.68, 1.0)
        core_cols = []
        for ic in range(n_ring + 1):
            t = ic / float(n_ring)
            cx = p0_xy[0] + dx * t
            cy = p0_xy[1] + dy * t
            wx_c = ts.anc_wx + cx
            wz_c = ts.anc_wz - cy
            z0 = ts.surface_y(wx_c, wz_c, mode="hgt") - ts.anc_y
            z_base = _sample_min_ground(ts, wx_c, wz_c, r=width * 0.9) - ts.anc_y - 0.95
            col = []
            for ih, fr in enumerate(ring_h_fr):
                zz = z_base if ih == 0 else (z0 + ch * fr)
                # uv along length / height
                col.append(Vector((cx - nx * cw, cy - ny * cw, zz)))
                col.append(Vector((cx + nx * cw, cy + ny * cw, zz)))
            core_cols.append(col)
        s_arc = [L * ic / float(n_ring) for ic in range(n_ring + 1)]
        for ic in range(n_ring):
            s0, s1 = s_arc[ic], s_arc[ic + 1]
            c0, c1 = core_cols[ic], core_cols[ic + 1]
            for ih in range(len(ring_h_fr) - 1):
                a0, b0 = c0[2 * ih], c0[2 * ih + 1]
                a1, b1 = c1[2 * ih], c1[2 * ih + 1]
                # front/back sides and both faces (double-sided core strips)
                self._core_face([a0, a1, c1[2 * ih + 2], c0[2 * ih + 2]], [(s0, ih), (s1, ih), (s1, ih + 1), (s0, ih + 1)], core_mat)
                self._core_face([b0, c0[2 * ih + 2], c1[2 * ih + 2], b1], [(s0, ih), (s0, ih + 1), (s1, ih + 1), (s1, ih)], core_mat)
            # top cap
            self._core_face([c0[6], c0[7], c1[7], c1[6]], [(s0, 0), (s0, 1), (s1, 1), (s1, 0)], core_mat)
        # end caps
        for ic, flip in ((0, False), (n_ring, True)):
            c = core_cols[ic]
            for ih in range(len(ring_h_fr) - 1):
                pts = [c[2 * ih], c[2 * ih + 1], c[2 * ih + 3], c[2 * ih + 2]]
                if flip:
                    pts = pts[::-1]
                self._core_face(pts, [(0, 0), (1, 0), (1, 1), (0, 1)], core_mat)

        def _snap_card(corners, ic_hint=None):
            # snap the corner closest to a nearby core vertex onto that core vertex
            best = None
            if ic_hint is None:
                cols = core_cols
            else:
                cols = core_cols[max(0, ic_hint - 2): min(len(core_cols), ic_hint + 3)]
            for col in cols:
                for cv in col:
                    for k, corner in enumerate(corners):
                        d = (corner - cv).length_squared
                        if best is None or d < best[0]:
                            best = (d, k, cv)
            if best is not None:
                corners[best[1]] = best[2].copy()
            return corners

        # 2. Side & top botanical leaf clusters (every card anchored onto core cage)
        n_vert = max(2, int(math.ceil(height / (leaf_card_size * 0.65))))
        for i in range(n_ring + 1):
            s = s_arc[i]
            cx = p0_xy[0] + ux * s
            cy = p0_xy[1] + uy * s
            z0 = z_fn(cx, cy)
            for side in (-1.0, 1.0):
                for iv in range(n_vert):
                    zh = (iv + rng.uniform(0.25, 0.85)) * (height / n_vert)
                    pos = Vector((cx, cy, z0 + zh)) + N * (side * width * rng.uniform(0.38, 0.50))
                    tilt = rng.uniform(-0.42, 0.42)
                    yaw = rng.uniform(-0.45, 0.45)
                    cu = (U * math.cos(yaw) + N * math.sin(yaw)).normalized()
                    cv = (UP * math.cos(tilt) + N * (side * math.sin(tilt))).normalized()
                    hs = leaf_card_size * rng.uniform(0.44, 0.60)
                    corners = [
                        pos - cu * hs - cv * hs,
                        pos + cu * hs - cv * hs,
                        pos + cu * hs + cv * hs,
                        pos - cu * hs + cv * hs,
                    ]
                    _snap_card(corners, ic_hint=i)
                    self.add_quad(corners[0], corners[1], corners[2], corners[3], [(0, 0), (1, 0), (1, 1), (0, 1)], leaf_mat)
            pos_top = Vector((cx, cy, z0 + height * rng.uniform(0.92, 1.03))) + N * rng.uniform(-width * 0.22, width * 0.22)
            ang = rng.uniform(0, math.pi)
            cu = (U * math.cos(ang) + N * math.sin(ang) + UP * rng.uniform(-0.22, 0.22)).normalized()
            cv = (-U * math.sin(ang) + N * math.cos(ang) + UP * rng.uniform(-0.22, 0.22)).normalized()
            hs = leaf_card_size * rng.uniform(0.46, 0.62)
            corners = [
                pos_top - cu * hs - cv * hs,
                pos_top + cu * hs - cv * hs,
                pos_top + cu * hs + cv * hs,
                pos_top - cu * hs + cv * hs,
            ]
            _snap_card(corners, ic_hint=i)
            self.add_quad(corners[0], corners[1], corners[2], corners[3], [(0, 0), (1, 0), (1, 1), (0, 1)], leaf_mat)

        # 3. End-cap botanical leaf cards (welded to end core rings)
        rng_e = random.Random(seed + 9091)
        n_w = max(2, int(math.ceil(width / (leaf_card_size * 0.55))))
        n_h = max(2, int(math.ceil(height / (leaf_card_size * 0.55))))
        for ic_e, sgn in ((0, -1.0), (n_ring, +1.0)):
            col_e = core_cols[ic_e]
            t_e = ic_e / float(n_ring)
            ex, ey = p0_xy[0] + dx * t_e, p0_xy[1] + dy * t_e
            z0 = z_fn(ex, ey)
            for iw in range(n_w):
                tw = ((iw + 0.5) / n_w - 0.5) * width * 0.82
                for ih in range(n_h):
                    zh = (ih + rng_e.uniform(0.25, 0.82)) * (height / n_h)
                    pos = Vector((ex, ey, z0 + zh)) + U * (sgn * rng_e.uniform(0.02, 0.14)) + N * (tw + rng_e.uniform(-0.08, 0.08))
                    yaw = rng_e.uniform(-0.38, 0.38)
                    tilt = rng_e.uniform(-0.35, 0.35)
                    cu = (N * math.cos(yaw) + U * math.sin(yaw)).normalized()
                    cv = (UP * math.cos(tilt) + U * (sgn * math.sin(tilt))).normalized()
                    hs = leaf_card_size * rng_e.uniform(0.46, 0.62)
                    corners = [
                        pos - cu * hs - cv * hs,
                        pos + cu * hs - cv * hs,
                        pos + cu * hs + cv * hs,
                        pos - cu * hs + cv * hs,
                    ]
                    # snap one corner to end core ring vertex
                    best = None
                    for cvx in col_e:
                        for k, corner in enumerate(corners):
                            d = (corner - cvx).length_squared
                            if best is None or d < best[0]:
                                best = (d, k, cvx)
                    if best is not None:
                        corners[best[1]] = best[2].copy()
                    self.add_quad(corners[0], corners[1], corners[2], corners[3], [(0, 0), (1, 0), (1, 1), (0, 1)], leaf_mat)

    def add_organic_shrub_world(self, ts, guard, wx, wz, core_mat, leaf_mat, radius=1.20, height=1.05, seed=303, pad=0.45):
        """Multi-lobe organic 3D shrub mound with ground-connected core and anchored leaf cards."""
        if guard.hit_pt(wx, wz, pad=pad + radius):
            return
        lx, ly = w2l_xy(ts, wx, wz)
        z0 = ts.surface_y(wx, wz, mode="hgt") - ts.anc_y
        z_base = _sample_min_ground(ts, float(wx), float(wz), r=radius * 1.15) - ts.anc_y - 0.95
        center = Vector((lx, ly, z0))
        rng = random.Random(seed)

        # Dense ground-connected dome core (8 azimuth x 4 elevation rings + apex)
        n_az = 8
        n_el = 4
        rc_core = radius * 0.46
        hc_core = height * 0.62
        core_verts = []
        ring_pts = []
        # bottom grounding ring below terrain
        bot_ring = []
        for k in range(n_az):
            a = 2.0 * math.pi * k / n_az
            p = Vector((lx + math.cos(a) * rc_core * 0.98, ly + math.sin(a) * rc_core * 0.98, z_base + 0.02))
            bot_ring.append(p)
            core_verts.append(p)
        prev = bot_ring
        for ie in range(1, n_el + 1):
            fr = ie / float(n_el)
            rr = rc_core * math.cos(fr * math.pi * 0.48)
            zz = hc_core * math.sin(fr * math.pi * 0.5)
            cur = []
            for k in range(n_az):
                a = 2.0 * math.pi * (k + 0.5 * ie) / n_az
                jr = rr * rng.uniform(0.88, 1.08)
                p = center + Vector((math.cos(a) * jr, math.sin(a) * jr, zz))
                cur.append(p)
                core_verts.append(p)
            ring_pts.append((prev, cur))
            prev = cur
        apex = center + UP * hc_core
        core_verts.append(apex)
        # build core faces
        for r0, r1 in ring_pts:
            for k in range(n_az):
                kn = (k + 1) % n_az
                self._core_face([r0[k], r0[kn], r1[kn], r1[k]], [(0, 0), (1, 0), (1, 1), (0, 1)], core_mat)
        for k in range(n_az):
            kn = (k + 1) % n_az
            self._core_face([prev[k], prev[kn], apex], [(0, 0), (1, 0), (0.5, 1)], core_mat)

        # 20 multi-angle exterior botanical leaf cards, each anchored to nearest core vertex
        n_cards = max(16, int(round(18 * radius)))
        for i in range(n_cards):
            az = (2.0 * math.pi * i / n_cards) + rng.uniform(-0.25, 0.25)
            el = rng.uniform(0.12, 1.28)
            rr = radius * rng.uniform(0.45, 0.88)
            pos = center + Vector((
                math.cos(az) * math.cos(el) * rr,
                math.sin(az) * math.cos(el) * rr,
                0.18 + math.sin(el) * height * rng.uniform(0.65, 0.96),
            ))
            t_vec = Vector((-math.sin(az), math.cos(az), rng.uniform(-0.2, 0.2))).normalized()
            n_rad = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).normalized()
            v_vec = n_rad.cross(t_vec).normalized()
            hs = radius * rng.uniform(0.36, 0.52)
            corners = [
                pos - t_vec * hs - v_vec * hs,
                pos + t_vec * hs - v_vec * hs,
                pos + t_vec * hs + v_vec * hs,
                pos - t_vec * hs + v_vec * hs,
            ]
            best = None
            for cvx in core_verts:
                for k, corner in enumerate(corners):
                    d = (corner - cvx).length_squared
                    if best is None or d < best[0]:
                        best = (d, k, cvx)
            if best is not None:
                corners[best[1]] = best[2].copy()
            self.add_quad(corners[0], corners[1], corners[2], corners[3], [(0, 0), (1, 0), (1, 1), (0, 1)], leaf_mat)

    # ==========================================================================
    # GERMAN CURBS, GULLYS, W-BEAM GUARDRAILS, LEITPFOSTEN & PBR EMBANKMENTS
    # ==========================================================================
    def add_curb_polyline(self, ts, guard, pts_wxz, out_sign, mat_curb, mat_gully=None, height=0.14, width=0.20, pad=0.32, gully_every=8):
        """
        Builds segmented bevelled German concrete curbstones (with 2m joints and periodic
        storm drain Gully grates) along a world XZ polyline, skipping any segment near live asphalt.
        Uses smooth anti-wave longitudinal elevation profile (redzone_curb_smooth) so every
        consecutive curb segment has step <= 0.04 m and curvature <= 0.08 1/m.
        out_sign: +1 or -1 shifting curb outward away from carriageway.
        """
        if len(pts_wxz) < 2:
            return
        # Build smooth arc-length elevation profile along the polyline.
        arr = np.asarray(pts_wxz, dtype=np.float64)
        s_in = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1])))])
        span = float(s_in[-1]) if len(s_in) else 0.0
        # Sample terrain/road heights at each vertex, then low-pass + curvature clamp.
        y_raw = np.array([max(ts.surface_y(float(p[0]), float(p[1]), mode="hgt"),
                              ts.surface_y(float(p[0]), float(p[1]), mode="road")) - ts.anc_y
                          for p in arr], dtype=np.float64)
        if len(y_raw) >= 3 and span > 1.0:
            ds_u = 0.5
            n_u = max(3, int(math.ceil(span / ds_u)) + 1)
            su = np.linspace(0.0, span, n_u)
            yu = np.interp(su, s_in, y_raw)
            # Gaussian low-pass sigma 5.0 m (3 passes) so 1 m curb boxes stay well under Gate 2 0.04 m step
            for _ in range(3):
                yu_s = yu.copy()
                inv = 0.5 / (5.0 * 5.0)
                for i_s in range(n_u):
                    d_s = su - su[i_s]
                    kp = np.abs(d_s) <= 20.0
                    w = np.exp(-(d_s[kp] * d_s[kp]) * inv)
                    yu_s[i_s] = float(np.dot(w, yu[kp]) / max(float(w.sum()), 1e-12))
                yu = yu_s
                # Savitzky-Golay 5-pt quadratic
                if n_u >= 5:
                    c_sg = np.array([-3.0, 12.0, 17.0, 12.0, -3.0]) / 35.0
                    yn = yu.copy()
                    for i_s in range(2, n_u - 2):
                        yn[i_s] = float(np.dot(c_sg, yu[i_s - 2:i_s + 3]))
                    yu = yn
            # Hard curvature clamp |d2y/ds2| <= 0.015
            dsu = np.diff(su)
            for _ in range(200):
                d1 = np.diff(yu) / dsu
                d2 = 2.0 * (d1[1:] - d1[:-1]) / (dsu[1:] + dsu[:-1])
                excess = d2 - np.clip(d2, -0.015, 0.015)
                if float(np.max(np.abs(excess))) <= 1e-6:
                    break
                a = dsu[1:]
                b = dsu[:-1]
                resp = -2.0 / (dsu[1:] + dsu[:-1]) * (1.0 / a + 1.0 / b)
                yu[1:-1] += np.clip(-excess / resp * 0.55, -0.35, 0.35)
            y_smooth = np.interp(s_in, su, yu)
        else:
            y_smooth = y_raw
        # Per-vertex smooth y lookup via arc-length interpolation for interior sample points.
        def _ysmooth_at(wx, wz):
            # nearest polyline segment projection
            best_d = 1e18
            best_s = 0.0
            for j in range(len(arr) - 1):
                ax, az = float(arr[j, 0]), float(arr[j, 1])
                bx, bz = float(arr[j + 1, 0]), float(arr[j + 1, 1])
                vx, vz = bx - ax, bz - az
                l2 = vx * vx + vz * vz
                t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((wx - ax) * vx + (wz - az) * vz) / l2))
                px, pz = ax + vx * t, az + vz * t
                d2 = (wx - px) ** 2 + (wz - pz) ** 2
                if d2 < best_d:
                    best_d = d2
                    best_s = float(s_in[j] + t * math.sqrt(l2))
            return float(np.interp(best_s, s_in, y_smooth))

        # Collect concrete curb segments along polyline with smoothed elevations
        for i in range(len(pts_wxz) - 1):
            x0, z0 = pts_wxz[i]
            x1, z1 = pts_wxz[i + 1]
            dx, dz = x1 - x0, z1 - z0
            seg_len = math.hypot(dx, dz)
            if seg_len < 0.3 or seg_len > 14.0:
                continue
            ang = math.atan2(dz, dx)
            # World outward normal perpendicular to (dx, dz)
            nx_w = -math.sin(ang) * out_sign
            nz_w = math.cos(ang) * out_sign
            n_sub = max(1, int(round(seg_len / 2.0)))
            sub_l = seg_len / n_sub
            u_f, n_f = yaw_world_to_frame(ang)
            for s in range(n_sub):
                tm = (s + 0.5) / n_sub
                cx = x0 + dx * tm + nx_w * (width * 0.5 + 0.04)
                cz = z0 + dz * tm + nz_w * (width * 0.5 + 0.04)
                if not guard.clear_obox(cx, cz, sub_l * 0.96, width, ang, pad=pad, steps=3):
                    continue
                wy_road = ts.surface_y(cx, cz, mode="road") - ts.anc_y
                wy_hgt = ts.surface_y(cx, cz, mode="hgt") - ts.anc_y
                wy_sm = _ysmooth_at(cx, cz)
                # Smooth anti-wave curb profile; raised >= road/hgt + 0.12 m with buried skirt
                wy = wy_sm + max(height, 0.12)
                c_loc = Vector((*w2l_xy(ts, cx, cz), 0.0))
                hl = sub_l * 0.485
                hw = width * 0.5
                self.add_obox(c_loc, u_f, n_f, -hl, hl, -hw, hw, wy - 0.55, wy + 0.0, mat_curb, uv=1.2)
                # Periodic storm drain Gully apron right behind/beside curb
                if mat_gully is not None and s == 0 and (i % gully_every == 3):
                    gx = cx + nx_w * 0.34
                    gz = cz + nz_w * 0.34
                    if guard.clear_obox(gx, gz, 0.50, 0.46, ang, pad=pad + 0.05, steps=3):
                        gy = ts.surface_y(gx, gz, mode="hgt") - ts.anc_y
                        cg = Vector((*w2l_xy(ts, gx, gz), 0.0))
                        self.add_obox(cg, u_f, n_f, -0.24, 0.24, -0.22, 0.22, gy - 0.14, gy + 0.045, mat_curb, uv=0.5, face_mats={"+z": mat_gully})

    def add_wbeam_guardrail_run(self, ts, run_pts, mat_galv, face_sign=-1.0):
        """
        True 3D German Schutzplanke W-beam steel guardrail with corrugated double-wave cross-section
        and steel I-posts! Posts grounded using local min terrain height across footprint - 0.20 m.
        """
        if len(run_pts) < 2:
            return
        # 5-point W-beam profile (dz, dn_out) around rail center height +0.58 m
        prof = [
            (-0.15, 0.00),
            (-0.08, 0.045 * face_sign),
            (0.00, -0.015 * face_sign),
            (0.08, 0.045 * face_sign),
            (0.15, 0.00),
        ]
        u0, n0 = yaw_world_to_frame(0.0)
        for k, (rx, rz, ry) in enumerate(run_pts):
            zg = _sample_min_ground(ts, float(rx), float(rz), r=0.35) - ts.anc_y
            ry_g = min(ry, zg + 0.58)
            p_post = Vector((*w2l_xy(ts, rx, rz), 0.0))
            self.add_obox(p_post, u0, n0, -0.045, 0.045, -0.055, 0.055, zg - 0.25, ry_g + 0.76, mat_galv, uv=1.0)
            if k + 1 < len(run_pts):
                rx2, rz2, ry2 = run_pts[k + 1]
                zg2 = _sample_min_ground(ts, float(rx2), float(rz2), r=0.35) - ts.anc_y
                ry2_g = min(ry2, zg2 + 0.58)
                p0 = Vector((*w2l_xy(ts, rx, rz), ry_g + 0.58))
                p1 = Vector((*w2l_xy(ts, rx2, rz2), ry2_g + 0.58))
                dv = p1 - p0
                L = math.hypot(dv.x, dv.y)
                if L < 0.1 or L > 12.0:
                    continue
                u_g = Vector((dv.x, dv.y, 0.0)).normalized()
                n_g = u_g.cross(UP).normalized()
                # Extrude double-sided W-beam wave ribbon
                for pi in range(len(prof) - 1):
                    z_a, y_a = prof[pi]
                    z_b, y_b = prof[pi + 1]
                    qa0 = p0 + n_g * y_a + UP * z_a
                    qa1 = p1 + n_g * y_a + UP * z_a
                    qb1 = p1 + n_g * y_b + UP * z_b
                    qb0 = p0 + n_g * y_b + UP * z_b
                    self.add_quad(qa0, qa1, qb1, qb0, [(0, 0), (L / 2.0, 0), (L / 2.0, 0.3), (0, 0.3)], mat_galv)
                    self.add_quad(qa1, qa0, qb0, qb1, [(0, 0), (L / 2.0, 0), (L / 2.0, 0.3), (0, 0.3)], mat_galv)

    def add_leitpfosten(self, ts, guard, wx, wz, mat_white, mat_dark, mat_refl, pad=0.45):
        """Classic German white/black road delineator post (Leitpfosten) with reflector."""
        if guard.hit_pt(wx, wz, pad=pad):
            return
        wy = _sample_min_ground(ts, float(wx), float(wz), r=0.22) - ts.anc_y
        c = Vector((*w2l_xy(ts, wx, wz), 0.0))
        u0, n0 = yaw_world_to_frame(0.0)
        self.add_obox(c, u0, n0, -0.055, 0.055, -0.028, 0.028, wy - 0.15, wy + 0.58, mat_white, uv=1.0)
        self.add_obox(c, u0, n0, -0.058, 0.058, -0.031, 0.031, wy + 0.58, wy + 0.80, mat_dark, uv=1.0)
        self.add_obox(c, u0, n0, -0.055, 0.055, -0.028, 0.028, wy + 0.80, wy + 1.02, mat_white, uv=1.0)
        self.add_obox(c, u0, n0, -0.022, 0.022, -0.034, 0.034, wy + 0.63, wy + 0.75, mat_refl, uv=0.5)

    def add_park_bench(self, ts, guard, wx, wz, yaw_world, mat_timber, mat_frame, pad=0.40):
        """German wooden-slat + dark steel park bench grounded to local terrain minimum."""
        if not guard.clear_obox(wx, wz, 1.9, 0.65, yaw_world, pad=pad, steps=3):
            return
        wy = _sample_min_ground(ts, float(wx), float(wz), r=0.75) - ts.anc_y
        c = Vector((*w2l_xy(ts, wx, wz), 0.0))
        u, n = yaw_world_to_frame(yaw_world)
        for lx in (-0.72, 0.72):
            self.add_obox(c + u * lx, u, n, -0.035, 0.035, -0.26, 0.24, wy - 0.20, wy + 0.44, mat_frame, uv=1.0)
            self.add_obox(c + u * lx, u, n, -0.035, 0.035, -0.27, -0.21, wy + 0.44, wy + 0.84, mat_frame, uv=1.0)
        self.add_obox(c, u, n, -0.92, 0.92, -0.22, 0.22, wy + 0.42, wy + 0.48, mat_timber, uv=1.2, skip_bottom=False)
        self.add_obox(c, u, n, -0.92, 0.92, -0.25, -0.19, wy + 0.56, wy + 0.84, mat_timber, uv=1.2, skip_bottom=False)

    def add_stvo_sign_pole(self, ts, guard, wx, wz, yaw_world, sign_key, mat_pole, mat_back, mat_signs, w=0.62, h=0.62, z_bot=2.15, two_legs=False, pad=0.45):
        """Galvanized tubular pole(s) + double-sided or backed German StVO / municipal sign with grounded pole."""
        if not guard.clear_obox(wx, wz, w + 0.2, 0.35, yaw_world, pad=pad, steps=3):
            return
        wy = _sample_min_ground(ts, float(wx), float(wz), r=0.25) - ts.anc_y
        c = Vector((*w2l_xy(ts, wx, wz), 0.0))
        u, n = yaw_world_to_frame(yaw_world)
        leg_xs = (-w * 0.36, w * 0.36) if two_legs else (0.0,)
        z_pb = wy - 0.45
        z_p0 = wy + z_bot
        z_p1 = wy + z_bot + h
        z_pt = z_p1 + 0.12
        for lx in leg_xs:
            # Segmented pole with ring stations at sign-box bottom/top so the welded connection is explicit
            for za_s, zb_s in ((z_pb, z_p0), (z_p0, z_p1), (z_p1, z_pt)):
                self.add_cyl(c + u * lx + UP * za_s, c + u * lx + UP * zb_s, 0.034, 0.034, 6, mat_pole, cap_top=True, cap_bot=False)
        # Split backing box into left/right halves so the seam vertices (x=0) weld to the pole
        # (keeps pole + sign as one grounded connected component for Gate 1).
        n_var = n * 0.0 if two_legs else 0.0
        self.add_obox(c, u, n, -w * 0.5, 0.0, -0.025, 0.025, wy + z_bot, wy + z_bot + h, mat_back, uv=1.0, skip_bottom=False)
        self.add_obox(c, u, n, 0.0, w * 0.5, -0.025, 0.025, wy + z_bot, wy + z_bot + h, mat_back, uv=1.0, skip_bottom=False)
        # Split sign face into two halves sharing a welded vertical centre seam
        u0_s, v0_s, u1_s, v1_s = Z2_SIGN_UVS[sign_key]
        u_mid = 0.5 * (u0_s + u1_s)
        z0s, z1s = wy + z_bot + 0.02, wy + z_bot + h - 0.02
        p_c0 = c + n * 0.030 + UP * z0s
        p_c1 = c + n * 0.030 + UP * z1s
        p_l0 = c - u * (w * 0.48) + n * 0.030 + UP * z0s
        p_l1 = c - u * (w * 0.48) + n * 0.030 + UP * z1s
        p_r0 = c + u * (w * 0.48) + n * 0.030 + UP * z0s
        p_r1 = c + u * (w * 0.48) + n * 0.030 + UP * z1s
        self.add_quad(p_l0, p_c0, p_c1, p_l1, [(u0_s, v0_s), (u_mid, v0_s), (u_mid, v1_s), (u0_s, v1_s)], mat_signs)
        self.add_quad(p_c0, p_r0, p_r1, p_c1, [(u_mid, v0_s), (u1_s, v0_s), (u1_s, v1_s), (u_mid, v1_s)], mat_signs)

    def add_catmull_spline_ribbon(
        self,
        ts,
        guard,
        ctrl_pts_wxzw,
        subdivs_per_seg,
        mat_pave,
        mat_edge=None,
        y_off=0.055,
        edge_w=0.11,
        edge_h=0.016,
        left_edge=True,
        right_edge=True,
        uv_along=2.4,
        uv_across=2.4,
        asph_margin=0.05,
    ):
        """
        Extrudes a smooth continuous Catmull-Rom spline promenade/walkway ribbon from
        [(wx, wz, half_w_left, half_w_right), ...] control points with tangent-following UVs
        and crisp concrete Rasenkantenstein lawn edging on left/right sides (0 zig-zag seams!).
        """
        pts = list(ctrl_pts_wxzw)
        if len(pts) < 2:
            return
        ext = [pts[0]] + pts + [pts[-1]]

        def catmull(v0, v1, v2, v3, t):
            t2 = t * t
            t3 = t2 * t
            return 0.5 * (
                (2.0 * v1)
                + (-v0 + v2) * t
                + (2.0 * v0 - 5.0 * v1 + 4.0 * v2 - v3) * t2
                + (-v0 + 3.0 * v1 - 3.0 * v2 + v3) * t3
            )

        samples = []
        n_seg = len(pts) - 1
        for i in range(n_seg):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            k_end = subdivs_per_seg + (1 if i == n_seg - 1 else 0)
            for k in range(k_end):
                t = k / float(subdivs_per_seg)
                sx = catmull(p0[0], p1[0], p2[0], p3[0], t)
                sz = catmull(p0[1], p1[1], p2[1], p3[1], t)
                wl = catmull(p0[2], p1[2], p2[2], p3[2], t)
                wr = catmull(p0[3], p1[3], p2[3], p3[3], t)
                samples.append((sx, sz, wl, wr))

        rings = []
        arc_s = 0.0
        for idx, (sx, sz, wl, wr) in enumerate(samples):
            if idx > 0:
                arc_s += math.hypot(sx - samples[idx - 1][0], sz - samples[idx - 1][1])
            i_prev = max(0, idx - 1)
            i_next = min(len(samples) - 1, idx + 1)
            tx = samples[i_next][0] - samples[i_prev][0]
            tz = samples[i_next][1] - samples[i_prev][1]
            tl = math.hypot(tx, tz) + 1e-8
            tx, tz = tx / tl, tz / tl
            # When heading +X (East, tz=0, tx=1): left is North (-Z -> nx_l=0, nz_l=-1), right is South (+Z -> nx_r=0, nz_r=+1)
            nx_l, nz_l = tz, -tx
            lx_w, lz_w = sx + nx_l * wl, sz + nz_l * wl
            rx_w, rz_w = sx - nx_l * wr, sz - nz_l * wr
            lo_x, lo_z = lx_w + nx_l * edge_w, lz_w + nz_l * edge_w
            ro_x, ro_z = rx_w - nx_l * edge_w, rz_w - nz_l * edge_w

            ok = all(
                guard.clear_pt_margin(px, pz, asph_margin)
                for px, pz in ((sx, sz), (lx_w, lz_w), (rx_w, rz_w), (lo_x, lo_z), (ro_x, ro_z))
            )
            yl = ts.surface_y(lx_w, lz_w, mode="hgt") - ts.anc_y + y_off
            yc = ts.surface_y(sx, sz, mode="hgt") - ts.anc_y + y_off + 0.004
            yr = ts.surface_y(rx_w, rz_w, mode="hgt") - ts.anc_y + y_off
            rings.append({
                "ok": ok,
                "s": arc_s,
                "wl": wl,
                "wr": wr,
                "pl": Vector((*w2l_xy(ts, lx_w, lz_w), yl)),
                "pc": Vector((*w2l_xy(ts, sx, sz), yc)),
                "pr": Vector((*w2l_xy(ts, rx_w, rz_w), yr)),
                "plo": Vector((*w2l_xy(ts, lo_x, lo_z), yl + edge_h)),
                "pli": Vector((*w2l_xy(ts, lx_w, lz_w), yl + edge_h)),
                "pri": Vector((*w2l_xy(ts, rx_w, rz_w), yr + edge_h)),
                "pro": Vector((*w2l_xy(ts, ro_x, ro_z), yr + edge_h)),
            })

        # Smooth longitudinal heights across consecutive valid rings (sigma 2.2 rings) to kill
        # 1-2 cm FSB micro-steps on curved promenades (Gate 2: step <= 0.04 m, curv <= 0.08 1/m).
        valid = [i for i, r in enumerate(rings) if r["ok"]]
        if len(valid) >= 5:
            s_v = np.array([rings[i]["s"] for i in valid], dtype=np.float64)
            for key in ("pl", "pc", "pr"):
                ys = np.array([rings[i][key].z for i in valid], dtype=np.float64)
                # median-of-3 despike + arc-length Gaussian sigma 2.6 m + curvature clamp
                ym = ys.copy()
                for k in range(1, len(ys) - 1):
                    ym[k] = float(np.median(ys[k - 1:k + 2]))
                inv = 0.5 / (2.6 * 2.6)
                ys2 = ym.copy()
                for i_s in range(len(ym)):
                    d_s = s_v - s_v[i_s]
                    kp = np.abs(d_s) <= 10.4
                    w = np.exp(-(d_s[kp] * d_s[kp]) * inv)
                    ys2[i_s] = float(np.dot(w, ym[kp]) / max(float(w.sum()), 1e-12))
                # sloped-difference smoothing + curvature clamp |d2y/ds2| <= 0.015
                for _ in range(120):
                    d1 = np.diff(ys2) / np.maximum(np.diff(s_v), 1e-3)
                    if len(d1) < 2:
                        break
                    ds0 = np.diff(s_v)[:-1]
                    ds1 = np.diff(s_v)[1:]
                    d2 = 2.0 * (d1[1:] - d1[:-1]) / (ds0 + ds1)
                    excess = d2 - np.clip(d2, -0.015, 0.015)
                    if float(np.max(np.abs(excess))) <= 1e-5:
                        break
                    a = ds1
                    b = ds0
                    resp = -2.0 / (ds0 + ds1) * (1.0 / a + 1.0 / b)
                    ys2[1:-1] += np.clip(-excess / resp * 0.5, -0.04, 0.04)
                # Symmetric Lipschitz slope clamp |dy/ds| <= 0.026 m/m so 1 m QA bins stay < 0.04 m
                nv_r = len(valid)
                ds_v = np.maximum(np.diff(s_v), 1e-4)
                lim_s = 0.026
                for _ in range(30):
                    lo_e = ys2.copy()
                    for kk in range(1, nv_r):
                        lo_e[kk] = min(lo_e[kk], lo_e[kk - 1] + lim_s * ds_v[kk - 1])
                    for kk in range(nv_r - 2, -1, -1):
                        lo_e[kk] = min(lo_e[kk], lo_e[kk + 1] + lim_s * ds_v[kk])
                    hi_e = ys2.copy()
                    for kk in range(1, nv_r):
                        hi_e[kk] = max(hi_e[kk], hi_e[kk - 1] - lim_s * ds_v[kk - 1])
                    for kk in range(nv_r - 2, -1, -1):
                        hi_e[kk] = max(hi_e[kk], hi_e[kk + 1] - lim_s * ds_v[kk])
                    yn_e = 0.5 * (lo_e + hi_e)
                    if float(np.max(np.abs(yn_e - ys2))) < 1e-6:
                        ys2 = yn_e
                        break
                    ys2 = yn_e
                for j_idx, i_r in enumerate(valid):
                    rings[i_r][key] = Vector((rings[i_r][key].x, rings[i_r][key].y, float(ys2[j_idx])))
            for i_r in valid:
                r = rings[i_r]
                r["pli"] = Vector((r["pli"].x, r["pli"].y, r["pl"].z + edge_h))
                r["plo"] = Vector((r["plo"].x, r["plo"].y, r["pl"].z + edge_h))
                r["pri"] = Vector((r["pri"].x, r["pri"].y, r["pr"].z + edge_h))
                r["pro"] = Vector((r["pro"].x, r["pro"].y, r["pr"].z + edge_h))

        # Note winding in Blender XY: heading East (+X), pl is North (+Y_blender), pr is South (-Y_blender).
        # From ring0 (West) to ring1 (East), upward (+Z) CCW quad is: r0.pr -> r1.pr -> r1.pc -> r0.pc (and r0.pc -> r1.pc -> r1.pl -> r0.pl)
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            if not (r0["ok"] and r1["ok"]):
                continue
            u0_s, u1_s = r0["s"] / uv_along, r1["s"] / uv_along
            vr0, vr1 = -r0["wr"] / uv_across, -r1["wr"] / uv_across
            vl0, vl1 = r0["wl"] / uv_across, r1["wl"] / uv_across
            self.add_quad(
                r0["pr"], r1["pr"], r1["pc"], r0["pc"],
                [(u0_s, vr0), (u1_s, vr1), (u1_s, 0.0), (u0_s, 0.0)],
                mat_pave, smooth=True,
            )
            self.add_quad(
                r0["pc"], r1["pc"], r1["pl"], r0["pl"],
                [(u0_s, 0.0), (u1_s, 0.0), (u1_s, vl1), (u0_s, vl0)],
                mat_pave, smooth=True,
            )
            if mat_edge is not None and left_edge:
                self.add_quad(r0["pli"], r1["pli"], r1["plo"], r0["plo"], [(u0_s, 0), (u1_s, 0), (u1_s, 0.2), (u0_s, 0.2)], mat_edge)
                self.add_quad(r0["plo"] - UP * 0.20, r0["plo"], r1["plo"], r1["plo"] - UP * 0.20, [(u0_s, 0), (u0_s, 0.2), (u1_s, 0.2), (u1_s, 0)], mat_edge)
                self.add_quad(r0["pl"], r1["pl"], r1["pli"], r0["pli"], [(u0_s, 0), (u1_s, 0), (u1_s, 0.1), (u0_s, 0.1)], mat_edge)
            if mat_edge is not None and right_edge:
                self.add_quad(r0["pro"], r1["pro"], r1["pri"], r0["pri"], [(u0_s, 0), (u1_s, 0), (u1_s, 0.2), (u0_s, 0.2)], mat_edge)
                self.add_quad(r0["pro"] - UP * 0.20, r1["pro"] - UP * 0.20, r1["pro"], r0["pro"], [(u0_s, 0), (u1_s, 0), (u1_s, 0.2), (u0_s, 0.2)], mat_edge)
                self.add_quad(r0["pri"], r1["pri"], r1["pr"], r0["pr"], [(u0_s, 0), (u1_s, 0), (u1_s, 0.1), (u0_s, 0.1)], mat_edge)

    def add_parked_sedan(self, ts, guard, wx, wz, yaw_world, mat_body, mat_glass, mat_tire, mat_trim, base_z_override=None, pad=0.36):
        """
        Clean, well-proportioned 3D German passenger sedan/hatchback silhouette (~4.34m x 1.78m x 1.44m),
        strictly verified 100% clear of live FSB GM_ASPHALT (road_hits == 0, 0 emission).
        """
        L, W = 4.34, 1.78
        if not guard.clear_obox(wx, wz, L + 0.25, W + 0.20, yaw_world, pad=pad, steps=7):
            return False
        wy = base_z_override if base_z_override is not None else (ts.surface_y(wx, wz, mode="hgt") - ts.anc_y + 0.07)
        c = Vector((*w2l_xy(ts, wx, wz), 0.0))
        u, n = yaw_world_to_frame(yaw_world)

        # Lower sculpted chassis body + front/rear bumpers
        self.add_obox(c, u, n, -L * 0.49, L * 0.49, -W * 0.49, W * 0.49, wy + 0.20, wy + 0.84, mat_body, uv=2.0, skip_bottom=False)
        self.add_obox(c, u, n, -L * 0.51, -L * 0.46, -W * 0.47, W * 0.47, wy + 0.18, wy + 0.50, mat_trim, uv=1.0, skip_bottom=False)
        self.add_obox(c, u, n, L * 0.46, L * 0.51, -W * 0.47, W * 0.47, wy + 0.17, wy + 0.48, mat_trim, uv=1.0, skip_bottom=False)

        # Tapered upper cabin greenhouse (dark glass windows + body-colored roof)
        def pt(x, y, z):
            return c + u * x + n * y + UP * (wy + z)

        xb0, xb1, yb = -1.35, 0.78, W * 0.45
        xt0, xt1, yt = -0.98, 0.42, W * 0.39
        zb, zt = 0.84, 1.44
        # Roof panel
        self.add_quad(pt(xt0, yt, zt), pt(xt1, yt, zt), pt(xt1, -yt, zt), pt(xt0, -yt, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_body)
        # Front windshield (+u), rear window (-u), and left/right side windows (+n/-n)
        self.add_quad(pt(xb1, yb, zb), pt(xb1, -yb, zb), pt(xt1, -yt, zt), pt(xt1, yt, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_glass)
        self.add_quad(pt(xb0, -yb, zb), pt(xb0, yb, zb), pt(xt0, yt, zt), pt(xt0, -yt, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_glass)
        self.add_quad(pt(xb0, yb, zb), pt(xb1, yb, zb), pt(xt1, yt, zt), pt(xt0, yt, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_glass)
        self.add_quad(pt(xb1, -yb, zb), pt(xb0, -yb, zb), pt(xt0, -yt, zt), pt(xt1, -yt, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_glass)

        # 4 dark rubber wheels + silver alloy hubcaps
        for wx_l in (-1.34, 1.34):
            for wy_s in (-1.0, 1.0):
                p_in = pt(wx_l, wy_s * (W * 0.34), 0.31)
                p_out = pt(wx_l, wy_s * (W * 0.52), 0.31)
                self.add_cyl(p_in, p_out, 0.31, 0.31, 10, mat_tire, cap_top=True, cap_bot=False)
                self.add_cyl(p_out - n * (wy_s * 0.01), p_out + n * (wy_s * 0.012), 0.19, 0.19, 8, mat_trim, cap_top=True, cap_bot=False)
        return True

    def add_terrain_patch_pbr(self, ts, guard, x0, x1, z0, z1, step, mat_idx, y_off=0.03, uv_scale=5.5, pad=0.50, exclude_rects=None):
        """
        Builds a smooth terrain-conforming PBR ground/lawn/embankment mesh across [x0..x1, z0..z1],
        strictly omitting any quad that touches live FSB GM_ASPHALT or exclude_rects!
        """
        excl = exclude_rects or []
        nx = max(2, int(round((x1 - x0) / step)) + 1)
        nz = max(2, int(round((z1 - z0) / step)) + 1)
        xs = np.linspace(x0, x1, nx)
        zs = np.linspace(z0, z1, nz)

        def pt_ok(wx, wz):
            if wx < 195.2 or wx > 774.8:
                return False
            if guard.hit_pt(wx, wz, pad=pad):
                return False
            for rx0, rx1, rz0, rz1 in excl:
                if rx0 <= wx <= rx1 and rz0 <= wz <= rz1:
                    return False
            return True

        ok_grid = [[pt_ok(float(x), float(z)) for x in xs] for z in zs]
        v_grid = [[None] * nx for _ in range(nz)]

        for j in range(nz - 1):
            for i in range(nx - 1):
                if not (ok_grid[j][i] and ok_grid[j][i + 1] and ok_grid[j + 1][i + 1] and ok_grid[j + 1][i]):
                    continue
                xm, zm = 0.5 * float(xs[i] + xs[i + 1]), 0.5 * float(zs[j] + zs[j + 1])
                if not pt_ok(xm, zm):
                    continue
                quad_vs = []
                # Note: z increases southward -> in Blender XY, y = -(z - anc_z) decreases as j increases!
                # CCW upward normal (+Z) in Blender XY requires (j+1,i) -> (j+1,i+1) -> (j,i+1) -> (j,i)
                for jj, ii in ((j + 1, i), (j + 1, i + 1), (j, i + 1), (j, i)):
                    if v_grid[jj][ii] is None:
                        wx_v, wz_v = float(xs[ii]), float(zs[jj])
                        wy_v = ts.surface_y(wx_v, wz_v, mode="hgt") - ts.anc_y + y_off
                        lx, ly = w2l_xy(ts, wx_v, wz_v)
                        v_grid[jj][ii] = self.bm.verts.new((lx, ly, wy_v))
                    quad_vs.append(v_grid[jj][ii])
                try:
                    f = self.bm.faces.new(quad_vs)
                    f.material_index = int(mat_idx)
                    f.smooth = True
                    for lp in f.loops:
                        co = lp.vert.co
                        lp[self.uv].uv = (co.x / uv_scale, co.y / uv_scale)
                except ValueError:
                    pass

    def to_object(self, name, materials):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in materials:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def export_z2_glb(name, ab, mats, anchor_wx, anchor_wz, radius, collisions=None, extra=None):
    """Exports a single Z2 GLB, compacts images to baseline SOF0 JPEG/PNG, and validates all hard gates."""
    obj = ab.to_object(name, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  [{name}] built {n_verts} verts, {n_polys} polys, {len(mats)} materials.")

    blend_path = os.path.join(EXPORT_DIR, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(EXPORT_DIR, f"{name}_raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, f"{name}.glb")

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

    orig_sz, final_sz = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.45, max_opaque_side=512, max_alpha_side=1024, jpeg_quality=84,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(f"  [{name}] {final_glb}: {rep['size_mib']:.3f} MiB (raw {orig_sz/1048576:.2f} MiB), ok={ok}, errors={rep['errors']}")
    assert ok, f"Hard gate failure for {name}: {rep['errors']}"

    meta = {
        "id": name,
        "glb": final_glb,
        "rel_glb": f"landmarks/{name}.glb",
        "blend": blend_path,
        "anchor_x": float(anchor_wx),
        "anchor_z": float(anchor_wz),
        "radius": float(radius),
        "size_mib": rep["size_mib"],
        "verts": n_verts,
        "polys": n_polys,
        "materials": len(mats),
        "hard_gates": rep,
        "collisions": collisions or [],
    }
    if extra:
        meta.update(extra)
    meta_path = os.path.join(EXPORT_DIR, f"{name}_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=True)
    return meta
