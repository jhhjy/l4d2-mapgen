# R697 island/wheat「野地应急气象站」守点机关 + 风险回报奖励

- 轮次：R697（2026-12-30/31，本机 Windows 本地执行、本地提交不 push）
- 范围：island / wheat 户外双战役 6 图新增路线中段「野地应急气象站」守点机关与 4 件风险回报；真实顶面贴地修正、四轮迭代重建、DCT 回填与 PAK 压缩、位移派生 lump 非确定性取证、NAV 复用、静态/表面审计、两图实机探针、六图最终 VPK console 复测、VPK 重打包、正式包与九包校验、渲染实体只读审计；只读学习线 1 条。
- 规则：质量优先；先学后做；所有代码带中文注释；过程文件替换走归档不永久删除；统计数字均来自落盘 JSON（原始统计见 `reports/r697_outdoor_holdout_mechanism_stats.json`）。
- 最终包：`final_packages/island_campaign.vpk` = 232,530,429 B / SHA256 `2d8e7913a198f48770bd32c71910cc299c17f8984b40433d106762d6eb18903c`；`final_packages/wheat_campaign.vpk` = 203,382,399 B / SHA256 `e3279ce0338497c064ae6b7221a6c287976b0b61818507f8f3e6192a5d50177b`。六图共用外层脚本 `scripts/vscripts/outdoor_gameplay.nut`（SHA256 `8732f16a0b9a550f76bb7aa9c257c69fe0cee87ec4c2b9e520f06afd91161e75`）。
- 信心指数：9.4/10（残余风险见第 8 节，均已如实记录）。

## 1. 用户要求、主代理裁定与子代理建议

- **用户要求（长期偏好与 2026-12-27 批评）**：补齐机关/可玩性与平衡、科学布置武器与医疗/弹药/投掷、继续现代建筑与关卡结构学习；每轮至少 1 条只读学习线；只在本机 Windows 执行、本地提交不 push、所有代码中文注释、质量优先不设上限、技术分歧由主代理直接裁定不逐项请示。
- **主代理裁定**：沿用 R696 已实机验证的 120u 圆形守点、16 s、两波 `ForcePanicEvent`、离区 6 s 复位、8 s 冷却与一次性 4 件风险回报；但户外必须有真实顶面取样、奖励同面约束与基线站点贴地修正；VBSP 等长非确定性派生 lump 必须有两跑证据才可豁免 NAV 复用判定，默认口径不变；实测发现 VScript `player` 类名混入特感后，立即改脚本过滤幸存者团队并重打包、重跑两图探针与六图最终 VPK console。
- **学习线建议（只读子代理）**：r=120u 圆区、16 s 两波、RESET 6 s/冷却 8 s、4 奖励 120u 内同面落位；512u 聚集红线 ≤6；预筛 `surfaceAt` 并避免既有补给与道具。主代理采纳并追加 `TOOLS/*` 排除、±24u 同面与基线站点真实顶面 +8u 修正。

## 2. 只读学习线与设计落地

- 学习线独立目录 `_r697_study/` 只读完成（不启动游戏、不编译、不干扰主代理锁），交付 `study.md`（23,276 B）与 `sources.json`（12,090 B），已归档为 `reports/r697_study_outdoor_holdout_mechanism.md`、`reports/r697_study_sources.json`。
- 六图基线 17 件 `weapon_*`；512u 最大聚集 island_c1=5、其余=4；island 路面宽约 5 m/197u，wheat 约 9 m/354u。故圆区 r=120u 直径 240u，在窄路面仍允许从路缘绕行；新增 4 件后聚集 6/6/6/6/4/6 不破红线 6。
- 奖励 4 件套：`weapon_autoshotgun`（无 count/spawnflags）、弹药、急救包、管型炸弹（后三类 `spawnflags=2, count=1`）；散布 ≤120u（island_c1=120.0u，其余=60.0u）。
- 六图均走真实朝上顶面 `surfaceAt`：排除 `TOOLS/*` 工具触发刷体，取 `H-12..H+180` 真实顶面，奖励同面 ±24u；此前 island_c3/wheat_c2 工具刷体顶面比真实地面高约 140u，island_c1 中段抬高路面真顶 736.14（地形 H≈625），四轮重建（含基线站点真实顶面 +8u）后收口。

## 3. 最终实现

### 3.1 代码改动（均带中文注释）

