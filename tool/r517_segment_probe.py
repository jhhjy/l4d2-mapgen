# -*- coding: utf-8 -*-
"""
r517_segment_probe.py — R517 段级定量射线测量工具（只读 BSP，不写回、不编译、不启游戏）
=====================================================================================

用途：
    输入一张官方战役 BSP 路径，从 BSP 实体取路线锚点（出生点 / 检查点门 / 终局触发或
    直升机撤离点），沿锚点连线把路线切成 entry / mid / exit 三段，在每段内撒采样点，
    用射线实测段宽 width_u、净高 clear_height_u、视距 view_dist_m，并用路径折角三点
    圆拟合给转角半径 turn_radius_u，输出该图所有段的测量 JSON。

测量口径（与 reports/r517_learn_segment_probe.md 一致，不许含糊）：
    坐标系：BSP 世界坐标，X/Y 水平，Z 向上；单位 u，1 u = 2.54 cm = 0.0254 m。
    width_u        ：采样点胸高（路面+40u）沿路线法向左右各投水平射线，命中最近实体
                     墙面为止，左右距离之和即净宽；任一侧打空，该点不计入段内统计。
    clear_height_u ：从路面点+1u 向 +Z 投射线，命中上方朝下实体面即净高；无顶（露天）
                     该点记 unmeasured，不许用无穷大顶替。
    view_dist_m    ：眼高（路面+64u）沿前进方向投水平射线到首个遮挡，距离 u 换算 m；
                     farz 不是几何遮挡，不许用 farz 顶替。
    turn_radius_u  ：锚点顶点三点外接圆拟合（R=abc/4Δ）。【结构性说明】当前路径为
                     锚点连线+三分带、本身近似直线，拟合必然退化，本阶段有效样本=0，
                     CSV 一律 unmeasured；原始拟合仅留 JSON debug_vertex_fit 调试痕迹，
                     真实转角待 T 阶段编译 NAV 后沿真实路径折角拟合。
    seg_type       ：只取 entry | mid | exit。

锚点口径：
    起点 start：info_player_start；缺则 info_survivor_position（targetname 含
        intro / survivor_pos，排除 survival_spawnpoints / scavenge）；再缺记 no_anchor。
    检查点 checkpoints：全部 prop_door_rotating_checkpoint，按投影排在 start→end 之间。
    终点 end：trigger_finale；缺则 targetname 含 heli_rescue / rescue 的实体；再缺用
        最后一个检查点；再缺记 no_anchor。

用法：
    py -3 r517_segment_probe.py <bsp路径> [--out 测量.json] [--logdir jsonl目录]
                                [--view-max 4000] [--width-max 400] [--ch-max 600]

    不带 --out 时测量 JSON 打到 stdout；--logdir 给定时逐点采样日志写
    <logdir>/<图名>_seg.jsonl，便于复核 sample_n。

依赖：srctools 2.7.0、numpy 2.5.4（环境已装；不使用 scipy/shapely/trimesh）。
"""

import argparse
import json
import math
import os
import sys
import time

import numpy as np
from srctools.bsp import BSP

# ---------------------------------------------------------------------------
# 常量与口径
# ---------------------------------------------------------------------------
UNIT_M = 0.0254          # 1 u = 1 inch = 2.54 cm = 0.0254 m（Source 引擎单位）
CELL = 128.0             # 空间网格边长（u），沿用 S11 结构几何批口径

# 被排除的工具材质（不参与实体碰撞/几何判定）；toolsplayerclip / toolsclip 保留为碰撞面
EXCLUDE_MATS = {
    'tools/toolstrigger', 'tools/toolsskybox', 'tools/toolsskybox2d',
    'tools/toolsfog', 'toolshint', 'toolsskip',
    'tools/toolsareaportal', 'tools/toolsblocklight', 'tools/toolsinvisible',
    'tools/toolsnodraw', 'tools/fogvolume', 'tools/climb_versus',
    'tools/wrongway', 'tools/toolsblack', 'tools/toolswhite',
}
KEEP_TOOL_MATS = {'tools/toolsplayerclip', 'tools/toolsclip'}

