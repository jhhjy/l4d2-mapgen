# R706 P4 视频精看队列 · p4k（R732 轮）——新增 9 条 notes ＋ R731 学习线归档

- 轮次：R732（2027-01-01 19:13 定时任务触发，起始落在云主机 vm → `manage_environment` 切回本机 Windows `client:582478:3446342790182602`（LAPTOP-U7V51QTV）；19:13:41 `guard begin` → `ACQUIRED token=e1f13ba45341`；19:23:10 收尾统计时点）
- 门禁：token `e1f13ba45341`（19:19、19:22 `-Action heartbeat` → `HEARTBEAT_OK`；收尾 `-Action end` 见文末）
- 用户口径（沿用）：**「先把视频看完，其他内容延后」**——city R601 收口、R723、跨视频裁定落地等工程项全部暂缓
- 方式：B 站 360P 下载 → 48 帧抽帧 3 张 4×4 蒙太奇目检 → faster-whisper small ASR 全读 → 手写 `deep\<BV>\notes.md`
- 并行：3 个 `batch_worker.py`（PIDs 7156/7632/848）连续跑 `p4_list_r730.txt`；本轮中段新推送 2 条 ready（BV1RDKJ6aEjC、BV1ne4y1j7jm）已追上写完；收尾时 `ready_unwritten 0`

## 统计（验证来源：`r730_status.py`、`build_watch_queue.py`、`progress_live.py`、`watch_queue.json`、`guard.ps1`）

| 指标 | R731 收尾 | R732 收尾 | 变化 |
|---|---:|---:|---:|
| 全队列 noted | 378 / 685（55.2%） | **387 / 685（56.5%）** | +9 |
| P4 noted | 195 / 502 | **204 / 502** | +9 |
| 本轮新增 notes | 15 | **9** | −6 |
| 本轮 SKIP | 0 | **0** | — |
| 本轮 deep 写入合计 | 15 | **9** | −6 |
| 待办 todo | 300 | **291** | −9 |

- 验证来源（收尾时）：
  - `r730_status.py` → `total 335 noted/skip 43 ready_unwritten 0 []` / `pending 292`
  - `build_watch_queue.py` → `queue 685 skip 11 {'P0': 10, 'P1': 22, 'P2': 98, 'P3': 53, 'P4': 502} noted 387`
  - `progress_live.py` → `PROGRESS 387/685 (56.5%) alive=3 -> D:\L4D2_Work\autopilot\VIDEO_WATCH_PROGRESS.md`
  - 备份：`watch_queue_before_r732.json`（19:23 收尾前拷贝）
  - 对账：378 + 9 = 387；P4 195 + 9 = 204；685 − 387 − 7(media) = 291 ✓

## 一、本轮新增 notes（9 条，按完成时间）

