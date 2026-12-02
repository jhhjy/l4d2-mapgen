# 查找包围泄漏警告点的世界/实体刷体
# 用于定位 metro_c1 在 FixTjuncs 阶段触发 HashVec 的可疑 brush
from pathlib import Path
import re

VMF_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_seal\metro_clean.vmf")
TARGET = (-2328.710938, 2672.720215, -558.0)
MARGIN = 32.0

text = VMF_PATH.read_text(encoding="utf-8", errors="ignore")


def iter_blocks(source: str, name: str):
    """遍历顶层 name 块，返回 (起点, 块文本)。"""
    pattern = re.compile(rf"(?m)^\t*{name}\s*\r?\n\t*\{{\s*$")
    for m in pattern.finditer(source):
        brace_start = source.find("{", m.start())
        depth = 0
        i = brace_start
        while i < len(source):
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
                if depth == 0:
                    yield m.start(), source[m.start():i + 1]
                    break
            i += 1


def solid_bounds(block: str):
    """从 solid 块里的 vertices_plus 顶点算包围盒。"""
    pts = re.findall(r'"v"\s+"([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)"', block)
    if not pts:
        return None
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    zs = [float(p[2]) for p in pts]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def solid_id(block: str):
    """取 solid 自身 id（不是 side id）。"""
    m = re.search(r'"id"\s+"(\d+)"', block)
    return m.group(1) if m else "?"


candidates = []
# 世界刷体
for _, world in iter_blocks(text, "world"):
    for _, solid in iter_blocks(world, "solid"):
        b = solid_bounds(solid)
        if not b:
            continue
        if (b[0] - MARGIN <= TARGET[0] <= b[3] + MARGIN and
                b[1] - MARGIN <= TARGET[1] <= b[4] + MARGIN and
                b[2] - MARGIN <= TARGET[2] <= b[5] + MARGIN):
            candidates.append(("world", solid_id(solid), b))
    break

# 实体刷体
for _, ent in iter_blocks(text, "entity"):
    cm = re.search(r'"classname"\s+"([^"]+)"', ent)
    cls = cm.group(1) if cm else "?"
    for _, solid in iter_blocks(ent, "solid"):
        b = solid_bounds(solid)
        if not b:
            continue
        if (b[0] - MARGIN <= TARGET[0] <= b[3] + MARGIN and
                b[1] - MARGIN <= TARGET[1] <= b[4] + MARGIN and
                b[2] - MARGIN <= TARGET[2] <= b[5] + MARGIN):
            candidates.append((cls, solid_id(solid), b))

print("target", TARGET)
print("candidates", len(candidates))
for cls, sid, b in candidates:
    print(f"class={cls} solid_id={sid} bounds=({b[0]:.1f},{b[1]:.1f},{b[2]:.1f})..({b[3]:.1f},{b[4]:.1f},{b[5]:.1f})")
