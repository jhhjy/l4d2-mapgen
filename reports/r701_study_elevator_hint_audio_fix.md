# R701 学习线：ambient_generic 源码复核 + 15 个「守点机关以外」提示音缺陷的官方替代音效

- 日期：2026-12-31（UTC+8）
- 性质：只读学习线。**不启动游戏、不编译、不改 `D:\L4D2_Work\repo` 与 `autopilot`、不写主代理 `_r701_work`**。
- 本资料只读引用：`D:\L4D2_Work\l4d2_src\l4d2_src-main`（源码）、`D:\SteamLibrary\steamapps\common\Left 4 Dead 2`（游戏目录）、`D:\L4D2_Work\_r701_work\logs\ambient_scan_r701.json`（主代理普查）、以及 `D:\L4D2_Work\repo` 的只读快照（对照用）。
- 本线自产工具与证据：`D:\L4D2_Work\_r701_study\tools\`（见文末「证据清单」）。
- 文中「行号」均指上面源码目录里的文件行号，可复核。

---

## 0. 一页结论（TL;DR）

1. **spawnflags 位确认**（`game\server\ambientgeneric.h` L61-63；`bin\base.fgd` ambient_generic L977-982 同义）：
   - `1` = `SF_AMBIENT_SOUND_EVERYWHERE`（Play everywhere）
   - `16` = `SF_AMBIENT_SOUND_START_SILENT`（Start Silent，**FGD 默认勾选**）
   - `32` = `SF_AMBIENT_SOUND_NOT_LOOPING`（Is NOT Looped，**FGD 默认勾选**）
   - 因此 **FGD 默认 spawnflags = 16+32 = 48**；`48` 就是官方给「单次触发型 ambient 提示音」的默认值。
2. **`health` 才是音量，`volume` 键完全不生效**：
   - `CAmbientGeneric::InitModulationParms()` L641-643：`m_dpv.volrun = m_iHealth * 10;` 再 clamp 到 0..100；音量 = `vol * 0.01`（SendSound L755-756）。
   - `CAmbientGeneric::KeyValue()` L873-1023 只认 preset/pitch/pitchstart/spinup/spindown/volstart/fadein/fadeout/fadeinsecs/fadeoutsecs/lfotype/lforate/lfomodpitch/lfomodvol/cspinup，其余交 `BaseClass::KeyValue`（L1020）→ datamap。`health` 是 `CBaseEntity` 的 keyfield（`game\server\baseentity.cpp` L2156 `DEFINE_KEYFIELD( m_iHealth, FIELD_INTEGER, "health" )`），而 **`volume` 在 ambient_generic / CBaseEntity 都不是键**（`volume` 这个 keyfield 只属于 `CSoundEnt`、`CBasePlatTrain` 等别的类）。FGD 也写明了：`health(integer) : "Volume" : 10 : "Sound volume, expressed as a range from 0 to 10"`（base.fgd L932）。
   - 未知键的处理：`CBaseEntity::ParseMapData()`（`game\shared\baseentity_shared.cpp` L298-305）把 `KeyValue( keyName, value )` 的返回值丢掉，`CBaseEntity::KeyValue` 找不到键时只在 `ent_debugkeys` 有值时 `Msg("!! (ambient_generic) key not handled: ...")`（L482）→ **默认静默忽略，无日志**。
3. **15 个旧实体的失效链（不是「开图就响」，而是「彻底不响」）**：
   - `spawnflags=1`（缺 16/32）→ `Spawn()` L154-161 令 `m_fLooping=true`；`Precache()` L315-320 在 `!START_SILENT && m_fLooping` 时令 `m_fActive = true`。
   - `InputPlaySound()` L719-728 只在 `if (!m_fActive)` 时才 `ToggleSound()` → **PlaySound 被吞**。
   - 同时这 15 个实体 `health` 键缺失 → `m_iHealth` 未显式赋值（`CBaseEntity` 构造器未初始化；FGD 的默认 10 只有 Hammer 落盘才会写）→ 按分配到的内存为 0（常见）则 `volrun=0`、`vol=0` → 即使 `m_fActive` 为 true，`Activate()` L376 `if ( m_dpv.vol > 0 )` 也跳过发送 → **无声**。旧 `volume=6/8` 不生效。
   - （`m_iHealth` 缺省到底是不是恒 0 → 列「未确认」；但无论它是什么，缺 `plats/elevbell1.wav` 也听不见，结论不变：health 必须显式写。）
4. **缺失 wav 的 `PrecacheScriptSound` 路径（不崩、不报错、只在播放时 Warning 一次）**：
   - `PrecacheScriptSound("plats/elevbell1.wav")`：soundscript 表里没这条，但名字含 `.wav` → 走 **直取分支**（`game\shared\soundemittersystem.cpp` L508-516）：`g_bPermitDirectSoundPrecache = true` → `CBaseEntity::PrecacheSound(soundname)` → 服务器 `CGameServer::PrecacheSound`（`engine\sv_precache.cpp` L325-373）把名字加进 sound 预缓存串表，**不校验文件是否存在**；因为 permit 标志为 true，`CBaseEntity::PrecacheSound` L1923-1926 的 `Warning("Direct precache of %s")` 也不触发；**也不会打印** L526 的 `PrecacheScriptSound '...' failed, no such sound script entry`（那是给非 .wav 名字用的）。
   - 客户端加载期 `S_PrecacheSound`/`S_LoadSound` 找不到文件 → 静默返回 NULL（`engine\audio\private\snd_wave_source.cpp` L1902-1957 `CreateWave` 缺文件返回 NULL），无日志；`RES_FATALIFMISSING` 只在 **模型** 预缓存缺失时断线（`engine\client.cpp` L807-811），声音不受此限。
   - 真正播放（PlaySound 心跳那条）时客户端 `S_StartSound` 才会 `Warning("S_StartSound: Failed to load sound 'plats/elevbell1.wav', file probably missing from disk/repository\n")`（`snd_dma.cpp` L5754-5764），且用 `static CUtlRBTree s_MissingSounds` 保证**同名只打一次**；随后 `S_FreeChannel`（L5774-5779）→ 无声、不崩、不断图。
   - 反向确认：`plats/elevbell1.wav` 在 left4dead2 / dlc1 / dlc2 / dlc3 / update 共 5 套 `pak01_dir.vpk` 里 **一条都没有**，`left4dead2\sound\**` 下松文件也搜不到（证据 `tools\evidence\vpk_roots_probe.txt`）；候选音全部是 `left4dead2\sound\` 下的**官方松文件**（不在 VPK 里）。
5. **推荐（主选，与主代理已写入 repo 的值对照见 §5.5）**：

   | 用途 | message（raw .wav） | health | radius | pitch | spawnflags | 有效响度 RMS×h/10 |
   |---|---|---|---|---|---|---|
   | 电梯到层提示音 | `ambient/tones/elev1.wav` 或 `buttons/bell1.wav`（**同一个音源，MD5 相同**） | 4 | 600 | 100 | 48 | 0.251×0.4 = **0.100** |
   | 门禁卡拾取/解锁提示音 | `buttons/latchunlocked2.wav` | 6 | 420 | 100 | 48 | 0.119×0.6 = **0.071** |

   - 两个文件都是官方真实存在的松文件（MD5 见 §3.5）。
   - 做法上**必须把 message 写成 raw `.wav` 路径**：写 soundscript 名（如 `Buttons.snd37`）时，`EmitAmbientSound` 走 soundscript 分支（`soundemittersystem.cpp` L1040-1064），只在 flags 带 `SND_CHANGE_VOL/PITCH` 时才用实体参数覆盖，而单次 `PlaySound` 走的是 `SendSound(SND_NOFLAGS)`（L863）→ **实体的 health/radius/pitch 会被忽略**，改用 soundscript 自带的 volume/soundlevel。
   - 另需避开自带循环标记的 wav：`plats/churchbell_end.wav` 有 `smpl:36` 采样循环块（引擎 `IsLooped()` 由音源数据决定，`snd_dma.cpp` L4740），`NOT_LOOPING` 只影响 `CAmbientGeneric` 的状态机、不会阻止音源自循环。

---

## 1. 源码复核（逐条，带行号）

### 1.1 spawnflags 位（`game\server\ambientgeneric.h` L61-63）

| 位 | 宏 | FGD 文案 | 源码里落到哪 |
|---|---|---|---|
| 1 | `SF_AMBIENT_SOUND_EVERYWHERE` | Play everywhere | `Spawn()` L131：`ComputeSoundlevel(m_radius, EVERYWHERE?true:false)` → 直接得 `SNDLVL_NONE`；`SetTransmit()` L397-398 早退 |
| 16 | `SF_AMBIENT_SOUND_START_SILENT` | Start Silent（默认勾） | `Precache()` L315：不置 `m_fActive`；`ToggleSound()` L825：停播时把该位写回 |
| 32 | `SF_AMBIENT_SOUND_NOT_LOOPING` | Is NOT Looped（默认勾） | `Spawn()` L154-161：`m_fLooping = false`；`ToggleSound()` L851-857：非循环时不置 `m_fActive`，每次触发都 `SendSound(SND_STOP) → InitModulationParms() → SendSound(SND_NOFLAGS)` |

FGD 原文（`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd` L977-982）：

```
spawnflags(flags) =
[
    1: "Play everywhere" : 0
    16:"Start Silent": 1
    32:"Is NOT Looped": 1
]
```

### 1.2 键：message / radius / pitch / preset / health / volume

- `DEFINE_KEYFIELD( m_iszSound, FIELD_SOUNDNAME, "message" )`（L93）；`radius`（L94）；pitch 由 `KeyValue()` 的 `"pitch"` 写进 `m_dpv.pitchrun`（L884-890，clamp 0..255）。
- `Spawn()` L134-140：message 为空 → `Warning("Empty ambient_generic ...")` 并 `UTIL_Remove(this)`（这条 Warning 很响，别写空 message）。
- `InitModulationParms()` L690-691：若最终 `m_dpv.pitch == 0` 就填 `PITCH_NORM`；`PITCH_NORM` = 100（`public\soundflags.h` L157）。**所以 pitch 键缺省等价 100**，旧 15 个实体 pitch 为空并无问题。
- `InitModulationParms()` L641-643：`volrun = m_iHealth*10`，>100 取 100，<0 取 0 → **health 10 = 100% 音量，health 4 = 40%，health 0/缺省 = 0（静音）**。
- FGD 里没有 `volume` 这个 key（L929-993 的 ambient_generic 定义：message / health / preset / volstart / fadeinsecs / fadeoutsecs / pitch / pitchstart / spinup / spindown / lfotype / lforate / lfomodpitch / lfomodvol / cspinup / radius / spawnflags / SourceEntityName）。`CAmbientGeneric::KeyValue()` 也没有 `volume`；`else return BaseClass::KeyValue(...)`（L1019-1020）落 datamap，CBaseEntity 的 datamap 里叫 `health` 不叫 `volume`（baseentity.cpp L2156）。→ **`volume="6"` 是死键**。

### 1.3 生命周期：Spawn → Precache → Activate

```
Spawn():  m_iSoundLevel = ComputeSoundlevel(radius, EVERYWHERE)          // L131
          m_fLooping = (spawnflags & 32) ? false : true                  // L154-161
          Precache(); InitModulationParms();                             // L166-169

