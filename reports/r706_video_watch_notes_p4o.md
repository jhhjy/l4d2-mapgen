# R706 P4 视频精看队列 · p4o（R736 轮）——新增 70 条 notes ＋ 2 条 SKIP（全队列 85.8%）

- 轮次：R736（2027-01-01 21:30 定时触发，TaskID 14541620916738）。起手环境落云主机 → `manage_environment switch` 切回本机 Windows `client:582478:3446342790182602`（LAPTOP-U7V51QTV）→ 确认 `D:\L4D2_Work\autopilot\TICK.md` 存在 → `guard begin` → `ACQUIRED token=7a1d71bdb32f owner tick-2027-01-01T21:30:01`；21:31–21:47 多次 `-Action heartbeat` → 全部 `HEARTBEAT_OK`
- 门禁：token `7a1d71bdb32f`（收尾 `-Action end` 见文末）
- 用户口径（沿用）：**「先把视频看完，其他内容延后」**——city R601 收口、R723、跨视频裁定落地等工程项全部暂缓
- 方式（沿用 R734/R735）：B 站 360P 下载 → 48 帧抽帧 3 张 4×4 蒙太奇目检 → faster-whisper small ASR → 手写 `deep\<BV>\notes.md`／`SKIP.md`。复用 `r730_status.py`、`_r734_list.py`、`_r733_dig.py`（仅 BV1HaLwzPEov 抽看 45 行）、`build_watch_queue.py`、`progress_live.py`
- 并行：3 个 `batch_worker.py`（PIDs 848/7156/7632，`alive=3`）仍在跑 `p4_list_r730.txt`；本轮期间 worker 新产出 27 条 ready
- 方法说明：本轮 70 条 notes 中 65 条为低口播（ASR 0–14 行，以 desc 全文＋`montage_00.jpg` 目检成篇，notes 均注明「`montage_01/02` 未目检」）；5 条为重 ASR 条目（BV13o726aE8w 38 行、BV1XYdxYrE4A 33 行——只有 montage 可见的警句入原文库，ASR 未通读并已在 notes 标注；BV1HaLwzPEov 475 行抽读 45 行；BV1wDZcBnEC7 978 行、BV1RwPhe2EhF 1143 行未读，分别降信度至 7.5 与 6.5）；2 条 SKIP（BV12Q43zhEut 纯人物 MOD 展示、BV1gf4K63E2j 对抗模式解说）

## 统计（验证来源：`r730_status.py`、`build_watch_queue.py`、`progress_live.py`、`watch_queue.json`、`guard.ps1`）

| 指标 | R735 收尾 | R736 收尾 | 变化 |
|---|---:|---:|---:|
| 全队列 noted | 518 / 685（75.6%） | **588 / 685（85.8%）** | +70 |
| P4 noted | 335 / 502 | **405 / 502** | +70 |
| 本轮新增 notes | 41 | **70** | +29 |
| 本轮 SKIP | 0 | **2** | +2 |
| 待办 todo | 约 156 | **约 86**（685 − 588 − 11 skip） | −72 |

- 验证来源（收尾时）：
  - `build_watch_queue.py` → `queue 685 skip 11 {'P0': 10, 'P1': 22, 'P2': 98, 'P3': 53, 'P4': 502} noted 588`
  - `progress_live.py` → `PROGRESS 588/685 (85.8%) alive=3 -> D:\L4D2_Work\autopilot\VIDEO_WATCH_PROGRESS.md`
  - `r730_status.py` → `total 335 noted/skip 246 ready_unwritten 12 [...]` / `pending 77 [...]`
  - 备份：`watch_queue_before_r736.json`（收尾前拷贝）
  - 对账：518 + 70 = 588 ✓；P4 335 + 70 = 405 ✓；`noted/skip` 174 → 246（+72 = 70 notes + 2 SKIP）✓；`total 335 = 246 + 12 + 77` ✓；ready_unwritten：起点 57 + 本轮新产出 27 − 本轮写完 72 = 12 ✓
  - 本轮新写文件数校验：glob `deep\*\notes.md|SKIP.md` 近 20 分钟修改数 = **72**（70 notes + 2 SKIP），逐个核对均存在

## 一、本轮新增 notes（72 条：70 notes ＋ 2 SKIP，按 BV 字典序）

