# 从 Hammer 生成的合法六面刷体复制六块外壳墙
# 目的：绕开 Hammer++ 对超大盒“掏空”报错，同时保留有效 brush 几何，避免 vbsp HashVec
from pathlib import Path
import re

SRC = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_seal\hammer_metro_c1_20261122.vmf")
DST = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_seal\metro_hammer_shell.vmf")
TEMPLATE_ID = "7891"

text = SRC.read_text(encoding="utf-8", errors="ignore")


def find_solid_block(source: str, brush_id: str):
    """按 brush id 找到顶层 solid 块，返回 (起点, 终点, 块文本)。"""
    for match in re.finditer(r"(?m)^\t*solid\s*\r?\n\t*\{\s*$", source):
        start = match.start()
        # 从 solid 的 { 开始做括号配对
        brace_start = source.find("{", match.start())
        depth = 0
        i = brace_start
        while i < len(source):
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    block = source[start:end]
                    if re.search(rf'"id"\s+"{brush_id}"', block[:400]):
                        return start, end, block
                    break
            i += 1
    raise ValueError(f"找不到 solid {brush_id}")


start, end, template = find_solid_block(text, TEMPLATE_ID)
print("模板块长度", len(template))
# 取出模板的所有顶点，计算局部边界
points = re.findall(r'"v"\s+"([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)"', template)
if not points:
    raise ValueError("模板没有顶点")
xs = [float(p[0]) for p in points]
ys = [float(p[1]) for p in points]
zs = [float(p[2]) for p in points]
src_min = (min(xs), min(ys), min(zs))
src_max = (max(xs), max(ys), max(zs))
print("模板边界", src_min, src_max)

# 先删除原超大盒，再在外壳位置生成六块独立刷体
text = text[:start] + text[end:]
# 清掉删除后可能留下的空行
text = text.replace("\n\n\t}", "\n\t}", 1)


def snap_to_bounds(value: float, lo: float, hi: float) -> float:
    """把 Hammer 测试盒的 0.1~0.4 单位斜差吸附回模板边界。"""
    if abs(value - lo) <= 2:
        return lo
    if abs(value - hi) <= 2:
        return hi
    return value


def remap_point(x: float, y: float, z: float, dst_min, dst_max):
    """先吸附模板边界，再线性映射到目标墙体；保证六面严格轴对齐。"""
    x = snap_to_bounds(x, src_min[0], src_max[0])
    y = snap_to_bounds(y, src_min[1], src_max[1])
    z = snap_to_bounds(z, src_min[2], src_max[2])
    sx = (dst_max[0] - dst_min[0]) / (src_max[0] - src_min[0])
    sy = (dst_max[1] - dst_min[1]) / (src_max[1] - src_min[1])
    sz = (dst_max[2] - dst_min[2]) / (src_max[2] - src_min[2])
    return (
        dst_min[0] + (x - src_min[0]) * sx,
        dst_min[1] + (y - src_min[1]) * sy,
        dst_min[2] + (z - src_min[2]) * sz,
    )


def fmt(v: float) -> str:
    """保持 Source 常见精度，去掉多余零。"""
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def transform_block(block: str, dst_min, dst_max, brush_id: int):
    """替换 brush/侧面的 id，并改写所有平面和顶点坐标。"""
    block = re.sub(r'"id"\s+"7891"', f'"id" "{brush_id}"', block, count=1)
    side_counter = [0]

    def side_id(_m):
        side_counter[0] += 1
        return f'"id" "{brush_id * 100 + side_counter[0]}"'

    block = re.sub(r'"id"\s+"789[2-7]"', side_id, block)

    def v_repl(m):
        x, y, z = map(float, m.groups())
        nx, ny, nz = remap_point(x, y, z, dst_min, dst_max)
        return f'"v" "{fmt(nx)} {fmt(ny)} {fmt(nz)}"'

    block = re.sub(
        r'"v"\s+"([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)"', v_repl, block
    )

    def plane_repl(m):
        vals = list(map(float, m.groups()))
        out = []
        for i in range(0, 9, 3):
            nx, ny, nz = remap_point(vals[i], vals[i + 1], vals[i + 2], dst_min, dst_max)
            out.append(f"({fmt(nx)} {fmt(ny)} {fmt(nz)})")
        return '"plane" "' + " ".join(out) + '"'

    block = re.sub(
        r'"plane"\s+"\(([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\)\s+'
        r'\(([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\)\s+'
        r'\(([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\)"',
        plane_repl,
        block,
    )
    return block


# 内腔：x/y ±6000，z -1600..3900；墙厚 128，完全在 metro_c1 世界包围盒 ±5214/-814..3744 之外
walls = [
    ("floor",   (-6128, -6128, -1728), (6128, 6128, -1600)),
    ("ceiling", (-6128, -6128, 3900),  (6128, 6128, 4028)),
    ("west",    (-6128, -6128, -1728), (-6000, 6128, 4028)),
    ("east",    (6000, -6128, -1728),  (6128, 6128, 4028)),
    ("south",   (-6128, -6128, -1728), (6128, -6000, 4028)),
    ("north",   (-6128, 6000, -1728),  (6128, 6128, 4028)),
]
blocks = []
for idx, (name, dst_min, dst_max) in enumerate(walls, start=1):
    new_block = transform_block(template, dst_min, dst_max, 20000 + idx)
    blocks.append(new_block)
    print(f"生成 {name}: {dst_min} .. {dst_max}")

# 找到 world 块并把六块墙体插到它闭合之前
world_match = re.search(r"(?m)^world\s*\r?\n\{\s*$", text)
if not world_match:
    raise ValueError("找不到 world 块")
brace_start = text.find("{", world_match.start())
depth = 0
i = brace_start
world_end = None
while i < len(text):
    if text[i] == "{":
        depth += 1
    elif text[i] == "}":
        depth -= 1
        if depth == 0:
            world_end = i
            break
    i += 1
if world_end is None:
    raise ValueError("world 块没有闭合")

# 插到 world 闭合前，保持缩进
insert_text = "\n" + "\n".join(blocks) + "\n"
text = text[:world_end] + insert_text + text[world_end:]

DST.write_text(text, encoding="utf-8")
print("写出", DST)
print("大小", DST.stat().st_size)
print("solid 数量", len(re.findall(r"(?m)^\t*solid\s*$", text)))
