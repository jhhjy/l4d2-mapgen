# R699 bridge 三关守点机关「桥面检修闸」主题差异化升级（冷色三态信标 + 桥面检修专属音效 + 文案微调）

- 日期：2026-12-31
- 范围：`bridge_c1` / `bridge_c2` / `bridge_c3`（只改 `bridge_mech_*` 机关点实体键值、外层 VScript 文案/日志与生成侧车，不改世界几何与碰撞、不重生成 NAV）
- 只读学习线归档：[`r699_study_bridge_holdout_mechanism.md`](r699_study_bridge_holdout_mechanism.md)、[`r699_study_sources.json`](r699_study_sources.json)
- 统计快照：[`r699_bridge_holdout_theme_stats.json`](r699_bridge_holdout_theme_stats.json)

## 1. 结论

bridge 三关守点机关「桥面检修闸」完成主题差异化升级：信标由 city 同款琥珀/红/绿改为桥面检修专属冷色三态（待机冰青蓝 `64,192,255` / 激活检修红 `255,48,32` / 完成青绿 `64,255,200`）；两段音效换成桥面检修专属单次样本 `klaxon1.wav`（激活）与 `hydraulic_1.wav`（完成）并按本地 L4D2 源码语义改用 `spawnflags=48`、`health=5`、删除无效 `volume` 键；4 条 HUD 文案改为桥面检修闸措辞（保留 `[R698][BRIDGE]` 前缀与全部既有断言串）。
三关重建后 BSP **4,747,455 / 6,046,427 / 4,232,867 B**，DCT 回填 1,489,495 B，NAV 3/3 `REUSE_NAV` 仅对齐头 `bspSize`；静态审计 3/3 all_ok；三图实机机关探针 3/3 PASS（68.4/67.0/67.1 s，每图 5 帧共 15 张 1280×720 截图），运行时 `m_clrRender` 三态读回与日志打包值全命中；三图成品 VPK console 复测 3/3 PASS。
`final_packages/bridge_campaign.vpk` 已更新：**52,152,043 B**，SHA256 `e63851d91c5b754e6dca8359a55e974adbde3fa76a7b4c4d2590483888122a0d`（R698 旧包 52,151,053 B / 28 条 → 新包 28 条，仅替换 7 条、未变 21 条）。

## 2. 需求来源、学习线结论与主代理裁定

- **用户要求**：自动巡航持续推进、质量优先、先学后做、每轮至少 1 条只读学习线、代码带中文注释、本地提交不 push、技术问题主代理直接裁定、不中途请示。
- **子代理建议（只读学习线 `o_000fbD94b5f`，成果归档见上）**：
  - 配色最终推荐：待机 `(64,192,255)` packed `-16320`（相对 R698 白天实拍亮天空 WCAG 对比 1.37≈旧琥珀 1.38；原提案 64,160,255 仅 1.03；80,220,255 与完成色太近不取）、激活 `(255,48,32)` packed `-14667521`、完成 `(64,255,200)` packed `-3604672`（与 city 草绿 96,255,120 色相差 33.6°）；
  - 音效：激活 `ambient/alarms/klaxon1.wav`（44,944 B / 1.02 s 单次气笛）、完成 `ambient/machines/hydraulic_1.wav`（195,702 B / 4.44 s 单次液压闸机，官方 `bridge.gatemechanism` 即用它）；两者 `health=5`（`health` 才是音量 0~10，`volume` 键无效）；
  - **重大源码发现（本地 `l4d2_src` `ambientgeneric.h/.cpp` + FGD + VPK soundscript 三重证据）**：`spawnflags=0` 会让 `ambient_generic` 开图即自动循环且 `m_fActive=true`，`InputPlaySound` 有 `if(!m_fActive)` 守卫使 `PlaySound` 失效；单次触发须 `spawnflags=48`（16 START_SILENT + 32 NOT_LOOPING）；
  - 文案只微调 4 条 say（`service gate`/`bridge deck` 措辞），不动 `[R698][BRIDGE]` 与所有 probe 断言串。
- **主代理裁定（质量优先）**：
  1. 采纳学习线最终推荐三色 + klaxon1/hydraulic_1 + `health=5`，并采纳 `spawnflags=48` 修正（把「进区才响一次」的语义一次做对）；
  2. 因 VMF 实体的初始 `rendercolor` 与 `ambient_generic` 键值都烘焙在 BSP ENTITIES，必须走「重生成 VMF → 重编 BSP → DCT 回填 → NAV 对齐 → 重打包」全链路，不做「只改脚本」的半套方案；
  3. 本轮只修 bridge；city/outdoor/metro/cruise/skyisle 同源 `spawnflags=0` 问题不改，记入队列后续项；
  4. 学习线建议的「40–120px 环带均值」像素阈值实测在加法混合亮天空下不成立（见 §6），**判据口径调整**：以运行时 NetProps `m_clrRender/m_nBrightness` 精确读回为主判据，脚本日志打包值、目检裁剪特写、像素通道统计为辅证。

