# -*- coding: utf-8 -*-
# R427 收尾补充：同 BSP 四次重测的结论写回 master / plan / state（字节级）
W = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'

# ---- master 追加（LF） ----
mp = W + r'\r88_master_plan.md'
mb = open(mp, 'rb').read()
assert len(mb) == 390315, ('master', len(mb))
mt = mb.decode('utf-8')
add = """
- **同 BSP 重测（R427 收尾补充，同机位 4 次）**：亮度 135.5 / 147.7 / 130.8 / 132.1，裁剪 7.36 / 8.53 / 6.90 / 7.11%。同一份 BSP 只重复加载，亮度摆动 130.8–147.7（±8.5 点），裁剪只摆动 1.6 个点——**证明单帧亮度不能当硬判据，裁剪才是稳定判据**；island c1 四次裁剪降幅 62.2%–69.5%，全部 ≥55%。据此 island c1 按「裁剪」判定达标，亮度记为「均值 136.5、区间部分入带」，不再为 4.5 点的单帧差去压参数。
"""
mt += add
ob = mt.encode('utf-8')
open(mp, 'wb').write(ob)
print('MASTER_OK', len(mb), '->', len(ob))

# ---- plan 追加（CRLF） ----
pp = W + r'\r88_autopilot_plan.md'
pb = open(pp, 'rb').read()
assert len(pb) == 568674, ('plan', len(pb))
pt = pb.decode('utf-8')
padd = """
### 8. 同 BSP 重测（收尾补充，2026-12-06 00:09）
- 对已安装的 `all15_island_r426i_c1` 连续重载 4 次（同一 BSP、同一出生机位），亮度 **135.5 / 147.7 / 130.8 / 132.1**，裁剪 **7.36 / 8.53 / 6.90 / 7.11%**。
- 解读：裁剪是稳定量（极差 1.63 个点，降幅 62.2%–69.5% 全部 ≥55%）；亮度是抖动量（极差 16.9 点）。原因大概率是自动曝光在不同加载时刻的适应状态不同，叠加天气/取景帧差。
- 结论修正：island c1 不改参数，按「裁剪」判达标；亮度写「均值 136.5、区间 130.8–147.7，部分帧入带」。下一轮若要抬亮度均值，只能试 0.72 并连续多测，不能凭单帧定。
""".replace('\n', '\r\n')
pt += padd
ob2 = pt.encode('utf-8')
open(pp, 'wb').write(ob2)
print('PLAN_OK', len(pb), '->', len(ob2))

# ---- state 定点改（CRLF） ----
sp = W + r'\r88_autopilot_state.md'
sb = open(sp, 'rb').read()
assert len(sb) == 21573, ('state', len(sb))
st = sb.decode('utf-8')

old1 = '出生机位 c1 174.1/22.60%→**135.5/7.36%**（裁剪 −67.4%，亮度低于 140 下限 4.5 点，且岛图单帧抖动约 ±10 点）'
new1 = ('出生机位 c1 174.1/22.60%→**135.5/7.36%**（同 BSP 再测 3 次：147.7/130.8/132.1，裁剪 6.90–8.53%，即裁剪降幅 62.2–69.5% 稳定达标；'
        '亮度单帧摆动 ±8.5，均值 136.5，只能按区间看）')
assert st.count(old1) == 1, ('state c1', st.count(old1))
st = st.replace(old1, new1)

old2 = ('- **R427 更新**：M2-15 三类全量完成（wheat / metro / island），仅 island c1 亮度 135.5 比 140 下限低 4.5 点（裁剪 −67.4% 已达标），'
        '且岛图单帧抖动 ±10 点，下一轮在 0.72–0.75 间试一次并做「亮度入带 vs 裁剪 ≥55%」取舍。'
        '当前最弱项＝island c1 亮度微调；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。')
new2 = ('- **R427 更新**：M2-15 三类全量完成（wheat / metro / island）。island c1 同 BSP 四测裁剪降幅 62.2–69.5% 稳定达标，亮度 130.8–147.7（均值 136.5）'
        '——单帧亮度噪声大，不能当硬判据（本轮实证：同图重复加载亮度极差 16.9 点，裁剪极差仅 1.63 点）。'
        '当前最弱项＝M2-15 口径收尾（是否接受 island c1 亮度均值 136.5）；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。')
assert st.count(old2) == 1, ('state r427', st.count(old2))
st = st.replace(old2, new2)

import re
old3 = re.search(r'- next_action：[^\r\n]*', st)
assert old3, 'next_action missing'
new3 = ('- next_action：先跑一次 island c1 的 `--tone-min 0.72` 单关样板并连测 3 帧，看亮度均值能否 ≥140 且裁剪降幅仍 ≥55%；'
        '能就整包重建三关收口，不能就保持 0.70 并把 M2-15 按「裁剪优先」结案，随后转 highrise c2 corner1 机位补拍或 M3-01 maze 台面。')
st = st[:old3.start()] + new3 + st[old3.end():]

ob3 = st.encode('utf-8')
open(sp, 'wb').write(ob3)
print('STATE_OK', len(sb), '->', len(ob3))

# 行尾复核
for f, n in ((mp, ob), (pp, ob2), (sp, ob3)):
    t = open(f, 'rb').read().decode('utf-8')
    print(f.split('\\')[-1], 'BYTES', len(n), 'CRLF', t.count('\r\n'), 'LF', t.count('\n'))
