# -*- coding: utf-8 -*-
"""R548：生成 `pin5_nomap` = pin4b 原样，只拆色调映射两条。

删除（整行删除，其余字节零改动）：
  "OnMapSpawn" "tonemap_global,SetTonemapRate,0.25,0,-1"
  "OnMapSpawn" "tonemap_global,SetTonemapPercentBrightPixels,5,0,-1"

保留：SetAutoExposureMin 1 / SetAutoExposureMax 1（曝光锁死不放）。
用法: python tool/lightprobe/make_pin5_nomap.py
"""
import hashlib
import os
import re
import shutil
import time

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4b"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin5_nomap"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin4b.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin5_nomap.vmf")

DROP = [
    b'"OnMapSpawn" "tonemap_global,SetTonemapRate,0.25,0,-1"',
    b'"OnMapSpawn" "tonemap_global,SetTonemapPercentBrightPixels,5,0,-1"',
]


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))
    out = buf
    for pat in DROP:
        n = out.count(pat)
        print("  待删串出现 %d 次: %s" % (n, pat.decode()))
        if n != 1:
            raise SystemExit("待删串不唯一，停止")

    # 整行删除（含行尾换行），避免留下空行改变行号语义
    for pat in DROP:
        i = out.index(pat)
        ls = out.rfind(b"\n", 0, i)
        le = out.index(b"\n", i)
        removed = out[ls + 1:le + 1]
        print("  删除整行: %s" % removed.decode("utf-8", "surrogateescape").strip())
        out = out[:ls + 1] + out[le + 1:]

    a, b = buf.split(b"\n"), out.split(b"\n")
    print("\n行数 %d → %d（应少 2）" % (len(a), len(b)))
    diffs = [(i + 1, a[i]) for i in range(min(len(a), len(b))) if a[i] != b[i]]
    print("首个差异行 %d，差异行数按位置比较=%d（行删除会导致后续行位移，只看行数差与回读）"
          % (diffs[0][0] if diffs else -1, len(diffs)))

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
    print("  SetTonemap 残留: %d 条（应 0）" % chk.count(b"SetTonemap"))
    print("  OnMapSpawn 剩余: %d 条（应 2）" % chk.count(b'"OnMapSpawn"'))
    for pat in [b"SetAutoExposureMin,1,0,-1", b"SetAutoExposureMax,1,0,-1"]:
        print("  %-34s %d 条（应 1）" % (pat.decode(), chk.count(pat)))
    for pat in [b'"_light" "255 222 170 220"', b'"_lightHDR" "255 222 170 220"',
                b'"_ambient" "130 140 155 92"', b'"_ambientHDR" "130 140 155 92"']:
        print("  %-34s %d 条（应 1）" % (pat.decode(), chk.count(pat)))
    print("  %-34s %d（应 0）" % ("花括号平衡", chk.count(b"{") - chk.count(b"}")))
    print("  %-34s %d（应 25,854）" % ("side 关键字", len(re.findall(rb'(?m)^[ \t]*side[ \t]*\r?$', chk))))
    print("  %-34s %d（应 4,545）" % ("solid 块数", len(re.findall(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', chk))))
    print("  %-34s %d（应 0）" % ("tile/yellow02", chk.count(b"tile/yellow02")))

    # 逻辑实体上下文打印
    print("\n[logic_auto 的 OnMapSpawn 现状]")
    ep = chk.index(b'"classname" "logic_auto"')
    lb = chk.rfind(b"{", 0, ep)
    rb = chk.index(b"}", ep)
    for line in chk[lb:rb].decode("utf-8", "surrogateescape").split("\n"):
        t = line.strip()
        if t.startswith('"OnMapSpawn"') or t.startswith('"classname"'):
            print("  " + t)

    stats = os.path.join(SRC_DIR, "golden_medium_wall_pin4b.gen.stats.json")
    if os.path.exists(stats):
        shutil.copy2(stats, os.path.join(DST_DIR, "golden_medium_wall_pin5_nomap.gen.stats.json"))


if __name__ == "__main__":
    main()