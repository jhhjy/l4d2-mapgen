# R706 P4 视频精看队列 · p4e（R726 轮）——新增 13 条 notes

- 轮次：R726（2027-01-01 14:41 起，触发词「继续」）
- 门禁：`guard.ps1 -Action begin` → `ACQUIRED token=808009630ef6`；收尾 `-Action end` 释放（见文末）
- 方式：B 站 360P 下载 → 48 帧抽帧 3 张 4×4 蒙太奇目检 → faster-whisper small ASR 全读 → 手写 `deep\<BV>\notes.md`
- 并行：3 个 `batch_worker.py` 分批跑 `p4_list_r726.txt`（408 条：3 条在跑置顶 + 其余 P4 未完成；已排除两个 mod 与卡死条）；收尾时停止（LEFT=0）

## 统计（验证来源：`build_watch_queue.py` 输出、`progress_live.py`、`watch_queue.json`）

| 指标 | R725 收尾 | R726 收尾 | 变化 |
|---|---|---|---|
| 全队列 noted | 274 / 685（40.0%） | **287 / 685（41.9%）** | +13 |
| P4 noted | 91 / 502 | **104 / 502（20.7%）** | +13 |
| 队列状态 | — | noted 287 · todo 391 · media 2 · media+asr 5 | — |
| 本轮新增 notes | — | **13** | — |

- 备份：`D:\L4D2_Work\_r703_watch\watch_queue_before_r726.json`（重建前）；重建后 `watch_queue.json` 由 `build_watch_queue.py` 生成（输出 `queue 685 skip 11 {'P0':10,'P1':22,'P2':98,'P3':53,'P4':502}`）
- 进度文件：`D:\L4D2_Work\autopilot\VIDEO_WATCH_PROGRESS.md`（`progress_live.py` → `PROGRESS 287/685 (41.9%)`）

## 一、本轮新增 notes（13 条，按完成时间）

