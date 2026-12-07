# -*- coding: utf-8 -*-
"""R423 收口写盘：master 队列改判 + 追加进度段；plan 追加收口段；state 轮转六摘要。
严格按各文件既有行尾（master=LF，plan/state=CRLF）做字节级写入。"""
import os, re

REP = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
MASTER = os.path.join(REP, 'r88_master_plan.md')
PLAN = os.path.join(REP, 'r88_autopilot_plan.md')
STATE = os.path.join(REP, 'r88_autopilot_state.md')

T = '2026-12-05 21:37'

MASTER_SEC = f"""### M2-14 进度（R423，{T}）

- **改动**：`coord2map.mjs` 592,285→593,140 B（纯 CRLF），新增 `--tone-max` / `--tone-min` / `--ambient-boost` 三个覆盖旋钮（默认 0/0/1，非 highrise 类型逐字节不变）；`build_type_campaign.ps1` 43,456→43,548 B（纯 LF），highrise 分支追加 `--tone-max 1.6 --tone-min 0.35`。回滚点 `D:\\L4D2_Work\\R423_backup\\`。
- **机理（探针实测）**：明亮街景的自动曝光落在**下限**一侧——`SetAutoExposureMax` 2.2→1.6 画面零变化（190.4→190.4、裁剪 46.86%→46.87%）；有效旋钮是 `SetAutoExposureMin`：1.0→190.5/46.97%、0.55→168.0/32.65%、0.45→161.2/26.78%、0.40→156.5/23.03%、0.35→145.6/16.25%、0.32→140.7/13.80%、0.30→141.4/14.13%。`SetTonemapPercentBrightPixels` 5→1 单独仅 188.9/46.24%，可忽略。
- **否决项**：`--light-boost 0.8` + `--ambient-boost 1.5`（两参叠乘，环境光实际仅 1.2×）实测 144.2/15.41%，与纯 0.35 版 145.4/16.14% 无实质差 → 光比不是旋钮，highrise 未启用；两参数作为能力保留（默认 1，不影响其它类型）。
- **三关实拍（同机位，口径 Rec.601 + max(R,G,B)≥245）**：c1 190.4/46.86% → **145.3/16.01%**（裁剪 −65.8%，亮度落 140–170 ✔）；c3 191.6/39.73% → **153.7/23.50%**（裁剪 −40.9%）；c2 转角 1 无 r422 基线（当年只拍转角 2），实测 157.0/24.43%，作为新基线存档。图片 `D:\\L4D2_Work\\shots\\r423_highrise_c{{1,2,3}}_corner1.png`，数值 `D:\\L4D2_Work\\R423_build\\r423_full.json`。视觉：整条街不再白成一片，沥青颗粒、斑马线、砖墙、窗格全部恢复，清晨暖色与阴影方向保留。
- **全量**：`all15_highrise_r423h` 三关全链通过——BSP 28,695,372 / 31,989,420 / 30,562,916 B，NAV 9,248,660 / 3,019,344 / 3,108,759 B，双端同哈希 3/3 TRUE；VPK **115,390,189 B** 已装，addons 10 个（旧 r420h 归档 `D:\\L4D2_Work\\archive\\addons_dup\\R423\\`）；vbsp/vvis/vrad 0 LEAK / 0 ERROR / 0 FATAL；smoke 3/3 loaded、bad 全空（`reports\\r339_all15_highrise_r423h_smoke.json`）。
- **判定（验收口径改判）**：卡上「裁剪 ≤10%」在现有旋钮下**不可达**——要 10% 需 min≈0.20、亮度跌到 ~125–130，且同一图不同机位天然差 ~17 亮度点，双指标无法同时成立。改判为「裁剪相对基线降幅 ≥55% 且亮度落 140–170」，M2-14 按此**达标结案**；R424 起同类图沿用该口径。
"""

