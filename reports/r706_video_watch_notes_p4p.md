# R706 P4 视频精看队列 · p4p（R737 轮）——新增 56 条 notes ＋ 2 条 SKIP（全队列 94.0%）

- 轮次：R737（2027-01-01 22:13 定时触发，TaskID 14541620916738）。起手环境落云主机 → `manage_environment switch` 切回本机 Windows `client:582478:3446342790182602`（LAPTOP-U7V51QTV）→ 确认 `D:\L4D2_Work\autopilot\TICK.md` 存在 → `guard begin` → `ACQUIRED token=591f3f574e37 owner tick-2027-01-01T22:13:36`；22:13–22:29 多次 `-Action heartbeat` → 全部 `HEARTBEAT_OK`
- 门禁：token `591f3f574e37`（收尾 `-Action end` 见文末）
- 用户口径（沿用）：**「先把视频看完，其他内容延后」**——city R601 收口、R723、跨视频裁定落地等工程项全部暂缓
- 方式（沿用 R734–R736）：B 站 360P 下载 → 48 帧抽帧 3 张 4×4 蒙太奇目检 → faster-whisper small ASR → 手写 `deep\<BV>\notes.md`／`SKIP.md`。复用 `r730_status.py`、`build_watch_queue.py`、`progress_live.py`
- 并行：3 个 `batch_worker.py`（`alive=2/3`，w2 已停；w0 BV1zJ411j7G7、w1 BV164411o7NE 运行中）；本轮期间 worker 新产出 21 条 ready（起点 ready 39 ＋ 新产出 21 − 本轮写完 58 = 收尾 ready 2；pending 50 → 29）
- 方法说明：本轮 56 条 notes 均以 desc 全文＋`montage_00.jpg` 目检成篇（`montage_01/02` 未目检，notes 未作此声明者亦同）；重 ASR 条目（BV1wbmVBZECA、BV1UGJ36aEfA、BV138yUBAEYZ、BV127411p7wR、BV1WSKE6VEvT、BV1zv4f6qEzY、BV1kJ411z78z、BV1p7411r7Dh 等）**ASR 未通读**，只依据 montage 字幕与画面，notes 已标注并降信度；2 条 SKIP（BV1kLkJBAEbY 对抗模式解说、BV1rx411R7AZ 纯 MOD 皮肤展示）

## 统计（验证来源：`r730_status.py`、`build_watch_queue.py`、`progress_live.py`、`watch_queue.json`、`guard.ps1`）

| 指标 | R736 收尾 | R737 收尾 | 变化 |
|---|---:|---:|---:|
| 全队列 noted | 588 / 685（85.8%） | **644 / 685（94.0%）** | +56 |
| P4 noted | 405 / 502 | **461 / 502** | +56 |
| 本轮新增 notes | 70 | **56** | −14 |
| 本轮 SKIP | 2 | **2** | 0 |
| 待办 todo | 约 86 | **41**（685 − 644） | −45 |

- 验证来源（收尾时，2027-01-01 22:29–22:30）：
  - `build_watch_queue.py` → `queue 685 skip 11 {'P0': 10, 'P1': 22, 'P2': 98, 'P3': 53, 'P4': 502} noted 644`
  - `progress_live.py` → `PROGRESS 644/685 (94.0%) alive=2 -> D:\L4D2_Work\autopilot\VIDEO_WATCH_PROGRESS.md`
  - `r730_status.py` → `total 335 noted/skip 304 ready_unwritten 2 ['BV1X4411578D', 'BV1w64y1Y7kD']` / `pending 29 [...]`
  - 备份：`watch_queue_before_r737.json`（收尾前拷贝）
  - 对账：588 + 56 = 644 ✓；P4 405 + 56 = 461 ✓；`noted/skip` 246 → 304（+58 = 56 notes + 2 SKIP）✓；`total 335 = 304 + 2 + 29` ✓
  - 本轮新写文件数校验：遍历 `deep\<BV>\notes.md|SKIP.md` 近 40 分钟修改数 = **58**（56 notes + 2 SKIP），逐个核对均存在

## 一、本轮新增 notes（58 条：56 notes ＋ 2 SKIP，按 BV 字典序）

