# mapkit -- Declarative 3D Map-Building Engine (Baunatal Red Zone v3.0.0)

`mapkit` is a clean, modular, LLM-native Python 3D map-building engine for DriveSim 3.0.0.
A city block or corridor is authored as a concise declarative recipe (100-300 lines) while
the engine guarantees by construction that recurring production defect classes cannot occur:

- Zero wavy curbs (arc-length Gaussian + Savitzky-Golay + curvature clamp on exact `GM_ASPHALT`)
- Zero levitating shelters/props (`ground_prop_safely` footprint minimum minus buried skirt)
- Zero wheel sink on parking bays (surface clamped strictly `<= +0.025 m` above live `.fsb`)
- Zero balconies covering windows (`add_balcony_stack` replaces the window slot with a full-height recessed French balcony door)
- Zero origami cars (multi-part lofted body shell, inset greenhouse, A/B/C pillars, recessed wheel arches, 3D tires + alloy rims)
- Zero spiky geometric hedges (multi-layer organic `alphaMode="MASK"` botanical leaf clusters)
- Zero duplicate streetlamps (global spatial dedup, `min_sep >= 11 m`)
- Zero baked 3D trees in GLBs (native `tree_*_lod1.glb` instances emitted via `tree_instances`)
- Strict DriveSim 3.0.0 asset compliance (`<= 3.45 MiB`, baseline SOF0 JPEG / PNG only, 0 WebP, 0 Draco, 0 Cyrillic, glass-only window night shader rules)

## Modules

| File | Responsibility |
|---|---|
| `__init__.py` | Public package exports and scene method binding |
| `core.py` | `MapScene`, `MaterialBank` (Poly Haven + baseline PIL generators), `MeshAccumulator`, registries |
| `terrain_math.py` | `smooth_road_edge_y`, `ground_prop_safely`, `asphalt_clearance_guard`, `nudge_points_off_asphalt` |
| `streets.py` | `add_curb_ribbon`, `add_sidewalk`, `add_roundabout`, `add_parking_bay`, `add_crosswalk`, `add_median` |
| `architecture.py` | `BuildingHandle` (`add_window_grid`, `add_balcony_stack`, `add_stairwell_bay`, `add_shopfront`) |
| `props.py` | `add_bus_shelter`, `add_hedge`, `add_lamp_row`, `add_stvo_sign`, `add_parked_car`, `add_tree` |
| `verify.py` | `build_and_verify` hard-gate compiler, manifest emitter, `render_qa_preview` |
| `demo_verify_mapkit.py` | ~130-line live Baunatal street corner recipe and end-to-end QA verification |

## Quick Usage

```python
from mapkit import MapScene

scene = MapScene("my_block", tiles=[(401, 399)], anchor_xz=(702.0, -26.0), radius=160.0)
scene.add_sidewalk(edge_pts_xz, side=-1, width=2.2, paver="concrete_block_de", sett_gutter=0.24)
scene.add_crosswalk((705.5, -25.8), (705.5, -30.2), width=2.2, style="cycle_red_bike")
bld = scene.add_building(footprint_xz, floors=3, floor_h=3.05, roof="gable", roof_mat="roof_clay_de")
bld.add_window_grid("S", floors=3, bays=4, style="raffstore_burgundy")
bld.add_balcony_stack("S", bay_indices=[2], floors=[1, 2], depth=1.25, flowers="lush")
bld.add_stairwell_bay("N", center_u=8.0, width=2.6, top="semicircular_arch", grid=(3, 9))
bld.add_shopfront("S", ground_h=3.45, sign_text="CAFE BAUNATAL")
scene.add_tree((736.0, -19.2), species="linden", scale=0.72)

ok, report = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_manifest_json)
```

Run via the RAM-safe Blender wrapper:

```bash
/home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
  --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/demo_verify_mapkit.py
```
