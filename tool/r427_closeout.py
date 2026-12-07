# -*- coding: utf-8 -*-
# R427 收口：写 master（LF）/ plan（CRLF）/ state（CRLF），全部按字节级追加与定点替换
import sys

W = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
TS = sys.argv[1] if len(sys.argv) > 1 else '2026-12-06 00:08'
TSD = sys.argv[2] if len(sys.argv) > 2 else '2026-12-06'

# ---------------- 1. master 追加（纯 LF） ----------------
mp = W + r'\r88_master_plan.md'
mb = open(mp, 'rb').read()
assert len(mb) == 387257, ('master size', len(mb))
mt = mb.decode('utf-8')
assert mt.count('\r\n') == 0, 'master should be pure LF'

master_add = """
### M2-15 进度（R427 island 定标 + 全量，__TS__）

- **改动**：`tool\\build_type_campaign.ps1` 的 `$LevelExtraArgs` 增加 `'island' = @{ 1 = @('--tone-min','0.70') }`，44,608→44,907 B（纯 LF，832 行，Parser PARSE_OK）。原因：island 默认曝光下限本就是 0.9，普查 c1 出生机位 174.1/22.60% 过曝；R426 探针在旧布局扫档定 0.70（149.7/20.1% → 143.8/8.46%）。c2 12.25%、c3 2.07% 不高，不加参数。
- **样板（rule 11）**：直调 coord2map 建 `all15_island_r426i_c1`（center 22.815018,108.366500，radius 110，island 全套参数 + `--tone-min 0.70`）：VMF 11,818,070 B（VMF 内确认 `tonemap_global,SetAutoExposureMin,0.7`）、BSP 15,309,812 B、EXIT=0；置入 `left4dead2\\maps` 后 smoke `map_line=True loaded=True bad=[]`，出生机位 **146.4 / 6.81%**（基线 174.1/22.60%，裁剪 −69.9%），通过后进全量。
- **全量**：`-Type island -Name all15_island_r426i -OutDir D:\\L4D2_Work\\ALL15_gen\\island -Compile -NavGenerate -Package -Install -Force`，23:37→00:02，**EXIT=0，3/3 OK**。三关 BSP 各约 1.5 分钟编译；NAV 三关均触发「BSP 被 nav_generate 改写 → 自动重跑第二遍对齐」（既有机制），最终 NAV OK。
- **产物**：VMF 11,818,070 / 12,038,618 / 12,156,209 B；BSP **16,799,816 / 18,157,988 / 18,174,028 B**；NAV **5,129,363 / 6,141,556 / 5,438,051 B**；VPK **78,606,486 B** 已安装（旧 `all15_island_r421i_campaign.vpk` 78,615,316 B 归档 `D:\\L4D2_Work\\archive\\addons_dup\\R427\\`，addons 保持 10）。
- **校验**：vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED；3 条 ERROR 全是可选清理步骤 `ModuleNotFoundError: No module named 'srctools'`（每关 1 条）；NAV 阶段工程/游戏 BSP 与 NAV 同哈希逐关 True；`left4dead2\\maps` 无 loose 残留。
- **smoke**：清空 console 后 `--tag all15_island_r426i --maps all15_island_r426i_c1,all15_island_r426i_c2,all15_island_r426i_c3`，3/3 `map_line=True`、`loaded=True`、`bad=[]`（报告 `reports\\r339_all15_island_r426i_smoke.json`）。
- **出生机位曝光（同口径）**：c1 174.1/22.60% → **135.5 / 7.36%**（裁剪 −67.4%，但亮度低于 140 目标带 4.5 点）；c2 131.3/12.25% → 140.7/12.84%、c3 110.0/2.07% → 103.4/2.05%（两关未加 tone 参数，漂移来自重编译与自动曝光状态，不能算改动效果）。
- **抖动说明**：同一 c1 在单关样板测得 146.4、整包重建后测得 135.5——岛图每轮生成/烘焙的取景与光照有约 ±10 点抖动，单帧读数只能当区间估计，不能当精确值。
- **判定**：M2-15 三类（wheat / metro / island）均完成全量替换，过曝图裁剪降幅 66–70%；wheat/metro 全部入 140–170，**island c1 亮度 135.5 差 4.5 点未入带**，作为唯一残留微调项交下一轮（0.72–0.75 之间做「亮度入带 vs 裁剪 ≥55%」取舍）。
- **数据**：`D:\\L4D2_Work\\R427_build\\campaign.log`、`r427_island_exposure.json`、`sample.log`；图 `D:\\L4D2_Work\\shots\\r339_all15_island_r426i_c{1,2,3}.png`。
""".replace('__TS__', TS)