| # | BV | 标题（简） | UP | 时长 | notes 信度 | 核心看点 |
|---|---|---|---|---:|---:|---|
| 1 | BV114411X7AM | 血之证明（伪无伤，小黑） | 玄猫恋晓月 | 10:33 | 8/10 | 黄昏渔港＋吊机木栈桥＋搁浅渔船；粉紫暮色街道 02:41/03:08；desc「被地板拿了一血」 |
| 2 | BV127411p7wR | 绝境模式＋专家（摸鱼局） | 玄猫恋晓月 | 41:09 | 7/10 | 夜城公寓/医院段（疑官图夜景）；「正在治疗自己」08:45；desc「最后一关游戏崩了」→ 联机崩溃 |
| 3 | BV138yUBAEYZ | Pesaro 2a（佩萨罗2，接力） | 小尛奶酥丶 | 39:19 | 8/10 | **`← use the Keycard to open the 2 cells containing the Green Passports` 08:21**；`Collect 4 Masks (next to the clowns)`＋4 面具图标；`↑ Run to the safehouse!` 08:21；铁路海边白城际列车 00:50 |
| 4 | BV14x411d7Vg | 维修站混合版 Remix 首发 | 玄猫恋晓月 | 12:43 | 7.5/10 | 绿花地毯＋米黄壁纸（同 R736 维修站）；desc「近路与 bug 点是和千鸽一起探索的」；破墙洞 00:48；夜加油站＋警车 02:09 |
| 5 | BV14xgv6zEmD | 末日天堂 Paradise of Doom（接力） | 铵盐猫猫 | 31:09 | 8/10 | **顶部 `0/2` 计数 HUD 07:57**；`Tank 杀了 玄猫恋晓月` 03:18；海滩＋Tiki 圆霓虹酒吧 02:39；desc 物资极度过量＋Tank 泳裤模型 |
| 6 | BV18E41197Rz | 跨越 Crossing Over（小黑另一场） | 玄猫恋晓月 | 14:55 | 8.5/10 | **墙绘小房子＋`→` 03:48**；整墙英文留言 04:07；建图代码 l4d_co_canal…bridge |
| 7 | BV18h411y7ep | 乡间小路2（小黑版） | 玄猫恋晓月 | 18:45 | 8.5/10 | **desc「第四关翻车后直接重生到终点安全屋」（第 4 证）**；红蓝警灯黑白警车 00:47；古典柱廊山花建筑 03:11 |
| 8 | BV1A4411g7Wn | 致命派遣（小黑写专） | 玄猫恋晓月 | 19:43 | 8/10 | **高架单轨白色列车 04:36**；鸟瞰停车场黄线 00:50；红白格地砖房 01:40 |
| 9 | BV1AJ411F7zn | 最后的心跳（早期单通） | 玄猫恋晓月 | 9:29 | 8.5/10 | **红白旧木门＋红框 `EXIT`＋门框黄黑斜纹 00:36/00:48/01:00**；`WRONG WAY`＋`DEAD END` 叠牌 02:13；`ATTENTION` 黄三角；`使用无线电…` 01:24；建图代码 l4d_lh_01–04 |
| 10 | BV1Ct411Z7tU | 魔鬼山（孤身一人，专家） | 玄猫恋晓月 | 48:07 | 8/10 | 现代玻璃门厅＋石板地＋白塑料椅＋暖壁灯 01:01；夜加油站暖黄棚灯 08:11；木栈桥＋雾林＋雪丘 10:14；夜停车坪蓝绿垃圾箱 06:08 |
| 11 | BV1DA411W7JN | 血之证明（马格南无伤） | 玄猫恋晓月 | 9:25 | 8/10 | 黄昏港区/吊机木栈板 00:00；夜停车场白厢式货车×2 00:48；白货车＋枯树黄昏 01:12 |
| 12 | BV1Ee411W7FQ | 死囚区 Death Row L4D2（马格南） | 玄猫恋晓月 | 8:56 | 8.5/10 | **白瓷砖浴室＋浴缸 00:34**；**红白条纹金属门＋`EXIT` 牌 01:31**；多行 NPC 字幕 01:08/01:19/02:39 |
| 13 | BV1Et411N7Md | 多特日常「为什么你们都会闪现？」 | 玄猫恋晓月 | 21:27 | 7.5/10 | **蓝座椅候车室/车内 05:01**；双侧蓝长椅窄走廊＋条形灯 05:55；白瓷砖楼梯间 04:33；毒气红圈提示 02:44（未逐字核） |
| 14 | BV1FT4y1F7Qv | Mall of the Dead（马格南） | 玄猫恋晓月 | 14:41 | 8.5/10 | **desc「第二关当面刷小僵尸…卡住翻车」**；`⚠ 惊扰了 Witch` 03:28；`DEAD END` 黄牌 01:33 |
| 15 | BV1GJ411v7PV | 重返毫不留情（小黑版） | 玄猫恋晓月 | 15:16 | 7.5/10 | **desc「小僵尸真的少，救援关都没见到几个」→ 刷怪过稀负例**；金属格栅通道＋铁丝围栏 00:19；红砖拱门＋红应急灯 03:14 |
| 16 | BV1Gt4y117gf | 海滨营救 shore rescue | 玄猫恋晓月 | 12:29 | 8.5/10 | **建图代码 l4d2_morgan_road／l4d2_apartments／l4d2_police_station／l4d2_river**；白天汽车旅馆木阳台＋棕榈 00:00；`…COUNTRY` 招牌 02:23；破墙洞望红车 02:07 |
| 17 | BV1H441117Dn | 最后的电伏（小黑无伤） | 玄猫恋晓月 | 14:36 | 8/10 | 绿色 `EXIT` 灯牌 01:14（疑）；`⚠ 它们来了…` 04:02/04:20 |
| 18 | BV1LE411t7UX | 公路杀手 Roadkill（拳头） | 玄猫恋晓月 | 9:04 | 8/10 | **建图代码 grmap1／gridmap2／gridmap3／grid4**；`← … propane to explode.` 01:55；夜高架＋黄出租＋奶油黄大巴 00:46/00:57；标题卡 `LOU SAFFIRE PRESENTS` 00:00 |
| 19 | BV1MQBKB4EAi | broken hand（断手，接力） | 小尛奶酥丶 | 24:25 | 8/10 | 马里奥风绿圆柱台＋水面＋纯色方块；跳台吃金币摔死 → 裁定：不做高风险跳跃收集 |
| 20 | BV1QD4y1o7a5 | 该死的火车（马格南） | 玄猫恋晓月 | 6:13 | 7.5/10 | 青蓝浓雾森林＋林间带灯车厢 00:07＋白色货车厢 01:43；黄黑斜纹木门框 00:15；挂画框木墙走廊 01:11 |
| 21 | BV1Qt411T7se | CS 地下研究室（小黑） | 玄猫恋晓月 | 13:52 | 8/10 | 黑白棋盘格地砖大机房 02:56/03:14/03:32/04:07；叠放轮胎＋蓝桶 01:10；desc「掉帧好严重」 |
| 22 | BV1SN411o7oC | 无缝逃离（马格南） | 玄猫恋晓月 | 14:35 | 8/10 | 白瓷砖＋金属格栅地＋荧光灯小间 02:28；`←`＋`⚠` 并排组合提示 03:24；大幅黑涂鸦墙 04:01；desc「挺有趣」 |
| 23 | BV1Tx411f7uB | 不寒而栗（小黑另一场） | 玄猫恋晓月 | 13:57 | 7.5/10 | 白墙木梁＋两排肉钩＋儿童画房子涂鸦 00:00；米黄砖厂房红字 `DA…` 01:46；绿气团 |
| 24 | BV1U4411D7Rp | 17 号高速公路（冲安全屋） | 玄猫恋晓月 | 25:10 | 8/10 | **`↑ Run to the safehouse! Go` 06:57**；采石场悬崖＋塔吊＋城市天际线 01:36；红砖厂区水塔；沙丘海滩 06:25 |
| 25 | BV1U4411W7AB | 死亡舞台2（小黑单通） | 玄猫恋晓月 | 12:13 | 8.5/10 | **`↑ Turn off the Alarm!` 03:22/03:38**；`⚠ 打开紧急逃生…` 00:31；`⚠ 它们来了…` |
| 26 | BV1UGJ36aEfA | 赛博朋克「霓虹幻巷」（联机） | 玄猫恋晓月 | 43:50 | 7.5/10 | 黑底洋红/青/蓝线框走廊 00:55/02:47；绿荧光房 00:00；`MART` 霓虹（疑） |
| 27 | BV1V4411A7rg | 死囚区 Death Row（小黑） | 玄猫恋晓月 | 10:08 | 8/10 | **白瓷砖浴室＋浴缸 00:25（与 BV1Ee411W7FQ 互证）**；教室布告栏 01:17；厨房橱柜 02:47 |
| 28 | BV1WSKE6VEvT | 太原泽野（四人坐牢 78 分钟） | 铵盐猫猫 | 78:31 | 8/10 | **地铁车厢内景（蓝白座椅＋白内壁＋小桌板）13:21**；站台灰方砖＋黄蓝涂装列车＋双面站名灯箱 15:02；**黄底黑字 `C1` 出口 21:42**；圆形地铁 LOGO 灯箱 18:22（ASR 未通读） |
| 29 | BV1bt411G7Fp | 死亡地带（写专单通） | 玄猫恋晓月 | 18:43 | 7.5/10 | 红光圆形隧道 01:11；瓦楞铁皮房＋血手印白门 02:23；`⚠ 它们来了…` 04:46 |
| 30 | BV1cV411Z7N2 | 最后的心跳（马格南） | 玄猫恋晓月 | 7:55 | 8.5/10 | **`WRONG WAY`＋`DEAD END` 叠牌 01:51（第 3 证）**；`使用无线电…` 01:10（第 2 证）；雪夜停车场蓝绿垃圾箱尸群 00:50；建图代码 l4d_lh_01–04 |
| 31 | BV1dh411o78J | 跨越 Crossing Over（小黑版） | 玄猫恋晓月 | 17:53 | 8.5/10 | **desc「这个图凭空刷怪」（第 3 证）**；建图代码 l4d_co_canal／church／school／granary／bridge；黄昏粉橙＋电线杆 |
| 32 | BV1eE411o7GF | 血之轨迹 Blood Tracks（小黑） | 玄猫恋晓月 | 16:37 | 8.5/10 | **铁轨＋枕木＋棕色货运车厢 05:18**；夕阳钢桁架桥剪影 00:21/03:32；集装箱堆场＋塔吊 01:45；建图代码 bloodtracks_01–04 |
| 33 | BV1fJ411G7gg | 死囚区 Death Row L4D2（拳头） | 玄猫恋晓月 | 9:31 | 8.5/10 | **`WRONG WAY`＋`DEAD END` 叠牌 01:12**；`ATTENTION` 黄三角 02:13；黄黑竖条墙裙 01:49；`⚠ 打开紧急逃生…` 02:13；破墙洞 00:48 |
| 34 | BV1fx411Z7jY | 去年夏天（小黑写专） | 玄猫恋晓月 | 15:12 | 7.5/10 | **标题卡 `Non Essential Entertainment presents` 00:00**；黄昏红砖楼阳台起火 00:38；屋顶俯瞰街道 01:36 |
| 35 | BV1gJ411k7m1 | 日常调皮小黑猫（联机） | 玄猫恋晓月 | 36:31 | 8/10 | **大面积紫黑 checker 缺失材质（第 2 证，16 帧中 7 帧）**；`EXIT` 铁条栅门 05:28；加载页残字 `…APOKALIPSA` 06:59 |
| 36 | BV1ho4y1Z724 | 死亡舞台2（马格南） | 玄猫恋晓月 | 10:09 | 8/10 | **`⚠ 打开紧急…门` 00:25；`↑ Turn off the Alarm!` 02:09（第 3 证）**；脚手架＋纸箱＋生化警示牌 00:12；desc「补给特别多」「最后一关 BUG 点位置没了，重新找了个新的」 |
| 37 | BV1jV411E7kS | 不寒而栗（小黑早期版） | 玄猫恋晓月 | 13:44 | 7.5/10 | 白墙木梁＋两排肉钩 00:00；砖墙黄色三角警告牌＋卷帘门 01:45；绿色大罐厂房 02:20；白砖＋蓝腰线 02:55 |
| 38 | BV1kLkJBAEbY | 下饭对抗解说 | 法岚西 | 45:55 | SKIP | 对抗模式（Versus）解说，非战役图 |
| 39 | BV1kJ411z78z | 黑猫联机（毫不留情：重置，普通） | 玄猫恋晓月 | 34:40 | 7/10 | **`你被 Witch 攻击了！下次不要再惊扰她…` 07:22**；与 R736 BV1pHFHzmEZ4 同图互证 |
| 40 | BV1nE411D79V | 只此一路 There is only one way | 玄猫恋晓月 | 10:42 | 8/10 | **`⚠ DON'T RUN - THE TURBINE WILL KILL YOU` 01:08**；`! An aerial extraction zone has appeared … far away from your current location` 00:13；建图代码 persecucion；涡轮即死区 |
| 41 | BV1nHxd6dEJn | 幽灵船 Death Aboard（小雪，接力） | 小雪_喵 | 21:11 | 8/10 | **`↑ 已进入安全区域` 06:18**；绿 `EXIT` 灯牌 06:18；涂鸦残字 `…ANDON` 04:30；蓝/红车甲板 04:03；红色巴士车厢 06:45 |
| 42 | BV1o4411h7Sz | 静寂时分（写实专家四人局） | 玄猫恋晓月 | 15:46 | 8/10 | **黄黑斜纹门框＋铁栅门 `EXIT` 红牌＋破墙洞 02:20**；巨大立体白 `↑` 箭头 03:21；墙字 `MIRROR CHAIRS…` 04:41；desc 撬棍手感差 |
| 43 | BV1ot411V7Tr | 公路杀手（小黑另一场） | 玄猫恋晓月 | 13:00 | 8.5/10 | **对话框 `All survivors are ready to rush to the evacuation!`＋`Hanna: … to escape.` 02:45**；`LOU SAFFIRE PRESENTS` 00:00；夜高架黄校车/出租车 01:06 |
| 44 | BV1ot411w7Ej | 死亡终点站（小黑无伤） | 玄猫恋晓月 | 12:25 | 8/10 | 夜港湾吊机＋驳船 00:00；**白板手绘地图 02:06**；俯拍石砖广场尸群 |
| 45 | BV1p7411r7Dh | 绝境求生（专家四人局） | 玄猫恋晓月 | 36:11 | 8/10 | **desc 救援关批评：物资少、刷怪点多、能守的地方很少还很小、Spitter 口水一吐就没法守**；大坝混凝土巨构 00:00；白色储罐群 10:00；白瓷砖房＋黄色液压升降台 01:32 |
| 46 | BV1rx411R7AZ | 个人觉得不错的 mod | 玄猫恋晓月 | 5:38 | SKIP | 纯 MOD 皮肤展示，与地图精修无关 |
| 47 | BV1s7411h7ci | 死亡舞台2（拳头） | 玄猫恋晓月 | 10:22 | 8/10 | **`Turn off the Alarm!` 三连（02:12 `↑`／02:25 `←`／02:38 `←`）**；锈红铁栅 `EXIT` 门 01:32；`⚠ 它们来了…` 01:06 |
| 48 | BV1u4411G72C | 跨越（小黑另一场） | 玄猫恋晓月 | 15:03 | 8.5/10 | **红色 `EXIT` 灯箱门两处 01:35/03:50**；白色手绘蜘蛛网 03:31；白底告示牌 `SAFETY…` 01:35 |
| 49 | BV1u4411T7WY | 2019（小黑早期战役模式） | 玄猫恋晓月 | 16:14 | 8/10 | 墙字 `The Vannah` 03:47（近似）；酒店天井白楼＋棕榈＋深蓝楼梯 00:00 |
| 50 | BV1u4411Y7jZ | Deathcraft II（我的世界）小黑版 | 玄猫恋晓月 | 30:10 | 7.5/10 | Minecraft 材质全套（黑底星空/木板圆石房/萤石雪地）；全黑洞穴段；裁定：美术不兼容（不采纳） |
| 51 | BV1w4411x7q5 | 公路杀手（小黑早期专家） | 玄猫恋晓月 | 13:22 | 8.5/10 | **`LOU SAFFIRE PRESENTS` 00:00**；夜高架封路出租车/货车/锥桶 00:17/00:34；desc「太黑」自述 |
| 52 | BV1wJ411Q7ZS | 血之证明（拳头） | 玄猫恋晓月 | 9:31 | 8/10 | **`→ Open the gate to get out` 01:00**；白色可交互剪影高亮 01:49；电视字幕 01:12；建图代码 cbm1_lake |
| 53 | BV1wbmVBZECA | 封锁 Lockdown（专家双通） | 想转生成二次元高中生 | 55:44 | 7.5/10 | `CAUTION …` 黄底牌＋整面黄黑斜纹 00:00；冷库肉钩 05:55；叉车＋橙烟 15:24；desc「物资感觉固定刷」（ASR 未通读） |
| 54 | BV1x4411n7T8 | 血之证明（小黑专家版） | 玄猫恋晓月 | 10:59 | 7.5/10 | 黄昏木栈道露台白桌椅＋路灯 00:14；**`⇄` 切换图标 01:10/01:24**；墙挂高尔夫球杆 00:42；desc 第一关出 Tank |
| 55 | BV1x7411v793 | Mall of Dead（拳头） | 玄猫恋晓月 | 11:26 | 7.5/10 | **地下车库白柱＋蓝墙裙＋停车线 00:43/01:12**；卸货口堆纸箱 00:00；室内木家具火灾 01:56；吉他近战 |
| 56 | BV1yJ411A77K | 不寒而栗 Cold Fear L4D2 | 玄猫恋晓月 | 13:12 | 8.5/10 | **建图代码 l4d_coldfear01_smallforest→02_factory→03_officebuilding→04_roffs→05_docks**；黄砖工厂＋红漆 `DA…` 01:57；封窗木屋 00:00 |
| 57 | BV1yt411n75o | 森林2（小黑无伤） | 玄猫恋晓月 | 13:05 | 8/10 | **铁道＋混凝土枕木 03:20；拱形隧道内壁 03:36**；夜山路＋篝火 00:16 |
| 58 | BV1zv4f6qEzY | 蓝色天堂加长版（多人欢乐） | 朝暮梦见白 | 70:50 | 7.5/10 | **整屏 SMPTE 彩条「搞笑机关」07:32（裁定不采纳）**；蓝灰几何空间；desc「机关非常搞笑」 |

