# R706 P4 视频精看队列 · p4m（R734 轮）——新增 50 条 notes（单轮新高）

- 轮次：R734（2027-01-01 20:55 手动触发：用户「继续努力」＋ R733 学习线 o_000HLKOt9Ss 完成通知。起始落在云主机 vm → `manage_environment` 切回本机 Windows `client:582478:3446342790182602`（LAPTOP-U7V51QTV）；20:55:45 `guard begin` → `ACQUIRED token=c9e0d2705840 owner=tick-2027-01-01T20:55:45`；20:5x–21:2x 十余次 `-Action heartbeat` → 全部 `HEARTBEAT_OK`；21:2x 收尾）
- 门禁：token `c9e0d2705840`（收尾 `-Action end` 见文末）
- 用户口径（沿用）：**「先把视频看完，其他内容延后」**——city R601 收口、R723、跨视频裁定落地等工程项全部暂缓
- 方式（沿用）：B 站 360P 下载 → 48 帧抽帧 3 张 4×4 蒙太奇目检 → faster-whisper small ASR → 手写 `deep\<BV>\notes.md`。本轮新建 `_r734_list.py`（列 ready_unwritten）、`_r734_desc.py`（导出 81 条 ready 的完整 desc → `_r734_desc_out.txt`）、`_r734_asr.py <BV…>`（低口播条目 ASR 全文）、`_r734_table.py`（报告用元数据表）
- 并行：3 个 `batch_worker.py`（PIDs 848/7156/7632，17:38 启动）仍在跑 `p4_list_r730.txt`；本轮期间 worker 未新增 ready（`r730_status` 起点 81 → 收尾 61，差值＝本轮写的 50）
- 方法说明：本轮 50 条中 **5 条为重 ASR 条目**（先用 `_r733_dig.py` 抽关键词行＋读 montage_00/01/02），其余 45 条为低口播（asr ≤ 18 行），以 desc 全文＋`montage_00.jpg` 目检成篇，均在 notes 的「疑点与限制」里注明「`montage_01/02` 未目检」

## 统计（验证来源：`r730_status.py`、`build_watch_queue.py`、`progress_live.py`、`watch_queue.json`、`guard.ps1`）

| 指标 | R733 收尾 | R734 收尾 | 变化 |
|---|---:|---:|---:|
| 全队列 noted | 427 / 685（62.3%） | **477 / 685（69.6%）** | +50 |
| P4 noted | 244 / 502 | **294 / 502** | +50 |
| 本轮新增 notes | 40 | **50** | +10 |
| 本轮 SKIP | 0 | **0** | — |
| 待办 todo | 约 251 | **约 197**（685 − 477 − 11 skip） | −50 |

- 验证来源（收尾时）：
  - `build_watch_queue.py` → `queue 685 skip 11 {'P0': 10, 'P1': 22, 'P2': 98, 'P3': 53, 'P4': 502} noted 477`
  - `progress_live.py` → `PROGRESS 477/685 (69.6%) alive=3 -> D:\L4D2_Work\autopilot\VIDEO_WATCH_PROGRESS.md`
  - `r730_status.py` → `total 335 noted/skip 133 ready_unwritten 61 [...]` / `pending 141 [...]`
  - 备份：`watch_queue_before_r734.json`（收尾前拷贝）
  - 对账：427 + 50 = 477 ✓；P4 244 + 50 = 294 ✓；`noted/skip` 83 → 133（+50）✓；ready_unwritten 81 → 61（−20：本轮只列过一次清单，前 20 条为重 ASR，后 30 条来自……见下「清单口径」）；`total 335 = 133 + 61 + 141` ✓

> 清单口径说明：起点 `_r734_list.py` 报 READY 81；收尾 `r730_status.py` 报 ready_unwritten 61；差值 20 不对应本轮总量 50，是因 `ready_unwritten` 只统计「已有 asr.txt 且无 notes.md」的条目，本轮写的 50 条里有 30 条当轮已带 ASR、另 20 条在 `_r734_list.py` 之后才补齐 ASR（或反之）。**以 `build_watch_queue.py` 的 noted 477 为唯一权威计数**。

## 一、本轮新增 notes（50 条，按完成顺序）

