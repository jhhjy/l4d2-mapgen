# R700 只读学习线：其余五族守点机关 ambient_generic 同源音效缺陷修复依据

- 轮次：R700（只读学习线；不启动游戏、不编译、不改仓库、不碰主代理锁）
- 日期：2026-12-31
- 只读范围：`D:\L4D2_Work\repo`、`D:\L4D2_Work\l4d2_src\l4d2_src-main`、`D:\L4D2_Work\_r699_study`、`D:\L4D2_Work\_r699_work`、`D:\L4D2_Work\final_packages\README.md`、`D:\L4D2_Work\autopilot\QUEUE.md`、游戏目录 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2`
- 产出：`D:\L4D2_Work\_r700_study\study.md`、`D:\L4D2_Work\_r700_study\sources.json`；复算工具 `tools\measure_wav.py`（输出 `tools\wav_metrics.json` / `wav_metrics_b.json`）、`tools\vpk_soundscript_scan.py`
- 说明：标「**未确认**」的条目均未经实机听音/实机运行验证；每条结论都带文件+行号/字段，可复算。

---

## 0. 核心推荐表（先看这一节）

统一口径（来自本地源码，见 §2）：`spawnflags="48"`（16 START_SILENT | 32 NOT_LOOPING：开图静默 + 单次不循环）、`health`（0~10，就是音量，`m_dpv.volrun = m_iHealth*10`）、**删除无效的 `volume` 键**、`pitch="100"`；VScript 已有 `EntFire("<族>_mech_alarm","PlaySound","",0,null)`（ACTIVE 时）与 `EntFire("<族>_mech_bell","PlaySound","",0,null)`（DONE 时）触发点，无需新增触发逻辑。

| 族（图数） | 实体 | 推荐 `message`（相对 `left4dead2\sound\`） | 时长 / RMS | 官方 soundscript 语义 | 推荐 `health`（有效 RMS=RMS×h/10） | 推荐 `radius`（→SNDLVL） | `spawnflags` |
|---|---|---|---|---:|---:|---:|
| **city / highrise**（6 图） | `city_mech_alarm` | **`ambient/alarms/perimeter_alarm.wav`** | 2.24 s / 0.205（衰减到 0） | `c5m2.Security_alarm`（vol 1.0, SNDLVL_130dB）；`perimeter.Alarm`（vol 0.6） | **5**（0.103，≈旧 city alarm 0.118 的 −1.2 dB） | **1000**（68.9 dB，沿用） | **48** |
| city / highrise | `city_mech_bell` | **`ambient/atmosphere/arena_lights_on_01.wav`** | 2.30 s / 0.199（衰减到 0.001） | `c2m5.stage_light_on`（第 1 个波次变体） | **4**（0.080；旧 timer_bell@3 仅 0.035） | **800**（66.9 dB，沿用） | **48** |
| **island / wheat**（6 图） | `outdoor_mech_alarm` | **`level/countdown.wav`** | 3.01 s / 0.090（3 声间隔约 1 s 的短促提示音，每声段 RMS≈0.164） | `WAM.CountDown`（vol 0.7, SNDLVL_NORM, CHAN_ITEM） | **6**（段内 0.098 / 全段平均 0.054） | **1200**（70.5 dB，沿用） | **48** |
| island / wheat | `outdoor_mech_bell` | **`ambient/machines/floodgate_stop1.wav`** | 3.36 s / 0.338（衰减到 0.017） | `floodgate_stop`（vol 1.0, SNDLVL_100dB, CHAN_STATIC） | **3**（0.101，≈旧警报等效响度；嫌大改 2） | **1000**（69.7 dB，沿用） | **48** |
| **metro**（3 图） | `metro_mech_alarm` | **`ambient/energy/zap1.wav`** | 0.67 s / 0.331（衰减到 0.014） | `ambient.electrical_zap_1`（VOL_NORM, SNDLVL_100DB, CHAN_STATIC） | **3**（0.099） | **900**（68.0 dB，沿用） | **48** |
| metro | `metro_mech_bell` | **`level/generator_stop.wav`** | 2.70 s / 0.169（衰减到 0.023） | `scavenge.generator_turnoff`（vol 1.0, SNDLVL_85dB, CHAN_STATIC） | **4**（0.068） | **700**（65.8 dB，沿用） | **48** |
| **cruise**（3 图） | `cruise_mech_alarm` | **`vehicles/boat/boat_horn_1.wav`** | 1.79 s / 0.486（很响，衰减到 0.039） | `Boat.Horn`（vol 1, SNDLVL_150dB, CHAN_STATIC） | **2**（0.097；3 则 0.146 偏大） | **900**（68.0 dB，沿用） | **48** |
| cruise | `cruise_mech_bell` | **`doors/sugarcane_lift_gate_open_01.wav`** | 4.09 s / 0.243（衰减到 0.006） | `Doors.ConstructionLift.Open`（vol 1.0, SNDLVL_100dB） | **4**（0.097） | **700**（65.8 dB，沿用） | **48** |
| **skyisle**（3 图） | `sky_mech_alarm` | **`level/bell_normal.wav`** | 3.32 s / 0.073（钟击，衰减到 0.003） | `Strongman.Bell`（vol 1.0, SNDLVL_100dB） | **7**（0.051，峰值×0.7≈0.69；嫌响改 6） | **1100**（69.7 dB，沿用） | **48** |
| skyisle | `sky_mech_bell` | **`level/bell_impact.wav`** | 3.32 s / 0.089（钟击，衰减到 0.003） | `Strongman.BellImpact`（vol 1.0, SNDLVL_100dB, pitch 95~105） | **6**（0.053） | **900**（65.8→66.9 dB，沿用 900 = 68.0 dB） | **48** |

（radius→SNDLVL 换算：`40 + 20*log10(radius/36)`：700→65.8、800→66.9、900→68.0、1000→68.9、1100→69.7、1200→70.5 dB。）

- **10 个主推 wav 两两不同**，且都不等于 bridge 在 R699 已选的 `ambient/alarms/klaxon1.wav` / `ambient/machines/hydraulic_1.wav`，也不等于五族现用的旧 `alarm1.wav` / `timer_bell.wav`。
- 备选（若主代理想换口味，均已实测、见 §3/§4）：city 铃 `level/light_on.wav`、city 警报 `vehicles/car_alarm/car_alarm2.wav`；outdoor 警报 `ambient/wind/windgust.wav` / `ambient/random_amb_sfx/cable_rattle01.wav`、outdoor 铃 `doors/gate_move1.wav`；metro 警报 `level/countdown.wav`（若与 outdoor 冲突则二选一）、metro 铃 `doors/urb_4b_elevator_open.wav` / `plats/hall_elev_stop.wav`；cruise 警报 `ambient/random_amb_sfx/foghorn_close.wav`（7.2 s 长汽笛）、cruise 铃 `doors/door_metal_large_open1.wav`；skyisle 铃 `ambient/atmosphere/firewerks_burst_01.wav`。
- **信标颜色**：city/highrise、island/wheat、metro、cruise 四族的 `env_sprite` 初始色与脚本三态色都与 city 旧口径完全相同（琥珀 `255,160,48` / 红 `255,72,48` / 绿 `96,255,120`）；skyisle 是「四色」方案（东印蓝 `64,196,255`、北/西印琥珀、守点黄 `255,210,64`、完成绿 `96,255,120`）。本学习线**不**为五族另提配色，只如实报告（§1.4）。

---

## 1. 五族现状（只读核对）

### 1.1 守点 `ambient_generic` 键值现状（全部是 `spawnflags="0"` + 无效 `volume`）

| 族 | 生成器文件 | 行 | 实体名 | `message` | `health` | `radius` | `spawnflags` | `pitch` | `volume`（无效键） |
|---|---|---|---:|---|---:|---:|---:|---:|---|
| city/highrise | `repo\tool\lib\urban_supplies.mjs` | 890–895 | `city_mech_alarm` | `ambient/alarms/alarm1.wav` | 4 | 1000 | 0 | 100 | 0.8 |
| city/highrise | 同上 | 896–901 | `city_mech_bell` | `level/timer_bell.wav` | 3 | 800 | 0 | 100 | 0.8 |
| island/wheat | `repo\tool\lib\outdoor_supplies.mjs` | 408–413 | `outdoor_mech_alarm` | `ambient/alarms/alarm1.wav` | 4 | 1200 | 0 | 100 | 0.8 |
| island/wheat | 同上 | 414–419 | `outdoor_mech_bell` | `level/timer_bell.wav` | 3 | 1000 | 0 | 100 | 0.8 |
| metro | `repo\tool\lib\metro.mjs` | 2922–2927 | `metro_mech_alarm` | `ambient/alarms/alarm1.wav` | 4 | 900 | 0 | 100 | 0.8 |
| metro | 同上 | 2928–2933 | `metro_mech_bell` | `level/timer_bell.wav` | 3 | 700 | 0 | 100 | 0.8 |
| cruise | `repo\tool\gen_cruise.mjs` | 1264–1269 | `cruise_mech_alarm` | `ambient/alarms/alarm1.wav` | 4 | 900 | 0 | 100 | 0.8 |
| cruise | 同上 | 1270–1275 | `cruise_mech_bell` | `level/timer_bell.wav` | 3 | 700 | 0 | 100 | 0.8 |
| skyisle | `repo\tool\gen_skyisle.mjs` | 638–643 | `sky_mech_alarm` | `ambient/alarms/alarm1.wav` | 4 | 1100 | 0 | 100 | 0.8 |
| skyisle | 同上 | 644–649 | `sky_mech_bell` | `level/timer_bell.wav` | 3 | 900 | 0 | 100 | 0.8 |

- 对照 bridge（R699 已修正，`repo\tool\make_bridge_alone.py` 的 R699 常量块与 `bridge_mech_alarm/bell` 实体写入块；该文件行号本线未逐行复核，以 R699 报告 §3 为准）：`message=ambient/alarms/klaxon1.wav` / `ambient/machines/hydraulic_1.wav`、`health="5"`、`spawnflags="48"`、`radius=1200/1000`、无 `volume` 键。
- **缺陷后果（源码口径，见 §2）**：`spawnflags=0` = 非静默 + 循环 → `Precache()` 置 `m_fActive=true` → 开图即从 `Activate()` 循环播 `alarm1.wav` / `timer_bell.wav`；且 `InputPlaySound` 有 `if(!m_fActive)` 守卫 → 现有 VScript 的 `PlaySound` 输入**全部是空操作**。即现状不是「进区才响、守满才响」，而是「开图常响，触发不响」。**实机听感未确认**（本线不启动游戏；置信度 8/10，依据源码 + FGD + 官方 soundscript，与 R699 学习线结论一致）。

### 1.2 VScript 触发时机（五族都已写好 `PlaySound`，R700 基本不用改脚本）

| 族 | 脚本位置（仓库源码） | 进区 ACTIVE：换色 + `alarm PlaySound` | 离区 RESET：换回待机色 | 守满 DONE：`bell PlaySound` + 换绿 |
|---|---|---|---|---|
| city/highrise | `repo\tool\vscripts\city_gameplay.nut`（由 `coord2map.mjs` L12821–12828 复制进 `<name>.assets\scripts\vscripts\`） | L232 `R696_CityBeacon(255,72,48)`；L233 `EntFire("city_mech_alarm","PlaySound","",0,null)`；L236 日志 `state=ACTIVE` | L260 待机色 | L291 `EntFire("city_mech_bell","PlaySound","",0,null)`；L292 `(96,255,120)` |
| island/wheat | `repo\tool\vscripts\outdoor_gameplay.nut`（`coord2map.mjs` L12831–12838 复制） | L238 `(255,72,48)`；L239 `EntFire("outdoor_mech_alarm","PlaySound","",0,null)`；L242 日志 | L266 待机色 | L297 `EntFire("outdoor_mech_bell","PlaySound","",0,null)`；L298 `(96,255,120)` |
| metro | `repo\tool\vscripts\metro_gameplay.nut`（`coord2map.mjs` L12812–12818 复制） | L213 `(255,72,48)`；L214 `EntFire("metro_mech_alarm","PlaySound","",0,null)`；L217 日志 | L241 待机色 | L272 `EntFire("metro_mech_bell","PlaySound","",0,null)`；L273 `(96,255,120)` |
| cruise | `repo\tool\lib\mechanisms.mjs` `cruiseMechanismNut()`（模板字符串内，生成 `<name>.assets\scripts\vscripts\gameplay_mech.nut`，`gen_cruise.mjs` L1349–1350） | 模板 L234 `R656_CruiseBeacon(255,72,48)`；L235 `EntFire("cruise_mech_alarm","PlaySound","",0,null)`；L238 日志 | L262 待机色 | L293 `EntFire("cruise_mech_bell","PlaySound","",0,null)`；L294 `(96,255,120)` |
| skyisle | `repo\tool\lib\mechanisms.mjs` `skyisleMechanismNut()`（`gen_skyisle.mjs` L728–729 写出 `gameplay_mech.nut`） | **三次**：L559（S1 东印）、L574（S2 北印）、L593（S3 西印）各 `EntFire("sky_mech_alarm","PlaySound","",0,null)` | 超时 `R656_SkyReset` L489–499 只复位颜色，不播报 | L624 `EntFire("sky_mech_bell","PlaySound","",0,null)`；L622 `(96,255,120)` |

要点：
- 五族都是「alarm = 进入/启动时一次；bell = 守满 DONE 时一次」；**skyisle 的 alarm 共用同一实体触发 3 次**（S1/S2/S3），因此必须依赖 §2 的「非循环不置 `m_fActive`」语义才能连响三次（源码确认可重复触发）。
- city/outdoor 有 `state=DISABLED reason=missing_zone` 兜底（`city_gameplay.nut` L176、`outdoor_gameplay.nut` L182）；metro/cruise/skyisle 无此分支（metro 是等 `metro_mech_zone` 出现后读取坐标，L160–169）。
- 脚本里的 `say` 文案、日志前缀（`[R696][CITY]` / `[R697][OUTDOOR]` / `[661][METRO]` / `[656][CRUISE]` / `[656][SKY]`）与本轮音效修复无关，**不要改**（各战役探针按这些子串/关键字匹配；如 `r661_metro_gameplay_probe.py` 对脚本关键字有校验）。

### 1.3 各战役的 `env_sprite` 信标与「是否与 city 同款」

| 族 | 生成器行 | 目标名 | origin / scale / 其它 | 初始 `rendercolor`（4 分量） | 脚本三态/多态色 | 与 city 是否同款 |
|---|---|---|---|---|---|---|
| city/highrise | `urban_supplies.mjs` L916–921 | `city_mech_beacon` | anchorZ+160 / scale 1.2 / rm5 / renderamt 255 / spawnflags 1 | `255 160 48 255`（琥珀） | 待机(255,160,48) L188、红(255,72,48) L232、复位(255,160,48) L260、绿(96,255,120) L292 | 基准 |
| island/wheat | `outdoor_supplies.mjs` L431–436 | `outdoor_mech_beacon` | anchorZ+160 / scale 1.5 / GlowProxySize 10 | `255 160 48 255` | L194 / L238 / L266 / L298 — 与 city 完全同一组三色 | **同款**（仅 scale 1.5 + GlowProxySize 10 不同） |
| metro | `metro.mjs` L2945–2950 | `metro_mech_beacon` | mechZ+96 / scale 1.4 | `255 160 48 255` | L172 / L213 / L241 / L273 — 同一组三色 | **同款** |
| cruise | `gen_cruise.mjs` L1287–1298 | `cruise_mech_beacon` | MECH_FLOOR+96 / scale 1.4 | `255 160 48 255` | 模板 L193 / L234 / L262 / L294 — 同一组三色 | **同款** |
| skyisle | `gen_skyisle.mjs` L662–677（3 个：`sky_mech_seal_0/1/2`） | 三印信标 | MECH_FLOOR+104 / scale 1.2 | `seal_0="64 196 255 255"`（蓝），`seal_1/2="255 160 48 255"`（琥珀） | 蓝(64,196,255) 当前目标→绿(96,255,120) 已印；琥珀=未激活；西印守点黄(255,210,64) `mechanisms.mjs` L409–411、L557–559、L572–576、L592–595、L622–624 | **不同款**：四色顺序推进（东蓝→北→西→完成绿），且绿与 city 同为 (96,255,120) |

（bridge R699 之后是第三套：冷青蓝 64,192,255 / 红 255,48,32 / 青绿 64,255,200，与本表四族旧色不同。）

### 1.4 守点以外的 ambient_generic（只报告，不在 R700 范围）

- metro 另有 3 处 `ambient_generic` 用同源旧写法：
  - 枢纽电梯到层提示铃 `metro.mjs` L2251–2255：`message="plats/elevbell1.wav"`, `volume="6"`, `spawnflags="1"`（EVERYWHERE，非静默且默认循环 → 按源码语义开图即循环响，`PlaySound` 失效；`volume` 是无效键）；
  - 门禁卡拾取提示 `metro.mjs` L2448–2451：`message="plats/elevbell1.wav"`, `volume="8"`, `radius="420"`, `spawnflags="1"`，由 `logic_relay` L2458 `OnTrigger → metro_keysnd_<id> PlaySound` 触发（同样会失效）；
  - `metro_tunnel_amb_*`（L1592–1596，`health=6 radius=1000 spawnflags=0`）是**故意**要循环的隧道底噪（`crucial_UnderGroundRumbleTone_loop.wav`），**不要改**。
- 以上三处与 city/outdoor/cruise/skyisle 的守点机关无关，本线只按只读发现列出；是否纳入 R700 由主代理裁定（建议至少记录为后续项，不在本轮改）。
- **未确认**：上述 metro 电梯铃/门禁提示音在实机是否真的开图循环（结论完全来自源码语义推断，未实机听）。

---

## 2. ambient_generic 源码语义复核（直接决定 R700 怎么写键值）

本地源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\ambientgeneric.cpp` 与 `ambientgeneric.h`（仓库含 `terror` 目录，属 L4D2 分支）。

