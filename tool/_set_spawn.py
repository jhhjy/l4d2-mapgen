# -*- coding: utf-8 -*-
"""只改目标点实体的 origin/angles，不触碰 worldspawn/brush，避免 brush model 编号变化。"""
import re
import sys
from pathlib import Path

from _entity_edit import find_entities


def set_first(block: str, key: str, value: str) -> str:
    """替换块里第一个 key 的键值；不存在则追加到第一个 { 后。"""
    pat = re.compile(r'(?m)^(\s*)"' + re.escape(key) + r'"\s+"[^"]*"')
    if pat.search(block):
        return pat.sub(lambda m: m.group(1) + f'"{key}" "{value}"', block, count=1)
    # 没有该键时，插到实体第一个大括号后
    return re.sub(r'(?m)^(\s*)\{\s*$', lambda m: m.group(1) + '{\n' + m.group(1) + f'\t"{key}" "{value}"', block, count=1)


def main():
    if len(sys.argv) < 4:
        raise SystemExit('usage: python _set_spawn.py <in.vmf> <out.vmf> <targetname-or-classname> x y z [pitch yaw roll]')
    src, dst, target = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    coords = sys.argv[4:7]
    origin = ' '.join(coords) if len(coords) == 3 else None
    angles = ' '.join(sys.argv[7:10]) if len(sys.argv) >= 10 else '0 64.9 0'
    text = src.read_text(encoding='utf-8', errors='ignore')
    out = []
    pos = 0
    changed = 0
    for start, end, block in find_entities(text):
        # 把实体前面的原始内容原样保留
        out.append(text[pos:start])
        if f'"targetname" "{target}"' in block or f'"classname" "{target}"' in block:
            if origin:
                block = set_first(block, 'origin', origin)
                # 默认朝向灯塔方向；pitch 0，yaw 64.9，roll 0
                block = set_first(block, 'angles', angles)
            changed += 1
        out.append(block)
        pos = end
    out.append(text[pos:])
    dst.write_text(''.join(out), encoding='utf-8', newline='')
    print(f'changed={changed} origin={origin}')


if __name__ == '__main__':
    main()
