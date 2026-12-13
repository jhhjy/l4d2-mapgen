# r517 设计与美术圣经 · 设计侧章节（D 章，空间语言与参数判据）

> 本文件只写**设计侧**（房间/通道/视线/掩体/节拍/节奏/引导的几何与参数），美术侧（材质/光照情绪/叙事）由另一路负责，最后合并为 `reports\r517_design_art_bible.md`。
> 口径：长度单位 Source unit（u），1 m = 39.3701 u，1 ft（建筑刻度）= 16 u（VDC Dimensions，见来源 S1）。所有判据必须能在 VMF/NAV 里量出数值；给不出数值的主张一律进文末 UNVERIFIED，不进正文。
> 标注：**[实测]** = 本机只读解析官方 BSP/NAV 或官方脚本（来源 S6，A01–A17）；**[文献]** = Valve 官方文档/GDC 演讲/The Level Design Book/社区 mapper 指南（来源 S1–S5、S13）；**[弱样本]** = 自看视频抽帧或 R494 画面估计（n 小、±30%，来源 S7–S9）；**[本机基线]** = 现有 15 张自制图静态体检（n=15，来源 S10），只作现状对照，不是官方标准。
> 适用类型：island 海岛 / wheat 麦田 / maze 迷宫 / highrise 高楼 / metro 地铁 / bridge 桥。

---

## 一、战斗房间（Combat Room）

### D01 战斗房间按内接直径分三档：小室 ≤800u / 中室 800–1600u / 大场 ≥1600u
- **规则**：一场遭遇战的封闭战斗区按可四面环视的内接圆直径分小、中、大三档，禁止用"一个大空房"替代分档。
- **来源**：[文献·推导] 小室上界 800u 取自 Valve 官方《Left 4 Dictionary》Close Quarters"infected can get within 50 feet（≈800u，1ft=16u）before they are vulnerable"（S2）；中/大档分界 1600u 由 TF2Maps 指南"室内 256–1028u、开阔 1028–2600u"（S13）与 Dictionary Wide Flow 定性合并推导，非官方实测。
- **适用类型**：all
- **可测判据**：房间可行走面内接圆直径 D：小室 D≤800u；中室 800u<D≤1600u；大场 D>1600u。用 NAV 主块凸包或笔刷包围盒沿水平轴量。
- **反例**：D<320u 的房间 4 人无法侧移躲闪 Hunter 扑击，全队挤成一团被 Boomer 一口喷中；D>3200u 的无遮挡大空场则使队伍无法互相掩护，与 Dictionary Wide Flow"队伍贴一侧走才有依托"的定义矛盾。

### D02 小室（Close Quarters）入口 ≤2 个，且全队只需覆盖前/后两个方向
- **规则**：小室的门/开口数量压到 ≤2，使 3–4 人小队可按"第一人前、第二人后、其余休整"分工覆盖。
- **来源**：[文献] Valve《Left 4 Dictionary》Narrow Flow："the survivors can cover by only looking forward and backward…the first can cover the front, a second can cover the back"；Close Quarters 条："the survivors don't have too many entrances to cover"（S2）。
- **适用类型**：maze / metro / highrise / island（室内段落）
- **可测判据**：小室（D≤800u）开口数 N≤2；每个开口净宽 ≤128u；任两开口之间不得形成第 3 条可通行缝（≥33u 即计为开口，见 D07）。
- **反例**：小室开 3–4 个门时，小队无法分配覆盖方向，侧后方随时进怪，玩家不敢在室内换弹/回血，房间被弃用。

### D03 中室至少布置 2 个可互换的站位，大场至少贴一侧连续依托
- **规则**：中室内部放 ≥2 个可轮换的射击/躲体位点；大场（Wide Flow）沿队伍行进侧留一条连续依托边（墙/车列/护栏），不允许四面全空。
- **来源**：[文献] Dictionary Wide Flow："Survivor teams can stick to one side of a Wide Flow area so that they have at least one protected side"（S2）；站位轮换依据 LDB Encounter"foothold：give the player an opportunity to survey the arena before the fight"（S6-2）。
- **适用类型**：all
- **可测判据**：中室内可站立掩体/墙角位 ≥2 处且彼此间距 128–512u；大场沿行进轴单侧 100% 长度内有 ≥64u 高的连续依托面（墙/车队/栏杆），对侧可敞开。
- **反例**：大场四面无依托时，玩家进场即被四面八方 Mob 围住，Dictionary 明确这不是 Wide Flow 而是失控空地。

### D04 每间战斗房必须有一条不经过敌人正面的退路
- **规则**：开战房间至少留 1 条撤离通路，通向侧/后方，与敌人主要来袭方向夹角 ≥90°。
- **来源**：[文献] LDB Encounter：玩家需"create an escape plan in case the fight turns against them"，否则"the player will just fight unimaginatively from the doorway without committing"（S6-2）；Dictionary Capillaries："a great place to duck into during a mob"（S2）。
- **适用类型**：all
- **可测判据**：从房间任一战斗位出发，存在 ≥1 条 NAV 连通退路，其前段 128u 内不与主来袭通道（入口）同侧；退路宽度 ≥48u。
- **反例**：房间只有一个门且正对刷怪方向，残血队无侧退位置，被堵门打死，玩家会认为房间"没有给打法空间"。

### D05 战斗房内的可用高地（King of the Hill）必须敌我双向可达
- **规则**：房内若设高台/屋顶优势位，感染方也应有路登上（可双向到达），禁止做成只对生还者有利的单向高台。
- **来源**：[文献] Valve《Left 4 Dictionary》King of the Hill："King of the Hill areas allow both the survivor and infected teams to get to a higher elevation"；对照条 Fish in a Barrel："The infected can't climb up to where the survivors are, but…the survivors can't get back up"（S2）。
- **适用类型**：highrise / island / bridge / wheat
- **可测判据**：高台 NAV 连通面 ≥2 条上下通路（梯/坡/跳点）；若做成 Fish in a Barrel 单向位，其面积 ≤房间 20% 且不设补给。
- **反例**：唯一高台只有生还者能上、特感上不来，对局变成单方面清怪，Dictionary 称此为 Fish in a Barrel 且"usually means the survivors can't get back up to it when they move on"。

### D06 进入大场/中室前设一处可远眺侦察的 foothold（vista）
- **规则**：复杂战斗区之前留一个高处/门槛观察点，让玩家先看清布局再决定怎么打。
- **来源**：[文献] LDB Encounter Method 3"Vista with one-way entrance…observable from a vista…The player can collect information, form a plan"；LDB Composition："a vista is an exceptionally deep scene composition that offers an overview of the next area"（S6-2、S6-7）。
- **适用类型**：highrise / island / metro / bridge
- **可测判据**：战斗区入口前 ≤256u 处设观察位，从该位沿视线可看到战斗区 ≥50% 的可行走面；观察位到战斗区之间允许隔墙但不得全遮挡。
- **反例**：玩家直接撞进空房才触发 ambush（Method 2），反复试死会显得 unfair；无 foothold 的大场会被玩家当成"门口蹲打"而不用房间。

---

## 二、走廊与连接（Corridor & Connection）

### D07 通行净宽分四档：侧身缝 48–64u / 通行巷 64–96u / 主街 ≈128u / 开阔场 ≥320u
- **规则**：通道按可并行人数分四档，最小通行宽度不得低于 VDC 极限 33u（轴向）/46u（45° 墙）。
- **来源**：[文献] VDC Minimum Path Size：轴向 33u、45° 墙 46u、skew 65u，高 37u（S1）；[弱样本] L03 画面估计：侧身缝 48–64、通行巷 64–96、主街 ≈128、开阔场 ≥320（n=4，6/10，来源 S7）。
- **适用类型**：all
- **可测判据**：沿通道轴向 100u 分箱量两侧碰撞面净距 w：侧身缝 48≤w<64（单人）；通行巷 64≤w<96（单人可错身）；主街 96≤w≤160（双人并行）；开阔场 w>320。任何可通行缝 w<33u 判为不可走。
- **反例**：w<48u 的"缝"在 L03 样本里仅容单人贴墙通过，Hunter 可在缝口单向堵死；w=33u 极限缝无法让 bot 队列通过。

