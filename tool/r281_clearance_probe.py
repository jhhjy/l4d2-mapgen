# -*- coding: utf-8 -*-
"""R281：VMF 三维净空探针（地面高度图 + 走道净空/带宽剖面）。

为什么写这个工具：
1. 本轮要判断"能不能把 maze_alone 登台梯段向东加宽"，光看 nav 面不够，
   必须知道 x2174 以东每个位置的地面高度和头顶净空；
2. 这个能力对"随机地图生成器"长期有用——生成出来的坡道/走廊应当能自动
   体检"够不够一个人走过去"，而不是每次都靠起游戏跑 BOT。

做法：
- 把每个 brush 当成凸多面体，用它的所有 side 平面（法线朝外、内部满足
  dot(n,p) <= d）做精确的"点是否在实体内"判定，不用包围盒近似；
- 地面高度 = 该 (x,y) 竖直方向从上往下第一个"进入实体"的 z；
- 净空 = 地面之上第一个"进入实体"的 z 减地面；
- 可走带宽 = 在地面 +36 高度向左右逐格外扩，遇到"实体挡住"或"邻格地面
  高差超过台阶阈值"就停下，两侧距离相加。

只读：不写 VMF、不写 BSP、不启动游戏。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r281_clearance.json"

REGION = (2070.0, 2250.0, 1510.0, 1830.0)  # x0,x1,y0,y1（探针作用范围）
Z_TOP = 260.0                              # 竖直扫描上限
STEP_UP = 18.0                             # 可跨越台阶高度
BODY_H = 36.0                              # 带宽测量高度（腰/膝之间）
HEAD_H = 72.0                              # 站立所需净高
EPS = 0.6                                  # 点内判定容差


class ConvexSolid:
    """一个凸 brush：存外法线平面与包围盒，用于快速点内判定。"""

    __slots__ = ("sid", "cls", "planes", "bmin", "bmax", "mats")

    def __init__(self, sid, cls, planes, bmin, bmax, mats):
        self.sid = sid
        self.cls = cls
        self.planes = planes      # [(nx,ny,nz,d)]，内部满足 dot(n,p) <= d
        self.bmin = bmin
        self.bmax = bmax
        self.mats = mats

    def contains(self, x: float, y: float, z: float) -> bool:
        """点是否落在实体内：先用包围盒粗筛，再逐平面精确判定。"""
        if x < self.bmin[0] - EPS or x > self.bmax[0] + EPS:
            return False
        if y < self.bmin[1] - EPS or y > self.bmax[1] + EPS:
            return False
        if z < self.bmin[2] - EPS or z > self.bmax[2] + EPS:
            return False
        for nx, ny, nz, d in self.planes:
            if nx * x + ny * y + nz * z - d > EPS:
                return False
        return True


def build_planes(solid):
    """把 brush 的每个 side 三点转成朝外的单位法线平面。"""
    pts_all = []
    sides = []
    for side in solid.sides:
        p = list(side.planes)
        if len(p) != 3:
            return None
        sides.append((p, side.mat))
        pts_all.extend(p)
    if not sides:
        return None
    # 凸体的包围盒中心一定在体内，用它定法线朝向
    cx = sum(v.x for v in pts_all) / len(pts_all)
    cy = sum(v.y for v in pts_all) / len(pts_all)
    cz = sum(v.z for v in pts_all) / len(pts_all)

    planes = []
    mats = {}
    for p, mat in sides:
        mats[mat] = mats.get(mat, 0) + 1
        a, b, c = p
        ux, uy, uz = b.x - a.x, b.y - a.y, b.z - a.z
        vx, vy, vz = c.x - a.x, c.y - a.y, c.z - a.z
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-9:
            return None
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        d = nx * a.x + ny * a.y + nz * a.z
        if nx * cx + ny * cy + nz * cz - d > 0:
            nx, ny, nz, d = -nx, -ny, -nz, -d
        planes.append((nx, ny, nz, d))
    return planes, mats


def collect(vmf):
    """收集世界刷与实体刷，返回区域内的凸体列表。"""
    solids = []
    raw = [(v.id, "world", v) for v in vmf.brushes]
    for ent in vmf.entities:
        cls = ent["classname"]
        for b in (getattr(ent, "brushes", None) or []):
            raw.append((b.id, cls, b))

    x0, x1, y0, y1 = REGION
    for sid, cls, brush in raw:
        try:
            mn, mx = brush.get_bbox()
        except Exception:
            continue
        if mx.x < x0 - 100 or mn.x > x1 + 100 or mx.y < y0 - 100 or mn.y > y1 + 100:
            continue
        if mx.z < -30 or mn.z > Z_TOP:
            continue
        built = build_planes(brush)
        if built is None:
            continue
        planes, mats = built
        solids.append(ConvexSolid(
            sid, cls, planes,
            (mn.x, mn.y, mn.z), (mx.x, mx.y, mx.z), mats))
    return solids


def top_at(solids, x: float, y: float) -> float:
    """竖直向下扫描，返回该 (x,y) 上最高实体的顶面 z；无实体返回 -999。"""
    z = Z_TOP
    while z >= -16.0:
        for s in solids:
            if s.contains(x, y, z):
                while z + 0.5 <= Z_TOP:
                    if any(s2.contains(x, y, z + 0.5) for s2 in solids):
                        z += 0.5
                    else:
                        break
                return z
        z -= 1.0
    return -999.0


def blocked_at(solids, x: float, y: float, z: float) -> bool:
    """该点是否在任意实体内（用来判断墙/顶）。"""
    return any(s.contains(x, y, z) for s in solids)


def main() -> int:
    """输出地面高度图与中线净空剖面。"""
    vmf = VMF.parse(str(VMF_PATH))
    solids = collect(vmf)
    print(f"solids_in_region={len(solids)}")

    # 1) 地面高度图：x 2070..2250 step 4，y 1520..1820 step 10
    heightmap = []
    xs = [REGION[0] + i * 4.0 for i in range(int((REGION[1] - REGION[0]) / 4) + 1)]
    ys = [1520.0 + i * 10.0 for i in range(31)]
    for y in ys:
        row = []
        for x in xs:
            row.append(round(top_at(solids, x, y), 1))
        heightmap.append({"y": y, "z": row})

    # 2) 中线净空/带宽剖面：沿坡道中线 x=2137.5
    profile = []
    for i in range(int((1810 - 1528) / 4) + 1):
        y = 1528.0 + i * 4.0
        zs = top_at(solids, 2137.5, y)
        if zs <= -900:
            profile.append({"y": y, "floor": None})
            continue
        # 净空：从地面往上找第一个实体
        head = 0.0
        z = zs + 1.0
        while z <= zs + 160.0:
            if blocked_at(solids, 2137.5, y, z):
                break
            head = z - zs
            z += 1.0
        # 带宽：地面 +36 两侧外扩
        def span(direction: int) -> float:
            dist = 0.0
            step = 1.0
            while dist < 80.0:
                xx = 2137.5 + direction * (dist + step)
                if blocked_at(solids, xx, y, zs + BODY_H):
                    break
                fz = top_at(solids, xx, y)
                if fz <= -900 or abs(fz - zs) > STEP_UP:
                    break
                dist += step
            return dist
        west = span(-1)
        east = span(1)
        profile.append({
            "y": y, "floor": round(zs, 1), "headroom": round(head, 1),
            "west": west, "east": east, "width": west + east,
        })

    ok_head = [p for p in profile if p.get("floor") is not None and p["headroom"] >= HEAD_H]
    widths = [p["width"] for p in ok_head]
    payload = {
        "round": "R281",
        "vmf": str(VMF_PATH),
        "region": REGION,
        "solids": len(solids),
        "heightmap_xs": xs,
        "heightmap": heightmap,
        "profile": profile,
        "samples_with_headroom": len(ok_head),
        "width_min": min(widths) if widths else None,
        "width_max": max(widths) if widths else None,
        "width_avg": round(sum(widths) / len(widths), 1) if widths else None,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("== 中线剖面（y, 地面z, 净空, 西, 东, 带宽）==")
    for p in profile:
        if p.get("floor") is None:
            print(f"  y={p['y']:.0f} 无地面")
        else:
            print(f"  y={p['y']:.0f} z={p['floor']:.1f} head={p['headroom']:.0f} "
                  f"W={p['west']:.0f} E={p['east']:.0f} width={p['width']:.0f}")
    print(f"净空达标样本={len(ok_head)} 宽度 min/max/avg="
          f"{payload['width_min']}/{payload['width_max']}/{payload['width_avg']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