| 语义 | 源码位置 | 结论 |
|---|---|---|
| 标志位数值 | `ambientgeneric.h` L61–63：`SF_AMBIENT_SOUND_EVERYWHERE 1`、`SF_AMBIENT_SOUND_START_SILENT 16`、`SF_AMBIENT_SOUND_NOT_LOOPING 32` | 所以「静默起始 + 非循环」= 16+32 = **48** |
| Spawn 初始化 | `cpp` L152 `m_fActive=false;`；L154–161：`NOT_LOOPING`→`m_fLooping=false`，否则 `true` | 不带 32 就一定按循环处理 |
| Precache | `cpp` L315–320：`if(!START_SILENT){ if(m_fLooping) m_fActive=true; }` | `spawnflags=0` 时开图即 active；`48` 时不 active 且 `m_fLooping=false` |
| health=音量 | `cpp` L641–643：`m_dpv.volrun = m_iHealth*10; clamp 0..100`；`SendSound` L755–756 传 `m_dpv.vol*0.01` | `health` 0~10 线性当音量因子；`volume` 键不是音量 |
| `volume` 键无效 | `KeyValue` `cpp` L873–1020（只有 `preset/pitch/pitchstart/message/health/spawnflags/radius/...` 分支），L1020 落到 `BaseClass::KeyValue` | `volume="0.8"` 被丢弃，可删（bridge R699 已删） |
| InputPlaySound | `cpp` L719–728：`if(!m_fActive){ SendSound(SND_STOP); ToggleSound(); }` | 只有 `m_fActive==false` 才播；循环实体开图后永远为 true → `PlaySound` 空操作 |
| ToggleSound | `cpp` L789–868；注释 L782–783「non-looping sound, never mark it as active」；L851–857：`if(m_fLooping) m_fActive=true; else SendSound(SND_STOP);`；L861–863：`InitModulationParms(); SendSound(SND_NOFLAGS);` | **非循环播放后 `m_fActive` 仍为 false → 可重复 `PlaySound`**（这是 skyisle 三次 alarm、以及 city/outdoor/metro 的 RESET 后重进能再次响起的关键）。再次触发会先 `SND_STOP` 停掉上一次再重播 |
| radius → 声级 | `cpp` L32–46 `ComputeSoundlevel`：`dB_loss = 20*log10(radius/36)`；`soundlevel = 40 + dB_loss`（非 EVERYWHERE 时）；L178–232 再反推最大可听距离 | `radius` 不是「听觉半径」本身；改 `radius` 会同时改声级与最远可听距离；`radius` 为 0 或 EVERYWHERE 时为 `SNDLVL_NONE` |
| FGD 说明 | `bin\left4dead2.fgd` `ambient_generic`（R699 学习线 §1.4 已引：`health` = "Sound volume, 0 to 10"，`message` 支持直接 `.wav` 路径） | 直接写相对 `sound\` 的 wav 路径是受支持写法 |

---

## 3. 候选音效实测（只读测量 `left4dead2\sound\` 松散 wav + VPK 内 soundscript）

### 3.1 测量方法与 VPK 归属

- `tools\measure_wav.py` 只读打开 wav，解析 RIFF/fmt/data，输出：时长、采样率、peak、全段 RMS、10 段相对峰值包络、头/尾 50 ms RMS、自相关周期峰。结果存 `tools\wav_metrics.json`（第一批）与 `tools\wav_metrics_b.json`（第二批）。
  - 说明：自相关「周期峰」列对噪声型样本也有 0.2~0.48 的本底值，**判别循环以 10 段包络是否平直/尾部是否归零为准**（如 `alarm1.wav` 包络 0.332→0.329 全平 = 循环；`train_crossing_bell_loop1.wav` 二轮起伏 = 循环）。
- VPK 复核（`tools\vpk_soundscript_scan.py`）：`pak01_dir.vpk` 共 22,273 条目，按扩展名统计 **wav 条目 0、bsp 条目 0、`sound/` 开头条目 0** → 全部候选音效都是 `left4dead2\sound\` 下的松散文件（不需要也不应打进 VPK）。
- 官方 soundscript 来自 VPK 内 `scripts/*.txt`（151 个 txt，只读解析）。下表「官方条目」即这些文本里引用该 wav 的声音脚本条目（条目名 / volume / soundlevel / channel）。

### 3.2 第一批实测（候选池）

| wav（相对 `left4dead2\sound\`） | 时长 s | 采样率 | peak | RMS | 头 50ms | 尾 50ms | 10 段包络（相对峰值） | 单次判定 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `ambient/alarms/alarm1.wav`（旧，五族现用） | 2.03 | 22050 | 0.881 | 0.294 | 0.335 | 0.321 | 0.332,0.330,0.347,0.346,0.332,0.333,0.326,0.333,0.330,0.329 | **循环**（全平、尾不衰减） |
| `ambient/alarms/klaxon1.wav`（bridge R699 alarm） | 1.02 | 22050 | 0.886 | 0.130 | 0.112 | 0.016 | 0.135…0.017 | 单次（已用） |
| `ambient/machines/hydraulic_1.wav`（bridge R699 bell） | 4.44 | 22050 | 0.947 | 0.114 | 0.090 | 0.009 | 0.196…0.059 | 单次（已用） |
| `level/timer_bell.wav`（旧，五族现用 bell） | 0.33 | 44100 | 1.000 | 0.117 | 0.276 | 0.018 | 0.320…0.017 | 单次（旧） |
| **`ambient/alarms/perimeter_alarm.wav`** | 2.24 | 44100 | 1.000 | 0.205 | 0.193 | **0.000** | 0.384,0.392,0.302,0.140,0.071,0.041,0.027,0.009,0,0 | **单次**（快起→2.2 s 内衰减到 0） |
| `ambient/alarms/train_crossing_bell_loop1.wav` | 1.02 | 22050 | 0.997 | 0.175 | 0.318 | 0.053 | 0.259,0.096,0.228,0.151,0.069,0.254,0.094,0.224,0.151,0.068 | **循环**（不取） |
| `ambient/machines/floodgate_stop1.wav` | 3.36 | 22050 | 1.000 | 0.338 | 0.187 | 0.007 | 0.341,0.415,0.439,0.470,0.427,0.404,0.258,0.147,0.057,0.017 | 单次（尾 0.017） |
| `ambient/machines/floodgate_move_short1.wav` | 4.76 | 22050 | 0.989 | 0.320 | 0.188 | 0.001 | 0.340…0.298,0.126 | 尾 0.126 未归零，且官方条目 `bridge.groan00` 与桥同源 → 不取 |
| `ambient/machines/wall_move4.wav` | 2.79 | 22050 | 1.000 | 0.540 | 0.275 | 0.218 | 0.385→0.730→0.529 | 不衰减 → 不取 |
| `ambient/machines/machine1_hit1.wav` | 2.13 | 22050 | 0.891 | 0.177 | 0.365 | 0.001 | 0.405…0.009 | 单次（备选） |
| `ambient/machines/steam_release_2.wav` | 4.81 | 22050 | 0.717 | 0.072 | 0.135 | 0.001 | 0.227…0.004 | 单次（偏轻） |
| `ambient/machines/heli_pass_quick1.wav` | 13.89 | 11025 | 0.972 | 0.123 | 0.002 | 0.000 | 0.073→0.258→0.014 | 过长，否 |
| `level/bell_normal.wav` | 3.32 | 44100 | 0.981 | 0.073 | 0.341 | **0.000** | 0.220,0.070,0.038,0.026,0.016,0.015,0.010,0.008,0.005,0.003 | 单次钟击 |
| `level/bell_impact.wav` | 3.32 | 44100 | 0.989 | 0.089 | 0.403 | **0.000** | 0.271,0.069,0.038,0.026,0.016,0.015,0.010,0.008,0.005,0.003 | 单次钟击（与 bell_normal 不同文件，MD5 不同） |
| `level/countdown.wav` | 3.01 | 44100 | 0.989 | 0.090 | 0.249 | **0.000** | 0.166,0,0,0.166,0.003,0,0.161,0.039,0,0 | 单次（3 声间隔约 1 s 的提示音） |
| `level/generator_stop.wav` | 2.70 | 44100 | 0.980 | 0.169 | 0.315 | 0.003 | 0.282,0.258,0.217,0.179,0.131,0.165,0.133,0.077,0.048,0.023 | 单次 |
| `level/generator_sputter.wav` | 3.03 | 44100 | 0.983 | 0.173 | 0.238 | 0.113 | 0.156→0.166 平 | 尾不归零（且官方 `scavenge.generator_sputter_loop`）→ 不取 |
| `level/light_on.wav` | 0.72 | 44100 | 0.980 | 0.211 | 0.177 | 0.031 | 0.190,0.351,0.447,0.219,0.112,0.092,0.086,0.122,0.107,0.054 | 单次（尾 0.054 略留尾） |
| `ambient/random_amb_sfx/foghorn_close.wav` | 7.20 | 22050 | 0.990 | 0.369 | 0.000 | **0.000** | 0.516,0.613,0.571,0.560,0.294,0.147,0.017,0.003,0,0 | 单次长汽笛（7.2 s） |
| `ambient/random_amb_sfx/rur5b_distfoghorn.wav` | 14.95 | 22050 | 0.601 | 0.189 | 0.006 | 0.000 | 多峰（0.455/0.485/0.468…），尾 0.014 | 14.95 s 过长，否 |
| `ambient/random_amb_sfx/cable_rattle01.wav` | 3.51 | 44100 | 0.990 | 0.127 | 0.121 | **0.000** | 0.267,0.240,0.135,0.098,0.077,0.036,0.012,0.004,0.001,0 | 单次 |
| `ambient/random_amb_sfx/randomwindgust01.wav` | 5.77 | 22050 | 0.823 | 0.111 | 0.001 | 0.001 | 0.077→0.230→0.012 | 单次阵风 |
| `ambient/wind/windgust.wav` | 6.21 | 22050 | 0.862 | 0.124 | 0.029 | 0.001 | 0.223,0.227,0.173,0.189,0.132,0.098,0.086,0.062,0.023,0.008 | 单次阵风 |
| `ambient/wind/windgust_strong.wav` | 15.42 | 22050 | 0.952 | 0.148 | 0.002 | 0.000 | 0.064→0.217→0.004 | 过长，否 |
| `doors/gate_move1.wav` | 2.36 | **11025** | 0.775 | 0.257 | 0.027 | 0.007 | 0.219,0.268,0.249,0.349,0.576,0.613,0.272,0.128,0.038,0.013 | 单次（采样率 11 kHz 偏低） |
| `doors/heavy_metal_stop1.wav` | 2.04 | 22050 | 0.891 | 0.313 | 0.698 | 0.006 | 0.672…0.019 | 单次（官方 `bridge.gate_slam` 与 `Metal_SeafloorCar.BulletImpact`，与桥语义重叠 → 回避） |
| `doors/door_metal_large_open1.wav` | 1.76 | 22050 | 0.977 | 0.121 | 0.131 | 0.005 | 0.263,0.197,0.177,0.096,0.054,0.034,0.020,0.025,0.012,0.007 | 单次 |
| `doors/urb_4b_elevator_open.wav` | 3.47 | 44100 | 0.977 | 0.280 | 0.227 | **0.000** | 0.309,0.314,0.360,0.347,0.347,0.324,0.243,0.287,0.085,0.010 | 单次 |
| `doors/sugarcane_lift_gate_open_01.wav` | 4.09 | 44100 | 0.977 | 0.243 | 0.442 | 0.001 | 0.323,0.352,0.337,0.296,0.253,0.320,0.141,0.042,0.021,0.006 | 单次 |
| `ambient/atmosphere/arena_lights_on_01.wav` | 2.30 | 44100 | 0.977 | 0.199 | 0.608 | **0.000** | 0.543,0.330,0.088,0.045,0.024,0.014,0.009,0.005,0.002,0.001 | 单次（大灯阵列通电：重击+短促衰减） |
| `ambient/energy/zap1.wav` | 0.67 | 22050 | 1.000 | 0.331 | 0.288 | 0.013 | 0.319,0.446,0.462,0.413,0.344,0.414,0.051,0.338,0.033,0.014 | 单次电弧 |
| `ambient/gas/steam2.wav` | 1.83 | 22050 | 0.883 | 0.187 | 0.183 | 0.224 | 0.197→0.230 平 | 不衰减 → 否 |
| `ambient/atmosphere/tunnel1.wav` / `corridor2.wav` / `elev_shaft1.wav` | 2.18 / 9.87 / 3.00 | 11025 | — | — | 尾 0.64/0.25/0.20 | — | 包络平直 | 循环底噪 → 否 |

（第一批另测：`wall_move4`、`machine1_hit2`、`pole_rattle01`、`metal_rattle_scaffold01`、`rur_random_coyote01`、`doors/metal_move1`、`doors/metal_stop1`、`doors/door_metal_large_close2`、`doors/door_metal_gate_close1`、`doors/latchunlocked1`、`doors/door_lock_1`、`doors/default_stop`、`doors/default_move`、`doors/garage_move1`、`ambient/materials/metal_stress1`、`metal_rattle1`、`creaking`、`shutter6`、`ambient/water/wave1/2`、`ambient/energy/spark5` 等，详见 `tools\wav_metrics.json`；其中 `garage_move1` 尾 0.231、`steam2` 尾 0.224、`elev_shaft1`/`tunnel1` 恒定包络均判非单次。）

### 3.3 第二批实测（补充候选）

| wav | 时长 s | 采样率 | peak | RMS | 头 50ms | 尾 50ms | 10 段包络 | 单次判定 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| **`vehicles/boat/boat_horn_1.wav`** | 1.79 | 44100 | 1.000 | **0.486** | 0.159 | 0.016 | 0.525,0.627,0.610,0.612,0.586,0.589,0.486,0.108,0.081,0.039 | 单次短促船笛（极响） |
| `vehicles/car_alarm/car_alarm.wav` | 0.80 | 44100 | 1.000 | 0.310 | 0.244 | 0.180 | 0.207,0.395,0.311,0.206,0.363,0.302,0.377,0.310,0.205,0.348 | 起伏循环 → 否 |
| `vehicles/car_alarm/car_alarm2.wav` | 1.00 | 44100 | 0.963 | 0.194 | 0.096 | **0.000** | 0.235,0.320,0.323,0.334,0.182,0.010,0,0,0,0 | 单次（约 4 轮警笛后静音）；**未被 VPK 内 soundscript 引用**（仅松散文件） |
| `vehicles/car_alarm/car_alarm3.wav` | 7.92 | 44100 | 1.000 | 0.239 | 0.167 | 0.258 | 0.22→0.24 平 | 循环 → 否 |
| `vehicles/car_alarm/car_alarm_chirp2.wav` | 0.35 | 44100 | 1.000 | 0.156 | 0.284 | 0.070 | 双峰短促 | 太短，否 |
| `plats/churchbell_end.wav` | 5.57 | 44100 | 0.989 | 0.257 | 0.336 | 0.028 | 0.467,0.436,0.281,0.241,0.189,0.155,0.168,0.127,0.110,0.110 | 尾 0.11 未归零（钟声余音）/起音无击打段 → 备选但不推荐 |
| `plats/elevator_emergency_power_off_01.wav` | 5.54 | 44100 | 0.977 | 0.372 | 0.124 | **0.001** | 0.417,0.487,0.438,0.473,0.515,0.486,0.259,0.211,0.089,0.017 | 单次；官方 `Elevator.PowerOff`（SNDLVL_NONE）；语义为「断电」，与「供电恢复」相反 → 不作推荐 |
| `plats/hall_elev_stop.wav` | 4.00 | 22050 | 0.891 | 0.159 | 0.494 | 0.004 | 0.456,0.274,0.166,0.081,0.040,0.023,0.019,0.014,0.007,0.004 | 单次（官方 `Elevator.Stop`，pitch 70~80） |
| `plats/ttrain_brake1.wav` | 6.69 | 44100 | 0.821 | 0.137 | 0.264 | 0.007 | 0.297,0.247,0.240,0.168,0.124,0.132,0.076,0.059,0.032,0.015 | 单次（官方 `Elevator.Stuck`）；6.7 s 偏长 |
| `buttons/bell1.wav` | 0.69 | **11025** | 0.833 | 0.251 | 0.474 | 0.033 | 0.538,0.571,0.157,0.192,0.350,0.208,0.055,0.169,0.174,0.057 | 11 kHz 低采样率，否 |
| `ambient/atmosphere/firewerks_launch_01.wav` | 3.22 | 44100 | 0.968 | 0.198 | 0.414 | **0.000** | 0.384,0.340,0.318,0.206,0.093,0.034,0.015,0.007,0.002,0.001 | 单次（礼花升空） |
| `ambient/atmosphere/firewerks_burst_01.wav` | 4.47 | 44100 | 0.989 | 0.309 | 0.498 | **0.000** | 0.522,0.500,0.478,0.395,0.205,0.144,0.082,0.036,0.011,0.003 | 单次（礼花炸响） |
| `ambient/random_amb_sfx/cable_rattle02.wav` | 7.15 | 44100 | 0.990 | 0.138 | 0.000 | **0.000** | 0.308,0.230,0.154,0.111,0.094,0.049,0.021,0.016,0.007,0 | 单次但 7.15 s 偏长 |

### 3.4 候选的官方 soundscript 语义（只读 VPK 内 `scripts/*.txt`）

| 候选 wav | 官方条目（soundscript 文件 / 条目名） | 字段 |
|---|---|---|
| `ambient/alarms/perimeter_alarm.wav` | `game_sounds_world.txt` `c5m2.Security_alarm`；`game_sounds_terror.txt` `perimeter.Alarm` | vol 1 / SNDLVL_130dB / CHAN_STATIC；vol 0.6 / SNDLVL_130dB |
| `ambient/atmosphere/arena_lights_on_01.wav` | `game_sounds_world.txt` `c2m5.stage_light_on`（6 个变体 rndwave 之一） | 舞台/场馆灯阵列通电 |
| `level/light_on.wav` | `level_sounds_general.txt` `Strongman.LightsOn` | vol 1.0 / SNDLVL_80dB / pitch 95~105 |
| `level/countdown.wav` | `level_sounds_general.txt` `WAM.CountDown` | vol 0.7 / SNDLVL_NORM / CHAN_ITEM |
| `ambient/machines/floodgate_stop1.wav` | `level_sounds_general.txt` `floodgate_stop` | vol 1.0 / SNDLVL_100dB / CHAN_STATIC |
| `level/generator_stop.wav` | `level_sounds_general.txt` `scavenge.generator_turnoff` | vol 1.0 / SNDLVL_85dB / CHAN_STATIC |
| `doors/urb_4b_elevator_open.wav` | `game_sounds_doors.txt` `Doors.Elevator.Open` | vol 1.0 / SNDLVL_70dB |
| `doors/sugarcane_lift_gate_open_01.wav` | `game_sounds_doors.txt` `Doors.ConstructionLift.Open` | vol 1.0 / SNDLVL_100dB |
| `doors/door_metal_large_open1.wav` | `game_sounds_doors.txt` `Doors.Metal.FullOpen1` / `Doors.Checkpoint.FullOpen1`；`game_sounds_world.txt` `Doors.FullOpen2` | vol 0.7 / SNDLVL_75dB / pitch 90~110 |
| `doors/gate_move1.wav` | `game_sounds_doors.txt` `Doors.Manhole.Move`；`game_sounds_world.txt` `Doors.FullOpen6` | vol 1.0 / SNDLVL_70dB |
| `ambient/energy/zap1.wav` | `game_sounds_ambient_generic.txt` `ambient.electrical_zap_1` | VOL_NORM / SNDLVL_100DB / CHAN_STATIC |
| `vehicles/boat/boat_horn_1.wav` | `game_sounds_world.txt` `Boat.Horn` | vol 1 / SNDLVL_150dB / CHAN_STATIC |
| `ambient/random_amb_sfx/foghorn_close.wav` | `soundscapes_lighthouse.txt` rndwave（灯塔环境音，非 soundscript 条目） | — |
| `level/bell_normal.wav` | `level_sounds_general.txt` `Strongman.Bell` | vol 1.0 / SNDLVL_100dB / CHAN_ITEM |
| `level/bell_impact.wav` | `level_sounds_general.txt` `Strongman.BellImpact` | vol 1.0 / SNDLVL_100dB / pitch 95~105 |
| `plats/churchbell_end.wav` | `game_sounds_world.txt` `Churchbell.End` | vol 1 / SNDLVL_100dB |
| `plats/elevator_emergency_power_off_01.wav` | `game_sounds_world.txt` `Elevator.PowerOff` | vol 1.0 / SNDLVL_NONE |
| `plats/hall_elev_stop.wav` | `game_sounds_world.txt` `Elevator.Stop`、`Doors.FullOpen10`、`Doors.FullClose10` | vol 0.7~1.0 / SNDLVL_100dB / pitch 70~80 |
| `ambient/atmosphere/firewerks_launch_01.wav` / `firewerks_burst_01.wav` | `game_sounds_world.txt` 烟花 rndwave（`firewerks_launch_01..06` / `burst_01..04`） | — |
| `ambient/water/wave1/2.wav` | （仅环境） | — |
| `vehicles/car_alarm/car_alarm.wav` | `game_sounds_terror.txt` `Car.Alarm` | vol 1 / SNDLVL_150dB / CHAN_STATIC |
| `ambient/machines/floodgate_move_short1.wav` | `game_sounds_world.txt` `bridge.groan00`；`level_sounds_general.txt` `floodgate_move_short` | **与桥同源，回避** |

- **直接 wav 路径可用性**：R699 bridge 已用 `ambient/alarms/klaxon1.wav` / `ambient/machines/hydraulic_1.wav` 直接写 `message` 并通过静态审计与 console 加载（`final_packages\README.md` R699 段）；五族旧实体也一直直接写 wav 路径。**未确认**：本线推荐的 10 个 wav 在实机由 `ambient_generic` 直接 `message` 加载时是否 100% 无预缓存告警（尤其是未被任何 soundscript 引用的候选如 `car_alarm2.wav`，建议只作备选；主推 10 个均已被官方 soundscript 引用或至少被官方 soundscape 引用）。

---

## 4. 每族推荐与理由（重述 + 理由）

### 4.1 city / highrise（6 图，主题「应急信号塔 / 城市街道、高楼」）

- **`city_mech_alarm`**：`message="ambient/alarms/perimeter_alarm.wav"`、`health="5"`、`radius="1000"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方条目 `c5m2.Security_alarm` / `perimeter.Alarm` = 城市「周界/安防警报」，和「应急信号塔拉响」语义最贴；② 2.24 s 快起→完全衰减到 0（尾 0.000），单次播放收得干净；③ RMS 0.205 比旧 `alarm1.wav` 0.294 低 3.1 dB，取 `health=5`（有效 0.103）与旧口径 `alarm1@health4`（0.118）基本等响（−1.2 dB）；④ radius 沿用 1000（68.9 dB，与旧一致）。
  - 备选：`vehicles/car_alarm/car_alarm2.wav`（1.00 s，环境警笛轮转后静音，RMS 0.194，health 5；未被 soundscript 引用，属松散文件，风险略高）。
- **`city_mech_bell`**：`message="ambient/atmosphere/arena_lights_on_01.wav"`、`health="4"`、`radius="800"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方条目 `c2m5.stage_light_on` = 灯阵列通电，对应「信号塔/楼顶照明通电亮起」；② 2.30 s 重击 + 衰减到 0.001，尾干净；③ RMS 0.199，`health=4`（0.080）比旧 `timer_bell@health3`（0.035）明显更清楚（旧口径过轻，实机很可能听不到）；④ radius 沿用 800。
  - 备选：`level/light_on.wav`（0.72 s，`Strongman.LightsOn`，RMS 0.211，health 4，尾 0.054 略留尾）。

### 4.2 island / wheat（6 图，主题「野地应急气象站 / 海岛、麦田」）

- **`outdoor_mech_alarm`**：`message="level/countdown.wav"`、`health="6"`、`radius="1200"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 3 声间隔约 1 s 的短促提示音（官方 `WAM.CountDown`），像「天气预警/倒计时提示」，用来宣布 16 s 守点开始；② 每声段 RMS≈0.164、peak 0.989，`health=6` 时段内 RMS≈0.098（旧 `alarm1@4` 为 0.118），不失清晰又不炸耳；③ 尾部完全静音（尾 0.000）。
  - 备选：`ambient/wind/windgust.wav`（6.21 s 单次阵风，RMS 0.124，health 7→0.087；更「气象站」但不如提示音像警报）；`ambient/random_amb_sfx/cable_rattle01.wav`（3.51 s 拉索敲击，RMS 0.127，health 7→0.089）。
- **`outdoor_mech_bell`**：`message="ambient/machines/floodgate_stop1.wav"`、`health="3"`、`radius="1000"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方 `floodgate_stop` = 水闸/闸门落位，对海岛（潮闸/码头闸）与麦田（水田灌溉闸）都贴题；② 3.36 s，尾 0.017 收尾干净；③ RMS 0.338 很大，`health=3`（0.101）已接近旧警报等效响度，不要更高（嫌大叫 2 → 0.068）；④ radius 沿用 1000。
  - 备选：`doors/sugarcane_lift_gate_open_01.wav`（4.09 s，`Doors.ConstructionLift.Open`，RMS 0.243，health 4，更「农田提闸」；但 cruise 主推占用，二选一）；`doors/gate_move1.wav`（2.36 s，`Doors.Manhole.Move`，RMS 0.257，health 4；11.025 kHz 采样率偏低）。

### 4.3 metro（3 图，主题「枢纽 B2 应急供电闸」）

- **`metro_mech_alarm`**：`message="ambient/energy/zap1.wav"`、`health="3"`、`radius="900"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方 `ambient.electrical_zap_1` = 电弧/电击，对应「应急供电闸合闸打火」；② 0.67 s 短促、尾 0.014 收得住；③ RMS 0.331，`health=3`（0.099）≈旧警报等效响度；④ radius 沿用 900。
  - 备选：`level/countdown.wav`（若主代理更想给地铁用「站台提示音」，则 outdoor 改用 `ambient/wind/windgust.wav`，两个方案不要同时用 countdown）。
- **`metro_mech_bell`**：`message="level/generator_stop.wav"`、`health="4"`、`radius="700"`（可升 900）、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方 `scavenge.generator_turnoff` = 发电机停机；语义即「市电恢复 → 应急发电机停机」，与脚本 `Power restored! Emergency cache unlocked.`（`metro_gameplay.nut` L274）吻合；② 2.70 s，尾 0.023 干净；③ RMS 0.169，`health=4`（0.068）比旧 `timer_bell@3`（0.035）清晰一倍。
  - 备选：`doors/urb_4b_elevator_open.wav`（3.47 s，`Doors.Elevator.Open`，RMS 0.280，health 3→0.084）；`plats/hall_elev_stop.wav`（4.00 s，`Elevator.Stop`，RMS 0.159，health 5→0.080）。**不推荐** `plats/elevator_emergency_power_off_01.wav`（官方名 `Elevator.PowerOff` 语义是断电，与「供电恢复」相反）。

### 4.4 cruise（3 图，主题「邮轮中央走廊应急信标守点」）

- **`cruise_mech_alarm`**：`message="vehicles/boat/boat_horn_1.wav"`、`health="2"`、`radius="900"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方 `Boat.Horn` = 船笛，邮轮主题直接命中；② 1.79 s 一记汽笛（尾 0.039），短于 holdout 节奏，触发间隔友好；③ RMS 0.486 极响，`health=2`（0.097）≈旧警报等效响度，取 3（0.146）会明显更吵；④ radius 沿用 900。
  - 备选：`ambient/random_amb_sfx/foghorn_close.wav`（7.20 s 深沉长汽笛，RMS 0.369，health 3→0.111；单次衰减干净但 7.2 s 较长，期间若离区重进会先停旧再重播）。
- **`cruise_mech_bell`**：`message="doors/sugarcane_lift_gate_open_01.wav"`、`health="4"`、`radius="700"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方 `Doors.ConstructionLift.Open` = 升降货闸开启，对应「空投补给箱/货物升降闸打开」（脚本 L295 `Airdrop secured! Supply cache deployed.`）；② 4.09 s，尾 0.006 干净；③ RMS 0.243，`health=4`（0.097）；④ radius 沿用 700。
  - 备选：`doors/door_metal_large_open1.wav`（1.76 s，`Doors.Metal.FullOpen1`，RMS 0.121，health 6→0.073，更像船舱水密门）；`doors/urb_4b_elevator_open.wav`（3.47 s，health 3）。

### 4.5 skyisle（3 图，主题「顶层神殿三印朝圣」）

- **`sky_mech_alarm`**：`message="level/bell_normal.wav"`、`health="7"`、`radius="1100"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方 `Strongman.Bell` = 敲钟，对「踏入信标＝敲响神殿铜钟」最贴题；② 3.32 s 钟击衰减到 0.003（尾 0.000），单次无截断；③ RMS 0.073 偏轻，`health=7`（0.051，峰值 0.69）是折中（上限 10 也只有 0.073，本来就追不上旧 `alarm1@4` 的 0.118，但钟击峰尖听感足够）；嫌响可 6；④ radius 沿用 1100。
  - 备注：skyisle 的 alarm 同一实体在 S1/S2/S3 各 `PlaySound` 一次（`mechanisms.mjs` L559/L574/L593）；非循环不置 `m_fActive`（§2），三次都能响，若玩家赶路小于 3.3 s 就踩下一印，会先停上一声再重敲（源码 `InputPlaySound` 先 `SND_STOP`）。
- **`sky_mech_bell`**：`message="level/bell_impact.wav"`、`health="6"`、`radius="900"`、`spawnflags="48"`、`pitch="100"`（删 `volume`）。
  - 理由：① 官方 `Strongman.BellImpact` = 撞钟/钟击，作为「试炼完成」的收尾钟；② 3.32 s，尾 0.000；③ RMS 0.089，`health=6`（0.053）。
  - 注意：`bell_normal` 与 `bell_impact` 包络形态几乎一样（都是 3.32 s 钟声、MD5 不同），玩家未必分得清 alarm 与 bell；若要求更强区分，bell 改 `ambient/atmosphere/firewerks_burst_01.wav`（4.47 s，礼花炸响，RMS 0.309，health 3→0.093，尾 0.003，主题上「朝圣完成→礼花」）或 `plats/churchbell_end.wav`（5.57 s 大钟，RMS 0.257；但尾 0.11 且起音无击打感，**不推荐**为主选）。

### 4.6 全局约束

- 主推 10 个 wav 与 bridge 的 `klaxon1.wav`/`hydraulic_1.wav` 无重复；五族之间也互不重复（metro 备选 `countdown.wav` 与 outdoor 主推互斥）。
- 全部 `spawnflags="48"`、`pitch="100"`、**删掉 `volume` 键**（或在生成器里注释说明该键在 `CAmbientGeneric::KeyValue` 无分支、无效）。

---

## 5. 改动边界与实施流程

### 5.1 只改 VScript 不够

- `message` / `health` / `spawnflags` / `radius` 都在 VMF 实体上，VBSP 烘焙进 BSP 的 ENTITIES lump；`Precache()` 在 Spawn 时执行。VScript 无法在运行时改这些键值（没有对应输入可改 keyfield；`AddOutput` 到 datamap keyfield 既不保证在 precache 之后生效，也会错过预缓存）。**所以必须改生成器 → 重生成 VMF → 重编 BSP**。
- 五族 VScript 已有 `PlaySound` 触发点（§1.2）。若 R700 只改音频键值、不改信标配色，则**仓库里的 4 个 .nut（`city_gameplay.nut`/`outdoor_gameplay.nut`/`metro_gameplay.nut`/`mechanisms.mjs` 模板）可以完全不动**（脚本字节一致 → 三关逐字节一致约束自动满足；VPK 外层脚本可不动或随打包重写）。可选：仿 R699 在 `OnPostSpawn` 加一行主题留痕日志（如 `theme=city_beacon alarm=perimeter_alarm bell=arena_lights_on`），但那会让脚本 SHA 变化、需同步重打包外层脚本——非必须。
- 若主代理顺带为五族做信标主题配色（像 bridge R699），则同时要改：(a) 生成器 `env_sprite rendercolor` 初始值（4 分量）；(b) 脚本里 4/N 处换色 RGB 常量。**只改脚本会首帧闪旧色**（VMF 初始色仍是旧琥珀；脚本 DISABLED 或缺失时更会一直是旧色），R699 学习线 §4.3 已给同样结论。本线建议：R700 若以「修同源音效缺陷」立项，**先只修音效**，配色另行裁定。

### 5.2 必须改的文件（音效口径，R700 最小集合）

| 族 | 文件 | 行 | 改后 |
|---|---|---|---|
| city/highrise | `repo\tool\lib\urban_supplies.mjs` | 890–895 | alarm `message=ambient/alarms/perimeter_alarm.wav`、`health="5"`、`radius="1000"`、`spawnflags="48"`、`pitch="100"`，删 `volume` |
| city/highrise | 同上 | 896–901 | bell `message=ambient/atmosphere/arena_lights_on_01.wav`、`health="4"`、`radius="800"`、`spawnflags="48"`，删 `volume` |
| island/wheat | `repo\tool\lib\outdoor_supplies.mjs` | 408–413 | alarm `level/countdown.wav`、`health="6"`、`radius="1200"`、`spawnflags="48"`，删 `volume` |
| island/wheat | 同上 | 414–419 | bell `ambient/machines/floodgate_stop1.wav`、`health="3"`、`radius="1000"`、`spawnflags="48"`，删 `volume` |
| metro | `repo\tool\lib\metro.mjs` | 2922–2927 | alarm `ambient/energy/zap1.wav`、`health="3"`、`radius="900"`、`spawnflags="48"`，删 `volume` |
| metro | 同上 | 2928–2933 | bell `level/generator_stop.wav`、`health="4"`、`radius="700"`、`spawnflags="48"`，删 `volume` |
| cruise | `repo\tool\gen_cruise.mjs` | 1264–1269 | alarm `vehicles/boat/boat_horn_1.wav`、`health="2"`、`radius="900"`、`spawnflags="48"`，删 `volume` |
| cruise | 同上 | 1270–1275 | bell `doors/sugarcane_lift_gate_open_01.wav`、`health="4"`、`radius="700"`、`spawnflags="48"`，删 `volume` |
| skyisle | `repo\tool\gen_skyisle.mjs` | 638–643 | alarm `level/bell_normal.wav`、`health="7"`、`radius="1100"`、`spawnflags="48"`，删 `volume` |
| skyisle | 同上 | 644–649 | bell `level/bell_impact.wav`、`health="6"`、`radius="900"`、`spawnflags="48"`，删 `volume` |
| （建议同步）侧车 | `outdoor_supplies.mjs` L486 `beacon` 旁 | — | 建议仿 bridge R699 加 `sfx:{alarm:{message,health,radius,spawnflags},bell:{...}}`，便于静态审计复算；city/metro/cruise/skyisle 的 stats 侧车目前没有 beacon/sfx 对象，可选加 |

### 5.3 生效链路（每次改生成器后）

1. 生成 VMF（`build_type_campaign.ps1` 对应 `-Type island|wheat|highrise|metro|cruise|skyisle`；city/highrise 共用 city 主题路径：`coord2map.mjs` L599 `isCityTheme = !(island||farm||metro||maze)`，L12381–12393 调 `addUrbanHoldoutMechanism`；`build_type_campaign.ps1` L38 `ValidateSet` 只列 `island/wheat/maze/highrise/metro/bridge/cruise/skyisle`，L121 注释「highrise 类型＝city/highrise 共用」）。
2. **重编 BSP**（VBSP/VVIS/VRAD 或复用 build 脚本的 `-Compile`）。实体键值变化会改变 ENTITIES lump 长度（如 `alarm1.wav`→`perimeter_alarm.wav`、`health`/`spawnflags` 位数变化），BSP 字节数与 DCT 位置需要重算。
3. **DCT 回填**：R697 起记录过 VBSP 新 BSP 缺 `stringtable_dictionary.dct`；R699 用 `_r699_work\inject_dct_r699.py` 从同图基线回填（bridge 1,489,495 B）。R700 各战役按 R697/R699 同口径：先对同图基线 BSP 取出 DCT → 追加进新 BSP 的 pakfile（ZIP_STORED，只改 PAKFILE 头）；**未确认**每族现有基线 BSP 是否都带 DCT（R694 记录 cruise 基线无 DCT，保持无 DCT；metro/skyisle 有；city/highrise/island/wheat 见 R696/R697 记录）→ 开工前逐图实测。
4. **NAV 复用判定**：`r499_nav_reuse_decide.mjs` 判 `REUSE_NAV`（只改了 ENTITIES → 几何 lump 差异应为 0，白名单实体差异允许），然后用 `r512_nav_patch_bspsize.mjs` 只改 NAV 头 offset12 `bspSize` 到新 BSP 长度；若判 `REGEN_NAV` 则要重跑 nav_generate（成本高，尽量只动实体）。
5. **重打包 VPK**：只替换变化的 `maps/<图>.bsp` 与 `.nav`（以及若改了脚本则外层 `scripts/vscripts/<脚本>.nut`），其余条目逐字节不变（R699 用 `audit_vpk_diff_r699.mjs` 审计，`update_final_packages_r699.py` 更新 `final_packages/` + `SHA256SUMS.txt` + `README.md`）。
6. **受影响图数量**：city 3 + highrise 3 + island 3 + wheat 3 + metro 3 + cruise 3 + skyisle 3 = **21 图 / 7 套 VPK**（bridge 3 图不动）。建议按族分批（如先 metro/cruise/skyisle 3 套 9 图，再 city/highrise/island/wheat 4 套 12 图），每批做完静态审计 + 至少 1 图/族实机回归。

---

## 6. 验收判据与坑

### 6.1 静态判据（最可靠、必须做）

1. **VMF 与 BSP ENTITIES 双层断言**每个 `<族>_mech_alarm` / `<族>_mech_bell`：
   - `classname=ambient_generic`；`message` 精确等于推荐值（注意 VBSP 不改 value，只按字母序重排 key）；
   - `health` = 推荐值；`radius` = 推荐值；`spawnflags` = `"48"`；`pitch` = `"100"`；**键 `volume` 不存在**；
   - 全实体扫描：不再出现旧 `ambient/alarms/alarm1.wav` 与 `level/timer_bell.wav`（在守点实体上）；不再出现 `spawnflags="0"` 的守点 ambient_generic。
   - 解析入口：R699 的 `_r699_work\audit_r699_static.py`（15,742 B）与 `run_probe_r699.py` L356–362 的 BSP 读写范式；也可用本机 `srctools`（python）读 BSP ENTITIES。
2. **实体齐全性**：13 个 `<族>_mech_*` 点实体（zone/alarm/bell/shake/cmd/beacon(或 seal_0..2)/tpl/maker/script + reward_1..4）与 `vscripts` 指向不变；`weapon_*` 总数、512u 聚集、奖励散布不变（R696/R697/R661/R656 既有审计项全部保持 PASS）。
3. **脚本哈希**：若未改脚本 → 三关/六图源码 SHA 与 R699 基线一致；若改脚本 → 同族多图脚本逐字节一致（`coord2map.mjs` L12810–12838 拷贝 / `mechanisms.mjs` 模板生成均要求三关同字节；R661 探针有「三图 metro_gameplay.nut 哈希一致」校验，`r661_metro_gameplay_probe.py` L248–249）。
4. **BSP pak/DCT**：pakfile 含 DCT（或与基线同为无 DCT）、ZIP 结构正常、非 PAKFILE lump 除 ENTITIES（与因实体长度变化导致的偏移派生 lump）外逐项一致。
5. **VPK 差异审计**：相对 R699 正式包只替换受影响条目，其余逐字节一致，全条目 CRC 通过。
6. **WAV 存在性预检**：对每个推荐 `message`，确认 `left4dead2\sound\<path>` 松散文件存在（本线已实测存在，见 §3）；VPK 里没有 wav 条目，不需改 VPK 里的音频。

### 6.2 运行时判据（能自动化的部分与边界）

- **不能自动验证「听感」**：本线不测、R699 也未做人工听音（`repo\reports\r699_bridge_holdout_theme.md` §8「未实机听音」）。所谓「开图静默、进区响一次、守满响一次、RESET 后再进区可再响」最终只有**人工听**能 100% 证实（**未确认**）。
- 可自动化的替代证据：
  1. **脚本日志时序**（已有）：ACTIVE/DONE/RESET 日志出现顺序与计数（如 city `state=ACTIVE hold=0 waves=0`、`state=DONE hold=`、`state=RESET reason=left_zone`）；这证明 `EntFire("..._mech_alarm","PlaySound",...)` 被正确分支触发；配合静态 `spawnflags=48` 断言，即可逻辑闭环（源码 §2：`m_fActive=false` 时 PlaySound 必走 `SendSound(SND_NOFLAGS)`）。
  2. **console 加载复测**（`_r699_work\run_console_retest_r699.py` 同款）：每族至少 1 图、建议每图，检查 `Missing Hiding Spot=0`、`Corrupt navigation=0`、无 `ERROR`/`Precache` 告警、`script_loaded` 与 `state=IDLE ready=1` 出现。**注意**：console 复测是启动加载级，不证明听感。
  3. **运行时实体键读回（未确认）**：VScript 探针可 `Entities.FindByName(null,"<族>_mech_alarm")` 确认实体存在；但 `m_iszSound`/`m_iHealth`/`m_spawnflags` 均不是网络字段（`NetProps.GetPropInt` 未必能读，R699 只对 `env_sprite` 的 `m_clrRender/m_nBrightness` 验证过可读）。若要用 NetProps 读 `m_spawnflags`，须先实机试探（**未确认**），不要把它写成必过项。最稳的是静态 BSP 解析。
  4. `ent_dump`/`ent_text` 需要 player cmd client（`baseentity.cpp` L5904–5910，R699 学习线 §5.1 已述），由 `point_servercommand` 发出的服务端命令可能静默无输出（**未确认**）。
  5. 人工听音检查单（建议写进 R700 报告边界）：开图 10 s 内不应听见持续警铃/钟声；进区瞬间听见 alarm 一次；守满听见 bell 一次且能自然播完（不「咔」一下截断）；离区 RESET 再进区 alarm 可再次响；cruise 的 1.79 s 船笛与 4.09 s 货闸声不盖过 HUD；skyisle 三印各响一次钟。

### 6.3 坑（R700 必读）

1. **`spawnflags=48` 不是可选优化**：不带 32 → `m_fLooping=true`、非静默 → `m_fActive=true` → 开图循环且 PlaySound 空操作；只改 message 不改 spawnflags = 白改。
2. **`health` 是 0~10 音量，`volume` 无效**：删掉 `volume="0.8"`；不要把 `health` 写成 0~1 小数。
3. **健康值按候选 RMS 定，不要一律 5**：本表 health 是「新候选 RMS × health/10 ≈ 旧口径等效响度或略清楚」反算的（§4 每族理由里有算式）；如主代理想统一成 bridge 的 `health=5`，先按 §3.2 的 RMS 列复核会不会把 `floodgate_stop1`(0.338)、`zap1`(0.331)、`boat_horn_1`(0.486) 拉得过响（5 → 0.169/0.166/0.243，比旧警报 0.118 高 3~6 dB）。
4. **skyisle 同一 alarm 连响 3 次**：靠的是源码 L846–852「非循环不置 m_fActive」；验证时不要把它当「循环」处理（不要加 16 以外的「Start Sound」逻辑，也不要改成 SoundScript 名去播）。
5. **`timer_bell.wav` 在新口径里不再被守点使用**：若断言里还查 `level/timer_bell.wav` 要改成查新 wav；注意 metro 还有 `plats/elevbell1.wav`（电梯铃）不动。
6. **实体名一个都不能改**：`<族>_mech_alarm/bell/zone/shake/cmd/beacon(或 seal_0..2)/tpl/maker/script/reward_1..4`，各战役探针/审计按名查找；字段 `vscripts` 指向不变。
7. **DCT**：新 BSP 缺 `stringtable_dictionary.dct` 是已知坑（R697 记录）；R699 用基线回填（只改 PAKFILE），R700 每图先检查基线是否带 DCT（cruise 基线无 DCT → 保持无 DCT 或按 R699 学习口径处理，**未确认**该保持还是补 —— 以 R694 报告「cruise 基线无 DCT 按实保留」为准）。
8. **NAV `bspSize`**：实体长度变化 → BSP 字节数变化 → 必须用 r512 工具对齐 NAV 头 offset12，否则游戏会 `bsp_size mismatch` 类告警（R699 已走通）。
9. **只改脚本会首帧旧色**（若同时改配色）：VMF 初始 `rendercolor` 必须 4 分量（`"64 192 255 255"` 类），`renderamt="255"`；3 分量会被 VBSP 键序重排清 alpha=0 → 精灵隐身（R691/R692/R699 实机教训）。
10. **metro 另有 3 处同源旧写法**（电梯铃 L2251–2255、门禁提示 L2448–2451 + L2458、以及故意循环的隧道底噪 L1592–1596 不要动）：不在 R700 范围，但审计脚本若全族扫描 `ambient_generic` 会把它们扫出来，断言要按 targetname 前缀（`*_mech_*`）过滤，避免误报或误改。
11. **`outdoor`/`city` 侧车只有 outdoor 有 `beacon` 字段**（L486），city/metro/cruise/skyisle 的 stats 没有 beacon 对象；若要加 `sfx` 侧车对象，别照抄 bridge 的字段名（`bridgeHoldoutMechanism.beacon/sfx`），各战役字段名不同（`urbanHoldoutMechanism` / `outdoorHoldoutMechanism` / `metroMechanicHoldout`（L2985 布尔）/ cruise/skyisle 无对应 stats key — **未确认** cruise/skyisle 是否有侧车统计，本轮未核到）。
12. **R699 的 bridge 只是静态+日志确认「修好」，不是听感确认**：所以 R700 的验收不要引用「R699 已证明有效」，只能说「与 R699 同口径的源码语义 + 静态键值断言一致」。
13. **不启动游戏也能做的检查**：`py -3 tools\measure_wav.py`(复算候选包络) 与 `py -3 tools\vpk_soundscript_scan.py`(复算官方条目)；precaching 告警只有实机 console 才能看到。
14. **隐私**：R700 报告/study 写入仓库前按既有流程复扫本机用户名路径（`本机用户目录`）。

---

## 7. 未确认清单

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| U1 | 五族现网 `spawnflags=0` 在实机是否真的「开图常响 + PlaySound 空操作」 | **未确认**（置信度 8/10，源码+FGD+官方 soundscript） | 本线不启动游戏；R699 亦未听音 |
| U2 | 推荐 10 个 wav 实机 `ambient_generic message` 直接加载是否 0 预缓存告警（含 `car_alarm2.wav` 等未入 soundscript 的备选） | **未确认** | 主推 10 个均有官方 soundscript/soundscape 引用；备选 `car_alarm2.wav` 无引用 |
| U3 | 各族 `health` 值实机响度是否合适（尤 `floodgate_stop1@3`、`boat_horn_1@2`、`bell_normal@7`） | **未确认** | 按 RMS 线性换算；需人工听音调 ±1 |
| U4 | `spawnflags=48` 下 `PlaySound` 连续触发（skyisle 三次、RESET 后重进）实机确实每次出声 | **未确认**（源码置信度 8.5/10） | 源码 L846–852 非循环不置 `m_fActive`、L719–728 每次都 `SND_STOP`+`ToggleSound` |
| U5 | VScript 能否用 `NetProps.GetPropInt` 读 `m_spawnflags`/`m_iHealth`/`m_iszSound` | **未确认** | 非网络字段；不要作为必过项 |
| U6 | 各族基线 BSP 是否带 DCT（metro/skyisle 有、cruise 无，city/highrise/island/wheat 未逐图测） | **部分未确认** | 开工前逐图检查；按 R697/R699 口径回填/保持 |
| U7 | cruise/skyisle 是否有 `.gen.stats.json` 侧车可挂 `sfx` 对象 | **未确认** | 本轮未在 `gen_cruise.mjs`/`gen_skyisle.mjs` 找到 stats 写出段落（生成器只写 VMF/assets/天空盒） |
| U8 | metro 电梯铃/门禁提示（L2251–2255、L2448–2451）是否同样开图循环 | **未确认** | 源码语义推断；不在 R700 范围 |
| U9 | 21 图全量重建后 NAV 是否 21/21 `REUSE_NAV` | **未确认** | 只改 ENTITIES 预期是，但需 r499 实跑判定 |

---

## 8. 信心指数

- 整体：**8 / 10**。
  - 加分项：五族现状（10 个 ambient_generic 行号 + 6 个生成器行 + 5 份脚本行号）逐条本机核对；源码语义（`ambientgeneric.cpp/.h` 行号）本机复核，且本轮新确认「非循环不置 `m_fActive`」；14 个主推/备选候选的时长/RMS/包络/采样率本机实测并存 JSON；官方 soundscript 条目逐条从 VPK 读出；VPK 内无 wav 条目复测。
  - 扣分项：无任何实机听音（U1/U3/U4）、直接 wav 加载的预缓存告警未测（U2）、DCT/侧车现状部分未逐图确认（U6/U7）、21 图 NAV 复用未实跑（U9）。
- 各子项：现状核对 9.5/10；源码语义 9/10；候选文件实测 9/10；官方语义 8.5/10；每族推荐匹配度 7.5/10（主题判定带主观性，备选已全部列出供主代理裁定）；改动边界 8.5/10；验收判据 8/10。

---

## 9. 复核命令

```powershell
# 复算候选 WAV 包络/时长/RMS（只读，写 JSON 到 _r700_study\tools\）
py -3 D:\L4D2_Work\_r700_study\tools\measure_wav.py 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\sound' D:\L4D2_Work\_r700_study\tools\wav_metrics.json
# 复算 VPK 内 soundscript 官方条目
py -3 D:\L4D2_Work\_r700_study\tools\vpk_soundscript_scan.py 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2' perimeter_alarm arena_lights_on_01 countdown floodgate_stop1 generator_stop zap1 boat_horn_1 sugarcane_lift_gate_open bell_normal bell_impact
# 复核源码语义（源码目录只读）
Select-String -Path 'D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\ambientgeneric.cpp' -Pattern 'InputPlaySound|m_fLooping|m_fActive|m_iHealth \* 10|ComputeSoundlevel'
```

- 本线产物：`D:\L4D2_Work\_r700_study\study.md`（本文件）、`D:\L4D2_Work\_r700_study\sources.json`、`D:\L4D2_Work\_r700_study\tools\{measure_wav.py, vpk_soundscript_scan.py, wav_metrics.json, wav_metrics_b.json}`（另有两个临时脚本 `_tmp_names.py`/`_tmp_ext.py` 为本次解析草稿，未删除）。
- 本线未启动游戏、未编译、未改仓库任何文件、未碰主代理锁。
