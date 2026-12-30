# R692 学习线报告：`env_sprite` 运行时颜色/亮度链路与引导光晕可读性设计

- 轮次：R692（只读学习线；未编译、未启动游戏、未改 repo / autopilot / 游戏目录）
- 源码口径：`D:\L4D2_Work\l4d2_src\l4d2_src-main`（下称 `SRC`）
- 仓库口径：`D:\L4D2_Work\repo`（下称 `REPO`）；产物/探针：`D:\L4D2_Work\_r692_study`
- 审计口径：`D:\L4D2_Work\_r692_work\logs\all_env_sprites_audit_r692.json`（`total_maps=36, total_sprites=69, bad_sprites=23`；metro 11、cruise 3、skyisle 9）
- R691 已讲过的 `V_StringToColor32` alpha 补 0 / rendermode 5/3/9 基础不再复述，本报告只写增量、纠偏与可落地规范。
- 本地只读探针（可复现，均不改其它目录）：
  - `_r692_study\probe_bsp_sprite_keyorder.mjs`：打印 final_packages 各 BSP `env_sprite` 原始键序
  - `_r692_study\probe_all_sprite_keyorder.mjs`：九套 VPK 全量 69 个精灵键序统计
  - `_r692_study\verify_pack_probe.mjs`：RGBA 打包公式边界/抽样验证
  - `_r692_study\calc_luminance_probe.mjs`：WCAG 相对亮度/对比度计算
  - `_r692_study\read_sprite_vmt_probe.mjs` / `probe_glow_vtf_size.mjs`：官方 `sprites/light_glow03.vmt/vtf` 参数与尺寸

---

## 0. 给主代理的 6 条高信号结论

1. **端到端公式（Additive=5）**：最终叠加 = `Tex.rgba × (R,G,B)/255 × effA/255`，其中 `effA = trunc( m_nBrightness × m_clrRender.a / 255 + 0.5 )`（`SRC\game\shared\sprite.cpp:834`、`SRC\game\client\clientleafsystem.cpp:2219`、`SRC\game\client\clientalphaproperty.cpp:236`）。`m_nBrightness` 在 `Spawn` 时被赋为 `GetRenderAlpha()`（`sprite.cpp:257`），所以**编译期配置的 `A` 会被平方**：`effA_spawn = A²/255`（255→255、220→190、190→142、160→100、128→64，四舍五入见 §1.5）。
2. **BSP 键序机制纠偏**：VBSP 并非"字母序重排"，实测 69/69 精灵的 BSP 键序 = **VMF 键序逆序**（`probe_bsp_sprite_keyorder.mjs` 对照 `_r692_work\out_r692\metro\metro_c3.vmf:228218-228225` 与 BSP 输出；`probe_all_sprite_keyorder.mjs` 统计 `amt_before_color=69 / color_before_amt=0`）。当前生成器 VMF 里把 `rendercolor` 写在 `renderamt` 之前，逆序后 BSP 里就是 `renderamt` 在前、`rendercolor` 在后 → **`rendercolor` 第 4 分量最后解析并直接覆盖 alpha**（`SRC\game\shared\baseentity_shared.cpp:323-336`）。→ 规范必须是 **`rendercolor` 第 4 分量 == `renderamt` == 目标 A**，否则顺序一变或不等值就会得到非预期亮度。
3. **新发现（P1，建议主代理裁定）**：`coord2map.mjs:8828` 的终局导视柱光晕现为 `rendercolor "255 176 64 255"` + `renderamt "190"`。按第 2 条，BSP 中 `renderamt` 先解析（A=190），`rendercolor` 后解析（A=255 覆盖）→ 实际 `A=255`、`brightness=255`、`effA=255`，原设计"renderamt=190 调暗大光晕（scale 3.0）"的档位被吃掉，并且**比原意 190²/255≈142 亮了约 1.8 倍**。修法：`rendercolor` 第 4 分量与 `renderamt` 同值；要 effA≈142 就都写 190，要 effA≈190 就都写 220。
4. **打包公式判定**：`r + g*256 + b*65536 - 16777216` 对 `r,g,b ∈ [0,255]` 整数**恒正确**（200,000 次随机抽样 0 失配；`color32_s{r,g,b,a}` `SRC\public\tier0\basetypes.h:377-380` + `SendProxy_Color32ToInt32` `SRC\public\dt_send.cpp:240-244` + `RecvProxy_ClrRender` `SRC\game\client\c_baseentity.cpp:500-508`）。但它**不是对任意输入都成立**：无 clamp，`(256,255,255)` 或 `(0,0,256)` 会算出 `0` → alpha=0 直接隐身；`(255,256,100)` 会串色成 `(255,0,101,255)`。建议在 `R656_SetSpriteRGBA` / `R661_SetSpriteRGBA` 内加 0..255 clamp（当前所有调用点都是合法字面量，见 §1.4）。
5. **源码纠偏（待实机复核确认）**：`R656` 报告与多处代码注释说"`Color*Value` → `SetRenderColor` → `m_clrRender.Init(r,g,b)` 会把 alpha 清零"。但本源码树里 `CNetworkColor32Base::Init(r,g,b)` **只 SetR/SetG/SetB，不动 A**（`SRC\public\networkvar.h:368-373`），`CSprite::InputColor*Value` 也只用现存的 g/b 重设单通道（`SRC\game\shared\sprite.cpp:620-636`）。R656 实机看到的高字节=0，完全可由"3 分量 rendercolor 在 Spawn 时已把 A 写成 0"解释。→ 建议按 V3-D 做一次实机 A/B（合法 4 分量实体上发 `ColorRedValue` 看 alpha 是否保持 255）；在结论前仍保留 NetProps 路线不变。
6. **引导可读性**：给出三级层级 + 面积换强度 + 色盲友好色板规范（§3）；关键改动建议：把"激活红 (255,72,48)"（L=0.261，相对琥珀对比仅 1.66:1，且红/绿是 CVD 最易混对）换成 Okabe–Ito 天蓝 (86,180,233)，并统一三张图语义；大光晕用"第 4 分量=目标 A"控制有效亮度而不是加大 alpha 到 255。

---

## 1. 运行时颜色-亮度链路（增量核实）

### 1.1 端到端公式

设：
- `R,G,B,A` = 服务器 `m_clrRender` 的 32 位 RGBA（`color32_s{r,g,b,a}`，`SRC\public\tier0\basetypes.h:377-380`）
- `brightness` = 服务器 `m_nBrightness`（0..255，`sprite.cpp:155` 8 位无符号）
- `leafA` = 客户端 `instance.m_nAlpha`（`clientleafsystem.cpp:2219` 取自 `CClientAlphaProperty::ComputeRenderAlpha()`）

