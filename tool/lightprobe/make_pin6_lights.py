# -*- coding: utf-8 -*-
"""R550：生成 `_r534_wedge_wall_pin6_lights` —— 只改 191 个点光源（light / light_spot）。

每个点光源实体：
  1) 补/改 `_distance` "600"（原有值一律覆盖成 600，R550 要求统一）
  2) 补 `_fifty_percent_distance` "300"
  3) 补 `_zero_percent_distance` "600"
  4) `_light` 的第 4 个值（亮度）× 0.3、四舍五入、下限 1（117 → 35，与 R550 的 117→35 完全一致）
  5) `_lightHDR` 不动（原本 "-1 -1 -1 1" 的保持；缺失的也保持缺失，等同让 HDR 跟随 LDR）

不动：light_environment、几何、UV、雾、曝光锁、tonemap。
用法: python tool/lightprobe/make_pin6_lights.py
"""
import hashlib
import os
import re
import shutil
import time
from collections import Counter

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4b"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin6_lights"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin4b.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin6_lights.vmf")

FACTOR = 0.3           # 亮度缩放（117 → 35.1 → 35）
DIST = b"600"
HALF = b"300"
ZERO = b"600"


def match_brace(b, s):
    lvl, i = 0, s
    while i < len(b):
        c = b[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("unbalanced")


def scale_brightness(val: bytes):
    """把 '255 240 210 117' 的第 4 个值 ×0.3，返回 (新串, 旧亮度, 新亮度)"""
    parts = val.split(b" ")
    if len(parts) != 4:
        return val, None, None
    try:
        b0 = float(parts[3])
    except ValueError:
        return val, None, None
    nb = max(1, int(round(b0 * FACTOR)))
    parts[3] = str(nb).encode()
    return b" ".join(parts), int(b0), nb


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))

    # 收集点光源实体区间（从后往前改，避免下标位移）
    targets = []
    for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', buf):
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        cm = re.search(rb'"classname"\s+"([^"]*)"', buf[lb:rb])
        if cm and cm.group(1) in (b"light", b"light_spot"):
            targets.append((m.start(), lb, rb, cm.group(1).decode()))
    print("点光源实体数:", len(targets), Counter(t[3] for t in targets))

    out = buf
    bright_map = Counter()
    n_dist_replaced = 0
    n_dist_added = 0
    n_half_added = 0
    n_zero_added = 0
    for start, lb, rb, cls in sorted(targets, key=lambda x: -x[1]):
        body = out[lb:rb]
        # 4) 亮度
        m = re.search(rb'"_light"\s+"([^"]*)"', body)
        if m:
            new_val, oldb, newb = scale_brightness(m.group(1))
            body = body[:m.start(1)] + new_val + body[m.end(1):]
            if oldb is not None:
                bright_map[(oldb, newb)] += 1
        # 1) _distance 覆盖（存在则替换，不存在则登记待插入）
        m = re.search(rb'"_distance"\s+"([^"]*)"', body)
        if m:
            body = body[:m.start(1)] + DIST + body[m.end(1):]
            n_dist_replaced += 1
            need = []
        else:
            need = [b'\t"_distance" "' + DIST + b'"']
            n_dist_added += 1
        # 2)3) 两个百分比距离
        for key, val in ((b"_fifty_percent_distance", HALF), (b"_zero_percent_distance", ZERO)):
            pat = b'"' + key + b'"'
            if pat in body:
                body = re.sub(pat + rb'\s+"[^"]*"', b'"' + key + b'" "' + val + b'"', body)
            else:
                need.append(b'\t"' + key + b'" "' + val + b'"')
                if key == b"_fifty_percent_distance":
                    n_half_added += 1
                else:
                    n_zero_added += 1
        # 插入缺失键：实体块最后一个 '}' 之前
        if need:
            idx = body.rfind(b"}")
            body = body[:idx] + b"\n".join(need) + b"\n" + body[idx:]
        out = out[:lb] + body + out[rb:]

    print("\n_distance 覆盖 %d 个 / 新增 %d 个（合计应 191）" % (n_dist_replaced, n_dist_added))
    print("_fifty_percent_distance 新增 %d；_zero_percent_distance 新增 %d" % (n_half_added, n_zero_added))
    print("\n亮度映射（旧→新，实体数）：")
    for (o, n), c in sorted(bright_map.items(), key=lambda x: -x[1]):
        print("  %4d → %-4d  %3d 个" % (o, n, c))

    os.makedirs(DST_DIR, exist_ok=True)
    open(DST, "wb").write(out)
    st = os.stat(DST)
    print("\n落盘: %s" % DST)
    print("大小: %d B（源 %d B，差 %+d B）" % (st.st_size, len(buf), st.st_size - len(buf)))
    print("mtime: %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
    print("sha256: %s" % hashlib.sha256(out).hexdigest())

    # 回读
    chk = open(DST, "rb").read()
    print("\n回读复核")
    print("  _distance 总数: %d（应 191，不含 light_environment）" % chk.count(b'"_distance"'))
    print("  _fifty_percent_distance: %d（应 191）" % chk.count(b'"_fifty_percent_distance"'))
    print("  _zero_percent_distance: %d（应 191）" % chk.count(b'"_zero_percent_distance"'))
    print("  _quadratic: %d（应 0）" % chk.count(b'"_quadratic"'))
    print("  _inner_cone / _cone: %d / %d（light_spot 原本就有，未新增）"
          % (chk.count(b'"_inner_cone"'), chk.count(b'"_cone"')))
    print("  花括号平衡: %d（应 0）" % (chk.count(b"{") - chk.count(b"}")))
    print("  side 关键字: %d（应 25,854）" % len(re.findall(rb'(?m)^[ \t]*side[ \t]*\r?$', chk)))
    print("  solid 块数: %d（应 4,545）" % len(re.findall(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', chk)))
    print("  tile/yellow02: %d（应 0）" % chk.count(b"tile/yellow02"))
    for pat in [b'"_light" "255 222 170 220"', b'"_ambient" "130 140 155 92"',
                b"SetAutoExposureMin,1,0,-1", b"SetAutoExposureMax,1,0,-1"]:
        print("  %-34s %d（应 1）" % (pat.decode(), chk.count(pat)))

    # 亮度分布回读（点光源）
    after = Counter()
    for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', chk):
        lb = chk.index(b"{", m.start())
        rb2 = match_brace(chk, lb)
        cm = re.search(rb'"classname"\s+"([^"]*)"', chk[lb:rb2])
        if cm and cm.group(1) in (b"light", b"light_spot"):
            lm = re.search(rb'"_light"\s+"([^"]*)"', chk[lb:rb2])
            if lm:
                after[lm.group(1).decode()] += 1
    print("\n[改后点光源亮度分布]")
    for v, c in after.most_common():
        print("  %-24s %4d 个" % (v, c))

    stats = os.path.join(SRC_DIR, "golden_medium_wall_pin4b.gen.stats.json")
    if os.path.exists(stats):
        shutil.copy2(stats, os.path.join(DST_DIR, "golden_medium_wall_pin6_lights.gen.stats.json"))


if __name__ == "__main__":
    main()