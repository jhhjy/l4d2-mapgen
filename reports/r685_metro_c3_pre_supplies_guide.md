# R685：metro_c3 终局前补给与站台环带导视（R684 官方链上的体验强化）与全链回归验收

- 日期：2026-12-29（R685，P1）
- 范围：在 R684 官方 `trigger_finale` 链不变的前提下，为 `metro_c3` 终点屋 `room area12` 增加 3 件开局终局前补给，为站台登车环带增加无碰撞地贴导视环与东西两根导视柱/灯箱（全部 `solid=0`）；不触碰 `trigger_finale`、`TruckCheck`、`0x40`/`0x8000` 属性区与输出连线。
- 交付：`metro_c3.vmf` 5,247,877 B / `metro_c3.bsp` 17,197,224 B / `metro_c3.nav` 1,697,572 B；`final_packages/metro_campaign.vpk` 已更新为 111,567,066 B / SHA `468018dc61ecccf92d4ab3838f06efb53b829ba485283fa075d682f1d5677fab`，全 9 包复核 `mismatch=[]`。

## 0. 结论（先给裁定）

**主代理裁定：R685 完成（PASS）。** metro_c3 终点屋新增 3 件终局前补给（急救包 4440 3270 −740、弹药 4490 3270 −742、土制炸弹 4540 3270 −742，均无碰撞、在 room area12 与 0x40 内、0x8000 外），站台环带新增 1 条琥珀地贴内缩导视环 + 东西 2 座导视柱/灯带/出口灯箱/光晕/点光（VMF 实体 545→559，共 +14，全部导视刷体与灯箱 `solid=0`）。**静态审计 VMF 27/27 全 true**，NAV 拓扑与 R684 完全一致（1773 区/45 分量/最大 1714；0x40 171 区/101 平地/1,011,875.0 u²；0x8000 15 区全 −724 平地/0 坡道/109,375.0 u²），BSP 检查 10/10 全 true。**终局实机探针 PASS**（`foreground_ok=true`，真实 +USE、4 波、2 Tank、3/3 BOT 6s 入环、4 人强制站位、`FinaleWon`、outro 83s 离图、0 脚本错误），新增 Tank 位置观察 10 条采样（2 Tank 各 5 条；第二只迫近至距环带中心约 273.1 u，但均在 2.5s 观察窗内被击杀，未取得入环实拍）。**c2→c3 转场核心 11/11 PASS**（仅历史非核心项 `door_hold_open=false`，总 `ok=false` 与 R684/R682 一致）。**R685 新 VPK 111,567,066 B / SHA `468018dc61ecccf92d4ab3838f06efb53b829ba485283fa075d682f1d5677fab` 已写 final_packages，9 包复核通过，88 条中仅 c3 BSP/NAV 替换、其余 86 条与 R684 包逐字节一致。**

- **用户要求**：承接 R684 视频学习线 P0/P1 候选，补 metro_c3 终局前补给与导视，回归官方链/属性/NAV，并每轮至少一条只读学习线。
- **主代理裁定**：补给只放在终点屋北墙西侧、避开电台/3 个救援站位/南门；导视只用无碰撞 `func_brush` 与点实体，不改触发链；Tank 观察窗口 0.8→2.5s 以采位置，但如实报告未入环；c1/c2 正式包严格沿用 R684 包内字节，仅替换 c3。
- **子代理建议**：R684 视频学习线（综合信心 8.0/10）提出的下一批候选 P0「终局前补给+环带导视」与 P1「Tank/BOT 通过性探针」在本轮落地；R685 全量视频学习线子代理仍在后台运行（收尾时尚未见落盘报告，见 §7）。

**信心指数**：静态/NAV 审计 9.6/10；终局实机全链 9.4/10；Tank 入环实拍证据 5.5/10（仅静态 BFS + 短窗位置采样，未入环）；c2→c3 转场 8.8/10；打包/归档 10/10；**综合 9.0/10（≥7）**。

