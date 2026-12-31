# R717 报告：bridge / maze 六图官方急救站 `prop_health_cabinet` 落地与 R702 收官

- 轮次：R717（P1，承接 R702 急救站接入，R711–R715 已完成其余 7 套 21 图）
- 日期：2027-01-01（UTC+8）
- 范围：`bridge_c1` / `bridge_c2` / `bridge_c3`（`bridge_campaign.vpk`）、`maze_c1` / `maze_c2` / `maze_c3`（`maze_campaign.vpk`）
- 环境：本机 Windows `LAPTOP-U7V51QTV`（`client:582478:3446342790182602`），项目根 `D:\L4D2_Work`
- 门禁 token：`df0f939eb36f`（`guard.ps1 -Action begin` 取得，收尾 `-Action end` 释放）
- 交付：正式包 `final_packages/{bridge,maze}_campaign.vpk` 更新为 R717；生成器 `repo/tool/make_bridge_alone.py`、`repo/tool/make_maze_alone.py` 已改（共 +24/−4，全中文注释）；本报告 + 学习记录归档 `repo/reports/`；本地提交不 push。

---

## 0. 结论摘要

1. **R702 正式收官：九套 27/27 图全部落地官方急救站 `prop_health_cabinet`**。本轮补齐最后 6 图（bridge c1/c2/c3、maze c1/c2/c3），每图 1 座 `medicalcabinet02.mdl`、`HealthCount=2`、yaw180，并**替换原终点/出口 1 颗静态 `weapon_first_aid_kit_spawn`**（BSP 实体差严格为 `+1 柜 / −1 静态包`，净增 1 包，避免叠加膨胀）。
2. **设计裁定：只补 NAV `SPAWN_FINALE(0x40)`，不补 CHECKPOINT**。六图换关链路仍是旧式 `trigger_multiple/game_end` 或 `point_servercommand changelevel`，均无 `info_changelevel`；写 CHECKPOINT 会在转场进场首帧把柜子判为“已用”并清空（`prophealthcabinet.cpp` L116–129 语义）。六图基线 `.nav` 原本 0 属性区，本轮按柜脚候选区每缺失区仅改 1 字节，补后 FINALE 区数 1 / 3 / 4 / 2 / 2 / 2。
3. **全链验证 6/6 全过**：冷生成重编 → 基线 PAKFILE 复用（DCT 1,489,495–1,492,121 B 逐字节一致，仅 ENTITIES +96 B）→ `REUSE_NAV` 对齐头 `bspSize` → FINALE 候选补丁 → 最终 BSP/NAV/PAK 审计 all_ok → 静态验收 6/6 → 实机开柜探针 6/6 PASS（真实 `+use/E` 首轮开柜，生成急救包 2 = `HealthCount`、药片 0，逐件拾取 2/2）→ 两套 VPK 重打（各仅替换 6 件 BSP/NAV，其余 22/15 条逐字节不变）→ 候选正式 VPK console 复测 6/6 PASS（load/pre/post 全真、Missing Hiding Spot=0、Corrupt navigation=0、console 报错 0、addons 13/13 恢复、无残留）。
4. **正式包与九包清单**：`bridge_campaign.vpk` **51,629,293 B** / SHA256 `37ba932ecbdb0c86b3463bc71558164f9700a813af6a5b1b648ff2ad576c2c43`（旧 52,152,043 B / `e63851…22a0d`，28→28 条）；`maze_campaign.vpk` **106,221,485 B** / SHA256 `2bba92c9fb23af2f125fecba10f3097bc57be74e69404cbea258c8ce92c0caeb`（旧 106,221,203 B / `e58643…d993dc`，21→21 条）；`final_packages/SHA256SUMS.txt` 九包 9/9 校验通过，README 标题更新为「2027-01-01 R717 后」。
5. **只读学习线**：`repo/reports/r717_study_bridge_maze_health_cabinet.md`（31,526 B）+ `r717_study_sources.json`（17,653 B）；结论支持六图只补 FINALE、HC=2 合理、现行 R717 候选静态全过，并给出备选点位。
6. **如实披露边界**：① 学习线按“柜体 AABB 40u”给出的 maze 候选并集还含额外 3 个邻接区（c1 206 / c2 214 / c3 197）；本编补丁沿用 R713/R714 的“origin 40u”口径未补这 3 区，但六图实机开柜探针已实证引擎实际选中区均覆盖（出包 2/2、0 药片）；② 开柜与 console 截图均为脚本闭环抓取、主代理已逐张 `Read` 目检（6+6 张）；③ 本轮未做整关通关走图；④ 沿用已知 `cruise_mech_script → gameplay_mech` 提示与 R717 无关，未归因；⑤ R706（视频精看）与 R716（cruise HC 平衡/导演副作用）仍保持原状态。

