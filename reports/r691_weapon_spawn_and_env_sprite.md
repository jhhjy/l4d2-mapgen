# R691：全战役 `weapon_*_spawn` 生效完整性收口（maze/bridge count+MustExist）与 city/highrise 塔冠/霓虹 `env_sprite` 光晕修复

- 日期：2026-12-30
- 范围：bridge/maze/city/highrise 四战役 12 图（全量重编；city/highrise 六图重烘 cubemap；bridge/maze 六图重新生成 NAV 两遍对齐，city/highrise 六图复用本轮同几何 NAV 网格并仅对齐 bsp_size 头；四套正式包更新）；只读学习线 `r691_study_weapon_spawn_and_env_sprite.md`
- 最终结论：静态审计 `all_ok=True`（issue=0），pakfile 审计 `all_ok=True`（issue=0）；实机拾取 31/31、光晕探针 6/6、console 复测 12/12 全部 PASS；四套 VPK 重打与正式包更新完成。

## 1. 只读学习线关键结论与口径修正

- 学习线产出：`reports/r691_study_weapon_spawn_and_env_sprite.md`、`reports/r691_study_sources.json`（只读研究，不启动游戏/不编译）。
- `CWeaponSpawn::Spawn`（`itemweaponspawn.cpp:113-156`）：`m_itemCount<=0` 时，primary/grenade 槽武器被加 `EF_NODRAW(32)`（隐形且不可拾取）；其它槽直接 `UTIL_Remove`；healing/reviving/upgradepack 自动置 1；ammo/chainsaw/scavenge_item 自身置 1；GL/M60 在 `BaseClass::Spawn()` 之后才置 1，因此仍必须显式 `count>=1`。
- 审计口径修正：`weapon_gascan_spawn` 是通用 `DECLARE_WEAPON_SPAWN` 模板，无自动置 1，不能归入“安全”；本轮修正审计规则（当前 12 图该类数量为 0，不影响既有 31 件投掷物统计）。`spawnflags=2`(Must Exist) 只在非 Scavenge/Survival 模式阻止导演人口改写，不能救 `count<=0`。
- `env_sprite`：本机源码 `V_StringToColor32` 会把 3 分量 `rendercolor` 的 alpha 清 0；**R691 实机探针进一步发现 VBSP 会把实体 key 按字母序重排（renderamt 总在 rendercolor 前）**，因此即使 VMF 里把 renderamt 写在后面，编译后 3 分量颜色仍会清 alpha，实机 NetProps `m_clrRender` 高字节=0 导致精灵不可见。最终修复改为 `rendercolor` 直接写 4 分量并带 alpha=255（`V_StringToColor32` 第 4 值写入 a），与 `renderamt=255`、`rendermode=5` 双保险。Additive(5) 直接走加色绘制，不经过 GlowBlend 遮挡/距离衰减/屏幕尺寸测试，因此 `GlowProxySize=10` 对 rm5 无作用（保留仅防切回 rm3/9）。

## 2. 源码修改（5 个文件，均带中文注释）

- `tool/make_maze_alone.py`：新增 `_r691_supply_spawn` 统一给所有 `weapon_*_spawn` 写 `count=1` 与 `spawnflags=2`（涵盖屋内补给、出口急救包、配给架、起点储物柜、终局弹药堆），替换原有的裸 `vmf.create_ent` 调用；迷宫全部 22~24 个/图刷新器生效。
- `tool/make_bridge_alone.py`：`supplies()` 的弹药/燃烧瓶/管雷、`weapon_cache()` 的弹药/轮换消耗品、`medkit()` 的急救包统一补 `count=1`（原有 `spawnflags=2` 保留），修复 bridge 三图 4/6/6 个投掷物刷新器 `count` 缺失。
- `tool/lib/city_center.mjs`：六处霓虹 `env_sprite` 由 `rendermode=9`+无 `renderamt` 改为 `rendermode=5, rendercolor=st1.light 加后缀 255（4 分量）, renderamt=255`，保留 `scale=8.5, spawnflags=1`，加 `GlowProxySize=10`。
- `tool/lib/city_tower.mjs`：塔冠航空障碍红灯同款修复（`rendermode=5, rendercolor=255 60 40 255（4 分量）, renderamt=255, scale=2.5, spawnflags=1, GlowProxySize=10`）。
- `tool/nav_generate_map.ps1`：`Wait-NavFileReady` 默认 `MinBytes` 100000→30000（bridge_c1/c3 完整 NAV 仅 51~72KB，旧门槛永远达不到会把每遍等待硬拖满 480s；30000 仍远高于 42B 空头）。