| # | BV | 标题（简） | UP | 时长 | notes 信度 | 核心看点 |
|---|---|---|---|---|---|---:|---|
| 1 | BV11TsbzqE1h | 至死方休2 DieTrying 2 | 玄猫恋晓月 | 20:53 | 8.5/10 | desc「大部分处于黑暗地带，易被小僵尸和特感偷袭」；红消防立管白楼梯间；满地碎纸；`⚠ 它们来了…` 00:53 |
| 2 | BV12Q43zhEut | 十代橘八人包 | 灯火橘Channel | 2:09 | SKIP | 纯人物模型 MOD 展示，与地图精修无关 |
| 3 | BV13N4y1T7ji | 被遗忘的迷雾 | 玄猫恋晓月 | 8:53 | 8.5/10 | 正面例「特感刷怪地点不阴间」；`⚠ …惊扰了 Witch` 02:49；绿墙＋红白斜格地砖；`DEAD END` 黄牌 02:15；紫红立面疑材质缺失 |
| 4 | BV13o726aE8w | 巴塞罗那 Warcelona（接力） | 小雪_喵 | 13:00 | 8/10 | HUD 中文提示条 `! 小心！Boomer 胆汁会引来尸群…` 02:45；蓝瓷砖浴室；黄底人像海报×2；`…POLICE` 车身字 04:08 |
| 5 | BV13q4y1T7Kp | 太平间（玄猫场） | 玄猫恋晓月 | 12:27 | 8/10 | 与 BV1JG4y1F7UH 同图互证：米黄石柱大厅＋黑白棋盘格；`HOTEL` 红霓虹竖牌 02:38；`⚠ 它们来了…` 01:03 |
| 6 | BV15G411q7so | 再见了南宁 5.4 | 玄猫恋晓月 | 17:57 | 9/10 | **双语 HUD `使用任意武器打破路障。`／`Use any weapon to break the roadblock!` 01:31**；最后一关停刷尸潮/特感＋图外小僵尸无仇恨→救援卡关；smoker 怪位；`⚠ 它们来了…` 02:40/05:20；蓝线框＋进度条 02:17 |
| 7 | BV16A4y197c5 | 死囚区 | 玄猫恋晓月 | 9:19 | 8/10 | desc「好几次贴脸刷小僵尸」；办公室隔断＋日光灯；车库卷帘门＋橙车 01:35；`CAUTION` 黄字 01:11 |
| 8 | BV16s411V7QM | Deathcraft II 我的世界 | 玄猫恋晓月 | 53:37 | 7/10 | Minecraft 像素方块风：黑底白点星空、火把地牢、熔岩；美术与 metro 不兼容（裁定不采纳） |
| 9 | BV17HvPz7ERY | 超速感染 Infection Overdrive（接力） | 玄猫恋晓月 | 17:32 | 8/10 | 顶部 `⚠ ` 长句尸潮警告两处（00:22/00:44，大意「将会遭受另一波尸潮…做好准备」未逐字核）；红蓝白木屋；黄昏河堤水闸；夜紫霓虹 |
| 10 | BV17J411i7NE | 魔鬼山 Devil Mountain | 玄猫恋晓月 | 17:15 | 8/10 | 建图代码 dm1_suburbs/dm2_blastzone/dm3_canyon/dm4_caves/dm5_summit；冷蓝夜山＋黄校车；雾山溪；木屋钉板封窗 |
| 11 | BV18rHgzDEgW | 利马感染 Lima Infection（玄猫场） | 玄猫恋晓月 | 24:23 | 8.5/10 | 持枪土匪敌人；演唱会固定 Tank＋自然刷 Tank→卷帘门等待期三重叠加；第三关除开头小餐厅全图无物资；蓝白列车 04:08；黑白格地砖＋拱门＋火 |
| 12 | BV19p4y1s73a | CS地下研究所 | 玄猫恋晓月 | 12:24 | 8/10 | desc「特别简单，路程短补给足」；白瓷砖实验室＋金属格栅地板门；混凝土拱顶走廊＋罐；暗红灯光走廊 |
| 13 | BV1C44y1y7Xo | 广东职业技术学院 | 玄猫恋晓月 | 7:50 | 7.5/10 | **铁栅栏门＋红底白字 `EXIT` 牌两处（00:49/01:39）**；白墙蓝腰线走廊；黄昏黑楼火焰；血手印玻璃窗 |
| 14 | BV1D441177LV | 静寂时分 | 玄猫恋晓月 | 13:40 | 8/10 | **`DEAD END` 黄牌＋蓝线框高亮门＋`[E]` 白条 04:04**；`⚠ 它们来了…` 02:02；白瓷砖＋不锈钢台面；夜厂区水塔剪影 |
| 15 | BV1D4411c7FF | 坦克竞技场 Tank Arena | 玄猫恋晓月 | 11:28 | 8/10 | 整图灰色方块灰盒（greybox）＋海面＋黄昏：灰盒先行工作法实证；Tank 单挑灰台 |
| 16 | BV1DY4y1a7sm | 海滨营救 | 玄猫恋晓月 | 15:18 | 7.5/10 | 墙面橙色涂鸦箭头 `→` 导航 04:13；`⚠ 惊扰了 Witch` 三处（02:16/03:34/04:13）；`GAME COUNTRY` 红字招牌（疑） |
| 17 | BV1E54y1y7gb | 维修站（玄猫场） | 玄猫恋晓月 | 13:27 | 8.5/10 | **desc「救援关屋顶是纸糊的，能隔屋顶打死下面特感」**；`💡 Push the machine out of the way.` 完整句 01:42；绿花地毯＋米黄壁纸 |
| 18 | BV1FJ411o7T3 | 巴塞罗那 Warcelona（玄猫场） | 玄猫恋晓月 | 13:01 | 8.5/10 | 建图代码 srocchurch/plaza_espana/maria_cristina/mnac（真实地名）；蓝白马赛克瓷砖大厅＋蓝顶灯；水泥柱大厅 |
| 19 | BV1GE411d7b1 | 无缝逃离 Deadbeat Escape | 玄猫恋晓月 | 16:18 | 7.5/10 | 建图代码 deadbeat01_forest→04_park；夜蓝林/电塔绿箱/广告灯箱；车库消防斧；美式住宅黑铁围栏 |
| 20 | BV1H8k5B7Eou | 利马感染 Lima Infection（小雪场） | 小雪_喵 | 24:33 | 8.5/10 | 蓝白涂装巴士 04:41＋红白巴士 06:47；黑白格地砖＋拱门＋火；橙色全屏烟雾 03:07；desc「质量很高，暂无 BUG」 |
| 21 | BV1HXf9YVEPf | 英尼斯路事件 v3.0（接力） | 玄猫恋晓月 | 16:38 | 8/10 | 「路程长＋固定位置刷尸潮」；紫粉霓虹珠宝店 `…ellery` 03:53；夜黄楼＋白车 |
| 22 | BV1HaLwzPEov | 进来挨打（坑图） | 玄猫恋晓月 | 20:44 | 8/10 | 坑图负面清单：牛＝传送异世界大门、Tank 石头随机变车；原「灌油地狱」改名；ASR 抽 45/475 行（全玩笑） |
| 23 | BV1JG4y1F7UH | 太平间 The Mortuary | 玄猫恋晓月 | 11:23 | 8.5/10 | **desc「凭空刷怪：回头即在前方刷出，有时直接刷在玩家身上卡住」**；黑白格地砖拱门长廊＋相框墙；`WE SHOULD MAKE THE ENTIRE SITE A …` 墙字 02:25 |
| 24 | BV1JK4y1J7iQ | 死亡终点站 | 玄猫恋晓月 | 12:57 | 7/10 | 冷蓝夜枯树＋高架水塔剪影 01:55；厂区卷帘门＋货架杂货铺；蓝绿涂鸦墙 |
| 25 | BV1KT4y1M7Y8 | 公路杀手 Roadkill | 玄猫恋晓月 | 9:50 | 7.5/10 | **开场标题卡 `LOU SAFFIRE PRESENTS`／`ROADKILL` 00:00**＋绿色路牌 `Landmark …`；蓝灰冷雾高架立交；`⚠ 它们来了…` 01:40/02:05 |
| 26 | BV1LS4y1Y74U | 最后的心跳 | 玄猫恋晓月 | 8:17 | 8/10 | 铁轨 BUG 点被作者修过头（小僵尸少且不刷特感）；拐角贴脸猴；`⚠ 它们来了…` 02:38；雾中雪地栏杆松树；灰绿花纹壁纸 |
| 27 | BV1MFszeCE7w | 新理性壁垒 Fort Noesis | 玄猫恋晓月 | 13:26 | 8/10 | 开头与救援自带 BGM；红门＋白格 EXIT 门帘＋海报 02:51；混凝土长仓库＋梯子；绿灰大机器＋白栅格 00:00 |
| 28 | BV1PCKtzJExY | 无连续性 No Continuity | 铵盐猫猫 | 24:24 | 8.5/10 | **desc「第四关有 bug，死了只能退出主菜单重进」→ checkpoint 失效**；微风景向城市；白办公室玻璃隔断；绿漆走廊；仓库蓝桶 |
| 29 | BV1PQ4y1o7SK | 死亡汽油弹（拳头） | 玄猫恋晓月 | 7:10 | 7.5/10 | 白天开场直升机吊运货柜 00:00；黄叶树冠俯瞰；火烧货车；`⚠ 它们来了…` 01:40 |
| 30 | BV1Po4y1k78N | 死亡终点 Dead Destination | 玄猫恋晓月 | 10:57 | 8/10 | 中国风飞檐＋红旗＋夜月雾水；安全屋刷小僵尸（疑）＋隔井盖打不死特感；玻璃天窗红光；黑白棋盘格地砖＋铁笼；`⚠ 惊扰了…` 01:51 |
| 31 | BV1QJ411a7tp | 死亡汽油弹 Napalm Death（拳头） | 玄猫恋晓月 | 12:51 | 8/10 | 建图代码 m1_village/m2_jungle/m3_firebase/m4_ruins；**`EXIT` 红白门 03:16**；沙袋工事＋橙天火海；`⚠ 它们来了…` 02:11/03:00 |
| 32 | BV1QK4y1t7eh | 坏邻居 Bad Neighbor | 玄猫恋晓月 | 14:59 | 8.5/10 | **desc「第三关小僵尸有概率刷在脸上」**；HUD `! Run to the Safehouse!` 00:38；`←! Find a way to distract the …` 02:33；红砖墙血渍地砖 |
| 33 | BV1QuxhetEMA | 冷锋（接力） | 常盘台の伏特加同志 | 11:48 | 7.5/10 | 雪夜冷蓝灰调；`HOTEL` 竖霓虹 01:00；超市 `50% OFF` 红牌 02:00；白楼梯间俯视 |
| 34 | BV1RwPhe2EhF | 沙海恒音 Vox Aeterna | 玄猫恋晓月 | 55:44 | 6.5/10（低） | 美西红岩峡谷＋仙人掌；黄石砖古墓地牢＋铁笼＋金板；desc「真正的敌人不一定是小僵尸」未展开（ASR 1143 行未读，标疑） |
| 35 | BV1T29VYtE8f | 热带惊雷（特感速递接力） | 恩恩爱吃鱼 | 16:53 | 7.5/10 | desc「视野开阔适合玩特感速递」；黄绿蒸气满屏 02:09；岩洞灯＋火；黄昏木板栈道 |
| 36 | BV1TJ411E7CZ | Mall of Dead | 玄猫恋晓月 | 11:49 | 8/10 | **`MICHAEL JORDAN` 白底黑字牌 00:45**；蓝白墙地下停车场；店内烛光群 02:00；发光白框橱窗；`⚠ 它们来了…` 03:00 |
| 37 | BV1VJ411J7yF | CS办公区 | 玄猫恋晓月 | 6:52 | 8/10 | **`← Open the garage door...` 01:34＋白线框高亮地面盖 00:43**；绿色发光 `EXIT` 灯牌 02:11；办公室纸屑满地；desc「不懂断舌头被扯下来」 |
| 38 | BV1Vr4y1c7AL | 黄昏时刻 | 玄猫恋晓月 | 15:28 | 8/10 | desc「这图刷小僵尸的位置怪怪的」；`⚠ 惊扰了 Witch` 00:59＋`⚠ 它们来了…` 01:58；黄昏奶白油罐车＋黄黑斑马线；地面绿色气云 03:17 |
| 39 | BV1WE4114749 | 死亡终点站（玄猫场） | 玄猫恋晓月 | 11:59 | 8.5/10 | **desc「这图凭空刷怪！好几次突然刷怪到我身上把我卡住」**（与 BV1JK4y1J7iQ 同图）；夜蓝月光枯树；红白大涂鸦墙＋绿垃圾桶 |
| 40 | BV1WGB8YfEvr | 热带惊雷 Tropical Thunder（接力） | 玄猫恋晓月 | 18:01 | 8/10 | 白天海滩＋希腊式石柱遗迹＋木船；海边木栈桥＋篝火；紫花；淡绿墙旧平房 |
| 41 | BV1XYdxYrE4A | 背叛 The Betrayal | 玄猫恋晓月 | 17:19 | 8.5/10 | **`I found security card.`／`← Open Security Gate!` 02:34**；全冲刺机关马拉松；第三关开局电梯出门必刷尸潮特感＋窄楼道 Tank/Witch/牛堵路即重启；黄黑斜纹；`⚠ 惊扰了 Witch` 03:18（ASR 33 行未读） |
| 42 | BV1Xw411N7B8 | 阳安 yangan | 玄猫恋晓月 | 13:22 | 8/10 | 低多边形卡通黄块楼＋绿地面灰雾；desc「全是冲刺机关，把僵尸特感落身后」→ 裁定不采纳；补给少但用不上＝难度过低 |
| 43 | BV1Y39uBLEG7 | 颤栗森林 Haunted Forest | 小雪_喵 | 10:50 | 8/10 | 铁轨＋暖光路灯＋雾＋拱形铁路隧道口 01:09/01:22；石砌城墙拱门＋台阶；紫色发光竖门 02:45；蓝光铁笼 |
| 44 | BV1YnaFzDEk6 | 盐井地狱公园 | 恩恩爱吃鱼 | 29:35 | 7.5/10 | 钢架玻璃顶长廊＋斜梯/扶梯 04:24；塔吊工地集装箱＋安全帽头灯；`⚠ 惊扰了…` 01:15；HUD 为 B4B 改版 MOD 不可引原文 |
| 45 | BV1YoGhzZE6S | 英尼斯路事件 v3.0（玄猫场） | 玄猫恋晓月 | 16:48 | 8.5/10 | **desc「全程没有机关，固定点位刷尸潮和特感；有些地方一次刷小僵尸过多导致掉帧；物资固定刷新」**；`⚠ 惊扰了 Witch` 01:04；绿光/紫粉光染地 |
| 46 | BV1Z24y1r7Es | 维修站（另一场） | 玄猫恋晓月 | 10:54 | 8/10 | 太黑＋树林掩体多→SMOKER 偷袭（第 4 证）；`💡 Push/Pull the machine out of the …` 01:51｜`⚠ 惊扰了…` 02:32；绿花地毯客厅；木板封钉门；黄昏谷仓 |
| 47 | BV1Z7411g7Fq | 迷失的林茨 | 玄猫恋晓月 | 18:35 | 8.5/10 | **desc「快到安全屋时好几次贴脸刷小僵尸」**；**紫红/洋红 checkerboard 缺失材质 04:44**；黄色马赛克发光通道俯视 01:34；岩洞隧道红光 |
| 48 | BV1aT4y157Vq | 超速感染 Infection Overdrive（玄猫场） | 玄猫恋晓月 | 18:36 | 8.5/10 | **建图代码 rw_beach1/rw_bridge2/rw_city3/rw_artdeco4/rw_mansion5**；**`! Shoot the barrels to blow up the barricade...` 03:57**；红紫霓虹夜街；黄昏海面黑码头蓝紫光 |
| 49 | BV1bJ411x7vq | 我们共同的恶魔 Our Mutual Devil | 玄猫恋晓月 | 14:18 | 7.5/10 | **`<<<<` 红白箭头牌 03:02**；金属格栅走道＋白灯管天桥 01:31；`⚠ 它们来了…` 01:12；血污长走廊＋红管 |
| 50 | BV1bPMA62EBt | 迷雾重重 Thick with fog Remake | 玄猫恋晓月 | 18:27 | 8/10 | `⚠ 它们来了…` 01:34；蓝白条纹帆布＋白卡车 03:55；金属网楼梯；血屏＋雨＋金属楼梯 05:29；黄格间＋白储物柜更衣室 05:52 |
| 51 | BV1d4411E7GC | 毫不留情（官图，玄猫早期） | 玄猫恋晓月 | 16:58 | 7.5/10 | 官图参考：楼梯＋扶梯并排 01:26；`PAWN` 当铺招牌 03:36；红橙涂鸦走廊 01:48；天台绿烟＋特感 |
| 52 | BV1g741167Mz | 乡间小路2 Country Road 2 | 玄猫恋晓月 | 10:56 | 7/10 | 黄昏乡村＋`POLICE` 警车红蓝警灯；白货车街＋绿店；夜枯树白屋壁灯；同系列 BV1ss4y1j7zi 有凭空刷怪（本场未提，标疑） |
| 53 | BV1gP9ZB5EK6 | 海滨救援 Shore Rescue | 小雪_喵 | 14:41 | 8.5/10 | **desc「地图做得小→小僵尸经常大批大批刷在前方；狭窄空间对坦克牛优势大；补给稀少」**；`⚠ 惊扰了 Witch` 04:22；白底 `←` 提示条 04:40 |
| 54 | BV1gf4K63E2j | 抗内战解说 | 法岚西 | 59:27 | SKIP | 对抗模式（Versus）群友解说录像（TEAM SCORE 计分板），非战役图 |
| 55 | BV1gr4y1w7xQ | 跨越 | 玄猫恋晓月 | 14:48 | 7.5/10 | 黄昏粉橙天＋电线杆田野；教室白板长桌；白瓷砖公建走廊 03:46；夜黑仓体剪影＋月 |
| 56 | BV1i8411P72e | 黑潮 Dark Tide | 玄猫恋晓月 | 9:03 | 8.5/10 | **标题卡 `DARK TIDE`**；desc「窄楼道刷牛/Tank 堵路＋身后小僵尸两面包夹；舌头阴间；最后一关跳上油罐车挂机等救援」；黄砖长走廊暖光 |
| 57 | BV1iz411i7iR | 海滨营救 shore rescue（玄猫场） | 玄猫恋晓月 | 14:30 | 7/10 | 米黄楼露台白桌椅＋绿门；白天绿电车/旧巴士＋草地；`⚠ 它们来了…` 03:42；黄昏黄楼＋校园围栏 |
| 58 | BV1kK411n7Ri | 溺水的希望 | 玄猫恋晓月 | 6:13 | 8/10 | **HUD 白条 `! 救援在路上！保护自己！` 01:50/01:58**；灰白天砖楼＋脚手架俯视；红白 graffiti；HUD 四行轮盘（未核） |
| 59 | BV1kfwYebEwj | 毫不留情（官图接力） | 玄猫恋晓月 | 22:11 | 7/10 | 官图参考：`[E]` 按键提示框 01:53；夜街红砖公寓＋消防梯 05:39；黑线涂鸦；`⚠ 它们来了…` 00:56 |
| 60 | BV1kz411e7N1 | 逃离小镇 | 玄猫恋晓月 | 12:07 | 7.5/10 | **红白条纹 `EXIT` 门＋黄光 03:36/03:51**；满墙便签纸 03:21；仓库橙梁货架；`⚠ 它们来了…` 02:19 |
| 61 | BV1me4y1c7hE | 2019 | 玄猫恋晓月 | 15:06 | 8/10 | 第三关饮料机位置可卡大部分特感（BUG 点）；白天红墙蓝檐建筑；俯视蓝白大楼＋人群；白色弧形平台蓝顶棚；绿光僵尸 |
| 62 | BV1mk4y1c7Tg | 逃至山上 Run to the hills | 玄猫恋晓月 | 22:09 | 8/10 | 雪地夜景（夜雪＋铁丝网门＋`PARKING …` 黄牌 02:49；雪堆远山松；火堆）；红警报灯黑走廊；「外乡人路线」＝可抄近路 |
| 63 | BV1o7411F7te | 跨越 Crossing Over（玄猫场） | 玄猫恋晓月 | 14:43 | 8/10 | 建图代码 l4d_co_canal/church/school/granary/bridge；黄昏粉橙土路＋货车；夜蓝河渠＋木栈桥俯视 03:28；雾白长巷 |
| 64 | BV1pHFHzmEZ4 | 毫不留情：重置 No Mercy Rehab | 小雪_喵 | 24:35 | 8.5/10 | desc「官图大改路线；**救援关无 BUG 点但容易防守点位**」；`⚠ 惊扰了 Witch` 01:02；扶梯 01:34；疑站台红柱＋广告灯箱 04:42 |
| 65 | BV1qWc2zjE7a | 燃烧之夜 Burning Night | 玄猫恋晓月 | 7:43 | 8/10 | **HUD 白框按键提示 `PRESS [E] button to open the gates` 02:27**；`⚠ 它们来了…` 00:49；蓝地毯客厅＋火焰；夜街火光＋黄校车 |
| 66 | BV1qzn76wEeQ | 暴风骤雨：暴雨 Hard Rain: Downpour | 小雪_喵 | 14:39 | 8.5/10 | **`⚠ A huge wave of zombies is approaching!` 04:21**；`⚠ 它们来了…` 00:37；热带雨夜高脚木屋；红底白字告示＋蓝光；官图延长路线 |
| 67 | BV1ss4y1j7zi | 乡间小路 Country Road | 玄猫恋晓月 | 15:24 | 9/10 | **desc「视锥内无僵尸导演就刷玩家身边；当面刷尸潮；第四关翻车直接重生终点安全屋」**；`⚠ 它们来了…` 00:19＋`⚠ 惊扰了 Witch` 00:58；POLICE 警车；红白条纹门＋黄黑门框；古典柱建筑 |
| 68 | BV1su411K7oC | 能源危机 Energy Crisis | 玄猫恋晓月 | 26:49 | 8/10 | 超市货架＋三张促销海报；青蓝清晨公路黄卡车；夜色白楼门洞；夜屋顶皮卡；红砖仓库绿沙发；疑 HUD `Drain the Generator …` 06:16 |
| 69 | BV1vS4y1n7ae | 关键时刻 Crunch Time | 玄猫恋晓月 | 12:00 | 7.5/10 | 黄昏→夜城市街景；红霓虹 bar＋红车 02:48；屋顶平台＋铁梯；摩托；`…STORE…` 招牌＋火 03:34 |
| 70 | BV1wDZcBnEC7 | 封锁2 Lockdown 2 | 想转生成二次元高中生 | 51:30 | 7.5/10 | **标题卡 `LOCKDOWN 2`**；desc「流程变短物资变多，难点在守机关尸潮和**水下遛克**」→ 深水区逃课；校车；夜街；ASR 未读 |
| 71 | BV1wPtD6DEVb | 激流 Riptide | 玄猫恋晓月 | 8:21 | 8.5/10 | **第一关无限尸潮机关必须关闭才能跑**（警报/无限机关族第 2 证）；第二关水族馆白瓷砖大厅＋白球雕塑＋紫光；红白格地砖走廊；留胆汁土雷 |
| 72 | BV1zMCbBQEv3 | 利马感染 Lima Infection（小尛奶酥场） | 小尛奶酥丶 | 27:45 | 8/10 | **`POLICIA NACIONAL DEL PERU` 金字牌 08:15**；粉紫白巴士 01:10；蓝钢梯＋黄字竖牌（疑中文）；黑白格地砖＋铁楼梯；蓝光/蓝烟 |

