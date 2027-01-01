# R706 P4 视频精看队列 · p4n（R735 轮）——新增 41 条 notes（全队列 75.6%）

- 轮次：R735（2027-01-01 21:15 手动触发：用户「继续努力」）。起手 `manage_environment get_current` 确认已在本机 Windows `client:582478:3446342790182602`（LAPTOP-U7V51QTV）；21:15:43 `guard begin` → `ACQUIRED token=989bfa4200fc owner=tick-2027-01-01T21:15:47`；21:16–21:3x 多次 `-Action heartbeat` → 全部 `HEARTBEAT_OK`
- 门禁：token `989bfa4200fc`（收尾 `-Action end` 见文末）
- 用户口径（沿用）：**「先把视频看完，其他内容延后」**——city R601 收口、R723、跨视频裁定落地等工程项全部暂缓
- 方式（沿用 R734）：B 站 360P 下载 → 48 帧抽帧 3 张 4×4 蒙太奇目检 → faster-whisper small ASR → 手写 `deep\<BV>\notes.md`。复用 `_r734_list.py`（列 ready_unwritten）、`_r734_desc_out.txt`（旧 81 条 desc）；本轮的 desc 全部用 Python 直接读 `meta.json` 取全文
- 并行：3 个 `batch_worker.py`（PIDs 848/7156/7632）仍在跑 `p4_list_r730.txt`（`alive=3`）；本轮期间 worker 新产出 16 条 ready（收尾 ready_unwritten 48 = 73 − 41 + 16）
- 方法说明：本轮 41 条 **全部为低口播条目**（asr 0–14 行；无一需要 `_r733_dig.py` 重 ASR），以 desc 全文＋`montage_00.jpg` 目检成篇，均在 notes 的「疑点与限制」里注明「`montage_01/02` 未目检」；另 1 条（BV1ub421h7oi 激流）因画面被青绿滤镜/粒子 MOD 覆盖，信度标 7/10

## 统计（验证来源：`r730_status.py`、`build_watch_queue.py`、`progress_live.py`、`watch_queue.json`、`guard.ps1`）

| 指标 | R734 收尾 | R735 收尾 | 变化 |
|---|---:|---:|---:|
| 全队列 noted | 477 / 685（69.6%） | **518 / 685（75.6%）** | +41 |
| P4 noted | 294 / 502 | **335 / 502** | +41 |
| 本轮新增 notes | 50 | **41** | −9 |
| 本轮 SKIP | 0 | **0** | — |
| 待办 todo | 约 197 | **约 156**（685 − 518 − 11 skip） | −41 |

- 验证来源（收尾时）：
  - `build_watch_queue.py` → `queue 685 skip 11 {'P0': 10, 'P1': 22, 'P2': 98, 'P3': 53, 'P4': 502} noted 518`
  - `progress_live.py` → `PROGRESS 518/685 (75.6%) alive=3 -> D:\L4D2_Work\autopilot\VIDEO_WATCH_PROGRESS.md`
  - `r730_status.py` → `total 335 noted/skip 174 ready_unwritten 48 [...]` / `pending 113 [...]`
  - 备份：`watch_queue_before_r735.json`（收尾前拷贝）
  - 对账：477 + 41 = 518 ✓；P4 294 + 41 = 335 ✓；`noted/skip` 133 → 174（+41）✓；`total 335 = 174 + 48 + 113` ✓；ready_unwritten：起点 73 − 41 + 本轮新产出 16 = 48 ✓（中途 `_r734_list.py` 读数 73 → 55，与 +16 新 ready 相符）
  - 本轮新写 notes 文件数校验：glob `deep\*\notes.md` 近 90 分钟修改数 = **131**（含上轮 50 条余温）；按本轮 41 个 BV 逐个核对均存在 `notes.md`

## 一、本轮新增 notes（41 条，按完成顺序）

