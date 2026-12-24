# R619-M5 城市立面材质 M-P0 审计与升级报告

- 时间：2026-12-24 05:58–07:55（Asia/Shanghai；期间玻璃经 v1→v5 五轮实拍迭代）
- 依据：用户要求“材质升级跨类型最高优先级，所有材质（含地面、立面、玻璃、木饰面等）都要优化、升级、扩展且美感好”；承接 `reports/r619_city_material_audit.md`（R619-M4 地面 10 套已完成）继续推进城市立面组 M-P0。
- 范围：城市立面/幕墙/裙房/屋面/木格栅共 9 组材质——`tower_clad`、`facade_concrete`、`brick`、`roof`、`shopfront`、`metal_panel`、`frame_alu`、`curtain_glass`、`walnut_fluted`；不改 VMF 几何、UV、布局与光照，不改 `$basetexture` 名称；以 R613 最终 `city_c1/c2/c3` BSP/NAV 为基线做三图 54 站实拍与离线门禁复验。
- 角色区分：**用户要求**＝材质最高优先级、全部优化扩升、质量优先、只本地提交不推送、代码全中文注释；**主代理裁定**＝①玻璃零低频图案的 v5 定版（经四轮实拍否决带图案版本）②9 组沿用现有 `$envmap` 不新增（R613 已编译注册，loose 新增会被引擎忽略）③`roof` 按 R611 分级收 `$phong` 并补克制 `$envmaptint` ④备份缺失 7 个旧结构法线的风险如实记录并接受；**子代理建议**＝无（本轮未派子代理）。

## 一、审计发现（改前，来源 `_r619_city_mat\facade_preview\facade_stats_before.json`）

1. **立面普遍不四方无缝**：按“边界行/列平均绝对差 ÷ 内部相邻行/列平均绝对差”统计（约 1 为无缝，旧砖行距 52px 不可整除 1024，循环处必断缝）：
   - `tower_clad` L=42.9/std=3.6，接缝 14.05/11.19，整面偏黑平；
   - `facade_concrete` L=149.4/std=23.8，接缝 7.08/7.65，旧图有云渍大花斑；
   - `brick` L=121.1/std=27.7，接缝 22.23/12.60（行距不整除）；
   - `roof` L=83.9/std=15.8，接缝 28.89/148.56；
   - `shopfront` L=76.0/std=15.4，接缝 43.72/240.99；
   - `metal_panel` L=148.7/std=12.2，接缝 5.26/83.86；
   - `frame_alu` L=85.7/std=4.5，接缝 0.95/0.97（接缝尚可，但表面偏死平）；
   - `curtain_glass` 为 RGBA8888 真透明，旧均值 RGB≈26.3/42.2/65.0、alpha 111.34±3.31（p5–p95 105–116），L=40.1/std=2.9，但接缝 146.10/422.60（平铺会在窗格边界跳色/竖条带）；
   - `walnut_fluted` 仅 512×512，L=66.8/std=18.9，法线倾斜 Nxy≈13.66，近景木棱细节不足。
2. 同批审计另记录仍待后续批次处理：`window_glass`、`window_glass_lit2`、`tower_facade_*`（玻璃窗格内仍为烘焙斜向高光，远看会成斜纹）、`city_glass/city_facade_glass`、`floor_terrazzo_n`（约 80× 重复）、`wall_interior_n`（约 30× 重复）等。

## 二、升级实现（`tool/make_r619_city_facade.py`，全中文注释）

### 2.1 统一工艺
- 全流程周期 FFT/带通噪声 + 整数分格（2×2、4×4、7×20、7 道立缝、7 条铜板、32 道木棱等），保证 1024 贴图四方无缝；法线由周期高度场环绕差分生成（DirectX G 向下、BGR888 + `VTFFlags.NORMAL` + 10 级 mip）；反照率按受光倒角/雨痕/氧化/细颗粒统一烘焙，均值贴近旧值以免夜景曝光漂移。
- 9 组均写 `repo\materials\coord2map` 与游戏 loose `left4dead2\materials\coord2map`；生成器支持 `--only`、`--no-deploy` 调试。
- VMT 保持 R611 参数与 `$envmap` 不新增；仅 `roof.vmt` 按 R611 分级把 `$phongexponent/$phongboost` 从 18/0.15 收至 32/0.12，并补 `$envmaptint [0.07 0.08 0.10]`；9 张 VMT 均带中文注释与 `%keywords "l4d2,city,facade"`。