> 说明：72 条 = 70 notes ＋ 2 SKIP。同图互证件：太平间（BV1JG4y1F7UH／BV13q4y1T7Kp）、死亡终点站（BV1JK4y1J7iQ／BV1WE4114749）、利马感染（BV18rHgzDEgW／BV1H8k5B7Eou／BV1zMCbBQEv3）、超速感染（BV17HvPz7ERY／BV1aT4y157Vq）、热带惊雷（BV1WGB8YfEvr／BV1T29VYtE8f）、死亡汽油弹（BV1PQ4y1o7SK／BV1QJ411a7tp）、跨越（BV1gr4y1w7xQ／BV1o7411F7te）、巴塞罗那（BV13o726aE8w／BV1FJ411o7T3）、英尼斯路事件（BV1HXf9YVEPf／BV1YoGhzZE6S）、维修站（BV1Z24y1r7Es／BV1E54y1y7gb）、海滨营救（BV1DY4y1a7sm／BV1iz411i7iR，疑与 BV1gP9ZB5EK6 同图未确认）。

## 二、跨视频综合（本轮 70 条 notes，主代理裁定）

1. **HUD 原文本轮新增 ≥20 句（硬证，montage_00 目检）**：
   - 交互提示：`← Open the garage door...`（BV1VJ411J7yF 00:34，白线框高亮地面盖）、`I found security card.`／`← Open Security Gate!`（BV1XYdxYrE4A 02:34）、`! Shoot the barrels to blow up the barricade...`（BV1aT4y157Vq 03:57）、`💡 Push the machine out of the way.`（BV1E54y1y7gb 01:42，补全 R736 BV1Z24y1r7Es 截断句）、`PRESS [E] button to open the gates`（BV1qWc2zjE7a 02:27，白框按键）、`[E]` 白条（BV1D441177LV 04:04、BV1kfwYebEwj 01:53）；
   - 双语：`使用任意武器打破路障。`／`Use any weapon to break the roadblock!`（BV15G411q7so 01:31）；
   - 警告条：`⚠ A huge wave of zombies is approaching!`（BV1qzn76wEeQ 04:21，英文长句）；顶部 `⚠ ` 长句（BV17HvPz7ERY 00:22/00:44，未逐字核）；`⚠ 惊扰了 Witch`（BV13N4y1T7ji 02:49、BV1pHFHzmEZ4 01:02、BV1YoGhzZE6S 01:04、BV1Vr4y1c7AL 00:59、BV1gP9ZB5EK6 04:22、BV1XYdxYrE4A 03:18、BV1DY4y1a7sm 02:16×3）；`⚠ 它们来了…`（≥18 条）；
   - 目标/状态：`! Run to the Safehouse!`（BV1QK4y1t7eh 00:38）、`←! Find a way to distract the …`（同 02:33）、`! 救援在路上！保护自己！`（BV1kK411n7Ri 01:50/01:58）、`! 小心！Boomer 胆汁会引来尸群…`（BV13o726aE8w 02:45）。
   **裁定**：metro 的 `say` 文案表按四类定稿——目标句（`! …` 或 `←! …`）／交互句（`← …`、`[...]` 键提示）／警告条（`⚠ …`，中英双语）／终局句（`! 救援在路上！保护自己！`／`! Run to the Safehouse!`）；中英双行优先。