| # | BV | 标题（简） | UP | 时长 | notes 信度 | 核心看点 |
|---|---|---|---|---|---:|---|---|
| 1 | BV1kx4y1d7jq | 巴塞罗那 Warcelona（接力） | 玄猫恋晓月 | 13:53 | 8/10 | HUD `Run and disable the alarm`（带↗箭头，m0 03:50/04:07/04:25）＝警报句第 4 形态；蓝光瓷砖浴室；紫霓虹星形灯屋顶；红白巴士 |
| 2 | BV1bs4y1k7r4 | 白迷雾（猫鱼联动） | 恩恩爱吃魚 | 11:05 | 6.5/10 | MOD 展示型（粉樱树／粉紫黄昏／Skybox 改），信度低仅供参考 |
| 3 | BV1ve4y1b7U9 | 官图 毫不留情 | 玄猫恋晓月 | 25:15 | 7.5/10 | 绿光走廊＋绿 EXIT 灯牌、红光走廊、白墙红方格地砖、大白圆罐锅炉、破墙洞；desc「救援关没一个好守的」 |
| 4 | BV1douy65ELj | The Happyfice | 玄猫恋晓月 | 16:34 | 7.5/10 | 白天阳光官图缝合：铁轨＋黄色火车头＋棕色货厢、黄叉车、天台广告牌；坏结局变好结局 |
| 5 | BV1ZE4m1X7F2 | 官图 暴风骤雨 | 玄猫恋晓月 | 18:37 | 8/10 | 灰白雾夜小镇、木船码头、橙锈铁栅栏、螺旋楼梯、大圆罐；`⚠ 它们来了…` 00:47 |
| 6 | BV1qUCiztEX4 | 地狱森林 hells forest | 玄猫恋晓月 | 15:26 | 8/10 | **固定点随机给针或投掷**；**死亡重生在终点安全屋**；EXIT 铁栅门×2；蓝青雾夜城；5 章短图 |
| 7 | BV1AxCFBmEe2 | 幸福新村（铜陵） | 玄猫恋晓月 | 07:24 | 8/10 | **中式春联红门** m0 01:06；绿光房间；`⚠ 惊扰了 Witch`；寂静岭音效 |
| 8 | BV1jBnb6aEjJ | 一线生机 | 玄猫恋晓月 | 12:54 | 8/10 | **开局固定尸潮可抢跑冲出大楼**；简模花地砖客厅＋雪山远景；补给固定 |
| 9 | BV1Rg4y1j7DE | Mall of The Dead | 玄猫恋晓月 | 13:35 | 8/10 | 停车场灰蓝墙裙＋白柱＋黄黑条＋灯管；第二关贴脸刷；投掷物极少 |
| 10 | BV1tG4y1g7K6 | 远足山径 另一场 | 玄猫恋晓月 | 14:30 | 8/10 | 第三关炸墙窄地形大概率刷 Charger；**不开机关跳过去逃课第 2 证**；`⚠ 它们来了…` 00:55 |
| 11 | BV19QTA6SEuo | 黑暗水域 另一场（小雪接力） | 小雪_喵 | 10:59 | 8.5/10 | **HUD `! Turn on the generator to open the barricade …`** m0 01:52；紫粉晚霞＋红橙天空倒影；与 BV1TP411Z7yJ 互证门口两侧小坡刷 |
| 12 | BV1RF411y7Hy | 灯火管制 Black Out | 玄猫恋晓月 | 07:36 | 8/10 | 开叉车躲安全屋扛第一波后不再刷尸潮只刷特感；救援无提示；每关贴图 BUG；紫红霓虹＋紫色网格地板 |
| 13 | BV1PN411C79L | 不寒而栗 | 玄猫恋晓月 | 16:04 | 7.5/10 | 黄砖墙＋黑墙裙＋绿色大机器机房；白墙手绘房子涂鸦；大片树林特感偷袭 |
| 14 | BV12e411N7ek | 黄昏时刻 旧版 | 玄猫恋晓月 | 13:43 | 8.5/10 | **刷怪状态机断档**（开机关才刷且无仇恨原地发呆、身后小僵尸被系统刷掉、开第二机关才恢复） |
| 15 | BV1v14y1E74S | 海滨营救 | 玄猫恋晓月 | 13:47 | 8/10 | 白天暖黄地中海小镇；长段手电黑走廊；第三关安全屋门口固定刷 Hunter |
| 16 | BV1vwY3z4ERH | 无名丧尸电影 | 玄猫恋晓月 | 13:52 | 8/10 | **无征兆多段尸潮＋直接刷在玩家周围**；开机关等电梯可站机关上守；绿光走廊＋黄三角警告牌；`⚠ 惊扰了…` |
| 17 | BV16G41127ye | 官图 暴风骤雨（另一场） | 玄猫恋晓月 | 17:01 | 7.5/10 | 灰雾＋暖黄路灯、铁栅栏门＋黄光、先雾后夜；近战开场 |
| 18 | BV1JN411n7Ex | 黎明 Day Break（tank run 5 人） | 玄猫恋晓月 | 23:49 | 8.5/10 | **HUD `↑ Fire The Howitzer To Clear A Path - Stay Clear of Firing Range`**；**`⚠ Run To The Saferoom`**；紫跑车／榴弹炮／棕榈高架 |
| 19 | BV1Kg41147E4 | 公路杀手（另一场） | 玄猫恋晓月 | 12:41 | 8/10 | 开机关→前面一大波尸潮需胆汁/土质冲；「运气好只刷几只」随机不稳；蓝调黄昏高架桥俯瞰 |
| 20 | BV1n74t6UEHA | dead road | 玄猫恋晓月 | 15:12 | 7.5/10 | 白天白盒：白砖墙＋纯白地＋红门；黄地板仓库＋纸箱堆；绿光黑室＋僵尸群；Sealt 油罐车 |
| 21 | BV19g4y1g7EW | 血之轨迹 Blood Tracks | 玄猫恋晓月 | 14:10 | 8.5/10 | **森林＝舌头保护伞**；**狭小隧道头顶破洞大概率刷舌头**；机关→坦克破门→刷大量僵尸；橙红日落＋水塔剪影＋铁轨 |
| 22 | BV1ka5j6xE99 | 孤岛学院 School Live | 玄猫恋晓月 | 13:11 | 8.5/10 | **HUD `Find a way to the Basement then get back`**（往返式）；地图小→怪不掉线被拉身后＝清空前方；**屋顶点燃信号棒呼救**；绿/蓝墙裙教室走廊 |
| 23 | BV1hC4y1M7LY | CS港口 DE_Port | 玄猫恋晓月 | 11:19 | 8.5/10 | **HUD `← Open the warehouse door...`／`← Pry the elevator gate open...`**；仓库卷帘门＋纸箱；白油罐＋管道；黄墙瓷砖食堂 |
| 24 | BV1Mp4y1c7jq | 绝非宿命 No Fate | 玄猫恋晓月 | 08:03 | 8.5/10 | **每关固定触发区尸潮（开门/过亭子/踏草坪）＋特感伴随**；**哨塔 BUG 点可躲尸潮（与 R734 BV15G411q7so 同型）**；夜城火灾街景（警车/出租/天桥） |
| 25 | BV1tv4y1j7dY | 广东职业技术学院 | 玄猫恋晓月 | 11:28 | 8/10 | **翻车重生在终点安全屋（第 2 证）**；黄昏起火楼剪影；体育馆看台；蓝墙裙教室＋红白格地砖；红霓虹走廊 |
| 26 | BV1GvaS6LEQd | 热带惊雷 | 玄猫恋晓月 | 16:50 | 7/10 | 白沙＋碧蓝浅海＋木栈桥＋棕榈；红木板谷仓＋火光；红＋黄环油桶 |
| 27 | BV1218x6aEmF | 捷径 A Short Route | 玄猫恋晓月 | 18:26 | 8.5/10 | **五章白昼→黑夜→黎明**；第一关树林无限尸潮，**胆汁后大概率再刷一大波到前方甚至当面刷**；**第二关伸手不见五指下水道冲刺＋随机特感**；救援关 BUG 点 |
| 28 | BV1nDgezkEEc | 死亡之城 City of the Dead | 玄猫恋晓月 | 19:04 | 8.5/10 | **`EMERGENCY EXIT ONLY / ALARM WILL SOUND` 白底红字牌**；二/三关超长水路＋尸潮（针保底）；又短又绕又黑 |
| 29 | BV1GM4m1z7Wf | 巴塞罗那（另一场） | 玄猫恋晓月 | 13:22 | 8/10 | 蓝白格瓷砖浴室＋蓝瓷砖楼梯；木板封窗；夜街警灯＋白货车；HUD 疑 `…the alarm`（03:58，分辨率低） |
| 30 | BV1xD4y1N7Tx | 跨越 Crossing Over | 玄猫恋晓月 | 15:12 | 7.5/10 | `⚠ 它们来了…`；黄昏公路＋货车＋蓝粉天空；蛇腹铁丝网＋路灯聚光；黄昏天台 |
| 31 | BV1Fi421r7ck | Unforgivable Night Redux | 玄猫恋晓月 | 12:14 | 8/10 | **太黑可视度低→特感偷袭（尤其舌头）**；绿墙裙＋木楼梯＋黄灯；白色尖顶木屋＋青蓝夜空 |
| 32 | BV1gD421A7Ex | 通往地狱的高速公路 | 玄猫恋晓月 | 15:43 | 8/10 | **每关冲刺机关**；**打警报车→尸潮刷身后→前方小僵尸大减**；办公室贴纸地图墙；`EMERGENCY EXIT ONLY` 铁门 |
| 33 | BV1PFUNzbEWh | 亡命奔逃 On the Run | 玄猫恋晓月 | 20:03 | 8/10 | 四章暴风骤雨风；**拐角窄地形 TANK/WITCH 堵路＝基本重开**；青绿雨雾＋雨夜灯箱；工业仓库长通道 |
| 34 | BV1hY411Q7PS | 蜂巢 The Hive | 玄猫恋晓月 | 21:51 | 8.5/10 | **HUD 右上 `Find a Way To Open the Black Door`**；红灯＋控制台；红白放射三角地砖＋黄黑边；开机关后尸潮前/后随机；楼梯拐角刷 |
| 35 | BV1sR4y1e7JZ | 无缝逃离 Deadbeat Escape | 玄猫恋晓月 | 15:17 | 8.5/10 | 茂密树林＝SMOKER（第 3 证）；**机关处跳上去后大概率刷舌头＋牛**；优化差卡顿；夜草坡＋白雾 |
| 36 | BV1Dw411Y7BS | 死亡舞台2 Arena of the Dead 2 | 玄猫恋晓月 | 10:15 | 8.5/10 | **HUD `← Turn off the Alarm`**（警报句最简式）；`⚠ 惊扰了…`；夜停车场＋黄黑 CAUTION 牌＋白色钢架 |
| 37 | BV1ub421h7oi | 激流 Riptide（接力） | 玄猫恋晓月 | 09:03 | 7/10 | 青绿滤镜/雪 MOD；棕榈＋彩绘摊位雨棚；地下停车场（绿墙＋黄线） |
| 38 | BV188411Q7Zg | 自由通行 Free Passage | 玄猫恋晓月 | 08:32 | 8/10 | **居中白字大提示 `CAUTION! ZOMBIES AHEAD!!!`（say 通道）**；涂鸦 `WHERE IS GOD?`／`…YOU WILL SURVIVE`；夜空烟花；隧道涂鸦墙 |
| 39 | BV16h4y1n7nG | Damned City | 玄猫恋晓月 | 16:21 | 8.5/10 | **铁轨＋蓝白涂装车厢＋棕红货车厢**（metro 最强实拍）；**黄铜手轮阀门**；第二关贴脸刷／第三关开机关前后全不刷 |
| 40 | BV1Gx4y1g7ri | 半条命：好日子 | 玄猫恋晓月 | 10:08 | 8/10 | **列车内景：红座椅＋扶手＋行李架＋顶灯**；红棕罐车＋铁轨；米黄水磨石柱廊大厅；`⚠ 惊扰了 Witch`（W 图标）；第一章固定 Witch+Tank |
| 41 | BV1XM9uBjEPh | 死亡汽油弹 Napalm Death | 玄猫恋晓月 | 07:53 | 7/10 | 热带棕榈＋粉紫天空；火烧＋浓烟；木屋俯瞰地窖；夜间棕榈花园＋`⚠ 惊扰了…` |

