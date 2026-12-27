# R656 机关与可玩性升级报告（cruise / skyisle 两套 VScript 机关链）

> 状态：**最终版（2026-12-27 23:05 收口）**——源码、隔离重建、VPK 终检、6 场景实机、8 张截图目检均已完成；本报告为成稿，无占位符。
> 口径：**「既成事实」**= 有构建日志 / JSON / VPK / 截图证据；文中数字均有来源文件，汇总快照见 `reports/r656_gameplay_mechanisms_stats.json`（45,423 B，由 `D:\L4D2_Work\_r656_work\summarize_r656.py` 从产物自动生成）。
> 复跑统计：`%LOCALAPPDATA%\Programs\Python\Python312\python.exe D:\L4D2_Work\_r656_work\summarize_r656.py`。
> 实机测试入口：`python D:\L4D2_Work\_r656_work\run_r656_mech_tests.py`（最终 6 场景日志 `D:\L4D2_Work\_r656_work\logs\test_final_suite_r14.log`）。
> 本轮没有子代理参与；所有技术分歧由主代理按“质量优先”直接裁定。

---

## 0. 一页结论

**既成事实**

1. **两套可重试、无软锁的 VScript 机关落地并实机通过**：邮轮三关「中央走廊应急信标守点」与天空岛三关「顶层神殿三印朝圣」均由 `tool/lib/mechanisms.mjs` 生成同一份 `gameplay_mech.nut`，三关脚本逐字节一致；强化构建为 `out_cruise_build_r656`（r656f）与 `out_skyisle_build_r656`（r656h），均为三关 OK。
2. **实机最终套件 6/6 场景 PASS、67/67 检查通过、总耗时 403.1 s**（`mech_tests_latest.json` timestamp `20261227_224947`，对应 `logs\test_final_suite_r14.log`）：`cruise_success 14/14`（80.4 s）、`cruise_reset 11/11`（75.4 s）、`cruise_ch3 10/10`（60.8 s）、`sky_success 11/11`（64.6 s）、`sky_timeout 11/11`（75.5 s）、`sky_holdreset 10/10`（46.4 s）；`residual_process=[]`，13 个原 addons 全部恢复。
3. **奖励与波次有实机数字**：邮轮三关 `reward_entities_log=[4]`，`cruise_success` 两波感染计数 `[[40],[42]]`、`cruise_ch3` `[[40],[40]]`，`cruise_success` 完成后 18 秒再查仍为 `[4]`（不重复发奖），`cruise_reset` 复位后奖励 `[0]`、重试成功后 `[4]`；天空岛 `sky_success` 两波 `[[38],[30]]`、奖励 `[4]`，`sky_timeout` 超时复位后 `s1_twice=1` 且重开完成，`sky_holdreset` 离开西印守点清零后重守完成（各项见 §6.2）。
4. **信标不可见根因彻底闭环**：源码 `CBaseEntity::SetRenderColor` 用 `m_clrRender.Init(r,g,b)` 清零 alpha（`baseentity.h:2618-2621`），且实测 `m_nBrightness=0`（`sprite.cpp:257` 以 `GetRenderAlpha()` 初始化亮度，客户端再乘 `m_nAlpha`）。最终 helper `R656_SetSpriteRGBA` 在两套模板中各定义一份，用 `NetProps.SetPropInt` 直写 `m_clrRender`（RGBA 小端打包，alpha=255）与 `m_nBrightness=255`；实机探针显示 `br=255`，`01_sky_success_east.png` 等 8 张 1280×720 截图可见明显状态色光晕（§4、§6.3）。
5. **最终产物与终检**：`cruise_campaign.vpk` 41,849,895 B / SHA256 `BDE6FE7D…586C4F` / 38 条，`skyisle_campaign.vpk` 22,237,814 B / SHA256 `9A877354…F1EEA1` / 28 条；两包 **66/66 条目 CRC32 全部通过**，BSP 魔数 `VBSP` 全对，各 7 条关键条目（3 BSP + 3 NAV + `gameplay_mech.nut`）与构建目录逐字节一致、失配 0；脚本内含 `R656_SetSpriteRGBA`、`m_clrRender`、`m_nBrightness=255`（§5）。
6. **截图主代理已逐张 Read 目检**：8 张最终图全部 1280×720 全幅，无裁切/黑屏/占位，邮轮可见红/绿状态光与 4 件奖励、天空岛可见绿/黄信标光与奖励区（§6.3）；`tool/capture-game.ps1` 的 DPI 感知修复使 150% 缩放下不再退化为 853×480 裁切图。

**主代理裁定（不逐项请示）**

