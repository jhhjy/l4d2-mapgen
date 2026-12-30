# R694 渲染实体卫生与 VScript 入参安全加固（maze_rain 键序 / 只读审计工具 / R656·R661 clamp）

- 轮次：R694（2026-12-30，本机 Windows 本地执行、本地提交不 push）
- 范围：maze / metro / cruise / skyisle 四战役 12 图重建、复用 PAK/NAV、静态与 BSP 审计、实机探针、正式包更新与 console 复测；只读学习线 1 条
- 规则：质量优先；全部验证以实测日志为准（统计原始数据见 `repo/reports/r694_render_hygiene_and_clamp_stats.json`）
- 结论：**全部验收项 PASS**，四套受影响正式包已更新，九套正式包最终渲染实体复扫 `errors=0 / warnings=0 / infos=35`

## 1. 本轮目标与完成摘要

| # | 目标 | 结果 | 证据 |
|---|---|---|---|
| 1 | 修复 `maze_c1` 唯一 `func_precipitation`（`maze_rain`）键序敏感卫生 | PASS：生成器改为 4 分量 `rendercolor "180 200 230 140"`、保留 `renderamt "140"`、删除无效 `density`；实机临时探针图读回 `m_clrRender=-1931032396`（RGBA 180/200/230/140） | `logs/static_audit_r694.json`、`logs/rain_probe_maze_c1_r694.json` |
| 2 | 仓库新增只读渲染实体审计工具并审计九套正式包 | PASS：新增 `tool/audit_render_entities.py`；开工前九套 36 BSP `errors=0 / warnings=2 / infos=35`，四套候选 16 BSP `0 / 0 / 8`，更新后九套 36 BSP `0 / 0 / 35` | `logs/render_entities_audit_{before,out,final}_r694.json` |
| 3 | `R656_SetSpriteRGBA` / `R656_SkyClampByte` / `R661_SetSpriteRGBA` 入参 0..255 clamp | PASS：cruise/skyisle `mechanisms.mjs` 与 metro `metro_gameplay.nut` 新增 clamp；三套 c1 实机动态探针 15/15 用例命中，越界不产生 alpha=0 或串色 | `logs/clamp_static_r694.json`、`logs/clamp_probe_{cruise,skyisle,metro}_r694.json` |
| 4 | 四战役 12 图重建、审计、实机、console 复测与正式包收口 | PASS：编译 ALL_OK、PAK 12/12、NAV 12/12、BSP 审计 12/12、静态审计 12/12、console 12/12、正式包 4 套更新与九套复扫通过 | `logs/{pak_inject,nav_reuse,bsp_pak_audit,static_audit,console_retest,final_packages_update}_r694.json` |
| 5 | 至少 1 条只读学习线 | PASS：`_r694_study/r694_study_render_hygiene_and_rain.md`（68 条来源）已归档至 `reports/r694_study_render_hygiene_and_rain.md` 与 `reports/r694_study_sources.json` | 本报告 §4 |

## 2. 问题定位与改动说明

### 2.1 `func_precipitation` 键序敏感（`tool/make_maze_alone.py`）

- 旧配置：`rendercolor "180 200 230"`（3 分量）、`renderamt "140"`、`density "60"`。
- 学习线与源码核实：`func_precipitation` 没有 `density` 键（该键会被静默忽略）；真正的密度通道是 `m_clrRender.a`，客户端按 `RemapVal(GetRenderAlpha(), 0, 100, 0, 1)` 计算且**不 clamp**，`renderamt=140` 对应密度 1.4。`preciptype=0`（雨）颜色硬编码为白色，不读取 RGB。
- 风险：VBSP 按字母序重排键，旧 3 分量 `rendercolor` 若排在 `renderamt` 之后会把 alpha 清 0，导致雨量 0、完全不下雨；旧值只是碰巧因键序当前可下雨。
- 改动（生成器内改动，带中文注释）：删除 `density`；`rendercolor` 写 4 分量且第 4 值等于 `renderamt`（均为 140），无论键序如何最终 alpha 恒为 140，密度固定 1.40；`renderamt "140"` 保留作为兼容与显式字段。

