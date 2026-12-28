# -*- coding: utf-8 -*-
"""R458：电梯竖井固化器（生成器后置步骤，中文注释）。

背景：R455–R457 在 wheat c2 上用三份手工 staging 脚本证明了「轿厢能真正载人升降」
必须同时满足四条几何规则，否则玩家会被中间楼层板边缘刮出轿厢：

  规则1（轿厢开门）  轿厢四面挡板（func_brush, parentname=elevator_*）中，
                     朝「底层可站立地面」的那一面必须留 64u 宽的整高门洞；
  规则2（静态竖井壁）该面在轿厢面外 11u 处必须补 8u 厚静态壁（func_detail），
                     从轿厢底面一直到顶面，只在底层留 100u 高门洞——
                     只开轿厢门是不够的，中间楼板边缘仍会把贴门线的玩家顶出去（R457 三次复现）；
                     顶层若没有楼面，壁顶再加 64u 女儿墙封住悬空出口；
  规则3（门槛板）    底层门洞下方补 16u 厚门槛板（顶面与轿厢平台齐平），跨过环形缝；
  规则4（井道清障）  侵入「轿厢行程包围盒」的 detail 实体刷体必须沿最短轴裁掉；
                     挡在底层门洞走道（门宽 × 80u 深 × 100u 高）里的刷体必须退出走道。

本脚本是「生成器的一部分」：coord2map.mjs 产出 VMF 后自动跑一遍（也可单独执行）。
  - 输入 VMF 原地改写（或 -Out 另存），字节级文本拼接，不改无关内容；
  - 每个 func_elevator 独立处理，door side 由「底层地面探针」几何判定，不写死坐标；
  - 默认 --dry-run 只出报告，--apply 才写盘。

用法：
  python tool\\r458_elevator_fixer.py <map.vmf> [--apply] [--out other.vmf] [--report x.json] --door-side <+x|-x|+y|-y> [--profile auto|legacy|integrated]
  注（R465 起）：`--door-side` 是**必填**。原因见下方「门面为什么必须显式给」。
  注（R662 起）：新增 `--profile`：legacy=128×128×16 旧式轿厢（需补井壁/门槛）；
  integrated=metro 自带井壁/轿门/停靠点的整体式轿厢（只读合规校验，不改几何）；auto 默认先认旧式，再认整体式。

判定依据（R457 实测，见 reports\\r88_master_plan.md 的 M3-02 段）：
  - 轿厢平台 128×128×16、碰撞垫 256×256×2.5，origin.z = 轿厢底面；
  - 底层门洞高 100u（64u 高时 72u 高的玩家过不去）；
  - 竖井壁面 = 轿厢面 + 11u，厚 8u，横向 = 轿厢 ±16u；女儿墙 64u。

门面为什么必须显式给（R465 实测结论）：
  - 四向 floor_probe 在本工程地图上恒为平票（wheat c2 实测 +x/-x/+y/-y 全部 12u），
    自选等于「按字典顺序取第一个」，不是几何证据；
  - 更根本：R458 补井壁之前，输入 VMF 的四个侧面本来就都没有遮挡，
    门面在这份几何里不可观测——它来自生成器的构造不变量（轿厢恒在楼梯井 +x 边缘，
    _ecx = holeX1 - 72），只能由知道机位的调用方显式传入；
  - 因此 auto 分支自 R465 起直接拒绝（exit=1），不再静默猜一个侧面。
"""
import json
import re
import sys
from pathlib import Path

# ---------- 基础解析 ----------
PLANE_RE = re.compile(
    r'"plane" "\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) '
    r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) '
    r'\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')
ID_RE = re.compile(r'^\s*"id" "(\d+)"')
MAT_RE = re.compile(r'^\s*"material" "([^"]+)"')
KV_RE = re.compile(r'^\s*"([^"]+)" "([^"]*)"')

# 几何常量（与 R457 实测定版一致）
GAP = 11.0          # 静态竖井壁内表面到轿厢面的距离
WALL_T = 8.0        # 竖井壁厚度
MARGIN = 16.0       # 竖井壁横向比轿厢每边多出的长度
DOOR_W = 64.0       # 门洞宽度（底层/顶层一致）
DOOR_H = 100.0      # 底层门洞高度
PARAPET_H = 64.0    # 女儿墙高度
THRESH_T = 16.0     # 门槛板厚度
CORRIDOR_D = 80.0   # 底层门洞走道深度（清障用）

UV = [
    ('[1 0 0 0] 0.25', '[0 -1 0 0] 0.25'),
    ('[1 0 0 0] 0.25', '[0 0 1 0] 0.25'),
    ('[0 -1 0 0] 0.25', '[0 0 1 0] 0.25'),
    ('[-1 0 0 0] 0.25', '[0 0 1 0] 0.25'),
    ('[0 1 0 0] 0.25', '[0 0 1 0] 0.25'),
    ('[1 0 0 0] 0.25', '[0 -1 0 0] 0.25'),
]


def fmt(v):
    """数值格式：整数不带小数点，其余最多 3 位小数。"""
    v = round(float(v), 3)
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return ('%.3f' % v).rstrip('0').rstrip('.')


def box_faces(x0, y0, z0, x1, y1, z1):
    """轴对齐盒的 6 个面（点序与工程既有约定一致）。"""
    return [
        ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
        ((x0, y0, z0), (x0, y0, z1), (x1, y0, z0)),
        ((x1, y0, z0), (x1, y0, z1), (x1, y1, z0)),
        ((x1, y1, z0), (x1, y1, z1), (x0, y1, z0)),
        ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0)),
        ((x0, y0, z1), (x1, y1, z1), (x1, y0, z1)),
    ]


class IdGen(object):
    """顺序分配全局唯一 id。"""

    def __init__(self, start):
        self.n = int(start)

    def next(self):
        self.n += 1
        return self.n


def solid_text(gen, box, mat, indent='\t'):
    """按轴对齐盒生成 solid 文本块。"""
    x0, y0, z0, x1, y1, z1 = box
    out = [indent + 'solid', indent + '{', indent + '\t"id" "%d"' % gen.next()]
    for k, (p1, p2, p3) in enumerate(box_faces(x0, y0, z0, x1, y1, z1)):
        out.append(indent + '\tside')
        out.append(indent + '\t{')
        out.append(indent + '\t\t"id" "%d"' % gen.next())
        out.append(indent + '\t\t"plane" "(%s %s %s) (%s %s %s) (%s %s %s)"' % (
            fmt(p1[0]), fmt(p1[1]), fmt(p1[2]),
            fmt(p2[0]), fmt(p2[1]), fmt(p2[2]),
            fmt(p3[0]), fmt(p3[1]), fmt(p3[2])))
        out.append(indent + '\t\t"material" "%s"' % mat)
        out.append(indent + '\t\t"uaxis" "%s"' % UV[k][0])
        out.append(indent + '\t\t"vaxis" "%s"' % UV[k][1])
        out.append(indent + '\t\t"rotation" "0"')
        out.append(indent + '\t\t"lightmapscale" "32"')
        out.append(indent + '\t\t"smoothing_groups" "0"')
        out.append(indent + '\t}')
    out.append(indent + '}')
    return out


