# R517 语料：B站 Top200 三方图索引（只读快照，不下载）

> 快照时间：2026-12-11。来源：B站专栏《求生之路2全三方图Top200 非官方地图推荐/入门（2026-12-10更新）》，作者「野鹤穿竹林_」，编辑于 2026-12-10 20:39，收录于文集共 9 篇。
> 链接：https://bili2233.cn/fitWJzv （短链，跳转到专栏页）。
> **纪律：本文只做索引与选片依据，不下载任何地图包。**

---

## 1. 为什么不下载（用户判断 + 实测）

用户判断：地图太多，内存空间不足，改用单通视频学习。实测支持这个判断，但**卡的是内存不是硬盘**：

| 项 | 实测 | 含义 |
|---|---|---|
| 内存 | 总 **15.6 GB**，空闲 **4.9 GB** | 加载 200 张图的 addons 会直接把内存打穿；编译期 vbsp/vvis/vrad 也是内存大户 |
| C 盘 | 空闲 **185.0 GB** | 装得下视频/截图 |
| D 盘 | 空闲 **142.8 GB** | 装得下工程；但按单图 200–800 MB 估，200 张约 **40–160 GB**，D 盘会被挤到临界 |

（磁盘与内存数字来源：本机 `Get-PSDrive` / `Win32_OperatingSystem` 实测，2026-12-11。）

结论：**视频可以存，地图包不下载**。这与 R517 的"语料审计"路线一致——学习对象从"能跑的 VPK"改成"能在视频里看见的路段"。

---

## 2. 这篇专栏的结构（作者口径）

- 分级：**3 级**（神级 / 顶级 / 高级）× **4 类**（末世 / 风景 / 创意 / 官图 like），同级同类不分先后。
- 另有：挑战模式、僵尸逃跑（可通关生存图）、坑图。
- 标注：高难图蓝色、灌油图橙色、国产图加 `[CN]`。
- 作者自称共 **200 张**（标题口径）。**本文没有逐条数满 200**，只按原文照录，不强行切分。

作者的评价标准里，有 4 条可以直接拿来当我们的设计判据（原文要点）：注重建筑/灯光/纹理/导航/音效/丧尸分布/资源分布；有复杂大规模关卡与震撼场景；关卡衔接自然、叙事合理；线性设计、无解谜、难度递进考基本功。

---

## 3. 我们的池子已经覆盖多少（可核口径）

- 现有池：`reports\r494_assets\bili_map_pool.json`，**795 条**视频记录（字段含 `bv / map / title / up / duration / solo / clarity / tier`）。
- 探针：从本文摘出 **202 个英文图名**逐个做归一化子串匹配。
- 结果：**命中 39 个**（每命中一个至少 1 条视频，最多的 `Dam It` 3 条）。
- **口径警告**：子串匹配会误配近名图。已知误配样例：探针 `Taiyuan` 命中的是 `Taiyuan Subway（太原地铁站）`，而本文列的是 `[CN]太原迎泽 Taiyuan Yingze`，**不是同一张图**。所以 39 是上限值，真实覆盖要人工复核后打折。
- 反向发现：池子里有 Top200 **没有收录**的地铁图 `Taiyuan Subway（太原地铁站）`——正是我们五类里最缺的 metro 类，比 Top200 更有用。

---

## 4. 五类候选短名单（按图名语义初筛，未逐一核实）

> 说明：这是**按名字和作者分类做的初筛**，不是看完视频后的结论。"已有视频"列是第 3 节子串匹配的结果，同样待复核。

### 4.1 highrise（城市高楼 / 垂直）

| 图 | 作者分类 | 为什么像 | 已有视频 |
|---|---|---|---|
| 喋血蜃楼 Diescraper Redux | 神级官like | 摩天楼垂直逃生，系列正统 | 未见 |
| 死亡之城 City of the Dead | 顶级官like | 城市街区 + 楼群 | 1（"逻辑城市2"） |
| 停电地下室 Blackout Basement | 高级官like | 地下/半地下空间，明度极低 | 未见 |
| 霓虹世界 Neon Prime 2069 | 顶级创意 | 赛博高楼，材质/灯光密度极端 | 未见 |
| 地狱城市 Inferno City | 顶级官like | 城市火场 | 1 |
| 学园孤岛 SchoolLive! | 高级创意 | 校园楼群，室内多层 | 未见 |

