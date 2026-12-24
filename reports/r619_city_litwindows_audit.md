# R619-M7 城市亮窗六变体材质 M-P2 审计与升级报告

- 时间：2026-12-24 08:50–09:44（Asia/Shanghai）
- 依据：用户要求“所有材质（地面、立面、玻璃、室内等）都优化、升级、扩展且美感好，质量优先”；承接 `reports/r619_city_interior_audit.md` 的 M-P2 遗留，继续收口城市类仍在三图 VMF 中活跃引用的 6 张自发光亮窗变体。
- 范围：以 `c1/c2/c3\gen\city_cN.vmf` 实际引用为准，重做 `window_lit_warm_hi/dim/sil` 与 `window_lit_cool_hi/dim/sil` 共 6 个 `UnlitGeneric` 自发光材质；不改 VMF 几何、UV、布局与光照，不改材质名与 VMT 键值；复用 R613 最终 `city_c1/c2/c3` BSP/NAV 做三图 54 站实拍与离线门禁复验。
- 角色区分：**用户要求**＝材质升级最高优先、全部优化扩升、质量优先、只本地提交不 push、所有代码带中文注释、删除走回收站、实拍禁用 setpos；**主代理裁定**＝①以“窗外看室内”的镜头逻辑重做 6 张亮窗，而不是继续给硬边矢量画加噪②亮度均值按 Rec.601 回标旧版 6 个实测值，防止夜景曝光漂移③保留 2 开间×1 层 1024×512 构图和深色窗框压边，使旧窗格节奏不变④VMT 本轮只加中文注释、不新增 `$envmap`（R613 BSP 未重编）；**子代理建议**＝无（本轮未派子代理）。

## 一、输入审计（改前）

1. **引用清点**（解析 `c1/c2/c3\gen\city_cN.vmf`，三图计数一致，每图 144 面 = 6 个亮窗变体）：
   - `window_lit_warm_hi` 44 面、`window_lit_warm_dim` 40 面、`window_lit_warm_sil` 12 面；`window_lit_cool_hi` 28 面、`window_lit_cool_dim` 8 面、`window_lit_cool_sil` 12 面。
   - 面中心高度约 z=1374–1997u（源引擎单位），分布在中高层塔楼与配楼立面；典型窗面约 200×130u、UV scale 0.25，一张 1024×512 贴图覆盖约两个开间×一层楼。
   - 上述 6 个材质是 R619-M6 报告明确登记的 M-P2 待办；同批无其他活跃 `window_lit_*` 变体。
2. **改前实测**（来源 `reports/r619_city_litwindows_stats.json` 的 `before` 字段；旧版由 `make_r603_litwindows.py` 生成）：
   - 6 张均为 1024×512 **DXT1** 压缩 VTF（349,752 B），接缝 0/0（旧图是贴边重置的平铺画）；亮窗均值/标准差：warm_hi 111.56/62.25、warm_dim 78.93/41.21、warm_sil 37.05/24.67、cool_hi 108.66/63.58、cool_dim 77.49/43.70、cool_sil 37.34/28.59。
   - 旧版为硬边矢量剪贴画：吊灯/百叶/显示器轮廓生硬、光池接近正圆、家具稀疏、缺少室内墙地顶纵深；亮部 p5–p95 较窄（如 warm_hi 23.04–197.39），与 R619-M6 已升级为焦外实拍风的 `tower_win_lit_cool` 风格不统一。

## 二、升级实现（`tool/make_r619_city_litwindows.py`，全中文注释）

### 2.1 统一工艺
- 复用 `hq_r565_to_vtf.write_vtf` 写 1024×512 BGR888 未压缩 VTF（11 级 mip，含完整 mip 链 2,097,368 B）；反照率按 Rec.601 亮度均值迭代 3 次回标旧版实测值，最终 6 张均值与旧版差 ≤0.03。
- 室内整体做 0.45px 轻镜头柔焦，灯具/屏幕/台灯光池另加分级泛光；窗外看室内的玻璃反光仅留极弱竖向天光，不引入斜向带或大块云斑；最上层单独锐利绘制深色铝合金外框、中竖梃与横档（镜头在窗外，窗框保持清晰）。
- 保留 2 开间×1 层构图：暖/冷两套色板；天花/墙/地三段软交界 + 檐口暗影 + 踢脚线暗带 + 墙洗光池；各开间亮度略差 5% 打破镜像感。
- VMT 只在大括号后插入 1 行 `//` 中文说明，原键原值不改、不新增 `$envmap`；生成器支持 `--only`、`--out`、`--no-deploy`、`--no-final-stats` 做暂存试产。

