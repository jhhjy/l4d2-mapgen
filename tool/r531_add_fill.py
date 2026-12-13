# r531_add_fill.py —— 老式 VMF（无 entities 包裹，逐块 entity）追加补光灯
import sys

def light(origin, color, dist, name):
    return ('entity\n{\n'
            '\t"classname" "light"\n'
            '\t"origin" "%s"\n'
            '\t"_light" "%s"\n'
            '\t"_distance" "%d"\n'
            '\t"spawnflags" "0"\n'
            '\t"targetname" "%s"\n'
            '}\n') % (origin, color, dist, name)

src, dst = sys.argv[1], sys.argv[2]
text = open(src, 'r', encoding='utf-8', errors='replace').read()
# 老式 VMF：world 块之后紧跟 entity 块，最后是 cameras / cordons；插在 cameras 之前
idx = text.find('\ncameras\n')
if idx < 0:
    raise SystemExit('找不到 cameras 段，无法定位插入点')
blocks = (light('100 410 150', '255 242 224 220', 520, 'fill_door_room')
          + light('676 -500 150', '255 238 214 200', 460, 'fill_door_corr'))
open(dst, 'w', encoding='utf-8').write(text[:idx + 1] + blocks + text[idx + 1:])
print('已插入补光灯 2 盏 -> ' + dst)