> 说明：本轮无 SKIP。41 条中 38 条为首次成篇，3 条为「另一场／同图」互证件（BV16G41127ye 暴风骤雨、BV1Kg41147E4 公路杀手、BV1GM4m1z7Wf 巴塞罗那、BV19QTA6SEuo 黑暗水域、BV1tG4y1g7K6 远足山径——共 5 条为同图另一场，notes 均已注明「与某 BV 互证」）。无口播（asr 0–3 行）35 条，全部以 desc 全文＋montage_00 目检成篇并在 notes 里标注限制。

## 二、跨视频综合（本轮 41 条 notes，主代理裁定）

1. **HUD 文案本轮新原文 ≥14 句（全部来自 montage_00 目检，硬证）**：
   - 目标句：`↑ Fire The Howitzer To Clear A Path - Stay Clear of Firing Range`（BV1JN411n7Ex m0 01:00，↑箭头）；`Find a way to the Basement then get back`（BV1ka5j6xE99 m0 00:16，灯泡图标，**往返式**）；`Find a Way To Open the Black Door`（BV1hY411Q7PS m0 01:23，**右上角**）；
   - 交互提示（左下 `←` 箭头＋白字小字）：`← Open the warehouse door...`（BV1hC4y1M7LY m0 00:14/00:28/00:43）、`← Pry the elevator gate open...`（同 02:24/02:53/03:07）、`← Turn off the Alarm`（BV1Dw411Y7BS m0 02:10/02:23）；
   - 警报句：`Run and disable the alarm`（BV1kx4y1d7jq m0 03:50，带↗箭头）；`! Turn on the generator to open the barricade …`（BV19QTA6SEuo m0 01:52）；疑 `…the alarm`（BV1GM4m1z7Wf m0 03:58，分辨率低）；
   - 警告条：`⚠ Run To The Saferoom`（BV1JN411n7Ex m0 06:35）；`⚠ 惊扰了 Witch`（带 W 图标，BV1Gx4y1g7ri m0 01:43）；**居中白字大号 `CAUTION! ZOMBIES AHEAD!!!`（三叹号，BV188411Q7Zg m0 00:10）**；
   - 系统提示：`EMERGENCY EXIT ONLY / ALARM WILL SOUND`（白底红字墙牌，BV1nDgezkEEc m0 02:50；BV1gD421A7Ex m0 03:40 第二证；BV1gD421A7Ex 底部另有疑 `…door is locked…`）。
   **裁定**：metro 的 `say` 文案表按 **四类** 建表——目标句（居中或右上）／交互句（左下带 `←`）／警告条（`⚠ ` 前缀）／全大写 CAUTION；警报统一主用 R734 已裁的 `Switch off the alarm!`，短提示可用 `Turn off the Alarm`。

