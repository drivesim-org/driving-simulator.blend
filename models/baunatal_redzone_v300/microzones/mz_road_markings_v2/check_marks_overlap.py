#!/usr/bin/env python3
"""Check whether FSB marks20 white paint triangles already cover candidate stopline/arrow points."""
import gzip, json, math, os, sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks"))
import fsb_exact as fx

TILES12 = [(399,398),(399,399),(399,400),(400,398),(400,399),(400,400),(401,398),(401,399),(401,400),(402,398),(402,399),(402,400)]
idx = fx.ExactFSBIndex(tiles=TILES12)
CACHE = np.load(os.path.join(BASE_DIR, "fsb12_cache.npz"))
m20 = CACHE["marks20"]
# Build simple function: does any marks20 tri contain (wx,wz)?
mc = m20.mean(axis=1)
def has_m20(wx, wz, r=1.5):
    sel = (np.abs(mc[:,0]-wx) < r) & (np.abs(mc[:,2]-wz) < r)
    if not np.any(sel): return False
    tris = m20[sel]
    x0,x1,x2 = tris[:,0,0], tris[:,1,0], tris[:,2,0]
    z0,z1,z2 = tris[:,0,2], tris[:,1,2], tris[:,2,2]
    den = (z1-z2)*(x0-x2) + (x2-x1)*(z0-z2)
    ok = np.abs(den) > 1e-10
    w0 = np.zeros_like(den); w1 = np.zeros_like(den)
    w0[ok] = ((z1[ok]-z2[ok])*(wx-x2[ok]) + (x2[ok]-x1[ok])*(wz-z2[ok]))/den[ok]
    w1[ok] = ((z2[ok]-z0[ok])*(wx-x2[ok]) + (x0[ok]-x2[ok])*(wz-z2[ok]))/den[ok]
    w2 = 1.0 - w0 - w1
    return bool(np.any(ok & (w0>=-1e-4) & (w1>=-1e-4) & (w2>=-1e-4)))

# Check marks20 across signal stop lines (e.g. Kirchbaunaer node 100044 arm1 stop at (993.7,-19.8), node 220511 arm0 at (991.0,-7.7))
for name, wx, wz in [
    ("Kirchbaunaer_stadtmitte_stop", 993.7, -19.8),
    ("Kirchbaunaer_north_stop", 991.0, -7.7),
    ("Kirchbaunaer_markt_stop", 1071.6, 204.5),
    ("FEA_europaplatz_stop", 855.6, -360.5),
    ("Altenritter_rathaus_stop", 1202.0, -586.7),
    ("Nordhoff_stop", 1189.9, -562.9),
    ("Arrows_Kirchbaunaer_1000_30", 998.0, 22.0),
]:
    cnt = sum(1 for dx in (-1,0,1) for dz in (-1,0,1) if has_m20(wx+dx, wz+dz))
    print(f"{name:32s} ({wx:7.1f},{wz:7.1f}): marks20 3x3 hits = {cnt}/9")
