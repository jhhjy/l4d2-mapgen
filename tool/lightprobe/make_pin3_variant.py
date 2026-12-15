# -*- coding: utf-8 -*-
"""R543-1：生成 `_r534_wedge_wall_pin3`。

改动只有两件事（其余字节零改动）：
  1) 日光亮度 450 → 300：`_light` 与 `_lightHDR` **同步**改
  2) 环境光 76 → 85：`_ambient` 与 `_ambientHDR` **同步**改

为什么 HDR 那两条必须一起改（这是 l450 那次踩过的雷）：
本图用 -both 编译，游戏默认跑 HDR 通道，HDR 读的是 `_lightHDR`/`_ambientHDR`。
只改 `_light` 不改 `_lightHDR`，HDR 通道亮度一点不变，实拍会得出"调光无效"的假结论。

用法: python tool/lightprobe/make_pin3_variant.py
"""
import hashlib
import os
import shutil
import time

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin2"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin3"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin2.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin3.vmf")

# 只在这四条上做字面替换（每条在整图里只应出现 1 次）
EDITS = [
    (b'"light_environment"', b'"_light" "255 222 170 450"', b'"_light" "255 222 170 300"', "_light 450→300"),
    (b'"light_environment"', b'"_lightHDR" "255 222 170 450"', b'"_lightHDR" "255 222 170 300"', "_lightHDR 450→300（HDR 同步）"),
    (b'"light_environment"', b'"_ambient" "130 140 155 76"', b'"_ambient" "130 140 155 85"', "_ambient 76→85"),
    (b'"light_environment"', b'"_ambientHDR" "130 140 155 76"', b'"_ambientHDR" "130 140 155 85"', "_ambientHDR 76→85（HDR 同步）"),
]


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))

    # light_environment 实体块边界（改前先确认它只有一个）
    key = b'"classname" "light_environment"'
    n_ent = buf.count(key)
    print("light_environment 实体数: %d（应为 1）" % n_ent)
    if n_ent != 1:
        raise SystemExit("光照实体不唯一，停止")

    ent_pos = buf.index(key)
    lb = buf.rfind(b"{", 0, ent_pos)
    rb = buf.index(b"}", ent_pos)
    before_block = buf[lb:rb]

    out = buf
    for _anchor, old, new, tag in EDITS:
        cnt_all = out.count(old)
        cnt_blk = out[lb:rb].count(old)
        print("  %-34s 全图出现 %d 次 / 实体块内 %d 次" % (tag, cnt_all, cnt_blk))
        if cnt_all != 1 or cnt_blk != 1:
            raise SystemExit("替换串不唯一，停止：%s" % tag)
        out = out.replace(old, new, 1)

    # 逐行差异：只应有 4 行不同
    a = buf.split(b"\n")
    b = out.split(b"\n")
    print("\n行数 %d → %d（应相同）" % (len(a), len(b)))
    diffs = [(i + 1, a[i], b[i]) for i in range(min(len(a), len(b))) if a[i] != b[i]]
    print("差异行数: %d（应为 4）" % len(diffs))
    for ln, x, y in diffs:
        print("  第 %d 行:" % ln)
        print("    - %s" % x.decode("utf-8", "surrogateescape").strip())
        print("    + %s" % y.decode("utf-8", "surrogateescape").strip())

    os.makedirs(DST_DIR, exist_ok=True)
    open(DST, "wb").write(out)
    # 同步统计 json（只换文件名）
    src_stats = os.path.join(SRC_DIR, "golden_medium_wall_pin2.gen.stats.json")
    if os.path.exists(src_stats):
        shutil.copy2(src_stats, os.path.join(DST_DIR, "golden_medium_wall_pin3.gen.stats.json"))

    st = os.stat(DST)
    print("\n落盘: %s" % DST)
    print("大小: %d B（源 %d B，差 %+d B）" % (st.st_size, len(buf), st.st_size - len(buf)))
    print("mtime: %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
    print("sha256: %s" % hashlib.sha256(out).hexdigest())

    # 回读复核
    chk = open(DST, "rb").read()
    print("\n回读复核")
    for pat in [b'"_light" "255 222 170 300"', b'"_lightHDR" "255 222 170 300"',
                b'"_ambient" "130 140 155 85"', b'"_ambientHDR" "130 140 155 85"',
                b'"255 222 170 450"', b'"130 140 155 76"']:
        print("  %-34s %d 次" % (pat.decode(), chk.count(pat)))
    print("  %-34s %d 面（应为 0）" % ("tile/yellow02", chk.count(b"tile/yellow02")))
    print("  %-34s %d（应 0）" % ("花括号平衡", chk.count(b"{") - chk.count(b"}")))
    print("  %-34s %d（应 4545）" % ("solid 块数", len(__import__("re").findall(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', chk))))
    print("  %-34s %d（应 1）" % ("SetAutoExposureMax,1,0,-1", chk.count(b"SetAutoExposureMax,1,0,-1")))


if __name__ == "__main__":
    main()