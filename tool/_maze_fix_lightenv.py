# -*- coding: utf-8 -*-
"""
用途：给 maze_alone.vmf 的 light_environment 补齐光照参数。

背景（为什么必须补）：
    原实体只有 origin(0 0 300) 与 pitch(-18)，缺 _light / _ambient / _lightHDR 等关键键值。
    后果是 vrad 的日志里 "HDR worldlights 0/8192"、"HDR lightdata 0/0"，
    也就是整张图完全没有 HDR 光照数据；L4D2 默认按 HDR 渲染，
    引擎每次进图都会尝试重算光照（console 里的 Redownloading all lightmaps），
    造成连续三次截图亮度从 130.18 → 30.32 → 212.16 乱跳。

做法：
    在 pitch 那一行后面，按字节插入标准的一组键值。
    VMF 必须是纯 LF、无 BOM，所以全程用二进制读写，不做文本重写。
    HDR 三个通道统一写 "-1 -1 -1 1"，这是 Source 引擎"沿用 LDR 值"的约定写法，
    比硬塞具体数值更安全，不会把 HDR 亮度搞得更怪。

安全措施：
    1) 先自动备份一份 .bak-<日期>-lightenv
    2) 幂等：如果已经存在 "_light" 键就跳过，不重复插入
    3) 插入后核对文件大小增量是否等于插入字节数
    4) 打印插入前后的锚点 repr，便于人工复核
"""

import os
import shutil
import sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
BAK = VMF + ".bak-20261119-lightenv"

# 锚点：light_environment 的 pitch 行（含前面的制表符与后面的换行）
ANCHOR = b'\t"classname" "light_environment"\n\t"origin" "0 0 300"\n\t"pitch" "-18"\n'

# 要插入的键值，顺序与 Hammer 默认写法一致，每行一个制表符缩进
INSERT = (
    b'\t"_light" "255 255 255 200"\n'
    b'\t"_lightHDR" "-1 -1 -1 1"\n'
    b'\t"_lightscaleHDR" "1"\n'
    b'\t"_ambient" "180 200 220 40"\n'
    b'\t"_ambientHDR" "-1 -1 -1 1"\n'
    b'\t"_AmbientScaleHDR" "1"\n'
    b'\t"SunSpreadAngle" "5"\n'
)


def main():
    # 1) 读原始字节
    with open(VMF, "rb") as f:
        data = f.read()
    size_before = len(data)

    # 2) 幂等检查：已经补过就不再动
    if b'"_light" "255 255 255 200"' in data:
        print("已补过 light_environment 光照参数，跳过（幂等）")
        print("当前大小 %d B" % size_before)
        return 0

    # 3) 定位锚点
    pos = data.find(ANCHOR)
    if pos < 0:
        print("找不到锚点，拒绝修改。锚点应为：")
        print(ANCHOR)
        return 2

    # 4) 备份
    if not os.path.exists(BAK):
        shutil.copy2(VMF, BAK)
        print("备份 -> %s (%d B)" % (BAK, os.path.getsize(BAK)))

    # 5) 在锚点末尾插入
    insert_at = pos + len(ANCHOR)
    new_data = data[:insert_at] + INSERT + data[insert_at:]

    # 6) 写出
    with open(VMF, "wb") as f:
        f.write(new_data)

    size_after = os.path.getsize(VMF)
    delta = size_after - size_before
    expect = len(INSERT)

    print("原 %d B -> 新 %d B（增量 %d，预期 %d）%s" % (
        size_before, size_after, delta, expect,
        "  一致" if delta == expect else "  !!! 不一致，请立刻回滚",
    ))
    print("插入后该处原文 repr =")
    print("  " + repr(new_data[insert_at - 120:insert_at + expect + 40]))
    return 0 if delta == expect else 3


if __name__ == "__main__":
    sys.exit(main())
