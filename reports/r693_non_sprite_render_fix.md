# R693：四战役 12 图非 env_sprite 渲染特效收口（电台 env_glow + maze env_steam）

日期：2026-12-30（北京时间）｜类型：遗留渲染缺陷修复 + 学习线源码复核 + 实机验收｜执行：本机 Windows

## 1. 结论

- **修复范围**：开工只读审计确认两类残余渲染缺陷，集中在 maze / city / highrise / metro 四战役 12 图：
  1. `city_c3`、`highrise_c3`、`metro_c3` 各 1 个终点电台旧 `env_glow`（CSprite 兼容别名）：缺 `rendermode` 默认 Normal、3 分量 `rendercolor` 经 BSP 键序后 alpha 被清 0。学习线源码复核证实旧实体并非隐身，而是**不透明、未着色、写深度的面片**（中心白斑四角黑），属明显渲染缺陷。
  2. `maze_c1`、`maze_c3` 各 4 个 `env_steam`：缺 `InitialState`、误写无效键 `spawnrate` / `Opacity`，运行时 `m_bEmit=false`，实际完全不喷。
- **源码修复**（均带中文注释）：
  - `tool/coord2map.mjs` 两处（非灯塔分支 + 官方 `trigger_finale` 分支）：`env_glow` 改规范 `env_sprite`，`model="sprites/light_glow03.vmt"`、`rendermode="5"`、`rendercolor="255 220 120 200"`（4 分量）、`renderamt="200"`、`scale="2.5"`、`spawnflags="1"`、`GlowProxySize="8"`。
  - `tool/make_maze_alone.py`：`env_steam` 改合法键 `InitialState="1", Type="0", Rate="12", SpreadSpeed="15", JetLength="180", StartSize="12", EndSize="42", Speed="80", spawnflags="1"(Emissive), rendercolor="170 190 210 255"`，移除 `spawnrate`/`Opacity`；新增 `_steam_point_blocked`（srctools 喷口点固实体判定 + 喷流路径采样）与偏移表自动避让埋墙喷口。
- **实机修正记录**：首版电台光晕试 `sprites/glow01.vmt`，A/B 实拍发现贴图过暗几乎不可见，主代理按质量优先裁定换 `light_glow03.vmt` 并重编 city/highrise/metro；首轮 `env_steam` 非 Emissive 在暗红区几乎不可见，裁定全部加 `spawnflags=1` Emissive；首轮发现 `maze_c3` 原 `(700,2200,8)` 喷口位于世界固实体内，自动避让迁至 `(820,2200,8)`，其余 7 口不变。
- **验证**：四战役 12 图重建 `BUILD_EXIT=0`；12/12 复用基线 PAKFILE、12/12 `REUSE_NAV` 仅对齐头 `bsp_size`；静态审计 12/12 `all_ok`（旧 `env_glow` 3→0、8 个 `env_steam` 键全合法、3 个 alpha=200 电台光晕 `effA=157`）；BSP pakfile 审计 12/12 `0 issue`；实机五图探针全 PASS（24 个精灵 + 8 个蒸汽运行时读回命中，11 张 1280×720 截图逐张目检）；12 关成品 VPK console 复测 **12/12 PASS**；四套 VPK 重打包更新 `final_packages`。

## 2. 学习线关键结论（只读，不改源码/游戏/repo）

产物：`reports/r693_study_non_sprite_render_entities.md`、`reports/r693_study_sources.json`（56KB 报告 + 来源清单 + 只读探针脚本/贴图解码图位于 `_r693_study/`）。

- **CSprite 有效透明度**（Additive=5）：`最终叠加 = Tex.rgba × (R,G,B)/255 × effA/255`，`effA = trunc(brightness × m_clrRender.a / 255 + 0.5)`；`Spawn` 时 `brightness = GetRenderAlpha()`，因此编译期 alpha 会被平方：A=255→255、220→190、190→142、160→100、128→64。本轮电台光晕 4 分量 alpha=200 且 `renderamt=200`，`effA=157`。
- **键序纠偏**：实测 69/69 精灵 BSP 键序为 `renderamt` 在 `rendercolor` 前（BSP 键序约等于 VMF 逆序），VMF 将 `rendercolor` 写在 `renderamt` 前时后者覆盖 alpha；规范必须 `rendercolor` 第 4 分量 == `renderamt` == 目标 A。本轮电台光晕双写 200，避免 R692 式覆盖。
- **旧 env_glow 行为**：缺省 `rendermode` 为 Normal(0)，`CSprite` 兼容别名不会自动切成 additive；3 分量色经键序后 alpha=0 但 Normal 模式并不走透明度，结果是不透明未着色面片并写深度——这解释了为何旧图看起来像一块异常白色/黑色方块而非“隐身”。
- **env_steam 机制**：缺 `InitialState=1` 时 `m_bEmit=false`；`m_clrRender.a=255` 是粒子有效前提；`spawnflags=1` 走 Emissive 加法自光，暗区不被世界光压暗；`Rate`、`SpreadSpeed`、`JetLength`、`StartSize`、`EndSize`、`Speed`、`Type` 才是 `CSteamJet` 合法键，`spawnrate`/`Opacity` 无效。
- **其他实体**：`func_precipitation` 键序安全、`env_sun` 与 `prop_door_rotating_checkpoint` 无害，本轮未动。

