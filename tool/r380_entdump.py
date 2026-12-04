# -*- coding: utf-8 -*-
"""
R380：按类名转储 BSP 实体的**全部键值与输出连线**（只读，不改任何文件）。
与 r367_diag\bsp_ents.py 的区别：
  那个只打 classname/origin/spawnflags，用来找枪找点位；
  本工具要回答「L4D2 换关到底靠什么触发」——必须看到 info_changelevel 的
  targetname / map / landmark，以及 saferoom checkpoint 门的 outputs（OnFullyClosed 等）
  和它指向的目标实体。
用法：
  r380_entdump.py <bsp> <类名关键字> [--max N]
说明：
  类名按「包含」匹配（不区分大小写），可一次看 info_changelevel 与 prop_door_rotating_checkpoint；
  输出按 BSP 实体块原顺序，键值全量打印，便于抓 outputs。
"""
import re
import struct
import sys


def read_entities(bsp_path):
    """读 BSP v21 的实体 lump（lump 0），返回解码后的文本。"""
    with open(bsp_path, 'rb') as f:
        data = f.read()
    if data[0:4] != b'VBSP':
        raise ValueError('不是 BSP 文件（魔数=%r）' % data[0:4])
    version = struct.unpack_from('<i', data, 4)[0]

    def lump0_at(base):
        off, ln = struct.unpack_from('<ii', data, base)
        if 0 < off < len(data) and 0 < ln and off + ln <= len(data) and data[off:off + 1] == b'{':
            return off, ln
        return None

    cand = lump0_at(12) or lump0_at(8)
    if not cand:
        raise ValueError('找不到实体 lump（头结构不符）')
    off, ln = cand
    return version, data[off:off + ln].decode('utf-8', 'replace')


def parse_blocks(text):
    """极简 KV 解析：每个 { ... } 块保持原始键值顺序（输出连线含成对键，不能丢顺序）。"""
    out = []
    for m in re.finditer(r'\{([^{}]*)\}', text):
        pairs = re.findall(r'"([^"]+)"\s+"([^"]*)"', m.group(1))
        if pairs:
            out.append(pairs)
    return out


def main():
    if len(sys.argv) < 3:
        print('用法: r380_entdump.py <bsp> <类名关键字> [--max N]')
        return 2
    bsp = sys.argv[1]
    needle = sys.argv[2].lower()
    max_n = 20
    if '--max' in sys.argv:
        max_n = int(sys.argv[sys.argv.index('--max') + 1])

    version, text = read_entities(bsp)
    blocks = parse_blocks(text)
    hits = [b for b in blocks if any(k == 'classname' and needle in v.lower() for k, v in b)]
    print('BSP_VERSION=%d  ENTITY_BLOCKS=%d  NEEDLE=%s  MATCHED=%d' % (
        version, len(blocks), needle, len(hits)))
    for i, pairs in enumerate(hits[:max_n]):
        print('--- [%d] ---' % i)
        for k, v in pairs:
            print('  %-24s %s' % (k, v))
    if len(hits) > max_n:
        print('... 其余 %d 个未打印（--max 调整）' % (len(hits) - max_n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
