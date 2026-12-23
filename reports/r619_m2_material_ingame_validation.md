# R619-M2 田类升级材质游戏内实拍验证报告

- 时间：2026-12-24 02:47（Asia/Shanghai）
- 目标：补上 R619-M1 遗留的“新 1024 材质与作物模型尚无游戏内实拍”缺口，用真实游戏画面检查金色小麦、水田水稻、玉米、油菜的材质与曝光，并修正发现的问题。
- 用户要求：材质升级为跨类型最高优先；质量优先；只在本机 Windows 执行、本地提交不推送、代码全中文注释、不中途请示。
- 主代理裁定：实拍暴露的作物贴图上下颠倒属于材质/模型绑定错误，必须当场修掉再复拍，不允许以“离线图集正确”充当合格。

## 一、实拍方法（为什么不直接套 36 机位）

- 机位生成脚本：`D:\L4D2_Work\_r619_shoot\pick_farm_cams.py`（临时证据脚本，不作为仓库工具交付）。
  1. 从 VMF 提取目标作物模型（`coord2map_rice_s01`、`coord2map_wheat_s01`、`coord2map_corn_s01`、`coord2map_rapeseed_s01`）的 `origin`；
  2. 按 700u XY 网格计数找最密田块，机位 XY 放该格质心、Z 取作物根 z 与最近 NAV 地面较大值；
  3. 相机由地图内 `point_viewcontrol_multiplayer` 定时链控制，经 `tool/lightprobe/mk_chain36.py --markers --no-disable` 注入临时 `sgmb_wheat_c*` BSP，再由 `tool/lightprobe/r526_shoot36.ps1 -UseMarker` 抓图；全程未对玩家执行 `setpos`。