## 1. 本轮做了什么

1. **代码实现**：在 `tool/coord2map.mjs` 官方终局分支末尾（`_isMetroOfficial && _metroOfficial` 内）新增全中文注释的 R685 块：终点屋北墙西段 3 件 `spawnflags=2,count=1` 的无碰撞点补给；站台内缩 10u 的琥珀地贴环（`coord2map/neon_tube_amber`）；东西两座 `func_brush` 导视柱 + 灯带 + `models/props_urban/exit_sign001.mdl` 出口灯箱 + `sprites/glow01.vmt` 光晕 + 点光。未改动官方终局链、属性盒或输出连接。
2. **全链构建**：`build_type_campaign.ps1 -Type metro -Name metro -OutDir ...\_r685_work\out_r685\metro -Compile -Force` 冷构建三关 exit 0；c1/c2 重新生成的 VMF canonical SHA 与基线完全一致，c3 生成新 VMF 并编译。
3. **NAV 与静态审计**：仅对 c3 跑 `nav_generate_map.ps1` 两遍对齐（首遍 BSP 被改写 1,493,532 B 自动重跑），产出 1773 区 NAV；`audit_static_r685.py` VMF 全 true、BSP 全 true、NAV 拓扑同 R684。
4. **实机验收**：R685 终局探针新增 Tank 位置/入环观察（`TANK_OBS_SEC=2.5s`、每 0.4s `TANK_POS`、首次入环/站台盒 `TANK_REACH`）并实机通过；c2→c3 官方转场用 R684 包内 c1/c2 + R685 新 c3 回归。
5. **打包与归档**：以 R684 正式 metro 包为基线仅替换 `maps/metro_c3.bsp`/`maps/metro_c3.nav` 重打，更新 `final_packages`、`SHA256SUMS.txt`、`README.md`，9 包复核通过。
6. **学习线**：派发 R685 全量视频学习线（用户标注“看这两个人的有关求生之路的全部视频”）；另沿用 R684 两份已交付学习线作为设计依据。

## 2. 关键设计/数据

| 项 | 值 | 验证来源 |
|---|---|---|
| 终点屋补给 ×3 | `weapon_first_aid_kit_spawn` @4440 3270 −740；`weapon_ammo_spawn` @4490 3270 −742；`weapon_pipe_bomb_spawn` @4540 3270 −742；均 `spawnflags=2,count=1`，room area12（bbox 4400 2975 – 4725 3300，z=−748 平地） | `static_audit_r685.json` `vmf.metro_pre_supplies` / `nav.pre_supplies_nav` |
| 补给属性归属 | 3 件均 `in_0x40=true`、`in_0x8000=false`、`in_room_area12=true`；NAV 落 area 12，`spawn_attr=64`（0x40）且 flat | 同上 |
| 避让距离 | 到电台 (4558.77,3137.06) 178u / 到救援点 1 (4468.77,3077.06) 195u / 到救援点 2 (4638.77,3087.06) 210u / 到救援点 3 (4558.77,3217.06) 56u / 到南门 (4558.77,2945.06) 427u；距北内墙约 50u | 主代理只读几何核算 |
| 导视环 `metro_finale_guide_ring` | `func_brush solid=0 spawnflags=0`，bbox `[3860,2604,−723.5]–[4290,2828,−721.0]`（相对 450×238 环带四边各内缩 10u；厚 2.5u，高出站台 0.5–3u） | 静态审计 `guide_entities` |
| 导视柱/灯带 | 西柱 bbox `[3836,2586,−724.5]–[3848,2598,−574]`，东柱 `[4302,2586,−724.5]–[4314,2598,−574]`；两灯带各 14×14×46（z pz+92..138），均 `func_brush solid=0`；两柱分别落站台 NAV area 49（bbox 3825–4025×2525–2725）与 area 38（4100–4325×2500–2725）内 | 静态审计；NAV 只读核对 |
| 出口灯箱/光晕/点光 | `prop_dynamic` `metro_finale_guide_sign_w/e` @3842/4308,2592,−570，model `models/props_urban/exit_sign001.mdl`，angles `0 180 0`，`solid=0`；2 个 `env_sprite`（glow01.vmt，255 176 64，renderamt 190，z=−604）；2 个 `light`（255 176 72 70，z=−600） | 静态审计 + VMF 只读核对 |
| 全局实体计数 | VMF 559（R684 545 +14）；BSP 实体 520（R684 506 +14）；VMF `func_brush` 8（R684 3 +5）、`prop_dynamic` 100（+2）、`env_sprite` 5（+2）、`light` 209（+2） | 静态审计；BSP class_counts |
| 官方链回归 | VMF `trigger_finale=1`、`game_end=0`、`env_outtro_stats=1`、`func_nav_attribute_region=4`、`info_survivor_position=8`、`info_survivor_rescue=3`、`trigger_multiple=1`、`logic_relay=4`、`logic_auto=2`，旧链 target 命中 0，`FinaleTrigger` origin/model/唯一输出不变 | `vmf.checks` 27/27 true |
| 新增物 classes | `weapon_first_aid_kit_spawn=5`（原 4 固定/门外+1）、`weapon_ammo_spawn=7`（+1）、`weapon_pipe_bomb_spawn=3`（+1）；全图物资清点 26 件（R684 23+3），0x8000 内 0 件、room area12 内 3 件 | `supply_counts_by_class` / `supply_in_0x40=5` / `supply_in_room_area12=3` |