## 3. 源码修复明细

| 文件 | 位置/实体 | 修改后关键键 |
|---|---|---|
| `tool/coord2map.mjs` | 电台光晕（非灯塔分支 + 官方 `trigger_finale` 分支） | `env_sprite`，`sprites/light_glow03.vmt`，`rendermode 5`，`rendercolor "255 220 120 200"`，`renderamt "200"`，`scale "2.5"`，`spawnflags "1"`，`GlowProxySize "8"` |
| `tool/make_maze_alone.py` | maze c1/c3 共 8 个 `env_steam` | `InitialState "1"`，`Type "0"`，`Rate "12"`，`SpreadSpeed "15"`，`JetLength "180"`，`StartSize "12"`，`EndSize "42"`，`Speed "80"`，`spawnflags "1"`，`rendercolor "170 190 210 255"`；新增 `_steam_point_blocked` 避让 |

## 4. 三轮迭代与主代理裁定

1. **R693a 灯光贴图 A/B**：首版 `sprites/glow01.vmt` 光晕实拍几乎不可见（贴图灰度太暗）；临时探针 A/B 对照 `light_glow03.vmt` 中心更亮、尺度合适，裁定换 `light_glow03.vmt` 并重编 city/highrise/metro（`run_build_r693b.ps1`）。
2. **蒸汽可见性**：首轮非 Emissive 蒸汽在 maze 暗红区被世界光压暗近乎不可见、且 `maze_c3` 一个喷口埋墙；裁定所有 `env_steam` 加 `spawnflags=1` Emissive，并在生成器加入喷口/喷流路径固实体避让（`_steam_point_blocked` 遍历 `vmf.brushes`，要求喷口及 +X 路径 `t=0,30,60,90,120,150` 均无遮挡）；`maze_c3` 原 `(700,2200,8)` 沿偏移表迁到 `(820,2200,8)`，重建 maze（`run_build_r693c.ps1`）。
3. **探针机位**：修正探针 `FxPickCam` 读取 trace 表的 `hit/fraction/startsolid`（而非返回值），`metro_c3` 收音机优先 −X100/z+10 候选，maze 蒸汽机位沿 −X 后退 100/z+60 俯视；三张 c3 电台探针用最终版脚本重跑选定清晰机位。

## 5. 构建 / PAK / NAV / 静态审计逐图结果

| 图 | 新 env_sprite | 新 env_steam | 最终 BSP 字节 | NAV 字节；复用 | PAK 条目 / DCT 引用 |
|---|---:|---:|---:|---|---|
| maze_c1 | 0 | 4 | 18,820,815 | 290,532；REUSE_NAV；头 +12 | 9 / 2 |
| maze_c2 | 0 | 0 | 17,846,055 | 434,461；REUSE_NAV；头 +12 | 10 / 2 |
| maze_c3 | 0 | 4 | 27,595,040 | 205,179；REUSE_NAV；头 +12/+13 | 8 / 2 |
| city_c1 | 8 | 0 | 66,650,259 | 16,239,841；REUSE_NAV；头 +12 | 166 / 2 |
| city_c2 | 7 | 0 | 63,043,001 | 30,892,000；REUSE_NAV；头 +12 | 164 / 2 |
| city_c3 | 9（含 1×alpha200） | 0 | 55,031,420 | 20,000,448；REUSE_NAV；头 +12 | 160 / 2 |
| highrise_c1 | 8 | 0 | 66,652,595 | 16,239,831；REUSE_NAV；头 +12 | 166 / 2 |
| highrise_c2 | 7 | 0 | 63,045,325 | 30,891,990；REUSE_NAV；头 +12 | 164 / 2 |
| highrise_c3 | 9（含 1×alpha200） | 0 | 55,033,656 | 20,000,473；REUSE_NAV；头 +12 | 160 / 2 |
| metro_c1 | 3 | 0 | 16,618,504 | 1,419,664；REUSE_NAV；头不变 | 9 / 2 |
| metro_c2 | 3 | 0 | 17,162,160 | 1,364,191；REUSE_NAV；头不变 | 9 / 2 |
| metro_c3 | 6（含 1×alpha200） | 0 | 18,113,976 | 1,700,412；REUSE_NAV；头 +12 | 9 / 2 |

