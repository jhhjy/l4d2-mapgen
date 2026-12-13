# R517 参考资料清单（第二轮扩充）

更新：2026-12-11 15:45（UTC+8）
用途：为 6 类 × 3 关共 18 张地图的**统一重构**准备语料与方法论；本清单只登记来源与用途，不代表已经看完，也不据此改图。

---

## 一、B 站视频语料（Batch A）

抓取口径：yt-dlp 无登录、纯画面、≤720p；文件在 `D:\L4D2_Work\bili\raw\<BV>.mp4`，日志 `D:\L4D2_Work\bili\_r517_dl.jsonl`。时长与清晰度均为 2026-12-11 用 `yt-dlp --dump-json` 实测。

| 类型 | 图名 | BV | 时长 | 清晰度 | 人数口径 | 状态 | 选片理由 |
|---|---|---|---|---|---|---|---|
| maze | 城市17 City 17 | BV1vb4y1K7iQ | 1400.8s / 23.3min | 856p | 专家无伤单通 | 已下载 125MB | 城市街道+巷战，路缘/车/隔断最全 |
| highrise | 2019 | BV1wKnN6TErS | 1008.0s / 16.8min | 1080p | 写实专家单人速通接力 | 已下载 74MB | 未来都市+Xen-Corp 大楼，楼间与塔楼构图 |
| island | 摩西岛阴影 | BV1p94y197Yj | 1818.2s / 30.3min | 1080p | 专家无伤单通 | 已下载 132MB | 海岛岸线/栈桥/植被边缘 |
| bridge | 圣诞大桥 A Christmas Bridge | BV1CUGv66EYG | 1008.2s / 16.8min | 1080p | 写专单章，人数未注明 | 已下载 215MB | 单章节冲刺型桥图，桥面/护栏/桥塔最省时 |
| wheat | 困惑1·噩梦 | BV1m3xDzMEuX | 2815.1s / 46.9min | 1080p | 写专四人 | 已下载 593MB | 3 章玉米地大逃亡；麦田无单通，用走图补路侧 |
| metro | 莫斯科 Moscow | BV1wKNh6ME1a | 2676.9s / 44.6min | 1080p | 写专四人 | 已下载 280MB | 含地铁前守；地铁无单通，用走图补站台/隧道 |
| bridge | Day Break 金门大桥 | BV1SN411i7W2 | 3508.7s / 58.5min | 720p | 合作走图 | 已下载 760MB | 标题是桥名，抽帧未见悬索桥；只作引桥/高架参考，不作 bridge 主来源 |

补充：
- 7 条视频已全部落地，合计 2.18GB；文件与日志见上。Day Break 抽帧后确认**没有悬索桥结构**，降级为引桥/高架参考，bridge 主来源仍是圣诞大桥 + 官方 c5m5_bridge。
- 圣诞大桥工坊页 `https://steamcommunity.com/sharedfiles/filedetails/?id=3385079215`，简介写明“单章节冲刺型、尸潮特感较多”，未写单人/多人，人数口径需看画面复核。
- 麦田、地铁两类在 B 站**没有找到合格单通**，暂以四人写专走图替代；这条缺口不掩盖，正式语料表里要单列 `solo=否`。

---

## 二、官方 BSP 全量底数（已有）

- 脚本：`tool\r517_bsp_corpus.py`
- 全量：`reports\r517_bsp_prop_corpus.csv`（3,271 行）
- 官方子集：`reports\r517_bsp_prop_corpus_official.csv`（1,242 行、24 个地图名，含 c5m1 sndscape 变体）
- 统计口径：每模型族数量、最近邻中位、成簇数量、簇内件数中位、簇心间距中位；220u 连接阈值；1u=0.0254m。

跨图结论（用于校正单图试点假设）：
- 橙色锥桶 137 个/9 图，最近邻中位 120u≈3.0m，簇心间距 693u≈17.6m；
- 交通桶 41/6，71u≈1.8m，771u≈19.6m；
- 轮胎 86/7，202u≈5.1m，878u≈22.3m；
- 垃圾箱 34/6，137u≈3.5m，1,126u≈28.6m；
- 95 轿车 38/9，575u≈14.6m，簇心 358u≈9.1m；
- 交通护栏 36/7，289u≈7.3m；混凝土护栏 14/4，199u≈5.1m。

