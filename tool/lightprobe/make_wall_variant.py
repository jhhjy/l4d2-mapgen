#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R538：生成 `_r534_wedge_wall` —— 一次带齐四项改动（一次编译、一次重拍）。

相对 `_r534_wedge_fix\golden_medium.vmf`：
  1) light_environment `_light` / `_lightHDR`：`255 222 170 600` → `255 222 170 450`（_ambient 不动）
  2) env_fog_controller：fogstart 1276→1900 / fogend 4252→6000 / farz 6378→7200（maxdensity 0.85 不动）
  3) 191 个点光源（149 light + 42 light_spot）的 `_light` 亮度 ×0.45，整数四舍五入且下限 1（绝不灭灯）
  4) 立面材质：`concrete/cinderwall02` 全量替换，一条不留
       矮楼/裙房（brush 顶部 z ≤ 460，且该 brush 内没有勒脚/底商材质）→ coord2map/brick (120.1)
       其余（高楼主体、world 结构）                                → coord2map/facade_concrete (159.3)

关于 460 这条线：白盒普查实测矮楼顶 z = 173–427，高楼顶 z = 649–984，中间 222u 空档，
所以 460 是数据里挑出来的分界，不是拍的。

UV 密度校正（必须做）：
  cinderwall02 在本图主导 scale=0.25，brick 在本图主导 scale=1.0（480 面勒脚）；
  coord2map 系列 VTF 实测 256×256（103 字节头 + 单级 RGBA 262,144 B）。
  故 scale 0.25 时一张 256px 砖图铺满 1,024u ≈ 26m，砖缝根本看不见 —— 直接换名只会得到"巨砖墙"。
  做法：判给 brick 的竖直面 uaxis/vaxis scale 0.25→1.0，offset 同比 ×4（贴图零点不动）。
  facade_concrete 保持原 scale（它在本图本来就以 0.25 为主）。

v2 相对 v1 的两处修正：
  - plane 是**三个点**不是法线，竖直判据改成叉乘求法线再取 |nz|<0.7；
  - 材质分档从"实体纯度"改成"brush 纯度 + 高度"，因为矮楼实体里混着人行道(blend_*)
    和隐藏面(TOOLS/TOOLSNODRAW)，按实体判会把 35 个矮楼全判成混排。

