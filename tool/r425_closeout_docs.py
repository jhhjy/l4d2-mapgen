# -*- coding: utf-8 -*-
"""R425 收口写盘：master 追加 wheat 全量进度；plan 追加 ## R425 收口（含链路终止原因）；state 轮转六摘要。"""
import os

REP = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
MASTER = os.path.join(REP, 'r88_master_plan.md')
PLAN = os.path.join(REP, 'r88_autopilot_plan.md')
STATE = os.path.join(REP, 'r88_autopilot_state.md')

T = '2026-12-05 22:50'

MASTER_SEC = f"""
### M2-15 进度（R425 全量，{T}）

- **全量构建**：`build_type_campaign.ps1 -Type wheat -Name all15_wheat_r425w -OutDir D:\\L4D2_Work\\ALL15_gen\\wheat -Compile -NavGenerate -Package -Install -Force`，22:06→22:35，**EXIT=0，3/3 OK**。
- **产物**：VMF 1,437,387 / 3,590,551 / 4,181,525 B；BSP **11,109,080 / 24,012,804 / 25,304,068 B**；NAV 1,215,832 / 3,675,996 / 4,378,182 B（c3 首遍被 nav_generate 改写，脚本自动重跑对齐）；VPK **82,925,901 B** 已安装。
- **校验**：vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED；除可选清理步骤缺 `srctools` 外 0 ERROR；**工程/游戏 BSP 同哈希 3/3 True、NAV 同哈希 3/3 True**；VScript 三关 3 份逐字节相同；addons 10 个（旧 `all15_wheat_r407w_campaign.vpk` 归档 `D:\\L4D2_Work\\archive\\addons_dup\\R425\\`）；`left4dead2\\maps` 无 loose 残留。
- **smoke（全名，`MAP_NAMES=all15_wheat_r425w_c1,c2,c3`）**：3/3 `map_line=True`、`bad=[]`；先清空 console（否则继承 nav_generate 的 STEAMAUTH 触发 PRE_ABORT）。
- **出生机位曝光（同口径，对比 R424 普查基线）**：

| 关 | 基线（r407w） | 现在（r425w） | 裁剪降幅 | 亮度落 140–170 |
|---|---|---|---|---|
| c1 | 173.3 / 27.02% | **167.5 / 7.03%** | −74.0% | ✔ |
| c2 | 176.0 / 27.10% | **153.1 / 6.86%** | −74.7% | ✔ |
| c3 | 175.6 / 24.20% | **147.9 / 5.65%** | −76.7% | ✔ |

- **判定**：wheat 三关按 M2-15 口径（裁剪降幅 ≥55% 且亮度 140–170）**全部达标**；视觉上瓷砖颗粒、勾缝、角色阴影都回来了，不再白成一片。图 `D:\\L4D2_Work\\shots\\r339_all15_wheat_r425w_c{{1,2,3}}.png`，数值 `D:\\L4D2_Work\\R425_build\\r425_wheat_exposure.json`。
- **剩余**：metro c1/c2（171.4/20.20%、168.8/15.94%）与 island c1（174.1/22.60%）尚未扫档定标。
"""

PLAN_SEC = """## R425 收口（2026-12-05 22:05–22:51，46 分钟）

**范围**：M2-15 wheat 三关全量（接力自 R424）。
**A0/接力**：R424 22:04 `RELEASE_OK` → 22:05 `CLAIM_OK round=R425`（接力必须 Release→Claim，Beat 不换轮次号）。
**前置**：删除 R424 样板留在 `left4dead2\\maps` 的 loose BSP；旧 `all15_wheat_r407w_campaign.vpk` 移到 `archive\\addons_dup\\R425`（addons 10→9，为新包腾位）。

### 1. 构建
- 命令与结果：`-Type wheat -Name all15_wheat_r425w -Compile -NavGenerate -Package -Install -Force`，22:06 起，22:35 完成，EXIT=0，3/3 OK。日志 `D:\\L4D2_Work\\R425_build\\campaign.log`（32.6 KB）。
- BSP 11,109,080 / 24,012,804 / 25,304,068 B；NAV 1,215,832 / 3,675,996 / 4,378,182 B；VPK 82,925,901 B。
- 与 R407w 对比：VPK 82,951,281 → 82,925,901 B（−25,380），几何确定性成立，差异只来自 tonemap 参数与 NAV 重算。

### 2. 校验
- vbsp：0 LEAK / 0 FATAL / 0 UNBOUNDED；ERROR 仅 `ModuleNotFoundError: srctools`（可选清理步骤，不影响编译）。
- 双端同哈希：BSP 3/3 True、NAV 3/3 True；VScript 三关逐字节相同。
- addons 10 个；`maps` 无 loose 残留。

### 3. smoke 与曝光
- **坑（本轮踩到并解决）**：直接跑 smoke 会 `PRE_CONSOLE_ERROR_ABORT`——console.log 里还留着 nav_generate 退出时的 `STEAMAUTH` / `No Steam logon` / `Disconnect:`。清空 console 后 `PRE_CONSOLE_BYTES=0 PRE_BAD=[]`，3/3 `map_line=True`、`bad=[]`。
- 出生机位（Rec.601 + max(R,G,B)≥245）：c1 173.3/27.02% → **167.5/7.03%**（−74.0%）；c2 176.0/27.10% → **153.1/6.86%**（−74.7%）；c3 175.6/24.20% → **147.9/5.65%**（−76.7%）。三关亮度全部落 140–170。
- 视觉：瓷砖颗粒与勾缝清晰、角色投影完整，未出现整体发灰。

### 4. 链路终止原因（26.5）
- 本链 R424 + R425 共 70 分钟，R425 已用 46 分钟；下一子项（metro c1/c2 扫档 + 三关全量约 23 分钟 + smoke 5 分钟）无法在本轮剩余 9 分钟内完成，按 `26.4 ①` 到点终止。下一个整点 cron 从 state 的 next_action 继续（metro → island）。
"""

