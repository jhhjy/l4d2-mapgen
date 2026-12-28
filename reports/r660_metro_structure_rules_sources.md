# R660 现代地铁站结构体系学习与图纸规则（带来源）

- 日期：2026-12-28
- 范围：先查现代地下铁路/地铁车站在大跨站厅、开洞中庭、梁板柱节点上的真实做法，再把可落地的规则翻译为 L4D2 metro 生成器规格；本轮只动 metro 的顶部结构表达，不改站厅地面、柱网平面位置、安全屋、隧道门洞与 NAV。
- 换算口径：1 m = 39.3701 Source 单位（与生成器既有口径一致）。
- 说明：以下外部数值只作建筑与结构逻辑依据；游戏内是几何/空间表达，不做真实承载力计算，也不宣称满足结构规范。

## 1. 系统学习要点

### 1.1 大跨站厅与柱网：抽柱而不是加密
- 广州地铁彩虹桥站站厅取消中板后净高 10.4 m、宽 45 m；若沿用常规 9 m×9 m 柱网会显得压抑，对比 9 m×9 m 直柱、9 m×18 m 直柱、15 m×18 m V 型柱三方案后，采用 V 型柱网：顶板跨度基本不变、站厅以下柱跨放大、站台柱减少、空间更好。媒体口径亦指出该站柱距约 18 m、高站厅约 10.4 m。 [S1][S2]
- 北京地铁 14 号线丽泽商务区站采用 Y 形柱作为站厅主要承重构件，在满足跨度的同时减少立柱数量；站内共 21 根 Y 形钢柱（每根 70 t 以上），在扶梯处楼板四处开洞形成 11.5 m 双层通高空间，站厅核心区净空 6.4 m。 [S3]
- **对 metro 的启示**：既有 3×2 柱网纵向柱距 460u≈11.68 m、横向两排柱约 19.3–21.6 m 总跨，已是大跨公共站厅；R660 不新增落地柱，而是把既有柱与顶板之间的传力关系做出来。

### 1.2 柱—柱帽—梁—板：有层次的传力节点
- Crossrail Paddington 站：公共区单排椭圆柱按 18.33 m 中心距布置，柱身宽 1250 mm、长 1800 mm，至柱顶放大到 6200 mm 的喇叭形柱头（flared column heads），用于抗冲切并回应大跨公共空间的尺度；站内楼板/顶板采用带圆角与阴影缝的井字梁/密肋（coffered slab）底面。 [S4]
- Crossrail Canary Wharf 站：每层设中央纵梁与南北两侧纵梁，-3 层为梁板结构，-2/-1 层在纵梁之间约 1.5 m 间距布预制次梁，上铺预制板加现浇叠合层形成整体楼面。 [S5]
- Crossrail Tottenham Court Road 西售票厅屋盖：8 排 1000 mm×1550 mm 深肋梁按 3.75 m 间距布置，支承在边梁与 1500 mm×1550 mm 中央脊梁上；边梁由 7.5 m 柱距周边柱支承，跨中另设 750 mm×750 mm 分配梁。 [S6]
- **对 metro 的启示**：大跨站厅的可见结构不是“孤立柱子 + 平顶”，而是“柱身→柱帽→主梁→板底”连续传力；主梁沿柱列布置，边部可加边梁/企口梁，梁板之间要有阴影与尺度差。

### 1.3 中庭与多洞口：梁系围绕洞口截断并加边梁
- 纽约 Second Avenue Subway 三座车站的夹层均为大跨单跨梁板体系，以便在站台层获得无柱空间，并在中部留出大尺度竖向交通开洞，同时夹层作为车站外壳的中间横向支撑。 [S7]
- Crossrail Paddington 站中间楼板中央部分在楼梯/扶梯口附近中断，洞口周边剩余板带作为内部深圈梁把水土侧压绕过洞口传递；楼板在洞口周围承担“深内圈梁”作用。 [S4]
- 武汉地铁徐家棚站大跨、大中庭、多开洞结构中，采用底板抗拔桩、**板墙节点加腋**、临时传力体系和**梁柱转换体系**等措施解决受力；同时用 Y 型扶梯柱与悬吊天桥通道释放站台空间。 [S8]
- 与市政桥梁合建车站的转换梁分析建议：**转换梁与顶板之间设置腋角**以改善受力并加强相邻跨范围配筋。 [S9]
- **对 metro 的启示**：三层中庭不是把梁直接横穿洞口；主梁在洞口中止，洞口四边设隐藏于板下的加厚边梁（深边梁/暗圈梁），把开洞边缘“收边”为可读结构。