2. **地铁母题进账**：蓝白涂装巴士（BV1H8k5B7Eou 04:41、BV18rHgzDEgW 04:08）；红白巴士（BV1H8k5B7Eou 06:47）；蓝白马赛克瓷砖大厅（BV1FJ411o7T3 01:06）；蓝瓷砖墙/地（BV13o726aE8w 01:56、同 01:06）；黑白格/棋盘格地砖（BV1JG4y1F7UH 00:43、BV13q4y1T7Kp 00:31、BV18rHgzDEgW 05:13）；白瓷砖走廊/实验室＋金属格栅地板（BV19p4y1s73a 00:15）；混凝土拱顶走廊（BV19p4y1s73a 00:31）；铁轨＋拱形铁路隧道口（BV1Y39uBLEG7 01:09/01:22）；**红底白字 `EXIT` 牌四证**（BV1C44y1y7Xo 00:49/01:39、BV1QJ411a7tp 03:16、BV1kz411e7N1 红白条纹 EXIT 门、BV1MFszeCE7w 红门白格 EXIT 门帘）；绿色发光 `EXIT` 灯牌（BV1VJ411J7yF 02:11）；白铁皮墙＋强光门洞（BV1D441177LV 00:34）；`DEAD END` 黄牌两证（BV13N4y1T7ji 02:15、BV1D441177LV 04:04）；黄黑警示斜纹（BV1XYdxYrE4A 02:34、BV1ss4y1j7zi 03:38/01:38）；`<<<<` 箭头牌（BV1bJ411x7vq 03:02）。**裁定**：metro 出口门用「红底白字 EXIT 牌＋铁栅栏门」为主，绿色 EXIT 灯牌作灯具补充；站台警戒线取黄黑斜纹；站厅地面＝黑白棋盘格＋白瓷砖＋蓝白马赛克三材并置。

