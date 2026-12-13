# -*- coding: utf-8 -*-
# 辅助：打印 nav_door_break.json 里全部孤立块一行摘要（只读）
import json

P = r"D:\L4D2_Work\_r517\observe\saferoom_door\nav_door_break.json"
d = json.load(open(P, encoding="utf-8"))
for i, r in enumerate(d["orphans"], 1):
    print("#%2d n=%3d m2=%9.3f z[%.1f,%.1f] c=%s ds=%.1f dr=%.1f da=%.1f" % (
        i, r["area_count"], r["area_m2"], r["z_min"], r["z_max"],
        r["centroid"], r["d_to_start_gap"], r["d_to_rescue_gap"], r["d_to_attr"]))
