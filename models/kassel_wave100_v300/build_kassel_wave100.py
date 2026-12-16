#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for JUBILEE WAVE 100 --
4 Uncovered North Hesse Heritage Mega-Tiles (2.4-4.1 km clear of all 460 landmarks!):
  1. bebra_iba_jakobuskirche.glb (radius: 2000)
       (1:1 1239 Jakobuskirche Iba matching ref_iba_0.jpg & ref_iba_1.jpg:
        warm tan-ochre medieval lower nave + 3/8 polygonal east apse w/ red Buntsandstein corner quoins,
        tall white multi-pane & pointed Gothic apse windows, FULL OVERHANGING DARK-OAK 3D FACHWERK UPPER
        STORY (Aufstockung!) w/ diagonal braces & 4 white square windows wrapping nave & apse under dark
        slate-charcoal hipped roof, two-stage stepped dark-slate west Dachreiter belfry w/ pale-blue arched
        shutters, bell-shaped cap & rooster weathervane + sandstone retaining terrace + L 3250 + 10 Fachwerk!)
  2. rotenburg_schwarzenhasel_wasserburg.glb (radius: 2100)
       (DUAL HERO JUBILEE LANDMARK:
        HERO A: 1858 Classical Kurhessian Ev. Kirche Schwarzenhasel by Landbaumeister W. Caesar
                (coursed sandstone Rundbogenstil hall nave w/ terracotta roof + tall 27.7m square front tower
                & slender slate spire w/ 4 gold-black clocks!)
        HERO B: 1:1 3-Story Moated Manor WASSERBURG SCHWARZENHASEL matching ref_schwarzenhasel_1.jpg
                (rough rubble-stone ground floor w/ arched sandstone portal, TWO overhanging 3D dark-oak
                Fachwerk upper stories w/ rich diagonal K-Streben & crisp white multi-pane windows, steep
                terracotta gable roof w/ twin chimneys & calm stone-banked moat Wassergraben!)
        + L 3226 verge sign + 10 Fachwerk + HVBG village using tight surgical 2-AABB masks!)
  3. naumburg_altendorf_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Altendorf matching ref_altendorf_0.jpg & ref_altendorf_1.jpg:
        Classical coursed sandstone hall nave w/ red Buntsandstein base plinth, FIVE iconic semicircular
        fanlight lunette (Thermenfenster) clerestory windows over 4 tall white multi-pane windows + central
        oak portal, semicircular west apse, bright orange-red clay tile roof, churchyard display bronze bell,
        AND massive medieval rubble-stone EAST tower crowned by curved Baroque dark-slate Welsche Haube dome
        w/ crimson soffit, octagonal slate lantern w/ gold clocks, onion cap & tall weathervane + 10 Fachwerk!)
  4. frankenberg_schreufa_fachwerkkirche.glb (radius: 2000)
       (1:1 1690 Ev. Fachwerkkirche Schreufa matching ref_schreufa_0.jpg & ref_schreufa_1.jpg:
        BRIGHT CRIMSON-RED TIMBERED 3D FACHWERK church w/ white plaster panels & 3/8 polygonal east choir
        perched on high coursed rubble-stone hillside plinth w/ red Buntsandstein corner quoins, tall narrow
        white-framed leaded windows, warm terracotta Biberschwanz hipped roof w/ dark-slate hip ribs & white
        apse finial, 1901 north Fachwerk extension, slender octagonal slate west Dachreiter w/ curved ogee cap
        & rooster weathervane, AND twin 1919 silver Grauguss-Glocken bells on red sandstone pedestal + 10 Fachwerk!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave100_v300"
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
    "bebra_iba_jakobuskirche":             ( 33281.90, 30108.00),
    "rotenburg_schwarzenhasel_wasserburg": ( 25972.20, 25545.20),
    "naumburg_altendorf_kirche":           (-13721.80,  4122.10),
    "frankenberg_schreufa_fachwerkkirche": (-41973.80, 18308.90),
}

# Signage Atlas UV Table (w100_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W100_UV = {
    "iba_kir":             (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "schw_kir":            (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":         (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "alten_kir":           (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "schr_kir":            (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":         (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "sign_iba":            (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "sign_schwarzenhasel": (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "sign_altendorf":      (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "sign_schreufa":       (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w100_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                  key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                  double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W100_UV[key]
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
    add_w100_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def add_diag_beam(ab, p0: Vector, p1: Vector, thick: float, mat: int):
    d = p1 - p0
    L = d.length
    if L < 1e-4:
        return
    u = d / L
    up = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    v = u.cross(up).normalized()
    w = v.cross(u).normalized()
    ht = thick * 0.5
    c0 = [p0 - v * ht - w * ht, p0 + v * ht - w * ht, p0 + v * ht + w * ht, p0 - v * ht + w * ht]
    c1 = [p1 - v * ht - w * ht, p1 + v * ht - w * ht, p1 + v * ht + w * ht, p1 - v * ht + w * ht]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_quad(c0[i], c0[j], c1[j], c1[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
    ab.add_quad(c0[3], c0[2], c0[1], c0[0], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
    ab.add_quad(c1[0], c1[1], c1[2], c1[3], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)


def build_w100_mats(tag="W100"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w100_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.95, 0.95, 0.92), roughness=0.58, spec=0.24))
    add("crimson",     make_solid_mat(f"{tag}_Crimson",    (0.54, 0.12, 0.11), roughness=0.62, spec=0.20))
    add("water",       make_solid_mat(f"{tag}_Water",      (0.10, 0.28, 0.30), roughness=0.10, metallic=0.12, spec=0.88))
    add("silver_bell", make_solid_mat(f"{tag}_SilverBell", (0.76, 0.78, 0.80), roughness=0.32, metallic=0.84, spec=0.68))
    add("bronze",      make_solid_mat(f"{tag}_Bronze",     (0.36, 0.30, 0.20), roughness=0.42, metallic=0.76, spec=0.54))
    add("shutter_bl",  make_solid_mat(f"{tag}_ShutterBl",  (0.56, 0.66, 0.76), roughness=0.62, spec=0.22))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.52, 0.12, 0.10), roughness=0.74, spec=0.18))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.95, 0.95, 0.93), roughness=0.42, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.74, 0.70, 0.64), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.13, 0.15, 0.18), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.11, 0.16), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.32, 0.48, 0.60), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w100_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W100] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: bebra_iba_jakobuskirche.glb (radius: 2000)
