# -*- coding: utf-8 -*-
# 用途：把 maze_alone.vmf 里那条 OnMapSpawn → maze_spawn_probe Command getpos 的
#      delay 字段从 0 改成 3 和 8，拆成两条连接。
# 为什么：OnMapSpawn 触发时玩家实体可能还没被放置，getpos 会返回占位值 0 0 0；
#      延迟 3 秒和 8 秒各打一次，既能拿到 spawn 完成后的真实坐标，又能看出有没有位移。
# 做法：字节级替换（VMF 纯 LF、无 BOM），connections 字段分隔符是 0x1B (ESC)。

import os
import shutil
import sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
ESC = b'\x1b'

# 当前已有的那条（delay=0）
OLD = b'"OnMapSpawn" "maze_spawn_probe' + ESC + b'Command' + ESC + b'getpos' + ESC + b'0' + ESC + b'-1"'
# 替换成两条：delay=3 和 delay=8
NEW = (b'"OnMapSpawn" "maze_spawn_probe' + ESC + b'Command' + ESC + b'getpos' + ESC + b'3' + ESC + b'-1"\n'
       b'\t\t"OnMapSpawn" "maze_spawn_probe' + ESC + b'Command' + ESC + b'getpos' + ESC + b'8' + ESC + b'-1"')

TAG = b'"maze_spawn_probe' + ESC + b'Command' + ESC + b'getpos'


def main():
    with open(VMF, 'rb') as f:
        data = f.read()

    # 幂等：如果已经存在 delay=8 的那条，说明改过了
    if b'getpos' + ESC + b'8' in data:
        print('已经改成延迟版（存在 delay=8 的 getpos），跳过')
        return 0

    n = data.count(TAG)
    print('当前 getpos 连接条数 %d' % n)
    if n != 1:
        print('条数不是 1，情况与预期不同，放弃修改不做写入')
        return 1

    pos = data.find(OLD)
    if pos < 0:
        print('没找到 delay=0 的原始行，放弃')
        return 1

    new_data = data[:pos] + NEW + data[pos + len(OLD):]

    bak = VMF + '.bak-20261119-getposdelay'
    if not os.path.exists(bak):
        shutil.copy2(VMF, bak)
        print('备份 -> %s (%d B)' % (bak, os.path.getsize(bak)))

    with open(VMF, 'wb') as f:
        f.write(new_data)

    print('原 %d B -> 新 %d B（增量 %d，预期 %d）' % (
        len(data), len(new_data), len(new_data) - len(data), len(NEW) - len(OLD)))

    if len(new_data) - len(data) != len(NEW) - len(OLD):
        print('增量不符，需人工复核')
        return 1

    print('复核：替换后该处原文 repr =')
    print('  ' + repr(new_data[pos:pos + len(NEW) + 20]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