### D08 走廊净高：正常 128u，站立通过下限 73u，蹲行下限 37u
- **规则**：主走廊净高取 VDC 正常值 128u；受压段（管道/矮洞）站立不得低于 73u，必须蹲行的洞不得低于 37u。
- **来源**：[文献] VDC：normal corridor 128u 高；Overhead Obstacle Height 站立 73u、蹲行 37u（S1）；LDB Metrics：Source 门 56×112、最小厅宽 64（S6-4）。
- **适用类型**：metro / maze / highrise / island
- **可测判据**：主通道顶板到地面 h≥128u；站立受压段 73u≤h<128u；蹲行洞 37u≤h<73u 且长度 ≤256u；h<37u 判为不可通行。
- **反例**：h<73u 的长通道逼全队蹲行（速度 75u/s），被 Mob 追上时无法转身跑，房间/通道被弃。

### D09 直段约 15–40m（590–1575u）后安排一次转折，连续同向拐弯 ≤2 次
- **规则**：长直道后必须转折，禁止一条直线铺到底，也禁止连续 S 弯堆叠。
- **来源**：[弱样本] L05："直段约 15–40m 后安排一次转折；连续同向拐弯不超过 2 次；禁止长直道或连续 S 弯堆叠"（定性，长度未实测，5/10，S7）。
- **适用类型**：maze / metro / island / wheat
- **可测判据**：相邻两次转向之间的直段长 L：590u≤L≤1575u（15–40m 换算，1m=39.37u）；连续同向（同左或同右）拐弯 ≤2 次；无转折直段 >1575u 判违规。
- **反例**：>1600u 无转折直道使玩家提前架枪、无遭遇意外感；连续 S 弯使队伍脱节、bot 卡住。

### D10 主通道旁至少留 1 条 Tube（可穿行/可绕行二选一的平行段）
- **规则**：主线在分支点提供"穿过去"或"绕过去"两条等价路，通常穿 Tube 更安全。
- **来源**：[文献] Valve《Left 4 Dictionary》Tube："You can go around or travel through the Tube to continue toward your goal…Going through the Tube is usually safer for the survivor team"（S2）。
- **适用类型**：metro / island / bridge / highrise
- **可测判据**：每个分支点 ≥2 条 NAV 连通支路通向同一下游节点；两支路长度差 ≤50%；Tube 内净宽 ≥64u。
- **反例**：只有一条路时队伍无法分流探路，Dictionary 指出 Tube 的价值正是"teams can get split up exploring this space"。

### D11 单通死巷（Capillary）长度封顶，末端必须有拾取或藏身功能
- **规则**：偏离主线的死巷长度 ≤其接驳主线段的 30%，末端放补给/可躲怪位，不做无意义死路。
- **来源**：[弱样本] L16："支线长度 ≤ 主线段 30%；死巷长度封顶；每条支线末端放补给/拾取"（n=0 新样本，继承 R494 n=2，5/10，S7）；[文献] Dictionary Capillaries 定性（S2）。
- **适用类型**：all
- **可测判据**：死巷长 L ≤ 接驳主线段长 ×0.30；L 上限 480u；末端 32u 内有拾取物或可容 1 人蹲避的凹位。
- **反例**：>480u 的空死巷只浪费时间，玩家不进；无末端奖励的死巷被玩家判定为"假路"后全图忽略。

---

## 三、Choke Point（卡点）

### D12 Choke 净宽上限 128u、下限 48u，纵深 96–256u
- **规则**：卡点是收窄到只能单列/双列通过的过渡段，宽度压在 48–128u，长度 96–256u。
- **来源**：[文献] VDC normal door 48u 宽、normal corridor 64u（S1）；Dictionary Narrow Flow 定性（S2）；[弱样本] L03 侧身缝 48–64u、通行巷 64–96u（S7）；纵深 96–256u 由 L03 分档与 C 报告画面估计合并，非实测。
- **适用类型**：maze / metro / bridge / island
- **可测判据**：卡点段净宽 w：48u≤w≤128u；段长（纵深）d：96u≤d≤256u；w<48u 为纯侧身缝（仅特感/单人），w>128u 不再是卡点。
- **反例**：w>160u 的"卡点"失去收束作用，两侧可散开，不产生防守压力；w<33u 连单人都无法稳定通过。

### D13 Choke 两侧各配 ≥1 个半身掩体，掩体面朝向通道轴线
- **规则**：卡点两端口内侧各放一个可挡半身的掩体，供过门时探头/缩头。
- **来源**：[文献] LDB Cover：掩体四属性 Height/Width/Solidity/Facing；directional cover"limits possible angles"（S6-3）。
- **适用类型**：maze / metro / bridge
- **可测判据**：卡点两端 64u 内各 ≥1 个掩体，掩体高 39–49u（半身，见 D26），其正面朝向通道来向；掩体不得堵死通道（净留 ≥48u）。
- **反例**：裸通道口无掩体，过门者直接暴露在两端枪线/怪群下，过门变成赌命。

### D14 Choke 旁必须有 ≥1 条平行绕行路，可绕开卡点而不被卡死
- **规则**：卡点不是唯一通路，旁边留平行支路让队伍可选择绕开。
- **来源**：[文献] Dictionary Tube（S2）；LDB Encounter"variety: ideally, not just one specific solution or best strategy"（S6-2）。
- **适用类型**：bridge / island / highrise / metro
- **可测判据**：卡点节点在 NAV 图中度数 ≥3（进、出、绕）；绕行支路净宽 ≥48u，长度 ≤卡点段 2 倍。
- **反例**：唯一通道被 Tank 堵死全队无路可走，违反"encounter 支持多种战术"。

### D15 Choke 到最近补给簇的距离不超过主线补给间隔的 1.5 倍
- **规则**：卡点前后可在合理距离内拿到补给，避免卡点战后无资源。
- **来源**：[实测] A05 桥补给簇中位 1589u（8 簇，区间 178–3638u）；A06 弹药点 270–1600u（S6）。
- **适用类型**：bridge / island / metro
- **可测判据**：卡点沿主线到最近补给簇（武器/弹药）d ≤2400u（1589×1.5，桥类基准）；非桥类按各自段落补给间隔 1.5 倍，无实测值时不设硬阈值，标待测。
- **反例**：卡点后 >3000u 无补给，战后残队无法恢复，被迫退回复读旧路。

---

## 四、高低差与垂直度（Elevation & Verticality）

### D16 每战役分段设 1–2 处高差，单 leg 不叠三层
- **规则**：一段路线内安排 1–2 处抬升/下沉，禁止全平层，也禁止一段内连叠三层爬升。
- **来源**：[弱样本] L12："每战役分段 1–2 处高差；连续两段不得全平层，也不在一段内叠三层以上爬升"（n=21，S7）；bridge 法则 G7 同口径（S9）。
- **适用类型**：all
- **可测判据**：单 leg（两节点间）垂直变化次数 n=1–2；连续两 leg 不得 z 差均 <64u；单 leg 内爬升层簇 ≤2。
- **反例**：整章一张平板铺到底，无抬头/低头动作，L12 样本中此类被判定为"无节奏"。

### D17 可步行台阶踏步高 ≤18u，跳跃可上高度 20u（站立 +跳）
- **规则**：无需跳跃可走上去的台阶踏步高 ≤18u；需助跳的台阶 ≤20u（HL2/CSS 口径）。
- **来源**：[文献] VDC Ground Obstacle Height 18u；Jumping 表 Standing Step+Jump=20u（S1，注：VDC 数值仅在 HL2/CSS 单测，L4D2 未保证相同）。
- **适用类型**：all
- **可测判据**：普通踏步 rise≤18u；可跳上台面高度 18u<h≤20u 且台面宽 ≥32u；h>56u（+Jump-Crouch 上限）判为不可自行翻越。
- **反例**：踏步 32u 高的"台阶"玩家走不上去只能跳，bot 队列会卡住。