- 本轮先在 **cruise / skyisle** 两型六图补齐机关与可玩性，不铺开重做全部 18 图；其余图类按队列 R657/R658 继续。
- 波次用官方 `info_director` 的 `ForcePanicEvent` 输入，不用无效的 `director_force_panic` console 命令（源码 `director.cpp:8220-8223` 明确调 `PANIC_EVENT_GENERIC_ALWAYS_ALLOW`）。
- 奖励只发一次（`DONE` 后状态机不再发射），地图不新增任何阻挡几何、不改 NAV 区域；允许在几何零变动前提下沿用 R655 NAV（见 §7 风险披露）。
- 测试探针里的“守点锚定”只加在 `_r656_work\r656_mech_probe_template.nut`，不改地图内 VScript 的机关判定；用于消除单人站桩被尸潮撞出机关的假失败（§4.4）。

**已知遗留（不阻塞本轮收口，均已披露）**

- 6 张图构建日志提示“NAV 与 BSP 不同源”：NAV 头记录的 BSP 字节数比新 BSP 小 232–280 B（点实体/VScript 使 BSP 变大，NAV 沿用 R655）；6 场景实机与 VPK 加载均正常（§7）。
- `maze`/`bridge` 投掷物 `weapon_*_spawn` 仍缺 `count="1"`；`city_tower.mjs`/`metro.mjs` 的 `env_sprite` 仍是 `rendermode 9` 无 `renderamt`；公共库 `tool/lib/vpk.mjs` 的 `readEntry` 不传 `onChunk` 时复用 4 MB 缓冲（>4 MB 条目返回内容会被最后一块覆盖）——本轮均未越界修改（§7）。
- 实机为单人主机探针，不是 4 人联机压力测试；`sky_timeout`/`sky_holdreset` 只验证复位重开与不重复发奖，不用于证明尸潮数量（§6.4）。

---

## 1. 需求边界与分工

- **用户要求**：2026-12-27 用户批评地图“机关太少、可玩性低、平衡没搞好；maze 武器仍只是摆地；其他图武器/物资分布也没到位；现代建筑结构学习还不够”，要求后续优先补玩法机关与平衡、科学布置物资、补建筑结构学习并落到地图。
- **本轮承接**：R656 队列项「机关与可玩性升级（多图）」；R655 已先完成全图物资/平衡收口（commit `550307d`），R657 现代建筑结构学习仍 READY，R658 修 NAV 裁剪 Missing Hiding Spot 仍 READY。
- **主代理裁定**：见 §0；技术争议无子代理建议（本轮未派子代理）。

---

## 2. 官方机关学习清单（源码级依据）

| # | 官方事实（源码/实体） | 学到什么 | 本轮落地 |
|---|---|---|---|
| 1 | `CInfoDirector::InputForcePanicEvent` 调 `OnMapInvokedPanicEvent(..., PANIC_EVENT_GENERIC_ALWAYS_ALLOW)`（`game\server\terror\director.cpp:8220-8223`，注册行 `8362`） | 想让导演必定放行一波尸潮，应发 `ForcePanicEvent` 输入而不是已废弃/无效命令 | cruise 第 1/8 秒、sky 第 2/3 印各 `EntFire("director","ForcePanicEvent")` 一次 |
| 2 | `SpawnMegaMob` 的 `m_megaMobDelayTimer.Start(RandomFloat(2.0f,4.0f))`（`game\server\terror\zombiemanager.cpp:1451`） | 波次后尸潮不是瞬间刷出，应在延迟之后才统计感染数 | 机关脚本统一在发波后 6.0 s 记 `wave=N infected=...` 实证日志 |
| 3 | 救援关常用“阶段推进 + 明确提示 + 有限波次 + 事件后奖励”节奏（前序官方图学习结论） | 小机关也要有清晰目标、阶段反馈与奖励闭环，不能只放触发点 | 两套机关都有 `say` 提示、警报/震屏、分阶段波次与一次性奖励箱 |
| 4 | `point_template` + `env_entity_maker.ForceSpawn` 是 R655 已验证的强制生成链 | 奖励应开图不出现、完成后一次性实例化，避免随机池过滤 | 两型各 1 个 `point_template` + 1 个 `env_entity_maker`，奖励模板 4 件 |
| 5 | `CWeaponSpawn::Spawn` 对 `m_itemCount<=0` 的 PRIMARY/GRENADES 槽加 `EF_NODRAW`（`game\server\terror\itemweaponspawn.cpp:145-151`） | 管雷/燃烧瓶等投掷物若不在 VMF 写 `count=1`，实体存在但模型隐身 | 齿轮补给与本轮奖励模板统一 `spawnflags="2"`、`count="1"`；实拍可见管雷 |
| 6 | `CBaseEntity::SetRenderColor` = `m_clrRender.Init(r,g,b)`（`baseentity.h:2618-2621`）；`SetRenderAlpha` 才写 alpha（`2608-2611`） | 走 `Color*Value` 输入会把 alpha 清零导致 `env_sprite` 全透明 | 新 helper `R656_SetSpriteRGBA` 用 `NetProps` 直写 RGBA 打包整型（alpha=255） |
| 7 | `CSprite::Spawn` 末尾 `SetBrightness(GetRenderAlpha())`（`sprite.cpp:257`），客户端 `DrawModel` 用 `GetRenderBrightness()*instance.m_nAlpha`（`sprite.cpp:778-843`） | 即使 clr 的 alpha 修好，`m_nBrightness` 仍为 0 时精灵同样不可见 | helper 同时写 `m_nBrightness=255`；探针由 `br=0` 变 `br=255` 证实 |
| 8 | `RenderMode_t`：`kRenderTransAdd=5`、`kRenderWorldGlow=9`（`public\const.h:304-318`）；命名实体无 `SF_SPRITE_STARTON(0x1)` 会 `TurnOff`（`sprite.cpp:222-230`） | 开阔天空/走廊里 WorldGlow 路径不出图；改用 Additive + `renderamt 255` + `spawnflags 1` | 两型信标统一 `rendermode="5"`、`renderamt="255"`、`spawnflags="1"`、`sprites/light_glow03.vmt` |

