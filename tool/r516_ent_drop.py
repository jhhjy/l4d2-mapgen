# -*- coding: utf-8 -*-
"""R516：不经 srctools，直接改 BSP 实体块（原地等长版，零结构改动）。

两条历史教训：
1. srctools 的 BSP.save() 读不动本机 L4D2 v21 的 static prop 表（.props 直接抛
   struct.error），重写文件时很可能把静态道具表带歪 → 用它做二分，结论不可信。
2. 「把新实体块追加到文件尾、只改 lump0 指针」这个做法在 v21 上同样没被证明安全：
   对照组 all15_maze_c1 做了最小实体处理后也崩（2026-12-11 12:43 实测）。

本版改成「原地等长替换」：
  删掉的实体块不是删走，而是整块替换成等字节数的空白（空格 + 原有换行）。
  BSP 里实体块就是纯文本，块之间的空白会被解析器跳过，所以图照样能读，
  而 lump0 的 offset/length、其它 63 个 lump、文件总长度全部一个字节不变。
  这样任何「崩/不崩」的差异都只能来自实体内容本身，不可能是改文件改坏的。

用法：
  py -3 tool\\r516_ent_drop.py --bsp <源.bsp> --out <出.bsp> --drop-class weapon_gascan
  py -3 tool\\r516_ent_drop.py --bsp <源.bsp> --out <出.bsp> --only-class info_player_start,worldspawn
  py -3 tool\\r516_ent_drop.py --bsp <源.bsp> --out <出.bsp> --drop-armory
输出：
  ENT_PAD_OK=1 before=... after=... bytes=... same_len=True
"""
from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from pathlib import Path

LUMP_ENTS = 0


def read_lumps(raw: bytes):
    """返回 64 个 lump 的 (offset, length, version, uncompressed)。"""
    return [struct.unpack_from('<iiii', raw, 12 + i * 16) for i in range(64)]


def split_blocks(text: str):
    """按花括号深度切实体块；返回 [(classname, 原始文本)]，块外空白不参与。"""
    blocks = []
    depth = 0
    buf = []
    cls = ''
    for line in text.splitlines(keepends=True):
        s = line.strip()
        if s == '{':
            if depth == 0:
                buf = [line]
            depth += 1
            continue
        if s == '}':
            depth -= 1
            buf.append(line)
            if depth == 0 and buf:
                blocks.append((cls, ''.join(buf)))
                buf = []
                cls = ''
            continue
        if depth > 0:
            buf.append(line)
            if s.lower().startswith('"classname"') and s.count('"') >= 4:
                cls = s.split('"')[3]
    return blocks


def pad_same_len(block: str) -> str:
    """把实体块替换成等字节数空白：非换行字符变空格，换行原样保留。"""
    out = []
    for ch in block:
        out.append('\n' if ch == '\n' else ' ')
    return ''.join(out)


def main() -> int:
    """原地等长替换被删的实体块，文件长度与 lump 表完全不变。"""
    ap = argparse.ArgumentParser()
    ap.add_argument('--bsp', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--drop-class', action='append', default=[])
    ap.add_argument('--drop-armory', action='store_true',
                    help='删军火库三件套：point_template + env_entity_maker + 全部非 _spawn 的 weapon_*')
    ap.add_argument('--only-class', action='append', default=[])
    args = ap.parse_args()

    raw = Path(args.bsp).read_bytes()
    if raw[:4] != b'VBSP':
        raise SystemExit('不是 VBSP')
    hdr = read_lumps(raw)
    e_off, e_len = hdr[LUMP_ENTS][0], hdr[LUMP_ENTS][1]
    text = raw[e_off:e_off + e_len].decode('latin1')
    blocks = split_blocks(text)
    n_before = len(blocks)

    drop = set(args.drop_class)
    if args.drop_armory:
        for cls, _t in blocks:
            if cls in ('point_template', 'env_entity_maker'):
                drop.add(cls)
        drop |= {cls for cls, _t in blocks if cls.startswith('weapon_') and not cls.endswith('_spawn')}

    allow = None
    if args.only_class:
        allow = set()
        for item in args.only_class:
            allow |= {x.strip() for x in item.split(',') if x.strip()}
        allow.add('worldspawn')

    # 逐块决定保留还是打空白；打空白必须等长
    parts = []
    kept = 0
    dropped_cls = {}
    for cls, t in blocks:
        keep = (cls not in drop) if allow is None else (cls in allow)
        if keep:
            parts.append(t)
            kept += 1
        else:
            parts.append(pad_same_len(t))
            dropped_cls[cls] = dropped_cls.get(cls, 0) + 1

    # 块与块之间的空白原样保留：把原文本按块切回去
    new_parts = []
    cursor = 0
    for (cls, t), rep in zip(blocks, parts):
        idx = text.find(t, cursor)
        new_parts.append(text[cursor:idx])
        new_parts.append(rep)
        cursor = idx + len(t)
    new_parts.append(text[cursor:])
    new_text = ''.join(new_parts)

    if len(new_text) != len(text):
        raise SystemExit(f'等长校验失败：{len(text)} -> {len(new_text)}')

    out = bytearray(raw)
    out[e_off:e_off + e_len] = new_text.encode('latin1')

    # 自检：长度与 lump 表必须完全不变（这就是「没改结构」的证据）
    same_len = len(out) == len(raw)
    if not same_len:
        raise SystemExit('文件长度被改动，拒绝写出')

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_bytes(bytes(out))
    print(f'ENT_PAD_OK=1 before={n_before} after={kept} bytes={len(out)} same_len={same_len} '
          f'sha256={hashlib.sha256(bytes(out)).hexdigest().upper()}')
    for cls, n in sorted(dropped_cls.items(), key=lambda x: -x[1]):
        print(f'  blanked={n}  {cls}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