# 各射线最大长度（u）
WIDTH_MAX = 256.0        # 段宽水平射线最大长度（对齐 S11 结构几何 CW_MAX；超出视为开阔面，不计入）
CH_MAX = 600.0           # 净高 +Z 射线最大长度
VIEW_MAX = 4000.0        # 视距水平射线最大长度
ROAD_MAX = 400.0         # 找路面向下 -Z 射线最大长度

# 采样参数
DENSE_PER_ANCHOR = 20    # 每两个相邻锚点之间细分的密集路径段数


def mat_solid(mat: str) -> bool:
    """判定材质是否为实体面：排除工具材质；playerclip/clip 保留为碰撞体。"""
    m = (mat or '').casefold()
    if m.startswith('tools/'):
        return m in KEEP_TOOL_MATS
    return True


# ---------------------------------------------------------------------------
# 几何装载：BSP 面 → 扇形三角化 → XY 网格 → 射线求交
# ---------------------------------------------------------------------------
class GeoMap:
    """单张 BSP 的三角化几何 + XY 网格 + 轴向/任意水平射线求交（只读）。"""

    def __init__(self, path: str, name: str):
        self.name = name
        t0 = time.time()
        bsp = BSP(path)
        self.load_sec = time.time() - t0
        self.mat_census = {}
        self.excluded_mats = set()
        tris, norms, areas, fidxs, disp, mats = [], [], [], [], [], []
        ti = 0
        for fi, face in enumerate(bsp.faces):
            mat = face.texinfo.mat or ''
            self.mat_census[mat.casefold()] = self.mat_census.get(mat.casefold(), 0) + 1
            if not mat_solid(mat):
                self.excluded_mats.add(mat.casefold())
                continue
            # displacement 面按基础三角近似（与 S11 同口径，报告中注明为近似）
            disp_flag = getattr(face, '_dispinfo_ind', -1) >= 0
            # 由 face.edges 拼出闭合多边形顶点
            verts = [tuple(e.a) for e in face.edges] + [tuple(face.edges[-1].b)]
            verts = np.asarray(verts, dtype=np.float64)
            n = np.asarray(face.plane.normal, dtype=np.float64)
            # Source 面为凸多边形，扇形三角化
            for k in range(1, len(verts) - 1):
                tri = np.stack([verts[0], verts[k], verts[k + 1]])
                tris.append(tri)
                norms.append(n)
                cr = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                areas.append(float(np.linalg.norm(cr) / 2.0))
                fidxs.append(fi)
                disp.append(disp_flag)
                mats.append(mat.casefold())
                ti += 1
        self.tri = np.asarray(tris, dtype=np.float64)
        self.norm = np.asarray(norms, dtype=np.float64)
        self.area = np.asarray(areas, dtype=np.float64)
        self.disp = np.asarray(disp, dtype=bool)
        self.mat = mats
        self.fidx = np.asarray(fidxs, dtype=np.int32)
        self.n_tri = ti
        # 世界包围盒
        mn = self.tri.reshape(-1, 3).min(0)
        mx = self.tri.reshape(-1, 3).max(0)
        self.bbox = (mn, mx)
        self.grid_xy = self._build_grid()

    # ---------- XY 网格：三角形按包围盒落格 ----------
    def _build_grid(self) -> dict:
        grid = {}
        mn, mx = self.bbox
        for i in range(self.n_tri):
            t = self.tri[i]
            ca0 = int(math.floor((t[:, 0].min() - mn[0]) / CELL))
            ca1 = int(math.floor((t[:, 0].max() - mn[0]) / CELL))
            cb0 = int(math.floor((t[:, 1].min() - mn[1]) / CELL))
            cb1 = int(math.floor((t[:, 1].max() - mn[1]) / CELL))
            for ca in range(ca0, ca1 + 1):
                for cb in range(cb0, cb1 + 1):
                    grid.setdefault((ca, cb), []).append(i)
        return grid

    # ---------- 轴向射线（-Z 找路面 / +Z 找顶棚） ----------
    def ray_axis_z(self, origin, sign, max_len, require_normal=None, cell_rad=2):
        """沿 Z 轴（sign=+1 向上 / -1 向下）与三角形平面求交，返回 (t, tri_idx) 或 None。
        require_normal：要求法向 Z 分量满足（>0.9 朝上路面 / <-0.9 朝下顶棚）。
        cell_rad：原点所在格四周扫描半径（格数），避免只查单格漏掉邻格地面。"""
        mn, mx = self.bbox
        cx = int(math.floor((float(origin[0]) - mn[0]) / CELL))
        cy = int(math.floor((float(origin[1]) - mn[1]) / CELL))
        best = None
        seen = set()
        for ddx in range(-cell_rad, cell_rad + 1):
            for ddy in range(-cell_rad, cell_rad + 1):
                for i in self.grid_xy.get((cx + ddx, cy + ddy), ()):
                    if i in seen:
                        continue
                    seen.add(i)
                    if require_normal == 'up' and self.norm[i][2] <= 0.9:
                        continue
                    if require_normal == 'down' and self.norm[i][2] >= -0.9:
                        continue
                    n = self.norm[i]
                    # 射线方向 D = sign*ẑ，平面 n·P=dist → t=(dist-n·O)/(n·D)
                    nd = n[2] * sign
                    if abs(nd) < 1e-6:
                        continue
                    dist = float(np.dot(n, self.tri[i][0]))
                    tval = (dist - float(np.dot(n, origin))) / nd
                    if tval <= 1e-3 or tval > max_len:
                        continue
                    p = origin + np.array([0.0, 0.0, sign * tval])
                    # 2D 投影 XY 做三角形内判定（三次叉积同号）
                    t = self.tri[i]

                    def cross2(o_, a_, b_):
                        return (a_[0] - o_[0]) * (b_[1] - o_[1]) - (a_[1] - o_[1]) * (b_[0] - o_[0])

                    c1 = cross2(p, t[0], t[1])
                    c2 = cross2(p, t[1], t[2])
                    c3 = cross2(p, t[2], t[0])
                    if not ((c1 >= -1e-4 and c2 >= -1e-4 and c3 >= -1e-4) or
                            (c1 <= 1e-4 and c2 <= 1e-4 and c3 <= 1e-4)):
                        continue
                    if best is None or tval < best[0]:
                        best = (float(tval), i)
        return best

    # ---------- 任意水平方向射线：Möller–Trumbore 三角形求交 + XY 网格行进 ----------
    @staticmethod
    def _mt_hit(tri, origin, dir2, max_len):
        """Möller–Trumbore：射线 O + t*D（D 水平，z=0）与三角形求交，返回 t 或 None。"""
        v0, v1, v2 = tri
        e1 = v1 - v0
        e2 = v2 - v0
        d = np.array([dir2[0], dir2[1], 0.0])
        h = np.cross(d, e2)
        a = float(np.dot(e1, h))
        if abs(a) < 1e-8:
            return None
        f = 1.0 / a
        s = origin - v0
        u = f * float(np.dot(s, h))
        if u < -1e-4 or u > 1.0 + 1e-4:
            return None
        q = np.cross(s, e1)
        v = f * float(np.dot(d, q))
        if v < -1e-4 or u + v > 1.0 + 1e-4:
            return None
        tval = f * float(np.dot(e2, q))
        if tval > 1e-3 and tval <= max_len:
            return float(tval)
        return None

    def ray_horizontal(self, origin, dir2, max_len):
        """沿 XY 网格行进的水平射线。
        返回 (best_t, status)：
          status='hit'    命中最近实体面（best_t 为距离）；
          status='capped' 走满 max_len 仍无命中（256u 上限截断，视为开阔面）；
          status='escaped' 在走满前先出世界包围盒（被空域/工具面吞，非开阔）。
        """
        mn, mx = self.bbox
        ox, oy = float(origin[0]), float(origin[1])
        dx, dy = float(dir2[0]), float(dir2[1])
        cx = int(math.floor((ox - mn[0]) / CELL))
        cy = int(math.floor((oy - mn[1]) / CELL))
        t = 0.0
        best = None
        steps = 0
        escaped = False
        while t <= max_len and steps < 4096:
            steps += 1
            for i in self.grid_xy.get((cx, cy), ()):
                tv = self._mt_hit(self.tri[i], origin, dir2, max_len)
                if tv is not None and (best is None or tv < best):
                    best = tv
            # 走到下一个 X / Y 格边界的参数
            if abs(dx) < 1e-9:
                tnx = math.inf
            else:
                bx = (cx + 1 if dx > 0 else cx) * CELL + mn[0]
                tnx = (bx - ox) / dx
            if abs(dy) < 1e-9:
                tny = math.inf
            else:
                by = (cy + 1 if dy > 0 else cy) * CELL + mn[1]
                tny = (by - oy) / dy
            if tnx < tny:
                t, cx = tnx, cx + (1 if dx > 0 else -1)
            else:
                t, cy = tny, cy + (1 if dy > 0 else -1)
            # 出包围盒即停
            px = ox + dx * t
            py = oy + dy * t
            if px < mn[0] - CELL or px > mx[0] + CELL or py < mn[1] - CELL or py > mx[1] + CELL:
                escaped = True
                break
        if best is not None:
            return best, 'hit'
        # 未命中：走到了 max_len 记 capped（开阔），提前出盒记 escaped（被吞）
        return None, ('capped' if not escaped else 'escaped')


