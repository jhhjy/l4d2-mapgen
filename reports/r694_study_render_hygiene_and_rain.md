# R694 只读学习线：func_precipitation 可见性与密度 · env_sun / 门 3 分量复核 · SetSpriteRGBA 位打包与钳制 · 非 env_sprite 渲染实体审计规则

- 轮次：R694（只读学习线；不编译、不启动游戏、不改 repo / autopilot / 游戏目录；本轮所有产物仅写入 `D:/L4D2_Work/_r694_study/`）
- 生成时间：2026-12-30
- 源码根：`D:/L4D2_Work/l4d2_src/l4d2_src-main`（下文 `SRC-*` ↔ `R694_来源清单.json`）
- 游戏根：`D:/SteamLibrary/steamapps/common/Left 4 Dead 2`
- 探针：`r694_probe.mjs`（已运行 → `r694_probe_result.json`）、`r694_clamp_ref.mjs`（已运行 → `r694_clamp_ref_result.json`）、`r694_rain_probe.nut`（未执行的 VScript 只读片段）
- 声明：**本轮未启动游戏、未实拍**。所有“可见性/实机判据”均为源码推演 + 静态数据核对，实机验证方案已给出但尚未跑；各项信心指数见第 6 节。[NOTE-02]

---

## 0. 摘要（先看结论）

| # | 结论 | 依据 |
|---|------|------|
| 1 | `func_precipitation` 没有 `density` 键；BSP 里写 `density 60` 会被静默忽略。真正的密度通道是 `m_clrRender.a`：客户端 `m_flDensity = RemapVal(GetRenderAlpha(), 0, 100, 0, 1)`，**不 clamp**；`renderamt=140` → `m_flDensity=1.4`，发射系数 `0.0014`（是文档 100% 的 1.4 倍）。 | [SRC-01][SRC-20][SRC-21][SRC-06] |
| 2 | `preciptype` 0=雨 / 1=雪 / 2=灰 的颜色**硬编码**（雨雪为白色 + `r_rainalpha^r_rainalphapow`；灰为随机灰 125..225），实体 rendercolor RGB 不被读取；只有 **3=Snowfall** 读 RGB，且 alpha 被 `clamp(0..100)`；**4..8 粒子型**只把 alpha（乘 `r_RainParticleDensity`）当密度用，RGB 不读。 | [SRC-26][SRC-35][SRC-37][SRC-38][SRC-36] |
| 3 | “有 alpha 也可能看不见雨”的 5 个断点：final alpha=0；`r_RainSimulate`/`r_DrawRain` 被关；发射射线撞到**非 SURF_SKY** brush 被 `continue`（室内天花板挡死）；玩家不在发射盒（体积∩以玩家为中心 1500×1500）内；雨丝本身太细太淡（宽 0.5、0.1s、近距 α≈0.48）。 | [SRC-30][SRC-32][SRC-34][SRC-26][SRC-27] |
| 4 | `env_sun` 与 `prop_door_rotating_checkpoint` 的 3 分量 rendercolor（第 4 值补 0 → alpha=0）**当前运行时无害**：env_sun 只读 `GetRenderColor()` 的 color24 RGB；checkpoint 门默认 `render_mode=0 (Normal)` 时 `ComputeRenderAlpha` 强制 255。**但**一旦给它们加混合类 rendermode（1/2/4/5/7/9）alpha=0 会让 alpha 真正生效 → 推荐统一写 4 分量（`R G B 255`）。 | [SRC-39][SRC-40][SRC-43][SRC-15][SRC-14] |
| 5 | `R656/R661_SetSpriteRGBA` 的 `r + g*256 + b*65536 - 16777216` 与 `0xFF000000|(b<<16)|(g<<8)|r` 在 0..255 整数域内**逐位等价**（16,777,216 组穷举 0 不一致）；现行 `ClampByte` 已夹 0..255 但**未取整**，浮点输入会出偏（127.9→128、1.5→2）；建议 `v.tointeger()` 后再夹。 | [DATA-01][DATA-05][SRC-47][SRC-48][SRC-49][SRC-50][REPO-01][REPO-02] |
| 6 | 36 张 BSP 现状：带渲染键实体 114（env_sprite 72 全合规、env_steam 8 全 4 分量、env_sun 4/7 为 3 分量、checkpoint 门 29/35 为 3 分量、func_precipitation 1 条为旧键 `3 分量 rendercolor + renderamt 140 + density 60`）；`final_packages/maze_campaign.vpk` 仍是旧键，repo 生成源已改 4 分量待重打包复扫。 | [DATA-02][REPO-03] |
| 7 | 审计脚本可复用规则：见第 4 节规则矩阵与 P0–P3 优先级；现行 `audit_render_entities.py` 覆盖了大部分，建议补齐 5 个缺口（见 §4.3）。 | [REPO-04] |

---

## 1. `func_precipitation`：源码核实

### 1.1 服务端 `CPrecipitation`：只有三个键，没有 `density`

```cpp
// game/server/effects.cpp:1492-1505  [SRC-01][SRC-02]
LINK_ENTITY_TO_CLASS( func_precipitation, CPrecipitation );
BEGIN_DATADESC( CPrecipitation )
	DEFINE_KEYFIELD( m_nPrecipType, FIELD_INTEGER, "preciptype" ),
	DEFINE_KEYFIELD( m_minSpeed, FIELD_FLOAT, "minSpeed" ),
	DEFINE_KEYFIELD( m_maxSpeed, FIELD_FLOAT, "maxSpeed" ),
END_DATADESC()
IMPLEMENT_SERVERCLASS_ST( CPrecipitation, DT_Precipitation)
	SendPropInt( SENDINFO( m_nPrecipType ), Q_log2( NUM_PRECIPITATION_TYPES ) + 1, SPROP_UNSIGNED ),
	SendPropFloat( SENDINFO( m_minSpeed ) ),
	SendPropFloat( SENDINFO( m_maxSpeed ) ),
END_SEND_TABLE()
```

- 构造函数默认值：`m_nPrecipType = RAIN(0)`、`m_minSpeed=25`、`m_maxSpeed=35`（[SRC-03]）。
- `Spawn()`（[SRC-05]）要点：
  - `SetTransmitState( FL_EDICT_PVSCHECK )`（:1523）；而 `UpdateTransmitState()` 返回 `FL_EDICT_ALWAYS`（:1515-1518）[SRC-04]——两处状态不同，属于引擎遗留小矛盾（不影响字段下发）。
  - `SetModel( STRING( GetModelName() ) )`（:1532）：实体体积由 brush 模型决定，客户端 `WorldAlignMins/Maxs` 用它算发射盒。
  - 越界归一：`if ( m_nPrecipType < 0 || m_nPrecipType > NUM_PRECIPITATION_TYPES ) m_nPrecipType = RAIN;`（:1547-1548）。枚举值 `NUM_PRECIPITATION_TYPES = 9`（[SRC-18]），故**存在 off-by-one**：`preciptype=9` 不会被归一成 RAIN，而是进入客户端 `IsNewParticlePrecipitation()` 的 `default` 分支，走粒子型默认 `rain/rain_outer`（[SRC-29][SRC-36]）。
  - 末尾强制 `m_nRenderMode = kRenderEnvironmental`（:1550，值 10）——所以任何成品里的 `func_precipitation` 最终 mode 都是 10，即使 BSP 没写 rendermode。
