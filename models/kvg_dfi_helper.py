#!/usr/bin/env python3
"""
Shared photo-verified KVG / NVV cantilevered silver-post flag-mounted DFI & HH Monolith builder.
Verified 1:1 against Wikimedia Commons real-world Kassel / Kaufungen / Vellmar / Niederzwehren photos:
  - Compact royal-blue/amber LED cabinet (~1.08 x 0.88 x 0.14 m), cantilevered off ONE silver post
    (0.11 x 0.11 m, h ~3.40 m) with 0.38 m black base sleeve, 2 bright-yellow Sprachausgabe tactile
    audio buttons at z=1.00 m & z=1.42 m on track-facing side, and a cantilevered 0.42 x 0.42 m
    white square (H) flag on the opposite side at the top.
  - Orientation is ALWAYS perpendicular to the tracks (LED faces point ALONG the platform, +/-face_dir).
"""
import math
from mathutils import Vector

Z_UP = Vector((0.0, 0.0, 1.0))


def _add_box(ab, center: Vector, ex: Vector, ey: Vector, ez: Vector,
             sx: float, sy: float, sz: float, mat_idx: int):
    """Axis-aligned box in arbitrary right-handed basis (ex, ey, ez) with guaranteed outward normals."""
    hx, hy, hz = ex * (sx * 0.5), ey * (sy * 0.5), ez * (sz * 0.5)
    c000 = center - hx - hy - hz
    c100 = center + hx - hy - hz
    c110 = center + hx + hy - hz
    c010 = center - hx + hy - hz
    c001 = center - hx - hy + hz
    c101 = center + hx - hy + hz
    c111 = center + hx + hy + hz
    c011 = center - hx + hy + hz
    uv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    ab.add_quad(c000, c010, c110, c100, uv, mat_idx)  # -ez bottom
    ab.add_quad(c001, c101, c111, c011, uv, mat_idx)  # +ez top
    ab.add_quad(c000, c100, c101, c001, uv, mat_idx)  # -ey face
    ab.add_quad(c110, c010, c011, c111, uv, mat_idx)  # +ey face
    ab.add_quad(c010, c000, c001, c011, uv, mat_idx)  # -ex face
    ab.add_quad(c100, c110, c111, c101, uv, mat_idx)  # +ex face


def _add_disc_face(ab, center: Vector, ex: Vector, ey: Vector, ez: Vector,
                   r: float, mat_idx: int, segs: int = 12):
    """Flat n-gon disc facing +ey (right-handed ex x ey = ez -> +ey is outward when CCW in (ex, ez))."""
    pts, uvs = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        pts.append(center + ex * (r * ca) + ez * (r * sa))
        uvs.append((0.5 + 0.5 * ca, 0.5 + 0.5 * sa))
    # Normal of (ex, ez) CCW is ex x ez = -ey; reverse so normal is +ey!
    ab.add_poly(list(reversed(pts)), list(reversed(uvs)), mat_idx)