> 说明：58 条 = 56 notes ＋ 2 SKIP（#38 BV1kLkJBAEbY、#46 BV1rx411R7AZ）。同图互证件：血之证明（BV114411X7AM／BV1DA411W7JN／BV1wJ411Q7ZS／BV1x4411n7T8，另 R737 外 1 条）、死囚区（BV1Ee411W7FQ／BV1V4411A7rg／BV1fJ411G7gg）、死亡舞台2（BV1U4411W7AB／BV1ho4y1Z724／BV1s7411h7ci）、最后的心跳（BV1AJ411F7zn／BV1cV411Z7N2）、不寒而栗（BV1Tx411f7uB／BV1jV411E7kS／BV1yJ411A77K）、公路杀手（BV1LE411t7UX／BV1ot411V7Tr／BV1w4411x7q5）、跨越（BV18E41197Rz／BV1dh411o78J／BV1u4411G72C）、魔鬼山（BV1Ct411Z7tU，另 R736 2 条）、乡间小路2（BV18h411y7ep，另 R736 1 条）、维修站（BV14x411d7Vg，另 R736 2 条）、幽灵船（BV1nHxd6dEJn，另 R733 1 条）。

## 二、跨视频综合（本轮 58 条，主代理裁定）

1. **HUD 原文本轮新增（硬证，全部 montage_00 目检）**：
   - 交互/目标：`← use the Keycard to open the 2 cells containing the Green Passports`（BV138yUBAEYZ 08:21）、`Collect 4 Masks (next to the clowns)`＋4 面具计数图标（同 11:42/12:32）、`→ Open the gate to get out`（BV1wJ411Q7ZS 01:00）、`← … propane to explode.`（BV1LE411t7UX 01:55）、`↑ Run to the safehouse! Go`（BV1U4411D7Rp 06:57）、`↑ 已进入安全区域`（BV1nHxd6dEJn 06:18）、`使用无线电…`（BV1AJ411F7zn 01:24、BV1cV411Z7N2 01:10）；
   - 警报类：**`Turn off the Alarm!` 本轮 6 次（BV1U4411W7AB 03:22/03:38；BV1ho4y1Z724 02:09；BV1s7411h7ci 02:12 `↑`/02:25 `←`/02:38 `←`）＋ R736 2 次 = 全库 8 次**；`⚠ 打开紧急逃生…门`（BV1ho4y1Z724 00:25、BV1fJ411G7gg 02:13、BV1U4411W7AB 00:31，尾字未逐字核）；
   - 警告条：`⚠ DON'T RUN - THE TURBINE WILL KILL YOU`（BV1nE411D79V 01:08）、`! An aerial extraction zone has appeared … far away from your current location`（同 00:13，中段模糊）、`⚠ 惊扰了 Witch`（BV1FT4y1F7Qv 03:28）、`你被 Witch 攻击了！下次不要再惊扰她…`（BV1kJ411z78z 07:22）、`⚠ 它们来了…`（≥12 条）、`←`＋`⚠` 并排组合（BV1SN411o7oC 03:24）、`⇄` 切换图标（BV1x4411n7T8 01:10/01:24）、TV 字幕/`Hanna:` 对话框（BV1ot411V7Tr 02:45、BV1wJ411Q7ZS 01:12）。
   **裁定**：metro 的 `say`/提示体系最终定型为六型——目标句（`↑/←/→ …`）、警报句（`Turn off the Alarm!`，箭头随方向）、计数句（`n/m` 或 `Collect N …`）、警告条（`⚠ …`）、进入安全区句（`↑ 已进入安全区域`）、终局句（`All survivors are ready to rush to the evacuation!`／`↑ Run to the safehouse!`）。多段警报各触发一次、共用一句。

