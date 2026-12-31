# R701：电梯到层铃与门禁卡提示音 ambient_generic 同源缺陷修复报告

- 轮次：R701（长期自动巡航轮次；本轮 QUEUE 无 READY/TODO 项，主代理依「长期目标队列制 + 质量优先」自定：补齐 R700 学习线发现的「守点机关以外」提示音同源缺陷）
- 日期：2026-12-31（UTC+8）
- 性质：主代理直接执行；并行一条只读学习线（o_000fwkaT1RN「R701 ambient_generic 提示音规范」，产物归档见 §6）
- 范围：`city` / `highrise` / `metro` 三套战役 9 图，共 15 个 `ambient_generic` 实体（city/highrise 6 图塔楼电梯到层铃 6 个；metro 3 图枢纽电梯到层铃 3 个 + 门禁卡提示音 6 个）
- 门禁：`guard.ps1` token `a0313366bc78`（收尾 `-Action end` 释放）

## 1. 结论摘要

- **缺陷**：这 15 个实体全是同一套旧写法——`message="plats/elevbell1.wav"`（该 wav 在本机 `left4dead2` / `left4dead2_dlc1` / `dlc2` / `dlc3` / `update` 共 5 套 `pak01_dir.vpk` 与 `left4dead2\sound` 松文件里都不存在）、`spawnflags="1"`（缺 `16 START_SILENT｜32 NOT_LOOPING`）、只有无效的 `volume` 键而无 `health`；结果到层/拾卡的 `PlaySound` 输入被 `if(!m_fActive)` 守卫吞掉，且 `health` 缺失→音量 0、音源缺失，**必然无声**。
- **修复**：按本机 L4D2 源码语义统一改为 `spawnflags="48"`、`pitch="100"`、显式 `health` 与 `radius`、删 `volume`；换官方真实存在的单次音效：
  - `city_tower_elevator_bell`（city/highrise 6 图）与 `metro_hub_elevator_bell`（metro 3 图）→ `buttons/bell1.wav`（`health="4"`、`radius="600"`；与 `ambient/tones/elev1.wav` 同 MD5 同源，0.69 s 单次铃响）；
  - `metro_keysnd_alley` / `metro_keysnd_control`（metro 6 个）→ `buttons/latchunlocked2.wav`（`health="6"`、`radius="420"`；0.47 s 门锁解锁扣响）。
- **源码改动**：仅 2 个生成器文件，`tool/lib/city_tower.mjs`（+8/−3）、`tool/lib/metro.mjs`（+10/−3），全中文注释；VScript 与条目集合未变。
- **全链结果**：9 图冷生成+编译 `ALL_OK` → city/highrise 6 图 `buildcubemaps` 烘焙 **6/6 ok**；metro 3 图基线 PAKFILE 注入 **3/3 PASS**；NAV **9/9 REUSE_NAV**（仅改头 `bspSize`）；静态审计 **9/9 all_ok**；重打包 **3/3 ok**（条目数不变、仅替换 6 件 BSP/NAV、其余条目逐字节一致）；最终候选 VPK 实机 console 复测 **9/9 PASS**（Missing Hiding Spot=0、Corrupt navigation=0、`console_bad_final` 合计 0 条、9 张 1280×720 截图）；正式包 3 套 + `SHA256SUMS.txt` + `README.md` 更新，九包 9/9 SHA 核对通过。
- **直接答用户「医疗箱（first aid station）为什么没有用」**（本轮对话中用户配 L4D Wiki《Healing items》急救站图追问）：游戏里能开门的红色壁挂急救站是独立实体类 `prop_health_cabinet`（模型 `models/props_buildables/small_cabinet_firstaid.mdl`，源码 `prophealthcabinet.cpp`），而我们九套 27 图正式包全量扫描 **`prop_health_cabinet` 数量为 0**，生成器只放散装 `weapon_first_aid_kit_spawn`（27 图共 106 个，其中 R700 已统计的 21 图 83 个）——**不是它坏了，是地图里根本没生成过这种「能用」的急救站**；此事另立 R702 进队列研究（见 §7）。

## 2. 缺陷实体（修复前，来自只读普查 `_r701_work/logs/ambient_scan_r701.json`）