# ---------------------------------------------------------------------------
# 锚点提取
# ---------------------------------------------------------------------------
def _parse_origin(ent):
    """从实体 origin 字符串解析 (x,y,z)；无原点返回 None。"""
    s = ent.get('origin', '') or ''
    parts = s.replace(',', ' ').split()
    if len(parts) < 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def collect_anchors(ents) -> dict:
    """从实体列表收集起点 / 检查点 / 终点锚点。返回 dict 含 points 与 missing 说明。

    优先级：
    起点 start：info_player_start > info_survivor_position(intro) > info_survivor_position(survivor_pos)
    终点 end  ：heli_rescue(prop_dynamic) > trigger_finale > 最后一个检查点
    """
    ip_starts, intro_pos, surv_pos, checkpoints, finales, helis = [], [], [], [], [], []
    missing = []
    for ent in ents:
        cn = (ent.get('classname', '') or '').casefold()
        tn = (ent.get('targetname', '') or '').casefold()
        origin = _parse_origin(ent)
        if origin is None:
            continue
        if cn == 'info_player_start':
            ip_starts.append(origin)
        elif cn == 'info_survivor_position':
            # 排除生存模式出生点与 scavenge 点
            if 'survival' in tn or 'scavenge' in tn:
                continue
            if 'intro' in tn:
                intro_pos.append(origin)
            elif 'survivor_pos' in tn:
                surv_pos.append(origin)
        elif cn == 'prop_door_rotating_checkpoint':
            checkpoints.append(origin)
        elif cn == 'trigger_finale':
            finales.append(origin)
        elif 'heli_rescue' in tn or ('rescue' in tn and cn == 'prop_dynamic'):
            helis.append(origin)

    def centroid(pts):
        return (sum(p[0] for p in pts) / len(pts),
                sum(p[1] for p in pts) / len(pts),
                sum(p[2] for p in pts) / len(pts))

    # 起点：按优先级取第一组非空
    start = None
    if ip_starts:
        start = centroid(ip_starts)
    elif intro_pos:
        start = centroid(intro_pos)
    elif surv_pos:
        start = centroid(surv_pos)
    elif not checkpoints:
        missing.append('no_start')

    # 终点：heli_rescue 优先，其次 trigger_finale，再退到最后检查点
    end = None
    if helis:
        end = helis[0]
    elif finales:
        end = finales[0]
    elif checkpoints:
        end = checkpoints[-1]
    else:
        missing.append('no_end')

    return {
        'start': start,
        'checkpoints': checkpoints,
        'end': end,
        'start_detail': ip_starts + intro_pos + surv_pos,
        'end_detail': helis + finales,
        'missing': missing,
    }


