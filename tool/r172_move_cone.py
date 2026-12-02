# -*- coding: utf-8 -*-
"""R172：把交通锥从贴墙点移到检修盖左侧开放地面。

只替换已存在实体的 origin，不追加 ENT；新旧字符串等长，BSP 头偏移不变。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
OUT = ROOT / "reports" / "r172_skyscraper_c2_cone_move.json"

TARGET = "r172_skyscraper_c2_hazard_cone"
OLD = "-3058.00 -120.00 376.25"
NEW = "-3018.00 -160.00 376.25"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def replace_origin(path: Path) -> dict:
    """在文件中替换该实体的 origin 文本；要求旧串唯一。"""
    raw = path.read_bytes()
    old = OLD.encode("ascii")
    new = NEW.encode("ascii")
    count = raw.count(old)
    if count != 1:
        raise SystemExit(f"{path.name} origin 出现 {count} 次，预期 1 次")
    if len(new) != len(old):
        raise SystemExit("新旧 origin 长度不同，会改变 BSP 偏移")
    path.write_bytes(raw.replace(old, new))
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def main() -> None:
    """更新 BSP/VMF 落点，记录新坐标。"""
    # 检查实体 targetname 确实存在，避免改错地图。
    if TARGET.encode("ascii") not in BSP_PATH.read_bytes():
        raise SystemExit("BSP 中找不到目标实体")
    if TARGET.encode("ascii") not in VMF_PATH.read_bytes():
        raise SystemExit("VMF 中找不到目标实体")
    result = {
        "round": "R172",
        "map": "skyscraper_c2",
        "target": TARGET,
        "old_origin": OLD,
        "new_origin": NEW,
        "bsp": replace_origin(BSP_PATH),
        "vmf": replace_origin(VMF_PATH),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

