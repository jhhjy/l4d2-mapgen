# =====================================================================
# tool/fix_bsp_gamelump_offsets.py —— 修正 BSP 内 game lump 的绝对偏移
# =====================================================================
# 现象（R516 定案）：
#   我们构建链里的 HDR 补齐会重排所有 lump，lump 表已重算，但 game lump
#   （lump 35 里的 prps/prpd）内部条目的 fileofs 还是重排前的绝对偏移，
#   于是引擎按旧偏移去读静态道具模型名，读到的是 lightmap 字节，
#   模型名解析成空串 -> CModelLoader::FindModel: NULL name -> 一进图就 Sys_Error。
#   实测 15/15 图偏移都错了（60 万～190 万字节），修好后 c1/c2 均能正常进图。
#
# 用法：
#   py -3 tool/fix_bsp_gamelump_offsets.py --check <bsp>        # 只检查，打印是否一致
#   py -3 tool/fix_bsp_gamelump_offsets.py --apply <bsp> <out>  # 修正并另存
# 说明：game lump 的数据区紧跟在条目表之后，按条目长度顺次推算真实位置即可。
# =====================================================================
from __future__ import annotations

import struct
import sys
from pathlib import Path

LUMP_TABLE_OFFSET = 12
LUMP_GAME = 35


def fix(raw: bytearray, dry_run: bool) -> dict:
    """返回 {entries, patched, shifts, end}；dry_run 为真时不写入。"""
    if raw[:4] != b'VBSP':
        raise SystemExit('不是 VBSP 文件')
    table_pos = LUMP_TABLE_OFFSET + LUMP_GAME * 16
    lump_off, lump_len = struct.unpack_from('<ii', raw, table_pos)
    if lump_off <= 0 or lump_len < 4:
        return {'entries': 0, 'patched': 0, 'shifts': [], 'end': lump_off}
    count = struct.unpack_from('<i', raw, lump_off)[0]
    if count < 0 or count > 16:
        raise SystemExit(f'game lump 条目数异常：{count}')
    cursor = lump_off + 4 + 16 * count  # 条目表之后即数据区
    patched, shifts = 0, []
    for i in range(count):
        pos = lump_off + 4 + 16 * i
        gid = bytes(raw[pos:pos + 4]).decode('latin1')
        old_ofs, length = struct.unpack_from('<ii', raw, pos + 8)
        if old_ofs != cursor:
            shifts.append({'id': gid, 'old': old_ofs, 'new': cursor, 'shift': old_ofs - cursor})
            patched += 1
            if not dry_run:
                struct.pack_into('<i', raw, pos + 8, cursor)
        cursor += length
    if cursor > lump_off + lump_len or cursor > len(raw):
        raise SystemExit(f'game lump 条目越界：{cursor} > {lump_off + lump_len}')
    return {'entries': count, 'patched': patched, 'shifts': shifts, 'end': cursor}


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] not in ('--check', '--apply'):
        print('用法：py -3 tool/fix_bsp_gamelump_offsets.py --check <bsp> | --apply <bsp> <out>')
        return 2
    if args[0] == '--check':
        raw = bytearray(Path(args[1]).read_bytes())
        info = fix(raw, dry_run=True)
        print(f'GAMELUMP_CHECK entries={info["entries"]} patched={info["patched"]} '
              f'consistent={info["patched"] == 0}')
        for s in info['shifts']:
            print(f'   {s["id"]}: {s["old"]} -> {s["new"]} (shift {s["shift"]})')
        return 0 if info['patched'] == 0 else 1
    raw = bytearray(Path(args[1]).read_bytes())
    info = fix(raw, dry_run=False)
    Path(args[2]).write_bytes(bytes(raw))
    print(f'GAMELUMP_FIXED entries={info["entries"]} patched={info["patched"]} end={info["end"]} out={args[2]}')
    for s in info['shifts']:
        print(f'   {s["id"]}: {s["old"]} -> {s["new"]} (shift {s["shift"]})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