STATE_LATEST = ("- 最新轮次：R425 **M2-15 wheat 三关全量（达标）**：`all15_wheat_r425w` 3/3 OK，BSP 11,109,080 / 24,012,804 / 25,304,068 B、NAV 1,215,832 / 3,675,996 / 4,378,182 B、VPK **82,925,901 B** 已装（旧 r407w 归档 `addons_dup\\R425`，addons 10）；vbsp 0 LEAK / 0 FATAL、BSP 与 NAV 双端同哈希 3/3 True、VScript 三关逐字节相同；smoke（全名）3/3 `map_line=True bad=[]`；出生机位曝光 c1 173.3/27.02%→**167.5/7.03%**、c2 176.0/27.10%→**153.1/6.86%**、c3 175.6/24.20%→**147.9/5.65%**，裁剪降 74.0–76.7%，三关亮度全落 140–170。")

STATE_CLOSE = ("- 最近轮次收口：R425（2026-12-05 22:05–22:51；M2-15 wheat 三关全量达标，tone-min 0.75 生效）")
STATE_NEXT = ("- next_action：R426 给 metro 扫档定标（`tool\\r424_tone_probe.py --map all15_metro_r406m_c1 --tag metro_c1`），定 min 后跑 `-Type metro -Name all15_metro_r426m` 全量 + smoke 复测；随后 island c1 同法（基线 174.1/22.60%）。")
STATE_UPDATE = ("- **R425 更新**：wheat 三关全量达标（裁剪 24–27% → 5.65–7.03%，亮度 147.9–167.5），M2-15 完成 1/3 类型。当前最弱项＝metro c1/c2（171.4/20.20%、168.8/15.94%）与 island c1（174.1/22.60%）尚未定标；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。")


def read_text(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8')


def write_text(path, text, newline):
    text = text.replace('\r\n', '\n')
    if newline == '\r\n':
        text = text.replace('\n', '\r\n')
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))


m = read_text(MASTER)
assert '\r\n' not in m
if not m.endswith('\n'):
    m += '\n'
m += MASTER_SEC + '\n'
write_text(MASTER, m, '\n')

p = read_text(PLAN)
if not p.endswith('\r\n'):
    p += '\r\n'
p += '\r\n' + PLAN_SEC + '\r\n'
write_text(PLAN, p, '\r\n')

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

new_block = [
    STATE_LATEST,
    '- 上一轮摘要：' + texts['- 最新轮次：'],
    '- 上两轮摘要：' + texts['- 上一轮摘要：'],
    '- 上三轮摘要：' + texts['- 上两轮摘要：'],
    '- 上四轮摘要：' + texts['- 上三轮摘要：'],
    '- 上五轮摘要：' + texts['- 上四轮摘要：'],
]
lines[pos[0]:pos[0] + 6] = new_block

for i, ln in enumerate(lines):
    if ln.startswith('- 最近轮次收口：R424'):
        lines[i] = STATE_CLOSE
    if ln.startswith('- next_action：'):
        lines[i] = STATE_NEXT

ins = None
for i, ln in enumerate(lines):
    if ln.startswith('- **R424 更新**'):
        ins = i + 1
assert ins is not None
lines.insert(ins, STATE_UPDATE)

write_text(STATE, '\r\n'.join(lines), '\r\n')

print('master', os.path.getsize(MASTER))
print('plan  ', os.path.getsize(PLAN))
print('state ', os.path.getsize(STATE))
