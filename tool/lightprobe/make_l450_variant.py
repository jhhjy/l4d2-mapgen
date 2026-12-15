#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R537：一次性出首图修版 VMF（光照强度 + 雾），只改实体参数

改动清单（用户 12:15 追加后合并为一张图，13:00 开拍）：
  1. `_light` / `_lightHDR`：600 → 450（治过曝；色调 255 222 170 不动）
  2. `fogstart` 1,276 → 1,900；`fogend` 4,252 → 6,000；`farz` 6,378 → 7,200（治远景糊白）
  3. `_ambient` / `_ambientHDR` / `fogmaxdensity` / tonemap 一律不动（要的是可解释的单向变化）

安全阀：每个待改字符串在源文件里必须恰好出现 1 次，否则拒写盘（防误伤同名数值）。
"""
import json
import os
import re
import shutil
import sys

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix"
SRC = os.path.join(SRC_DIR, "golden_medium.vmf")
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_l450"
OUT = os.path.join(OUT_DIR, "golden_medium_l450.vmf")
SIDECAR_SRC = os.path.join(SRC_DIR, "golden_medium.gen.stats.json")
SIDECAR_DST = os.path.join(OUT_DIR, "golden_medium_l450.gen.stats.json")

EDITS = [
    ('"_light" "255 222 170 600"', '"_light" "255 222 170 450"', "太阳直射亮度 600→450"),
    ('"_lightHDR" "255 222 170 600"', '"_lightHDR" "255 222 170 450"', "_lightHDR 同步 600→450"),
    ('"fogstart" "1276"', '"fogstart" "1900"', "雾起 1,276→1,900"),
    ('"fogend" "4252"', '"fogend" "6000"', "雾终 4,252→6,000"),
    ('"farz" "6378"', '"farz" "7200"', "farz 6,378→7,200"),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t = open(SRC, "rb").read().decode("utf-8")
    n_solid = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', t))
    n_disp = len(re.findall(r'(?m)^[ \t]*dispinfo[ \t]*\r?\n[ \t]*\{', t))

    for old, new, why in EDITS:
        c = t.count(old)
        print(f"  {why:<26} 出现 {c} 次")
        if c != 1:
            print("中止：待改串不是恰好 1 次，拒写盘（防误伤）")
            return 2
        t = t.replace(old, new, 1)

    # 结构自检：几何一个没动
    chk_solid = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', t))
    chk_disp = len(re.findall(r'(?m)^[ \t]*dispinfo[ \t]*\r?\n[ \t]*\{', t))
    if chk_solid != n_solid or chk_disp != n_disp:
        print("中止：几何结构变了", chk_solid, chk_disp)
        return 3

    # 关键参数回读确认
    # 【R537 修正】不能用"文件里第一个 _light"回读：这份 VMF 里 worldspawn（255 240 210 260）
    # 和上百个点光源也带 _light，首个匹配会读错对象，给出误导性的"回读确认"。
    # 必须锚定 light_environment 块（classname 后紧跟的那一段），雾则锚定 env_fog_controller。
    def block_of(cls):
        """抠出指定 classname 的实体块原文，找不到返回空串。"""
        m = re.search(r'entity\s*\{[^{}]*?"classname"\s+"%s".*?\n\}' % re.escape(cls), t, re.S)
        return m.group(0) if m else ""

    le, fg = block_of("light_environment"), block_of("env_fog_controller")

    def kv(blk, key):
        """在指定实体块内取键值；取不到就返回 'MISSING'，绝不跨块抓。"""
        m = re.search(r'"%s"\s+"([^"]+)"' % re.escape(key), blk)
        return m.group(1) if m else "MISSING"

    back = {
        "le._light": kv(le, "_light"),
        "le._lightHDR": kv(le, "_lightHDR"),
        "le._ambient": kv(le, "_ambient"),
        "le._ambientHDR": kv(le, "_ambientHDR"),
        "fog.fogstart": kv(fg, "fogstart"),
        "fog.fogend": kv(fg, "fogend"),
        "fog.fogmaxdensity": kv(fg, "fogmaxdensity"),
        "fog.farz": kv(fg, "farz"),
    }
    print("\n回读确认（已锚定 light_environment / env_fog_controller，非首个匹配）：",
          json.dumps(back, ensure_ascii=False))

    open(OUT, "w", encoding="utf-8", newline="\n").write(t)
    if os.path.exists(SIDECAR_SRC):
        shutil.copyfile(SIDECAR_SRC, SIDECAR_DST)
    print("写出", OUT, os.path.getsize(OUT), "B（源", os.path.getsize(SRC), "B）")
    print("自检 PASS：solid", chk_solid, "/ dispinfo", chk_disp, "（与源一致）")
    return 0


if __name__ == "__main__":
    sys.exit(main())