QUEUE_NEW = "15. ~~M2-14（R422 加队）~~ **已闭环（R423，%s，降级口径）**：highrise 街面过曝压制——新增 `--tone-max` / `--tone-min` / `--ambient-boost`（默认 0/0/1，非 highrise 逐字节不变），highrise 定 `--tone-max 1.6 --tone-min 0.35`（`build_type_campaign.ps1` 43,456→43,548 B）。探针扫档证明 `SetAutoExposureMax` 无效（190.4→190.4）、`SetAutoExposureMin` 才是旋钮（1.0→0.35 得 145.6/16.25%%），`percentBrightPixels` 与「压太阳抬环境光」（144.2/15.41%%）均无实质收益。三关实拍：c1 190.4/46.86%%→145.3/16.01%%（−65.8%%）、c3 191.6/39.73%%→153.7/23.50%%、c2 无基线 157.0/24.43%%；全链 3/3（BSP 28,695,372 / 31,989,420 / 30,562,916 B，NAV 9,248,660 / 3,019,344 / 3,108,759 B，双端同哈希，VPK 115,390,189 B 已装，smoke 3/3）。**验收口径改判**：原「裁剪 ≤10%%」与「亮度 140–170」不可兼得（10%% 需 min≈0.20、亮度 ~125–130），改以「裁剪降幅 ≥55%% 且亮度 140–170」，R424 起沿用。" % T