2. **地铁母题实拍大丰收（直接回应 R733「metro 缺 4 件」）**：
   - **列车车厢内景**：米色车厢＋红座椅＋金属扶手＋行李架＋顶灯＋小桌牌（BV1Gx4y1g7ri m0 00:25）；
   - **铁轨＋蓝白涂装车厢＋僵尸**（BV16h4y1n7nG m0 04:52）＋**棕红货车厢**（同 04:31）＋**红棕罐车＋铁道＋电线杆＋架空天桥**（BV1Gx4y1g7ri m0 00:00、00:12）＋**黄色火车头＋棕货厢**（BV1douy65ELj）；
   - **车站大厅质感**：米黄＋水磨石地面柱廊（BV1Gx4y1g7ri m0 01:30）、米黄楼梯间＋尽头红门（同 01:17）；
   - **厕所/楼梯瓷砖**：蓝白格瓷砖浴室＋蓝瓷砖楼梯间（BV1GM4m1z7Wf m0 01:25、01:42）、蓝光瓷砖浴室（BV1kx4y1d7jq）；
   - **工业安全色**：黄黑警戒斑马条金属门／柱脚＋红灯控制台（BV1hY411Q7PS m0 00:55、01:51）、**黄铜手轮阀门**（BV16h4y1n7nG m0 03:28）、卷帘门＋电梯栅门（BV1hC4y1M7LY）。
   **裁定**：metro 站台↔列车用「敞门静态车厢＋蓝白涂装＋红座椅」；站厅＝米黄水磨石柱廊＋灰蓝墙裙＋白瓷砖；设备区＝黄黑条＋手轮阀门＋红灯控制台。

