# -*- coding: utf-8 -*-
"""视线落点辐照度工具（R554）：解决"离灯近 ≠ 看得见的地方有光"。

为什么要有这个工具：
  前一代覆盖判据（可走面 400u 网格 → 最近灯距离）在 pin8 坏版本上也返回 uncovered_600u=0，
  而 pin8 实拍有 15/132 帧 mean<40。说明度量的对象错了：黑帧的成因是"视线落点（墙/地）
  在灯 reach 之外"，不是"机位附近没灯"。

本工具做法（全部离线、只读 VMF，不动任何文件）：
  1. 解析 brush：每个 solid 的每张 face 给出平面 (n, d) 与材质
  2. 空间哈希（XY 512u 网格）+ 2D DDA，射线逐个 solid 做凸多面体裁剪求交（精确，不是 AABB）
  3. 对每个机位×朝向铺 16×9 网格射线，拿到落点 P、法线 N、材质
  4. 估算落点辐照度：太阳（含遮挡）+ 环境 + 全部点光源（距离衰减 + N·L）
  5. 输出 per-shot 的 E 均值，可与实拍 mean 做回归，用来当"黑帧预测器"

用法（模块）：from raycast_irr import *
"""
import math
import re

import numpy as np

SOLID_RE = re.compile(rb'solid\s*\{')
SIDE_RE = re.compile(rb'side\s*\{(.*?)\n\t\}', re.S)


def parse_brushes(path):
    """返回 brushes: list of dict(planes=np.ndarray(k,4), mats=list[str], bbox=(x0,y0,z0,x1,y1,z1))"""
    buf = open(path, "rb").read()
    brushes = []
    for m in SOLID_RE.finditer(buf):
        s = buf.index(b"{", m.start())
        d, i, end = 0, s, len(buf)
        while i < end:
            if buf[i:i + 1] == b"{":
                d += 1
            elif buf[i:i + 1] == b"}":
                d -= 1
                if d == 0:
                    end = i
                    break
            i += 1
        blk = buf[s:end]
        planes, mats, pts_all = [], [], []
        for sm in SIDE_RE.finditer(blk):
            sb = sm.group(1)
            pm = re.search(rb'"plane"\s+"\s*\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)', sb)
            mm = re.search(rb'"material"\s+"([^"]+)"', sb)
            if not pm:
                continue
            p = [np.array([float(x) for x in g.split()]) for g in pm.groups()]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            ln = np.linalg.norm(n)
            if ln < 1e-9:
                continue
            n = n / ln
            planes.append(np.array([n[0], n[1], n[2], float(np.dot(n, p[0]))]))
            mats.append(mm.group(1).decode() if mm else "")
            pts_all += [p[0], p[1], p[2]]
        if len(planes) < 4:
            continue
        P = np.array(planes)
        c = np.mean(np.array(pts_all), axis=0)          # 凸多面体内部点，用来定法线朝向
        # 内部点应满足 n·x <= d：对签名不对的平面整体翻一次
        sign = np.where(P[:, :3] @ c - P[:, 3] > 0, -1.0, 1.0)
        P[:, :3] *= sign[:, None]
        P[:, 3] *= sign
        allp = np.array(pts_all)
        brushes.append({"planes": P, "mats": mats,
                        "bbox": (allp[:, 0].min(), allp[:, 1].min(), allp[:, 2].min(),
                                 allp[:, 0].max(), allp[:, 1].max(), allp[:, 2].max())})
    return brushes