2. **EXIT / 标识库再证（本轮约 12 处）**：红框 `EXIT` 牌＋红白旧木门＋黄黑斜纹门框（BV1AJ411F7zn 00:36/00:48/01:00）；红白条纹金属门＋`EXIT`（BV1Ee411W7FQ 01:31）；红 `EXIT` 灯箱门×2（BV1u4411G72C 01:35/03:50）；锈红铁栅门嵌白 `EXIT` 字（BV1s7411h7ci 01:32）；`EXIT` 铁条栅门（BV1gJ411k7m1 05:28）；白墙黄黑斜纹门框＋铁栅门 `EXIT` 红牌（BV1o4411h7Sz 02:20）；绿 `EXIT` 灯牌×2（BV1H441117Dn 01:14 疑、BV1nHxd6dEJn 06:18）；`WRONG WAY`＋`DEAD END` 叠牌（BV1AJ411F7zn 02:13、BV1cV411Z7N2 01:51、BV1fJ411G7gg 01:12、BV1FT4y1F7Qv 01:33）；`ATTENTION` 黄三角（BV1fJ411G7gg 02:13）；`CAUTION` 黄底牌＋整面黄黑斜纹（BV1wbmVBZECA 00:00）；黄黑竖条墙裙（BV1fJ411G7gg 01:49）；黄黑斜纹木门框（BV1QD4y1o7a5 00:15）。**裁定**：metro 出口＝「红底白字 EXIT＋铁栅门」为主、绿 EXIT 灯牌为灯具补充；警示语言＝黄黑斜纹（门框/墙裙）＋`WRONG WAY/DEAD END/ATTENTION/CAUTION` 四牌；`DEAD END` 已全库 ≥6 证。