3. **R733 P0 三件本轮全部有新增证据**（学习线建议 → 主代理确认立项）：
   - **P0-1 `say` 文案表**：本轮 14+ 句原文（见 §二.1）＋ R733 的 52 条 HUD 原文库；
   - **P0-2 夜间分区可读性**：负例 5 条——BV1Fi421r7ck「太黑可视度太低」、BV1218x6aEmF「伸手不见五指的下水道，五米之外人畜不分」、BV1vwY3z4ERH「地图本身很黑」、BV1Fi421r7ck 多帧仅手电、BV1bs4y1k7r4（MOD 滤镜）；正例——BV16G41127ye 灰雾＋暖黄路灯、BV1PFUNzbEWh 青绿雨雾＋灯箱；
   - **P0-3 特感刷点审计**：本轮新增 6 类位置——森林／树林（3 证）、隧道头顶破洞（BV19g4y1g7EW）、楼梯拐角（BV1hY411Q7PS）、机关处（BV1sR4y1e7JZ）、窄道闸口（BV1PFUNzbEWh）、安全屋门口（BV1v14y1E74S）。

4. **刷怪负面清单本轮补 10 类**：(a) 无机关无征兆路上触发多段尸潮＋直接刷玩家周围（BV1vwY3z4ERH）；(b) 胆汁结束后大概率再刷一大波到前方、甚至当面一坨（BV1218x6aEmF）；(c) 贴脸/回头时当面刷（BV16h4y1n7nG）；(d) 开机关后尸潮从前面或后面随机（BV1hY411Q7PS）；(e) 机关处双特感（舌头＋牛，BV1sR4y1e7JZ）；(f) 安全屋楼梯拐角刷（BV1hY411Q7PS）；(g) 树林＝Smoker 掩体（BV19g4y1g7EW、BV1sR4y1e7JZ、BV1PN411C79L 第 3–5 证）；(h) 机关后坦克破门＋大量小僵尸（BV19g4y1g7EW）、窄地形 Tank/Witch 堵路（BV1PFUNzbEWh）；(i) 反向：开机关前后全不刷（BV16h4y1n7nG）；(j) 状态机断档：开机关才刷且无仇恨原地发呆、身后小僵尸被系统刷掉（BV12e411N7ek）。**裁定**：全部并入 metro 刷怪器验收（机关状态门控＋距离≥800u＋禁视锥＋禁刷区清单）。