普查口径：九套正式包 36 个 BSP 条目（27 张实际地图 + 9 个官方 `credits.bsp`），`total_ambient_generic=81`，其中 `broken_playsound_ambient=15`、`loop_ambient=18`（18 个常开循环 = metro 三图 `metro_tunnel_amb_1..3` 共 9 个底噪 + 9 个官方 credits `music`，均非缺陷、未改）。

| 战役 | 地图 | 实体 targetname | 旧 message | 旧 volume | 旧 radius | 旧 spawnflags | health |
|---|---|---|---|---:|---:|---:|---|
| city | city_c1 | `city_tower_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| city | city_c1 | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | — | 1000 | 48 | 5 |
| city | city_c1 | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | — | 800 | 48 | 4 |
| city | city_c2 | `city_tower_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| city | city_c2 | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | — | 1000 | 48 | 5 |
| city | city_c2 | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | — | 800 | 48 | 4 |
| city | city_c3 | `city_tower_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| city | city_c3 | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | — | 1000 | 48 | 5 |
| city | city_c3 | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | — | 800 | 48 | 4 |
| highrise | highrise_c1 | `city_tower_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| highrise | highrise_c1 | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | — | 1000 | 48 | 5 |
| highrise | highrise_c1 | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | — | 800 | 48 | 4 |
| highrise | highrise_c2 | `city_tower_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| highrise | highrise_c2 | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | — | 1000 | 48 | 5 |
| highrise | highrise_c2 | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | — | 800 | 48 | 4 |
| highrise | highrise_c3 | `city_tower_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| highrise | highrise_c3 | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | — | 1000 | 48 | 5 |
| highrise | highrise_c3 | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | — | 800 | 48 | 4 |
| metro | metro_c1 | `metro_hub_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| metro | metro_c1 | `metro_keysnd_alley` | `plats/elevbell1.wav` | 8 | 420 | 1 | （缺失） |
| metro | metro_c1 | `metro_keysnd_control` | `plats/elevbell1.wav` | 8 | 420 | 1 | （缺失） |
| metro | metro_c1 | `metro_mech_alarm` | `ambient/energy/zap1.wav` | — | 900 | 48 | 3 |
| metro | metro_c1 | `metro_mech_bell` | `level/generator_stop.wav` | — | 700 | 48 | 4 |
| metro | metro_c2 | `metro_hub_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| metro | metro_c2 | `metro_keysnd_alley` | `plats/elevbell1.wav` | 8 | 420 | 1 | （缺失） |
| metro | metro_c2 | `metro_keysnd_control` | `plats/elevbell1.wav` | 8 | 420 | 1 | （缺失） |
| metro | metro_c2 | `metro_mech_alarm` | `ambient/energy/zap1.wav` | — | 900 | 48 | 3 |
| metro | metro_c2 | `metro_mech_bell` | `level/generator_stop.wav` | — | 700 | 48 | 4 |
| metro | metro_c3 | `metro_hub_elevator_bell` | `plats/elevbell1.wav` | 6 | — | 1 | （缺失） |
| metro | metro_c3 | `metro_keysnd_alley` | `plats/elevbell1.wav` | 8 | 420 | 1 | （缺失） |
| metro | metro_c3 | `metro_keysnd_control` | `plats/elevbell1.wav` | 8 | 420 | 1 | （缺失） |
| metro | metro_c3 | `metro_mech_alarm` | `ambient/energy/zap1.wav` | — | 900 | 48 | 3 |
| metro | metro_c3 | `metro_mech_bell` | `level/generator_stop.wav` | — | 700 | 48 | 4 |

## 3. 为什么旧写法必然无声（源码级，`D:\L4D2_Work\l4d2_src\l4d2_src-main`）