- `tool/lib/outdoor_supplies.mjs`：`applyOutdoorSupplyPlan` 增加真实顶面取样与 `ground_snap` 统计（`method=topSurfaceInRange(H-12,H+180,exclude TOOLS/*)+8u`，六图 `lifted_over_24u=0`）；新增 `addOutdoorHoldoutMechanism`：锚点/奖励 `surfaceAt` 排除工具刷体、奖励同面 ±24u、4 件模板奖励与 13 个 `outdoor_mech_*` 点实体，`tryCompactRewards` 保 512u 聚集≤6、散布≤120u。
- `tool/lib/urban_supplies.mjs`：导出 `SUPPLY_HULL_MIN_Z`、`SUPPLY_GROUND_EPS`、`collectDocSolids`、`topSurfaceInRange`；`topSurfaceInRange` 增加可选第 6 参 `matFilter=null`，供户外过滤 `TOOLS/*`。
- `tool/coord2map.mjs`：`opt.gameplay && (opt.island || opt.farm)` 先 `applyOutdoorSupplyPlan` 再 `addOutdoorHoldoutMechanism`；复制 `outdoor_gameplay.nut` 到地图 assets；`.gen.stats.json` 写入 `outdoorSupplyPlan` 与 `outdoorHoldoutMechanism`。
- `tool/vscripts/outdoor_gameplay.nut`（SHA256 `8732f16a0b9a550f76bb7aa9c257c69fe0cee87ec4c2b9e520f06afd91161e75`）：`R697_*` 状态机 `IDLE→ACTIVE→DONE/DISABLED`；读 `outdoor_mech_zone` 圆区 r=120u、z 容差 ±100u；第 1 s/8 s 各一发 `ForcePanicEvent`；守满 16 s 触发一次 `outdoor_mech_maker ForceSpawn` 4 件；全员离区 6 s RESET 并冷却 8 s；信标 `m_clrRender` 琥珀→红→绿（`anchorZ+160`）；HUD `[OUTDOOR]`、日志 `[R697][OUTDOOR]`；奖励统计半径 360u。**实机修正**：`R697_PlayerInZone` 只认幸存者团队（`GetTeam()==2`，沿用 R275 实机验证接口），避免与幸存者共用 `player` 类名的 Charger/Spitter 等特感进入圆区时被误当玩家、阻止离区 RESET。
- `tool/r499_nav_reuse_decide.mjs`：新增可选 `--ignore-disp-nondet`（默认关闭，不改旧口径）；仅当调用方提供同 VMF 两跑 VBSP 证据且 26/28 等长时忽略其内容差异并打印 `【位移派生豁免】`，真实位移高度仍由 `DISP_VERTS(33)` 校验。

### 3.2 六图落位与统计

| 地图 | BSP 字节 | 锚点 (x,y,z) | 真实地面 z / 材质 | 武器数 | 512u 聚集 | 奖励散布 | BSP 表面 max|dz| | NAV 参考异常数 |
|---|---:|---|---|---:|---:|---:|---:|---:|
| island_c1 | 24,090,134 | (2.77, -45.58, 772.14) | 736.14 / `concrete/blacktop_ext_02` | 21 | 6 | 120.0u | 29.4u | 2 |
| island_c2 | 24,713,231 | (-406.42, 1489.29, 737.82) | 701.82 / `concrete/blend_blacktop_02` | 21 | 6 | 60.0u | 31.3u | 9 |
| island_c3 | 23,094,938 | (-334.10, 1611.86, 700.52) | 664.52 / `concrete/blacktop_ext_02` | 21 | 6 | 60.0u | 11.3u | 9 |
| wheat_c1 | 23,925,653 | (236.69, -535.51, 411.85) | 375.85 / `concrete/blacktop_ext_02` | 21 | 6 | 60.0u | 24.4u | 4 |
| wheat_c2 | 42,092,796 | (-305.11, 1161.55, 346.59) | 310.59 / `concrete/blend_blacktop_02` | 21 | 4 | 60.0u | 8.0u | 4 |
| wheat_c3 | 24,365,113 | (373.08, 622.23, 369.48) | 333.48 / `concrete/blacktop_ext_01` | 21 | 6 | 60.0u | 8.2u | 4 |

- 所有锚点 `floor_surface_from_solid=true`；island_c1 位于抬高路面真顶 736.14（锚点 772.14）；island_c3/wheat_c2 排除工具刷体后落真实路面 664.52/310.59。
- 六图补给站 `added_count=13`、`missing_count=0`、`ground_snap.lifted_over_24u=0`；武器数均为基线 17 + 奖励 4 = 21，512u 聚集最大 6、奖励散布最大 120.0u。

## 4. 构建、几何与 NAV 验证

