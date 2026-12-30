# R693 学习线报告：非精灵类渲染实体核实（env_glow / env_steam / func_precipitation / env_sun / 门 / func_brush）

- 轮次：R693 自动巡航（**只读学习子任务**）
- 产出目录：`D:\L4D2_Work\_r693_study\`（本报告 + `R693_来源清单.json` + 3 个只读探针 + 探针产物）
- 环境：本机 Windows（env `client:582478:3446342790182602` / LAPTOP-U7V51QTV）
- 只读声明：**未修改 repo / autopilot / 游戏目录；未编译；未启动游戏；未调用任何游戏进程**。仅读取：本地 L4D2 源码树 `D:\L4D2_Work\l4d2_src\l4d2_src-main`、官方 FGD `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd`、官方包 `left4dead2\pak01_dir.vpk`、九套 `D:\L4D2_Work\final_packages\*.vpk`，以及 repo 中 R693 已落盘的修复代码（只读比对）。
- 所有源码引用均为 `源码树相对路径:行号`，逐条汇总在 `R693_来源清单.json`（同目录）。

---

## 0. 结论速览（TL;DR）

### 0.1 主代理 R693 报修对象的核实结果

| 类 | 实例数（9 套 36 张 BSP） | 问题 | 是否**真受影响** | 结论 |
|---|---:|---|---|---|
| `env_glow`（city_c3 / highrise_c3 / metro_c3 各 1） | 3 | 无 rendermode（=0 Normal）+ 3 分量 rendercolor + BSP 键序 renderamt 在前 | **是（但不等于"隐身"）** | 修复方向正确（改用 `env_sprite` + `rendermode=5` + 4 分量色 + `renderamt`）。但"Normal 下亮度=0 → 隐身"的说法**不成立**：Normal 分支不混合、不读顶点色/常量色，旧实体的真实观感是**不透明、未着色的 160u 方块（中心白斑、四角黑）且写深度**。详见 §3.2、§3.8 |
| `env_steam`（maze_c1 ×4 / maze_c3 ×4） | 8 | 缺 `InitialState`/`Rate`/`SpreadSpeed`；3 分量色；写了非法键 `spawnrate`/`Opacity` | **是（双杀）** | 旧 BSP：`InitialState` 缺省 0 → `m_bEmit=false`（**根本不发射**）；即便发射，`rendercolor` 3 分量使 alpha=0、粒子 alpha=`sin(...)×(A/255)=0` → 被 `alpha<0.001` 丢弃（**也不可见**）；且 `Rate/Rate` 缺省 0。R693 修复（`InitialState=1, Type=0, Rate=12, SpreadSpeed=15, JetLength=180, StartSize=12, EndSize=42, Speed=80, rendercolor ... 255`）**逐项正确**，见 §4 |
| `func_precipitation`（maze_rain，maze_c1） | 1 | 3 分量 rendercolor + renderamt 140；多写 `density=60` | **否（自洽）** | `renderamt` 被当密度：`m_flDensity=RemapVal(A,0,100,0,1)=1.40`；preciptype=0（雨）颜色**硬编码白**，`rendercolor` 的 RGB 不读；`density` 不是 CPrecipitation 的键（被静默忽略）。因 BSP 键序是 rendercolor→renderamt，最终 a=140（若键序相反则 a=0 → 密度 0 → 不下雨）。**不修也能用**，只需注意"键序敏感" |
| `env_sun`（island_c1/c2、wheat_c1/c2 共 4 个带 3 分量色） | 7（4 个带键） | 3 分量 rendercolor | 否（不洁） | C_Sun 只取 `GetRenderColor()` 的 RGB 并归一化（`c_sun.cpp:59-76`），alpha 从不读。建议改 4 分量只是规范卫生 |
| `prop_door_rotating_checkpoint`（29 个带 `rendercolor=255 255 255`） | 35 | 3 分量 rendercolor | 否（不洁） | 走模型渲染、默认 Normal：`ComputeRenderAlpha` 返回 255 忽略 A；RGB=255 即原色，无影响 |
| `func_brush` | 367 | 无一携带 rendercolor/renderamt | 否 | 现况干净；Normal 下 brush 走 `SetBlend(instance.m_nAlpha/255)`，`m_nAlpha`=255 |

> 交叉核对：主代理审计日志 `D:\L4D2_Work\_r693_work\logs\render_entities_audit_r693.json` 头字段 `total_maps=36 / total_flagged=114 / total_bad=45`。本线自扫描的"3 分量色"实体数 **3+8+4+1+29 = 45**，与 `total_bad=45` 完全吻合（推断：`bad` 的口径=3 分量 rendercolor 者）；`total_flagged - total_bad = 69` 恰为本线扫到的 69 个合法 `env_sprite`（4 分量 + rendermode=5）。

### 0.2 三条必须写清楚的更正/精确化

1. **更正 R692 §1.2「Normal 下 effA=brightness」**：`sprite_dx9.cpp:222-234` 的 `kRenderNormal` 分支走 `SetSpriteCommonShadowState(0, params)`，`shaderFlags=0` → `:127-138` 只启用 `VERTEX_POSITION`（**不启用 VERTEX_COLOR，也不启用 CONSTANT_COLOR**），并且**不调用 `EnableBlending`**（不混合、写深度）。即 Normal 下：贴图原样画进不透明面片，亮度/顶点色/常量色全部不参与。R692 那条公式只对 `kRenderTransAdd`(5) 等混合模式成立。
2. **主代理 R693 注释「旧 env_glow …导致终点电台高亮长期隐身」需精确化**：旧 `env_glow` 缺 rendermode=Normal，按 §3.2/§3.8 推导是**可见的不透明方块**（白斑+黑角），不是隐身。**"隐身"只在 rendermode 被设为混合类（5/7）而 alpha=0 时才成立**——例：若只把 rendermode 改成 5 而没补 4 分量色，就会变成真隐身。既然 R693 一并改成 5 + 4 分量，该修复仍正确，只是病因叙述应改为"unlit 方块遮挡/黑角"。
3. **主代理初筛里把 69 个 `env_sprite` 列入 `flagged`** 属"合规样本"，不是缺陷；真正需要改的 3 分量/无效键集合以 §0.1 的"真受影响"列为准（3 + 8 实改，4 + 1 + 29 可选卫生）。

---

## 1. 证据口径与复跑方式

| 证据源 | 位置 |
|---|---|
| L4D2 源码（Source 2013/Left 4 Dead 2 风格） | `D:\L4D2_Work\l4d2_src\l4d2_src-main` |
| 官方 FGD | `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd`（另有 `left4dead2.fgd`：三份 FGD 里 `env_glow` 均 0 命中） |
| 官方 VPK | `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk` |
| 九套成品 VPK（36 BSP = 27 主图 + 9 credits） | `D:\L4D2_Work\final_packages\{bridge,city,cruise,highrise,island,maze,metro,skyisle,wheat}_campaign.vpk` |
| 本线探针 1：BSP 键序模拟 | `D:\L4D2_Work\_r693_study\probe_r693_non_sprite_sim.mjs` → `r693_audit_sim.json`（rows=490） |
| 本线探针 2：sprite 材质普查 + VTF 头 | `D:\L4D2_Work\_r693_study\probe_r693_sprite_material.mjs`（仅 stdout） |
| 本线探针 3：VTF 解码→PNG | `D:\L4D2_Work\_r693_study\probe_r693_vtf_to_png.mjs` → `glow01_decoded.png`、`light_glow03_decoded.png` |
| 主代理 R693 修改后代码（只读比对） | `D:\L4D2_Work\repo\tool\coord2map.mjs:8299-8311`、`:8499-8506`；`D:\L4D2_Work\repo\tool\make_maze_alone.py:3278-3284` |

复跑命令（仅读，输出仍在 `_r693_study`）：

```powershell
Set-Location 'D:\L4D2_Work\_r693_study'
node .\probe_r693_non_sprite_sim.mjs        # 重写 r693_audit_sim.json
node .\probe_r693_sprite_material.mjs      # stdout
node .\probe_r693_vtf_to_png.mjs           # 重写 4 张 PNG
```

---

## 2. `env_glow` 就是 `CSprite`，以及 3 分量 `rendercolor` 的 alpha 行为

### 2.1 别名关系（同名同表，客户端同一类）

- `game\shared\sprite.cpp:33` `LINK_ENTITY_TO_CLASS( env_sprite, CSprite );`
- `game\shared\sprite.cpp:35-37`：
  ```cpp
  #if !defined( CLIENT_DLL )
  LINK_ENTITY_TO_CLASS( env_glow, CSprite ); // For backwards compatibility, remove when no longer needed.
  #endif
  ```
  即 `env_glow` 仅服务端注册为 `CSprite` 别名；客户端全树只有这一处提及 `env_glow`（`grep "env_glow" game/` = 1 命中）。
- 客户端不是按"实体类名"匹配而是按网络名：`engine\baseclientstate.cpp:2017-2021` `FindClientClass(pCur->m_pNetworkName, pClassName)`，`:2047` `pServerClass->m_pClientClass = FindClientClass(pServerClass->m_ClassName)`；`engine\dt_common_eng.cpp:217` `m_ClassName = pClass->m_pNetworkName`。`CSprite` 两名字共用 `DT_Sprite`（`game\shared\sprite.cpp:122` `IMPLEMENT_NETWORKCLASS_ALIASED( Sprite, DT_Sprite )`）→ 旧 `env_glow` 在客户端同样实例化为 `C_Sprite`，渲染路径与 `env_sprite` 完全一致。
- FGD：`base.fgd` / `left4dead2.fgd` / `hammerplusplus_fgd.fgd` 里 `env_glow` 0 命中；`env_sprite` 定义在 `base.fgd:2364-2388`（`base(Targetname, Parentname, RenderFields)`，`spawnflags 1="Start on"`（:2372），默认 `model "sprites/glow01.spr"`（:2368），`GlowProxySize` 默认 2.0（:2376））。
- `CSprite` 没有 `KeyValue` 重写（`sprite.h` 仅 `GetToolRecordingState` 一处 KeyValue 字样）；构造函数 `sprite.cpp:179-188` 只设 `m_flGlowProxySize=2.0`、`m_flHDRColorScale=1.0`，**不设 rendermode**。

### 2.2 键的解析链（顺序敏感）

1. `game\shared\baseentity_shared.cpp:298-305` `ParseMapData`：`GetFirstKey → do { KeyValue(keyName, value); } while (GetNextKey)` —— **按 BSP 键列表的原序逐条处理，无排序**。所以"VMF 里写的顺序"不可靠，必须读 BSP 实际顺序（本例 `maze_rain` 与 `env_glow` 恰好相反就是明证）。
2. `game\shared\baseentity_shared.cpp:313-336` `CBaseEntity::KeyValue`：
   - `rendercolor` / `rendercolor32` → `V_StringToColor32(&tmp, szValue); SetRenderColor(tmp.r,g,b); SetRenderAlpha(tmp.a);`
   - `renderamt` → `SetRenderAlpha( Q_atoi(szValue) )`
   - 其余键（`rendermode`、`renderfx`、`scale`、`GlowProxySize`、`classname`…）落到 datamap 遍历（`:441-448`）。
3. `game\server\saverestore_gamedll.cpp:46`（`if (pField->flags & FTYPEDESC_KEY) && !stricmp(pField->externalName, szKeyName)`）→ 按类型写入：`FIELD_CHARACTER → (char)atoi`（:65-67）、`FIELD_FLOAT → atof`（:56-59）、`FIELD_BOOLEAN → (bool)(atoi!=0)`（:61-63）、`FIELD_INTEGER → atoi`（:73-76）、`FIELD_COLOR32 → V_StringToColor32`（:92-94）。
4. 基类渲染键的字段声明：`game\server\baseentity.cpp:2117-2118` `DEFINE_KEYFIELD( m_nRenderFX, FIELD_CHARACTER, "renderfx" )` / `DEFINE_KEYFIELD( m_nRenderMode, FIELD_CHARACTER, "rendermode" )`；`:2135` `DEFINE_KEYFIELD( m_clrRender, FIELD_COLOR32, "rendercolor" )`。
5. 初值：`baseentity.cpp:619-620` 构造里 `SetRenderColor(255,255,255); SetRenderAlpha(255);`；`operator new` `:3856-3861` 清零（calloc）→ `m_nRenderMode=0`、`m_nRenderFX=0`。存取器见 `baseentity.h:2602-2621`（`GetRenderColor()` 只回 RGB；`SetRenderAlpha(byte)` / `GetRenderAlpha()` 读写 `m_clrRender.a`）。

### 2.3 3 分量 `rendercolor` → `alpha = 0`（逐行）

`tier1\strtools.cpp:2510-2534` `V_StringToIntArray(pVector, count=4, pString)`：

```cpp
for ( j = 0; j < count; j++ ) {          // :2518
    pVector[j] = atoi( pfront );
    while ( *pstr && *pstr != ' ' ) pstr++;   // 走到下个空格或串尾
    if (!*pstr) break;                        // :2524 串尾 → 提前 break，j 停在已填的最后一格
    pstr++; pfront = pstr;
}
for ( j++; j < count; j++ ) pVector[j] = 0;   // :2530-2533 未填的槽补 0
```

→ `"255 220 120"`：j=0→255，j=1→220，j=2→120 后 break（j=2）→ `j++`=3 → `pVector[3]=0`。
`strtools.cpp:2536-2544` `V_StringToColor32`：`color->r=tmp[0]; g=tmp[1]; b=tmp[2]; a=tmp[3];`（**无 alphaOverride 参数**，`color32` 成员为 `unsigned char`，按低 8 位截断、不 clamp）。
→ 因此 3 分量 `rendercolor` 必然把 alpha 置 0；之后若再出现 `renderamt`（Q_atoi→byte）才会改成新值。**谁在后谁生效**。

### 2.4 缺 `rendermode` 时默认 `kRenderNormal = 0`

`public\const.h`：
```
306: kRenderNormal = 0
309: kRenderGlow = 3
311: kRenderTransAdd = 5
312: kRenderEnvironmental = 10
315: kRenderWorldGlow = 9
```
（同枚举另有 `kRenderTransColor=1, kRenderTransTexture=2, kRenderTransAlpha=4, kRenderNone=6, kRenderTransAddFrameBlend, kRenderTransAlphaAdd, kRenderTranslucent` 等，见 `const.h:298-320` 附近整段枚举。）
缺 `rendermode` 键（或 `rendermode=0`）→ `m_nRenderMode=0=kRenderNormal`。

### 2.5 交叉核对：本线对 36 张 BSP 的模拟结果（`r693_audit_sim.json`，rows=490）

`byClass` 汇总（探针原样输出）：
```
env_sun|harmless_alpha_ignored             : 7
prop_door_rotating_checkpoint|harmless_alpha_ignored : 35
env_sprite|affected_additive               : 69
env_glow|color_alpha_ignored_normal_mode   : 3
func_brush|ok                              : 367
env_steam|invisible_if_emitting(alpha=0)   : 8
func_precipitation|density_only            : 1
```
> 注：`affected_additive` 标签的含义是"该类会真正使用 alpha 且当前处于 Additive（5）"——对 69 个 `env_sprite` 而言这是**正常**状态，不是问题。

3 个 `env_glow` 的完整 BSP 键串（按 BSP 原序）：

| 图 | origin | hammerid | 键序（原样） | 模拟结果 |
|---|---|---:|---|---|
| city/city_c3 | `4646.41 3009.11 519` | 37609 | `GlowProxySize=8; scale=2.5; renderamt=200; rendercolor=255 220 120; origin=…; model=sprites/glow01.vmt; classname=env_glow` | rgba=[255,220,120,**0**], mode=0, fx=0 |
| highrise/highrise_c3 | `4646.41 3009.11 519` | 37609 | 同上 | 同上 |
| metro/metro_c3 | `4558.77 3137.06 -712` | 21275 | 同上 | 同上 |

注意 `renderamt=200` 排在 `rendercolor` 之前 → 先 200，后 3 分量把 a 清 0 → 最终 **a=0**。

---

## 3. `CSprite` 渲染管线：每个 rendermode 的真实行为（本报告核心）

### 3.1 材质选择：按 rendermode 的程序化副本

- `game\client\spritemodel.cpp:302-315`：为每个 rendermode 复制一份 VMT 并写入 `$spriteRenderMode = i`（`kRenderNone`、`kRenderEnvironmental` 跳过）——即同一张贴图在 mode 0/1/2/3/5/7/9 下用不同编译组合。
- `materialsystem\stdshaders\sprite_dx9.cpp:30` `DEFINE_FALLBACK_SHADER( Sprite, Sprite_DX9 )`；VMT 写 `Sprite` 即走 `Sprite_DX9`（编译清单 `materialsystem\stdshaders\stdshader_dx9.vpc:152` 含 `sprite_dx9.cpp`）。
- 官方 `pak01` 的 `materials/sprites/*.vmt` 普查（探针 2）：共 **27** 个（`Sprite` 17（含 1 个大小写 `sprite`）、`UnlitGeneric` 10），**含 `$ignorevertexcolors` 的 0 个**。

本项目实际用到的 4 个 VMT（探针 2 原样）：

```
materials/sprites/glow01.vmt
Sprite
{
$spriteorientation vp_parallel
$spriteorigin "[ 0.50 0.50 ]"
$basetexture "sprites/glow01"
"srgb?$alpha" ".5"
}
```
```
materials/sprites/light_glow03.vmt      → Sprite / vp_parallel / origin[0.50 0.50] / $basetexture "sprites/light_glow03"
materials/sprites/light_glow02_add_noz.vmt → UnlitGeneric / $additive 1 / $translucent 1 / $vertexcolor 1 / $ignorez 1
```
（`light_glow02_add_noz.vmt` 是 UnlitGeneric，不走 Sprite_DX9，另当别论；本项目未见其被引用。）

### 3.2 `kRenderNormal`(0)：不混合、不着色、写深度的不透明方块

- `sprite_dx9.cpp:220` `switch ( params[SPRITERENDERMODE]->GetIntValue() )`
- `:222-234 case kRenderNormal:` → `FogToFogColor(); SetSpriteCommonShadowState( 0, params );` / `SetSpriteCommonDynamicState( 0 );` `Draw();`
- `:127-138`：`flags = VERTEX_POSITION;`（`shaderFlags=0`，既不 `|= VERTEX_COLOR`，也没有 `CONSTANT_COLOR`）→ 动态/静态 combo `VERTEXCOLOR=false`、`CONSTANTCOLOR=false`
- `:194-200`：`if ( shaderFlags & SHADER_USE_CONSTANT_COLOR ) SetPixelShaderConstant(...)` —— flags=0 时**不设常量色**
- 该分支**没有** `EnableBlending(true)`、**没有** `EnableDepthWrites(false)`（对比 `:237-251` 的 TransColor/TransTexture 分支和 `:253-271` 的 Glow 分支）→ **默认混合关闭（不透明）+ 深度写入开启**
- `sprite_ps2x.fxc:31-52`：像素着色器只按 `VERTEXCOLOR`/`CONSTANTCOLOR` 两个静态开关决定是否乘顶点色/常量色；两个都关 → 输出即贴图采样原色
- 客户端侧 `c_sprite.cpp:58-61`：`if ( rendermode == kRenderNormal ) render->SetBlend( 1.0f );`（只把 blend 设 1.0，不改混合开关）
- `c_sprite.cpp:406-426`：`if ( rendermode != kRenderNormal ) { … blend = GetBlend()/GlowBlend … }` —— Normal 分支完全跳过 alpha 门控（`blend<=0 return`）

**结论**：Normal 下 `alpha`（不论来自 brightness、leaf 还是 `m_clrRender.a`）**不参与任何计算**；`m_nRenderMode > kRenderNormal` 的可见性门控也不触发（`c_baseentity.cpp:1844`：`if (GetRenderMode() > kRenderNormal && GetRenderAlpha()==0) return false` → mode=0 不隐藏）。所以旧 `env_glow`（mode 0、a=0）仍会被画出来，只是"没混合、没着色"。

### 3.3 `kRenderTransAdd`(5)：本工程 env_sprite 的用法（正确用法）

- `sprite_dx9.cpp:325-348`（Additive 分支，摘录要点）：`EnableDepthWrites(false)`、`EnableBlending(true)`、`BlendFunc( SHADER_BLEND_SRC_ALPHA, SHADER_BLEND_ONE )`；`shaderFlags = SHADER_USE_CONSTANT_COLOR | (ignorevertexcolors ? 0 : SHADER_USE_VERTEX_COLOR)`。
- 结果：`dest = src.a × src.rgb + dest`，alpha 由顶点色/常量色的 alpha 控制；越大越亮（过曝风险），alpha=0 → 完全不可见。
- `c_sprite.cpp:406-426`：非 Normal 时 `blend = render->GetBlend()`；若 `Glow/WorldGlow` 再乘 `GlowBlend(...)`（距离衰减+深度遮挡）；`blend<=0` 直接 `return 0`（不画）。

### 3.4 `$ignorevertexcolors` 默认值谜题（为何 Additive 的顶点色确实生效）

- `sprite_dx9.cpp:36-42` 的参数表里 `$ignorevertexcolors` 的默认值写的是字符串 `"1"`；
- 但是 `materialsystem\shadersystem.cpp:878-958`（`CShaderSystem::InitShaderParameters`，要点 `:894-903` 先按类型给 COLOR/ALPHA 初值，`:905-958` 对**未在 VMT 里定义**的参数按类型归零：BOOL/INT → `SetIntValue(0)`，约 `:925-928`）——默认字符串不生效，未定义即为 0。
- 且 `pak01` 的 27 个 sprites VMT 里 0 个写 `$ignorevertexcolors` → `IgnoreVertexColors()==0` → Additive 下 `SHADER_USE_VERTEX_COLOR` 被置上。
- 实测/推导互相印证：69 个 `env_sprite`（mode 5，4 分量色）在当前成品里**颜色是生效的**（否则这些暖色光晕不会呈现）。

### 3.5 alpha 传递链与公式（实机可预测值）

服务端/共享：
- `sprite.cpp:257`（`CSprite::Spawn`）`SetBrightness( GetRenderAlpha() );` → `m_nBrightness = m_clrRender.a`（`SetBrightness` 在 `:530-534`）
- 网络：`sprite.cpp:133-176` `BEGIN_NETWORK_TABLE( CSprite, DT_Sprite )` 发送 `m_nBrightness`（`:155` SendPropInt 8bit unsigned）、`m_flSpriteScale`（`:142`）、`m_flGlowProxySize`（`:144` 6bit）、`m_flHDRColorScale`（`:146`）等；`m_clrRender`/`m_nRenderMode` 来自 `CBaseEntity` 网络表（`baseentity.cpp:515-518` SendProp 含 `m_nRenderFX/m_nRenderMode/m_clrRender`，而 `m_flRenderFx…` 不在此列），客户端 `c_baseentity.cpp:500-508` `RecvProxy_ClrRender`、`:541-543`/`:1152`/`:1155` 默认值与 `GetRenderColor*`/`GetRenderAlpha` 存取。
- 叶子 alpha（实例 alpha）：`clientleafsystem.cpp:2219` + `clientalphaproperty.cpp:25-28`/`:236`：普通模式 `blend=255`；`kRenderNormal` 特例 `blend=255`，否则 `blend=m_nAlpha`（即 `m_clrRender.a`）。
- `sprite.cpp:778-843` `CSprite::DrawModel`：`:782` `if (!IsVisible() || !m_bReadyToDraw) return 0;`；`:824-840` 传给 `DrawSprite(...)` 的 alpha 实参是 `(float)( GetRenderBrightness() * instance.m_nAlpha ) * (1/255) + 0.5`，而 `DrawSprite` 形参 `int alpha`（`c_sprite.cpp:354-370`）→ **四舍五入后取整**。

**主公式（仅对 Additive/TransColor/TransTexture/TransAlpha 等混合模式有意义）**：
```
effA = trunc( (Brightness * leafA) / 255 + 0.5 )        // 0..255
其中 Brightness = m_nBrightness = Spawn 时的 m_clrRender.a（= renderamt 最终值）
     leafA     = m_nRenderMode==0 ? 255 : m_clrRender.a
```
对 R693 修复后的 `env_sprite`（`rendercolor "255 220 120 200"`、`renderamt 200`、`rendermode 5`）：
`Brightness=200, leafA=200 → effA = trunc(200×200/255 + 0.5) = trunc(156.86+0.5)=157`。与 R693 代码注释"Additive 有效 alpha≈157"一致。
（现成样本：metro_c3 两个 `metro_finale_guide_glow_w/e`：`rendercolor "255 176 64 190"`, `renderamt 190`, `rendermode 5`, `scale 3.0`, `GlowProxySize 10` → effA=142，探针结果与原公式吻合。）

### 3.6 `GlowProxySize` 只在 Glow(3)/WorldGlow(9) 下有意义

`c_sprite.cpp:406-421`：只有 `rendermode == kRenderGlow || kRenderWorldGlow` 才走 `GlowBlend(psprite, origin, rendermode, renderfx, alpha, &scale)`（用 `GlowProxySize` 做遮挡球可见性测试，FGD `base.fgd:2376` 也如此解释）。Additive/Normal 下该键只是被接收、不参与渲染。`sprite.cpp:215-221` 在 `Spawn` 对 `>64` 的值打 `DevWarning` 并 clamp（`MAX_GLOW_PROXY_SIZE=64`，`sprite.cpp:29`）。
→ R693 保留 `GlowProxySize=8` 属"日后若改回 glow 模式的防御"，无副作用。

### 3.7 `glow01.vtf` 实测（并记录一个 VTF 读取坑）

探针 3（`probe_r693_vtf_to_png.mjs`，已修正 mip 顺序后）输出：
```
materials/sprites/glow01.vtf fmt 13 (DXT1) size 64 64 mips 7 imageOffset 232 mip0@928 sum 2744 file 2976
  center [255,251,255,255]  corner [0,0,0,255]  edgeMid [0,0,0,255]  3/4w [58,57,58,255]
  avg rgb 31.01,31.02,31.01
materials/sprites/light_glow03.vtf fmt 3 (BGR888) size 128 128 mips 8 imageOffset 232 mip0@16615 file 65767
  center [254,254,254,255]  corner [0,0,0,255]  edgeMid [0,0,0,255]  3/4w [31,30,30,255]
```
- **纹理外观**：中心白、向边缘径向衰减到 0；**四角与四边中点为纯黑 (0,0,0)**；整图平均亮度 ~31。
- **坑**：VTF 的高分辨率数据从**最小 mip 排到最大 mip**，`imageOffset` 指向最小 mip；直接从 `imageOffset` 按 64×64 解码得到的是错位图（探针 2 的采样即因此得出错误读数，已被探针 3 纠正；`probe_r693_vtf_to_png.mjs` 才是准的）。做贴图审计时务必按 mip 链累加偏移。
- DXT1 无 alpha 通道 → 贴图自身没有透明度，Normal 模式下就是一个实心矩形。

### 3.8 旧 `env_glow` 的真实观感（源码推导；未实机截图）

输入：`model=sprites/glow01.vmt`、`scale=2.5`、`rendermode` 缺省=0、`m_clrRender = (255,220,120,0)`、`m_nBrightness=0`、`GlowProxySize=8`。

1. mode=0 → `$spriteRenderMode=0` 的程序化 Sprite 材质副本 → `sprite_dx9` Normal 分支：不混合、写深度、不乘顶点色/常量色、不乘任何 alpha。
2. 因此屏幕上是：一张 **64×64 × scale 2.5 = 160u 见方**的 billboard 面片（`$spriteorientation vp_parallel`=平行屏幕、`$spriteorigin` 居中），内容=glow01 贴图原样：**中心白斑、四角黑、边缘黑**，即"白斑+黑角的不透明方块"。
3. 因为它写深度且不混合：会**遮挡后面/穿过它的物体**（半透明光晕的观感全无），近看会是一块脏黑角白斑的板子（被 R618 注释里"铺满整个视野"的情形放大）。
4. `m_nBrightness=0` 在此模式下不能让它消失（`:834` 算出的 alpha=0，但 Normal 分支不用 alpha）。
5. 例外/边界：若 `model` 指向 `light_glow02_add_noz.vmt` 这类 UnlitGeneric 且带 `$additive`，则走另一个 shader（本项目 env_glow 用的是 glow01.vmt，不涉及）。

> 因此："旧 env_glow 会隐身"只对**已设置混合模式（5/7 等）而 alpha=0** 的组合成立；本工程旧 BSP 的 env_glow 是 Normal，属于"不透明未着色方块"缺陷。修复后的 `env_sprite`（mode 5 + 4 分量 200 + renderamt 200）才会得到预期的半透明暖色光晕（effA=157）。

### 3.9 mode × 输入 判定表（CSprite / Sprite_DX9）

| `m_nRenderMode` | 混合 | 顶点色/常量色 | 深度写 | alpha=0 时表现 | 备注 |
|---|---|---|---|---|---|
| 0 Normal | 关（不透明） | **都不用** | 开 | **仍不透明绘制**（白斑+黑角方块） | 缺 rendermode 的默认值；`leafA` 被忽略 |
| 1 TransColor | 开 SRC_ALPHA/ONE_MINUS_SRC_ALPHA | 顶点色 | 关 | 不可见 | 用顶点色 alpha |
| 2 TransTexture | 同上 | 顶点色 | 关 | 不可见 | |
| 3 Glow | 开 + GlowBlend 距离/遮挡衰减 | 顶点色 | 关 | 不可见（blend≤0 提前 return） | `GlowProxySize` 生效、屏幕空间定尺 |
| 5 TransAdd | 开 SRC_ALPHA/ONE（**叠加**） | 顶点色+常量色 | 关 | 不可见 | 本工程 env_sprite 用此模式 |
| 6 None | — | — | — | 不画（`spritemodel.cpp` 跳过该模式材质） | |
| 9 WorldGlow | 开 + GlowBlend | 顶点色 | 关 | 不可见 | `GlowProxySize` 生效、世界定尺 |
| 10 Environmental | — | — | — | 不画（同上） | func_precipitation 用它表"非绘制实体" |

---

## 4. `env_steam` = `CSteamJet`（以及 `env_steamjet` 旧名）

注册：`game\server\steamjet.cpp:30-31` `LINK_ENTITY_TO_CLASS( env_steam, CSteamJet ); LINK_ENTITY_TO_CLASS( env_steamjet, CSteamJet );`（`env_steamjet` 置 `m_bFaceLeft=true`，`:75-78`）。
客户端表：`game\client\c_steamjet.cpp:124-137` `IMPLEMENT_CLIENTCLASS_DT(C_SteamJet, DT_SteamJet, CSteamJet)`；服务端 SendTable `steamjet.cpp:15-28` 发送 `m_SpreadSpeed, m_Speed, m_StartSize, m_EndSize, m_Rate, m_JetLength, m_bEmit(1bit), m_bFaceLeft, m_nType, m_spawnflags, m_flRollSpeed, m_NoiseStart`。

### 4.1 键受理矩阵（`ParseKeyvalue` 只看 `FTYPEDESC_KEY` 位，`saverestore_gamedll.cpp:46`）

| 键（BSP 写的） | `steamjet.cpp` 声明 | 是否带 KEY 位被受理 | 写入字段 | 类型转换 | 旧 BSP 值 | 判定 |
|---|---|---|---|---|---|---|
| `InitialState` | `:39` `DEFINE_KEYFIELD( m_InitialState, FIELD_BOOLEAN, "InitialState" )` | 是 | `m_InitialState` | `(bool)(atoi!=0)` | **缺 → false** | **致命：不发射** |
| `Type` | `:40` KEYFIELD INTEGER `"Type"` | 是 | `m_nType` | atoi | 缺 → 0（`STEAM_NORMAL`，`c_steamjet.cpp:17-18`） | 缺省即正常 |
| `StartSize` | `:37` KEYFIELD FLOAT | 是 | `m_StartSize` | atof | 12 | 有效（缺省 0） |
| `EndSize` | `:38` KEYFIELD FLOAT | 是 | `m_EndSize` | atof | 42 | 有效 |
| `RollSpeed` | `:41` KEYFIELD FLOAT `"RollSpeed"` | 是 | `m_flRollSpeed` | atof | 缺 → ctor 8.0（`:61-64`） | 有效 |
| `StartNoise` | `:42` KEYFIELD SOUNDNAME | 是 | `m_NoiseStart` | 字符串 | 缺 | 无 |
| `JetLength` | `:49` `DEFINE_INPUT( m_JetLength, FIELD_FLOAT, "JetLength" )` | **是**（`datamap.h:198` `DEFINE_INPUT` = `FTYPEDESC_INPUT \| FTYPEDESC_SAVE \| FTYPEDESC_KEY`；`:215` 注释 KEY="can be requested and written to by string name at load time"） | `m_JetLength` | atof | 180 | **有效** |
| `SpreadSpeed` | `:50` DEFINE_INPUT FLOAT `"SpreadSpeed"` | **是**（同上） | `m_SpreadSpeed` | atof | **缺 → 0** → 粒子无横向扩散 | **需补**（R693 已补 15） |
| `Speed` | `:51` DEFINE_INPUT FLOAT `"Speed"` | **是** | `m_Speed` | atof | 80 | 有效 |
| `Rate` | `:52` DEFINE_INPUT FLOAT `"Rate"` | **是** | `m_Rate` | atof | **缺 → 0** | **需补**（R693 已补 12） |
| `rendercolor` | 基类 `baseentity_shared.cpp:323-330` | 是 | `m_clrRender` | `V_StringToColor32` | `170 190 210`（3 分量） → **a=0** | **需补第 4 分量** |
| `renderamt` | 基类 `:332-336` | 是 | `m_clrRender.a` | `Q_atoi` | **缺** → 沿用 0 | 与 rendercolor 顺序敏感 |
| `spawnrate`（旧写 12） | **CSteamJet 无此字段**（属 `smoke_trail`/`dust`/`func_dust` 等；`steamjet.cpp` 全文无 `spawnrate`） | 否 | — | — | 被静默忽略 | **非法键，无效** |
| `Opacity`（旧写 50） | **CSteamJet 无此字段** | 否 | — | — | 被静默忽略 | **非法键，无效** |
| `spawnflags` | 基类/实体字段（`SendPropInt(m_spawnflags)`；FGD `:2054-2057` `1 "Emissive"`） | 是 | `m_spawnflags` | atoi | 缺 → 0（非发光） | 见 §4.4 |
| `angles` / `origin` | 基类 | 是 | 朝向/位置 | — | `0 0 0` / 各点 | 朝向 `+X` 喷 |

（`steamjet.h` 无 `KeyValue` 重写；`steamjet.cpp` 的 datadesc 只有以上 6 个 KEYFIELD + 4 个 INPUT + 3 个 InputFunc，无 `density/spawnrate/Opacity`。）

### 4.2 缺 `InitialState` → `m_bEmit=false`（不发射）

- `steamjet.cpp:68-84` `CSteamJet::Spawn`：`if ( m_InitialState ) { m_bEmit = true; }` —— 没有 `else`；`m_bEmit` 由 `operator new` 清零（`baseentity.cpp:3856-3861`）为 0。
- FGD `base.fgd:2059-2063`：`InitialState(choices) : "Initial State" : 0` → `0 "Off" / 1 "On"`（默认 Off，与代码一致）。
- 另两种点亮方式均不可达：`Use`（`:94-107` `if (!pActivator->IsPlayer())` 对玩家免疫）；输入 `TurnOn/TurnOff/Toggle`（`:54-56`、`:113-116`）需要 `targetname` + 上游 `logic_relay` 等 —— 旧 BSP 的 8 个 env_steam **都没有 targetname**（键串里没有 `targetname` 键）。
- → 旧 BSP 8 处蒸汽**根本没有粒子生成**（不是"看不到"，是"不存在"）。

### 4.3 客户端 `m_Lifetime`、TimedEvent（`Rate=0` 的行为）

- `c_steamjet.cpp:176-188` `OnDataChanged`：`m_Lifetime = m_JetLength / m_Speed;`（每次数据变化重算）；`:196-217` `Start`：`m_ParticleSpawn.Init(m_Rate); m_Lifetime = m_JetLength / m_Speed; UpdateLightingRamp();`
- 客户端构造默认值（`:142-162`：`m_SpreadSpeed=15, m_Speed=120, m_StartSize=10, m_EndSize=25, m_Rate=26, m_JetLength=80, m_bEmit=true`）会被服务端网络值覆盖（`DT_SteamJet` 全字段都发），所以服务端没给键就是 **0**（客户端默认值只存在于首次数据到达之前的几帧）。
- `c_steamjet.cpp:280-291` `Update`：`if ( m_bEmit ) { … while ( m_ParticleSpawn.NextEvent(tempDelta) ) ++nToEmit; }`
- `game\client\timedevent.h:30-34` `Init(rate){ m_TimeBetweenEvents = 1.0f/rate; m_fNextEvent = 0; }`；`:41-58` `NextEvent(curDelta)`：首帧 `curDelta >= 0` → `true`，`m_fNextEvent = inf`（rate=0 时 1/0=inf）；下一帧 `curDelta >= inf` 为假 → `m_fNextEvent = inf` 永远 → **rate=0 时只会发 1 个粒子（首帧），之后永不再发**。rate=12 时 `m_TimeBetweenEvents=0.0833s`，约 12 个/秒（与 FGD `:2076` "particles per second" 一致）。
- 旧 BSP 实际值：`JetLength=180`、`Speed=80` → **`m_Lifetime = 180/80 = 2.25 s`**（`r693_audit_sim.json` 中 8 行 `sim.lifetime=2.25` 一致）；`Rate=0`。
- 修复后（R693：`Rate=12, Speed=80, JetLength=180`）→ `m_Lifetime=2.25`，`m_TimeBetweenEvents=0.0833`，稳态在途粒子数 ≈ `Rate×Lifetime = 12 × 2.25 = 27` 个（另加帧抖动 ±1）。
- 发射前还有一道门：`:314-338` `if ( m_ParticleEffect.WasDrawnPrevFrame() )`（上一帧在屏幕上可见才真正 AddParticle）；粒子初速 `FRand(-SpreadSpeed,SpreadSpeed)*right/up + Speed*forward`（`:323-326`）→ 旧 BSP `SpreadSpeed=0` 时是一条直线；R693 补 15 后有锥形扩散。

### 4.4 颜色与 alpha（为什么 a=0 会让粒子彻底不可见；以及发光与否）

`c_steamjet.cpp:403-448` `RenderParticles`：
```cpp
float lifetimeT = pParticle->m_Lifetime / (pParticle->m_DieTime + 0.001);       // :413
float fRamp = lifetimeT * (STEAMJET_NUMRAMPS-1); int iRamp=(int)fRamp; …        // :414-418 采样光照 ramp
float sinLifetime = sin(pParticle->m_Lifetime * 3.14159f / pParticle->m_DieTime); // :424
RenderParticle_ColorSizeAngle( …, vRampColor, sinLifetime * (GetRenderAlpha()/255.0f),
                               FLerp(m_uchStartSize, m_uchEndSize, pParticle->m_Lifetime), m_flRoll ); // :437-443
```
- `game\client\particle_util.h:306-316` `RenderParticle_ColorSizeAngle`：`if ( alpha < 0.001f ) return;`（**不生成任何顶点**）；顶点色 `ubColor[3] = (uchar)RoundFloatToInt(alpha*254.9f)`（`:326`）。
- → `GetRenderAlpha()==0` 时粒子 alpha 恒为 0 → 被丢弃 → **即使发射也完全不可见**。旧 BSP 的 `rendercolor=170 190 210`（3 分量）→ a=0 → 双重不可见。
- 颜色 ramp（`c_steamjet.cpp:479-537` `UpdateLightingRamp`）：沿喷射轴取 `STEAMJET_NUMRAMPS` 个采样点做 `WorldGetLightForPoint(vTestPos, false)`（:511）；`if ( IsEmissive() )`（:513；`IsEmissive(){ return m_spawnflags & SF_EMISSIVE; }`，`:21,:49`，`SF_EMISSIVE=0x00000001`）→ **加** `GetRenderColor()/255` 并 clamp 到 [0,1]；**否则**乘 `GetRenderColor()/255`（:523-528）；最后按最大分量归一化（:530-535）。
- → 非 Emissive 时蒸汽是"受场景光照×渲染色"的灰白烟；若在暗处（maze 是暗场景）可能很暗。R693 修复没加 `spawnflags=1`，因此蒸汽在暗区亮度取决于现场光照× (170,190,210)/255 —— **若实机看着太暗，可把 `spawnflags` 设 `1`（Emissive）**（这是体验建议，不是 bug）。
- 贴图：`m_nType=0`（STEAM_NORMAL）用 `g_Mat_DustPuff[0]`（`c_steamjet.cpp:200-205`）；`m_nType=1` 用 `sprites/heatwave`（热浪，用另一个渲染函数 `RenderParticle_ColorSizePerturbNormal`，`:350-400`）。

### 4.5 `StartSize/EndSize` 的源码 quirk：`FLerp` 把"秒"当 0..1 进度 → 终尺寸被放大

- `c_steamjet.cpp:331-332`：`m_uchStartSize = m_StartSize; m_uchEndSize = m_EndSize;`（字段 `unsigned char`，见类定义）
- `:442`：`FLerp(pParticle->m_uchStartSize, pParticle->m_uchEndSize, pParticle->m_Lifetime)` —— 第三个参数传的是**秒**（0..DieTime=2.25），而不是 0..1。
- `particle_util.h:306-349`：`size` 是 `float`，直接当四边半宽（`pos.x + (±ca±sa)*size`），不做截断。
- → `StartSize=12, EndSize=42, L=2.25` 时，粒子半宽随时间从 12 线性涨到 `12 + (42-12)×2.25 = 79.5`（到死亡瞬间约 160u 宽）。即设计意图"12→42"不会达成，实际是"12→~79.5"。
- **若想要"头 12 → 尾约 42"**：令 `EndSize = StartSize + (目标尾值 − StartSize)/L`，本例 `12 + (42−12)/2.25 = 25.33`（取 25）。这是可选调参，不是必修项；但评估"蒸汽是否太大/糊屏"时必须按 §4.5 的公式看。

### 4.6 修前/修后期望值对照（供实机 NetProps 核对）

| 字段（VScript/NetProps） | 旧 BSP（8 处） | R693 修复后（8 处） |
|---|---|---|
| `m_bEmit` | 0（不发射） | 1 |
| `m_Rate` | 0 | 12 |
| `m_SpreadSpeed` | 0 | 15 |
| `m_Speed` | 80 | 80 |
| `m_JetLength` | 180 | 180 |
| `m_StartSize` | 12 | 12 |
| `m_EndSize` | 42 | 42 |
| `m_nType` | 0 | 0 |
| `m_flRollSpeed` | 8 | 8 |
| `m_spawnflags` | 0（非 Emissive） | 0（非 Emissive；若想更亮可设 1） |
| `m_clrRender`（RGBA） | 170,190,210,**0** | 170,190,210,**255** |
| `m_nRenderMode` | 0 | 0（粒子不走 sprite shader；无关） |
| 客户端 `m_Lifetime` | 2.25 | 2.25 |

---

## 5. 其它类的逐项分类（alpha / 透明度 / 可见性 是否真受影响）

### 5.1 `func_precipitation`（maze_rain，仅 maze_c1）

BSP 键串（BSP 原序）：
```
model=*26; targetname=maze_rain; rendercolor=180 200 230; renderamt=140; preciptype=0; density=60; classname=func_precipitation; hammerid=7464
```
源码核实：
- `game\server\effects.cpp:1476-1498` 类 `CPrecipitation`（`CNetworkVar(PrecipitationType_t, m_nPrecipType)` :1487；datadesc：`DEFINE_KEYFIELD( m_nPrecipType, FIELD_INTEGER, "preciptype" )` :1495，`m_flMinSpeed`/`m_flMaxSpeed` 等；**没有 `density` 键**），无 `KeyValue` 重写 → `density=60` 走 datamap 查找失败被忽略（`baseentity_shared.cpp:441-448` 返回 false，上层不报错）。
- `effects.cpp:1550` 附近 `Spawn`：`m_nRenderMode = kRenderEnvironmental;`（服务端强制 10，表"此实体自身不渲染"）。
- 客户端 `game\client\c_effects.cpp:422`：`m_flDensity = RemapVal( GetRenderAlpha(), 0, 100, 0, 1 );`（注释/上下文 `:410-425`）→ A=140 → **m_flDensity = 1.40**（无 clamp，>1.0 即 140% 密度）。
- 雨丝（preciptype 0）绘制 `:690-703`：颜色硬编码白 `{1,1,1,rainalpha}`（`r_rainalpha` 相关 `:403-404`），**不读 `GetRenderColor()`**；`GetRenderColor()` 只在 snowfall（preciptype 3，`:2899-2905`）分支被用。
- `:1625`：`density = m_flDensity * 0.001`（参与粒子数/生成概率）；`:2632` snowfall 同样 `GetRenderAlpha()`。
- 结论：**不受 3 分量色影响**（RGB 没被读；alpha 由 `renderamt=140` 覆盖成 140）。存在两点"卫生/风险"：
  1. **键序敏感**：现值 140 纯粹依赖"rendercolor 在前、renderamt 在后"。若哪天生成器顺序反过来（renderamt 先、rendercolor 后），a 会被清 0 → `m_flDensity=0` → 不下雨。防御写法：`rendercolor` 写 4 分量并把第 4 值设成与 `renderamt` 相同（如 `180 200 230 140`）。
  2. 密度 140 略超 FGD 建议 0–100（`base.fgd:6020` `renderamt(integer) : "Density (0-100%)" : 100`），属"超范围但引擎不 clamp，行为=更密"，不是错。
  3. `density=60` 是无效键（CSmokeStack 的键，`effects.cpp:87` 附近），建议删掉以免误导读者。

### 5.2 `env_sun`（7 个：bridge ×3 无键；island_c1/c2 `rendercolor=255 214 166`；wheat_c1/c2 `rendercolor=255 195 140`）

- `game\server\sun.cpp:67` `LINK_ENTITY_TO_CLASS(env_sun, CSun)`；`:70-93` datadesc：`DEFINE_KEYFIELD( m_clrRender, FIELD_COLOR32, "rendercolor" )`（:78）等，无 `rendermode` 处理；`:113-175` `Activate` 注册太阳；`SendProp`（:55）把 `m_clrRender` 作为 int32 传出。
- `game\client\c_sun.cpp:23-24` RecvPropInt→RecvProxy_Int32ToColor32；`:59-76` 只做 `GetRenderColor()` 的 RGB 归一化（按最大分量缩放）后作为屏幕光晕叠加色。
- 结论：**alpha 从不被读，3 分量无害**；只是不干净，建议统一写 4 分量 `R G B 255`。

### 5.3 `prop_door_rotating_checkpoint`（35 个，其中 29 个带 `rendercolor=255 255 255`）

- 服务端 `game\server\props.cpp:7976-8034` `CPropDoorRotatingCheckpoint`（基类 `CPropDoorRotating`，datadesc 只有 `m_hasUnlockSequence` 等逻辑字段，**无渲染键处理**）；无 `KeyValue` 重写；`rendercolor` 走基类 `baseentity_shared.cpp:323-330` → `m_clrRender=(255,255,255,0)`。
- 渲染走普通模型路径；`m_nRenderMode=0` → `clientalphaproperty.cpp:236` `blend=255`；`c_baseentity.cpp:2307-2336` `DrawModel`（模型分支）；A 位被忽略；RGB=255 即"不染色"。
- 结论：**无害**（不洁）。若日后有人给它加 `rendermode 5/7`，a=0 会真的把门变透明——建议统一 4 分量写 `255 255 255 255`。

### 5.4 `func_brush`（367 个）

- 服务端 `game\server\modelentities.cpp:20-45` `CFuncBrush` datadesc（`m_iSolidity`、`m_iDisabled`、`m_bSolidBsp`、`m_iszExcludedClass`…，**无渲染键**），渲染走 brush 路径：`c_baseentity.cpp:2307-2336` `DrawModel`（`SetBlend(instance.m_nAlpha/255)` 后 `DrawBrushModel`）；`clientleafsystem.cpp:2219` + `clientalphaproperty.cpp:236`：Normal → instance alpha = 255。
- 本线扫描：**367 个 func_brush 中 0 个带 rendercolor/renderamt**（`r693_audit_sim.json` `hasRenderKey=false`）。
- 结论：现况干净，无需处理；若以后给 brush 加 `rendermode 5` 之类，必须同时给 `rendercolor` 第 4 分量，否则 alpha=0 会使其不可见。

### 5.5 参考：69 个 `env_sprite`（合规样本）

- 分布：city 8/7/8、highrise 8/7/8、metro 3/3/5、skyisle 3/3/3、cruise 1/1/1（合计 69）。
- 键序统一为 `renderamt=255 | rendercolor=R G B 255 | rendermode=5`（4 分量）；其中 metro_c3 的 2 个是 `renderamt=190 | rendercolor=255 176 64 190` → effA=142，其余 67 个 effA=255。
- 判定：**正常**（Additive 下 alpha 生效）。这也是 R693 修复后 `env_glow` 的同类形态。

---

## 6. 可复用审计判定规则（给 repo 的实体审计脚本落地）

### 6.1 逐实体"键序模拟器"（JS 风格伪代码，中文注释）

```js
// 输入：来自 BSP 实体 lump 的原始键值数组 keys（保持 BSP 原序，不可排序、不可按 VMF 顺序假设）
// 输出：该实体在 ParseMapData→CBaseEntity::KeyValue 逐键处理后的渲染相关状态 + 诊断
function simulateRenderEntity(cls, keys) {
  // 1) 初始值：baseentity.cpp:619-620（颜色 255,255,255,255）、operator new 清零（mode/fx=0）
  let r=255, g=255, b=255, a=255, mode=0, fx=0;
  const kv = {};                       // 原始键表（后写的覆盖先写的，与 parse 行为近似；用于查名）
  for (const {k, v} of keys) kv[k.toLowerCase()] = v;

  // 2) 逐键按 BSP 顺序应用（baseentity_shared.cpp:298-305）
  for (const {k, v} of keys) {
    const key = k.toLowerCase();
    if (key === "rendercolor" || key === "rendercolor32") {
      // V_StringToColor32：V_StringToIntArray(4) 缺项补 0，byte 截断不 clamp（strtools.cpp:2510-2544）
      const parts = v.trim().split(/\s+/).map(x => parseInt(x, 10) || 0);
      while (parts.length < 4) parts.push(0);           // 3 分量 → a=0 的根源
      r = parts[0] & 255; g = parts[1] & 255; b = parts[2] & 255; a = parts[3] & 255;
    } else if (key === "renderamt") {
      a = (parseInt(v, 10) || 0) & 255;                  // Q_atoi → SetRenderAlpha(byte)
    } else if (key === "rendermode") {
      mode = (parseInt(v, 10) || 0) & 255;               // FIELD_CHARACTER → (char)atoi
    } else if (key === "renderfx") {
      fx = (parseInt(v, 10) || 0) & 255;
    }
    // 其它键交给"按类"的表判定（见 6.2）
  }

  // 3) 派生量（按类）
  if (cls === "env_sprite" || cls === "env_glow" || cls === "env_sprite_oriented") {
    const brightness = a;                                // sprite.cpp:257 SetBrightness(GetRenderAlpha())
    const leafA = (mode === 0) ? 255 : a;                // clientalphaproperty.cpp:236
    const effA = Math.trunc((brightness * leafA) / 255 + 0.5); // sprite.cpp:834 + c_sprite.cpp:364 int 截断
    return { r, g, b, a, mode, fx, brightness, leafA, effA, ...classRules_sprite(cls, kv, {mode, a, effA}) };
  }
  // …env_steam / func_precipitation / env_sun / 模型实体 / brush 分支见 6.2
}
```

### 6.2 按类判定表（直接可写成 if/else 或规则数组）

| 类 | 关键输入（模拟后） | 判缺陷 | 判"无害但不洁"（建议改 4 分量） | 备注 |
|---|---|---|---|---|
| `env_sprite` / `env_glow` / `env_sprite_oriented` | `mode`、`m_clrRender=(r,g,b,a)`、`brightness=a`、`effA` | ① `mode ∈ {5,7,9,3,1,2}` 且 `effA==0` → **不可见(error)**；② `mode==0` 且 rendercolor 3 分量（a==0） → **Normal 不透明方块缺陷(error)**（除非 model 是 UnlitGeneric+$additive 类） | ③ `mode==0` 但 4 分量色（a≠0）→ 行为无影响，建议统一成 Additive；④ `GlowProxySize>64` → 服务端 DevWarning+clamp（warn） | `env_glow` 一律建议改成 `env_sprite`（FGD/编辑器不认）；`rendermode` 缺省=0 |
| `env_steam` / `env_steamjet` | `InitialState`→`m_bEmit`、`Rate`、`Speed`、`JetLength`、`StartSize`、`EndSize`、`SpreadSpeed`、`Type`、`m_clrRender.a`、`spawnflags`、有无 `targetname` | ① `InitialState` 缺/0 且无目标名接线 → **不发射(error)**；② `Rate<=0` → 首帧 1 发后停(error)；③ `m_clrRender.a==0` → 粒子全丢弃(error)；④ `Speed<=0` → `m_Lifetime=JetLength/0`（inf/NaN，按 infinite 处理，error）；⑤ 出现 `spawnrate`/`Opacity`/`density` 等非 CSteamJet 键 → **无效键(warn，删)** | ⑥ `SpreadSpeed==0` → 直线喷（warn）；⑦ `spawnflags&1==0` → 非 Emissive，暗区偏暗（info）；⑧ `EndSize` 按 §4.5 换算观感（info） | `JetLength`/`SpreadSpeed`/`Speed`/`Rate` 虽是 INPUT 但都带 KEY 位，BSP 里写它们**有效**；`StartSize/EndSize/InitialState/Type/RollSpeed` 是 KEYFIELD |
| `func_precipitation` | `renderamt`（=密度 0–100）、`preciptype`、`rendercolor`、`m_nRenderMode`（Spawn 后=10） | ① `renderamt==0` → 密度 0，不下雪/雨(error for preciptype 0..3)；② 3 分量 rendercolor 且 BSP 顺序是 `renderamt` 在前 → **a=0→密度0(error)**；③ `density` 键存在 → 无效(warn) | ④ `renderamt>100` → 密度>100%（info，不 clamp）；⑤ `preciptype∈{0,1,2}` 时 `rendercolor` 不被读（雨/雪/灰硬编码，info）；⑥ preciptype 3（Snowfall）才读 `rendercolor` | 键序敏感是最大陷阱 |
| `env_sun` | `m_clrRender` | 无（RGB 归一化，a 不读） | rendercolor 3 分量 → 建议补 255 | 无 rendermode 概念 |
| 模型实体（`prop_door_rotating_checkpoint` 等） | `mode`、`m_clrRender` | `mode∈{5,7,9,1,2,4}` 且 `a==0` → 不可见(error)；其它 mode（如 3）按引擎惯例 warn | `mode==0` 且 3 分量色 → 无害但不洁（建议 4 分量 255） | `mode==0` 时 `ComputeRenderAlpha=255` |
| `func_brush` 等 brush | 同模型；`mode`、`m_clrRender` | 同上（非 0 mode 且 a==0 → 不可见） | 无渲染键 → ok | 现无一例带键 |

### 6.3 已知陷阱清单（写审计脚本时逐条规避）

1. **别假设键序**：VMF 写入顺序 ≠ BSP 落盘顺序（实证：`env_glow` 是 `renderamt` 先、`rendercolor` 后；`maze_rain` 是 `rendercolor` 先、`renderamt` 后）。只能读 BSP 里的键序并顺序模拟。
2. **3 分量 rendercolor 必然 a=0**：`V_StringToIntArray` 对缺项补 0；`rendercolor32` 同函数同行为。想保留 alpha 必须写 4 分量，或保证 `renderamt` 在其后出现（**不推荐依赖顺序**）。
3. **byte 截断不 clamp**：`renderamt=300` → 44；`rendercolor "300 …"` 同样截断；`rendermode` 是 `(char)atoi`（0..255 范围内无碍）。
4. **`DEFINE_INPUT` 也带 KEY 位**：`datamap.h:198`。判断某键是否"被接受"不能只看 `DEFINE_KEYFIELD`；要查 datadesc 里是否有同名 `DEFINE_INPUT`（本工程 `env_steam` 的 `JetLength/SpreadSpeed/Speed/Rate` 就是这种）。反之没有任何 datadesc 条目的键（`spawnrate`、`Opacity`、`density`）会被静默忽略。
5. **`$ignorevertexcolors` 默认字符串无效**：不在 VMT 里显式写就是 0（`shadersystem.cpp:895-928`），Additive 顶点色生效。
6. **Normal 不读 alpha/亮度**（`sprite_dx9.cpp:222-234`）——审计判定要按 mode 分流，别把 Additive 的公式套给 Normal。
7. **VTF mip 顺序是"最小→最大"**：直接取 `imageOffset` 解码大图会错位；按 `imageOffset + Σ 较小 mip 字节数` 才是 mip0。
8. **VTF/mip/`$spriteorientation`**：`vp_parallel` 平行屏幕；`$spriteorigin [0.50 0.50]` 居中。
9. **客户端默认值会被服务端覆盖**：C_SteamJet 构造里的默认（Rate 26 等）不能当成 BSP 缺键后的真实值；一切以服务端字段为准（网络表全发）。
10. **`env_glow` 不在 FGD 里**（三份 FGD 均 0 命中）；审计/修复应统一产出 `env_sprite`。
11. **steam 的 `StartSize/EndSize` 是 `unsigned char`**（`c_steamjet.cpp:331-332`），>255 截断；`FLerp` 第三参是秒不是 0..1（§4.5）。
12. **粒子/alpha 阈值**：`alpha<0.001` 直接不画（`particle_util.h:315`），所以 `GetRenderAlpha()==0` 是硬隐身，不会"几乎看不见"。

---

## 7. 实机验证建议（留给有权限动游戏的那条线；本线未执行）

### 7.1 VScript / NetProps 应读字段与期望值

建议加载地图后对每个实体按 `classname` 枚举（服务端 `Entities.FindByClassname` 或控制台脚本；旧 BSP 的 `env_glow` 的 classname 仍是 `env_glow`，服务端 `GetClassname()` 返回的就是 BSP 里那个字符串；客户端类为 `C_Sprite`）。

| 目标 | 字段 | 旧 BSP 期望 | R693 修复后期望 |
|---|---|---|---|
| 全部 | `GetClassname()` / `GetName()` / `GetOrigin()` | env_glow / (空) / §2.5 坐标 | env_sprite / (空) / 同坐标 |
| 全部 | `m_nRenderMode`（服务端网络字节） | 0 | 5 |
| 全部 | `m_nRenderFX` | 0 | 0 |
| 全部 | `m_clrRender`（int32，见下） | city/highrise: RGBA(255,220,120,0) | (255,220,120,200) |
| env_sprite/env_glow | `m_nBrightness`（8bit） | 0 | 200 |
| 同上 | `m_flSpriteScale` | 2.5 | 2.5 |
| 同上 | `m_flGlowProxySize` | 8 | 8 |
| env_steam ×8 | `m_bEmit` | 0 | 1 |
| 同上 | `m_Rate` / `m_SpreadSpeed` / `m_Speed` / `m_JetLength` | 0 / 0 / 80 / 180 | 12 / 15 / 80 / 180 |
| 同上 | `m_StartSize` / `m_EndSize` / `m_nType` / `m_flRollSpeed` | 12 / 42 / 0 / 8 | 同 |
| 同上 | `m_spawnflags` | 0 | 0（若要更亮改 1） |
| 同上 | `m_clrRender` | RGBA(170,190,210,0) | (170,190,210,255) |
| maze_rain | `m_nRenderMode` / `m_nPrecipType` / `m_clrRender` | 10 / 0 / (180,200,230,140) | 同（未改） |
| env_sun ×4 | `m_clrRender` | island (255,214,166,0)、wheat (255,195,140,0) | 同（未改，无害） |
| door ×29 | `m_clrRender` | (255,255,255,0) | 同（未改，无害） |

**`m_clrRender` 的 int32 读法**：网络字段按 `R<<24 | G<<16 | B<<8 | A` 打包（发送端 `public\dt_send.cpp:240-244` `pOut->m_Int = LittleDWord(*(uint32*)pData)`；接收端 `game\client\c_baseentity.cpp:500-508` `RecvProxy_ClrRender` 再 `LittleDWord` 还原后拆 r/g/b/a；基类发送声明 `game\server\baseentity.cpp:515-518`）。例：
- 修后 env_sprite：(255,220,120,200) → `0xFFDC78C8`（→ 有符号 int = -2328376 或直接用按位拆）。
- 旧 env_glow：(255,220,120,0) → `0xFFDC7800`。
- 修后 env_steam：(170,190,210,255) → `0xAABED2FF`。
- 修后 effA 验算：brightness 200 × leaf 200 /255 +0.5 → 157。

### 7.2 截图机位（noclip 飞到位，**不要用 setpos 实拍**）

| 对象 | 目标 origin | 建议机位（相对目标） | 建议 `setang` | 期望画面 |
|---|---|---|---|---|
| city_c3 env_glow→env_sprite | (4646.41, 3009.11, 519) | 沿 −X 后退约 100u、抬高约 10u → (4546.4, 3009.1, 529)（被挡就改 ±Y 方向同样 100u） | `0 6 0`（水平望 +X，微微俯） | 修后：暖色半透明光晕（effA 157，不过曝不遮电台）；若在未修图/想对比：应为"白斑+黑角的 160u 不透明方块"而非隐身 |
| highrise_c3 env_glow→env_sprite | (4646.41, 3009.11, 519) | 同上 | `0 6 0` | 同上 |
| metro_c3 env_glow→env_sprite | (4558.77, 3137.06, −712) | (4458.8, 3137.1, −702) | `0 6 0` | 同上（注意 metro_c3 另有 2 个 effA=142 的参考光晕可同屏对照） |
| maze_c1 env_steam ×4 | (900,1200,8)、(2200,900,8)、(2000,2300,8)、(700,2200,8) | 距 ~100u 略后退、抬高 60u → (x−100, y, 68)（z=8 的管口在地面，需俯视） | `0 31 0`（≈31° 俯角） | 修后：1 秒内出现喷向 +X 的粒子柱（约 27 个在途、呈锥形）；未修：完全无粒子 + 控制台/NetProps `m_bEmit=0` |
| maze_c3 env_steam ×4 | 同 c1 四个 xy、z=8 | 同上 | `0 31 0` | 同上 |
| maze_c1 maze_rain | 覆盖整个区域的 brush（`model=*26`） | 站到室外露天空地、抬头/平视均可 | 任意 | 雨丝为白色细线（密度 140%，比默认 100% 略密）；调 `renderamt` 无关，调 `r_rainalpha` 可看得到变化 |

（若机位被墙体/道具遮挡，可在同高度绕目标换 ±X/±Y 方向，保持距目标 80–120u；近距离更容易看清光晕边缘是否仍有黑角。）

### 7.3 console 注意项

- `sv_cheats 1`（`r_drawsprites` 是 FCVAR_CHEAT，见 `c_sprite.cpp:27` 的 ConVar 定义；`noclip` 也需 cheats）。
- **实拍取景禁用 `setpos`**（用户既定偏好：leaf 空洞会全黑）；用 `noclip` + 方向键/`+forward` 飞到机位，`setang` 调视角即可（瞬移只用于功能测试，不用来截取景）。
- `r_drawsprites 1`（默认 1；置 0 会全部 sprites 不画，排查"是实体没生成还是被 cvar 关了"时用）。
- 查 steam 粒子：`r_drawparticles 1`（确认没被关）；若怀疑粒子被剔除，站近些（`WasDrawnPrevFrame()` 门，`c_steamjet.cpp:314`）。
- `developer 1`：`env_sprite` 的 `GlowProxySize>64` 才会 `DevWarning`（`sprite.cpp:215-221`）；`Light Cache`/材质警告会随 `developer` 打出来，可顺带看有没有 `$spriteRenderMode` 相关告警。
- 控制台核对：`ent_text`/`ent_fire` 或 VScript 读 NetProps（推荐 VScript，按 §7.1 的字段名）。`ent_fire <name> TurnOn` 不在计划内（8 个 env_steam 无 targetname）。
- 若改完实机看 maze 蒸汽太暗：先确认不是 `m_spawnflags` 缺 Emissive（§4.4），再决定是否 `spawnflags=1`。

### 7.4 通过/不通过判据（建议）

1. 3 张 c3 地图：`env_sprite`×1、`m_nRenderMode=5`、`m_clrRender=(255,220,120,200)`、`m_nBrightness=200` → 画面为暖色光晕且不遮电台文字。
2. maze_c1/c3：8 个 env_steam `m_bEmit=1`、`m_Rate=12`、`m_SpreadSpeed=15`、`m_clrRender.a=255` → 每处可见持续蒸汽（在途粒子约 27、锥形扩散）。
3. maze_c1：`maze_rain` 仍有雨（`m_nPrecipType=0`、服务端 `m_nRenderMode=10`，密度 1.40）。
4. 各图无回归：`env_sprite` 69 个 / env_sun / 门 / func_brush 均不因本轮修改改变。

---

## 8. 局限与未验证项（诚实边界）

1. **全部为源码/数据推导，未实机**：本学习线按规则不启动游戏、不编译、不截图；§3.8 的"不透明方块"观感、§7 的机位效果均为推导 + 建议，须由执行线在实机确认。
2. **`Q_atoi` 的实现在本源码树未找到定义**（只在使用处看到 `baseentity_shared.cpp:334`）；从名称与用法推断为整数字符串→int（与 `atoi` 同义），此后 `SetRenderAlpha(byte)` 截断低 8 位。若不成立（例如 `Q_atoi` 含 clamp），只影响 >255 值的边角情形，不影响本报告所有 0–255 范围的数值。
3. **"客户端默认值仅存在到首个数据包"**属引擎常规（网络表全字段发送）的推断；未实机抓包。
4. **`StartSize/EndSize` 观感**（§4.5）是按 `FLerp` 语义推导的数值结论（12→79.5），未实机量像素；是否"糊屏"还取决于 `g_Mat_DustPuff[0]` 贴图与密度，建议实机目测确认。
5. **`m_clrRender` 的 int32 位序**按"R 在高字节"的常规约定给出示例；实机读值请按位拆或直接以四元拆包核对，不要依赖示例的十进制。
6. **`light_glow02_add_noz.vmt`（UnlitGeneric）** 路径的渲染差异仅做了文本核实（不走 Sprite_DX9），本项目是否引用它未做单独扫描（探针 2 的 refs 里是手动选的 4 个 VMT）。

---

## 9. 信心指数与逐项把握度

**整体信心指数：8.5 / 10**（源码逐行 + 官方数据实测 + 自写探针可复跑；扣分项=未实机、Q_atoi 缺定义、观感类结论属推导）。

| 项 | 把握度 | 依据 |
|---|---:|---|
| `env_glow` 是 `CSprite` 别名、FGD 无此名 | 0.98 | `sprite.cpp:35-37`；3 份 FGD grep=0；`baseclientstate.cpp:2017-2047` |
| 3 分量 rendercolor → a=0；键序决定最终 a | 0.99 | `strtools.cpp:2510-2544`；`baseentity_shared.cpp:313-336`；探针模拟 490 行 |
| 缺 rendermode → Normal(0)；Normal 不混合/不读顶点色/写深度 | 0.97 | `sprite_dx9.cpp:222-234,127-138,194-200`；`c_sprite.cpp:58-61,406`；`const.h:306` |
| `$ignorevertexcolors` 默认字符串不生效、Additive 顶点色生效 | 0.93 | `shadersystem.cpp:895-928`；27 个 VMT 无该键；69 个 env_sprite 实测存在 |
| effA 公式（157 / 142） | 0.97 | `sprite.cpp:257,834`；`clientalphaproperty.cpp:236`；`c_sprite.cpp:364`；2 个 metro 样本自洽 |
| 旧 env_glow 画面 = 不透明白斑黑角方块（非隐身） | 0.85 | 纯源码推导；贴图实测（VTF 中心 255/角 0）；未实机截图 |
| `env_steam` 旧 BSP 不发射（InitialState 缺省 0、无 targetname） | 0.98 | `steamjet.cpp:39,68-84,94-107`；BSP 键串无 targetname；FGD:2059 |
| `spawnrate`/`Opacity` 无效；`Rate/SpreadSpeed/Speed/JetLength` 有效（INPUT 带 KEY 位） | 0.97 | `steamjet.cpp:34-58`；`datamap.h:198,215`；`saverestore_gamedll.cpp:46` |
| `m_Lifetime=2.25`；`Rate=0` 仅首帧 1 发 | 0.95 | `c_steamjet.cpp:186,212-213`；`timedevent.h:30-58` |
| 粒子 alpha=0 → 不画（硬隐身）；Emissive 由 spawnflags&1 决定 | 0.97 | `c_steamjet.cpp:441,479-537`；`particle_util.h:315,326` |
| `FLerp(Start,End,m_Lifetime)` 导致终尺寸 ≈79.5（12→42 设定不达预期） | 0.93 | `c_steamjet.cpp:331-332,442`；`particle_util.h:306-349` |
| `func_precipitation` 密度 1.40、雨色硬编码、`density` 键无效、键序敏感 | 0.96 | `effects.cpp:1476-1550`；`c_effects.cpp:422,690-703,1625`；`base.fgd:6020`；BSP 键串 |
| `env_sun` 无害（RGB only） | 0.95 | `sun.cpp:70-93`；`c_sun.cpp:23-24,59-76` |
| 门 / func_brush 无害（Normal、无渲染键） | 0.93 | `props.cpp:7976-8034`；`modelentities.cpp:20-45`；`c_baseentity.cpp:2307-2336`；`clientalphaproperty.cpp:236`；扫描 0 键 |
| 主代理 `total_bad=45` = 3+8+4+1+29（推断口径） | 0.85 | 数值完全吻合，但口径是推断 |
| 实机 NetProps 字段名/期望值 | 0.85 | 字段名取自 send/recv table 源码；真实机脚本接口未跑 |
| 截图机位坐标/视角建议 | 0.75 | 坐标取自 BSP 实体；遮挡与可达性未实地确认（房间/走廊几何只知部分） |

---

## 10. 建议下一步（给执行线，不是本线动作）

1. 实机按 §7.1→§7.2 顺序做一次"修前/修后"对照（若手里有旧 BSP 包可先拍旧 env_glow 的"方块"再拍修后的光晕，验证 §3.8 的更正）。
2. 给 repo 审计脚本补 §6.1/6.2 的判定（最少加：逐键序模拟、steam 三要素、precipitation 键序敏感、`rendercolor` 4 分量卫生项），把当前 45 条"bad"细分为 error（3 env_glow + 8 env_steam）与 hygiene（4 env_sun + 1 func_precipitation + 29 door）。
3. 可选微调：maze 蒸汽若嫌终尺寸过大，把 `EndSize` 42→25（§4.5）；若暗区看不清，加 `spawnflags=1`（Emissive，§4.4）；`maze_rain` 的 `rendercolor` 补第 4 分量与 `renderamt` 一致（140）并删 `density=60`（§5.1）。