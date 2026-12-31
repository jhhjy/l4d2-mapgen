# R699 只读学习线：bridge 守点机关「配色 + 音效 + 文案」主题差异化升级依据

- 轮次：R699（只读学习线；不启动游戏、不编译、不改仓库、不碰主代理锁；只读检查 `D:\L4D2_Work\repo`、`D:\L4D2_Work\_r698_work`、`D:\L4D2_Work\l4d2_src\l4d2_src-main`、`D:\SteamLibrary\steamapps\common\Left 4 Dead 2`）
- 日期：2026-12-31
- 输出目录：`D:\L4D2_Work\_r699_study\`（`study.md`、`sources.json`）
- 说明：文内凡标「**未确认**」的条目均未经实机听音/实机截图验证；凡数据均给出来源（文件路径 + 行号/字段或解析方法）。

---

## 0. 核心结论速览（先看这一节）

### 0.1 信标三态配色（最终推荐）

| 状态 | 主题名 | RGB | 16 进制 | packed int32（`r+g*256+b*65536-16777216`） | 相对 city 旧口径的差异 |
|---|---|---|---:|---:|---|
| 待机 IDLE | 检修冷青蓝（冷光检修灯） | **(64, 192, 255)** | `#40C0FF` | **-16320** | 旧 city 为琥珀 (255,160,48) = -13590273 |
| 激活 ACTIVE | 守点警报红 | **(255, 48, 32)** | `#FF3020` | **-14667521** | 旧 city 为 (255,72,48) = -13612801（更饱和、略亮） |
| 完成 DONE | 解锁青绿（冷检修灯 → 解锁青绿） | **(64, 255, 200)** | `#40FFC8` | **-3604672** | 旧 city 为草绿 (96,255,120) = -8847520（色相差 33.6°、RGB 距离 86.2） |

- 对 R698 学习线原提案的修正：原提案待机色 **(64,160,255)**（packed **-24512**）在 R698 白天实拍场景里相对亮天空的 WCAG 对比度只有 **1.03**（几乎等亮度，只靠色度），比旧琥珀的 1.38 还弱；**建议改用 (64,192,255)**（相对亮天空 1.37 ≈ 旧琥珀 1.38，hue 199.8°，饱和度 75%），仍属「检修冷色」蓝系，且与完成青绿拉开 37.1° 色相 / 83.6 RGB 距离。若主代理更偏好原提案，脚本与探针断言须两处一致地改成 -24512。
- 更亮的备选待机色 **(80,220,255)**（packed **-9136**，相对亮天空 1.74）亮度最好，但与完成青绿 (64,255,200) 的色相只差 29.3°，暗云渲染下蓝绿通道差只有 14，不推荐作为首选（见 §2.3）。
- 三组颜色都不是旧 city 三色中的任何一个，且激活红与待机/完成色相相差 >155°，三态两两可分（§2.2）。

### 0.2 音效（最终推荐）

| 用途 | 文件（ambient_generic `message`） | 证据 | 建议 `health`（=音量 0~10） | 建议 `spawnflags` |
|---|---|---|---:|---:|
| 激活警报（进入守点区一次） | **`ambient/alarms/klaxon1.wav`** | 本机 loose 文件存在；游戏自带的 `floodgate_klaxon` soundscript 就是它（vol 0.8 / SNDLVL_100dB）；1.02s 单次气笛，尾段自然衰减到静音 | **5**（若沿用 4 也可，见 §1.4 响度换算） | **48**（=16 START_SILENT + 32 NOT_LOOPING） |
| 完成解锁（守满 16s 一次） | **`ambient/machines/hydraulic_1.wav`** | 本机 loose 文件存在；游戏自带的 **`bridge.gatemechanism`**（「桥闸机构」）用的就是它（vol 1 / SNDLVL_75dB）；4.44s 液压/闸机单次声，尾段衰减 | **5**（或 4；RMS 0.114 偏轻） | **48**（=16+32） |

- **不推荐** `ambient/alarms/train_crossing_bell_loop1.wav` 作单次完成音：文件名即 loop，1.02s 内含两次钟击（包络呈周期起伏），尾段 RMS 0.068 未衰减到 0，单次播放有被截断的「咔哒」风险；若要「道口警铃」主题可改用循环式（spawnflags 不带 32），但会与「完成一次」语义冲突（§1.3）。
- `ambient/alarms/alarm1.wav` 是全段恒定 RMS≈0.29 的循环警铃（游戏 `floodgate_alarmbell_loop` / `Objects.emergency_alarm_loop`），作单次播放会在满音量处被 2.03s 截断；`level/timer_bell.wav`（0.33s 短叮）是 city 已完成态在用的口径。
- **【重要新发现，源码 + FGD + VPK 内 soundscript 三重证据】当前 R698（以及 city/outdoor 口径）写的 `ambient_generic` 是 `spawnflags="0"`**：按 `ambientgeneric.h` 与 `left4dead2.fgd`，0 = 非静默启动 + 循环 → 开图即开始循环播放，且输入 `PlaySound` 的入口 `InputPlaySound` 有 `if (!m_fActive)` 守卫，实体已 active 时 **PlaySound 不生效**。要做「玩家进区才响一次」，**必须 `spawnflags="48"`（16 Start Silent + 32 Is NOT Looped）**。另外 `health` 才是音量（0~10 → `m_dpv.volrun = m_iHealth*10`），VMF 里现有的 `volume="0.8"` 键在 `CAmbientGeneric::KeyValue` 里根本没有分支，会被丢给基类、**无效**（§1.4）。此前 R696/R697/R698 的实机探针只看日志与截图、从未听音验证这一点（**未确认**：实机听感与是否真的一直在响，需 R699 实机核对；置信度 8/10，依据源码）。

### 0.3 文案

- `[R698][BRIDGE]` 日志前缀与所有 `key=value` 断言串 **不得改动**（探针 `run_probe_r698.py` 按子串匹配：`[R698][BRIDGE] script_loaded`、`state=IDLE ready=1`、`[R698][BRIDGE] state=ACTIVE hold=0 waves=0`、`[R698][BRIDGE] wave=1 fired`、`[R698][BRIDGE] wave=2 fired`、`state=RESET reason=left_zone`、`state=DONE hold=`+`waves=2`、`reward_spawn_requested=1 reward_entities=4`+`result=PASS`）。
- 只微调 4 条 `say` 文案中的名词（把 city/户外味的 `bay` / 泛化的 `Maintenance lock` 换成桥面检修闸的 `service gate` / `bridge deck`），全部保持 ASCII、保持 `[BRIDGE] ` 前缀与 `16s`/`8s` 数字；可在 IDLE 日志行**末尾追加** `beacon=64,192,255 beacon_packed=-16320` 之类的新字段（不破坏既有子串）。具体见 §3。

### 0.4 改动边界（一句话）

