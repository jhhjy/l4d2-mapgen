# R611：城市 env_cubemap 材质分级调参与派生幕墙材质（Test A / Test B 收口）

> 用户既定要求：只在本机 Windows 执行、本地提交不 push、代码全中文注释、质量优先、技术问题由主代理直接裁定。
> 本轮性质：**主代理裁定**——先做材质分级与派生幕墙验证，不改正式三图的生产 BSP；生产重建列入下一批。

## 1. 目标与背景

- R610 已打通 `env_cubemap/buildcubemaps` 烘焙链路（16 点，BSP 42.4→62.3 MB），但 12 机位实拍发现烘焙后**石材/复合楼/屋面立面出现成片砂砾闪点与暖橙泛色**（R610 报告 §3）。
- 根因（R610 定位）：`coord2map/tower_clad`、`frame_alu`、`metal_panel`、`shopfront`、`metal_roof_*` 等 VMT 写死低 `$phongexponent`、高 `$phongboost` 且无 `$envmaptint`；官方 `buildings/composite003/005/007` 自带 `$basealphaenvmapmask 1`，而官方 alpha 白位在混凝土带/窗框、黑位才是窗玻璃，导致烘焙后整面墙映出 128px HDR cubemap 噪点。
- 本轮策略（主代理裁定）：
  1. **玻璃/玻璃安全栏保留或加强反射**，石材/复合楼/屋面降反射并提高高光指数；
  2. 官方 `composite*` 不能用 loose 覆盖（R605 已验证模型材质覆盖失效），改为**派生材质** `coord2map/city_comp3/5/7`：保留官方基贴图，改用「窗格=白、墙面=黑」的反相 alpha 蒙版作为 `$envmapmask`，只让窗玻璃反射城市；
  3. 先 Test A（少量机位快速验证分级参数）→ Test B（派生材质 + 烘焙 + 12 机位对照）→ 主线生成器接入自检与打包。

## 2. 代码与材质改动

### 2.1 7 个 coord2map 哑光立面 VMT（R611 最终参数）

| 文件 | `$phongexponent` 旧→新 | `$phongboost` 旧→新 | `$envmaptint` 旧→新 |
|---|---|---|---|
| `materials/coord2map/tower_clad.vmt` | 26→48 | 0.20→0.12 | 缺省→[0.06 0.07 0.09] |
| `materials/coord2map/frame_alu.vmt` | 30→64 | 0.22→0.12 | 缺省→[0.08 0.09 0.10] |
| `materials/coord2map/metal_panel.vmt` | 24→56 | 0.18→0.10 | 缺省→[0.06 0.07 0.08] |
| `materials/coord2map/shopfront.vmt` | 18→48 | 0.15→0.08 | 缺省→[0.06 0.06 0.07] |
| `materials/coord2map/metal_roof_charcoal.vmt` | 26→48 | 0.20→0.12 | 缺省→[0.05 0.06 0.07] |
| `materials/coord2map/metal_roof_slate.vmt` | 10→40 | 0.10→0.08 | [0.40 0.45 0.50]→[0.06 0.07 0.08] |
| `materials/coord2map/metal_roof_graphite.vmt` | 22→48 | 0.18→0.10 | 缺省→[0.05 0.05 0.06] |

- `materials/coord2map/curtain_glass.vmt` 未改（玻璃仍为 `$envmaptint [0.34 0.43 0.55]`、`$phongexponent 160`、`$phongboost 0.85`），保证玻璃反射保留。

### 2.2 新增派生幕墙材质（VMT + 窗格蒙版 VTF）

- 仓库新增 `materials/coord2map/city_comp3.vmt` / `city_comp5.vmt` / `city_comp7.vmt`：
  - `$baseTexture` 分别指向 `buildings/composite003/005/007`；
  - `$envmap "env_cubemap"`；`$envmapmask "coord2map/city_comp{3,5,7}_mask"`；`$envmaptint [0.30 0.34 0.40]`；
  - **不使用官方 `$basealphaenvmapmask`**，避免混凝土带/窗框整片反射。