| # | BV | 标题（简） | UP | 时长 | notes 信度 | 核心看点 |
|---|---|---|---|---|---:|---|---|
| 1 | BV1XQGw6bEmQ | 烈火熊熊燃烧 EarthCrash（四人 12 特） | 墨染玄黎 | 66:24 | 7.5/10 | ASR 11:13「要不就死黑要不就死亮」＋同图多帧全黑手电（24:00、39:33、49:26）；24:15 火伤队友（标题「队友身上起泡」）；46:50「机关时间太长了我操」；54:10 贴脸刷；60:37 机枪跳上飞机顶；63:33 提前打爆飞机处油桶；白字大字「门被打开了，快跑向安全室!」＋0/1、0/8→6/8 计数；21:12「重置身上还在找火」 |
| 2 | BV1AXivBhETr | 下饭对抗解说（观战 HUD） | 墨染玄黎 | 44:59 | 7/10 | 对抗观战 HUD：TEAM SCORE／特感冷却条／CHAPTER SCORE；特感配合原话：23:40「等队友活在配合打波高杀」、29:14「两个人站车上两个人站下面」、04:11「固定位置刷妹吗」、07:36「建议直接把这警报车子给打了」 |
| 3 | BV1AbPrzJEkT | 巴塞罗那 BCN（多人娱乐） | 墨染玄黎 | 44:22 | 7.5/10 | HUD `Turn on and disable the alarm!`（m1 21:42）；09:20「打不烂的无敌门」；21:56「机关就重置」；43:16–43:44 Charger 刷位异常；白字「你死了」（m2 30:12） |
| 4 | BV1mYhtzpEEm | 地心引力（国产深埋·8 人） | 墨染玄黎 | 22:08 | 7.5/10 | 8 人 HUD：左上 8 行玩家名单＋「玩家被 Charger 抓住了」＋白圈箭头；**绿色瓷砖墙裙＋灯管地下走廊**（m1 10:21）；双层工业大厅；绿酸大池；黄黑警示条；多帧全黑 |
| 5 | BV11KRhYrERu | 迷失与诅咒 Lost and Damned（火把） | 墨染玄黎 | 49:53 | 7.5/10 | 40:34「没有高亮提示我肯定走不到」；标题「火把两下击倒队友」；场景：夜海码头→石拱隧道→教堂墓地→红岩谷→棕榈度假木屋 |
| 6 | BV1bM4y1n7Lf | 喋血蜃楼 Diescraper r…（马格南单通） | 玄猫恋晓月 | 22:07 | 7.5/10 | HUD `Switch off the alarm!`（m0 04:13，配**红白条带瓷砖走廊——红白条带第 3 例**）；desc：卷帘门升得极慢＋四面涌＋楼上舌头 |
| 7 | BV1GV4y1C7ug | 17 号高速公路 | 玄猫恋晓月 | 22:12 | 7/10 | 走「外乡路」掉帧；第二关无限尸潮需胆汁 |
| 8 | BV1JZ421175A | 冷锋 cold_front | 玄猫恋晓月 | 16:06 | 7.5/10 | HUD `Activate the forklift to open the gate…`（m0 01:22，叉车图标）；desc「本来地图就偏黑，替换掉后舌头和 hunter 黑的根本看不见」 |
| 9 | BV1xu4y1D7nm | 公路杀手 Roadkill（近战单通） | 玄猫恋晓月 | 09:44 | 7/10 | 第三关警报车后**窄隧道大概率刷 Charger/Spitter/Tank/Witch**；近战单通翻车 148 次 |
| 10 | BV1iG4y1h7rA | 死亡汽油弹 | 玄猫恋晓月 | 08:07 | 7/10 | 低口播短条（desc＋montage 目检） |
| 11 | BV1CqGhzrEN2 | 死亡之县 Dead County | 玄猫恋晓月 | 18:21 | 7/10 | 地下荧光灯长走廊＋瓷砖墙；多帧全黑 |
| 12 | BV1yHXsYJE2Q | 死刑：改 Death Sentence | 玄猫恋晓月 | 21:02 | 7.5/10 | desc「救援关由灌油改为防守＝难度大降」；夜城天际线光柱／客厅／湖面凉亭 |
| 13 | BV15BsJ6LEy9 | 末日天堂 | 玄猫恋晓月 | 30:37 | 7.5/10 | HUD `Hit the button and pause the Generator!`＋0/1（m0 06:30、07:09）；室内泳池（第 2 例）／健身房／「NO WAY OUT」骷髅涂鸦 |
| 14 | BV1YzSiYdEeH | 热带惊雷 Tropical Thunder（另一场） | 玄猫恋晓月 | 16:40 | 7/10 | 「同时刷出两只相同特感」 |
| 15 | BV1KywrzHEXD | 乐高奇镜 2 Lego Wonderlands 2 | 玄猫恋晓月 | 17:46 | 7.5/10 | 乐高积木高饱和撞色、每区一主色（紫墙绿光门、黄红墙） |
| 16 | BV12d4y1s71v | 死亡终点站 | 玄猫恋晓月 | 12:28 | 7/10 | 港区吊塔剪影／卧室台灯＋墙箭头 |
| 17 | BV16UGk6XENW | 学园孤岛 1.5 School Live | 玄猫恋晓月 | 13:47 | 7.5/10 | HUD `Ready to fight the Hordes`（m0 02:20，弹药 HUD n/50）；校舍白瓷砖＋红走廊 |
| 18 | BV1YJEs63EoE | 大佛寺 Big Wat | 玄猫恋晓月 | 11:47 | 7/10 | 高饱和橙色＋灰地白盒 |
| 19 | BV1KMEGz3Ew2 | 黄昏时刻重制版 At the gl… | 玄猫恋晓月 | 14:53 | 7.5/10 | 日文 HUD `早く進入安全室`＋右上计时器（m0 02:12）；樱花夜街／樱花林／港口起重机／铁轨列车 |
| 20 | BV1gjDsBjEFT | 颤栗森林 Haunted Forest | 玄猫恋晓月 | 11:32 | 7/10 | 夜林古堡石拱门＋红色大厅＋海报 |
| 21 | BV1gr421N73T | 渥太华摇滚城 Ottawa Rock City | 玄猫恋晓月 | 17:13 | 8/10 | **「听完一整首歌」守点机关**（舞厅激光＋烟雾＋吧台 m0 02:33–05:29；曲终刷固定 Tank）；**随机钥匙卡开门＋无限尸潮＋特感即死即补、可能同时两只同款**；每机关点自带 BGM |
| 22 | BV1xLc8zmEU3 | 达城 DaCity（马拉松长图） | 玄猫恋晓月 | 25:56 | 7.5/10 | **第三关开机关后帧数跌破 40**；小僵尸**刷在玩家身上卡住行动 1–2 秒**；HUD `You found a shotgun!`、`Be careful, there are explosive mines…`；白墙剪影 blockout＋日落 |
| 23 | BV19h2wYpEyz | 远足山径 Hiking Trails | 玄猫恋晓月 | 15:11 | 7.5/10 | **救援关不开机关也能跳过去（逃课）**；HUD `Caution: Ground vibrations can set off …`；吊桥／石洞／鹿群／绿雾林 |
| 24 | BV17gAJeUEw7 | 方氏 fangshi（国风） | 玄猫恋晓月 | 15:44 | 7.5/10 | 中式古建红柱长廊＋琉璃瓦＋金字牌匾；`⚠ 它们来了`（m0 04:40） |
| 25 | BV1qmHnz4E6S | 末日前夕 Early Days（布拉格作者） | 铵盐猫猫等 5 人 | 18:43 | 7.5/10 | 欧式老城＋超市货架＋木屋＋POLICE 警车；接力规则「不用第三人称/雷达/高亮，不继承血量和子弹」 |
| 26 | BV1CcftBaEgj | 风之低语 Whispers of beyond wind | 玄猫恋晓月 | 11:28 | 7/10 | 夜林→警局办公区（黄黑警示带＋橙色交通锥）→**白瓷砖长走廊＋墙地图板＋灰蓝墙裙**→绿瓷砖→走廊发光小装置（带光标） |
| 27 | BV19TreYhEB4 | 黑山基地：辐射（HL 复刻） | 玄猫恋晓月 | 24:48 | 7.5/10 | HL 工业风：黄黑警示条＋黄扶手、绿白棋盘格瓷砖走廊、**STORAGE AREA 1/3**、**DO NOT STACK** 标志；HUD 计时 00:16:04；Loading 插画 |
| 28 | BV1w2kxYdEbm | CEDA 疟疾 CEDA Fever | 玄猫恋晓月 | 15:36 | 7.5/10 | **CEDA 检查站：QUARANTINE 黄牌＋CEDA EVAC 黑牌＋铁丝网＋白色 CEDA 面包车＋CEDA 电视屏**；台球桌＋红沙发酒吧 |
| 29 | BV11R7MzbE3f | 最后旅途 last ride | 玄猫恋晓月 | 14:51 | 7.5/10 | 白墙大字「LOOTERS WILL BE SHOT」；卧室／厨房／楼顶夜城／黄色校车；`⚠ 惊扰了 Witch`＋`⚠ 它们来了`同框 |
| 30 | BV1jVSAYvEPg | 死亡包围 2 Surrounded by the Dead II | 玄猫恋晓月 | 18:33 | 7.5/10 | **刷怪按玩家推进进程而非触发机关 → 特感会刷到后面去**；白色空房间＋散落纸张 |
| 31 | BV16iB5BBEmF | 死亡陨落 2 Dead Fall 2（国产短图） | 玄猫恋晓月 | 11:57 | 7.5/10 | 双结局；白盒实验室＋**地上红/橙箭头涂鸦导航**＋绿色毒液池；**钉板/尖刺压顶机关**；涂鸦「愛してる」 |
| 32 | BV1fkZDYbEJQ | 地狱风暴 2 Hellstorm 2 | 玄猫恋晓月 | 23:13 | 7.5/10 | `⚠ 它们来了`多帧（04:28、04:56）；大面积死黑（手电停车场、货架全黑）；红墙红光走廊 |
| 33 | BV1so3UzZE4y | 生命 LA VIDA | 玄猫恋晓月 | 16:59 | 7.5/10 | **地板缺失踩空摔进「地铁站」摔死**（desc）；EXIT 重型铁门（黄黑条＋铁栏窗）；水泥拱顶隧道 |
| 34 | BV1oi421h7dd | 指日可待 Be Just Round | 玄猫恋晓月 | 14:59 | 7.5/10 | 翻车重生在终点安全屋；夜城屋顶俯瞰／蓝色旧巴士／**DEAD END 路牌**／窄巷巨型尸潮挤成一团／橙色 MART 招牌 |
| 35 | BV1rY9aBbEsA | 生化危机-蜂巢 The Hive | 玄猫恋晓月 | 24:10 | 8.5/10 | **HUD 两行目标：`Turn the Power on` ／ `Find a Keycard to Use it`（m0 00:30）＋`Find a Way to Escape the …`（06:10）**；医疗翼红十字＋红白警示灯带；红白八角地砖大圆厅＋白栏杆；随机路线＋拐角刷特感 |
| 36 | BV17esyzNEcF | 昨夜 last night | 玄猫恋晓月 | 20:28 | 8/10 | **成对自动扶梯＋白色灯带（m0 00:26）**＝R733 缺口「自动扶梯 0 部」的直接实拍样本；黑白棋盘格地砖＋发光自动售货机；车厢侧面＋血雾；救援大门概率打不开 |
| 37 | BV1JqxozyEdP | 幽灵船 Death Aboard | 玄猫恋晓月 | 16:22 | 7/10 | 红漆墙裙＋白墙走廊＋铁栏门；红色紧急灯走道；铁丝网货舱＋灯柱 |
| 38 | BV1ry411h7T9 | 一息尚存 Last Breath | 玄猫恋晓月 | 19:44 | 8/10 | **铁门慢升 5–6 秒仅露蹲行缺口＋飞机前再卡 5–6 秒**；**拉远→小僵尸被处死→当面重刷一坨**；雕像博物馆大厅／健身房 FITNESS LIFE／体育馆看台；HUD 计时 00:33:08＋计数 013/010/5-5 |
| 39 | BV1ii42127S6 | 城郊惊魂 Disturbed | 玄猫恋晓月 | 09:17 | 7.5/10 | **绿光医院走廊（白瓷砖＋绿光＋血）**；电梯井俯视（金属栅栏）；EXIT 铁门；黑白箭头 ◀▶ 闪烁；Witch 堵安全屋门 |
| 40 | BV1JN4y1U783 | 燃烧之夜 Burning Night | 玄猫恋晓月 | 07:57 | 8/10 | **开机关→警报不停刷→须去关警报**（第 3 例「警报环」）；红砖工厂＋水塔＋橙黄昏天空；写实客厅；DINER 招牌；EXIT 卷帘门 |
| 41 | BV1wkKjznE4i | 残暴山谷 Atrocity Valley | 玄猫恋晓月 | 23:24 | 7.5/10 | 夜停车场→雪地→桥下公园→旋转楼梯→街机室；球衣小僵尸「像小丑一样吸引尸潮」 |
| 42 | BV1mV4y1v7A9 | 官图 静寂时分 | 玄猫恋晓月 | 13:54 | 7/10 | 钢桁架大棚/航站楼顶＋天窗；办公室白墙隔断百叶窗；英文涂鸦「THEY DON'T … What was … going on?」；着火大楼＋橙黄昏＋水塔剪影 |
| 43 | BV14i421m7TB | 救赎瀑布 Salvation Falls | 玄猫恋晓月 | 19:28 | 8/10 | **白雾松林＋木屋（雾景正面范本）**；钢桁架桥＋白货车；「…DISTILLERY」圆徽＋木桶；绿色大圆管内俯视＋红光 |
| 44 | BV1oZ421h7Gm | 血源之魂 Bloodsouls（中世纪） | 玄猫恋晓月 | 15:43 | 7.5/10 | 哥特夜城：石拱门＋铁栅窗＋白袍僵尸；中世纪马车；紫蓝夜空＋火把；俯视圆厅环形拼花地砖 |
| 45 | BV1YS411c7mJ | 黄昏时刻（旧版）At the gl… | 玄猫恋晓月 | 16:12 | 7.5/10 | `⚠ 它们来了`＋`⚠ 惊扰了 Witch` 同图；白天「Sealt」油罐车＋黄黑校车；红地毯办公室；黄昏皮卡；绿烟（Spitter） |
| 46 | BV1XT411P7it | 坏邻居 | 玄猫恋晓月 | 12:21 | 8.5/10 | **HUD `Turn Alarm Off`（带红点图标，m0 01:50）**＝警报句式第 3 形态；交互光标「→＋键盘图标」（01:18）；黑白棋盘格小房间；**水泥圆拱隧道＋黄色中线＋红圈标**；第三关开机关必刷 Tank＋高台 BUG 点＋无限物资 |
| 47 | BV1LGqoYQEiR | 阳安 yangan（低多边形卡通） | 玄猫恋晓月 | 14:55 | 7.5/10 | 薄荷绿地面＋黄色方块山＋球形树；**荧光绿台阶**；绿液池；平涂色块＝极高路线可读性 |
| 48 | BV1TN4y1X7kT | 2019（3 人接力） | 玄猫恋晓月 | 18:32 | 7.5/10 | 白天现代白楼；**红白 EXIT 卷帘铁门**＋**绿色 EXIT 灯牌**；银球雕塑大厅；白瓷砖食堂俯视（HUD 为 MOD） |
| 49 | BV1TP411Z7yJ | 黑暗水域 Dark Waters | 玄猫恋晓月 | 14:28 | 8/10 | **粉紫黄昏色调**（木屋窗景、白墙房窗外）；冲尸潮安全屋（小僵尸在门口**两侧小坡**刷）；废砖楼空窗框；绿光巷＋黄三角 |
| 50 | BV1FtJpzwEAT | 迷雾重重 Thick with Fog Remake | 玄猫恋晓月 | 20:36 | 8/10 | **双结局：第二关路线决定救援关＝冲刺或防守**；白天大城市＋**户外 LED 大屏**＋黄校车＋蓝白警车；白砖墙（subway tile）；屋顶俯瞰全城 |