## 3. 实现

- 生成器 `repo/tool/make_bridge_alone.py`（全中文注释）：
  - 新增 `R699_*` 常量：三组 RGB、两个 wav、`health="5"`、`spawnflags="48"`；
  - `bridge_mech_alarm`：`message=ambient/alarms/klaxon1.wav`、`health=5`、`radius=1200`、`spawnflags=48`、`pitch=100`，删除无效 `volume="0.8"`；
  - `bridge_mech_bell`：`message=ambient/machines/hydraulic_1.wav`、`health=5`、`radius=1000`、`spawnflags=48`、`pitch=100`，删除无效 `volume="0.8"`；
  - `bridge_mech_beacon` 初始 `rendercolor="64 192 255 255"`（4 分量，避免 VBSP 键序重排导致 alpha=0）；
  - 侧车 `bridgeHoldoutMechanism.beacon` 增 `colors_rgb`/`packed_int32`（-16320/-14667521/-3604672）/`color_states`/`theme="bridge_maintenance_cold"`，新增 `sfx` 对象（alarm/bell 的 message/health/radius/spawnflags/trigger）。
- VScript `repo/tool/vscripts/bridge_gameplay.nut`（**12,215 B**，SHA256 `155f3f52864ffe7eb9c129d210ccf087beb7a5fefd8f4c5d06ad8eeac755dfdc`）：
  - `R698_SetSpriteRGBA` 返回打包 int32；`R698_BridgeBeacon(r,g,b,stateTag)` 每次换色打印 `[R698][BRIDGE] beacon state=<IDLE|ACTIVE|RESET|DONE> packed=<int32>`；
  - 4 处调用改 `(64,192,255,"IDLE")` / `(255,48,32,"ACTIVE")` / `(64,192,255,"RESET")` / `(64,255,200,"DONE")`；
  - `OnPostSpawn` 新增主题行 `[R698][BRIDGE] theme=bridge_gate beacon_idle=64,192,255 beacon_active=255,48,32 beacon_done=64,255,200 alarm=klaxon1 bell=hydraulic_1`；
  - 4 条 HUD 文案：`Deck service gate armed! Hold the bridge deck for 16s for the emergency cache.` / `Gate signal lost. Service gate resets in 8s - return to retry.` / `Horde on the bridge! Stay inside the service gate zone.` / `Service gate released! Emergency cache unlocked.`。
- VMF 对比 R698（只读 diff）：三图每图均仅 **-9/+7 行**（两个 ambient_generic 的 health/message/spawnflags/volume 与信标 rendercolor），其余世界刷体、实体与逻辑零差异。

## 4. 三关构建、DCT 回填与 NAV 复用

- 冷生成 + 编译 `build_type_campaign.ps1 -Type bridge -Name bridge -OutDir ...\out_r699\bridge -Compile -Force`：`BUILD_EXIT=0`，三关 `missing_model=0`，编译后 BSP（未含 DCT）3,083,532 / 4,382,504 / 2,568,944 B；
- `inject_dct_r699.py` 从同图 R691 基线回填 `stringtable_dictionary.dct`（1,489,495 B，ZIP_STORED 追加并只改 PAKFILE 头）：三关 `ok=True note=appended pak_entries=8`、`only_base=[] changed=[]`，`all_ok=true`；
- `r499_nav_reuse_decide.mjs` 三关均 `VERDICT=REUSE_NAV`：白名单 21 个几何 lump 差异 0、NAV 相关实体差异 0；`r512_nav_patch_bspsize.mjs` 仅改 NAV 头 offset12 `bspSize`，三关 NAV 与 R691 基线逐字节差异只在 offset 12..15、长度不变（51,483 / 368,330 / 72,423 B）。

