# -*- coding: utf-8 -*-
# 用途：把每关多余的 info_landmark 改名，让同一张图里的三个 landmark 名字各不相同。
#
# 为什么重写（旧版有两处隐患）：
#   1) 旧版注释写「三关各有 2 个同名 checkpoint_landmark」，这个前提已被 DSH 按实体块
#      逐块扫描证伪 —— 实际每关都是 3 个不同名。脚本是在错误假设下写的。
#   2) 旧版用 data.rfind(OLD, 0, opos) 在 origin 前面找最近的 targetname，
#      隐含前提是「targetname 必须排在 origin 之前」。字段顺序一颠倒就会改到上一个实体，
#      只靠 if b"}" in between: skip 兜底，判定不牢。
#
# 新版做法：先按 entity { ... } 花括号配对切出每个实体的字节区间，
#          只在「classname 是 info_landmark 且 origin 精确等于锚点」的那一个块里改 targetname。
#          这样与字段顺序无关，也绝不可能跨实体。
#
# 安全约束：
#   - VMF 是纯 LF、无 BOM，只做字节级替换，不整文件重写
#   - 支持 --dry-run：只打印将要改什么，一个字节都不写
#   - 天然幂等：当前 targetname 不是旧名字就跳过，重复跑不会二次改名
#
# 用法：
#   python tool\rename_extra_landmark.py --dry-run     # 先看会改哪些
#   python tool\rename_extra_landmark.py               # 真正写盘

import os
import re
import sys

VMF_DIR = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign"

# 旧名字（要被替换掉的那个目标名）
OLD_TN = b'checkpoint_landmark'

# 每个任务：(文件名, 该 landmark 的 origin 精确字符串, 新名字)
# origin 值取自 DSH 按实体块扫描的原文，用作唯一定位锚点。
TASKS = [
    ("skyscraper_c1.vmf", b'-1346.2 -1309.97 241',  b'spawn_landmark'),
    ("skyscraper_c2.vmf", b'-2845.4 -260.8 365',    b'exit_landmark'),
    ("skyscraper_c3.vmf", b'-2860.14 -159.57 583',  b'exit_landmark'),
    ("metro_c1.vmf",      b'753.83 1824.87 -768',    b'spawn_landmark'),
    ("metro_c2.vmf",      b'3502.37 3468.6 -768',   b'exit_landmark'),
    ("metro_c3.vmf",      b'-2340.88 -395.37 -768', b'exit_landmark'),
]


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
    # --dry-run：只看不动，用来在真正写盘前做 diff 预览
    dry = '--dry-run' in sys.argv

    for fn, anchor, new_name in TASKS:
        path = os.path.join(VMF_DIR, fn)
        with open(path, 'rb') as f:
            data = f.read()
        before_size = len(data)

        edits = []   # (绝对偏移, 旧片段长度, 新片段)
        for start, end in entity_spans(data):
            block = data[start:end]
            # 只认 info_landmark，别的类一律不看
            if field(block, b'classname') != b'info_landmark':
                continue
            # origin 必须精确等于锚点，这是唯一定位依据
            if field(block, b'origin') != anchor:
                continue
            # 当前 targetname 必须是旧名字；已经是新名字说明改过，直接跳过（幂等）
            if field(block, b'targetname') != OLD_TN:
                print("%s: origin=%s 的 landmark 当前不是 %s，跳过（可能已改过）"
                      % (fn, anchor.decode(), OLD_TN.decode()))
                break
            old_bytes = b'"targetname" "' + OLD_TN + b'"'
            new_bytes = b'"targetname" "' + new_name + b'"'
            idx = block.find(old_bytes)
            if idx < 0:
                print("%s: 块内没找到 targetname 字面，跳过" % fn)
                break
            edits.append((start + idx, len(old_bytes), new_bytes))
            break   # 一个锚点只改一处，改完就退出

        if not edits:
            print("%s: 没有需要改的（锚点 %s 未命中或已改名）" % (fn, anchor.decode()))
            continue

        if dry:
            print("%s: [DRY] %s -> %s（%d 处，文件保持 %d B 不变）"
                  % (fn, OLD_TN.decode(), new_name.decode(), len(edits), before_size))
            continue

        # 倒序应用替换，避免前面的改动影响后面记录的偏移
        for idx, old_len, new_bytes in sorted(edits, reverse=True):
            data = data[:idx] + new_bytes + data[idx + old_len:]

        with open(path, 'wb') as f:
            f.write(data)
        print("%s: %s -> %s，%d -> %d B (%+d)"
              % (fn, OLD_TN.decode(), new_name.decode(), before_size, len(data), len(data) - before_size))


if __name__ == '__main__':
    main()