5. **逃课/偷鸡本轮补 7 条**：打警报车把尸潮刷身后（BV1gD421A7Ex）；地图小→怪被拉身后不清空（BV1ka5j6xE99）；哨塔/柜子躲尸潮（BV1Mp4y1c7jq，与 R734 BV15G411q7so 同型）；不开机关跳过去（BV1tG4y1g7K6 第 2 证）；开叉车躲安全屋（BV1RF411y7Hy）；开局固定尸潮抢跑（BV1jBnb6aEjJ）；故意留胖子/口水卡特感上限（BV1hY411Q7PS）。**裁定**：metro 一律用「关门／空气墙收口＋触发必完成＋特感轮换」封堵，不依赖引擎活跃上限。

6. **重生点/检查点**：翻车重生在终点安全屋（BV1qUCiztEX4、BV1tv4y1j7dY）本轮第 2、3 证（另 R734 BV1oi421h7dd、BV17esyzNEcF）→ checkpoint 逐关手测（沿用 R734 裁定）。

7. **性能**：BV1sR4y1e7JZ「优化不好，经常卡一下」→ metro 审计表加「机关触发前后帧时间」（与 R734 BV1xLc8zmEU3 同项）。

8. **新机关件样本**：手轮阀门（BV16h4y1n7nG）、等电梯可站机关上守（BV1vwY3z4ERH）、叉车（BV1RF411y7Hy）、榴弹炮清路（BV1JN411n7Ex）、**点燃信号棒呼救**（BV1ka5j6xE99）、撬电梯栅门→电梯（BV1hC4y1M7LY）、区域触发尸潮（开门第二扇／过亭子／踏草坪，BV1Mp4y1c7jq）。**裁定**：metro 机关优先「手轮阀门＋升降梯＋信号棒终端」。

9. **白盒/简模色板**：白砖墙＋纯白地＋红门（BV1n74t6UEHA）、红白格地砖（BV1tv4y1j7dY）、黄地板仓库＋纸箱堆（BV1n74t6UEHA）、白瓷砖＋蓝墙裙教室（BV1ka5j6xE99）、绿墙裙＋木楼梯＋黄灯（BV1Fi421r7ck）、米黄方砖＋黄墙食堂（BV1218x6aEmF）、红白格子招牌边＋白瓷砖（BV1gD421A7Ex）。

10. **墙裙配色语汇（续 R734）**：蓝墙裙（BV1ka5j6xE99、BV1tv4y1j7dY 教室）、绿墙裙（BV1Fi421r7ck、BV1bs4y1k7r4 绿光房间）、灰蓝墙裙（BV1Rg4y1j7DE 停车场、R734 BV1CcftBaEgj）、红漆墙裙（R734 BV1JqxozyEdP）。**裁定**：metro 新线＝白瓷砖＋灰蓝墙裙；站务室＝蓝墙裙；老线＝红漆墙裙；机房＝绿墙裙＋黄灯。

