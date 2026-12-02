from pathlib import Path
import re
for name in ("wheat_c1","wheat_c2","wheat_c3"):
 t=Path(f"maps/campaign/{name}.vmf").read_text(encoding="utf-8",errors="ignore")
 print("====",name)
 for pat in ("wheat","麦","foliage","prop_static","prop_dynamic"):
  print(pat,t.lower().count(pat.lower()))
 models=sorted(set(re.findall(r'"model"\s+"([^"]+)"',t)))
 print("models",len(models))
 for m in models:
  if any(k in m.lower() for k in ("wheat","plant","tree","pole","tractor","hay","tire","truss")): print("  ",m)
 # wheat material strings
 mats=sorted(set(re.findall(r'"material"\s+"([^"]+)"',t)))
 print("materials",len(mats),mats[:30])