3. **地铁/铁轨母题本轮进账（最强一轮）**：**地铁车厢内景**（蓝白座椅＋白内壁＋小桌板；BV1WSKE6VEvT 13:21）、**站台＋黄蓝涂装列车＋双面站名灯箱＋圆形 LOGO 灯箱**（同 15:02）、**黄底黑字 `C1` 出口编号＋格栅吊顶长走廊**（同 21:42/20:02）、蓝座椅候车室/双侧蓝长椅走廊（BV1Et411N7Md 05:01/05:55）、高架单轨白色列车（BV1A4411g7Wn 04:36）、铁轨＋枕木＋拱形隧道（BV1yt411n75o 03:20/03:36）、铁轨＋棕色货运车厢（BV1eE411o7GF 05:18）、林间带灯车厢（BV1QD4y1o7a5 00:07）、铁路海边城际列车（BV138yUBAEYZ 00:50）、白瓷砖＋金属格栅地（BV1SN411o7oC 02:28）。**裁定**：metro 站台＝灰方砖地＋双面站名灯箱＋圆形 LOGO；出口编号用「黄底黑字 `C1`」；车厢内景按 BV1WSKE6VEvT 13:21 复刻（蓝白座椅＋白内壁）。

4. **刷怪/难度负面本轮加固**：desc 直证「当面刷小僵尸」（BV1FT4y1F7Qv 第二关）、「凭空刷怪」（BV1dh411o78J）→ 凭空/贴脸已 ≥4 证；反向负例「刷怪过稀、救援关没几只」（BV1GJ411v7PV）→ 过稀亦失真；性能「掉帧好严重」（BV1Qt411T7se）；「特别简单/补给特别多」（BV1ho4y1Z724、BV14xgv6zEmD、BV1Gt4y117gf）；「太黑」（BV1w4411x7q5）；「撬棍手感差」（BV1o4411h7Sz）。**裁定**：metro 刷怪验收维持 R736 阈值；新增两条反向项——「单关小僵尸总量下限」（防过稀）与「近战武器手感实测评」入 metro 验收清单。