### 2.2 9 组材质要点
| 材质 | 设计 |
|---|---|
| `tower_clad` | 2×2 深炭灰阳极氧化铝幕墙大板：板间 ±2.5% 批次微差、竖向细拉丝、暗藏安装缝+倒角、轻雨痕与云斑；旧黑片提亮到 L=51.5 |
| `facade_concrete` | 4×4 清水混凝土板：倒角缝、对拉螺栓孔、雨痕、气孔细颗粒；去掉旧云渍花斑 |
| `brick` | 7×20 周期错缝烧结砖（行距整除 1024）：随机窑变色、凹灰缝、泛碱与砖面细孔 |
| `roof` | 7 道立缝金属屋面 + 油罐鼓包起伏 + 克制锈点；法线随立缝起伏 |
| `shopfront` | 7 条古铜竖板 + 倒角压边 + 细雨痕，作为裙房门脸暖色压条 |
| `metal_panel` | 2×2 竖向拉丝铝板 + 铆钉 + 宽幅反光变化，去旧砂砾噪 |
| `frame_alu` | 喷砂阳极氧化铝细纹 + 挤压线 + 轻划痕，替代旧平涂灰 |
| `curtain_glass` | RGBA8888 + `EIGHTBITALPHA` 真透明（5,592,624 B、10 mip）：周期无缝深蓝灰底 + 细颗粒微纹理 + 竖向细水痕，**零低频图案**（详见 2.3） |
| `walnut_fluted` | 1024 重做 32 道胡桃木圆棱格栅：逐道木色/相位差、年轮与棕眼，暖色木饰面层次更近景可读 |

### 2.3 `curtain_glass` 五轮实拍迭代（主代理裁定：质感不能以可辨重复图案为代价）
- **v1 规则斜向正弦反射带**：c1 冒烟就看出斜向波纹重复；c1 54 站拼板中多栋塔楼呈“菱形/花格”纹，否决。
- **v2 斜向不规则柔光云**：c1 尚可，但 c2 高层塔楼大面积平铺后仍是明显斜条纹（像拉丝金属/布纹），否决。
- **v3 各向同性低频谱云**：c2 高层实拍变成重复“迷彩斑块”，比旧版更差，否决。
- **v4 极弱大面起伏 + 细颗粒**：1:1 裁切仍见斑驳重复，否决。
- **v5 定版（零低频结构）**：仅保留周期细颗粒（抗反射镀膜/微尘感，0.070）× 竖向细水痕 × 极弱中频（0.012），远看与干净玻璃一致，近看比旧版纯平涂有细节；实拍与 M4 同机位裁切对比无条纹/无斑块，且消除旧版接缝竖带。结论：高层塔楼把 1024 贴图平铺多次，任何低频图案都会被放大成重复花纹；玻璃的宏观倒影应交给环境 cubemap，纹理层只做无缝底色与微细节。

## 三、前后外观统计（来源：`reports/r619_city_facade_stats.json`）