- 新增 `tool/make_r611_comp_masks.py`（全中文注释）：
  - 从游戏 `left4dead2/pak01_dir.vpk` 读取官方 `buildings/composite00{3,5,7}.vtf`；
  - 取 alpha 反相（官方 alpha 白=墙面/窗框、黑=窗格 → 反相后白=窗格）+ 高斯模糊 0.6；
  - 写 512² BGR888 **VTF 7.4**（踩坑：srctools 默认写 7.5，L4D2 报 `invalid minor version` / `Error reading texture header`，必须显式 `version=(7,4)`）；
  - 默认同时写仓库 `materials/coord2map` 与游戏 loose，`--only-repo` 只写仓库。
  - 输出统计（`_r611_cubemap_tier/logs/make_masks.log`）：`city_comp3_mask` 官方 alpha 白位 58.0%、反相均值 0.412；`city_comp5_mask` 64.2% / 0.351；`city_comp7_mask` 47.9% / 0.521；三张均 512×512、1,048,796 B。
- VTF 受仓库 `.gitignore` 规则不入库（仓库只收 VMT 文本与生成脚本），主线已补自动生成/自检（见 §4）。

### 2.3 生成器与打包接入

- `tool/lib/city_center.mjs`：`MAT_COMP3/5/7` 从 `buildings/composite003/005/007` 改为 `coord2map/city_comp3/5/7`，并更新头注释。
- `tool/coord2map.mjs`：
  1. 城市图生成前自动检查 `materials/coord2map/city_comp{3,5,7}_mask.vtf`，缺失时调用 `tool/make_r611_comp_masks.py --only-repo --game <game>` 重建；
  2. `cityPropAssets` 增加 7 个改参 VMT + 3 个派生幕墙 VMT + 3 个蒙版 VTF，随 `<map>.assets/materials/coord2map` 进最终 VPK（campaign builder 会拷贝 assets）；
  3. 自定义材质自检追加派生幕墙 VMT/蒙版存在性检查（缺 VTF 时 vbsp 不报错但进图反射/贴图异常）。
- 主线生成烟测（不编译，`_r611_cubemap_tier/logs/gen_test.log`，产物 `_r611_cubemap_tier/gen_test/`）：
  - `GEN_EXIT=0`；VMF 中 `coord2map/city_comp3` 56 处、`city_comp5` 112 处、`city_comp7` 112 处，官方 `buildings/composite003/005/007` 均为 0 处；VMF 14,282,342 B；
  - `gen_test/city_c1.assets/materials/coord2map` 含全部 13 个 R611 文件 + 既有 R605 资产，日志输出「城市道具/饰面材质与派生模型：21 个」。

## 3. Test A 与 Test B 验证

### 3.1 Test A（分级参数，6 机位快速验证）

- 在游戏 loose 写入 7 个 VMT 测试参数 + 临时 3 个官方 composite loose VMT，复用 R610 `verify_pre12` BSP 拍 6 机位（`entry_close` 前/右/上、`lobby` 前/左/右）。6/6 ok、判废 0。
- 数值（`_r611_cubemap_tier/logs/run_wide_test_a.json`，基线/R610/Test A 亮度）：entry 前 96.8/112.2/99.0，entry 右 101.1/116.0/103.5，entry 上 75.3/86.5/77.1，lobby 前 92.8/101.2/95.1，lobby 左 102.5/105.5/103.9，lobby 右 100.3/118.8/102.2。高频拉普拉斯 std 基本回到基线（entry 前 23.95/35.97/24.08）。
- 目检：R610 的暖橙泛色与砂砾闪点消除，橱窗/塔楼玻璃反射保留。结论：Test A 参数有效；官方 composite loose 覆盖不可靠且不可作为主线方案，转派生材质（Test B）。

### 3.2 Test B 编译、烘焙、拍摄链路

