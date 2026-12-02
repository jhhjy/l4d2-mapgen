# -*- coding: utf-8 -*-
"""R171：扫描游戏 addons 中是否还有旧 skyscraper_c1 BSP 覆盖 loose。

只读；列出每个含 maps/skyscraper_c1.bsp 的 VPK、条目大小与内容 SHA256，
并与源 BSP 哈希对比，判断实拍是否加载了旧图。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
SOURCE = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
OUT = ROOT / "reports" / "r171_pack_scan.json"
ENTRY = "maps/skyscraper_c1.bsp"


def digest(data: bytes) -> str:
    """内容 SHA256，大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """扫描 addons 与 maps 下 VPK。"""
    source_sha = digest(SOURCE.read_bytes())
    hits = []
    for path in sorted(list((GAME / "addons").glob("*.vpk")) + list((GAME / "maps").glob("*.vpk"))):
        try:
            v = VPK(str(path))
            names = set(v.filenames())
        except Exception as exc:  # 损坏包跳过，但记录
            hits.append({"pack": str(path), "error": str(exc)})
            continue
        if ENTRY not in names:
            continue
        data = v[ENTRY].read()
        hits.append({
            "pack": str(path),
            "bytes": len(data),
            "sha256": digest(data),
            "match_source": digest(data) == source_sha,
        })

    result = {
        "round": "R171",
        "entry": ENTRY,
        "source_bytes": SOURCE.stat().st_size,
        "source_sha256": source_sha,
        "hits": hits,
        "all_pass": all(h.get("match_source") for h in hits if "sha256" in h),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