## 3. 静态审计（R685）

- VMF：`all_vmf_checks_pass=true`，27 项逐条 true（含 `guide_entities_all_present`、`guide_brushes_solid0`（5/5）、`guide_signs_solid0`（2/2）、`guide_no_trigger_outputs`、`supply_in_0x8000_eq0`）。VMF SHA `aa4b908a6ae0b375c76eecd2c1ef4068c7683763ed09224e8e706b8a4214b47d`。
- c1/c2 canonical：`c1_c2_canonical_ok=true`；c1 `3bb050733a4e476f224c091ac2878e7476894fb276fa25485da9bd3706301a7b`、c2 `1b1c74696bc1b624f9c807afdb0ab8433a5f825ed5dd1fd5849a4b9204f02948`（与 R684/基线一致）。
- NAV：总区 1773、连通分量 45、最大分量 1714 区。`0x40`：171 区、101 平地、面积 1,011,875.0 u²、z 最高 −719.5、`upper_gt_minus700=0`、`out_of_box=13`（与 R684 相同 13，属边界擦边区，拓扑回归项 `topology_same_as_old_nav=true` 已确认与 R684 一致）。
- NAV `0x8000`：15 区、15 平地、0 坡道、z 全 −724、出环 0、叠房间 0、面积 109,375.0 u²、`0x8000⊂0x40=true`。4 个站位 area 49/452/454/38 全 flat、spawn_attr 32832（0x8040）；起点 0x2880 = 14 区，bbox `[−1550,−1250,−747.97]–[−1225,−900,−723.97]`。
- 新增补给 NAV 落区：急救包/弹药/土制炸弹均 area_id=12、spawn_attr=64、flat=true；`pre_supplies_flat_and_0x40=true`。
- 0x40→环带静态可达性（BFS 无向图，目标取 0x8000 内离 (4075,2719) 最近的 area 4331，center [4037.5, 2712.5, -723.97]）：源区 171 个，可达 171、不可达 0，最短跳数 0–45（均值 19.23），其中 170 条最短路经过 0x8000 登车区；`tank_bot_all_0x40_reach_ring=true`。
- BSP：`bsp_key_ok` 10/10 true；BSP SHA `1a4436e7ec60b854eb66340076a7bf581bcb3dd73adcd15ed164ba4ebfb58373`、17,197,224 B；`has_FinaleTrigger/TruckCheck/attr_finale_room/attr_rescue_vehicle/metro_train_4_1/metro_finale_guides/pre_supplies_in_bsp` 全 true。

