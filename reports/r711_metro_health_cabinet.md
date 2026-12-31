# R711：metro 三图落地官方急救站 `prop_health_cabinet`（静态 + 实机开柜/拾取全链收口）

- 轮次：R711（长期自动巡航轮次；项目长期目标「L4D2 随机地图生成器」之玩法机关/物资补齐线）
- 日期：2027-01-01（UTC+8）
- 性质：主代理直接执行；并行一条只读学习线（R702 急救站源码研究 `_r711_study/study.md`，53KB，产物见 §7）
- 范围：仅 `metro` 一套 3 图（`metro_c1`/`metro_c2`/`metro_c3`）；其余 Group A 9 图急救站留待后续轮次
- 门禁：`guard.ps1` token `264aeed84a1f`（收尾 `-Action end` 释放）
- 授权口径：用户 2027-01-01 00:30 左右「可以先干其他的」→ 主代理切回本机 Windows（`client:582478:3446342790182602`）跑本地工程线；视频精看线仍受用户「我说了视频明天下午2点再看」约束，2027-01-01 14:00 前不下载/不批量 ASR（用户要求）

## 1. 结论摘要

- **做了什么**：把官方可交互急救站实体 `prop_health_cabinet`（模型 `models/props_interiors/medicalcabinet02.mdl`）正式落地到 metro 三图：c1/c2 出口安全屋各 1 座 `HealthCount=3`（`metro_health_cabinet_end`）、c3 终局屋 1 座 `HealthCount=2`（`metro_health_cabinet_finale`），均 yaw 270 贴墙摆放、贴地。
- **生成器改动（主代理裁定）**：`tool/coord2map.mjs` 仅 +40 行（全中文注释）：metro 出口安全屋分支统一几何公式（`_chHalf=200`、`_chTh=SPEC.wallThickness`、`_chZ=floor(groundMin(center±200))-4+24` 与地板盒顶一致、`_chOff=100`、按出口门朝向法线贴墙：yaw 270/90/180/0 对应 `cy+183`/`cy-183`/`cx+183`/`cx-183`）；`_chFinale=!_hasNextMap` 决定 targetname 与 `HealthCount`（终局 2 / 检查点出口 3）；c3 原本专用终局柜块同步删除，避免出现两座柜。
- **全链结果（全部 PASS）**：
  1. 冷生成编译：VMF c1 5,184,935 B / c2 5,159,603 B / c3 5,256,307 B；VBSP 产出 BSP 15,125,308 / 15,668,956 / 16,620,716 B（`build_metro_r711_v3.log`）。
  2. PAKFILE 注入（复用同图基线完整 PAKFILE，含 DCT/cubemap）：`inject_pak_r711.py` 3/3 ok，非 PAKFILE lump 逐项不变、PAK SHA 与基线一致、实体差异仅新增 1 个 `prop_health_cabinet`（hammerid 重排已忽略）；注入后 BSP 16,618,770 / 17,162,426 / 18,114,245 B。
  3. NAV：`run_nav_reuse_r711.py` 3/3 `REUSE_NAV`，仅头 offset12..15 `bspSize` 对齐新 BSP 长度，其余字节逐字节一致。
  4. 静态验收：`r711_verify_cabinet.py` 3/3 all_ok（柜体计数 1、HealthCount 3/3/2、AABB 外扩 150u 命中 4 个 CHECKPOINT 区（c1/c2）或最近 NAV 区含 `SPAWN_FINALE`（c3，171 区），期望产出急救包；贴墙背实前空、`origin_z` 与 NAV 地面差 0.031u）。
  5. VPK 重打：`repack_campaigns_r711.mjs` 以 R701 正式包（92 条目，116,191,655 B，SHA `21626710…`）为基线，仅替换 6 件 `maps/metro_c{1,2,3}.{bsp,nav}`，其余 86 条逐字节不变；新包 **116,192,318 B**，SHA256 **`44eb94e96db1d0c1bd96ed029b78641c071fff0fd7e8ff54832ebd7d2b7d08ba`**。
  6. 实机开柜探针：3/3 PASS（详见 §4）。
  7. console 复测：`run_console_retest_r711.py` 3/3 PASS（load/pre/post 全真、Missing Hiding Spot=0、Corrupt navigation=0、致命报错 0 条、3 张 1280×720 截图、addons 13/13 恢复、无残留）。
  8. 正式包：`final_packages/metro_campaign.vpk`、`SHA256SUMS.txt`、`README.md`（标题改「2027-01-01 R711 后」+ 叙述 + metro 行）已更新，九包 9/9 SHA 核对通过（`logs/final_update_r711.json`）。

