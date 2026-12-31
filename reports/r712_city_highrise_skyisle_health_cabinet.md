# R712：Group A 其余 9 图落地官方急救站 `prop_health_cabinet`（city / highrise / skyisle 全链收口）

- 轮次：R712（长期自动巡航主线轮次；项目长期目标「L4D2 随机地图生成器」之玩法机关/物资补齐线）
- 日期：2027-01-01（UTC+8）
- 性质：主代理直接执行；并行一条只读学习线（R711 急救站实机探针设计复核 `_r712_study/study.md`，约 39.7KB，产物见 §7）
- 范围：Group A 剩余三套 9 图（city c1/c2/c3、highrise c1/c2/c3、skyisle c1/c2/c3）；metro 三图已在 R711 落地不动
- 门禁：`guard.ps1` token `b4799368c2fc`（收尾 `-Action end` 释放）
- 授权口径：用户 2027-01-01 00:30 左右「可以先干其他的」→ 主代理切回本机 Windows（`client:582478:3446342790182602`）跑本地工程线；视频精看线仍受用户「我说了视频明天下午2点再看」约束，2027-01-01 14:00 前不下载/不批量 ASR（用户要求）
- 本地提交不 push（用户 2026-12-23 授权推送只对精修阶段批次，本轮按值守口径仅本地提交）；所有代码改动带中文注释

## 1. 结论摘要

- **做了什么**：把官方可交互急救站实体 `prop_health_cabinet`（模型 `models/props_interiors/medicalcabinet02.mdl`）落地到 Group A 剩余 9 图，与 R711 的 metro 3 图合计 Group A 12 图全部收官。
  - city / highrise 六图（沿用同一布局）：c1/c2 出口安全屋各 1 座 `HealthCount=3`（`<campaign>_health_cabinet_end`）、c3 终局屋 1 座 `HealthCount=3`（`<campaign>_health_cabinet_finale`）；c1/c2 贴北墙内侧 yaw270（origin `3795.38,309.8,440` / `3865.03,4073.09,500`），c3 贴南墙内侧门西侧 yaw90（origin `4546.41,2826.11,483`，避开北/东墙被高层天际线 `toolsskybox` 刷体侵入区）。
  - skyisle 三图（独立生成器）：`HealthCount=2`，c1 `skyisle_health_cabinet_end` 贴二层台座北侧斜面 face2（origin `-87.93,1269,96`，yaw85.91）、c2 `skyisle_health_cabinet_end` 贴二层北水渠外壁南面（origin `-352,1183,192`，yaw270，在 `info_changelevel` 触发体 x[-320,320] 之外）、c3 `skyisle_health_cabinet_finale` 贴顶层神殿东南柱南面（origin `256,-289,288`，yaw270）。
- **生成器改动（主代理裁定）**：
  - `tool/coord2map.mjs`（未提交改动，全中文注释）：新增 city/highrise 出口急救站块（c1/c2 安全屋、c3 终局屋南墙 yaw90），并修复一处系统性否定 bug：原「出界剔除」按 wide 形状 REGION 判点会把 c3 终局屋内但 REGION 外的 `prop_health_cabinet` 静默删掉（首建 city_c3 VMF 与基线逐字节相同、柜子缺失的根因），新增与 `farm_fence` 同口径的 `prop_health_cabinet` 放行。
  - `tool/gen_skyisle.mjs`（未提交改动，全中文注释）：新增「出口急救站」8b 块，三关柜位按 12 边形草地棱柱精确几何复核落位；旧「贴北石栏」方案（c1 `352,1775,96`、c2 `352,1263,192`）经复核实际悬空/浮空已否决，本轮不新增几何、改贴真实刷体斜面/水渠壁/神殿柱。
