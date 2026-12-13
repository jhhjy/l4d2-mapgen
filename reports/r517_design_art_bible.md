# r517 设计与美术圣经（合并可执行稿）

> 合并自 `r517_design_art_bible_design.md`（D01–D52）与 `r517_design_art_bible_art.md`（A01–A58）。本稿只保留**可回源、带单位阈值、有适用类型、有反例**的条目；被删条目见文末《删除清单》，未取得原文者进附录 B 且不得用于 P2 打分。
>
> 口径：长度单位 Source unit（u），1 m = 39.3701 u（1u=1in=2.54cm，换算见 `reports\r517_design_B_engineering.md` 第58行）；建筑刻度 1ft=16u 仅 VDC 几何参照。所有判据必须能在 VMF/NAV/实体表中量出数值。
> 来源三类：(a) 可点开 URL / 官方文档 / 书籍；(b) 官方 BSP/NAV 只读实测（写明图名或样本量）；(c) 本机实测（写文件路径）。弱样本（视频抽帧 n 小、±30%）保留原标注，不作硬标准。
> 适用类型：island 海岛 / wheat 麦田 / maze 篱径迷宫 / highrise 在建高层 / metro 地下地铁 / bridge 公路桥；六类全适用写 all。
> 纪律：禁止用"加杂物/补细节"替代设计；任何"丰富度"要求必须落到可测维度（独特模型数、材质家族数、prop 实体计数、光源比、面密度）。

## 合并统计（验收数字）

- 正文规则合计 **86 条**：设计侧 D 系列 47 条，美术侧 A 系列正文 39 条；反例库 A42–A58 共 17 条单列，不计入正文。
- 删除/合并 **7 条**：重复冲突合并 5 条（D31→D11、D47→A07、D48→D44、A08→D06、A31→D50）；无独立量化阈值、作为打分口径移入附录 C 说明 2 条（D51、D52）。无来源 0 条、无适用类型 0 条、无反例 0 条。
- 附录 B「未取得原文的条目」**16 条**（设计 UNVERIFIED 10 + 美术未取得 6），一律不得用于 P2 打分。
- 附录 C「P2 打分判据清单」**86 行**（每条正文至少 1 行；一对多处已拆行）。

---

# 第一部分　设计侧 · 空间语法

## 一、战斗房间（Combat Room）

### D01 战斗房间按内接直径分三档：小室 ≤800u / 中室 800–1600u / 大场 ≥1600u
- **规则**：一场遭遇战的封闭战斗区按可四面环视的内接圆直径分小、中、大三档，禁止用"一个大空房"替代分档。
- **来源**：[文献·推导] Valve《Left 4 Dictionary》Close Quarters"infected can get within 50 feet（≈800u，1ft=16u）before they are vulnerable"（https://www.l4d.com/blog/post.php?id=3623 ）；中/大档分界 1600u 由 TF2Maps 指南"室内 256–1028u、开阔 1028–2600u"（https://tf2maps.net/threads/guide-scale-and-your-map.12605/ ）与 Dictionary Wide Flow 定性合并推导，非官方实测。
- **适用类型**：all
- **可测判据**：房间可行走面内接圆直径 D：小室 D≤800u；中室 800u<D≤1600u；大场 D>1600u。用 NAV 主块凸包或笔刷包围盒沿水平轴量。
- **反例**：D<320u 的房间 4 人无法侧移躲闪 Hunter 扑击，全队挤成一团被 Boomer 一口喷中；D>3200u 的无遮挡大空场使队伍无法互相掩护，与 Dictionary Wide Flow"队伍贴一侧走才有依托"的定义矛盾。

### D02 小室（Close Quarters）入口 ≤2 个，且全队只需覆盖前/后两个方向
- **规则**：小室的门/开口数量压到 ≤2，使 3–4 人小队可按"第一人前、第二人后、其余休整"分工覆盖。
- **来源**：[文献] Valve《Left 4 Dictionary》Narrow Flow："the survivors can cover by only looking forward and backward…the first can cover the front, a second can cover the back"；Close Quarters 条："the survivors don't have too many entrances to cover"（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：maze / metro / highrise / island（室内段落）
- **可测判据**：小室（D≤800u）开口数 N≤2；每个开口净宽 ≤128u；任两开口之间不得形成第 3 条可通行缝（≥33u 即计为开口，见 D07）。
- **反例**：小室开 3–4 个门时，小队无法分配覆盖方向，侧后方随时进怪，玩家不敢在室内换弹/回血，房间被弃用。

### D03 中室至少布置 2 个可互换的站位，大场至少贴一侧连续依托
- **规则**：中室内部放 ≥2 个可轮换的射击/躲体位点；大场（Wide Flow）沿队伍行进侧留一条连续依托边（墙/车列/护栏），不允许四面全空。
- **来源**：[文献] Dictionary Wide Flow："Survivor teams can stick to one side of a Wide Flow area so that they have at least one protected side"（https://www.l4d.com/blog/post.php?id=3623 ）；站位轮换依据 LDB Encounter"foothold：give the player an opportunity to survey the arena before the fight"（https://book.leveldesignbook.com/process/combat/encounter ）。
- **适用类型**：all
- **可测判据**：中室内可站立掩体/墙角位 ≥2 处且彼此间距 128–512u；大场沿行进轴单侧 100% 长度内有 ≥64u 高的连续依托面（墙/车队/栏杆），对侧可敞开。
- **反例**：大场四面无依托时，玩家进场即被四面八方 Mob 围住，Dictionary 明确这不是 Wide Flow 而是失控空地。

### D04 每间战斗房必须有一条不经过敌人正面的退路
- **规则**：开战房间至少留 1 条撤离通路，通向侧/后方，与敌人主要来袭方向夹角 ≥90°。
- **来源**：[文献] LDB Encounter：玩家需"create an escape plan in case the fight turns against them"，否则"the player will just fight unimaginatively from the doorway without committing"（https://book.leveldesignbook.com/process/combat/encounter ）；Dictionary Capillaries："a great place to duck into during a mob"（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：all
- **可测判据**：从房间任一战斗位出发，存在 ≥1 条 NAV 连通退路，其前段 128u 内不与主来袭通道（入口）同侧；退路宽度 ≥48u。
- **反例**：房间只有一个门且正对刷怪方向，残血队无侧退位置，被堵门打死，玩家会认为房间"没有给打法空间"。

### D05 战斗房内的可用高地（King of the Hill）必须敌我双向可达
- **规则**：房内若设高台/屋顶优势位，感染方也应有路登上（可双向到达），禁止做成只对生还者有利的单向高台。
- **来源**：[文献] Valve《Left 4 Dictionary》King of the Hill："King of the Hill areas allow both the survivor and infected teams to get to a higher elevation"；对照条 Fish in a Barrel（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：highrise / island / bridge / wheat
- **可测判据**：高台 NAV 连通面 ≥2 条上下通路（梯/坡/跳点）；若做成 Fish in a Barrel 单向位，其面积 ≤房间 20% 且不设补给。
- **反例**：唯一高台只有生还者能上、特感上不来，对局变成单方面清怪，Dictionary 称此为 Fish in a Barrel 且"usually means the survivors can't get back up to it when they move on"。

### D06 进入大场/中室/竞技场前设一处可远眺侦察的 foothold（vista）
- **规则**：复杂战斗区之前留一个高处/门槛观察点，让玩家先看清布局再决定怎么打；远景段本身不刷怪。（合并自原 A08"vista 先于竞技场"，取更严阈值。）
- **来源**：[文献] LDB Encounter Method 3"Vista with one-way entrance…observable from a vista…The player can collect information, form a plan"；LDB Composition"a vista is an exceptionally deep scene composition that offers an overview of the next area"（https://book.leveldesignbook.com/process/combat/encounter ；https://book.leveldesignbook.com/process/blockout/massing/composition ）。
- **适用类型**：highrise / island / metro / bridge
- **可测判据**：战斗区入口前 150–256u 处设观察位（高台/坡/出口）；从该位沿视线可看到战斗区 ≥60% 的可行走面；观察位到竞技场地面高差 40–160u；观察位与场地之间允许隔墙但不得全遮挡；远景段不刷怪。
- **反例**：玩家直接撞进空房才触发 ambush（Method 2），反复试死会显得 unfair；无 foothold 的大场会被玩家当成"门口蹲打"而不用房间；一开门直接进 Tank 房、无任何预判视野。

## 二、走廊与连接（Corridor & Connection）

### D07 通行净宽分四档：侧身缝 48–64u / 通行巷 64–96u / 主街 ≈128u / 开阔场 ≥320u
- **规则**：通道按可并行人数分四档，最小通行宽度不得低于 VDC 极限 33u（轴向）/46u（45° 墙）。
- **来源**：[文献] VDC Minimum Path Size：轴向 33u、45° 墙 46u、skew 65u，高 37u（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ）；[弱样本] L03 画面估计：侧身缝 48–64、通行巷 64–96、主街 ≈128、开阔场 ≥320（n=4，6/10，`reports\r515_solo_route_laws.md` L03）。
- **适用类型**：all
- **可测判据**：沿通道轴向 100u 分箱量两侧碰撞面净距 w：侧身缝 48≤w<64（单人）；通行巷 64≤w<96（单人可错身）；主街 96≤w≤160（双人并行）；开阔场 w>320。任何可通行缝 w<33u 判为不可走。
- **反例**：w<48u 的"缝"在 L03 样本里仅容单人贴墙通过，Hunter 可在缝口单向堵死；w=33u 极限缝无法让 bot 队列通过。

### D08 走廊净高：正常 128u，站立通过下限 73u，蹲行下限 37u
- **规则**：主走廊净高取 VDC 正常值 128u；受压段（管道/矮洞）站立不得低于 73u，必须蹲行的洞不得低于 37u。
- **来源**：[文献] VDC：normal corridor 128u 高；Overhead Obstacle Height 站立 73u、蹲行 37u（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ）；LDB Metrics：Source 门 56×112、最小厅宽 64（https://book.leveldesignbook.com/process/blockout/metrics ）。
- **适用类型**：metro / maze / highrise / island
- **可测判据**：主通道顶板到地面 h≥128u；站立受压段 73u≤h<128u；蹲行洞 37u≤h<73u 且长度 ≤256u；h<37u 判为不可通行。
- **反例**：h<73u 的长通道逼全队蹲行（速度 75u/s），被 Mob 追上时无法转身跑，房间/通道被弃。

### D09 直段约 15–40m（590–1575u）后安排一次转折，连续同向拐弯 ≤2 次
- **规则**：长直道后必须转折，禁止一条直线铺到底，也禁止连续 S 弯堆叠。
- **来源**：[弱样本] L05："直段约 15–40m 后安排一次转折；连续同向拐弯不超过 2 次；禁止长直道或连续 S 弯堆叠"（定性，长度未实测，5/10，`reports\r515_solo_route_laws.md` L05，n=3 未量长）。
- **适用类型**：maze / metro / island / wheat
- **可测判据**：相邻两次转向之间的直段长 L：590u≤L≤1575u（15–40m 换算，1m=39.37u）；连续同向（同左或同右）拐弯 ≤2 次；无转折直段 >1575u 判违规。
- **反例**：>1600u 无转折直道使玩家提前架枪、无遭遇意外感；连续 S 弯使队伍脱节、bot 卡住。

### D10 主通道旁至少留 1 条 Tube（可穿行/可绕行二选一的平行段）
- **规则**：主线在分支点提供"穿过去"或"绕过去"两条等价路，通常穿 Tube 更安全。
- **来源**：[文献] Valve《Left 4 Dictionary》Tube："You can go around or travel through the Tube to continue toward your goal…Going through the Tube is usually safer for the survivor team"（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：metro / island / bridge / highrise
- **可测判据**：每个分支点 ≥2 条 NAV 连通支路通向同一下游节点；两支路长度差 ≤50%；Tube 内净宽 ≥64u。
- **反例**：只有一条路时队伍无法分流探路，Dictionary 指出 Tube 的价值正是"teams can get split up exploring this space"。

### D11 单通死巷（Capillary）长度封顶 ≤主线段 30% 且 ≤480u，末端必须有拾取或藏身功能（合并 D31）
- **规则**：偏离主线的支线/死巷是短距离偏离，不是第二主线；长度封顶，末端放补给/可躲怪位，不做无意义死路。（合并原 D31"支线长度"条，阈值取并集。）
- **来源**：[弱样本] L16："支线长度 ≤ 主线段 30%；死巷长度封顶；每条支线末端放补给/拾取"（新样本 n=0，继承 R494 n=2，5/10，`reports\r515_solo_route_laws.md` L16）；[文献] Dictionary Capillaries 定性（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：all
- **可测判据**：死巷/支线长 L ≤ 接驳主线段长 ×0.30，且 L 上限 480u；末端 32u 内有拾取物或可容 1 人蹲避的凹位；超过 480u 或超过主线段 30% 的"支线"改标为分支主线，走 D10 Tube 规则。
- **反例**：>480u 的空死巷只浪费时间，玩家不进；无末端奖励的死巷被玩家判定为"假路"后全图忽略；>800u 的"支线"实质是第二条主路，导致队伍分叉后无法汇合。

## 三、Choke Point（卡点）

### D12 Choke 净宽上限 128u、下限 48u，纵深 96–256u
- **规则**：卡点是收窄到只能单列/双列通过的过渡段，宽度压在 48–128u，长度 96–256u。
- **来源**：[文献] VDC normal door 48u 宽、normal corridor 64u（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ）；Dictionary Narrow Flow 定性（https://www.l4d.com/blog/post.php?id=3623 ）；[弱样本] L03 侧身缝 48–64u、通行巷 64–96u（`reports\r515_solo_route_laws.md`）；纵深 96–256u 由 L03 分档与 C 报告画面估计合并，非实测。
- **适用类型**：maze / metro / bridge / island
- **可测判据**：卡点段净宽 w：48u≤w≤128u；段长（纵深）d：96u≤d≤256u；w<48u 为纯侧身缝（仅特感/单人），w>128u 不再是卡点。
- **反例**：w>160u 的"卡点"失去收束作用，两侧可散开，不产生防守压力；w<33u 连单人都无法稳定通过。

### D13 Choke 两侧各配 ≥1 个半身掩体，掩体面朝向通道轴线
- **规则**：卡点两端口内侧各放一个可挡半身的掩体，供过门时探头/缩头。
- **来源**：[文献] LDB Cover：掩体四属性 Height/Width/Solidity/Facing；directional cover"limits possible angles"（https://book.leveldesignbook.com/process/combat/cover ）。
- **适用类型**：maze / metro / bridge
- **可测判据**：卡点两端 64u 内各 ≥1 个掩体，掩体高 39–49u（半身，见 D26），其正面朝向通道来向；掩体不得堵死通道（净留 ≥48u）。
- **反例**：裸通道口无掩体，过门者直接暴露在两端枪线/怪群下，过门变成赌命。