# ---------------------------------------------------------------------------
# 路线多边形与分段（entry / mid / exit 按弧长三分位）
# ---------------------------------------------------------------------------
def build_route_polyline(anchors: dict):
    """把 start → checkpoints(按投影排序) → end 连成锚点链，再细分密集路径。
    返回 (dense_points, anchor_chain, length_u)。锚点不足 2 个返回 (None, None, 0)。"""
    chain = []
    if anchors['start'] is not None:
        chain.append(anchors['start'])
    cps = anchors['checkpoints']
    # 检查点按 start→end 投影排序
    if anchors['start'] is not None and anchors['end'] is not None:
        axis = np.array(anchors['end']) - np.array(anchors['start'])
        axis = axis[:2]
        nrm = float(np.linalg.norm(axis))
        if nrm > 1e-6:
            axis /= nrm
            cps = sorted(cps, key=lambda p: float(np.dot(np.array(p[:2]) - np.array(anchors['start'][:2]), axis)))
    chain.extend(cps)
    if anchors['end'] is not None and anchors['end'] not in chain:
        chain.append(anchors['end'])

    if len(chain) < 2:
        return None, chain, 0.0, [0.0]

    # 细分密集点
    dense = []
    for a in range(len(chain) - 1):
        p0, p1 = np.array(chain[a]), np.array(chain[a + 1])
        for k in range(DENSE_PER_ANCHOR):
            f = k / DENSE_PER_ANCHOR
            dense.append(tuple(p0 + (p1 - p0) * f))
    dense.append(tuple(chain[-1]))

    # 累计弧长
    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + float(np.linalg.norm(np.array(dense[i]) - np.array(dense[i - 1]))))
    length = cum[-1]
    return dense, chain, length, cum