---

## 3. 实现改动与机关设计

### 3.1 改动文件（来源：`r656_gameplay_mechanisms_stats.json.code_changes`）

| 文件 | 状态 | 字节 / 行数 | SHA256（前 16） | 改动摘要 |
|---|---|---:|---|---|
| `tool/lib/mechanisms.mjs` | 新增 | 21,165 B / 606 行 | `94ECB16D82026503` | cruise/skyisle 两套 VScript 模板；各含 `R656_SetSpriteRGBA`、状态机、波次与奖励逻辑；中文注释 |
| `tool/gen_cruise.mjs` | 修改 | 89,512 B / 1,385 行 | `950D3BF787D0F60F` | 加机关实体/奖励模板、管雷等 `count="1"`、`env_sprite` `rendermode 5`+`renderamt 255`、写 `gameplay_mech.nut` |
| `tool/gen_skyisle.mjs` | 修改 | 43,210 B / 755 行 | `3A0452E3E63DBC0C` | 三印机关实体、奖励模板、补给 `count="1"`、`env_sprite` 修正、写 `gameplay_mech.nut` |
| `tool/capture-game.ps1` | 修改 | 12,129 B / 286 行 | `3333D08E053B2519` | 抓图前 `SetThreadDpiAwarenessContext(-4)`，修 150% DPI 下 1280×720 被裁成 853×480；中文注释 |

> 注：以上字节数/行数/SHA256 由 `reports/r656_gameplay_mechanisms_stats.json.code_changes` 在最终编辑后重算；本轮只更新了注释里对旧 `Color*Value` 的过时描述，不改变生成输出字节。

### 3.2 邮轮 cruise「中央走廊应急信标守点」

- **位置**：三关共用的二层中央走廊，中心 `(0,0,208)`，判定盒半宽 `X=120 / Y=72 / Z=60`（玩家原点参考 z=244，含上下楼层隔离）。信标实体 `cruise_mech_beacon` 在 VMF 中 `origin "0 0 304"`，`sprites/light_glow03.vmt`、`rendermode 5`、`renderamt 255`、`scale 1.4`、`spawnflags 1`（来源：`out_cruise_build_r656\cruise_c1.vmf` 实查、`mechanisms.mjs:32-42`）。
- **状态机**：`IDLE → ACTIVE → DONE`，中途离开 `ACTIVE → RESET → IDLE`：
  - `IDLE`：等待玩家进入判定盒；重置冷却 8 s。
  - `ACTIVE`：每帧累计 `R656_HOLD`；有人在盒内才累计，所有人连续离开 6 s 触发 `state=RESET reason=left_zone`，守点清零、冷却 8 s 后可无限重试；不生成阻挡几何。
  - 波次：`R656_HOLD>=1.0` 发第 1 次 `ForcePanicEvent` 并 6 s 后记感染数；`>=8.0` 发第 2 次并 6 s 后记感染数；提示 `[CRUISE] Wave incoming! Stay on station.`。
  - `DONE`：`R656_HOLD>=16.0` 发一次 `cruise_mech_maker.ForceSpawn` 实例化奖励箱、播铃、提示 `[CRUISE] Airdrop secured! Supply cache deployed.`；状态置 `DONE` 后永久不再发波次/奖励；0.8 s 后写 `reward_entities=N result=PASS/FAIL`。
- **奖励箱**：4 件模板（`cruise_mech_reward_1..4`，落点沿 x 偏移 `-72/-24/24/72`，高度 `floor+8=216`）：真实武器 `weapon_rifle` + `weapon_ammo_spawn` + `weapon_first_aid_kit_spawn` + `weapon_pipe_bomb_spawn`（后三者 `spawnflags=2`、`count=1`）；`point_template` 名 `cruise_mech_tpl`，`env_entity_maker` 名 `cruise_mech_maker`。VMF 实查 `cruise_c1` 的 `cruise_mech_reward_4` 带 `"count" "1"`。
- **信标配色**：待机琥珀 `(255,160,48)` → 激活红 `(255,72,48)` → 完成绿 `(96,255,120)`；对应探针 `clr=-13590273`（启动）、`-13612801`（激活）、`-8847520`（完成，均 `br=255`、`rm=5`、`sc=1.4`、`mdl=sprites/light_glow03.vmt`）。
- **辅助实体**：`cruise_mech_alarm`/`cruise_mech_bell`（`ambient_generic` 播警报/铃声）、`cruise_mech_shake`（`env_shake`）、`cruise_mech_cmd`（`point_servercommand` 发 `say`）、`cruise_mech_script`（`logic_script` 挂 `gameplay_mech`）。

