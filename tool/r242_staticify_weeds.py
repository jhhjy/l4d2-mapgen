# -*- coding: utf-8 -*-
"""R242：把 skyscraper_c3 的 807 个无动画杂草动态实体改为静态道具。

只改 `prop_dynamic` -> `prop_static`，模型限定为：
- models/props_foliage/weed_clump01.mdl（680）
- models/props_foliage/weed_patch01.mdl（127）

保留 origin/angles/modelscale/skin/solid 等字段；不动几何、天气、NAV、其他道具。
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c3.vmf"
OUT = ROOT / "reports" / "r242_staticify_weeds.json"
TARGET_MODELS = {
    "models/props_foliage/weed_clump01.mdl",
    "models/props_foliage/weed_patch01.mdl",
}
EXPECTED = 807


def balanced(src: str, start: int) -> tuple[int, str]:
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1, src[start:i + 1]
    raise ValueError


def top_keys(block: str) -> dict[str, str]:
    if block.startswith("{") and block.endswith("}"):
        block = block[1:-1]
    out, i, depth = {}, 0, 0
    while i < len(block):
        if block[i] == "{":
            depth += 1
            i += 1
        elif block[i] == "}":
            depth -= 1
            i += 1
        elif depth == 0 and block[i] == '"':
            j = block.find('"', i + 1)
            if j < 0:
                break
            key = block[i + 1:j]
            k = j + 1
            while k < len(block) and block[k].isspace():
                k += 1
            if k < len(block) and block[k] == '"':
                l = block.find('"', k + 1)
                if l < 0:
                    break
                out.setdefault(key, block[k + 1:l])
                i = l + 1
            else:
                i = k
        else:
            i += 1
    return out


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    raw = VMF.read_bytes()
    src = raw.decode("utf-8")
    edits = []
    models = Counter()

    for m in re.finditer(r"entity\s*\{", src):
        # 只替换实体花括号块，保留前面的 entity 关键字。
        start = m.end() - 1
        end, block = balanced(src, start)
        kv = top_keys(block)
        if kv.get("classname") != "prop_dynamic":
            continue
        model = kv.get("model", "")
        if model not in TARGET_MODELS:
            continue
        old_line = '"classname" "prop_dynamic"'
        if old_line not in block:
            raise RuntimeError(f"实体 id={kv.get('id')} 没有预期 classname 行")
        new_block = block.replace(old_line, '"classname" "prop_static"', 1)
        edits.append((start, end, new_block))
        models[model] += 1

    if len(edits) != EXPECTED:
        raise RuntimeError(f"匹配 {len(edits)} 个杂草动态实体，预期 {EXPECTED}；未写回")
    if models["models/props_foliage/weed_clump01.mdl"] != 680 or models["models/props_foliage/weed_patch01.mdl"] != 127:
        raise RuntimeError(f"模型计数异常：{dict(models)}；未写回")

    for start, end, new_block in reversed(edits):
        src = src[:start] + new_block + src[end:]
    new_raw = src.encode("utf-8")
    VMF.write_bytes(new_raw)

    audit = {
        "round": "R242",
        "map": "skyscraper_c3",
        "change": "staticify non-animated weed props",
        "old_class": "prop_dynamic",
        "new_class": "prop_static",
        "changed_count": len(edits),
        "models": dict(models),
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": sha(raw),
        "new_sha256": sha(new_raw),
        "unchanged_geometry": True,
        "notes": [
            "只改 classname，不动 origin/angles/modelscale/solid。",
            "保留 fadedist/targetname 字段，交由 VBSP 校验；若报无效键再单独处理。",
        ],
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