### D14 Choke 旁必须有 ≥1 条平行绕行路，可绕开卡点而不被卡死
- **规则**：卡点不是唯一通路，旁边留平行支路让队伍可选择绕开。
- **来源**：[文献] Dictionary Tube（https://www.l4d.com/blog/post.php?id=3623 ）；LDB Encounter"variety: ideally, not just one specific solution or best strategy"（https://book.leveldesignbook.com/process/combat/encounter ）。
- **适用类型**：bridge / island / highrise / metro
- **可测判据**：卡点节点在 NAV 图中度数 ≥3（进、出、绕）；绕行支路净宽 ≥48u，长度 ≤卡点段 2 倍。
- **反例**：唯一通道被 Tank 堵死全队无路可走，违反"encounter 支持多种战术"。

### D15 Choke 到最近补给簇的距离不超过主线补给间隔的 1.5 倍
- **规则**：卡点前后可在合理距离内拿到补给，避免卡点战后无资源。
- **来源**：[实测] A05/A06 桥补给簇中位 1589u（8 簇，区间 178–3638u）；弹药点 270–1600u（`reports\r517_design_A_official.md` A05/A06，`ent_geom2.json` weapon_spawn）。
- **适用类型**：bridge / island / metro
- **可测判据**：卡点沿主线到最近补给簇（武器/弹药）d ≤2400u（1589×1.5，桥类基准）；非桥类按各自段落补给间隔 1.5 倍，无实测值时不设硬阈值，标待测。
- **反例**：卡点后 >3000u 无补给，战后残队无法恢复，被迫退回复读旧路。

## 四、高低差与垂直度（Elevation & Verticality）

### D16 每战役分段设 1–2 处高差，单 leg 不叠三层
- **规则**：一段路线内安排 1–2 处抬升/下沉，禁止全平层，也禁止一段内连叠三层爬升。
- **来源**：[弱样本] L12："每战役分段 1–2 处高差；连续两段不得全平层，也不在一段内叠三层以上爬升"（n=21，`reports\r515_solo_route_laws.md` L12）；bridge 法则 G7 同口径（`reports\r517_bridge_design_laws.md` G7）。
- **适用类型**：all
- **可测判据**：单 leg（两节点间）垂直变化次数 n=1–2；连续两 leg 不得 z 差均 <64u；单 leg 内爬升层簇 ≤2。
- **反例**：整章一张平板铺到底，无抬头/低头动作，L12 样本中此类被判定为"无节奏"。

### D17 可步行台阶踏步高 ≤18u，跳跃可上高度 20u（站立 +跳）
- **规则**：无需跳跃可走上去的台阶踏步高 ≤18u；需助跳的台阶 ≤20u（HL2/CSS 口径）。
- **来源**：[文献] VDC Ground Obstacle Height 18u；Jumping 表 Standing Step+Jump=20u（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ；注：VDC 数值仅在 HL2/CSS 单测，L4D2 未保证相同）。
- **适用类型**：all
- **可测判据**：普通踏步 rise≤18u；可跳上台面高度 18u<h≤20u 且台面宽 ≥32u；h>56u（+Jump-Crouch 上限）判为不可自行翻越。
- **反例**：踏步 32u 高的"台阶"玩家走不上去只能跳，bot 队列会卡住。

### D18 坡道坡比：可爬极限 45.573°，常规楼梯 30–35°，车行/引坡 ≤0.09 rise/run（≈5.1°）
- **规则**：垂直移动分三类坡度：行人楼梯 30–35°；引擎可爬极限 45.573°；车辆/长引坡 ≤0.09（≈5.14°）。
- **来源**：[文献] VDC Gradient 45.573°（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ）；LDB Metrics：现代楼梯 30–35°（arctan 7/11≈32.47°），每 12–16 踏步设休息平台（https://book.leveldesignbook.com/process/blockout/metrics ）；[实测·仓库常量] bridge C1-1 ramp_max_grade≤0.09（rise/run，`reports\r517_bridge_design_laws.md` C1-1，源码 RiverBridgeSpans.ts:24,166）。
- **适用类型**：highrise / metro / bridge / island
- **可测判据**：人行楼梯 θ=30–35°（rise/run=0.577–0.700）；可爬斜面 θ≤45.573°；引坡/车道 rise/run≤0.09（θ≤5.14°）；长楼梯每 12–16 踏步（约 1536u 水平）设 ≥128u 休息平台。
- **反例**：θ>45.573° 的斜面玩家滑不上去；rise/run=0.125（12.5%）的引坡在 C1-1 中被判超限，须拉长到 ≥1067u 或降高差。

### D19 单跳水平跨距 176u（跑动），可跳断口压在 60–90u 并配官方跨法道具
- **规则**：玩家跑动水平跳距 176u；主路可跳缺口设计为 60–90u，超过 90u 必须配集装箱/车顶等跨法道具，禁止主线路口要求连跳。
- **来源**：[文献] VDC Horizontal Jump：running 176u、crouch-jump 225u（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ，HL2/CSS 口径）；[实测·弱样本] bridge C3-1 单跳断口 60–90u（1 帧+2 文字，`reports\r517_bridge_design_laws.md` C3-1，`reports\r517_design_C_custom_bridge.md` 行160）。
- **适用类型**：bridge / island / highrise
- **可测判据**：主路可跳断口宽 g：60u≤g≤90u；90u<g≤176u 须配跨法道具；g>176u 判为不可跳、改绕行；禁止主路连续两个跳口。
- **反例**：224u 宽"断口"无道具跨法，玩家跳不过去被迫绕远，C3-1 中此类须标注两连跳并配车顶。

### D20 双层/上下层高差 300–340u，上层须有双向接回通道
- **规则**：双层结构（桥上桁架走道/地下双层）层间差取 300–340u，两端用坡道/梯子接回。
- **来源**：[实测] A16 桥主块 z=128–985u，上下层差约 330u（6084 主块区域，`reports\r517_design_A_official.md` A16，`conn.json` c5m5_bridge #1 块）；bridge C2-5 双层高差 300–340u（`reports\r517_bridge_design_laws.md` C2-5）。
- **适用类型**：bridge / highrise / metro
- **可测判据**：上下层 z 差 Δz：300u≤Δz≤340u；每层 ≥2 条层间通道（梯/坡）；上层不得为死端 Fish in a Barrel。
- **反例**：Δz>500u 的高台使下方枪线打不到、上方单方面清怪，TF2Maps 指出 >256u 高度伤害衰减、战斗被拉长（https://tf2maps.net/threads/guide-scale-and-your-map.12605/ ，跨作参照）。

## 五、视线（Sightline）

### D21 通视距离三档：近战 ≤256u / 交火 ≤1028u / 狙击 1028–2048u，超过 2048u 只留狙击线
- **规则**：把无遮挡直线距离按交战效率分三档布置，主交火区压在前两档。
- **来源**：[文献·跨作 TF2 参照] TF2Maps：战斗常发生在 64–256u（满伤），~1028u 伤害减半，>2048u 只剩火箭/狙击（https://tf2maps.net/threads/guide-scale-and-your-map.12605/ ）；[实测] A17 ZombieSpawnRange=3000u 为 Director 刷出半径，非玩家视线（`reports\r517_design_A_official.md` A17，director_gauntlet.nuc）。
- **适用类型**：all
- **可测判据**：主战斗视线 L≤256u（近战）；一般交火 256<L≤1028u；狙击/观察线 1028<L≤2048u；L>2048u 的通视线全图 ≤2 条且末端须有狙击位。
- **反例**：主交火区铺在 >1028u 长直线上，普通武器伤害衰减、拖成对枪马拉松；>2048u 无遮长街使步枪无效。

### D22 长通视线必须被掩体/遮挡物截断，相邻遮挡间隔中位 ≤256u、p90 ≤475u（桥类实测）
- **规则**：沿主线每一段距离放遮挡物打断视线，避免一镜到底。
- **来源**：[实测] A11 桥车辆掩体间距中位 211u、p90 475u（69 簇，`reports\r517_design_A_official.md` A11，`static.json` deck_vehicle_spacing）；[弱样本] L06 掩体沿主路左右交替、间距约 200–400u（R494 估计，7/10，`reports\r515_solo_route_laws.md` L06）。
- **适用类型**：bridge / wheat / island / metro
- **可测判据**：沿主线相邻掩体/遮挡物间距 s：中位 ≤256u，p90 ≤475u（桥类）；非桥类参照 200–400u 区间，未实测不锁死。
- **反例**：>1337u 无遮挡空档（A11 单点最大）使远处怪群直线逼近无周旋余地。

### D23 设可穿射不可看穿的 Masking 植被带（玉米/灌木），让怪可贴近但仍可被打
- **规则**：在麦田/林边放可穿过但挡视线的植被层，作为感染贴近的遮蔽。
- **来源**：[文献] Valve《Left 4 Dictionary》Masking："elements in the world that you can walk and shoot through, but you can't see through…They allow infected to spawn closer in to the survivor team but leave them vulnerable to bullets"（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：wheat / island / maze（绿篱段）
- **可测判据**：Masking 带厚度 64–256u，带内可通行、可开枪穿透，但视线穿透率 <30%；每段主线 ≤2 处 Masking 带。
- **反例**：完全实心墙的"植被"没有贴近功能；完全无遮挡的开阔麦田让怪无法接近即被点杀。

### D24 狙击位与被狙击位之间必须有 ≥1 个可中断视线的遮挡
- **规则**：长视线两端之间的路径上放可打断该线的掩体或拐角，使被狙击方可缩避。
- **来源**：[文献] TF2Maps："Introducing cover is one way to include larger than average total area sizes in your map, whilst still limiting sight lines"（https://tf2maps.net/threads/guide-scale-and-your-map.12605/ ）；LDB Composition：sightline 是"trajectory of empty open space"，不保证被使用（https://book.leveldesignbook.com/process/blockout/massing/composition ）。
- **适用类型**：highrise / bridge / island
- **可测判据**：每条 >1028u 通视线上，中段 ≥1 处掩体/拐角可把线切成 ≤1028u 两段；无遮挡的纯狙击线不得作为主推进线。
- **反例**：整条主推进线是无遮长走廊，远端架枪者单方面收割，被狙方无物可躲。

### D25 视线是"空空间轨迹"，不自动引导玩家；每条设计视线必须对应一个可用目的
- **规则**：不为构图好看而画视线，每条视线必须服务一个具体战术动作。
- **来源**：[文献] LDB Composition："A sightline is an opportunity/situational tool that the player might ignore, it cannot guarantee behavior"；"The existence of a sightline does not mean the player will use it"（https://book.leveldesignbook.com/process/blockout/massing/composition ）。
- **适用类型**：all
- **可测判据**：登记每条 L>512u 视线的用途（架枪点/侦察foothold/推进参照）；无用途的视线在 blockout 阶段删除或加遮挡。
- **反例**：为截图构图保留的视线玩家从不使用，属 LDB 所称 shot composition fallacy。

## 六、掩体（Cover）

### D26 掩体按高度分三级：半身 39–49u / 全身 ≥69u / 非掩体 ≤20u
- **规则**：掩体高度按玩家眼高 64u（VDC）分级：腰高半身、头高全身、膝高以下不算掩体。
- **来源**：[文献·跨作 Uncharted 4 换算] LDB Cover 引 Naughty Dog：High cover ≥1.75m、Low cover 1.0–1.25m、Not cover ≤0.5m（https://book.leveldesignbook.com/process/combat/cover ）；按 1m=39.37u 换算为 68.9u / 39.4–49.2u / ≤19.7u；眼高 64u 来自 VDC（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ）。
- **适用类型**：all
- **可测判据**：半身掩体 h=39–49u（掩下身、露上身可射）；全身掩体 h≥69u（完全挡视线）；h≤20u 不记为掩体。同一战斗区半身:全身数量比 ≈2:1。
- **反例**：h=28u 的"掩体"只挡小腿，站着照样被打；h=100u 连续高墙把视线全切断，LDB 称太多高掩体形成迷宫式糟糕 flow。

### D27 掩体必须同时满足高、宽、实、朝四属性，禁止模糊掩体（fuzzy cover）
- **规则**：每个掩体登记 Height/Width/Solidity/Facing 四项，缺一项即视为不可靠掩体。
- **来源**：[文献] LDB Cover："Primary aspects: Height, Width, Solidity, and Facing"；fuzzy cover 让人以为安全实则被秒（https://book.leveldesignbook.com/process/combat/cover ）。
- **适用类型**：all
- **可测判据**：半身掩体宽 ≥64u；Solidity 为硬（挡弹挡视线）或软（只挡视线）须注明；Facing 为 directional（单向角）或 freestanding（360°）须注明；四项缺任一判为 fuzzy，不计入掩体统计。
- **反例**：半穿网/薄木板等"看起来能挡"实则穿弹的模糊掩体，玩家躲上去被秒后失去对房间的信任。

### D28 可破坏（breakable）掩体作临时半硬掩护，摧毁后必须露出一条新通路或新射角
- **规则**：可打穿/可推倒的箱子/隔板只作临时掩护，且破坏后改变通路形状。
- **来源**：[文献] LDB Cover："breakables give temporary semi-hard cover like in F.E.A.R or Dark Souls"（https://book.leveldesignbook.com/process/combat/cover ）。
- **适用类型**：maze / metro / island
- **可测判据**：每战斗区 ≤2 个可破坏掩体；破坏后在其原位置 64u 内出现原被遮挡的通路或射角；破坏前不挡主路。
- **反例**：可破坏物破坏后空间不变，等于纯装饰，不产生战术变化。

### D29 掩体密度"少即是多"：桥类实测 7–10 个/1000u，禁止连续掩体墙
- **规则**：掩体宁少勿多，过密会切断视线、使防守失去信息。
- **来源**：[实测] A09 桥桥头 6.42 / 中央 9.63 / 近坪 7.38 个/1000u（146 战术掩体，`reports\r517_design_A_official.md` A09，`D:\L4D2_Work\_r517\r517_tactical.py` 输出）；[文献] LDB Cover："Often less cover is better. Cover blocks sightlines…Defense feels meaningless if you don't know what to defend against"（https://book.leveldesignbook.com/process/combat/cover ）。
- **适用类型**：bridge / wheat / island
- **可测判据**：桥类主段掩体密度 7–10 个/1000u（桥头 ≤7）；相邻掩体不得首尾相接形成连续墙（间隙 ≥32u）；单段 >500u 内掩体 >12 个判过密。
- **反例**：连续掩体墙把街区分成窄缝，玩家看不见从哪来的怪，LDB 称会造成 confusing maze-like flow。

