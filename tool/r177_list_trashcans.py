# R177：列出 metro_c1 中所有 trashcan01 实体，确认是否与旧地图道具重叠
import re
from pathlib import Path

vmf = Path(r'maps\campaign\metro_c1.vmf')
text = vmf.read_text(encoding='utf-8', errors='ignore')
blocks = re.split(r'entity\s*\{', text)[1:]
for bl in blocks:
    if 'trashcan01.mdl' not in bl:
        continue
    fields = dict(re.findall(r'"(classname|targetname|model|origin|angles|modelscale|solid|spawnflags)" "([^"]*)"', bl))
    print(fields)
