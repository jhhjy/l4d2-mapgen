# -*- coding: utf-8 -*-
"""R245：修复 metro_c1.vmf 尾部实体括号。

历史 ENT 注入留下的结构：
1. r175_metro_c1_trashcan 实体没有闭合就把 r230_metro_c1_spawn_lamp 嵌套进去；
2. 文件末尾多出一个 `}`。
本脚本只在 r230 实体前插入一个 `}`、删除文件末尾多余 `}`，
不改任何键值/brush/材质；先用临时文件解析，通过后再替换正式 VMF。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c1.vmf"
TEMP = ROOT / "maps" / "campaign" / "_r245_metro_c1_fixed.vmf"
OUT = ROOT / "reports" / "r245_metro_c1_vmf_fix.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    raw = VMF.read_bytes()
    text = raw.decode("utf-8")
    if "r230_metro_c1_spawn_lamp" not in text:
        raise RuntimeError("找不到 r230 灯实体，拒绝修改")

    # 定位 r230 实体块起点；它当前被嵌在 r175 实体内部。
    match = re.search(r'entity\s*\{\s*"id"\s+"990179"', text)
    if not match:
        raise RuntimeError("找不到 r230 实体块起点")
    insert_at = match.start()
    fixed = text[:insert_at] + "}\r\n" + text[insert_at:]

    # 删除文件末尾多出来的那一个 `}`，保留结尾换行。
    stripped = fixed.rstrip()
    if not stripped.endswith("}"):
        raise RuntimeError("修复后文件末尾不是 `}`，拒绝继续")
    fixed = stripped[:-1].rstrip() + "\r\n"

    TEMP.write_bytes(fixed.encode("utf-8"))
    try:
        doc = vmf.VMF.parse(TEMP)
    except Exception as exc:
        raise RuntimeError(f"修复后 VMF 仍无法解析：{exc}") from exc

    # 解析通过才替换正式文件；保留 CRLF，不用 write_text 触发换行转换。
    VMF.write_bytes(fixed.encode("utf-8"))
    TEMP.unlink(missing_ok=True)

    classes = {}
    for ent in doc.entities:
        cls = str(ent["classname"])
        classes[cls] = classes.get(cls, 0) + 1
    audit = {
        "round": "R245",
        "map": "metro_c1",
        "change": "repair VMF entity braces only; no keyvalue/brush/material changes",
        "vmf_before": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest().upper()},
        "vmf_after": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "parsed_entities": len(doc.entities),
        "parsed_brushes": len(doc.brushes),
        "classes_sample": {k: classes.get(k, 0) for k in ("prop_dynamic_override", "prop_dynamic", "prop_static", "func_brush")},
        "inserted_close_before": "r230_metro_c1_spawn_lamp",
        "removed_trailing_extra_close": True,
        "note": "只修复括号；r175 的 solid 仍是 R176 的 6？以实际解析值为准，本轮不改实体字段。",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
