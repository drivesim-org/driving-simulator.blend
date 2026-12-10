# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Render 4 studio EEVEE 1280x720 visual QC PNGs into `renders/`:
  - renders/01_lineup_front.png        (all 7 humans front 3/4 + one holding open 3D umbrella)
  - renders/02_lineup_rear.png         (all 7 humans rear 3/4 showing backs/hoods/hair/heels)
  - renders/03_anatomy_and_closeup.png (bare sculpted European anatomy + macro head/clothing close-ups)
  - renders/04_umbrella_and_poses.png  (detailed 3D umbrella close-up + walking & sitting articulated poses)

Always invoke under `flock /tmp/blender_eevee.lock blender --background --python render_checks.py`.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import anatomy as A
import build_humans as BH
import build_umbrella as BU
import clothing as CL


def _aim_camera(cam, loc, tgt, lens=45.0):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()


def _pose_rig(rig, angles_deg):
    """Apply XYZ degree rotations to named joints in `rig`."""
    for joint_name, degs in angles_deg.items():
        if joint_name in rig:
            rig[joint_name].rotation_euler = Euler(
                (math.radians(degs[0]), math.radians(degs[1]), math.radians(degs[2])), "XYZ"
            )


def _render_to(filename):
    os.makedirs(A.RENDER_DIR, exist_ok=True)
    out_path = os.path.join(A.RENDER_DIR, filename)
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {out_path}")
    return out_path


def render_01_and_02_lineups(only=None):
    """Render 01_lineup_front.png and 02_lineup_rear.png with all 7 European humans cleanly framed."""
    need_01 = only is None or "01_lineup_front.png" in only
    need_02 = only is None or "02_lineup_rear.png" in only
    if not need_01 and not need_02:
        return

    A.reset_scene()
    x_positions = [-2.22, -1.48, -0.72, 0.06, 0.82, 1.52, 2.24]
    yaws = [-10.0, 6.0, -5.0, 8.0, -6.0, 7.0, -10.0]
    rigs = {}

    for idx, spec in enumerate(BH.ARCHETYPES):
        name = spec["name"]
        col = A.get_or_create_collection(f"Char_{name}")
        rig, _, prof, _ = BH.build_character(spec, col, prefix=f"L{idx}_")
        rig["Pelvis"].location.x = x_positions[idx]
        rig["Pelvis"].rotation_euler.z = math.radians(yaws[idx])
        rigs[name] = (rig, prof, col)

    # Mount the open 3D rain umbrella into human_female_coat's right hand (UmbrellaPivot)
    f_rig, _, f_col = rigs["human_female_coat"]
    _pose_rig(f_rig, {
        "UpperArm_R": (40.0, 5.0, 0.0),
        "Forearm_R":  (38.0, 0.0, 0.0),
        "Head":       (0.0, 0.0, 6.0),
    })
    u_root, _, _ = BU.build_umbrella_asset(f_col, parent=f_rig["UmbrellaPivot"],
                                           prefix="Lineup_", canopy_hex="#8E1F2E")
    u_root.rotation_euler = Euler((math.radians(-68.0), math.radians(-6.0), 0.0), "XYZ")

    cam, _ = A.setup_studio(cam_loc=(0.55, 7.35, 1.48), cam_tgt=(0.0, 0.0, 1.02),
                            lens=44.0, floor_size=26.0, exposure=-0.22)

    if need_01:
        _aim_camera(cam, (0.55, 7.35, 1.48), (0.0, 0.0, 1.02), lens=44.0)
        _render_to("01_lineup_front.png")

    if need_02:
        _aim_camera(cam, (-0.55, -7.35, 1.50), (0.0, 0.0, 1.00), lens=44.0)
        _render_to("02_lineup_rear.png")