### D18 坡道坡比：可爬极限 45.573°，常规楼梯 30–35°，车行/引坡 ≤0.09 rise/run（≈5.1°）
- **规则**：垂直移动分三类坡度：行人楼梯 30–35°；引擎可爬极限 45.573°；车辆/长引坡 ≤0.09（≈5.14°）。
- **来源**：[文献] VDC Gradient 45.573°（S1）；LDB Metrics：现代楼梯 30–35°（arctan 7/11≈32.47°），每 12–16 踏步设休息平台（S6-4）；[实测·仓库常量] bridge C1-1 ramp_max_grade≤0.09（rise/run，S9）。
- **适用类型**：highrise / metro / bridge / island
- **可测判据**：人行楼梯 θ=30–35°（rise/run=0.577–0.700）；可爬斜面 θ≤45.573°；引坡/车道 rise/run≤0.09（θ≤5.14°）；长楼梯每 12–16 踏步（约 1536u 水平）设 ≥128u 休息平台。
- **反例**：θ>45.573° 的斜面玩家滑不上去；rise/run=0.125（12.5%）的引坡在 C1-1 中被判超限，须拉长到 ≥1067u 或降高差。

### D19 单跳水平跨距 176u（跑动），可跳断口压在 60–90u 并配官方跨法道具
- **规则**：玩家跑动水平跳距 176u；主路可跳缺口设计为 60–90u，超过 90u 必须配集装箱/车顶等跨法道具，禁止主线路口要求连跳。
- **来源**：[文献] VDC Horizontal Jump：running 176u、crouch-jump 225u（S1，HL2/CSS 口径）；[实测·弱样本] bridge C3-1 单跳断口 60–90u（1 帧+2 文字，S9）。
- **适用类型**：bridge / island / highrise
- **可测判据**：主路可跳断口宽 g：60u≤g≤90u；90u<g≤176u 须配跨法道具；g>176u 判为不可跳、改绕行；禁止主路连续两个跳口。
- **反例**：224u 宽"断口"无道具跨法，玩家跳不过去被迫绕远，C3-1 中此类须标注两连跳并配车顶。

### D20 双层/上下层高差 300–340u，上层须有双向接回通道
- **规则**：双层结构（桥上桁架走道/地下双层）层间差取 300–340u，两端用坡道/梯子接回。
- **来源**：[实测] A16 桥主块 z=128–985u，上下层差约 330u（6084 主块区域，S6）；bridge C2-5 双层高差 300–340u（S9）。
- **适用类型**：bridge / highrise / metro
- **可测判据**：上下层 z 差 Δz：300u≤Δz≤340u；每层 ≥2 条层间通道（梯/坡）；上层不得为死端 Fish in a Barrel。
- **反例**：Δz>500u 的高台使下方枪线打不到、上方单方面清怪，TF2Maps 指出 >256u 高度伤害衰减、战斗被拉长（S13，跨作参照）。

---

## 五、视线（Sightline）

### D21 通视距离三档：近战 ≤256u / 交火 ≤1028u / 狙击 1028–2048u，超过 2048u 只留狙击线
- **规则**：把无遮挡直线距离按交战效率分三档布置，主交火区压在前两档。
- **来源**：[文献·跨作 TF2 参照] TF2Maps：战斗常发生在 64–256u（满伤），~1028u 伤害减半，>2048u 只剩火箭/狙击（S13）；[实测] A17 ZombieSpawnRange=3000u 为 Director 刷出半径，非玩家视线（S6）。
- **适用类型**：all
- **可测判据**：主战斗视线 L≤256u（近战）；一般交火 256<L≤1028u；狙击/观察线 1028<L≤2048u；L>2048u 的通视线全图 ≤2 条且末端须有狙击位。
- **反例**：主交火区铺在 >1028u 长直线上，普通武器伤害衰减、拖成对枪马拉松；>2048u 无遮长街使步枪无效。

### D22 长通视线必须被掩体/遮挡物截断，相邻遮挡间隔中位 ≤256u、p90 ≤475u（桥类实测）
- **规则**：沿主线每一段距离放遮挡物打断视线，避免一镜到底。
- **来源**：[实测] A08 桥车辆掩体间距中位 211u、p90 475u（69 簇，S6）；[弱样本] L06 掩体沿主路左右交替、间距约 200–400u（R494 估计，7/10，S7）。
- **适用类型**：bridge / wheat / island / metro
- **可测判据**：沿主线相邻掩体/遮挡物间距 s：中位 ≤256u，p90 ≤475u（桥类）；非桥类参照 200–400u 区间，未实测不锁死。
- **反例**：>1337u 无遮挡空档（A08 单点最大）使远处怪群直线逼近无周旋余地。

### D23 设可穿射不可看穿的 Masking 植被带（玉米/灌木），让怪可贴近但仍可被打
- **规则**：在麦田/林边放可穿过但挡视线的植被层，作为感染贴近的遮蔽。
- **来源**：[文献] Valve《Left 4 Dictionary》Masking："elements in the world that you can walk and shoot through, but you can't see through…They allow infected to spawn closer in to the survivor team but leave them vulnerable to bullets"（S2）。
- **适用类型**：wheat / island / maze（绿篱段）
- **可测判据**：Masking 带厚度 64–256u，带内可通行、可开枪穿透，但视线穿透率 <30%；每段主线 ≤2 处 Masking 带。
- **反例**：完全实心墙的"植被"没有贴近功能；完全无遮挡的开阔麦田让怪无法接近即被点杀。

### D24 狙击位与被狙击位之间必须有 ≥1 个可中断视线的遮挡
- **规则**：长视线两端之间的路径上放可打断该线的掩体或拐角，使被狙击方可缩避。
- **来源**：[文献] TF2Maps："Introducing cover is one way to include larger than average total area sizes in your map, whilst still limiting sight lines"（S13）；LDB Composition：sightline 是"trajectory of empty open space"，不保证被使用（S6-7）。
- **适用类型**：highrise / bridge / island
- **可测判据**：每条 >1028u 通视线上，中段 ≥1 处掩体/拐角可把线切成 ≤1028u 两段；无遮挡的纯狙击线不得作为主推进线。
- **反例**：整条主推进线是无遮长走廊，远端架枪者单方面收割，被狙方无物可躲。

### D25 视线是"空空间轨迹"，不自动引导玩家；每条设计视线必须对应一个可用目的（架枪/侦察/推进）
- **规则**：不为构图好看而画视线，每条视线必须服务一个具体战术动作。
- **来源**：[文献] LDB Composition："A sightline is an opportunity/situational tool that the player might ignore, it cannot guarantee behavior"；"The existence of a sightline does not mean the player will use it"（S6-7）。
- **适用类型**：all
- **可测判据**：登记每条 L>512u 视线的用途（架枪点/侦察foothold/推进参照）；无用途的视线在 blockout 阶段删除或加遮挡。
- **反例**：为截图构图保留的视线玩家从不使用，属 LDB 所称 shot composition fallacy。

---

## 六、掩体（Cover）

### D26 掩体按高度分三级：半身 39–49u / 全身 ≥69u / 非掩体 ≤20u
- **规则**：掩体高度按玩家眼高 64u（VDC）分级：腰高半身、头高全身、膝高以下不算掩体。
- **来源**：[文献·跨作 Uncharted 4 换算] LDB Cover 引 Naughty Dog：High cover ≥1.75m、Low cover 1.0–1.25m、Not cover ≤0.5m（S6-3）；按 1m=39.37u 换算为 68.9u / 39.4–49.2u / ≤19.7u；眼高 64u 来自 VDC（S1）。
- **适用类型**：all
- **可测判据**：半身掩体 h=39–49u（掩下身、露上身可射）；全身掩体 h≥69u（完全挡视线）；h≤20u 不记为掩体。同一战斗区半身:全身数量比 ≈2:1。
- **反例**：h=28u 的"掩体"只挡小腿，站着照样被打；h=100u 连续高墙把视线全切断，LDB 称太多高掩体形成迷宫式糟糕 flow（S6-3）。

