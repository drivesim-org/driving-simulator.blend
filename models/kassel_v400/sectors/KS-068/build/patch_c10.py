# -*- coding: utf-8 -*-
"""Apply Cycle 10 upgrades to build_ks_068.py:
1) B11 LFS-west / Doenche-edge cottages: raise RELIEF cap from 21000 -> 26500 so all 17
   generic cottages receive shutters, dormers, quoins, half-timbering / balconies / bays.
2) Bay-2 fire-engine silhouette shape refinement: sloped windscreen with frame + centre
   divider, tapered roof fairing, larger front bumper lip + chevron, roof edge trim.
"""
import os, shutil

P = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-068/build/build_ks_068.py"
if not os.path.exists(P + ".c10_backup"):
    shutil.copy2(P, P + ".c10_backup")
src = open(P, "r", encoding="utf-8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} got {n} for: {old[:120]!r}"
    src = src.replace(old, new)

# 1. B11 relief cap
rep('''    "ks068_ne_lfs_west": dict(cap=21000, sw=175.0, relief=2, lean=0, cars=8, alamp=4),''',
    '''    "ks068_ne_lfs_west": dict(cap=26500, sw=175.0, relief=2, lean=0, cars=8, alamp=4),''')

# 2. Bay-2 engine refinement: sloped windscreen + roof fairing + bumper detail
rep('''            # crew cab (red) + white roof cap + white brow over windscreen
            elb(0.0, 1.55, gyv + 0.64, gyv + 2.36, 2.26, 2.18, "FireBayRedDE")
            elb(0.0, 1.44, gyv + 2.36, gyv + 2.54, 2.14, 1.82, "FireBayWhiteDE")
            elb(0.0, 2.52, gyv + 2.06, gyv + 2.34, 2.12, 0.34, "FireBayWhiteDE")
            # windscreen facing +z (road) with dark surround + centre divider
            elb(0.0, 2.655, gyv + 1.26, gyv + 2.12, 2.06, 0.04, "DarkMetalFrameDE")
            elb(0.0, 2.675, gyv + 1.33, gyv + 2.05, 1.94, 0.03, "THA7WindowAtlasDE")
            elb(0.0, 2.690, gyv + 1.33, gyv + 2.05, 0.06, 0.02, "DarkMetalFrameDE")
            # cab side windows + door mirrors
            for sgn in (-1.0, 1.0):
                elb(sgn * 1.135, 1.66, gyv + 1.32, gyv + 2.12, 0.03, 1.24, "THA7WindowAtlasDE")
                elb(sgn * 1.135, 1.02, gyv + 1.32, gyv + 2.12, 0.03, 0.42, "THA7WindowAtlasDE")
                elb(sgn * 1.24, 2.28, gyv + 1.44, gyv + 1.96, 0.16, 0.10, "DarkMetalFrameDE")
                elb(sgn * 1.14, 1.48, gyv + 0.98, gyv + 2.30, 0.035, 0.06, "DarkMetalFrameDE")  # door split
            # front grille + silver/white bumper + headlights + yellow bumper chevron
            elb(0.0, 2.70, gyv + 0.88, gyv + 1.22, 1.74, 0.07, "DarkMetalFrameDE")
            elb(0.0, 2.76, gyv + 0.50, gyv + 0.86, 2.30, 0.16, "FireBayWhiteDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.86, 2.73, gyv + 0.94, gyv + 1.16, 0.34, 0.05, "GalvSteelDE")
            elb(0.0, 2.845, gyv + 0.62, gyv + 0.78, 2.26, 0.02, "TrainingYellowFrameDE")''',
'''            # crew cab (red) + white roof cap + sloped white roof fairing
            elb(0.0, 1.55, gyv + 0.64, gyv + 2.34, 2.26, 2.16, "FireBayRedDE")
            elb(0.0, 1.42, gyv + 2.34, gyv + 2.52, 2.12, 1.76, "FireBayWhiteDE")
            elb(0.0, 2.40, gyv + 2.20, gyv + 2.34, 2.14, 0.42, "FireBayWhiteDE")
            # Cycle 10: sloped windscreen with dark surround, frame pillars, centre divider and roof brow
            def wq(p0_, p1_, p2_, p3_, mat_):
                lp_ = [scene.to_local(*q) for q in (p0_, p1_, p2_, p3_)]
                scene.mesh.add_quad_auto_uv(lp_[0], lp_[1], lp_[2], lp_[3], mat_, force_up=False)
            zb_, yb_ = vz + 2.695, gyv + 1.28
            zt_, yt_ = vz + 2.545, gyv + 2.18
            # surround backing (dark) - slightly wider/taller than glass
            wq((vx - 1.05, yb_ - 0.06, zb_ + 0.018), (vx + 1.05, yb_ - 0.06, zb_ + 0.018),
               (vx + 1.05, yt_ + 0.06, zt_ + 0.018), (vx - 1.05, yt_ + 0.06, zt_ + 0.018), "DarkMetalFrameDE")
            # dark rubber gasket + reflective glass (inset)
            wq((vx - 0.96, yb_ + 0.06, zb_ + 0.042), (vx + 0.96, yb_ + 0.06, zb_ + 0.042),
               (vx + 0.96, yt_ - 0.06, zt_ + 0.042), (vx - 0.96, yt_ - 0.06, zt_ + 0.042), "THA7WindowAtlasDE")
            # centre pillar + top/bottom trim on windscreen
            wq((vx - 0.035, yb_ + 0.06, zb_ + 0.058), (vx + 0.035, yb_ + 0.06, zb_ + 0.058),
               (vx + 0.035, yt_ - 0.06, zt_ + 0.058), (vx - 0.035, yt_ - 0.06, zt_ + 0.058), "DarkMetalFrameDE")
            wq((vx - 0.96, yb_ + 0.52, zb_ + 0.056), (vx + 0.96, yb_ + 0.52, zb_ + 0.056),
               (vx + 0.96, yb_ + 0.58, zb_ + 0.056), (vx - 0.96, yb_ + 0.58, zb_ + 0.056), "CarGraphiteLiteDE")
            # white roof brow lip over the windscreen top
            wq((vx - 1.06, yt_ + 0.05, zt_ + 0.02), (vx + 1.06, yt_ + 0.05, zt_ + 0.02),
               (vx + 1.06, yt_ + 0.17, zt_ - 0.12), (vx - 1.06, yt_ + 0.17, zt_ - 0.12), "FireBayWhiteDE")
            # front corner pillar fills (wedge sides between lower front and sloped glass)
            for sgn in (-1.0, 1.0):
                wq((vx + sgn * 1.12, gyv + 1.26, zb_ + 0.01), (vx + sgn * 1.12, yt_ + 0.24, zt_ + 0.01),
                   (vx + sgn * 1.13, yt_ + 0.24, zt_ - 0.40), (vx + sgn * 1.13, gyv + 1.26, zb_ - 0.24), "FireBayRedDE")
            # cab side windows (upper long + lower cab door) + door mirrors + door split
            for sgn in (-1.0, 1.0):
                elb(sgn * 1.135, 1.66, gyv + 1.32, gyv + 2.12, 0.03, 1.20, "THA7WindowAtlasDE")
                elb(sgn * 1.135, 1.02, gyv + 1.32, gyv + 2.12, 0.03, 0.40, "THA7WindowAtlasDE")
                elb(sgn * 1.24, 2.28, gyv + 1.44, gyv + 1.96, 0.16, 0.10, "DarkMetalFrameDE")
                elb(sgn * 1.14, 1.48, gyv + 0.98, gyv + 2.30, 0.035, 0.06, "DarkMetalFrameDE")  # door split
                # cab step / running board below doors
                elb(sgn * 1.17, 1.45, gyv + 0.62, gyv + 0.72, 0.18, 1.34, "GalvSteelDE")
            # front grille + silver/white bumper + headlights + yellow bumper chevron + fog lamps
            elb(0.0, 2.70, gyv + 0.88, gyv + 1.22, 1.74, 0.07, "DarkMetalFrameDE")
            elb(0.0, 2.76, gyv + 0.48, gyv + 0.86, 2.34, 0.18, "FireBayWhiteDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.86, 2.73, gyv + 0.94, gyv + 1.16, 0.34, 0.05, "GalvSteelDE")
                elb(sgn * 0.90, 2.862, gyv + 0.56, gyv + 0.70, 0.20, 0.03, "TrainingYellowFrameDE")
            elb(0.0, 2.855, gyv + 0.60, gyv + 0.78, 2.26, 0.02, "TrainingYellowFrameDE")''')

open(P, "w", encoding="utf-8").write(src)
print(f"[patch_c10] wrote {P}: {len(src)} chars")
