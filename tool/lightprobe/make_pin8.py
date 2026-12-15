# -*- coding: utf-8 -*-
"""R553：生成 `_r534_wedge_wall_pin8` —— 只改曝光锁，1 → 0.6。

改两条（各出现 1 次）：
  "OnMapSpawn" "tonemap_global,SetAutoExposureMin,1,0,-1"   → ...,0.6,0,-1
  "OnMapSpawn" "tonemap_global,SetAutoExposureMax,1,0,-1"   → ...,0.6,0,-1
其余一律不动（pin7 的三件点光源改动、D3 的 9 个补灯、日光、ambient、雾、tonemap、几何、UV）。

用法: python tool/lightprobe/make_pin8.py
"""
import hashlib
import os
import re
import shutil
import time

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin7"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin7.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin8.vmf")

EDITS = [
    (b'"OnMapSpawn" "tonemap_global,SetAutoExposureMin,1,0,-1"',
     b'"OnMapSpawn" "tonemap_global,SetAutoExposureMin,0.6,0,-1"', "SetAutoExposureMin 1→0.6"),
    (b'"OnMapSpawn" "tonemap_global,SetAutoExposureMax,1,0,-1"',
     b'"OnMapSpawn" "tonemap_global,SetAutoExposureMax,0.6,0,-1"', "SetAutoExposureMax 1→0.6"),
]


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))
    out = buf
    for old, new, tag in EDITS:
        c = out.count(old)
        print("  %-30s 出现 %d 次" % (tag, c))
        if c != 1:
            raise SystemExit("替换串不唯一，停止：%s" % tag)
        out = out.replace(old, new, 1)

    a, b = buf.split(b"\n"), out.split(b"\n")
    diffs = [(i + 1, a[i], b[i]) for i in range(min(len(a), len(b))) if a[i] != b[i]]
    print("\n行数 %d → %d；差异行数 %d（应 2）" % (len(a), len(b), len(diffs)))
    for ln, x, y in diffs:
        print("  行%d  - %s" % (ln, x.strip().decode()))
        print("        + %s" % y.strip().decode())

    os.makedirs(DST_DIR, exist_ok=True)
    open(DST, "wb").write(out)
    st = os.stat(DST)
    print("\n落盘: %s" % DST)
    print("大小: %d B（源 %d B，差 %+d B）" % (st.st_size, len(buf), st.st_size - len(buf)))
    print("mtime: %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
    print("sha256: %s" % hashlib.sha256(out).hexdigest())

    chk = open(DST, "rb").read()
    print("\n[回读]")
    for pat in [b"SetAutoExposureMin,0.6,0,-1", b"SetAutoExposureMax,0.6,0,-1",
                b"SetAutoExposureMin,1,0,-1", b"SetAutoExposureMax,1,0,-1"]:
        print("  %-36s %d 次" % (pat.decode(), chk.count(pat)))
    for pat in [b'"_light" "255 222 170 220"', b'"_ambient" "130 140 155 92"',
                b"SetTonemapRate,0.25,0,-1", b"SetTonemapPercentBrightPixels,5,0,-1",
                b'"_light" "255 245 225 90"']:
        print("  %-36s %d 次（应 1 / 9）" % (pat.decode(), chk.count(pat)))
    print("  花括号平衡 %d（应 0）；side %d（应 25,854）；solid %d（应 4,545）"
          % (chk.count(b"{") - chk.count(b"}"),
             len(re.findall(rb'(?m)^[ \t]*side[ \t]*\r?$', chk)),
             len(re.findall(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', chk))))
    bad = [i + 1 for i, line in enumerate(chk.split(b"\n")) if line.count(b'"') > 4]
    print("  单行双键检查：引号>4 的行 %d 行（应 0）" % len(bad))

    stats = os.path.join(SRC_DIR, "golden_medium_wall_pin7.gen.stats.json")
    if os.path.exists(stats):
        shutil.copy2(stats, os.path.join(DST_DIR, "golden_medium_wall_pin8.gen.stats.json"))


if __name__ == "__main__":
    main()