则在 `rendermode=5 (Additive)`、`renderfx=0` 下：

```
ComputeRenderAlpha():  leafA = A                          (clientalphaproperty.cpp:236)
DrawModel():           alpha_param = int( brightness * leafA / 255 + 0.5 )   (sprite.cpp:834, 截断)
Vertex color:          (R, G, B, alpha_param)             (c_sprite.cpp:79-83, 111/117/123/129)
VS:                    vColor (SRGB 时 GammaToLinear)     (sprite_vs20.fxc:49-56)
PS:                    Sample = Tex ; Sample *= vColor ; Sample *= g_Color(材质 $color/$alpha，默认 1)  (sprite_ps2x.fxc:33-41)
Blend:                 SRC_ALPHA / ONE，禁止写深度，保留深度测试  (sprite_dx9.cpp:325-347)
最终增量 = Tex.rgb × Tex.a × (R,G,B)/255 × alpha_param/255
```

- `sprites/light_glow03.vmt` 只写了 `$spriteorientation / $spriteorigin / $basetexture`（`read_sprite_vmt_probe.mjs` 实读 VPK 输出），没有 `$color/$alpha`；着色器对 `$alpha` 未定义时默认 1.0（`SRC\materialsystem\stdshaders\sprite_dx9.cpp:51-53`），`$color` 默认白 → **constant color 乘子=1**，不会额外放大/衰减。
- 同文件 `HDRColorScale` 构造默认 `1.0`（`sprite.cpp:182`），缺省不写不会隐身；HDR 下 PS 再乘 `$HDRCOLORSCALE`（`sprite_ps2x.fxc:43-45`）。
- 纹理 `sprites/light_glow03.vtf` 为 `128×128`（`probe_glow_vtf_size.mjs` 读出 `w=128,h=128,fmt=3`）→ 精灵面片边长约 `128 × scale` 世界单位（`DrawSpriteModel` 以 `psprite->GetLeft()/GetRight()/GetUp()/GetDown() * scale` 构四边形，`c_sprite.cpp:103-106`）：scale1.2≈154u、1.4≈179u、1.5≈192u、3.0≈384u、city 8.5≈1088u。

### 1.2 相邻 rendermode 的差异（与 alpha 链路相关，增量）

| rendermode | `ComputeRenderAlpha()` | 深度测试 | GlowBlend/GlowProxySize | 证据 |
|---|---|---|---|---|
| 0 Normal | `blend = 255`（忽略 A）；`effA = brightness` | 开 | 不经过 | `clientalphaproperty.cpp:234-237`；`sprite.cpp:834`；`sprite_dx9.cpp:222-251` |
| 5 Additive | `blend = A`；`effA = trunc(brightness×A/255+0.5)` | **开**（会被近处几何遮挡，不会穿墙） | 不经过 → **GlowProxySize 对 rm5 无作用** | `clientalphaproperty.cpp:236`；`sprite_dx9.cpp:325-347`；`c_sprite.cpp:411-419` |
| 3 Glow / 9 WorldGlow | `blend = A`，另乘 `GlowBlend()` 距离/可见性衰减 | **关**（`EnableDepthTest(false)`） | 经过，使用 `m_flGlowProxySize` | `sprite_dx9.cpp:253-271`；`c_sprite.cpp:201-216, 411-419` |
| 6 Environmental / 10 None | 直接返回 0 → leaf 列表剔除，不进 DrawModel | — | — | `clientalphaproperty.cpp:159-160`；`clientleafsystem.cpp:2283-2296` |

> 由此：`GlowProxySize=10` 写在 rm5 精灵上**无运行时效果**（`c_sprite.cpp:214` 仅在 `CSprite::GlowBlend`，而 `GlowBlend` 只在 3/9 分支调用，`c_sprite.cpp:411-414`）。保留它只是"若将来切回 3/9 的防御值"，可以留，但不要把它当成 rm5 可见性的原因；同理 `metro_finale_guide_glow_*` 的注释（`coord2map.mjs:8820-8822`）需按此理解。

### 1.3 逐环证据表