def render_03_anatomy_and_closeup(only=None):
    """
    Render 03_anatomy_and_closeup.png:
      Right half: Bare sculpted European Adult Male (shaded + subtle wireframe overlay)
                  and Bare Adult Female anatomical base bodies (full head-to-foot view)
      Left half:  Macro portrait close-ups of human_male_jacket & human_female_coat
                  showing sculpted European facial anatomy and layered 3D clothing.
    """
    if only is not None and "03_anatomy_and_closeup.png" not in only:
        return

    A.reset_scene()

    # 1. Bare sculpted European Adult Male (back-right in camera view -> -X in Blender!)
    col_m = A.get_or_create_collection("Bare_Male")
    prof_m = A.get_body_profile("adult_male")
    mats_m = A.create_human_materials({
        "Skin": "#DDB399", "Hair": "#4C3424", "EyeIris": "#4B6F8C", "Lips": "#BC7A6E"
    })
    rig_m = A.create_rig_hierarchy(prof_m, col_m, prefix="BareM_")
    rig_m["Pelvis"].location = Vector((-1.10, -0.55, prof_m.pelvis_z))
    rig_m["Pelvis"].rotation_euler.z = math.radians(-16.0)
    anat_m = A.build_base_anatomy(prof_m, mats_m, col_m, rig_m, prefix="BareM_",
                                  include_bare_feet=True, high_res_body=True)

    # Subtle crisp quad wireframe overlay on Bare Male torso/head
    mat_wire = A.make_pbr_material("AnatomyWire_Mat", "#2E3540", roughness=0.45)
    for key in ("torso", "head"):
        src_obj = anat_m[key]
        wf_obj = src_obj.copy()
        wf_obj.data = src_obj.data.copy()
        wf_obj.name = f"WireOverlay_{key}"
        wf_obj.data.materials.clear()
        wf_obj.data.materials.append(mat_wire)
        mod = wf_obj.modifiers.new("Wire", "WIREFRAME")
        mod.thickness = 0.0010
        mod.offset = 0.0005
        mod.use_replace = True
        col_m.objects.link(wf_obj)

    # 2. Bare sculpted European Adult Female (back center-right -> -0.46 X)
    col_f = A.get_or_create_collection("Bare_Female")
    prof_f = A.get_body_profile("adult_female")
    rig_f = A.create_rig_hierarchy(prof_f, col_f, prefix="BareF_")
    rig_f["Pelvis"].location = Vector((-0.44, -0.50, prof_f.pelvis_z))
    rig_f["Pelvis"].rotation_euler.z = math.radians(15.0)
    A.build_base_anatomy(prof_f, mats_m, col_f, rig_f, prefix="BareF_",
                         include_bare_feet=True, high_res_body=True)

    # 3. Foreground close-up busts on the left half of frame (+X in Blender when camera is at +Y!)
    col_mj = A.get_or_create_collection("Closeup_MaleJacket")
    rig_mj, _, _, _ = BH.build_character(BH.ARCHETYPES[0], col_mj, prefix="CM_")
    rig_mj["Pelvis"].location = Vector((0.20, 1.35, rig_mj["Pelvis"].location.z - 0.56))
    rig_mj["Pelvis"].rotation_euler.z = math.radians(-14.0)

    col_fc = A.get_or_create_collection("Closeup_FemaleCoat")
    rig_fc, _, _, _ = BH.build_character(BH.ARCHETYPES[2], col_fc, prefix="CF_")
    rig_fc["Pelvis"].location = Vector((0.72, 1.35, rig_fc["Pelvis"].location.z - 0.45))
    rig_fc["Pelvis"].rotation_euler.z = math.radians(16.0)

    col_st = A.get_or_create_collection("00_Studio")
    bm_pl = bmesh.new()
    CL._add_beveled_box(bm_pl, (0.46, 1.35, 0.25), (1.18, 0.50, 0.50), bevel_w=0.01)
    pl_mat = A.make_pbr_material("StudioPlinth_Mat", "#383D46", roughness=0.48)
    A.finish_mesh_object("Studio_BustPlinth", bm_pl, pl_mat, col_st, smooth=False)

    cam, _ = A.setup_studio(cam_loc=(-0.05, 4.15, 1.10), cam_tgt=(-0.06, 0.20, 0.96),
                            lens=44.0, floor_size=20.0, exposure=-0.20)
    _aim_camera(cam, (-0.05, 4.15, 1.10), (-0.06, 0.20, 0.96), lens=44.0)
    _render_to("03_anatomy_and_closeup.png")


