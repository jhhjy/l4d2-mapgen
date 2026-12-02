# -*- coding: utf-8 -*-
"""
用途：把 maze_alone.vmf 的玩家出生点和四个队友站位改到指定坐标。

为什么需要参数化：
    上一版把出生点放到 (2432, 128, 32)（网格第 0 行第 9 列格心），
    玩家确实 active 了，但一直挂在矮墙上「正在被队友救起」，三张截图完全一致、没进展。
    说明那个格子里有障碍物，不该用来当出生点。

    现在改用 probe.cfg 里老脚本一直在用的两个传送点之一：
        bind "m" "setpos 1552 2050 40; setang 0 90 0"
        bind "n" "setpos 1408 2400 40; setang 0 90 0"
    这两个点是之前测试时人工验证过能正常站立的，比继续试格子坐标可靠。

用法：
    python _maze_set_spawn.py 1552 2050 40
"""

import os
import re
import shutil
import sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"


def find_entity_blocks(text):
    """按 entity { ... } 花括号配对切出完整实体块，返回 [(起始偏移, 结束偏移, 块文本)]。

    必须这样切，不能用「找到 classname 再往下数 N 行」——
    那样必然会跨到下一个实体（历史上已经踩过好几次）。
    """
    blocks = []
    for m in re.finditer(r'^entity\s*\{', text, re.MULTILINE):
        start = m.start()
        i = text.index('{', start)
        depth = 0
        j = i
        while j < len(text):
            ch = text[j]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    blocks.append((start, j + 1, text[start:j + 1]))
                    break
            j += 1
    return blocks


def main():
    if len(sys.argv) != 4:
        print("用法: python _maze_set_spawn.py <x> <y> <z>")
        return 2
    px, py, pz = (float(v) for v in sys.argv[1:4])

    with open(VMF, 'r', encoding='utf-8', newline='') as f:
        text = f.read()
    size_before = len(text)

    blocks = find_entity_blocks(text)
    print("实体块总数 %d" % len(blocks))

    # 找出 info_player_start 和所有 info_survivor_position
    edits = []   # [(块起, 块止, 新块文本)]
    for start, end, blk in blocks:
        if '"classname" "info_player_start"' in blk:
            old = re.search(r'"origin"\s+"([^"]+)"', blk)
            print("找到 info_player_start，原 origin = %s" % old.group(1))
            new_blk = re.sub(r'("origin"\s+")[^"]+(")',
                             lambda mm: mm.group(1) + "%g %g %g" % (px, py, pz) + mm.group(2),
                             blk, count=1)
            edits.append((start, end, new_blk))

        elif '"classname" "info_survivor_position"' in blk:
            old = re.search(r'"origin"\s+"([^"]+)"', blk)
            m_order = re.search(r'"Order"\s+"(\d+)"', blk)
            order = int(m_order.group(1)) if m_order else 0
            # 围绕出生点摆四个站位，间距 80，避开正中心避免和玩家重叠
            offsets = {
                1: (-80.0, -40.0),
                2: ( 80.0, -40.0),
                3: (-80.0,  40.0),
                4: ( 80.0,  40.0),
            }
            ox, oy = offsets.get(order, (0.0, 0.0))
            print("找到 info_survivor_position Order=%d，原 origin = %s" % (order, old.group(1)))
            new_blk = re.sub(r'("origin"\s+")[^"]+(")',
                             lambda mm: mm.group(1) + "%g %g %g" % (px + ox, py + oy, pz) + mm.group(2),
                             blk, count=1)
            edits.append((start, end, new_blk))

    if not edits:
        print("!! 没找到出生点实体，放弃")
        return 3

    # 从后往前替换，避免偏移错位
    for start, end, new_blk in sorted(edits, key=lambda t: -t[0]):
        text = text[:start] + new_blk + text[end:]

    # 备份（只在第一次做，保留原始）
    bak = VMF + ".bak-before-spawn-set"
    if not os.path.exists(bak):
        shutil.copy2(VMF, bak)
        print("备份 -> %s (%d B)" % (bak, os.path.getsize(bak)))

    with open(VMF, 'w', encoding='utf-8', newline='') as f:
        f.write(text)

    print("原 %d B -> 新 %d B（差值 %d）" % (size_before, os.path.getsize(VMF), os.path.getsize(VMF) - size_before))
    print("出生点已设为 (%g, %g, %g)" % (px, py, pz))
    return 0


if __name__ == "__main__":
    sys.exit(main())
