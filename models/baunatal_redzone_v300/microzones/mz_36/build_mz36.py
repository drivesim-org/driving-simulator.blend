#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz36.py -- High-precision 1:1 Microzone MZ-36
(Heinrich-Nordhoff-Str. / Birkenallee SE junctions, wx in [850, 1105],
wz in [-165, -45], center 51.253872, 9.415590).

Builds crisp corner kerbs, pedestrian footpaths with strict fsb_kerb + 0.03 m
clearance and anti-wave curvature clamping, flush cobble parking bays/courtyard,
grounded sandstone retaining walls, organic alpha-MASK hedges, street furniture,
and 6 detailed Baunatal buildings using THA7WindowAtlasDE, clean balconies,
recessed doors/windows, sectional GarageDoorSteelDE doors, chimneys and gutters.
All registered landmark masks are omitted (mask=False) because MZ-36 bbox is
fully covered by legacy Z5 sector masks; tree_instances use mz36_tree_* prefix.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_36/build_mz36.py

Strictly ASCII / English identifiers (zero Cyrillic).
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene
from mapkit.terrain_math import sample_road_or_ground_y_safe, is_asphalt

import build_mz36_helpers as H

TILES = [(401, 399), (402, 399)]
ANCHOR_XZ = (977.5, -105.0)
RADIUS = 180.0
BBOX = (850.0, 1105.0, -165.0, -45.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz36_birkenallee_se.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz36_manifest.json")


def build_scene():
    H.MZ36_TELEMETRY["kerb_profiles"] = []
    H.MZ36_TELEMETRY["bldg_custom_details"] = []
    H.MZ36_TELEMETRY["parking_aprons"] = []
    H.install_compact_architecture()
    scene = MapScene(
        name="bz_mz36_birkenallee_se",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz36] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # Muted warm-grey concrete pavers (#8A8780) via rectangular_paving PBR, registered
    # on this scene's material bank only (no global mapkit changes).
    if hasattr(scene, "mat_bank") and hasattr(scene.mat_bank, "_tex_specs"):
        scene.mat_bank._tex_specs["block_warm_grey_de"] = {
            "diff": "rectangular_paving_diff.jpg",
            "nor": "rectangular_paving_nor.jpg",
            "rough": "rectangular_paving_rough.jpg",
            "tint": (1.09, 1.25, 1.49),
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.72,
            "max_dim": 512,
        }

    # ------------------------------------------------------------------
    # A) Wave-free low-profile corner kerbs & pedestrian footpaths
    #    Exact FSB asphalt-boundary traced polylines with smooth rounded
    #    junction corners (R ~2.5-4 m), 12.5 cm granite Bordstein + warm-grey
    #    concrete paver Pflaster, cosine-tapered flush ends, outer edge
    #    following real FSB terrain (redzone_curb_smooth.py + fsb_kerb + 0.03 m).
    # ------------------------------------------------------------------
    curbs_json = os.path.join(BASE_DIR, "mz36_curbs_r2.json")
    with open(curbs_json, "r", encoding="utf-8") as _fc:
        CURB_LINES = json.load(_fc)

    curb_specs = [
        ("K1_BirkW_north", "K1", -1, 1.80, "taper"),
        ("K2K3_BirkW_south_west_spur", "K23", +1, 1.60, "taper"),
        ("K4K5_spur_east_BirkW_south_east", "K45", +1, 1.80, "taper"),
        ("K6_NS_east", "K6", -1, 1.35, "taper"),
        ("K7_SE_east", "K7", -1, 1.80, "taper"),
        ("K8_NS953_west", "K8", +1, 1.45, "taper"),
        ("K9_NS_east_south", "K9", -1, 1.50, "taper"),
    ]
    for cname, key, side, fw, _t in curb_specs:
        H.add_smooth_curb_and_footpath(
            scene, CURB_LINES[key], side=side, foot_w=fw, curb_w=0.18, curb_h=0.125,
            paver="block_warm_grey_de", style="granite_de", name=cname,
            taper_ends=True, taper_len=6.0,
        )

    # Crisp dropped-kerb pedestrian cut-through pads at sidewalk crossing points
    # (flush warm-grey pavers + subtle granite border, strictly off GM_ASPHALT)
    def add_dropped_kerb_pad(name, center_xz, tangent_xz, side, foot_w, width=1.5):
        ux, uz = float(tangent_xz[0]), float(tangent_xz[1])
        ul = math.hypot(ux, uz) or 1.0
        ux /= ul; uz /= ul
        nx, nz = -uz, ux
        sgn = 1.0 if side >= 0 else -1.0
        nx *= sgn; nz *= sgn
        cx, cz = float(center_xz[0]), float(center_xz[1])
        hw = 0.5 * float(width)
        depth = float(foot_w) * 0.92
        # Verify all corners and interior points clear of asphalt
        for su in (-hw, 0.0, hw):
            for dd in (0.02, 0.5 * depth, depth):
                px = cx + ux * su + nx * dd
                pz = cz + uz * su + nz * dd
                if is_asphalt(scene.fsb, px, pz):
                    H.MZ36_TELEMETRY["bldg_custom_details"].append({"building": name, "detail": "ramp_skipped_asph"})
                    return
        # 2 (along) x 3 (depth) grid of pavers hugging ground +0.038 m
        pts = []
        for iu in range(2):
            su = -hw if iu == 0 else hw
            col = []
            for idp in range(3):
                dd = (0.02, 0.5 * depth, depth)[idp]
                px = cx + ux * su + nx * dd
                pz = cz + uz * su + nz * dd
                gy = max(float(scene.fsb.hgt_at(px, pz)), float(scene.fsb.surface_y(px, pz, mode="max_ground")))
                col.append((px, gy + 0.038, pz))
            pts.append(col)
        for iu in range(1):
            for idp in range(2):
                p00, p10 = pts[0][idp], pts[1][idp]
                p11, p01 = pts[1][idp + 1], pts[0][idp + 1]
                locs = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
                inv = 1.0 / scene.mesh.uv_meters
                uvs = [(p00[0] * inv, p00[2] * inv), (p10[0] * inv, p10[2] * inv),
                       (p11[0] * inv, p11[2] * inv), (p01[0] * inv, p01[2] * inv)]
                e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
                e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
                if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                    ql, quv = locs, uvs
                else:
                    ql, quv = [locs[0], locs[3], locs[2], locs[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in ql], "cobble_cool_de", uvs=quv, smooth=True)
        H.MZ36_TELEMETRY["bldg_custom_details"].append(
            {"building": name, "detail": "dropped_kerb_pad", "center": [round(cx, 2), round(cz, 2)]}
        )

    # ------------------------------------------------------------------
    # B) Flush cobble courtyard/driveways & parking bays (<= +0.022 m FSB)
    # ------------------------------------------------------------------
    H.add_flush_cobble_apron(
        scene, (1046.5, 1055.0, -131.0, -104.5), mat="cobble_cool_de", grid_step=2.0,
        name="SE_courtyard_apron",
    )

    scene.add_parking_bay(
        [(1046.5, -131.0), (1053.0, -131.0), (1053.0, -121.5), (1046.5, -121.5)],
        bays=2, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=6.5,
    )
    H.MZ36_TELEMETRY["parking_aprons"].append(
        {"name": "SE_Bay1", "rect": [1046.5, 1053.0, -131.0, -121.5], "max_above_fsb_m": 0.020}
    )
    scene.add_parking_bay(
        [(1046.5, -116.8), (1052.0, -116.8), (1052.0, -109.6), (1046.5, -109.6)],
        bays=2, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=5.5,
    )
    H.MZ36_TELEMETRY["parking_aprons"].append(
        {"name": "SE_Bay2", "rect": [1046.5, 1052.0, -116.8, -109.6], "max_above_fsb_m": 0.020}
    )

    # ZERO origami/procedural proxy cars in landmark GLB (Round 2 rule).
    # Instead: subtle precast concrete wheel stops (Radstopper) inside each painted stall
    # and slender galvanized bollards along the courtyard apron edge.

    def add_wheel_stop_aligned(name, cx, cz, length=1.60, thick=0.15, height=0.105, along="z"):
        gy = sample_road_or_ground_y_safe(scene.fsb, cx, cz) + 0.020
        y0 = gy + 0.004
        y1 = gy + height
        if along == "z":
            x0, x1 = cx - 0.5 * thick, cx + 0.5 * thick
            z0, z1 = cz - 0.5 * length, cz + 0.5 * length
        else:
            x0, x1 = cx - 0.5 * length, cx + 0.5 * length
            z0, z1 = cz - 0.5 * thick, cz + 0.5 * thick
        # Ensure wheel stop footprint strictly clear of live asphalt
        for px, pz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1), (cx, cz)):
            if is_asphalt(scene.fsb, px, pz):
                return
        lo = scene.to_local(x0, y0, z0)
        hi = scene.to_local(x1, y1, z1)
        pmin = (min(lo[0], hi[0]), min(lo[1], hi[1]), min(lo[2], hi[2]))
        pmax = (max(lo[0], hi[0]), max(lo[1], hi[1]), max(lo[2], hi[2]))
        # add_box_world expects (x0,y0,z0),(x1,y1,z1) in local Blender coords (Z up)
        scene.mesh.add_box_world((pmin[0], pmin[1], pmin[2]), (pmax[0], pmax[1], pmax[2]),
                                 "concrete_conc", skip_bottom=True)
        H.MZ36_TELEMETRY["bldg_custom_details"].append({"building": name, "detail": "wheel_stop", "pos": [round(cx, 2), round(cz, 2)]})

    # SE_Bay1 (x 1046.5..1053.0, z -131.0..-121.5): 2 stalls z[-131,-126.25] & z[-126.25,-121.5]
    add_wheel_stop_aligned("SE_Bay1_ws1", 1052.05, -128.62, along="z")
    add_wheel_stop_aligned("SE_Bay1_ws2", 1052.05, -123.88, along="z")
    # SE_Bay2 (x 1046.5..1052.0, z -116.8..-109.6): 2 stalls z[-116.8,-113.2] & z[-113.2,-109.6]
    add_wheel_stop_aligned("SE_Bay2_ws1", 1051.05, -115.00, along="z")
    add_wheel_stop_aligned("SE_Bay2_ws2", 1051.05, -111.40, along="z")

    def add_grey_bollard(name, wx, wz, height=0.92, radius=0.052):
        if is_asphalt(scene.fsb, wx, wz):
            return
        gy = float(sample_road_or_ground_y_safe(scene.fsb, wx, wz))
        y_base = gy - 0.16
        y_top = gy + height
        lx, ly, lz_bot = scene.to_local(wx, y_base, wz)
        lz_top = scene.to_local(wx, y_top, wz)[2]
        scene.mesh.add_cylinder_world(lx, ly, lz_bot, lz_top, radius, "GalvSteelDE", segs=10, cap_top=True, cap_bottom=False)
        # Reflective dark/white top band
        scene.mesh.add_cylinder_world(lx, ly, lz_top - 0.14, lz_top - 0.06, radius + 0.006, "WhiteFrameDE", segs=10, cap_top=False)
        H.MZ36_TELEMETRY["bldg_custom_details"].append({"building": name, "detail": "bollard", "pos": [round(wx, 2), round(wz, 2)]})

    add_grey_bollard("SE_bollard_1", 1046.15, -119.2)
    add_grey_bollard("SE_bollard_2", 1046.15, -113.0)
    add_grey_bollard("SE_bollard_3", 1046.15, -106.8)

    # ------------------------------------------------------------------
    # C) Grounded sandstone retaining walls with granite coping
    # ------------------------------------------------------------------
    H.add_retaining_wall(
        scene, [(1074.8, -130.6), (1074.8, -121.4)], thickness=0.34, top_offset=0.22,
        min_height=0.75, mat="stone_wall_de", cap_mat="granite_de", name="W1_SE_east",
    )
    H.add_retaining_wall(
        scene, [(1048.0, -105.2), (1061.5, -105.2)], thickness=0.32, top_offset=0.22,
        min_height=0.70, mat="stone_wall_de", cap_mat="granite_de", name="W2_SE_northC",
    )
    H.add_retaining_wall(
        scene, [(922.0, -149.0), (944.0, -149.0)], thickness=0.30, top_offset=0.20,
        min_height=0.65, mat="stone_wall_de", cap_mat="granite_de", name="W3_BirkW_garden",
    )

    # ------------------------------------------------------------------
    # D) 6 Detailed Baunatal Buildings (mask=False -> zero mask overlaps)
    # ------------------------------------------------------------------
    def make_windowed_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy=None, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
        stair_top="semicircular_arch", balcony_face=None, balcony_bays=(1,),
        balcony_floors=(1,), garage_face=None, garage_u=None, curtain_face=None,
        door_canopy=True,
    ):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=False, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 2:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            if curtain_face == fn:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=side_bays, style="curtain_wall", recess=0.11)
            elif garage_face == fn:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
                else:
                    bld.add_window_grid(fn, floors=[0], bays=2, style="casement_de", recess=0.10)
            else:
                nb = 2 if fn == "N" else min(2, side_bays)
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)

        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.35, top=stair_top, grid=(3, 8))
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=1.10, style="metal_railing", parapet_h=1.00, flowers="lush",
            )
        if garage_face is not None:
            H.add_recessed_garage_door(
                scene, bld, garage_face,
                center_u=garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5,
            )
        H.add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy)
        H.add_compact_gutter(scene, bld, faces=gutter_faces)
        if chim_xy is not None and roof in ("gable", "hip"):
            H.add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        elif roof == "flat":
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            y_r = bld.eave_y + 0.16
            mb_x0, mb_x1 = cx - 1.6, cx + 1.6
            mb_z0, mb_z1 = cz - 1.3, cz + 1.3
            corners = [(mb_x0, mb_z0), (mb_x1, mb_z0), (mb_x1, mb_z1), (mb_x0, mb_z1)]
            lb = [scene.to_local(px, y_r, pz) for px, pz in corners]
            lt = [scene.to_local(px, y_r + 2.2, pz) for px, pz in corners]
            for i in range(4):
                j = (i + 1) % 4
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (lb[i], lb[j], lt[j], lt[i])],
                                    wall_mat, uvs=[(0, 0), (2.0, 0), (2.0, 2.0), (0, 2.0)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lt], "concrete_conc",
                                uvs=[(0, 0), (1.6, 0), (1.6, 1.3), (0, 1.3)], smooth=False)
        return bld

    # B04: 1F courtyard garage at Marktstrasse 14 (x=884.35..887.15, z=-97.5..-91.65)
    b_b04 = scene.add_building(
        [(884.35, -97.50), (887.15, -97.50), (887.15, -91.65), (884.35, -91.65)],
        floors=1, floor_h=2.95, roof="flat", wall_mat="plaster_grey_de",
        plinth_h=0.45, mask=False, collider=True, name="mz36_b04_markt14_garage",
    )
    b_b04.add_window_grid("N", floors=[0], bays=2, style="casement_de", recess=0.10)
    H.add_recessed_garage_door(scene, b_b04, "E", center_u=1.05, width=2.10, height=2.10)
    H.add_recessed_garage_door(scene, b_b04, "W", center_u=1.05, width=2.10, height=2.10)

    # B03: 1F low commercial/annex building at Marktstrasse 20a (x=882..890, z=-140.6..-137.85)
    b_b03 = scene.add_building(
        [(882.0, -140.60), (890.0, -140.60), (890.0, -137.85), (882.0, -137.85)],
        floors=1, floor_h=3.10, roof="flat", wall_mat="plaster_warm_de",
        plinth_h=0.55, mask=False, collider=True, name="mz36_b03_markt20a_annex",
    )
    b_b03.add_window_grid("N", floors=[0], bays=4, style="casement_de", recess=0.10)
    b_b03.add_window_grid("E", floors=[0], bays=1, style="casement_de", recess=0.10)
    H.add_recessed_garage_door(scene, b_b03, "S", center_u=5.9, width=2.45, height=2.10)
    H.add_recessed_entry_door(scene, b_b03, "S", center_u=2.0, with_canopy=True)
    H.add_compact_gutter(scene, b_b03, faces=("S", "N"))

    # B14: 2F house at Im Wiesental 3 (x=1071.3..1075.4, z=-159.7..-151.3)
    make_windowed_house(
        "mz36_b14_imwiesental3_haus", 1072.2, 1075.7, -158.7, -151.8,
        floors=2, floor_h=2.85, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.75, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=3.6, chim_xy=(1074.0, -155.2), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
    )

    # HouseA: 3F Ecke/Garten apartment house in SE parcel (x=1055.5..1069.5, z=-131.2..-121.2)
    make_windowed_house(
        "mz36_se_houseA_birkenallee_eckhaus", 1055.5, 1069.5, -131.2, -121.2,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=5.0, chim_xy=(1062.5, -126.2), gutter_faces=("W", "E"),
        stair_face="E", stair_u=5.0, stair_top="semicircular_arch",
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2),
    )

    # HouseB: 2.5F hip-roof house (x=1060.5..1073.5, z=-117.0..-108.2)
    make_windowed_house(
        "mz36_se_houseB_imwiesental_hofhaus", 1060.5, 1073.5, -117.0, -108.2,
        floors=2, floor_h=2.95, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.75, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=4.4, chim_xy=(1067.0, -112.6), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
        garage_face="S", garage_u=8.0,
    )

    # HouseC: 2F flat-roof modern apartment house with curtain wall (x=1049.5..1060.5, z=-104.5..-99.0)
    make_windowed_house(
        "mz36_se_houseC_kirchbaunaer_stadthaus", 1049.5, 1060.5, -104.5, -99.0,
        floors=2, floor_h=2.95, roof="flat", roof_mat="roof_clay_de", wall_mat="plaster_grey_de",
        plinth_h=0.70, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=3.0, chim_xy=None, gutter_faces=("S", "N"),
        curtain_face="W", door_canopy=True,
    )

    # ------------------------------------------------------------------
    # E) Organic alpha-MASK botanical hedges
    # ------------------------------------------------------------------
    H.add_compact_hedge(scene, [(875.5, -149.1), (905.5, -149.1)], height=0.95, width=0.72, seed=361, spacing=0.68)
    H.add_compact_hedge(scene, [(920.5, -149.9), (943.5, -150.8)], height=0.92, width=0.72, seed=362, spacing=0.68)
    H.add_compact_hedge(scene, [(961.75, -146.5), (961.75, -101.5)], height=1.08, width=0.70, seed=363, spacing=0.68)
    H.add_compact_hedge(scene, [(1050.5, -131.5), (1070.0, -131.5)], height=0.98, width=0.70, seed=364, spacing=0.68)
    H.add_compact_hedge(scene, [(1048.5, -105.4), (1061.0, -105.4)], height=0.92, width=0.70, seed=365, spacing=0.68)
    H.add_compact_hedge(scene, [(920.0, -158.6), (945.0, -159.1)], height=0.95, width=0.72, seed=366, spacing=0.68)

    # ------------------------------------------------------------------
    # F) Street furniture: grounded streetlamps & StVO signs
    # ------------------------------------------------------------------
    scene.add_lamp_row(
        [(884.0, -157.2), (904.0, -157.2), (924.0, -157.6), (944.0, -158.2)],
        spacing=20.0, style="de_galv_led", min_dedup_m=11.0,
    )
    scene.add_lamp_row(
        [(1040.2, -122.0), (1043.2, -108.0)],
        spacing=14.0, style="de_galv_led", min_dedup_m=11.0,
    )
    scene.add_stvo_sign((892.0, -157.0), yaw=260.0, code="Z205", height=2.30)
    scene.add_stvo_sign((938.0, -158.5), yaw=265.0, code="Z274-30", height=2.20)
    scene.add_stvo_sign((1040.8, -127.5), yaw=180.0, code="Z350", height=2.25)

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz36_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((1068.5, -131.0), "linden", 0.80, 25.0),
        ((1058.0, -111.5), "oak", 0.82, 115.0),
        ((1056.5, -106.0), "linden", 0.76, 210.0),
        ((908.0, -162.7), "linden", 0.78, 310.0),
        ((922.0, -162.4), "birch", 0.74, 65.0),
        ((938.0, -162.0), "broadleaf", 0.80, 160.0),
        ((963.0, -136.0), "linden", 0.75, 240.0),
        ((963.0, -115.0), "oak", 0.78, 15.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        H.add_mz36_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz36_telemetry"] = H.MZ36_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-36 BIRKENALLEE SE JUNCTIONS -- BUILD & HARD-GATE REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Parking/Wheel Sink: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])} ({[t['id'] for t in rep['tree_instances'][:3]]}...)")
    print(f"  Kerb Profiles     : {json.dumps(H.MZ36_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
