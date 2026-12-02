# -*- coding: utf-8 -*-
"""R262：15 图全量只读巡检（BSP/NAV/VPK/实体/静态道具/PVS/HDR/console/哈希）。

规范源：
- island/wheat/metro/skyscraper: maps/campaign/<name>.bsp
- maze: maps/<name>.bsp

本脚本不修改任何地图，只读并输出 JSON/Markdown。
相比 R247，新增：
1. NAV 头 offset 12 的 bsp_size 与源 BSP 尺寸核对；
2. maps/ 根目录同名影子 BSP 是否与规范源一致；
3. PVS 是否为空、BSP 内 PAK 是否带 DCT；
4. 正式 console 的 Map/FATAL/stringtable 统计。
"""
from __future__ import annotations

import gc
import hashlib
import json
import re
import struct
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = REPORTS / "r262_15map_full_readonly_audit.json"
MD = REPORTS / "r262_15map_full_readonly_audit.md"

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
    "island_c1": "R248 湿沙岸线",
    "island_c2": "R246 湿沙岸线",
    "island_c3": "R237 环岛海/沙岸；R133 湿沙",
    "wheat_c1": "R238 长降雨",
    "wheat_c2": "R240 长降雨",
    "wheat_c3": "R239 长降雨",
    "maze_alone": "R261 连续钢坡 + 坡顶 landing",
    "maze_c2": "R255 NAV 重建 + U 台 BOT",
    "maze_c3": "R256 NAV 重建 + 低台 BOT",
    "metro_c1": "R245 站台盲道钉",
    "metro_c2": "R244 站台盲道钉",
    "metro_c3": "R243 楼梯首级防滑条",
    "skyscraper_c1": "R171 消防栓等旧轮",
    "skyscraper_c2": "R260 检修口视觉收口",
    "skyscraper_c3": "R242 杂草静态化",
}
# 正式 smoke console 候选；按顺序取第一个存在的，避免把诊断/相机 console 当正式结果。
CONSOLE_CANDIDATES = {
    "island_c1": ["r248_island_c1_final_console.log", "r248_island_c1_diag_console.log"],
    "island_c2": ["r246_island_c2_final_console.log", "r246_island_c2_camera_console.log"],
    "island_c3": ["r237_island_c3_console.log"],
    "wheat_c1": ["r238_wheat_c1_final_console.log"],
    "wheat_c2": ["r240_wheat_c2_clean_default_console.log"],
    "wheat_c3": ["r239_wheat_c3_final_console.log"],
    "maze_alone": ["r261_maze_alone_formal_smoke.log", "r252_maze_alone_pack_console.log"],
    "maze_c2": ["r255_maze_c2_bot_console.log", "r153_maze_c2_console.log"],
    "maze_c3": ["r256_maze_c3_bot_console.log", "r151_maze_c3_console.log"],
    "metro_c1": ["r245_metro_c1_final_console.log"],
    "metro_c2": ["r244_metro_c2_final_console.log"],
    "metro_c3": ["r243_metro_c3_final_console.log"],
    "skyscraper_c1": ["r127_skyscraper_c1_final_console.log"],
    "skyscraper_c2": ["r260_skyscraper_c2_formal_smoke.log", "r260_door_cam_console.log"],
    "skyscraper_c3": ["r242_skyscraper_c3_after_console.log"],
}


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def nav_header(path: Path) -> dict | None:
    """读取 NAV 头：magic/version/offset12 bsp_size。

    L4D2 NAV 头部 offset 12 记录生成时的 BSP 尺寸；只读，不修改。
    """
    if not path.exists():
        return None
    data = path.read_bytes()[:32]
    if len(data) < 16:
        return {"magic": data[:4].hex(), "version": None, "bsp_size": None, "short": True}
    try:
        magic = data[:4].decode("ascii", errors="replace")
    except Exception:
        magic = data[:4].hex()
    return {
        "magic": magic,
        "version": struct.unpack_from("<I", data, 4)[0],
        "bsp_size": struct.unpack_from("<I", data, 12)[0],
    }