---

## 1. 任务来源与裁定边界（用户要求 / 主代理裁定 / 学习线建议）

| 类别 | 内容 |
|---|---|
| **用户要求** | 只在本机 Windows 执行；先过 `guard.ps1` 门禁；本地提交不 push；所有代码带中文注释；删除走回收站；质量优先、不设时间/额度上限、不中途请示；每轮至少 1 条只读学习线；数字统计附验证来源；结尾给分项信心指数、<7 标注；键控前先读 `console.log`。 |
| **主代理裁定** | ① 六图统一 `models/props_interiors/medicalcabinet02.mdl`、`HealthCount=2`；② 每图**替换**原终点/出口 1 颗静态急救包，不做“叠加新增”，静态仍保留 ≥2 颗 kit；③ 因无 `info_changelevel`，只给柜候选最近区补 `SPAWN_FINALE(0x40)`，不补 CHECKPOINT；④ bridge 柜挂终点出口门框南侧门垛朝桥面立面（y=160），maze 柜挂出口安全屋东墙内侧；⑤ 走“冷生成重编 + 基线 PAKFILE 复用 + NAV REUSE_NAV 候选补丁”链路，保留基线 DCT/cubemap 资产；⑥ 以 `_r717_work/out_r717` 候选包为唯一正式源。 |
| **只读学习线建议** | ① 六图正式基线 0 柜 / 0 属性区 / 0 `info_changelevel` / 0 `trigger_finale`，`.nav` 非零 `spawn_attr` 全 0；② 只补 FINALE 不补 CHECKPOINT，否则转场空柜；③ 现行 R717 候选六图静态全过（柜体旋转 hull 采样 0 命中、背墙实/前空/地板实、站位 capsule 0 穿模、不压扳机体/出口触发体）；④ `HealthCount=2` 合理可保持；⑤ 备选点位：桥北门垛 `(total-73,420,0)` yaw180、桥 c1 起点安全屋西/南墙、迷宫出口西墙等；⑥ 按 AABB 40u 的 maze 候选并集比本编补丁多 206/214/197 三区。 |

---

## 2. 生成器改动（全中文注释）

| 文件 | 改动 | 位置 / 说明 |
|---|---|---|
| `repo/tool/make_bridge_alone.py`（+17/−3） | `exit_door()` 门框南侧门垛朝桥面西立面新增 `prop_health_cabinet`；删除三关 `b.medkit(total-260, 0)` 终点静态包 | `targetname=bridge_health_cabinet_end`、`origin=f"{x + 23} 160 {z}"`（x 为 exit_door 的 `total-96`，故 c1 x=8631、c2/c3 x=9143，z=0）、`angles="0 180 0"`、`HealthCount="2"`、`models/props_interiors/medicalcabinet02.mdl`。柜背贴墙 x+24（origin=墙面−1），柜宽 y143..179 在门垛 y0..238 内，距门洞/触发体 y238..294 留 59u。 |
| `repo/tool/make_maze_alone.py`（+11/−1） | 原 `_r691_supply_spawn("weapon_first_aid_kit_spawn", origin=f"{EX0+80} {Y0+W+260} 8")` 替换为 `prop_health_cabinet` | `targetname=maze_health_cabinet_end`、`origin=f"{EX1 - 25} {Y0 + W + 240} 0"` = `(2170,4080,0)`、`angles="0 180 0"`、`HealthCount="2"`、`models/props_interiors/medicalcabinet02.mdl`。贴出口安全屋东墙内面 x=EX1−24=2171，门朝 −X 房间中心，距出口触发体 y≥4300 约 200u，避开三台发电机 y4260 与原 kit 点 `(1725,4100)`。 |