## 3. 静态审计：`weapon_*_spawn` 与 `env_sprite`

- VMF 与最终 BSP 两层共核对 194 个 `weapon_*_spawn`、46 个 city/highrise `env_sprite`；`weapon_spawn_issues=[]`、`sprite_issues=[]`，`all_ok=True`。
- bridge/maze 按严格口径（所有 `weapon_*_spawn` 除源码自动置 1 的 healing 类外都须 `count>=1`，全部须带 `spawnflags&2`）；city/highrise 按主武器/投掷物/油桶须 `count>=1`，全部 `weapon_*_spawn` 禁止 `count<=0`。maze 的 `func_brush solidity=1` 与 `trigger_hurt spawnflags&1` 不回归。city/highrise 每个 `env_sprite` 还必须满足 `rendermode=5`、`renderamt=255`、`rendercolor` 为 4 分量且第 4 值为 255、`spawnflags&1`、`GlowProxySize=10`。

| 地图 | VMF/BSP 刷新器 | 其中投掷物刷新器 | VMF 实体 | BSP 实体 | 精灵数 | 违规 |
|---|---:|---:|---:|---:|---:|---:|
| bridge_c1 | 14/14 | 4 | 60 | 60 | 0 | 0 |
| bridge_c2 | 17/17 | 6 | 78 | 78 | 0 | 0 |
| bridge_c3 | 17/17 | 6 | 75 | 75 | 0 | 0 |
| maze_c1 | 24/24 | 5 | 409 | 303 | 0 | 0 |
| maze_c2 | 22/22 | 5 | 382 | 352 | 0 | 0 |
| maze_c3 | 24/24 | 5 | 440 | 404 | 0 | 0 |
| city_c1 | 13/13 | 3 | 2041 | 722 | 8 | 0 |
| city_c2 | 12/12 | 3 | 1740 | 595 | 7 | 0 |
| city_c3 | 13/13 | 3 | 1943 | 746 | 8 | 0 |
| highrise_c1 | 13/13 | 3 | 2041 | 722 | 8 | 0 |
| highrise_c2 | 12/12 | 3 | 1740 | 595 | 7 | 0 |
| highrise_c3 | 13/13 | 3 | 1943 | 746 | 8 | 0 |

## 4. 构建、cubemap 烘焙与 NAV 对齐