- 机位高度：R619-M1 首轮 NAV 6 站按人眼高 64u 拍摄时，稻/麦密到镜头贴叶（整屏叶片）且水田抬高台地把镜头夹进田面与水层之间；改用“田块最密格质心 + 田面上方 220u”的材质专拍机位，六向视角可完整看到田面、花冠/稻穗、远景建筑。正式 216 张 QA 机位仍须另按流程补齐，本报告不把它冒充 36 站全量验收。
- 每关 2 站 × 6 向（前/左/后/右/上/下）= 12 张，三关共 36 张最终有效 PNG，证据目录：
  - c1：`D:\L4D2_Work\_r619_shoot\c1\`（`run_material_v2.json`，12 张）
  - c2：`D:\L4D2_Work\_r619_shoot\c2\`（`run_material_v2.json`，12 张）
  - c3：`D:\L4D2_Work\_r619_shoot\c3\`（`run_material_v2.json`，12 张）
  - 机位文件：`D:\L4D2_Work\_r619_shoot\plan_wheat_c{1,2,3}_r619.json`
- 游戏内启动均 `-novid`、同一时刻只有单个游戏实例；拍摄结束立即关闭进程。临时 `sgmb_wheat_*` 地图与拼板预览已全部送回收站，Steam 目录不留本轮注入图；`console.log` 启动前核对无致命错误（仅有既有 `Invalid counterterrorist spawnpoint` 提示，不影响进图）。当前活动临时图片数 486 张（口径：`D:\L4D2_Work\_r6*` 与根目录临时图），低于 500 上限。

## 二、实测发现并修复的两个材质问题

### 2.1 作物图集上下颠倒（严重，已修）

- 首轮实拍（修正前，废片已进回收站不列为证据）：c3 油菜田在平视/俯视下整片呈绿色叶片，仅镜头正下方极小范围露出黄色花团；对照 VTF 解码图 `atlas_rapeseed_preview.jpg` 为“顶部黄色花冠、下部绿叶”，且游戏内 VTF 首帧解码方向与源图一致，定位为 SMD UV 的 V 轴方向与引擎采样相反。
- 根因位置：`tool/make_r618_farm_assets.py::_build_smd` 原来把根部（z=0）配 `v1`、顶部（z=h）配 `v0`，引擎按“v=0 采样贴图底边”渲染，导致整株颠倒。小麦是“麦穗朝地、茎秆朝天”，水稻“稻穗被压到根部”，油菜“花冠埋地、绿叶盖顶”。
- 修复（全部代码带中文注释）：改为根部 `v0`、顶部 `v1`：
  - `for tri in ([(p0, u0, v0), (p1, u1, v0), (p2, u1, v1)], [(p0, u0, v0), (p2, u1, v1), (p3, u0, v1)])`
- 执行 `python tool/make_r618_farm_assets.py --force` 重建 5 种作物模型（wheat 288 三角面、rice 150、corn 96、rapeseed 150、sugarcane 96）与全部 VMT/VTF，并同步到 repo 材质目录、`tool/generated/` 与游戏 loose 目录。
- 复拍验证：油菜田恢复为连绵金黄小花冠，俯视可见花冠下方的绿色茎叶；水稻顶部出现金绿色稻穗，俯视可见稻穗间的水面反光；小麦顶部麦穗清晰；玉米宽叶上方露出雄穗。

### 2.2 金色小麦/油菜高光溢出（已修）

- 首轮 UV 修正后（染色仍为旧值）实拍：小麦俯拍 `pany250=36%` 判 OVEREXPOSED；油菜花冠朝上后俯拍 `pany250=45%` 判 OVEREXPOSED；平视画面偏荧光黄。
- 原因：旧 `$color2` 小麦 `[1.08 1.00 0.84]`、油菜 `[1.00 0.98 0.90]`，超过 1.0 的染色在晨光下把高光推过 250。
- 调整（仅降染色，不改变已验收图集内容与颜色基调，中文注释写入脚本）：
  - 小麦 `$color2` → `[0.88 0.82 0.68]`（仍远亮于旧版把麦穗压成深褐的 `[0.46 0.42 0.31]`）
  - 油菜 `$color2` → `[0.82 0.78 0.64]`
- 复拍结果（capture 脚本保守口径 `pany250` 最大占比）：c1 22%（F1_d）、c2 7%（F1_d/F2_d）、c3 24%（F2_d），全部 ≤25% 阈值；三关 36 张全部判 `ok`（0 暗片、0 过曝、0 污染、0 黑屏）。

## 三、最终实拍画面判读（主代理已逐张拼板目检）

| 关卡 | 机位目标 | 实拍观感（亲眼看图结论） | 证据 |
|---|---|---|---|
| wheat_c1 | 金色小麦最密田块 + 玉米最密田块 | 小麦整片呈饱和金橙色，穗头竖直、层次清楚；玉米出现宽大绿叶与金褐色雄穗，且与小麦混植形成高低两层，近景材质细节可见；俯视 F1_d 最亮但仍未判过曝 | `c1\run_material_v2.json` 12 张 |
| wheat_c2 | 两片水稻梯田（水田模式） | 水田为垫高台地，远处可看到农舍/谷仓/筒仓与田块边界；水稻呈黄绿相间、穗头在顶部；俯视时稻株间隙能看到青绿水面反光。不足：220u 俯拍时水面仍被茂密稻株遮住大半，低机位或行距留白可再加强“水田”第一眼识别 | `c2\run_material_v2.json` 12 张 |
| wheat_c3 | 金色小麦田 + 油菜田 | 小麦为暖金/琥珀色、麦穗成束并有明暗层次，不再荧光；油菜为密集金黄色花冠、俯视花下见绿叶，观感接近真实油菜花田；两片田与农舍、谷仓、筒仓背景关系正常 | `c3\run_material_v2.json` 12 张 |

## 四、更新后的离线门禁（带最终实拍）

- 命令：`tool/gate.ps1 -Vmf <wheat_cN.vmf> -Nav <...nav> -Bsp <...bsp> -VbspLog <build.log> -VradLog <build.log> -Shots D:\L4D2_Work\_r619_shoot\cN -Json <...gate_wheat_cN_r619_v2.json>`
- 结果文件：`D:\L4D2_Work\_r619_build\wheat\gate_wheat_c{1,2,3}_r619_v2.json`。

| 图 | 分数 | 24 项统计 | shot.overexposed 最差值 | shot.too_dark 最暗 mean | 其余 UNKNOWN / NOT_MET |
|---|---|---|---|---|---|
| wheat_c1 | 100 | 20 PASS / 2 NOT_MET / 1 UNKNOWN / 1 INFO | 0.98%（F2_r） | 82.36（F2_d，0 暗片） | UNKNOWN: vvis.portal；NOT_MET: visual.family_ok(3类)、visual.roof_form(ridge1/slope1/mat2) |
| wheat_c2 | 100 | 20 PASS / 2 NOT_MET / 1 UNKNOWN / 1 INFO | 0.01%（F2_r） | 92.73（F1_d，0 暗片） | 同上，family 3 类，roof ridge1/slope1/mat1 |
| wheat_c3 | 100 | 20 PASS / 2 NOT_MET / 1 UNKNOWN / 1 INFO | 0.76%（F2_b） | 63.76（F2_u，0 暗片） | family 4 类，roof ridge2/slope1/mat3 |

- 与 R619-M1 的 85 分相比，`shot.overexposed` 与 `shot.too_dark` 由 UNKNOWN 转 PASS，三关质量分升至 100；材质主导/前三/种数、NAV 主连通率、vrad 平行警告、零亮面占比等指标与 M1 一致（见 `reports/r619_shape_material_m1.md`）。
- 仍未关闭项（不得冒充通过）：
  1. `vvis.portal<=32768` 仍 UNKNOWN（本轮未生成/解析 vvis 日志）；
  2. `visual.family_ok>=5` 与 `visual.roof_form` 仍 NOT_MET（农场图材质家族与屋顶坡面形式老问题）；
  3. NAV 连通块 12–15 块仍超 r494 严口径（`nav.main_ratio` 硬判仍 PASS）；
  4. 本批为偏材质取景的 12 张/关，不是 216 张全量实拍；Q6 全量回归与海岛/城市/地铁/迷宫/桥类材质批次尚未完成；
  5. 甘蔗图集/模型已随 UV 修复重建，但三关正式布局仍未放入甘蔗，属作物轮作后续项。

## 五、同步修改与本地提交

- 代码：`tool/make_r618_farm_assets.py`（UV 修正、小麦/油菜染色收敛，中文注释）；`tool/mk_plan_nav.py`（`_r526/navtool` 被清理后自动回退仓库 `nav_parser.py`，恢复机位计划生成能力）。
- 文档：本报告与 `docs/roadmap.md` R619-M2 条目；`D:\L4D2_Work\autopilot\STATE.md`、`QUEUE.md` 同步更新。
- 本地提交：单独提交上述明确文件（R619-M2），不 push；VTF/模型二进制由 `.gitignore` 排除，继续只存生成目录/游戏 loose/资产目录，不入 git。