这些数字只说明“官方图里常见多远”，不能直接当生成器常数；还要过“≥3 图复现、≥2 来源、能落字段、附反例”四道门槛。

桥图专项 `c5m5_bridge`（官方 The Parish 大桥终章，同表筛选）：
- `bridge_gratesupports` 32 件，16 簇、每簇 2 件，簇心间距 6.5m——桥面格栅支撑按 **6.5m 模块**重复；
- `bridge_beam_top` / `beam_bottom` / `sec_cross` 各 8–9 件，间距均 6.5m——结构梁与横撑同节奏；
- `barricade001_128` 9 件，最近邻 2.86m，2 簇、每簇 4.5 件，**簇间距 88.6m**——路障不是连续墙，是远距离段落；
- 车辆：82 hatchback 8 辆/7.83m；95 sedan 7/9.09m；84 sedan 7/21.2m；bus 7/6.83m；
- 混凝土护栏 4 件/7.63m；轮胎 6/17.16m；橙锥 16/5.83m，簇距 9.24m。

这说明官方桥图靠 **6.5m 结构模块**给节奏，靠远距离路障簇（约 88m）做段落收窄，不是把护栏一路排满。这个数比圣诞大桥视频的目测更硬，bridge 生成器优先采用。

---

## 三、设计方法论书架（已落地到本机）

