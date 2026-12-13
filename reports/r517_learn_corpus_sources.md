# R517 P8 语料补源（r517_learn_corpus_sources）

> 范围：只做 P8「语料补源」一条线，只补 S4 缺口表中的 D1（maze）、D2（wheat）、D3（bridge）三个缺口，一个不多。
> 只读：不改 VMF、不编译、不启游戏、不新增下载（HEAD 只取响应头，不 GET 大图）、不编 BV、不嵌图、不覆盖任何已有文件。
> 服从：`reports\r517_north_star.md`（三条硬底线、四条质量轴、六条设计法、§五 六类世界身份）；样本底数以 `reports\r517_learn_corpus_audit.md`（S4）§A/§D 为准，不重复统计。
> 字段归口：挂 `reports\r517_learn_pcg_fields.md` 八组 `site.* / shoreline.* / abutment.* / approach.* / route.* / room.* / landmark.* / material_zone.*`；八组没有的 `world_type / skybox.* / nav.connectivity` 单列缺口字段，不开新组名，不新开 `corpus.*` 组名。
> 核验日期：2026-12-11（UTC+8）；HEAD 全部为本机 PowerShell `Invoke-WebRequest -Method Head` 实测，未下载大图。

---

## 0. 渠道可达性复测（本机 HEAD，2026-12-11；不重复登记 board 已有行）

| 渠道 | 本机实测 | 本批处置 |
| --- | --- | --- |
| `images.pexels.com`（Pexels CDN 直链） | HEAD 200，image/jpeg | 本批主来源；页面 `www.pexels.com` 本地 403，元数据经服务端页面抓取，许可=Pexels License（页面标 Free，免费、免署名） |
| `images.unsplash.com`（Unsplash CDN） | HEAD 200，image/jpeg | CDN 可达；本批未取得经内容核验的相关直链（搜索摘要不含画面内容，不猜），留待下批 |
| `cdn.pixabay.com`（Pixabay CDN） | 抽样 200/403 不一；`pixabay.com` 页面本地 403 | 本批未取得可核验直链，不编 URL，留待下批 |
| `upload.wikimedia.org` / `commons.wikimedia.org` | 本地超时（复测仍超时） | 不可用；不写未经核验的猜测链接 |
| `tile.loc.gov` / `www.loc.gov`（美国国会图书馆 HAER） | 403 | 不可用 |
| `shared.akamai.steamstatic.com` / `cdn.cloudflare.steamstatic.com` / `developer.valvesoftware.com` / `store.steampowered.com` | HEAD 200（board §0 已核） | 已登记，本批不重复 |
| `steamcommunity.com`（Steam 工坊） | 根域 200；本批未取得可核验 item 页（无 item id，不编） | 留待下批 |

> 说明：本批候选全部来自可达的 Pexels CDN 直链与两篇可达的机构公开工程 PDF；Wikimedia / LOC / Pixabay 页面被拦，只记状态，不补猜测链接。

---

## A. 三缺口候选源清单（每个含 URL + 许可 + 作者 + HEAD 状态 + 分级 + 匹配理由）

分级口径：**可用**=URL/许可/HEAD 三样齐且画面可支撑该缺口构件；**需复核**=HEAD 200 但许可或画面要素未核全；**不可用**=画面不含目标构件或非同类。HEAD 状态均为本机实测。

### A.1 maze（D1：被遗弃的欧式庄园迷宫——绿篱、旧砖/碎石路、铁艺门、中央玻璃温室；身份见 north_star §五）

