# -*- coding: utf-8 -*-
"""R424 收口写盘：master 追加进度段；plan 追加 ## R424 收口；state 轮转六摘要。
master=纯 LF，plan/state=纯 CRLF，全部字节级追加/替换。"""
import os

REP = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
MASTER = os.path.join(REP, 'r88_master_plan.md')
PLAN = os.path.join(REP, 'r88_autopilot_plan.md')
STATE = os.path.join(REP, 'r88_autopilot_state.md')

T = '2026-12-05 22:03'

MASTER_SEC = f"""
### M2-15 进度（R424 样板，{T}）

- **wheat 定标（探针 `tool\\r424_tone_probe.py`，出生机位、与普查同取景）**：默认 174.3 / 29.8% → min 0.75 **156.7 / 8.6%**（裁剪 −71%）→ min 0.65 144.9 / 2.72% → min 0.55 144.5 / 2.65% → min 0.45 129.7 / 0.86%。取 **0.75**：亮度落 140–170 且裁剪降幅 71%，再往下只是把画面压暗（0.65 与 0.55 亮度几乎相同）。数据 `D:\\L4D2_Work\\R424_build\\r424_probe_wheat_c1.json`，图 `D:\\L4D2_Work\\shots\\r424_probe_wheat_c1_w*.png`。
- **取景说明（重要）**：wheat 三关出生点都在室内瓷砖地面，普查测到的 173–176 / 24–27% 主要是近白瓷砖被天光照亮；室外麦田两种取景差异极大（`r422_wheat_c1_barn_wide.png` 背光 66.5 / 1.68%，`r422_wheat_c1_house_top.png` 迎光 208.7 / 55.79%）。因此 0.75 是「压迎光高光、保背光可读」的折中，不是把整图压平；背光面会再暗约 10 点，属可接受。
- **改动**：`build_type_campaign.ps1` wheat 分支加 `'--tone-min', '0.75'`（带中文注释），43,548→43,752 B（纯 LF，812 行）。回滚 `D:\\L4D2_Work\\R424_backup\\build_type_campaign.ps1.pre`。
- **样板（`all15_wheat_r424w_c1`，单关直调 coord2map）**：VMF 1,437,387 B / BSP **11,109,080 B**；vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED（日志里唯一 ERROR 是可选清理步骤 `ModuleNotFoundError: No module named 'srctools'`，不影响编译）；smoke `map_line=True`、`bad=[]`；出生机位 **153.0 / 6.34%**（对比基线 173.3–174.3 / 27–29.8%，裁剪降 **78.7%**）。图 `D:\\L4D2_Work\\shots\\r339_all15_wheat_r424w_c1.png`，数值 `r424_wheat_sample.json`。
- **待做**：wheat 三关全量（c1/c2/c3 走 `build_type_campaign.ps1 -Type wheat`）→ metro c1/c2 → island c1。metro/island 的 min 值尚未扫档，按同法各做一次探针再定。
"""

