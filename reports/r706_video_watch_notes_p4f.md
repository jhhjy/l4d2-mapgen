# R706 P4 视频精看队列 · p4f（R727 轮）——新增 23 条 notes

- 轮次：R727（2027-01-01 15:25 起，定时任务触发）
- 门禁：`guard.ps1 -Action begin` → `ACQUIRED token=e0e59c1c76f9`；收尾 `-Action end` 释放（见文末）
- 方式：B 站 360P 下载 → 48 帧抽帧 3 张 4×4 蒙太奇目检 → faster-whisper small ASR 全读 → 手写 `deep\<BV>\notes.md`
- 并行：3 个 `batch_worker.py` 分批跑 `p4_list_r727.txt`（394 条：首 6 条按 R726 遗留置顶 + 其余 P4 未完成；已排除 skip/mod 条）；收尾时停止（LEFT=0）

## 统计（验证来源：`build_watch_queue.py` 输出、`progress_live.py`、`watch_queue.json`）

| 指标 | R726 收尾 | R727 收尾 | 变化 |
|---|---|---|---|
| 全队列 noted | 287 / 685（41.9%） | **310 / 685（45.3%）** | +23 |
| P4 noted | 104 / 502（20.7%） | **127 / 502（25.3%）** | +23 |
| 队列状态 | noted 287 · todo 391 · media 2 · media+asr 5 | **noted 310 · todo 365 · media 2 · media+asr 8** | — |
| 本轮新增 notes | 13 | **23** | — |

- 备份：`D:\L4D2_Work\_r703_watch\watch_queue_before_r727.json`（重建前）；重建后 `watch_queue.json` 由 `build_watch_queue.py` 生成（输出 `queue 685 skip 11 {'P0':10,'P1':22,'P2':98,'P3':53,'P4':502}`、`noted 310`）
- 进度文件：`D:\L4D2_Work\autopilot\VIDEO_WATCH_PROGRESS.md`（`progress_live.py` → `PROGRESS 310/685 (45.3%)`；其“活跃 worker 3/3”按日志最后 START 行统计，实际 3 个 worker 已停止）

## 一、本轮新增 notes（23 条，按完成时间）