| 环节 | 行为 | 证据（SRC 相对路径:行） |
|---|---|---|
| 键解析 `rendercolor` | `V_StringToColor32` → `SetRenderColor(r,g,b)` + `SetRenderAlpha(a)`；3 分量时 `V_StringToIntArray` 把第 4 项补 0 | `game\shared\baseentity_shared.cpp:323-330`；`tier1\strtools.cpp:2510-2544` |
| 键解析 `renderamt` | `SetRenderAlpha(Q_atoi)` | `game\shared\baseentity_shared.cpp:332-336` |
| 服务器 Set/Get | `SetRenderAlpha(a)=m_clrRender.SetA(a)`；`GetRenderAlpha()=m_clrRender->a`；`SetRenderColor(r,g,b)=Init(r,g,b)` | `game\server\baseentity.h:2608-2621` |
| `Init(r,g,b)` 语义 | **只设 R/G/B，保留 A**；4 参数重载才设 A | `public\networkvar.h:368-380` |
| Spawn | `SetBrightness(GetRenderAlpha())` → `brightness = A_spawn`；`SetBrightness` 写 `m_nBrightness` 与 `m_flBrightnessTime` | `game\shared\sprite.cpp:257, 530-534` |
| 命名精灵开关 | 命名且无 `spawnflags & 1` → `TurnOff()`(EF_NODRAW)；否则 `TurnOn()` | `sprite.cpp:222-230`；`sprite.h:152-154`；`sprite.cpp:560-564` |
| 服务器网络表 | `SendPropInt(m_clrRender, 32, SPROP_UNSIGNED, SendProxy_Color32ToInt32)`；`SendPropInt(m_nBrightness, 8, SPROP_UNSIGNED)` | `game\server\baseentity.cpp:518`；`sprite.cpp:155` |
| 发送转换 | `LittleDWord(*(uint32*)pData)`（小端 int） | `public\dt_send.cpp:240-244` |
| 客户端接收 | `RecvProxy_ClrRender`：`LittleDWord` → `color32 c` → `SetRenderColor(c.r,c.g,c.b)`；`SetRenderAlpha(c.a)` | `game\client\c_baseentity.cpp:500-508, 543` |
| 客户端 alpha 属性 | `SetRenderAlpha(a)`：若变，`m_clrRender.SetA(a)` + `m_pClientAlphaProperty->SetAlphaModulation(a)` | `c_baseentity.cpp:1443-1450`；`clientalphaproperty.cpp:52-55` |
| 客户端颜色读取 | `GetRenderColorR/G/B() = m_clrRender->r/g/b` | `c_baseentity.h:2347-2362` |
| 叶子 alpha | `pRLInfo[i].m_nAlpha = pAlphaProp->ComputeRenderAlpha()`；`m_nAlpha==0` 的渲染项直接剔除 | `clientleafsystem.cpp:2213-2227, 2283-2296` |
| 透明度渐隐默认 | `m_flFadeScale=0`（默认不渐变）；屏幕渐隐见 `m_flFadeScale<=0` 直接跳过；距离渐隐只在最大渲染距离最后 5% 生效 | `clientalphaproperty.cpp:29`；`clientleafsystem.cpp:2161-2163, 2007-2010` |
| DrawModel | 门槛 `IsVisible() && m_bReadyToDraw`；alpha 入参 `(float)(GetRenderBrightness() * instance.m_nAlpha) * (1/255) + 0.5f`；RGB 取自 `m_clrRender` | `sprite.cpp:778-843`（关键 782、834-837） |
| `GetRenderBrightness` | `m_flBrightnessTime==0` 时直接返回 `m_nBrightness` | `sprite.cpp:703-718` |
| 客户端创建态 | `OnDataChanged(DATA_UPDATE_CREATED)` 把 `m_nStart/DestBrightness = m_nBrightness`，无插值突变 | `sprite.cpp:723-742` |
| DrawSprite/DrawSpriteModel | rm!=Normal 时 `blend=GetBlend()`；仅 Glow/WorldGlow 调 `GlowBlend`；`Color4ubv(color)` 把 RGBA 写为顶点色 | `game\client\c_sprite.cpp:406-426, 45-137` |
| Shader | Additive：`flags = CONSTANT_COLOR | (VERTEX_COLOR unless IGNOREVERTEXCOLORS)`；`BlendFunc(SRC_ALPHA, ONE)`；`EnableDepthWrites(false)`；`FogToBlack()`；`SetPixelShaderConstant(0, COLOR, ALPHA)` | `sprite_dx9.cpp:325-347, 194-200, 117-162` |
| VS/PS | VS 把顶点色传入（SRGB 时线性化）；PS `sample *= i.color`，`sample *= g_Color`，HDR 乘 `g_HDRColorScale` | `sprite_vs20.fxc:49-57`；`sprite_ps2x.fxc:33-45` |
| 材质 | `sprites/light_glow03.vmt` 无 `$color/$alpha`（默认白/1） | `read_sprite_vmt_probe.mjs` 输出；`sprite_dx9.cpp:51-53` |

### 1.4 `R656_SetSpriteRGBA` 打包正确性评估

代码位置：`REPO\tool\lib\mechanisms.mjs:69-88` 与 `:349-368`（两份同名同实现，分别服务 cruise / skyisle 模板）；metro 对应为 `REPO\tool\vscripts\metro_gameplay.nut:45-61`（函数名 `R661_SetSpriteRGBA`，逻辑相同）。打包式：

```squirrel
local packed = r + g * 256 + b * 65536 - 16777216;   // = r | g<<8 | b<<16 | 0xFF000000 (int32)
NetProps.SetPropInt(e, "m_clrRender", packed);
NetProps.SetPropInt(e, "m_nBrightness", 255);
```

- 字节序依据：`color32_s` 成员顺序 `byte r,g,b,a`（`basetypes.h:377-380`）；服务器把小端 dword 原样发给客户端（`dt_send.cpp:240-244`），客户端 `LittleDword` 转回 `color32`（`c_baseentity.cpp:504-505`）→ `packed = 0xFF000000 | b<<16 | g<<8 | r` 与内存布局一一对应。
- 正确性范围：**所有 `r,g,b ∈ [0,255]` 整数恒正确**。`verify_pack_probe.mjs`：8 个现有调用色 + 边界全对；20 万随机抽样 `mismatches=0`。
  - 现有调用色期望值：`(255,160,48)→-13590273 (0xFF30A0FF)`；`(255,190,86)→-11092225`；`(110,220,255)→-9106`；`(255,72,48)→-13612801`；`(96,255,120)→-8847520`；`(64,196,255)→-15296`；`(255,210,64)→-12528897`。
  - Squirrel 整数位宽无论 32/64 位，值域 `[-16777216,-1]` 都在 int32 内，`NetProps.SetPropInt` 取 int 不发生截断误差；但**必须传整数**（传浮点会走值转换/报错）。
- **不"始终"正确**的情形：未 clamp。`(256,255,255)` 与 `(0,0,256)` 均算出 `0` → 高字节 0 → 精灵隐身；`(255,256,100)` 算出 `0xFF6500FF` → 实际颜色变 `(255,0,101)`（G 进位进 B）。建议加 `r = r < 0 ? 0 : (r > 255 ? 255 : r)` 三行（或 `clamp`）后再打包；并把 `m_nBrightness` 值域固定 0..255（8 位网络字段）。
- 双写 `m_clrRender` + `m_nBrightness` 的必要性：见 §1.1/§1.2，rm5 下 `leafA = A`、`effA` 又乘 `brightness`，**两者缺一不可**；且服务器后续不会自动同步 `brightness ← A`（只有 `Spawn`/`SetBrightness`/`SetTransparency`/`FadeAndDie`/`ExpandThink` 会改 `m_nBrightness`）。若未来有精灵把 `A` 从 255 调到别的值，必须同步写 `m_nBrightness`；若一直保持 A=255，则写不写 255 等价（但保留更稳）。

### 1.5 `OnPostSpawn` 时机与首帧可见性

- `DispatchSpawn(CBaseEntity*, bool)` 顺序：`RunVScripts()` → `Spawn()` → `gEntList.NotifySpawn()` → `RunOnPostSpawnScripts()`（`SRC\game\server\util.cpp:1998-2098`，关键 2013-2016、2036/2042、2089-2094）。即 `OnPostSpawn` 在该实体自身 `Spawn()` 之后同步立即调用，**不是**等第一帧。
- 但脚本里的 `AddThinkToEnt(self,"...Think")` 把首次 Think 排在 `curtime + sv_script_think_interval`，默认 `0.1s`（`game\server\vscript_server.cpp:1041-1053`）。因此：
  - `mechanisms.mjs` cruise 首帧 Think 才写 `R656_CruiseBeacon(255,160,48)`（`mechanisms.mjs:172-182`）；sky 首帧 Think 才 `R656_SkyInitColors()`（`:475-485`）；
  - `metro_gameplay.nut` 首帧 Think 还要等 `metro_mech_zone` 实体找得到（找不到每 0.15s 重试）才置 READY 并写琥珀（`metro_gameplay.nut:142-162`）。
  - 结论：**从地图 spawn 到脚本首次改色之间至少 ~0.1s（实机多帧）客户端看到的是 VMF 初值**；若 VMF 初值 alpha=0/亮度=0，这段时间内信标是完全不可见的；metro 的门禁卡光晕与导视柱光晕没有脚本补救 → 3 分量时永远不可见。
