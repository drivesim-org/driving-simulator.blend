#!/usr/bin/env python3
"""
Blender 5.3+ Hero 1:1 Builder for `kassel_rathaus_main.glb` (DriveSim 3.0.0):
  - Monumental 1909 Karl Roth Neo-Baroque Rathaus Kassel (Obere Koenigsstrasse 8)
  - Exact OSM U-shaped sandstone palace footprint (WAY 49937642) + rear wing (WAY 272258911)
  - Visible glazed main foyer interior (checkered stone floor, vaulted piers, ring lights)
  - 5 arched entrance portals (3 emerald-green double doors + glowing gilded filigree fanlights)
  - 3D Kasseler Stadtwappen (13 white clovers + silver diagonal bend on cobalt blue)
  - 6 colossal Ionic sandstone columns + 5 towering Buergersaal windows + 6 sculpted attic statues
  - Steep terracotta red-clay tile hipped roofs (faithful to real photos, zero invented cupola)
  - Monumental grosse Freitreppe (8 lower steps + 22 upper balustraded granite steps + handrails)
  - HERO SCULPTED 3D GILDED BRONZE RATHAUSLOEWEN (rampant mirrored lions gripping scrolled
    Baroque Preussischer Adler & Hessenloewe heraldic shields on chamfered sandstone pedestals)
  - Henschelbrunnen marble fountain, NE corner sculpture group & twin ceremonial flagpoles!
"""
import os
import sys
import math
import bpy
from mathutils import Vector, Matrix

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import rathaus_common as rc

Z_UP = rc.Z_UP
MeshBuilder = rc.MeshBuilder
TEX_DIR = rc.TEX_DIR

ANCHOR_X, ANCHOR_Z = rc.RATHAUS_ORIGIN  # (6337.73, -6659.29) exact center of central portal
YAW = rc.RATHAUS_YAW                    # +44.26 deg (+U = NE along facade, +V = NW toward Ehrenhof)
U_VEC = Vector((math.cos(YAW), math.sin(YAW), 0.0))
V_VEC = Vector((-math.sin(YAW), math.cos(YAW), 0.0))


def build_materials():
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("sand_ash", rc.make_pbr_mat(
        "KR_SandstoneAshlar",
        os.path.join(TEX_DIR, "kr_sandstone_ashlar.jpg"),
        os.path.join(TEX_DIR, "kr_sandstone_ashlar_nor.jpg"),
        normal_str=0.65, rough_val=0.84, spec=0.22,
    ))
    reg("sand_rust", rc.make_pbr_mat(
        "KR_SandstoneRustic",
        os.path.join(TEX_DIR, "kr_sandstone_rustic.jpg"),
        os.path.join(TEX_DIR, "kr_sandstone_rustic_nor.jpg"),
        normal_str=0.80, rough_val=0.88, spec=0.18,
    ))
    # True Linear RGB values for Blender Principled BSDF (sRGB^2.2 -> realistic sunlit tone, zero chalk washout!)
    reg("sand_trim", rc.make_solid_mat("KR_SandTrim", (0.35, 0.27, 0.18), roughness=0.82, spec=0.22))
    reg("sand_dark", rc.make_solid_mat("KR_SandDark", (0.20, 0.17, 0.13), roughness=0.86, spec=0.18))
    reg("roof_gravel", rc.make_solid_mat("KR_RoofGravel", (0.19, 0.19, 0.20), roughness=0.86, spec=0.18))
    reg("granite_step", rc.make_pbr_mat(
        "KR_FreitreppeStone",
        os.path.join(TEX_DIR, "kr_freitreppe_stone.jpg"),
        os.path.join(TEX_DIR, "kr_freitreppe_stone_nor.jpg"),
        normal_str=0.88, rough_val=0.85, spec=0.22,
    ))
    reg("roof_red", rc.make_pbr_mat(
        "KR_RoofTerracotta",
        os.path.join(TEX_DIR, "kr_roof_terracotta.jpg"),
        os.path.join(TEX_DIR, "kr_roof_terracotta_nor.jpg"),
        normal_str=0.75, rough_val=0.76, spec=0.24,
    ))
    reg("gold_lion", rc.make_solid_mat(
        "KR_GoldBronzeLion", (0.92, 0.64, 0.10), roughness=0.22, metallic=0.94, spec=0.82
    ))
    reg("gold_dark", rc.make_solid_mat(
        "KR_GoldBronzeShadow", (0.44, 0.27, 0.04), roughness=0.36, metallic=0.88, spec=0.60
    ))
    reg("emerald_door", rc.make_solid_mat("KR_EmeraldDoor", (0.012, 0.092, 0.076), roughness=0.44, spec=0.38))
    reg("iron_dark", rc.make_solid_mat("KR_IronDark", (0.032, 0.036, 0.040), roughness=0.40, metallic=0.76, spec=0.48))
    reg("copper_pat", rc.make_solid_mat("KR_CopperPatina", (0.05, 0.16, 0.13), roughness=0.52, metallic=0.55, spec=0.42))
    reg("white_mull", rc.make_solid_mat("KR_WhiteMullion", (0.76, 0.76, 0.74), roughness=0.48, spec=0.32))
    reg("glass_ext", rc.make_solid_mat("KR_GlassExt", (0.018, 0.038, 0.068), roughness=0.07, metallic=0.28, spec=0.92))
    reg("glass_warm", rc.make_solid_mat(
        "KR_GlassWarmLit", (0.14, 0.09, 0.04), roughness=0.12, metallic=0.22, spec=0.84,
        emission_rgb=(0.95, 0.66, 0.24), emission_str=0.24
    ))
    reg("foyer_floor", rc.make_pbr_mat(
        "KR_FoyerFloor", os.path.join(TEX_DIR, "kr_foyer_floor.jpg"), rough_val=0.42, spec=0.45
    ))
    reg("foyer_wall", rc.make_solid_mat("KR_FoyerWall", (0.68, 0.64, 0.58), roughness=0.78, spec=0.20))
    reg("foyer_glow", rc.make_solid_mat(
        "KR_FoyerGlow", (0.98, 0.88, 0.68), roughness=0.15, spec=0.40,
        emission_rgb=(1.0, 0.88, 0.64), emission_str=1.8
    ))
    reg("geranium_red", rc.make_solid_mat("KR_GeraniumRed", (0.46, 0.025, 0.045), roughness=0.78, spec=0.14))
    reg("foliage_grn", rc.make_solid_mat("KR_FoliageGrn", (0.038, 0.14, 0.038), roughness=0.84, spec=0.12))
    reg("marble_white", rc.make_solid_mat("KR_MarbleWhite", (0.46, 0.43, 0.38), roughness=0.64, spec=0.28))
    reg("water_dark", rc.make_solid_mat("KR_WaterDark", (0.015, 0.042, 0.055), roughness=0.06, metallic=0.18, spec=0.92))
    reg("rear_stone", rc.make_pbr_mat(
        "KR_RearModernStone", os.path.join(TEX_DIR, "kr_plaster_grey_cladding.jpg"),
        os.path.join(TEX_DIR, "kr_plaster_nor.jpg"), normal_str=0.40, rough_val=0.76, spec=0.24
    ))
    reg("pole_green", rc.make_solid_mat("KR_FlagpoleGreen", (0.025, 0.095, 0.082), roughness=0.40, metallic=0.56, spec=0.45))
    reg("heraldry", rc.make_pbr_mat(
        "KR_HeraldryAtlas", os.path.join(TEX_DIR, "rathaus_heraldry_atlas.png"),
        rough_val=0.38, spec=0.45
    ))
    reg("heraldry_lit", rc.make_pbr_mat(
        "KR_HeraldryLit", os.path.join(TEX_DIR, "rathaus_heraldry_atlas.png"),
        rough_val=0.26, spec=0.55, emission_str=0.45
    ))
    return mats, M


