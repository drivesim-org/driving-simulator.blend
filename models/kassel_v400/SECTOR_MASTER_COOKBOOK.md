# Kassel v400 Sector Master Cookbook (Read This — Do NOT Read Full Helper Source Files!)

This 1-page reference gives you every exact API, JSON schema, and CLI command needed to build, audit, render, and critique a DriveSim 3.0.0 Kassel sector (`KS-001`..`KS-100`) cleanly and fast (~12–20 steps per cycle, zero wasted exploration).

---

## 1. Quick Start for Every Cycle

1. **Get your sector brief** (extracts `.fsb` + summarizes LoD2, OSM, and street photos in 1 command):
   ```bash
   /home/user/.local/opt/drivesim-venv/bin/python \
     /home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools/sector_pipeline.py \
     --brief --sector KS-XXX
   ```
2. **Inspect visuals (max 1–2 parallel `read_file` batches)**:
   - Call `read_file` on `<sdir>/refs/aerial_dop20.jpg` + 3–5 outdoor street photos from `<sdir>/refs/street_refs/*.jpg` (skip indoor/unrelated shots).
   - If Cycle >= 2, read `<sdir>/ARCHITECTURE_NOTES.md`, `<sdir>/qa/critique_log.md`, and `<sdir>/STATE.json`.
   - Do **NOT** read `kassel_sector_helpers.py`, `audit_kassel_sector.py`, or `mapkit/*.py` unless fixing a specific traceback; everything you need is right below!
3. **Write/refine `<sdir>/build/build_ks_xxx.py`** (must both export GLBs to `docs/game_assets/landmarks/ksXXX_*.glb` AND call `ksh.register_sector_entries(...)` at the end).
4. **Run the complete Build → Audit → Real C++ EGL Render → 1:1 Comparison Sheets pipeline in ONE command**:
   ```bash
   /home/user/.local/opt/drivesim-venv/bin/python \
     /home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools/sector_pipeline.py \
     --run --sector KS-XXX --cycle <N> --builder <sdir>/build/build_ks_xxx.py
   ```
5. **Ruthless, Token-Efficient Visual Critique (`read_file` MANDATORY)**:
   - First call `read_file` on the **2 stitched contact sheets**: `renders/cycle_NN/qa_contact_overview.jpg` and `renders/cycle_NN/qa_contact_refs.jpg` (if present). Only open 1–2 individual full-res `comparison_*.jpg` or `diag_*.jpg` when zooming into a specific hero landmark defect! Do NOT call `read_file` on 8–12 separate full-res JPEGs per cycle.
   - Compare pixel-by-pixel against `aerial_dop20.jpg` & real street photos at the SAME camera position/angle.
   - Update `<sdir>/qa/critique_log.md`, `<sdir>/ARCHITECTURE_NOTES.md`, `<sdir>/STATE.json`, and call `ksh.update_sector_board(...)`.

---

## 2. Exact `mapkit` API Reference (Poly Haven PBR Maps Already Installed!)

```python
import os, sys
for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_sector_helpers as ksh
from mapkit import MapScene, w2b, b2w
from mapkit import furniture_de
```

### `MapScene` Setup & Export
```python
scene = MapScene(name="ks001_block_a", tiles=[(ix, iz), ...], anchor_xz=(anc_x, anc_z), radius=180.0)
# Anchor terrain height: scene.anchor_y (from live .fsb!)
# Live terrain/road queries: scene.ground_y(wx, wz), scene.road_y(wx, wz), scene.is_asphalt(wx, wz)
# World (wx East, wy Up, wz South) -> Blender local (lx East, ly North, lz Up):
#   lx, ly, lz = scene.to_local(wx, wy, wz)
ok, report = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_manifest, raise_on_fail=False)
# NOTE: For Tier-2/3 standard GLBs keep <= 2.20 MiB; Tier-1 hero/enterable <= 3.45 MiB!
# Split large sectors into 2-6 sub-block GLBs so every sub-block gets full detail & texture budget!
```