- 基类 `DT_BaseEntity` 下发 `m_nRenderFX / m_nRenderMode / m_clrRender`（[SRC-07]）；`m_clrRender` 是 32bit `SPROP_UNSIGNED` + `SendProxy_Color32ToInt32`。所以 rendercolor / renderamt 走的是**基类通用 KeyValue**，不在 `CPrecipitation` 的 datadesc 里。
- `density` 键：`CPrecipitation` datadesc 无此键，基类 KeyValue 走到 datamap 查找未命中即返回 false 并被上层忽略（[SRC-39] :441-448 与 :296-305）。源码里 `"density"` 键属于 `env_bubbles`（effects.cpp:87）和 `env_embers`（effects.cpp:1762）——旧注释写“旧 CSmokeStack 键”也不精确，但“无效键”结论不变（[SRC-06]）。
- FGD 侧一致：`base.fgd:6017-6039` 给 `func_precipitation` 的字段只有 `renderamt(integer) : "Density (0-100%)" : 100`、`rendercolor(color255)`、`preciptype 0..8`、`minSpeed/maxSpeed (snowfall only)`，**无 density**（[FGD-01]）。`func_precipitation_blocker` 单独成类（[FGD-02]），当前 36 张 BSP 里 0 个。

### 1.2 客户端：`m_clrRender.a → m_flDensity` 链路（成立）

1. 网络接收：`RecvPropInt(RECVINFO(m_clrRender), 0, RecvProxy_ClrRender)`（[SRC-08]），`RecvProxy_ClrRender` 拆 `color32 c` → `SetRenderColor(c.r,c.g,c.b)` + `SetRenderAlpha(c.a)`（[SRC-08] :500-508）。
2. `SetRenderAlpha(byte a)`（[SRC-09] :1443-1450）：当 `m_clrRender.GetA() != a` 时写 `m_clrRender.SetA(a)` 并 `m_pClientAlphaProperty->SetAlphaModulation(a)`；`GetRenderAlpha()` 直接返回 `m_pClientAlphaProperty->GetAlphaModulation()`（:1452-1455）。`GetAlphaModulation()` 返回 `m_nAlpha`（[SRC-16] :87-90）。
3. `CClient_Precipitation::OnDataChanged`（[SRC-20] :422）：

```cpp
m_flDensity = RemapVal( GetRenderAlpha(), 0, 100, 0, 1 );
```

`RemapVal` 公式为 `C + (D - C) * (val - A) / (B - A)`，**没有 clamp**（[SRC-21] :484-490）。因此：
- `alpha=0` → `m_flDensity=0` → 密度 0（雨停）；
- `alpha=100` → 1.0（FGD 文档上限）；
- `alpha=140` → **1.4**；`alpha=255` → 2.55（上限）。
- 客户端接收表只多收 `m_nPrecipType/m_minSpeed/m_maxSpeed`（[SRC-19] :307-311）。

### 1.3 雨（preciptype=0）的发射：面积 × 密度 × dt

`EmitParticles()`（[SRC-32][SRC-33][SRC-34]）：

```cpp
// c_effects.cpp:1614, 1621-1633, 1637-1638
Vector vPlayerCenter = pPlayer->WorldSpaceCenter();
if( fTimeDelta > 0.075f ) fTimeDelta = 0.075f;
float density = m_flDensity * 0.001;
if (density > 0.01f) density = 0.01f;          // alpha≤255 ⇒ density≤0.00255，此 cap 实际永不触发
float fParticles = size[0] * size[1] * density * fTimeDelta + m_Remainder;
int cParticles = (int)fParticles;
m_Remainder = fParticles - cParticles;
VectorCopy( s_WindVector, vel ); vel[2] -= GetSpeed();   // GetSpeed()=r_rainspeed=600 [SRC-24]
```

- 发射盒 `ComputeEmissionArea()`（[SRC-30] :945-996）：以玩家脚位为中心、边长 `r_RainRadius`（默认 1500）的正方形（XY）与实体体积 `WorldAlignMins/Maxs` 求交；如果两者 XY 不相交直接返回 false（不下雨）；Z 用 `emissionHeight = MIN(vMaxs.z, origin.z + 512)`。`r_RainHack=1` 时改用世界 bounds。
- 每粒生成（:1641-1706）：水平速度随机 ±`r_RainSideVel`（默认 10）；XY 在发射盒随机；`vPlayerHeight.z = vPlayerCenter.z`（玩家站立时 ≈ 脚位 +36）；先 `ParticleIsBlocked` 查 `func_precipitation_blocker` 体积（[SRC-33] 及 :156-168）；再 `UTIL_TraceLine(vPlayerHeight, vParticlePos, MASK_SOLID_BRUSHONLY)`（:1673）：
  - 命中 `SURF_SKY` → 在交点生成（:1677-1679）；
  - 命中其它 brush → `continue` 不生成（:1685-1691）；
  - 未命中（fraction==1）→ 在发射高度生成。
- 粒子寿命：`m_flMaxLifetime = fabs((spawnZ - endZ) / velocity.z)`（[SRC-31] :1595），`endZ = vPlayerHeight.z`（:1696），所以 ≈ (发射高度 − 玩家中心高度)/600。
- `Simulate()`（[SRC-25]）里 `r_RainSimulate==0` 直接 return（不发也不推进）；`m_Lifetime` 仅由体积高度/速度算出（:578-581）。

**实况算例（maze_c1 `maze_rain`，来自 [DATA-01] 的 BSP 模型读取）**
- 体积 bounds：`mins(-400,-400,420)`、`maxs(4240,4240,440)` → XY 4640×4640、Z 厚 20（`dumps` 见 `r694_probe_result.json`）。
- 旧包键：`rendercolor="180 200 230"`（3 分量）、`renderamt="140"`、`preciptype="0"`、`density="60"`（无效）；BSP 键序 `... rendercolor → renderamt ...` → 最终 `rgba=[180,200,230,140]`，`m_flDensity=1.4`。
- 理论发射（玩家在体积内 XY、无遮挡）：`size=1500×1500=2,250,000`（小于体积 4640×4640，取 1500 盒）→ `2.25e6 × 1.4e-3 = 3150 粒/秒`；60fps ≈ 52.5 粒/帧；dt 上限 0.075s → 单帧最多 236.25 粒（低帧率时补量，但不超过 cap）。
- 若玩家站在 z=4 地面（地面高度取自生成源注释“z 380~404 顶棚 / 走廊 H=400”，仅作示例）：玩家中心 z≈40，`emissionHeight=min(440, 4+512)=440`，下落高度 400 → 寿命 400/600≈0.667s → 稳态雨丝数上界 ≈ 3150×0.667 ≈ **2100 条**（未计遮挡跳过）。
- 若 `renderamt=100`：2250 粒/秒 → 37.5 粒/帧 → 稳态 ≈ 1500 条。**140 不是“超上限”，而是按公式线性放大到 1.4×**（源码不 clamp，只有密度 cap 0.01 兜底）。

### 1.4 渲染路径：为什么“有 alpha 却可能看不见雨”

`RenderParticle()`（[SRC-26] :626-703）与 `Render()`（[SRC-27] :722-741, 787-791）：

