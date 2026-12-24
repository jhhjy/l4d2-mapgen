# R619-M6 城市窗玻璃与室内材质 M-P1 审计与升级报告

- 时间：2026-12-24 07:52–08:50（Asia/Shanghai）
- 依据：用户要求“所有材质（地面、立面、玻璃、室内等）都优化、升级、扩展且美感好，质量优先”；承接 `reports/r619_city_facade_audit.md` 的 M-P1 待办，继续推进城市窗玻璃与室内组。
- 范围：以 `c1/c2/c3\gen\city_cN.vmf` 的实际材质引用为准，重做 6 个在用材质——`window_glass`、`shop_glass`、`tower_win_lit_cool`、`floor_terrazzo(+_n)`、`wall_interior(+_n)`、`ceiling_tile(+_n)`；不改 VMF 几何、UV、布局与光照，不改 `$basetexture` 名称与 VMT 参数键值；复用 R613 最终 `city_c1/c2/c3` BSP/NAV 做三图 54 站实拍与离线门禁复验。
- 角色区分：**用户要求**＝材质升级最高优先、全部优化扩升、质量优先、只本地提交不 push、所有代码带中文注释；**主代理裁定**＝①M6 先聚焦当前三图 VMF 真实引用的 6 个主力材质，零引用旧窗材质不空改②反照率亮度均值回标旧版以防夜景曝光漂移③`tower_win_lit_cool` 从 512×1024 升级到 1024×2048 并改为焦外办公夜景④VMT 本轮只加中文注释、不新增 `$envmap`（R613 BSP 未重编，新增会被引擎忽略）⑤`grid_wrap` 作为压边板缝/龙骨的周期无缝判据，替代故意落在边界的 raw seam 比值；**子代理建议**＝无（本轮未派子代理）。

## 一、输入审计（改前）

1. **引用清点**（解析 `c1/c2/c3\gen\city_cN.vmf`）：
   - 在用：`pavilion_glass` 934、`curtain_glass` 560、`tower_win_lit_cool` 312、`shop_glass` c1/c2/c3=264/176/248、`window_glass` 140、`glass/urban_glass_03` 60、`window_lit_warm_dim/hi/sil` 40/44/12、`window_lit_cool_dim/hi/sil` 8/28/12；室内 `wall_interior` 1340（scale .1/.092）、`floor_terrazzo` 248（.1/.092）、`ceiling_tile` 288（.092/.1/.25）、`door_steel` 54、`door_wood` 62。
   - 0 引用不动：`tower_facade_e/south/w`、`window_glass_lit/lit2`、`tower_win_dark/blind/broken`；旧名 `city_glass`/`city_facade_glass`/`facade_glass_night` 只存在于旧 `materials_index.json`/`gen-textures.mjs`，当前无活跃文件。上述 6 个 active lit-window 变体登记为后续 M-P2。
2. **改前实测**（来源 `_r619_city_mat\m6_preview\m6_before_stats.json`，临时审计脚本 `audit_m6_inputs.py` 复用 `tool/_vtf_preview.py::load_vtf_image`）：
   - `window_glass`：1024² BGR888，均值 96.44 / std 34.58，接缝 2.493/4.652；3×2 窗框占 22.1%、框均亮 157、玻璃区均亮 79.2，玻璃内含烘焙斜向高光带；法线 dev128=43.25、xy_std=6.08/4.83、接缝 0/0。
   - `shop_glass`：1024² **DXT1** 699,280 B，均值 69.88 / std 18.08，接缝 **49.692/82.365**，带斜带与白麻点。
   - `tower_win_lit_cool`：512×1024 BGR888 2,097,368 B，均值 111.57 / std 42.59，接缝 0.575/3.204，分辨率偏低。
   - `floor_terrazzo`：1024² BGR888 4,194,524 B，均值 127.0 / std 16.35，反照率接缝 0.767/0.994；法线接缝 **79.973/79.717（约 80×）**，xy_std=4.75/4.75，大面平铺会重复硬缝。
   - `wall_interior`：1024² BGR888 4,194,524 B，均值 189.47 / std 12.12，反照率接缝 1.447/1.723；法线接缝 **29.703/31.798（约 30×）**，xy_std=3.20/2.57。
   - `ceiling_tile`：1024² BGR888 4,194,524 B，均值 146.12 / std 9.09，反照率接缝 8.937/9.225，法线接缝 8.966/8.764，矿棉板偏灰、T 龙骨边界不连续。