def add_kvg_dfi_pole(
    ab,
    base_pos: Vector,
    face_dir: Vector,
    cant_dir: Vector,
    add_sign_cb,
    *,
    mat_silver: int,
    mat_dark: int,
    mat_blue: int,
    mat_yellow: int,
    mat_white: int,
    mat_green: int = None,
    mat_red: int = None,
    cab_w: float = 1.08,
    cab_h: float = 0.88,
    cab_d: float = 0.14,
    post_h: float = 3.40,
    full_face: bool = False,
    with_h_flag: bool = True,
    with_tram_pill: bool = True,
):
    """
    Builds a 1:1 photo-verified KVG / NVV cantilevered silver-post flag-mounted DFI unit.

    Parameters
    ----------
    base_pos : Vector
        Platform top surface point where the vertical silver post is anchored.
    face_dir : Vector
        Unit horizontal vector pointing ALONG the platform (perpendicular to rails!).
        The DFI display is double-sided facing both +face_dir and -face_dir.
    cant_dir : Vector
        Horizontal vector pointing from the silver post toward the tracks/platform centerline
        (the cantilevered direction of the blue LED cabinet). The white (H) flag extends -cant_dir.
    add_sign_cb : callable(center: Vector, face_dir: Vector, w: float, h: float, thickness: float)
        Callback emitting the script's double-sided textured sign quad for the LED display face.
    full_face : bool
        Set True for near-square DFI atlas cells (e.g. 1.3-1.6:1 aspect); set False (default)
        for wide 2.4-4.2:1 LED banner strips so they sit cleanly in the middle LED zone of the
        1.08 x 0.88 m royal-blue KVG cabinet with zero vertical letter stretching.
    """
    fn = Vector((face_dir.x, face_dir.y, 0.0))
    if fn.length < 1e-6:
        fn = Vector((1.0, 0.0, 0.0))
    fn.normalize()

    cd = Vector((cant_dir.x, cant_dir.y, 0.0))
    cd = cd - fn * cd.dot(fn)
    if cd.length < 1e-6:
        cd = Vector((-fn.y, fn.x, 0.0))
    cd.normalize()

    # Right-handed basis: ex = +cd (cantilever direction), ey = ez x ex (= +/-fn), ez = Z_UP
    ex = cd
    ey = Z_UP.cross(ex).normalized()
    ez = Z_UP

    m_grn = mat_green if mat_green is not None else mat_dark

    # 1. Brushed-silver anodized vertical column (0.11 x 0.11 m, anchored -0.35 m into platform!)
    _add_box(ab, base_pos + ez * (0.5 * (post_h - 0.35)), ex, ey, ez, 0.11, 0.11, post_h + 0.35, mat_silver)
    _add_box(ab, base_pos + ez * (post_h + 0.018), ex, ey, ez, 0.128, 0.128, 0.036, mat_dark)

    # 2. Signature black 0.38 m base sleeve at bottom of post
    _add_box(ab, base_pos + ez * 0.165, ex, ey, ez, 0.132, 0.132, 0.43, mat_dark)

    # 3. TWO bright-yellow Sprachausgabe tactile audio buttons on track-facing (+ex) side at z=1.00 & 1.42 m
    for bz in (1.00, 1.42):
        _add_box(ab, base_pos + ex * 0.066 + ez * bz, ex, ey, ez, 0.024, 0.082, 0.18, mat_dark)
        _add_box(ab, base_pos + ex * 0.095 + ez * bz, ex, ey, ez, 0.052, 0.068, 0.145, mat_yellow)

    # 4. Cantilevered royal-blue KVG / NVV LED cabinet extending +ex over platform
    cab_z = post_h - cab_h * 0.5 - 0.04
    cab_c = base_pos + ex * (0.055 + cab_w * 0.5) + ez * cab_z
    # Mounting brackets clamping cabinet to silver post
    for mz in (cab_z - cab_h * 0.34, cab_z + cab_h * 0.34):
        _add_box(ab, base_pos + ex * 0.065 + ez * mz, ex, ey, ez, 0.05, cab_d + 0.016, 0.075, mat_silver)
    # Main royal-blue steel cabinet body + subtle dark anodized edge trim
    _add_box(ab, cab_c, ex, ey, ez, cab_w, cab_d, cab_h, mat_blue)
    _add_box(ab, cab_c + ez * (cab_h * 0.5 + 0.010), ex, ey, ez, cab_w + 0.02, cab_d + 0.014, 0.020, mat_dark)
    _add_box(ab, cab_c - ez * (cab_h * 0.5 + 0.010), ex, ey, ez, cab_w + 0.02, cab_d + 0.014, 0.020, mat_dark)

    # Textured double-sided LED display plate (strictly facing +/-fn ALONG platform!)
    if full_face:
        txt_w = cab_w - 0.045
        txt_h = cab_h - 0.055
        txt_dz = 0.0
    else:
        txt_w = cab_w - 0.04
        txt_h = min(cab_h * 0.52, 0.45)
        txt_dz = -0.06
        # Dark recessed LED bezel behind banner strip + tiny signature red "Tram" pill badge on upper blue fascia!
        _add_box(ab, cab_c + ez * txt_dz, ex, ey, ez, txt_w + 0.02, cab_d + 0.010, txt_h + 0.03, mat_dark)
        if with_tram_pill and mat_red is not None:
            for sgn in (-1.0, 1.0):
                pill_c = cab_c - ex * (sgn * cab_w * 0.34) + ey * (sgn * (cab_d * 0.5 + 0.005)) + ez * (cab_h * 0.28)
                _add_box(ab, pill_c, ex, ey, ez, 0.16, 0.008, 0.082, mat_red)
    if add_sign_cb is not None:
        add_sign_cb(cab_c + ez * txt_dz, fn, txt_w, txt_h, cab_d + 0.020)

    # 5. Cantilevered 0.42 x 0.42 m white square (H) Haltestellenzeichen flag on OPPOSITE (-ex) side at top!
    if with_h_flag:
        hf_s = 0.42
        hf_d = 0.042
        hf_c = base_pos - ex * (0.055 + hf_s * 0.5) + ez * (post_h - hf_s * 0.5 - 0.04)
        _add_box(ab, hf_c, ex, ey, ez, hf_s, hf_d, hf_s, mat_white)
        for sgn in (-1.0, 1.0):
            ey_f = ey * sgn
            ex_f = ex * sgn  # keeps right-handed ex_f x ey_f = +ez!
            # Outer green ring (r=0.148), inner yellow disc (r=0.114), crisp green H bars
            _add_disc_face(ab, hf_c + ey_f * (hf_d * 0.5 + 0.004), ex_f, ey_f, ez, 0.148, m_grn, segs=12)
            _add_disc_face(ab, hf_c + ey_f * (hf_d * 0.5 + 0.008), ex_f, ey_f, ez, 0.114, mat_yellow, segs=12)
            # Crisp H strokes proud of yellow disc
            _add_box(ab, hf_c + ey_f * (hf_d * 0.5 + 0.011) - ex * 0.042, ex, ey, ez, 0.024, 0.008, 0.132, m_grn)
            _add_box(ab, hf_c + ey_f * (hf_d * 0.5 + 0.011) + ex * 0.042, ex, ey, ez, 0.024, 0.008, 0.132, m_grn)
            _add_box(ab, hf_c + ey_f * (hf_d * 0.5 + 0.011), ex, ey, ez, 0.088, 0.008, 0.024, m_grn)


