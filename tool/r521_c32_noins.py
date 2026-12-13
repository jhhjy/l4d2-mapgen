# -*- coding: utf-8 -*-
"""对照实验：从 c32 载体图里剔除三处新插刷，生成对照 VMF，
用于判断 BSP 世界包围盒变成 ±99999 是否由这三块刷引起。
"""
import sys, os

SRC = r'D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf'
DST = r'D:\L4D2_Work\_r517\_runs\r521_nav\r521_c32_noins.vmf'
BIDS = (12808, 12815, 12822)


def drop_solid(text, bid):
    """按 solid 内 id 定位，整块删掉该 solid（含内部 side 块）"""
    key = '"id" "%d"' % bid
    i = text.find(key)
    if i < 0:
        return text, False
    start = text.rfind('solid', 0, i)
    if start < 0:
        return text, False
    brace = text.find('{', start)
    depth = 0
    j = brace
    while j < len(text):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                break
        j += 1
    return text[:start] + text[j + 1:], True


def main():
    txt = open(SRC, encoding='utf-8', errors='replace').read()
    ok_all = True
    for b in BIDS:
        txt, ok = drop_solid(txt, b)
        print('剔除 solid %d ->' % b, ok)
        ok_all = ok_all and ok
    if not ok_all:
        sys.exit('有刷没找到，停止')
    open(DST, 'w', encoding='utf-8').write(txt)
    print('已写出', DST, len(txt), 'bytes')


if __name__ == '__main__':
    main()