### 1.4 既有 metro 差距（读 R657 与源码后核对）
- R657 明示把 metro 现代结构留待后续：当时 metro 站厅仍是“白瓷砖柱 + 平板吊顶 + 两条风管 + 灯槽”，没有柱帽、没有梁格、洞口没有边梁。
- R660 读 `tool/lib/metro.mjs`：普通站已有 3×2 柱网（每厅 6 柱、柱截面 56×56u）与吊顶，顶层板为 `_ceilZ`；枢纽三层楼板/中庭洞（`atrium`）、电梯井（`shaftOut`）和两个楼梯洞（`stairWSHole`/`stairENHole`）均已存在。因此只需在板下补一层 `func_detail` 结构框架，零新增碰撞与 NAV 障碍。

## 2. R660 图纸规则表

| 编号 | 规则（游戏内翻译） | 来源依据 | 落地方式 |
|---|---|---|---|
| R660-01 | 不新增落地柱，沿用既有 3×2 柱网：纵向柱距 460u≈11.68 m、两排柱位于 `hy±(HD-170)`（总跨约 19.3–21.6 m） | 大跨站厅以抽柱/V 型柱放大柱跨 [S1][S2][S3]；保留既有 NAV | `colOffsetsX=[-460,0,460]`，`rowOffsetFromCenterU=HD-170` |
| R660-02 | 每个普通站与枢纽每层做“两纵三横”现浇主梁：两纵梁沿 X 压在两排柱列上；三横梁沿每条柱线只在两排柱之间跨接（不延伸到侧墙/隧道门洞） | 脊梁+边梁+横向次梁的梁格体系 [S4][S5][S6] | `metroBuildStructuralFrame`：纵梁 `x∈[hx-HW+28,hx+HW-28]`，横梁 `y∈[rowS,rowN]` |
| R660-03 | 主梁 36u 深≈0.91 m、28u 宽≈0.71 m；梁顶贴板底，侧/底材质 `concrete/concrete_floor_02`、UV 0.8，形成板底可读混凝土梁格 | 大跨主梁 0.8–1.5 m 级深度 [S6]；真实结构外露而非纯装饰线条 | `beamDepthU=36, beamWidthU=28`；`top=TOOLSNODRAW` 防共面闪烁 |
| R660-04 | 每个梁柱节点下方做八边形柱帽：外接半径 46u≈1.17 m、高 22u≈0.56 m，位于梁底正下方，形成“柱身—柱帽—主梁—板底”完整节点；柱帽用 `func_detail` 不改变碰撞 | 18.33 m 柱距配放大喇叭形柱头抗冲切 [S4]；柱帽尺度按游戏内柱截面 56u 放大 | 八边形刷（`cone`/八边平面），`capitalRadiusU=46, capitalHeightU=22` |
| R660-05 | 梁遇楼板洞口/安全屋/电梯核心筒自动截断；安全屋外扩 12u 切断；柱帽探入洞口（最近距离≤45.08u）或距安全屋≤46u 时跳过并记录 | 中庭/楼梯洞口周边梁系须让洞、由洞边梁收边 [S4][S7][S8] | `metroSplitIntervals` 区间差集；`skippedCapitals` 入 stats；电梯井壁视作核心筒，梁在 `shaftOut` 外皮断开 |
| R660-06 | c2 中庭洞内在 B3 顶（B2 板底）沿四边加 20u 宽×30u 深暗边梁；四边完全藏在洞口平面投影内、板底以下，不缩洞口净宽 | 洞口周边深圈梁/板墙加腋与转换梁腋角 [S4][S8][S9] | `atriumEdgeWidthU=20, atriumEdgeDepthU=30`；仅 `atriumHole` 非空时生成，统计 `ringBeams` |
| R660-07 | 枢纽 B3/B2/B1 三层板下均重复梁柱框架与柱帽（`z2-20`、`z1-20`、`zC-8`），不是只做顶层；楼梯洞自动截断梁、电梯井按核心筒断梁 | 夹层/楼板为梁板体系，洞口周边设边梁并承担水平支撑 [S4][S5][S7] | `hubFrameB3/B2/B1` 三次调用；各自传入对应楼梯洞/中庭/电梯井；`hubCutB*` 交灯槽避让 |
| R660-08 | 普通站风管改为梁下悬吊：36×36u 风管顶贴梁底（`_ceilZ-36`），用 6×6u 吊杆每 460u 一根吊回顶板；灯槽沿梁平面矩形自动切段，避免穿过梁体 | 设备管线在梁下通过、吊顶/灯带避让结构主梁，保持净高与结构可读 | `_yy=hy±(HD-110)`、`_ductTopZ=_ceilZ-36`；`metroDuctHangers`；`metroLightStripCuts` 计数 |
| R660-09 | 所有新增结构件全部进 `func_detail`，不新增 world 刷子碰撞/NAV 障碍；梁底/柱帽底距本层地面均 >96u（玩家高 72u） | 游戏可玩性与既有三图 NAV 不变；质量优先不牺牲通行 | `doc.beginDetail()/endDetail()`；探针检查 `zBottom` 与层地面净空 |