def parse_bbox(lines):
    """从一组行文本里取所有 plane 点的包围盒；无 plane 返回 None。"""
    pts = []
    for ln in lines:
        m = PLANE_RE.search(ln)
        if m:
            g = [float(x) for x in m.groups()]
            pts += [(g[0], g[1], g[2]), (g[3], g[4], g[5]), (g[6], g[7], g[8])]
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def find_blocks(lines, keyword, start=0):
    """产出顶层块 (start, end)：从含 keyword 的行起，按花括号配对。"""
    i = start
    n = len(lines)
    while i < n:
        if lines[i].strip() == keyword:
            depth = 0
            started = False
            for j in range(i, n):
                s = lines[j].strip()
                if s == '{':
                    depth += 1
                    started = True
                elif s == '}':
                    depth -= 1
                    if started and depth == 0:
                        yield i, j
                        i = j + 1
                        break
            else:
                return
        else:
            i += 1


def _parse_block(lines, s, e):
    """解析单个顶层块（entity 或 world）：kv + 直属 solid 列表。"""
    kv = {}
    # 块级 keyvalue：solid 之前的、深度 1 的键值
    for k in range(s + 1, e):
        t = lines[k].strip()
        if t == 'solid':
            break
        m = KV_RE.match(lines[k])
        if m:
            kv[m.group(1)] = m.group(2)
    solids = []
    for ss, se in find_blocks(lines, 'solid', s):
        if ss > e:
            break
        bb = parse_bbox(lines[ss:se + 1])
        mat = None
        for k in range(ss, se + 1):
            mm = MAT_RE.match(lines[k])
            if mm:
                mat = mm.group(1)
                break
        solids.append({'range': (ss, se), 'bbox': bb, 'mat': mat})
    return {'range': (s, e), 'kv': kv, 'solids': solids,
            'classname': kv.get('classname', '')}


def parse_entities(lines):
    """解析顶层 entity：{range, kv, solids:[{range,bbox}]}；保持 R458 原契约，不混入 world。"""
    return [_parse_block(lines, s, e) for s, e in find_blocks(lines, 'entity')]


def parse_world(lines):
    """解析顶层 world 块（classname=worldspawn）；R662 起用于把世界楼板/井道纳入探针。"""
    return [_parse_block(lines, s, e) for s, e in find_blocks(lines, 'world')]


def parse_vec3(text):
    """解析 VMF 的三浮点数 KV（origin/top 等），格式非法返回 None。"""
    if not text:
        return None
    parts = str(text).split()
    if len(parts) != 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def find_legacy_platform(ent):
    """旧式 coord2map 轿厢平台：水平 128±2、厚 16±1。"""
    for sb in ent['solids']:
        b = sb['bbox']
        if not b:
            continue
        if abs((b[3] - b[0]) - 128) < 3 and abs((b[4] - b[1]) - 128) < 3 \
                and abs((b[5] - b[2]) - 16) < 2:
            return sb
    return None


def find_integrated_platform(ent, kv):
    """整体式轿厢（metro）地板：顶面=origin.z、厚 8..24、水平至少 128×128；排除 2.5u 碰撞垫。"""
    org = parse_vec3(kv.get('origin'))
    if org is None:
        return None
    best = None
    for sb in ent['solids']:
        b = sb['bbox']
        if not b:
            continue
        dx, dy, dz = b[3] - b[0], b[4] - b[1], b[5] - b[2]
        if dx < 128 or dy < 128 or dz < 8 or dz > 24:
            continue
        if abs(b[5] - org[2]) > 2.0:                 # 行走面必须等于 origin.z（metro 定为最底层地板顶）
            continue
        if abs((b[0] + b[3]) / 2 - org[0]) > 3 or abs((b[1] + b[4]) / 2 - org[1]) > 3:
            continue
        area = dx * dy
        if best is None or area > best[0]:
            best = (area, sb)
    return best[1] if best else None


def lateral_overlap(b, lo, hi, axis):
    """盒子在指定轴上的区间与 [lo,hi] 的重叠长度。"""
    a0, a1 = (b[0], b[3]) if axis == 0 else (b[1], b[4])
    return max(0.0, min(a1, hi) - max(a0, lo))


def floor_probe(solids, axis, sign, face, lat_lo, lat_hi, z, ztol=10.0):
    """底层/顶层地面探针：沿面外法线取采样点，判定「该点能站人」。

    为什么不按包围盒：世界楼板是一整块大 prism（bbox 覆盖整栋楼），
    按「盒子起点距轿厢面 8u」判定会全部漏掉（R458 首跑即证）。
    为什么还要净空判定：地面板在整张图铺满，楼梯/台阶压在同一片地面上，
    只看「有没有 540 的地板」会把四面都判成可登乘（R458 二跑四向全 2/12）。
    做法：12 个采样点（沿法线 12/24/40/64u × 横向 -24/0/+24），
    要求 ① 点位上有顶面≈z 的地板，② 点位上方 z+3..z+72 无遮挡（玩家身高 72u）。

    返回 (可站立样品数, None)。
    """
    center = (lat_lo + lat_hi) / 2.0
    hits = 0
    for d in (12.0, 24.0, 40.0, 64.0):
        for o in (-24.0, 0.0, 24.0):
            if axis == 0:
                px, py = face + sign * d, center + o
            else:
                px, py = center + o, face + sign * d
            # 可踏面：顶面在 z-4..z+20（轿厢平台顶 = 轿厢底 + 16，地面可高出 13.5u）
            tops = []
            for si, sb in enumerate(solids):
                b = sb['bbox']
                if not b:
                    continue
                if not (b[0] - 0.5 <= px <= b[3] + 0.5 and b[1] - 0.5 <= py <= b[4] + 0.5):
                    continue
                if z - 4 <= b[5] <= z + 20:
                    tops.append((b[5], si))
            if not tops:
                continue
            tops.sort(reverse=True)
            stood = False
            for top, si in tops:
                blocked = False
                for sj, sb in enumerate(solids):
                    if sj == si:
                        continue
                    b = sb['bbox']
                    if not b:
                        continue
                    if not (b[0] - 0.5 <= px <= b[3] + 0.5 and b[1] - 0.5 <= py <= b[4] + 0.5):
                        continue
                    if b[5] > top + 3 and b[2] < top + 72:
                        blocked = True
                        break
                if not blocked:
                    stood = True
                    break
            if stood:
                hits += 1
    return (hits, None)