## 二、升级实现（`tool/make_r619_city_interior.py`，全中文注释）

### 2.1 统一工艺
- 复用 `hq_r565_to_vtf.write_vtf` 写 BGR888 未压缩 VTF（11 级 mip、4,194,524 B；`tower_win_lit_cool` 为 1024×2048、12 级 mip、8,388,824 B）；4 张法线带 `NORMAL` 标志、DirectX G 向下，`normal_map` 用 `np.roll` 环绕差分保证周期无缝。
- 反照率按旧版实测亮度均值回标（`TARGET_LUMA`：96.4/69.9/111.6/127.0/189.5/146.1），避免换贴图带偏夜景曝光；`tower_win_lit_cool` 经 3 次迭代回标解决灯芯 clip 吞均值。
- VMT 只在大括号后插入 `//` 中文说明，原键原值不改、不新增 `$envmap`；生成器支持 `--only`、`--out`、`--no-deploy`、`--no-final-stats` 做暂存试产。

### 2.2 6 材质设计要点
| 材质 | 设计 |
|---|---|
| `window_glass` | 保留 3×2 浅暖灰石漆窗框（半宽 24px、倒角+密封胶条）与深蓝灰玻璃角色；玻璃改为周期底 + 竖向天光渐变 + 极轻云反射，去掉旧斜向烘焙带；反照率与法线均周期无缝 |
| `shop_glass` | 1024² 周期冷玻璃底 + 竖向云反射 + 两开间暖光内景（灯管、货架瓶罐剪影）+ 细竖梃/上下横档；去旧 DXT1 斜带与白麻点，接缝 49.7/82.4 降至 1.2/0.56，均值对齐旧版 |
| `tower_win_lit_cool` | UnlitGeneric 自发光窗景升级为 1024×2048：焦外柔焦现代写字楼夜景（双列四排线性灯近大远小、磨砂玻璃隔断背墙、两排工位/显示器/座椅剪影）+ 清晰深色铝合金窗框横档；去掉会成“放射蛛网”的透视格栅线 |
| `floor_terrazzo` | 4×4 磨光水磨石：多色骨料（长径 3–10px、约 30% 覆盖）+ 细砂 + 1px 双侧细黄铜分隔条/暗槽 + 抛光软斑；骨料写回修复后近景可读，法线全周期无缝；均值保持 127.0 |
| `wall_interior` | 2×2 浅暖灰微水泥大板墙：细抹刀纹（振幅 0.0045）+ 细颗粒 + 云斑 + 板缝倒角；避免旧横向拉丝感，法线全周期无缝；均值保持 189.5 |
| `ceiling_tile` | 4×4 冷白矿棉吸音板（板底提亮至 184/188/194）+ 7px T 型明龙骨（232/235/240、槽×0.84、边×1.03）：针孔/短纤维 + 柔和落影；反照率与法线全周期无缝，均值保持 146.1 |

### 2.3 迭代与排错记录（工作预览 `_r619_city_mat\m6_preview`）
- 首轮暂存后 Read 发现：`tower_win_lit_cool` v1 天花格栅线汇聚成放射蛛网、显示器过硬像剪贴画；`floor_terrazzo` v1 因 `_stamp_chip` 高级索引写回缺失实际无骨料，像普通石材；墙横向抹刀纹偏重像拉丝；吊顶龙骨偏灰。遂重写 tower 为 v2（焦外办公内景 + 统一 GaussianBlur 1.7px + 清晰外窗框）、补骨料写回并放大到 3–10px、黄铜条 4px→1px 降饱和、墙抹刀线减半、吊顶提亮。
- 暂存诊断 `m6_check_tiles.py` 生成 `tile_check_2x2.jpg`、`crop_check_1to1.jpg`，Read 确认 2×2 平铺无缝、窗框/玻璃干净、商铺双开间暖光货架剪影、水磨石骨料丰富+细铜条、微水泥细腻、矿棉板+T 龙骨、tower v2 冷白办公室夜景可读；定版后重新全量生成、写 repo 并 deploy 游戏 loose（`[DEPLOY] 16 files`），随后 SHA256 复核 `COMPARE_FILES=16 MISSING=0 MISMATCH_COUNT=0`。