- 四套 12 图全部 `BUILD_EXIT=0`（bridge/maze 初轮 `build_r691_all.exit=ALL_OK`；city/highrise v2 四分量颜色修复后重建 `build_city_r691_fix.exit=BUILD_EXIT=0`、`build_highrise_r691_fix.exit=BUILD_EXIT=0`、`build_r691_fix_all.exit=ALL_OK`）。city/highrise v2 六图重烘 cubemap 全部 `ok=True`（`bake_all_r691.json`：`f7=True, sample16=True`，目标 BSP 尺寸 66,650,276 / 63,043,020 / 55,031,384 与 66,652,612 / 63,045,344 / 55,033,620，addons held/restored 13/13）。
- NAV：bridge/maze 六图在本轮重新生成 NAV 并因首次引擎回写新增 `stringtable_dictionary.dct` 触发第二遍对齐，全部 `bsp_size_match=True`。city/highrise 六图 v2 重建只把 `env_sprite` 颜色字符串由 3 分量改为 4 分量，BSP 尺寸相对 v2 前精确 +28/+32 B（恰好等于对应精灵数×4 B），几何/碰撞/brush/实体数量完全未变，因此复用本轮同一几何上已生成并通过审计的 NAV 网格，用 `repo/tool/r512_nav_patch_bspsize.mjs` 仅把 NAV 头 offset 12 的 4 字节 `bsp_size` 更新为新烘焙 BSP 尺寸；逐字节比对 v2 前备份（`logs/nav_v2_header_patch.json`）确认全部六图仅在 offset 12/13 这 4 字节头内变化，区域数/连通性完全不变。
- 排障记录：city_c2 首次 navgen 因 480s 等待上限超时（8752 区、NAV 30,892,000 B 大图，实际约 8 分 35 秒），被 Guard 拒绝写入；改用 1800s 续跑脚本后成功（同几何 NAV，v2 复用并仅对齐头）。另修正从 pwsh7 `Start-Process` 拉起 Windows PowerShell 5.1 时 `PSModulePath` 继承导致 `Get-FileHash` 不可用的问题。
- env_sprite 第二轮排障：首版只改 VMF 键序并在 VMF 层审计通过，但实机探针截图发现 `point_viewcontrol` 的 Enable 必须带玩家 activator（首次截到第一人称砖墙）；修正机位后再实测 NetProps `m_clrRender` 高字节为 0，查明 VBSP 按字母序重排 key 使 renderamt 先于 rendercolor，3 分量颜色仍清 alpha=0。源码改 4 分量颜色后重新编译 city/highrise 六图、重烘 cubemap，并按 r512 更新复用 NAV 头的 bsp_size；最终实机 alpha=255 且截到红色光晕。

| 地图 | VMF B | BSP B | NAV B | NAV 区域 | 连通分量 | 主分量占比 | bsp_size 匹配 |
|---|---:|---:|---:|---:|---:|---:|---|
| bridge_c1 | 553,833 | 4,570,892 | 51,483 | 125 | 11 | 88.00% | True |
| bridge_c2 | 697,584 | 5,869,864 | 368,330 | 483 | 33 | 66.05% | True |
| bridge_c3 | 476,310 | 4,056,308 | 72,423 | 177 | 8 | 94.35% | True |
| maze_c1 | 2,150,785 | 18,820,628 | 290,532 | 495 | 9 | 96.57% | True |
| maze_c2 | 2,942,376 | 17,846,072 | 434,461 | 683 | 11 | 97.22% | True |
| maze_c3 | 4,923,686 | 27,594,860 | 205,179 | 484 | 12 | 94.83% | True |
| city_c1 | 11,432,426 | 66,650,276 | 16,239,841 | 6585 | 120 | 94.18% | True |
| city_c2 | 10,775,942 | 63,043,020 | 30,892,000 | 8752 | 120 | 95.46% | True |
| city_c3 | 12,652,171 | 55,031,384 | 20,000,448 | 6955 | 121 | 95.10% | True |
| highrise_c1 | 11,432,446 | 66,652,612 | 16,239,831 | 6585 | 120 | 94.18% | True |
| highrise_c2 | 10,775,962 | 63,045,344 | 30,891,990 | 8752 | 120 | 95.46% | True |
| highrise_c3 | 12,652,175 | 55,033,620 | 20,000,473 | 6955 | 121 | 95.10% | True |

### BSP pakfile 与 cubemap 审计

- `bsp_pak_audit_r691.json`：`all_ok=True`，全 12 图均含 `stringtable_dictionary.dct` 且 pakfile CRC 完好；city/highrise 六图 cubemap VTF/HDR VTF=17/17、VMT patch 125~131、VTF 总数 34、entries=160~166 与 R679 烘焙基线逐项一致（说明重编后烘焙未缺失）。