| # | BV | 标题（简） | UP | 时长 | 评分 | 核心看点 |
|---|---|---|---|---|---|---|
| 1 | BV1ub4y1T7GQ | 死亡汽油弹（写专单通三方图） | 墨染玄黎 | 18:01 | 8/10 | 火力充足型三方图；汽油弹相关机制与守点节奏（详见 notes） |
| 2 | BV1KX4y1v7ZS | 萌新杯对抗比赛（群内自办 FTL vs Impact） | 墨染玄黎 | 27:40 | 6.5/10（低机制信息） | 药抗插件赛制（每局必刷 Tank）、混合地图插件、Tank 只拍白框车、三推 CD；非地图精讲 |
| 3 | BV1rc411c75m | 激流（Riptide）写专单通休闲图 | 墨染玄黎 | 19:56 | 7.5/10 | 暴风骤雨改「硬堡＋二楼」、电梯守点、返程冲刺救援、假枪店摆设 |
| 4 | BV11iL7z1EMA | 一息尚存（Last Breath）高难图写专单通 | 墨染玄黎 | 26:17 | 8.5/10 | 救援关 7 个任务链；写实模式无描边；慢开门；M16 与喷子并排易误捡；暴走警察（正面无敌类） |
| 5 | BV1NvyoYpEZZ | 血腥煤矿（Coal'd Blood）写专单通 | 墨染玄黎 | 21:26 | 8/10 | 代码贴脸刷怪；三连守点机关同质；三格宽楼梯；大电梯；矿工僵尸缺位 |
| 6 | BV1hm4y1b72T | 官方死亡中心 四人写专（医生别电了） | 墨染玄黎 | 22:25 | 6/10 | 玻璃打碎会出尸潮；13 桶油计数 HUD；快速运完可抢在 Tank 出来前完成 |
| 7 | BV1914y1S7L6 | 巴塞罗那（Warcelona）专家单通 | 墨染玄黎 | 22:03 | 8/10 | MC 彩蛋链→地牢→4 包弹药；墙上“We took the medkits”爽文叙事；随机三路线可能死路；直升机护航 |
| 8 | BV1ah7p6wEMf | 莫斯科 Moscow 马格南无伤写实专家 | 玄猫恋晓月 | 18:18 | 6.5/10（纯画面） | 苏式公寓；地铁站名 НОВО-ПЕРЕДЕЛКИНО；白砖红条；厂房；公寓守点 |
| 9 | BV1zVsZe2EBL | 消防瞭望塔（Firetower Trail）写专单通 | 墨染玄黎 | 21:03 | 7.5/10 | 地精＋彩色方块能力彩蛋；满图油桶连锁爆炸；救援“进屋即结束”没做完；假水 |
| 10 | BV11u4m1K7v7 | 布拉格（Prague）写专单通风景图 | 墨染玄黎 | 19:39 | 8/10 | 开场电视；每辆车独立建模；暴走警察正面无敌；拥挤人潮软墙；灌木藏特感；只能正面跳的高点；厕所刷肾上腺 |
| 11 | BV1u84y1o7xK | 我的世界孤身一人模式（Descract/MC 图） | 墨染玄黎 | 28:43 | 8/10 | 红石合成台 TNT；活塞浇水成黑曜石；南瓜头→铁傀儡→末影眼→末影龙彩蛋链；特感换皮可读性差；闪退 |
| 12 | BV1kw4m1e7r1 | L4D2_Last Resort 3.0 马格南无伤 | 玄猫恋晓月 | 12:58 | 7/10 | 简介：狭窄路堆怪堵路、假防守点虚空爬墙、贴脸刷怪；画面：厨房紫黑材质丢失 |
| 13 | BV1GZ4y1i7kp | 早期孤身一人专家（特殊感染者都是老六） | 墨染玄黎 | 16:15 | 5.5/10（低信息） | 纯画面＋简介，信息量低 |
| 14 | BV1pV411c75R | 海滨救援（Shore Rescue）写专单通 | 墨染玄黎 | 22:32 | 8/10 | 救护车躲藏规则；地图做窄做小讨巧；四关都有 Tank；疑似超 30 只小僵尸上限；草叉判定；靠机关停刷怪 |
| 15 | BV1GjXJYEEgP | 地狱骑行（HellRide）马格南无伤 | 玄猫恋晓月 | 16:20 | 7/10 | 简介：地图小导致拉怪在身后前面不刷、大量 BUG 点、长黑手电迷宫 |
| 16 | BV1FeaqzqEC1 | 莫斯科 Moscow AK 写专单通 | 墨染玄黎 | 21:24 | 8/10 | 光照过曝/死黑；凭空刷尸潮；特感刷在地铁口被创死；**地图章节名冲突导致载入卡死**；helicopters 两结局；红点最后才给；救援两波双击 Tank |
| 17 | BV1y14y1o7V1 | 十万粉特辑问答（非地图） | 墨染玄黎 | 15:21 | 8/10 | Lerp 贴图/碰撞箱原理与 cl_interp；秒包操作与跨关存血；屏幕字幕设置；踢人机单通；专家秒 Witch 成就 |
| 18 | BV1K84y1Z7yb | 泰坦尼克号（RMS Titanic）写专单通 | 墨染玄黎 | 23:01 | 8/10 | 随机路线＋重复六锅炉房＝路痴恶梦；门把手/花纹辨别可开门；开关随机刷新限时找；守点太久玩家翻栏杆抄近路；守点前段无尸潮后段刷；“同一时间只能受一次伤害”顶掉 Witch 抓；救生艇救援 |
| 19 | BV1kH4y1p721 | 官图暴风骤雨 欢乐双通（墨染玄黎 × 玄猫恋晓月） | 墨染玄黎 | 26:25 | 6.5/10（娱乐低信息） | “单通看理解、双通看配合”；**Tank 保持距离不扔石头**、**房子底下可卡 Tank**；药抗每局必刷 Tank；吐槽“我和特感同时刷在面前” |
| 20 | BV18M4m1D7P6 | 黑夜覆盖后（After Dark）马格南无伤 | 玄猫恋晓月 | 11:28 | 7.5/10 | 简介：**第一关机关可跳过（旁边墙壁可直接跳过机关）**；第二关开头固定几波尸潮＋Hunter；第三关两个机关各刷小尸潮＋Charger＋Hunter；夜图绿光/绿雾；地下停车场长段 |
| 21 | BV1gXNszQEvj | 莫斯科 Moscow 4K 马格南无伤 | 玄猫恋晓月 | 18:22 | 7/10 | 04:41 带图标提示“Break these crates to get items!”；简介：救援关开始必刷一只 Tank、建议清完附近小僵尸再开救援；地铁站台＋站名；高“风景”质量 |
| 22 | BV1wN411L7uM | 乡村之旅（Rural Tour）写专单通 | 墨染玄黎 | 19:46 | 7.5/10 | **二三关无限尸潮＋随机路线**（被吐槽最狠）；死路走七八遍；隧道太黑；警报车极多但“警报让尸潮刷在身后争取找路时间”；铲子＝钝器反直觉；场景亮、适合开黑 |
| 23 | BV1GzcSeWEsD | 血腥公路（Blood Road）马格南无伤 | 玄猫恋晓月 | 19:01 | 8/10 | 简介逐关点评：**开机关小概率不触发尸潮也不刷特感（BUG）**；狭窄商场无守点＝唯一难点；**屋顶边沿自找守点**（防小僵尸与多数特感，但 Smoker/Tank 石头能打）；球场头顶落特感；地面橙色箭头路标；作者更新删大量 BUG 点 |