## 4. 实机验收

### 4.1 metro_c3 终局完整链（R685 终局探针 PASS）

- 证据：`_r685_work/logs/flow_probe_result_metro_c3.json` 与 `flow_probe_console_metro_c3.log`；`started=2026-12-29T23:25:38`，`ok=True`，`foreground_ok=True`，`reason=finale_full_gameplay_ok`，`elapsed_sec=208.4`（use 后观察 184.8s）。
- 真实输入：`REAL_USE_OK dt=1`；Director 进入终局。
- 波次/坦克/载具：`WAVE_SPAWN` 4 次（idx=1–4，t=3/21/41/57）；`TANK_SEEN` 2 次（idx=1 t=33，idx=2 t=69）；`VEHICLE_READY dt=73.0`，`max_infected=32`，`flow_timeout=False`，`vehicle_ready=True`。全段未见地图脚本错误（`script_errors=[]`；console 扫描 error-like 行数 0）。
- BOT 入环：`BOTS_IN_RING t=6.0`，`inside=3/3`（BOT 0/1/2 落 area 38/3721/3736，ring=1；`bot_walk_timeout=False`，`premature_board=False`）。
- 登车/胜利/离图：`BOARD_TRIGGERED=True`，`board_active_saved=4`、`board_abandoned_left=0`（4 人 final 落位 area 49/38/454/452，ring=1）；`FINALE_WON=True`；`OUTRO_TICK` 40 条至 t=83s；`director_start_exit_logged=True`、`director_finish_exit_logged=True`；`outro_disconnected=True`；`outro_timeout=False`。

### 4.2 R685 新增 Tank 位置/入环观察项（如实报告）

- 探针改动：`TANK_OBS_SEC=2.5s`（R684 为 0.8s），存活期间每 0.4s 记录 `TANK_POS idx= n= t= pos= ring= plat=`；首次进入环带/站台盒（x 3850..4300、y 2600..2838、z −735..−705）输出 `TANK_REACH`。
- 实际采样：`TANK_POS` 共 10 条（Tank1 5 条，Tank2 5 条）；`TANK_REACH` 0 条，两坦克 `ring=0/plat=0` 全程未入环带或站台盒。
  - Tank1：起始 t=33s @ [3668, 3090, -723]（area 370，距环带中心约 572.0 u）→ 末次采样 t=35s @ [3960, 3302, -723]（area 620，约 594.3 u）；最近约 491.8 u。
  - Tank2：起始 t=69s @ [3827, 3014, -720]（area 4436，距环带中心约 369.8 u）→ 末次采样 t=71s @ [4219, 3008, -717]（area 627，约 330.5 u）；最近约 273.1 u。
- 结论边界：本轮两 Tank 在 2.5s 观察窗内均被 BOT/玩家击杀于环带以南（Tank2 沿站台外侧向东南推进，最近约 273.1 u、末次采样约 330.5 u），**未取得 Tank 实际踏入环带的实拍**；目前“Tank 可通过”仅由静态 NAV BFS（0x40 171/171 区可达环带目标区）支持，信心 5.5/10，已列入下一轮 P1（延长窗口或单独 Tank 寻路探针）。不把静态可达冒充实机入环。

### 4.3 c2→c3 官方检查点转场回归（R684 c1/c2 + R685 新 c3 staging）