- **只改 VScript**（4 处 `R698_BridgeBeacon(...)` 颜色常量 + say 文本）：不动 BSP，但要把新 `bridge_gameplay.nut` 重新收进 VPK 的外层条目 `scripts/vscripts/bridge_gameplay.nut`（重打包即可，不用重编）；VMF 里 `env_sprite` 初始 `rendercolor` 仍会是旧琥珀，开图首帧到脚本首次 `R698_BridgeBeacon` 之间会闪旧色（脚本 DISABLED 时更会常亮旧色）。
- **改 VMF 实体**（`env_sprite` 的 `rendercolor`、两个 `ambient_generic` 的 `message/health/spawnflags`、侧车 `colors_rgb`）：必须重生成 VMF → **重编 BSP（VBSP）** → DCT 回填 + NAV `bspSize` 对齐 → 重打包 VPK。因为 VMF 的 `env_sprite rendercolor` 与 `ambient_generic message` 都烘焙在 BSP 的 ENTITIES lump 里。详见 §4。

---

## 1. 音效核实（文件存在性、VPK 归属、听感语义、ambient_generic 语义）

### 1.1 本机 loose 文件实测（`left4dead2\sound\`）

方法：以 `py -3` 只读打开 WAV，解析 RIFF/fmt/data 头 + 下采样计算 RMS/峰均比/10 段包络/过零估算主频（未写游戏目录）。

| 文件（相对 `left4dead2\sound\`） | 存在 | 字节数 | 格式 | 时长 | peak | 全段 RMS | 10 段包络（相对响度） | 听感语义判断（基于包络/特征 + soundscript 条目） |
|---|---:|---:|---|---:|---:|---:|---|---|
| `ambient\alarms\klaxon1.wav` | 是 | 44,944 | PCM 16bit / 22050Hz / 单声道 | 1.02 s | 0.886 | 0.130 | 0.12→0.20→0.21→0.20→0.15→0.08→0.05→0.04→0.03→0.015（快起、尾段自然衰减到静音） | 单次气笛/雾号「呜——」；`floodgate_klaxon`（vol 0.8，SNDLVL_100dB，CHAN_STATIC）与 `PlayerZombie.CullWarn`（SNDLVL_90dB）用它。**单次播放友好** |
| `ambient\machines\hydraulic_1.wav` | 是 | 195,702 | PCM 16bit / 22050Hz / 单声道 | 4.44 s | 0.947 | 0.114 | 0.19→0.13→0.12→0.12→0.10→0.10→0.10→0.10→0.10→0.056（持续机械声，尾段衰减） | 液压泵/闸门机构「嗡—咔」单次；**`bridge.gatemechanism`（vol 1，SNDLVL_75dB）就是桥闸机构音**；另 `Objects.generator_start` 也用它。**完成解锁语义最贴桥** |
| `ambient\alarms\train_crossing_bell_loop1.wav` | 是 | 44,998 | PCM 16bit / 22050Hz / 单声道 | 1.02 s | 0.997 | 0.175 | 0.26→0.10→0.23→0.15→0.07→0.25→0.09→0.22→0.15→0.068（1.02s 内两轮钟击，**循环用**） | 道口警铃循环（`train_crossing_bell`，vol 0.6，SNDLVL_105dB，CHAN_BODY）；尾段 RMS 未归零 → **单次播放会截断** |
| `ambient\alarms\alarm1.wav` | 是 | 89,788 | PCM 16bit / 22050Hz / 单声道 | 2.03 s | 0.881 | 0.294 | 0.29 恒定（全段无衰减，周期性警铃） | 循环警铃（`floodgate_alarmbell_loop` vol 0.4；`Objects.emergency_alarm_loop` SNDLVL_150dB）；单次播放在满音量处硬截断 |
| `level\timer_bell.wav` | 是 | 28,978 | PCM 16bit / 44100Hz / 单声道 | 0.33 s | 1.0 | 0.117 | 0.32→0.15→0.07→0.04→…→0.017（急促衰减） | 短促「叮」，`WAM.TimerBell`（vol 0.5）；city 完成态现用 |

（参考项，仅作比较未推荐：`perimeter_alarm.wav` 197,764B/2.24s/RMS0.205；`floodgate_stop1.wav` 148,112B/3.36s/RMS0.338；`floodgate_move_short1.wav` 209,954B/4.76s/RMS0.320；`wall_move4.wav` 123,010B/2.79s/RMS0.540；`steam_release_2.wav` 212,026B/4.81s/RMS0.072。）

### 1.2 VPK 归属：候选 wav 不在 pak01 VPK 里，全靠 loose 文件

- 只读解析 `left4dead2\pak01_dir.vpk`（3,798,698 B，sig `0x55AA1234`，version 1，tree 3,798,686 B）：VPK v1 布局为 `ext\0 → dir\0 → (filename\0 + 18 字节条目[ crc4/preload2/archive2/offset4/len4/term2=0xFFFF ] + preload)`，共 **22,273 个文件条目**；扩展名分布 `vmt 4645 / vtf 3932 / mdl 3333 / vtx 3302 / vvd 3302 / phy 2498 / res 471 / txt 434 / nuc 182 / ani 121 / pcf 42 / phz 11`，**没有 `wav`、没有 `bsp`，也没有任何 `sound/` 目录条目**。→ 五个候选音效全部来自 `left4dead2\sound\` 下的 loose 文件（因此不受 VPK 条目改动影响，也不需要重新打包它们）。
- 额外确认：`left4dead2_dlc1/dlc2/dlc3` 与 `update` 各自的 `pak01_dir.vpk` 同样没有 `wav`/`bsp` 条目。
- VPK 内还有 L4D2 的 soundscript 文本（`scripts/level_sounds_general.txt`、`scripts/game_sounds_world.txt`、`scripts/game_sounds_infected_special.txt`，均从 VPK chunk 只读读出），其中对候选音的官方设定（条目名/音量/pitch/SNDLVL/channel）：

| soundscript 条目 | 文件 | 行 | volume | pitch | soundlevel | channel | 说明 |
|---|---|---:|---:|---:|---|---|---|
| `floodgate_klaxon` | `level_sounds_general.txt` | 150 | 0.80 | 100 | SNDLVL_100dB | CHAN_STATIC | klaxon1.wav 官方定位：闸门警报 |
| `floodgate_alarmbell_loop` | `level_sounds_general.txt` | 161 | 0.40 | 100 | SNDLVL_100dB | CHAN_STATIC | alarm1.wav = 循环警铃 |
| `train_crossing_bell` | `level_sounds_general.txt` | 286 | 0.60 | 100 | SNDLVL_105dB | CHAN_BODY | train_crossing_bell_loop1.wav = 道口铃循环 |
| `WAM.TimerBell` | `level_sounds_general.txt` | 524 | 0.50 | — | SNDLVL_NORM | CHAN_STATIC | timer_bell.wav = 短提示铃 |
| `bridge.gatemechanism` | `game_sounds_world.txt` | 2181 | 1.00 | PITCH_NORM | SNDLVL_75dB | CHAN_STATIC | **hydraulic_1.wav 官方就是「桥闸机构」** |
| `Objects.generator_start` | `game_sounds_world.txt` | 1425 | 1.00 | 100 | SNDLVL_70dB | CHAN_STATIC | hydraulic_1.wav 另一用途（发电机启动） |
| `Objects.emergency_alarm_loop` | `game_sounds_world.txt` | 1463 | 1.00 | 100 | SNDLVL_150dB | CHAN_STATIC | alarm1.wav = 应急警铃循环 |
| `PlayerZombie.CullWarn` | `game_sounds_infected_special.txt` | 2244 | 1.00 | 100 | SNDLVL_90dB | CHAN_STATIC | klaxon1.wav 也被特感剔除提示借用（轻微语义重叠，不构成风险） |

### 1.3 选择结论与风险

1. **激活警报音：`ambient/alarms/klaxon1.wav`**
   - 理由：① 1.02s 单次、首段快起后自然衰减到静音（尾 10% RMS 0.015），`PlaySound` 单次播放不会出现硬截断；② 官方 `floodgate_klaxon` 定位就是「闸门/水门警报」，比 city 的循环警铃 `alarm1.wav` 更像「检修闸拉响」；③ 语义上会响一声就停，与「玩家进区触发一次」吻合。
   - 风险：① 名字带 `klaxon` 容易误以为「很响」——实测全段 RMS 0.130，反而比 `alarm1.wav` 的 0.294 轻约 7.1 dB（20·log10(0.294/0.130)≈7.1dB），若沿用 `health="4"`（40%）会比 city 的警报明显小声，**建议 health=5（50%）**，不要拉到 8–10（SNDLVL 由 radius 计算，会盖过枪声）；② 也被 `PlayerZombie.CullWarn` 用作特感警告音，玩家可能记得这个音，但不影响功能；③ 因为它是单次非循环，如 R699 改 `spawnflags=48` 后每次进区只响一次（离区 RESET 后再次进区会重新响，符合语义）。
2. **完成解锁音：`ambient/machines/hydraulic_1.wav`**
   - 理由：① 官方条目名 `bridge.gatemechanism` 直译就是「桥闸机构」，在 bridge 主题里是最贴主题的「解锁/开闸」声；② 4.44s 单次机械声、尾段衰减（尾 RMS 0.056），适合 `PlaySound` 单次；③ 与激活音一个「鸣笛」一个「开闸」，音色区分度大；④ 与 city 完成音 `timer_bell.wav`（0.33s 叮）完全不同，达到主题差异化目标。
   - 风险：① 时长 4.44s，比 `timer_bell` 长很多：DONE 后 0.8s 会写 `result=PASS` 验证日志、探针随后会拍奖励帧——只是声音还在响，不影响逻辑与截图；② 全段 RMS 0.114 偏轻（官方 `bridge.gatemechanism` vol 1.0），`health="4"`（40%）时可能偏闷，**建议 health=5**（50%）或按实机听感调回 4；③ 如果玩家在 4.44s 内再一次触发别的事件，这个音仍在播（只发一次 DONE，不会再触发，无冲突）。
3. **不推荐** `train_crossing_bell_loop1.wav` 作完成音：它是循环样本（1.02s 内两击，尾部未衰减到 0），单次播完会「啪」一下截断；若主代理特别想要「道口钟」音色，只能做成循环（spawnflags 不带 32、`PlaySound` 后需 `StopSound`），会引入新状态机逻辑，不建议为 R699 引入。`alarm1.wav`、`timer_bell.wav` 保持给 city/outdoor 旧口径，不动。

### 1.4 ambient_generic 语义（源码 + FGD 双证据，直接影响 R699 怎么改）

证据 1：本机源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\ambientgeneric.cpp` / `ambientgeneric.h`（源码树含 `terror` 目录，为 L4D2 分支代码）。证据 2：本机游戏 `bin\left4dead2.fgd`（第 929 行起 `ambient_generic` 定义）。

