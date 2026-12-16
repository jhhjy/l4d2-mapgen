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
import shutil
import struct
import subprocess
import tempfile

BASE = 12


def compile_bsp(vbsp, game, vmf):
    """在独立临时目录里跑 vbsp 做开口检测，返回 (bsp 路径, 临时目录)。

    检测用的 vbsp 会在 VMF 旁边写一份 ``<name>.log``（且多次调用是追加的）。
    以前直接在输出目录编译，这份检测日志会和最终 build.ps1 的编译日志混在一起，
    门禁按整篇日志数 "bounds out of range" 时会把检测阶段的噪声算到成品头上。
    临时目录隔离后，输出目录里只留最终编译日志。
    """
    work = tempfile.mkdtemp(prefix="sanitize_")
    base = os.path.splitext(os.path.basename(vmf))[0]
    tmp_vmf = os.path.join(work, base + ".vmf")
    shutil.copyfile(vmf, tmp_vmf)
    subprocess.run([vbsp, "-game", game, tmp_vmf], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.join(work, base + ".bsp"), work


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
    """产出 (start, end, block)。

    start 必须指向 ``solid`` 关键字开头（m.start()），而不是开括号位置；
    否则整块删除时会把 ``solid`` 关键字留在文本里，形成没有大括号、没有 side
    的空 solid 桩，vbsp 解析这种退化笔刷会报 "Brush N: bounds out of range"。
    """
    for m in re.finditer(r"\bsolid\s*\{", text):
        s = m.start()
        brace = m.end() - 1
        dep = 0
        i = brace
        while i < len(text):
            if text[i] == "{":
                dep += 1
            elif text[i] == "}":
                dep -= 1
                if dep == 0:
                    break
            i += 1
        yield s, i + 1, text[s:i + 1]


def strip_orphan_solids(text):
    """防御性清扫：删掉 ``solid`` 关键字后不紧跟 ``{`` 的空桩。

    正常 solid 下一行必然是 ``{``；空桩（历史删除残留 / 退化占位）后面直接又是
    ``solid`` 或 EOF。这类桩没有任何 side，vbsp 会当退化刷子报 bounds out of range。
    """
    lines = text.splitlines(keepends=True)
    out = []
    n = len(lines)
    i = 0
    while i < n:
        if lines[i].strip() == "solid":
            j = i + 1
            while j < n and lines[j].strip() == "":
                j += 1
            if j >= n or lines[j].strip() != "{":
                # 丢弃空桩行及其后紧跟的空行，不留外壳
                i = j
                continue
        out.append(lines[i])
        i += 1
    return "".join(out)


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
        bsp, work = compile_bsp(a.vbsp, a.game, vmf)
        bad = bsp_bad_planes(bsp)
        shutil.rmtree(work, ignore_errors=True)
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
    # 收尾清扫：去掉任何残留的空 solid 桩（删除边界 / 历史产物都兜底）
    text = open(vmf, encoding="utf-8", errors="ignore").read()
    text = strip_orphan_solids(text)
    open(vmf, "w", encoding="utf-8", newline="").write(text)
    if out != vmf:
        open(out, "w", encoding="utf-8", newline="").write(open(vmf, encoding="utf-8", errors="ignore").read())


main()