### D27 掩体必须同时满足高、宽、实、朝四属性，禁止模糊掩体（fuzzy cover）
- **规则**：每个掩体登记 Height/Width/Solidity/Facing 四项，缺一项即视为不可靠掩体。
- **来源**：[文献] LDB Cover："Primary aspects: Height, Width, Solidity, and Facing"；fuzzy cover 让人以为安全实则被秒（S6-3）。
- **适用类型**：all
- **可测判据**：半身掩体宽 ≥64u；Solidity 为硬（挡弹挡视线）或软（只挡视线）须注明；Facing 为 directional（单向角）或 freestanding（360°）须注明；四项缺任一判为 fuzzy，不计入掩体统计。
- **反例**：半穿网/薄木板等"看起来能挡"实则穿弹的模糊掩体，玩家躲上去被秒后失去对房间的信任。

### D28 可破坏（breakable）掩体作临时半硬掩护，摧毁后必须露出一条新通路或新射角
- **规则**：可打穿/可推倒的箱子/隔板只作临时掩护，且破坏后改变通路形状。
- **来源**：[文献] LDB Cover："breakables give temporary semi-hard cover like in F.E.A.R or Dark Souls"（S6-3）。
- **适用类型**：maze / metro / island
- **可测判据**：每战斗区 ≤2 个可破坏掩体；破坏后在其原位置 64u 内出现原被遮挡的通路或射角；破坏前不挡主路。
- **反例**：可破坏物破坏后空间不变，等于纯装饰，不产生战术变化。

### D29 掩体密度"少即是多"：桥类实测 7–10 个/1000u，禁止连续掩体墙
- **规则**：掩体宁少勿多，过密会切断视线、使防守失去信息。
- **来源**：[实测] A09 桥桥头 6.42 / 中央 9.63 / 近坪 7.38 个/1000u（146 战术掩体，S6）；[文献] LDB Cover："Often less cover is better. Cover blocks sightlines…Defense feels meaningless if you don't know what to defend against"（S6-3）。
- **适用类型**：bridge / wheat / island
- **可测判据**：桥类主段掩体密度 7–10 个/1000u（桥头 ≤7）；相邻掩体不得首尾相接形成连续墙（间隙 ≥32u）；单段 >500u 内掩体 >12 个判过密。
- **反例**：连续掩体墙把街区分成窄缝，玩家看不见从哪来的怪，LDB 称会造成 confusing maze-like flow。

### D30 双人错身所需宽度：freestanding 掩体四周留 ≥64u 环绕通道，directional 掩体端头留转角位
- **规则**：孤立（freestanding）掩体四周可绕行；贴墙（directional）掩体只在端头给转角射击位。
- **来源**：[文献] LDB Cover："Directional cover limits possible angles…freestanding cover supports multiple angles (360 degrees of pie)"（S6-3）；VDC 最小通行 33u、正常走廊 64u（S1）。
- **适用类型**：all
- **可测判据**：freestanding 掩体外缘到最近障碍 ≥64u（双人错身）；directional 掩体两端各留 ≥48u 转角位；禁止把掩体摆在通道中央把净宽压到 <48u。
- **反例**：中央孤立箱把通道挤成两条 <33u 缝，bot 无法通过。

---

## 七、风险回报（Risk-Reward）

### D31 偏离主线的支线长度 ≤接驳主线段 30%，且 ≤480u（承 D11）
- **规则**：支线（含 Capillary）是短距离偏离，不是第二主线。
- **来源**：[弱样本] L16（n=0 新，R494 n=2，5/10，S7）；判据同 D11，此条管"奖励"侧。
- **适用类型**：all
- **可测判据**：支线 L≤主线段×0.30 且 L≤480u；超过则改标为分支主线（走 D10 Tube 规则）。
- **反例**：>800u 的"支线"实质是第二条主路，导致队伍分叉后无法汇合。

### D32 支线末端奖励分级：近战消耗品（药瓶/管弹/弹药）放近支线，二级武器 cache 放可选深点
- **规则**：补给分层摆放：常规消耗品在短支线末端，强力武器 cache 放在需要冒一点险的可选位置。
- **来源**：[文献] GDC2009："Weapon Caches: Map designer creates several possible weapon caches…AI Director chooses which will exist；Scavenge Items: pipe bombs, Molotovs, Pain Pills, Extra Pistols"（S3）；[实测] A05/A06 桥补给簇中位 1589u、弹药 270–1600u（S6）。
- **适用类型**：all
- **可测判据**：常规消耗品（药瓶/管弹/弹药）位于支线末端 32u 内；二级武器 cache 每图 2–4 个候选位，由 Director 选用；cache 位距主线 ≥128u 且需经过 1 个风险点。
- **反例**：所有武器沿主线平铺，玩家无需冒险，GDC 指出静态全放会杀死重玩价值（S3）。

### D33 死巷返回成本：可原路返回，或做成明确的 One-Way 落差（不可回攀）
- **规则**：支线末端要么原路可退，要么是明确的单向下落，不做"回不去但没说"的模糊口。
- **来源**：[文献] Dictionary One-Way："When a survivor drops into a pit or off a balcony and he can't climb back up…These are crucial points in VS…also allow designers to trap the survivor team for finales"；Return 条："A Return is when the survivor team can be returned to an area where they had been before by falling"（S2）。
- **适用类型**：highrise / island / bridge / metro
- **可测判据**：死巷默认两端连通（原路返回）；One-Way 点须标注落差 ≥64u 且无回攀梯/坡；One-Way 每图 ≤2 处。
- **反例**：玩家掉下后才发现回不去、也不是设计好的 One-Way，会判为地图 bug。

### D34 Capillary 必须承担四种功能之一：躲 Mob / 回血 / 避特感 / 放救援柜
- **规则**：每个死巷凹位至少承担一个明确功能，不做纯装饰死房。
- **来源**：[文献] Dictionary Capillaries："spawn locations for infected, scavenging of items, providing safe areas for the survivors to duck into during a mob or heal, and to safely avoid a special attack…a great place for rescue closets"（S2）。
- **适用类型**：maze / metro / island / highrise
- **可测判据**：登记每个 Capillary 的功能标签（躲怪/回血/避特感/救援柜/敌刷点）；无标签的凹位在 blockout 封闭。
- **反例**：无功能空房被玩家忽略，白白占用布局。

---

## 八、关卡节拍（Pacing）

### D35 Director 节拍四态：Build Up → Sustain Peak 3–5s → Peak Fade → Relax 30–45s
- **规则**：强度按四态循环，峰值维持 3–5s 后进入 30–45s 放松窗，空间设计要为放松窗留出安静段。
- **来源**：[文献] GDC2009 PDF："Sustain Peak: Continue full threat population for 3–5 seconds after Survivor Intensity has peaked；Relax: Maintain minimal threat population for 30–45 seconds"（S3）；[实测] A17 官方 director_gauntlet.nuc：RelaxMin/MaxInterval=25/35s、SpecialRespawnInterval=20s（S6，L4D2 gauntlet 脚本口径，与 L4D1 演讲 30–45s 不同）。
- **适用类型**：all
- **可测判据**：空间上每两段强遭遇之间配 ≥30s 步行长度的安静过渡段（按 220u/s 社区速度假设 ≈6600u，仅作排布参考，非硬阈值）；Relax 段无强制遭遇触发。
- **反例**：连续两段满强度房间无安静窗，GDC 称"Constant, unchanging combat is fatiguing"（S3）。

### D36 Mob（普通尸潮）随机间隔 90–180s（Normal），规模 20–30，75% 从队后刷
- **规则**：普通 Mob 不是固定时间触发，空间要在队后留可被刷怪的后方区域。
- **来源**：[文献] GDC2009 PDF / AIIDE slides："Mobs created at randomized intervals (90–180 seconds on Normal)；A large group (20–30)；75% of Mobs come from behind"（S3、S4）；[实测] A17 MobSpawnSize 5→20 随进度线性、CommonLimit 5→30（S6）。
- **适用类型**：all
- **可测判据**：主线后方（已通过区）在 NAV AAS 范围内留可刷怪空白区；不在几何里写死 Mob 触发点（见 D39）。
- **反例**：把 Mob 锁死在门前脚本点，玩家学会背点后失去悬念。