Precache(): if (*message != '!') PrecacheScriptSound(message)            // L304-313
            if (!(spawnflags & 16) && m_fLooping) m_fActive = true;      // L315-320

Activate(): if (m_fActive) {
               flags = SND_SPAWNING | SND_CHANGE_PITCH | SND_CHANGE_VOL
               if (m_dpv.vol > 0) SendSound(flags);                      // L376-379
            }
```

### 1.4 InputPlaySound / StopSound / ToggleSound 状态机

```
InputPlaySound:  if (!m_fActive) { SendSound(SND_STOP); ToggleSound(); }   // L719-728
InputStopSound:  if (m_fActive)  { ToggleSound(); }                        // L734-740
ToggleSound:     if (m_fActive) { ... 关 → m_fActive=false; SendSound(SND_STOP); }
                 else { if (m_fLooping) m_fActive = true; else SendSound(SND_STOP);
                        InitModulationParms(); SendSound(SND_NOFLAGS); }     // L789-868
```

- `m_fActive` 语义（源码注释 L783）：**只有循环音在响时才为 true**；非循环音永远不置 true → 每次 PlaySound 都能重新触发（会先 STOP 再重播，L855-857）。
- `SendSound(SND_NOFLAGS)`（L742-768）：走 `UTIL_EmitAmbientSound(entindex, origin, message, vol*0.01, m_iSoundLevel, flags=SND_NOFLAGS, m_dpv.pitch)`。`SND_STOP` 时固定 `volume=0, SNDLVL_NONE, pitch=0`。

### 1.5 soundlevel / radius / 距离增益公式（可量化选参数）

`game\server\ambientgeneric.cpp` L32-48：

```
static soundlevel_t ComputeSoundlevel( float radius, bool playEverywhere )
{
    soundlevel_t soundlevel = SNDLVL_NONE;
    if ( radius > 0 && !playEverywhere ) {
        float dB_loss = 20 * log10( radius / REFERENCE_dB_DISTANCE );   // REFERENCE_dB_DISTANCE = 36.0 (L29)
        soundlevel = (soundlevel_t)(int)( 40 + dB_loss );               // "sound at 40dB at reference distance"
    }
    return soundlevel;
}
```

- `EVERYWHERE` 或 `radius<=0` → `SNDLVL_NONE`(0) → `SNDLVL_TO_DIST_MULT(0) = 0`（`engine\audio\private\snd_dma.h` L18）→ 客户端 `snd_dma.cpp` L4902-4907 `dist_mult<=0` 时 `mono=1; bAttenuated=false;` → **无衰减、无方位**（等价 everywhere）。
- 有 radius 时的距离增益：`engine\sound_shared.cpp` L52-70 的公式（`snd_refdist=36`、`snd_refdb=60`、`snd_foliage_db_loss=4`，L19-22）。代入 `ComputeSoundlevel` 的 sndlvl 后化简：**`gain(d) ≈ radius / (10·d)`**（`d ≤ radius/100` 处钳到最大 10，再走压缩曲线）→ **radius 恰好是「增益 0.1（-20dB）」的距离点**，不是「最大可闻距离」；`radius = 2r` 处增益 0.05，`3r` 处 0.033。
- 对照表（脚本 `tools\` 里算的，可复算）：

| radius | → SNDLVL | d=100 | d=200 | d=300 | d=400 | d=600 | d=800 | d=1000 | d=1500 | d=2220 |
|---|---|---|---|---|---|---|---|---|---|---|
| 420 | 61 | 0.420 | 0.210 | 0.140 | 0.105 | 0.070 | 0.052 | 0.042 | 0.028 | 0.019 |
| 600 | 64 | 0.600 | 0.300 | 0.200 | 0.150 | 0.100 | 0.075 | 0.060 | 0.040 | 0.027 |
| 800 | 66 | 0.800 | 0.400 | 0.267 | 0.200 | 0.133 | 0.100 | 0.080 | 0.053 | 0.036 |
| 1000 | 68 | 1.000 | 0.500 | 0.333 | 0.250 | 0.167 | 0.125 | 0.100 | 0.067 | 0.045 |
| 1200 | 70 | 1.200 | 0.600 | 0.400 | 0.300 | 0.200 | 0.150 | 0.120 | 0.080 | 0.054 |
| 2000 | 74 | 2.000 | 1.000 | 0.667 | 0.500 | 0.333 | 0.250 | 0.200 | 0.133 | 0.090 |

- 电梯相关的实际距离：`city_tower.mjs` L47-52 的层停 Z = `0 / 432 / 576 / 864 / 1152 / 2220`（1F→天台），电梯 bell 实体的原点固定在 `(ex,ey,z0+64)` 不随轿厢移动（ambient_generic 未 parent）→ radius=600 时，1F~4F 听得清（d≤600 增益≥0.1），6F/8F 只剩 0.069/0.052，天台（2220）0.027（约 -31dB，基本听不见）。若要「整塔都听得到到层铃」，把 radius 提到 1200~2000，或用 `spawnflags=49 (1|16|32)` 保留旧 EVERYWHERE 的全局可闻（见 §5.4）。
- `metro.mjs` L2141 的停层为 `b3/b2/b1`（z3/z2/z1，枢纽电梯）；keysnd 与 bell 都在枢纽站内，radius 420/600 都够。

### 1.6 旧 15 个实体的失效链推演（按代码逐步）

条件：`message="plats/elevbell1.wav"`（文件不存在）、`spawnflags=1`、无 `health`、无 `pitch`、（`metro_keysnd_*` 另有 radius=420、`volume=8`；其余 radius 空）。

1. `Spawn()` L131：`EVERYWHERE` 置位 → `m_iSoundLevel = SNDLVL_NONE`；L154-161 → `m_fLooping = true`。
2. `Precache()` L311 → `PrecacheScriptSound("plats/elevbell1.wav")`：含 `.wav` → 直取分支 → 进服务器 sound 预缓存表（不校验文件）；L315 `!START_SILENT && m_fLooping` → **`m_fActive = true`**。
3. `Activate()` L359-382：`m_fActive` 为真进分支；`m_dpv.vol` = `m_iHealth*10`（health 缺失，构造器未初始化 m_iHealth；若为 0）→ `vol = 0` → L376 不满足 `>0`，**不发送**（若内存残值非 0，则发送一个 SNDLVL_NONE 的满图播放——但 wav 缺失仍然无声）。
4. 到层/拾卡触发 `PlaySound` → `InputPlaySound` L721 `if (!m_fActive)` 为假 → **直接返回，什么都不做**。
5. ⇒ 实际结果：**提示音从不发声**（不是「开图循环一直响」）。即便只把 spawnflags 改成 48 而不补 health：`ToggleSound()` 会走到 `vol=0 → SendSound(SND_NOFLAGS)` 发 volume 0 → 仍然听不见（且 wav 也缺）。
6. 4 处一起改才完整：**message 换成真实存在的官方 wav**、**spawnflags 16|32=48**、**补 health（音量）**、**radius 给出有效衰减距离**（否则 0 → 等价 everywhere）、pitch 缺省=100 可留空但建议显式 100。

### 1.7 缺失 wav 的引擎行为与可能日志（汇总）

| 阶段 | 代码 | 行为 | 是否出日志 |
|---|---|---|---|
| 服务端 Precache（Spawn 内） | `soundemittersystem.cpp` L503-516 → `baseentity.cpp`(game/shared) L1921-1941 → `sv_precache.cpp` L325-373 | `.wav` 名直取预缓存，仅 `AddString` 进串表，不查文件 | 无（`sv_showprecachedsounds 1` 时 `DevMsg("PrecacheSound: %d: %s")` L342；`g_bPermitDirectSoundPrecache=true` 压掉 `Direct precache of %s` L1925；**不会**打 `PrecacheScriptSound '...' failed` L526，因为走不到非 .wav 分支） |
| 客户端预缓存 | `client.cpp` L995/L1048 `S_PrecacheSound` → `snd_dma.cpp` L1173 | 建 `CSfxTable`，不查文件 | 无 |
| 客户端首播（PlaySound） | `snd_dma.cpp` L5749 `S_LoadSound` 返回 NULL → L5754-5764 | `Warning("S_StartSound: Failed to load sound '%s', file probably missing from disk/repository\n")`，**同名只打一次**；`S_FreeChannel` L5777 | 有：`S_StartSound: Failed to load sound 'plats/elevbell1.wav', file probably missing from disk/repository` |
| 资源缺失严重性 | `client.cpp` L804-811 | `RES_FATALIFMISSING` 只在 **模型** 缺失时 `Host_Disconnect`；声音不走这条 | 不崩、不断图 |
| 其它可能日志 | `snd_wave_source.cpp` L2001-2020 `MaybeReportMissingWav`（`DevWarning("Missing wav file '%s'")`） | 仅 ADPCM 时长查询路径会调，PCM wav 缺失**不走**这里 | 一般无 |

### 1.8 原始 `.wav` vs soundscript 名（决定参数是否生效）

- **raw `.wav`（推荐）**：`soundemittersystem.cpp` L1179-1194 直发 `engine->EmitAmbientSound(entindex, origin, pSample, volume, soundlevel, flags, pitch, ...)` → 用的就是 `CAmbientGeneric` 算出的 `vol*0.01 / m_iSoundLevel / m_dpv.pitch` → **health、radius、pitch 全部生效**。
- **soundscript 名（不推荐）**：L1195-1198 → L1040-1064：先 `GetParametersForSound(soundname, params)`，只有 `flags & SND_CHANGE_VOL` 才 `params.volume = flVolume`、只有 `SND_CHANGE_PITCH` 才 `params.pitch = iPitch`；**soundlevel 永远来自 soundscript**。而单次 `PlaySound` 是 `SendSound(SND_NOFLAGS)`（flags=0）→ health/radius/pitch 都不起作用（只有 `InputVolume` 走 `SND_CHANGE_VOL` 才生效）。
- 结论：**message 写 raw .wav 路径**，调参靠 health/radius/pitch；若写 soundscript 名，请改用其自带的 volume/soundlevel（例如 `Buttons.snd13` 是 volume 0.7 / SNDLVL_75dB / pitch 100）。

---

## 2. 15 个缺陷实体清单（引用主代理普查 `ambient_scan_r701.json`）

普查 summary：`total_maps: 36`（含 9 个 `credits`）、`total_ambient_generic: 81`、`broken_playsound_ambient: 15`、`loop_ambient: 18`。
- 36 - 9 credits = **27 张实际地图**；81 - 9（credits 的 `music`=`Event.ScenarioWin`，**不是缺陷**）= **72 个真实 ambient_generic**（已复核：`map != credits` 计数 = 72，`map == credits` = 9）。
- `flagged_broken` 15 条、逐图分布：city c1/c2/c3 各 1、highrise c1/c2/c3 各 1、metro c1/c2/c3 各 3。

| 图 | targetname | message | health | radius | pitch | spawnflags | volume | 说明 |
|---|---|---|---|---|---|---|---|---|
| city/highrise ×6 | `city_tower_elevator_bell` | plats/elevbell1.wav | （空） | （空） | （空） | 1 | 6 | 电梯到层提示音 |
| metro ×3 | `metro_hub_elevator_bell` | plats/elevbell1.wav | （空） | （空） | （空） | 1 | 6 | 电梯到层提示音 |
| metro ×3 | `metro_keysnd_alley` | plats/elevbell1.wav | （空） | 420 | （空） | 1 | 8 | 门禁卡拾取/解锁（巷道侧） |
| metro ×3 | `metro_keysnd_control` | plats/elevbell1.wav | （空） | 420 | （空） | 1 | 8 | 门禁卡拾取/解锁（控制室侧） |

（`flagged_broken` 里 `io_playsound_target=True`、`vscript_mentions_targetname=False`，即都由地图逻辑 `PlaySound` 触发；metro 的触发源在 `repo\tool\lib\metro.mjs`：`metro_keyrelay_${keyId}` 的 `OnTrigger` → `metro_keysnd_${keyId}` `PlaySound` 延迟 0（L2459-2467）。）

---

## 3. 候选音效实测（本机 left4dead2\sound 松文件，只读）

### 3.1 方法（`tools\measure_wav_r701.py` / `wav_spectrum_r701.py`）

- `dur` 秒；`sr` 采样率；`bits` 位深；`peak` 归一化峰值；`rms` 整段均方根（单声道取双声道的第一声道）；`head50ms`/`tail50ms` = 首/尾 50ms 的 RMS ÷ peak（看起音/尾音是否收干净）；`dec` = 最后一个 ≥-30dB 帧（20ms 窗）之后到结尾的秒数（尾音拖着不散的更大）；`chunks` = RIFF 里的块（`smpl:`/`cue` 代表循环标记）。
- **注意**：`doors/urb_4b_elevator_open.wav` 是 2 声道，`rms` 只统计了第一声道，偏小一点，只作相对比较。

### 3.2 电梯到层提示音候选（按语义相关度排序）

| 文件 | dur | sr/bits | peak | rms | head/tail | dec | 谱（centroid / 主峰） | 说明 |
|---|---|---|---|---|---|---|---|---|
| **buttons/bell1.wav** | 0.692 | 11025/16 | 0.833 | **0.251** | 0.474/0.033 | 0.033 | 932Hz / **933, 233, 2796 Hz** | 纯粹持续铃音：50ms 峰值频率一路稳定 940Hz（20 段）→ 「叮——」一声，0.69s 收得住，`LIST:104`（INFO），**无 smpl/cue** |
| **ambient/tones/elev1.wav** | 0.692 | 11025/16 | 0.833 | 0.251 | 0.474/0.033 | 0.033 | 同上 | **与 bell1.wav MD5 完全相同**（`4D354638B19D94743AAA7D98F2924AB9`），名字带 elev；官方无 soundscript/soundscape 引用（纯备用别名） |
| doors/urb_4b_elevator_open.wav | 3.467 | 44100/16（2ch） | 0.977 | 0.280 | 0.227/0 | 0.427 | 1252Hz / 170, 42, 95 | 官方 `Doors.Elevator.Open`（vol 1.0 / SNDLVL_70dB / pitch 100，`scripts\game_sounds_doors.txt`）；3.5s 电梯门+轿厢开门声，偏长，适合「到层开门」整套演出 |
| plats/hall_elev_stop.wav | 4.000 | 22050/16 | 0.891 | 0.159 | 0.494/0.004 | **2.0** | 235Hz / 118, 70, 245 | 官方 `Elevator.Stop`（vol 0.7 / SNDLVL_100dB / pitch 70-80，`game_sounds_world.txt`）；4s 机械停靠，低沉重，尾拖 2s → 闷响不像「提示铃」 |
| buttons/blip2.wav | 0.276 | 22050/16 | 0.572 | 0.157 | 0.42/0.025 | 0.056 | 3152Hz / 4705, 3182, 1567 | 双音电子哔（~1.56k→3.18k→1.6k Hz，50ms 走向），更像「门禁通过」/电子提示 |
| buttons/blip1.wav | 0.109 | 22050/16 | 0.994 | 0.345 | 0.45/0.23 | 0.009 | 536Hz / 531, 485, 1070 | 极短 531Hz 单音哔（0.1s）；官方 Bot/EDIT 系列通用 UI 哔（`game_sounds_bots.txt`） |
| buttons/button11.wav | 0.462 | 44100/8 | 0.977 | 0.151 | 0.247/0.142 | 0.002 | 2268Hz / 841, 2758, 1021 | 841Hz 方波感按键音（0.46s 持续），官方 `Buttons.snd11`/`Bot.StuckStart` |
| buttons/button14.wav | 0.203 | 44100/16 | 0.517 | 0.094 | 0.178/0.225 | 0.003 | 5233Hz / 4202, 12591 | 高频「嗒」轻按键，官方 `Buttons.snd37` |
| buttons/button22.wav（=lightswitch2.wav，MD5 同） | 0.076 | 44100/16 | 0.827 | 0.088 | 0.131/0.031 | 0.036 | 2643Hz / 393, 341, 1100 | 0.076s 极短开关「咔」，官方 `Buttons.snd32` |
| buttons/arena_switch_press_01.wav | 0.424 | 44100/16（2ch） | 0.977 | 0.173 | 0.493/0.002 | 0.284 | —（未测） | 闸刀拉杆声，偏大偏重 |
| level/bell_normal.wav | 3.324 | 44100/16 | 0.981 | 0.073 | 0.341/0 | 2.444 | — | 3.3s 教堂钟（尾拖 2.4s）→ 太肃穆、太长 |
| level/bell_impact.wav | 3.324 | 44100/16 | 0.989 | 0.089 | 0.403/0 | 2.444 | — | 同上 |
| plats/churchbell_end.wav | 5.574 | 44100/16 | 0.989 | 0.257 | 0.336/0.028 | 0.034 | — | 5.57s；**有 `smpl:36` 循环标记** → 单次触发也可能自循环，**不要用** |

### 3.3 门禁卡拾取/解锁提示音候选

| 文件 | dur | sr/bits | peak | rms | head/tail | dec | 谱（centroid / 主峰） | 说明 |
|---|---|---|---|---|---|---|---|---|
| **buttons/latchunlocked2.wav** | 0.470 | 11025/8 | 0.750 | **0.119** | 0.236/0.007 | 0.131 | 365Hz / 70, 170, 121 | 低频「咔哒」门扣解锁（50ms 走向 500→180→80→180…）→ 语义=开锁；官方 `Bot.EditSwitchOff` 引用（`game_sounds_bots.txt`）；`LIST:74`，无 smpl/cue |
| doors/latchunlocked1.wav | 0.483 | 44100/16 | 0.955 | 0.090 | 0.096/0.010 | 0.103 | 5280Hz / 1016, 1780, 921 | 高频金属门扣「嗒-嗒」两响，官方 `DoorHandles.Unlocked3` / `Buttons.snd13`（均 vol 0.7 / SNDLVL_75dB / pitch 100；`Buttons.snd13` pitch 90-110 的后一半 rndwave 还含 `doors/door_latch3.wav`） |
| buttons/blip1.wav | 0.109 | 22050/16 | 0.994 | 0.345 | 0.45/0.23 | 0.009 | 536Hz | 短哔（电子门禁「哔」一声） |
| buttons/blip2.wav | 0.276 | 22050/16 | 0.572 | 0.157 | 0.42/0.025 | 0.056 | 3152Hz | 双音电子哔（升调，像「通过」） |
| doors/latchlocked2.wav | 0.544 | 44100/16 | 0.920 | 0.096 | 0.066/0.043 | 0.024 | 1301Hz / 741, 990, 1577 | 上锁的「拧不动」门把，官方 `DoorHandles.Locked1`/`Buttons.snd12` → 适合「失败/锁着」 |
| doors/door_latch3.wav | 0.541 | 44100/16 | 0.955 | 0.093 | 0.111/0.010 | 0.101 | — | 官方 `DoorHandles.*` rndwave 伴音 |
| doors/default_locked.wav | 0.336 | 44100/16 | 0.485 | 0.098 | 0.291/0.035 | 0.016 | — | 官方 `DoorSound.DefaultLocked`（vol 0.2 / SNDLVL_75dB） |
| doors/door_lock_1.wav | 0.897 | 44100/16 | 0.507 | 0.069 | 0.069/0.004 | 0.557 | — | 0.9s 长锁芯动作，偏长 |
| buttons/button22.wav | 0.076 | 44100/16 | 0.827 | 0.088 | 0.131/0.031 | 0.036 | 2643Hz | 极短开关咔 |
| buttons/button14.wav | 0.203 | 44100/16 | 0.517 | 0.094 | 0.178/0.225 | 0.003 | 5233Hz | 轻按键 |
| buttons/button10.wav | 0.189 | 44100/8 | 0.984 | 0.143 | 0.219/0.104 | 0.009 | — | 官方 `Buttons.snd10` |
| buttons/button4.wav | 0.988 | 44100/16 | 0.979 | 0.081 | 0.068/0.016 | 0.288 | — | 官方 `Buttons.snd4`，偏长 |
| ui/beep*.wav（beep07/beep22/beepclear/beep_error01/beep_synthtone01） | — | 44100/16 | — | 0.039~0.45 | — | — | — | **UI 类音效**（2D 界面意图），不用作世界内 ambient；仅记录已量过（`tools\wav_metrics_extra_r701.json`） |

### 3.4 频谱/包络速查（`wav_spectrum_r701.py` 输出）

- `buttons/bell1.wav`：centroid 931.6Hz，top=[933, 233, 2796]Hz，50ms 峰值走向全程 940Hz → 单一音高、持续感的电子铃，不是「叮咚双音」。
- `buttons/blip2.wav`：centroid 3151.6Hz，top=[4705, 3182, 1567]Hz，走向 `1561 1561 1581 3181 1621` → 先低后高的两段电子音。
- `buttons/blip1.wav`：536Hz 纯哔 0.11s。
- `buttons/latchunlocked2.wav`：centroid 364.7Hz，top=[70, 170, 121]Hz，走向 `500 180 80 180 80 ... --` → 低频机械扣响，0.3s 后收干净。
- `doors/latchunlocked1.wav`：centroid 5280.4Hz，走向 `1540 980 980 -- 920 700 10220 480 920` → 高频金属两次「嗒」。
- `plats/hall_elev_stop.wav`：centroid 235.5Hz，低沉重机械 4s。
- `doors/urb_4b_elevator_open.wav`：centroid 1252.2Hz，door slide + 中段 340/360Hz 机械，3.47s。

### 3.5 MD5 与循环标记

| 文件 | MD5 |
|---|---|
| buttons/bell1.wav | `4D354638B19D94743AAA7D98F2924AB9` |
| ambient/tones/elev1.wav | `4D354638B19D94743AAA7D98F2924AB9`（**与 bell1 同字节**） |
| buttons/button22.wav | `621D46473DC969EBEBD6A985726E02EC` |
| buttons/lightswitch2.wav | `621D46473DC969EBEBD6A985726E02EC`（同字节） |
| buttons/latchunlocked2.wav | `0454C7B80260CFECE409575F5CD2146B` |
| doors/latchunlocked1.wav | `7ADA73DAE6D13D01CA9F2C9D3D898C4C` |
| doors/latchlocked2.wav | `568FB5906C4F64F2B06ECDDA1C3F81F8` |
| plats/hall_elev_stop.wav | `991A6BD93C9D284192884BA663B5F433` |
| doors/urb_4b_elevator_open.wav | `6144102AFB73DD96A4C0B9DD37C8BB35` |
| buttons/blip1.wav | `0F7329265D0CDD0161E2226F7A1C1F01` |
| buttons/blip2.wav | `C041867E2580AC9F2AA66D8C57AD06C4` |
| plats/churchbell_end.wav | `B7BD7B5918A3C98654641A48A660D72B`（**smpl 循环标记**） |

（完整清单见 `tools\evidence\wav_md5.txt`。）

- **循环标记**：27 个候选中只有 `plats/churchbell_end.wav` 带 `smpl:36`；其余只有 `fmt/data/LIST(INFO)/bext…`。引擎侧 `IsLooped()` 由音源数据决定（`snd_dma.cpp` L4740 等），与 ambient 的 `NOT_LOOPING` 位无关 → **候选别用 churchbell_end**。

---

## 4. 官方引用依据（soundscript / soundscape，均来自 `left4dead2\pak01_dir.vpk` 的 `scripts\*.txt`）

| 文件 | 条目 | 参数 | 证据行 |
|---|---|---|---|
| `scripts\game_sounds_bots.txt` | `Bot.StuckSound` | CHAN_VOICE / VOL_NORM / SNDLVL_NORM / PITCH_NORM / wave `buttons/bell1.wav` | `tools\evidence\soundscripts_refs.txt` |
| `scripts\game_sounds_bots.txt` | `EDIT.ToggleAttribute` | 同上 / wave `buttons/bell1.wav` | 同上 |
| `scripts\game_sounds_bots.txt` | `Bot.EditSwitchOff` | CHAN_VOICE / VOL_NORM / SNDLVL_NORM / PITCH_NORM / wave `buttons/latchunlocked2.wav` | 同上 |
| `scripts\game_sounds_bots.txt` | `EDIT_TOGGLE_PLACE_MODE`、`EDIT_PLACE_PICK`、`EDIT_DELETE`、`EDIT_MARK.Enable`、`EDIT_MARK.Disable`（blip2）等 | VOL_NORM / SNDLVL_NORM / PITCH_NORM / wave `buttons/blip1.wav`（`EDIT_MARK.Disable`、`EDIT_MARK_UNNAMED.MarkedArea`、`EDIT_BEGIN_AREA.NotCreating` 用 `buttons/blip2.wav`） | 同上 |
| `scripts\game_sounds_bots.txt` | `Bot.StuckStart`、`EDIT_MERGE.Disable` 等 | wave `buttons/button11.wav` | 同上 |
| `scripts\game_sounds_bots.txt` | `Bot.EditSwitchOn` | wave `buttons/lightswitch2.wav` | 同上 |
| `scripts\game_sounds_doors.txt` | `Doors.Elevator.Open` | volume 1.0 / **SNDLVL_70dB** / pitch 100 / wave `doors/URB_4b_elevator_open.wav` | 同上 |
| `scripts\game_sounds_world.txt` | `Elevator.Stop` | CHAN_STATIC / volume **0.7** / **SNDLVL_100dB** / pitch **70,80** / wave `plats/hall_elev_stop.wav` | 同上 |
| `scripts\game_sounds_world.txt` | `Doors.FullOpen10` / `Doors.FullClose10` | vol 1.0(0.7) / SNDLVL_100dB / pitch 70,80 / wave `plats/hall_elev_stop.wav` | 同上 |
| `scripts\game_sounds_world.txt` | `DoorHandles.Unlocked3` | CHAN_ITEM / vol 0.7 / **SNDLVL_75dB** / pitch **90,110** / wave `doors/latchunlocked1.wav` | 同上 |
| `scripts\game_sounds_world.txt` | `DoorHandles.Locked1` | CHAN_ITEM / vol 0.7 / SNDLVL_75dB / pitch 90,110 / wave `doors/latchlocked2.wav` | 同上 |
| `scripts\game_sounds_world.txt` | `Buttons.snd11` / `Buttons.snd13` / `Buttons.snd12` / `Buttons.snd32` / `Buttons.snd37` / `Buttons.snd10` / `Buttons.snd4` | 均 CHAN_ITEM / vol 0.7 / SNDLVL_75dB / pitch 100 / wave 分别 `button11` / `latchunlocked1`（或 `door_latch3`） / `latchlocked2` / `button22` / `button14` / `button10` / `button4` | 同上 |
| `scripts\game_sounds_world.txt` | `DoorSound.DefaultLocked` / `RotDoorSound.DefaultLocked` | CHAN_BODY / vol 0.2 / SNDLVL_75dB / wave `doors/default_locked.wav` | 同上 |
| `scripts\game_sounds_world.txt` | `FuncTrackChange.Blocking` | vol 1 / SNDLVL_75dB / wave `buttons/button11.wav` | 同上 |
| `scripts\soundscapes_urban.txt` L2868-2945 | `urban.elevator`（Generic Elevator ambience，医院电梯 `hospital_04.elevator`/`hospital_05.elevatorshaft` 播放它） | 循环层用 `ambient/atmosphere/elev_shaft1.wav`（vol 0.35）+ `crucial_URB4b_ShaftWind_Loop.wav`（vol 0.5）等；**无到层提示音** | `tools\evidence\soundscape_refs.txt` |
| `scripts\soundscapes_urban.txt` L2299-2312 | 调试段（已注释）里的 `buttons/bell1.wav` | 原参数 vol 1.0 / **SNDLVL_80dB** / pitch 100（`playrandom`） → 官方给铃音的参考档：满音量约 80dB | 同上 |
| `scripts\soundscapes_campaign1.txt` L479 / L1156 | `c1m1.elevator.2ndfloor` / `c1m4.elevator.int` | 官方电梯 soundscape 名（无提示铃） | 同上 |

> 结论：官方**没有**给「电梯到层 ding」和「门禁卡解锁」各配一个专门 soundscript；能拿到的官方依据是（a）文件本身是官方资源、（b）官方别处确实用它们做过同类提示（bell1=Bot 卡住/属性切换提示铃；latchunlocked2=Bot 开关；latchunlocked1=门把手解锁）、（c）官方参数档（bell1 曾用 vol 1.0 / SNDLVL_80dB / pitch 100；latchunlocked1 用 vol 0.7 / SNDLVL_75dB / pitch 90-110；Elevator.Stop 用 vol 0.7 / SNDLVL_100dB / pitch 70-80；Doors.Elevator.Open 用 vol 1.0 / SNDLVL_70dB / pitch 100）。

---

## 5. 推荐配置

### 5.1 电梯到层提示音（city/highrise 6 处 `city_tower_elevator_bell` + metro 3 处 `metro_hub_elevator_bell`）

**主推荐**：

| 字段 | 值 |
|---|---|
| message | `ambient/tones/elev1.wav`（或 `buttons/bell1.wav`，同 MD5；任选其一） |
| health | `4` |
| radius | `600` |
| pitch | `100` |
| spawnflags | `48` |

- 依据：0.69s、933Hz 满音高电子铃（env10：0.54/0.57/0.16/0.19/0.35/0.21/0.06/0.17/0.17/0.06，尾 50ms 只剩 3.3% peak，收得干净）；0.11k 采样率原生「老式电梯铃」质感；官方 `Bot.StuckSound` 用它当「被卡住」提示；官方调试 soundscape 里给它的档位就是 pitch 100 / SNDLVL_80dB。
- 为什么 health=4：`0.251 × 4/10 = 0.100` 有效 RMS，与同地图里既有一下 PlaySound 机关值的量级对齐（city/highrise 的 `city_mech_alarm` perimeter_alarm=0.103、`city_mech_bell` arena_lights_on≈0.080；metro 的 `metro_mech_alarm` zap1≈0.099、`metro_mech_bell` generator_stop≈0.068 —— 这些值取自 R700 学习线 `_r700_study\study.md` 的量测）。纯音持续 0.69s 主观更「亮」，health=4 不过响；嫌吵改 3（0.075）、嫌弱改 5（0.126）。
- 为什么 radius=600：`SNDLVL=64`，候梯厅/井道附近（d≤600）增益 ≥0.1；6F/8F 0.069/0.052 是「隐约听见」，天台 2220 处 0.027 基本听不见。**若要保留旧设计 EVERYWHERE 的「全塔都听得到」→ 见 §5.4**。
- pitch=100 与旧实体缺省等价（空值→ PITCH_NORM 100）。

**备选表（电梯类）**：

| 备选 message | health | radius | pitch | spawnflags | 有效 RMS | 何时选 | 依据 |
|---|---|---|---|---|---|---|---|
| `buttons/bell1.wav`（与主选同一音源） | 4 | 600 | 100 | 48 | 0.100 | 想与官方 soundscript 引用名完全一致（Bot.StuckSound/EDIT.ToggleAttribute） | `game_sounds_bots.txt` |
| `doors/urb_4b_elevator_open.wav` | 3 | 800 | 100 | 48 | 0.280×0.3=0.084 | 想要「电梯到层+开门」一整套 3.5s 演出（官方 `Doors.Elevator.Open` 原档 vol 1.0 / SNDLVL_70dB） | `game_sounds_doors.txt` |
| `plats/hall_elev_stop.wav` | 4 | 800 | 85 | 48 | 0.159×0.4=0.064 | 只要机械「停稳」感（官方 `Elevator.Stop` 原档 vol 0.7 / SNDLVL_100dB / pitch 70-80，可把 pitch 85 折中） | `game_sounds_world.txt` |
| `buttons/blip2.wav` | 4 | 600 | 100 | 48 | 0.157×0.4=0.063 | 现代写字楼电子提示（1.56k→3.18k 双音） | `game_sounds_bots.txt`（EDIT_MARK.Disable 等） |
| `buttons/button11.wav` | 4 | 600 | 100 | 48 | 0.151×0.4=0.060 | 更「工业/方波」的哔，0.46s | `Buttons.snd11` |
| `level/bell_normal.wav` / `level/bell_impact.wav` | 5 / 4 | 900 | 100 | 48 | 0.037 / 0.036 | **不推荐**：3.3s 教堂钟+2.4s 拖尾，语义不符 | — |
| `plats/churchbell_end.wav` | — | — | — | — | — | **禁用**：带 `smpl` 循环标记 | — |

### 5.2 门禁卡拾取/解锁提示音（metro 6 处 `metro_keysnd_alley` / `metro_keysnd_control`）

**主推荐**：

| 字段 | 值 |
|---|---|
| message | `buttons/latchunlocked2.wav` |
| health | `6` |
| radius | `420`（沿用旧实体已有的半径值） |
| pitch | `100` |
| spawnflags | `48` |

- 依据：0.47s 低频（70-500Hz）机械门扣「咔哒」解锁声，0.3s 收干净（tail 50ms=0.7% peak，dec 0.131s）；语义正好对上「门禁卡解锁」；官方 `Bot.EditSwitchOff` 用了它（`game_sounds_bots.txt`）。
- 为什么 health=6：`0.119×0.6=0.071` 有效 RMS。触发时玩家就站在卡片上（trigger_once `metro_keytrig_*` 就在拾卡点，距离约 ≤100u），radius=420 → 增益 `420/(10×100)=0.42` → 玩家耳边有效 ≈0.030（约 -10dB 于标定），清晰但不刺耳；在 420u 外只剩 0.007。若想更「报喜」改 health 8（0.095）或换双音 `buttons/blip2.wav`。
- radius 420 → SNDLVL 61（与旧实体原来写的 420 一致，只把失效的 1 位数 radius/volume 组合修顺）。

**备选表（门禁类）**：

| 备选 message | health | radius | pitch | spawnflags | 有效 RMS | 何时选 | 依据 |
|---|---|---|---|---|---|---|---|
| `doors/latchunlocked1.wav` | 7 | 420 | 100 | 48 | 0.090×0.7=0.063 | 要更脆、更亮的「金属门扣」两响（官方 DoorHandles.Unlocked3 / Buttons.snd13：vol 0.7 / SNDLVL_75dB / pitch 90-110） | `game_sounds_world.txt` |
| `buttons/blip1.wav` | 3 | 420 | 100 | 48 | 0.345×0.3=0.104 | 「哔」一声的电子门禁（官方 EDIT UI 哔） | `game_sounds_bots.txt` |
| `buttons/blip2.wav` | 4 | 420 | 100 | 48 | 0.157×0.4=0.063 | 双音升调「通过」（官方 EDIT_MARK.Disable 等） | 同上 |
| `buttons/lightswitch2.wav`（=button22，同 MD5） | 5 | 420 | 100 | 48 | 0.088×0.5=0.044 | 极短开关「咔」（官方 Bot.EditSwitchOn / Buttons.snd32） | 同上 |
| `doors/latchlocked2.wav` | 7 | 420 | 100 | 48 | 0.096×0.7=0.067 | 加到「刷错卡/门锁着」的反向提示（官方 DoorHandles.Locked1 / Buttons.snd12） | 同上 |
| `doors/default_locked.wav` | 6 | 420 | 100 | 48 | 0.098×0.6=0.059 | 同上，更闷的「锁着」提示（官方 DoorSound.DefaultLocked vol 0.2 / SNDLVL_75dB） | 同上 |
| `buttons/button11.wav` | 4 | 420 | 100 | 48 | 0.060 | 工业感按键音 | `Buttons.snd11` |
| `doors/door_lock_1.wav` / `buttons/button4.wav` | 5 | 420 | 100 | 48 | 0.035 / 0.041 | **不推荐**：≥0.9s 太长 | — |

### 5.3 参数换算（把选择落到数字）

- `有效 RMS ≈ wav_rms × health/10`（源：`m_dpv.volrun = m_iHealth*10` clamp 100 → 送电 `vol*0.01`）。
- `SNDLVL = int(40 + 20·log10(radius/36))`；`gain(d) ≈ radius/(10·d)`（d≤radius/100 段被压缩钳到 ~1 满幅）。
- 常用档：
  - bell1：h=3→0.075，h=4→0.100，h=5→0.126，h=6→0.151。
  - latchunlocked2：h=5→0.060，h=6→0.071，h=7→0.083，h=8→0.095。
  - latchunlocked1：h=7→0.063，h=8→0.072。
  - blip1：h=2→0.069，h=3→0.104。blip2：h=4→0.063，h=5→0.079。
- 旧「volume 意图」换算（仅供参考）：旧实体写 `volume="6"`（电梯）和 `volume="8"`（门禁）→ 若照 0-10 的旧意图映射成 health=6/8，bell1 会到 0.151（比同图 alarm 还响）、latchunlocked2 0.095；**本学习线不采纳旧 volume 意图**，建议按「同图标定量级」用 4/6（见 §5.1、§5.2）。

### 5.4 若想保留「全塔都能听到」（可选，替代 §5.1 的 radius 方案）

- **方案 A（空间化，推荐）**：`spawnflags=48` + `radius=1200~2000`（SNDLVL 70~74）→ 仍是点声源、有方位；radius 2000 时天台（2220）增益 0.090。
- **方案 B（全局，等价旧设计）**：`spawnflags=49`（=1|16|32）。`Spawn()` L131 `EVERYWHERE` → `SNDLVL_NONE`；`Precache()` 因含 16 不置 `m_fActive`；`PlaySound` 走 `ToggleSound()` 非循环分支 → `SendSound(SND_NOFLAGS)` → `dist_mult=0` → `snd_dma.cpp` L4902-4907 无衰减、无方位；**能用，且不再被 m_fActive 吞**。代价是丢掉方位声像、任何楼层一样响。
- 不要只写 `48` 又把 radius 留空：radius=0 → `ComputeSoundlevel()` 同样给 `SNDLVL_NONE` → 实际等价 everywhere（也是无衰减），与「想只给附近听」的预期相反。

### 5.5 与主代理已写 repo 的只读对照（2026-12-31 读取时点）

只读查看：`repo\tool\lib\city_tower.mjs` L1250-1258、`repo\tool\lib\metro.mjs` L2250-2259 与 L2452-2458。当前写法：

| 实体 | repo 现值 | 本学习线结论 |
|---|---|---|
| city/highrise `city_tower_elevator_bell` | `buttons/bell1.wav` / health 4 / radius 600 / pitch 100 / spawnflags 48 | **一致**（等价于推荐的 `ambient/tones/elev1.wav`，同一 MD5） |
| metro `metro_hub_elevator_bell` | `buttons/bell1.wav` / health 4 / radius 600 / pitch 100 / spawnflags 48 | **一致** |
| metro `metro_keysnd_alley/control` | `buttons/latchunlocked2.wav` / health 6 / radius 420 / pitch 100 / spawnflags 48 | **一致** |

- 两处 repo 注释只提了「缺 16|32 → 开图即循环、PlaySound 被吞」。补充两点更精确的（用于以后写验收/复盘）：① 这 15 个实体 `health` 缺失 → `vol=0`，即使 `m_fActive` 不拦也发不出声（`Activate()` L376 跳过）；② `volume` 键完全无效是源码事实（不是猜测），验证方式见 §1.2。
- metro 注释写「改官方真实存在的 buttons/latchunlocked2.wav」正确。

---

## 6. 验收判据（可执行、可复核）

### 6.1 静态/源码级（构建前即可做，脚本化）

1. 27 张实际地图的 bsp 实体文本里，`ambient_generic` 计数 = 72（不含 9 个 credits 的 `music`=`Event.ScenarioWin`）：
   - 不存在 `volume` 键（grep `\"volume\"` 在 ambient_generic 块内 0 命中）；
   - 所有「被 `PlaySound` 输入触发」的 ambient_generic 满足 `spawnflags & 48 == 48`（即包含 16|32）；
   - 上述 15 个实体的 `health` 非空且 ∈ 1..10；`radius` 非空且 >0（或按 §5.4 明确选 49）；
   - `message` 指向的 wav 都真实存在：对 `left4dead2\sound` 判 `Test-Path` + 或在全部 `pak01` 索引里命中（本学习线已复核 `plats/elevbell1.wav` 5 套 VPK 全无、松文件 0 命中）；
   - `message` 不含 soundscript 名（都含 `.wav` 后缀），且**不在** `plats/churchbell_end.wav` 这种带 `smpl` 循环标记的文件上做单次触发。