- 首帧可见性所需条件（全部满足时，实体在首个快照即按 VMF 初值绘制）：
  1. `rendercolor` 4 分量且 `A>0`（Spawn 时 `A_spawn` 同时写入 `brightness`，`sprite.cpp:257`）；
  2. 命名实体 `spawnflags=1`（否则 `TurnOff` 加 EF_NODRAW，`sprite.cpp:222-230`）；
  3. `rendermode` 为 5（或 3/9）；6/10 直接透明；
  4. 模型存在（`sprites/light_glow03.vmt` 在官方 pak01 VPK 内，探针可读）。
- 客户端 `DrawModel` 的 `IsVisible() && m_bReadyToDraw`（`sprite.cpp:782`）对 `env_sprite` 在首帧无额外未就绪风险（模型是 sprite 类型预缓存于 `Spawn→Precache()` `sprite.cpp:207-208`）。

### 1.6 其它可能"再次清 alpha / 置 brightness=0 / 隐身"的路径清单

| 路径 | 效果 | 当前生成器是否触发 | 证据 |
|---|---|---|---|
| 3 分量 `rendercolor`（A_spawn=0） | Spawn 后 A=0、brightness=0 → 永不显示 | R692 后 7 处已全部 4 分量；final_packages 旧包仍有 23 个 | `baseentity_shared.cpp:323-330`；`sprite.cpp:257`；audit JSON |
| `renderamt` 与 `rendercolor` 4 分量不等值 | 按 BSP 键序后者胜；本工程为 rendercolor 胜 → A=4 分量 | **guide glow 现为 255 vs 190，实际 255（§2 P1）** | `probe_all_sprite_keyorder.mjs`；`baseentity_shared.cpp:323-336` |
| VScript 直写 `m_clrRender` 不带 alpha 高字节 | A 被写 0 → rm5 隐身 | 未发生：3 处 helper 恒 `-16777216` 偏移 | `mechanisms.mjs:71,351`；`metro_gameplay.nut:47` |
| `Color*Value` 输入 | 源码：仅改单通道（clamp 0..255），**不动 A、不动 brightness**；与旧注释相反（待 V3-D 实机复核） | 仅作实体缺失时的兜底，正常不触发 | `sprite.cpp:620-636`；`sprite.h:165`；`baseentity.h:2618-2621`；`networkvar.h:368-373` |
| `EntFire Kill` | 实体删除（预期行为） | metro 门禁卡光晕被 relay Kill（拾取后熄灭，合理） | `metro.mjs:2456` |
| `TurnOff`/`HideSprite`/`ToggleSprite` | 加/去 EF_NODRAW（与颜色无关的隐身） | 未调用 | `sprite.cpp:560-564, 606-651` |
| `FadeAndDie(duration)` | `SetBrightness(0,duration)` → 亮度渐隐到 0 | 未调用 | `sprite.h:176-182` |
| `SetTransparency(...)` | 设 `SetBrightness(a)`（a 不是 alpha） | 未调用 | `sprite.h:157-163` |
| `ExpandThink` | 逐帧减 `SetRenderAlpha`，到 0 后 Remove | 未调用（仅 `Expand()` 会挂） | `sprite.cpp:485-502` |
| `CBaseEntity::SUB_FadeOut/SUB_PerformFadeOut` | 向 0 逼近 A，A==0 后删除 | 未调用 | `baseentity.cpp:8187-8236` |
| `renderfx` 的 Fade/Strobe/Pulse 系列 | 客户端 `ComputeRenderAlpha` 按 fx 重写 alpha（如 FadeOut→0） | 未设置（=0 None） | `clientalphaproperty.cpp:165-238` |
| `rendermode 6/10` | `ComputeRenderAlpha()` 返回 0 | 未使用（全 5） | `clientalphaproperty.cpp:159-160` |
| 客户端屏幕/距离渐隐 | `m_flFadeScale=0` 默认跳过屏幕渐隐；距离渐隐只影响最大渲染距离最后 5% | 默认参数无影响 | `clientalphaproperty.cpp:29`；`clientleafsystem.cpp:2007-2010, 2162-2163` |

> 说明：`m_clrRender` 的 `NetProps.SetPropInt` 实现在本源码树中缺失（vscript 目录只含 `vscript_server.cpp` 等，未含 NetProps 绑定），其"改完能否立即同步客户端"以 R656 实机证据为准：`br=255` 且 8 张截图可见（`REPO\reports\r656_gameplay_mechanisms.md:18,55,124`）。

---

## 2. 生成器各处 `env_sprite` 只读核对

### 2.1 现状总表（R692 工作区最新代码/最新 VMF，非 final_packages 旧包）