### D37 Boss（Tank/Witch/Nothing）沿 escape path 每 N 单位一处，相邻不重复同类
- **规则**：Boss 事件沿逃生路线等距（+随机）排布，Tank 后不得紧跟第二个 Tank。
- **来源**：[文献] GDC2009："Boss Population: Created every N units along 'escape path' ± random amount. Three Boss events shuffled: Tank, Witch, Nothing. Successive repeats are not allowed"（S3、S4）；[实测] A15 桥强制 Tank 在 80.7% 跨度、距终点 3940u（S6）。
- **适用类型**：bridge / highrise / island
- **可测判据**：候选 Boss 点沿主线均匀分布，相邻两点同类型不重复；强制 Tank 点放在通道 75–82% 处、距终点 3900–4000u（桥类，A15）。
- **反例**：连续两个 Tank 点叠加，违反 GDC"successive repeats are not allowed"。

### D38 节拍四类 Beat 交替：Explore / Combat / Choreo / Puzzle，开头慢静、不收在最大强度
- **规则**：把 beat 分四类穿插，关卡开头用低强度探索热身，终局不放最大强度 Boss。
- **来源**：[文献] LDB Pacing："For HL2:EP2 and L4D, Valve designers sorted beats into four categories: Explore, Combat, Choreo, Puzzle；Start slow and quiet；Alternate highs and lows；Avoid maximum intensity final bosses"（S6-1）。
- **适用类型**：all
- **可测判据**：每章 beat 序列中四类均出现，Combat beat 之间插 Explore 或 Puzzle；首 beat 为 Explore（低强度）；末 beat 强度 ≤前段最高强度。
- **反例**：开场即高强度交战使玩家无热身；终局放全图最难 Boss，LDB 称会使 climactic 段落失去冲击。

### D39 禁止脚本化"何时/何地"刷怪，几何只提供候选区，时机交给 Director
- **规则**：不许在 VMF 里写死触发器固定时间固定位置刷怪；几何只铺候选 NAV 区。
- **来源**：[文献] GDC2009："Avoid manually placed scripts/triggers…'when' and 'where'；'what' can be ok；Players learn all script locations quickly…Kills cooperation, degenerates into a race"（S3）。
- **适用类型**：all
- **可测判据**：VMF 内不出现固定时间刷怪 trigger；刷怪候选区由 NAV 与 Director 决定；设计者只布置静态道具/物件（"what"）。
- **反例**：3–5 套固定脚本循环刷怪，玩家几次后全部背出，GDC 称直接杀死重玩性。

---

## 九、安全屋节奏（Saferoom Rhythm）

### D40 相邻安全屋/节点间距：普通关实测 8100–9400u，室内 finale 2400–3000u，短 finale 800–1500u
- **规则**：节点间距按图型分档，并用纯跑步秒数（社区速度 220u/s 假设）作参考。
- **来源**：[实测] A04：c5m4_quarter 8109u（沿轴）/9419u（3D）；c1m4_atrium 2461/2971u；c2m5_concert 840/1479u；c5m5_bridge 起点发电机距 checkpoint_exit 473u（S6）。秒数为按社区 cvar 220u/s 的推算（弱源 S12），非官方值。
- **适用类型**：all
- **可测判据**：普通关两安全屋沿轴距离 8100–9400u（纯跑 ≈37–43s @220u/s；步行 ≈95s @85u/s）；室内 finale 节点 2400–3000u（≈11–14s 跑）；体育场式短 finale 800–1500u（≈4–7s 跑）。
- **反例**：普通关两屋间距 <3000u 使整章节奏过碎；>12000u 无补给节点使队伍长期无恢复点。

### D41 补给簇间距：长段中位 ≈1589u，城区/室内短关 150–200u 一簇；急救包簇 1500–2300u
- **规则**：补给沿主线成簇布置，长通道疏、短章节密。
- **来源**：[实测] A05 桥补给簇中位 1589u（8 簇，178–3638u）；quarter 38 簇中位 150u、atrium 18 簇中位 202u、concert 16 簇中位 193u；A07 急救包簇中位 2140/2259/1561u（S6）。
- **适用类型**：bridge / island / metro / highrise
- **可测判据**：长桥/开阔段补给簇中位 1500–1600u；城区/室内短关簇中位 150–200u（p90≤700u）；急救包簇间距 1500–2300u。
- **反例**：长桥中段 0 急救包（A07 实测如此，属刻意），若室内短关也这么疏则恢复不足。

### D42 安全屋门前留 ≥126u 平地 holding 段，门一开不上坡
- **规则**：安全屋出口与引坡之间先放一段平地，让队伍整队再动。
- **来源**：[实测·仓库常量] bridge C1-3 approach_hold=3.2m=126u（S9）；[文献] Dictionary Sanitizing：安全屋是近乎不可达的休整空间（S2）。
- **适用类型**：bridge / island / metro
- **可测判据**：安全屋门外沿行进方向 ≥126u 水平平地；平地结束后再接坡/梯；门朝向避开主来袭方向。
- **反例**：门一开就是上坡，残队出门即被后方 Mob 追上。

### D43 终局 Holdout 防守位配工具（油桶/气罐/手雷/机枪），位置可被全队依托
- **规则**：finale/mini-finale 的防守点放可强化的爆炸物与固定机枪。
- **来源**：[文献] Dictionary Holdout："a defensible position for the survivors in a finale or mini-finale…made more prominent by survivor tools such as propane tanks, gas cans, grenades, and the minigun"（S2）；[实测] A15 强制 Tank 距停机坪 3940u（S6）。
- **适用类型**：bridge / highrise / island / metro
- **可测判据**：Holdout 位 ≤256u 内配 ≥2 件爆炸物 +（可选）1 挺固定机枪；防守位 ≥2 个可站位点；撤离载具就绪前仅 1 只 Tank（A15/B02 规则）。
- **反例**：裸平地 finale 无任何工具，Dictionary 定义的 Holdout 不成立。

---

## 十、引导与可读性（Guidance & Readability）

### D44 引导手段优先级：灯光/色彩 40% > 几何构图 35%，物理屏障 95–98% 最高
- **规则**：冲突时以灯光/色彩引导为准，几何构图仅辅助，物理封死的路优先级最高。
- **来源**：[文献] LDB Wayfinding 表：composition/sightlines 35%、lighting/color 40%（"path implied by light placement (Left 4 Dead), visibly lit entrances and exits"）、in-world signage 40%、resources/breadcrumbs 80%、active threats 93%、static barriers 95–98%（S6-5）。
- **适用类型**：all
- **可测判据**：主路径入口/出口必须有可见照明（灯光引导）；几何造型只作补充；禁止通行处以 95–98% 级物理墙/深坑封死，不靠暗示。
- **反例**：只靠建筑造型"暗示"方向而不点亮出口，35% 以下的玩家读不到。

### D45 灯光引导三式：单点焦点 / 双灯框架 / 边界洗墙，主出口用前两种
- **规则**：用三种灯位把玩家引向出口，不用满铺均光。
- **来源**：[文献] LDB D6 Lighting：①Focal point 单点光指向特定点；②Focal frame 两盏相邻灯框住入口/出口，建议从框架垂直进入；③Path/boundary 射灯洗墙（S6-8）。
- **适用类型**：maze / metro / island / highrise
- **可测判据**：每个主出口配 1 个焦点光或一对框架光；通道边界用洗墙光界定；无灯段长度 ≤整章 1/3（承 L13，S7）。
- **反例**：全图一盏 env_fog 兜底（bridge 现状），出口无独立光锚，玩家找不到门。

### D46 引导依赖对比（颜色/形状/光/动），且玩家视线沿运动方向、不主动抬头
- **规则**：用对比制造焦点，把目标放在前进方向上，不指望玩家抬头找路。
- **来源**：[文献] LDB Wayfinding 三准则："Players look in the direction they are moving；Players don't look upwards unless something draws their eye；Players focus on contrast (in color, shape, lighting, movement)"（S6-5）。
- **适用类型**：all
- **可测判据**：目标门/光与周边背景存在明度或色相对比；目标位于前进方向 ±60° 内（承 L01 出生 60° FOV，S7）；需要抬头的高位目标须配光源/声效牵引。
- **反例**：把出口放在玩家头顶且无对比无照明，玩家走过不抬头则错过。