| # | BV | 标题（简） | UP | 时长 | 评分 | 核心看点 |
|---|---|---|---|---|---|---|
| 1 | BV1br421J7sx | 超速感染 Infection Overdrive · 近战无伤写专单通 | 玄猫恋晓月 | 16:33 | 8/10 | 6 段无口播；0/6 油桶 HUD→1/6；黄字“△ 它们来了…”；EXIT 红门；红顶凉亭/海边门廊；与 BV1sX4y1H7wA 同图 |
| 2 | BV1fL411q7H1 | 官图 Dark Carnival 突变「孤身一人」专家 | 墨染玄黎 | 34:05 | 8/10 | 官方单人五件套：无小怪只特感按战役节奏、开局大枪、一次黑白瓶容错、投掷只剩燃烧瓶、专家 Tank 一击不死；警报车无小怪不触发尸潮 |
| 3 | BV1ow411P77L | 高能笑到缺氧多人多特搞笑剪辑 | 墨染玄黎 | 18:16 | 6.5/10（低机制信息） | 0/4 HUD；Charger 吸附距离体感；官方救援 UI |
| 4 | BV1MBBvYEEQL | 孤独 5（Glubtastic 5）爆笑四人 vlog | 墨染玄黎 | 31:34 | 8.5/10 | 存档点绿人/机关可学可破/塔防 8 波/脚本卡关卡怪 BUG/第 5 关拆水晶 Boss 战＋追逐战 RPG |
| 5 | BV1YEqdBMERP | 双手被捆（不能推/近战）孤身一人 dead vacation | 墨染玄黎 | 13:18 | 8/10 | 拿包挡推、用头撞玻璃/油桶、楼梯不能推＝死亡、站扶手躲 Charger、Tank 在场压制特感口播 |
| 6 | BV1na4y1D7QH | 死囚区 Death Row 重置版 写专单通 | 墨染玄黎 | 21:29 | 8/10 | 室内藏路＋大红字“出口”；黑＋树影差评；固定刷物资；贴安全屋门顶门 Tank 打不烂（有概率失败）；第三关无机关纯绕；救援关高处安全点 |
| 7 | BV1o14y1d7Ph | 幽灵船 Death Aboard II 四人黑枪写专未剪辑 | 墨染玄黎 | 46:34 | 7.5/10 | 修电源下水道无特感、推机关停尸潮、八个点 bug 点不稳定、热气球救援、“WITCH 杀手”提示面板、船坞码头/涵洞小船 |
| 8 | BV1Sw4m167UQ | 迷失于诅咒 Lost and Damned 神级风景图 写专单通 | 墨染玄黎 | 24:30 | 8.5/10 | 冷暖对比莫奈/晚霞石屋海岸；顶部油桶 HUD“0/8”；08:51 蓝字“↑ Activate drawbridge”；橙/红两种油桶；灌油只来特感可逃课；Tank 在场停刷特感两次口播；石头陷阱 |
| 9 | BV17GQSYzEmj | 左或右 left or right 分支选择向三方图 写专 | 墨染玄黎 | 26:37 | 8.5/10 | 多结局（结局一不触发救援/结局二闪退/坏结局＝抛弃人机判定＋上机本体留原地无结束画面）；安全屋无包需自带；特感寻路被卡；假护栏；烟火引直升机＋消防车梯守点；救援关前半“孤身一人模式” |
| 10 | BV1K2wJecEfu | 暴风骤雨·暴雨 Hard Rain: Downpour 官图改 写专单通 | 墨染玄黎 | 22:36 | 8.5/10 | 官图改三法：堵老路开新路/室内化延尸潮/暴雨返程氛围；返程不对称（车头低车尾高）＋救护车留针给返程；继承官方已修 8 个点；本地 30ping 推 Jockey 判定迷；水减速恶心；01:28/14:54/19:13/20:11/21:08 多条上屏提示 |
| 11 | BV13swWz3EQf | 地心引力（国产高难）5 人 14 特 25s 实况 | 墨染玄黎 | 151:36 | 6.5/10（低机制信息，长实况） | 136:27 英文 HUD 任务句“Collect rocket oxidizer, ammonium powder and magnesium to make thermite to open door”；收集物随机化；四门守点/梯口守点；洪水涉水＋亮绿毒液大厅；电池扣血；“WRONG WAY”牌/“食堂”招牌；救援关重机枪＋高爆弹弹片；作者嫌补给少 |
| 12 | BV1ou411G72a | 感染电台 Infection FM 写专单通（坑爹图） | 墨染玄黎 | 22:43 | 8/10 | 反面教材：不进范围也照刷（07:00）；**撤离动画期间玩家本体可被打死**（16:00–17:44，开无敌才录到结算）；每关固定 1 瓶胆汁其余随缘；安全屋无包无弹；机关按两次无反馈；向外开的门卡人；警报车改胆汁逻辑；氧气罐炸墙；窗台 bug 点 |
| 13 | BV1ki421k7pa | 沙县（Drikanti）写专单通 | 墨染玄黎 | 26:00 | 8.5/10 | 4 帧同条白字提示“Beware! Calling the elevator will alert the Horde.”；守点机关前照刷特感（再吐槽）；“全是守点机关节奏拖沓”；油桶三形态（封路/机关桶复用/灌油矿车碾人）；空气墙一举两得；木板可穿射；电梯特感刷楼下；结算数据全 0 |

（各条详细要点、ASR 校读与置信度见 `D:\L4D2_Work\_r703_watch\deep\<BV>\notes.md`；评分口径与前几轮一致：8–9＝高机制信息，6.5＝低信息如实标注）

## 二、跨视频结论（合并本轮 13 条）