- 证据：`_r685_work/logs/checkpoint_probe_result_metro_c2_to_c3.json`，`from=metro_c2 to=metro_c3`，`ok=False`（总 ok=false 仅因历史项 `door_hold_open=false`），`reason=official_checkpoint_transition_failed`，`elapsed_sec=48.2`、`observe_sec=37.65`。
- **核心 11/11 全 true**：`host_hp_73`、`bot_hp_66_61_56`、`weapon_rifle`、`survivors_4`、`bots_3`、`no_premature`、`no_intermission`、`no_script_errors`、`door_returndelay_neg1`、`no_negative_flow`、`no_nav_errors`。到达落点 `ARRIVE map=metro_c3 survivors=4 bots=3 host_hp=73 host_weapon=weapon_rifle bot_hp=66,61,56 host_pos=-1386.09,-1059.98,-747.969 host_area=14`。
- 唯一非核心例外：`door_hold_open=false`（R682 city、R684 预 K1/K1 转场同项均 false，属门自动回弹历史观测口径，不影响换图/状态继承）。

## 5. 打包与 final_packages

- 冷构建：`build_metro_r685.log` 三关 `BUILD_EXIT=0`；c3 编译后（nav 前）BSP 15,703,692 B，`nav_generate` 后最终 `metro_c3.bsp` 17,197,224 B / SHA `1a4436e7ec60b854eb66340076a7bf581bcb3dd73adcd15ed164ba4ebfb58373`；`metro_c3.nav` 1,697,572 B / SHA `4b5052205e4a8bc5d390dc7151eeae5b5a777630b942cc574349cd3980df6702`；VMF 5,247,877 B / SHA `aa4b908a6ae0b375c76eecd2c1ef4068c7683763ed09224e8e706b8a4214b47d`。
- VPK 重打：基线为 R684 正式包 111,543,054 B / SHA `d452d67b66a43e9f54bcfb4b66025e9736004b90678d15a9c4cff2eb43d99cbc`（已备份 `_r685_work/original/`）；新包 111,567,066 B / SHA `468018dc61ecccf92d4ab3838f06efb53b829ba485283fa075d682f1d5677fab`，88 条 CRC 全过，替换仅 `maps/metro_c3.bsp`（17,197,224 B，SHA `1a4436e7ec60b854eb66340076a7bf581bcb3dd73adcd15ed164ba4ebfb58373`）与 `maps/metro_c3.nav`（1,697,572 B，SHA `4b5052205e4a8bc5d390dc7151eeae5b5a777630b942cc574349cd3980df6702`）；其余 86 条与 R684 包逐字节一致，`issues=[]`，`ok=True`。
- 说明：R685 冷构建也重编了 c1/c2，其 VMF canonical SHA 与基线一致；重编 BSP 与 R684 包内 c1/c2 条目仅有 vbsp 非字节确定性的极小体积差（c1 15,125,020 vs 15,124,478 B；c2 15,668,668 vs 15,668,134 B，R685 未对 c1/c2 重烘 NAV），故正式包坚持沿用 R684 包内 c1/c2 字节，只替换 c3；不把重编 BSP 等价当作 c1/c2 验收依据。
- `final_packages` 更新：`final_packages/metro_campaign.vpk` 111,567,066 B / SHA `468018dc61ecccf92d4ab3838f06efb53b829ba485283fa075d682f1d5677fab`；`SHA256SUMS.txt` metro 行同步；`README.md` 标题更新为“2026-12-29 R685 后”、追加 R685 历史说明段与 metro 表行；9 个 VPK 复核 `sums_entries=9`、`mismatch=[]`、`all_ok=True`。

## 6. 代码与回归边界

- 仅改 `repo/tool/coord2map.mjs`：新增 R685 终点前补给与导视代码块（全部带中文注释）；未改 `tool/lib/metro.mjs`、`build_type_campaign.ps1`（本轮 R685 实现不碰它们；R684 既有官方链代码保持原样）。
- 官方 `trigger_finale` 链/`TruckCheck`/`0x40`/`0x8000`/站位/旧链清零回退检查全部通过：VMF 27/27，NAV `topology_same_as_old_nav=true`，0x40 与 0x8000 计数、面积、z 直方与 R684 完全相同。
- 导视仅视觉：5 个 `func_brush` 全部 `solid=0`、2 个 `prop_dynamic` 灯箱 `solid=0`、无任何 outputs；不进入导航碰撞/触发链；新增 3 件补给无碰撞且 `0x8000` 内 0 件。

