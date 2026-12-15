# -*- coding: utf-8 -*-
"""R544：生成 `_r534_wedge_wall_pin4`。

改动只有两件事（其余字节零改动）：
  1) 日光亮度 300 → 220：`_light` 与 `_lightHDR` 同步改（颜色 255 222 170 不动）
  2) 环境光 85 → 92：`_ambient` 与 `_ambientHDR` 同步改

为什么 HDR 两条必须同步：本图 -both 编、游戏跑 HDR 通道，HDR 读 `_lightHDR`/`_ambientHDR`，
只改非 HDR 两条等于没改（l450 半成品编辑踩过这个雷）。

用法: python tool/lightprobe/make_pin4_variant.py
"""
import hashlib
import os
import re
import shutil
import time

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin3"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin3.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin4.vmf")

EDITS = [
    (b'"_light" "255 222 170 300"', b'"_light" "255 222 170 220"', "_light 300→220"),
    (b'"_lightHDR" "255 222 170 300"', b'"_lightHDR" "255 222 170 220"', "_lightHDR 300→220（HDR 同步）"),
    (b'"_ambient" "130 140 155 85"', b'"_ambient" "130 140 155 92"', "_ambient 85→92"),
    (b'"_ambientHDR" "130 140 155 85"', b'"_ambientHDR" "130 140 155 92"', "_ambientHDR 85→92（HDR 同步）"),
]
SOLID_RE = re.compile(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{')


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))
    key = b'"classname" "light_environment"'
    if buf.count(key) != 1:
        raise SystemExit("光照实体不唯一，停止：%d" % buf.count(key))
    ent_pos = buf.index(key)
    lb = buf.rfind(b"{", 0, ent_pos)
    rb = buf.index(b"}", ent_pos)

    out = buf
    for old, new, tag in EDITS:
        cnt_all, cnt_blk = out.count(old), out[lb:rb].count(old)
        print("  %-36s 全图 %d 次 / 实体块内 %d 次" % (tag, cnt_all, cnt_blk))
        if cnt_all != 1 or cnt_blk != 1:
            raise SystemExit("替换串不唯一，停止：%s" % tag)
        out = out.replace(old, new, 1)

    a, b = buf.split(b"\n"), out.split(b"\n")
    diffs = [(i + 1, a[i], b[i]) for i in range(min(len(a), len(b))) if a[i] != b[i]]
    print("\n行数 %d → %d   差异行数 %d（应 4）" % (len(a), len(b), len(diffs)))
    for ln, x, y in diffs:
        print("  第 %d 行  - %s  + %s"
              % (ln, x.decode("utf-8", "surrogateescape").strip(), y.decode("utf-8", "surrogateescape").strip()))

    os.makedirs(DST_DIR, exist_ok=True)
    open(DST, "wb").write(out)
    src_stats = os.path.join(SRC_DIR, "golden_medium_wall_pin3.gen.stats.json")
    if os.path.exists(src_stats):
        shutil.copy2(src_stats, os.path.join(DST_DIR, "golden_medium_wall_pin4.gen.stats.json"))

    st = os.stat(DST)
    print("\n落盘: %s" % DST)
    print("大小: %d B（源 %d B，差 %+d B）" % (st.st_size, len(buf), st.st_size - len(buf)))
    print("mtime: %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
    print("sha256: %s" % hashlib.sha256(out).hexdigest())

    chk = open(DST, "rb").read()
    print("\n回读复核")
    for pat in [b'"_light" "255 222 170 220"', b'"_lightHDR" "255 222 170 220"',
                b'"_ambient" "130 140 155 92"', b'"_ambientHDR" "130 140 155 92"',
                b'"255 222 170 450"', b'"255 222 170 300"', b'"130 140 155 76"', b'"130 140 155 85"']:
        print("  %-32s %d 次" % (pat.decode(), chk.count(pat)))
    print("  %-32s %d 面（应 0）" % ("tile/yellow02", chk.count(b"tile/yellow02")))
    print("  %-32s %d（应 0）" % ("花括号平衡", chk.count(b"{") - chk.count(b"}")))
    print("  %-32s %d（应 4545）" % ("solid 块数", len(SOLID_RE.findall(chk))))
    print("  %-32s %d（应 1）" % ("SetAutoExposureMax,1,0,-1", chk.count(b"SetAutoExposureMax,1,0,-1")))
    print("  %-32s %d（应 1）" % ("SetAutoExposureMin,1,0,-1", chk.count(b"SetAutoExposureMin,1,0,-1")))


if __name__ == "__main__":
    main()