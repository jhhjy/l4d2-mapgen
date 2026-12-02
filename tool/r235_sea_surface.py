# -*- coding: utf-8 -*-
"""R235：修正 island_c1 海面顶面高度。

背景：水体 func_water_analog 的四个侧壁都画到 z=8，唯独顶面写成 z=-2，
比 func_detail 草地基座（z=0~6.2）还低，整片海被草地盖住。
本轮只把水体顶面抬到 z=8，恢复“海面高过海床”的物理关系。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c1.vmf"
SOURCE = Path(r"D:\L4D2_Work\r235_island_c1_foamtest_20261201-000925\island_c1_pre_foam.vmf")
OUT = ROOT / "reports" / "r235_island_c1_sea_surface.json"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """从无水泡测试的 VMF 恢复，抬海面顶面；全程按字节替换，保留原换行。"""
    text = SOURCE.read_bytes()
    if b"r235_foam_test_" in text:
        raise SystemExit("源 VMF 仍含泡沫测试实体")
    if text.count(b'"cheapwaterstartdistance" "6000"') != 1:
        raise SystemExit("源 VMF 水体 LOD 起点异常")
    text = text.replace(b'"cheapwaterstartdistance" "6000"', b'"cheapwaterstartdistance" "1000"')
    text = text.replace(b'"cheapwaterenddistance" "9000"', b'"cheapwaterenddistance" "2000"')

    idx = text.find(b'"classname" "func_water_analog"')
    if idx < 0:
        raise SystemExit("找不到 func_water_analog")
    start = text.rfind(b"entity", 0, idx)
    depth = 0
    end = -1
    for i in range(start, len(text)):
        if text[i:i + 1] == b"{":
            depth += 1
        elif text[i:i + 1] == b"}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        raise SystemExit("水体实体花括号不闭合")
    block = text[start:end]
    if block.count(b" -2)") != 3:
        raise SystemExit(f"水体顶面 z=-2 出现次数异常：{block.count(b' -2)')}")
    block2 = block.replace(b" -2)", b" 8)")
    text2 = text[:start] + block2 + text[end:]

    VMF.write_bytes(text2)
    result = {
        "round": "R235",
        "map": "island_c1",
        "change": "func_water_analog 顶面 z -2 -> 8，匹配四侧壁 z=8",
        "water_entity": "island_sea",
        "water_top_before": -2,
        "water_top_after": 8,
        "grass_shelf_top": "z=0~6.2",
        "water_lod_reverted": {"start": 1000, "end": 2000},
        "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "source_vmf": str(SOURCE),
        "line_endings_preserved": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