### D47 几何"引导线（leading lines）"不作为主引导手段
- **规则**：不用透视线/线条收敛来引导玩家，它不是可靠导航。
- **来源**：[文献] LDB Composition："Leading lines aren't actually effective…Literally every hallway you build will seem to converge in the distance (foreshortening)；A screenshot is not a level"（S6-7）。
- **适用类型**：all
- **可测判据**：blockout 中不以线条收敛作为唯一引导；几何引导只在灯光引导缺失时补位，不得替代 D45。
- **反例**：为截图构图拉的透视线在实玩中 99% 玩家看向别处（S6-7）。

### D48 冲突仲裁：物理屏障 > 灯光 > 标识 > 几何；矛盾时以高优先级为准并删除低优先级暗示
- **规则**：当多种引导信号互相矛盾，按 D44 优先级裁决，低优先级信号必须改掉，不并存误导。
- **来源**：[文献] LDB Wayfinding 百分比表（95–98% 物理 > 40% 灯光/标识 > 35% 几何，S6-5）；D46 对比准则。
- **适用类型**：all
- **可测判据**：若亮灯门与物理墙指向冲突，以物理墙为准并熄灭误导灯；同一交叉口不得出现两个同亮度引导指向不同路。
- **反例**：亮着的假门与真门并排，玩家选错后判地图误导。

---

## 十一、本机现状基线校准（n=15，[本机基线]，非官方标准，仅 P2 打分对照）

> 数据来自 `D:\L4D2_Work\_r517\map_audit_15.json` 与 `reports\r517_map_audit_static.md`（15 张定版 VMF，bridge 三关冻结未纳入）。下列"目标"是生成器改进方向，不是官方图标准，禁止当官方实测引用。

### D49 垂直层簇：maze 现状 3–4 簇，目标 ≥5 簇；highrise 现状 16 簇为上限参照
- **规则**：每章可走层簇数反映垂直变化，maze 类须从 3–4 提到 ≥5。
- **来源**：[本机基线] n=15：maze 剔顶盖后 4/4/3 簇；highrise 16；island 8/8/9；metro 10；wheat 9/15/19（S10）。
- **适用类型**：maze / highrise / island / metro / wheat
- **可测判据**：maze 层簇 ≥5；island/metro ≥8；highrise 保持 ≥12；单章不得只有"地 + 一层薄板"（maze 现状）。
- **反例**：maze_c3 剔顶盖后仅 3 层簇，等于一张平地，现状已被静态体检点名（S10）。

### D50 独特模型与材质家族：maze 现状 10–19 个模型/3 家族，目标 ≥25 模型/≥4 家族；全库家族上限 7
- **规则**：物件与材质家族是"有东西"的硬证据，不能靠墙面数量冒充。
- **来源**：[本机基线] n=15：maze 独特模型 19/11/10、家族 3/4/3；highrise 77–80 模型/6 家族；island 42/6；metro 59–68/6；wheat 32–48/5–7（S10）。
- **适用类型**：maze / wheat / island / metro / highrise
- **可测判据**：maze 独特模型 ≥25、材质家族 ≥4；其余类独特模型 ≥40、家族 ≥5；全图家族 ≤7（现状上限）；面数翻倍而模型数不增判为"墙多物少"。
- **反例**：maze_c3 面 10152 是 c1 两倍、独特模型仅 10 个，S10 明确"多出来的面全是墙体和地板，不是场景里的物件"。

### D51 点光计数不作判据，光照判据落在对比（直方图），不按灯数打分
- **规则**：禁止用"挂了多少盏灯"评光照，maze 灯多但画面仍平。
- **来源**：[本机基线] maze 93–134 盏点光（约 1 灯/75 面）而 island 13k 面仅 25–28 盏；S10 第三节第 3 条明确"灯数不能当判据"（S10）；[文献] D44/D45 灯光引导（S6-5、S6-8）。
- **适用类型**：all
- **可测判据**：P2 光照维度只评明暗对比/出口照明，不统计 light 实体数；具体直方图阈值由美术侧章节定。
- **反例**：按灯数打分，maze 会虚高通过而实拍照样发平（S10 原文）。

### D52 细节密度（面/千平方单位）不得用"墙多"冒充，密度高≠细节多
- **规则**：面密度只反映几何分割，区分"装饰物件"与"墙体"后再评。
- **来源**：[本机基线] wheat_c1 0.06 面/ku²（一块地+几道墙）；maze_c3 0.35、wheat_c3 0.20 为全库最高但来自墙多（S10 第三节第 4 条）。
- **适用类型**：all
- **可测判据**：P2 评细节时按 prop_static/prop_dynamic 实体计数，不按面数；面/ku² 仅作辅助参考。
- **反例**：把 maze_c3 的高密度当成细节丰富，实为墙多。

---

## 十二、来源支撑对照表（实测 / 文献 / 弱样本 / 本机基线）

| 编号 | 支撑类型 | 样本量/口径 | 置信 | 备注 |
|---|---|---|---|---|
| D01 | [文献·推导] | Dictionary 50ft + TF2Maps 区间推导 | 6/10 | 中/大档分界无官方实测 |
| D02 | [文献] | Dictionary 原文 | 9/10 | — |
| D03 | [文献] | Dictionary + LDB Encounter | 8/10 | — |
| D04 | [文献] | LDB Encounter + Dictionary | 8/10 | — |
| D05 | [文献] | Dictionary KOTH/Fish in a Barrel | 9/10 | — |
| D06 | [文献] | LDB Encounter/Composition | 8/10 | — |
| D07 | [文献]+[弱样本] | VDC + L03(n=4) | 6/10 | 弱样本宽度 ±30% |
| D08 | [文献] | VDC + LDB Metrics | 8/10 | VDC 为 HL2/CSS 口径 |
| D09 | [弱样本] | L05(n 定性) | 5/10 | 长度未实测 |
| D10 | [文献] | Dictionary Tube | 8/10 | — |
| D11 | [弱样本]+[文献] | L16(R494 n=2) | 5/10 | 新样本 n=0 |
| D12 | [文献]+[弱样本] | VDC + L03 | 6/10 | 纵深为合并推导 |
| D13 | [文献] | LDB Cover | 7/10 | — |
| D14 | [文献] | Dictionary + LDB | 8/10 | — |
| D15 | [实测] | A05/A06(桥 8 簇) | 7/10 | 仅桥类硬数值 |
| D16 | [弱样本] | L12(n=21) | 6/10 | — |
| D17 | [文献] | VDC(HL2/CSS) | 7/10 | L4D2 未实测 |
| D18 | [文献]+[实测·仓库常量] | VDC/LDB + C1-1 | 7/10 | — |
| D19 | [文献]+[弱样本] | VDC + C3-1 | 6/10 | — |
| D20 | [实测] | A16(6084 区域)+C2-5 | 8/10 | 桥类 |
| D21 | [文献·跨作 TF2]+[实测] | TF2Maps + A17 | 6/10 | TF2 数值非 L4D2 |
| D22 | [实测]+[弱样本] | A08(69 簇)+L06 | 7/10 | 桥类 |
| D23 | [文献] | Dictionary Masking | 8/10 | — |
| D24 | [文献] | TF2Maps + LDB | 7/10 | — |
| D25 | [文献] | LDB Composition | 8/10 | — |
| D26 | [文献·跨作 U4 换算] | LDB Cover 1.75/1.25/0.5m | 6/10 | 第三人称游戏换算 |
| D27 | [文献] | LDB Cover | 8/10 | — |
| D28 | [文献] | LDB Cover breakable | 7/10 | 无 L4D2 实测 |
| D29 | [实测]+[文献] | A09(146 掩体)+LDB | 8/10 | 桥类 |
| D30 | [文献]+[文献] | LDB Cover + VDC | 8/10 | — |
| D31 | [弱样本] | L16 | 5/10 | — |
| D32 | [文献]+[实测] | GDC + A05/A06 | 8/10 | — |
| D33 | [文献] | Dictionary One-Way/Return | 8/10 | — |
| D34 | [文献] | Dictionary Capillaries | 8/10 | — |
| D35 | [文献]+[实测] | GDC PDF + A17 | 8/10 | 30–45s 为 L4D1 口径 |
| D36 | [文献]+[实测] | GDC/AIIDE + A17 | 8/10 | — |
| D37 | [文献]+[实测] | GDC + A15 | 8/10 | — |
| D38 | [文献] | LDB Pacing(引 Valve) | 8/10 | 无占比百分比 |
| D39 | [文献] | GDC PDF | 9/10 | — |
| D40 | [实测] | A04(4 图 6 组节点) | 8/10 | 秒数为 220u/s 假设推算 |
| D41 | [实测] | A05/A06/A07 | 8/10 | — |
| D42 | [实测·仓库常量]+[文献] | C1-3 + Dictionary | 7/10 | — |
| D43 | [文献]+[实测] | Dictionary + A15 | 8/10 | — |
| D44 | [文献] | LDB Wayfinding 表 | 8/10 | — |
| D45 | [文献] | LDB D6 Lighting | 7/10 | — |
| D46 | [文献] | LDB Wayfinding | 8/10 | — |
| D47 | [文献] | LDB Composition | 8/10 | — |
| D48 | [文献] | LDB Wayfinding | 8/10 | — |
| D49 | [本机基线] | n=15 | 6/10 | 目标为生成器自定 |
| D50 | [本机基线] | n=15 | 6/10 | 同上 |
| D51 | [本机基线]+[文献] | S10 + S6-5/8 | 7/10 | — |
| D52 | [本机基线] | S10 | 7/10 | — |

