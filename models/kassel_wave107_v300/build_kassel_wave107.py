#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for GRAND MILESTONE Wave 107 (500-Landmark Wave!):
4 Uncovered North Hesse Heritage Mega-Tiles (3.04-4.17 km clear of ALL 492+ landmarks!):
  1. homberg_allmuthshausen_kirche.glb (radius: 2000)
       (1:1 12th-c. Romanesque + 1781 Fachwerk Ev. Kirche Allmuthshausen matching ref_allmuthshausen_0/hr1.jpg:
        warm Buntsandstein rubble nave w/ dressed red-sandstone quoins, blocked Romanesque arch niche,
        1781 east timber-framed extension, bright orange-red Satteldach gable roof w/ dark-slate west gable
        & tiny white 4-pane gable window, iconic stepped dark-slate west Dachreiter -> octagonal belfry w/
        dark louvers -> low flattened curved slate Flachhaube dome, golden orb & weathercock!)
  2. schenklengsfeld_malkomes_kapelle.glb (radius: 2000)
       (1:1 1734 Crimson-Red 3D Fachwerkkapelle Malkomes matching ref_malkomes_hr0/hr1.jpg:
        coursed pink-red Buntsandstein plinth w/ wooden park bench & dark street bin, 2-story vivid crimson-red
        3D Fachwerk jewel-box chapel w/ overhanging Geschossgesims, diagonal corner braces, 2x2 white 4-pane
        windows & twin authentic 1734 Baroque calligraphy inscription plaques, bright orange-red gable roof,
        tall centered octagonal dark-slate Dachreiter w/ VIVID CRIMSON-RED horizontal louver slats & flared
        octagonal spire + adjacent Am Berg red-brick Fachwerkscheune & L 3171 verge sign!)
  3. bebra_blankenheim_kloster_1229.glb (radius: 2200)
       (1:1 1229 Augustinian Nunnery KLOSTER BLANKENHEIM matching ref_blankenheim_kloster.jpg & ref_blankenheim_kirche.jpg:
        monumental cruciform Romanesque/Early Gothic Buntsandstein abbey church (Choir + Transepts) w/ steep
        intersecting bright orange-red gable roofs, pierced cruciform cross vents in gables, east circular oculus,
        pointed Gothic stepped red-sandstone west portal w/ carved cross tympanum, dark-slate south vestry annex,
        signature TERRACOTTA-RED TILED crossing Dachreiter w/ dark louvers & flared red-tile pyramid spire,
        PLUS attached historic Klosterhaus w/ slate-shingled upper story, central cross-gable dormer, timbered
        entrance porch & arched multi-pane conservatory connector + Baroque Domaene Gutshaus!)
  4. gilserberg_lischeid_dorfkirche.glb (radius: 2100)
       (1:1 1855 Rundbogenstil Dorfkirche Lischeid by Landbaumeister Selig matching ref_lischeid_0.jpg & portal:
        warm dressed ochre-red Buntsandstein ashlar hall church on heavy molded plinth above dark street wall
        along Lischeider Strasse (B 3), 3 tall slender round-arched white-grid windows per flank, temple-like
        SW entrance gable w/ stepped triple-molded semicircular portal, dark bronze double relief doors & radial
        spoked fanlight, flanked by 2 tall round-arched windows & crowned by iconic carved sandstone blind-arch
        cross niche (Kreuznische), charcoal-slate gable roof, soaring 2-stage dark-slate SW Dachreiter w/ black-
        and-white tower clock, arched louvers, concave-flared 8-sided spire & scrolled 1855 weathervane!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave107_v300"
W46_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave46_v300"
W36_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W22_TEX = os.path.join(W22_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W46_DIR, W36_DIR, W22_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave36 as kw36
import build_kassel_wave46 as kw46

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
add_rich_town_house = kw36.add_rich_town_house
add_uv_cyl = kw46.add_uv_cyl
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "homberg_allmuthshausen_kirche":      (  2457.40,  30588.90),
    "schenklengsfeld_malkomes_kapelle":   ( 29670.50,  44205.30),
    "bebra_blankenheim_kloster_1229":     ( 26302.30,  34957.60),
    "gilserberg_lischeid_dorfkirche":     (-26459.00,  37024.40),
}

# Signage Atlas UV Table (w107_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W107_UV = {
    "allm_kir":            (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "malk_kap":            (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":         (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "blnk_klo":            (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "lisch_kir":           (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "malk_inscr":          (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "sign_allmuthshausen": (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "sign_malkomes":       (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "sign_blankenheim":    (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "sign_lischeid":       (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w107_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                  key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                  double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W107_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    ab.add_quad(
        center + fn * hd - rv * hw - Z_UP * hh,
        center + fn * hd + rv * hw - Z_UP * hh,
        center + fn * hd + rv * hw + Z_UP * hh,
        center + fn * hd - rv * hw + Z_UP * hh,
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas,
    )
    if double_sided:
        ab.add_quad(
            center - fn * hd + rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw + Z_UP * hh,
            center - fn * hd + rv * hw + Z_UP * hh,
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas,
        )
    else:
        ab.add_quad(
            center - fn * hd + rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw - Z_UP * hh,
            center - fn * hd - rv * hw + Z_UP * hh,
            center - fn * hd + rv * hw + Z_UP * hh,
            [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back,
        )
    for p0, p1, p2, p3 in [
        (center - fn * hd - rv * hw + Z_UP * hh, center - fn * hd + rv * hw + Z_UP * hh,
         center + fn * hd + rv * hw + Z_UP * hh, center + fn * hd - rv * hw + Z_UP * hh),
        (center + fn * hd - rv * hw - Z_UP * hh, center + fn * hd + rv * hw - Z_UP * hh,
         center - fn * hd + rv * hw - Z_UP * hh, center - fn * hd - rv * hw - Z_UP * hh),
        (center - fn * hd - rv * hw - Z_UP * hh, center - fn * hd - rv * hw + Z_UP * hh,
         center + fn * hd - rv * hw + Z_UP * hh, center + fn * hd - rv * hw - Z_UP * hh),
        (center + fn * hd + rv * hw - Z_UP * hh, center + fn * hd + rv * hw + Z_UP * hh,
         center - fn * hd + rv * hw + Z_UP * hh, center - fn * hd + rv * hw - Z_UP * hh),
    ]:
        ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def add_verge_sign(ab, fr, wx, wz, key, mat_atlas, mat_galv, face_vec=Vector((0.0, -1.0, 0.0)), w=3.8, h=1.15):
    pt = fr.terrain_pt(wx, wz, 0.0)
    fn = face_vec.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    for su_s in (-w * 0.34, +w * 0.34):
        ab.add_cyl(pt + rv * su_s - Z_UP * 1.0, pt + rv * su_s + Z_UP * 2.28, 0.07, 0.07, 6, mat_galv)
    add_w107_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def add_diag_beam(ab, p0: Vector, p1: Vector, w: float, mat: int):
    """Add a 3D diagonal timber brace (Strebe) between p0 and p1."""
    ab.add_cyl(p0, p1, w * 0.55, w * 0.55, 4, mat)


def build_w107_mats(tag="W107"):
    mats, M = [], {}

    def add(key, mat):
        M[key] = len(mats)
        mats.append(mat)

    add("bunt_sand",   make_pbr_mat(f"{tag}_BuntSand",   os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    add("pave",        make_pbr_mat(f"{tag}_Pave",       os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    add("sand",        make_pbr_mat(f"{tag}_Sand",       os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    add("wehr_stone",  make_pbr_mat(f"{tag}_WehrStone",  os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    add("roof_red",    make_pbr_mat(f"{tag}_RoofRed",    os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    add("slate",       make_pbr_mat(f"{tag}_Slate",      os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w107_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.95, 0.95, 0.92), roughness=0.58, spec=0.24))
    add("wood_brn",    make_solid_mat(f"{tag}_WoodBrn",    (0.42, 0.27, 0.16), roughness=0.78, spec=0.18))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.56, 0.10, 0.10), roughness=0.70, spec=0.20))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.95, 0.95, 0.93), roughness=0.42, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.74, 0.70, 0.64), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.13, 0.14, 0.17), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.11, 0.16), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.32, 0.48, 0.60), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w107_glb(ab, mats, name, stem):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_BLEND, f"{stem}.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_glb = os.path.join(OUT_GAME, f"{stem}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_texcoords=True,
        export_normals=True,
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(out_glb) / 1024.0
    print(f"[EXPORT-W107] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: homberg_allmuthshausen_kirche.glb (radius: 2000)
# ==============================================================================
def build_allmuthshausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["homberg_allmuthshausen_kirche"], tg1)
    mats, M = build_w107_mats("ALM")
    ab = ArchBuilder()

    # 1:1 12th-c. ROMANESQUE + 1781 FACHWERK EV. KIRCHE ALLMUTHSHAUSEN
    # Exact HVBG (2457.4, 30588.9, L=14.8, W=7.3, tot=18.2m, yaw_b=+13.3deg -> -u West tower, +u East 1781 Fachwerk!)
    # Matches ref_allmuthshausen_0.jpg & ref_allmuthshausen_hr1.jpg 1:1!
    ACX, ACZ = 2457.4, 30588.9
    AY = max(tg1.height_at(ACX + dx, ACZ + dz) for dx in (-7.0, 0.0, 7.0) for dz in (-4.0, 0.0, 4.0)) - 0.15
    ayw = math.radians(+13.3)
    au, av = Vector((math.cos(ayw), math.sin(ayw), 0.0)), Vector((-math.sin(ayw), math.cos(ayw), 0.0))

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayw, mid, uv_sc)

    # Low stone hillside churchyard retaining wall & neatly nested corner steps on SW flank (ref_allmuthshausen_0/hr1.jpg!)
    abox(-1.5, -5.8, -4.0, 0.95, 16.5, 0.65, M["wehr_stone"], 2.4)
    abox(-8.2, -4.8, -3.5, 0.25, 2.2, 2.2, M["wehr_stone"], 2.0)
    for st in range(4):
        abox(-7.7 - st * 0.34, -4.2 - st * 0.30, 0.20, 0.88 - st * 0.17, 1.45, 0.40, M["plinth"], 1.8)

    # Romanesque 12th-c. Buntsandstein rubble west/main nave (-7.5..+2.8m, z=-5.0..5.2m) w/ bold red-sandstone quoins!
    abox(-2.35, 0.0, -5.0, 5.2, 10.3, 7.5, M["wehr_stone"], 2.6)
    for cv in (-3.72, +3.72):
        for qz in range(0, 5):
            qm = M["bunt_sand"] if qz % 2 == 0 else M["sand"]
            abox(-7.42, cv, 0.2 + qz * 0.98, 1.15 + qz * 0.98, 0.65, 0.65, qm, 1.4)

    # 1781 East Fachwerk extension (+2.8..+7.5m): stone plinth + white-plaster dark-oak 3D Fachwerk!
    abox(+5.15, 0.0, -5.0, 1.65, 4.7, 7.5, M["wehr_stone"], 2.6)
    abox(+5.15, 0.0, 1.60, 5.20, 4.7, 7.5, M["white"], 2.6)
    for hz in (1.70, 3.35, 5.10):
        abox(+5.15, -3.78, hz - 0.09, hz + 0.09, 4.85, 0.14, M["oak_dk"], 1.0)
        abox(+5.15, +3.78, hz - 0.09, hz + 0.09, 4.85, 0.14, M["oak_dk"], 1.0)
        abox(+7.54, 0.0, hz - 0.09, hz + 0.09, 0.14, 7.65, M["oak_dk"], 1.0)
    for pu_x in (+2.95, +4.45, +5.95, +7.45):
        abox(pu_x, -3.78, 1.65, 5.15, 0.18, 0.14, M["oak_dk"], 1.0)
        abox(pu_x, +3.78, 1.65, 5.15, 0.18, 0.14, M["oak_dk"], 1.0)
    for pv_y in (-3.68, -1.85, 0.0, +1.85, +3.68):
        abox(+7.54, pv_y, 1.65, 5.15, 0.14, 0.18, M["oak_dk"], 1.0)

    # Bright orange-red clay-tile Satteldach gable roof (z=5.15..9.85m) + DARK-SLATE WEST GABLE (Schindelgiebel!)
    add_gable_roof(ab, apt(0.0, 0.0, 0.0), au, av, 15.6, 8.3, 5.15, 9.85, M["roof_red"], M["slate"], uv_s=2.4)
    # East timbered gable infill flush on east gable (+7.55m)
    abox(+7.46, 0.0, 5.2, 6.2, 0.16, 6.2, M["white"], 2.0)
    # Tiny iconic white 4-pane window high in the dark-slate west gable triangle (ref_allmuthshausen_0.jpg!)
    abox(-7.76, 0.0, 6.85, 7.75, 0.20, 0.90, M["frame_w"], 1.0)
    abox(-7.82, 0.0, 6.96, 7.64, 0.14, 0.68, M["glass_lt"], 1.0)
    abox(-7.87, 0.0, 6.96, 7.64, 0.06, 0.06, M["frame_w"], 1.0)
    abox(-7.87, 0.0, 7.27, 7.33, 0.06, 0.68, M["frame_w"], 1.0)

    # Blocked Romanesque arch niche + 2 segmental white-grid south windows + east window + west portal & window!
    for sv_s in (-1.0, 1.0):
        # Blocked Romanesque sandstone arch outline on west bay (-5.6m)
        abox(-5.6, sv_s * 3.80, 2.35, 3.75, 1.15, 0.14, M["sand"], 1.4)
        for wu in (-2.4, +1.0, +5.2):
            abox(wu, sv_s * 3.80, 1.85, 4.45, 1.48, 0.22, M["sand"], 1.4)
            abox(wu, sv_s * 3.85, 2.00, 4.30, 1.14, 0.16, M["glass_lt"], 1.4)
            abox(wu, sv_s * 3.91, 2.00, 4.30, 0.06, 0.05, M["frame_w"], 1.0)
            for gh in (2.55, 3.15, 3.75):
                abox(wu, sv_s * 3.91, gh - 0.03, gh + 0.03, 1.14, 0.05, M["frame_w"], 1.0)
    # West entrance doorway + segmental upper window above door (ref_allmuthshausen_0.jpg!)
    abox(-7.56, 0.0, 0.15, 2.55, 0.28, 1.75, M["sand"], 1.4)
    abox(-7.64, 0.0, 0.20, 2.40, 0.18, 1.28, M["wood_brn"], 1.4)
    abox(-7.56, 0.0, 3.05, 4.65, 0.24, 1.48, M["sand"], 1.4)
    abox(-7.62, 0.0, 3.20, 4.50, 0.16, 1.14, M["glass_lt"], 1.4)
    abox(-7.68, 0.0, 3.20, 4.50, 0.05, 0.06, M["frame_w"], 1.0)

    # ICONIC STEPPED DARK-SLATE WEST DACHREITER (-5.88m, flush w/ west slate gable -> 0 roof ridge sliver!):
    at = apt(-5.88, 0.0, 0.0)
    abox(-5.88, 0.0, 7.0, 11.45, 3.85, 3.85, M["slate"], 2.0)
    add_hip_roof(ab, at, au, av, 4.65, 4.65, 11.15, 13.45, M["slate"], ridge_ratio=0.05, uv_s=1.8)
    add_uv_cyl(ab, at + Z_UP * 12.2, at + Z_UP * 16.35, 1.64, 1.58, 8, M["slate"], 1.8)
    for k in range(0, 8, 2):
        ang = ayw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, at + fd * 1.56 + Z_UP * 15.1, Vector((0.20, 0.88, 1.15)), ang, M["dark"], 1.0)
    # Smooth 5-ring LOW FLATTENED CURVED SLATE DOME (Flachhaube, z=15.95..17.65m -> 0 sky seam!) + golden weathercock!
    for (z0, z1, r0, r1) in [
        (15.95, 16.40, 1.88, 1.76),
        (16.32, 16.78, 1.76, 1.46),
        (16.70, 17.12, 1.46, 1.02),
        (17.05, 17.42, 1.02, 0.48),
        (17.35, 17.68, 0.48, 0.12),
    ]:
        add_uv_cyl(ab, at + Z_UP * z0, at + Z_UP * z1, r0, r1, 8, M["slate"], 1.8)
    ab.add_cyl(at + Z_UP * 17.6, at + Z_UP * 19.7, 0.055, 0.028, 6, M["dark"])
    add_uv_cyl(ab, at + Z_UP * 18.4, at + Z_UP * 18.78, 0.24, 0.24, 8, M["gold"], 1.0)
    add_uv_box(ab, at + Z_UP * 19.35, Vector((0.72, 0.05, 0.36)), ayw, M["gold"], 1.0)

    # Plaque on south retaining wall & verified Obere Gasse verge sign!
    add_w107_sign(ab, apt(-1.8, -6.18, 0.45), -av, 4.0, 0.96, "allm_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 2464.9, 30651.5, "sign_allmuthshausen", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-92.0)), math.sin(math.radians(-92.0)), 0.0)))

    # 10 Authentic 3D Schwalm-Eder Fachwerk Houses around Allmuthshausen
    hero_fw_alm = [
        (2455.2, 30568.5, 17.1, 13.0,  +94.1, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (2467.6, 30614.7, 12.8, 11.7, +100.3, 8.2, 3.8, M["oak_red"], M["cream"]),
        (2451.5, 30619.0, 19.9, 13.1, -169.1, 8.6, 4.0, M["oak_dk"],  M["ochre"]),
        (2480.2, 30612.9, 14.6, 11.7,   +3.5, 8.4, 3.8, M["oak_red"], M["white"]),
        (2462.9, 30544.8, 16.3, 12.2,  +16.5, 8.4, 3.8, M["oak_dk"],  M["cream"]),
        (2503.6, 30579.7,  8.9,  8.3,  -26.4, 7.6, 3.4, M["oak_red"], M["white"]),
        (2510.7, 30604.3, 14.8,  7.7,  -91.5, 7.8, 3.6, M["oak_dk"],  M["cream"]),
        (2513.2, 30584.7, 16.7,  9.0,  +53.1, 8.0, 3.6, M["oak_red"], M["ochre"]),
        (2443.1, 30643.1, 16.8, 14.4, +179.9, 8.4, 3.8, M["oak_dk"],  M["white"]),
        (2480.1, 30641.1, 22.0,  8.9,   -3.3, 8.0, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_alm:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (2285.0 <= bcx <= 2620.0 and 30420.0 <= bcz <= 30742.0):
            continue
        if math.hypot(bcx - ACX, bcz - ACZ) < 17.0 or math.hypot(bcx - 2464.9, bcz - 30651.5) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_alm):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ALM] Built 1:1 12th-c./1781 Ev. Kirche Allmuthshausen (Flachhaube Dachreiter) + 10 Fachwerk + {built} homes", flush=True)
    return export_w107_glb(ab, mats, "Homberg_Allmuthshausen_Kirche", "homberg_allmuthshausen_kirche")


# ==============================================================================
# SECTOR 2: schenklengsfeld_malkomes_kapelle.glb (radius: 2000)
# ==============================================================================
def build_malkomes(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["schenklengsfeld_malkomes_kapelle"], tg2)
    mats, M = build_w107_mats("MLK")
    ab = ArchBuilder()

    # 1:1 1734 CRIMSON-RED 3D FACHWERKKAPELLE MALKOMES @ exact HVBG (29670.5, 44205.3, L=5.6, W=4.6, yaw_b=+50.7deg)
    # Matches ref_malkomes_hr0.jpg & ref_malkomes_hr1.jpg TO THE SINGLE BEAM!
    #   - Coursed pink-red Buntsandstein ashlar plinth + wooden park bench & dark trash bin on SE street front!
    #   - 2-story VIVID CRIMSON-RED 3D FACHWERK jewel-box chapel w/ overhanging molded mid-floor Geschossgesims,
    #     diagonal corner braces (Streben), 2x2 white 4-pane casement windows & TWIN 1734 BAROQUE INSCRIPTION PLAQUES!
    #   - Bright orange-red steep gable roof + centered OCTAGONAL DARK-SLATE DACHREITER w/ VIVID CRIMSON-RED LOUVERS!
    MCX, MCZ = 29670.5, 44205.3
    MY = max(tg2.height_at(MCX + dx, MCZ + dz) for dx in (-3.0, 0.0, 3.0) for dz in (-3.0, 0.0, 3.0)) - 0.15
    myw = math.radians(+50.7)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.4):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    # Coursed red Buntsandstein ashlar plinth (-4.5..1.18m) + NE stone steps + wooden park bench & bin on SE front!
    mbox(0.0, 0.0, -4.5, 1.18, 5.9, 4.9, M["bunt_sand"], 2.4)
    for st in range(4):
        mbox(+3.25 + st * 0.34, -0.5, -2.0, 1.05 - st * 0.24, 0.42, 1.95, M["sand"], 1.4)
    # Charming wooden slatted park bench & dark round street bin right along SE plinth (ref_malkomes_hr1.jpg!)
    mbox(-0.15, -2.95, 0.46, 0.54, 1.95, 0.50, M["wood_brn"], 1.2)
    mbox(-0.15, -2.74, 0.72, 1.02, 1.95, 0.08, M["wood_brn"], 1.2)
    for bx in (-0.85, +0.55):
        mbox(bx, -2.95, -0.4, 0.48, 0.10, 0.46, M["dark"], 1.0)
        mbox(bx, -2.74, 0.48, 1.04, 0.10, 0.08, M["dark"], 1.0)
    add_uv_cyl(ab, mpt(+1.45, -2.95, -0.4), mpt(+1.45, -2.95, 0.85), 0.22, 0.24, 10, M["dark"], 1.0)

    # 2-story white-plaster body (5.6 x 4.6m, z=1.15..6.35m) framed in VIVID CRIMSON-RED 3D FACHWERK!
    mbox(0.0, 0.0, 1.15, 3.70, 5.6, 4.6, M["white"], 2.4)
    mbox(0.0, 0.0, 3.68, 6.35, 5.8, 4.8, M["white"], 2.4)
    # Overhanging molded crimson Geschossgesims cornice & horizontal sill/eave rails!
    mbox(0.0, 0.0, 1.14, 1.38, 5.84, 4.84, M["oak_red"], 1.0)
    mbox(0.0, 0.0, 2.15, 2.31, 5.76, 4.76, M["oak_red"], 1.0)
    mbox(0.0, 0.0, 3.55, 3.92, 6.12, 5.12, M["oak_red"], 1.0)
    mbox(0.0, 0.0, 4.75, 4.91, 5.96, 4.96, M["oak_red"], 1.0)
    mbox(0.0, 0.0, 6.18, 6.38, 6.02, 5.02, M["oak_red"], 1.0)
    # Vertical crimson timber posts + iconic diagonal corner Streben braces on BOTH floors!
    for sv_s in (-1.0, 1.0):
        vy0, vy1 = sv_s * 2.36, sv_s * 2.46
        for pu_x in (-2.75, -1.92, -0.92, 0.0, +0.92, +1.92, +2.75):
            mbox(pu_x, vy0, 1.25, 3.62, 0.16, 0.14, M["oak_red"], 1.0)
        for pu_x in (-2.85, -1.95, -0.95, 0.0, +0.95, +1.95, +2.85):
            mbox(pu_x, vy1, 3.85, 6.26, 0.16, 0.14, M["oak_red"], 1.0)
        # Diagonal corner Streben (exact ref_malkomes_hr1.jpg geometry!)
        for s_u in (-1.0, 1.0):
            add_diag_beam(ab, mpt(s_u * 2.74, vy0, 3.55), mpt(s_u * 1.94, vy0, 1.32), 0.16, M["oak_red"])
            add_diag_beam(ab, mpt(s_u * 2.84, vy1, 6.18), mpt(s_u * 1.96, vy1, 3.90), 0.16, M["oak_red"])
    for su_s in (-1.0, 1.0):
        for pv_y in (-2.28, -0.78, +0.78, +2.28):
            mbox(su_s * 2.86, pv_y, 1.25, 6.26, 0.14, 0.16, M["oak_red"], 1.0)

    # Exact 2x2 grid of white 4-pane casement windows + TWIN 1734 WHITE BAROQUE CALLIGRAPHY INSCRIPTION PLAQUES!
    for sv_s in (-1.0, 1.0):
        for wu in (-1.42, +1.42):
            for (wz0, wz1, vy) in [(2.32, 3.36, sv_s * 2.38), (4.94, 5.88, sv_s * 2.48)]:
                mbox(wu, vy, wz0, wz1, 0.92, 0.16, M["frame_w"], 1.2)
                mbox(wu, vy + sv_s * 0.04, wz0 + 0.08, wz1 - 0.08, 0.72, 0.10, M["glass_lt"], 1.2)
                mbox(wu, vy + sv_s * 0.09, wz0 + 0.08, wz1 - 0.08, 0.05, 0.04, M["frame_w"], 1.0)
                mbox(wu, vy + sv_s * 0.09, 0.5*(wz0+wz1) - 0.025, 0.5*(wz0+wz1) + 0.025, 0.72, 0.04, M["frame_w"], 1.0)
    # Twin framed white Baroque inscription panels right between the upper windows on SE facade (-v)!
    for iu in (-0.48, +0.48):
        add_w107_sign(ab, mpt(iu, -2.50, 4.52), -mv, 0.80, 1.08, "malk_inscr", M["atlas"], M["oak_red"], 0.06)
    # NE gable entrance door (+u)
    mbox(+2.88, 0.0, 1.15, 3.35, 0.24, 1.35, M["oak_red"], 1.2)
    mbox(+2.96, 0.0, 1.20, 3.22, 0.16, 1.04, M["dark"], 1.2)

    # Bright orange-red clay-tile steep Satteldach roof (z=6.30..9.25m)
    add_gable_roof(ab, mpt(0.0, 0.0, 0.0), mu, mv, 6.5, 5.6, 6.30, 9.25, M["roof_red"], M["white"], uv_s=2.0)

    # ICONIC CENTERED OCTAGONAL DARK-SLATE DACHREITER w/ VIVID CRIMSON-RED LOUVER SLATS! (ref_malkomes_hr0/1.jpg!)
    mt = mpt(0.0, 0.0, 0.0)
    add_uv_cyl(ab, mt + Z_UP * 7.4, mt + Z_UP * 11.15, 1.24, 1.22, 8, M["slate"], 1.8)
    for k in range(0, 8, 2):
        ang = myw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, mt + fd * 1.16 + Z_UP * 9.95, Vector((0.20, 0.78, 1.50)), ang, M["dark"], 1.0)
        # 5 Vivid Crimson-Red horizontal louver slats!
        for sl in range(5):
            sz = 9.35 + sl * 0.30
            add_uv_box(ab, mt + fd * 1.24 + Z_UP * sz, Vector((0.12, 0.74, 0.11)), ang, M["oak_red"], 1.0)
    # Smooth 4-ring concave-flared dark-slate octagonal spire (10.90..13.55m -> 0 sky seam!) + finial!
    for (z0, z1, r0, r1) in [
        (10.90, 11.45, 1.54, 1.20),
        (11.38, 12.05, 1.20, 0.80),
        (11.98, 12.75, 0.80, 0.38),
        (12.68, 13.55, 0.38, 0.08),
    ]:
        add_uv_cyl(ab, mt + Z_UP * z0, mt + Z_UP * z1, r0, r1, 8, M["slate"], 1.8)
    ab.add_cyl(mt + Z_UP * 13.45, mt + Z_UP * 14.85, 0.045, 0.02, 6, M["dark"])
    add_uv_cyl(ab, mt + Z_UP * 14.05, mt + Z_UP * 14.32, 0.16, 0.16, 8, M["dark"], 1.0)

    # Low sandstone garden wall to NE of steps holding crisp crimson-gold heritage plaque + verified L 3171 verge sign!
    mbox(+6.8, -1.8, -3.0, 1.55, 5.2, 0.55, M["sand"], 2.0)
    add_w107_sign(ab, mpt(+6.8, -2.14, 0.85), -mv, 3.6, 0.96, "malk_kap", M["atlas"], M["oak_red"], 0.08)
    add_verge_sign(ab, fr, 29745.4, 44189.9, "sign_malkomes", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+101.7)), math.sin(math.radians(+101.7)), 0.0)))

    # 10 Authentic 3D East Hesse Fachwerk Houses & Barns around Malkomes (incl. the Am Berg Fachwerkscheune!)
    hero_fw_mlk = [
        (29645.7, 44213.9, 13.9,  9.0, +128.4, 7.6, 3.8, M["oak_dk"],  M["terra"]),
        (29671.3, 44224.7, 11.0,  9.1,   +9.7, 8.0, 3.6, M["oak_red"], M["cream"]),
        (29663.8, 44237.1, 11.6, 11.4,  -87.6, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (29706.7, 44202.9, 18.1,  8.1,  -69.5, 8.2, 3.8, M["oak_red"], M["ochre"]),
        (29693.6, 44174.5,  9.3,  8.9,  +75.3, 8.4, 4.0, M["oak_dk"],  M["white"]),
        (29697.1, 44160.9, 17.9,  9.0,  +75.6, 8.4, 3.8, M["oak_red"], M["cream"]),
        (29720.5, 44190.5, 14.2, 10.1, +110.3, 8.0, 3.6, M["oak_dk"],  M["ochre"]),
        (29652.3, 44154.4, 15.2,  8.9,  +75.7, 8.2, 3.8, M["oak_red"], M["white"]),
        (29660.2, 44252.6,  8.4,  8.2, -174.1, 7.4, 3.4, M["oak_dk"],  M["cream"]),
        (29655.1, 44267.7, 22.1, 12.0, -171.7, 8.4, 3.8, M["oak_red"], M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_mlk:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (29490.0 <= bcx <= 29795.0 and 44045.0 <= bcz <= 44385.0):
            continue
        if math.hypot(bcx - MCX, bcz - MCZ) < 12.5 or math.hypot(bcx - 29745.4, bcz - 44189.9) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 11.5 for (hx, hz, *_) in hero_fw_mlk):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[MLK] Built 1:1 1734 Crimson Fachwerkkapelle Malkomes (Red-Louver Spire + Inscriptions) + L 3171 + 10 Fachwerk + {built} homes", flush=True)
    return export_w107_glb(ab, mats, "Schenklengsfeld_Malkomes_Kapelle", "schenklengsfeld_malkomes_kapelle")


# ==============================================================================
# SECTOR 3: bebra_blankenheim_kloster_1229.glb (radius: 2200) -- 500TH MILESTONE JEWEL!
# ==============================================================================
def build_blankenheim(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bebra_blankenheim_kloster_1229"], tg3)
    mats, M = build_w107_mats("BLK")
    ab = ArchBuilder()

    # 1:1 1229 AUGUSTINIAN NUNNERY KLOSTER BLANKENHEIM (Choir + Transepts + Terracotta-Red Crossing Dachreiter
    # + Attached Slate-Upper Klosterhaus w/ Timbered Porch & Arched Conservatory + Baroque Domaene Gutshaus!)
    # Matches ref_blankenheim_kloster.jpg, ref_blankenheim_kirche.jpg & sat_blankenheim.jpg 1:1!
    BCX, BCZ = 26301.8, 34966.2
    BY = max(tg3.height_at(BCX + dx, BCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-8.0, 0.0, 8.0)) - 0.15
    byw = math.radians(-3.0)
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BCX, BCZ, BY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # 1. CRUCIFORM 1229 BUNTSANDSTEIN KLOSTERKIRCHE (Choir E-W + Transepts N-S!)
    # East-West Choir/Crossing Wing (18.4 x 8.4m, z=-6.0..8.6m)
    bbox(0.0, 0.0, -6.0, 8.6, 18.4, 8.4, M["wehr_stone"], 2.8)
    # North-South Crossing Transept Wing (u=-2.2, L=8.4m E-W, W=16.0m N-S, z=-6.0..8.6m)
    bbox(-2.2, 0.0, -6.0, 8.6, 8.4, 16.0, M["wehr_stone"], 2.8)
    # Bold red Buntsandstein corner quoins on all choir & transept corners
    for (cu, cv) in [(-9.12, -4.12), (-9.12, +4.12), (+9.12, -4.12), (+9.12, +4.12),
                     (-6.32, -7.92), (+1.92, -7.92), (-6.32, +7.92), (+1.92, +7.92)]:
        bbox(cu, cv, -2.0, 8.6, 0.72, 0.72, M["bunt_sand"], 1.8)
    # Steep intersecting bright orange-red clay-tile Satteldach roofs (BOTH ridge at exact z=14.6m -> 0 valley seam!)
    add_gable_roof(ab, bpt(0.0, 0.0, 0.0), bu, bv, 19.2, 9.2, 8.55, 14.6, M["roof_red"], M["wehr_stone"], uv_s=2.4)
    add_gable_roof(ab, bpt(-2.2, 0.0, 0.0), bv, -bu, 16.8, 9.2, 8.55, 14.6, M["roof_red"], M["wehr_stone"], uv_s=2.4)

    # Pierced dark cruciform cross vents (Kreuzoeffnung) proud on West, South & North stone gables! (gable faces at u=+-9.6, v=+-8.4!)
    for (gu, gv, is_u) in [(-9.62, 0.0, True), (-2.2, -8.42, False), (-2.2, +8.42, False)]:
        if is_u:
            bbox(gu, gv, 11.35, 12.65, 0.24, 0.36, M["dark"], 1.0)
            bbox(gu, gv, 11.86, 12.24, 0.24, 1.10, M["dark"], 1.0)
        else:
            bbox(gu, gv, 11.35, 12.65, 0.36, 0.24, M["dark"], 1.0)
            bbox(gu, gv, 11.86, 12.24, 1.10, 0.24, M["dark"], 1.0)
    # East Choir Gable: circular sandstone rose/oculus medallion proud at u=+9.60 + tall arched lancets (ref_blankenheim_kloster.jpg!)
    ec_p = bpt(+9.56, 0.0, 11.55)
    ab.add_cyl(ec_p - bu * 0.14, ec_p + bu * 0.20, 0.96, 0.96, 14, M["sand"])
    ab.add_cyl(ec_p - bu * 0.02, ec_p + bu * 0.26, 0.70, 0.70, 14, M["dark"])
    for ev in (-2.0, +2.0):
        bbox(+9.24, ev, 3.0, 6.6, 0.24, 1.35, M["sand"], 1.4)
        bbox(+9.30, ev, 3.15, 6.45, 0.16, 0.96, M["glass"], 1.4)
    # South Transept Gable paired Romanesque round-arched windows (ref_blankenheim_kloster.jpg!)
    for wu in (-3.6, -0.8):
        bbox(wu, -8.06, 3.2, 6.2, 1.30, 0.24, M["sand"], 1.4)
        bbox(wu, -8.12, 3.35, 6.05, 0.92, 0.16, M["glass"], 1.4)
        ab.add_cyl(bpt(wu, -7.98, 6.05), bpt(wu, -8.22, 6.05), 0.65, 0.65, 12, M["sand"])
        ab.add_cyl(bpt(wu, -8.04, 6.05), bpt(wu, -8.26, 6.05), 0.46, 0.46, 12, M["glass"])
    # East Choir flanks arched windows
    for sv_s in (-1.0, 1.0):
        for wu in (+4.0, +6.8):
            bbox(wu, sv_s * 4.26, 3.2, 6.4, 1.20, 0.24, M["sand"], 1.4)
            bbox(wu, sv_s * 4.32, 3.35, 6.25, 0.85, 0.16, M["glass"], 1.4)
    # Pointed Gothic stepped red-sandstone WEST PORTAL w/ clean oak door clipping bottom of semicircular tympanum!
    bbox(-9.28, -1.2, 0.1, 3.4, 0.42, 2.75, M["bunt_sand"], 1.4)
    ab.add_cyl(bpt(-9.12, -1.2, 3.4), bpt(-9.48, -1.2, 3.4), 1.38, 1.38, 14, M["bunt_sand"])
    ab.add_cyl(bpt(-9.22, -1.2, 3.4), bpt(-9.54, -1.2, 3.4), 1.02, 1.02, 14, M["sand"])
    bbox(-9.42, -1.2, 0.15, 3.42, 0.34, 1.98, M["oak_dk"], 1.4)
    bbox(-9.58, -1.2, 3.48, 4.25, 0.08, 0.16, M["oak_dk"], 1.0)
    bbox(-9.58, -1.2, 3.80, 3.96, 0.08, 0.65, M["oak_dk"], 1.0)
    # Blocked upper Romanesque round-arch niche on west gable
    bbox(-9.26, 0.0, 5.8, 8.6, 0.22, 1.55, M["sand"], 1.4)
    # Attached Dark-Slate Upper Vestry/Sacristy Wing on SW flank (right side of ref_blankenheim_kirche.jpg!)
    bbox(-7.4, -5.8, -5.0, 3.6, 3.8, 4.6, M["wehr_stone"], 2.4)
    bbox(-7.4, -5.8, 3.55, 8.0, 4.0, 4.8, M["slate"], 2.2)
    add_hip_roof(ab, bpt(-7.4, -5.8, 0.0), bu, bv, 4.4, 5.2, 7.95, 10.2, M["roof_red"], ridge_ratio=0.30, uv_s=2.0)
    for vz in (4.8, 6.8):
        bbox(-9.44, -5.8, vz - 0.42, vz + 0.42, 0.16, 0.72, M["frame_w"], 1.0)
        bbox(-9.48, -5.8, vz - 0.32, vz + 0.32, 0.10, 0.52, M["glass"], 1.0)

    # SIGNATURE TERRACOTTA-RED TILED CROSSING DACHREITER BELL TURRET (u=-2.2, v=0.0, z=12.6..24.4m!)
    # Aligned 2-stage concave-flared SQUARE terracotta pyramid spire (0.0deg aligned to belfry -> 0 corner twist!)
    bt = bpt(-2.2, 0.0, 0.0)
    bbox(-2.2, 0.0, 12.6, 17.55, 3.45, 3.45, M["roof_red"], 1.8)
    for (du, dv, dl, dw) in [(-1.78, 0.0, 0.20, 1.15), (+1.78, 0.0, 0.20, 1.15), (0.0, -1.78, 1.15, 0.20), (0.0, +1.78, 1.15, 0.20)]:
        bbox(-2.2 + du, dv, 14.9, 16.95, dl, dw, M["dark"], 1.0)
    add_hip_roof(ab, bt, bu, bv, 4.45, 4.45, 17.35, 19.25, M["roof_red"], ridge_ratio=0.02, uv_s=1.8)
    add_hip_roof(ab, bt, bu, bv, 2.75, 2.75, 18.15, 23.00, M["roof_red"], ridge_ratio=0.01, uv_s=1.8)
    ab.add_cyl(bt + Z_UP * 22.8, bt + Z_UP * 24.7, 0.055, 0.025, 6, M["dark"])
    add_uv_cyl(ab, bt + Z_UP * 24.3, bt + Z_UP * 24.65, 0.20, 0.20, 8, M["galv"], 1.0)

    # 2. ATTACHED HISTORIC KLOSTERHAUS (Prior's House, left side of ref_blankenheim_kirche.jpg & north wing of B00!)
    # Anchored right onto NW corner of church at (26304.5, 34946.0), yaw_b = +47.1deg (matches exact HVBG edge!)
    KHX, KHZ = 26304.5, 34947.0
    KHY = tg3.height_at(KHX, KHZ) - 0.15
    kyw = math.radians(+47.1)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KHX, KHZ, KHY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.4):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Red Buntsandstein ground floor + dark-slate shingled upper story + bright orange-red roof + central dormer!
    kbox(0.0, 0.0, -5.0, 3.35, 15.2, 8.6, M["bunt_sand"], 2.6)
    kbox(0.0, 0.0, 3.30, 6.75, 15.5, 8.9, M["slate"], 2.2)
    add_gable_roof(ab, kpt(0.0, 0.0, 0.0), ku, kv, 16.0, 9.6, 6.70, 10.6, M["roof_red"], M["slate"], uv_s=2.4)
    # Central slate cross-gable dormer & charming heavy-timbered pitched entrance porch on NW courtyard flank!
    kbox(0.0, +4.4, 3.30, 6.95, 5.2, 1.4, M["slate"], 2.0)
    add_gable_roof(ab, kpt(0.0, +4.4, 0.0), kv, -ku, 5.6, 5.4, 6.90, 9.6, M["roof_red"], M["slate"], uv_s=2.0)
    # Heavy timbered entrance porch + white paneled doorway
    kbox(0.0, +4.42, 0.0, 2.75, 1.55, 0.24, M["frame_w"], 1.2)
    add_gable_roof(ab, kpt(0.0, +5.45, 0.0), kv, -ku, 2.6, 3.0, 2.75, 4.15, M["roof_red"], M["wood_brn"], uv_s=1.8)
    for pu_p in (-1.2, +1.2):
        kbox(pu_p, +6.35, -1.0, 2.80, 0.18, 0.18, M["wood_brn"], 1.0)
    # White 6-pane casement windows on Klosterhaus
    for sv_s in (-1.0, 1.0):
        for wu in (-5.2, -2.6, +2.6, +5.2):
            for (wz0, wz1) in [(1.15, 2.45), (4.45, 5.75)]:
                kbox(wu, sv_s * 4.46, wz0, wz1, 1.22, 0.18, M["frame_w"], 1.2)
                kbox(wu, sv_s * 4.52, wz0 + 0.10, wz1 - 0.10, 0.96, 0.10, M["glass_lt"], 1.2)
                kbox(wu, sv_s * 4.58, wz0 + 0.10, wz1 - 0.10, 0.06, 0.04, M["frame_w"], 1.0)
                kbox(wu, sv_s * 4.58, 0.5*(wz0+wz1) - 0.03, 0.5*(wz0+wz1) + 0.03, 0.96, 0.04, M["frame_w"], 1.0)

    # 3. BAROQUE DOMAENE GUTSHAUS BLANKENHEIM (B02 @ 26306.4, 34930.6, L=16.1, W=13.1, yaw_b=-24.1deg)
    add_3d_fachwerk_house(ab, fr, tg3, 26306.4, 34930.6, 16.1, 13.1, math.radians(-24.1), 9.4, 4.6, M, M["oak_dk"], M["cream"], barn_door=False)

    # Plaque on south choir & west entrance + verified K 74 road verge sign!
    add_w107_sign(ab, bpt(+5.2, -4.34, 1.55), -bv, 4.2, 1.02, "blnk_klo", M["atlas"], M["oak_dk"], 0.08)
    add_w107_sign(ab, bpt(-9.42, +2.15, 1.65), -bu, 4.0, 0.98, "blnk_klo", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 26317.1, 35012.9, "sign_blankenheim", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+61.9)), math.sin(math.radians(+61.9)), 0.0)))

    # 10 Authentic 3D Fulda-Valley Fachwerk Houses & Domaene Barns around Blankenheim
    hero_fw_blk = [
        (26263.2, 34957.0, 24.0,  9.0,   -6.5, 7.6, 3.8, M["oak_dk"],  M["terra"]),
        (26272.0, 34917.1, 24.0, 12.0, +172.5, 8.2, 3.8, M["oak_red"], M["cream"]),
        (26322.7, 34899.9, 22.0, 12.0,  -14.4, 8.6, 4.0, M["oak_dk"],  M["white"]),
        (26357.6, 34917.4, 22.0, 12.0,  +59.3, 8.4, 3.8, M["oak_red"], M["ochre"]),
        (26319.9, 34886.9, 11.3,  7.8,  -41.1, 8.0, 3.6, M["oak_dk"],  M["white"]),
        (26282.4, 34881.8, 18.2,  6.3, +142.4, 7.8, 3.6, M["oak_red"], M["cream"]),
        (26343.0, 34890.0, 22.0, 11.4, +136.4, 8.6, 4.0, M["oak_dk"],  M["ochre"]),
        (26228.8, 34931.2, 22.0, 12.0,  -91.5, 7.6, 3.6, M["oak_red"], M["white"]),
        (26239.6, 35004.2, 22.0,  8.3,  -11.0, 7.4, 3.4, M["oak_dk"],  M["cream"]),
        (26398.6, 34916.1, 15.0, 10.5,  -20.0, 8.0, 3.6, M["oak_red"], M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_blk:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (26180.0 <= bcx <= 26448.0 and 34822.0 <= bcz <= 35040.0):
            continue
        if math.hypot(bcx - 26302.3, bcz - 34957.6) < 25.0 or math.hypot(bcx - 26306.4, bcz - 34930.6) < 15.0:
            continue
        if math.hypot(bcx - 26317.1, bcz - 35012.9) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_blk):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BLK] Built 1:1 1229 Kloster Blankenheim (Cruciform Abbey + Red-Tile Dachreiter + Klosterhaus) + K 74 + 10 Fachwerk + {built} homes", flush=True)
    return export_w107_glb(ab, mats, "Bebra_Blankenheim_Kloster_1229", "bebra_blankenheim_kloster_1229")


