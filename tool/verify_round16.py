# -*- coding: utf-8 -*-
"""第十六批终态校验：VMF/ENT、BSP/PVS/未变 lump、11 图总量、游戏副本、海岛 VPK、smoke。"""
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "_all_details_round16_backup_20261123"
PRE_TOTAL = 222410577
EXPECTED_TOTAL = 222558110
EXPECTED_PVS_TOTAL = 32439014
EXPECTED_VPK_BYTES = 51885317
EXPECTED_VPK_SHA256 = "5A005275B8D68C37421F3898FD7422A7F65F7E17B1BFFB10342025E28E2417FB"
BASELINE_TOTAL = 218439496

ITEMS = [
    {
        "map": "skyscraper_c1",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c1.vmf",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c1.bsp",
        "target": "c1_detail_phone_booth",
        "model": "models/props_equipment/phone_booth.mdl",
        "origin": (-2030.0, -2240.0, 597.623),
        "yaw": 0,
        "expected_size": 28889374,
    },
    {
        "map": "skyscraper_c2",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "target": "c2_detail_newspaper2",
        "model": "models/props_street/newspaper_dispensers.mdl",
        "origin": (1580.0, 2380.0, 378.318),
        "yaw": 90,
        "expected_size": 33612916,
    },
    {
        "map": "wheat_c1",
        "vmf": ROOT.parent / "maps" / "campaign" / "wheat_c1.vmf",
        "bsp": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
        "target": "wheat_detail_haystack",
        "model": "models/props/de_inferno/hay_bail_stack.mdl",
        "origin": (1700.0, 2510.0, 521.152),
        "yaw": 0,
        "expected_size": 15231703,
    },
    {
        "map": "wheat_c1",
        "vmf": ROOT.parent / "maps" / "campaign" / "wheat_c1.vmf",
        "bsp": ROOT / "maps" / "campaign" / "wheat_c1.bsp",
        "target": "wheat_detail_gas_pump",
        "model": "models/props_equipment/gas_pump.mdl",
        "origin": (1820.0, 2570.0, 519.755),
        "yaw": 180,
        "expected_size": 15231703,
    },
]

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
    return hashlib.sha1(data).hexdigest().upper()


def sha1_file(path: Path) -> str:
    return sha1_bytes(Path(path).read_bytes())


def lumps(d: bytes):
    return [struct.unpack_from("<iii4s", d, 12 + i * 16) for i in range(64)]


def parse_kv(block: str):
    return dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', block))


def find_block(text: str, target: str):
    m = re.search(r'\{[^{}]*"targetname" "' + re.escape(target) + r'"[^{}]*\}', text, re.S)
    return m.group(0) if m else None


def origin_close(value: str, expected) -> bool:
    try:
        nums = [float(x) for x in value.split()]
    except Exception:
        return False
    return len(nums) == 3 and all(abs(a - b) <= 0.05 for a, b in zip(nums, expected))


report = {
    "generated_at": "2026-11-23T05:15:00+08:00",
    "scope": "第十六批 城市广场服务件 + 麦田草垛/油泵：c1 电话亭、c2 报刊箱、wheat 草垛+油泵",
    "maps": [],
    "flags": {},
}