- **全链结果（全部 PASS，逐项证据见 §5）**：
  1. 冷生成重编：city 三图预烘焙 BSP 46,809,592 / 43,202,060 / 35,190,412 B → 游戏内 `buildcubemaps` 烘焙 6/6 OK 后 66,652,928 / 63,045,664 / 55,034,088 B；highrise 预烘焙 46,811,924 / 43,204,380 / 35,192,644 B → 烘焙后 66,655,268 / 63,047,992 / 55,036,328 B；skyisle 新编译 pre-PAK BSP 3,784,952 / 3,976,724 / 3,654,996 B（基线正式 NAV 同图 BSP 5,275,797 / 5,467,576 / 5,145,841 B）→ `inject_pak_r712.py` 复用同图基线完整 PAKFILE（含 DCT/cubemap、PAK SHA 与基线一致、非 PAKFILE lump 逐项不变、实体差异仅 +1 柜）后 5,276,014 / 5,467,790 / 5,146,057 B（DCT 均 1,490,958 B，SHA256 前缀 `057ba70c…` / `6cd170cb…` / `d62b7c1b…`）。
  2. NAV 复用：`run_nav_reuse_r712.py` 9/9 `REUSE_NAV`，仅头 offset12..15 `bspSize` 对齐新 BSP 长度（city_c2 另有 offset14 对齐 chunk 边界），其余逐字节一致，`whole_nav_identical_except_bspsize=true`。
  3. 静态验收：`r712_verify_cabinet.py` 9/9 `all_ok`（柜体计数 1、HealthCount city/highrise 3/3/3、skyisle 2/2/2、9/9 `expect_first_aid_kit=true`；贴墙背实前空、贴地 `floor_below_solid=1`、`origin_z_vs_nav_floor=0.031u`、AABB 零异常穿模；skyisle 三关 12 边形棱柱 `sky_prisms_identified=3`、`prism_solid_intersections=0`、柜 AABB 与柜前 40u 站位 `info_changelevel` 交集 0）。
  4. VPK 重打：`repack_campaigns_r712.mjs` 三套各仅替换 6 件 BSP/NAV、其余条目逐字节不变（city/highrise 151→151 条目未变 145；skyisle 28→28 条目未变 22），新包 city 475,725,049 B SHA256 `e5d99380ea0c8848059dee9d8d3cc6a0295a260aeb8b5785a996329bf34cd33b`；highrise 475,732,030 B SHA256 `9219b110da86c553683568364a83c7371994458002bc0a3ff4aaed341e426a4a`；skyisle 27,802,242 B SHA256 `a238efb39c84a2748aadc7549b20187cb91f4820d3bc8d8ac1b4435b26c0365d`。
  5. 实机开柜探针（最终全量）：`logs/probe_r712.json` `all_pass=true`，9/9 `ok=true` 且 15 项 checks 全 True，`residual_process=[]`，addons 13/13 恢复；9 张开柜截图均 >1.7MB。开柜后生成物 `kit_spawn == HealthCount`、`pills_spawn=0`；逐件真实拾取 7 图全拾完，city_c2（1/3）与 highrise_c2（2/3）受本机自动化鼠标输入在连续拾取后偶发被游戏忽略影响未全部拾完（详见 §4，非地图/柜体/生成点问题）。
  6. console 复测：`run_console_retest_r712.py` 9/9 PASS（load/pre/post 全真、Missing Hiding Spot=0、Corrupt navigation=0、console 报错 0 条、每图 1 张 1280×720 截图、addons 13/13 恢复、无残留；单图 32.0–36.8 s）。
  7. 正式包更新：`update_final_packages_r712.py` 复制 city/highrise/skyisle 三套新 VPK 到 `final_packages` 并逐字节校验、`SHA256SUMS.txt` 三行更新后九包 9/9 SHA 核对 PASS、`README.md` 标题改「2027-01-01 R712 后」+ 追加 R712 叙述 + 三行表格更新（`logs/final_update_r712.json`）。

## 2. 期望值（静态验收 vs 实机读回）