### 4.2 island（海岛 / 水岸）

| 图 | 作者分类 | 为什么像 | 已有视频 |
|---|---|---|---|
| 暗影摩西岛 Shadow Moses Island | 高级末世 | 岛 + 工业设施，水岸线明确 | 未见 |
| 幽灵船2 Death Aboard 2 | 顶级风景 | 船体 + 码头，甲板/舷侧结构 | 2 |
| 泰坦尼克号 RMS Titanic | 高级风景 | 巨轮内部 + 甲板，室内外切换 | 未见 |
| 赤潮 Red Tide | 高级风景 | 池内标注"都市·海岛风情" | 1 |
| 狂潮珠江 Pearl River Rage | 高级风景 | 江岸城市，水岸高差 | 未见 |
| 佩萨罗 Pesaro | 顶级风景 | 地中海海滨小镇，巷弄到海岸 | 未见 |

### 4.3 maze（迷宫 / 室内绕行）

| 图 | 作者分类 | 为什么像 | 已有视频 |
|---|---|---|---|
| 地狱迷宫 Labirinferno | 高级末世 | 名字即迷宫，绕行密度高 | 未见 |
| 死亡厕所迷宫 Death Toilet Maze | 坑图 | 纯迷宫，可作为"反例/下限" | 未见 |
| 74区：幸存者行军 Sector-74 | 坑图 | 长距离行军式绕行 | 未见 |
| 破图3：游戏 potu3:game | 坑图 | 结构混乱，可当负面样本 | 未见 |

### 4.4 metro（地铁 / 地下交通）

| 图 | 作者分类 | 为什么像 | 已有视频 |
|---|---|---|---|
| 死亡终点站 Death Stop | 高级官like | 站台/终点站语义 | 未见 |
| 脱轨 Derailed / 脱轨2 Derailed 2 | 高级创意 | 铁路/列车段 | 未见 |
| 17号城市 City 17 | 神级官like | 半条命城市，含地下通道段 | 1 |
| CEDA狂热 Ceda Fever | 高级官like | 检疫站/地下设施 | 未见 |
| **（池内补充）Taiyuan Subway 太原地铁站** | 不在 Top200 | 真地铁站，池内已有 | 2 |

> metro 是 Top200 里最薄的一类：仅 3–4 张沾边，且都不像"纯地铁站"。真正的 metro 参考应优先用池内的 Taiyuan Subway，而不是硬从 Top200 里挑。

### 4.5 wheat（麦田 / 乡村田野）

| 图 | 作者分类 | 为什么像 | 已有视频 |
|---|---|---|---|
| 沙尘县 Dry County | 高级风景 | 干旱农田/县道 | 未见 |
| Amid The Ruins | 神级官like | 池内标注"乡村田野风景神图" | 1 |
| 热带惊雷 Tropical Thunder | 顶级风景 | 热带乡野 | 未见 |
| 故乡 Home Town | 高级末世 | 乡镇街巷 | 未见 |
| 疯狂公园 Loony Park | 高级末世 | 郊野游乐场，开阔地 | 未见 |
| 广西灵山 / 宜昌市2 / 太原迎泽 | 顶级/高级风景 | 国产乡镇/山地，麦田类土路参考 | 未见 |

---

## 5. 原文照录（12 段，未切分）

> 下面是专栏正文的地图清单段落，**保持原样**。段内图名是连写的，本文不做切分，避免切错名字。

**神级末世图**
阴暗森林 Dark Wood (Extended)深埋 Buried Deep拉扎尔城堡的诅咒 The Curse of Lazar Castle绝对零度 Absolute Zero回到学校 Back to school[CN]广西-南宁冷锋 Cold Front巴塞罗那 Warcelona

