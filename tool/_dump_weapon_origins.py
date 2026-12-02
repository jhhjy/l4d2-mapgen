# 解析 VMF 里所有 weapon_* / info_player_start 的坐标，确认武器到底落在哪
# 目的：排查"出生点看不到枪"是坐标错位还是实体被筛掉
import re
from pathlib import Path

vmf = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf")
text = vmf.read_text(encoding="utf-8", errors="ignore")

# 按 entity 块切分：每个块从 "entity" 开始到下一个 "entity"
blocks = re.split(r'\nentity\n', text)

rows = []
for b in blocks:
    cm = re.search(r'"classname" "([^"]+)"', b)
    om = re.search(r'"origin" "([^"]+)"', b)
    if not cm or not om:
        continue
    cls = cm.group(1)
    if cls.startswith("weapon_") or cls in ("info_player_start", "info_survivor_position"):
        try:
            x, y, z = [float(v) for v in om.group(1).split()]
        except Exception:
            continue
        rows.append((cls, x, y, z, ('"spawnflags" "1"' in b)))

rows.sort(key=lambda r: (r[0], r[2], r[1]))

print(f"总共 {len(rows)} 个相关实体\n")
print(f"{'classname':<28}{'x':>8}{'y':>9}{'z':>7}  flags1")
for cls, x, y, z, f in rows:
    print(f"{cls:<28}{x:>8.0f}{y:>9.0f}{z:>7.0f}  {f}")

# 只看出生点区域（y < 200）的武器，判断是否落在走廊里
print("\n=== 出生区(y<200)武器 ===")
for cls, x, y, z, f in rows:
    if y < 200 and cls.startswith("weapon_"):
        print(f"{cls:<28}{x:>8.0f}{y:>9.0f}{z:>7.0f}")