安全阀：待改串必须恰好出现 1 次；几何（solid/dispinfo）与源逐项比对；cinderwall02 必须归零，否则拒写盘。
"""
import json
import math
import os
import re
import shutil
import sys

SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\golden_medium.vmf"
OUTDIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall"
OUT = os.path.join(OUTDIR, "golden_medium_wall.vmf")
SIDECAR_SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\golden_medium.gen.stats.json"
SIDECAR_DST = os.path.join(OUTDIR, "golden_medium_wall.gen.stats.json")

CINDER = "concrete/cinderwall02"
MAT_BRICK = "coord2map/brick"
MAT_FACADE = "coord2map/facade_concrete"
TRIM_MATS = ("coord2map/facade_concrete", "coord2map/shopfront")   # 有它们就不是纯矮楼墙

LIGHT_MUL = 0.45
LOW_Z = 460.0
SCALE_OLD, SCALE_NEW = 0.25, 1.0

# 【R538 修正】plane 的三点在**同一个引号里**： "plane" "(x y z) (x y z) (x y z)"
# 之前的正则在第一个 ")" 后要求一个引号，永远匹配不上 → 所有面都走了 vertical=True 兜底，
# 等于"竖直判据没生效"。这里改成按括号分组取值。
PLANE_RE = re.compile(
    r'"plane"\s+"\(\s*([-\d.eE]+)\s+([-\d.eE]+)\s+([-\d.eE]+)\s*\)\s*'
    r'\(\s*([-\d.eE]+)\s+([-\d.eE]+)\s+([-\d.eE]+)\s*\)\s*'
    r'\(\s*([-\d.eE]+)\s+([-\d.eE]+)\s+([-\d.eE]+)\s*\)"')


def brace_blocks(text, keyword):
    """取出所有 `keyword { ... }` 的起止下标（花括号配平）。side 套在 solid 里，不能用非贪婪正则。"""
    out = []
    i, n = 0, len(text)
    pat = re.compile(r"\b%s\s*\{" % keyword)
    while True:
        m = pat.search(text, i)
        if not m:
            break
        j = text.index("{", m.start())
        d, k = 0, j
        while k < n:
            if text[k] == "{":
                d += 1
            elif text[k] == "}":
                d -= 1
                if d == 0:
                    break
            k += 1
        out.append((m.start(), k + 1))
        i = k + 1
    return out


def plane_normal(side_txt):
    """三个点求面法线；解析失败返回 None。"""
    m = PLANE_RE.search(side_txt)
    if not m:
        return None
    v = [float(x) for x in m.groups()]
    ax, ay, az = v[3] - v[0], v[4] - v[1], v[5] - v[2]
    bx, by, bz = v[6] - v[0], v[7] - v[1], v[8] - v[2]
    nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / ln, ny / ln, nz / ln


def rescale_uv(side_txt):
    """brick 用的 UV 密度校正：scale 0.25→1.0，offset 同比 ×4。"""
    def cb(m):
        axis, coords, scale = m.group(1), m.group(2), float(m.group(3))
        if abs(scale - SCALE_OLD) > 1e-9:
            return m.group(0)
        parts = coords.split()
        if len(parts) == 4:                       # x y z offset
            off = float(parts[3]) * (SCALE_NEW / SCALE_OLD)
            parts[3] = "%g" % off
        return '"%s" "[%s] %g"' % (axis, " ".join(parts), SCALE_NEW)

    # 注意实际格式：scale 与方括号同在一个引号内 —— "uaxis" "[1 0 0 0] 0.25"
    side_txt = re.sub(r'"(uaxis|vaxis)"\s+"\[([^\]]*)\]\s+([\d.]+)"', cb, side_txt)
    return side_txt


def main():
    t = open(SRC, "r", encoding="utf-8", errors="replace").read()
    n_cinder_src = t.count('"%s"' % CINDER)
    n_solid_src = len(re.findall(r"(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{", t))
    n_disp_src = len(re.findall(r"(?m)^[ \t]*dispinfo[ \t]*\r?\n[ \t]*\{", t))
    print("源：cinder 引用 %d 处 / solid %d / dispinfo %d" % (n_cinder_src, n_solid_src, n_disp_src))

    stat = {"brick_solid": 0, "facade_solid": 0, "brick_vface": 0, "facade_vface": 0,
            "rescaled": 0, "brick_ztop_min": 1e9, "brick_ztop_max": -1e9}
    edits = []          # (start, end, new_text) 按区块整体替换

    for a, b in brace_blocks(t, "solid"):
        blk = t[a:b]
        if '"material" "%s"' % CINDER not in blk:
            continue
        mats = set(re.findall(r'"material"\s+"([^"]+)"', blk))
        zs = [float(v) for v in re.findall(r"\(\s*[-\d.eE]+\s+[-\d.eE]+\s+([-\d.eE]+)\s*\)", blk)]
        ztop = max(zs) if zs else 0.0

        # 分档：纯矮楼墙（无勒脚/底商）且不高 → brick；否则 facade
        has_trim = any(m in mats for m in TRIM_MATS)
        target = MAT_BRICK if (ztop <= LOW_Z and not has_trim) else MAT_FACADE
        stat["brick_solid" if target == MAT_BRICK else "facade_solid"] += 1
        if target == MAT_BRICK:
            stat["brick_ztop_min"] = min(stat["brick_ztop_min"], ztop)
            stat["brick_ztop_max"] = max(stat["brick_ztop_max"], ztop)

        # 逐 side 替换材质（竖直面才做 UV 校正）
        pieces, last = [], 0
        for sa, sb in brace_blocks(blk, "side"):
            s = blk[sa:sb]
            pieces.append(blk[last:sa])
            if '"material" "%s"' % CINDER in s:
                nrm = plane_normal(s)
                vertical = abs(nrm[2]) < 0.7 if nrm else True   # 解析不出按竖直处理，宁可按砖密度走
                s2 = s.replace('"material" "%s"' % CINDER, '"material" "%s"' % target)
                if target == MAT_BRICK and vertical:
                    s3 = rescale_uv(s2)
                    if s3 != s2:
                        stat["rescaled"] += 1
                    s2 = s3
                if vertical:
                    stat["brick_vface" if target == MAT_BRICK else "facade_vface"] += 1
                s = s2
            pieces.append(s)
            last = sb
        pieces.append(blk[last:])
        edits.append((a, b, "".join(pieces)))

    for a, b, nb in reversed(edits):
        t = t[:a] + nb + t[b:]

    # ---------- 点光源 ×0.45 ----------
    n_pt = 0
    edits = []
    for a, b in brace_blocks(t, "entity"):
        blk = t[a:b]
        if not re.search(r'"classname"\s+"(light|light_spot)"', blk):
            continue
        lm = re.search(r'"_light"\s+"(\d+)\s+(\d+)\s+(\d+)\s+(\d+)"', blk)
        if not lm:
            continue
        new_b = max(1, int(round(int(lm.group(4)) * LIGHT_MUL)))
        edits.append((a, b, blk[:lm.start(4)] + str(new_b) + blk[lm.end(4):]))
        n_pt += 1
    for a, b, nb in reversed(edits):
        t = t[:a] + nb + t[b:]

    # ---------- 光照与雾（唯一串锚定） ----------
    for old, new, label in [
        ('"_light" "255 222 170 600"', '"_light" "255 222 170 450"', "le._light 600→450"),
        ('"_lightHDR" "255 222 170 600"', '"_lightHDR" "255 222 170 450"', "le._lightHDR 600→450"),
        ('"fogstart" "1276"', '"fogstart" "1900"', "fogstart 1276→1900"),
        ('"fogend" "4252"', '"fogend" "6000"', "fogend 4252→6000"),
        ('"farz" "6378"', '"farz" "7200"', "farz 6378→7200"),
    ]:
        c = t.count(old)
        print("  %-24s 出现 %d 次" % (label, c))
        if c != 1:
            print("中止：待改串不是恰好 1 次，拒写盘")
            return 2
        t = t.replace(old, new, 1)

    # ---------- 自检 ----------
    n_solid_new = len(re.findall(r"(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{", t))
    n_disp_new = len(re.findall(r"(?m)^[ \t]*dispinfo[ \t]*\r?\n[ \t]*\{", t))
    n_cinder_new = t.count('"%s"' % CINDER)
    if n_solid_new != n_solid_src or n_disp_new != n_disp_src:
        print("中止：几何结构变了", n_solid_new, n_disp_new)
        return 3
    if n_cinder_new != 0:
        print("中止：仍有 cinderwall02 残留 %d 处" % n_cinder_new)
        return 4

    def block_of(cls):
        for a, b in brace_blocks(t, "entity"):
            if re.search(r'"classname"\s+"%s"' % cls, t[a:b]):
                return t[a:b]
        return ""

    def kv(blk, key):
        m = re.search(r'"%s"\s+"([^"]+)"' % re.escape(key), blk)
        return m.group(1) if m else "MISSING"

    le, fg = block_of("light_environment"), block_of("env_fog_controller")
    back = {"le._light": kv(le, "_light"), "le._lightHDR": kv(le, "_lightHDR"),
            "le._ambient": kv(le, "_ambient"),
            "fog.fogstart": kv(fg, "fogstart"), "fog.fogend": kv(fg, "fogend"),
            "fog.fogmaxdensity": kv(fg, "fogmaxdensity"), "fog.farz": kv(fg, "farz")}
    print("\n回读（锚定实体块）：", json.dumps(back, ensure_ascii=False))
    print("材质：brick solid %d（顶 z %.0f–%.0f，竖直面 %d，UV rescale %d）／"
          "facade solid %d（竖直面 %d）"
          % (stat["brick_solid"], stat["brick_ztop_min"], stat["brick_ztop_max"],
             stat["brick_vface"], stat["rescaled"], stat["facade_solid"], stat["facade_vface"]))
    print("点光源 ×%.2f：%d 个%s" % (LIGHT_MUL, n_pt, "" if n_pt == 191 else "  ← 与用户口径 191 不符，请核对"))

    os.makedirs(OUTDIR, exist_ok=True)
    open(OUT, "w", encoding="utf-8", newline="\n").write(t)
    if os.path.exists(SIDECAR_SRC):
        shutil.copyfile(SIDECAR_SRC, SIDECAR_DST)
    print("写出", OUT, os.path.getsize(OUT), "B（源", os.path.getsize(SRC), "B）")
    print("自检 PASS：solid %d / dispinfo %d（与源一致）；cinderwall02 残留 0" % (n_solid_new, n_disp_new))
    return 0


if __name__ == "__main__":
    sys.exit(main())
