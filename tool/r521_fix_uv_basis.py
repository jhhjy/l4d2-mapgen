# -*- coding: utf-8 -*-
"""
r521_fix_uv_basis.py —— 修正 VMF 中所有面的纹理轴（uaxis/vaxis）

背景（这次真正查出来的根因）：
  测试场 VMF 的 222 条 side 全部共用同一组纹理轴：
      uaxis "[1 0 0 0]"   vaxis "[0 1 0 0]"
  这组轴只对「法线朝 ±Z 的水平面」合法。凡是法线朝 ±X / ±Y 的墙面，
  纹理轴里必有一条与面法线平行 → vrad 算不出光图基向量 →
  刷出 1000+ 条 "face vectors parallel to face normal. bad lighting will be produced" →
  该面光图数据是垃圾 → 实机表现为成片纯红/纯色块。
  结论：不是光照参数问题，也不是几何问题，是生成器写死了纹理轴。

本脚本做的事：
  1. 逐面从 plane 三点算真实法线（Source 约定 n = cross(p0-p1, p2-p1)）；
  2. 用参考上向量构造与法线垂直的正交基，得到 u / v；
  3. 写回 VMF，保留原有 shift 与 scale；
  4. 附带体检：报告有多少面原本是退化的（u 或 v 与法线夹角 < 5°）。

用法：
  python r521_fix_uv_basis.py <in.vmf> <out.vmf>
"""

import math
import re
import sys


def vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norm(a):
    l = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    if l < 1e-9:
        return (0.0, 0.0, 1.0), 0.0
    return (a[0] / l, a[1] / l, a[2] / l), l


def plane_normal(p0, p1, p2):
    """Source 的面法线约定：cross(p0-p1, p2-p1)。测试场顶面用它得到 +Z，已验证。"""
    n, l = norm(cross(vec_sub(p0, p1), vec_sub(p2, p1)))
    return n, l


def basis_from_normal(n):
    """给定法线，返回一组与法线垂直的正交纹理轴 (u, v)。"""
    # 参考向量不能与法线平行：竖直面用世界 Z，水平面改用 Y
    ref = (0.0, 1.0, 0.0) if abs(n[2]) > 0.9 else (0.0, 0.0, 1.0)
    u, ul = norm(cross(ref, n))
    if ul < 1e-9:
        u = (1.0, 0.0, 0.0)
    v, vl = norm(cross(n, u))
    if vl < 1e-9:
        v = (0.0, 0.0, 1.0)
    return u, v


def fmt(vec, shift, scale):
    # 注意：regex 的 group(1) 已包含左引号、group(3) 是右引号，这里只回填内容，不能再带引号
    vals = []
    for x in vec[:3]:
        if abs(x) < 1e-6:
            x = 0.0
        vals.append('{:.6f}'.format(x))
    return '[{} {} {} {}] {}'.format(vals[0], vals[1], vals[2], shift, scale)


PLANE_RE = re.compile(
    r'"plane"\s+"\((-?[0-9.]+)\s+(-?[0-9.]+)\s+(-?[0-9.]+)\)\s+'
    r'\((-?[0-9.]+)\s+(-?[0-9.]+)\s+(-?[0-9.]+)\)\s+'
    r'\((-?[0-9.]+)\s+(-?[0-9.]+)\s+\((-?[0-9.]+)\)"?'
)
# 上面的第三点括号写法容易写错，改用更宽松的整段匹配
PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)'
    r'\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)'
    r'\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)"'
)
UAXIS_RE = re.compile(r'("uaxis"\s+")(.*?)(")')
VAXIS_RE = re.compile(r'("vaxis"\s+")(.*?)(")')
AXIS_BODY_RE = re.compile(r'\[([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\]\s*([-\d.eE]+)')


def main(src, dst):
    text = open(src, 'r', encoding='utf-8', errors='replace').read()

    # 按 side 块处理，避免跨面误改
    side_re = re.compile(r'(?s)(side\r?\n\t\t\{\r?\n)(.*?)(\r?\n\t\t\})')
    fixed = 0
    bad_before = 0
    degenerate_normals = 0

    def do_side(m):
        nonlocal fixed, bad_before, degenerate_normals
        head, body, tail = m.group(1), m.group(2), m.group(3)
        pm = PLANE_RE.search(body)
        if not pm:
            return m.group(0)
        p0 = tuple(float(pm.group(i)) for i in (1, 2, 3))
        p1 = tuple(float(pm.group(i)) for i in (4, 5, 6))
        p2 = tuple(float(pm.group(i)) for i in (7, 8, 9))
        n, nl = plane_normal(p0, p1, p2)
        if nl < 1e-6:
            degenerate_normals += 1
            return m.group(0)

        # 体检：原轴是否与法线近平行
        um = AXIS_BODY_RE.search(UAXIS_RE.search(body).group(2)) if UAXIS_RE.search(body) else None
        vm = AXIS_BODY_RE.search(VAXIS_RE.search(body).group(2)) if VAXIS_RE.search(body) else None
        if um and vm:
            u = (float(um.group(1)), float(um.group(2)), float(um.group(3)))
            v = (float(vm.group(1)), float(vm.group(2)), float(vm.group(3)))
            dot_u = abs(u[0] * n[0] + u[1] * n[1] + u[2] * n[2])
            dot_v = abs(v[0] * n[0] + v[1] * n[1] + v[2] * n[2])
            if dot_u > 0.996 or dot_v > 0.996:
                bad_before += 1

        u_shift = um.group(4) if um else '0'
        u_scale = um.group(5) if um else '0.25'
        v_shift = vm.group(4) if vm else '0'
        v_scale = vm.group(5) if vm else '0.25'

        u, v = basis_from_normal(n)
        body = UAXIS_RE.sub(lambda mm: mm.group(1) + fmt(u, u_shift, u_scale) + mm.group(3), body)
        body = VAXIS_RE.sub(lambda mm: mm.group(1) + fmt(v, v_shift, v_scale) + mm.group(3), body)
        fixed += 1
        return head + body + tail

    out = side_re.sub(do_side, text)
    open(dst, 'w', encoding='utf-8', newline='\r\n').write(out)

    print('面已重算纹理轴：{}'.format(fixed))
    print('修正前退化面（轴与法线平行）：{}'.format(bad_before))
    print('退化法线（三点共线）：{}'.format(degenerate_normals))
    print('输出：{}'.format(dst))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