def add_kvg_hanging_dfi(
    ab,
    hang_center: Vector,
    roof_z: float,
    face_dir: Vector,
    add_sign_cb,
    *,
    mat_silver: int,
    mat_dark: int,
    mat_blue: int,
    cab_w: float = 1.18,
    cab_h: float = 0.82,
    cab_d: float = 0.15,
    full_face: bool = False,
):
    """
    Ceiling-suspended KVG LED DFI hanging high between concrete forecourt canopy columns
    (verified against Tram_Flexity_Classic_Kassel_Bahnhof_Wilhelmshoehe.JPG), facing ALONG platform.
    """
    fn = Vector((face_dir.x, face_dir.y, 0.0)).normalized()
    ex = Vector((-fn.y, fn.x, 0.0)).normalized()
    ey = Z_UP.cross(ex).normalized()
    ez = Z_UP

    # Twin brushed-silver suspension rods up to concrete canopy soffit
    rod_top = max(roof_z, hang_center.z + cab_h * 0.5 + 0.35)
    rod_bot = hang_center.z + cab_h * 0.5 - 0.02
    for rx in (-cab_w * 0.35, +cab_w * 0.35):
        p0 = hang_center + ex * rx
        ab.add_cyl(Vector((p0.x, p0.y, rod_bot)), Vector((p0.x, p0.y, rod_top)), 0.026, 0.026, 6, mat_silver)

    # Royal-blue suspended steel cabinet + dark edge trim
    _add_box(ab, hang_center, ex, ey, ez, cab_w, cab_d, cab_h, mat_blue)
    _add_box(ab, hang_center + ez * (cab_h * 0.5 + 0.012), ex, ey, ez, cab_w + 0.02, cab_d + 0.015, 0.024, mat_dark)
    _add_box(ab, hang_center - ez * (cab_h * 0.5 + 0.012), ex, ey, ez, cab_w + 0.02, cab_d + 0.015, 0.024, mat_dark)

    txt_w = cab_w - 0.05
    txt_h = (cab_h - 0.06) if full_face else min(cab_h * 0.58, 0.48)
    if not full_face:
        _add_box(ab, hang_center - ez * 0.04, ex, ey, ez, txt_w + 0.02, cab_d + 0.010, txt_h + 0.03, mat_dark)
    if add_sign_cb is not None:
        add_sign_cb(hang_center - ez * (0.0 if full_face else 0.04), fn, txt_w, txt_h, cab_d + 0.022)