| 地图 | BSP B | pak entries | dct | cubemap VTF/HDR | VMT patch | VTF 总数 | 旧基线 entries/VTF |
|---|---:|---:|---|---:|---:|---:|---|
| bridge_c1 | 4,570,892 | 8 | True | 2/2 | 3 | 4 | 7/4 |
| bridge_c2 | 5,869,864 | 8 | True | 2/2 | 3 | 4 | 7/4 |
| bridge_c3 | 4,056,308 | 8 | True | 2/2 | 3 | 4 | 7/4 |
| maze_c1 | 18,820,628 | 9 | True | 2/2 | 4 | 4 | 9/4 |
| maze_c2 | 17,846,072 | 10 | True | 2/2 | 5 | 4 | 10/4 |
| maze_c3 | 27,594,860 | 8 | True | 2/2 | 3 | 4 | 8/4 |
| city_c1 | 66,650,276 | 166 | True | 17/17 | 131 | 34 | 166/34 |
| city_c2 | 63,043,020 | 165 | True | 17/17 | 130 | 34 | 165/34 |
| city_c3 | 55,031,384 | 160 | True | 17/17 | 125 | 34 | 160/34 |
| highrise_c1 | 66,652,612 | 166 | True | 17/17 | 131 | 34 | 166/34 |
| highrise_c2 | 63,045,344 | 165 | True | 17/17 | 130 | 34 | 165/34 |
| highrise_c3 | 55,033,620 | 160 | True | 17/17 | 125 | 34 | 160/34 |

## 5. 实机拾取探针（bridge/maze 六图 31 件投掷物）

- 方法：复制正式 BSP/NAV 到临时探针图并注入 logic_script（不改正式产物）；枚举 `weapon_molotov_spawn`/`weapon_pipe_bomb_spawn` 记录初始 `m_fEffects`（应无 `EF_NODRAW=32`），逐件把主机传送到刷新器原点、冻结 BOT/导演、前台聚焦并用真实鼠标脉冲压成 -89° 俯视、按住/点按真实 E 键 +USE；每件开始前清掉随身投掷物并确保有手枪作激活武器。成功判据=初始 `fx` 无 32 且拾取后刷新器 `m_fEffects` 由 16 变 48（CWeaponSpawn 在数量归零时加 `EF_NODRAW=32`）；主机 `m_hActiveWeapon` 保持 pistol 属正常（投掷物放入槽位不切当前武器），仅作日志参考。
- 排障记录：首版探针仅用 VScript `SendToConsole("+use")` 且要求激活武器变为投掷物，全判 0/31；对照 R672 成功探针后改为真实 E 键/鼠标输入、补默认手枪与每件清理携带投掷物、改 fx 判据，最终 31/31 通过（探针脚本问题，不改地图产物）。
- 结果 `pickup_probes_r691_all.json`：`all_ok=True`，总计 31/31 件初始可见且全部拾取成功；无脚本/控制台错误，探针后清理临时图与 nut 脚本。

| 地图 | 探针 | 刷新器数 | 初始无 NODRAW | 拾取成功 | 结果 |
|---|---|---:|---:|---:|---|
| bridge_c1 | molotov 2 + pipe 2 | 4 | 4 | 4 | PASS |
| bridge_c2 | molotov 3 + pipe 3 | 6 | 6 | 6 | PASS |
| bridge_c3 | molotov 3 + pipe 3 | 6 | 6 | 6 | PASS |
| maze_c1 | molotov 3 + pipe 2 | 5 | 5 | 5 | PASS |
| maze_c2 | molotov 3 + pipe 2 | 5 | 5 | 5 | PASS |
| maze_c3 | molotov 3 + pipe 2 | 5 | 5 | 5 | PASS |

## 6. 实机光晕探针（city/highrise 六图 `env_sprite`）

- 方法：从正式 BSP 定位 `scale<=3.0` 的塔冠双灯中点，注入高空 `point_viewcontrol` 机位 + logic_script；VScript 枚举全部 `env_sprite` 记录 NetProps `m_fEffects/m_nRenderMode/m_clrRender/m_flBrightness`，启用机位后调用 `capture-game.ps1` 抓 1280×720 窗口图并统计中心区域红色光晕像素（R≥150 且 R≥G+45/B+45）。
- 结果 `sprite_probes_r691_all.json`：`all_ok=True`；六图共 46 个精灵全部无 EF_NODRAW、NetProps 渲染模式均为 5、m_clrRender alpha 均为 255、截图 1280×720 且中心红晕像素>0。