5. **checkpoint / bug / 逃课**：第四关翻车重生终点安全屋（BV18h411y7ep，第 4 证）；「最后一关游戏崩了」（BV127411p7wR 联机崩溃）；大面积紫黑 checker 缺失材质（BV1gJ411k7m1，第 2 证）；「被地板拿了一血」（BV114411X7AM）；「最后一关 BUG 点位置没了，重新找了个新的」（BV1ho4y1Z724）、「近路与 bug 点是和千鸽一起探索的」（BV14x411d7Vg）→ 作者堵点/玩家寻新点第 4–5 证；「搞笑机关」整屏彩条（BV1zv4f6qEzY）与马里奥吃金币跳台（BV1MQBKB4EAi）→ **裁定：不采纳整蛊/高风险跳跃收集**。**裁定**：metro 验收维持「checkpoint 逐关手测 P0」「全图缺材质扫描」「禁可站面悬空」。

6. **色彩/场景配方**：夜高架＋黄出租＋奶油黄大巴＋雾蓝（BV1LE411t7UX、BV1w4411x7q5、BV1ot411V7Tr 三场互证）；黄昏粉橙＋电线杆（BV1dh411o78J、BV1fx411Z7jY、BV18E41197Rz）；粉紫暮色街道＋搁浅渔船（BV114411X7AM）；青蓝浓雾森林（BV1QD4y1o7a5）；夕阳钢桁架桥＋集装箱码头（BV1eE411o7GF）；夜港湾吊机＋驳船（BV1ot411w7Ej）；白瓷砖浴室＋浴缸（BV1V4411A7rg、BV1Ee411W7FQ）；地下车库白柱＋蓝墙裙（BV1x7411v793）；白天海滨汽车旅馆＋棕榈（BV1Gt4y117gf）；现代玻璃门厅＋石板地＋白塑料椅（BV1Ct411Z7tU 01:01）；夜加油站暖黄棚灯（同 08:11）；大坝巨构＋白色储罐群（BV1p7411r7Dh）；红光圆形隧道（BV1bt411G7Fp）；黄砖工厂＋红漆残字（BV1yJ411A77K、BV1Tx411f7uB）；儿童画/手绘房子涂鸦（BV18E41197Rz 03:48、BV1Tx411f7uB 00:00、BV1nE411D79V）。**裁定**：metro 地面段用「冷蓝灰＋黄暖应急灯＋红白 EXIT」；city 外缘工业背景用大坝/储罐巨构；城市高架段直接采用三场互证的夜高架色板。

7. **命名 / 建图代码**：`l4d2_morgan_road→l4d2_apartments→l4d2_police_station→l4d2_river`（BV1Gt4y117gf）；`l4d_coldfear01_smallforest→02_factory→03_officebuilding→04_roffs→05_docks`（BV1yJ411A77K，`roffs` 照抄 desc）；`grmap1／gridmap2／gridmap3／grid4`（BV1LE411t7UX，命名不规范反例）；`persecucion`（BV1nE411D79V）、`cbm1_lake`（BV1wJ411Q7ZS）、`bloodtracks_01–04`（BV1eE411o7GF）、`l4d_lh_01–04`（BV1AJ411F7zn、BV1cV411Z7N2）、`l4d_co_canal…bridge`（BV18E41197Rz、BV1dh411o78J）；标题卡 `Non Essential Entertainment presents`（BV1fx411Z7jY）、`LOU SAFFIRE PRESENTS`（BV1LE411t7UX、BV1ot411V7Tr、BV1w4411x7q5）；环境文字 `The Vannah`（BV1u4411T7WY 03:47 近似）、`…COUNTRY`（BV1Gt4y117gf 02:23）、`MIRROR CHAIRS`（BV1o4411h7Sz 04:41）、`…ANDON`（BV1nHxd6dEJn 04:30）、`…APOKALIPSA`（BV1gJ411k7m1 06:59）、`DA…`（BV1yJ411A77K、BV1Tx411f7uB）、`MART` 霓虹（BV1UGJ36aEfA，疑）。**裁定**：metro 命名沿用 `l4d2_<关名>` 式语义命名，禁 `grmap1/grid4` 式编号。

8. **物资设计**：极端过量——「救援关走两步就有物资」（BV14xgv6zEmD）；过量→「特别简单」（BV1ho4y1Z724、BV1Gt4y117gf「超级简单的一张风景图」）；「物资感觉固定刷」（BV1wbmVBZECA）；少量——「物资少」（BV1p7411r7Dh）。**裁定**：维持 R735「固定骨架＋受控随机」；metro 终局物资按预算封顶（R734 学习线口径），救援关不得「走两步一箱」。