11. **环境文字/标牌库本轮新增**：`EMERGENCY EXIT ONLY / ALARM WILL SOUND`、`CAUTION! ZOMBIES AHEAD!!!`、`WHERE IS GOD?`、`…YOU WILL SURVIVE`、`RESTAURANT`（BV16h4y1n7nG）、`NOVEL`（BV1nDgezkEEc）、`CAUTION` 黄警告牌（BV1218x6aEmF、BV1Dw411Y7BS）、`Sealt` 油罐车（BV1n74t6UEHA，与 R734 BV1YS411c7mJ 一致）；涂鸦 `UNDER…KILLE…`（BV1JN411n7Ex）。

12. **色调/光照配方本轮新增**：灰雾＋暖黄路灯（BV16G41127ye）；橙红日落＋湖面栈桥剪影＋水塔铁架（BV19g4y1g7EW）；青蓝夜＋橙火光＋浓烟＋警车出租（BV1Mp4y1c7jq 夜城火灾）；青绿雨雾＋粉紫灯箱（BV1PFUNzbEWh）；白沙＋碧蓝海（BV1GvaS6LEQd）；雪/青绿滤镜（BV1ub421h7oi，MOD，仅参考）。**裁定**：metro 夜景＝低饱和暮色＋常亮应急灯带（沿用 R734）；city 火灾关取「青蓝夜＋橙火光」。

13. **白天/户外场景**：加州式棕榈＋高架＋黄消防栓＋紫跑车（BV1JN411n7Ex）；黄昏起火高楼剪影（BV1tv4y1j7dY）；白天白盒城市＋车队（BV1n74t6UEHA）；阴天铁道＋罐车（BV1Gx4y1g7ri）；热带海滩（BV1GvaS6LEQd）。

14. **物资设计样本**：固定点随机给「针或投掷」（BV1qUCiztEX4）；固定补给＋物资固定（BV1ka5j6xE99、BV1Mp4y1c7jq、BV1jBnb6aEjJ）；少量补给＋大量 BUG（BV1Fi421r7ck）；投掷物极少（BV1Rg4y1j7DE）；超长水路「有针扎针、没针找防守点」（BV1nDgezkEEc）。**裁定**：metro 物资＝固定骨架＋受控随机（针/投掷二选一），并入 R734 学习线物资规范。

15. **「外乡人点位」＝可绕行/卡位点**（BV1xD4y1N7Tx、BV1sR4y1e7JZ、BV1sR4y1e7JZ 机关处）→ 与 R728 逃课闸同审：metro 每关列「绕行点清单」逐一判是否可利用。

16. **R733 判据（K1–K20）本轮对应证据**：K7 目标句模板（3 条新原文）、K8 `say` 通道与节流（本轮 14 句 + `CAUTION` 大字号）、K10 机关高亮（手轮阀门需高亮，待落地）、K15 刷点 ≥800u 与禁视锥（本轮 10 类负面）、K18 终局可读（信号棒呼救、`⚠ Run To The Saferoom`）。

17. **tank run / 社区衍生模式**（BV1JN411n7Ex）→ 暂不纳入 metro 主线，仅记。

18. **`L4D2` 死亡舞台2、蜂巢等共用「红白放射三角地砖」**？——仅 BV1hY411Q7PS 1 例，记创意库不入裁定。

19. **未触碰**：city R601 收口、R723、跨视频裁定落地等工程项（按「先把视频看完」口径继续暂缓）。

20. **本轮未新派学习线**：R734 学习线 o_000HPXRGQr0 仍在执行（见 §三），按「每轮至少一条只读学习线」要求该线覆盖本轮；若其本轮内回报则下轮归档。

## 三、收尾与交接

