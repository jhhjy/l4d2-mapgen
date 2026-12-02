# -*- coding: utf-8 -*-
"""R171：把已验证可见的 r163 酒店推车临时移到消防栓落点，做实体管线对照。

只替换同长度 origin 字符串，不改实体数量与 BSP 结构；测试后从备份恢复。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
OUT = ROOT / "reports" / "r171_cart_probe.json"
TARGET = b"r163_skyscraper_c1_hotelcart"
OLD = b"-1460.00 -1240.00 596.00"
NEW = b"-1346.00 -1400.00 596.00"


def main() -> None:
    """替换两个文件的 cart origin。"""
    result = {"round": "R171", "target": "r163_skyscraper_c1_hotelcart", "files": []}
    for path in (BSP_PATH, VMF_PATH):
        raw = path.read_bytes()
        if raw.count(TARGET) != 1:
            raise SystemExit(f"{path.name} cart 目标数量异常")
        if raw.count(OLD) != 1:
            raise SystemExit(f"{path.name} cart 旧 origin 数量异常")
        path.write_bytes(raw.replace(OLD, NEW))
        result["files"].append({"path": str(path), "bytes": path.stat().st_size})
    result["all_pass"] = True
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