## 2. 期望值（静态验收 vs 实机读回）

| 地图 | 柜 origin | yaw | targetname | HealthCount | 期望产出判据（静态） | 实机 round_start_post_nav 生成 |
|---|---|---:|---|---:|---|---|
| metro_c1 | 4749.98, 3181.99, -748 | 270 | `metro_health_cabinet_end` | 3 | AABB+150 重叠 CHECKPOINT 区 4 个 | `kit_spawn=3 pills_spawn=0` |
| metro_c2 | 3231.41, 4747.97, -748 | 270 | `metro_health_cabinet_end` | 3 | AABB+150 重叠 CHECKPOINT 区 4 个 | `kit_spawn=3 pills_spawn=0` |
| metro_c3 | 4658.77, 3320.06, -748 | 270 | `metro_health_cabinet_finale` | 2 | 最近 NAV 区含 `SPAWN_FINALE`（171 区，ck150=0） | `kit_spawn=2 pills_spawn=0` |

三图 yaw270 → 柜面法线朝向 −Y（`fx=1.19e-8, fy=-1`），探针主机站位 = 柜前 38u（`y = origin.y − 38`）。

## 3. 源码/机制依据（学习线 `_r711_study/study.md` 核心事实）

1. `prop_health_cabinet` 在 `round_start_post_nav` 时 `SpawnItems()` 生成 1~4 个 `weapon_first_aid_kit_spawn`/`weapon_pain_pills_spawn`（`HealthCount` 被 clamp 1..4）：原点 1000u 内有 Checkpoint 且 Checkpoint 范围与柜 AABB 外扩 150 重叠 → 急救包；否则 `WorldSpaceCenter` 最近 nav 区带 `SPAWN_FINALE(0x40)` → 急救包；否则药片。
2. +USE 只做四件事：`m_isUsed=true`、`PropSetSequence(ACT_DOOR_OPEN)`、`SetCollisionGroup(COLLISION_GROUP_INTERACTIVE)`、发声。L4D2 `const.h` 枚举：`NONE=0 / INTERACTIVE=4`。
3. 过渡（非 restart 的 IsTransitioned）时若最近 Checkpoint 非 outward-facing 且最近区为 `SPAWN_CHECKPOINT` → 进图即空柜，因此只放出口安全屋与终局屋，不放起点屋。
4. `+USE` 选目标：以 EyePositionZOnly 为球心半径 `player_use_radius(96)+32=128u` 找候选，未用柜 HIGH 优先级压过物品 NORMAL，视线锥 `dot ≥ z_use_tolerance 0.82`（约 35°）；用后变 LOW 不可再交互 → 探针主机持手枪（避免"放下即掉"容差收紧到 0.98）。
5. 拾取：`CWeaponSpawn::Use` 给包后 `UTIL_Remove` 生成物；同名已持有不能重复捡（每柜测一次即可）；bots 会穿柜取物 → 探针 `director_stop` 并清感染者。

## 4. 实机开柜探针（v4，3/3 PASS）

探针结构（`_r711_work/run_probe_r711.py` + `r711_cabinet_probe.nut.tmpl`）：临时保管 13 项 addons → 只放松散 `maps/metro_c*.{bsp,nav}` + `scripts/vscripts/r711_cabinet_probe.nut` → 启动游戏（`-insecure +sv_lan 1 -console -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay +sv_cheats 1 +map <map> coop`）→ VScript 探针 phase0 等 `round_start_post_nav` 并发送 `director_stop`/`director_convert_pills 0` 等 → 扫回 `HC_CAB`/`HC_FACING`/`HC_ROUND_POST_NAV` → 主机传送到柜前 38u → VScript 每 0.3s 打 `HC_AIM_STATE eyaw/epitch`，Python 用 `mouse_event` 鼠标闭环把视角转到 3° 内 → VScript `+use` + Python 补发真实 E 键 → 0.55s 后 `-use` → 1s 后 `HC_AFTER_USE` 判定 → 逐件传送拾取 → `R711_PROBE_DONE`。