```cpp
// :690-703（雨/雪共用）
float flAlpha = r_rainalpha.GetFloat();                 // 默认 0.4 [SRC-24]
float flWidth = GetWidth();                             // r_rainwidth=0.5
float flScreenSpaceWidth = flWidth * m_flHalfScreenWidth / -start.z;  // m_flHalfScreenWidth = ScreenWidth()/2 (像素) [SRC-25]:558
if ( flScreenSpaceWidth < MIN_SCREENSPACE_RAIN_WIDTH )  // =1px [SRC-22]:48
{
    flAlpha *= flScreenSpaceWidth / MIN_SCREENSPACE_RAIN_WIDTH;
    flWidth = MIN_SCREENSPACE_RAIN_WIDTH * -start.z / m_flHalfScreenWidth;
}
flAlpha = pow( flAlpha, r_rainalphapow.GetFloat() );    // 默认 0.8
float flColor[4] = { 1, 1, 1, flAlpha };                // 硬编码白色
Tracer_Draw( &mb, start, delta, flWidth, flColor, 1 );
```

- 近距单根雨丝 alpha = `0.4^0.8 ≈ 0.480`；1280 宽、fov 90 时 `flHalfScreenWidth=640`，`0.5*640/d < 1` → d > **320u** 开始按 `(320/d)` 衰减后开 0.8 次方：640u ≈ 0.276，1500u ≈ 0.14（源码公式推算，未实拍；`m_flHalfScreenWidth` 实值见 :558）。
- 长度：`GetLength()*m_Ramp`（:647-663）；雨 `m_InitialRamp=1.0`、`r_rainlength=0.1`、速度 600 → 单条约 60u（[SRC-28][SRC-24]）。
- `Render()` 守卫（[SRC-27]）：`r_DrawRain==0` 直接 return；`IsNewParticlePrecipitation()`（4..8）走粒子系统、不走雨丝；`VIEW_MONITOR`/反射/折射返回；`ASH(2)` 直接 return（灰由 `AshDebrisEffect("ashtray")` 自绘制）。
- `Precache()`（[SRC-28] :832-865）：雨材质 `particle/rain`、雪 `particle/snow`；`m_Color[0..2]=1`（白色，渲染路径里其实用的是 `RenderParticle` 里的 `flColor`）。
- 材质（pak01 只读读取，[DATA-04]）：`materials/particle/rain.vmt` = `UnlitGeneric { $translucent 1; $basetexture "particle/rain"; $vertexcolor 1; $vertexalpha 1; "srgb?$alpha" ".2" }`；`snow.vmt` 用 `particle/ashes` 贴图。**不受 sv_cheats 之外的材质开关影响**，`r_DrawRain` 才是渲染总开关。

**结论**：雨（0）与雪（1）的可见性由 `r_DrawRain`、粒子是否被生成（Simulate+遮挡）、雨丝本身极细（0.5u→远距 1px 保底）与很淡（≤0.48）共同决定；`rendercolor` 的 RGB 只用于其它渲染管线的“颜色”，对雨/雪完全无效——3 分量导致 alpha=0 的情形只通过 `m_flDensity=0` 让雨“发射量 0”而消失，而不是把雨染黑。

### 1.5 `preciptype` 颜色 / 密度来源对照

| preciptype | 名称 | 可见性实现 | RGB 来源 | 密度/透明度来源 | 实体 rendercolor 是否被读 |
|---|---|---|---|---|---|
| 0 | Rain | `RenderParticle` 雨丝 + `SimulateRain`（[SRC-26][SRC-25]） | 硬编码 `{1,1,1,α}`（[SRC-26]:702） | `alpha→m_flDensity→发射数`；单根 α=`r_rainalpha^pow`（[SRC-20][SRC-26]） | **否**（仅 alpha 当密度） |
| 1 | Snow | 同 `RenderParticle` 的雪分支（螺旋、`m_InitialRamp=0.6`，[SRC-28]:839-843） | 硬编码白（同一 :702） | 同上 | **否**（仅 alpha 当密度） |
| 2 | Ash | `CreateAshParticle` + `AshDebrisEffect("ashtray")`；192/s 发射、15/s 视线检测；**仅当玩家视线 trace 命中本实体体积才激活**（[SRC-35]:1086-1098） | 随机灰 `RandomInt(125,225)`（[SRC-35]:1196-1199）；1/250 为 ember 材质 | startAlpha=255（:1204）；**不读 m_flDensity** | **否**（alpha 也无效） |
| 3 | Snowfall | `CSnowFallManager`（[SRC-37][SRC-38]） | `r_SnowColorRed/Green/Blue`（150/175/200，[SRC-23]:326-328）**随后被 `pEnt->GetRenderColor()` 的 color24 RGB 覆盖**（[SRC-38]:2903-2909） | `density=clamp(GetRenderAlpha(),0,100)`，timer rate=`500*density*0.01`（[SRC-37]:2632-2636）；生命周期 alpha `r_SnowStartAlpha(25)→r_SnowEndAlpha(255)`（:2915-2916）；总数上限 `r_SnowParticles=500`（[SRC-23]:314）；速度可用实体 `minSpeed/maxSpeed` 覆盖（[SRC-38]:2875-2886） | **只在此类型读 RGB**；alpha 被 clamp 到 0..100 当密度 |
| 4..8 | Particle Rain / Ash / Rain Storm / Bugs / Smoke | `InitializeParticlePrecip` 选择 CP 定义（ash、ash_outer、rain_storm/rain_storm_screen/rain_storm_outer、bugs_precipitation、smoke_precipitation、default rain/rain_outer；[SRC-36]:1365-1400） | **由粒子系统文件自身决定**（实体 RGB 不读） | 控制点 3 = `Vector(r_RainParticleDensity,0,0) * m_flDensity`（[SRC-36]:1282,1539,1555）→ 只吃 alpha | **否** |

### 1.6 `renderamt` 0..100 与 140 的实际影响；键序与无效键

- 文档 0..100（FGD :6020 [FGD-01]）对应 `m_flDensity 0..1`；写 **140** = 1.4，发射量按 §1.3 线性 +40%，**合法且不截断**（`RemapVal` 无 clamp，`density=0.0014` 也未触 0.01 cap）。写 >255 不可能：`m_clrRender.a` 是 byte，网络/解析处会截成 byte。
- **键序**（`baseentity_shared.cpp` :296-305 按 BSP 原序逐键 `KeyValue`，[SRC-39]）：`rendercolor` 走 `V_StringToColor32`（[SRC-40] :2510-2544），缺项补 0 → 3 分量第 4 值 = 0 → `SetRenderAlpha(0)`；随后若出现 `renderamt` 再覆盖 alpha。`V_StringToColor32` 里 `color->a = tmp[3]`，`color32` 成员是 `byte`，负值/越界按 byte 截断。
  - 结论：**3 分量 rendercolor 只有在后面还有 `renderamt`（或 rendercolor 出现在前面、renderamt 在后）时才安全**；一旦 VBSP 重排键序把 `renderamt` 排到前面而 rendercolor 仍是 3 分量 → final alpha=0 → 雨停。所以 `rendercolor` 写 4 分量、第 4 值=renderamt 是抗键序加固（R694 已入生成源 [REPO-03]）。