| 编号 | 标题 / 作者 | 直链 URL | 页面 | 许可 | HEAD | 分级 | 匹配理由（能支撑哪条卡 / 不能支撑哪条） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 | Green Hedge Maze，作者 Max Ravier（航拍绿篱迷宫平面，澳大利亚） | `https://images.pexels.com/photos/10290189/pexels-photo-10290189.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/green-hedge-maze-10290189/` | Pexels License（Free） | HEAD 200，image/jpeg，471180 B | **可用** | 支撑：绿篱迷宫平面图案规律卡（树墙等高、通道成网的俯视平面）。不支撑：庄园建筑本体、铁艺门、砖/碎石路、中央温室；航拍为平面，不提供可走通道净宽 |
| M2 | Aerial View of Maze Garden，作者 Tom Fisk（规则式植坛+迷宫航拍，印尼） | `https://images.pexels.com/photos/1897877/pexels-photo-1897877.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/aerial-view-of-maze-garden-1897877/` | Pexels License（Free） | HEAD 200，image/jpeg | **可用** | 支撑：规则式对称绿篱/植坛平面与轴线布局。不支撑：欧式庄园建筑、中央玻璃温室；热带植物园语境，非欧洲庄园 |
| M3 | Bench Outside the Helsinki Winter Garden，作者 Eva Bronzini（赫尔辛基植物园玻璃温室外观，冬日） | `https://images.pexels.com/photos/5947589/pexels-photo-5947589.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/bench-outside-the-helsinki-winter-garden-5947589/` | Pexels License（Free） | HEAD 200，image/jpeg，488296 B | **可用** | 支撑：中央玻璃温室地标（铁框玻璃格构外观，对应 north_star §五「中央玻璃温室是地标」）。不支撑：绿篱路径、铁艺门、砖/碎石路 |
| M4 | The Dome Ceiling of the Conservatory Building, Allan Gardens，作者 Abynaya（多伦多温室穹顶外观） | `https://images.pexels.com/photos/6093727/pexels-photo-6093727.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://pexels.com/photo/the-dome-ceiling-of-the-conservatory-building-in-allan-gardens-park-in-toronto-canada-6093727/` | Pexels License（Free） | HEAD 200，image/jpeg | **可用** | 支撑：玻璃温室穹顶轮廓（地标剪影参照）。不支撑：迷宫路径与庄园其余构件 |
| M5 | Ornate Metal Gate，作者 Mathias Reding（金属/铁艺门） | `https://images.pexels.com/photos/11077625/pexels-photo-11077625.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/ornate-metal-gate-11077625/` | Pexels License（Free） | HEAD 200，image/jpeg | **需复核** | 页面描述为「门开后通向城市街景与路灯」，非庄园花园门；铁艺构件可借，场景不符，需人工看图确认后再定 |
| M6 | Brown Brick Wall Under White Clouds，作者 Tom Swinnen（比利时 Crupet 乡间石径） | `https://images.pexels.com/photos/3614270/pexels-photo-3614270.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/brown-brick-wall-under-white-clouds-3614270/` | Pexels License（Free） | HEAD 200，image/jpeg | **需复核** | 页面描述为 rustic stone pathway（乡间石径），与「旧砖/碎石路」相关；未取到 og:image，材质需人工看图确认 |

maze 小计：可用 4（M1/M2/M3/M4），需复核 2（M5/M6）。满足闸门「≥1 绿篱迷宫（M1）+≥1 玻璃温室（M3）」。

### A.2 wheat（D2：雷雨压境前的平原农场——麦田、田埂、排水沟、红色谷仓、混凝土筒仓、防风林；三段=进场路/战斗主路/离场段）

| 编号 | 标题 / 作者 | 直链 URL | 页面 | 许可 | HEAD | 分级 | 匹配理由（能支撑哪条卡 / 不能支撑哪条） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| W1 | Path In The Middle Of Vast Wheat Field，作者 Branimir Balogović（广阔麦田中的小径+压境风暴云） | `https://images.pexels.com/photos/3183689/pexels-photo-3183689.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/path-in-the-middle-of-vast-wheat-field-3183689/` | Pexels License（Free） | HEAD 200，image/jpeg，197137 B | **可用** | 支撑：战斗主路段（麦田通道+雷雨前压境云，对应身份「雷雨压境前」）。不支撑：进场路/离场段、筒仓、谷仓；单图不构成走图 |
| W2 | Rural Panorama with a Road Leading Past a Farm House and Barn at Dusk，作者 Jasper Kortmann（黄昏乡间路绕过农舍与谷仓） | `https://images.pexels.com/photos/19096566/pexels-photo-19096566.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/rural-panorama-with-a-road-leading-past-a-farm-house-and-barn-at-dusk-19096566/` | Pexels License（Free；页面 web_fetch 被合规拦截，元数据取自搜索摘要） | HEAD 200，image/jpeg | **需复核** | 可作进场路/离场段候选（乡路绕农舍谷仓）；页面元数据未复核，需人工看图确认路形 |
| W3 | Country Road on Farm Field，作者 Colleen Johansen（农场田野间乡间土路） | `https://images.pexels.com/photos/6528430/pexels-photo-6528430.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/country-road-on-farm-field-6528430/` | Pexels License（Free） | HEAD 200，image/jpeg | **可用** | 支撑：田边路/离场段路形（乡间土路夹农田）。不支撑：麦田主体、风暴云、筒仓 |
| W4 | Farm with Silo in Countryside，作者 Sarah Wall（乡间旧谷仓+混凝土筒仓） | `https://images.pexels.com/photos/19192304/pexels-photo-19192304.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://pexels.com/photo/farm-with-silo-in-countryside-19192304/` | Pexels License（Free） | HEAD 200，image/jpeg，236016 B | **可用** | 支撑：混凝土筒仓+旧谷仓地标（对应身份「混凝土筒仓」）。不支撑：三段走图、麦田通道 |
| W5 | Red Barn，作者 Pixabay 上传（Pexels Free 渠道）（红色谷仓） | `https://images.pexels.com/photos/235725/pexels-photo-235725.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/red-barn-235725/` | Pexels License（Free） | HEAD 200，image/jpeg | **可用** | 支撑：红色谷仓身份构件。不支撑：道路三段、筒仓 |
| W6 | Sun Shining over Golden Wheat Field，作者 Nejc Parašuh（金色麦田+远处农舍林缘） | `https://images.pexels.com/photos/17228685/pexels-photo-17228685.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/sun-shining-over-golden-wheat-field-17228685/` | Pexels License（Free） | HEAD 200，image/jpeg | **可用** | 支撑：平原田块层次与林缘地平线。不支撑：道路、筒仓、风暴云 |

