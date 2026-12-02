# -*- coding: utf-8 -*-
"""查看 R138 清理预演中最大的候选，便于人工复核。"""
import json
from pathlib import Path

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r138_cleanup_preview.json")
j = json.loads(p.read_text(encoding="utf-8"))
rows = sorted(j["candidates"], key=lambda x: x["bytes"], reverse=True)
print("TOP 30")
for x in rows[:30]:
    print(f'{x["bytes"]/1073741824:7.2f} GB {x["files"]:6d} {x["category"]:12s} {x["path"]}')
print("--- MAP FILES ---")
for x in [r for r in rows if r["category"] == "map_old_file"][:30]:
    print(f'{x["bytes"]/1048576:7.1f} MB {x["path"]}')