| 材质 | 改前 L / std | 改前接缝 LR/TB | 改后 L / std | 改后接缝 LR/TB | 改后法线 Nxy / 法线接缝 LR-TB |
|---|---|---|---|---|---|
| tower_clad | 42.86 / 3.63 | 14.05 / 11.19 | 51.5 / 6.85 | 0.501 / 1.203 | 4.84 / 1.553–0.197 |
| facade_concrete | 149.44 / 23.77 | 7.08 / 7.65 | 142.0 / 18.20 | 0.670 / 0.622 | 5.28 / 0.80–0.832 |
| brick | 121.10 / 27.67 | 22.23 / 12.60 | 118.0 / 18.53 | 0.905 / 0.819 | 12.47 / 0.473–0.0 |
| roof | 83.94 / 15.77 | 28.89 / 148.56 | 86.0 / 11.79 | 2.355 / 0.884 | 7.71 / 0.497–1.002 |
| shopfront | 76.01 / 15.44 | 43.72 / 240.99 | 78.0 / 10.37 | 3.123 / 1.027 | 4.68 / 0.711–0.966 |
| metal_panel | 148.67 / 12.21 | 5.26 / 83.86 | 147.5 / 16.42 | 0.494 / 0.489 | 4.89 / 0.87–0.926 |
| frame_alu | 85.69 / 4.51 | 0.95 / 0.97 | 87.0 / 4.21 | 1.010 / 0.936 | 2.32 / 1.029–0.958 |
| curtain_glass | 40.07 / 2.94 | 146.10 / 422.60 | 40.0 / 2.98 | 0.966 / 0.979 | alpha 111.0±3.72（p5–p95 104.8–117.2） |
| walnut_fluted（1024） | 66.84 / 18.88 | 3.32 / 0.98 | 67.0 / 18.18 | 3.379 / 1.038 | 15.23 / 6.623–1.003 |

> 口径说明：①`roof`/`shopfront` 反照率 LR 接缝比 >1 来自相邻板跨缝的色差而非几何断缝，缝本身有倒角线遮挡且法线接缝近 1，实拍未见硬缝；②`walnut_fluted` 法线 LR 6.62 是 32 道圆棱在周期边界的斜率跳变指标，实拍大堂拼板未见竖向断缝，若后续 M-P2 继续打磨可改为镜像过渡；③`curtain_glass` 改前 alpha 均值 111.34±3.31（审计脚本单独统计），改后均值仍 111.0、波动略增，保持真透明观感。

## 四、落盘、部署与备份

- 生成器：`tool/make_r619_city_facade.py`；统计 `reports/r619_city_facade_stats.json`；改前/改后对比图 `reports/figures/r619_city_facade_before.png`、`reports/figures/r619_city_facade_after.png`（9 组 3×3 反照率）。
- 部署：9 组共 26 个文件（9 VMT + 9 反照率 VTF + 8 法线 VTF，`curtain_glass` 无独立法线；`walnut_fluted` 法线名为 `walnut_fluted_normal.vtf`）；VTF 被 `.gitignore` 忽略不入库，靠生成器复现。仓库与游戏 loose 26 文件 SHA256 对比 `COMPARE_FILES=26 MISMATCH_COUNT=0`（最终 v5 重新生成后再核）。
- 备份：`D:\L4D2_Work\_r619_city_mat\backup_facade_old` 共 19 个旧文件（9 VMT + 9 反照率 VTF + `walnut_fluted_normal.vtf`）；旧 `$n.*` 过滤未匹配到其余 7 个结构材质旧法线 VTF，故这 7 张旧法线没有单独文件备份，回滚需由 R565/R605 旧脚本重生成或依赖审计预览 `facade_preview\before_normal.jpg`（如实记录风险）。
- 审计脚本：`D:\L4D2_Work\_r619_city_mat\audit_facade_materials.py`（临时，不提交）；改前预览 `facade_preview\{before_albedo,before_normal}.jpg`；定版预览 `after_albedo.jpg`、`after_normal.jpg`、`smoke_view.jpg`（c2 hero_plaza_f 定版冒烟）。

## 五、三图实拍与门禁复验（2026-12-24 06:24–07:50）