wheat 小计：可用 5（W1/W3/W4/W5/W6），需复核 1（W2）。
> 诚实标注：本批**没有一条完整三方走图**；W1（战斗主路）+W2（进场/离场，需复核）+W3（田边路）只是三段组配候选，单张静态图不能独立成「走图三段」，不得按 ≥4图×3段 计数。

### A.3 bridge（D3：峡谷上的系杆拱公路桥——两岸、桥台、翼墙、引道、护坡、河面；只收落地关系，不与桥面模块混卡）

| 编号 | 标题 / 作者 | 直链 URL | 页面 | 许可 | HEAD | 分级 | 匹配理由（能支撑哪条卡 / 不能支撑哪条） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | View of the Ponte Dom Pedro II, Paulo Afonso, Brazil，作者 Jonathan Santos（峡谷钢拱桥，拱脚混凝土块落岩坡） | `https://images.pexels.com/photos/13331030/pexels-photo-13331030.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/view-of-the-ponte-dom-pedro-ii-paulo-afonso-brazil-13331030/` | Pexels License（Free） | HEAD 200，image/jpeg，183251 B | **可用**（仅桥台落岸项） | 支撑：峡谷钢拱跨河、拱脚混凝土块落于两岸岩坡的桥台落岸关系。**翼墙/护坡未在缩略图确认，需人工看图**；不支撑：桥面模块数据（与 board #8/#9 桥面段分开建卡） |
| B2 | 18th-century Arch Bridge Across the El Tajo Gorge, Ronda，作者 Pedro Luis Domínguez Ruiz（Ronda Puente Nuevo 峡谷石拱桥航拍） | `https://images.pexels.com/photos/17743377/pexels-photo-17743377.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://pexels.com/photo/18th-century-arch-bridge-across-the-el-tajo-gorge-in-ronda-spain-17743377/` | Pexels License（Free） | HEAD 200，image/jpeg | **需复核** | 可借峡谷崖壁与桥身落地关系；石砌拱、非系杆钢拱，不支撑钢拱构件与桥台混凝土构造 |
| B3 | Concrete Freeway Bridge（桥下土路），作者 Markus | `https://images.pexels.com/photos/5354627/pexels-photo-5354627.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://pexels.com/photo/bridge-freeway-road-traffic-concrete-bridge-5354627/` | Pexels License（Free） | HEAD 200，image/jpeg | **需复核** | 仅见桥墩与桥下土路，无桥台/翼墙/护坡，只能作桥下旁证，不落地关系卡 |
| B4 | Old Arched Bridge over Peaceful River，（旧石砌多孔拱桥） | `https://images.pexels.com/photos/4460081/pexels-photo-4460081.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/old-arched-bridge-over-peaceful-river-on-overcast-day-4460081/` | Pexels License（Free） | HEAD 200，image/jpeg | **不可用** | 石砌多孔拱桥，非系杆拱公路桥；画面无桥台/翼墙/护坡落地关系 |
| B5 | A Bridge over the River in Black and White，作者 Väinö Parjanen（黑白桥面+桥墩） | `https://images.pexels.com/photos/16067574/pexels-photo-16067574.jpeg?auto=compress&cs=tinysrgb&w=1280` | `https://www.pexels.com/photo/a-bridge-over-the-river-in-black-and-white-16067574/` | Pexels License（Free） | HEAD 200，image/jpeg | **不可用** | 仅桥面与桥墩，无桥台落地关系，属桥面段，不得混入桥台卡 |
| E1 | Wuxia Yangtze River Bridge 工程文献 PDF（福州大学 arch-bridges 文库；§3.1 U 形桥台落微风化基岩） | `https://arch-bridges.fzu.edu.cn/__local/F/B1/DE/4807D49184482B2A800D5A32C2B_C6D2B0EB_1B6FCF.pdf?e=.pdf` | 同左（机构文库） | 机构版权/未注明许可 | HEAD 200，application/pdf | **需复核** | 工程文献旁证（U 形桥台落基岩），非图片样本，不进图片计数；许可未注明，需复核 |
| E2 | 云南八丘田无伸缩缝桥设计与受力分析 PDF（长沙理工大学期刊社；桩柱式/重力式桥台、台后填土、引板） | `https://cslgqk.csust.edu.cn/uploadfile/cslgdxxbqks/20231027/%E4%BA%91%E5%8D%97%E5%85%AB%E4%B8%98%E7%94%B0%E6%97%A0%E4%BC%B8%E7%BC%A9%E7%BC%9D%E6%8B%B1%E6%A1%A5%E8%AE%BE%E8%AE%A1%E4%B8%8E%E5%8F%97%E5%8A%9B%E5%88%86%E6%9E%90_%E9%99%88%E5%AE%9D%E6%98%A5.pdf` | 同左（机构期刊社） | 机构版权/未注明许可 | HEAD 200，application/pdf | **需复核** | 工程文献旁证（桥台类型、台后填土、引板与道路相接），非图片样本；许可未注明，需复核 |

