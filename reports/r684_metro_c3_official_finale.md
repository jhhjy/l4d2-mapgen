# R684：metro_c3 官方 `trigger_finale` 链落地（学习线 K1/W1 收窄修正版）与全链验收

- 日期：2026-12-29（R684，P1）
- 范围：metro 战役末关 `metro_c3` 终局链由旧 `finale_end_trigger → game_end(EndGame)` 升级为地铁专用官方 `trigger_finale` 链；`c1/c2` 保持 canonical 不变。
- 交付：K1/W1 修正版 VMF/BSP/NAV/VPK；`final_packages/metro_campaign.vpk` 已更新并全 9 包复核；静态/实机/转场/打包全链证据入 `reports/` 与 `_r684_work\logs\`。

## 0. 结论（先给裁定）

**主代理裁定：R684 完成（PASS）。** metro_c3 已接通地铁专用官方 `trigger_finale` 链：复用站厅停靠列车 `metro_train_4_1`，列车侧站台设 450×238×80 登车环带 `TruckCheck`、地面层 0x40 终局刷怪区、0x8000 救援属性区（按 R684 学习线 K1/W1 把 y 上沿由 2838 收到 **2749**，只覆盖 15 个 −724 站台平地、0 坡道）；旧链 4 实体清零。**K1 终局实机探针 PASS（foreground_ok=true）**：真实 +USE 启动、4 波、2 Tank、载具就绪、3/3 BOT 自行入环、4 人强制站位登车、`FinaleWon`、outtro 83s、`Start/FinishScenarioExit`、随后离图，脚本错误 0。**c2→c3 转场核心链 PASS**（仅历史已知 `door_hold_open=false` 项，同预 K1 与 R682 city 历史运行）。**最终 VPK 111,543,054 B / SHA `d452d67b66a43e9f54bcfb4b66025e9736004b90678d15a9c4cff2eb43d99cbc` 已入 final_packages，9 包复核 mismatch=[]。**

- **用户要求**：继续推进 R684；另推荐两条 B 站链接让学习子代理观看后再继续学习要求。
- **主代理裁定**：采纳学习线 K1/W1 返工（质量优先，不将就发布预 K1 包）；K1 版重跑终局+转场实机并重打 VPK/更新 final_packages；终局探针首轮 `foreground_ok=false`（玩法全过）仍整轮重跑至 `foreground_ok=true` 才判 PASS；视频学习报告如实记录“两条短链实际是 UP 主空间不是具体视频”，不猜未给出的 BV。
- **子代理建议**：官方链只读学习线（综合信心 8.3/10）提出 P0 K1/W1（y1=2749 排除 6 坡道）与 W2–W6；视频学习线（综合信心 8.0/10）选两条代表视频并提炼终局/机关/补给/导视经验，列为后续地图候选。

**信心指数**：静态审计 9.7/10；K1 终局实机 9.5/10；转场回归 8.8/10；打包/归档 10/10；**综合 9.1/10（≥7）**。

## 1. 本轮做了什么

1. **实现**：改 `tool/lib/metro.mjs`（记录 `stats.metroTrainAnchors`，targetname `metro_train_${hall+1}_${car+1}`）、`tool/coord2map.mjs`（新增 metro 官方终局分支：环带 `TruckCheck`、地面层 0x40 `attr_finale_room`、0x8000 `attr_rescue_vehicle`、4 个 `info_survivor_position`、`trigger_finale` hamradio、`FinaleRelay`、`FinaleBoardRelay`、`OuttroStats`、`logic_auto` 1s 刷属性、旧链清零；不生成城市卡车/车道）、`tool/build_type_campaign.ps1`（`-NoMetroOfficialFinale` 回退开关；metro 无下一关 c3 追加 `--finale-rescue --finale-chance 0`）。代码均带中文注释。
2. **采纳学习线 K1/W1**：将 0x8000 救援属性区 y 上沿由 2838 收到 **2749**（留 1u），使引擎父链深度口径下不再选中坡道 3722、赢家回到站台平地；同时落实 W2（`_isMetroOfficial = !!opt.metro && !_hasNextMap`）与 W3（hall4 只允许单节锚点断言）。
3. **K1 版全链重做**：生成→后处理（r451/r458）→编译→`nav_generate`→静态审计→终局实机探针→转场实机→VPK 重打→final_packages 更新→全 9 包 SHA 复核。
4. **两条只读学习线**：官方链落地复核（`_r684_study/`）+ 用户推荐视频学习（`_r684_video_study/`），均复制进 `reports/`。

## 2. 关键设计/修正数据

| 项 | K1 最终值 | 证据 |
|---|---|---|
| `trigger_finale` | `FinaleTrigger`（hamradio.mdl，origin 4558.77 3137.06 −748，StartDisabled=0），OnTrigger→FinaleRelay | 静态审计 |
| `TruckCheck` 环带 | `[3850,2600,-760]–[4300,2838,-680]`（450×238×80）；OnEntireTeamStartTouch→`FinaleEscapeForceSurvivorPositions` + `FinaleBoardRelay` | 静态审计 |
| `attr_finale_room`（0x40） | `[3658.77,2237.06,-772]–[4798.77,4037.06,-700]` | 171 区、101 平地、1,011,875.0 u²；>−700 为 0 |
| `attr_rescue_vehicle`（0x8000） | `[3862.5,2600,-760]–[4287.5,2749,-722.5]`（K1/W1） | **15 区，全 −724 平地，0 坡道，出环 0，叠房间 0，⊂0x40**，面积 109,375 u² |
| 4 个登车站位 | `info_survivor_position` Order1–4，z=−720 | area 49/452/454/38 全 flat、spawn_attr 32832=0x8040、center z=−723.97 |
| 起点安全屋 0x2880 | 14 区，bbox `[−1550,−1250,−747.97]–[−1225,−900,−723.97]` | 与 R681 基线一致 |
| 旧链清零 | VMF `game_end=0`、旧链 target 命中 0；BSP `finale_end_trigger/finale_game_end/TruckProp=0` | 静态审计 |
| 实体计数 | VMF 545；BSP 506；NAV 1773 区/45 分量/最大 1714 | 静态审计；拓扑同 R681 基线 |
| 信号链 | `FinaleEscapeFinished` delay 2.5 → `FinaleBoardRelay`；`RollStatsCrawl` delay 12.5 → `OuttroStats`；`logic_auto` 1s → `attr_finale_room.ApplyNavAttributes` | 静态审计 |

## 3. 静态审计（K1 版）

`static_audit_r684.json`：`all_vmf_checks_pass=true`，`nav_key_ok` 13/13 true，`bsp_key_ok` 8/8 true。核心数值见 §2；`0x40` z 直方最高 −719.5（无 −677/−611 上层檐口），`0x8000` z 直方仅 `{"-724.0": 15}`。

## 4. 实机验收

### 4.1 metro_c3 终局完整链（K1 最终 PASS）

- 结果文件：`_r684_work/logs/flow_probe_result_metro_c3.json`（副本 `..._k1_pass.json`），`started=2026-12-29T23:00:59`，`ok=true`，`reason=finale_full_gameplay_ok`，`elapsed_sec=209.2`，`foreground_ok=true`。
- 真实输入：`REAL_USE_OK dt=1`（`tg_state=4`），REAL_USE_ARMED 已确认；启动后 Director 进入 finale。
- 波次与 Tank：4 波（t=5/21/40/55，pend 42/46/46/46），2 Tank（t=34/67），`VEHICLE_READY dt=69`，`max_infected=32`；`flow_timeout=false`。
- BOT 入环：3/3 BOT 自行从终点屋走出入环，`BOTS_IN_RING t=10`（限时 90s，`bot_walk_timeout=false`）；位置 area 3721/3721/3736 均 ring=1（平地 z −723），`premature_board=false`。
- 登车与胜利：`HOST_ENTER_RING` 后 `BOARD_TRIGGERED t=0`，`BOARD_POS active_saved=4 abandoned_left=0`，4 人落位 `3925,2625(area49)/4212,2612(area38)/3950,2762(area452)/4200,2762(area454)` z=−720 ring=1；`FINALE_WON t=2`。
- 结算/离图：`OUTRO_TICK` 40 条至 t=83s；`Director::StartScenarioExit`、`Director::FinishScenarioExit` 均出现；`outro_disconnect_stop=true`、`outro_disconnected=true`；`disconnect_to_lobby_logged=false`（与预 K1 一致，离图由探针停止/断线判据确认）；`script_errors=[]`。
- 备注：首轮 K1 探针（`flow_probe_result_k1_attempt1_foreground_false.json`）玩法数据同样全过但 `foreground_ok=false`（窗口前台未抢到，探针走 PostMessage 兜底），按探针严格口径整轮重跑至本 PASS 结果；预 K1 结果为 PASS 已存 `pre_k1_archive/flow_probe_result_pre_k1.json`。
- console 检查：仅 1 条基础游戏资源告警 `Failed to load error.mdl!`，非地图脚本错误；无 `SCRIPT ERROR`/`NAV ERRORS`/negative flow。

### 4.2 c2→c3 官方检查点转场回归（K1 staging）

- 结果文件：`_r684_work/logs/checkpoint_probe_result_metro_c2_to_c3.json`（副本 `..._k1.json`），`started=2026-12-29T23:05:24`；staging = R681 旧包 c1/c2 + K1 版 c3（`transition_stage/metro/metro_c3.bsp` SHA `cb2e4a799544235b752659fa283d715c0e8f5b2ebaa2fe2a885f9ba03c1199cf`、nav `ebd7cf41865dff2701e7171446942f68d8cf51a00155c1d1ea52c65fadf7cfa9`）。
- 核心判据全部 PASS：`phase1_ok`（仅主机在终点屋 3s 不转场）、`phase2` 全员进安全屋后约 8–12s 自动转场、`map_next_seen`（`Map: metro_c3`）、到达 `survivors=4/bots=3/host_hp=73/bot_hp=66,61,56/host_weapon=weapon_rifle/host_pos=-1386.09,-1059.98,-747.969/host_area=14`、`no_premature=true`、`no_intermission=true`、`no_script_errors=true`、`door_returndelay_neg1=true`、`no_negative_flow=true`、`no_nav_errors=true`；`script_errors=[]`、`negative_flow_lines=[]`、`nav_errors_lines=[]`。
- 唯一 `door_hold_open=false`（`DOOR_HOLD_CHECK elapsed=2 door=state=0,locked=0`）：与预 K1 及 R682 city_c2_to_c3 历史探针结果一致，属探针摆放/Use 口径历史已知项，非 R684 K1 回归；因此探针总 `ok=false` 仅由该非核心项导致，转场核心 11/11 checks PASS。

## 5. 打包与 final_packages

- K1 VMF：`5,233,307 B`，SHA `df94dfda33a53d2c3a9a15097cd8c884c2aacb3d4dcac07437bafac41a64bde1`。
- K1 BSP：`17,170,372 B`，SHA `cb2e4a799544235b752659fa283d715c0e8f5b2ebaa2fe2a885f9ba03c1199cf`。
- K1 NAV：`1,700,412 B`，SHA `ebd7cf41865dff2701e7171446942f68d8cf51a00155c1d1ea52c65fadf7cfa9`。
- 重打基线：R681 备份包 `110,046,949 B` SHA `a716c5a8a5464d186f0458a4064f92c7a1eee16f90947c52b2d3a5de825c0bb7`（88 条）；仅替换 `maps/metro_c3.bsp` 与 `maps/metro_c3.nav`；88 条 CRC 全过；86 条未替换条目逐字节一致；`issues=[]`。
- 最终 VPK：`111,543,054 B`，SHA `d452d67b66a43e9f54bcfb4b66025e9736004b90678d15a9c4cff2eb43d99cbc`；audit `ok=true`，`unchanged_bytes_identical=true`，`changed_beyond_replaced=[]`，`c12_and_addoninfo_present` 5 项齐全。
- `final_packages` 更新：`SHA256SUMS.txt` metro 行已更新；`README.md` R684 说明段已替换为 K1/W1 文案、metro 行已更新；全 9 包复核 `mismatch=[]`，`all_ok=true`（日志 `logs/final_packages_update_r684_k1.json`）。预 K1 包/README/SHA 备份于 `_r684_work/original_pre_k1/`，R681 原始包备份于 `_r684_work/original/`。

## 6. 代码与回归边界

- 修改文件：`tool/lib/metro.mjs`、`tool/coord2map.mjs`、`tool/build_type_campaign.ps1`（均带中文注释，未提交前备份 `_r684_work/code_backup/`）。
- c1/c2 canonical：v1 生成器下新老生成 VMF 逐字节一致——c1 `3bb050733a4e476f224c091ac2878e7476894fb276fa25485da9bd3706301a7b`、c2 `1b1c74696bc1b624f9c807afdb0ab8433a5f825ed5dd1fd5849a4b9204f02948`（两两 equal=true）；v2 仅改官方终局分支内部 `_isMetroOfficial` 与 hall4 单节断言，c1/c2 因有下一关不进入该分支；c2→c3 转场实机用旧包 c1/c2 + K1 c3 回归通过。
- 未改：metro 几何、电梯/机关脚本、c1/c2 正式产物、其他 8 个主题包。

## 7. 两条只读学习线

### 7.1 官方链落地复核（`reports/r684_study_metro_c3_finale_implementation.md`，综合信心 8.3/10）

- K1/W1：源码父链深度复算，原 0x8000（y1=2838）含 6 个 depth=4 坡道（3722 等）> 15 平地 depth=3，引擎会选坡道 3722，BOT 集合邻区 4314 压环带东界；y1=2749 后严格/闭区间都恰 15 区全 −724 平地、0 坡道。
- K2：终点屋南墙门洞净宽 56u（=doorWidth），台阶 11u 踢面/36u 踏面、80u 宽；25u 只是 NAV 细分格，不是物理瓶颈，不改几何。
- K3：`m_finaleSpawnSet` 候选 = 0x40（171）− 0x8000（15）=156 区（K1 后；预 K1 为 150）；`info_zombie_spawn` 与 Director 波次无关；室内可见性过滤只能实机确认。
- K4：严格 AABB 下宽盒/收窄盒同中 21 区；收窄 12.5u 保留作抗 NAV 重烘边距；y1=2749 后 15 平地。
- W2/W3 已由主代理落地（`_hasNextMap` 限末关、hall4 单节断言）；W4（站位依赖锚点小数/25u 栅格）、W5（仅刷 room 属性，同 city PASS 版）、W6（必须 nav_generate 重烘）记录为后续维护项。

### 7.2 用户推荐视频学习（`reports/r684_study_metro_c3_video_finale.md`，综合信心 8.0/10）

- **链接落点澄清**：两条 `b23.tv` 短链（`NdLdSV0…`、`IzjcBuj`）HTTP 302 均落到 UP 主个人空间而非具体视频——`mid 406999290` 墨染玄黎（粉丝 386,403）与 `mid 40674601` 玄猫恋晓月（粉丝 164,360）；空间投稿列表被 B 站风控（-352）拦截，未能列全部投稿。若用户原意是某两条具体 BV，补 BV 号可再复核；本报告不猜。
- **实际选看样本**（本人账号下可访问的代表性单通视频）：
  1. 墨染玄黎 `BV11iL7z1EMA`《一息尚存》26:16，ASR 口播 + 抽帧 + 弹幕 + 简介；
  2. 玄猫恋晓月 `BV1A4SxzsEZh`《狂潮珠江/Pearl River Rage》27:20，抽帧 + 弹幕 + 简介（无口播，ASR 仅 BGM 歌词）。
- **可复用经验**：机关/尸潮/高地成对设计；门/窄楼梯既是战术资源也是 AI 卡死点；终局采用不依赖 AI 破门的团队触发（支持本地铁 `TruckCheck` 方案）；油桶等物理道具不得挡门/逃生路径；终局前补给与地标导视提升可读性；后续候选：终局前补给点、Tank 通过性专项观察、集中补给房、站台导视牌、Tank/Witch 上限旋钮（本轮未改图，仅列候选）。
- **报告快照说明**：视频报告基于 22:31 工作树快照，其“y1 仍 2838/W1 待修”的提示已在 K1 落地；复制进 repo 的版本顶部已加主代理注说明。

## 8. 验收门槛对照

| 门槛 | 结果 |
|---|---|
| 静态 VMF/BSP/NAV 断言全过 | PASS（`all_vmf_checks_pass=true`，NAV 13/13，BSP 8/8） |
| 0x8000 恰 15 平地、0 坡道、无出环/叠房间 | PASS（15/15 flat，ramp 0） |
| 0x40 覆盖终点室/站厅地面层 | PASS（171 区/101 平地，room area12 spawn_attr=64，>−700 为 0） |
| 旧链清零 | PASS（VMF/BSP 旧链与 TruckProp=0） |
| 终点探针 K1 PASS | PASS（fg=True，4 波/2 Tank/veh dt69/BOT 3/3 dt10/board 4/0/won/outro 83s/离图/脚本错误 0） |
| c2→c3 转场核心 PASS | PASS 11/11（仅 `door_hold_open=false` 历史项） |
| VPK 重打与 final_packages | PASS（88 条审计全过，9 包 mismatch=[]） |

## 9. 遗留与下一批候选

- #126 R681-A `z_checkpoint_debug` 三图 overlay 实机目检仍 pending。
- `door_hold_open` 检查口径历史项（R682/R684 预 K1 均 false），后续若要收口需单独修探针摆放/输入；不影响转场功能。
- console 基础资源告警 `Failed to load error.mdl!` 非地图脚本错误，记录备查。
- 视频学习候选（下一批，不在本轮改）：终局前补给点与环带导视灯带、Tank 通过性专项探针、集中补给房、站台导视牌、Tank/Witch 上限旋钮。
- W4 站位 offset 硬编码依赖锚点小数/25u 栅格；换种子或多节车需重核/改运行时最近平地中心。
- 未来 wheat/island 等旧链主题升级官方链时，需恢复被置 0 的 checkpoint/nomob region 并重烙 NAV。

## 10. 证据文件索引

- 静态审计：`_r684_work/logs/static_audit_r684.json`、`static_audit_stdout_r684_k1.log`
- 构建/NAV：`logs/gen_metro_c3_r684_k1.log`、`post_metro_c3_r684_k1.log`、`compile_metro_c3_r684_k1.log`、`navgen_metro_c3_r684_k1.log`
- 终局探针：`logs/flow_probe_result_metro_c3.json`（PASS）、`flow_probe_result_metro_c3_k1_pass.json`、`flow_probe_result_k1_attempt1_foreground_false.json`、`pre_k1_archive/flow_probe_result_pre_k1.json`
- 转场探针：`logs/checkpoint_probe_result_metro_c2_to_c3.json`、`checkpoint_probe_result_metro_c2_to_c3_k1.json`、`pre_k1_archive/checkpoint_probe_result_pre_k1.json`
- 打包归档：`logs/repack_metro_vpk_r684.json`、`logs/final_packages_update_r684_k1.json`
- 学习线：`reports/r684_study_metro_c3_finale_implementation.md`、`reports/r684_study_metro_c3_video_finale.md`、原始子代理目录 `_r684_study/`、`_r684_video_study/`
- 统计 JSON：`reports/r684_metro_c3_official_finale_stats.json`

## 11. 信心指数与未验证项

- 静态审计：9.7/10（脚本逐项断言 + 磁盘哈希复核）。
- 终局实机 K1 PASS：9.5/10（真实输入+完整 Director 链+outtro+离图；仅探针不做真人操作手感验证）。
- c2→c3 转场：8.8/10（核心 11/11 PASS；`door_hold_open=false` 历史探针项未在实机上转 TRUE）。
- 打包/归档：10/10（88 条 CRC、86 条逐字节、9 包 SHA 全复核）。
- 视频学习线：8.0/10（子代理自评；链接落点/视频 2 细节为主要折扣项）。
- **综合：9.1/10（≥7）**。
- 未验证/不宣称：室内可见性过滤后的实际 `m_finaleSpawnSet` 集合未单独导出（仅探针观察到 4 波/2 Tank 正常）；Tank 从出生到站台/环带的路径未做逐帧轨迹埋点；视频候选的终局前补给/导视等未在本轮改图；未做真人试玩手感评估。