| 地图 | 精灵数 | 无 NODRAW | NetProps rm=5 | alpha=255 | fx 集合 | clr 集合(32位) | 中心红晕像素 | 截图 | 结果 |
|---|---:|---|---|---|---|---|---:|---|---|
| city_c1 | 8 | True | True | True | [80] | FF283CFF,FF46AAFF,FFBE50FF,FFCD40FF,FFFF60A0,FFFFDC46,FFFFE65A | 111 | 1280×720 | PASS |
| city_c2 | 7 | True | True | True | [80] | FF283CFF,FF46AAFF,FFBE50FF,FFCD40FF,FFFF60A0,FFFFDC46,FFFFE65A | 49 | 1280×720 | PASS |
| city_c3 | 8 | True | True | True | [80] | FF283CFF,FF46AAFF,FFBE50FF,FFCD40FF,FFFF60A0,FFFFDC46,FFFFE65A | 113 | 1280×720 | PASS |
| highrise_c1 | 8 | True | True | True | [80] | FF283CFF,FF46AAFF,FFBE50FF,FFCD40FF,FFFF60A0,FFFFDC46,FFFFE65A | 113 | 1280×720 | PASS |
| highrise_c2 | 7 | True | True | True | [80] | FF283CFF,FF46AAFF,FFBE50FF,FFCD40FF,FFFF60A0,FFFFDC46,FFFFE65A | 48 | 1280×720 | PASS |
| highrise_c3 | 8 | True | True | True | [80] | FF283CFF,FF46AAFF,FFBE50FF,FFCD40FF,FFFF60A0,FFFFDC46,FFFFE65A | 109 | 1280×720 | PASS |

- 主代理已对六张光晕探针截图做目检（拼板见 `_r691_work\shots\preview_r691_sprites_sheet.jpg`），确认塔冠红灯/霓虹光晕实际可见且无黑片/白屏/纹理条纹。

## 7. 12 关 console 复测与截图

- 使用本轮重打后的四套 VPK 逐图启动 12 关（`run_console_retest_r691.py`），预检/后检要求 `Missing Hiding Spot=0`、`Corrupt navigation=0`、无致命/脚本报错、窗口存活、截图 1280×720 且非白屏/纯白弹窗。
- 结果 `console_retest_r691.json`：`all_pass=True`，12/12 全 PASS，`residual_process=[]`，addons held/restored=13/13。

| 地图 | 加载 | 预检 | 后检 | Missing Hiding | Corrupt Nav | 致命报错 | 截图 | 耗时 s | 结果 |
|---|---|---|---|---:|---:|---|---|---:|---|
| bridge_c1 | True | True | True | 0 | 0 | 0 | True | 34.7 | PASS |
| bridge_c2 | True | True | True | 0 | 0 | 0 | True | 32.6 | PASS |
| bridge_c3 | True | True | True | 0 | 0 | 0 | True | 32.9 | PASS |
| maze_c1 | True | True | True | 0 | 0 | 0 | True | 33.2 | PASS |
| maze_c2 | True | True | True | 0 | 0 | 0 | True | 33.2 | PASS |
| maze_c3 | True | True | True | 0 | 0 | 0 | True | 33.5 | PASS |
| city_c1 | True | True | True | 0 | 0 | 0 | True | 37.1 | PASS |
| city_c2 | True | True | True | 0 | 0 | 0 | True | 36.6 | PASS |
| city_c3 | True | True | True | 0 | 0 | 0 | True | 36.1 | PASS |
| highrise_c1 | True | True | True | 0 | 0 | 0 | True | 36.5 | PASS |
| highrise_c2 | True | True | True | 0 | 0 | 0 | True | 36.1 | PASS |
| highrise_c3 | True | True | True | 0 | 0 | 0 | True | 36.7 | PASS |