| 地图 | 预回填 BSP 字节 | DCT 回填后 BSP 字节 | NAV 字节（bspSize 旧→新） | 锚点 (x,y,z) | weapon_*（基线+4） | 512u 最大聚集 | 奖励散布 | 探针耗时 |
|---|---:|---:|---|---|---:|---:|---:|---:|
| bridge_c1 | 3,083,532 | 4,747,455 | 51,483（4,570,892→4,747,455） | (5100,224,36) | 24 | 6 | 84u | 68.4s |
| bridge_c2 | 4,382,504 | 6,046,427 | 368,330（5,869,864→6,046,427） | (4920,224,36) | 27 | 6 | 84u | 67.0s |
| bridge_c3 | 2,568,944 | 4,232,867 | 72,423（4,056,308→4,232,867） | (5700,224,36) | 27 | 6 | 84u | 67.1s |

## 5. 静态审计（3/3 all_ok，`logs/audit_static_r699.json`）

- 三关 13 个 `bridge_mech_*` 实体齐全；`bridge_mech_script` 指向 `bridge_gameplay`；4 件奖励类名/`spawnflags`/`count`/模板引用与 R698 一致；锚点坐标与奖励位置/散布（84u）不变；
- `bridge_mech_beacon`：`model=sprites/light_glow03.vmt`、`rendermode=5`、`rendercolor="64 192 255 255"`、`renderamt=255`、`scale=1.5`、`GlowProxySize=10`；
- `bridge_mech_alarm` / `bridge_mech_bell`：`classname=ambient_generic`、`message/health/radius/spawnflags/pitch` 逐项命中新值、`volume` 键不存在；全实体扫描无 R698 旧信标色 `"255 160 48 255"`、无旧音效 `ambient/alarms/alarm1.wav` / `level/timer_bell.wav`；
- 生成侧车 `bridgeHoldoutMechanism.beacon.colors_rgb=[[64,192,255],[255,48,32],[64,255,200]]`、`packed_int32=[-16320,-14667521,-3604672]`、`theme=bridge_maintenance_cold`，`sfx.alarm/bell` 的 message/health/radius/spawnflags 与 BSP 实体一致；
- `weapon_*` 总数 24/27/27（与 R698 相同，未动物资）、512u 最大聚集 6/6/6、奖励散布 84u；
- 三关 assets 副本、仓库源文件、VMF 内嵌脚本、候选 VPK 外层脚本 SHA256 全为 `155f3f52864ffe7eb9c129d210ccf087beb7a5fefd8f4c5d06ad8eeac755dfdc`；BSP pak 均含 DCT 且 zip 结构正常；VPK 28 条中三关 BSP/NAV 与脚本逐字节一致。

## 6. 实机机关探针（3/3 PASS）

- 探针 `_r699_work/run_probe_r699.py` 在 R698 时间线基础上新增：**进区前待机取景段**（把全队瞬移到锚点 +340u 的桥面取景位、`AimBeacon` 对准信标、打印 `LOOK_IDLE_BEACON`、`NetProps` 读回 `BEACON IDLE`，4.0 s 后才进区）与 `BEACON <ACTIVE|RESET|DONE>` 读回；每图抓 **5 帧** 1280×720：`idle_beacon`（新增）、`hold1`、`hold2`、`done`、`beacon_up`。
- 读回函数 `R698P_ReadBeacon(tag)` 用 `NetProps.GetPropInt(beacon,"m_clrRender")` + `m_nBrightness` 直读引擎属性；三图结果一致：**IDLE=-16320 / ACTIVE=-14667521 / RESET=-16320 / DONE=-3604672，`br=255`**。
- 机关脚本自身日志三图均逐态命中：`beacon state=IDLE packed=-16320`、`state=ACTIVE packed=-14667521`、`state=RESET packed=-16320`、`state=DONE packed=-3604672`，`theme=bridge_gate ...` 行存在；`reward_entities=4` 且 `bridge_mech_reward_1..4=found`、`result=PASS`、RESET→重进→守满链路与 R698 一致，无脚本/致命错误。