# ==============================================================================
# HERO SCULPTED 3D GILDED BRONZE RATHAUS LION ("Rathausloewe")
# Modeled 1:1 from ref 04, 05, 07, 08, 09, 10:
#   - Chamfered-corner paneled sandstone newel pedestal (~2.15 m tall)
#   - Chamfered gilded bronze base plinth with "VERSCHOENERUNGS-VEREIN" inscription
#   - Rampant/rearing muscular lion leaning forward onto an ornate tilted oval
#     Baroque heraldic cartouche shield (Left=Prussian Eagle, Right=Hessian Lion)
#   - Sweeping sculpted Baroque mane locks, roaring open mouth, curled S-tail!
# ==============================================================================
def add_hero_rathaus_lion(mb: MeshBuilder, base_pt: Vector, side_sign: float, M: dict):
    """
    side_sign = +1.0 for NE (left when facing Rathaus), -1.0 for SW (right when facing Rathaus).
    The lion faces INWARD toward the stairs (-side_sign * U_VEC) and slightly forward (+V_VEC),
    with its roaring head turned proudly outward/upward toward the plaza (+V_VEC)!
    """
    # 1. TALL CHAMFERED-CORNER PANELED SANDSTONE PEDESTAL (z = 0.0 -> 2.18 m above lower landing)
    # Build octagonal-chamfered profile with molded base, recessed side panels & overhanging cornice cap
    def add_chamfered_prism(z0, z1, hu, hv, ch, mat_id):
        pts_2d = [
            (-hu + ch, -hv), (hu - ch, -hv), (hu, -hv + ch), (hu, hv - ch),
            (hu - ch, hv), (-hu + ch, hv), (-hu, hv - ch), (-hu, -hv + ch),
        ]
        bot = [base_pt + U_VEC * x + V_VEC * y + Z_UP * z0 for x, y in pts_2d]
        top = [base_pt + U_VEC * x + V_VEC * y + Z_UP * z1 for x, y in pts_2d]
        n = len(pts_2d)
        for i in range(n):
            ni = (i + 1) % n
            el = (bot[ni] - bot[i]).length
            mb.add_quad(bot[i], bot[ni], top[ni], top[i],
                        [(0, 0), (el * 0.5, 0), (el * 0.5, (z1 - z0) * 0.5), (0, (z1 - z0) * 0.5)], mat_id)
        mb.add_poly(top, [(0.5 + x / (2 * hu), 0.5 + y / (2 * hv)) for x, y in pts_2d], mat_id)
        mb.add_poly(list(reversed(bot)), [(0.5, 0.5)] * n, mat_id)

    add_chamfered_prism(-0.45, 0.24, 0.86, 0.90, 0.16, M["sand_rust"])  # Heavy base plinth
    add_chamfered_prism(0.24, 0.42, 0.78, 0.82, 0.15, M["sand_trim"])   # Molded base torus step
    add_chamfered_prism(0.42, 1.88, 0.70, 0.74, 0.14, M["sand_ash"])    # Main shaft
    # Recessed decorative sandstone frames on all 4 cardinal pedestal faces
    for fdir in (V_VEC, -V_VEC, U_VEC, -U_VEC):
        rdir = Z_UP.cross(fdir).normalized()
        c_pan = base_pt + fdir * 0.72 + Z_UP * 1.15
        for dx in (-0.42, +0.42):
            mb.add_box(c_pan + rdir * dx, Vector((0.08, 0.08, 1.08)), YAW, M["sand_trim"], 1.5)
        for dz in (-0.52, +0.52):
            mb.add_box(c_pan + Z_UP * dz, Vector((0.92, 0.08, 0.08)) if abs(fdir.dot(V_VEC)) > 0.5 else Vector((0.08, 0.92, 0.08)),
                       YAW, M["sand_trim"], 1.5)
    add_chamfered_prism(1.88, 2.04, 0.76, 0.80, 0.15, M["sand_trim"])   # Neck molding
    add_chamfered_prism(2.04, 2.22, 0.88, 0.92, 0.18, M["sand_trim"])   # Projecting beveled cornice cap

    # 2. LOCAL LION SCULPTURE FRAME atop pedestal (z_base = 2.22 m)
    # Local +F = forward along lion body (pointing INWARD across stairs, angled 18 deg toward plaza!)
    # Local +S = side (outward toward plaza = +V_VEC roughly)
    # Local +Z = up
    # Verified from ref 04 (NE/left lion) & ref 07 (SW/right lion):
    #   NE lion (side=+1): hind legs on +U (outer/NE), shield on -U (inner/stair side), head looking +V (plaza)!
    #   SW lion (side=-1): hind legs on -U (outer/SW), shield on +U (inner/stair side), head looking +V (plaza)!
    inward = -side_sign * U_VEC
    fwd = (inward * 0.96 + V_VEC * 0.28).normalized()
    out_plaza = Z_UP.cross(fwd).normalized()
    if out_plaza.dot(V_VEC) < 0:
        out_plaza = -out_plaza
    # Right-handed basis for mirror symmetry: lat = +out_plaza (plaza side), -out_plaza (stair-back side)
    lat = out_plaza
    l_origin = base_pt + Z_UP * 2.22

    def lp(lf, ll, lz):
        # 1.15x monumental sculptural presence so gilded lions shine both at close-up & tram-stop distance!
        S = 1.15
        return l_origin + fwd * (lf * S) + lat * (ll * S) + Z_UP * (lz * S)

    # 2A. CHAMFERED GILDED BRONZE BASE PLINTH (height 0.18 m) + INSCRIPTION PLAQUE
    pl_yaw = math.atan2(fwd.y, fwd.x)
    mb.add_box(lp(0.0, 0.0, 0.09), Vector((1.24, 0.76, 0.18)), pl_yaw, M["gold_lion"], 1.0)
    mb.add_sign_panel(lp(-0.625, 0.0, 0.09), -fwd, 0.68, 0.15, rc.HERALDRY_UV["lion_plinth"],
                      M["heraldry"], M["gold_dark"], depth=0.02)
    mb.add_sign_panel(lp(0.0, 0.385, 0.09), lat, 0.88, 0.15, rc.HERALDRY_UV["lion_plinth"],
                      M["heraldry"], M["gold_dark"], depth=0.02)

    # 2B. MUSEUM-GRADE HYBRID SCULPTED GILDED BRONZE LION (EXACT MATCH TO REF step_164.png & 04/05/07/08!):
    #   Part 1: Lean, muscular metaball-fused feline torso + hind legs + sweeping S-tail (threshold=0.65 ->
    #           athletic tucked waist, proud Baroque chest, powerful haunches, zero blobby swelling!)
    #   Part 2: Crisp articulated muscular forelegs & clawed paws gripping the Baroque shield crest
    #   Part 3: Bold sculpted roaring feline head (brow, recessed eyes, protruding muzzle, open jaw, fangs, ears)
    #           framed by 34 crisp cascading sculpted Baroque mane curls (distinct S-wave bronze locks!)
    #   Part 4: Solid flared Baroque scroll pedestal + scrolled C-volute cartouche shield (Preussischer Adler / Hessenloewe)
    mball = bpy.data.metaballs.new(f"LionCore_{int(side_sign > 0)}")
    mball.resolution = 0.026
    mball.render_resolution = 0.026
    mball.threshold = 0.65
    mball_obj = bpy.data.objects.new(mball.name, mball)
    bpy.context.collection.objects.link(mball_obj)

    def add_ball(co, rad):
        el = mball.elements.new(type="BALL")
        el.co = Vector(co)
        # Calibrated for overlapping chains at threshold=0.65 so visual radius matches `rad` accurately!
        el.radius = rad * 1.18

    def add_chain(pts_r, step_frac=0.42):
        for i in range(len(pts_r) - 1):
            p0 = Vector(pts_r[i][:3])
            p1 = Vector(pts_r[i + 1][:3])
            r0, r1 = pts_r[i][3], pts_r[i + 1][3]
            dist = (p1 - p0).length
            r_avg = max(0.025, 0.5 * (r0 + r1))
            n_st = max(2, int(math.ceil(dist / (r_avg * step_frac))))
            for k in range(n_st + (1 if i == len(pts_r) - 2 else 0)):
                t = k / n_st
                add_ball(p0.lerp(p1, t), r0 + (r1 - r0) * t)

    # (1) Lean rearing feline spine: haunches -> athletic tucked waist -> deep ribcage -> proud chest -> neck
    add_chain([
        (-0.38, 0.00, 0.64, 0.165),   # Pelvis / rump
        (-0.33, 0.00, 0.78, 0.175),   # Upper haunches
        (-0.25, 0.00, 0.96, 0.125),   # Lean athletic tucked feline lumbar waist!
        (-0.15, 0.00, 1.16, 0.175),   # Expanding deep ribcage
        (-0.02, 0.00, 1.38, 0.220),   # Proud puffed Baroque chest
        (+0.01, 0.01, 1.52, 0.205),   # Shoulder girdle
        (-0.04, 0.04, 1.68, 0.170),   # Muscular arched neck
        (-0.05, 0.06, 1.82, 0.140),   # Upper neck into skull
    ], step_frac=0.45)
    for sg in (-1.0, 1.0):
        add_ball((0.02, sg * 0.12, 1.44), 0.145)   # Pectoral / shoulder roundness
        add_ball((-0.30, sg * 0.13, 0.74), 0.140)  # Muscular feline hip/thigh

    # (2) Muscular Hind Legs & Planted Clawed Lion Paws (solidly planted on bronze plinth at lz=0.19!)
    for leg_s in (-1.0, 1.0):
        f_off = 0.08 if leg_s > 0 else -0.07
        ly = leg_s * 0.18
        add_chain([
            (-0.30 + f_off * 0.4, ly * 0.92, 0.76, 0.125),  # Hip
            (-0.17 + f_off * 0.6, ly * 1.12, 0.56, 0.105),  # Muscular forward thigh / knee
            (-0.33 + f_off * 0.8, ly * 1.05, 0.37, 0.072),  # Swept-back feline hock
            (-0.25 + f_off * 0.9, ly * 1.05, 0.24, 0.065),  # Ankle
            (-0.11 + f_off * 1.0, ly * 1.05, 0.20, 0.078),  # Broad planted hind paw pad
        ], step_frac=0.42)
        for ti in (-1, 0, 1):
            add_ball((-0.03 + f_off * 1.0, ly * 1.05 + ti * 0.045, 0.195), 0.038)

    # (3) Sweeping S-Curved Tufted Baroque Tail curling cleanly up across the haunch!
    add_chain([
        (-0.44, 0.00, 0.64, 0.044),
        (-0.56, 0.11, 0.66, 0.038),
        (-0.62, 0.19, 0.82, 0.036),
        (-0.54, 0.21, 0.98, 0.036),
        (-0.39, 0.18, 1.02, 0.040),
        (-0.30, 0.14, 0.96, 0.065),  # Sculpted teardrop Baroque tail tuft!
        (-0.25, 0.11, 0.91, 0.034),
    ], step_frac=0.42)

    # Extract smooth organic feline body -> light smooth (2 iters) -> decimate to crisp ~1,600 tris -> merge into mb.bm!
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    raw_mesh = bpy.data.meshes.new_from_object(mball_obj.evaluated_get(deps))
    tmp_obj = bpy.data.objects.new(f"{mball.name}_TmpMesh", raw_mesh)
    bpy.context.collection.objects.link(tmp_obj)

    sm_mod = tmp_obj.modifiers.new("SmoothCore", "SMOOTH")
    sm_mod.factor = 0.38
    sm_mod.iterations = 2
    n_raw_tris = sum(max(1, len(p.vertices) - 2) for p in raw_mesh.polygons)
    if n_raw_tris > 1650:
        dec_mod = tmp_obj.modifiers.new("DecimateCore", "DECIMATE")
        dec_mod.decimate_type = "COLLAPSE"
        dec_mod.ratio = max(0.08, 1650.0 / float(n_raw_tris))
        dec_mod.use_collapse_triangulate = True

    bpy.context.view_layer.update()
    deps2 = bpy.context.evaluated_depsgraph_get()
    fin_mesh = bpy.data.meshes.new_from_object(tmp_obj.evaluated_get(deps2))

    # Preserve outward-facing winding when mirroring across the Freitreppe (det([fwd, lat, Z_UP]) < 0)!
    flip_winding = fwd.cross(lat).dot(Z_UP) < 0.0
    bm_v_map = [mb.bm.verts.new(lp(v.co.x, v.co.y, v.co.z)) for v in fin_mesh.vertices]
    n_added_f = 0
    for poly in fin_mesh.polygons:
        fverts = [bm_v_map[vi] for vi in poly.vertices]
        p_idxs = list(poly.vertices)
        if flip_winding:
            fverts.reverse()
            p_idxs.reverse()
        try:
            f = mb.bm.faces.new(fverts)
        except ValueError:
            continue
        f.material_index = M["gold_lion"]
        f.smooth = True
        n_added_f += 1
        for lp_i, loop in enumerate(f.loops):
            co = fin_mesh.vertices[p_idxs[lp_i]].co
            loop[mb.uv_layer].uv = (co.x * 0.5 + 0.5, co.z * 0.5)
    print(f"[LION side={side_sign:+.0f}] Core sculpt: raw_tris={n_raw_tris} -> decimated_faces={n_added_f} (flip={flip_winding})", flush=True)

    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.objects.remove(mball_obj, do_unlink=True)
    bpy.data.meshes.remove(fin_mesh, do_unlink=True)
    bpy.data.meshes.remove(raw_mesh, do_unlink=True)
    bpy.data.metaballs.remove(mball, do_unlink=True)

    # Helper for smooth multi-station organic gold tubes (auto-handles mirror winding!)
    def add_gold_tube(pts_r, segs=10, mat_id=M["gold_lion"]):
        st = []
        for idx, (xf, yl, zf, rx_, ry_) in enumerate(pts_r):
            c_ = lp(xf, yl, zf)
            if idx < len(pts_r) - 1:
                t_ = (lp(*pts_r[idx + 1][:3]) - c_).normalized()
            else:
                t_ = (c_ - lp(*pts_r[idx - 1][:3])).normalized()
            ref_v = Z_UP if abs(t_.dot(Z_UP)) < 0.85 else fwd
            ex_ = ref_v.cross(t_).normalized()
            ey_ = t_.cross(ex_).normalized()
            st.append((c_, ex_, ey_, rx_, ry_))
        mb.add_loft_tube(st, segs, mat_id, smooth=True, cap_ends=True)

    # 2C. CRISP ARTICULATED MUSCULAR FORELEGS & HEAVY CLAWED PAWS DRAPING OVER THE SHIELD CREST!
    # Starts seamlessly inside the chest/mane cascade (lf=-0.02) and grips firmly onto top scroll (lf=+0.45, lz=1.22)!
    for arm_s in (-1.0, 1.0):
        ay = arm_s * 0.19
        add_gold_tube([
            (-0.02, ay * 0.85, 1.44, 0.135, 0.145),  # Embedded muscular shoulder
            (0.08,  ay * 1.06, 1.43, 0.115, 0.120),  # Upper arm emerging cleanly from mane
            (0.20,  ay * 1.12, 1.38, 0.095, 0.100),  # Bent muscular elbow
            (0.32,  ay * 0.96, 1.36, 0.082, 0.088),  # Forearm extending over shield
            (0.42,  ay * 0.78, 1.32, 0.080, 0.078),  # Wrist curving down onto scroll crest
            (0.48,  ay * 0.72, 1.24, 0.090, 0.072),  # Heavy rounded feline paw gripping scroll!
        ], segs=10)
        # 4 sculpted curled lion toes gripping the front scroll edge
        for ti in (-1.5, -0.5, 0.5, 1.5):
            mb.add_uv_sphere(lp(0.54, ay * 0.70 + ti * 0.032, 1.20),
                             0.042, 0.030, 0.036, pl_yaw, M["gold_lion"], rings=5, segs=8)

    # 2D. PROUD SCULPTED ROARING LION HEAD + 34 DISTINCT CASCADING BAROQUE MANE CURLS (ref step_164.png!)
    head_c = lp(-0.05, 0.08, 1.92)
    h_fwd = (lat * 0.84 + fwd * 0.38 + Z_UP * 0.34).normalized()
    h_right = h_fwd.cross(Z_UP).normalized()
    h_up = h_right.cross(h_fwd).normalized()

    def hp(xf, xr, xu):
        return head_c + h_fwd * xf + h_right * xr + h_up * xu

    # Cranium, sculpted feline cheeks, heavy frowning brow ridges & deep-set dark-bronze eye sockets!
    mb.add_uv_sphere(hp(0.00, 0.00, 0.02), 0.19, 0.175, 0.185, pl_yaw, M["gold_lion"], rings=8, segs=12)
    for es in (-1.0, 1.0):
        mb.add_uv_sphere(hp(0.11, es * 0.075, 0.085), 0.068, 0.060, 0.048, pl_yaw, M["gold_lion"], rings=6, segs=8)  # Brow
        mb.add_uv_sphere(hp(0.12, es * 0.072, 0.042), 0.036, 0.032, 0.028, pl_yaw, M["gold_dark"], rings=5, segs=8)  # Eye socket
        mb.add_uv_sphere(hp(0.11, es * 0.105, -0.01), 0.068, 0.062, 0.055, pl_yaw, M["gold_lion"], rings=5, segs=8)  # Cheek
        mb.add_uv_sphere(hp(-0.02, es * 0.165, 0.165), 0.055, 0.042, 0.062, pl_yaw, M["gold_lion"], rings=5, segs=8) # Ear
    # Broad proud protruding feline muzzle, whisker pads & patinated nose tip!
    mb.add_uv_sphere(hp(0.18, 0.00, 0.035), 0.115, 0.095, 0.072, pl_yaw, M["gold_lion"], rings=7, segs=10)
    mb.add_uv_sphere(hp(0.24, -0.052, -0.005), 0.064, 0.058, 0.052, pl_yaw, M["gold_lion"], rings=6, segs=8)
    mb.add_uv_sphere(hp(0.24, +0.052, -0.005), 0.064, 0.058, 0.052, pl_yaw, M["gold_lion"], rings=6, segs=8)
    mb.add_uv_sphere(hp(0.285, 0.00, 0.038), 0.046, 0.052, 0.038, pl_yaw, M["gold_dark"], rings=5, segs=8)
    # Wide-open roaring lower jaw, dark inner mouth cavity & gleaming golden canine fangs!
    mb.add_uv_sphere(hp(0.18, 0.00, -0.115), 0.105, 0.082, 0.056, pl_yaw, M["gold_lion"], rings=6, segs=10)
    mb.add_uv_sphere(hp(0.20, 0.00, -0.045), 0.072, 0.062, 0.044, pl_yaw, M["gold_dark"], rings=5, segs=8)
    for fs in (-1.0, 1.0):
        mb.add_cyl(hp(0.24, fs * 0.045, -0.02), hp(0.245, fs * 0.042, -0.07), 0.014, 0.005, 5, M["gold_lion"])
        mb.add_cyl(hp(0.23, fs * 0.038, -0.09), hp(0.235, fs * 0.036, -0.05), 0.012, 0.004, 5, M["gold_lion"])

    # 34 Distinct Sculpted S-Wave Baroque Mane Locks (rich billowing chased-bronze halo around face, neck & chest!)
    mane_back = (-h_fwd * 0.65 - fwd * 0.34 - Z_UP * 0.68).normalized()
    for ring_i, (ring_r, z_bias, lock_len, lock_r, n_locks) in enumerate([
        (0.175,  0.15, 0.36, 0.068, 11),   # Dramatic ruffled Baroque crown halo
        (0.215,  0.00, 0.48, 0.078, 13),   # Lush sweeping cheek & neck waves
        (0.230, -0.19, 0.46, 0.080, 10),   # Deep shoulder & puffed-chest mane waterfall
    ]):
        for li in range(n_locks):
            ang = 2.0 * math.pi * (li + 0.38 * ring_i) / n_locks
            radial = h_right * math.cos(ang) + h_up * math.sin(ang)
            # Keep the proud roaring face completely clear on inner crown ring!
            if ring_i == 0 and math.sin(ang) < -0.45 and abs(math.cos(ang)) < 0.65:
                continue
            p0 = head_c + h_fwd * (0.045 - 0.035 * ring_i) + radial * ring_r + Z_UP * z_bias
            swirl = h_right * (0.06 * math.sin(ang * 2.0))
            p1 = p0 + (radial * 0.50 + mane_back * 0.86).normalized() * (lock_len * 0.38) + swirl
            p2 = p1 + (radial * 0.25 + mane_back * 0.94 + Z_UP * (-0.16)).normalized() * (lock_len * 0.38) - swirl * 0.6
            p3 = p2 + (radial * 0.08 + mane_back * 0.96 + Z_UP * (-0.28)).normalized() * (lock_len * 0.32)
            pts_m = [p0, p1, p2, p3]
            rads_m = [lock_r, lock_r * 0.92, lock_r * 0.62, lock_r * 0.22]
            st_m = []
            for ki, pm in enumerate(pts_m):
                tm = (pts_m[ki + 1] - pm).normalized() if ki < 3 else (pm - pts_m[ki - 1]).normalized()
                exm = Z_UP.cross(tm)
                if exm.length < 1e-4:
                    exm = U_VEC
                exm.normalize()
                eym = tm.cross(exm).normalized()
                st_m.append((pm, exm, eym, rads_m[ki], rads_m[ki] * 0.72))
            mb.add_loft_tube(st_m, 7, M["gold_lion"], smooth=True, cap_ends=True)

    # 2E. SOLID CARVED BAROQUE HERALDIC CARTOUCHE SHIELD + FLARED SCROLL BASE (anchored cleanly on plinth!)
    sh_c = lp(0.39, 0.0, 0.78)
    sh_n = (fwd * 0.94 + Z_UP * 0.34).normalized()  # Outward front normal
    sh_u = lat                                       # Horizontal across shield width
    sh_v = sh_u.cross(sh_n).normalized()             # Upward along tilted oval shield
    if sh_v.z < 0:
        sh_v = -sh_v

    # Solid flared Baroque scroll base anchoring the oval shield directly onto the bronze plinth (ZERO floating sticks!)
    add_gold_tube([
        (0.36, 0.0, 0.17, 0.28, 0.17),
        (0.37, 0.0, 0.28, 0.24, 0.15),
        (0.38, 0.0, 0.42, 0.20, 0.13),
        (0.39, 0.0, 0.56, 0.22, 0.12),
    ], segs=12, mat_id=M["gold_dark"])
    # Twin sculptural Baroque C-scroll volute brackets framing the shield flanks & flaring down onto the plinth!
    for sc_s in (-1.0, 1.0):
        add_gold_tube([
            (0.24, sc_s * 0.20, 0.19, 0.072, 0.068),
            (0.38, sc_s * 0.28, 0.24, 0.078, 0.072),
            (0.50, sc_s * 0.24, 0.28, 0.068, 0.064),
            (0.47, sc_s * 0.28, 0.48, 0.066, 0.060),
            (0.42, sc_s * 0.31, 0.78, 0.060, 0.056),
            (0.39, sc_s * 0.26, 1.06, 0.062, 0.058),
            (0.43, sc_s * 0.16, 1.21, 0.070, 0.064),  # Curled top scroll right beneath lion's forepaws!
        ], segs=8, mat_id=M["gold_lion"])
    # Carved horizontal top scroll bar resting directly beneath BOTH lion paws (lz=1.22)!
    mb.add_cyl(lp(0.45, -0.22, 1.21), lp(0.45, +0.22, 1.21), 0.072, 0.072, 10, M["gold_lion"])

    # Thick oval Baroque shield rim (18-seg sculpted frame) + embossed heraldic medallion (Eagle / Hessian Lion)!
    RX_SH, RY_SH = 0.29, 0.45
    rim_ring_in, rim_ring_out, rim_back = [], [], []
    N_SH = 18
    for i in range(N_SH):
        a = 2.0 * math.pi * i / N_SH
        ca, sa = math.cos(a), math.sin(a)
        p_in = sh_c + sh_u * (ca * RX_SH * 0.80) + sh_v * (sa * RY_SH * 0.80) + sh_n * 0.07
        p_mid = sh_c + sh_u * (ca * RX_SH * 1.04) + sh_v * (sa * RY_SH * 1.04) + sh_n * 0.10
        p_bk = sh_c + sh_u * (ca * RX_SH * 0.98) + sh_v * (sa * RY_SH * 0.98) - sh_n * 0.08
        rim_ring_in.append(p_in)
        rim_ring_out.append(p_mid)
        rim_back.append(p_bk)

    for i in range(N_SH):
        ni = (i + 1) % N_SH
        mb.add_quad(rim_ring_in[i], rim_ring_out[i], rim_ring_out[ni], rim_ring_in[ni],
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["gold_lion"], smooth=True)
        mb.add_quad(rim_ring_out[i], rim_back[i], rim_back[ni], rim_ring_out[ni],
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["gold_dark"], smooth=True)

    uv_key = "shield_eagle" if side_sign > 0 else "shield_lion"
    u0, v0, u1, v1 = rc.HERALDRY_UV[uv_key]
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ur, vr = 0.48 * (u1 - u0), 0.48 * (v1 - v0)
    sh_center_bulge = sh_c + sh_n * 0.12
    for i in range(N_SH):
        ni = (i + 1) % N_SH
        a0, a1 = 2.0 * math.pi * i / N_SH, 2.0 * math.pi * ni / N_SH
        uv_i = (uc + math.cos(a0) * ur, vc + math.sin(a0) * vr)
        uv_ni = (uc + math.cos(a1) * ur, vc + math.sin(a1) * vr)
        mb.add_poly((sh_center_bulge, rim_ring_in[i], rim_ring_in[ni]),
                    [(uc, vc), uv_i, uv_ni], M["heraldry"], smooth=True)
    mb.add_poly(list(reversed(rim_back)), [(0.5, 0.5)] * N_SH, M["gold_dark"], smooth=False)