for item in ITEMS:
    vmf_text = Path(item["vmf"]).read_text(encoding="utf-8", errors="replace")
    vmf_block = find_block(vmf_text, item["target"])
    vmf_kv = parse_kv(vmf_block) if vmf_block else {}
    vmf_ok = bool(
        vmf_block
        and vmf_kv.get("model") == item["model"]
        and vmf_kv.get("classname") == "prop_dynamic_override"
        and vmf_kv.get("solid") == "0"
        and origin_close(vmf_kv.get("origin", ""), item["origin"])
        and vmf_kv.get("angles", "").split()[1:2] == [f"{item['yaw']:g}"]
    )

    after = Path(item["bsp"]).read_bytes()
    before = (BACKUP / f"{item['map']}.bsp.before-round16.bsp").read_bytes()
    la, lb = lumps(after), lumps(before)
    off_a, len_a, _, _ = la[0]
    ent_text = after[off_a:off_a + len_a].decode("latin-1").rstrip("\x00")
    ent_block = find_block(ent_text, item["target"])
    ent_kv = parse_kv(ent_block) if ent_block else {}
    ent_ok = bool(
        ent_block
        and ent_kv.get("model") == item["model"]
        and ent_kv.get("classname") == "prop_dynamic_override"
        and ent_kv.get("solid") == "0"
        and origin_close(ent_kv.get("origin", ""), item["origin"])
        and ent_kv.get("angles", "").split()[1:2] == [f"{item['yaw']:g}"]
    )

    pvs_same = False
    pvs_after = None
    if len(la[4]) >= 2 and len(lb[4]) >= 2:
        opa, lpa, _, _ = la[4]
        opb, lpb, _, _ = lb[4]
        pvs_after = sha1_bytes(after[opa:opa + lpa])
        pvs_same = lpa == lpb and pvs_after == sha1_bytes(before[opb:opb + lpb])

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

    report["maps"].append({
        "map": item["map"],
        "vmf": str(item["vmf"]),
        "bsp": str(item["bsp"]),
        "target": item["target"],
        "model": item["model"],
        "origin": item["origin"],
        "yaw": item["yaw"],
        "vmf_block_ok": vmf_ok,
        "bsp_ent_block_ok": ent_ok,
        "bsp_bytes": len(after),
        "bsp_expected": item["expected_size"],
        "size_ok": len(after) == item["expected_size"],
        "ent_bytes": len_a,
        "pvs_sha1": pvs_after,
        "pvs_same": pvs_same,
        "unchanged_lumps": kept,
        "changed_lumps": changed,
        "changed_lumps_only_entities": changed == [],
        "bsp_sha1": sha1_bytes(after),
    })

map_totals = []
for name, path in ALL_MAPS:
    d = Path(path).read_bytes()
    l = lumps(d)
    off, ln, _, _ = l[4]
    map_totals.append({
        "map": name,
        "bsp_bytes": len(d),
        "pvs_bytes": ln,
        "pvs_sha1": sha1_bytes(d[off:off + ln]),
    })
total_bsp = sum(x["bsp_bytes"] for x in map_totals)
total_pvs = sum(x["pvs_bytes"] for x in map_totals)
report["map_totals"] = map_totals
report["total_bsp_bytes"] = total_bsp
report["total_pvs_bytes"] = total_pvs
report["total_delta"] = total_bsp - PRE_TOTAL
report["total_delta_percent"] = round((total_bsp - PRE_TOTAL) / PRE_TOTAL * 100, 4)
report["cumulative_delta_bytes"] = total_bsp - BASELINE_TOTAL
report["cumulative_delta_percent"] = round((total_bsp - BASELINE_TOTAL) / BASELINE_TOTAL * 100, 4)

game_rows = []
for name, path in ALL_MAPS:
    gp = GAME / "maps" / f"{name}.bsp"
    same = gp.exists() and sha1_file(gp) == sha1_file(path)
    game_rows.append({"map": name, "exists": gp.exists(), "same": same,
                      "bytes": gp.stat().st_size if gp.exists() else None})
report["game_copies"] = game_rows

pack_rows = []
for name in ("island_c1", "island_c2", "island_c3"):
    pp = ROOT / "maps" / "_pack_island" / "maps" / f"{name}.bsp"
    wp = ROOT / "maps" / "campaign" / f"{name}.bsp"
    same = pp.exists() and sha1_file(pp) == sha1_file(wp)
    pack_rows.append({"map": name, "exists": pp.exists(), "same": same})
report["pack_copies"] = pack_rows