- 构建：`run_build_r693.ps1` 四战役首轮 exit 0；`run_build_r693b.ps1`（city/highrise/metro）与 `run_build_r693c.ps1`（maze）最终 exit 0，日志 `logs/build_*_r693*.exit`。
- **PAK 注入**（`inject_pak_r693.py` / `logs/pak_inject_r693.json`）：12/12 `ok=true`，完整复用同图基线 PAKFILE（含 DCT/cubemap），`non_pak_lumps_identical=true`、`pak_sha256_matches_baseline=true`、`asset_count_verified=true`。
- **NAV 复用**（`run_nav_reuse_r693.py` / `logs/nav_reuse_r693.json`）：12/12 `REUSE_NAV`，仅 NAV 头 `bsp_size` 对齐最终 BSP；`metro_c1/c2` 头未变。
- **静态审计**（`static_audit_r693.mjs` / `logs/static_audit_r693.json`）：`all_ok=true`、`total_maps=12`；基线 3 个 `env_glow` 全部清零；maze 8 个 `env_steam` 保留且 `InitialState=1`、合法键齐全、`spawnflags=1`、4 分量色；3 个电台光晕 `rendercolor "255 220 120 200"`、`renderamt 200`、`rendermode 5`、`spawnflags 1`、`model light_glow03`、`effA=157`；其余精灵 alpha 档位不变。
- **BSP pakfile 审计**（`audit_bsp_pak_r693.py` / `logs/bsp_pak_audit_r693.json`）：`all_ok=true`、`issue_count=0`，12/12 条目/CRC/DCT/cubemap 与基线一致。

## 6. 实机探针（5 图、24 精灵、8 蒸汽、11 张截图）

方法：向临时副本地图注入 `point_viewcontrol` 多机位 + 只读探针 VScript；等待主机就绪后枚举 `env_sprite` 与 `env_steam`，按坐标匹配静态清单核对 NetProps，再切机位抓 1280×720 图。临时副本/脚本已归档，游戏目录 `*r693*` 残留清零。

| 图 | 精灵数 | 蒸汽数 | 截图数 | 运行时读回与目检 |
|---|---:|---:|---:|---|
| city_c3 | 9 | 0 | 1 | 电台光晕 `fx=80, rm=5, rgba=[255,220,120,200], brightness=200`；选机位 `cam_0_5` 广角，电台箱+药瓶清晰，后墙暖色光晕可见 |
| highrise_c3 | 9 | 0 | 1 | 同上；电台箱+药瓶与暖色 `light_glow03` 光晕清晰 |
| metro_c3 | 6 | 0 | 1 | 同上；−X 机位白砖房内电台箱+药瓶清晰、后墙暖色光晕可见 |
| maze_c1 | 0 | 4 | 4 | 4/4 蒸汽 `emit=1, rate=12, jetlen=180, speed=80, spread=15, start=12, end=42, ntype=0`；4 张均见白色蒸汽柱/雾（steam_1 较淡、steam_2 在柱旁可见） |
| maze_c3 | 0 | 4 | 4 | 同上 4/4；steam_0（迁至 820,2200）大片白雾，steam_1/3 清晰白柱，steam_2 被场景黑柱部分遮挡但右侧仍见白雾 |

日志：`logs/probe_{city_c3,highrise_c3,metro_c3,maze_c1,maze_c3}_r693.json` 均 `ok=true, issues=[]`；A/B 旧非 Emissive 截图与旧机位截图归档在 `_r693_work/game_loose_archive`。个别 maze 蒸汽喷口位于既有场景柱体/沙袋附近，单机位有部分遮挡，但蒸汽本体在游戏中多角度可见，未改动场景几何。

## 7. 12 关成品 VPK console 复测

脚本：`run_console_retest_r693.py`；日志：`logs/console_retest_r693.json`；结果 `all_pass=true`，地图 12/12，残留进程 `[]`，addons 保管/恢复 13/13。