### 3.3 天空岛 skyisle「顶层神殿三印朝圣」

- **位置**：第三层台地顶面 z=288，三印逻辑坐标东 `(420,0,288)` → 北 `(0,420,288)` → 西 `(-420,0,288)`，单印触发半径 130 u、z 容差 ±60；VMF 实体经 16 u 网格吸附为 `sky_mech_seal_0@416 0 400` 等（`out_skyisle_build_r656\skyisle_c1.vmf` 实查），脚本仍按逻辑中心判定，探针日志 `sky_mech_seal_0@416,0,400 ... sc=1.2, br=255, rm=5`。
- **状态机**：`IDLE → S1 → S2 → S3 → DONE`，超时 `RESET`：
  - `IDLE`：初始配色东印蓝 `(64,196,255)`、北/西琥珀 `(255,160,48)`；玩家进东印 → `S1`，设 `deadline=now+30.0`，东印转绿、北印转蓝，提示 `Seal 1/3 awakened! Reach the north seal within 30s.`。
  - `S1 → S2`：进北印 → 北印转绿、西印转蓝、震屏、发第 1 次 `ForcePanicEvent`、6 s 后计感染；提示 `Seal 2/3 awakened! Horde inbound - reach the west seal!`。
  - `S2 → S3`：进西印 → 西印转黄 `(255,210,64)` 进入守点、发第 2 次 `ForcePanicEvent`；**离开西印清空守点进度**（日志 `hold=reset reason=left_west_seal`，可立刻回来重守，总时限继续走）。
  - `DONE`：西印连续守满 5 s → 西印转绿 `(96,255,120)`、一次 `sky_mech_maker.ForceSpawn`、提示 `Trial complete! Supply cache manifested on the temple path.`；0.8 s 后验证 `reward_entities=N`。
  - 时限：`R656_STATE != "IDLE"` 且 `now > R656_DEADLINE` → `RESET reason=timeout`，`R656_SkyReset` 把配色恢复初始并把状态清回 `IDLE`，可无限重开（`state=RESET reason=timeout resets=1` 实机日志）。
- **奖励箱**：4 件模板（`sky_mech_reward_1..4`，落点 `(dx,-300,296)`，`dx=-72/-24/24/72`）：真实 `weapon_rifle_ak47` + `weapon_ammo_spawn` + `weapon_first_aid_kit_spawn` + `weapon_pipe_bomb_spawn`（后三者 `spawnflags=2`、`count=1`）；`point_template` 名 `sky_mech_tpl`、`env_entity_maker` 名 `sky_mech_maker`，奖励落点在神殿南侧石板步道、三关均无阻挡。
- **辅助实体**：`sky_mech_alarm`/`sky_mech_bell`、`sky_mech_shake`、`sky_mech_cmd`、`sky_mech_script`，配置与 cruise 同构、半径/幅度按顶层神殿放大。

### 3.4 为什么不会软锁 / 不会破坏既有玩法

- 两套机关全部是**点实体 + VScript**，不新增任何 `func_brush`/刷体/阻挡几何，不修改原有 VMF 几何与 NAV 区域；主路径不被阻断。
- 未完成时：cruise 离开 6 s 复位、8 s 后可重试；sky 超时 30 s 复位或离开西印即时清守点；两种都可无限重开，不惩罚/不封路。
- 完成后：状态机停在 `DONE`，不再触发 `ForcePanicEvent` 或 `ForceSpawn`，奖励不会重复刷；`cruise_success` 完成后 18 s `post_done_reward=[4]` 实测不重复。
- 三关共用同一份逐字节一致脚本，不依赖关卡名/随机数；奖励坐标三关实机可站立、可拾取。

---

## 4. 信标不可见根因与排查过程（关键突破）

### 4.1 源码链路

1. `game\shared\sprite.h:157-165`：`CSprite::SetColor` 调 `SetRenderColor(r,g,b)`，不设 alpha。
2. `game\server\baseentity.h:2608-2621`：`SetRenderAlpha(a)` 是 `m_clrRender.SetA(a)`；`SetRenderColor(r,g,b)` 是 `m_clrRender.Init(r,g,b)`（**alpha 被清零**）。
3. `game\shared\sprite.cpp:40-86`：`env_sprite` datadesc 只注册 `ColorRedValue/ColorGreenValue/ColorBlueValue` 输入，没有 alpha 输入；每次通过输入改色都会走第 2 步把 alpha 清 0。
4. `game\shared\sprite.cpp:257`：`Spawn` 末尾 `SetBrightness(GetRenderAlpha())`，读到 alpha=0 → `m_nBrightness=0`。
5. `game\shared\sprite.cpp:778-843`：客户端 `DrawModel` 传 `GetRenderBrightness()*instance.m_nAlpha` 作为最终顶点 alpha；`c_sprite.cpp:45-137` 将 `color[3]=a`。结论：**alpha=0 和/或 brightness=0 任一项都会让精灵完全不可见**。
6. `game\shared\sprite.cpp:222-230`：命名实体未带 `SF_SPRITE_STARTON(0x1)` 会被 `TurnOff`（加 `EF_NODRAW`）；本轮 VMF 已统一 `spawnflags="1"`。

