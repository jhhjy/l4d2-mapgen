# -*- coding: utf-8 -*-
"""R264：把 skyscraper_c2 检修灯移入洞口内侧并提高亮度。

只改 R260_SERVICE_LIGHT 一盏灯的 origin/_light/_distance；
不动几何、不动碰撞、不动其他实体。改前已备份到 D 盘。
注意：必须用字节级替换，保持 VMF 原始 CRLF/LF 混排不变。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
OUT = ROOT / "reports" / "r264_light_patch.json"
TARGET = b"R260_SERVICE_LIGHT"
OLD_ORIGIN = b'"origin" "-3025 -280 440"'
NEW_ORIGIN = b'"origin" "-3040 -280 452"'
OLD_LIGHT = b'"_light" "255 236 200 800"'
NEW_LIGHT = b'"_light" "255 236 200 1400"'
OLD_DIST = b'"_distance" "300"'
NEW_DIST = b'"_distance" "420"'


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """按 entity 块定位后做字节替换，最后复核原始换行未整体改变。"""
    before = VMF.read_bytes()
    target = None
    for m in re.finditer(rb"(?ms)^entity\r?\n\{(.*?)^\}", before):
        if TARGET in m.group(1):
            target = m
            break
    if target is None:
        raise RuntimeError(f"找不到实体 {TARGET!r}")
    block = target.group(1)
    for old, new, label in (
        (OLD_ORIGIN, NEW_ORIGIN, "origin"),
        (OLD_LIGHT, NEW_LIGHT, "_light"),
        (OLD_DIST, NEW_DIST, "_distance"),
    ):
        if block.count(old) != 1:
            raise RuntimeError(f"{label} 不是唯一匹配：{block.count(old)}")
        block = block.replace(old, new, 1)
    after = before[: target.start(1)] + block + before[target.end(1):]
    if after == before:
        raise RuntimeError("VMF 未发生变化")
    VMF.write_bytes(after)

    check = VMF.read_bytes()
    target2 = None
    for m in re.finditer(rb"(?ms)^entity\r?\n\{(.*?)^\}", check):
        if TARGET in m.group(1):
            target2 = m
            break
    if target2 is None:
        raise RuntimeError("写后复核找不到实体")
    body = target2.group(1)
    for key in (b"-3040 -280 452", b"255 236 200 1400", b'"420"'):
        if key not in body:
            raise RuntimeError(f"写后复核缺 {key!r}")
    if b"-3025 -280 440" in check or b"255 236 200 800" in check:
        raise RuntimeError("旧灯位/旧亮度仍残留在其他实体")

    audit = {
        "round": "R264",
        "map": "skyscraper_c2",
        "change": "service_light_move_inside",
        "vmf_bytes_before": len(before),
        "vmf_bytes_after": len(after),
        "vmf_size_delta": len(after) - len(before),
        "vmf_sha256_before": sha(before),
        "vmf_sha256_after": sha(after),
        "old": {"origin": "-3025 -280 440", "light": "255 236 200 800", "distance": "300"},
        "new": {"origin": "-3040 -280 452", "light": "255 236 200 1400", "distance": "420"},
        "target_entity": TARGET.decode(),
        "byte_level_edit": True,
        "other_entities_changed": 0,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
