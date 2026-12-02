# 临时脚本：列出四张候选图现有 detail 实体与主要道具坐标，帮助选下一批主题。
import re
from pathlib import Path

ROOT = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace')
MAPS = {
    'skyscraper_c1': ROOT / 'maps/campaign/skyscraper_c1.vmf',
    'metro_c1': ROOT / 'maps/campaign/metro_c1.vmf',
    'island_c1': ROOT / 'maps/campaign/island_c1.vmf',
    'wheat_c1': ROOT / 'maps/campaign/wheat_c1.vmf',
}
for name, path in MAPS.items():
    text = path.read_text(encoding='utf-8')
    print(f'\n## {name}')
    for m in re.finditer(r'\{[^{}]*"targetname" "([^"]*detail[^"]*)"[^{}]*\}', text, re.S):
        block = m.group(0)
        target = m.group(1)
        model = re.search(r'"model" "([^"]+)"', block)
        origin = re.search(r'"origin" "([^"]+)"', block)
        angles = re.search(r'"angles" "([^"]+)"', block)
        print(target, '|', model.group(1) if model else '?', '|', origin.group(1) if origin else '?', '|', angles.group(1) if angles else '?')
