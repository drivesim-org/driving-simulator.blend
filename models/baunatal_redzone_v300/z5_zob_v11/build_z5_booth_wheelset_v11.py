#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z5 (ZOB v11 ULTRA-FIDELITY) - Kundenzentrum Glass Booth & Wheelset Island.
Forensic 1:1 rebuild matching Street View & Wikimedia references:
  1. zob_east_bus_pavilion.glb:
     - Pedestrian-height conical park streetlamps (Kegelleuchte, ~3.55 m total height, flared
       brushed-grey truncated-cone shade 0.56 m -> 0.24 m, h=0.46 m, dark recessed underside,
       0.10 m dark-grey metal post w/ small white sticker band at z ~ 1.62 m).
     - Authentic Kundenzentrum HLB pavilion: dark anthracite RAL 7016 main steel frame & roof
       fascia (zero SW roof beacon), brushed medium-grey galvanized I-beam portal columns &
       4 cantilevered canopy outriggers, slim satin-aluminum mullions, narrower ~1.00 m open
       doorway w/ upper glass transom & genuinely dark-shaded interior room + blue counter,
       left 4-tier glazed bay north of NW I-beam + post-mounted waste bin on curved black hoop,
       and 3x4 right window grid (Kundenzentrum HLB header, 2 A4 notices, cyan & blue arrows).
     - Weathered warm brownish-taupe herringbone concrete pavers (extending west/NW to bx=-9.6,
       by=-3.45..+4.65 cleanly above grass verge so zero foreground grass pokes through),
       segmented radial light-grey granite/concrete edge curbstones (~16 cm wide w/ dark radial
       stone joints every ~0.45 m) meeting dark road asphalt, and dark cast-iron storm-drain
       grate (Gully) recessed flush in the dark asphalt gutter outside the curb.
  2. zob_wheelset_island.glb:
     - Teardrop Poly Haven granite curb, neat low organic alpha-MASK trimmed shrub beds,
       rusty rail wheelset & yellow bollards (0 spiky grass blades, 0 baked trees).