| 位置 | 实体 / 用途 | 现行写法（关键字段） | 风险 / 判定 |
|---|---|---|---|
| `REPO\tool\lib\metro.mjs:2316-2320` + `2434-2441` | `metro_keyglow_{alley,control}` 门禁卡光晕（琥珀 255 190 86 / 青 110 220 255） | `rendermode 5, rendercolor <glowColor 4 分量 255>, renderamt 255, scale 1.5, spawnflags 1` | ✅ 4 分量=A=255=renderamt；拾取后 `Kill`（`2456`）；无 GlowProxySize（rm5 无影响，可加可不加）。注意两色 luminance 接近（0.588 vs 0.617）→ 靠色相区分（对 deutan/protan 安全），建议保持并靠卡片本身霓虹管（`2316` cardMat 与色一致）做冗余线索 |
| `REPO\tool\lib\metro.mjs:2943-2950` | `metro_mech_beacon` 供电闸信标 | `rm5, rc "255 160 48 255", renderamt 255, scale 1.4, spawnflags 1` | ✅ 初值合法；运行时脚本（`metro_gameplay.nut:159,200,228,260`）三态切换值全在 0..255 |
| `REPO\tool\coord2map.mjs:8825-8830`（注释 `8820-8824`） | `metro_finale_guide_glow_{w,e}` 终局导视柱光晕 | `rm5, rc "255 176 64 255", renderamt "190", scale "3.0", spawnflags 1, GlowProxySize 10` | ⚠️ **P1：alpha4(255) 覆盖 renderamt(190)** → 实际 A=255、brightness=255、effA=255；原意 190 应得 effA≈142。建议 `rc "255 176 64 190"`+`renderamt 190`（或 220/220 得 effA≈190）。GlowProxySize=10 对 rm5 无作用（仅 3/9 用），仅作切 9 的防御，保留可以，但注释"使代理球能穿出灯柱几何"对 rm5 不成立，建议改注释 |
| `REPO\tool\gen_cruise.mjs:1287-1298`（注释 1291-1296） | `cruise_mech_beacon` | `rm5, rc "255 160 48 255", renderamt 255, scale 1.4, spawnflags 1` | ✅ 一致；注释"不能走 Color*Value 输入，会清零 alpha"与源码不符（§1.6 纠偏），建议补一句"以源码树为准待实机复核" |
| `REPO\tool\gen_skyisle.mjs:662-677`（注释 667-671） | `sky_mech_seal_{0,1,2}` 三印信标 | `rm5, rc 东印 "64 196 255 255" / 北西 "255 160 48 255", renderamt 255, scale 1.2, spawnflags 1` | ✅ 初值与脚本初值一致（`mechanisms.mjs:382-384` 东蓝 64,196,255、北西琥珀）；运行时蓝/琥珀/黄/绿四色均合法（`530-595`）。注意 VMF 初值东印蓝与脚本一致，无 0.1s 闪色 |
| `REPO\tool\lib\mechanisms.mjs:64-88` 与 `345-368` | `R656_SetSpriteRGBA`（cruise/sky 两模板） | `packed = r + g*256 + b*65536 - 16777216`；`SetPropInt m_clrRender` + `m_nBrightness=255`；兜底 `EntFire Color*Value` | ⚠️ 缺 clamp（当前调用字面量合法）；两处同名函数重复定义（同实现，建议注释标注"两模板各一份，改一处必须同步另一处"）；注释"Color*Value 清 alpha"需改。兜底只在实体找不到时走，安全 |
| `REPO\tool\vscripts\metro_gameplay.nut:41-67` | `R661_SetSpriteRGBA` / `R661_MetroBeacon` | 同上 + 写死 `m_nBrightness=255` | ⚠️ 缺 clamp；函数名是 `R661_` 不是任务书写的 `R656_`（内容同源）；`OnPostSpawn`（123-139）只初始化状态与挂 Think，首次写信标在 `145-161`（等 zone，README 0.15s 重试）；三态 200/228/260 |
| 补充：`REPO\tool\lib\city_center.mjs:715-722` | 城市霓虹光晕（23 处） | `rm5, rc st1.light+" 255", renderamt 255, scale 8.5(注释 5.5→8.5), GlowProxySize 10` | 4 分量一致 ✅；但 scale 8.5（面片≈1088u）+ A=255 属"大面积满强度"——夜景意图明确，仅作为 §3 曝光预算的观察样本（不改，交主代理评估） |
| 补充：`REPO\tool\lib\city_tower.mjs:1934-1938` | 塔顶航空障碍灯（红 255 60 40） | `rm5, rc "255 60 40 255", renderamt 255, scale 2.5, spawnflags 1, GlowProxySize 10` | ✅ 4 分量一致；注释同样带"字母序清 alpha"旧机制描述 |

合计：任务书列的 7 处（metro 2、coord2map 1、gen_cruise 1、gen_skyisle 1、mechanisms 1、metro_gameplay 1）+ city 2 处代码位置已逐行核对；final_packages 的 23 个坏精灵是 R692 修复前的旧包（city/highrise 23+23 个已是 4 分量），**R692 重新打包后需用 §4 V1 闸门复验**。

### 2.2 规范写法（建议固化为生成器 helper）

```js
// 规范：渲染 4 分量 + 同值 renderamt；第 4 分量 = 目标 A（0..255）
// - effectiveAlpha ≈ A²/255（Additive），A=255 → 255；A=220 → 190；A=190 → 142；A=160 → 100；A=128 → 64
// - 因为 VBSP 会把键逆序写入 BSP（rendercolor 在 renderamt 后解析并覆盖），两者必须同值，与顺序解耦
// - GlowProxySize 仅对 rendermode 3/9 有意义，rm5 可省；要留就按"大于遮挡物半径"填（导视柱 10）
doc.entity("env_sprite", {
  targetname: "metro_mech_beacon",       // 命名实体必须带 spawnflags "1"
  origin: "x y z",
  model: "sprites/light_glow03.vmt",
  rendermode: "5",                       // Additive：深度测试开、不穿墙、无 GlowProxySize
  rendercolor: "255 160 48 255",         // 4 分量：R G B A，A 必须写且 0..255
  renderamt: "255",                      // 与 A 同值（双保险，顺序无关）
  scale: "1.4",                          // 面片≈128×scale 世界单位
  spawnflags: "1",                       // Start on，否则命名精灵被 TurnOff
  // GlowProxySize / HDRColorScale 按需；HDRColorScale 缺省=1.0（不要把 1.0 以上当调亮手段）
});

// 运行时改色（保持 A=255 的状态切换）：
function Rxxx_SetSpriteRGBA(entName, r, g, b) {
  // 建议：入口先 clamp 到 0..255 整数，再打包（越界 256+ 会进位甚至把 alpha 算成 0）
  r = r < 0 ? 0 : (r > 255 ? 255 : r); g = g < 0 ? 0 : (g > 255 ? 255 : g); b = b < 0 ? 0 : (b > 255 ? 255 : b);
  local packed = r + g * 256 + b * 65536 - 16777216;  // 0xFF000000 有符号 int32
  local e = Entities.FindByName(null, entName);
  if (e != null) {
    NetProps.SetPropInt(e, "m_clrRender", packed);
    NetProps.SetPropInt(e, "m_nBrightness", 255);
  }
}
```

### 2.3 建议给主代理的最小改动清单（只列不做）

1. **P1** `coord2map.mjs:8828-8829`：`rendercolor` 第 4 分量与 `renderamt` 同值。若原意"190 档"→ `"255 176 64 190"` + `renderamt "190"`（effA≈142）；若希望更亮但仍低于满值 → `"255 176 64 220"` + `"220"`（effA≈190）；二选一由主代理按实拍定。同时改 `8820-8824` 注释中 GlowProxySize 的叙述。
2. **P2** `mechanisms.mjs:69-88 / 349-368` 与 `metro_gameplay.nut:45-61`：加 0..255 clamp；同步修正"Color*Value 清 alpha"注释（等 V3-D 结论后再定稿）。
3. **P3** `mechanisms.mjs` 两处同名 `R656_SetSpriteRGBA` 注明"双模板同步"，避免只改一份。