class Grid:
    """XY 平面 512u 网格，accelerate 射线遍历（2D DDA）。"""

    def __init__(self, brushes, cell=512.0):
        self.brushes = brushes
        self.cell = cell
        self.cells = {}
        for bi, b in enumerate(brushes):
            x0, y0, z0, x1, y1, z1 = b["bbox"]
            for cx in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for cy in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                    self.cells.setdefault((cx, cy), []).append(bi)

    def candidates(self, o, dirv, tmax):
        """沿 XY 走格子，返回去重后的 solid 索引列表（保守：多给不少给）。"""
        c = self.cell
        x, y = o[0], o[1]
        dx, dy = dirv[0] * tmax, dirv[1] * tmax
        steps = int(max(abs(dx), abs(dy)) / (c * 0.5)) + 1
        seen, out = set(), []
        for i in range(steps + 1):
            t = i / max(steps, 1)
            cx, cy = int(math.floor((x + dx * t) / c)), int(math.floor((y + dy * t) / c))
            for j in ((cx, cy), (cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if j in seen:
                    continue
                seen.add(j)
                for bi in self.cells.get(j, ()):
                    if bi not in out:
                        out.append(bi)
        return out


def ray_hit(grid, o, dirv, tmax=20000.0):
    """返回 (t, 命中面索引, solid 索引) 或 None。"""
    o = np.asarray(o, float)
    dirv = np.asarray(dirv, float)
    best = None
    for bi in grid.candidates(o, dirv, tmax):
        b = grid.brushes[bi]
        P = b["planes"]
        nd = P[:, :3] @ dirv
        no = P[:, :3] @ o - P[:, 3]
        tn, tf = -1e18, 1e18
        face = -1
        bad = False
        for k in range(len(P)):
            if abs(nd[k]) < 1e-9:
                if no[k] > 1e-6:      # 平行且在面外
                    bad = True
                    break
                continue
            t = -no[k] / nd[k]
            if nd[k] < 0:             # 进入面
                if t > tn:
                    tn, face = t, k
            else:                     # 离开面
                if t < tf:
                    tf = t
        if bad or face < 0 or tn > tf or tn < 1e-4 or tn > tmax:
            continue
        if best is None or tn < best[0]:
            best = (tn, face, bi)
    return best


def dir_from_yaw_pitch(yaw, pitch):
    """Source 角度：yaw 绕 Z 逆时针（度），pitch 上正下负。"""
    y, p = math.radians(yaw), math.radians(pitch)
    cp = math.cos(p)
    return np.array([math.cos(y) * cp, math.sin(y) * cp, math.sin(p)])


def view_rays(cam, yaw, pitch, hfov_half, vfov_half, gw, gh):
    out = []
    for j in range(gh):
        for i in range(gw):
            ax = (i + 0.5) / gw * 2 - 1
            ay = (j + 0.5) / gh * 2 - 1
            yy = yaw + math.degrees(math.atan(ax * math.tan(math.radians(hfov_half))))
            pp = pitch - math.degrees(math.atan(ay * math.tan(math.radians(vfov_half))))
            out.append((yy, pp))
    return out


def parse_lights(path):
    """返回 [(pos(3), color(3,0-1), brightness(0-1), distance or None)]"""
    txt = open(path, "rb").read().decode("utf-8", "replace")
    res = []
    for m in re.finditer(r'\bentity\s*\{', txt):
        s = txt.index("{", m.start())
        d, i = 0, s
        while i < len(txt):
            if txt[i] == "{":
                d += 1
            elif txt[i] == "}":
                d -= 1
                if d == 0:
                    break
            i += 1
        blk = txt[s:i + 1]
        if '"light"' not in blk and '"light_spot"' not in blk:
            continue
        if '"classname" "light"' not in blk and '"classname" "light_spot"' not in blk:
            continue
        o = re.search(r'"origin"\s+"([^"]+)"', blk)
        l = re.search(r'"_light"\s+"([^"]+)"', blk)
        dd = re.search(r'"_distance"\s+"([^"]+)"', blk)
        if not (o and l):
            continue
        ov = [float(x) for x in o.group(1).split()[:3]]
        lv = [float(x) for x in l.group(1).split()[:4]]
        col = np.array(lv[:3]) / 255.0
        bright = (lv[3] if len(lv) > 3 else 200.0) / 255.0
        dist = float(dd.group(1)) if dd else None
        res.append((np.array(ov), col, bright, dist))
    return res


def parse_sun(path):
    """light_environment 的 _light（含 "角度" 的 pitch）"""
    txt = open(path, "rb").read().decode("utf-8", "replace")
    for m in re.finditer(r'\bentity\s*\{', txt):
        s = txt.index("{", m.start())
        d, i = 0, s
        while i < len(txt):
            if txt[i] == "{":
                d += 1
            elif txt[i] == "}":
                d -= 1
                if d == 0:
                    break
            i += 1
        blk = txt[s:i + 1]
        if '"classname" "light_environment"' not in blk:
            continue
        l = re.search(r'"_light"\s+"([^"]+)"', blk)
        a = re.search(r'"angles"\s+"([^"]+)"', blk)
        p = re.search(r'"pitch"\s+"([^"]+)"', blk)
        if not l:
            continue
        lv = [float(x) for x in l.group(1).split()[:4]]
        pitch = float(p.group(1)) if p else (float(a.group(1).split()[0]) if a else -45.0)
        yaw = float(a.group(1).split()[1]) if a else 0.0
        return np.array(lv[:3]) / 255.0, (lv[3] if len(lv) > 3 else 200.0) / 255.0, pitch, yaw
    return None