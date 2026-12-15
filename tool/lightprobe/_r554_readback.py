# -*- coding: utf-8 -*-
"""R554 pin9 回读 v2：按 entity{...} 块配平解析（v1 正则假设 classname 紧跟 {，实际 id 在前，故 0 命中）。

修正记录：pin9 实体块格式为 entity\n{\n "id"..\n "classname"..，因此不能用 '{ "classname"' 作块起点。
"""
import re

DST = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9\golden_medium_wall_pin9.vmf"
SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"


def entity_blocks(txt):
    """从每个 'entity' 关键字后配平花括号，返回块文本列表。"""
    out = []
    for m in re.finditer(r'\bentity\s*\{', txt):
        s = txt.index("{", m.start())
        d = 0
        for i in range(s, len(txt)):
            if txt[i] == "{":
                d += 1
            elif txt[i] == "}":
                d -= 1
                if d == 0:
                    out.append(txt[s:i + 1])
                    break
    return out


def kv(blk, key):
    m = re.search(r'"%s"\s+"([^"]*)"' % key, blk)
    return m.group(1).strip() if m else None


raw = open(DST, "rb").read().decode("utf-8", "replace")
src = open(SRC, "rb").read().decode("utf-8", "replace")

# ---- 1. 曝光锁 ----
print("== 曝光锁 / tonemap ==")
for key in ("SetAutoExposureMin", "SetAutoExposureMax", "SetTonemapRate",
            "SetTonemapPercentBrightPixels"):
    for i, l in enumerate(raw.splitlines()):
        if key + "," in l:
            print("  行%-7d %s" % (i + 1, l.strip()))

# ---- 2. 点光源清单 ----
def lights(txt):
    res = []
    for b in entity_blocks(txt):
        if kv(b, "classname") in ("light", "light_spot"):
            o = kv(b, "origin")
            p = tuple(float(x) for x in o.split()[:3]) if o else None
            res.append({"pos": p, "class": kv(b, "classname"),
                        "light": kv(b, "_light"), "dist": kv(b, "_distance")})
    return res


L9, L8 = lights(raw), lights(src)
pos8 = {l["pos"] for l in L8}
new = [l for l in L9 if l["pos"] not in pos8]
print("\n== 点光源 ==")
print("  总数 pin9=%d  pin8=%d  新增=%d" % (len(L9), len(L8), len(new)))
from collections import Counter
print("  新增灯 _light 分布:", dict(Counter(l["light"] for l in new)))
print("  新增灯 _distance 分布:", dict(Counter(l["dist"] for l in new)))

# ---- 3. 兜底灯 ----
fb = [l for l in L9 if l["light"] == "255 240 210 20"]
print("\n== 兜底灯（255 240 210） ==")
print("  20 档: %d 盏，带 _distance 的: %d 盏" %
      (len(fb), sum(1 for l in fb if l["dist"])))
print("  30 档残留: %d 盏" % sum(1 for l in L9 if l["light"] == "255 240 210 30"))
for l in fb:
    print("   ", l["pos"], l["light"], "dist=", l["dist"])

# ---- 4. 结构 ----
print("\n== 结构 ==")
print("  solid 块: %d" % len(re.findall(r'^\s*solid\s*$', raw, re.M)))
print("  side 关键字: %d" % len(re.findall(r'^\s*side\s*$', raw, re.M)))
print("  花括号平衡: %+d" % (raw.count("{") - raw.count("}")))
bad = [i + 1 for i, l in enumerate(raw.splitlines()) if l.count('"') > 4]
print("  引号>4 的行: %d %s" % (len(bad), bad[:5]))
print("  tile/yellow02: %d" % raw.count("tile/yellow02"))