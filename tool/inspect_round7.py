# -*- coding: utf-8 -*-
"""打印第七批候选表的精简明细。"""
import json
from pathlib import Path

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\all_maps_detail_round7_candidates_20261122.json")
d = json.loads(p.read_text(encoding="utf-8"))
for key, task in d.items():
    print(f"\n### {key}  {task['model']}")
    for c in task["top"]:
        print(f"  ({c['x']:7.0f},{c['y']:7.0f}) z={c['z']:8.1f} cam={c['cam_dist']:5.0f} "
              f"near={c['nearest_dist']} mat={c['floor_mat']}")