| 键 / 输入 | 语义（源码位置） | 现状（make_bridge_alone.py L964–971） | 结论 |
|---|---|---|---|
| `message` | `DEFINE_KEYFIELD(m_iszSound, FIELD_SOUNDNAME, "message")`（cpp L93）；FGD：`message(sound)` "Name of the GameSound entry ... Also supports direct .wav filenames" | `ambient/alarms/alarm1.wav`、`level/timer_bell.wav` | 直接填 wav 相对路径合法；R699 改填新两个 wav 即可 |
| `health` | `InitModulationParms()`：`m_dpv.volrun = m_iHealth * 10`（cpp L641–643）；FGD：`health(integer) : "Volume" : 10 : "Sound volume, expressed as a range from 0 to 10, where 10 is the loudest."` | alarm `health="4"`（=40%）、bell `health="3"`（=30%） | **health 就是音量 0~10**，不是音效编号；R699 建议两件都设 `health="5"` |
| `volume` | `CAmbientGeneric::KeyValue`（cpp L873–1023）**没有** `volume` 分支，会落到 `BaseClass::KeyValue`（基类无此键，等于无效） | 写成 `volume="0.8"` | **无效键**，可删可留（留着也不起作用），不要指望它调音量 |
| `spawnflags` | `ambientgeneric.h` L61–63：`EVERYWHERE=1`、`START_SILENT=16`、`NOT_LOOPING=32`；FGD（base.fgd L929 起）同值：`1: "Play everywhere" : 0`、`16:"Start Silent": 1`、`32:"Is NOT Looped": 1` | 写成 `"0"` → 非静默 + 循环：`Precache()` 里 `if (!START_SILENT) if (m_fLooping) m_fActive = true;`（cpp L315–320）→ `Activate()` 立即 `SendSound(SND_SPAWNING…)`（cpp L359–381）→ **开图就开始循环响** | **必须改 `spawnflags="48"`（16+32）**：开图静默、单次不循环 |
| 输入 `PlaySound` | `InputPlaySound()`：`if (!m_fActive) { SendSound(SND_STOP); ToggleSound(); }`（cpp L719–728）；`ToggleSound()` 非循环分支：`SendSound(SND_STOP); InitModulationParms(); SendSound(SND_NOFLAGS);`（cpp L843–866） | VScript `EntFire("bridge_mech_alarm","PlaySound","",0,null)` / `bridge_mech_bell` 同 | 用 48 后 `m_fActive=false`，PlaySound 每次都能正常单次出声；若继续用 0，实体开图即 active，**PlaySound 是空操作** |
| `radius` | `ComputeSoundlevel(radius, playEverywhere)`：`soundlevel = 40 + 20*log10(radius/36)`（cpp L32–46，REFERENCE_dB_DISTANCE=36）；`ComputeMaxAudibleDistance` 反推可听半径 | alarm `radius=1200`→约 70dB；bell `radius=1000`→约 69dB | 保留或略收（klaxon 1200 / hydraulic 1000–1200 均可）；不必设 1（Play Everywhere） |
| `pitch` | `pitch` = pitchrun 0–255（100=原调）（cpp L884–890） | 100 | 保持 100 |
| `preset / fadein / volstart …` | 同文件有支持；本机关不使用 | 未写 | 不写，保持默认（vol 由 health 决定） |

