# -*- coding: utf-8 -*-
"""
R561：给两条"玻璃窄巷"开天井（顶上 NODRAW 天花板切一段，让天空环境光进来）。

为什么写
--------
D2_08 / D3_05 是宽 200~320u 的玻璃夹道，全部补光手段都不灵：
  - pin13 / pin15 的补光灯被 180u 外推推进对面楼里，只给 +5
  - pin22~pin25 换材质，最亮只到 31.7
  - pin26lit 靠自造亮贴图把指标顶过 40，但观感是"整面糊成发光板"，属于糊过去
根子在几何：巷子头顶被一块 537u / 719u 厚的屋顶板封死，光进不去。
这块屋顶的**底面**是 TOOLS/TOOLSNODRAW（玩家看不见），顶面是 coord2map/roof。
所以把它沿巷道方向切掉 600u 长的一段，顶上就是空的（头顶 4255.9 处是 toolsskybox 天空盒壳），
天空环境光可以直落进巷子——这是"设计修正"，不是调材质。

做法（只动 plane 坐标，不重造 brush）
------------------------------------
对每个目标 solid（一块正轴对齐长方体）：
  - 把平面串里所有 y = ymax 的顶点值换成 holeY0 → 得到前半块 A（y0..holeY0）
  - 把平面串里所有 y = ymin 的顶点值换成 holeY1 → 得到后半块 B（holeY1..y1）
中间那段就是洞。顶点绕序不动，所以每块的法线方向仍然正确（不会内外翻 → 不会漏）。

用法
----
python make_skylight.py <输入vmf> <输出vmf>
"""
import re
import sys

# 两条巷子的机位与"要开洞的屋顶"（由 probe_ceiling.py 在 pin27 VMF 上实测得到）
# 洞的位置不再以机位为中心，而是"从巷子近端起 600u"——这样机位一定在洞里，
# 洞口也不会因为贴到屋顶板边界而被裁成一小段（上一版 D2_08 只切出 421u）。
# (名字, 巷道 y 范围(射线实测), 屋顶solid id, 屋顶 y范围, 檐口solid id)
TARGETS = [
    ('D2_08', (-98.2, 619.4),   '8831',  (-47.2, 718.4),  '8733'),
    ('D3_05', (970.2, 1981.0),  '10084', (946.2, 2005.0), '9979'),
]
HOLE_LEN = 600.0    # 洞沿巷道方向（y）长度；巷子净宽 200~543u，够光落下来

PLANE_RE = re.compile(r'"plane"\s+"(\([^)]*\)\s*\([^)]*\)\s*\([^)]*\))"')


def find_solid(text, sid):
    """按 id 找到顶层 solid 块，返回 (块起, 块止) —— 花括号配平"""
    pat = re.compile(r'\n\s*solid\s*\n\s*\{\s*\n\s*"id"\s+"' + sid + r'"')
    m = pat.search(text)
    if not m:
        return None
    j = text.find("{", m.start())
    depth = 0
    for k in range(j, len(text)):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return (m.start(), k + 1)
    return None


def move_y_in_planes(block, y_src, y_dst):
    """把块里所有 plane 顶点中 y≈y_src 的坐标改成 y_dst，其余原样"""
    def fix(mo):
        s = mo.group(1)
        def sub_pt(pm):
            x, y, z = pm.group(1), float(pm.group(2)), pm.group(3)
            if abs(y - y_src) < 0.05:
                y = y_dst
            return "(%s %.2f %s)" % (x, y, z)
        s2 = re.sub(r'\(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\)', sub_pt, s)
        return '"plane" "%s"' % s2
    return PLANE_RE.sub(fix, block)


def patch_cut_faces(block, y_const, mat='coord2map/facade_concrete'):
    """把"切出来的那面墙"（plane 三点 y 全等于 y_const 的 side）换成实墙材质，
    否则玩家从巷子里抬头/平视会看到 TOOLSNODRAW 的镂空面。"""
    out = []
    pos = 0
    pat = re.compile(r'\n(\s*)side\s*\n\s*\{')
    for m in pat.finditer(block):
        if m.start() < pos:
            continue
        j = block.find("{", m.start())
        depth = 0
        end = None
        for k in range(j, len(block)):
            if block[k] == "{":
                depth += 1
            elif block[k] == "}":
                depth -= 1
                if depth == 0:
                    end = k + 1
                    break
        if end is None:
            break
        side = block[m.start():end]
        ys = []
        for pl in PLANE_RE.findall(side):
            for pt in re.findall(r'\(([-\d\.]+) ([-\d\.]+) ([-\d\.]+)\)', pl):
                ys.append(float(pt[1]))
        if ys and all(abs(y - y_const) < 0.05 for y in ys):
            side = re.sub(r'"material"\s+"[^"]+"', '"material" "%s"' % mat, side, count=1)
        out.append((m.start(), end, side))
        pos = end
    # 逆序替换，避免位置漂移
    for s, e, side in reversed(out):
        block = block[:s] + side + block[e:]
    return block


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, 'rb').read().decode('latin-1')

    added = []
    for name, (alley0, alley1), roof_id, (y0, y1), lip_id in TARGETS:
        h0 = max(y0 + 1.0, alley0)                 # 洞的 y 起点：从巷子近端开始
        h1 = min(y1 - 1.0, h0 + HOLE_LEN)          # 洞的 y 终点：600u 长，遇屋顶板边界则截断
        if h1 - h0 < 150:
            print('  [跳过] %s 洞太小 %.1f' % (name, h1 - h0))
            continue
        print('  %s 巷子 y[%.1f,%.1f] 洞 y[%.1f,%.1f] 长 %.1f' % (name, alley0, alley1, h0, h1, h1 - h0))
        for sid in (roof_id, lip_id):
            rng = find_solid(text, sid)
            if rng is None:
                print('  [缺失] solid %s（%s）' % (sid, name))
                continue
            blk = text[rng[0]:rng[1]]
            # 先做后半块 B（用原始 ymin 定位），再做前半块 A（用原始 ymax 定位），互不干扰
            blkB = move_y_in_planes(blk, y0, h1)
            blkB = patch_cut_faces(blkB, h1)
            blkB = re.sub(r'"id"\s+"' + sid + '"', '"id" "%s_b"' % sid, blkB, count=1)
            blkA = move_y_in_planes(blk, y1, h0)
            blkA = patch_cut_faces(blkA, h0)
            blkA = re.sub(r'"id"\s+"' + sid + '"', '"id" "%s_a"' % sid, blkA, count=1)
            text = text[:rng[0]] + blkA + blkB + text[rng[1]:]
            added.append((name, sid, y0, h0, h1, y1))
            print('  %s solid %-6s → A y[%.1f,%.1f] + B y[%.1f,%.1f]（洞 %.1f~%.1f，长 %.1f）'
                  % (name, sid, y0, h0, h1, y1, h0, h1, h1 - h0))
    open(dst, 'wb').write(text.encode('latin-1'))
    print('写出 %s（切开 %d 块 solid）' % (dst, len(added)))
    return 0


if __name__ == '__main__':
    sys.exit(main())