统计：[实测] 11 条（D15、D20、D22、D29、D32、D35、D36、D37、D40、D41、D43）；[文献] 31 条；[弱样本] 6 条（D07、D09、D11、D12、D16、D19）；[本机基线] 4 条（D49–D52）；跨作推导未单列，已在条内标注。

---

## 十三、UNVERIFIED：未取得原文/无可靠数值的候选条目（不计入正文规则）

| 候选主张 | 缺什么 | 现状来源 | 信心 | 扣分说明 |
|---|---|---|---|---|
| 战斗/安静/探索 beat 的时长占比百分比 | Valve 未公布比例，LDB 只给四类交替定性 | 无 | 4/10 | 扣分：任何百分比都是编造，正文 D38 只写定性 |
| 狙击位/被狙击位的暴露时长（秒） | 无任何官方或指南给出秒数 | 无 | 3/10 | 扣分：无法量化，不写 |
| 官方室内战斗房间小/中/大实测尺寸 | 本机只测了桥（A 报告），未解析室内 BSP 房间几何 | A 报告自述未测室内 | 5/10 | 扣分：D01 中/大档为推导，标 6/10 |
| VDC《Checkpoints and Safe Rooms》官方安全屋尺寸/配置清单 | developer.valvesoftware.com 被 Anubis 反爬拦截，web 不可达 | 无原文 | 4/10 | 扣分：安全屋尺寸不给数值，D40/D42 仅用 A04 实测间距 |
| VDC《Panic Events》《L4D Design Theory》页数值 | 同上 Anubis 拦截 | 无原文 | 4/10 | 扣分：crescendo 波次时序 A 报告已注明未解包 VPK，不写 |
| LDB `process/combat/balance.md`（choke 公平性、对称选项、no man's land） | 本站合规拦截，.md 直链取不到 | 无原文 | 5/10 | 扣分：choke 对称公平只写定性 D14，不给数值 |
| LDB `process/layout/flow/verticality.md`（楼梯/平台量化建议） | 合规拦截未取得 | 无原文 | 5/10 | 扣分：垂直度数值只用 VDC/LDB Metrics/C1-1 |
| 可破坏掩体摧毁后的通路宽度变化 | 无 L4D2 实测或指南数值 | 无 | 4/10 | 扣分：D28 只写"露出新通路/射角"，不给宽度 |
| L4D2 幸存者官方精确移动速度（u/s） | 仅社区 cvar 指南/插件默认 220，无官方 cvar 文档 | S12 社区弱源 | 5/10 | 扣分：D40 秒数明确标注为 220u/s 假设推算 |
| 官方安全屋补给配置清单（医疗包/弹药数量） | VDC 页被拦，A 报告仅实测簇间距 | 无原文 | 4/10 | 扣分：D41 只给间距不给数量 |

---

## 十四、P2 逐图打分判据清单（仅列 ID + 阈值 + 单位，供直接做打分表）

> 类型列：all / island / wheat / maze / highrise / metro / bridge。阈值中"桥类"仅限 bridge。

| 判据ID | 阈值 | 单位 | 类型 |
|---|---|---|---|
| D01 | 小室 D≤800；中室 800<D≤1600；大场 D>1600 | u（内接圆直径） | all |
| D02 | 小室开口 N≤2；单开口净宽 ≤128 | 个 / u | maze/metro/highrise/island |
| D03 | 中室可换站位 ≥2 且间距 128–512；大场单侧连续依托 | 处 / u | all |
| D04 | 退路 ≥1 条，前段 128u 不与主入口同侧，宽 ≥48 | 条 / u | all |
| D05 | 高台双向通路 ≥2 条；单向位面积 ≤20% | 条 / % | highrise/island/bridge/wheat |
| D06 | 战斗区前 ≤256u 设 foothold，可视 ≥50% 行走面 | u / % | highrise/island/metro/bridge |
| D07 | 侧身缝 48–64；通行巷 64–96；主街 96–160；开阔 >320；极限缝 ≥33 | u（净宽） | all |
| D08 | 主通道 h≥128；站立受压 73–128；蹲洞 37–73 且 ≤256 | u（净高） | metro/maze/highrise/island |
| D09 | 直段 590–1575；同向连弯 ≤2；无转折直段 ≤1575 | u / 次 | maze/metro/island/wheat |
| D10 | 分支点 ≥2 支路，长差 ≤50%，Tube 宽 ≥64 | 条 / % / u | metro/island/bridge/highrise |
| D11 | 死巷 L≤主线段×0.30 且 ≤480；末端 32u 内有拾取/凹位 | u | all |
| D12 | Choke 宽 48–128；纵深 96–256 | u | maze/metro/bridge/island |
| D13 | 卡点两端 64u 内半身掩体 ≥1 个，留净 ≥48 | u / 个 | maze/metro/bridge |
| D14 | 卡点 NAV 度数 ≥3；绕行支路宽 ≥48、长 ≤卡点×2 | 度 / u | bridge/island/highrise/metro |
| D15 | 桥类卡点到补给簇 ≤2400；非桥待测 | u | bridge/island/metro |
| D16 | 单 leg 高差 1–2 处；层簇 ≤2；连续两 leg 不全平 | 处 / 层 | all |
| D17 | 踏步 ≤18；可跳台 18<h≤20 且台宽 ≥32；>56 不可翻 | u | all |
| D18 | 楼梯 30–35°（rise/run 0.577–0.700）；极限 ≤45.573°；引坡 ≤0.09；每 12–16 踏步平台 ≥128 | ° / 比值 / u | highrise/metro/bridge/island |
| D19 | 单跳口 60–90；90–176 配跨法道具；>176 绕行；禁连跳 | u | bridge/island/highrise |
| D20 | 双层 Δz 300–340；层间通道 ≥2 | u / 条 | bridge/highrise/metro |
| D21 | 近战 ≤256；交火 256–1028；狙击 1028–2048；>2048 线 ≤2 | u | all |
| D22 | 桥类掩体间距中位 ≤256、p90 ≤475；非桥 200–400 | u（中位/p90） | bridge/wheat/island/metro |
| D23 | Masking 厚 64–256，视线穿透 <30%，每段 ≤2 处 | u / % / 处 | wheat/island/maze |
| D24 | >1028u 视线中段 ≥1 遮挡切成两段 ≤1028 | u / 处 | highrise/bridge/island |
| D25 | >512u 视线逐条登记用途，无用途删除 | u / 条 | all |
| D26 | 半身 39–49；全身 ≥69；非掩体 ≤20；半:全 ≈2:1 | u（高） | all |
| D27 | 掩体宽 ≥64，四项属性（高宽实朝）齐备 | u / 项 | all |
| D28 | 可破坏掩体 ≤2/区，破坏后 64u 内露新通路/射角 | 个 / u | maze/metro/island |
| D29 | 桥类 7–10 个/1000u（桥头 ≤7）；间隙 ≥32；>500u 内 ≤12 个 | 个/1000u / u | bridge/wheat/island |
| D30 | freestanding 四周 ≥64；directional 端头 ≥48；中央不压 <48 | u | all |
| D31 | 支线 L≤主线×0.30 且 ≤480 | u | all |
| D32 | 消耗品在末端 32u；二级 cache 2–4 候选、距主线 ≥128 | u / 个 | all |
| D33 | One-Way ≤2 处/图，落差 ≥64 无回攀；默认原路可退 | 处 / u | highrise/island/bridge/metro |
| D34 | 每个 Capillary 登记功能标签（躲怪/回血/避特感/救援柜） | 标签 | maze/metro/island/highrise |
| D35 | 强遭遇间安静过渡段 ≥30s 步行长（参考 ≈6600u@220u/s，非硬阈值） | s / u | all |
| D36 | 队后留可刷怪候选区；不写死触发点 | 区 | all |
| D37 | Boss 点沿主线均匀、相邻不同类；强制 Tank 75–82%、距终点 3900–4000 | % / u | bridge/highrise/island |
| D38 | 四类 beat 均出现；首 beat=Explore；末 beat 强度 ≤峰值 | 类 / 定性 | all |
| D39 | VMF 无固定时间刷怪 trigger | 项 | all |
| D40 | 普通关 8100–9400；室内 finale 2400–3000；短 finale 800–1500 | u（沿轴） | all |
| D41 | 长段补给簇中位 1500–1600；短关 150–200（p90≤700）；急救包 1500–2300 | u（中位） | bridge/island/metro/highrise |
| D42 | 安全屋外平地 ≥126；门避主来袭向 | u | bridge/island/metro |
| D43 | Holdout 256u 内爆炸物 ≥2；站位 ≥2；就绪前仅 1 Tank | u / 个 | bridge/highrise/island/metro |
| D44 | 主出口必有照明；禁行路物理封死；几何仅辅助 | 定性 | all |
| D45 | 主出口配焦点光/框架光；无灯段 ≤整章 1/3 | 处 / 比例 | maze/metro/island/highrise |
| D46 | 目标在前进方向 ±60° 内且有明暗/色相对比 | ° / 定性 | all |
| D47 | 不以 leading lines 作唯一引导 | 定性 | all |
| D48 | 冲突按 物理>灯光>标识>几何 仲裁，删低优先级暗示 | 定性 | all |
| D49 | maze 层簇 ≥5；island/metro ≥8；highrise ≥12 | 簇 | maze/highrise/island/metro/wheat |
| D50 | maze 模型 ≥25/家族 ≥4；其余模型 ≥40/家族 ≥5；家族 ≤7 | 个 | maze/wheat/island/metro/highrise |
| D51 | 光照不按 light 实体数打分，只评对比/出口照明 | 定性 | all |
| D52 | 细节按 prop 实体计数，不按面/ku² | 个 | all |

