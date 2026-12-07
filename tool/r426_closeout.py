# -*- coding: utf-8 -*-
# R426 收口（v2）：用占位符替换，避免 % 格式化冲突
import os, datetime
REP = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
now = datetime.datetime.now()
t_end = now.strftime('%Y-%m-%d %H:%M')
hm = now.strftime('%H:%M')
minutes = int((now - datetime.datetime.strptime('2026-12-05 22:48', '%Y-%m-%d %H:%M')).total_seconds() // 60)

# ---------- master ----------
mp = os.path.join(REP, 'r88_master_plan.md')
raw = open(mp, 'rb').read()
assert raw.count(b'\r\n') == 0
block = """

### M2-15 进度（R426 全量，__TS__）

- **全量构建**：`build_type_campaign.ps1 -Type metro -Name all15_metro_r426m -OutDir D:\\L4D2_Work\\ALL15_gen\\metro -Compile -NavGenerate -Package -Install -Force`，22:57→23:20，**EXIT=0，3/3 OK**（日志 `D:\\L4D2_Work\\R426_build\\campaign.log`，34,271 B）。
- **产物**：VMF 2,370,128 / 3,339,659 / 2,867,241 B；BSP（NAV 重写后最终）**12,708,288 / 15,550,652 / 16,239,052 B**；NAV **1,480,081 / 3,298,326 / 2,211,058 B**；VPK **60,253,133 B** 已安装。
- **校验**：c1/c2 首遍 NAV 后 BSP 被引擎改写（1,490,372 / 1,490,896 B），脚本自动重跑第二遍对齐（既有机制）；工程/游戏 BSP 与 NAV **同哈希 6/6 True**；vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED；addons 10（旧 `all15_metro_r406m_campaign.vpk` 归档 `D:\\L4D2_Work\\archive\\addons_dup\\R426\\`）；`left4dead2\\maps` 无 loose 残留。
- **smoke（全名）**：3/3 `map_line=True`、`bad=[]`（报告 `reports\\r339_all15_metro_r426m_smoke.json`）。
- **出生机位曝光（同口径，对比 R424 普查基线）**：c1 171.4/20.20% → **147.7/6.51%**（−67.8%）；c2 168.8/15.94% → **151.7/5.21%**（−67.3%）；c3 131.3/4.55% → 132.1/5.66%（**保持默认 min=1.0，未压**；差异来自布局重生成，仍属低亮低裁剪）。数据 `D:\\L4D2_Work\\R426_build\\r426_metro_exposure.json`，图 `D:\\L4D2_Work\\shots\\r339_all15_metro_r426m_c{1,2,3}.png`。
- **判定**：metro c1/c2 按 M2-15 口径（裁剪降幅 ≥55% 且亮度 140–170）**达标**；c3 不在过曝名单，按计划不动。
- **island c1 探针（R426 预跑，下一轮用）**：默认 149.7/20.1% → 0.85 148.6/17.17% → 0.80 142.4/13.38% → 0.75 142.7/10.49% → **0.70 143.8/8.46%（裁剪降 57.9%）** → 0.60 135.9/3.96%（亮度跌破 140）。取 **0.70**（island 默认 min 是 0.9，不是 1.0）。数据 `D:\\L4D2_Work\\R424_build\\r424_probe_island_c1.json`。
- **剩余**：island c1 按 0.70 重建三关 + smoke，完成后 M2-15（3/3 类型）收口。
""".replace('__TS__', now.strftime('%Y-%m-%d %H:%M'))
open(mp, 'ab').write(block.encode('utf-8'))

# ---------- plan ----------
pp = os.path.join(REP, 'r88_autopilot_plan.md')
raw = open(pp, 'rb').read()
assert raw.count(b'\r\n') == raw.count(b'\n')
plan = """

## R426 收口（2026-12-05 22:48–__TS__，__MIN__ 分钟）

**范围**：M2-15 metro 定标 + 三关全量；预跑 island c1 探针。
**A0 闸门**：锁不存在 → 22:48:27 判定可开工，22:48:32 `CLAIM_OK round=R426`；安全门 RAM 5.08 GB / C 121.53 GB / D 146.13 GB / 阻塞进程 0。

### 1. 工具改造（两处，均已备份）
- `tool\\r424_tone_probe.py` 新增 `--levels`（默认沿用 R424 五档），3,750→3,935 B（纯 LF）。metro 只需小幅下压，需要更细的高段档位。
- `tool\\build_type_campaign.ps1` 新增 `$LevelExtraArgs` 按关卡参数表，43,752→44,608 B（纯 LF，PARSE_OK）。原因：曝光下限是逐张 BSP 的 tonemap 参数，整类同值会把本来正常的 c3 一起压暗。配置：metro c1/c2 → `--tone-min 0.80`，c3 不动。

### 2. metro 扫档与样板
- c1 探针（出生机位）：默认 162.9/19.69% → 0.90 157.1/12.76% → 0.85 154.3/8.94% → **0.80 150.2/6.19%** → 0.75 143.2/4.00% → 0.65 111.8/0.28%（骤降）。取 0.80。
- 样板 `all15_metro_r426m_c1`：VMF 2,370,080 B（`SetAutoExposureMin 0.8` 已写入）；BSP 11,220,328 B；首遍 60 个区域外点实体自动移除 + 编译回环移除 5 个问题道具，最终 outside=0、0 LEAK/0 FATAL/0 UNBOUNDED；smoke `map_line=True loaded=True`；出生机位 **154.8/6.77%**（基线 171.4/20.20%，−66.5%）。
- 坑：样板 BSP 在工程目录时 smoke 报 `CModelLoader::Map_IsValid: No such map`，必须复制到 `left4dead2\\maps` 再跑（跑完删除）。

### 3. 全量三关
- 22:57 起、23:20 完，EXIT=0，3/3 OK。c1/c2 首遍 NAV 后 BSP 被引擎改写，脚本自动重跑第二遍对齐（既有机制）。
- BSP 12,708,288 / 15,550,652 / 16,239,052 B；NAV 1,480,081 / 3,298,326 / 2,211,058 B；VPK **60,253,133 B** 已装；addons 10；双端同哈希 6/6；vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED。
- smoke 3/3 `map_line=True`、`bad=[]`（先清空 console，避免继承 NAV 阶段的 STEAMAUTH）。

### 4. 曝光对照
| 关 | 基线（r406m） | 现在（r426m） | 裁剪降幅 | 口径 |
|---|---|---|---|---|
| c1 | 171.4 / 20.20% | **147.7 / 6.51%** | −67.8% | 达标（亮度 140–170） |
| c2 | 168.8 / 15.94% | **151.7 / 5.21%** | −67.3% | 达标 |
| c3 | 131.3 / 4.55% | 132.1 / 5.66% | 未压 | 不在名单，保持默认 |

### 5. island c1 探针（预跑，未重建）
- 默认 149.7/20.1% → 0.85 17.17% → 0.80 13.38% → 0.75 10.49% → **0.70 8.46%（−57.9%）** → 0.60 3.96%（亮度 135.9 跌破 140）。取 **0.70**（island 默认 min 是 0.9）。

### 6. 收口检查
- 进程 0；addons 10；maps 无 loose；截图哨兵与回收站见本轮简报。

### 7. 链路终止原因（26.5）
- 本链 R426 已用 __MIN__ 分钟，island 三关全量约 23 分钟 + smoke，剩余预算不足，按 `26.4 ①` 到点终止。下一整点 cron 从 state 的 next_action 直接开工（island 已定标 0.70，无需再探针）。
""".replace('__TS__', t_end).replace('__MIN__', str(minutes))
open(pp, 'ab').write(plan.encode('utf-8'))

# ---------- state ----------
sp = os.path.join(REP, 'r88_autopilot_state.md')
text = open(sp, 'rb').read().decode('utf-8')
lines = text.split('\r\n')
i0 = next(i for i, l in enumerate(lines) if l.startswith('- 最新轮次：'))
block = lines[i0:i0+6]
assert len(block) == 6 and block[4].startswith('- 上四轮摘要：'), block
pfx = ['- 最新轮次：','- 上一轮摘要：','- 上两轮摘要：','- 上三轮摘要：','- 上四轮摘要：','- 上五轮摘要：']
def body(s, p):
    assert s.startswith(p), (s[:20], p)
    return s[len(p):]
bodies = [body(block[k], pfx[k]) for k in range(6)]

new_latest = ('R426 **M2-15 metro 定标 + 全量（2/3 类型完成）**：探针加 `--levels`（3,750→3,935 B）、构建脚本加 `$LevelExtraArgs` 按关卡参数表（43,752→44,608 B）；metro c1 探针默认 162.9/19.69% → min 0.80 **150.2/6.19%**，取 0.80。样板 c1（BSP 11,220,328 B、smoke loaded、154.8/6.77%）通过后全量 `all15_metro_r426m` 3/3 OK：BSP 12,708,288 / 15,550,652 / 16,239,052 B、NAV 1,480,081 / 3,298,326 / 2,211,058 B、VPK **60,253,133 B** 已装、addons 10、双端同哈希 6/6、0 LEAK/0 FATAL/0 UNBOUNDED、smoke 3/3 `map_line=True bad=[]`；出生机位 c1 171.4/20.20%→**147.7/6.51%**（−67.8%）、c2 168.8/15.94%→**151.7/5.21%**（−67.3%）、c3 131.3/4.55%→132.1/5.66%（保持默认不压）。island c1 探针已预跑：min **0.70** 得 143.8/8.46%（−57.9%），下一轮直接重建。')
newblock = ['- 最新轮次：' + new_latest] + [pfx[k+1] + bodies[k] for k in range(5)]
lines[i0:i0+6] = newblock

j = next(i for i, l in enumerate(lines) if l.startswith('- **R425 更新**'))
lines.insert(j+1, '- **R426 更新**：M2-15 完成 2/3 类型（wheat 三关 + metro c1/c2 达标）。当前最弱项＝island c1（基线 174.1/22.60%，探针定 min 0.70 → 143.8/8.46%）尚未重建；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。')

k1 = next(i for i, l in enumerate(lines) if l.startswith('- 最近轮次收口：'))
lines[k1] = '- 最近轮次收口：R426（2026-12-05 22:48–%s；M2-15 metro 达标 c1 −67.8%% / c2 −67.3%%，c3 不动；island c1 探针定 0.70）' % hm
k2 = next(i for i, l in enumerate(lines) if l.startswith('- next_action：'))
lines[k2] = '- next_action：island 只用 c1 的 tone-min 0.70（在 `$LevelExtraArgs` 加 island 1 项），跑 `-Type island -Name all15_island_r426i -OutDir D:\\L4D2_Work\\ALL15_gen\\island -Compile -NavGenerate -Package -Install -Force` 全量 + smoke 复测；完成后 M2-15 收口。'

open(sp, 'wb').write('\r\n'.join(lines).encode('utf-8'))
print('DONE at', t_end, 'minutes=', minutes)
