#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 33
(Baunatal-Hertingshausen Village Core, Niedenstein & 1931 Hessenturm, Liebenau Diemel Castle):
  1. baunatal_hertingshausen_village_core.glb (radius: 1300)
       (1:1 Ev. Elisabethkirche Hertingshausen matching ref_hertingshausen_kirche.jpg w/ warm coursed
        buff sandstone nave, red-clay gable roof, stepped west stone gable + black/gold clock + rosette,
        distinctive 2-tier overhanging dark-slate ridge belfry turret + spire & attached modern Gemeindehaus;
        Buergerhaus / Gemeinschaftshaus Hertingshausen; NVV Bus Stop Hertingshausen Kirche;
        10 overhanging 3D Hessian Fachwerk farmsteads + ~90 lean HVBG village homes!)
  2. niedenstein_hessenturm_peak.glb (radius: 3000 -- surgical standalone 475m summit tower!)
       (1:1 1931 Hessenturm on Niedensteiner Kopf matching ref_hessenturm.jpg: volcanic basalt rock
        terrace w/ -9m cliff skirt, covered dark-timber hikers shelter porch, clean white-plastered
        square tower shaft, cantilevered dark-timber top observation cabin w/ panoramic windows &
        steel lattice radio/lookout mast crowning the 475m summit!)
  3. niedenstein_chattengau_hessenturm.glb (radius: 1400)
       (Ev. Stadtkirche Niedenstein w/ buttressed sandstone nave, blue/gold clocks & Baroque dark-slate
        Welsche Haube cupola; overhanging 3D Fachwerk Rathaus & Ratskeller Niedenstein w/ ridge clock
        turret; Marktbrunnen; 10 overhanging 3D Fachwerk houses + ~110 lean HVBG Chattengau homes!)
  4. liebenau_diemel_castle_b83.glb (radius: 1800)
       (1:1 Burg & Schloss Liebenau Auf der Burg 1 matching ref_liebenau_burg.jpg w/ warm terracotta-orange
        Herrenhaus palace, white-framed windows & dark shutters, steep dark-slate mansard hipped roof w/
        white dormers, monumental red Buntsandstein gate piers & medieval stone Bergfried ramparts;
        30.3m Gothic Ev. Stadtkirche St. Katharina; Rathaus Liebenau; Marktbrunnen; flanking Buntsandstein
        Diemel bridge cutwater piers & stone parapets clear of live road deck; 10 Fachwerk + ~90 HVBG homes!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave33_v300"
W27_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave27_v300"
W24_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave24_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W19_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave19_v300"
W15_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W27_TEX = os.path.join(W27_DIR, "textures")
W24_TEX = os.path.join(W24_DIR, "textures")
W22_TEX = os.path.join(W22_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
IR_TEX = os.path.join(IR_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W27_DIR, W24_DIR, W22_DIR, W19_DIR, W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave24 as kw24

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
add_lean_town_house = kw24.add_lean_town_house
add_stone_fountain = kw24.add_stone_fountain
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "baunatal_hertingshausen_village_core": (  3630.00,   -565.00),
    "niedenstein_hessenturm_peak":          ( -5595.00,   1960.00),
    "niedenstein_chattengau_hessenturm":    ( -6345.00,   1840.00),
    "liebenau_diemel_castle_b83":           ( -8410.00, -27020.00),
}

# Signage Atlas UV Table (w33_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W33_UV = {
    "buergerhaus":          (4/2048,    1 - 252/1024,  820/2048,  1 - 4/1024),
    "nvv_hertingshausen":   (844/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "clock_black":          (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "hessenturm":           (4/2048,    1 - 520/1024,  1016/2048, 1 - 276/1024),
    "rathaus_niedenstein":  (1040/2048, 1 - 520/1024,  1680/2048, 1 - 276/1024),
    "clock_blue":           (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "ratskeller":           (4/2048,    1 - 768/1024,  820/2048,  1 - 544/1024),
    "elisabethkirche":      (844/2048,  1 - 768/1024,  1680/2048, 1 - 544/1024),
    "burg_liebenau":        (4/2048,    1 - 1016/1024, 1016/2048, 1 - 792/1024),
    "rathaus_liebenau":     (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w33_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W33_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    def face(fd, rvec, mid, use_uv):
        c = center + fd * hd
        p0, p1 = c - rvec * hw - Z_UP * hh, c + rvec * hw - Z_UP * hh
        p2, p3 = c + rvec * hw + Z_UP * hh, c - rvec * hw + Z_UP * hh
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(p0, p1, p2, p3, uvs, mid)

    face(fn, rv, mat_atlas, True)
    face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
    for sr in (-1.0, 1.0):
        ec = center + rv * (sr * hw)
        p0, p1 = ec - fn * hd - Z_UP * hh, ec + fn * hd - Z_UP * hh
        p2, p3 = ec + fn * hd + Z_UP * hh, ec - fn * hd + Z_UP * hh
        ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if sr > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    for su in (-1.0, 1.0):
        ec = center + Z_UP * (su * hh)
        p0, p1 = ec - rv * hw - fn * hd, ec + rv * hw - fn * hd
        p2, p3 = ec + rv * hw + fn * hd, ec - rv * hw + fn * hd
        ab.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if su > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def export_w33_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(OUT_BLEND, f"{file_stem}.blend")
    glb_path = os.path.join(OUT_GAME, f"{file_stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT-W33] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w33_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("stifts_sand", make_pbr_mat(f"{prefix}_StiftsSand", os.path.join(W27_TEX, "w27_stifts_sandstone.jpg"), rough_val=0.88, spec=0.14))
    reg("rubble", make_pbr_mat(f"{prefix}_Rubble", os.path.join(W24_TEX, "w24_basalt_rubble.jpg"), rough_val=0.90, spec=0.14))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w33_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.93, 0.90), roughness=0.72, spec=0.20))
    reg("castle_terra", make_solid_mat(f"{prefix}_CastleTerra", (0.74, 0.34, 0.19), roughness=0.82, spec=0.14))
    reg("shutter_dk", make_solid_mat(f"{prefix}_ShutterDk", (0.20, 0.14, 0.10), roughness=0.74, spec=0.18))
    reg("timber_md", make_solid_mat(f"{prefix}_TimberMd", (0.34, 0.22, 0.13), roughness=0.82, spec=0.14))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.90, 0.90, 0.88), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.15, 0.17, 0.20), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("water", make_solid_mat(f"{prefix}_Water", (0.14, 0.42, 0.54), roughness=0.08, metallic=0.10, spec=0.90))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: baunatal_hertingshausen_village_core.glb (radius: 1300)
# ==============================================================================
def build_hertingshausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["baunatal_hertingshausen_village_core"], tg1)
    mats, M = build_w33_mats("HRT")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. ELISABETHKIRCHE HERTINGSHAUSEN (B112 @ 3528.4, -549.2)
    #    EXACT MATCH TO ref_hertingshausen_kirche.jpg:
    #    - Warm coursed buff/brown ashlar sandstone village nave (16.8 x 9.6 m, -4.0 m skirt)
    #    - Steep red-clay tile gable roof (+7.6 -> +14.2 m)
    #    - Stepped stone west front gable bell-cote pier + black/gold circular clock + round rosette + arched portal
    #    - Distinctive 2-tier overhanging dark-slate ridge belfry turret (Dachreiter) w/ dark louver openings,
    #      flared overhang, steep dark-slate octagonal spire & golden orb/cross (H = 24.5 m)!
    #    - Attached SE modern cream-plaster + stone Gemeindehaus parish hall w/ slanted red-tile shed roof!
    # ------------------------------------------------------------------
    ECX, ECZ = 3528.4, -549.2
    EY = tg1.height_at(ECX, ECZ)
    eyw = -0.192  # Exact HVBG B112 yaw (-11.0 deg): -U = WNW entrance front, +U = ESE choir!
    eu, ev = Vector((math.cos(eyw), math.sin(eyw), 0.0)), Vector((-math.sin(eyw), math.cos(eyw), 0.0))

    def ept(lu, lv, lz):
        return fr.pt(ECX, ECZ, EY) + eu * lu + ev * lv + Z_UP * lz

    def ebox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, ept(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), eyw, mid, uv_sc)

    # Sandstone terrace apron & low stone churchyard retaining wall
    ebox(-0.5, 0.5, -4.0, 0.45, 22.0, 15.0, M["pave"], 4.2)
    ebox(-10.8, 0.5, -3.5, 1.35, 0.75, 14.5, M["wehr_stone"], 2.8)
    ebox(-0.5, -6.8, -3.5, 1.35, 21.0, 0.75, M["wehr_stone"], 2.8)
    # Main coursed buff/brown sandstone village nave (16.8 x 9.6 m, eave 7.6 m, ridge 14.2 m)
    ebox(0.0, 0.0, -4.0, 7.6, 16.8, 9.6, M["sand"], 3.0)
    add_gable_roof(ab, ept(0.0, 0.0, 0.0), eu, ev, 17.5, 10.4, 7.6, 14.2, M["roof_red"], M["sand"], uv_s=3.0)
    # Arched recessed nave windows (4 bays along both flanks) w/ stone sills & dark timber frames
    for sv_s in (-1.0, 1.0):
        for wu in (-5.2, -1.8, +1.6, +5.0):
            ebox(wu, sv_s * 4.86, 2.3, 6.1, 1.55, 0.24, M["frame_w"], 1.4)
            ebox(wu, sv_s * 4.92, 2.5, 5.9, 1.25, 0.20, M["glass_lt"], 1.4)
            ebox(wu, sv_s * 4.96, 2.15, 2.38, 1.85, 0.34, M["sill"], 1.4)
    # West Front Gable (-U = -8.4 m): stepped sandstone buttress pier, arched oak portal, round rosette, BLACK/GOLD CLOCK!
    ebox(-8.55, 0.0, -3.5, 15.2, 1.1, 2.8, M["sand"], 2.6)
    ebox(-8.80, 0.0, 0.4, 3.4, 0.75, 2.2, M["oak_dk"], 1.6)
    ebox(-9.45, 0.0, -0.5, 0.45, 1.4, 3.0, M["sill"], 2.0)  # Entrance stone steps
    ab.add_cyl(ept(-8.95, 0.0, 6.2), ept(-9.18, 0.0, 6.2), 0.72, 0.72, 12, M["sill"])
    ab.add_cyl(ept(-9.12, 0.0, 6.2), ept(-9.24, 0.0, 6.2), 0.56, 0.56, 12, M["glass"])
    add_w33_sign(ab, ept(-9.18, 0.0, 10.2), -eu, 1.9, 1.9, "clock_black", M["atlas"], M["dark"], 0.12)
    add_w33_sign(ab, ept(-11.25, -4.6, 1.55), -eu, 3.2, 0.95, "elisabethkirche", M["atlas"], M["dark"], 0.10)
    # Distinctive 2-Tier Overhanging Dark-Slate Ridge Belfry Turret (Dachreiter, lu=-4.8, H=24.8 m!)
    tp = ept(-4.8, 0.0, 0.0)
    ebox(-4.8, 0.0, 11.4, 15.6, 3.4, 3.4, M["slate"], 2.4)
    ebox(-4.8, 0.0, 15.4, 18.6, 4.0, 4.0, M["slate"], 2.4)  # Flared overhanging bell chamber!
    for fd_l, d_off in [(ev, ev * 2.05), (-ev, -ev * 2.05), (eu, eu * 2.05), (-eu, -eu * 2.05)]:
        add_uv_box(ab, tp + d_off + Z_UP * 17.0, Vector((1.6, 0.18, 1.55)), eyw + (0.0 if abs(fd_l.dot(ev)) > 0.5 else math.pi * 0.5), M["oak_dk"], 1.2)
    add_hip_roof(ab, tp, eu, ev, 4.3, 4.3, 18.6, 20.6, M["slate"], ridge_ratio=0.22, uv_s=2.4)
    ab.add_cyl(tp + Z_UP * 20.2, tp + Z_UP * 24.4, 1.15, 0.10, 8, M["slate"])
    ab.add_cyl(tp + Z_UP * 24.4, tp + Z_UP * 26.2, 0.09, 0.04, 6, M["gold"])
    # Attached Modern Cream-Plaster & Stone Gemeindehaus Parish Hall on SE side (matching ref_hertingshausen_kirche.jpg!)
    ebox(+5.8, -6.2, -3.5, 4.6, 10.6, 7.2, M["cream"], 3.2)
    ebox(+5.8, -9.8, -3.5, 4.6, 10.6, 0.65, M["sand"], 2.8)
    add_gable_roof(ab, ept(+5.8, -6.2, 0.0), eu, ev, 11.2, 7.8, 4.6, 7.2, M["roof_red"], M["cream"], uv_s=3.0)
    ebox(+2.8, -9.95, 1.3, 3.8, 3.6, 0.25, M["glass_lt"], 1.8)

    # ------------------------------------------------------------------
    # 2. BUERGERHAUS / GEMEINSCHAFTSHAUS HERTINGSHAUSEN (B60 @ 3681.8, -653.3 & B132 @ 3714.3, -662.3)
    # ------------------------------------------------------------------
    BCX, BCZ = 3681.8, -653.3
    BY = tg1.height_at(BCX, BCZ)
    byw = -1.964
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))
    bp = fr.pt(BCX, BCZ, BY)
    # Main civic hall + entrance wing (-4.5 m skirt on Hertingshausen slope!)
    add_uv_box(ab, bp + Z_UP * 1.6, Vector((42.0, 26.0, 12.2)), byw, M["cream"], 3.8)
    add_uv_box(ab, bp + Z_UP * (0.5 * (1.4 - 4.5)), Vector((42.4, 26.4, 5.9)), byw, M["plinth"], 3.6)
    add_hip_roof(ab, bp, bu, bv, 43.2, 27.2, 7.7, 13.0, M["roof_red"], ridge_ratio=0.55, uv_s=3.6)
    # Glazed entrance foyer facing Zum Felsengarten (+V / -U)
    for fi in range(-3, 4):
        wp = bp + bu * (fi * 4.6) + bv * 13.1 + Z_UP * 4.2
        add_uv_box(ab, wp, Vector((3.2, 0.24, 4.4)), byw, M["glass_lt"], 2.0)
        add_uv_box(ab, wp - Z_UP * 2.35, Vector((3.4, 0.34, 0.22)), byw, M["sill"], 1.6)
    add_uv_box(ab, bp + bv * 14.8 + Z_UP * 5.6, Vector((14.0, 3.8, 0.32)), byw, M["dark"], 2.2)
    add_w33_sign(ab, bp + bv * 16.8 + Z_UP * 6.4, +bv, 8.4, 2.1, "buergerhaus", M["atlas"], M["dark"], 0.14)
    add_w33_sign(ab, bp - bv * 13.2 + Z_UP * 6.0, -bv, 8.4, 2.1, "buergerhaus", M["atlas"], M["dark"], 0.14)

    # NVV Bus Shelter (H) Hertingshausen Kirche on sidewalk along Guntershaeuser Strasse (clear of live lane!)
    bs_p = fr.terrain_pt(3520.5, -576.0, 0.05)
    bsy = math.radians(-33.0)
    bsu, bsv = Vector((math.cos(bsy), math.sin(bsy), 0.0)), Vector((-math.sin(bsy), math.cos(bsy), 0.0))
    add_uv_box(ab, bs_p - Z_UP * 0.4, Vector((5.8, 2.2, 1.0)), bsy, M["pave"], 2.4)
    add_uv_box(ab, bs_p + Z_UP * 2.65, Vector((4.6, 1.9, 0.12)), bsy, M["dark"], 1.8)
    add_uv_box(ab, bs_p + bsv * 0.85 + Z_UP * 1.4, Vector((4.4, 0.08, 2.3)), bsy, M["glass_lt"], 1.8)
    for sx_p in (-2.0, 2.0):
        ab.add_cyl(bs_p + bsu * sx_p + bsv * 0.8, bs_p + bsu * sx_p + bsv * 0.8 + Z_UP * 2.65, 0.06, 0.06, 6, M["galv"])
        ab.add_cyl(bs_p + bsu * sx_p - bsv * 0.7, bs_p + bsu * sx_p - bsv * 0.7 + Z_UP * 2.65, 0.06, 0.06, 6, M["galv"])
    ab.add_cyl(bs_p + bsu * 3.1, bs_p + bsu * 3.1 + Z_UP * 2.7, 0.06, 0.05, 6, M["galv"])
    add_w33_sign(ab, bs_p + bsu * 3.1 + Z_UP * 3.15, -bsv, 2.1, 0.82, "nvv_hertingshausen", M["atlas"], M["dark"], 0.08, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Farmsteads on exact HVBG footprints in Hertingshausen!
    hero_fw_hrt = [
        (3571.3, -565.9, 16.7, 12.2, -152.5, 6.8, 3.8, M["oak_dk"],  M["white"]),
        (3699.4, -513.0, 17.0, 12.0, -126.8, 8.6, 4.2, M["oak_red"], M["cream"]),
        (3546.3, -583.1, 12.5,  7.9,  -35.9, 8.2, 3.8, M["oak_dk"],  M["ochre"]),
        (3594.2, -644.9, 14.2, 11.8,  -30.1, 8.0, 3.8, M["oak_red"], M["white"]),
        (3566.3, -634.2, 21.0, 12.0,  -34.4, 8.4, 3.8, M["oak_dk"],  M["cream"]),
        (3719.9, -496.8, 20.5, 12.0, -150.8, 8.2, 3.8, M["oak_red"], M["ochre"]),
        (3636.9, -452.7, 21.0, 12.0,  +55.4, 8.8, 4.6, M["oak_dk"],  M["white"]),
        (3598.7, -449.3, 21.0, 12.0,  -89.8, 8.4, 3.8, M["oak_red"], M["cream"]),
        (3505.9, -533.4, 15.3,  7.0, -121.9, 8.0, 3.8, M["oak_dk"],  M["white"]),
        (3503.1, -576.5, 12.3,  8.4,  +46.6, 8.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hrt:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Hertingshausen HVBG village blocks inside tight mask [3455..3810, -720..-405]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (3455.0 <= bcx <= 3810.0 and -720.0 <= bcz <= -405.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (ECX, ECZ, 24.0), (BCX, BCZ, 38.0), (3520.5, -576.0, 8.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_hrt):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 75.0:
            continue
        add_lean_town_house(ab, fr, tg1, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HRT] Built 1:1 Elisabethkirche + Gemeindehaus + Buergerhaus + NVV stop + 10 Fachwerk + {built} village blocks", flush=True)
    return export_w33_glb(ab, mats, "Baunatal_Hertingshausen_Village", "baunatal_hertingshausen_village_core")


# ==============================================================================
# SECTOR 2 (Surgical Standalone Peak!): niedenstein_hessenturm_peak.glb (radius: 3000)
# ==============================================================================
def build_hessenturm_peak(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["niedenstein_hessenturm_peak"], tg2)
    mats, M = build_w33_mats("HST")
    ab = ArchBuilder()

    # 1:1 1931 HESSENTURM ON 475 m NIEDENSTEINER KOPF (B0 @ -5595.2, 1960.3, ref_hessenturm.jpg!)
    HX, HZ = -5595.2, 1960.3
    HY = tg2.height_at(HX, HZ)
    hyw = 2.761  # Exact HVBG B0 yaw
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))
    hp = fr.pt(HX, HZ, HY)

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.0):
        add_uv_box(ab, hp + hu * lu + hv * lv + Z_UP * (0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Volcanic basalt summit terrace + deep -9.0 m rock foundation skirt!
    hbox(0.0, 0.0, -9.0, 0.85, 16.0, 16.0, M["rubble"], 3.4)
    hbox(0.0, 0.0, 0.80, 1.05, 13.8, 13.8, M["pave"], 3.2)
    # Stone approach steps on west/south side
    for si in range(4):
        hbox(0.0, -7.8 - si * 0.75, -2.0, 0.85 - si * 0.22, 4.4, 0.80, M["plinth"], 2.2)

    # Covered Dark-Timber Hikers Shelter Porch (Schutzhuette) wrapping the tower base (+1.0 -> +4.2 m)
    hbox(0.0, 0.0, 1.0, 4.1, 7.6, 7.6, M["timber_md"], 2.6)
    hbox(0.0, 0.0, 4.05, 4.45, 11.4, 11.4, M["slate"], 3.0)  # Wide overhanging shelter canopy roof!
    for su in (-5.1, 0.0, 5.1):
        for sv in (-5.1, 0.0, 5.1):
            if abs(su) < 4.0 and abs(sv) < 4.0:
                continue
            hbox(su, sv, 1.0, 4.1, 0.28, 0.28, M["oak_dk"], 1.4)
    # Recessed wooden entrance door & picnic benches under shelter eaves
    hbox(0.0, -3.85, 1.05, 3.35, 1.5, 0.22, M["oak_dk"], 1.4)
    hbox(-3.2, -4.4, 1.05, 1.55, 2.2, 0.52, M["timber_md"], 1.4)
    hbox(+3.2, -4.4, 1.05, 1.55, 2.2, 0.52, M["timber_md"], 1.4)

    # Tall Clean White-Plastered Square Concrete/Stone Tower Shaft (6.0 x 6.0 m, +4.2 -> +17.2 m!)
    hbox(0.0, 0.0, 4.2, 17.2, 6.0, 6.0, M["white"], 3.2)
    # Staggered recessed square staircase windows on all 4 shaft faces
    for wz, woff in ((6.8, -1.2), (9.4, +1.2), (12.0, -1.2), (14.6, +1.2)):
        hbox(woff, -3.04, wz - 0.52, wz + 0.52, 0.95, 0.16, M["dark"], 1.2)
        hbox(woff, -3.07, wz - 0.42, wz + 0.42, 0.78, 0.12, M["glass"], 1.2)
        hbox(-woff, +3.04, wz - 0.52, wz + 0.52, 0.95, 0.16, M["dark"], 1.2)
        hbox(-woff, +3.07, wz - 0.42, wz + 0.42, 0.78, 0.12, M["glass"], 1.2)
        hbox(+3.04, woff, wz - 0.52, wz + 0.52, 0.16, 0.95, M["dark"], 1.2)
        hbox(-3.04, -woff, wz - 0.52, wz + 0.52, 0.16, 0.95, M["dark"], 1.2)

    # Crisp HESSENTURM 1931 * NIEDENSTEINER KOPF 475 m NN plaques (two sides!)
    add_w33_sign(ab, hp - hv * 3.12 + Z_UP * 5.6, -hv, 4.6, 1.15, "hessenturm", M["atlas"], M["oak_dk"], 0.10)
    add_w33_sign(ab, hp + hv * 3.12 + Z_UP * 5.6, +hv, 4.6, 1.15, "hessenturm", M["atlas"], M["oak_dk"], 0.10)

    # Cantilevered Dark-Timber-Clad Top Observation Cabin (+17.2 -> +20.2 m) matching ref_hessenturm.jpg 1:1!
    hbox(0.0, 0.0, 17.0, 17.4, 6.8, 6.8, M["oak_dk"], 2.4)   # Cantilever corbel beam collar
    hbox(0.0, 0.0, 17.4, 20.1, 7.2, 7.2, M["timber_md"], 2.4)
    # Continuous wrap-around panoramic lookout windows w/ dark mullions!
    for sv_s in (-1.0, 1.0):
        hbox(0.0, sv_s * 3.64, 18.2, 19.65, 6.4, 0.16, M["glass_lt"], 2.0)
        for mu_x in (-2.1, 0.0, +2.1):
            hbox(mu_x, sv_s * 3.68, 18.15, 19.70, 0.16, 0.18, M["oak_dk"], 1.0)
    for su_s in (-1.0, 1.0):
        hbox(su_s * 3.64, 0.0, 18.2, 19.65, 0.16, 6.4, M["glass_lt"], 2.0)
        for mv_y in (-2.1, 0.0, +2.1):
            hbox(su_s * 3.68, mv_y, 18.15, 19.70, 0.18, 0.16, M["oak_dk"], 1.0)
    # Overhanging flat observation roof eaves (+20.1 -> +20.6 m)
    hbox(0.0, 0.0, 20.1, 20.55, 8.4, 8.4, M["slate"], 2.6)
    hbox(0.0, 0.0, 20.55, 20.85, 7.6, 7.6, M["dark"], 2.4)

    # Iconic Galvanized Steel Lattice Radio & Observation Mast crowning the flat roof (+20.8 -> +29.5 m!)
    for leg_u, leg_v in ((-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85)):
        p_bot = hp + hu * leg_u + hv * leg_v + Z_UP * 20.8
        p_top = hp + hu * (leg_u * 0.25) + hv * (leg_v * 0.25) + Z_UP * 27.6
        ab.add_cyl(p_bot, p_top, 0.07, 0.05, 6, M["galv"])
    for hz_b, rad_b in ((22.4, 0.72), (24.2, 0.56), (26.0, 0.40), (27.5, 0.28)):
        hbox(0.0, 0.0, hz_b - 0.06, hz_b + 0.06, rad_b * 2.1, rad_b * 2.1, M["galv"], 1.2)
    ab.add_cyl(hp + Z_UP * 20.8, hp + Z_UP * 30.2, 0.10, 0.04, 8, M["galv"])
    # Cross-arms & radio dipole antennas at top
    hbox(0.0, 0.0, 28.4, 28.52, 2.8, 0.10, M["galv"], 1.0)
    hbox(0.0, 0.0, 29.1, 29.22, 0.10, 2.2, M["galv"], 1.0)

    print("[HST] Built 1:1 1931 Hessenturm on 475m Niedensteiner Kopf (basalt terrace + shelter + white shaft + timber cabin + lattice mast)", flush=True)
    return export_w33_glb(ab, mats, "Niedenstein_Hessenturm_Peak", "niedenstein_hessenturm_peak")


# ==============================================================================
# SECTOR 3: niedenstein_chattengau_hessenturm.glb (radius: 1400)
# ==============================================================================
def build_niedenstein_town(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["niedenstein_chattengau_hessenturm"], tg3)
    mats, M = build_w33_mats("NDN")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. EV. STADTKIRCHE NIEDENSTEIN (B123 @ -6356.8, 1820.9, Am Kirchplatz 4)
    #    Medieval sandstone hall nave + massive square west tower w/ blue/gold clocks
    #    & multi-tier Baroque dark-slate Welsche Haube cupola + open lantern (H = 38.5 m)!
    # ------------------------------------------------------------------
    NCX, NCZ = -6356.8, 1820.9
    NY = tg3.height_at(NCX, NCZ)
    nyw = 3.069 - math.pi  # -0.072 rad: +U = East (Choir), -U = West (Tower)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))

    def npt(lu, lv, lz):
        return fr.pt(NCX, NCZ, NY) + nu * lu + nv * lv + Z_UP * lz

    def nbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, npt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), nyw, mid, uv_sc)

    # Churchyard terraced stone retaining wall
    nbox(0.0, 0.0, -4.5, 0.45, 31.0, 17.5, M["pave"], 4.4)
    # Hall Nave (+2.0 m -> +14.0 m) w/ steep red-clay tile gable roof & sandstone buttresses
    nbox(+2.0, 0.0, -4.5, 12.2, 20.5, 11.4, M["wehr_stone"], 3.4)
    add_gable_roof(ab, npt(+2.0, 0.0, 0.0), nu, nv, 21.2, 12.2, 12.2, 20.6, M["roof_red"], M["wehr_stone"], uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-4.5, +1.5, +7.5):
            nbox(wu, sv_s * 5.76, 3.0, 10.2, 1.9, 0.26, M["frame_w"], 1.6)
            nbox(wu, sv_s * 5.82, 3.2, 10.0, 1.55, 0.22, M["glass"], 1.6)
            nbox(wu + 3.0, sv_s * 6.18, -4.5, 11.4, 1.05, 1.15, M["sand"], 2.4)
    # Massive Medieval Sandstone West Tower (lu=-10.2, H=38.8 m!) w/ Baroque Dark-Slate Welsche Haube!
    ntw = npt(-10.2, 0.0, 0.0)
    nbox(-10.2, 0.0, -4.5, 22.8, 8.6, 8.6, M["wehr_stone"], 3.4)
    nbox(-10.2, 0.0, 22.6, 23.6, 9.3, 9.3, M["sand"], 2.8)
    for fd, off in [(nv, nv * 4.42), (-nv, -nv * 4.42), (nu, nu * 4.42), (-nu, -nu * 4.42)]:
        add_w33_sign(ab, ntw + off + Z_UP * 18.8, fd, 2.3, 2.3, "clock_blue", M["atlas"], M["dark"], 0.14)
    # Baroque Bell Dome + Open Lantern + Golden Spire (+23.6 -> +38.8 m)
    add_hip_roof(ab, ntw, nu, nv, 8.8, 8.8, 23.6, 28.6, M["slate"], ridge_ratio=0.22, uv_s=2.8)
    ab.add_cyl(ntw + Z_UP * 28.2, ntw + Z_UP * 32.0, 2.15, 2.15, 8, M["dark"])
    for ci in range(8):
        ang = 2.0 * math.pi * ci / 8.0
        pp = ntw + Vector((2.28 * math.cos(ang), 2.28 * math.sin(ang), 28.2))
        ab.add_cyl(pp, pp + Z_UP * 3.8, 0.16, 0.14, 6, M["sand"])
    ab.add_cyl(ntw + Z_UP * 31.8, ntw + Z_UP * 36.8, 2.45, 0.14, 8, M["slate"])
    ab.add_cyl(ntw + Z_UP * 36.6, ntw + Z_UP * 39.4, 0.09, 0.04, 6, M["gold"])

    # ------------------------------------------------------------------
    # 2. RATHAUS & RATSKELLER NIEDENSTEIN (B81 @ -6362.6, 1855.1 & B21 @ -6350.1, 1856.3) + MARKTBRUNNEN!
    # ------------------------------------------------------------------
    RX1, RZ1 = -6362.6, 1855.1
    ry1 = 1.603
    rv1 = Vector((-math.sin(ry1), math.cos(ry1), 0.0))
    add_3d_fachwerk_house(ab, fr, tg3, RX1, RZ1, 16.2, 14.2, ry1, 10.6, 5.2, M, M["oak_red"], M["cream"], barn_door=True)
    rb1 = fr.pt(RX1, RZ1, tg3.height_at(RX1, RZ1))
    ab.add_cyl(rb1 + Z_UP * 14.8, rb1 + Z_UP * 18.4, 1.45, 1.30, 8, M["slate"])
    ab.add_cyl(rb1 + Z_UP * 18.4, rb1 + Z_UP * 21.6, 1.55, 0.12, 8, M["copper_tq"])
    add_w33_sign(ab, rb1 + rv1 * 7.45 + Z_UP * 7.4, +rv1, 7.6, 2.0, "rathaus_niedenstein", M["atlas"], M["oak_red"], 0.14)
    add_w33_sign(ab, rb1 - rv1 * 7.45 + Z_UP * 7.4, -rv1, 7.6, 2.0, "rathaus_niedenstein", M["atlas"], M["oak_red"], 0.14)

    RX2, RZ2 = -6350.1, 1856.3
    ry2 = 1.588
    rv2 = Vector((-math.sin(ry2), math.cos(ry2), 0.0))
    add_3d_fachwerk_house(ab, fr, tg3, RX2, RZ2, 14.6, 9.6, ry2, 9.8, 4.6, M, M["oak_dk"], M["ochre"], barn_door=True)
    rb2 = fr.pt(RX2, RZ2, tg3.height_at(RX2, RZ2))
    add_w33_sign(ab, rb2 - rv2 * 5.15 + Z_UP * 6.8, -rv2, 6.8, 1.75, "ratskeller", M["atlas"], M["oak_dk"], 0.12)
    add_w33_sign(ab, rb2 + rv2 * 5.15 + Z_UP * 6.8, +rv2, 6.8, 1.75, "ratskeller", M["atlas"], M["oak_dk"], 0.12)

    # Octagonal Sandstone Marktbrunnen right on Am Kirchplatz between Stadtkirche & Ratskeller!
    add_stone_fountain(ab, fr.terrain_pt(-6346.0, 1839.5, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.1)

    # 10 Overhanging 3D Hessian Fachwerk Houses on exact HVBG footprints along Hauptstrasse & Oberstrasse!
    hero_fw_ndn = [
        (-6355.7, 1884.9, 15.5, 10.5,  -95.6, 8.8, 4.0, M["oak_dk"],  M["white"]),
        (-6384.0, 1815.1, 14.1, 11.1,  +93.3, 7.8, 4.6, M["oak_red"], M["cream"]),
        (-6357.1, 1791.6, 19.0, 11.5,  +15.1, 7.6, 3.8, M["oak_dk"],  M["ochre"]),
        (-6302.7, 1808.4, 17.0, 12.2,  +78.5, 9.0, 3.8, M["oak_red"], M["white"]),
        (-6392.7, 1851.1, 16.6,  9.6,  +98.3, 9.0, 4.2, M["oak_dk"],  M["cream"]),
        (-6322.3, 1784.4, 13.2,  8.0, +166.5, 8.8, 4.2, M["oak_red"], M["ochre"]),
        (-6380.1, 1792.6, 10.8,  9.6, -176.8, 7.4, 4.8, M["oak_dk"],  M["white"]),
        (-6405.2, 1879.4, 17.2, 12.2,  +97.6, 9.0, 3.8, M["oak_red"], M["cream"]),
        (-6422.3, 1848.1, 18.8,  7.2,  -73.6, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (-6406.3, 1790.0, 17.7, 12.2, -176.1, 8.8, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ndn:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Niedenstein HVBG blocks inside tight mask [-6585..-6100, 1695..1985]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-6585.0 <= bcx <= -6100.0 and 1695.0 <= bcz <= 1985.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (NCX, NCZ, 23.0), (RX1, RZ1, 15.0), (RX2, RZ2, 13.0), (-6346.0, 1839.5, 7.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_ndn):
            continue
        if b["len"] * b["wid"] < 48.0 or b["len"] > 75.0:
            continue
        add_lean_town_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NDN] Built Stadtkirche Niedenstein + Rathaus & Ratskeller + Marktbrunnen + 10 Fachwerk + {built} town blocks", flush=True)
    return export_w33_glb(ab, mats, "Niedenstein_Chattengau_Town", "niedenstein_chattengau_hessenturm")


# ==============================================================================
# SECTOR 4: liebenau_diemel_castle_b83.glb (radius: 1800)
# ==============================================================================
def build_liebenau(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["liebenau_diemel_castle_b83"], tg4)
    mats, M = build_w33_mats("LBN")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 BURG & SCHLOSS LIEBENAU (B24 @ -8489.9, -27042.6, Auf der Burg 1)
    #    EXACT MATCH TO ref_liebenau_burg.jpg:
    #    - Warm terracotta-orange plastered 17th-c. Herrenhaus palace (26 x 15 m, -6.5 m foundation skirt)
    #    - White-framed recessed multi-pane windows flanked by dark-brown wooden shutters!
    #    - Steep dark-slate mansard hipped roof w/ white-framed dormers & tall stone chimneys!
    #    - Monumental red Buntsandstein & grey limestone courtyard wall w/ square gate piers & ball finials!
    #    - Flanking medieval stone Bergfried castle tower (H = 26.5 m) & stone ramparts overlooking Diemel!
    # ------------------------------------------------------------------
    LCX, LCZ = -8489.9, -27042.6
    LY = tg4.height_at(LCX, LCZ)
    lyw = 2.913 - math.pi  # -0.229 rad (exact B24 footprint orientation!)
    lu_v, lv_v = Vector((math.cos(lyw), math.sin(lyw), 0.0)), Vector((-math.sin(lyw), math.cos(lyw), 0.0))

    def lpt(lu, lv, lz):
        return fr.pt(LCX, LCZ, LY) + lu_v * lu + lv_v * lv + Z_UP * lz

    def lbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, lpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), lyw, mid, uv_sc)

    # Castle terrace plinth & stone ramparts (-6.5 m foundation skirt!)
    lbox(-1.5, 0.0, -6.5, 0.55, 38.0, 26.0, M["wehr_stone"], 3.8)
    # Main 17th-c. Terracotta-Orange Herrenhaus Palace (26.0 x 14.8 m, eave 9.2 m)
    lbox(0.0, 0.0, -4.5, 1.8, 26.4, 15.2, M["plinth"], 3.4)
    lbox(0.0, 0.0, 1.8, 9.2, 26.0, 14.8, M["castle_terra"], 3.4)
    # Two-tier steep dark-slate mansard hipped roof (+9.2 -> +17.2 m!)
    add_hip_roof(ab, lpt(0.0, 0.0, 0.0), lu_v, lv_v, 27.0, 15.8, 9.2, 13.8, M["slate"], ridge_ratio=0.68, uv_s=3.2)
    add_hip_roof(ab, lpt(0.0, 0.0, 0.0), lu_v, lv_v, 20.6, 10.6, 13.6, 17.2, M["slate"], ridge_ratio=0.58, uv_s=3.2)
    # Twin tall stone chimneys crowning the mansard ridge
    for cu in (-6.5, +6.5):
        lbox(cu, 0.0, 15.2, 19.6, 1.25, 1.15, M["wehr_stone"], 2.0)
        lbox(cu, 0.0, 19.5, 19.8, 1.50, 1.40, M["sill"], 1.8)
    # White-framed windows w/ dark-brown wooden shutters on both palace facades + roof dormers!
    for sv_s in (-1.0, 1.0):
        for wu in (-9.6, -4.8, 0.0, +4.8, +9.6):
            for wz in (3.6, 6.8):
                lbox(wu, sv_s * 7.46, wz - 0.95, wz + 0.95, 1.45, 0.20, M["frame_w"], 1.4)
                lbox(wu, sv_s * 7.52, wz - 0.78, wz + 0.78, 1.15, 0.16, M["glass_lt"], 1.4)
                lbox(wu - 1.02, sv_s * 7.50, wz - 0.95, wz + 0.95, 0.54, 0.14, M["shutter_dk"], 1.2)
                lbox(wu + 1.02, sv_s * 7.50, wz - 0.95, wz + 0.95, 0.54, 0.14, M["shutter_dk"], 1.2)
        for du in (-7.2, 0.0, +7.2):
            lbox(du, sv_s * 6.2, 10.2, 12.6, 2.2, 2.2, M["white"], 2.0)
            lbox(du, sv_s * 7.34, 10.6, 12.2, 1.4, 0.18, M["glass_lt"], 1.4)
            add_gable_roof(ab, lpt(du, sv_s * 6.2, 0.0), lv_v * sv_s, lu_v, 2.5, 2.6, 12.6, 13.7, M["slate"], M["white"], uv_s=2.0)
    # Monumental Red Buntsandstein & Limestone Gate Wall & Gate Piers along Auf der Burg (east entrance side, +U = +18 m!)
    lbox(+18.2, +6.6, -3.5, 2.8, 1.2, 10.5, M["bunt_sand"], 2.8)
    lbox(+18.2, -6.6, -3.5, 2.8, 1.2, 10.5, M["bunt_sand"], 2.8)
    for gv_p in (-2.4, +2.4):
        lbox(+18.2, gv_p, -3.5, 4.1, 1.45, 1.45, M["bunt_sand"], 2.4)
        lbox(+18.2, gv_p, 4.05, 4.45, 1.75, 1.75, M["sand"], 2.0)
        ab.add_cyl(lpt(+18.2, gv_p, 4.45), lpt(+18.2, gv_p, 5.25), 0.48, 0.22, 10, M["sand"])
    add_w33_sign(ab, lpt(+18.92, -6.6, 1.85), +lu_v, 5.4, 1.35, "burg_liebenau", M["atlas"], M["bunt_sand"], 0.12)
    # Flanking 13th-century Medieval Stone Bergfried Keep Tower on NW castle corner (lu=-15.2, lv=+7.2, H=26.8 m!)
    kb_p = lpt(-15.2, +7.2, 0.0)
    ab.add_cyl(kb_p - Z_UP * 7.0, kb_p + Z_UP * 18.8, 4.2, 3.85, 14, M["wehr_stone"])
    ab.add_cyl(kb_p + Z_UP * 18.6, kb_p + Z_UP * 19.6, 4.35, 4.35, 14, M["bunt_sand"])
    ab.add_cyl(kb_p + Z_UP * 19.5, kb_p + Z_UP * 26.8, 4.25, 0.18, 14, M["slate"])
    ab.add_cyl(kb_p + Z_UP * 26.6, kb_p + Z_UP * 28.6, 0.09, 0.04, 6, M["gold"])

    # ------------------------------------------------------------------
    # 2. 30.3 m GOTHIC EV. STADTKIRCHE ST. KATHARINA LIEBENAU (B64 @ -8423.6, -27018.0)
    # ------------------------------------------------------------------
    KCX, KCZ = -8423.6, -27018.0
    KY = tg4.height_at(KCX, KCZ)
    kyw = -0.457  # Exact HVBG B64 orientation!
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(+3.0, 0.0, -4.5, 13.4, 22.8, 11.8, M["wehr_stone"], 3.4)
    add_gable_roof(ab, kpt(+3.0, 0.0, 0.0), ku, kv, 23.4, 12.6, 13.4, 22.0, M["roof_red"], M["wehr_stone"], uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-4.2, +1.8, +7.8, +12.2):
            kbox(wu, sv_s * 5.96, 3.0, 11.2, 1.85, 0.26, M["frame_w"], 1.6)
            kbox(wu, sv_s * 6.02, 3.2, 11.0, 1.50, 0.22, M["glass"], 1.6)
            kbox(wu + 2.8, sv_s * 6.38, -4.5, 12.4, 1.05, 1.15, M["bunt_sand"], 2.4)
    # Massive Square Medieval West Tower (lu=-10.8, H=43.8 m!) w/ Blue/Gold Clocks & Steep Octagonal Slate Spire
    ktw = kpt(-10.8, 0.0, 0.0)
    kbox(-10.8, 0.0, -4.5, 24.0, 9.2, 9.2, M["wehr_stone"], 3.4)
    kbox(-10.8, 0.0, 23.8, 24.8, 9.9, 9.9, M["bunt_sand"], 2.8)
    for fd, off in [(kv, kv * 4.72), (-kv, -kv * 4.72), (ku, ku * 4.72), (-ku, -ku * 4.72)]:
        add_w33_sign(ab, ktw + off + Z_UP * 19.6, fd, 2.4, 2.4, "clock_blue", M["atlas"], M["dark"], 0.14)
    add_hip_roof(ab, ktw, ku, kv, 9.2, 9.2, 24.8, 28.4, M["slate"], ridge_ratio=0.25, uv_s=3.0)
    ab.add_cyl(ktw + Z_UP * 28.0, ktw + Z_UP * 43.2, 2.65, 0.14, 8, M["slate"])
    ab.add_cyl(ktw + Z_UP * 43.0, ktw + Z_UP * 46.2, 0.09, 0.04, 6, M["gold"])

    # ------------------------------------------------------------------
    # 3. RATHAUS LIEBENAU (B3 @ -8367.1, -27006.2) + MARKTBRUNNEN + DIEMEL BRIDGE PIERS (Clear of live road!)
    # ------------------------------------------------------------------
    RLX, RLZ = -8367.1, -27006.2
    rly = -0.389
    rlv = Vector((-math.sin(rly), math.cos(rly), 0.0))
    add_3d_fachwerk_house(ab, fr, tg4, RLX, RLZ, 20.6, 13.2, rly, 11.2, 5.2, M, M["oak_dk"], M["cream"], barn_door=True)
    rlb = fr.pt(RLX, RLZ, tg4.height_at(RLX, RLZ))
    ab.add_cyl(rlb + Z_UP * 15.6, rlb + Z_UP * 19.4, 1.45, 1.30, 8, M["slate"])
    ab.add_cyl(rlb + Z_UP * 19.4, rlb + Z_UP * 22.8, 1.55, 0.12, 8, M["copper_tq"])
    add_w33_sign(ab, rlb + rlv * 6.95 + Z_UP * 7.6, +rlv, 8.6, 2.1, "rathaus_liebenau", M["atlas"], M["dark"], 0.14)
    add_w33_sign(ab, rlb - rlv * 6.95 + Z_UP * 7.6, -rlv, 8.6, 2.1, "rathaus_liebenau", M["atlas"], M["dark"], 0.14)
    add_stone_fountain(ab, fr.terrain_pt(-8396.0, -27005.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.1)

    # Historic Red Buntsandstein Bridge Parapets & Cutwater Piers flanking Alter Steinweg at (-8334, -26901)
    # Strictly +/- 5.4 m laterally outside the live asphalt carriageway (ZERO obstruction of traffic!)
    bx, bz = -8334.0, -26901.0
    by_r = tg4.height_at(bx, bz)
    # Alter Steinweg direction: (-8328.5, -26891.7) -> (-8340.0, -26912.7) => dx=-11.5, dz=-21.0 => Blender dy=+21.0
    br_yw = math.atan2(+21.0, -11.5)
    bru = Vector((math.cos(br_yw), math.sin(br_yw), 0.0))
    brv = Vector((-math.sin(br_yw), math.cos(br_yw), 0.0))
    brp = fr.pt(bx, bz, by_r)
    for side in (-1.0, 1.0):
        # Flanking red-sandstone bridge parapet wall + stone cap (+/- 5.4 m from road centerline)
        wp = brp + brv * (side * 5.4)
        add_uv_box(ab, wp + Z_UP * (-2.2), Vector((24.0, 0.72, 7.0)), br_yw, M["bunt_sand"], 3.0)
        add_uv_box(ab, wp + Z_UP * 1.42, Vector((24.4, 0.92, 0.24)), br_yw, M["sand"], 2.4)
        # 3 heavy triangular stone cutwater piers descending -6.0 m into channel
        for pu in (-8.5, 0.0, +8.5):
            pp = wp + bru * pu + brv * (side * 0.65)
            add_uv_box(ab, pp - Z_UP * 2.4, Vector((2.2, 1.6, 7.2)), br_yw, M["bunt_sand"], 2.6)
            add_uv_box(ab, pp + Z_UP * 1.32, Vector((2.5, 1.9, 0.30)), br_yw, M["sand"], 2.0)

    # 10 Overhanging 3D Hessian Fachwerk Houses on exact HVBG footprints in Liebenau!
    hero_fw_lbn = [
        (-8381.3, -27028.9, 21.5, 12.2, -113.8, 9.0, 3.8, M["oak_dk"],  M["white"]),
        (-8409.9, -26990.5, 19.2, 10.1,  -19.6, 8.8, 3.8, M["oak_red"], M["cream"]),
        (-8432.0, -27043.0, 12.2,  7.3,  -25.2, 8.2, 3.8, M["oak_dk"],  M["ochre"]),
        (-8359.1, -27029.9, 20.0,  6.3,  -20.1, 6.6, 4.2, M["oak_red"], M["white"]),
        (-8464.2, -26989.5, 21.5, 10.3,  +73.0, 7.2, 4.6, M["oak_dk"],  M["cream"]),
        (-8381.7, -27080.9, 11.8,  6.8,  +69.2, 8.8, 3.8, M["oak_red"], M["ochre"]),
        (-8353.3, -26977.0, 21.5, 12.2, +156.1, 8.6, 4.0, M["oak_dk"],  M["white"]),
        (-8325.7, -27018.9, 14.3, 11.8,  +70.6, 8.8, 3.8, M["oak_red"], M["cream"]),
        (-8362.8, -26934.9, 10.5,  9.2,  +64.2, 8.6, 3.8, M["oak_dk"],  M["white"]),
        (-8329.3, -27097.0, 12.1, 10.2,  +74.3, 9.0, 5.0, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_lbn:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Liebenau HVBG blocks inside tight mask [-8580..-8235, -27170..-26870]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-8580.0 <= bcx <= -8235.0 and -27170.0 <= bcz <= -26870.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (LCX, LCZ, 28.0), (KCX, KCZ, 24.0), (RLX, RLZ, 17.0), (-8396.0, -27005.0, 7.0), (bx, bz, 18.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 11.5 for (hx, hz, *_) in hero_fw_lbn):
            continue
        if b["len"] * b["wid"] < 45.0 or b["len"] > 75.0:
            continue
        add_lean_town_house(ab, fr, tg4, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[LBN] Built 1:1 Burg/Schloss Liebenau + 44m St. Katharina + Rathaus + Diemel piers + 10 Fachwerk + {built} town blocks", flush=True)
    return export_w33_glb(ab, mats, "Liebenau_Diemel_Castle_B83", "liebenau_diemel_castle_b83")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave33_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hertingshausen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hessenturm.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_niedenstein.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_liebenau.json"))

    results = {}
    results["baunatal_hertingshausen_village_core"] = build_hertingshausen(scene["hertingshausen"], tg1)
    results["niedenstein_hessenturm_peak"]          = build_hessenturm_peak(scene["hessenturm"], tg2)
    results["niedenstein_chattengau_hessenturm"]    = build_niedenstein_town(scene["niedenstein"], tg3)
    results["liebenau_diemel_castle_b83"]           = build_liebenau(scene["liebenau"], tg4)

    print("\n=== WAVE 33 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