### 2.2 六变体设计要点
| 材质 | 设计 |
|---|---|
| `window_lit_warm_hi/dim/sil` | 暖色办公/会客混合夜窗：木饰面墙、书架与挂画、暖色壁灯与斜臂台灯剪影、半拉百叶；右开间远排改会客沙发+椭圆茶几+落地灯，近排靠右长桌；`hi` 暖光全开、`dim` 部分灯关且部分屏幕熄屏、`sil` 熄灯仅留环境层次与一盏近排笔记本微光 |
| `window_lit_cool_hi/dim/sil` | 冷白写字楼夜窗：天花线性灯带、磨砂玻璃隔断+矮柜、成排工位/显示器/座椅剪影、桌面键盘/纸张/马克杯/绿植；各开间显示器数量与开关表固定；`hi` 灯带全亮、`dim` 半开、`sil` 仅剩弱环境光与单屏微光 |
| 共同细节 | 圆角线性灯+洗墙光池+多级非正圆光晕、桌腿/桌下暗影、抛光地面竖向倒影、半拉百叶在各开间高度略不同；暗部仍保留墙地顶层次而非死黑 |

### 2.3 迭代与排错记录（工作预览 `_r619_city_mat\m7_preview`）
- 首轮暂存 v1 后 Read 否决：暖色背墙书架几乎不可见、台灯像图标、光池正圆、家具稀疏，室内像平面海报。
- v2/v3 增加天花檐口与墙洗光、暖色木饰面/书架/挂画/壁灯、右开间会客沙发+茶几+落地灯、冷色磨砂隔断+矮柜、各开间不同显示器开关表、桌腿/桌下暗影/键盘/马克杯/纸张/绿植、斜臂台灯剪影与非正圆多级光池、抛光地面竖向倒影、半拉百叶。
- 定版前 Read 检查 `after_albedo_sheet.jpg`、`compare_all.jpg`、`crop_check_1to1.jpg`、`tile_check_2x2.jpg`：6 张均优于旧版硬边矢量画，保留两开间×一层窗格节奏与冷暖 hi/dim/sil 三档区分；随后全量生成并写 repo 与游戏 loose。

## 三、前后外观统计（来源：`reports/r619_city_litwindows_stats.json`）

| 材质 | 改前（尺寸/格式，L/std，p5–p95，接缝 LR/TB） | 改后（尺寸/格式，L/std，p5–p95，接缝 LR/TB） |
|---|---|---|
| window_lit_warm_hi | 1024×512 DXT1 349,752B，111.56/62.25，23.04–197.39，0/0 | 1024×512 BGR888 2,097,368B，111.53/73.91，21.67–225.61，0.513/0.281 |
| window_lit_warm_dim | 1024×512 DXT1 349,752B，78.93/41.21，23.04–148.35，0/0 | 1024×512 BGR888 2,097,368B，78.93/48.75，16.92–147.47，0.540/0.230 |
| window_lit_warm_sil | 1024×512 DXT1 349,752B，37.05/24.67，19.48–102.01，0/0 | 1024×512 BGR888 2,097,368B，37.05/23.85，8.12–76.21，0.730/0.210 |
| window_lit_cool_hi | 1024×512 DXT1 349,752B，108.66/63.58，19.60–193.22，0/0 | 1024×512 BGR888 2,097,368B，108.65/72.23，20.19–218.82，0.533/0.266 |
| window_lit_cool_dim | 1024×512 DXT1 349,752B，77.49/43.70，19.60–149.50，0/0 | 1024×512 BGR888 2,097,368B，77.49/47.80，15.85–139.65，0.572/0.227 |
| window_lit_cool_sil | 1024×512 DXT1 349,752B，37.34/28.59，17.73–115.45，0/0 | 1024×512 BGR888 2,097,368B，37.34/23.86，8.22–75.58，0.719/0.207 |

> 口径说明：①亮窗均值按 Rec.601 回标旧版，6 张差 ≤0.03，夜景整体曝光不漂移；②hi/dim 的 luma_std 与 p95 提高，来自室内亮灯窗格、屏幕/灯芯高光与深色家具/窗框的对比增强；sil 档标准差略降，符合熄灯档趋于平稳的低照度观感；③新图窗框压在贴图边缘，接缝比=边界差/内部相邻差均值，实测 0.207–0.730（<1 表示边界差小于内部相邻差），不是硬接缝；旧版 0/0 是贴边硬重置的平铺画口径。

## 四、落盘、部署与备份