- `renderamt` 越界（>255 / 负数）：`Q_atoi` 后传给 `SetRenderAlpha(byte)` 隐式截断为低 8 位（如 256→0！），静态审计应模拟 byte 截断（现行审计脚本 `_int_byte` 已做 &0xFF [REPO-04]:114-119，但 >100 提示取了原始整数，小瑕疵见 §4.3）。
- `density` 键：静默忽略（§1.1）。`maze_c1` 旧包里 `density 60` 对结果零影响。
- `m_nRenderMode` 最终 = 10（kRenderEnvironmental）由服务端强制（[SRC-05]:1550）；在客户端 alpha 属性计算里 `kRenderEnvironmental` 是“返回 0”的 special case（[SRC-15]:159-160），但那只是**通用模型绘制 blend**用的 alpha；雨/雪/灰/雪花的体现完全不使用 `DrawModel` 的 blend，而是直接用 `GetRenderAlpha()`（即 `m_nAlpha`）做密度。所以“mode=10 而且 alpha 被当密度用”与“环境模式 alpha=0”并不冲突。

### 1.7 ConVar 全表（`c_effects.cpp`，全部 `FCVAR_CHEAT`，[SRC-22][SRC-23][SRC-24]）

| ConVar | 默认 | 作用 |
|---|---|---|
| `cl_winddir` / `cl_windspeed` | 0 / 0 | 风向/风速（默认无风，雨垂直下落） |
| `r_RainSplashPercentage` | 20 | 雨落地水花概率 |
| `r_RainParticleDensity` | 1 | 4..8 粒子型密度倍数（乘 `m_flDensity`） |
| `r_RainAllowInSplitScreen` | 1 | 分屏允许雨 |
| `r_RainHack` | 0 | 1=发射盒改用世界 bounds |
| `r_RainRadius` | 1500 | 玩家周围发射盒边长 |
| `r_RainSideVel` | 10 | 雨丝水平扰动速度 |
| `r_RainCheck` | 0 | IsInAir 检查（性能优化开关） |
| `r_RainSimulate` | 1 | 0=不发射/不模拟（tracers=0） |
| `r_DrawRain` | 1 | 0=不绘制雨/雪 |
| `r_RainProfile` | 0 | 1=Con_NPrintf 15/16 打印模拟微秒与 **tracers 数**（:614-618, :787-790） |
| `r_RainDebugDuration` | 0 | >0 秒数=绘制 debug 线：红=被挡（continue），蓝=命中天空（生成），绿=粒子落点连线（:1659-1704） |
| `r_raindensity` | 0.001 | **死变量**：`s_raindensity` 声明于 [SRC-24]:399，源码中无读取（实际系数硬编码 0.001，[SRC-32]:1625） |
| `r_rainwidth` | 0.5 | 雨丝世界宽度 |
| `r_rainlength` | 0.1 | 雨丝长度（秒×速度） |
| `r_rainspeed` | 600 | 下落速度（u/s） |
| `r_rainalpha` | 0.4 | 雨/雪基础 alpha（再 ^pow） |
| `r_rainalphapow` | 0.8 | alpha 幂次 |
| `r_SnowEnable` / `r_SnowParticles` | 1 / 500 | Snowfall 开关 / 粒子上限 |
| `r_SnowStartAlpha` / `r_SnowEndAlpha` | 25 / 255 | Snowfall 生命周期 alpha |
| `r_SnowColorRed/Green/Blue` | 150/175/200 | Snowfall 默认色（会被实体 RGB 覆盖） |
| `r_SnowFallSpeed` | 1.5 | Snowfall 速度系数（实体 minSpeed/maxSpeed 优先） |

出货 DLL 旁证（只读字符串扫描，[DATA-03]）：`left4dead2/bin/client.dll` 命中全部上述 r_Rain*/r_rain*/r_Snow*/cl_wind* 名称、两条 `Con_NPrintf` 串以及 `particle/rain`、`particle/snow`；`server.dll` 命中 `func_precipitation`/`func_precipitation_blocker`/`preciptype`/`minSpeed`/`maxSpeed`/`CPrecipitation`。→ 源码与出货二进制口径一致。

### 1.8 实机验证方案（不 setpos；本轮未执行）

**前置**：按偏好先读 `D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/console.log` 尾部确认无严重报错，再启键控/抓图。
**启动参数建议**（所有 r_Rain*/r_rain* 是 FCVAR_CHEAT，必须 `sv_cheats 1`）：
`+sv_cheats 1 +r_RainProfile 1 +r_DrawRain 1 +r_RainSimulate 1 +r_RainDebugDuration 2 +map maze_c1 coop`（用现有 `capture-game.ps1` 流程，参考 `_r693_work/r693_fx_probe.py` 的注入方式 [REPO-07]：临时目录拷 BSP + 注入 `logic_script`（内容取 `r694_rain_probe.nut`）+ `point_viewcontrol`，**禁止 setpos**，机位用 TraceLine 避遮挡选出）。

| 判据 | 观察点 | 通过条件（预期） | 备注 |
|---|---|---|---|
| A 数值链路 | console 日志 `[R694_RAIN] PRECIP ...`（由 `r694_rain_probe.nut` 打印） | `type=0`、`mode=10`、`a=140`（旧包）或 `a=140`（新包）→ 说明 alpha 已下发且 `m_flDensity=1.4`；若 `a=0` 立即判定“密度 0 不下雨” | `NetProps.GetPropInt` 若读不到某字段会返回哨兵 `-999999`，日志可辨认 |
| B 发射/渲染计数 | `r_RainProfile 1` 时开发覆盖屏 `Con_NPrintf(15/16)`：`Rain simulation: %du (%d tracers)`、`Rain render : %du`（[SRC-25]:614-618、[SRC-27]:787-790） | `tracers > 0`（无遮挡理论 ≈2000 级）→ 粒子确实在生成；`tracers=0` → 要么 alpha=0/`r_RainSimulate 0`，要么**全被非 SURF_SKY brush 挡死** | Con_NPrintf 是否出现在 1280×720 窗口抓图里未实机确认；若截不到，用判据 C 替代 |
| C A/B 截图差 | 同一固定机位（point_viewcontrol 不动）拍 `r_DrawRain 1` 与 `r_DrawRain 0` 两张 | 两图差异（像素差比例/差异图）明显 > 压缩噪声 → 雨在渲染；无差异 → 不可见 | 机位建议：站在体积内部、朝上或平视远处（不 setpos，用现有 capture 机位选择） |
| D 遮挡根因 | `r_RainDebugDuration 2` 的 debugoverlay 线（[SRC-34]:1659-1704） | 出现**蓝线**（命中 SURF_SKY 生成）或**绿线**（已生成粒子落点）→ 有雨；全是**红线** → 天花板/顶板为非 SURF_SKY brush 把发射全 `continue` 了，需开天窗/把顶板面标 SKY/或把体积下移/加 blocker 设计 | 这是“有 alpha 却看不到雨”的最常见真因 |
| E 位置/面积 | `[R694_RAIN] PLAYER origin=...` 与体积 bounds `(-400,-400,420)..(4240,4240,440)` 对照 | 玩家 XY 需落在体积 XY ± (1500/2 之外可交叠) 内，否则 `ComputeEmissionArea` 返回 false；玩家中心 z 需远低于 440 | 体积顶 440 与“走廊 H=400 / 顶棚 380~404”很接近，**极可能被顶棚挡死**（风险提示，需实机判据 D 确认） |

