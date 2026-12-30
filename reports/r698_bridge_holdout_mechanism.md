# R698 bridge 三关「桥面检修闸应急守点」机关 + 4 件套风险回报

- 日期：2026-12-31
- 范围：`bridge_c1` / `bridge_c2` / `bridge_c3`（只新增无碰撞点实体与独立外层 VScript，不改世界几何、不改碰撞、不重生成 NAV）
- 只读学习线归档：[`r698_study_bridge_holdout_mechanism.md`](r698_study_bridge_holdout_mechanism.md)、[`r698_study_sources.json`](r698_study_sources.json)
- 统计快照：[`r698_bridge_holdout_mechanism_stats.json`](r698_bridge_holdout_mechanism_stats.json)

## 1. 结论

三关均完成「进入桥面安全带 120u 圆区 → 守点 16s（第 1s/8s 两波 ForcePanicEvent）→ 全员离区 6s RESET / 8s 冷却重试 → 守满一次 ForceSpawn 4 件奖励」链路：
静态审计 3/3 all_ok，NAV 3/3 REUSE_NAV（仅头 `bspSize` 对齐），三图实机机关探针 3/3 PASS（共 12 张 1280×720 截图，含俯拍 4 件奖励实物帧），重打后的正式 VPK 三图 console 复测 3/3 PASS。
`final_packages/bridge_campaign.vpk` 已更新：**52,151,053 B**，SHA256 `7189e8a8ae2e295dda3b9873049a78875210ed64527b89e61b6a5d4583d6fedc`（旧 R691 包 50,210,610 B / 23 条 → 新包 28 条）。

## 2. 只读学习线与主代理裁定

学习线先独立调研并交付 `study.md`（32,822 B）与 `sources.json`（14,543 B），关键结论：
- 桥面总宽 532u（净宽 500u + 两侧护栏 16u），可走带 y=16..516；南/北掩体分别占 y=40..140 与 y=272..372，**y=196..272 为全程安全带**；
- 基线 `weapon_*` 总数 c1/c2/c3 为 20/23/23，c1/c2 的 512u 聚集已贴 6 上限，新增 4 件奖励必须避开 c1 的 4080–4640 与 c2 的 200–832 区段；
- c2 上层桁架走道 z≈330 与桥面 z≈36 差 330u，超过守点区 z 容差 100u，不会误触发；桥下检修道 y=486..516 距 y=224 锚点 ≥236u，也不会误入圆区；
- 既有 `bridge_arm_tpl`/`bridge_arm_maker` 是开图强制生成 6 把真实枪的旧链，R698 另起 `bridge_mech_tpl`/`bridge_mech_maker` 与独立 `logic_script`，避免奖励开图即出现。

主代理裁定（质量优先、先学后做）：守点锚点取安全带中线 **y=224**，三关 x 分别取 **c1=5100 / c2=4920 / c3=5700**，floor_z=0、zone z=36；奖励沿 X 排成一线（-84/-28/+28/+84），最大散布 84u ≤ 120u。

## 3. 实现

- 生成器：`repo/tool/make_bridge_alone.py` 新增 R698 常量与 `Builder.r698_holdout_mechanism()`，每图写入 13 个 `bridge_mech_*` 点实体
  （`zone/alarm/bell/shake/cmd/beacon/tpl/maker/script` + `reward_1..4`），4 件模板奖励为自动霰弹枪、弹药、急救包、管型炸弹（后三件 `spawnflags=2, count=1`）；脚本同步复制到三关 `.assets/scripts/vscripts/bridge_gameplay.nut`，并写 `bridgeHoldoutMechanism` 生成侧车。