def read_final_audit(name: str) -> dict | None:
    """读取该图最新 final_audit 的关键字段（仅作参考，不计入核心 90 项）。"""
    items = sorted(
        REPORTS.glob(f"*{name}*final_audit.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not items:
        return None
    p = items[0]
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"path": str(p), "error": f"{type(exc).__name__}: {exc}"}
    return {
        "path": str(p),
        "round": data.get("round"),
        "pass": bool(data.get("pass", data.get("all_pass", False))),
    }


def read_console(name: str) -> dict | None:
    """读取正式 smoke console 的关键状态。"""
    for candidate in CONSOLE_CANDIDATES[name]:
        p = REPORTS / candidate
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        lines = text.splitlines()
        bad_lines = [
            line for line in lines
            if re.search(
                r"FATAL ERROR|Engine Error|Executable crashed|Map coordinate extents|"
                r"Host_EndGame|Unable to load|Failed to load|not precached",
                line,
                re.IGNORECASE,
            )
        ]
        return {
            "path": str(p),
            "bytes": p.stat().st_size,
            "fatal": text.upper().count("FATAL ERROR"),
            "map_lines": len(re.findall(rf"Map: {re.escape(name)}", text)),
            "credits_lines": len(re.findall(r"Map: credits", text)),
            "stringtable_warning": text.count("missing stringtable dictionary"),
            "bad_lines": bad_lines[:10],
        }
    return None


def main() -> None:
    """执行只读巡检并输出 JSON/Markdown。"""
    rows = []
    checks = []
    diagnostics = []
    pack_digests = {}
    pack_entry_counts = {}
    pack_errors = {}

    # 先读三套战役包内的 BSP 哈希，作为核心 9 项包一致性检查。
    for theme, path in PACKS.items():
        try:
            v = VPK(str(path))
            names = sorted(v.filenames())
            pack_entry_counts[theme] = len(names)
            pack_digests[theme] = {
                n: digest(v[n].read())
                for n in names
                if n.startswith("maps/") and n.endswith(".bsp")
            }
        except Exception as exc:
            pack_entry_counts[theme] = 0
            pack_digests[theme] = {}
            pack_errors[theme] = f"{type(exc).__name__}: {exc}"
        checks.append({"name": f"pack_{theme}_exists", "ok": path.exists(), "detail": str(path)})
        checks.append({
            "name": f"pack_{theme}_entries",
            "ok": pack_entry_counts[theme] > 0,
            "detail": {"entries": pack_entry_counts[theme], "error": pack_errors.get(theme)},
        })

    for name, src in CANON.items():
        game_bsp = GAME / "maps" / f"{name}.bsp"
        game_nav = GAME / "maps" / f"{name}.nav"
        row = {
            "map": name,
            "source": str(src),
            "cover_note": COVER_NOTE[name],
        }
        checks.append({"name": f"{name}_source_exists", "ok": src.exists(), "detail": str(src)})
        checks.append({"name": f"{name}_game_exists", "ok": game_bsp.exists(), "detail": str(game_bsp)})
        if not src.exists() or not game_bsp.exists():
            row["error"] = "missing"
            checks.append({"name": f"{name}_parse", "ok": False, "detail": "missing"})
            checks.append({"name": f"{name}_game_hash", "ok": False, "detail": "missing"})
            checks.append({"name": f"{name}_nav_exists", "ok": game_nav.exists(), "detail": str(game_nav)})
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
        finally:
            # 及时释放整张 BSP，避免 15 图连续解析时内存叠加。
            b = None
            gc.collect()

        nav = nav_header(game_nav)
        row.update({
            "bytes": src.stat().st_size,
            "sha256": src_sha,
            "game_bytes": game_bsp.stat().st_size,
            "game_sha256": game_sha,
            "game_match": src_sha == game_sha,
            "nav_bytes": game_nav.stat().st_size if game_nav.exists() else None,
            "nav_sha256": sha(game_nav) if game_nav.exists() else None,
            "nav_header": nav,
            "nav_header_match": bool(nav and nav.get("bsp_size") == src.stat().st_size),
            "entities": entities,
            "static_props": static_props,
            "pvs": pvs,
            "hdr": hdr,
            "pak_entries": pak_entries,
            "dct": dct,
            "parse_error": parse_error,
        })
        checks.append({"name": f"{name}_parse", "ok": parse_error is None, "detail": parse_error})
        checks.append({
            "name": f"{name}_game_hash",
            "ok": src_sha == game_sha,
            "detail": {"source": src_sha[:16], "game": game_sha[:16]},
        })
        checks.append({"name": f"{name}_nav_exists", "ok": game_nav.exists(), "detail": str(game_nav)})

        theme = name.split("_")[0]
        if theme in PACKS:
            entry = f"maps/{name}.bsp"
            pack_digest = pack_digests[theme].get(entry)
            row["pack_entry"] = entry
            row["pack_match"] = pack_digest == src_sha
            checks.append({
                "name": f"{name}_pack_hash",
                "ok": pack_digest == src_sha,
                "detail": {"pack": (pack_digest or "MISSING")[:16], "source": src_sha[:16]},
            })
        else:
            row["pack_entry"] = None
            row["pack_match"] = None
            row["pack_note"] = "该主题无战役 VPK；游戏按 loose BSP 读取"

        # 根目录影子 BSP：campaign 图若存在同名旧副本，必须与规范源一致。
        root_shadow = MAPS / f"{name}.bsp"
        if root_shadow != src and root_shadow.exists():
            shadow_sha = sha(root_shadow)
            row["root_shadow"] = {
                "path": str(root_shadow),
                "bytes": root_shadow.stat().st_size,
                "sha256": shadow_sha,
                "matches_source": shadow_sha == src_sha,
            }
            if shadow_sha != src_sha:
                diagnostics.append(
                    f"{name} 根目录影子 BSP 与 campaign 规范源不一致："
                    f"{root_shadow.stat().st_size:,} B / {shadow_sha[:16]} vs {src.stat().st_size:,} B / {src_sha[:16]}"
                )
        else:
            row["root_shadow"] = None

        # 以下为“债务诊断”，只记录，不计入核心 90 项，避免把历史 NAV 旧头混同发布阻断。
        if nav and nav.get("bsp_size") != src.stat().st_size:
            diagnostics.append(
                f"{name} NAV 头 bsp_size={nav.get('bsp_size')}，源 BSP={src.stat().st_size}，"
                f"差值={None if nav.get('bsp_size') is None else src.stat().st_size - nav.get('bsp_size')}"
            )
        if pvs == 0:
            diagnostics.append(f"{name} PVS 为 0（无可见性数据）")
        if pvs is None:
            diagnostics.append(f"{name} PVS 无法解析")
        if pak_entries and not dct:
            diagnostics.append(f"{name} BSP 内 PAK 有 {pak_entries} 条但无 DCT")
        if parse_error:
            diagnostics.append(f"{name} srctools 解析失败：{parse_error}")

        row["final_audit"] = read_final_audit(name)
        row["console"] = read_console(name)
        rows.append(row)

    passed = sum(1 for c in checks if c["ok"])
    failed = [c for c in checks if not c["ok"]]
    result = {
        "round": "R262",
        "mode": "read_only_allmaps",
        "note": "R262 为 15 轮节点全量只读巡检；未编译、未修改 BSP/NAV/VPK。",
        "canonical_rule": "island/wheat/metro/skyscraper -> maps/campaign; maze -> maps/",
        "rows": rows,
        "pack_entry_counts": pack_entry_counts,
        "pack_errors": pack_errors,
        "checks": checks,
        "passed": passed,
        "total": len(checks),
        "all_pass": all(c["ok"] for c in checks),
        "failed_checks": failed,
        "diagnostics": diagnostics,
        "known_gaps": [
            "maze_alone 低区 z0 入口仍未打通；R261 只证明坡面中段→z192 走道。",
            "maze_c2 1/3 BOT 留地面；maze_c3 西台控制面 0。",
            "metro_c1 PVS 字节长度 2,358,668 B，旧 PVS=0 结论已过时；是否全零仍需解压核验。",
            "wheat_c2 BSP 内无 DCT、正式 console 有 missing stringtable 警告，未解决。",
            "skyscraper_c2 R260 未验收，BOT 1/3 严格 z400、2/3 z412。",
            "skyscraper_c1 NAV 头仍 25,638,724 与 BSP 20,444,545 不一致，缺近期正式 smoke。",
            "island/wheat 六图 NAV 头仍是旧 BSP 尺寸；根目录同图影子 BSP 也仍是旧版。",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# R262 15 图全量只读巡检",
        "",
        "> 15 轮节点巡检；只读，未编译、未修改任何 BSP/NAV/VPK。",
        "",
        "规范源：island/wheat/metro/skyscraper 取 `maps/campaign/`；maze 取 `maps/` 根。",
        "",
        f"核心检查：**{passed}/{len(checks)}**，`all_pass={str(result['all_pass']).lower()}`。",
        "",
        "| 地图 | 源 BSP | 解析 | 实体 | 静态道具 | PVS | HDR | 游戏 BSP | NAV | 包 | 最近改动 |",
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
        nav = "OK" if r.get("nav_bytes") else "MISSING"
        lines.append(
            f"| {r['map']} | {r['bytes']:,} B | {parse} | {ent} | {props} | "
            f"{pv} | {hd} | {'OK' if r['game_match'] else 'MISMATCH'} | {nav} | {pack} | {r['cover_note']} |"
        )

    lines += [
        "",
        "## 核心失败项",
        "",
    ]
    if failed:
        for c in failed:
            detail = c.get("detail")
            lines.append(f"- `{c['name']}`：{json.dumps(detail, ensure_ascii=False)}")
    else:
        lines.append("- 无。")

    lines += [
        "",
        "## 债务诊断（不计入核心 90 项）",
        "",
    ]
    if diagnostics:
        for x in diagnostics:
            lines.append(f"- {x}")
    else:
        lines.append("- 无。")

    lines += [
        "",
        "## 正式 console / 终审",
        "",
        "| 地图 | console | Map 行 | credits | FATAL | DCT 警告 | bad lines | 最新终审 |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        c = r.get("console")
        a = r.get("final_audit")
        if c:
            ctext = f"`{Path(c['path']).name}` / {c['bytes']:,} B"
            cline = f"{c['map_lines']} | {c['credits_lines']} | {c['fatal']} | {c['stringtable_warning']} | {len(c['bad_lines'])}"
        else:
            ctext, cline = "无", "- | - | - | - | -"
        audit_text = f"`{Path(a['path']).name}` / pass={a.get('pass')}" if a else "无"
        lines.append(f"| {r['map']} | {ctext} | {cline} | {audit_text} |")

    lines += [
        "",
        "## 已知缺口",
        "",
        *[f"- {x}" for x in result["known_gaps"]],
        "",
        "## 备注",
        "",
        "- 核心 90 项与 R247 口径一致：3 包存在 + 3 包条目 + 每图 5 项（源/游戏/解析/哈希/NAV）+ 9 个包内 BSP 哈希。",
        "- NAV 头偏移是历史债务诊断，不计入核心 90 项；BOT 回归仍以各图 bot audit 为准。",
        "- 本审计只读，未修改任何 BSP/VPK/NAV。",
    ]
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "passed": passed,
        "total": len(checks),
        "all_pass": result["all_pass"],
        "failed": [c["name"] for c in failed],
        "diagnostics": len(diagnostics),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
