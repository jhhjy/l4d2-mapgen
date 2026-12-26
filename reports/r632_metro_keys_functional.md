# R632 metro c2/c3 真锁钥门功能实测（补 R629/R630 披露缺口）

- 时间：2026-12-26 10:15–10:20（Asia/Shanghai）
- 轮次目标：Q1–Q6 已全部 DONE 后，按“质量优先、证据可查”原则，用最终交付包补做 metro **c2/c3** 两组真锁钥门的实机功能复核，关闭 R629/R630 遗留的“c2/c3 仅由同源生成器/探针/实拍覆盖、未逐键实机”缺口。
- 性质：只读证据复核；**不改**生成器、门禁/探针阈值、最终 BSP/NAV 或最终 VPK；不新增编译、不改地图内容。
- 主代理裁定：本轮不改产物，只把“缺实机验证”补齐为可复核事实；c2/c3 通过后 metro 三图真锁钥均具备实机功能证据。

## 1. 被测对象（严格使用 R631 最终交付件）

| 对象 | 路径 / 值 | 大小 | SHA256 |
|---|---|---|---|
| 最终交付 VPK | `D:\L4D2_Work\_r631_pack\metro\metro_r631_campaign.vpk` | 109,220,468 B | `6D245EE027989B1E978F0B976D41BF751E81CB291162FB4D97476AD2B298901B` |
| c2 最终 BSP | `...\metro_r631_campaign\maps\metro_c2.bsp` | 16,274,364 B | `69455551594A40B140B6B7B8B2AC736142FDA37DEAAFF58BCFBDB6CCB18D2C70` |
| c2 最终 NAV | `...\metro_r631_campaign\maps\metro_c2.nav` | 1,280,257 B | `3D1839B88E68E7C46A2D792D42B973539E6D6FA00B121FAE60F730B81C7682B9` |
| c3 最终 BSP | `...\metro_r631_campaign\maps\metro_c3.bsp` | 16,340,472 B | `A4AC9737B73AB84D3A9608418077DDC1BD47E99E36A173E0D1CC82252AC9D631` |
| c3 最终 NAV | `...\metro_r631_campaign\maps\metro_c3.nav` | 1,550,536 B | `EFD0407C8C550FAA6637646F3B53FDC6C182120F70B21D1F686072EF54062506` |

