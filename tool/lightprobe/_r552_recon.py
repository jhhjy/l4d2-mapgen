# -*- coding: utf-8 -*-
"""R552 立面普查：pin43 里到底有多少块"平墙皮"可以开真洞（只读，不改任何文件）"""
import re, json
from collections import Counter
import numpy as np

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin43\golden_medium_wall_pin43.vmf"
txt = open(BASE, "rb").read().decode("utf-8", "replace")

def solid_spans(t):
    out = []
    for m in re.finditer(r'(?m)^[ \t]*solid[ \t]*\r?$', t):
        s = t.index("{", m.end()); d, i = 0, s
        while i < len(t):
            c = t[i]
            if c == "{": d += 1
            elif c == "}":
                d -= 1
                if d == 0: break
            i += 1
        out.append((m.start(), i + 1))
    return out

def parse_sides(blk):
    sides = []
    for sm in re.finditer(r'side\s*\{(.*?)\n\t\}', blk, re.S):
        sb = sm.group(1)
        pm = re.search(r'"plane"\s+"\s*\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)', sb)
        if not pm: continue
        tri = [[float(x) for x in g.split()] for g in pm.groups()]
        mat = re.search(r'"material"\s+"([^"]+)"', sb).group(1)
        n = np.cross(np.array(tri[1]) - np.array(tri[0]), np.array(tri[2]) - np.array(tri[0]))
        ln = np.linalg.norm(n)
        if ln < 1e-9: continue
        sides.append({"tri": tri, "mat": mat, "n": n / ln})
    return sides

spans = solid_spans(txt)
print("solid %d 块" % len(spans))
panels = []
for si, (s, e) in enumerate(spans):
    blk = txt[s:e]
    sides = parse_sides(blk)
    if len(sides) != 6: continue
    P = np.array([p for sd in sides for p in sd["tri"]])
    bb = [P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()]
    dx, dy, dz = bb[1] - bb[0], bb[3] - bb[2], bb[5] - bb[4]
    if dz < 150: continue
    # 找"薄"的水平轴 = 墙的法线轴
    if dx <= dy * 0.3 and dy >= 150:            # 东西向薄 → 法线 x
        nax, th, L = "x", dx, dy
    elif dy <= dx * 0.3 and dx >= 150:          # 南北向薄 → 法线 y
        nax, th, L = "y", dx, dy
    else:
        continue
    if th > 32: continue
    # 两大面（法线沿 nax 的面）的材质
    want = ("x" if nax == "x" else "y")
    mats = Counter()
    for sd in sides:
        a = int(np.argmax(np.abs(sd["n"])))
        if "xyz"[a] == want:
            mats[sd["mat"]] += 1
    panels.append({"si": si, "span": (s, e), "bbox": bb, "nax": nax, "th": th, "L": L,
                   "area": L * dz, "mats": dict(mats), "z": (bb[4], bb[5])})

print("竖向薄墙皮（dz>=150, 厚<=32）: %d 块" % len(panels))
mc = Counter()
for p in panels:
    for m in p["mats"]: mc[m] += 1
print("\n法线面材质分布 top15:")
for m, c in mc.most_common(15):
    print("  %-42s %4d" % (m, c))
json.dump([{k: (v if k not in ("mats", "span", "bbox", "z") else (v if k != "bbox" else [float(x) for x in v])) for k, v in p.items()} for p in panels],
          open(r"D:\L4D2_Work\repo\tool\lightprobe\_r552_panels_raw.json", "w", encoding="utf-8"),
          ensure_ascii=False, default=float)
print("\n已写 _r552_panels_raw.json")
