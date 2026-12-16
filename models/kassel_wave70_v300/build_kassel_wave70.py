#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 70 --
Nieste (St. Anna & Rathaus), Witzenhausen-Hundelshausen (1866 Neo-Gothic Stone-Spire Church & B 451),
Willingshausen-Wasenberg (1862 "Schwaelmer Dom" by G. G. Ungewitter) & Gudensberg-Obervorschuetz (1400 Wehrkirche!):
  1. nieste_st_anna_kirche.glb (radius: 1900)
       (1:1 1841 Ev. Kirche St. Anna matching ref_nieste_anna.jpg: dressed light ashlar sandstone hall church,
        stepped diagonal buttresses, terracotta clay gable roof, dark-bronze ridge belfry & green-copper spire
        with 4 gabled clock dormers + hero Rathaus Nieste + 10 Fachwerk + HVBG village homes!)
  2. witzenhausen_hundelshausen_kirche.glb (radius: 1900)
       (1:1 1866 Ev. Kirche Hundelshausen matching ref_hundels_kir.jpg: banded red/ochre sandstone Neo-Gothic
        church with 3 transverse gable dormers (Zwerchgiebel), 4 corner pinnacles & soaring octagonal ALL-STONE
        sandstone spire (Steinhelm) + yellow B 451 Gelstertal sign + 10 Fachwerk + HVBG village homes!)
  3. willingshausen_wasenberg_schwalm.glb (radius: 1900)
       (1:1 1862 "Schwaelmer Dom" Ev. Kirche Wasenberg by Georg Gottlob Ungewitter: monumental 3-aisled
        Neo-Gothic red Buntsandstein hall church, polygonal east apse, 47m sandstone west tower with 4 pinnacles
        & soaring dark-slate spire + Rotkaeppchenland sign + 10 Schwalm Fachwerk + HVBG village homes!)
  4. gudensberg_obervorschuetz_chattengau.glb (radius: 1800)
       (1:1 1400 Wehrkirche Obervorschuetz matching ref_obervor_view.jpg: defensive quarry-stone Ringmauer wall,
        massive 8.4x8.4m late-Gothic quarry-stone Wehrturm with dark-slate octagonal lantern & Baroque onion
        cupola, attached to unique 1444 half-timbered Fachwerkschiff nave + 10 Chattengau Fachwerk + HVBG homes!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave70_v300"
W56_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave56_v300"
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
W56_TEX = os.path.join(W56_DIR, "textures")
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
    "nieste_st_anna_kirche":                 ( 18740.00,  -6890.00),
    "witzenhausen_hundelshausen_kirche":     ( 31260.00,  -4700.00),
    "willingshausen_wasenberg_schwalm":      (-14880.00,  42215.00),
    "gudensberg_obervorschuetz_chattengau":  ( -3460.00,  10410.00),
}