### 4.2 实机排查时间线（文件均在 `D:\L4D2_Work\_r656_work\logs\`）

| 阶段 | 结果 | 证据 |
|---|---|---|
| `build_*_r656d/e` 前 | rm=9(WorldGlow) 时探针实体 `fx=80`、无 `EF_NODRAW`、model 正常，但实拍天空基线下无光晕 | 早期截图与日志 |
| r656d（首次改 rendermode 5 + renderamt 255） | sky 模板只改了实体，但 VScript 仍调用未定义的 `R656_SetSpriteRGBA` → `AN ERROR HAS OCCURED [the index 'R656_SetSpriteRGBA' does not exist]`、`script_ready=0` | `test_sky_success_r6.log` |
| r656e/f/g | sky 模板补同款 helper 后 `script_ready=1`、11/11 PASS，但实拍信标仍无光；增强探针发现 `br=0`（`m_nBrightness=0`） | `test_sky_success_r7.log`、`test_sky_success_r8.log` |
| r656h（最终 sky） | helper 同时写 `m_clrRender`（alpha=255）与 `m_nBrightness=255`；`test_sky_success_r9.log` 11/11 PASS，探针 `br=255`，`01_sky_success_east.png` 见明显绿色光晕 | `test_sky_success_r9.log`、`mech_tests_20261227_223816.json` |
| r656f（最终 cruise） | 同款修复后 6 场景最终套件全部 PASS；探针三色 `clr` 均为负值（RGBA 高字节 0xFF）、`br=255`；截图见红/绿状态光 | `test_final_suite_r14.log`、`mech_tests_latest.json` |

### 4.3 最终修复写法（两套模板各一份，中文注释）

```squirrel
// 源码依据：Color*Value -> SetColor -> SetRenderColor 会清零 alpha；Spawn 亮度也读 alpha。
// 这里用 NetProps 直接写 m_clrRender（RGBA 小端打包，alpha 固定 255）并写回 m_nBrightness=255。
function R656_SetSpriteRGBA(entName, r, g, b)
{
    local packed = r + g * 256 + b * 65536 - 16777216; // 0xFF000000 的有符号 int32 等价写法
    local e = Entities.FindByName(null, entName);
    if (e != null)
    {
        NetProps.SetPropInt(e, "m_clrRender", packed);
        NetProps.SetPropInt(e, "m_nBrightness", 255);
    }
    else
    {
        // 兜底：实体未找到时仍走旧输入路径，不中断机关状态机
        EntFire(entName, "ColorRedValue", r.tostring(), 0, null);
        EntFire(entName, "ColorGreenValue", g.tostring(), 0, null);
        EntFire(entName, "ColorBlueValue", b.tostring(), 0, null);
    }
}
```

- `cruise` 与 `skyisle` 模板各自定义同名 helper（不跨脚本依赖）；`R656_CruiseBeacon` / `R656_SkySealColor` 统一调它。
- **踩坑记录**：只在一个模板加 helper 会导致另一型 `script_ready=0`；最终构建前已确认两型 `.assets` 中脚本均含 `function R656_SetSpriteRGBA`（VPK 终检 `hasSetSpriteRGBA=true`、`hasBrightness255=true`、`hasClrRender=true`）。

### 4.4 测试探针守点锚定（只属测试夹具，不改机关判定）

- 现象：`cruise_reset` r10 第二轮守点被尸潮撞出机关区，触发 `RESET reason=left_zone`，导致 `final_reward_ge4=0`（9/11 假失败）。
- 修复：`_r656_work\r656_mech_probe_template.nut` 的 `R656P_Think` 末尾按场景/阶段每 tick 把主机拉回守点中心、清零速度并补满 100 血（如 cruise PHASE3–5 锚定 `(-100,0,244)`；sky 各阶段锚定 420,0,324 / 0,420,324 / -300,0,324 等）。不改地图脚本；r11 后 `cruise_reset` 11/11 PASS。
- 该夹具不打包进成品，不提交进仓库；VPK 内 `gameplay_mech.nut` 无任何探针逻辑。

---

## 5. 构建、打包与 VPK 终检

### 5.1 最终构建产物（来源：`reports\r656_gameplay_mechanisms_stats.json.builds`、`logs\build_cruise_r656f.log`、`logs\build_skyisle_r656h.log`）