2. 产物 VPK 里 `scripts/` 无改动、无新增自定义 wav（依赖官方松文件即可）。

### 6.2 运行日志级

3. 载入 27 张图任一张的 `console.log` 中：
   - **不得**出现 `S_StartSound: Failed to load sound 'plats/elevbell1.wav'`（也不再出现任何 `Failed to load sound`）；
   - 不应出现 `Empty ambient_generic`、`Direct precache of`、`PrecacheScriptSound '...' failed`、`Late precache of`；
   - 可无 `PrecacheSound: ...` 噪声（`sv_showprecachedsounds` 默认关）。
4. 控制台执行 `ent_fire city_tower_elevator_bell PlaySound`（或触发电梯到层）后：`console.log` 无上述 Warning，且能听到铃声。

### 6.3 行为/听感级（游戏内）

5. 到层提示音：电梯到达某层瞬间响 **1 次**（0.69s 铃），不循环、不再开图即响、不跨层反复重播；对 `tier3` 触发源（`OnReachedFloor` → 门/灯输出）无回归。
6. 门禁卡：拾卡触发瞬间响 **1 次** `latchunlocked2` 咔哒（0.47s），紧接着门 `Unlock`+`Open` 的 0.15s 延迟门声，两者不互相截断。
7. 重复触发：同一 ambient 第二次 `PlaySound` 可重播（`NOT_LOOPING` 的 `ToggleSound()` 语义，L851-863）。
8. 音量不压住关键对白/警报：与同图 `*_mech_alarm`、`*_mech_bell` 同框对比（有效 RMS 0.07~0.10 档）。注：**听感/主观音量无法自动验证**，只能靠人工或实录音量统计。

