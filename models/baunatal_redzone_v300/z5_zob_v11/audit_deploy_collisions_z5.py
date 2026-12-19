#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z5 (ZOB v11 ULTRA-FIDELITY) - Hard-Gate Audit, Mask Overlap Check &
Exact World-Space Collision Box Exporter.

Verifies:
  1. ALL 14 Z5 GLBs pass redzone_common.validate_glb_hard_gates(max_mib=3.45):
     <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic, 0 baked 3D tree materials.
  2. ZERO mask/groundMask overlap between Z5 landmarks and outside zones (Z1..Z4, Z6, Z7, UF1..UF3).
  3. ZERO Cyrillic anywhere in landmarks.json or Z5 scripts.
  4. Emits exact world-space OBB + AABB + height collision descriptors for EVERY major building,
     City-Parkhaus, ramp walls, stairs, canopies, Kundenzentrum, Kiosk, Kirche, Carl-Bantzer,
     Marktplatz, East Towers & retaining walls in Z5 via redzone_common.export_collision_boxes("Z5", boxes)!

Run via:
  python3 /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/z5_zob_v11/audit_deploy_collisions_z5.py
"""

import json
import math
import os
import struct
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
LANDMARKS_JSON = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks.json")

for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu


Z5_NON_TREE_IDS = [
    "zob_plaza_ground",
    "zob_wheelset_island",
    "zob_kiosk_am_zob",
    "zob_west_bus_shelter",
    "zob_east_bus_pavilion",
    "zob_south_platform_canopy",
    "zob_north_platform_canopy",
    "baunatal_kirche_christus_erloeser",
    "zob_visviva_sports",
    "zob_carl_bantzer_south",
    "zob_sector_marktplatz_civic",
    "zob_sector_east_towers",
    "zob_sector_north_carl_bantzer",
    "zob_se_carl_bantzer_fitness",
]

Z5_UPGRADED_V11_IDS = {
    "zob_visviva_sports",
    "zob_plaza_ground",
    "zob_west_bus_shelter",
    "zob_kiosk_am_zob",
    "zob_east_bus_pavilion",
    "zob_wheelset_island",
    "zob_south_platform_canopy",
    "zob_north_platform_canopy",
    "zob_carl_bantzer_south",
    "zob_sector_marktplatz_civic",
    "baunatal_kirche_christus_erloeser",
    "zob_sector_east_towers",
    "zob_sector_north_carl_bantzer",
}


def inspect_glb_details(glb_path):
    with open(glb_path, "rb") as f:
        raw = f.read()
    json_len, _ = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    mats = [m.get("name", "") for m in gltf.get("materials", [])]
    has_normal = sum(1 for m in gltf.get("materials", []) if "normalTexture" in m)
    has_mr = sum(1 for m in gltf.get("materials", []) if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}))
    has_mask = sum(1 for m in gltf.get("materials", []) if m.get("alphaMode") == "MASK")
    has_tha7 = any("THA7WindowAtlasDE" in n for n in mats)
    tree_mats = [n for n in mats if any(tok in n.lower() for tok in ("bark", "trunk", "chestnut", "birch", "pine", "tree_canopy"))]
    tris = 0
    accs = gltf.get("accessors", [])
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            idx_a = prim.get("indices")
            if idx_a is not None:
                tris += accs[idx_a]["count"] // 3
    return {
        "tris": tris,
        "mats": len(mats),
        "normal_mats": has_normal,
        "mr_mats": has_mr,
        "alpha_mask_mats": has_mask,
        "has_tha7": has_tha7,
        "tree_mats": tree_mats,
    }


def rect_overlap(a, b, eps=0.05):
    return (a[0] + eps < b[1] and b[0] + eps < a[1] and a[2] + eps < b[3] and b[2] + eps < a[3])


def normalize_mask_boxes(entry):
    boxes = []
    for key in ("mask", "masks", "groundMask"):
        val = entry.get(key)
        if not val:
            continue
        if isinstance(val, dict) and "minX" in val:
            boxes.append((key, [float(val["minX"]), float(val["maxX"]), float(val["minZ"]), float(val["maxZ"])]))
        elif isinstance(val, list):
            if len(val) == 4 and all(isinstance(v, (int, float)) for v in val):
                boxes.append((key, [float(val[0]), float(val[1]), float(val[2]), float(val[3])]))
            else:
                for item in val:
                    if isinstance(item, dict) and "minX" in item:
                        boxes.append((key, [float(item["minX"]), float(item["maxX"]), float(item["minZ"]), float(item["maxZ"])]))
                    elif isinstance(item, list) and len(item) == 4:
                        boxes.append((key, [float(item[0]), float(item[1]), float(item[2]), float(item[3])]))
    return boxes


def make_box(bid, kind, cx, cz, length, width, yaw_deg, base_y, height, landmark_id):
    return {
        "id": bid,
        "kind": kind,
        "landmark_id": landmark_id,
        "cx": round(float(cx), 2),
        "cz": round(float(cz), 2),
        "length": round(float(length), 2),
        "width": round(float(width), 2),
        "yawDeg": round(float(yaw_deg), 2),
        "baseY": round(float(base_y), 2),
        "height": round(float(height), 2),
    }


def make_aabb_box(bid, kind, x0, x1, z0, z1, base_y, height, landmark_id):
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    dx, dz = abs(x1 - x0), abs(z1 - z0)
    if dx >= dz:
        return make_box(bid, kind, cx, cz, dx, dz, 0.0, base_y, height, landmark_id)
    return make_box(bid, kind, cx, cz, dz, dx, 90.0, base_y, height, landmark_id)


def build_z5_collision_boxes():
    """Builds exact world-space OBB + AABB + height collision boxes for EVERY major modeled
    building, City-Parkhaus deck/ramp/stairs, canopies, Kundenzentrum, Kiosk, Kirche,
    Carl-Bantzer twin houses/rowhouses, Marktplatz civic buildings, East Towers & walls in Z5."""
    fsb = fsu.FSBSurfaceSampler([(401, 399), (401, 400), (402, 399), (402, 400)], 720.0, -40.0, roi=(560.0, 1080.0, -225.0, 120.0))

    def gy(wx, wz):
        return fsb.hgt_at(wx, wz)

    boxes = []

    # 1. City-Parkhaus (main split-level block, ramp walls, SW spiral stair, East/West straight stairs, NE core)
    # Anchor zob_visviva_sports = (641.7, -86.9), local (bx, by) -> world (641.7 + bx, -86.9 - by)
    boxes.append(make_aabb_box("z5_parkhaus_main_block", "parking_garage", 613.9, 682.3, -90.1, -56.6, gy(648.0, -73.0), 12.6, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_parkhaus_ramp_wall_west", "retaining_wall", 647.1, 647.9, -56.8, -44.1, gy(647.5, -50.5), 1.6, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_parkhaus_ramp_wall_east", "retaining_wall", 653.9, 654.7, -56.8, -44.1, gy(654.3, -50.5), 1.6, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_parkhaus_sw_spiral_stair", "stair_tower", 616.8, 621.0, -58.6, -54.4, gy(618.9, -56.5), 15.8, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_parkhaus_east_straight_stair", "stair_tower", 682.3, 684.2, -82.4, -67.7, gy(683.2, -75.0), 10.6, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_parkhaus_west_straight_stair", "stair_tower", 612.2, 613.9, -79.1, -64.4, gy(613.0, -71.8), 10.6, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_parkhaus_ne_stair_core", "stair_tower", 676.9, 682.9, -92.1, -85.7, gy(679.9, -88.9), 14.0, "zob_visviva_sports"))

    # 2. North Ladenpassage + Visviva Sports + Orthopaedie am ZOB (calibrated 1:1 to step_338 satellite!)
    boxes.append(make_aabb_box("z5_ladenpassage_spine", "commercial", 588.5, 676.7, -106.1, -90.1, gy(632.0, -98.0), 11.6, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_visviva_sports_ne_wing", "commercial", 669.7, 687.1, -103.9, -85.7, gy(681.7, -96.0), 11.6, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_orthopaedie_am_zob_west", "medical_building", 587.5, 597.1, -86.7, -65.1, gy(592.2, -75.5), 8.5, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_orthopaedie_am_zob_east", "medical_building", 600.1, 612.4, -86.7, -61.5, gy(605.5, -74.4), 8.5, "zob_visviva_sports"))
    boxes.append(make_aabb_box("z5_orthopaedie_muellplatz", "utility_enclosure", 588.1, 595.2, -64.7, -58.1, gy(591.6, -61.4), 1.7, "zob_visviva_sports"))

    # 3. ZOB Hero Structures (Kundenzentrum HLB, Kiosk am ZOB, South & North Platform Canopies, Wheelset Island, West Divider)
    boxes.append(make_aabb_box("z5_kundenzentrum_hlb_booth", "pavilion", 694.0, 702.0, -36.6, -31.8, gy(698.0, -34.2), 3.3, "zob_east_bus_pavilion"))
    boxes.append(make_aabb_box("z5_kiosk_am_zob", "kiosk", 576.45, 582.15, -25.25, -14.45, gy(579.3, -19.8), 4.9, "zob_kiosk_am_zob"))
    boxes.append(make_aabb_box("z5_south_platform_canopy", "transit_canopy", 653.8, 693.6, -11.6, -7.8, gy(673.7, -9.8), 3.5, "zob_south_platform_canopy"))
    boxes.append(make_aabb_box("z5_north_platform_canopy", "transit_canopy", 698.9, 761.6, -24.8, -20.0, gy(730.0, -22.2), 3.6, "zob_north_platform_canopy"))
    boxes.append(make_aabb_box("z5_wheelset_island_curb", "traffic_island", 668.2, 681.6, -46.8, -36.0, gy(674.9, -41.5), 1.4, "zob_wheelset_island"))
    boxes.append(make_aabb_box("z5_west_divider_island", "traffic_island", 600.6, 648.8, -32.26, -29.10, gy(624.7, -30.68), 0.5, "zob_west_bus_shelter"))

    # 4. Kath. Kirche Christus Erloeser, Bell Tower, Pfarramt & Platz des Friedens Retaining Wall
    boxes.append(make_aabb_box("z5_kirche_bell_tower", "church_tower", 755.1, 761.7, -58.8, -52.2, gy(758.4, -55.5), 41.4, "baunatal_kirche_christus_erloeser"))
    boxes.append(make_aabb_box("z5_kirche_nave", "church", 726.0, 754.0, -82.5, -62.0, gy(740.0, -72.0), 16.5, "baunatal_kirche_christus_erloeser"))
    boxes.append(make_aabb_box("z5_kirche_pfarramt_main", "rectory", 714.0, 748.6, -48.6, -38.0, gy(731.3, -43.3), 7.8, "baunatal_kirche_christus_erloeser"))
    boxes.append(make_aabb_box("z5_kirche_pfarramt_west_annex", "rectory", 713.8, 723.8, -82.5, -48.6, gy(718.8, -65.5), 7.6, "baunatal_kirche_christus_erloeser"))
    boxes.append(make_aabb_box("z5_platz_friedens_brick_wall", "retaining_wall", 756.2, 768.0, -82.5, -62.2, gy(764.0, -72.0), 0.9, "baunatal_kirche_christus_erloeser"))

    # 5. Carl-Bantzer-Strasse South (Yellow 4F + Cohesive Broad 3F Red-Brick House + Brick Wall + B24 + Terraced Rowhouses)
    boxes.append(make_aabb_box("z5_carl_bantzer_yellow_4f", "residential", 723.5, 735.7, 12.6, 33.4, gy(729.6, 23.0), 16.6, "zob_carl_bantzer_south"))
    boxes.append(make_aabb_box("z5_carl_bantzer_redbrick_house", "residential", 699.1, 723.1, 11.4, 28.0, gy(711.1, 19.7), 13.9, "zob_carl_bantzer_south"))
    boxes.append(make_aabb_box("z5_carl_bantzer_front_brick_wall", "retaining_wall", 699.0, 736.2, 10.6, 11.3, gy(717.6, 11.0), 1.1, "zob_carl_bantzer_south"))
    boxes.append(make_aabb_box("z5_carl_bantzer_b24_block", "residential", 732.6, 760.6, 36.0, 55.5, gy(746.6, 45.7), 16.8, "zob_carl_bantzer_south"))
    boxes.append(make_box("z5_carl_bantzer_row_b19", "residential", 618.2, 38.6, 44.0, 12.8, 90.0, gy(618.2, 38.6), 10.6, "zob_carl_bantzer_south"))
    boxes.append(make_box("z5_carl_bantzer_row_b22", "residential", 654.0, 48.0, 34.0, 11.8, 44.0, gy(654.0, 48.0), 9.2, "zob_carl_bantzer_south"))
    boxes.append(make_box("z5_carl_bantzer_row_b23", "residential", 686.5, 38.5, 9.5, 10.2, 0.0, gy(686.5, 38.5), 5.2, "zob_carl_bantzer_south"))
    boxes.append(make_aabb_box("z5_se_alltime_fitness", "commercial", 785.0, 823.0, 12.0, 48.0, gy(804.0, 30.0), 13.5, "zob_se_carl_bantzer_fitness"))

    # 6. Marktplatz Civic Core (Hirschhausen, Santorini Row, Herkules-Passage, E-Center, Sparkasse, Marktstrasse 10F)
    boxes.append(make_aabb_box("z5_hirschhausen_main", "commercial", 714.0, 742.0, -119.8, -105.2, gy(728.0, -112.5), 11.5, "zob_sector_marktplatz_civic"))
    boxes.append(make_aabb_box("z5_hirschhausen_north_wing", "commercial", 711.0, 727.0, -130.1, -118.9, gy(719.0, -124.5), 7.8, "zob_sector_marktplatz_civic"))
    boxes.append(make_aabb_box("z5_marktplatz_santorini_west", "commercial", 764.0, 786.0, -115.0, -96.0, gy(775.0, -105.0), 14.5, "zob_sector_marktplatz_civic"))
    boxes.append(make_aabb_box("z5_marktplatz_santorini_east", "commercial", 786.0, 816.0, -112.0, -92.0, gy(801.0, -102.0), 15.0, "zob_sector_marktplatz_civic"))
    boxes.append(make_aabb_box("z5_marktplatz_ecenter_herkules", "commercial", 772.0, 855.0, -212.0, -162.0, gy(814.0, -187.0), 13.5, "zob_sector_marktplatz_civic"))
    boxes.append(make_aabb_box("z5_marktplatz_arcade_spine", "commercial", 815.0, 875.0, -158.0, -112.0, gy(845.0, -135.0), 14.2, "zob_sector_marktplatz_civic"))
    boxes.append(make_aabb_box("z5_marktplatz_sparkasse", "commercial", 865.0, 912.0, -125.0, -82.0, gy(888.0, -103.0), 16.0, "zob_sector_marktplatz_civic"))
    boxes.append(make_aabb_box("z5_marktstrasse_10f_tower", "residential_tower", 912.0, 944.0, -205.0, -165.0, gy(928.0, -185.0), 31.0, "zob_sector_marktplatz_civic"))

    # 7. East Towers, Kirchbaunaer Strasse, Shell Station & Duererstrasse Chevron Slabs (strictly inside Z5!)
    boxes.append(make_box("z5_kirchbaunaer_tower_12", "residential_tower", 916.0, -124.0, 38.0, 15.2, 4.0, gy(916.0, -124.0), 17.5, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_tower_13", "residential_tower", 910.0, -82.0, 44.0, 15.2, 92.0, gy(910.0, -82.0), 21.0, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_tower_14", "residential_tower", 922.0, -61.0, 34.0, 14.8, 4.0, gy(922.0, -61.0), 17.0, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_office_west", "commercial", 874.0, -129.5, 31.0, 18.5, -12.0, gy(874.0, -129.5), 13.0, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_office_east", "parking_garage", 956.0, -70.5, 36.84, 17.64, 88.0, gy(956.0, -70.5), 9.0, "zob_sector_east_towers"))
    boxes.append(make_aabb_box("z5_shell_station_shop", "commercial", 972.0, 992.0, -196.5, -181.5, gy(982.0, -189.0), 5.2, "zob_sector_east_towers"))
    boxes.append(make_aabb_box("z5_shell_station_canopy", "canopy", 970.0, 990.0, -180.5, -172.5, gy(980.0, -176.5), 5.3, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_block_north", "residential", 798.0, 16.5, 48.0, 13.4, 0.0, gy(798.0, 16.5), 18.2, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_block_east", "residential", 816.5, 38.0, 42.0, 13.4, 90.0, gy(816.5, 38.0), 18.2, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_block_south", "residential", 816.5, 94.0, 46.0, 13.2, 86.0, gy(816.5, 94.0), 14.6, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_garages_a", "garage_row", 794.5, 44.5, 25.0, 6.4, 90.0, gy(794.5, 44.5), 3.1, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_garages_b", "garage_row", 782.5, 47.5, 25.0, 6.4, 90.0, gy(782.5, 47.5), 3.1, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_chevron_7f", "residential_tower", 895.0, 32.5, 86.0, 14.5, 11.0, gy(895.0, 32.5), 23.5, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_chevron_8f", "residential_tower", 949.0, 68.0, 74.0, 14.5, -72.0, gy(949.0, 68.0), 26.8, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_garages_c", "garage_row", 885.5, 73.0, 21.0, 6.8, -12.0, gy(885.5, 73.0), 3.1, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_garages_d", "garage_row", 890.0, 86.5, 18.0, 6.8, -18.0, gy(890.0, 86.5), 3.1, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_garages_e", "garage_row", 846.5, 91.5, 17.0, 6.2, 90.0, gy(846.5, 91.5), 3.1, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_garages_f", "garage_row", 862.0, 109.5, 18.0, 6.4, 6.0, gy(862.0, 109.5), 3.1, "zob_sector_east_towers"))
    boxes.append(make_box("z5_duerer_block_3f", "residential", 898.5, 98.0, 18.0, 13.8, 78.0, gy(898.5, 98.0), 10.0, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_east_house1", "residential", 1016.0, -111.0, 22.0, 16.0, 4.0, gy(1016.0, -111.0), 9.8, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_east_garages", "garage_row", 1020.0, -89.0, 26.0, 6.8, 2.0, gy(1020.0, -89.0), 3.1, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_east_tower", "residential_tower", 1023.0, -63.0, 21.0, 20.0, 4.0, gy(1023.0, -63.0), 16.5, "zob_sector_east_towers"))
    boxes.append(make_box("z5_kirchbaunaer_east_block", "residential", 1034.0, 1.0, 38.0, 14.5, 16.0, gy(1034.0, 1.0), 13.4, "zob_sector_east_towers"))

    # 8. North Carl-Bantzer & EAM Brunnen Sector (strictly inside Z5!)
    boxes.append(make_box("z5_eam_brunnen_7f_tower", "commercial_tower", 678.0, -147.0, 38.0, 18.0, 92.0, gy(678.0, -147.0), 26.0, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_eam_brunnen_5f_wing", "commercial", 676.0, -178.0, 26.0, 16.5, 92.0, gy(676.0, -178.0), 18.2, "zob_sector_north_carl_bantzer"))
    boxes.append(make_aabb_box("z5_eam_b5_terrace_deck", "parking_deck", 667.0, 705.0, -234.0, -206.0, gy(686.0, -220.0), 3.6, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_row_b33", "residential", 585.0, 38.5, 45.0, 13.0, 90.0, gy(585.0, 38.5), 10.6, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_row_b44", "residential", 586.5, 90.0, 36.5, 12.8, 90.0, gy(586.5, 90.0), 11.0, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_row_b40", "residential", 613.5, 74.0, 24.0, 11.5, 16.0, gy(613.5, 74.0), 11.2, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_garages_b42", "garage_row", 618.0, 91.0, 24.0, 6.4, 46.0, gy(618.0, 91.0), 3.1, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_block_b47", "residential", 636.5, 98.0, 46.0, 12.8, 44.0, gy(636.5, 98.0), 17.6, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_crescent_b38a", "residential", 682.0, 74.0, 30.0, 12.6, 56.0, gy(682.0, 74.0), 16.8, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_crescent_b38b", "residential", 668.0, 102.0, 30.0, 12.4, 40.0, gy(668.0, 102.0), 16.5, "zob_sector_north_carl_bantzer"))
    boxes.append(make_box("z5_ncb_block_b46", "residential", 742.0, 88.5, 40.0, 14.5, -8.0, gy(742.0, 88.5), 8.6, "zob_sector_north_carl_bantzer"))

    return boxes


def main():
    print("=" * 84)
    print("  BAUNATAL RED-ZONE Z5 (ZOB v11 ULTRA-FIDELITY) — HARD-GATE AUDIT & COLLISION EXPORT")
    print("=" * 84)

    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        raw_lm = f.read()
    assert not any("\u0400" <= ch <= "\u04FF" for ch in raw_lm), "Cyrillic found in landmarks.json!"
    lm_data = json.loads(raw_lm)
    buildings = lm_data.get("buildings", [])
    by_id = {b["id"]: b for b in buildings}

    # 1. Hard-gate audit ALL 14 Z5 GLBs
    all_ok = True
    total_tris = 0
    print("\n[1] GLB HARD-GATE AUDIT (ALL 14 Z5 LANDMARKS):")
    for lid in Z5_NON_TREE_IDS:
        assert lid in by_id, f"Missing Z5 landmark ID in landmarks.json: {lid}"
        glb_rel = by_id[lid]["glb"]
        glb_path = os.path.join(LANDMARKS_DIR, os.path.basename(glb_rel))
        ok, rep = rc.validate_glb_hard_gates(glb_path, max_mib=3.45)
        det = inspect_glb_details(glb_path)
        total_tris += det["tris"]
        tag = "UPGRADED-v11" if lid in Z5_UPGRADED_V11_IDS else "PRESERVED   "
        if det["tree_mats"]:
            ok = False
            rep["errors"].append(f"Baked tree mats found: {det['tree_mats']}")
        if not ok:
            all_ok = False
        print(
            f"  [{tag}] {os.path.basename(glb_path):38s} | {rep['size_mib']:5.3f} MiB | "
            f"{det['tris']:6,d} tris | imgs={rep['image_count']:2d} | nor={det['normal_mats']:2d} mr={det['mr_mats']:2d} mask={det['alpha_mask_mats']:1d} | "
            f"THA7={'Y' if det['has_tha7'] else '-'} | ok={ok} errs={rep['errors']}"
        )

    assert all_ok, "One or more Z5 GLBs failed hard gates!"
    for phantom_id in ("zob_v10_tree_wheelset_west_1", "zob_v10_tree_wheelset_west_2"):
        assert phantom_id not in by_id, f"Phantom sidewalk tree {phantom_id} still present in landmarks.json!"
    tree_entries = [b for b in buildings if b["id"].startswith("zob_v10_tree")]
    print(f"  Total Z5 triangles: {total_tris:,} | Native zob_v10_tree_* entries preserved: {len(tree_entries)}")

    # 2. Check ZERO mask overlap with non-Z5 zones in landmarks.json
    print("\n[2] CROSS-ZONE MASK OVERLAP AUDIT:")
    z5_id_set = set(Z5_NON_TREE_IDS) | {b["id"] for b in tree_entries}
    z5_masks = []
    for lid in Z5_NON_TREE_IDS:
        for k, rect in normalize_mask_boxes(by_id[lid]):
            z5_masks.append((lid, k, rect))
    overlaps_redzone = []
    overlaps_legacy = []
    for b in buildings:
        if b["id"] in z5_id_set:
            continue
        is_rz = b["id"].startswith(("bz_", "uf", "z1_", "z2_", "z3_", "z4_", "z6_", "z7_"))
        for k2, r2 in normalize_mask_boxes(b):
            for lid1, k1, r1 in z5_masks:
                if rect_overlap(r1, r2, eps=0.25):
                    if is_rz:
                        overlaps_redzone.append((lid1, k1, r1, b["id"], k2, r2))
                    else:
                        overlaps_legacy.append((lid1, k1, r1, b["id"], k2, r2))
    print(f"  Z5 masks audited: {len(z5_masks)} | Red-Zone cross-sector overlaps: {len(overlaps_redzone)} | Pre-existing legacy overlaps: {len(overlaps_legacy)}")
    for ov in overlaps_redzone:
        print("   REDZONE OVERLAP:", ov)
    assert len(overlaps_redzone) == 0, f"Red-zone mask overlap detected: {overlaps_redzone}"

    # 2B. Check ZERO road_hits on ALL Z5 zob_v10_tree_* entries against live .fsb GM_ASPHALT & modeled ZOB roads/tracks
    print("\n[2B] Z5 TREE ROAD-HITS AUDIT (LIVE FSB ASPHALT + MODELED ZOB ROADS/TRACKS):")
    import types
    import numpy as np
    ZOB_V7_DIR = os.path.join(V300_DIR, "zob_v7")
    if ZOB_V7_DIR not in sys.path:
        sys.path.insert(0, ZOB_V7_DIR)
    for _sn in ("build_baunatal_stadtmitte_zob", "build_kassel_wave68", "bpy", "bmesh", "mathutils"):
        if _sn not in sys.modules:
            _m = types.ModuleType(_sn)
            _m.make_packed_img_mat = None
            _m._export_glb = None
            _m.Vector = lambda *a: a
            _m.Matrix = lambda *a: a
            _m.Euler = lambda *a: a
            sys.modules[_sn] = _m
    import build_zob_v7_tracks_platforms as v7_tr
    import zob_v9_layout as lay_tr
    sp_tr = v7_tr.LiveRailSpline()
    v7_tr._SPLINE_REF = sp_tr

    all_gmasks = []
    for eb in buildings:
        for k_m, r_m in normalize_mask_boxes(eb):
            if k_m == "groundMask":
                all_gmasks.append(r_m)

    def _pt_in_tri(px, pz, x0, z0, x1, z1, x2, z2):
        d0 = (px - x1) * (z0 - z1) - (x0 - x1) * (pz - z1)
        d1 = (px - x2) * (z1 - z2) - (x1 - x2) * (pz - z2)
        d2 = (px - x0) * (z2 - z0) - (x2 - x0) * (pz - z0)
        return not (((d0 < 0) or (d1 < 0) or (d2 < 0)) and ((d0 > 0) or (d1 > 0) or (d2 > 0)))

    live_road_tris = []
    for ix, iz in [(401, 399), (401, 400), (402, 399), (402, 400)]:
        pf = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(pf):
            continue
        hdr, payload = fsu._read_fsb(pf)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx_arr = tcx + gp[:, 0] * 0.02
        wz_arr = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        for k_t in range(len(gidx)):
            if int(mats_g[k_t]) not in (0, 13):
                continue
            tri = gidx[k_t]
            cx_t, cz_t = float(wx_arr[tri].mean()), float(wz_arr[tri].mean())
            if any(gm[0] <= cx_t <= gm[1] and gm[2] <= cz_t <= gm[3] for gm in all_gmasks):
                continue
            live_road_tris.append((wx_arr[tri], wz_arr[tri]))

    road_hits = []
    for tb in tree_entries:
        tx_w, tz_w = float(tb["x"]), float(tb["z"])
        if any(_pt_in_tri(tx_w, tz_w, xs[0], zs[0], xs[1], zs[1], xs[2], zs[2]) for xs, zs in live_road_tris):
            road_hits.append((tb["id"], tx_w, tz_w, "FSB_ASPHALT"))
            continue
        if 583.0 <= tx_w <= 759.0:
            zn_bus = lay_tr.z_paver_asphalt_seam(tx_w) if tx_w <= 693.0 else lay_tr.z_north_bus_curb(tx_w)
            if zn_bus <= tz_w <= lay_tr.z_south_bus_curb(tx_w):
                road_hits.append((tb["id"], tx_w, tz_w, "ZOB_BUS_LANE"))
            elif tx_w <= 689.5 and lay_tr.z_north_plaza_curb(tx_w) <= tz_w <= lay_tr.z_paver_asphalt_seam(tx_w):
                if not lay_tr.point_in_teardrop(tx_w, tz_w, margin=-0.5):
                    road_hits.append((tb["id"], tx_w, tz_w, "ZOB_WEST_LOOP"))
            else:
                _, _, wz_g1, _, _, _, nz_r = sp_tr.sample_x(tx_w)
                n2_r = v7_tr.track2_offset(tx_w)
                if (wz_g1 + nz_r * (min(0.0, n2_r) - 1.5)) <= tz_w <= (wz_g1 + nz_r * 1.8):
                    road_hits.append((tb["id"], tx_w, tz_w, "ZOB_TRACKS"))
                elif (wz_g1 + nz_r * 3.9) <= tz_w <= (wz_g1 + nz_r * lay_tr.south_cycleway_south_n(tx_w)):
                    road_hits.append((tb["id"], tx_w, tz_w, "ZOB_SOUTH_FOOTPATH"))
    print(f"  Z5 trees audited: {len(tree_entries)} | road_hits: {len(road_hits)} {road_hits}")
    assert len(road_hits) == 0, f"Tree road_hits detected: {road_hits}"

    # 3. Check ZERO Cyrillic in ALL z5_zob_v11 Python scripts
    print("\n[3] ZERO-CYRILLIC SOURCE AUDIT (z5_zob_v11/*.py):")
    cyr_hits = []
    for fn in sorted(os.listdir(BASE_DIR)):
        if fn.endswith(".py"):
            txt = open(os.path.join(BASE_DIR, fn), "r", encoding="utf-8").read()
            if any("\u0400" <= ch <= "\u04FF" for ch in txt):
                cyr_hits.append(fn)
    print(f"  Cyrillic files in z5_zob_v11: {len(cyr_hits)} {cyr_hits}")
    assert not cyr_hits, f"Cyrillic found in Z5 scripts: {cyr_hits}"

    # 4. Export Z5 Collision Boxes
    print("\n[4] EXPORTING EXACT WORLD-SPACE COLLISION BOXES FOR Z5:")
    boxes = build_z5_collision_boxes()
    out_coll = rc.export_collision_boxes("Z5", boxes)
    print(f"  Exported {len(boxes)} collision boxes -> {out_coll}")
    print("\n=== Z5 AUDIT & COLLISION EXPORT COMPLETE (ALL GATES GREEN!) ===")


if __name__ == "__main__":
    main()
