# r517 设计D：5 个开源仓库代码级常量挖掘（桥类生成器取用）

研究日期：2026-12-11。
研究方式：本机 Windows，6 个仓库浅克隆/解压到 `D:\L4D2_Work\refs\`（未纳入任何 git 仓库、未编译、未启游戏、未改 tool\ 脚本、未删文件）。所有数值均从源码常量/默认值读出，给出文件:行；README 描述不充当数值。网络：git 直连走不通全局代理（127.0.0.1:7897 未开），4 个仓库用清空代理的 git clone 成功，2 个（spline-based-procedural-dirt-road-system、python-bridge-tools）git 三次重试失败，改用 codeload.github.com tar.gz 解压成功，无仓库整体失败。

单位说明：bridge-builder 内部全用 mm；Building-Dataset-Generator、土路系统用 m；MapGenerator 是世界相对单位、无物理米制；FHWA 示例用 ft/in。

---

## A. rohingosling/bridge-builder（C++，2000 DOS 线框系杆拱桥，单位 mm）

| 编号 | 参数名 | 数值/区间(含单位) | 来源[repo/文件:行] | 桥类生成器可执行用法 |
|---|---|---|---|---|
| A1 | 默认跨长 Length(l) | 840 mm | [bridge-builder/src/INIT.CPP:99] | 作为新桥缺省跨长 |
| A2 | 默认拱高 Height(h) | 150 mm | [bridge-builder/src/INIT.CPP:98] | 作为缺省矢高 |
| A3 | 默认桥宽 Width(w) | 110 mm | [bridge-builder/src/INIT.CPP:100] | 两侧纵梁 z=±w/2 的取值基准 |
| A4 | 默认节间搭接 JointOverlap(j) | 5 mm | [bridge-builder/src/INIT.CPP:101] | 竖杆端点上下各外伸 j 的接头余量 |
| A5 | 默认分段数 NumSegments(s) | 6（偶数） | [bridge-builder/src/INIT.CPP:103] | 拱弦/竖杆采样数缺省 |
| A6 | 默认横向支撑分段 NumCrossSuportedSegments(cs) | 6 | [bridge-builder/src/INIT.CPP:104] | 横梁布置密度缺省 |
| A7 | 默认 Configuration | 2（0=Hanging，1=Support，2=Zig-zag） | [bridge-builder/src/INIT.CPP:105] | 斜撑布置缺省取 Zig-zag |
| A8 | s 合法范围与步进 | 2..20，步长 2（仅偶数） | [bridge-builder/src/BTYPES.H:56-57]（MaxSegments=20/MinSegments=2）；[bridge-builder/src/APP.CPP:1367]（+=2）、[APP.CPP:1529]（-=2，钳回 MinSegments） | 生成器 s 只接受偶数并夹到 2..20 |
| A9 | l/h/w 上下限 | 上限 9999 mm（MaxDimension），下限 0 | [bridge-builder/src/BTYPES.H:55]；上限钳制 [APP.CPP:1333/1345/1357]，下限归零 [APP.CPP:1497/1509/1521] | 入参先夹到 0..9999 |
| A10 | 拱线方程 | a=-h/(l/2)²，y=a·x²+h（中心 x=0 取 h，端点 x=±l/2 取 0） | [bridge-builder/src/GEOMETRY.CPP:213-215] | 每个采样点先算拱高 y 再布杆 |
| A11 | 竖杆/拱弦采样间距 xd | xd=l/s | [bridge-builder/src/GEOMETRY.CPP:173] | 半跨采样点 x=S·xd，S=1..s/2 |
| A12 | 横梁间距 cxd | cxd=l/cs | [bridge-builder/src/GEOMETRY.CPP:174] | 横梁落在 x=S·cxd 处 |
| A13 | Hanging 斜撑（Config=0） | 地面点 (x1=(S-1)·xd, 0) → 拱点 (x0=S·xd, y0) | [bridge-builder/src/GEOMETRY.CPP:382] 分支；连线 [GEOMETRY.CPP:403-406] | 从较近地面点拉到较远拱点 |
| A14 | Support 斜撑（Config=1） | 地面点 (x0=S·xd, 0) → 拱点 (x1=(S-1)·xd, y1) | [bridge-builder/src/GEOMETRY.CPP:415] 分支；连线 [GEOMETRY.CPP:436-439] | 从较远地面点拉到较近拱点 |
| A15 | Zig-zag 斜撑（Config=2） | 逐段在 A13/A14 两式间交替，标志 zz 每段翻转 | [bridge-builder/src/GEOMETRY.CPP:446] 分支；[GEOMETRY.CPP:468-481] 两种连线；翻转 [GEOMETRY.CPP:486] | 相邻段交叉换向 |
| A16 | 双拱拼接节距/节长 | DuelSupportD=42 mm，DuelSupportL=10 mm | [bridge-builder/src/BTYPES.H:33-34]；用量 [GEOMETRY.CPP:567]（每 42 mm 加一段 10 mm 接头料） | 双拼拱弦材料折算用，几何可不画 |
| A17 | 内部坐标缩放 | CoordScale=10000，渲染前全部顶点除以 10000 | [bridge-builder/src/BTYPES.H:40]；归一化 [GEOMETRY.CPP:97-103] | 整型精度中间量，出图前还原 |
| A18 | 最大梁数 | MaxBeams=1000 | [bridge-builder/src/BTYPES.H:30] | 梁数组上界，超限需自己分页 |

说明：该仓库是纯线框模型，只存杆件中心线两端点，**没有梁/杆件截面宽×高的常量**（全 src grep 无 section/thickness/balsa 字样），故不列出截面行。

---

## B. CDInstitute/Building-Dataset-Generator（Blender+Python，单位 m）

| 编号 | 参数名 | 数值/区间(含单位) | 来源[repo/文件:行] | 桥类生成器可执行用法 |
|---|---|---|---|---|
| B1 | 最小体量高 MIN_HEIGHT | 3.0 m | [Building-Dataset-Generator/dataset_config.py:1] | 任何体量高不得低于 3 m |
| B2 | 最小平面宽 MIN_WIDTH | 6.0 m | [dataset_config.py:2] | 体量宽下限 |
| B3 | 最小平面长 MIN_LENGTH | 6.0 m | [dataset_config.py:3] | 体量长下限 |
| B4 | 高度上限 MAX_HEIGHT | 30.0 m | [dataset_config.py:5] | 普通体量高封顶 30 m |
| B5 | 宽度上限 MAX_WIDTH | 30.0 m | [dataset_config.py:6] | 体量宽封顶 |
| B6 | 长度上限 MAX_LENGTH | 30.0 m | [dataset_config.py:7] | 体量长封顶 |
| B7 | 单建筑体量数 | MAX_VOLUMES=4，随机取 1..4 | [dataset_config.py:9]；随机 [volume.py:79] `np.random.randint(1, MAX_VOLUMES+1)` | 大体量超限就拆成 1..4 个体量拼接 |
| B8 | 层高 floor | 2.7 + rand(0,1)·0.1 → 2.7..3.6 m | [Building-Dataset-Generator/volume.py:106] | 楼层/立面竖向分格间距 |
| B9 | 随机体量尺度 | 长/宽/高各 randint(MIN, MAX) | [volume.py:49-51] | 无给定尺度时的采样式 |
| B10 | 体量高钳制式 | h=max(min(h, min(w·3, 30)), 3) | [generator.py:235]；同式 [generator.py:162-164]、[249-250]、[273-274] | 高不超过宽的 3 倍且夹回 3..30 |
| B11 | Patio 体量宽/长 | 宽 [3,12] m；长=宽·(1.5..2.5) | [generator.py:200-201]（宽[3,12]/长[6,20]）；长式 [generator.py:234] `v.width*(rand()+1.5)` | 庭院型体量比例 |
| B12 | 各类型体量数 | Patio=4、Equalpatio=4、L=2、C=3、Single=1、Skyscraper=1、Closedpatio=2 | [generator.py:31-37] BuildingFactory.mapping | 按类型直接给定体量数，不走 B7 随机 |
| B13 | Skyscraper 特例 | 高 randint(50,100) m；长、宽 ≥30 m（覆盖 B4/B5/B6 上限） | [generator.py:322-324] | 高层体块单独分支 |
| B14 | 随机种子 | 无固定种子，全程 np.random，仓内无 seed 调用 | [全仓 grep 0 命中] | 复现需自加 seed |

超限切分体量的位置：`CollectionFactory._produce()`（[volume.py:70-84]）按 B7 取 1..4 个体量；具体类型由 `BuildingFactory.mapping` 固定个数（B12）；ClosedPatio 在生成后再补一个体量（[generator.py:277-279]）。

---

## C. mxgmn/WaveFunctionCollapse（补充参考，C#；非必填表项）

| 编号 | 参数名 | 数值/区间(含单位) | 来源[repo/文件:行] | 桥类生成器可执行用法 |
|---|---|---|---|---|
| C0-1 | 重叠窗 N | 默认 3（samples.xml 未给时） | [WaveFunctionCollapse/Program.cs:34] `xelem.Get("N", 3)` | 邻接模式窗大小 |
| C0-2 | 输出边长默认 | overlap 48 / tiled 24 | [Program.cs:25] `xelem.Get("size", isOverlapping?48:24)` | 画布缺省 |
| C0-3 | 熵平手噪声 | 1E-6·random，避免同熵死锁 | [Model.cs:124] | 最小熵并列时的抖动 |
| C0-4 | 种子/重试 | 缺省 seed 随机 0..9999；失败重试 ≤10 次；screenshots=2 | [Program.cs:49,52,55] | 复现与整次重来机制 |

---

## C. ProbableTrain/MapGenerator（TypeScript，世界相对单位，无物理米制）

| 编号 | 参数名 | 数值/区间(含单位) | 来源[repo/文件:行] | 桥类生成器可执行用法 |
|---|---|---|---|---|
| C1 | 次路(Minor)流线参数 | dsep=20、dtest=15、dstep=1、dlookahead=40、dcirclejoin=5、joinangle=0.1 rad、pathIterations=1000、seedTries=300、simplifyTolerance=0.5、collideEarly=0 | [MapGenerator/src/ts/ui/main_gui.ts:47-58] | 密级支路的分离/步长/探试参数 |
| C2 | 主路(Major)流线参数 | dsep=100、dtest=30、dlookahead=200（其余继承 C1） | [main_gui.ts:85-89] | 较疏一级路网间距 |
| C3 | 干路(Main)流线参数 | dsep=400、dtest=200、dlookahead=500（其余继承 C1） | [main_gui.ts:91-95] | 最疏骨架路网间距 |
| C4 | 水(岸/河)参数 | riverBankSize=10、riverSize=30、noiseSize=30、noiseAngle=20、pathIterations=10000、simplifyTolerance=10 | [main_gui.ts:79-83] | 岸线/河道生成密度 |
| C5 | 地块(lot)参数 | maxLength=20（包围多边形边数上限）、minArea=50、shrinkSpacing=4、chanceNoDivide=0.05 | [MapGenerator/src/ts/ui/buildings.ts:90-95] | 街区内缩 4、5% 概率不再细分、地块最小面积 50 |
| C6 | 建筑高 | Math.random()·20+20 → 20..40 | [buildings.ts:28] | 假 3D 楼块高区间 |
| C7 | 地块递归细分终止 | 面积<0.5·minArea 丢弃；area/perimeter²<0.04 停；area<2·minArea 停；分割点偏差 0.4..0.6 | [MapGenerator/src/ts/impl/polygon_util.ts:82,104,108,113] | 沿最长边对半递归到满足面积/形状比 |
| C8 | 道路描边宽（屏幕 px，非物理车道宽） | minor=2、major=4、main=5 | [MapGenerator/src/ts/ui/style.ts:83-85] | 仅渲染线宽，不要当物理路宽用 |
| C9 | 公园数量 | numBigParks=2、numSmallParks=0 | [main_gui.ts:26-27] | 大公园缺省个数 |
| C10 | 随机种子 | 无固定种子，全程 Math.random()；canvas_wrapper 的 seed 选项声明未接入 | [MapGenerator/src/ts/ui/canvas_wrapper.ts:9]（声明）；全仓无 PRNG | 复现需自接随机源 |

阶段链条（[docs/algorithmoverview.md:47-55]）：流线(路)→Graph 求交→右手法则找多边形(街区)→shrink 内缩→沿最长边递归细分(地块)→楼块。该仓没有独立“district”阶段，街区=图中多边形，地块=细分结果；也没有物理道路宽度常量，路网密度由 dsep 控制。

---

## D. tmgerard/python-bridge-tools（代码仅含计算工具，净空/桥墩数来自 README 指向的 FHWA 手册）

| 编号 | 参数名 | 数值/区间(含单位) | 来源[repo/文件:行] | 桥类生成器可执行用法 |
|---|---|---|---|---|
| D1 | 标准路拱横坡 normal_crown_slope | -0.02（即 ±2% 双向路拱） | [python-bridge-tools/RoadwayGeometry/Horizontal/superelevation_transition.py:11]（构造默认参数） | 桥面无超高段按 ±2% 起坡 |
| D2 | 每墩支座线数上限 | __MAX_BEARING_LINES=2 | [python-bridge-tools/Bridge/bent_line.py:5]（校验 [bent_line.py:8-9]） | 单墩最多排 2 条支座线 |
| D3 | 下承桁架到上平联最小垂直净空 | 17.5 ft（AASHTO BDS §2.3.3.2，23 CFR 625.4(d)(1)(v)） | [FHWA hif22034.pdf §13.2]（README 末行引用该手册） | 桁架腹内通行净空下限 |
| D4 | 桁架最小高跨比 | 0.1L（L 为跨长 ft；例：250 ft 跨 → 桁架高 ≥25 ft，AASHTO BDS Table 2.5.2.6.3-1） | [FHWA hif22034.pdf §13.2] | 拱/桁架腹高估算 |
| D5 | 示例截面尺寸 | 2×12 ft 车道 + 2×10 ft 路肩，全宽 47 ft 0 in；72 in bulb-tee 主梁中心距 12 ft 6 in；桥面厚 8 in | [FHWA hif22034.pdf §6 示例、§6.3.5 式6.17/6.18] | 公路桥横断面比例参照 |
| D6 | 梁缘挑出/haunch/箱桥面 | 缘石挑出 4.75 ft；最小 haunch 2 in；箱桥面厚 9.5 in | [FHWA hif22034.pdf §9.5] | 梁端细部参照 |

说明：python-bridge-tools 代码本身不含垂直净空、桥墩几何数值，D3–D6 是 README 末尾 References 指向的 FHWA《Bridge Geometry Manual》(hif22034.pdf) 正文里的数，经联网读取 PDF 得到，已标注章节。

---

## E. SeloSlav/spline-based-procedural-dirt-road-system（TypeScript/Three.js，单位 m）

| 编号 | 参数名 | 数值/区间(含单位) | 来源[repo/文件:行] | 桥类生成器可执行用法 |
|---|---|---|---|---|
| E1 | 布桥触发条件 | 路径上连续水面段长 ≥ MIN_WET_RUN_LENGTH=1.8 m 才布桥 | [spline.../src/roads/RiverBridgeSpans.ts:26]（常量）；判定 [RiverBridgeSpans.ts:48] | 小于 1.8 m 的水洼不架桥 |
| E2 | 桥面净高 | deckY=最高水面Y + BRIDGE_DECK_CLEARANCE=0.28 m | [RiverBridgeSpans.ts:25,56] | 桥面高出波面 0.28 m |
| E3 | 桥头平地段 approachHold | BRIDGE_APPROACH_HOLD=3.2 m | [RiverBridgeSpans.ts:20,67] | 水边先留 3.2 m 平地再爬坡 |
| E4 | 引坡长区间 | BRIDGE_RAMP_MIN=10 / BRIDGE_RAMP_MAX=22 m（结果钳到此区间） | [RiverBridgeSpans.ts:21-22]；钳制 [RiverBridgeSpans.ts:168] | 单侧引坡长 10..22 m |
| E5 | 引坡最大坡度 | BRIDGE_MAX_RAMP_GRADE=0.09（rise/run，≈5°） | [RiverBridgeSpans.ts:24,166] | 坡长=rise/0.09，不超此坡 |
| E6 | 爬升量下限 | rise≥0.12 m；climbLength≥4.5 m | [RiverBridgeSpans.ts:165,167] | 高差太小也保 4.5 m 爬升段 |
| E7 | 桥墩柱距/柱数 | POST_SPACING=3.4 m；柱数=max(2, ⌊deckLen/3.4⌋+1) | [spline.../src/roads/BridgeSupports.ts:5,28-29] | 沿桥面等分布柱，至少 2 根 |
| E8 | 柱截面与侧偏 | POST_WIDTH=0.28 m、POST_DEPTH=0.3 m；POST_INSET=0.88（距边缘内缩系数） | [BridgeSupports.ts:6-8]；半宽 [BridgeSupports.ts:22] | 方柱 0.28×0.3，双列布置 |
| E9 | 柱脚落地校正(corrected) | bottomY=min(水面Y, 床面Y) − WATER_PENETRATION=0.45 m；柱高=max(0.45, 底面到梁底) | [BridgeSupports.ts:9,47-48] | 柱脚插入床面/水下 0.45 m，杜绝悬空 |
| E10 | 栏杆参数 | 柱距 BAY_SPACING_M=2.25 m；柱高 1.18 m；两道横杆高 0.43/0.94 m；柱宽 0.18 m；柱锚深 0.16 m；帽 0.24×0.09 m | [spline.../src/roads/BridgeRailings.ts:4,8,9,10,11,12,13] | 栏杆沿桥面逐段随形贴地（README:25 terrain-following） |
| E11 | 路口圆角 hub 半径 | 双岔 0.78W、多岔 1.08W；外圈 blendRadius=半径+0.58W | [spline.../src/roads/RoadJunctionBuilder.ts:115-116] | 交叉口圆盘圆角半径 |
| E12 | 桥头 approach hub 凸量 | 纵向 bulge=平均半宽×ROAD_CAP_LONGITUDINAL_SCALE=1.08；半圆弧 20 段 | [spline.../src/roads/RoadMeshBuilder.ts:40,39,926] | 桥头与路面衔接的圆头帽 |
| E13 | 逻辑路宽 | ROAD_WIDTH=4.2 m；视觉渲染宽×2/3 | [spline.../src/roads/roadDimensions.ts:2,8] | 路面逻辑宽基准 |

说明：该仓布桥只看“连续水面长度≥1.8 m”，没有坡度阈值触发架桥；坡度只约束引坡上限 0.09（E5）。

---

## 生成语法摘要（照 bridge-builder 的可执行步骤，供写生成器函数）

输入：跨长 l、拱高 h、桥宽 w、分段数 s（偶数 2..20）、横向支撑分段 cs、配置 config（0/1/2）。坐标系：桥中心在原点，x 沿跨向，y 竖直，z 沿桥宽向；桥面 y=0 位于 x∈[-l/2, l/2]。

1. 预处理：l/h/w 夹到 0..9999；s 夹到 2..20 偶数；算 l2=l/2、xd=l/s、cxd=l/cs、a=-h/l2²（[GEOMETRY.CPP:173-182,213]）。
2. 竖杆（两侧 z=±w/2）：对半跨 S=1..s/2-1，取 x=S·xd，拱高 y=a·x²+h，杆从 (x,-j,±w/2) 到 (x,y,±w/2)；中心 S=0 处从 (0,-j,±w/2) 到 (0,h+j,±w/2)（[GEOMETRY.CPP:209-236,246-273]）。
3. 拱弦：S=s/2..1，取 (x0=S·xd, y0=a·x0²+h) 与 (x1=(S-1)·xd, y1=a·x1²+h)，两侧各连一段折线拱（[GEOMETRY.CPP:287-309]）。
4. 横梁（cross，z 从 +w/2 到 -w/2）：S=cs/2-1..1 在 x=S·cxd 处，底面 y=0 一道、顶面 y=arch(x) 一道；中心 x=0 补底/顶两道；两端 x=±l/2 补底面两道（[GEOMETRY.CPP:320-356]）。
5. 纵梁（road bed）：z=+w/2 与 z=-w/2 各一道，从 (-l/2,0,±w/2) 到 (l/2,0,±w/2)（[GEOMETRY.CPP:367-368]）。
6. 斜撑（按 config，两侧都布）：
   - config=0 Hanging：地面点 (x1=(S-1)·xd, 0) → 拱点 (x0=S·xd, y0)（[GEOMETRY.CPP:403-406]）。
   - config=1 Support：地面点 (x0=S·xd, 0) → 拱点 (x1=(S-1)·xd, y1)（[GEOMETRY.CPP:436-439]）。
   - config=2 Zig-zag：S 每段翻转 zz，zz=0 走 Hanging 式，zz=1 走 Support 式（[GEOMETRY.CPP:468-486]）。
7. 所有杆件用 3D 欧氏距离累加料长（[GEOMETRY.CPP:555-558]）；内部坐标乘 10000 存整型，出图前除回（[BTYPES.H:40]、[GEOMETRY.CPP:97-103]）。

---

## 未获得/不编清单

- bridge-builder：无杆件截面宽×高（线框模型，代码未建模）。
- MapGenerator：无物理车道宽、无固定随机种子、无独立 district 阶段。
- python-bridge-tools 代码内无净空/桥墩尺寸，D3–D6 取自其 README 引用的 FHWA 手册 PDF。
- 6 个仓库均未提供 L4D2 游戏单位换算，所有米/英尺值需在 Hammer 里二次标定。

## 环境与互斥记录

- 14:03:29 遗留的 left4dead2 进程 PID 34688（all15_maze_c1）已按约定关闭，当前无 l4d 进程、无 GAME_LOCK.json；14:20 前不启游戏；all15_maze_c1 既有磁盘日志未动、未重跑。

信心指数：8/10。
扣分点：D3–D6 来自 FHWA PDF 在线摘取、未逐页核对原文页码（仅定位到 §6/§9/§13.2）；MapGenerator 为相对单位、无法给物理米；bridge-builder 无截面尺寸属代码事实而非缺失。