1. **实拍条件**：全部复用 `c{1,2,3}\verify_key54\city_cN.bsp/.nav`（R613 最终基线），复制为游戏 `maps\sgmb_city_cN.bsp/.nav`，`r526_shoot36.ps1 -MapName sgmb_city_cN -PlanJson cN\plan_key54.json -ShotsDir cN\shots\key54 -Stage wide -NamePrefix city_cN_r619m5 -UseMarker -ExpectShots 54`；未用 setpos；每次开拍前确认 `console.log` 无 `Error reading texture/invalid minor/Error!/FATAL/Leaked`、无残留游戏进程。
2. **实拍结果**：c1/c2/c3 均 **54/54 ok、判废 0**；`console.log` 上述错误计数均 0（玻璃 v5 无 cubemap/纹理错误）；每图 9 站×6 方向齐全，拼板 `cN\preview\key54\sheet_*.jpg`。
3. **门禁**（`gate.ps1` 同 c1/c2/c3 基线，脚本退出码均 0；输出 `cN\gate_r619m5.json`、`cN\logs\gate_r619m5.log`）：

| 图 | 实拍 | 门禁 | 组均曝光 / worst over / 最暗 | NAV 主连通 | 材质 dominant / top3 / distinct | brush_luma 零/面均 | corridor 重复 |
|---|---|---|---|---|---|---|---|
| c1 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.50 / 1.77% / 43.34 | 97.54% | 13.95% / 39.87% / 55 | 12.9% / 127.4 | 18.45% |
| c2 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.22 / 1.49% / 43.61 | 97.68% | 13.52% / 40.26% / 56 | 13.5% / 126.6 | 18.64% |
| c3 | 54/54 ok，判废 0 | **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO） | 83.48 / 2.58% / 42.54 | 97.14% | 13.36% / 39.86% / 55 | 12.5% / 127.1 | 18.45% |

- 三图唯一 NOT_MET 均为与 R613/R619-M4 完全相同的既有 `fog.end>=0.55*短边`（0.487，雨雪阴档位按设计变小，判据未改）；INFO 为 `facade_coverage`（c1 96% 等）；`light.vrad_parallel_warns=0`、`geometry.door_clear=56.0u`、`determinism match=3/mismatch=0`、`drawings.r603 25/25 PASS`、`vbsp dup/bounds/notloaded=0`、`vvis portal 14920` 等全 PASS。曝光组均 83.2–83.5，较 M4 地面版（81.6–81.8）略升 1.6–1.9，仍远低于上限且 0 暗片。
4. **目检**：主代理 Read 查看 c1/c2/c3 关键站拼板（主街/英雄广场/西立面/大堂，及 c1 全 9 站与 c3 大堂/入口系列）：
   - 新清水混凝土塔柱（`facade_concrete`）由旧花斑变成干净暖灰大板，对拉螺栓孔、板缝与竖向雨痕在近景 `entry_close` 清楚；`tower_clad` 深炭灰大板+倒角缝在 `neon_hotel` 与 `main_street` 读作金属幕墙，不再死黑；
   - `shopfront` 古铜竖板 + 白色下裙压条（`main_street_r/b`）干净利落；`metal_panel`/`frame_alu` 在裙房与 f8 通道呈干净拉丝铝板；
   - `walnut_fluted` 大堂格栅（`lobby_*`）从旧棕平条升级为 32 道圆棱胡桃木，橙色暖光下木棱明暗层次、逐道色差清楚，与冷蓝玻璃/灰色地面形成室内冷暖对比；aerial 俯拍屋顶立缝金属屋面与女儿墙干净，无漏底；
   - `curtain_glass` v5 三图玻璃幕墙恢复干净深蓝灰，无斜条纹/花格/迷彩斑/接缝竖带；与 M4 同机位裁切对比为“同色更匀、近看更细”，宏观夜天光倒影待后续 cubemap 全量 vbsp 重编再增强；
   - 未解决观感：建筑体块与霓虹夜景氛围不是本轮范围；玻璃宏观反射仍受“未重编 vbsp 注册新 envmap”限制，因此 v5 有意保持克制。