# ---------------------------------------------------------------------------
# 单点测量
# ---------------------------------------------------------------------------
def measure_at(gm: GeoMap, cx, cy, cz, tangent_xy, width_max, ch_max, view_max):
    """对一个朝上地面三角形质心做四组射线测量。cz 即路面高（三角形质心 z）。
    返回 dict：width_u / clear_height_u / view_dist_u，缺失记 None。"""
    rec = {'x': cx, 'y': cy, 'z': cz, 'miss': {}}
    tx, ty = tangent_xy
    nxm, nym = -ty, tx

    # 1) 段宽：胸高 +40u，沿路线法向左右水平射线，两侧都命中才有效；
    #    任一侧打空，该点不计入段内宽度统计。
    #    side 状态：hit 命中 / capped 走满 256u 无墙（开阔，截断）/ escaped 先出盒（被吞）。
    o_w = np.array([cx, cy, cz + 40.0])
    left, ls = gm.ray_horizontal(o_w, (nxm, nym), width_max)
    right, rs = gm.ray_horizontal(o_w, (-nxm, -nym), width_max)
    rec['w_left'] = ls
    rec['w_right'] = rs
    rec['w_capped'] = (ls == 'capped') or (rs == 'capped')
    rec['w_escaped'] = (ls == 'escaped') or (rs == 'escaped')
    if left is None or right is None:
        rec['miss']['width'] = 'ray_empty'
        rec['width_u'] = None
    else:
        rec['width_u'] = float(left + right)

    # 2) 净高：路面+1u 向 +Z，要求朝下实体面；露天打空记 unmeasured（不填无穷大）
    o_ch = np.array([cx, cy, cz + 1.0])
    ch = gm.ray_axis_z(o_ch, +1.0, ch_max, require_normal='down')
    rec['clear_height_u'] = None if ch is None else float(ch[0])

    # 3) 视距：眼高 +64u，沿切向水平射线到首个遮挡（farz 不算，只打几何面）
    o_v = np.array([cx, cy, cz + 64.0])
    hit, vs = gm.ray_horizontal(o_v, (tx, ty), view_max)
    rec['v_status'] = vs
    rec['view_dist_u'] = None if hit is None else float(hit)

    return rec


