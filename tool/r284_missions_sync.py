# -*- coding: utf-8 -*-
"""R284：把游戏侧 missions/*.txt 原样补进工程，并审计命名合法性。

只做两件事：
1. 逐份字节级复制（不做任何文本处理，保住原编码与换行）；
2. 复制后核对 SHA256，并读取每份的 "Name" 字段，判断是否含非字母数字字符
   （L4D2 会打印 "Only alphanumeric characters allowed in mission name"）。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME_MISSIONS = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\missions")
PROJ_MISSIONS = ROOT / "missions"
OUT_JSON = ROOT / "reports" / "r284_missions_audit.json"

FILES = [
    "island_campaign.txt",
    "maze_campaign.txt",
    "metro_campaign.txt",
    "skyscraper_campaign.txt",
    "wheat_campaign.txt",
]


def sha256(path: Path) -> str:
    """整文件 SHA256，用于确认复制前后完全一致。"""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def read_name(path: Path) -> str | None:
    """从 mission 文件里取 "Name" 值；取不到返回 None。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'"Name"\s+"([^"]*)"', text)
    return m.group(1) if m else None


def main() -> int:
    PROJ_MISSIONS.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in FILES:
        src = GAME_MISSIONS / name
        dst = PROJ_MISSIONS / name
        row = {"file": name}
        if not src.exists():
            row["status"] = "source_missing"
            rows.append(row)
            continue
        shutil.copyfile(src, dst)  # 字节级复制，不解释内容
        row.update(
            {
                "status": "copied",
                "bytes": dst.stat().st_size,
                "game_sha256": sha256(src),
                "project_sha256": sha256(dst),
                "hash_equal": sha256(src) == sha256(dst),
                "mission_name": read_name(dst),
            }
        )
        # 命名合法性：只允许字母与数字
        mn = row["mission_name"]
        row["name_alnum_only"] = bool(mn) and bool(re.fullmatch(r"[A-Za-z0-9]+", mn or ""))
        rows.append(row)

    payload = {
        "round": "R284",
        "source_dir": str(GAME_MISSIONS),
        "project_dir": str(PROJ_MISSIONS),
        "files": rows,
        "all_hash_equal": all(r.get("hash_equal") for r in rows if r.get("status") == "copied"),
        "illegal_names": [r["file"] for r in rows if r.get("name_alnum_only") is False],
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    for r in rows:
        if r.get("status") == "copied":
            print(
                f"{r['file']:26s} {r['bytes']:5d} B  hash_equal={r['hash_equal']}  "
                f"Name={r['mission_name']!r}  alnum_only={r['name_alnum_only']}"
            )
        else:
            print(f"{r['file']:26s} {r['status']}")
    print("ALL_HASH_EQUAL=", payload["all_hash_equal"])
    print("ILLEGAL_NAMES=", payload["illegal_names"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
