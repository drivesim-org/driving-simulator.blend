#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 104 --
4 Uncovered North Hesse Heritage Mega-Tiles (2.58-2.83 km clear of all 476 landmarks!):
  1. niestetal_heiligenrode_kirche.glb (radius: 2000)
       (1:1 Ev. Kirche Heiligenrode matching ref_heiligenrode_0/1.jpg:
        coursed warm pink-ochre Buntsandstein Baroque hall church w/ 4 tall white-grid segmental
        windows & central white paneled portal, dark charcoal-brown hipped clay-tile Walmdach roof,
        signature two-stage west Dachreiter: white-plaster dark-oak FACHWERK square base story ->
        octagonal dark-slate belfry w/ arched brown louvers -> curved dark-slate Glockenhaube cupola
        & weathervane + L 3237 verge sign + 10 Fachwerk + HVBG village!)
  2. voehl_schmittlotheim_kellerwald.glb (radius: 2000)
       (1:1 Voehl-Schmittlotheim Nationalpark Kellerwald-Edersee Gateway:
        Nationalpark-Tor / Dorfgemeinschaftshaus Schmittlotheim w/ greywacke plinth, dark-oak
        Fachwerk upper story, dark-slate hipped roof & octagonal clock-bell Dachreiter + adjacent
        stone-and-timber Friedhofskapelle Schmittlotheim + B 252 verge sign + 10 Fachwerk!)
  3. lichtenfels_neukirchen_kirche.glb (radius: 2100)
       (1:1 1864 Rundbogenstil Ev. Kirche Neukirchen by Kreisbaumeister Schumacher matching ref_neukirchen_0/1.jpg:
        dark weathered basalt/greywacke Bruchstein masonry w/ red Buntsandstein stringcourses, round-arched
        fanlight portal w/ paired white doors, iconic 31.4m square-to-octagonal tower w/ circular dark oculus
        louver medallions (Rundfenster), stepped-in octagonal stone belfry w/ white clock dial, tall 8-sided
        flared slate spire & white cross, 3/8 polygonal east apse, churchyard stone wall & stone Leichenhalle!)
  4. hessisch_lichtenau_reichenbach_kloster.glb (radius: 2100)
       (1:1 1207 Teutonic Knights Romanesque 3-Aisle Basilica KLOSTERKIRCHE REICHENBACH matching ref_reichenbach_2021.jpg:
        first commandery of the Deutscher Orden in Germany! Coursed red-grey Buntsandstein high central
        clerestory nave (3 arched clerestory windows + bright orange-red hipped roof), stepped-down Romanesque
        side aisles w/ bright orange-red lean-to pent roofs (Pultdaecher), recessed oak portal w/ horizontal oval
        sandstone oculus (Ochsenauge), massive fortified square west tower crowned by curved dark-slate Baroque
        Welsche Haube dome & spire rod, plus low ruined abbey cloister foundation walls on east lawn!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave104_v300"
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
    "niestetal_heiligenrode_kirche":          ( 12424.10,  -6154.40),
    "voehl_schmittlotheim_kellerwald":        (-34937.40,  11348.10),
    "lichtenfels_neukirchen_kirche":          (-47721.30,  13769.40),
    "hessisch_lichtenau_reichenbach_kloster": ( 26403.40,   9903.10),
}