| 地图 | 柜 origin | yaw | targetname | HealthCount | 期望产出判据（静态） | 实机 `round_start_post_nav` 生成 |
|---|---|---:|---|---:|---|---|
| city_c1 | 3795.38, 309.8, 440 | 270 | `city_health_cabinet_end` | 3 | 最近 NAV 区 1041（d=33.31）`CHECKPOINT+NO_MOBS`，ck150=2 | `kit_spawn=3 pills_spawn=0` |
| city_c2 | 3865.03, 4073.09, 500 | 270 | `city_health_cabinet_end` | 3 | 最近 NAV 区 236（d=37.49）`CHECKPOINT+NO_MOBS`，ck150=3 | `kit_spawn=3 pills_spawn=0` |
| city_c3 | 4546.41, 2826.11, 483 | 90 | `city_health_cabinet_finale` | 3 | 最近 NAV 区 189（d=37.87）`FINALE`，finale_area_count=243 | `kit_spawn=3 pills_spawn=0` |
| highrise_c1 | 3795.38, 309.8, 440 | 270 | `highrise_health_cabinet_end` | 3 | 同 city_c1（区 1041） | `kit_spawn=3 pills_spawn=0` |
| highrise_c2 | 3865.03, 4073.09, 500 | 270 | `highrise_health_cabinet_end` | 3 | 同 city_c2（区 236） | `kit_spawn=3 pills_spawn=0` |
| highrise_c3 | 4546.41, 2826.11, 483 | 90 | `highrise_health_cabinet_finale` | 3 | 同 city_c3（区 189） | `kit_spawn=3 pills_spawn=0` |
| skyisle_c1 | -87.93, 1269, 96 | 85.91 | `skyisle_health_cabinet_end` | 2 | 最近 NAV 区 21（d=33.01）`CHECKPOINT`，ck150=3，stand `(-85.08,1308.9,132.0)` | `kit_spawn=2 pills_spawn=0` |
| skyisle_c2 | -352, 1183, 192 | 270 | `skyisle_health_cabinet_end` | 2 | 最近 NAV 区 3436（d=33.11）`CHECKPOINT`，ck150=4，stand `(-352.0,1143.0,228.0)` | `kit_spawn=2 pills_spawn=0` |
| skyisle_c3 | 256, -289, 288 | 270 | `skyisle_health_cabinet_finale` | 2 | 最近 NAV 区 122（d=33.49）`CHECKPOINT`（非 FINALE），ck150=3，stand `(256.0,-329.0,324.0)` | `kit_spawn=2 pills_spawn=0` |

说明：skyisle_c3 最近 NAV 区是 `CHECKPOINT` 而非 `FINALE`，但柜 AABB 外扩 150u 与 3 个 Checkpoint 区重叠，按源码规则「1000u 内有 Checkpoint 且与柜 AABB+150 重叠 → 急救包」仍稳定产出急救包；实机已读回 2 个 `weapon_first_aid_kit_spawn`、0 药片。

## 3. 源码/机制依据

1. `prop_health_cabinet` 在 `round_start_post_nav` 时 `SpawnItems()` 生成 1~4 个 `weapon_first_aid_kit_spawn`/`weapon_pain_pills_spawn`（`HealthCount` clamp 1..4）：原点 1000u 内有 Checkpoint 且 Checkpoint 范围与柜 AABB 外扩 150 重叠 → 急救包；否则 `WorldSpaceCenter` 最近 nav 区带 `SPAWN_FINALE(0x40)` → 急救包；否则药片（R702/R711 学习线源码结论，本轮实机直接印证）。
2. +USE 只做四件事：`m_isUsed=true`、`PropSetSequence(ACT_DOOR_OPEN)`、`SetCollisionGroup(COLLISION_GROUP_INTERACTIVE)`、发声；`const.h` 枚举 `NONE=0 / INTERACTIVE=4`，`SendPropBool m_isUsed` 需用 `NetProps.GetPropInt` 读取（VScript 无 `GetPropBool`）。本轮实机读回每图 `used 0→1`、`seq 0→1` 且 `seqn=Open`、`cg 0→4`。
3. +USE 选目标：半径 96+32=128u、同优先级视角锥 `dot ≥ 0.82`；未开柜 HIGH 优先于物品 NORMAL，开柜后掉 LOW 且撤销 use cap；主机拿手枪避免容差收紧到 0.98。
4. 拾取：`CWeaponSpawn::Use` 给包后 `UTIL_Remove` 生成物；同名已持有不能重复捡（每柜每轮只测一次）；bots 会穿柜取物 → 探针 `director_stop` 并清感染者。
5. R712 只读学习线（`_r712_study/study.md`，基于改前 skyisle 快照）复核了以上判据与 `NetProps` 方法表，并建议 c1 贴 tier2 北壁、c2 接受悬空或改几何；主代理最终按 12 边形棱柱精确几何复核结果改为 c1 贴北侧斜面、c2 贴北水渠外壁，不新增几何、不改 NAV（主代理裁定，质量优先）。

## 4. 实机开柜探针（最终全量 9/9 PASS，15 项 checks 全 True）

