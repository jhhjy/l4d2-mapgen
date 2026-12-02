# 从 BSP 的 LUMP_ENTITIES 里数武器实体，确认游戏真正加载了多少把
# 注意：L4D2 BSP 头 = ident(4)+version(4)+mapRevision(4) = 12 字节，lump 表从 offset 12 开始
import re
import struct
from collections import Counter

BSP = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp"
LUMP_ENTITIES = 0

with open(BSP, "rb") as f:
    head = f.read(12)
    f.seek(12 + LUMP_ENTITIES * 16)
    ofs, ln = struct.unpack("<ii", f.read(8))
    f.seek(ofs)
    data = f.read(ln).decode("utf-8", errors="ignore")

cnt = Counter()
for m in re.finditer(r'"classname"\s+"([^"]+)"', data):
    cnt[m.group(1)] += 1

print("BSP 实体总数 =", sum(cnt.values()))
print("\n武器类实体：")
for k, v in sorted(cnt.items()):
    if k.startswith("weapon_"):
        print(f"  {k:<30}{v}")

# 出生区（y<200）武器，确认坐标没漂
print("\n出生区(y<200) weapon 实体坐标：")
for blk in re.split(r'\{"', data)[1:]:
    pass
ents = re.findall(r'\{[^{}]*"classname"\s+"(weapon_[^"]+)"[^{}]*\}', data)
print("  （BSP 里实体块被压缩成单行，下面按 origin 抓）")
rows = []
for m in re.finditer(r'"classname"\s+"(weapon_[^"]+)"(.*?)(?=\}\s*\{|\}\s*$)', data, re.S):
    cls = m.group(1)
    body = m.group(2)
    om = re.search(r'"origin"\s+"([^"]+)"', body)
    if not om:
        continue
    try:
        x, y, z = [float(v) for v in om.group(1).split()]
    except Exception:
        continue
    if y < 200:
        rows.append((cls, x, y, z))
rows.sort(key=lambda r: (r[2], r[1]))
for cls, x, y, z in rows:
    print(f"  {cls:<30}{x:>7.0f}{y:>7.0f}{z:>5.0f}")
