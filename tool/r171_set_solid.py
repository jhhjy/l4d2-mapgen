# -*- coding: utf-8 -*-
"""R171：把消防栓的 solid 从 0 改成 6，对照同图酒店推车的可见实体配置。

只在 targetname 所在实体块内替换同长度 "solid" "0" -> "solid" "6"，
不改 BSP 结构；用于排除 solid 0 不生成/不渲染的假设。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
OUT = ROOT / "reports" / "r171_hydrant_solid.json"
TARGET = b"r171_skyscraper_c1_hydrant"
OLD = b'"solid" "0"'
NEW = b'"solid" "6"'


def patch(path: Path) -> dict:
    """在目标实体块内替换 solid 值。"""
    raw = path.read_bytes()
    idx = raw.find(TARGET)
    if idx < 0:
        raise SystemExit(f"{path.name} 找不到目标")
    # 目标实体块从前面最近的 { 到后面最近的 }；简单取 target 后 260 字节。
    start = raw.rfind(b"{", 0, idx)
    end = raw.find(b"}", idx)
    if start < 0 or end < 0 or end - start > 400:
        raise SystemExit(f"{path.name} 实体块边界异常")
    block = raw[start:end + 1]
    count = block.count(OLD)
    if count != 1:
        raise SystemExit(f"{path.name} solid 0 出现 {count} 次")
    new_block = block.replace(OLD, NEW)
    path.write_bytes(raw[:start] + new_block + raw[end + 1:])
    return {"path": str(path), "block_bytes": len(new_block), "solid6": True}


def main() -> None:
    """执行两文件替换并输出记录。"""
    result = {
        "round": "R171",
        "target": "r171_skyscraper_c1_hydrant",
        "changes": [patch(BSP_PATH), patch(VMF_PATH)],
        "all_pass": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