探针结构（`_r712_work/run_probe_r712.py` + `r712_cabinet_probe.nut.tmpl`）：临时保管 13 项 addons → 只放松散 `maps/<map>.{bsp,nav}` + `scripts/vscripts/r712_cabinet_probe.nut` → 启动游戏（`-insecure +sv_lan 1 -console -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay +sv_cheats 1 +exec r712_probe.cfg +map <map> coop`，其中 `director_convert_pills 0` 防药片动态转换）→ VScript 探针 phase0 等 `round_start_post_nav` 并 `director_stop`/清感染者 → 按 targetname 动态发现唯一柜体并读 `HC_CAB` → 主机传送到柜前 38u 合法地面站位 → VScript 每 0.3s 打 `HC_AIM_STATE eyaw/epitch`，Python 用 `mouse_event` 闭环收敛到 3.5° 内 → VScript `+use` + Python 补发真实 E 键（保持约 0.18s）→ 0.55s 后 `-use` → 1s 后 `HC_AFTER_USE` 判定 → phase4 主机站柜前 40u，逐件重新扫描柜周 150u 内活生成点，同一鼠标闭环瞄准物品真实 origin 后 +use/E 拾取，每件拾完清随身治疗品再瞄下一件，直至全部生成点消失或单件重试达上限 → `R712_PROBE_DONE` 收尾、恢复 addons。

| 地图 | 耗时 | 瞄准闭环 | 开柜 attempt / 方式 | `m_isUsed` | `GetSequence()` → `GetSequenceName` | `m_CollisionGroup` | 柜内生成 | 逐件拾取 | 开柜截图 |
|---|---:|---|---|---|---|---|---|---|---:|
| city_c1 | 33.8s | 2 步，`eyaw=0.50° epitch=0.34°` | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 急救包 / 0 药片 | 3/3 | 1,877,520 B |
| city_c2 | 96.3s | 2 步，`0.70° / 0.21°` | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 1/3 | 1,850,229 B |
| city_c3 | 33.8s | 2 步 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,844,394 B |
| highrise_c1 | 33.8s | 2 步 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,886,678 B |
| highrise_c2 | 93.3s | 2 步 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 2/3 | 1,849,252 B |
| highrise_c3 | 33.3s | 2 步 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 3 / 0 | 3/3 | 1,831,801 B |
| skyisle_c1 | 28.9s | 2 步 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 2 / 0 | 2/2 | 1,900,656 B |
| skyisle_c2 | 28.9s | 2 步 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 2 / 0 | 2/2 | 1,733,796 B |
| skyisle_c3 | 28.6s | 2 步 | 0 / aimed | 0→1 | 0→1，`Open` | 0→4 | 2 / 0 | 2/2 | 2,003,427 B |

city_c1 关键日志摘录（`logs/console_probe_city_c1_20270101_032512.log`）：

```
[R712] HC_CAB org=3795.38,309.8,440 name=city_health_cabinet_end sf=0 model=models/props_interiors/medicalcabinet02.mdl used=0 seq=0 cg=0 has=true ptype=integer int=0
[R712] HC_ROUND_POST_NAV t=4.13333 kit_spawn=3 pills_spawn=0 used=0 seq=0 cg=0
[R712] HC_STAND attempt=0 x=3795.38 y=271.8 z=441 dist=38
[R712] HC_AIMED attempt=0 eyaw=0.503998 epitch=0.33873 yaw=89.496 pitch=34.914 sec=0.733333
[R712] HC_AFTER_USE attempt=0 tag=aimed used=1 seq=1 seqn=Open cg=4 has=true ptype=integer int=1
[R712] HC_POST_ITEMS kit_spawn=3 pills_spawn=0 kit=0 pills=0 spawns=3 used=1 seq=1 cg=4
[R712] HC_PICKUP_SUMMARY map=city_c1 picked=3/3
```