### D30 双人错身所需宽度：freestanding 掩体四周留 ≥64u 环绕通道，directional 掩体端头留转角位
- **规则**：孤立（freestanding）掩体四周可绕行；贴墙（directional）掩体只在端头给转角射击位。
- **来源**：[文献] LDB Cover："Directional cover limits possible angles…freestanding cover supports multiple angles (360 degrees of pie)"（https://book.leveldesignbook.com/process/combat/cover ）；VDC 最小通行 33u、正常走廊 64u（https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ）。
- **适用类型**：all
- **可测判据**：freestanding 掩体外缘到最近障碍 ≥64u（双人错身）；directional 掩体两端各留 ≥48u 转角位；禁止把掩体摆在通道中央把净宽压到 <48u。
- **反例**：中央孤立箱把通道挤成两条 <33u 缝，bot 无法通过。

## 七、风险回报（Risk-Reward）

### D32 支线末端奖励分级：近战消耗品（药瓶/管弹/弹药）放近支线，二级武器 cache 放可选深点
- **规则**：补给分层摆放：常规消耗品在短支线末端，强力武器 cache 放在需要冒一点险的可选位置。
- **来源**：[文献] GDC2009："Weapon Caches: Map designer creates several possible weapon caches…AI Director chooses which will exist；Scavenge Items: pipe bombs, Molotovs, Pain Pills, Extra Pistols"（https://cdn.cloudflare.steamstatic.com/apps/valve/2009/GDC2009_ReplayableCooperativeGameDesign_Left4Dead.pdf ）；[实测] A05/A06 桥补给簇中位 1589u、弹药 270–1600u（`reports\r517_design_A_official.md`）。
- **适用类型**：all
- **可测判据**：常规消耗品（药瓶/管弹/弹药）位于支线末端 32u 内；二级武器 cache 每图 2–4 个候选位，由 Director 选用；cache 位距主线 ≥128u 且需经过 1 个风险点。
- **反例**：所有武器沿主线平铺，玩家无需冒险，GDC 指出静态全放会杀死重玩价值。

### D33 死巷返回成本：可原路返回，或做成明确的 One-Way 落差（不可回攀）
- **规则**：支线末端要么原路可退，要么是明确的单向下落，不做"回不去但没说"的模糊口。
- **来源**：[文献] Dictionary One-Way："When a survivor drops into a pit or off a balcony and he can't climb back up…These are crucial points in VS…also allow designers to trap the survivor team for finales"；Return 条："A Return is when the survivor team can be returned to an area where they had been before by falling"（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：highrise / island / bridge / metro
- **可测判据**：死巷默认两端连通（原路返回）；One-Way 点须标注落差 ≥64u 且无回攀梯/坡；One-Way 每图 ≤2 处。
- **反例**：玩家掉下后才发现回不去、也不是设计好的 One-Way，会判为地图 bug。

### D34 Capillary 必须承担四种功能之一：躲 Mob / 回血 / 避特感 / 放救援柜
- **规则**：每个死巷凹位至少承担一个明确功能，不做纯装饰死房；无功能标签的凹位在 blockout 封闭。
- **来源**：[文献] Dictionary Capillaries："spawn locations for infected, scavenging of items, providing safe areas for the survivors to duck into during a mob or heal, and to safely avoid a special attack…a great place for rescue closets"（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：maze / metro / island / highrise
- **可测判据**：每个 Capillary 登记 1 个功能标签（躲怪/回血/避特感/救援柜/敌刷点）；无功能标签的凹位数 = 0 个。
- **反例**：无功能空房被玩家忽略，白白占用布局。

## 八、关卡节拍（Pacing）

### D35 Director 节拍四态：Build Up → Sustain Peak 3–5s → Peak Fade → Relax 30–45s
- **规则**：强度按四态循环，峰值维持 3–5s 后进入放松窗，空间设计要为放松窗留出安静段。
- **来源**：[文献] GDC2009 PDF："Sustain Peak: Continue full threat population for 3–5 seconds after Survivor Intensity has peaked；Relax: Maintain minimal threat population for 30–45 seconds"（https://cdn.cloudflare.steamstatic.com/apps/valve/2009/GDC2009_ReplayableCooperativeGameDesign_Left4Dead.pdf ）；[实测] A17 官方 director_gauntlet.nuc：RelaxMin/MaxInterval=25/35s、SpecialRespawnInterval=20s（`reports\r517_design_A_official.md` A17，L4D2 gauntlet 脚本口径，与 L4D1 演讲 30–45s 不同）。
- **适用类型**：all
- **可测判据**：Sustain Peak 维持 3–5s；Relax 窗 30–45s（L4D2 gauntlet 实测 25–35s）；空间上每两段强遭遇之间配 ≥30s 步行长度的安静过渡段（按 220u/s 社区速度假设 ≈6600u，仅作排布参考，非硬阈值）；Relax 段无强制遭遇触发。
- **反例**：连续两段满强度房间无安静窗，GDC 称"Constant, unchanging combat is fatiguing"。

### D36 Mob（普通尸潮）随机间隔 90–180s（Normal），规模 20–30，75% 从队后刷
- **规则**：普通 Mob 不是固定时间触发，空间要在队后留可被刷怪的后方区域。
- **来源**：[文献] GDC2009 PDF / AIIDE slides："Mobs created at randomized intervals (90–180 seconds on Normal)；A large group (20–30)；75% of Mobs come from behind"（https://cdn.cloudflare.steamstatic.com/apps/valve/2009/GDC2009_ReplayableCooperativeGameDesign_Left4Dead.pdf ；AIIDE 镜像 https://device.report/m/5dfbc6b9b0da092b6d849092355e85f87ec8b4f3d1b02d6ee51315a9fcb2bf46 ）；[实测] A17 MobSpawnSize 5→20 随进度线性、CommonLimit 5→30（`reports\r517_design_A_official.md` A17）。
- **适用类型**：all
- **可测判据**：Mob 随机间隔 90–180s（Normal）、规模 20–30、75% 从队后；主线后方（已通过区）在 NAV AAS 范围内留可刷怪空白区；不在几何里写死 Mob 触发点（见 D39）。
- **反例**：把 Mob 锁死在门前脚本点，玩家学会背点后失去悬念。

### D37 Boss（Tank/Witch/Nothing）沿 escape path 每 N 单位一处，相邻不重复同类
- **规则**：Boss 事件沿逃生路线等距（+随机）排布，Tank 后不得紧跟第二个 Tank。
- **来源**：[文献] GDC2009："Boss Population: Created every N units along 'escape path' ± random amount. Three Boss events shuffled: Tank, Witch, Nothing. Successive repeats are not allowed"（GDC PDF；AIIDE slides）；[实测] A05 桥强制 Tank 在 80.7% 跨度、距终点 3940u（`reports\r517_design_A_official.md` A05，`bridge_ents.json` trigger_forcetankspawn；官方 Gauntlet Finale 文档"Only one tank is allowed before the escape vehicle is ready" https://developer.valvesoftware.com/wiki/Gauntlet_Finale ）。
- **适用类型**：bridge / highrise / island
- **可测判据**：候选 Boss 点沿主线均匀分布，相邻两点同类型不重复；强制 Tank 点放在通道 75–82% 处、距终点 3900–4000u（桥类，A05 实测 80.7%/3940u）。
- **反例**：连续两个 Tank 点叠加，违反 GDC"successive repeats are not allowed"。

### D38 节拍四类 Beat 交替：Explore / Combat / Choreo / Puzzle，开头慢静、不收在最大强度
- **规则**：把 beat 分四类穿插，关卡开头用低强度探索热身，终局不放最大强度 Boss。
- **来源**：[文献] LDB Pacing："For HL2:EP2 and L4D, Valve designers sorted beats into four categories: Explore, Combat, Choreo, Puzzle；Start slow and quiet；Alternate highs and lows；Avoid maximum intensity final bosses"（https://book.leveldesignbook.com/process/preproduction/pacing ）。
- **适用类型**：all
- **可测判据**：每章 beat 序列中四类（Explore/Combat/Choreo/Puzzle）类别计数 = 4 类齐全；Combat beat 之间插 Explore 或 Puzzle；首 beat = Explore（低强度）；末 beat 强度档 ≤全图最高强度档。
- **反例**：开场即高强度交战使玩家无热身；终局放全图最难 Boss，LDB 称会使 climactic 段落失去冲击。

### D39 禁止脚本化"何时/何地"刷怪，几何只提供候选区，时机交给 Director
- **规则**：不许在 VMF 里写死触发器固定时间固定位置刷怪；几何只铺候选 NAV 区。
- **来源**：[文献] GDC2009："Avoid manually placed scripts/triggers…'when' and 'where'；'what' can be ok；Players learn all script locations quickly…Kills cooperation, degenerates into a race"（GDC PDF）。
- **适用类型**：all
- **可测判据**：VMF 内固定时间刷怪 trigger 数 = 0；刷怪候选区由 NAV 与 Director 决定；设计者只布置静态道具/物件（"what"）。
- **反例**：3–5 套固定脚本循环刷怪，玩家几次后全部背出，GDC 称直接杀死重玩性。

## 九、安全屋节奏（Saferoom Rhythm）

### D40 相邻安全屋/节点间距：普通关实测 8100–9400u，室内 finale 2400–3000u，短 finale 800–1500u
- **规则**：节点间距按图型分档，并用纯跑步秒数（社区速度 220u/s 假设）作参考。
- **来源**：[实测] A04：c5m4_quarter 8109u（沿轴）/9419u（3D）；c1m4_atrium 2461/2971u；c2m5_concert 840/1479u；c5m5_bridge 起点发电机距 checkpoint_exit 473u（`reports\r517_design_A_official.md` A04，`ent_geom2.json` node_dist，4 图 6 组节点）。秒数为按社区 cvar 220u/s 的推算（弱源 S12），非官方值。
- **适用类型**：all
- **可测判据**：普通关两安全屋沿轴距离 8100–9400u（纯跑 ≈37–43s @220u/s；步行 ≈95s @85u/s）；室内 finale 节点 2400–3000u（≈11–14s 跑）；体育场式短 finale 800–1500u（≈4–7s 跑）。
- **反例**：普通关两屋间距 <3000u 使整章节奏过碎；>12000u 无补给节点使队伍长期无恢复点。

### D41 补给簇间距：长段中位 ≈1589u，城区/室内短关 150–200u 一簇；急救包簇 1500–2300u
- **规则**：补给沿主线成簇布置，长通道疏、短章节密。
- **来源**：[实测] A06 桥补给簇中位 1589u（8 簇，178–3638u）；quarter 38 簇中位 150u、atrium 18 簇中位 202u、concert 16 簇中位 193u；A07 急救包簇中位 2140/2259/1561u（`reports\r517_design_A_official.md` A06/A07，`ent_geom2.json`）。
- **适用类型**：bridge / island / metro / highrise
- **可测判据**：长桥/开阔段补给簇中位 1500–1600u；城区/室内短关簇中位 150–200u（p90≤700u）；急救包簇间距 1500–2300u。
- **反例**：长桥中段 0 急救包（A07 实测如此，属刻意），若室内短关也这么疏则恢复不足。

### D42 安全屋门前留 ≥126u 平地 holding 段，门一开不上坡
- **规则**：安全屋出口与引坡之间先放一段平地，让队伍整队再动。
- **来源**：[实测·仓库常量] bridge C1-3 approach_hold=3.2m=126u（`reports\r517_bridge_design_laws.md` C1-3，RiverBridgeSpans.ts:20,67）；[文献] Dictionary Sanitizing：安全屋是近乎不可达的休整空间（https://www.l4d.com/blog/post.php?id=3623 ）。
- **适用类型**：bridge / island / metro
- **可测判据**：安全屋门外沿行进方向 ≥126u 水平平地；平地结束后再接坡/梯；门朝向避开主来袭方向。
- **反例**：门一开就是上坡，残队出门即被后方 Mob 追上。

### D43 终局 Holdout 防守位配工具（油桶/气罐/手雷/机枪），位置可被全队依托
- **规则**：finale/mini-finale 的防守点放可强化的爆炸物与固定机枪。
- **来源**：[文献] Dictionary Holdout："a defensible position for the survivors in a finale or mini-finale…made more prominent by survivor tools such as propane tanks, gas cans, grenades, and the minigun"（https://www.l4d.com/blog/post.php?id=3623 ）；[实测] A05 强制 Tank 距停机坪 3940u（`reports\r517_design_A_official.md` A05）。
- **适用类型**：bridge / highrise / island / metro
- **可测判据**：Holdout 位 ≤256u 内配 ≥2 件爆炸物 +（可选）1 挺固定机枪；防守位 ≥2 个可站位点；撤离载具就绪前仅 1 只 Tank（A05/官方 Gauntlet Finale 规则）。
- **反例**：裸平地 finale 无任何工具，Dictionary 定义的 Holdout 不成立。

## 十、引导与可读性（Guidance & Readability）

### D44 引导手段优先级：物理屏障 95–98% > 灯光/色彩 40% > 标识 40% > 几何构图 35%；冲突删低优先级暗示（合并 D48）
- **规则**：冲突时以灯光/色彩引导为准，几何构图仅辅助，物理封死的路优先级最高；多种引导信号互相矛盾时按优先级裁决，低优先级信号必须改掉，不并存误导。（合并原 D48 冲突仲裁条。）
- **来源**：[文献] LDB Wayfinding 表：composition/sightlines 35%、lighting/color 40%（"path implied by light placement (Left 4 Dead), visibly lit entrances and exits"）、in-world signage 40%、resources/breadcrumbs 80%、active threats 93%、static barriers 95–98%（https://book.leveldesignbook.com/process/blockout/wayfinding ）。
- **适用类型**：all
- **可测判据**：主路径入口/出口可见照明覆盖率 = 100%（灯光引导）；禁止通行处以 95–98% 级物理墙/深坑 100% 封死，不靠暗示；同一交叉口不得出现两个同亮度引导指向不同路；亮灯假门与物理墙指向冲突时以物理墙为准并熄灭误导灯；几何造型只作补充。
- **反例**：只靠建筑造型"暗示"方向而不点亮出口，35% 以下的玩家读不到；亮着的假门与真门并排，玩家选错后判地图误导。

### D45 灯光引导三式：单点焦点 / 双灯框架 / 边界洗墙，主出口用前两种
- **规则**：用三种灯位把玩家引向出口，不用满铺均光。
- **来源**：[文献] LDB D6 Lighting：①Focal point 单点光指向特定点；②Focal frame 两盏相邻灯框住入口/出口，建议从框架垂直进入；③Path/boundary 射灯洗墙（https://book.leveldesignbook.com/process/lighting/d6-lighting ）；无灯段上限承 L13（`reports\r515_solo_route_laws.md` L13）。
- **适用类型**：maze / metro / island / highrise
- **可测判据**：每个主出口配 1 个焦点光或一对框架光；通道边界用洗墙光界定；无灯段长度 ≤整章 1/3。
- **反例**：全图一盏 env_fog 兜底（bridge 现状），出口无独立光锚，玩家找不到门。