9. **救援关设计反面教材（BV1p7411r7Dh desc，本轮最有价值平衡批评）**：物资少＋刷怪点多＋能守的地方很少还很小＋Spitter 口水一吐就没法守→被迫回安全屋守。**裁定**：metro 终局守点四条硬约束——①守点可绕圈半径足够；②物资按战斗时长配给；③防 Spitter 抛物（掩体/顶棚/高低差）；④刷怪点不贴守点。列 R733 判据 K 备选项。

10. **警报机关专题（全库 8 次 `Turn off the Alarm!`）**：形态＝`↑`/`←` 箭头＋同一句、多段触发各一次（BV1s7411h7ci 02:12/02:25/02:38 三连）；配套「打开紧急逃生门」提示（BV1ho4y1Z724、BV1fJ411G7gg）。**裁定**：metro 站内警报机关＝`func_button`→`logic_relay`→关闭警铃实体＋`say` 提示，完成即止刷；进站段每 1 处，全图 ≤3 处（防疲劳）。

11. **不寒而栗（Cold Fear L4D2）三场互证**：肉钩白房（BV1jV411E7kS、BV1Tx411f7uB 00:00）、黄砖厂房＋红漆 `DA…`（BV1yJ411A77K 01:57、BV1Tx411f7uB 01:46）、绿罐厂房（BV1jV411E7kS 02:20、BV1yJ411A77K 03:05）、封窗木屋（BV1yJ411A77K 00:00）。**裁定**：肉钩/冷库母题已 4 证（含 BV1wbmVBZECA 05:55），metro 站内后勤冷库可做一处；红漆喷字用「残缺化」处理。

12. **血之证明四场互证**：黄昏渔港吊机木栈桥（BV114411X7AM 00:13、BV1DA411W7JN 00:00、BV1wJ411Q7ZS 00:12）、黄昏木栈道露台白桌椅（BV1x4411n7T8 00:14）、首关 Tank（BV1x4411n7T8 desc）、高尔夫球杆挂墙（同 00:42）。**裁定**：metro 不学「首关早出 Tank」；滨水木栈道＋白桌椅作 city 水岸段组件。

13. **死亡舞台2 三场互证**：`Turn off the Alarm!`（BV1U4411W7AB 03:22/03:38、BV1ho4y1Z724 02:09、BV1s7411h7ci 02:12–02:38）、夜巷绿色皮卡（BV1ho4y1Z724 00:00、BV1s7411h7ci 00:00）、脚手架＋纸箱＋生化警示牌（BV1ho4y1Z724 00:12）。**裁定**：警报机关样板关＝死亡舞台2，metro 警报段照此布线。

14. **最后的心跳两场互证**：`WRONG WAY`＋`DEAD END` 叠牌（BV1AJ411F7zn 02:13、BV1cV411Z7N2 01:51）、`使用无线电…`（01:24／01:10）、建图代码 `l4d_lh_01–04`。**裁定**：叠牌固定「上橙红 WRONG WAY／下黄底黑字 DEAD END」，metro 死胡同/错误岔口直接用此叠牌。

15. **死囚区三场互证**：白瓷砖浴室＋浴缸（BV1V4411A7rg 00:25、BV1Ee411W7FQ 00:34）；`EXIT`（红白条纹门 01:31／红框木门 01:00／铁门叠牌 01:12）；`ATTENTION` 黄三角＋黄黑竖条墙裙（BV1fJ411G7gg）。**裁定**：metro 员工洗手间用白瓷砖＋浴缸（已第 2 证）；黄黑竖条墙裙作为机房走廊备选。

16. **跨越 / 公路杀手 / 维修站 / 乡间小路（同图互证与传承）**：跨越——手绘房子 `→`（BV18E41197Rz 03:48）、留言墙（04:07）、红 EXIT 灯箱门×2（BV1u4411G72C）、蜘蛛网涂鸦（03:31）、desc 凭空刷怪（BV1dh411o78J）；公路杀手——三场同一 `LOU SAFFIRE PRESENTS` 标题卡＋夜高架；维修站——Remix 版沿用绿花地毯＋米黄壁纸（BV14x411d7Vg）并自述 bug 点；乡间小路2——desc 重生 bug（BV18h411y7ep）。**裁定**：手绘箭头/留言墙/蜘蛛网涂鸦入 metro 废弃段墙面贴花池；同图多场内容冲突时以带硬证（HUD/desc）者为准。

17. **白瓷砖母题汇总（本轮 5 处）**：浴室＋浴缸×2（BV1V4411A7rg、BV1Ee411W7FQ）、白瓷砖楼梯间（BV1Et411N7Md 04:33）、白瓷砖＋金属格栅小间（BV1SN411o7oC 02:28）、白瓷砖房＋黄色液压升降台（BV1p7411r7Dh 01:32）。**裁定**：metro 白瓷砖用于「洗手间/楼梯间/后勤间」三类功能房，不做大面积主厅。

18. **室内/工业母题**：冷库肉钩（BV1wbmVBZECA、BV1jV411E7kS、BV1Tx411f7uB、BV1yJ411A77K）；瓦楞铁皮墙（BV1bt411G7Fp）；金光大罐/绿色大圆柱罐（BV1yJ411A77K、BV1jV411E7kS）；卸货口堆纸箱＋托盘（BV1x7411v793）；地下车库白柱蓝墙裙＋停车线（同）；格栅吊顶长走廊（BV1WSKE6VEvT）；黄黑警戒条（BV1wbmVBZECA）。**裁定**：metro 车辆段/后勤区采用「白柱＋蓝墙裙＋停车线」车库色板。

