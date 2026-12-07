# -*- coding: utf-8 -*-
# R428 收口：探针结果写回三份文档（字节级）
import re
W = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
TS = '2026-12-06 00:19'

# ---- master 追加（纯 LF） ----
mp = W + r'\r88_master_plan.md'
mb = open(mp, 'rb').read(); assert len(mb) == 390840, len(mb)
mt = mb.decode('utf-8')
mt += """
### M2-15 进度（R428 island c1 微调探针，__TS__）

- **做法**：单关重建 `all15_island_r428p_c1`（`--tone-min 0.72`，输出 `D:\\L4D2_Work\\R428_probe`，不动已安装的 r426i 包）：VMF 内确认 `tonemap_global,SetAutoExposureMin,0.72`；EXIT=0。
- **关键事实**：该 BSP 15,309,812 B 与 R427 的 0.70 样板**尺寸完全相同** —— 说明 island 地形几何是确定的，两版只差实体文本 1 个字符。因此 0.70 那组四测亮度摆动（130.8–147.7）只能来自 vrad 烘焙/自动曝光状态，不是布局随机，之前「岛图随机地形」的推断在此更正。
- **结果**：连测两帧 **141.8 / 8.00%**、**140.6 / 8.47%**（基线 174.1/22.60% → 裁剪降 64.7% / 62.5%），亮度两帧全落 140–170，帧间差仅 1.2 点，明显比 0.70 稳。
- **判定**：0.72 同时满足「裁剪降幅 ≥55% + 亮度 140–170」，优于 0.70；下一轮把 0.72 落进脚本并整包重建 island 三关 + smoke，M2-15 即可关闭。
- **数据**：`D:\\L4D2_Work\\R428_probe\\probe_build.log`；图 `D:\\L4D2_Work\\shots\\r428_probe_072_{1,2}.png`。
""".replace('__TS__', TS)
ob = mt.encode('utf-8'); open(mp, 'wb').write(ob)

# ---- plan：改 R427 终止段 + 追加 R428 收口（纯 CRLF） ----
pp = W + r'\r88_autopilot_plan.md'
pb = open(pp, 'rb').read(); assert len(pb) == 569390, len(pb)
pt = pb.decode('utf-8')
old_term = ('- 本链 23:26:47 起已用约 43 分钟；island c1 微调需再跑一轮「单关样板 + 全量三关 + smoke」（约 20 分钟），剩余预算不足，'
            '按 `26.4 ①` 到点终止。下一整点 cron 从 state 的 next_action 直接开工。')
assert pt.count(old_term) == 1, ('term', pt.count(old_term))
pt = pt.replace(old_term, '- R427 收口（23:26–00:08，42 分钟）后预算仍有余量，按 26.2 同会话接力 R428 做 island c1 的 0.72 探针；整链终止原因见 R428 收口。')

padd = """
## R428 收口（2026-12-06 00:09–00:19，10 分钟）

**范围**：M2-15 island c1 `--tone-min 0.72` 单关探针（不改已安装包）。
**A0**：R427 收口后按 26.2 接力，`CLAIM_OK round=R428`；安全门沿用（RAM 4.9 GB / C 121 GB / D 145.7 GB，进程 0）。

### 1. 做法
- 直调 coord2map 建 `all15_island_r428p_c1`（`D:\\L4D2_Work\\R428_probe`，其余参数与 island 分支一致，`--tone-min 0.72`）：VMF 确认 `SetAutoExposureMin,0.72`；BSP **15,309,812 B**，与 0.70 样板同尺寸 → 岛图地形确定，两版只差 1 个字符。编译 EXIT=0，约 2.5 分钟。

### 2. 结果与判定
- 连测两帧：**141.8 / 8.00%**、**140.6 / 8.47%**（基线 174.1/22.60%，裁剪降 64.7% / 62.5%）。
- 两帧亮度全落 140–170，帧间差 1.2 点；对比 0.70 的四测（130.8–147.7，极差 16.9），0.72 更稳且双指标同时满足。
- 结论：下一轮把 `$LevelExtraArgs` 的 island c1 改成 0.72，整包重建三关 + smoke，即可关闭 M2-15。

### 3. 收口
- loose BSP 已删；进程 0；addons 10；截图哨兵与前次一致（干净）。
- **链路终止原因（26.5）**：整链 23:26:47 起共 52 分钟，剩余 3 分钟不足以再跑整包重建（约 20 分钟），按 `26.4 ①` 到点终止。
""".replace('\n', '\r\n')
pt += padd
ob2 = pt.encode('utf-8'); open(pp, 'wb').write(ob2)

