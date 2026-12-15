# -*- coding: utf-8 -*-
"""R546：生成 `_r534_wedge_wall_pin4b`，并把 brick 的 UV 从 1.0 归回 0.25。

改动（其余字节零改动）：
  1) brick 面（材质 coord2map/brick）的 uaxis / vaxis：scale 1 → 0.25；若 offset 非 0 则 ÷4
  2) 不动 _light / _ambient（pin4 已是 255 222 170 220 / 130 140 155 92）
  3) 不动 facade_concrete / roof 的 UV（facade 的 0.25+0.5 混用按裁定记为已知项）

VMF 的 uaxis 真实格式：`"uaxis" "[ax ay az offset] scale"` —— 方括号里第 4 个数是位移(texel)，
方括号后的那个数是 scale。上一轮审计脚本把方括号第 4 位当 scale 读，读到的永远是 0，已在此修正。

用法: python tool/lightprobe/make_pin4b_variant.py
"""
import hashlib
import os
import re
import shutil
import time

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4b"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin4.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin4b.vmf")

TARGET_MAT = b"coord2map/brick"
SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
AXIS_RE = re.compile(rb'"(uaxis|vaxis)"\s+"\[([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)\]\s+([-\d.]+)"')


def match_brace(buf, start):
    lvl, i = 0, start
    while i < len(buf):
        c = buf[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("花括号不配对")


def fix_axis(m):
    """把一条 uaxis/vaxis 字符串改写：scale→0.25，offset（方括号第 4 位）÷4"""
    kind, ax, ay, az, off, scale = m.groups()
    sc = float(scale)
    of = float(off)
    if abs(sc - 1.0) > 1e-9:
        return m.group(0), sc, of, False          # 不是 1.0 的面不动
    new_sc = 0.25
    new_of = of / 4.0
    # 保持原数字风格：整数不带小数点，小数最多 6 位
    def fmt(x):
        return ("%d" % x) if abs(x - round(x)) < 1e-9 else ("%.6f" % x).rstrip("0").rstrip(".")
    out = b'"%s" "[%s %s %s %s] %s"' % (kind, ax, ay, az, fmt(new_of).encode(), fmt(new_sc).encode())
    return out, sc, of, True


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))

    out = bytearray()
    last = 0
    n_face = 0
    n_axis_changed = 0
    n_axis_total = 0
    scales_before = {}
    scales_after = {}
    pos = 0
    while True:
        m = SIDE_RE.search(buf, pos)
        if not m:
            break
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        body = buf[lb:rb + 1]
        if TARGET_MAT in body:
            n_face += 1
            new_body = bytearray()
            body_last = 0
            for am in AXIS_RE.finditer(body):
                s = am.group(6).decode()
                scales_before[s] = scales_before.get(s, 0) + 1
                n_axis_total += 1
                rep, sc, of, changed = fix_axis(am)
                if changed:
                    n_axis_changed += 1
                new_body += body[body_last:am.start()] + rep
                body_last = am.end()
            new_body += body[body_last:]
            new_body = bytes(new_body)
            # 改写后统计
            for am in AXIS_RE.finditer(new_body):
                s = am.group(6).decode()
                scales_after[s] = scales_after.get(s, 0) + 1
            # 注意：m.start() 指向行首（含缩进），"side" 关键字与 "{" 之间还有内容，
            # 所以前缀必须切到 lb（"{" 的位置），否则会把 "side" 这个关键字吞掉（旧版就犯了这个错）
            out += buf[last:lb] + new_body
            last = rb + 1
        pos = rb + 1
    out += buf[last:]
    out = bytes(out)

    print("brick 面数: %d" % n_face)
    print("轴条数 %d，其中 scale=1 被改为 0.25 的 %d 条" % (n_axis_total, n_axis_changed))
    print("改前 scale 分布: %s" % scales_before)
    print("改后 scale 分布: %s" % scales_after)
    print("字节差: %+d B（%d → %d）" % (len(out) - len(buf), len(buf), len(out)))

    os.makedirs(DST_DIR, exist_ok=True)
    open(DST, "wb").write(out)
    stats = os.path.join(SRC_DIR, "golden_medium_wall_pin4.gen.stats.json")
    if os.path.exists(stats):
        shutil.copy2(stats, os.path.join(DST_DIR, "golden_medium_wall_pin4b.gen.stats.json"))

    st = os.stat(DST)
    print("\n落盘: %s" % DST)
    print("大小: %d B" % st.st_size)
    print("mtime: %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
    print("sha256: %s" % hashlib.sha256(out).hexdigest())


if __name__ == "__main__":
    main()