| # | BV | 标题（简） | UP | 时长 | notes 信度 | 核心看点 |
|---|---|---|---|---:|---|---|
| 1 | BV1DnNreMETR | 坑图：Don't Fall - GascanHell（灌油地狱） | 玄猫恋晓月 | 25:05 | 7.5/10 | 一碰就炸扣血胖子／猴子骑人飞天／一抹油桶刷特感；20 桶灌油 HUD（12/20、18/20）；“桥一丢桶就消失”；安全屋刷 Tank；电梯“右键救队友” |
| 2 | BV1ZHZPY4Ezo | 伦理问题 Questionable Ethics: Combined（绝境八特） | 墨染玄黎 | 25:07 | 6.5/10 | **挂边判定“能过变挂边”**（07:50/15:19/19:36 多次）；天降 Tank（天降神兵）＋可关开关；风洞上升气流；吊篮＋红色激光；白瓷砖实验室＋毒液池＋排风扇 |
| 3 | BV1i7421d7fL | 对抗唐氏千分大战 | 墨染玄黎 | 36:36 | 5.5/10（低信息·纯对抗） | 楼上秒杀点／连接位火机关／推停后仍可骑／“干抽铁后按进步”站位／心形霓虹灯房间彩蛋 |
| 4 | BV1bpPye6Ewi | 能源危机 Energy Crisis（四人八特） | 墨染玄黎 | 58:09 | 7/10 | 全图极黑＋夜视仪太亮；**Bio is coming**＋拿物放发电机＋**Open the gate**（可“直接跳上去”逃课）；**安全屋必刷一只 Charger**；工人怪不吃胆汁/拍棒；绿皮 Tank“新能源黑胖”＋深色 Charger 换皮；大冲刺段＋风区 |
| 5 | BV1CaVJ6FEz4 | 天梯 2 Tiant2（五人欢乐） | 墨染玄黎 | 70:47 | 7.5/10 | **白盒 blockout＋地面贴字“请选择你要走的路”**；**红/蓝板块（红回血／蓝开捷径＋害队友）**；假提示牌“红箱最安全”；0/8→6/8 计数 HUD；仙人掌扎特感；大风扇／会碎方块／必须正着穿窄缝／降落伞；人被打碎成方块击杀特效 |
| 6 | BV1KWoQYBEz5 | 路至深渊 road to deep（复刻神图） | 墨染玄黎 | 43:52 | 7/10 | 地铁站台＋蓝白列车＋工业隧道；“**好亮啊…眼睛要瞎了**”过曝再证（07:31/28:57）；**路程触发式刷怪＋贴脸刷＋无声尸潮**；**“Play the tape”听完一整首歌**守点；门不对准进不去／地板塌陷／“不能从这一侧打开”；“波罗手机”彩蛋；图 6G |
| 7 | BV1ks4y1e7aK | 蜂巢 The Hive（三人接力单通） | 玄猫恋晓月 | 27:00 | 6.5/10 | 同 `BV1Y8ZLYDEGK`（已 noted）另一场次；顶部目标 HUD 原文（Locate the Elevator / Turn its Power On / Find a Keycard to Use it → Find a Way to Open the Blast Door → Collect the T-Virus / Get on the Train）；**“6 minutes till Detonation”倒计时**；“PAGING Dr. Isaacs”寻呼屏；结算“THE HIVE 生还者 蜂巢” |
| 8 | BV1RDKJ6aEjC | 74 区 Sector-74: March of the Survivors（3 完） | 墨染玄黎 | 67:39 | 7/10 | **客机机舱段＋降落伞**（“无伞跳伞第一人”）；**六波防守＋“有人技强跳”逃课**；Boss 部位判定（头/身/屁股才判定、脚踩烂）＋三段小 Boss＋终局大 Tank；高楼**狙击镜看公寓窗**；找保险丝供电＋三色徽章＋下水道大鱼；滚油桶陷阱；HUD“There's a pathway through those bushes!”；空气墙缺贴图；穿墙射人 BUG；结尾点评“32 特 1 秒/64 特 0 秒” |
| 9 | BV1ne4y1j7jm | 死囚区 重制版 Death Row（马格南无伤写实专家单通） | 玄猫恋晓月 | 11:28 | 7/10 | **新版第三关“变长＋变窄”，刷牛/Tank 堵路必翻车**；“旧版 BUG 点一点没变”；“**尸潮都刷在屁股后面，甚至特感也是，跑就完事了**”；夜城＋监狱铁栏＋NURSE/Hook 涂鸦＋天台俯瞰；二次元加载图（客户端自定义） |

> 说明：本轮无 SKIP。9 条中 1 条低信息纯对抗（#3）、1 条无口播（#9）、1 条近无口播（#7，2 行 ASR），notes 信度已相应标 5.5–7.0。

## 二、跨视频综合（“深度思考”段：本轮 9 条 notes ＋ R731 学习线，主代理裁定）

