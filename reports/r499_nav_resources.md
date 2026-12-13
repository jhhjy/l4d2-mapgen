# R499 · 外部资源清单（NAV / BSP / 引擎）

- 检索时间：2026-12-10 21:34–21:42（Get-Date 实取）
- 方法：GitHub REST API（未登录）按关键词 + topic 检索，逐仓库取 star / 语言 / 最后推送；Valve Developer Community（VDC）文档；Steam 社区排错帖。
- 判定口径：只收录**本轮实际拉到元数据或正文**的条目，star 与最后推送为 API 返回值，不做推测。

## 一、能直接用在工程里的（离线解析 / 改写）

| 仓库 | ★ | 语言 | 最后推送 | 对本工程有什么用 |
|---|---|---|---|---|
| `mzdw89/navmesh-parser` | 21 | C++ | 2022-10-15 | **NAV v16 结构解析**，头文件可直接对照我们的 `.nav` 头与 area 段 |
| `tasbox-org/source-parsers` | 29 | C++ | 2026-12-09 | BSP / VPK / VTF / VMT 解析，现代 C++，活跃 |
| `pySourceSDK/ValveBSP` | 18 | Python | 2026-07-12 | Python 读**并改写** BSP，适合接我们的 py 工具链做 header/ lump 手术 |
| `craftablescience/VPKEdit` | 801 | C++ | 2026-12-07 | VPK / pak 读写，正好用来验证 lump 40 PAKFILE 里到底塞了什么 |
| `ata4/bspsrc` | 891 | Java | 2026-11-09 | BSP 反编译回 VMF，核对几何改动是否真的进了 lump |
| `Galaco/bsp` | 40 | Go | 2023 | 轻量 BSP 解析器，交叉验证头部布局 |
| `mrazza/gonav` | 52 | Go | 2020-06-09（已归档） | NAV 解析参考实现，思路可借用，代码已停更 |
| `Mineralcr/l4d2_Map_Tools` | 29 | Python | 2025-04-09 | L4D2 专用：字典自动检测/抑制、清理地图服务器上的无效文件 |

## 二、L4D2 玩法侧（NAV 属性与 BOT 行为）

- `justin-chellah/survivor-bot-nav-fixes`（★2）：让关卡设计者用上官方没启用的 NAV 属性
- `justin-chellah/survivor-bot-nav-avoid-fix`（★1）：启用 `AVOID` 属性并允许自定义寻路规则
- `caxanga334/NavBot`（★37，C++，2026-12-05 活跃）：SourceMod 扩展，运行时读 NAV 做 A* 寻路
- 这三条的价值不在工具本身，而在**证明「NAV 属性位是 BOT 行为的开关」**：我们的图 BOT 走不通，可能不是没有 area，而是属性/连接标错。

## 三、引擎级（真要自己造生成器才用得上）

- `nillerusr/source-engine`（★2354，C++，2026-11-21）：2020 年泄露的 2017 版 Source 引擎重建，可编译。
  这是目前公开渠道里**唯一能真正编出引擎主体**的树，但它是 CS:GO 代次（2017），不是 L4D2 的 Source 2009；NAV 生成逻辑同源但 `TerrorNavMesh`（L4D2 子版本 14）的加料部分不在其中。
  代价：编译环境、体积、许可都远超本工程收益，**结论是不采用，只当交叉参考**。

## 四、格式文档（权威口径）

- **BSP（Source）/Game-Specific**：明确写出 L4D2 的 `lump_t` 字段顺序是 `{version, fileofs, filelen, fourCC}`——与本机 R498 实测完全一致（我按 v20 顺序读时得到的 10 MB FACEIDS 就是反证）。
- **BSP (Source)**：Source 系列版本 19–20，**21 自 L4D2 起**。
- **NAV (file format)**：area 结构、`nav_area_bind_t`（v16 引入）、hiding spots、L4D2 的每 area 附加数据。
- **Nav Mesh**：游戏子版本表 —— L4D2 = `TerrorNavMesh` **14**。这正好对上我们 `.nav` 头 `+8 = 14` 的实测值，把「+8 是什么」的疑问结掉。
- **Console commands / Nav Mesh Commands**：`nav_generate`、`nav_generate_incremental`、`nav_analyze`、`nav_trouble_report`、`nav_recompute_flow`、`nav_compress_id` 的准确语义。

