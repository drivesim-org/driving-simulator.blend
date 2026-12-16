# Erkundung der Zone: vorhandene Landmarks, Kacheln, Strassen
import json, gzip, os, math, fcntl, collections
X0,X1,Z0,Z1 = 7410,10400,-10500,-6910
LM="/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
with open("/tmp/drivesim_landmarks.lock","w") as lf:
    fcntl.flock(lf.fileno(), fcntl.LOCK_SH)
    lm=json.load(open(LM))
    fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
print("landmarks total", len(lm["buildings"]))
for b in lm["buildings"]:
    ms=list(b.get("masks",[]))
    if "mask" in b: ms.append(b["mask"])
    hit=[m for m in ms if m["minX"]<=X1+50 and m["maxX"]>=X0-50 and m["minZ"]<=Z1+50 and m["maxZ"]>=Z0-50]
    inb = X0-300<=b.get("x",0)<=X1+300 and Z0-300<=b.get("z",0)<=Z1+300
    if hit or inb:
        print(b["id"], b.get("x"), b.get("z"), "nmask_near", len(hit), b.get("radius"))
tiles="/home/user/.cache/drivesim-map/tiles"
ix0=int(math.floor(X0/500))+400; ix1=int(math.floor(X1/500))+400
iz0=int(math.floor(Z0/500))+400; iz1=int(math.floor(Z1/500))+400
have=[(ix,iz) for ix in range(ix0,ix1+1) for iz in range(iz0,iz1+1) if os.path.exists(f"{tiles}/{ix}_{iz}.fsb")]
print("tiles", (ix1-ix0+1)*(iz1-iz0+1), "have", len(have))
ad=json.load(gzip.open("/home/user/.cache/drivesim-map/addresses.json.gz","rt"))
cnt=collections.Counter(); pos=collections.defaultdict(list)
for st in ad["streets"]:
    h=st.get("h",[])
    for i in range(0,len(h)-2,3):
        x,z=float(h[i+1]),float(h[i+2])
        if X0<=x<=X1 and Z0<=z<=Z1:
            cnt[st["n"]]+=1; pos[st["n"]].append((x,z))
for n,c in cnt.most_common(120):
    xs=[p[0] for p in pos[n]]; zs=[p[1] for p in pos[n]]
    print(f"{n:35s} {c:4d}  x {min(xs):.0f}..{max(xs):.0f} z {min(zs):.0f}..{max(zs):.0f}")
