#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""裁定 3：生成位移面 lightmapscale 16 → 64 的变体 VMF（只生成，不编译）

用途：验证"位移面 1,664,100 个 luxel 吃穿光图预算，导致 vrad 静默跳过"这个假设。
64 相对 16 把位移面 luxel 数降到约 1/16（每边 1/4），是最便宜的证伪/证实手段。

做法：只改**位移面** side 的 lightmapscale —— 全 VMF 里 lightmapscale 只有两个值：
brush 面 32（21,297 处）、位移面 16（225 处，恰好等于 dispinfo 块数 225）。
所以把 '"lightmapscale" "16"' 替换成 64 是精确命中，且替换次数必须等于 dispinfo 数，否则不写盘。

不写死任何几何，不动 brush，不改材质，不用 rng —— 与 golden_medium.vmf 只差这 225 个数。
"""
import os
import re
import shutil
import sys

SRC = r"D:\L4D2_Work\_r526\pending\_r534_medium\golden_medium.vmf"
OUTDIR = r"D:\L4D2_Work\_r526\pending\_r534_lm64"
OUT = os.path.join(OUTDIR, "golden_medium_lm64.vmf")
SIDECAR_SRC = r"D:\L4D2_Work\_r526\pending\_r534_medium\golden_medium.gen.stats.json"
SIDECAR_DST = os.path.join(OUTDIR, "golden_medium_lm64.gen.stats.json")


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    text = open(SRC, "rb").read().decode("utf-8")
    n_disp = len(re.findall(r'(?m)^[ \t]*dispinfo[ \t]*\r?\n\s*\{', text))
    n16_before = text.count('"lightmapscale" "16"')
    n32_before = text.count('"lightmapscale" "32"')
    n_solid = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?\n\s*\{', text))
    print(f"源 VMF：dispinfo {n_disp} / lightmapscale16 {n16_before} / lightmapscale32 {n32_before} / solid {n_solid}")
    if n16_before != n_disp:
        print("中止：lightmapscale=16 的处数 != dispinfo 块数，说明 16 不只用在位移面上，替换会误伤")
        return 2
    new = text.replace('"lightmapscale" "16"', '"lightmapscale" "64"')
    n64_after = new.count('"lightmapscale" "64"')
    if n64_after != n_disp:
        print("中止：替换后的 64 处数与 dispinfo 不符")
        return 3
    # 结构自检：solid / dispinfo / 32 的数量必须与源一致（只改了 225 个数）
    chk = {
        "solid": len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?\n\s*\{', new)),
        "dispinfo": len(re.findall(r'(?m)^[ \t]*dispinfo[ \t]*\r?\n\s*\{', new)),
        "lightmapscale32": new.count('"lightmapscale" "32"'),
    }
    if chk["solid"] != n_solid or chk["dispinfo"] != n_disp or chk["lightmapscale32"] != n32_before:
        print("中止：结构自检不通过", chk)
        return 4
    open(OUT, "w", encoding="utf-8", newline="\n").write(new)
    if os.path.exists(SIDECAR_SRC):
        shutil.copyfile(SIDECAR_SRC, SIDECAR_DST)
    print("写出：", OUT, os.path.getsize(OUT), "B（源", os.path.getsize(SRC), "B）")
    print("自检 PASS：solid", chk["solid"], "/ dispinfo", chk["dispinfo"],
          "/ lm32", chk["lightmapscale32"], "/ lm64", n64_after)
    print("sidecar：", SIDECAR_DST if os.path.exists(SIDECAR_DST) else "（未复制）")
    return 0


if __name__ == "__main__":
    sys.exit(main())