# -*- coding: utf-8 -*-
"""VMF 开口刷子清洗器（用 vbsp + BSP 平面做判据，不靠猜）：
   1) 编译 VMF；
   2) 读 BSP，找出带 |dist|>16384 平面的刷子，取其真实平面集合；
   3) 在 VMF 里找平面能对上的 solid，整块删掉；
   4) 重编译，直到没有远平面（最多 4 轮）。
   用法：python sanitize_vmf.py --vmf a.vmf --vbsp <vbsp.exe> --game <left4dead2> [--out a.vmf]
   说明：删掉的都是"平面围不出有限体积"的退化刷子（画面上本来就是薄的看不见的碎片）。
"""
import argparse
import math
import os
import re
import struct
import subprocess

BASE = 12


def compile_bsp(vbsp, game, vmf):
    subprocess.run([vbsp, "-game", game, vmf], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.splitext(vmf)[0] + ".bsp"


def bsp_bad_planes(bsp):
    """返回 [(planes...) ]，每一项是一把坏刷子的真实平面（nx,ny,nz,d）。"""
    d = open(bsp, "rb").read()
    lu = lambda i: struct.unpack_from("<iiii", d, BASE + i * 16)[:2]
    po, pl = lu(1)
    bo, bl = lu(18)
    so, sl = lu(19)
    planes = [struct.unpack_from("<ffffi", d, po + i * 20) for i in range(pl // 20)]
    out = []
    for bi in range(bl // 12):
        first, num, _c = struct.unpack_from("<iii", d, bo + bi * 12)
        real, far = [], 0
        for si in range(num):
            pn = struct.unpack_from("<h", d, so + (first + si) * 8)[0]
            if not (0 <= pn < len(planes)):
                continue
            n = planes[pn]
            if abs(n[3]) > 16384:
                far += 1
            else:
                real.append((n[0], n[1], n[2], n[3]))
        if far >= 2 and len(real) >= 3:
            out.append(real)
    return out


def solid_planes(block):
    ps = []
    for pm in re.finditer(r'"plane"\s*"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', block):
        p = [float(x) for x in pm.groups()]
        p1, p2, p3 = p[0:3], p[3:6], p[6:9]
        u = [p2[k] - p1[k] for k in range(3)]
        v = [p3[k] - p1[k] for k in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        ln = math.hypot(*n)
        if ln < 1e-9:
            continue
        n = [x / ln for x in n]
        d = sum(n[k] * p1[k] for k in range(3))
        ps.append((n[0], n[1], n[2], d))
    return ps


def match_count(a, b):
    hit = 0
    for p in b:
        for q in a:
            dot = p[0] * q[0] + p[1] * q[1] + p[2] * q[2]
            # 允许法线方向相反：vbsp 会把平面统一朝外，VMF 里是朝内
            if (dot > 0.995 and abs(p[3] - q[3]) < 30.0) or (dot < -0.995 and abs(p[3] + q[3]) < 30.0):
                hit += 1
                break
    return hit


def iter_solids(text):
    """产出 (start, end, block)。"""
    for m in re.finditer(r"\bsolid\s*\{", text):
        s = m.end() - 1
        dep = 0
        i = s
        while i < len(text):
            if text[i] == "{":
                dep += 1
            elif text[i] == "}":
                dep -= 1
                if dep == 0:
                    break
            i += 1
        yield s, i + 1, text[s:i + 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vmf", required=True)
    ap.add_argument("--vbsp", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    vmf = a.vmf
    out = a.out or a.vmf
    total = 0
    for rnd in range(4):
        bsp = compile_bsp(a.vbsp, a.game, vmf)
        bad = bsp_bad_planes(bsp)
        if not bad:
            print("第 %d 轮：无开口刷子，收工（累计删 %d 把）" % (rnd + 1, total))
            break
        text = open(vmf, encoding="utf-8", errors="ignore").read()
        spans = []
        for s, e, blk in iter_solids(text):
            sp = solid_planes(blk)
            if not sp:
                continue
            for bp in bad:
                need = max(3, min(len(bp) - 1, 4))
                if match_count(sp, bp) >= need:
                    spans.append((s, e))
                    break
        if not spans:
            print("第 %d 轮：BSP 有 %d 把开口刷子但 VMF 对不上，停手" % (rnd + 1, len(bad)))
            break
        for s, e in sorted(spans, reverse=True):
            text = text[:s] + text[e:]
        open(vmf, "w", encoding="utf-8", newline="").write(text)
        total += len(spans)
        print("第 %d 轮：删 %d 把（BSP 侧 %d 把开口）" % (rnd + 1, len(spans), len(bad)))
    if out != vmf:
        open(out, "w", encoding="utf-8", newline="").write(open(vmf, encoding="utf-8", errors="ignore").read())


main()