# Signage Atlas UV Table (w104_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W104_UV = {
    "heil_kir":            (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "schm_tor":            (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":         (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "neuk_kir":            (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "reich_kl":            (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":         (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "sign_heiligenrode":   (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "sign_schmittlotheim": (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "sign_neukirchen":     (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "sign_reichenbach":    (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w104_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                  key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                  double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W104_UV[key]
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
    add_w104_sign(ab, pt + Z_UP * 2.85, fn, w, h, key, mat_atlas, mat_galv, 0.08, double_sided=True)


def add_sloped_prism(ab, origin: Vector, u: Vector, v: Vector,
                     u0: float, u1: float, v0: float, v1: float,
                     z_bot_v0: float, z_bot_v1: float, z_top_v0: float, z_top_v1: float, mat: int, uv_s: float = 2.6):
    """Build a sloped pent-roof (Pultdach) prism sloping along v (from v0 to v1)."""
    def p(uc, vc, zc):
        return origin + u * uc + v * vc + Z_UP * zc

    b00, b10, b11, b01 = p(u0, v0, z_bot_v0), p(u1, v0, z_bot_v0), p(u1, v1, z_bot_v1), p(u0, v1, z_bot_v1)
    t00, t10, t11, t01 = p(u0, v0, z_top_v0), p(u1, v0, z_top_v0), p(u1, v1, z_top_v1), p(u0, v1, z_top_v1)
    du, dv = (u1 - u0) / uv_s, (v1 - v0) / uv_s
    dh0, dh1 = (z_top_v0 - z_bot_v0) / uv_s, (z_top_v1 - z_bot_v1) / uv_s
    ab.add_quad(t00, t10, t11, t01, [(0, 0), (du, 0), (du, dv), (0, dv)], mat)
    ab.add_quad(b01, b11, b10, b00, [(0, 0), (du, 0), (du, dv), (0, dv)], mat)
    ab.add_quad(b00, b10, t10, t00, [(0, 0), (du, 0), (du, dh0), (0, dh0)], mat)
    ab.add_quad(b11, b01, t01, t11, [(0, 0), (du, 0), (du, dh1), (0, dh1)], mat)
    ab.add_quad(b01, b00, t00, t01, [(0, 0), (dv, 0), (dv, dh0), (0, dh1)], mat)
    ab.add_quad(b10, b11, t11, t10, [(0, 0), (dv, 0), (dv, dh1), (0, dh0)], mat)


def build_w104_mats(tag="W104"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w104_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    add("white",       make_solid_mat(f"{tag}_White",      (0.95, 0.95, 0.92), roughness=0.58, spec=0.24))
    add("wood_brn",    make_solid_mat(f"{tag}_WoodBrn",    (0.36, 0.24, 0.16), roughness=0.80, spec=0.16))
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


def export_w104_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W104] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: niestetal_heiligenrode_kirche.glb (radius: 2000)
# ==============================================================================
def build_heiligenrode(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["niestetal_heiligenrode_kirche"], tg1)
    mats, M = build_w104_mats("HLR")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE HEILIGENRODE @ exact HVBG (12424.1, -6154.4, L=20.4, W=11.8, tot=25.7m, yaw_b=+7.3deg)
    # Matches ref_heiligenrode_0.jpg & ref_heiligenrode_1.jpg 1:1:
    #   - Coursed warm pink-ochre Buntsandstein Baroque hall nave (20.2 x 11.6m) w/ 4 tall white-grid segmental
    #     windows & central white paneled doorway on south flank, 2 tall east windows & dark charcoal Walmdach roof!
    #   - Signature TWO-STAGE WEST DACHREITER (-6.5m): white-plastered dark-oak 3D FACHWERK square base story
    #     (w/ brown louvered shutter!) -> overhanging slate cornice -> OCTAGONAL DARK-SLATE BELFRY w/ arched
    #     brown louvers -> graceful curved dark-slate GLOCKENHAUBE bell-cupola, golden globe & weathervane!
    HCX, HCZ = 12424.1, -6154.4
    HY = max(tg1.height_at(HCX + dx, HCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-5.0, 0.0, 5.0)) - 0.15
    hyw = math.radians(+7.3)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Low stone churchyard terrace curb
    hbox(0.0, 0.0, -5.0, 0.45, 22.8, 14.2, M["plinth"], 3.8)
    # Coursed warm weathered Buntsandstein rubble Baroque hall nave (20.2 x 11.6m, z=-5..7.6m) + dark charcoal Walmdach!
    hbox(0.0, 0.0, -5.0, 7.6, 20.2, 11.6, M["wehr_stone"], 2.8)
    for cu in (-10.05, +10.05):
        for cv in (-5.75, +5.75):
            hbox(cu, cv, 0.45, 7.6, 0.65, 0.65, M["sand"], 1.8)
    add_hip_roof(ab, hpt(0.0, 0.0, 0.0), hu, hv, 21.4, 12.8, 7.55, 14.2, M["slate"], ridge_ratio=0.58, uv_s=2.4)
    # 4 tall white-grid segmental windows + central white paneled doorway on south & north flanks (ref_heiligenrode_0.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-7.2, -3.6, +3.6, +7.2):
            hbox(wu, sv_s * 5.84, 1.85, 6.25, 1.68, 0.24, M["sand"], 1.4)
            hbox(wu, sv_s * 5.89, 2.02, 6.08, 1.32, 0.16, M["glass_lt"], 1.4)
            for gm in (-0.38, 0.0, +0.38):
                hbox(wu + gm, sv_s * 5.96, 2.02, 6.08, 0.06, 0.05, M["frame_w"], 1.0)
            for gh in (2.06, 2.86, 3.66, 4.46, 5.26, 6.04):
                hbox(wu, sv_s * 5.96, gh - 0.03, gh + 0.03, 1.34, 0.05, M["frame_w"], 1.0)
        # Central white paneled Baroque portal + upper oval/short window above door!
        hbox(0.0, sv_s * 5.86, 0.45, 3.65, 2.05, 0.28, M["sand"], 1.4)
        hbox(0.0, sv_s * 5.94, 0.50, 3.40, 1.48, 0.18, M["frame_w"], 1.4)
        hbox(0.0, sv_s * 5.84, 4.45, 6.15, 1.50, 0.22, M["sand"], 1.4)
        hbox(0.0, sv_s * 5.89, 4.60, 6.00, 1.18, 0.16, M["glass_lt"], 1.4)
    # 2 tall east windows + brick chimney on east hip (ref_heiligenrode_1.jpg!)
    for ev in (-2.4, +2.4):
        hbox(+10.14, ev, 2.0, 6.2, 0.24, 1.60, M["sand"], 1.4)
        hbox(+10.20, ev, 2.15, 6.05, 0.16, 1.24, M["glass_lt"], 1.4)
    hbox(+8.2, +2.0, 10.5, 13.8, 0.95, 0.95, M["bunt_sand"], 1.8)

    # SIGNATURE TWO-STAGE WEST DACHREITER (-6.4m, deeply embedded down to z=10.5m!) -- ref_heiligenrode_0/1.jpg!
    ht = hpt(-6.4, 0.0, 0.0)
    # Stage 1: Square white-plaster dark-oak 3D FACHWERK base box (4.4 x 4.4m, z=10.5..15.4m) w/ brown shutter!
    hbox(-6.4, 0.0, 10.5, 15.45, 4.4, 4.4, M["white"], 2.4)
    for hz in (12.6, 14.0, 15.05):
        hbox(-6.4, 0.0, hz - 0.10, hz + 0.10, 4.56, 4.56, M["oak_dk"], 1.0)
    for du in (-2.15, -0.75, +0.75, +2.15):
        hbox(-6.4 + du, -2.24, 12.2, 15.2, 0.20, 0.16, M["oak_dk"], 1.0)
        hbox(-6.4 + du, +2.24, 12.2, 15.2, 0.20, 0.16, M["oak_dk"], 1.0)
    for dv in (-2.15, -0.75, +0.75, +2.15):
        hbox(-8.64, dv, 12.2, 15.2, 0.16, 0.20, M["oak_dk"], 1.0)
        hbox(-4.16, dv, 12.2, 15.2, 0.16, 0.20, M["oak_dk"], 1.0)
    for (du, dv, dl, dw) in [(0.0, -2.28, 1.15, 0.14), (0.0, +2.28, 1.15, 0.14), (-2.28, 0.0, 0.14, 1.15), (+2.28, 0.0, 0.14, 1.15)]:
        hbox(-6.4 + du, dv, 12.8, 14.1, dl, dw, M["wood_brn"], 1.2)
    # Overhanging dark-slate skirt (14.95..17.2m, flush-seated!) -> Stage 2: Octagonal dark-slate belfry (15.8..20.5m) w/ brown louvers!
    add_hip_roof(ab, ht, hu, hv, 5.4, 5.4, 14.95, 17.2, M["slate"], ridge_ratio=0.05, uv_s=2.0)
    add_uv_cyl(ab, ht + Z_UP * 15.8, ht + Z_UP * 20.5, 2.05, 2.05, 8, M["slate"], 2.0)
    for k in range(0, 8, 2):
        ang = hyw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, ht + fd * 1.98 + Z_UP * 18.6, Vector((0.20, 0.85, 1.35)), ang, M["wood_brn"], 1.2)
    # Graceful smooth curved dark-slate GLOCKENHAUBE bell-cupola (19.95..23.85m, overlapping into drum -> 0 sky seam!)
    for (z0, z1, r0, r1) in [
        (19.95, 20.58, 2.42, 2.20),
        (20.50, 21.18, 2.20, 1.84),
        (21.10, 21.88, 1.84, 1.42),
        (21.80, 22.68, 1.42, 0.88),
        (22.60, 23.85, 0.88, 0.14),
    ]:
        add_uv_cyl(ab, ht + Z_UP * z0, ht + Z_UP * z1, r0, r1, 8, M["slate"], 1.8)
    ab.add_cyl(ht + Z_UP * 23.7, ht + Z_UP * 26.5, 0.06, 0.03, 6, M["dark"])
    add_uv_cyl(ab, ht + Z_UP * 24.4, ht + Z_UP * 24.85, 0.26, 0.26, 8, M["gold"], 1.0)
    add_uv_box(ab, ht + Z_UP * 25.9, Vector((0.90, 0.05, 0.34)), hyw, M["gold"], 1.0)

    # Plaque & verified L 3237 road verge sign!
    add_w104_sign(ab, hpt(-5.4, -5.94, 1.15), -hv, 4.2, 1.02, "heil_kir", M["atlas"], M["oak_dk"], 0.08)
    add_w104_sign(ab, hpt(-10.22, 0.0, 2.25), -hu, 4.2, 1.02, "heil_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 12376.6, -6151.3, "sign_heiligenrode", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+75.4)), math.sin(math.radians(+75.4)), 0.0)))

    # 10 Authentic 3D Niestetal Hessian Fachwerk Houses around Heiligenrode
    hero_fw_hlr = [
        (12433.9, -6179.4, 15.8,  8.5,  -10.3, 8.6, 4.0, M["oak_dk"],  M["white"]),
        (12419.4, -6181.0, 10.6,  9.7,  -95.4, 8.0, 3.8, M["oak_red"], M["cream"]),
        (12406.5, -6178.3, 15.6, 12.2,  -92.4, 7.6, 3.6, M["oak_dk"],  M["ochre"]),
        (12406.2, -6130.2, 19.4,  8.5,   +2.3, 7.8, 3.6, M["oak_red"], M["white"]),
        (12446.1, -6121.1, 11.6,  9.4,  -86.3, 8.2, 3.8, M["oak_dk"],  M["cream"]),
        (12391.0, -6128.6, 11.7,  8.1,  -89.4, 8.0, 3.8, M["oak_red"], M["white"]),
        (12466.9, -6150.7, 20.7,  9.1,  -83.1, 8.6, 4.0, M["oak_dk"],  M["cream"]),
        (12427.0, -6102.3, 18.9,  9.4, +149.1, 8.4, 3.8, M["oak_red"], M["ochre"]),
        (12476.8, -6170.3, 19.5, 10.0,  -90.2, 7.6, 3.6, M["oak_dk"],  M["white"]),
        (12457.4, -6202.9, 16.1, 10.5,  -90.5, 8.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hlr:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (12265.0 <= bcx <= 12575.0 and -6315.0 <= bcz <= -6005.0):
            continue
        if math.hypot(bcx - HCX, bcz - HCZ) < 19.0 or math.hypot(bcx - 12376.6, bcz + 6151.3) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_hlr):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HLR] Built 1:1 Ev. Kirche Heiligenrode (Fachwerk Dachreiter + Glockenhaube) + L 3237 + 10 Fachwerk + {built} homes", flush=True)
    return export_w104_glb(ab, mats, "Niestetal_Heiligenrode_Kirche", "niestetal_heiligenrode_kirche")


# ==============================================================================
# SECTOR 2: voehl_schmittlotheim_kellerwald.glb (radius: 2000)
# ==============================================================================
def build_schmittlotheim(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["voehl_schmittlotheim_kellerwald"], tg2)
    mats, M = build_w104_mats("SML")
    ab = ArchBuilder()

    # 1:1 NATIONALPARK-TOR SCHMITTLOTHEIM (DGH & Kellerwald-Edersee Gateway) @ exact HVBG (-34937.4, 11348.1, yaw_b=-44.8deg)
    # + Adjacent Stone-and-Timber Friedhofskapelle Schmittlotheim @ (-34937.4, 11361.3)!
    SCX, SCZ = -34937.4, 11348.1
    SY = max(tg2.height_at(SCX + dx, SCZ + dz) for dx in (-9.0, 0.0, 9.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    syw = math.radians(-44.8)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # Nationalpark-Tor / Dorfgemeinschaftshaus Schmittlotheim (17.6 x 11.4m): greywacke plinth + Fachwerk upper story + slate roof & clock cupola!
    sbox(0.0, 0.0, -5.0, 1.75, 18.0, 11.8, M["wehr_stone"], 2.8)
    sbox(0.0, 0.0, 1.70, 4.80, 17.6, 11.4, M["cream"], 2.8)
    sbox(0.0, 0.0, 4.75, 8.20, 18.0, 11.8, M["white"], 2.8)
    for hz in (4.85, 6.45, 8.10):
        sbox(0.0, -5.96, hz - 0.10, hz + 0.10, 18.2, 0.16, M["oak_dk"], 1.0)
        sbox(0.0, +5.96, hz - 0.10, hz + 0.10, 18.2, 0.16, M["oak_dk"], 1.0)
        sbox(-9.06, 0.0, hz - 0.10, hz + 0.10, 0.16, 12.0, M["oak_dk"], 1.0)
        sbox(+9.06, 0.0, hz - 0.10, hz + 0.10, 0.16, 12.0, M["oak_dk"], 1.0)
    for sv_s in (-1.0, 1.0):
        for pu_x in (-8.8, -5.8, -2.9, 0.0, +2.9, +5.8, +8.8):
            sbox(pu_x, sv_s * 5.96, 4.80, 8.15, 0.20, 0.16, M["oak_dk"], 1.0)
        for wu in (-7.3, -4.4, -1.5, +1.5, +4.4, +7.3):
            for wz0, wz1 in [(2.25, 3.95), (5.40, 7.25)]:
                if sv_s < 0 and wz0 < 3.0 and abs(wu) < 2.0:
                    continue
                sbox(wu, sv_s * 5.88, wz0, wz1, 1.32, 0.20, M["sill"], 1.4)
                sbox(wu, sv_s * 5.94, wz0 + 0.10, wz1 - 0.10, 1.02, 0.14, M["glass_lt"], 1.4)
                sbox(wu, sv_s * 6.02, wz0 + 0.10, wz1 - 0.10, 0.07, 0.05, M["frame_w"], 1.0)
                sbox(wu, sv_s * 6.02, 0.5*(wz0+wz1) - 0.035, 0.5*(wz0+wz1) + 0.035, 1.02, 0.05, M["frame_w"], 1.0)
    # Timbered Nationalpark gateway entrance porch on south-west facade (-v)
    sbox(0.0, -5.84, 0.65, 3.95, 2.6, 0.34, M["sand"], 1.4)
    sbox(0.0, -5.92, 0.70, 3.65, 1.8, 0.22, M["wood_brn"], 1.4)
    add_hip_roof(ab, spt(0.0, -6.65, 0.0), su, sv, 3.6, 1.75, 3.90, 4.85, M["slate"], ridge_ratio=0.35, uv_s=1.8)
    # Steep dark-slate Waldecker hipped roof + octagonal clock-bell cupola!
    add_hip_roof(ab, spt(0.0, 0.0, 0.0), su, sv, 19.4, 13.0, 8.2, 13.8, M["slate"], ridge_ratio=0.56, uv_s=2.4)
    st_c = spt(0.0, 0.0, 0.0)
    add_uv_cyl(ab, st_c + Z_UP * 11.8, st_c + Z_UP * 16.4, 1.80, 1.80, 8, M["slate"], 2.0)
    for k in range(0, 8, 2):
        ang = syw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, st_c + fd * 1.72 + Z_UP * 15.0, Vector((0.32, 1.08, 1.08)), ang, M["slate"], 1.2)
        add_w104_sign(ab, st_c + fd * 1.90 + Z_UP * 15.0, fd, 1.02, 1.02, "clock_black", M["atlas"], M["slate"], 0.10)
    add_uv_cyl(ab, st_c + Z_UP * 16.3, st_c + Z_UP * 19.8, 2.10, 0.14, 8, M["slate"], 2.0)
    ab.add_cyl(st_c + Z_UP * 19.6, st_c + Z_UP * 22.0, 0.06, 0.03, 6, M["gold"])
    add_uv_cyl(ab, st_c + Z_UP * 20.4, st_c + Z_UP * 20.85, 0.25, 0.25, 8, M["gold"], 1.0)
    add_w104_sign(ab, spt(-4.6, -6.04, 1.35), -sv, 4.4, 1.05, "schm_tor", M["atlas"], M["oak_dk"], 0.08)

    # Adjacent Stone-and-Timber Friedhofskapelle Schmittlotheim @ exact HVBG (-34937.4, 11361.3, L=7.7, W=5.0)
    KCX, KCZ = -34937.4, 11361.3
    KY = tg2.height_at(KCX, KCZ) - 0.15
    kp = fr.pt(KCX, KCZ, KY)
    kyw = math.radians(-45.1)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))
    add_uv_box(ab, kp + Z_UP * 0.2, Vector((7.8, 5.2, 6.4)), kyw, M["wehr_stone"], 2.4)
    add_gable_roof(ab, kp, ku, kv, 8.6, 6.0, 3.4, 7.6, M["slate"], M["white"], uv_s=2.0)
    add_uv_box(ab, kp - ku * 3.96 + Z_UP * 1.4, Vector((0.22, 1.45, 2.4)), kyw, M["wood_brn"], 1.4)
    ab.add_cyl(kp - ku * 3.6 + Z_UP * 7.4, kp - ku * 3.6 + Z_UP * 10.2, 0.06, 0.03, 6, M["dark"])
    add_uv_box(ab, kp - ku * 3.6 + Z_UP * 9.4, Vector((0.08, 0.90, 0.08)), kyw, M["dark"], 1.0)

    # Verified B 252 road verge sign!
    add_verge_sign(ab, fr, -34957.9, 11403.8, "sign_schmittlotheim", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(+82.4)), math.sin(math.radians(+82.4)), 0.0)))

    # 10 Authentic 3D Kellerwald-Edersee Fachwerk Farmsteads around Schmittlotheim
    hero_fw_sml = [
        (-34962.4, 11333.6, 11.2,  7.8,  +90.1, 8.6, 4.0, M["oak_dk"],  M["white"]),
        (-34913.8, 11328.7, 13.7, 11.8,  +45.7, 8.6, 4.0, M["oak_red"], M["cream"]),
        (-34952.4, 11378.7, 16.0,  8.0,  -88.4, 7.4, 3.4, M["oak_dk"],  M["ochre"]),
        (-34959.4, 11317.2, 19.6,  9.8,  -46.6, 8.6, 4.0, M["oak_red"], M["white"]),
        (-34975.7, 11372.0, 14.4,  7.8,  -80.7, 7.2, 3.4, M["oak_dk"],  M["cream"]),
        (-34897.0, 11321.7, 14.2, 10.3, +167.8, 7.4, 3.4, M["oak_red"], M["white"]),
        (-34972.7, 11391.7,  9.6,  8.1,  -82.1, 8.2, 3.8, M["oak_dk"],  M["cream"]),
        (-34896.1, 11305.1, 19.5, 11.6,  -12.6, 7.2, 3.4, M["oak_red"], M["ochre"]),
        (-34874.4, 11324.0, 23.0, 10.5, +164.9, 8.4, 3.8, M["oak_dk"],  M["white"]),
        (-34863.3, 11366.6, 10.4, 10.0, +133.6, 8.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_sml:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["slate"], M["roof_red"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-35025.0 <= bcx <= -34765.0 and 11185.0 <= bcz <= 11470.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 17.0 or math.hypot(bcx - KCX, bcz - KCZ) < 9.5 or math.hypot(bcx + 34957.9, bcz - 11403.8) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_sml):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[SML] Built 1:1 Voehl-Schmittlotheim Nationalpark-Tor + Friedhofskapelle + B 252 + 10 Fachwerk + {built} homes", flush=True)
    return export_w104_glb(ab, mats, "Voehl_Schmittlotheim_Kellerwald", "voehl_schmittlotheim_kellerwald")


# ==============================================================================
# SECTOR 3: lichtenfels_neukirchen_kirche.glb (radius: 2100)
# ==============================================================================
def build_neukirchen(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["lichtenfels_neukirchen_kirche"], tg3)
    mats, M = build_w104_mats("NKL")
    ab = ArchBuilder()

    # 1:1 1864 RUNDBOGENSTIL EV. KIRCHE NEUKIRCHEN (LICHTENFELS) @ exact HVBG (-47721.3, 13769.4, L=23.6, W=11.1, tot=31.4m, yaw_b=+22.2deg)
    # Matches ref_neukirchen_0.jpg & ref_neukirchen_1.jpg 1:1:
    #   - Dark weathered Bruchstein hall nave (+2.6m) + 3/8 polygonal east apse under dark-slate gable roof
    #   - Iconic 31.4m Rundbogenstil square-to-octagonal WEST TOWER (-8.2m, 6.2x6.2m):
    #     red Buntsandstein horizontal stringcourses & round-arched fanlight portal w/ paired white doors,
    #     CIRCULAR DARK OCULUS LOUVER MEDALLIONS (Rundfenster!) above arched slits on all 4 faces,
    #     stepped-in OCTAGONAL STONE BELFRY w/ arched louvers & white clock dial, tall 8-sided flared
    #     slate pyramid spire w/ red-sandstone eave cornice, golden globe & tall white cross!
    #   - Low rubble-stone churchyard perimeter wall & small stone Leichenhalle shed on south side!
    NCX, NCZ = -47721.3, 13769.4
    NY = max(tg3.height_at(NCX + dx, NCZ + dz) for dx in (-11.0, 0.0, 11.0) for dz in (-6.0, 0.0, 6.0)) - 0.15
    nyw = math.radians(+22.2)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))

    def npt(lu, lv, lz):
        return fr.pt(NCX, NCZ, NY) + nu * lu + nv * lv + Z_UP * lz

    def nbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, npt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), nyw, mid, uv_sc)

    # Low churchyard rubble-stone retaining wall & small stone Leichenhalle shed on south side (ref_neukirchen_0.jpg!)
    nbox(-2.0, -7.8, -3.5, 1.95, 12.5, 0.55, M["wehr_stone"], 2.4)
    nbox(+6.8, -8.2, -3.5, 3.10, 5.2, 3.6, M["wehr_stone"], 2.4)
    add_gable_roof(ab, npt(+6.8, -8.2, 0.0), nu, nv, 5.8, 4.2, 3.1, 4.9, M["slate"], M["wehr_stone"], uv_s=2.0)

    # 1864 Rundbogenstil Bruchstein Hall Nave (+2.2m, 15.6 x 11.0m, z=-5..8.8m) + 3/8 Polygonal East Apse (+10.0m)
    nbox(+2.2, 0.0, -5.0, 8.8, 15.6, 11.0, M["wehr_stone"], 2.8)
    add_uv_cyl(ab, npt(+10.0, 0.0, -5.0), npt(+10.0, 0.0, 8.2), 4.8, 4.8, 6, M["wehr_stone"], 2.8)
    add_uv_cyl(ab, npt(+10.0, 0.0, 8.1), npt(+10.0, 0.0, 12.6), 5.2, 0.16, 6, M["slate"], 2.4)
    add_gable_roof(ab, npt(+2.2, 0.0, 0.0), nu, nv, 16.2, 11.8, 8.8, 14.8, M["slate"], M["wehr_stone"], uv_s=2.6)
    # 3 tall Rundbogenstil arched windows w/ red Buntsandstein surrounds + west gable circular oculus!
    for sv_s in (-1.0, 1.0):
        for wu in (-2.2, +2.2, +6.6):
            nbox(wu, sv_s * 5.56, 2.4, 7.2, 1.75, 0.24, M["bunt_sand"], 1.4)
            nbox(wu, sv_s * 5.62, 2.6, 7.0, 1.32, 0.16, M["glass"], 1.4)
            nbox(wu, sv_s * 5.68, 2.6, 7.0, 0.08, 0.06, M["oak_dk"], 1.0)
        # Small circular red-sandstone oculus on nave west shoulders (ref_neukirchen_0.jpg! True horizontal 3D cylinder!)
        sh_p = npt(-5.60, sv_s * 4.3, 6.2)
        ab.add_cyl(sh_p + nu * 0.12, sh_p - nu * 0.18, 0.85, 0.85, 12, M["bunt_sand"])
        ab.add_cyl(sh_p + nu * 0.05, sh_p - nu * 0.24, 0.64, 0.64, 12, M["dark"])

    # ICONIC 31.4m SQUARE-TO-OCTAGONAL RUNDBOGENSTIL WEST TOWER (-8.4m, 6.2 x 6.2m, z=-5..31.8m!) -- ref_neukirchen_1.jpg!
    nt = npt(-8.4, 0.0, 0.0)
    nbox(-8.4, 0.0, -5.0, 18.4, 6.2, 6.2, M["wehr_stone"], 2.8)
    # Red Buntsandstein mid-shaft horizontal cornice molding (z=9.8m)
    nbox(-8.4, 0.0, 9.65, 10.05, 6.65, 6.65, M["bunt_sand"], 1.8)
    # Round-arched red-sandstone West Portal w/ paired white paneled doors & semicircular fanlight arch!
    nbox(-11.56, 0.0, 0.10, 3.35, 0.34, 2.65, M["bunt_sand"], 1.4)
    ab.add_cyl(npt(-11.42, 0.0, 3.35), npt(-11.74, 0.0, 3.35), 1.32, 1.32, 14, M["bunt_sand"])
    ab.add_cyl(npt(-11.50, 0.0, 3.35), npt(-11.80, 0.0, 3.35), 0.96, 0.96, 14, M["oak_dk"])
    nbox(-11.66, 0.0, 0.15, 3.25, 0.22, 1.85, M["frame_w"], 1.4)
    # Tall narrow arched slits + ICONIC CIRCULAR DARK OCULUS LOUVER MEDALLIONS (z=15.6m) on all 4 faces (true horizontal 3D cylinders!)
    for (du, dv, dl, dw) in [(-3.16, 0.0, 0.20, 0.65), (+3.16, 0.0, 0.20, 0.65), (0.0, -3.16, 0.65, 0.20), (0.0, +3.16, 0.65, 0.20)]:
        nbox(-8.4 + du, dv, 5.8, 8.6, dl, dw, M["dark"], 1.0)
        nbox(-8.4 + du, dv, 11.4, 13.6, dl, dw, M["dark"], 1.0)
    for k in range(4):
        ang = nyw + math.radians(k * 90.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        cp = nt + fd * 3.10 + Z_UP * 15.6
        ab.add_cyl(cp - fd * 0.10, cp + fd * 0.20, 0.96, 0.96, 14, M["bunt_sand"])
        ab.add_cyl(cp - fd * 0.02, cp + fd * 0.26, 0.76, 0.76, 14, M["dark"])
    # Beveled stone corner shoulders transitioning square shaft (18.4m) into STEPPED-IN OCTAGONAL STONE BELFRY (18.2..24.2m)!
    add_hip_roof(ab, nt, nu, nv, 6.4, 6.4, 18.2, 20.4, M["wehr_stone"], ridge_ratio=0.05, uv_s=2.2)
    add_uv_cyl(ab, nt + Z_UP * 18.2, nt + Z_UP * 24.3, 2.58, 2.58, 8, M["wehr_stone"], 2.4)
    # Red-sandstone overhanging octagonal eave cornice (z=23.95..24.45m) + arched belfry louvers + white clock dial!
    add_uv_cyl(ab, nt + Z_UP * 23.95, nt + Z_UP * 24.45, 2.95, 2.95, 8, M["bunt_sand"], 1.8)
    for k in range(8):
        ang = nyw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        if k % 2 == 0:
            add_uv_box(ab, nt + fd * 2.48 + Z_UP * 22.8, Vector((0.36, 1.32, 1.32)), ang, M["wehr_stone"], 1.2)
            add_w104_sign(ab, nt + fd * 2.68 + Z_UP * 22.8, fd, 1.25, 1.25, "clock_white", M["atlas"], M["wehr_stone"], 0.10)
        else:
            add_uv_box(ab, nt + fd * 2.48 + Z_UP * 21.4, Vector((0.26, 0.78, 2.15)), ang, M["dark"], 1.0)
    # TALL 8-SIDED CONCAVE-FLARED SLATE PYRAMID SPIRE (24.15..31.8m, overlapping seamlessly!) + golden globe & white cross!
    for (z0, z1, r0, r1) in [
        (24.15, 25.45, 3.12, 2.36),
        (25.35, 27.00, 2.36, 1.66),
        (26.90, 29.30, 1.66, 0.84),
        (29.20, 31.80, 0.84, 0.12),
    ]:
        add_uv_cyl(ab, nt + Z_UP * z0, nt + Z_UP * z1, r0, r1, 8, M["slate"], 2.2)
    ab.add_cyl(nt + Z_UP * 31.7, nt + Z_UP * 34.8, 0.07, 0.03, 6, M["frame_w"])
    add_uv_cyl(ab, nt + Z_UP * 32.4, nt + Z_UP * 32.9, 0.30, 0.30, 8, M["gold"], 1.0)
    add_uv_box(ab, nt + Z_UP * 33.9, Vector((0.08, 1.25, 0.08)), nyw, M["frame_w"], 1.0)

    # Plaque & verified Waldecker Land road verge sign!
    add_w104_sign(ab, npt(-1.8, -8.14, 1.15), -nv, 4.2, 1.02, "neuk_kir", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, -47774.4, 13797.9, "sign_neukirchen", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-50.0)), math.sin(math.radians(-50.0)), 0.0)))

    # 10 Authentic 3D Waldeck-Lichtenfels Fachwerk Houses around Neukirchen
    hero_fw_nkl = [
        (-47696.4, 13780.7, 11.5,  8.1,  -27.5, 7.2, 3.4, M["oak_dk"],  M["white"]),
        (-47692.6, 13770.3, 10.4,  7.4, -121.1, 8.0, 3.6, M["oak_red"], M["cream"]),
        (-47704.8, 13800.5, 15.3, 10.6,  +12.0, 7.8, 3.6, M["oak_dk"],  M["ochre"]),
        (-47722.9, 13808.9, 14.1,  9.9,   -8.1, 7.4, 3.4, M["oak_red"], M["white"]),
        (-47681.6, 13788.9, 12.7,  8.1,  +46.9, 7.6, 3.6, M["oak_dk"],  M["cream"]),
        (-47753.2, 13808.2, 12.2, 10.8,  -77.4, 8.6, 4.0, M["oak_red"], M["white"]),
        (-47674.8, 13813.6, 18.8,  7.6, +170.4, 7.4, 3.4, M["oak_dk"],  M["cream"]),
        (-47788.1, 13734.9, 13.6, 10.0, -135.4, 8.0, 3.8, M["oak_red"], M["ochre"]),
        (-47746.2, 13696.8, 19.5, 12.2, +133.9, 8.0, 3.8, M["oak_dk"],  M["white"]),
        (-47793.4, 13807.0, 11.5,  9.1,  -55.9, 7.2, 3.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_nkl:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["slate"], M["roof_red"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-47880.0 <= bcx <= -47560.0 and 13600.0 <= bcz <= 13900.0):
            continue
        if math.hypot(bcx - NCX, bcz - NCZ) < 19.5 or math.hypot(bcx + 47774.4, bcz - 13797.9) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.0 for (hx, hz, *_) in hero_fw_nkl):
            continue
        if b["len"] * b["wid"] < 44.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NKL] Built 1:1 1864 Rundbogenstil Ev. Kirche Neukirchen (31.4m Spire + Oculus Medallions) + 10 Fachwerk + {built} homes", flush=True)
    return export_w104_glb(ab, mats, "Lichtenfels_Neukirchen_Kirche", "lichtenfels_neukirchen_kirche")