| # | 验收项 | 结果 | 证据 |
|---|---|---|---|
| 1 | 全量重建 | PASS：`build_r697_all.exit=ALL_OK`，island/wheat 构建 exit 0，无 ERROR/FATAL | `_r697_work/logs/build_*_r697.exit` |
| 2 | DCT 回填与压缩 | PASS：6/6 `inject_dct` / `compact_dct` `ok=true`，PAK 内 DCT 与基线同图一致 | `inject_dct_r697.json`、`compact_dct_r697.json` |
| 3 | 核心几何 | PASS：6/6 `core_geometry_diffs=[]`、`pakfile_semantic_ok=true`、13/13 机关实体与配置完整 | `geometry_compare_r697.json` |
| 4 | VBSP 非确定性取证 | PASS：同 VMF 两跑差异仅 26(DISPINFO)、28(PHYSDISP)、29(PHYSCOLLIDE)、35(GAME_LUMP)，长度相等；60 个稳定 lump 全一致；1218 条 DISPINFO 变更字节仅 [106, 107]（角邻接索引），实际位移顶点 lump 33 逐字节一致 | `lump_diff_evidence_r697.json` |
| 5 | NAV 复用 | PASS：6/6 `REUSE_NAV`；island 3 图带非确定性证据豁免（`nondet_proof_used=true`），wheat 3 图正常复用；NAV 仅头 bspSize 对齐最终 BSP、其余整文件一致 | `nav_reuse_r697.json`、`nav_rows` |
| 6 | 静态审计 | PASS：6/6 `all_ok`、零 issue；武器 21/图、512u 聚集 6/6/6/6/4/6、奖励散布≤120u、assets 脚本与仓库逐字节一致 | `audit_static_r697.json` |
| 7 | BSP 表面贴地审计 | PASS：6/6 `ok=true`、`suspicious=[]`；126 件武器按最终 BSP 朝上多边形面求真实表面，最大高差 31.3u（≤80u 判据） | `audit_weapon_z_nav_r697.json` |
| 8 | VPK 重打包 | PASS：island 65→66 条 / 232,530,429 B，wheat 74→75 条 / 203,382,399 B；仅新增 `scripts/vscripts/outdoor_gameplay.nut`（SHA256 一致），其余 59/68 条逐字节一致、issues=[] | `repack_all_r697.json` |
| 9 | 实机机关探针 | PASS：`island_c1` 65.1 s；`wheat_c1` 61.7 s，全 checks 为真（ACTIVE×2、wave1×2、wave2×1、RESET、DONE hold=16 waves=2、reward_entities=4 result=PASS、无脚本/致命错误） | `holdout_probe_*_r697.json` |
| 10 | 六图最终 VPK console 复测 | PASS：6/6 `load/precheck/postcheck=true`、Missing Hiding Spot=0、Corrupt navigation=0、`console_bad_final` 空、`residual_process=[]`、addons 13 个全部恢复；6 张 1280×720 截图 1,838,012~2,469,243 B | `console_retest_r697.json` |
| 11 | 正式包与九包校验 | PASS：两套 VPK 已复制到 `final_packages` 并逐字节校验；`SHA256SUMS.txt` 两行与 `README.md` 标题/叙述/两行已更新；九包重新计算 SHA 全部匹配 | `final_update_r697.json` |
| 12 | 九套正式包渲染审计 | PASS：9 packages / 36 maps / 0 errors / 0 warnings / 34 infos（`--strict` exit 0） | `render_audit_final_packages_r697.json` |

## 5. 实机探针与截图目检

- 最终实机探针摘要：
  - `island_c1`：65.1 s，`ok=true`；ACTIVE 2 次、wave1 2 次、wave2 1 次、RESET 1 次、DONE 一次且 waves=2、`reward_spawn_requested=1 reward_entities=4 nearby_total=4 result=PASS`；无脚本错误/致命错误。
  - `wheat_c1`：61.7 s，`ok=true`；同上全部状态与波次命中（wheat 奖励附近 nearby_total=4）。
