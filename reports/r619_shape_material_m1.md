# R619-M1 田类形状修正与材质升级批次报告

- 时间：2026-12-24 01:30（Asia/Shanghai）
- 批次目标：按“材质升级最高优先”用户指令，完成田类三关非方形轮廓修正、正式编译、NAV 对齐与离线门禁，并把旱地/水田/田埂/水面四套贴图升级到 1024。
- 证据根目录：`D:\L4D2_Work\_r619_build\wheat\`（下文简写 `<OUT>`）。

## 一、形状与布局实测结论（主代理裁定）

| 关卡 | 轮廓 | 覆盖率 | 布局统计 | 裁定理由 |
|---|---|---|---|---|
| wheat_c1 | `oval` | 79.34% | fields=3，houses=1，barns=2，wheat=410 + corn=72 | 保留 c1 原椭圆入口布局 |
| wheat_c2 | `i`（工字） | 85.98% | paddyFields=3，paddyTiers=9，rice=1301，wheatFields=0 | 同参数对比 oval 79.34%、paddyFields=3/9、rice 1018；i 形覆盖率更高、水稻更多且轮廓与 c1/c3 区分 |
| wheat_c3 | `oval` | 79.34% | fields=4，houses=2，barns=1，silos=2，wheat=162 + corn=234 + rapeseed=162，可见材质 27 种 | `wide` 同参数必现 vbsp `0xC0000005`；oval 稳定编译并恢复农舍/谷仓与 27 种材质（旧备份仅 13 种） |

- **宽幅 c3 崩溃诊断**：`D:\L4D2_Work\_r619_diag\` 下按农舍/谷仓/田埂薄板分组剔除仍复现；square/oval/tall/h/l/i 同参均 vbsp exit 0，故本批采用 `oval` 规避，未宣称根因已根治，`wide+farm` 组合冲突列为后续排查项。
- **水田/麦田互斥硬验证**：`wheat_c2.vmf` 中 `coord2map_wheat_s01` 引用 0 行、`coord2map_rice_s01` 1323 行；`wheat_c2.gen.stats.json` 的 `farm.paddyWheatCoexist=false`、`wheatFields=0`。c1/c3 为旱作，无水稻引用。
- **作物覆盖现状**：c1 为小麦+玉米，c2 为纯水稻，c3 为小麦+玉米+油菜；甘蔗已在生成器中具备图集/模型/轮作按钮，但本批量产三关未落到甘蔗，油菜/甘蔗在 c1/c3 的进一步落地列为下一材质/植被批次项。

## 二、正式重建与编译

- 命令入口：`tool/build_type_campaign.ps1 -Type wheat -Name wheat -Compile -Force -OutDir D:\L4D2_Work\_r619_build\wheat`。
- 结果：`BUILD_EXIT=0`，三关均编译+光照通过。
- `<OUT>\wheat_c1.vmf` 4,261,712 B，`wheat_c2.vmf` 4,870,413 B，`wheat_c3.vmf` 4,631,124 B。
- 首遍 vbsp 后 BSP：c1 20,953,176 B、c2 39,383,264 B、c3 22,121,864 B；再经 NAV 生成两遍对齐后的工程 BSP：c1 22,444,444 B、c2 40,874,992 B、c3 23,613,100 B。

## 三、NAV 生成与连通性

- 工具：`tool/nav_generate_map.ps1`（包装脚本 `D:\L4D2_Work\_r619_build\run_navgen_r619.ps1`，逐图串行，保证同一时刻只有一个游戏实例）。
- **实测流程问题**：首遍默认自动孤立区清理的异步 `nav_delete→nav_analyze→nav_save` 链会把 NAV 存成 0 区并触发 P0.3 落盘防呆（见 `reports/navgen_wheat_c1_20261224-005155.log`）；本批以 `-SkipOrphan` 仅做几何对齐。对齐第二遍自动执行，三关结果均 `EXIT=0`（摘要 `<OUT>\navgen_r619_summary.log`）。
- 新 NAV：c1 3,317,390 B、c2 4,378,360 B、c3 4,355,244 B。
- 连通性（`tool/r494_nav_gate.py`，输出 `<OUT>\navgate_r619.json`）：

| 图 | areas | comps | main% | outside | 门禁判据 nav.main_ratio≥0.95 |
|---|---|---|---|---|---|
| wheat_c1 | 2744 | 15 | 98.00% | 55 | PASS（r494 严口径 comps>8 未过，仅作风险提示） |
| wheat_c2 | 2996 | 13 | 99.17% | 25 | PASS（同上） |
| wheat_c3 | 3116 | 12 | 99.01% | 31 | PASS（同上） |

- 主连通率三关均 ≥98%，达到 ≥95% 硬指标；连通块 12–15 块是跳过孤立区清理的副作用，列为下轮 NAV 孤立区清理修复项。

## 四、离线门禁（`gate.ps1`，日志 `D:\L4D2_Work\_r619_build\wheat_r619_m1_build.log`）

| 图 | 分数 | 24 项统计 | 材质主导/前三/种数 | vrad 平行警告 | 零亮面占比/面均亮 | 结论 |
|---|---|---|---|---|---|---|
| wheat_c1 | 85 | 18 PASS / 2 NOT_MET / 3 UNKNOWN / 1 INFO | 19.85% / 50.87% / 24 | 0 | 25.1% / 116.6 | 门禁 100 除外项见下 |
| wheat_c2 | 85 | 18 PASS / 2 NOT_MET / 3 UNKNOWN / 1 INFO | 15.73% / 40.19% / 22 | 0 | 27.6% / 104.3 | 同上 |
| wheat_c3 | 85 | 18 PASS / 2 NOT_MET / 3 UNKNOWN / 1 INFO | 18.52% / 51.68% / 27 | 0 | 20.4% / 112.9 | c3 材质种数由 13 提升到 27，原 NOT_MET 已转 PASS |

- 三关共同 `NOT_MET`：`visual.family_ok>=5`（c1/c2 3 类、c3 4 类）与 `visual.roof_form`（c3 ridge=2/slope=1/mat=3，slope 差 1），属于农场图材质家族/屋顶形式老问题，非几何编译失败。
- 三关共同 `UNKNOWN`：`vvis.portal<=32768`（本批未单列 vvis log 文本）、`shot.overexposed<=0.25`、`shot.too_dark(mean>=40)`（尚无实拍）。
- 门禁文件：`<OUT>\gate_wheat_c{1,2,3}_r619.json`。

## 五、材质升级落地（用户最高优先项）

- 脚本：`tool/make_r618_farm_assets.py` 四个地面/水面生成函数默认 `size` 由 512 提到 1024（含中文注释）；执行 `python tool/make_r618_farm_assets.py --no-models` 成功。
- 生成物（`tool/generated/materials/coord2map/`）：
  - `farm_soil.vtf` + `_normal.vtf` 各 4,194,524 B
  - `paddy_mud.vtf` + `_normal.vtf` 各 4,194,524 B
  - `paddy_levee.vtf` + `_normal.vtf` 各 4,194,524 B
  - `paddy_water.vtf` + `_normal.vtf` 各 4,194,524 B
- 清单（`tool/generated/farm/preview/r618_farm_assets_manifest.json`）：`size=1024x1024`；MD5 分别为 farm_soil `12EEEFB04EB9F684332DCBD1E9248330`、paddy_mud `D09A28404B328483C94D6C406828DB46`、paddy_levee `B03F355A72B99AC36D59FE6B71BA862D`、paddy_water `ED2262D98354521C3A6C6001B2648903`；金色小麦图集不透明像素平均 RGB `(207.0, 161.1, 62.2)`、`golden_ok=True`。
- 同步：三关 `<OUT>\wheat_c{1,2,3}.assets\materials\coord2map\` 与游戏 loose `left4dead2\materials\coord2map\` 均已替换为 4,194,524 B 的 1024 VTF；作物 VMT/VTF 同步至三关 assets 的 `models\props_foliage`。VTF 被 `.gitignore` 排除，按既有口径只入本地生成目录/游戏/资产包，不入 git。
- 预览目检（Read 图片）：`atlas_wheat_golden_preview.jpg` 麦穗金黄、透明背景干净；`tile_paddy_water_2x2.jpg` 青绿水面波纹周期自然无接缝；地表/其余作物预览已在生成目录。
- **尚未做**：新材质游戏内实拍与曝光判读（`shot.overexposed/shot.too_dark` 仍 UNKNOWN），需下轮启动游戏用 `capture-game.ps1` 与机位链补齐，不能以离线预览冒充实拍。

## 六、路线与优先级同步

- `reports/r617_refinement_plan_all_types.md` 已写入 2026-12-24 用户指令：材质升级整体提前为跨类型最高优先，M-P0 田类→M-P0 城市→M-P1 海岛→M-P1 地铁→M-P2 迷宫/桥类；原“先形状后材质”排期作废。
- `docs/roadmap.md` R619 段落已更新为田类椭圆/工字/椭圆与材质优先裁定。
- 下一批顺序（主代理排定）：① 田类新材质实拍与曝光判读；② 田类甘蔗/油菜轮作落地与农场材质家族/屋顶形式收口；③ 恢复 NAV 孤立区清理修复；④ 转 M-P0 城市三关材质审计；⑤ 推进 R620 地铁非矩形壳、海岛灯塔实拍、迷宫/桥类形状。

## 七、本地提交

- 仅提交本轮明确文件：`tool/build_type_campaign.ps1`、`tool/make_r618_farm_assets.py`、`reports/r617_refinement_plan_all_types.md`、`docs/roadmap.md`、本报告；不推送远端。