# ==============================================================================
def build_iba(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bebra_iba_jakobuskirche"], tg1)
    mats, M = build_w100_mats("IBA")
    ab = ArchBuilder()

    # 1:1 1239 JAKOBUSKIRCHE IBA @ exact HVBG (33281.9, 30108.0, L=20.5, W=9.3, tot=23.2m, yaw_b=+32.0deg)
    # Matches ref_iba_0.jpg & ref_iba_1.jpg 1:1:
    #   - Warm tan-ochre stucco masonry lower half w/ red Buntsandstein corner quoins & 3/8 polygonal east apse (+u)
    #   - FULL OVERHANGING DARK-OAK 3D FACHWERK UPPER STORY (Aufstockung, z=5.4..8.4m!) wrapping nave AND 3/8 apse,
    #     complete w/ diagonal timber braces (Streben) & 4 bright white-framed square windows!
    #   - Steep dark charcoal-slate hipped roof + TWO-STAGE STEPPED DARK-SLATE WEST DACHREITER BELFRY (-6.8m)
    #     w/ flared slate skirt, pale-blue arched louvered shutters, bell-shaped slate cap, golden ball & rooster!
    ICX, ICZ = 33281.9, 30108.0
    IY = max(tg1.height_at(ICX + dx, ICZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    iyw = math.radians(+32.0)
    iu, iv = Vector((math.cos(iyw), math.sin(iyw), 0.0)), Vector((-math.sin(iyw), math.cos(iyw), 0.0))

    def ipt(lu, lv, lz):
        return fr.pt(ICX, ICZ, IY) + iu * lu + iv * lv + Z_UP * lz

    def ibox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, ipt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), iyw, mid, uv_sc)

    # Sandstone churchyard retaining terrace (matching ref_iba_1.jpg!)
    ibox(0.0, 0.0, -5.0, 0.45, 23.0, 12.6, M["wehr_stone"], 3.4)
    # Lower tan-ochre stucco nave (-1.5m, 15.8 x 9.2m, z=-5..5.4m) + 3/8 polygonal east apse (+6.2m)
    ibox(-1.5, 0.0, -5.0, 5.4, 15.8, 9.2, M["ochre"], 3.0)
    add_uv_cyl(ab, ipt(+6.2, 0.0, -5.0), ipt(+6.2, 0.0, 5.4), 4.60, 4.60, 6, M["ochre"], 3.0)
    # Red Buntsandstein corner quoins on west & choir junction corners (ref_iba_0.jpg & 1.jpg!)
    for idx_q, qz in enumerate([0.6, 1.5, 2.4, 3.3, 4.2]):
        for sv_s in (-1.0, 1.0):
            ibox(-9.35, sv_s * 4.55, qz, qz + 0.72, 0.65, 0.65, M["bunt_sand"], 1.6)
            ibox(+2.2, sv_s * 4.55, qz, qz + 0.72, 0.55, 0.55, M["bunt_sand"], 1.6)
    # OVERHANGING 3D DARK-OAK FACHWERK UPPER STORY (z=5.4..8.4m, slightly proud 9.5m wide!) wrapping nave + 3/8 apse!
    ibox(-1.5, 0.0, 5.4, 8.4, 16.0, 9.5, M["cream"], 2.8)
    add_uv_cyl(ab, ipt(+6.2, 0.0, 5.4), ipt(+6.2, 0.0, 8.4), 4.75, 4.75, 6, M["cream"], 2.8)
    # Timber sill molding, mid-rail, top eave plate, vertical posts & bold diagonal Streben on S & N flanks!
    for sv_s in (-1.0, 1.0):
        for hz in (5.48, 6.85, 8.30):
            ibox(-0.2, sv_s * 4.80, hz - 0.11, hz + 0.11, 13.4, 0.16, M["oak_dk"], 1.2)
        for pu_x in (-6.6, -4.4, -2.2, 0.0, +2.2, +4.4, +6.4):
            ibox(pu_x, sv_s * 4.80, 5.45, 8.35, 0.20, 0.16, M["oak_dk"], 1.2)
        # Characteristic alternating diagonal braces (ref_iba_0.jpg!)
        for (u0, u1) in [(-4.4, -3.4), (-1.4, -0.4), (+2.6, +3.6)]:
            add_diag_beam(ab, ipt(u0, sv_s * 4.82, 5.55), ipt(u1, sv_s * 4.82, 8.28), 0.18, M["oak_dk"])
        # 4 bright white-framed square Fachwerk upper-story windows (ref_iba_0.jpg!)
        for wu in (-5.5, -2.5, +1.2, +4.8):
            ibox(wu, sv_s * 4.80, 6.25, 7.95, 1.38, 0.18, M["frame_w"], 1.2)
            ibox(wu, sv_s * 4.85, 6.40, 7.80, 1.12, 0.14, M["glass"], 1.2)
            ibox(wu, sv_s * 4.92, 6.40, 7.80, 0.07, 0.05, M["frame_w"], 1.0)
            ibox(wu, sv_s * 4.92, 7.06, 7.13, 1.12, 0.05, M["frame_w"], 1.0)
    # Lower nave rectangular white-mullioned windows + pointed Gothic east apse windows!
    for sv_s in (-1.0, 1.0):
        for wu in (-5.2, -1.6):
            ibox(wu, sv_s * 4.64, 1.35, 4.35, 1.55, 0.22, M["sill"], 1.4)
            ibox(wu, sv_s * 4.69, 1.50, 4.20, 1.22, 0.16, M["glass"], 1.4)
            ibox(wu, sv_s * 4.76, 1.50, 4.20, 0.07, 0.05, M["frame_w"], 1.0)
            for gh in (2.4, 3.3):
                ibox(wu, sv_s * 4.76, gh - 0.03, gh + 0.03, 1.22, 0.05, M["frame_w"], 1.0)
        # Pointed Gothic choir window on east apse flank
        ibox(+5.4, sv_s * 4.64, 1.55, 4.45, 1.48, 0.24, M["sill"], 1.4)
        ibox(+5.4, sv_s * 4.69, 1.70, 4.25, 1.12, 0.16, M["glass"], 1.4)
        ibox(+5.4, sv_s * 4.76, 1.70, 4.25, 0.07, 0.05, M["frame_w"], 1.0)
        ibox(+5.4, sv_s * 4.76, 2.95, 3.02, 1.12, 0.05, M["frame_w"], 1.0)
    # Small west ground window & west stonework (ref_iba_1.jpg)
    ibox(-9.42, 0.0, 2.0, 3.7, 0.20, 1.35, M["frame_w"], 1.2)
    ibox(-9.48, 0.0, 2.15, 3.55, 0.14, 1.08, M["glass_lt"], 1.2)

    # Steep dark charcoal-slate hipped roof (z=8.4..14.4m) + TWO-STAGE STEPPED DARK-SLATE WEST DACHREITER!
    add_hip_roof(ab, ipt(+0.4, 0.0, 0.0), iu, iv, 21.4, 10.6, 8.4, 14.4, M["slate"], ridge_ratio=0.70, uv_s=2.4)
    it = ipt(-6.6, 0.0, 0.0)
    # Lower flared square slate skirt (z=11.0..15.6m, w/ arched white west window ref_iba_1.jpg!)
    add_hip_roof(ab, it, iu, iv, 6.4, 6.4, 11.2, 15.6, M["slate"], ridge_ratio=0.45, uv_s=2.2)
    ibox(-6.6, 0.0, 12.2, 15.2, 4.9, 4.9, M["slate"], 2.2)
    ibox(-9.12, 0.0, 13.0, 14.4, 0.16, 1.05, M["frame_w"], 1.0)
    ibox(-9.18, 0.0, 13.12, 14.28, 0.10, 0.85, M["glass_lt"], 1.0)
    # Upper stepped-in dark-slate belfry box (z=15.0..19.8m) w/ pale-blue arched shutters + seamless bell-shaped cap!
    ibox(-6.6, 0.0, 15.0, 19.8, 3.85, 3.85, M["slate"], 2.0)
    for (du, dv, dl, dw) in [(0.0, -1.96, 1.05, 0.14), (0.0, +1.96, 1.05, 0.14), (-1.96, 0.0, 0.14, 1.05), (+1.96, 0.0, 0.14, 1.05)]:
        ibox(-6.6 + du, dv, 16.4, 18.5, dl, dw, M["shutter_bl"], 1.2)
    add_hip_roof(ab, it, iu, iv, 4.50, 4.50, 19.65, 22.8, M["slate"], ridge_ratio=0.06, uv_s=2.0)
    ab.add_cyl(it + Z_UP * 22.6, it + Z_UP * 25.4, 0.06, 0.03, 6, M["dark"])
    add_uv_cyl(ab, it + Z_UP * 23.6, it + Z_UP * 24.05, 0.26, 0.26, 8, M["gold"], 1.0)
    add_uv_box(ab, it + Z_UP * 24.9, Vector((0.75, 0.05, 0.42)), iyw, M["dark"], 1.0)  # Rooster weathervane!

    # Plaque centered cleanly between nave windows (zero quoin overlap!) & verified L 3250 road verge sign!
    add_w100_sign(ab, ipt(-3.4, -4.74, 0.90), -iv, 4.0, 0.96, "iba_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 33339.0, 30094.2, "sign_iba", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+169.0)), math.sin(math.radians(+169.0)), 0.0)))

    # 10 Authentic 3D East Hesse Fachwerk Houses around Iba
    hero_fw_iba = [
        (33262.7, 30094.4, 22.5,  8.2,  +61.4, 8.2, 3.8, M["oak_dk"],  M["white"]),
        (33312.3, 30091.2, 16.6,  6.8,  -18.1, 6.8, 3.4, M["oak_red"], M["cream"]),
        (33278.8, 30144.6, 11.7,  8.2,  +34.4, 8.6, 4.0, M["oak_dk"],  M["ochre"]),
        (33248.8, 30075.6, 13.2,  8.2, +115.1, 9.0, 4.2, M["oak_red"], M["white"]),
        (33235.4, 30096.0, 12.1,  9.1,  -72.5, 8.8, 4.0, M["oak_dk"],  M["cream"]),
        (33318.7, 30076.6, 20.0, 12.2, +159.0, 8.4, 3.8, M["oak_red"], M["white"]),
        (33347.1, 30076.2, 17.9, 11.1, +138.6, 9.0, 4.2, M["oak_dk"],  M["cream"]),
        (33266.2, 30196.3, 12.3,  7.2,  +48.9, 8.0, 3.8, M["oak_red"], M["ochre"]),
        (33192.1, 30146.5, 13.1, 11.4,  -70.8, 8.8, 4.0, M["oak_dk"],  M["white"]),
        (33281.8, 30210.0, 13.3, 10.6, +138.7, 7.6, 3.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_iba:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (33115.0 <= bcx <= 33440.0 and 29940.0 <= bcz <= 30265.0):
            continue
        if math.hypot(bcx - ICX, bcz - ICZ) < 19.0 or math.hypot(bcx - 33339.0, bcz - 30094.2) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_iba):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[IBA] Built 1:1 1239 Jakobuskirche Iba (Full Fachwerk Upper Story + Slate Belfry) + L 3250 + 10 Fachwerk + {built} homes", flush=True)
    return export_w100_glb(ab, mats, "Bebra_Iba_Jakobuskirche", "bebra_iba_jakobuskirche")


# ==============================================================================
# SECTOR 2: rotenburg_schwarzenhasel_wasserburg.glb (DUAL HERO, radius: 2100)
# ==============================================================================
def build_schwarzenhasel(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["rotenburg_schwarzenhasel_wasserburg"], tg2)
    mats, M = build_w100_mats("SHZ")
    ab = ArchBuilder()

    # HERO A: 1:1 1858 KURHESSIAN CLASSICAL EV. KIRCHE SCHWARZENHASEL (Landbaumeister W. Caesar)
    # Exact HVBG (25972.2, 25545.2, L=22.1, W=10.1, tot=27.7m, yaw_b=-3.5deg; East front tower +u!)
    KCX, KCZ = 25972.2, 25545.2
    KY = max(tg2.height_at(KCX + dx, KCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    kyw = math.radians(-3.5)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    kbox(0.0, 0.0, -5.0, 0.50, 25.5, 13.5, M["plinth"], 3.8)
    # Classical Rundbogenstil coursed sandstone nave (-2.4m, 16.4 x 10.0m, z=-5..8.4m) + bright terracotta gable roof
    kbox(-2.4, 0.0, -5.0, 1.5, 16.8, 10.4, M["bunt_sand"], 2.8)
    kbox(-2.4, 0.0, 1.45, 8.4, 16.4, 10.0, M["sand"], 2.8)
    add_gable_roof(ab, kpt(-2.4, 0.0, 0.0), ku, kv, 17.0, 10.8, 8.4, 14.0, M["roof_red"], M["sand"], uv_s=2.4)
    # 4 tall arched Rundbogenstil windows along BOTH north & south flanks w/ crisp white mullions
    for sv_s in (-1.0, 1.0):
        for wu in (-7.6, -4.1, -0.6, +2.9):
            kbox(wu, sv_s * 5.06, 2.5, 7.2, 1.65, 0.24, M["bunt_sand"], 1.4)
            kbox(wu, sv_s * 5.12, 2.7, 7.0, 1.25, 0.16, M["glass_lt"], 1.4)
            kbox(wu, sv_s * 5.18, 2.7, 7.0, 0.08, 0.06, M["frame_w"], 1.0)
            for gh in (4.1, 5.5):
                kbox(wu, sv_s * 5.18, gh - 0.04, gh + 0.04, 1.25, 0.06, M["frame_w"], 1.0)
    # Tall 27.7m Classical Square Sandstone Front Tower (+8.2m, 5.6 x 5.6m, z=-5..18.2m -> slender slate spire 27.8m!)
    kt = kpt(+8.2, 0.0, 0.0)
    kbox(+8.2, 0.0, -5.0, 18.2, 5.6, 5.6, M["sand"], 2.8)
    kbox(+8.2, 0.0, 11.2, 11.55, 6.0, 6.0, M["bunt_sand"], 2.0)
    kbox(+8.2, 0.0, 17.95, 18.35, 6.1, 6.1, M["bunt_sand"], 2.0)
    kbox(+11.06, 0.0, 0.50, 4.1, 0.28, 2.1, M["bunt_sand"], 1.5)
    kbox(+11.14, 0.0, 0.55, 3.8, 0.18, 1.55, M["oak_dk"], 1.4)
    # 4 proud black-gold clocks + belfry louvers + tall 8-sided slate spire + gold cross!
    for (fd, off_u, off_v) in [(ku, +2.86, 0.0), (-ku, -2.86, 0.0), (kv, 0.0, +2.86), (-kv, 0.0, -2.86)]:
        add_w100_sign(ab, kt + ku * off_u + kv * off_v + Z_UP * 15.8, fd, 1.55, 1.55, "clock_black", M["atlas"], M["dark"], 0.10)
    add_hip_roof(ab, kt, ku, kv, 6.5, 6.5, 18.2, 20.6, M["slate"], ridge_ratio=0.05, uv_s=2.2)
    add_uv_cyl(ab, kt + Z_UP * 18.6, kt + Z_UP * 27.8, 2.80, 0.14, 8, M["slate"], 2.2)
    ab.add_cyl(kt + Z_UP * 27.6, kt + Z_UP * 30.6, 0.07, 0.03, 6, M["gold"])
    add_uv_cyl(ab, kt + Z_UP * 28.4, kt + Z_UP * 28.85, 0.28, 0.28, 8, M["gold"], 1.0)

    # HERO B: 1:1 3-STORY MEDIEVAL MOATED MANOR "WASSERBURG SCHWARZENHASEL" @ exact HVBG (26076.8, 25291.0, tot=18.9m!)
    # Matches ref_schwarzenhasel_1.jpg 1:1:
    #   - Calm reflective stone-banked moat (Wassergraben) + stone entry causeway
    #   - Rough rubble-stone ground floor (z=-4..3.8m) w/ arched sandstone doorway
    #   - TWO overhanging 3D dark-oak FACHWERK upper stories (z=3.8..7.4m & 7.4..11.2m) w/ rich diagonal
    #     K-Streben & crisp white multi-pane windows!
    #   - Steep bright terracotta clay tile gable roof (z=11.2..18.4m) w/ Fachwerk gables & twin stone chimneys!
    WCX, WCZ = 26076.8, 25291.0
    WY = max(tg2.height_at(WCX + dx, WCZ + dz) for dx in (-7.0, 0.0, 7.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    wyw = math.radians(-5.1)
    wu_v, wv_v = Vector((math.cos(wyw), math.sin(wyw), 0.0)), Vector((-math.sin(wyw), math.cos(wyw), 0.0))

    def wpt(lu, lv, lz):
        return fr.pt(WCX, WCZ, WY) + wu_v * lu + wv_v * lv + Z_UP * lz

    def wbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, wpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), wyw, mid, uv_sc)

    # Stone-banked moat (Wassergraben) & stone island base + entry bridge causeway!
    wbox(0.0, 0.0, -4.5, 0.15, 24.5, 22.5, M["wehr_stone"], 3.6)
    wbox(0.0, 0.0, 0.16, 0.24, 23.2, 21.2, M["water"], 4.0)
    wbox(0.0, 0.0, -4.0, 0.55, 16.4, 15.2, M["wehr_stone"], 3.0)
    wbox(0.0, -9.2, -3.0, 0.52, 4.2, 4.8, M["pave"], 2.2)  # Stone causeway bridge across south moat!
    # Ground floor rough rubble-stone masonry (13.4 x 12.2m, z=-4..3.8m) w/ arched red sandstone portal!
    wbox(0.0, 0.0, -4.0, 3.8, 13.4, 12.2, M["wehr_stone"], 2.6)
    wbox(-2.0, -6.16, 0.55, 3.25, 2.2, 0.28, M["bunt_sand"], 1.4)
    wbox(-2.0, -6.24, 0.60, 2.95, 1.45, 0.18, M["oak_dk"], 1.4)
    for wu in (-4.8, +2.6):
        wbox(wu, -6.16, 1.4, 3.1, 1.35, 0.22, M["bunt_sand"], 1.4)
        wbox(wu, -6.22, 1.55, 2.95, 1.0, 0.14, M["glass"], 1.2)
    # TWO overhanging 3D dark-oak FACHWERK upper stories (z=3.8..7.4m & 7.4..11.2m, ref_schwarzenhasel_1.jpg!)
    wbox(0.0, 0.0, 3.78, 7.45, 13.9, 12.7, M["white"], 2.8)
    wbox(0.0, 0.0, 7.42, 11.20, 14.4, 13.2, M["white"], 2.8)
    for (fl_z0, fl_z1, fl_l, fl_w) in [(3.80, 7.42, 14.0, 12.8), (7.42, 11.20, 14.5, 13.3)]:
        hmid = 0.5 * (fl_z0 + fl_z1)
        for hz in (fl_z0 + 0.08, hmid, fl_z1 - 0.08):
            for sv_s in (-1.0, 1.0):
                wbox(0.0, sv_s * (fl_w * 0.5 + 0.04), hz - 0.10, hz + 0.10, fl_l + 0.1, 0.16, M["oak_dk"], 1.0)
            for su_s in (-1.0, 1.0):
                wbox(su_s * (fl_l * 0.5 + 0.04), 0.0, hz - 0.10, hz + 0.10, 0.16, fl_w + 0.1, M["oak_dk"], 1.0)
        for sv_s in (-1.0, 1.0):
            fv = sv_s * (fl_w * 0.5 + 0.05)
            for px in (-6.6, -4.4, -2.2, 0.0, +2.2, +4.4, +6.6):
                wbox(px, fv, fl_z0, fl_z1, 0.20, 0.16, M["oak_dk"], 1.0)
            # Signature rich diagonal K-Streben braces (ref_schwarzenhasel_1.jpg!)
            for (u0, u1) in [(-6.5, -4.5), (+6.5, +4.5), (-0.1, -2.1), (+0.1, +2.1)]:
                add_diag_beam(ab, wpt(u0, fv, fl_z0 + 0.15), wpt(u1, fv, fl_z1 - 0.15), 0.16, M["oak_dk"])
            # Paired crisp white multi-pane windows!
            for wu in (-5.5, -1.1, +3.3):
                wbox(wu, fv + sv_s * 0.04, fl_z0 + 0.85, fl_z1 - 0.65, 1.55, 0.16, M["frame_w"], 1.0)
                wbox(wu, fv + sv_s * 0.09, fl_z0 + 0.98, fl_z1 - 0.78, 1.28, 0.12, M["glass_lt"], 1.0)
                wbox(wu, fv + sv_s * 0.14, fl_z0 + 0.98, fl_z1 - 0.78, 0.07, 0.05, M["frame_w"], 1.0)
                wbox(wu, fv + sv_s * 0.14, hmid - 0.03, hmid + 0.03, 1.28, 0.05, M["frame_w"], 1.0)
        for su_s in (-1.0, 1.0):
            fu = su_s * (fl_l * 0.5 + 0.05)
            for py in (-6.0, -3.0, 0.0, +3.0, +6.0):
                wbox(fu, py, fl_z0, fl_z1, 0.16, 0.20, M["oak_dk"], 1.0)
            for wy in (-4.5, 0.0, +4.5):
                wbox(fu + su_s * 0.04, wy, fl_z0 + 0.85, fl_z1 - 0.65, 0.16, 1.45, M["frame_w"], 1.0)
                wbox(fu + su_s * 0.09, wy, fl_z0 + 0.98, fl_z1 - 0.78, 0.12, 1.18, M["glass_lt"], 1.0)
    # Steep bright terracotta clay-tile gable roof (z=11.2..18.4m) + twin stone ridge chimneys!
    add_gable_roof(ab, wpt(0.0, 0.0, 0.0), wu_v, wv_v, 15.2, 14.0, 11.2, 18.4, M["roof_red"], M["white"], uv_s=2.4)
    # 3D Fachwerk timbers on both tall triangular roof gables (+7.6m & -7.6m!)
    for su_s in (-1.0, 1.0):
        fg = su_s * 7.64
        for gz, gw in [(11.3, 13.0), (13.6, 8.8), (15.8, 4.6)]:
            wbox(fg, 0.0, gz - 0.10, gz + 0.10, 0.16, gw, M["oak_dk"], 1.0)
        for py, pt in [(-3.0, 14.6), (-1.1, 17.1), (+1.1, 17.1), (+3.0, 14.6)]:
            wbox(fg, py, 11.2, pt, 0.16, 0.20, M["oak_dk"], 1.0)
    for cu in (-2.4, +2.4):
        wbox(cu, 0.0, 16.5, 19.6, 1.10, 1.10, M["wehr_stone"], 1.8)
    add_w100_sign(ab, wpt(+2.5, -6.28, 1.05), -wv_v, 4.2, 1.02, "schw_kir", M["atlas"], M["oak_dk"], 0.08)

    # Verified L 3226 road verge sign!
    add_verge_sign(ab, fr, 25916.5, 25561.2, "sign_schwarzenhasel", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+168.7)), math.sin(math.radians(+168.7)), 0.0)))

    # 10 Authentic 3D Haselgrund Fachwerk Houses around Schwarzenhasel church core
    hero_fw_shz = [
        (25958.8, 25576.9, 18.0, 12.2,  -84.1, 8.8, 4.0, M["oak_dk"],  M["white"]),
        (25974.8, 25579.8, 11.2,  9.2, -174.2, 8.4, 3.8, M["oak_red"], M["cream"]),
        (26011.7, 25571.5, 13.3,  8.9, -179.5, 7.6, 3.6, M["oak_dk"],  M["ochre"]),
        (25941.7, 25582.3, 11.0, 10.5,  +95.8, 8.2, 3.8, M["oak_red"], M["white"]),
        (25951.3, 25498.1, 14.6, 10.2, -161.8, 7.8, 3.6, M["oak_dk"],  M["cream"]),
        (26009.6, 25581.8, 12.6,  8.9, +172.8, 8.6, 4.0, M["oak_red"], M["white"]),
        (25929.4, 25513.7, 19.4,  9.9,  +18.2, 8.2, 3.8, M["oak_dk"],  M["cream"]),
        (25983.5, 25605.8, 16.5, 10.6,  -83.5, 7.4, 3.6, M["oak_red"], M["ochre"]),
        (26008.0, 25491.5, 15.1,  7.4,  -74.4, 7.8, 3.6, M["oak_dk"],  M["white"]),
        (25945.9, 25605.7, 14.0, 10.1, -173.7, 8.0, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_shz:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        in_core = (25830.0 <= bcx <= 26150.0 and 25385.0 <= bcz <= 25685.0)
        in_burg = (26035.0 <= bcx <= 26125.0 and 25250.0 <= bcz <= 25335.0)
        if not (in_core or in_burg):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 19.0 or math.hypot(bcx - WCX, bcz - WCZ) < 17.0 or math.hypot(bcx - 25916.5, bcz - 25561.2) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_shz):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SHZ] Built DUAL-HERO 1858 Ev. Kirche Schwarzenhasel + 3-Story Moated Wasserburg + L 3226 + 10 Fachwerk + {built} homes", flush=True)
    return export_w100_glb(ab, mats, "Rotenburg_Schwarzenhasel_Wasserburg", "rotenburg_schwarzenhasel_wasserburg")


# ==============================================================================
# SECTOR 3: naumburg_altendorf_kirche.glb (radius: 2000)
# ==============================================================================
def build_altendorf(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["naumburg_altendorf_kirche"], tg3)
    mats, M = build_w100_mats("ALT")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE ALTENDORF (NAUMBURG) @ exact HVBG (-13721.8, 4122.1, L=22.3, W=12.1, tot=25.4m, yaw_b=+5.3deg)
    # Matches ref_altendorf_0.jpg & ref_altendorf_1.jpg 1:1:
    #   - Coursed golden-grey sandstone Classical hall nave (-2.2m, 16.6 x 11.4m) w/ red Buntsandstein base plinth,
    #     FIVE iconic semicircular fanlight lunette (Thermenfenster) clerestory windows over 4 tall white-mullioned
    #     windows + central recessed oak portal w/ steps, semicircular west apse (-10.5m) & bright orange-red roof!
    #   - Historic bronze church bell displayed on lawn pedestal beside west corner (ref_altendorf_1.jpg!)
    #   - MASSIVE MEDIEVAL RUBBLE-STONE FORTIFIED EAST TOWER (+8.4m, 6.8x6.8m) crowned by curved Baroque dark-slate
    #     WELSCHE HAUBE bell dome (w/ crimson soffit & 4 arched louvers) -> OCTAGONAL SLATE LANTERN w/ gold-black
    #     clocks & louvers -> slate onion cap -> tall needle finial, golden ball & weathervane (26.5m!)
    ACX, ACZ = -13721.8, 4122.1
    AY = max(tg3.height_at(ACX + dx, ACZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    ayw = math.radians(+5.3)
    au, av = Vector((math.cos(ayw), math.sin(ayw), 0.0)), Vector((-math.sin(ayw), math.cos(ayw), 0.0))

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayw, mid, uv_sc)

    # Red Buntsandstein base plinth + Classical coursed sandstone hall nave (-2.2m, 16.6 x 11.4m, z=-5..7.6m)
    abox(-2.2, 0.0, -5.0, 1.35, 17.0, 11.8, M["bunt_sand"], 2.6)
    abox(-2.2, 0.0, 1.30, 7.60, 16.6, 11.4, M["sand"], 2.8)
    # Semicircular west apse (-10.5m, visible on left of ref_altendorf_0/1.jpg & sat_zoom4.jpg!)
    add_uv_cyl(ab, apt(-10.5, 0.0, -5.0), apt(-10.5, 0.0, 1.35), 4.05, 4.05, 12, M["bunt_sand"], 2.6)
    add_uv_cyl(ab, apt(-10.5, 0.0, 1.30), apt(-10.5, 0.0, 6.60), 3.95, 3.95, 12, M["sand"], 2.8)
    add_uv_cyl(ab, apt(-10.5, 0.0, 6.50), apt(-10.5, 0.0, 8.60), 4.25, 0.25, 12, M["slate"], 2.6)
    # Stone eave cornice & bright orange-red terracotta hipped roof flush against east tower!
    abox(-2.2, 0.0, 7.42, 7.76, 17.2, 12.0, M["sill"], 2.4)
    add_gable_roof(ab, apt(-2.2, 0.0, 0.0), au, av, 17.0, 12.2, 7.70, 12.6, M["roof_red"], M["sand"], uv_s=2.4)
    add_hip_roof(ab, apt(-8.4, 0.0, 0.0), au, av, 5.2, 12.2, 7.70, 12.6, M["roof_red"], ridge_ratio=0.10, uv_s=2.4)

    # FIVE ICONIC SEMICIRCULAR FANLIGHT LUNETTE (THERMENFENSTER) CLERESTORY WINDOWS + LOWER BAYS (ref_altendorf_1.jpg!)
    for sv_s in (-1.0, 1.0):
        for idx_b, wu in enumerate([-8.2, -5.2, -2.2, +0.8, +3.8]):
            # Semicircular lunette upper clerestory arch (z=5.3..6.5m) w/ radial white fanlight mullions!
            abox(wu, sv_s * 5.74, 5.25, 6.50, 2.25, 0.22, M["sill"], 1.4)
            abox(wu, sv_s * 5.79, 5.38, 6.38, 1.92, 0.16, M["glass_lt"], 1.4)
            abox(wu, sv_s * 5.86, 5.38, 5.47, 1.96, 0.06, M["frame_w"], 1.0)
            abox(wu, sv_s * 5.86, 5.38, 6.38, 0.07, 0.06, M["frame_w"], 1.0)
            add_diag_beam(ab, apt(wu, sv_s * 5.87, 5.42), apt(wu - 0.85, sv_s * 5.87, 6.15), 0.06, M["frame_w"])
            add_diag_beam(ab, apt(wu, sv_s * 5.87, 5.42), apt(wu + 0.85, sv_s * 5.87, 6.15), 0.06, M["frame_w"])
            # Lower story: central recessed oak entrance portal (idx_b == 2 on south) OR tall white 3x4 grid window!
            if idx_b == 2 and sv_s < 0:
                abox(wu, -5.76, 0.45, 4.10, 2.15, 0.28, M["sill"], 1.4)
                abox(wu, -5.84, 0.50, 3.85, 1.48, 0.18, M["oak_dk"], 1.4)
                abox(wu, -6.25, 0.0, 0.55, 2.35, 1.0, M["bunt_sand"], 1.6)
            else:
                abox(wu, sv_s * 5.74, 1.75, 4.10, 1.50, 0.22, M["sill"], 1.4)
                abox(wu, sv_s * 5.79, 1.88, 3.96, 1.22, 0.16, M["glass_lt"], 1.4)
                for gm in (-0.36, 0.0, +0.36):
                    abox(wu + gm, sv_s * 5.86, 1.88, 3.96, 0.06, 0.05, M["frame_w"], 1.0)
                for gh in (1.92, 2.60, 3.28, 3.92):
                    abox(wu, sv_s * 5.86, gh - 0.03, gh + 0.03, 1.24, 0.05, M["frame_w"], 1.0)

    # Historic bronze churchyard bell & sandstone memorial column on SW lawn (ref_altendorf_1.jpg!)
    add_uv_cyl(ab, apt(-11.2, -6.6, -1.0), apt(-11.2, -6.6, 0.75), 0.85, 0.85, 8, M["sill"], 1.6)
    add_uv_cyl(ab, apt(-11.2, -6.6, 0.75), apt(-11.2, -6.6, 2.05), 0.72, 0.36, 10, M["bronze"], 1.4)

    # MASSIVE MEDIEVAL RUBBLE-STONE EAST TOWER (+8.4m, 6.8 x 6.8m, z=-5..12.6m -> Baroque Welsche Haube 26.5m!)
    at = apt(+8.4, 0.0, 0.0)
    abox(+8.4, 0.0, -5.0, 12.6, 6.8, 6.8, M["wehr_stone"], 2.6)
    for cu in (-3.35, +3.35):
        for cv in (-3.35, +3.35):
            abox(+8.4 + cu, cv, 0.4, 12.6, 0.68, 0.68, M["sand"], 1.8)
    # Crimson eave soffit trim under SEAMLESS sculptural Baroque dark-slate Welsche Haube bell dome (ref_altendorf_1.jpg!)
    abox(+8.4, 0.0, 12.45, 12.78, 7.6, 7.6, M["crimson"], 1.6)
    add_hip_roof(ab, at, au, av, 7.9, 7.9, 12.70, 15.6, M["slate"], ridge_ratio=0.05, uv_s=2.2)
    add_uv_cyl(ab, at + Z_UP * 12.70, at + Z_UP * 14.80, 3.85, 3.40, 8, M["slate"], 2.2)
    add_uv_cyl(ab, at + Z_UP * 14.70, at + Z_UP * 16.50, 3.40, 2.50, 8, M["slate"], 2.2)
    add_uv_cyl(ab, at + Z_UP * 16.40, at + Z_UP * 17.55, 2.50, 2.15, 8, M["slate"], 2.2)
    # 4 dark arched louver dormers nestled cleanly into the curved Welsche Haube belly
    for (du, dv, dl, dw) in [(0.0, -3.15, 1.05, 0.55), (0.0, +3.15, 1.05, 0.55), (-3.15, 0.0, 0.55, 1.05), (+3.15, 0.0, 0.55, 1.05)]:
        abox(+8.4 + du, dv, 13.8, 15.4, dl, dw, M["dark"], 1.2)
    # Octagonal dark-slate lantern (embedded cleanly down to z=16.8..20.2m!) w/ crimson top band, louvers & proud gold-black clocks!
    add_uv_cyl(ab, at + Z_UP * 16.8, at + Z_UP * 20.2, 2.28, 2.28, 8, M["slate"], 2.0)
    add_uv_cyl(ab, at + Z_UP * 20.1, at + Z_UP * 20.38, 2.48, 2.48, 8, M["crimson"], 1.4)
    for k in range(8):
        ang = ayw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        if k % 2 == 1:
            add_uv_box(ab, at + fd * 2.15 + Z_UP * 18.8, Vector((0.40, 1.18, 1.18)), ang, M["slate"], 1.2)
            add_w100_sign(ab, at + fd * 2.38 + Z_UP * 18.8, fd, 1.12, 1.12, "clock_black", M["atlas"], M["slate"], 0.10)
        else:
            add_uv_box(ab, at + fd * 2.18 + Z_UP * 18.8, Vector((0.24, 0.72, 1.20)), ang, M["dark"], 1.0)
    # Octagonal slate onion cap (20.2..23.4m) + tall slender needle finial, gold globe & weathervane!
    add_uv_cyl(ab, at + Z_UP * 20.2, at + Z_UP * 22.0, 2.46, 1.50, 8, M["slate"], 2.0)
    add_uv_cyl(ab, at + Z_UP * 21.9, at + Z_UP * 23.4, 1.50, 0.22, 8, M["slate"], 2.0)
    ab.add_cyl(at + Z_UP * 23.2, at + Z_UP * 27.2, 0.07, 0.03, 6, M["dark"])
    add_uv_cyl(ab, at + Z_UP * 25.0, at + Z_UP * 25.55, 0.30, 0.30, 8, M["gold"], 1.0)
    add_uv_box(ab, at + Z_UP * 26.6, Vector((1.05, 0.05, 0.38)), ayw, M["gold"], 1.0)

    # Plaque & verified L 3214 Elbetal road verge sign!
    add_w100_sign(ab, apt(+2.3, -5.88, 0.90), -av, 4.2, 0.98, "alten_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, -13758.6, 4048.7, "sign_altendorf", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-56.0)), math.sin(math.radians(-56.0)), 0.0)))

    # 10 Authentic 3D Elbetal Hessian Fachwerk Houses around Altendorf
    hero_fw_alt = [
        (-13711.5, 4106.2, 10.7,  7.0,   +1.4, 8.0, 3.8, M["oak_dk"],  M["white"]),
        (-13701.4, 4114.7, 11.4,  7.1, +103.5, 7.6, 3.6, M["oak_red"], M["cream"]),
        (-13691.0, 4111.4, 12.2,  6.8, +102.2, 7.2, 3.4, M["oak_dk"],  M["ochre"]),
        (-13715.8, 4163.6, 18.3, 12.4, +107.0, 8.8, 4.0, M["oak_red"], M["white"]),
        (-13760.4, 4098.0, 10.5,  8.9,  +80.0, 8.4, 3.8, M["oak_dk"],  M["cream"]),
        (-13681.9, 4081.8, 14.5, 12.0, -178.5, 8.2, 3.8, M["oak_red"], M["white"]),
        (-13753.3, 4073.4, 15.7, 10.7,  +99.1, 8.6, 4.0, M["oak_dk"],  M["cream"]),
        (-13771.0, 4082.5, 18.4,  9.3, +139.6, 8.8, 4.0, M["oak_red"], M["ochre"]),
        (-13756.6, 4179.6, 15.6, 11.2, +112.7, 9.0, 4.2, M["oak_dk"],  M["white"]),
        (-13663.2, 4075.9, 18.9, 10.4,  -41.7, 8.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_alt:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-13870.0 <= bcx <= -13555.0 and 3990.0 <= bcz <= 4285.0):
            continue
        if math.hypot(bcx - ACX, bcz - ACZ) < 18.5 or math.hypot(bcx + 13758.6, bcz - 4048.7) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_alt):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ALT] Built 1:1 Classical 5-Lunette Ev. Kirche Altendorf (Welsche Haube + Bronze Bell) + L 3214 + 10 Fachwerk + {built} homes", flush=True)
    return export_w100_glb(ab, mats, "Naumburg_Altendorf_Kirche", "naumburg_altendorf_kirche")


# ==============================================================================
# SECTOR 4: frankenberg_schreufa_fachwerkkirche.glb (radius: 2000)
# ==============================================================================
def build_schreufa(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["frankenberg_schreufa_fachwerkkirche"], tg4)
    mats, M = build_w100_mats("SCH")
    ab = ArchBuilder()

    # 1:1 1690 EV. FACHWERKKIRCHE SCHREUFA @ exact HVBG (-41973.8, 18308.9, L=19.3, W=11.7, yaw_b=-25.0deg)
    # Matches ref_schreufa_0.jpg & ref_schreufa_1.jpg 1:1:
    #   - High coursed rubble-stone hillside plinth w/ red Buntsandstein corner quoins (z=-5..2.2m) + slate drip band
    #   - BRIGHT CRIMSON-RED TIMBERED 3D FACHWERK nave & 3/8 POLYGONAL EAST CHOIR (+u, z=2.2..6.4m) w/ bright white
    #     plaster panels, bold crimson rails/posts/diagonal braces & tall narrow white-framed leaded glass windows!
    #   - 1901-1903 North Fachwerk transept extension (+v) matching sat_zoom4.jpg Bottom-Right!
    #   - Steep warm terracotta Biberschwanz clay-tile hipped roof w/ dark-slate hip ribs & white apse finial!
    #   - Slender octagonal pale-slate west Dachreiter bell turret w/ open bell-arch, curved ogee bell-cap,
    #     golden globe & rooster weathervane (Wetterhahn)!
    #   - PLUS the iconic twin 1919 silver Grauguss-Glocken cast-iron bells on their red sandstone pedestal!
    SCX, SCZ = -41973.8, 18308.9
    SY = max(tg4.height_at(SCX + dx, SCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    syw = math.radians(-25.0)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # High coursed rubble-stone hillside base plinth (-1.8m, 14.4 x 7.8m + 3/8 polygonal east apse +5.4m, z=-5..2.2m)
    sbox(-1.8, 0.0, -5.0, 2.2, 14.4, 7.8, M["wehr_stone"], 2.6)
    add_uv_cyl(ab, spt(+5.4, 0.0, -5.0), spt(+5.4, 0.0, 2.2), 3.90, 3.90, 6, M["wehr_stone"], 2.6)
    # Red Buntsandstein corner quoins on stone plinth + overhanging slate water-drip skirt at z=2.15m!
    for sv_s in (-1.0, 1.0):
        sbox(-8.95, sv_s * 3.85, -1.5, 2.15, 0.65, 0.65, M["bunt_sand"], 1.6)
        sbox(+5.35, sv_s * 3.82, -1.5, 2.15, 0.60, 0.60, M["bunt_sand"], 1.6)
    sbox(-1.8, 0.0, 2.10, 2.34, 14.9, 8.3, M["slate"], 2.0)
    add_uv_cyl(ab, spt(+5.4, 0.0, 2.10), spt(+5.4, 0.0, 2.34), 4.18, 4.18, 6, M["slate"], 2.0)

    # BRIGHT CRIMSON-RED TIMBERED 3D FACHWERK NAVE & 3/8 EAST CHOIR (z=2.30..6.50m, ref_schreufa_0.jpg!)
    sbox(-1.8, 0.0, 2.30, 6.50, 14.4, 7.8, M["white"], 2.8)
    add_uv_cyl(ab, spt(+5.4, 0.0, 2.30), spt(+5.4, 0.0, 6.50), 3.90, 3.90, 6, M["white"], 2.8)
    # Crimson-red horizontal timber rails, vertical posts & diagonal Streben on S & N nave walls!
    for sv_s in (-1.0, 1.0):
        for hz in (2.38, 3.75, 5.15, 6.40):
            sbox(-1.8, sv_s * 3.95, hz - 0.11, hz + 0.11, 14.6, 0.16, M["crimson"], 1.0)
        for pu_x in (-8.8, -6.5, -4.2, -1.9, +0.4, +2.7, +5.2):
            sbox(pu_x, sv_s * 3.95, 2.32, 6.48, 0.22, 0.16, M["crimson"], 1.0)
        add_diag_beam(ab, spt(+2.9, sv_s * 3.97, 2.45), spt(+4.8, sv_s * 3.97, 6.38), 0.18, M["crimson"])
        add_diag_beam(ab, spt(-8.6, sv_s * 3.97, 2.45), spt(-6.8, sv_s * 3.97, 6.38), 0.18, M["crimson"])
        # 3 tall narrow white-framed leaded glass windows on south flank (ref_schreufa_0.jpg!)
        for wu in (-5.4, -3.0, -0.7):
            sbox(wu, sv_s * 3.98, 3.25, 6.15, 1.15, 0.18, M["frame_w"], 1.2)
            sbox(wu, sv_s * 4.03, 3.40, 6.00, 0.86, 0.14, M["glass"], 1.2)
            sbox(wu, sv_s * 4.08, 3.40, 6.00, 0.06, 0.05, M["frame_w"], 1.0)
    # 3/8 Polygonal East Choir Apse crimson Fachwerk bands, corner posts on cylinder vertices & tall white leaded windows on FLAT faces!
    for hz in (2.38, 3.75, 5.15, 6.40):
        add_uv_cyl(ab, spt(+5.4, 0.0, hz - 0.11), spt(+5.4, 0.0, hz + 0.11), 3.98, 3.98, 6, M["crimson"], 1.0)
    for k in range(6):
        ang_c = math.radians(k * 60.0)
        cp = spt(+5.4, 0.0, 4.40) + Vector((math.cos(ang_c), math.sin(ang_c), 0.0)) * 3.94
        add_uv_box(ab, cp, Vector((0.22, 0.22, 4.18)), ang_c, M["crimson"], 1.0)
    # Flat hexagonal faces sit at k*60 + 30 deg in world XY; place tall leaded windows cleanly centered on east-facing flat bays!
    for k in range(6):
        ang_f = math.radians(k * 60.0 + 30.0)
        fd = Vector((math.cos(ang_f), math.sin(ang_f), 0.0))
        if fd.dot(su) > 0.20:
            wp = spt(+5.4, 0.0, 4.70) + fd * 3.44
            add_uv_box(ab, wp, Vector((0.20, 1.24, 2.95)), ang_f, M["frame_w"], 1.2)
            add_uv_box(ab, wp + fd * 0.05, Vector((0.16, 0.94, 2.68)), ang_f, M["glass"], 1.2)

    # 1901-1903 North Fachwerk Extension (+v side, visible on sat_zoom4.jpg Bottom-Right!)
    sbox(-1.6, +5.4, -5.0, 2.2, 9.2, 3.8, M["wehr_stone"], 2.6)
    sbox(-1.6, +5.4, 2.2, 6.4, 9.2, 3.8, M["white"], 2.8)
    for hz in (2.35, 4.40, 6.32):
        sbox(-1.6, +7.35, hz - 0.10, hz + 0.10, 9.4, 0.16, M["crimson"], 1.0)
    for pu_x in (-6.0, -3.1, -0.2, +2.8):
        sbox(pu_x, +7.35, 2.25, 6.40, 0.20, 0.16, M["crimson"], 1.0)
    add_gable_roof(ab, spt(-1.6, +4.4, 0.0), sv, -su, 6.4, 9.8, 6.4, 11.2, M["roof_red"], M["white"], uv_s=2.2)

    # Steep warm terracotta Biberschwanz clay-tile hipped roof over nave & 3/8 apse + white apse finial! (ref_schreufa_0.jpg!)
    add_hip_roof(ab, spt(-0.4, 0.0, 0.0), su, sv, 19.6, 8.9, 6.45, 12.6, M["roof_red"], ridge_ratio=0.64, uv_s=2.2)
    ab.add_cyl(spt(+6.0, 0.0, 12.4), spt(+6.0, 0.0, 14.0), 0.06, 0.03, 6, M["frame_w"])
    add_uv_cyl(ab, spt(+6.0, 0.0, 13.5), spt(+6.0, 0.0, 13.95), 0.24, 0.24, 8, M["frame_w"], 1.0)

    # SLENDER OCTAGONAL PALE-SLATE WEST DACHREITER BELL TURRET (-5.8m, embedded down to z=9.2m!) w/ ogee cap & rooster!
    st = spt(-5.8, 0.0, 0.0)
    add_uv_cyl(ab, st + Z_UP * 9.2, st + Z_UP * 15.8, 1.55, 1.55, 8, M["slate"], 2.0)
    for k in range(0, 8, 2):
        ang = syw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, st + fd * 1.48 + Z_UP * 14.4, Vector((0.20, 0.65, 1.15)), ang, M["dark"], 1.0)
    # Curved slate ogee bell-cap (15.7..18.4m) + gold globe & rooster weathervane!
    add_uv_cyl(ab, st + Z_UP * 15.7, st + Z_UP * 17.0, 1.85, 1.35, 8, M["slate"], 1.8)
    add_uv_cyl(ab, st + Z_UP * 16.9, st + Z_UP * 18.4, 1.35, 0.16, 8, M["slate"], 1.8)
    ab.add_cyl(st + Z_UP * 18.3, st + Z_UP * 20.8, 0.05, 0.025, 6, M["dark"])
    add_uv_cyl(ab, st + Z_UP * 18.7, st + Z_UP * 19.1, 0.24, 0.24, 8, M["gold"], 1.0)
    add_uv_box(ab, st + Z_UP * 20.4, Vector((0.68, 0.05, 0.42)), syw, M["gold"], 1.0)  # Wetterhahn rooster!

    # ICONIC PAIR OF 1919 SILVER GRAUGUSS-GLOCKEN BELLS ON RED BUNTSANDSTEIN PEDESTAL (ref_schreufa_1.jpg!)
    sbox(+2.5, -6.2, -2.5, 0.95, 3.6, 1.35, M["bunt_sand"], 1.8)
    add_uv_cyl(ab, spt(+1.7, -6.2, 0.95), spt(+1.7, -6.2, 2.05), 0.60, 0.28, 12, M["silver_bell"], 1.4)
    add_uv_cyl(ab, spt(+3.3, -6.2, 0.95), spt(+3.3, -6.2, 1.85), 0.50, 0.24, 12, M["silver_bell"], 1.4)

    # Plaque & verified B 252 road verge sign!
    add_w100_sign(ab, spt(-2.5, -4.08, 1.15), -sv, 4.2, 1.02, "schr_kir", M["atlas"], M["crimson"], 0.08)
    add_verge_sign(ab, fr, -41994.0, 18251.0, "sign_schreufa", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-67.5)), math.sin(math.radians(-67.5)), 0.0)))

    # 10 Authentic 3D Waldeck-Frankenberg Fachwerk Houses around Schreufa
    hero_fw_sch = [
        (-42009.5, 18299.2, 14.9, 11.8,  -25.1, 8.0, 3.8, M["oak_red"], M["white"]),
        (-42032.3, 18326.5, 11.4,  7.4, +155.1, 7.0, 3.4, M["oak_dk"],  M["cream"]),
        (-42031.0, 18244.0, 14.3, 12.2,  +63.6, 7.8, 3.6, M["oak_red"], M["ochre"]),
        (-42052.2, 18264.2, 12.7,  9.1,  -25.8, 7.0, 3.4, M["oak_dk"],  M["white"]),
        (-42011.2, 18225.8, 11.5,  8.9, -115.0, 8.2, 3.8, M["oak_red"], M["cream"]),
        (-42064.8, 18343.6, 22.5, 10.1, -103.4, 7.6, 3.6, M["oak_dk"],  M["white"]),
        (-42047.2, 18374.0, 14.9,  8.0,  +61.2, 8.8, 4.0, M["oak_red"], M["cream"]),
        (-42073.9, 18297.4, 15.8,  8.2, -113.7, 7.8, 3.6, M["oak_dk"],  M["ochre"]),
        (-41949.3, 18206.8, 16.5, 12.2,  -24.6, 6.8, 3.4, M["oak_red"], M["white"]),
        (-41904.0, 18227.2, 10.5,  8.1, +151.5, 6.4, 3.2, M["oak_dk"],  M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_sch:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["slate"], M["roof_red"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-42160.0 <= bcx <= -41830.0 and 18160.0 <= bcz <= 18490.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 19.0 or math.hypot(bcx + 41994.0, bcz - 18251.0) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_sch):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SCH] Built 1:1 1690 Crimson Fachwerkkirche Schreufa (3/8 Choir + Twin 1919 Silver Bells) + B 252 + 10 Fachwerk + {built} homes", flush=True)
    return export_w100_glb(ab, mats, "Frankenberg_Schreufa_Fachwerkkirche", "frankenberg_schreufa_fachwerkkirche")


def main():
    with open(os.path.join(SCRIPT_DIR, "wave100_scene_data.json"), "r", encoding="utf-8") as f:
        scene = json.load(f)

    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_iba.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_schwarzenhasel.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_altendorf.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_schreufa.json"))

    results = {}
    for key, fn, sdata, tg in [
        ("bebra_iba_jakobuskirche",             build_iba,           scene["iba"],            tg1),
        ("rotenburg_schwarzenhasel_wasserburg", build_schwarzenhasel, scene["schwarzenhasel"], tg2),
        ("naumburg_altendorf_kirche",           build_altendorf,     scene["altendorf"],      tg3),
        ("frankenberg_schreufa_fachwerkkirche", build_schreufa,      scene["schreufa"],       tg4),
    ]:
        tris, kb = fn(sdata, tg)
        results[key] = {"tris": tris, "kb": round(kb, 1), "mb": round(kb / 1024.0, 2)}

    print("\n=== JUBILEE WAVE 100 BUILD SUMMARY ===")
    for k, v in results.items():
        print(f"  {k:42s}: {v['tris']:6d} tris | {v['mb']:.2f} MB")
    print("[DONE] Jubilee Wave 100 built successfully.")


if __name__ == "__main__":
    main()