- VScript：`repo/tool/vscripts/bridge_gameplay.nut`（**11,181 B**，SHA256 `dbcbc2220385a9c49a7716822466d51fd218fee55657c35e7850ef6321f11b34`，全中文注释、`R698_` 前缀、say 文案 ASCII）。
  - 仅认可 `GetTeam()==2` 的幸存者，避免 L4D2 中特感/感染者也共用 `player` 类名造成误触发或误阻止离区复位；
  - 锚点运行时从 `bridge_mech_zone` 读取，不写死关卡；圆区半径 120u、z 容差 100u；
  - 状态机 `IDLE → ACTIVE → DONE`：16s 内累计需人在区内，离区 6s → `RESET` 并 8s 冷却；第 1s/8s 各一次 `director ForcePanicEvent`；DONE 后 `point_template ForceSpawn` 一次 4 件奖励且永久不再触发；
  - 信标 `env_sprite` 置 anchorZ+160，颜色琥珀 `(255,160,48)` → 激活红 `(255,72,48)` → 完成绿 `(96,255,120)`，scale 1.5、`rendermode=5`、`GlowProxySize` 等按 R696/R697 已实机口径；
  - 奖励验收按目标名 `bridge_mech_reward_1..4` 逐件点名（`R698_CountReward` / `R698_RewardBreakdown`）：实机首轮发现队友在守点期间拾取附近既有步枪缓存并带回 360u 统计半径，会让“通用 weapon_* 计数”虚增 1（`reward_entities=5`），主代理裁定改为目标名点名核对，修正后三图日志均为 `bridge_mech_reward_1..4=found`、`reward_entities=4`、`result=PASS`。

## 4. 三关构建、DCT 与 NAV 复用

- 正式构建链 `build_type_campaign.ps1 -Type bridge -Name bridge -OutDir ...\out_r698\bridge -Compile -Force` 三关编译成功，missing_model=0；新 BSP 缺 `stringtable_dictionary.dct` 会在游戏内报 missing stringtable dictionary，已用 `_r698_work/inject_dct_r698.py` 从同图 R691 基线回填 1,489,495 B DCT（压缩 PAK 回原位，`pak_entries=8`、保留新 PAK 条目并追加基线 DCT，三关 `ok=true`）。
- `r499_nav_reuse_decide.mjs` 三关均判 `VERDICT=REUSE_NAV`：白名单 21 个几何 lump 差异 0、忽略的 4 个非几何 lump 为 0/29/35/40、NAV 相关实体差异 0；`r512_nav_patch_bspsize.mjs` 仅改写 NAV 头 offset12 的 `bspSize`，复核三关 NAV 与基线逐字节差异只在 offset 12..15、头 `bspSize` 与最终 BSP 长度一致、NAV 长度不变。

| 地图 | BSP 字节 | NAV 字节 | 锚点 (x,y,z) | 武器数（基线+4） | 512u 最大聚集（基线→后） | 奖励散布 | 探针耗时 | 探针 |
|---|---:|---:|---|---:|---|---:|---:|---|
| bridge_c1 | 4,747,467 | 51,483 | (5100,224,36) | 24（20→24） | 6→6 | 84u | 62.8s | PASS |
| bridge_c2 | 6,046,443 | 368,330 | (4920,224,36) | 27（23→27） | 6→6 | 84u | 62.8s | PASS |
| bridge_c3 | 4,232,883 | 72,423 | (5700,224,36) | 27（23→27） | 4→6 | 84u | 62.7s | PASS |

## 5. 静态审计（3/3 all_ok）

- 三关实体/模板/奖励/信标/脚本配置全部正确；`weapon_*` 总数 24/27/27（基线 20/23/23 + 4 件奖励），512u 最大聚集均保持 6，奖励散布 84u，奖励距基线补给最小距离均 ≥ 366u；
- 三关 VMF 内嵌脚本、assets 脚本、仓库脚本、VPK 内脚本 SHA256 全部为 `dbcbc2220385a9c49a7716822466d51fd218fee55657c35e7850ef6321f11b34`；
- 三关 BSP pak 均含 DCT 且 zip 结构正常；VPK 内三关 BSP/NAV 及外层脚本与 out 产物逐字节一致（`vpk_total_entries=28`）。

## 6. 实机机关探针（3/3 PASS）

探针脚本 `_r698_work/run_probe_r698.py` 临时组装 `_r698_probe_<map>` 逻辑实体图，使用 `capture-game.ps1` 抓 1280×720 窗口帧；每张地图抓 4 帧：`hold1`（首次进区守点提示）、`hold2`（第二波尸潮提示）、`done`（完成后俯拍 4 件奖励实物 + 解锁 HUD）、`beacon_up`（抬头仰视绿色信标）。
取景经历多轮修正并留档失败尝试：初版 `done` 帧对准天空信标未展示奖励；改为 noclip 位于信标下方 75u 正上方垂直俯拍、隐藏第一人称模型，并把 AI 队友后退到奖励线西侧 340u（避免俯拍前提前拾取自动霰弹），探针改为一看到 `LOOK_REWARDS` 立即抓帧（`result=PASS` 日志落盘较晚不再阻塞取景）。最终三图 `done` 帧均清晰可见自动霰弹枪、蓝色弹药堆、红色急救包、白色管型炸弹四件实物。

