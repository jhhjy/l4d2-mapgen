# -*- coding: utf-8 -*-
# 用途：给 maze_alone.vmf 的 maze_boot_lock（logic_auto）追加一条 OnMapSpawn 连接，
#      让 maze_spawn_probe 在地图加载时自动执行 getpos，把玩家真实坐标打进 console。
# 为什么要这么做：p 键两次都没送达，按键注入在本机不稳定；地图自带的 point_servercommand
#      可以在 OnMapSpawn 时直接跑控制台命令，完全不依赖键盘。
# 做法：字节级替换（VMF 是纯 LF、无 BOM，绝不能用 WriteAllLines 否则会变 CRLF 膨胀）。
#      VMF 的 connections 条目字段分隔符是 0x1B (ESC)，不是空格或逗号。

import os
import shutil
import sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
ESC = b'\x1b'
ANCHOR = b'"OnMapSpawn" "maze_exit_door' + ESC + b'Close' + ESC + ESC + b'0' + ESC + b'-1"'
NEWLINE = b'\t\t"OnMapSpawn" "maze_spawn_probe' + ESC + b'Command' + ESC + b'getpos' + ESC + b'0' + ESC + b'-1"\n'
MARKER = b'"OnMapSpawn" "maze_spawn_probe'


def main():
    with open(VMF, 'rb') as f:
        data = f.read()

    if MARKER in data:
        print('已经存在 getpos 探针连接，跳过（幂等）')
        return 0

    pos = data.find(ANCHOR)
    if pos < 0:
        print('没找到锚点，放弃修改，不做任何写入')
        return 1

    # 锚点所在行的结尾（换行位置）
    line_end = data.find(b'\n', pos)
    if line_end < 0:
        print('锚点后没有换行，格式异常，放弃')
        return 1

    insert_at = line_end + 1
    new_data = data[:insert_at] + NEWLINE + data[insert_at:]

    # 备份（带时间戳，不覆盖历史备份）
    stamp = '20261119-getposprobe'
    bak = VMF + '.bak-' + stamp
    if not os.path.exists(bak):
        shutil.copy2(VMF, bak)
        print('备份 -> %s (%d B)' % (bak, os.path.getsize(bak)))

    with open(VMF, 'wb') as f:
        f.write(new_data)

    print('原大小 %d B -> 新大小 %d B（增量 %d，插入字节 %d）' % (
        len(data), len(new_data), len(new_data) - len(data), len(NEWLINE)))
    if len(new_data) - len(data) != len(NEWLINE):
        print('增量不符，请人工复核')
        return 1

    # 复核：锚点行之后紧跟新行
    after = new_data[insert_at:insert_at + 80]
    print('插入后紧随内容: %r' % after[:60])
    return 0


if __name__ == '__main__':
    sys.exit(main())
