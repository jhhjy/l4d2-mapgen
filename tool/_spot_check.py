"""点位空闲检查：读 .vmf，用 world brush 的 point_inside 判断某个坐标是否被墙占住。

用法：
    python _spot_check.py --band 4564 4648 --x 1600 2500
    python _spot_check.py --point 2432 2732 8

为什么需要它：发电机按钮是 96×84 的实体 brush，必须整块落在空地上；
以前直接把按钮 x 一挪就可能挪进墙里（编译不报错，进游戏人走不过去）。
"""
import argparse

from srctools import Vec
import srctools.vmf as V

VMF_PATH = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"


def load():
    vmf = V.VMF.parse(VMF_PATH)
    # 只取 world brush（实体自带的 brush 不算障碍：trigger 本来就能穿）
    return vmf, list(vmf.brushes)


def blocked(brushes, x, y, z):
    pt = Vec(x, y, z)
    return any(b.point_inside(pt) for b in brushes)


def box_free(brushes, x0, x1, y0, y1, zs):
    """粗查整块矩形：四角 + 中心 + 若干采样点，任一被占即算不空闲。"""
    xs = [x0, (x0 + x1) / 2, x1]
    ys = [y0, (y0 + y1) / 2, y1]
    for z in zs:
        for x in xs:
            for y in ys:
                if blocked(brushes, x, y, z):
                    return False
    return True


def free_intervals(brushes, y0, y1, xmin, xmax, zs=(8, 80), step=8):
    """沿 x 扫描，返回 [start, end] 形式的空闲区间。"""
    res = []
    start = None
    x = xmin
    while x <= xmax:
        ok = box_free(brushes, x - 4, x + 4, y0, y1, zs)
        if ok and start is None:
            start = x
        elif not ok and start is not None:
            res.append((start, x - step))
            start = None
        x += step
    if start is not None:
        res.append((start, xmax))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--band", nargs=2, type=float, metavar=("Y0", "Y1"))
    ap.add_argument("--x", nargs=2, type=float, default=[1600, 2520], metavar=("X0", "X1"))
    ap.add_argument("--point", nargs=3, type=float, metavar=("X", "Y", "Z"))
    ap.add_argument("--box", nargs=4, type=float, metavar=("X0", "Y0", "X1", "Y1"))
    args = ap.parse_args()

    vmf, brushes = load()
    print(f"world brushes = {len(brushes)}")

    if args.point:
        x, y, z = args.point
        print(f"point ({x},{y},{z}) blocked = {blocked(brushes, x, y, z)}")
    if args.box:
        x0, y0, x1, y1 = args.box
        print(f"box ({x0},{y0})-({x1},{y1}) free = {box_free(brushes, x0, x1, y0, y1, (8, 80))}")
    if args.band:
        y0, y1 = args.band
        xmin, xmax = args.x
        for s, e in free_intervals(brushes, y0, y1, xmin, xmax):
            if e - s >= 96:
                print(f"free x {s:.0f} .. {e:.0f}   (宽 {e - s:.0f})")


if __name__ == "__main__":
    main()