> 说明与影响：`spawnflags=0` 这个口径是 R696（city，`urban_supplies.mjs` L890–901）、R697（outdoor，`outdoor_supplies.mjs` L411–417）、R698（bridge，`make_bridge_alone.py` L964–971）三处一致写入的。**R699 若顺手把 bridge 两件改 48，等于修掉一个此前没被实机听音复核过的缺陷**；city/outdoor 是否同步修由主代理裁定（不在本学习线范围，只报告）。**未确认**：`spawnflags=48` 实机听感、以及 `spawnflags=0` 时是否真的开图就响（无实机听音；源码+FGD 置信度 8/10；实机核对方法见 §5.2：`ent_dump` 或听音；最稳的是 `ent_dump`/`find_ent_index` 不依赖听）。

---

## 2. 配色：白天灰蓝雾景下的辨识度评估与最终建议

### 2.1 R698 实拍帧实测背景色（只读采样 `_r698_work\shots\`）

用 PIL 采样 R698 探针 1280×720 截图像素：

| 采样点 | `bridge_c1_hold1.png` | `bridge_c3_hold1.png` | `bridge_c1_beacon_up.png` | 用途 |
|---|---|---|---|---|
| 上方天空 (640,60)/(900,120) | (144,158,163)/(140,157,163) | (123,139,145)/(137,154,159) | (76,87,92)（信标背后暗云） | 天空亮部基调：**低饱和蓝灰** |
| 近地平线雾 (150~200,300~320) | (174,167,149) | (172,163,145) | — | 天际暖灰雾（fogcolor 180 190 200 经曝光偏暖） |
| 桥面暗部 (640,660) | (68,55,40) | (69,66,65) | — | 甲板：暗暖灰棕 |
| 信标（完成态绿 96,255,120）中心 | — | — | **(153,255,182)**，周围 (144,246,172)→(105,159,129) 光晕 | 加法混合（rendermode 5）实际渲染：核心 R/G/B 被抬亮，外围是色晕 |

结论：白天场景有三类背景——亮蓝灰天空 (~(140,157,163))、暖灰雾 (~(174,167,149))、暗云 (~(76,87,92))。像素采样没有拍到 R698 的待机琥珀帧或激活红帧特写（R698 只拍了 `beacon_up` 的完成绿），所以对旧琥珀只能做计算对比，不能做像素实测（**未确认**项）。

### 2.2 候选色计算对比（WCAG 相对亮度 / 对比度 / HSV）

| 候选 | RGB | packed | HSV (H,S,V) | 相对亮度 L | 对比：亮天空 | 暖雾 | 暗云 | 桥面 |
|---|---|---:|---|---:|---:|---:|---:|---:|
| **待机首选** | (64,192,255) | **-16320** | 199.8°, 74.9%, 100% | 0.460 | **1.37** | 1.16 | 3.61 | 5.65 |
| 待机备选（更亮） | (80,220,255) | -9136 | 192.0°, 68.6%, 100% | 0.601 | 1.74 | 1.49 | 4.61 | 7.21 |
| R698 原提案 | (64,160,255) | -24512 | 209.8°, 74.9%, 100% | 0.335 | **1.03** | 1.14 | 2.72 | 4.26 |
| 旧 city 琥珀 | (255,160,48) | -13590273 | 32.5°, 81.2%, 100% | 0.466 | 1.38 | 1.18 | 3.65 | 5.72 |
| **激活首选** | (255,48,32) | **-14667521** | 4.3°, 87.5%, 100% | 0.235 | 1.31 | 1.54 | 2.02 | 3.15 |
| 旧 city 激活 | (255,72,48) | -13612801 | 7.0°, 81.2%, 100% | 0.261 | 1.20 | 1.41 | 2.20 | 3.44 |
| **完成首选** | (64,255,200) | **-3604672** | 162.7°, 74.9%, 100% | 0.768 | 2.19 | 1.87 | 5.79 | 9.06 |
| 旧 city 完成 | (96,255,120) | -8847520 | 129.1°, 62.4%, 100% | 0.754 | 2.15 | 1.83 | 5.69 | 8.90 |

两两可分性（最终推荐三色）：
- 待机 (64,192,255) vs 激活 (255,48,32)：RGB 距离 327.0，色相差 164.5°；
- 待机 (64,192,255) vs 完成 (64,255,200)：RGB 距离 83.6，色相差 37.1°；
- 激活 (255,48,32) vs 完成 (64,255,200)：RGB 距离 328.0，色相差 158.4°；
- 完成 (64,255,200) vs city 绿 (96,255,120)：RGB 距离 86.2，色相差 33.6°（「青绿 aqua」≠「草绿」）；
- 若改用待机备选 (80,220,255)：与完成 (64,255,200) 颜色缩到 RGB 67.1 / 色相差 29.3°（变差）；若沿用原提案 (64,160,255)：与完成 RGB 109.8 / 色相差 47.1°（更分得开但白天亮度差）。

### 2.3 加法混合（rendermode 5）模拟——为什么不能用「最亮的冷色」

以「渲染像素 = min(255, 背景 + k·color)」近似 additive 精灵（k=0.35 为光晕边，k=0.7 为光核；参考实测绿信标 k≈0.66~0.7），最终三色在四类背景下的结果：

| 背景 | k | 待机渲染 | 激活渲染 | 完成渲染 | 待-激 Δ | 待-完 Δ | 激-完 Δ | 待机 B−G | 完成 G−B |
|---|---:|---|---|---|---:|---:|---:|---:|---:|
| 亮天空 (140,157,163) | 0.35 | (162,224,252) | (229,174,174) | (162,246,233) | 114 | 29 | 115 | 28 | 13 |
| 亮天空 | 0.70 | (185,255,255) | (255,191,185) | (185,255,255) | 118 | **0** | 118 | 0 | 0 |
| 暖天际雾 (174,167,149) | 0.35 | (196,234,238) | (255,184,160) | (196,255,219) | 110 | 28 | 110 | 4 | 36 |
| 暖天际雾 | 0.70 | (219,255,255) | (255,201,171) | (219,255,255) | 106 | **0** | 106 | 0 | 0 |
| 暗云 (76,87,92) | 0.35 | (98,154,181) | (165,104,103) | (98,176,162) | 114 | 29 | 115 | 27 | 14 |
| 暗云 | 0.70 | (121,221,255) | (254,121,114) | (121,255,232) | 218 | 41 | 223 | 34 | 23 |
| 桥面 (65,55,43) | 0.70 | (110,189,222) | (244,89,65) | (110,234,183) | 229 | 60 | 230 | 33 | 51 |