隔离构建命令：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type cruise -Name cruise -OutDir D:\L4D2_Work\_r656_work\out_cruise_build_r656 -GameDir D:\L4D2_Work\_r653_work\iso_game_clean -Compile -Package -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type skyisle -Name skyisle -OutDir D:\L4D2_Work\_r656_work\out_skyisle_build_r656 -GameDir D:\L4D2_Work\_r653_work\iso_game_clean -Compile -Package -Force
```

两份日志均含 `##PROG|100|三关战役完成（3/3）`、三关 `编译完成`，打包 staging 资产校验缺失 0（cruise 每关计划 29/25/27 验证通过，skyisle 每关计划 19/19/19 验证通过）。

| 类型 | 图 | VMF (B) | BSP (B) | NAV (B) |
|---|---|---:|---:|---:|
| cruise | cruise_c1 | 747,006 | 10,512,472 | 918,374 |
| cruise | cruise_c2 | 679,243 | 10,333,716 | 838,525 |
| cruise | cruise_c3 | 630,892 | 10,209,312 | 624,755 |
| skyisle | skyisle_c1 | 360,915 | 3,740,984 | 2,078,067 |
| skyisle | skyisle_c2 | 361,252 | 3,932,592 | 3,244,088 |
| skyisle | skyisle_c3 | 360,675 | 3,611,756 | 2,113,977 |

VScript 一致性（三关逐字节一致，来源 `builds.*.vscript`）：

| 类型 | 脚本大小 | SHA256 | 三关相同 | 关键片段 |
|---|---:|---|---|---|
| cruise | 9,054 B | `6201e47b06781a6f4e587f1f40515de3755f6f868f95d726dce6c910e64d72ae` | 是 3/3 | `R656_SetSpriteRGBA` + `m_nBrightness=255` + `m_clrRender` |
| skyisle | 9,805 B | `cd90dabceed875b5cbae27309fcf18350eab60da074e684f3042da75b62cf9d0` | 是 3/3 | 同上 |

### 5.2 VPK 实体与逐条终检

| 包 | 字节 | SHA256 | 条目 | 其中材质 | NAV | BSP 魔数 | CRC32 通过 |
|---|---:|---|---:|---:|---:|---|---|
| `out_cruise_build_r656\cruise_campaign.vpk` | 41,849,895 | `BDE6FE7D518C3CB24A018C086C0BF5FCD2296D75F2D7ED708D86977526586C4F` | 38 | 27 | 3（c1/c2/c3） | 3/3 `VBSP` | 38/38 |
| `out_skyisle_build_r656\skyisle_campaign.vpk` | 22,237,814 | `9A877354482D22865B7A08FA9902F1BA0894EA7FBC24D50E07602F49C3F1EEA1` | 28 | 17 | 3（c1/c2/c3） | 3/3 `VBSP` | 28/28 |

- 终检脚本：`D:\L4D2_Work\_r656_work\verify_vpk_r656.mjs`，结果 `logs\vpk_final_verify_r656.json`；**关键条目逐字节比对**：每包 7 条（3 张 BSP + 3 张 NAV + `scripts/vscripts/gameplay_mech.nut`）与构建目录同名文件 SHA256 一致、失配 0；两包均含 `scripts/vscripts/urban_random.nut`（5,630 B）、`maps/credits.bsp`（1,398,632 B，与仓库夹具同哈希）、`missions/<类型>.txt` 与 `addoninfo.txt`。
- VScript 内容终检：两包内 `gameplay_mech.nut` 均含 `function R656_SetSpriteRGBA`、`m_clrRender`、`NetProps.SetPropInt(e, "m_nBrightness", 255)`。
- **终检发现的公共库缺陷（已规避，未改库）**：`tool/lib/vpk.mjs` 的 `readEntry(vpk,e)` 不传 `onChunk` 时把所有分块 `subarray` 推进同一个 4 MB 复用缓冲，>4 MB 条目（邮轮三张 BSP 均 >10 MB）返回的 `buffer` 会被最后一块覆盖（CRC 仍按真实读取执行为真）。终检脚本改用 `onChunk` 增量 SHA256，得到上述 0 失配结论；该库缺陷列入 §7 遗留。

---

## 6. 实机验收与截图目检

### 6.1 测试环境与方法（来源：`run_r656_mech_tests.py`、`mech_tests_latest.json`）