### D46 引导依赖对比（颜色/形状/光/动），且玩家视线沿运动方向、不主动抬头
- **规则**：用对比制造焦点，把目标放在前进方向上，不指望玩家抬头找路。
- **来源**：[文献] LDB Wayfinding 三准则："Players look in the direction they are moving；Players don't look upwards unless something draws their eye；Players focus on contrast (in color, shape, lighting, movement)"（https://book.leveldesignbook.com/process/blockout/wayfinding ）；前进方向 ±60° 承 L01（`reports\r515_solo_route_laws.md` L01）。
- **适用类型**：all
- **可测判据**：目标门/光与周边背景存在明度或色相对比；目标位于前进方向 ±60° 内；需要抬头的高位目标须配光源/声效牵引。
- **反例**：把出口放在玩家头顶且无对比无照明，玩家走过不抬头则错过。

## 十一、本机现状基线校准（n=15，[本机基线]，非官方标准，仅 P2 打分对照）

> 数据来自 `D:\L4D2_Work\_r517\map_audit_15.json` 与 `reports\r517_map_audit_static.md`（15 张定版 VMF，bridge 三关冻结未纳入）。下列"目标"是生成器改进方向，不是官方图标准，禁止当官方实测引用。

### D49 垂直层簇：maze 现状 3–4 簇，目标 ≥5 簇；highrise 现状 16 簇为上限参照
- **规则**：每章可走层簇数反映垂直变化，maze 类须从 3–4 提到 ≥5。
- **来源**：[本机基线] n=15（`D:\L4D2_Work\_r517\map_audit_15.json` layers 字段）：maze 剔顶盖后 4/4/3 簇；highrise 16；island 8/8/9；metro 10；wheat 9/15/19。
- **适用类型**：maze / highrise / island / metro / wheat
- **可测判据**：maze 层簇 ≥5；island/metro ≥8；highrise 保持 ≥12；单章不得只有"地 + 一层薄板"（maze 现状）。
- **反例**：maze_c3 剔顶盖后仅 3 层簇，等于一张平地，现状已被静态体检点名。

### D50 独特模型与材质家族：maze 现状 10–19 个模型/3 家族，目标 ≥25 模型/≥8 家族（合并 A31）
- **规则**：物件独特模型数与材质家族数是"有东西"的硬证据，不能靠墙面数量冒充；maze 现状仅 3 家族须补到 ≥8，且新增家族必须 VMT+VTF 成对，禁止只改 $basetexture 名字冒充。（合并原 A31 材质家族补缺条，家族阈值取更严的 ≥8。）
- **来源**：[本机基线] n=15（`D:\L4D2_Work\_r517\map_audit_15.json`）：maze 独特模型 19/11/10、家族 3/4/3；highrise 77–80 模型/6 家族；island 42/6；metro 59–68/6；wheat 32–48/5–7；`D:\L4D2_Work\reports\r517_texture_audit.md`（55 份 VMT 去重 $basetexture 仅 8 个）；LDB texturing（https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：maze / wheat / island / metro / highrise
- **可测判据**：maze 独特模型 ≥25 个、family_count ≥8（新增家族落 VMT+VTF 成对）；其余类独特模型 ≥40 个、family_count ≥5；全关 family_count 目标 ≥8；面数翻倍而模型数不增判为"墙多物少"。
- **反例**：maze_c3 面 10152 是 c1 两倍、独特模型仅 10 个，多出的面全是墙体和地板，不是场景里的物件；把同一张混凝土贴图改三个名字冒充三家族。

---

# 第二部分　美术侧 · 构图 / 色彩 / 光照 / 材质 / 尺度 / 天气 / 反例库

> 总原则（LDB Composition，https://book.leveldesignbook.com/process/blockout/massing/composition.md ）：游戏构图分「空间构图」（3D 大格局的层级、地标、远景）与「镜头构图」（2D 画面），前者优先；「引导线/三分法」属摄影镜头手段，只能用于定场与取景，不能当导航机制——玩家不会按你画的线走，导航由布局（通道宽窄、掩体、地形高差）承担。
> 可实现手段白名单（VDC 各实体页）：`light_environment`（直射太阳+天光漫射，整图唯一）、`env_sun`（仅天空辉光 sprite，不参与照明）、`shadow_control`（动态阴影颜色/方向/衰减）、`light`/`light_spot`（编译期静态灯）、`env_fog_controller`（体积雾）、`env_projectedtexture`（实时投影纹理灯，最贵）。做不到、禁止写入需求：独立 GI 反弹实体、实时体积光束/godray、后期 bloom 调色、动态全局曝光（L4D2 无后处理链）。

## 十二、构图（机位、遮挡、框、剪影落到 VMF 几何面）

### A01 定场机位高度：眼高 56–72u，开场不做航拍
- **规则**：安全屋出口/首个开阔处的定场观察点放在玩家视线高度，开场不做航拍。
- **来源**：[文献] VDC Dimensions（玩家站立视线 64u，https://developer.valvesoftware.com/wiki/Dimensions ）；LDB Composition（https://book.leveldesignbook.com/process/blockout/massing/composition.md ）。
- **适用类型**：all
- **可测判据**：定场机位 eye 高度 56–72u（默认 64u）；如需俯视开场可抬到 96–120u，但不得超过 160u；机位距首个路标 200–600u。
- **反例**：把出生点放在 3000u 高空俯瞰全图，玩家落地前无空间参照。

### A02 三分法定场：目标偏离三分线交点 ≤10% 画幅，不居中对称
- **规则**：定场画面把首个路标/救援目标放在横竖三分线交点附近，不居中对称。
- **来源**：[文献] Wikipedia, Composition (visual arts)（rule of thirds 节，https://en.wikipedia.org/wiki/Composition_(visual_arts) ）；LDB Composition。
- **适用类型**：all
- **可测判据**：目标中心偏离最近三分线交点 ≤10% 画幅；画面左右权重差（亮部面积比）≤1.6:1；禁止绝对居中（主体占中央 1/3 方块）。
- **反例**：把路标摆在画面正中央、左右完全对称，像产品宣传照。

### A03 前景遮挡占比（定场）15–30%，不封死通道
- **规则**：定场镜头用前景植被/门框/车壳压一个角，制造景深但不封死通道。
- **来源**：[文献] LDB Composition（空间层级：密度对比，https://book.leveldesignbook.com/process/blockout/massing/composition.md ）。
- **适用类型**：all
- **可测判据**：定场机位前景遮挡占画面 15–30%；遮挡物最近边距机位 60–150u；遮挡不得越过通道中心线。
- **反例**：前景绿植铺满下半屏 50% 以上，通道被压成缝。

### A04 前景遮挡占比（卡点/巷段）25–40% 两侧夹持
- **规则**：走廊、篱径、桥面段用两侧夹墙/车壳做 25–40% 前景夹持，强化通行压迫感。
- **来源**：[文献] LDB three-point lighting 页（layout 本身是照明与取景工具，https://book.leveldesignbook.com/process/lighting/three-point.md ）。
- **适用类型**：maze / metro / bridge / highrise
- **可测判据**：夹道段前景（近墙/车壳/篱面）占画面 25–40%；夹墙净宽 120–220u（对照 D07 通道宽度）；两侧夹持物高度差 ≤40u。
- **反例**：通道两侧全开放、无夹持，镜头像在广场里散步。

### A05 框景（门洞/桥塔/骑楼）：框来自几何面不靠贴图
- **规则**：用现成洞口（门、桥塔、骑楼廊柱）做左右竖线把目标框在框内，框来自几何面不靠贴图。
- **来源**：[文献] LDB Composition（landmark 必须有用）；LDB D6 Focal frame（两盏相邻灯框住入口，https://book.leveldesignbook.com/process/lighting/d6-lighting.md ）。
- **适用类型**：bridge / highrise / metro / island / maze
- **可测判据**：框体左右竖线落在画面左、右三分线附近（偏离 ≤5% 画幅）；框内目标位于框体垂直中线偏上 1/3；框开口净宽 ≥240u（门）/ ≥400u（桥塔间）。
- **反例**：贴一张"画框"贴图在墙上冒充框景，身后没有可进入空间。

### A06 剪影（逆光轮廓）：主体:背景照度比 ≤1:3，仅用于定场与终局
- **规则**：终局/定场用逆光把主体压成剪影，靠地平线亮边交代轮廓，不依赖面部细节。
- **来源**：[文献] LDB Lighting for darkness（rim light 强调剪影，https://book.leveldesignbook.com/process/lighting/darkness.md ）；Wikipedia Lighting ratio（https://en.wikipedia.org/wiki/Lighting_ratio ）。
- **适用类型**：bridge / island / highrise / wheat
- **可测判据**：主体面照度与背景地平线照度比 ≤1:3（背景更亮）；剪影轮廓连续无断口 ≥3m（118u）；剪影只用于定场与终局，不用于室内战斗段。
- **反例**：逆光段把主体正面也打亮成平光，剪影消失，变成证件照。

### A07 引导线（仅定场，不承担导航）（合并 D47）
- **规则**：车道线、车辙、栏杆、主缆可在定场画面里向远方收敛，但不得当作引导玩家的机制；方向引导靠通道加宽、高差、灯光（见 D44/D45）。（合并原 D47"leading lines 不作为主引导手段"条。）
- **来源**：[文献] LDB Composition（"Leading lines are bullshit"节：任何走廊透视都会收敛，线条不引导视线，https://book.leveldesignbook.com/process/blockout/massing/composition.md ）。
- **适用类型**：bridge / wheat / island
- **可测判据**：主通道两边沿在 400u 内收向同一消失区即可；禁止用标线/箭头/光束做唯一方向提示；blockout 中不以线条收敛作为唯一引导。
- **反例**：在地面画一排发光箭头、以为玩家会顺着走，实际仍会迷路；为截图构图拉的透视线在实玩中玩家看向别处。

## 十三、色彩脚本（6 类 × 3 时段，主/辅/强调三色，落进 light_environment / env_fog_controller / VMT $color）

> 总原则（Pixar 色彩脚本概念，Khan Academy · Pixar in a Box，https://www.khanacademy.org/computing/pixar ；LDB texturing「Gather a palette」https://book.leveldesignbook.com/process/env-art/texturing.md ）：色彩脚本是按剧情推进给每段场景定主色/辅色/强调色的序列，不是单张配色图。下表 RGB 为生成器起始建议值（非官方实测，见附录 B-1），上机后按 VRAD 试调；落地键：`light_environment._light`（直射阳光色）、`light_environment._ambient`（天光漫射色）、`env_fog_controller.fogcolor`（雾色）、VMT `$color`（材质染色，仅 LightmappedGeneric/UnlitGeneric 支持）。通用推移：安全区冷/中性、低饱和（安全）→ 中段主色饱和推进、辅色过渡 → 终局强调色转暖/转警戒色。

### 13.1 六类三时段起始色板（工程建议值，非官方实测，VRAD 试调）

| 类别 | 时段 | 主色 RGB/hex | 辅色 RGB/hex | 强调色 RGB/hex | 落地键 |
|---|---|---|---|---|---|
| island | 昼 | 海蓝 46,134,168 #2E86A8 | 植被绿 127,176,105 #7FB069 | 沙滩金 232,217,160 #E8D9A0 | _light 略偏青；fogcolor 浅青 #A8D0D8 |
| island | 昏 | 橙 224,138,75 #E08A4B | 灰蓝 74,107,138 #4A6B8A | 落日金 245,200,110 #F5C86E | _light 暖橙；_ambient 冷灰蓝 |
| island | 夜 | 深蓝 27,42,58 #1B2A3A | 灰蓝 51,65,92 #33415C | 月光银蓝 127,168,201 #7FA8C9 | _light 低强度冷蓝；fogcolor 深蓝灰 |
| wheat | 昼 | 麦金 217,166,62 #D9A63E | 叶绿 107,142,78 #6B8E4E | 土路褐 140,90,43 #8C5A2B | _light 偏暖黄；fogcolor 奶白 #E8E0C8 |
| wheat | 昏 | 烧橙 226,121,58 #E2793A | 灰褐 90,81,72 #5A5148 | 麦芒金 242,184,80 #F2B850 | _light 橙；_ambient 紫灰 |
| wheat | 夜 | 暗棕 46,42,36 #2E2A24 | 暗橄榄 64,69,46 #40452E | 枯麦黄 184,160,90 #B8A05A | _light 极弱；fogcolor 暗黄绿 |
| maze | 昼 | 篱绿 74,107,58 #4A6B3A | 土路黄褐 138,122,85 #8A7A55 | 警示红橙 176,74,50 #B04A32 | _light 中性；fogcolor 淡绿灰 #C8D0B8 |
| maze | 昏 | 土黄褐 107,90,58 #6B5A3A | 暗绿 62,74,50 #3E4A32 | 暮橙 208,138,74 #D08A4A | _light 暖；_ambient 冷绿 |
| maze | 夜 | 暗墨绿 30,36,24 #1E2418 | 灰绿 46,53,38 #2E3526 | 灯黄 216,176,96 #D8B060 | _light 近 0；强调靠局部 light（见 A18） |
| highrise | 昼 | 混凝土灰 154,168,176 #9AA8B0 | 玻璃蓝 62,90,120 #3E5A78 | 塔吊橙 200,106,58 #C86A3A | _light 中性白；fogcolor 灰 #C8CED2 |
| highrise | 昏 | 暖灰 176,118,74 #B0764A | 蓝灰 74,85,104 #4A5568 | 落日橙 232,160,74 #E8A04A | _light 橙金；_ambient 蓝紫 |
| highrise | 夜 | 近黑灰 20,24,31 #14181F | 深蓝灰 36,46,58 #242E3A | 窗灯蓝 111,168,216 #6FA8D8 | _light 弱冷；强调靠室内 light |
| metro | 昼 | 混凝土灰 110,106,96 #6E6A60 | 钢轨冷蓝 58,74,90 #3A4A5A | 信号红 176,58,46 #B03A2E | _light 无（地下）；靠 light 阵列 |
| metro | 昏 | 暖灰褐 90,82,72 #5A5248 | 冷蓝灰 52,64,76 #34404C | 暖灯橙 216,160,74 #D8A04A | 站台两端暖灯，中段冷蓝 |
| metro | 夜 | 黑灰 22,24,28 #16181C | 深灰蓝 38,44,52 #262C34 | 灯管黄 232,192,96 #E8C060 | 灯管 3–5m 一节；信号灯红点缀 |
| bridge | 昼 | 钢灰 122,130,136 #7A8288 | 江天蓝 74,107,138 #4A6B8A | 栏红 192,57,43 #C0392B | _light 中性；fogcolor 江灰 #B8C4CC |
| bridge | 昏 | 暖褐 200,122,74 #C87A4A | 暮蓝 62,78,98 #3E4E62 | 落日金 232,176,96 #E8B060 | _light 橙；_ambient 蓝紫 |
| bridge | 夜 | 墨灰 18,22,28 #12161C | 深蓝灰 34,42,52 #222A34 | 桥灯黄 240,192,96 #F0C060 | _light 弱；灯杆 light 阵列（见 A18） |