- **bridge_c1**（62.8s）：`ok=true`，ACTIVE 两次（2）、wave1 2 次、wave2 1 次、RESET=True、DONE waves2=True、reward PASS=True、脚本错误=False、致命错误=False；截图 bridge_c1_hold1.png, bridge_c1_hold2.png, bridge_c1_done.png, bridge_c1_beacon_up.png
- **bridge_c2**（62.8s）：`ok=true`，ACTIVE 两次（2）、wave1 2 次、wave2 1 次、RESET=True、DONE waves2=True、reward PASS=True、脚本错误=False、致命错误=False；截图 bridge_c2_hold1.png, bridge_c2_hold2.png, bridge_c2_done.png, bridge_c2_beacon_up.png
- **bridge_c3**（62.7s）：`ok=true`，ACTIVE 两次（2）、wave1 2 次、wave2 1 次、RESET=True、DONE waves2=True、reward PASS=True、脚本错误=False、致命错误=False；截图 bridge_c3_hold1.png, bridge_c3_hold2.png, bridge_c3_done.png, bridge_c3_beacon_up.png

探针日志关键行（三图一致）：
`state=DONE hold=16... waves=2`、`state=DONE reward_spawn_requested=1 reward_entities=4 nearby_total=4 breakdown=bridge_mech_reward_1=found,bridge_mech_reward_2=found,bridge_mech_reward_3=found,bridge_mech_reward_4=found result=PASS`，无脚本错误/致命错误。

## 7. 正式 VPK 与 console 复测

- 重打命令：`build_type_campaign.ps1 -Type bridge -Name bridge -OutDir ...\out_r698\bridge -ReuseArtifacts -Package -Force`；三关 staging 均 `REUSED`，missing=0。
- VPK 相对 R691 正式包（23 条）差异审计（`_r698_work/audit_vpk_diff_r698.mjs`）：
  - 替换 7 条：三关 `maps/bridge_c{1,2,3}.{bsp,nav}` 六件 + `missions/bridge.txt`（逐行核对差异仅为新增 R668 loading poster 配置段）；
  - 新增 5 条：外层 `scripts/vscripts/bridge_gameplay.nut` + R668 加载画面 4 条 `materials/vgui/loadingscreen_bridge*.v{mt,tf}`（R691 重打包基线缺失这 4 条与 poster 段，本轮完整打包补齐并完成差异审计）；
  - 其余 16 条逐字节一致、无丢失条目、全部条目 CRC 通过，共 28 条。
- 最终 VPK 三图 console 复测：`run_console_retest_r698.py` 先临时保管正式 addons 再只装被测 VPK，逐图读 console 预检（用户硬规则：无报错才继续），结果 **3/3 PASS**：`load_ok/precheck_ok/postcheck_ok` 全真、`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad_final=[]`、截图 1280×720 均成功、无残留进程、addons 13/13 恢复。最终 VPK 字节数与 SHA256 与 `final_update_r698.json`、`SHA256SUMS.txt` 一致（九包复验 9/9 PASS）。

## 8. 产物清单

- 源码：`repo/tool/make_bridge_alone.py`、`repo/tool/vscripts/bridge_gameplay.nut`
- 报告与学习：`repo/reports/r698_bridge_holdout_mechanism.md`、`repo/reports/r698_bridge_holdout_mechanism_stats.json`、`repo/reports/r698_study_bridge_holdout_mechanism.md`、`repo/reports/r698_study_sources.json`
- 工作与证据：`D:\L4D2_Work\_r698_work\`（`logs/`、`shots/`、`out_r698/bridge/`、`run_probe_r698.py`、`audit_r698_static.py`、`inject_dct_r698.py`、`audit_vpk_diff_r698.mjs`、`run_console_retest_r698.py`、`update_final_packages_r698.py`）
- 正式包：`D:\L4D2_Work\final_packages\bridge_campaign.vpk`（52,151,053 B，SHA256 `7189e8a8ae2e295dda3b9873049a78875210ed64527b89e61b6a5d4583d6fedc`）、`SHA256SUMS.txt`、`README.md` 已更新
