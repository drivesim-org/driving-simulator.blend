#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 31 -- North Hesse Regional Hubs & RT1/RT4 Corridors:
  1. volkmarsen_kugelsburg_rt4.glb (radius: 1400)
       (1:1 48m Kath. Stadtpfarrkirche St. Marien matching ref_volkmarsen_st_marien.jpg w/ buff ashlar tower,
        bright blue/gold clock, carved stone parapet & gargoyles, concave Baroque slate bell spire & red-tiled
        choir gable; Rathaus Volkmarsen; Marktbrunnen; RegioTram RT4 Bahnhof Volkmarsen on rails.json.gz;
        10 overhanging 3D Fachwerk houses + HVBG Altstadt)
  2. kugelsburg_castle_ruin.glb (radius: 2600 -- surgical standalone 1200 castle peak ruin!)
       (1:1 1200 Kugelsburg matching ref_kugelsburg.jpg: 22m square ruined grey-limestone keep w/ arched portal
        & stepped broken east wall on red-sandstone rock foundation, 21.4m cylindrical Bergfried lookout tower,
        castle gatehouse tavern & sweeping medieval curtain walls w/ -10m cliff skirts!)
  3. immenhausen_glasmuseum_rt1.glb (radius: 1300)
       (1:1 Glasmuseum Immenhausen / Glashuette Suessmuth matching ref_immenhausen_glasmuseum.jpg: iconic 1950s
        circular curved glass display pavilion on sandstone plinth w/ thin perimeter posts & cantilevered roof,
        historic red-brick & white museum hall, RegioTram RT1 Bahnhof Immenhausen strictly on rails.json.gz!)
  4. immenhausen_stadtkirche_altstadt.glb (radius: 1300 -- surgical non-overlapping town center!)
       (14th-c. 44m Gothic Ev. Stadtkirche St. Georg, Rathaus Immenhausen, Marktbrunnen, 10 Fachwerk + HVBG blocks)
  5. borken_hessen_altstadt_tower.glb (radius: 1500)
       (1:1 Ev. Stadtkirche Borken matching ref_borken_stadtkirche.jpg: elevated red Buntsandstein terraced wall
        & steps, deep red Buntsandstein church & square tower w/ white/gold clocks, twin arched louvers & slate
        pyramid spire; Hessisches Braunkohle Bergbaumuseum w/ monumental 24m steel winding headframe Foerdergeruest
        & twin spoked sheave wheels + colorful mining art steles; Altes Rathaus Borken + 10 Fachwerk + HVBG Altstadt)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave31_v300"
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
import build_kassel_wave15 as kw15
import build_kassel_wave24 as kw24

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_catenary_line = knz.add_catenary_line
clip_polyline_bbox = knz.clip_polyline_bbox
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
nearest_line_info = kw15.nearest_line_info
add_lean_town_house = kw24.add_lean_town_house
add_stone_fountain = kw24.add_stone_fountain
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "volkmarsen_kugelsburg_rt4":          (-19950.00, -17470.00),
    "kugelsburg_castle_ruin":             (-18960.00, -17815.00),
    "immenhausen_glasmuseum_rt1":         (  4340.00, -19480.00),
    "immenhausen_stadtkirche_altstadt":   (  5385.00, -19465.00),
    "borken_hessen_altstadt_tower":       ( -8085.00,  23060.00),
}

