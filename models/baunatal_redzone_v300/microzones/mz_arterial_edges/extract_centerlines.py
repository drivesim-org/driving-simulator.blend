#!/usr/bin/env python3
"""Extract exact free-strip centerlines per corridor section for builder baselines."""
import math, os, sys
import numpy as np

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MZ = os.path.join(REDZONE_DIR, "microzones/mz_arterial_edges")
for _p in (MZ, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fsb_exact as fx, corridor_scan as cs, site_geometry_probe as sgp

idx = fx.ExactFSBIndex()

def scan_row_x(roi, z, x0, x1, allowed, step=0.1, pad=0.26, dmin=0.50):
    runs=[]; cur=None
    x=x0
    while x <= x1+1e-9:
        h=idx.hits_at(x,z); ms=sorted(set(m for m,_,_ in h))
        ok=False
        if ms and 0 not in ms and set(ms).issubset(set(allowed)):
            if not idx.has_asphalt_pad(x,z,pad=pad) and not fx.in_tha57(x,z,pad=1.0) and not (545<=x<=700 and -75<=z<=75):
                if all((x-gx)**2+(z-gz)**2>=dmin**2 for gx,gz in cs.GULLY):
                    if cs.min_dist_existing(roi,x,z,max_d=dmin+0.4)>=dmin:
                        ok=True
        if ok:
            if cur and x-cur[1]<=step*1.5: cur[1]=x
            else:
                if cur: runs.append(cur)
                cur=[x,x]
        x+=step
    if cur: runs.append(cur)
    return [(round(a,2),round(b,2),round(b-a,2)) for a,b in runs if b-a>=0.5]

def row_poly(name, roi, fixed, axis, r0, r1, allowed, step_scan=1.0, step=0.1, pad=0.26, dmin=0.50, min_w=1.1):
    print(f"\n=== {name} [{roi}] axis={axis} fixed={fixed} allowed={allowed} ===")
    pts=[]
    v=r0
    while v<=r1+1e-9:
        if axis=='z':
            runs=scan_row_x(roi, v, fixed-6.0, fixed+6.0, allowed, step, pad, dmin)
        else:
            # scan along z at fixed x: reuse by swapping
            runs=[]
            cur=None
            z=fixed-6.0
            while z<=fixed+6.0+1e-9:
                h=idx.hits_at(v,z); ms=sorted(set(m for m,_,_ in h))
                ok=False
                if ms and 0 not in ms and set(ms).issubset(set(allowed)):
                    if not idx.has_asphalt_pad(v,z,pad=pad) and all((v-gx)**2+(z-gz)**2>=dmin**2 for gx,gz in cs.GULLY):
                        if cs.min_dist_existing(roi,v,z,max_d=dmin+0.4)>=dmin:
                            ok=True
                if ok:
                    if cur and z-cur[1]<=step*1.5: cur[1]=z
                    else:
                        if cur: runs.append(cur)
                        cur=[z,z]
                z+=step
            if cur: runs.append(cur)
            runs=[(round(a,2),round(b,2),round(b-a,2)) for a,b in runs if b-a>=0.5]
        good=[r for r in runs if r[2]>=min_w]
        if good:
            # choose longest
            r=max(good,key=lambda t:t[2])
            c=0.5*(r[0]+r[1])
            if axis=='z':
                pts.append((round(c,2), round(v,2), r[2]))
            else:
                pts.append((round(v,2), round(c,2), r[2]))
            print(f"  v={v:7.2f} runs={runs} -> center=({pts[-1][0]},{pts[-1][1]}) w={r[2]:.2f}")
        else:
            print(f"  v={v:7.2f} runs={runs}")
        v+=step_scan
    return pts

if __name__=="__main__":
    row_poly("BK_C4", "birken", 1127.0, 'z', -183, -149, [7], 2.0)
    row_poly("NH_C7", "nordhoff", 1170.0, 'z', -370, -342, [7], 2.0)
    row_poly("AR_East2", "altenritter_e", -678.5, 'x', 1025, 1055, [7], 2.0)
    row_poly("AR_East6", "altenritter_e", -677.5, 'x', 1123, 1156, [7], 2.0)
    row_poly("BK_C7", "birken", 1075.0, 'z', -235, -221, [2], 1.0)
    row_poly("NH_C6", "nordhoff", 1115.0, 'z', -450, -434, [2], 1.0)
    row_poly("NH_C0", "nordhoff", 1195.0, 'x', 1179, 1209, [2], 2.0)
    row_poly("AR_C1", "altenritter_e", 1004.0, 'z', -632, -615, [2], 1.0)
    row_poly("FEA_W15", "fea", 233.0, 'z', -302, -225, [7], 4.0)
    row_poly("FEA_C3", "fea", -290.5, 'x', 736, 762, [12], 2.0)
    row_poly("FEA_C3_pad", "fea", -272.0, 'x', 735, 760, [2], 2.0)
    row_poly("FEA_Center", "fea", 553.0, 'z', -238, -222, [7, 9], 2.0, pad=0.26, dmin=0.50, min_w=1.6)
    row_poly("FEA_Center_flat", "fea", 553.0, 'z', -238, -222, [7], 2.0, pad=0.26, dmin=0.50, min_w=1.0)