**已识别的实机风险（提前写进结论）**：maze 是室内迷宫，生成源注释也写“洞窟/机关/地下有顶板”；雨体积在 z 420..440、顶棚在 z≈380~404。若顶棚 brush 顶面不是 `SURF_SKY`，从玩家中心向上 trace 到发射点会全部命中顶棚 → 全部 `continue` → 即使 `a=140` 也 **0 条雨丝**。因此 R694 的实机线第一件事应是判据 D（红/蓝线）或 B（tracers 计数）。

---

## 2. `env_sun` 与 `prop_door_rotating_checkpoint` 的 3 分量 rendercolor 复核

### 2.1 通用键解析：3 分量 → 第 4 值补 0 → alpha=0

- BSP 键按**原序**逐键 `KeyValue`（[SRC-39] :296-305）。
- `rendercolor` → `V_StringToColor32(&tmp, szValue)` → `SetRenderColor(tmp.r,g,b)` + `SetRenderAlpha(tmp.a)`（[SRC-39] :323-330）。
- `V_StringToIntArray` 逐段 `atoi`，未写满的槽**补 0**（[SRC-40] :2510-2534）；`V_StringToColor32` 取 `tmp[0..3]`（:2536-2544）→ 3 分量 `"255 214 166"` → `a=0`。
- `renderamt` → `SetRenderAlpha(Q_atoi(...))`（[SRC-39] :332-336）。
- 附注：`CNetworkColor32Base::Init(r,g,b)` 的 3 参版本不清 alpha（[SRC-41]），但 `V_StringToColor32` 走的是逐通道整写（[SRC-40]），所以 3 分量仍会得到 `a=0`。
- 所以 3 分量且无 renderamt（或 renderamt 在前）→ 最终 `m_clrRender.a=0`。R693 的 `simulate_rgba` 与 R694 探测结果同口径（[DATA-02]）。

### 2.2 `env_sun`：alpha 从不被读取 → 3 分量无害

- 类定义：`server/sun.cpp:67` `LINK_ENTITY_TO_CLASS( env_sun, CSun )`；`DT_Sun` 的 SendTable 单独发 `m_clrRender`（32bit）与 `m_clrOverlay`（[SRC-42]:54-62）。
- **更正 R693**：`server/sun.cpp:70-94` 的 datadesc **没有** `m_clrRender` 的 keyfield；:78 是 `DEFINE_KEYFIELD( m_clrOverlay, FIELD_COLOR32, "overlaycolor" )`（[SRC-42]:78）。`rendercolor` 实际走基类 KeyValue（同 §2.1）。R693 来源清单里“SRC-56 说 sun.cpp:78 是 m_clrRender”不准确（[NOTE-01]）。
- 客户端 `C_Sun`（[SRC-43]）：`RecvPropInt(RECVINFO(m_clrRender),0,RecvProxy_Int32ToColor32)`（:23）；`OnDataChanged` 里 `color24 c = GetRenderColor();`（:59）—— `GetRenderColor()` 只返回 `{r,g,b}`（[SRC-14] `c_baseentity.h:2343-2347`），然后按 `maxComponent` 归一化 hue（:60-76）。**全文件不调用 `GetRenderAlpha()`**（grep 无命中）。
- 结论：env_sun 的 alpha=0 **无任何运行时影响**，RGB 照常生效；3 分量安全。卫生建议：统一写 `rendercolor "R G B 255"`（或 `R G B 0`，但 255 更不易在将来被误当透明度）；不要给它加 `renderamt`/`rendermode`（加了也没用，但会污染审计）。
- FGD：`base.fgd:1128-1152` 给 `rendercolor(color255) : "Sun Color (R G B)" : "100 80 80"` 与 `overlaycolor`（[FGD-03]）——FGD 本身就是“R G B”语义。
- 现状（[DATA-02]）：7 个 env_sun 中 4 个带 3 分量：`island_c1/c2 rendercolor="255 214 166"`、`wheat_c1/c2 rendercolor="255 195 140"`，均无 renderamt、无 rendermode；`bridge_c1/c2/c3` 无 rendercolor 键（默认 255,255,255,255；`_overlaycolor "255 245 220"`）。

### 2.3 `prop_door_rotating_checkpoint`：Normal 模式 alpha 被强制 255/忽略 → 3 分量无害，但有条件性风险

- 服务端：`props.cpp:7976-7995` `CPropDoorRotatingCheckpoint : CPropDoorRotating`，datadesc（:8024-8027）只有 `m_hasUnlockSequence` 与 `UnlockThink`，无渲染键逻辑；FGD：`left4dead2.fgd:722-725` 继承 `prop_door_rotating`（`base.fgd:3992`，base 里有 `BaseFadeProp`/`Glow`，无固定 RenderFields）[SRC-44][FGD-04]。
- 客户端：`c_props.h:49` `class C_BasePropDoor : public C_DynamicProp`、`:113` `class C_PropDoorRotatingCheckpoint : public C_BasePropDoor`、`:71` `C_BasePropDoor::IsAbleToGlow() { return false; }`、`:142` checkpoint 的 `IsAbleToGlow() { return !IsExitDoor(); }`（[SRC-45]）；`c_props.cpp:486-491` 注册客户端类（[SRC-46]）。
- 关键 alpha 计算（[SRC-15] `clientalphaproperty.cpp:157-248`）：

```cpp
uint8 CClientAlphaProperty::ComputeRenderAlpha( ) const
{
    if ( m_nRenderMode == kRenderNone || m_nRenderMode == kRenderEnvironmental )
        return 0;                              // :159-160
    ...
    case kRenderFxNone:
        blend = ( m_nRenderMode == kRenderNormal ) ? 255 : m_nAlpha;   // :234-236
    ...
    blend = clamp( blend, 0, 255 );             // :240
    return blend;
```

  门没有 `rendermode` 键 → 默认 `m_nRenderMode=0 (kRenderNormal)` → `blend=255`，**`m_nAlpha`（=m_clrRender.a=0）被忽略**。
- 叶子系统算实例 alpha 用 `pAlphaProp->ComputeRenderAlpha()`（[SRC-17] `clientleafsystem.cpp:2219`），模型绘制 `SetBlend(instance.m_nAlpha/255)`（[SRC-12] `c_baseentity.cpp:2307-2322`）→ 0 不会出现，门正常不透明。
- `C_BaseEntity::IsVisible` 的 alpha 剔除仅在 `GetRenderMode() > kRenderNormal && GetRenderAlpha()==0`（[SRC-11]:1844）→ Normal 模式不触发。
- `GetColorModulation` 只用 RGB（[SRC-13]:3650-3655）；门 `rendercolor "255 255 255"` RGB=255 → 调制 1.0，不染色。3 分量安全。
- **条件性风险**：若将来给门写 `rendermode 5/2/1/4/7/9`（如做半透明玻璃门）→ 客户端 `SetRenderMode` 会把新 mode 写进 alpha property（[SRC-10] `c_baseentity.cpp:5533-5540`），`ComputeRenderAlpha` 改走 `m_nAlpha`（=0）→ 门彻底不可见（且 `IsVisible` 也会把它剔掉）。因此卫生建议：**统一写 4 分量 `rendercolor "255 255 255 255"`**；如果要改混合模式，必须同时把第 4 值与 `renderamt` 写成目标 alpha。
- 现状（[DATA-02]）：35 个 checkpoint 门，29 个带 3 分量 rendercolor（city 6、highrise 6、metro 6、island 5（2+2+1）、wheat 6），全为 `"255 255 255"`、无 renderamt、无 rendermode；cruise 3、skyisle 3 完全无渲染键。