1. **`spawnflags=1`（只有 EVERYWHERE，缺 16｜32）**：`ambientgeneric.cpp` `Spawn()` L154–161 `m_fLooping = !(spawnflags & SF_AMBIENT_SOUND_NOT_LOOPING)` → 视作循环；`Precache()` L315–320 在 `!(spawnflags & START_SILENT) && m_fLooping` 时置 `m_fActive = true`；`InputPlaySound()` L719–728 仅在 `if (!m_fActive)` 分支里 `ToggleSound()` → 到层/拾卡输出 `PlaySound` 被整条吞掉。
2. **`volume` 不是 ambient_generic 的键**：`KeyValue()` L873–1023 只认 preset/pitch/fade 等与 datamap 字段；`health` 才是 `CBaseEntity` keyfield 并经 `InitModulationParms()` L641–643 `volrun = m_iHealth * 10` 映射为 0–100 音量。旧实体无 `health`、只有 `volume="6"/"8"`（死键，静默忽略）→ 即使不被 `m_fActive` 拦也 `vol = 0` 不出声（`Activate()` L376 跳过发送）。
3. **`plats/elevbell1.wav` 不存在**：本机 5 套 `pak01_dir.vpk` 与 `left4dead2\sound\**` 松文件均 0 命中（普查与学习线 `vpk_probe.py` 双向确认）；学习线源码复核：名字带 `.wav` 走直取预缓存分支不会在加载期报错，直到首次播放时才由 `S_StartSound` 打一次 `Failed to load sound … file probably missing` 警告然后无声。
4. **结论**：`spawnflags` 吞触发 + `health` 缺失 + 音源缺失三重叠加 → 这 15 个提示音在游戏里从未响过。

## 4. 修复方案（主代理裁定；与学习线推荐对照一致）

| 用途 | 实体（数量） | 原值 | 新值 |
|---|---|---|---|
| 电梯到层铃 | `city_tower_elevator_bell`（city/highrise 6 图 6 个）、`metro_hub_elevator_bell`（metro 3 图 3 个） | `message="plats/elevbell1.wav"`、`volume="6"`、`spawnflags="1"`、无 health/radius/pitch | `message="buttons/bell1.wav"`、`health="4"`、`radius="600"`、`pitch="100"`、`spawnflags="48"`、无 volume |
| 门禁卡拾取/解锁提示 | `metro_keysnd_alley`、`metro_keysnd_control`（metro 3 图各 1，共 6 个） | `message="plats/elevbell1.wav"`、`volume="8"`、`radius="420"`、`spawnflags="1"`、无 health/pitch | `message="buttons/latchunlocked2.wav"`、`health="6"`、`radius="420"`、`pitch="100"`、`spawnflags="48"`、无 volume |

- **学习线对照**：只读学习线 §5.1/5.2 主选与上表**逐项一致**（其电梯铃并列 `ambient/tones/elev1.wav` 与 `buttons/bell1.wav`，实测同 MD5 同音源，主代理取 `buttons/bell1.wav`）；health/radius 的 RMS 依据：`bell1` RMS≈0.251×health4/10=0.100、`latchunlocked2` RMS≈0.119×health6/10=0.071，与同图守点 alarm/bell 的有效响度 0.07–0.15 同量级。
- **主代理裁定未采纳的备选**：学习线 §5.4 的 `spawnflags=49`（EVERYWHERE 全局不衰减）方案——保持空间化点声源（48 + radius 600/420），与全图其他提示音一致；学习线 §5.3「按旧 volume 意图换算 health=6/8」也不采纳，按与同图音量对齐的 4/6。
- **wav 实测（本机 `left4dead2\sound`，静态审计复算）**：

| wav | 字节 | SHA256 |
|---|---:|---|
| `buttons/bell1.wav` | 15,406 | `64dceec45b7d687df5071750f7c029fa65ee9fe72d005c2dce97dd49980c16c3` |
| `buttons/latchunlocked2.wav` | 5,306 | `65ce91ec2010b9d5bbec251b843985244726b2c1893d8040b7cbf7dc07de1694` |

## 5. 全链验证

### 5.1 新键值实测（最终候选 BSP ENTITIES）

