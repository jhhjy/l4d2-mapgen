# R680 metro 官方检查点转场推广与 c3 旧终局链回归

> 轮次：2026-12-29 自动巡航 R680（本地提交，未 push；门禁 token `1f1e9911d7e8`）。
> 目标：将 R678 在 city/highrise 落地的官方检查点转场推广到 metro 三关（c1→c2、c2→c3），同时保住 metro_c3 旧 `finale_end_trigger→game_end` 终局链。
> 结论：**全链通过**（`r680_metro_checkpoint_promotion_stats.json` `all_ok=true`）；静态审计 **119/119 PASS**、两条官方检查点边实机各 **8/8 PASS**、c3 旧终局链冒烟 **6/6 PASS**、VPK **88 条目全 CRC+SHA 一致**、`final_packages` 九包复核 **mismatch=[]**。

## 0. 一句话摘要

- **代码改动仅 1 文件**：`tool/build_type_campaign.ps1`（+5/−2，全中文注释），把 `--checkpoint-changelevel` 自动追加条件由 `highrise` 扩为 `highrise/metro`，保留 `-NoCheckpointChangelevel` 可整类回退旧链；`coord2map.mjs` 无需改动（既有“有无下一关”门控天然让 c1/c2 生成官方转场、c3 终点保持旧链）。
- **正式链路重建**：metro 三图冷生成→编译→`nav_generate`（`nav_max_view_distance 2000`）→VPK 重打；旧 R664 包备份至 `_r680_work/original/metro_campaign_r664.vpk`。
- **几何不变**：三图 `world` 块与 R664 逐字符一致；实体类计数差异仅为预期项（c1/c2：点状占位 `info_changelevel` 2→1 brush、旧 `game_end`/`trigger_multiple`/`point_servercommand` 各 −1；c3：点状占位 `info_changelevel` 2→0、R671 出生房空 `trigger_once` 4→3）。
- **c3 旧终局链保持**：`finale_end_trigger`（bbox 4258.77,2837.06,-760 → 4858.77,3437.06,-368，`OnStartTouch=finale_game_end,EndGame,,0,-1`）与 `finale_game_end` 原样；实机把主机送入触发体后 1 行内出现 `Going to intermission...`，无脚本/引擎错误。

## 1. 背景与范围

R678 仅对 `highrise`（city/highrise 共用）默认追加 `--checkpoint-changelevel`；R664 之后 metro 未再全链重建，其 c1/c2 仍带旧实验桩点实体 `info_changelevel` 与旧终局残留，官方检查点未生效。R680 按队列承接，目标范围：

1. `build_type_campaign.ps1` 接入 metro 三关官方检查点，确认 c3 终点屋/旧终局链不受影响；
2. 正式链路重建/编译三图并重跑引擎 `nav_generate`（2000u 口径）、静态审计；
3. 重打 `metro_campaign.vpk`、审计 **88 条目** CRC+SHA、更新 `final_packages`；
4. 实机回归 `metro_c1→metro_c2`、`metro_c2→metro_c3` 两条官方检查点边，并做 c3 旧终局链冒烟；
5. 报告/统计/隐私复扫/本地提交 + 至少一条只读学习线。

## 2. 代码改动（`tool/build_type_campaign.ps1`）

```powershell
# 【R680】metro 推广：地铁同样三关启用官方检查点（c1→c2、c2→c3）；c3 无下一关，
# 由 coord2map 的 _clHasNext 门控保持旧终点屋与 finale_end_trigger→game_end 终局链，
# 不受官方模式影响；仍保留 -NoCheckpointChangelevel 可整类回退旧链。
if (($Type -eq 'highrise' -or $Type -eq 'metro') -and (-not $NoCheckpointChangelevel)) {
    $argv += '--checkpoint-changelevel'
}
```

`coord2map.mjs` 既有官方模式行为（R678 已提交）对 metro 三图自动生效：
- c1/c2 起点屋 `landmark_metro_cX`、终点屋 `landmark_metro_cY`；终点生成 brush `info_changelevel`（`checkpoint_changelevel_metro_cY`、`map=metro_cY`、`landmark=landmark_metro_cY`、`spawnflags=0`），盒体 `[sx±188, sy±188]`、z `z0+24..z1-24`；
- 起点屋 `attr_checkpoint_room` 合并 `PLAYER_START|CHECKPOINT=2176`，c1/c2 终点屋保持 `CHECKPOINT=2048`，配套 `NO_MOBS=8192`，两区顶面抬到 `z0+88`（metro 三图 `z0=-772`，box `-772..-684`）；
- 起点门 `checkpoint_entrance`，c1/c2 终点门 `checkpoint_exit`；
- c3：起点屋官方模式 `landmark_metro_c3` + 2176 + 顶面 `z0+88`；终点屋保持旧 `checkpoint_landmark`（z=-768）、`2048+8192` 顶面保持 `z0+24=-748`、终点门仍 `checkpoint_entrance`、无 `info_changelevel`，旧链实体原样。

