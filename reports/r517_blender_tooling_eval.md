# Blender 工具链只读评估（裁定 35）

> 范围：只读核查，**未安装任何插件、未 clone 到实盘、未启动 Blender 装东西**。所有结论只取三档：**可用 / 不可用 / 待实测**。
> 本地基线（我本人核过，非二手）：Blender **5.3.1** release，build 2026-12-08，hash `6dba84d904e6`（证据 `tool\blender\version.log`）；`blender -b` headless 探针退出码 0、日志含 `PROBE_DONE_OK`；内置模块 13 个，`io_scene_valvesource` / `sourceops` 均 `ModuleNotFoundError`（证据 `tool\blender\probe_headless.log`）；Blender 路径 `D:\SteamLibrary\steamapps\common\Blender\blender.exe`；`5.3\scripts\` 下只有 `addons_core`（**无 addons 目录**），`5.3\extensions\system\` 只有 readme.txt；用户侧 `%APPDATA%\Blender Foundation\Blender\` 只有 4.4 / 5.1 / 5.2（**无 5.3**，且这三个目录里只有 `dsh_blender_bridge.py`）；`studiomdl.exe` 在位。
> 我方基线：`tool\blender\r517_smd_writer.py`（纯 Python 手写 SMD v1，单骨 root、weight 1.0）+ `tool\blender\r517_veg_writer.py`（已能写 `$bodygroup` + `$lod 40 { replacemodel … }`，经探针验证本编译器接受）。全仓库 grep `$collisionmodel` / `$concave` / `$phy` **0 命中**。

## 一、结论先行

1. **94 技能包不值得为它破例**。它是纯 Markdown 提示词（94 条），执行链路强依赖运行中的 Blender + `blender-mcp` 的 9876 端口 + `uvx`；`docs/BLENDER_MCP_SETUP.md` 前提只写 "Blender 3.0+"，**对 5.3 无任何兼容陈述**。更要紧的是它**没有 Source 适配层**：export-pipeline 只认 FBX/GLTF/OBJ/USD/Alembic，无 SMD/DMX/VTA/QC、无 `$model`/`$bodygroup`/`$lod`、无 `.phy`、无 inch 单位。
2. **没有找到任何一个"Blender 5.3 兼容 + headless 可用"的 Source 导出方案**。两个主流 Source 插件都停在"4.x 有证据、5.x 无证据"：Blender Source Tools 的 `bl_info` 下限是 `blender: (4,1,0)`，且 5.0 已有导入/导出崩溃报告；SourceOps 连 5.x 提及都没有。**本轮不提交解禁申请**（详见第六节）。
3. 唯一值得进试用名单的是 **srctools**（纯 Python、MIT，`srctools.smd` 可 `Mesh.blank → Triangle → export` 直接吐单骨 SMD）。它**根本不碰 Blender 插件层**，替换的只是我们"写 SMD 文本"这一步，QC 与 studiomdl 调用仍是我们自己的代码。

## 二、A · 94 技能包只读评估

**来源已证实**：GitHub `arjun988/blender-skills`（MIT，`version.json` 记 v1.3.0 / 2026-07-10 / skills=94；README 与 SKILLS_GUIDE 自称 95，属文档计数漂移）。`.claude/skills/` 为主、`.cursor/skills/` 为镜像。规范原文全部取自 raw.githubusercontent.com，本机盘上无副本（全盘检索 0 命中）。

**能拿走的（可落成参数/检查项，但都在"通用资产常识层"）**

| 规范 | 原文要点（摘） | 对我们的落点 |
|---|---|---|
| LOD 比例 | LOD0 100%；LOD1 40–60%；LOD2 15–30%；LOD3 5–10%；分类型：Hero 100/50/25/10、Standard 100/40/20/8、Tree 100/45/20/impostor（`lod-pipeline/references/lod-budgets.md`） | 可作未来 `$lod` 多级减面比例表；**距离口径不可用**——它给的是米距/屏幕占比，Source 的 `$lod <distance>` 是 inch |
| 碰撞选型 | 箱=1 box；椅=座面 box+4 腿；杆/角色=capsule；楼梯=逐级 box 或斜坡；车=3–8 凸块；门=薄 box；凸包须 watertight、略小于渲染网格、原点对齐（`collision-proxy/references/collider-recipes.md`） | 可作将来碰撞代理查表（杆→capsule、门→薄 box）；**命名不可用**——它只给 UE 的 `UCX_`、Unity/Godot 的 `COL_`，没有 Source 的 `$collisionmodel` / 独立 `.phy` SMD |
| 导出前检查 | 已知尺寸复核（门=2m）、pivot 落地、无反向黑面、材质槽一致、各 LOD 材质槽一致、无 loose 几何/非流形/重复顶点（`qa-review/references/qa-verdict-template.md`、`references/validation-checklist.md`） | **可直接转检查项**（改成 unit 口径：门 108u、站立高 72u） |
| 道具预算 | Hero <2m 2k–8k tris；Standard 2–8m 500–2k；Background >8m 100–500；写实树 5k–15k、风格化树 200–2000（`prop-artist/references/prop-tiers.md`、`references/polycount-budgets.md`） | 可作我们街具/植被的三角预算档位 |
| 程序化 | 必须暴露 `seed/scale/roughness/density`，复现检查用 seed=0/42/9999，并测参数 min/max 边界（`procedural-modeling/SKILL.md`） | 与 `r517_smd_writer.make_rng(seed)` 同思路，可加"三档种子复现"到自检 |

**拿不到的（正好全在我们的目标链路上）**：SMD/DMX/VTA/QC 一个都没有；`$model`/`$bodygroup`/`$lod` 链没有；Source 碰撞命名与 `.phy` 导出没有；inch 单位没有（全篇公制米）；QA 的视觉评审依赖 MCP `get_viewport_screenshot`，我们 headless 无视口，该环节**不可用**。

**编排**：`blender-director` 是七步固定序列（ANALYZE→PLAN→BRIEF→DELEGATE→EXECUTE→VALIDATE→DELIVER），状态靠一份 Production Brief 文本 + 三份共享 references 传递，无代码状态机，全部动作走 MCP。**不可移植**，只作"先定预算再动手、分阶段门控"的流程参考。

**判定**：对"程序化低模 + SMD/QC 导出"**没有增量**（增量在通用常识层，且已有更权威的 VDC 可读）。**不建议为它装 MCP**。

## 三、候选总表（同 `r517_blender_candidates.csv`，此处精简）

| 候选 | 输出 SMD+QC | headless | 5.3 证据 | 许可证 | 能替代我们哪一步 | 建议 |
|---|---|---|---|---|---|---|
| **srctools 2.6.1** | 只 SMD（无 qc 模块） | **可用**（纯 Python，pip，无 bpy） | 不适用（非 Blender 插件） | MIT | 写 SMD | **试用** |
| io_scene_valvesource 3.4.3 | SMD/VTA/DMX，**不生成 QC** | 待实测 | **无**；`bl_info` 4.1.0；5.0 有崩溃 | GPL-2.0-or-later | 写 SMD | 不用 |
| SourceOps 0.7.7 | **SMD+完整 QC+调 studiomdl** | 待实测 | **无**（连 5.x 提及都没有） | GPL-3.0 | SMD+QC+编译三步 | 不用（只当 QC 字段参照表） |
| SourceIO 6.1 | SMD/DMX+QC+VMT/VTF+内置 studiomdl | 待实测（节点图，无 CLI 文档） | **无**；需 4.5 LTS+ | MIT | 理论上三件套 | 不用（第二观察位） |
| LOD-Generator-Source-SDK | 给已有 MDL 加 LOD | 不可用（tkinter 主流程） | 无（要求 4.x） | MIT | 都不替（仅架构参考） | 不用 |
| QC Gen 0.4.2.6 | 仅 GUI 生成 .qc | 不可用 | 不适用 | 未证实 | QC | 不用 |
| studiomdl（Valve 官方） | — | **可用** | 随游戏 | Valve 专有 | 编译（**已在用，基线**） | 用（现状） |
| studiomdl++（Hammer++ 8872） | — | 可用（CLI 兼容） | 工具页列 L4D2 | Freeware | 编译（增强） | 待实测 |
| Crowbar 0.74 | 反编译 MDL→QC+SMD | 不可用（纯 GUI） | 不适用 | 未证实 | 都不替（可反查官方 QC 写法） | 不用 |
| Crowbar-Command-Line（UltraTechX） | 反编译 | 可用（fork 目标即 CLI） | 未证实 | 未证实 | 反编译校验 | 待实测 |
| ValveSMD / ValveMDL | SMD 解析 / mdl 序列化 | 可用（库） | 不适用 | GPLv3 / 未证实 | SMD 校验（**不替写出**） | ValveSMD 待实测；ValveMDL 不可用（只覆盖 v44–48） |
| 94 技能包 | 无 | 不可用（依赖 MCP 端口） | 无（文档只写 3.0+） | MIT | 都不替 | 不用 |

## 四、单位换算（写死，不再讨论）

- **Source**：1 unit = 1 inch = 2.54 cm = **0.0254 m**。
- **Blender**：默认 1 BU = 1 m（`scene.unit_settings.scale_length = 1.0`）。
- 换算：**1 unit = 0.0254 BU**；反查 **1 BU = 39.3701 units**。
- 我们的现状：writer 全程在 **Source unit 数值空间**里算（`$lod 40` 就是 40 inch 切换距离；测试立方体 `--side 32` 就是 32 inch = 81.28 cm），**没有任何换算层**。这是自洽的，不引入插件就没有换算风险。
- 插件实测口径（源码直读，不是猜）：
  - **Blender Source Tools**：`import_smd.py` 用 `Matrix.Translation(Vector(trfm["position"]))` 直写、导出侧烘完变换直写坐标；`import_smd.py / export_smd.py / utils.py / GUI.py` 全文件 grep `0.0254` / `2.54` **0 命中** → 它**假设 1 BU = 1 unit（inch）**，不做米→英寸换算。若在公制场景里建模（1 BU = 1 m），产物会大 **39.37 倍**。
  - **SourceOps**：`types/model_export/smd.py` 直接 `vertex.co[0:3]` 写坐标，同样无 `0.0254`；另有 QC 级 `$scale`（FloatProperty，默认 1.0，原文说明"不作用于 $origin 与 attachments"）→ **也不自动换算**，只能事后用 `$scale 0.0254` 这类手段补救，且会连带影响碰撞与 attachment，属高风险补救。
  - **SourceIO / srctools**：未读源码证实，标"未证实"。
- **纪律**：任何把 Blender 接进流水线的方案，必须在**进入 SMD 写盘前**统一到 inch 空间，二选一：① 建模时按 1 BU = 1 inch（`scale_length = 0.0254`）；② 导出前乘 0.0254。**不许两处都改**（会得到 1/39.37 的二次错误）。

## 五、逐能力对照：谁替代 `r517_smd_writer.py` 的哪一步

| 能力 | 我们现状 | 谁能替 |
|---|---|---|
| 写 SMD v1（单骨、weight 1.0、逐三角材质名） | 自研，已通编译 | srctools（库级）、BleST/SourceOps（插件级，5.3 未证实） |
| QC：`$modelname/$staticprop/$surfaceprop/$cdmaterials/$bodygroup/$sequence` | 自研 | SourceOps（GUI 生成，5.3 未证实）；其余都不生成 |
| QC：`$lod 40 { replacemodel }` | **veg_writer 已做通** | 无任何候选作者此块（BleST/SourceOps 都不写 `$lod`） |
| QC：`$collisionmodel/$concave/$mass` + `.phy` SMD | **完全缺失（全仓库 0 命中）** | 只有 SourceOps 有 UI 路径；**它是我们真缺的那块**，但不能在 5.3 用 |
| VMT/VTF 图集 | 自研（`make_atlas` → VMT/VTF） | SourceIO 能做，但需 4.5+ 且走节点图 |
| 调 studiomdl | 自研 subprocess（`-nop4 -verbose -game`） | 无需替换；可选 studiomdl++ |
| SMD 格式自检 | 无 | ValveSMD（Python 解析，GPLv3）可当校验器 |

**判断**：插件能替的都是我们已经做通的部分；我们真正缺的 `$collisionmodel` + `.phy`，恰好只有 SourceOps 有现成实现，而它在 5.3 无证据。所以"装插件"的收益结构是**补不上最痛的洞，却要引入版本风险**。

## 六、解禁申请：**本轮不提交**

按裁定 35 的触发条件（"真找到 5.3 兼容且 headless 可用的方案"）逐条核对，**没有候选同时满足**：

- 5.3 兼容：0 个候选有正面证据（BleST 只有 4.1+，且 5.0 已崩；SourceOps 无；SourceIO 只到 4.5 LTS；srctools 与 Blender 无关）。
- headless：srctools / ValveSMD / studiomdl(++) / Crowbar CLI fork 具备；三个 Blender 插件全部"待实测"（它们都是 operator + GUI 面板，无 `blender -b -P` 文档）。

**若日后要解禁，建议只放开 pip 层、不放开 Blender 插件层**（这份清单也只是建议，等你批）：
1. `srctools`（MIT）——只用于"写 SMD"和"读 SMD 自检"，不接管 QC；
2. `ValveSMD`（GPLv3，注意传染性只影响我们分发方式，不影响内部工具）——SMD 语法校验；
3. 可选 `studiomdl++`（Freeware drop-in）——编译增强，需本机实测与本机 `-nop4 -verbose` 调用链是否冲突。

**明确不批的**：BleST / SourceOps / SourceIO（5.3 无证据）、任何 MCP 端口方案（94 技能包那条链）。

## 七、待实测清单（都在本机、都不需要装插件）

1. 用 `studiomdl -game <L4D2> -nop4` 手工编一个**带 `$collisionmodel`** 的静态道具 QC，量它能不能吃 `$concave` 与我们手写的 `.phy` SMD——这是补最痛缺口的低成本验证。**跑前先读 console.log 确认无报错再键控。**
2. 尺寸闭环：把现有 `r517_cube`（side 32u）在引擎里量出来应等于 81.28 cm；再反推 1u 的实际厘米数是否与 2.54 一致（现成资产即可，不需要新插件）。
3. 若要试 srctools：只写一个 32u 立方体 + 与自研 writer 输出逐字节 diff（先比 SMD 头、`nodes/skeleton` 段、UV 保留小数位），diff 一致才谈替换。
4. `studiomdl++` 与本机 studiomdl 对同一 QC 的产物差异（mdl 字节数、警告条数）。

## 八、未证实 / 未解析（不许当结论）

- BleST：无 GitHub Releases 页，3.4.3 只由官网 steamreview.org 分发（该站 SSL 证书异常）；headless 调用无官方文档；5.3 零证据。
- SourceOps：4.3/4.4/4.5 无逐版本证据；VMF 功能在 4.x 因 `face_maps` 移除而坏（issue #92 仍 open）。
- SourceIO：6.1 "需 4.5 LTS+" 来自发布转述页，非上游 release note 原文；节点图能否在 background 模式实例化**未证实**。
- srctools：`srctools.smd` 的 SMD 头版本号与轴向约定**未读源码证实**。
- 许可证"未证实"的几项：Crowbar（LICENSE.txt 未读到全文，VDC 标 Freeware）、UltraTechX fork、QC Gen、StudioMDL-CE、MDLForge、survivors_converter 的机制。
- `SourceModelTool` 在 GitHub / VDC / AlliedModders / GameBanana 均未检出 → 记为**未证实（疑记忆误差）**。
- 社区"批量编译静态道具"管线：检索后**未发现**现成方案，通行做法仍是逐模型 `bat` 或 Crowbar 手动。