| 战役 | 地图 | 实体 targetname | message | health | radius | pitch | spawnflags | volume 键 | origin |
|---|---|---|---|---:|---:|---:|---:|---|---|
| city | city_c1 | `city_tower_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `-1200 1200 524` |
| city | city_c2 | `city_tower_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `-1200 1200 584` |
| city | city_c3 | `city_tower_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `-1200 800 567` |
| highrise | highrise_c1 | `city_tower_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `-1200 1200 524` |
| highrise | highrise_c2 | `city_tower_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `-1200 1200 584` |
| highrise | highrise_c3 | `city_tower_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `-1200 800 567` |
| metro | metro_c1 | `metro_hub_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `1563.03 1414.56 -660` |
| metro | metro_c1 | `metro_keysnd_alley` | `buttons/latchunlocked2.wav` | 6 | 420 | 100 | 48 | 无 | `383.03 2057.56 -662.5` |
| metro | metro_c1 | `metro_keysnd_control` | `buttons/latchunlocked2.wav` | 6 | 420 | 100 | 48 | 无 | `383.03 1451.56 -662.5` |
| metro | metro_c2 | `metro_hub_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `949.96 1549.43 -660` |
| metro | metro_c2 | `metro_keysnd_alley` | `buttons/latchunlocked2.wav` | 6 | 420 | 100 | 48 | 无 | `-256.04 2206.43 -662.5` |
| metro | metro_c2 | `metro_keysnd_control` | `buttons/latchunlocked2.wav` | 6 | 420 | 100 | 48 | 无 | `-256.04 1600.43 -662.5` |
| metro | metro_c3 | `metro_hub_elevator_bell` | `buttons/bell1.wav` | 4 | 600 | 100 | 48 | 无 | `2648.18 -163.66 -660` |
| metro | metro_c3 | `metro_keysnd_alley` | `buttons/latchunlocked2.wav` | 6 | 420 | 100 | 48 | 无 | `1417.18 506.34 -662.5` |
| metro | metro_c3 | `metro_keysnd_control` | `buttons/latchunlocked2.wav` | 6 | 420 | 100 | 48 | 无 | `1417.18 -99.66 -662.5` |

### 5.2 逐图链路总表

| 地图 | 新编译 BSP 字节 | 最终 BSP 字节 | 处理路径 | 实体块差异（基→新） | NAV bspSize 旧→新 | 静态 | 打包 | console |
|---|---:|---:|---|---|---|---|---|---|
| city_c1 | 46,809,376 | 66,652,640 | buildcubemaps 烘焙 | city_tower_elevator_bell（1→1） | 66,652,632→66,652,640 | all_ok | ok | PASS |
| city_c2 | 43,201,844 | 63,045,376 | buildcubemaps 烘焙 | city_tower_elevator_bell（1→1） | 63,045,368→63,045,376 | all_ok | ok | PASS |
| city_c3 | 35,190,192 | 55,033,796 | buildcubemaps 烘焙 | city_tower_elevator_bell（1→1） | 55,033,788→55,033,796 | all_ok | ok | PASS |
| highrise_c1 | 46,811,704 | 66,654,976 | buildcubemaps 烘焙 | city_tower_elevator_bell（1→1） | 66,654,968→66,654,976 | all_ok | ok | PASS |
| highrise_c2 | 43,204,160 | 63,047,700 | buildcubemaps 烘焙 | city_tower_elevator_bell（1→1） | 63,047,692→63,047,700 | all_ok | ok | PASS |
| highrise_c3 | 35,192,420 | 55,036,032 | buildcubemaps 烘焙 | city_tower_elevator_bell（1→1） | 55,036,024→55,036,032 | all_ok | ok | PASS |
| metro_c1 | 15,125,088 | 16,618,550 | 基线 PAKFILE 注入 | metro_hub_elevator_bell/metro_keysnd_alley/metro_keysnd_control（3→3） | 16,618,478→16,618,550 | all_ok | ok | PASS |
| metro_c2 | 15,668,736 | 17,162,206 | 基线 PAKFILE 注入 | metro_hub_elevator_bell/metro_keysnd_alley/metro_keysnd_control（3→3） | 17,162,134→17,162,206 | all_ok | ok | PASS |
| metro_c3 | 16,620,496 | 18,114,022 | 基线 PAKFILE 注入 | metro_hub_elevator_bell/metro_keysnd_alley/metro_keysnd_control（3→3） | 18,113,950→18,114,022 | all_ok | ok | PASS |

### 5.3 烘焙（city/highrise 6 图，`bake_r701.py`，`all_ok=True`，addons 保管/恢复 13/13，残留进程 []，单图 51.4–55.0 s）

