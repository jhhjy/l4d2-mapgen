# -*- coding: utf-8 -*-
"""R124 最终审计：15 图静态巡检 + wheat_c2 战役包同步 + 三张麦田进图。"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r124_wheat_c2_vpk_backup_20261128-154645"


def sha(path: Path) -> str:
    """完整 SHA-256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def console_stats(path: Path, map_name: str) -> dict:
    """统计进图日志。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    return {
        "host_new_game": len(re.findall(re.escape(f"Host_NewGame on map {map_name}"), text)),
        "missing_dictionary": len(re.findall(re.escape("missing stringtable dictionary"), text)),
        "not_final": len(re.findall(re.escape("This map is not final"), text)),
        "cmodel_null": len(re.findall(re.escape("CModelLoader::FindModel"), text)),
        "classname_missing": len(re.findall(re.escape("classname missing from entity"), text)),
        "error": len(re.findall(re.escape("ERROR"), text)),
        "leak": len(re.findall(re.escape("Leak"), text)),
    }


def main() -> int:
    checks = []

    def add(name, ok, value):
        """追加一条。"""
        checks.append({"check": name, "pass": bool(ok), "value": value})

    static = json.loads((REPORTS / "r124_static_audit.json").read_text(encoding="utf-8"))
    fix = json.loads((REPORTS / "r124_wheat_c2_vpk_audit.json").read_text(encoding="utf-8"))
    s = static["summary"]
    add("15 图静态审计全通过", s["all_pass"] is True, s)
    add("15 图 DCT 无缺失", s["dct_missing"] == [], s["dct_missing"])
    add("15 图无实体 classname 缺失", s["entity_bad"] == [], s["entity_bad"])
    add("15 图源/游戏无哈希差", s["hash_mismatch"] == [], s["hash_mismatch"])
    add("15 图均有 DCT", sum(1 for m in static["maps"] if m["dct"].get("has_dct")) == 15, 15)

    # VPK 修复结果
    p = fix["pack"]
    add("VPK 条目仍 201", p["entries"] == 201, p["entries"])
    add("VPK 只改 wheat_c2", p["changed_entries"] == ["maps/wheat_c2.bsp"], p["changed_entries"])
    add("VPK 包大小 111,160,533", p["new_bytes"] == 111160533, p["new_bytes"])
    add("VPK 新哈希", p["new_sha256"] == "0C2BF5E0326D170667876688317ECC6BC596FBEC4637868779D03568AE8E26A4", p["new_sha256"])
    add("VPK 源/游戏同哈希", p["new_sha256"] == p["game_sha256"], [p["new_sha256"], p["game_sha256"]])
    add("c2 包内新哈希", p["new_c2_entry_sha16"] == "D7905751B2EE93DB", p["new_c2_entry_sha16"])
    add("c2 项目/游戏 loose 同哈希", fix["bsp"]["sha256"] == fix["game_loose_bsp"]["sha256"], fix["bsp"]["sha256"])
    add("c2 BSP 大小 15,201,052", fix["bsp"]["bytes"] == 15201052, fix["bsp"]["bytes"])
    add("备份包存在", (BACKUP / "wheat_campaign.vpk").exists(), str(BACKUP / "wheat_campaign.vpk"))
    add("游戏备份包存在", (BACKUP / "wheat_campaign_game_before.vpk").exists(), str(BACKUP / "wheat_campaign_game_before.vpk"))

    # 静态盘点里 c2 的 DCT
    c2 = next(m for m in static["maps"] if m["map"] == "wheat_c2")
    add("wheat_c2 DCT stored", c2["dct"].get("dct_compress_type") == 0, c2["dct"].get("dct_compress_type"))
    add("wheat_c2 DCT 1,490,344 B", c2["dct"].get("dct_bytes") == 1490344, c2["dct"].get("dct_bytes"))
    add("wheat_c2 DCT 哈希", c2["dct"].get("dct_sha256") == "0B54A1961BE2C3DBC002E8EB41A1B2AF9F9C6751BC7CAB377AF60E69482F5CBB", c2["dct"].get("dct_sha256"))

    # 三张麦田进图
    for m in ("wheat_c1", "wheat_c2", "wheat_c3"):
        c = console_stats(REPORTS / f"r124_{m}_after_console.log", m)
        add(f"{m} 进图", c["host_new_game"] == 1, c)
        add(f"{m} missing=0", c["missing_dictionary"] == 0, c["missing_dictionary"])
        add(f"{m} not_final=0", c["not_final"] == 0, c["not_final"])
        add(f"{m} 无模型/实体错误", c["cmodel_null"] == 0 and c["classname_missing"] == 0, c)
        add(f"{m} 无 ERROR/Leak", c["error"] == 0 and c["leak"] == 0, c)

    # 临时文件
    stage = ROOT / "maps" / "_r124_stage_wheat_c2"
    stagevpk = ROOT / "maps" / "_r124_stage_wheat_c2.vpk"
    add("无 staging 目录", not stage.exists(), str(stage))
    add("无 staging VPK", not stagevpk.exists(), str(stagevpk))
    leftovers = list((ROOT / "maps" / "campaign").glob("_r124_*.bsp"))
    add("无 _r124 临时 BSP", len(leftovers) == 0, [x.name for x in leftovers])

    audit = {
        "round": "R124",
        "type": "15_map_static_inspection_plus_wheat_c2_vpk_sync",
        "summary": {
            "checks": len(checks),
            "passed": sum(1 for x in checks if x["pass"]),
            "all_pass": all(x["pass"] for x in checks),
            "static_checks": s["checks"],
            "static_passed": s["passed"],
            "maps": 15,
            "dct_missing": s["dct_missing"],
        },
        "static_audit": str(REPORTS / "r124_static_audit.json"),
        "vpk_audit": str(REPORTS / "r124_wheat_c2_vpk_audit.json"),
        "backup": str(BACKUP),
        "change": "replace only maps/wheat_c2.bsp in wheat_campaign.vpk with current DCT BSP",
        "checks": checks,
    }
    (REPORTS / "r124_final_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit["summary"], ensure_ascii=False, indent=2))
    for x in checks:
        if not x["pass"]:
            print("FAIL", x["check"], x["value"])
    return 0 if audit["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
