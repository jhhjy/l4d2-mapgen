#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R538-6：生成 `_r534_wedge_wall_pin` —— 单变量：锁死自动曝光。

只改一处：
  logic_auto 的 OnMapSpawn 输出 `tonemap_global,SetAutoExposureMax,2.2,0,-1`
  → `tonemap_global,SetAutoExposureMax,2.2` 的 2.2 改 1
  （SetAutoExposureMin 本来就是 1，于是曝光区间从 1.0–2.2 收成 1.0–1.0，锁死）

为什么这不是调参而是修 bug：
  自动曝光允许 1.0→2.2 漂移。`_light` 600→450 是 -25%，引擎把曝光从 1.0 抬到 ≈1.33 正好抵消，
  所以两版实拍均亮 142.7 vs 142.7、过曝集合一模一样 —— "降光无效"的真因是曝光把改动吃了。
  更关键：项目要做 15 张图的确定性出图，自动曝光让同一份 VMF 在不同帧/点位亮度不同，
  门禁数字不可复现，等于判据失效。

其余一律不动（_light 450 / 点光源 ×0.45 / 雾 1900-6000-7200 / 立面材质 / UV 校正 / rooof scale），
脚本用"整文件逐字节比对，只允许这一处差异"来自证单变量。
"""
import json
import os
import re
import shutil
import sys

SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall\golden_medium_wall.vmf"
OUTDIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin"
OUT = os.path.join(OUTDIR, "golden_medium_wall_pin.vmf")
SIDECAR_SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall\golden_medium_wall.gen.stats.json"
SIDECAR_DST = os.path.join(OUTDIR, "golden_medium_wall_pin.gen.stats.json")

OLD = '"OnMapSpawn" "tonemap_global,SetAutoExposureMax,2.2,0,-1"'
NEW = '"OnMapSpawn" "tonemap_global,SetAutoExposureMax,1,0,-1"'


def main():
    t = open(SRC, "r", encoding="utf-8", errors="replace").read()
    c = t.count(OLD)
    print("待改串出现 %d 次" % c)
    if c != 1:
        print("中止：不是恰好 1 次，拒写盘（防误伤）")
        return 2
    t2 = t.replace(OLD, NEW, 1)

    # ---------- 单变量自证：逐行比对，只允许 1 行不同 ----------
    a = t.split("\n")
    b = t2.split("\n")
    if len(a) != len(b):
        print("中止：行数变了", len(a), len(b))
        return 3
    diff = [(i + 1, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    print("差异行数：%d" % len(diff))
    for ln, x, y in diff:
        print("  第 %d 行:\n    旧 %s\n    新 %s" % (ln, x.strip(), y.strip()))
    if len(diff) != 1:
        print("中止：差异多于一处，不是单变量")
        return 4

    # ---------- 其余关键项回读（确认没被顺手改掉） ----------
    def block_of(cls):
        for m in re.finditer(r"entity\s*\{.*?\n\}", t2, re.S):
            if re.search(r'"classname"\s+"%s"' % cls, m.group(0)):
                return m.group(0)
        return ""

    def kv(blk, key):
        m = re.search(r'"%s"\s+"([^"]+)"' % re.escape(key), blk)
        return m.group(1) if m else "MISSING"

    le, fg = block_of("light_environment"), block_of("env_fog_controller")
    back = {"le._light": kv(le, "_light"), "le._lightHDR": kv(le, "_lightHDR"),
            "le._ambient": kv(le, "_ambient"),
            "fog.fogstart": kv(fg, "fogstart"), "fog.fogend": kv(fg, "fogend"),
            "fog.farz": kv(fg, "farz"), "fog.fogmaxdensity": kv(fg, "fogmaxdensity"),
            "cinderwall02 残留": t2.count('"concrete/cinderwall02"'),
            "brick 面": t2.count('"material" "coord2map/brick"'),
            "facade 面": t2.count('"material" "coord2map/facade_concrete"')}
    print("回读：", json.dumps(back, ensure_ascii=False))

    os.makedirs(OUTDIR, exist_ok=True)
    open(OUT, "w", encoding="utf-8", newline="\n").write(t2)
    if os.path.exists(SIDECAR_SRC):
        shutil.copyfile(SIDECAR_SRC, SIDECAR_DST)
    print("写出", OUT, os.path.getsize(OUT), "B（源", os.path.getsize(SRC), "B，差 %d B = 少 2 个字符）"
          % (os.path.getsize(OUT) - os.path.getsize(SRC)))
    print("自检 PASS：整文件只有 1 行差异，其余与 wall 版逐字节一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())