# -*- coding: utf-8 -*-
"""R561：整体环境光提亮（pin28）。只改唯一那个 light_environment 的 _ambient/_light。

为什么走这一步
--------------
216 张全量（pin25 底版）整组 mean 94.88，低于判据下限 100；暗的集中在
D4 / D6 两个"大空场"机位（整组 66~88），单帧最暗三张是纯柏油俯视
（26.70 / 35.80 / 36.71）。这些画面里没有墙，补光灯照不到、也没处挂灯，
合适的手段是抬环境光（物理上就是天空散射）。

取值依据
--------
原值 _light 255 222 170 220 / _ambient 130 140 155 92。
这一版把 ambient 抬到 118（+28.3%）、sun 抬到 232（+5.5%），
先抬天光、再微抬太阳，保证暗部抬起来的同时对比度不被抹平。

顺带
----
清掉 1 个编译报错的 prop_static（models/brokenglass_piece.mdl 未编 $staticprop），
vbsp 会报 Error 并丢掉它。

用法
----
python tune_ambient.py <输入vmf> <输出vmf> <ambient亮度> [sun亮度]
"""
import re
import sys

AMB_RE = re.compile(r'^(\s*"_ambient(?:HDR)?"\s*")(\d+ \d+ \d+ )(\d+)("\s*)$')
SUN_RE = re.compile(r'^(\s*"_light(?:HDR)?"\s*")(\d+ \d+ \d+ )(\d+)("\s*)$')


def drop_entity_with_model(lines, model):
    """删掉包含指定 model 的整个 entity 块（花括号配平）。返回(新行表, 删除个数)。"""
    out = []
    kept = 0
    i = 0
    n = len(lines)
    while i < n:
        if lines[i].strip() != 'entity':
            out.append(lines[i])
            i += 1
            continue
        # 从 entity 开始找到配平的大括号
        j = i
        depth = 0
        started = False
        while j < n:
            depth += lines[j].count('{')
            if lines[j].count('{'):
                started = True
            depth -= lines[j].count('}')
            if started and depth <= 0:
                break
            j += 1
        block = lines[i:j + 1]
        if any(model in ln for ln in block):
            kept += 1
            i = j + 1
            continue
        out.extend(block)
        i = j + 1
    return out, kept


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    amb_b = int(sys.argv[3])
    sun_b = int(sys.argv[4]) if len(sys.argv) > 4 else 0

    lines = open(src, 'rb').read().decode('latin-1').split('\n')

    # 找到 light_environment 的行号，只在它后面 20 行内改
    idx = None
    for i, ln in enumerate(lines):
        if ln.strip() == '"classname" "light_environment"':
            idx = i
            break
    if idx is None:
        print('没找到 light_environment')
        return 1

    n_amb = n_sun = 0
    for i in range(idx, min(idx + 20, len(lines))):
        m = AMB_RE.match(lines[i])
        if m:
            lines[i] = '%s%s%d%s' % (m.group(1), m.group(2), amb_b, m.group(4))
            n_amb += 1
            continue
        m = SUN_RE.match(lines[i])
        if m and sun_b:
            lines[i] = '%s%s%d%s' % (m.group(1), m.group(2), sun_b, m.group(4))
            n_sun += 1

    lines, n_rm = drop_entity_with_model(lines, 'models/brokenglass_piece.mdl')

    text = '\n'.join(lines)
    open(dst, 'wb').write(text.encode('latin-1'))
    print('写入 %s' % dst)
    print('ambient 改成 %d（改了 %d 行），sun 改成 %s（改了 %d 行）' % (
        amb_b, n_amb, sun_b if sun_b else '不变', n_sun))
    print('删除 brokenglass prop_static 实体 %d 个' % n_rm)
    print('字节数 %d' % len(text.encode('latin-1')))
    return 0


if __name__ == '__main__':
    sys.exit(main())