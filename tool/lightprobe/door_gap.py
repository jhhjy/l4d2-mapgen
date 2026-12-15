# -*- coding: utf-8 -*-
"""【实验性工具，不是门禁输入】按真实 brush 几何尝试量门洞净宽。

【结论先说】2026-12-16 在 pin34 上对 3 扇门验证：只有 checkpoint#1 的 X 轴量到
53.16u（真值 56.00，差 2.84 —— 右垛那笔 6 面 facade_concrete 的顶点伸到 -1017.60，
说明洞口边缘有约 2.8u 的实心侵入，但"净宽"仍不是这个数）；checkpoint#2 量到 0.00u、
rescue#3 量到 77.62u，都错。原因：门洞边缘在细节化街道里有线脚、金属包边、贴墙装饰，
"取最近的两笔有厚度的刷子当门垛"这个启发式不成立。
所以：**门禁仍以 .gen.stats.json 的 doorClearWidth 为权威**（生成器声明值，已两次逐面人工
核对 56.00u）。本工具只作诊断，输出必须人工判读，禁止直接喂 gate。
长期正解：让生成器在 .gen.stats.json 里直接写出四个垛面坐标，gate 做"声明值 == 坐标差"+
"垛面处确有实心 brush"两项校验，不再从几何反推。

【原始用途】qprobe.py 403-437 行用 rad=radians(yaw-90) 当"右手方向"，本生成器的门在这个
约定下量到的是门洞"穿透方向"（墙厚方向），不是宽度方向；还把所有法线与该轴对齐的竖直面
都当门垛，于是墙背面、trigger 触发体、门前地面片都被算进去 —— D1 那扇真实 56.00u 的门
被报成 40.0u，D2 那扇报成 104.0u。

【算法】只认实心 brush：
  1. 用 brush_aabb 求每笔 brush 的真实 AABB（plane 三点不是顶点，直接用会偏大 3~4u）；
  2. 只留 z 跨度覆盖"洞口高度中点"（门 origin.z + 64u）的 brush；
  3. 排除 TOOLS 系（toolstrigger / nodraw / clip）与 trigger_*、func_brush 内的 solid；
  4. 沿 X：左 = 所有 x_max<=ox 里最大的 x_max，右 = 所有 x_min>=ox 里最小的 x_min；gap=右-左；
     沿 Y 同理；
  5. 净宽 = 两轴里 gap∈[24,200] 的那个；两轴都合格取小的（门洞一定比墙厚窄）。

用法:
  python door_gap.py <vmf> [--json out.json]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brush_aabb import parse_brushes  # noqa: E402

SKIP_MAT = ('tools/', 'toolstrigger', 'playerclip', 'clip', 'blocklight', 'skybox', 'nodraw')
TOL = 0.6
# 门洞高 128u（洞口 295→423 这类），真正的门垛必须至少覆盖大半个洞口高度；
# 街道上大量装饰件（人行道板 16u、立面线脚 8~20u）也落在洞口高度区间里，
# 不按"竖向跨度"过滤就会把它们当成右垛 —— 实测 D1 门因此被量成 3.11u。
MIN_JAMB_ZSPAN = 96.0


def gap_along(brushes, axis, ox, oy, oz):
    """返回 (gap, left_brush, right_brush)，axis=0 为 X、1 为 Y。"""
    lo_edge, hi_edge = (0, 3) if axis == 0 else (1, 4)
    o = ox if axis == 0 else oy
    left = None
    right = None
    for b in brushes:
        mat, owner = b['mat'], b['owner']
        if any(s in mat for s in SKIP_MAT) or owner.startswith('trigger') or owner == 'func_brush':
            continue
        bb = b['bbox']
        if not (bb[2] - TOL <= oz <= bb[5] + TOL):      # 不覆盖洞口高度
            continue
        if bb[5] - bb[2] < MIN_JAMB_ZSPAN:              # 薄装饰件不当门垛
            continue
        # 跨过原点（两侧都超出 TOL）的刷子既不是左垛也不是右垛，两条判断自然都不满足；
        # 注意不能把"边正好落在原点"的墙垛排除掉 —— 门 origin 就在左垛内表面上。
        if bb[hi_edge] <= o + TOL:
            if left is None or bb[hi_edge] > left['bbox'][hi_edge]:
                left = b
        elif bb[lo_edge] >= o - TOL:
            if right is None or bb[lo_edge] < right['bbox'][lo_edge]:
                right = b
    if left is not None and right is not None:
        return (right['bbox'][lo_edge] - left['bbox'][hi_edge], left, right)
    return (None, left, right)


def main():
    vmf = sys.argv[1]
    out_json = None
    if '--json' in sys.argv:
        out_json = sys.argv[sys.argv.index('--json') + 1]

    text = open(vmf, 'rb').read().decode('latin-1')

    # 门坐标：优先 .gen.stats.json（生成器写的权威原点），z 从 VMF 门实体 origin 取
    ents = []
    for m in re.finditer(r'entity\s*\{(.*?)\n\}', text, re.S):
        blk = m.group(1)
        cls = re.search(r'"classname"\s+"([^"]+)"', blk)
        org = re.search(r'"origin"\s+"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)"', blk)
        if cls and org and ('door' in cls.group(1) or 'checkpoint' in cls.group(1)):
            ents.append((cls.group(1), float(org.group(1)), float(org.group(2)), float(org.group(3))))

    doors = []
    stats_path = os.path.splitext(vmf)[0] + '.gen.stats.json'
    if os.path.exists(stats_path):
        doc = json.load(open(stats_path, 'r', encoding='utf-8'))
        for k, sd in enumerate(doc.get('doors') or []):
            ox, oy = float(sd['ox']), float(sd['oy'])
            z = None
            for cls, ex, ey, ez in ents:      # 找 2D 最近的门实体
                if abs(ex - ox) < 8 and abs(ey - oy) < 8:
                    z = ez
                    break
            doors.append({'name': '%s#%d' % (sd.get('kind', 'door'), k + 1),
                          'x': ox, 'y': oy, 'z': z if z is not None else 295.0,
                          'declared': sd.get('width')})
    for cls, ex, ey, ez in ents:
        if any(abs(ex - d['x']) < 8 and abs(ey - d['y']) < 8 for d in doors):
            continue
        doors.append({'name': cls, 'x': ex, 'y': ey, 'z': ez, 'declared': None})

    brushes = parse_brushes(text)
    print('VMF %s' % os.path.basename(vmf))
    print('brush %d 笔，门 %d 扇' % (len(brushes), len(doors)))

    result = []
    for d in doors:
        oz = d['z'] + 64.0          # 洞口高度中点：门 origin 在洞口底面
        gx, lx, rx = gap_along(brushes, 0, d['x'], d['y'], oz)
        gy, ly, ry = gap_along(brushes, 1, d['x'], d['y'], oz)
        cand = []
        for axis, g in (('X', gx), ('Y', gy)):
            if g is not None and 24 <= g <= 200:
                cand.append((g, axis))
        cand.sort()
        width, axis_used = (cand[0] if cand else (None, None))

        print('')
        print('%s  origin(%.2f, %.2f, %.2f)  量测高度 z=%.1f  声明宽 %s' % (
            d['name'], d['x'], d['y'], d['z'], oz, d['declared']))
        for axis, g, l, r in (('X', gx, lx, rx), ('Y', gy, ly, ry)):
            if g is None:
                print('  沿 %s: UNKNOWN（左右垛不齐）' % axis)
                continue
            print('  沿 %s: %.2f' % (axis, g))
            if l is not None and r is not None:
                e = 3 if axis == 'X' else 4
                e2 = 0 if axis == 'X' else 1
                print('    左/下 %-28s 边 %.2f   |   右/上 %-28s 边 %.2f' % (
                    l['mat'], l['bbox'][e], r['mat'], r['bbox'][e2]))
        print('  → 净宽 %s u（%s 轴）%s' % (
            ('%.2f' % width) if width is not None else 'UNKNOWN', axis_used or '-',
            '' if (width is None or not d['declared']) else
            ('  Δ声明 %.2f' % (width - float(d['declared'])))))
        result.append({'name': d['name'], 'origin': [d['x'], d['y'], d['z']],
                       'gap_x': gx, 'gap_y': gy, 'width': width, 'axis': axis_used,
                       'declared': d['declared']})

    if out_json:
        json.dump(result, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('')
        print('已写 %s' % out_json)
    return 0


if __name__ == '__main__':
    sys.exit(main())