if not mt.endswith('\n'):
    mt += '\n'
mt += master_add
ob = mt.encode('utf-8')
open(mp, 'wb').write(ob)
print('MASTER_OK', len(mb), '->', len(ob), 'LF', mt.count('\n'), 'CRLF', mt.count('\r\n'))

# ---------------- 2. plan 追加（纯 CRLF） ----------------
pp = W + r'\r88_autopilot_plan.md'
pb = open(pp, 'rb').read()
assert len(pb) == 565397, ('plan size', len(pb))
pt = pb.decode('utf-8')
assert pt.count('\r\n') == pt.count('\n'), 'plan should be pure CRLF'

plan_add = """

## R427 收口（2026-12-05 23:26–__TS__，约 43 分钟）

**范围**：M2-15 island 定标 + 三关全量 + smoke，M2-15 三类全量完成。
**A0 闸门**：环境先落在 vm（无 D 盘/无 L4D2），第一步 switch 回本机；锁不存在 → 23:26:37 判定可开工，23:26:47 `CLAIM_OK round=R427`；安全门 RAM 4.91 GB / C 121.01 GB / D 145.69 GB / 阻塞进程 0。

### 1. 改动（一处，已备份）
- `tool\\build_type_campaign.ps1` 的 `$LevelExtraArgs` 增加 island c1 的 `--tone-min 0.70`（带中文注释），44,608→44,907 B，纯 LF 832 行，Parser `PARSE_OK`。回滚：`D:\\L4D2_Work\\R427_backup\\build_type_campaign.ps1.pre`。

### 2. 样板（rule 11）
- 直调 coord2map 建 `all15_island_r426i_c1`，参数与脚本 island 分支逐项一致，加 `--tone-min 0.70`：VMF 11,818,070 B（`tonemap_global,SetAutoExposureMin,0.7` 已在 VMF 内）、BSP 15,309,812 B、EXIT=0（`D:\\L4D2_Work\\R427_build\\sample.log`），编译约 2 分钟。
- 坑复现：BSP 只在工程目录时 smoke 无法加载，按 R426 记录先复制到 `left4dead2\\maps` 再跑；smoke `map_line=True loaded=True bad=[]`，出生机位 **146.4 / 6.81%**（−69.9%），通过后删除 loose。

### 3. 全量三关
- 23:37 起、00:02 完，**EXIT=0，3/3 OK**（日志 `D:\\L4D2_Work\\R427_build\\campaign.log`，约 32 KB）。
- BSP **16,799,816 / 18,157,988 / 18,174,028 B**；NAV **5,129,363 / 6,141,556 / 5,438,051 B**；VPK **78,606,486 B** 已安装；旧 r421i 包归档 `addons_dup\\R427`，addons 10。
- 三关 NAV 都触发「BSP 被 nav_generate 改写（约 1,490,004 B）→ 自动重跑第二遍对齐」，与 R426 metro 相同，属既有机制。
- vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED；3 条 ERROR 均为可选清理步骤缺 `srctools`。

### 4. smoke 与曝光
- 3/3 `map_line=True`、`bad=[]`（`reports\\r339_all15_island_r426i_smoke.json`）；截图 1,916,629 / 1,885,889 / 1,809,569 B。

| 关 | 基线（r421i） | 现在（r426i） | 裁剪降幅 | 判定 |
|---|---|---|---|---|
| c1 | 174.1 / 22.60% | **135.5 / 7.36%** | −67.4% | 裁剪达标；亮度低 4.5 点 |
| c2 | 131.3 / 12.25% | 140.7 / 12.84% | 未压 | 未加参数，重编译漂移 |
| c3 | 110.0 / 2.07% | 103.4 / 2.05% | 未压 | 同上 |

- 抖动：同一 c1，单关样板 146.4 vs 整包 135.5，差 10.9 点。岛图每轮生成/烘焙的取景与光照有 ±10 点级抖动，说明「亮度入带」对岛图只能按区间看。

### 5. 判定与残留
- M2-15 三类全量完成，wheat/metro 达标，island c1 仅亮度差 4.5 点；不夸大，记为残留项。
- 下一轮做法：island c1 tone-min 试 0.72/0.75，先单关样板量一次，再决定是否整包重建；若两者一个亮度刚好入带、一个裁剪刚好过线，取「裁剪优先」并在 master 记口径微调。

### 6. 收口检查
- 进程 0；addons 10；maps loose 0；截图哨兵「干净」；回收站只记录不代清。

### 7. 链路终止原因（26.5）
- 本链 23:26:47 起已用约 43 分钟；island c1 微调需再跑一轮「单关样板 + 全量三关 + smoke」（约 20 分钟），剩余预算不足，按 `26.4 ①` 到点终止。下一整点 cron 从 state 的 next_action 直接开工。
""".replace('__TS__', TS)
pt2 = pt + plan_add.replace('\n', '\r\n')
ob2 = pt2.encode('utf-8')
open(pp, 'wb').write(ob2)
print('PLAN_OK', len(pb), '->', len(ob2), 'CRLF', pt2.count('\r\n'), 'LF', pt2.count('\n'))

