# -*- coding: utf-8 -*-
"""r570_make_plan.py —— 生成 R570 玻璃专项实拍机位表（旧 15 站回归 + 10 站玻璃专项）。

用法：python tool/r570_make_plan.py <old_plan.json> <out_plan.json>
说明：旧 15 站原样保留，避免破坏 R569 基线；新站按塔心 world(-3404.409,-3370) gz=483 计算，
      朝向统一由 origin/look 求 pitch/yaw（Source：pitch 正向下，yaw 0=+X 东、90=+Y 北）。
"""
import json
import math
import sys


def ang(o, l):
    dx, dy, dz = (l[i] - o[i] for i in range(3))
    yaw = math.degrees(math.atan2(dy, dx)) % 360.0
    pitch = -math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return round(pitch, 1), round(yaw, 1)


def main():
    old_path, out_path = sys.argv[1], sys.argv[2]
    plan = json.load(open(old_path, encoding='utf-8'))
    plan['meta']['note'] = ('R570-c3（seed 3004）：R569 15 站回归 + 10 站玻璃专项'
                            '（F8 四面落地玻璃、F7 西翼落地玻璃、F3 玻璃廊桥门洞/桥内/东西外景、西立面玻璃带）')
    cx, cy, gz = -3404, -3370, 483

    def L(x, y, z):
        """塔局部坐标（x 东、y 北、z 相对塔基）→ 世界整数坐标。"""
        return [cx + int(round(x)), cy + int(round(y)), gz + int(round(z))]

    specs = [
        ('glass_f8_w', L(-690, 0, 1216), L(-1000, 0, 1212), 95,
         'F8 观景厅西侧：室内贴窗向西看，验证四面落地玻璃半透明与窗框/城市外景'),
        ('glass_f8_n', L(-550, 580, 1216), L(-550, 1000, 1196), 95,
         'F8 观景厅北侧：室内贴窗向北看，验证落地玻璃通透度（高于北侧合成楼屋顶）'),
        ('glass_f8_e', L(690, 0, 1216), L(1000, 0, 1212), 95,
         'F8 观景厅东侧：室内贴窗向东看，验证东立面落地玻璃与竖梃'),
        ('glass_f8_s', L(-550, -580, 1216), L(-550, -1000, 1196), 95,
         'F8 观景厅南侧：室内贴窗向南看，验证南立面落地玻璃与城市外景'),
        ('glass_f7_w', L(-710, 260, 1072), L(-1000, 260, 1068), 95,
         'F7 西翼落地玻璃：室内向西看，验证 F7+F8 两层通高玻璃带'),
        ('glass_bridge_door', L(-584, 730, 496), L(-584, 960, 492), 100,
         'F3 西北会议室北门洞：室内向北看穿门洞进玻璃廊桥，验证门洞净空与玻璃廊桥构图'),
        ('glass_bridge_in', L(-584, 840, 496), L(-584, 976, 490), 100,
         'F3 玻璃廊桥桥内：站在桥面中央向北看端头玻璃与两侧玻璃/刚架'),
        ('glass_ext_w_band', [cx - 1100, cy, 1590], [cx - 800, cy, 1625], 95,
         '西立面外景：马路对面看 F7 西翼 + F8 四面玻璃带（真透明 vs 原烘焙贴图）'),
        ('glass_bridge_ext_e', L(-196, 880, 478), L(-584, 892, 478), 95,
         '玻璃廊桥东侧外景：塔北间隙向东回看廊桥侧面玻璃与铝刚架'),
        ('glass_bridge_ext_w', L(-1016, 892, 474), L(-584, 892, 474), 95,
         '玻璃廊桥西侧外景：塔北间隙向西看廊桥侧面玻璃与两端衔接'),
    ]
    for k, (tag, o, l, fov, note) in enumerate(specs):
        pitch, yaw = ang(o, l)
        plan['cameras'].append({
            'pvc': 'pvc_c3_' + tag,
            'dim': 'R570c3',
            'tag': tag,
            'cat': 'glass',
            'dir': '前',
            'origin': o,
            'look': l,
            'fov': fov,
            'pitch': pitch,
            'yaw': yaw,
            'angles': [pitch, yaw, 0.0],
            'global_no': len(plan['cameras']) + 1,
            'note': note,
        })
    plan['meta']['r570_glass_stations'] = len(specs)
    plan['meta']['total_stations'] = len(plan['cameras'])
    json.dump(plan, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('stations=%d -> %s' % (len(plan['cameras']), out_path))
    for c in plan['cameras'][-len(specs):]:
        print(' ', c['tag'], c['origin'], 'look', c['look'], 'pitch/yaw', c['pitch'], c['yaw'])


if __name__ == '__main__':
    main()