# Signage Atlas UV Table (w70_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W70_UV = {
    "nieste_anna":    (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "nieste_rathaus": (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":    (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "b451_hundels":   (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "hundels_kirche": (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_stone":    (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "wasenberg_dom":  (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "obervor_wehr":   (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "schwalm_sign":   (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
}


def add_w70_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W70_UV[key]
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


def build_w70_mats(tag="W70"):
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
    add("atlas",       make_pbr_mat(f"{tag}_SignAtlas",  os.path.join(TEX_DIR, "w70_sign_atlas.png"), rough_val=0.36, spec=0.42))
    add("cream",       make_pbr_mat(f"{tag}_Cream",      os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    add("ochre",       make_pbr_mat(f"{tag}_Ochre",      os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    add("terra",       make_pbr_mat(f"{tag}_Terra",      os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    add("plinth",      make_pbr_mat(f"{tag}_Plinth",     os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))

    # Solid PBR accent materials (0 extra image textures -> crisp & compact GLBs!)
    add("white",       make_solid_mat(f"{tag}_White",      (0.94, 0.94, 0.92), roughness=0.58, spec=0.24))
    add("ashlar_lt",   make_solid_mat(f"{tag}_AshlarLt",   (0.62, 0.61, 0.56), roughness=0.84, spec=0.18))
    add("copper_grn",  make_solid_mat(f"{tag}_CopperGrn",  (0.24, 0.44, 0.37), roughness=0.44, metallic=0.42, spec=0.48))
    add("bronze_dk",   make_solid_mat(f"{tag}_BronzeDk",   (0.24, 0.19, 0.14), roughness=0.46, metallic=0.48, spec=0.46))
    add("oak_dk",      make_solid_mat(f"{tag}_OakDk",      (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    add("oak_red",     make_solid_mat(f"{tag}_OakRed",     (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    add("frame_w",     make_solid_mat(f"{tag}_FrameW",     (0.91, 0.91, 0.89), roughness=0.48, spec=0.30))
    add("sill",        make_solid_mat(f"{tag}_Sill",       (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    add("gold",        make_solid_mat(f"{tag}_Gold",       (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    add("galv",        make_solid_mat(f"{tag}_Galv",       (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    add("dark",        make_solid_mat(f"{tag}_Dark",       (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    add("glass",       make_solid_mat(f"{tag}_Glass",      (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    add("glass_lt",    make_solid_mat(f"{tag}_GlassLt",    (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    add("glass_amber", make_solid_mat(f"{tag}_GlassAmber", (0.24, 0.17, 0.10), roughness=0.20, metallic=0.16, spec=0.68))
    M["frame_wht"] = M["frame_w"]
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


def export_w70_glb(ab, mats, name, stem):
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
    print(f"[EXPORT-W70] {stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {out_glb}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: nieste_st_anna_kirche.glb (radius: 1900)
# ==============================================================================
def build_nieste(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["nieste_st_anna_kirche"], tg1)
    mats, M = build_w70_mats("NIE")
    ab = ArchBuilder()

    # 1:1 1841 EV. KIRCHE ST. ANNA NIESTE @ exact HVBG (18738.3, -6892.5, L=21.9, W=14.1, yaw_b=-19.2deg!)
    # EXACT MATCH TO ref_nieste_anna.jpg:
    # - Light dressed ashlar sandstone hall nave w/ stepped diagonal corner & side buttresses + dark stone caps
    # - Pointed Gothic lancet side windows + twin east chancel Gothic window w/ hood arches
    # - Bright terracotta-red clay steep gable roof w/ east weathervane
    # - Signature west ridge Dachreiter: dark standing-seam bronze belfry w/ louvers + green-copper pyramidal
    #   spire + 4 gabled copper clock dormers (Uhrgauben) & iron cross finial!
    NCX, NCZ = 18738.3, -6892.5
    NY = max(tg1.height_at(NCX + dx, NCZ + dz) for dx in (-10.0, 0.0, 10.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    nyw = math.radians(-19.2)
    nu, nv = Vector((math.cos(nyw), math.sin(nyw), 0.0)), Vector((-math.sin(nyw), math.cos(nyw), 0.0))

    def npt(lu, lv, lz):
        return fr.pt(NCX, NCZ, NY) + nu * lu + nv * lv + Z_UP * lz

    def nbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, npt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), nyw, mid, uv_sc)

    # Sloped stone churchyard terrace + dressed sandstone hall nave (22.4 x 12.2m, -5.0..8.8m)
    nbox(0.0, 0.0, -5.0, 0.9, 29.0, 19.0, M["pave"], 4.4)
    nbox(0.0, 0.0, -5.0, 8.8, 22.4, 12.2, M["sand"], 3.0)
    nbox(0.0, 0.0, -5.0, 1.35, 22.8, 12.6, M["ashlar_lt"], 2.8)  # Dressed stone water-table plinth
    add_gable_roof(ab, npt(0.0, 0.0, 0.0), nu, nv, 23.4, 13.4, 8.8, 16.0, M["roof_red"], M["sand"], uv_s=3.2)

    # Stepped Gothic side buttresses w/ dark weathered stone caps + pointed Gothic lancet windows (ref_nieste_anna.jpg!)
    for sv_s in (-1.0, 1.0):
        for bu in (-10.8, -5.4, 0.0, +5.4, +10.8):
            nbox(bu, sv_s * 6.55, -4.5, 4.6, 1.15, 1.15, M["sand"], 2.4)
            nbox(bu, sv_s * 6.40, 4.5, 8.2, 0.92, 0.85, M["sand"], 2.2)
            nbox(bu, sv_s * 6.48, 8.15, 8.50, 1.02, 0.96, M["dark"], 1.8)
        for wu in (-8.1, -2.7, +2.7, +8.1):
            nbox(wu, sv_s * 6.18, 2.3, 7.6, 1.65, 0.28, M["ashlar_lt"], 1.6)
            nbox(wu, sv_s * 6.24, 2.6, 7.2, 1.18, 0.20, M["glass_amber"], 1.4)
    # East gable paired Gothic chancel lancets (+nu end) + weathervane finial
    for lv_e in (-1.45, +1.45):
        nbox(+11.28, lv_e, 2.5, 8.2, 0.28, 1.35, M["ashlar_lt"], 1.6)
        nbox(+11.34, lv_e, 2.8, 7.8, 0.20, 0.95, M["glass_amber"], 1.4)
    ab.add_cyl(npt(+11.3, 0.0, 15.8), npt(+11.3, 0.0, 18.0), 0.06, 0.03, 6, M["gold"])

    # West gable arched Gothic oak portal (-nu end)
    nbox(-11.26, 0.0, 0.9, 5.2, 0.34, 2.8, M["ashlar_lt"], 1.8)
    nbox(-11.34, 0.0, 1.0, 4.6, 0.24, 1.9, M["oak_dk"], 1.5)
    # ICONIC WEST RIDGE BELL TURRET (Dachreiter @ lu=-7.6m, ref_nieste_anna.jpg!)
    dt = npt(-7.6, 0.0, 0.0)
    nbox(-7.6, 0.0, 10.5, 14.2, 5.2, 5.2, M["sand"], 2.6)
    nbox(-7.6, 0.0, 14.0, 18.5, 4.8, 4.8, M["bronze_dk"], 2.2)     # Dark bronze standing-seam belfry!
    for sv_s in (-1.0, 1.0):
        nbox(-7.6, sv_s * 2.45, 15.4, 17.6, 1.7, 0.20, M["oak_dk"], 1.6)   # Louvered vents
        nbox(-7.6 + sv_s * 2.45, 0.0, 15.4, 17.6, 0.20, 1.7, M["oak_dk"], 1.6)
    # Green-copper pyramidal spire (18.4..26.2m) + 4 proud copper clock dormer housings (Uhrgauben)!
    add_uv_cyl(ab, dt + Z_UP * 18.4, dt + Z_UP * 26.2, 3.35, 0.14, 4, M["copper_grn"], 2.4)
    for fd, off in [(nu, nu * 2.58), (-nu, -nu * 2.58), (nv, nv * 2.58), (-nv, -nv * 2.58)]:
        # Dormer box behind clock so clock face sits 100% proud of the pyramid slope!
        add_uv_box(ab, dt + fd * 1.62 + Z_UP * 19.6, Vector((1.72, 1.72, 1.72)), nyw, M["copper_grn"], 2.0)
        add_w70_sign(ab, dt + off + Z_UP * 19.6, fd, 1.55, 1.55, "clock_black", M["atlas"], M["copper_grn"], 0.14)
    ab.add_cyl(dt + Z_UP * 26.0, dt + Z_UP * 29.0, 0.07, 0.03, 6, M["gold"])
    add_uv_box(ab, dt + Z_UP * 28.0, Vector((1.2, 0.08, 0.08)), nyw, M["gold"], 1.0)  # Cross bar!
    # Clean plaques on BOTH sides between central buttresses
    add_w70_sign(ab, npt(-2.7, -6.42, 1.75), -nv, 3.8, 1.05, "nieste_anna", M["atlas"], M["oak_dk"], 0.10)
    add_w70_sign(ab, npt(-2.7, +6.42, 1.75), +nv, 3.8, 1.05, "nieste_anna", M["atlas"], M["oak_dk"], 0.10)

    # HERO RATHAUS NIESTE @ exact HVBG (18725.2, -6872.4, L=25.4, W=12.9, yaw_b=-46.3deg!)
    RCX, RCZ = 18725.2, -6872.4
    RY = tg1.height_at(RCX, RCZ)
    ryw = math.radians(-46.3)
    ru, rv = Vector((math.cos(ryw), math.sin(ryw), 0.0)), Vector((-math.sin(ryw), math.cos(ryw), 0.0))

    def rpt(lu, lv, lz):
        return fr.pt(RCX, RCZ, RY) + ru * lu + rv * lv + Z_UP * lz

    def rbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, rpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ryw, mid, uv_sc)

    rbox(0.0, 0.0, -4.5, 2.2, 22.4, 12.2, M["wehr_stone"], 3.0)
    rbox(0.0, 0.0, 2.2, 8.8, 22.8, 12.6, M["cream"], 3.4)
    add_hip_roof(ab, rpt(0.0, 0.0, 0.0), ru, rv, 24.0, 13.8, 8.8, 14.4, M["roof_red"], ridge_ratio=0.58, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-8.0, -4.0, 0.0, +4.0, +8.0):
            for wz0 in (3.0, 5.9):
                rbox(wu, sv_s * 6.36, wz0, wz0 + 1.85, 1.45, 0.22, M["frame_wht"], 1.4)
                rbox(wu, sv_s * 6.42, wz0 + 0.15, wz0 + 1.70, 1.15, 0.14, M["glass_lt"], 1.4)
    add_w70_sign(ab, rpt(0.0, -6.55, 2.55), -rv, 4.2, 1.15, "nieste_rathaus", M["atlas"], M["dark"], 0.10)
    add_w70_sign(ab, rpt(0.0, +6.55, 2.55), +rv, 4.2, 1.15, "nieste_rathaus", M["atlas"], M["dark"], 0.10)

    # 10 Kaufunger Wald 3D Fachwerk Houses + rich HVBG Nieste homes!
    hero_fw_ni = [
        (18753.0, -6924.0, 16.5,  9.8,  +62.3, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (18767.9, -6865.5, 18.6,  9.8, -131.6, 9.2, 3.9, M["oak_red"], M["cream"]),
        (18747.8, -6947.8, 16.5, 11.6, -139.1, 9.2, 3.8, M["oak_dk"],  M["ochre"]),
        (18761.8, -6839.0, 20.0, 11.8,  +70.6, 9.4, 4.4, M["oak_red"], M["white"]),
        (18701.6, -6957.9, 20.0, 10.2, -135.2, 9.4, 3.8, M["oak_dk"],  M["cream"]),
        (18664.9, -6923.3, 20.0, 11.8,  -34.0, 9.4, 3.8, M["oak_red"], M["white"]),
        (18818.8, -6917.0, 20.0, 11.8, -140.3, 9.4, 3.8, M["oak_dk"],  M["ochre"]),
        (18746.0, -6980.6, 17.8, 11.6,  -38.4, 8.7, 3.8, M["oak_red"], M["cream"]),
        (18805.9, -6954.1, 16.5,  9.8,  +42.4, 8.8, 4.2, M["oak_dk"],  M["white"]),
        (18696.8, -6808.2, 20.0, 11.8,  +32.7, 7.8, 4.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ni:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["white"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (18580.0 <= bcx <= 18890.0 and -7035.0 <= bcz <= -6740.0):
            continue
        if math.hypot(bcx - NCX, bcz - NCZ) < 22.0 or math.hypot(bcx - RCX, bcz - RCZ) < 18.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ni):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NIE] Built 1:1 1841 St. Anna Nieste (copper Dachreiter) + Rathaus Nieste + 10 Fachwerk + {built} homes", flush=True)
    return export_w70_glb(ab, mats, "Nieste_St_Anna_Kirche", "nieste_st_anna_kirche")


# ==============================================================================
# SECTOR 2: witzenhausen_hundelshausen_kirche.glb (radius: 1900)
# ==============================================================================
def build_hundelshausen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["witzenhausen_hundelshausen_kirche"], tg2)
    mats, M = build_w70_mats("HND")
    ab = ArchBuilder()

    # 1:1 1866 EV. KIRCHE HUNDELSHAUSEN @ exact HVBG (31333.2, -4706.2, L=33.8, W=12.9, tot=36.9m, yaw_b=+173.4deg!)
    # EXACT MATCH TO ref_hundels_kir.jpg:
    # - Banded warm red/ochre sandstone Neo-Gothic hall nave w/ dark-slate roof & 3 signature transverse
    #   Neo-Gothic gable dormers (Zwerchgiebel) over pointed tracery windows!
    # - Massive 39m square sandstone west tower w/ corner buttresses, 4 corner Gothic pinnacles (Fialen),
    #   4 triangular Wimperg gablets, AND a SOARING OCTAGONAL ALL-STONE SANDSTONE SPIRE (Steinhelm!)
    HCX, HCZ = 31333.2, -4706.2
    HY = max(tg2.height_at(HCX + dx, HCZ + dz) for dx in (-14.0, 0.0, 14.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    hyw = math.radians(-6.6)   # aligned to long axis
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Sandstone churchyard terrace + retaining wall
    hbox(0.0, 0.0, -5.0, 1.1, 38.0, 20.0, M["pave"], 4.4)
    hbox(0.0, -10.1, -4.5, 2.2, 38.2, 0.65, M["sand"], 2.6)
    hbox(0.0, +10.1, -4.5, 2.2, 38.2, 0.65, M["sand"], 2.6)
    # Neo-Gothic Banded Sandstone Nave (-3.0m, 23.0 x 12.6m, -5.0..9.6m) + dark-slate steep gable roof!
    hbox(-3.0, 0.0, -5.0, 9.6, 23.0, 12.6, M["bunt_sand"], 3.0)
    # Horizontal ochre sandstone belt bands matching ref_hundels_kir.jpg!
    for zb in (1.4, 5.2, 9.1):
        hbox(-3.0, 0.0, zb, zb + 0.42, 23.2, 12.8, M["sand"], 2.6)
    add_gable_roof(ab, hpt(-3.0, 0.0, 0.0), hu, hv, 24.0, 13.6, 9.6, 17.4, M["slate"], M["bunt_sand"], uv_s=3.2)

    # 3 SIGNATURE TRANSVERSE NEO-GOTHIC GABLE DORMERS (Zwerchgiebel!) along both sides (ref_hundels_kir.jpg!)
    for sv_s in (-1.0, 1.0):
        for bu in (-13.2, -6.4, +0.4, +7.2):
            hbox(bu, sv_s * 6.75, -4.5, 9.2, 1.05, 1.05, M["sand"], 2.4)
        for wu in (-9.8, -3.0, +3.8):
            # Recessed pointed Gothic tracery lancet + projecting Zwerchgiebel gable dormer!
            hbox(wu, sv_s * 6.38, 2.5, 9.2, 2.45, 0.30, M["sand"], 1.8)
            hbox(wu, sv_s * 6.46, 2.8, 8.8, 1.85, 0.22, M["glass_lt"], 1.5)
            hbox(wu, sv_s * 6.48, 2.8, 8.8, 0.20, 0.26, M["sand"], 1.4)    # Center tracery mullion!
            # Transverse gable rooflet perpendicular to nave ridge (ridge along hv!)
            add_gable_roof(ab, hpt(wu, sv_s * 5.0, 0.0), hv * sv_s, -hu * sv_s, 3.6, 4.4, 9.4, 13.6,
                           M["slate"], M["bunt_sand"], uv_s=2.4)

    # TOWERING 39m NEO-GOTHIC BANDED SANDSTONE WEST TOWER w/ 4 PINNACLES & ALL-STONE SPIRE (Steinhelm!)
    ht = hpt(+12.2, 0.0, 0.0)
    hbox(+12.2, 0.0, -5.0, 21.8, 8.4, 8.4, M["bunt_sand"], 2.8)
    # Horizontal ochre sandstone banding across tower shaft (exact match to ref_hundels_kir.jpg!)
    for zb in (3.0, 6.2, 9.4, 12.6, 15.8, 18.8, 21.4):
        hbox(+12.2, 0.0, zb, zb + 0.50, 8.65, 8.65, M["sand"], 2.4)
    # 4 Stepped Corner Buttresses + 4 Gothic Corner Pinnacles (Fialen!)
    for su_c in (-1.0, 1.0):
        for sv_c in (-1.0, 1.0):
            hbox(+12.2 + su_c * 4.25, sv_c * 4.25, -4.5, 22.8, 1.55, 1.55, M["bunt_sand"], 2.2)
            # Corner Gothic stone pinnacle turret (Fiale!) rising to 26.8m!
            add_uv_cyl(ab, hpt(+12.2 + su_c * 4.1, sv_c * 4.1, 22.6),
                       hpt(+12.2 + su_c * 4.1, sv_c * 4.1, 26.6), 0.78, 0.08, 4, M["sand"], 1.8)
    # 4 Gabled Belfry Sound-Louvers + Clocks
    for fd, off in [(hu, hu * 4.30), (-hu, -hu * 4.30), (hv, hv * 4.30), (-hv, -hv * 4.30)]:
        add_w70_sign(ab, ht + off + Z_UP * 17.5, fd, 1.9, 1.9, "clock_stone", M["atlas"], M["dark"], 0.12)
    # SOARING OCTAGONAL ALL-STONE SANDSTONE SPIRE (Steinhelm, 21.6..37.2m, ref_hundels_kir.jpg!)
    add_uv_cyl(ab, ht + Z_UP * 21.6, ht + Z_UP * 37.2, 3.85, 0.16, 8, M["sand"], 2.8)
    ab.add_cyl(ht + Z_UP * 37.0, ht + Z_UP * 40.2, 0.08, 0.04, 6, M["gold"])

    # Clean church plaques on BOTH sides + Yellow B 451 Hundelshausen Gelstertal sign on clear verge!
    add_w70_sign(ab, hpt(-3.0, -6.58, 1.80), -hv, 4.0, 1.10, "hundels_kirche", M["atlas"], M["oak_dk"], 0.10)
    add_w70_sign(ab, hpt(-3.0, +6.58, 1.80), +hv, 4.0, 1.10, "hundels_kirche", M["atlas"], M["oak_dk"], 0.10)

    b451 = fr.terrain_pt(31333.2, -4674.2, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(b451 + Vector((su_s, 0.0, -1.0)), b451 + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w70_sign(ab, b451 + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "b451_hundels", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Gelstertal 3D Fachwerk Houses + rich HVBG Hundelshausen homes!
    hero_fw_hn = [
        (31363.9, -4712.0, 16.0,  9.6, -101.4, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (31340.9, -4743.5, 20.0, 11.8, -104.1, 9.4, 4.4, M["oak_red"], M["cream"]),
        (31317.2, -4671.1, 17.6, 11.6,  +71.8, 9.4, 4.4, M["oak_dk"],  M["ochre"]),
        (31291.0, -4732.6, 20.0, 11.8,   -3.7, 9.4, 3.8, M["oak_red"], M["white"]),
        (31268.8, -4757.0, 16.5, 11.0, +173.3, 9.4, 3.8, M["oak_dk"],  M["cream"]),
        (31291.2, -4630.1, 20.0, 10.4, -125.6, 9.4, 3.8, M["oak_red"], M["white"]),
        (31222.3, -4662.4, 20.0, 11.8,  -11.2, 8.6, 3.8, M["oak_dk"],  M["ochre"]),
        (31258.1, -4565.5, 20.0, 11.8,  +61.1, 8.2, 4.2, M["oak_red"], M["cream"]),
        (31161.9, -4635.9, 18.0, 11.5, +174.6, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (31131.8, -4670.8, 16.5, 11.6,   -0.4, 9.4, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hn:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"], M["bunt_sand"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (31050.0 <= bcx <= 31385.0 and -4860.0 <= bcz <= -4550.0):
            continue
        if math.hypot(bcx - HCX, bcz - HCZ) < 25.0 or math.hypot(bcx - 31333.2, bcz - (-4674.2)) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_hn):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HND] Built 1:1 1866 Ev. Kirche Hundelshausen (39m Steinhelm + 3 Zwerchgiebel) + B 451 + 10 Fachwerk + {built} homes", flush=True)
    return export_w70_glb(ab, mats, "Witzenhausen_Hundelshausen_Kirche", "witzenhausen_hundelshausen_kirche")


# ==============================================================================
# SECTOR 3: willingshausen_wasenberg_schwalm.glb (radius: 1900)
# ==============================================================================
def build_wasenberg(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["willingshausen_wasenberg_schwalm"], tg3)
    mats, M = build_w70_mats("WSB")
    ab = ArchBuilder()

    # 1:1 1862 "SCHWAELMER DOM" (EV. KIRCHE WASENBERG by Georg Gottlob Ungewitter!)
    # Exact HVBG: (-14894.4, 42216.2, L=33.7, W=18.0, tot=42.4..47m, yaw_b=+16.2deg!)
    # Monumental 3-aisled Neo-Gothic red Buntsandstein hall church + polygonal east choir apse +
    # soaring 47m red-sandstone west tower w/ 4 corner pinnacles & dark-slate octagonal spire!
    WCX, WCZ = -14894.4, 42216.2
    WY = max(tg3.height_at(WCX + dx, WCZ + dz) for dx in (-15.0, 0.0, 15.0) for dz in (-9.0, 0.0, 9.0)) - 0.15
    wyw = math.radians(+16.2)
    wu, wv = Vector((math.cos(wyw), math.sin(wyw), 0.0)), Vector((-math.sin(wyw), math.cos(wyw), 0.0))

    def wpt(lu, lv, lz):
        return fr.pt(WCX, WCZ, WY) + wu * lu + wv * lv + Z_UP * lz

    def wbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, wpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), wyw, mid, uv_sc)

    # Grand sandstone terrace + monumental 3-aisled Red Buntsandstein Hall Nave (25.0 x 16.6m, -5.0..12.6m)
    wbox(0.0, 0.0, -5.0, 1.1, 42.0, 25.0, M["pave"], 4.6)
    wbox(-2.0, 0.0, -5.0, 12.6, 25.0, 16.6, M["bunt_sand"], 3.2)
    wbox(-2.0, 0.0, 12.2, 12.75, 25.4, 17.0, M["sand"], 2.6)
    add_gable_roof(ab, wpt(-2.0, 0.0, 0.0), wu, wv, 26.2, 17.8, 12.6, 21.4, M["slate"], M["bunt_sand"], uv_s=3.4)
    # Polygonal East Choir Apse (-15.2m) w/ 3 recessed Gothic choir lancets & hipped slate cap
    add_uv_cyl(ab, wpt(-15.2, 0.0, -4.5), wpt(-15.2, 0.0, 11.4), 5.6, 5.6, 6, M["bunt_sand"], 3.0)
    add_uv_cyl(ab, wpt(-15.2, 0.0, 11.3), wpt(-15.2, 0.0, 16.8), 6.0, 0.20, 6, M["slate"], 2.6)
    for ang_d in (-60.0, 0.0, +60.0):
        ar = math.radians(ang_d)
        adir = (-wu * math.cos(ar) + wv * math.sin(ar)).normalized()
        ayaw = math.atan2(adir.y, adir.x) + math.pi * 0.5
        ap = wpt(-15.2, 0.0, 6.2) + adir * 4.95
        add_uv_box(ab, ap, Vector((1.75, 0.34, 6.4)), ayaw, M["sand"], 1.6)
        add_uv_box(ab, ap + adir * 0.08, Vector((1.25, 0.24, 5.8)), ayaw, M["glass_lt"], 1.4)

    # Stepped Red-Sandstone Buttresses & 4 Tall Paired Neo-Gothic Lancet Bays (both sides!)
    for sv_s in (-1.0, 1.0):
        for bu in (-13.5, -7.8, -2.0, +3.8, +9.6):
            wbox(bu, sv_s * 8.85, -4.5, 6.4, 1.25, 1.35, M["bunt_sand"], 2.4)
            wbox(bu, sv_s * 8.65, 6.2, 12.0, 0.98, 0.95, M["bunt_sand"], 2.2)
            wbox(bu, sv_s * 8.70, 11.9, 12.3, 1.08, 1.05, M["sand"], 1.8)
        for wu_x in (-10.6, -4.9, +0.9, +6.7):
            wbox(wu_x, sv_s * 8.38, 2.6, 10.6, 2.55, 0.32, M["sand"], 1.8)
            wbox(wu_x, sv_s * 8.46, 2.9, 10.2, 2.00, 0.22, M["glass_lt"], 1.5)
            wbox(wu_x, sv_s * 8.50, 2.9, 10.2, 0.22, 0.26, M["sand"], 1.4)

    # ICONIC 47-METER NEO-GOTHIC RED-SANDSTONE WEST TOWER (+14.0m, 8.8 x 8.8m!)
    wt = wpt(+14.0, 0.0, 0.0)
    wbox(+14.0, 0.0, -5.0, 26.8, 8.8, 8.8, M["bunt_sand"], 3.0)
    for zb in (8.0, 16.5, 22.5, 26.4):
        wbox(+14.0, 0.0, zb, zb + 0.55, 9.2, 9.2, M["sand"], 2.6)
    # Recessed Gothic West Portal & Rose Window (+nu face)
    wbox(+18.48, 0.0, 1.1, 6.4, 0.42, 3.8, M["sand"], 2.0)
    wbox(+18.56, 0.0, 1.2, 5.6, 0.30, 2.6, M["oak_dk"], 1.6)
    add_uv_cyl(ab, wpt(+18.55, 0.0, 11.6), wpt(+18.75, 0.0, 11.6), 1.65, 1.65, 12, M["sand"], 1.6)
    # 4 Corner Buttresses + 4 Stone Gothic Pinnacles (Fialen!) rising to 31.5m!
    for su_c in (-1.0, 1.0):
        for sv_c in (-1.0, 1.0):
            wbox(+14.0 + su_c * 4.45, sv_c * 4.45, -4.5, 27.6, 1.65, 1.65, M["bunt_sand"], 2.4)
            add_uv_cyl(ab, wpt(+14.0 + su_c * 4.3, sv_c * 4.3, 27.4),
                       wpt(+14.0 + su_c * 4.3, sv_c * 4.3, 31.8), 0.85, 0.08, 4, M["sand"], 1.8)
    for fd, off in [(wu, wu * 4.48), (-wu, -wu * 4.48), (wv, wv * 4.48), (-wv, -wv * 4.48)]:
        add_w70_sign(ab, wt + off + Z_UP * 20.5, fd, 2.2, 2.2, "clock_stone", M["atlas"], M["dark"], 0.14)
    # Soaring Octagonal Dark-Slate Spire (26.6..44.4m) + Gold Cross Finial (47.2m total!)
    add_uv_cyl(ab, wt + Z_UP * 26.6, wt + Z_UP * 44.4, 4.15, 0.16, 8, M["slate"], 2.8)
    ab.add_cyl(wt + Z_UP * 44.2, wt + Z_UP * 47.4, 0.09, 0.04, 6, M["gold"])
    add_uv_box(ab, wt + Z_UP * 46.2, Vector((1.4, 0.10, 0.10)), wyw, M["gold"], 1.0)

    # Plaques on BOTH sides between central buttresses + Rotkaeppchenland sign on clear west verge!
    add_w70_sign(ab, wpt(-4.9, -8.56, 1.85), -wv, 4.4, 1.15, "wasenberg_dom", M["atlas"], M["oak_dk"], 0.12)
    add_w70_sign(ab, wpt(-4.9, +8.56, 1.85), +wv, 4.4, 1.15, "wasenberg_dom", M["atlas"], M["oak_dk"], 0.12)

    rs = fr.terrain_pt(-14942.4, 42184.2, 0.0)
    for su_s in (-1.3, +1.3):
        ab.add_cyl(rs + Vector((su_s, 0.0, -1.0)), rs + Vector((su_s, 0.0, 2.28)), 0.07, 0.07, 6, M["galv"])
    add_w70_sign(ab, rs + Z_UP * 2.85, Vector((0.0, -1.0, 0.0)), 3.8, 1.15, "schwalm_sign", M["atlas"], M["galv"], 0.08, double_sided=True)

    # 10 Classic Overhanging Schwalm 3D Fachwerk Farmhouses + rich HVBG Wasenberg homes!
    hero_fw_wb = [
        (-14857.7, 42191.4, 20.0, 11.8,  -73.1, 8.6, 4.6, M["oak_red"], M["white"]),
        (-14920.3, 42259.1, 16.5,  9.8,  +19.7, 9.0, 3.8, M["oak_dk"],  M["cream"]),
        (-14925.7, 42175.9, 17.0, 11.6,  -45.6, 7.8, 3.8, M["oak_red"], M["ochre"]),
        (-14966.7, 42239.6, 16.5, 11.0, -160.9, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (-14814.7, 42207.2, 17.2, 10.6,  +37.0, 8.9, 3.9, M["oak_red"], M["cream"]),
        (-14900.4, 42128.3, 19.2, 11.3, +124.1, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (-14905.3, 42305.6, 20.0, 10.2,  +29.3, 9.4, 3.8, M["oak_red"], M["ochre"]),
        (-14810.5, 42249.1, 19.1, 11.8,  +16.8, 9.4, 4.2, M["oak_dk"],  M["cream"]),
        (-14869.4, 42306.1, 16.5, 10.6, +119.4, 7.4, 3.8, M["oak_red"], M["white"]),
        (-14985.5, 42184.7, 16.5, 11.6,  -37.5, 7.2, 4.4, M["oak_dk"],  M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_wb:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["white"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-15040.0 <= bcx <= -14720.0 and 42065.0 <= bcz <= 42365.0):
            continue
        if math.hypot(bcx - WCX, bcz - WCZ) < 28.0 or math.hypot(bcx - (-14942.4), bcz - 42184.2) < 9.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_wb):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[WSB] Built 1:1 1862 Schwaelmer Dom (47m Ungewitter tower) + Schwalm sign + 10 Fachwerk + {built} homes", flush=True)
    return export_w70_glb(ab, mats, "Willingshausen_Wasenberg_Schwalm", "willingshausen_wasenberg_schwalm")


# ==============================================================================
# SECTOR 4: gudensberg_obervorschuetz_chattengau.glb (radius: 1800)
# ==============================================================================
def build_obervorschuetz(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["gudensberg_obervorschuetz_chattengau"], tg4)
    mats, M = build_w70_mats("OBV")
    ab = ArchBuilder()

    # 1:1 1400 WEHRKIRCHE OBERVORSCHUETZ @ exact HVBG (-3469.2, 10409.0, L=25.1, W=11.4, tot=31.3m, yaw_b=+2.8deg!)
    # EXACT MATCH TO ref_obervor_view.jpg & historic architecture:
    # - Fortified quarry-stone churchyard Ringmauer perimeter wall (Landgraf Hermann II, c. 1400)
    # - Massive 8.4x8.4m rough-coursed quarry-stone late-Gothic Wehrturm + hipped dark-slate base +
    #   octagonal dark-slate lantern belfry w/ 4 clocks + curved Baroque onion cupola (Welsche Haube, 32m!)
    # - Attached 1444 half-timbered Fachwerkschiff nave (stone plinth + overhanging dark-oak 3D Fachwerk walls
    #   on white plaster + bright red-orange clay gable roof!)
    OCX, OCZ = -3469.2, 10409.0
    OY = max(tg4.height_at(OCX + dx, OCZ + dz) for dx in (-12.0, 0.0, 12.0) for dz in (-7.0, 0.0, 7.0)) - 0.15
    oyw = math.radians(+2.8)
    ou, ov = Vector((math.cos(oyw), math.sin(oyw), 0.0)), Vector((-math.sin(oyw), math.cos(oyw), 0.0))

    def opt(lu, lv, lz):
        return fr.pt(OCX, OCZ, OY) + ou * lu + ov * lv + Z_UP * lz

    def obox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, opt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), oyw, mid, uv_sc)

    # Fortified Kirchhof terrace & medieval stone Ringmauer wall (32 x 20m, open gateway south!)
    obox(0.0, 0.0, -5.0, 1.0, 32.0, 20.0, M["pave"], 4.4)
    obox(0.0, +10.0, -4.5, 2.4, 32.2, 0.72, M["wehr_stone"], 2.8)
    obox(-16.0, 0.0, -4.5, 2.4, 0.72, 20.2, M["wehr_stone"], 2.8)
    obox(+16.0, 0.0, -4.5, 2.4, 0.72, 20.2, M["wehr_stone"], 2.8)
    obox(-9.5, -10.0, -4.5, 2.4, 13.0, 0.72, M["wehr_stone"], 2.8)
    obox(+9.5, -10.0, -4.5, 2.4, 13.0, 0.72, M["wehr_stone"], 2.8)

    # UNIQUE 1444 FACHWERKSCHIFF (Half-Timbered Church Nave @ lu=-3.8m, 17.4 x 10.6m!)
    obox(-3.8, 0.0, -5.0, 2.8, 17.4, 10.6, M["wehr_stone"], 3.0)     # Stone ground plinth
    obox(-3.8, 0.0, 2.8, 8.8, 17.8, 11.0, M["white"], 3.4)           # Overhanging Fachwerk white plaster nave!
    # 3D Oak Half-Timbered Posts, Horizontal Rails & Diagonal Braces across the 1444 Fachwerkschiff!
    for zb in (2.8, 5.7, 8.6):
        obox(-3.8, 0.0, zb, zb + 0.28, 18.0, 11.2, M["oak_dk"], 2.0)
    for sv_s in (-1.0, 1.0):
        for pu in (-12.4, -9.5, -6.6, -3.8, -1.0, +1.9, +4.8):
            obox(pu, sv_s * 5.55, 2.8, 8.8, 0.26, 0.24, M["oak_dk"], 1.8)
        for wu in (-8.05, -2.4, +3.35):
            obox(wu, sv_s * 5.56, 3.4, 7.8, 1.65, 0.24, M["oak_dk"], 1.6)
            obox(wu, sv_s * 5.62, 3.65, 7.55, 1.25, 0.16, M["glass_lt"], 1.4)
    add_gable_roof(ab, opt(-3.8, 0.0, 0.0), ou, ov, 18.8, 12.0, 8.8, 15.6, M["roof_red"], M["white"], uv_s=3.2)

    # MASSIVE 1400 LATE-GOTHIC QUARRY-STONE WEHRTURM (+8.8m, 8.4 x 8.4m, ref_obervor_view.jpg!)
    ot = opt(+8.8, 0.0, 0.0)
    obox(+8.8, 0.0, -5.0, 16.4, 8.4, 8.4, M["wehr_stone"], 3.0)
    obox(+8.8, 0.0, 16.2, 16.7, 8.9, 8.9, M["sand"], 2.6)
    # Defensive arrow-slit loops (Schiessscharten) on Wehrturm
    for sv_s in (-1.0, 1.0):
        obox(+8.8, sv_s * 4.24, 9.2, 11.4, 0.48, 0.20, M["dark"], 1.4)
        obox(+8.8 + sv_s * 4.24, 0.0, 9.2, 11.4, 0.20, 0.48, M["dark"], 1.4)
    # Hipped dark-slate base -> solidly seated octagonal dark-slate lantern w/ 4 clocks -> Baroque Onion Cupola!
    add_hip_roof(ab, ot, ou, ov, 9.2, 9.2, 16.6, 20.6, M["slate"], ridge_ratio=0.15, uv_s=2.6)
    add_uv_cyl(ab, ot + Z_UP * 17.8, ot + Z_UP * 24.0, 2.55, 2.45, 8, M["slate"], 2.4)
    for fd, off in [(ou, ou * 2.55), (-ou, -ou * 2.55), (ov, ov * 2.55), (-ov, -ov * 2.55)]:
        add_w70_sign(ab, ot + off + Z_UP * 22.0, fd, 1.55, 1.55, "clock_black", M["atlas"], M["dark"], 0.10)
    add_uv_cyl(ab, ot + Z_UP * 23.9, ot + Z_UP * 25.5, 2.45, 3.20, 8, M["slate"], 2.4)  # Onion bulge!
    add_uv_cyl(ab, ot + Z_UP * 25.4, ot + Z_UP * 26.8, 3.20, 1.90, 8, M["slate"], 2.4)
    add_uv_cyl(ab, ot + Z_UP * 26.7, ot + Z_UP * 29.8, 1.95, 0.14, 8, M["slate"], 2.4)
    ab.add_cyl(ot + Z_UP * 29.6, ot + Z_UP * 32.4, 0.08, 0.04, 6, M["gold"])

    # Plaques on BOTH sides of the 1444 Fachwerkschiff plinth
    add_w70_sign(ab, opt(-3.8, -5.58, 1.65), -ov, 4.2, 1.15, "obervor_wehr", M["atlas"], M["oak_dk"], 0.10)
    add_w70_sign(ab, opt(-3.8, +5.58, 1.65), +ov, 4.2, 1.15, "obervor_wehr", M["atlas"], M["oak_dk"], 0.10)

    # 10 Chattengau 3D Fachwerk Farmhouses + rich HVBG Obervorschuetz homes!
    hero_fw_ob = [
        (-3498.4, 10414.5, 17.4,  9.8,  +93.4, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (-3440.8, 10420.1, 20.0, 11.0, -170.1, 9.4, 3.8, M["oak_red"], M["cream"]),
        (-3476.8, 10370.1, 16.5,  9.8,  +89.4, 9.4, 3.8, M["oak_dk"],  M["ochre"]),
        (-3420.8, 10438.8, 16.5, 10.2,  +89.7, 8.2, 3.8, M["oak_red"], M["white"]),
        (-3510.4, 10369.1, 17.8, 11.8,  +91.1, 9.4, 3.8, M["oak_dk"],  M["cream"]),
        (-3399.8, 10403.6, 20.0,  9.8,  -69.9, 9.0, 3.8, M["oak_red"], M["white"]),
        (-3438.2, 10345.9, 17.1,  9.8,  -85.9, 9.4, 3.8, M["oak_dk"],  M["ochre"]),
        (-3396.0, 10439.9, 16.5,  9.8,   -2.3, 8.7, 3.8, M["oak_red"], M["cream"]),
        (-3537.2, 10456.1, 17.5,  9.8,  -18.3, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (-3519.5, 10334.7, 20.0, 11.8,   +6.5, 9.4, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ob:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-3610.0 <= bcx <= -3300.0 and 10260.0 <= bcz <= 10560.0):
            continue
        if math.hypot(bcx - OCX, bcz - OCZ) < 25.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ob):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[OBV] Built 1:1 1400 Wehrkirche Obervorschuetz (Wehrturm + 1444 Fachwerkschiff) + 10 Fachwerk + {built} homes", flush=True)
    return export_w70_glb(ab, mats, "Gudensberg_Obervorschuetz_Chattengau", "gudensberg_obervorschuetz_chattengau")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave70_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_nieste.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_hundelshausen.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wasenberg.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_obervorschuetz.json"))

    results = {}
    results["nieste_st_anna_kirche"]                 = build_nieste(scene["nieste"], tg1)
    results["witzenhausen_hundelshausen_kirche"]     = build_hundelshausen(scene["hundelshausen"], tg2)
    results["willingshausen_wasenberg_schwalm"]      = build_wasenberg(scene["wasenberg"], tg3)
    results["gudensberg_obervorschuetz_chattengau"]  = build_obervorschuetz(scene["obervorschuetz"], tg4)

    print("\n=== WAVE 70 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
