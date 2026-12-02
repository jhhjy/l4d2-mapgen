# -*- coding: utf-8 -*-
"""R284 附查：把战役包与 mission 的对应关系固化成 JSON 证据。

结论用于判断"改 mission 名"的连带面：装了 addon VPK 的图走包内副本，
没装包的图走 left4dead2/missions 下的散装文件。
"""
import json
from pathlib import Path
from srctools.vpk import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
PROJ = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = PROJ / "reports" / "r284_vpk_missions.json"

# 工程侧战役包（候选）
PACKS = [
    PROJ / "maps" / "island_campaign.vpk",
    PROJ / "maps" / "maze_campaign.vpk",
    PROJ / "maps" / "wheat_campaign.vpk",
    PROJ / "maps" / "_pack_metro.vpk",
    PROJ / "maps" / "_pack_skyscraper.vpk",
]

# 已安装到 addons 的包（决定游戏实际读哪一份）
INSTALLED = sorted(p.name for p in (GAME / "addons").glob("*.vpk")) if (GAME / "addons").exists() else []

packs = []
for p in PACKS:
    row = {"pack": p.name, "bytes": p.stat().st_size if p.exists() else None, "installed_in_addons": p.name in INSTALLED}
    if p.exists():
        try:
            pak = VPK(str(p))
            entries = {n: len(pak[n].read()) for n in pak.filenames() if "mission" in n.lower()}
            row["mission_entries"] = entries
        except Exception as e:
            row["error"] = str(e)
    packs.append(row)

# 散装 mission（游戏侧实际生效的那份）
loose = []
for p in sorted((GAME / "missions").glob("*.txt")):
    loose.append({"file": p.name, "bytes": p.stat().st_size})

payload = {
    "round": "R284",
    "installed_addons": INSTALLED,
    "packs": packs,
    "loose_missions_in_game": loose,
    "note": "maze/metro/skyscraper 未装 addon VPK，走 left4dead2/missions 散装文件；island/wheat 装了 VPK",
}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(payload, ensure_ascii=False, indent=2))