3. **刷怪负面清单本轮补 8 类（本轮最强证据集中区）**：
   - (a) **视锥外无僵尸→导演系统刷玩家身边、当面刷尸潮**（BV1ss4y1j7zi desc）；
   - (b) **凭空刷怪＋刷在玩家身上卡住**（BV1JG4y1F7UH、BV1WE4114749 两图双证）；
   - (c) **贴脸刷小僵尸**（BV16A4y197c5、BV1QK4y1t7eh「第三关有概率刷脸上」、BV1Z7411g7Fq「快到安全屋贴脸刷」、BV1Vr4y1c7AL「刷的位置怪怪的」）；
   - (d) **地图太小→小僵尸大批刷在前方**（BV1gP9ZB5EK6）；
   - (e) **一次刷出小僵尸过多→掉帧**（BV1YoGhzZE6S）；
   - (f) **电梯/出门即刷尸潮＋特感**（BV1XYdxYrE4A 第三关「开局电梯出门必刷」）；
   - (g) **窄楼道刷 Tank/Witch/牛堵路→只能重启**（BV1XYdxYrE4A、BV1i8411P72e）；
   - (h) **smoker 怪位**（BV15G411q7so、BV1Z24y1r7Es）。
   **裁定**：metro 刷怪器验收＝距离≥800u＋禁视锥＋禁后向＋禁安全屋/电梯出口前后 3 秒＋单次上限（防掉帧）；窄道（<200u 宽）内禁刷 Tank/Witch/牛。

