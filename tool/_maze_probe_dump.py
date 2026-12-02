# -*- coding: utf-8 -*-
# 用途：把 maze_alone.vmf 里指定 targetname 的 point_servercommand 实体块原文打出来，
#      看它挂的 outputs 到底执行了什么命令（怀疑有 setpos 0 0 0 把玩家钉在原点）。
# 只读，不改文件。

import re

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
WANTED = ['maze_probe', 'maze_spawn_probe', 'maze_exit_cmd', 'maze_panic_cmd']


def entity_spans(data):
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

    for start, end in entity_spans(data):
        block = data[start:end]
        name = field(block, b'targetname')
        if name in WANTED:
            print('=' * 70)
            print('L%d  targetname=%s  (%d B)' % (start, name, end - start))
            print('=' * 70)
            text = block.decode('utf-8', 'replace')
            # 缩进整理，方便看
            for line in text.splitlines():
                print('  ' + line.rstrip())
            print('')


if __name__ == '__main__':
    main()