Strictly 0 Cyrillic anywhere in code, comments, object names, or material names.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ZOB_V7_DIR = os.path.join(V300_DIR, "zob_v7")
TEX_Z5 = os.path.join(BASE_DIR, "textures")
TEX_V7 = os.path.join(V300_DIR, "textures_zob_v7")
TEX_V9 = os.path.join(ZOB_V7_DIR, "textures_v9")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
os.makedirs(EXPORT_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, ZOB_V7_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import ultra_pbr_kit as upk
import z5_hedge_utils as z5h
import baunatal_core_fsb_utils as fsu
import build_zob_v9_plaza_structures as ps9
import build_zob_v7_plaza_buildings as pb
import zob_v9_layout as lay
from build_baunatal_buildings import ArchBuilder, clear_scene


def _export_compacted_glb(ab, mats, obj_name, stem, max_mib=3.38, max_opaque=512, jpeg_q=82):
    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(EXPORT_DIR, f"{stem}.blend")
    raw_glb = os.path.join(EXPORT_DIR, f"{stem}_raw.glb")
    final_glb = os.path.join(LANDMARKS_DIR, f"{stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    orig_b, comp_b = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=max_mib, max_opaque_side=max_opaque, max_alpha_side=1024, jpeg_quality=jpeg_q,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(f"[Z5 {stem:24s} ULTRA] {tris:,} tris | {rep['size_mib']:.3f} MiB (raw {orig_b/1048576:.2f} MiB) | imgs={rep['image_count']} | ok={ok} errs={rep['errors']}")
    assert ok, f"Hard gate failure for {stem}: {rep['errors']}"
    return tris, rep["size_mib"]


def _make_arch_blend_glass_mat():
    """Genuinely transparent dark green-blue architectural glass (alphaMode=BLEND, alpha=0.24, roughness=0.08)
    configured for both glTF 2.0 C++ engine AND Blender 5.3 EEVEE QA renders!"""
    m = pb.make_glass_mat("EPav11_TintedGlass", color=(0.042, 0.112, 0.126), alpha=0.24, roughness=0.08)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    return m


def _make_kundenzentrum_decal_mat():
    kz_m = pb.make_pbr_mat(
        "EPav11_KundenzentrumSign",
        os.path.join(TEX_Z5, "z5_kundenzentrum_transom.png"),
        roughness=0.14,
        spec=0.68,
    )
    nt_kz = kz_m.node_tree
    tex_kz = next((n for n in nt_kz.nodes if n.type == "TEX_IMAGE"), None)
    bsdf_kz = next((n for n in nt_kz.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if tex_kz and bsdf_kz:
        gt_kz = nt_kz.nodes.new("ShaderNodeMath")
        gt_kz.operation = "GREATER_THAN"
        gt_kz.inputs[1].default_value = 0.5
        nt_kz.links.new(tex_kz.outputs["Alpha"], gt_kz.inputs[0])
        nt_kz.links.new(gt_kz.outputs["Value"], bsdf_kz.inputs["Alpha"])
    if hasattr(kz_m, "blend_method"):
        kz_m.blend_method = "CLIP"
    return kz_m


def build_zob_east_bus_pavilion_v11(fsb, rsurf):
    """Forensic 1:1 build of zob_east_bus_pavilion.glb (Kundenzentrum HLB, Kegelleuchte,
    weathered warm earthy-taupe herringbone apron, light-grey segmented radial curb meeting
    dark road asphalt, recessed dark cast-iron Gully, and trimmed organic Formhecke hedges)."""
    clear_scene()
    pb.ensure_v7_textures()
    ax_w, az_w = pb.ANCHORS["zob_east_bus_pavilion"]
    anc_y = fsb.hgt_at(ax_w, az_w)

    def rel_h(bx, by):
        return rsurf.hgt_y(ax_w + bx, az_w - by) - anc_y

    def rel_rd(bx, by):
        return rsurf.road_y(ax_w + bx, az_w - by) - anc_y

    def by_curb(bx):
        return az_w - lay.z_north_bus_curb(ax_w + bx)

    def curb_lift_at(wx):
        if wx <= 693.2:
            return 0.030
        if wx >= 696.6:
            return 0.095
        t = (wx - 693.2) / 3.4
        s = t * t * (3.0 - 2.0 * t)
        return 0.030 * (1.0 - s) + 0.095 * s

    # Curved SW corner outer curb ellipse connecting west apron (-9.15, -0.80) tangent to east curb (-5.10, -3.45) (#25!)
    cx_e, cy_e = -5.10, -0.80
    rx_e, ry_e = 4.05, 2.65

    def rel_apron(bx, by):
        """Smoothly grounded apron elevation strictly above zob_plaza_ground GRASS_VERGE (+0.045)
        on the W/NW pedestrian approach while ramping gently down to the curved SW road curb."""
        wx = ax_w + bx
        yr = rel_rd(bx, by)
        yh = rel_h(bx, by)
        z_min_cover = max(yh + 0.042, yr + 0.060)
        if bx >= -4.2:
            return max(z_min_cover if by > 0.8 else (yr + 0.042), yr + max(0.042, curb_lift_at(wx)))
        if by >= cy_e:
            # Smoothly blend from +0.088 near booth (-4.2) to z_min_cover at west edge (-9.6)
            t_w = max(0.0, min(1.0, (-4.2 - bx) / 5.2))
            return max(z_min_cover, (yr + 0.088) * (1.0 - t_w) + z_min_cover * t_w)
        # Inside curved SW sector (bx < -4.2, by < -0.80): radial ramp from booth threshold down to +0.046 curb lip
        qn = math.hypot((bx - cx_e) / rx_e, (by - cy_e) / ry_e)
        frac = max(0.0, min(1.0, (qn - 0.25) / 0.75))
        return yr + 0.088 * (1.0 - frac) + 0.046 * frac

    def rel_sw_east(bx, by):
        return rel_rd(bx, by) + curb_lift_at(ax_w + bx)

    mats = [
        # 0: East sidewalk precast slabs
        upk.make_polyhaven_pbr_mat(
            "EPav11_SlabsPH", "precast_stone_paving_diff.jpg", "precast_stone_paving_nor.jpg",
            tint=(0.84, 0.82, 0.78), roughness=0.86, normal_strength=0.66, max_dim=512,
        ),
        # 1: Weathered warm brownish-taupe herringbone concrete pavers (Comment #8!)
        pb.make_pbr_mat(
            "EPav11_HerringboneTaupe",
            diff_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver.jpg"),
            nor_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver_nor.jpg"),
            roughness=0.88, spec=0.12, normal_str=0.72,
        ),
        # 2: Neutral weathered grey concrete radial edge curbstones (#25: neither blue-white nor yellow-tan!)
        upk.make_polyhaven_pbr_mat(
            "EPav11_LightGraniteCurbPH", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
            tint=(0.86, 0.89, 0.96), roughness=0.86, normal_strength=0.68, max_dim=512,
        ),
        # 3: Dark stone joint & buried concrete skirt
        pb.make_pbr_mat("EPav11_CurbJointDark", color=(0.075, 0.075, 0.072), roughness=0.92, spec=0.08),
        # 4: Neutral weathered light-grey concrete booth plinth & Betonpalisaden (#24: zero yellow-tan tint!)
        upk.make_polyhaven_pbr_mat(
            "EPav11_ConcretePlinthPH", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
            tint=(0.90, 0.93, 1.02), roughness=0.86, normal_strength=0.65, max_dim=512,
        ),
        # 5: RAL 7016 dark anthracite/charcoal steel portal H-girder, door jambs & gate
        pb.make_pbr_mat("EPav11_SteelAnthRAL7016", color=(0.046, 0.050, 0.056), roughness=0.50, metallic=0.38, spec=0.36),
        # 6: Brushed medium-grey galvanized steel I-beam columns & canopy outriggers
        pb.make_pbr_mat("EPav11_GalvSteelIBeam", color=(0.24, 0.26, 0.28), roughness=0.40, metallic=0.62, spec=0.48),
        # 7: Crisp satin-anodized light silver-aluminum curtain-wall mullions & slim roof coping (#28!)
        pb.make_pbr_mat("EPav11_SatinAluMullion", color=(0.48, 0.50, 0.52), roughness=0.33, metallic=0.46, spec=0.50),
        # 8: Flat roof membrane / aluminum top
        pb.make_pbr_mat("EPav11_FlatRoofAlu", color=(0.28, 0.30, 0.32), roughness=0.56, metallic=0.34, spec=0.34),
        # 9: Genuinely transparent dark green-blue architectural curtain-wall glass (alphaMode=BLEND, alpha=0.24!)
        _make_arch_blend_glass_mat(),
        # 10: Mottled hot-dip galvanized zinc-spangle entrance canopy cassette panels (#27!)
        pb.make_pbr_mat(
            "EPav11_CanopyGalvCassette",
            diff_path=os.path.join(TEX_Z5, "z5_galv_spangle_panel.jpg"),
            roughness=0.46, metallic=0.42, spec=0.42,
        ),
        # 11: Deep dark non-reflective indoor-shaded room, ceiling baffle & folded inner door (#26!)
        pb.make_pbr_mat("EPav11_InteriorDarkRoom", color=(0.016, 0.018, 0.020), roughness=0.96, metallic=0.02, spec=0.03),
        # 12: Dark royal-blue reception counter inside doorway
        pb.make_pbr_mat("EPav11_CounterRoyalBlue", color=(0.018, 0.054, 0.175), roughness=0.48, spec=0.30),
        # 13: Warm oak wood counter top lip inside doorway
        pb.make_pbr_mat("EPav11_CounterOakLip", color=(0.26, 0.17, 0.09), roughness=0.56, spec=0.22),
        # 14: Muted off-white sticker / interior notice paper (strictly 0 emission!)
        pb.make_pbr_mat("EPav11_NoticePaper", color=(0.64, 0.66, 0.66), roughness=0.80, spec=0.10),
        # 15: Warm interior recessed LED ceiling panel & luminaire diffuser
        pb.make_pbr_mat("EPav11_InteriorBulbLED", color=(0.88, 0.84, 0.74), roughness=0.28,
                        emission=(1.00, 0.92, 0.76), emission_str=0.48),
        # 16: Canopy-shaded cool matte slate-grey post waste bin body on dark-grey U-hoop (#26!)
        pb.make_pbr_mat("EPav11_PostBinBlueGrey", color=(0.14, 0.205, 0.315), roughness=0.68, metallic=0.18, spec=0.28),
        # 17: Dark grey metal streetlamp pole (0.10 m diameter)
        pb.make_pbr_mat("EPav11_LampPostGrey", color=(0.105, 0.112, 0.120), roughness=0.44, metallic=0.52, spec=0.42),
        # 18: Matte weathered light-warm-grey truncated-cone streetlamp shade sRGB ~(148, 148, 144)
        pb.make_pbr_mat("EPav11_ConeLampShade", color=(0.33, 0.33, 0.31), roughness=0.76, metallic=0.08, spec=0.24),
        # 19: Dark recessed underside cavity inside conical lamp shade
        pb.make_pbr_mat("EPav11_ConeLampCavity", color=(0.052, 0.048, 0.040), roughness=0.65, spec=0.18),
        # 20: Rear granite Bogenpflaster walkway
        upk.make_polyhaven_pbr_mat(
            "EPav11_BogenpflasterPH", "cobblestone_02_diff.jpg", "cobblestone_02_nor.jpg", "cobblestone_02_rough.jpg",
            tint=(0.76, 0.75, 0.71), roughness=0.86, normal_strength=0.76, max_dim=512,
        ),
        # 21: Dark road asphalt gutter outside curved SW curb (matches ZobGroundV11_AsphaltPH 1:1!)
        upk.make_polyhaven_pbr_mat(
            "EPav11_RoadAsphaltGutterPH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
            tint=(0.30, 0.31, 0.33), roughness=0.86, normal_strength=0.55, max_dim=384,
        ),
        # 22: Mulch soil under hedges
        upk.make_polyhaven_pbr_mat(
            "EPav11_MulchSoilPH", "park_dirt_diff.jpg", "park_dirt_nor.jpg",
            tint=(0.54, 0.47, 0.39), roughness=0.95, normal_strength=0.75, max_dim=512,
        ),
        # 23: Hedge woody core
        upk.make_polyhaven_pbr_mat(
            "EPav11_HedgeCorePH", "park_dirt_diff.jpg", "park_dirt_nor.jpg",
            tint=(0.22, 0.31, 0.17), roughness=0.96, normal_strength=0.65, max_dim=512,
        ),
        # 24: Green trimmed Formhecke leaf cards (alphaMode=MASK)
        upk.make_organic_hedge_foliage_mat("EPav11_HedgeLeafMask", tint=(0.86, 0.94, 0.80)),
        # 25: Organic brownish-olive low foreground shrub foliage behind NW lamp pole (compare_03 bottom-left)
        upk.make_organic_hedge_foliage_mat("EPav11_HedgeLeafOlive", tint=(1.15, 0.56, 0.36)),
        # 26: Dark weathered cast-iron storm-drain grate (Gully, never bright silver!)
        pb.make_pbr_mat("EPav11_GullyGrateDark", upk.ensure_gully_grate_jpg(),
                        tint=(0.52, 0.50, 0.48), roughness=0.72, metallic=0.40, spec=0.22),
        # 27: Kundenzentrum HLB glass header, 2 A4 notices & cyan/blue directional arrows
        _make_kundenzentrum_decal_mat(),
        # 28: Shaded galvanized H/I-beam recessed web channel (crisp 3D flange-vs-web structural depth)
        pb.make_pbr_mat("EPav11_GalvWebShaded", color=(0.082, 0.092, 0.105), roughness=0.46, metallic=0.62, spec=0.38),
        # 29: Low 4.5 cm weathered dark-grey recessed curtain-wall base sill
        pb.make_pbr_mat("EPav11_BaseSillWeathered", color=(0.125, 0.130, 0.135), roughness=0.84, spec=0.14),
        # 30: Brushed stainless steel / bright anodized silver door-closer & pull bar
        pb.make_pbr_mat("EPav11_StainlessHardware", color=(0.60, 0.63, 0.66), roughness=0.22, metallic=0.88, spec=0.65),
        # 31: Warm acoustic interior ceiling & light partition wall inside Kundenzentrum
        pb.make_pbr_mat("EPav11_InteriorWallWarm", color=(0.56, 0.54, 0.50), roughness=0.82, spec=0.12),
        # 32: Matte medium-grey stoneware floor tile inside Kundenzentrum
        pb.make_pbr_mat("EPav11_InteriorFloorTile", color=(0.22, 0.23, 0.24), roughness=0.72, spec=0.18),
        # 33: Non-emissive Kundenzentrum 3D interior atlas (NVV route map poster, ribbed silver desk fascia, blue door sign)
        pb.make_pbr_mat("EPav11_InteriorMapAtlas", os.path.join(TEX_Z5, "z5_kundenzentrum_interior_vitrine.jpg"),
                        roughness=0.38, spec=0.32),
        # 34: Illuminated white Stadtplan / ZOB showcase vitrine panel (01_booth_nov2024_west.png!)
        pb.make_pbr_mat("EPav11_CitylightVitrineLED", os.path.join(TEX_Z5, "z5_kundenzentrum_interior_vitrine.jpg"),
                        roughness=0.24, spec=0.45, emission=(0.95, 0.97, 1.00), emission_str=0.72),
        # 35: Light silver-white painted aluminum casing of standalone West showcase pillar (Vitrine)
        pb.make_pbr_mat("EPav11_VitrineCasingWhite", color=(0.74, 0.76, 0.79), roughness=0.38, metallic=0.20, spec=0.42),
        # 36: NVV royal-blue lower glass manifestation safety band across bottom panes (01_booth_nov2024_west.png!)
        pb.make_pbr_mat("EPav11_ManifestBlueBand", color=(0.015, 0.115, 0.440), roughness=0.34, spec=0.36),
    ]
    (M_SLAB, M_HPAV, M_GRNC, M_JOINT, M_PLNT, M_ANTH, M_SILV, M_ALU, M_RTOP, M_GLS,
     M_CGLS, M_IDARK, M_CBLUE, M_IWOOD, M_PAPER, M_LED, M_BIN, M_POST, M_LAMP, M_LCAV,
     M_BOG, M_ASPH, M_MULCH, M_HCORE, M_HLEAF, M_HOLIVE, M_GULLY, M_KZSG,
     M_GWEB, M_SILL, M_CHROME, M_IWALL, M_IFLOOR, M_IATL, M_VITLED, M_VITWHT, M_MBLUE) = range(37)

    ab = ArchBuilder()

    def add_kegelleuchte(lx, ly, arm_dx=0.24, arm_dy=-0.18, has_sign_plate=False):
        """Pedestrian-height park luminaire (#22: 1:1 03_booth_closeup_se.png right & compare_03 left):
        - Dark grey 0.10 m diameter metal post rising to z = 3.23 m (ZERO pole stub sticking above arm!)
        - Clean flush top L-bend / curved neck bracket arm transitioning smoothly from post top into
          a low rounded luminaire top cap dome atop the matte warm-grey truncated-cone shade
          (r_bot=0.265 m, r_top=0.102 m, h=0.46 m at z = 2.73..3.19 m)."""
        lz = rel_apron(lx, ly)
        z_cb = lz + 2.50
        z_top_post = z_cb + 0.465
        pb.add_cyl_uv(ab, Vector((lx, ly, lz - 0.35)), Vector((lx, ly, z_top_post)), 0.052, 0.046, 12, M_POST, u_rep=1.0, v_scale=1.0)
        # Small white sticker band wrapped around pole at z ~ 1.54 m (1:1 compare_03 left!)
        pb.add_cyl_uv(ab, Vector((lx, ly, lz + 1.50)), Vector((lx, ly, lz + 1.56)), 0.0505, 0.0505, 12, M_PAPER, u_rep=1.0, v_scale=0.2)
        # Strict horizontal side-arm directly into cone top cap (ZERO upward arch above z_top_post -> clean sky in #22!)
        sx, sy = lx + arm_dx, ly + arm_dy
        pb.add_cyl_uv(ab, Vector((lx, ly, z_top_post - 0.018)), Vector((lx, ly, z_top_post + 0.008)), 0.047, 0.036, 12, M_POST, u_rep=1.0, v_scale=0.2)
        pb.add_cyl_uv(ab, Vector((lx, ly, z_top_post - 0.006)), Vector((sx, sy, z_cb + 0.462)), 0.021, 0.024, 10, M_POST, u_rep=1.0, v_scale=0.3)
        # Matte weathered light-warm-grey truncated-cone hood w/ smooth rounded top dome neck
        pb.add_lathe_revolve(ab, Vector((sx, sy, z_cb)), Vector((0, 0, 1)), [
            (0.248, 0.016),
            (0.265, 0.000),
            (0.261, 0.024),
            (0.104, 0.445),
            (0.082, 0.468),
            (0.042, 0.480),
            (0.000, 0.484),
        ], 18, M_LAMP, u_rep=2.0, smooth=True)
        # Dark recessed underside cavity inside cone + deeply recessed subtle bulb diffuser
        pb.add_lathe_revolve(ab, Vector((sx, sy, z_cb)), Vector((0, 0, 1)), [
            (0.000, 0.130),
            (0.175, 0.102),
            (0.248, 0.016),
        ], 16, M_LCAV, u_rep=1.0, smooth=True)
        pb.add_cyl_uv(ab, Vector((sx, sy, z_cb + 0.094)), Vector((sx, sy, z_cb + 0.126)), 0.050, 0.064, 12, M_LED, u_rep=1.0, v_scale=0.3)
        if has_sign_plate:
            ab.add_box((lx - 0.09, ly - 0.08, lz + 1.70), (lx + 0.09, ly - 0.05, lz + 2.04), M_PAPER)
            ab.add_box((lx - 0.075, ly - 0.085, lz + 1.90), (lx + 0.075, ly - 0.05, lz + 2.01), M_CBLUE)

    # ------------------------------------------------------------------
    # A1. COMPACT NORTH SIDEWALK ALONG BOOTH & PFARRAMT (bx = -4.80 .. +61.5)
    #     With 0.16 m light-grey granite/concrete curbstones + dark stone joints!
    # ------------------------------------------------------------------
    cw_e = 0.15
    sw_xs = [-5.10, -4.45, -3.80, -3.00, -2.10, -1.20, -0.30, 0.60, 1.50, 2.40, 3.30, 4.20, 5.10, 5.50, 6.20,
             10.0, 16.0, 22.0, 28.0, 34.0, 40.0, 46.0, 52.0, 56.5, 61.5]
    for i in range(len(sw_xs) - 1):
        x0, x1 = sw_xs[i], sw_xs[i + 1]
        yc0, yc1 = by_curb(x0), by_curb(x1)
        yb0 = 3.10 if x0 < 5.5 else yc0 + 2.55
        yb1 = 3.10 if x1 <= 5.5 else yc1 + 2.55
        lift0, lift1 = curb_lift_at(ax_w + x0), curb_lift_at(ax_w + x1)
        zr0, zr1 = rel_rd(x0, yc0), rel_rd(x1, yc1)
        z0_out = zr0 + max(0.016, lift0 - 0.012)
        z1_out = zr1 + max(0.016, lift1 - 0.012)
        z0_in = zr0 + lift0
        z1_in = zr1 + lift1
        z0_b = max(rel_h(x0, yb0) + 0.042, rel_rd(x0, yb0) + max(0.088, lift0))
        z1_b = max(rel_h(x1, yb1) + 0.042, rel_rd(x1, yb1) + max(0.088, lift1))
        z_bot = min(zr0, zr1) - 0.45

        p_c0 = Vector((x0, yc0, z0_out))
        p_c1 = Vector((x1, yc1, z1_out))
        p_i0 = Vector((x0, yc0 + cw_e, z0_in))
        p_i1 = Vector((x1, yc1 + cw_e, z1_in))
        p_b0 = Vector((x0, yb0, z0_b))
        p_b1 = Vector((x1, yb1, z1_b))
        ab.add_quad(p_c0, p_c1, p_i1, p_i0,
                    [(0, 0), ((x1 - x0) * 0.8, 0), ((x1 - x0) * 0.8, 0.20), (0, 0.20)], M_GRNC)
        ab.add_quad(Vector((x0, yc0 - 0.02, z_bot)), Vector((x1, yc1 - 0.02, z_bot)), p_c1, p_c0,
                    [(0, 0), ((x1 - x0) * 0.8, 0), ((x1 - x0) * 0.8, 0.50), (0, 0.50)], M_GRNC)
        mat_surf = M_HPAV if x1 <= 6.21 else M_SLAB
        uv_f = 0.625 if mat_surf == M_HPAV else 0.50
        ab.add_quad(p_i0, p_i1, p_b1, p_b0,
                    [(x0 * uv_f, (yc0 + cw_e) * uv_f), (x1 * uv_f, (yc1 + cw_e) * uv_f),
                     (x1 * uv_f, yb1 * uv_f), (x0 * uv_f, yb0 * uv_f)], mat_surf)
        ab.add_quad(p_b0, p_b1, Vector((x1, yb1, z_bot)), Vector((x0, yb0, z_bot)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_JOINT)

    # Segmented curbstone dark stone-joint grooves every ~0.90 m along straight east bus curb
    jx_e = -3.90
    while jx_e <= 50.0:
        jy_c = by_curb(jx_e)
        jz_c = rel_sw_east(jx_e, jy_c) + 0.003
        ab.add_quad(
            Vector((jx_e - 0.008, jy_c - 0.005, jz_c - 0.008)),
            Vector((jx_e + 0.008, jy_c - 0.005, jz_c - 0.008)),
            Vector((jx_e + 0.008, jy_c + cw_e, jz_c)),
            Vector((jx_e - 0.008, jy_c + cw_e, jz_c)),
            [(0, 0), (1, 0), (1, 1), (0, 1)], M_JOINT,
        )
        jx_e += 0.90

    # ------------------------------------------------------------------
    # A2. WESTERN/NW HERRINGBONE APRON + SEGMENTED RADIAL LIGHT-GREY CURB
    #     + FLUSH DARK ROAD ASPHALT GUTTER & RECESSED GULLY (Comments #8 & #11!)
    #     - Extends W/NW apron to bx = -9.60, by = +0.20..+3.10 (+ rear Bogenpflaster up to +11.8)
    #       elevated cleanly above zob_plaza_ground GRASS_VERGE so ZERO grass pokes through!
    #     - Radial 16 cm light-grey curbstones w/ dark radial joints every ~0.42 m meeting dark asphalt!
    # ------------------------------------------------------------------
    # 1. North-West herringbone pedestrian apron grid (bx = -9.60 .. -4.20, by = -0.80 .. +4.45)
    nw_xs = [-9.60, -9.15, -8.00, -6.90, -5.95, -5.10, -4.20]
    nw_ys = [-0.80, 0.20, 1.15, 2.10, 3.10, 4.45]
    uv_hp = 0.625
    for ix in range(len(nw_xs) - 1):
        for iy in range(len(nw_ys) - 1):
            xa, xb = nw_xs[ix], nw_xs[ix + 1]
            ya, yb = nw_ys[iy], nw_ys[iy + 1]
            p00 = Vector((xa, ya, rel_apron(xa, ya)))
            p10 = Vector((xb, ya, rel_apron(xb, ya)))
            p11 = Vector((xb, yb, rel_apron(xb, yb)))
            p01 = Vector((xa, yb, rel_apron(xa, yb)))
            ab.add_quad(p00, p10, p11, p01,
                        [(xa * uv_hp, ya * uv_hp), (xb * uv_hp, ya * uv_hp),
                         (xb * uv_hp, yb * uv_hp), (xa * uv_hp, yb * uv_hp)], M_HPAV)
            if ix == 0:
                zb_sk = min(p00.z, p01.z) - 0.35
                ab.add_quad(Vector((xa, yb, zb_sk)), Vector((xa, ya, zb_sk)), p00, p01,
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_JOINT)

    # 2. Curved SW sector (center cx_e=-4.80, cy_e=+0.20, rx_e=4.10, ry_e=3.65, ang = pi .. 1.5*pi)
    #    14 radial segments -> ~0.43 m per curbstone, each separated by a dark radial stone joint!
    n_arc = 14
    p_hub = Vector((cx_e, cy_e, rel_apron(cx_e, cy_e)))
    for ai in range(n_arc):
        a0 = math.pi + (math.pi * 0.5) * (ai / float(n_arc))
        a1 = math.pi + (math.pi * 0.5) * ((ai + 1) / float(n_arc))
        ca0, sa0 = math.cos(a0), math.sin(a0)
        ca1, sa1 = math.cos(a1), math.sin(a1)

        ox0, oy0 = cx_e + rx_e * ca0, cy_e + ry_e * sa0
        ox1, oy1 = cx_e + rx_e * ca1, cy_e + ry_e * sa1
        # Radial inward normal for uniform 0.16 m curbstone width
        n0 = Vector((ca0 / rx_e, sa0 / ry_e, 0.0)).normalized()
        n1 = Vector((ca1 / rx_e, sa1 / ry_e, 0.0)).normalized()
        ix0, iy0 = ox0 - n0.x * cw_e, oy0 - n0.y * cw_e
        ix1, iy1 = ox1 - n1.x * cw_e, oy1 - n1.y * cw_e
        mx0, my0 = 0.46 * cx_e + 0.54 * ix0, 0.46 * cy_e + 0.54 * iy0
        mx1, my1 = 0.46 * cx_e + 0.54 * ix1, 0.46 * cy_e + 0.54 * iy1

        qi0 = Vector((ix0, iy0, rel_apron(ix0, iy0)))
        qi1 = Vector((ix1, iy1, rel_apron(ix1, iy1)))
        qm0 = Vector((mx0, my0, rel_apron(mx0, my0)))
        qm1 = Vector((mx1, my1, rel_apron(mx1, my1)))

        zr_o0, zr_o1 = rel_rd(ox0, oy0), rel_rd(ox1, oy1)
        qo_top0 = Vector((ox0, oy0, zr_o0 + 0.044))
        qo_top1 = Vector((ox1, oy1, zr_o1 + 0.044))
        qo_toe0 = Vector((ox0 + n0.x * 0.016, oy0 + n0.y * 0.016, zr_o0 + 0.012))
        qo_toe1 = Vector((ox1 + n1.x * 0.016, oy1 + n1.y * 0.016, zr_o1 + 0.012))
        zb_c = min(zr_o0, zr_o1) - 0.32

        # Herringbone paver fan + ramp cleanly meeting inner edge of light-grey curbstone
        ab.add_poly([p_hub, qm0, qm1],
                    [(cx_e * uv_hp, cy_e * uv_hp), (mx0 * uv_hp, my0 * uv_hp), (mx1 * uv_hp, my1 * uv_hp)], M_HPAV)
        ab.add_quad(qm0, qi0, qi1, qm1,
                    [(mx0 * uv_hp, my0 * uv_hp), (ix0 * uv_hp, iy0 * uv_hp),
                     (ix1 * uv_hp, iy1 * uv_hp), (mx1 * uv_hp, my1 * uv_hp)], M_HPAV)

        # 16 cm light-grey granite/concrete radial curbstone top + bevelled lip + buried skirt
        ab.add_quad(qo_top0, qo_top1, qi1, qi0, [(0, 0), (0.45, 0), (0.45, 0.16), (0, 0.16)], M_GRNC)
        ab.add_quad(qo_toe0, qo_toe1, qo_top1, qo_top0, [(0, 0), (0.45, 0), (0.45, 0.04), (0, 0.04)], M_GRNC)
        ab.add_quad(Vector((qo_toe0.x, qo_toe0.y, zb_c)), Vector((qo_toe1.x, qo_toe1.y, zb_c)), qo_toe1, qo_toe0,
                    [(0, 0), (0.45, 0), (0.45, 0.35), (0, 0.35)], M_JOINT)

        # Crisp 1.6 cm dark radial stone joint between every ~0.43 m curbstone segment!
        t_rad = Vector((-n0.y, n0.x, 0.0)) * 0.008
        j_in = qi0 + Vector((0, 0, 0.002))
        j_out = qo_top0 + Vector((0, 0, 0.002))
        ab.add_quad(j_out - t_rad, j_out + t_rad, j_in + t_rad, j_in - t_rad,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_JOINT)

        # Flush dark road asphalt gutter apron directly outside the curved SW curb (so curb meets dark asphalt!)
        w_asph = 2.45
        ax0_g, ay0_g = ox0 + n0.x * w_asph, oy0 + n0.y * w_asph
        ax1_g, ay1_g = ox1 + n1.x * w_asph, oy1 + n1.y * w_asph
        qa0 = Vector((ax0_g, ay0_g, rel_rd(ax0_g, ay0_g) + 0.009))
        qa1 = Vector((ax1_g, ay1_g, rel_rd(ax1_g, ay1_g) + 0.009))
        ab.add_quad(qa0, qa1, qo_toe1, qo_toe0,
                    [(ax0_g * 0.35, ay0_g * 0.35), (ax1_g * 0.35, ay1_g * 0.35),
                     (qo_toe1.x * 0.35, qo_toe1.y * 0.35), (qo_toe0.x * 0.35, qo_toe0.y * 0.35)], M_ASPH)

    # Short west curb end-return at (-9.60..-9.15, -0.80) transitioning cleanly into dark asphalt road
    p_wr0 = Vector((-9.60, cy_e, rel_apron(-9.60, cy_e)))
    p_wr1 = Vector((-9.15 - cw_e, cy_e, rel_apron(-9.15 - cw_e, cy_e)))
    p_wr2 = Vector((-9.15, cy_e - cw_e, rel_rd(-9.15, cy_e - cw_e) + 0.015))
    p_wr3 = Vector((-9.60, cy_e - cw_e, rel_rd(-9.60, cy_e - cw_e) + 0.015))
    ab.add_quad(p_wr3, p_wr2, p_wr1, p_wr0, [(0, 0), (0.5, 0), (0.5, 0.16), (0, 0.16)], M_GRNC)
    ab.add_quad(
        Vector((-9.60, -2.80, rel_rd(-9.60, -2.80) + 0.009)),
        Vector((-9.15, cy_e - cw_e - 0.14, rel_rd(-9.15, cy_e - cw_e - 0.14) + 0.013)),
        p_wr2, p_wr3,
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_ASPH,
    )

    # Flush dark cast-iron storm-drain grate (Gully) recessed cleanly in the dark asphalt gutter outside SW curb!
    ang_g = math.pi * 1.28
    ng_x = math.cos(ang_g) / rx_e
    ng_y = math.sin(ang_g) / ry_e
    ng_L = math.hypot(ng_x, ng_y)
    ng_x, ng_y = ng_x / ng_L, ng_y / ng_L
    gx_d = cx_e + rx_e * math.cos(ang_g) + ng_x * 0.34
    gy_d = cy_e + ry_e * math.sin(ang_g) + ng_y * 0.34
    gz_d = rel_rd(gx_d, gy_d) + 0.013
    yaw_g = math.atan2(ng_y, ng_x)
    ug = Vector((-ng_y, ng_x, 0.0))
    vg = Vector((ng_x, ng_y, 0.0))
    # Dark cast-iron outer frame recessed flush at asphalt level (+2 mm rim)
    ab.add_oriented_box(Vector((gx_d, gy_d, gz_d - 0.020)), Vector((0.46, 0.44, 0.044)), (0.0, 0.0, yaw_g), M_JOINT)
    p_gc = Vector((gx_d, gy_d, gz_d + 0.003))
    ab.add_quad(
        p_gc - ug * 0.20 - vg * 0.19, p_gc + ug * 0.20 - vg * 0.19,
        p_gc + ug * 0.20 + vg * 0.19, p_gc - ug * 0.20 + vg * 0.19,
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_GULLY,
    )

    # Rear granite Bogenpflaster path behind booth (extended west to bx=-9.60 & raised cleanly above rel_h!)
    bg_xs = [-9.60, -7.20, -4.50, -1.00, 3.00, 7.50, 12.50, 17.50]
    bg_ys = [3.10, 5.80, 8.60, 11.80]
    for ix in range(len(bg_xs) - 1):
        for iy in range(len(bg_ys) - 1):
            bx0, bx1 = bg_xs[ix], bg_xs[ix + 1]
            by0, by1 = bg_ys[iy], bg_ys[iy + 1]
            if bx0 > 7.0 and by0 < 5.6:
                continue
            z00 = max(rel_h(bx0, by0) + 0.052, rel_rd(bx0, by0) + 0.062)
            z10 = max(rel_h(bx1, by0) + 0.052, rel_rd(bx1, by0) + 0.062)
            z11 = max(rel_h(bx1, by1) + 0.052, rel_rd(bx1, by1) + 0.062)
            z01 = max(rel_h(bx0, by1) + 0.052, rel_rd(bx0, by1) + 0.062)
            ab.add_quad(Vector((bx0, by0, z00)), Vector((bx1, by0, z10)),
                        Vector((bx1, by1, z11)), Vector((bx0, by1, z01)),
                        [(bx0 * 0.42, by0 * 0.42), (bx1 * 0.42, by0 * 0.42),
                         (bx1 * 0.42, by1 * 0.42), (bx0 * 0.42, by1 * 0.42)], M_BOG)

    # ------------------------------------------------------------------
    # B. BOOTH SURROUNDINGS (PEDESTRIAN CONE STREETLAMPS, LATTICE GATE, PALISADEN & TRIMMED HEDGES)
    # ------------------------------------------------------------------
    # NW conical park luminaire near far-left margin w/ horizontal bracket arm extending to viewer's RIGHT
    # toward SE road corner so pole rises on the left and truncated cone sits cleanly inside top-left frame!
    add_kegelleuchte(-6.80, 2.55, arm_dx=0.07, arm_dy=-0.30, has_sign_plate=False)

    # Standalone White Illuminated City-Map / Info Showcase Pillar (Vitrine) + Slim Dark Post-Top Lamp
    # to the LEFT (West/NW) of Kundenzentrum (1:1 01_booth_nov2024_west.png!):
    # Placed at (bx=-4.58, by=+3.18) and (bx=-5.58, by=+4.02) on the NW paved apron (azimuth +36..+43 deg left
    # of narrow c3 camera axis so compare_03 2017 stays untouched while West approach & live game match 1:1!)
    vx_p, vy_p = -4.58, 3.18
    vz_p = rel_apron(vx_p, vy_p)
    vw_h = 0.44   # 0.88 m wide along Y (facing West -X & East +X!)
    vt_h = 0.095  # 0.19 m slim depth along X
    # Lower brushed silver-white metal plinth base (z = -0.15 .. +0.52 m) + upper white showcase frame (z = +0.52 .. +2.06 m)
    ab.add_box((vx_p - vt_h - 0.012, vy_p - vw_h - 0.012, vz_p - 0.18), (vx_p + vt_h + 0.012, vy_p + vw_h + 0.012, vz_p + 0.025), M_ANTH)
    ab.add_box((vx_p - vt_h, vy_p - vw_h, vz_p + 0.025), (vx_p + vt_h, vy_p + vw_h, vz_p + 0.52), M_VITWHT)
    ab.add_box((vx_p - vt_h - 0.008, vy_p - vw_h - 0.008, vz_p + 0.52), (vx_p + vt_h + 0.008, vy_p + vw_h + 0.008, vz_p + 2.06), M_VITWHT)
    ab.add_box((vx_p - vt_h - 0.016, vy_p - vw_h - 0.016, vz_p + 2.04), (vx_p + vt_h + 0.016, vy_p + vw_h + 0.016, vz_p + 2.085), M_ALU)
    # Illuminated backlit Stadtplan Baunatal / ZOB info display on both West (-X) & East (+X) faces + protective glass
    pb.add_uv_quad(ab, (vx_p - vt_h - 0.011, vy_p + vw_h - 0.055, vz_p + 0.57),
                   (vx_p - vt_h - 0.011, vy_p - vw_h + 0.055, vz_p + 0.57),
                   (vx_p - vt_h - 0.011, vy_p - vw_h + 0.055, vz_p + 1.99),
                   (vx_p - vt_h - 0.011, vy_p + vw_h - 0.055, vz_p + 1.99),
                   (0.006, 0.006, 0.494, 0.994), M_VITLED)
    pb.add_uv_quad(ab, (vx_p + vt_h + 0.011, vy_p - vw_h + 0.055, vz_p + 0.57),
                   (vx_p + vt_h + 0.011, vy_p + vw_h - 0.055, vz_p + 0.57),
                   (vx_p + vt_h + 0.011, vy_p + vw_h - 0.055, vz_p + 1.99),
                   (vx_p + vt_h + 0.011, vy_p - vw_h + 0.055, vz_p + 1.99),
                   (0.006, 0.006, 0.494, 0.994), M_VITLED)
    ab.add_quad(Vector((vx_p - vt_h - 0.015, vy_p + vw_h - 0.04, vz_p + 0.55)),
                Vector((vx_p - vt_h - 0.015, vy_p - vw_h + 0.04, vz_p + 0.55)),
                Vector((vx_p - vt_h - 0.015, vy_p - vw_h + 0.04, vz_p + 2.01)),
                Vector((vx_p - vt_h - 0.015, vy_p + vw_h - 0.04, vz_p + 2.01)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLS)

    # Slim Dark Post-Top Park Lamp just left (NW) of the illuminated showcase pillar (1:1 01_booth_nov2024_west.png!)
    plx_w, ply_w = -5.58, 4.02
    plz_w = rel_apron(plx_w, ply_w)
    pb.add_cyl_uv(ab, Vector((plx_w, ply_w, plz_w - 0.25)), Vector((plx_w, ply_w, plz_w + 3.18)), 0.046, 0.040, 10, M_ANTH)
    for dy_st in (-0.11, 0.11):
        pb.add_cyl_uv(ab, Vector((plx_w, ply_w + dy_st * 0.35, plz_w + 3.14)),
                      Vector((plx_w, ply_w + dy_st, plz_w + 3.42)), 0.014, 0.012, 6, M_ANTH)
    # Sleek flat conical dark post-top hood + warm LED diffuser ring underneath
    pb.add_lathe_revolve(ab, Vector((plx_w, ply_w, plz_w + 3.40)), Vector((0, 0, 1)), [
        (0.000, 0.000), (0.165, 0.004), (0.235, 0.020), (0.240, 0.042), (0.095, 0.088), (0.000, 0.095),
    ], 16, M_ANTH, u_rep=1.0, smooth=True)
    pb.add_cyl_uv(ab, Vector((plx_w, ply_w, plz_w + 3.35)), Vector((plx_w, ply_w, plz_w + 3.405)), 0.068, 0.135, 12, M_LED)

    # East sidewalk Kegelleuchte lampposts (1:1 03_booth_closeup_se.png right!)
    add_kegelleuchte(8.8, by_curb(8.8) + 2.20, arm_dx=0.0, arm_dy=-0.28, has_sign_plate=True)
    add_kegelleuchte(24.5, by_curb(24.5) + 2.20, arm_dx=0.0, arm_dy=-0.28, has_sign_plate=False)
    add_kegelleuchte(42.0, by_curb(42.0) + 2.20, arm_dx=0.0, arm_dy=-0.28, has_sign_plate=False)

    # Low black metal picket railings & east lattice gate beside booth
    for (fx0, fy0, fx1, fy1) in [(-4.85, 2.08, -3.86, 2.08), (3.85, -1.78, 4.78, -1.78), (4.78, -1.78, 4.78, 1.45)]:
        fz0 = rel_apron(0.5 * (fx0 + fx1), 0.5 * (fy0 + fy1))
        pb.add_cyl_uv(ab, Vector((fx0, fy0, fz0 - 0.16)), Vector((fx0, fy0, fz0 + 1.00)), 0.024, 0.024, 6, M_ANTH)
        pb.add_cyl_uv(ab, Vector((fx1, fy1, fz0 - 0.16)), Vector((fx1, fy1, fz0 + 1.00)), 0.024, 0.024, 6, M_ANTH)
        for zh_r in (0.14, 0.56, 0.96):
            pb.add_cyl_uv(ab, Vector((fx0, fy0, fz0 + zh_r)), Vector((fx1, fy1, fz0 + zh_r)), 0.016, 0.016, 6, M_ANTH)
        seg_l = math.hypot(fx1 - fx0, fy1 - fy0)
        n_pick = max(3, int(round(seg_l / 0.14)))
        for pi in range(1, n_pick):
            tp = pi / float(n_pick)
            px_p = fx0 + (fx1 - fx0) * tp
            py_p = fy0 + (fy1 - fy0) * tp
            pb.add_cyl_uv(ab, Vector((px_p, py_p, fz0 + 0.14)), Vector((px_p, py_p, fz0 + 0.96)), 0.010, 0.010, 5, M_ANTH)

    # Betonpalisaden along East sidewalk (bx = 4.75 .. 50.0)
    px_pal = 4.75
    while px_pal <= 50.0:
        py_pal = by_curb(px_pal) + 2.48
        pz_pal = rel_sw_east(px_pal, py_pal)
        pb.add_cyl_uv(ab, Vector((px_pal, py_pal, pz_pal - 0.25)), Vector((px_pal, py_pal, pz_pal + 0.44)),
                      0.078, 0.074, 8, M_PLNT, u_rep=1.0, v_scale=1.0)
        px_pal += 0.185

    # Low 0.85 m organic brownish-olive foreground shrub cluster right behind the NW lamp pole at far-left base
    # of pavilion (by >= 1.38, bx <= -4.32 so post waste bin, black Rohrbuegel hoop & open glass door stay 100% clear!)
    sh_poly_xy = [(-6.62, 2.15), (-5.55, 1.55), (-4.32, 1.36), (-4.18, 1.98), (-4.18, 3.12), (-6.62, 3.12)]
    sh_pts3d = [Vector((px, py, rel_apron(px, py) + 0.014)) for px, py in sh_poly_xy]
    sh_uvs = [(px * 0.6, py * 0.6) for px, py in sh_poly_xy]
    ab.add_poly(sh_pts3d, sh_uvs, M_MULCH)
    # Curved/segmented stone border curb edging the foreground corner shrub bed on herringbone apron (compare_03 bottom-left)
    sh_rim = [(-6.62, 2.15), (-5.55, 1.55), (-4.32, 1.36), (-4.18, 1.98)]
    for ri_s in range(len(sh_rim) - 1):
        rx0_s, ry0_s = sh_rim[ri_s]
        rx1_s, ry1_s = sh_rim[ri_s + 1]
        rmx, rmy = 0.5 * (rx0_s + rx1_s), 0.5 * (ry0_s + ry1_s)
        rz_s = rel_apron(rmx, rmy)
        seg_l_s = math.hypot(rx1_s - rx0_s, ry1_s - ry0_s)
        seg_yaw_s = math.atan2(ry1_s - ry0_s, rx1_s - rx0_s)
        ab.add_oriented_box(Vector((rmx, rmy, rz_s + 0.005)), Vector((seg_l_s + 0.06, 0.11, 0.075)),
                            (0.0, 0.0, seg_yaw_s), M_GRNC)
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (-6.42, 2.38), (-4.48, 1.54), rel_apron,
        width=0.84, height=0.85, core_mat_idx=M_HCORE, leaf_mat_idx=M_HOLIVE, seed=5309, leaf_card_size=0.35,
    )
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (-6.25, 2.74), (-4.42, 2.32), rel_apron,
        width=0.82, height=0.85, core_mat_idx=M_HCORE, leaf_mat_idx=M_HOLIVE, seed=5319, leaf_card_size=0.35,
    )
    # Background trimmed Formhecke hedges cleanly behind booth & east palisades (set back to by >= 3.65!)
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (-6.75, 3.85), (-6.75, 8.65), rel_h,
        width=1.75, height=1.18, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=5302, leaf_card_size=0.46,
    )
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (-5.10, 4.05), (4.75, 4.05), rel_h,
        width=2.10, height=1.28, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=5303, leaf_card_size=0.48,
    )
    east_xs = [4.90, 12.2, 19.6, 27.0, 34.4, 41.8, 49.2]
    for ei in range(len(east_xs) - 1):
        ex0, ex1 = east_xs[ei], east_xs[ei + 1]
        ey0_a, ey0_b = by_curb(ex0) + 2.66, by_curb(ex1) + 2.66
        ez_a, ez_b = rel_sw_east(ex0, ey0_a), rel_sw_east(ex1, ey0_b)
        ab.add_quad(Vector((ex0, ey0_a - 0.14, ez_a + 0.03)), Vector((ex1, ey0_b - 0.14, ez_b + 0.03)),
                    Vector((ex1, ey0_b + 1.85, ez_b + 0.03)), Vector((ex0, ey0_a + 1.85, ez_a + 0.03)),
                    [(0, 0), (2, 0), (2, 1), (0, 1)], M_MULCH)
        z5h.add_organic_trimmed_hedge_full(
            ab.bm, ab.uv, (ex0 + 0.05, ey0_a + 0.78), (ex1 - 0.05, ey0_b + 0.78), rel_sw_east,
            width=1.42, height=1.20, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=5310 + ei, leaf_card_size=0.48,
        )

    # ------------------------------------------------------------------
    # C. 1:1 KUNDENZENTRUM HLB PAVILION (Comments #17, #18 & #19!)
    #    - Low 4.5 cm recessed weathered dark-grey base sill + crisp 4.8 cm satin-aluminum bottom rail
    #      flush with herringbone pavers; ONLY SW & NW vertical galvanized H-columns sit on discrete
    #      square 0.28 x 0.28 x 0.085 m concrete/galvanized footing pads!
    #    - True 3D flanged galvanized HEA H/I-beam vertical columns (front flange, recessed dark web
    #      channel, back flange, bolted baseplates & top connection gussets) at NW & SW portal posts!
    #    - Detailed 3D horizontal dark-anthracite steel channel/H-girder beneath the 4 cantilevered
    #      flanged galvanized roof I-beams + recessed dark soffit band + crisp dark steel clerestory frame!
    #    - 90-deg rotated narrow-profile black tubular hoop & darker blue-grey post waste bin w/ slanted
    #      dark top opening tucked against West flange of NW H-beam!
    #    - Detailed 85-deg inward-opened dark-framed glass door leaf inside open foyer w/ stainless
    #      vertical pull bar & overhead silver hydraulic door-closer box + articulated arm!
    # ------------------------------------------------------------------
    kx0, kx1 = -3.80, 3.80
    ky0, ky1 = -2.18, 1.92
    y_door_r = 0.04
    y_door_l = 1.04
    z_fl = max(rel_apron(x, y) for x in (kx0, 0.0, kx1) for y in (ky0, 0.0, ky1)) + 0.006
    kz_glass_top = z_fl + 2.95
    kz_roof_top = z_fl + 3.025

    # 1. Buried foundation skirt + low 4.4 cm neutral grey concrete perimeter plinth along South/East walls (#24!)
    ab.add_box((kx0 + 0.018, ky0 + 0.018, z_fl - 0.55), (kx1 - 0.018, y_door_r, z_fl + 0.044), M_SILL, skip_faces=("bottom",))
    ab.add_box((kx0 + 0.018, y_door_l, z_fl - 0.55), (kx1 - 0.018, ky1 - 0.018, z_fl + 0.044), M_SILL, skip_faces=("bottom",))
    ab.add_box((kx0 - 0.008, ky0 - 0.024, z_fl - 0.35), (kx1 + 0.024, ky0 + 0.045, z_fl + 0.046), M_PLNT, skip_faces=("bottom",))
    ab.add_box((kx1 - 0.045, ky0 - 0.024, z_fl - 0.35), (kx1 + 0.024, ky1 + 0.024, z_fl + 0.046), M_PLNT, skip_faces=("bottom",))
    ab.add_box((kx0 + 0.05, y_door_r, z_fl - 0.55), (kx1 - 0.018, y_door_l, z_fl + 0.014), M_JOINT, skip_faces=("bottom",))
    # Authentic stoneware interior tile floor + warm suspended acoustic ceiling panels (z_fl + 2.48 m)
    ab.add_box((kx0 + 0.02, ky0 + 0.04, z_fl + 0.010), (kx1 - 0.04, ky1 - 0.04, z_fl + 0.048), M_IFLOOR)
    ab.add_box((kx0 + 0.08, ky0 + 0.08, z_fl + 2.48), (kx1 - 0.08, ky1 - 0.08, z_fl + 2.54), M_IWALL)
    # 4 warm recessed LED ceiling light panels + dark acoustic ceiling grid strips
    for lx_c in (-2.05, 0.25, 2.35):
        ab.add_box((lx_c - 0.03, ky0 + 0.10, z_fl + 2.468), (lx_c + 0.03, ky1 - 0.10, z_fl + 2.482), M_ANTH)
    for lx_l, ly_l in ((-2.15, -0.85), (-0.45, -0.85), (1.35, -0.85), (-0.85, 0.85)):
        ab.add_box((lx_l - 0.42, ly_l - 0.22, z_fl + 2.465), (lx_l + 0.42, ly_l + 0.22, z_fl + 2.482), M_LED)
    # Local dark sun-control valence strictly 0.22 m behind Row 4 West 'Kundenzentrum HLB' lettering (z=1.76..2.22, y=ky0+0.12..-0.02)
    # so white cut-vinyl #30 stays razor-legible while the entire lower 0.06..1.76 m & clerestory stay 100% see-through!
    ab.add_box((kx0 + 0.20, ky0 + 0.12, z_fl + 1.76), (kx0 + 0.24, y_door_r - 0.02, z_fl + 2.22), M_ANTH)

    # 2. Comment #28: Crisp 8.2 cm satin-silver aluminum roof coping edge w/ subtle dark drip-reveal line!
    ab.add_box((kx0 + 0.03, ky0 + 0.03, kz_glass_top - 0.06), (kx1 - 0.03, ky1 - 0.03, kz_glass_top), M_IWALL)
    ab.add_box((kx0 - 0.044, ky0 - 0.044, kz_glass_top - 0.014), (kx1 + 0.044, ky1 + 0.044, kz_glass_top), M_ANTH)
    ab.add_box((kx0 - 0.058, ky0 - 0.058, kz_glass_top), (kx1 + 0.058, ky1 + 0.058, kz_roof_top), M_ALU)
    ab.add_box((kx0 - 0.062, ky0 - 0.062, kz_roof_top - 0.010), (kx1 + 0.062, ky1 + 0.062, kz_roof_top + 0.003), M_ANTH)
    ab.add_quad(Vector((kx0 + 0.04, ky0 + 0.04, kz_roof_top + 0.003)), Vector((kx1 - 0.04, ky0 + 0.04, kz_roof_top + 0.003)),
                Vector((kx1 - 0.04, ky1 - 0.04, kz_roof_top + 0.003)), Vector((kx0 + 0.04, ky1 - 0.04, kz_roof_top + 0.003)),
                [(0, 0), (2.5, 0), (2.5, 1.5), (0, 1.5)], M_RTOP)
    for (cx_p, cy_p) in ((kx0, ky0), (kx0, ky1), (kx1, ky0), (kx1, ky1)):
        ab.add_box((cx_p - 0.044, cy_p - 0.044, z_fl + 0.044), (cx_p + 0.044, cy_p + 0.044, kz_glass_top), M_ALU)

    # 3. FULL 3D INTERIOR OF KUNDENZENTRUM (1:1 01_booth_nov2024_west.png & 02_booth_closeup_sw.png!):
    #    - Warm rear & NE service wall w/ large colorful NVV Liniennetz wall route map posters (visible from West & South!)
    #    - Curved brushed-silver horizontal-slat customer service counter desk + warm oak counter top + 2 monitors + chairs
    #    - Brochure rack & blue foyer counter glimpsed inside doorway, w/ non-glaring dark foyer shadow partition (#26!)
    ab.add_box((kx0 + 1.55, ky1 - 0.18, z_fl + 0.048), (kx1 - 0.06, ky1 - 0.05, z_fl + 2.48), M_IWALL)
    ab.add_box((1.35, 0.28, z_fl + 0.048), (1.52, ky1 - 0.16, z_fl + 2.48), M_IWALL)
    ab.add_box((1.35, 0.28, z_fl + 0.048), (kx1 - 0.08, 0.42, z_fl + 2.48), M_IWALL)
    # Large NVV Route Network Map Poster on interior West-facing service wall (x = 1.335, clearly seen through West glass!)
    ab.add_box((1.32, 0.44, z_fl + 1.06), (1.35, 1.72, z_fl + 2.04), M_ANTH)
    pb.add_uv_quad(ab, (1.314, 1.69, z_fl + 1.09), (1.314, 0.47, z_fl + 1.09),
                   (1.314, 0.47, z_fl + 2.01), (1.314, 1.69, z_fl + 2.01),
                   (0.506, 0.506, 0.994, 0.994), M_IATL)
    # Second NVV Route Map Poster on North wall facing South glass (y = ky1 - 0.19) + blue NVV brand stripe
    ab.add_box((-1.35, ky1 - 0.20, z_fl + 1.08), (0.35, ky1 - 0.17, z_fl + 2.04), M_ANTH)
    pb.add_uv_quad(ab, (-1.31, ky1 - 0.205, z_fl + 1.11), (0.31, ky1 - 0.205, z_fl + 1.11),
                   (0.31, ky1 - 0.205, z_fl + 2.01), (-1.31, ky1 - 0.205, z_fl + 2.01),
                   (0.506, 0.506, 0.994, 0.994), M_IATL)
    ab.add_box((-1.35, ky1 - 0.20, z_fl + 2.10), (1.25, ky1 - 0.17, z_fl + 2.28), M_MBLUE)

    # Curved 7-segment brushed-silver horizontal-slat Customer Service Counter Desk (1:1 01_booth_nov2024_west.png!)
    dcx, dcy = -0.35, -0.38
    r_out, r_in = 1.52, 0.98
    n_cseg = 7
    for si_d in range(n_cseg):
        a0_d = math.radians(118.0 + (134.0 * si_d / float(n_cseg)))
        a1_d = math.radians(118.0 + (134.0 * (si_d + 1) / float(n_cseg)))
        ox0_d, oy0_d = dcx + r_out * math.cos(a0_d), dcy + r_out * math.sin(a0_d)
        ox1_d, oy1_d = dcx + r_out * math.cos(a1_d), dcy + r_out * math.sin(a1_d)
        ix0_d, iy0_d = dcx + r_in * math.cos(a0_d), dcy + r_in * math.sin(a0_d)
        ix1_d, iy1_d = dcx + r_in * math.cos(a1_d), dcy + r_in * math.sin(a1_d)
        # Recessed royal-blue kick-plinth (0.048 .. 0.18 m)
        ab.add_quad(Vector((ox0_d, oy0_d, z_fl + 0.048)), Vector((ox1_d, oy1_d, z_fl + 0.048)),
                    Vector((ox1_d, oy1_d, z_fl + 0.18)), Vector((ox0_d, oy0_d, z_fl + 0.18)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_CBLUE)
        # Brushed horizontal silver-slat curved front fascia (0.18 .. 0.98 m -> unmistakable through West glazing!)
        pb.add_uv_quad(ab, (ox0_d, oy0_d, z_fl + 0.18), (ox1_d, oy1_d, z_fl + 0.18),
                       (ox1_d, oy1_d, z_fl + 0.98), (ox0_d, oy0_d, z_fl + 0.98),
                       (0.506, 0.256, 0.994, 0.494), M_IATL)
        # Inner desk back wall & warm oak overhanging counter top (0.98 .. 1.04 m)
        ab.add_quad(Vector((ix1_d, iy1_d, z_fl + 0.048)), Vector((ix0_d, iy0_d, z_fl + 0.048)),
                    Vector((ix0_d, iy0_d, z_fl + 0.98)), Vector((ix1_d, iy1_d, z_fl + 0.98)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_IWALL)
        tx0_d, ty0_d = dcx + (r_out + 0.06) * math.cos(a0_d), dcy + (r_out + 0.06) * math.sin(a0_d)
        tx1_d, ty1_d = dcx + (r_out + 0.06) * math.cos(a1_d), dcy + (r_out + 0.06) * math.sin(a1_d)
        ab.add_quad(Vector((tx0_d, ty0_d, z_fl + 1.04)), Vector((tx1_d, ty1_d, z_fl + 1.04)),
                    Vector((ix1_d, iy1_d, z_fl + 1.04)), Vector((ix0_d, iy0_d, z_fl + 1.04)),
                    [(0, 0), (0.8, 0), (0.8, 0.5), (0, 0.5)], M_IWOOD)
        ab.add_quad(Vector((tx0_d, ty0_d, z_fl + 0.98)), Vector((tx1_d, ty1_d, z_fl + 0.98)),
                    Vector((tx1_d, ty1_d, z_fl + 1.04)), Vector((tx0_d, ty0_d, z_fl + 1.04)),
                    [(0, 0), (0.8, 0), (0.8, 0.1), (0, 0.1)], M_IWOOD)
    # 2 desktop LCD monitors, ticket printer & staff chairs behind curved service counter
    for am_deg in (158.0, 212.0):
        amr = math.radians(am_deg)
        mx_d, my_d = dcx + 1.18 * math.cos(amr), dcy + 1.18 * math.sin(amr)
        ab.add_oriented_box(Vector((mx_d, my_d, z_fl + 1.24)), Vector((0.06, 0.48, 0.32)), (0.0, 0.0, amr), M_ANTH)
        ab.add_cyl(Vector((mx_d, my_d, z_fl + 1.04)), Vector((mx_d, my_d, z_fl + 1.12)), 0.024, 0.024, 6, M_ALU)
        cx_ch, cy_ch = dcx + 0.42 * math.cos(amr), dcy + 0.42 * math.sin(amr)
        ab.add_cyl(Vector((cx_ch, cy_ch, z_fl + 0.05)), Vector((cx_ch, cy_ch, z_fl + 0.48)), 0.035, 0.035, 6, M_ANTH)
        ab.add_box((cx_ch - 0.22, cy_ch - 0.22, z_fl + 0.48), (cx_ch + 0.22, cy_ch + 0.22, z_fl + 0.55), M_ANTH)
        ab.add_oriented_box(Vector((cx_ch + 0.18 * math.cos(amr + math.pi), cy_ch + 0.18 * math.sin(amr + math.pi), z_fl + 0.80)),
                            Vector((0.07, 0.40, 0.48)), (0.0, 0.0, amr), M_ANTH)
    # Brochure & timetable leaflet stand near SE window
    ab.add_box((1.55, -1.65, z_fl + 0.048), (2.15, -1.32, z_fl + 1.48), M_ALU)
    ab.add_box((1.52, -1.62, z_fl + 0.65), (2.12, -1.35, z_fl + 1.42), M_MBLUE)

    # Foyer entrance zone (#26): matte shaded vestibule back-baffle + royal-blue foyer side counter
    ab.add_box((kx0 + 0.03, ky1 - 0.14, z_fl + 0.048), (kx0 + 1.56, ky1 - 0.04, z_fl + 2.48), M_IDARK)
    ab.add_box((kx0 + 1.46, 0.06, z_fl + 0.048), (kx0 + 1.58, ky1 - 0.12, z_fl + 2.48), M_IDARK)
    ab.add_box((kx0 + 0.56, 0.60, z_fl + 0.048), (kx0 + 1.42, 1.68, z_fl + 0.99), M_CBLUE)
    ab.add_box((kx0 + 0.53, 0.57, z_fl + 0.99), (kx0 + 1.45, 1.71, z_fl + 1.035), M_IWOOD)
    ab.add_quad(
        Vector((kx0 + 0.552, 0.96, z_fl + 0.56)), Vector((kx0 + 0.552, 0.72, z_fl + 0.56)),
        Vector((kx0 + 0.552, 0.72, z_fl + 0.90)), Vector((kx0 + 0.552, 0.96, z_fl + 0.90)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_PAPER,
    )

    # 4. Comments #24, #27 & #28: Low Flat Neutral-Grey Concrete Plinth Tongue (#24, 4.6 cm low profile!),
    #    3D Flanged Galvanized H-Columns, Horizontal Dark-Steel Portal Girder & Crisp Galvanized Canopy (#27)!
    z_canopy_beam = z_fl + 2.33

    def add_flanged_galv_h_column(cx, cy, z_pad_top, z_col_top):
        # Comment #24: Low flat 4.6 cm neutral-grey concrete plinth tongue w/ dark perimeter joint line
        ab.add_box((cx - 0.145, cy - 0.185, z_fl - 0.28), (kx0 + 0.28, cy + 0.165, z_fl + 0.012), M_JOINT, skip_faces=("bottom",))
        ab.add_box((cx - 0.138, cy - 0.178, z_fl + 0.010), (kx0 + 0.27, cy + 0.158, z_pad_top), M_PLNT)
        zb0 = z_pad_top
        zb1 = z_pad_top + 0.008
        ab.add_box((cx - 0.094, cy - 0.094, zb0), (cx + 0.094, cy + 0.094, zb1), M_SILV)
        ab.add_box((cx - 0.078, cy - 0.074, zb1), (cx - 0.060, cy + 0.074, z_col_top), M_SILV)
        ab.add_box((cx + 0.060, cy - 0.074, zb1), (cx + 0.078, cy + 0.074, z_col_top), M_SILV)
        ab.add_box((cx - 0.060, cy - 0.011, zb1), (cx + 0.060, cy + 0.011, z_col_top), M_GWEB)
        ab.add_box((cx - 0.060, cy - 0.070, zb1), (cx - 0.054, cy + 0.070, z_col_top), M_GWEB)
        ab.add_box((cx + 0.054, cy - 0.070, zb1), (cx + 0.060, cy + 0.070, z_col_top), M_GWEB)
        ab.add_box((cx - 0.084, cy - 0.082, z_col_top - 0.016), (cx + 0.084, cy + 0.082, z_col_top + 0.004), M_SILV)
        for z_tie in (zb1 + 0.08, z_col_top - 0.10):
            ab.add_box((cx + 0.076, cy - 0.038, z_tie), (kx0 + 0.02, cy + 0.038, z_tie + 0.070), M_ANTH)

    col_cx = kx0 - 0.168
    add_flanged_galv_h_column(col_cx, ky0 - 0.02, z_fl + 0.046, z_canopy_beam - 0.072)
    add_flanged_galv_h_column(col_cx, y_door_l + 0.05, z_fl + 0.046, z_canopy_beam - 0.072)

    gy0, gy1 = ky0 - 0.11, y_door_l + 0.15
    ab.add_box((kx0 - 0.255, gy0, z_canopy_beam + 0.056), (kx0 + 0.035, gy1, z_canopy_beam + 0.082), M_ANTH)
    ab.add_box((kx0 - 0.255, gy0, z_canopy_beam - 0.074), (kx0 + 0.035, gy1, z_canopy_beam - 0.048), M_ANTH)
    ab.add_box((kx0 - 0.198, gy0 + 0.012, z_canopy_beam - 0.048), (kx0 - 0.015, gy1 - 0.012, z_canopy_beam + 0.056), M_IDARK)
    for sy_rib in (gy0 + 0.008, ky0 - 0.02, -1.08, 0.02, y_door_l + 0.05, gy1 - 0.008):
        ab.add_box((kx0 - 0.252, sy_rib - 0.009, z_canopy_beam - 0.050), (kx0 - 0.018, sy_rib + 0.009, z_canopy_beam + 0.058), M_ANTH)
    ab.add_box((kx0 - 0.242, gy0 + 0.02, z_canopy_beam - 0.082), (kx0 + 0.02, gy1 - 0.02, z_canopy_beam - 0.072), M_IDARK)
    # Dark flat lintel drip overhang across Left Glazed Bay at z_canopy_beam (#28: 1:1 zoom_real_c3_booth.png top-left!)
    ab.add_box((kx0 - 0.22, gy1, z_canopy_beam - 0.045), (kx0 + 0.02, ky1 + 0.04, z_canopy_beam + 0.022), M_ANTH)

    # Comment #27: Slim 3.6 cm Mottled Hot-Dip Galvanized Cassette Panels (1.10 m projection, slight -1.1 deg pitch
    # so mottled underside & 4 deep 10.5 cm cantilevered steel I-beams match zoom_real_c3_booth.png 1:1!)
    outrigger_ys = [ky0 - 0.02, -1.08, 0.02, y_door_l + 0.05]
    pitch_can = math.radians(-1.1)
    can_len = 1.08
    x_can_mid = kx0 - 0.04 - can_len * 0.5
    for oy_b in outrigger_ys:
        ab.add_oriented_box(Vector((x_can_mid + 0.03, oy_b, z_canopy_beam + 0.042)), Vector((can_len - 0.06, 0.018, 0.096)),
                            (0.0, pitch_can, 0.0), M_GWEB)
        ab.add_oriented_box(Vector((x_can_mid + 0.03, oy_b, z_canopy_beam + 0.092)), Vector((can_len - 0.05, 0.088, 0.013)),
                            (0.0, pitch_can, 0.0), M_SILV)
        ab.add_oriented_box(Vector((x_can_mid + 0.03, oy_b, z_canopy_beam - 0.006)), Vector((can_len - 0.06, 0.084, 0.013)),
                            (0.0, pitch_can, 0.0), M_SILV)
    for bi_c in range(len(outrigger_ys) - 1):
        ya_c = (outrigger_ys[bi_c] - 0.056) if bi_c == 0 else (outrigger_ys[bi_c] + 0.006)
        yb_c = (outrigger_ys[bi_c + 1] + 0.056) if bi_c == len(outrigger_ys) - 2 else (outrigger_ys[bi_c + 1] - 0.006)
        yc_m = 0.5 * (ya_c + yb_c)
        bw_c = yb_c - ya_c
        ab.add_oriented_box(Vector((x_can_mid, yc_m, z_canopy_beam + 0.116)), Vector((can_len, bw_c, 0.036)),
                            (0.0, pitch_can, 0.0), M_CGLS)

    # Comment #26 + User Z5-03 fix: Inverted-U dark-grey tubular arch rotated 90 deg around Z so its
    # arch plane runs along X (perpendicular to West facade / nearly edge-on to c3 camera), tucked
    # tight beside the NW H-column, w/ slimmer cool matte slate-grey sheet-metal bin body mounted
    # toward doorway (-Y / right in c3) side of the hoop w/ dark charcoal stepped/sloped top hood cap.
    hx_bin, hy_bin = col_cx - 0.205, y_door_l + 0.025
    r_hoop = 0.092
    z_hoop_leg_top = z_fl + 1.095
    for dx_h in (-r_hoop, r_hoop):
        pb.add_cyl_uv(ab, Vector((hx_bin + dx_h, hy_bin, z_fl - 0.05)),
                      Vector((hx_bin + dx_h, hy_bin, z_hoop_leg_top)), 0.015, 0.015, 8, M_ANTH)
    pb.add_cyl_uv(ab, Vector((hx_bin - r_hoop, hy_bin, z_fl + 0.76)),
                  Vector((hx_bin + r_hoop, hy_bin, z_fl + 0.76)), 0.012, 0.012, 6, M_ANTH)
    n_hoop = 10
    for hi in range(n_hoop):
        a0 = math.pi * (hi / float(n_hoop))
        a1 = math.pi * ((hi + 1) / float(n_hoop))
        p_h0 = Vector((hx_bin - r_hoop * math.cos(a0), hy_bin, z_hoop_leg_top + r_hoop * math.sin(a0)))
        p_h1 = Vector((hx_bin - r_hoop * math.cos(a1), hy_bin, z_hoop_leg_top + r_hoop * math.sin(a1)))
        pb.add_cyl_uv(ab, p_h0, p_h1, 0.015, 0.015, 8, M_ANTH)
    # Slimmer cool matte slate-grey box body mounted cleanly on doorway (-Y / right) side of hoop
    bx0_b, bx1_b = hx_bin - 0.058, hx_bin + 0.064
    by0_b, by1_b = hy_bin - 0.178, hy_bin - 0.010
    ab.add_box((bx0_b, by0_b, z_fl + 0.72), (bx1_b, by1_b, z_fl + 1.08), M_BIN)
    # Dark recessed opening slots under hood cap on West/top & doorway-facing (-Y) edge
    ab.add_box((bx0_b - 0.004, by0_b + 0.010, z_fl + 1.035), (bx0_b + 0.024, by1_b - 0.010, z_fl + 1.072), M_IDARK)
    ab.add_box((bx0_b + 0.008, by0_b - 0.004, z_fl + 1.035), (bx1_b - 0.008, by0_b + 0.026, z_fl + 1.072), M_IDARK)
    # Dark charcoal stepped collar + slightly sloped overhanging rain hood cap (all dark anthracite)
    ab.add_box((bx0_b - 0.005, by0_b - 0.006, z_fl + 1.080), (bx1_b + 0.005, by1_b + 0.005, z_fl + 1.095), M_ANTH)
    p_bt0 = Vector((bx0_b - 0.012, by0_b - 0.018, z_fl + 1.095))
    p_bt1 = Vector((bx1_b + 0.010, by0_b - 0.018, z_fl + 1.095))
    p_bt2 = Vector((bx1_b + 0.010, by1_b + 0.010, z_fl + 1.120))
    p_bt3 = Vector((bx0_b - 0.012, by1_b + 0.010, z_fl + 1.120))
    # Sloped dark charcoal top cap + all 4 side faces + underside (M_ANTH only, zero bright silver!)
    ab.add_quad(p_bt0, p_bt1, p_bt2, p_bt3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_ANTH)
    ab.add_quad(p_bt3, p_bt2, p_bt1, p_bt0, [(0, 0), (1, 0), (1, 1), (0, 1)], M_ANTH)
    ab.add_box((bx0_b - 0.012, by0_b - 0.018, z_fl + 1.095), (bx1_b + 0.010, by1_b + 0.010, z_fl + 1.125), M_ANTH)
    # White horizontal icon bar on West cheek of box (facing camera)
    ab.add_quad(
        Vector((bx0_b - 0.003, by0_b + 0.022, z_fl + 0.875)), Vector((bx0_b - 0.003, by1_b - 0.022, z_fl + 0.875)),
        Vector((bx0_b - 0.003, by1_b - 0.022, z_fl + 0.889)), Vector((bx0_b - 0.003, by0_b + 0.022, z_fl + 0.889)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_PAPER,
    )

    # 5. Comment #28: Uniform Crisp Satin-Silver Aluminum Curtain-Wall Grid (All 5 Rows incl. Clerestory!)
    h_rails_low = [0.069, 0.62, 1.17, 1.72, 2.24]

    # 5A. South Curtain Wall (5 columns x 5 rows, blinds inside lower rows, NVV + Kundenzentrum HLB in top row)
    s_mull_xs = [kx0 + (kx1 - kx0) * (k / 5.0) for k in range(6)]
    for xm in s_mull_xs:
        ab.add_box((xm - 0.025, ky0 - 0.036, z_fl + 0.045), (xm + 0.025, ky0 + 0.036, kz_glass_top), M_ALU)
    for hr in h_rails_low + [2.36]:
        ab.add_box((kx0, ky0 - 0.035, z_fl + hr - 0.023), (kx1, ky0 + 0.035, z_fl + hr + 0.023), M_ALU)
    ab.add_quad(Vector((kx0 + 0.03, ky0, z_fl + 0.06)), Vector((kx1 - 0.03, ky0, z_fl + 0.06)),
                Vector((kx1 - 0.03, ky0, kz_glass_top)), Vector((kx0 + 0.03, ky0, kz_glass_top)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLS)
    # Open-state upper half blinds on South Curtain Wall (z = 1.68..2.20 m only) so lower 0.06..1.68 m stays see-through!
    for bi_s in range(5):
        bx_a, bx_b = s_mull_xs[bi_s] + 0.05, s_mull_xs[bi_s + 1] - 0.05
        z_bl = z_fl + 2.18
        while z_bl >= z_fl + 1.68:
            ab.add_box((bx_a, ky0 + 0.05, z_bl - 0.014), (bx_b, ky0 + 0.085, z_bl), M_ANTH)
            z_bl -= 0.14
        # Royal-blue lower glass manifestation safety band across bottom South panes (01_booth_nov2024_west.png!)
        ab.add_box((bx_a - 0.01, ky0 + 0.008, z_fl + 0.19), (bx_b + 0.01, ky0 + 0.018, z_fl + 0.265), M_MBLUE)
    # South top clerestory: [2-arrow NVV logo] + 'Kundenzentrum HLB' (03_booth_closeup_se.png!)
    pb.add_uv_quad(ab, (kx0 + 0.26, ky0 - 0.008, z_fl + 2.48), (kx0 + 1.18, ky0 - 0.008, z_fl + 2.48),
                   (kx0 + 1.18, ky0 - 0.008, z_fl + 2.82), (kx0 + 0.26, ky0 - 0.008, z_fl + 2.82),
                   (0.039, 0.016, 0.445, 0.273), M_KZSG)
    pb.add_uv_quad(ab, (kx0 + 1.48, ky0 - 0.008, z_fl + 2.45), (kx1 - 0.14, ky0 - 0.008, z_fl + 2.45),
                   (kx1 - 0.14, ky0 - 0.008, z_fl + 2.85), (kx0 + 1.48, ky0 - 0.008, z_fl + 2.85),
                   (0.00, 0.664, 1.00, 0.992), M_KZSG)

    # 5B. West Curtain Wall (#28: continuous satin-silver aluminum vertical mullions right up to slim silver roof rim!)
    w_mull_ys = [ky0, -1.78, -0.88, y_door_r, y_door_l, ky1]
    for ym in w_mull_ys:
        m_low = M_ANTH if ym in (y_door_r, y_door_l) else M_ALU
        ab.add_box((kx0 - 0.036, ym - 0.025, z_fl + 0.045), (kx0 + 0.036, ym + 0.025, z_canopy_beam - 0.052), m_low)
        # Upper clerestory vertical satin-silver aluminum mullions (#28: 1:1 zoom_real_c3_booth.png!)
        ab.add_box((kx0 - 0.038, ym - 0.025, z_canopy_beam + 0.065), (kx0 + 0.036, ym + 0.025, kz_glass_top + 0.004), M_ALU)
    # Left Glazed Bay (y_door_l .. ky1) has slim satin-silver horizontal transom rail at clerestory base (#28!)
    ab.add_box((kx0 - 0.036, gy1, z_canopy_beam - 0.024), (kx0 + 0.036, ky1, z_canopy_beam + 0.024), M_ALU)

    for hr in h_rails_low:
        ab.add_box((kx0 - 0.035, ky0, z_fl + hr - 0.023), (kx0 + 0.035, y_door_r, z_fl + hr + 0.023), M_ALU)
        if hr < 2.15:
            ab.add_box((kx0 - 0.035, y_door_l, z_fl + hr - 0.023), (kx0 + 0.035, ky1, z_fl + hr + 0.023), M_ALU)

    # Glass panes: Right 3-col grid, Left glazed bay, & Top clerestory over doorway (open doorway below 2.22 m!)
    ab.add_quad(Vector((kx0, y_door_r, z_fl + 0.06)), Vector((kx0, ky0 + 0.03, z_fl + 0.06)),
                Vector((kx0, ky0 + 0.03, kz_glass_top)), Vector((kx0, y_door_r, kz_glass_top)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLS)
    ab.add_quad(Vector((kx0, ky1 - 0.03, z_fl + 0.06)), Vector((kx0, y_door_l, z_fl + 0.06)),
                Vector((kx0, y_door_l, kz_glass_top)), Vector((kx0, ky1 - 0.03, kz_glass_top)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLS)
    ab.add_quad(Vector((kx0, y_door_l, z_canopy_beam + 0.06)), Vector((kx0, y_door_r, z_canopy_beam + 0.06)),
                Vector((kx0, y_door_r, kz_glass_top)), Vector((kx0, y_door_l, kz_glass_top)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLS)

    # Dark anthracite entrance doorway jambs up to portal lintel at z_fl + 2.22 (ZERO fake mid transom at 1.96 m!)
    ab.add_box((kx0 - 0.050, y_door_r, z_fl + 0.015), (kx0 + 0.068, y_door_r + 0.064, z_fl + 2.22), M_ANTH)
    ab.add_box((kx0 - 0.050, y_door_l - 0.064, z_fl + 0.015), (kx0 + 0.068, y_door_l, z_fl + 2.22), M_ANTH)
    ab.add_box((kx0 - 0.050, y_door_r, z_fl + 2.17), (kx0 + 0.068, y_door_l, z_fl + 2.23), M_ANTH)
    # Comment #26 + 01_booth_nov2024_west.png:
    #   - Open doorway w/ inward-swung (83 deg) matte dark-framed glazed entrance door leaf against North jamb
    #     carrying the royal-blue 'Oeffnungszeiten' sign & lower blue manifestation stripe (zero bright grey reflection!)
    #   - Foyer side partition along y_door_r connects cleanly to vestibule back-baffle at kx0 + 1.48 so direct sun
    #     inside #26 doorway stays naturally shaded while ALL West/South/East glass bays show the full 3D interior!
    ab.add_box((kx0 + 0.08, y_door_r - 0.03, z_fl + 0.04), (kx0 + 1.48, y_door_r + 0.01, z_fl + 2.48), M_IDARK)
    dl_x0, dl_x1 = kx0 + 0.08, kx0 + 0.90
    dl_y = y_door_l - 0.085
    ab.add_box((dl_x0, dl_y - 0.018, z_fl + 0.03), (dl_x1, dl_y + 0.018, z_fl + 0.11), M_IDARK)
    ab.add_box((dl_x0, dl_y - 0.018, z_fl + 2.11), (dl_x1, dl_y + 0.018, z_fl + 2.18), M_IDARK)
    ab.add_box((dl_x1 - 0.055, dl_y - 0.018, z_fl + 0.11), (dl_x1, dl_y + 0.018, z_fl + 2.11), M_IDARK)
    ab.add_quad(Vector((dl_x0 + 0.04, dl_y, z_fl + 0.11)), Vector((dl_x1 - 0.05, dl_y, z_fl + 0.11)),
                Vector((dl_x1 - 0.05, dl_y, z_fl + 2.11)), Vector((dl_x0 + 0.04, dl_y, z_fl + 2.11)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLS)
    pb.add_uv_quad(ab, (dl_x0 + 0.22, dl_y - 0.012, z_fl + 1.16), (dl_x1 - 0.18, dl_y - 0.012, z_fl + 1.16),
                   (dl_x1 - 0.18, dl_y - 0.012, z_fl + 1.66), (dl_x0 + 0.22, dl_y - 0.012, z_fl + 1.66),
                   (0.506, 0.006, 0.994, 0.244), M_IATL)
    ab.add_box((dl_x0 + 0.04, dl_y - 0.010, z_fl + 0.19), (dl_x1 - 0.05, dl_y + 0.010, z_fl + 0.265), M_MBLUE)

    # Royal-blue lower glass manifestation safety band across West bottom panes (01_booth_nov2024_west.png!)
    for wy_a, wy_b in ((ky0 + 0.04, -1.81), (-1.75, -0.91), (-0.85, y_door_r - 0.03), (y_door_l + 0.03, ky1 - 0.04)):
        ab.add_box((kx0 + 0.008, wy_a, z_fl + 0.19), (kx0 + 0.018, wy_b, z_fl + 0.265), M_MBLUE)

    # Comment #30: Pure Alpha-Cut Vinyl 'Kundenzentrum HLB' + 2 A4 Notices + 4 Single-Barbed NVV Harpoon Arrows
    # Placed at kx0 - 0.008 (flush on outer glass, behind the kx0 - 0.035 silver mullions for real 3D mullion overlap!)
    xd_kz = kx0 - 0.008
    # - Row 4 Col 1 (y = -0.02 .. -0.85, z = 1.78 .. 2.16): 'Kundenzen' (pure cut-vinyl, zero dark box!)
    pb.add_uv_quad(ab, (xd_kz, -0.02, z_fl + 1.78), (xd_kz, -0.85, z_fl + 1.78),
                   (xd_kz, -0.85, z_fl + 2.15), (xd_kz, -0.02, z_fl + 2.15),
                   (0.00, 0.664, 0.50, 0.992), M_KZSG)
    # - Row 4 Col 2 (y = -0.91 .. -1.75, z = 1.78 .. 2.16): 'trum  HLB' w/ italic HLB & solid red upward arrow!
    pb.add_uv_quad(ab, (xd_kz, -0.91, z_fl + 1.78), (xd_kz, -1.75, z_fl + 1.78),
                   (xd_kz, -1.75, z_fl + 2.15), (xd_kz, -0.91, z_fl + 2.15),
                   (0.50, 0.664, 1.00, 0.992), M_KZSG)
    # - Row 3 Col 1 (y = -0.05 .. -0.58, z = 1.24 .. 1.65): 2 small A4 info notice posters
    pb.add_uv_quad(ab, (xd_kz, -0.05, z_fl + 1.24), (xd_kz, -0.58, z_fl + 1.24),
                   (xd_kz, -0.58, z_fl + 1.65), (xd_kz, -0.05, z_fl + 1.65),
                   (0.023, 0.285, 0.363, 0.648), M_KZSG)
    # - Row 2 across Col 2 right -> Col 3 (y = -1.42 .. -2.14, z = 0.92 .. 1.07): Emerald-teal NVV left harpoon arrow!
    pb.add_uv_quad(ab, (xd_kz, -1.42, z_fl + 0.92), (xd_kz, -2.14, z_fl + 0.92),
                   (xd_kz, -2.14, z_fl + 1.07), (xd_kz, -1.42, z_fl + 1.07),
                   (0.54, 0.508, 0.97, 0.641), M_KZSG)
    # - Row 2 Col 2 (y = -1.14 .. -1.62, z = 0.74 .. 0.92): Compact bright mint-cyan NVV left harpoon arrow!
    pb.add_uv_quad(ab, (xd_kz, -1.14, z_fl + 0.74), (xd_kz, -1.62, z_fl + 0.74),
                   (xd_kz, -1.62, z_fl + 0.92), (xd_kz, -1.14, z_fl + 0.92),
                   (0.57, 0.332, 0.88, 0.488), M_KZSG)
    # - Row 1 upper across Col 1 -> Col 2 (y = -0.26 .. -1.16, z = 0.44 .. 0.56): Deep royal-blue thin NVV right harpoon!
    pb.add_uv_quad(ab, (xd_kz, -0.26, z_fl + 0.44), (xd_kz, -1.16, z_fl + 0.44),
                   (xd_kz, -1.16, z_fl + 0.56), (xd_kz, -0.26, z_fl + 0.56),
                   (0.53, 0.188, 0.95, 0.312), M_KZSG)
    # - Row 1 Col 2 (y = -0.90 .. -1.58, z = 0.22 .. 0.40): Bright azure-blue NVV right harpoon arrow!
    pb.add_uv_quad(ab, (xd_kz, -0.90, z_fl + 0.22), (xd_kz, -1.58, z_fl + 0.22),
                   (xd_kz, -1.58, z_fl + 0.40), (xd_kz, -0.90, z_fl + 0.40),
                   (0.54, 0.016, 0.94, 0.168), M_KZSG)

    # 5C. East Curtain Wall (3 columns x 5 rows, uniform satin-silver aluminum mullions #28!)
    for ym in [ky0 + (ky1 - ky0) * (k / 3.0) for k in range(4)]:
        ab.add_box((kx1 - 0.036, ym - 0.025, z_fl + 0.045), (kx1 + 0.036, ym + 0.025, kz_glass_top), M_ALU)
    for hr in h_rails_low + [2.36]:
        ab.add_box((kx1 - 0.035, ky0, z_fl + hr - 0.023), (kx1 + 0.035, ky1, z_fl + hr + 0.023), M_ALU)
    ab.add_quad(Vector((kx1, ky0 + 0.03, z_fl + 0.06)), Vector((kx1, ky1 - 0.03, z_fl + 0.06)),
                Vector((kx1, ky1 - 0.03, kz_glass_top)), Vector((kx1, ky0 + 0.03, kz_glass_top)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLS)
    ab.add_box((kx1 - 0.018, ky0 + 0.04, z_fl + 0.19), (kx1 - 0.008, ky1 - 0.04, z_fl + 0.265), M_MBLUE)

    return _export_compacted_glb(ab, mats, "ZOB_East_Bus_Pavilion_v11", "zob_east_bus_pavilion",
                                 max_mib=3.35, max_opaque=512, jpeg_q=84)


def _upgrade_wheelset_mats_polyhaven(mats):
    """Upgrades Wheelset Island materials to real Poly Haven PBR maps + organic alpha-MASK foliage."""
    mats[0] = upk.make_polyhaven_pbr_mat(
        "WS11_GraniteCurbPH", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
        tint=(1.02, 1.06, 1.20), roughness=0.78, normal_strength=0.68, max_dim=512,
    )
    mats[1] = upk.make_polyhaven_pbr_mat(
        "WS11_ConcreteEdgingPH", "precast_stone_paving_diff.jpg", "precast_stone_paving_nor.jpg",
        tint=(0.88, 0.88, 0.86), roughness=0.84, normal_strength=0.65, max_dim=512,
    )
    mats[2] = upk.make_polyhaven_pbr_mat(
        "WS11_MulchSoilPH", "park_dirt_diff.jpg", "park_dirt_nor.jpg",
        tint=(0.62, 0.54, 0.45), roughness=0.94, normal_strength=0.75, max_dim=512,
    )
    mats[5] = upk.make_polyhaven_pbr_mat(
        "WS11_WheelRustPH", "rusty_metal_02_diff.jpg", "rusty_metal_02_nor.jpg", "rusty_metal_02_rough.jpg",
        tint=(0.94, 0.82, 0.74), roughness=0.76, metallic=0.35, normal_strength=0.82, max_dim=512,
    )
    mats[6] = upk.make_polyhaven_pbr_mat(
        "WS11_ForgedSteelPH", "metal_plate_diff.jpg", "metal_plate_nor.jpg", "metal_plate_rough.jpg",
        tint=(0.84, 0.86, 0.90), roughness=0.38, metallic=0.74, normal_strength=0.50, max_dim=512,
    )
    mats[9] = upk.make_polyhaven_pbr_mat(
        "WS11_GrassLawnPH", "park_grass_diff.jpg", "park_grass_nor.jpg",
        tint=(0.88, 0.98, 0.82), roughness=0.94, normal_strength=0.68, max_dim=512,
    )
    mats[10] = upk.make_polyhaven_pbr_mat(
        "WS11_HedgeCorePH", "park_dirt_diff.jpg", "park_dirt_nor.jpg",
        tint=(0.24, 0.35, 0.19), roughness=0.96, normal_strength=0.65, max_dim=512,
    )
    mats[11] = upk.make_organic_hedge_foliage_mat("WS11_HedgeLeafMask", tint=(0.94, 1.02, 0.90))


def build_zob_wheelset_island_v11(fsb, rsurf):
    """Rebuilds zob_wheelset_island.glb with Poly Haven PBR maps & organic alpha-MASK low shrub beds."""
    src_path = os.path.join(ZOB_V7_DIR, "build_zob_v9_plaza_structures.py")
    lines = open(src_path, "r", encoding="utf-8").readlines()
    s_idx = next(i for i, l in enumerate(lines) if l.startswith("def build_zob_wheelset_island_v9("))
    e_idx = next(i for i in range(s_idx + 1, len(lines)) if lines[i].startswith("def build_zob_visviva_sports_v9("))
    fn_lines = lines[s_idx:e_idx]

    out_lines = []
    skip_grass = False
    for ln in fn_lines:
        if ln.startswith("def build_zob_wheelset_island_v9("):
            out_lines.append("def build_zob_wheelset_island_v11_exec(fsb, rsurf):\n")
            continue

        if "M_CURB, M_EDGE, M_SOIL, M_GRAV, M_OAK, M_RUST, M_STEEL, M_ANTH, M_YEL, M_LAWN, M_FOL_M, M_FOL_G = range(12)" in ln:
            out_lines.append("    _upgrade_wheelset_mats_polyhaven(mats)\n")
            out_lines.append(ln)
            continue

        if "pl_b0, pl_b1 = z_plinth_base - 0.30, z_plinth_base + 0.14" in ln:
            out_lines.append("    pl_b0, pl_b1 = min(z_plinth_base - 0.30, rel_rd_xy(wc_x, wc_y) - 0.75), z_plinth_base + 0.14\n")
            continue
        if "ab.add_oriented_box(pl_pt(su, 0.0, pl_b1 + 0.065), Vector((0.26, 2.38, 0.15))" in ln:
            out_lines.append("        _deep_slp = min(rel_rd_xy(wc_x, wc_y) - 0.80, pl_b1 + 0.14 - 0.50)\n")
            out_lines.append("        _top_slp = pl_b1 + 0.14\n")
            out_lines.append("        ab.add_oriented_box(pl_pt(su, 0.0, 0.5 * (_top_slp + _deep_slp)), Vector((0.26, 2.38, _top_slp - _deep_slp)), (0.0, 0.0, rail_yaw), M_OAK)\n")
            continue
        if "ab.add_oriented_box(pl_pt(su, sv, z_slp_top + 0.012), Vector((0.30, 0.18, 0.024))" in ln:
            out_lines.append("            _deep_tp = rel_rd_xy(wc_x, wc_y) - 0.80\n")
            out_lines.append("            _top_tp = z_slp_top + 0.024\n")
            out_lines.append("            ab.add_oriented_box(pl_pt(su, sv, 0.5 * (_top_tp + _deep_tp)), Vector((0.30, 0.18, _top_tp - _deep_tp)), (0.0, 0.0, rail_yaw), M_STEEL)\n")
            continue
        if "ab.add_box((bx - 0.10, by - 0.10, zb - 0.35), (bx + 0.10, by + 0.10, zb + 0.05), M_ANTH)" in ln:
            out_lines.append(ln.replace("zb - 0.35", "zb - 0.90"))
            continue

        if "# D. Low Ornamental 3D Sedge/Miscanthus" in ln:
            skip_grass = True
            out_lines.append('''    # Clean low organic alpha-MASK trimmed boxwood shrub beds (0 spiky grass blades, 0 baked trees)
    ws_hedges = [
        ((cx_l - 4.15, cy_l - 2.10), (cx_l - 4.15, cy_l + 2.15), 1.65, 0.48, 5401),
        ((cx_l - 2.65, cy_l + 3.25), (cx_l + 0.35, cy_l + 3.25), 1.45, 0.46, 5402),
        ((cx_l - 3.85, cy_l - 3.45), (cx_l - 0.65, cy_l - 3.45), 1.35, 0.44, 5403),
        ((cx_l + 1.85, cy_l - 3.05), (cx_l + 4.05, cy_l - 3.05), 1.45, 0.46, 5404),
    ]
    for p0_h, p1_h, hw_h, hh_h, s_h in ws_hedges:
        z5h.add_organic_trimmed_hedge_full(
            ab.bm, ab.uv, p0_h, p1_h, lambda x, y: z_soil(x, y) - 0.03,
            width=hw_h, height=hh_h, core_mat_idx=M_FOL_M, leaf_mat_idx=M_FOL_G,
            seed=s_h, leaf_card_size=0.38,
        )

    return _export_compacted_glb(ab, mats, "ZOB_Wheelset_Island_v11", "zob_wheelset_island", max_mib=3.35, max_opaque=512, jpeg_q=82)
''')
            continue
        if skip_grass:
            if "return _export_v9(" in ln:
                skip_grass = False
            continue

        out_lines.append(ln)

    ns = dict(ps9.__dict__)
    ns["upk"] = upk
    ns["z5h"] = z5h
    ns["_upgrade_wheelset_mats_polyhaven"] = _upgrade_wheelset_mats_polyhaven
    ns["_export_compacted_glb"] = _export_compacted_glb
    exec("".join(out_lines), ns)
    return ns["build_zob_wheelset_island_v11_exec"](fsb, rsurf)


def main():
    fsb = fsu.FSBSurfaceSampler([(401, 399)], 690.4, -17.5, roi=(575.0, 770.0, -64.0, 6.0))
    rsurf = lay.ZobRoadSurface(fsb)
    print("=== BUILDING Z5 (ZOB v11 ULTRA-FIDELITY) KUNDENZENTRUM BOOTH & WHEELSET ISLAND ===")
    build_zob_east_bus_pavilion_v11(fsb, rsurf)
    build_zob_wheelset_island_v11(fsb, rsurf)


if __name__ == "__main__":
    main()
