# -*- coding: utf-8 -*-
"""
make_walk_plan.py —— 从 VMF 实心几何算出"自动走图"的绕行计划

为什么需要它：
  迷宫主线不是一根笔直的空管子。实测主线 x=2432 在 y≈4564~4648 被
  发电机按钮 maze_generator_2（func_button，实体本身是实心的）堵掉，
  右侧 2448~3824 才是通的；再往北 y≈4848 又收窄成 96 宽的闸门口。
  旧脚本只会贴着中线按 W 顶，所以一定撞在按钮上——这不是"脚本不够聪明"，
  是路径本身要在那里换道。

做法：
  1. 以 x=2432 为参考线，沿 y 每 8 单位算一次"含参考点的开口区间"；
  2. 开口够宽就把车道压在参考线上，不够就贴着开口内侧偏 R 个单位的余量；
  3. 把"连续偏离参考线"的 y 段识别成障碍段，在障碍段前后各留 50 单位余量
     做横向换道（E/W），中间走直线（N）；
  4. 输出 maps\\maze_alone.walkplan.json 给 play_maze_walk.ps1 执行。

注意：换道点必须放在障碍段之外，否则横移的起点就落在实体里，
      玩家会被卡住——第一版就是这么错的（换道 y 用了 4568，正好在按钮体内）。
"""

import json
import re

VMF_PATH = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf"
OUT_PATH = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.walkplan.json"

XREF = 2432.0      # 主线参考中线（出生点与出口闸门都在这个 x 上）
CLEAR = 30.0       # 与实体保持的余量：玩家半身 16 + 14 的保险
Z_TEST = 48.0      # 玩家胸口高度，用这个高度判断"挡不挡人"
Y_START = -200.0   # 出生点
Y_END = 5010.0     # 计划终点（再往北由脚本的 exit push 推进触发区）
STEP = 8.0
SHIFT_MARGIN = 50.0


def iter_blocks(text, keyword):
    """按大括号配对切出 VMF 里的 solid / entity 块。"""
    for m in re.finditer(r'(?<![\w])' + keyword + r'\s*\{', text):
        start = m.end() - 1
        depth = 0
        i = start
        while i < len(text):
            ch = text[i]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        yield text[start + 1:i]


def brush_bbox(block):
    """从 side 的 plane 三点式取包围盒（只适用于轴对齐刷子，本图就是）。"""
    pts = []
    for pm in re.finditer(r'"plane"\s*"([^"]+)"', block):
        nums = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', pm.group(1))]
        if len(nums) >= 9:
            pts += [
                (nums[0], nums[1], nums[2]),
                (nums[3], nums[4], nums[5]),
                (nums[6], nums[7], nums[8]),
            ]
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def load_solids():
    """只保留真正挡人的实体：天空刷子和 trigger 都不挡人。"""
    text = open(VMF_PATH, encoding="utf-8", errors="ignore").read()
    solids = []
    for blk in iter_blocks(text, 'solid'):
        if 'toolsskybox' in blk:
            continue
        if 'TOOLSTRIGGER' in blk:
            continue
        bb = brush_bbox(blk)
        if bb:
            solids.append(bb)
    return solids


def make_open_test(solids):
    def open_at(x, y, z=Z_TEST):
        for bb in solids:
            if bb[0] - 1 <= x <= bb[3] + 1 and bb[1] - 1 <= y <= bb[4] + 1 and bb[2] - 1 <= z <= bb[5] + 1:
                return False
        return True
    return open_at


def interval_at(open_at, y):
    """返回 y 处"包含参考线或离它最近"的开口区间 (left, right)。"""
    if open_at(XREF, y):
        cx = XREF
    else:
        cx = None
        for d in range(8, 600, 8):
            if open_at(XREF + d, y):
                cx = XREF + d
                break
            if open_at(XREF - d, y):
                cx = XREF - d
                break
        if cx is None:
            return None
    left = cx
    while open_at(left - 4, y):
        left -= 4
    right = cx
    while open_at(right + 4, y):
        right += 4
    return (left, right)


def lane_at(open_at, y):
    """在 y 处选一条能走的车道 x；不够宽返回 None。"""
    iv = interval_at(open_at, y)
    if iv is None:
        return None
    left, right = iv
    if right - left < 2 * CLEAR + 4:
        return None
    return min(max(XREF, left + CLEAR), right - CLEAR)


def main():
    solids = load_solids()
    open_at = make_open_test(solids)

    lanes = []
    y = Y_START
    while y <= Y_END + 0.01:
        lanes.append((y, lane_at(open_at, y)))
        y += STEP
    print("采样点 %d，其中无解 %d" % (len(lanes), sum(1 for _, v in lanes if v is None)))

    # 把"连续偏离参考线"的 y 段挑出来当障碍段
    obstacles = []
    run = None
    for y, x in lanes:
        off = (x is not None) and abs(x - XREF) > 12
        if off and run is None:
            run = [y, y]
        elif off:
            run[1] = y
        elif run is not None:
            obstacles.append(tuple(run))
            run = None
    if run:
        obstacles.append(tuple(run))
    print("障碍段：", obstacles)

    legs = []
    cursor_y = Y_START
    for (oy0, oy1) in obstacles:
        lane = None
        for y, x in lanes:
            if oy0 <= y <= oy1 and x is not None:
                lane = x
                break
        if lane is None:
            print("!! 障碍段 %s 内没有可用车道，跳过" % ((oy0, oy1),))
            continue

        shift_in = oy0 - SHIFT_MARGIN
        shift_out = oy1 + SHIFT_MARGIN

        # 换道前先确认横移的起点/终点都是空的，安全第一
        if not open_at(XREF, shift_in) or not open_at(lane, shift_in):
            shift_in = oy0 - 12
        if not open_at(XREF, shift_out) or not open_at(lane, shift_out):
            shift_out = oy1 + 12

        legs.append({"dir": "N", "to": [XREF, shift_in]})
        legs.append({"dir": "E" if lane > XREF else "W", "to": [lane, shift_in]})
        legs.append({"dir": "N", "to": [lane, shift_out]})
        legs.append({"dir": "W" if lane > XREF else "E", "to": [XREF, shift_out]})
        cursor_y = shift_out

    legs.append({"dir": "N", "to": [XREF, Y_END]})

    # 合并连续同向的 N 腿（换道点的细小折返没必要单独走一趟）
    merged = []
    for leg in legs:
        if merged and leg["dir"] == "N" and merged[-1]["dir"] == "N":
            merged[-1]["to"] = leg["to"]
            continue
        if merged and leg["dir"] == merged[-1]["dir"] and leg["dir"] in ("E", "W"):
            merged[-1]["to"] = leg["to"]
            continue
        if merged and leg["dir"] == "N" and abs(leg["to"][1] - merged[-1]["to"][1]) < 24:
            merged[-1]["to"] = leg["to"]
            continue
        merged.append(dict(leg))

    print("\n=== walk_plan ===")
    for leg in merged:
        print("  %s -> x=%s  y=%s" % (leg["dir"], leg["to"][0], leg["to"][1]))

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "map": "maze_alone",
                "refX": XREF,
                "clearance": CLEAR,
                "obstacles": [list(o) for o in obstacles],
                "legs": merged,
            },
            f,
            ensure_ascii=False,
            indent=1,
        )
    print("\nwritten:", OUT_PATH)


if __name__ == '__main__':
    main()
