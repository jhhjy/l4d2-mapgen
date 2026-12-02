from pathlib import Path
import re
for n in ("wheat_c1","wheat_c2","wheat_c3"):
 t=Path(f"maps/campaign/{n}.vmf").read_text(encoding="utf-8",errors="ignore")
 models=sorted(set(re.findall(r'"model"\s+"([^"]+)"',t)))
 print(n,[m for m in models if any(k in m for k in ("hay","tire","old_tree","telephone","truss","tractor","debris","guardrail","sedan"))])