目录：`D:\L4D2_Work\refs\r517\`

### 3.1 The Level Design Book（免费、CC BY-NC-SA）

索引：`ldb_llms.txt`；已抓 15 章 Markdown 到 `ldb\`，合计 216,287 字节：

| 文件 | 章节 | 对本项目的用处 |
|---|---|---|
| process_preproduction_research.md | Research | 如何拆解参考地图/现实参考 |
| process_preproduction_pacing.md | Pacing | 战斗/探索/休息的节奏编排 |
| process_layout.md | Layout | 俯视平面、flow、typology |
| process_layout_flow.md | Flow | 移动感受、路径连续性 |
| process_layout_flow_circulation.md | Circulation | 一车道/三车道/转场；路宽与分支 |
| process_layout_flow_verticality.md | Verticality | 竖向层次、上下坡 |
| process_layout_criticalpath.md | Critical path | 主路径与支路 scoping |
| process_layout_parti.md | Parti | 一张图的核心概念 |
| process_layout_typology_gates.md | Gates | 门/关口型空间 |
| process_blockout_massing.md | Massing | 体量、比例、厚度、转角 |
| process_blockout_massing_composition.md | Composition | 空间层级、地标、视线、approach |
| process_blockout_massing_prospect-refuge.md | Prospect-refuge | 该书明确反对这套理论，改用 sightline vs cover |
| process_blockout_metrics.md | Metrics | 常见建筑尺寸、玩家尺度、模块化 |
| process_blockout_metrics_modular.md | Modular kit | 模块套件、footprint、loopback/stack/gap 测试 |
| process_blockout_wayfinding.md | Wayfinding | 寻路线索分级：地面构图 55%、光照/颜色 40%、硬屏障 98% |

其中三条对本项目最直接：
1. **空间构图优先于截图构图**：作者明确说“leading lines are bullshit”，任何透视线都只是透视缩短，不能保证玩家看哪里；应做 spatial hierarchy + wayfinding。
2. **wayfinding 分级**：地面构图（木板伸出边缘、铁轨、路缘标记）约 55% 把握；光照/颜色约 40%；硬屏障约 98%。路两侧的道具应优先承担“哪里能走/哪里不能走”，而不是纯装饰。
3. **negative space**：中心走道要留空，边缘才堆细节；把“空”当设计材料，而不是拿道具填满。

### 3.2 GDC 2014 关卡节奏讲义（已下载 PDF）

`D:\L4D2_Work\refs\r517\gdc2014_pacing.pdf`（2.76MB）
链接：https://media.gdcvault.com/gdcchina14/presentations/833762_JoelBurgess_MattScott_LeePerry_3_Pacing_EN.pdf
要点：L4D 的“Left 4 Dictionary”——Zombie Rain、Funnel-In、Single-File、Finale、Crescendo Event、Death Closet；用一句话描述空间，如“Wide Open Top → Funnel-In → Single-File with Open Top”。

### 3.3 Valve 官方文档

- Left 4 Dictionary：https://developer.valvesoftware.com/wiki/Left_4_Dictionary
  已确认词条：Close Quarters、Narrow Flow、Capillaries、One-Way。`Flow` 是主路径，`Capillaries` 是主路径外死路小空间，可放物品/躲特感。
- L4D Level Standards：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Level_Standards
  含 cubemap、overlay 等硬性标准；每间房放 `env_cubemap`，反光材质才正确。
- L4D2 Weapon and Item Spawning：https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning
  `weapon_spawn` 让 Director 随机生成武器；安全屋武器按 `info_landmark` 继承。
- Sorting out Navigation Flow：https://developer.valvesoftware.com/wiki/Sorting_out_navigation_flow
  PLAYER_START → CHECKPOINT → FINALE 的 nav flow 定义。

### 3.4 城市设计经典：Kevin Lynch

《The Image of the City》五种城市元素：paths（路径）、edges（边界）、districts（区域）、nodes（节点）、landmarks（地标）。
原文 PDF：https://fenix.tecnico.ulisboa.pt/downloadFile/1970943312359455/Lynch_1960%20(1).pdf
映射到 L4D2：主走道=path；路缘/围墙/护栏=edge；战斗广场=node；桥塔/水塔/大楼=landmark；街区风格=district。路两侧怎么摆，本质是“用 edge 定义 path”。

---

## 四、桥梁类专门资料

金门大桥官方统计数据（Golden Gate Bridge Highway & Transportation District）：
https://www.goldengate.org/bridge/history-research/statistics-data/design-construction-stats/

| 项目 | 实桥数值 | 换算 Source 单位（1m=39.37u） | 备注 |
|---|---|---|---|
| 桥面总宽 | 27m | ≈1,063u | 含人行道 |
| 车行道净宽 | 19m | ≈748u | 六车道 |
| 单侧人行道 | 3m | ≈118u | 可行走边带 |
| 主跨（塔间距） | 1,280m | ≈50,394u | Source 单轴约 ±16,384u，**1:1 放不下** |
| 塔高（高于桥面） | 152m | ≈5,984u | 1:1 也过高 |
| 吊索间距 | 15.2m | ≈599u | 1:1 太密 |

结论（待验证的设计约束，不是定论）：
- 全尺寸金门大桥不可能进 Source 地图；必须做**局部跨段**或**比例压缩**。
- 若按 1:4 压缩：塔间距约 12,600u、塔高约 1,500u、吊索间距约 150u，仍在可建范围但塔很高；按 1:6 压缩：塔间距约 8,400u、塔高约 1,000u、吊索间距约 100u，更适合 L4D2 战斗尺度。
- 桥面可行走宽度建议 700–1,000u（约 18–25m），两侧各留 100–120u 边带；中间再放 6–8m 宽的掩体/载具形成 pinch，而不是把整条桥封死。

---

## 五、程序生成参考

- arXiv 2508.18533《A Database-Driven Framework for 3D Level Generation with LLMs》：房间数据库 + 贪心 DFS 多层扩展 + 输出 VMF，明确在 L4D2 Hammer 里验证过。PDF 下载未完成（4.27MB 只到 3.5MB），可续传。
  https://arxiv.org/pdf/2508.18533
- ModDB《Left 4 Dead 2 Random Map Generator》：2012 年 Python 概念验证，拼接触发器瓦片、粗读 VMF、附带 nav 生成脚本。页面被 Cloudflare 拦，暂未取到源码；可换 gamemaps/作者站再找。
  https://www.moddb.com/games/left-4-dead/downloads/left-4-dead-2-random-map-generator

这两份一个给“数据库驱动 + LLM 布局”的现代路线，一个给“瓦片拼接 + 接缝材质”的老路线；对我们的生成器都有结构参考价值，但都不能直接抄。

### 5.1 GitHub：hoehermann/L4D2MapGenerator（老式瓦片拼接）

仓库：https://github.com/hoehermann/L4D2MapGenerator （★10，Python，CC BY-SA 3.0，已停止维护）
已抓核心文件到 `D:\L4D2_Work\refs\r517\github\L4D2MapGenerator\`：`Readme.md`、`combiner.py`、`MapTile.py`、`VMFNode.py`、`VMFFile.py`。

可借的做法：
- **Portal 标记**：在瓦片最外侧画一个固体刷，朝外那面贴 `DEV/DEV_BLENDMEASURE`；拼接器只认这种面，自动找同尺寸的门洞对齐。
- **只平移不旋转**：所有瓦片按整数坐标平移，角度不变；避免旋转带来的浮点接缝和实体角度错乱。
- **包围盒碰撞**：每加一块瓦片先算平移后的 bounds，与已放瓦片做碰撞检测，撞了就换门洞/换瓦片。
- **尾部长度控制**：`TAIL_LENGTH=3` 表示只把 3 个 portal 当“尾部”，值越大死路越多；这是最朴素的 dead-end 控制。
- **瓦片权重**：文件名前缀数字表示被抽中的倍率；`once_` 前缀的瓦片只放一次。
- **start/finale 单独池**：出生瓦片与终局瓦片不参与随机拼接，最后强制接上 finale。

它自己列的 Missing Features 几乎就是我们的待办：材质翻译、自动 nav（2019 后失效，靠 setpos 无法更新指针）、布局生成改进、Dijkstra 限死路长度、梯子。**不要照抄它的 nav 脚本**（已过时），但 portal/碰撞/尾部长度这三条可以借。

### 5.2 GitHub：VMF 解析库备选

- `surf-gorange/PyVMF`（★58）：Python VMF parser，可读写 brush/entity；比 srctools 更轻，适合做纯 VMF 后处理。
- `pySourceSDK/ValveVMF`（★6）：解析/编辑 .vmf，接口更现代。
- `maxdup/vmf-tools`（★4）：解析/写回/编辑 VMF。

我们现有管线用 srctools + 自己写的 VMF 拼接；这三个库只在需要独立校验 VMF 结构时当第二实现，不替换主管线。

arXiv 这篇的约束表可以直接借成生成器字段骨架（已读第 1–3 页）：

- 设施级：`Positional`（沿轴位置）、`PlaceInRange`（落在矩形范围）、`PlaceByWall`（贴墙）、`NearObject` / `FarObject`（靠近/远离某物）、`CanSee`（能否看见）、`Focus`（朝向焦点）、`Alignment`（对齐轴）、`Orientation`（朝向）；
- 房间级：`AdjacentTo`、`SeparateFrom`、`MaintainFrequency`、`SetArchetype`；
- 玩法机制级：`TopologicalPrecedence`（先后顺序）、`TopologicalNear` / `TopologicalFar`（在流程顺序上的近/远）。

每条约束都带 penalty 权重，用加权和打分，而不是硬布尔；这正好适合“路侧道具既要贴边、又不能封死、还不能等距”的多目标取舍。我们可以不用 LLM，只借这套约束/罚分结构做确定性生成。

---

## 六、缺口与下一步

缺口（事实）：
1. metro、wheat 无 B 站单通，只有四人写专走图；语料表要标 `solo=否`。
2. bridge 第二来源 Day Break 还在下载队列，未抽帧。
3. 建筑类还缺“室内/外立面”专门参考；目前只有 Level Design Book 的 massing/composition 章节。
4. 沙袋、路灯、招牌、花箱、栏杆的跨图 BSP 清单尚未单独统计。
5. 所有视频尚未建“路段表”（进场路/战斗主路/离场段），只有选片元数据。

下一步（按顺序）：
1. 等 Batch A 下载完，逐条用 `tool\r517_roadside_review.py grab` 抽 30–40 帧/段，先做 6 类各 1 条的**总览接触表**（60s/帧，4×3 拼板），人工标路段。
2. 路段表填进 `r517_roadside_corpus.csv`，再抽 4s/帧做细读。
3. 补 BSP 模型族统计：沙袋、路灯、招牌、花箱、栏杆。
4. 写 `r517_design_art_bible.md` 前，先把本清单里的原则压成“生成器字段”（每条规则必须能落成参数，否则不进 bible）。
5. 18 图视觉改动继续冻结，直到配方卡过四道门槛并拿到用户确认。

---

## 七、第三批补充（桥类被否后）

用户 2026-12-11 否掉当前桥类：没有两岸背景、构造不合理、没有美术感与设计感。第三批资源与补课顺序另见 `reports\r517_learning_resources_batch3.md`；桥类暂停 VMF/编译/自测，先做桥址剖面、三种桥型构件分解、路线卡三张图纸。