- 新 VMF 与 R715 基线对比：世界刷体数逐图相同；实体差异严格仅 `ONLY_BASE = 1×weapon_first_aid_kit_spawn（旧终点点）`、`ONLY_NEW = 1×prop_health_cabinet`（`logs/baseline_r717.json`、`logs/verify_cabinet_r717.json` 的 `entity_count_diff_vs_baseline`）。
- 设计上柜体高度 66.07u（模型 hull z 0..66.07），`origin.z=0` 与 NAV 地面 z=0.03 对齐（`origin_z_vs_nav_floor <= 0.1` 断言通过）。

---

## 3. 基线、构建、PAKFILE 复用、NAV 与静态验收

### 3.1 基线与冷构建

- 基线从 R715 正式包 `final_packages` 提取到 `_r717_work/baseline_bsp|baseline_nav|baseline_final`，并记录 `logs/baseline_r717.json`（`all_ok=true`）：bridge 52,152,043 B / 28 条 / SHA `e63851d91c5b754e6dca8359a55e974adbde3fa76a7b4c4d2590483888122a0d`；maze 106,221,203 B / 21 条 / SHA `e58643e6871d37b39d2254360146b9a5a93b3e5473e8e5fa289b427043d993dc`。
- 构建脚本 `_r717_work/run_build_r717.ps1` 顺序调用 `build_type_campaign`：`-Type bridge` / `-Type maze`，`-Center 22.8170,108.3665`，`-OutDir _r717_work/out_r717/<camp>`，`-Compile -Force`；汇总 `logs/build_r717_all.exit` = `ALL_OK`（单编日志 `logs/build_bridge_r717.log`、`logs/build_maze_r717.log`）。
- `inject_pak_r717.py` 6/6 PASS（`logs/pak_inject_r717.json`）：复用同图基线完整 PAKFILE，cubemap/DCT 逐字节一致，仅 ENTITIES lump 改动（每图 +96 B，对应新增 1 个柜实体）；DCT 字节：bridge 三图 1,489,495 B，maze c1/c2/c3 1,491,742 / 1,492,121 / 1,491,838 B。
- `run_nav_reuse_r717.py` 6/6 PASS（`logs/nav_reuse_r717.json`）：六图 `REUSE_NAV`，仅对齐 NAV 头 offset12 `bspSize` 为最终 BSP 字节数。

### 3.2 FINALE 候选区补丁（`logs/nav_finale_patch_r717.json`，脚本 `patch_nav_finale_r717.py`）

| 地图 | 3D 最近区 | 候选集合（origin 40u 贴地口径） | 补丁区 | 每缺失区改动 | 补后 FINALE 区数 | 补后最近区属性 |
|---|---:|---|---|---:|---:|---|
| bridge_c1 | 12 | {12} | [12] | 1 B | 1 | 0x40 FINALE |
| bridge_c2 | 11 | {11, 1804, 1805} | [11, 1804, 1805] | 3 B | 3 | 0x40 FINALE |
| bridge_c3 | 17 | {17, 45, 538, 539} | [17, 45, 538, 539] | 4 B | 4 | 0x40 FINALE |
| maze_c1 | 376 | {85, 376} | [85, 376] | 2 B | 2 | 0x40 FINALE |
| maze_c2 | 1503 | {97, 1503} | [97, 1503] | 2 B | 2 | 0x40 FINALE |
| maze_c3 | 1037 | {99, 1037} | [99, 1037] | 2 B | 2 | 0x40 FINALE |

- 每图 `ok=true`、`issues=[]`；每缺失区仅改 1 字节，候选外零改动（`other_area_attr_changed=false`）。
- 候选区均不含 CHECKPOINT，AABB±150u 内 CHECKPOINT 区数 = 0（`checkpoint_hits_aabb150=[]`），避免“转场进场首帧空柜”。
- 口径差异说明：学习线以柜体 AABB 到区矩形算 40u，maze 多出 206/214/197；本编脚本沿用 R713/R714 的 origin 到区矩形口径，未补这 3 区；实机开柜 6/6 已证明引擎选中区落在已补集合内。

### 3.3 最终 BSP / NAV 审计（`logs/pak_final_audit_r717.json`，`all_ok=true`）