| 战役 | 关卡 | load / pre / post | Missing Hiding Spot | Corrupt navigation | 致命错误 | 截图 | 耗时(s) |
|---|---|---:|---:|---:|---:|---|---:|
| maze | c1/c2/c3 | 全 True | 0/0/0 | 0/0/0 | 0 | 1280×720 PNG ×3 | 33.9 / 33.3 / 33.3 |
| city | c1/c2/c3 | 全 True | 0/0/0 | 0/0/0 | 0 | ×3 | 36.9 / 37.1 / 36.9 |
| highrise | c1/c2/c3 | 全 True | 0/0/0 | 0/0/0 | 0 | ×3 | 36.3 / 36.7 / 36.7 |
| metro | c1/c2/c3 | 全 True | 0/0/0 | 0/0/0 | 0 | ×3 | 33.4 / 33.1 / 33.2 |

- 每张图先读 `console.log` 预检无报错才抓图；抓图校验 1280×720 且非纯白/错误弹窗；结束再读最终 console 复核。
- 12 张截图拼板 `_r693_work/shots_console/preview_r693_console_sheet.jpg` 主代理目检全部为正常游戏画面，无黑屏、缺材质或错误弹窗。

## 8. 四套 VPK 重打包与正式包

脚本：`repack_campaigns_r693.mjs`、`update_final_packages_r693.py`；日志：`logs/repack_all_r693.json`、`logs/final_packages_update_r693.json`。

| 包 | 旧条目/字节 | 新条目/字节 | 未变条目 | 新增材质 | 最终 SHA256 |
|---|---|---:|---:|---:|---|---|
| `maze_campaign.vpk` | 21 / 100,150,555 | 21 / 100,150,905 | 15 | 0 | `7ea2a7009374f8e7481bed66fbaebe7dd09bd8391ceed350847abb99c2a99a3f` |
| `city_campaign.vpk` | 150 / 475,706,602 | 150 / 475,706,602 | 144 | 0 | `437b18e81bb3532e217c66203eb5932a18e44287a0d784044dd94c1cf4b3620c` |
| `highrise_campaign.vpk` | 150 / 475,713,571 | 150 / 475,713,571 | 144 | 0 | `0eb242e1ce51a016710e4d34256106d8360add7ad4d0b86aab8944a3d05e0fdb` |
| `metro_campaign.vpk` | 92 / 116,191,038 | 92 / 116,191,084 | 86 | 0 | `44e59b9ce73de34463ee7e6bf6f9223124ad3f2d979d3e158daca728204a217c` |

- 基线为 R693 开工前 `final_packages` 四包（副本在 `_r693_work/original_packages/`）；每套仅替换 3 张 BSP/NAV，其余共 **389** 条逐字节一致，无新增材质条目。city/highrise 新旧总字节数巧合相同但 SHA 不同（BSP/NAV 内容变化）。
- `final_packages/SHA256SUMS.txt` 与 `README.md`（标题 `2026-12-30 R693 后`、追加 R693 叙述并更新四行）已同步；复制后 SHA256 与重打包审计一致。

## 9. 局限与后续

- 本轮修复与重建范围为受影响四战役 12 图；其余 5 套 15 图未重建（开工只读审计未发现本轮两类缺陷）。
- 电台光晕 alpha=200（effA≈157）为实拍可辨且不压住电台箱的裁定值；若后续实际观感偏弱可上调至 220（effA≈190）。
- maze 蒸汽有个别喷口靠近既有柱体/道具，单机位截图部分遮挡（`maze_c1` steam_1 较淡、`maze_c3` steam_2 被黑柱遮挡一部分）；Emissive 已保证暗区可见，未改场景几何。
- 仅验证了本轮涉及的精灵/蒸汽，其余天气类 `func_precipitation`、`env_sun` 等按学习线结论未改。

## 10. 产物清单

- 代码：`repo/tool/coord2map.mjs`、`repo/tool/make_maze_alone.py`。
- 报告：`repo/reports/r693_non_sprite_render_fix.md`、`r693_non_sprite_render_fix_stats.json`、`r693_study_non_sprite_render_entities.md`、`r693_study_sources.json`。
- 正式包：`D:\L4D2_Work\final_packages\{maze,city,highrise,metro}_campaign.vpk`、`SHA256SUMS.txt`、`README.md`。
- 工作区：`D:\L4D2_Work\_r693_work\`（脚本、logs、shots、shots_console、baseline、original_packages、归档）；学习线 `D:\L4D2_Work\_r693_study\`。

**信心指数：9.0/10**（源码/学习线有行级来源；静态、PAK/NAV、打包、12 关 console 全过；实机探针与截图全目检；蒸汽靠柱体的部分遮挡与光晕 200 档审美值留有主观/机位空间）。