# ---------------------------------------------------------------------------
# 三点圆拟合（外接圆半径 R = abc / 4Δ）
# ---------------------------------------------------------------------------
def circumradius(a, m, b):
    """过三点 a,m,b 的外接圆半径；共线返回 None。"""
    pa, pm, pb = np.array(a), np.array(m), np.array(b)
    la = float(np.linalg.norm(pm - pb))
    lb = float(np.linalg.norm(pa - pb))
    lc = float(np.linalg.norm(pm - pa))
    area2 = float(np.linalg.norm(np.cross(pm - pa, pb - pa)))
    if area2 < 1e-6 or la * lb * lc < 1e-6:
        return None
    return la * lb * lc / (2.0 * area2)


def deflection_deg(a, m, b):
    """路径在 m 点的航向改变量（0°=直行，90°=直角，180°=折返）。
    即入射方向 (m-a) 与出射方向 (b-m) 的夹角。"""
    v1 = np.array(m) - np.array(a)
    v2 = np.array(b) - np.array(m)
    v1_xy = v1[:2]
    v2_xy = v2[:2]
    n1 = float(np.linalg.norm(v1_xy))
    n2 = float(np.linalg.norm(v2_xy))
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cosang = max(-1.0, min(1.0, float(np.dot(v1_xy, v2_xy) / (n1 * n2))))
    return math.degrees(math.acos(cosang))