19. **R733 判据 K1–K20 对应**：K7 目标句（本轮 +10 句新原文，含 `Run to the safehouse! Go`、`已进入安全区域`、`Collect 4 Masks`）；K8 `say` 通道（六型定型，见 §二-1）；K10 机关高亮（白剪影高亮 BV1wJ411Q7ZS 01:49）；K11 防逃课（不采纳彩条整蛊/吃金币跳台）；K15 刷点（+反向「过稀」项）；K16 反挫败（警报三连、首关 Tank 不采纳）；K18 终局可读（对话框 `All survivors are ready to rush to the evacuation!`）；K19 换关状态重置（重生 bug 第 4 证）。阈值仍待主代理裁定与实测标定（沿用 R733 标注）。

20. **本轮学习线（已收口并归档）**：新派只读学习线 **o_000scga9BM7《R737 机关刷怪学习线》**（主题《L4D2 第三方图机关设计与特感/刷怪平衡规范》，仅写 `D:\L4D2_Work\_r737_study\`，不启动游戏/不编译/不碰 repo 与 autopilot）；收尾前 100% 完成（22:31），**已归档**：`repo\reports\r737_study_metro_mechanisms_spawn.md`（31,336 B）＋`repo\reports\r737_study_sources.json`（63,729 B，75 条来源：本机一手 11／官方 37／社区 27）。**要点（供下轮 metro 精修落地引用）**：① 官方机关＝「实体 I/O 为主＋VScript 补时序」；导演硬节流已在本机 `l4d2_src` 核实（`StartPanicEvent` **3.0s 重启节流**、普通 `PanicEvent` **90s 冷却**、coop 特感重生 45s、`z_common_limit 30`、`z_mega_mob_size 50`、源码无 `InfiniteHorde` 键）。② **metro 三项硬缺口（FAIL 4 项，三关一致）**：`weapon_item_spawn=0`、`weapon_spawn=0`、`weapon_melee_spawn=0`、`upgrade_spawn=0`（官方分别 32/32、32/32、32/32、26/32）→ 无随机补给池、全是固定点武器，正对用户 2026-12-27 批评「其他地图武器/物资分布布置也没到位」。③ 次硬缺口（WARN 7 项）：无 `logic_timer`/`logic_case`、`logic_relay` 仅 2–4（官方中位 8.5）、无 `func_breakable`（官方 29/32）、无 `info_game_event_proxy`（官方 32/32）、无屏幕提示实体、每图 72 个 `info_zombie_spawn`（官方 10/32 图用、最大 58）、实体总数 493–525（官方 p25=733、中位 1055）。④ nav 未用 `BATTLEFIELD/BATLESTATION` 属性区（官方 7 处 BATTLEFIELD）。⑤ 已写 **23 条自动体检 C01–C23**（`_r737_study\tools\check_metro_criteria.mjs`，可对任意新 BSP 复跑），当前 8 PASS／7 WARN／4 FAIL／1 INFO。**主代理裁定**：以上数字为学习线一手扫描结论，纳入 metro 精修待办第一优先（等视频队列完成后再落工程），本轮只归档、不改工程。

## 三、收尾与交接

- 收尾统计（22:29–22:30）：`build_watch_queue.py` → `queue 685 skip 11 ... noted 644`；`progress_live.py` → `PROGRESS 644/685 (94.0%) alive=2`；`r730_status.py` → `noted/skip 304 ready_unwritten 2 pending 29`。
- 备份：`D:\L4D2_Work\_r703_watch\watch_queue_before_r737.json`（已在 rebuild 前拷贝）。
- **学习线 o_000scga9BM7（已 100% 收口并归档）**：22:1x 派出，22:31 完成（`peek_task_progress` → `finished; 100.00% done`）。全部 52 个文件在 `D:\L4D2_Work\_r737_study\`，总报告与来源库已归档：**`repo\reports\r737_study_metro_mechanisms_spawn.md`（31,336 B）**＋**`repo\reports\r737_study_sources.json`（63,729 B，75 条来源）**；其余保留在 `_r737_study\`（`sub_entity\notes.md`＋`sources.json` 30 条、`sub_balance\notes.md`＋`sources.json`、`data\mechanism_summary.json`、`data\metro_criteria_result.json`、`data\metro_scan\metro_c1..c3.json`、`data\official_scan\c6m1..c13m4*.json`、`tools\` 6 个 mjs 脚本）。归档两文件隐私扫描命中 = 0。**下轮首个动作**：无需再等该学习线；若要把 23 条判据阈值/修复项落到 metro 工程，按口径「先把视频看完」仍暂缓，只记入待办（见 §二-20 主代理裁定）。
- 交接：worker `alive=2/3`（w0 BV1zJ411j7G7、w1 BV164411o7NE；w2 已停）；收尾 ready 2 条：**BV1X4411578D、BV1w64y1Y7kD**（下轮先跑 `r730_status.py` 取实时 ready），pending 29 条待 worker 产出；重 ASR 条目用 `_r733_dig.py <BV> <行数>`；desc 全文读 `deep\<BV>\meta.json` 的 `desc`。
- 本轮未触碰：city R601 收口、R723、跨视频裁定落地（工程项继续暂缓，按「先把视频看完」口径）；未 push。

## 四、提交与门禁记录

- 主提交：**`35d57c7`**（`reports/r706_video_watch_notes_p4p.md`，154 insertions；`git add` 指定文件、**未 push**，未 `git add -A`）
- 补记提交：见 STATE.md / QUEUE.md 的 R737 条目（`reports/r706_video_watch_notes_p4p.md` 学习线归档回填＋`reports/r737_study_metro_mechanisms_spawn.md`＋`reports/r737_study_sources.json`）
- 门禁：`-Action end -Token 591f3f574e37 -Outcome "..."`（结果见 STATE.md / QUEUE.md）
- STATE.md / QUEUE.md / VIDEO_WATCH_PROGRESS.md：已更新
