# -*- coding: utf-8 -*-
# 用途：在 maze_alone.vmf 里按实体块找出生相关实体，打印它们的 origin / angles / targetname。
# 为什么必须按块：直接「找 classname 后 N 行取 origin」会跨实体边界，已踩过四次。
# 读不到就如实报「没找到」，不猜。

import os
import re

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
KEYS = [b'info_player_start', b'info_survivor_position', b'info_director',
        b'info_landmark', b'info_zombie_spawn', b'point_servercommand',
        b'logic_script', b'func_button', b'func_door', b'logic_relay']


def entity_spans(data):
    """按 entity 关键字 + 花括号配对，返回每个实体的 (start, end)。"""
    spans = []
    for m in re.finditer(rb'entity\s*\{', data):
        start = m.start()
        depth = 0
        i = m.end() - 1
        while i < len(data):
            ch = data[i:i + 1]
            if ch == b'{':
                depth += 1
            elif ch == b'}':
                depth -= 1
                if depth == 0:
                    spans.append((start, i + 1))
                    break
            i += 1
    return spans


def field(block, key):
    m = re.search(rb'"' + key + rb'"\s+"([^"]*)"', block)
    return m.group(1).decode('utf-8', 'replace') if m else None


def main():
    with open(VMF, 'rb') as f:
        data = f.read()
    spans = entity_spans(data)
    print('VMF 大小 %d B，实体块总数 %d' % (len(data), len(spans)))

    counts = {}
    found = []
    for start, end in spans:
        block = data[start:end]
        cls = field(block, b'classname')
        if cls is None:
            continue
        counts[cls] = counts.get(cls, 0) + 1
        if cls.encode('utf-8') in KEYS:
            found.append((start, cls, block))

    print('\n--- 出生/导航/机关相关实体 ---')
    for start, cls, block in found:
        origin = field(block, b'origin')
        angles = field(block, b'angles')
        name = field(block, b'targetname')
        print('L%d  %-26s origin=%s angles=%s targetname=%s' % (
            start, cls, origin, angles, name))

    print('\n--- 相关类计数 ---')
    for k in KEYS:
        k = k.decode('utf-8')
        print('  %-26s %d' % (k, counts.get(k, 0)))

    print('\n--- 全部类计数（前 30）---')
    for k, v in sorted(counts.items(), key=lambda x: -x[1])[:30]:
        print('  %-28s %d' % (k, v))


if __name__ == '__main__':
    main()