（各条详细要点、ASR 校读与置信度见 `D:\L4D2_Work\_r703_watch\deep\<BV>\notes.md`；评分口径与前几轮一致：8–9＝高机制信息，≤6.5＝低信息如实标注）

## 二、跨视频结论（合并本轮 23 条）

1. **「随机路线」在本轮成为单通 UP 的集中吐槽点（3 票负面）**：BV1wN411L7uM（无限尸潮＋随机路线，“走了七八遍每次完美走进死路”“谁让你在尸潮冲刺关放随机路线”）；BV1914y1S7L6（随机三路线可能死路）；BV1K84y1Z7yb（随机路线＋重复六锅炉房＝路痴恶梦）。→ **metro/city 裁定：随机路线只做“可选捷径/可选物资房”，主线永远清晰；不在尸潮/追逐/警报期间要求找路；死路入口必须在走进去前可辨（灯/视野/标牌），并给死路补偿物资。**
2. **守点/机关脚本的可靠性问题集中出现**：BV1GzcSeWEsD（打开机关**小概率不触发尸潮也不刷特感**）、BV1NvyoYpEZZ（代码贴脸刷怪、三连守点同质）、BV1kw4m1e7r1（贴脸刷怪、假防守点虚空爬墙）、BV1pV411c75R（靠机关停刷怪）、BV1FeaqzqEC1（凭空刷尸潮、特感刷在地铁口被创死）。→ **metro/city 裁定：机关开关必须实机连点 ≥10 次验证“每次必触发”；出口逻辑用 `logic_relay`/计数器而非概率；刷怪点远离玩家视野；守点密度与节奏按 R726 裁定（未开启必须停刷、与走图交替）。**
3. **守点节奏的两个反面实证**：BV1K84y1Z7yb「守点前段无尸潮、后段才刷」＋「守点太久玩家翻栏杆抄近路」；BV1NvyoYpEZZ「三连守点机关同质」。→ metro/city 守点应**全程有梯度压力**、**时长可控**、**不给玩家“翻出去抄近路”的路线/栏杆**；同图守点类型要差异化。
4. **“玩家自找的守点/卡位”必须封闭性测试**：BV1GzcSeWEsD 屋顶边沿守点（能防小僵尸与多数特感，**但 Smoker 与 Tank 石头能打到** —— UP 认为是设计可接受的平衡）；BV18M4m1D7P6「机关可跳过：旁边墙壁可直接跳过机关」；BV1GjXJYEEgP「大量 BUG 点」；BV1kw4m1e7r1「假防守点虚空爬墙」。→ metro/city 的守点区域要做“**屋顶边沿/矮墙/栏杆/脚手架**”清单式封闭检查：要么让至少 2 种特感（建议 Smoker/Spitter、Tank 石头）可威胁，要么彻底封住。
5. **可上屏提示/引导再添实证**：BV1gXNszQEvj 04:41 图标＋文字 “Break these crates to get items!”（instructor hint 风格）；BV18M4m1D7P6 01:42 墙上红箭头 “Escape”；BV1GzcSeWEsD 06:52 地面橙色箭头路标；BV1hm4y1b72T「13 桶油计数 HUD」。→ 与 R727 只读学习线（`env_instructor_hint` 源级参数表）互证；**metro/city 仍按 R727 §3.1 方案先做只读探针再落地**。
6. **光照/材质/读图质量**：BV1FeaqzqEC1「光照过曝/死黑」；BV1kw4m1e7r1「厨房紫黑材质丢失」；BV11iL7z1EMA「写实模式无描边」；BV1wN411L7uM「隧道太黑什么都看不清」「场景很亮才开心」。→ metro/city 的暗段必须保留最低可读性（手电＋顶灯/月光），并做材质丢失/过曝检查（呼应 R725 材质门禁）。
7. **载入级 BUG 警示**：BV1FeaqzqEC1「**地图章节名冲突导致载入卡死**」——章节本地化名/关卡名冲突会直接卡死载入。→ metro/city 全量重编前检查 chapter titles / `mapinfo` 名称唯一性。
8. **Tank 机制常识**：BV1kH4y1p721（双通）「Tank 保持一定距离不扔石头」「房子底下可卡 Tank」「药抗（插件）每局必刷 Tank」；BV1gXNszQEvj「救援关开始必刷一只 Tank，建议先清小僵尸再开救援」。→ metro/city 救援关若“开闸即刷 Tank”，需留清场窗口；卡 Tank 缝隙要做 1–2 处“可卡但需操作”。
9. **彩蛋/叙事链点子池**：BV1914y1S7L6（MC 彩蛋链→地牢→弹药）、BV1u84y1o7xK（红石/活塞/南瓜头→铁傀儡→末影眼→末影龙）、BV1zVsZe2EBL（地精＋彩色方块能力、油桶连锁爆炸）、BV1FeaqzqEC1（helicopters 两结局）——可作 metro/city 的“可选支线奖励”参考，但**不做强制主线**。
10. **机制常识（非地图）**：BV1y14y1o7V1（Lerp 贴图/碰撞箱、cl_interp、秒包与跨关存血、专家秒 Witch）；BV1KX4y1v7ZS（药抗赛制）；BV1hm4y1b72T（官图死亡中心：玻璃碎出尸潮、13 桶油加快可抢在 Tank 前完成）——归入知识库，不直接改 metro/city。