---

## 3. 引导光晕 / 信标可读性设计规范（不靠堆亮度、主次分明、色盲友好、不破曝光）

### 3.1 三类静态光晕现状盘点（R692 工作区口径）

| 层级（建议名） | 实例 | 颜色 RGB / A | scale → 面片尺寸 | 计划 effA（Spawn 公式） | L（WCAG 相对亮度） |
|---|---|---|---|---|---|
| L1 机关状态信标（主焦点） | `metro_mech_beacon`、`cruise_mech_beacon`、`sky_mech_seal_*` | 待机琥珀 (255,160,48) / 激活红 (255,72,48) / 完成绿 (96,255,120) / 东印蓝 (64,196,255) / 守点黄 (255,210,64) | 1.4→179u；1.2→154u | 255（当前） | 0.466 / 0.261 / 0.754 / 0.478 / 0.677 |
| L2 可交互物光晕 | `metro_keyglow_alley`（琥珀 255,190,86）/ `..._control`（青 110,220,255） | 见左，A=255 | 1.5→192u | 255 | 0.588 / 0.617 |
| L3 静态导视（出口柱） | `metro_finale_guide_glow_w/e` | 琥珀 (255,176,64) / A 现被覆盖为 255 | 3.0→384u | 现 255（原意 ≈142） | 0.527 |

> L 值来源：`calc_luminance_probe.mjs` 按 W3C WCAG 2 相对亮度公式计算（https://w3c.github.io/wcag/understanding/contrast-minimum ，Note 1：`L=0.2126R+0.7152G+0.0722B`，sRGB 线性化）。面片尺寸按 VTF 128×128 × scale（`probe_glow_vtf_size.mjs`；`c_sprite.cpp:103-106`）估算，未计距离衰减。

### 3.2 主次分层规范

| 层级 | 职责 | 数量预算（单个视野/房间） | scale（面片） | 目标 A（第4分量=renderamt） | 位置/背景 |
|---|---|---|---|---|---|
| L1 机关状态信标 | 告诉玩家"这里有事可做 / 正在进行 / 已完成"，是视觉第一落点 | 每机关区 1 个；同屏 ≤1 | 1.4–1.6（179–205u） | 255（effA 255） | 设备中心上方 ≥96u（现有 z+96 合理），背后应为暗色/中灰几何而非亮招牌 |
| L2 可交互物光晕 | 把"可拾取/可触碰"的小物件从背景里挑出来 | 每个可交互物 1 个；同室 ≤2 | 1.3–1.5（166–192u） | 255（小面积允许满值） | 贴物件表面 ≤4u（现有 kz+4），失效即 Kill/隐藏 |
| L3 静态导视 | 认路/终点方向，面积大、靠形状（灯柱+EXIT 灯箱+暖光）识别 | 每出口 2 个（工字形两向） | 2.5–3.0（320–384u） | **140–190 等效** → A=190（effA 142）或 A=220（effA 190） | 柱顶灯带外侧 + 配套 point light（现 `_light 255 176 72 70 / 340`），不抢占 L1 的亮度 |

原则：
- **面积换强度**：面片尺寸每升一档，等效 alpha 降一档（L2 192u@255 → L3 384u@142–190）。避免"大而全亮"导致画面高光区面积翻倍、曝光失衡和辉光溢出。
- **一屏一主**：玩家视野中心 15° 内只允许 1 个满强度（effA=255）光晕；同距离出现第二个时，后者降为 ≤0.6×（约 effA 150）。
- **不叠层**：同一 origin 不要叠两个 sprite；需要"核心+外晕"时，核心 scale 1.2/A255 + 外晕 scale 3.0/A≈120–160，且外晕色相与核心一致（外晕只扩面积，不再加峰值）。
- **形状冗余**：L1 旁已有 say 文本 + alarm/bell 音效（`metro_gameplay.nut:201-203` 等），颜色不是唯一信息通道；L3 同时有 EXIT 灯箱实体与暖光（`coord2map.mjs:8810-8835`）——保持这种"结构+光+音"冗余，不以加大光晕替代。

### 3.3 色盲友好色板

问题（有量化）：
- 现信标状态对 `红(255,72,48) ↔ 绿(96,255,120)` 是红绿色盲（deutan/protan，男性约 1/12，来源：NCBI/NEI 数据被 `https://accessibility.build/guides/color-blind-friendly-design` 引用）最易混淆的一对；
- 现 `琥珀(255,160,48) ↔ 红(255,72,48)` 相对亮度对比仅 **1.66:1**（`calc_luminance_probe.mjs`），红更暗（L 0.261 vs 0.466），远近/暗场下更容易被看成"同一种橙"。

建议（采用 Okabe–Ito 色盲安全色板，来源：https://clauswilke.com/dataviz/color-pitfalls.html Table 19.1 / https://jfly.uni-koeln.de/color/ ）：

| 语义 | 现在 | 建议 RGB（对应 OI 名） | 说明 |
|---|---|---|---|
| 待机 / 可交互（IDLE） | (255,160,48) 琥珀 | **(255,160,48)** 保留 | 与 OI orange #E69F00 同相，L=0.466，环境里已建立"暖橙=可用" |
| 激活 / 守点中（ACTIVE/HOLD） | metro/cruise (255,72,48) 红；sky 守点 (255,210,64) 黄 | **统一为 (86,180,233) OI sky blue**（L=0.405）；若需与"当前目标"区分，守点中可用 (240,228,66) OI yellow（L=0.744） | 蓝/橙在 deutan/protan 下仍可按色相区分（OI 设计目标）；skyisle 现"当前目标=蓝 64,196,255"已符合，三图统一为"蓝=进行/目标"最省心 |
| 完成（DONE） | (96,255,120) 亮绿 | 保留亮绿 (96,255,120) 或换 OI bluish-green (0,158,115)；**必须**配合 say 文本 + bell（已有） | 若改 (0,158,115) 偏暗（L=0.257），远看不如现亮绿；两案都可行——关键是不靠"红→绿"这一对单独表达 |
| 未激活 / 次要（sky 北西印） | (255,160,48) 琥珀 | 可降为"暗琥珀"：A=160（effA≈100）或相同色相缩小 scale 至 1.0–1.1 | 用**亮度/大小层级**而非再多加一种色相表达"次要" |
| 航空障碍灯（city_tower）等纯装饰 | — | 不在本规范范围 | — |