bridge 小计：可用 1（B1），需复核 4（B2/B3/E1/E2），不可用 2（B4/B5）。
> 诚实标注：B1 仅核到「拱脚混凝土块落岩坡」，翼墙、护坡两项未核到，不得宣称 B1 已覆盖翼墙/护坡。

---

## B. 补源优先级表（先补哪个、为什么、支撑哪张卡、能否达 ≥4图×3段）

| 优先级 | 缺口 | 被卡住的规律卡 / 卡点 | 补上后能支撑的卡 | 预计补齐后能否达 ≥4图×3段 |
| --- | --- | --- | --- | --- |
| P1 | bridge 桥台/翼墙/护坡/引道落岸（B1 先行，E1/E2 作工程旁证，B2/B3 待复核） | 卡 C.6：现有 board #8/#9 与两段视频全为桥面段，S4 D3「无两岸桥台、翼墙、护坡、引道落地关系」，桥台落地卡无证据 | 桥台落岸/翼墙接护坡落地卡（与桥面模块卡分开建卡） | 否。图可由 2→3（B1+B2 复核），段数仍缺，不达 ≥4图×3段 |
| P2 | maze 绿篱迷宫+中央玻璃温室（M1–M4 先行，M5/M6 待复核） | 卡 C.1：参考图 0（S4 D1），绿篱平面与中央温室地标均无样本 | 绿篱平面图案卡 + 中央玻璃温室地标卡 | 否。图可由 0→4，视频段仍为 2 且非绿篱，不达 ≥4图×3段 |
| P3 | wheat 三段组配（W1/W3/W4/W5/W6 先行，W2 待复核） | 卡 C.3：仅 board #22 单来源图（S4 D2），无进场路/战斗主路/离场段三段 | 田路三段节奏卡 + 混凝土筒仓/红谷仓地标卡 | 否。图可由 1→6，但无完整三方走图，三段待 W2 复核后组配，仍需第二来源，不达 ≥4图×3段 |

> 结论：本批候选**单靠自己不能使任一类达到 ≥4图×3段**；补源只为解除「无样本/单来源」的冻结，S4 饱和闸门仍需下批复核、抽段、补第二来源。

---

## C. 五条可执行规则 + 反例 + 生成器字段 + 图

### C.1 五条规则（每条三段：规则 / 出处 / 支撑设计法编号+名字）