### 2.1 尺度折减与局限（必须明示）
- 真实大跨柱网多为 15–18 m 甚至单排 18.33 m 中心距、柱头放大到 6.2 m 长 [S1][S3][S4]；本图站厅总宽约 40–45 m、受 L4D2 玩家尺度与既有 3×2 柱网约束，柱帽半径仅 46u（1.17 m），柱距 11.68 m 纵向，是把“大跨+放大柱头”压缩到游戏尺度的表达，不是 18 m 级真实柱网复刻。
- 主梁 0.91 m 深落在真实 0.8–1.5 m 量级内 [S6]，但未做梁端弯矩/冲切验算；暗边梁与柱帽不参与 NAV 计算，纯视觉与空间层次表达。
- 本轮不改变站厅地面、门、安全屋、月台、隧道洞和武器/物资位置；灯槽仅避让梁体切段，总照明语义不变。

## 3. 与生成器源码的对应
- `tool/lib/metro.mjs`：新增 `metroSplitIntervals`、`metroPointRectDist`、`metroBuildStructuralFrame`；普通站柱循环后调用框架生成；吊顶风管改为梁下悬吊+吊杆；灯槽按梁/企口边梁 footprints 切段；枢纽三层分别调用框架并在 B3 生成中庭暗边梁；`stats.metroStructure` 汇总全部结构明细。
- `tool/coord2map.mjs`：`meta.metro.structure` 输出 `stats.metroStructure`，供探针直接读 `*.gen.stats.json` 校验。
- 几何参数（单位 u，括号按 39.3701u/m 换算）：

| 参数 | 数值 | 米制 | 依据 |
|---|---|---|---|
| 纵向柱距 | 460u | 11.68 m | 既有柱网，大跨站厅 [S1][S3] |
| 横向柱列偏移 | HD-170u | c1/c2/c3 ≈381/403/425u（单侧），总跨 19.3–21.6 m | 既有柱网，不新增落地柱 |
| 主梁深 / 宽 | 36u / 28u | 0.91 m / 0.71 m | 大跨主梁量级 [S6] |
| 柱帽外接半径 / 高 | 46u / 22u | 1.17 m / 0.56 m | 柱头/冲切节点 [S4] |
| 中庭暗边梁宽 / 深 | 20u / 30u | 0.51 m / 0.76 m | 洞口边梁/腋角 [S4][S8][S9] |
| 风管断面 / 吊杆 | 36×36u / 6×6u | 0.91×0.91 m / 0.15×0.15 m | 梁下悬吊净空 |
| 普通站梁底距地面 | 264u | 6.71 m | 300u 吊顶高 −36u 梁深 |
| 枢纽 B2 柱帽底距本层地面 | 约 102u | 约 2.59 m | 仍高于玩家 72u（探针阈值 96u） |