色相推移：island 安全区浅青 #2E86A8 → 中段礁岩褐绿 → 终局沉船暖锈 #B0603A；wheat 麦金 #D9A63E → 土路褐 #8C5A2B → 终局谷仓深褐红 #6E3A28；maze 篱绿 #4A6B3A → 夹道黄绿收窄 → 终局暖灯 #D8B060；highrise 混凝土灰 #9AA8B0 → 钢结构蓝灰 → 终局塔吊橙/窗灯；metro 站台灰 #6E6A60 → 隧道冷蓝压暗 → 终局出口暖黄；bridge 引桥钢灰 #7A8288 → 桥面车壳杂色 → 终局停机坪暖金 #E8B060。

### A09 三色配比：主 ≥60% / 辅 25–35% / 强调 ≤10%
- **规则**：每段场景主色占 ≥60% 面积、辅色 25–35%、强调色 ≤10%，强调色只点在目标物上。
- **来源**：[文献] LDB texturing（gather a palette，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：主色面 ≥60%；强调色只出现在 ≤3 个目标物/段；强调色不铺满通道地面。
- **反例**：全段铺 5 种高饱和色平摊，无主次。

### A10 雾色随主色：与 _light 色相差 ≤30°，禁中性灰
- **规则**：fogcolor 取该时段主色的降饱和灰版，与 _light 同冷暖，禁止中性灰压全场。
- **来源**：[文献] VDC light_environment（"fog will look wrong if env_fog_controller settings don't correspond to the skybox"，https://developer.valvesoftware.com/wiki/Light_environment ）。
- **适用类型**：all
- **可测判据**：fogcolor 与 _light 色相差 ≤30°；fogcolor 饱和度 ≤主色 50%；禁止 R=G=B 中性灰雾。
- **反例**：用 128,128,128 中性灰雾盖一切，蓝天绿林全发灰。

### A11 材质染色克制：同族 $color ≤2 色阶
- **规则**：需要变色的面用 VMT $color 染，同一族材质染色不超过 2 个色阶。
- **来源**：[文献] LDB texturing（repeat 与 uniqueness，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：$color 只用于强调色面；同族相邻材质明度差 ≤30%；禁止每面单独染色。
- **反例**：同一批墙每面一个色，像彩色方块墙。

### A12 夜段不压暗贴图：albedo 明度 ≥昼段 70%
- **规则**：夜段靠灯降低照度造暗感，不许把 albedo 贴图烤黑。
- **来源**：[文献] LDB darkness（"don't rely on dark albedo textures to darken the scene; let the lights create darkness"，https://book.leveldesignbook.com/process/lighting/darkness.md ）。
- **适用类型**：metro / highrise / island / bridge
- **可测判据**：夜段贴图 albedo 与昼段同源；暗感由 _light/_ambient 衰减实现；贴图明度不低于昼段 70%。
- **反例**：把墙体贴成深褐近黑，白天夜里都黑，无法重打光。

### A13 色相推移连续：相邻段色差 ≤40°，全图色环 ≤180°
- **规则**：相邻区段主色色相差 ≤40°，不跳色；安全区到终局按各色相推移，不在中段突变。
- **来源**：[文献] Pixar 色彩脚本（Khan Academy · Pixar in a Box，https://www.khanacademy.org/computing/pixar ）。
- **适用类型**：all
- **可测判据**：相邻段 _light/主色色相差 ≤40°；全图主色环跨度 ≤180°；终局强调色与安全区形成对比即可。
- **反例**：安全区冷蓝、下一段突然品红，无过渡。

### A14 时段一致性：一关一套时段参数
- **规则**：同一关只选一个时段（昼/昏/夜），_light、_ambient、fogcolor、env_sun 必须同属一套，不混昼光夜雾。
- **来源**：[文献] VDC Outdoor areas（light_environment/env_sun/shadow_control 三者配合，https://developer.valvesoftware.com/wiki/Outdoor_areas ）。
- **适用类型**：all
- **可测判据**：一关一套时段参数（时段套数 = 1）；禁止昼 _light 配夜 fogcolor；切换时段需重配整套三色。
- **反例**：白天太阳配午夜蓝雾，物理矛盾。

### A15 安全区低饱和：主色饱和 ≤中段 80%
- **规则**：安全屋/出生区主色饱和度比中段低 ≥20%，传达"安全"。
- **来源**：[文献] Pixar 色彩脚本概念；LDB storytelling（环境叙事：安全区与危险区的视觉反差，https://book.leveldesignbook.com/process/env-art/storytelling.md ）。
- **适用类型**：all
- **可测判据**：安全区主色饱和度 ≤中段 80%；安全区不出现强调红橙；安全区照度平稳无大起伏。
- **反例**：安全屋涂成高饱和警示红，和终点一样紧张。

## 十四、光照层级（key / fill / 雾 / 投影灯，只写 L4D2(Source 2009) 做得到的手段）

### A16 key 主光：室外仅 1 个 light_environment，室内主灯 ≤2 盏/房
- **规则**：室外主光用 light_environment._light（太阳），室内主光用 1–2 盏主 light；key 为全场唯一主导方向。
- **来源**：[文献] LDB three-point（key 为 dominant 主光源，https://book.leveldesignbook.com/process/lighting/three-point.md ）；VDC light_environment（https://developer.valvesoftware.com/wiki/Light_environment ）。
- **适用类型**：all
- **可测判据**：室外全图仅 1 个 light_environment；室内主灯每间房 ≤2 盏；key 方向角全场一致。
- **反例**：房间里 4 盏灯各朝一个方向，没有主光。

### A17 key:fill 亮度比 3:1–5:1，暗部不死黑
- **规则**：key 比 fill 亮 3:1–5:1，暗部仍可辨认地面纹理。
- **来源**：[文献] Wikipedia Lighting ratio（(key+fill):fill，200:100=3:1、800:200=5:1，https://en.wikipedia.org/wiki/Lighting_ratio ）；LDB three-point（fill 用 ambient+隐形柔光点，https://book.leveldesignbook.com/process/lighting/three-point.md ）。注：该比值未在 L4D2 官方图逐盏复测，见附录 B-4。
- **适用类型**：all
- **可测判据**：key:fill 照度比 3:1–5:1；fill 由 _ambient + 房间内 dim light 承担；暗部仍可辨认地面纹理。
- **反例**：key:fill=1:1 平光，或 fill=0 全死黑。

### A18 fill 补光落点：亮度为主灯 25–35%，距地 96–144u，不朝天
- **规则**：补光（dim light）放在房间中部/檐下，不打上天花板；巷道段用低强度点灯补两侧墙根。
- **来源**：[文献] LDB three-point（fill：ambient+空中柔点灯，避免溅到天花，https://book.leveldesignbook.com/process/lighting/three-point.md ）。
- **适用类型**：metro / highrise / maze / bridge
- **可测判据**：补光 _light 亮度为主灯 25–35%；补光灯距地 96–144u；补光光斑中心落在墙面/地面，不朝天。
- **反例**：补光灯装在灯槽朝上打亮整片天花，浪费。

### A19 bounce 间接光（近似）：背光面相对 key ≥15%，无 bounce_light 实体
- **规则**：Source 无独立反弹实体，VRAD 间接光靠材质 $reflectivity 与 _ambient 近似；背光面用 dim light 补到可见。
- **来源**：[文献] VDC Light（_light/_distance/attenuation；$reflectivity 控制面反射，https://developer.valvesoftware.com/wiki/Light/en ）；LDB three-point。
- **适用类型**：all
- **可测判据**：背光面相对 key 照度 ≥15%；禁止出现纯黑贴墙面；间接感靠 _ambient 色偏暖/冷，不写"反弹灯"实体。
- **反例**：在 VMF 里放一个叫 bounce_light 的实体——引擎没有该实体。

### A20 雾档位（远郊/远海）：fogstart 2000–4000u / fogend 12000–20000u / maxdensity ≤0.4
- **规则**：远郊、远海大景用浅雾拉开纵深，主通道在 fogend 内全程可见。
- **来源**：[文献] VDC env_fog_controller（fogcolor/fogstart/fogend/fogmaxdensity 键，https://developer.valvesoftware.com/wiki/Env_fog_controller ）；档位为本工程设计建议（非 VDC 官方分档表，见附录 B-2）。
- **适用类型**：island / wheat / bridge
- **可测判据**：fogstart 2000–4000u；fogend 12000–20000u；fogmaxdensity ≤0.4；主通道在 fogend 内全程可见。
- **反例**：远海用近雾，1000u 外全白，对岸看不见。

### A21 雾档位（城市/桥面）：fogstart 1500–3000u / fogend 8000–14000u / maxdensity ≤0.5
- **规则**：城市与桥面中雾，不遮主通道。
- **来源**：[文献] VDC env_fog_controller（https://developer.valvesoftware.com/wiki/Env_fog_controller ）；档位为本工程设计建议（见附录 B-2）。
- **适用类型**：highrise / bridge / metro 出口
- **可测判据**：fogstart 1500–3000u；fogend 8000–14000u；fogmaxdensity ≤0.5；不遮主通道。
- **反例**：桥面雾压到 800u 内，车灯都看不见。

### A22 雾档位（室内隧道）：fogstart 400–1200u / fogend 3000–6000u / maxdensity ≤0.3
- **规则**：隧道/室内只用淡雾或不用雾。
- **来源**：[文献] VDC env_fog_controller（https://developer.valvesoftware.com/wiki/Env_fog_controller ）；档位为本工程设计建议（见附录 B-2）；现状 maze 三关无 env_fog_controller。
- **适用类型**：metro / maze 室内段
- **可测判据**：fogstart 400–1200u；fogend 3000–6000u；fogmaxdensity ≤0.3；新增不得超过此档。
- **反例**：隧道灌满浓雾，3m 外不见人。

### A23 env_projectedtexture 限额：全图 ≤3 盏，farz ≤1500u
- **规则**：投影纹理灯全图 ≤2–3 盏，只用于招牌/应急灯/洞口光斑，不做主照明。
- **来源**：[文献] VDC env_projectedtexture（"most expensive light entity, use sparingly"；lightcolor/lightfov/nearz/farz，https://developer.valvesoftware.com/wiki/Env_projected_texture ）；现状 15 图为 0 盏（`D:\L4D2_Work\_r517\map_audit_15.json`）。
- **适用类型**：all
- **可测判据**：全图 ≤3 盏；每盏 farz ≤1500u；新增须逐个登记；禁止用它铺光。
- **反例**：走廊每隔 300u 放一盏投影灯，帧率崩。

## 十五、材质语言（表面故事 + 色彩锚点 + 家族共存）

> 现状基线（`D:\L4D2_Work\reports\r517_texture_audit.md`）：全库 55 份 VMT 去重 $basetexture 仅 8 个；8 张 loose VTF 全为 BGR888 24bpp 无 alpha 无 DXT；136 张 pak 内嵌 VTF 全是 32×32 cubemap。家族表面状态（苔/潮/锈方向）为通用环境美术常识，未逐条引文献，见附录 B-6。

### 15.1 材质家族白名单（6 类各自 8–10 家族 + 允许表面状态）
> 表面状态：新=全新；旧=老化；磨=磨损露底；污=污渍/积水痕；裂=开裂；涂层=油漆/涂层剥落；锈=锈蚀；潮=潮湿反光；风=风化发白；苔=苔藓/植物附着。

- **island（礁岛海岸）8 家族**：①礁岩（粗面火山/珊瑚岩）旧/风/苔/潮；②沙滩（细沙）新/旧/潮（水线痕）；③海水（Water ocean_deep）旧/潮；④木栈道/渔船板旧/磨/裂/涂层；⑤礁上金属件（缆桩/锚）锈/潮/旧；⑥棚屋抹灰墙旧/污/裂/涂层；⑦棕榈/灌丛（nature）旧/苔；⑧滩涂碎石旧/潮/污。色彩锚点：礁岩褐绿 #6B6048、海水青 #2E86A8。
- **wheat（麦田乡野）8 家族**：①麦田作物（nature，齐腰高）旧/风；②土路（压实泥土）旧/污/潮（车辙）；③干草垛旧/磨；④农舍木板墙旧/磨/裂/涂层；⑤瓦/铁皮屋顶锈/旧/风；⑥谷仓混凝土基座旧/污/裂；⑦金属农机/水塔锈/涂层；⑧田间灌丛/林带（nature）旧。色彩锚点：麦金 #D9A63E、土路褐 #8C5A2B。
- **maze（篱径/巷道）8 家族**：①绿篱（nature 密植墙）旧/苔/磨（修剪面）；②小径泥土/碎石旧/污；③旧砖墙旧/裂/污/风；④石板/混凝土步道磨/裂/旧；⑤金属栅栏/架锈/旧；⑥木门/棚板旧/磨/裂；⑦路灯杆锈/涂层；⑧地被草本（nature）旧。色彩锚点：篱绿 #4A6B3A、土路黄褐 #8A7A55。
- **highrise（在建高层）9 家族**：①现浇混凝土（柱/墙/板）旧/污/裂/风；②钢结构（梁/柱/塔吊）锈/涂层/旧；③玻璃幕墙（网格）旧/潮（尘）；④安全网/防护板旧/污；⑤木模板残留印旧/磨；⑥脚手架管材锈/旧；⑦楼梯/踏步混凝土磨/裂；⑧管材/线缆槽旧/锈；⑨中庭地坪（环氧/磨石）磨/污。色彩锚点：混凝土灰 #9AA8B0、塔吊橙 #C86A3A。
- **metro（站台隧道）9 家族**：①站台混凝土（墙/地/柱）旧/污/裂/潮（渗水痕）；②瓷砖贴面旧/裂/缺片/污；③钢轨/道床金属锈/磨/旧；④站台边缘黄色安全线（涂料）磨/旧；⑤管线/桥架（金属）锈/旧；⑥顶棚抹灰/吊顶旧/污/裂；⑦长椅/亭（金属+木）锈/磨；⑧信号灯/标识牌旧/涂层；⑨道碴/排水沟旧/污/潮。色彩锚点：混凝土灰 #6E6A60、信号红 #B03A2E。
- **bridge（公路桥）10 家族**：①沥青桥面（磨损车道）旧/磨/污（油痕）/裂；②钢箱梁/桁架（金属）锈/涂层/旧；③护栏金属梁柱锈/磨/涂层；④混凝土护栏/缘石旧/裂/污；⑤标线涂料（黄白）磨/旧；⑥报废车辆车壳锈/裂/涂层/污；⑦桥墩/承台混凝土旧/潮/裂/风；⑧灯杆/电缆锈/旧；⑨伸缩缝金属齿板磨/锈；⑩江面/岸坡植被（nature）旧/苔。色彩锚点：钢灰 #7A8288、栏红 #C0392B。

