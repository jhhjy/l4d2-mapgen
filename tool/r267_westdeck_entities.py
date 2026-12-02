# -*- coding: utf-8 -*-
"""R267：列出 maze_c3 西台北侧台阶附近的实体/道具，辅助 BOT 卡点定位。"""
from pathlib import Path
from srctools.vmf import VMF

VMF_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_c3.vmf")
BOX = (1660.0, 1860.0, 1360.0, 1500.0, -8.0, 40.0)


def inside(origin) -> bool:
    """判断点实体是否落在西台入口附近的关注盒内。"""
    x, y, z = origin
    return BOX[0] <= x <= BOX[1] and BOX[2] <= y <= BOX[3] and BOX[4] <= z <= BOX[5]


def main() -> int:
    """打印附近所有带 origin 的实体。"""
    vmf = VMF.parse(VMF_PATH)
    rows = []
    for ent in vmf.entities:
        origin = ent.get("origin")
        if not origin:
            continue
        try:
            vec = [float(v) for v in origin.split()]
        except ValueError:
            continue
        if len(vec) != 3 or not inside(vec):
            continue
        rows.append({
            "classname": ent["classname"],
            "targetname": ent.get("targetname", ""),
            "model": ent.get("model", ""),
            "origin": vec,
            "angles": ent.get("angles", ""),
            "solid": ent.get("solid", ""),
        })
    rows.sort(key=lambda r: (r["classname"], r["origin"][1], r["origin"][0]))
    for row in rows:
        print(row)
    print("COUNT", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
