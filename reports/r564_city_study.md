# R564-city 第 0 步：学习笔记 + 现状量化诊断

- 日期：2026-12-17（R564 第 0 步；本轮只做「学习 + 诊断 + 设计 + 图纸」，**不改生成器代码**）
- 对象：`city_c1 / city_c2 / city_c3`（seed 2001 / 2002 / 2003；`tool/batch15.ps1` 第 29–31 行）
- 证据根：`D:\L4D2_Work\_r563_final\city_c{1,2,3}\`（R563 交付态）；`D:\L4D2_Work\_r564_recheck\`（本轮笔记与诊断脚本）
- 口径：**1u = 2.54 cm**（1 m = 39.37u）；玩家身高 **72u**；层高模数 **144u**（128 + 16 楼板）
- 配套：设计文档 `reports/r564_city_design.md`；图纸 `reports/figures/fig1..fig6`（脚本 `tool/r564_city_figures.py`）

---

## 0. 结论先行（一屏）

| 维度 | city 现状（R563 实测） | 「宏大」目标（用户指令） | 结论 |
|---|---|---|---|
| 楼高 | 外高 348 / 474 / 600u（体高 252 / 378 / 504u = 6.4 / 9.6 / 12.8m，2–4 层 × 3.2m） | 地标 2200–3600u（玩家 30–50 倍） | 最高 600u = **8.3× 玩家高**，距下限 2200u 差 3.7 倍 |
| 高度档 | 3 档：348（6 栋）/ 474（19 栋）/ 600（11 栋） | 地标 + 次高 2–3 座（60–80%）+ 裙楼 400–900u | 有 3 档但极差仅 1.72 倍，无层级 |
| 街道峡谷 | 街宽中位 2371–2555u（60–65m），高宽比中位 0.18–0.19、最大 0.43，**H/W≥2 的样本 0 条** | ≥1 段两侧 ≥1800u、街宽 ≤900u、H/W≥2 | **完全缺失** |
| 可进入楼 | **0 栋**（`func_door` 0、无楼板/隔墙/楼梯） | ≥1 栋可进入高楼（含电梯） | **完全缺失** |
| 电梯 | `func_elevator` 0、`info_elevator_floor` 0、`func_button` 0、`func_tracktrain` 0、`func_movelinear` 0 | 至少 1 部真能坐的电梯（底层↔天台） | **完全缺失**（只有 1 个 `func_door_rotating` + 2 个 `prop_door_rotating_checkpoint` 安全门） |
| 立面构件 | faceTag 3 类（trim / plinth / signage）+ 角柱 + 腰线 + 2 道竖向带；窗=贴图材质（window_glass 212、urban_glass_03 68、shopfront 10） | 三段式 + 竖肋 + 小而密窗格，构件 ≥8 类 | 约 5–6 类，无退台、无冠部 |
| 屋顶 / 俯瞰 | `roofProps` 0；无 `func_ladder` / `func_simpleladder`；无任何上屋顶路径 | 屋顶俯瞰点 360°：≥2 街区网格 + 地标 + 天际线 | **完全缺失** |

---

## 1. 本轮学习材料（5 份笔记）

| 笔记（`D:\L4D2_Work\_r564_recheck\`） | 覆盖 | 来源层级 |
|---|---|---|
| `study_official_city.md` | L4D2 官方城市关（No Mercy / Dead Air / Dead Center / The Passing / The Parish）与第三方城市关（Warcelona / Urban Flight / Dead Before Dawn / Yama）的楼体量、天台、内部、立面 | 攻略/wiki/工坊页 |
| `study_macro_overlook.md` | 尺度锚点表（u 值）、立面构件表、俯瞰构图模板表 | Valve 官方 wiki + 国标/规范/厂商资料 |
| `study_real_skyscrapers.md` | 用户点名 15 座真实高楼数据 + 街道峡谷（NY 42nd St / 芝加哥 LaSalle / 香港中环、弥敦道）+ Top of the Rock 俯瞰构图 | 官网/权威媒体/学术 |
| `study_elevator.md` | `func_elevator` vs `func_tracktrain` vs `func_movelinear` 比较、完整 blueprint、nav 规则、坑 | VDC wiki + 本仓 `reports/r435_src_full_study.md` §5 / `reports/structure-principles.md` |
| `study_tower_interior.md` | 超高层竖向功能分层硬数据、每类空间构件清单、玩法转译、官方室内可抄 8–10 条 | 国标 GB 50016 / JGJ/T 67-2019 / 政府与企业官方资料 |

> 另有本仓既往结论直接引用：`reports/r435_src_full_study.md` §5（`func_elevator.cpp` 初始化只塞 bottom/top 两层、其余楼层必须 `MoveToFloor` 注册；`nav_mesh.cpp` 只对与电梯包围盒 3D 相交的 nav area 调 `ConnectElevator`；`nav_area.cpp` 要求楼层 nav area 在井道 XY 内且 z 差 ≤30u）、`reports/structure-principles.md`（官方 c1m1_hotel 电梯只让 6 块地板动；Diescraper 的 func_elevator 是 11 块 solids 完整轿厢）、`reports/diescraper-reverse.md`。

---

## 2. 尺度锚点（u）

硬数据（Valve VDC / 国标，来源见 `study_macro_overlook.md`）：

| 对象 | 真实模数 | u | 用途 |
|---|---|---|---|
| 玩家 | 1.83m，眼高 62u | **72** | 一切「倍数」的基准 |
| 标准墙 / 走廊 | Source 128u / 走廊 128×64 | 128 | 网格与净空 |
| 门洞 | 小门 48×104、大门 56×104 | 56×104 | 进楼门/电梯门净宽（与本仓 `doorClearWidth 56` 一致） |
| 窗 | 窗 1.6m 高、窗台 0.9m、宽 1.2m | 63 / 35 / 47 | 立面窗格模数 |
| 住宅 / 办公 / 商业层高 | 2.80 / 3.30 / 4.00 m | 110 / 130 / **144**（本仓模数 128+16） | 裙楼 / 塔身 / 底商 |
| 路灯 / 行道树 | 6–12 m / 8–10 m | 236–472 / 315–394 | 街道纵深锚点 |
| 栏杆 / 女儿墙 | 1.05–1.20 m | 41–47 | 天台防护 |
| 空调外机 | 0.85×0.28×0.58 m | 335×110×228 | 近景细节 |

- 街道峡谷 H/W 口径（Wikipedia Urban canyon）：大道 <0.5、常规 ≈1、深峡谷 ≈2 → 任务书「两侧 ≥1800u、街宽 ≤900u」正好 H/W = 2.0。
- 官方关卡里能查到的「楼高」硬数据很少（`study_official_city.md` 已标缺口）；可确认的是官方手法：**竖向主轴 = 楼梯间 + 电梯**，楼梯堵死强制绕二楼（No Mercy），屋顶做终局/起点/跨楼过渡（Dead Air / No Mercy / Dead Center）。

---

## 3. 真实高楼参考案例表（用户点名 15 座）

口径：1u=2.54cm、1m=39.37u；L4D2 目标塔 2200–3600u（55.9–91.4m）。「真实楼高 u」只作剪影比例参照【硬数据】= 检索核验；【建议】= 落地推断。完整来源见 `study_real_skyscrapers.md`。

| 名称（城市） | 高度 | 体量特征 / 退台收分 | 冠部 | 立面竖向线条 | 街道关系 | 可借鉴到 L4D2 city 的一条做法【建议】 |
|---|---|---|---|---|---|---|
| 帝国大厦（纽约） | 381m ≈ 15000u（天线 443m） | Art Deco 三段退台 | 阶梯塔冠 + 62m 天线 | 壁柱竖肋贯通 | 中城连续街墙 | 3 段退台各内收 12–18%，冠部 = 塔冠 + 天线杆（占塔高 15–20%），竖肋间距 40–60u [S1] |
| 克莱斯勒大厦（纽约） | 319m ≈ 12559u（屋顶 282m） | 两段主退台 | 7 层嵌套拱券 + 56m 尖塔 | 水平条带衬竖向 | 42nd St 街角 | 冠部用 3–5 层逐级缩小的拱券叠层 + 细尖杆，强化远景剪影（可做金属/霓虹） [S2] |
| 世贸一号楼（纽约） | 541m ≈ 21299u（屋顶 417m） | 方 → 八角 → 转 45° 方 | 124m 桅杆 | 八斜面竖棱 | 下城广场抬升 | 4 角斜切平面方→八角、竖棱贯通、冠部一根细桅杆 [S3] |
| 威利斯大厦（芝加哥） | 442m ≈ 17402u（天线 527m） | 9 束管逐根切断退台 | 屋顶 + 天线组 | 黑铝框竖格 | Loop 满街区 | 2×2 / 3×3 并立柱体，上段逐根削矮成参差阶梯顶 [S4] |
| 约翰汉考克中心（芝加哥） | 344m ≈ 13543u（天线 457m） | 锥形渐收矩形管 | 屋顶 + 双天线 | 外露 X 斜撑（每面 5 组） | Michigan Ave 街墙 | 立面加人字/X 斜撑剪影，塔身向上渐收 20–25% [S5] |
| 哈利法塔（迪拜） | 828m ≈ 32598u | Y 形三翼多级螺旋退台 | 244m 尖塔 | 幕墙竖肋 | 湖畔界面 | 3 翼围核心、5–6 级错层退台、核心筒收细尖杆 [S6] |
| 上海中心（上海） | 632m ≈ 24882u | 扭转收分 | 开敞收口 | 螺旋竖肋 | 陆家嘴合围 | 截面每段转 5–8° 并渐收，呈螺旋上升轮廓 [S7] |
| 上海环球金融中心（上海） | 492m ≈ 19370u | 双侧弧线收分 | 顶部梯形开口 | 玻璃竖格 | 陆家嘴 | 塔顶挖梯形开口当识别点（实框梁，不留穿模洞） [S8] |
| 金茂大厦（上海） | 420.5m ≈ 16555u | 宝塔式 11 层退台 | 塔冠 + 尖锥 | 竖鳍竖梃 | 陆家嘴 | 7–10 层等距退台，每层挑檐口再内收成宝塔剪影 [S9] |
| 台北 101（台北） | 508m ≈ 20000u（屋顶 448m） | 8 节竹节、节间外挑 | 塔冠 + 尖顶 | 双玻竖梃 | 信义网格 | 切 8 模数段，每段顶一道挑檐环带，段身微收 [S10] |
| 中信广场（广州） | 391.1m ≈ 15398u（屋顶 321.9m） | 矩形直筒 + 对称附楼 | 顶部双切角缺口 | 蓝玻竖格 | 天河北集群 | 板式高层作背景，主楼直筒到顶切两角缺口 + 对称附楼 [S11] |
| 中国尊（北京） | 528m ≈ 20787u | 收腰曲线（底 78→腰 54→顶 59m） | 花瓣圆切 | 圆角方竖向构件 | CBD 轴线端点 | 轮廓做「底宽—腰收—顶微放」双曲收腰 [S12] |
| 平安金融中心（深圳） | 599.1m ≈ 23587u（屋顶 555m） | 锥形棱柱 8 巨柱 | 金字塔尖顶 | 不锈钢竖肋 | 福田中心区 | 四角巨柱贯通到顶，顶部收成四棱锥小冠 [S13] |
| 中银大厦（香港） | 367.4m ≈ 14465u（屋顶 315m） | 四不等高三角棱柱逐象限退台 | 双桅杆 | 三角桁架斜梁 | 中环花园道山坡 | 4 个高低三角楔体拼合，斜切面成晶体剪影 [S14] |
| 晴空塔（东京） | 634m ≈ 24961u | 三角底透空桁架上接圆筒 | 天线杆 | 格构桁架 | 押上天际线 | 补一座透空桁架塔：三段收分 + 中部圆盘观景台 [S15] |

**三图落法（主代理裁定，详见设计文档）**：city_c1 =「帝国式」退台 + 尖顶（Art Deco）；city_c2 =「棱柱收分」方→八角 + 桅杆（世贸一号）；city_c3 =「竹节退台」多段退台 + 塔冠环（台北 101 / 金茂）。

**来源 URL**
- [S1] https://www.esbnyc.com/about/facts-figures [S2] https://www.infoplease.com/encyclopedia/places/north-america/us-geography/chrysler-building [S3] https://www.skyscraper.org/supertall/building/one-world-trade-center/
- [S4] https://jernejletica.com/tallest-building-in-chicago/ [S5] https://www.architecture.org/online-resources/buildings-of-chicago/875-n-michigan-ave/ [S6] https://www.burjkhalifa.ae/zh-hans/the-tower/architecture-design/
- [S7] https://en.shanghaitower.com/news_2/1.html [S8] http://swfc-shanghai.com/up_pdf/1318565882_17134.pdf [S9] http://www.arcplus.com.cn/cn/30th/3/
- [S10] https://www.tandfonline.com/doi/pdf/10.3130/jaabe.4.307 [S11] https://www.gz.gov.cn/zt/ddgzjpwhlyxlx/ddgzyy/content/post_8742104.html [S12] https://www.kpf.com/project/citic-tower
- [S13] https://www.archdaily.com/868015/ctbuh-crowns-ping-an-finance-center-as-worlds-4th-tallest-building [S14] https://www.bochk.com/m/sc/aboutus/corpprofile/boctower.html [S15] https://zh-hans.tokyo-skytree.jp/about/outline/

---

## 4. 街道峡谷与俯瞰点（专节）

### 4.1 街道峡谷（可核数据）
- 纽约 42nd St / 曼哈顿大道：街宽分 ≤60ft（18.3m）/ 75–80ft / ≥100ft（30.5m）三档，街墙先起 base 高再退台 —— [S18] https://zr.planning.nyc.gov/article-viii/chapter-1
- 香港弥敦道：双程 2–3 车道、窄街 <15m，实测 H/W ≈ 1.82–3.39 —— [S17] https://www.td.gov.hk/filemanager/en/content_4338/final%20report%20(text).pdf 、[S20] https://www.tpb.gov.hk/en/uploads/TPB/paper/S_K2_22A_MainPaper.pdf
- 芝加哥 LaSalle St / 香港中环：精确街宽未核到硬数据，**作对称高墙峡谷的形态参照（推断）** —— 见 `study_real_skyscrapers.md`
- H/W 分级：[S16] https://en.wikipedia.org/wiki/Urban_canyon （大道 <0.5、常规 ≈1、深峡谷 ≈2）
- **L4D2 落地口径**：两侧街墙 ≥1800u（45.7m）、沿街长度 ≥2400u、街宽 ≤900u（22.9m）→ H/W = 2.0；街脚仰视 45–60° 机位。

### 4.2 俯瞰点（Top of the Rock 式三层）
- 洛克菲勒 Top of the Rock（约 260m，67/69/70 层）构图：**前景栏杆/女儿墙成框 → 中景街区网格街墙 → 远景分层天际线**；地标塔放网格尽头或轴线端点；机位略高过前景屋顶线 —— [S19] https://www.rockefellercenter.com/attractions/top-of-the-rock-observation-deck/
- 构图通则（`study_macro_overlook.md` 清单 C）：前景压暗成框、中景焦点、远景低对比推远；雾/大气透视分离层次（https://islandclass.org/tag/colour-palette/ 、https://beyondextent-c47715.webflow.io/course/lesson-visual-depth-layering ）。
- **L4D2 落地口径**：屋顶俯瞰点 360° 必须同时看到 ≥2 个街区网格 + 地标塔 + 天际线轮廓；前景必须有女儿墙/设备框。

---

## 5. 真实超高层内部细节参考（用户追问「不只是图片」）

### 5.1 竖向功能分层（硬数据，来源 `study_tower_interior.md`）

| 段 | 空间 | 关键尺寸/要求（硬数据） | 来源 |
|---|---|---|---|
| 首层 | **大堂**（挑高 2–3 层） | 超甲级大堂独立、净高 ≥9m；甲级常用 2–3 层挑空或 >8m；电梯厅首层两层挑高；门厅可附设传达/会客/问讯/展示/警卫/储物 | 广州 DB4401/T 30—2019；JGJ/T 67-2019 §4.1.8 |
| | 电梯厅 | 单面布置深度 ≥2.4m（或 1.5D） | 地产写字楼建造指引 |
| 标准层 | **核心筒** | 筒层比：200–300m 塔 21–26%；300–400m 21–28%；400–600m 26–32% | 超高层公共建筑电气竖井研究 |
| | 核心筒内容 | 客梯 + 消防电梯前室（≥6.0m²、短边 ≥2.4m）+ 剪刀/防烟楼梯 + 卫生间 + 管井（强电/弱电/给排水/风） | GB 50016 §7.3 |
| | 外围办公 | 吊顶下净高：有空调单间 ≥2.50m、开放式 ≥2.70m；走道 ≥2.20m；商业办公层高 3.6m 居多（板到板 3.6–4.0m）；屏风隔断分档 <90 / 100–130 / ≥150cm；主走道 ≥1200mm | JGJ/T 67-2019 §4.1.11；江口县政府科普；朗诗家具/Neat Furniture |
| | 家具配置 | 格子间/会议室/老板间/茶水间/打印区/服务器机房/文件柜 | 调研归纳【推断】 |
| 避难/设备层 | **每 15–20 层一道** | >100m 公建应设；首个及层间距 ≤50m；按 5.0 人/m²；楼梯在层内分隔/错位/断开；可兼设备层；配消防电梯出口、消火栓、广播、标识、机械防烟、甲级防火门 | GB 50016 §5.5.23 |
| | 设备 | 空调机组 AHU、送排风机、风管/水管/母线、生活/消防水箱、配电柜/桥架、阀门法兰 | 调研归纳【推断】 |
| 空中大堂 | 高/低区换乘 | 超高层设 1–4 个；高速梯直飞 sky lobby 换乘区段梯；实例：John Hancock 44F、世贸 44/78F、哈利法塔 43/76/123F、上海中心 22–23/37–38/52–53/68–69/101F | Wikipedia Sky lobby 镜像；哈利法塔官网 |
| 顶层/天台 | **天台** | 上人屋面女儿墙 ≥1.20m；避雷带/针设屋脊、机房顶、女儿墙顶，高 150–250mm；电梯机房、冷却塔/外机、水箱、天线/广告牌、楼梯顶间【推断】 | 内江市府政策解读；台州精品工程细部手册 |
| 竖向交通 | 电梯/楼梯 | 4 层及以上或 >12m 应设电梯；高层客梯额定速度 ≥1.5m/s（广州 CTF 实例 2.5–21 m/s）；消防电梯载重 ≥800kg、首层到顶 ≤60s、每层停靠；可合并为 2 客梯 + 1 消防电梯 + 双楼梯 | JGJ/T 67-2019 §4.1.5；GB 50016 §7.3；深圳/江苏电梯文件 |

### 5.2 每类空间可摆放构件清单（L4D2 可实现）

| 空间 | 常态构件 | 破坏 / 叙事态 |
|---|---|---|
| 首层大堂 | 前台接待台、闸机/门禁、金属双开电梯门（轿厢门 + 层门）、楼层导视牌、盆栽/绿植、长椅/沙发、地砖拼花、立柱、格栅吊顶、消防控制室小间（玻璃隔断 + 设备屏）、呼梯面板、公告栏 | 翻倒长椅、散落宣传单、闸机歪斜、碎地砖、破窗洞透光、应急灯常亮、吊顶局部塌陷 |
| 标准办公层·筒内 | 客梯厅 + 呼梯按钮、消防电梯前室（防火门）、剪刀/防烟楼梯间、卫生间（洗手台/镜/隔间）、强弱电/给排水/风井、消火栓箱、正压送风口 | 被堵楼梯（杂物/卷帘门）、歪斜防火门、应急出口标志 |
| 标准办公层·外围 | 1.2–1.5m 隔断格子间（工位 + 显示器 + 文件架）、会议桌 + 椅 + 白板、老板间（玻璃隔断）、茶水间（冰箱/饮水机/微波炉/水槽）、服务器机柜、文件柜、打印机/复印机、绿植、垃圾桶、走廊指示牌、吊顶灯盘 + 烟感 + 喷淋 + 出风口 | 倾倒隔断、散落纸张/文件夹、碎窗洞透光、翻倒桌椅/显示器、倒地文件柜、吊顶脱落露管道 |
| 避难/设备层 | 空调机组 AHU、送排风机、风管/水管/母线、生活/消防水箱、配电柜/桥架、阀门法兰、检修通道爬梯、消火栓箱、避难区长椅 + 标识、甲级防火门 | 管道滴漏、配电柜火花、风机停转、管线歪斜、围挡杂物、应急照明 |
| 空中大堂（可选） | 挑高两层电梯厅、换乘候梯区、休息座椅、高低区分组指示、连廊玻璃栏板 | 空置翻倒座椅、指示牌歪斜 |
| 天台 | 女儿墙、电梯机房小房、楼梯顶间、冷却塔/空调外机组、水箱、避雷针/天线杆、广告牌骨架、通风百叶、设备基础墩、排水沟 | 女儿墙缺口、歪斜天线、广告牌脱角、外机倒伏、跨楼跳板/梯子、停机坪标记 |

### 5.3 玩法转译（Source 引擎限制下不做 1:1 五十层）

- **可玩剖面 4–6 层**：1F 大堂（挑高 2 层）→ 2F / 3F 标准办公层 → 4F 设备/避难层 → 天台观景层；电梯（**必须真能坐**）与剪刀楼梯串联；楼梯被堵时强制改走电梯或绕侧室。
- 每层给：主路径（电梯厅 → 办公区 → 楼梯/次梯）、刷点（楼梯口、隔间深处、窗边、设备间）、掩体（隔断、文件柜、机柜、桌椅）、视线（矮隔断挡低身，高柜封侧视）、**回字环路**（环廊 + 隔间区回环，避免单胡同）、三层灯光（窗外自然光 + 应急灯/出口标志 + 吊顶灯盘）。
- **对照官方室内可抄**（No Mercy 办公楼/医院、Dead Center 商场、Dead Air 办公室→屋顶）：① 竖向主轴 = 楼梯 + 电梯，楼梯堵死逼绕行；② 隔间挡板压视线兼掩体，办公层做迷宫回环；③ 双层动线 + 夹层交叉火力；④ 屋顶终局高台布防；⑤ 残破层松散隔墙可打穿、无护栏边缘可跌；⑥ 倾倒盆栽/海报/招牌当方向线索；⑦ 电梯厅是三方向来怪的防守补给点；⑧ 留不可进入暗角/封闭卷帘门制造纵深。
  - 来源：https://l4dmapdb.com/addon:no-mercy 、https://left4dead.fanarchive.co/wiki/Dead_Air 、https://primagames.com/eguides/left-4-dead-2-eguide/walkthrough/dead-center/mall-kappels-and-middle-mezzanine 、https://www.neoseeker.com/left4dead/faqs/225031-e.html
  
### 5.4 数据缺口（如实登记）
样本塔楼板到板精确高度、设备层净高跨度、冷却塔/水箱外形尺寸与屋面排布比例、Source 原生可复用 prop 清单（需实机对照素材库）均未核实；1.3–1.5m 隔断为行业分档折中。

---

## 6. 可乘坐电梯技术调研（现状 = 0 部）

### 6.1 现状事实（city_c1，`vmflib.parse_vmf` 统计）

`func_elevator` 0 / `info_elevator_floor` 0 / `func_button` 0 / `func_tracktrain` 0 / `func_movelinear` 0 / `func_simpleladder` 0 / `func_ladder` 0 / `func_door` 0。
→ **city 三图没有任何电梯、按钮、楼层标记、梯子**；可进入楼 0 栋（见 §7.4），**连"电梯井"都没有**。

### 6.2 三条路线对比（`study_elevator.md`）

| 路线 | 能否被 nav 识别 | 玩家/丧尸/队友随梯 | 结论 |
|---|---|---|---|
| **`func_elevator` + `info_elevator_floor` + `func_button` + 双扇 `func_door`** | **是**（唯一：`nav_mesh` 对与电梯包围盒相交的 area 调 `ConnectElevator`，按 `info_elevator_floor` 建跨层连接） | 能 | **采用** |
| `func_tracktrain` + `path_track` | 否（不进电梯识别） | 玩家可被 platform 带，但 BOT/丧尸不会跟 | 不采用 |
| `func_movelinear` / `func_door` 竖井式 | 否 | BOT/丧尸不随 | 不采用 |

### 6.3 推荐 blueprint（数字见 `study_elevator.md`）
- **轿厢**：外 footprint 128×128、平台板厚 16，内净 ≥96×96、内净高 ≥80u；**完整轿厢**（地板 + 挡板 + 顶板，抄 Diescraper 11 块 solids），门洞 64 宽 × 100 高（≥56 门禁）。
- **井道**：静态墙在轿厢面外 11u、厚 8u，从底到顶封死；16u 门槛板封缝；顶层出口加 64u 女儿墙；行程包络内清障。
- **电梯实体**：`top` / `bottom` 坐标（仅 Z 不同）、`speed 600`、`blockdamage` 调小；输入 `MoveToFloor`（参数 = 层实体名），输出 `OnReachedTop/OnReachedBottom/OnReachedFloor`。
- **楼层注册**：每层 `info_elevator_floor` 的 `targetname` 必须与按钮 `MoveToFloor` 参数逐字一致；**只放 info 实体不接输出 = 该层不存在**（`func_elevator.cpp:112–191`）。
- **门**：轿厢门双扇 `func_door` parent 轿厢；厅门每层双扇固定、独立命名；取消 Touch Opens，`wait -1`，由到层输出 Open/Close。
- **按钮**：内呼 `func_button` parent 轿厢（Don't move + Use Activates）；厅外呼梯固定墙面。
- **到层提示**：`stopsound` + 每层 `ambient_generic`（`plats/elevbell1.wav`）由 `OnReachedFloor` 触发；可选层灯/env_shake。
- **nav 两条必要条件**：① 楼层被注册（按钮 + 输出）；② 该层 nav area 在井道 XY 内且 z 差 ≤30u（`nav_area.cpp:609–689`）。另：梯子只认 `func_simpleladder`（`func_ladder` 不生成 nav 梯）。
- **已知坑**：轿厢只放地板 → 被中间楼板边缘刮出（R457 三次复现）；站门边掉井道 → 门槛板封缝 + 井壁内收；门夹人 → 先 Close 再走梯、dmg 调小；末段跳变 → 降速。

---

## 7. 现状量化诊断（city_c1 / c2 / c3）

### 7.1 方法（可复现）
- 楼高：`*.gen.stats.json` 的 `faceTags`（每栋 `trim` / `plinth` / `signage` 各 1 个 box，box 口径 `[x0,y0,z0,x1,y1,z1]`）→ 外高 = `trim.z1 − plinth.z0`；体高 = 外高 − 96（女儿墙 56 + 勒脚 40）。
- 街道峡谷：沿 `gen/<name>.json` 的 `route`（3 段折线）每 100u 取点，向两侧法向打射线到最近楼 bbox（max 2200u），街宽 = 左 + 右；高宽比 = 两侧较矮楼高 / 街宽。
- 可进入楼：`func_door`（spawnflags 1280，进楼门）origins 落入某栋 bbox → 计为可进入。
- 实体/材质：`vmflib.parse_vmf` 读 VMF。
- 脚本：`D:\L4D2_Work\_r564_recheck\vmflib.py`、`city_diag.py`、`city_heights.py`；结果 `city_diag.json`。

### 7.2 楼高（外高 = trim.z1 − plinth.z0）

| 图 | 楼数 | 最低 | p25 | 中位 | p75 | 最高 | 档位分布（u：栋数） | 换算 |
|---|---|---|---|---|---|---|---|---|
| city_c1 | 36 | 348u | 474 | 474 | 600 | **600u** | 348:6 / 474:19 / 600:11 | 8.8 / 12.0 / 15.2 m |
| city_c2 | 36 | 348u | 474 | 474 | 600 | **600u** | 348:3 / 474:23 / 600:10 | 同 |
| city_c3 | 35 | 474u | 474 | 474 | 600 | **600u** | 474:26 / 600:9 | 12.0 / 15.2 m |

- 体高（扣 96u 压顶与勒脚）= 252 / 378 / 504u = **6.4 / 9.6 / 12.8 m** → 恰好 = 2 / 3 / 4 层 × 3.2m（`coord2map.mjs:7958–7959` `_lv = max(2, defaultLevels ±1)`，city 未传 `--default-levels`，默认 3 → 2/3/4）。
- 基准：玩家 72u → 最高楼 = **8.3× 玩家高**；「宏大」下限 2200u = 30.6×。
- 占地：中位 23.6×23.0m（c1）/ 22.3×23.7m（c2）/ 25.0×24.9m（c3）；最大占地 764 / 884 / 859 m²；总占地 18997 / 19723 / 20888 m²。
- 图幅：bounds ±4948.4u（9896.8u = 251.4m 见方）；路线三段 4213u + 4658u + 4280u = **13151u（334m）**；三图 route 完全相同（`gen/*.json` `route` 四点一致）。
- 楼体构造：**空心单层壳**（`coord2map.mjs:7970–8010`）——一块地板 + 一块天花 + 四面墙各留一个 128×176 门洞（无门扇）→ 室内净高 = 整栋楼高（6.4–12.8m），**无楼板分层、无隔墙、无楼梯**。

### 7.3 街道峡谷

| 图 | 样本数 | 街宽 min / med / max (u) | H/W 中位 | H/W 最大 | H/W ≥ 2 的样本 |
|---|---|---|---|---|---|
| city_c1 | 72 | 1106.8 / 2370.8 / 3990.1 | 0.185 | 0.43 | **0** |
| city_c2 | 71 | 1372.3 / 2433.3 / 4192.9 | 0.18 | 0.35 | **0** |
| city_c3 | 64 | 1302.4 / 2554.7 / 3451.3 | 0.19 | 0.36 | **0** |

→ 现状街宽中位 **60–65m**，远大于 900u（22.9m）的峡谷口径；H/W 最大 0.43 < 2.0，**没有一段峡谷**。

### 7.4 可进入楼与内部

| 项 | city_c1 | city_c2 | city_c3 |
|---|---|---|---|
| 进楼门 `func_door`(spawnflags 1280) | **0** | **0** | **0** |
| 有门可进入楼 | **0 / 36** | **0 / 36** | **0 / 35** |
| 楼内灯 `light`（bbox 内） | 37（36 栋各 1 盏，b10 多 1 盏） | — | — |
| 楼内 `prop_static` / `weapon_item_spawn` / `info_zombie_spawn` | 19 / 3 / 4 | — | — |
| 室内楼板 / 隔墙 / 楼梯实体 | 0 | 0 | 0 |
| `func_elevator` / `info_elevator_floor` / `func_button` | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| `func_ladder` / `func_simpleladder` | 0 / 0 | 0 / 0 | 0 / 0 |
| `func_door_rotating` / `prop_door_rotating_checkpoint` | 1 / 2 | 1 / 2 | 1 / 2 |

→ **没有任何一栋楼是可进入的**（三道「进楼门」实体只是安全门 checkpoint）；个别楼 bbox 内有零星道具/刷点，但无门、无楼板。**可进入楼 = 0，电梯 = 0**。

### 7.5 立面构件（faceTag 与材质）

- `faceTags`：trim 36 / plinth 36 / signage 36（c3：36 / 35 / 35）→ **每栋各 1 个**（女儿墙 + 勒脚 + 首层招牌板）。
- 每栋另有：4 个角部壁柱（30×30）、楼层腰线（每 8 层一道 12u 高）、2 道竖向壁柱带（110 宽、cinderwall 材质）。
- 玻璃/窗：world 材质里 `coord2map/window_glass` 212、`glass/urban_glass_03` 68、`coord2map/shopfront` 10（c1）。
- 屋顶：`roofSlopes` 36（48–55° 双坡屋顶），`coord2map/roof` 72、`wood/shingles003a` 28、`metal/metal_roof01` 18；**`roofProps` = 0（无屋顶设备）**。
- world 材质 22 种（c1）；world solids 1836；实体 1396（`prop_static` 821、`light` 158、`infodecal` 81、`func_detail` 76 个共 5595 solids、`prop_physics` 71、`light_spot` 43 …）。
- 立面构件类别（现状）≈ **5–6 类**：女儿墙 / 勒脚 / 店招 / 角柱 / 腰线 / 竖向带；**无退台、无冠部、无檐口线脚、无几何窗洞、无雨棚（city 无 `buildingDetail` 结果）**。

### 7.6 屋顶与俯瞰

- 屋顶 = **双坡坡顶**（48–55°，防 nav 孤岛，见 `coord2map.mjs:8089`），不是可站天台；`roofProps` 0（没有电梯机房/水箱/冷却塔/天线）。
- 无 `func_ladder` / `func_simpleladder`，无任何楼层或楼梯 → **上不到屋顶**；`info_zombie_spawn` 30 个都在地面。
- 因此 **无屋顶俯瞰点、无 360° 视线设计**；36 机位计划（`plan_v6_b1.json`）没有俯瞰机位。

### 7.7 差距清单（对应「宏大 6 条」+ 电梯 + 内部）

| # | 差距 | 现状数值 | 目标 | 归属判据 |
|---|---|---|---|---|
| G1 | 楼高尺度差 | 最高 600u（8.3× 玩家高） | 地标 2200–3600u（30–50×），三图 3000 / 2800 / 3300u | H1 |
| G2 | 次高塔与高度档 | 只有 348/474/600 三档，极差 1.72× | 次高塔 2–3 座 60–80% 地标；≥3 档同框 | H2 |
| G3 | 退台 / 收分 / 冠部 | 无退台、无冠部（只有 56u 女儿墙） | 地标 2–3 退台 + 冠部（尖顶/天线/设备层/霓虹） | H2 |
| G4 | 三段式 + 竖肋 + 密窗格 | 无三段式，窗为贴图，构件 5–6 类 | 底商 0–220u / 中段窗格（96 开间）/ 冠部；构件 ≥8 类 | H3 |
| G5 | 街道峡谷 | 街宽 2371–2555u，H/W 0.18–0.19，无 H/W≥2 | ≥1 段两侧 ≥1800u、街宽 ≤900u、H/W≥2；楼脚 45–60° 仰视 | H4 |
| G6 | 遮挡—显露与纵深 | 无巨构可显、无 backdrop、无窗灯 | 转角/门洞后释放地标；远景天际线；雾/黄昏/夜景窗灯 | H5 |
| G7 | 俯瞰点 | 上不去屋顶，无俯瞰机位 | 屋顶 360°：≥2 街区网格 + 地标塔 + 天际线 | H6 |
| G8 | **电梯** | `func_elevator` 0 等全 0 | 1 部真能坐的 `func_elevator`：大堂↔办公层↔天台 | E1–E6 |
| G9 | 可进入楼 | 0 栋（无门无楼板） | ≥1 栋可进入高楼：大堂 + 2 办公层 + 设备层 + 天台 | E0 / I1 |
| G10 | 内部细节 | 空心单层壳 | 竖向功能分层、家具/构件清单、破损叙事 | I1–I4 |
| G11 | 屋顶构件 | roofProps 0，坡顶 | 女儿墙 + 电梯机房 + 水箱 + 冷却塔 + 天线 + 楼梯顶间 | H6 / I3 |
| G12 | 街区网格 / 天际线 | 36 栋散落（占地 1.9–2.1 万 m²），无网格 | 街区网格 + 天际线轮廓（backdrop） + ≥2 网格可见 | H5 / H6 |

---

## 8. 本轮未做 / 下一步

- **本轮未改生成器代码**（按指令：先学后做，图纸先于代码）。
- 第 1 步设计 → `reports/r564_city_design.md`（宏大 6 条量化指标 + 电梯专项判据 + 内部细节落地 + 三图差异 + 图纸）。
- 第 2 步（下一轮）：按设计改 `tool/coord2map.mjs`（city 合成楼路径 + 新增电梯/可进入楼），重跑 city_c1/c2/c3 全链（gate_full 保持 100、nav 连通不回退、专项判据全 PASS），实拍取电梯序列证据。