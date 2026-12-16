#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
demo_verify_mapkit.py -- Clean ~130-line declarative recipe showcasing the mapkit engine
on a miniature realistic Baunatal Stadtmitte street corner (Marktplatz north block).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 --python \
      /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/demo_verify_mapkit.py

Strictly 0 Cyrillic anywhere in this module.
"""

import json
import os
import sys

MAPKIT_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(MAPKIT_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/mapkit_demo"
OUT_GLB = os.path.join(OUT_DIR, "mapkit_demo_street_corner.glb")
OUT_MANIFEST = os.path.join(OUT_DIR, "mapkit_demo_manifest.json")
OUT_PREVIEW = os.path.join(OUT_DIR, "demo_preview.jpg")


def build_corner():
    # Anchor near Baunatal Marktplatz / ZOB main east-west street (tiles 401_399)
    scene = MapScene(
        name="mapkit_demo_street_corner",
        tiles=[(401, 399)],
        anchor_xz=(702.0, -26.0),
        radius=160.0,
    )

    # 1) Smooth curved south & north sidewalks + curb ribbons (strictly clear of GM_ASPHALT)
    # Road GM_ASPHALT spans roughly z=-29.5..-26.0 at x=700 and z=-30.0..-26.7 at x=740.
    # South sidewalk edge lies at z=-25.4..-26.0 and extends SOUTH (+Z, side=+1).
    # North sidewalk edge lies at z=-31.3..-32.2 and extends NORTH (-Z, side=-1).
    south_sidewalk = [
        (694.0, -25.2), (700.0, -25.3), (706.0, -25.4), (712.0, -25.5),
        (718.0, -25.6), (724.0, -25.8), (730.0, -26.0), (736.0, -26.3), (742.0, -26.7),
    ]
    north_sidewalk = [
        (694.0, -31.2), (700.0, -31.2), (706.0, -31.2), (712.0, -31.3),
        (718.0, -31.5), (724.0, -31.8), (730.0, -32.1), (736.0, -32.5), (742.0, -32.7),
    ]
    scene.add_sidewalk(south_sidewalk, side=+1, width=2.15, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.24)
    scene.add_sidewalk(north_sidewalk, side=-1, width=1.50, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.20)

    # 2) Crisp crossings flush on live asphalt: red cycle crossing + zebra crossing
    scene.add_crosswalk((705.5, -25.9), (705.5, -30.1), width=2.20, style="cycle_red_bike")
    scene.add_crosswalk((711.5, -26.1), (711.5, -30.0), width=3.00, style="zebra")

    # 3) Roundabout pocket (granite sloped apron + low 15 cm beveled inner curb + shrub mound + native tree)
    scene.add_roundabout((736.0, -19.2), outer_r=5.6, apron_w=2.3, inner_curb_h=0.15, island_height=0.88, island_style="mound_shrubs")

    # 4) 3F German house #1: gable clay roof, arched stairwell, collision-safe balconies, cafe shopfront
    bld1 = scene.add_building(
        [(696.0, -49.0), (712.0, -49.0), (712.0, -34.0), (696.0, -34.0)],
        floors=3, floor_h=3.05, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=0.70, mask=True, collider=True, name="demo_house_cafe",
    )
    bld1.add_window_grid("S", floors=3, bays=4, style="raffstore_burgundy", recess=0.11)
    bld1.add_balcony_stack("S", bay_indices=[2], floors=[1, 2], depth=1.25, style="chamfered_concrete", parapet_h=1.05, flowers="lush")
    bld1.add_window_grid("E", floors=3, bays=3, style="casement_de", recess=0.10)
    bld1.add_stairwell_bay("E", center_u=bld1.faces["E"]["L"] * 0.5, width=2.4, top="flat", grid=(3, 9))
    bld1.add_window_grid("N", floors=3, bays=4, style="casement_de", recess=0.10)
    bld1.add_shopfront("S", ground_h=3.45, sign_text="CAFE BAUNATAL", awning_color=(152, 32, 30))

    # 5) 3F corner apartment house #2: flat roof + parapet, ribbon windows, semicircular arched stairwell, metal balcony, shop
    bld2 = scene.add_building(
        [(716.0, -49.0), (733.0, -49.0), (733.0, -34.0), (716.0, -34.0)],
        floors=3, floor_h=3.00, roof="flat", wall_mat="plaster_warm_de", plinth_h=0.65, mask=True, collider=True, name="demo_house_markt",
    )
    bld2.add_window_grid("S", floors=3, bays=5, style="ribbon", recess=0.10)
    bld2.add_balcony_stack("S", bay_indices=[3], floors=[1], depth=1.15, style="metal_railing", parapet_h=1.02, flowers="lush")
    bld2.add_window_grid("E", floors=3, bays=3, style="casement_de", recess=0.10)
    bld2.add_stairwell_bay("E", center_u=bld2.faces["E"]["L"] * 0.5, width=2.5, top="semicircular_arch", grid=(3, 9))
    bld2.add_window_grid("N", floors=3, bays=5, style="casement_de", recess=0.10)
    bld2.add_shopfront("S", ground_h=3.30, sign_text="MARKT APOTHEKE", awning_color=None)

    # 6) Auto-grounded German bus shelter on sloped south sidewalk near curb
    scene.add_bus_shelter((722.2, -23.7), yaw=185.0, bays=2, style="de_red_steel")

    # 7) Organic multi-layer alpha-MASK privet hedge & wild shrub slope (outside asphalt & roundabout)
    scene.add_hedge([(695.5, -32.1), (704.0, -32.0), (712.0, -32.1)], height=1.15, width=0.78, style="privet_trimmed", seed=11)
    scene.add_hedge([(743.4, -24.0), (743.2, -13.5)], height=1.35, width=0.95, style="wild_shrub_slope", seed=29)

    # 8) Streetlamp rows with automatic spatial dedup (deliberately overlapping second call deduped!)
    scene.add_lamp_row([(698.0, -23.8), (710.0, -23.8), (722.0, -24.4), (734.0, -25.4), (740.0, -26.1)],
                       spacing=15.0, style="de_galv_led", min_dedup_m=11.0)
    scene.add_lamp_row([(700.5, -23.8), (708.0, -23.8), (720.5, -24.4)],
                       spacing=12.0, style="de_galv_led", min_dedup_m=11.0)

    # 9) German StVO signs with grounded posts & dark metallic backs
    scene.add_stvo_sign((723.6, -24.8), yaw=265.0, code="H", height=2.35)
    scene.add_stvo_sign((704.6, -24.6), yaw=260.0, code="Z205", height=2.25)
    scene.add_stvo_sign((712.9, -31.4), yaw=80.0, code="Z350", height=2.30)
    scene.add_stvo_sign((730.2, -24.7), yaw=250.0, code="Z215", height=2.30)
    scene.add_stvo_sign((713.5, -24.6), yaw=260.0, code="Z274-30", height=2.20)

    # 10) Clamped flush parking bay (ZERO wheel sink; no primitive static origami cars)
    scene.add_parking_bay([(697.5, -22.3), (710.5, -22.3)], bays=3, angle_deg=90,
                          surface="cobble_cool_de", with_cars=False, depth=4.8)

    # 11) Native tree manifest registrations (0 baked 3D trees in GLB!)
    scene.add_tree((736.0, -19.2), species="linden", scale=0.72, yaw_deg=40.0, y_offset=0.60)
    scene.add_tree((691.5, -40.0), species="oak", scale=0.88, yaw_deg=125.0)
    scene.add_tree((691.5, -47.0), species="birch", scale=0.80, yaw_deg=210.0)
    scene.add_tree((738.5, -46.0), species="conifer", scale=0.92, yaw_deg=15.0)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_corner()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=3.45, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    print("=" * 78)
    print("  MAPKIT DEMO VERIFICATION REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 3.45 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']}")
    print(f"  Road Hits         : {rep['road_hits']}")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Parking/Wheel Sink: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m (<= 0.04 m)")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    if rep["errors"]:
        for e in rep["errors"]:
            print("    ERROR:", e)
    print("=" * 78)

    # Render crisp 1024px wide QA preview JPEG directly from the exported GLB
    # Camera args use standard world (wx, wy_up, wz_south) coordinates.
    ay = scene.anchor_y
    scene.render_qa_preview(
        OUT_PREVIEW,
        cam_pos_world=(741.5, ay + 5.8, -7.5),
        cam_target_world=(713.0, ay + 4.4, -34.5),
        res_x=1024,
        res_y=640,
        sun_azim_deg=315.0,
        sun_elev_deg=32.0,
        lens=25.0,
        glb_path=OUT_GLB,
    )
    print(f"  QA Preview JPEG   : {OUT_PREVIEW}")

    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
