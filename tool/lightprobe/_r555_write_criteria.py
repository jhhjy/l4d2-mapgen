# -*- coding: utf-8 -*-
"""R555 判据定稿写入 r517_criteria.json 的 informational 段（不进 24 行门禁）。

主代理 2026-12-15 裁定：
  1. lit_frac 用引擎线测出的 G 口径：分母排除 window_glass / toolsskybox / toolstrigger / toolsnodraw，
     只算竖直面落点
  2. skip_share >= 0.95 的帧判 N/A（10 张全"上"向）
  3. 判据半径 380 → 340（因为灯 _distance 350，350–380 会被误算成已覆盖）
"""
import json

P = r"D:\L4D2_Work\repo\reports\r517_criteria.json"
d = json.load(open(P, encoding="utf-8"))

d["R555_面级覆盖_判据"] = {
    "_状态": "informational（主代理 2026-12-15 裁定：暂不进 24 行门禁）",
    "_来源": "R555 判据自相矛盾修正；面布灯数学上覆盖不了地面的证明见 reports/r555_face_coverage.md",
    "lit_frac_定义": {
        "口径": "G 口径（引擎线实测确定）",
        "分母排除材质": ["window_glass", "toolsskybox", "toolstrigger", "toolsnodraw"],
        "只算竖直面落点": True,
        "半径_u": 340,
        "半径_依据": "灯 _distance 350；380 会把 350–380u 的点算成已覆盖但引擎贡献为 0（判据自相矛盾）",
    },
    "N/A_规则": {"skip_share_op": ">=", "skip_share": 0.95,
                 "说明": "被排除材质占比 >=0.95 的机位判 N/A；现有 10 张全为『上』向"},
    "验收线": {"op": ">=", "value": 0.90, "作用域": "216 台全部（N/A 除外）"},
    "pin11_实测": {
        "全部落点_旧口径_380u": {"P5": 0.826, "P50": 0.977, "min": 0.668, "below_090": 32},
        "近景_2000u_380u": {"P5": 0.939, "P50": 0.997, "min": 0.903, "below_090": 0},
        "_备注": "G 口径 + 340u 尚未重算，等引擎线给出 G 口径实现后对齐",
    },
}
d["_版本记录"] = d.get("_版本记录", [])
if isinstance(d["_版本记录"], list):
    d["_版本记录"].append({
        "版本": "v1.1 · 2026-12-15",
        "变更": "新增 R555_面级覆盖_判据（informational）：G 口径分母、skip_share>=0.95 判 N/A、半径 340u",
        "裁定人": "主代理",
    })
else:
    d["_版本记录"]["v1.1"] = "2026-12-15 新增 R555_面级覆盖_判据（informational）"

json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("已写入", P)
print("新增键:", "R555_面级覆盖_判据" in json.load(open(P, encoding="utf-8")))