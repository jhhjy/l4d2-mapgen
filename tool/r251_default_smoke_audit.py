# -*- coding: utf-8 -*-
"""R251：最终默认出生 smoke 审计。

只读 console.log 副本与截图，统计 Map 行、fatal、DCT、实体溢出和已知错误。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
CONSOLE = ROOT / "r251_skyscraper_c2_default_console.log"
SHOT = ROOT / "r251_skyscraper_c2_default.png"
OUT = ROOT / "r251_skyscraper_c2_default_smoke.json"
MAP = "skyscraper_c2"
BAD_PATTERNS = (
    "Error reading material",
    "Material not found",
    "not precached",
    "CModelLoader",
    "MapEntity",
    "Engine Error",
    "Leak",
    "classname missing",
    "missing stringtable dictionary",
    "This map is not final",
    "Unable to load",
    "Failed to load",
)


def sha(path: Path) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """输出审计 JSON。"""
    text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
    bad = [p for p in BAD_PATTERNS if p in text]
    with Image.open(SHOT) as im:
        size = list(im.size)
    audit = {
        "round": "R251",
        "map": MAP,
        "console": str(CONSOLE),
        "console_bytes": CONSOLE.stat().st_size,
        "console_sha256": sha(CONSOLE),
        "screenshot": str(SHOT),
        "size": size,
        "screenshot_sha256": sha(SHOT),
        "map_lines": text.count(f"Map: {MAP}"),
        "fatal": text.count("FATAL ERROR"),
        "dct_warning": text.count("missing stringtable dictionary"),
        "extents_error": text.count("extents") + text.count("Extents"),
        "host_newgame": text.count("Host_NewGame"),
        "console_bad": bad,
        "pass": (not bad and text.count(f"Map: {MAP}") == 1 and text.count("FATAL ERROR") == 0),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