### A24 表面故事顺序：每面 ≥1 处有方向痕迹，随机污渍 ≤20%
- **规则**：每面磨损/污渍/裂缝必须有成因（风雨、踩踏、渗水、锈蚀方向），不做无来源的随机脏点。
- **来源**：[文献] LDB storytelling（environmental storytelling：空间暗示过去事件，https://book.leveldesignbook.com/process/env-art/storytelling.md ）。
- **适用类型**：all
- **可测判据**：每面 ≥1 处有方向的痕迹（雨水下痕、踩踏磨面、锈水下流）；随机均匀污渍密度 ≤20%。
- **反例**：整面均匀撒点式污渍，像贴图滤镜。

### A25 家族共存白名单：单段 5–8 个，超表须补来源；禁跨类硬组合
- **规则**：同场景允许并存的家族见 15.1 白名单，跨类硬组合（如海滩出现地铁瓷砖）禁止。
- **来源**：[文献] LDB texturing（world texture 可复用但须统一语境，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：单段场景材质家族 5–8 个（现状 3–7，全关目标 ≥8 见 D50）；超出 15.1 表的家族须补来源说明。
- **反例**：沙滩段铺地铁站白瓷砖、麦田段放玻璃幕墙。

### A26 禁忌组合：同框新旧差 ≤1 个年代档
- **规则**：抛光大理石+锈铁板、全新塑料+朽木、亮面车漆+裸露混凝土新鲜切面不得同框。
- **来源**：[文献] LDB texturing（材质年代感一致，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：同框材质新旧差不超过一个年代档；禁止"崭新主体配废墟环境"无交代。
- **反例**：新车锃光瓦亮停在断壁残垣中间无原因。

### A27 色彩锚点唯一：标志色材质全关出现 3–6 次
- **规则**：每类只设 1–2 个标志色材质（见 15.1 锚点），全关重复出现作为记忆点。
- **来源**：[文献] LDB Composition（landmark 唯一性，https://book.leveldesignbook.com/process/blockout/massing/composition.md ）。
- **适用类型**：all
- **可测判据**：标志色材质全关出现 3–6 次；其余材质退为中性灰绿/灰褐；不新增第二个标志色。
- **反例**：每段换一个标志色，玩家记不住。

### A28 磨损分级一致：入口最重，沿行进方向渐变
- **规则**：同一通路地面磨损程度沿行进方向渐变（入口磨最重，深处轻），不反向。
- **来源**：[文献] LDB texturing（wall texture 三段式：中部可重复、上下边缘细节，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：主通道 0–300u 磨损面占比 ≥60%，300–800u 降到 30–40%，>800u ≤20%；反向即反例。
- **反例**：深处新路磨得比入口还亮。

### A29 涂层剥落方向：起剥点在接缝/阳角/朝上 ≥80%，边缘不规则
- **规则**：油漆/涂层剥落从迎风/朝上/接缝处起，边缘不规则，不做规则方块掉漆。
- **来源**：[文献] LDB texturing（edge detail 强调面板接缝，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：highrise / bridge / wheat
- **可测判据**：剥落边缘不规则边长差 ≥30%；起剥落点位于接缝/阳角/朝上面积 ≥80%；无规则矩形掉漆。
- **反例**：墙面上贴几个正圆/正方掉漆块。

### A30 潮湿反光克制：潮亮面 ≤15%，集中水线/低洼 200u 带
- **规则**：潮面只在低洼/水线/雨痕处用亮面，全段不做镜面湿墙。
- **来源**：[文献] LDB darkness（specular 增加夜感，而非整片提亮，https://book.leveldesignbook.com/process/lighting/darkness.md ）。
- **适用类型**：island / metro / wheat / bridge
- **可测判据**：潮亮面占该族材质 ≤15%；潮面集中在水线/低洼 200u 带；其余保持哑光。
- **反例**：整段墙贴湿亮反光贴图，像贴了保鲜膜。

## 十六、尺度与细节密度分级（1u=1in；人体参考物 + 近/中/远三档）

### A32 人体参考：玩家与门（门 80u 住宅 / 96u 商用，净宽 32–36u）
- **规则**：以玩家 72u 高、视线 64u 为基准；住宅门 80u 高，商用/高挑门洞 96u，门洞净宽 32–36u。
- **来源**：[文献] VDC Dimensions（玩家高/视线，https://developer.valvesoftware.com/wiki/Dimensions ）；住宅门 80in 标准（Murphy Door，https://murphydoor.com/blogs/murphy-door-insights/is-a-door-7-feet-tall-8bv5jzm ）；96in 商用/高端档（UWG，https://uwgco.com/resources/standard-interior-door-sizes/ ）。
- **适用类型**：all
- **可测判据**：门高 80u（住宅）/96u（商用）；门洞净宽 32–36u；玩家 72u 高、eye 64u。
- **反例**：门做到 140u 高或 50u 高，比例失真。

### A33 人体参考：台阶与护栏（踢面 7–8u / 踏面 11–12u / 护栏 42–48u / 扶手 34–38u）
- **规则**：台阶踢面 7–8u、踏面 11–12u；护栏 42–48u（IBC 42in 起步，游戏舒适加高）；扶手 34–38u；临空侧必设护栏。
- **来源**：[文献] IBC 护栏 42in（SWW/ICC 摘要 PDF）；ADA/Access Board 踏步踢面 4–7in、扶手 34–38in（https://www.access-board.gov/ada-and-accessibility-standards/ ）；JTG D81-2017 人行道栏杆 110cm=43.3u（`reports\r517_design_B_engineering.md` 第24行，交通运输部 PDF http://xxgk.mot.gov.cn/jigou/glj/202006/P020220401593792273853.pdf ）。
- **适用类型**：all
- **可测判据**：踢面 7–8u；踏面 11–12u；护栏 42–48u；扶手 34–38u；临空侧必设护栏。
- **反例**：踢面 12u 一步跨两级、护栏只到 24u。

### A34 人体参考：家具与设备（桌 30u / 椅座 18u / 吧台 36u / 层高 96–108u / 车宽 75–85u）
- **规则**：吧台/窗台 36u；桌高 30u；椅座 18u；轿车宽 ≈79u（2m）；层高 96–108u。
- **来源**：[本机估计] 轿车 2m≈79u（`reports\r517_design_C_custom_bridge.md` 第6行，画面相对估计 ±30%，未引擎标定）；[文献] VDC Dimensions 常用物体表（https://developer.valvesoftware.com/wiki/Dimensions ）。
- **适用类型**：all
- **可测判据**：桌 30u/椅座 18u/吧台 36u；层高 96–108u；车辆宽 75–85u。
- **反例**：桌子高 60u 像柜台、椅子 40u 高像王座。

### A35 近景细节（1–3m，39–118u）：小细节间距 12–24u，≥3 类可辨小物
- **规则**：近景铺可看清的小细节：铆钉、砖缝、碎屑、贴纸。
- **来源**：[文献] LDB texturing（normal map 承载微观划痕，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：1–3m 内独立小细节间距 12–24u；≥3 类可辨认小物（碎屑/铆钉/标识）。
- **反例**：近景整面大平贴图，1m 内无任何可读细节。

### A36 中景细节（5–15m，197–591u）：物件簇间距 60–120u，每簇 2–5 件
- **规则**：中景只放成簇的中物件：垛、箱、灯、路牌，不铺单颗碎物。
- **来源**：[文献] LDB Composition（密度对比：开阔地被窄结构包围，https://book.leveldesignbook.com/process/blockout/massing/composition.md ）。
- **适用类型**：all
- **可测判据**：5–15m 物件簇间距 60–120u；每簇 2–5 件；不铺单颗碎物。
- **反例**：中景均匀撒单件杂物，远看像芝麻点。

### A37 远景细节（30m+，≥1181u）：无 <48u 碎物，仅留 ≥120u 大件
- **规则**：远景只保留大色块与轮廓线，不铺碎细节，靠剪影与色块读形。
- **来源**：[文献] LDB darkness（远景靠剪影与地平线，https://book.leveldesignbook.com/process/lighting/darkness.md ）。
- **适用类型**：island / bridge / highrise / wheat
- **可测判据**：30m+ 不出现 <48u 的独立碎物；远景仅保留 ≥120u 的大件/色块；禁止远景重复堆模型。
- **反例**：把近处模型复制一摞到远景，近大远小全乱。

## 十七、天空盒与天气可读性

### A38 三实体方位一致：light_environment / env_sun / shadow_control 的 Pitch、Yaw 相同
- **规则**：三实体 angles 逐项相同，env_sun 只放辉光不照明。
- **来源**：[文献] VDC Outdoor areas（三者配套、同 angles，https://developer.valvesoftware.com/wiki/Outdoor_areas ）；VDC light_environment（https://developer.valvesoftware.com/wiki/Light_environment ）。
- **适用类型**：all（室外段）
- **可测判据**：三实体 angles Pitch/Yaw 逐项相同；env_sun 不调亮度参数；缺 shadow_control 动态阴影会错。
- **反例**：三实体朝向各写各的，影子与太阳方向打架。

### A39 太阳方位与雾色同源：_light 方位与 env_sun 一致，雾色同冷暖
- **规则**：env_sun 辉光位置、_light 方向、fogcolor 冷暖必须同套；太阳在左则高光在左。
- **来源**：[文献] VDC light_environment（fog 须与 skybox 对应，https://developer.valvesoftware.com/wiki/Light_environment ）。
- **适用类型**：all（室外段）
- **可测判据**：_light 方位角与 env_sun sprite 方位一致；fogcolor 与 _light 同冷暖（色相差 ≤30°，同 A10）；高光面与背光面分布符合该方位。
- **反例**：太阳在右侧，建筑左侧反而被打亮。

### A40 天气可读性底线：主通道 1500u 内可辨，fogmaxdensity ≤0.5
- **规则**：雨/雾天不许整屏发灰，主通道可辨认距离 ≥1500u（约 38m）；雨天用 func_precipitation 降水，不拿雨代替雾。
- **来源**：[文献] VDC env_fog_controller（fogmaxdensity 上限键，https://developer.valvesoftware.com/wiki/Env_fog_controller ）；LDB darkness（暗而可读，https://book.leveldesignbook.com/process/lighting/darkness.md ）；1500u 为设计底线，无官方规范条文，见附录 B-5。
- **适用类型**：all
- **可测判据**：主通道 1500u 内可辨认地面与掩体轮廓；fogmaxdensity ≤0.5；雨天用 func_precipitation 降水，不拿雨代替雾。
- **反例**：雨雾天 300u 外全灰，玩家不知往哪走。

### A41 降水不替代雾：雨层密度独立于 fogcontroller
- **规则**：雨（func_precipitation）只做氛围层，雾仍按 A20–A22 档位独立设，两者参数不互相覆盖。
- **来源**：[文献] VDC Outdoor areas（func_precipitation 为 brush 实体雨雪，https://developer.valvesoftware.com/wiki/Outdoor_areas ）。
- **适用类型**：wheat / island / bridge 雨天段
- **可测判据**：雨层密度独立于 fogcontroller；雨天 fogstart 不下压于 A21 档；禁止用加大雨量代替浓雾。
- **反例**：雨下到看不见，以为就是雾了。

## 十八、反例库（"这样做就廉价"，每条写违反后的可观测症状；阈值回指正文条目）

### A42 纯色大平面替代层次
- **规则**：禁止用一个纯色大平面代替材质层次，墙面/地面必须有磨、污、缝、色阶变化。
- **来源**：[文献] LDB texturing（world texture 须有可重复中部与边缘细节，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：单面 ≥400u² 的纯色无变化面积 ≤10%。
- **反例（观测症状）**：远远一堵单色墙/一块单色地，像画图软件填色，走近无细节。

### A43 贴图密度 4m 内跳变
- **规则**：同一通路 4m（157u）内贴图重复密度跳变 >2 倍即廉价。
- **来源**：[文献] LDB texturing（repeat 一致性，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：157u 内同族贴图尺度比 ≤2:1；禁止相邻面拉伸倍数差 >2。
- **反例（观测症状）**：前一面砖大如枕，后一面砖小如豆，尺度错乱。

### A44 同房间 >5 材质家族乱炖
- **规则**：单房间同时出现 ≥6 个互不相关材质家族（瓷片+木+金属+大理石+塑料…）。
- **来源**：[文献] LDB texturing（palette 克制，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：单房间家族 ≤5（全关总量 ≥8 见 D50，但单室收敛）。
- **反例（观测症状）**：视线内十种材质互相打架，像杂物间展览。

### A45 黑贴图冒充夜晚（同 A12）
- **规则**：把 albedo 烤黑当夜景，换灯后依旧黑。
- **来源**：[文献] LDB darkness（https://book.leveldesignbook.com/process/lighting/darkness.md ）。
- **适用类型**：metro / highrise
- **可测判据**：夜段贴图明度 ≥昼段 70%（同 A12）。
- **反例（观测症状）**：白天再看墙也是黑的，无法二次打光。

### A46 平光无阴影终止
- **规则**：全场平光、没有任何区域落到 0% 黑，动态范围没用满。
- **来源**：[文献] LDB darkness（some shadows terminate into 0% black，https://book.leveldesignbook.com/process/lighting/darkness.md ）。
- **适用类型**：all
- **可测判据**：至少 2 处阴影区落到接近 0% 黑；其余保留层次。
- **反例（观测症状）**：画面发灰发闷，没有明暗对比，像蒙了纱。

### A47 中性灰雾盖全场（同 A10）
- **规则**：fogcolor 用 128,128,128 中性灰，把蓝/绿/暖色全部抹平。
- **来源**：[文献] VDC light_environment（fog 与 skybox 对应，https://developer.valvesoftware.com/wiki/Light_environment ）。
- **适用类型**：all
- **可测判据**：fogcolor 非中性灰，色相差 ≤30°（同 A10）。
- **反例（观测症状）**：蓝天、金麦、红桥全部褪成灰绿，照片式发灰。

### A48 env_projectedtexture 滥用（同 A23）
- **规则**：全图放多盏投影灯做主照明。
- **来源**：[文献] VDC env_projectedtexture（最贵实体，sparingly，https://developer.valvesoftware.com/wiki/Env_projected_texture ）。
- **适用类型**：all
- **可测判据**：全图 ≤3 盏（同 A23）。
- **反例（观测症状）**：帧率下降、光斑重叠、边缘硬切。

### A49 护栏无节距随机摆
- **规则**：护栏不按节距、不等高、东倒西歪。
- **来源**：[实测] 本机 c5m5_bridge 护栏节距中位 256u（`reports\r517_design_A_official.md` A12，189 件，`r517_tactical.py` rail_families）；JTG D81 栏杆高度（`reports\r517_design_B_engineering.md` 第24行）。
- **适用类型**：bridge / highrise
- **可测判据**：护栏节距 256u 一档、高度统一 42–48u（同 A33）。
- **反例（观测症状）**：栏杆高低不齐、间距忽大忽小，像临时围挡。

