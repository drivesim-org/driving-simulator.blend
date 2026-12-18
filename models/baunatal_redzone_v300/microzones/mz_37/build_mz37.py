#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz37.py -- High-precision 1:1 Microzone MZ-37
(Maximilian-Kolbe-Str. South & East Corridor, wx in [936, 1112], wz in [-8, 160],
center 51.251863, 9.415605).

Builds crisp 12-14 cm granite kerbs, muted warm-grey paver (#8A8780) footpaths with
strict fsb_kerb + 0.030 m clearance and anti-wave curvature clamping, flush paver/cobble
courtyards, grounded sandstone retaining walls, dense alpha-MASK hedges, German street
furniture (furniture_de + mapkit props, road verges only, ZERO parked cars), and 13
detailed Baunatal buildings using THA7WindowAtlasDE, thin 0.16 m balconies with slender
metallic picket railings, recessed doors/windows, GarageDoorSteelDE doors, chimneys
and eave gutters. masks=[] guarantees mask_overlaps == 0; tree_instances use mz37_tree_*.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_37/build_mz37.py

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
from mapkit.terrain_math import (
    sample_road_or_ground_y_safe, is_asphalt,
    footprint_min_ground_y, ground_prop_safely,
)
from mapkit import furniture_de as fde

import build_mz37_helpers as H

TILES = [(401, 399), (401, 400), (402, 399), (402, 400)]
ANCHOR_XZ = (1004.6, 84.4)
RADIUS = 180.0
BBOX = (936.0, 1112.0, -8.0, 160.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz37_max_kolbe_detail.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz37_manifest.json")


def build_scene():
    H.install_compact_architecture()
    scene = MapScene(
        name="bz_mz37_max_kolbe_detail",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    H.register_paver_warm_grey(scene)
    H.register_mz37_extra_materials(scene)
    print(f"  [mz37] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ------------------------------------------------------------------
    # A) Wave-free 12-14 cm granite kerbs & warm-grey paver footpaths
    #    (redzone_curb_smooth.py + fsb_kerb + 0.030 m clearance)
    # ------------------------------------------------------------------
    curbs = [
        ("K1A_MainWest_N", [(983.05, -4.29), (984.6, 3.9), (986.47, 12.0), (988.34, 19.97), (990.46, 28.0), (993.56, 35.91), (994.66, 44.01), (997.26, 51.97), (998.62, 55.98), (999.38, 57.94)], +1, 1.55),
        ("K1B_MainWest_S", [(999.39, 57.95), (1000.92, 61.82), (1002.43, 65.69), (1003.92, 69.57), (1005.42, 73.45), (1006.91, 77.32), (1007.99, 81.3), (1009.03, 85.29)], +1, 1.55),
        ("K2A_MainEast_M", [(1022.39, 70.04), (1023.92, 74.01), (1025.47, 77.97), (1027.07, 82.01), (1028.71, 86.03), (1030.33, 89.97), (1031.96, 93.99), (1033.68, 97.98), (1035.55, 102.02), (1037.37, 105.97), (1039.23, 110.01)], -1, 1.45),
        ("K2B_MainEast_S", [(1043.0, 118.2), (1046.72, 125.99), (1050.52, 133.94)], -1, 1.45),
        ("K_GalleriaW", [(1027.84, 65.97), (1029.16, 70.0), (1030.46, 73.96), (1031.77, 77.92), (1033.07, 81.87), (1034.38, 85.83)], +1, 1.40),
        ("K_EastLaneW", [(1084.85, 85.98), (1085.81, 89.97), (1086.79, 94.02), (1087.73, 97.97), (1088.68, 101.92), (1089.64, 105.87), (1090.6, 109.83), (1091.56, 113.78)], +1, 1.35),
        ("K_EastLaneE", [(1089.78, 86.46), (1090.72, 90.42), (1091.68, 94.37), (1092.63, 98.32), (1093.57, 102.28)], -1, 1.25),
        ("K_SouthLaneW", [(1018.78, 122.0), (1019.23, 130.0), (1017.17, 138.0)], +1, 1.35),
    ]
    for cname, cpts, cside, cfw in curbs:
        H.add_smooth_curb_and_footpath(
            scene, cpts, side=cside, foot_w=cfw, curb_w=0.18, curb_h=0.13,
            paver="paver_warm_grey_de", style="BordsteinGranitDE", kerb_clear=0.030, name=cname,
        )

    # ------------------------------------------------------------------
    # A2) Junction & corridor asphalt/median detail (HUNT09-02)
    #     Replaces raw bright-green FSB GM_VERGE wedge in the middle of the
    #     junction and white FSB mark20 stripes with authentic dark asphalt.
    # ------------------------------------------------------------------
    # Ground mask boxes clear the whole raw FSB junction wedge (mats 0/8/9/10)
    # and FSB white mark20 stripes; our crisp asphalt deck, granite/lawn median
    # island and courtyard lawn fill replace them 1:1 (groundMasks registered
    # in landmarks.json, see register_mz37.py).
    H.add_junction_asphalt_deck(scene)
    H.add_median_island(scene)
    H.add_courtyard_lawn_fill(scene)

    # ------------------------------------------------------------------
    # B) Flush warm-grey paver driveway aprons & courtyards (<= +0.022 m FSB)
    #    ZERO parked cars inside GLB!
    # ------------------------------------------------------------------
    aprons = [
        ("A2_Galleria_Court", (1041.0, 1058.0, 83.0, 87.2)),
        ("A3_B04_Court", (1041.0, 1058.0, 30.0, 37.2)),
        ("A5_B06_Court", (965.0, 979.0, 86.0, 89.2)),
    ]
    for aname, arect in aprons:
        H.add_flush_paver_apron(scene, arect, mat="paving_gray_court_de", grid_step=1.8, name=aname)

    # ------------------------------------------------------------------
    # C) Grounded sandstone retaining walls with granite coping
    # ------------------------------------------------------------------
    H.add_retaining_wall(scene, [(962.0, 111.2), (981.5, 111.2)], thickness=0.34, top_offset=0.22, min_height=0.70, mat="stone_wall_de", cap_mat="granite_de", name="W1_B06_N")
    H.add_retaining_wall(scene, [(939.0, 134.2), (955.5, 134.2)], thickness=0.34, top_offset=0.22, min_height=0.70, mat="stone_wall_de", cap_mat="granite_de", name="W2_B08_S")
    # W3_B09_S removed with invented B09 house (HUNT09-01)

    # ------------------------------------------------------------------
    # D) 13 Detailed Baunatal Buildings (mask=False -> zero mask overlaps)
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
        fb_u = max(2, min(3, int(front_bays_upper)))
        fb_g = max(2, min(2, int(front_bays_ground)))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=fb_u, style="casement_de", recess=0.10)
        if fb_g >= 2:
            bld.add_window_grid(front_face, floors=[0], bays=fb_g, style="casement_de", recess=0.10)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            if curtain_face == fn:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=2, style="curtain_wall", recess=0.11)
            elif garage_face == fn:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=2, style="casement_de", recess=0.10)
                else:
                    bld.add_window_grid(fn, floors=[0], bays=2, style="casement_de", recess=0.10)
            else:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=2, style="casement_de", recess=0.10)
                else:
                    bld.add_window_grid(fn, floors=[0], bays=2, style="casement_de", recess=0.10)

        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.35, top=stair_top, grid=(3, 8))
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=1.05, style="metal_railing", parapet_h=0.98, flowers="lush",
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

    # B01: Galleria North - 4F apartment with stairwell & thin balconies
    make_windowed_house(
        "mz37_b01_galleria_north", 1040.5, 1060.0, 62.5, 82.5,
        floors=4, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, front_face="S", front_bays_upper=4, front_bays_ground=3, side_bays=4,
        door_u=6.0, chim_xy=(1050.0, 72.5), gutter_faces=("S", "N"),
        stair_face="S", stair_u=10.5, stair_top="semicircular_arch",
        balcony_face="W", balcony_bays=(2,), balcony_floors=(1, 2, 3),
    )

    # B02: Galleria South - 3F modern apartment with curtain corner & GarageDoorSteelDE
    make_windowed_house(
        "mz37_b02_galleria_south", 1040.6, 1060.5, 87.5, 107.0,
        floors=3, floor_h=2.95, roof="flat", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        plinth_h=0.65, front_face="N", front_bays_upper=4, front_bays_ground=3, side_bays=3,
        door_u=5.5, gutter_faces=("S", "N"),
        curtain_face="W", balcony_face="E", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="N", garage_u=14.5,
    )

    # B03: East Corner - 3F Eckhaus with thin balconies & garage
    make_windowed_house(
        "mz37_b03_east_corner", 1065.5, 1085.5, 97.0, 113.5,
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.70, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=6.0, chim_xy=(1075.5, 105.0), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="N", garage_u=4.0,
    )

    # B04: East Mitte - 3F townhouse with courtyard apron & balconies
    make_windowed_house(
        "mz37_b04_east_mitte", 1040.5, 1060.5, 37.5, 56.5,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, front_face="N", front_bays_upper=4, front_bays_ground=3, side_bays=3,
        door_u=5.5, chim_xy=(1050.5, 47.0), gutter_faces=("S", "N"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="N", garage_u=15.0,
    )

    # B05: North-East Civic - 3F modern stadthaus with SpandrelPanelDE curtain wall & garage
    make_windowed_house(
        "mz37_b05_ne_civic", 1022.5, 1041.5, 3.0, 20.5,
        floors=3, floor_h=3.05, roof="flat", roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        plinth_h=0.70, front_face="S", front_bays_upper=4, front_bays_ground=3, side_bays=4,
        door_u=10.5, gutter_faces=("S", "N"),
        curtain_face="S", balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="W", garage_u=5.0,
    )

    # B06: Central West - 4F apartment with stairwell & thin balconies
    make_windowed_house(
        "mz37_b06_central_west", 961.5, 981.8, 89.5, 109.5,
        floors=4, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.75, front_face="E", front_bays_upper=4, front_bays_ground=3, side_bays=4,
        door_u=5.5, chim_xy=(971.5, 99.5), gutter_faces=("W", "E"),
        stair_face="E", stair_u=6.5, stair_top="semicircular_arch",
        balcony_face="W", balcony_bays=(2,), balcony_floors=(1, 2, 3),
    )

    # B07: West Mid - 3F Eckhaus with balconies & garage
    make_windowed_house(
        "mz37_b07_west_mid", 937.5, 956.5, 92.5, 112.5,
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.70, front_face="E", front_bays_upper=4, front_bays_ground=3, side_bays=3,
        door_u=6.0, chim_xy=(947.0, 102.5), gutter_faces=("W", "E"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1, 2),
        garage_face="E", garage_u=16.0,
    )

    # B08: South-West Eckhaus - 3F apartment with stairwell & balconies
    make_windowed_house(
        "mz37_b08_sw_eckhaus", 937.5, 956.0, 137.5, 157.5,
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.70, front_face="N", front_bays_upper=4, front_bays_ground=3, side_bays=4,
        door_u=5.0, chim_xy=(946.5, 147.5), gutter_faces=("S", "N"),
        stair_face="N", stair_u=10.0, stair_top="semicircular_arch",
        balcony_face="E", balcony_bays=(1, 2), balcony_floors=(1, 2),
    )

    # B09: removed (HUNT09-01: invented flat-roof apartment house sitting 0.5m off curb at x=974.5..994.5,z=47..61.5;
    # real SV shows open green courtyard / park gap between Duererstrasse tower and Maximilian-Kolbe roadway).

    # B10: West South Townhouse - 2F gable house with garage
    make_windowed_house(
        "mz37_b10_west_south", 950.5, 961.8, 56.5, 75.5,
        floors=2, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.5, chim_xy=(956.0, 66.0), gutter_faces=("W", "E"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,),
        garage_face="N", garage_u=4.0,
    )

    # B11: SE Cottage - 2F cottage at Z=[143.5,157.5]
    make_windowed_house(
        "mz37_b11_se_cottage", 1082.2, 1097.6, 143.5, 157.5,
        floors=2, floor_h=2.85, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=5.0, chim_xy=(1090.0, 150.5), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
    )

    # B12: North Annex - 1F courtyard garage (GarageDoorSteelDE)
    b_b12 = scene.add_building(
        [(1062.5, -6.5), (1066.5, -6.5), (1066.5, -1.8), (1062.5, -1.8)],
        floors=1, floor_h=2.95, roof="flat", wall_mat="plaster_grey_de",
        plinth_h=0.45, mask=False, collider=True, name="mz37_b12_ne_annex",
    )
    b_b12.add_window_grid("S", floors=[0], bays=2, style="casement_de", recess=0.10)
    H.add_recessed_garage_door(scene, b_b12, "E", center_u=2.35, width=2.10, height=2.10)
    H.add_recessed_garage_door(scene, b_b12, "W", center_u=2.35, width=2.10, height=2.10)

    # B13: West Mid North - 2F gable house at x=[937.2,951.2], z=[20.5,40.5]
    make_windowed_house(
        "mz37_b13_west_n_2f", 937.2, 951.2, 20.5, 40.5,
        floors=2, floor_h=2.90, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.65, front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=5.5, chim_xy=(944.0, 30.5), gutter_faces=("W", "E"),
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,),
    )

    # ------------------------------------------------------------------
    # E) Dense continuous trimmed alpha-MASK botanical hedges
    # ------------------------------------------------------------------
    H.add_compact_hedge(scene, [(1061.6, 64.0), (1061.6, 82.0)], height=1.15, width=0.72, seed=371, spacing=1.35)
    H.add_compact_hedge(scene, [(1061.6, 88.0), (1061.6, 104.0)], height=1.10, width=0.72, seed=372, spacing=1.35)
    H.add_compact_hedge(scene, [(1041.0, 58.2), (1058.0, 58.2)], height=1.05, width=0.70, seed=373, spacing=1.35)
    H.add_compact_hedge(scene, [(983.6, 92.0), (983.6, 107.5)], height=1.15, width=0.72, seed=374, spacing=1.35)
    H.add_compact_hedge(scene, [(939.0, 135.0), (955.0, 135.0)], height=1.05, width=0.70, seed=375, spacing=1.35)
    # Hedge seed 376 at B09 z=46.4 removed (HUNT09-01)
    H.add_compact_hedge(scene, [(1063.2, 98.5), (1063.2, 112.5)], height=1.10, width=0.70, seed=377, spacing=1.35)
    H.add_compact_hedge(scene, [(1080.2, 145.0), (1080.2, 156.5)], height=1.10, width=0.70, seed=378, spacing=1.35)
    H.add_compact_hedge(scene, [(958.2, 94.0), (958.2, 111.0)], height=1.15, width=0.72, seed=379, spacing=1.35)
    H.add_compact_hedge(scene, [(963.5, 63.0), (964.5, 73.5)], height=1.05, width=0.70, seed=380, spacing=1.35)
    H.add_compact_hedge(scene, [(1043.2, 4.0), (1043.2, 20.0)], height=1.05, width=0.70, seed=381, spacing=1.35)
    H.add_compact_hedge(scene, [(1098.5, 146.0), (1098.5, 156.5)], height=1.05, width=0.70, seed=382, spacing=1.35)

    # ------------------------------------------------------------------
    # F) Street furniture: grounded lamps, road-verge StVO signs (NO signs
    #    in lawns/courts/lots!), furniture_de props on connected sidewalks/courts
    # ------------------------------------------------------------------
    # Grounded German streetlamps on road verges (min sep >= 11 m)
    for lx, lz in [
        (983.8, 8.2), (987.8, 20.2), (990.0, 63.0), (998.0, 78.0),
        (991.0, 92.0), (1030.4, 78.2), (1036.2, 96.2), (1087.2, 102.2),
    ]:
        if not scene.register_lamp(lx, lz, min_dedup_m=11.0):
            raise RuntimeError(f"Lamp dedup hit at ({lx}, {lz})")
        gmin = footprint_min_ground_y(scene.fsb, lx, lz, footprint_r=0.55)
        anchor_y = ground_prop_safely(scene.fsb, lx, lz, footprint_r=0.55, embed_m=0.28)
        z_bot = anchor_y - scene.anchor_y
        z_top = (gmin - scene.anchor_y) + 8.0
        c_loc = scene.to_local(lx, anchor_y, lz)
        ux, uy = c_loc[0], c_loc[1]
        scene.mesh.add_cylinder_world(ux, uy, z_bot, z_bot + 0.55, 0.135, "plinth_dark_de", segs=10, cap_top=True)
        scene.mesh.add_cylinder_world(ux, uy, z_bot + 0.45, z_top, 0.068, "GalvSteelDE", segs=10, cap_top=False)
        scene.mesh.add_box_world(
            (ux - 0.52, uy - 0.14, z_top - 0.08),
            (ux + 0.52, uy + 0.14, z_top + 0.03),
            "GalvSteelDE", uv_scale=0.5, skip_bottom=False,
        )

    # Road-verge StVO signs ONLY (never in courtyards/lawns/parking lots!)
    scene.add_stvo_sign((983.0, 35.0), yaw=180.0, code="Z205", height=2.30)
    scene.add_stvo_sign((982.2, -1.0), yaw=180.0, code="Z274-30", height=2.20)
    scene.add_stvo_sign((1025.7, 67.5), yaw=0.0, code="Z350", height=2.25)
    scene.add_stvo_sign((1055.0, 136.0), yaw=180.0, code="Z205", height=2.30)

    # Authentic German furniture_de props on connected courts/sidewalk verges
    # All positions verified clear of road mats {0,10,1,13} and explicitly grounded
    # to the minimum FSB surface across their footprint (zero levitation).
    def _prop_base(px, pz, fr=1.15, embed=0.09):
        return footprint_min_ground_y(scene.fsb, px, pz, footprint_r=fr) - embed
    fde.add_german_park_bench(scene, pos_xz=(1058.0, 85.2), yaw=0.0, base_y=_prop_base(1058.0, 85.2, 1.25, 0.10),
                              length=1.80, add_collider=False, name="mz37_bench_01")
    fde.add_hex_concrete_planter(scene, pos_xz=(1045.5, 85.0), yaw=0.0, base_y=_prop_base(1045.5, 85.0, 0.95, 0.06),
                                 radius=0.72, height=0.58, with_shrub=True, seed=41, add_collider=False, name="mz37_planter_01")
    fde.add_hex_concrete_planter(scene, pos_xz=(1050.0, 85.0), yaw=15.0, base_y=_prop_base(1050.0, 85.0, 0.95, 0.06),
                                 radius=0.72, height=0.58, with_shrub=True, seed=42, add_collider=False, name="mz37_planter_02")
    fde.add_deutsche_post_box(scene, pos_xz=(1018.0, 124.0), yaw=270.0, base_y=_prop_base(1018.0, 124.0, 0.45, 0.06),
                              mount="pedestal", add_collider=False, name="mz37_postbox_01")
    fde.add_stvo_bollard(scene, pos_xz=(1039.5, 80.5), yaw=0.0, base_y=_prop_base(1039.5, 80.5, 0.30, 0.05),
                         style="urban", height=0.92, add_collider=False, name="mz37_bollard_01")
    fde.add_stvo_bollard(scene, pos_xz=(1018.0, 125.0), yaw=0.0, base_y=_prop_base(1018.0, 125.0, 0.30, 0.05),
                         style="urban", height=0.92, add_collider=False, name="mz37_bollard_02")

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz37_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((1056.0, 85.0), "linden", 0.80, 25.0),
        ((1044.5, 85.0), "oak", 0.78, 115.0),
        ((979.0, 87.0), "linden", 0.76, 210.0),
        ((962.5, 112.5), "birch", 0.75, 310.0),
        ((977.5, 44.5), "broadleaf", 0.80, 65.0),
        ((1062.5, 87.5), "linden", 0.74, 160.0),
        ((1058.5, 30.0), "oak", 0.76, 240.0),
        ((970.5, 48.0), "birch", 0.72, 15.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        H.add_mz37_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz37_telemetry"] = H.MZ37_TELEMETRY
    man["ground_masks"] = H.MZ37_GROUND_MASKS_DICT
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-37 MAXIMILIAN-KOLBE SOUTH & EAST CORRIDOR -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(H.MZ37_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