def render_04_umbrella_and_poses(only=None):
    """
    Render 04_umbrella_and_poses.png:
      Right (Blender -X): Detailed standalone 3D rain umbrella tilted to reveal canopy dome,
                          8 steel ribs/stretchers, runner collar & ergonomic wooden J-handle
      Center-right:       human_male_casual in active walking stride pose
      Center-left:        human_worker_hivis walking while holding the open 3D umbrella
      Left (Blender +X):  human_male_jacket seated cleanly on a minimalist bench (82 deg hip/knee)
    """
    if only is not None and "04_umbrella_and_poses.png" not in only:
        return

    A.reset_scene()

    # 1. Standalone 3D Rain Umbrella showcase (angled cleanly showing burgundy dome, steel ribs & walnut J-handle!)
    col_u = A.get_or_create_collection("Umbrella_Hero")
    u_root, _, _ = BU.build_umbrella_asset(col_u, prefix="Hero_", canopy_hex="#8E1F2E")
    u_root.location = Vector((-1.42, 0.45, 0.42))
    u_root.rotation_euler = Euler((math.radians(+34.0), math.radians(-22.0), math.radians(18.0)), "XYZ")

    # 2. Walking stride pose: human_male_casual
    col_w1 = A.get_or_create_collection("Pose_Walk_Casual")
    rig_w1, _, prof_w1, _ = BH.build_character(BH.ARCHETYPES[1], col_w1, prefix="W1_")
    rig_w1["Pelvis"].location = Vector((-0.46, 0.0, prof_w1.pelvis_z - 0.032))
    rig_w1["Pelvis"].rotation_euler.z = math.radians(-34.0)
    _pose_rig(rig_w1, {
        "Torso":      (-5.0, 2.0, -6.0),
        "Head":       (4.0, 0.0, 12.0),
        "Thigh_R":    (+28.0, 0.0, 0.0),
        "Shin_R":     (-12.0, 0.0, 0.0),
        "Foot_R":     (-10.0, 0.0, 0.0),
        "Thigh_L":    (-24.0, 0.0, 0.0),
        "Shin_L":     (-34.0, 0.0, 0.0),
        "Foot_L":     (+18.0, 0.0, 0.0),
        "UpperArm_R": (-22.0, 3.0, 0.0),
        "Forearm_R":  (+16.0, 0.0, 0.0),
        "UpperArm_L": (+26.0, -3.0, 0.0),
        "Forearm_L":  (+24.0, 0.0, 0.0),
    })

    # 3. Walking + Umbrella pose: human_worker_hivis
    col_w2 = A.get_or_create_collection("Pose_Walk_WorkerUmbrella")
    rig_w2, _, prof_w2, _ = BH.build_character(BH.ARCHETYPES[6], col_w2, prefix="W2_")
    rig_w2["Pelvis"].location = Vector((0.46, -0.05, prof_w2.pelvis_z - 0.028))
    rig_w2["Pelvis"].rotation_euler.z = math.radians(-18.0)
    _pose_rig(rig_w2, {
        "Torso":      (-4.0, -2.0, 5.0),
        "Head":       (3.0, 0.0, -6.0),
        "Thigh_R":    (-20.0, 0.0, 0.0),
        "Shin_R":     (-28.0, 0.0, 0.0),
        "Thigh_L":    (+24.0, 0.0, 0.0),
        "Shin_L":     (-10.0, 0.0, 0.0),
        "UpperArm_R": (+42.0, 5.0, 0.0),
        "Forearm_R":  (+38.0, 0.0, 0.0),
        "UpperArm_L": (-18.0, -3.0, 0.0),
        "Forearm_L":  (+14.0, 0.0, 0.0),
    })
    u_w2, _, _ = BU.build_umbrella_asset(col_w2, parent=rig_w2["UmbrellaPivot"],
                                         prefix="WorkerUmb_", canopy_hex="#234872")
    u_w2.rotation_euler = Euler((math.radians(-70.0), math.radians(-5.0), 0.0), "XYZ")

    # 4. Sitting pose: human_male_jacket seated cleanly on minimalist studio bench
    col_s = A.get_or_create_collection("Pose_Sit_Jacket")
    rig_s, _, _, _ = BH.build_character(BH.ARCHETYPES[0], col_s, prefix="Sit_")
    rig_s["Pelvis"].location = Vector((1.44, 0.0, 0.555))
    rig_s["Pelvis"].rotation_euler.z = math.radians(30.0)
    _pose_rig(rig_s, {
        "Torso":      (+4.0, 0.0, 0.0),
        "Head":       (-4.0, 0.0, -14.0),
        "Thigh_R":    (+82.0, -3.0, 0.0),
        "Shin_R":     (-82.0, 0.0, 0.0),
        "Thigh_L":    (+82.0, +3.0, 0.0),
        "Shin_L":     (-82.0, 0.0, 0.0),
        "UpperArm_R": (+28.0, -4.0, 0.0),
        "Forearm_R":  (+52.0, 0.0, 0.0),
        "UpperArm_L": (+28.0, +4.0, 0.0),
        "Forearm_L":  (+52.0, 0.0, 0.0),
    })

    col_st = A.get_or_create_collection("00_Studio")
    bm_bn = bmesh.new()
    CL._add_beveled_box(bm_bn, (0.0, 0.06, 0.445), (0.66, 0.46, 0.045), bevel_w=0.008)
    CL._add_beveled_box(bm_bn, (-0.26, 0.06, 0.215), (0.055, 0.40, 0.43), bevel_w=0.005)
    CL._add_beveled_box(bm_bn, (+0.26, 0.06, 0.215), (0.055, 0.40, 0.43), bevel_w=0.005)
    bn_mat = A.make_pbr_material("StudioBench_Mat", "#5D4B3C", roughness=0.52)
    bn_obj = A.finish_mesh_object("Studio_Bench", bm_bn, bn_mat, col_st, smooth=False)
    bn_obj.location = Vector((1.44, 0.0, 0.0))
    bn_obj.rotation_euler.z = math.radians(30.0)

    cam, _ = A.setup_studio(cam_loc=(0.02, 5.55, 1.32), cam_tgt=(0.00, 0.05, 0.96),
                            lens=44.0, floor_size=24.0, exposure=-0.22)
    _aim_camera(cam, (0.02, 5.55, 1.32), (0.00, 0.05, 0.96), lens=44.0)
    _render_to("04_umbrella_and_poses.png")


def main():
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))

    render_01_and_02_lineups(only=only)
    render_03_anatomy_and_closeup(only=only)
    render_04_umbrella_and_poses(only=only)


if __name__ == "__main__":
    main()