- 探针过程发现并修正的三件事（失败尝试归档在 `_r697_work/logs/failed_probe_attempts_r697/`）：
  1. 本地 `setpos` 只移动人类玩家，AI 队友留在圆区导致首轮 `island_c1` 不触发 RESET；探针改用 `SetOrigin` 同步移动全部幸存者（L4D2 VScript 不暴露 `SetAbsOrigin`），并打印 `PLAYER_POS/TELE_ALL` 证明 4 名幸存者同步离区。
  2. 诊断发现 `Entities.FindByClassname(null,"player")` 会同时返回 Charger/Spitter 等特感（血量 600/100 的额外实体）。正式脚本因此改为只认 `GetTeam()==2` 的幸存者；该修正后重新更新六图 assets、重跑静态审计、重打 VPK，并重跑两图探针与六图最终 VPK console。
  3. wheat 初版完成帧被近处尸块遮挡、固定 -88° 抬头未命中因尸潮偏移的信标；探针改为按信标实体与本地玩家真实坐标动态计算 pitch/yaw，最终 `done` 与 `beacon_up` 帧均清晰显示绿色信标光球与 `[OUTDOOR] Signal locked! Weather cache unlocked.` 字幕。
- 主代理逐张目检 8 张 1280×720 探针截图（拼板 `_r697_work/preview_r697_probe_island_c1.jpg`、`preview_r697_probe_wheat_c1.jpg`）：
  - `island_c1`：hold1/hold2 可见 [OUTDOOR] 激活/尸潮提示与守点中的幸存者；done 可见解锁字幕且无铺屏绿雾；beacon_up 中心可见绿色光晕。
  - `wheat_c1`：hold1/hold2 可见麦田公路现场、守点字幕与四名幸存者；最终版 done/beacon_up 均清晰可见绿色信标光球与解锁字幕，无绿雾、无尸块遮挡。
- 主代理逐张目检 6 张 1280×720 console 截图（拼板 `_r697_work/preview_r697_console_sheet.jpg`）：六图加载正常、无条纹/花屏、无裂缝或黑屏，HUD 与出生区场景正常，截图体积 1,838,012~2,469,243 B。

## 6. 正式包、隐私与提交

- 两套 VPK 更新（复制后逐字节校验）：
  - `island_campaign.vpk`：232,530,429 B，SHA256 `2d8e7913a198f48770bd32c71910cc299c17f8984b40433d106762d6eb18903c`，条目 65→66（新增 `scripts/vscripts/outdoor_gameplay.nut`），未变条目复核 59 条。
  - `wheat_campaign.vpk`：203,382,399 B，SHA256 `e3279ce0338497c064ae6b7221a6c287976b0b61818507f8f3e6192a5d50177b`，条目 74→75，未变条目复核 68 条。
- `final_packages/SHA256SUMS.txt` 九包重算全部匹配；`README.md` 标题更新为 `（2026-12-31 R697 后）`，追加 R697 叙述并更新 island/wheat 两行。
- 入库文件：`reports/r697_outdoor_holdout_mechanism.md`、`reports/r697_outdoor_holdout_mechanism_stats.json`、`reports/r697_study_outdoor_holdout_mechanism.md`、`reports/r697_study_sources.json`、`tool/coord2map.mjs`、`tool/lib/outdoor_supplies.mjs`、`tool/lib/urban_supplies.mjs`、`tool/r499_nav_reuse_decide.mjs`、`tool/vscripts/outdoor_gameplay.nut`。隐私复扫与本地提交结果见 `_r697_work/logs/privacy_scan_r697.json` 与 `autopilot/STATE.md`（本地提交，不 push）。

## 7. 学习线归档

- `reports/r697_study_outdoor_holdout_mechanism.md`（`study.md` 副本，23,276 B）。
- `reports/r697_study_sources.json`（`sources.json` 副本，12,090 B）。

## 8. 残余风险与如实披露

1. **island_c1 基线 NAV 既有悬空区**：baseline NAV 区 56 在站 12/13 上方 z=696.41，而同 XY 的最终 BSP 真实朝上表面最高 522.55（无 696 面）；这是 R688 起既有 NAV 异常，不是 R697 新增。本轮按 6/6 REUSE_NAV 收口，表面贴地审计以 BSP 真实面为准，`nav_overlay_suspicious` 仅作参考（island_c1 2 件、其余 9/9/4/4/4 件）。
2. **2D 最近 NAV 区的立体层误报**：多张图武器位于高架/桥下层，而 2D 最近 NAV 区属于上层平面，NAV 中心高度高于地面 100~200u；审计以 BSP 表面高差 ≤80u 为准，不将这类既有立体 NAV 叠层误判为埋地。
3. **探针测试脚本与最终脚本区分**：`run_probe_r697.py` 及 `_r697_work/logs/failed_probe_attempts_r697/` 为测试脚手架与失败取证，不入正式 VPK；正式 VPK 只含最终 `outdoor_gameplay.nut`。
4. **渲染实体审计 infos**：九套 36 图 34 条 info 为既有 checkpoint 门等无害提示，无 error/warning；R697 六图新信标为 4 分量色+rm5+alpha=255。