### 6.4 回归

9. `ambient_scan` 重跑：`broken_playsound_ambient == 0`，`loop_ambient` 仍为 18，`total_ambient_generic == 81`。
10. 旧缺陷字段（`volume`）从生成器里彻底删掉，避免被后续模板再带回来。

---

## 7. 未确认项（如实标注）

1. **`m_iHealth` 缺省值**：源码里 `CBaseEntity` 构造器（`game\server\baseentity.cpp` L574 附近）**没有**给 `m_iHealth` 赋值；`DEFINE_KEYFIELD` 也没有默认值（FGD 的 `: 10` 只是 Hammer 默认，不写进 bsp 就不会落盘）。所以「不写 health 时 volrun 一定是 0」依赖分配内存初值为 0（常见但**未在本机实测**）。→ 标「未确认」；但无论取值如何，缺 `plats/elevbell1.wav` 都听不到，结论（必须显式写 health）不依赖它。
2. **`EVERYWHERE`（spawnflags=1）对引擎 `EmitAmbientSound` 的内部处理细节**：源码只证到 `SNDLVL_NONE=0 → dist_mult=0 → bAttenuated=false`（`snd_dma.cpp` L4902-4907），以及 `SND_Spatialize` 里 `ch->radius` 声像插值；更深的混音/压缩影响未逐行追。
3. **听感**：本学习线没有开游戏、没有实际试听；「933Hz 铃像不像电梯铃」「0.071 有没有太小声」属主观判断，**未确认**（仅给可量化的 RMS/包络/频谱）。
4. **`doors/urb_4b_elevator_open.wav` 的双声道 RMS**：量测只取第一声道（`measure_wav_r701.py` 说明）；若要精确比较双声道响度，需按两声道 RMS 重算（本学习线未做，数值偏保守）。
5. **`smpl` 循环标记与引擎实际循环行为**：只从「`IsLooped()` 由音源（wav 数据）决定，`snd_dma.cpp` L4740」+ `churchbell_end.wav` 有 `smpl:36` 推出「单次触发也可能循环」，**没有实机播放验证**；未确认。
6. **是否还有别的官方 wav 更适合「电梯到层」**：本次只在 left4dead2 松文件里按文件名 bell/ding/chime/beep/blip/elev/lift 扫了一遍（≈210 个命中，已筛选），未穷举其它 mod/dlc 新增音效；未确认「最优」。
7. **soundscript 名路线**：源码推得「soundscript 名会让 health/radius/pitch 不生效」，但没做游戏内实机对照；未确认（源码路径清楚，置信度高）。
8. **`snd_showstart` 等调试变量的实际输出格式**：未实测，仅按源码注释。