### 2.2 VScript 入参 clamp（`tool/lib/mechanisms.mjs`、`tool/vscripts/metro_gameplay.nut`）

- 背景：`R656/R661_SetSpriteRGBA` 使用 `r + g*256 + b*65536 - 16777216` 直接写 `m_clrRender`；该位打包公式只对 0..255 整数恒正确，越界值（如 256）会进位串色，甚至把 alpha 借位清零使精灵隐身。
- 改动：`mechanisms.mjs` 新增 `R656_ClampByte`（cruise）与 `R656_SkyClampByte`（skyisle），`metro_gameplay.nut` 新增 `R661_ClampByte`；三个 setter 均先对 r/g/b 三通道 clamp 到 0..255 再打包，实体未找到时的 `Color*Value` 兜底路径同样使用已 clamp 的值。所有新增代码含中文注释。
- 静态验证（`clamp_static_r694.py`）：三套生成脚本逐字节一致（cruise `481b441a…`、skyisle `5b339cde…`、metro `084d2c4f…`），setter 内 clamp 调用 3 次、代码区打包公式仅 1 处、clamp 位于打包之前；8/8 边界单测通过。

### 2.3 仓库新增只读审计工具 `tool/audit_render_entities.py`

- 纯 Python 解析 VPK 与 VBSP 实体 lump，按 BSP **原始键序**逐键模拟 `m_clrRender` 与 `m_nRenderMode`，覆盖 `env_sprite` / `env_glow` / `env_steam` / `func_precipitation` / `env_sun` / `prop_door_rotating_checkpoint` / `func_brush` 七类；支持 `--vpk-dir`、`--types`、`--out`、`--strict`，支持子目录 `*/*_campaign.vpk` 递归扫描。
- 开工前基线复扫：九套 36 BSP（27 游戏图 + 9 credits）`errors=0 / warnings=2 / infos=35`，2 个 warning 唯一对应 `maze_c1` 的 `maze_rain`（3 分量 + 无效 `density`），证明审计规则能抓出本轮缺陷且其余包无同类违规。

## 3. 构建、结构与静态审计

| 项目 | 结果 | 说明 |
|---|---|---|
| 四战役串行构建 | PASS：`build_r694_all.exit=ALL_OK`，四套子构建退出码均为 0 | maze/cruise/skyisle/metro 全量重编；maze/metro 传 `-Center 22.8170,108.3665`，cruise/skyisle 不传 |
| PAK 复用（`pak_inject_r694.py`） | 12/12 PASS | 仅 `maze_c1` 改动实体，其余 11 图仅改外层 VScript；完整复用同图基线 PAKFILE（含 DCT/cubemap，cruise 基线无 DCT 按实保留），非 PAKFILE lump 逐项不变 |
| NAV 复用（`run_nav_reuse_r694.py`） | 12/12 REUSE_NAV | 几何/NAV 相关实体全同，仅对齐 NAV 头 `bspSize` 到最终 BSP |
| BSP PAKFILE 审计（`audit_bsp_pak_r694.py`） | 12/12 PASS，0 issue | 逐图核对条目、DCT 状态/哈希与基线一致 |
| 静态实体审计（`static_audit_r694.mjs`） | 12/12 PASS | 除 `maze_rain` 外全部实体原始键序逐项同基线；`maze_rain rendercolor="180 200 230 140"、renderamt=140、density_present=false`；四战役 `env_sprite` 合计 24（cruise 3 + skyisle 9 + metro 12）、`env_steam` 8 |
| 候选四套 VPK 审计 | 4 包 16 BSP：`errors=0 / warnings=0 / infos=8` | infos 为既有合法精灵/降水提示，无 error/warning |
| 正式九套 VPK 复扫 | 9 包 36 BSP：`errors=0 / warnings=0 / infos=35` | 更新后复扫，`maze_rain` 2 条 warning 清零 |

## 4. 只读学习线要点（`_r694_study/`）