# ==============================================================================
# ARCHITECTURAL SUB-COMPONENTS (Carved Balusters, Ionic Columns, Windows, Statues)
# ==============================================================================
BALUSTER_PROFILE_HERO = [
    (0.00, 0.085), (0.14, 0.062), (0.34, 0.095),
    (0.58, 0.056), (0.76, 0.072), (0.94, 0.082),
]

BALUSTER_PROFILE_FAST = [
    (0.00, 0.085), (0.36, 0.094), (0.64, 0.058), (0.94, 0.082),
]

URN_FINIAL_PROFILE = [
    (0.00, 0.20), (0.12, 0.14), (0.32, 0.26),
    (0.54, 0.18), (0.68, 0.21), (0.86, 0.03),
]


def add_balustrade_run(mb: MeshBuilder, p0: Vector, p1: Vector, h: float, M: dict,
                       spacing: float = 0.56, hero: bool = False):
    """True 3D Baroque sandstone balustrade with bottom rail, lathed balusters, and beveled coping cap."""
    delta = p1 - p0
    horiz = Vector((delta.x, delta.y, 0.0))
    L = horiz.length
    if L < 0.35:
        return
    slope = math.atan2(delta.z, L)
    dir_h = horiz / L
    yaw_r = math.atan2(dir_h.y, dir_h.x)
    mid = 0.5 * (p0 + p1)
    true_L = delta.length
    # Bottom rail & top coping cap (tilted along stair slope if sloped!)
    mb.add_box(mid + Z_UP * 0.12, Vector((true_L, 0.34, 0.22)), yaw_r, M["sand_trim"], 2.0, roll=-slope)
    mb.add_box(mid + Z_UP * (h - 0.10), Vector((true_L, 0.42, 0.20)), yaw_r, M["sand_trim"], 2.0, roll=-slope)
    # Individually lathed vertical Baroque stone balusters (dense on hero Freitreppe, efficient on high wings)
    eff_sp = spacing if hero else max(spacing, 0.92)
    segs = 7 if hero else 5
    base_prof = BALUSTER_PROFILE_HERO if hero else BALUSTER_PROFILE_FAST
    n = max(1, int(L / eff_sp))
    for i in range(n):
        t = (i + 0.5) / n
        bp = p0.lerp(p1, t) + Z_UP * 0.22
        scale_z = max(0.5, (h - 0.40) / 0.94)
        prof = [(pz * scale_z, pr) for pz, pr in base_prof]
        mb.add_lathe(bp, Z_UP, prof, segs, M["sand_trim"], smooth=hero)


