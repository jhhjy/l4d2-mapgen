# R612A：city_c1 正式主线 16 点 env_cubemap 烘焙、材质分级与 54 机位验收

- 日期：2026-12-23
- 结论：**city_c1 正式主线完成 R611 派生幕墙/材质分级的落图与 16 点 real cubemap 烘焙，54/54 关键机位实拍判废 0，24 项质量门禁 100/100（23 PASS + 1 既有 NOT_MET + 1 INFO，与 R605 基线一致）**；c2/c3 尚未重建，R612 余量转下一轮 R612B。
- 工作目录（证据根）：`D:\L4D2_Work\_r612_cubemap_mainline\c1\`
- 本地提交：本轮仅新增本报告（见 `git log -1`），未 push。

## 1. 目标与范围

1. 用 R611 已接入的材质分级与派生 composite 幕墙（`coord2map/city_comp{3,5,7}`）重建正式 `city_c1`。
2. 在最终 VMF 注入 16 个 `env_cubemap` 点（`cubemapsize=8`），完成真实烘焙并把烘焙后的 BSP 作为正式成品。
3. 重打 NAV 大小字段，跑 drawings 25 项 + gate 24/25 项 + city 探针，并重拍 key54 全部 54 机位做基线（R605）与新版（R612A）对照。
4. 不引入几何变更；NAV 几何可复用 R605 `gen.nav`，仅将头部 BSP 大小字段从旧值改为烘焙后大小。

## 2. 生成与注入

- 生成参数沿用 R605 c1：`--center 22.817,108.3665 --radius 120 --seed 2001 --name city_c1 --no-osm --terrain proc --flat-ground --curbs --crosswalks --time-of-day night --weather clear --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88 --no-compile`。
- 生成日志：`logs\gen_r612.log`，`GEN_EXIT=0`；`BRUSH-AUDIT solids=8141 faces=48574 dupPlanes=0 boundsOut=0 maxCoord=7463`；资产「城市道具/饰面材质与派生模型：21 个」。
- 生成 VMF：`gen\city_c1.pre_cubemap.vmf` 14,282,342 B；材质计数 `coord2map/city_comp3=56`、`city_comp5=112`、`city_comp7=112`、官方 `buildings/composite*` 实测 `0`。
- `r610_env_cubemaps.py inject --size 8`：16 点注入后 `gen\city_c1.vmf` 14,929,771 B，`env_cubemap` 实体 16 个。

## 3. 编译、审计与烘焙

| 步骤 | 结果 | 证据 |
|---|---|---|
| vbsp | 6 次 0xC0000005 后成功，16.6s，BSP 8,612,168 B | `logs\compile_r612.log`、`gen\stage_logs\vbsp_city_c1.retry5.log` |
| vvis | 15.9s，numportals=14920 | `gen\stage_logs\vvis_city_c1.log` |
| vrad | `-both` 410.0s | `gen\stage_logs\vrad_city_c1.log.both` |
| 编译后 BSP | **42,415,472 B**，MD5 `8F8E81A09569DD4B22A06373313EC608`，日志坏匹配 0 | `logs\audit_pre_bake.log` |
| 烘焙 | F7/F5/F6 首次成功：`MAP_READY=True after=23s`、`F7_OK=True`、`F5_TRACE=True`、`sample 16/16`、总 23s | `logs\run_bake_progress.log`、`logs\console_bake.log`（坏匹配 0） |
| 烘焙后 BSP | **62,260,036 B**，MD5 `276FD86A2DA310916BE5BA99652D83CA` | `gen\city_c1.baked.bsp`、`logs\audit_baked.log` |

烘焙后审计（`r610_env_cubemaps.py audit`，`logs/audit_baked.log`）：
- `CUBEMAPS count=16 sizes={8: 16}`，每点 resolution=128；
- `PAKFILE total=167 vmt=132 vtf=34 other=1 bad_vtf_magic=0`；
- `VTF_SIZES {9832:17, 76528:1, 1223416:16}`（16 张 cubemap 烘焙 VTF 各 1,223,416 B）；
- `PATCHED_BASE_CLASSES 13`，其中 `city_comp3=7`、`city_comp5=8`、`city_comp7=9`、`curtain_glass=16`、`frame_alu=16`、`tower_clad=16` 等，全部为 R611 生效材质。

产物推进：编译 BSP 留档 `gen\city_c1.pre_bake.bsp`，`gen\city_c1.bsp` 与 `gen\city_c1.baked.bsp` 同为 62,260,036 B / MD5 `276F…`；游戏 `sgmb_city_c1.bsp` 与 `gen\city_c1.bsp` 逐字节一致。

## 4. NAV 与门禁

- NAV 补丁（复用 R605 几何 NAV，仅改大小字段）：`old=41055220 → new=62260036`，输出 `gen\patched\city_c1.nav` 15,286,622 B；游戏 `sgmb_city_c1.nav` 与之一致（MD5 `1E843CF69C21112E9E6B3741A9FA6A38`）。
- 连通率：`areas=8944 comps=96 main=97.54% outside=220`（`logs/nav_gate_r612.log`）；`nav_gate` 仍以「连通块 96>8」判 FAIL，这是既有几何事实（R605 一致），NAV 主连通率 97.54% ≥95%。
- drawings 探针：`pass=25 / fail=0 / total=25`（`logs/drawings_r612.log`）。
- 24 项质量门禁：`QUALITY_SCORE = 100 / 100`，`PASS 23 / NOT_MET 1 / INFO 1`，退出码 0（`logs/gate_r612.log`、`gate_r612.json`）。
  - 唯一 NOT_MET 是既有 `fog.end>=0.55*短边`（0.487 = fogend 7,271u / 短边 14,926u），与 `_r603_city_c1\gate_r605.json` 同项同值，非本轮回归。
- city 探针：`PASS 14/16`（`city_probe_r612.json`）。两项 FAIL：
  - P10：`nav=0.9754 gate=100 not_met=1`，即上条既有 fog 未达项（R605 基线同为 FAIL）；
  - P11：电梯实拍序列 0 张——本轮只拍 key54 54 张，原 R605 `shots\elev12` 12 张已按图片上限归档至 `_archive_pre_r612\c1\shots\elev12`，不是内容回归；电梯/几何未改，如需 P11 通过可在下一轮补拍 12 张。

## 5. 54 机位实拍与对照

- 流程：`mk_chain36` 基于烘焙 BSP 注入 key54 机位 → NAV 同步到 verify BSP 大小 → `r526_shoot36.ps1` 实拍 → 恢复 `sgmb_city_c1.bsp` 为最终烘焙 BSP（MD5 一致，`RESTORED final city_c1 bsp match=True`）。
- 54/54 全 ok、判废 0；拍摄 console 164 行，`Error/FATAL/leaked/invalid VTF` 坏匹配 0。
- 量化（`logs\compare_c1.json`，54 行逐机位）：
  - 组均亮度：R605 基线 **80.63** → R612A **82.88**（+2.25）；最暗片均值 42.82；过曝最大 6.2%（基线 6.5%）；暗片最大 22.2%（基线 28.3%）；
  - 判废：基线 not_ok 0，R612A not_ok 0；
  - 平均 MAD vs 基线 **4.48**；拉普拉斯高频 std 均值 **22.34 → 22.20**（无新增砂砾噪点）；
  - 最大行级亮度差为 `f8_obs 上` +9.2（52.2→61.4），其余绝大多数在 ±5 内；`entry_close 前` 96.8→98.9、`lobby 前` 92.9→95.2、`hero_plaza 前` 101.2→102.6。
- 目检（已 Read 拼板与 1:1 对照）：
  - `preview\key54\s3_entry_close.jpg`、`s8_lobby.jpg`、`s2_hero_plaza.jpg`、`s6_east_aerial.jpg`：塔楼/幕墙/橱窗保留反射，无明显湿亮噪点；大堂竖条灯与窗外霓虹倒影连续；东侧俯瞰屋顶深色反射正常。
  - `preview\crops\compare_entry_close_前.jpg`、`compare_lobby_前.jpg`、`compare_hero_plaza_前.jpg`、`compare_east_aerial_前.jpg`、`compare_f8_obs_上.jpg`（上 R605 / 下 R612A）：新版仅轻微提亮玻璃与深色立面，未见 R611 Test A 的暖橙泛色或复合楼砂砾闪点，未出现缺失材质/黑面。

## 6. 清理、图片上限与残余

- 游戏临时 `maps\city_c1.{bsp,nav}` 和 `cfg\r612_{keys,cubemap}.cfg` 均 `Move-Item` 归档到 `c1\tmp_game_archive\`；游戏 `maps` 下 `city_c1.*` 为空，`sgmb_city_c1` 保留 R612A 成品；无 vbsp/vvis/vrad/left4dead2 进程残留。
- 旧图归档到 `D:\L4D2_Work\_archive_pre_r612\`（未永久删）：R605 中间批 `key54_r605pre`、`key54_r605pre2` 及其 preview、旧 `preview\key54_r605`、`dark_check.jpg`、旧 `shots\elev12`，R610 `shots\pre12`，R611 `preview\test_b`/`preview\crops`，R612 多余 crop 1 张。活动证据目录实点 **500 张**（`_r603_city_c1` 54 + c2 75 + c3 75 + metro 3×72 + `_r610` 0 + `_r611` 12 + `_r612` 68 = 500），≤500 上限。
- 说明：因归档移动，R611 报告中的 `preview\test_b`/`preview\crops` 可视化辅助路径已迁至 `_archive_pre_r612\r611\preview\...`，R611 的 12 张原始实拍仍保留在 `_r611_cubemap_tier\shots\test_b`；R611 结论与 `compare_testb.json` 不受影响。

## 7. 下一步（R612B）

1. 对 `city_c2`、`city_c3` 按同一流程重建（各自原 seed/参数→注入 16 点→编译→烘焙→NAV 补丁→gate→54 机位），注意图片上限仅余 0 张，每图开拍前先归档旧中间证据或轮换。
2. 三图完成后统一重打战役 VPK（当前尚未打包 R612 战役），并决定是否补拍电梯 12 张把 city 探针 P11 重新点亮；Q6 216 全量实拍、M26 第二废车厢/真锁钥、`TruckPath01` 小修仍在后。

信心指数：9.3/10（编译/烘焙/审计/NAV/54 实拍/门禁全部有原始日志与哈希对应；唯一不确定项是电梯 P11 证据沿用范围说明）。