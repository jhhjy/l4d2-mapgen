# 统计首图 VMF 里各类出生点实体的 origin，检查坐标是否写错轴
import re
p = r'D:\L4D2_Work\_r517\rp5_takeover\r530_first_min.vmf'
text = open(p, 'r', encoding='utf-8', errors='replace').read()
blocks = re.findall(r'(?s)entity\r?\n\{(.*?)\r?\n\}', text)
want = ('info_player_start', 'info_player_zombie', 'info_player_human', 'info_player_start_l4d')
cnt = {}
bad = []
for b in blocks:
    m = re.search(r'"classname"\s+"([^"]+)"', b)
    if not m:
        continue
    cls = m.group(1)
    if 'player' not in cls and 'spawn' not in cls:
        continue
    cnt[cls] = cnt.get(cls, 0) + 1
    o = re.search(r'"origin"\s+"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)"', b)
    if o:
        x, y, z = (float(o.group(i)) for i in (1, 2, 3))
        if abs(z - y) < 0.01:
            bad.append((cls, x, y, z))
print('出生点实体统计：', cnt)
print('z 与 y 相同（疑似写错轴）数量：', len(bad))
for r in bad[:6]:
    print('  ', r)