### A50 门高/层高错误（同 A32/A34）
- **规则**：门 140u 或 50u、层高 60u 或 160u。
- **来源**：[文献] VDC Dimensions（https://developer.valvesoftware.com/wiki/Dimensions ）；Murphy Door 门高标准（https://murphydoor.com/blogs/murphy-door-insights/is-a-door-7-feet-tall-8bv5jzm ）。
- **适用类型**：all
- **可测判据**：门 80/96u、层高 96–108u（同 A32/A34）。
- **反例（观测症状）**：人进门低头、天花板压头顶，比例假。

### A51 远景铺碎细节（同 A37）
- **规则**：30m 外堆满小模型，近大远小混乱。
- **来源**：[文献] LDB Composition（远景靠色块，https://book.leveldesignbook.com/process/blockout/massing/composition.md ）。
- **适用类型**：all
- **可测判据**：远景无 <48u 碎物（同 A37）。
- **反例（观测症状）**：远处一片碎屑噪点，没有轮廓层次。

### A52 无来源随机杂物堆（禁止"加杂物/补细节"冒充美术）
- **规则**：用堆杂物冒充美术，杂物无成因、无功能；所有摆放物件必须挂成因（废弃车辆/设备/补给）并可数。
- **来源**：[文献] LDB storytelling（https://book.leveldesignbook.com/process/env-art/storytelling.md ）。
- **适用类型**：all
- **可测判据**：杂物必须挂成因（废弃车辆/设备/补给），单簇 ≤5 件；细节丰富度以独特模型数（D50）、簇件数（A36）计数，不得用"随便摆点东西"替代。
- **反例（观测症状）**：空地凭空堆一箱桶，和场景无关。

### A53 新旧混搭无交代（同 A26）
- **规则**：崭新主体与废墟环境同框无叙事解释。
- **来源**：[文献] LDB texturing（年代一致，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：新旧差不超过一个年代档（同 A26）。
- **反例（观测症状）**：新车亮漆停在断壁里，像穿帮。

### A54 表面均匀撒点污渍（同 A24）
- **规则**：整面均匀撒污点，无方向无成因。
- **来源**：[文献] LDB storytelling（痕迹要讲过去事件，https://book.leveldesignbook.com/process/env-art/storytelling.md ）。
- **适用类型**：all
- **可测判据**：有方向痕迹 ≥80%（同 A24）。
- **反例（观测症状）**：墙面像喷了一层灰雾滤镜，无雨痕无磨面。

### A55 同材质三色阶以上染色（同 A11）
- **规则**：同族材质 $color 染出 3 个以上色阶。
- **来源**：[文献] LDB texturing（uniqueness 克制，https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：同族染色 ≤2 阶（同 A11）。
- **反例（观测症状）**：同排墙三种灰，花得像屏风。

### A56 白天太阳配午夜雾（同 A14）
- **规则**：_light 昼白、fogcolor 夜蓝，时段打架。
- **来源**：[文献] VDC Outdoor areas（三实体配套，https://developer.valvesoftware.com/wiki/Outdoor_areas ）。
- **适用类型**：all
- **可测判据**：一关一套时段（同 A14）。
- **反例（观测症状）**：天亮堂堂却雾气深蓝，物理矛盾。

### A57 引导线当导航（同 A07）
- **规则**：靠地面标线/发光箭头引导方向，而非布局。
- **来源**：[文献] LDB Composition（leading lines 不引导视线，https://book.leveldesignbook.com/process/blockout/massing/composition.md ）。
- **适用类型**：all
- **可测判据**：方向靠通道加宽/高差/灯，不靠箭头（同 A07）。
- **反例（观测症状）**：箭头画了玩家仍迷路，通道本身无方向感。

### A58 单室材质家族超量（同 A44）
- **规则**：单房间 6+ 家族（A44 加强观测版）。
- **来源**：[文献] LDB texturing（https://book.leveldesignbook.com/process/env-art/texturing.md ）。
- **适用类型**：all
- **可测判据**：单室 ≤5 家族（同 A44）。
- **反例（观测症状）**：一屋之内瓷砖、木、铁、大理石、塑料全齐，廉价拼贴感。

---

## 删除清单（合并中被删/合并的 7 条，原两章正文均不保留）

| 原编号 | 处理 | 理由分类 | 去向 |
|---|---|---|---|
| D31 | 并入 D11 | 重复（同一"支线≤主线30%且≤480u"主张） | 阈值并入 D11，来源并集 |
| D47 | 并入 A07 | 重复（同一"leading lines 不导航"主张） | 并入 A07 |
| D48 | 并入 D44 | 重复（同一引导优先级/仲裁主题） | 仲裁规则并入 D44 |
| A08 | 并入 D06 | 重复（同一"竞技场前 vista"主张，取更严：可视≥60%、距150–256u、高差40–160u） | 并入 D06 |
| A31 | 并入 D50 | 重复（maze 家族补缺，家族阈值取更严 ≥8） | 并入 D50 |
| D51 | 移出正文 | 无独立量化阈值（"不按灯数打分"为打分口径说明） | 移入附录 C 打分口径 |
| D52 | 移出正文 | 无独立量化阈值（"按 prop 计数不按面"为计数口径） | 移入附录 C 打分口径 |

分类计数：重复/冲突合并 5；无独立阈值（方法论）2；无来源 0；无适用类型 0；无反例 0。

---

# 附录 A　来源 URL / 文件清单（合并去重，逐条可复核）

