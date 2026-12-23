#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =====================================================================
# r614_verify_city_vpk.py —— R614 城市三关战役 VPK 内容逐字节校验
# =====================================================================
# 用途：
#   用 srctools.vpk.VPK 只读打开 city_r613_campaign.vpk，逐项核对：
#   1) 包内条目集合与预期完全一致（无缺失、无多余）；
#   2) 三张 BSP、三份 NAV、三套 <map>.assets 与 R613 工作目录源文件逐字节一致；
#   3) 每份 NAV 头部 offset12 等于对应 BSP 长度，且魔数为 FEEDFACE；
#   4) 三张 BSP 均以 VBSP 魔数开头；
#   5) addoninfo.txt / missions/city_r613.txt / README_INSTALL.txt 内容关键字段正确；
#   6) 三图 assets 清单同为 32 个文件且对应相对路径 SHA256 完全一致。
#
# 用法：
#   python r614_verify_city_vpk.py --vpk <vpk路径> --root <R613工作根>
#       --stage <打包舞台 city_r613_campaign 目录> --out <verify json>
#
# 退出码：0 全部通过；1 有任一项不匹配（详情写入 JSON 与 stdout）。
# =====================================================================
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

from srctools.vpk import VPK


def sha256_bytes(data: bytes) -> str:
    """返回字节串的 SHA256 大写十六进制。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha256_file(path: Path) -> tuple[int, str]:
    """返回文件 (字节数, SHA256 大写)；分块读取避免整文件占内存。"""
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
            size += len(chunk)
    return size, h.hexdigest().upper()


def check_nav_header(nav_bytes: bytes, bsp_len: int) -> dict:
    """核对 NAV 头部：magic=FEEDFACE、offset12 的 BSP 长度与当前 BSP 一致。"""
    if len(nav_bytes) < 16:
        return {"ok": False, "reason": f"NAV 不足 16 字节: {len(nav_bytes)}"}
    magic, version, subversion, bsp_size = struct.unpack("<4I", nav_bytes[:16])
    # 0xFEEDFACE 在 Python 里按无符号读取即为该值，不会出现 PowerShell 的负 Int32 问题
    ok = (magic == 0xFEEDFACE and bsp_size == bsp_len)
    return {
        "ok": ok,
        "magic": f"0x{magic:08X}",
        "version": version,
        "subversion": subversion,
        "nav_bsp_size": bsp_size,
        "bsp_bytes": bsp_len,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vpk", required=True, help="待校验的 city_r613_campaign.vpk")
    ap.add_argument("--root", required=True, help="R613 工作根（含 c1/c2/c3 子目录）")
    ap.add_argument("--stage", required=True, help="打包舞台目录（含 addoninfo/missions/README）")
    ap.add_argument("--out", required=True, help="输出 verify JSON 路径")
    args = ap.parse_args()

    vpk_path = Path(args.vpk)
    root = Path(args.root)
    stage = Path(args.stage)
    out_path = Path(args.out)

    # 读取 VPK 全部条目：srctools 迭代得到 FileInfo，name 形如 maps/city_c1.nav
    # 【R614】vpk.exe 会把包内路径全部转小写（README_INSTALL.txt → readme_install.txt），
    # 因此比较时统一按小写键匹配，避免大小写差异被误报为缺失/多余。
    vpk = VPK(str(vpk_path))
    actual = {}
    for fi in vpk:
        name = fi.name.replace("\\", "/").lower()
        actual[name] = fi

    # 构造预期条目清单：value = (源文件路径, 类别)
    expected: dict[str, tuple[Path, str]] = {}

    # 1) 三图 BSP/NAV + 每图 assets 递归文件
    for idx in (1, 2, 3):
        map_name = f"city_c{idx}"
        src_bsp = root / f"c{idx}" / "gen" / f"{map_name}.bsp"
        src_nav = root / f"c{idx}" / "gen" / "patched" / f"{map_name}.nav"
        expected[f"maps/{map_name}.bsp"] = (src_bsp, "bsp")
        expected[f"maps/{map_name}.nav"] = (src_nav, "nav")
        assets_dir = root / f"c{idx}" / "gen" / f"{map_name}.assets"
        for fp in sorted(assets_dir.rglob("*")):
            if not fp.is_file():
                continue
            rel = fp.relative_to(assets_dir).as_posix()  # 统一用正斜杠写入 VPK 条目
            expected[f"maps/{map_name}.assets/{rel}".lower()] = (fp, "asset")

    # 2) 包元数据：addoninfo / mission / 安装说明（键统一小写）
    expected["addoninfo.txt"] = (stage / "addoninfo.txt", "meta")
    expected["missions/city_r613.txt"] = (stage / "missions" / "city_r613.txt", "meta")
    expected["readme_install.txt"] = (stage / "README_INSTALL.txt", "meta")

    expected_names = sorted(expected.keys())
    actual_names = sorted(actual.keys())
    missing = sorted(set(expected_names) - set(actual_names))
    extra = sorted(set(actual_names) - set(expected_names))

    # 逐条目读取 VPK 字节并与源文件 SHA256 比对（内存中一次只保留一个条目）
    entries = []
    ok_all = not missing and not extra
    map_checks = {}
    asset_summary = {"c1": {"files": 0, "bytes": 0}, "c2": {"files": 0, "bytes": 0}, "c3": {"files": 0, "bytes": 0}}
    asset_rel_hash = {}
    meta_texts = {}

    for name in expected_names:
        src, kind = expected[name]
        if not src.exists():
            entries.append({"name": name, "ok": False, "reason": f"源文件不存在: {src}"})
            ok_all = False
            continue
        src_bytes, src_sha = sha256_file(src)
        rec = {"name": name, "kind": kind, "src_bytes": src_bytes, "src_sha256": src_sha}
        if name not in actual:
            rec["ok"] = False
            rec["reason"] = "VPK 中缺失"
            entries.append(rec)
            continue
        data = actual[name].read()
        rec["vpk_bytes"] = len(data)
        rec["vpk_sha256"] = sha256_bytes(data)
        rec["match_src"] = (len(data) == src_bytes and rec["vpk_sha256"] == src_sha)
        rec["ok"] = bool(rec["match_src"])
        entries.append(rec)
        ok_all = ok_all and rec["ok"]

        if kind == "bsp":
            rec["magic_vbsp"] = data[:4] == b"VBSP"
            ok_all = ok_all and rec["magic_vbsp"]
        elif kind == "nav":
            bsp_name = name[:-4] + ".bsp"
            bsp_len = actual[bsp_name].size if bsp_name in actual else -1
            hdr = check_nav_header(data, bsp_len)
            rec["nav_header"] = hdr
            ok_all = ok_all and hdr["ok"]
        elif kind == "asset":
            # 条目形如 maps/city_c1.assets/materials/...，取 city_c1 再映射为统计键 c1
            map_key = name.split("/")[1].split(".")[0].replace("city_", "")  # c1/c2/c3
            asset_summary[map_key]["files"] += 1
            asset_summary[map_key]["bytes"] += len(data)
            # 记录相对路径 -> SHA256，用于核对三图资产清单一致
            rel = name.split(".assets/", 1)[1]
            asset_rel_hash.setdefault(rel, {})[map_key] = rec["vpk_sha256"]
        elif kind == "meta":
            meta_texts[name] = data.decode("utf-8-sig", errors="replace")

    # 非 map_files 的条目也放进 map_files 便于报告引用
    for rec in entries:
        if rec["kind"] in ("bsp", "nav"):
            map_checks[rec["name"]] = {
                "bytes": rec.get("vpk_bytes"),
                "sha256": rec.get("vpk_sha256"),
                "match_src": rec.get("match_src", False),
            }
            if "nav_header" in rec:
                map_checks[rec["name"]]["nav_header"] = rec["nav_header"]
            if "magic_vbsp" in rec:
                map_checks[rec["name"]]["magic_vbsp"] = rec["magic_vbsp"]

    # 三图 assets 结构/内容核对：
    #   - 32 个相对路径在三图均存在；
    #   - materials/models 及 6 个 skybox VMT 共 31 个文件三图逐字节一致；
    #   - scripts/vscripts/urban_random.nut 是 Procedural 随机化脚本，允许三图内容不同
    #     （各图由自身种子生成），但仍要求三图都存在且非空。
    assets_consistent = {}
    script_rel = "scripts/vscripts/urban_random.nut"
    for rel, per_map in asset_rel_hash.items():
        hashes = set(per_map.values())
        maps = sorted(per_map.keys())
        assets_consistent[rel] = {
            "maps": maps,
            "present_all": len(maps) == 3,
            "identical": len(hashes) == 1,
            "sha256": sorted(hashes)[0] if len(hashes) == 1 else None,
        }
    shared_rels = [r for r in assets_consistent if r != script_rel]
    shared_all_identical = all(assets_consistent[r]["present_all"] and assets_consistent[r]["identical"] for r in shared_rels)
    script_ok = script_rel in assets_consistent and assets_consistent[script_rel]["present_all"]
    structure_ok = len(assets_consistent) == 32 and all(v["present_all"] for v in assets_consistent.values())
    assets_all_identical = shared_all_identical and script_ok and structure_ok
    ok_all = ok_all and assets_all_identical

    # 元数据内容校验
    mission_text = meta_texts.get("missions/city_r613.txt", "")
    addon_text = meta_texts.get("addoninfo.txt", "")
    # 【R614】VPK 内路径已统一小写，这里用 readme_install.txt 取内容
    readme_text = meta_texts.get("readme_install.txt", "")
    mission_ok = all(tok in mission_text for tok in ("cityr613", "city_c1", "city_c2", "city_c3"))
    # 章节顺序必须是 c1→c2→c3
    pos = [mission_text.find(x) for x in ("city_c1", "city_c2", "city_c3")]
    mission_order_ok = mission_ok and pos == sorted(pos) and -1 not in pos
    addon_ok = all(tok in addon_text for tok in ("R613", "city_r613"))
    readme_ok = all(tok in readme_text for tok in ("addons", "city_r613_campaign.vpk", "missions"))
    meta_ok = mission_order_ok and addon_ok and readme_ok
    ok_all = ok_all and meta_ok

    vpk_size, vpk_sha = sha256_file(vpk_path)
    result = {
        "vpk": str(vpk_path),
        "vpk_bytes": vpk_size,
        "vpk_sha256": vpk_sha,
        "entries_expected": len(expected_names),
        "entries_actual": len(actual_names),
        "entry_names": actual_names,
        "missing": missing,
        "extra": extra,
        "map_files": map_checks,
        "assets": asset_summary,
        "assets_file_count": len(asset_rel_hash),
        "assets_shared_identical": shared_all_identical,
        "urban_random_present_all_maps": script_ok,
        "urban_random_per_map_sha256": {m: asset_rel_hash.get(script_rel, {}).get(m) for m in ("c1", "c2", "c3")},
        "assets_all_identical": assets_all_identical,
        "metadata_checks": {
            "mission_ok": mission_ok,
            "mission_order_ok": mission_order_ok,
            "addon_ok": addon_ok,
            "readme_ok": readme_ok,
            "meta_ok": meta_ok,
        },
        "entry_results": entries,
        "all_match": bool(ok_all),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # 控制台摘要：只打印关键结论，详细逐条见 verify JSON
    print(f"VPK={vpk_path}")
    print(f"BYTES={vpk_size} SHA256={vpk_sha}")
    print(f"ENTRIES expected={len(expected_names)} actual={len(actual_names)} missing={len(missing)} extra={len(extra)}")
    print(f"ASSETS c1={asset_summary['c1']['files']} c2={asset_summary['c2']['files']} c3={asset_summary['c3']['files']} all_identical={assets_all_identical}")
    print(f"META mission_ok={mission_order_ok} addon_ok={addon_ok} readme_ok={readme_ok}")
    print(f"ALL_MATCH={ok_all}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())