### Built-in Poly Haven PBR Material Keys (`scene.mat_bank`)
- **Walls**: `"plaster_cream_de"`, `"plaster_warm_de"`, `"plaster_grey_de"`, `"brick_red_de"`, `"brick_sand_de"`, `"stone_wall_de"`, `"concrete_conc"`, `"plinth_dark_de"`
- **Roofs**: `"roof_clay_de"`, `"roof_slate_de"`, `"roof_metal_de"`
- **Ground/Curbs**: `"granite_de"`, `"concrete_block_de"`, `"cobble_cool_de"`, `"cobble_blue_de"`, `"block_warm_de"`, `"basalt_cobble"`, `"grass"`, `"gully"`
- **Solid/Custom**: `"WhiteFrameDE"`, `"DarkMetalFrameDE"`, plus custom tinted solids via `scene.mat_bank.register_solid_mat(name, (r,g,b), roughness=0.80, metallic=0.0, spec=0.25)` (linear RGB 0..1!)

### Buildings (`BuildingHandle`)
```python
# footprint_xz: CCW/CW polygon [(wx, wz), ...] (supports 4+ vertices; rectangles get full N/S/E/W faces)
# roof: "gable" | "hip" | "flat" | "mansard" | "shed"
bld = scene.add_building(
    footprint_xz, floors=4, floor_h=3.1, roof="gable",
    roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
    plinth_h=0.70, mask=True, collider=True, name="b_name",
)
# faces: "N", "S", "E", "W" (or check bld.faces.keys() for polygon faces)
bld.add_window_grid("S", floors=4, bays=5, style="casement_de", recess=0.11, frame_mat="WhiteFrameDE")
# window styles: "casement_de", "ribbon", "raffstore_burgundy", "raffstore_grey", "atelier", "arched"
bld.add_balcony_stack("S", bay_indices=[2], floors=[1, 2], depth=1.25, style="metal_railing", parapet_h=1.05, flowers="lush")
bld.add_stairwell_bay("N", center_u=None, width=2.6, top="semicircular_arch", grid=(3, 9))
bld.add_shopfront("S", ground_h=3.5, sign_text="BAECKEREI", awning_color=(156, 34, 34))
bld.add_entry_door("N", center_u=None, width=1.1, height=2.25, with_canopy=True)
```
*Tip*: For irregular OSM/LoD2 polygons (L-shapes, curves, towers, churches, rotundas, domes, canopies, tram tracks/catenary, stepped stairs), combine `MapScene` with `scene.mesh` (the `MeshAccumulator` attribute on `MapScene`!):
- `scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat_name, uv_scale=None, smooth=False, force_up=False)` (points in Blender local `(lx, ly, lz)` via `scene.to_local(wx, wy, wz)`!)
- `scene.mesh.add_box_world(p_min_local, p_max_local, mat_name, uv_scale=None, skip_bottom=False)`
- `scene.mesh.add_cylinder_world(cx_l, cy_l, z0_l, z1_l, radius, mat_name, segs=24, cap_top=True, cap_bottom=False)`
- `scene.mesh.add_poly_world(pts_local, mat_name, uvs=None, smooth=False)`
- Or use `kassel_builder_kit` (`import kassel_builder_kit as kbk`) for matched LoD2+OSM buildings, asphalt-safe placement, strictly disjoint clipped masks, and one-line `kbk.register_sector_scenes(...)`!
- ALWAYS add buried foundation skirts (`ground_y - 1.5 m`) on every wall, plaza slab, and platform so NOTHING floats on slopes!