def shield_probe(solids, axis, sign, face, lat_lo, lat_hi, zlo, zhi):
    """竖井遮挡探针：面外 0..16u 内、横跨行程中段的实体（决定是否必须补壁）。"""
    for sb in solids:
        b = sb['bbox']
        if not b:
            continue
        if sign > 0:
            dist = b[0] - face
        else:
            dist = face - b[3]
        # 【R662】只认轿厢面外侧 0..16u 的遮挡；dist<0 是伸到面里/背后的盒（如井道东壁），
        # 旧逻辑只挡 dist>16，会把负距离误当“已有井壁”，world 盒纳入后立刻暴露。
        if dist < -1.0 or dist > 16.0:
            continue
        if lateral_overlap(b, lat_lo, lat_hi, 1 - axis) < 80.0:
            continue
        if b[5] < zlo or b[2] > zhi:      # 与行程中段不相交
            continue
        return dist
    return None


CUSTOM_DOOR_CLEAR_W = 56.0   # 整体式轿厢净门洞校验宽度（metro 门洞 60，左右各留 2u 门框）
CUSTOM_DOOR_CLEAR_H = 94.0   # 净门洞校验高度（metro 门高 96，上下各留 1u）


def _probe_xy(axis, sign, face, lat, dist):
    """按门面法线取采样点：dist>0 朝轿厢外，dist<0 朝轿厢内。"""
    if axis == 0:
        return (face + sign * dist, lat)
    return (lat, face + sign * dist)


def _support_at(solids, x, y, z, tol=0.35, min_thick=8.0):
    """查询 (x,y) 处顶面≈z 且厚度≥min_thick 的静态承托盒。"""
    for sb in solids:
        b = sb['bbox']
        if not b:
            continue
        if not (b[0] - 0.01 <= x <= b[3] + 0.01 and b[1] - 0.01 <= y <= b[4] + 0.01):
            continue
        if abs(b[5] - z) <= tol and (b[5] - b[2]) >= min_thick:
            return b
    return None


def _intersects_box(b, a, eps=0.1):
    """轴对齐盒严格相交（四周留 eps，避免贴面误报）。"""
    return (b[3] > a[0] + eps and b[0] < a[3] - eps
            and b[4] > a[1] + eps and b[1] < a[4] - eps
            and b[5] > a[2] + eps and b[2] < a[5] - eps)


def validate_integrated_cabin(ev_name, ent, all_ents, statics, cx, cy, hx, hy,
                              floor_top, z1, door_side):
    """整体式轿厢只读合规校验：门洞/竖井/停顿层/门槛连续，全部通过才允许放行。"""
    axes = {'+x': (0, +1), '-x': (0, -1), '+y': (1, +1), '-y': (1, -1)}
    checks = {}
    detail = {}
    if door_side not in axes:
        return False, {'door_side_valid': False}, {'reason': 'door_side=%s' % door_side}
    ax, sg = axes[door_side]
    face = (cx + hx) if door_side == '+x' else (cx - hx) if door_side == '-x' else \
        (cy + hy) if door_side == '+y' else (cy - hy)
    lat_c, lat_h = (cy, hy) if ax == 0 else (cx, hx)
    lat_lo, lat_hi = lat_c - lat_h, lat_c + lat_h

    # 1) origin.z 必须与地板行走面一致，且 top.z 高于底层
    org = parse_vec3(ent['kv'].get('origin'))
    checks['origin_walk_z'] = bool(org is not None and abs(org[2] - floor_top) <= 0.5)
    checks['travel_height'] = bool(z1 - floor_top >= 96.0)

    # 2) 停靠层：origin.z / top.z / 附近 info_elevator_floor（其 z = 停靠面 +16）
    levels = {round(floor_top, 1), round(z1, 1)}
    for e2 in all_ents:
        if e2['classname'] != 'info_elevator_floor':
            continue
        o2 = parse_vec3(e2['kv'].get('origin'))
        if o2 and abs(o2[0] - cx) <= 2.0 and abs(o2[1] - cy) <= 2.0:
            levels.add(round(o2[2] - 16.0, 1))
    stops = sorted(levels)
    checks['stop_count'] = len(stops) >= 2
    detail['stop_levels'] = stops

    # 3) 竖井静态壁：以行程顶部下方 16u 采样（metro 该高度无门洞，整面壁连续）
    gap = shield_probe(statics, ax, sg, face, lat_lo, lat_hi, z1 - 16.0, z1 - 16.0)
    if gap is None:
        gap = shield_probe(statics, ax, sg, face, lat_lo, lat_hi, (floor_top + z1) / 2.0, (floor_top + z1) / 2.0)
    checks['shaft_wall_gap'] = bool(gap is not None and 4.0 <= gap <= 20.0)
    detail['shaft_gap'] = gap

    # 4) 每层门洞净空：从轿厢面往里 4u 到井道外 20u、宽 54、高 92 的走廊不得被静态盒阻挡
    half_w = CUSTOM_DOOR_CLEAR_W / 2.0 - 1.0
    blocked = []
    if gap is None:
        corridor_d = 16.0
    else:
        corridor_d = gap + 20.0
    c0 = _probe_xy(ax, sg, face, lat_c, -4.0)
    c1 = _probe_xy(ax, sg, face, lat_c, corridor_d)
    if ax == 0:
        corridor = (min(c0[0], c1[0]), lat_c - half_w, 0.0, max(c0[0], c1[0]), lat_c + half_w, 0.0)
    else:
        corridor = (lat_c - half_w, min(c0[1], c1[1]), 0.0, lat_c + half_w, max(c0[1], c1[1]), 0.0)
    for lv in stops:
        box = (corridor[0], corridor[1], lv + 2.0, corridor[3], corridor[4], lv + CUSTOM_DOOR_CLEAR_H)
        for sb in statics:
            b = sb['bbox']
            if b and _intersects_box(b, box):
                blocked.append({'level': lv, 'bbox': [round(v, 2) for v in b]})
    checks['door_clear_all_stops'] = len(blocked) == 0
    detail['door_clear_blockers'] = blocked[:8]

    # 5) 门槛连续性：每层从井道壁内 4u 到轿厢面之间的缝，必须由静态实心盒顶到行走面（排除会随轿厢移动的碰撞垫）
    missing = []
    if gap is None:
        sample_ds = [12.0]
    else:
        sample_ds = [gap + 4.0, gap * 0.75, gap * 0.5, gap * 0.25]
    for lv in stops:
        for dist in sample_ds:
            for off in (-20.0, 0.0, 20.0):
                px, py = _probe_xy(ax, sg, face, lat_c + off, dist)
                if _support_at(statics, px, py, lv) is None:
                    missing.append({'level': lv, 'dist': round(dist, 2), 'off': off,
                                    'xy': [round(px, 2), round(py, 2)]})
    checks['sill_continuous_all_stops'] = len(missing) == 0
    detail['sill_missing'] = missing[:8]

    # 6) 随轿厢运动的门实体存在（轿门应是电梯子实体）
    has_cab_door = False
    for e2 in all_ents:
        if e2['classname'] in ('func_door', 'func_door_rotating', 'prop_door_rotating') \
                and e2['kv'].get('parentname') == ev_name:
            has_cab_door = True
            break
    checks['cab_door_child'] = has_cab_door

    detail['door_side'] = door_side
    detail['door_face'] = round(face, 3)
    detail['door_clear_w'] = CUSTOM_DOOR_CLEAR_W
    detail['door_clear_h'] = CUSTOM_DOOR_CLEAR_H
    return all(checks.values()), checks, detail