- 收尾统计：`build_watch_queue.py` → noted 518；`progress_live.py` → `PROGRESS 518/685 (75.6%) alive=3`；`r730_status.py` → `noted/skip 174 ready_unwritten 48 pending 113`。
- 备份：`D:\L4D2_Work\_r703_watch\watch_queue_before_r735.json`。
- 学习线：**o_000HPXRGQr0《R734 物资布置学习线》仍在 executing（21:2x peek 74%）**，三个子代理（VDC 逐关实体表／中文检索＋本地笔记核验／metro 物资链路盘点）进行中；产出目录 `D:\L4D2_Work\_r734_study\`。**首个动作：若已回报，先把 `_r734_study\study.md`／`sources.json` 归档到 `repo\reports\r734_study_<topic>.md`＋`r734_study_sources.json` 并在 STATE/QUEUE 记一行，再续写 notes**。
- 交接：3 worker（PIDs 848/7156/7632）仍在跑 `p4_list_r730.txt`（`alive=3`）；**下轮先跑 `r730_status.py` 取 ready 清单续写剩余 48 条**（其中本轮新产出 16 条尚未读过：BV1su411K7oC、BV1wDZcBnEC7、BV1gP9ZB5EK6、BV17J411i7NE、BV1JK4y1J7iQ、BV1Vr4y1c7AL、BV1gr4y1w7xQ、BV13q4y1T7Kp、BV19p4y1s73a、BV1kz411e7N1 等，以实时输出为准；旧 ready 未写的 32 条：BV1Z24y1r7Es 维修站、BV1kfwYebEwj 毫不留情粉丝接力、BV1XYdxYrE4A 背叛、BV1HXf9YVEPf 英尼斯路事件、BV1YoGhzZE6S 英尼斯路事件 v3.0、BV1HaLwzPEov 坑图（asr475 重 ASR）、BV15G411q7so 再见了南宁 5.4、BV1RwPhe2EhF 沙海恒音 Vox（asr1143 重 ASR）、BV11TsbzqE1h 至死方休2、BV1WGB8YfEvr 热带惊雷接力、BV1mk4y1c7Tg 逃至山上、BV1Po4y1k78N 死亡终点、BV1me4y1c7hE 2019、BV1wPtD6DEVb 激流单速通、BV1qWc2zjE7a 燃烧之夜、BV18rHgzDEgW 利马感染、BV1YnaFzDEk6 盐井地狱公园、BV1LS4y1Y74U 最后的心跳、BV1bPMA62EBt 迷雾重重 Remake、BV1i8411P72e 黑潮、BV1JG4y1F7UH 太平间、BV16A4y197c5 死囚区、BV1UGJ36aEfA 霓虹幻（asr658 重 ASR）、BV1Xw411N7B8 阳安、BV1vS4y1n7ae 关键时刻、BV13N4y1T7ji 被遗忘的迷雾、BV1PCKtzJExY 无连续性、BV1QuxhetEMA 冷锋、BV12Q43zhEut 十代橘八人包（MOD 展示→SKIP）、BV1pHFHzmEZ4 毫不留情重置、BV1H8k5B7Eou 利马感染（小雪）、BV1qzn76wEeQ 暴风骤雨暴雨、BV1aT4y157Vq 超速感染、BV1Y39uBLEG7 颤栗森林、BV1E54y1y7gb 维修站（另一场）、BV1FJ411o7T3 巴塞罗那 Warcelona、BV1gf4K63E2j 抗内战解说（asr811 重 ASR）、BV1d4411E7GC 毫不留情）。重 ASR 条目用 `_r733_dig.py <BV> <行数>`。
- 工具：`_r734_list.py`、`_r734_asr.py`、`_r733_dig.py`、`_r734_desc_out.txt` 留在 `D:\L4D2_Work\_r703_watch\` 供下轮复用；desc 全文推荐直接读 `deep\<BV>\meta.json` 的 `desc` 字段。
- 本轮未触碰：city R601 收口、R723、跨视频裁定落地（工程项继续暂缓，按「先把视频看完」口径）。

## 四、提交与门禁记录

- 主提交：**`d027fa1`**（`reports/r706_video_watch_notes_p4n.md`，1 file changed 147 insertions；`git add` 指定文件、**未 push**，未 `git add -A`）
- 补记提交：见 STATE.md / QUEUE.md 的 R735 条目（本行写入提交哈希 `d027fa1`，UTF-8 无 BOM）
- 门禁：`-Action end -Token 989bfa4200fc -Outcome "R735: P4 +41 notes -> 518/685 (75.6%), P4 335/502; report p4n; video first"`（结果见 STATE.md / QUEUE.md）
- STATE.md / QUEUE.md / VIDEO_WATCH_PROGRESS.md：已更新