| 地图 | BSP 字节 | BSP SHA256 | NAV 字节 | NAV SHA256 | NAV 头 bsp_size | 柜实体数 | PAK 与基线 |
|---|---:|---|---:|---|---:|---:|---|
| bridge_c1 | 4,573,203 | `55a3eba7928dda1c1602153de2c754446f0b543e375090ad62a76d7c86b811aa` | 51,483 | `9c97f09e3cd5892e426b4d8ddec4d53c96b91626d03ec299ba46693971d0f7e3` | 4,573,203 | 1 | 逐字节一致 |
| bridge_c2 | 5,872,174 | `95d49f0dd3cc43087397676413c0c7593c2829ea253aa7c931d6aaea9eea6d3d` | 368,330 | `c5434dcdd7258437f2d360edbc2ef7cce0363683f8a92eb7c3181218deba6eac` | 5,872,174 | 1 | 逐字节一致 |
| bridge_c3 | 4,058,622 | `0cf3d1ab62697b7faa1b207db380cc51e64a2ee6ecb92f502544d8fee61f873c` | 72,423 | `39f7f58ef55fc518001e533952d0c98d34c8c8ec81005618130d5861f1b6a21e` | 4,058,622 | 1 | 逐字节一致 |
| maze_c1 | 23,065,301 | `1080f83ee0fcaf1304e6180507a9ae29c0380e43dab09c5f700d8a0694899f5c` | 290,327 | `ad58cf68925d50b45d2a1ee0ed0adfa5cd5d4b8a57b02aac362a0be22a449e87` | 23,065,301 | 1 | 逐字节一致 |
| maze_c2 | 18,804,454 | `e289744daeb068c7afb03d4f43f45ff0dfd42917050027b3f6a5b8514ca7f1cd` | 433,876 | `529ae04c655a2f01301960f0406edc4b2a44647100ce0097b099fc0862e6120e` | 18,804,454 | 1 | 逐字节一致 |
| maze_c3 | 28,463,305 | `73930c303edede58b29a9b926f4866cbcbb0a30289475e9e646d13c01f952cdc` | 205,399 | `74d09154915d48dabee0e828fa4852d8fed7abfe0b7fffbb885fe9d1d1d79077` | 28,463,305 | 1 | 逐字节一致 |

- 所有条目 `ok=true`、`issues=[]`：PAK 与基线逐字节一致（`pak_identical_to_baseline=true`、`pak_only_base=[]`、`pak_only_new=[]`、`pak_base_content_identical=true`）、DCT > 1,000,000 B、NAV 头 `0xfeedface` 且 `nav_bsp_size == bsp_bytes`、BSP 柜数=1。
- bridge 候选 BSP 单图较旧基线小 174,252 B：原因是 srctools 注入后重存去除基线 BSP 尾部 padding；所有 lump 内容除 ENTITIES +96 B 外一致（srctools 对比），且 `REUSE_NAV` 通过、六图实机加载正常。
- maze c1 的 `func_precipitation`（城市雨，非碰撞天气体积）在本轮静态验收的 `NON_SOLID_KEYS` 中排除，不影响柜体贴墙/贴地/净空判定。

### 3.4 静态验收（`logs/verify_cabinet_r717.json`，脚本 `r717_verify_cabinet.py`，6/6 PASS）

| 地图 | origin (x,y,z) | yaw | HealthCount | 静态 kit / pills / ammo | 最近区 | 贴墙背/前命中 | 贴地 下/上实心 | 24u 净空实体 | AABB±150 CK 区 | 期望出包 |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| bridge_c1 | (8631, 160, 0) | 180 | 2 | 3 / 1 / 6 | 12 (0x40) | 1 / 0 | 1 / 0 | 0 | 0 | 急救包 |
| bridge_c2 | (9143, 160, 0) | 180 | 2 | 3 / 1 / 7 | 11 (0x40) | 1 / 0 | 1 / 0 | 0 | 0 | 急救包 |
| bridge_c3 | (9143, 160, 0) | 180 | 2 | 3 / 1 / 7 | 17 (0x40) | 1 / 0 | 1 / 0 | 0 | 0 | 急救包 |
| maze_c1 | (2170, 4080, 0) | 180 | 2 | 3 / 4 / 10 | 376 (0x40) | 1 / 0 | 1 / 0 | 0 | 0 | 急救包 |
| maze_c2 | (2170, 4080, 0) | 180 | 2 | 2 / 4 / 9 | 1503 (0x40) | 1 / 0 | 1 / 0 | 0 | 0 | 急救包 |
| maze_c3 | (2170, 4080, 0) | 180 | 2 | 3 / 4 / 10 | 1037 (0x40) | 1 / 0 | 1 / 0 | 0 | 0 | 急救包 |

