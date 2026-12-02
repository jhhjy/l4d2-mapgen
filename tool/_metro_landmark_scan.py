# -*- coding: utf-8 -*-
# 用途：按实体块（花括号配对）解析 metro 三关的 info_landmark 和 trigger_once
# 为什么不用「找 classname 后 N 行取字段」：那样必然跨实体边界，之前已经翻过三次车。
# 这里先切出完整的 entity { ... } 块，再在块内取字段，不会读串。
import os
import re

VMF_DIR = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign"
FILES = ["metro_c1.vmf", "metro_c2.vmf", "metro_c3.vmf"]


def entity_blocks(text):
    """切出所有 entity { ... } 块（按花括号深度配对）"""
    blocks = []
    for m in re.finditer(r'entity\s*\{', text):
        start = m.end() - 1  # 指向 '{'
        depth = 0
        for i in range(start, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    blocks.append(text[start:i + 1])
                    break
    return blocks


for fn in FILES:
    path = os.path.join(VMF_DIR, fn)
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()

    blocks = entity_blocks(text)
    landmarks = []
    triggers = []
    for b in blocks:
        cn = re.search(r'"classname"\s+"([^"]+)"', b)
        if not cn:
            continue
        cls = cn.group(1)
        tn = re.search(r'"targetname"\s+"([^"]+)"', b)
        org = re.search(r'"origin"\s+"([^"]+)"', b)
        if cls == 'info_landmark':
            landmarks.append((tn.group(1) if tn else '(无名)',
                              org.group(1) if org else '(无)'))
        elif cls == 'trigger_once':
            outs = re.findall(r'"OnStartTouch"\s+"([^"]*)"', b)
            triggers.append((tn.group(1) if tn else '(无名)',
                             org.group(1) if org else '(无)',
                             outs))

    print('=== %s  实体块 %d 个' % (fn, len(blocks)))
    print('  info_landmark:')
    for t, o in landmarks:
        print('    %-24s @ %s' % (t, o))
    print('  trigger_once:')
    for t, o, outs in triggers:
        print('    %-24s @ %-32s OnStartTouch -> %s' % (t, o, (' | '.join(outs) if outs else '(无连接)')))
