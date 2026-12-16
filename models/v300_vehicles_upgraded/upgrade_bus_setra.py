#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
High-detail PBR upgrade script for DriveSim v3.0.0 `bus_setra`
(Setra S315NF 1996 MultiClass 300 2-Door Regional Low-Entry Bus).

Imports the live baseline GLB (preserving 100% of Setra cockpit, Setra-K
steering wheel, column stalks, outward-swinging Door1/Door2, wheelchair ramp,
side service hatches, engine internals & wheel hubs), upgrades textures/shaders
in-place to NVV Regionalbus Nordhessen (`500 Kassel Hauptbahnhof`) & `KS NV 315`,
sculpts recessed dual crystal H4 headlamps & flush faceted amber turn bars,
contoured Setra bumper with crystal fog lamps & washer footsteps, sweeping aero
Setra wing mirrors, articulated pantograph wipers, roof AC cooling louvers &
condenser fans, rubber door finger-guard seals, Nothahn boxes, wheel-arch trim,
10-lug hub nut rings, contoured 3-tier Setra rear taillights & 3D engine louvers,
and full-length regional overhead luggage racks + NVV next-stop LED display.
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
    purge_unused_materials_and_images,
    resize_images,
    strip_textures,
    total_triangles,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_GLB = os.path.join(BASE_DIR, "backups", "bus_setra_lod0.glb")

# Exact Setra S315NF coordinates from specs.py (Blender Z-up: +Y forward, +X right)
HALF_W = 1.250
Y_FRONT = 6.000
Y_REAR = -6.000
Y_FA = 3.350
Y_RA = -2.730
WR = 0.520
Z_FLOOR = 0.340

BUS_PIVOT_PREFIXES = (
    "door1_", "door2_", "drivercab_", "front_hood", "rear_enginelid",
    "sidehatch_", "wheel_", "steering", "stalk_", "setra_s315_",
    "engine_om457", "headlight_", "navscreen",
)

BUS_LOD1_STRIP = (
    "seat", "stanchion", "pole", "stopbtn", "grabrail", "validator",
    "nextstop", "luggage", "servicepod", "ceiling_led", "setra_s315_cockpit",
    "engine_om457", "crank", "caliper", "rotor", "bus_upg_int_",
)


def is_bus_pivot(obj):
    if obj is None:
        return False
    if obj.type == "EMPTY":
        return True
    lo = obj.name.lower()
    return any(lo.startswith(p) for p in BUS_PIVOT_PREFIXES)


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


def polish_existing_setra_materials():
    """Upgrade existing Setra S315NF materials in-place: NVV Regional matrices, KS NV 315 plate & clearcoat."""
    swap_mat_image("matrix_front", "setra_matrix_front.png", emit_strength=1.35, roughness=0.14)
    swap_mat_image("matrix_side", "setra_matrix_side.png", emit_strength=1.25, roughness=0.14)
    swap_mat_image("matrix_rear", "setra_matrix_rear.png", emit_strength=1.25, roughness=0.14)
    swap_mat_image("license_plate", "plate_ks_nv_315_albedo.png", roughness=0.26, coat=0.35, bump_filename="plate_ks_nv_315_bump.png", bump_strength=0.22)
    swap_mat_image("paint_setra_white", None, roughness=0.20, coat=0.78)
    swap_mat_image("livery_regional_emerald", None, roughness=0.22, coat=0.72)
    swap_mat_image("livery_regional_blue", None, roughness=0.22, coat=0.72)
    swap_mat_image("livery_regional_azure", None, roughness=0.22, coat=0.72)
    swap_mat_image("bumper_setra_grey", None, roughness=0.36, coat=0.35)
    swap_mat_image("grille_setra_charcoal", None, roughness=0.38, coat=0.25)
    swap_mat_image("trim_black_matte", None, roughness=0.46, coat=0.14)
    swap_mat_image("tire_rubber", "tire_van_albedo.png", roughness=0.82, bump_filename="tire_van_tread_bump.png", bump_strength=0.32)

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