def clamp_planes(lines, s, e, old, new):
    """把 solid 里等于旧包围盒边界的坐标替换为新边界（保留材质/UV）。"""
    tol = 1e-4
    ox0, oy0, oz0, ox1, oy1, oz1 = old
    nx0, ny0, nz0, nx1, ny1, nz1 = new

    def fix(v, ov, nv):
        return nv if abs(v - ov) < tol else v

    for k in range(s, e + 1):
        m = PLANE_RE.search(lines[k])
        if not m:
            continue
        g = [float(x) for x in m.groups()]
        pts = []
        for t in range(3):
            x, y, z = g[t * 3], g[t * 3 + 1], g[t * 3 + 2]
            x = fix(fix(x, ox0, nx0), ox1, nx1)
            y = fix(fix(y, oy0, ny0), oy1, ny1)
            z = fix(fix(z, oz0, nz0), oz1, nz1)
            pts += [x, y, z]
        prefix = lines[k][:m.start()]
        lines[k] = prefix + '"plane" "(%s %s %s) (%s %s %s) (%s %s %s)"' % tuple(fmt(v) for v in pts)


def cut_solid_half(lines, s, e, old, lo, hi):
    """把一个轴对齐 solid 克隆一份，并在「薄轴」上把区间重映射到 [lo,hi]。"""
    ox0, oy0, oz0, ox1, oy1, oz1 = old
    # 判定这条盒子的「薄轴」：厚度最小的轴就是挡板的厚度方向
    thick = [ox1 - ox0, oy1 - oy0, oz1 - oz0]
    thin = thick.index(min(thick))
    a0, a1 = (ox0, ox1) if thin == 0 else ((oy0, oy1) if thin == 1 else (oz0, oz1))
    span = a1 - a0
    scale = (hi - lo) / span if abs(span) > 1e-6 else 1.0
    out = []
    for k in range(s, e + 1):
        ln = lines[k]
        m = PLANE_RE.search(ln)
        if not m:
            out.append(ln)
            continue
        g = [float(x) for x in m.groups()]
        pts = []
        for t in range(3):
            x, y, z = g[t * 3], g[t * 3 + 1], g[t * 3 + 2]
            if thin == 0:
                x = lo + (x - a0) * scale
            elif thin == 1:
                y = lo + (y - a0) * scale
            else:
                z = lo + (z - a0) * scale
            pts += [x, y, z]
        out.append(ln[:m.start()] + '"plane" "(%s %s %s) (%s %s %s) (%s %s %s)"' % tuple(fmt(v) for v in pts))
    return out


