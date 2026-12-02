# 把 VMF 顶层 entity 块按花括号配对切出来，统计 trigger 的 brush 包围盒。
import re

t = open(r"..\maps\campaign\wheat_c1.vmf", encoding="utf-8", errors="ignore").read()
i = 0
while True:
    i = t.find("entity", i)
    if i < 0:
        break
    j = t.find("{", i)
    depth = 0
    k = j
    while k < len(t):
        if t[k] == "{":
            depth += 1
        elif t[k] == "}":
            depth -= 1
            if depth == 0:
                break
        k += 1
    block = t[j:k]
    cls = re.search(r'"classname"\s*"([^"]+)"', block)
    name = re.search(r'"targetname"\s*"([^"]+)"', block)
    if cls and (cls.group(1).startswith("trigger") or "finale" in (name.group(1) if name else "")):
        pts = [tuple(map(float, m.groups())) for m in re.finditer(r'\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)', block)]
        if pts:
            mn = [round(min(p[d] for p in pts), 1) for d in range(3)]
            mx = [round(max(p[d] for p in pts), 1) for d in range(3)]
            print(cls.group(1), name.group(1) if name else "", "bbox", mn, mx)
    i = k