1. **可上屏提示大量实证（给 R726 学习线“翻案”提供视频侧证据）**：本轮画面至少 6 处**地图自身**的 HUD 文字提示/警示——`0/8`、`0/6` 油桶 HUD（BV1Sw4m167UQ、BV1br421J7sx）；`↑ Activate drawbridge`（BV1Sw4m167UQ 08:51）；英文任务句 “Collect rocket oxidizer…”（BV13swWz3EQf 136:27）；“Beware! Calling the elevator will alert the Horde.”（BV1ki421k7pa 4 帧）；“⚠ 你发现了 Witch”/“△ 它们来了…”/“✓ 救援船到了，快上船！”（BV1ou411G72a、BV1K2wJecEfu、BV1ki421k7pa）。→ 支持 R726 学习线：`env_instructor_hint`（icon_info）或 `ClientPrint(HUD_PRINTCENTER=4)` 可落地为 metro/city 的目标句/守点倒计时通道；**先按学习线 P1–P3 实机探针**，`say` 继续兜底。
2. **“守点机关开前照刷特感”成为反面教材共识**：BV1ou411G72a（07:00–07:17，“不管开不开机关都照刷”）与 BV1ki421k7pa（12:06–12:15，“正常到机关点特感应停刷，作者没取消，很卑鄙”）**两图独立吐槽同一件事**；BV1ki421k7pa 同时吐槽“整图全是守点机关→节奏拖沓”。→ **metro/city 裁定：守点机关未开启时必须停刷/仅少量已存在特感；单图守点密度设上限、与走图/解谜/追逐交替。**
3. **撤离/终局类 BUG 的两个实证**：① BV1ou411G72a「撤离动画期间玩家本体留原地可被攻击→过得了关却判失败/拿不到结算」；② BV17GQSYzEmj「坏结局抛弃人机判定＋本体留原地无结束画面」；③ BV1ki421k7pa「结算界面数据全 0」；④ BV1K2wJecEfu「官图已修 8 个点被三方图继承」。→ **metro/city 终局探针必须补：outro 期间玩家是否受击/被控、结算数据是否非零、旧无敌点是否漏改。**
4. **Tank 在场时的特感刷新**：BV1YEqdBMERP、BV1Sw4m167UQ 两票“Tank 在场停/压特感”；BV1fL411q7H1 口播自相矛盾；BV1ki421k7pa 则说“Tank 一死特感立马复活（像对抗）”——间接支持“Tank 在场时特感受限”。→ 仍列为**待实机探针**（R722 同题未定论）。
5. **补给与保底的平衡口径**：多个作者（BV1ou411G72a、BV1ki421k7pa、BV13swWz3EQf）都说“安全屋不给包/弹药/补给不够”是差评点；BV1ou411G72a 给出可学做法：“**每关固定 1 瓶胆汁保底，其余物资随缘**”。→ metro/city：安全屋必须有基础补给；随机物资设保底（至少 1 件投掷）。
6. **机关手感清单（从翻车里提炼的正面规格）**：① 开机关/呼叫电梯必有**可见＋有声反馈**（BV1ou411G72a 两次无反馈被吐槽）；② 需多步的机关在 HUD 显示进度（1/2，学 BV1Sw4m167UQ 的 0/8）；③ 向外开的门在逃生路线上改成向内开/可侧身开（BV1ou411G72a）；④ 空气墙防偷鸡要配 `func_nav_blocker` 类特感禁行，别卡怪（BV1ki421k7pa“一举两得”正面，多图“卡 Hunter/Tank”反面）；⑤ 木板薄墙要么挡子弹要么明示可穿（BV1ki421k7pa）。
7. **好点子池（给 metro/city 选题）**：警报车改胆汁逻辑（发出噪声→小怪跑向车而非玩家）；氧气罐打爆炸墙开路；灌油矿车自动推进碾压一路僵尸特感；返程专属补给（来时看见、回程再拿）；救护车留针；四门任意顺序守点；电梯轿厢可透铁板射击但特感限一只从下层上；“去程看过、回程可用”的记忆设计。

## 三、R726 只读学习线（已归档）