# ---------------------------------------------------------------------------
# 主流程：单图测量
# ---------------------------------------------------------------------------
def probe_map(bsp_path, width_max=WIDTH_MAX, ch_max=CH_MAX, view_max=VIEW_MAX,
              logdir=None):
    stem = os.path.splitext(os.path.basename(bsp_path))[0]
    t0 = time.time()
    bsp = BSP(bsp_path)
    ents = getattr(bsp.ents, 'entities', None) or list(bsp.ents)
    anchors = collect_anchors(ents)

    result = {
        'map': stem,
        'bsp': os.path.basename(bsp_path),
        'units': {'u_per_m': 39.3700787, 'm_per_u': UNIT_M, 'note': '1 u = 1 inch = 2.54 cm'},
        'anchors': {
            'start': anchors['start'],
            'checkpoints': anchors['checkpoints'],
            'end': anchors['end'],
            'missing': anchors['missing'],
        },
        'route': {},
        'rows': [],
        'miss_summary': {},
    }

    # 锚点不足 → 三段全部 unmeasured（no_anchor）
    dense, chain, length, cum = build_route_polyline(anchors)
    if dense is None or len(chain) < 2:
        for seg in ('entry', 'mid', 'exit'):
            result['rows'].append({
                'seg': seg, 'seg_type': seg,
                'width_u': None, 'clear_height_u': None, 'view_dist_m': None,
                'turn_radius_u': None, 'sample_n': 0, 'confidence': 'low',
                'reason': 'no_anchor',
            })
        result['route']['status'] = 'no_anchor'
        return result

    result['route']['length_u'] = round(length, 2)
    result['route']['n_anchors'] = len(chain)

    # 带内撒点：遍历朝上地面三角形（n.z>0.9、面积≥4），按锚点线最近点的弧长比例归入三段。
    # 锚点直线只用于定段框架，实际采样点落在带内真实地面几何上（与 S11 结构几何同口径）。
    gm = gm_singleton  # 全局几何对象（main 装载）
    n_dense = len(dense)
    dense_arr = np.asarray(dense, dtype=np.float64)
    dense_xy = dense_arr[:, :2]

    # 收集朝上地面三角形候选（质心 / 面积 / 索引）
    cand = []
    for ti in range(gm.n_tri):
        if gm.norm[ti][2] > 0.9 and gm.area[ti] >= 4.0:
            cand.append(ti)
    cand = np.asarray(cand, dtype=np.int32)

    # 向量化找每个候选质心在密集线上的 XY 最近点（弧长比例 f）
    C = gm.tri[cand].mean(axis=1)  # (N,3)
    best_i = np.empty(len(cand), dtype=np.int32)
    best_d = np.full(len(cand), np.inf)
    for j in range(n_dense):
        d2 = (C[:, 0] - dense_xy[j, 0]) ** 2 + (C[:, 1] - dense_xy[j, 1]) ** 2
        upd = d2 < best_d
        best_d[upd] = d2[upd]
        best_i[upd] = j
    frac = np.asarray(cum)[best_i] / length

    # 每段最多 MAX_PER_BAND 个样本（面积加权、确定性抽样），控制射线调用量
    MAX_PER_BAND = 400
    rng = np.random.default_rng(abs(hash(stem)) % (2 ** 31))

    def band_pick(mask):
        idx = np.where(mask)[0]
        if len(idx) == 0:
            return []
        if len(idx) > MAX_PER_BAND:
            w = gm.area[cand[idx]]
            order = rng.choice(len(idx), size=MAX_PER_BAND, replace=False,
                               p=w / w.sum())
            idx = idx[order]
        return idx

    records = []
    band_masks = {
        'entry': (frac >= 0.0) & (frac < 1.0 / 3.0),
        'mid': (frac >= 1.0 / 3.0) & (frac < 2.0 / 3.0),
        'exit': (frac >= 2.0 / 3.0) & (frac < 1.0 + 1e-9),
    }
    picked = set()
    for seg, mask in band_masks.items():
        for k in band_pick(mask):
            picked.add(int(k))

    for k in picked:
        ti = int(cand[k])
        cen = C[k]
        bi = int(best_i[k])
        f = float(frac[k])
        # 最近密集段切向（前后差分）
        jp = max(0, bi - 1)
        jn = min(n_dense - 1, bi + 1)
        v = dense_arr[jn] - dense_arr[jp]
        nrm = float(np.linalg.norm(v[:2]))
        tangent = (0.0, 1.0) if nrm < 1e-6 else (float(v[0] / nrm), float(v[1] / nrm))
        rec = measure_at(gm_singleton, float(cen[0]), float(cen[1]), float(cen[2]),
                         tangent, width_max, ch_max, view_max)
        rec['route_frac'] = f
        rec['disp'] = bool(gm.disp[ti])
        records.append(rec)

    # 逐点写 jsonl 日志（供复核 sample_n）
    if logdir:
        os.makedirs(logdir, exist_ok=True)
        with open(os.path.join(logdir, f'{stem}_seg.jsonl'), 'w', encoding='utf-8') as f:
            for rec in records:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')

    # 【结构性说明】路径由「锚点连线 + 弧长三分带」构成，链本身为直线/近似直线，
    # 对近似直线做三点外接圆拟合必然退化（θ 小则 R 极大、不构成真实弯道约束）。
    # 因此 turn_radius_u 在当前路径构造下结构性不可得：下方只把拟合结果留作 JSON
    # 调试痕迹（debug_vertex_fit），不写入 CSV、不计有效样本。真实弯道折角须等
    # T 阶段编译 NAV 后沿真实 nav 路径拟合（见报告 §9）。
    debug_vertex_fit = []
    degenerate_bands = set()
    for i in range(1, len(chain) - 1):
        a, m, b = chain[i - 1], chain[i], chain[i + 1]
        theta = deflection_deg(a, m, b)
        if 10.0 <= theta <= 150.0:
            R = circumradius(a, m, b)
            if R is None:
                continue
            # 顶点弧长比例 → 归属段（仅调试留痕）
            best_i = min(range(n_dense),
                         key=lambda j: (dense_arr[j, 0] - m[0]) ** 2 +
                                       (dense_arr[j, 1] - m[1]) ** 2)
            fv = cum[best_i] / length
            band = 'entry' if fv < 1.0 / 3.0 else ('mid' if fv < 2.0 / 3.0 else 'exit')
            debug_vertex_fit.append({'band': band, 'theta_deg': round(theta, 2),
                                    'R_u': round(R, 2), 'note': 'degenerate_fit'})
            # 低信心标注归属段：调试记录保留 fv 真实归属；c2m4_barns 按既有段表口径
            # 固定挂 mid（用户指定该条标 low）。其余图按 fv 归属。
            flag_band = 'mid' if stem == 'c2m4_barns' else band
            degenerate_bands.add(flag_band)
    # 退化三点圆拟合仅作调试留痕，不计有效转角样本
    result['route']['debug_vertex_fit'] = debug_vertex_fit

    # 按弧长三分位归段
    bands = {'entry': (0.0, 1.0 / 3.0), 'mid': (1.0 / 3.0, 2.0 / 3.0), 'exit': (2.0 / 3.0, 1.0 + 1e-9)}
    miss_counter = {'width_empty': 0, 'ch_open': 0, 'view_open': 0,
                    'width_capped': 0, 'width_escaped': 0,
                    'floor_total': len(records)}

    for seg, (f0, f1) in bands.items():
        band = [r for r in records if f0 <= r['route_frac'] < f1]
        # 转角半径：当前锚点直线路径结构性不可得，全部 unmeasured（见上方结构性说明）
        turn_radius = None

        widths = [r['width_u'] for r in band if r.get('width_u') is not None]
        chs = [r['clear_height_u'] for r in band if r.get('clear_height_u') is not None]
        views = [r['view_dist_u'] for r in band if r.get('view_dist_u') is not None]
        n_road = len(band)

        width_med = float(np.median(widths)) if widths else None
        ch_med = float(np.median(chs)) if chs else None
        view_med_m = float(np.median(views) * UNIT_M) if views else None

        # 打空统计：width_capped = 任一侧走满 256u 无墙（开阔截断）；
        # width_escaped = 任一侧先出世界包围盒（被空域/工具面吞）
        for r in band:
            if r.get('width_u') is None:
                miss_counter['width_empty'] += 1
            if r.get('w_capped'):
                miss_counter['width_capped'] += 1
            if r.get('w_escaped'):
                miss_counter['width_escaped'] += 1
            if r.get('clear_height_u') is None:
                miss_counter['ch_open'] += 1
            if r.get('view_dist_u') is None:
                miss_counter['view_open'] += 1

        # 信心定级
        if n_road >= 12 and len(widths) >= 8 and len(chs) >= 6:
            conf = 'high'
        elif n_road >= 6:
            conf = 'mid'
        else:
            conf = 'low'
        # 退化拟合段（锚点顶点三点圆退化）：强制 low，并注明不构成有效转角
        reason = None
        if seg in degenerate_bands:
            conf = 'low'
            reason = 'degenerate_fit: 锚点直线路径三点圆退化，不构成有效转角'

        result['rows'].append({
            'seg': seg, 'seg_type': seg,
            'width_u': round(width_med, 2) if width_med is not None else None,
            'clear_height_u': round(ch_med, 2) if ch_med is not None else None,
            'view_dist_m': round(view_med_m, 3) if view_med_m is not None else None,
            'turn_radius_u': None,  # 结构性不可得，统一 unmeasured（CSV 层落字）
            'sample_n': n_road,
            'valid': {'width': len(widths), 'clear_height': len(chs), 'view': len(views)},
            'confidence': conf,
            'reason': reason,
        })

    result['miss_summary'] = miss_counter
    result['elapsed_sec'] = round(time.time() - t0, 2)
    return result


# 全局几何对象（main 装载后供 probe_map / measure_at 引用）
gm_singleton = None


def main(argv=None):
    ap = argparse.ArgumentParser(description='R517 段级定量射线测量（只读 BSP）')
    ap.add_argument('bsp', help='官方 BSP 文件路径')
    ap.add_argument('--out', help='测量 JSON 输出路径（缺省打到 stdout）')
    ap.add_argument('--logdir', help='逐点 jsonl 日志目录')
    ap.add_argument('--width-max', type=float, default=WIDTH_MAX)
    ap.add_argument('--ch-max', type=float, default=CH_MAX)
    ap.add_argument('--view-max', type=float, default=VIEW_MAX)
    args = ap.parse_args(argv)

    global gm_singleton
    gm_singleton = GeoMap(args.bsp, os.path.splitext(os.path.basename(args.bsp))[0])
    res = probe_map(args.bsp, args.width_max, args.ch_max, args.view_max, args.logdir)
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            f.write(text)
    else:
        print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
