# -*- coding: utf-8 -*-
"""R187：15 图只读全量巡检（R185/R186 后的欠账补检）。

规范源路径：
- island/wheat/metro/skyscraper: maps/campaign/<name>.bsp
- maze: maps/<name>.bsp
检查源 BSP、游戏 loose、三套战役包内条目、实体/静态道具/PVS/HDR。
不修改任何地图。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "R232_allmaps_audit.json"
MD = ROOT / "reports" / "R232_allmaps_audit.md"

CANON = {
    "island_c1": MAPS / "campaign" / "island_c1.bsp",
    "island_c2": MAPS / "campaign" / "island_c2.bsp",
    "island_c3": MAPS / "campaign" / "island_c3.bsp",
    "wheat_c1": MAPS / "campaign" / "wheat_c1.bsp",
    "wheat_c2": MAPS / "campaign" / "wheat_c2.bsp",
    "wheat_c3": MAPS / "campaign" / "wheat_c3.bsp",
    "maze_alone": MAPS / "maze_alone.bsp",
    "maze_c2": MAPS / "maze_c2.bsp",
    "maze_c3": MAPS / "maze_c3.bsp",
    "metro_c1": MAPS / "campaign" / "metro_c1.bsp",
    "metro_c2": MAPS / "campaign" / "metro_c2.bsp",
    "metro_c3": MAPS / "campaign" / "metro_c3.bsp",
    "skyscraper_c1": MAPS / "campaign" / "skyscraper_c1.bsp",
    "skyscraper_c2": MAPS / "campaign" / "skyscraper_c2.bsp",
    "skyscraper_c3": MAPS / "campaign" / "skyscraper_c3.bsp",
}
PACKS = {
    "island": MAPS / "island_campaign.vpk",
    "wheat": MAPS / "wheat_campaign.vpk",
    "maze": MAPS / "maze_campaign.vpk",
}
PACK_MAPS = {
    "island": ("island_c1", "island_c2", "island_c3"),
    "wheat": ("wheat_c1", "wheat_c2", "wheat_c3"),
    "maze": ("maze_alone", "maze_c2", "maze_c3"),
}


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """执行只读巡检并输出 JSON/Markdown。"""
    rows = []
    checks = []
    pack_digests = {}
    pack_entry_counts = {}
    for theme, path in PACKS.items():
        v = VPK(str(path))
        names = sorted(v.filenames())
        pack_entry_counts[theme] = len(names)
        pack_digests[theme] = {n: digest(v[n].read()) for n in names if n.startswith("maps/") and n.endswith(".bsp")}
        checks.append({"name": f"pack_{theme}_exists", "ok": path.exists(), "detail": str(path)})
        # 三个战役包条目数不同：island/maze 191，wheat 202；只要求非空且地图条目齐全。
        checks.append({"name": f"pack_{theme}_entries", "ok": len(names) > 0, "detail": len(names)})

    for name, src in CANON.items():
        game = GAME / "maps" / f"{name}.bsp"
        src_exists = src.exists()
        game_exists = game.exists()
        row = {
            "map": name,
            "source": str(src),
            "source_exists": src_exists,
            "game_exists": game_exists,
        }
        checks.append({"name": f"{name}_source_exists", "ok": src_exists, "detail": str(src)})
        checks.append({"name": f"{name}_game_exists", "ok": game_exists, "detail": str(game)})
        if not src_exists or not game_exists:
            row["error"] = "missing"
            rows.append(row)
            continue
        src_sha = sha(src)
        game_sha = sha(game)
        # metro_c3 的 ENT 尾部有重复 NUL，srctools 会拒绝解析；单独记录，不拖垮整轮。
        try:
            b = BSP(str(src))
            parse_error = None
            entities = len(b.ents.entities)
            static_props = len(b.props)
            pvs = len(b.lumps[BSP_LUMPS.VISIBILITY].data)
            hdr = len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        except Exception as exc:
            parse_error = f"{type(exc).__name__}: {exc}"
            entities = static_props = pvs = hdr = None
        row.update({
            "bytes": src.stat().st_size,
            "sha256": src_sha,
            "game_bytes": game.stat().st_size,
            "game_sha256": game_sha,
            "game_match": src_sha == game_sha,
            "entities": entities,
            "static_props": static_props,
            "pvs": pvs,
            "hdr": hdr,
            "parse_error": parse_error,
        })
        checks.append({"name": f"{name}_parse", "ok": parse_error is None, "detail": parse_error})
        checks.append({"name": f"{name}_game_hash", "ok": src_sha == game_sha,
                       "detail": {"source": src_sha[:16], "game": game_sha[:16]}})
        theme = name.split("_")[0]
        if theme in PACKS:
            entry = f"maps/{name}.bsp"
            pack_digest = pack_digests[theme].get(entry)
            row["pack_entry"] = entry
            row["pack_match"] = pack_digest == src_sha
            checks.append({"name": f"{name}_pack_hash", "ok": pack_digest == src_sha,
                           "detail": {"pack": (pack_digest or "MISSING")[:16], "source": src_sha[:16]}})
        else:
            row["pack_entry"] = None
            row["pack_match"] = None
            row["pack_note"] = "该主题无战役 VPK；游戏按 loose BSP 读取"
        # 仅记录根目录影子副本是否与规范源不一致，不把它们当 canonical。
        root_shadow = MAPS / f"{name}.bsp"
        if root_shadow != src and root_shadow.exists():
            shadow_sha = sha(root_shadow)
            row["root_shadow"] = {
                "path": str(root_shadow),
                "bytes": root_shadow.stat().st_size,
                "sha256": shadow_sha,
                "matches_source": shadow_sha == src_sha,
            }
        rows.append(row)

    passed = sum(1 for c in checks if c["ok"])
    result = {
        "round": "R232",
        "mode": "read_only_allmaps",
        "canonical_rule": "island/wheat/metro/skyscraper -> maps/campaign; maze -> maps/",
        "rows": rows,
        "pack_entry_counts": pack_entry_counts,
        "checks": checks,
        "passed": passed,
        "total": len(checks),
        "all_pass": all(c["ok"] for c in checks),
        "notes": [
            "本审计不修改 BSP/VPK。",
            "island/wheat 的 maps 根目录同名 BSP 是旧影子副本，规范源在 maps/campaign。",
            "metro/skyscraper 目前没有战役 VPK，游戏读 loose BSP；三套现有战役包只覆盖 island/wheat/maze。",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# R232 15 图只读全量巡检",
        "",
        "规范源：island/wheat/metro/skyscraper 取 `maps/campaign/`；maze 取 `maps/` 根。",
        "",
        "| 地图 | 源 BSP | 解析 | 实体 | 静态道具 | PVS | HDR | 游戏哈希 | 战役包 |",
        "|---|---:|---|---:|---:|---:|---:|---|---|",
    ]
    for r in rows:
        if "bytes" not in r:
            lines.append(f"| {r['map']} | MISSING | - | - | - | - | - | - | - |")
            continue
        pack = "loose" if r.get("pack_entry") is None else ("OK" if r.get("pack_match") else "MISMATCH")
        parse = "OK" if r.get("parse_error") is None else "ERR"
        ent = "-" if r["entities"] is None else r["entities"]
        props = "-" if r["static_props"] is None else r["static_props"]
        pv = "-" if r["pvs"] is None else f"{r['pvs']:,}"
        hd = "-" if r["hdr"] is None else f"{r['hdr']:,}"
        lines.append(
            f"| {r['map']} | {r['bytes']:,} B | {parse} | {ent} | {props} | "
            f"{pv} | {hd} | {'OK' if r['game_match'] else 'MISMATCH'} | {pack} |"
        )
    lines += [
        "",
        f"检查通过：{passed}/{len(checks)}，`all_pass={str(result['all_pass']).lower()}`。",
        "",
        "## 影子副本",
        "",
    ]
    for r in rows:
        shadow = r.get("root_shadow")
        if shadow:
            state = "same" if shadow["matches_source"] else "STALE"
            lines.append(f"- `{r['map']}` 根目录 `{shadow['bytes']:,} B`，与规范源 `{state}`。")
    lines += [
        "",
        "## 备注",
        "",
        "- `metro`/`skyscraper` 没有战役 VPK，当前按 loose BSP 读取。",
        "- 三套战役包只覆盖 island/wheat/maze。",
        "- 本审计只读，未修改任何 BSP/VPK。",
    ]
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"passed": passed, "total": len(checks), "all_pass": result["all_pass"]}, ensure_ascii=False))
    print(MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()































