# -*- coding: utf-8 -*-
"""R166 终版审计：围栏、BSP、VMF、VPK、游戏同步与高度。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSPP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMFP = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
VPKP = ROOT / "maps" / "wheat_campaign.vpk"
OUT = ROOT / "reports" / "r166_wheat_c2_final_audit.json"
ROAD = ROOT / "reports" / "r166_wheat_road_samples.json"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """执行结构审计；实拍单独标记。"""
    bsp = BSP(str(BSPP))
    ents = bsp.ents.entities
    fence = [e for e in ents if e.get("targetname") == "r166_wheat_c2_fence"]
    if len(fence) != 1:
        raise SystemExit(f"围栏实体数量异常: {len(fence)}")
    f = fence[0]
    origin = [float(x) for x in f["origin"].split()]
    samples = json.loads(ROAD.read_text(encoding="utf-8"))
    nearest = min(samples, key=lambda r: (r["x"] - origin[0]) ** 2 + (r["y"] - origin[1]) ** 2)
    hull_min = (-8.250, -64.250, -0.250)
    hull_max = (0.000, 64.250, 112.277)
    bottom = origin[2] + hull_min[2]
    vpk = VPK(str(VPKP))
    names = sorted(vpk.filenames())
    pack_digest = digest(vpk["maps/wheat_c2.bsp"].read())
    game_pack = GAME / "addons" / "wheat_campaign.vpk"
    game_bsp = GAME / "maps" / "wheat_c2.bsp"
    checks = {
        "bsp_exists": BSPP.exists(),
        "vmf_exists": VMFP.exists(),
        "vpk_exists": VPKP.exists(),
        "one_fence": len(fence) == 1,
        "fence_on_ground": abs(bottom - nearest["floor_z"]) <= 0.5,
        "entity_count_1031": len(ents) == 1031,
        "props_1680": len(bsp.props) == 1680,
        "vpk_202_entries": len(names) == 202,
        "vpk_contains_same_bsp": pack_digest == sha(BSPP),
        "game_pack_same": game_pack.exists() and sha(game_pack) == sha(VPKP),
        "game_bsp_same": game_bsp.exists() and sha(game_bsp) == sha(BSPP),
    }
    result = {
        "round": "R166",
        "map": "wheat_c2",
        "change": "新增并校正东北向土路西缘木围栏 r166_wheat_c2_fence",
        "placement_evidence": "reports/r166_wheat_c2_walk2.png：玩家 pos 6668.87 6199.86 581.12，土路沿东北向；围栏落点按道路采样校正到路缘石肩",
        "fence": {
            "targetname": "r166_wheat_c2_fence",
            "model": f["model"],
            "origin": f["origin"],
            "angles": f["angles"],
            "bottom_z": bottom,
            "nearest_ground_z": nearest["floor_z"],
            "nearest_sample": nearest,
            "hull_min": hull_min,
            "hull_max": hull_max,
        },
        "bsp": {"bytes": BSPP.stat().st_size, "sha256": sha(BSPP), "entities": len(ents), "props": len(bsp.props)},
        "vmf": {"bytes": VMFP.stat().st_size, "sha256": sha(VMFP)},
        "vpk": {"bytes": VPKP.stat().st_size, "sha256": sha(VPKP), "entries": len(names), "contains_bsp": pack_digest == sha(BSPP)},
        "game": {"pack_sha256": sha(game_pack), "loose_bsp_sha256": sha(game_bsp)},
        "checks": checks,
        "structural_all_pass": all(checks.values()),
        "visual_verified": False,
        "visual_blocker": "STEAMAUTH Client 怀抱伊蕾娜 failure code 8 / Dropped No Steam logon；多次直启与 Steam 重启后仍出现，无法稳定进入地图实拍",
        "evidence": {
            "road_reference": "reports/r166_wheat_c2_walk2.png",
            "map_loaded_default": "reports/r166_wheat_c2_loose_finalvpk.png",
            "plan": "reports/r166_wheat_c2_road_plan.png",
            "console": "reports/r166_console_final.log",
        },
        "next": "R167 先处理 Steam 登录/认证，不重复同一启动方式；认证恢复后从路缘 cameras 机位重拍围栏，并检查是否被麦秆遮挡。",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
