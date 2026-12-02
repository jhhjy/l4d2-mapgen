# -*- coding: utf-8 -*-
"""R233 只读：wheat_c2 基线、出生点、路面高程与 puddle 模型 hull。"""
from __future__ import annotations
import hashlib, json, struct, sys
from pathlib import Path
sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
from r92_island_c3_groundfix import floor_at, model_hull
from srctools.bsp import BSP
from srctools.vpk import VPK
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
PACK = ROOT / "maps" / "wheat_campaign.vpk"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r233_preflight.json"
def sha(p: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def main() -> None:
    """输出基线与候选落点。"""
    bsp = BSP(str(BSP_PATH))
    ents = list(bsp.ents.entities)
    spawns = [e for e in ents if e.get("classname") == "info_player_start"]
    models = sorted({str(p.model).split("#")[0] for p in bsp.props})
    puddles = [m for m in models if "puddle" in m.lower()]
    hulls = {}
    for m in ("models/effects/urban_puddle_model01a.mdl","models/effects/urban_puddle_model02a.mdl","models/effects/urban_puddle_model03a.mdl"):
        try:
            hmin, hmax = model_hull(m)
            hulls[m] = {"min":[round(v,2) for v in hmin], "max":[round(v,2) for v in hmax]}
        except Exception as e:
            hulls[m] = {"error": f"{type(e).__name__}: {e}"}
    probes = []
    for y in range(6040, 6221, 30):
        for x in range(6060, 6361, 60):
            h = floor_at(bsp, x, y, 700, 450)
            if h:
                probes.append({"x": x, "y": y, "z": round(h[0],3), "mat": h[1]})
    result = {
        "bsp": {"bytes": BSP_PATH.stat().st_size, "sha256": sha(BSP_PATH)},
        "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "pack": {"bytes": PACK.stat().st_size, "sha256": sha(PACK),
                 "entries": len(list(VPK(str(PACK)).filenames())),
                 "game_sha": sha(GAME / "addons" / "wheat_campaign.vpk"),
                 "game_bytes": (GAME / "addons" / "wheat_campaign.vpk").stat().st_size},
        "game_loose": {"bytes": (GAME / "maps" / "wheat_c2.bsp").stat().st_size,
                       "sha256": sha(GAME / "maps" / "wheat_c2.bsp")},
        "entities": len(ents), "static_props": len(list(bsp.props)),
        "spawns": [{k: e.get(k) for k in ("origin","angles","targetname")} for e in spawns],
        "existing_puddles": puddles,
        "hulls": hulls,
        "probes": probes,
        "pack_match": sha(PACK) == sha(GAME / "addons" / "wheat_campaign.vpk"),
        "loose_match": sha(BSP_PATH) == sha(GAME / "maps" / "wheat_c2.bsp"),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k != "probes"}, ensure_ascii=False, indent=2))
    print("PROBES", len(probes))
    for p in probes:
        print(p)
if __name__ == "__main__":
    main()