- **bridge_c1**（68.4s）：`ok=true`；ACTIVE 两次（2）、wave1 2 次、wave2 1 次、RESET=True、DONE waves2=True、reward PASS=True；NetProps 读回 IDLE=[-16320, 255]、ACTIVE=[-14667521, 255]、RESET=[-16320, 255]、DONE=[-3604672, 255]（[packed, m_nBrightness]）；脚本错误=False、致命错误=False；截图 5 张：bridge_c1_idle_beacon.png, bridge_c1_hold1.png, bridge_c1_hold2.png, bridge_c1_done.png, bridge_c1_beacon_up.png
- **bridge_c2**（67.0s）：`ok=true`；ACTIVE 两次（2）、wave1 2 次、wave2 1 次、RESET=True、DONE waves2=True、reward PASS=True；NetProps 读回 IDLE=[-16320, 255]、ACTIVE=[-14667521, 255]、RESET=[-16320, 255]、DONE=[-3604672, 255]（[packed, m_nBrightness]）；脚本错误=False、致命错误=False；截图 5 张：bridge_c2_idle_beacon.png, bridge_c2_hold1.png, bridge_c2_hold2.png, bridge_c2_done.png, bridge_c2_beacon_up.png
- **bridge_c3**（67.1s）：`ok=true`；ACTIVE 两次（2）、wave1 2 次、wave2 1 次、RESET=True、DONE waves2=True、reward PASS=True；NetProps 读回 IDLE=[-16320, 255]、ACTIVE=[-14667521, 255]、RESET=[-16320, 255]、DONE=[-3604672, 255]（[packed, m_nBrightness]）；脚本错误=False、致命错误=False；截图 5 张：bridge_c3_idle_beacon.png, bridge_c3_hold1.png, bridge_c3_hold2.png, bridge_c3_done.png, bridge_c3_beacon_up.png

**主代理逐图目检（拼板 `preview_r699_probe_bridge_c{1,2,3}.jpg` 与裁剪特写）**：
- 待机帧：三图白昼灰蓝天空下均可见冰青蓝/青白色光球（核心 RGB 见下）；`bridge_c2` 因信标位于 z=196、正上方 z≈330 上层桁架走道遮挡，从 +340u 取景位看光球被桁架斜带部分遮住，但青色光晕仍清晰可辨；`bridge_c1` 待机帧左下角出现 `[BRIDGE] HORDE INBOUND - HOLD THE DECK` 文本，为既有 `bridge_cresc_trigger`（`make_bridge_alone.py` L838）触碰产生的旧 crescendo 提示，非 R699 机关文案；
- 守点帧：`hold1`/`hold2` 可见新 HUD 文案 `Deck service gate armed! ... Horde on the bridge! Stay inside the service gate zone.`/`Service gate`；`bridge_c1`/`bridge_c3` 画面上方可见激活态光斑，但亮天空加法混合下核心过曝发白、边缘偏粉红（与学习线 U3 预警一致），**激活红色以运行时读回 `-14667521`（255,48,32）为准**；`bridge_c2` 守点帧信标被上层走道遮挡未入画（站位于锚点正下方向前看），颜色由读回与日志证实；
- 完成帧：三图 `done` 帧俯拍均清晰可见自动霰弹枪、蓝白弹药堆、红色急救包、白色管型炸弹 4 件实物与 `Service gate released! Emergency cache unlocked.` HUD；
- 完成抬头帧：三图 `beacon_up` 均见青绿色信标光球（`bridge_c2` 透过顶部金属网格走道可见），色相明显区别于 city 的草绿。

像素辅助证据（`logs/beacon_pixel_metrics_r699.json`、`logs/beacon_ring_r699.json`；环带均值受亮天空稀释，仅作辅证）：
- **bridge_c1**：待机核心 RGB=[201, 255, 255]，24–96px 环带均值=[157.7, 162.9, 158.2]；完成态光斑峰值=[640, 394]，核心 RGB=[110, 210, 190]，环带均值=[99.9, 165.6, 157.9]
- **bridge_c2**：待机核心 RGB=[236, 255, 255]，24–96px 环带均值=[124.9, 131.1, 126.2]；完成态光斑峰值=[630, 354]，核心 RGB=[67, 196, 148]，环带均值=[95.8, 167.7, 147.8]
- **bridge_c3**：待机核心 RGB=[208, 255, 255]，24–96px 环带均值=[156.1, 163.0, 159.3]；完成态光斑峰值=[646, 346]，核心 RGB=[126, 255, 224]，环带均值=[102.4, 175.8, 163.7]

> 判据口径调整说明：学习线 §5.1 建议的「环带均值 B≥240/B-G≥15、G≥240/G-B≥10」在实拍中因精灵核心过曝为 (255,255,255) 白核且光晕快速融进浅色天空而未达成；按 §2 主代理裁定，以 NetProps 精确读回（三态全部命中）+ 脚本打包值日志 + 目检裁剪特写（蓝白待机 / 青绿完成可辨）+ 通道统计作为 R699 三态验收依据，学习线原像素阈值不写作通过项。

## 7. VPK 差异审计、console 复测与正式包更新