- 每图 `ok=true`、`issues=[]`；六图实体差均为 `{"prop_health_cabinet": +1, "weapon_first_aid_kit_spawn": −1}`，静态 kit 恰比基线少 1、pills 不变（bridge 1、maze 4）。
- 几何断言全通过：柜体旋转 hull 穿模 0、贴墙背实前空、贴地实心、24u 内无实体、`origin_z_vs_nav_floor <= 0.1`、`expect_kit_reasons=["nearest_area_FINALE"]`。
- 静态验收中的开柜截图路径均指向 `_r717_work/shots/probe_r717/<map>_cabinet_open.png`（实际由下一节实机探针生成）。

---

## 4. 候选 VPK 重打（`logs/repack_all_r717.json`，脚本 `repack_campaigns_r717.mjs`）

- 方法：以本轮基线正式包为底，用 `vpk.exe` 仅替换 6 件 `maps/<map>.bsp|.nav`，其余条目保持原字节。
- bridge：28→28 条，22 条逐字节不变，新包 **51,629,293 B** / SHA256 `37ba932ecbdb0c86b3463bc71558164f9700a813af6a5b1b648ff2ad576c2c43`（旧 52,152,043 B / `e63851d91c5b…22a0d`）。
- maze：21→21 条，15 条逐字节不变，新包 **106,221,485 B** / SHA256 `2bba92c9fb23af2f125fecba10f3097bc57be74e69404cbea258c8ce92c0caeb`（旧 106,221,203 B / `e58643e6871d…d993dc`）。
- `all_ok=true`；旧包副本 `baseline_final/` 与磁盘 SHA 复核一致；新包条目数/字节数/SHA 与 `out_r717` 候选一致。

---

## 5. 实机开柜探针与候选正式 VPK console 复测

### 5.1 实机开柜探针（`logs/probe_r717.json`，脚本 `run_cabinet_r717.py` + `r717_cabinet_probe.nut.tmpl`）

- 6/6 PASS：`all_pass=true`、`residual_process=[]`、`addons_held=13`、`addons_restored=13`。
- 每图真实 `+use/E` 开柜：首轮 `attempt=0` 成功，`m_isUsed` 0→1、`GetSequence()` 0→1 且 `GetSequenceName(1)=="Open"`、`m_CollisionGroup` 0→4（INTERACTIVE）；`round_start_post_nav` 后柜周 150u 内生成 `weapon_first_aid_kit_spawn=2`（= HealthCount）、`weapon_pain_pills_spawn=0`；逐件真实拾取 2/2，`kit=0/pills=0` 台面清空。

| 地图 | 单图耗时(s) | 开柜 | 生成急救包 / 药片 | 拾取 | 截图字节 |
|---|---:|---|---:|---:|---:|
| bridge_c1 | 29.1 | attempt=0, Open, cg=4 | 2 / 0 | 2/2 | 1,618,106 |
| bridge_c2 | 29.4 | attempt=0, Open, cg=4 | 2 / 0 | 2/2 | 1,582,874 |
| bridge_c3 | 28.5 | attempt=0, Open, cg=4 | 2 / 0 | 2/2 | 1,663,611 |
| maze_c1 | 29.7 | attempt=0, Open, cg=4 | 2 / 0 | 2/2 | 2,053,111 |
| maze_c2 | 29.5 | attempt=0, Open, cg=4 | 2 / 0 | 2/2 | 2,161,234 |
| maze_c3 | 28.6 | attempt=0, Open, cg=4 | 2 / 0 | 2/2 | 2,072,363 |

- 主代理已逐张 `Read` 6 张 `_r717_work/shots/probe_r717/<map>_cabinet_open.png`：六图均见柜门双开、柜内隔层上 2 个急救包（bridge 为白色柜体、maze 为红/粉色柜体，均 `medicalcabinet02.mdl` 外观/光照差异），无黑屏/穿模/悬浮。`logs/console_probe_<map>_20270101_062918.log` 为探针 console 归档；六图 `console_bad_final=[]`。

### 5.2 候选正式 VPK console 复测（`logs/console_retest_r717.json`，`all_pass=true`）

