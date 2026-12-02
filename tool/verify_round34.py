# -*- coding: utf-8 -*-
"""第三十四批终态校验：VMF/ENT、BSP/PVS/未变 lump、11 图总量、游戏副本、海岛 VPK、smoke、终版截图。

只读校验，不修改任何 BSP；输出 all_maps_detail_round34_verify_20261123.json。
本批只改 ENTITIES lump，不跑 vbsp/vvis/vrad，PVS、几何、nav、碰撞都不应变化。
四件：m3 行李箱、c1 绿植、i1 丙烷气罐、wheat 汽油桶；m3 经三次落点迭代后定稿。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from srctools.filesys import get_filesystem

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "_all_details_round34_backup_20261123"
PLAN = ROOT / "reports" / "all_maps_detail_plan_round34_20261123.json"
INSTALL = ROOT / "reports" / "all_maps_detail_round34_install_20261123.json"
POINTS = ROOT / "reports" / "all_maps_detail_round34_points_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_round34_verify_20261123.json"
SMOKE_LOG = ROOT / "reports" / "walk_run" / "smoke_round34_final_20261123.log"

PRE_TOTAL = 226930822          # 第三十三批 11 图合计
EXPECTED_TOTAL = 227139009     # 第三十四批终态 11 图合计
EXPECTED_PVS_TOTAL = 32439014  # 多批未改动 PVS 的总量
BASELINE_TOTAL = 218439496     # 最初 11 图合计
EXPECTED_BATCH_DELTA = 208187  # 四件实际增量
EXPECTED_VPK_BYTES = 52176381
EXPECTED_VPK_SHA256 = "B663F1DD540D4BF2A12F984158F1BACD8FB7DE65FE04EAF7BCB3FA4363765DBF"

# 终版验收图：左环境右细节；i1 细节采用低机位补拍 propane3_a。
SHOTS = [
    "reports/walk_run/round34_m3_suitcase4_a.png",
    "reports/walk_run/round34_m3_suitcase4_b.png",
    "reports/walk_run/round34_c1_planter3_a.png",
    "reports/walk_run/round34_c1_planter3_b.png",
    "reports/walk_run/round34_i1_propane2_a.png",
    "reports/walk_run/round34_i1_propane3_a.png",
    "reports/walk_run/round34_wheat_gascan_a.png",
    "reports/walk_run/round34_wheat_gascan_b.png",
]
CONTACT = ROOT / "reports" / "walk_run" / "round34_contact_sheet.png"

ALL_MAPS = [
    ("skyscraper_c1", ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"),
    ("skyscraper_c2", ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"),
    ("skyscraper_c3", ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"),
    ("metro_c1", ROOT / "maps" / "campaign" / "metro_c1.bsp"),
    ("metro_c2", ROOT / "maps" / "campaign" / "metro_c2.bsp"),
    ("metro_c3", ROOT / "maps" / "campaign" / "metro_c3.bsp"),
    ("maze_alone", ROOT / "maps" / "maze_alone.bsp"),
    ("island_c1", ROOT / "maps" / "campaign" / "island_c1.bsp"),
    ("island_c2", ROOT / "maps" / "campaign" / "island_c2.bsp"),
    ("island_c3", ROOT / "maps" / "campaign" / "island_c3.bsp"),
    ("wheat_c1", ROOT / "maps" / "campaign" / "wheat_c1.bsp"),
]


def sha1_bytes(data: bytes) -> str:
    """返回大写 SHA1。"""
    return hashlib.sha1(data).hexdigest().upper()


def sha1_file(path: Path) -> str:
    """按文件内容计算 SHA1。"""
    return sha1_bytes(Path(path).read_bytes())


def sha256_file(path: Path) -> str:
    """按文件内容计算 SHA256。"""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def lumps(data: bytes):
    """读取 BSP 的 64 个 lump 头。"""
    return [struct.unpack_from("<iii4s", data, 12 + i * 16) for i in range(64)]


def parse_kv(block: str):
    """解析 VMF/ENT 的 key-value。"""
    return dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', block))


def find_block(text: str, target: str):
    """按 targetname 查找扁平实体块。"""
    pattern = r'\{[^{}]*"targetname" "' + re.escape(target) + r'"[^{}]*\}'
    m = re.search(pattern, text, re.S)
    return m.group(0) if m else None


def count_target(text: str, target: str) -> int:
    """统计 targetname 出现次数，防止重复实体。"""
    return text.count(f'"targetname" "{target}"')


def origin_close(value: str, expected) -> bool:
    """比较 origin，容忍 0.05 单位误差。"""
    try:
        nums = [float(x) for x in value.split()]
    except Exception:
        return False
    return len(nums) == 3 and all(abs(a - b) <= 0.05 for a, b in zip(nums, expected))


def yaw_close(value: str, expected: float) -> bool:
    """比较 angles 的 yaw 分量。"""
    try:
        nums = [float(x) for x in value.split()]
    except Exception:
        return False
    return len(nums) >= 2 and abs((nums[1] - expected + 180) % 360 - 180) <= 0.1


def changed_lumps(before: bytes, after: bytes):
    """返回除 ENTITIES(lump 0) 外发生变化的 lump 索引，以及保持一致的 lump 数。"""
    lb, la = lumps(before), lumps(after)
    changed = []
    kept = 0
    for idx in range(1, 64):
        ob, lob, _, _ = lb[idx]
        oa, loa, _, _ = la[idx]
        if lob == 0 and loa == 0:
            continue
        if lob == loa and sha1_bytes(before[ob:ob + lob]) == sha1_bytes(after[oa:oa + loa]):
            kept += 1
        else:
            changed.append(idx)
    return kept, changed


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    install_rows = {r["map"]: r for r in json.loads(INSTALL.read_text(encoding="utf-8"))}
    points = json.loads(POINTS.read_text(encoding="utf-8"))
    report = {
        "generated_at": "2026-11-23T22:20:00+08:00",
        "scope": "第三十四批 站台保洁角失物、广场绿植、营地烧烤气罐、农场汽油桶",
        "maps": [],
        "flags": {},
    }

    for map_name, cfg in plan["maps"].items():
        for item in cfg["add"]:
            vmf_path = Path(cfg["vmf"])
            bsp_path = Path(cfg["bsp"])
            vmf_text = vmf_path.read_text(encoding="utf-8", errors="replace")
            before = (BACKUP / f"{map_name}.bsp.before-round34.bsp").read_bytes()
            after = bsp_path.read_bytes()
            la, lb = lumps(after), lumps(before)
            ent_off, ent_len, _, _ = la[0]
            ent_text = after[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")

            vmf_block = find_block(vmf_text, item["target"])
            ent_block = find_block(ent_text, item["target"])
            vmf_kv = parse_kv(vmf_block) if vmf_block else {}
            ent_kv = parse_kv(ent_block) if ent_block else {}

            # VMF 侧逐字段核对，确保可复现安装记录。
            vmf_ok = bool(
                vmf_block
                and count_target(vmf_text, item["target"]) == 1
                and vmf_kv.get("model") == item["model"]
                and vmf_kv.get("classname") == "prop_dynamic_override"
                and vmf_kv.get("solid") == "0"
                and vmf_kv.get("modelscale") == "1.0"
                and vmf_kv.get("fadedist") == "2000"
                and origin_close(vmf_kv.get("origin", ""), (item["x"], item["y"], item["z"]))
                and yaw_close(vmf_kv.get("angles", ""), item["yaw"])
            )
            # BSP 内 ENTITIES 侧做同样核对，防止只改 VMF 未写入 BSP。
            ent_ok = bool(
                ent_block
                and count_target(ent_text, item["target"]) == 1
                and ent_kv.get("model") == item["model"]
                and ent_kv.get("classname") == "prop_dynamic_override"
                and ent_kv.get("solid") == "0"
                and ent_kv.get("modelscale") == "1.0"
                and ent_kv.get("fadedist") == "2000"
                and origin_close(ent_kv.get("origin", ""), (item["x"], item["y"], item["z"]))
                and yaw_close(ent_kv.get("angles", ""), item["yaw"])
            )

            pvs_after = None
            pvs_same = False
            ent_len_before = lb[0][1]
            if len(la[4]) >= 2 and len(lb[4]) >= 2:
                opa, lpa, _, _ = la[4]
                opb, lpb, _, _ = lb[4]
                pvs_after = sha1_bytes(after[opa:opa + lpa])
                pvs_same = lpa == lpb and pvs_after == sha1_bytes(before[opb:opb + lpb])

            kept, changed = changed_lumps(before, after)

            # 安装记录必须与当前 BSP、备份 BSP 完全对得上，避免记录漂移。
            rec = install_rows.get(map_name) or {}
            rec_ok = bool(
                rec
                and rec.get("added") == [item["target"]]
                and rec.get("bsp_before") == len(before)
                and rec.get("bsp_after") == len(after)
                and rec.get("ent_before") == ent_len_before
                and rec.get("ent_after") == ent_len
                and rec.get("bsp_sha1_before") == sha1_bytes(before)
                and rec.get("bsp_sha1_after") == sha1_bytes(after)
                and rec.get("pvs_sha1_before") == sha1_bytes(before[lb[4][0]:lb[4][0] + lb[4][1]])
                and rec.get("pvs_sha1_after") == pvs_after
                and rec.get("pvs_same") is True
                and (rec.get("meta") or {}).get("entity_lump_len") == ent_len
                and (rec.get("meta") or {}).get("entity_lump_offset") == ent_off
            )

            report["maps"].append({
                "map": map_name,
                "target": item["target"],
                "model": item["model"],
                "origin": [item["x"], item["y"], item["z"]],
                "yaw": item["yaw"],
                "vmf_block_count": count_target(vmf_text, item["target"]),
                "ent_block_count": count_target(ent_text, item["target"]),
                "vmf_block_ok": vmf_ok,
                "bsp_ent_block_ok": ent_ok,
                "install_record_ok": rec_ok,
                "bsp_bytes": len(after),
                "ent_before": ent_len_before,
                "ent_after": ent_len,
                "ent_delta": ent_len - ent_len_before,
                "bsp_delta": len(after) - len(before),
                "pvs_sha1": pvs_after,
                "pvs_same": pvs_same,
                "unchanged_lumps": kept,
                "changed_lumps": changed,
                "changed_lumps_only_entities": changed == [],
                "bsp_sha1": sha1_bytes(after),
            })

    # 汇总 11 图 BSP 与 PVS，给报告总表提供唯一数据源。
    map_totals = []
    for name, path in ALL_MAPS:
        data = path.read_bytes()
        l = lumps(data)
        off, ln, _, _ = l[4]
        map_totals.append({
            "map": name,
            "bsp_bytes": len(data),
            "pvs_bytes": ln,
            "pvs_sha1": sha1_bytes(data[off:off + ln]),
        })
    total_bsp = sum(x["bsp_bytes"] for x in map_totals)
    total_pvs = sum(x["pvs_bytes"] for x in map_totals)
    report["map_totals"] = map_totals
    report["total_bsp_bytes"] = total_bsp
    report["total_pvs_bytes"] = total_pvs
    report["batch_delta"] = total_bsp - PRE_TOTAL
    report["batch_delta_percent"] = round((total_bsp - PRE_TOTAL) / PRE_TOTAL * 100, 4)
    report["cumulative_delta_bytes"] = total_bsp - BASELINE_TOTAL
    report["cumulative_delta_percent"] = round((total_bsp - BASELINE_TOTAL) / BASELINE_TOTAL * 100, 4)
    report["expected_batch_delta"] = EXPECTED_BATCH_DELTA

    # 四张 loose 图都要与游戏 maps 逐字节一致；i1 走 VPK，不要求 loose 与工作区一致。
    game_rows = []
    for map_name, _path in ALL_MAPS:
        if map_name not in plan["maps"] or map_name == "island_c1":
            continue
        gp = GAME / "maps" / f"{map_name}.bsp"
        same = gp.exists() and sha1_file(gp) == sha1_file(Path(plan["maps"][map_name]["bsp"]))
        game_rows.append({
            "map": map_name,
            "exists": gp.exists(),
            "same": same,
            "bytes": gp.stat().st_size if gp.exists() else None,
            "sha1": sha1_file(gp) if gp.exists() else None,
        })
    report["game_copies"] = game_rows

    # 本批改动 i1，核对 pack 内三张 BSP、三份 VPK 与包内三张 BSP，防止旧图抢先加载。
    pack_rows = []
    for name in ("island_c1", "island_c2", "island_c3"):
        pp = ROOT / "maps" / "_pack_island" / "maps" / f"{name}.bsp"
        wp = ROOT / "maps" / "campaign" / f"{name}.bsp"
        same = pp.exists() and sha1_file(pp) == sha1_file(wp)
        pack_rows.append({"map": name, "exists": pp.exists(), "same": same})
    report["pack_copies"] = pack_rows

    vpk_rows = []
    for label, p in (
        ("workspace", ROOT / "maps" / "island_campaign.vpk"),
        ("addon", GAME / "addons" / "island_campaign.vpk"),
        ("pack", ROOT / "maps" / "_pack_island" / "..vpk"),
    ):
        p = Path(p)
        vpk_rows.append({
            "label": label,
            "path": str(p),
            "exists": p.exists(),
            "bytes": p.stat().st_size if p.exists() else None,
            "sha256": sha256_file(p) if p.exists() else None,
        })
    report["island_vpk"] = {"copies": vpk_rows}

    # 除文件外再读 VPK 内三张 BSP，确认包内不是旧图。
    fs = get_filesystem(str(ROOT / "maps" / "island_campaign.vpk"))
    inner_rows = []
    for name in ("island_c1", "island_c2", "island_c3"):
        data = fs[f"maps/{name}.bsp"].open_bin().read()
        work = (ROOT / "maps" / "campaign" / f"{name}.bsp").read_bytes()
        inner_rows.append({
            "name": name,
            "bytes": len(data),
            "sha1": sha1_bytes(data),
            "same_as_workspace": data == work,
        })
    report["island_vpk"]["inner"] = inner_rows

    smoke_text = SMOKE_LOG.read_text(encoding="utf-8", errors="replace") if SMOKE_LOG.exists() else ""
    smoke_lines = [ln for ln in smoke_text.splitlines() if "|" in ln]
    smoke_pass = sum(1 for ln in smoke_lines if "PASS" in ln)
    report["smoke"] = {
        "log": str(SMOKE_LOG),
        "lines": smoke_lines,
        "pass": smoke_pass,
        "total": len(smoke_lines),
    }

    # 落点终检直接引用 check_round34_points.py 的输出，避免两套口径。
    report["points"] = {
        "path": str(POINTS.relative_to(ROOT)),
        "all_ok": bool(points.get("all_ok")),
        "checks": points.get("checks", []),
    }

    # 终版截图与接触表存在性也进 flags，避免报告引用不存在的成片。
    report["screenshots"] = {
        "finals": [{"path": p, "exists": (ROOT / p).exists()} for p in SHOTS],
        "contact_sheet": {"path": str(CONTACT.relative_to(ROOT)), "exists": CONTACT.exists()},
    }

    report["flags"] = {
        "all_vmf_blocks_unique_and_ok": all(x["vmf_block_ok"] for x in report["maps"]),
        "all_bsp_ent_blocks_unique_and_ok": all(x["bsp_ent_block_ok"] for x in report["maps"]),
        "all_install_records_ok": all(x["install_record_ok"] for x in report["maps"]),
        "all_pvs_same": all(x["pvs_same"] for x in report["maps"]),
        "all_changed_lumps_only_entities": all(x["changed_lumps_only_entities"] for x in report["maps"]),
        "all_game_copies_same": all(x["same"] for x in game_rows),
        "all_pack_copies_same": all(x["same"] for x in pack_rows),
        "all_vpk_copies_same": len({r["sha256"] for r in vpk_rows if r["exists"]}) == 1 and all(r["exists"] for r in vpk_rows),
        "all_vpk_inner_same_as_workspace": all(x["same_as_workspace"] for x in inner_rows),
        "vpk_bytes_match_expected": all(r["bytes"] == EXPECTED_VPK_BYTES for r in vpk_rows),
        "vpk_sha256_match_expected": all(r["sha256"] == EXPECTED_VPK_SHA256 for r in vpk_rows),
        "smoke_4_of_4": smoke_pass == 4 and len(smoke_lines) == 4,
        "total_bsp_matches_expected": total_bsp == EXPECTED_TOTAL,
        "total_pvs_matches_expected": total_pvs == EXPECTED_PVS_TOTAL,
        "batch_delta_matches_expected": total_bsp - PRE_TOTAL == EXPECTED_BATCH_DELTA,
        "points_all_ok": bool(points.get("all_ok")),
        "final_screenshots_present": all(x["exists"] for x in report["screenshots"]["finals"]),
        "contact_sheet_present": CONTACT.exists(),
    }

    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        "TOTAL", total_bsp,
        "DELTA", total_bsp - PRE_TOTAL,
        f"({report['batch_delta_percent']}%)",
        "PVS", total_pvs,
    )
    for r in report["maps"]:
        print(
            r["map"], r["target"], "vmf", r["vmf_block_ok"], "ent", r["bsp_ent_block_ok"],
            "rec", r["install_record_ok"], "pvs", r["pvs_same"], "changed", r["changed_lumps"],
            "ent_delta", r["ent_delta"], "bsp_delta", r["bsp_delta"],
        )
    print("VPK", {r["label"]: (r["bytes"], r["sha256"]) for r in vpk_rows})
    print("SMOKE", report["smoke"]["pass"], "/", report["smoke"]["total"])
    print("FLAGS", report["flags"])
    print(OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