- 真实游戏 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2` 单实例、窗口化 1280×720、`-novid`；每次场景前把正式 13 个 addons 移到 `mech_tests\addons_hold_<stamp>` 只装 `r656_mech_test.vpk`，结束后恢复（`addons_restored=13`，`residual_process=[]`）。
- cfg：`sv_cheats 1`、`god 1`、`sv_infinite_ammo 1`、`z_common_limit 40`、`director_no_survivor_bots 1`、`sb_stop 1`、`cl_drawhud 1`、`cl_showpos 1`、`r_drawviewmodel 0`、`bind F10 script_execute r656_mech_probe`。
- 进入地图先读取 `console.log` 确认无报错后再开始键控/瞬移；所有场景 `precheck_bad=[]`、`console_bad=[]`、`no_console_bad=true`、`script_loaded=true`、`script_ready=1`、`probe_done=true`、`shots_ok=true`。
- 实拍通过 `tool/capture-game.ps1` 抓 1280×720 全幅（DPI 修复后不再裁切）；探针只按测试脚本瞬移/加速，不用于正式实拍取景（本轮未用 setpos 拍宣传图）。

### 6.2 六场景结果（来源：`D:\L4D2_Work\_r656_work\mech_tests\mech_tests_latest.json`，timestamp `20261227_224947`，逐场景 console 副本在 `mech_tests\logs\<scenario>_console.log`）

| 场景 | 图 | 耗时 | 检查 | 结果 | 关键实证（info/日志） |
|---|---|---:|---|---|---|
| `cruise_success` | cruise_c1 | 80.4 s | 14/14 | PASS | `reward_entities_log=[4]`、`wave_infected=[[40],[42]]`、`post_done_reward=[4]`；状态 `IDLE→ACTIVE→DONE`，完成后再等 18 s 仍 4 件 |
| `cruise_reset` | cruise_c2 | 75.4 s | 11/11 | PASS | `active_twice=1`、`reset_left_zone=1`、`reward_zero_after_reset=1`、`reward_after_reset=[0]`，复位重试后 `reward_entities_log=[4]` |
| `cruise_ch3` | cruise_c3 | 60.8 s | 10/10 | PASS | `wave_infected=[[40],[40]]`、`reward_entities_log=[4]`；终局关同样工作 |
| `sky_success` | skyisle_c1 | 64.6 s | 11/11 | PASS | `s1_s2_s3_once=1`、`order_guard_no_early_s1=1`、`wave_infected=[[38],[30]]`、`reward_entities_log=[4]`；错误顺序（先北/先西）不触发 S1 |
| `sky_timeout` | skyisle_c2 | 75.5 s | 11/11 | PASS | `timeout_reset=1`、`s1_twice=1`、`done_after_restart=1`、`reward_entities_log=[4]`；30 s 超时后从东印重开并完成 |
| `sky_holdreset` | skyisle_c3 | 46.4 s | 10/10 | PASS | `hold_reset_logged=1`（`hold=reset reason=left_west_seal`）、`done_after_hold=1`、`reward_entities_log=[4]` |
| **合计** | 6 图 | **403.1 s** | **67/67** | **6/6 PASS** | `suite_pass=true`、`all_checks_pass=true`、`residual_process=[]` |

补充实测细节：

- 邮轮 `cruise_success` 探针在 `done_check`/`final_check`/`post_done_18s` 三个时点均见 4 件：`weapon_rifle:1,weapon_ammo_spawn:1,weapon_first_aid_kit_spawn:1,weapon_pipe_bomb_spawn:1`（来源：`R656P_EVT`/`R656P_NEAR`，`reward_entities_log=[4]`）。`cruise_ch3` 完成时实体探针 `clr=-8847520`（绿）、`br=255`。
- 天空岛三印颜色探针（`R656P_ENT`）：`east_shot` 时 `seal_0` 已转绿 `-8847520`、`seal_1` 当前目标蓝 `-15296`、`seal_2` 待机琥珀 `-13590273`；`west_shot` 时 `seal_2` 守点黄 `-12528897`；`reward_view` 时三印全绿 `-8847520`，全部 `br=255`、`rm=5`、`sc=1.2`、`mdl=sprites/light_glow03.vmt`。
- 奖励探测口径：`[R656][SKY] state=DONE reward_entities=4 result=PASS`（机制脚本自检半径 92 u 内 4 件模板）；测试探针 `done_reward_view` 在更大范围内统计到 `total=5`（`weapon_rifle_ak47:1, weapon_ammo_spawn:2, weapon_first_aid_kit_spawn:1, weapon_pipe_bomb_spawn:1`），多出的 1 个 `weapon_ammo_spawn` 是天空岛该区域地图固有补给，不是机关重复生成；截图 `04_sky_success_reward.png` 同时可见地图固有补给与奖励。

### 6.3 最终截图与主代理目检（8/8，全部 1280×720）

图片目录：`D:\L4D2_Work\_r656_work\mech_tests\shots\`；每张均由主代理直接 Read 目检，不是只看日志。

| 截图 | 字节 | 目检结论 |
|---|---:|---|
| `01_cruise_success_start.png` | 2,416,269 | 二层中央走廊楼梯口全幅，暖色环境与 HUD 正常，无黑屏/裁切 |
| `02_cruise_success_active.png` | 2,204,516 | 守点中走廊墙面与楼梯被红色信标光照亮，左下两条 `[CRUISE]` 守点/来袭提示清晰 |
| `03_cruise_success_done.png` | 2,462,838 | 楼梯区绿色完成光，地面可见步枪/急救包/管雷/弹药 4 件奖励与 `[CRUISE] Airdrop secured` 提示 |
| `01_cruise_ch3_done.png` | 2,125,432 | 第三关同样绿色完成光与 4 件奖励，提示 `[CRUISE] Airdrop secured! Supply cache deployed.` |
| `01_sky_success_east.png` | 1,733,665 | 天空中央明显绿色光晕（东印已唤醒完成色），HUD `Seal 1/3 awakened! Reach the north seal within 30s.` |
| `02_sky_success_north.png` | 1,921,229 | 北印位置明显绿色光晕，HUD `Seal 2/3 awakened! Horde inbound - reach the west seal!` |
| `03_sky_success_west.png` | 1,804,005 | 西印位置明显黄色守点光晕，HUD `Final seal! Hold the west seal 5 seconds!` |
| `04_sky_success_reward.png` | 2,238,486 | 奖励区可见 AK47、弹药、急救包、管雷与试炼完成提示；同时可见地图既有补给干扰，已如实说明 |

> 说明：`shots\` 目录下仍有 `crop_*.png` / `crop2_sky_reward_bottom.png` 旧裁切诊断图（22:05–22:07 生成），**不是最终证据**；最终证据只取上表 8 张 22:50–22:54 重写后的全幅 PNG。

### 6.4 测试覆盖边界（如实披露）

- 六场景均为单人主机探针环境，不是 4 人联机/正式战役长时间压力测试。
- `sky_timeout` 与 `sky_holdreset` 的波次感染日志为 0（`[R656][SKY] wave=1/2 infected=0`）：这两场景只验证“超时/离印复位、重开、不重复发奖”的状态机；波次实兵数 >0 的证据来自 `cruise_success`（40/42）、`cruise_ch3`（40/40）、`sky_success`（38/30）。这是测试环境 `sb_stop 1`/无 bot 下的观测边界，不宣称三场景都有尸潮计数。
- 邮轮三关共用机制脚本与坐标但三张图都实际跑过：`cruise_c1`（成功）、`cruise_c2`（离区复位重试）、`cruise_c3`（终局关成功）；天空岛三图同样分别跑过成功、超时重开、守点中断重守。

---

## 7. 风险、遗留与下一步

| 编号 | 事项 | 事实与证据 | 影响 / 处置 |
|---|---|---|---|
| R656-RISK-1 | NAV 沿用 R655，未重新 `nav_generate` | 构建日志对 6 图提示 NAV 头记 BSP 字节比新 BSP 小：cruise 280/280/280 B、skyisle 236/232/232 B（`logs/build_*_r656*.log`；`builds.*.log_parse.nav_header_warnings`） | 机关只加点实体/脚本不改几何与主路径；6 场景实机与 VPK 加载均正常，不阻塞；下次正式重生成 NAV 时消除口径差 |
| R656-RISK-2 | `maze`/`bridge` 投掷物仍缺 `count="1"` | `tool/make_maze_alone.py`、`tool/make_bridge_alone.py` 的 `weapon_pipe_bomb_spawn`/`weapon_molotov_spawn` 未在本轮改动；`itemweaponspawn.cpp:145-151` 对 `m_itemCount<=0` 会加 `EF_NODRAW` | 留待后续对应图类精修处理，不在 R656 宣称修复 |
| R656-RISK-3 | `city_tower.mjs` L1931 与 `metro.mjs` L2021 的 `env_sprite` 仍是 `rendermode 9` 无 `renderamt` | 本轮未改未复核 | 后续图类精修时按 R656 根因复核并统一到 Additive + NetProps helper |
| R656-RISK-4 | `tool/lib/vpk.mjs` `readEntry` 复用 4 MB 缓冲 | 不传 `onChunk` 时大条目返回 `buffer` 被最后一块覆盖；本轮终检改用 `onChunk` 流式 SHA256规避，公共库未改 | 后续有 >4 MB 条目内容提取需求时需修复公共库或统一传回调 |
| R656-RISK-5 | 实机为单人探针环境 | `sb_stop 1`/`director_no_survivor_bots 1`；`sky_timeout`/`sky_holdreset` 波次感染统计 0 | 仅影响“联机压力/波次全场景计数”结论外推，不影响机关状态机与奖励验收 |

**下一步（队列真实状态）**：R656 本轮改 DONE（仅本地 commit，不 push）；R657「现代建筑结构学习与图纸落地」保持 READY；R658「`nav_prune_orphans.py` Missing Hiding Spot」保持 READY。

---

## 8. 信心指数

**信心指数：9.2 / 10**（不扣到 7 分以下）

- 加分：源码根因闭环（两处源码链路 + 探针 `br=0→255` + 截图可见）、六场景 67/67 检查全过、VPK 66/66 条目 CRC 与 7+7 关键条目逐字节一致、8 张截图逐张目检。
- 扣分点：仅覆盖 cruise/skyisle 两型六图，未铺开到其余地图；实机为单人探针非 4 人联机；NAV 头 BSP 字节数口径差与公共库 `readEntry` 大条目缓冲缺陷均如实披露但未在本轮修改；`sky_timeout`/`sky_holdreset` 波次感染统计为 0 的覆盖边界已单列。