读法：
1. 在**亮天空/暖雾的过曝光核（k≥0.7）**上，待机冷蓝与完成青绿都会把 G、B 推到 255，渲染成同样的 (185,255,255)——**光核本身分不出待机与完成**，这是任何「冷蓝待机 + 青绿完成」方案都会有的物理限制（RGB 都 255 了）。不过真实可读性来自**外围光晕 + HUD 文本 + 音效**三条冗余（R692 学习线已有同样结论）。
2. 因此待机色要选**光晕边（k≈0.35）与中段**就明显偏蓝、且亮度不低于旧琥珀的：**(64,192,255)**（对比亮天空 1.37，饱和度 75%，B−G 在暗云/桥面上 27~34）；不要选 (80,220,255)（B−G 仅 14，太接近青白/青绿），也不要用 (64,160,255)（亮度与天空相同，1.03）。
3. 激活红在亮天空/暖雾 k=0.7 下渲染成 (255,191,185)/(255,201,171) —— 桃红粉白核心 + 红晕，与蓝/绿差 106~118，清晰无误。

### 2.4 最终建议（写进实现与探针断言的值）

| 状态 | RGB | packed int32 | VMF `env_sprite rendercolor` 初始值（必须 4 分量） | 脚本调用 |
|---|---|---:|---|---|
| IDLE（待机） | (64,192,255) | **-16320** | `"64 192 255 255"` | `R698_BridgeBeacon(64, 192, 255);` |
| ACTIVE（激活/守点/复位回待机） | (255,48,32) | **-14667521** | （运行时由脚本写） | `R698_BridgeBeacon(255, 48, 32);` |
| DONE（完成） | (64,255,200) | **-3604672** | （运行时由脚本写） | `R698_BridgeBeacon(64, 255, 200);` |

- 若主代理裁定沿用 R698 原提案待机色：IDLE=(64,160,255)=-24512（VMF `"64 160 255 255"`），其余两色不变；若采用高亮备选：IDLE=(80,220,255)=-9136（VMF `"80 220 255 255"`）。**三处（生成器 VMF `rendercolor` / 侧车 `colors_rgb` / 脚本 4 处颜色调用）与探针断言必须完全一致**。
- 亮度与对比度都在 R698 实拍背景上计算，非实机配色截图结论（**未确认**：R699 实机截图验收，见 §5.1）。

---

## 3. 文案：现有 HUD 文案与日志前缀是否要改

### 3.1 现状（`repo\tool\vscripts\bridge_gameplay.nut`）

| 行 | 类型 | 现有文本 |
|---:|---|---|
| 196–197 | 日志 | `printl("[R698][BRIDGE] state=IDLE ready=1 center=…, hold=…, base_reward=…")` |
| 243 | HUD say | `[BRIDGE] Maintenance lock armed! Hold the deck for 16s for the emergency cache.` |
| 244 | 日志 | `printl("[R698][BRIDGE] state=ACTIVE hold=0 waves=0")` |
| 269 | HUD say | `[BRIDGE] Lock signal lost. Bay resets in 8s - return to retry.` |
| 270 | 日志 | `printl("[R698][BRIDGE] state=RESET reason=left_zone resets=…")` |
| 281 | HUD say | `[BRIDGE] Horde on the deck! Stay inside the maintenance bay.` |
| 282 | 日志 | `printl("[R698][BRIDGE] wave=1 fired hold=…")` |
| 290 | 日志 | `printl("[R698][BRIDGE] wave=2 fired hold=…")` |
| 301 | HUD say | `[BRIDGE] Lockdown cleared! Emergency cache unlocked.` |
| 303 | 日志 | `printl("[R698][BRIDGE] state=DONE hold=… waves=…")` |

探针匹配串（`_r698_work\run_probe_r698.py` L459–474）仅匹配日志，不匹配 HUD 文本：`script_loaded`、`state=IDLE ready=1`、`state=ACTIVE hold=0 waves=0`（计数 ≥2）、`wave=1 fired`（≥2）、`wave=2 fired`（≥1）、`state=RESET reason=left_zone`、`state=DONE hold=`（计数=1 且含 `waves=2`）、`reward_spawn_requested=1 reward_entities=4`、`result=PASS`。

### 3.2 建议（微调，不破坏匹配）

原则：`[R698][BRIDGE]` 前缀与所有 `key=value` 串**一字不动**；只把 HUD 文案里偏 city/泛化的 `bay`、`Maintenance lock` 换成更贴「桥面检修闸」的桥词；保持 ASCII 与 `16s`/`8s` 数字。

| 行 | 建议改后 |
|---:|---|
| 243 | `[BRIDGE] Deck service gate armed! Hold the bridge deck for 16s for the emergency cache.` |
| 269 | `[BRIDGE] Gate signal lost. Service gate resets in 8s - return to retry.` |
| 281 | `[BRIDGE] Horde on the bridge! Stay inside the service gate zone.` |
| 301 | `[BRIDGE] Service gate released! Emergency cache unlocked.`（`unlocked` 与 city 文案同词保留，只换主语） |

- 不推荐改日志前缀（改成 `[R699]` 会打断全部既有断言）；若想给 R699 留痕：在 197 行末尾追加新字段，如 `… base_reward=" + … + " beacon=64,192,255 packed=-16320"`（追加在行尾，不改变前面子串），或在 `OnPostSpawn` 的 `script_loaded` 之后**新增**一行 `printl("[R698][BRIDGE] theme=bridge_gate beacon_idle=64,192,255 beacon_active=255,48,32 beacon_done=64,255,200 alarm=klaxon1 bell=hydraulic_1")`（注意探针只数 `script_loaded` 出现次数，新增独立行不冲突；不过若 R699 探针也断言 `script_loaded` 只出现 1 次，**不要**在新行里重复 `script_loaded` 这串）。
- 如果 R699 决定改日志（例如追加 `beacon_packed=` 用于自动化读回），以「既有子串仍是原行连续子串」为前提即可。

---

## 4. 改动清单（只读定位，精确到文件与位置）

### 4.1 必改（bridge 主题落地）