PLAN_SEC = f"""## R424 收口（2026-12-05 21:41–22:04，23 分钟）

**范围**：M2-15 全场曝光定标第一批（wheat 探针 + 样板），并顺手修掉一个影响两轮结论的 smoke 缺陷。
**A0 闸门**：锁不存在 → 21:41:03 `CLAIM_OK round=R424`；安全门 RAM 5.39 GB / C 122.27 GB / D 146.73 GB / 阻塞进程 0。

### 1. 缺陷：smoke 图名从未真正指向本工程的图（R421 / R423 结论作废）
- `tool\\r339_campaign_smoke.py` 把 `--maps` 当**字面图名**。R421（island r421i）与 R423（highrise r423h）都传 `--maps c1,c2,c3`，脚本执行的是 `+map c1` / `+map c2` / `+map c3`。
- 引擎按前缀匹配到官方图：`reports\\r339_c2_console.log` = `Map: c2m1_highway`、`r339_c3_console.log` = `Map: c3m1_plankcountry`、`r339_c1_console.log` 通篇 `maps/c14m1_junkyard/...`。R423 的 `r339_c1.png` 因此是一张黑夜森林，而不是高楼街景。
- **判定**：这两轮的「smoke 3/3 loaded」不成立。R407w / R420h 当时传的是全名，不受影响。
- **修复**：新增 `resolve_map_names()`（含下划线=全名，否则拼 `<tag>_<短名>`），启动打印 `MAP_NAMES=`；9,543→10,400 B，纯 LF。改前版 `D:\\L4D2_Work\\R424_backup\\r339_campaign_smoke.py.pre`。
- **重跑并逐关核对 console `Map:` 行**：highrise r423h 3/3 `map_line=True`、`bad=[]`；island r421i 3/3 同。真实出生机位曝光：highrise 120.8/0.75%、153.1/10.86%、137.1/0.47%；island 174.1/22.60%、131.3/12.25%、110.0/2.07%。

### 2. 全场曝光普查（口径 Rec.601 + max(R,G,B)≥245，每 4px 采样）
| 类型 | c1 | c2 | c3 |
|---|---|---|---|
| highrise（R423 已修） | 120.8 / 0.75% | 153.1 / 10.86% | 137.1 / 0.47% |
| wheat | 173.3 / 27.02% | 176.0 / 27.10% | 175.6 / 24.20% |
| metro | 171.4 / 20.20% | 168.8 / 15.94% | 131.3 / 4.55% |
| island | 174.1 / 22.60% | 131.3 / 12.25% | 110.0 / 2.07% |
| cruise | 96.8 / 1.55% | 79.5 / 0.29% | 70.4 / 0.73% |
| skyisle | 92.8 / 0.67% | 100.4 / 0.53% | 96.6 / 0.48% |
| maze | 114.1 / 0.55% | 80.5 / 1.07% | 77.5 / 1.02% |

排序：wheat 三关全超 → island c1 → metro c1/c2。偏暗三类（cruise/skyisle/maze）裁剪 ≤1.6%，不动。

### 3. wheat 探针与样板
- 探针 `tool\\r424_tone_probe.py`（出生机位、不隐藏 HUD，与普查同取景，逐档 `ent_fire tonemap_global SetAutoExposureMin`）：174.3/29.8 → 0.75 档 **156.7/8.6%** → 0.65 档 144.9/2.72% → 0.55 档 144.5/2.65% → 0.45 档 129.7/0.86%。
- 取景事实：wheat 三关出生点都在**室内瓷砖地面**；室外麦田迎光 208.7/55.79%、背光 66.5/1.68%，动态范围极大。0.75 是压迎光高光、保背光可读的折中。
- 改动：wheat 分支加 `--tone-min 0.75`，43,548→43,752 B（纯 LF）。
- 样板 `all15_wheat_r424w_c1`：BSP 11,109,080 B；vbsp 0 LEAK/0 FATAL/0 UNBOUNDED；smoke `map_line=True bad=[]`；出生机位 **153.0/6.34%**，对比基线裁剪降 **78.7%**，亮度落 140–170 ✔。
- 日志唯一 ERROR 是可选清理步骤缺 `srctools` 模块（`ModuleNotFoundError`），与 vbsp/vrad 无关，编译 0 泄漏。

### 4. 遗留
- wheat 三关全量未跑（本轮只到样板）；metro c1/c2、island c1 未扫档。
- 之前 R421/R423 写进 master/state 的 smoke 结论已在本轮作废并替换，不再复述。
- 回收站只记录：C 1,025 文件 / 990,249 B；D 210 文件 / 237,730,422 B。
"""

STATE_LATEST = ("- 最新轮次：R424 **M2-15 曝光定标第一批 + smoke 缺陷修复**：`r339_campaign_smoke.py` 把 `--maps c1` 当字面图名，R421/R423 实际加载的是官方图（console `Map: c2m1_highway` 为证），两轮 smoke 结论作废；新增 `resolve_map_names()` 后用全名重跑，highrise r423h 与 island r421i 各 3/3 `map_line=True`、`bad=[]`。全场出生机位曝光普查 21 图：wheat 173.3–176.0/24.2–27.1%、island c1 174.1/22.6%、metro c1 171.4/20.2% 为过曝；cruise/skyisle/maze 偏暗但裁剪 ≤1.6%。wheat 探针扫档（`tool\\r424_tone_probe.py`）定 **min 0.75**（174.3/29.8%→156.7/8.6%），wheat 分支加 `--tone-min 0.75`（43,548→43,752 B）；样板 `all15_wheat_r424w_c1` BSP 11,109,080 B、vbsp 0 LEAK、smoke bad=[]、出生机位 **153.0/6.34%（裁剪降 78.7%）**。")