def add_ionic_column(mb: MeshBuilder, base_pt: Vector, height: float, M: dict):
    """Monumental colossal Neo-Baroque sandstone Ionic column with Attic base, entasis & volutes."""
    # Square plinth base (0.0 -> 0.72 m)
    mb.add_box(base_pt + Z_UP * 0.36, Vector((1.62, 1.62, 0.72)), YAW, M["sand_trim"], 2.0)
    # Lathe Attic torus base + entasis shaft + echinus neck (0.72 -> height - 0.85)
    sh_h = height - 1.55
    prof = [
        (0.00, 0.76), (0.18, 0.78), (0.34, 0.66), (0.50, 0.72), (0.64, 0.63),
        (sh_h * 0.33, 0.62), (sh_h * 0.68, 0.58), (sh_h * 0.94, 0.54),
        (sh_h, 0.62), (sh_h + 0.22, 0.68),
    ]
    mb.add_lathe(base_pt + Z_UP * 0.72, Z_UP, prof, 14, M["sand_ash"], smooth=True)
    # Ionic twin scroll volutes + carved abacus cap!
    cap_z = height - 0.52
    for su in (-1.0, 1.0):
        vc = base_pt + U_VEC * (su * 0.64) + Z_UP * cap_z
        mb.add_cyl(vc - V_VEC * 0.58, vc + V_VEC * 0.58, 0.24, 0.24, 10, M["sand_trim"])
    mb.add_box(base_pt + Z_UP * (height - 0.20), Vector((1.72, 1.72, 0.42)), YAW, M["sand_trim"], 2.0)


def add_attic_statue(mb: MeshBuilder, base_pt: Vector, M: dict):
    """Life-size sculpted sandstone allegorical figure standing atop the central risalit entablature."""
    # Molded statue plinth
    mb.add_box(base_pt + Z_UP * 0.24, Vector((1.05, 1.05, 0.48)), YAW, M["sand_trim"], 1.5)
    # Draped classical robe lower body -> torso -> shoulders -> head (smooth lathed + sculpted arms)
    prof = [
        (0.48, 0.34), (0.95, 0.30), (1.45, 0.26), (1.85, 0.30),
        (2.18, 0.34), (2.38, 0.20), (2.52, 0.14), (2.68, 0.20), (2.88, 0.16), (2.98, 0.04),
    ]
    mb.add_lathe(base_pt, Z_UP, prof, 10, M["sand_trim"], smooth=True)
    # Subtle sculpted draped arms
    for su in (-1.0, 1.0):
        mb.add_cyl(base_pt + U_VEC * (su * 0.34) + Z_UP * 2.15,
                   base_pt + U_VEC * (su * 0.28) + V_VEC * 0.18 + Z_UP * 1.62, 0.10, 0.08, 7, M["sand_trim"])


def add_mullioned_window(mb: MeshBuilder, center: Vector, face_dir: Vector, w: float, h: float,
                         cols: int, rows: int, M: dict, arched: bool = False, warm_lit: bool = False,
                         recess: float = 0.22, fast: bool = False):
    """Architectural window mounted cleanly proud of solid sandstone masonry with 3D stone reveals & crisp white muntins."""
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn).normalized()
    yaw_w = math.atan2(rv.y, rv.x)
    g_mat = M["glass_warm"] if warm_lit else M["glass_ext"]
    hw, hh = w * 0.5, h * 0.5
    # IMPORTANT: Mount glass +0.05 m OUTSIDE the solid masonry surface so solid walls NEVER occlude the windows,
    # while deep projecting sandstone jambs/lintel/arch (+0.22 m) create true 3D recessed architectural shadow depth!
    gc = center + fn * 0.05
    rect_h = h - hw if (arched and h > hw * 1.4) else h
    rh_bot = -hh
    rh_top = -hh + rect_h
    mb.add_quad(
        gc - rv * hw + Z_UP * rh_bot, gc + rv * hw + Z_UP * rh_bot,
        gc + rv * hw + Z_UP * rh_top, gc - rv * hw + Z_UP * rh_top,
        [(0, 0), (1, 0), (1, 1), (0, 1)], g_mat,
    )
    if arched and h > hw * 1.4:
        ac = gc + Z_UP * rh_top
        n_arc = 6 if fast else 8
        for i in range(n_arc):
            a0 = math.pi * i / n_arc
            a1 = math.pi * (i + 1) / n_arc
            p0 = ac + rv * (math.cos(a0) * hw) + Z_UP * (math.sin(a0) * hw)
            p1 = ac + rv * (math.cos(a1) * hw) + Z_UP * (math.sin(a1) * hw)
            mb.add_poly((ac, p0, p1), [(0.5, 0.0), (0.0, 1.0), (1.0, 1.0)], g_mat)
        # Carved projecting sandstone arch voussoir ring & keystone (+0.18 m proud of wall!)
        c_out = center + fn * 0.18 + Z_UP * rh_top
        r_in, r_out = hw - 0.02, hw + 0.28
        for i in range(n_arc):
            a0 = math.pi * i / n_arc
            a1 = math.pi * (i + 1) / n_arc
            q0 = c_out + rv * (math.cos(a0) * r_in) + Z_UP * (math.sin(a0) * r_in)
            q1 = c_out + rv * (math.cos(a0) * r_out) + Z_UP * (math.sin(a0) * r_out)
            q2 = c_out + rv * (math.cos(a1) * r_out) + Z_UP * (math.sin(a1) * r_out)
            q3 = c_out + rv * (math.cos(a1) * r_in) + Z_UP * (math.sin(a1) * r_in)
            mb.add_quad(q0, q1, q2, q3, [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], M["sand_trim"])
        if not fast:
            mb.add_box(center + fn * 0.16 + Z_UP * (rh_top + hw + 0.14), Vector((0.36, 0.26, 0.44)), yaw_w, M["sand_trim"], 1.5)

    # White muntin bars (+0.09 m in front of glass -> razor-sharp grid from every angle!)
    mc = center + fn * 0.09
    if fast:
        mh = rect_h if arched else h
        mz = 0.5 * (rh_bot + rh_top) if arched else 0.0
        for ci in range(cols + 1):
            u_o = -hw + w * ci / cols
            th = 0.055 if ci in (0, cols) else 0.036
            c_b = mc + rv * u_o + Z_UP * mz
            mb.add_quad(c_b - rv * th - Z_UP * (mh * 0.5), c_b + rv * th - Z_UP * (mh * 0.5),
                        c_b + rv * th + Z_UP * (mh * 0.5), c_b - rv * th + Z_UP * (mh * 0.5),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M["white_mull"])
        for ri in range(rows + 1):
            z_o = rh_bot + rect_h * ri / rows
            th = 0.055 if ri in (0, rows) else 0.036
            c_b = mc + Z_UP * z_o
            mb.add_quad(c_b - rv * hw - Z_UP * th, c_b + rv * hw - Z_UP * th,
                        c_b + rv * hw + Z_UP * th, c_b - rv * hw + Z_UP * th,
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M["white_mull"])
        # Projecting stone sill + subtle side reveals creating real architectural depth!
        mb.add_box(center + fn * 0.12 + Z_UP * (-hh - 0.10), Vector((w + 0.34, 0.24, 0.18)), yaw_w, M["sand_trim"], 1.5)
        for sr in (-1.0, 1.0):
            mb.add_box(center + fn * 0.08 + rv * (sr * (hw + 0.09)), Vector((0.18, 0.16, rect_h)), yaw_w, M["sand_trim"], 1.5)
    else:
        for ci in range(cols + 1):
            u_o = -hw + w * ci / cols
            th = 0.09 if ci in (0, cols) else 0.055
            mh = rect_h if arched else h
            mz = 0.5 * (rh_bot + rh_top) if arched else 0.0
            mb.add_box(mc + rv * u_o + Z_UP * mz, Vector((th, 0.08, mh)), yaw_w, M["white_mull"], 1.0)
        for ri in range(rows + 1):
            z_o = rh_bot + rect_h * ri / rows
            th = 0.09 if ri in (0, rows) else 0.055
            mb.add_box(mc + Z_UP * z_o, Vector((w, 0.08, th)), yaw_w, M["white_mull"], 1.0)
        mb.add_box(center + fn * 0.16 + Z_UP * (-hh - 0.10), Vector((w + 0.36, 0.32, 0.20)), yaw_w, M["sand_trim"], 1.5)
        for sr in (-1.0, 1.0):
            mb.add_box(center + fn * 0.14 + rv * (sr * (hw + 0.10)),
                       Vector((0.20, 0.26, rect_h)), yaw_w, M["sand_trim"], 1.5)
        if not arched:
            mb.add_box(center + fn * 0.16 + Z_UP * (hh + 0.14), Vector((w + 0.38, 0.32, 0.26)), yaw_w, M["sand_trim"], 1.5)