**神级风景图**
闪电突袭2 Suicide Blitz 2布宜诺斯艾利斯：结局A Cambalache - Finale A布宜诺斯艾利斯：结局B Cambalache - Finale B连续死亡 Dead Series[CN]广州增城：重制版/7.3版/5.12版/2.11版魔鬼山 Devil Mountain我恨山2 I Hate Mountains 2活死人黎明2004 Dead Before Dawn DC盐井地狱公园 SaltHell Park[CN]白森林 White Forest封锁 Lockdown DLC封锁2 Lockdown: Chapter Two DLC[CN]不可能完成的任务 Mission Improbable普罗迪乌斯安魂曲 proDEUS Requiem爆发初期 Early Days末日天堂 Paradise of Doom沙海恒音 Vox Aeterna黎明 Day Break摩耶山危机 Yama

**神级创意图**
忧郁5 Glubtastic 5[CN]魂斗罗Z ContraZ伦理问题1 Questionable Ethics伦理问题2：阿尔法测试 Questionable Ethics : Alpha test伦理问题3：联合 Questionable Ethics : Combined古惑狼 Crash Bandicoot: Left 4 Dead 2 (2020 Remaster)伦理问题1：重制版 Questionable Ethics Remake旧核（后室） Anemoia - (backrooms)

**神级官like图**
救赎2 Redemption II喋血蜃楼 Diescraper Redux血之轨迹 Blood Tracks死亡度假 Dead Vacation大坝：洪水 Dam It Complete17号城市 City 17一息尚存 Last Breath伏尔塔瓦河 Vltava致命货运站 Fatal Freight: Remastered废墟之中 Amid The Ruins

**顶级末世图**
狂野骑行 Wild Ride古墓亡影 One 4 Nine血腥荒野 The Bloody Moors夜惊 Night Terror颤栗森林 Haunted Forest生化危机：蜂巢 The Hive指环王 Lord Of The Rings Campaign恶灵附身 The Evil Within莱温霍姆 Ravenholm星际穿越（去鬼图版） Left 4 SGC Beta恶灵附身2 The Evil Within 2[CN]地心引力 The Gravitation第聂伯河：生活不是一帆风顺 Dniepr: Life Is Not A Bed Of Roses[CN]血战太平洋 Bloody Pacific

**顶级风景图**
[CN]再见了，晨茗 Farewell Chenming幽灵船2 Death Aboard 2黄金眼（火箭版） GoldenEye 4 Dead维也纳的呼唤2 Vienna Calling 2冬日低语 Whispers of Winter雪巢 Snow Den亡灵区 Undead Zone坠入死亡 Fall in Death飞溅山之旅 Journey to Splash Mountain佩萨罗 Pesaro冰点：导演剪辑版 Freezing Point: Director's Cut城市灾难 Urban Disaster[CN]不可企及 Unattainable[CN]生还之锋-重制版 Front of Survivors RE失落与诅咒 Lost and Damned布拉格 Prague黑山起源：不可预见的后果 Black Mesa: Unforeseen Consequences热带惊雷 Tropical Thunder[CN]叛乱 Insurgency[CN]广西灵山[CN]宜昌市2利马感染 Lima Infection[CN]太原迎泽 Taiyuan Yingze死刑 Death Sentence

**顶级创意图**
哥奇利森林 Kokiri Forest死亡山谷 Death Mountain女巫猎人 Witch Hunter[CN]遗忘之地 Land Of Oblivion我的世界2 Deathcraft II[CN]音讯全无 No Echo RE死期将至 Time to Die通往F18之路 Road To F18赶尽杀绝 Overkill佩萨罗2 Pesaro 2a Ondata佩萨罗3 Pesaro 3a Dose黑山基地：辐射 Black Mesa: Fallouts蓝色天堂 Blue Heaven 2069霓虹世界 Neon Prime 2069黑山起源：危险环境 Black Mesa: Hazardous Environment黑山基地：边缘世界 Black Mesa: Borderworld流影沧波 Marine Flying Color红场 Red Square[CN]Baka 4 - "闭嘴吧臭鸟" Baka 4 - "Shut Up Damn Bird"[CN]池核 Poolcore玩具世界大乱斗 BOT - Battle with Ogress Toys军事工厂2 Military Industrial Complex II