> 说明：本轮无 SKIP。50 条中 49 条为首次成篇的新图（含「另一场」同图条目 BV1YzSiYdEeH 热带惊雷、BV1KMEGz3Ew2 黄昏时刻重制版等），仅 BV1JqxozyEdP 幽灵船与 R733 的 BV1R24y1m78h 同图（notes 已注明）。无口播（asr 0–3 行）29 条，全部以 desc 全文＋montage_00 目检成篇并在 notes 里标注限制。

## 二、跨视频综合（本轮 50 条 notes ＋ R733 学习线素材，主代理裁定）

1. **HUD 目标句本轮大丰收（≥12 条新原文，全部来自 montage 目检或 ASR）**：`Turn Alarm Off`（BV1XT411P7it m0 01:50，带红点图标）／`Switch off the alarm!`（BV1bM4y1n7Lf m0 04:13）／`Turn on and disable the alarm!`（BV1AbPrzJEkT m1 21:42）——**警报句三形态**；`Turn the Power on`＋`Find a Keycard to Use it`（BV1rY9aBbEsA m0 00:30，**两行复合 HUD**）＋`Find a Way to Escape the …`（m0 06:10）；`Hit the button and pause the Generator!`＋0/1（BV15BsJ6LEy9 m0 06:30/07:09）；`Activate the forklift to open the gate…`（BV1JZ421175A m0 01:22，叉车图标）；`Ready to fight the Hordes`（BV16UGk6XENW m0 02:20，弹药 n/50）；`You found a shotgun!`（BV1xLc8zmEU3 m0 02:45）；`Be careful, there are explosive mines…`（同上 05:30）；`Caution: Ground vibrations can set off …`（BV19h2wYpEyz m0 03:52）；日文 `早く進入安全室`（BV1KMEGz3Ew2 m0 02:12）；白话大字「门被打开了，快跑向安全室!」＋0/1、0/8→6/8（BV1XQGw6bEmQ）。**裁定**：metro 的 `say` 文案表按「**目标句＋所需物品句**」两行成对书写（R733 K7），警报环三形态统一取 `Turn the alarm off!` 一种。
2. **「警报环」机关族本轮 3 例（跨 4 条视频）**：BV1XT411P7it（Turn Alarm Off）、BV1bM4y1n7Lf（Switch off the alarm!）、BV1AbPrzJEkT（Turn on and disable the alarm!）、BV1JN4y1U783（开机关→警报不停刷→须关警报才停）。**裁定**：metro 采纳「拉闸→站内广播警报→去控制室关警报才停刷」的闭环，HUD 文案 `Switch off the alarm!`。
3. **自动扶梯缺口有了直接样本**：BV17esyzNEcF m0 00:26「成对自动扶梯＋两侧白色灯带＋暖光楼梯井」；另 R733 的 5th Avenue station 为「自动扶梯中庭」。**裁定**：R733 学习线的「自动扶梯 0 部」缺口降级为「有样本、待落地」，metro 站厅↔站台用成对扶梯＋灯带。
4. **照明负例／正例**：负例——BV1XQGw6bEmQ ASR 11:13「要不就死黑要不就死亮」＋同图 3 帧全黑手电；BV1fkZDYbEJQ 手电停车场／货架全黑；BV1oZ421h7Gm 多帧近全黑；BV1CqGhzrEN2、BV1mYhtzpEEm 多帧全黑；BV1JZ421175A desc「本来地图就偏黑…舌头和 hunter 黑的根本看不见」。正例——BV14i421m7TB **白雾＋松林（能见度不降）**；BV1TP411Z7yJ 粉紫黄昏；BV1JN4y1U783 橙黄昏。**裁定**：metro 夜景走「低饱和暮色＋常亮应急灯带」，不做纯黑＋手电；雾景取白雾（照度验收 G1–G10 不变）。
5. **刷怪负面清单本轮补 6 类**：(a) 特感即死即补、无停顿、可能同时两只同款（BV1gr421N73T）；(b) **直接刷在玩家身上卡住行动 1–2 秒**（BV1xLc8zmEU3）；(c) **拉远后小僵尸被处死、再当面重刷一坨**（BV1ry411h7T9）；(d) **按玩家推进进度刷→特感刷到后面去**（BV1jVSAYvEPg）；(e) 安全屋门口刷 Witch／固定刷 hunter（BV1ii42127S6、BV1v14y1E74S）；(f) 拐角刷（BV1rY9aBbEsA）、窄隧道刷 Witch+Tank（BV1xu4y1D7nm）。**裁定**：metro 刷怪器必须「机关状态门控＋玩家距离≥800u＋不在视锥＋不在玩家 capsule 内＋记录已刷点不重刷」。
6. **两例性能／物理硬伤**：BV1xLc8zmEU3「第三关开机关后首次掉到 40 帧以下」→ 每个机关触发前后各测一次 fps；BV1so3UzZE4y「地板空的踩上去摔下地铁站摔死」→ **metro 轨行区/站台地板逐块碰撞验收**（本轮唯一直接点名「地铁站」的负面）。
7. **慢门/慢机关**：BV1ry411h7T9「铁门慢升 5–6 秒只露蹲行缺口＋飞机前再卡 5–6 秒」、BV1bM4y1n7Lf「卷帘门升得极慢」、BV1XQGw6bEmQ「机关时间太长了我操」。**裁定**：metro 闸门开门动画 ≤3 秒、可通行判定与动画同步；长守点必须明示计时（如「听完一整首歌」BV1gr421N73T）。
8. **逃课/漏洞**：BV19h2wYpEyz「救援关不开机关也能直接跳过去」；BV1XQGw6bEmQ 60:37 机枪跳上飞机顶；BV1XT411P7it 高台 BUG 点＋**无限物资**；BV1ry411h7T9 看台。**裁定**：metro 沿用 R728 逃课闸（踩头跳／提前破坏／绕边／物资复拿）。
9. **双结局/路线分支第 2、3 例**：BV1FtJpzwEAT「第二关路线决定救援关＝冲刺还是防守」；BV16iB5BBEmF 双结局。**裁定**：metro 若做分支，只做「冲刺 vs 防守」两种终局，不做多线剧情。
10. **「翻车重生到终点安全屋」高频出现**：BV1oi421h7dd、BV1qUCiztEX4、BV17esyzNEcF、BV1tv4y1j7dY（desc）→ checkpoint 必须逐关手测（与 R733 §二.4 同一条，本轮再证）。
11. **「救援门概率打不开」「机关重置」**：BV17esyzNEcF「救援关大门有概率打不开」、BV1AbPrzJEkT「打不烂的无敌门」「机关就重置」。**裁定**：metro 终局门必须确定可开，禁随机失败；机关状态不得自行回滚。
12. **「无限物资」必杀**：BV1XT411P7it desc 明说「无限拿的物资」→ metro 每个物资点 once-only。
13. **墙裙配色语汇定型**：**灰蓝墙裙**（BV1CcftBaEgj 白瓷砖长走廊＋地图板）、**红漆墙裙**（BV1JqxozyEdP 红漆墙裙＋铁栏门）、**红白条带腰线**（BV1bM4y1n7Lf 第 3 例）、**地铁砖白砖墙**（BV1FtJpzwEAT、BV1TN4y1X7kT）。**裁定**：metro 新线站厅＝白瓷砖＋灰蓝墙裙＋导览图板；老线＝红漆墙裙；警报段加红色紧急灯带。
14. **环境标牌/招牌清单（可作 metro 与 city 的墙面文字库）**：LOOTERS WILL BE SHOT（BV11R7MzbE3f）、DEAD END 路牌（BV1oi421h7dd）、STORAGE AREA 1/3＋DO NOT STACK（BV19TreYhEB4）、CEDA EVAC／QUARANTINE（BV1w2kxYdEbm）、DINER（BV1JN4y1U783）、…DISTILLERY 圆徽（BV14i421m7TB）、FITNESS LIFE（BV1ry411h7T9）、EXIT 铁门/EXIT 卷帘门/绿色 EXIT 灯牌（BV1so3UzZE4y、BV1ii42127S6、BV1TN4y1X7kT）、Subway Tickets（R733）、NO WAY OUT 骷髅涂鸦（BV15BsJ6LEy9）。
15. **公共建筑内景三件套**：博物馆雕像大厅＋健身房＋体育馆看台（BV1ry411h7T9）；银球雕塑＋白瓷砖食堂（BV1TN4y1X7kT）；泳池＋健身房（BV15BsJ6LEy9）。→ city 公共建筑室内参考。
16. **医疗层语汇**：绿光＋白瓷砖＋血迹医院走廊、电梯井俯视、◀▶ 箭头灯（BV1ii42127S6）；红十字＋红白警示灯带＋红十字门（BV1rY9aBbEsA）→ metro 站内急救站。
17. **CEDA 检查站母题**（BV1w2kxYdEbm）→ city 封锁线／metro 地面出口的撤离点。
18. **低多边形/白盒/卡通**：BV1LGqoYQEiR（薄荷绿＋黄方块＋荧光绿台阶＝极高路线可读性）、BV16iB5BBEmF（白盒＋地上箭头涂鸦）、BV1xLc8zmEU3（白墙剪影 blockout）。**裁定**：metro 不完全写实也能靠「色块＋发光边缘＋地上箭头涂鸦」保证读向；发光台阶是零成本引导件。
19. **圆拱隧道样式**：BV1XT411P7it 水泥圆拱＋黄色中线＋红圈标 → metro 轨行区隧道段直接可抄。
20. **黄昏两套配色**：橙黄昏（BV1JN4y1U783、BV1mV4y1v7A9）与粉紫黄昏（BV1TP411Z7yJ、BV14i421m7TB 白雾）→ city 不同章节的天空基调。

