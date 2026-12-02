from srctools import vtf
import os, glob

paths = []
for d in [
    r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_signstage\materials\coord2map",
    r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map",
]:
    paths += glob.glob(os.path.join(d, "*.vtf"))

seen = set()
for p in paths:
    key = os.path.basename(p).lower()
    if key in seen:
        continue
    seen.add(key)
    try:
        with open(p, "rb") as f:
            old = vtf.VTF.read(f)
        w, h = old.width, old.height
        src = old.get()
        new = vtf.VTF(w, h, version=(7, 4), fmt=old.format)
        dst = new.get()
        for y in range(h):
            for x in range(w):
                px = src[x, y]
                dst[x, y] = vtf.Pixel(px.r, px.g, px.b, px.a)
        new.compute_mipmaps()\n        with open(p, "wb") as f:
            new.save(f)
        print("converted", p, old.version, "->", new.version)
    except Exception as e:
        print("fail", p, e)