- **S1** VDC《Dimensions (Half-Life 2 and Counter-Strike: Source)/en》：玩家碰撞 32×32、站立 72/蹲 36、眼高 64/28、门 48×108、走廊 64×128、最小路径 33/46、台阶 18、梯度 45.573°、跑跳 176。https://developer.valvesoftware.com/wiki/Dimensions_(Half-Life_2_and_Counter-Strike:_Source)/en ；常用物体表 https://developer.valvesoftware.com/wiki/Dimensions
- **S2** Valve 官方博客 Phil Co《12 Terms from the Left 4 Dictionary》（2010-03-19，Close Quarters/Narrow Flow/Wide Flow/Capillaries/Masking/Tube/King of the Hill/Fish in a Barrel/One-Way/Return/Holdout/Sanitizing）。https://www.l4d.com/blog/post.php?id=3623 ；词条索引 https://developer.valvesoftware.com/wiki/Left_4_Dictionary
- **S3** Mike Booth, GDC 2009《Replayable Cooperative Game Design: Left 4 Dead》官方 PDF（ADP 四态、Mob 90–180s、Boss 沿 escape path、禁脚本触发、Weapon Cache/Scavenge Items）。https://cdn.cloudflare.steamstatic.com/apps/valve/2009/GDC2009_ReplayableCooperativeGameDesign_Left4Dead.pdf
- **S4** Mike Booth, AIIDE 2009《The AI Systems of Left 4 Dead》slides（Mob 20–30、75% 从后、Sustain Peak 3–5s、Relax 30–45s、Boss 三选一不重复）。Valve 出版物索引 https://www.valvesoftware.com/en/publications ；可读镜像 https://device.report/m/5dfbc6b9b0da092b6d849092355e85f87ec8b4f3d1b02d6ee51315a9fcb2bf46
- **S6** 本机实测：`reports\r517_design_A_official.md` A01–A17（桥 c5m5_bridge 与 c5m4_quarter/c1m4_atrium/c2m5_concert 的 BSP/NAV 只读解析 + director_gauntlet.nuc），原始数据 `D:\L4D2_Work\_r517\`（`ent_geom2.json`/`static.json`/`conn.json`/`bridge_ents.json`）；LDB 各章：Encounter https://book.leveldesignbook.com/process/combat/encounter ；Cover https://book.leveldesignbook.com/process/combat/cover ；Metrics https://book.leveldesignbook.com/process/blockout/metrics ；Wayfinding https://book.leveldesignbook.com/process/blockout/wayfinding ；Composition https://book.leveldesignbook.com/process/blockout/massing/composition ；D6 Lighting https://book.leveldesignbook.com/process/lighting/d6-lighting ；Pacing https://book.leveldesignbook.com/process/preproduction/pacing ；three-point https://book.leveldesignbook.com/process/lighting/three-point.md ；darkness https://book.leveldesignbook.com/process/lighting/darkness.md ；texturing https://book.leveldesignbook.com/process/env-art/texturing.md ；storytelling https://book.leveldesignbook.com/process/env-art/storytelling.md
- **S7** 本机弱样本（视频抽帧，n 小、±30%）：`reports\r515_solo_route_laws.md`（L01/L03/L05/L06/L12/L13/L16）。
- **S8** `reports\r517_design_C_custom_bridge.md`（9 视频 33 帧画面相对估计，±30%）。
- **S9** `reports\r517_bridge_design_laws.md`（C1-1 坡比 ≤0.09、C1-3 平地 126u、C2-5 双层 300–340u、C3-1 跳口 60–90u、G7 高差节奏；仓库常量 RiverBridgeSpans.ts）。
- **S10** `D:\L4D2_Work\_r517\map_audit_15.json` + `reports\r517_map_audit_static.md`（n=15 静态体检底表）；材质审计 `D:\L4D2_Work\reports\r517_texture_audit.md`（55 VMT / 8 去重 basetexture）。
- **S12** 社区 cvar 弱源：AlliedModders Survivor Utilities 插件默认跑速 220（社区口径，非官方文档）。https://forums.alliedmods.net/printthread.php?t=335683
- **S13** TF2Maps.net《[GUIDE] Scale and your map》（64–256 满伤/1028 减半/2048 狙击；室内 256–1028、开阔 1028–2600，TF2 跨作参照）。https://tf2maps.net/threads/guide-scale-and-your-map.12605/
- **美术 VDC 实体页**：light_environment https://developer.valvesoftware.com/wiki/Light_environment ；Outdoor areas https://developer.valvesoftware.com/wiki/Outdoor_areas ；Light https://developer.valvesoftware.com/wiki/Light/en ；Env_fog_controller https://developer.valvesoftware.com/wiki/Env_fog_controller ；Env_projected_texture https://developer.valvesoftware.com/wiki/Env_projected_texture ；Gauntlet Finale https://developer.valvesoftware.com/wiki/Gauntlet_Finale
- **美术外部参考**：Wikipedia Composition (visual arts) https://en.wikipedia.org/wiki/Composition_(visual_arts) ；Wikipedia Lighting ratio https://en.wikipedia.org/wiki/Lighting_ratio ；Khan Academy · Pixar in a Box https://www.khanacademy.org/computing/pixar ；Murphy Door 门高标准 https://murphydoor.com/blogs/murphy-door-insights/is-a-door-7-feet-tall-8bv5jzm ；UWG 室内门尺寸 https://uwgco.com/resources/standard-interior-door-sizes/ ；US Access Board ADA 标准 https://www.access-board.gov/ada-and-accessibility-standards/ ；JTG D81-2017 交通运输部 PDF http://xxgk.mot.gov.cn/jigou/glj/202006/P020220401593792273853.pdf （索引见 `reports\r517_design_B_engineering.md`）。

# 附录 B　未取得原文的条目（**不得用于 P2 打分**）

> 下列 16 条要么未取得官方原文/实测数值，要么为本工程设计建议或通用常识，一律不得进入附录 C 的 P2 打分与硬阈值；只能作为方向备注，上机 VRAD/引擎标定后再决定是否转正。

| # | 条目 | 缺什么 | 现状来源 |
|---|---|---|---|
| B1 | 战斗/安静/探索 beat 的时长占比百分比 | Valve 未公布比例，LDB 只给四类交替定性 | 无（D38 正文只写定性结构） |
| B2 | 狙击位/被狙击位的暴露时长（秒） | 无任何官方或指南给出秒数 | 无 |
| B3 | 官方室内战斗房间小/中/大实测尺寸 | 本机只测桥（A 报告），未解析室内 BSP 房间几何 | A 报告自述未测室内（D01 中/大档为推导） |
| B4 | VDC《Checkpoints and Safe Rooms》官方安全屋尺寸/配置清单 | developer.valvesoftware.com 被 Anubis 反爬拦截，web 不可达 | 无原文（D40/D42 仅用 A04 实测间距与 C1-3 常量） |
| B5 | VDC《Panic Events》《L4D Design Theory》页数值 | 同上 Anubis 拦截；crescendo 波次时序未解包 VPK | 无原文 |
| B6 | LDB `process/combat/balance.md`（choke 公平性、对称选项、no man's land） | 本站合规拦截，.md 直链取不到 | 无原文（D14 只写定性） |
| B7 | LDB `process/layout/flow/verticality.md`（楼梯/平台量化建议） | 合规拦截未取得 | 无原文（垂直度数值只用 VDC/LDB Metrics/C1-1） |
| B8 | 可破坏掩体摧毁后的通路宽度变化 | 无 L4D2 实测或指南数值 | 无（D28 只写"露新通路/射角"，不给宽度） |
| B9 | L4D2 幸存者官方精确移动速度（u/s） | 仅社区 cvar 指南/插件默认 220，无官方 cvar 文档 | S12 社区弱源（D40 秒数明确标为 220u/s 假设推算） |
| B10 | 官方安全屋补给配置清单（医疗包/弹药数量） | VDC 页被拦，A 报告仅实测簇间距 | 无原文（D41 只给间距不给数量） |
| B11 | 各时段 palette 具体 RGB（13.1 色板） | 工程起始建议值，未取得官方 L4D2 关卡实测色值（官方 BSP 未解包取色） | 上机须 VRAD 试调 |
| B12 | 雾档 fogstart/fogend 数值（A20–A22） | 本工程设计建议，非 VDC 官方推荐表；VDC 页未给按距离分档硬数值 | VDC 仅实体键名有据 |
| B13 | 色彩脚本 Pixar 原始色板图 URL | 未取到，仅引 Khan Academy · Pixar in a Box 课程页与概念，未逐帧核对 | 无原图 |
| B14 | key:fill 3:1–5:1（A17） | 来自摄影棚 ratio 定义，未在 L4D2 官方图内逐盏灯实测比值 | Wikipedia/LDB 概念源 |
| B15 | 雨/夜 fogmaxdensity ≤0.5、主通道 1500u 可读（A40） | 设计底线，无官方规范条文 | VDC 仅 fogmaxdensity 键有据 |
| B16 | 各材质家族表面状态（苔/潮/锈方向，15.1 表） | 通用环境美术常识，未逐条引文献 | 无逐条文献 |

# 附录 C　P2 逐图打分判据清单（86 行；每行 = 规则编号 / 维度 / 阈值与单位 / 适用类型 / 数据来源）

> 打分口径（原 D51/D52 移入，非独立规则）：①光照维度只评明暗对比（A17/A46/A46 阴影终止）与出口照明，**不统计 light 实体数**；②细节维度按 prop_static/prop_dynamic 实体计数（A35/A36/D50），**不按面/ku² 冒充细节**，面密度仅作辅助；③"需探针"= 静态扫描算不了，必须进图用探针量（视线长度、可走连通、可站立面积三类）；其余为静态可算（VMF/NAV/实体表/JSON 直读）。

| # | 规则编号 | 维度 | 阈值与单位 | 适用类型 | 数据来源 |
|---|---|---|---|---|---|
| 1 | D01 | 房间尺度（内接直径） | 小室 D≤800；中室 800<D≤1600；大场 D>1600 u | all | 静态可算 |
| 2 | D02 | 小室入口控制 | 开口 N≤2；单开口净宽 ≤128u | maze/metro/highrise/island | 静态可算 |
| 3 | D03 | 可站立站位/依托边 | 中室可换站位 ≥2 处、间距 128–512u；大场单侧依托 ≥64u 高、100% 长 | all | 需探针（可站立面积） |
| 4 | D04 | 退路连通 | ≥1 条 NAV 退路；前段 128u 不与主入口同侧；宽 ≥48u | all | 需探针（可走连通） |
| 5 | D05 | 高台双向可达 | 上下通路 ≥2 条；单向位面积 ≤房间 20% | highrise/island/bridge/wheat | 需探针（可走连通） |
| 6 | D06 | 战斗前 foothold/vista | 距场 150–256u；可视 ≥60% 行走面；高差 40–160u | highrise/island/metro/bridge | 需探针（视线长度/可站立） |
| 7 | D07 | 通道净宽 | 侧身缝 48–64；通行巷 64–96；主街 96–160；开阔 >320；极限缝 ≥33 u | all | 静态可算 |
| 8 | D08 | 通道净高 | 主 h≥128；站立受压 73–128；蹲洞 37–73 且 ≤256 u | metro/maze/highrise/island | 静态可算 |
| 9 | D09 | 直段/拐弯节奏 | 直段 590–1575u；同向连弯 ≤2 次 | maze/metro/island/wheat | 静态可算（NAV 路径） |
| 10 | D10 | Tube 平行支路 | 分支点 ≥2 支路；长差 ≤50%；Tube 宽 ≥64u | metro/island/bridge/highrise | 需探针（可走连通） |
| 11 | D11 | 死巷长度/末端奖励 | L≤主线段×0.30 且 ≤480u；末端 32u 内拾取/凹位 | all | 静态可算 |
| 12 | D12 | Choke 尺度 | 宽 48–128u；纵深 96–256u | maze/metro/bridge/island | 静态可算 |
| 13 | D13 | Choke 半身掩体 | 两端 64u 内各 ≥1 个；高 39–49u；净留 ≥48u | maze/metro/bridge | 静态可算 |
| 14 | D14 | 卡点绕行 | NAV 度数 ≥3；绕行宽 ≥48u、长 ≤卡点×2 | bridge/island/highrise/metro | 需探针（可走连通） |
| 15 | D15 | 卡点到补给距离 | 桥类 ≤2400u；非桥待测 | bridge/island/metro | 静态可算 |
| 16 | D16 | 单 leg 高差次数 | 1–2 处/leg；连续两 leg 不全平（z 差 ≥64u）；层簇 ≤2 | all | 静态可算（NAV z） |
| 17 | D17 | 踏步/跳台 | 踏步 ≤18u；可跳 18<h≤20 且台宽 ≥32u；>56u 不可翻 | all | 静态可算 |
| 18 | D18 | 坡比/楼梯 | 楼梯 30–35°(0.577–0.700)；极限 ≤45.573°；引坡 ≤0.09；平台 ≥128u/12–16 踏步 | highrise/metro/bridge/island | 静态可算 |
| 19 | D19 | 可跳断口 | 60–90u；90–176 配跨法道具；>176 绕行；禁连跳 | bridge/island/highrise | 静态可算 |
| 20 | D20 | 双层高差 | Δz 300–340u；层间通道 ≥2 | bridge/highrise/metro | 静态可算 |
| 21 | D21 | 通视距离三档 | 近战 ≤256；交火 256–1028；狙击 1028–2048；>2048 线 ≤2 条 u | all | 需探针（视线长度） |
| 22 | D22 | 掩体间距（桥类） | 中位 ≤256u；p90 ≤475u | bridge/wheat/island/metro | 静态可算（实体坐标） |
| 23 | D23 | Masking 植被带 | 厚 64–256u；视线穿透 <30%；每段 ≤2 处 | wheat/island/maze | 静态可算 |
| 24 | D24 | 长视线中段遮挡 | >1028u 线中段 ≥1 遮挡切成 ≤1028 两段 | highrise/bridge/island | 需探针（视线长度） |
| 25 | D25 | 视线用途登记 | >512u 视线逐条登记用途；无用途删除 | all | 需探针（视线长度） |
| 26 | D26 | 掩体三级高度 | 半身 39–49；全身 ≥69；非掩体 ≤20 u；半:全 ≈2:1 | all | 静态可算 |
| 27 | D27 | 掩体四属性 | 宽 ≥64u；高/宽/实/朝四项齐备 | all | 静态可算 |
| 28 | D28 | 可破坏掩体 | ≤2 个/区；破坏后 64u 内露新通路/射角 | maze/metro/island | 静态可算 |
| 29 | D29 | 掩体密度（桥类） | 7–10 个/1000u（桥头 ≤7）；间隙 ≥32u；>500u 内 ≤12 个 | bridge/wheat/island | 静态可算 |
| 30 | D30 | 错身通道 | freestanding 四周 ≥64u；directional 端头 ≥48u | all | 静态可算 |
| 31 | D32 | 奖励分级 | 消耗品末端 32u；二级 cache 2–4 候选、距主线 ≥128u | all | 静态可算 |
| 32 | D33 | One-Way 落差 | ≤2 处/图；落差 ≥64u 无回攀 | highrise/island/bridge/metro | 需探针（可走连通） |
| 33 | D34 | Capillary 功能标签 | 无标签凹位 =0 个；每凹位 1 标签 | maze/metro/island/highrise | 静态可算 |
| 34 | D35 | Director 节拍 | Sustain Peak 3–5s；Relax 30–45s（L4D2 实测 25–35s）；安静段 ≥30s 步行（参考 6600u） | all | 静态可算（排布） |
| 35 | D36 | Mob 节奏 | 间隔 90–180s；规模 20–30；75% 从后；队后留候选区 | all | 静态可算（几何候选区） |
| 36 | D37 | Boss 排布 | 相邻不同类；强制 Tank 75–82%、距终点 3900–4000u | bridge/highrise/island | 静态可算 |
| 37 | D38 | Beat 四类交替 | 四类齐全（=4）；首 =Explore；末档 ≤峰值 | all | 静态可算（排布表） |
| 38 | D39 | 禁脚本刷怪 | 固定时间刷怪 trigger =0 个 | all | 静态可算（VMF 扫描） |
| 39 | D40 | 安全屋/节点间距 | 普通 8100–9400；室内 finale 2400–3000；短 finale 800–1500 u | all | 静态可算（NAV 坐标） |
| 40 | D41 | 补给簇间距 | 长段中位 1500–1600；短关 150–200（p90≤700）；急救包 1500–2300 u | bridge/island/metro/highrise | 静态可算 |
| 41 | D42 | 安全屋门前平地 | ≥126u 水平平地；门避主来袭向 | bridge/island/metro | 静态可算 |
| 42 | D43 | Holdout 工具/站位 | 256u 内爆炸物 ≥2；站位 ≥2；就绪前 1 Tank | bridge/highrise/island/metro | 需探针（可站立面积） |
| 43 | D44 | 引导优先级/仲裁 | 主出口照明 100%；禁行路物理封死 100%；无同亮冲突引导 | all | 静态可算 |
| 44 | D45 | 灯光三式 | 每主出口 1 焦点/1 对框架光；无灯段 ≤1/3 | maze/metro/island/highrise | 静态可算 |
| 45 | D46 | 目标对比/朝向 | 目标在前进方向 ±60°；有明暗/色相对比 | all | 静态可算（几何角度） |
| 46 | D49 | 垂直层簇数 | maze ≥5；island/metro ≥8；highrise ≥12（簇） | maze/highrise/island/metro/wheat | 静态可算（JSON layers） |
| 47 | D50 | 独特模型/材质家族 | maze 模型 ≥25、家族 ≥8；其余模型 ≥40、家族 ≥5；全关家族 ≥8（个/族） | maze/wheat/island/metro/highrise | 静态可算（JSON+VMT） |
| 48 | A01 | 定场机位高度 | eye 56–72u（默认 64）；俯视 96–120≤160；距路标 200–600u | all | 静态可算 |
| 49 | A02 | 三分法定场 | 偏离交点 ≤10% 画幅；权重差 ≤1.6:1；禁居中 | all | 静态可算（取景框） |
| 50 | A03 | 前景遮挡（定场） | 遮挡 15–30%；距机位 60–150u；不过中心线 | all | 静态可算 |
| 51 | A04 | 前景夹持（巷段） | 25–40%；夹墙净宽 120–220u；高差 ≤40u | maze/metro/bridge/highrise | 静态可算 |
| 52 | A05 | 框景 | 竖线偏三分线 ≤5%；目标偏上 1/3；开口 ≥240u 门/≥400u 桥塔 | bridge/highrise/metro/island/maze | 静态可算 |
| 53 | A06 | 逆光剪影 | 主体:背景照度 ≤1:3；轮廓连续 ≥118u；仅定场终局 | bridge/island/highrise/wheat | 静态可算（照度比） |
| 54 | A07 | 引导线（仅定场） | 两边沿 400u 内收敛；禁箭头唯一提示 | bridge/wheat/island | 静态可算 |
| 55 | A09 | 三色配比 | 主 ≥60%；辅 25–35%；强调 ≤10%、≤3 目标物/段 | all | 静态可算（色块统计） |
| 56 | A10 | 雾色随主色 | 色差 ≤30°；饱和 ≤主色 50%；禁中性灰 | all | 静态可算 |
| 57 | A11 | 材质染色克制 | 同族 ≤2 色阶；相邻明度差 ≤30% | all | 静态可算（VMT） |
| 58 | A12 | 夜段贴图明度 | albedo ≥昼段 70%；同源 | metro/highrise/island/bridge | 静态可算 |
| 59 | A13 | 色相推移 | 相邻段色差 ≤40°；全图色环 ≤180° | all | 静态可算 |
| 60 | A14 | 时段一致 | 时段套数 =1；禁昼 light 配夜雾 | all | 静态可算 |
| 61 | A15 | 安全区低饱和 | 安全区饱和 ≤中段 80%；无强调红橙 | all | 静态可算 |
| 62 | A16 | key 主光 | 室外 1 个 light_environment；室内 ≤2 盏/房；方向一致 | all | 静态可算（VMF 实体） |
| 63 | A17 | key:fill 光源比 | 3:1–5:1；暗部可辨 | all | 静态可算（编译后读照度） |
| 64 | A18 | fill 补光 | 亮度 25–35% 主灯；距地 96–144u；不朝天 | metro/highrise/maze/bridge | 静态可算 |
| 65 | A19 | 背光面照度 | 背光面 ≥key 15%；禁纯黑贴墙 | all | 静态可算 |
| 66 | A20 | 雾档（远郊/远海） | fogstart 2000–4000；fogend 12000–20000；max ≤0.4 u | island/wheat/bridge | 静态可算（实体键） |
| 67 | A21 | 雾档（城市/桥面） | 1500–3000；8000–14000；max ≤0.5 u | highrise/bridge/metro 出口 | 静态可算（实体键） |
| 68 | A22 | 雾档（室内隧道） | 400–1200；3000–6000；max ≤0.3 u | metro/maze 室内 | 静态可算（实体键） |
| 69 | A23 | 投影灯限额 | 全图 ≤3 盏；farz ≤1500u | all | 静态可算（VMF 扫描） |
| 70 | A24 | 表面故事 | 每面 ≥1 方向痕迹；随机污渍 ≤20% | all | 静态可算 |
| 71 | A25 | 家族共存 | 单段 5–8 个；超表白名单补来源 | all | 静态可算 |
| 72 | A26 | 新旧禁忌组合 | 同框新旧差 ≤1 年代档 | all | 静态可算（登记） |
| 73 | A27 | 色彩锚点 | 标志色材质全关 3–6 次；不新增第二标志色 | all | 静态可算 |
| 74 | A28 | 磨损渐变 | 0–300u ≥60%；300–800u 30–40%；>800u ≤20% | all | 静态可算 |
| 75 | A29 | 涂层剥落 | 边缘边长差 ≥30%；起剥点接缝/朝上 ≥80% | highrise/bridge/wheat | 静态可算 |
| 76 | A30 | 潮湿反光 | 潮亮面 ≤15%；集中 200u 水线带 | island/metro/wheat/bridge | 静态可算 |
| 77 | A32 | 门尺度 | 门 80/96u；净宽 32–36u；人 72u/eye 64 | all | 静态可算 |
| 78 | A33 | 台阶/护栏 | 踢面 7–8；踏面 11–12；护栏 42–48；扶手 34–38 u | all | 静态可算 |
| 79 | A34 | 家具/层高/车宽 | 桌 30；椅 18；吧台 36；层高 96–108；车宽 75–85 u | all | 静态可算 |
| 80 | A35 | 近景细节（1–3m） | 小细节间距 12–24u；≥3 类小物 | all | 静态可算（prop 计数） |
| 81 | A36 | 中景细节（5–15m） | 簇间距 60–120u；每簇 2–5 件 | all | 静态可算（prop 计数） |
| 82 | A37 | 远景色块（30m+） | 无 <48u 碎物；仅 ≥120u 大件 | island/bridge/highrise/wheat | 静态可算 |
| 83 | A38 | 三实体方位 | angles Pitch/Yaw 逐项相同；env_sun 不照明 | all 室外 | 静态可算 |
| 84 | A39 | 太阳雾色同源 | _light 与 env_sun 方位一致；雾色差 ≤30° | all 室外 | 静态可算 |
| 85 | A40 | 天气可读 | 主通道 1500u 可辨；max ≤0.5；雨用 func_precipitation | all | 静态可算（实体键+距离） |
| 86 | A41 | 雨雾独立 | 雨层密度独立；雨天 fogstart 不下压 A21 档 | wheat/island/bridge 雨天 | 静态可算 |

## 信心指数（合并稿整体）

**7.5/10。** 高可信：Dictionary/GDC/AIIDE/VDC 官方原文、A 报告桥类与三对照图实测（坐标/样本量可查 JSON）、本机 n=15 基线（JSON 直读）。扣分：D01 中/大档、D07/D12 弱样本宽度、D26 第三人称换算、D21 TF2 跨作、D35/D40 社区速度假设、A20–A22 雾档/A17 比值/A40 1500u 为设计建议（均已入附录 B，不进 P2）。