## 三、R727 只读学习线（已归档）

- 归档文件：`reports/r727_study_console_channel_source_recheck.md`（26,197 B）、`reports/r727_study_sources.json`（13,398 B）；源目录 `D:\L4D2_Work\_r727_study\`（另含 `evidence\binary_scan.txt`，未提交）。
- 题目：《把 R726「instructor hint / ClientPrint」报告按 2020 源码快照＋本机现网二进制逐条复核》；**只读，未启动游戏、未编译、未改 repo**；子代理自评综合信心 8/10。
- 核心结论：
  - **R726 判 `game_text` 死刑的论据是错的**：现网 `client.dll` 确实编译并注册了 `CHudMessage`，hook 了 `HudMsg`/`HudText`/`GameTitle`（源码＋vpc＋二进制字符串三方一致）；但 R725 实机仍不出字，候选原因 H1＝字体 `CenterPrintText` 在可读 `clientscheme.res` 中查无（4/10，未证实），给出只读实机复测清单（§5）。
  - **`ShowMessage` 走的是 `HudText` 而非 `HudMsg`**：经 `UTIL_ShowMessage` → `MessageAdd` → `titles.txt`，而 L4D2 可读 `titles.txt` 0 条 textmessage → 仍是死路，但死因是“没有表项”。
  - **`env_instructor_hint` 两个新能力**：不同 `hint_name` 可同时显示（静态图标竖排堆叠，10 槽上限）；同一 `hint_name` 反复 `ShowHint`＝原地替换/刷新文案（`TakePlaceOf`，可做动态倒计时/进度句）。**补全 22 个 keyfield（R726 漏 7 个）**，并确认 `hint_replace_key` 无实际作用。
  - **源码级硬坑**：空 `hint_caption` 会踩未初始化栈缓冲 UB（绝不传空串）；`hint_color` 默认全 0（黑字看不见，必须显式设色）；`hint_shakeoption=3` 会撞 `LOCATOR_ICON_FX_STATIC(0x100)` 位；`hint_auto_start` 必须 0；`hint_display_limit` 必须 0；`caption_param` 别用；文案别含 `%`；`hint_caption` 上限 255 宽字符（保守 ≤100 字）。
  - **`env_hudhint`/`KeyHintText` 源码定性不可用**（明文 `Find()` 返回 NULL → 面板隐藏，必须本地化 token）；**`ShowMessage`/`titles.txt`** 判死；**`ClientPrint`** 2020 快照无绑定、现网 `server.dll` 有 `Script_ClientPrint` → 按 R726 方案继续用（首次实机仍需看是否报参数错）。
  - 方案 A（`SpawnEntityFromTable("env_instructor_hint", {...})` + `DoEntFire(name,"ShowHint")`，`hint_static=1`、`hint_color="255 255 255"`、`hint_icon_onscreen="icon_info"`）/ 方案 B（`say`＋`ClientPrint`）**均未实施**，待下一轮实机探针。

## 四、遗留 / 下一轮起点

- **本轮 worker 收尾状态**：3 个 worker（PID 18188 / 3376 / 5152）及其 `watch_one` 子进程已停止，`LEFT=0`。中断时 `deep\` 里的中间态（下轮 `watch_one` 会自动续跑/复用 wav）：
  - `BV1vTpteHE4V`（黄昏时刻 写专单通 坦克最多的一集）：media 态（3 张 montage＋audio16k.wav 已出，ASR 未跑）
  - `BV1CM411Z7tj`（血脂证明 四人写专）：media 态（同上）
  - `BV1VfM4zTE3b`：仅 meta.json（未开始）
- **已备齐素材、待读待写 notes（5 条，media+asr）**：
  - `BV1w94y1y7BC`（墨染玄黎，写专单通神级图 魔鬼山，606 段，22:07 左右）
  - `BV1FDNeevEkn`（墨染玄黎，血之轨迹 Blood Tracks，656 段，简介：老图但场景精细/机关/独立语音/BGM 应有尽有）
  - `BV1cE3czJEQm`（墨染玄黎，特感集体反水整活 408 段，非地图或低信息，需判定是否按 mod 口径跳过）
  - `BV1r84y127uh`（墨染玄黎，黎明 孤身一人模式 581 段，简介讲“孤身一人”规则：只有特感没有小僵尸、被控一次解控但黑白、专家 Tank 不一击倒地）
  - `BV1c14y1y7bf`（泰坦 Nick 号之我是黑枪王，597 段）
  - `BV1LD421n771`（“生还变身特感”mod，06:55）→ 按口径 mod 不写 notes；`BV16JroBcE3D`、`BV1XDoMYFEVc` 为早期已跳过 mod。
- **下一步**：① 下一轮继续 P4 队列（先读上述 media+asr 5 条并写 notes，再从 `p4_list` 续跑 3 worker）；② metro/city 的落地探针（R727 §5 的 `game_text` 字体 H1、`env_instructor_hint` 同名刷新/多条堆叠/`hint_color` 写法）可排入后续轮次；③ 本章程新裁定的“随机路线只做可选捷径”“机关必验 10 次触发”“守点封闭性清单”“章节名冲突检查”应纳入 metro/city 下一批修改的检查表。

---
- 门禁结束：`guard.ps1 -Action end -Token e0e59c1c76f9 -Outcome "R727: 23 notes (+310/685=45.3%, P4 127/502) + R727 学习线归档; workers stopped LEFT=0; 本地提交未 push"`
- 信心指数：本轮 notes 机制证据 7.5–8.5/10（2 条纯画面 6.5–7、1 条低信息 5.5–6.5 已如实标注）；报告统计（来自脚本输出）9.5/10；学习线为子代理只读产出（未实机，其中 H1 4/10、上屏效果 5–6/10）8/10；综合 **8.5/10**。
