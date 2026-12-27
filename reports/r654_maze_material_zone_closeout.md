# R654 迷宫 c1/c2 材质集中度分区精修与三图全链收口

- 轮次：R654（2026-12-27）
- 范围：`maze` 类型三关（`maze_c1` 夜城、`maze_c2` 洞窟、`maze_c3` 工业）。
- 本轮目标：收口 R601 后遗留的 `maze_c1/c2` 材质集中度门禁 `mat.top3<=75%` 两条 NOT_MET，同时不改变随机布局、碰撞几何、实体与 NAV 拓扑。
- 全部数值来源：`reports/r654_maze_material_stats.json`（本报告与其同提交），原始证据保存在 `D:\L4D2_Work\_r654_work\` 下，均可在本机复核。

## 1. 起点问题与根因

R627 最终门禁中，`maze_c3` 已 23 项 PASS，但 `maze_c1/c2` 均为 22 PASS + 1 NOT_MET（`mat.top3`）：

| 地图 | 旧 top3 | 旧 dominant | 旧 distinct | 旧门禁 |
|---|---:|---:|---:|---|
| maze_c1 | 88.50% | 40.35%（`concrete/concretefloor008a`） | 20 | NOT_MET（mat.top3） |
| maze_c2 | 89.16% | 43.22%（`nature/blendrockcavewall`） | 22 | NOT_MET（mat.top3） |
| maze_c3 | 68.95% | 26.21%（`metal/metalfloor001a`） | 21 | 23 PASS |

根因不是墙或道具材质单点超标，而是两图整张地基都是一块 `5120×5640×16` 单材质刷子（`srctools` 统计的 18 块地面刷子中，其余 17 块是中央台地、楼梯等；整块地基的顶面加底面占可见面积四成以上）。该整块同时把单一地面材质推到 top1，并挤压了材质种类占比，使 top3 无法压到 75% 以下。

## 2. 代码改动（仅 `tool/make_maze_alone.py`，+75/-1）

- 在主题配置新增分区材质键：
  - `city`：`floor_west=concrete/concrete_floor_04`、`floor_east=concrete/concrete_floor_02b`、`floor_inactive=concrete/blend_sidewalk_01`、`floor_frame=concrete/blend_blacktop_02`。
  - `cave`：`floor_outer=nature/dirt_ext_01`、`floor_inactive=nature/dirt_ext_02`、`floor_frame=nature/dirt_ext_04`。
- 新增 `_floor_zone_mat(i, j)` 与 `_build_zoned_base_floor()`：按世界格决定材质，再用最大矩形贪心合并为尽量少的整块刷子；仅 `THEME in ('city','cave')` 启用，其余主题保持单块地基。所有代码均带中文注释。
- 分区设计：
  - `city`：西侧旧巷 `concrete_floor_04`、中央主街 `concretefloor008a`（保留原主路）、东侧新街 `concrete_floor_02b`、可玩轮廓内非 ACTIVE 切角 `blend_sidewalk_01`、方框外沥青背景 `blend_blacktop_02`。
  - `cave`：中央十字三格宽坑道 `dirtfloor009c`（保留原踏土）、四臂外沿 `dirt_ext_01`、切角 `dirt_ext_02`、方框外 `dirt_ext_04`。
- 不变量：分区盒顶面仍严格共面于 `z=0`、底面 `z=-16`，总面积、包围盒、实体、非地基刷子与随机数调用不变；实际门禁 `gen.solids` c1 1152→1160、c2 1487→1505（各 +8 块地基分区，c3 2775 不变）。

### 2.1 一次真实踩坑：`roaddirt03` 贴花导致泄漏

初版 `cave.floor_outer` 选用了 `nature/roaddirt03`，`maze_c2` 在 vbsp 报 `**** leaked **** Entity prop_dynamic leaked!` 且无 `.prt`，vvis 失败。检查官方 VMT 后确认该材质为 `$translucent 1 + $decal 1` 贴花材质，vbsp 不把该面当作实体封闭。最终换成官方 VPK 中存在的纯 `LightmappedGeneric` 实体土 `nature/dirt_ext_01`，隔离重编通过。该失败证据归档在 `_r654_work\aborted_nav_archive\`，未进入最终构建。

## 3. 静态几何与材质核验

用 `_r654_work\verify_geometry_r654.py` 对比 R627 旧 VMF 与最终 `out_maze_build_r2` VMF，结果见 `_r654_work\r654_geometry_verify_final.json`：

| 地图 | 地基刷子（前→后） | 俯视总面积 u² | 重叠 u² | 非地基刷子一致 | 实体签名一致 |
|---|---:|---:|---:|---|---|
| maze_c1 | 1→9 | 28,876,800 = 旧值 | 0 | 是（972 块） | 是 |
| maze_c2 | 1→19 | 28,876,800 = 旧值 | 0 | 是（1279 块） | 是 |
| maze_c3 | 1→1 | 28,876,800 = 旧值 | 0 | 是 | 原生成器输出前后字节同为 4,879,693 B / SHA256 `fe58010e...` |

说明：c3 新旧快照实体签名的差异来自 R627 归档 VMF 早于当前 HEAD（旧快照少 1 个 `game_end`，530 vs 531）；c3 未走分区分支，用 HEAD 版生成器与当前版分别生成 c3 的原始 VMF，字节与 SHA 完全一致，证明零影响。

地基俯视材质面积（`r654_geometry_verify_final.json`）：

- c1：`blend_blacktop_02` 14,131,200；`concretefloor008a` 5,505,024；`concrete_floor_02b` 3,932,160；`blend_sidewalk_01` 3,211,264；`concrete_floor_04` 2,097,152 u²。
- c2：`dirt_ext_04` 14,131,200；`dirtfloor009c` 5,308,416；`dirt_ext_01` 5,242,880；`dirt_ext_02` 4,194,304 u²。

最终 VMF 的 `tool/cli/mat.mjs` 材质审计前后对比：

| 地图 | distinct | dominant（材质） | top3 | 相邻重复率 | 门禁变化 |
|---|---:|---|---:|---:|---|
| maze_c1 | 20→23 | 40.35%→34.54%（`cinderwall02`） | 88.50%→66.78% | 4.44% | NOT_MET→PASS |
| maze_c2 | 22→24 | 43.22%→42.87%（`blendrockcavewall`） | 89.16%→69.13% | 1.80% | NOT_MET→PASS |
| maze_c3 | 21→21 | 26.21%（`metalfloor001a`） | 68.95%→68.95% | 5.27% | 不变 PASS |

c1 最终主要材质：`cinderwall02` 34.54%、`blend_blacktop_02` 18.91%、`concretewall040a` 13.32%、`concretefloor008a` 9.47%、`sewer_concretewall02a` 7.76%、`concrete_floor_02b` 5.24%、`blend_sidewalk_01` 4.27%、`concrete_floor_04` 2.81%。c2：`blendrockcavewall` 42.87%、`dirt_ext_04` 17.23%、`sewer_concretewall02b` 9.03%、`blend_dirtrubble01` 8.49%、`dirtfloor009c` 8.45%、`dirt_ext_01` 6.52%、`dirt_ext_02` 5.18%。c2 的 dominant 42.87% 距 45% 上限仅 2.13 个百分点，虽达标但余量偏紧，记入后续精修风险。

## 4. 隔离构建、NAV、全量实拍与最终门禁

### 4.1 构建

- 干净隔离游戏根：`_r653_work\iso_game_clean`；最终命令 `build_type_campaign.ps1 -Type maze -Name maze -OutDir _r654_work\out_maze_build_r2 -GameDir <iso> -Compile -Package -Force`，退出码 0，耗时 53.1 秒；日志 `_r654_work\build_maze_r654_r2.log`。
- 三关隔离复编（vbsp→vvis -fast→vrad -fast -LDR）均退出码 0，18.4 / 13.2 / 15.5 秒；vbsp 重复面/越界/未加载/泄漏均 0 命中；vvis `numportals` 6711 / 9541 / 11021（与 R627 完全相同）；vrad 并行告警 0。日志 `_r654_work\logs\stage_maze_c*\`。
- 最终产物：`maze_c1.bsp` 17,030,508 B、`maze_c2.bsp` 16,107,252 B、`maze_c3.bsp` 25,868,744 B、`maze_campaign.vpk` 93,965,238 B；逐文件 SHA256 在统计 JSON 的 `build` 节。资产部署记录材质引用 4、VMT 4/VTF 8、缺失 0。VPK 本轮未做条目内检与实机战役包加载验收（实拍走松散 BSP），记入后续核验项。

### 4.2 NAV 生成

在真实游戏运行时隔离备份并临时 hold 官方 VPK 后，用单进程无嵌套脚本 `_r654_work\r654_navgen_all.ps1` 逐图生成首个完整 NAV，子进程退出码全 0：

| 地图 | 新 NAV 字节 | areas | components | 主连通占比 | R627 areas / 字节 |
|---|---:|---:|---:|---:|---|
| maze_c1 | 242,771 | 444 | 1 | 100% | 444 / 242,761 |
| maze_c2 | 388,336 | 633 | 1 | 100% | 633 / 388,326 |
| maze_c3 | 197,727 | 464 | 1 | 100% | 464 / 197,732 |

新 NAV 字节与 R627 差在 -5～+10 B（c1 +10、c2 +10、c3 -5），区域数、连通性与区域范围一致；生成态审计 `_r654_work\navgen2\maze_c*\audit_gen.json`。首次尝试复用旧嵌套轮询脚本时曾因 `logic_auto` 重复触发形成约 16 秒一轮的生成循环，已停掉并归档到 `_r654_work\aborted_nav_archive\`；新脚本检测首个 `Generation complete!` + 新 `.nav` 落盘即杀游戏，最终三条日志均无循环。

### 4.3 实拍与运行时还原

- `_r654_work\shoot_all_r654.ps1` 对三图各 66 站 key66 全量实拍，共 198 张 PNG；三图各 340 秒左右，总耗时约 17 分钟。实拍前后正式 BSP SHA 不变。
- r526 内部判废口径（比最终门禁更严，任意单通道像素≥250 占比≤25%）：
  - c1：66 张中 65 OK / 0 黑 / 1 过曝判废（`PLAZA_A_下`，`p_any250=30.1%`），按既有机位容差 `TOLERATED_OVER1` 记录；最终门禁三通道同时≥250 口径 worst 15.08%（`PATH_TURN_u`），PASS。该机位为粉色混凝土广场俯视，与 R627 同机位观感一致。
  - c2：66 OK / 0 黑 / 0 过曝；最暗 mean 53.29，曝光 worst 0.58%。
  - c3：66 OK / 0 黑 / 0 过曝；最暗 mean 54.57，曝光 worst 7.04%。
- 实拍后恢复 8 个运行时备份文件并按 `real_game_snapshot_before.txt` 精确写回 5 个被改文件的 mtime ticks；整树快照 before/after 同为 `CF86970F...E327`（84,441 条 real_game 项，差异 0）。`console.log` 已移出游戏根归档。

### 4.4 最终门禁

`tool/gate.ps1` 对三图最终 VMF/BSP/NAV/实拍/隔离编译日志逐项门禁，结果在 `_r654_work\logs\final_gate_maze_c*.json` 与 `final_gate_r654_summary.txt`：

| 地图 | 总分 | PASS | NOT_MET | UNKNOWN | MISMATCH | INFO |
|---|---:|---:|---:|---:|---:|---:|
| maze_c1 | 100 | 23 | 0 | 0 | 0 | 1 |
| maze_c2 | 100 | 23 | 0 | 0 | 0 | 1 |
| maze_c3 | 100 | 23 | 0 | 0 | 0 | 1 |

关键项：三图 `nav` 均 1 连通域/主区 100%；门均 56.0u（5/4/6 门）；`vrad` 并行 0；`brush_luma` 零亮度面占比 3.9% / 4.5% / 5.7%（阈值≤30%）、平均亮度 120.7 / 107.3 / 114.0（阈值≥60）；`shot` 过曝/过暗全 PASS；`golden` 每图 3 个衔接点 0 mismatch；`brushAudit` 重复面 0、最大坐标 4740；`portal` 6711/9541/11021。逐项键值见统计 JSON 的 `final_gate` 节。

## 5. 本轮边界与用户反馈后的后续优先项

- 本轮只解决 maze 材质集中度与三图全链收口，没有增加机关、改武器摆放或做建筑结构升级，不宣称玩法/平衡已改善。
- 2026-12-27 用户明确反馈（已写入长期记忆与队列）：机关较少、可玩性低、平衡没搞好、maze 武器只是摆在地上、其他地图武器物资分布不合理、机关不足、现代建筑结构学习不足。
- 主代理裁定后续优先级（不逐项请示用户，质量优先）：
  1. **R655（P0）**：全图武器/弹药/医疗物资分布与玩法平衡审计，先解决 maze 武器仅摆地问题并建立可复核的分布规则与验证。
  2. **R656（P0）**：机关与可玩性升级，学习官方战役机关/节奏并至少落地一条完整可复现事件链，补足机关密度与风险收益。
  3. **R657（P1）**：现代建筑结构系统学习与图纸规则落地，优先改造 city/metro 的体块、立面、流线与真实结构逻辑。
- 待办核验：VPK 条目内检/实机战役包加载；c2 dominant 余量仅 2.13pp，后续内容增补时需复测。

## 6. 复现与证据索引

- 代码：`tool/make_maze_alone.py`。
- 统计：`reports/r654_maze_material_stats.json`。
- 构建与隔离编译：`_r654_work\out_maze_build_r2\`、`_r654_work\logs\stage_maze_c*\`。
- NAV：`_r654_work\nav\maze_c*.nav`、`_r654_work\navgen2\maze_c*\audit_gen.json`、`_r654_work\logs\navgen2_all_summary.txt`。
- 实拍：`_r654_work\shots\maze\maze_c*\key66\`（各 66 张）、`_r654_work\logs\shoot_all_r654_summary.txt`。
- 门禁：`_r654_work\logs\final_gate_maze_c*.json`、`_r654_work\logs\final_gate_r654_summary.txt`。
- 运行时隔离与恢复：`_r654_work\runtime_backup\`、`_r654_work\restore_runtime_r654.py`、`_r654_work\real_game_snapshot_before.txt` / `real_game_snapshot_after.txt`。