4. **checkpoint / 重生 bug 本轮三证**：第四关翻车重生到终点安全屋（BV1ss4y1j7zi）；第四关 checkpoint 失效只能退主菜单（BV1PCKtzJExY）；最后一关停刷尸潮导致卡关（BV15G411q7so）。**裁定**：checkpoint 逐关手测列为 R733 P0 同级必测项；终局脚本必须「持续刷怪直到抵达」。

5. **物理/材质 bug 本轮三证**：救援关屋顶无碰撞可隔屋顶击杀（BV1E54y1y7gb）；缺失材质洋红棋盘格（BV1Z7411g7Fq 04:44）；玻璃天窗/井盖隔层打不死特感（BV1Po4y1k78N，疑）。**裁定**：metro 验收加「可站面全实心」「全图缺材质扫描」两项。

6. **逃课清单本轮补 5 条**：最后一关跳上油罐车挂机等救援（BV1i8411P72e）；深水区水下遛 Tank（BV1wDZcBnEC7「水下遛克」）；全冲刺机关甩特感（BV1Xw411N7B8「阳安」、BV1XYdxYrE4A「全冲刺机关」）；「外乡人路线」抄近路（BV1mk4y1c7Tg）。**裁定**：metro 不采纳全冲刺设计；终局禁可站高载具；不设可绕深水。

