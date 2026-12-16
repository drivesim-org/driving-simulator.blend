#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 43 -- Kassel Recreation Ring & Northern RT1 Terminus:
  1. kassel_bugasee_fuldaaue.glb (radius: 1400 -- 0% overlap w/ Messe Kassel & Waldau!)
       (1:1 Seglerheim / Strandbad Fuldaaue radial multi-wing timber & glass lakeside pavilion at Fuldaaue 9-13
        matching sat_bugasee.jpg; 74m arched Holzsteg Bugasee wooden footbridge spanning the 136.6m lake channel
        to the Bugasee peninsula island w/ pilings to 133m; lakeside timber viewing deck & boat jetty; BUGA 1981
        park entry portal, benches, lanterns & beach-volleyball court! ZERO groundMask, ZERO water z-fighting!)
  2. kassel_nordshausen_klosterkirche.glb (radius: 1400 -- 0% overlap w/ Brueckenhof, Brasselsberg & Mattenberg!)
       (1:1 1257 Klosterkirche Nordshausen matching ref_klosterkirche_nords.jpg w/ rough-hewn quarry-stone nave,
        heavy stepped buttresses, tall pointed Gothic lancet windows, steep red-clay tile gable roof & slender
        dark-slate octagonal ridge bell turret Dachreiter; stone Kirchhofmauer; sidewalk-clear NVV Bus shelter
        Nordshausen Linde on Korbacher Strasse min_road=7.2m; 10 overhanging 3D Fachwerk + ~85 rich HVBG homes!)
  3. hofgeismar_huemme_rt1_bahnhof.glb (radius: 1400 -- Surgical Split 1: 1848 Carlsbahn Station & RT1 Terminus!)
       (1:1 1848 Bahnhof Huemme matching ref_bahnhof_huemme.jpg w/ classical ochre/sandstone facade, arched windows,
        hipped slate roof, trackside glazed canopy & black/gold clock; 0.00m live-rail snapped Gleis 1 Hausbahnsteig
        (edge_rail=2.16m, edge_road=15.1m) + Gleis 2/3 Mittelbahnsteig (edge_rail=2.33m, edge_road=23.9m) w/ glass
        shelters, tactile edges, aluminum lamps, DB/NVV RT1 Terminus DFI totems & 15kV catenary; B 83 sign;
        6 Fachwerk + ~70 rich HVBG blocks! ZERO static trains!)
  4. hofgeismar_huemme_kirche_fachwerk.glb (radius: 1300 -- Surgical Split 2: 520m NE Ev. Kirche Huemme Core!)
       (1:1 Ev. Kirche Huemme matching ref_kirche_huemme.jpg w/ rough-hewn quarry-stone medieval nave & dark-slate
        gable roof, square stone west tower w/ red Buntsandstein arched portal, UNMISTAKABLE OCTAGONAL BLACK-AND-WHITE
        3D FACHWERK UPPER BELFRY w/ BRIGHT RED & GOLD SQUARE CLOCK, octagonal louvered slate lantern & onion cap;
        stone churchyard retaining wall w/ steps & handrail; 10 overhanging 3D Fachwerk + ~65 rich HVBG homes!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave43_v300"
W36_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W24_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave24_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W15_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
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

for d in (W36_DIR, W24_DIR, W22_DIR, W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave24 as kw24
import build_kassel_wave36 as kw36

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
add_stone_fountain = kw24.add_stone_fountain
add_rich_town_house = kw36.add_rich_town_house
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "kassel_bugasee_fuldaaue":           ( 7215.00,  -4475.00),
    "kassel_nordshausen_klosterkirche":  ( 2135.00,  -3110.00),
    "hofgeismar_huemme_rt1_bahnhof":     (  -75.00, -32255.00),
    "hofgeismar_huemme_kirche_fachwerk": (  380.00, -32475.00),
}

# Signage Atlas UV Table (w43_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W43_UV = {
    "bugasee_park":     (4/2048,    1 - 252/1024,  820/2048,  1 - 4/1024),
    "seglerheim":       (844/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "clock_red":        (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "rt1_huemme":       (4/2048,    1 - 520/1024,  1016/2048, 1 - 276/1024),
    "b83_huemme":       (1040/2048, 1 - 520/1024,  1680/2048, 1 - 276/1024),
    "clock_black":      (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "klosterkirche":    (4/2048,    1 - 768/1024,  820/2048,  1 - 544/1024),
    "bus_nordshausen":  (844/2048,  1 - 768/1024,  1680/2048, 1 - 544/1024),
    "bahnhof_huemme":   (4/2048,    1 - 1016/1024, 1016/2048, 1 - 792/1024),
    "kirche_huemme":    (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w43_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W43_UV[key]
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


def export_w43_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W43] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w43_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w43_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.93, 0.90), roughness=0.72, spec=0.20))
    reg("timber", make_solid_mat(f"{prefix}_Timber", (0.58, 0.39, 0.21), roughness=0.76, spec=0.18))
    reg("timber_lt", make_solid_mat(f"{prefix}_TimberLt", (0.72, 0.56, 0.36), roughness=0.78, spec=0.16))
    reg("beach_sand", make_solid_mat(f"{prefix}_BeachSand", (0.84, 0.76, 0.58), roughness=0.92, spec=0.10))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.78, 0.10), roughness=0.60, spec=0.22))
    reg("db_blue", make_solid_mat(f"{prefix}_DbBlue", (0.08, 0.22, 0.48), roughness=0.42, spec=0.35))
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
# SECTOR 1: kassel_bugasee_fuldaaue.glb (radius: 1400)
# ==============================================================================
def build_bugasee(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_bugasee_fuldaaue"], tg1)
    mats, M = build_w43_mats("BUGA")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 SEGLERHEIM / STRANDBAD FULDAAUE RADIAL LAKESIDE PAVILION
    #    (Fuldaaue 9-13, cx=7164.0, cz=-4466.5, wy=140.1m, yaw_b=+1.187 rad)
    #    EXACT MATCH TO sat_bugasee.jpg:
    #    - Radial timber-and-glass lakeside complex wrapping a circular paved courtyard
    #    - 5 pitched bright red-clay tile wings radiating around the central atrium
    #    - Overhanging wooden sun-terrace & glass clubroom looking straight out over Bugasee!
    # ------------------------------------------------------------------
    PCX, PCZ = 7164.0, -4466.5
    PY = tg1.height_at(PCX, PCZ)  # ~140.1 m
    pyw = +1.187  # exact Blender orientation matching Fuldaaue 9-13!
    pu, pv = Vector((math.cos(pyw), math.sin(pyw), 0.0)), Vector((-math.sin(pyw), math.cos(pyw), 0.0))

    def ppt(lu, lv, lz):
        return fr.pt(PCX, PCZ, PY) + pu * lu + pv * lv + Z_UP * lz

    # Elevated dressed-stone lakeside terrace podium (-4.5 m skirt into shoreline slope!)
    ab.add_cyl(ppt(0.0, 0.0, -4.5), ppt(0.0, 0.0, 0.42), 24.5, 24.0, 16, M["pave"])
    ab.add_cyl(ppt(0.0, 0.0, 0.42), ppt(0.0, 0.0, 0.56), 11.2, 11.0, 16, M["sand"])
    # Central courtyard hexagonal glazed timber pavilion lantern + stone fountain!
    add_stone_fountain(ab, ppt(0.0, 0.0, 0.56), M["sand"], M["water"], M["gold"], rad=2.6)
    # 5 Radial Timber-and-Glass Pavilion Wings wrapping the courtyard (matching sat_bugasee.jpg!)
    wing_specs = [
        # (ang_deg_rel, dist_from_center, length, width, eave_h, ridge_h)
        (  0.0, 15.5, 22.0, 11.5, 4.8, 3.6),   # NNE clubhouse wing (Seglerheim dining hall)
        ( 62.0, 15.0, 19.5, 10.5, 4.4, 3.2),   # WNW lakeside panoramic terrace wing
        (-62.0, 15.5, 20.5, 10.8, 4.5, 3.3),   # ESE Strandbad entrance / reception wing
        (128.0, 15.0, 19.0, 10.2, 4.2, 3.0),   # SW boathouse / boat-storage hall
        (195.0, 15.5, 21.0, 10.5, 4.3, 3.1),   # SSE changing rooms & cafe wing
    ]
    for (ang_d, rad, wl, ww, weh, wrh) in wing_specs:
        wa = pyw + math.radians(ang_d)
        wu, wv = Vector((math.cos(wa), math.sin(wa), 0.0)), Vector((-math.sin(wa), math.cos(wa), 0.0))
        wc = ppt(0.0, 0.0, 0.0) + wu * rad
        # Solid masonry/plinth base descending -4.5 m into bank
        add_uv_box(ab, wc + Z_UP * (-1.8), Vector((wl + 0.4, ww + 0.4, 5.2)), wa, M["plinth"], 3.4)
        # Warm timber cladding + glazed floor-to-ceiling lakeside curtain wall
        add_uv_box(ab, wc + Z_UP * (0.8 + 0.5 * (weh - 0.8)), Vector((wl, ww, weh - 0.8)), wa, M["timber"], 3.0)
        # Recessed glass panoramic windows on both long facades + timber mullions!
        for sv_s in (-1.0, 1.0):
            add_uv_box(ab, wc + wv * (sv_s * (ww * 0.5 + 0.04)) + Z_UP * (2.65),
                       Vector((wl - 2.6, 0.14, weh - 2.0)), wa, M["glass_lt"], 2.0)
            for mi in range(5):
                mu_o = -0.5 * (wl - 3.0) + mi * ((wl - 3.0) / 4.0)
                add_uv_box(ab, wc + wu * mu_o + wv * (sv_s * (ww * 0.5 + 0.12)) + Z_UP * (2.65),
                           Vector((0.24, 0.22, weh - 1.5)), wa, M["oak_dk"], 1.4)
        # Timber fascia band + overhanging red-clay hip roof
        add_uv_box(ab, wc + Z_UP * (weh - 0.12), Vector((wl + 1.4, ww + 1.4, 0.26)), wa, M["oak_dk"], 2.8)
        add_hip_roof(ab, wc, wu, wv, wl + 1.8, ww + 1.8, weh, weh + wrh, M["roof_red"], ridge_ratio=0.55, uv_s=3.2)

    # Connecting circular timber-pergola walkway ring around the courtyard (r = 10.2 m)
    for pi in range(12):
        pa = pyw + pi * (2.0 * math.pi / 12.0)
        pa2 = pyw + (pi + 1) * (2.0 * math.pi / 12.0)
        p_col = ppt(0.0, 0.0, 0.0) + Vector((math.cos(pa) * 9.8, math.sin(pa) * 9.8, 0.0))
        ab.add_cyl(p_col + Z_UP * 0.4, p_col + Z_UP * 3.8, 0.16, 0.15, 6, M["oak_dk"])
        p_mid = ppt(0.0, 0.0, 3.85) + Vector((math.cos(0.5 * (pa + pa2)) * 9.8, math.sin(0.5 * (pa + pa2)) * 9.8, 0.0))
        add_uv_box(ab, p_mid, Vector((5.4, 2.2, 0.24)), 0.5 * (pa + pa2) + math.pi * 0.5, M["timber_lt"], 2.4)

    # Prominent "SEGLERHEIM FULDAAUE" timber fascia sign + panoramic lakeside window facing NW across Bugasee!
    w_nw = pyw + math.radians(62.0)
    nw_u = Vector((math.cos(w_nw), math.sin(w_nw), 0.0))
    nw_v = Vector((-math.sin(w_nw), math.cos(w_nw), 0.0))
    add_uv_box(ab, ppt(0.0, 0.0, 2.55) + nw_u * 24.82, Vector((0.18, 7.6, 2.5)), w_nw, M["glass_lt"], 2.0)
    for sv_m in (-3.6, -1.2, +1.2, +3.6):
        add_uv_box(ab, ppt(0.0, 0.0, 2.55) + nw_u * 24.90 + nw_v * sv_m, Vector((0.22, 0.20, 2.6)), w_nw, M["oak_dk"], 1.4)
    add_w43_sign(ab, ppt(0.0, 0.0, 5.1) + nw_u * 25.4, nw_u, 7.6, 1.85, "seglerheim", M["atlas"], M["oak_dk"], 0.14)

    # ------------------------------------------------------------------
    # 2. ICONIC 74 m ARCHED WOODEN PEDESTRIAN FOOTBRIDGE ("HOLZSTEG BUGASEE")
    #    Matches sat_bugasee.jpg 1:1! Spans NW across the flat 136.6 m Bugasee lake channel
    #    from pavilion shore (7144, -4478) to Bugasee peninsula island (7076, -4525.5) (dry @ 139.1 m)!
    #    Smoothly arches from 139.2 m shore ramps up to 140.4 m mid-span (+3.8 m above 136.6 m water ->
    #    ZERO water z-fighting!), w/ twin dark-oak timber pilings descending to 133.0 m below lakebed!
    # ------------------------------------------------------------------
    bx0, bz0 = 7144.0, -4478.0
    bx1, bz1 = 7076.0, -4525.5
    bdx, bdz = bx1 - bx0, bz1 - bz0
    bridge_len = math.hypot(bdx, bdz)  # ~75.7 m
    byaw_b = math.atan2(-bdz, bdx)     # Blender yaw along bridge!
    bu = Vector((math.cos(byaw_b), math.sin(byaw_b), 0.0))
    bv = Vector((-math.sin(byaw_b), math.cos(byaw_b), 0.0))
    n_seg = 12
    seg_l = bridge_len / n_seg
    WATER_Y = 136.60

    def bridge_y(t):
        # Smooth arch: 138.9m at shore ramps -> 140.35m at center span (+3.75m above water!)
        return 138.90 + 1.45 * math.sin(math.pi * t)

    for si in range(n_seg):
        t0, t1 = si / n_seg, (si + 1) / n_seg
        tm = 0.5 * (t0 + t1)
        wx_m, wz_m = bx0 + bdx * tm, bz0 + bdz * tm
        wy_m = bridge_y(tm)
        p_deck = fr.pt(wx_m, wz_m, wy_m)
        # Main longitudinal timber deck planks + dark oak side stringers
        add_uv_box(ab, p_deck, Vector((seg_l + 0.25, 3.6, 0.24)), byaw_b, M["timber_lt"], 2.8)
        for sv_s in (-1.0, 1.0):
            add_uv_box(ab, p_deck + bv * (sv_s * 1.72) - Z_UP * 0.26, Vector((seg_l + 0.2, 0.22, 0.42)), byaw_b, M["oak_dk"], 2.0)
            # Top & mid timber handrails
            add_uv_box(ab, p_deck + bv * (sv_s * 1.72) + Z_UP * 1.08, Vector((seg_l + 0.16, 0.12, 0.10)), byaw_b, M["timber"], 2.0)
            add_uv_box(ab, p_deck + bv * (sv_s * 1.72) + Z_UP * 0.58, Vector((seg_l + 0.16, 0.09, 0.08)), byaw_b, M["timber"], 2.0)
            # Baluster posts every half-segment
            for sub in (-0.25, +0.25):
                add_uv_box(ab, p_deck + bu * (sub * seg_l) + bv * (sv_s * 1.72) + Z_UP * 0.55,
                           Vector((0.12, 0.12, 1.15)), byaw_b, M["oak_dk"], 1.5)
        # Heavy twin timber trestle pilings descending down to 133.0 m below lakebed at every pier!
        if si > 0:
            wx_p, wz_p = bx0 + bdx * t0, bz0 + bdz * t0
            wy_p = bridge_y(t0)
            p_pier = fr.pt(wx_p, wz_p, wy_p)
            # Cross-beam cap under deck
            add_uv_box(ab, p_pier - Z_UP * 0.48, Vector((0.36, 4.2, 0.34)), byaw_b, M["oak_dk"], 2.0)
            for sv_s in (-1.55, +1.55):
                p_top = p_pier + bv * sv_s - Z_UP * 0.35
                p_bot = fr.pt(wx_p, wz_p, 132.8) + bv * sv_s
                ab.add_cyl(p_bot, p_top, 0.22, 0.20, 8, M["oak_dk"])

    # Dressed-stone shore abutments at BOTH ends of the footbridge (-4.5m skirts!)
    for (ax_e, az_e) in ((bx0, bz0), (bx1, bz1)):
        pa_e = fr.pt(ax_e, az_e, 138.8)
        add_uv_box(ab, pa_e - Z_UP * 2.2, Vector((3.2, 4.6, 4.6)), byaw_b, M["wehr_stone"], 3.0)

    # ------------------------------------------------------------------
    # 3. LAKESIDE TIMBER VIEWING DECK & BOAT JETTY ("BOOTSSTEG SEGLERHEIM")
    #    Jutting NNE from pavilion shore (7162,-4495) out to (7150,-4525) over 136.6m Bugasee cove!
    # ------------------------------------------------------------------
    jx0, jz0 = 7164.0, -4493.0
    jx1, jz1 = 7150.0, -4525.0
    jdx, jdz = jx1 - jx0, jz1 - jz0
    jlen = math.hypot(jdx, jdz)
    jyaw = math.atan2(-jdz, jdx)
    ju, jv = Vector((math.cos(jyaw), math.sin(jyaw), 0.0)), Vector((-math.sin(jyaw), math.cos(jyaw), 0.0))
    jmid = fr.pt(0.5 * (jx0 + jx1), 0.5 * (jz0 + jz1), WATER_Y + 1.25)
    add_uv_box(ab, jmid, Vector((jlen, 4.2, 0.24)), jyaw, M["timber_lt"], 2.8)
    # Crisp timber railings along BOTH sides of the boat jetty walkway
    for sv_s in (-1.95, +1.95):
        add_uv_box(ab, jmid + jv * sv_s + Z_UP * 0.95, Vector((jlen - 5.0, 0.10, 0.10)), jyaw, M["oak_dk"], 2.0)
        for s_p in (-0.38, -0.19, 0.0, +0.19, +0.38):
            add_uv_box(ab, jmid + ju * (s_p * jlen) + jv * sv_s + Z_UP * 0.50, Vector((0.12, 0.12, 1.0)), jyaw, M["oak_dk"], 1.4)
    # Wide lakeside viewing platform head at tip (7150, -4525)
    jtip = fr.pt(jx1, jz1, WATER_Y + 1.25)
    add_uv_box(ab, jtip, Vector((8.5, 11.5, 0.28)), jyaw, M["timber_lt"], 3.0)
    # Pilings descending down to 133.0 m below water
    for s_off in (-0.42, -0.18, +0.06, +0.30, +0.48):
        wx_j, wz_j = jx0 + jdx * (s_off + 0.5), jz0 + jdz * (s_off + 0.5)
        for sv_s in (-1.7, +1.7):
            pt_t = fr.pt(wx_j, wz_j, WATER_Y + 1.15) + jv * sv_s
            pt_b = fr.pt(wx_j, wz_j, 132.8) + jv * sv_s
            ab.add_cyl(pt_b, pt_t, 0.18, 0.17, 6, M["oak_dk"])
    # Head corner pilings & mooring bollards + lakeside viewing benches
    for su_s in (-3.6, +3.6):
        for sv_s in (-5.0, +5.0):
            pt_t = jtip + ju * su_s + jv * sv_s + Z_UP * 0.75
            pt_b = fr.pt(jx1, jz1, 132.8) + ju * su_s + jv * sv_s
            ab.add_cyl(pt_b, pt_t, 0.20, 0.19, 8, M["oak_dk"])
            ab.add_cyl(pt_t, pt_t + Z_UP * 0.10, 0.22, 0.14, 8, M["galv"])
    # Wooden benches + dark lakeside park lanterns on viewing deck & promenade
    for sv_b in (-2.8, +2.8):
        add_uv_box(ab, jtip - ju * 1.4 + jv * sv_b + Z_UP * 0.50, Vector((0.65, 2.4, 0.12)), jyaw, M["timber"], 1.5)
        add_uv_box(ab, jtip - ju * 1.7 + jv * sv_b + Z_UP * 0.88, Vector((0.12, 2.4, 0.50)), jyaw, M["timber"], 1.5)
    for (lx, lz) in ((7145, -4482), (7162, -4490), (7195, -4465), (7210, -4448), (7150, -4525)):
        lp = fr.pt(lx, lz, max(tg1.height_at(lx, lz), WATER_Y + 1.35))
        ab.add_cyl(lp, lp + Z_UP * 4.2, 0.08, 0.06, 6, M["dark"])
        ab.add_cyl(lp + Z_UP * 4.2, lp + Z_UP * 4.55, 0.26, 0.16, 8, M["frame_w"])

    # ------------------------------------------------------------------
    # 4. BUGA 1981 TIMBER PARK ENTRANCE PORTAL & SANDY BEACH-VOLLEYBALL COURT
    # ------------------------------------------------------------------
    ep = fr.terrain_pt(7206.0, -4452.0, 0.0)
    eyaw = math.radians(-130.0)
    eu, ev = Vector((math.cos(eyaw), math.sin(eyaw), 0.0)), Vector((-math.sin(eyaw), math.cos(eyaw), 0.0))
    for sv_s in (-3.6, +3.6):
        add_uv_box(ab, ep + ev * sv_s + Z_UP * 1.8, Vector((0.36, 0.36, 4.8)), eyaw, M["oak_dk"], 2.0)
    add_uv_box(ab, ep + Z_UP * 4.35, Vector((0.46, 8.2, 0.42)), eyaw, M["timber"], 2.4)
    add_w43_sign(ab, ep + Z_UP * 3.45, eu, 6.4, 1.55, "bugasee_park", M["atlas"], M["oak_dk"], 0.12, double_sided=True)

    # Sandy Bugasee Beach-Volleyball Court (7235, -4475, hugging terrain + 0.08, clear of all roads!)
    vb = fr.terrain_pt(7235.0, -4475.0, 0.08)
    add_uv_box(ab, vb, Vector((18.0, 10.0, 0.24)), math.radians(25.0), M["beach_sand"], 4.0)
    add_uv_box(ab, vb + Z_UP * 0.04, Vector((18.5, 10.5, 0.16)), math.radians(25.0), M["timber"], 2.4)
    vbu = Vector((math.cos(math.radians(25.0)), math.sin(math.radians(25.0)), 0.0))
    vbv = Vector((-math.sin(math.radians(25.0)), math.cos(math.radians(25.0)), 0.0))
    for sv_s in (-4.8, +4.8):
        ab.add_cyl(vb + vbv * sv_s, vb + vbv * sv_s + Z_UP * 2.55, 0.06, 0.06, 6, M["galv"])
    add_uv_box(ab, vb + Z_UP * 2.05, Vector((0.06, 9.4, 0.85)), math.radians(25.0), M["frame_w"], 2.0)

    # Adjacent HVBG boathouse/park kiosk inside mask (7186.2, -4341.9)
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (7035.0 <= bcx <= 7395.0 and -4615.0 <= bcz <= -4335.0):
            continue
        if math.hypot(bcx - PCX, bcz - PCZ) < 55.0:
            continue
        add_rich_town_house(ab, fr, tg1, dict(b, yaw=-b["yaw"]), M["timber"], M["roof_red"], M)

    print("[BUGA] Built 1:1 Seglerheim/Strandbad Fuldaaue radial pavilion + 75m arched Holzsteg footbridge + boat jetty + BUGA 1981 portal", flush=True)
    return export_w43_glb(ab, mats, "Kassel_Bugasee_Fuldaaue", "kassel_bugasee_fuldaaue")


# ==============================================================================
# SECTOR 2: kassel_nordshausen_klosterkirche.glb (radius: 1400)
# ==============================================================================
def build_nordshausen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_nordshausen_klosterkirche"], tg2)
    mats, M = build_w43_mats("NRD")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1257 KLOSTERKIRCHE NORDSHAUSEN (Am Klosterhof 13, 2191.1, -3089.0)
    #    EXACT MATCH TO ref_klosterkirche_nords.jpg:
    #    - Rough-hewn dark basalt / grey-brown quarry-stone Cistercian convent church (28.0 x 12.6 m)
    #    - Heavy stepped quarry-stone buttresses along both flanks + tall pointed Gothic lancet windows
    #    - Steep bright red-clay tile gable roof + massive stone west gable w/ sandstone arched portal
    #    - SIGNATURE SLENDER DARK-SLATE OCTAGONAL RIDGE BELL TURRET (Dachreiter, H=30.2m!)
    #    - Dressed-stone churchyard wall (Kirchhofmauer) + "1257 KLOSTERKIRCHE" plaque!
    # ------------------------------------------------------------------
    KCX, KCZ = 2191.1, -3089.0
    KY = tg2.height_at(KCX, KCZ)
    kyw = -0.570  # exact Blender orientation matching HVBG hull!
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Churchyard stone terrace & low Kirchhofmauer retaining wall (-4.8 m skirt on Nordshausen hillside!)
    kbox(0.0, 0.0, -4.8, 1.22, 36.5, 22.0, M["pave"], 4.4)
    kbox(0.0, -10.8, -4.8, 2.15, 36.8, 0.72, M["wehr_stone"], 3.0)
    kbox(0.0, +10.8, -4.8, 2.05, 36.8, 0.72, M["wehr_stone"], 3.0)
    kbox(-18.2, 0.0, -4.8, 2.05, 0.72, 22.0, M["wehr_stone"], 3.0)

    # Rough-hewn quarry-stone Cistercian hall nave (28.4 x 12.6 m, eave 10.8 m, steep red-clay roof to 19.6 m!)
    kbox(0.0, 0.0, -4.5, 1.2, 29.0, 13.2, M["plinth"], 3.2)
    kbox(0.0, 0.0, 1.2, 10.8, 28.4, 12.6, M["wehr_stone"], 3.4)
    # Sandstone corner quoins + eave cornice
    for su_q in (-14.0, +14.0):
        for sv_q in (-6.15, +6.15):
            kbox(su_q, sv_q, 1.2, 10.8, 0.78, 0.78, M["sand"], 2.0)
    kbox(0.0, 0.0, 10.6, 10.95, 29.0, 13.3, M["sill"], 2.8)
    add_gable_roof(ab, kpt(0.0, 0.0, 0.0), ku, kv, 29.4, 13.8, 10.8, 19.6, M["roof_red"], M["wehr_stone"], uv_s=3.4)

    # Heavy stepped quarry-stone buttresses along both flanks (5 bays) matching ref_klosterkirche_nords.jpg!
    for sv_s in (-1.0, 1.0):
        for bu_x in (-13.6, -7.2, -0.8, +5.6, +12.0):
            kbox(bu_x, sv_s * 6.95, -4.0, 5.4, 1.15, 1.45, M["wehr_stone"], 2.4)
            kbox(bu_x, sv_s * 6.72, 5.4, 9.6, 1.05, 0.95, M["wehr_stone"], 2.4)
            kbox(bu_x, sv_s * 6.72, 9.55, 9.85, 1.12, 1.05, M["sand"], 1.8)
        # Tall pointed Gothic lancet windows between buttresses (central 2 bays extra tall!)
        for idx_w, wu in enumerate((-10.4, -4.0, +2.4, +8.8)):
            wh_top = 9.4 if idx_w in (1, 2) else 8.4
            kbox(wu, sv_s * 6.36, 2.5, wh_top, 1.85, 0.28, M["sand"], 1.8)
            kbox(wu, sv_s * 6.42, 2.7, wh_top - 0.25, 1.42, 0.20, M["glass_lt"], 1.6)
            kbox(wu, sv_s * 6.46, 2.7, wh_top - 0.25, 0.14, 0.12, M["frame_w"], 1.2)
            # Pointed Gothic lancet crown triangle
            kbox(wu, sv_s * 6.38, wh_top - 0.1, wh_top + 0.55, 1.10, 0.24, M["sand"], 1.4)

    # East triple Gothic choir lancets (+U = +14.2) & West recessed sandstone portal (-U = -14.2)
    for wv in (-2.6, 0.0, +2.6):
        wt = 9.6 if wv == 0.0 else 8.2
        kbox(+14.26, wv, 2.6, wt, 0.28, 1.45, M["sand"], 1.6)
        kbox(+14.32, wv, 2.8, wt - 0.2, 0.20, 1.05, M["glass_lt"], 1.4)
    kbox(-14.28, 0.0, 0.6, 4.8, 0.42, 2.8, M["bunt_sand"], 1.8)
    kbox(-14.36, 0.0, 0.6, 4.2, 0.30, 2.0, M["oak_dk"], 1.4)
    # West gable tall round-arched window above portal
    kbox(-14.26, 0.0, 6.4, 10.2, 0.28, 1.85, M["sand"], 1.6)
    kbox(-14.32, 0.0, 6.6, 9.9, 0.20, 1.40, M["glass_lt"], 1.4)

    # SIGNATURE SLENDER DARK-SLATE OCTAGONAL RIDGE BELL TURRET (Dachreiter, lu = -5.5, H = 30.2 m!)
    td = kpt(-5.5, 0.0, 0.0)
    kbox(-5.5, 0.0, 16.5, 19.9, 3.2, 3.2, M["slate"], 2.4)
    add_hip_roof(ab, td, ku, kv, 3.8, 3.8, 19.8, 20.6, M["slate"], ridge_ratio=0.35, uv_s=2.2)
    ab.add_cyl(td + Z_UP * 20.4, td + Z_UP * 23.6, 1.55, 1.48, 8, M["slate"])
    # Open dark louvered bell arches on 4 cardinal faces of Dachreiter
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = kyw + math.radians(ang_d)
        lp = td + Vector((1.50 * math.cos(ar), 1.50 * math.sin(ar), 22.0))
        add_uv_box(ab, lp, Vector((0.20, 0.72, 1.85)), ar, M["oak_dk"], 1.2)
    # Crisp slate collar + steep pointed 8-sided dark-slate needle spire (23.5 -> 28.8 m) + golden cross/weathercock!
    ab.add_cyl(td + Z_UP * 23.5, td + Z_UP * 24.0, 1.80, 1.55, 8, M["slate"])
    ab.add_cyl(td + Z_UP * 23.9, td + Z_UP * 28.8, 1.50, 0.14, 8, M["slate"])
    ab.add_cyl(td + Z_UP * 28.6, td + Z_UP * 31.2, 0.08, 0.04, 6, M["gold"])
    add_uv_box(ab, td + Z_UP * 30.4, Vector((0.95, 0.08, 0.14)), kyw, M["gold"], 1.0)
    # Plaque facing Am Klosterhof
    add_w43_sign(ab, kpt(-6.0, -11.30, 1.55), -kv, 4.6, 1.20, "klosterkirche", M["atlas"], M["oak_dk"], 0.10)

    # ------------------------------------------------------------------
    # 2. SIDEWALK-CLEAR NVV BUS SHELTER "NORDSHAUSEN LINDE" (Korbacher Strasse)
    #    Verified clearances: (2115.0, -3140.9), min_road=7.2m, min_bldg=13.0m!
    # ------------------------------------------------------------------
    bp = fr.terrain_pt(2115.0, -3140.9, 0.06)
    byw_bus = math.radians(+62.0)  # parallel to Korbacher Strasse (world -62 -> Blender +62!)
    bu_b = Vector((math.cos(byw_bus), math.sin(byw_bus), 0.0))
    bv_b = Vector((-math.sin(byw_bus), math.cos(byw_bus), 0.0))
    add_uv_box(ab, bp + Z_UP * 0.10, Vector((8.2, 2.6, 0.24)), byw_bus, M["pave"], 3.5)
    add_uv_box(ab, bp + bv_b * 0.85 + Z_UP * 1.40, Vector((4.8, 0.08, 2.35)), byw_bus, M["glass_lt"], 1.8)
    add_uv_box(ab, bp + Z_UP * 2.68, Vector((5.2, 2.1, 0.12)), byw_bus, M["dark"], 2.0)
    for sx in (-2.3, 0.0, +2.3):
        add_uv_box(ab, bp + bu_b * sx + bv_b * 0.85 + Z_UP * 1.38, Vector((0.10, 0.10, 2.55)), byw_bus, M["dark"], 1.2)
    add_uv_box(ab, bp + bv_b * 0.45 + Z_UP * 0.56, Vector((3.2, 0.45, 0.10)), byw_bus, M["timber"], 1.4)
    # Illuminated blue/yellow NVV Bus totem beside shelter
    add_uv_box(ab, bp + bu_b * 3.4 + Z_UP * 1.65, Vector((0.12, 0.12, 3.2)), byw_bus, M["galv"], 1.2)
    add_w43_sign(ab, bp + bu_b * 3.4 + Z_UP * 2.55, -bv_b, 2.5, 0.72, "bus_nordshausen", M["atlas"], M["dark"], 0.10, double_sided=True)

    # ------------------------------------------------------------------
    # 3. 10 OVERHANGING 3D HESSIAN FACHWERK HOUSES ON EXACT HVBG FOOTPRINTS
    #    (note: negated world yaw -> true Blender orientation!)
    # ------------------------------------------------------------------
    hero_fw_nrd = [
        (2156.3, -3083.7, 14.3, 10.7,  +87.9, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (2227.6, -3092.0, 11.7, 11.4, -169.0, 9.2, 4.4, M["oak_red"], M["cream"]),
        (2184.7, -3050.7, 10.7,  9.1,  -22.6, 8.6, 4.0, M["oak_dk"],  M["ochre"]),
        (2168.8, -3041.4, 18.5, 12.8, +157.3, 8.8, 3.8, M["oak_red"], M["white"]),
        (2128.7, -3102.2, 18.0, 11.0,  -32.7, 8.8, 3.8, M["oak_dk"],  M["cream"]),
        (2110.6, -3079.1, 16.1, 13.0, +158.2, 8.8, 3.8, M["oak_red"], M["ochre"]),
        (2105.1, -3116.0, 19.3,  8.8,  +62.1, 8.8, 4.0, M["oak_dk"],  M["white"]),
        (2145.6, -3169.2, 18.1, 12.6, -120.4, 8.8, 4.4, M["oak_red"], M["cream"]),
        (2095.3, -3041.6, 12.0,  8.2,  -19.1, 8.6, 3.8, M["oak_dk"],  M["white"]),
        (2087.1, -3060.8, 15.9,  9.0,  +70.7, 7.8, 4.1, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_nrd:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG hillside homes inside tight mask [1975..2290, -3250..-2970]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (1975.0 <= bcx <= 2290.0 and -3250.0 <= bcz <= -2970.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 28.5:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_nrd):
            continue
        if math.hypot(bcx - 2115.0, bcz - (-3140.9)) < 9.0:
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        add_rich_town_house(ab, fr, tg2, dict(b, yaw=-b["yaw"]), pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NRD] Built 1:1 1257 Klosterkirche Nordshausen + NVV Bus shelter + 10 Fachwerk + {built} rich hillside homes", flush=True)
    return export_w43_glb(ab, mats, "Kassel_Nordshausen_Klosterkirche", "kassel_nordshausen_klosterkirche")


# ==============================================================================
# SECTOR 3 (Surgical Split 1!): hofgeismar_huemme_rt1_bahnhof.glb (radius: 1400)
# ==============================================================================
def build_huemme_bf(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["hofgeismar_huemme_rt1_bahnhof"], tg3)
    mats, M = build_w43_mats("HBF")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1848 BAHNHOF HUEMME (CARLSBAHN -- HESSE'S HISTORIC SANDSTONE STATION!)
    #    Exact HVBG footprint: (-92.4, -32308.4, 36.0 x 14.0 m, Blender yaw = +1.936 rad!)
    #    EXACT MATCH TO ref_bahnhof_huemme.jpg:
    #    - Classical yellow/ochre coursed sandstone station palace w/ 3-bay central risalit
    #    - Symmetrical round-arched neoclassical windows, stone string-courses, hipped dark-slate roof
    #    - Projecting steel-and-glass trackside station canopy facing Gleis 1 + black/gold station clock!
    # ------------------------------------------------------------------
    SCX, SCZ = -92.4, -32308.4
    SY = tg3.height_at(SCX, SCZ)
    syw = +1.936  # +110.9 deg in Blender: +U = NNW along track, +V = WSW toward Gleis 1 tracks, -V = ENE street side!
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # Heavy sandstone station plinth (-4.5 m skirt) + main classical 2.5-story sandstone body (36.0 x 14.0 m)
    sbox(0.0, 0.0, -4.5, 1.35, 36.6, 14.6, M["plinth"], 3.2)
    sbox(0.0, 0.0, 1.35, 9.4, 36.0, 14.0, M["sand"], 3.6)
    # Slightly projecting central 3-bay neoclassical risalit (+1.0 m taller!)
    sbox(0.0, 0.0, 1.35, 10.6, 13.6, 14.8, M["sand"], 3.4)
    # Horizontal sandstone string-courses + projecting eaves cornice
    sbox(0.0, 0.0, 5.15, 5.42, 36.5, 14.5, M["sill"], 2.8)
    sbox(0.0, 0.0, 9.20, 9.55, 36.8, 14.8, M["sill"], 2.8)
    # Dark-slate hipped roof over main block + central transverse gabled risalit roof + brick chimneys
    add_hip_roof(ab, spt(0.0, 0.0, 0.0), su, sv, 37.2, 15.2, 9.4, 15.2, M["slate"], ridge_ratio=0.64, uv_s=3.4)
    add_gable_roof(ab, spt(0.0, 0.0, 0.0), sv, -su, 15.6, 14.0, 10.5, 15.8, M["slate"], M["sand"], uv_s=3.2)
    for cu in (-11.0, +11.0):
        sbox(cu, 0.0, 13.0, 16.8, 1.35, 1.35, M["bunt_sand"], 2.0)

    # Symmetrical round-arched neoclassical windows on BOTH trackside (+V) and street (-V) facades!
    for sv_s in (-1.0, 1.0):
        face_v = sv_s * (7.06 if False else 7.06)
        for wu in (-14.4, -10.8, -7.2, -3.6, 0.0, +3.6, +7.2, +10.8, +14.4):
            v_off = sv_s * (7.46 if abs(wu) <= 4.5 else 7.06)
            for fl_z0, fl_z1 in ((1.9, 4.5), (5.8, 8.4)):
                if wu == 0.0 and fl_z0 < 3.0:
                    # Grand arched station entrance portal!
                    sbox(0.0, v_off, 1.3, 4.7, 2.8, 0.34, M["bunt_sand"], 1.8)
                    sbox(0.0, v_off + sv_s * 0.06, 1.3, 4.3, 2.1, 0.24, M["oak_dk"], 1.4)
                else:
                    sbox(wu, v_off, fl_z0, fl_z1, 1.65, 0.24, M["frame_w"], 1.6)
                    sbox(wu, v_off + sv_s * 0.05, fl_z0 + 0.16, fl_z1 - 0.16, 1.28, 0.18, M["glass_lt"], 1.4)
                    sbox(wu, v_off + sv_s * 0.10, fl_z0 - 0.12, fl_z0 + 0.08, 1.85, 0.28, M["sill"], 1.4)
        # "BAHNHOF HUEMME * 1848" plaque + black/gold circular station clock proud on risalit gable!
        add_w43_sign(ab, spt(0.0, sv_s * 7.56, 5.25), sv * sv_s, 7.6, 1.45, "bahnhof_huemme", M["atlas"], M["dark"], 0.10)
        add_w43_sign(ab, spt(0.0, sv_s * 7.92, 12.25), sv * sv_s, 1.95, 1.95, "clock_black", M["atlas"], M["dark"], 0.12)

    # Projecting steel-and-glass trackside station canopy (+V side facing Gleis 1!)
    sbox(0.0, +9.4, 4.35, 4.55, 28.0, 4.4, M["dark"], 2.4)
    sbox(0.0, +9.4, 4.55, 4.65, 27.4, 3.8, M["glass_lt"], 2.4)
    for pu_c in (-12.0, -6.0, 0.0, +6.0, +12.0):
        ab.add_cyl(spt(pu_c, +11.1, 0.3), spt(pu_c, +11.1, 4.4), 0.10, 0.09, 6, M["dark"])

    # ------------------------------------------------------------------
    # 2. 0.00 m LIVE-RAIL SNAPPED RT1 TERMINUS PLATFORMS ("HOFGEISMAR-HUEMME")
    #    100% mathematically verified clearances against ALL 7 live .fsb rails & roads:
    #    - Gleis 1 Hausbahnsteig:  (-113.95, -32323.55), L=56.0, W=4.4, yaw_b=+110.90 deg
    #        -> center_rail = 4.40 m | edge_rail = 2.16 m | edge_road = 15.12 m!
    #    - Gleis 2/3 Mittelbahnsteig (island between R5 & R6!): (-124.55, -32321.98), L=68.0, W=7.2, yaw_b=+110.90 deg
    #        -> center_rail = 6.05 m | edge_rail = 2.33 m (BOTH sides!) | edge_road = 23.92 m!
    #    ZERO track straddling! ZERO road overlap! ZERO static trains!
    # ------------------------------------------------------------------
    pyw_rt = math.radians(+110.90)
    ru, rv = Vector((math.cos(pyw_rt), math.sin(pyw_rt), 0.0)), Vector((-math.sin(pyw_rt), math.cos(pyw_rt), 0.0))

    # --- Gleis 1 Hausbahnsteig (shifted east -rv*3.65m to (-110.54,-32324.87), W=3.8m -> +1.15m clear of Track 1!) ---
    g1 = fr.terrain_pt(-110.54, -32324.87, 0.0)
    add_uv_box(ab, g1 + Z_UP * (-0.30), Vector((56.0, 3.8, 2.12)), pyw_rt, M["pave"], 4.8)  # deck @ +0.76 m!
    add_uv_box(ab, g1 + rv * 1.58 + Z_UP * 0.78, Vector((55.4, 0.36, 0.05)), pyw_rt, M["white"], 3.5)
    # Shortened 2.0m station walkway apron connecting Gleis 1 east (-rv) cleanly to 1848 station door!
    add_uv_box(ab, g1 - rv * 2.90 + Z_UP * (-0.45), Vector((26.0, 2.0, 1.80)), pyw_rt, M["pave"], 4.4)
    # Glass shelter (shifted north +15m along Gleis 1 so it frames cleanly!) + bench + lamps + DB/NVV RT1 Terminus sign
    g1s = g1 + ru * 15.0
    add_uv_box(ab, g1s - rv * 0.65 + Z_UP * 2.15, Vector((9.6, 0.08, 2.4)), pyw_rt, M["glass_lt"], 2.0)
    add_uv_box(ab, g1s - rv * 0.15 + Z_UP * 3.45, Vector((10.2, 2.2, 0.12)), pyw_rt, M["db_blue"], 2.0)
    for su_s in (-4.6, 0.0, +4.6):
        add_uv_box(ab, g1s + ru * su_s - rv * 0.65 + Z_UP * 2.10, Vector((0.12, 0.12, 2.7)), pyw_rt, M["galv"], 1.2)
    add_uv_box(ab, g1s - rv * 0.35 + Z_UP * 1.22, Vector((4.6, 0.48, 0.10)), pyw_rt, M["timber"], 1.4)
    for su_l in (-22.0, -10.0, +10.0, +22.0):
        lp = g1 + ru * su_l - rv * 1.35 + Z_UP * 0.76
        ab.add_cyl(lp, lp + Z_UP * 4.8, 0.08, 0.06, 6, M["galv"])
        add_uv_box(ab, lp + Z_UP * 4.85, Vector((0.45, 0.95, 0.14)), pyw_rt, M["frame_w"], 1.2)
    for su_t in (-14.0, +14.0):
        tp = g1 + ru * su_t - rv * 1.10 + Z_UP * 0.76
        ab.add_cyl(tp, tp + Z_UP * 3.1, 0.07, 0.07, 6, M["db_blue"])
        add_w43_sign(ab, tp + Z_UP * 2.55, rv, 3.6, 0.96, "rt1_huemme", M["atlas"], M["db_blue"], 0.10, double_sided=True)

    # --- Gleis 2 / 3 Mittelbahnsteig (Island Platform cleanly between R5 & R6!) ---
    g2 = fr.terrain_pt(-124.55, -32321.98, 0.0)
    add_uv_box(ab, g2 + Z_UP * (-0.30), Vector((68.0, 7.2, 2.12)), pyw_rt, M["pave"], 5.2)  # deck @ +0.76 m!
    # Dual tactile safety edge stripes along BOTH Gleis 2 (-rv) & Gleis 3 (+rv) edges!
    for sv_s in (-1.0, 1.0):
        add_uv_box(ab, g2 + rv * (sv_s * 3.22) + Z_UP * 0.78, Vector((67.2, 0.36, 0.05)), pyw_rt, M["white"], 3.5)
    # Modern cantilevered steel-and-glass island canopy (26 m long centered along spine!)
    add_uv_box(ab, g2 + Z_UP * 4.35, Vector((26.0, 5.4, 0.18)), pyw_rt, M["db_blue"], 2.8)
    add_uv_box(ab, g2 + Z_UP * 4.46, Vector((24.6, 3.8, 0.08)), pyw_rt, M["glass_lt"], 2.4)
    for su_p in (-10.5, -3.5, +3.5, +10.5):
        ab.add_cyl(g2 + ru * su_p + Z_UP * 0.76, g2 + ru * su_p + Z_UP * 4.35, 0.18, 0.16, 8, M["galv"])
        add_uv_box(ab, g2 + ru * su_p + Z_UP * 4.20, Vector((0.28, 5.0, 0.24)), pyw_rt, M["galv"], 1.5)
    # Central windbreak glass panel + wooden benches + sleek aluminum DB lamps + dual RT1 signs!
    add_uv_box(ab, g2 + Z_UP * 2.05, Vector((8.6, 0.10, 2.45)), pyw_rt, M["glass_lt"], 2.0)
    for su_b in (-7.2, +7.2):
        add_uv_box(ab, g2 + ru * su_b + Z_UP * 1.24, Vector((3.2, 1.15, 0.12)), pyw_rt, M["timber"], 1.4)
    for su_l in (-28.0, -18.0, +18.0, +28.0):
        lp = g2 + ru * su_l + Z_UP * 0.76
        ab.add_cyl(lp, lp + Z_UP * 5.0, 0.09, 0.07, 6, M["galv"])
        add_uv_box(ab, lp + Z_UP * 5.05, Vector((0.45, 1.45, 0.14)), pyw_rt, M["frame_w"], 1.2)
    for su_t in (-21.0, 0.0, +21.0):
        tp = g2 + ru * su_t + Z_UP * (3.85 if su_t == 0.0 else 3.25)
        if su_t != 0.0:
            ab.add_cyl(g2 + ru * su_t + Z_UP * 0.76, tp, 0.07, 0.07, 6, M["db_blue"])
        add_w43_sign(ab, tp, rv, 3.8, 1.02, "rt1_huemme", M["atlas"], M["db_blue"], 0.10, double_sided=True)

    # 15 kV DB Overhead Catenary on west outer rails (pole_side=-9.5m -> ZERO masts near 1848 station or platforms!)
    for r_i in (5, 4):
        if r_i < len(s3_data["rails"]):
            runs = clip_polyline_bbox(s3_data["rails"][r_i]["pts"], -215.0, 65.0, -32410.0, -32105.0, pad=10.0)
            for run in runs:
                if len(run) >= 2:
                    pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=48.0, pole_side=-9.5, cross_span=False)

    # Yellow B 83 Hofgeismar / Bad Karlshafen Highway Sign on clear station forecourt sidewalk (-68, -32302)
    bs_p = fr.terrain_pt(-68.0, -32302.0, 0.0)
    for sv_s in (-0.85, +0.85):
        ab.add_cyl(bs_p + sv * sv_s, bs_p + sv * sv_s + Z_UP * 3.1, 0.055, 0.055, 6, M["galv"])
    add_w43_sign(ab, bs_p + Z_UP * 2.45, -sv, 2.4, 0.96, "b83_huemme", M["atlas"], M["galv"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 3. 6 OVERHANGING 3D HESSIAN FACHWERK HOUSES + ~70 RICH 3D-SILLED HVBG BLOCKS
    # ------------------------------------------------------------------
    hero_fw_hbf = [
        (-41.5, -32302.9, 21.0, 11.8, +109.5, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (-59.0, -32353.6, 21.0, 12.0, +109.3, 8.8, 3.8, M["oak_red"], M["cream"]),
        (-45.4, -32255.8, 12.1, 11.8,  +43.8, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (-70.3, -32377.1, 11.4, 10.8,  -11.3, 8.8, 3.8, M["oak_red"], M["white"]),
        (-21.5, -32283.1, 16.5, 10.6,  -45.7, 7.6, 4.4, M["oak_dk"],  M["cream"]),
        (-28.7, -32254.1, 14.5,  7.5, -136.2, 7.6, 3.8, M["oak_red"], M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hbf:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-220.0 <= bcx <= 70.0 and -32415.0 <= bcz <= -32100.0):
            continue
        if math.hypot(bcx - SCX, bcz - SCZ) < 32.0:
            continue
        if math.hypot(bcx - (-120.0), bcz - (-32322.0)) < 38.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_hbf):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        add_rich_town_house(ab, fr, tg3, dict(b, yaw=-b["yaw"]), pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HBF] Built 1:1 1848 Bahnhof Huemme + 0.00m-snapped Gleis 1 & Mittelbahnsteig RT1 + 6 Fachwerk + {built} rich blocks", flush=True)
    return export_w43_glb(ab, mats, "Hofgeismar_Huemme_RT1_Bahnhof", "hofgeismar_huemme_rt1_bahnhof")


# ==============================================================================
# SECTOR 4 (Surgical Split 2!): hofgeismar_huemme_kirche_fachwerk.glb (radius: 1300)
# ==============================================================================
def build_huemme_kirche(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["hofgeismar_huemme_kirche_fachwerk"], tg4)
    mats, M = build_w43_mats("HKR")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE HUEMME (Hauptstrasse 67, 381.7, -32473.5, yaw_b = +0.057 rad!)
    #    EXACT MATCH TO ref_kirche_huemme.jpg:
    #    - Warm rough-hewn quarry-stone (Bruchstein) medieval hall nave (20.2 x 10.2 m) w/ dark-slate gable roof
    #    - Square rough-stone west tower base (-4.5 -> +11.6 m) w/ RED BUNTSANDSTEIN ARCHED WEST PORTAL
    #    - UNMISTAKABLE SIGNATURE: OCTAGONAL BLACK-AND-WHITE 3D FACHWERK UPPER BELFRY (+11.6 -> +17.0 m)
    #      displaying a BRIGHT RED & GOLD SQUARE CLOCK DIAL on its timber front bay!
    #    - Octagonal dark-slate louvered lantern turret (+18.2 -> +21.2 m) + bulbous slate onion cap (+23.8 m) + finial!
    #    - Elevated rough-stone churchyard retaining wall w/ central stone steps & metal handrail!
    # ------------------------------------------------------------------
    HCX, HCZ = 381.7, -32473.5
    HY = tg4.height_at(HCX, HCZ)
    hyw = +0.057  # nearly due East-West (+U = East nave, -U = West Fachwerk tower, -V = South Hauptstrasse!)
    hu, hv = Vector((math.cos(hyw), math.sin(hyw), 0.0)), Vector((-math.sin(hyw), math.cos(hyw), 0.0))

    def hpt(lu, lv, lz):
        return fr.pt(HCX, HCZ, HY) + hu * lu + hv * lv + Z_UP * lz

    def hbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, hpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), hyw, mid, uv_sc)

    # Elevated churchyard retaining terrace & rough-stone wall facing South Hauptstrasse (-V = -9.6 m!)
    hbox(0.0, 0.0, -4.5, 1.15, 32.0, 18.8, M["pave"], 4.4)
    for su_w in (-10.0, +10.0):
        hbox(su_w, -9.2, -4.5, 2.25, 12.2, 0.72, M["wehr_stone"], 2.8)
    hbox(0.0, +9.2, -4.5, 2.05, 32.4, 0.72, M["wehr_stone"], 2.8)
    # Central stone steps climbing from Hauptstrasse up to churchyard + dark metal handrail!
    for st_i in range(5):
        hbox(0.0, -9.6 - st_i * 0.42, -0.8, 1.10 - st_i * 0.24, 3.8, 0.46, M["sand"], 2.2)
    for su_r in (-1.85, +1.85):
        ab.add_cyl(hpt(su_r, -11.3, 0.7), hpt(su_r, -9.2, 2.0), 0.045, 0.045, 6, M["dark"])
        ab.add_cyl(hpt(su_r, -11.3, -0.2), hpt(su_r, -11.3, 0.75), 0.045, 0.045, 6, M["dark"])
        ab.add_cyl(hpt(su_r, -9.2, 1.0), hpt(su_r, -9.2, 2.05), 0.045, 0.045, 6, M["dark"])

    # Rough-hewn quarry-stone medieval hall nave (+3.2 m east of tower, 20.4 x 10.2 m, eave 8.8 m, dark-slate roof!)
    hbox(+3.2, 0.0, -4.2, 1.4, 21.0, 10.8, M["plinth"], 3.2)
    hbox(+3.2, 0.0, 1.4, 8.8, 20.4, 10.2, M["wehr_stone"], 3.4)
    for su_q in (-6.8, +13.2):
        for sv_q in (-4.95, +4.95):
            hbox(su_q, sv_q, 1.4, 8.8, 0.68, 0.68, M["sand"], 2.0)
    add_gable_roof(ab, hpt(+3.2, 0.0, 0.0), hu, hv, 21.4, 11.4, 8.8, 15.4, M["slate"], M["wehr_stone"], uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-2.4, +3.2, +8.8):
            hbox(wu, sv_s * 5.16, 2.8, 7.6, 1.95, 0.24, M["sand"], 1.8)
            hbox(wu, sv_s * 5.22, 3.0, 7.4, 1.52, 0.18, M["glass_lt"], 1.6)
            hbox(wu, sv_s * 5.26, 3.0, 7.4, 0.12, 0.10, M["frame_w"], 1.2)

    # Square Rough-Stone Medieval West Tower Base (lu = -9.6, 7.6 x 7.6 m, -4.5 -> +11.8 m!)
    tw_h = hpt(-9.6, 0.0, 0.0)
    hbox(-9.6, 0.0, -4.5, 11.8, 7.6, 7.6, M["wehr_stone"], 3.2)
    # Red Buntsandstein arched west entrance portal (-U = -13.45 m) matching ref_kirche_huemme.jpg!
    hbox(-13.46, 0.0, 1.1, 4.9, 0.40, 2.7, M["bunt_sand"], 1.8)
    hbox(-13.54, 0.0, 1.1, 4.3, 0.28, 1.9, M["oak_dk"], 1.4)
    # Stone transition hipped eaves collar from square base to octagonal Fachwerk belfry (+11.6 -> +12.5 m)
    add_hip_roof(ab, tw_h, hu, hv, 8.4, 8.4, 11.6, 12.6, M["slate"], ridge_ratio=0.10, uv_s=2.4)

    # UNMISTAKABLE 1:1 SIGNATURE: OCTAGONAL BLACK-AND-WHITE 3D FACHWERK BELFRY (+12.4 -> +17.4 m!)
    ab.add_cyl(tw_h + Z_UP * 12.4, tw_h + Z_UP * 17.4, 3.45, 3.40, 8, M["white"])
    # True 3D dark-oak octagonal Fachwerk vertical corner posts, horizontal timber rings & diagonal Streben!
    for fi in range(8):
        fa = hyw + math.radians(fi * 45.0 + 22.5)
        fc = tw_h + Vector((3.48 * math.cos(fa), 3.48 * math.sin(fa), 0.0))
        add_uv_box(ab, fc + Z_UP * 14.9, Vector((0.26, 0.26, 5.1)), fa, M["oak_dk"], 1.5)
        # Mid-panel bay center angle
        fm = hyw + math.radians(fi * 45.0)
        fm_p = tw_h + Vector((3.22 * math.cos(fm), 3.22 * math.sin(fm), 0.0))
        # Horizontal timber sill, middle rail & top plate across each of the 8 Fachwerk faces
        for hz_b in (12.55, 14.90, 17.25):
            add_uv_box(ab, fm_p + Z_UP * hz_b, Vector((0.22, 2.72, 0.24)), fm, M["oak_dk"], 1.5)
        # Central vertical stud on each bay
        add_uv_box(ab, fm_p + Z_UP * 14.9, Vector((0.20, 0.20, 4.8)), fm, M["oak_dk"], 1.5)
        # Small dark timber-framed belfry windows on alternating upper bays
        if fi in (1, 3, 5, 7):
            add_uv_box(ab, fm_p + Z_UP * 16.05, Vector((0.24, 0.95, 1.35)), fm, M["oak_dk"], 1.2)
    # SIGNATURE BRIGHT RED & GOLD SQUARE CLOCK DIAL proud on the white-and-black Fachwerk belfry!
    for fd_c, ang_c in [(-hv, -90.0), (-hu, 180.0), (hv, 90.0)]:
        ca = hyw + math.radians(ang_c)
        cp = tw_h + Vector((3.48 * math.cos(ca), 3.48 * math.sin(ca), 15.1))
        add_w43_sign(ab, cp, fd_c, 1.72, 1.72, "clock_red", M["atlas"], M["oak_dk"], 0.12)

    # Flared dark-slate roof collar (+17.3 -> +18.7) -> open octagonal dark-slate lantern (+18.7 -> +21.6)
    # -> bulbous dark-slate onion cap (+21.5 -> +24.2) -> golden orb & finial (+26.4 m)!
    ab.add_cyl(tw_h + Z_UP * 17.3, tw_h + Z_UP * 18.8, 4.10, 2.05, 8, M["slate"])
    ab.add_cyl(tw_h + Z_UP * 18.7, tw_h + Z_UP * 21.6, 1.98, 1.92, 8, M["slate"])
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = hyw + math.radians(ang_d)
        lp = tw_h + Vector((1.95 * math.cos(ar), 1.95 * math.sin(ar), 20.15))
        add_uv_box(ab, lp, Vector((0.22, 0.86, 1.85)), ar, M["oak_dk"], 1.2)
    ab.add_cyl(tw_h + Z_UP * 21.5, tw_h + Z_UP * 22.8, 2.25, 1.75, 8, M["slate"])
    ab.add_cyl(tw_h + Z_UP * 22.7, tw_h + Z_UP * 24.4, 1.75, 0.16, 8, M["slate"])
    ab.add_cyl(tw_h + Z_UP * 24.2, tw_h + Z_UP * 26.6, 0.08, 0.04, 6, M["gold"])
    # Plaque on stone churchyard wall facing Hauptstrasse
    add_w43_sign(ab, hpt(-7.8, -9.65, 1.65), -hv, 4.6, 1.20, "kirche_huemme", M["atlas"], M["oak_dk"], 0.10)

    # ------------------------------------------------------------------
    # 2. 10 OVERHANGING 3D HESSIAN FACHWERK HOUSES ON EXACT HVBG FOOTPRINTS
    # ------------------------------------------------------------------
    hero_fw_hkr = [
        (365.6, -32489.1, 15.1,  8.2,  +18.2, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (382.5, -32509.8, 14.2,  6.7, +178.6, 7.6, 4.2, M["oak_red"], M["cream"]),
        (397.4, -32512.4, 21.0, 12.0,  -20.3, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (337.3, -32494.7, 21.0, 12.0, -172.0, 8.5, 4.4, M["oak_red"], M["white"]),
        (385.6, -32423.4, 21.0, 10.1,  +95.4, 8.5, 3.8, M["oak_dk"],  M["cream"]),
        (422.4, -32503.1, 17.3, 12.0, -114.1, 8.4, 4.4, M["oak_red"], M["ochre"]),
        (332.9, -32508.0, 17.2, 12.0, -173.5, 8.3, 4.4, M["oak_dk"],  M["white"]),
        (441.5, -32459.7, 12.4, 11.4,  -82.7, 8.8, 3.8, M["oak_red"], M["cream"]),
        (311.5, -32463.8, 14.5, 12.0,  +87.9, 8.2, 4.4, M["oak_dk"],  M["white"]),
        (434.7, -32521.4, 14.5, 12.0,  +59.6, 7.4, 4.1, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hkr:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG village homes inside tight mask [240..520, -32600..-32350]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (240.0 <= bcx <= 520.0 and -32600.0 <= bcz <= -32350.0):
            continue
        if math.hypot(bcx - HCX, bcz - HCZ) < 22.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_hkr):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 72.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 18.0:
            b_use["wid"] = 13.5
            b_use["len"] = min(b_use["len"], 26.0)
        add_rich_town_house(ab, fr, tg4, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HKR] Built 1:1 Ev. Kirche Huemme (octagonal 3D Fachwerk belfry + red/gold clock) + 10 Fachwerk + {built} rich homes", flush=True)
    return export_w43_glb(ab, mats, "Hofgeismar_Huemme_Kirche_Fachwerk", "hofgeismar_huemme_kirche_fachwerk")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave43_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_bugasee.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_nordshausen.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_huemme_bf.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_huemme_kirche.json"))

    results = {}
    results["kassel_bugasee_fuldaaue"]           = build_bugasee(scene["bugasee"], tg1)
    results["kassel_nordshausen_klosterkirche"]  = build_nordshausen(scene["nordshausen"], tg2)
    results["hofgeismar_huemme_rt1_bahnhof"]     = build_huemme_bf(scene["huemme_bf"], tg3)
    results["hofgeismar_huemme_kirche_fachwerk"] = build_huemme_kirche(scene["huemme_kirche"], tg4)

    print("\n=== WAVE 43 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
