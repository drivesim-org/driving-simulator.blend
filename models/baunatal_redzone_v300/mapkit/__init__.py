#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mapkit -- Declarative High-Level 3D Map-Building Engine for DriveSim / Baunatal Red Zone v3.0.0.

Author city blocks and corridors as clean 100-300 line declarative recipes where
recurring failure modes (wavy curbs, levitating shelters, wheel sink, balconies
covering windows, origami cars, spiky foliage, duplicate lamps, overlapping masks,
baked 3D trees, progressive SOF2 JPEGs) are impossible by construction.

Public API:
    from mapkit import MapScene
    scene = MapScene(name, tiles, anchor_xz, radius=220.0)
    scene.add_curb_ribbon(...)
    scene.add_sidewalk(...)
    scene.add_roundabout(...)
    scene.add_parking_bay(...)
    scene.add_crosswalk(...)
    scene.add_median(...)
    bld = scene.add_building(...)
    bld.add_window_grid(...)
    bld.add_balcony_stack(...)
    bld.add_stairwell_bay(...)
    bld.add_shopfront(...)
    scene.add_bus_shelter(...)
    scene.add_hedge(...)
    scene.add_lamp_row(...)
    scene.add_stvo_sign(...)
    scene.add_parked_car(...)
    scene.add_tree(...)
    ok, report = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=...)
"""

from .core import MapScene, MaterialBank, MeshAccumulator, w2b, b2w
from .terrain_math import (
    smooth_road_edge_y,
    ground_prop_safely,
    footprint_min_ground_y,
    asphalt_clearance_guard,
    sample_asphalt_y,
    sample_ground_y,
    is_asphalt,
)
from .architecture import BuildingHandle
from .verify import verify_scene, render_qa_preview

# Attach declarative methods onto MapScene instance class
from .verify import attach_scene_methods
attach_scene_methods()


def _bind_build_and_verify(self, out_glb, max_mib=3.45, out_manifest_json=None, raise_on_fail=True):
    return verify_scene_export(self, out_glb, max_mib=max_mib, out_manifest_json=out_manifest_json, raise_on_fail=raise_on_fail)


def verify_scene_export(scene, out_glb, max_mib=3.45, out_manifest_json=None, raise_on_fail=True):
    ok, report = verify_scene(scene, out_glb, out_manifest_json=out_manifest_json, max_mib=max_mib)
    if raise_on_fail and not ok:
        raise RuntimeError(f"mapkit hard-gate verification failed for {scene.name}: {report['errors']}")
    return ok, report


MapScene.build_and_verify = verify_scene_export
MapScene.render_qa_preview = render_qa_preview

__all__ = [
    "MapScene",
    "MaterialBank",
    "MeshAccumulator",
    "BuildingHandle",
    "w2b",
    "b2w",
    "smooth_road_edge_y",
    "ground_prop_safely",
    "footprint_min_ground_y",
    "asphalt_clearance_guard",
    "sample_asphalt_y",
    "sample_ground_y",
    "is_asphalt",
    "verify_scene",
    "render_qa_preview",
]
