# -*- coding: utf-8 -*-
"""R247 补做：15 图全量只读巡检（BSP/NAV/VPK/实体/静态道具/PVS/HDR/console/哈希）。

规范源：
- island/wheat/metro/skyscraper: maps/campaign/<name>.bsp
- maze: maps/<name>.bsp
不修改任何地图；只读审计，输出 JSON/Markdown。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = REPORTS / "r247_15map_full_readonly_audit.json"
MD = REPORTS / "r247_15map_full_readonly_audit.md"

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
COVER_NOTE = {
    "island_c1": "R248 湿沙（本轮）",
    "island_c2": "R246 湿沙",
    "island_c3": "R237 环岛海/沙岸；R133 湿沙",
    "wheat_c1": "R238 长降雨",
    "wheat_c2": "R240 长降雨",
    "wheat_c3": "R239 长降雨",
    "maze_alone": "R241 钢构走道",
    "maze_c2": "中央直线路线未改",
    "maze_c3": "中央直线路线未改",
    "metro_c1": "R245 站台盲道钉",
    "metro_c2": "R244 站台盲道钉",
    "metro_c3": "R243 楼梯首级防滑条",
    "skyscraper_c1": "R171 消防栓等旧轮",
    "skyscraper_c2": "屋顶/街面层次未做",
    "skyscraper_c3": "R242 杂草静态化",
}
# 显式指定该图最近一次正式 smoke console，避免把更晚的诊断/相机 console 当成正式结果。
CONSOLE_PREF = {
    "island_c1": "r248_island_c1_final_console.log",
    "island_c2": "r246_island_c2_final_console.log",
    "island_c3": "r237_island_c3_console.log",
    "wheat_c1": "r238_wheat_c1_final_console.log",
    "wheat_c2": "r240_wheat_c2_clean_default_console.log",
    "wheat_c3": "r239_wheat_c3_final_console.log",
    "maze_alone": "r241_maze_alone_final_console.log",
    "maze_c2": "r153_maze_c2_console.log",
    "maze_c3": "r151_maze_c3_console.log",
    "metro_c1": "r245_metro_c1_final_console.log",
    "metro_c2": "r244_metro_c2_final_console.log",
    "metro_c3": "r243_metro_c3_final_console.log",
    "skyscraper_c1": "r127_skyscraper_c1_final_console.log",
    "skyscraper_c2": "r128_skyscraper_c2_final_console.log",
    "skyscraper_c3": "r242_skyscraper_c3_after_console.log",
}


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def latest(pattern: str) -> Path | None:
    """按文件名模式取最新文件。"""
    items = sorted(REPORTS.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return items[0] if items else None


def read_final_audit(name: str) -> dict | None:
    """读取该图最新 final_audit 的关键字段。"""
    p = latest(f"*{name}*final_audit.json")
    if not p:
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"path": str(p), "error": f"{type(exc).__name__}: {exc}"}
    return {
        "path": str(p),
        "round": data.get("round"),
        "pass": bool(data.get("pass", data.get("all_pass", False))),
        "checks": data.get("checks"),
    }


def read_console(name: str) -> dict | None:
    """读取该图最近一次正式 smoke console 的关键状态。"""
    p = REPORTS / CONSOLE_PREF[name]
    if not p.exists():
        return None
    text = p.read_text(encoding="utf-8", errors="ignore")
    return {
        "path": str(p),
        "bytes": p.stat().st_size,
        "fatal": text.count("FATAL ERROR"),
        "map_lines": len(re.findall(rf"Map: {re.escape(name)}", text)),
        "stringtable_warning": text.count("missing stringtable dictionary"),
        "invalid_spawn": text.count("Invalid counterterrorist spawnpoint"),
    }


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
        pack_digests[theme] = {
            n: digest(v[n].read())
            for n in names if n.startswith("maps/") and n.endswith(".bsp")
        }
        checks.append({"name": f"pack_{theme}_exists", "ok": path.exists(), "detail": str(path)})
        checks.append({"name": f"pack_{theme}_entries", "ok": len(names) > 0, "detail": len(names)})

    for name, src in CANON.items():
        game_bsp = GAME / "maps" / f"{name}.bsp"
        game_nav = GAME / "maps" / f"{name}.nav"
        row = {
            "map": name,
            "source": str(src),
            "source_exists": src.exists(),
            "game_exists": game_bsp.exists(),
            "nav_exists": game_nav.exists(),
            "cover_note": COVER_NOTE[name],
        }
        checks.append({"name": f"{name}_source_exists", "ok": src.exists(), "detail": str(src)})
        checks.append({"name": f"{name}_game_exists", "ok": game_bsp.exists(), "detail": str(game_bsp)})
        if not src.exists() or not game_bsp.exists():
            row["error"] = "missing"
            rows.append(row)
            continue
        src_sha = sha(src)
        game_sha = sha(game_bsp)
        try:
            b = BSP(str(src))
            parse_error = None
            entities = len(b.ents.entities)
            static_props = len(b.props)
            pvs = len(b.lumps[BSP_LUMPS.VISIBILITY].data)
            hdr = len(b.lumps[BSP_LUMPS.LIGHTING_HDR].data)
            pak_entries = len(b.pakfile.namelist()) if b.pakfile else 0
            dct = [x for x in b.pakfile.namelist() if x.endswith(".dct")] if b.pakfile else []
        except Exception as exc:
            parse_error = f"{type(exc).__name__}: {exc}"
            entities = static_props = pvs = hdr = pak_entries = None
            dct = []
        row.update({
            "bytes": src.stat().st_size,
            "sha256": src_sha,
            "game_bytes": game_bsp.stat().st_size,
            "game_sha256": game_sha,
            "game_match": src_sha == game_sha,
            "nav_bytes": game_nav.stat().st_size if game_nav.exists() else None,
            "nav_sha256": sha(game_nav) if game_nav.exists() else None,
            "entities": entities,
            "static_props": static_props,
            "pvs": pvs,
            "hdr": hdr,
            "pak_entries": pak_entries,
            "dct": dct,
            "parse_error": parse_error,
        })
        checks.append({"name": f"{name}_parse", "ok": parse_error is None, "detail": parse_error})
        checks.append({"name": f"{name}_game_hash", "ok": src_sha == game_sha,
                       "detail": {"source": src_sha[:16], "game": game_sha[:16]}})
        checks.append({"name": f"{name}_nav_exists", "ok": game_nav.exists(), "detail": str(game_nav)})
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
        root_shadow = MAPS / f"{name}.bsp"
        if root_shadow != src and root_shadow.exists():
            shadow_sha = sha(root_shadow)
            row["root_shadow"] = {
                "path": str(root_shadow),
                "bytes": root_shadow.stat().st_size,
                "sha256": shadow_sha,
                "matches_source": shadow_sha == src_sha,
            }
        row["final_audit"] = read_final_audit(name)
        row["console"] = read_console(name)
        rows.append(row)

    passed = sum(1 for c in checks if c["ok"])
    result = {
        "round": "R247",
        "mode": "read_only_allmaps",
        "note": "R247 原巡检文件未落盘；本文件为补做，R248 c1 改动后复核 15 图。",
        "canonical_rule": "island/wheat/metro/skyscraper -> maps/campaign; maze -> maps/",
        "rows": rows,
        "pack_entry_counts": pack_entry_counts,
        "checks": checks,
        "passed": passed,
        "total": len(checks),
        "all_pass": all(c["ok"] for c in checks),
        "known_gaps": [
            "maze_c2/c3 仍为中央直线路线，未做折返/高差。",
            "skyscraper_c2 屋顶/街面层次未做。",
            "metro_c3 的 ENT 旧问题可能仍让 srctools 解析报错；BSP 仍可被引擎载入。",
            "metro/skyscraper 无战役 VPK，按 loose BSP 读取。",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# R247 15 图全量只读巡检（补做）",
        "",
        "> R247 原巡检文件实际未落盘；本文件为补做，数据在 R248 `island_c1` 湿沙改动后复核。",
        "",
        "规范源：island/wheat/metro/skyscraper 取 `maps/campaign/`；maze 取 `maps/` 根。",
        "",
        "| 地图 | 源 BSP | 解析 | 实体 | 静态道具 | PVS | HDR | 游戏 BSP | NAV | 包 | 最新改动 |",
        "|---|---:|---|---:|---:|---:|---:|---|---|---|---|",
    ]
    for r in rows:
        if "bytes" not in r:
            lines.append(f"| {r['map']} | MISSING | - | - | - | - | - | - | - | - | {r['cover_note']} |")
            continue
        pack = "loose" if r.get("pack_entry") is None else ("OK" if r.get("pack_match") else "MISMATCH")
        parse = "OK" if r.get("parse_error") is None else "ERR"
        ent = "-" if r["entities"] is None else r["entities"]
        props = "-" if r["static_props"] is None else r["static_props"]
        pv = "-" if r["pvs"] is None else f"{r['pvs']:,}"
        hd = "-" if r["hdr"] is None else f"{r['hdr']:,}"
        nav = "OK" if r.get("nav_exists") else "MISSING"
        lines.append(
            f"| {r['map']} | {r['bytes']:,} B | {parse} | {ent} | {props} | "
            f"{pv} | {hd} | {'OK' if r['game_match'] else 'MISMATCH'} | {nav} | {pack} | {r['cover_note']} |"
        )
    lines += [
        "",
        f"检查通过：{passed}/{len(checks)}，`all_pass={str(result['all_pass']).lower()}`。",
        "",
        "## 最近 console / 终审",
        "",
        "| 地图 | console | Map 行 | FATAL | DCT 警告 | 最新终审 |",
        "|---|---|---:|---:|---:|---|",
    ]
    for r in rows:
        c = r.get("console")
        a = r.get("final_audit")
        ctext = f"`{Path(c['path']).name}` / {c['bytes']:,} B" if c else "无"
        cline = f"{c['map_lines']} | {c['fatal']} | {c['stringtable_warning']}" if c else "- | - | -"
        if a:
            audit_text = f"`{Path(a['path']).name}` / pass={a.get('pass')}"
        else:
            audit_text = "无"
        lines.append(f"| {r['map']} | {ctext} | {cline} | {audit_text} |")
    lines += [
        "",
        "## 已知缺口",
        "",
        *[f"- {x}" for x in result["known_gaps"]],
        "",
        "## 备注",
        "",
        "- 本审计只读，未修改任何 BSP/VPK/NAV。",
        "- island/wheat 的 `maps` 根目录同名 BSP 是旧影子副本，规范源在 `maps/campaign`。",
        "- 三套战役包只覆盖 island/wheat/maze；metro/skyscraper 当前按 loose BSP 读取。",
    ]
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"passed": passed, "total": len(checks), "all_pass": result["all_pass"]}, ensure_ascii=False))
    print(MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