- 生成器：`tool/make_r619_city_litwindows.py`；统计 `reports/r619_city_litwindows_stats.json`；前后对比图 `reports/figures/r619_city_litwindows_before.png`、`reports/figures/r619_city_litwindows_after.png`（6 材质 3×2 反照率）。
- 部署：6 组共 12 文件（6 VMT + 6 VTF）；VTF 被 `.gitignore` 忽略不入库，靠生成器复现；仓库与游戏 loose 12 文件 SHA256 一致（`COMPARE_FILES=12 MISSING=0 MISMATCH_COUNT=0`）。
- 备份：`D:\L4D2_Work\_r619_city_mat\backup_m7_old` 共 12 个旧文件（6 VMT + 6 VTF）。
- 预览：`_r619_city_mat\m7_preview\{after_albedo_sheet,compare_all,tile_check_2x2,crop_check_1to1}.jpg` 共 4 张（活动图片）；`staging_stats.json`、`staging\` 留作试产诊断。

## 五、三图实拍与门禁复验（2026-12-24 08:59–09:42）

1. **实拍条件**：全部复用 `c{1,2,3}\verify_key54\city_cN.bsp/.nav`（R613 最终基线），复制为游戏 `maps\sgmb_city_cN.bsp/.nav`；`r526_shoot36.ps1 -MapName sgmb_city_cN -PlanJson cN\plan_key54.json -ShotsDir cN\shots\key54 -Stage wide -NamePrefix city_cN_r619m7 -UseMarker -ExpectShots 54`；未用 setpos；每图开拍前确认 `console.log` 无 `Error reading texture/invalid minor/Error!/FATAL/Leaked`、无残留游戏进程，拍完复查上述错误计数均 0。
2. **实拍结果**：c1/c2/c3 均 **54/54 ok、判废 0**（`run_wide.json` gate：black=0/overexposed=0/contaminated=0/pass=True）；每图 9 站×6 方向齐全，拼板 `cN\preview\key54\sheet_*.jpg`（每图 9 张，共 27 张）。

| 图 | 实拍完成时间 | ok/总数 | 判废 | mean_min / mean_max | 门禁 | 组均曝光 / worst over / 最暗 | NAV 主连通 | 材质 dominant / top3 / distinct | brush_luma 零/面均 | corridor 重复 |
|---|---|---|---|---|---|---|---|---|---|---|
| c1 | 09:12:31 | 54/54 | 0 | 42.8 / 129.5 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.33 / 1.77% / 43.36 | 97.54% | 13.95% / 39.87% / 55 | 12.9% / 127.4 | 18.45% |
| c2 | 09:25:44 | 54/54 | 0 | 43.1 / 125.7 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.11 / 1.49% / 43.61 | 97.68% | 13.52% / 40.26% / 56 | 13.5% / 126.6 | 18.64% |
| c3 | 09:38:58 | 54/54 | 0 | 42.0 / 138.3 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.33 / 2.58% / 42.53 | 97.14% | 13.36% / 39.86% / 55 | 12.5% / 127.1 | 18.45% |

- 门禁输出 `cN\gate_r619m7.json`、日志 `cN\logs\gate_r619m7.log`，退出码均 0；三图唯一 NOT_MET 均为既有 `fog.end>=0.55*短边`（0.487，雨雪阴档位按设计变小，判据未改）；INFO 为 `facade_coverage`（c1 96% 23/24 栋、c2 91% 20/22 栋、c3 96% 24/25 栋）；`drawings.r603` 25/25、`light.vrad_parallel_warns=0`、`geometry.door_clear=56.0u`、`determinism match=3/mismatch=0`、`vbsp dup/bounds/notloaded=0`、`vvis portal 14920/13055/15267` 全 PASS。组均曝光 83.11–83.33 与 M6 83.10–83.33 持平，0 暗片。
3. **目检**：主代理 Read 查看 16/27 张拼板——c1 8 张（主街、英雄广场、西立面、东/西俯拍、霓虹酒店、大堂、f8_obs；缺 `entry_close`），c2 4 张（主街、英雄广场、霓虹酒店、西立面），c3 4 张（同 c2）；另对 c1 全分辨率原图 `city_c1_r619m7_shot_r592_c1_l_-2450_750_560_左.png`（24H 便利店塔楼）与 `..._u_-2450_750_560_上.png`（霓虹酒店仰视）裁切目检（临时裁切文件已回收）：
   - **24H 塔楼上部亮窗**：新暖/冷亮窗已可见——冷色开间可读出天花成排线性灯、磨砂隔断、工位与显示器剪影，暖色开间可读出木饰面背墙、书架分格与台灯/落地灯光晕；窗框清晰、窗内柔和，无旧版硬边矢量感、无黑块/闪烁/过曝糊白。
   - **主街/英雄广场/西立面**：整体夜景与 M6 曝光一致，未见亮窗贴图报错或异常接缝；现代幕墙主体仍以透明玻璃与深色窗格为主，144 面亮窗作为中高层点景出现，未抢主立面。
   - **霓虹酒店仰视**：塔冠主要被霓虹店招/灯带占据，亮窗仅从招牌下方与侧缘部分露出，可辨暖色室内层次；其余塔楼窗格仍为既有 `curtain_glass`/`tower_win_lit_cool` 体系。
   - **c2/c3 关键站**：主街、英雄广场、霓虹酒店、西立面与 c1 同源一致，无非预期过曝、黑洞或材质缺失；受 54 站远景距离限制，单窗内部家具细节不占主视觉，主要由 c1 原图裁切与源图预览确认。
   - **未全覆盖**：c1 `entry_close` 与 c2/c3 其余 5 站拼板本轮未 Read，已如实登记；后续 216 全量实拍或近景复核可补看。
4. **证据索引**：实拍 `cN\shots\key54\run_wide.json` 与 54 张 PNG；拼板 `cN\preview\key54\sheet_*.jpg`；门禁 `cN\gate_r619m7.json`、`cN\logs\gate_r619m7.log`；实拍日志 `cN\logs\shoot_key54_m7.log`；材质统计 `reports/r619_city_litwindows_stats.json`；前后对比图 `reports/figures/r619_city_litwindows_{before,after}.png`；预览 `_r619_city_mat\m7_preview\`；旧文件备份 `_r619_city_mat\backup_m7_old\`。

## 六、图片上限、归档与清理

- 改前活动图片 499；为给 M7 新实拍/拼板腾出 500 张上限，R619-M6 的三图 54 站原图与 9 站拼板 189 张 + `m6_preview` 7 张 JPG（共 **196 张**）已整体 Move-Item 至 `D:\L4D2_Work\_archive_r619_m6`；未永久删除，M6 报告第 6 节已补记归档去向。
- 定版活动图片：`_r619_city_mat\c{1,2,3}\{shots,preview}\key54` 共 189 张（162 PNG + 27 JPG）；`m7_preview` 4 张；其余 `_r613_functional_fix` 189、`_r608_metro_c1` 72、`_r619_shoot` 42 等，`_r6*` 目录 png/jpg/jpeg 实测合计 **496 ≤ 500**。
- 游戏临时 `left4dead2\maps\sgmb_city_c{1,2,3}.bsp/.nav` 6 文件与临时裁切目录 `D:\L4D2_Work\review_r619m7` 均已用 `tool\recycle_delete.ps1` 走回收站清理，未污染 Steam 截图目录；无残留 `left4dead2/vbsp/vvis/vrad` 进程。

## 七、后续待办（登记 QUEUE）

1. 城市 VPK 完整自包含重打：`city_cN.assets` 需补入 M4 地面 10 套 + M5 立面 9 组（26 文件）+ M6 窗/室内 6 组（16 文件）+ M7 亮窗 6 组（12 文件）及旧自定义材质依赖；修正 R614 把资产放在 `maps/city_cN.assets/...` 与 VPK 根目录不一致的问题（引擎按 `materials/...` 根路径挂载），并扩展 `tool/r614_verify_city_vpk.py` 为全量闭包逐条 SHA256 校验；三图 `scripts/vscripts/urban_random.nut` 仅 `SEED_HINT` 不同，标准根目录 VPK 只能放一份规范版并在安装说明披露。
2. 湿夜 cubemap 反射主线：对 city 三图全量 vbsp 重编（注册 `$envmap`）→ buildcubemaps → NAV → 实拍门禁；本轮仍沿用既有 envmap 不新增。
3. 其他类型（metro / island / wheat / maze / bridge）材质 M-P1 按队列继续；评估 f8 水磨石骨料对比度、city 近景 `tower_win_lit_cool` 复核；精修阶段仍只本地提交、不 push。

## 八、信心指数与来源

- 信心指数：**9/10**。理由：6 材质前后统计、12 文件 SHA 对比、三图 162 张实拍（54/54×3）与门禁 100/100 全部有命令回执与落盘证据；v1 预览被否决后经 v2/v3 重做，定版 4 张源图预览与实拍原图裁切确认亮窗内部可读、无糊白/黑块。扣 1 分原因：①27 张拼板仅 Read 16 张（c1 缺 entry_close，c2/c3 各缺 5 站），未逐张全读；②亮窗在 54 站远景中不占主视觉，细节主要靠 c1 原图裁切与源图预览确认；③c2/c3 未逐一裁切原图复核亮窗内部；④城市 VPK 与湿夜 env_cubemap 主线仍待后续批次。
- 数据来源：`reports/r619_city_litwindows_stats.json`；`_r619_city_mat\c{1,2,3}\gate_r619m7.json` 与 `logs\gate_r619m7.log`；`cN\shots\key54\run_wide.json`；`cN\preview\key54\sheet_*.jpg`；`cN\logs\shoot_key54_m7.log`；`_r619_city_mat\m7_preview\after_albedo_sheet.jpg`、`compare_all.jpg`、`tile_check_2x2.jpg`、`crop_check_1to1.jpg`。