1. **照明“过曝/死黑”第 4 次互证＋学习线把 metro 过曝坐实**：新证＝`BV1KWoQYBEz5` 07:31–07:36「好亮啊…眼睛要被闪瞎」、28:57–29:13「眼要瞎了」；`BV1bpPye6Ewi` 05:16–05:47「太亮了关掉吧」＋18:33「好黑啊这个图真的」；`BV1ne4y1j7jm` 06:05 黄格走廊高亮；`BV1ks4y1e7aK` 仓库段偏亮白。R731 学习线实测：metro 66 机位 `shot.overexposed` worst **18.22% / 19.62% / 16.47%**，city **0.48% / 0.55% / 0.80%**（约 38 倍）；整组 mean 134.9/134.13/116.51 vs 82.2/76.0/83.4（1.64×）；最差帧固定在 `H1_01_b`/`H2_01_b`。**主代理裁定**：采纳学习线建议，把 **G1–G10** 列入 metro 照明验收单（G1 `overexposed` worst ≤5%；G2 mean ≥45；G3 `p_dark` ≤0.55 先标定；G4 关/开手电对比帧；G5 停电帧；G7 区域过渡比；G8 疏散牌 ≤787u；G9 单灯不炸白；G10 `>255` 盏数=0）；**P0-1 压 metro 10 盏 >255 灯（300→240、280→230、285→230）、P0-2 盘白瓷砖反照率、P0-3 先做 tonemap A/B、P0-4 分区分级灯光** 为下一工程轮（视频队列清空后）首批动作。以上为**建议采纳、尚未落地**。
2. **“可跳关/逃课”第 4、5 证**：`BV1bpPye6Ewi` 52:15–52:27「直接跳上去、不用这些了」；`BV1RDKJ6aEjC` 40:29–40:48「有人技强跳…不想打这关了」；＋R731 绝境逢生“踩头跳跳关”、乐高“踩头可回”。**裁定**：metro 每处上行机关/终局闸机前，必须跑「踩头跳/极限跳能否跳过机关」检查。
3. **“空气墙无提示／门碰撞／地板塌陷／挂边判定／丢物消失”QA 五件套**：`BV1RDKJ6aEjC` 30:17「这边不能走，为什么这块不肯放个炸弹的贴图」＋19:45「空气墙带不完」＋06:37「穿墙射人」；`BV1KWoQYBEz5` 33:38「门不对准进不去」、34:13「地板突然塌了」、36:40「不能从这一侧打开」；`BV1ZHZPY4Ezo`「明明能过来却判挂边」；`BV1DnNreMETR`「桥一丢桶就消失」。**裁定**：以上五类进 metro 出图 QA 清单。
4. **“刷怪逻辑”负面合集**：`BV1KWoQYBEz5` 路程触发式刷怪＋贴脸刷＋无警报尸潮；`BV1ne4y1j7jm`「尸潮/特感刷屁股后面」；`BV1bpPye6Ewi`「安全屋必刷一只 Charger」；`BV1DnNreMETR`「一抹油桶就刷特感」；`BV1RDKJ6aEjC`「六波不停、不想打了」。**裁定**：metro 保留导演系统；任何刷怪至少给声效/预警；禁止“无声凭空刷尸潮”；不做“路程触发”当主逻辑。
5. **“安全屋/危险屋”再证 3 条**（`BV1DnNreMETR` 安全屋有 Tank；`BV1bpPye6Ewi` 必刷客；`BV1ZHZPY4Ezo` 天降 Tank）→ **沿用 R731 裁定**：metro 禁假安全屋；若做“危险屋”须 HUD 提前明示。
6. **“换皮/主题一致”正反两面**：正面＝`BV1bpPye6Ewi`「新能源黑胖」（绿皮 Tank）＋深色 Charger、`BV1RDKJ6aEjC` 黄金连喷/金鸡；反面＝R731 乐高“怪不换皮”。**裁定**：metro 做“供电主题”皮肤（新能源 Tank/电击特感外观）成本低、记得住。
7. **机关/合作好机制库（本轮新增）**：天梯 2＝红/蓝板块（红回血、蓝开捷径＋杀队友）、地面贴字选路、Turn off the alarm、0/8→6/8 计数、假提示牌、仙人掌扎特感、大风扇、会碎方块、必须正着穿窄缝、降落伞；road to deep＝Play the tape 听完歌守点、HUD「! When you open run to the saferoom!」、单向门；energy crisis＝Open the gate、Bio is coming、放发电机、大冲刺＋风区；questionable ethics＝可关闭的天降 Tank 开关、吊篮＋红色激光、风洞上升气流、电梯右键救队友；sector-74＝找保险丝供电＋三色徽章、滚油桶；蜂巢＝6 分钟引爆倒计时＋Collect the T-Virus / Get on the Train。**裁定**：metro 的闸机/售票机/站台许可可借「磁带/广播守点」「红蓝双板协作」「倒计时清点收集」「可关天降开关」；不抄「六波拉锯」。
8. **Boss 设计新料**：sector-74 部位判定（头/身/屁股才判定、脚踩烂）＋三段小 Boss＋终局大 Tank（“一口坦克四桌”）＋「坦克只是动画」（未核）；questionable ethics 天降 Tank 可关。**裁定**：metro 不做部位判定 Boss（需脚本、L4D2 无原生）；做「关开关停天降」这类可控机关。
9. **地形/视觉语言新料**：road to deep＝地铁站台＋蓝白列车＋站台海报＋发白光柱装置；death row＝夜城＋监狱铁栏＋NURSE/Hook 涂鸦＋天台俯瞰；sector-74＝客机机舱＋城市高楼狙击镜看公寓窗＋沙地棕榈；energy crisis＝拖车营地/大坝/白雾；天梯 2＝白盒＋沙漠仙人掌。**裁定**：metro 站台母题（列车/警示带/海报）与 city 高楼狙击位（对面公寓窗）直接可抄。
10. **HUD/文字提示再证**：天梯 2 地面「请选择你要走的路」「TURN OFF THE ALARM」＋HUD「Turn off the alarm」；road to deep「! When you open run to the saferoom!」「Play the tape」；sector-74「There's a pathway through those bushes!」；蜂巢「6 minutes till Detonation」「Collect the T-Virus / Get on the Train」「Locate the Elevator / Turn its Power On / Find a Keycard to Use it」；energy crisis「Open the gate」。→ 与 R731 §二.10 一致：**机关必须带一句 HUD 文字＋墙/地面字**。
11. **环境叙事/彩蛋再证**：蜂巢「PAGING Dr. Isaacs」寻呼屏（生化危机叙事）；road to deep 小花园死鱼池塘、「波罗手机」广告牌；BV1i7421d7fL 心形霓虹灯房间；sector-74 结尾点评「32 特 1 秒/64 特 0 秒」。**裁定**：metro 用「站内广播/寻呼屏/广告灯箱」做环境叙事。
12. **同图多视频互证**：蜂巢两条（`BV1Y8ZLYDEGK` 旧＋`BV1ks4y1e7aK` 新）→ 「随机路线＋接力单通」可重玩；metro “随机支线”候选保留。
13. **长度/节奏再证**：sector-74 简介「四个小时…太长了难免有些重复和无聊」＋实况「这关怎么这么长、很绕」「不想打了跳了吧」；天梯 2 70 分钟、energy crisis 58 分钟、死亡区 11:28 短而精 → 与 R731 §二.13 一致：**不追长度追节奏**。
14. **低信息条目处理**：BV1i7421d7fL（5.5，纯对抗）只取 3 条地图线索（楼上秒杀点、连接位火、心形霓虹房），不进设计依据。