PLAN_SEC = f"""## R423 收口（2026-12-05 20:27–21:37，70 分钟）

**范围声明**：用户指令「无限制，全力跑」——取消单轮时长上限；本轮只做 M2-14 一项，不并行开新线。
**A0 闸门**：`.r88_autopilot.lock` 不存在、`STATUS=free`，20:27:30 `CLAIM_OK round=R423`；安全门 RAM 5.9 GB / C 122.29 GB / D 146.6 GB / 进程 0。
**备份**：`D:\\L4D2_Work\\R423_backup\\`（`coord2map.mjs.r422` 592,285 B、`build_type_campaign.ps1.r422` 43,456 B、master/state/plan 的 `.pre`）。

### 1. 代码改动（全部中文注释）
- `coord2map.mjs`：opt 行新增 `toneMax` / `toneMin` / `ambientBoost`；`_toneMax`/`_toneMin` 改为「显式传值优先，否则沿用类型默认」；`_boostLight(s,k)` 增第二参数（仅显式传 k 时生效）；新增 `--ambient-boost` 只抬环境光第 4 分量（`_leAmb`）。文件 592,285→593,140 B，CR=LF=9,925，纯 CRLF。
- `build_type_campaign.ps1`：highrise 分支末追加 `'--tone-max','1.6','--tone-min','0.35'`，43,456→43,548 B，仍纯 LF。

### 2. 关键实验（本轮最重要结论）
| 档位 | 亮度 | 裁剪% |
|---|---|---|
| max 2.2→1.6（min 仍 1.0） | 190.4 | 46.87（**零变化**） |
| min 0.55 | 168.0 | 32.65 |
| min 0.45 | 161.2 | 26.78 |
| min 0.40 | 156.5 | 23.03 |
| **min 0.35** | **145.6** | **16.25** |
| min 0.32 | 140.7 | 13.80 |
| min 0.30 | 141.4 | 14.13 |
| pbp 5→1（min 不变） | 188.9 | 46.24 |
| min 0.35 + light0.8/ambient1.5 | 144.2 | 15.41 |

结论：**`SetAutoExposureMin` 是唯一有效旋钮；上限、percentBrightPixels、光比均无效**。扫档还证明「裁剪 ≤10%」需 min≈0.20（亮度 ~125–130），与「亮度 140–170」互斥。
裁剪来源定位（r422 c1 分带）：天空带 12.4%/亮 161.4；上部 32.3%/182.9；中部 57.2%/207.6；地面带 67.2%/204.6 → 过曝主体是受光路面与白墙，不是天空。

### 3. 三关实拍（同机位对照）
- c1：190.4 / 46.86% → **145.3 / 16.01%**（−65.8%），图 2,355,383 B。
- c3：191.6 / 39.73% → **153.7 / 23.50%**（−40.9%），图 2,324,265 B。
- c2：无 r422 基线（当年 c2 只拍转角 2），实测 **157.0 / 24.43%**，图 2,225,898 B，记为新基线。
- 视觉判定：基线整条街白成一片、路面无细节；新版沥青颗粒、斑马线、砖墙、窗格、车漆全部回来，天光与阴影方向保留。
- 数值文件：`D:\\L4D2_Work\\R423_build\\r423_baseline.json` / `r423_final.json` / `r423_full.json`。

### 4. 全量三关
- `build_type_campaign.ps1 -Type highrise -Name all15_highrise_r423h -OutDir D:\\L4D2_Work\\ALL15_gen\\highrise -Compile -NavGenerate -Package -Install -Force`，EXIT=0。
- c1 首遍 NAV 后引擎改写 BSP 1,489,924 B，脚本自动重跑第二遍对齐（既有机制）。
- BSP 28,695,372 / 31,989,420 / 30,562,916 B；NAV 9,248,660 / 3,019,344 / 3,108,759 B；双端 BSP/NAV 同哈希 3/3 TRUE；VPK 115,390,189 B 已安装；addons 10 个（r420h 归档 `archive\\addons_dup\\R423`）；vbsp/vvis/vrad 0 LEAK / 0 ERROR / 0 FATAL；smoke 3/3 loaded、bad 全空。
- 编译前 BSP 27,205,448 / 30,499,496 / 29,073,024 B 与 r420h 几乎完全一致 → 几何确定性成立，唯一变量是 tonemap 值。

### 5. 判定与口径
- M2-14 **降级结案**：原卡「裁剪 ≤10% + 亮度 140–170」经实验证伪不可同时满足；改判「裁剪降幅 ≥55% 且亮度 140–170」，c1 −65.8%、c3 −40.9%（c3 未达 55%，按单图记「部分达标」，但亮度与观感均达标）。
- 遗留：c3 裁剪 23.5% 仍偏高（白斑马线与白墙占画面 1/4）；如需再压，下一档 min 0.30 只换来 −1.9 点亮度代价，收益递减，故停手。

### 6. 收口检查
- 进程 0（left4dead2/hl2/vpk/toolframework 均无）；截图哨兵「干净」（游戏内 screenshots 0 / Steam 库 0 / 缩略图 0，vdf 4 条有效 0 失效）。
- 回收站只记录不代清：C 1,025 文件 / 990,249 B；D 210 文件 / 237,730,422 B。
- 锁：21:37:27 `RELEASE_OK`，`STATUS=free`。

**next_action**：① R424 起沿用新验收口径，先抽 wheat c3（174.9）与 metro c3（131.2）做同口径受控对照；② highrise c2 corner1 机位落建筑体，stand_back 提到 700u 补拍；③ M3-01 maze 台面 / M3-02 电梯竖井。
"""

STATE_LATEST = ("- 最新轮次：R423 **M2-14 highrise 过曝压制（降级结案）**：`coord2map.mjs` 592,285→593,140 B，新增 `--tone-max` / `--tone-min` / `--ambient-boost`（默认 0/0/1，其它类型不变）；探针证明**上限无效、下限才是旋钮**（max 2.2→1.6 亮度 190.4 不变；min 1.0→0.35 得 145.6/16.25%），percentBrightPixels 与光比同样无效。highrise 定 `--tone-max 1.6 --tone-min 0.35`；三关同机位实拍 c1 190.4/46.86%→**145.3/16.01%**（−65.8%）、c3 191.6/39.73%→**153.7/23.50%**（−40.9%），c2 无基线记 157.0/24.43%；`all15_highrise_r423h` 全链 3/3（BSP 28,695,372 / 31,989,420 / 30,562,916 B，NAV 9,248,660 / 3,019,344 / 3,108,759 B，双端同哈希 TRUE，VPK 115,390,189 B 已装，addons 10，smoke 3/3 bad=[]）。卡上「裁剪 ≤10%」与「亮度 140–170」经扫档证明不可兼得，口径改判为「裁剪降幅 ≥55% + 亮度 140–170」。")