**顶级官like图**
死亡陷阱 Deadenator能源危机 Energy Crisis别被丢下 Left Behind户外坟墓 The Grave Outdoors无缝逃离 Deadbeat Escape迂回前进 Detour Ahead绝境逢生 Carried Off死亡丛林 Death Woods天堂可待2 Heaven Can Wait II感染之城2 Infected City IIB计划 Plan B恐怖之旅 Tour of Terror维也纳的呼唤1 Vienna Calling 1毫不留情启示录 No Mercy APOCALYPSE死亡丧钟启示录 Death Toll APOCALYPSE血腥森林启示录 Blood Woods Apocalypse大坝2 Dam it 2! The Director's Cut地狱城市 Inferno City领航 Navigation死亡之城：重制版 City of the Dead Redux死亡旗帜2（重制版） Dead Flag Blues 2 - Reborn最后的天堂 The Last Heaven死亡中心2025 Dead Center 2025此路不通2 Road To Nowhere 2城市航班 Urban Flight84警区（2018版） Precinct 84 (2018 Edition)停车加油 Downtown Dine

**高级末世图**
疯狂公园 Loony Park[CN]故乡 Home Town[CN]异度神召威力加强版 Divine Cybermancy PK瘟疫传说 Plague Tale死胡同 DownTown Dine: DEAD END地狱迷宫 Labirinferno轮回墓穴 Grave Consequences恶梦之屋2（剧情版） Nightmare House 2 Port切尔诺贝利：第一章 Chernobyl: Chapter One血源之魂 Bloodsouls被诅咒的世界 Cursed World暗影摩西岛 Shadow Moses Island[CN]防线 Defense Line

**高级风景图**
我们共同的敌人 Our Mutual Fiend神庙逃亡 Temple Ruins邪恶双眸 2 Evil Eyes大坝的使命 A Dam Mission[CN]17号高速公路 Half-Life 2: Highway 17黑暗弥赛亚 Dark Messiah E3逃离德军总部 Escape From Castle Yhy[CN]连接（原合肥+致小玉） Connection[CN]宜昌市2019（周年纪念版） 2019 (Anniversary Edition)逃至山上 Run To The Hills合作符号 Symbyosys泰坦尼克号 RMS Titanic无连续性 No Continuity黄金眼 Left 4 GoldenEye超速感染 Infection Overdrive救赎瀑布 Salvation Falls[CN]再见了，南宁 Goodbye,Nanning[CN]深邃恐惧症 Deep Phobia[CN]路至深渊 Road to Deep[CN]大坝危机 Reservoir[CN]江门职院 Jiangmen Polytechnic彼得罗扎沃茨克 Z-PTZ真道/方氏 True FangShi赤潮 Red Tide沙尘县 Dry County[CN]亲爱的艾斯特 Dear Esther[CN]狂潮珠江 Pearl River Rage黑血2 Dark Blood 2万里 Wan Li

**高级创意图**
死神天降 Death from Above星际之门 Stargate SG-4活死人黎明1978 Dawn of the Living Dead[CN]随机序列 Random Sequence痛苦列车 Pain Train坠落 Fallen恐惧2 Beldurra 2韵律 Escansion脱轨2 Derailed 2玛雅遗址 Quedan 4X Morir马尔罗伊博士：初次相遇 Dr. Malroy: The First Encounter马尔罗伊博士的实验室 Dr. Malroy's Laboratory马尔罗伊博士的赦免 Dr. Malroy's Absolution超越死亡 Beyond Dead黑山基地：暗流 Black Mesa: Undertow乐高 Lego Campaign漫画世界 Simplicity地狱已满：焦虑 NMRIH:Anxiety[CN]停留在彼岸的夏天[CN]乐高奇境2 Lego Wonderlands 2[CN]粗野主义 Brutalism[CN]学园孤岛 SchoolLive![CN]天梯3 Ladder to Heaven 3

**高级官like图**
死亡回声2 Dead Echo 2四面硬币 4 Sided Coin死城2 Dead City 2CEDA狂热 Ceda Fever死亡狂奔 Dead Run[CN]阴霾将至 The Hazing黑色狂欢节：重制版 Dark Carnival: Remix感染之城 Infected City死亡终点站 Death Stop七小时后2 7 Hours Later II地狱之路 Highway To Hell停电地下室 Blackout Basement脱轨 Derailed死亡地带 Death Strip丧尸侵袭 Undead Smackdown死亡之旅 Death Trip理智丧失 Pouring (Sanity) Down The Drain[CN]不眠之夜 Sleepless Night北境乱象 North Chaos[CN]黄昏时刻3 At the gloaming Ⅲ残暴山谷 Atrocity Valley死亡尖叫2 Die Screaming II地狱欢迎你 Welcome to Hell