- VMF：取 R610 测试 VMF，按 VMF 文本把 `buildings/composite003→coord2map/city_comp3`（56 处）、`005→city_comp5`（112 处）、`007→city_comp7`（112 处），输出 `_r611_cubemap_tier/gen/city_c1_cmtest.vmf`。
- 编译（`tool/build_stage_compile.ps1`，日志 `_r611_cubemap_tier/logs/compile_b.log`）：
  - vbsp 第 2–6 次崩溃 0xC0000005 重试（已知 small block heap 问题），最终 16.9s 产出 8,616,236 B 中间 BSP；无 material not found；
  - vvis 15.8s；vrad 因 HDR 块非空不同回退 `-both`，405.4s；
  - 编译 BSP：`gen/city_c1_cmtest.bsp` 42,419,540 B，MD5 `A586A84AD13B36D77674778049760D47`。
- 游戏内烘焙（`scripts/run_bake_b.ps1` + `cfg/r611_keys.cfg`/`r611_cubemap.cfg`，日志 `logs/run_bake_b_progress.log`、`logs/console_bake_b.log`）：
  - 首轮失败原因 1：VTF 被写成 7.5 → L4D2 报 `Encountered VTF file with an invalid minor version!` / `Error reading texture header "materials/coord2map/city_comp7_mask.vtf"`；改 `version=(7,4)` 重生成后错误消失（旧日志归档 `logs/failed_bake_vtf75/`）。
  - 首轮失败原因 2：游戏窗口被浏览器抢前台，`F7/F5` 按键未达；修复为 `AttachThreadInput` 强抢前台 + 点击窗口中心拿焦点 + `MapVirtualKey` 扫描码发送按键（旧日志归档 `logs/failed_bake_nofocus/`）。
  - 最终：F7 自检、F5 配置、F6 `buildcubemaps` 成功，16/16 点（`R611_F7_KEY_OK`、`F5_TRACE=True`、`sample 16/16`）；BSP 42,419,540→**62,264,144 B**，MD5 **`EEE37194AB998183E2C9ED355AE1D2E2`**，保存 `gen/city_c1_cmtest_baked.bsp`。
  - 烘焙审计（`tool/r610_env_cubemaps.py audit --bsp ...`，输出 `logs/audit_baked.log`）：`CUBEMAPS count=16 sizes={8:16}`（128px）；`PAKFILE total=167 vmt=132 vtf=34 other=1 bad_vtf_magic=0`；`VTF_SIZES {9832:17, 76528:1, 1223416:16}`；被 patch 的 13 类材质中 `coord2map/city_comp3` 7 处、`city_comp5` 8 处、`city_comp7` 9 处，官方 `buildings/composite*` 不再出现在 patch 列表。
  - NAV 补丁：`gen/city_c1_cmtest_baked.nav` 15,286,622 B，头 offset12=62,264,144。
- 12 机位拍摄验证 BSP：用 `mk_chain36.py --base baked.bsp --plan plan_r605_pre12.json --dst verify_pre12/city_c1_cmtest.bsp --markers --no-disable` 注入 12 站+WARM → 62,268,021 B，MD5 **`CBC2E6FFFFF32C4CDBCD4044A34E8DB6`**；NAV 重打至头 offset12=62,268,021（`verify_pre12/city_c1_cmtest.nav` 15,286,622 B）。
  - **踩坑**：首次拍摄误把未注入机位的 baked BSP 留在游戏 maps，r526 拍到出生点（无 HUD 关闭/无 pvc），已归档 `_archive_pre_r611/test_b_plainmap_aborted`；确认 `maps/city_c1_cmtest.bsp` MD5=`CBC2E6...` 后重拍得到 12/12 ok、判废 0（`shots/test_b/run_wide.json`，脚本日志 `shots/test_b/_shoot_*.log`）。

### 3.3 Test B 12 机位量化对照（基线=R605 同机位，R610=烘焙原版，B=派生幕墙+分级）