### Streets, Curbs, Furniture & Native Trees
```python
scene.add_sidewalk(edge_pts_xz, side=+1, width=2.2, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22)
scene.add_curb_ribbon(pts_xz, curb_h=0.12, width=0.18, skirt_depth=0.35, style="granite_de", guard_asphalt=True)
scene.add_crosswalk(p0_xz, p1_xz, width=3.2, style="zebra")  # or "cycle_red_bike"
scene.add_parking_bay(pts_xz, bays=5, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=4.8)
scene.add_bus_shelter(pos_xz, yaw=0.0, bays=2, style="de_glass_dark")
scene.add_hedge(pts_xz, height=1.15, width=0.8, style="privet_trimmed", seed=42)  # alphaMode=MASK leaf cards!
scene.add_lamp_row(pts_xz, spacing=24.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)
scene.add_stvo_sign(pos_xz, yaw=0.0, code="Z205", height=2.2)  # H, Z205, Z206, Z215, Z274-30, Z274-50, Z350
scene.add_tree(pos_xz, species="linden", scale=0.85, yaw_deg=35.0)  # native tree_*_lod1.glb (0 baked trees!)
# Kassel / German street furniture (from mapkit import furniture_de):
furniture_de.add_nvv_stop_pylon(scene, pos_xz, yaw=0.0)
furniture_de.add_german_park_bench(scene, pos_xz, yaw=0.0, length=1.8)
furniture_de.add_stvo_bollard(scene, pos_xz, yaw=0.0, style="drop_post")
furniture_de.add_hex_concrete_planter(scene, pos_xz, yaw=0.0, with_shrub=True)
furniture_de.add_deutsche_post_box(scene, pos_xz, yaw=0.0)
furniture_de.add_parking_meter_de(scene, pos_xz, yaw=0.0)
furniture_de.add_glass_recycling_bank(scene, pos_xz, yaw=0.0)
```

---

## 3. Ground-Truth JSON Schemas (In `<sdir>/refs/`)
- `lod2_3d_surfaces.json` (**EXACT 1:1 3D CityGML geometry — PREFERRED over rectangles!**) → `data["buildings"]`: list of `{id, cx, cz, height_m, ground_polys, walls: [{pts: [[wx,dy,wz],...], n, area_m2}], roofs: [{pts: [[wx,dy,wz],...], n, slope_deg}]}` preserving true L/U-shapes, courtyards, gables, hips, and mansards! Use `kbk.load_sector_lod2_3d(sector_id)` + `kbk.add_lod2_exact_building(scene, b3d, bbox, idx=i)`.
- `lod2_ground_truth.json` → `data["buildings"]`: list of `{id, center_world: [wx, wz], height_above_ground_m, ground_z_m, roof_z_m, footprint_area_m2, convex_hull_world: [[wx, wz], ...]}`
- `osm_ground_truth.json` → `data["buildings"]`: `{id, building, name, levels, height_m, roof_shape, roof_colour, roof_material, building_colour, building_material, shop, amenity, historic, religion, center_world: [wx, wz], polygon_world: [[wx, wz], ...], tags}`; plus `data["streets"]`, `data["tramways"]`, `data["transit_stops"]`, `data["crossings"]`, `data["shops"]`, `data["benches"]`.
- `street_refs_calibrated.json` / `sv_camera_truth.json` → GPS + compass-calibrated street-level photos (KartaView + Panoramax + verified landmarks; fake `toward_sector_center` headings and non-street noise purged!).
- `build/fsb_sector.json` → from `ksh.extract_fsb_sector_data(sector_id)`: `elevation`, `roads`, `junctions`, `buildings`, `signs`, `stops`, `rails`.

---

## 4. One-Line `kassel_builder_kit` Helper (RECOMMENDED — Guarantees 0 Mask Overlaps & 0 Road Hits!)
```python
import kassel_builder_kit as kbk

gt = kbk.load_sector_gt(sector_id)   # matched LoD2+OSM buildings, fsb, bbox, sector
# Partition gt["buildings"] into 2-5 spatial sub-blocks (e.g. NW/NE/SW/SE + Hero block),
# create a MapScene per sub-block, build custom hero landmarks via scene.mesh + MapScene,
# and add all remaining matched LoD2 buildings with 4-sided 3D windows/shopfronts/balconies:
for idx, bld in enumerate(sub_block_buildings):
    kbk.add_lod2_building(scene, bld, gt["bbox"], idx=idx)
# Export each sub-block GLB via scene.build_and_verify(glb_path, max_mib=3.45 or 2.20, raise_on_fail=False)
# Then register ALL sub-block GLBs + native tree_*_lod1.glb entries atomically with 0 mask overlaps:
kbk.register_sector_scenes(sector_id, [
    {"scene": sc, "id": eid, "name": ename, "glb": glb_path, "report": rep, "extra_masks": [...]},
], supersedes=gt["sector"]["existing_landmark_ids"])
```

