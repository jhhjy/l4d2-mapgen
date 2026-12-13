"""R517 世界包围盒闸门：编译后必查 model0 的 mins/maxs。

背景（踩过的坑）：vbsp 对退化笔刷（三点平面绕向朝里、或顶点不共面）不会直接报错，
而是把 worldmodel 包围盒写成 ±99999。BSP 本身看起来正常、game lump 也 consistent，
但进图立刻 "Host_EndGame: Map coordinate extents are too large!!"，而且是 3 秒内直接退，
日志里只有这一步能看出来。所以把它做成构建链路上的一道硬闸门。

判据（只看"会不会进图崩"，不看美术尺寸）：
  1) 不能是 vbsp 的退化值 ±99999（这是唯一确定的崩图信号）
  2) |mins|、|maxs| 都不得超过 16384（Source 的 MAX_MAP_BOUNDS）
  3) 世界不能是空的（三轴全为 0）
「Z 很薄 / 世界很小」只打 WARN、不判 FAIL——迷宫类是室内多层图，Z 只有 496–512 是正常的，
拿桥类的大跨度去判会把 maze 三关全判失败（R517 实测踩过：c1/c2/c3 被误判 FAIL）。

用法：
  py -3 tool\r517_bsp_extent_check.py <bsp> [<bsp> ...]
"""
import struct
import sys
from pathlib import Path

import srctools.bsp as BSP_MOD

LIMIT = 16384.0          # Source MAX_MAP_BOUNDS
DEGENERATE = 99998.0     # vbsp 退化值 99999，留 1 的余量


def read_model0(path: Path):
    """读 BSP 的 model lump 第一项（world model）的包围盒。

    用 srctools 读：L4D2 的 BSP 版本号是 21，lump 表布局随版本变化，
    自己按 8 + 14*16 硬算会读错（第一版就是这么错的，读出一串垃圾数）。
    """
    bsp = BSP_MOD.BSP(str(path))
    raw = bsp.get_lump(BSP_MOD.BSP_LUMPS.MODELS)
    if len(raw) < 48:
        raise ValueError(f"{path.name}: model lump 长度异常 {len(raw)}")
    mins = struct.unpack_from("<3f", raw, 0)
    maxs = struct.unpack_from("<3f", raw, 12)
    numfaces = struct.unpack_from("<i", raw, 44)[0]
    return mins, maxs, numfaces


def check(path: Path) -> bool:
    mins, maxs, numfaces = read_model0(path)
    bad = []      # 真崩图信号，判 FAIL
    warn = []     # 尺寸偏小之类，只提示
    for i, axis in enumerate("XYZ"):
        lo, hi = mins[i], maxs[i]
        if abs(lo) > DEGENERATE or abs(hi) > DEGENERATE:
            bad.append(f"{axis} 是 vbsp 退化值 {lo:.0f}/{hi:.0f}")
        elif abs(lo) > LIMIT or abs(hi) > LIMIT:
            bad.append(f"{axis} 超出 MAX_MAP_BOUNDS ±{LIMIT:.0f}（{lo:.0f}/{hi:.0f}）")
    # 空世界：三轴包围盒全是 0，说明图里一个面都没进 worldmodel
    if all(abs(mins[i]) < 1.0 and abs(maxs[i]) < 1.0 for i in range(3)):
        bad.append("世界包围盒全 0（没有世界几何）")
    # 尺寸偏小只警告：迷宫/地铁这类室内图本来就不大
    for i, axis in enumerate("XYZ"):
        span = maxs[i] - mins[i]
        if span < 200:
            warn.append(f"{axis} 跨度只有 {span:.0f}u（室内图可能正常）")
    ok = not bad
    print(f"{'OK  ' if ok else 'FAIL'} {path.name:28s} "
          f"mins=({mins[0]:.0f},{mins[1]:.0f},{mins[2]:.0f}) "
          f"maxs=({maxs[0]:.0f},{maxs[1]:.0f},{maxs[2]:.0f}) faces={numfaces}")
    for b in bad:
        print(f"     - FAIL {b}")
    for w in warn:
        print(f"     - WARN {w}")
    return ok


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    all_ok = True
    for arg in sys.argv[1:]:
        p = Path(arg)
        if not p.exists():
            print(f"FAIL 文件不存在: {p}")
            all_ok = False
            continue
        all_ok &= check(p)
    print("EXTENT_CHECK " + ("consistent=True" if all_ok else "consistent=False"))
    sys.exit(0 if all_ok else 1)