# Signage Atlas UV Table (w31_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W31_UV = {
    "rathaus_volkmarsen":   (4/2048,    1 - 252/1024,  820/2048,  1 - 4/1024),
    "rt4_volkmarsen":       (844/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "clock_blue":           (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "glasmuseum":           (4/2048,    1 - 520/1024,  1016/2048, 1 - 276/1024),
    "rt1_immenhausen":      (1040/2048, 1 - 520/1024,  1680/2048, 1 - 276/1024),
    "clock_white":          (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "rathaus_immenhausen":  (4/2048,    1 - 768/1024,  820/2048,  1 - 544/1024),
    "kugelsburg_1200":      (844/2048,  1 - 768/1024,  1680/2048, 1 - 544/1024),
    "bergbaumuseum":        (4/2048,    1 - 1016/1024, 1016/2048, 1 - 792/1024),
    "rathaus_borken":       (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w31_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W31_UV[key]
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


def export_w31_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W31] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w31_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("stifts_sand", make_pbr_mat(f"{prefix}_StiftsSand", os.path.join(W27_TEX, "w27_stifts_sandstone.jpg"), rough_val=0.88, spec=0.14))
    reg("rubble", make_pbr_mat(f"{prefix}_Rubble", os.path.join(W24_TEX, "w24_basalt_rubble.jpg"), rough_val=0.90, spec=0.14))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("hen_brick", make_pbr_mat(f"{prefix}_HenBrick", os.path.join(W13_TEX, "w13_henschel_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w31_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.93, 0.92, 0.89), roughness=0.72, spec=0.20))
    reg("art_red", make_solid_mat(f"{prefix}_ArtRed", (0.76, 0.16, 0.12), roughness=0.46, metallic=0.35, spec=0.40))
    reg("art_blue", make_solid_mat(f"{prefix}_ArtBlue", (0.12, 0.36, 0.72), roughness=0.46, metallic=0.35, spec=0.40))
    reg("art_yellow", make_solid_mat(f"{prefix}_ArtYellow", (0.88, 0.68, 0.10), roughness=0.46, metallic=0.35, spec=0.40))
    reg("door_blue", make_solid_mat(f"{prefix}_DoorBlue", (0.20, 0.42, 0.64), roughness=0.52, spec=0.30))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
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
# SECTOR 1: volkmarsen_kugelsburg_rt4.glb (radius: 1400)
# ==============================================================================
def build_volkmarsen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["volkmarsen_kugelsburg_rt4"], tg1)
    mats, M = build_w31_mats("VLK")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 48 m KATH. STADTPFARRKIRCHE ST. MARIEN VOLKMARSEN (B77 @ -20044.8, -17687.6)
    #    EXACT MATCH TO ref_volkmarsen_st_marien.jpg:
    #    - Warm grey-buff ashlar sandstone Gothic hall nave w/ steep dark-slate roof + RED-TILED east choir gable!
    #    - Massive square west tower w/ bright blue & gold clock, carved stone balustrade + 4 corner gargoyles!
    #    - Concave-curved dark-slate Baroque bell spire (Welsche Haube) & tall iron cross!
    # ------------------------------------------------------------------
    MCX, MCZ = -20044.8, -17687.6
    MY = tg1.height_at(MCX, MCZ)
    myw = math.radians(17.0)  # +U = ENE (Choir), -U = WSW (Tower) matching B77!
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    # Hall Nave (+1 m -> +20 m, dark-slate gable roof) + Distinctive RED-TILED lower East Choir (+16 m -> +26 m)!
    mbox(+2.0, 0.0, -4.5, 14.8, 25.0, 21.6, M["wehr_stone"], 3.6)
    add_gable_roof(ab, mpt(+2.0, 0.0, 0.0), mu, mv, 25.6, 22.4, 14.8, 26.8, M["slate"], M["wehr_stone"], uv_s=3.6)
    mbox(+19.5, 0.0, -4.5, 11.4, 13.0, 12.6, M["wehr_stone"], 3.4)
    add_gable_roof(ab, mpt(+19.5, 0.0, 0.0), mu, mv, 13.6, 13.4, 11.4, 19.6, M["roof_red"], M["wehr_stone"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for wu in (-5.5, +1.5, +8.5):
            mbox(wu, sv_s * 10.88, 3.2, 12.8, 2.2, 0.30, M["glass"], 1.8)
            mbox(wu + 3.4, sv_s * 11.35, -4.5, 13.8, 1.25, 1.35, M["sand"], 2.4)
    # Monumental West Tower (lu = -14.5, H = 48.2 m!) matching ref_volkmarsen_st_marien.jpg 1:1!
    tw_v = mpt(-14.5, 0.0, 0.0)
    mbox(-14.5, 0.0, -4.5, 33.2, 10.6, 10.6, M["wehr_stone"], 3.6)
    mbox(-14.5, 0.0, 33.0, 34.8, 11.8, 11.8, M["sand"], 2.8)  # Carved parapet gallery
    for su_g in (-1.0, 1.0):
        for sv_g in (-1.0, 1.0):
            gp = tw_v + mu * (su_g * 6.3) + mv * (sv_g * 6.3) + Z_UP * 33.6
            add_uv_box(ab, gp, Vector((1.4, 0.45, 0.45)), myw + math.atan2(sv_g, su_g), M["sand"], 1.4)
    for fd, off in [(mv, mv * 5.42), (-mv, -mv * 5.42), (mu, mu * 5.42), (-mu, -mu * 5.42)]:
        add_w31_sign(ab, tw_v + off + Z_UP * 27.6, fd, 2.7, 2.7, "clock_blue", M["atlas"], M["dark"], 0.14)
    # Concave Baroque Dark-Slate Bell Spire (Welsche Haube, +34.6 -> +47.8 m!) + Iron Cross
    add_hip_roof(ab, tw_v, mu, mv, 10.4, 10.4, 34.6, 41.2, M["slate"], ridge_ratio=0.18, uv_s=3.0)
    ab.add_cyl(tw_v + Z_UP * 40.6, tw_v + Z_UP * 47.4, 2.2, 0.14, 8, M["slate"])
    ab.add_cyl(tw_v + Z_UP * 47.2, tw_v + Z_UP * 50.6, 0.10, 0.04, 6, M["gold"])

    # ------------------------------------------------------------------
    # 2. HISTORIC RATHAUS VOLKMARSEN (B204 @ -19991.4, -17675.2) + MARKTBRUNNEN + RT4 BAHNHOF VOLKMARSEN!
    # ------------------------------------------------------------------
    RHX, RHZ = -19991.4, -17675.2
    rh_yw = math.radians(25.0)
    rh_v = Vector((-math.sin(rh_yw), math.cos(rh_yw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg1, RHX, RHZ, 26.0, 15.0, rh_yw, 11.4, 5.6, M, M["oak_red"], M["cream"], barn_door=True)
    rh_b = fr.pt(RHX, RHZ, tg1.height_at(RHX, RHZ))
    ab.add_cyl(rh_b + Z_UP * 15.8, rh_b + Z_UP * 20.0, 1.6, 1.4, 8, M["slate"])
    ab.add_cyl(rh_b + Z_UP * 20.0, rh_b + Z_UP * 23.4, 1.7, 0.12, 8, M["copper_tq"])
    add_w31_sign(ab, rh_b + rh_v * 7.88 + Z_UP * 7.8, +rh_v, 9.2, 2.3, "rathaus_volkmarsen", M["atlas"], M["oak_red"], 0.14)
    add_w31_sign(ab, rh_b - rh_v * 7.88 + Z_UP * 7.8, -rh_v, 9.2, 2.3, "rathaus_volkmarsen", M["atlas"], M["oak_red"], 0.14)
    add_stone_fountain(ab, fr.terrain_pt(-20022.0, -17642.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.3)

    # RegioTram RT4 Bahnhof Volkmarsen (-19822, -17218) strictly on rails.json.gz (ZERO static trams!)
    for r_i, rl in enumerate(s1_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], -19920.0, -19740.0, -17385.0, -17145.0, pad=10.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=5.0, cross_span=False)
    bv_p = fr.terrain_pt(-19822.0, -17218.0, 0.08)
    bvy = math.radians(65.0)
    bvu, bvv = Vector((math.cos(bvy), math.sin(bvy), 0.0)), Vector((-math.sin(bvy), math.cos(bvy), 0.0))
    add_uv_box(ab, bv_p + Z_UP * 0.25, Vector((52.0, 4.2, 0.68)), bvy, M["pave"], 5.0)
    add_uv_box(ab, bv_p - bvv * 1.65 + Z_UP * 0.62, Vector((51.6, 0.34, 0.05)), bvy, M["white"], 4.0)
    add_uv_box(ab, bv_p - bvv * 1.25 + Z_UP * 0.62, Vector((51.6, 0.28, 0.05)), bvy, M["door_blue"], 4.0)
    add_uv_box(ab, bv_p + Z_UP * 3.05, Vector((9.2, 2.1, 0.14)), bvy, M["dark"], 2.0)
    add_uv_box(ab, bv_p + bvv * 0.92 + Z_UP * 1.80, Vector((8.8, 0.08, 2.2)), bvy, M["glass"], 2.0)
    ab.add_cyl(bv_p + bvu * 9.5, bv_p + bvu * 9.5 + Z_UP * 2.55, 0.08, 0.07, 6, M["galv"])
    add_w31_sign(ab, bv_p + bvu * 9.5 + Z_UP * 3.15, -bvv, 3.4, 1.35, "rt4_volkmarsen", M["atlas"], M["dark"], 0.12, double_sided=True)

    # 10 Overhanging 3D Hessian Fachwerk Houses around Heumarkt, Marktplatz & Steinweg!
    hero_fw_vlk = [
        (-20068.0, -17572.0, 18.5, 11.0,  64.0, 9.2, 4.8, M["oak_dk"],  M["white"]),
        (-20054.0, -17538.0, 18.5, 11.0,  64.0, 9.4, 4.8, M["oak_red"], M["cream"]),
        (-20084.0, -17598.0, 18.5, 11.0,  64.0, 9.0, 4.6, M["oak_dk"],  M["ochre"]),
        (-20012.0, -17606.0, 19.0, 11.2,  24.0, 9.4, 4.8, M["oak_red"], M["white"]),
        (-19972.0, -17624.0, 19.0, 11.2,  62.0, 9.2, 4.8, M["oak_dk"],  M["cream"]),
        (-19952.0, -17652.0, 18.5, 11.0,  62.0, 9.4, 4.8, M["oak_red"], M["ochre"]),
        (-19922.0, -17602.0, 19.0, 11.2,  62.0, 9.2, 4.8, M["oak_dk"],  M["white"]),
        (-19866.0, -17532.0, 19.0, 11.2,  60.0, 9.0, 4.6, M["oak_red"], M["cream"]),
        (-19842.0, -17488.0, 18.5, 11.0,  60.0, 9.2, 4.8, M["oak_dk"],  M["white"]),
        (-19904.0, -17692.0, 19.5, 11.4,  24.0, 9.4, 4.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_vlk:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Volkmarsen HVBG blocks inside tight mask [-20130..-19775, -17755..-17165]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-20130.0 <= bcx <= -19775.0 and -17755.0 <= bcz <= -17165.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (MCX, MCZ, 28.0), (RHX, RHZ, 20.0), (-20022.0, -17642.0, 12.0), (-19822.0, -17218.0, 28.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.0 for (hx, hz, *_) in hero_fw_vlk):
            continue
        d_tr, _, _ = nearest_line_info(s1_data["rails"], bcx, bcz)
        if d_tr < 14.0:
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 80.0:
            continue
        add_lean_town_house(ab, fr, tg1, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[VLK] Built 1:1 48m St. Marien + Rathaus + RT4 Bahnhof + 10 Fachwerk + {built} Altstadt blocks", flush=True)
    return export_w31_glb(ab, mats, "Volkmarsen_Kugelsburg_RT4", "volkmarsen_kugelsburg_rt4")


# ==============================================================================
# SECTOR 2 (Surgical Standalone Peak!): kugelsburg_castle_ruin.glb (radius: 2600)
# ==============================================================================
def build_kugelsburg_ruin(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kugelsburg_castle_ruin"], tg2)
    mats, M = build_w31_mats("KUG")
    ab = ArchBuilder()

    # 1:1 1200 KUGELSBURG CASTLE RUIN (ref_kugelsburg.jpg):
    # A. 22 m Square Ruined Grey-Limestone Keep (B0 @ -18960.3, -17802.4) on battered red-sandstone volcanic rock!
    KX, KZ = -18960.3, -17802.4
    kb = fr.pt(KX, KZ, tg2.height_at(KX, KZ))
    kyw = math.radians(28.6)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))
    # Battered red-sandstone rock foundation (-10.0 -> +3.5 m!)
    add_uv_box(ab, kb - Z_UP * 3.2, Vector((12.5, 12.5, 13.6)), kyw, M["bunt_sand"], 3.4)
    # 22 m Square Limestone Keep w/ dramatic stepped broken east wall & high arched medieval portal!
    add_uv_box(ab, kb + Z_UP * 11.2, Vector((8.6, 8.6, 20.5)), kyw, M["wehr_stone"], 3.4)
    add_uv_box(ab, kb + ku * 1.8 + Z_UP * 16.5, Vector((5.2, 8.6, 11.0)), kyw, M["wehr_stone"], 3.4)  # Taller west wall crest!
    add_uv_box(ab, kb - kv * 4.35 + Z_UP * 12.8, Vector((1.8, 0.32, 3.0)), kyw, M["dark"], 1.4)       # High medieval arch opening!
    # B. 21.4 m Cylindrical Sandstone Bergfried Lookout Tower (B3 @ -18946.6, -17841.3)!
    RX, RZ = -18946.6, -17841.3
    rb = fr.pt(RX, RZ, tg2.height_at(RX, RZ))
    ab.add_cyl(rb - Z_UP * 10.0, rb + Z_UP * 20.5, 4.2, 3.9, 16, M["wehr_stone"])
    ab.add_cyl(rb + Z_UP * 20.5, rb + Z_UP * 21.6, 4.35, 4.35, 16, M["sand"])
    for ci in range(12):
        ang = 2.0 * math.pi * ci / 12.0
        mp = rb + Vector((4.1 * math.cos(ang), 4.1 * math.sin(ang), 22.3))
        ab.add_cyl(mp - Z_UP * 0.7, mp + Z_UP * 0.7, 0.06, 0.06, 5, M["dark"])
    ab.add_cyl(rb + Z_UP * 21.6, rb + Z_UP * 27.2, 0.09, 0.05, 6, M["white"])
    add_uv_box(ab, rb + Vector((1.1, 0.0, 26.2)), Vector((2.2, 0.06, 1.2)), 0.0, M["art_red"], 1.0)
    # C. Medieval Castle Gatehouse & Tavern (B2 @ -18981.0, -17812.0, Kugelsburg 1!) + Curtain Walls!
    GX, GZ = -18981.0, -17812.0
    gb = fr.pt(GX, GZ, tg2.height_at(GX, GZ))
    add_uv_box(ab, gb + Z_UP * 0.5, Vector((18.5, 14.0, 14.0)), kyw, M["wehr_stone"], 3.4)
    add_gable_roof(ab, gb, ku, kv, 19.2, 14.8, 7.5, 13.0, M["roof_red"], M["wehr_stone"], uv_s=3.4)
    add_w31_sign(ab, gb - kv * 7.25 + Z_UP * 5.2, -kv, 6.8, 1.8, "kugelsburg_1200", M["atlas"], M["oak_dk"], 0.12)
    # Sweeping Ruined Limestone Curtain Ring Walls connecting B2 -> B0 -> B1 -> B3 (-10.0 m cliff skirts!)
    ring_pts = [(-18984, -17802), (-18960, -17798), (-18944, -17806), (-18936, -17828),
                (-18944, -17846), (-18966, -17848), (-18984, -17830), (-18984, -17802)]
    for i in range(len(ring_pts) - 1):
        x0, z0 = ring_pts[i]
        x1, z1 = ring_pts[i + 1]
        xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        ym = tg2.height_at(xm, zm)
        seg_l = math.hypot(x1 - x0, z1 - z0) + 1.0
        sy = math.atan2(-(z1 - z0), x1 - x0)
        wh = 5.6 if i in (0, 1, 2) else 4.2
        add_uv_box(ab, fr.pt(xm, zm, ym) + Z_UP * (0.5 * (wh - 10.0)), Vector((seg_l, 2.0, wh + 10.0)), sy, M["wehr_stone"], 3.4)

    print("[KUG] Built 1:1 1200 Kugelsburg (22m square keep + 21.4m round Bergfried + tavern + curtain walls)", flush=True)
    return export_w31_glb(ab, mats, "Kugelsburg_Castle_Ruin", "kugelsburg_castle_ruin")


# ==============================================================================
# SECTOR 3: immenhausen_glasmuseum_rt1.glb (radius: 1300)
# ==============================================================================
def build_immenhausen_rt1(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["immenhausen_glasmuseum_rt1"], tg3)
    mats, M = build_w31_mats("IMR")
    ab = ArchBuilder()

    # 1. REGIOTRAM RT1 BAHNHOF IMMENHAUSEN (4278, -19448) strictly along rails.json.gz (ZERO static trams!)
    for r_i, rl in enumerate(s3_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 4210.0, 4315.0, -19615.0, -19325.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=34.0, pole_side=6.2, cross_span=True)
    STX, STZ = 4278.0, -19448.0
    STY = tg3.height_at(STX, STZ)
    syw = math.radians(-82.0)  # Exact match to red RT1 railway line on blueprint_immenhausen_rt1.png!
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))
    stb = fr.pt(STX, STZ, STY)
    for sv_s in (-1.0, 1.0):
        pc = stb + sv * (sv_s * 5.2)
        add_uv_box(ab, pc - Z_UP * 0.25, Vector((58.0, 3.6, 2.0)), syw, M["pave"], 5.0)
        add_uv_box(ab, pc - sv * (sv_s * 1.32) + Z_UP * 0.78, Vector((57.6, 0.34, 0.05)), syw, M["white"], 4.0)
        add_uv_box(ab, pc - sv * (sv_s * 0.94) + Z_UP * 0.78, Vector((57.6, 0.28, 0.05)), syw, M["door_blue"], 4.0)
        add_uv_box(ab, pc + Z_UP * 3.35, Vector((8.6, 2.0, 0.14)), syw, M["dark"], 2.0)
        add_uv_box(ab, pc + sv * (sv_s * 0.88) + Z_UP * 2.1, Vector((8.2, 0.08, 2.2)), syw, M["glass"], 2.0)
        add_w31_sign(ab, pc + su * 10.0 + Z_UP * 3.05, -sv * sv_s, 3.4, 1.35, "rt1_immenhausen", M["atlas"], M["dark"], 0.10, double_sided=True)
        ab.add_cyl(pc - su * 10.0 + Z_UP * 0.75, pc - su * 10.0 + Z_UP * 2.75, 0.07, 0.06, 6, M["galv"])
        add_w31_sign(ab, pc - su * 10.0 + Z_UP * 3.25, su, 2.8, 1.15, "rt1_immenhausen", M["atlas"], M["dark"], 0.10, double_sided=True)

    # 2. 1:1 GLASMUSEUM IMMENHAUSEN / GLASHUETTE SUESSMUTH (ref_immenhausen_glasmuseum.jpg!)
    # A. ICONIC 1950s CIRCULAR CURVED GLASS DISPLAY PAVILION (Glaspavillon @ 4342, -19428!)
    PX, PZ = 4342.0, -19428.0
    pb = fr.pt(PX, PZ, tg3.height_at(PX, PZ))
    ab.add_cyl(pb - Z_UP * 2.5, pb + Z_UP * 1.15, 5.8, 5.8, 16, M["bunt_sand"])   # Dressed sandstone curved base wall!
    ab.add_cyl(pb + Z_UP * 1.15, pb + Z_UP * 4.45, 5.45, 5.45, 16, M["glass_lt"]) # Continuous 360-deg curved glass vitrine!
    ab.add_cyl(pb + Z_UP * 4.45, pb + Z_UP * 4.95, 7.2, 7.2, 16, M["white"])      # Dramatic cantilevered 1950s flat circular roof!
    ab.add_cyl(pb + Z_UP * 4.95, pb + Z_UP * 5.20, 7.3, 7.0, 16, M["dark"])
    for ci in range(8):
        ang = 2.0 * math.pi * ci / 8.0
        col_p = pb + Vector((6.65 * math.cos(ang), 6.65 * math.sin(ang), 0.0))
        ab.add_cyl(col_p - Z_UP * 0.5, col_p + Z_UP * 4.5, 0.08, 0.08, 6, M["oak_red"])
    ab.add_cyl(pb + Z_UP * 5.1, pb + Z_UP * 7.8, 0.07, 0.04, 6, M["oak_red"])     # Iconic "1946" weathervane!
    add_uv_box(ab, pb + Z_UP * 7.2, Vector((1.6, 0.08, 0.42)), 0.0, M["oak_red"], 1.0)
    # B. HISTORIC RED-BRICK & WHITE GLASMUSEUM EXHIBITION HALL (B58 @ 4362, -19462) + GLASHUETTE HALL (B38)!
    GX, GZ = 4362.0, -19462.0
    gb = fr.pt(GX, GZ, tg3.height_at(GX, GZ))
    gyw = math.radians(-35.0)
    gu, gv = Vector((math.cos(gyw), math.sin(gyw), 0.0)), Vector((-math.sin(gyw), math.cos(gyw), 0.0))
    add_uv_box(ab, gb + Z_UP * 3.8, Vector((28.0, 18.0, 14.5)), gyw, M["white"], 3.6)
    add_uv_box(ab, gb - gu * 14.2 + Z_UP * 3.5, Vector((10.0, 16.0, 13.5)), gyw, M["hen_brick"], 3.4)  # Red-brick entrance wing!
    add_gable_roof(ab, gb, gu, gv, 28.8, 18.8, 11.0, 16.5, M["roof_red"], M["white"], uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-9.0, -3.0, +3.0, +9.0):
            add_uv_box(ab, gb + gu * wu + gv * (sv_s * 9.08) + Z_UP * 7.2, Vector((2.6, 0.22, 3.0)), gyw, M["glass_lt"], 1.6)
    add_w31_sign(ab, gb - gv * 9.35 + Z_UP * 4.4, -gv, 11.2, 2.5, "glasmuseum", M["atlas"], M["dark"], 0.14)
    add_w31_sign(ab, gb + gv * 9.35 + Z_UP * 4.4, +gv, 11.2, 2.5, "glasmuseum", M["atlas"], M["dark"], 0.14)

    # Surrounding Am Bahnhof / An der Glashuette HVBG blocks inside tight mask [4210..4495, -19610..-19335]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (4210.0 <= bcx <= 4495.0 and -19610.0 <= bcz <= -19335.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (STX, STZ, 34.0), (PX, PZ, 14.0), (GX, GZ, 22.0),
        ]):
            continue
        d_tr, _, _ = nearest_line_info(s3_data["rails"], bcx, bcz)
        if d_tr < 15.0:
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 95.0:
            continue
        add_lean_town_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[IMR] Built 1:1 Glasmuseum (1950s Glaspavillon + Hall) + RT1 Bahnhof Immenhausen + {built} blocks", flush=True)
    return export_w31_glb(ab, mats, "Immenhausen_Glasmuseum_RT1", "immenhausen_glasmuseum_rt1")


# ==============================================================================
# SECTOR 4: immenhausen_stadtkirche_altstadt.glb (radius: 1300)
# ==============================================================================
def build_immenhausen_town(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["immenhausen_stadtkirche_altstadt"], tg4)
    mats, M = build_w31_mats("IMT")
    ab = ArchBuilder()

    # 1. 14TH-C. GOTHIC EV. STADTKIRCHE ST. GEORG (B105 @ 5361.6, -19478.6, H = 43.9 m!)
    SCX, SCZ = 5361.6, -19478.6
    SY = tg4.height_at(SCX, SCZ)
    syw = math.radians(-7.4)
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))
    sb = fr.pt(SCX, SCZ, SY)
    add_uv_box(ab, sb + su * 5.0 + Z_UP * 5.8, Vector((32.0, 19.0, 20.0)), syw, M["stifts_sand"], 3.6)
    add_hip_roof(ab, sb + su * 5.0, su, sv, 32.8, 19.8, 15.8, 27.6, M["roof_red"], ridge_ratio=0.72, uv_s=3.6)
    for sv_s in (-1.0, 1.0):
        for wu in (-5.0, +2.0, +9.0, +16.0):
            add_uv_box(ab, sb + su * wu + sv * (sv_s * 9.58) + Z_UP * 8.4, Vector((2.1, 0.30, 9.6)), syw, M["glass"], 1.8)
    tw_g = sb - su * 14.0
    add_uv_box(ab, tw_g + Z_UP * 11.5, Vector((9.6, 9.6, 31.0)), syw, M["stifts_sand"], 3.4)
    for fd_g, off_g in [(sv, sv * 4.88), (-sv, -sv * 4.88), (su, su * 4.88), (-su, -su * 4.88)]:
        add_w31_sign(ab, tw_g + off_g + Z_UP * 23.6, fd_g, 2.4, 2.4, "clock_white", M["atlas"], M["dark"], 0.12)
    ab.add_cyl(tw_g + Z_UP * 26.8, tw_g + Z_UP * 44.2, 4.3, 0.14, 8, M["slate"])
    ab.add_cyl(tw_g + Z_UP * 44.0, tw_g + Z_UP * 47.0, 0.12, 0.05, 6, M["gold"])

    # 2. HISTORIC RATHAUS IMMENHAUSEN (Marktplatz 1 @ 5415, -19476) + MARKTBRUNNEN + 10 FACHWERK!
    RHX, RHZ = 5415.0, -19476.0
    rh_yw = math.radians(-5.0)
    rh_v = Vector((-math.sin(rh_yw), math.cos(rh_yw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg4, RHX, RHZ, 26.0, 15.0, rh_yw, 11.0, 5.6, M, M["oak_red"], M["cream"], barn_door=True)
    rh_b = fr.pt(RHX, RHZ, tg4.height_at(RHX, RHZ))
    ab.add_cyl(rh_b + Z_UP * 15.5, rh_b + Z_UP * 19.6, 1.6, 1.4, 8, M["slate"])
    ab.add_cyl(rh_b + Z_UP * 19.6, rh_b + Z_UP * 23.0, 1.7, 0.12, 8, M["copper_tq"])
    add_w31_sign(ab, rh_b - rh_v * 7.88 + Z_UP * 7.8, -rh_v, 9.2, 2.3, "rathaus_immenhausen", M["atlas"], M["oak_red"], 0.14)
    add_w31_sign(ab, rh_b + rh_v * 7.88 + Z_UP * 7.8, +rh_v, 9.2, 2.3, "rathaus_immenhausen", M["atlas"], M["oak_red"], 0.14)
    add_stone_fountain(ab, fr.terrain_pt(5396.0, -19450.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.3)

    hero_fw_imt = [
        (5438.0, -19442.0, 20.0, 11.4,  -4.0, 9.4, 4.8, M["oak_dk"],  M["white"]),
        (5462.0, -19476.0, 19.0, 11.2,  -4.0, 9.2, 4.8, M["oak_red"], M["ochre"]),
        (5408.0, -19528.0, 19.5, 11.4,  -6.0, 9.4, 4.8, M["oak_dk"],  M["cream"]),
        (5368.0, -19540.0, 19.0, 11.2,  -6.0, 9.2, 4.8, M["oak_red"], M["white"]),
        (5322.0, -19486.0, 18.5, 11.0,  22.0, 9.0, 4.6, M["oak_dk"],  M["cream"]),
        (5314.0, -19442.0, 19.0, 11.2,  -4.0, 9.2, 4.8, M["oak_red"], M["ochre"]),
        (5362.0, -19412.0, 19.5, 11.2,  76.0, 9.4, 4.8, M["oak_dk"],  M["white"]),
        (5402.0, -19402.0, 19.5, 11.4,  76.0, 9.2, 4.8, M["oak_red"], M["cream"]),
        (5442.0, -19412.0, 19.0, 11.2,  -4.0, 9.2, 4.8, M["oak_dk"],  M["ochre"]),
        (5468.0, -19442.0, 19.0, 11.2,  -4.0, 9.0, 4.6, M["oak_red"], M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_imt:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (5215.0 <= bcx <= 5565.0 and -19615.0 <= bcz <= -19325.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (SCX, SCZ, 28.0), (RHX, RHZ, 20.0), (5396.0, -19450.0, 12.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.0 for (hx, hz, *_) in hero_fw_imt):
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 85.0:
            continue
        add_lean_town_house(ab, fr, tg4, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[IMT] Built 44m St. Georg + Rathaus Immenhausen + 10 Fachwerk + {built} Altstadt blocks", flush=True)
    return export_w31_glb(ab, mats, "Immenhausen_Stadtkirche_Altstadt", "immenhausen_stadtkirche_altstadt")


# ==============================================================================
# SECTOR 5: borken_hessen_altstadt_tower.glb (radius: 1500)
# ==============================================================================
def build_borken_hessen(s5_data, tg5):
    clear_scene()
    fr = LocalFrame(*ANCHORS["borken_hessen_altstadt_tower"], tg5)
    mats, M = build_w31_mats("BKN")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. STADTKIRCHE BORKEN (HESSEN) (B125 @ -8052.7, 23068.8 -- ref_borken_stadtkirche.jpg!)
    #    - Elevated red Buntsandstein churchyard retaining wall & stone steps!
    #    - Deep reddish-brown coursed Buntsandstein church & square central tower!
    #    - Arched white wooden portal, tall arched window, white/gold circular clocks, twin dark-louvered
    #      belfry openings, octagonal dark-slate pyramid spire + golden cross!
    # ------------------------------------------------------------------
    BCX, BCZ = -8052.7, 23068.8
    BY = tg5.height_at(BCX, BCZ)
    byw = math.radians(13.3)  # +U = ENE, +V = NNW matching B125!
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BCX, BCZ, BY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # Elevated Red Buntsandstein Churchyard Retaining Wall & Terrace (-4.5 -> +2.2 m, ref_borken_stadtkirche.jpg!)
    bbox(-14.0, 0.0, -4.5, 2.2, 16.0, 22.0, M["bunt_sand"], 3.0)
    bbox(-22.2, -5.5, -2.5, 2.1, 4.0, 4.5, M["wehr_stone"], 2.0)  # Stone entry steps!
    # Red Buntsandstein Hall Church Nave (+2.2 -> +15.8 m) + Steep Slate Roof
    bbox(+2.0, 0.0, -4.5, 14.8, 30.0, 17.6, M["bunt_sand"], 3.4)
    add_gable_roof(ab, bpt(+2.0, 0.0, 0.0), bu, bv, 30.8, 18.4, 14.8, 22.8, M["slate"], M["bunt_sand"], uv_s=3.4)
    # Square Red-Buntsandstein West Tower (-11.5, H = 37.5 m!) matching ref_borken_stadtkirche.jpg 1:1!
    tw_b = bpt(-11.5, 0.0, 0.0)
    bbox(-11.5, 0.0, -4.5, 26.8, 8.2, 8.2, M["bunt_sand"], 3.2)
    bbox(-15.70, 0.0, 2.2, 6.2, 0.34, 2.4, M["white"], 1.4)       # Arched white wooden entrance door!
    bbox(-15.70, 0.0, 8.2, 12.2, 0.30, 1.8, M["glass_lt"], 1.4)   # Tall arched gallery window!
    for fd_b, off_b in [(-bu, -bu * 4.18), (bu, bu * 4.18), (bv, bv * 4.18), (-bv, -bv * 4.18)]:
        add_w31_sign(ab, tw_b + off_b + Z_UP * 19.6, fd_b, 2.1, 2.1, "clock_white", M["atlas"], M["dark"], 0.12)
        rv_b = Z_UP.cross(fd_b).normalized()
        for lo in (-1.35, +1.35):
            p_lv = tw_b + off_b * 0.99 + rv_b * lo + Z_UP * 23.6
            add_uv_box(ab, p_lv, Vector((0.26, 1.25, 4.0)) if abs(fd_b.dot(bu)) > 0.5 else Vector((1.25, 0.26, 4.0)), byw, M["dark"], 1.2)
    # Octagonal Dark-Slate Pyramid Spire (+26.6 -> +37.8 m!) + Golden Cross!
    add_hip_roof(ab, tw_b, bu, bv, 9.2, 9.2, 26.6, 28.2, M["slate"], ridge_ratio=0.4, uv_s=2.8)
    ab.add_cyl(tw_b + Z_UP * 27.6, tw_b + Z_UP * 37.6, 3.3, 0.14, 8, M["slate"])
    ab.add_cyl(tw_b + Z_UP * 37.4, tw_b + Z_UP * 40.2, 0.10, 0.06, 6, M["gold"])
    add_uv_box(ab, tw_b + Z_UP * 39.2, Vector((0.12, 1.4, 0.14)), byw, M["gold"], 1.0)

    # ------------------------------------------------------------------
    # 2. HESSISCHES BRAUNKOHLE BERGBAUMUSEUM BORKEN (Am Amtsgericht 2-4 @ -8065, 23108!)
    #    - Historic Sandstone & Fachwerk Museum Building + MONUMENTAL 24 m Steel Mining Winding Headframe
    #      (Foerdergeruest) w/ A-frame inclined lattice legs & twin spoked winding sheave wheels!
    #    - Colorful Industrial Mining Steel Art Steles (ref_borken_bergbaumuseum.jpg!)
    # ------------------------------------------------------------------
    BMX, BMZ = -8065.0, 23108.0
    bm_b = fr.pt(BMX, BMZ, tg5.height_at(BMX, BMZ))
    add_uv_box(ab, bm_b + Z_UP * 4.0, Vector((26.0, 18.0, 15.0)), 0.0, M["stifts_sand"], 3.4)
    add_hip_roof(ab, bm_b, Vector((1, 0, 0)), Vector((0, 1, 0)), 26.8, 18.8, 11.5, 17.5, M["roof_red"], ridge_ratio=0.65, uv_s=3.4)
    add_w31_sign(ab, bm_b + Vector((0.0, +9.35, 6.2)), Vector((0.0, 1.0, 0.0)), 11.0, 2.4, "bergbaumuseum", M["atlas"], M["dark"], 0.14)
    add_w31_sign(ab, bm_b + Vector((0.0, -9.35, 6.2)), Vector((0.0, -1.0, 0.0)), 11.0, 2.4, "bergbaumuseum", M["atlas"], M["dark"], 0.14)
    # MONUMENTAL 24 m STEEL MINING WINDING HEADFRAME (Foerdergeruest @ -8042, 23104) w/ Twin Spoked Sheave Wheels!
    fg_b = fr.terrain_pt(-8042.0, 23104.0, 0.0)
    # 4 Main vertical shaft tower legs (0 -> 22 m) + 2 Diagonal backstay A-frame struts
    for sx in (-2.4, +2.4):
        for sy_f in (-2.4, +2.4):
            ab.add_cyl(fg_b + Vector((sx, sy_f, -2.0)), fg_b + Vector((sx * 0.72, sy_f * 0.72, 22.0)), 0.24, 0.20, 6, M["dark"])
        # Inclined backstay A-frame brace down to hoist house!
        ab.add_cyl(fg_b + Vector((sx * 0.72, -1.7, 19.5)), fg_b + Vector((sx * 1.1, -11.5, -1.5)), 0.28, 0.24, 6, M["dark"])
    # Horizontal cross-beams & X-bracing tiers
    for hz in (4.5, 9.5, 14.5, 19.5, 22.0):
        hw = 2.4 - (hz / 22.0) * 0.65
        add_uv_box(ab, fg_b + Z_UP * hz, Vector((hw * 2.1, hw * 2.1, 0.42)), 0.0, M["dark"], 2.0)
    # Twin Iconic Spoked Steel Winding Sheave Wheels (Seilscheiben, R = 2.6 m) at z = 20.6 m!
    for wy in (-1.2, +1.2):
        wc = fg_b + Vector((0.0, wy, 20.8))
        for si in range(12):
            a0 = 2.0 * math.pi * si / 12.0
            a1 = 2.0 * math.pi * (si + 1) / 12.0
            p0 = wc + Vector((2.6 * math.cos(a0), 0.0, 2.6 * math.sin(a0)))
            p1 = wc + Vector((2.6 * math.cos(a1), 0.0, 2.6 * math.sin(a1)))
            ab.add_cyl(p0, p1, 0.14, 0.14, 5, M["art_yellow"])
            if si % 2 == 0:
                ab.add_cyl(wc, p0, 0.08, 0.08, 4, M["galv"])
    # Colorful Steel Mining Art Steles along courtyard (ref_borken_bergbaumuseum.jpg!)
    for (sx_a, sz_a, amat) in [(-8086.0, 23082.0, M["art_red"]), (-8092.0, 23082.0, M["art_blue"]), (-8098.0, 23082.0, M["art_yellow"])]:
        ap = fr.terrain_pt(sx_a, sz_a, 0.0)
        add_uv_box(ab, ap + Z_UP * 1.65, Vector((1.4, 0.24, 3.3)), 0.2, amat, 1.2)

    # ------------------------------------------------------------------
    # 3. ALTES RATHAUS BORKEN (Marktplatz 3 @ -8126, 23042) + MARKTBRUNNEN + 10 FACHWERK HOUSES!
    # ------------------------------------------------------------------
    RHX, RHZ = -8126.0, 23042.0
    rh_yw = math.radians(-8.0)
    rh_v = Vector((-math.sin(rh_yw), math.cos(rh_yw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg5, RHX, RHZ, 24.5, 14.2, rh_yw, 10.8, 5.4, M, M["oak_red"], M["cream"], barn_door=True)
    rh_b = fr.pt(RHX, RHZ, tg5.height_at(RHX, RHZ))
    ab.add_cyl(rh_b + Z_UP * 15.2, rh_b + Z_UP * 19.2, 1.5, 1.35, 8, M["slate"])
    ab.add_cyl(rh_b + Z_UP * 19.2, rh_b + Z_UP * 22.6, 1.6, 0.12, 8, M["copper_tq"])
    add_w31_sign(ab, rh_b - rh_v * 7.45 + Z_UP * 7.6, -rh_v, 9.4, 2.3, "rathaus_borken", M["atlas"], M["oak_red"], 0.14)
    add_w31_sign(ab, rh_b + rh_v * 7.45 + Z_UP * 7.6, +rh_v, 9.4, 2.3, "rathaus_borken", M["atlas"], M["oak_red"], 0.14)
    add_stone_fountain(ab, fr.terrain_pt(-8116.0, 23064.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.3)

    hero_fw_bkn = [
        (-8150.0, 23052.0, 18.5, 11.0,  78.0, 9.2, 4.8, M["oak_dk"],  M["white"]),
        (-8152.0, 23078.0, 18.5, 11.0,  78.0, 9.4, 4.8, M["oak_red"], M["cream"]),
        (-8158.0, 23104.0, 18.5, 11.0,  78.0, 9.0, 4.6, M["oak_dk"],  M["ochre"]),
        (-8118.0, 23092.0, 19.5, 11.2,  -8.0, 9.4, 4.8, M["oak_red"], M["white"]),
        (-8118.0, 23114.0, 19.5, 11.2,  -8.0, 9.2, 4.8, M["oak_dk"],  M["cream"]),
        (-8084.0, 23044.0, 18.0, 10.8,  -8.0, 9.0, 4.6, M["oak_red"], M["ochre"]),
        (-8058.0, 23036.0, 18.5, 11.0,  -8.0, 9.2, 4.8, M["oak_dk"],  M["white"]),
        (-8012.0, 23078.0, 18.5, 11.0,  22.0, 9.4, 4.8, M["oak_red"], M["cream"]),
        (-8132.0, 23012.0, 19.5, 11.4, -10.0, 9.2, 4.8, M["oak_dk"],  M["white"]),
        (-8176.0, 23062.0, 19.0, 11.2,  76.0, 9.0, 4.6, M["oak_red"], M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bkn:
        add_3d_fachwerk_house(ab, fr, tg5, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s5_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-8265.0 <= bcx <= -7925.0 and 22895.0 <= bcz <= 23215.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (BCX, BCZ, 26.0), (BMX, BMZ, 26.0), (-8042.0, 23104.0, 18.0), (RHX, RHZ, 20.0), (-8116.0, 23064.0, 12.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.0 for (hx, hz, *_) in hero_fw_bkn):
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 85.0:
            continue
        add_lean_town_house(ab, fr, tg5, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BKN] Built 1:1 Stadtkirche Borken + Bergbaumuseum 24m Foerdergeruest + Rathaus + 10 Fachwerk + {built} blocks", flush=True)
    return export_w31_glb(ab, mats, "Borken_Hessen_Altstadt_Tower", "borken_hessen_altstadt_tower")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w31_data = json.load(open(os.path.join(SCRIPT_DIR, "wave31_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_volkmarsen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_kugelsburg.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_immenhausen_rt1.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_immenhausen_town.json"))
    tg5 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_borken.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("volkmarsen_kugelsburg_rt4",        lambda: build_volkmarsen(w31_data["volkmarsen"], tg1)),
        ("kugelsburg_castle_ruin",           lambda: build_kugelsburg_ruin(w31_data["kugelsburg"], tg2)),
        ("immenhausen_glasmuseum_rt1",       lambda: build_immenhausen_rt1(w31_data["immenhausen_rt1"], tg3)),
        ("immenhausen_stadtkirche_altstadt", lambda: build_immenhausen_town(w31_data["immenhausen_town"], tg4)),
        ("borken_hessen_altstadt_tower",     lambda: build_borken_hessen(w31_data["borken"], tg5)),
    ]

    print("\n=== BUILDING WAVE 31: VOLKMARSEN + KUGELSBURG + IMMENHAUSEN RT1/TOWN + BORKEN ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 31 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")