5. **证据索引**：实拍 `cN\shots\key54\run_wide.json` 与 `run_wide` 内列出的 PNG；拼板 `cN\preview\key54\sheet_*.jpg`；冒烟 `c2\shots\smoke_v3\`（v5 hero_plaza_f）与 `facade_preview\smoke_view.jpg`；门禁 `cN\gate_r619m5.json`、`cN\logs\gate_r619m5.log`；v1/v2 迭代证据归档见下节。

## 六、图片上限、归档与清理

- 为给 M5 新实拍腾出 500 张上限，旧 R619-M4 的 54 站原图与 9 站拼板（162 PNG + 27 JPG，共 189 张）已整体移至 `D:\L4D2_Work\_archive_r619_m4\c{1,2,3}\{shots,preview}\key54`；R619-M4 报告中的原图路径相应归档，报告表格与门禁数值不变。
- 迭代废版归档（未永久删除）：`_archive_r619_m5a\c1`（v1 斜带玻璃 54 图+9 拼板+冒烟）、`_archive_r619_m5b`（v2 斜向云玻璃 c1/c2 各 54 图+9 拼板、v3/v4 临时检查图、v2 冒烟图）。
- 定版活动图片：`_r619_city_mat\c{1,2,3}\{shots,preview}\key54` 共 189 张；`facade_preview` 5 张（`before_albedo`/`before_normal`/`after_albedo`/`after_normal`/`smoke_view`，v1 裁切图已移入归档）；`_r613_functional_fix` 189 张、`_r608_metro_c1` 72 张、`_r619_shoot` 42 张、c2 冒烟 1 张等，合计 **498 ≤ 500**（`_r6*` 目录 png/jpg/jpeg 实测计数）。
- 游戏临时 `left4dead2\maps\sgmb_city_c{1,2,3}.bsp/.nav` 用 `tool\recycle_delete.ps1` 走回收站清理（见收尾记录），未污染 Steam 截图目录。
- **后续归档说明（R619-M6）**：为给 M6 新实拍腾出 500 张上限，M5 定版 54 站原图/9 站拼板、v5 冒烟与 `facade_preview`（195 张）已整体移至 `D:\L4D2_Work\_archive_r619_m5\c{1,2,3}\{shots,preview}\key54`、`_archive_r619_m5\c2\shots\smoke_v3`、`_archive_r619_m5\facade_preview`；前文 M5 实拍/预览路径相应归档，报告表格与门禁数值不变。

## 七、后续待办（已登记 QUEUE）

1. 城市玻璃与窗材质下一批（M-P1）：`window_glass`、`window_glass_lit2`、`tower_facade_w/e/south`（窗格内旧烘焙斜向高光会致远看斜纹）、`city_glass`/`city_facade_glass`；`floor_terrazzo_n`、`wall_interior_n`、`ceiling_tile` 周期法线重做，消除 30–80× 重复感。
2. 城市 VPK 重打：`city_cN.assets` 需补入 M4 地面 10 套 + M5 立面 9 组（26 文件）VMT/VTF，`tool\r614_verify_city_vpk.py` 硬编码 32 文件/图需扩展为全量资源清单并重验。
3. 湿夜 cubemap 反射主线：对 city 三图全量 vbsp 重编（注册 `$envmap`）→ buildcubemaps → NAV → 实拍门禁；本轮仍沿用既有 `$envmap` 不新增。
4. 其他类型（metro / island / wheat / maze / bridge）材质 M-P1 按队列继续；精修阶段仍只本地提交、不 push。

## 八、信心指数与来源

- 信心指数：**9/10**。理由：9 组材质前后统计、26 文件 SHA 对比、三图 162 站实拍（54/54×3）与门禁 100/100 全部有命令回执与落盘证据；玻璃 v5 经同机位裁切和拼板确认无重复花纹。扣 1 分原因：①7 个旧结构法线未单独备份，回滚需旧脚本；②`walnut_fluted` 法线周期边界统计值偏高，仅以实拍目检确认无可见断缝；③夜天光宏观反射未在本批启用，观感提升主要来自材质层次而非光照。
- 数据来源：`reports/r619_city_facade_stats.json`；`_r619_city_mat\facade_preview\facade_stats_before.json`；`_r619_city_mat\c{1,2,3}\gate_r619m5.json` 与 `logs\gate_r619m5.log`；`cN\shots\key54\run_wide.json`；`cN\preview\key54\sheet_*.jpg`；`c2\logs\smoke_v4.log`、`smoke_v5.log`。