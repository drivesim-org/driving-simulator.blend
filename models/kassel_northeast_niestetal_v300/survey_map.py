# Uebersichtskarte: Gebaeude (FSB-Dachdreiecke), Strassen, vorhandene Landmark-Masken
import json, os, math, sys, fcntl
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu
X0,X1,Z0,Z1 = 7410,10400,-10500,-6910
S=1.5
W=int((X1-X0)/S); H=int((Z1-Z0)/S)
img=Image.new("RGB",(W,H),(30,34,30)); dr=ImageDraw.Draw(img)
def P(x,z): return ((x-X0)/S,(z-Z0)/S)
for ix in range(int(math.floor(X0/500))+400, int(math.floor(X1/500))+401):
    for iz in range(int(math.floor(Z0/500))+400, int(math.floor(Z1/500))+401):
        p=f"{fsu.FSB_CACHE}/{ix}_{iz}.fsb"
        if not os.path.exists(p): continue
        hdr,pl=fsu._read_fsb(p); secs=hdr["sections"]
        tcx,tcz,yb=float(hdr["cx"]),float(hdr["cz"]),float(hdr["yBase"])
        if "ground_pos" in secs and "ground_idx" in secs:
            gp=fsu._decode_section(pl,secs["ground_pos"]).reshape(-1,3)
            gi=fsu._decode_section(pl,secs["ground_idx"]).reshape(-1,3)
            gm=fsu._decode_section(pl,secs["ground_mat"]) if "ground_mat" in secs else None
            gx=tcx+gp[:,0]*0.02; gz=tcz+gp[:,2]*0.02
            for k,t in enumerate(gi):
                col=(80,80,86) if (gm is None or gm[k]==0) else (120,120,124)
                dr.polygon([P(gx[t[j]],gz[t[j]]) for j in range(3)], fill=col)
        if "bldg_pos" not in secs: continue
        bp=fsu._decode_section(pl,secs["bldg_pos"]).reshape(-1,3)
        bi=fsu._decode_section(pl,secs["bldg_idx"]).reshape(-1,3)
        bx=tcx+bp[:,0]*0.02; by=yb+bp[:,1]*0.01; bz=tcz+bp[:,2]*0.02
        for t in bi:
            p0=np.array([bx[t[0]],by[t[0]],bz[t[0]]]);p1=np.array([bx[t[1]],by[t[1]],bz[t[1]]]);p2=np.array([bx[t[2]],by[t[2]],bz[t[2]]])
            n=np.cross(p1-p0,p2-p0); l=np.linalg.norm(n)
            if l<1e-5 or abs(n[1]/l)<0.25: continue
            dr.polygon([P(bx[t[j]],bz[t[j]]) for j in range(3)], fill=(220,150,90))
print("keys", list(secs.keys()))
with open("/tmp/drivesim_landmarks.lock","w") as lf:
    fcntl.flock(lf.fileno(), fcntl.LOCK_SH); lm=json.load(open(fsu.LANDMARKS_JSON)); fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
for b in lm["buildings"]:
    ms=list(b.get("masks",[]))+([b["mask"]] if "mask" in b else [])
    for m in ms:
        if m["minX"]<=X1 and m["maxX"]>=X0 and m["minZ"]<=Z1 and m["maxZ"]>=Z0:
            dr.rectangle([P(m["minX"],m["minZ"]),P(m["maxX"],m["maxZ"])], outline=(255,40,40))
    for m in b.get("clearTrees",[]):
        pass
for x in range(7500,10400,500):
    dr.line([P(x,Z0),P(x,Z1)],fill=(60,60,160))
    dr.text(P(x+3,Z0+3),str(x),fill=(200,200,255))
for z in range(-10500,-6900,500):
    dr.line([P(X0,z),P(X1,z)],fill=(60,60,160))
    dr.text(P(X0+3,z+3),str(z),fill=(200,200,255))
img.save("diag_maps/zone_overview.png")
print(W,H)