STATE_CLOSE = ("- 最近轮次收口：R424（2026-12-05 21:41–22:04；M2-15 曝光定标：smoke 命名缺陷修复 + 全场普查 + wheat 定标 0.75 + c1 样板；未全量）")
STATE_NEXT = ("- next_action：R425 跑 wheat 三关全量（`build_type_campaign.ps1 -Type wheat -Name all15_wheat_r425w -Compile -NavGenerate -Package -Install -Force`），随后 smoke 全名复测并量三关出生机位曝光；再做 metro c1/c2 与 island c1 的 min 扫档。")
STATE_UPDATE = ("- **R424 更新**：M2-15 开工（wheat 定标 0.75，样板裁剪 27–29.8%→6.34%）。同时修复 smoke 图名缺陷，R421/R423 两轮 smoke 结论作废并已用全名重跑通过。当前最弱项＝wheat 三关尚未全量、metro c1/c2 与 island c1 尚未定标；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。")


def read_text(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8')


def write_text(path, text, newline):
    text = text.replace('\r\n', '\n')
    if newline == '\r\n':
        text = text.replace('\n', '\r\n')
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))


# ---- master ----
m = read_text(MASTER)
assert '\r\n' not in m
if not m.endswith('\n'):
    m += '\n'
m += MASTER_SEC + '\n'
write_text(MASTER, m, '\n')

# ---- plan ----
p = read_text(PLAN)
if not p.endswith('\r\n'):
    p += '\r\n'
p += '\r\n' + PLAN_SEC + '\r\n'
write_text(PLAN, p, '\r\n')

# ---- state ----
s = read_text(STATE)
lines = s.split('\r\n')
labels = ['- 最新轮次：', '- 上一轮摘要：', '- 上两轮摘要：', '- 上三轮摘要：', '- 上四轮摘要：', '- 上五轮摘要：']
pos = []
texts = {}
for lab in labels:
    hit = [i for i, ln in enumerate(lines) if ln.startswith(lab)]
    assert len(hit) == 1, (lab, hit)
    pos.append(hit[0])
    texts[lab] = lines[hit[0]][len(lab):]
assert pos == list(range(pos[0], pos[0] + 6)), pos

old_latest = texts['- 最新轮次：']
old_prev = texts['- 上一轮摘要：']
old_p2 = texts['- 上两轮摘要：']
old_p3 = texts['- 上三轮摘要：']
old_p4 = texts['- 上四轮摘要：']
# 上五轮挤出窗口

new_block = [
    '- 最新轮次：' + STATE_LATEST[len('- 最新轮次：'):],
    '- 上一轮摘要：' + old_latest,
    '- 上两轮摘要：' + old_prev,
    '- 上三轮摘要：' + old_p2,
    '- 上四轮摘要：' + old_p3,
    '- 上五轮摘要：' + old_p4,
]
lines[pos[0]:pos[0] + 6] = new_block

for i, ln in enumerate(lines):
    if ln.startswith('- 最近轮次收口：R423'):
        lines[i] = STATE_CLOSE
    if ln.startswith('- next_action：'):
        lines[i] = STATE_NEXT

ins = None
for i, ln in enumerate(lines):
    if ln.startswith('- **R423 更新**'):
        ins = i + 1
assert ins is not None
lines.insert(ins, STATE_UPDATE)

write_text(STATE, '\r\n'.join(lines), '\r\n')

print('master', os.path.getsize(MASTER))
print('plan  ', os.path.getsize(PLAN))
print('state ', os.path.getsize(STATE))