- 脚本 `run_console_retest_r717.py` 临时保管 addons 到 `_r717_work/addons_hold_20270101_063238`，逐套挂载 `out_r717/bridge|maze/*_campaign.vpk` 测试；结束后恢复 13/13 addons 与 addonlist，`residual_process=[]`，无 `left4dead2.exe` 残留。
- 6/6 图 `load_ok=true`、`precheck_ok=true`、`postcheck_ok=true`、`missing_hiding_spot_final=0`、`corrupt_navigation_final=0`、`console_bad_final=[]`；单图 32.7–33.2 s。

| 地图 | load/pre/post | Missing Hiding Spot | Corrupt navigation | console 坏行 | 耗时(s) | 截图字节 |
|---|---|---:|---:|---|---:|---:|
| bridge_c1 | true/true/true | 0 | 0 | 0 | 32.7 | 1,993,136 |
| bridge_c2 | true/true/true | 0 | 0 | 0 | 32.8 | 2,113,479 |
| bridge_c3 | true/true/true | 0 | 0 | 0 | 32.7 | 1,935,555 |
| maze_c1 | true/true/true | 0 | 0 | 0 | 33.2 | 2,362,108 |
| maze_c2 | true/true/true | 0 | 0 | 0 | 32.7 | 2,595,073 |
| maze_c3 | true/true/true | 0 | 0 | 0 | 32.7 | 2,445,516 |

- 主代理已逐张 `Read` 6 张 `_r717_work/shots/console_r717/<map>_r717.png`：bridge 三图为正常第一人称开局画面（角色/地面/手枪 HUD 正常），maze 三图为正常室内第一人称（提示文本「[MAZE] The north gate opens only when all 3 generators are online」与箱子/墙面正常），无黑屏、无 NAV 条纹、无 error 占位。

---

## 6. 只读学习线（`repo/reports/r717_study_bridge_maze_health_cabinet.md` + `r717_study_sources.json`）