数据：`_r611_cubemap_tier/logs/compare_testb.json`；亮度为 0–255 均值，`MAD` 为全图平均绝对差，`lap` 为 1280×720 灰度拉普拉斯高频 std。

| 机位 | 亮度 基线→R610→B | any250 B | 暗片 B | lap 基线/R610/B | MAD vs R610 |
|---|---|---|---|---|---|
| entry_close 前 | 96.8→112.2→**98.9** | 1.3% | 1.3% | 22.64/27.81/**22.51** | 15.68 |
| entry_close 左 | 97.4→103.3→**98.0** | 1.5% | 3.5% | 26.82/29.39/**25.78** | 8.73 |
| entry_close 后 | 108.0→114.7→**108.8** | 2.1% | 2.1% | 25.71/27.68/**24.70** | 8.93 |
| entry_close 右 | 101.1→116.0→**103.1** | 1.4% | 0.9% | 19.15/24.04/**18.92** | 15.81 |
| entry_close 上 | 75.3→86.5→**77.0** | 1.3% | 5.9% | 22.63/26.97/**22.40** | 12.38 |
| entry_close 下 | 118.9→129.8→**120.6** | 0.9% | 0.8% | 22.41/25.63/**22.29** | 11.50 |
| lobby 前 | 92.8→101.2→**95.1** | 2.1% | 0.3% | 17.41/18.33/**16.99** | 11.37 |
| lobby 左 | 102.5→105.5→**104.7** | 1.4% | 0.8% | 18.22/21.43/**17.75** | 11.38 |
| lobby 后 | 97.6→103.2→**100.2** | 1.8% | 0.3% | 17.79/19.35/**17.45** | 14.21 |
| lobby 右 | 100.3→118.8→**102.8** | 6.5% | 0.6% | 14.71/18.52/**14.42** | 21.97 |
| lobby 上 | 72.3→82.4→**74.4** | 0.3% | 0.2% | 16.07/16.46/**15.70** | 10.32 |
| lobby 下 | 104.2→106.6→**104.7** | 0.1% | 0.8% | 13.83/13.83/**13.65** | 6.67 |

- 汇总：12 机位组均亮度 基线 **97.27** → R610 **106.68** → Test B **99.02**（较基线 +1.75，较 R610 -7.66）；判废 0；B 最曝 any250 **6.5%**（基线 6.4%、R610 4.5%），B 暗片最大 **5.9%**（基线 6.0%、R610 6.2%），无过曝/暗片回退；全图平均 MAD vs 基线 **3.94**、vs R610 **12.41**；拉普拉斯高频 std 均值 **19.78 / 22.45 / 19.38**（B 回到基线略低 2%）。
- 目检（已 Read 图片）：
  - 拼板 `preview/test_b/sheet_entry_close.jpg`、`sheet_lobby.jpg`：12 机位构图/亮度正常，玻璃塔楼与橱窗仍有反射，无蓝紫/红黑缺失材质；
  - 1:1 三行裁切 `preview/crops/testb_comp_front_3rows.jpg`：R610 中间行右侧混凝土/铝板柱密布白色砂砾闪点，B 行恢复基线干净；玻璃门廊招牌倒影保留；
  - `testb_comp_back_3rows.jpg`：复合楼立面在 R610 起白点/湿亮噪点，B 行干净并保留窗格细节；
  - `testb_glass_lobby_f_3rows.jpg`：R610 左墙深色面被映成暖橙加点状高光，B 行与基线一致深灰干净，橱窗玻璃内仍有便利店招牌/霓虹倒影；
  - `testb_glass_entry_r_3rows.jpg`：玻璃幕墙与入口反射保留，无 R610 噪点。
- 拍摄 console（`_r611_cubemap_tier/logs/console_shoot_test_b.log`，90 行）：无 Error/FATAL/leaked/VTF invalid；仅历史良性项（`Can't find target of train TruckPath01`、`ChromeHTMLController`、`Invalid counterterrorist spawnpoint`×10、`nav_show_area_info`/`rr_thenany_score_slop` 提示）。

## 4. 主线接入状态与下一批

- **已完成（代码层）**：派生幕墙 VMT + 蒙版生成脚本 + `city_center.mjs` 材质改名 + `coord2map.mjs` 自动补蒙版/资产打包/自检；不编译生成烟测通过；Test B 验证了「派生幕墙 + 分级参数 + 烘焙」的视觉效果。
- **未完成（下一批 R612 主线）**：正式 `city_c1/c2/c3` 仍为 R609 产物，尚未用 R611 材质重新生成/编译/烘焙。主线重建必须按 R610 报告 §4.4 的固化流水线：`生成(VMF/assets) → 编译 → 以正式或临时图名注入 16 env_cubemap → 游戏内烘焙 → 拷回校验 MD5/大小 → 重打 NAV(头 offset12=新 BSP 长度) → 静态门禁 → 12/36 机位实拍 → 打包战役 VPK`；注意烘焙脚本必须用 R611 验证过的强制前台+点击中心+扫描码方案，且每图每次光照/几何变化都要重烘（约 +20MB/图）。
- 旧欠项保持：`TruckPath01` 缺失小修、M26 第二废车厢/第二组真锁钥、default cubemap 警告（良性）、Q6 216 全量/总回归/GitHub 推送。

## 5. 证据路径

- 源码：`materials/coord2map/{tower_clad,frame_alu,metal_panel,shopfront,metal_roof_charcoal,metal_roof_slate,metal_roof_graphite}.vmt`、`materials/coord2map/city_comp{3,5,7}.vmt`、`tool/make_r611_comp_masks.py`、`tool/lib/city_center.mjs`、`tool/coord2map.mjs`。
- 生成烟测：`_r611_cubemap_tier/gen_test/city_c1.vmf`、`gen_test/city_c1.assets/materials/coord2map/`、`logs/gen_test.log`。
- Test A：`_r611_cubemap_tier/logs/run_wide_test_a.json`；Test A 图片归档 `_archive_pre_r611/test_a_shots`、`test_a_crops`（原 `shots/test_a` 目录保留）。
- Test B：`_r611_cubemap_tier/gen/city_c1_cmtest.{vmf,bsp,nav}`、`gen/city_c1_cmtest_baked.{bsp,nav}`、`verify_pre12/city_c1_cmtest.{bsp,nav,bsp.sched.json}`；日志 `logs/{compile_b.log,run_bake_b_progress.log,console_bake_b.log,console_shoot_test_b.log,compare_testb.json,make_masks.log}`；拍摄 `shots/test_b/`（12 PNG + run_wide.json + `_shoot_*.log`）；拼板 `preview/test_b/sheet_*.jpg`、裁切 `preview/crops/testb_*_3rows.jpg`。
- 归档：`_archive_pre_r611/`（旧 7.5 VTF 失败日志、无焦点失败日志未动；图片归档 `test_b_plainmap_aborted`、`diag`、`test_a_crops`、`test_a_shots`、`r610_preview` 等）；游戏临时文件 `_r611_cubemap_tier/tmp_game_archive/{maps,cfg}`。
- 活动证据图片计数：`_r603_city_c1/c2/c3`（104+75+75）+ `_r608_metro_c1/c2`（72+72）+ `_r609_metro_c3`（72）+ `_r610_cubemap`（13）+ `_r611_cubemap_tier`（18）= **500**（符合上限 500，超出的旧图已 Move-Item 归档）。

## 6. 信心指数

- **8.5/10**：Test B 烘焙/12 机位数据/MAD/hash/NAV 头/生成烟测均有可复核文件，目检已做；扣分项：正式三图尚未重建与烘焙，VMT 参数的最优值仍属实验定版（后续主线实拍可再微调），`r611` 烘焙一次成功但仅单图验证。