- 方法：把上述最终 BSP/NAV 原样复制为临时测试地图 `sgmb_r632func_c2` / `sgmb_r632func_c3`，把最终 VPK 临时挂载为 `addons\metro_r632_test.vpk`（同时覆盖映射、材质、模型与 VScript），保证实测对象就是 R631 交付内容；测试地图与 addon 不为交付件，收尾全部移入 `_r632_work\logs\func_key_cN\archive\`。
- 门禁前检查：两图启动前均确认 `console.log` 无 `FATAL` / `Executing command failed` / `Error reading map` / `Unable to load map` / `Host_Error`。
- 键位坐标：`_r632_work\gen_r632_cfg.py` 直接读取 `metro_c2.vmf` / `metro_c3.vmf` 中 `metro_keytrig_alley`、`metro_keytrig_control`、`metro_keydoor_alley`、`metro_keydoor_control` 的刷子包围盒生成瞬移机位；门机位偏移沿用 R629 c1 实测通过的 85u/80.44u 关系。瞬移仅用于功能测试（连接/触发验证），不用于正式实拍。
- 启动参数：`-console -condebug -novid +sv_cheats 1 +cl_showpos 1 +r_drawviewmodel 0 +exec r632_key_test +map <测试图>`；**未调用游戏内 screenshot**，22 张截图全部由桌面 `CopyFromScreen` 输出 JPG，Steam 截图目录无新增污染。
- 证据汇总 JSON：`repo\reports\r632_metro_keys_functional_stats.json`（含每条 SHA256、console 计数、22 张截图尺寸、门区像素差指标）。

## 2. c2 实测结果（READY 18.7s，`FG_READY=True`）

- 原始日志：`D:\L4D2_Work\_r632_work\logs\func_key_c2\func_key_progress.log`；收尾归档 console：`logs\func_key_c2\archive\console_after.log`（1,921 行）。
- 侧巷锁门（第一组，北废车厢琥珀卡）：
  1. `k00_alley_door_closed.jpg`：门全关，卷帘门片完整遮挡门洞；
  2. `+use` 后 `k01_alley_after_locked_use.jpg` 仍全关，未解锁；
  3. 传送到 `metro_keytrig_alley` 真实触发区后 console 出现 `METRO_KEY_ALLEY_USED`（计数 **1**）；
  4. `k04_alley_door_open.jpg` 门沿墙滑开，门洞通向站厅（可见出口/站台指示牌与地砖）。
- 监控室锁门（第二组，南废车厢青卡）：
  1. `k05_control_door_closed.jpg`：门全关；
  2. `+use` 后 `k06_control_after_locked_use.jpg` 仍全关，未解锁；
  3. 传送到 `metro_keytrig_control` 真实触发区后 console 出现 `METRO_KEY_CONTROL_USED`（计数 **1**）；
  4. `k09_control_door_open.jpg` 门滑开，可见监控室内白砖墙、控制台基座与墙面；`k10_control_room_inside.jpg` 进室内看到控制台桌面与双显示器/键盘，确认可进入。
- console 致命类错误：`FATAL=0`、`Executing command failed=0`、`Error reading map=0`、`Unable to load map=0`、`Host_Error=0`。
- 像素辅助指标（中心门区 `x560..1440,y120..920`，避开 HUD）：
  - 侧巷：关 vs 锁门 `+use` 后 mean_abs_diff=**3.499**、>32 显著变化像素 **0.000%**；关 vs 开门后 mean_abs_diff=**72.458**、>32 占 **65.276%**。
  - 监控室：关 vs 锁门 `+use` 后 mean_abs_diff=**4.990**、>32 显著变化像素 **0.000%**；关 vs 开门后 mean_abs_diff=**84.486**、>32 占 **73.162%**。
  - 结论：锁门 `+use` 前后门体无结构变化（仅轻微曝光/动态噪声），触发卡片后门体出现大范围真实位移。

## 3. c3 实测结果（READY 16.5s，`FG_READY=True`）

- 原始日志：`D:\L4D2_Work\_r632_work\logs\func_key_c3\func_key_progress.log`；收尾归档 console：`logs\func_key_c3\archive\console_after.log`（1,061 行）。
- 侧巷锁门（第一组，北废车厢琥珀卡）：
  1. `k00_alley_door_closed.jpg` 全关；`k01_alley_after_locked_use.jpg` 在 `+use` 后仍全关；
  2. 传送到 `metro_keytrig_alley` 后 console `METRO_KEY_ALLEY_USED` 计数 **1**；
  3. `k04_alley_door_open.jpg` 门滑开，露出站厅/站台指示牌与地面。
- 监控室锁门（第二组，南废车厢青卡）：
  1. `k05_control_door_closed.jpg` 全关；`k06_control_after_locked_use.jpg` 在 `+use` 后仍全关；
  2. 传送到 `metro_keytrig_control` 后 console `METRO_KEY_CONTROL_USED` 计数 **1**；
  3. `k09_control_door_open.jpg` 门滑开，可见室内灰砖墙与控制台；`k10_control_room_inside.jpg` 进入监控室可见控制台桌面与显示器，确认可进入。
- console 致命类错误：`FATAL=0`、`Executing command failed=0`、`Error reading map=0`、`Unable to load map=0`、`Host_Error=0`。
- 像素辅助指标（同门区）：
  - 侧巷：关 vs 锁门 `+use` 后 mean_abs_diff=**2.354**、>32 显著变化像素 **0.000%**；关 vs 开门后 mean_abs_diff=**63.078**、>32 占 **60.328%**。
  - 监控室：关 vs 锁门 `+use` 后 mean_abs_diff=**9.924**、>32 显著变化像素 **0.000%**；关 vs 开门后 mean_abs_diff=**79.793**、>32 占 **74.705%**。
  - 结论：同 c2，锁门 `+use` 不位移，触发卡片后门体真实滑开。

## 4. 目检与验收对账

- 主代理已逐张 `Read` 目检 **22/22** 张功能截图：c2 `k00..k10` 11 张、c3 `k00..k10` 11 张。关键画面为：锁门全关 → `+use` 后仍全关 → 卡片触发区状态 → 门开露出站厅/监控室内景。
- 验收项对账：
  1. 使用 R631 最终 VPK 与最终 BSP/NAV 实测：**是**（上表 SHA256 与 R631 打包完全一致）；
  2. c2、c3 两组锁门初始 `+use` 无效：**是**（目检全关 + >32 像素变化 0%）；
  3. c2、c3 琥珀/青卡真实 `OnStartTouch` → relay 回显：**是**（各图 `ALLEY`/`CONTROL` 均命中各 1 次）；
  4. 门真实滑开、监控室可进入：**是**（目检门开内景 + `k10` 室内控制台视角）；
  5. 无游戏内截图污染、无进程/夹具残留：**是**（Steam 截图未调用；`left4dead2`/`vbsp`/`vvis`/`vrad` 进程 0；`maps\sgmb_r632*`、`addons\metro_r632*`、`cfg\r632_key_test.cfg` 均已移入归档并确认为不存在）。
- 未重跑 gate/probe：本轮不改 BSP/NAV/VPK/阈值，R631 的正式 gate/probe 结果保持有效；本轮只补 R629/R630 的实机功能证据缺口。

## 5. 证据路径

- 功能实测运行脚本：`D:\L4D2_Work\_r632_work\run_func_key_r632.ps1`（全中文注释；桌面抓屏，不调游戏内 screenshot）
- 键位生成脚本与配置：`D:\L4D2_Work\_r632_work\gen_r632_cfg.py`、`r632_key_test_c2.cfg`、`r632_key_test_c3.cfg`
- 截图、进度日志、归档 console/夹具：`D:\L4D2_Work\_r632_work\logs\func_key_c2\`、`...\func_key_c3\`
- 统计与机器可读指标：`D:\L4D2_Work\repo\reports\r632_metro_keys_functional_stats.json`
- 本轮统计汇总脚本：`D:\L4D2_Work\_r632_work\make_evidence_r632.py`

## 6. 遗留与后续

- 本轮关闭：metro c2/c3 真锁钥未实机测试的披露缺口；至此 metro c1（R629 实测）+ c2/c3（R632 实测）三图真锁钥门均有实机证据。
- 仍需如实保留：R618 田类改造/海岛灯塔计划为 pending 挂账（此前工作分散在 R619-M3、R623 等，未做单独收口）；R631 已披露的 c2 `D2_09_前` 为 216 最弱帧（官方 mean 40.82，已过阈值不阻塞）。本轮不自动关闭 R618。

## 7. 信心指数

**信心指数：9.8/10**。两图均以 R631 最终交付件实机运行，四组 `+use`/触发/开门/室内目检与 console 回显、像素统计相互印证；未验证的仅是不在本轮范围内的非真锁钥细节。