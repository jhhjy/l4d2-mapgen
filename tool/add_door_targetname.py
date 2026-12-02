# -*- coding: utf-8 -*-
# 用途：给每关所有 func_door_rotating 补 targetname（默认 checkpoint_door），
#      让脚本 / 机关能引用这扇门。
#
# 为什么重写（旧版两处硬假设）：
#   1) 旧版用 data.find(CLS_LINE) 只处理第一个 func_door_rotating，多于一个就漏改
#   2) 旧版用 seg_end = data.find(b"\tsolid", pos) 判断字段区结束，硬编码 tab 缩进；
#      若改成空格缩进会找不到，退化成 pos+800，可能跨进下一个实体
#
# 新版做法：按 entity 花括号配对切块，逐块判断 classname 与 targetname，缺则插一行。
#
# 安全约束：
#   - 字节级插入，纯 LF、无 BOM，不整文件重写
#   - 天然幂等：块内已有 targetname 就不插，重复跑不会插第二遍
#   - 支持 --dry-run：只统计将插几处，一个字节都不写
#
# 用法：
#   python tool\add_door_targetname.py --dry-run
#   python tool\add_door_targetname.py

import os
import re
import sys

VMF_DIR = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign"
FILES = ["skyscraper_c1.vmf", "skyscraper_c2.vmf", "skyscraper_c3.vmf"]
TARGET_NAME = b'checkpoint_door'
CLS = b'func_door_rotating'


def entity_spans(data):
    """按 entity 关键字 + 花括号配对，返回每个实体的 (start, end) 字节偏移。"""
    spans = []
    for m in re.finditer(rb'entity\s*\{', data):
        start = m.start()
        depth = 0
        i = m.end() - 1          # 指向第一个 '{'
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
    """在单个实体块内取某个键的值（字节串）。"""
    m = re.search(rb'"' + key + rb'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def main():
    # --dry-run：只统计不写盘
    dry = '--dry-run' in sys.argv

    for fn in FILES:
        path = os.path.join(VMF_DIR, fn)
        with open(path, 'rb') as f:
            data = f.read()
        before = len(data)

        inserts = []          # (插入偏移, 插入的字节片段)
        total_doors = 0
        already = 0

        for start, end in entity_spans(data):
            block = data[start:end]
            if field(block, b'classname') != CLS:
                continue
            total_doors += 1
            # 已经有 targetname 就跳过，保证幂等
            if field(block, b'targetname') is not None:
                already += 1
                continue
            # 定位块内 classname 那一行，插在它的行尾之后
            rel = block.find(b'"classname" "' + CLS + b'"')
            if rel < 0:
                continue
            nl = block.find(b'\n', rel)
            if nl < 0:
                continue
            inserts.append((start + nl + 1, b'\t"targetname" "' + TARGET_NAME + b'"\n'))

        note = "%s: func_door_rotating %d 个，已有名字 %d 个，待插入 %d 个" % (
            fn, total_doors, already, len(inserts))

        if not inserts:
            print(note + " -> 不需要改")
            continue

        if dry:
            print(note + " [DRY]，文件保持 %d B 不变" % before)
            continue

        # 倒序插入，避免前面的改动影响后面记录的偏移
        for idx, ins in sorted(inserts, reverse=True):
            data = data[:idx] + ins + data[idx:]

        with open(path, 'wb') as f:
            f.write(data)
        print(note + " -> %d -> %d B (%+d)" % (before, len(data), len(data) - before))


if __name__ == '__main__':
    main()
