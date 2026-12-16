#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
High-detail PBR upgrade script for DriveSim v3.0.0 `bus_citaro`
(Mercedes-Benz Citaro O530 1998 Solo 3-Door Low-Floor City Bus).

Imports the live baseline GLB (preserving 100% of VDV cockpit, Mercedes steering
wheel, column stalks, 3 dual-wing doors, wheelchair ramp, engine internals &
wheel pivots), upgrades textures/shaders in-place, replaces boxy lamp chambers
with sculpted 1998 Hella dual-projector crystal optics, adds contoured bumper
details, roof Konvekta AC louvers/fans, articulated pantograph wipers, rubber
door finger-guard seals, Nothahn boxes, wheel-arch flares/mudflaps, 10-lug hub
rings, and rich KVG Kassel city-bus salon details (STOP buttons, seatback grab
rails, overhead HVAC light strips, next-stop TFT display & ticket validators).
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from common_pbr import (
    add_box,
    add_curved_arch_flare,
    add_cyl,
    add_decal_quad,
    add_round_lamp_disc,
    add_tube_path,
    apply_all_modifiers,
    apply_decimate,
    clear_scene,
    collapse_to_single_mesh,
    export_glb,
    join_mesh_list,
    load_image,
    make_pbr_mat,
    make_plate_mat,
    purge_unused_materials_and_images,
    resize_images,
    strip_textures,
    total_triangles,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_GLB = os.path.join(BASE_DIR, "backups", "bus_citaro_lod0.glb")
GAME_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"

# Exact Citaro O530 coordinates from specs.py (Blender Z-up: +Y forward, +X right)
HALF_W = 1.275
Y_FRONT = 5.975
Y_REAR = -5.975
Y_FA = 3.270
Y_RA = -2.575
WR = 0.480
Z_FLOOR = 0.340

BUS_PIVOT_PREFIXES = (
    "door1_", "door2_", "door3_", "front_hood", "front_mb_star", "rear_enginelid",
    "rear_mb_star", "left_serviceflap", "vdv_cabdoor", "wheel_", "steering",
    "stalk_", "citaro_vdv_", "engine_om906", "headlight_", "navscreen",
)

BUS_LOD1_STRIP = (
    "seat", "stanchion", "pole", "stopbtn", "grabrail", "validator",
    "nextstop", "wheelchair", "ceiling_duct", "ceiling_led", "vdv_cockpit",
    "citaro_vdv", "ibis", "engine_om906", "crank", "caliper", "rotor",
    "interiorsalon", "bus_upg_int_",
)


def is_bus_pivot(obj):
    if obj is None:
        return False
    if obj.type == "EMPTY":
        return True
    lo = obj.name.lower()
    if any(lo.startswith(p) for p in BUS_PIVOT_PREFIXES):
        return True
    return False


def swap_mat_image(mat_name, tex_filename, emit_strength=None, roughness=None, coat=None, bump_filename=None, bump_strength=0.22):
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    if tex_filename:
        img = load_image(tex_filename, non_color=False)
        tex_node = None
        for link in list(nt.links):
            if link.to_node == bsdf and link.to_socket.name == "Base Color" and link.from_node.type == "TEX_IMAGE":
                tex_node = link.from_node
                break
        if tex_node is None:
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
        tex_node.image = img
        if emit_strength is not None:
            for sock in ("Emission Color", "Emission"):
                if sock in bsdf.inputs:
                    nt.links.new(tex_node.outputs["Color"], bsdf.inputs[sock])
                    break
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emit_strength
    if roughness is not None:
        for link in list(nt.links):
            if link.to_node == bsdf and link.to_socket.name == "Roughness":
                nt.links.remove(link)
        bsdf.inputs["Roughness"].default_value = roughness
    if coat is not None and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if bump_filename:
        bimg = load_image(bump_filename, non_color=True)
        bn = nt.nodes.new("ShaderNodeTexImage")
        bn.image = bimg
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_strength
        bp.inputs["Distance"].default_value = 0.004
        nt.links.new(bn.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def polish_existing_citaro_materials():
    """Upgrade existing Citaro materials in-place: KVG LED matrices, KS KV 530 plate, clearcoat & glass."""
    swap_mat_image("matrix_front", "citaro_matrix_front.png", emit_strength=1.35, roughness=0.14)
    swap_mat_image("matrix_side", "citaro_matrix_side.png", emit_strength=1.25, roughness=0.14)
    swap_mat_image("matrix_rear", "citaro_matrix_rear.png", emit_strength=1.25, roughness=0.14)
    swap_mat_image("license_plate", "plate_ks_kv_530_albedo.png", roughness=0.26, coat=0.35, bump_filename="plate_ks_kv_530_bump.png", bump_strength=0.22)
    swap_mat_image("paint_polar_white", None, roughness=0.20, coat=0.78)
    swap_mat_image("livery_drivesim_blue", None, roughness=0.22, coat=0.72)
    swap_mat_image("livery_drivesim_cyan", None, roughness=0.22, coat=0.72)
    swap_mat_image("trim_black_matte", None, roughness=0.46, coat=0.14)
    swap_mat_image("tire_rubber", "tire_van_albedo.png", roughness=0.82, bump_filename="tire_van_tread_bump.png", bump_strength=0.32)

    # Make glass_headlight ultra-clear crystal lens so new recessed projectors shine crisply through
    gmat = bpy.data.materials.get("glass_headlight")
    if gmat and gmat.use_nodes:
        bsdf = next((n for n in gmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.94, 0.96, 0.99, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.05
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = 0.22
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.95


def add_local_box(name, local_center, size, mat, parent, rot=(0, 0, 0), bevel=0.0, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    if len(me.polygons):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(local_center)
    obj.rotation_euler = Euler(rot, "XYZ")
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(38.0)
    return obj


def upgrade_bus_citaro():
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=SRC_GLB)
    polish_existing_citaro_materials()

    # Materials for new sculpted upgrade geometry
    m_black = make_pbr_mat("Upg_SatinBlack", (0.032, 0.035, 0.040), metallic=0.04, roughness=0.44, coat=0.18)
    m_rubber = make_pbr_mat("Upg_RubberSeal", (0.025, 0.027, 0.030), metallic=0.0, roughness=0.78)
    m_chrome = make_pbr_mat("Upg_Chrome", (0.92, 0.94, 0.96), metallic=0.98, roughness=0.07)
    m_steel = make_pbr_mat("Upg_DarkSteel", (0.14, 0.15, 0.17), metallic=0.78, roughness=0.38)
    m_white = make_pbr_mat("Upg_PolarWhite", (0.93, 0.94, 0.95), metallic=0.10, roughness=0.20, coat=0.78)
    m_yellow = make_pbr_mat("Upg_TransitYellow", (0.92, 0.72, 0.04), metallic=0.10, roughness=0.28, coat=0.45)
    m_red_btn = make_pbr_mat("Upg_StopRed", (0.82, 0.06, 0.05), metallic=0.08, roughness=0.26, coat=0.4)
    m_orange_val = make_pbr_mat("Upg_ValidatorOrange", (0.88, 0.30, 0.04), metallic=0.12, roughness=0.30, coat=0.35)
    m_blue_pad = make_pbr_mat("Upg_WheelchairBlue", (0.08, 0.30, 0.62), metallic=0.0, roughness=0.72)
    m_proj_glass = make_pbr_mat("Upg_ProjectorLens", (0.88, 0.94, 1.00), metallic=0.12, roughness=0.04, coat=0.95, emission=(0.95, 0.96, 1.00), emission_strength=0.95)
    m_amber_lens = make_pbr_mat("Upg_AmberFluted", (0.92, 0.44, 0.03), metallic=0.05, roughness=0.14, coat=0.85, bump_tex="taillight_prism_bump.png", bump_strength=0.26, bump_distance=0.004, emission=(0.98, 0.48, 0.04), emission_strength=0.65)
    m_red_lens = make_pbr_mat("Upg_TailRed", (0.76, 0.04, 0.03), metallic=0.05, roughness=0.14, coat=0.85, bump_tex="taillight_prism_bump.png", bump_strength=0.24, bump_distance=0.004, emission=(0.88, 0.05, 0.03), emission_strength=0.55)
    m_rev_lens = make_pbr_mat("Upg_TailRev", (0.92, 0.94, 0.96), metallic=0.06, roughness=0.12, coat=0.85, bump_tex="taillight_prism_bump.png", bump_strength=0.20, bump_distance=0.003)
    m_led_strip = make_pbr_mat("Upg_SalonLED", (0.98, 0.96, 0.90), roughness=0.12, emission=(1.0, 0.97, 0.90), emission_strength=1.35)
    m_ac_louver = make_pbr_mat("Upg_ACLouver", (0.20, 0.21, 0.23), metallic=0.35, roughness=0.44, albedo_tex="bus_ac_louver_albedo.png", bump_tex="bus_ac_louver_bump.png", bump_strength=0.36, bump_distance=0.006, tex_scale=(3.0, 1.0))
    m_nothahn = make_pbr_mat("Upg_Nothahn", (0.85, 0.12, 0.10), roughness=0.28, coat=0.3, albedo_tex="bus_nothahn_decal.png")
    m_wc_sign = make_pbr_mat("Upg_WheelchairSign", (0.10, 0.35, 0.72), roughness=0.30, coat=0.3, albedo_tex="bus_wheelchair_sign.png")
    m_nextstop = make_pbr_mat("Upg_NextStopTFT", (0.1, 0.15, 0.22), roughness=0.15, albedo_tex="citaro_nextstop_tft.png", emit_from_albedo=True, emission_strength=0.95)
    m_hl_optics = make_pbr_mat("Upg_CitaroOptics", (0.9, 0.92, 0.95), metallic=0.30, roughness=0.12, coat=0.9, albedo_tex="citaro_headlight_optics.png", bump_tex="headlight_flute_bump.png", bump_strength=0.12, bump_distance=0.002, emit_from_albedo=True, emission_strength=0.35)

    # 1. REMOVE CRUDE BLOCKY OLD TURN CHAMBERS & REPLACE WITH SCULPTED 1998 HELLA CITARO HEADLAMP UNITS
    for nm in ("Headlight_TurnChamber_L", "Headlight_TurnChamber_R", "Headlight_TurnBulb_L", "Headlight_TurnBulb_R"):
        ob = bpy.data.objects.get(nm)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # Deep gloss-black Hella Citaro optical surround bezel + sculpted twin crystal projectors!
        add_box(f"BusUpg_HL_Bezel_{st}", (sx * 0.965, 5.932, 0.692), (0.495, 0.045, 0.188), m_black, bevel=0.014, segs=3)
        add_decal_quad(f"BusUpg_HL_OpticPlate_{st}", (sx * 0.915, 5.955, 0.692), 0.315, 0.152, (0, 1, 0), m_hl_optics)
        for px in (0.820, 0.975):
            add_cyl(f"BusUpg_HL_Ring_{st}_{int(px*100)}", (sx * px, 5.950, 0.692), 0.062, 0.028, m_chrome, segs=24, axis="Y", bevel=0.005)
            add_cyl(f"BusUpg_HL_ProjDome_{st}_{int(px*100)}", (sx * px, 5.956, 0.692), 0.044, 0.022, m_proj_glass, segs=20, axis="Y", bevel=0.010)
        # Flush sculpted fluted amber corner turn indicator wrapping smoothly to bus corner!
        add_box(f"BusUpg_TurnAmber_{st}", (sx * 1.148, 5.936, 0.692), (0.118, 0.056, 0.156), m_amber_lens, bevel=0.016, segs=3)
        # Recessed bumper corner fog lamp pod with chrome bezel + black housing!
        add_box(f"BusUpg_FogBezel_{st}", (sx * 0.955, 5.952, 0.388), (0.175, 0.042, 0.095), m_black, bevel=0.010)
        add_cyl(f"BusUpg_FogRing_{st}", (sx * 0.955, 5.968, 0.388), 0.038, 0.016, m_chrome, segs=20, axis="Y", bevel=0.004)
        add_round_lamp_disc(f"BusUpg_FogLens_{st}", (sx * 0.955, 5.977, 0.388), 0.032, (0, 1, 0), m_proj_glass, segs=20)
        # Sculpted rubber corner rub guards on 3-piece Citaro front bumper
        add_box(f"BusUpg_FrontRubCorner_{st}", (sx * 1.242, 5.88, 0.43), (0.075, 0.22, 0.22), m_black, bevel=0.022, segs=3)

    # Lower front bumper air-intake grille slats + recessed tow-eye caps + chin rubber lip
    add_box("BusUpg_FrontLowerGrille", (0.0, 5.960, 0.335), (1.12, 0.032, 0.088), m_black, bevel=0.008)
    for k in range(3):
        add_box(f"BusUpg_FrontLowerSlat_{k}", (0.0, 5.974, 0.312 + k * 0.024), (1.06, 0.016, 0.008), m_steel)
    add_box("BusUpg_FrontChinLip", (0.0, 5.952, 0.268), (2.46, 0.075, 0.028), m_rubber, bevel=0.008)

    # 2. CURVED CITARO ROOF BROW, ANTI-GLARE MATRIX HOOD & ARTICULATED PANTOGRAPH WIPERS
    add_box("BusUpg_MatrixVisor", (0.0, 5.822, 2.688), (1.92, 0.125, 0.036), m_black, rot=(0.14, 0, 0), bevel=0.010)
    add_box("BusUpg_FrontRoofBrow", (0.0, 5.835, 2.755), (2.46, 0.24, 0.088), m_white, rot=(0.12, 0, 0), bevel=0.032, segs=3)
    # Articulated twin pantograph wiper linkages & rubber blades (replacing thin flat sticks!)
    for wx, side_w in ((-0.54, -1.0), (0.54, 1.0)):
        st = "R" if side_w > 0 else "L"
        add_cyl(f"BusUpg_WiperBoss_{st}", (wx, 5.930, 1.215), 0.028, 0.045, m_black, segs=14, axis="Y", bevel=0.006)
        add_tube_path(
            f"BusUpg_WiperArm1_{st}",
            [(wx, 5.948, 1.215), (wx - side_w * 0.26, 5.915, 1.54), (wx - side_w * 0.44, 5.890, 1.84)],
            0.011, m_black, segs=8,
        )
        add_tube_path(
            f"BusUpg_WiperArm2_{st}",
            [(wx + side_w * 0.04, 5.948, 1.215), (wx - side_w * 0.22, 5.915, 1.54), (wx - side_w * 0.40, 5.890, 1.84)],
            0.008, m_black, segs=8,
        )
        add_box(f"BusUpg_WiperBlade_{st}", (wx - side_w * 0.42, 5.896, 1.72), (0.022, 0.026, 0.78), m_rubber, rot=(0.06, 0, 0), bevel=0.004)

    # 3. KONVEKTA ROOF AC UNIT LOUVERS, TWIN CONDENSER FANS, ANTENNAS & CLEARANCE MARKERS
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"BusUpg_AC_SideLouver_{st}", (sx * 0.945, 0.25, 2.975), (0.045, 2.75, 0.145), m_ac_louver, bevel=0.010, uv_scale=0.6)
        # Flush roof-corner front white/amber & rear red LED clearance marker pods!
        add_box(f"BusUpg_RoofMarkerF_{st}", (sx * 1.18, 5.83, 2.76), (0.095, 0.055, 0.045), m_amber_lens, bevel=0.010)
        add_box(f"BusUpg_RoofMarkerR_{st}", (sx * 1.18, -5.94, 2.76), (0.095, 0.055, 0.045), m_red_lens, bevel=0.010)
        # Continuous dark roof gutter side trim rails
        add_box(f"BusUpg_RoofRail_{st}", (sx * 1.225, 0.0, 2.785), (0.045, 11.45, 0.036), m_black, bevel=0.008)
    # Twin top circular AC condenser fan shrouds + 6 fan blades inside!
    for fy in (-0.45, 0.95):
        tag_f = "F" if fy > 0 else "R"
        add_cyl(f"BusUpg_AC_FanRing_{tag_f}", (0.0, fy, 3.078), 0.34, 0.042, m_black, segs=24, axis="Z", bevel=0.008)
        add_cyl(f"BusUpg_AC_FanHub_{tag_f}", (0.0, fy, 3.082), 0.075, 0.032, m_steel, segs=14, axis="Z")
        for b in range(6):
            ba = b * (math.pi / 3.0)
            add_box(f"BusUpg_AC_Blade_{tag_f}_{b}", (math.cos(ba) * 0.18, fy + math.sin(ba) * 0.18, 3.076), (0.24, 0.075, 0.012), m_steel, rot=(0.24, 0, ba))
    # RBL / GPS transit telemetry shark-fin dome & whip radio antenna on front roof
    add_cyl("BusUpg_GPS_Dome", (0.0, 4.42, 2.885), 0.085, 0.055, m_black, segs=18, axis="Z", r2=0.062, bevel=0.016)
    add_cyl("BusUpg_RadioWhip", (-0.52, 4.95, 3.12), 0.007, 0.56, m_black, segs=8, axis="Z", rot=(0.28, 0, 0))

    # 4. ALL 3 DUAL-WING DOORS: RUBBER FINGER-GUARD SEALS, YELLOW INTERIOR HANDRAILS, NOTHAHN & BUTTONS!
    door_specs = [
        ("Door1_Front_LeafF_Pivot", "Door1_Front_LeafR_Pivot", 5.320, 4.120, "D1"),
        ("Door2_Mid_LeafF_Pivot",   "Door2_Mid_LeafR_Pivot",   0.850, -0.350, "D2"),
        ("Door3_Rear_LeafF_Pivot",  "Door3_Rear_LeafR_Pivot", -3.450, -4.650, "D3"),
    ]
    for pf_name, pr_name, yf, yr, dtag in door_specs:
        pf = bpy.data.objects.get(pf_name)
        pr = bpy.data.objects.get(pr_name)
        # Attach finger-guard rubber meeting-edge seal & yellow curved interior handrail to each door leaf!
        if pf:
            add_local_box(f"{pf_name}_FingerSeal", (0.016, -0.555, 0.0), (0.044, 0.052, 1.96), m_rubber, pf, bevel=0.012)
            add_local_box(f"{pf_name}_Handrail", (-0.065, -0.28, -0.18), (0.032, 0.44, 0.032), m_yellow, pf, bevel=0.008)
        if pr:
            add_local_box(f"{pr_name}_FingerSeal", (0.016, +0.555, 0.0), (0.044, 0.052, 1.96), m_rubber, pr, bevel=0.012)
            add_local_box(f"{pr_name}_Handrail", (-0.065, +0.28, -0.18), (0.032, 0.44, 0.032), m_yellow, pr, bevel=0.008)
        # External Nothahn emergency door-release box & illuminated door request button beside portal!
        add_box(f"BusUpg_NothahnBox_{dtag}", (HALF_W + 0.006, yf + 0.14, 1.18), (0.028, 0.145, 0.088), m_black, bevel=0.006)
        add_decal_quad(f"BusUpg_NothahnFace_{dtag}", (HALF_W + 0.022, yf + 0.14, 1.18), 0.132, 0.072, (1, 0, 0), m_nothahn)
        add_cyl(f"BusUpg_DoorBtnRing_{dtag}", (HALF_W + 0.008, yr - 0.14, 1.12), 0.036, 0.022, m_chrome, segs=18, axis="X", bevel=0.004)
        add_cyl(f"BusUpg_DoorBtnCap_{dtag}", (HALF_W + 0.018, yr - 0.14, 1.12), 0.026, 0.016, m_blue_pad, segs=16, axis="X", bevel=0.005)
        # Glowing warm LED entry threshold strip at floor edge
        add_box(f"BusUpg_StepLED_{dtag}", (HALF_W - 0.04, 0.5 * (yf + yr), Z_FLOOR + 0.008), (0.04, 1.12, 0.012), m_led_strip)

    # 5. CURVED WHEEL-ARCH RUBBER MOLDINGS, MUDFLAPS & 10-LUG CHROME HUB RINGS ON WHEELS!
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_curved_arch_flare(f"BusUpg_ArchTrim_F{st}", sx * (HALF_W - 0.008), Y_FA, WR, 0.538, 0.582, 0.026, sx, m_rubber, segs=26)
        add_curved_arch_flare(f"BusUpg_ArchTrim_R{st}", sx * (HALF_W - 0.008), Y_RA, WR, 0.538, 0.582, 0.026, sx, m_rubber, segs=26)
        add_box(f"BusUpg_Mudflap_F{st}", (sx * 1.05, Y_FA - 0.55, 0.24), (0.32, 0.020, 0.34), m_rubber, bevel=0.005)
        add_box(f"BusUpg_Mudflap_R{st}", (sx * 0.96, Y_RA - 0.56, 0.24), (0.56, 0.022, 0.34), m_rubber, bevel=0.005)

    # Attach crisp 10-lug chrome lug-nut rings directly to existing Wheel_*_Spin pivots!
    for wname, side_s, x_face in (
        ("Wheel_FL_Spin", -1.0, -0.142),
        ("Wheel_FR_Spin", +1.0, +0.142),
        ("Wheel_RL_Spin", -1.0, -0.258),
        ("Wheel_RR_Spin", +1.0, +0.258),
    ):
        wp = bpy.data.objects.get(wname)
        if wp:
            bm_n = bmesh.new()
            for k in range(10):
                a = k * (2.0 * math.pi / 10.0)
                res = bmesh.ops.create_cone(bm_n, cap_ends=True, cap_tris=False, segments=6, radius1=0.015, radius2=0.015, depth=0.036)
                bmesh.ops.rotate(bm_n, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res["verts"])
                bmesh.ops.translate(bm_n, vec=Vector((x_face, math.cos(a) * 0.168, math.sin(a) * 0.168)), verts=res["verts"])
            me_n = bpy.data.meshes.new(f"{wname}_LugRing")
            bm_n.to_mesh(me_n)
            bm_n.free()
            me_n.materials.append(m_chrome)
            ob_n = bpy.data.objects.new(f"{wname}_LugRing", me_n)
            bpy.context.scene.collection.objects.link(ob_n)
            ob_n.parent = wp

    # 6. CONTOURED 4-CHAMBER CITARO O530 REAR TAILLIGHTS, ROOF SPOILER LIP & EXHAUST
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        tx = sx * 1.155
        add_box(f"BusUpg_RearLampBezel_{st}", (tx, Y_REAR + 0.005, 0.90), (0.165, 0.055, 0.565), m_black, bevel=0.018, segs=3)
        add_box(f"BusUpg_RearBrake_{st}", (tx, Y_REAR - 0.022, 1.08), (0.132, 0.024, 0.145), m_red_lens, bevel=0.008)
        add_box(f"BusUpg_RearTurn_{st}",  (tx, Y_REAR - 0.022, 0.92), (0.132, 0.024, 0.125), m_amber_lens, bevel=0.008)
        add_box(f"BusUpg_RearRev_{st}",   (tx, Y_REAR - 0.022, 0.78), (0.132, 0.024, 0.105), m_rev_lens if sx > 0 else m_red_lens, bevel=0.008)
        add_box(f"BusUpg_RearTail_{st}",  (tx, Y_REAR - 0.022, 0.66), (0.132, 0.024, 0.095), m_red_lens, bevel=0.008)
        add_box(f"BusUpg_RearRubCorner_{st}", (sx * 1.242, Y_REAR + 0.09, 0.43), (0.075, 0.22, 0.22), m_black, bevel=0.022, segs=3)
    add_box("BusUpg_RearRoofSpoiler", (0.0, Y_REAR + 0.04, 2.82), (2.42, 0.16, 0.068), m_white, bevel=0.024, segs=3)
    add_cyl("BusUpg_ExhaustTailpipe", (-0.84, Y_REAR + 0.14, 0.295), 0.048, 0.34, m_chrome, segs=16, axis="Y", bevel=0.006)

    # 7. UPGRADED KVG CITY-BUS SALON INTERIOR (STOP BUTTONS, NEXT-STOP TFT, VALIDATORS, LED STRIPS, WHEELCHAIR PAD!)
    # Dual continuous warm LED interior ceiling light coves + overhead HVAC air ducts
    for sx in (-0.82, 0.82):
        st = "R" if sx > 0 else "L"
        add_box(f"Bus_Upg_Int_CeilingDuct_{st}", (sx, -0.25, 2.54), (0.28, 9.60, 0.12), m_white, bevel=0.025)
        add_box(f"Bus_Upg_Int_CeilingLED_{st}", (sx * 0.82, -0.25, 2.48), (0.065, 9.20, 0.022), m_led_strip)
    # Double-sided hanging interior Next-Stop TFT Passenger Display (behind driver cab!)
    add_box("Bus_Upg_Int_NextStopBox", (0.0, 3.62, 2.26), (0.76, 0.095, 0.26), m_black, bevel=0.016, segs=2)
    add_decal_quad("Bus_Upg_Int_NextStopFace", (0.0, 3.570, 2.26), 0.70, 0.215, (0, -1, 0), m_nextstop)
    for sx in (-0.28, 0.28):
        add_cyl(f"Bus_Upg_Int_NextStopHanger_{'R' if sx > 0 else 'L'}", (sx, 3.62, 2.48), 0.014, 0.26, m_steel, segs=10, axis="Z")
    # 10 Red STOP request buttons mounted on vertical yellow transit stanchions!
    for idx, (bx, by) in enumerate([
        (-0.56, 3.40), (0.56, 3.40), (-0.56, 1.55), (0.56, 1.55),
        (-0.56, -0.45), (0.56, -0.45), (-0.56, -2.10), (0.56, -2.10),
        (-0.56, -3.55), (0.56, -3.55),
    ]):
        add_box(f"Bus_Upg_Int_StopBtn_{idx}", (bx, by, 1.46), (0.044, 0.052, 0.105), m_red_btn, bevel=0.010)
        add_box(f"Bus_Upg_Int_StopCap_{idx}", (bx + (0.024 if bx < 0 else -0.024), by, 1.47), (0.012, 0.032, 0.042), m_yellow, bevel=0.004)
    # 2 Red-orange KVG ticket validators (Entwerter) at Door 1 & Door 2!
    for vtag, (vx, vy) in (("D1", (0.66, 4.02)), ("D2", (0.66, -0.48))):
        add_box(f"Bus_Upg_Int_Validator_{vtag}", (vx, vy, 1.28), (0.145, 0.165, 0.24), m_orange_val, bevel=0.018, segs=2)
        add_box(f"Bus_Upg_Int_ValSlot_{vtag}", (vx, vy + 0.084, 1.32), (0.095, 0.018, 0.022), m_black)
    # Wheelchair / Stroller bay blue padded leaning backrest + accessibility placard opposite Door 2!
    add_box("Bus_Upg_Int_WheelchairPad", (-1.12, 0.25, 1.12), (0.11, 1.16, 0.42), m_blue_pad, bevel=0.030, segs=3)
    add_decal_quad("Bus_Upg_Int_WheelchairSign", (-1.062, 0.25, 1.56), 0.28, 0.28, (1, 0, 0), m_wc_sign)

    # Save master .blend & export progressive LOD0 / LOD1 / LOD2 directly to upgraded dir + docs/game_assets!
    purge_unused_materials_and_images()
    bpy.ops.file.pack_all()
    blend_path = os.path.join(BASE_DIR, "bus_citaro_v300.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    raw_tris = total_triangles()
    print(f"[BLEND] bus_citaro_v300.blend saved ({raw_tris} raw tris, {len(bpy.data.images)} packed imgs)")

    lod_specs = [
        (0, 76000, 1024, "JPEG", 85, False, False, True),
        (1, 18500,  512, "JPEG", 78, True,  False, True),
        (2,  4200,  128, "JPEG", 70, False, True,  False),
    ]
    stats = {"id": "bus_citaro", "raw_tris": raw_tris, "lods": {}}
    for lod_idx, tri_cap, img_max, img_fmt, jpg_q, keep_base_only, strip_all, keep_uv in lod_specs:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        apply_all_modifiers()
        if lod_idx >= 1:
            for obj in list(bpy.data.objects):
                if obj.type == "MESH" and any(p in obj.name.lower() for p in BUS_LOD1_STRIP):
                    bpy.data.objects.remove(obj, do_unlink=True)
        if lod_idx in (0, 1):
            if lod_idx == 1:
                strip_textures(keep_base_only=keep_base_only, strip_all=strip_all)
            # Join newly added non-pivot BusUpg_* root meshes cleanly so draw calls stay ultra-low!
            upg_root = [o for o in bpy.data.objects if o.type == "MESH" and o.parent is None and not is_bus_pivot(o) and o.name.startswith(("BusUpg_", "Bus_Upg_"))]
            if len(upg_root) > 1:
                join_mesh_list(upg_root, target_name="Merged_BusUpg_Root")
        else:
            strip_textures(keep_base_only=False, strip_all=True)
            collapse_to_single_mesh()
        resize_images(img_max)
        apply_decimate(tri_cap)
        out_staged = os.path.join(BASE_DIR, f"bus_citaro_lod{lod_idx}.glb")
        export_glb(out_staged, image_format=img_fmt, jpeg_quality=jpg_q, export_texcoords=keep_uv)
        tr = total_triangles()
        sz = os.path.getsize(out_staged)
        stats["lods"][str(lod_idx)] = {"file": os.path.basename(out_staged), "tris": tr, "bytes": sz}
        print(f"  [LOD{lod_idx}] bus_citaro_lod{lod_idx}.glb  {tr:6d} tris | {sz // 1024:4d} KB")

    with open(os.path.join(BASE_DIR, "stats_bus_citaro.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)


if __name__ == "__main__":
    upgrade_bus_citaro()