## 7. 学习线与信息缺口

- R684 已交付两条学习线继续作为本轮设计依据：`reports/r684_study_metro_c3_finale_implementation.md`（综合 8.3/10，K1–K5/W1–W6 实施口径）与 `reports/r684_study_metro_c3_video_finale.md`（综合 8.0/10，视频候选 P0 终局前补给+环带导视、P1 Tank/BOT 通过性探针与路径禁放物理道具）。本轮已实现其 P0 与 P1 探针观察项。
- R685 全量视频学习线（用户标注“看这两个人的有关求生之路的全部视频”）：已派发只读子代理在 `D:\L4D2_Work\_r685_video_study\` 运行，收尾时该目录尚未生成报告（B 站空间接口被风控/分页上限，子代理正在补全清单与 enrichment）；本轮不伪造其产出，下一轮继续追踪并在落盘后脱敏入库。
- 已知未完成/历史项：`#126 R681-A z_checkpoint_debug overlay` 实机目检仍 pending；R684 W4 站位 offset 依赖锚点小数/25u 栅格；转场 `door_hold_open=false` 历史项；导视柱/灯箱/地贴环本轮只做静态几何/NAV/实机全链测试，未单独实机目检视觉朝向（留待实拍）。

## 8. 验收门槛对照

| 门槛 | 结果 | 证据 |
|---|---|---|
| R684 官方 trigger_finale 链不回退 | PASS（VMF 27/27；BSP trigger_finale=1/game_end=0/outtro=1 等 10/10） | `static_audit_r685.json` |
| 0x40/0x8000 属性不回退 | PASS（171/101/1,011,875.0 u²；15/15 flat/0 ramp/全 −724/109,375.0 u²；拓扑同 R684） | 同上 `nav` |
| 终点屋 3 件终局前补给 | PASS（room area12、flat、0x40 内、0x8000 外；无碰撞 spawnflags=2/count=1） | `vmf.metro_pre_supplies`、`nav.pre_supplies_nav` |
| 环带/列车导视不改链、不挡轨迹 | PASS（7 导视实体存在；5 func_brush +2 sign 均 solid=0；无 outputs；+14 实体 vs R684） | `vmf.guide_entities`、`vmf.checks` |
| 终局实机全链（含新 Tank 观察项） | PASS（ok/foreground_ok true；4 波/2 Tank/3 BOT 6s/4 人站位/FinaleWon/outro 83s/0 脚本错误；TANK_POS 10 条、TANK_REACH 0，已如实记录） | `flow_probe_result_metro_c3.json` + console |
| c2→c3 转场回归 | 核心 11/11 PASS（历史 door_hold_open=false） | `checkpoint_probe_result_metro_c2_to_c3.json` |
| VPK 重打 / final_packages | PASS（88 条 CRC、86 条逐字节不变、9 包 mismatch=[]） | `repack_metro_vpk_r685.json`、`final_packages_update_r685.json` |
| 只读学习线 | 本轮已派发全量视频学习线，收尾时未落盘（R684 两条学习线已入库可用）；不将未完成写成已交付 | 子代理进度；`reports/r684_study_*` |

## 9. 遗留与下一批候选

