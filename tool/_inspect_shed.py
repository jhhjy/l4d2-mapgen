# 只读：列出出生点附近的世界笔刷包围盒，判断安全屋哪面有门洞
import re, sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"
SPAWN = (-7146.0, -7062.0)
R = 520.0

def named_blocks(text, name):
    """提取所有 name { ... } 块，按花括号配对，支持嵌套"""
    out = []
    for m in re.finditer(r'\b' + name + r'\s*\{', text):
        start = text.find('{', m.start())
        depth = 0
        for i in range(start, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    out.append(text[start:i + 1])
                    break
    return out

def kv(block, key):
    m = re.search(r'"%s"\s+"([^"]*)"' % re.escape(key), block)
    return m.group(1) if m else None

def plane_pts(block):
    pts = []
    for m in re.finditer(r'"plane"\s+"\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)"', block):
        pts.append(tuple(float(x) for x in m.groups()))
    return pts

text = open(VMF, 'r', encoding='utf-8', errors='ignore').read()
solids = named_blocks(text, 'solid')
print('solids', len(solids))

rows = []
for b in solids:
    pts = plane_pts(b)
    if len(pts) < 4:
        continue
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    box = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
    cx = (box[0] + box[3]) / 2; cy = (box[1] + box[4]) / 2
    dx = abs(cx - SPAWN[0]); dy = abs(cy - SPAWN[1])
    if dx < R and dy < R:
        rows.append((box, kv(b, 'material')))

rows.sort(key=lambda r: (round(r[0][2]), r[0][0], r[0][1]))
for box, mat in rows:
    print('%8.1f..%8.1f  %8.1f..%8.1f  z %7.1f..%7.1f  %s' % (box[0], box[3], box[1], box[4], box[2], box[5], mat or ''))