## 三、R731 只读学习线归档（已回报 100%，本轮归档）

- 子代理 `o_0000DRPVyor`（18:56 派出，只读：未启动游戏、未编译、未改 repo/autopilot）：status done / 100%；产出 `D:\L4D2_Work\_r731_study\study.md`（42,047 B）、`sources.json`（93 条，71,233 B：S001–S038 引擎/VDC、S101–S128 规范、S201–S227 本机源码/门禁实测）、`probe\r731_light_probe.py`（退出码 0）、三份原始调研。
- 主代理归档：`repo/reports/r731_study_lighting_readability.md`、`repo/reports/r731_study_sources.json`（原样拷贝，未改一字）；并在 `r706_video_watch_notes_p4j.md` §三 补记「已回报并归档」。
- 关键数字（学习线原文引用）：
  - metro 门禁 66 机位 `shot.overexposed` worst **18.22% / 19.62% / 16.47%**；city **0.48% / 0.55% / 0.80%**；组均 mean **134.9 / 134.13 / 116.51** vs city **82.2 / 76.0 / 83.4**（约 38 倍、1.64 倍）；最差帧 `H1_01_b`、`H2_01_b`；门禁阈值 25% 偏松；暗片 0/66，最暗 60.56/68.43/64.77。
  - metro BSP 实测：三关 `light` **203 / 201 / 209**、`light_spot` **0**、`env_cubemap` **0**、`env_sprite` 3/3/6；**每关 10 盏 `>255`**（300×2、280×2、285×6）；`light_environment` `_light 176 166 158 315` / `_ambient 112 106 100 368`（city 夜档 `_light 120 140 205 26` / `_ambient 72 84 120 26`）。
  - 管线：现役 `vrad -fast -LDR`，HDR 块由 `bsp_ldr_to_hdr.mjs` 原样复制 LDR 块 → 「HDR 光照 == LDR 光照」疑点（VDC 口径 HDR≈LDR 一半，L4D2 只跑 HDR）；`tonemap` 方向有矛盾（须先 A/B）。
  - 规范：GB/T 16275-2008 表 4（地下站厅 200 lx、站台 150 lx、隧道 5 lx、道岔 20 lx、售票室 300 lx；2008 版已于 2026-05-01 废止）、Uo ≥0.7、UGR ≤22、Ra ≥80、疏散照明 5.0/3.0 lx、60 min、过渡 1:10~1:15 / 2:1~4:1；GB 50157-2013 无独立照度表（引 GB/T 16275）、GB 50034-2013 已于 2024-08-01 废止。
  - 结论：**过曝已坐实（有指标）**；**死黑「无指标可测」≠不存在**（需新增 `p_dark`、关/开手电对比、停电帧、4×4 均匀度等 4 只指标）。
