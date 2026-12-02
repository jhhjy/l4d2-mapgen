# -*- coding: utf-8 -*-
# 用途：找出 BSP 里 origin 形如 "x 4 4" 的实体，定位 console 里
#       "Invalid counterterrorist spawnpoint at (x,4,4)" 到底来自哪个实体类。
import struct
import re

BSP = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp"

data = open(BSP, "rb").read()
ent_off, ent_len = struct.unpack_from("<ii", data, 12)
text = data[ent_off:ent_off + ent_len].decode("utf-8", "replace")

blocks = []
cur = None
for line in text.splitlines():
    s = line.strip()
    if s == "{":
        cur = []
    elif s == "}":
        if cur is not None:
            blocks.append("\n".join(cur))
        cur = None
    elif cur is not None:
        cur.append(line)

print("实体总数 =", len(blocks))

hits = []
for b in blocks:
    kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', b))
    origin = kv.get("origin", "")
    if origin.endswith(" 4 4") or origin.endswith(" 4.0 4.0"):
        hits.append((kv.get("classname", "?"), origin, kv.get("targetname", "")))

print("\n--- origin 以 ' 4 4' 结尾的实体 ---")
for cls, origin, name in hits:
    print("  %-24s origin=%-24s targetname=%s" % (cls, origin, name))

print("\n--- 各类实体计数 ---")
cnt = {}
for b in blocks:
    kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', b))
    c = kv.get("classname", "?")
    cnt[c] = cnt.get(c, 0) + 1
for c in sorted(cnt):
    if "spawn" in c or "player" in c or "info_" in c:
        print("  %-28s %d" % (c, cnt[c]))