- 规模：study.md 31,526 B、sources.json 17,653 B；工具与证据留在 `D:\L4D2_Work\_r717_study\tools\`（`evidence\inspect_pkg_r717.json/.txt`、`candidates_r717.json/.txt`、`source_quotes.txt`、`evidence\_tmp_*.nav` 等）。
- 核心结论：① 六图基线 `prop_health_cabinet=0`、属性区=0、`info_changelevel=0`、`trigger_finale=0`，`.nav` 非零 spawn_attr 全 0；② 换关为 `trigger_multiple`→`point_servercommand changelevel` / c3 `EndGame`，只能补 FINALE、不补 CHECKPOINT；③ 对现行 R717 候选快照静态全过（柜体旋转 hull 6×7×5 点内 0 命中、背墙实/正面前空/地板实、站位 capsule 0 穿模、最近点实体桥门框 87.8u、迷宫顶灯 58.4u）；④ `HealthCount=2` 合理建议保持（每图删 1 颗静态包换 HC=2 柜，净 +1 包，+25%–+33%）；⑤ 备选点位：桥北门垛 `(total-73,420,0)` yaw180 六图可用、桥 c1 起点安全屋西/南墙可用（桥 c3 无起点安全屋墙体不可照搬）、迷宫出口西墙与入口安全屋东/南/西墙可用。
- 边界：学习线按 AABB 40u 给出 maze 候选并集含额外 206/214/197；主代理沿用 origin 40u 口径未补，但实机出包 6/6 已覆盖。学习线全程只读，未启动游戏/编译/改 repo/autopilot/final_packages/地图。

---

## 7. 正式包收口（`final_packages/`，`logs/final_update_r717.json`）

- `update_final_packages_r717.py` 先断言 R717 全链证据（基线、PAK 复用、NAV 复用、FINALE 补丁、静态验收、开柜探针、console 复测、重打包），再执行：
  - 复制 `out_r717/bridge/bridge_campaign.vpk`、`out_r717/maze/maze_campaign.vpk` 到 `final_packages/` 并复核字节与 SHA；
  - 更新 `SHA256SUMS.txt` 的 bridge/maze 两行，逐包复核九包 9/9 全部匹配；
  - 更新 `README.md`：标题「# L4D2 最新战役 VPK 统一归档（2027-01-01 R717 后）」，第 4 行追加 R717 叙述段，替换 bridge/maze 表格行（来源轮次 R717、新字节/新 SHA/R717 说明）；修正一处「每图像素实体差」措辞为「每图实体差」。
- 九包结果（`final_packages/SHA256SUMS.txt` 9/9 校验通过）：

| 包 | 字节 | SHA256（前 12 位） |
|---|---:|---|
| metro_campaign.vpk | 116,192,318 | `44eb94e96db1` |
| city_campaign.vpk | 475,725,049 | `e5d99380ea0c` |
| maze_campaign.vpk（R717） | 106,221,485 | `2bba92c9fb23` |
| skyisle_campaign.vpk | 27,802,242 | `a238efb39c84` |
| cruise_campaign.vpk | 48,060,967 | `34eb7d3cbd89` |
| bridge_campaign.vpk（R717） | 51,629,293 | `37ba932ecbdb` |
| island_campaign.vpk | 232,530,972 | `8848b5232931` |
| highrise_campaign.vpk | 475,732,030 | `9219b110da86` |
| wheat_campaign.vpk | 203,382,960 | `6c894b4d3d37` |

---

## 8. 未完成项、风险与信心指数

| 项 | 状态 / 说明 | 信心指数 |
|---|---|---:|
| 六图柜实体/朝向/贴墙/贴地/净空/NAV FINALE 静态验收 | 6/6 PASS，数值来自 `logs/verify_cabinet_r717.json`、`logs/nav_finale_patch_r717.json` | 9.5/10 |
| 实机开柜探针 6/6 + 逐件拾取 2/2 + 截图目检 | 6/6 PASS，真实 +use/E、attempt=0、2 急救包 0 药片，6 张探针图已 Read | 9.5/10 |
| 候选正式 VPK console 复测 6/6 + 截图目检 | 6/6 PASS，告警/坏行 0、addons 13/13、无残留，6 张 console 图已 Read | 9.3/10 |
| 正式包复制 + SHA256SUMS 九包 9/9 + README | `UPDATE_FINAL_OK`，九包复核 9/9 | 9.5/10 |
| 学习线归档（只读，未参与编译/游戏） | study.md + sources.json 归档 repo/reports，隐私扫描 0 命中 | 9.0/10 |
| **未做整关通关走图 / 不覆盖换关后进场场景** | 本轮探针只验证“站柜前开柜→拾取”；六图仍是旧式换关，无 `info_changelevel`，未做连续通关/转场后进场观察；已按设计只补 FINALE 防空柜 | **6.5/10（<7，已标注）** |
| **maze 学习线 AABB 40u 额外 3 区（206/214/197）未补** | 实测引擎选中区已覆盖，出包 6/6；若后续希望与学习线 AABB 口径完全一致可再补 3 字节并重跑全链 | **7.5/10** |
| R706 视频精看 / R716 cruise HC 平衡与导演副作用 | 仍保持原队列状态（R706 IN_PROGRESS，R716 READY），本轮未改动 | — |
| 综合信心 | — | **9.2/10** |

---

## 9. 证据索引

- 工作目录：`D:\L4D2_Work\_r717_work\`；生成器备份 `_r717_work\backup_generator\make_bridge_alone.py.baseline`、`make_maze_alone.py.baseline`。
- 关键日志：`logs\{baseline_r717.json, build_r717_all.exit, build_bridge_r717.log, build_maze_r717.log, pak_inject_r717.json, nav_reuse_r717.json, nav_finale_patch_r717.json, expect_r717.json, verify_cabinet_r717.json, probe_r717.json, probe_<map>_r717.json, repack_all_r717.json, repack_bridge_vpk_r717.json, repack_maze_vpk_r717.json, pak_final_audit_r717.json, console_retest_r717.json, console_retest_r717_progress.json, final_update_r717.json}`。
- 实机截图：`_r717_work\shots\probe_r717\<map>_cabinet_open.png`（6 张）、`_r717_work\shots\console_r717\<map>_r717.png`（6 张）。
- 候选包：`_r717_work\out_r717\bridge\bridge_campaign.vpk`、`_r717_work\out_r717\maze\maze_campaign.vpk`；正式包：`final_packages\bridge_campaign.vpk`、`final_packages\maze_campaign.vpk`。
- 学习线：`D:\L4D2_Work\_r717_study\`；仓库归档 `repo\reports\r717_study_bridge_maze_health_cabinet.md`、`repo\reports\r717_study_sources.json`。
- 生成器：`repo\tool\make_bridge_alone.py`、`repo\tool\make_maze_alone.py`。