- 主代理裁定：G1–G10 与 P0/P1/P2 列为「metro 照明验收单 v1」候选；数值阈值（G1 5%、G3 0.55、G6 0.40/0.25、G7 各比值、G8 787u）**待标定后再定稿**；P0-1..P0-4 为下一工程轮首批动作（当前「先把视频看完」期间不落地）。⚠ 学习线自标：规范新旧版数值未拿全（新版 GB/T 16275-2025、GB/T 50034-2024 未取到），不可当定稿引用。

## 四、收尾

- 门禁：`-Action heartbeat`（19:19、19:22 OK）→ `-Action end -Token e1f13ba45341 -Outcome "R732: P4 +9 notes -> 387/685 (56.5%), P4 204/502; R731 study archived (lighting/overexposure); commit <见 STATE/QUEUE>; user directive: videos first"`（返回 RELEASED 见 STATE/QUEUE）
- STATE.md / QUEUE.md / VIDEO_WATCH_PROGRESS.md：已更新
- 本地提交：**`8b618fd`**（本报告＋`r706_video_watch_notes_p4j.md` §三 补记＋`r731_study_lighting_readability.md`＋`r731_study_sources.json`；`git add` 指定文件，**未 push**，未 `git add -A`）；补记小提交哈希见 STATE / QUEUE
- 门禁释放：`-Action end -Token e1f13ba45341` 已调用（结果 RELEASED 见 STATE / QUEUE）
- 交接：3 个 worker（PIDs 7156/7632/848）继续跑 `p4_list_r730.txt`；收尾时 `r730_status.py` → `noted/skip 43 ready_unwritten 0 pending 292`，在途 3 条（BV1zVu26pEHo、BV1WFp9zaERJ、BV1EZ421u7vU）；下轮开工先跑 `r730_status.py` 按最新口径「先把视频看完，其他内容延后」续写 notes
- R731 学习线已闭环（回报＋归档）；R732 无新派学习线（沿用 R731 学习线归档）