- `city_c1`：预烘焙 46,809,376 B → 烘焙后 66,652,640 B（+19,843,264 B），load=True、F7=True、sample16=True、bsp_grew=True、耗时 55.0 s、ok=True
- `city_c2`：预烘焙 43,201,844 B → 烘焙后 63,045,376 B（+19,843,532 B），load=True、F7=True、sample16=True、bsp_grew=True、耗时 51.9 s、ok=True
- `city_c3`：预烘焙 35,190,192 B → 烘焙后 55,033,796 B（+19,843,604 B），load=True、F7=True、sample16=True、bsp_grew=True、耗时 51.4 s、ok=True
- `highrise_c1`：预烘焙 46,811,704 B → 烘焙后 66,654,976 B（+19,843,272 B），load=True、F7=True、sample16=True、bsp_grew=True、耗时 52.9 s、ok=True
- `highrise_c2`：预烘焙 43,204,160 B → 烘焙后 63,047,700 B（+19,843,540 B），load=True、F7=True、sample16=True、bsp_grew=True、耗时 51.9 s、ok=True
- `highrise_c3`：预烘焙 35,192,420 B → 烘焙后 55,036,032 B（+19,843,612 B），load=True、F7=True、sample16=True、bsp_grew=True、耗时 51.4 s、ok=True

### 5.4 metro 3 图 PAKFILE 注入（`inject_pak_r701.py`，`all_ok=True`）

| 地图 | VBSP 产物字节 | 注入后最终字节 | PAK 资产数 | DCT 字节 / 引用 maps/… 次数 | 非 PAKFILE lump 不变 | 差异 cubemap 资产 | 实体块 基/新 | 实体差异 基/新 |
|---|---:|---:|---:|---|---|---|---|---|
| metro_c1 | 15,125,088 | 16,618,550 | 8 | 1,493,353 / 2 | 是 | 2 | 493 / 493 | 3 / 3 |
| metro_c2 | 15,668,736 | 17,162,206 | 8 | 1,493,353 / 2 | 是 | 2 | 492 / 492 | 3 / 3 |
| metro_c3 | 16,620,496 | 18,114,022 | 8 | 1,493,422 / 2 | 是 | 2 | 524 / 524 | 3 / 3 |

### 5.5 NAV 复用（`run_nav_reuse_r701.py`，`all_ok=True`，9/9 `REUSE_NAV`，仅 offset 12..15 `bspSize` 改写）

（见 §5.2 表中 NAV bspSize 旧→新列；每图 `whole_nav_identical_except_bspsize=true`。）

### 5.6 静态审计（`audit_r701_static.py`，`all_ok=True`，9/9）

- 每图 ENTITIES 与基线逐实体块多集合对比：仅目标实体块被替换（city/highrise 每图 1 个 `city_tower_elevator_bell`；metro 每图 3 个 `metro_hub_elevator_bell` / `metro_keysnd_alley` / `metro_keysnd_control`），其余实体块完全一致。
- 全图不再出现 `plats/elevbell1.wav`；目标实体均 `classname=ambient_generic`、无 `volume` 键、`spawnflags=48`、`pitch=100`。
- 其余 `ambient_generic` 登记（未改动）：city/highrise 每图 `city_mech_alarm`/`city_mech_bell`（R700 已修）；metro 每图另有 `metro_mech_alarm`/`metro_mech_bell`（R700 已修）与 `metro_tunnel_amb_1..3`（`spawnflags=0` 常开底噪，有意保留）。
- 每图 BSP pak 含 `stringtable_dictionary.dct` 且 zip 完整；NAV `bspSize == len(BSP)`；候选 VPK 内该图 BSP/NAV 与产物逐字节一致、条目总数与基线相同。

### 5.7 重打包（`repack_campaigns_r701.mjs`，`all_ok=True`）

