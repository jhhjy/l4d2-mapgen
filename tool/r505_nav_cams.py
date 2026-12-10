# =====================================================================
# r505_nav_cams.py —— 从 .nav 里挑「有代表性的观察机位」，供实拍脚本用
# =====================================================================
# 为什么需要它：出生点只能看到一小块地板（本轮实测：朝下=地板，朝前=黑），
# 用出生点当唯一机位会把「视野遮挡」误判成「画面全黑」。改成按 NAV 区域
# 抽样：最远点采样保证机位分布到大图各处，朝向取「最远邻居」方向，
# 这样视线顺着走廊走，才看得出雾/光照/材质在纵深上的表现。
#
# 用法：python tool/r505_nav_cams.py <map.nav> [--count 6] [--zoff 58] [--json out.json]
import json
import math
import sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import nav_parser  # noqa: E402


def pick(areas, count):
    """最远点采样：先取最靠角落的区域，然后每轮挑离已选点最远的区域。"""
    usable = [a for a in areas if a["size_x"] > 24 and a["size_y"] > 24 and a["center"]]
    if not usable:
        return []
    # 起点：x+y 最小的区域，保证从地图一角开始铺
    first = min(usable, key=lambda a: a["center"][0] + a["center"][1])
    chosen = [first]
    while len(chosen) < min(count, len(usable)):
        best, best_d = None, -1.0
        for a in usable:
            if any(a["id"] == c["id"] for c in chosen):
                continue
            d = min(
                (a["center"][0] - c["center"][0]) ** 2 + (a["center"][1] - c["center"][1]) ** 2
                for c in chosen
            )
            if d > best_d:
                best, best_d = a, d
        if not best:
            break
        chosen.append(best)
    return chosen


def yaw_to(src, dst):
    """按 Source 约定算朝向：yaw 0 指向 +X，90 指向 +Y。"""
    dx = dst[0] - src[0]
    dy = dst[1] - src[1]
    if abs(dx) < 1e-3 and abs(dy) < 1e-3:
        return 0.0
    deg = math.degrees(math.atan2(dy, dx))
    return round(deg % 360, 1)


def main(argv):
    if len(argv) < 2:
        print("用法: python tool/r505_nav_cams.py <map.nav> [--count N] [--zoff Z] [--json out]")
        return 2
    nav_path = argv[1]
    count, zoff, out = 6, 58.0, None
    for i, a in enumerate(argv):
        if a == "--count":
            count = int(argv[i + 1])
        elif a == "--zoff":
            zoff = float(argv[i + 1])
        elif a == "--json":
            out = argv[i + 1]

    nav = nav_parser.parse_nav(nav_path)
    areas = nav["areas"]
    by_id = {a["id"]: a for a in areas}
    chosen = pick(areas, count)

    shots = []
    dirs = (("north", 90.0), ("east", 0.0), ("south", 270.0), ("west", 180.0))
    for a in chosen:
        # 朝向：挑「同方向能连着走最远」的那条，才有长视线去看雾和纵深。
        # 迷宫是 825 单位的大格，直线一串往往能连出几千单位，正好跨过 fogstart。
        best_yaw, best_len, best_kind = 0.0, 0, "none"
        for dname, yaw in dirs:
            nid_list = a["connect"][dname]
            if not nid_list:
                continue
            cur = by_id.get(nid_list[0])
            steps = 1
            prev = a["id"]
            while cur is not None and steps < 40:
                # 顺着同一方向继续走，避免来回打转
                nxt = None
                for cand in cur["connect"][dname]:
                    if cand != prev and cand in by_id:
                        nxt = by_id[cand]
                        break
                if nxt is None:
                    break
                prev, cur = cur["id"], nxt
                steps += 1
            if steps > best_len:
                best_len, best_yaw, best_kind = steps, yaw, dname
        shots.append({
            "area": a["id"],
            "x": round(a["center"][0], 2),
            "y": round(a["center"][1], 2),
            "z": round(a["center"][2] + zoff, 2),
            "yaw": best_yaw,
            "pitch": -3.0,
            "rule": best_kind,
            "chain": best_len,
            "size": [round(a["size_x"], 1), round(a["size_y"], 1)],
            "links": sum(len(a["connect"][d]) for d in ("north", "east", "south", "west")),
        })

    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(shots, f, ensure_ascii=False, indent=1)
    print(json.dumps(shots, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