| 地图 | 耗时 | 瞄准闭环 | 开柜 attempt / 方式 | `m_isUsed` | `GetSequence()` → `GetSequenceName` | `m_CollisionGroup` | 柜内生成 | 逐件拾取 |
|---|---:|---|---|---|---|---|---|---|
| metro_c1 | 31.8s | 2 步鼠标，`eyaw=1.56° epitch=-0.52°` | 0 / `aimed` | 0→1 | 0→1，`Open` | 0→4 | 3 急救包 / 0 药片 | 3/3 |
| metro_c2 | 31.9s | 2 步，`1.56° / -0.59°` | 0 / `aimed` | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 |
| metro_c3 | 29.3s | 2 步，`1.56° / -0.59°` | 0 / `aimed` | 0→1 | 0→1，`Open` | 0→4 | 2 / 0 | 2/2 |

c1 关键日志摘录（同 `logs/probe_metro_c1_r711.json` 内 console 副本）：

```
[R711] HC_CAB ... org=4749.98,3181.99,-748 name=metro_health_cabinet_end ... used=0 seq=0 cg=0 has=true ptype=integer int=0
[R711] HC_ROUND_POST_NAV t=4.13333 kit_spawn=3 pills_spawn=0 used=0 seq=0 cg=0
[R711] HC_STAND attempt=0 x=4749.98 y=3143.99 z=-747 dist=38
[R711] HC_AIMED attempt=0 eyaw=1.56001 epitch=-0.519272 yaw=88.44 pitch=35.772 sec=0.733333
[R711] HC_AFTER_USE attempt=0 tag=aimed used=1 seq=1 seqn=Open cg=4 has=true ptype=integer int=1
[R711] HC_OPEN_OK attempt=0 method=aimed used=1 seq=1 cg=4
[R711] HC_POST_ITEMS kit_spawn=3 pills_spawn=0 kit=0 pills=0 spawns=3 used=1 seq=1 cg=4
[R711] HC_PICKUP idx=0 cls=weapon_first_aid_kit_spawn ... alive=0 active=weapon_pistol hp=40 remaining_spawns=2
... （idx=1 remaining=1，idx=2 remaining=0）
[R711] HC_PICKUP_SUMMARY map=metro_c1 picked=3/3
R711_PROBE_DONE map=metro_c1 ok=1
```

- **判据全部为实机读回**（每图 15 项 checks 全 True：load/done/console_clean/cab_count_eq_1/origin_match/facing_match/model_ok/name_ok/unused_before_use/open_event/used_after_open/seq_open_after/cg_interactive_after/items_eq_hc/pickup_at_least_1），探测全程 console 无 `AN ERROR HAS OCCURRED`/`SCRIPT ERROR`/致命错误。
- **截图目检（主代理）**：`shots/probe_r711/metro_c1_cabinet_open.png`（1,926,207 B）与 `metro_c3_cabinet_open.png`（1,956,038 B）均可见柜门双开、搁板上急救包实物与准星高亮；c1 三包、c3 两包与 `HealthCount` 一致。
- **探针迭代实证（供后续轮次参考）**：
  - v1 失败：`host.EyeAngles().yaw` 在 L4D2 VScript 无 `.yaw` 字段 → 改读 `NetProps.GetPropFloat(host,"m_angEyeAngles[1]/[0]")`。
  - v2 失败：`cl_yawspeed`/`cl_pitchspeed` 不是 L4D2 cvar（Unknown command）；`+lookdown` 无效（pitch 恒 0）；`EntFireByHandle` 在 logic_script 作用域不存在；`NetProps.GetPropBool` 抛错（返回 -1）。但 v2 意外证实服务器 console `+use` 半径判定生效（未瞄准也能开柜）。
  - v3 失败：pitch 方向搞反（`+dy` 让 `m_angEyeAngles[0]` 0→+45→钳在 +89），主机一直朝天看导致 18s 瞄准超时 ×3 次、开柜失败（`logs/probe_run_r711_v3.log`）。同时确认 `NetProps.GetPropType(cab,"m_isUsed")=="integer"`、`GetPropInt` 读 0/1 正常（学习线 U1 悬案解除）；`HasProp` 返回的是 bool `true`，Squirrel 里 `true == 1` 为 false。
  - **v4 修正**：Source 引擎约定 `pitch` 正 = 低头（`AngleVectors forward.z = -sin(pitch)`）→ VScript `want_pitch = atan2(-dz, hd)`，Python `dy = +epitch*gain`（负 dx 仍使 yaw 增大，本机约 8.5 counts/°；pitch 约 6.25 counts/°）；初始 gain 4.0，误差不降反升才减半。修正后三图均 2 步鼠标、0.73s 内收敛，attempt=0 一次开柜。Python 端 `HC_FACING` 正则补科学计数法（`1.19249e-008`）。