| 战役 | 旧正式包字节 / 条目 | 新候选包字节 / 条目 / SHA256 | 替换条目 | 其余未变条目 | 未变条目逐字节一致 |
|---|---:|---|---|---:|---|
| city | 475,724,157 / 151 | 475,724,181 / 151 / `32f20eeceed7d2ed6f9087e52303167be33eca76a19a407f1be53f9257e88a9b` | 6（3 BSP + 3 NAV） | 145 | 是 |
| highrise | 475,731,126 / 151 | 475,731,150 / 151 / `a05602b89d17a710295349875fce961e9138c6a707d5a0a9304505c0e555cce1` | 6（3 BSP + 3 NAV） | 145 | 是 |
| metro | 116,191,439 / 92 | 116,191,655 / 92 / `21626710fc5c6cebcca24170cf2bd610db9582c332286b2b0302f1fc701f1684` | 6（3 BSP + 3 NAV） | 86 | 是 |

### 5.8 最终候选 VPK 实机 console 复测（`run_console_retest_r701.py`，`all_pass=True`，9 图，addons 保管/恢复 13/13，残留进程 []，单图 33.0–40.1 s）

| 地图 | load | precheck | postcheck | Missing Hiding Spot | Corrupt navigation | console_bad_final | 截图 | 截图字节 | 耗时 s |
|---|---|---|---|---:|---:|---|---|---:|---:|
| city_c1 | True | True | True | 0 | 0 | 0 | ok | 1,923,602 | 40.1 |
| city_c2 | True | True | True | 0 | 0 | 0 | ok | 2,061,819 | 36.1 |
| city_c3 | True | True | True | 0 | 0 | 0 | ok | 1,956,053 | 36.3 |
| highrise_c1 | True | True | True | 0 | 0 | 0 | ok | 1,922,721 | 36.1 |
| highrise_c2 | True | True | True | 0 | 0 | 0 | ok | 2,062,434 | 36.2 |
| highrise_c3 | True | True | True | 0 | 0 | 0 | ok | 1,956,293 | 36.4 |
| metro_c1 | True | True | True | 0 | 0 | 0 | ok | 1,693,043 | 33.1 |
| metro_c2 | True | True | True | 0 | 0 | 0 | ok | 1,694,014 | 33.3 |
| metro_c3 | True | True | True | 0 | 0 | 0 | ok | 1,750,540 | 33.0 |

### 5.9 正式包更新（`update_final_packages_r701.py`）与九包核对

- 三套候选包复制到 `D:\L4D2_Work\final_packages`，逐字节校验；`SHA256SUMS.txt` 更新 3 行；`README.md` 标题改「（2026-12-31 R701 后）」、追加 R701 叙述、三行表格改 R701（bridge R699、maze R695 行保持）。
- 九包 `all_ok` 核对：

| 文件 | 字节（由 SHA256SUMS 对应文件实测） | SHA256（实际，前 16 位） | 与清单一致 |
|---|---:|---|---|
| `bridge_campaign.vpk` | 52,152,043 | `e63851d91c5b754e…` | 是 |
| `city_campaign.vpk` | 475,724,181 | `32f20eeceed7d2ed…` | 是 |
| `cruise_campaign.vpk` | 41,849,067 | `3fc9d7291f4963f3…` | 是 |
| `highrise_campaign.vpk` | 475,731,150 | `a05602b89d17a710…` | 是 |
| `island_campaign.vpk` | 232,530,313 | `ad0e37a9d2a32c19…` | 是 |
| `maze_campaign.vpk` | 106,221,203 | `e58643e6871d37b3…` | 是 |
| `metro_campaign.vpk` | 116,191,655 | `21626710fc5c6ceb…` | 是 |
| `skyisle_campaign.vpk` | 27,801,595 | `b748c2ae720842df…` | 是 |
| `wheat_campaign.vpk` | 203,382,304 | `86abe253913df85f…` | 是 |

## 6. 只读学习线摘要（o_000fwkaT1RN，R701 ambient_generic 提示音规范）

- 产物：`_r701_study/study.md`（45,781 B）、`_r701_study/sources.json`（20,075 B），已归档为 `reports/r701_study_elevator_hint_audio_fix.md` 与 `reports/r701_study_sources.json`；学习线未启动游戏、未编译、未改 repo 与 autopilot。
- 核心结论（均带源码行号/实测）：`spawnflags` 16=START_SILENT、32=NOT_LOOPING 是 FGD 默认 48；`health` 才是音量（`volrun = m_iHealth*10`），`volume` 死键；旧 15 实体失效链（`m_fActive` 吞 PlaySound + health 缺失 + wav 缺失）；缺失 wav 只在首次播放时打一次 Warning；raw `.wav` 才让 health/radius/pitch 生效（soundscript 名会被 soundscript 自带音量覆盖）；须避开带 `smpl` 循环块的 wav（如 `plats/churchbell_end.wav`）。
- 推荐表与本轮实现一致（§4）；学习线置信：源码级 9/10、实测数据 10/10、推荐参数「合理」8/10、「听感最优」6/10（未试听，按用户规则 <7 已标注）。

