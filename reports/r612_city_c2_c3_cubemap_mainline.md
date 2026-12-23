# R612B：city_c2 / city_c3 正式主线 16 点 env_cubemap 烘焙与 54 机位验收

- 日期：2026-12-23
- 结论：**city_c2、city_c3 已按 R612A 同一流程完成正式主线重建与 16 点 real cubemap 烘焙；两图 54/54 关键机位实拍判废 0、24 项质量门禁均 100/100（23 PASS + 1 既有 fog NOT_MET + 1 INFO）、drawings 25/25、city 探针 14/16（既有 P10 fog 与未拍电梯 P11）；city 三图正式主线至此全部重烘焙齐套。**
- 证据根：`D:\L4D2_Work\_r612_cubemap_mainline\c2\`、`D:\L4D2_Work\_r612_cubemap_mainline\c3\`
- 本地提交：仅新增本报告（见 `git log -1`），未 push。R612A `city_c1` 报告已在前轮提交 `5741253`。
- 战役 VPK 重打：本报告落盘后已按同管线完成三图战役 VPK 打包与字节级校验（见第 7 节），未安装进游戏做选图实测。

## 1. 目标与范围

1. 对 `city_c2`（seed 2002）与 `city_c3`（seed 3004）沿用 R605/R601 原参数重建正式三图，含 R611 材质分级与 `city_comp{3,5,7}` 派生 composite 幕墙。
2. 两图各自注入 16 个 `env_cubemap` 点（`cubemapsize=8`），完成游戏内 buildcubemaps 烘焙，并以烘焙 BSP 作为正式成品。
3. 复用各自 R605 几何 NAV，仅按烘焙后 BSP 长度补丁头部大小字段；跑 drawings 25 项 + gate 24/25 项 + city 探针，并重拍 key54 全部 54 机位做 R605 基线与 R612 新版 1:1 对照。
4. 不引入几何变更，不改生成器代码；本轮全部为正式产物重建、证据收集与清理归档。

## 2. 生成与注入

### 2.1 city_c2

- 参数沿用 R601 c2：`--center 22.817,108.3665 --radius 120 --seed 2002 --name city_c2 --no-osm --terrain proc --flat-ground --curbs --crosswalks --time-of-day night --weather clear --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88 --no-compile`。
- `GEN_EXIT=0`；`BRUSH-AUDIT solids=7938 faces=47356 dupPlanes=0 boundsOut=0 maxCoord=7463`；资产「城市道具/饰面材质与派生模型：21 个」。
- 生成 VMF `gen\city_c2.pre_cubemap.vmf` 13,911,994 B；材质计数 `city_comp3/5/7=56/112/112`、官方 `buildings/composite*` 0。
- 注入后 `gen\city_c2.vmf` 14,542,798 B，`env_cubemap` 实体 16 个。

### 2.2 city_c3

- 参数沿用 R601 c3：同上，`--seed 3004 --name city_c3 ... --wash-light 720 --no-compile`。
- `GEN_EXIT=0`；`BRUSH-AUDIT solids=8187 faces=48850 dupPlanes=0 boundsOut=0 maxCoord=7463`；资产 21 个。
- 生成 VMF `gen\city_c3.pre_cubemap.vmf` 14,365,249 B；材质计数 `city_comp3/5/7=56/112/112`、官方 composite 0；注入后 `gen\city_c3.vmf` 15,016,225 B，`env_cubemap` 16 个。

## 3. 编译、审计与烘焙

| 步骤 | city_c2 | city_c3 |
|---|---|---|
| vbsp | 6 次 `0xC0000005` 重试后成功 15.3s，8,221,012 B | 6 次 `0xC0000005` 重试后成功 16.6s，8,679,460 B |
| vvis | 10.9s，numportals=13055 | 16.2s，numportals=15267 |
| vrad | `-both` 343.0s | `-both` 417.9s（首次非全文日志回退 `-both`） |
| 编译 BSP | **39,546,932 B**，MD5 `F199708A8C15E46B81C9FDA33DDEF591` | **43,547,940 B**，MD5 `58464BF8CBD2FA2C98AD21997844B53E` |
| 三阶段日志坏匹配 | 0 | 0 |
| 烘焙 | `bake_city.ps1` 首次通过，F7/F5/sample 16/16，23s | `bake_city.ps1` 首次通过，F7/F5/sample 16/16，23s（t=20s 已 16/16） |
| 烘焙 BSP | **59,391,456 B**，MD5 `ED9EE433691EAE9CCB6C30D2DF20FBEA` | **63,392,188 B**，MD5 `754830112AF0340A56E85405C6569621` |

- 证据：`c2\logs\{compile_r612.log,run_bake_progress.log,console_bake.log,audit_pre_bake.log,audit_baked.log}`、`c2\gen\stage_logs\`；`c3\logs\...` 同结构、`c3\gen\stage_logs\`。
- 编译后审计（`r610_env_cubemaps.py audit`）：
  - c2：`CUBEMAPS count=16 sizes={8: 16}`；pre-bake `PAKFILE total=165 = 131vmt+34vtf+0other bad_vtf_magic=0`；baked `PAKFILE total=166 = 131vmt+34vtf+1other bad_vtf_magic=0`、`VTF_SIZES {9832:17, 76528:1, 1223416:16}`；`PATCHED_BASE_CLASSES 13`（`city_comp3/5/7=7/8/9` 等）。
  - c3：`CUBEMAPS count=16 sizes={8: 16}`；pre-bake `PAKFILE total=166 = 132vmt+34vtf+0other bad_vtf_magic=0`；baked `PAKFILE total=167 = 132vmt+34vtf+1other bad_vtf_magic=0`、`VTF_SIZES {9832:17, 76528:1, 1223416:16}`；`PATCHED_BASE_CLASSES 13`（`city_comp3/5/7=7/8/9` 等）。
- 烘焙 console 复核：c2 `console_bake.log` 坏匹配 0；c3 `console_bake.log` 139 行，其中良性 `Invalid counterterrorist spawnpoint` 32 行（游戏引擎统一出生点提示，含 "counterterrorist" 子串会被粗匹配误命中），剔除后真实 Error/FATAL/leaked/VTF 坏匹配 **0**；`R612_F7_KEY_OK`、`[R612] client bcv=1 spec=0` 均出现。
- 产物推进：c2 编译 BSP 留 `gen\city_c2.pre_bake.bsp`，`gen\city_c2.bsp` 与 `gen\city_c2.baked.bsp` 同为 59,391,456 B；c3 编译 BSP 留 `gen\city_c3.pre_bake.bsp`，`gen\city_c3.bsp` 与 `gen\city_c3.baked.bsp` 同为 63,392,188 B。

## 4. NAV 与门禁

| 项目 | city_c2 | city_c3 |
|---|---|---|
| NAV 补丁 | old=38,178,408 → new=59,391,456，`gen\patched\city_c2.nav` 16,601,674 B | old=42,100,120 → new=63,392,188，`gen\patched\city_c3.nav` 16,182,346 B，MD5 `B03AE75262385B72CFE4352A0DA50BC4` |
| NAV 连通率 | areas=8886 comps=91 main=**97.68%** outside=206 | areas=8993 comps=95 main=**97.14%** outside=257 |
| drawings 探针 | pass=25 / fail=0 | pass=25 / fail=0 |
| gate | **100/100**，PASS 23 / NOT_MET 1 / INFO 1 | **100/100**，PASS 23 / NOT_MET 1 / INFO 1 |
| gate 细项 | 过曝最差 1.48%，最暗 mean 42.93，暗片 0/54，determinism match=3 | 过曝最差 2.60%，最暗 mean 42.33，暗片 0/54，determinism match=3 |
| city 探针 | 14/16 PASS | 14/16 PASS |

- 证据：`c2\{gate_r612.json,gate_r612.results.json,drawings_r612.json,city_probe_r612.json,nav_stats.json,logs\gate_r612.log,logs\probe_r612.log,logs\drawings_r612.log}`；c3 同结构。
- 两图唯一 NOT_MET 均为既有 `fog.end>=0.55*短边`（0.487 = fogend 7,271u / 短边 14,926u），与 R605 基线同项同值，非本轮回归。
- city 探针两项 FAIL 同 R612A：P10 为上述既有 fog；P11 因本轮仅拍 key54 54 张、原 R605 `shots\elev12` 12 张已归档至 `_archive_pre_r612`，电梯实拍 0 张，非内容回归。

## 5. 54 机位实拍与对照

- 流程：`run_shoot_city.ps1` 基于烘焙 BSP 注入 key54 机位 → verify NAV 按 marker BSP 大小重打 → 实拍 54 张 → 生成 9 张六向拼板 → finally 恢复 `sgmb_city_c2/c3.bsp` 为正式成品。两图均输出 `RESTORED final city_c2 bsp match=True` / `RESTORED final city_c3 bsp match=True`、`ALL_r612_r612c2/c3_SHOOT_DONE`。
- c3 拍摄 `console.log` 169 行，剔除良性出生点提示后真实坏匹配 **0**；c2 拍摄 console 后续被 c3 烘焙启动覆盖，未单独复核，已有记录以 c2 `shoot_wrapper.log`、54/54 实拍结果和 `console_bake.log` 为准。
- 量化（`compare_c2.json`、`compare_c3.json`，54 行逐机位）：

| 指标 | city_c2 R605→R612B | city_c3 R605→R612B |
|---|---|---|
| 组均亮度 | 80.18 → **82.45**（+2.27） | 80.15 → **82.51**（+2.36） |
| 暗片最大占比 | 28.7% → 21.9% | 31.7% → 20.8% |
| 过曝最大占比 | 7.8% → 7.7% | 5.7% → 5.6% |
| 判废 not_ok | 0 → 0 | 0 → 0 |
| 平均 MAD vs 基线 | 4.50 | 4.65 |
| 拉普拉斯高频 std 均值 | 21.46 → 21.29 | 21.94 → 21.79 |

- c2 行级代表值：`entry_close 前` 94.3→96.3、`lobby 前` 92.0→94.6、`hero_plaza 前` 94.2→95.3、`east_aerial 下` 48.2→54.9（最大行差 +6.7）、`f8_obs 上` 53.0→63.6。
- c3 行级代表值：`entry_close 前` 97.1→99.2、`lobby 前` 92.7→95.0、`hero_plaza 前` 97.8→99.1、`east_aerial 下` 54.0→60.2、`f8_obs 上` 52.8→63.9（最大行差 +11.1）。
- 目检（已 Read）：
  - c2：`preview\key54\s2_hero_plaza.jpg`、`s3_entry_close.jpg`、`s8_lobby.jpg`、`preview\crops\compare_hero_plaza_前.jpg`：幕墙/橱窗/玻璃反射保留，未见 R611 Test A 噪点或暖橙泛色，无缺失材质，新版仅轻微提亮玻璃与深色立面。
  - c3：`preview\key54\s2_hero_plaza.jpg`、`s3_entry_close.jpg`、`s8_lobby.jpg`、`preview\crops\compare_hero_plaza_前.jpg`：广场花箱/灯柱/店铺灯带正常，玻璃倒影与暖色大堂竖条灯正常，未见复合楼砂砾闪点、湿亮噪点或黑面；对照图（上 R605 / 下 R612B）仅轻微提亮玻璃与立面。
  - c3 另存 5 张 1:1 裁切：`preview\crops\compare_{hero_plaza,entry_close,lobby,east_aerial}_前.jpg` 与 `compare_f8_obs_上.jpg`。

## 6. 清理、图片上限与残余

- c2：游戏临时 `maps\city_c2.{bsp,nav}`、`cfg\r612_{keys,cubemap}.cfg` 已归档 `c2\tmp_game_archive\`；无 loose `city_c2.*` 残留。
- c3：游戏临时 `maps\city_c3.bsp`、`cfg\r612_{keys,cubemap}.cfg` 已归档 `c3\tmp_game_archive\`；`maps\city_c3.*` 0 个、`cfg\r612_*` 0 个；`sgmb_city_c3.bsp/.nav` 与正式成品 MD5 一致。
- 无 `left4dead2 / hl2 / vbsp / vvis / vrad` 进程残留。
- 旧图移动归档（`Move-Item`，未永久删）至 `D:\L4D2_Work\_archive_pre_r612\`：c2 `shots\key54_r605` 54 张、c3 `shots\elev12` 12 张、c3 `preview\key54_r605` 9 张、c3 `shots\key54_r605` 54 张；连同本目录原有 `elev12` 等归档，均保留可取回。
- 活动证据目录实点 **432 张**（`_r603_city_c1/c2/c3` = 0+0+0，`_r608_metro_c1/c2` 72+72，`_r609_metro_c3` 72，`_r610` 0，`_r611` 12，`_r612` 204 = 432），≤500 上限。

## 7. 下一步与未完成项

1. **三图战役 VPK 已重打完成（结构/字节级校验通过）**：
   - 旧 `city_r563_campaign.vpk` 仍是 R563 小体积旧图，不能沿用；R612 新建独立包 `D:\L4D2_Work\_r612_cubemap_mainline\campaign_pack\city_r612_campaign.vpk`，**233,115,239 B**，SHA256 `33396D52A3F7E3A4DBC34DA977461FA5228FFEC59CF6BCEFC3042CFCABC9696C`。
   - 打包入口：`tool\pack_campaign_vpk.ps1` 的 `ValidateSet`/文案映射不含 `city`，且其材质包路径为旧 `maps\_pack_island\materials`，本轮未直接改该脚本（避免影响其他主题）；按 R563 既有“addon 目录 + vpk.exe”路径在 `campaign_pack\city_r612_campaign\` 准备 `addoninfo.txt`、`maps\city_c{1,2,3}.{bsp,nav}`、`missions\city_r612.txt`，`vpk.exe city_r612_campaign` 打包（`vpk_build.log`，退出码 0）。
   - 校验（`campaign_pack\verify_city_r612.json` + `srctools.vpk.VPK`）：包内恰 8 个文件 = `addoninfo.txt` + 3 BSP + 3 NAV + `missions/city_r612.txt`，无缺无多；3 BSP 与 3 NAV 逐字节 SHA256 与 R612 最终成品完全一致（c1 62,260,036 / c2 59,391,456 / c3 63,392,188 B；NAV 15,286,622 / 16,601,674 / 16,182,346 B）；mission `Name=cityr612`，章节映射 `city_c1→city_c2→city_c3` 完整。
   - 与 R563 同口径：**未安装进游戏 addons 做“进游戏选图”实测**（旧 R563 亦只做结构与字节级校验）；但注意本 VPK 仅含地图/NAV/mission/addoninfo，不含 `city_cX.assets` 材质/模型，运行依赖游戏目录现有 loose `coord2map` 材质与本机资产安装，对外分发前需另做材质资产并入或安装说明。
2. 是否补拍电梯 12 张使 city 探针 P11 复绿待统筹；若补拍并按新尺寸重打，需同步重打 VPK。
3. M26 第二废车厢/第二组真锁钥、city `TruckPath01` 缺失小修、Q6 216 全量实拍、最终 VPK/GitHub 隐私清洗仍未到时机。
4. 三图正式主线已齐：c1 62,260,036 B / c2 59,391,456 B / c3 63,392,188 B，均 16 点 env_cubemap 烘焙并 gate 100/100、54/54 判废 0。

信心指数：9.3/10（c2/c3 各自编译、烘焙、审计、NAV、54 实拍、门禁、探针与目检均有原始日志和 JSON 对应；c2 拍摄期 `console.log` 被后续 c3 烘焙覆盖这一证据缺口已在正文披露；战役 VPK 已字节级校验但未做游戏内选图实测）。