## 8. VPK 重打与正式包更新

- 四套 VPK 均以本轮开始前正式包为基线（SHA 校验并备份 `_r691_work/original_packages/`）：逐条解出旧包并校验 CRC → 仅覆盖 `maps/<type>_c{1,2,3}.{bsp,nav}` 共 12 条 → 游戏自带 `bin/vpk.exe` 重打包 → 全条目 CRC、条目集合、12 个替换件逐字节、其余条目逐字节审计全部 `issues=[]`（`repack_all_r691.json`）。
- `final_packages/` 四包已替换并逐字节校验与 repack 记录一致；`SHA256SUMS.txt` 更新四行；`README.md` 标题更新为 `2026-12-30 R691 后`、追加 R691 叙述、替换四行并顺手清理 R690 maze 行畸形尾列。旧包/README/SHA 备份在 `_r691_work/original_packages/`。

| 正式包 | 旧字节 | 新字节 | 条目（旧→新） | 其余条目逐字节一致 | 新 SHA256 |
|---|---:|---:|---|---:|---|
| bridge_campaign.vpk | 45,691,088 | 50,210,610 | 23→23 | 17 | `7cd5cebb60547a89250c98203fdbf109373180d263dbf6088ab7f5e14a62c5db` |
| maze_campaign.vpk | 100,147,603 | 100,150,555 | 21→21 | 15 | `a4deddce2a732bb87773bc236b45f1e34a0a841590a8d43d079ea86e2e9278ba` |
| city_campaign.vpk | 475,711,381 | 475,706,602 | 150→150 | 144 | `4a5ff010cbaaa1ddde0f0707cc13a0d9aeb41ab56145433ef0edffcac3e31e72` |
| highrise_campaign.vpk | 475,719,285 | 475,713,571 | 150→150 | 144 | `df24ee38b5772d115319e0441e3a6c6625633641acb926071083a3614ea2e222` |

## 9. 只读学习线采纳与已知边界

- 采纳：投掷物/主武器 `count` 缺失导致 NODRAW/移除；healing 类自动置 1；`weapon_gascan_spawn` 须显式 count；`spawnflags=2` 的边界；`env_sprite` 的 alpha 清零与键序、Additive 绕过 GlowBlend 的结论。
- 边界：
  1. 学习线未做 V3 极简 count=0 对照图实机；本轮以正式 bridge/maze 31 件投掷物逐件可见+可拾取作端到端验收，未单独再建反例图。
  2. `weapon_gascan_spawn` 审计口径修正：当前 12 图均无该实体，未产生实际修补。
  3. `GlowProxySize=10` 对 Additive(5) 无作用，保留仅为防御后续切回 rm3/9；本轮不以它作为可见性依据。
  4. 光晕探针采用高空 `point_viewcontrol` 机位（临时探针 BSP 注入，不改正式 BSP），截图针对塔冠红灯与同帧场景；六图霓虹精灵全部纳入 NetProps 枚举，但截图机位主要对准塔冠。
  5. `nav_generate_map.ps1` 的 MinBytes 阈值下调只影响等待判定，不改 NAV 生成算法；`city_c2` 首次超时未写回任何 NAV，复跑后生成完整 NAV。city/highrise 六图 v2 重建仅颜色字符串 +28/+32 字节、几何未变，复用同几何 NAV 并用 r512 只改头 4 字节 `bsp_size`，逐字节比对确认仅头内字节变化、区域数不变，console 12/12 未见 `Corrupt navigation`。

## 10. 信心指数

- 本机源码/学习线结论：9.0/10（逐行核对，V3 极简反例未实机）。
- 12 图静态/pakfile/NAV 审计：9.5/10（全部落盘 JSON 可复核，bridge/maze NAV 两遍对齐与 city/highrise 头字节逐字节比对均已确认）。
- 实机探针与 console 复测：9/10（31/31 拾取、6/6 光晕探针与 12/12 console 全 PASS；光晕截图机位非玩家常规视角）。
- 整体：**9.0/10**。