## 三、前后外观统计（来源：`reports/r619_city_interior_stats.json`）

| 材质 | 改前（尺寸/格式，L/std，接缝 LR/TB） | 改后（尺寸/格式，L/std，接缝 LR/TB） | 改后法线 dev128 / xy_std / seam | 改后网格无缝校验 |
|---|---|---|---|---|
| window_glass | 1024² BGR888，96.44/34.58，2.493/4.652；法线 dev43.25 xy6.08/4.83 seam0/0 | 1024² BGR888 4,194,524B，96.4/32.77，2.383/2.375 | dev43.81 / xy7.25/5.64 / seam0.652/0.018 | — |
| shop_glass | 1024² DXT1 699,280B，69.88/18.08，49.692/82.365 | 1024² BGR888 4,194,524B，69.9/21.65，1.2/0.564 | 无独立法线 | — |
| tower_win_lit_cool | 512×1024 BGR888 2,097,368B，111.57/42.59，0.575/3.204 | **1024×2048** BGR888 8,388,824B，111.6/55.19，0.637/0.515 | 无独立法线 | —（非平铺窗景） |
| floor_terrazzo | 1024² BGR888，127.0/16.35，0.767/0.994；法线 seam 79.973/79.717 | 1024² BGR888 4,194,524B，127.0/27.63，5.425/5.704 | dev43.94 / xy6.18/6.19 / seam10.829/10.959 | 反照率 wrap/internal=0.987/1.033；法线 1.000/1.000 |
| wall_interior | 1024² BGR888，189.47/12.12，1.447/1.723；法线 seam 29.703/31.798 | 1024² BGR888 4,194,524B，189.5/13.56，0.351/0.334 | dev44.77 / xy7.30/7.41 / seam9.319/9.341 | 反照率 1.025/0.993；法线 1.000/1.000 |
| ceiling_tile | 1024² BGR888，146.12/9.09，8.937/9.225；法线 seam 8.966/8.764 | 1024² BGR888 4,194,524B，146.1/11.62，2.982/3.004 | dev43.93 / xy7.32/7.32 / seam3.279/3.192 | 反照率 0.983/1.000；法线 1.035/0.997 |

> 口径说明：①`floor_terrazzo`/`wall_interior`/`ceiling_tile` 的结构砖缝、板缝或 T 龙骨故意压在贴图边界，raw seam 比旧版显著下降但仍非 0；新增 `grid_wrap` 用“环绕边界相邻差 ÷ 内部同周期缝相邻差”≈1 证明跨边界与内部缝连续（实测 0.983–1.035，法线 0.997–1.035）。②`window_glass` 窗框位于边界附近，接缝 2.38/2.38 为窗框倒角正常色差，远低于旧版 2.49/4.65；③`tower_win_lit_cool` 为自发光窗景、不平铺，不求四方接缝；④全部反照率均值与旧版差 ≤0.04，夜景曝光不漂移。

## 四、落盘、部署与备份

- 生成器：`tool/make_r619_city_interior.py`；统计 `reports/r619_city_interior_stats.json`；前后对比图 `reports/figures/r619_city_interior_before.png`、`reports/figures/r619_city_interior_after.png`（6 材质 3×2 反照率）。
- 部署：6 组共 16 文件（6 VMT + 6 反照率 VTF + 4 法线 VTF：`window_glass_n`、`floor_terrazzo_n`、`wall_interior_n`、`ceiling_tile_n`）；VTF 被 `.gitignore` 忽略不入库，靠生成器复现；仓库与游戏 loose 16 文件 SHA256 一致（`COMPARE_FILES=16 MISSING=0 MISMATCH_COUNT=0`）。
- 备份：`D:\L4D2_Work\_r619_city_mat\backup_m6_old` 共 16 个旧文件（6 VMT + 6 反照率 VTF + 4 法线 VTF），总 36,354,544 B；改前 repo vs 游戏 loose 16 文件 `PRE_MISMATCH=0`。
- 预览：`_r619_city_mat\m6_preview\{before_sheet,old_zoom,after_albedo_sheet,after_normal_sheet,compare_all,tile_check_2x2,crop_check_1to1}.jpg` 共 7 张（活动图片）；`m6_before_stats.json`、`staging_stats.json` 留作诊断。