## 5. 回归与产物清单

| 项 | 结果 | 验证来源（`D:\L4D2_Work\_r711_work\logs\`） |
|---|---|---|
| 基线提取 | 3 图 BSP/NAV 与 `final_packages/metro_campaign.vpk` 副本 SHA 一致 | `baseline_r711.json` |
| 构建 v3 | 3/3 退出码 0 | `build_metro_r711_v1/v2/v3.log`、`out_r711/metro/` |
| PAK 注入 | 3/3 ok（DCT 保留、非 PAKFILE lump 不变、仅 +1 实体） | `pak_inject_r711.json` |
| NAV 复用 | 3/3 `REUSE_NAV`，仅 offset12..15 变化 | `nav_reuse_r711.json` |
| 静态验收 | 3/3 all_ok | `verify_cabinet_r711.json` |
| VPK 重打 | ok，92 条目，86 条未变条目逐字节核验，CRC 全过 | `repack_metro_vpk_r711.json`、`repack_all_r711.json` |
| 实机开柜探针 | 3/3 ok，all_pass，addons 13/13 恢复，无残留 | `probe_r711.json`、`probe_metro_c{1,2,3}_r711.json`、`console_probe_metro_c*_*.log`、`shots/probe_r711/` |
| console 复测 | 3/3 PASS（各约 33.2s，截图为最终 VPK 实机画面） | `console_retest_r711.json`、`console_metro_c{1,2,3}_r711.log`、`shots/console_r711/` |
| 正式包更新 | metro 行更新、九包 9/9 | `final_update_r711.json`、`final_packages/SHA256SUMS.txt`、`README.md` |

最终正式包：`D:\L4D2_Work\final_packages\metro_campaign.vpk` = 116,192,318 B，SHA256 `44eb94e96db1d0c1bd96ed029b78641c071fff0fd7e8ff54832ebd7d2b7d08ba`（旧 R701 包 116,191,655 B，SHA `21626710fc5c6cebcca24170cf2bd610db9582c332286b2b0302f1fc701f1684`）。

## 6. 边界与遗留

- **本轮只做 metro**：R702 学习线建议的 Group A 12 图急救站，其余 9 图（city/highrise/skyisle）未动，仍为 0 座 `prop_health_cabinet`，留待后续轮次。
- **联网/视频线**：`watch_queue.json` 685 条、noted 230/685 未变（用户要求 2027-01-01 14:00 前不下载/不批量 ASR）。
- 探针期间 addons 全量保管，结束后 13/13 恢复、`addonlist.txt` 还原、松散 `maps/metro_c*` 与 vscript 归档至 `game_loose_archive/`。

## 7. 学习线产物（只读，不启动游戏/不编译）

- `D:\L4D2_Work\_r711_study\study.md`（53KB：§0 核心结论、§1.2 NetProps 方法表、§1.4 碰撞组枚举、§1.5 +USE 选目标 `terrorplayeruse.cpp L152-548`、§1.6 拾取 `itemweaponspawn.cpp`、§2 按键/远程路径实证）。
- `_r711_study\sources.json`、`_r711_study\tools\cabinet_zone_r711.py`、`symbol_probe_r711.py`、`tools\evidence\*`。