补充原则（Okabe–Ito 只保证"色觉缺陷下色相可区分"，不保证亮度）：`OI orange ↔ OI sky blue` 对比仅 1.02:1（`calc_luminance_probe.mjs`），故**状态切换始终同时走文本/音效**，并在实机截图里做 CVD 模拟验收（§4 V4）。

### 3.4 不破坏场景曝光的量化预算（Additive 算账）

- 单像素叠加 = `Tex.rgb × Tex.a × (R,G,B)/255 × effA/255`。若通道 `(背景 + 增量) > 1` 就截白 → 色相丢失，变成"白色光斑"，此时再堆亮度只会丢语义。
- 例：L3 导视柱琥珀 (255,176,64) 满系数中心 ≈ `(1.0, 0.69, 0.25)`。effA=255 时在任何 `背景R > 0` 的区域 R 通道立刻截白、G 通道在背景 G>0.31 时也截白 → 只剩惨白偏黄；effA=142（A=190→142）时为 `(0.56, 0.38, 0.14)`，中灰背景（~0.3–0.5）仍能保留琥珀色形与渐变。**因此大光晕的 effA 上限建议 190，常规取 142–190；L3 不做 255。**
- 计数预算：同屏满值大光晕（面积 >300u 面片）≤1；2048 像素内出现 ≥2 个大光晕时，至少一个 effA ≤142。
- 真正的"照亮环境"交给 `light` 实体（导视柱已有 `_light 255 176 72 70 / _distance 340`，`coord2map.mjs:8831-8835`），sprite 只负责"看得见光晕"；不要在 sprite 上把 alpha 拉满代替灯光。
- 背景配对：sprite 放在深色/中灰背景前（暗墙、暗夜、阴影）比放在亮招牌/亮天空前更省强度——`light_glow03` 是加法混合，背景越亮越容易被吃掉。
- HDR：`HDRColorScale` 缺省 1.0（`sprite.cpp:182`）；HDR 玩家下 PS 会再乘该值（`sprite_ps2x.fxc:43-45`）。**不要用 >1 的 HDRColorScale 当"更亮"手段**；大光晕如觉 HDR 过曝，可设 0.5–0.7（FGD 默认 0.7 是 Hammer 侧建议值，`base.fgd:2378`）。

### 3.5 对三处的落地建议（数值可直接抄）

| 实体 | 现有 | 建议（若主代理同意 §3.3/3.4） |
|---|---|---|
| `metro_keyglow_*` | (255,190,86,255)/(110,220,255,255)，A=255，scale1.5 | 保持不变（L2 小面积满值 OK）；色相已与卡片霓虹管一致，色盲安全 |
| `metro_mech_beacon` / `cruise_mech_beacon` | 琥珀(255,160,48) → 红(255,72,48) → 绿(96,255,120) | 激活态改 `(86,180,233)` 蓝（或加尺寸/脉冲冗余前先只换色）；完成态保持绿；同步改脚本三处字面量（`metro_gameplay.nut:200`、`mechanisms.mjs:220`） |
| `sky_mech_seal_*` | 东蓝(64,196,255)→北蓝→西黄守点(255,210,64)→全绿 | 保持；把"守点黄"视作 ACTIVE-HOLD 特例即可，三图语义表统一 |
| `metro_finale_guide_glow_w/e` | `rc "255 176 64 255"` + `renderamt 190`（实际 effA=255） | `rc "255 176 64 190"` + `renderamt "190"`（effA≈142）；如实拍偏暗再升到 220/220（effA≈190）；scale 3.0 与 light 保持；GlowProxySize 10 留作切回 9 的防御 |

---

## 4. 可执行的验证方案（供主代理选择，学习线未执行）

### V1 静态闸门（只读，最优先，成本最低）

- 方法：在 R692 现有审计脚本（`_r692_work\audit_env_sprite_vpk_r692.mjs`）基础上做"解析语义版"审计，直接按 BSP 原始行序模拟引擎解析：
  - 逐行读实体：先取默认 `A=255`（`baseentity.cpp:619-620` 构造设 255）；遇 `renderamt` → `A=atoi`；遇 `rendercolor`（按 `V_StringToColor32` 规则取 4 项，缺项 0）→ `A=tmp[3]`；记录 `A_final` 与 `brightness=A_final`、`effA=round(A_final*A_final/255)`。
  - 断言：`rendercolor` 分量数 == 4；`rendermode=="5"`；命名实体 `spawnflags & 1`；`scale ∈ [0.5, 8.5]` 合理范围；`A_final > 0`（可见）；对 L3 等有意图档位者校验 `effA ∈ [140,195]`；`renderamt == 第4分量`（否则报 WARN「顺序依赖」）；`model` 存在于目标 addon/官方 VPK 材质表；`origin` 非 NaN。
  - 输出：JSON 报告 + 非零退出码；在 R692 重打包后、以及每次正式打包前后各跑一次；对最终 VPK 而不是 VMF 判定（VMF 键序 ≠ BSP 键序）。
- 验收：`metro` 3 图 11 个、`cruise` 3 个、`skyisle` 9 个全部 PASS；guide glow 按主代理选定档位 PASS；总 69 个 sprite 0 个 `A_final==0`。

### V2 打包/公式静态单测（无游戏，node 即可）

- 复用 `_r692_study\verify_pack_probe.mjs`：穷举 0..255 边界表 + 随机 20 万 → 0 mismatch；把 `mechanisms.mjs` 的打包表达式与 `expected = (255<<24)|(b<<16)|(g<<8)|r` 的 int32 等价断言写成测试；把越界样例（256,255,255→0）列为「需 clamp」用例，修复后应输出被 clamp 的正确值。另把 §1.5 的 `effA=A²/255` 小表（128→64、160→100、190→142、220→190、255→255）写进断言，防止以后有人填错档位。

### V3 实机 A/B 矩阵（需主代理或实机窗口；每项 1 次 NetProps 探针读回 + 1 张截图）

在一张探针图放 5 个 `env_sprite`（或复用 metro_c3 现有 5 个 + 探针改字段），用 VScript `printl`/控制台读回：