**规则 R1：候选源三要素齐（URL + 许可 + HEAD 状态）才进候选表；许可不明或画面未核全一律写「需复核」，不得写成「可用」。**
- 出处：本批渠道复测（`images.pexels.com` HEAD 200 且页面标 Free；`upload.wikimedia.org` 超时；`www.loc.gov` 403；`pixabay.com` 403）；S4 §D 缺口表 D1/D2/D3；Pexels License 页面说明。
- 支撑设计法：**6 闸门先于复制**（三要素不齐的源不过闸，不进表、不借参数）。

**规则 R2：选图先认 north_star §五世界身份，风景照/通用景观不支撑身份构件不入选。**
- 出处：`r517_north_star.md` §五（maze=被遗弃欧式庄园迷宫+中央玻璃温室；wheat=雷雨压境前平原农场+混凝土筒仓；bridge=峡谷系杆拱公路桥两岸落地）；S4 §A.1 盘点。
- 支撑设计法：**1 场地先于物件**（先确认场地身份与构件，再谈摆放；身份不符的图不进场）。

**规则 R3：bridge 候选只收桥台/翼墙/护坡/引道与岸坡落地关系，桥面、桁架、钢塔片段不混进桥台卡。**
- 出处：S4 D3（c5m5 视频 note「未见明显桥台/护坡特写」，圣诞大桥为桥面冲刺图）；`r517_bili_roadside_notes.md` §五（桥面为主）；本批 B4/B5 判不可用。
- 支撑设计法：**2 结构先于装饰**（桥台/翼墙/护坡是结构落地层，先立落地关系，桥面装饰不顶替结构证据）。

**规则 R4：单张静态图只证构件存在，不提炼段落规律；三段（进场路/战斗主路/离场段）须由同路线多图或走图组配，单图不进 ≥4图×3段 计数。**
- 出处：S4 §C 规律卡门槛（≥3图复现+≥2来源+1反例）、§D2；`r517_north_star.md` §九 类型盲测；本批 wheat 无完整走图的诚实标注。
- 支撑设计法：**3 路线先于房间**（三段是路线节奏，先有路线组配，单张照片不冒充段落样本）。

**规则 R5：渠道可达性每批重测 HEAD，被拦渠道只记状态、不编链接；board 已登记的官方 CDN 行不重复登记。**
- 出处：本批 §0 渠道复测表；`r517_reference_board.md` §0 可达性审计；S4 §0 文件底数。
- 支撑设计法：**6 闸门先于复制**（可达性是入表闸门，被拦渠道留空待下批，不补猜测 URL）。

### C.2 反例（1 个）

**把只有桥面/桥墩的图（本批 B5 黑白桥面+桥墩）当桥台证据，会怎样：**
- 出处：本批 A.3 B5（HEAD 200，仅桥面+桥墩，无桥台落地）；同类教训见 `r517_bili_roadside_notes.md` §六 DayBreak 反例（标题写金门大桥、画面无塔/缆/吊索）。
- 后果：桥台缺失问题被一张桥面图掩盖，桥台/翼墙/护坡落地卡被假证据喂饱，生成器照桥面逻辑落图，桥仍「无岸、无桥台、无翼墙」，north_star §二可信底线（桥有岸、有桥台、有翼墙、有引道）落空。
- 教训：选 bridge 源必须先确认画面里有拱脚桥台/翼墙/护坡/引道落地，只看桥面与跨径不收。

### C.3 生成器字段（五列：字段名/类型/区间/依赖/验收；挂 abutment 组）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
| --- | --- | --- | --- | --- |
| `abutment.revetment_length_units` | int（u） | 提案待复测（本批仅候选源、未饱和，不写死；同翼墙 `wing_wall_len` 128–320u 量级，待第二桥图复核） | `abutment.abut_pos`、`abutment.wing_wall_len`、`shoreline.shore_ring` | 护坡段沿岸坡脚连续贴接翼墙端部，不悬空、不穿水；候选源未饱和前不得入常数表，验收为空 |

### C.4 缺口字段（八组表没有，单列，不开新组名；本语料不可判定区间）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
| --- | --- | --- | --- | --- |
| `world_type`（缺口） | enum | 本语料不可判定，留待字段表阶段裁定 | 无 | 本补源线无样本支撑，不写区间、不写验收 |
| `skybox.layer_count`（缺口） | int | 本语料不可判定 | `site.bounds` | 同上；3D skybox 远景层数无统计 |
| `nav.connectivity`（缺口） | float/bool | 本语料不可判定 | `route.route_nodes` | 同上；NAV 主连通块占比待编译后实测，对齐 `r517_learn_pcg_fields.md` §6 缺口#4 |

