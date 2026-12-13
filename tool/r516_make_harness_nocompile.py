# -*- coding: utf-8 -*-
"""R516 v2：不编译，直接在 BSP 实体块里加「载入即 nav_generate」的夹具实体。

v1 的致命错误（R516 实测踩到）：
  往文件尾追加的文本里带了 `entity` 关键字 —— 那是 **VMF** 的写法，
  BSP 的 entity lump 是纯 `{ "key" "value" ... }` 块序列，且以 \\0 结尾。
  v1 还把新文本接在 \\0 **之后**，引擎按 C 字符串读 lump，读到 \\0 就停，
  于是夹具实体从未被解析，point_servercommand 永不触发，
  nav_generate 一次都没跑（console 里 gen=0，只有 needs a full nav_analyze）。

v2 做法：
  1. 取原 entity lump，去掉尾部 \\0；
  2. 按 BSP 格式追加 logic_auto + point_servercommand（无 entity 关键字，
     connections 用嵌套块）；
  3. 末尾补回一个 \\0；
  4. 新 lump 追加到文件尾，只改 lump0 的 offset/length，其余 63 个 lump 一字节不动
     （GAME_LUMP 内的绝对 fileofs 因此不失效），并自检。
  5. 自检：新文本里 "entity" 关键字必须为 0，块数必须 +2，花括号配平。

用法：
  py -3 tool\\r516_make_harness_nocompile.py --bsp <正式.bsp> --out <夹具.bsp>
  py -3 tool\\r516_make_harness_nocompile.py --bsp <a.bsp> --out <b.bsp> --command "sv_cheats 1"
输出：
  HARNESS_OK=1 entities_before=... entities_after=... bytes=...
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

LUMP_ENTS = 0

# BSP 实体块格式（R516 v3 实测确认）：
#   ① 没有 entity 关键字；
#   ② 输出（outputs）不是 VMF 的嵌套块，而是**扁平键**，值里用 0x1B(ESC) 分隔
#      target / input / parameter / delay / times。
#      原生例："OnMapSpawn" "maze_exit_trigger\x1bDisable\x1b\x1b0.1\x1b-1"
#   写成嵌套块会让引擎在解析时直接报
#      MapEntity_ParseAllEntities: found } when expecting {
#   然后弹 Engine Error（v2 就是这么崩的）。
ESC = '\x1b'
TPL = '''
{{
"classname" "logic_auto"
"spawnflags" "1"
"hammerid" "90001"
"OnMapSpawn" "dsh_navcmd{esc}Command{esc}{cmd}{esc}0.5{esc}-1"
}}
{{
"classname" "point_servercommand"
"targetname" "dsh_navcmd"
"origin" "0 0 0"
"hammerid" "90002"
}}
'''


def main() -> int:
    """按 BSP 实体块格式追加夹具实体，并把 lump0 重指向新位置。"""
    ap = argparse.ArgumentParser()
    ap.add_argument('--bsp', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--command', default='sv_pausable 0;sv_cheats 1;nav_generate')
    args = ap.parse_args()

    raw = Path(args.bsp).read_bytes()
    if raw[:4] != b'VBSP':
        raise SystemExit('不是 VBSP')
    hdr = [struct.unpack_from('<iiii', raw, 12 + i * 16) for i in range(64)]
    e_off, e_len = hdr[LUMP_ENTS][0], hdr[LUMP_ENTS][1]
    ents = raw[e_off:e_off + e_len]
    n_before = ents.count(b'"classname"')

    # 去掉尾部 NUL（可能不止一个），再拼新块，最后统一补一个 NUL
    body = ents.rstrip(b'\x00')
    if not body.endswith(b'\n'):
        body += b'\n'
    block = TPL.format(cmd=args.command, esc=ESC).lstrip('\n').encode('latin1')
    new_ents = body + block + b'\x00'

    # 自检 1：新增块里不能带 VMF 的 entity 关键字
    # （注意不能检查整段 new_ents：地图里本来就有 env_entity_maker 这类类名）
    if b'entity' in block:
        raise SystemExit('新实体块里出现了 entity 关键字，BSP 格式不接受')

    # 自检 2：块数必须正好 +2
    n_after = new_ents.count(b'"classname"')
    if n_after != n_before + 2:
        raise SystemExit(f'实体数不匹配：{n_before} -> {n_after}')

    # 自检 3：花括号配平
    if new_ents.count(b'{') != new_ents.count(b'}'):
        raise SystemExit('花括号不配平')

    buf = bytearray(raw)
    new_off = len(buf)
    buf.extend(new_ents)
    struct.pack_into('<iiii', buf, 12 + LUMP_ENTS * 16, new_off, len(new_ents), hdr[LUMP_ENTS][2], hdr[LUMP_ENTS][3])

    # 自检 4：除 lump0 外其它 lump 的字节必须完全没变
    changed = []
    for i in range(64):
        if i == LUMP_ENTS:
            continue
        o, l = hdr[i][0], hdr[i][1]
        if o <= 0 or l <= 0:
            continue
        if raw[o:o + l] != bytes(buf)[o:o + l]:
            changed.append(i)
    if changed:
        raise SystemExit(f'其它 lump 被改动：{changed}')

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_bytes(bytes(buf))
    print(f'HARNESS_OK=1 entities_before={n_before} entities_after={n_after} '
          f'bytes={len(buf)} command={args.command!r} out={args.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
