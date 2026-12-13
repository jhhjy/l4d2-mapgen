# -*- coding: utf-8 -*-
"""
r521_uv_fix.py —— 把世界刷每一面的 UV 轴改成「落在面内」，治 vrad 的
`warning - face vectors parallel to face normal. bad lighting will be produced`

病因（本轮实测）：测试场 216 个世界面里有 144 个（66.7%）的 uaxis/vaxis 与面法线不垂直，
也就是墙面用了世界对齐的 UV（u 沿 +X、v 沿 +Y 那种），而面本身是竖墙 → UV 轴戳进法线里，
lightmap 轴退化，vrad 直接报 734 条告警、这些面建不出光照，出图就是"整场平光 + 整面纯红 + 竖条纹"。
对照：首图 c32 只有 108/9866（1.1%）病态，说明生成器在首图那条路径上已经按面算过 UV，测试场这批刷没走同一套。

修法（不猜、可复算）：
  面法线 n；
  - 近水平面（|n.z|>0.999）：u=(1,0,0)，v=(0,1,0)；
  - 其余：u = normalize(cross(UP, n))（面内水平方向），v = cross(n, u)（面内另一正交方向）。
  两个轴都严格在面内 ⇒ n·u = n·v = 0，vrad 不再告警；UV 缩放沿用原值，不破坏贴图密度。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from srctools import Keyvalues
from srctools.vmf import VMF as _VMF, UVAxis
from srctools.math import Vec

UP = Vec(0, 0, 1)


def fix_one(path):
    text = Path(path).read_text(encoding='utf-8', errors='replace')
    vmf = _VMF.parse(Keyvalues.parse(text, flags={'allow_escapes': False}))

    tot = bad = fixed = 0
    for brush in vmf.iter_wbrushes():
        for s in brush.sides:
            tot += 1
            n = s.normal()
            u0 = Vec(s.uaxis.x, s.uaxis.y, s.uaxis.z).norm()
            v0 = Vec(s.vaxis.x, s.vaxis.y, s.vaxis.z).norm()
            if abs(n.dot(u0)) <= 0.01 and abs(n.dot(v0)) <= 0.01:
                continue                      # 本来就合格，不动
            bad += 1

            if abs(n.z) > 0.999:
                u = Vec(1, 0, 0)
            else:
                u = UP.cross(n)
                if u.mag() < 1e-6:              # 退化兜底
                    u = Vec(1, 0, 0)
                u = u.norm()
            v = n.cross(u).norm()

            su = getattr(s.uaxis, 'scale', 0.25) or 0.25
            sv = getattr(s.vaxis, 'scale', 0.25) or 0.25
            s.uaxis = UVAxis(u.x, u.y, u.z, 0.0, su)
            s.vaxis = UVAxis(v.x, v.y, v.z, 0.0, sv)
            fixed += 1

    out = Path(path)
    out.write_text(vmf.export(), encoding='utf-8')
    return tot, bad, fixed


def check(path):
    """回读复核：病态面必须降到 0。"""
    vmf = _VMF.parse(Keyvalues.parse(Path(path).read_text(encoding='utf-8', errors='replace'),
                                     flags={'allow_escapes': False}))
    tot = bad = 0
    for brush in vmf.iter_wbrushes():
        for s in brush.sides:
            tot += 1
            n = s.normal()
            u = Vec(s.uaxis.x, s.uaxis.y, s.uaxis.z).norm()
            v = Vec(s.vaxis.x, s.vaxis.y, s.vaxis.z).norm()
            if abs(n.dot(u)) > 0.01 or abs(n.dot(v)) > 0.01:
                bad += 1
    return tot, bad


if __name__ == '__main__':
    for tag in ('A', 'B'):
        p = r'D:\L4D2_Work\_r517\light_test\r521_light%s.vmf' % tag
        tot, bad, fixed = fix_one(p)
        t2, b2 = check(p)
        print('light%s：面 %d，改前病态 %d，已改 %d；回读复核 面 %d 病态 %d' % (tag, tot, bad, fixed, t2, b2))