vpk_ws = ROOT / "maps" / "island_campaign.vpk"
vpk_addon = GAME / "addons" / "island_campaign.vpk"
vpk_pack = ROOT / "maps" / "_pack_island" / "..vpk"
vpk_rows = []
for label, p in (("workspace", vpk_ws), ("addon", vpk_addon), ("pack", vpk_pack)):
    vpk_rows.append({
        "label": label,
        "path": str(p),
        "exists": Path(p).exists(),
        "bytes": Path(p).stat().st_size if Path(p).exists() else None,
        "sha256": hashlib.sha256(Path(p).read_bytes()).hexdigest().upper() if Path(p).exists() else None,
    })

inner = {}
try:
    from srctools.filesys import get_filesystem
    fs = get_filesystem(str(vpk_ws))
    for name in ("island_c1", "island_c2", "island_c3"):
        with fs[f"maps/{name}.bsp"].open_bin() as f:
            data = f.read()
        inner[f"maps/{name}.bsp"] = {
            "bytes": len(data),
            "sha1": sha1_bytes(data),
            "same_as_workspace": sha1_bytes(data) == sha1_file(ROOT / "maps" / "campaign" / f"{name}.bsp"),
        }
except Exception as exc:
    inner["error"] = repr(exc)

report["island_vpk"] = {"copies": vpk_rows, "inner": inner}

smoke_log = ROOT / "reports" / "walk_run" / "smoke_round16_20261123.log"
smoke_text = smoke_log.read_text(encoding="utf-8", errors="replace") if smoke_log.exists() else ""
smoke_lines = [ln for ln in smoke_text.splitlines() if "|" in ln]
smoke_pass = sum(1 for ln in smoke_lines if "PASS" in ln)

report["smoke"] = {
    "log": str(smoke_log),
    "lines": smoke_lines,
    "pass": smoke_pass,
    "total": len(smoke_lines),
}

report["flags"] = {
    "all_vmf_blocks_ok": all(x["vmf_block_ok"] for x in report["maps"]),
    "all_bsp_ent_blocks_ok": all(x["bsp_ent_block_ok"] for x in report["maps"]),
    "all_sizes_match": all(x["size_ok"] for x in report["maps"]),
    "all_pvs_same": all(x["pvs_same"] for x in report["maps"]),
    "all_changed_lumps_only_entities": all(x["changed_lumps_only_entities"] for x in report["maps"]),
    "all_game_copies_same": all(x["same"] for x in game_rows),
    "all_pack_copies_same": all(x["same"] for x in pack_rows),
    "all_vpk_copies_same": len({r["sha256"] for r in vpk_rows if r["exists"]}) == 1 and all(r["exists"] for r in vpk_rows),
    "vpk_bytes_match_expected": all(r["bytes"] == EXPECTED_VPK_BYTES for r in vpk_rows),
    "vpk_sha256_match_expected": all(r["sha256"] == EXPECTED_VPK_SHA256 for r in vpk_rows),
    "all_vpk_inner_same": bool(inner) and "error" not in inner and all(v["same_as_workspace"] for v in inner.values()),
    "smoke_3_of_3": smoke_pass == 3 and len(smoke_lines) == 3,
    "total_bsp_matches_expected": total_bsp == EXPECTED_TOTAL,
    "total_pvs_matches_expected": total_pvs == EXPECTED_PVS_TOTAL,
}

out = ROOT / "reports" / "all_maps_detail_round16_verify_20261123.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("TOTAL", total_bsp, "DELTA", total_bsp - PRE_TOTAL, f"({report['total_delta_percent']}%)", "PVS", total_pvs)
for r in report["maps"]:
    print(r["map"], r["target"], "vmf", r["vmf_block_ok"], "ent", r["bsp_ent_block_ok"],
          "size", r["size_ok"], "pvs", r["pvs_same"], "changed", r["changed_lumps"])
print("VPK", {r["label"]: (r["bytes"], r["sha256"]) for r in vpk_rows})
print("INNER", inner)
print("SMOKE", report["smoke"])
print("FLAGS", report["flags"])
print(out)