def plane_area(b):
    """轴对齐盒的「最大面」面积，用于挑地面。"""
    if not b:
        return 0
    dx, dy, dz = b[3] - b[0], b[4] - b[1], b[5] - b[2]
    return max(dx * dy, dy * dz, dx * dz)


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit('用法: python tool\\r458_elevator_fixer.py <map.vmf> [--apply] [--out x.vmf] [--report r.json]')
    vmf = Path(args[0])
    apply_ = '--apply' in args
    out_path = vmf
    report_path = None
    door_side_opt = 'auto'
    profile_opt = 'auto'
    for i, a in enumerate(args):
        if a == '--out' and i + 1 < len(args):
            out_path = Path(args[i + 1])
        if a == '--report' and i + 1 < len(args):
            report_path = Path(args[i + 1])
        if a == '--door-side' and i + 1 < len(args):
            door_side_opt = args[i + 1]
        if a == '--profile' and i + 1 < len(args):
            profile_opt = args[i + 1]
    if profile_opt not in ('auto', 'legacy', 'integrated'):
        raise SystemExit('[R458] --profile 只支持 auto / legacy / integrated，收到：%s' % profile_opt)

    raw = vmf.read_bytes()
    lines = raw.decode('utf-8').split('\n')
    ents = parse_entities(lines)
    world_ents = parse_world(lines)
    # 【R662】世界刷体必须纳入探针与清障视野：此前 all_solids 只平铺 entity 块，
    # metro 的站厅/楼板/安全屋地面全是 world 盒，导致 statics 里看不到任何世界地面。
    # 世界块排在实体块之前，后续行的写入都发生在实体区，不会使 world range 漂移。
    all_ents = world_ents + ents

    maxid = 0
    for ln in lines:
        m = ID_RE.match(ln)
        if m:
            maxid = max(maxid, int(m.group(1)))
    gen = IdGen(maxid)

    # 全部块（world + entity）的 solid 平铺列表（裁剪与探针都要用）
    all_solids = []
    for ei, ent in enumerate(all_ents):
        for sb in ent['solids']:
            sb['ent'] = ei
            all_solids.append(sb)

    report = {'vmf': str(vmf), 'bytes_in': len(raw), 'elevators': [], 'apply': apply_,
              'profile_request': profile_opt, 'world_solids': sum(len(e['solids']) for e in world_ents)}

    # 电梯清单
    elevs = []
    for ei, ent in enumerate(ents):
        if ent['classname'] != 'func_elevator':
            continue
        kv = ent['kv']
        name = kv.get('targetname') or kv.get('id', 'elev')
        legacy_plat = find_legacy_platform(ent)
        custom_plat = find_integrated_platform(ent, kv)
        elevs.append({'ei': ei, 'ent': ent, 'name': name, 'kv': kv, 'solids': ent['solids'],
                      'legacy_plat': legacy_plat, 'custom_plat': custom_plat})

    if not elevs:
        print('[R458] 本图没有 func_elevator，无需处理')
        report['result'] = 'no_elevator'

    for ev in elevs:
        # 先按 profile 选定旧式/整体式：旧式走 R458 原规则；整体式只读校验，绝不按 64u 半宽硬改 metro 168×168 轿厢
        use_integrated = False
        if profile_opt == 'integrated':
            if ev['custom_plat'] is None:
                raise SystemExit('[R458] --profile integrated 但 %s 找不到整体式地板（顶面=origin.z、厚 8..24、≥128×128）'
                                 % ev['name'])
            use_integrated = True
        elif profile_opt == 'legacy':
            if ev['legacy_plat'] is None:
                raise SystemExit('[R458] --profile legacy 但 %s 找不到 128×128×16 旧式平台' % ev['name'])
        else:  # auto
            if ev['legacy_plat'] is not None:
                use_integrated = False
            elif ev['custom_plat'] is not None:
                use_integrated = True
            else:
                raise SystemExit('[R458] %s 平台签名未知：既不是 128×128×16 旧式平台，也不是整体式地板；'
                                 '拒绝回退 max(plane_area) 误选碰撞垫，请检查生成器。' % ev['name'])

        if use_integrated:
            plat = ev['custom_plat']
            b = plat['bbox']
            cx, cy = (b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0
            hx, hy = (b[3] - b[0]) / 2.0, (b[4] - b[1]) / 2.0
            floor_top = b[5]
            topv = parse_vec3(ev['kv'].get('top'))
            if topv is None:
                raise SystemExit('[R458] %s 缺少合法 top KV，无法确定整体式轿厢顶层' % ev['name'])
            z1 = topv[2]
            # 自身 + 子实体 + 同前缀实体（metro 的厅门/轿门/呼梯按钮等都在 metro_hub_elevator_* 名下）均视为轿厢系统，不参与静态校验
            own = {id(s) for s in ev['solids']}
            for ent in ents:
                if ent['kv'].get('parentname') == ev['name'] or ent['kv'].get('targetname', '').startswith(ev['name'] + '_'):
                    for s2 in ent['solids']:
                        own.add(id(s2))
            statics = [s for s in all_solids if id(s) not in own]
            if door_side_opt == 'auto':
                raise SystemExit('[R458] 拒绝 auto 门面判定：整体式轿厢也必须由调用方显式传 --door-side（metro 为 -x）。')
            ok, checks, detail = validate_integrated_cabin(
                ev['name'], ev['ent'], all_ents, statics, cx, cy, hx, hy,
                floor_top, z1, door_side_opt)
            info = {'name': ev['name'], 'profile': 'integrated', 'result': 'integrated_ok' if ok else 'integrated_fail',
                    'cx': cx, 'cy': cy, 'floor_top': floor_top, 'z0': floor_top, 'z1': z1,
                    'half_x': hx, 'half_y': hy, 'door_side': door_side_opt,
                    'geometry_unchanged': bool(ok), 'checks': checks, 'detail': detail}
            report['elevators'].append(info)
            print('[R458] %s 采用整体式只读校验（%s）：floor_top=%.1f top=%.1f 半宽=%.1fx%.1f checks=%s' % (
                ev['name'], door_side_opt, floor_top, z1, hx, hy, checks))
            if not ok:
                bad = [k for k, v in checks.items() if not v]
                # 【R662】校验失败也要先落报告，供回归脚本复核具体未通过项（进程仍以 exit=1 拒绝放行/写盘）
                report['result'] = 'integrated_fail'
                report['bytes_out'] = report['bytes_in']
                if report_path:
                    report_path.parent.mkdir(parents=True, exist_ok=True)
                    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                raise SystemExit('[R458] 整体式轿厢合规校验失败（%s）：未通过项=%s；detail=%s；拒绝改写几何。'
                                 % (ev['name'], ','.join(bad), json.dumps(detail, ensure_ascii=False)))
            print('  [只读放行] 竖向井壁/三层门洞净空/门槛连续/轿门子实体均通过，未改任何刷体')
            continue

        # ---------- 旧式 128×128×16 平台（R458 原逻辑，保持不变） ----------
        plat = ev['legacy_plat']
        b = plat['bbox']
        cx, cy = (b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0
        z0 = b[2]
        z1 = float(ev['kv'].get('top', '').split()[-1]) if ev['kv'].get('top') else z0 + 350
        face = {'+x': cx + 64, '-x': cx - 64, '+y': cy + 64, '-y': cy - 64}
        axes = {'+x': (0, +1), '-x': (0, -1), '+y': (1, +1), '-y': (1, -1)}

        # 电梯自身的 solid 与子实体 solid 不能参与探针/裁剪
        own = {id(s) for s in ev['solids']}
        for ent in ents:
            if ent['kv'].get('parentname') == ev['name'] or ent['kv'].get('targetname', '').startswith(ev['name'] + '_'):
                for s2 in ent['solids']:
                    own.add(id(s2))

        statics = [s for s in all_solids if id(s) not in own]

        # ---- 规则0：判定底层登乘面（door side） ----
        best_side, best_len = None, 0.0
        side_scores = {}
        for side, (ax, sg) in axes.items():
            f = face[side]
            lat_lo, lat_hi = (cy - 64, cy + 64) if ax == 0 else (cx - 64, cx + 64)
            ln_, sb = floor_probe(statics, ax, sg, f, lat_lo, lat_hi, z0)
            side_scores[side] = ln_
            if ln_ > best_len:
                best_side, best_len = side, ln_
        # 生成器上下文可显式指定门面：coord2map 的轿厢恒定位于楼梯井 +x 边缘
        #（_ecx = holeX1 - 72），此时 +x 即唯一正确登乘面，避免探针平票误判。
        # 【R465】禁止 auto：本工程地图的四向 floor_probe 恒为平票（wheat c2 实测 +x/-x/+y/-y 全 12u），
        # auto 分支实际等价于「按字典顺序取第一个」，不构成几何证据；且 R465 实测把门面写成 -y 时
        # 脚本会静默接受并改写文件（Δ+1,635 B），门上就是空气。
        # 更根本的原因：R458 补井壁**之前**，输入 VMF 四向本来就都没有遮挡，门面在这份几何里根本不可观测——
        # 它来自生成器的构造不变量（轿厢恒在楼梯井 +x 边缘，_ecx = holeX1 - 72），只能由调用方显式给出。
        if door_side_opt == 'auto':
            raise SystemExit(
                '[R458] 拒绝 auto 门面判定：本工程地图四向 floor_probe 恒平票，auto 只是按字典顺序取第一个，'
                '不是几何证据；补井壁前四个侧面也都没有遮挡，门面在本几何里不可观测。'
                '请显式传 --door-side（coord2map 链固定 +x，依据 _ecx = holeX1 - 72）。')
        if door_side_opt != 'auto' and door_side_opt in axes:
            best_side = door_side_opt
            best_len = side_scores.get(best_side, 0)
            print('  门面由 --door-side 指定：%s' % best_side)
            # 【R465】前置不变量：显式指定的门面必须真的有可站立地面。
            # 为什么必须拦：本脚本会照 best_side 去轿厢那一侧开 64u 门洞并补竖井壁；
            # 若该侧本来就没有地板（floor_probe 判 0），门就等于开在空气里——几何能编译、nav 也能跑，
            # 但玩家一迈出去就掉图。这种错误以前是静默发生的，这里改成直接失败并写清四向评分。
            if best_len <= 0:
                raise SystemExit(
                    '[R458] 门面自检失败：--door-side %s 那一侧没有可站立地面（floor_probe=%.1f），'
                    '开门会通向空气。四向评分=%s。请核对 coord2map 的轿厢机位'
                    '（_ecx = holeX1 - 72 只对应 +x 这一条构造不变量）'
                    % (best_side, best_len, side_scores))
        if not best_side:
            report['elevators'].append({'name': ev['name'], 'result': 'no_bottom_floor',
                                        'cx': cx, 'cy': cy, 'z0': z0, 'z1': z1})
            print('[R458] %s 底层四面都找不到可站立地面 → 跳过（该电梯不可用）' % ev['name'])
            continue

        # ---- 判定顶层是否有地面（决定女儿墙 or 顶层门） ----
        ax, sg = axes[best_side]
        f = face[best_side]
        lat_lo, lat_hi = (cy - 64, cy + 64) if ax == 0 else (cx - 64, cx + 64)
        top_len, _ = floor_probe(statics, ax, sg, f, lat_lo, lat_hi, z1, ztol=12.0)

        # ---- 判定该面是否真的需要补壁（面外 0..16u 的连续遮挡） ----
        gap = shield_probe(statics, ax, sg, f, lat_lo, lat_hi, z1 - 16, z1 - 16)
        if gap is None:
            gap = shield_probe(statics, ax, sg, f, lat_lo, lat_hi, (z0 + z1) / 2, (z0 + z1) / 2)

        info = {'name': ev['name'], 'cx': cx, 'cy': cy, 'z0': z0, 'z1': z1,
                'door_side': best_side, 'bottom_floor_len': best_len,
                'side_scores': side_scores,
                # 【R465】把「门面是怎么定的」写进报告，便于事后追责：
                #   door_side_source = explicit（调用方指定）/ auto（四向探针自选）
                #   door_side_floor_len = 该侧可站立地面长度，>0 才算过了前置不变量
                'door_side_source': ('explicit' if (door_side_opt != 'auto' and door_side_opt in axes) else 'auto'),
                'door_side_floor_len': best_len,
                'top_floor_len': top_len, 'existing_shield_gap': gap,
                'door_w': DOOR_W, 'door_h': DOOR_H}
        report['elevators'].append(info)
        print('[R458] %s 中心 (%.2f, %.2f) z %.1f..%.1f，登乘面=%s（四向采样 %s），顶层地面 %d，现状遮挡=%s' % (
            ev['name'], cx, cy, z0, z1, best_side,
            '/'.join('%s:%d' % (k, v) for k, v in side_scores.items()), top_len,
            ('%.1fu' % gap) if gap is not None else '无'))

        # 幂等保护：已经带 <elev>_shaft_* 的图说明跑过一次，直接跳过补壁
        already = any(e2['kv'].get('targetname', '').startswith(ev['name'] + '_shaft')
                      for e2 in ents if e2['classname'] == 'func_detail')
        if already:
            print('  [幂等] 已存在 %s_shaft_* 竖井壁，跳过规则2/3' % ev['name'])

        # ---- 规则1：轿厢该面挡板开门（两段，中间 64u 整高门洞） ----
        # 挡板 = 该电梯名下、贴在 door side 的 func_brush
        rail_name = None
        rail_sols = []
        for ent in ents:
            if ent['classname'] != 'func_brush':
                continue
            if ent['kv'].get('parentname') != ev['name']:
                continue
            for s2 in ent['solids']:
                bb = s2['bbox']
                if not bb:
                    continue
                # 贴在 door side：厚度方向的最小面距轿厢面 <1.5u
                if best_side == '+x' and abs(bb[0] - (cx + 56)) < 3:
                    rail_sols.append((ent, s2))
                elif best_side == '-x' and abs(bb[3] - (cx - 56)) < 3:
                    rail_sols.append((ent, s2))
                elif best_side == '+y' and abs(bb[1] - (cy + 56)) < 3:
                    rail_sols.append((ent, s2))
                elif best_side == '-y' and abs(bb[4] - (cy - 56)) < 3:
                    rail_sols.append((ent, s2))

        cut_count = 0
        for ent, s2 in rail_sols:
            ss, se = s2['range']
            bb = s2['bbox']
            # 已在门洞位置则跳过（重复执行时幂等）
            if best_side in ('+x', '-x'):
                ymid = (bb[1] + bb[4]) / 2
                if abs((bb[4] - bb[1]) - DOOR_W) < 2 and abs(ymid - cy) < 2:
                    continue
                ya, yb = cy - DOOR_W / 2, cy + DOOR_W / 2
                segs = [(bb[1], ya), (yb, bb[4])]
                if segs[0][1] - segs[0][0] < 4 or segs[1][1] - segs[1][0] < 4:
                    continue
                new_lines = []
                base = list(lines[ss:se + 1])
                for (p0, p1) in segs:
                    new_lines += cut_solid_half(lines, ss, se, bb, p0, p1)
                # id 需要重排，避免重复
                for k in range(len(new_lines)):
                    if ID_RE.match(new_lines[k]):
                        indent = new_lines[k][:len(new_lines[k]) - len(new_lines[k].lstrip())]
                        new_lines[k] = indent + '"id" "%d"' % gen.next()
                lines[ss:se + 1] = new_lines
                delta = len(new_lines) - (se - ss + 1)
                # 后续行号整体平移
                for ent2 in ents:
                    for s3 in ent2['solids']:
                        r = list(s3['range'])
                        if r[0] > se:
                            r[0] += delta
                            r[1] += delta
                            s3['range'] = tuple(r)
                    er = list(ent2['range'])
                    if er[0] > se:
                        er[0] += delta
                        er[1] += delta
                        ent2['range'] = tuple(er)
                cut_count += 1
                print('  规则1：轿厢挡板已开 %s 面 %du 门洞（行 %d..%d → %d 行）' % (
                    best_side, int(DOOR_W), ss, se, len(new_lines)))
                break  # 一面只切一块
            else:
                xmid = (bb[0] + bb[3]) / 2
                if abs((bb[3] - bb[0]) - DOOR_W) < 2 and abs(xmid - cx) < 2:
                    continue
                xa, xb = cx - DOOR_W / 2, cx + DOOR_W / 2
                segs = [(bb[0], xa), (xb, bb[3])]
                if segs[0][1] - segs[0][0] < 4 or segs[1][1] - segs[1][0] < 4:
                    continue
                new_lines = []
                for (p0, p1) in segs:
                    new_lines += cut_solid_half(lines, ss, se, bb, p0, p1)
                for k in range(len(new_lines)):
                    if ID_RE.match(new_lines[k]):
                        indent = new_lines[k][:len(new_lines[k]) - len(new_lines[k].lstrip())]
                        new_lines[k] = indent + '"id" "%d"' % gen.next()
                lines[ss:se + 1] = new_lines
                delta = len(new_lines) - (se - ss + 1)
                for ent2 in ents:
                    for s3 in ent2['solids']:
                        r = list(s3['range'])
                        if r[0] > se:
                            r[0] += delta
                            r[1] += delta
                            s3['range'] = tuple(r)
                    er = list(ent2['range'])
                    if er[0] > se:
                        er[0] += delta
                        er[1] += delta
                        ent2['range'] = tuple(er)
                cut_count += 1
                print('  规则1：轿厢挡板已开 %s 面 %du 门洞（行 %d..%d → %d 行）' % (
                    best_side, int(DOOR_W), ss, se, len(new_lines)))
                break

        # ---- 规则4a：清空「轿厢行程包围盒」内的 detail 刷体 ----
        # z 从 z0+20 起算：底层地面板（顶 553.5）本来就高于轿厢底 13.5u，不属于「井道侵入」。
        tv = (cx - 64 + 1, cy - 64 + 1, z0 + 20, cx + 64 - 1, cy + 64 - 1, z1 - 2)
        trims = []
        for sb in all_solids:
            if id(sb) in own:
                continue
            bb = sb['bbox']
            if not bb:
                continue
            if bb[3] <= tv[0] or bb[0] >= tv[3] or bb[4] <= tv[1] or bb[1] >= tv[4] or bb[5] <= tv[2] or bb[2] >= tv[5]:
                continue
            ent = all_ents[sb['ent']]
            if ent['classname'] not in ('func_detail', 'func_brush'):
                trims.append({'bbox': bb, 'result': 'skip_world', 'cls': ent['classname']})
                continue
            # 裁端规则：只允许「把伸进井道的那一小截切掉」——刷体一端在井道外、
            # 另一端伸进井道时，把伸进来的那端推到井道边界外 1u。
            # 候选按「切除体量占比」排序，优先保留刷体主体（R458 首版按最小深度选，
            # 会把 22u 宽的板条裁成 2.7u 薄片，形态破坏大）。
            cand = []
            eps = 0.4
            if bb[0] < tv[0] - eps and tv[0] < bb[3] < tv[3]:
                d = bb[3] - tv[0] + 1.0
                cand.append((d / max(bb[3] - bb[0], 1e-6), 3, tv[0] - 1.0, d))
            if bb[3] > tv[3] + eps and tv[0] < bb[0] < tv[3]:
                d = tv[3] - bb[0] + 1.0
                cand.append((d / max(bb[3] - bb[0], 1e-6), 0, tv[3] + 1.0, d))
            if bb[1] < tv[1] - eps and tv[1] < bb[4] < tv[4]:
                d = bb[4] - tv[1] + 1.0
                cand.append((d / max(bb[4] - bb[1], 1e-6), 4, tv[1] - 1.0, d))
            if bb[4] > tv[4] + eps and tv[1] < bb[1] < tv[4]:
                d = tv[4] - bb[1] + 1.0
                cand.append((d / max(bb[4] - bb[1], 1e-6), 1, tv[4] + 1.0, d))
            if bb[2] < tv[2] - eps and tv[2] < bb[5] < tv[5]:
                d = bb[5] - tv[2] + 1.0
                cand.append((d / max(bb[5] - bb[2], 1e-6), 5, tv[2] - 1.0, d))
            if bb[5] > tv[5] + eps and tv[2] < bb[2] < tv[5]:
                d = tv[5] - bb[2] + 1.0
                cand.append((d / max(bb[5] - bb[2], 1e-6), 2, tv[5] + 1.0, d))
            if not cand:
                trims.append({'bbox': bb, 'result': 'skip_enclose', 'cls': ent['classname']})
                continue
            frac, idx, nv, depth = min(cand)
            nb = list(bb)
            nb[idx] = nv
            nb = tuple(nb)
            clamp_planes(lines, sb['range'][0], sb['range'][1], bb, nb)
            trims.append({'bbox': bb, 'result': 'trimmed', 'new': nb, 'depth': depth})
            print('  规则4a：井道内 detail 刷体裁剪 %.1fu → x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % (
                depth, nb[0], nb[3], nb[1], nb[4], nb[2], nb[5]))
        info['travel_trims'] = [{'bbox': t['bbox'], 'result': t['result']} for t in trims]

        # ---- 规则4b：清空底层门洞走道 ----
        f = face[best_side]
        if best_side in ('+x', '-x'):
            c0, c1 = (f, f + sg * CORRIDOR_D)
            walk = (min(c0, c1), cy - DOOR_W / 2, z0, max(c0, c1), cy + DOOR_W / 2, z0 + DOOR_H)
        else:
            c0, c1 = (f, f + sg * CORRIDOR_D)
            walk = (cx - DOOR_W / 2, min(c0, c1), z0, cx + DOOR_W / 2, max(c0, c1), z0 + DOOR_H)
        for sb in all_solids:
            if id(sb) in own:
                continue
            bb = sb['bbox']
            if not bb:
                continue
            if bb[3] <= walk[0] + 1 or bb[0] >= walk[3] - 1 or bb[4] <= walk[1] + 1 or bb[1] >= walk[4] - 1 \
                    or bb[5] <= walk[2] + 1 or bb[2] >= walk[5] - 1:
                continue
            ent = all_ents[sb['ent']]
            if ent['classname'] not in ('func_detail', 'func_brush'):
                continue
            # 只处理「从走道纵深端伸进来」的横板：沿 door 法线方向退到走道尽头
            nb = list(bb)
            if best_side == '+x':
                if bb[0] < walk[3] and bb[0] > walk[0]:
                    nb[0] = walk[3] + 1
                elif bb[3] > walk[0] and bb[3] < walk[3]:
                    nb[3] = walk[0] - 1
                else:
                    continue
            elif best_side == '-x':
                if bb[3] > walk[0] and bb[3] < walk[3]:
                    nb[3] = walk[0] - 1
                elif bb[0] < walk[3] and bb[0] > walk[0]:
                    nb[0] = walk[3] + 1
                else:
                    continue
            elif best_side == '+y':
                if bb[1] < walk[4] and bb[1] > walk[1]:
                    nb[1] = walk[4] + 1
                elif bb[4] > walk[1] and bb[4] < walk[4]:
                    nb[4] = walk[1] - 1
                else:
                    continue
            else:
                if bb[4] > walk[1] and bb[4] < walk[4]:
                    nb[4] = walk[1] - 1
                elif bb[1] < walk[4] and bb[1] > walk[1]:
                    nb[1] = walk[4] + 1
                else:
                    continue
            nb = tuple(nb)
            if nb[3] - nb[0] < 8 or nb[4] - nb[1] < 8:
                continue
            clamp_planes(lines, sb['range'][0], sb['range'][1], bb, nb)
            print('  规则4b：门洞走道清障 → x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]' % (
                nb[0], nb[3], nb[1], nb[4], nb[2], nb[5]))

        # ---- 规则2/3：静态竖井壁 + 女儿墙 + 门槛板 ----
        # 门洞中心 = 轿厢中心；壁横向 = 轿厢 ±(64+MARGIN)
        if best_side in ('+x', '-x'):
            wx0 = f + sg * GAP if sg > 0 else f - GAP - WALL_T
            wx1 = wx0 + WALL_T
            wy0, wy1 = cy - 64 - MARGIN, cy + 64 + MARGIN
            dy0, dy1 = cy - DOOR_W / 2, cy + DOOR_W / 2
            wx0, wx1 = min(wx0, wx1), max(wx0, wx1)
            walls = [
                ('shaft_s', (wx0, wy0, z0, wx1, dy0, z1)),
                ('shaft_n', (wx0, dy1, z0, wx1, wy1, z1)),
                ('shaft_lintel', (wx0, dy0, z0 + DOOR_H, wx1, dy1, z1)),
            ]
            if top_len < 48:
                walls.append(('parapet', (wx0, wy0, z1, wx1, wy1, z1 + PARAPET_H)))
            else:
                # 顶层有地面：门洞上方不封，改成两段女儿墙留门
                walls[-1] = ('shaft_lintel_top', (wx0, dy0, z1 - DOOR_H, wx1, dy1, z1))
                walls.append(('parapet_s', (wx0, wy0, z1, wx1, dy0, z1 + PARAPET_H)))
                walls.append(('parapet_n', (wx0, dy1, z1, wx1, wy1, z1 + PARAPET_H)))
            thx0 = (f - 0.03) if sg > 0 else (wx0 - 5)
            thx1 = (wx0 + 5) if sg > 0 else (f + 0.03)
            thresh = ('threshold', (min(thx0, thx1), dy0, z0, max(thx0, thx1), dy1, z0 + THRESH_T))
        else:
            wy0 = f + sg * GAP if sg > 0 else f - GAP - WALL_T
            wy1 = wy0 + WALL_T
            wy0, wy1 = min(wy0, wy1), max(wy0, wy1)
            wx0, wx1 = cx - 64 - MARGIN, cx + 64 + MARGIN
            dx0, dx1 = cx - DOOR_W / 2, cx + DOOR_W / 2
            walls = [
                ('shaft_w', (wx0, wy0, z0, dx0, wy1, z1)),
                ('shaft_e', (dx1, wy0, z0, wx1, wy1, z1)),
                ('shaft_lintel', (dx0, wy0, z0 + DOOR_H, dx1, wy1, z1)),
            ]
            if top_len < 48:
                walls.append(('parapet', (wx0, wy0, z1, wx1, wy1, z1 + PARAPET_H)))
            else:
                walls = [
                    ('shaft_w', (wx0, wy0, z0, dx0, wy1, z1)),
                    ('shaft_e', (dx1, wy0, z0, wx1, wy1, z1)),
                ]
                walls.append(('parapet_w', (wx0, wy0, z1, dx0, wy1, z1 + PARAPET_H)))
                walls.append(('parapet_e', (dx1, wy0, z1, wx1, wy1, z1 + PARAPET_H)))
            thy0 = (f - 0.03) if sg > 0 else (wy0 - 5)
            thy1 = (wy0 + 5) if sg > 0 else (f + 0.03)
            thresh = ('threshold', (dx0, min(thy0, thy1), z0, dx1, max(thy0, thy1), z0 + THRESH_T))

        mat = rail_sols[0][1]['mat'] if rail_sols and rail_sols[0][1]['mat'] else 'metal/metalwall003a'
        insert_at = max(ent['range'][1] for ent in ents if ent['kv'].get('parentname') == ev['name']
                        or ent['classname'] == 'func_elevator' or ent['kv'].get('targetname', '').startswith(ev['name']))
        blk = []
        for nm, box in walls + [thresh]:
            if already:
                break
            blk += ['entity', '{', '\t"id" "%d"' % gen.next(), '\t"classname" "func_detail"',
                    '\t"targetname" "%s_%s"' % (ev['name'], nm)]
            blk += solid_text(gen, box, mat)
            blk += ['}']
            print('  规则2/3：新增 %s_%s x[%.2f,%.2f] y[%.2f,%.2f] z[%.1f,%.1f]' % (
                ev['name'], nm, box[0], box[3], box[1], box[4], box[2], box[5]))
        if not already:
            lines[insert_at + 1:insert_at + 1] = blk
            info['walls'] = [{'name': nm, 'box': box} for nm, box in walls + [thresh]]

    data = '\n'.join(lines)
    report['bytes_out'] = len(data.encode('utf-8'))
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print('[R458] 报告 → %s' % report_path)
    if apply_:
        out_path.write_bytes(data.encode('utf-8'))
        print('[R458] 写盘 %s：%d B（Δ%+d B）' % (out_path, report['bytes_out'], report['bytes_out'] - len(raw)))
    else:
        print('[R458] dry-run：未写盘（加 --apply 生效）')


if __name__ == '__main__':
    main()