### 2.4 现状清点（36 张 BSP，[DATA-02]）

| 类 | 总数 | 带渲染键 | 分量/模式分布 | 结论 |
|---|---|---|---|---|
| env_sprite | 72 | 72 | 全 4 分量、全有 renderamt、全 rm=5 | 合规（R693 修复已入源） |
| env_glow | 0 | 0 | — | 已清零 |
| env_steam | 8（maze_c1/c3 各 4） | 8 | 全 4 分量 `"170 190 210 255"`、无 renderamt、mode 0、InitialState=1/Type=0/Rate=12/Speed=80 | 合规 |
| func_precipitation | 1（maze_c1） | 1 | 3 分量 + `renderamt=140` + 无效 `density=60`、preciptype 0 | 旧包键；alpha=140 生效，但需重打包后复扫确认 4 分量新键 |
| env_sun | 7（bridge 3 无键） | 4 | 4 个 3 分量、mode 0、无 renderamt、alpha=0 | 无害（§2.2） |
| prop_door_rotating_checkpoint | 35（cruise/skyisle 无键） | 29 | 29 个 3 分量 `"255 255 255"`、mode 0、无 renderamt、alpha=0 | 无害（§2.3），建议 4 分量 |
| prop_door_rotating | 6 | 0（无渲染键） | — | 未入现行审计分支（见 §4.3） |
| func_brush | 367 | 0（无渲染键） | — | 合规 |
| func_precipitation_blocker | 0 | — | — | 无 |

合计带渲染键实体 **114**，与 R693 主代理审计 `total_flagged=114` 一致（[DATA-02]）。

---

## 3. R656 / R661 `SetSpriteRGBA` 位打包与 0..255 clamp

### 3.1 公式与等价性

仓库现行三处（[REPO-01][REPO-02]）：
- `repo/tool/lib/mechanisms.mjs:72-78` `R656_ClampByte`、`:80-102` `R656_SetSpriteRGBA`（第 85 行 `local packed = cr + cg * 256 + cb * 65536 - 16777216;`，:89 `NetProps.SetPropInt(e, "m_clrRender", packed)`，:93 `m_nBrightness=255`）；
- `mechanisms.mjs:365-371` `R656_SkyClampByte`、`:373-395` `R656_SetSpriteRGBA`（:378 打包、:382/:386 同上）；
- `repo/tool/vscripts/metro_gameplay.nut:47-53` `R661_ClampByte`、`:55-74` `R661_SetSpriteRGBA`（:60 打包；:64-65 NetProps；兜底 :70-72 `EntFire Color*Value` 用已 clamp 的 cr/cg/cb）。

等价性：Squirrel 32 位 `SQInteger`（`squirrel.h:59-84`：仅在 `_WIN64/_LP64` 时定义 `_SQ64` 用 64 位，否则 `typedef int SQInteger`，[SRC-47]）。在 0..255 整数域内：
`r + g*256 + b*65536 - 16777216 ≡ (0xFF<<24) | (b<<16) | (g<<8) | r`（模 2^32 相同位型），中间量最大 `255+65280+16711680=16777215 < 2^24`，无溢出；结果落在 `[-16777216, -1]`，即 `0xFF000000..0xFFFFFFFF` 的有符号表示。`r694_probe.mjs` 与 `r694_clamp_ref.mjs` 两次独立穷举 **16,777,216 组**：`formula_vs_bitwise_mismatch=0`、`roundtrip_rgb_fail=0`、`alpha_not_255_fail=0`（[DATA-01][DATA-05]）。

### 3.2 越界与浮点（为什么必须 clamp + 取整）

未 clamp 时的破坏（[DATA-01] `pack_test.unclamped_out_of_range`，拆包按 ARGB）：
- `r=-1` → packed `-16777217` = `0xFEFFFFFF` → `(255,255,255,254)`：借位把 **alpha 打成 254**；
- `r=256` → `0xFFFF00FF`？实际 `(0,1,0,255)`：进位串到 g；
- `r=300` → `(44,1,0,255)`；`r=65536` → `(0,0,1,255)`；`b=256` → packed=0 → `(0,0,0,0)`：**alpha=0 精灵完全隐身**；
- 现行 `clampByte` 未取整：`127.9` 保持浮点，打包成 `-16777088.1`；Squirrel 的 `tointeger` 是向零截断（`sqobject.h:189`：`#define tointeger(num) ((type(num)==OT_FLOAT)?(SQInteger)_float(num):_integer(num))` [SRC-48]），`sq_getinteger` 对 numeric 也走 `tointeger`（`sqapi.cpp:624-632` [SRC-49]）→ 结果 `0xFF000080` → r=**128**（不是 127）；`1.5` → r=**2**。JS 镜像同样复现 127.9→128、1.5→2（[DATA-05]）。
  - 说明：`NetProps` 的实现不在本源树（grep `SetPropInt|NetProps` 在 `l4d2_src-main` 0 命中），无法从源码确认 SetPropInt 对 float 的确切行为；但按 Squirrel 通用 API（`sq_getinteger`）推断为截断，且与 JS `>>>0` 结果一致。**不依赖这个假设的做法**就是在 clamp 里显式 `tointeger()`。

### 3.3 推荐写法（Squirrel，带中文注释）与可单测逻辑

```squirrel
// 【R694】安全字节钳制：先向零截断取整，再夹到 0..255，始终返回整数
// 依据：sqobject.h:189 tointeger 对 float 是 C 风格截断；现行 R656/R661 未取整会把 127.9 变成 128
function R694_ClampByte(v)
{
	local t = typeof(v);
	local n = 0;
	if (t == "integer")
		n = v;
	else if (t == "float")
		n = v.tointeger();
	else if (t == "string")
	{
		// 兜底：数字字符串也能解析（非法串会被 tointeger 抛错，交给上层 try 或直接按 0 处理）
		try { n = v.tointeger(); } catch (e) { n = 0; }
	}
	if (n < 0) n = 0;
	if (n > 255) n = 255;
	return n;
}

// 【R694】写精灵 RGBA：第三通道打包成 0xFF000000|(b<<16)|(g<<8)|r 的有符号形式
function R694_SetSpriteRGBA(entName, r, g, b)
{
	local cr = R694_ClampByte(r);
	local cg = R694_ClampByte(g);
	local cb = R694_ClampByte(b);
	local packed = cr + cg * 256 + cb * 65536 - 16777216;   // 等价于 (0xFF<<24)|(cb<<16)|(cg<<8)|cr，已穷举验证
	local e = Entities.FindByName(null, entName);
	if (e != null)
	{
		NetProps.SetPropInt(e, "m_clrRender", packed);
		NetProps.SetPropInt(e, "m_nBrightness", 255);   // CSprite 亮度=alpha，双保险
	}
	else
	{
		EntFire(entName, "ColorRedValue", cr.tostring(), 0, null);
		EntFire(entName, "ColorGreenValue", cg.tostring(), 0, null);
		EntFire(entName, "ColorBlueValue", cb.tostring(), 0, null);
	}
}
```

