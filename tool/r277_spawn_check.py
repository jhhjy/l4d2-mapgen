# -*- coding: utf-8 -*-
"""R277：核对 maze_c3 出生点与 trigger_changelevel 包围盒（只读）。

1) 从 VMF 里取 info_player_start / info_player_zombie 的 origin；
2) 从 BSP 的 models lump 取 trigger_changelevel 的 model（*22）的 mins/maxs；
3) 判断每个出生点是否落在换关触发器内，解释“一加载就 changelevel credits”。
不改任何文件。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "maze_c3.vmf"
BSP_PATH = ROOT / "maps" / "maze_c3.bsp"
OUT = ROOT / "reports" / "r277_spawn_vs_changelevel.json"

SPAWN_CLASSES = {"info_player_start", "info_player_zombie", "info_player_survivor", "info_player_human"}


def parse_spawns(text: str):
    """按实体块抽取出生点 classname/origin。"""
    rows = []
    for m in re.finditer(r"(?m)^entity\s*$", text):
        start = m.start()
        br = text.find("{", start)
        depth = 0
        end = None
        for i in range(br, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        block = text[start:end]
        cm = re.search(r'"classname"\s+"([^"]+)"', block)
        if not cm or cm.group(1) not in SPAWN_CLASSES:
            continue
        om = re.search(r'"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"', block)
        tm = re.search(r'"targetname"\s+"([^"]*)"', block)
        rows.append({
            "classname": cm.group(1),
            "targetname": tm.group(1) if tm else "",
            "origin": [float(x) for x in om.groups()] if om else None,
        })
    return rows


def main() -> int:
    text = VMF.read_bytes().decode("utf-8").replace("\r\n", "\n")
    spawns = parse_spawns(text)

    bsp = BSP(BSP_PATH)
    # srctools 的 bmodels 是以 brush 实体对象为键的 WeakKeyDictionary
    trig = None
    for e in bsp.ents.entities:
        if e.get("classname") != "trigger_changelevel":
            continue
        mdl = bsp.bmodels.get(e)
        if mdl is None:
            continue
        mins, maxs = mdl.mins, mdl.maxes
        trig = {
            "entity": {"targetname": e.get("targetname", ""), "hammerid": e.get("hammerid"), "map": e.get("map")},
            "mins": [mins.x, mins.y, mins.z],
            "maxs": [maxs.x, maxs.y, maxs.z],
        }
        break

    inside = []
    if trig:
        for s in spawns:
            o = s["origin"]
            if not o:
                continue
            hit = all(trig["mins"][k] - 0.5 <= o[k] <= trig["maxs"][k] + 0.5 for k in range(3))
            inside.append({"spawn": s, "inside_trigger": hit})

    result = {"vmf": str(VMF), "spawns": spawns, "model_22": trig, "spawn_vs_trigger": inside}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

