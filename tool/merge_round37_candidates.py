# -*- coding: utf-8 -*-
"""把农场最终候选块合并回第三十七批候选表，避免候选与终版模型不一致。"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAND = ROOT / "reports" / "all_maps_detail_round37_candidates_20261123.json"
WHEAT = ROOT / "reports" / "tmp_c37_wheat3.json"

cand = json.loads(CAND.read_text(encoding="utf-8"))
wheat = json.loads(WHEAT.read_text(encoding="utf-8"))
cand["wheat_c1:wheat_detail_patio"] = wheat["wheat_c1:wheat_detail_patio"]
CAND.write_text(json.dumps(cand, ensure_ascii=False, indent=2), encoding="utf-8")
print("merged", cand["wheat_c1:wheat_detail_patio"]["model"])
