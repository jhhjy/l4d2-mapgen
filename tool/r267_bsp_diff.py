# -*- coding: utf-8 -*-
"""R267：对比正式/探针 BSP 的 lump 尺寸，排查探针生成副作用。"""
from pathlib import Path
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
FILES = [ROOT / "maps" / "maze_c3.bsp", ROOT / "maps" / "_R267_bot_probe.bsp"]


def main() -> int:
    """按 lump 名称对比 size/offset。"""
    rows = {}
    for p in FILES:
        b = BSP(p)
        data = {}
        for lump in b.lumps.values():
            name = getattr(lump, "name", str(lump))
            data[name] = {"version": getattr(lump, "version", None),
                          "size": getattr(lump, "size", None),
                          "offset": getattr(lump, "offset", None)}
        rows[p.name] = {"bytes": p.stat().st_size, "lumps": data}
    names = sorted(set().union(*[set(r["lumps"]) for r in rows.values()]))
    for name in names:
        a = rows[FILES[0].name]["lumps"].get(name, {})
        b = rows[FILES[1].name]["lumps"].get(name, {})
        if a.get("size") != b.get("size") or a.get("offset") != b.get("offset"):
            print(name, "formal", a, "probe", b)
    print("TOTAL", {k: v["bytes"] for k, v in rows.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
