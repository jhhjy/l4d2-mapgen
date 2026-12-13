# -*- coding: utf-8 -*-
# P2第1步修正：把已插入 VMF 的 info_changelevel 实体 origin Z 从 1280 抬到地板顶面 1300。
# 原因：ForAllAreasOverlappingExtent 走 Extent::IsOverlapping（nav.h:214）三轴判定，
# 点实体 Z 必须落进区 z 带；1280 埋在地板下不重叠，打不上 SPAWN_CHECKPOINT。
# 只改 info_changelevel 块，info_landmark 的 1280 保持不动。
import io, re

src = r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover.vmf"
FLOOR_Z = "1300"  # 本图 nav 行走面（z0=1276，地板顶面 z0+24=1300）

with io.open(src, "r", encoding="utf-8") as f:
    lines = f.readlines()

out = []
i, n = 0, len(lines)
fixed = []
while i < n:
    out.append(lines[i])
    if lines[i].strip() == "entity" and i + 1 < n and lines[i + 1].strip() == "{":
        start = i
        depth, j = 0, i + 1
        while j < n:
            out.append(lines[j])
            s = lines[j].strip()
            if s == "{":
                depth += 1
            elif s == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        block = "".join(lines[start:j + 1])
        if '"classname" "info_changelevel"' in block:
            # 仅替换本块内 origin 的第三个分量（Z）
            new_block_lines = []
            for ln in lines[start:j + 1]:
                m = re.match(r'(\s*"origin" ")([^"]+)(".*)$', ln)
                if m:
                    parts = m.group(2).split()
                    if len(parts) == 3:
                        parts[2] = FLOOR_Z
                        ln = m.group(1) + " ".join(parts) + m.group(3) + "\n"
                        fixed.append(" ".join(parts))
                new_block_lines.append(ln)
            # 用修正后的块替换刚写入 out 的内容
            out[- (j - start + 1):] = new_block_lines
        i = j + 1
        continue
    i += 1

with io.open(src, "w", encoding="utf-8", newline="") as f:
    f.writelines(out)

print("fixed=%d" % len(fixed))
for o in fixed:
    print("  info_changelevel origin=%s" % o)