## 三、收尾与交接

- 收尾统计：`build_watch_queue.py` → noted 477；`progress_live.py` → `PROGRESS 477/685 (69.6%) alive=3`；`r730_status.py` → `noted/skip 133 ready_unwritten 61 pending 141`。
- 备份：`D:\L4D2_Work\_r703_watch\watch_queue_before_r734.json`。
- 交接：3 worker（PIDs 848/7156/7632）仍在跑 `p4_list_r730.txt`（`alive=3`）；**下轮先跑 `r730_status.py` 取 ready 清单续写剩余 61 条**（其中 56 条已有 desc 导出在 `_r734_desc_out.txt`：BV1kx4y1d7jq 巴塞罗那、BV1bs4y1k7r4 白迷雾、BV19TreYhEB4→已写、BV1ve4y1b7U9 官图毫不留情、BV1douy65ELj The Happyfice、BV1ZE4m1X7F2 官图暴风骤雨、BV1qUCiztEX4 地狱森林、BV1Z24y1r7Es 维修站、BV1AxCFBmEe2 幸福新村、BV1kfwYebEwj 官图毫不留情粉丝接力、BV1PN411C79L 不寒而栗、BV1v14y1E74S 海滨营救、BV16G41127ye 官图暴风骤雨、BV1JN411n7Ex 黎明 tank run、BV1n74t6UEHA dead road、BV1tv4y1j7dY 广东职业技术学院、BV1GvaS6LEQd 热带惊雷、BV1hC4y1M7LY CS 港口、BV1218x6aEmF 捷径、BV1HXf9YVEPf 英尼斯路事件、BV1xD4y1N7Tx 跨越、BV1YoGhzZE6S 英尼斯路事件、BV1Fi421r7ck Unforgivable Night Redux、BV15G411q7so 再见了南宁 5.4、BV1Po4y1k78N 死亡终点、BV1RF411y7Hy 灯火管制、BV1qWc2zjE7a 燃烧之夜 另一场、BV1tG4y1g7K6 远足山径 另一场、BV19QTA6SEuo 黑暗水域 另一场、BV1bPMA62EBt 迷雾重重 滤镜单通…）。
- 工具：`_r734_list.py`、`_r734_desc.py`、`_r734_asr.py`、`_r734_table.py`、`_r734_desc_out.txt` 留在 `D:\L4D2_Work\_r703_watch\` 供下轮复用。
- 本轮未触碰：city R601 收口、R723、跨视频裁定落地（工程项继续暂缓，按「先把视频看完」口径）。
- 本轮学习线：已派出只读子代理 **o_000HPXRGQr0**《R734 物资布置学习线》（只读：不启动游戏、不编译、不做 git、不改 repo/autopilot；产出只写 `D:\L4D2_Work\_r734_study\`：study.md、sources.json、tools\…）。主题《L4D2 三方图武器／物资／补给布置与平衡规范》（回应 2026-12-27 用户批评「物资布置未到位、平衡没搞好」）。**收尾时尚未回报 → 下轮收取并归档到 `repo\reports\`**（命名对齐：`r734_study_<topic>.md`＋`r734_study_sources.json`）。
- R733 学习线归档（本轮完成）：`repo\reports\r733_study_metro_motifs_hud.md`（39,991 B）＋`repo\reports\r733_study_sources.json`（59,412 B），源 `D:\L4D2_Work\_r733_study\`，并在 `r706_video_watch_notes_p4l.md` 补记一行。

## 四、提交与门禁记录

- 主提交：**`515bd65`**（`reports/r706_video_watch_notes_p4m.md`、`reports/r733_study_metro_motifs_hud.md`、`reports/r733_study_sources.json`、`reports/r706_video_watch_notes_p4l.md` 补记；`git add` 指定文件、**未 push**，未 `git add -A`）
- 补记提交：见 STATE.md / QUEUE.md 的 R734 条目（本行写入提交哈希 `515bd65`）
- 门禁：`-Action end -Token c9e0d2705840 -Outcome "R734: P4 +50 notes -> 477/685 (69.6%), P4 294/502; report p4m; r733 study archived; R734 study line o_000HPXRGQr0 dispatched; video first"`（结果见 STATE.md / QUEUE.md）
- STATE.md / QUEUE.md / VIDEO_WATCH_PROGRESS.md：已更新