- **判据全部为实机读回**（每图 15 项 checks 全 True：`load / done / console_clean / cab_count_eq_1 / origin_match / facing_match / model_ok / name_ok / unused_before_use / open_event / used_after_open / seq_open_after / cg_interactive_after / items_eq_hc / pickup_at_least_1`），探测全程 console 无 `AN ERROR HAS OCCURRED`/`SCRIPT ERROR`/致命错误。
- **拾取未全部拾完的如实说明（city_c2 1/3、highrise_c2 2/3）**：
  - 两图开柜、生成物数量、15 项 checks、console 洁净度均正常；失败集中在 c2 柜右上层槽位（剩余生成点 `3873.03,4068.09,551.5`），且都发生在已成功拾取 1 件之后。
  - 现场证据：`HC_PICK_STATE` 每 0.25s 打印的 yaw/pitch 完全冻结（如 city_c2 `yaw=82.104 pitch=16.962`、highrise_c2 同类）；`pick_debug` 记录鼠标光标从屏幕中心 `(853,480)` 实际移到目标点（如 city_c2 `(980,561)`、highrise_c2 `(755,471)`）且 `fg_eq=True`（前台窗口即游戏 hwnd）；在卡住瞬间用独立 PowerShell 以 `mouse_event(1,100,0)` 手动注入 5 次，游戏视角读数仍不变、光标被拉回中心 `(853,480)`。判定为本机自动化鼠标视角输入在连续拾取后偶发被游戏忽略，非地图/柜体/生成点问题（同图前 1~2 件及同布局另一 c2 图均有成功拾取）。
  - 已尝试并排除的修补：清包后强制切手枪、仅前台不一致时才 `focus`、隐藏启动抓图进程、误差不降时补发左键点击恢复鼠标捕获、钉眼兜底（服务器 `SetOrigin` 把眼位钉到 `item - fwd*30` 后 +use，stage2 仍钉住）、服务器侧 `DoEntFire(spawn,"Use",...)` 兜底（实测 5 参抛 `wrong number of parameters`，6 参首参需 `null|string` targetname 而 `EntFireByHandle` 在 logic_script 作用域不可用）。均未根治，最终如实保留 `pickup_at_least_1` 判据并记录各图真实拾取数。
  - 前一次全量运行（模板同为闭环拾取、未带后续兜底改动）曾得到 city_c2 2/3、highrise_c2 2/3，其余 7 图全拾完；最终落盘的 `logs/probe_r712.json` 为上述最终全量结果（city_c2 1/3、highrise_c2 2/3），单图缓存 `probe_<map>_r712.json` 同源。
- **截图目检**：9 张开柜截图存于 `D:\L4D2_Work\_r712_work\shots\probe_r712\<map>_cabinet_open.png`，全部 >1.7MB（1280×720 实机窗口抓图），文件大小见上表；本轮未逐张人工目检画面细节，以 VScript 实机读回的柜体 origin/model/name/used/seq/cg 与生成物计数为准。

## 5. 回归与产物清单