| # | 文件 | 位置 | 现状 | R699 改为 | 是否需重编 BSP |
|---:|---|---|---|---|---|
| 1 | `repo\tool\make_bridge_alone.py` | L128–155（R698 常量区末尾） | 仅 `R698_*` 常量 | 追加 `R699_*` 常量（3 组 RGB + packed + 两个 wav + health + spawnflags=48），全中文注释 | 否（常量本身） |
| 2 | 同上 | L964–967 `ambient_generic` `bridge_mech_alarm` | `message="ambient/alarms/alarm1.wav"`, `health="4"`, `radius="1200"`, `spawnflags="0"`, `pitch="100"`, `volume="0.8"` | `message="ambient/alarms/klaxon1.wav"`, `health="5"`, `spawnflags="48"`, 删除或保留无效 `volume`（建议删并注释原因），`radius="1200"` | **是**（message/health/spawnflags 在 BSP ENTITIES） |
| 3 | 同上 | L968–971 `ambient_generic` `bridge_mech_bell` | `message="level/timer_bell.wav"`, `health="3"`, `radius="1000"`, `spawnflags="0"` | `message="ambient/machines/hydraulic_1.wav"`, `health="5"`, `spawnflags="48"`, `radius="1000"`（或 1200） | **是** |
| 4 | 同上 | L978–982 `env_sprite` `bridge_mech_beacon` | `rendercolor="255 160 48 255"` | `rendercolor="64 192 255 255"`（**必须 4 分量**），注释同步改「待机冷青蓝/红/青绿」 | **是**（初始 rendercolor 在 BSP ENTITIES） |
| 5 | 同上 | L977 注释 | 「信标灯：琥珀=待机，红=守点，绿=完成」 | 改成新的三态色名 | 否 |
| 6 | 同上 | L1001–1003 侧车 `beacon` | `colors_rgb: [[255,160,48],[255,72,48],[96,255,120]]`, `model`, `scale`, `z_offset` | 换成新三色 + 建议补 `packed_int32: [-16320, -14667521, -3604672]`、`alarm: {message, health, spawnflags}`、`bell: {...}` 便于审计复算 | 否（侧车 JSON） |
| 7 | `repo\tool\vscripts\bridge_gameplay.nut` | L76 注释、L196、L240、L268、L300 | 4 处 `R698_BridgeBeacon(255, 160, 48 / 255, 72, 48 / 96, 255, 120)` | L196 待机→`(64, 192, 255)`；L240 激活→`(255, 48, 32)`；L268 RESET→`(64, 192, 255)`；L300 完成→`(64, 255, 200)`；注释同步 | **否**（脚本是 VPK 外层条目，重打包即生效） |
| 8 | 同上 | L243、L269、L281、L301 | 4 条 `R698_BridgeSay(...)` | 按 §3.2 微调（ASCII、不动日志） | 否 |
| 9 | 同上（可选） | L197 末尾 / L165 后 | 无主题留痕 | 在 IDLE 日志行尾追加 `beacon=<r>,<g>,<b> packed=<int>`，或 OnPostSpawn 后新增一行主题日志 | 否 |

### 4.2 静态审计/报告脚本里硬编码的旧配色（R699 复用前需同步）

| 文件 | 行 | 内容 | 处理建议 |
|---|---:|---|---|
| `D:\L4D2_Work\_r698_work\audit_r698_static.py` | 131–132 | 断言 `env_sprite model=light_glow03.vmt, rendermode=5, rendercolor="255 160 48 255", renderamt=255` | 复制为 `_r699_work\audit_r699_static.py` 并改新值（并断言两个 ambient_generic 的 message/health/spawnflags），不要原地改 R698 历史审计 |
| `D:\L4D2_Work\_r698_work\make_r698_report.py` | 146 | 报告文本写死「琥珀(255,160,48)→激活红(255,72,48)→完成绿(96,255,120)」 | 历史报告脚本，不改；R699 新建自己的报告脚本 |
| `D:\L4D2_Work\_r698_work\out_r698\bridge\bridge_c{1,2,3}.vmf` / `.vmf.bak*` / `*.assets\scripts\vscripts\bridge_gameplay.nut` | 24414/24434/24490（c1）等 | 旧生成产物与内嵌脚本 | R699 重新生成到新 out 目录（如 `out_r699\bridge`）不覆盖 R698 产物，或按主代理流程归档后再生成 |
| `repo\reports\r698_*.md`、`repo\reports\r698_study_*.md/json`、`_r698_work\update_state_queue_r698.py` | — | 历史报告写旧三色/旧音效 | 历史归档，不改 |
| `repo\tool\lib\urban_supplies.mjs` L890–901/916–921（city）、`outdoor_supplies.mjs` L411–417/486（outdoor）、`metro_gameplay.nut`/`city_gameplay.nut`/`outdoor_gameplay.nut`/`mechanisms.mjs` 各处琥珀/红/绿 | — | 其它类型仍用旧口径 | **不改**（本线只报告；若主代理决定 city/outdoor 也补 spawnflags，另行裁定） |

### 4.3 改动边界：「只改 VScript 不改 BSP」vs「改 VMF 实体需重编 BSP」

| 改动内容 | 所在位置 | 生效链路 | 是否重编 BSP | 是否重打 VPK |
|---|---|---|---|---|
| 4 处 `R698_BridgeBeacon(...)` RGB、4 条 say 文案、追加日志字段 | `bridge_gameplay.nut`（仓库源码）→ 生成时复制进 `<name>.assets\scripts\vscripts\bridge_gameplay.nut`（L1291–1298）→ VPK 外层条目 `scripts/vscripts/bridge_gameplay.nut`（R698 正式包 28 条之一） | VPK 外层条目 + 探针可临时用 loose `left4dead2\scripts\vscripts\bridge_gameplay.nut` 覆盖（R698 `run_probe_r698.py` L345–347、L371–372 即如此） | 否 | 是（重打包；`build_type_campaign.ps1 -Type bridge -Name bridge -OutDir …\out_r699\bridge -ReuseArtifacts -Package -Force` 类命令，三关 staging 复用） |
| `env_sprite rendercolor` 初始值（VMF→BSP ENTITIES lump） | `make_bridge_alone.py` L978–982 → VMF 实体（c1: 24482–24502 段，`rendercolor` 在 24490）→ VBSP 写入 BSP ENTITIES | 必须重生成 VMF + 重编 BSP | **是** | 是 |
| `ambient_generic message/health/spawnflags`（VMF→BSP ENTITIES） | `make_bridge_alone.py` L964–971 → VMF 实体（c1: 24409–24428、24429–24448）→ BSP ENTITIES | 同上 | **是** | 是 |
| 侧车 `bridgeHoldoutMechanism` | `make_bridge_alone.py` L992–1020、L1323–1324 → `*.gen.stats.json` | 仅生成期审计数据 | 否 | 否 |

补充提醒（按 R698 已实机口径）：只加点实体/改键值不改世界刷体 → NAV 复用只需补 `bspSize`（`r512_nav_patch_bspsize.mjs`），新 BSP 需回填 DCT（`inject_dct_r698.py` 同口径），VBSP 实体 key 按字母序排序。**只改 VScript 不改 VMF 的副作用**：`env_sprite` 开图到脚本首帧设色之间仍显示 VMF 旧琥珀（c1 实测首帧至 `state=IDLE` 大约 1 个 think 周期 ~0.2s 内，但若脚本加载失败/DISABLED 会一直旧色），所以**推荐 VMF 初始 rendercolor 与脚本待机色同步改为新冷色**（也就是走「重编 BSP」路线，一次做齐）。

