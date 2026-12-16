#!/usr/bin/env python3
# Survey: FSB building components + roads inside a world box, overview PNG.
import sys, os, math, json, gzip
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
import baunatal_core_fsb_utils as fsu

X0, X1, Z0, Z1 = [float(a) for a in sys.argv[1:5]]
OUT = sys.argv[5]
tiles = [(ix, iz) for ix in range(400 + int(math.floor(X0 / 500)), 400 + int(math.floor(X1 / 500)) + 1)
         for iz in range(400 + int(math.floor(Z0 / 500)), 400 + int(math.floor(Z1 / 500)) + 1)]
res = 1.0
nx, nz = int((X1 - X0) / res), int((Z1 - Z0) / res)
im = Image.new("RGB", (nx, nz), (235, 240, 225))
dr = ImageDraw.Draw(im)
nb = 0
cents = []
for ix, iz in tiles:
    p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
    if not os.path.exists(p):
        continue
    hdr, pl = fsu._read_fsb(p)
    s = hdr["sections"]
    tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
    gp = fsu._decode_section(pl, s["ground_pos"]).reshape(-1, 3)
    gi = fsu._decode_section(pl, s["ground_idx"]).reshape(-1, 3)
    ga = fsu._decode_section(pl, s["ground_a8"])
    wx = tcx + gp[:, 0] * 0.02; wz = tcz + gp[:, 2] * 0.02
    col = {0: (90, 90, 90), 2: (180, 180, 200)}
    for k in range(len(gi)):
        m = int(ga[gi[k, 0]])
        if m not in col and m != 1 and m != 3:
            pass
        if m in col:
            t = gi[k]
            dr.polygon([((wx[i] - X0) / res, (wz[i] - Z0) / res) for i in t], fill=col[m])
    if "bldg_pos" in s:
        bp = fsu._decode_section(pl, s["bldg_pos"]).reshape(-1, 3)
        bi = fsu._decode_section(pl, s["bldg_idx"]).reshape(-1, 3)
        bx = tcx + bp[:, 0] * 0.02; bz = tcz + bp[:, 2] * 0.02
        for t in bi:
            dr.polygon([((bx[i] - X0) / res, (bz[i] - Z0) / res) for i in t], fill=(200, 60, 40))
        inb = (bx >= X0) & (bx <= X1) & (bz >= Z0) & (bz <= Z1)
        nb += int(inb.sum())
d = json.load(gzip.open("/home/user/.cache/drivesim-map/addresses.json.gz", "rt"))
for st in d["streets"]:
    h = st["h"]
    for i in range(0, len(h), 3):
        x, z = h[i + 1], h[i + 2]
        if X0 <= x <= X1 and Z0 <= z <= Z1:
            dr.ellipse([(x - X0) / res - 1, (z - Z0) / res - 1, (x - X0) / res + 1, (z - Z0) / res + 1], fill=(0, 0, 255))
# grid every 100 m
for gx in range(int(math.ceil(X0 / 100)) * 100, int(X1) + 1, 100):
    dr.line([((gx - X0) / res, 0), ((gx - X0) / res, nz)], fill=(150, 200, 150))
    dr.text(((gx - X0) / res + 2, 2), str(gx), fill=(0, 0, 0))
for gz in range(int(math.ceil(Z0 / 100)) * 100, int(Z1) + 1, 100):
    dr.line([(0, (gz - Z0) / res), (nx, (gz - Z0) / res)], fill=(150, 200, 150))
    dr.text((2, (gz - Z0) / res + 2), str(gz), fill=(0, 0, 0))
im.save(OUT)
print("bldg verts in box:", nb, "tiles", tiles)