1. **P1（优先）**：为 Tank 到站台/环带通过性增加独立探针（延长 Tank 存活观察窗或只保留单 Tank 路径观测），补齐“实机 Tank 入环”证据；保持路径上禁放可推物理道具。
2. **P1/P2**：实机目检导视柱/出口灯箱朝向、地贴高度与可读性（必要时微调 yaw/灯带高度/亮度）；不改触发链。
3. **P2**：按 R684 视频学习线候选，为 metro c1/c2 或其它战役加“开关→尸潮→高地”机关三件套与中段集中补给房；站名/线路图/灯箱导视扩展；Tank/Witch 上限与出现率旋钮（P3）。
4. **追踪**：等 R685 全量视频学习线落盘后脱敏入库并纳入下一轮报告；持续记录 B 站风控/分页缺口。

## 10. 证据文件索引

- VMF（成品）：`D:\L4D2_Work\_r685_work\out_r685\metro\metro_c3.vmf`
- BSP（成品）：`D:\L4D2_Work\_r685_work\out_r685\metro\metro_c3.bsp`
- NAV（成品）：`D:\L4D2_Work\_r685_work\out_r685\metro\metro_c3.nav`
- 冷构建日志：`D:\L4D2_Work\_r685_work\logs\build_metro_r685.log`
- nav_generate 日志：`D:\L4D2_Work\_r685_work\logs\navgen_metro_c3_r685.log`
- 静态审计脚本/结果：`D:\L4D2_Work\_r685_work\audit_static_r685.py / D:\L4D2_Work\_r685_work\logs\static_audit_r685.json`
- 终局探针脚本：`D:\L4D2_Work\_r685_work\r685_finale_flow_probe.py / D:\L4D2_Work\_r685_work\r685_finale_flow_probe.nut.tmpl`
- 终局探针结果/console：`D:\L4D2_Work\_r685_work\logs\flow_probe_result_metro_c3.json / D:\L4D2_Work\_r685_work\logs\flow_probe_console_metro_c3.log`
- 转场 staging/探针：`D:\L4D2_Work\_r685_work\stage_transition_r685.mjs / D:\L4D2_Work\_r685_work\r685_checkpoint_probe.py`
- 转场探针结果：`D:\L4D2_Work\_r685_work\logs\checkpoint_probe_result_metro_c2_to_c3.json`
- VPK 重打脚本/结果：`D:\L4D2_Work\_r685_work\repack_metro_vpk_r685.mjs / D:\L4D2_Work\_r685_work\logs\repack_metro_vpk_r685.json`
- final_packages 更新脚本/结果：`D:\L4D2_Work\_r685_work\update_final_packages_r685.py / D:\L4D2_Work\_r685_work\logs\final_packages_update_r685.json`
- 最终 metro VPK：`D:\L4D2_Work\final_packages\metro_campaign.vpk`
- R684 基线备份：`D:\L4D2_Work\_r685_work\original\metro_campaign_r684.vpk`
- 本报告/统计：`D:\L4D2_Work\repo\reports\r685_metro_c3_pre_supplies_guide.md / D:\L4D2_Work\repo\reports\r685_metro_c3_pre_supplies_guide_stats.json`

## 11. 信心指数与未验证项

- 静态/NAV 审计：9.6/10（脚本解析 VMF/BSP/NAV 实测值 + 与 R684 基线逐项对照；扣除点：NAV 边界擦边区 `out_of_box=13` 为既有噪声口径）。
- 终局实机全链：9.4/10（单轮实机 PASS，新增 2.5s Tank 观察窗未破坏主线；扣除点：仅单轮、Tank 入环未实拍）。
- Tank 入环通过性：5.5/10（静态 BFS 171/171 可达 + 10 条位置采样/Tank2 最近约 273.1 u、末次采样约 330.5 u；未见到入环帧）。
- c2→c3 转场：8.8/10（核心 11/11；历史 door_hold_open=false 导致总 ok=false）。
- 打包/归档：10/10（88 条 CRC/未替换逐字节/9 包 SHA 三重核对）。
- 综合：**9.0/10（≥7）**。未验证项：实机视觉目检导视图元、Tank 真实入环、R685 全量视频学习线尚未落盘。