## 3. 正式构建、几何一致性与静态审计

### 3.1 构建产物

构建命令：`build_type_campaign.ps1 -Type metro -Name metro -OutDir D:\L4D2_Work\_r680_work\out_r680\metro -Compile -Force`（exit 0，日志 `_r680_work/logs/build_formal_metro_r680.log`）；NAV 由 `_r680_work/run_navgen_all_r680.ps1` 逐图串行生成（`ALL_DONE all_ok=True`，日志 `_r680_work/logs/navgen_r680_driver.log`）；打包 `-ReuseArtifacts -Package -Force` exit 0（`package_metro_r680.log`）。

| 图 | VMF 字节 | BSP 字节 | NAV 字节 | NAV 区数 | 连通分量 | 主连通率 | 起点主区 2176/2880 | 终点主区 2048/2800 | 起→终 BFS |
|---|---:|---:|---:|---:|---:|---:|---|---|---:|
| metro_c1 | 5,184,598 | 15,124,984 | 1,419,664 | 1,635 | 33 | 0.963303 | 14 区全 0x2880 | 15 区全 0x2800 | 64 跳 / 1,318 区 |
| metro_c2 | 5,159,266 | 15,668,628 | 1,364,196 | 1,576 | 41 | 0.958122 | 10 区全 0x2880 | 7 区全 0x2800 | 71 跳 / 1,366 区 |
| metro_c3 | 5,231,501 | 15,674,684 | 1,700,412 | 1,773 | 45 | 0.966723 | 14 区全 0x2880 | 2 区 0x0（旧链 1 个 0x2800 区） | 68 跳 / 1,543 区 |

- BSP SHA256：c1 `2cc3324408c464501b4ed6cf18c9bd5d8dd4e737d0b91286660bd15726bb1e6d`；c2 `1084f54fe95e50aa646c11d8e5180d02acc7d457b77856aa08bddbb5ed660338`；c3 `995feba7df5762bab1fc13c5f170bf01e20333ded8a5b60db7a3a1cf25f896a5`。
- NAV SHA256：c1 `999391bd7c4ef9e1a461d95e49c012f6226753325468171cda0b1bc9f9fa9671`；c2 `7cb994268c6fd23fa40f92d2f9d627f2070138cc6bfe7811ccc6014cb0479818`；c3 `304ef05bd3a1d8352e5917c47cf46585d83184b33611a7d330564b9610157da5`。

### 3.2 几何/实体差异（对照 R664 旧 VMF）

- 三图 `world` 块逐字符完全一致（`world_geometry_vs_r664`：c1 4,806,714 字符、c2 4,784,914、c3 4,859,110，`equal=true`），说明建筑/月台/隧道/电梯几何未变。
- 实体类计数差异仅预期项：
  - c1/c2：`info_changelevel` 2→1（旧点状占位 + 新 brush，净 −1）、`game_end` 1→0、`trigger_multiple` 1→0、`point_servercommand` 3→2；
  - c3：`info_changelevel` 2→0（旧点状占位清零，无新 brush）、`trigger_once` 4→3（R671 出生房空触发体清障在 metro_c3 首次生效，`start_room_anon_trigger_once=0`；c1/c2 保持 1 个基线空挂载点）。

### 3.3 静态审计（`_r680_work/logs/static_audit_r680.json`）

**119/119 PASS**（c1 40/40、c2 40/40、c3 39/39），覆盖：
- 跨图 landmark 唯一且配对（c1 终点 `landmark_metro_c2` ↔ c2 起点 `landmark_metro_c2`；c2 终点 `landmark_metro_c3` ↔ c3 起点 `landmark_metro_c3`；c3 终点 `checkpoint_landmark`）；
- c1/c2 唯一 brush `info_changelevel` 键值正确且终点 landmark 在盒内；c3 0 个；
- 4 个 `func_nav_attribute_region`（起终各 checkpoint+nomobs），起点顶面 z0+24+64、c1/c2 终点同升、c3 终点保持 24u 高差；
- 门名与门位（起点 entrance、c1/c2 终点 exit、c3 终点 entrance，均距各自安全屋 ≤230u）；
- c1/c2 无 `game_end`/`finale_end_trigger`/`finale_endcmd`/`trigger_finale`；c3 旧链三件完整且触发盒包住终点屋中心；
- BSP 实体 lump 与 VMF 交叉一致（`info_changelevel` 为 `model=*n` brush 实体；c3 无 `info_changelevel`，旧 `game_end`/`trigger_multiple` 各 1、无 `trigger_finale`）；
- NAV 头 `bsp_size` 与最终 BSP 文件字节一致、`nav_max_view_distance=2000.0`；起终点 BFS 可达；主连通率 ≥0.94。