# ---- state：六摘要轮转 + 插入 R428 行 + 收口/next_action ----
sp = W + r'\r88_autopilot_state.md'
sb = open(sp, 'rb').read(); assert len(sb) == 21726, len(sb)
st = sb.decode('utf-8')
lines = st.split('\r\n')

pref = ['- 最新轮次：', '- 上一轮摘要：', '- 上两轮摘要：', '- 上三轮摘要：', '- 上四轮摘要：', '- 上五轮摘要：']
idx = [i for i, l in enumerate(lines) if any(l.startswith(p) for p in pref)]
assert len(idx) == 6, idx
bodies = []
for i in idx:
    for p in pref:
        if lines[i].startswith(p):
            bodies.append(lines[i][len(p):]); break

NEW = ('R428 **M2-15 island c1 曝光微调探针（0.72 双指标通过）**：单关重建 `all15_island_r428p_c1`'
       '（BSP 15,309,812 B，与 0.70 样板同尺寸 → 岛图几何确定，差异只在曝光/烘焙），VMF 内 `SetAutoExposureMin,0.72`；'
       '连测两帧 **141.8/8.00%、140.6/8.47%**（基线 174.1/22.60%，裁剪降 64.7%/62.5%），亮度全入 140–170、帧间差 1.2 点，'
       '比 0.70 的四测（130.8–147.7）稳。下一轮改脚本并整包重建三关即可闭合 M2-15。')
lines[idx[0]:idx[5] + 1] = [
    '- 最新轮次：' + NEW,
    '- 上一轮摘要：' + bodies[0],
    '- 上两轮摘要：' + bodies[1],
    '- 上三轮摘要：' + bodies[2],
    '- 上四轮摘要：' + bodies[3],
    '- 上五轮摘要：' + bodies[4],
]

r427_i = [i for i, l in enumerate(lines) if l.startswith('- **R427 更新**：')]
assert len(r427_i) == 1, r427_i
lines.insert(r427_i[0] + 1,
             '- **R428 更新**：island c1 用 0.72 两帧 141.8/140.6、裁剪 8.00/8.47%，亮度与裁剪双指标同时满足；'
             '并证实岛图几何确定、亮度噪声来自烘焙/曝光状态。当前最弱项＝把 0.72 落进构建脚本并整包重建 island 三关；'
             '其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。')

for i, l in enumerate(lines):
    if l.startswith('- 最近轮次收口：'):
        lines[i] = ('- 最近轮次收口：R428（2026-12-06 00:09–00:19；island c1 0.72 探针双帧 141.8/140.6 达标，待整包重建）；'
                    'R427 全量见上一条')
    if l.startswith('- next_action：'):
        lines[i] = ('- next_action：把 `$LevelExtraArgs` 的 island c1 从 0.70 改成 0.72，跑 '
                    '`-Type island -Name all15_island_r428i -OutDir D:\\L4D2_Work\\ALL15_gen\\island -Compile -NavGenerate -Package -Install -Force` 全量 + smoke 三关，'
                    'c1 连测两帧确认亮度 ≥140、裁剪降幅 ≥55% 后关闭 M2-15。')

st2 = '\r\n'.join(lines)
ob3 = st2.encode('utf-8'); open(sp, 'wb').write(ob3)

for f, n in ((mp, ob), (pp, ob2), (sp, ob3)):
    t = open(f, 'rb').read().decode('utf-8')
    print(f.split('\\')[-1], 'BYTES', len(n), 'CRLF', t.count('\r\n'), 'LF', t.count('\n'))