**挑战模式**
[CN]神秘营地[CN]绝命之谷[CN]水之城[CN]瓦尔基里[CN]巨人城废墟 Chicago

**僵尸逃跑（可通关生存图）**
圣盔谷之战 Helm's Deep坦克竞技场 Tanks Playground最终幻想7魔晄炉 FFVII Mako Reactor

**坑图**
死亡厕所迷宫 Death Toilet Maze忧郁4 Glubtastic 4[CN]破图3：游戏 potu3:game74区：幸存者行军 Sector-74: March of the survivors

---

## 6. 怎么用（进入下一批学习）

1. **按类各挑 3 张**，只挑池内已有单通视频的（省去找片成本）：highrise 选 `City of the Dead` / `Inferno City`；island 选 `Death Aboard 2` / `Red Tide`；wheat 选 `Amid The Ruins`；metro 用池内 `Taiyuan Subway`（Top200 里最薄）。maze 类池内暂无，需要新搜 3 段。
2. 每张只抽 **3 段**：入口、中段 pinch、出口/远景。不逐帧拉片。
3. 拉片只记 5 个字段：路宽、拐角半径、可见距离、地标位置、掩体密度——全部落到 `site.* / route.* / landmark.*` 现有字段，不新增组名。
4. 学到的规则先进 `r517_learn_pcg_fields.md`，**不改图**。

### 6.1 本轮已补到的片源（L-2 进度）

**maze 类：补到 2 条可信单通**

| 图 | 视频 | 说明 |
|---|---|---|
| 地狱迷宫 Labirinferno | `BV1t3411o7cv`《【求生之路2】Tank Run 专家单通【地狱迷宫】》，UP 寂寞de残影 | 专家单通，符合单通口径 |
| 地狱迷宫 Labirinferno | `av8554242`《肥鸟求生之路 地狱迷宫写实专家单通》（2017-02-11） | 写实专家单通，年代早，画质待查 |

另有 4 条**不计入单通口径**的参考：`av603476501`（绝境 24 特多人）、`BV13r4y1a7HR`（绝境专家一小时，非单通）、`BV1e14y1q74t`（八人绕晕）、`BV1yx44zeEGp`（单人死专但自述翻车）。按纪律只用前两条做几何/尺度参考。

**metro 类：仍未补到纯地铁单通**

- `BV17i3tzQEtA`《午夜铁路 Midnight Rail Run》从森林到地铁，**纯净写专四人合作，简介明确"不单通"** → 只能当走廊/站台形态参考，不能当单通样本。
- 池内 `Taiyuan Subway（太原地铁站）` 已有 2 条（见 §3），仍是最有用的 metro 样本。
- 还差 **2 段** metro 单通，下一批继续搜。

---

## 7. 缺口

1. **200 张没有逐条核对**：本文按原文照录，没有切分出精确名录；要精确名单需另写切分脚本并人工抽查。
2. **39/202 是子串上限值**，含误配（已举 `Taiyuan` 一例），真实覆盖待复核。
3. **池内 `solo` 字段可信度未核**：本次只按标题匹配，没验证该视频是否真是单通。
4. **maze 类池内 0 条**，需要新搜；`Death Toilet Maze` 等坑图不建议占用学习预算。
5. **专栏页可能有图片承载的图名**，本次抓取拿到的是文字段；若后续发现遗漏，以重抓为准。

---

**信心指数：7.5/10。**

可信：专栏结构、分级分类、原文地图段落是本次实抓原文；池子 795 条与 39 命中是本地 JSON 实算；磁盘/内存是 `Get-PSDrive` 与 `Win32_OperatingSystem` 实测。

扣分：①200 张未逐条切分，名单精度只到"段落级"；②39 命中是子串口径且有已知误配；③五类短名单是按图名语义初筛，没有看视频，不能当结论；④`Taiyuan Subway` 与 `Taiyuan Yingze` 是两张图，已标注但未验证其它近名。