def upgrade_bus_setra():
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=SRC_GLB)
    polish_existing_setra_materials()

    # Materials for new sculpted Setra S315NF upgrade details
    m_black = make_pbr_mat("SetraUpg_SatinBlack", (0.032, 0.035, 0.040), metallic=0.04, roughness=0.44, coat=0.18)
    m_rubber = make_pbr_mat("SetraUpg_RubberSeal", (0.025, 0.027, 0.030), metallic=0.0, roughness=0.78)
    m_chrome = make_pbr_mat("SetraUpg_Chrome", (0.92, 0.94, 0.96), metallic=0.98, roughness=0.07)
    m_alu = make_pbr_mat("SetraUpg_BrushedAlu", (0.72, 0.75, 0.78), metallic=0.86, roughness=0.26)
    m_steel = make_pbr_mat("SetraUpg_DarkSteel", (0.14, 0.15, 0.17), metallic=0.78, roughness=0.38)
    m_white = make_pbr_mat("SetraUpg_White", (0.93, 0.94, 0.95), metallic=0.10, roughness=0.20, coat=0.78)
    m_teal = make_pbr_mat("SetraUpg_NVVTeal", (0.06, 0.46, 0.48), metallic=0.18, roughness=0.24, coat=0.68)
    m_red_btn = make_pbr_mat("SetraUpg_StopRed", (0.82, 0.06, 0.05), metallic=0.08, roughness=0.26, coat=0.4)
    m_green_btn = make_pbr_mat("SetraUpg_DoorGreen", (0.10, 0.68, 0.24), metallic=0.06, roughness=0.24, emission=(0.14, 0.85, 0.30), emission_strength=0.6)
    m_mirror = make_pbr_mat("SetraUpg_MirrorGlass", (0.88, 0.91, 0.94), metallic=0.98, roughness=0.03)
    m_proj_glass = make_pbr_mat("SetraUpg_CrystalLamp", (0.90, 0.95, 1.00), metallic=0.12, roughness=0.04, coat=0.95, emission=(0.96, 0.97, 1.00), emission_strength=0.92)
    m_amber_lens = make_pbr_mat("SetraUpg_AmberFaceted", (0.94, 0.45, 0.03), metallic=0.05, roughness=0.13, coat=0.88, bump_tex="taillight_prism_bump.png", bump_strength=0.26, bump_distance=0.004, emission=(0.98, 0.48, 0.04), emission_strength=0.62)
    m_red_lens = make_pbr_mat("SetraUpg_TailRed", (0.76, 0.04, 0.03), metallic=0.05, roughness=0.14, coat=0.85, bump_tex="taillight_prism_bump.png", bump_strength=0.24, bump_distance=0.004, emission=(0.88, 0.05, 0.03), emission_strength=0.55)
    m_rev_lens = make_pbr_mat("SetraUpg_TailRev", (0.92, 0.94, 0.96), metallic=0.06, roughness=0.12, coat=0.85, bump_tex="taillight_prism_bump.png", bump_strength=0.20, bump_distance=0.003)
    m_led_strip = make_pbr_mat("SetraUpg_SalonLED", (0.98, 0.96, 0.90), roughness=0.12, emission=(1.0, 0.97, 0.90), emission_strength=1.30)
    m_ac_louver = make_pbr_mat("SetraUpg_ACLouver", (0.20, 0.21, 0.23), metallic=0.35, roughness=0.44, albedo_tex="bus_ac_louver_albedo.png", bump_tex="bus_ac_louver_bump.png", bump_strength=0.36, bump_distance=0.006, tex_scale=(3.0, 1.0))
    m_nothahn = make_pbr_mat("SetraUpg_Nothahn", (0.85, 0.12, 0.10), roughness=0.28, coat=0.3, albedo_tex="bus_nothahn_decal.png")
    m_nextstop = make_pbr_mat("SetraUpg_NextStopTFT", (0.08, 0.18, 0.20), roughness=0.15, albedo_tex="setra_nextstop_tft.png", emit_from_albedo=True, emission_strength=0.95)
    m_hl_optics = make_pbr_mat("SetraUpg_SetraOptics", (0.9, 0.92, 0.95), metallic=0.30, roughness=0.12, coat=0.9, albedo_tex="citaro_headlight_optics.png", bump_tex="headlight_flute_bump.png", bump_strength=0.14, bump_distance=0.002, emit_from_albedo=True, emission_strength=0.35)

    # 1. SCULPTED 1996 SETRA MULTICLASS HEADLAMP CLUSTERS, FLUSH AMBER TURN BARS & FRONT BUMPER!
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # Deep gloss-black optical bezel + gleaming dual crystal H4 reflector bowls & chrome rings!
        add_box(f"BusUpg_SetraHL_Bezel_{st}", (sx * 0.955, 5.956, 0.652), (0.435, 0.048, 0.165), m_black, bevel=0.014, segs=3)
        add_decal_quad(f"BusUpg_SetraHL_Optics_{st}", (sx * 0.955, 5.982, 0.652), 0.395, 0.135, (0, 1, 0), m_hl_optics)
        for px in (0.865, 1.028):
            add_cyl(f"BusUpg_SetraHL_Ring_{st}_{int(px*100)}", (sx * px, 5.978, 0.652), 0.058, 0.025, m_chrome, segs=22, axis="Y", bevel=0.005)
            add_cyl(f"BusUpg_SetraHL_Bulb_{st}_{int(px*100)}", (sx * px, 5.984, 0.652), 0.040, 0.020, m_proj_glass, segs=18, axis="Y", bevel=0.009)
        # Signature Setra MultiClass wrap-around beveled amber indicator bar above headlights!
        add_box(f"BusUpg_SetraTurnBar_{st}", (sx * 0.960, 5.966, 0.768), (0.438, 0.056, 0.068), m_amber_lens, bevel=0.014, segs=3)
        # Sculpted recessed crystal rectangular fog lamps inside Setra bumper (replacing flat gray rectangles!)
        add_box(f"BusUpg_SetraFogBezel_{st}", (sx * 0.915, 5.982, 0.422), (0.195, 0.042, 0.098), m_black, bevel=0.012, segs=2)
        add_box(f"BusUpg_SetraFogLens_{st}", (sx * 0.915, 6.002, 0.422), (0.162, 0.018, 0.070), m_proj_glass, bevel=0.006)
        # Recessed windshield-cleaning foot steps (Trittmulden) in Setra front bumper!
        add_box(f"BusUpg_SetraFootStep_{st}", (sx * 0.560, 5.984, 0.345), (0.210, 0.048, 0.072), m_black, bevel=0.010)
        add_box(f"BusUpg_SetraFootPad_{st}", (sx * 0.560, 5.995, 0.315), (0.185, 0.036, 0.016), m_alu, bevel=0.004)
        # Curved bumper rub-corner protectors
        add_box(f"BusUpg_SetraRubCorner_{st}", (sx * 1.225, 5.91, 0.415), (0.070, 0.21, 0.22), m_black, bevel=0.020, segs=3)

    # Lower bumper intake grille slats + chrome grille accent trim strip + chin lip
    add_box("BusUpg_SetraChromeTrim", (0.0, 5.978, 0.738), (1.42, 0.018, 0.018), m_chrome, bevel=0.004)
    add_box("BusUpg_SetraChinLip", (0.0, 5.982, 0.278), (2.42, 0.072, 0.028), m_rubber, bevel=0.008)

    # 2. ANTI-GLARE NVV MATRIX HOOD, CURVED BROW, ARTICULATED WIPERS & SCULPTED SETRA AERO MIRRORS!
    add_box("BusUpg_MatrixVisor", (0.0, 5.875, 2.705), (1.88, 0.125, 0.036), m_black, rot=(0.14, 0, 0), bevel=0.010)
    add_box("BusUpg_FrontRoofBrow", (0.0, 5.885, 2.775), (2.42, 0.24, 0.088), m_white, rot=(0.12, 0, 0), bevel=0.032, segs=3)
    # Articulated pantograph wiper linkages & blades
    for wx, side_w in ((-0.52, -1.0), (0.52, 1.0)):
        st = "R" if side_w > 0 else "L"
        add_cyl(f"BusUpg_WiperBoss_{st}", (wx, 5.962, 1.055), 0.028, 0.045, m_black, segs=14, axis="Y", bevel=0.006)
        add_tube_path(
            f"BusUpg_WiperArm1_{st}",
            [(wx, 5.980, 1.055), (wx - side_w * 0.26, 5.952, 1.40), (wx - side_w * 0.44, 5.930, 1.72)],
            0.011, m_black, segs=8,
        )
        add_tube_path(
            f"BusUpg_WiperArm2_{st}",
            [(wx + side_w * 0.04, 5.980, 1.055), (wx - side_w * 0.22, 5.952, 1.40), (wx - side_w * 0.40, 5.930, 1.72)],
            0.008, m_black, segs=8,
        )
        add_box(f"BusUpg_WiperBlade_{st}", (wx - side_w * 0.42, 5.936, 1.62), (0.022, 0.026, 0.80), m_rubber, rot=(0.06, 0, 0), bevel=0.004)

    # Sculpted Setra S315NF Aerodynamic Sweeping Heated Wing Mirrors (main + lower kerb wide-angle!)
    # Right sweeping front antenna-style Setra mirror arm + dual-glass aero pod
    add_tube_path(
        "BusUpg_MirrorArm_R",
        [(1.21, 5.84, 2.52), (1.44, 6.08, 2.52), (1.46, 6.24, 2.38), (1.46, 6.24, 2.02)],
        0.022, m_black, segs=12,
    )
    add_box("BusUpg_MirrorPod_R", (1.46, 6.24, 2.18), (0.11, 0.14, 0.46), m_white, bevel=0.032, segs=3)
    add_box("BusUpg_MirrorGlassMain_R", (1.46, 6.166, 2.24), (0.092, 0.012, 0.28), m_mirror)
    add_box("BusUpg_MirrorGlassSpot_R", (1.46, 6.166, 2.02), (0.092, 0.012, 0.10), m_mirror)
    # Left driver sweeping Setra aero mirror pod
    add_tube_path(
        "BusUpg_MirrorArm_L",
        [(-1.21, 5.84, 2.18), (-1.44, 5.98, 2.14), (-1.45, 5.98, 1.94)],
        0.020, m_black, segs=12,
    )
    add_box("BusUpg_MirrorPod_L", (-1.45, 5.98, 1.98), (0.11, 0.14, 0.42), m_white, bevel=0.032, segs=3)
    add_box("BusUpg_MirrorGlassMain_L", (-1.45, 5.906, 2.04), (0.092, 0.012, 0.26), m_mirror)
    add_box("BusUpg_MirrorGlassSpot_L", (-1.45, 5.906, 1.84), (0.092, 0.012, 0.095), m_mirror)

    # 3. ROOF AC POD COOLING LOUVERS, TWIN CONDENSER FANS, HATCHES & CLEARANCE MARKER LAMPS
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"BusUpg_AC_SideLouver_{st}", (sx * 0.920, -1.05, 2.995), (0.045, 2.68, 0.145), m_ac_louver, bevel=0.010, uv_scale=0.6)
        add_box(f"BusUpg_RoofMarkerF_{st}", (sx * 1.16, 5.88, 2.78), (0.095, 0.055, 0.045), m_amber_lens, bevel=0.010)
        add_box(f"BusUpg_RoofMarkerR_{st}", (sx * 1.16, -5.96, 2.78), (0.095, 0.055, 0.045), m_red_lens, bevel=0.010)
        add_box(f"BusUpg_RoofRail_{st}", (sx * 1.205, 0.0, 2.805), (0.045, 11.45, 0.036), m_black, bevel=0.008)
    for fy in (-1.75, -0.35):
        tag_f = "F" if fy > -1.0 else "R"
        add_cyl(f"BusUpg_AC_FanRing_{tag_f}", (0.0, fy, 3.095), 0.34, 0.042, m_black, segs=24, axis="Z", bevel=0.008)
        add_cyl(f"BusUpg_AC_FanHub_{tag_f}", (0.0, fy, 3.098), 0.075, 0.032, m_steel, segs=14, axis="Z")
        for b in range(6):
            ba = b * (math.pi / 3.0)
            add_box(f"BusUpg_AC_Blade_{tag_f}_{b}", (math.cos(ba) * 0.18, fy + math.sin(ba) * 0.18, 3.092), (0.24, 0.075, 0.012), m_steel, rot=(0.24, 0, ba))
    add_cyl("BusUpg_GPS_Dome", (0.0, 4.50, 2.905), 0.085, 0.055, m_black, segs=18, axis="Z", r2=0.062, bevel=0.016)

    # 4. DOOR1 & DOOR2: RUBBER FINGER-GUARD EDGE SEALS, BRUSHED-CHROME GRAB RAILS, NOTHAHN & GREEN BUTTONS!
    d1 = bpy.data.objects.get("Door1_Pivot")
    if d1:
        add_local_box("Door1_Pivot_FingerSeal", (0.016, -0.84, 0.0), (0.044, 0.050, 2.02), m_rubber, d1, bevel=0.012)
        add_local_box("Door1_Pivot_Handrail", (-0.065, -0.44, -0.18), (0.030, 0.62, 0.030), m_chrome, d1, bevel=0.008)
    d2f = bpy.data.objects.get("Door2_Front_Pivot")
    d2r = bpy.data.objects.get("Door2_Rear_Pivot")
    if d2f:
        add_local_box("Door2_Front_Pivot_FingerSeal", (0.016, -0.62, 0.0), (0.044, 0.052, 2.02), m_rubber, d2f, bevel=0.012)
        add_local_box("Door2_Front_Pivot_Handrail", (-0.065, -0.31, -0.18), (0.030, 0.48, 0.030), m_chrome, d2f, bevel=0.008)
    if d2r:
        add_local_box("Door2_Rear_Pivot_FingerSeal", (0.016, +0.62, 0.0), (0.044, 0.052, 2.02), m_rubber, d2r, bevel=0.012)
        add_local_box("Door2_Rear_Pivot_Handrail", (-0.065, +0.31, -0.18), (0.030, 0.48, 0.030), m_chrome, d2r, bevel=0.008)

    for dtag, yf, yr in (("D1", 5.400, 4.460), ("D2", 0.540, -0.820)):
        add_box(f"BusUpg_NothahnBox_{dtag}", (HALF_W + 0.006, yf + 0.14, 1.18), (0.028, 0.145, 0.088), m_black, bevel=0.006)
        add_decal_quad(f"BusUpg_NothahnFace_{dtag}", (HALF_W + 0.022, yf + 0.14, 1.18), 0.132, 0.072, (1, 0, 0), m_nothahn)
        add_cyl(f"BusUpg_DoorBtnRing_{dtag}", (HALF_W + 0.008, yr - 0.14, 1.12), 0.036, 0.022, m_chrome, segs=18, axis="X", bevel=0.004)
        add_cyl(f"BusUpg_DoorBtnCap_{dtag}", (HALF_W + 0.018, yr - 0.14, 1.12), 0.026, 0.016, m_green_btn, segs=16, axis="X", bevel=0.005)
        add_box(f"BusUpg_StepLED_{dtag}", (HALF_W - 0.04, 0.5 * (yf + yr), Z_FLOOR + 0.008), (0.04, abs(yf - yr) - 0.08, 0.012), m_led_strip)

    # 5. CURVED WHEEL-ARCH RUBBER TRIM, MUDFLAPS & 10-LUG CHROME HUB RINGS ON WHEELS!
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_curved_arch_flare(f"BusUpg_ArchTrim_F{st}", sx * (HALF_W - 0.008), Y_FA, WR, 0.578, 0.622, 0.026, sx, m_rubber, segs=26)
        add_curved_arch_flare(f"BusUpg_ArchTrim_R{st}", sx * (HALF_W - 0.008), Y_RA, WR, 0.578, 0.622, 0.026, sx, m_rubber, segs=26)
        add_box(f"BusUpg_Mudflap_F{st}", (sx * 1.035, Y_FA - 0.59, 0.25), (0.34, 0.020, 0.36), m_rubber, bevel=0.005)
        add_box(f"BusUpg_Mudflap_R{st}", (sx * 0.94, Y_RA - 0.60, 0.25), (0.58, 0.022, 0.36), m_rubber, bevel=0.005)

    for wname, x_face in (
        ("Wheel_FL_Spin", -0.152),
        ("Wheel_FR_Spin", +0.152),
        ("Wheel_RL_Spin", -0.268),
        ("Wheel_RR_Spin", +0.268),
    ):
        wp = bpy.data.objects.get(wname)
        if wp:
            bm_n = bmesh.new()
            for k in range(10):
                a = k * (2.0 * math.pi / 10.0)
                res = bmesh.ops.create_cone(bm_n, cap_ends=True, cap_tris=False, segments=6, radius1=0.015, radius2=0.015, depth=0.036)
                bmesh.ops.rotate(bm_n, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res["verts"])
                bmesh.ops.translate(bm_n, vec=Vector((x_face, math.cos(a) * 0.172, math.sin(a) * 0.172)), verts=res["verts"])
            me_n = bpy.data.meshes.new(f"{wname}_LugRing")
            bm_n.to_mesh(me_n)
            bm_n.free()
            me_n.materials.append(m_chrome)
            ob_n = bpy.data.objects.new(f"{wname}_LugRing", me_n)
            bpy.context.scene.collection.objects.link(ob_n)
            ob_n.parent = wp

    # 6. CONTOURED 3-TIER SETRA MULTICLASS REAR TAILLIGHTS, 3D ENGINE LOUVERS & EXHAUST
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        tx = sx * 1.02
        add_box(f"BusUpg_SetraRearBezel_{st}", (tx, Y_REAR + 0.010, 0.68), (0.395, 0.055, 0.225), m_black, bevel=0.016, segs=3)
        add_box(f"BusUpg_SetraRearRed_{st}",   (tx - sx * 0.075, Y_REAR - 0.018, 0.68), (0.205, 0.024, 0.175), m_red_lens, bevel=0.008)
        add_box(f"BusUpg_SetraRearAmber_{st}", (tx + sx * 0.115, Y_REAR - 0.018, 0.725), (0.125, 0.024, 0.088), m_amber_lens, bevel=0.008)
        add_box(f"BusUpg_SetraRearRev_{st}",   (tx + sx * 0.115, Y_REAR - 0.018, 0.635), (0.125, 0.024, 0.078), m_rev_lens, bevel=0.008)
        add_box(f"BusUpg_SetraRearRub_{st}",   (sx * 1.225, Y_REAR + 0.09, 0.415), (0.070, 0.21, 0.22), m_black, bevel=0.020, segs=3)
        # 3D sculpted rear side engine-bay louver grille slats (replacing flat stripes!)
        for k in range(6):
            add_box(f"BusUpg_RearEngineLouver_{st}_{k}", (sx * (HALF_W + 0.004), -4.28, 0.56 + k * 0.072), (0.016, 1.18, 0.020), m_black, rot=(0, sx * 0.28, 0))
    add_box("BusUpg_SetraRearSpoiler", (0.0, Y_REAR + 0.04, 2.84), (2.38, 0.16, 0.068), m_white, bevel=0.024, segs=3)
    add_cyl("BusUpg_SetraExhaust", (-0.82, Y_REAR + 0.14, 0.305), 0.050, 0.36, m_chrome, segs=16, axis="Y", bevel=0.006)

    # 7. REGIONAL INTERCITY SALON: FULL-LENGTH OVERHEAD LUGGAGE RACKS, READING PODS, STOP BUTTONS & NVV DISPLAY!
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # Full-length overhead regional passenger luggage rack (Gepaeckablage) with brushed alu handrail edge!
        add_box(f"Bus_Upg_Int_LuggageTray_{st}", (sx * 0.90, -0.40, 2.26), (0.56, 8.80, 0.055), m_white, bevel=0.016)
        add_box(f"Bus_Upg_Int_LuggageTrim_{st}", (sx * 0.63, -0.40, 2.30), (0.042, 8.80, 0.095), m_teal, bevel=0.010)
        add_cyl(f"Bus_Upg_Int_LuggageRail_{st}", (sx * 0.60, -0.40, 2.23), 0.016, 8.80, m_alu, segs=12, axis="Y")
        add_box(f"Bus_Upg_Int_CeilingLED_{st}", (sx * 0.58, -0.40, 2.29), (0.042, 8.50, 0.020), m_led_strip)
        # Individual overhead reading-lamp & air-nozzle passenger service pods along both racks!
        for k in range(8):
            py = -4.0 + k * 1.05
            add_box(f"Bus_Upg_Int_ServicePod_{st}_{k}", (sx * 0.94, py, 2.215), (0.18, 0.24, 0.036), m_black, bevel=0.008)
    # Double-sided hanging NVV Next-Stop Passenger LED Display behind front cab!
    add_box("Bus_Upg_Int_NextStopBox", (0.0, 3.80, 2.32), (0.76, 0.095, 0.26), m_black, bevel=0.016, segs=2)
    add_decal_quad("Bus_Upg_Int_NextStopFace", (0.0, 3.750, 2.32), 0.70, 0.215, (0, -1, 0), m_nextstop)
    for sx in (-0.28, 0.28):
        add_cyl(f"Bus_Upg_Int_NextStopHanger_{'R' if sx > 0 else 'L'}", (sx, 3.80, 2.54), 0.014, 0.26, m_steel, segs=10, axis="Z")
    # 8 Red STOP request buttons on vertical stanchions + Ticket Validator at Door 1!
    for idx, (bx, by) in enumerate([
        (-0.56, 3.20), (0.56, 3.20), (-0.56, 1.25), (0.56, 1.25),
        (-0.56, -0.95), (0.56, -0.95), (-0.56, -2.85), (0.56, -2.85),
    ]):
        add_box(f"Bus_Upg_Int_StopBtn_{idx}", (bx, by, 1.48), (0.044, 0.052, 0.105), m_red_btn, bevel=0.010)
    add_box("Bus_Upg_Int_Validator_D1", (0.64, 4.34, 1.30), (0.145, 0.165, 0.24), m_teal, bevel=0.018, segs=2)
    add_box("Bus_Upg_Int_ValSlot_D1", (0.64, 4.424, 1.34), (0.095, 0.018, 0.022), m_black)

    # Save master .blend & export progressive LOD0 / LOD1 / LOD2!
    purge_unused_materials_and_images()
    bpy.ops.file.pack_all()
    blend_path = os.path.join(BASE_DIR, "bus_setra_v300.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    raw_tris = total_triangles()
    print(f"[BLEND] bus_setra_v300.blend saved ({raw_tris} raw tris, {len(bpy.data.images)} packed imgs)")

    lod_specs = [
        (0, 76000, 1024, "JPEG", 85, False, False, True),
        (1, 18500,  512, "JPEG", 78, True,  False, True),
        (2,  4200,  128, "JPEG", 70, False, True,  False),
    ]
    stats = {"id": "bus_setra", "raw_tris": raw_tris, "lods": {}}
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
            upg_root = [o for o in bpy.data.objects if o.type == "MESH" and o.parent is None and not is_bus_pivot(o) and o.name.startswith(("BusUpg_", "Bus_Upg_"))]
            if len(upg_root) > 1:
                join_mesh_list(upg_root, target_name="Merged_BusUpg_Root")
        else:
            strip_textures(keep_base_only=False, strip_all=True)
            collapse_to_single_mesh()
        resize_images(img_max)
        apply_decimate(tri_cap)
        out_staged = os.path.join(BASE_DIR, f"bus_setra_lod{lod_idx}.glb")
        export_glb(out_staged, image_format=img_fmt, jpeg_quality=jpg_q, export_texcoords=keep_uv)
        tr = total_triangles()
        sz = os.path.getsize(out_staged)
        stats["lods"][str(lod_idx)] = {"file": os.path.basename(out_staged), "tris": tr, "bytes": sz}
        print(f"  [LOD{lod_idx}] bus_setra_lod{lod_idx}.glb   {tr:6d} tris | {sz // 1024:4d} KB")

    with open(os.path.join(BASE_DIR, "stats_bus_setra.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)


if __name__ == "__main__":
    upgrade_bus_setra()