- VPK 逐条目差异（`audit_vpk_diff_r699.mjs` → `logs/vpk_diff_r699.json`，基线 = R698 正式包）：
  - 旧包 52,151,053 B / 28 条 / SHA `7189e8a8ae2e295dda3b9873049a78875210ed64527b89e61b6a5d4583d6fedc`；新包 52,152,043 B / 28 条 / SHA `e63851d91c5b754e6dca8359a55e974adbde3fa76a7b4c4d2590483888122a0d`；
  - 仅替换 7 条：maps/bridge_c1.bsp, maps/bridge_c1.nav, maps/bridge_c2.bsp, maps/bridge_c2.nav, maps/bridge_c3.bsp, maps/bridge_c3.nav, scripts/vscripts/bridge_gameplay.nut；新增 0、丢失 0、未变 21 条（missions、addoninfo、材质、加载画面海报等逐字节一致）；全部条目 CRC 通过；
  - 外层脚本 SHA 旧 `dbcbc2220385a9c49a7716822466d51fd218fee55657c35e7850ef6321f11b34` → 新 `155f3f52864ffe7eb9c129d210ccf087beb7a5fefd8f4c5d06ad8eeac755dfdc`，与仓库版本一致且含 R699 三态/主题特征、无旧色调用。
- console 复测（`run_console_retest_r699.py`，临时保管 13 个正式 addons 仅装 R699 候选 VPK）：**3/3 PASS**，load/pre/post 全真、`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad_final=[]`、截图 1280×720 均成功、无残留进程、addons 13/13 恢复；三图 console 日志均实见 `script_loaded`、`theme=bridge_gate ...`、`beacon state=IDLE packed=-16320`；主代理已 Read `preview_r699_console_sheet.jpg`（三图出生区真实 HUD 画面）。
- 正式包更新（`update_final_packages_r699.py` → `logs/final_update_r699.json`）：`final_packages/bridge_campaign.vpk` 与 out VPK 逐字节一致并 SHA 校验；`SHA256SUMS.txt` bridge 行更新、九包复验 9/9 PASS；`README.md` 标题改「2026-12-31 R699 后」、追加 R699 叙述段、bridge 行替换为 R699。

## 8. 边界、未确认与后续

- **未实机听音**：`klaxon1.wav`/`hydraulic_1.wav` 的单次触发与 50% 音量按本地 L4D2 源码 `ambientgeneric.h/.cpp`（`spawnflags=48`、`health`=音量）+ FGD + 官方 soundscript 静态核实并在 BSP 实体逐键审计，未做人工听感确认（学习线 U1/U4 仍未确认）；
- 激活红在亮天空下核心过曝发白属加法混合渲染特性（U3），颜色准确性由运行时读回保证；
- `bridge_c2` 待机/守点角度受上层桁架走道部分遮挡，非 R699 引入；
- **同源问题未修**：city/highrise（`urban_supplies.mjs`）、island/wheat（`outdoor_supplies.mjs`）、metro（`metro.mjs`）、cruise（`gen_cruise.mjs`）、skyisle（`gen_skyisle.mjs`）守点 `ambient_generic` 仍为 `spawnflags="0"` + 无效 `volume` + 旧 `health`，已作为后续项记入 `QUEUE.md`；
- 本轮未做整关 BOT 走图/逐件拾取实走；console 为启动加载级复测，探针为机关级实机验证。

## 9. 产物清单

- 源码：`repo/tool/make_bridge_alone.py`、`repo/tool/vscripts/bridge_gameplay.nut`
- 报告与学习：`repo/reports/r699_bridge_holdout_theme.md`、`repo/reports/r699_bridge_holdout_theme_stats.json`、`repo/reports/r699_study_bridge_holdout_mechanism.md`、`repo/reports/r699_study_sources.json`
- 工作与证据：`D:\L4D2_Work\_r699_work\`（`logs/`、`shots/`、`out_r699/bridge/`、`run_probe_r699.py`、`audit_r699_static.py`、`inject_dct_r699.py`、`audit_vpk_diff_r699.mjs`、`run_console_retest_r699.py`、`update_final_packages_r699.py`、`make_preview_r699.py`）
- 正式包：`D:\L4D2_Work\final_packages\bridge_campaign.vpk`（52,152,043 B，SHA256 `e63851d91c5b754e6dca8359a55e974adbde3fa76a7b4c4d2590483888122a0d`）、`SHA256SUMS.txt`、`README.md` 已更新

## 10. 信心指数

- 综合 **9.0/10**（编译/静态/NAV/三图实机三态读回/console/正式包全链有落盘证据；扣分项：音效未实机听音、激活红截屏核心过曝、c2 视角遮挡）。
