# -*- coding: utf-8 -*-
"""
用途：给 maze_alone.vmf 的 maze_boot_lock 再加两条 OnMapSpawn 探针。

为什么加：
    上一轮实测，delay=3 与 delay=8 两次执行 getpos 都拿到 0 0 0，间隔 5 秒数值完全相同。
    这说明问题不是"触发太早、玩家还没 spawn"，而是 getpos 这条命令本身
    在服务端上下文里读不到有效的本地玩家指针。
    为了把两种解释分开，这里换两条互不相干的取证路径：

      路径 A：Command status
        服务端原生命令，会列出每个玩家槽位的连接状态（active / spawning 等）。
        如果玩家确实没被放进世界，这里能看到非 active 的状态。

      路径 B：RunScriptCode + Entities.FindByClass('player')
        走 VScript 实体系统，直接取玩家实体的 GetOrigin()。
        这条路径完全不依赖客户端命令，能拿到引擎里真实的玩家坐标。

    A 与 B 同时打出来，就能判定：
      B 有正常坐标 -> getpos 本身不可用，玩家其实站对了
      B 打出 PZ_NONE -> 世界里根本没有 player 实体，玩家确实没被绽放
      A 显示 spawning/未连接 -> 佐证 B 的结论

写法约束：
    1) VMF 是纯 LF、无 BOM，全程二进制读写，禁止 WriteAllLines
    2) connections 的分隔符是 0x1B（ESC），不是空格
    3) VScript 代码里绝对不能用双引号，否则会破坏 VMF 的 KV 结构，全部用单引号
    4) 幂等：已经存在 'Command status' 或 'PZ ' 就跳过，不重复插入
    5) 插入后核对文件大小增量是否等于插入字节数
"""

import os
import shutil
import sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
BAK = VMF + ".bak-20261119-statusvscript"

# 连接里用的 ESC 分隔符
ESC = b"\x1b"

# 锚点：现有的那两条 getpos 连接，插在它们后面
ANCHOR = (
    b'\t\t"OnMapSpawn" "maze_spawn_probe' + ESC + b'Command' + ESC + b'getpos' + ESC + b'8' + ESC + b'-1"\n'
)

# 要新增的两条连接
# 注意 VScript 部分：只用单引号，不含双引号、不含 ESC
VSCRIPT = (
    b"local p=Entities.FindByClass('player');"
    b"if(p){printl('PZ '+p.GetOrigin().x+' '+p.GetOrigin().y+' '+p.GetOrigin().z)}"
    b"else{printl('PZ_NONE')}"
)

NEW_LINES = (
    b'\t\t"OnMapSpawn" "maze_spawn_probe' + ESC + b'Command' + ESC + b'status' + ESC + b'6' + ESC + b'-1"\n'
    + b'\t\t"OnMapSpawn" "maze_spawn_probe' + ESC + b'RunScriptCode' + ESC + VSCRIPT + ESC + b'6' + ESC + b'-1"\n'
)


def main():
    with open(VMF, "rb") as f:
        data = f.read()
    size_before = len(data)

    # 幂等检查
    if b'Command' + ESC + b'status' in data or b"PZ_NONE" in data:
        print("已加过 status / VScript 探针，跳过（幂等）")
        print("当前大小 %d B" % size_before)
        return 0

    pos = data.find(ANCHOR)
    if pos < 0:
        print("找不到锚点，拒绝修改")
        return 2

    if not os.path.exists(BAK):
        shutil.copy2(VMF, BAK)
        print("备份 -> %s (%d B)" % (BAK, os.path.getsize(BAK)))

    insert_at = pos + len(ANCHOR)
    new_data = data[:insert_at] + NEW_LINES + data[insert_at:]

    with open(VMF, "wb") as f:
        f.write(new_data)

    size_after = os.path.getsize(VMF)
    delta = size_after - size_before
    expect = len(NEW_LINES)

    print("原 %d B -> 新 %d B（增量 %d，预期 %d）%s" % (
        size_before, size_after, delta, expect,
        "  一致" if delta == expect else "  !!! 不一致，请回滚",
    ))
    print("插入处原文 repr =")
    print("  " + repr(new_data[insert_at:insert_at + expect]))
    return 0 if delta == expect else 3


if __name__ == "__main__":
    sys.exit(main())