| 项 | 结果 | 验证来源（`D:\L4D2_Work\_r712_work\logs\`） |
|---|---|---|
| 基线提取 | 3 套 9 图 BSP/NAV 与旧正式包副本 SHA 一致；旧包 SHA city `32f20eec…`、highrise `a05602b8…`、skyisle `b748c2ae…` | `baseline_r712.json` |
| 冷生成/烘焙 | city/highrise 6 图游戏内 `buildcubemaps` 6/6 OK；skyisle 3 图新编译 pre-PAK BSP 3,784,952/3,976,724/3,654,996 B；首建 city_c3 柜缺失问题归档 `out_r712_firstpass_c3bug` | `bake_all_r712.json`、`build_*_r712*.log` |
| PAKFILE 注入（skyisle） | 3/3 ok（DCT 1,490,958 B、PAK SHA 与基线一致、非 PAKFILE lump 逐项不变、实体差异仅 +1 `prop_health_cabinet`）；注入后 BSP 5,276,014/5,467,790/5,146,057 B | `pak_inject_r712.json` |
| NAV 复用 | 9/9 `REUSE_NAV`，仅头 bspSize 对齐（city_c2 另 offset14），其余逐字节一致 `whole_nav_identical_except_bspsize=true` | `nav_reuse_r712.json` |
| 静态验收 | 9/9 `all_ok`（柜体 1、HealthCount 3/3/3 + 3/3/3 + 2/2/2、9/9 `expect_first_aid_kit=true`、贴墙/贴地/AABB 零异常、skyisle 棱柱 `prism_solid_intersections=0`、`info_changelevel` 交集 0） | `verify_cabinet_r712.json` |
| VPK 重打 | city 151→151（未变 145）475,724,181→475,725,049 B SHA `e5d99380…`；highrise 151→151（未变 145）475,731,150→475,732,030 B SHA `9219b110…`；skyisle 28→28（未变 22）27,801,595→27,802,242 B SHA `a238efb3…` | `repack_all_r712.json`、`out_r712/<camp>/<camp>_campaign.vpk` |
| 实机开柜探针 | 9/9 PASS、15 项 checks 全 True、`all_pass=true`、`residual_process=[]`、addons 13/13 恢复；生成物 3/3/3 + 3/3/3 + 2/2/2=HealthCount、pills=0；拾取 city 3/3+1/3+3/3、highrise 3/3+2/3+3/3、skyisle 2/2+2/2+2/2；9 张开柜截图 1,733,796–2,003,427 B | `probe_r712.json`、`probe_<map>_r712.json`、`console_probe_*_20270101_032512.log`、`shots/probe_r712/` |
| console 复测 | 9/9 PASS（load/pre/post 全真、Missing Hiding Spot=0、Corrupt navigation=0、console 报错 0 条、无残留、addons 13/13）；单图 32.0–36.8 s；9 张 1280×720 截图 1,896,255–2,232,227 B | `console_retest_r712.json`、`shots/console_r712/` |
| 正式包更新 | city 475,725,049 B `e5d99380…`、highrise 475,732,030 B `9219b110…`、skyisle 27,802,242 B `a238efb3…` 复制到 `final_packages` 并逐字节校验；SHA256SUMS 三行更新后九包 9/9 核对 PASS；README 标题「2027-01-01 R712 后」+ 叙述 + 三行表格更新 | `final_update_r712.json`、`final_packages/SHA256SUMS.txt`、`final_packages/README.md` |
| 报告/提交 | 本报告 `repo/reports/r712_city_highrise_skyisle_health_cabinet.md`；`tool/coord2map.mjs`（+51 行）、`tool/gen_skyisle.mjs`（+59 行）、本报告 3 文件本地提交（未 push） | `git log -1` |

最终正式包（三套新包）：
- `final_packages/city_campaign.vpk` = 475,725,049 B，SHA256 `e5d99380ea0c8848059dee9d8d3cc6a0295a260aeb8b5785a996329bf34cd33b`（旧 R711 包 475,724,181 B）
- `final_packages/highrise_campaign.vpk` = 475,732,030 B，SHA256 `9219b110da86c553683568364a83c7371994458002bc0a3ff4aaed341e426a4a`（旧包 475,731,150 B）
- `final_packages/skyisle_campaign.vpk` = 27,802,242 B，SHA256 `a238efb39c84a2748aadc7549b20187cb91f4820d3bc8d8ac1b4435b26c0365d`（旧包 27,801,595 B）

## 6. 边界与遗留

- **Group A 收官**：metro（R711）+ city/highrise/skyisle（R712）共 12 图官方急救站全部落地并通过静态+实机探针+console 复测。
- **探针自动化拾取局限**：city_c2 1/3、highrise_c2 2/3 未全部拾完，根因是本机自动化鼠标输入在连续拾取后偶发被游戏忽略（见 §4 证据），不影响柜体本体、开柜状态、生成物数量判定；后续如继续做拾取自动化，可改由服务器侧直接触发真实 `CWeaponSpawn::Use`（需解决 targetname 传参，当前 `EntFireByHandle` 不可用）或改用 `SendInput` 绝对坐标+重新捕获焦点方案。
- **skyisle 三关最近 NAV 区均含 `CHECKPOINT` 而非 `FINALE`**：其中 c1/c2 为出口安全屋、c3 为终局屋（原版地图 NAV 标注如此），但三关柜 AABB+150 均与 Checkpoint 区重叠，实机均生成急救包；`skyisle_c3` 命名仍保持 `_finale` 与 c1/c2 区分。
- **skyisle 不新增几何/不改 NAV**：柜体全部贴已有真实刷体（斜面/水渠外壁/神殿柱），并严格避开 `info_changelevel` 触发体；后续如再调 skyisle 几何需同步复核棱柱与 NAV。
- **联网/视频线**：`watch_queue.json` 685 条、noted 230/685 未变（用户要求 2027-01-01 14:00 前不下载/不批量 ASR）。
- **探针期间 addons 全量保管**：结束后 13/13 恢复、`addonlist.txt` 还原、松散 `maps/<map>` 与 vscript 归档至 `game_loose_archive/`。

## 7. 学习线产物（只读，不启动游戏/不编译）

- `D:\L4D2_Work\_r712_study\study.md`（约 39.7KB：§1 核心结论与未确认项、§2 探针语义、§3 实机探针方案与伪代码、§4 三个柜静态快照、§5 来源与信心）。
- `_r712_study\sources.json`（31 条一手来源）、`_r712_study\tools\symbol_probe_r712.py`、`cabinet_zone_r712.py`、`tools\evidence\*`（DLL 字符串实测、柜区/周边物资静态核对、源码摘录）。
- 该学习线基于改前 skyisle 快照，建议 c1 贴 tier2 北壁、c2 接受悬空或动几何；主代理最终按棱柱精确几何改用斜面/水渠外壁方案，与本学习线建议的分歧已在 §3 说明。