# ==============================================================================
# SECTOR 4: hessisch_lichtenau_reichenbach_kloster.glb (radius: 2100)
# ==============================================================================
def build_reichenbach(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["hessisch_lichtenau_reichenbach_kloster"], tg4)
    mats, M = build_w104_mats("RCB")
    ab = ArchBuilder()

    # 1:1 1207 TEUTONIC KNIGHTS ROMANESQUE 3-AISLE BASILICA KLOSTERKIRCHE REICHENBACH
    # Exact HVBG (26403.4, 9903.1, L=26.5, W=13.6, eave=22.0, ridge=6.3, tot=28.3m, yaw_b=+18.7deg)
    # Matches ref_reichenbach_2021.jpg & ref_reichenbach_1.jpg 1:1:
    #   - Coursed warm red-grey Buntsandstein 3-aisle Romanesque basilica:
    #     HIGH CENTRAL CLERESTORY NAVE (+3.2m, 19.6 x 8.0m, z=-5..10.8m) w/ 3 recessed arched clerestory windows
    #     & bright orange-red hipped clay-tile roof (10.8..16.4m)!
    #     STEPPED-DOWN ROMANESQUE SIDE AISLES (Seitenschiffe, z=-5..5.0m) on BOTH N & S flanks w/ bright orange-red
    #     lean-to pent roofs (Pultdaecher 5.0..6.9m!), recessed oak south door topped by signature HORIZONTAL OVAL
    #     SANDSTONE OCULUS (Ochsenauge!), and arched leaded aisle windows!
    #   - MASSIVE FORTIFIED SQUARE BUNTSANDSTEIN WEST TOWER (-9.4m, 7.4x7.4m, z=-5..17.6m) w/ narrow arched slits ->
    #     curved dark-slate Baroque Welsche Haube dome: flared square skirt -> octagonal slate belfry w/ arched
    #     louvers -> curved bell-shaped ogee slate dome -> silver ball finial & slender weathervane (28.2m!)
    #   - Low excavated Romanesque abbey choir/cloister stone foundation ruins on east lawn (ref_reichenbach_2021.jpg!)
    RCX, RCZ = 26403.4, 9903.1
    RY = max(tg4.height_at(RCX + dx, RCZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    ryw = math.radians(+18.7)
    ru, rv = Vector((math.cos(ryw), math.sin(ryw), 0.0)), Vector((-math.sin(ryw), math.cos(ryw), 0.0))

    def rpt(lu, lv, lz):
        return fr.pt(RCX, RCZ, RY) + ru * lu + rv * lv + Z_UP * lz

    def rbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=2.8):
        add_uv_box(ab, rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ryw, mid, uv_sc)

    # High Central Romanesque Clerestory Nave (+3.2m, 19.6 x 8.0m, z=-5..10.8m) + Seamless Continuous Hipped Roof!
    # Gable runs from west tower (-6.5m) straight to hip apex (+10.0m, z=16.4m), where east hip (+6.6..+13.4m) meets it w/ 0.00m seam!
    rbox(+3.2, 0.0, -5.0, 10.8, 19.6, 8.0, M["wehr_stone"], 2.8)
    add_gable_roof(ab, rpt(+1.75, 0.0, 0.0), ru, rv, 16.5, 8.8, 10.8, 16.4, M["roof_red"], M["wehr_stone"], uv_s=2.4)
    add_hip_roof(ab, rpt(+10.0, 0.0, 0.0), ru, rv, 6.8, 8.8, 10.8, 16.4, M["roof_red"], ridge_ratio=0.02, uv_s=2.4)
    # 3 recessed arched clerestory windows on BOTH S & N upper nave walls (ref_reichenbach_2021.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in (-2.2, +3.0, +8.2):
            rbox(wu, sv_s * 4.05, 7.45, 9.75, 1.65, 0.24, M["bunt_sand"], 1.4)
            rbox(wu, sv_s * 4.10, 7.60, 9.60, 1.25, 0.16, M["glass"], 1.4)
            rbox(wu, sv_s * 4.16, 7.60, 9.60, 0.07, 0.05, M["oak_dk"], 1.0)
            rbox(wu, sv_s * 4.16, 8.55, 8.62, 1.25, 0.05, M["oak_dk"], 1.0)
    # East wall tall Romanesque central window + flanking buttresses!
    rbox(+13.06, 0.0, 3.0, 8.4, 0.24, 1.75, M["bunt_sand"], 1.4)
    rbox(+13.12, 0.0, 3.2, 8.2, 0.16, 1.32, M["glass"], 1.4)
    for sv_s in (-1.0, 1.0):
        rbox(+13.25, sv_s * 3.85, -4.5, 6.2, 1.15, 0.95, M["wehr_stone"], 2.0)

    # STEPPED-DOWN LOWER ROMANESQUE SIDE AISLES (Seitenschiffe, z=-5..5.0m) + ORANGE-RED PENT ROOFS (Pultdaecher)!
    # South aisle (-v: v=-4.0..-7.1) & North aisle (+v: v=+4.0..+7.1)
    rbox(+2.0, -5.55, -5.0, 5.0, 21.8, 3.2, M["wehr_stone"], 2.8)
    rbox(+2.0, +5.55, -5.0, 5.0, 21.8, 3.2, M["wehr_stone"], 2.8)
    # Sloped terracotta pent roofs sloping cleanly outward from nave wall (z=6.95m) down to aisle eave (z=4.95m)!
    add_sloped_prism(ab, rpt(0.0, 0.0, 0.0), ru, rv, -9.2, +13.1, -7.45, -3.95, 4.92, 6.85, 5.18, 7.12, M["roof_red"], 2.4)
    add_sloped_prism(ab, rpt(0.0, 0.0, 0.0), ru, rv, -9.2, +13.1, +3.95, +7.45, 6.85, 4.92, 7.12, 5.18, M["roof_red"], 2.4)
    # South aisle: recessed dark-oak portal w/ HORIZONTAL OVAL OCULUS (Ochsenauge!) directly above + 2 arched windows!
    rbox(+1.8, -7.20, 0.0, 2.95, 1.85, 0.28, M["sand"], 1.4)
    rbox(+1.8, -7.28, 0.05, 2.75, 1.35, 0.18, M["oak_dk"], 1.4)
    # Signature horizontal oval Ochsenauge sandstone medallion directly above south doorway!
    rbox(+1.8, -7.22, 3.32, 4.24, 1.10, 0.24, M["sand"], 1.2)
    rbox(+1.8, -7.29, 3.48, 4.08, 0.88, 0.16, M["glass"], 1.2)
    for du_o in (-0.52, +0.52):
        oc_p = rpt(+1.8 + du_o, -7.12, 3.78)
        ab.add_cyl(oc_p, oc_p - rv * 0.22, 0.46, 0.46, 12, M["sand"])
        ab.add_cyl(oc_p - rv * 0.05, oc_p - rv * 0.26, 0.30, 0.30, 12, M["glass"])
    for wu in (-4.4, +7.6):
        rbox(wu, -7.20, 1.85, 4.25, 1.65, 0.24, M["bunt_sand"], 1.4)
        rbox(wu, -7.26, 2.00, 4.10, 1.22, 0.16, M["glass"], 1.4)
        rbox(wu, +7.20, 1.85, 4.25, 1.65, 0.24, M["bunt_sand"], 1.4)
        rbox(wu, +7.26, 2.00, 4.10, 1.22, 0.16, M["glass"], 1.4)

    # MASSIVE FORTIFIED SQUARE BUNTSANDSTEIN WEST TOWER (-9.4m, 7.4x7.4m, z=-5..17.6m) -- ref_reichenbach_2021.jpg!
    rt = rpt(-9.4, 0.0, 0.0)
    rbox(-9.4, 0.0, -5.0, 17.6, 7.4, 7.4, M["wehr_stone"], 2.8)
    for cu in (-3.65, +3.65):
        for cv in (-3.65, +3.65):
            rbox(-9.4 + cu, cv, 0.4, 17.6, 0.72, 0.72, M["sand"], 2.0)
    for sz in (11.8, 15.2):
        rbox(-9.4, -3.75, sz, sz + 1.05, 0.42, 0.18, M["dark"], 1.0)
        rbox(-9.4, +3.75, sz, sz + 1.05, 0.42, 0.18, M["dark"], 1.0)
        rbox(-13.15, 0.0, sz, sz + 1.05, 0.18, 0.42, M["dark"], 1.0)
    # Sculpted curved dark-slate Baroque Welsche Haube dome: square skirt -> octagonal belfry -> smooth 5-ring ogee dome!
    add_hip_roof(ab, rt, ru, rv, 8.4, 8.4, 17.35, 20.6, M["slate"], ridge_ratio=0.05, uv_s=2.2)
    add_uv_cyl(ab, rt + Z_UP * 18.0, rt + Z_UP * 22.15, 3.05, 2.95, 8, M["slate"], 2.0)
    for k in range(0, 8, 2):
        ang = ryw + math.radians(k * 45.0)
        fd = Vector((math.cos(ang), math.sin(ang), 0.0))
        add_uv_box(ab, rt + fd * 2.95 + Z_UP * 20.8, Vector((0.26, 0.92, 1.35)), ang, M["dark"], 1.0)
    # Smooth curved ogee bell-shaped slate cap (21.65..25.85m, overlapping into belfry -> 0 light gap!)
    for (z0, z1, r0, r1) in [
        (21.65, 22.30, 3.36, 3.02),
        (22.22, 23.00, 3.02, 2.52),
        (22.92, 23.80, 2.52, 1.98),
        (23.72, 24.60, 1.98, 1.24),
        (24.52, 25.85, 1.24, 0.16),
    ]:
        add_uv_cyl(ab, rt + Z_UP * z0, rt + Z_UP * z1, r0, r1, 8, M["slate"], 2.0)
    ab.add_cyl(rt + Z_UP * 25.6, rt + Z_UP * 28.6, 0.06, 0.03, 6, M["galv"])
    add_uv_cyl(ab, rt + Z_UP * 26.8, rt + Z_UP * 27.3, 0.30, 0.30, 8, M["galv"], 1.0)

    # Low excavated Romanesque abbey choir/cloister stone foundation ruins on east lawn (ref_reichenbach_2021.jpg!)
    rbox(+17.5, -5.2, -2.5, 0.85, 8.4, 0.90, M["wehr_stone"], 2.2)
    rbox(+17.5, +5.2, -2.5, 0.85, 8.4, 0.90, M["wehr_stone"], 2.2)
    rbox(+21.4, 0.0, -2.5, 0.85, 0.90, 11.2, M["wehr_stone"], 2.2)

    # Plaque & verified B 7 Reichenbach road verge sign!
    add_w104_sign(ab, rpt(-1.6, -7.30, 1.15), -rv, 4.2, 1.02, "reich_kl", M["atlas"], M["oak_dk"], 0.08)
    add_verge_sign(ab, fr, 26455.8, 9875.5, "sign_reichenbach", M["atlas"], M["galv"],
                   face_vec=Vector((math.cos(math.radians(-89.6)), math.sin(math.radians(-89.6)), 0.0)))

    # 10 Authentic 3D Werra-Meissner Fachwerk Houses around Reichenbach
    hero_fw_rcb = [
        (26386.5, 9888.2, 18.2,  7.6,  +48.8, 7.8, 3.6, M["oak_dk"],  M["white"]),
        (26395.6, 9867.4, 11.9,  8.6,  +50.8, 7.2, 3.4, M["oak_red"], M["cream"]),
        (26419.2, 9945.8, 21.5,  7.6, +153.4, 8.2, 3.8, M["oak_dk"],  M["ochre"]),
        (26452.4, 9903.1, 20.5, 12.2,  -77.8, 8.0, 3.8, M["oak_red"], M["white"]),
        (26351.0, 9912.1, 15.5, 12.2,  +52.7, 8.6, 4.0, M["oak_dk"],  M["cream"]),
        (26350.2, 9925.5, 15.3,  9.1, +154.8, 8.6, 4.0, M["oak_red"], M["white"]),
        (26448.7, 9849.5, 14.8,  7.9, +170.9, 7.2, 3.4, M["oak_dk"],  M["cream"]),
        (26427.3, 9969.5, 10.2,  8.0,  -30.2, 6.8, 3.2, M["oak_red"], M["ochre"]),
        (26454.9, 9955.0, 15.2, 12.1, -133.2, 9.0, 4.2, M["oak_dk"],  M["white"]),
        (26466.8, 9860.2, 11.2,  6.8,  -94.2, 7.2, 3.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_rcb:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (26230.0 <= bcx <= 26570.0 and 9725.0 <= bcz <= 10065.0):
            continue
        if math.hypot(bcx - RCX, bcz - RCZ) < 22.0 or math.hypot(bcx - 26455.8, bcz - 9875.5) < 8.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_rcb):
            continue
        if b["len"] * b["wid"] < 46.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[RCB] Built 1:1 1207 Teutonic Knights Klosterkirche Reichenbach (3-Aisle Basilica + Welsche Haube) + B 7 + 10 Fachwerk + {built} homes", flush=True)
    return export_w104_glb(ab, mats, "Hessisch_Lichtenau_Reichenbach_Kloster", "hessisch_lichtenau_reichenbach_kloster")


def main():
    with open(os.path.join(SCRIPT_DIR, "wave104_scene_data.json"), "r", encoding="utf-8") as f:
        scene = json.load(f)

    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_heiligenrode.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_schmittlotheim.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_neukirchen.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_reichenbach.json"))

    results = {}
    for key, fn, sdata, tg in [
        ("niestetal_heiligenrode_kirche",          build_heiligenrode,   scene["heiligenrode"],   tg1),
        ("voehl_schmittlotheim_kellerwald",        build_schmittlotheim, scene["schmittlotheim"], tg2),
        ("lichtenfels_neukirchen_kirche",          build_neukirchen,     scene["neukirchen"],     tg3),
        ("hessisch_lichtenau_reichenbach_kloster", build_reichenbach,    scene["reichenbach"],    tg4),
    ]:
        tris, kb = fn(sdata, tg)
        results[key] = {"tris": tris, "kb": round(kb, 1), "mb": round(kb / 1024.0, 2)}

    print("\n=== WAVE 104 BUILD SUMMARY ===")
    for k, v in results.items():
        print(f"  {k:42s}: {v['tris']:6d} tris | {v['mb']:.2f} MB")
    print("[DONE] Wave 104 built successfully.")


if __name__ == "__main__":
    main()