- 可单测逻辑已镜像到 `r694_clamp_ref.mjs`（`clampByteRecommended` / `packArith` / `packBitwise` / `unpackRGBA`），运行结果 `pass=true`，期望值表：`-1→0`、`0→0`、`100→100`、`127.9→127`、`255→255`、`255.9→255`、`256→255`、`300→255`、`65536→255`、`-300→0`、`1.5→1`（[DATA-05]）。
- 关于现行代码是否需要改：现行 `ClampByte` 已能拦住整数越界（任何整型输入行为正确），缺口只在**非整数输入**（浮点来自插值/除法）；属于低风险加固，建议下一轮改 repo 时把三处 `ClampByte` 替换为 `tointeger()` 版本并与本文件的期望表对齐。

---

## 4. 面向自动巡航的「非 env_sprite 渲染实体」审计规则 / 修复优先级

### 4.1 规则矩阵（源码依据 → 判定 → 级别）

**通用键模拟（所有类先做）**：按 BSP 原序累加 `rendercolor`（4 分量，缺项补 0，越界 byte 截断）与 `renderamt`（`atoi` 后 byte 截断）；得最终 `rgba` 与 `rendercolor` 分量数 `comp`。[SRC-39][SRC-40]

| 类 | 检查项 | 判定 | 级别 | 依据 |
|---|---|---|---|---|
| env_sprite / env_glow | 出现 env_glow | error（规范为 env_sprite） | P0 | R693 既定 |
| | comp != 4 | error | P0 | 3 分量会按键序清 alpha |
| | comp==4 且 rendercolor 第4值 != renderamt | error | P0 | 键序覆盖 |
| | rendermode==0 | error | P0 | 不透明面片 |
| | rendermode==5 且 effA=trunc(a²/255+0.5)≤0 | error；<16 warning | P0/P1 | CSprite 亮度=alpha |
| | rendermode∈{1,2,4,7,9} 且 alpha==0 | error | P0 | 混合模式真透明 |
| env_steam / env_steamjet | 缺 InitialState=1 / Rate≤0 / Speed≤0 | error | P0/P1 | CSteamJet Spawn 不发粒子 |
| | alpha==0 | error | P0 | 粒子 alpha 0 丢弃 |
| | comp != 4 | warning | P2 | 键序敏感 |
| | 无效键 `spawnrate`/`opacity`/`density` | warning | P1 | 类不识别 |
| | spawnflags 无 Emissive(1) | info | P2 | 暗区偏暗 |
| func_precipitation | 最终 alpha==0 | error（`m_flDensity=0` 不下雨） | P0 | [SRC-20] |
| | comp != 4 | warning（键序敏感） | P1 | [SRC-39][SRC-40] |
| | 无效键 `density` | warning | P1 | [SRC-01] |
| | `renderamt`(byte) >100 且 preciptype∈{0,1,3} | info（密度 = a/100 不 clamp） | P2 | [SRC-20][SRC-37] |
| | preciptype ∈ {0,1,2} 且有效 | info（RGB 硬编码不读） | P2 | §1.5 |
| | preciptype == 3 | info（此类型才读 RGB；alpha clamp 0..100） | P2 | [SRC-37][SRC-38] |
| | preciptype ∈ {4..8} | info（RGB 不读，alpha 只乘粒子密度） | P2 | [SRC-36] |
| | preciptype ∉ 0..8（如 9，或负数/>9） | warning（9 不归一为 RAIN，走 default 粒子；其它归 RAIN） | P1 | [SRC-05]:1547-1548 [SRC-18][SRC-29] |
| | 静态可判：final alpha>0 但“发射体积被非 SURF_SKY brush 全挡”→ **无法静态判** | 运行时判据：`r_RainDebugDuration` 红线 / `r_RainProfile` tracers=0 | 运行时 | §1.8 |
| env_sun | comp == 3（无 renderamt/rendermode） | info（只读 RGB，alpha 无害）→ 建议 4 分量 | P2 | [SRC-43][SRC-14] |
| | 带 rendermode≠0 或 renderamt | warning（当前无读者，但会误导/将来有风险） | P2 | [SRC-43] |
| prop_door_rotating_checkpoint / prop_door_rotating | comp == 3 且无 rendermode/无 renderamt | info（Normal 强制 255，无害）→ 建议 4 分量 | P2 | [SRC-15]:234-236 |
| | rendermode ∈ 混合类且 alpha==0 | error | P0 | 混合类会真透明 |
| func_brush | 携带 rendercolor / renderamt 键 | warning，需归类（是否存在 alpha 混合用涂） | P1 | — |
| 未归类类 | 携带 rendercolor/renderamt/rendermode 键 | warning（alpha==0 且 mode≠0 时升级 error） | P1/P0 | 通用规则 |

### 4.2 修复优先级

- **P0（会破坏可见性，立刻修）**：alpha 被读取的实体（env_sprite 全系、env_steam、func_precipitation、任何混合模式实体）最终 alpha=0；env_sprite rm=0/缺 4 分量/第4值≠renderamt；env_glow 遗留；env_steam 缺 InitialState/Rate≤0；门/日一旦进入混合模式而 alpha=0。
- **P1（键序/静默失效风险，尽快修）**：alpha 敏感类的 3 分量 rendercolor 无后续 renderamt；无效键（`density`、`spawnrate`、`opacity`）；`preciptype` 越界（含 9）；`func_brush`/未归类类的渲染键；`renderamt`>255 的 byte 截断（如 256→0 直接变 P0）。
- **P2（卫生，当前无害但统一 4 分量）**：env_sun、prop_door_rotating_checkpoint 的 3 分量；`func_precipitation` 的 RGB 说明/`renderamt>100` 提示；env_steam spawnflags Emissive；所有新生成实体默认写 4 分量（`R G B A` 且与 renderamt 一致）。
- **P3（运行时专项，不属静态审计）**：func_precipitation 最终 alpha>0 但被顶棚/几何挡死（实机 `r_RainDebugDuration` / `r_RainProfile`）；雨量观感（`r_rainalpha`、屏幕空间宽度衰减）。

### 4.3 现行 `repo/tool/audit_render_entities.py` 对照与建议补齐（[REPO-04]）

已覆盖且与源码一致：键序模拟（:102-120）、env_sprite/env_glow（:138-162）、env_steam（:163-187）、func_precipitation（:188-204）、env_sun（:205-207）、checkpoint 门（:208-210）、func_brush（:211-213）、未归类（:214-215）、CLI（:262-276 `--vpk-dir/--types/--out/--strict`）。

建议补齐（按价值排序）：
1. `prop_door_rotating`（基类 6 个）并入 checkpoint 分支；并给 env_sun / 门加“若出现 rendermode/渲染混合类或 renderamt 则 warning、混合类且 alpha==0 则 error”的规则（§4.1）。
2. `func_precipitation` 的 `preciptype` 范围检查（0..8；9 是 off-by-one 特例）；按类型输出 info：3=Snowfall 读 RGB（alpha clamp 0..100）、4..8 只吃 alpha 密度；`minSpeed/maxSpeed` 仅 Snowfall 有效。
3. `func_precipitation` 的 `renderamt>100` 提示改用 byte 截断后的值（现 :197 取原始整数；与 `_int_byte` 口径统一），并说明“255→2.55、256→0”。
4. 未归类分支（:214）：若 `alpha==0` 且 `rendermode∈{1,2,4,5,7,9}` 升级为 error；若形如 `env_*`/`prop_*` 常见渲染类可白名单降级。
5. `func_precipitation` 增加“运行时待验证”提示（info）：仅当 `preciptype∈{0,1}` 且静态无法判断发射是否被非 SURF_SKY 几何阻断时输出 `RUNTIME: r_RainDebugDuration/r_RainProfile`。