- 归档文件：`reports/r726_study_instructor_hint_clientprint_flip.md`（35,998 B）、`reports/r726_study_sources.json`（19,637 B）；源目录 `D:\L4D2_Work\_r726_study\`（另含 `evidence\` 与 4 个只读探针脚本，未提交）。
- 题目：《L4D2 可上屏目标/教学提示与守点倒计时的可行机制——对 R725「env_instructor_hint / game_text 不上屏」结论的翻案核查》。
- 结论（子代理产出，综合信心 8.5/10，**未实机**）：
  - `game_text`：维持“机制性死路”（发 `HudMsg`，L4D2 客户端不 hook）；
  - `point_worldtext`：维持不存在（9/10）；
  - `env_instructor_hint`：**部分翻案**——官方现网图在用（`c6m3_port` 8 个、`c13m2` 1 个），当前 2.2.4.3 `server.dll/client.dll` 有 `CEnvInstructorHint / InputShowHint / hint_caption / hint_static / hint_icon_onscreen / C_GameInstructor`，pak 内有 `instructor_lessons.txt` 的 "Serverside Hint" 模板与 `mod_textures.txt` 全套 `icon_info/icon_tip/icon_alert/…`；旧失败首要嫌疑是**缺 `hint_static`/`hint_target` 或图标名/activator 用法不当**。正确用法：`hint_static=1`（HUD 固定位）或 `hint_static=0 + hint_target`（世界锚点）；`hint_icon_onscreen=icon_info`；`hint_auto_start=0`、`hint_display_limit=0`；caption ≤100 字符；
  - **新发现通道**：VScript `ClientPrint(player, 4, text)`（`HUD_PRINTCENTER`）→ `TextMsg` → `CHudChat::MsgFunc_TextMsg` → 居中白字（y≈35%，时长 `scr_centertime`）；纯 `.nut`、零实体、不影响 VMF/NAV/0x40；受 `cl_showtextmsg` 管；
  - 建议（未实施）：**A1 `ClientPrint(null,4,…)` + R725 `say` 双通道做 16s 守点倒计时（12/8/4s）**；**A2 运行时 `SpawnEntityFromTable("env_instructor_hint", …)` 或 B 方案 VMF 静态点实体做一句话目标句（icon_info）**；均需下一轮按学习线 P0–P5 探针实机验证（先读 console.log 无报错再键控，fixture 放 `_r7xx_work\`）。
  - 对 R725 报告的修订建议：`env_instructor_hint` 不应再写“不经翻案不可用/没有图标资源”，改为“机制可用，落地前需探针”；R725 首选 A+B1 升级为 “`say` + `ClientPrint` + 信标分段变色”。

## 四、遗留 / 下一轮起点

- **本轮 worker 收尾状态**：3 个 worker 已停止，`LEFT=0`。中断时 `deep\` 里的中间态（下轮 `watch_one` 会自动续跑/复用 wav）：
  - `BV11iL7z1EMA`（一息尚存 写专单通，26:17）：media 态（3 张 montage 已出，ASR 未跑完）
  - `BV1rc411c75m`（激流 写专单通，19:56）：media 态（3 张 montage 已出，ASR 未跑完）
  - `BV1NvyoYpEZZ`：仅 meta.json（未开始）
  - `BV1ub4y1T7GQ`（死亡汽油弹 写专单通，18:01）：media+asr 已齐（436 段），**待读待写 notes**
  - `BV1KX4y1v7ZS`（萌新杯对抗比赛，27:40）：media+asr 已齐（738 段），待判定（对抗比赛非地图，预计低机制信息）
- **应跳过**：`BV1LD421n771`（“生还变身特感”mod，06:55）→ 按口径 mod 不写 notes；`BV16JroBcE3D`、`BV1XDoMYFEVc` 为早期已跳过 mod。
- **下载超时**：`BV1zVsZe2EBL`（w1 报 ReadTimeout）→ 仍为 todo，下轮重试下载。
- **待回报的观察**：Tank 在场停刷特感口播（2 票＋1 矛盾＋1 间接）待实机探针；可上屏提示通道（R726 学习线 P1–P3）待探针；metro/city 终局 outro 受伤/结算数据/旧无敌点清点列入下一轮全量重编前的检查项。
- 上一轮遗留未变：R725 材质门禁（`tool/gate-assets.mjs` 规格）未实施；R725 守点倒计时方案未实施。

---
- 门禁结束：`guard.ps1 -Action end -Token 808009630ef6 -Outcome "R726: 13 notes (+287/685=41.9%, P4 104/502) + R726 学习线归档; workers stopped LEFT=0; 本地提交未 push"`
- 信心指数：本轮 notes 机制证据 8–8.5/10；报告统计（来自脚本输出）9.5/10；学习线结论为子代理产出且未实机 8.5/10；综合 **8.5/10**。
