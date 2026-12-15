#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R537 前置：白盒子立面溯源（只读 VMF）

要回答的是"33 栋里几栋是纯白无纹理盒子、对应哪个材质名"。
做法：楔形版把每栋楼做成一个 func_detail 实体，所以按实体切块 → 块内 solid 的
竖直面材质直方图 → 该栋楼的主立面材质。竖直面判定用面的法线 z 分量（|nz|<0.7）。
"""
import collections
import json
import os
import re
import sys

VMF = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\golden_medium.vmf"
STATS = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\golden_medium.gen.stats.json"


def blocks(text, kw):
    """按独立成行的关键字切出 {...} 块，返回块列表"""
    out = []
    for m in re.finditer(r'(?m)^[ \t]*' + kw + r'[ \t]*\r?\n[ \t]*\{', text):
        i = text.find("{", m.start())
        d, j = 0, i
        while j < len(text):
            if text[j] == "{":
                d += 1
            elif text[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        out.append(text[i:j + 1])
    return out


def plane_n(pl):
    """从 plane 三点算法线 z 分量（VMF 里 (p1 p3 p2) 顺序，法线朝笔刷内 → 取反得朝外）"""
    m = re.match(r'\(([^)]*)\)\s*\(([^)]*)\)\s*\(([^)]*)\)', pl)
    if not m:
        return 0.0
    pts = []
    for g in m.groups():
        try:
            pts.append([float(x) for x in g.split()])
        except Exception:
            return 0.0
    a, b, c = pts
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    nz = u[0] * v[1] - u[1] * v[0]
    ln = (nz ** 2) ** 0.5
    return abs(nz / ln) if ln else 0.0


def side_info(blk):
    """返回 [(material, nz_abs)]"""
    out = []
    for sm in re.finditer(r'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{', blk):
        i = blk.find("{", sm.start())
        d, j = 0, i
        while j < len(blk):
            if blk[j] == "{":
                d += 1
            elif blk[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        s = blk[i:j + 1]
        mat = re.search(r'"material"\s+"([^"]+)"', s)
        pl = re.search(r'"plane"\s+"([^"]+)"', s)
        if mat and pl:
            out.append((mat.group(1).lower(), plane_n(pl.group(1))))
    return out


def main():
    text = open(VMF, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")
    ents = blocks(text, "entity")
    print(f"实体块 {len(ents)}")
    # func_detail 实体：取 classname 与块内 solid 的竖直面材质
    rows = []
    for e in ents:
        cls = re.search(r'"classname"\s+"([^"]+)"', e)
        if not cls or cls.group(1) != "func_detail":
            continue
        hist = collections.Counter()
        xs, ys, zs = [], [], []
        for sb in blocks(e, "solid"):
            for mat, nz in side_info(sb):
                if nz < 0.7:                       # 竖直面
                    hist[mat] += 1
            for pm in re.finditer(r'"plane"\s+"\(([^)]*)\)\s*\(([^)]*)\)\s*\(([^)]*)\)"', sb):
                for g in pm.groups():
                    try:
                        v = [float(x) for x in g.split()]
                        xs.append(v[0]); ys.append(v[1]); zs.append(v[2])
                    except Exception:
                        pass
        if not hist:
            continue
        top = hist.most_common(3)
        rows.append({
            "cx": (min(xs) + max(xs)) / 2 if xs else 0,
            "cy": (min(ys) + max(ys)) / 2 if ys else 0,
            "zmax": max(zs) if zs else 0,
            "wall_faces": sum(hist.values()),
            "top": top,
        })
    print(f"func_detail 带立面面的实体 {len(rows)} 个\n")

    # 总量直方图：全图竖直面按材质
    total = collections.Counter()
    for e in ents:
        cls = re.search(r'"classname"\s+"([^"]+)"', e)
        name = cls.group(1) if cls else "?"
        for sb in blocks(e, "solid"):
            for mat, nz in side_info(sb):
                if nz < 0.7:
                    total[(name, mat)] += 1
    print("全图竖直面按 (容器, 材质) 前 12：")
    for (c, m), n in total.most_common(12):
        print(f"  {c:<14} {m:<34} {n}")

    print("\n各 func_detail（按中心点排序）主立面材质：")
    rows.sort(key=lambda r: (r["cy"], r["cx"]))
    for i, r in enumerate(rows, 1):
        tops = " / ".join(f"{m}×{n}" for m, n in r["top"])
        print(f"  #{i:02d} 中心({r['cx']:8.0f},{r['cy']:8.0f}) 顶 z={r['zmax']:6.0f}  竖直面 {r['wall_faces']:3d}  {tops}")

    # 与 faceTags 的 33 栋对照
    if os.path.exists(STATS):
        st = json.load(open(STATS, encoding="utf-8"))
        tags = st.get("faceTags") or []
        print(f"\nfaceTags {len(tags)} 条，building 取值 {sorted({t.get('building') for t in tags})[:8]} ...")
        per = collections.defaultdict(lambda: collections.Counter())
        for t in tags:
            per[t.get("building")][t.get("kind")] += 1
        print(f"faceTags 覆盖建筑 {len(per)} 栋")
    return 0


if __name__ == "__main__":
    sys.exit(main())