学习线仅读源码/数据，不编译、不启游戏、不写 repo/autopilot/游戏目录，产出报告 45,383 B 与 68 条来源清单（JSON 已验证可解析），并附可复跑探针 `r694_probe.mjs` / `r694_clamp_ref.mjs` / `r694_rain_probe.nut`。

- `func_precipitation` 服务端只定义 `preciptype` / `minSpeed` / `maxSpeed` 三个键，无 `density`；客户端 `m_flDensity = RemapVal(GetRenderAlpha(), 0, 100, 0, 1)` 不 clamp，`renderamt=140` → 1.4；雨/雪颜色按 `preciptype` 硬编码为白色，不读 RGB。
- “有 alpha 仍可能看不见雨”的断点：最终 alpha=0；`r_RainSimulate`/`r_DrawRain` 被关；发射射线撞到非 `SURF_SKY` 实体 brush 被跳过（室内顶板遮挡）；玩家不在雨盒内；雨丝本身较细淡。
- `env_sun` 与 `prop_door_rotating_checkpoint` 的 3 分量 rendercolor 当前运行时无害（分别只读 RGB、Normal 模式 alpha 强制 255），但一旦改用混合 rendermode 会有 alpha 风险，建议后续统一写 4 分量。
- 位打包 `r+g*256+b*65536-16777216` 与 `0xFF000000|(b<<16)|(g<<8)|r` 在 0..255 整数域 16,777,216 组穷举逐位等价；现行 clamp 已夹 0..255 但未取整，非整数输入（如 127.9）存在取整偏差，建议未来如有浮点调用点先 `tointeger()` 再 clamp（本轮所有调用点均为整数常量/整数状态值，未改此范围）。
- 审计规则覆盖缺口（后续可迭代）：`prop_door_rotating` 其他子类、`preciptype` 3/4..8 分支、`renderamt>100` 仅 info、3 分量且无 `renderamt` 等；本轮按“先收口已确认缺陷、不扩大改动面”处理，未修改这些规则。

## 5. 实机运行时探针

### 5.1 `maze_rain` 运行时读回（`rain_runtime_probe_r694.py`）

- 定位发现：maze 地图没有 `logic_script`，VScript VM 不会启动，孤立 addons + F10/`+script_execute` 均无效。
- 方案：复制候选 `maze_c1` BSP 到临时探针图 `_r694_rain_probe`，用 srctools 仅在临时 BSP 末尾添加只读 `logic_script`（`vscripts=r694_rain_probe`），并用 `r512_nav_patch_bspsize.mjs` 对齐临时 NAV；正式候选 BSP/VPK 未改，临时地图/nut 已归档。
- 结果：`ok=true`，`cls=func_precipitation`，`m_clrRender=-1931032396`（`0x8CE6C8B4` = RGBA 180/200/230/140，精确命中预期），`m_nRenderMode=6`（引擎运行期实测值，非精灵路径），`m_fEffects=0`；console 无致命报错、无残留进程。

### 5.2 三图 VScript clamp 动态探针（`clamp_runtime_probe_r694.py`）

| 用例 | 输入 (r,g,b) | 期望 RGB | 打包值 | cruise | skyisle | metro |
|---|---|---:|---:|---:|---:|---:|
| over1 | (256,255,255) | (255,255,255) | -1 | -1 | -1 | -1 |
| over2 | (255,256,100) | (255,255,100) | -10158081 | -10158081 | -10158081 | -10158081 |
| neg | (-20,999,128) | (0,255,128) | -8323328 | -8323328 | -8323328 | -8323328 |
| zero | (0,0,0) | (0,0,0) | -16777216 | -16777216 | -16777216 | -16777216 |
| restore | 原色 | 原色 | 原色打包 | -13590273 | -15296 | -13590273 |