---

## 5. 验收与坑

### 5.1 R699 实机验证要点（三态 + 音效 + 截图）

1. **三态 `m_clrRender` 打包值断言**（探针 NUT 里 `NetProps.GetPropInt(beacon, "m_clrRender")` + `NetProps.GetPropInt(beacon, "m_nBrightness")`，`bridge_mech_beacon`）：
   - IDLE：进入守点区**之前**采样（例如地图加载后 8s 内、`TELE_IN_1` 之前）→ 期望 `-16320`（0xFFC0FF40：B=255,G=192,R=64,A=255）、`m_nBrightness=255`；
   - ACTIVE：`state=ACTIVE hold=0 waves=0` 后 → 期望 `-14667521`（0xFF2030FF：B=32,G=48,R=255）；
   - RESET 后：回到待机值 `-16320`；
   - DONE：`state=DONE` 后（如 0.8s verify 前后）→ 期望 `-3604672`（0xFFC8FF40：B=200,G=255,R=64）。
   - 断言写成「读回值 ∈ {期望值}」并打印 `clr=%d br=%d`，失败也打印，不要只用脚本文本推断。
2. **音效实体读回**：
   - 静态（最可靠）：用 srctools 解析新 BSP ENTITIES（`run_probe_r698.py` L356–362 已有 BSP 读写范式，或直接读 VMF），断言 `bridge_mech_alarm` 的 `message="ambient/alarms/klaxon1.wav"`、`health="5"`、`spawnflags="48"`、`radius="1200"`、`pitch="100"`；`bridge_mech_bell` 的 `message="ambient/machines/hydraulic_1.wav"`、`health="5"`、`spawnflags="48"`、`radius="1000"`。
   - 运行时（可选，有坑）：L4D2 有 `ent_dump <name>`（`baseentity.cpp` L5904–5978）可打印 Datadesc 键（`message` 是 `DEFINE_KEYFIELD`，会出现在输出里）；但 `CC_Ent_Dump` 开头 `CBasePlayer *pPlayer = ToBasePlayer(UTIL_GetCommandClient()); if (!pPlayer) return;`——由 VScript `point_servercommand`/`SendToConsole` 发出的命令可能拿不到 player client 而**静默无输出**，所以以静态解析为准，`ent_dump` 只作 best-effort（**未确认**能否打印）。
   - 听感（需人工）：按键控/探针跑到 ACTIVE、DONE 时各听一次；核对：开图静默（没有持续的报警旋律）→ 进区响一次气笛（约 1s）→ 守满响一声液压闸机（约 4.4s）→ 离区 RESET 后再进区气笛可再次响。
3. **日志断言（沿用 R698 全部既有子串，不放松）**：`[R698][BRIDGE] script_loaded`、`state=IDLE ready=1`、`state=ACTIVE hold=0 waves=0`≥2、`wave=1 fired`≥2、`wave=2 fired`≥1、`state=RESET reason=left_zone`、`state=DONE hold=` 一次且 `waves=2`、`reward_spawn_requested=1 reward_entities=4`、`result=PASS`、无 `SCRIPT ERROR`/`AN ERROR HAS OCCURED`/`FATAL ERROR`。
4. **截图帧（每图 5 帧，比 R698 多一帧待机信标）**：
   - `idle_beacon`（**R698 缺失，必须新增**）：进区前把视角对准信标（`AimBeacon` 同款逻辑，或固定 setang 朝向锚点上方 160u 处），拍待机冷青蓝；夜间不适用——三关都是白天，所以就是在 R698 白天光线下拍。
   - `hold1`：ACTIVE 后 1.6s（红信标 + HUD 提示）——R698 的 `hold1` 帧里信标未进画面，R699 最好给一张能同时看到信标红与 HUD 的帧（可在 hold1 时 `AimBeacon`）。
   - `hold2`：第二波后（10s）。
   - `done`：奖励俯拍 4 件 + HUD「Service gate released…」。
   - `beacon_up`：完成态仰视信标（青绿）。
   - 探针取景沿用 R698 经验：c2 信标在锚点上方 z=196，正上方 z=330 有上层桁架走道 → 从锚点东/西 350–450u 平视略抬拍；**实拍取景禁用 setpos**（用户偏好：leaf 空洞会全黑），用 `SetOrigin`/noclip 方式；R698 `beacon_up` 帧用的是仰视 `setang`，可复用。
5. **如何区分待机蓝与完成青绿（像素采样判据）**：
   - 采样策略：信标光核可能过曝（§2.3 显示亮天空 k≥0.7 待机与完成都 (185,255,255)），**不要只取正中心 1 像素**；取中心 40~120px 环带（光晕边）的均值 + 通道差。
   - 判据（参考 §2.3 模拟值）：待机蓝 → `B ≥ 240 且 B − G ≥ 15`（暗云/桥面边带 B−G 27~34，亮天空边带 28）；完成青绿 → `G ≥ 240 且 G − B ≥ 10`（实测 R698 绿帧中心 G−B=73；模拟暗云 k=0.7 G−B=23）；激活红 → `R ≥ 200 且 R − max(G,B) ≥ 30`（模拟 (229,174,174)~(254,121,114)）。若整帧都过曝，退回比较「最亮像素周边 30px 环带」的通道差。
   - 同时把三帧的 HUD 文案也纳入截图证据（待机无 HUD、激活有 armed 提示、完成有 released 提示），做到颜色不是唯一通道。

### 5.2 已知坑（R699 必读）

