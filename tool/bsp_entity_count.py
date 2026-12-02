# -*- coding: utf-8 -*-
"""
bsp_entity_count.py —— 直接读 BSP 的 entity lump，统计类名与模型数量。

为什么需要它：`prop_static` 在编译时被烘焙进静态道具 lump，BSP 的实体文本里
看不到它们；只有 `prop_physics` / `prop_dynamic` / 点实体留在 entity lump。
所以「道具到底有没有进 BSP」不能靠翻 VMF 猜，得读编译产物。

【L4D2 BSP 头部布局（v21，实测）】
    ident      4B   0x50534256 = "VBSP"
    version    4B   21
    mapRevision 4B  通常 0
    lumps[N]   16B  每项 = fileofs(4) filelen(4) version(4) fourCC(4)
lump[0] 就是 entity lump。注意 mapRevision 占 4 字节，lump 表从偏移 12 开始，
少了这 4 字节会把 lump0 的偏移读成 0（踩过一次，解出 703,632 B 的假长度）。

用法：
  python bsp_entity_count.py a.bsp
  python bsp_entity_count.py a.bsp --model wood_pallet_01 --model plasticcrate01a
"""

import argparse
import collections
import re
import struct
import sys


def read_entities(path):
    """返回 (entity 文本, lump 偏移, lump 长度, 头部信息串)。"""
    d = open(path, "rb").read()
    ident, ver, rev = struct.unpack_from("<iii", d, 0)
    if ident != 0x50534256:
        raise SystemExit(f"不是 BSP 文件：{path}")
    ofs, size = struct.unpack_from("<ii", d, 12)      # 跳过 mapRevision
    txt = d[ofs:ofs + size].decode("latin1")
    return txt, ofs, size, f"ident=VBSP version={ver} mapRevision={rev} 文件 {len(d):,} B"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bsp", help="要统计的 .bsp")
    ap.add_argument("--model", action="append", default=[], help="额外统计某个模型关键词，可多次传")
    ap.add_argument("--top", type=int, default=8, help="类名排行显示条数")
    args = ap.parse_args()

    txt, ofs, size, head = read_entities(args.bsp)
    print(f"{args.bsp}")
    print(f"  {head}")
    print(f"  entity lump: 偏移 {ofs:,}  长度 {size:,} B")

    q = chr(34)
    cls = collections.Counter(re.findall(q + "classname" + q + r"\s+" + q + "([^" + q + "]+)" + q, txt))
    print(f"  实体总数: {sum(cls.values())}")
    for k, v in cls.most_common(args.top):
        print(f"    {k}: {v}")
    # prop_static 会被烘焙掉，正常应显示 0，这里点名提示，避免误判成"道具丢了"
    print(f"  prop_static（已烘焙进静态道具 lump，实体文本里正常为 0）: {cls.get('prop_static', 0)}")

    for m in args.model:
        pat = q + "model" + q + r"\s+" + q + "[^" + q + "]*" + m + r"\.mdl" + q
        print(f"  模型 {m}: {len(re.findall(pat, txt))} 处")
    return 0


if __name__ == "__main__":
    sys.exit(main())