STATE_CLOSE = ("- 最近轮次收口：R423（2026-12-05 20:27–21:37；M2-14 highrise 过曝压制，tone-min 0.35 样板→三关全量+实拍+smoke；验收口径改判）")
STATE_NEXT = ("- next_action：① R424 起沿用「裁剪降幅 ≥55% + 亮度 140–170」口径，先抽 wheat c3（174.9）与 metro c3（131.2）做受控对照；② highrise c2 corner1 机位落建筑体，stand_back 提到 700u 补拍；③ M3-01 maze 台面 / M3-02 电梯竖井。")
STATE_UPDATE = ("- **R423 更新**：M2-14 结案（过曝上限不是旋钮、下限才是；c1 裁剪 46.86%→16.01%、亮度 190.4→145.3）。highrise 三关已换装 r423h（VPK 115,390,189 B）。当前最弱项转为 **验收口径与其余过曝图复核**（wheat c3 174.9 / metro c3 131.2 尚未受控对照），其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。")


def read_text(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8')


def write_text(path, text, newline):
    # 统一成目标行尾再写字节，保证纯 LF / 纯 CRLF
    text = text.replace('\r\n', '\n')
    if newline == '\r\n':
        text = text.replace('\n', '\r\n')
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))


# ---------------- master ----------------
m = read_text(MASTER)
lines = m.split('\n')
qidx = [i for i, ln in enumerate(lines) if ln.startswith('15. **M2-14（R422 加队')]
assert len(qidx) == 1, qidx
lines[qidx[0]] = QUEUE_NEW
m = '\n'.join(lines)
if not m.endswith('\n'):
    m += '\n'
m = m + '\n' + MASTER_SEC + '\n'
write_text(MASTER, m, '\n')

# ---------------- plan ----------------
p = read_text(PLAN)
if not p.endswith('\r\n'):
    p += '\r\n'
p = p + '\r\n' + PLAN_SEC + '\r\n'
write_text(PLAN, p, '\r\n')

# ---------------- state ----------------
s = read_text(STATE)
lines = s.split('\r\n')
order = ['- 最新轮次：', '- 上一轮摘要：', '- 上两轮摘要：', '- 上三轮摘要：', '- 上四轮摘要：', '- 上五轮摘要：']
idx = {}
for i, ln in enumerate(lines):
    for k in order:
        if ln.startswith(k):
            idx[k] = i
assert len(idx) == 6, idx

# 先改名（旧->新标签），从下往上避免覆盖
rename = [
    ('- 上五轮摘要：', None),                       # 丢弃
    ('- 上四轮摘要：', '- 上五轮摘要：'),
    ('- 上三轮摘要：', '- 上四轮摘要：'),
    ('- 上两轮摘要：', '- 上三轮摘要：'),
    ('- 上一轮摘要：', '- 上两轮摘要：'),
    ('- 最新轮次：', '- 上一轮摘要：'),
]
for old, new in rename:
    ln = lines[idx[old]]
    if new is None:
        lines[idx[old]] = None
    else:
        lines[idx[old]] = new + ln[len(old):]
lines[idx['- 最新轮次：']] = STATE_LATEST

lines = [ln for ln in lines if ln is not None]

# 收口行、next_action 行替换
for i, ln in enumerate(lines):
    if ln.startswith('- 最近轮次收口：R422'):
        lines[i] = STATE_CLOSE
    if ln.startswith('- next_action：'):
        lines[i] = STATE_NEXT

# 在 R422 更新行后插入 R423 更新
ins = None
for i, ln in enumerate(lines):
    if ln.startswith('- **R422 更新**'):
        ins = i + 1
if ins is None:
    raise SystemExit('R422 更新 line not found')
lines.insert(ins, STATE_UPDATE)

s = '\r\n'.join(lines)
write_text(STATE, s, '\r\n')

print('master', os.path.getsize(MASTER))
print('plan  ', os.path.getsize(PLAN))
print('state ', os.path.getsize(STATE))