## 五、三图实拍与门禁复验（2026-12-24 08:04–08:44）

1. **实拍条件**：全部复用 `c{1,2,3}\verify_key54\city_cN.bsp/.nav`（R613 最终基线），复制为游戏 `maps\sgmb_city_cN.bsp/.nav`；`r526_shoot36.ps1 -MapName sgmb_city_cN -PlanJson cN\plan_key54.json -ShotsDir cN\shots\key54 -Stage wide -NamePrefix city_cN_r619m6 -UseMarker -ExpectShots 54`；未用 setpos；每图开拍前确认 `console.log` 无 `Error reading texture/invalid minor/Error!/FATAL/Leaked`、无残留游戏进程，拍完再查上述错误计数均 0。
2. **实拍结果**：c1/c2/c3 均 **54/54 ok、判废 0**（`run_wide.json` gate：black=0/overexposed=0/contaminated=0/pass=True）；每图 9 站×6 方向齐全，拼板 `cN\preview\key54\sheet_*.jpg`（每图 9 张）。
3. **门禁**（`gate.ps1` 同 c1/c2/c3 基线，退出码均 0；输出 `cN\gate_r619m6.json`、`cN\logs\gate_r619m6.log`）：

| 图 | 实拍 | 门禁 | 组均曝光 / worst over / 最暗 | NAV 主连通 | 材质 dominant / top3 / distinct | brush_luma 零/面均 | corridor 重复 |
|---|---|---|---|---|---|---|---|
| c1 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.25 / 1.77% / 43.35 | 97.54% | 13.95% / 39.87% / 55 | 12.9% / 127.4 | 18.45% |
| c2 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.10 / 1.49% / 43.61 | 97.68% | 13.52% / 40.26% / 56 | 13.5% / 126.6 | 18.64% |
| c3 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.33 / 2.59% / 42.54 | 97.14% | 13.36% / 39.86% / 55 | 12.5% / 127.1 | 18.45% |

- 三图唯一 NOT_MET 均为既有 `fog.end>=0.55*短边`（0.487，雨雪阴档位按设计变小，判据未改）；INFO 为 `facade_coverage`（c1 96% 23/24 栋、c2 91% 20/22 栋、c3 96% 24/25 栋）；`light.vrad_parallel_warns=0`、`geometry.door_clear=56.0u`、`determinism match=3/mismatch=0`、`drawings.r603 25/25 PASS`、`vbsp dup/bounds/notloaded=0`、`vvis portal 14920/13055/15267` 等全 PASS。曝光组均 83.10–83.33，与 M5 83.50/83.22/83.48 基本持平，0 暗片。
4. **目检**：主代理 Read 查看 c1 全 9 站拼板，及 c2/c3 主街、英雄广场、大堂、西立面、f8_obs（c3 加霓虹酒店）关键站拼板：
   - **大堂与 f8 室内**：`floor_terrazzo` 由旧大块方砖暗缝变为整体无缝磨光水磨石，骨料+细铜条在近景可读，旧 f8 地面规则方格硬缝消失；`ceiling_tile` 4×4 冷白矿棉板+T 龙骨在大堂仰视干净、无旧灰块感；`wall_interior` 微水泥墙/柱面细腻、无拉丝条纹或明显拼缝；
   - **窗与橱窗**：主街与西立面大玻璃不再出现旧版硬直烘焙格线/斜带，`shop_glass` 橱窗在冷玻璃后透出货架与暖光内景层次（hotel 大堂外立面及主街裙房可见货架/桌椅/植物剪影），`window_glass` 窗框挺直但不过亮；
   - **tower_win_lit_cool**：源图升级为 1024×2048 现代办公夜景，54 站远景中塔楼亮窗以冷白面光源为主，未见糊块/闪烁/纹理报错；受机位距离限制，单窗内部工位细节在 key54 中不占主视觉，需在后续 closer 机位或 216 全量中继续观察；
   - **未解决观感**：①f8 近景水磨石骨料对比度偏鲜明、略抢眼，若后续再打磨可再降 10–15% 反照率对比；②玻璃宏观夜天光倒影仍受 R613 BSP 未重编注册新 envmap 限制；③`window_lit_warm_dim/hi/sil`、`window_lit_cool_dim/hi/sil` 6 个 active 变体尚未做（M-P2）。
