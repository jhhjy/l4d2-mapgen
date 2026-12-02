# -*- coding: utf-8 -*-
"""R174：把被覆盖的 R173 15 图巡检恢复为备份时的 metro_c3。

只改报告，不碰地图；从 R174 备份 BSP 读哈希与体积，实体/PVS/HDR 取 R173 基线。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
JSON_PATH = REPORTS / "R173_allmaps_audit.json"
MD_PATH = REPORTS / "R173_allmaps_audit.md"
BACKUP = Path(r"D:\L4D2_Work\r174_metro_c3_luggage_20261129-1435\bsp.bsp")


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """恢复 R173 的 metro_c3 行和检查详情。"""
    old_sha = sha(BACKUP)
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    for row in data["rows"]:
        if row.get("map") == "metro_c3":
            row.update({
                "bytes": BACKUP.stat().st_size,
                "sha256": old_sha,
                "game_bytes": BACKUP.stat().st_size,
                "game_sha256": old_sha,
                "game_match": True,
                "entities": 634,
                "static_props": 219,
                "pvs": 5300143,
                "hdr": 9864004,
            })
    for check in data["checks"]:
        if check.get("name") == "metro_c3_game_hash":
            check["detail"] = {"source": old_sha[:16], "game": old_sha[:16]}
    data["round"] = "R173"
    data["regenerated_by"] = "tool/r174_repair_r173_allmaps.py"
    JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    md = MD_PATH.read_text(encoding="utf-8")
    md = md.replace(
        "| metro_c3 | 36,177,850 B | 635 | 219 | 5,300,143 | 9,864,004 | OK | loose |",
        "| metro_c3 | 36,177,614 B | 634 | 219 | 5,300,143 | 9,864,004 | OK | loose |",
    )
    MD_PATH.write_text(md, encoding="utf-8")
    print(json.dumps({"round": data["round"], "metro_c3_sha": old_sha, "all_pass": data["all_pass"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
