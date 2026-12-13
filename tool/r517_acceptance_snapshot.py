# -*- coding: utf-8 -*-
# ============================================================================
# r517 验收快照脚本（只读，可重复运行 / 幂等）
# 用途：为「验收第 6 条幂等」「第 7 条不覆盖现役」留证据。
#   采集三类目录的每个文件：相对路径 / 字节数 / sha256 / LastWriteTime，落 JSON。
#   - ACTIVE_GEN：现役生成器 loose（只读，验收要求优化前后不变）
#   - ACTIVE_GAME：游戏部署侧 coord2map（只读，验收要求不动）
#   - TEX_OPT：本次优化产物（D，供两次运行比对 0 差异）
# 不写这些目录内的任何文件，只在 tex_opt 旁落快照 JSON。
# 用法：py -3 tool\r517_acceptance_snapshot.py --name A
# ============================================================================
import os
import json
import hashlib
import argparse

ACTIVE_GEN = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\generated'
ACTIVE_GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map'
TEX_OPT = r'D:\L4D2_Work\_r517\tex_opt'


def walk(root):
    """递归采集目录下所有文件的指纹（只读）。"""
    out = {}
    if not os.path.exists(root):
        return out
    for dp, _, files in os.walk(root):
        for f in files:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root)
            raw = open(p, 'rb').read()
            out[rel.replace('\\', '/')] = {
                'bytes': len(raw),
                'sha256': hashlib.sha256(raw).hexdigest(),
                'mtime': os.path.getmtime(p),
            }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True, help='快照名 A/B，用于幂等比对')
    args = ap.parse_args()

    snap = {
        'active_gen': walk(ACTIVE_GEN),
        'active_game_coord2map': walk(ACTIVE_GAME),
        'tex_opt': walk(TEX_OPT),
    }
    out = os.path.join(TEX_OPT, f'snapshot_{args.name}.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)
    print(f'快照 {args.name}: gen={len(snap["active_gen"])} '
          f'game={len(snap["active_game_coord2map"])} texopt={len(snap["tex_opt"])} -> {out}')


if __name__ == '__main__':
    main()