## 5. Atomic Registration & Hard-Gate Checklist
Register all your sub-block GLBs (and any native tree instances from `report["tree_instances"]`) atomically:
```python
entries = [{
    "id": "ks001_citypoint_hero",
    "name": "KS-001 City-Point Kassel",
    "glb": "landmarks/ks001_citypoint_hero.glb",
    "x": round(anc_x, 3), "z": round(anc_z, 3), "y": round(anc_y, 3),
    "rotY": 0.0, "scale": 1.0, "radius": round(radius_m, 1),
    "sectorId": sector_id,
    "masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}, ...],  # STRICTLY inside sector bbox & disjoint!
}]
# Also convert native scene trees -> landmark entries (NO masks on trees!):
# {"id": f"ks001_tree_{i:03d}", "glb": f"landmarks/tree_{sp}_lod1.glb", "x": tx, "z": tz, "y": ty, "rotY": yaw, "scale": sc, "radius": 12.0, "sectorId": sector_id}
ksh.register_sector_entries(sector_id, entries, collision_boxes=coll_by_id, supersedes=sec["existing_landmark_ids"])
```

### Hard-Gate Audit Rules (`audit_kassel_sector.py` MUST EXIT 0)
- `size_mib <= 3.45` (Tier-1) / `<= 2.20` (Tier-2/3)
- `0` SOF2 progressive JPEGs, `0` WebP, `0` Draco, `0` Cyrillic
- `0` `FS_COLLIDER*` meshes, `0` `HedgeCore`/`core_rows`/`core_mat`, `0` baked 3D trees
- `road_hits == 0` (keep EVERY building/curb/prop/shelter strictly off `GM_ASPHALT`!), `max_levitation <= 0.05 m`, `wheel_sink <= 0.04 m`
- `mask_overlaps == 0` (clip every mask strictly inside `[xmin, xmax, zmin, zmax]` and disjoint across your sub-blocks!)
- `0` Baunatal Red-Zone overlap & sacred `theodor_heuss_allee_*` 6/6 untouched!

### Bespoke Landmark Rule (MANDATORY for sectors named after a landmark)
If your sector name or brief references a specific landmark (e.g. City-Point, Schloss, Löwenburg, Herkules, Orangerie, Messe, Bahnhof, Klinikum, Kongress Palais, churches, IKEA, Linde, Kraftwerk, documenta, Bauhaus, Alstom, etc.), you MUST model that landmark with custom geometry (`scene.mesh`, `add_quad_world`/`add_box_world`, custom facade bands, glazing, doors, awnings, roofs, skylights, signage). Calling `add_building_clean` / `add_generic_building` / a stock box for the named landmark is NOT acceptable and must be called out honestly in critique_log.md. Score honestly: a stock procedural box at the hero view cannot score above 7/10 even if geometry gates pass.

### Completion Rule & Tiered Budgets (Quality-First, Zero Diminishing-Returns Bleed)
- **Tiered cycle targets** (only graduate once independent visual QA confirms bespoke landmarks + clean street views + 0 errors/warnings):
  - **Tier 1 (Core landmarks & downtown)**: **12–15 cycles** — every named landmark must be bespoke and hold critique at street level.
  - **Tier 2 (Mid-city districts)**: **8–10 cycles** — all key intersections, street-ref facades, and transit hubs must match photos cleanly.
  - **Tier 3 (Outer suburbs / forests / map edges)**: **6–8 cycles** — stop once massing, street refs, and greenery look natural; do NOT burn cycles tweaking distant map-edge proxies or micro-props.
- **No micro-prop loops**: Once all named landmarks and visible `street_refs` facades match reality cleanly and all hard gates pass, STOP adding invisible micro-props (e.g., cabinet bezel screws, rock chamfers, 30-pixel far-edge slivers) and report **`READY_FOR_QA_GRADUATION`** to the coordinator (do NOT self-mark `completed` before Cycle 15 without coordinator visual sign-off).
- **Fresh-context discipline**: Keep your `STATE.json` and `ARCHITECTURE_NOTES.md` self-contained so a fresh worker can resume the next cycle cleanly without carrying multi-cycle image history.
- `--skip-build` / "0 diff" maintenance passes do NOT count as new improvement cycles; only use them for final verification.

