# -*- coding: utf-8 -*-
"""给已有 VMF 补一个 env_tonemap_controller + logic_auto。

为什么单独写脚本：六张战役图的 VMF 里有大量手工改过的实体（店招、路灯、闸机、
nav 相关 trigger），重新跑 build_campaign.ps1 -Force 会把它们整份覆盖。
这里只做“在 cameras 之前插入两个实体”的局部手术，原文件先备份。

用法：
  python add_tonemap.py <vmf> [min] [max] [rate] [percent]
默认 1.0 / 2.5 / 0.25 / 5，和 wheat_c1 的最终参数一致。
"""
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print("usage: add_tonemap.py <vmf> [min] [max] [rate] [percent]")
        return 1
    path = Path(sys.argv[1])
    vmin = sys.argv[2] if len(sys.argv) > 2 else "1.0"
    vmax = sys.argv[3] if len(sys.argv) > 3 else "2.5"
    rate = sys.argv[4] if len(sys.argv) > 4 else "0.25"
    percent = sys.argv[5] if len(sys.argv) > 5 else "5"

    text = path.read_text(encoding="utf-8", errors="ignore")
    if "env_tonemap_controller" in text:
        print(f"SKIP {path.name}: already has env_tonemap_controller")
        return 0

    # 找当前最大实体 id，避免和地图里的 id 撞车
    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    base = (max(ids) + 10) if ids else 9000
    id_tm = base
    id_auto = base + 1

    block = f'''entity
{{
"id" "{id_tm}"
"classname" "env_tonemap_controller"
"targetname" "map_tonemap"
"spawnflags" "1"
"origin" "0 0 512"
}}
entity
{{
"id" "{id_auto}"
"classname" "logic_auto"
connections
{{
"OnMapSpawn" "map_tonemap,SetAutoExposureMin,{vmin},0,-1"
"OnMapSpawn" "map_tonemap,SetAutoExposureMax,{vmax},0,-1"
"OnMapSpawn" "map_tonemap,SetTonemapRate,{rate},0,-1"
"OnMapSpawn" "map_tonemap,SetTonemapPercentBrightPixels,{percent},0,-1"
}}
}}
'''

    # 插在 cameras 之前；VMF 末尾固定是 cameras / cordon 两个块
    marker = "cameras\n{"
    idx = text.rfind(marker)
    if idx < 0:
        marker = "cameras\r\n{"
        idx = text.rfind(marker)
    if idx < 0:
        print(f"FAIL {path.name}: no cameras block")
        return 2

    bak = path.with_suffix(path.suffix + ".bak-tonemap-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, bak)
    new_text = text[:idx] + block + text[idx:]
    path.write_text(new_text, encoding="utf-8")
    print(f"OK {path.name}: min={vmin} max={vmax} rate={rate} percent={percent} -> ids {id_tm}/{id_auto} (backup {bak.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
