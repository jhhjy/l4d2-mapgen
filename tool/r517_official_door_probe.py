# -*- coding: utf-8 -*-
# R517 腿I：官方 BSP 安全室门实体对照脚本（只读）
# 从 c1m1_hotel.bsp / c1m2_streets.bsp 的 entity lump 里找 checkpoint 门实体，
# 逐字段导出，与我方 r517_rp5_first_takeover_c32.vmf 的同模型实体并列。
import json
from pathlib import Path

from srctools.bsp import BSP

BSPS = {
    "c1m1_hotel": r"D:\L4D2_Work\loose_archive\20261210-2214\c1m1_hotel.bsp",
    "c1m2_streets": r"D:\L4D2_Work\loose_archive\20261210-2214\c1m2_streets.bsp",
}
FIELDS = [
    "classname", "origin", "angles", "targetname", "model",
    "spawnflags", "distance", "hardware", "skin", "speed", "wait",
    "rendermode", "rendercolor", "solidbsp", "disableshadows",
    "solid", "renderamt", "fademindist", "fadeoutdist", "open", "locked",
]

result = {}
for tag, path in BSPS.items():
    bsp = BSP(path)
    hits = []
    for e in bsp.ents.entities:
        cn = e.get("classname") or ""
        model = e.get("model") or ""
        # 命中：checkpoint 门实体，或 checkpoint_door 模型，或 prop_door_rotating_checkpoint
        if ("checkpoint" in cn.lower() or "checkpoint" in model.lower()
                or cn == "prop_door_rotating_checkpoint"):
            row = {"classname": cn}
            for f in FIELDS:
                row[f] = e.get(f)
            # 额外全字段（官方可能带我方没有的键）
            extra = {k: v for k, v in e.items() if k not in FIELDS and k not in ("classname",)}
            row["_extra"] = extra
            hits.append(row)
    result[tag] = {"path": path, "checkpoint_door_hits": hits}

out = Path(r"D:\L4D2_Work\_r517\observe\saferoom_door\official_door_probe.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
for tag, data in result.items():
    print(f"== {tag}: {len(data['checkpoint_door_hits'])} hits ==")
    for h in data["checkpoint_door_hits"]:
        print(json.dumps(h, ensure_ascii=False))
print("写出:", out)