---

## 十五、来源 URL 清单（逐条可复核）

- **S1** VDC《Dimensions (Half-Life 2 and Counter-Strike: Source)/en》：玩家碰撞 32×32、站立 72/蹲 36、眼高 64/28、门 48×108、走廊 64×128、最小路径 33/46、台阶 18、梯度 45.573°、跑跳 176、掉落 185:415。https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en
- **S2** Valve 官方博客 Phil Co《12 Terms from the Left 4 Dictionary》（2010-03-19，Close Quarters/Narrow Flow/Wide Flow/Capillaries/Masking/Tube/King of the Hill/Fish in a Barrel/One-Way/Return/Holdout/Sanitizing）。https://www.l4d.com/blog/post.php?id=3623
- **S3** Mike Booth, GDC 2009《Replayable Cooperative Game Design: Left 4 Dead》官方 PDF（ADP 四态、Mob 90–180s、Boss 沿 escape path、禁脚本触发、Weapon Cache/Scavenge Items）。https://cdn.cloudflare.steamstatic.com/apps/valve/2009/GDC2009_ReplayableCooperativeGameDesign_Left4Dead.pdf
- **S4** Mike Booth, AIIDE 2009《The AI Systems of Left 4 Dead》slides（Mob 20–30、75% 从后、Sustain Peak 3–5s、Relax 30–45s、Boss 三选一不重复），Valve 出版物索引 https://www.valvesoftware.com/en/publications ；可读镜像 https://device.report/m/5dfbc6b9b0da092b6d849092355e85f87ec8b4f3d1b02d6ee51315a9fcb2bf46
- **S5** 同 S2（Dictionary 术语定义）。
- **S6** 本机实测与本仓库报告：
  - S6-1 LDB《Pacing》：Valve 四类 beat（Explore/Combat/Choreo/Puzzle）、start slow、alternate、avoid max final。https://book.leveldesignbook.com/process/preproduction/pacing
  - S6-2 LDB《Encounter》：foothold、三种开场、enemy palette 1–3 类、door problem。https://book.leveldesignbook.com/process/combat/encounter
  - S6-3 LDB《Cover》：高/低/非掩体 1.75/1.0–1.25/≤0.5m、四属性、breakable、less cover better、directional/freestanding。https://book.leveldesignbook.com/process/combat/cover
  - S6-4 LDB《Metrics》：Source bbox 32×72/眼 64、最小厅 64、门 56×112、台阶 8×12in、楼梯 30–35°、每 12–16 踏步平台。https://book.leveldesignbook.com/process/blockout/metrics
  - S6-5 LDB《Wayfinding》：三准则、aid 百分比（构图 35/灯光色彩 40/标识 40/breadcrumb 80/威胁 93/屏障 95–98）。https://book.leveldesignbook.com/process/blockout/wayfinding
  - S6-7 LDB《Composition》：sightline/vista/approach、leading lines 无效。https://book.leveldesignbook.com/process/blockout/massing/composition
  - S6-8 LDB《D6 lighting》：focal point/focal frame/path-boundary。https://book.leveldesignbook.com/process/lighting/d6-lighting
  - S6（实测）`reports\r517_design_A_official.md` A01–A17（桥/三对照图 BSP/NAV 只读解析 + director_gauntlet.nuc）。
- **S7** `reports\r515_solo_route_laws.md` L01/L03/L04/L05/L06/L12/L13/L16（视频抽帧弱样本，n 见各条）。
- **S8** `reports\r517_design_C_custom_bridge.md`（9 视频 33 帧画面相对估计，±30%）。
- **S9** `reports\r517_bridge_design_laws.md`（C1-1 坡比 ≤0.09、C1-3 平地 126u、C2-4 窄道 40–71u、C2-5 双层 300–340u、C3-1 跳口 60–90u、G6 拐角见光 128u、G7 高差节奏）。
- **S10** `D:\L4D2_Work\_r517\map_audit_15.json` + `reports\r517_map_audit_static.md`（n=15 静态体检底表）。
- **S12** 社区 cvar 弱源：AlliedModders Survivor Utilities 插件默认跑速 220（社区口径，非官方文档）。https://forums.alliedmods.net/printthread.php?t=335683
- **S13** TF2Maps.net《[GUIDE] Scale and your map》（64–256 满伤/1028 减半/2048 狙击、室内 256–1028、开阔 1028–2600、垂直 64/128/192/256，TF2 跨作参照）。https://tf2maps.net/threads/guide-scale-and-your-map.12605/

## 信心指数（本章整体）

- 整体信心：**7.5/10**。
- 高于 7 的部分：官方 Dictionary 术语、GDC/AIIDE 节拍数值、VDC 尺度、A 报告桥类实测、LDB 各章定性框架。
- 低于 7 需扣分部分：D01 房间中/大档分界为推导（6/10）；D07/D12 弱样本宽度 ±30%（6/10）；D26 掩体高度为 Uncharted 第三人称换算（6/10）；D21 距离档为 TF2 跨作参照（6/10）；D35/D40 秒数为社区速度假设推算（5–6/10）；D49–D52 为生成器自定目标非官方（6/10）。
- 明确不写：beat 时长占比百分比、狙击暴露秒数、官方安全屋尺寸、crescendo 波次时序、balance.md/verticality.md 数值（见第十三节）。