## 7. 边界、未确认项与下一步

- **未确认（如实标注）**：未人工听音、未实机触发机关链验证出声（console 复测为加载级；VScript/IO 触发链未改）；「`m_iHealth` 缺省时内存值恒 0」依赖分配初值未实测（不影响结论）；`smpl` 循环标记与实机听感未验证；`buttons/bell1.wav` 与 `ambient/tones/elev1.wav` 同 MD5 只由学习线实测，未在游戏内 A/B。
- **未改**：五族守点机关（R700 成果）、metro 隧道底噪 `metro_tunnel_amb_1..3`（spawnflags=0 有意常开）、信标配色、生成器中未进入 27 图的 `storm_thunder` 天气 ambient_generic（潜在遗留，仅记录不重建）。
- **答用户「医疗箱」问题与 R702 立项**：L4D2 的 first aid station = 实体类 `prop_health_cabinet`（源码 `game\shared\terror\prophealthcabinet.cpp`：`Use()` 播 `Doors.Medkit_Cabinet` 开门动画；`round_start_post_nav` 时按 keyfield `HealthCount`（clamp 1..4）在模型 `item1..item4` 挂点自动生成 `weapon_first_aid_kit_spawn`（在 checkpoint/finale nav 区域）或 `weapon_pain_pills_spawn`（否则药片），并带 `SF_ITEM_MUST_EXIST`、count 1、motion disabled）。全量扫描九套 27 图正式包：`prop_health_cabinet` **0 个**，只有散装 `weapon_first_aid_kit_spawn` 106 个（21 图 83 个 + bridge 12 + maze 11）——生成器从未用过急救站，所以地图里不存在「按 E 能开的医疗箱」；若下一轮接入，需在生成器放置 `prop_health_cabinet`（模型 `models/props_buildables/small_cabinet_firstaid.mdl`）并确认所在 nav 区域带 SPAWN_CHECKPOINT/SPAWN_FINALE 属性（否则源码逻辑只会出药片），已作为 R702 写入 QUEUE 待下一轮学习+实施。

## 8. 产物与复现命令

- 源码：`tool/lib/city_tower.mjs`、`tool/lib/metro.mjs`
- 日志：`_r701_work/logs/`（`ambient_scan_r701.json`、`wav_metrics_r701.json`、`baseline_r701.json`、`build_*_r701.log`、`bake_all_r701.json`、`pak_inject_r701.json`、`nav_reuse_r701.json`、`audit_static_r701.json`、`repack_*_r701.json`、`console_retest_r701.json`、`final_update_r701.json`、`privacy_scan_r701.json`）
- 统计：`reports/r701_elevator_hint_audio_fix_stats.json`；学习线归档：`reports/r701_study_elevator_hint_audio_fix.md`、`reports/r701_study_sources.json`
- 复现顺序：`run_build_r701.ps1` → `bake_r701.py` → `inject_pak_r701.py` → `run_nav_reuse_r701.py` → `repack_campaigns_r701.mjs` → `audit_r701_static.py` → `run_console_retest_r701.py` → `update_final_packages_r701.py` → `make_r701_report.py` → `privacy_scan_r701.py` → `update_state_queue_r701.py`

## 9. 信心指数

- 源码级结论（失效链与修复键值）：**9/10**（ambientgeneric.cpp 逐行 + FGD + 学习线复核；未实机听音）。
- 全链工程结果（构建/烘焙/注入/NAV/静态/重打包/console/正式包）：**10/10**（全部脚本化落盘日志与 SHA 核对）。
- 听感/实机触发（未测）：**6/10（<7 已标注）**——仅有源码语义与静态断言支撑。
- 综合：**8.5/10**。