---

## 8. 置信度

- 上述「源码级」结论（spawnflags 位、health 语义、volume 死键、m_fActive 吞 PlaySound、缺失 wav 日志、radius→SNDLVL→gain、raw .wav vs soundscript、smpl 循环）：**9/10**（逐行读过并引了行号；源码与 FGD 互证）。
- 实测数据（时长、RMS、峰值、包络、频谱、MD5、VPK 索引、全 0 命中）：**10/10**（本机脚本可复跑）。
- 推荐参数（health=4 / radius=600；health=6 / radius=420）：「合理」**8/10**；「听感最优」**6/10（未试听，<7 需标注）**。
- 未确认项里第 1、5 条若被主代理在实机确认，可回填本文件。

---

## 9. 证据清单（`D:\L4D2_Work\_r701_study\tools\`）

| 文件 | 用途 |
|---|---|
| `measure_wav_r701.py` | 量 wav：时长/采样率/位深/峰值/RMS/头尾 50ms/衰减尾长/chunk 列表 → `wav_metrics_r701_study.json`（候选 24 个）+ `wav_metrics_extra_r701.json`（ambient/tones/elev1 + ui beep×5） |
| `wav_spectrum_r701.py` | 频谱侧写：质心、前 3 强频点、前 1s 每 50ms 峰值频率走向 |
| `vpk_probe.py` | 解析 left4dead2/update + dlc1/2/3 的 `pak01_dir.vpk`：查 wav 是否存在（roots）、列 sound 前缀（list）、读 scripts/*.txt 找 soundscript 引用（script） |
| `soundscape_probe.py` | 在 `scripts\soundscapes*.txt` 里按关键词抓 soundscape 上下文 |
| `dump_script_lines.py` | 按行号区间打印 vpk 内 scripts 文本 |
| `evidence\vpk_roots_probe.txt` | 5 套 VPK 里 `plats/elevbell1.wav`/候选均 0 命中；`*elevbell*` 全 NONE |
| `evidence\soundscripts_refs.txt` | 候选 wav 的官方 soundscript 引用（含条目名、channel、volume、soundlevel、pitch） |
| `evidence\soundscape_refs.txt` | `urban.elevator` 等电梯 soundscape 与 `buttons/bell1.wav` 注释调试段 |
| `evidence\wav_md5.txt` | 21 个候选 wav 的 MD5（含 bell1==elev1、button22==lightswitch2） |
| `wav_metrics_r701_study.json` / `wav_metrics_extra_r701.json` | 量测原始数据 |
