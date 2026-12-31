# R713：Group B 其余 6 图落地官方急救站 `prop_health_cabinet`（island / wheat 全链收口）

- 轮次：R713（长期自动巡航主线轮次；项目长期目标「L4D2 随机地图生成器」之玩法机关/物资补齐线）
- 日期：2027-01-01（UTC+8）
- 性质：主代理直接执行；并行一条只读学习线（`_r713_study/study.md`，31,852 B，见 §8）
- 范围：Group B 本轮 6 图——island c1/c2/c3、wheat c1/c2/c3（Group B 共 9 图，本轮完成 6 图，余图留待后续队列）
- 门禁：`guard.ps1` token `d4c822374cd3`（本轮持有，收尾 `-Action end` 释放）
- 口径：仅本机 Windows（`client:582478:3446342790182602`）；本地提交不 push；所有新增代码/注释带中文；质量优先，技术分歧主代理直接裁定；实机测试前先读 `console.log` 确认无报错
- 数据来源约定：本报告所有数字后括注证据文件，均位于 `D:\L4D2_Work\_r713_work\` 或仓库 `reports\`、`final_packages\` 下

## 1. 结论摘要

- **做了什么**：把官方可交互急救站 `prop_health_cabinet`（`models/props_interiors/medicalcabinet02.mdl`、`HealthCount=3`）落地到 island / wheat 六图：
  - island：c1/c2 出口安全屋 `island_health_cabinet_end`，c3 灯塔救援关室内 `island_health_cabinet_finale`；
  - wheat：c1/c2 出口安全屋 `wheat_health_cabinet_end`，c3 终点屋 `wheat_health_cabinet_finale`。
- **生成器改动（`tool/coord2map.mjs`，未推送）**：
  1. `_openChamber` 灯塔室分支新增 `island_c3` 急救站：挂门洞正对面八边形内墙（`faceIndex=(doorIdx+4)%8`、`origin=(-4034.83,92.36,1177)`、`yaw=0`、`HC=3`、`stats.islandEndHealthCabinet`）。
  2. 安全屋 shed 分支新增 `^(island|wheat)_c\d+$`：`targetname=<camp>_health_cabinet_<finale|end>`、`HC=3`、`stats.islandWheatEndHealthCabinet`；统一按墙法线贴墙、`z=地板顶 z0+24`。
  3. 贴墙横向偏移 `_chOff3` 经逐图几何/NAV 扫描后裁定：`island_c2`/`wheat_c3` 保持 `+100`，其余四图改 `-100`（原因见 §3）。
  4. 注释按坐标方向 `y±/x±` 写，避免罗盘南北歧义（R712 学习线指出的旧注释问题）。
- **全链结果（全部 PASS；逐项证据见 §4–§6）**：
  1. 六图冷生成全量重编（`run_build_r713.ps1`，后台任务退出码 0，`logs/build_r713_all.exit=ALL_OK`）。
  2. `inject_pak_r713.py` 6/6 PASS：同图基线完整 PAKFILE 回注、DCT 保留、非 PAKFILE lump 逐项不变、实体差异仅 `+1 prop_health_cabinet`（`logs/pak_inject_r713.json`）。
  3. `run_nav_reuse_r713.py` 6/6 `REUSE_NAV`：仅头 `bspSize` 对齐新 BSP 长度，其余 NAV 字节与同图基线一致（`logs/nav_reuse_r713.json`）。
  4. `patch_nav_finale_r713.py` 6/6：为每图“3D 最近区 ∪ 柜脚 40u 内底面贴地候选区”全补 `SPAWN_FINALE(0x40)`，6 图共补 11 个区、共 11 字节、候选外零改动、AABB±150 无 `CHECKPOINT`（`logs/nav_finale_patch_r713.json`）。
  5. `r713_verify_cabinet.py` 静态验收 6/6 `all_ok`：srctools 精确点内几何零穿模、背墙实前空、落地实心、3D 最近区与柜脚所有贴地候选均带 `FINALE`、`expect_first_aid_kit=true`（`logs/verify_cabinet_r713.json`）。
  6. `repack_campaigns_r713.mjs` 重打两套 VPK：island 66→66 条目（60 未变逐字节校验）、wheat 75→75 条目（69 未变逐字节校验），仅替换 6 件 BSP/NAV（`logs/repack_island_vpk_r713.json`、`logs/repack_wheat_vpk_r713.json`、`logs/repack_all_r713.json`）。
  7. 实机开柜探针最终 6/6 PASS：全部真实 `+use/E` 开柜（`m_isUsed` 0→1、`GetSequence()` 0→1 且序列名 `Open`、`m_CollisionGroup` 0→4），柜内生成 `3 急救包 / 0 药片` == `HealthCount`，6 图逐件拾取全部 `3/3`，addons 13/13 恢复、无残留（`logs/probe_r713.json`）。
  8. 正式候选 VPK console 复测 6/6 PASS：load/pre/post 全真、`Missing Hiding Spot=0`、`Corrupt navigation=0`、console 报错 0 条、addons 13/13 恢复、无残留（`logs/console_retest_r713.json`）。
  9. `update_final_packages_r713.py` 更新正式包：island / wheat 新包逐字节校验并复制、`SHA256SUMS.txt` 两行更新后九包 9/9 PASS、`README.md` 标题改「2027-01-01 R713 后」+ 追加 R713 叙述 + 更新两行（`logs/final_update_r713.json`）。

## 2. 期望值与实机读回

| 地图 | origin | yaw | targetname | HC | 3D 最近区（d） | 柜脚候选贴地区（hd） | 补 FINALE 区 | 实机生成 / 拾取 |
|---|---|---:|---|---:|---|---|---|---|
| island_c1 | 2301.74, 1753.18, 528 | 270 | `island_health_cabinet_end` | 3 | 8019（0.00） | 8019（3.18） | 8019 | 3 急救包 / 0 药片；3/3 |
| island_c2 | -3068.32, -115.30, 676 | 0 | `island_health_cabinet_end` | 3 | 862（35.48） | 862（18.32）、11166（31.68）、2942（39.24） | 862, 2942, 11166 | 3 / 0；3/3 |
| island_c3 | -4034.83, 92.36, 1177 | 0 | `island_health_cabinet_finale` | 3 | 2826（33.31） | 2826（9.83）、1174（34.83） | 1174, 2826 | 3 / 0；3/3 |
| wheat_c1 | 3334.60, 230.28, 556 | 270 | `wheat_health_cabinet_end` | 3 | 287（25.03） | 856（5.28） | 287, 856 | 3 / 0；3/3 |
| wheat_c2 | 2954.19, 3026.61, 487 | 270 | `wheat_health_cabinet_end` | 3 | 196（30.57） | 196（1.61） | 196 | 3 / 0；3/3 |
| wheat_c3 | 3518.94, 73.92, 508 | 270 | `wheat_health_cabinet_finale` | 3 | 6764（36.92） | 169（23.92）、6764（24.68） | 169, 6764 | 3 / 0；3/3 |

来源：`logs/expect_r713.json`（柜位/目标名/HC）、`logs/nav_finale_patch_r713.json`（最近区/候选/补丁）、`logs/verify_cabinet_r713.json`（静态验收）、`logs/probe_r713.json`（实机读回）；单位 u，d/hd 为包围盒最近点近似，保留 2 位小数。

## 3. 落位裁定与关键教训

1. **shed 真实几何**：`island/wheat` 的安全屋 shed 为 400×400 室内（`sx±200, sy±200`，墙厚 16u），柜体 hull 本地 `x[-1.00,11.62] y[-19.02,19.02] z[0,66.07]`；贴墙公式 `origin=内墙面+内法线×1u、z=地板顶` 与 R711/R712 同口径。
2. **±100 横向偏移逐图裁定（主代理）**：
   - `island_c1` 原 `+100` 几何干净，但最近 NAV 仅外侧区 2249（d≈54.8u）、柜脚无同层 NAV；改 `-100` 后柜位 `(2301.74,1753.18,528)` 落在室内区 8019（d=0，底面 528.03、顶 578.83），实机验证出包；
   - `wheat_c1` 原 `+100` 被非位移 `func_detail nature/ground_grass02` 刷体侵入柜体至 z≈16.8u；改 `-100` 后 `(3334.60,230.28,556)` 零穿模，最近 3D 区 287、柜脚平地候选 856（hd 5.28u，z 556.03–556.04）；
   - `wheat_c2` 原 `+100` 被 `func_detail concrete/blacktop_ext_02` 侵入柜底 0.5u；改 `-100` 后 `(2954.19,3026.61,487)` 零穿模，最近区 196（hd 1.61u）；
   - `island_c2` 试改 `-100` 会撞 `worldspawn TOOLS/TOOLSNODRAW` 12 个采样点，保持 `+100` 柜位 `(-3068.32,-115.30,676)`；
   - `wheat_c3` 原 `+100` 几何干净，保持 `(3518.94,73.92,508)`。
3. **为什么补 FINALE 不补 CHECKPOINT**：island/wheat 仍走旧 `trigger_multiple` 换关，`info_changelevel` 只是无刷体点实体，`IsOutwardFacing=false`；若标 `SPAWN_CHECKPOINT`，玩家从上一关过渡进场时柜子会被引擎置 `m_isUsed` 变空柜（R702 学习线源码 `prophealthcabinet.cpp` L116-129）。补 `SPAWN_FINALE(0x40)` 只改变出包类型，不触发自动空柜分支。
4. **首轮实机失败与修正（关键质量事件）**：
   - 首轮 `patch_nav_finale_r713.py` 只给“3D 包围盒最近区”补 FINALE。实机探针结果：island 三图与 wheat_c2 正常出 3 急救包；**wheat_c1 生成 3 个药片**（引擎 `TheTerrorNavMesh()->GetNearestNavArea(WorldSpaceCenter())` 实际选中室内地面区 **856**，而非 3D 最近的坡区 287）；**wheat_c3 生成 3 个药片**（引擎选中室内地面区 **169**，而非 3D 最近的 6764）。失败证据归档 `logs/probe_r713_firstpass_3pills_failed.json`、`logs/probe_wheat_c1_r713_firstpass_3pills_failed.json`、`logs/probe_wheat_c3_r713_firstpass_3pills_failed.json`。
   - 主代理裁定：不能只依赖包围盒 3D 近似，补丁候选集合扩大为“**3D 最近区 ∪ 柜脚 40u 内底面 z 与 origin.z 差 ≤2.5u 的贴地候选区**”，同口径收紧静态验收（所有柜脚贴地候选必须带期望位），从基线 NAV 重跑复用→补丁→静态验收→整组实机探针。
   - 修正后最终候选集合：island_c1 `{8019}`、island_c2 `{862,2942,11166}`、island_c3 `{1174,2826}`、wheat_c1 `{287,856}`、wheat_c2 `{196}`、wheat_c3 `{169,6764}`；全部候选补丁后带 `FINALE`，候选外零改动（`logs/nav_finale_patch_r713.json`）。第二轮实机探针 6/6 出 3 急救包并全部 3/3 拾取（`logs/probe_r713.json`）。

## 4. 流水线审计数据

### 4.1 PAK 注入（`logs/pak_inject_r713.json`，6/6 ok）

| 地图 | 编译原始 BSP B | 注入后 BSP B | DCT B / SHA 前缀 | 非 PAK lump 不变 | 实体差异 |
|---|---:|---:|---|---|---|
| island_c1 | 22,598,408 | 24,090,309 | 1,491,830 / `6b6b50bec302` | 是 | 仅 +1 柜 |
| island_c2 | 23,221,484 | 24,713,418 | 1,491,851 / `2e249b3455fc` | 是 | 仅 +1 柜 |
| island_c3 | 21,603,148 | 23,095,119 | 1,491,898 / `6e1ab34ccfa5` | 是 | 仅 +1 柜 |
| wheat_c1 | 22,434,504 | 23,925,841 | 1,491,249 / `a0b473933348` | 是 | 仅 +1 柜 |
| wheat_c2 | 40,601,168 | 42,092,983 | 1,491,732 / `54e9b3a8aced` | 是 | 仅 +1 柜 |
| wheat_c3 | 22,874,004 | 24,365,299 | 1,491,213 / `a9ab58f924ea` | 是 | 仅 +1 柜 |

### 4.2 NAV 复用（`logs/nav_reuse_r713.json`，6/6 `REUSE_NAV`）

| 地图 | 判定 | NAV B | bspSize 前→后 | 改头外字节一致 | 差异偏移 |
|---|---|---:|---|---|---|
| island_c1 | REUSE_NAV | 5,552,208 | 24,090,089 → 24,090,309 | 是 | [12, 13] |
| island_c2 | REUSE_NAV | 7,645,483 | 24,713,200 → 24,713,418 | 是 | [12, 13] |
| island_c3 | REUSE_NAV | 7,590,180 | 23,094,898 → 23,095,119 | 是 | [12, 13] |
| wheat_c1 | REUSE_NAV | 3,363,528 | 23,925,624 → 23,925,841 | 是 | [12, 13] |
| wheat_c2 | REUSE_NAV | 4,864,964 | 42,092,764 → 42,092,983 | 是 | [12, 13] |
| wheat_c3 | REUSE_NAV | 4,277,424 | 24,365,079 → 24,365,299 | 是 | [12] |

### 4.3 FINALE 补丁最终态（`logs/nav_finale_patch_r713.json`）

| 地图 | 3D 最近区（补前位） | 实补区 | 补后 FINALE 区数 | 改字节数 | 补后 NAV SHA 前缀 |
|---|---|---|---|---:|---|
| island_c1 | 8019（0x0） | 8019 | 1 | 1 | `83787350a644` |
| island_c2 | 862（0x0） | 862, 2942, 11166 | 3 | 3 | `30478392ff8d` |
| island_c3 | 2826（0x0） | 1174, 2826 | 2 | 2 | `d25daa02ac27` |
| wheat_c1 | 287（0x0） | 287, 856 | 2 | 2 | `335cb133c7cf` |
| wheat_c2 | 196（0x0） | 196 | 1 | 1 | `bc87cafd66eb` |
| wheat_c3 | 6764（0x0） | 169, 6764 | 2 | 2 | `64c6b881d8aa` |

6 图 `other_area_attr_changed=[]`、`checkpoint_hits_aabb150=[]`、NAV 长度不变，合计 11 个区各改 1 字节。

### 4.4 静态验收（`_r713_work/r713_verify_cabinet.py` 输出 `_r713_work/logs/verify_cabinet_r713.json`，6/6 `all_ok`）

判据：srctools `Solid.point_inside` 对柜体旋转矩形（内缩 0.5u）做 6×7×5 采样零命中任何 world/实体实心刷体；背墙命中 1、正面命中 0；地板下方实心 1、上方 0；`origin.z` 与碰撞地板顶差 0.031u；柜脚 40u 内底面贴地候选区全部带 `FINALE`；3D 最近区带 `FINALE`；`AABB±150` 内 `CHECKPOINT` 区 0；24u 内无其它实体；静态 pickup 底线不变（各图静态 kit 4 / pills 1 / ammo 5）；`expect_first_aid_kit=true` 6/6。

- 逐图几何读数：`aabb_solid_intersections=0`、`aabb_solid_intersections_unexpected=0`、`wall_back_hit_count=1`、`wall_front_hit_count=0`、`floor_below_solid=1`、`floor_above_solid=0`、`origin_z_vs_nav_floor=0.031`、`checkpoint_areas_within_aabb150=0`、`entities_within_24u=[]`、`expect_first_aid_kit=true`（`logs/verify_cabinet_r713.json`）。
- 静态期望值文件：`logs/expect_r713.json` 由新 VMF 重生成，与 BSP 内唯一 `prop_health_cabinet` 的 `origin/angles/HealthCount/targetname` 一致。

## 5. 实机开柜探针（最终 6/6 PASS）

流程（`_r713_work/run_probe_r713.py` + `r713_cabinet_probe.nut.tmpl`）：临时保管 13 项 addons → 放入候选松散 `maps/<map>.{bsp,nav}` 与探针 VScript → 启动 L4D2（`-insecure +sv_lan 1 -console -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay +sv_cheats 1 +exec r713_probe.cfg +map <map> coop`）→ phase0 等 `round_start_post_nav`、停导演/清感染者 → 探针找唯一柜并打 `HC_CAB` → 主机站柜前 38u 合法地面站位 → Python 鼠标闭环（每图 2 步）→ VScript + Python 真实 E 键 `+use` 开柜 → 读 `m_isUsed/GetSequence/GetSequenceName/m_CollisionGroup` → 扫柜周 150u 内活生成点统计 `kit_spawn/pills_spawn` → 逐件瞄准真实 origin 后 `+use` 拾取 → 全部拾完打 `R713_PROBE_DONE` → 恢复 addons。

| 地图 | 耗时 s | 瞄准步数 | 开柜 attempt / 方式 | `m_isUsed` | `GetSequence()`→序列名 | `m_CollisionGroup` | 生成 急救包/药片 | 逐件拾取 | 开柜截图 B |
|---|---:|---:|---|---|---|---|---|---|---:|
| island_c1 | 28.3 | 2 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,853,267 |
| island_c2 | 33.9 | 2 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,972,153 |
| island_c3 | 33.2 | 2 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,862,465 |
| wheat_c1 | 31.6 | 2 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,821,413 |
| wheat_c2 | 33.4 | 2 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,780,029 |
| wheat_c3 | 29.4 | 2 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,792,803 |

- 汇总：`all_pass=true`、`residual_process=[]`、`addons_held=13 == addons_restored=13`（`logs/probe_r713.json`）。首轮 2 图药片失败证据见 §3.4；第二轮为修正后整组重测。
- 主代理已逐张目检 6 张开柜截图（`_r713_work/shots/probe_r713/<map>_cabinet_open.png`）：均为红色官方急救柜双门已开、柜格内可见急救包模型（wheat 三图与 island_c2/c3 三包清晰，island_c1 视角/手部遮挡部分但探针读回 3 包且 3/3 拾取）。

## 6. 重打包、console 复测与正式包

### 6.1 VPK 重打包（`logs/repack_all_r713.json`，两套 `ok=true`）

| 战役 | 旧包 B / SHA256 前缀 | 新包 B / SHA256 | 条目数 旧→新 | 未变条目逐字节核验 | 替换 |
|---|---|---|---:|---:|---|
| island | 232,530,313 / `ad0e37a9d2a3` | 232,530,972 / `8848b52329314d0243d10d27a59b13892763d8e1810dac4e2d9fab805a50e761` | 66→66 | 60 | `maps/island_c{1,2,3}.{bsp,nav}` 6 件 |
| wheat | 203,382,304 / `86abe253913d` | 203,382,960 / `6c894b4d3d379579e0e1f5e62727a30891248881257d7a42eba805cd91b6676b` | 75→75 | 69 | `maps/wheat_c{1,2,3}.{bsp,nav}` 6 件 |

### 6.2 console 复测（`logs/console_retest_r713.json`，6/6 PASS）

| 战役/地图 | 加载/pre/post | Missing Hiding Spot | Corrupt navigation | console 报错 | 耗时 s | 截图 B |
|---|---|---|---:|---:|---:|---:|
| island_c1 | True/True/True | 0 | 0 | 0 条 | 34.6 | 1,959,760 |
| island_c2 | True/True/True | 0 | 0 | 0 条 | 34.2 | 1,977,973 |
| island_c3 | True/True/True | 0 | 0 | 0 条 | 34.4 | 2,053,992 |
| wheat_c1 | True/True/True | 0 | 0 | 0 条 | 34.0 | 2,469,720 |
| wheat_c2 | True/True/True | 0 | 0 | 0 条 | 34.2 | 2,296,840 |
| wheat_c3 | True/True/True | 0 | 0 | 0 条 | 33.8 | 2,390,232 |

- 汇总：`all_pass=true`、`residual_process=[]`、`addons_held=13 == addons_restored=13`；测试 VPK 为 `_r713_work/out_r713/<camp>/<camp>_campaign.vpk`（与正式包逐字节一致）。主代理已逐张目检 6 张 console 截图（`_r713_work/shots/console_r713/<map>_r713.png`），均为对应图正常第一人称实机画面，无黑屏/报错弹窗。

### 6.3 正式包更新（`logs/final_update_r713.json`）

- `final_packages/island_campaign.vpk`：232,530,972 B，SHA256 `8848b52329314d0243d10d27a59b13892763d8e1810dac4e2d9fab805a50e761`（R700 旧包 `ad0e37a9...`）。
- `final_packages/wheat_campaign.vpk`：203,382,960 B，SHA256 `6c894b4d3d379579e0e1f5e62727a30891248881257d7a42eba805cd91b6676b`（R700 旧包 `86abe253...`）。
- `SHA256SUMS.txt` 更新两行并逐包重算，9/9 PASS；`README.md` 标题 `2027-01-01 R713 后`、追加本轮技术叙述、更新 island/wheat 两行（`logs/final_update_r713.json`）。未推送远端。

## 7. 源码依据

1. `prop_health_cabinet::SpawnItems`：原点 1000u 内有 `CHECKPOINT` NAV 区且其 extent 与柜 AABB+150 重叠 → 急救包；否则 `WorldSpaceCenter` 最近 NAV 区含 `SPAWN_FINALE(0x40)` → 急救包；对抗模式最近 NAV 区含 `SPAWN_CHECKPOINT(0x800)` → 急救包；否则药片（R702/R712 学习线源码 `game/shared/terror/prophealthcabinet.cpp` L116-163；本轮实机 3 包/药片对照直接印证）。
2. +USE 开柜：`m_isUsed=true`、`PropSetSequence(ACT_DOOR_OPEN)`、`SetCollisionGroup(COLLISION_GROUP_INTERACTIVE=4)`（`const.h` 枚举 NONE=0/INTERACTIVE=4；`NetProps.GetPropInt` 读 `m_isUsed`）。
3. 旧 `trigger_multiple` 换关图 `info_changelevel` 无刷体/`IsOutwardFacing=false`，写 `SPAWN_CHECKPOINT` 会导致过渡进场自动空柜；统一补 `SPAWN_FINALE` 规避（R702 学习线）。
4. 本轮学习线复核补充：`SPAWN_FINALE` 不会被 `trigger_finale` 自动写入，只能由 `func_nav_attribute_region`/nav_edit 落标；`func_detail` 编译后并入世界实心碰撞；BOT 通过柜内 `weapon_*_spawn` 目标隔空开柜、依赖 NAV 连通（`_r713_study/study.md` §1）。

## 8. 并行只读学习线（`_r713_study/`）

- 产出：`D:\L4D2_Work\_r713_study\study.md`（31,852 B，8 节）、`sources.json`（来源索引），证据与脚本在 `_r713_study\tools\`（`scan_official_cabinets_r713.py`、`official_wall_clearance_r713.py`、`audit_own_safehouse_r713.py`，均中文注释）；全程只读，未碰 `autopilot/repo/_r713_work`，未编译未进游戏。
- 关键结论（数字均来自其 `study.md` 标注来源）：
  1. 官方 35 张散装 BSP 中 14 图含 16 个 `prop_health_cabinet`，模型 16/16 为 `medicalcabinet02.mdl`；`HealthCount` 分布 1→4、2→6、3→1、4→5；yaw 归一 0/90/180/270 = 5/1/5/5、非轴对齐 0 个；柜正面 48u 落点在 NAV 区内 15/16、80u 11/16；柜脚 origin 严格在 NAV 内 0/16，但同层最近 NAV 都在 32u 内（中位 14.0u）。
  2. `func_detail` 是实心碰撞体（vbsp 合并入世界模型，NAV trace 以 BRUSHONLY 命中），其侵入柜 hull/站位必须与普通墙同等告警；R712 city_c3 被 `Tools/toolsskybox` 吞掉约 40u 的换墙案例列为反面教材。
  3. 提出可落地“落位规范 v1”：P0 语义（出包三条件/终局屋必须有 FINALE 标记/换关图不要误写 CHECKPOINT）、P0 几何（OBB 对 world+func_detail+工具刷 SAT 零相交、背墙距 0–2u、站位 24u 净空、门/换关区净距）、P0 NAV（站位 `origin+forward*48` 命中同层连通 NAV，查找带 Z 分层带）、P1 物资间距/净高。
  4. 我方 Group A 12 图只读审计：12/12 站位命中 NAV、48u/80u 同区、dh 6.0–23.89u 与官方分布一致；未发现新增 FAIL。
  5. 分项信心：官方柜统计 9.0、源码机制 8.0、官方贴墙几何 7.0、我方 NAV 8.5、VMF AABB 侵入精确判定 **6.5（<7 标注）**、规范可执行性 8.5、综合 8.0（详见其 §7）。
- 本轮学习线最低要求已满足（每条结论附证据来源，脚本带上限与局限说明）。

## 9. 局限与信心指数

- 局限：
  1. 静态几何为水密点内采样（6×7×5 网格），非连续解析 SAT；本轮六图柜位全零命中且实机可开可拾，样本上未暴露漏检。
  2. NAV 最近区选别在引擎内部实现与 3D 包围盒近似存在差异（wheat_c1/c3 已实证）；本轮用“候选集合并集全部补 FINALE + 全量实机出包验证”闭环，但后续新图仍应保留“实机出包/空柜探针”作为最终门禁。
  3. 只读学习线工具对官方贴墙侧/顶/底几何受 512u 上限与叶子级射线污染（其自评 7.0），仅作规范参考，不作硬阈值。
  4. 本轮仅本地提交不 push；未做多人联机/对抗模式实测（本轮目标为 coop 起点出包与 +USE）。
- 信心指数（满分 10，<7 标注）：
  - 本轮全链收口（6 图生成器→PAK→NAV→静态→实机→重打→console→正式包）：**9.5**（每步均可复现日志/截图/哈希，二轮实机修正后全 6/6）；
  - 柜位几何/贴墙/无穿模静态结论：**9.0**（srctools 精确点内 + 实机开柜拾取双证）；
  - 出包/空柜语义（FINALE 避开旧换关 CHECKPOINT 空柜）：**9.0**（源码 + 6/6 实机 3 包/0 药片/3-3 拾取；未在跨关过渡场景单独实拍空柜对照）；
  - 正式包归档与九包校验：**9.5**（逐字节哈希复核）；
  - 只读学习线结论：**8.0**（沿用其自评综合 8.0，其中 VMF AABB 精确判定 6.5 已标注）。

## 10. 产物清单

- 生成器：`repo\tool\coord2map.mjs`（已本地提交，未 push）
- 工作链：`_r713_work\`（`run_build_r713.ps1`、`extract_baseline_r713.mjs`、`inject_pak_r713.py`、`run_nav_reuse_r713.py`、`patch_nav_finale_r713.py`、`r713_verify_cabinet.py`、`run_probe_r713.py`、`r713_cabinet_probe.nut.tmpl`、`repack_campaigns_r713.mjs`、`run_console_retest_r713.py`、`update_final_packages_r713.py`、`make_expect_r713.py`）
- 审计日志：`_r713_work\logs\`（`baseline_r713.json`、`pak_inject_r713.json`、`nav_reuse_r713.json`、`nav_finale_patch_r713.json`、`verify_cabinet_r713.json`、`expect_r713.json`、`probe_r713.json`、`probe_r713_firstpass_3pills_failed.json`、`console_retest_r713.json`、`repack_*_r713.json`、`final_update_r713.json`、构建日志/退出码）
- 截图：`_r713_work\shots\probe_r713\`（6 张开柜）、`_r713_work\shots\console_r713\`（6 张实机加载）
- 学习线：`_r713_study\study.md`、`sources.json`、`tools\`
- 正式归档：`final_packages\island_campaign.vpk`、`final_packages\wheat_campaign.vpk`、`SHA256SUMS.txt`、`README.md`
