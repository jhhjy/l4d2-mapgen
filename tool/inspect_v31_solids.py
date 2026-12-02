# 检查 v31 新路径上的实心 brush 是否真的存在，以及顶面高度。
import re
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_ascent.vmf")
TEXT = VMF.read_text(encoding="utf-8", errors="ignore")

def iter_blocks(text, keyword):
    for m in re.finditer(r'(?<![\w])' + keyword + r'\s*\{', text):
        start = m.end() - 1
        depth = 0
        i = start
        while i < len(text):
            ch = text[i]
            if ch == '{': depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0: break
            i += 1
        yield text[start + 1:i]

def bbox(block):
    pts = []
    for pm in re.finditer(r'"plane"\s*"([^"]+)"', block):
        nums = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', pm.group(1))]
        if len(nums) >= 9:
            pts += [(nums[0], nums[1], nums[2]), (nums[3], nums[4], nums[5]), (nums[6], nums[7], nums[8])]
    if not pts: return None
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]; zs=[p[2] for p in pts]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

pts = [(2560, 5450, 1501), (4400, 4350, 1501), (850, 4800, 1501), (2600, 5250, 1501)]
for px, py, pz in pts:
    print(f"\n== point {px},{py},{pz} ==")
    hits = 0
    for blk in iter_blocks(TEXT, 'solid'):
        if 'TOOLSTRIGGER' in blk or 'toolsskybox' in blk.lower():
            continue
        bb = bbox(blk)
        if not bb: continue
        if bb[0]-1 <= px <= bb[3]+1 and bb[1]-1 <= py <= bb[4]+1 and bb[2]-1 <= pz <= bb[5]+1:
            mats = sorted(set(re.findall(r'"material"\s*"([^"]+)"', blk)))
            print("  brush", tuple(round(v) for v in bb), mats)
            hits += 1
    print("  hits", hits)