# ==============================================================================
# SECTOR 4: gilserberg_lischeid_dorfkirche.glb (radius: 2100)
# ==============================================================================
def build_lischeid(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["gilserberg_lischeid_dorfkirche"], tg4)
    mats, M = build_w107_mats("LSC")
    ab = ArchBuilder()

    # 1:1 1855 RUNDBOGENSTIL DORFKIRCHE LISCHEID by Landbaumeister Johann Friedrich Wilhelm Selig
    # Exact HVBG (-26459.0, 37024.4, L=19.2, W=11.9, tot=26.7m, yaw_b=+55.9deg -> -u SW entrance gable, -v SE Lischeider Str!)
    # Matches ref_lischeid_0.jpg & ref_lischeid_portal.jpg 1:1!
    LCX, LCZ = -26459.0, 37024.4
    LY = max(tg4.height_at(LCX + dx, LCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    lyw = math.radians(+55.9)
    lu, lv = Vector((math.cos(lyw), math.sin(lyw), 0.0)), Vector((-math.sin(lyw), math.cos(lyw), 0.0))

    def lpt(lu_c, lv_c, lz):
        return fr.pt(LCX, LCZ, LY) + lu * lu_c + lv * lv_c + Z_UP * lz

    def lbox(lu_c, lv_c, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, lpt(lu_c, lv_c, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), lyw, mid, uv_sc)

    # Low dark stone street retaining wall along Lischeider Strasse (SE -v flank, ref_lischeid_0.jpg!)
    lbox(0.0, -7.35, -4.0, 1.05, 22.8, 0.65, M["plinth"], 2.4)

    # Heavy molded red-sandstone ashlar plinth (-5.0..1.45m) + dressed warm ochre-rose Buntsandstein ashlar hall nave (19.0 x 11.8m!)
    lbox(0.0, 0.0, -5.0, 1.45, 19.6, 12.4, M["bunt_sand"], 2.6)
    lbox(0.0, 0.0, 1.40, 8.85, 19.0, 11.8, M["sand"], 2.6)
    # Bold horizontal cornice molding & sandstone corner pilasters
    lbox(0.0, 0.0, 1.38, 1.62, 19.8, 12.6, M["bunt_sand"], 2.0)
    lbox(0.0, 0.0, 8.65, 8.95, 19.5, 12.3, M["bunt_sand"], 2.0)

    # 3 extra-tall slender round-arched white-grid Rundbogenfenster along BOTH SE & NW flanks!
    for sv_s in (-1.0, 1.0):
        for wu in (-4.8, 0.0, +4.8):
            lbox(wu, sv_s * 5.94, 2.05, 6.75, 1.56, 0.24, M["bunt_sand"], 1.4)
            ab.add_cyl(lpt(wu, sv_s * 5.84, 6.75), lpt(wu, sv_s * 6.08, 6.75), 0.78, 0.78, 14, M["bunt_sand"])
            lbox(wu, sv_s * 6.00, 2.20, 6.75, 1.16, 0.16, M["glass_lt"], 1.4)
            ab.add_cyl(lpt(wu, sv_s * 5.92, 6.75), lpt(wu, sv_s * 6.12, 6.75), 0.58, 0.58, 14, M["glass_lt"])
            # Crisp white lattice muntins (matching ref_lischeid_0.jpg!)
            for gm in (-0.30, 0.0, +0.30):
                lbox(wu + gm, sv_s * 6.09, 2.20, 7.15, 0.05, 0.05, M["frame_w"], 1.0)
            for gh in (2.8, 3.6, 4.4, 5.2, 6.0, 6.75):
                lbox(wu, sv_s * 6.09, gh - 0.03, gh + 0.03, 1.16, 0.05, M["frame_w"], 1.0)

    # SPECTACULAR TEMPLE-LIKE SW ENTRANCE GABLE (-u = -9.5m, matching ref_lischeid_0.jpg & ref_lischeid_portal.jpg 1:1!)
    # 1) Stepped triple-molded round-arched sandstone portal + proud dark bronze double doors clipping lower circle cleanly!
    lbox(-9.60, 0.0, 1.40, 3.65, 0.42, 2.95, M["bunt_sand"], 1.4)
    ab.add_cyl(lpt(-9.42, 0.0, 3.65), lpt(-9.80, 0.0, 3.65), 1.48, 1.48, 16, M["bunt_sand"])
    ab.add_cyl(lpt(-9.50, 0.0, 3.65), lpt(-9.85, 0.0, 3.65), 1.24, 1.24, 16, M["sand"])
    ab.add_cyl(lpt(-9.58, 0.0, 3.65), lpt(-9.90, 0.0, 3.65), 0.98, 0.98, 16, M["glass"])
    # Proud sandstone portal jambs & dark bronze double doors (outer face -9.96m clips lower arch cleanly -> pure semicircle!)
    lbox(-9.76, -1.22, 1.40, 3.68, 0.36, 0.50, M["bunt_sand"], 1.4)
    lbox(-9.76, +1.22, 1.40, 3.68, 0.36, 0.50, M["bunt_sand"], 1.4)
    lbox(-9.78, 0.0, 1.42, 3.68, 0.36, 1.98, M["dark"], 1.2)
    lbox(-9.97, 0.0, 1.46, 3.64, 0.06, 0.08, M["gold"], 1.0)
    lbox(-9.97, 0.0, 3.62, 3.74, 0.08, 2.02, M["dark"], 1.0)
    # 2) Flanking pair of extra-tall slender round-arched white-grid windows at v = +-3.8m!
    for wv in (-3.8, +3.8):
        lbox(-9.56, wv, 2.00, 6.85, 0.24, 1.50, M["bunt_sand"], 1.4)
        ab.add_cyl(lpt(-9.46, wv, 6.85), lpt(-9.70, wv, 6.85), 0.75, 0.75, 14, M["bunt_sand"])
        lbox(-9.62, wv, 2.15, 6.85, 0.16, 1.12, M["glass_lt"], 1.4)
        ab.add_cyl(lpt(-9.54, wv, 6.85), lpt(-9.74, wv, 6.85), 0.56, 0.56, 14, M["glass_lt"])
        for gm in (-0.28, 0.0, +0.28):
            lbox(-9.71, wv + gm, 2.15, 7.25, 0.05, 0.05, M["frame_w"], 1.0)
        for gh in (2.8, 3.6, 4.4, 5.2, 6.0, 6.85):
            lbox(-9.71, wv, gh - 0.03, gh + 0.03, 0.05, 1.12, M["frame_w"], 1.0)
    # 3) Dark charcoal-slate Satteldach gable roof (z=8.80..14.3m) w/ sandstone gables (gable wall face at u=-9.90m)!
    add_gable_roof(ab, lpt(0.0, 0.0, 0.0), lu, lv, 19.8, 12.6, 8.80, 14.3, M["slate"], M["sand"], uv_s=2.4)
    # 4) ICONIC CARVED SANDSTONE BLIND-ARCH CROSS NICHE (Kreuznische) proud at u=-9.96..-10.14m (ref_lischeid_0.jpg!)
    lbox(-9.94, 0.0, 9.65, 11.45, 0.34, 2.38, M["bunt_sand"], 1.4)
    ab.add_cyl(lpt(-9.80, 0.0, 11.45), lpt(-10.12, 0.0, 11.45), 1.19, 1.19, 14, M["bunt_sand"])
    lbox(-10.02, 0.0, 9.75, 11.45, 0.24, 1.72, M["sand"], 1.4)
    ab.add_cyl(lpt(-9.90, 0.0, 11.45), lpt(-10.16, 0.0, 11.45), 0.86, 0.86, 14, M["sand"])
    lbox(-10.16, 0.0, 10.15, 11.55, 0.12, 0.24, M["dark"], 1.0)
    lbox(-10.16, 0.0, 10.82, 11.06, 0.12, 0.96, M["dark"], 1.0)

    # SOARING TWO-STAGE DARK-SLATE SW DACHREITER (-7.5m, z=12.0..28.6m!) -- matches ref_lischeid_0.jpg 1:1!
    lt = lpt(-7.5, 0.0, 0.0)
    # Stage 1: Square dark-slate base (3.8 x 3.8m, z=12.0..16.25m) w/ small front skylight & overhanging molded cornice
    lbox(-7.5, 0.0, 12.0, 16.25, 3.8, 3.8, M["slate"], 2.0)
    lbox(-9.44, 0.0, 14.3, 15.1, 0.14, 0.72, M["frame_w"], 1.0)
    lbox(-9.48, 0.0, 14.4, 15.0, 0.08, 0.56, M["glass"], 1.0)
    lbox(-7.5, 0.0, 16.05, 16.40, 4.45, 4.45, M["slate"], 1.8)
    # Stage 2: Octagonal dark-slate belfry (16.25..20.65m, r=1.68m) w/ round-arched dark louvers & CRISP FRONT CLOCK!
    add_uv_cyl(ab, lt + Z_UP * 16.25, lt + Z_UP * 20.65, 1.68, 1.64, 8, M["slate"], 2.0)
    for k in range(8):
        ang = lyw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        if k == 4:
            # Front SW (-u) face: proud round black-and-white tower clock! (ref_lischeid_0.jpg!)
            add_uv_box(ab, lt + fd * 1.60 + Z_UP * 18.8, Vector((0.30, 1.32, 1.32)), ang, M["slate"], 1.2)
            add_w107_sign(ab, lt + fd * 1.78 + Z_UP * 18.8, fd, 1.26, 1.26, "clock_black", M["atlas"], M["slate"], 0.10)
        elif k in (2, 6, 0):
            # Side & rear faces: tall round-arched dark belfry louvers
            add_uv_box(ab, lt + fd * 1.60 + Z_UP * 18.8, Vector((0.22, 0.90, 1.72)), ang, M["dark"], 1.0)
    # Tall 4-ring concave-flared 8-sided dark-slate spire (20.35..26.85m -> 0 sky seam!) + golden orb & 1855 weathervane!
    for (z0, z1, r0, r1) in [
        (20.35, 21.45, 2.06, 1.56),
        (21.35, 22.85, 1.56, 1.08),
        (22.75, 24.75, 1.08, 0.56),
        (24.65, 26.85, 0.56, 0.10),
    ]:
        add_uv_cyl(ab, lt + Z_UP * z0, lt + Z_UP * z1, r0, r1, 8, M["slate"], 2.0)
    ab.add_cyl(lt + Z_UP * 26.7, lt + Z_UP * 28.9, 0.055, 0.025, 6, M["dark"])
    add_uv_cyl(ab, lt + Z_UP * 27.3, lt + Z_UP * 27.72, 0.25, 0.25, 8, M["gold"], 1.0)
    add_uv_box(ab, lt + Z_UP * 28.4, Vector((1.15, 0.05, 0.26)), lyw, M["dark"], 1.0)

    # Plaque on SE Lischeider Strasse retaining wall + verified B 3 verge sign!
    add_w107_sign(ab, lpt(-1.8, -7.72, 0.52), -lv, 4.0, 0.96, "lisch_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, -26483.7, 37078.7, "sign_lischeid", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+58.6)), math.sin(math.radians(+58.6)), 0.0)))

    # 10 Authentic 3D Schwalm-Eder Fachwerk Houses along Lischeider Strasse (B 3)
    hero_fw_lsc = [
        (-26451.6, 36997.7, 13.8, 12.3,  -42.4, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (-26438.8, 37045.1, 16.6, 12.5, -143.0, 8.6, 4.0, M["oak_red"], M["cream"]),
        (-26483.0, 37001.4, 14.2, 11.2, -133.3, 8.4, 3.8, M["oak_dk"],  M["ochre"]),
        (-26444.3, 37062.0, 16.0,  8.1, +136.9, 8.2, 3.8, M["oak_red"], M["white"]),
        (-26448.2, 36983.9, 11.2,  9.8, -132.5, 8.2, 3.8, M["oak_dk"],  M["cream"]),
        (-26429.3, 37058.1, 11.4, 10.0,  +39.9, 8.0, 3.6, M["oak_red"], M["white"]),
        (-26450.0, 37073.3, 13.7,  8.6,  +33.1, 8.0, 3.6, M["oak_dk"],  M["ochre"]),
        (-26460.9, 37077.4, 10.3,  8.0,  -49.7, 8.4, 3.8, M["oak_red"], M["cream"]),
        (-26492.1, 36980.3, 12.0,  9.7,  +29.6, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (-26404.6, 37012.9, 12.3, 11.2,  +31.0, 8.0, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_lsc:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-26625.0 <= bcx <= -26312.0 and 36880.0 <= bcz <= 37178.0):
            continue
        if math.hypot(bcx - LCX, bcz - LCZ) < 19.0 or math.hypot(bcx + 26483.7, bcz - 37078.7) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_lsc):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[LSC] Built 1:1 1855 Rundbogenstil Dorfkirche Lischeid (Cross-Niche Gable + Bronze Portal) + B 3 + 10 Fachwerk + {built} homes", flush=True)
    return export_w107_glb(ab, mats, "Gilserberg_Lischeid_Dorfkirche", "gilserberg_lischeid_dorfkirche")


def main():
    with open(os.path.join(SCRIPT_DIR, "wave107_scene_data.json"), "r", encoding="utf-8") as f:
        scene = json.load(f)

    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_allmuthshausen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_malkomes.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_blankenheim.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_lischeid.json"))

    results = {}
    for key, fn, sdata, tg in [
        ("homberg_allmuthshausen_kirche",    build_allmuthshausen, scene["allmuthshausen"], tg1),
        ("schenklengsfeld_malkomes_kapelle", build_malkomes,       scene["malkomes"],       tg2),
        ("bebra_blankenheim_kloster_1229",   build_blankenheim,    scene["blankenheim"],    tg3),
        ("gilserberg_lischeid_dorfkirche",   build_lischeid,       scene["lischeid"],       tg4),
    ]:
        tris, kb = fn(sdata, tg)
        results[key] = {"tris": tris, "kb": round(kb, 1), "mb": round(kb / 1024.0, 2)}

    print("\n=== WAVE 107 (500-LANDMARK MILESTONE!) BUILD SUMMARY ===")
    for k, v in results.items():
        print(f"  {k:42s}: {v['tris']:6d} tris | {v['mb']:.2f} MB")
    print("[DONE] Wave 107 built successfully.")


if __name__ == "__main__":
    main()
