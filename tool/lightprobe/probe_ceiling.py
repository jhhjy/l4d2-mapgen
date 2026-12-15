# -*- coding: utf-8 -*-
# probe_ceiling.py —— 找 D2_08 / D3_05 头顶那块天花板 solid（为"开天井"做准备）
# 注意：coord2map 生成的 VMF 用 `solid {}` 而不是 Hammer 的 `brush {}`，这里是花括号配平解析
import io, re, sys

P = sys.argv[1]
CAMS = [("D2_08", 1812.5, 75.0, 502.0), ("D3_05", 3050.0, 1150.0, 484.0)]

t = io.open(P, encoding="utf-8", errors="ignore").read()
i = t.find("\nworld\n")
world_start = t.find("{", i)


def blocks(txt, kw):
    """取出所有顶层 `kw { ... }` 块（花括号配平），返回 [(起始位置, 块内文本)]"""
    out = []
    pos = 0
    pat = re.compile(r'\n\s*' + kw + r'\s*\n\s*\{')
    while True:
        m = pat.search(txt, pos)
        if not m:
            break
        j = txt.find("{", m.start())
        depth = 0
        for k in range(j, len(txt)):
            if txt[k] == "{":
                depth += 1
            elif txt[k] == "}":
                depth -= 1
                if depth == 0:
                    out.append((m.start(), txt[j + 1:k]))
                    pos = k + 1
                    break
        else:
            break
    return out


solids = blocks(t[world_start:], "solid")
print("world solid 总数", len(solids))

PLRE = re.compile(r'"plane"\s+"\(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\)\s*\(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\)\s*\(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\)"')
rows = []
for off, b in solids:
    bid = re.search(r'"id"\s+"(\d+)"', b)
    mats = set(m.lower() for m in re.findall(r'"material"\s+"([^"]+)"', b))
    xs = []; ys = []; zs = []
    for pl in PLRE.findall(b):
        v = [float(x) for x in pl]
        for n in range(0, 9, 3):
            xs.append(v[n]); ys.append(v[n + 1]); zs.append(v[n + 2])
    if not xs:
        continue
    rows.append([bid.group(1) if bid else "?", (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), mats])

for name, cx, cy, cz in CAMS:
    print("\n===== %s 机位 (%.1f, %.1f, %.1f) 上方覆盖的 solid =====" % (name, cx, cy, cz))
    hit = [r for r in rows
           if r[1][0] - 1 <= cx <= r[1][1] + 1 and r[1][2] - 1 <= cy <= r[1][3] + 1 and r[1][4] > cz + 20]
    hit.sort(key=lambda r: r[1][4])
    for bid, bb, mats in hit[:16]:
        print("  id=%-6s x[%9.1f,%9.1f] y[%9.1f,%9.1f] z[%7.1f,%7.1f] 离头顶 %5.1fu 厚 %5.1fu  %s"
              % (bid, bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], bb[4] - cz, bb[5] - bb[4], ",".join(sorted(mats))[:60]))
    if not hit:
        print("  （没有 solid 覆盖该 (x,y) 且高于机位 20u）")