**NAV 基线对照（披露）**：R664 旧 NAV（`_r664_work/nav/fixed`，header `nav_max_view_distance=0` 默认 1500u）主连通率为 0.976441/0.970437/0.976082（区数 1,613/1,556/1,756）；R680 按 R673 裁定统一 2000u 后区数增 22/20/17、主连通率为 0.963303/0.958122/0.966723（−0.0131/−0.0123/−0.0094），连通分量 26/32/33→33/41/45。属视图距离口径变化带来的预期小幅下降，仍 ≥0.94，且起点屋/终点屋均并入 BFS 可达路径；未发现断流或安全屋孤立。

## 4. VPK 与 final_packages

- `out_r680/metro/metro_campaign.vpk`：**110,048,366 B**，SHA256 `4c91a2291c710fae831506f641328e91fe9c134ccc1e7be8905ed987e3a897bd`，**88 条目**；`vpk_audit_r680.json all_ok=true`：全条目 CRC 通过、三关 BSP/NAV 与磁盘文件逐字节 SHA256 一致、`addoninfo.txt` 与 `missions/metro.txt` 存在且含 `metro_c1/c2/c3`（issues=[]）。
- `final_packages_update_r680.json all_ok=true`：旧 R664 包（108,446,315 B，SHA256 `7785366a64c822161f566b4bed801982ec3552746799616df2fcb06d6a475159`）备份至 `_r680_work/original/metro_campaign_r664.vpk`；新包覆盖 `D:\L4D2_Work\final_packages\metro_campaign.vpk`；`SHA256SUMS.txt` 9 行全量复核 `mismatch=[]`；`README.md` 标题更新“2026-12-29 R680 后”并加入 R680 说明与 metro 行。
- 游戏目录松散残留：探针/试跑产生的 `metro_c1_nav.txt/.nav01` 等 6 件移入 `_r680_work/game_loose_archive/navgen_debris/`；`left4dead2/maps` 无 `metro_c*` 残留，vscripts 无 `r680*` 残留，addons 9 个 VPK 原样恢复（无 `.navhold`）。

## 5. 实机回归

### 5.1 官方检查点转场（探针脚本 `_r680_work/r680_checkpoint_probe.py` / `.nut.tmpl`）

判据与 R678 同构：仅主机进终点安全屋 4s 不转场（全员门控负测）→ 全员（1 人类 + 3 BOT）进入且终点门关闭 → 约 8s 自动 `Host_Changelevel` → 到达图 4 人/3 BOT、HP 73/66,61,56、weapon_rifle 保持、无 intermission、无脚本错误。

| 边 | 结果 | 用时 | 到达状态 | 8 项 checks | console 关键标记 |
|---|---|---:|---|---|---|
| metro_c1→metro_c2 | PASS | 55.0s（观察 44.44s） | 4 人/3 BOT，host 73，bots 66,61,56，weapon_rifle，host_pos -1260.18,-1252.62,-747.969 area=12 | 8/8 true | `Host_Changelevel=1`，`Restoring ` 3 行，无 SCRIPT ERROR/landmark embedded/ Missing Hiding Spot |
| metro_c2→metro_c3 | PASS | 55.0s（观察 44.44s） | 4 人/3 BOT，host 73，bots 66,61,56，weapon_rifle，host_pos -1386.09,-1059.98,-747.969 area=14 | 8/8 true | `Host_Changelevel=1`，`Restoring ` 3 行，无 SCRIPT ERROR/landmark embedded/ Missing Hiding Spot |

两轮日志均显示 `PHASE1_OK only_host_no_transition`（仅主机 4s 不转场）、`PHASE2 all_inside` 后每 2s `WAIT ... door=state=0,locked=1`，约 8s 后出现新图 `THINK_START is_c2=1` 与 `ARRIVE map=...`；到达 `host_area` 分别为 12（c2 起点主区）与 14（c3 起点主区），与静态 NAV 起点主区 ID 一致。证据：`_r680_work/logs/checkpoint_probe_result_metro_c1_to_c2.json`、`..._c2_to_c3.json`、对应 `checkpoint_probe_console_*.log`。

### 5.2 metro_c3 旧终局链冒烟

