# -*- coding: utf-8 -*-
"""R267：统计 maze_c3 正式 VMF/BSP/NAV 的基线与哈希。"""
import hashlib
import json
import re
from pathlib import Path
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r267_maze_c3_baseline.json"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    """读取正式文件并写基线 JSON。"""
    vmf = ROOT / "maps" / "maze_c3.vmf"
    bsp = ROOT / "maps" / "maze_c3.bsp"
    nav = ROOT / "maps" / "maze_c3.nav"
    raw = vmf.read_bytes()
    text = raw.decode("utf-8")
    b = BSP(bsp)
    result = {
        "round": "R267",
        "map": "maze_c3",
        "vmf": {
            "bytes": len(raw),
            "sha256": sha(vmf),
            "crlf": text.count("\r\n"),
            "lf_total": text.count("\n"),
            "lf_only": text.count("\n") - text.count("\r\n"),
            "solid_count": len(re.findall(r"\bsolid\s*\{", text)),
            "func_detail_count": text.count('"classname" "func_detail"'),
        },
        "bsp": {
            "bytes": bsp.stat().st_size,
            "sha256": sha(bsp),
            "entities": len(b.ents.entities),
            "static_props": len(b.props),
        },
        "nav": {
            "bytes": nav.stat().st_size,
            "sha256": sha(nav),
            "header_bsp_bytes": int.from_bytes(nav.read_bytes()[12:16], "little"),
        },
        "game": {
            "bsp_bytes": (GAME / "maps" / "maze_c3.bsp").stat().st_size,
            "bsp_sha256": sha(GAME / "maps" / "maze_c3.bsp"),
            "nav_bytes": (GAME / "maps" / "maze_c3.nav").stat().st_size,
            "nav_sha256": sha(GAME / "maps" / "maze_c3.nav"),
        },
    }
    result["checks"] = {
        "root_game_bsp_same": result["bsp"]["sha256"] == result["game"]["bsp_sha256"],
        "root_game_nav_same": result["nav"]["sha256"] == result["game"]["nav_sha256"],
        "nav_header_matches_bsp": result["nav"]["header_bsp_bytes"] == result["bsp"]["bytes"],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
