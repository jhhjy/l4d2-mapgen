# -*- coding: utf-8 -*-
"""
用途：把 maze_alone.vmf 的出生点从"门外安全屋"挪进迷宫网格内第一格。

为什么改：
    实测 console 的 status 输出为：
        # 2 1 "怀抱伊蕾娜" ... 00:06 33 3 spawning 30000 loopback
    玩家 state 一直是 spawning，从来没有变成 active。
    同一轮里三条 getpos 全部读到 0 0 0，+setpos 也推不动（玩家没被真正放置，传送自然无效）。
    也就是说 director 找不到可用的生成位置。

    出生点原本在 (2432.0, -200, 32)，落在迷宫网格 y 范围 0~4864 的**外面**，
    虽然那里确实有个入口安全屋（生成器 281-290 行建的），
    但 nav 是 11-18 生成的，很可能没覆盖这块区域，director 就判定这里不可生成。

    改法：把出生点挪到第 0 行第 9 列的格心 (2432.0, 128, 32)。
    该格正是入口 gate 正下方的一格，gate 缺口在 x 2377~2487，
    格心 x=2432 落在缺口中间，通行无阻。
    四个 info_survivor_position 一并挪进同一格内，避免队友被顶到墙里。

安全措施：
    1) 先备份 .bak-20261119-spawnfix
    2) 逐条精确替换，替换前先确认原文只出现一次
    3) 幂等：已经改过就跳过
    4) 改完核对文件大小不变（只换数字，长度必须相等）
"""

import os
import shutil
import sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
BAK = VMF + ".bak-20261119-spawnfix"

# (原文, 新文) 对照表
# 只换坐标数字，不增删字符，所以文件大小必须完全不变
REPLACEMENTS = [
    # 玩家出生点：门外 -> 第 0 行第 9 列格心
    (b'"origin" "2432.0 -200 32"', b'"origin" "2432.0 128 32"'),
    # 四个队友站位：原本散在安全屋里，现在收进同一格的四角，离墙 40 单位以上
    (b'"origin" "2132.0 -300 32"', b'"origin" "2392.0 88 32"'),
    (b'"origin" "2732.0 -300 32"', b'"origin" "2472.0 88 32"'),
    (b'"origin" "2132.0 -100 32"', b'"origin" "2392.0 168 32"'),
    (b'"origin" "2732.0 -100 32"', b'"origin" "2472.0 168 32"'),
]


def main():
    with open(VMF, "rb") as f:
        data = f.read()
    size_before = len(data)

    # 幂等检查
    if b'"origin" "2432.0 128 32"' in data:
        print("出生点已经改过，跳过（幂等）")
        print("当前大小 %d B" % size_before)
        return 0

    if not os.path.exists(BAK):
        shutil.copy2(VMF, BAK)
        print("备份 -> %s (%d B)" % (BAK, os.path.getsize(BAK)))

    for old, new in REPLACEMENTS:
        cnt = data.count(old)
        if cnt != 1:
            print("!! 原文出现 %d 次（预期 1 次），拒绝修改：%s" % (cnt, old))
            return 2
        data = data.replace(old, new)
        print("替换 OK：%s  ->  %s" % (old.decode(), new.decode()))

    with open(VMF, "wb") as f:
        f.write(data)

    size_after = os.path.getsize(VMF)
    print("原 %d B -> 新 %d B（差值 %d，预期 0）%s" % (
        size_before, size_after, size_after - size_before,
        "  一致" if size_after == size_before else "  !!! 长度发生变化，请回滚",
    ))
    return 0 if size_after == size_before else 3


if __name__ == "__main__":
    sys.exit(main())