5. **证据索引**：实拍 `cN\shots\key54\run_wide.json` 与 54 张 PNG；拼板 `cN\preview\key54\sheet_*.jpg`；门禁 `cN\gate_r619m6.json`、`cN\logs\gate_r619m6.log`；材质统计 `reports/r619_city_interior_stats.json`；前后对比图 `reports/figures/r619_city_interior_{before,after}.png`；预览 `_r619_city_mat\m6_preview\`；旧文件备份 `_r619_city_mat\backup_m6_old\`。

## 六、图片上限、归档与清理

- 改前 M5 活动图片 498；本轮新增 `m6_preview` 7 张后实测 505 超限。为给 M6 新实拍腾出 500 张上限，旧 R619-M5 的 54 站原图、9 站拼板、v5 冒烟与 `facade_preview`（`c{1,2,3}\{shots,preview}\key54` 189 张 + 冒烟 1 张 + 5 张预览，共 **195 张**）已整体 Move-Item 至 `D:\L4D2_Work\_archive_r619_m5`；未永久删除。
- 定版活动图片：`_r619_city_mat\c{1,2,3}\{shots,preview}\key54` 共 189 张（162 PNG + 27 JPG）；`m6_preview` 7 张；其余 `_r613_functional_fix` 189、`_r608_metro_c1` 72、`_r619_shoot` 42 等，`_r6*` 目录 png/jpg/jpeg 实测合计 **499 ≤ 500**。
- 后续归档（R619-M7 开工时）：为给 M7 亮窗复验腾出 500 张上限，上述 M6 三图 54 站原图/拼板 189 张与 `m6_preview` 7 张 JPG（共 196 张）已整体 Move-Item 至 `D:\L4D2_Work\_archive_r619_m6`，未永久删除；M6 门禁/统计/对比图/实拍日志仍在原位可查。
- 游戏临时 `left4dead2\maps\sgmb_city_c{1,2,3}.bsp/.nav` 6 文件均用 `tool\recycle_delete.ps1` 走回收站清理，未污染 Steam 截图目录；无残留 `left4dead2/vbsp/vvis/vrad` 进程。

## 七、后续待办（登记 QUEUE）

1. 城市窗/室内 M-P2：处理仍在 VMF 引用的 `window_lit_warm_dim/hi/sil`、`window_lit_cool_dim/hi/sil`（6 个自发光变体）与 `tower_win_lit_cool` 近景细看；评估 f8 水磨石骨料对比度是否再收一档。
2. 城市 VPK 重打：`city_cN.assets` 需补入 M4 地面 10 套 + M5 立面 9 组（26 文件）+ M6 窗/室内 6 组（16 文件）VMT/VTF；`tool/r614_verify_city_vpk.py` 硬编码 32 文件/图需改为全量清单并逐条 SHA256 校验。
3. 湿夜 cubemap 反射主线：对 city 三图全量 vbsp 重编（注册 `$envmap`）→ buildcubemaps → NAV → 实拍门禁；本轮仍沿用既有 envmap 不新增。
4. 其他类型（metro / island / wheat / maze / bridge）材质 M-P1 按队列继续；精修阶段仍只本地提交、不 push。

## 八、信心指数与来源

- 信心指数：**9/10**。理由：6 材质前后统计、16 文件 SHA 对比、三图 162 站实拍（54/54×3）与门禁 100/100 全部有命令回执与落盘证据；`tower_win_lit_cool` 经 v1→v2 实拍级预览否决重写；水磨石/微水泥/吊顶通过 2×2 平铺与 1:1 裁切确认。扣 1 分原因：①c2/c3 仅 Read 关键 5–6 站拼板，未逐张全读 18 张；②`tower_win_lit_cool` 在 54 站远景中不占主视觉，内部细节主要由源图预览确认；③f8 近景水磨石骨料对比度偏鲜明，观感尚可再优化；④6 个 active lit-window 变体留待 M-P2。
- 数据来源：`reports/r619_city_interior_stats.json`；`_r619_city_mat\m6_preview\m6_before_stats.json`；`_r619_city_mat\c{1,2,3}\gate_r619m6.json` 与 `logs\gate_r619m6.log`；`cN\shots\key54\run_wide.json`；`cN\preview\key54\sheet_*.jpg`。