- 15/15 用例 `m_clrRender` 精确命中期望，`m_nBrightness=255`、`m_nRenderMode=5`、`m_fEffects=80`；未 clamp 时 `over1` 会得到 `0`（alpha=0 隐身）、`over2` 会串色成 `-10157825`，本探针直接证明越界输入不再产生 alpha=0/串色。
- 三图 addons 均恢复 13 项、无残留进程、console 无致命报错。
- 测试目标实体：cruise `cruise_mech_beacon`、skyisle `sky_mech_seal_0`、metro `metro_mech_beacon`；探针分别 IncludeScript `gameplay_mech` / `gameplay_mech` / `metro_gameplay`。
- 排查记录：首版探针因生成 nut 顶层 `CLog("LOAD")` 写在函数定义之前导致 Squirrel 报错，调整函数定义顺序后 3/3 PASS。

## 6. VPK 重打包与正式包更新

- `repack_campaigns_r694.mjs`：以 R694 前正式包为基线，仅替换 24 条 BSP/NAV 与 3 条外层 VScript（`scripts/vscripts/gameplay_mech.nut` 用于 cruise/skyisle，`scripts/vscripts/metro_gameplay.nut` 用于 metro），并校验新脚本含 clamp 函数且与旧字节不同；其余 152 条逐字节一致，无新增条目。
- 关键教训：cruise/skyisle/metro 的 VScript 是 **VPK 外层条目**而非 BSP PAKFILE 内嵌；首版重打包只替换 BSP/NAV，已修正并补上外层脚本覆盖与审计。
- 更新后正式包（`final_packages/`；`SHA256SUMS.txt` 四行与 `README.md` 已同步更新）：

| 文件 | 来源轮次 | 字节数 | SHA256 |
|---|---|---:|---|
| `maze_campaign.vpk` | R694 | 100150894 | `56c4793c65eea0e7fdab057bd52bce843bed091b1b26abb35ab8517f46d61296` |
| `metro_campaign.vpk` | R694 | 116191517 | `d369d05bd194ec65e2f70328bd31415368061600894e4dee9d445f8ecfb785c8` |
| `cruise_campaign.vpk` | R694 | 41849088 | `6f37b59033e602f0fa8f0163cc2a27397472a5acc43916a3c0be89a0150056f1` |
| `skyisle_campaign.vpk` | R694 | 27801688 | `b827f39297c5490d51dd18c9b7f2ca1889d40bd11afba501c1ed0b52b7463a70` |

其余五套（city/highrise/bridge/island/wheat）保持 R693/R688 正式包不变；`update_final_packages_r694.py` 运行前内置门禁断言全部满足（静态 12 图、PAK/NAV/BSP 12/12、clamp 静态与三图探针、rain 探针、候选审计、console 12/12 等）。

## 7. console 复测与截图目检

- 四套候选 VPK 逐套只挂临时 `r694_console_test.vpk` 做 12 关冷启动 console 复测：`all_pass=true`，12/12 关 `load_ok` / `precheck_ok` / `postcheck_ok` / `shot.ok` 全真；每关 `Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad` 空；单关耗时 32.1–33.7 s。
- 13 项原 addons/addonlist 先保管后全部恢复（`addons_held=13 / addons_restored=13`），`residual_process=[]`，游戏进程已退出。
- 12 张 1280×720 截图（`_r694_work/shots_console/*_r694.png`）已拼板 `preview_r694_console_sheet.jpg` 并由主代理目检：四战役 12 图画面正常，无错误弹窗、无缺材质紫黑格、HUD 正常。
- 运行时探针与 console 复测均在启动游戏前确认 `console.log` 无致命报错后执行。

## 8. 残留与后续建议

- 本轮无未解决阻塞项；R634 历史 BLOCKED 保留不属本轮。
- 学习线建议但本轮未动项：① 非整数 clamp 输入先 `tointeger()`；② `env_sun`/`prop_door_rotating_checkpoint` 3 分量 rendercolor 统一补第 4 值 255 作为未来防线；③ 审计工具补 `prop_door_rotating` 基类、`preciptype` 3/4..8 等规则缺口。均属预防性加固，不影响本轮验收。
- 变更文件：`tool/make_maze_alone.py`、`tool/lib/mechanisms.mjs`、`tool/vscripts/metro_gameplay.nut`、新增 `tool/audit_render_entities.py`，以及本报告与统计/学习归档共 8 个路径；大量历史未跟踪 JSON 不纳入本地提交。