7. **坑图/整蛊负面清单**（BV1HaLwzPEov）：牛＝传送异世界大门、Tank 石头随机变车砸来、换皮肤——**一律不采纳**；有趣≠随机整蛊。

8. **机关正面样本**：手轮/线框高亮机关（蓝线框 BV15G411q7so/ BV1D441177LV；白线框 BV1VJ411J7yF）；进度条按住交互（BV15G411q7so 02:17）；「无限尸潮机关必须关掉才能走」（BV1wPtD6DEVb 第一关）；「演唱会位置固定 Tank＋自然刷」叠加（BV18rHgzDEgW）。**裁定**：metro 机关以「线框高亮＋`[E]` 长按进度条」为统一交互语言；每个机关必须有明确「关掉/完成即止刷」的状态机。

9. **夜间可读性/照明**：负例——BV11TsbzqE1h「大部分处于黑暗地带」、BV1Z24y1r7Es、BV1wPtD6DEVb「太黑 SMOKER 偷袭」；正例——BV1gr4y1w7xQ 白灯教室、BV1Y39uBLEG7「大片暗＋点状暖灯（路灯/吊灯/红点）」、BV1QuxhetEMA 冷蓝＋`HOTEL` 霓虹。**裁定**：metro 夜间保持「低饱和冷底＋常亮应急灯带＋点状暖灯锚点」，最低照度经实测标定。

10. **色调配方**：冷蓝夜＋月（BV1Z24y1r7Es 谷仓/ BV1mk4y1c7Tg 雪夜雪堆/ BV1Y39uBLEG7 雾铁道）；黄昏粉橙＋电线杆（BV1o7411F7te、BV1gr4y1w7xQ、BV1ss4y1j7zi）；蓝灰冷雾高架（BV1KT4y1M7Y8）；橙天火海（BV1QJ411a7tp）；紫粉霓虹店招（BV1HXf9YVEPf 珠宝店 `…ellery`、BV1aT4y157Vq 红紫霓虹、BV1vS4y1n7ae 红霓虹 bar）；红蓝警灯（BV1g741167Mz、BV1ss4y1j7zi）。**裁定**：metro 夜景＝冷蓝灰底＋黄暖应急灯＋红白 EXIT；city 夜＝红霓虹/紫粉商铺锚点。

11. **墙裙配色语汇（续 R734/R735）**：白墙蓝腰线/蓝踢脚（BV1kz411e7N1 01:32、BV1QK4y1t7eh 04:08、BV1C44y1y7Xo 01:49、BV1TJ411E7CZ 停车场）；绿漆墙（BV1PCKtzJExY 03:06、BV1ss4y1j7zi 01:38 绿漆墙＋红白门）；白砖墙＋红腰线（BV1pHFHzmEZ4 01:02）；米黄墙＋红白格地砖（BV1JG4y1F7UH 00:14）；绿花地毯＋米黄壁纸（BV1E54y1y7gb 00:00）。**裁定**：metro 站台＝白砖＋红腰线（新线）／绿墙裙（机房）／蓝腰线（站务/办公）。

12. **招牌/环境文字新增**：`HOTEL` 竖霓虹×3（BV1QuxhetEMA 01:00、BV13q4y1T7Kp 02:38、另 BV1pHFHzmEZ4 疑似）、`PAWN`（BV1d4411E7GC 03:36）、`50% OFF` 超市（BV1QuxhetEMA 02:00）、`POLICIA NACIONAL DEL PERU`（BV1zMCbBQEv3 08:15）、`MICHAEL JORDAN`（BV1TJ411E7CZ 00:45）、`GAME COUNTRY`（BV1DY4y1a7sm 02:16，疑）、`2 FOR 1 SPECIAL OFFER`／`… 50%`／`2025 TOUR`（BV1su411K7oC，R736 早期 notes）、`DEAD END` 黄牌×2、`EXIT` 牌/门×5、`ROADKILL`＋`Landmark …` 路牌（BV1KT4y1M7Y8 00:12）、`<</<<<` 箭头牌（BV1bJ411x7vq）、`CAUTION` 黄字（BV16A4y197c5 01:11）；涂鸦：橙色 `→` 箭头（BV1DY4y1a7sm 04:13）、红白大涂鸦（BV1WE4114749）、`WE SHOULD MAKE THE ENTIRE SITE A …`（BV1JG4y1F7UH）、`ECHO`（BV1QK4y1t7eh，疑）、墙上英文手写（BV1FJ411o7T3 04:09，未核）。