## 4. 来源清单（检索日期：2026-12-28）
- [S1] 《建筑逻辑在广州地铁彩虹桥站设计中的应用》，《城市轨道交通研究》2023 年第 6 期：站厅净高 10.4 m、宽 45 m；9 m×9 m 直柱、9 m×18 m 直柱、15 m×18 m V 型柱三方案比选，选 V 型柱网以放大柱跨、改善空间。https://umt1998.tongji.edu.cn/cn/article/pdf/preview/10.16037/j.1007-869x.2023.06.013.pdf
- [S2] 南方+《直击新线｜彩虹桥站要带着“彩虹”来了》（2022-08-31）：高站厅层高 10.4 m（一般车站 2 倍以上）、柱子优化为 18 m 柱距 V 形柱。https://static.nfapp.southcn.com/content/202208/31/c6845584.html
- [S3] ArchDaily《北京地铁14号线丽泽商务区站 / BIAD-TOD 研究院 + INSCAPE》：Y 形柱为主要承重构件、减少立柱；扶梯处四处楼板开洞形成 11.5 m 双层通高；站厅核心区净空 6.4 m。https://www.archdaily.cn/cn/979474/bei-jing-di-tie-14hao-xian-li-ze-shang-wu-qu-zhan-biad-tod-yan-jiu-yuan-plus-inscape ；北京青年报（2021-12-13）：21 根 Y 型钢柱、每根 70 t 以上。https://app.bjtitle.com/8816/newshow.php?newsid=6054225
- [S4] Crossrail Learning Legacy, *Design of Paddington Station*：单排椭圆柱 18.33 m 中心距、柱身 1250 mm×1800 mm、柱头放大到 6200 mm（flared column heads，抗冲切）；井字密肋楼板/阴影缝；中间楼板在洞口处中断、剩余板带作为深内圈梁绕洞传递水平荷载。https://learninglegacy.crossrail.co.uk/documents/design-of-paddington-station/
- [S5] *Structural engineering for the Elizabeth line: Canary Wharf station and oversite development*, The Structural Engineer（2018）：中央脊梁+南北纵梁+梁板体系，-2/-1 层约 1.5 m 间距预制次梁+预制板+现浇叠合层。https://www.istructe.org/IStructE/media/Public/TSE-Archive/2018/b3f24544-8554-4bdf-aa2e-6e16975f2b0f.pdf
- [S6] Crossrail Learning Legacy, *Civil and structural engineering design for the Elizabeth line station at Tottenham Court Road*：西售票厅屋盖 8 排 1000×1550 mm 肋梁@3.75 m，1500×1550 mm 中央脊梁、边梁、7.5 m 柱距、750×750 mm 分配梁。https://learninglegacy.crossrail.co.uk/wp-content/uploads/2018/07/7K-002-Civil-and-structural-engineering-design-for-the-Elizabeth-line-station-at-TCR.pdf
- [S7] R. Grigson & M. Voorwinde, *Achieving Column-Free Platforms—Design and Construction of Large Span Station Mezzanines on the Second Avenue Subway Project*, Structures Congress 2017（ASCE）：三站夹层均为大跨单跨梁板体系，形成无柱站台空间与中部大尺度竖向交通开洞，并作为车站外壳中间横向支撑。https://ascelibrary.com/doi/10.1061/9780784480410.028
- [S8] 蔡建鹏、余晶《具有特色建筑空间的徐家棚车站设计技术探讨》，《隧道建设》2018：大跨、大中庭、多开洞结构采用底板抗拔桩、板墙节点加腋、临时传力体系、梁柱转换体系；Y 型扶梯柱与悬吊天桥通道释放站台空间。http://d.wanfangdata.com.cn/periodical/sdjs201812011
- [S9] 《与市政桥梁合建的地铁车站结构变形及受力分析》，《城市轨道交通研究》：转换梁与顶板之间设置腋角以改善受力，并加强相邻跨范围顶板顺桥向配筋。https://umt1998.tongji.edu.cn/article/doi/10.16037/j.1007-869x.20241468?viewType=HTML