def add_kvg_hh_monolith(
    ab,
    base_pos: Vector,
    face_dir: Vector,
    add_sign_cb=None,
    *,
    mat_blue: int,
    mat_dark: int,
    mat_yellow: int,
    mat_white: int,
    mat_green: int = None,
    w: float = 0.62,
    h: float = 2.55,
    d: float = 0.18,
):
    """
    Freestanding royal-blue KVG 'HH' station stele/monolith facing ALONG the platform (+/-face_dir),
    verified 1:1 against Tramhaltestelle Auestadion, Dennhaeuser Strasse & Koenigsplatz photos.
    """
    fn = Vector((face_dir.x, face_dir.y, 0.0)).normalized()
    ex = Vector((-fn.y, fn.x, 0.0)).normalized()
    ey = Z_UP.cross(ex).normalized()
    ez = Z_UP
    m_grn = mat_green if mat_green is not None else mat_dark

    # Black plinth + royal-blue stele body + dark cap
    _add_box(ab, base_pos + ez * 0.04, ex, ey, ez, w + 0.04, d + 0.04, 0.44, mat_dark)
    _add_box(ab, base_pos + ez * (0.26 + (h - 0.26) * 0.5), ex, ey, ez, w, d, h - 0.26, mat_blue)
    _add_box(ab, base_pos + ez * (h + 0.018), ex, ey, ez, w + 0.03, d + 0.03, 0.036, mat_dark)

    # Top yellow/green (H) emblem header band on both +/-ey faces
    _add_box(ab, base_pos + ez * (h - 0.24), ex, ey, ez, w - 0.04, d + 0.010, 0.36, mat_yellow)
    for sgn in (-1.0, 1.0):
        ey_f = ey * sgn
        ex_f = ex * sgn
        hc = base_pos + ez * (h - 0.24)
        _add_disc_face(ab, hc + ey_f * (d * 0.5 + 0.009), ex_f, ey_f, ez, 0.135, m_grn, segs=12)
        _add_disc_face(ab, hc + ey_f * (d * 0.5 + 0.013), ex_f, ey_f, ez, 0.105, mat_yellow, segs=12)
        _add_box(ab, hc + ey_f * (d * 0.5 + 0.016) - ex * 0.038, ex, ey, ez, 0.022, 0.008, 0.120, m_grn)
        _add_box(ab, hc + ey_f * (d * 0.5 + 0.016) + ex * 0.038, ex, ey, ez, 0.022, 0.008, 0.120, m_grn)
        _add_box(ab, hc + ey_f * (d * 0.5 + 0.016), ex, ey, ez, 0.080, 0.008, 0.022, m_grn)

    # Double-sided timetable / line-map inset panel below (H) header
    if add_sign_cb is not None:
        add_sign_cb(base_pos + ez * 1.32, fn, w - 0.06, 1.38, d + 0.016)
    else:
        _add_box(ab, base_pos + ez * 1.32, ex, ey, ez, w - 0.08, d + 0.012, 1.32, mat_white)


def add_column_sector_sign(
    ab,
    col_center: Vector,
    col_r: float,
    face_dir: Vector,
    side_dir: Vector,
    z_center: float,
    *,
    mat_blue: int,
    mat_white: int,
    mat_silver: int,
    letter: str = "F",
    size: float = 0.52,
):
    """
    Square royal-blue sector flag ('F', 'E', 'C', 'D') strapped onto concrete forecourt canopy
    columns at Kassel-Wilhelmshoehe ICE station (verified against Tram_Flexity_Classic photo!).
    """
    fn = Vector((face_dir.x, face_dir.y, 0.0)).normalized()
    sd = Vector((side_dir.x, side_dir.y, 0.0))
    sd = sd - fn * sd.dot(fn)
    sd.normalize()
    ex = sd
    ey = Z_UP.cross(ex).normalized()
    ez = Z_UP

    # Two brushed-steel strap collars wrapping column
    for dz in (-0.14, +0.14):
        p0 = Vector((col_center.x, col_center.y, z_center + dz - 0.02))
        p1 = Vector((col_center.x, col_center.y, z_center + dz + 0.02))
        ab.add_cyl(p0, p1, col_r + 0.02, col_r + 0.02, 12, mat_silver)

    # Square royal-blue sector plate cantilevered cleanly off +ex side of column
    sc = Vector((col_center.x, col_center.y, z_center)) + ex * (col_r + 0.05 + size * 0.5)
    _add_box(ab, sc, ex, ey, ez, size, 0.045, size, mat_blue)

    # Crisp 3D white block letter ('F' or 'E') reading left-to-right on BOTH +/-ey faces!
    for sgn in (-1.0, 1.0):
        off = ey * (sgn * 0.026)
        # Viewer looking at +ey sees -ex on left; viewer looking at -ey sees +ex on left -> use ex * sgn!
        ex_r = ex * sgn
        _add_box(ab, sc + off - ex_r * 0.065, ex, ey, ez, 0.055, 0.010, 0.30, mat_white)
        _add_box(ab, sc + off + ex_r * 0.02 + ez * 0.122, ex, ey, ez, 0.19, 0.010, 0.055, mat_white)
        _add_box(ab, sc + off + ex_r * 0.005 + ez * 0.005, ex, ey, ez, 0.16, 0.010, 0.050, mat_white)
        if letter.upper() == "E":
            _add_box(ab, sc + off + ex_r * 0.02 - ez * 0.122, ex, ey, ez, 0.19, 0.010, 0.055, mat_white)