## 五、社区排错流程（`Map is unplayable` 的官方修法）

VDC「Sorting out Navigation Flow」与 Steam 讨论区给出一条完整链路，**不依赖重编几何**：

1. `nav_trouble_report orphan` —— 找所有孤立 area（一个孤立方块就能让整图报错）
2. `nav_trouble_report checkpoint` —— 若高亮整张图，说明起点/终点之外的 area 没标 CHECKPOINT
3. `nav_recompute_flow` —— 尝试把 PLAYER_START/CHECKPOINT 接到 CHECKPOINT/FINALE，失败会打印具体原因（`Cannot determine start/end area`、`Cannot reach start area from end area`）
4. `nav_analyze` 收尾
5. 兜底手段：用 `func_nav_attribute_region` + CHECKPOINT 标志刷一整片区域，比逐个点 area 可靠

还有一条社区经验值得记：**「加了 prop 或挪了 brush 之后 NAV 就变砖」**——这正是 NAV 是烘焙产物、几何一变即失效的直接佐证，和我们 R498 的复用规则同向。

## 六、本地泄露源码里挖到的硬参数（比 wiki 更准）

`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\nav_generate.cpp` 第 35–42 行：

| ConVar | 默认 | 含义 |
|---|---|---|
| `nav_slope_limit` | 0.7 | 地面法线 Z 分量须大于此值才生成 area（约 45.6°） |
| `nav_slope_tolerance` | 0.1 | area 间 Z 差容差 |
| `nav_displacement_test` | 10000 | 位移面内嵌节点检查 |
| `nav_generate_fencetops` | 1 | 栏杆/障碍顶面也生成 area |
| `nav_generate_fixup_jump_areas` | 1 | 旧 jump area 转双向连接 |
| `nav_generate_incremental_range` | 2000 | 增量生成半径 |
| `nav_area_max_size` | 50 | 单个 area 最大边长 |

**重要否定结论**：`nav_max_view_distance` 在 L4D2 的 nav 代码里**不存在**（VDC 那条「6000 → 2000 可大幅加速」的建议属于 CS:GO/SDK2013 分支）。所以「调这个 cvar 加速」这条路在本作走不通，别试。

生成阶段真正读取的实体类（`nav_*.cpp` 全树 grep）：
`func_simpleladder`、`func_elevator`、`func_nav_blocker`、`func_nav_connection_blocker`、`func_breakable`、`func_door`、`prop_door`、`prop_door_rotating`。
普通 `prop_static` / `prop_physics` **不在其中** —— 这为「加装饰不必重跑 navgen」提供了源码级依据。

## 七、检索到的空白

公开渠道**不存在**「L4D2 离线 nav 生成器」：GitHub 上 `l4d2 nav mesh` 关键词 total=0，`source engine nav mesh generator` 也是 0。
现存所有 NAV 工具都是**解析 / 编辑 / 消费**，没有一个是**从 BSP 离线生成**。这与 R498 的结构性结论一致：生成必须由引擎跑，外部只能读、改、校验。

## 八、由此产生的三条可执行改动

1. **复用闸门收窄到源码口径**：只有几何 lump 变化，或 `ENTITIES` 里上述 8 类实体有增删改，才需要重跑 navgen；改 prop_static / 材质 / 光照 → 直接复用旧 NAV。
2. **把 flow 层单独拎出来治**：`nav_recompute_flow` 是唯一能给出具体失败原因的入口。换关链 `wheat_c2` 报错很可能不是 NAV 缺失，而是 CHECKPOINT/FINALE 标记与 flow 没接上——先用 `nav_trouble_report` 三连定位，再决定要不要重烘。
3. **用 VPKEdit 拆 lump 40**：把 navgen 塞进 BSP 的那 1.49 MB pak 条目列干净，确认无副作用后，才能放心让「复用旧 NAV」跳过引擎。

## 更正（R503，2026-12-10）
- 本文原结论「nav_max_view_distance 在 L4D2 nav 代码里不存在」**是错的**。
- 直接扫 server.dll（9,130,800 B）实测该字符串出现 2 次：一次 ConVar 名，一次帮助文本「Maximum range for precomputed nav mesh visibility (0 = default 1500 units)」。
- 教训：泄露源码不等于 L4D2 最终事实；引擎功能先扫二进制字符串。
- 详见 reports\r503_binary_forensics_and_nav_reuse.md。