# ---------------- 3. state 定点更新（纯 CRLF） ----------------
sp = W + r'\r88_autopilot_state.md'
sb = open(sp, 'rb').read()
assert len(sb) == 20969, ('state size', len(sb))
st = sb.decode('utf-8')
assert st.count('\r\n') == st.count('\n'), 'state should be pure CRLF'
lines = st.split('\r\n')

pref = ['- 最新轮次：', '- 上一轮摘要：', '- 上两轮摘要：', '- 上三轮摘要：', '- 上四轮摘要：', '- 上五轮摘要：']
idx = [i for i, l in enumerate(lines) if any(l.startswith(p) for p in pref)]
assert len(idx) == 6, ('summary lines', idx)
bodies = []
for i in idx:
    for p in pref:
        if lines[i].startswith(p):
            bodies.append(lines[i][len(p):])
            break

NEW427 = ('R427 **M2-15 island 定标 + 三关全量（3/3 类型完成）**：`$LevelExtraArgs` 增加 island c1 `--tone-min 0.70`'
          '（44,608→44,907 B，纯 LF，PARSE_OK）；样板 c1 重建 + smoke 146.4/6.81% 通过后，全量 `all15_island_r426i` 3/3 OK：'
          'BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,363 / 6,141,556 / 5,438,051 B、VPK **78,606,486 B** 已装'
          '（旧 r421i 包归档 `addons_dup\\R427`，addons 10）、vbsp 0 LEAK/0 FATAL/0 UNBOUNDED（3 条 ERROR 均为可选清理步骤缺 srctools）、'
          'smoke 3/3 `map_line=True bad=[]`；出生机位 c1 174.1/22.60%→**135.5/7.36%**（裁剪 −67.4%，亮度低于 140 下限 4.5 点，'
          '且岛图单帧抖动约 ±10 点）、c2 131.3/12.25%→140.7/12.84%、c3 110.0/2.07%→103.4/2.05%（两关未加 tone 参数，属重编译漂移）。')

newlines = [
    '- 最新轮次：' + NEW427,
    '- 上一轮摘要：' + bodies[0],
    '- 上两轮摘要：' + bodies[1],
    '- 上三轮摘要：' + bodies[2],
    '- 上四轮摘要：' + bodies[3],
    '- 上五轮摘要：' + bodies[4],
]
lines[idx[0]:idx[5] + 1] = newlines

# 最弱项追加在 R426 更新之后
r426_i = [i for i, l in enumerate(lines) if l.startswith('- **R426 更新**：')]
assert len(r426_i) == 1, ('R426 line', r426_i)
lines.insert(r426_i[0] + 1,
             '- **R427 更新**：M2-15 三类全量完成（wheat / metro / island），仅 island c1 亮度 135.5 比 140 下限低 4.5 点（裁剪 −67.4% 已达标），'
             '且岛图单帧抖动 ±10 点，下一轮在 0.72–0.75 间试一次并做「亮度入带 vs 裁剪 ≥55%」取舍。'
             '当前最弱项＝island c1 亮度微调；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。')

# 收口行与 next_action
for i, l in enumerate(lines):
    if l.startswith('- 最近轮次收口：'):
        lines[i] = ('- 最近轮次收口：R427（2026-12-05 23:26–' + TS + '；M2-15 island 三关全量，c1 裁剪 −67.4%、亮度 135.5 差 4.5 点；'
                    'addons 10、VPK 78,606,486 B）')
    if l.startswith('- next_action：'):
        lines[i] = ('- next_action：把 `$LevelExtraArgs` 的 island c1 从 0.70 改到 0.72（或 0.75），先重建 island c1 单关样板 + smoke 量亮度；'
                    '若入 140–170 且裁剪降幅仍 ≥55% 就整包重建三关 + smoke 收口；否则在 0.70/0.72/0.75 中取「裁剪优先」的最优版，并在 master 记口径微调。')

st2 = '\r\n'.join(lines)
ob3 = st2.encode('utf-8')
open(sp, 'wb').write(ob3)
print('STATE_OK', len(sb), '->', len(ob3), 'CRLF', st2.count('\r\n'), 'LF', st2.count('\n'))
