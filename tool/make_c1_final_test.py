# 从最终 c1 复制一张街面验收图，只改出生点到十字路口。
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
src = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
dst = ROOT / "maps" / "campaign" / "city_c1_final_test.vmf"

text = src.read_text(errors="ignore")
old = '\t"origin" "-1346.2 -1309.97 607"'
new = '\t"origin" "2000 2500 607"\n\t"angles" "0 90 0"'
if old not in text:
    raise SystemExit("old spawn not found")
text = text.replace(old, new, 1)
dst.write_text(text)
print("city_c1_final_test.vmf written")