def build_rathaus_main():
    rc.clear_scene()
    samp = rc.TerrainRoadSampler()
    fr = rc.LocalFrame(ANCHOR_X, ANCHOR_Z, samp)
    mats, M = build_materials()
    mb = MeshBuilder()

    # Exact Ehrenhof plaza elevation right at bottom of Freitreppe (lv=+16, lu=0): ~169.58 m
    # Using Ehrenhof plaza elevation as z=0.0 local datum for the Rathaus complex (with -6.5 m deep skirt!)
    BASE_WY = samp.height_at(6326.6, -6671.2) + 0.05  # ~169.62 m (flush with Ehrenhof paving!)

    def rpt(lu: float, lv: float, lz: float) -> Vector:
        return fr.pt(ANCHOR_X, ANCHOR_Z, BASE_WY) + U_VEC * lu + V_VEC * lv + Z_UP * lz

    def rbox(lu: float, lv: float, z0: float, z1: float, dl: float, dw: float, mat_id: int, uv_s: float = 3.2):
        mb.add_box(rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), YAW, mat_id, uv_s)

    def add_freitreppe_step(lu_c: float, lv_c: float, z_bot: float, z_top: float, dl: float, dw: float,
                            step_idx: int, is_landing: bool = False):
        """Build a hewn dark basalt/stone Freitreppe step block with subtle 2.5 cm nosing & staggered ashlar seams."""
        u0, u1 = lu_c - 0.5 * dl, lu_c + 0.5 * dl
        v0, v1 = lv_c - 0.5 * dw, lv_c + 0.5 * dw
        tile_w = 4.6  # 3 cut stone blocks per tile (~1.53 m per block)
        u_phase = (step_idx * 0.37) % 1.0
        ua = u0 / tile_w + u_phase
        ub = u1 / tile_w + u_phase
        mat_id = M["granite_step"]

        nose_ext = 0.025
        nose_h = min(0.048, max(0.025, (z_top - z_bot) * 0.28))
        z_lip = z_top - nose_h
        v_riser = v1 - nose_ext

        # Top tread / landing surface (front nosing v=0.495 -> back tread v=0.97)
        vt_back = 0.97 if not is_landing else 0.98
        vt_front = 0.495
        mb.add_quad(
            rpt(u0, v0, z_top), rpt(u1, v0, z_top), rpt(u1, v1, z_top), rpt(u0, v1, z_top),
            [(ua, vt_back), (ub, vt_back), (ub, vt_front), (ua, vt_front)], mat_id,
        )
        # Front nosing vertical face (+V): crisp foot-worn chiseled edge (v in 0.48..0.55)
        mb.add_quad(
            rpt(u1, v1, z_lip), rpt(u0, v1, z_lip), rpt(u0, v1, z_top), rpt(u1, v1, z_top),
            [(ub, 0.485), (ua, 0.485), (ua, 0.550), (ub, 0.550)], mat_id,
        )
        # Underside soffit of 2.5 cm nosing overhang (-Z)
        mb.add_quad(
            rpt(u0, v1, z_lip), rpt(u1, v1, z_lip), rpt(u1, v_riser, z_lip), rpt(u0, v_riser, z_lip),
            [(ua, 0.44), (ub, 0.44), (ub, 0.47), (ua, 0.47)], mat_id,
        )
        # Front weathered dark basalt riser face (+V): dark patina under overhang (v=0.46) to base (v=0.02)
        mb.add_quad(
            rpt(u1, v_riser, z_bot), rpt(u0, v_riser, z_bot), rpt(u0, v_riser, z_lip), rpt(u1, v_riser, z_lip),
            [(ub, 0.02), (ua, 0.02), (ua, 0.465), (ub, 0.465)], mat_id,
        )
        # Exposed side return faces (+U and -U) with aligned dark stone riser + nosing lip
        sv = max(0.25, dw / tile_w)
        # +U face
        mb.add_quad(
            rpt(u1, v0, z_lip), rpt(u1, v1, z_lip), rpt(u1, v1, z_top), rpt(u1, v0, z_top),
            [(u_phase, 0.485), (u_phase + sv, 0.485), (u_phase + sv, 0.550), (u_phase, 0.550)], mat_id,
        )
        mb.add_quad(
            rpt(u1, v0, z_bot), rpt(u1, v_riser, z_bot), rpt(u1, v_riser, z_lip), rpt(u1, v0, z_lip),
            [(u_phase, 0.02), (u_phase + sv, 0.02), (u_phase + sv, 0.465), (u_phase, 0.465)], mat_id,
        )
        # -U face
        mb.add_quad(
            rpt(u0, v1, z_lip), rpt(u0, v0, z_lip), rpt(u0, v0, z_top), rpt(u0, v1, z_top),
            [(u_phase, 0.485), (u_phase + sv, 0.485), (u_phase + sv, 0.550), (u_phase, 0.550)], mat_id,
        )
        mb.add_quad(
            rpt(u0, v_riser, z_bot), rpt(u0, v0, z_bot), rpt(u0, v0, z_lip), rpt(u0, v_riser, z_lip),
            [(u_phase, 0.02), (u_phase + sv, 0.02), (u_phase + sv, 0.465), (u_phase, 0.465)], mat_id,
        )

    # ==========================================================================
    # 1. MAIN PALACE BODY & SYMMETRIC EHRENHOF SIDE WINGS (EXACT OSM WAY 49937642!)
    # ==========================================================================
    # A. Main central palace spine (lu=-39.5..+40.3, lv=-22.6..-6.4, z=-6.5..18.4 m)
    rbox(0.4, -14.5, -6.5, 4.6, 80.2, 16.4, M["sand_rust"], 3.0)   # Rusticated lower plinth story
    rbox(0.4, -14.5, 4.6, 18.4, 80.0, 16.2, M["sand_ash"], 3.2)    # Dressed sandstone upper stories
    # Projecting belt courses & cornice on main palace body
    for hz, dh in ((4.5, 0.45), (9.8, 0.36), (14.4, 0.48), (18.2, 0.62)):
        rbox(0.4, -6.2, hz, hz + dh, 80.8, 0.65, M["sand_trim"], 2.4)
    # Continuous steep terracotta red clay tile hipped roof over central palace wings (18.4 -> 24.8 m)
    mb.add_hip_roof(rpt(0.4, -14.5, 0.0), U_VEC, V_VEC, 81.2, 17.6, 18.4, 24.8, M["roof_red"], ridge_ratio=0.78, uv_s=3.2)

    # Front (+V) windows on the recessed central curtain walls flanking the central risalit!
    # Left/NE curtain: lu = +19.5 .. +39.0; Right/SW curtain: lu = -38.5 .. -19.5
    curtain_us = [-35.8, -31.8, -27.8, -23.8, -19.8, +20.2, +24.2, +28.2, +32.2, +36.2]
    for ci, cu in enumerate(curtain_us):
        # Ground floor gridded window (some softly lit inside!)
        add_mullioned_window(mb, rpt(cu, -6.38, 2.3), V_VEC, 1.75, 2.30, 2, 2, M, arched=False, warm_lit=(ci % 3 == 0), fast=True)
        # 1st floor (Bel Etage) semi-circular arched window
        add_mullioned_window(mb, rpt(cu, -6.38, 7.2), V_VEC, 1.85, 3.20, 2, 3, M, arched=True, warm_lit=(ci in (1, 7)), fast=True)
        # 2nd floor tall rectangular 6-pane window
        add_mullioned_window(mb, rpt(cu, -6.38, 12.1), V_VEC, 1.75, 2.60, 2, 3, M, arched=False, warm_lit=(ci in (2, 8)), fast=True)
        # 3rd (attic) square 6-pane window
        add_mullioned_window(mb, rpt(cu, -6.38, 16.5), V_VEC, 1.55, 1.75, 2, 2, M, arched=False, warm_lit=(ci == 6), fast=True)
    # Courtyard cornice balustrade along both curtain walls (z=14.6..15.5)
    add_balustrade_run(mb, rpt(-39.2, -6.0, 14.5), rpt(-18.4, -6.0, 14.5), 0.96, M, spacing=0.52)
    add_balustrade_run(mb, rpt(+18.4, -6.0, 14.5), rpt(+40.0, -6.0, 14.5), 0.96, M, spacing=0.52)

    # B. TWIN PROJECTING EHRENHOF SIDE WINGS (EXACT OSM coordinates!)
    #   NE wing: lu = +40.3 .. +56.53 (cx=+48.4, w=16.2), lv = -45.5 .. +22.7 (cy=-11.4, L=68.2)
    #   SW wing: lu = -54.85 .. -39.32 (cx=-47.1, w=15.6), lv = -45.5 .. +22.8 (cy=-11.35, L=68.3)
    for su, w_cx, w_wid, inner_u, outer_u in [
        (+1.0, +48.4, 16.2, +40.3, +56.5),
        (-1.0, -47.1, 15.6, -39.3, -54.9),
    ]:
        # Main wing volume (rusticated base + dressed upper stories)
        rbox(w_cx, -11.4, -6.5, 4.6, w_wid, 68.3, M["sand_rust"], 3.0)
        rbox(w_cx, -11.4, 4.6, 18.4, w_wid - 0.1, 68.1, M["sand_ash"], 3.2)
        # Projecting front head pavilion at Obere Koenigsstrasse edge (lv = +14..+22.8) with terrace balustrade!
        rbox(w_cx, +18.4, 14.2, 15.3, w_wid + 0.6, 9.2, M["sand_trim"], 2.4)
        # Steep terracotta hipped roof over entire wing (18.4 -> 24.4 m)
        mb.add_hip_roof(rpt(w_cx, -11.4, 0.0), U_VEC, V_VEC, w_wid + 1.0, 69.2, 18.4, 24.4, M["roof_red"], ridge_ratio=0.76, uv_s=3.2)
        # Belt courses along inner courtyard face & street end face (+V) & outer flank face
        for hz, dh in ((4.5, 0.42), (9.8, 0.34), (14.4, 0.46), (18.1, 0.58)):
            rbox(inner_u - su * 0.15, +8.0, hz, hz + dh, 0.55, 29.6, M["sand_trim"], 2.4)
            rbox(w_cx, +22.85, hz, hz + dh, w_wid + 0.6, 0.55, M["sand_trim"], 2.4)
            rbox(outer_u + su * 0.15, -11.4, hz, hz + dh, 0.55, 68.6, M["sand_trim"], 2.4)

        # Courtyard-facing windows (lv = -2.5 .. +19.5, 6 bays matching ref 03_rathaus_aschrottbrunnen.jpg!)
        in_dir = -su * U_VEC
        for bi, wv in enumerate([-2.5, +1.5, +5.5, +9.5, +13.5, +17.5]):
            add_mullioned_window(mb, rpt(inner_u, wv, 2.3), in_dir, 1.75, 2.20, 2, 2, M, arched=False, warm_lit=(bi in (0, 2, 4)), fast=True)
            add_mullioned_window(mb, rpt(inner_u, wv, 7.2), in_dir, 1.85, 3.15, 2, 3, M, arched=True, warm_lit=(bi == 1), fast=True)
            add_mullioned_window(mb, rpt(inner_u, wv, 12.1), in_dir, 1.75, 2.55, 2, 3, M, arched=False, warm_lit=(bi == 3), fast=True)
            add_mullioned_window(mb, rpt(inner_u, wv, 16.5), in_dir, 1.55, 1.75, 2, 2, M, arched=False, fast=True)
        # Courtyard wing balustrade along cornice
        add_balustrade_run(mb, rpt(inner_u - su * 0.35, -5.8, 14.5), rpt(inner_u - su * 0.35, +22.5, 14.5), 0.96, M, spacing=0.95)

        # Obere Koenigsstrasse (+V) front end-facade windows (3 bays!) + corbelled stone balcony Erker (Street View step_48!)
        rbox(w_cx, +23.25, 10.1, 14.4, 9.6, 1.05, M["sand_ash"], 2.4)
        for cu_b in (-3.8, -1.3, +1.3, +3.8):
            rbox(w_cx + cu_b, +23.15, 9.1, 10.1, 0.52, 0.95, M["sand_trim"], 1.5)  # Carved stone balcony consoles!
        # Red/pink geranium flower boxes atop the wing-front balcony balustrade (exact ref step_48.png!)
        rbox(w_cx, +23.45, 14.6, 15.2, 9.2, 0.45, M["geranium_red"], 1.2)
        for bu in (-4.4, 0.0, +4.4):
            add_mullioned_window(mb, rpt(w_cx + bu, +22.78, 2.3), V_VEC, 1.80, 2.30, 2, 2, M, arched=False, fast=True)
            add_mullioned_window(mb, rpt(w_cx + bu, +22.78, 7.2), V_VEC, 1.90, 3.15, 2, 3, M, arched=True, fast=True)
            add_mullioned_window(mb, rpt(w_cx + bu, +23.78, 12.1), V_VEC, 1.80, 2.55, 2, 3, M, arched=False, fast=True)
            add_mullioned_window(mb, rpt(w_cx + bu, +22.78, 16.5), V_VEC, 1.55, 1.75, 2, 2, M, arched=False, fast=True)
        add_balustrade_run(mb, rpt(w_cx - w_wid * 0.46, +23.0, 14.5), rpt(w_cx + w_wid * 0.46, +23.0, 14.5), 0.96, M, spacing=0.90)

        # Outer flank windows (facing Fuenffensterstrasse on SW & Wilhelmsstrasse on NE — visible in ref 36!)
        out_dir = su * U_VEC
        for fi, fv in enumerate(range(-38, 21, 6)):
            add_mullioned_window(mb, rpt(outer_u, float(fv), 2.3), out_dir, 1.70, 2.20, 2, 2, M, arched=False, fast=True)
            add_mullioned_window(mb, rpt(outer_u, float(fv), 7.2), out_dir, 1.80, 3.05, 2, 2, M, arched=True, fast=True)
            add_mullioned_window(mb, rpt(outer_u, float(fv), 12.1), out_dir, 1.70, 2.50, 2, 2, M, arched=False, fast=True)
            add_mullioned_window(mb, rpt(outer_u, float(fv), 16.5), out_dir, 1.50, 1.70, 2, 2, M, arched=False, fast=True)

    # Street-View-verified projecting double-sided square wall bracket clock on SW corner of SW wing (step_48.png!)
    clk_p = rpt(-55.45, +22.95, 5.45)
    mb.add_cyl(rpt(-54.85, +22.85, 5.45), clk_p, 0.06, 0.06, 6, M["iron_dark"])
    mb.add_box(clk_p, Vector((0.88, 0.24, 0.88)), YAW, M["iron_dark"], 1.0)
    mb.add_cyl(clk_p - V_VEC * 0.13, clk_p + V_VEC * 0.13, 0.38, 0.38, 12, M["white_mull"])
    mb.add_box(clk_p + V_VEC * 0.14 + Z_UP * 0.10, Vector((0.04, 0.03, 0.26)), YAW, M["iron_dark"], 1.0)
    mb.add_box(clk_p + V_VEC * 0.14 + U_VEC * 0.09, Vector((0.20, 0.03, 0.04)), YAW, M["iron_dark"], 1.0)

    # C. REAR COURTYARD CONNECTING WINGS & 1960s REAR EXTENSION (EXACT OSM WAY 272258911!)
    # Ensures the entire Rathaus complex is 100% solid & architecturally detailed from aerial & side views!
    for cu_c, cv_c, w_c, l_c in [(0.6, -49.2, 13.2, 46.5), (-48.1, -59.0, 9.8, 27.0), (+50.8, -59.0, 11.4, 27.0)]:
        rbox(cu_c, cv_c, -6.5, 17.5, w_c, l_c, M["sand_ash"], 3.6)
        rbox(cu_c, cv_c, 17.5, 18.0, w_c + 0.4, l_c + 0.4, M["sand_dark"], 3.0)
        rbox(cu_c, cv_c, 17.9, 18.1, w_c - 0.8, l_c - 0.8, M["roof_gravel"], 4.0)
        # Crisp dark office ribbon windows on BOTH flanks (+-U) of all 3 rear connectors!
        for rz_c in (4.5, 8.6, 12.6, 15.6):
            rbox(cu_c - w_c * 0.5 - 0.05, cv_c, rz_c, rz_c + 1.55, 0.14, l_c - 4.0, M["glass_ext"], 3.0)
            rbox(cu_c + w_c * 0.5 + 0.05, cv_c, rz_c, rz_c + 1.55, 0.14, l_c - 4.0, M["glass_ext"], 3.0)
    rbox(+1.2, -81.1, -6.5, 24.5, 112.4, 17.4, M["rear_stone"], 4.0) # 9-story rear modern extension wing
    rbox(+1.2, -81.1, 24.5, 25.4, 113.0, 18.0, M["sand_dark"], 3.0)  # Rear flat roof parapet
    rbox(+1.2, -81.1, 25.3, 25.5, 111.0, 16.0, M["roof_gravel"], 4.0) # Dark gravel flat roof membrane
    # Crisp dark ribbon window bands on ALL 4 faces (+V courtyard, -V rear, +-U flanks!) of rear wing!
    for rz in (4.5, 8.2, 11.9, 15.6, 19.3, 22.6):
        rbox(+1.2, -72.35, rz, rz + 1.85, 108.0, 0.22, M["glass_ext"], 3.0)
        rbox(+1.2, -89.85, rz, rz + 1.85, 108.0, 0.22, M["glass_ext"], 3.0)
        rbox(-55.05, -81.1, rz, rz + 1.85, 0.22, 14.0, M["glass_ext"], 3.0)
        rbox(+57.45, -81.1, rz, rz + 1.85, 0.22, 14.0, M["glass_ext"], 3.0)
    # Architectural vertical stone piers on rear wing courtyard face (+V)
    for pu_r in range(-50, 56, 8):
        rbox(float(pu_r), -72.22, 3.0, 24.6, 0.85, 0.36, M["sand_dark"], 2.4)

    # ==========================================================================
    # 2. MONUMENTAL CENTRAL RISALIT + 6 COLOSSAL IONIC COLUMNS + 5 BUERGERSAAL WINDOWS
    #    + 6 SCULPTED ATTIC STATUES + STEEP TERRACOTTA HIPPED ROOF!
    # ==========================================================================
    # A. Flanking upper recessed central wings (lu = -18.3..-10.6 & +10.6..+18.3, lv = -16..-4.6, z = 8.8..23.2)
    for su in (-1.0, 1.0):
        rbox(su * 14.4, -10.3, 8.8, 23.2, 7.8, 11.4, M["sand_ash"], 3.2)
        rbox(su * 14.4, -4.55, 22.8, 23.5, 8.2, 0.70, M["sand_trim"], 2.4)
        mb.add_hip_roof(rpt(su * 14.4, -10.3, 0.0), U_VEC, V_VEC, 8.6, 12.2, 23.2, 29.6, M["roof_red"], ridge_ratio=0.55, uv_s=3.2)
        for wu in (su * 12.6, su * 16.2):
            add_mullioned_window(mb, rpt(wu, -4.58, 15.6), V_VEC, 1.70, 2.40, 2, 3, M, arched=False)
            add_mullioned_window(mb, rpt(wu, -4.58, 20.2), V_VEC, 1.65, 2.00, 2, 2, M, arched=False)

    # B. Monumental Central Hall Pavilion (lu = -10.7..+10.7, lv = -15.0..-0.9, z = 8.8..26.0)
    rbox(0.0, -7.95, 8.8, 26.0, 21.4, 14.1, M["sand_ash"], 3.2)
    # 5 Towering Multi-Pane Buergersaal Hall Windows (ALL 5 crisp dark reflective glass + white muntins, ref step_172.png!)
    win_us = [-7.52, -3.76, 0.0, +3.76, +7.52]
    for wi, wu in enumerate(win_us):
        # Tall 3-tier white-mullioned ceremonial hall window (2.45 m wide x 9.4 m tall!)
        add_mullioned_window(mb, rpt(wu, -0.88, 15.2), V_VEC, 2.45, 9.4, 2, 8, M, arched=False, warm_lit=False, recess=0.45)
        # Square 6-pane attic window directly above (z=22.4..24.4)
        add_mullioned_window(mb, rpt(wu, -0.88, 23.4), V_VEC, 1.90, 2.10, 2, 3, M, arched=False, recess=0.36)

    # 6 COLOSSAL SMOOTH SANDSTONE IONIC COLUMNS flanking the 5 grand hall windows!
    col_us = [-9.40, -5.64, -1.88, +1.88, +5.64, +9.40]
    for cu in col_us:
        # Column pedestal block integrated into the terrace balustrade (z=8.8..10.3)
        rbox(cu, +0.05, 8.8, 10.35, 1.78, 1.78, M["sand_trim"], 2.0)
        # Colossal Ionic shaft + volute capital (z=10.35..20.65 -> 10.3 m tall!)
        add_ionic_column(mb, rpt(cu, +0.05, 10.35), 10.30, M)
        # Projecting stepped entablature capital block directly over each column (z=20.65..22.0)
        rbox(cu, +0.08, 20.65, 22.05, 2.05, 2.05, M["sand_trim"], 2.2)
        # LIFE-SIZE SCULPTED SANDSTONE ALLEGORICAL ATTIC STATUE standing above each column!
        add_attic_statue(mb, rpt(cu, +0.20, 22.05), M)

    # Continuous projecting main entablature & heavy dentiled top cornice (z=20.65..22.0 & z=25.2..26.5)
    rbox(0.0, -0.55, 20.65, 21.95, 22.2, 1.55, M["sand_trim"], 2.4)
    rbox(0.0, -0.35, 25.15, 26.25, 22.6, 2.15, M["sand_trim"], 2.4)
    rbox(0.0, -0.20, 26.25, 26.68, 23.2, 2.45, M["sand_trim"], 2.4)
    # Steep monumental terracotta red-clay tile hipped roof (z=26.6..34.8 m — NO fake cupola!)
    mb.add_hip_roof(rpt(0.0, -7.8, 0.0), U_VEC, V_VEC, 22.6, 15.6, 26.5, 34.8, M["roof_red"], ridge_ratio=0.44, uv_s=3.0)

    # ==========================================================================
    # 3. PROJECTING LOWER ARCHED PORTAL TERRACE + VISIBLE 3D FOYER INTERIOR
    #    + 3 EMERALD-GREEN DOORS + GILDED FILIGREE FANLIGHTS + KASSELER STADTWAPPEN!
    # ==========================================================================
    # A. Lower projecting terrace wings (lu=-18.3..-10.4 & +10.4..+18.3, lv=-4.8..+0.4, z=-3.5..8.8)
    for su in (-1.0, 1.0):
        rbox(su * 14.35, -2.2, -3.5, 8.8, 7.9, 5.2, M["sand_rust"], 2.8)
        rbox(su * 14.35, +0.45, 4.45, 4.92, 8.3, 0.55, M["sand_trim"], 2.2)
        rbox(su * 14.35, +0.45, 8.45, 8.95, 8.4, 0.65, M["sand_trim"], 2.2)
        # 2 tall arched terrace windows on upper level + 2 gridded basement windows below!
        for wu in (su * 12.4, su * 16.3):
            add_mullioned_window(mb, rpt(wu, +0.42, 6.75), V_VEC, 1.80, 2.95, 2, 3, M, arched=True, warm_lit=(su < 0))
            add_mullioned_window(mb, rpt(wu, +0.42, 2.15), V_VEC, 1.65, 2.90, 3, 4, M, arched=False, warm_lit=(su < 0))
        # Side arched window on outer terrace return (visible in ref 02 & 03!)
        add_mullioned_window(mb, rpt(su * 18.32, -2.2, 6.75), su * U_VEC, 1.80, 2.95, 2, 3, M, arched=True)
        # Terrace top balustrade
        add_balustrade_run(mb, rpt(su * 18.1, +0.35, 8.9), rpt(su * 10.6, +0.35, 8.9), 1.15, M, spacing=0.45)
        add_balustrade_run(mb, rpt(su * 18.1, -4.4, 8.9), rpt(su * 18.1, +0.35, 8.9), 1.15, M, spacing=0.45)

    # Real "The Hemingway Club" bar sign on SW terrace corner (exact ref 02 & 03!)
    mb.add_sign_panel(rpt(-17.8, +0.58, 3.05), V_VEC, 1.25, 0.90, rc.HERALDRY_UV["hemingway"],
                      M["heraldry"], M["iron_dark"], depth=0.06)

    # B. CENTRAL 5-ARCH PORTAL LOGGIA & VISIBLE RECESSED 3D FOYER HALL!
    # Built as real solid piers + arched spandrel header + recessed glowing foyer interior behind doors!
    # Terrace slab above portals (z = 8.2..8.95, lu=-10.6..+10.6, lv=-0.9..+0.6)
    rbox(0.0, -0.15, 8.15, 8.95, 21.4, 1.65, M["sand_rust"], 2.8)
    rbox(0.0, +0.62, 8.55, 9.02, 21.8, 0.65, M["sand_trim"], 2.2)
    # Terrace balustrade spans between the 6 colossal column bases (z = 8.95..10.10)
    for bi in range(5):
        u_a = col_us[bi] + 0.92
        u_b = col_us[bi + 1] - 0.92
        add_balustrade_run(mb, rpt(u_a, +0.38, 8.95), rpt(u_b, +0.38, 8.95), 1.12, M, spacing=0.42)

    # 6 Massive Rusticated Portal Piers at col_us (z = -3.5..8.2, lv = -0.9..+0.55)
    for cu in col_us:
        rbox(cu, -0.18, -3.5, 8.2, 1.48, 1.48, M["sand_rust"], 2.6)
        rbox(cu, +0.58, 6.25, 6.62, 1.64, 0.24, M["sand_trim"], 1.8)  # Impost molding

    # REAL RECESSED 3D FOYER INTERIOR HALL (visible through portal doors & fanlights, ref 01_rathaus_front_wide.jpg!)
    # Floor at z=4.65 m (portal threshold!), ceiling at z=8.45 m, depth lv=-7.8..-0.65, width lu=-9.6..+9.6
    rbox(0.0, -4.2, 4.40, 4.65, 19.4, 7.4, M["foyer_floor"], 2.6)   # Checkered diagonal stone floor
    rbox(0.0, -4.2, 8.35, 8.60, 19.4, 7.4, M["foyer_wall"], 3.0)    # White foyer ceiling
    rbox(0.0, -7.85, 4.5, 8.5, 19.6, 0.35, M["foyer_wall"], 3.0)    # Rear foyer wall
    rbox(-9.65, -4.2, 4.5, 8.5, 0.35, 7.4, M["foyer_wall"], 3.0)    # SW foyer wall
    rbox(+9.65, -4.2, 4.5, 8.5, 0.35, 7.4, M["foyer_wall"], 3.0)    # NE foyer wall
    # Sculpted sandstone foyer piers + warm glowing wall sconces + 3 suspended luminous LED ceiling rings!
    for fu in (-6.0, -2.0, +2.0, +6.0):
        rbox(fu, -4.8, 4.65, 8.35, 0.85, 0.85, M["sand_ash"], 2.0)
        mb.add_uv_sphere(rpt(fu, -4.25, 7.25), 0.16, 0.16, 0.14, YAW, M["foyer_glow"], rings=5, segs=8)
    for ring_u in (-4.8, 0.0, +4.8):
        # Luminous circular ring luminaire suspended from foyer ceiling (ref 01!)
        mb.add_cyl(rpt(ring_u, -3.2, 7.82), rpt(ring_u, -3.2, 7.98), 1.15, 1.15, 14, M["foyer_glow"])

    # 5 Arched Portal Openings (3 center = emerald-green double doors + glowing gilded filigree fanlights;
    # 2 outer = arched multi-pane terrace windows!)
    for pi, pu in enumerate(win_us):
        # Carved semicircular stone arch voussoirs (radius = 1.18 m centered at z = 6.48 m)
        ac = rpt(pu, +0.46, 6.48)
        r_in, r_out = 1.14, 1.54
        n_v = 10
        for vi in range(n_v):
            a0, a1 = math.pi * vi / n_v, math.pi * (vi + 1) / n_v
            q0 = ac + U_VEC * (math.cos(a0) * r_in) + Z_UP * (math.sin(a0) * r_in)
            q1 = ac + U_VEC * (math.cos(a0) * r_out) + Z_UP * (math.sin(a0) * r_out)
            q2 = ac + U_VEC * (math.cos(a1) * r_out) + Z_UP * (math.sin(a1) * r_out)
            q3 = ac + U_VEC * (math.cos(a1) * r_in) + Z_UP * (math.sin(a1) * r_in)
            mb.add_quad(q0, q1, q2, q3, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], M["sand_trim"])
        # Spandrel filler between arch top & cornice (z=7.4..8.2)
        rbox(pu, +0.18, 7.52, 8.20, 2.38, 0.65, M["sand_rust"], 2.4)

        if pi in (1, 2, 3):
            # CENTRAL 3 MAIN ENTRANCE PORTALS: Emerald-green paneled double doors + brass-grated glass + gilded fanlight!
            # Recessed door leaf (z=4.65..6.48, lv=-0.38)
            rbox(pu, -0.38, 4.65, 6.48, 2.28, 0.14, M["emerald_door"], 1.5)
            # Center stile + twin warm-lit brass-grilled door window panes (ref 04 & 10!)
            rbox(pu, -0.29, 4.65, 6.48, 0.12, 0.08, M["iron_dark"], 1.0)
            for ds in (-0.54, +0.54):
                rbox(pu + ds, -0.30, 5.42, 6.18, 0.56, 0.06, M["glass_warm"], 1.0)
                # Brass grille crossbars
                for g_off in (-0.14, 0.0, +0.14):
                    rbox(pu + ds + g_off, -0.26, 5.42, 6.18, 0.03, 0.04, M["gold_lion"], 1.0)
                    rbox(pu + ds, -0.26, 5.80 + g_off, 5.83 + g_off, 0.56, 0.04, M["gold_lion"], 1.0)
            # Ornate Gilded Baroque Wrought-Iron Filigree Fanlight Arch (semi-circular polygon mapped to atlas!)
            fu0, fv0, fu1, fv1 = rc.HERALDRY_UV["fanlight"]
            f_ctr = rpt(pu, -0.28, 6.48)
            for vi in range(n_v):
                a0, a1 = math.pi * vi / n_v, math.pi * (vi + 1) / n_v
                p0 = f_ctr + U_VEC * (math.cos(a0) * 1.16) + Z_UP * (math.sin(a0) * 1.16)
                p1 = f_ctr + U_VEC * (math.cos(a1) * 1.16) + Z_UP * (math.sin(a1) * 1.16)
                # Map arch to fanlight UV patch
                u_a0 = fu0 + (0.5 - 0.5 * math.cos(a0)) * (fu1 - fu0)
                v_a0 = fv0 + math.sin(a0) * (fv1 - fv0)
                u_a1 = fu0 + (0.5 - 0.5 * math.cos(a1)) * (fu1 - fu0)
                v_a1 = fv0 + math.sin(a1) * (fv1 - fv0)
                mb.add_poly((f_ctr, p0, p1), [(0.5 * (fu0 + fu1), fv0), (u_a0, v_a0), (u_a1, v_a1)], M["heraldry_lit"])
        else:
            # Outer 2 portal arches (behind upper side landings): arched filigree windows
            add_mullioned_window(mb, rpt(pu, +0.15, 6.05), V_VEC, 2.18, 2.85, 3, 4, M, arched=True, warm_lit=False, recess=0.35)

    # Black iron house number "8" on sandstone pier between center & SW portal (exact ref 04!)
    mb.add_sign_panel(rpt(-1.88, +0.60, 6.65), V_VEC, 0.36, 0.42, rc.HERALDRY_UV["house_num_8"],
                      M["heraldry"], M["sand_ash"], depth=0.04)

    # 3D SCULPTED OVAL KASSELER STADTWAPPEN CARTOUCHE centered above middle arch (ZERO square box! Ref 06!)
    wap_c = rpt(0.0, +0.86, 8.95)
    # Sculpted Baroque sandstone cartouche scrolls + oval gilded frame + true oval UV-mapped shield face!
    mb.add_uv_sphere(wap_c - V_VEC * 0.12, 1.18, 0.28, 1.48, YAW, M["sand_trim"], rings=7, segs=14)
    # Oval gilded gold inner rim + cobalt-blue/silver 13-clover oval shield (20-sided oval fan!)
    u0, v0, u1, v1 = rc.HERALDRY_UV["stadtwappen"]
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    # Tight oval crop matching ellipse [48..336, 52..460] inside (0..384, 0..512)!
    ur = 0.39 * (u1 - u0)
    vr = 0.41 * (v1 - v0)
    N_OV = 20
    rx_ov, rz_ov = 0.88, 1.18
    ov_front = wap_c + V_VEC * 0.18
    for i in range(N_OV):
        a0 = 2.0 * math.pi * i / N_OV
        a1 = 2.0 * math.pi * (i + 1) / N_OV
        p0 = ov_front + U_VEC * (math.cos(a0) * rx_ov) + Z_UP * (math.sin(a0) * rz_ov)
        p1 = ov_front + U_VEC * (math.cos(a1) * rx_ov) + Z_UP * (math.sin(a1) * rz_ov)
        q0 = ov_front + U_VEC * (math.cos(a0) * (rx_ov + 0.10)) + Z_UP * (math.sin(a0) * (rz_ov + 0.10)) - V_VEC * 0.04
        q1 = ov_front + U_VEC * (math.cos(a1) * (rx_ov + 0.10)) + Z_UP * (math.sin(a1) * (rz_ov + 0.10)) - V_VEC * 0.04
        uv0 = (uc + math.cos(a0) * ur, vc + math.sin(a0) * vr)
        uv1 = (uc + math.cos(a1) * ur, vc + math.sin(a1) * vr)
        mb.add_poly((ov_front + V_VEC * 0.04, p0, p1), [(uc, vc), uv0, uv1], M["heraldry"], smooth=True)
        mb.add_quad(p0, q0, q1, p1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["gold_lion"], smooth=True)

    # ==========================================================================
    # 4. MONUMENTAL GROSSE FREITREPPE (8 LOWER STEPS + 22 UPPER STEPS + BALUSTRADES
    #    + TWIN OCULUS WINDOWS + HANDRAILS + BOTH HERO GILDED BRONZE LIONS!)
    # ==========================================================================
    # A. Raised entrance landing deck right in front of the 5 portal arches (lv = +0.5 .. +3.2, z = 0..4.65)
    rbox(0.0, +1.85, -2.5, 4.56, 21.4, 2.8, M["sand_rust"], 2.6)
    add_freitreppe_step(0.0, +1.85, 4.55, 4.72, 21.4, 2.8, step_idx=0, is_landing=True)
    # Flanking upper terrace balustrades (lu=-10.6..-7.4 & +7.4..+10.6 along lv=+3.1) + carved urn finials!
    for su in (-1.0, 1.0):
        add_balustrade_run(mb, rpt(su * 10.5, +3.05, 4.70), rpt(su * 7.55, +3.05, 4.70), 1.08, M, spacing=0.50, hero=True)
        # Square top stair newel post + sculpted lathed sandstone urn finial (exact ref 05 & 07!)
        rbox(su * 7.20, +3.05, 4.65, 5.95, 0.84, 0.84, M["sand_trim"], 1.5)
        mb.add_lathe(rpt(su * 7.20, +3.05, 5.95), Z_UP, URN_FINIAL_PROFILE, 10, M["sand_trim"], smooth=True)
        # Under-terrace circular OCULUS WINDOW ("Ochsenauge", exact ref 02 & 04!)
        # True HOLLOW carved sandstone annulus ring around dark circular glass + crisp white cross + gold boss!
        oc = rpt(su * 8.95, +3.32, 2.42)
        N_OC = 18
        r_in_oc, r_out_oc = 0.80, 1.08
        for oi in range(N_OC):
            a0 = 2.0 * math.pi * oi / N_OC
            a1 = 2.0 * math.pi * (oi + 1) / N_OC
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            # Dark glass pie wedge cleanly recessed inside the hollow stone frame (+0.04 m)
            p_g0 = oc + U_VEC * (c0 * (r_in_oc + 0.03)) + Z_UP * (s0 * (r_in_oc + 0.03)) + V_VEC * 0.04
            p_g1 = oc + U_VEC * (c1 * (r_in_oc + 0.03)) + Z_UP * (s1 * (r_in_oc + 0.03)) + V_VEC * 0.04
            mb.add_poly((oc + V_VEC * 0.04, p_g0, p_g1), [(0.5, 0.5), (0.5 + 0.5 * c0, 0.5 + 0.5 * s0), (0.5 + 0.5 * c1, 0.5 + 0.5 * s1)], M["glass_ext"])
            # Hollow 3D stone annulus (front face at +0.16, inner reveal & outer bezel back to -0.06)
            fi0 = oc + U_VEC * (c0 * r_in_oc) + Z_UP * (s0 * r_in_oc) + V_VEC * 0.16
            fi1 = oc + U_VEC * (c1 * r_in_oc) + Z_UP * (s1 * r_in_oc) + V_VEC * 0.16
            fo0 = oc + U_VEC * (c0 * r_out_oc) + Z_UP * (s0 * r_out_oc) + V_VEC * 0.16
            fo1 = oc + U_VEC * (c1 * r_out_oc) + Z_UP * (s1 * r_out_oc) + V_VEC * 0.16
            bi0 = fi0 - V_VEC * 0.22
            bi1 = fi1 - V_VEC * 0.22
            bo0 = fo0 - V_VEC * 0.22
            bo1 = fo1 - V_VEC * 0.22
            mb.add_quad(fi0, fo0, fo1, fi1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], M["sand_trim"], smooth=True)
            mb.add_quad(fo0, bo0, bo1, fo1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], M["sand_trim"], smooth=True)
            mb.add_quad(bi0, fi0, fi1, bi1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], M["sand_dark"], smooth=True)
        # Crisp white cross mullions & golden Baroque center boss proud of glass (+0.09 m)
        mb.add_box(oc + V_VEC * 0.09, Vector((1.62, 0.06, 0.08)), YAW, M["white_mull"], 1.0)
        mb.add_box(oc + V_VEC * 0.09, Vector((0.08, 0.06, 1.62)), YAW, M["white_mull"], 1.0)
        mb.add_uv_sphere(oc + V_VEC * 0.12, 0.15, 0.06, 0.15, YAW, M["gold_lion"], rings=5, segs=8)

    # B. UPPER 22 MONUMENTAL GRANITE STEPS (OSM WAY 1167319781: lv = +3.2 .. +10.6, z = 1.28 .. 4.65 m!)
    N_UPPER = 22
    Z_BOT_UP = 1.26
    Z_TOP_UP = 4.65
    LV_TOP_UP = 3.15
    LV_BOT_UP = 10.65
    step_dv = (LV_BOT_UP - LV_TOP_UP) / N_UPPER
    step_dz = (Z_TOP_UP - Z_BOT_UP) / N_UPPER
    # Solid masonry stair core beneath steps
    rbox(0.0, 0.5 * (LV_TOP_UP + LV_BOT_UP), -2.0, Z_BOT_UP, 14.6, LV_BOT_UP - LV_TOP_UP + 0.5, M["sand_rust"], 2.8)
    for si in range(N_UPPER):
        lv_s = LV_TOP_UP + (si + 0.5) * step_dv
        z_top = Z_TOP_UP - si * step_dz
        z_riser_bot = max(Z_BOT_UP - 0.10, z_top - step_dz - 0.04)
        add_freitreppe_step(0.0, lv_s, z_riser_bot, z_top, 13.7, step_dv + 0.05, step_idx=si + 1)

    # Flanking sloped sandstone stair side walls & carved balustrades (lu = ±7.20 m, lv = +3.1..+10.5)
    for su in (-1.0, 1.0):
        # Sloped masonry cheek wall underneath balustrade
        p_t0 = rpt(su * 7.20, LV_TOP_UP, Z_TOP_UP)
        p_b0 = rpt(su * 7.20, LV_BOT_UP - 0.4, Z_BOT_UP)
        # Solid cheek wedge
        for sw in (-0.38, +0.38):
            w_t = rpt(su * 7.20 + sw, LV_TOP_UP, Z_TOP_UP)
            w_b = rpt(su * 7.20 + sw, LV_BOT_UP - 0.2, Z_BOT_UP)
            w_t0 = rpt(su * 7.20 + sw, LV_TOP_UP, -1.5)
            w_b0 = rpt(su * 7.20 + sw, LV_BOT_UP - 0.2, -1.5)
            if sw * su > 0:
                mb.add_quad(w_t0, w_b0, w_b, w_t, [(0, 0), (3, 0), (3, 2), (0, 2)], M["sand_rust"])
            else:
                mb.add_quad(w_b0, w_t0, w_t, w_b, [(0, 0), (3, 0), (3, 2), (0, 2)], M["sand_rust"])
        add_balustrade_run(mb, p_t0, p_b0, 1.08, M, spacing=0.50, hero=True)

    # 4 Slim Black Steel Tubular Handrails down the upper Freitreppe (exact ref 02, 04, 13, 32!)
    for hu in (-6.35, -2.15, +2.15, +6.35):
        p_ht = rpt(hu, LV_TOP_UP + 0.15, Z_TOP_UP + 0.92)
        p_hb = rpt(hu, LV_BOT_UP + 0.20, Z_BOT_UP + 0.92)
        mb.add_cyl(p_ht, p_hb, 0.032, 0.032, 6, M["iron_dark"])
        for k in range(5):
            tk = k / 4.0
            pp = p_ht.lerp(p_hb, tk)
            mb.add_cyl(pp - Z_UP * 0.96, pp, 0.026, 0.026, 6, M["iron_dark"])

    # C. BOTH HERO SCULPTED 3D GILDED BRONZE RATHAUSLOEWEN ON THEIR NEWEL PEDESTALS!
    # Standing proudly at the foot of the upper balustraded stair walls (lu = ±7.25 m, lv = +11.15 m, z = 1.26 m)!
    add_hero_rathaus_lion(mb, rpt(+7.25, +11.15, Z_BOT_UP), +1.0, M)  # Left/NE Lion (Preussischer Adler shield!)
    add_hero_rathaus_lion(mb, rpt(-7.25, +11.15, Z_BOT_UP), -1.0, M)  # Right/SW Lion (Hessenloewe shield!)

    # D. LOWER 8 WIDE GRANITE PLATFORM STEPS (OSM WAY 1167319783: lv = +10.6 .. +16.4, z = 0.0 .. 1.26 m!)
    # Extending extra wide on NE (+U) side toward Henschelbrunnen just like ref 03 & 11_rathaus_grundriss.jpg!
    N_LOWER = 8
    LV_LOW_TOP = 10.65
    LV_LOW_BOT = 16.35
    ldv = (LV_LOW_BOT - LV_LOW_TOP) / N_LOWER
    ldz = Z_BOT_UP / N_LOWER
    for si in range(N_LOWER):
        z_t = Z_BOT_UP - si * ldz
        lv_s = LV_LOW_TOP + (si + 0.5) * ldv
        # Step extends from lu = -11.2 - si*0.35 to lu = +26.0 + si*0.45 (creating the authentic asymmetric NE terrace!)
        u_min = -10.8 - si * 0.35
        u_max = +14.8 + si * 0.45
        z_riser_bot = z_t - ldz - 0.04
        add_freitreppe_step(0.5 * (u_min + u_max), lv_s, z_riser_bot, z_t, u_max - u_min, ldv + 0.09, step_idx=30 + si)
    # Solid buried foundation skirt beneath bottom lower step so sloped plaza never leaves a gap
    rbox(0.5 * ((-10.8 - 7 * 0.35) + (14.8 + 7 * 0.45)), LV_LOW_BOT - 0.5 * ldv, -0.65, 0.02, 31.4, ldv + 0.04, M["sand_dark"], 2.4)
    # Lower landing apron directly under lions & upper steps
    add_freitreppe_step(+2.0, +11.1, Z_BOT_UP - 0.25, Z_BOT_UP, 26.2, 2.2, step_idx=25, is_landing=True)
    rbox(+2.0, +11.1, -0.8, Z_BOT_UP - 0.22, 26.0, 2.0, M["sand_rust"], 2.6)
    # Slim lower flight handrails
    for hu in (-6.35, -2.15, +2.15, +6.35):
        p_lt = rpt(hu, LV_LOW_TOP + 0.15, Z_BOT_UP + 0.90)
        p_lb = rpt(hu, LV_LOW_BOT - 0.10, 0.90)
        mb.add_cyl(p_lt, p_lb, 0.030, 0.030, 6, M["iron_dark"])
        for tk in (0.0, 0.5, 1.0):
            pp = p_lt.lerp(p_lb, tk)
            mb.add_cyl(pp - Z_UP * 0.92, pp, 0.024, 0.024, 6, M["iron_dark"])

    # ==========================================================================
    # 5. HENSCHELBRUNNEN (NE Ehrenhof corner, exact OSM lu=+25.73, lv=+10.54, ref 31!)
    # ==========================================================================
    hb_y = samp.height_at(6348.8, -6684.8) + 0.06
    hb = fr.pt(6348.8, -6684.8, hb_y)
    # Stepped white marble platform + paneled square basin (4.6 x 4.6 x 1.15 m) + dark water
    mb.add_box(hb + Z_UP * 0.08, Vector((5.30, 5.30, 0.36)), YAW, M["marble_white"], 2.0)
    mb.add_box(hb + Z_UP * 0.68, Vector((4.60, 4.60, 1.10)), YAW, M["marble_white"], 2.0)
    mb.add_box(hb + Z_UP * 1.12, Vector((4.05, 4.05, 0.24)), YAW, M["water_dark"], 1.5)
    # Molded basin coping rim
    for sr in (-2.22, +2.22):
        mb.add_box(hb + U_VEC * sr + Z_UP * 1.24, Vector((0.36, 4.78, 0.18)), YAW, M["marble_white"], 1.5)
        mb.add_box(hb + V_VEC * sr + Z_UP * 1.24, Vector((4.78, 0.36, 0.18)), YAW, M["marble_white"], 1.5)
    # Central square marble fountain pedestal + 4 bronze lion-head water spouts
    mb.add_box(hb + Z_UP * 1.95, Vector((1.48, 1.48, 1.65)), YAW, M["marble_white"], 1.5)
    mb.add_box(hb + Z_UP * 2.84, Vector((1.68, 1.68, 0.22)), YAW, M["marble_white"], 1.5)
    for sp_dir in (U_VEC, -U_VEC, V_VEC, -V_VEC):
        mb.add_cyl(hb + sp_dir * 0.72 + Z_UP * 1.92, hb + sp_dir * 0.94 + Z_UP * 1.84, 0.06, 0.03, 6, M["copper_pat"])
    # Sculpted standing white marble mother-with-pitcher & two flanking children (ref 31_henschelbrunnen.jpg!)
    mother_prof = [
        (0.00, 0.42), (0.45, 0.36), (0.95, 0.30), (1.35, 0.32),
        (1.68, 0.28), (1.84, 0.14), (2.02, 0.19), (2.18, 0.14), (2.26, 0.03),
    ]
    mb.add_lathe(hb + Z_UP * 2.95, Z_UP, mother_prof, 10, M["marble_white"], smooth=True)
    # Pitcher held on mother's right shoulder & flanking sculpted child figures
    mb.add_uv_sphere(hb + U_VEC * 0.38 + Z_UP * 4.48, 0.18, 0.18, 0.22, YAW, M["marble_white"], rings=6, segs=10)
    for cs, ch_h in ((-0.46, 1.15), (+0.48, 1.05)):
        c_prof = [(0.0, 0.18), (ch_h * 0.55, 0.15), (ch_h * 0.80, 0.12), (ch_h * 0.92, 0.13), (ch_h, 0.03)]
        mb.add_lathe(hb + U_VEC * cs + Z_UP * 2.95, Z_UP, c_prof, 8, M["marble_white"], smooth=True)

    # ==========================================================================
    # 6. TWIN CEREMONIAL FLAGPOLES ON ORNATE SANDSTONE PEDESTALS (ref 12 & 32!)
    #    Left/NE pole: Germany (Black-Red-Gold); Right/SW pole: Hesse/Kassel (Red-White)!
    # ==========================================================================
    for su, uv_flag in ((+1.0, "flag_de"), (-1.0, "flag_he")):
        fx_w = ANCHOR_X + (su * 10.8) * U_VEC.x + (20.8) * V_VEC.x
        fz_w = ANCHOR_Z - ((su * 10.8) * U_VEC.y + (20.8) * V_VEC.y)
        fy_w = samp.height_at(fx_w, fz_w) + 0.05
        fp = fr.pt(fx_w, fz_w, fy_w)
        # Ornate octagonal-stepped grey sandstone pedestal base (exact ref 32_rathaus_2012_639.jpg!)
        ped_prof = [
            (-0.40, 1.12), (0.00, 1.12), (0.35, 1.05), (0.65, 0.82),
            (1.15, 0.72), (1.42, 0.54), (1.72, 0.38), (1.92, 0.24),
        ]
        mb.add_lathe(fp, Z_UP, ped_prof, 8, M["sand_dark"], smooth=False)
        # Tall dark-green ceremonial mast (z = 1.9 -> 16.5 m) + golden ball finial!
        mb.add_cyl(fp + Z_UP * 1.85, fp + Z_UP * 16.2, 0.13, 0.075, 10, M["pole_green"])
        mb.add_uv_sphere(fp + Z_UP * 16.35, 0.15, 0.15, 0.18, YAW, M["gold_lion"], rings=6, segs=10)
        # Graceful gently billowing vertical banner (width 1.45 m, height 6.8 m, 6 vertical wave segments!)
        u0, v0, u1, v1 = rc.HERALDRY_UV[uv_flag]
        f_top = 15.6
        f_bot = 8.6
        n_seg = 6
        b_dir = (U_VEC * (-su * 0.72) + V_VEC * 0.69).normalized()
        for k in range(n_seg):
            t0, t1 = k / n_seg, (k + 1) / n_seg
            z0 = f_top - t0 * (f_top - f_bot)
            z1 = f_top - t1 * (f_top - f_bot)
            w0 = 0.22 * math.sin(t0 * math.pi)
            w1 = 0.22 * math.sin(t1 * math.pi)
            # Double-sided billowing flag strip
            p00 = fp + b_dir * 0.18 + Z_UP * z0
            p01 = fp + b_dir * (1.62 + w0) + Z_UP * z0
            p11 = fp + b_dir * (1.62 + w1) + Z_UP * z1
            p10 = fp + b_dir * 0.18 + Z_UP * z1
            vt0 = v1 - t0 * (v1 - v0)
            vt1 = v1 - t1 * (v1 - v0)
            mb.add_quad(p00, p01, p11, p10, [(u0, vt0), (u1, vt0), (u1, vt1), (u0, vt1)], M["heraldry"], smooth=True)
            mb.add_quad(p01, p00, p10, p11, [(u1, vt0), (u0, vt0), (u0, vt1), (u1, vt1)], M["heraldry"], smooth=True)

    # 3 slim white ceremonial flagpoles near NE Henschelbrunnen side (ref 03 & 12!)
    for fi in range(3):
        lu_f = +21.5 + fi * 3.4
        lv_f = +18.2
        fx_w = ANCHOR_X + lu_f * U_VEC.x + lv_f * V_VEC.x
        fz_w = ANCHOR_Z - (lu_f * U_VEC.y + lv_f * V_VEC.y)
        fp2 = fr.pt(fx_w, fz_w, samp.height_at(fx_w, fz_w) + 0.05)
        mb.add_cyl(fp2, fp2 + Z_UP * 9.8, 0.065, 0.042, 8, M["white_mull"])

    # NE Ehrenhof raised granite terrace wall + black wrought-iron railing + red geranium planter boxes (Street View step_203!)
    rbox(+30.5, +22.2, -0.6, 0.92, 18.2, 0.65, M["sand_rust"], 2.4)
    rbox(+30.5, +22.2, 0.92, 1.08, 18.6, 0.78, M["sand_trim"], 2.0)
    rbox(+30.5, +22.2, 1.88, 1.94, 18.2, 0.08, M["iron_dark"], 1.0)
    rbox(+30.5, +21.75, 1.15, 1.62, 17.6, 0.55, M["foliage_grn"], 1.5)
    rbox(+30.5, +21.75, 1.55, 1.82, 17.4, 0.48, M["geranium_red"], 1.5)
    for rp_u in range(22, 40, 2):
        mb.add_cyl(rpt(float(rp_u), +22.2, 1.08), rpt(float(rp_u), +22.2, 1.92), 0.025, 0.025, 5, M["iron_dark"])

    return rc.export_glb(mb, mats, "Kassel_Rathaus_Main", "kassel_rathaus_main")


if __name__ == "__main__":
    build_rathaus_main()