| 编号 | VMF 配置 | 期望读回（服务器） | 期望画面 | 证实/证伪 |
|---|---|---|---|---|
| A | rc `"255 176 64 255"`, renderamt `"190"`（=当前 R692 guide） | `m_clrRender.a=255`，`brightness=255` → effA 255 | 偏白/最亮 | 证实"rendercolor 后解析覆盖 renderamt"（即 P1） |
| B | rc `"255 176 64 190"`, renderamt `"190"` | `a=190`，`brightness=190` → effA≈142 | 明显柔和、保留琥珀色 | 证实第 4 分量=目标 A 可锁档 |
| C | rc `"255 176 64"`（3 分量）, renderamt `"255"` | `a=0`，`brightness=0` | 不可见 | 复现旧 bug（对照） |
| D | 在 A/B 任一合法 4 分量精灵上 `EntFire <tn>, "ColorRedValue", "128"` | 读回 `m_clrRender`：r=128，**a 应保持原值**（源码口径） | 仍可见、色变偏红 | 裁决 §1.3 的源码 vs R656 注释分歧：若 a 变 0 则说明实机二进制与泄漏源码不同，Color*Value 兜底也应删除并改注释 |
| E | 在 metro_c3 调用 `R661_SetSpriteRGBA("metro_mech_beacon",255,160,48)` | `m_clrRender == -13590273 (0xFF30A0FF)`，`m_nBrightness=255` | 琥珀可见 | 复核打包公式实机正确（R656 已有类似，但补一次读回精确 int） |

- 注意：实机须先读 `console.log` 无报错再键控（用户偏好）；测试走既有瞬移/加速通道，不要 setpos 取景。A/B/D 可用同一张图一次启动完成，脚本只读。

### V4 截图可读性/曝光回归（实机 + 离线图像分析）

- 固定机位拍摄 3 类光晕各 1 张（暗场、正常距离）；离线脚本（PIL/numpy，放后续工作目录）统计：
  1. **截白率**：光晕包围盒内 `max(R,G,B)==255` 的像素占比；大光晕建议 < 5% 框面积、且饱和像素的 G/B 不得同时=255（否则丢色相）。
  2. **色相保持**：光晕中心 r-g、g-b 通道差符号与配置色一致（如琥珀 R>G>B）。
  3. **CVD 模拟**：对截图施加 deutan/protan 模拟矩阵（Viénot 1999 或 Brettel 1997；可引用 `https://lucaskarthauser.github.io/cvd-optics/` 类公开实现或自写 3×3 矩阵），检查"待机橙 vs 激活蓝 vs 完成绿"两两在模拟后仍可区分（ΔE2000 或至少主通道差 > 阈值）；红/绿方案预计失败，作为改色板的证据。
  4. **灰度层次**：转灰度后 L1 > L2 ≥ L3 的层级顺序是否成立（验证"主次分明"）。

---

## 5. 边界与信心指数

- **边界 1**：全部"源码口径"来自 L4D2 泄漏源码树 `l4d2_src-main`；实机二进制与源码可能存在差异（尤其 `Init` 是否清 alpha、`NetProps.SetPropInt` 的同步行为）。凡涉及二进制行为的结论均已给出 V3-D 等实机复核方案。
- **边界 2**：`NetProps` 绑定实现不在源码树内；"SetPropInt 立即生效"依赖 R656 实机证据（`r656_gameplay_mechanisms.md:18,55,124`：`br=0→255`、8 张截图可见），本轮未重跑。
- **边界 3**：luminance/对比度数字是按 WCAG 公式对配置 sRGB 值离线计算（`calc_luminance_probe.mjs`），并非屏幕实测亮度；加法混合下的实际观感受饱和度/HDR/背景影响，需 V4 实测。
- **边界 4**：BSP 键序结论基于 final_packages 当前 69 个精灵 + R692 最新 VMF 对照（逆序 100% 吻合），并非 VBSP 源码级证明；规范通过"第4分量 == renderamt"消除对顺序的依赖，故即使顺序规则将来变化也不受影响。
- **信心指数**：
  - 运行时链路公式与源码证据（§1.1-1.3）：**8.5/10**
  - 打包公式边界结论（§1.4）：**9/10**（已离线穷举抽样 + 字节序源码）
  - Init/Color*Value 不清 alpha 的纠偏（§1.3/1.6）：**7.5/10**（源码明确，但待实机 V3-D 裁决）
  - BSP 逆序导致 guide glow 实际 effA=255 的 P1 发现（§0-2）：**8/10**（69/69 实测 + 源码解析顺序，未实机读回）
  - 指引设计规范（§3）：**7/10**（原则/公式可证，观感阈值（截白率、档位）待 V4 实拍校准）
  - 综合：**8/10**

---

## 6. 来源清单（与 `R692_来源清单.json` 对应）

- 本地源码（`SRC` 下相对路径，行号见各节）：`game\shared\sprite.cpp`、`game\shared\sprite.h`、`game\shared\baseentity_shared.cpp`、`game\server\baseentity.h`、`game\server\baseentity.cpp`、`game\server\util.cpp`、`game\server\vscript_server.cpp`、`game\client\c_baseentity.cpp`、`game\client\c_baseentity.h`、`game\client\c_sprite.cpp`、`game\client\clientalphaproperty.cpp`、`game\client\clientalphaproperty.h`、`game\client\clientleafsystem.cpp`、`public\networkvar.h`、`public\tier0\basetypes.h`、`public\dt_send.cpp`、`tier1\strtools.cpp`、`materialsystem\stdshaders\sprite_dx9.cpp`、`materialsystem\stdshaders\sprite_vs20.fxc`、`materialsystem\stdshaders\sprite_ps2x.fxc`
- 仓库代码（`REPO` 下相对路径）：`tool\lib\metro.mjs`、`tool\coord2map.mjs`、`tool\gen_cruise.mjs`、`tool\gen_skyisle.mjs`、`tool\lib\mechanisms.mjs`、`tool\vscripts\metro_gameplay.nut`、`tool\lib\city_center.mjs`、`tool\lib\city_tower.mjs`、`reports\r656_gameplay_mechanisms.md`
- 产物与探针：`D:\L4D2_Work\_r692_work\out_r692\metro\metro_c3.vmf`、`D:\L4D2_Work\final_packages\*_campaign.vpk`、`D:\L4D2_Work\_r692_work\logs\all_env_sprites_audit_r692.json`、`D:\L4D2_Work\_r692_study\*.mjs`
- 官方数据：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\base.fgd:211-226, 2364-2388`；`pak01_dir.vpk` 内 `materials/sprites/light_glow03.vmt/.vtf`（只读探针读取）
- 网络文档：`https://developer.valvesoftware.com/wiki/Render_Modes`（2025-03-13 修订）；`https://developer.valvesoftware.com/wiki/Env_sprite`（2025-11-02）；`https://w3c.github.io/wcag/understanding/contrast-minimum`（相对亮度公式）；`https://clauswilke.com/dataviz/color-pitfalls.html`（Okabe–Ito 表 19.1）；`https://accessibility.build/guides/color-blind-friendly-design`（CVD 1/12 引用）