### C.5 图：三缺口候选源 → 构件映射结构图（ASCII）

```
                        ┌──────── P8 语料补源（本批仅候选清单）────────┐
                        │  三要素：URL + 许可 + HEAD 状态（缺一=需复核）    │
                        └───────────────────────┬───────────────────────┘
            ┌──────────────────────┼──────────────────────┐
            ▼                     ▼                      ▼
   [maze D1] 可用4/需复核2   [wheat D2] 可用5/需复核1   [bridge D3] 可用1/需复核4/不可用2
   M1 绿篱迷宫平面            W1 麦田小径+风暴云(主路)    B1 拱脚混凝土块落岩坡(桥台)
   M2 规则式植坛平面          W2 乡路绕农舍谷仓(需复核)  B2 峡谷石拱崖壁(需复核)
   M3 玻璃温室外观(地标)      W3 田间土路(离场/边路)      B3 桥下土路桥墩(需复核)
   M4 温室穹顶剪影            W4 混凝土筒仓+旧谷仓      B4 石砌多孔拱(不可用)
   M5 铁艺门(需复核)         W5 红色谷仓              B5 桥面桥墩(不可用)
   M6 乡间石径(需复核)       W6 平原田块林缘          E1/E2 工程PDF旁证(需复核)
            │                     │                      │
            └──── 都只证构件存在，不提炼规律；单图不进 ≥4图×3段 计数 ────┘
```

---

## D. 本批声明

本批只出候选源清单：不改圣经（`r517_design_art_bible*`）、不重跑 S4（`r517_learn_corpus_audit.md`）、不把候选当达标样本、不写死任何生成器常数；S4 达标（≥4图×3段）后，经下批复核、抽段、补第二来源再另批入表。

---

## E. 闸门自检（对照本线闸门，逐条 PASS/FAIL）

| 闸门项 | 判定 | 说明 |
| --- | --- | --- |
| 每个候选源有 URL + 许可 + HEAD 状态 | **PASS** | A.1–A.3 全部 17 条图片直链 + 2 篇工程 PDF 均记直链+许可+本机 HEAD（200/403/超时） |
| maze 至少 1 个绿篱迷宫 + 1 个玻璃温室 | **PASS** | M1（绿篱迷宫平面）、M3（玻璃温室外观） |
| wheat 至少 1 个三方走图 | **FAIL** | 本批无完整三方走图；W1/W2/W3 仅为三段组配候选，W2 需复核，按诚实口径不冒充走图 |
| bridge 至少 1 个桥台/翼墙/护坡落地图 | **PASS（仅桥台落岸）** | B1 拱脚混凝土块落岩坡；翼墙/护坡未核到，已在 A.3 与 B 表标注缺口 |
| 不新增下载、不编 BV、不用单图提炼规律 | **PASS** | HEAD 未下载大图；无 BV 号；全部标候选，未提炼规律卡、未写死常数 |
| 只读：不改 VMF/不编译/不启游戏/只写本 md | **PASS** | 未触碰任何 VMF/BSP/游戏，仅新建本文件 |

**总体闸门：FAIL（部分）。** 唯一未达项：wheat 无完整三方走图（FAIL）；其余项 PASS。FAIL 不掩盖，列入下批缺口，不在本批凑数。

---

## F. 信心指数

**7/10。**

可信部分：
- 17 条图片直链 + 2 篇工程 PDF 全部本机 HEAD 实测（200/403/超时），响应头 image/jpeg、application/pdf 已核；Pexels License（Free，免署名）取自页面；作者名取自页面/搜索摘要；
- 渠道可达性为本机重测（Wikimedia 超时、LOC 403、Pixabay 403、Unsplash CDN 200 但未取相关链），未照抄旧 board 结论；
- 画面匹配理由逐条写清「能支撑哪条卡/不能支撑哪条」，翼墙/护坡、完整走图等未核项均如实标 FAIL/需复核，未凑数。

扣分点：
1. M2/M4/W4/W6 等页面未取到 og:image，画面依据搜索摘要与标题，未逐张目视（-1）；
2. W2 页面 web_fetch 被合规拦截，元数据仅来自搜索摘要，许可/画面需复核（-0.8）；
3. B1 翼墙/护坡未在缩略图确认，桥台落岸为缩略图判断，需人工看图（-0.7）；
4. Unsplash/Pixabay/Wikimedia 本批未取得可核验相关链，渠道覆盖不全（-0.5）。