13. **开场标题卡三证**：`DARK TIDE`（BV1i8411P72e 00:00）、`LOCKDOWN 2`（BV1wDZcBnEC7 00:00）、`LOU SAFFIRE PRESENTS / ROADKILL`（BV1KT4y1M7Y8 00:00）。**裁定**：metro 第一关开场做「站名大字＋线网卡」并配 `say` 目标句。

14. **地图命名法**：五关功能命名（rw_beach1→rw_mansion5、dm1_suburbs→dm5_summit、l4d_co_canal→bridge、deadbeat01_forest→04_park、m1_village→m4_ruins、srocchurch/plaza_espana/maria_cristina/mnac 真实地名）。**裁定**：metro 用真实站名＋功能后缀（如 `m1_central / m2_platform / m3_tunnel / m4_hub / m5_surface`），禁用纯抽象编号。

15. **BGM**：新理性壁垒「开头与救援自带 BGM」（BV1MFszeCE7w desc）→ metro 开场/终局音乐锚点（实现方式待查，记长期项）。

16. **玩法模式兼容**：热带惊雷「视野开阔适合特感速递」（BV1T29VYtE8f）→ metro 大站厅对特感玩法影响纳入平衡表。

17. **物资设计**：英尼斯路事件「物资固定刷新」（BV1YoGhzZE6S）、利马感染「第三关除开头小餐厅全图无物资」（BV18rHgzDEgW，极端）、海滨救援「补给稀少」（BV1gP9ZB5EK6）、CS地下研究所「路程短补给足→过于简单」（BV19p4y1s73a）、阳安「补给少但用不上」（BV1Xw411N7B8）。**裁定**：metro 物资＝固定骨架＋受控随机（沿用 R735）；关均补给预算设上下限，禁「全程无物资」极端。

18. **跨 IP / 兼容性**：Deathcraft II（Minecraft 风）美术不采纳；坦克竞技场（灰盒 greybox）→ **灰盒先行工作法**采纳为 metro 精修流程。

19. **R733 判据 K1–K20 对应**：K7 目标句模板（↑20 句新原文）、K8 `say` 通道（中英双行＋`!`/`←`/`⚠` 前缀）、K10 机关高亮（蓝/白线框＋`[E]` 长按）、K11 防逃课（油罐车/深水/冲刺/外乡人四类）、K15 刷点（8 类负例）、K16 反挫败（电梯出门必刷、窄道堵死）、K18 终局可读（`! 救援在路上！保护自己！`）、K19 换关状态重置（停刷卡关）。K 阈值仍待主代理裁定与实测标定（沿用 R733 标注）。

20. **本轮学习线**：未新派——R734 学习线 `o_000HPXRGQr0` 本轮内已 95% 收尾、主报告与 119 条来源库已 present_files 交付；21:48 已发消息催其正式收口并回报最终摘要/路径（见 §三）。

## 三、收尾与交接

- 收尾统计：`build_watch_queue.py` → `queue 685 skip 11 ... noted 588`；`progress_live.py` → `PROGRESS 588/685 (85.8%) alive=3`；`r730_status.py` → `noted/skip 246 ready_unwritten 12 pending 77`。
- 备份：`D:\L4D2_Work\_r703_watch\watch_queue_before_r736.json`。
- 学习线：**o_000HPXRGQr0《R734 物资布置学习线》** 状态 95% completing：study.md（K 判据大纲/19+ 条判据）、sources.json（119 条来源）、校验脚本；c1–c5 官方 BSP 全盘缺失改引 VDC 并标信度；metro 基线 23 实体（19 可见）与分区物资配置；三个子代理已交付。**首个动作：若已回报，把产出归档到 `repo\reports\r734_study_<topic>.md`＋`r734_study_sources.json` 并在 STATE/QUEUE 记一行**。
- 交接：3 worker（PIDs 848/7156/7632）仍在跑 `p4_list_r730.txt`（`alive=3`）；**下轮先跑 `r730_status.py` 取 ready 清单**（当前 12 条：BV1wbmVBZECA 封锁1(asr1008)、BV1UGJ36aEfA 霓虹幻(asr658)、BV1kLkJBAEbY、BV138yUBAEYZ、BV1rx411R7AZ（疑 MOD 展示→SKIP）、BV1kJ411z78z 毫不留情重置(asr19)、BV127411p7wR(asr184)、BV1DA411W7JN 血之证明(asr8)、BV1dh411o78J 跨越(asr1，desc 明言凭空刷怪)、BV1jV411E7kS 不寒而栗、BV1U4411W7AB、BV1w4411x7q5；以实时输出为准；pending 77 待 worker 产出）。重 ASR 条目用 `_r733_dig.py <BV> <行数>`；desc 全文直接读 `deep\<BV>\meta.json` 的 `desc`。
- 本轮未触碰：city R601 收口、R723、跨视频裁定落地（工程项继续暂缓，按「先把视频看完」口径）；未 push。

## 四、提交与门禁记录

- 主提交：**`13414a3`**（`reports/r706_video_watch_notes_p4o.md`＋`reports/r734_study_metro_material_balance.md`＋`reports/r734_study_sources.json`，3 files changed 2241 insertions；`git add` 指定文件、**未 push**，未 `git add -A`）
- 补记提交：见 STATE.md / QUEUE.md 的 R736 条目（本行写入提交哈希 `13414a3`，UTF-8 无 BOM）
- 门禁：`-Action end -Token 7a1d71bdb32f -Outcome "..."`（结果见 STATE.md / QUEUE.md）
- STATE.md / QUEUE.md / VIDEO_WATCH_PROGRESS.md：已更新