1. **VBSP 实体 key 字母序 + 3 分量 rendercolor → alpha=0**：VBSP 写 ENTITIES 时按字母序排 key，`renderamt` 排在 `rendercolor` 前；若 `rendercolor` 只写 3 个数（如 `"64 192 255"`），解析后第 4 个分量缺失 = alpha 0 → 精灵完全隐身。**必须写 4 分量 `"64 192 255 255"`**，且 `renderamt="255"`（R692/R698 已实机口径）。
2. **`health` 是音量（0~10），`volume` 键无效**：`m_dpv.volrun = m_iHealth*10`（ambientgeneric.cpp L641），FGD 也写 "Volume 0-10"。不要照搬旧代码 `health="4"/"3" + volume="0.8"` 以为有 0.8 音量。
3. **`spawnflags=0` 的旧口径坑**：开图即循环播放（`Precache` 设 `m_fActive=true` → `Activate` 发 SND_SPAWNING），且 `PlaySound` 因 `if (!m_fActive)` 变成空操作。单次触发必须 `spawnflags="48"`（16 START_SILENT + 32 NOT_LOOPING）。如果 R699 只改 message 不改 spawnflags，**激活/完成音大概率根本不按预期响**（或开图一直在响）；改之前先实机核对一下旧包是否真的开图就有警铃声（结果不论是哪种，48 都是正确写法）。
4. **klaxon 不是「更响」而是更轻**：klaxon1 RMS 0.130 vs alarm1 0.294（轻 ~7.1dB）；`health=4` 可能偏轻，`health=5` 是建议；别拉 8–10（SNDLVL 随 radius 1200 → 约 70dB 起，叠加尸潮枪声会吵）。hydraulic_1 RMS 0.114 同样偏轻，`health=5`。
5. **完成音时长 4.44s**：`hydraulic_1` 比 `timer_bell`(0.33s) 长得多；DONE 后 0.8s 的 `result=PASS` 验证与探针取帧不要等它播完（4.44s 内玩家/探针已经在动，不影响逻辑；若探针脚本等待 4.5s 再截 `beacon_up` 反而会多等）。
6. **`train_crossing_bell_loop1` 是 loop**：尾段未归零（0.068），单次播会截断；不用于 DONE。`alarm1` 也是循环样本。
7. **不要改 probe 匹配串**：`[R698][BRIDGE]`、`state=IDLE ready=1`、`state=ACTIVE hold=0 waves=0`、`wave=1 fired`、`wave=2 fired`、`state=RESET reason=left_zone`、`state=DONE hold=`、`waves=2`、`reward_spawn_requested=1 reward_entities=4`、`result=PASS`。新增日志可以「追加」或「另起一行」，但不能把 `script_loaded` 重复写进新行（`script_loaded` 只出现 1 次的断言会挂）。
8. **只改 VScript 的边界**：脚本在 VPK 外层 `scripts/vscripts/bridge_gameplay.nut`（R698 正式包 28 条条目之一）+ 会被复制进 `.assets`；VMF 初始 `rendercolor`、`ambient_generic message/health/spawnflags` 在 BSP ENTITIES 块里 → 要生效必须重编。只改脚本时新 VPK 的 BSP 仍带旧初始色/旧音效。
9. **c2 遮挡**：锚点 (4920,224)，信标 z=196，正上方 z=330 是上层桁架走道（y 206–326）→ 正下方抬头会被挡；信标特写去 c1/c3 或 c2 东/西侧平视略抬。
10. **`ent_dump` / `ent_text` 需要 player client**：VScript `SendToConsole` 走服务器控制台可能无 cmd client → `CC_Ent_Dump` 直接 return 无输出；静态 BSP 解析才可靠（baseentity.cpp L5904–5910）。
11. **实体名不要改**：`bridge_mech_zone`、`bridge_mech_beacon`、`bridge_mech_alarm`、`bridge_mech_bell`、`bridge_mech_shake`、`bridge_mech_cmd`、`bridge_mech_tpl`、`bridge_mech_maker`、`bridge_mech_script`、`bridge_mech_reward_1..4`（探针 NUT 按名 `Entities.FindByName(null,"bridge_mech_beacon"/"bridge_mech_zone")` 查找）。
12. **音效实机前先读 `console.log` 无报错再键控**（用户偏好）；探针前确认 `Left4Dead2.exe`/`vbsp` 残留进程 0 个；探针结束后还原临时 loose 文件与 addons。
13. **R698 旧包不要直接覆盖**：新生成到新 out 目录，归档旧产物（用户偏好：删除走回收站，不永久删）。

---

## 6. 未确认 / 待验证清单

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| U1 | `spawnflags="48"` 实机听感与 `spawnflags=0` 旧包是否真的开图常响 | **未确认**（置信度 8/10，源码+FGD+官方 soundscript） | 本线不启动游戏；R699 实机按键控听/静态读回确认 |
| U2 | 最终三色（(64,192,255)/(255,48,32)/(64,255,200)）在 R698 白天光线的实机观感与辨识度 | **未确认** | 对比度/模拟基于 R698 截图像素采样（§2.1/2.3），需 R699 实拍三帧+像素采样验收 |
| U3 | 激活红 (255,48,32) 在亮天空光核渲染偏粉白 (255,191,185) 的观感 | **未确认** | 模拟值；若嫌弃偏粉，可退回旧 (255,72,48)（但与 city 激活色同） |
| U4 | `klaxon1.wav` health=5、`hydraulic_1.wav` health=5 的实际响度（会不会被枪声/尸潮盖住或太吵） | **未确认** | 基于 RMS 计算；需实机听 |
| U5 | `ent_dump` 由 VScript 触发是否能输出 `message` | **未确认** | 源码显示需 player cmd client；以静态 BSP 解析为准 |
| U6 | city/outdoor 是否同步修 spawnflags=48 | **不在 R699 范围** | 本线只报告；由主代理裁定 |
| U7 | 改写 `rendercolor`/`message` 后三关重编 BSP → NAV `bspSize` 复用、DCT 回填是否一次成功 | **未确认** | R698 同口径走通过，预期可行，但需 R699 实际构建复核 |

---

## 7. 本线产物与复核命令

- `D:\L4D2_Work\_r699_study\study.md`（本文件）
- `D:\L4D2_Work\_r699_study\sources.json`（逐条来源：文件/行号/解析方法/置信度）
- 本线未写探针脚本、未改任何仓库/游戏文件；所有数字可用文中给出的复算方式（WAV 头解析、VPK v1 目录树解析、PNG 像素采样、WCAG 对比度、additive 模拟）复现。

---

## 8. 核心结论（一句话版）

- 配色：待机 **(64,192,255) = -16320**（R698 白天亮天空对比 1.37 ≈ 旧琥珀 1.38，比原提案 64,160,255 的 1.03 明显更醒目且仍是冷蓝）、激活 **(255,48,32) = -14667521**、完成 **(64,255,200) = -3604672**（与 city 绿 96,255,120 色相差 33.6°）。
- 音效：激活 **`ambient/alarms/klaxon1.wav`**、完成 **`ambient/machines/hydraulic_1.wav`**（官方 `bridge.gatemechanism` 就是它），两者 `health="5"`、**`spawnflags="48"`**（16 静默 + 32 非循环；旧的 0 会开图即循环且让 PlaySound 失效，`volume` 键无效，`health` 才是音量）。
- 文案：保持 `[R698][BRIDGE]` 与全部 probe 断言串不动，只微调 4 条 say 为 `service gate` / `bridge deck` 措辞。
- 改动：生成器 `make_bridge_alone.py` L964–982 + L1001–1003（VMF 实体与侧车，需重编 BSP），脚本 `bridge_gameplay.nut` L196/240/268/300 + 4 条 say（VPK 外层，重打包即可）；R698 的审计脚本只改新副本。
- 信心指数：**8/10**（音效文件存在性/时长/包络、packed 值与对比度、源码语义均已本机实测；扣分在未做实机听音与实机三色截图，U1/U2 已标未确认）。

---

## 9. 信心指数

- 整体：**8 / 10**（核心结论有本机文件、源码、VPK soundscript、截图像素四类证据支撑；实机听感与实机三色观感未验证，已单列 U1–U4）。
