# R177 收口审计：碰撞负结果 + 回滚 R175 视觉基线
import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "metro_c1.vmf"
GAME_BSP = GAME / "maps" / "metro_c1.bsp"
CONSOLE = ROOT / "reports" / "r175_console_final.log"
SHOT = ROOT / "reports" / "r177_metro_c1_bin_baseline_full.png"
OUT = ROOT / "reports" / "r177_metro_c1_final_audit.json"

BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()

bsp = BSP(BSP_PATH)
ents = len(list(bsp.ents.entities))
props = len(bsp.props)
console_text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
allmaps = json.loads((ROOT / "reports" / "R177_allmaps_audit.json").read_text(encoding="utf-8"))

checks = {
    "baseline_bsp_hash": sha(BSP_PATH) == "932F32470C6EC5B4D06A5773E1FA7E54BEBCA7D49899659E9FCB0DA40389F2A6",
    "baseline_vmf_hash": sha(VMF_PATH) == "C9F19853852F23A37E173FC5464F3D9E7DB3995CF7BF5ED5957F91741EA07DE5",
    "game_bsp_hash_match": sha(GAME_BSP) == sha(BSP_PATH),
    "entity_count_479": ents == 479,
    "static_props_159": props == 159,
    "pvs_2368898": len(bsp.lumps[BSP_LUMPS.VISIBILITY].data) == 2368898,
    "allmaps_60_of_60": allmaps.get("passed") == 60 and allmaps.get("total") == 60,
    "console_no_bad": not any(p in console_text for p in BAD),
    "screenshot_exists": SHOT.is_file() and SHOT.stat().st_size > 100_000,
}
checks["visual_pass"] = all(checks.values())
# 碰撞走位在 4 种实体配置下都失败，不能算 all_pass。
checks["collision_verified"] = False
checks["all_pass"] = False

report = {
    "round": "R177",
    "map": "metro_c1",
    "result": "negative_collision_rollback",
    "checks": checks,
    "bsp_bytes": BSP_PATH.stat().st_size,
    "bsp_sha256": sha(BSP_PATH),
    "vmf_bytes": VMF_PATH.stat().st_size,
    "vmf_sha256": sha(VMF_PATH),
    "entities": ents,
    "static_props": props,
    "console_bytes": len(console_text.encode("utf-8")),
    "console_note": "R175 同 BSP 哈希的 console；R177 末次启动连续返回 0x80000003，未取得新 console",
    "screenshot": str(SHOT),
    "screenshot_note": "R175 同 BSP 哈希实拍，pitch 18.76 整桶贴地",
    "allmaps": {"passed": allmaps.get("passed"), "total": allmaps.get("total")},
    "collision_experiments": [
        {"class": "prop_dynamic_override", "solid": 6, "spawnflags": None, "blocked": False},
        {"class": "prop_physics", "solid": 6, "spawnflags": 1, "blocked": False},
        {"class": "prop_physics", "solid": 6, "spawnflags": 0, "blocked": False},
        {"class": "prop_physics_multiplayer", "solid": 6, "spawnflags": 0, "blocked": False},
        {"class": "prop_dynamic", "solid": 6, "spawnflags": 0, "blocked": False},
    ],
    "conclusion": "实体级 solid 6 在该地图出生点垃圾桶上不产生玩家阻挡，已回滚到 R175 视觉基线",
}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(checks, ensure_ascii=False, indent=2))
print(OUT)
