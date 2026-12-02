from pathlib import Path
import re
p=Path("maps/campaign/wheat_c1.vmf"); t=p.read_text(encoding="utf-8",errors="ignore")
for m in re.finditer(r'(?m)^entity\s*\{[\s\S]*?^\}',t):
 b=m.group(0)
 if "hay_bail_stack" in b or "tirestack3" in b:
  print("----")
  print(b[:1200])