- 探针 `_r680_work/r680_finale_smoke.py` 从 VMF 解析 `finale_end_trigger` bbox `[4258.77, 2837.06, -760]..[4858.77, 3437.06, -368]`，落点取中心上方 `(4558.77, 3137.06, -740)`；`+map metro_c3 coop` 加载后送主机进触发体。
- 结果：**PASS**（6/6 checks：load_seen、ready、touch_sent、intermission_seen、no_script_errors、no_engine_errors；用时 24.4s）。console 行序：`[R680_FINALE] TOUCH_SENT pos=4558.77,3137.06,-740` → 紧接着 3 行 `Going to intermission...`；无 `NO_INTERMISSION_TIMEOUT`、无引擎/脚本错误。证据：`finale_smoke_result_metro_c3_old_finale.json`、`finale_smoke_console_metro_c3_old_finale.log`。
- 探针侧小瑕疵披露：`READY` 行 `host_hp=0`（探针内 `GetHealth` 读数；不影响触发体命中与 `Going to intermission` 结果）；冒烟只证明终点旧链结算可触发，未重新逐项走完 c3 全程/电梯/机关动线。

## 6. 只读学习线

子代理产出（`D:\L4D2_Work\_r680_study\`，已复制到 `reports/`）：
- `r680_study_metro_checkpoint.md`（24,878 B，7 节）与 `r680_study_metro_checkpoint_sources.json`（10,820 B，本地源码行号+引文）；
- 只读审计脚本与结果：`audit_metro_r680.py`、`metro_checkpoint_audit_r680.json`，独立静态核对 **90/90 PASS**。
- 关键增量结论：metro 相对 city/highrise 的差异仅为终点屋 400×400 属性区 XY 边缘可能擦到门外月台/门口斜坡 1–2 块小 NAV 区（已逐块列出，不造成提前触发/门误判）；metro 的 `metro_keycmd`/`metro_mech_cmd` `point_servercommand` 不是旧换关链，未清理；c3 不应补 `info_changelevel` 或 `trigger_finale`。本学习线标注实机行为置信 7/10（未实机时），本轮两条实机边与 c3 冒烟已补齐主要验证。

## 7. 边界与低信心披露（<7 分项）

- 两条检查点探针与 c3 冒烟均为**测试 BSP/VScript 瞬移探针**（允许瞬移的测试口径，非真人逐段走图），未做 metro 全程真人/碰撞走图；真实玩家动线、BOT 自行找路与门开合手感 **6.5/10**（<7 已标注）。
- c3 旧终局链仅验证“进入 `finale_end_trigger` → `Going to intermission`”的最终触发（未重新验证全图动线/elevator/M25 机关；此前 R664 已验收，本轮 world 几何一致且机制脚本加载无错）**6.8/10**（<7 已标注）。
- 学习线提到的属性区 XY 边缘擦到门外小 NAV 区：静态判定无害，但未在游戏内用 `z_checkpoint_debug 1` 做 overlay 目检 **6.5/10**（<7 已标注）。
- NAV 主连通率较 R664 旧 NAV 小幅下降（0.009–0.013）已按视图距离口径变化解释并披露；未证明线上真实玩家 100% 通行走图 **7.5/10**。
- 总体信心指数：**8.2/10**（静态 119/119、VPK 88 条全一致、两条真实转场 8/8×2、c3 旧链冒烟 6/6 均有本地日志/JSON 证据；扣分项为上述未实走/未目检项）。

## 8. 证据路径

- 构建/打包：`D:\L4D2_Work\_r680_work\logs\build_formal_metro_r680.log`、`package_metro_r680.log`、`navgen_r680_driver.log`。
- 静态/VPK/最终包：`static_audit_r680.json`、`vpk_audit_r680.json`、`final_packages_update_r680.json`（均在 `_r680_work\logs\`）。
- 实机：`checkpoint_probe_result_metro_c1_to_c2.json`、`checkpoint_probe_result_metro_c2_to_c3.json`、`finale_smoke_result_metro_c3_old_finale.json` 及对应 console 日志。
- 脚本：`_r680_work\scripts\{static_audit_r680,gen_stats_r680,update_final_packages_r680}.py`、`_r680_work\audit_vpk_r680.mjs`、`_r680_work\r680_checkpoint_probe.py`、`r680_checkpoint_probe.nut.tmpl`、`r680_finale_smoke.py`、`r680_finale_smoke.nut.tmpl`、`run_navgen_all_r680.ps1`、`navgen_r680_one.ps1`。
- 学习：`D:\L4D2_Work\_r680_study\`（原始）与 `reports\r680_study_metro_checkpoint*.{md,json}`。
- 成品：`D:\L4D2_Work\_r680_work\out_r680\metro\metro_campaign.vpk`、`D:\L4D2_Work\final_packages\metro_campaign.vpk`。