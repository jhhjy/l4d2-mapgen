# 第三十七批：把农场最终安装记录合并回四图安装表。
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
INSTALL = ROOT / "reports" / "all_maps_detail_round37_install_20261123.json"
WHEAT = ROOT / "reports" / "tmp_c37_wheat3_install.json"

old = json.loads(INSTALL.read_text(encoding="utf-8"))
shutil.copy2(INSTALL, INSTALL.with_suffix(INSTALL.suffix + ".before-wheatfix"))
wheat = json.loads(WHEAT.read_text(encoding="utf-8"))[0]
rows = [wheat if r["map"] == "wheat_c1" else r for r in old]
INSTALL.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
print("rows", [(r["map"], r["bsp_after"], r["bsp_sha1_after"][:8]) for r in rows])