### 4.4 生成源现状与待复扫（[REPO-03][REPO-05][REPO-06]）

- `repo/tool/make_maze_alone.py:3340-3351` 已按 R694 结论改为 `rendercolor "180 200 230 140"` + `renderamt "140"`，并删除 `density`（13:37 版本）；但 `final_packages/maze_campaign.vpk`（13:12:35）仍是旧键（3 分量 + `density 60`），**待下一次重打包后用 `audit_render_entities.py --strict` 复扫**，并与 `r694_probe.mjs` 对拍。
- `repo/tool/coord2map.mjs:6054-6104` 的旧 precip 块在 `if(false && wx.precip)` 死分支；`:6168-6172` 的 `if(wx.precip)` 会造 `preciptype 6/4`（粒子型）且 `rendercolor "47 47 47"` 3 分量——若该分支复活需改为 4 分量并注意 4..8 的 RGB 无意义、alpha 才是密度。
- `repo/tool/lib/storm3d.mjs:30` `preciptype 6` + `rendercolor "47 47 47"` + `renderamt "0"`：当前成品无此实体；若启用则密度 0 → 不可见（P0），且 `vscript.mjs:186-195` `WeatherApply` 走 `AddOutput "renderamt N"`（0..90）可用。
- 其它生成源（`gen_cruise.mjs`、`gen_skyisle.mjs`、`city_center.mjs`、`city_tower.mjs`）已写 4 分量色，与现状一致。

---

## 5. 对 R693 的两处修正 / 补注（只读核对）

1. **R693 SRC-56 不准确**：`game/server/sun.cpp:78` 是 `DEFINE_KEYFIELD( m_clrOverlay, FIELD_COLOR32, "overlaycolor" )`，不是 `m_clrRender`；`env_sun` 的 `rendercolor` 由基类 KeyValue 处理（[SRC-42][SRC-39]），`CSun` datadesc（:70-94）没有 `m_clrRender` 字段（[NOTE-01]）。R693 的“3 分量/alpha 对 env_sun 无害”结论仍成立（原因改为：`c_sun.cpp:59` 只用 color24）。
2. **`density` 键归属**：旧注释写“旧 CSmokeStack 键”；源码 `"density"` 键只在 `env_bubbles`（effects.cpp:87）与 `env_embers`（effects.cpp:1762）出现（[SRC-06]），`func_precipitation` 无此键——无效键结论不变。
3. `r_raindensity` 是**死 ConVar**（[SRC-24]:399 声明，源码无读取）；实际系数硬编码 `0.001`（[SRC-32]:1625）。实机/攻略不要再用它调雨量。

---

## 6. 逐项信心指数（10 分制；按偏好：不确定处明示）

| 项 | 信心 | 不确定点 / 说明 |
|---|---|---|
| §1.1–1.2 服务端键/发送表/m_clrRender.a→m_flDensity 链路 | **9** | 源码逐行核实，DLL 字符串旁证；仅 `UpdateTransmitState` 与 `Spawn` 的 transmit 状态矛盾未做引擎级追踪（不影响字段） |
| §1.3 雨发射公式与 maze_c1 数值算例（3150/s、≈2100 条） | **8** | 公式/常量/体积均核实；“≈2100”是未计遮挡的上界，实际取决于几何 |
| §1.4 渲染公式与近距 α≈0.48 | **9** | 源码直读；320u 衰减阈值按 1280 宽、fov 90 推导，未实机测 `m_flHalfScreenWidth` |
| §1.5 preciptype 0/1/2/3/4..8 颜色来源 | **9** | 全部源码直读；2(Ash) 仅视线命中本实体才激活属源码逻辑，未实拍验证 |
| §1.6 `renderamt` 140 的效果/键序/无效键 | **9** | RemapVal 无 clamp、V_StringToIntArray 补 0 均源码直读 |
| §1.8 实机判据（A–E）与“顶棚可能挡死雨”的风险 | 判据逻辑 **8**；实际可见性 **未验证（5）** | 未启动游戏、未实拍；Con_NPrintf 是否出现在 720p 抓图未确认；maze 顶棚是否 SURF_SKY 需实机判据 D |
| §2 env_sun 无害性 + 4 分量建议 | **9** | 客户端 `c_sun.cpp` 全文件不见 `GetRenderAlpha`，`GetRenderColor` 返回 color24；FGD/base 一致 |
| §2 checkpoint 门无害性 + 条件风险 | **9** | `ComputeRenderAlpha` Normal→255 直读；`clientleafsystem` 取该值；未实机 Door A/B，但静态链路完整 |
| §2.4 36 张 BSP 现状数字（114/72/8/4/29/1…） | **9** | 由只读探针直接产出（[DATA-02]），与 R693 `total_flagged=114` 对齐 |
| §3.1 打包公式 0..255 等价 | **10** | 16,777,216 组两次独立穷举 0 失败 |
| §3.2 越界/浮点行为与 `tointeger` | **8** | 越界拆包已算；`NetProps.SetPropInt` 本体实现不在源树，对 float 行为按 Squirrel `sq_getinteger` 推断，故建议显式取整消除假设 |
| §3.3 推荐 VScript 写法 | **8** | 逻辑可单测且自测通过；Squirrel `try/catch` 在 L4D2 VScript 可用性未实机确认（不用字符串分支则无依赖） |
| §4 审计规则矩阵 / P0–P3 / 补齐点 | **8** | 基于源码与现行脚本逐行比对；属“建议”非已入仓改动（本轮只读） |
| §5 对 R693 的两处修正 | **9** | 行号与内容均重新直读 |
| 总体（本轮可交付性与复用价值） | **8** | 源码/静态部分扎实；唯一关键空缺是未实机验证 maze 雨的真实可见性（已列出可操作判据） |

---

## 7. 交付物与复现命令（均在 `D:/L4D2_Work/_r694_study/`）

1. `r694_study_render_hygiene_and_rain.md`（本文件）
2. `R694_来源清单.json`（行级来源，SRC/FGD/DATA/REPO/NOTE）
3. `r694_probe.mjs` → `r694_probe_result.json`（只读探针，已运行）
4. `r694_clamp_ref.mjs` → `r694_clamp_ref_result.json`（打包/钳制单测镜像，已运行）
5. `r694_rain_probe.nut`（实机只读 VScript 片段，未执行）

复现：
```powershell
Set-Location 'D:\L4D2_Work\_r694_study'
node .\r694_probe.mjs        # 只读：36 张 BSP 渲染键扫描 + pack 穷举 + DLL 字符串 + pak01 VMT
node .\r694_clamp_ref.mjs    # 打包等价穷举 + clamp 期望表
```

---

## 8. 来源索引（与 `R694_来源清单.json` 的 `id` 一一对应）

- 源码 `SRC-xx`：`D:/L4D2_Work/l4d2_src/l4d2_src-main/<relative path>:<lines>`
- FGD `FGD-xx`：`D:/SteamLibrary/steamapps/common/Left 4 Dead 2/bin/base.fgd` / `left4dead2.fgd`
- 数据 `DATA-xx`：`D:/L4D2_Work/_r694_study/*.json`
- 仓库 `REPO-xx`：`D:/L4D2_Work/repo/tool/...`
- 注记 `NOTE-xx`：R693 修正与本轮边界
