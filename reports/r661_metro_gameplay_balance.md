# R661：metro 三关可玩性机关、风险回报与物资平衡精修

- 日期：2026-12-28（本机 Windows 环境；工程、临时目录与重型产物均在 D 盘）
- 范围：`metro_c1` / `metro_c2` / `metro_c3` 三关（规则学习与基线审计 → 源码落地 → 冷生成/编译 → 严格审计/几何探针/结构回归 → NAV 重建与对齐 → VPK 打包与逐条校验 → 机关三场景实机自动化测试 → 三关启动级复测 → 30 张正式实拍 → 报告与本地提交）
- 交付状态：**R661 全部验收通过，仅本地提交，不 push GitHub**；用户已授权质量优先、技术问题由主代理直接裁定。
- 需求来源：用户 2026-12-27 对 L4D2 精修的批评——机关太少、可玩性低、平衡没到位、武器只是摆在地上、现代建筑结构学习不够。R661 在 R660 结构底盘之上专攻**玩法层**：补齐可重试守点机关、伤害风险支路、探索奖励与确定性物资平衡。

## 1. 结论摘要

1. **规则与基线先行**：整理 8 组外部可查来源（S1–S8）并形成 `R661-01`~`R661-10` 十条中文规则，完整映射见 `reports/r661_metro_gameplay_rules_sources.md`（9,626 B，SHA256 `aac68f5501d4f1e0ea78a5389c9738bbd69e6af6a437b1d3d94671405a0d6fee`）。基线来自 `_r661_work\logs\gameplay_audit_r660_baseline.json` 对 R660 构建 VMF 的解析。
2. **新增真实可玩的守点机关**：新增全中文注释 VScript `tool/vscripts/metro_gameplay.nut`（266 行，9,076 B，SHA256 `97132736ecd0a86988b09ddb6cf2c15472b7465233c83229a875c69155aa5987`），在每张图枢纽 B2 实现「应急供电闸」：踏入供电区激活、守 16 秒、两波 `ForcePanicEvent`、完成 `ForceSpawn` 四件奖励、阶段三色信标、离开 6 秒复位并支持冷却后无限重试。
3. **风险回报支路落地**：B1 控制室（青卡探索奖励：猎枪+弹药+止痛药）、B1 毒气检修巷（`trigger_hurt` 化学伤害 4/0.5s、可绕行的生命换火力支路：自动霰弹+弹药+肾上腺素）、B2 守点（守波换四件奖励），三处与主路保底互不冲突。
4. **物资全部确定性**：三图各 **23 个补给实体**（开图可见 19 + 守点奖励模板 4），`weapon_item_spawn` 通用随机点 **0**，非 Must Exist 生成器 **0**；每图枪 7（T2=4，全真实 `weapon_*` 实体）、弹药 6、急救包 4、治疗合计 7、投掷物 3；512u 最大聚集 6，出生 600u 占比 0.174。严格审计三图 `passed=true`、`strict_errors=[]`。来源：`_r661_work\logs\gameplay_audit_r661.json`。
5. **三张图冷生成与串行编译通过**：`node --check` 退出 0；编译 exit=0，BSP 分别 **15,156,584 / 15,615,148 / 15,620,136 B**，耗时 **111.5 / 120.6 / 115.6 s**。来源：`_r661_work\logs\compile_all_summary.txt`、`_r661_work\logs\stage_packages_r661.json`。
6. **静态几何探针与结构回归通过**：`r661_metro_gameplay_probe.py` `passed=true,totalErrors=0`，三图文物支撑/净空/阻挡/毒气体积穿实体错误全部 0；R660 结构回归 `passed=true,totalErrors=0`，三图主梁/柱帽仍为 31/35、33/33、32/35，最小梁底 124u、柱帽底 102u。来源：`_r661_work\logs\gameplay_geo_probe_r661.json`、`_r661_work\logs\r661_structure_probe.json`。
7. **NAV 重建与对齐通过**：三图 raw NAV 经裁剪孤岛并只同步 BSP 头大小字段后，均为 **1 个连通分量、主分量 100%、outside=0、坏连接 0、hiding spot dangling 0、encounter 坏端点 0**，BSP 头差值 211/210/216→0。继承自 R660 的安全屋地板 24u 落差孤岛已单列为 `inherited_r660_gap` 转 R662，其余玩法关键点三图全部在主连通块。来源：`_r661_work\logs\nav_finish_r661.json`、`_r661_work\logs\nav_coverage_r661.json`。
8. **成品 VPK 通过逐条校验**：`metro_campaign.vpk` **108,212,070 B**，SHA256 `c744ddd10598b5c04e9c210579bda1d045d7bf852331dcb9678c04ad76c9df3d`，**84 条目全部 CRC 通过**；相对 R660 旧包 77 条不变、6 条变化（3 BSP+3 NAV）、新增 1 条 `scripts/vscripts/metro_gameplay.nut`、无缺失；VScript 在仓库/三图 staging/VPK 内逐字节同哈希，三图 BSP/NAV 与 staging 逐字节一致，mission 含三图。来源：`_r661_work\logs\verify_vpk_r661.json`。
9. **机关实机自动化测试三场景全部通过**：三场景 `pass=true`，合计 66/66 项检查全过，奖励实体均实测落地 4 件，波次感染数实测 >0，待机琥珀/激活红/完成绿三色与复位重试链路实测成立；9 张机关实拍已保存并目检拼板；`addons_restored=13`、`residual_process=[]`。来源：`_r661_work\mech_tests\mech_tests_latest.json`、`_r661_work\preview\r661_mech_contact_sheet.jpg`。
10. **三关启动级复测与正式 30 张实拍全部通过**：console 复测 `all_pass=true`，三关均 `script_loaded=true`、`Missing Hiding Spot=0`、`Corrupt navigation=0`、致命告警 0；三图各 10 机位共 30 张 2560×1440 PNG 机内门禁 **30/30 ok**、黑屏/过曝/抢前台全 0，拼板已逐张 Read 目检。来源：`_r661_work\logs\console_retest_r661.json`、`_r661_work\logs\shot_metrics_r661.json`、`_r661_work\preview\r661_metro_c{1,2,3}_sheet.jpg`。

## 2. 学到了什么：规则、来源与本轮裁定

完整来源 URL 与逐条映射见 `reports/r661_metro_gameplay_rules_sources.md`；以下为落地摘要（**主代理按质量优先裁定，不逐项请示**）：

| 编号 | 规则核心 | 来源依据 | 本轮落地 |
|---|---|---|---|
| R661-01 | 主路径先保底，再谈风险回报 | S6、S8 | 主路（起点→两隧道拐角→枢纽→终点）不依赖钥匙/机关/支路，无新增阻挡几何 |
| R661-02 | 地铁物资全确定性，不走导演随机池 | S1–S4 | 清空全部 `weapon_item_spawn`；补给均为 Must Exist(2)+`count=1`；关键枪用真实 `weapon_*` 实体 |
| R661-03 | 每图固定 23 个补给实体并按角色分配 | S1、S8 | 枪 7 / 弹药 6 / 急救包 4 / 止痛药或肾上腺素 3 / 投掷物 3（管雷 2+燃烧瓶 1） |
| R661-04 | 主路径二级升级不能被概率吞掉 | S1、S2 与官方二级武器主路保底惯例 | 后段隧道拐角必有 `weapon_rifle_desert`+弹药，跳过钥匙房与机关也能从 T1 升 T2 |
| R661-05 | 防软锁四节点保底 | S6、S8 | 起点 4 件、前拐角 2 件、后拐角 2 件、终点门外 2 件，共 10 件主路保底 |
| R661-06 | 风险回报 A：B2 应急供电闸守点 | S2、S6、S8 | 供电区 240×220u，守 16s，第 1/8s 各一发尸潮，完成发 4 件奖励，离开 6s 复位、8s 冷却、可无限重试，奖励只发一次 |
| R661-07 | 风险回报 B：B1 毒气检修巷 | S2、S7、S8 | 固定 `damage=4`/0.5s、`damagetype=1048576` CHEMICAL、`nodmgforce=1`；危险带约 240u，横穿约 8–16 HP；奖励自动霰弹+弹药+肾上腺素；西口可零伤害绕行 |
| R661-08 | 钥匙房是探索奖励，不是通关门槛 | S6、S8 | 控制室（青卡）与侧巷门（琥珀卡）永不反锁；主路绕开两门仍可通关 |
| R661-09 | 机关可读、可验证、可失败重来 | S6、R656 经验 | 三色信标 `rendermode=5/renderamt=255` + NetProps 直写；侧巷琥珀警戒带与警示灯；日志前缀 `[R661][METRO]`，完成 0.8s 后实体统计 ≥4 判 PASS |
| R661-10 | 平衡验收红线 | R655/R660 基线与设计预算 | 23 补给、随机 0、枪 7（T2=4）、弹药 6、急救包 4、治疗 7、投掷 3、512u 聚集 ≤6、出生 600u 占比 ≤0.25，三关一致 |

**基线到 R661 的物资对比（三图 `c1/c2/c3`）**

| 指标 | R660 基线实测 | R661 最终实测 | 来源 |
|---|---|---|---|
| 补给实体总数 | 45 / 45 / 43 | 23 / 23 / 23（含 4 守点奖励模板，开图可见 19） | 规则来源表；`gameplay_audit_r661.json` |
| `weapon_item_spawn` 随机点 | 26 / 26 / 24 | 0 / 0 / 0 | 同上 |
| 非 Must Exist 补给生成器 | 10 / 10 / 10 | 0 / 0 / 0 | 同上 |
| 枪支（实际，T2） | 9 / 9 / 9（T2 含 5 个不稳定 `rifle_spawn`+猎枪） | 7 / 7 / 7（T2=4，全真实枪实体） | 同上 |
| 急救包 / 治疗合计 | 2 / 7 | 4 / 7 | 同上 |
| 确定性投掷物 | 0 | 3（管雷 2+燃烧瓶 1） | 同上 |
| 512u 最大聚集 | 8 / 7 / 7 | 6 / 6 / 6 | 同上 |
| 终点补给可领取性 | 换图触发罩住整屋 | 门外沿门向 330u+横向 ±120u（距中心 351u，在 ±300 触发区外留 51u） | 规则来源表；`gameplay_audit_r661.json` |

## 3. 源码与图纸落地（可复现）

- **`tool/vscripts/metro_gameplay.nut`（新增，266 行 / 9,076 B，全中文注释）**：`OnPostSpawn(...)` 绑定实体 Think；首帧从 `metro_mech_zone` 取坐标，地面 `z=zone.z−36`；玩家判定供电区 `±120 / ±110 / Z±70`；状态机 `IDLE→ACTIVE→DONE`，离开连续 6 秒进入 `RESET`、冷却 8 秒后可重入；`ACTIVE` 期间守 16s、第 1/8s 各 `ForcePanicEvent`、6s 后记录感染数；`DONE` 时 `ForceSpawn` 四件奖励并 0.8s 后统计，`reward_entities≥4` 判 PASS；通过 `NetProps.SetPropInt` 直接写 `m_clrRender/m_nBrightness`，三色可见；统一 `[R661][METRO]` 日志，便于实机断言。
- **`tool/lib/metro.mjs`（修改，+133 / −7）**：废车厢北车改放急救包、南车改放止痛药+管雷；关键门卡改用 `env_sprite` 可见标记；B1 毒气侧巷新增 `metro_alley_hazard`（`trigger_hurt`：damage 4、damagetype 1048576、damagemodel 0、nodmgforce 1）、两条琥珀警戒带与警示灯、自动霰弹+弹药+肾上腺素奖励；控制室放入猎枪+弹药+止痛药；B2 新增守点区、三色信标、点模板四槽奖励与九段供电闸机关；B2 西南长椅南移 `K(390)` 让出守点区，所有新增机关零阻挡笔刷。
- **`tool/coord2map.mjs`（修改，+118 / −22）**：metro 分支禁用 spec 随机物资与通用 density/route 随机物资；三图在起点、终点门外、两处 L 隧道拐角按固定坐标铺设真实武器/医疗/弹药/投掷物；起点为 `weapon_smg`、`weapon_pumpshotgun`、`weapon_pistol`+急救包，终点门外急救包+弹药；构建时把 `metro_gameplay.nut` 复制进三图 assets 与 VPK。
- **`tool/r661_metro_gameplay_audit.py`（新增，421 行 / 18,646 B）**：严格审计器，核对补给角色数量、枪械层级与真实实体、随机点归零、Must Exist 标志、信标可见属性、点模板四槽、毒气伤害类型、钥匙门不反锁、512u 聚集与 600u 出生占比。
- **`tool/r661_metro_gameplay_probe.py`（新增，265 行 / 12,718 B）**：静态几何探针，核对 23 件补给的支撑与净空、守点区中心/地面贴合/零阻挡、四奖励模板坐标、毒气体积与实体零重叠、脚本引用与 SHA256、点模板与 maker 接线。
- **`reports/r661_metro_gameplay_rules_sources.md`（新增，53 行 / 9,626 B）**：S1–S8 外部来源、R661-01~10 规则表、R660 基线与 R661 预算对照。

关键坐标（三图统一公式 + stationScale）：枢纽中心 `c1 (923.03,1754.56)`、`c2 (283.96,1903.43)`、`c3 (1957.18,203.34)`；守点区中心 `(mechX, mechY, −544)` 分别 `(276.63,1524.56)`、`(−388.93,1664.43)`、`(1258.78,−44.66)`，`metro_mech_zone` origin z=−508、beacon z=−448、四奖励模板 x=mechX−72/−24/+24/+72、y=mechY、z=−536；控制室与侧巷毒气体积均按站厅局部坐标缩放生成，详见 `gameplay_geo_probe_r661.json`。

## 4. 全链验收数字（全部可追溯）

### 4.1 三图冷生成与编译

| 地图 | VMF 字节 | VMF SHA256 | 编译 exit | 耗时 s | BSP 字节 | BSP SHA256 |
|---|---:|---|---:|---:|---:|---|
| metro_c1 | 5,206,726 | `d1c69230e09599b731ff12b0ef52c32cb23161496f662a4ea99a2c1101177553` | 0 | 111.5 | 15,156,584 | `04dfc665cc02385fde3910006852f3a812d19d6248c90c6326f903a19fa29287` |
| metro_c2 | 5,153,132 | `9eb47cdac06330c6988d0d5f027fc45de0ff3ea04ed424fe7bc9b2654a6d80a7` | 0 | 120.6 | 15,615,148 | `867c729b80307e88589632ebdad366fcc0014d0496fb7493e70bed92e6f6e893` |
| metro_c3 | 5,232,171 | `abd26491de4ba523a069b936c2019a1d1193aacf7636e14b747da9da3758a6b3` | 0 | 115.6 | 15,620,136 | `f5b00d1befd9e7fffda7b4ef36b903e26a6adaec83eefb7943e3bed86eca9286` |

来源：`_r661_work\logs\compile_all_summary.txt`、`_r661_work\logs\stage_packages_r661.json`；`node --check tool\lib\metro.mjs` 与 `node --check tool\coord2map.mjs` 均退出 0。

### 4.2 严格物资审计（最终 VMF）

`gameplay_audit_r661.json` 三图均 `passed=true`、`strict_errors=[]`；逐项值三图完全一致：

| 指标 | metro_c1 | metro_c2 | metro_c3 |
|---|---:|---:|---:|
| 补给实体总数 / 确定性补给数 | 23 / 23 | 23 / 23 | 23 / 23 |
| 通用随机点数量范围 | 0（min/mean/max 全 0） | 0 | 0 |
| 枪械实际数 / 层级 secondary:T1:T2 | 7 / 1:2:4 | 7 / 1:2:4 | 7 / 1:2:4 |
| 弹药 / 急救包 / 治疗合计 / 投掷物 | 6 / 4 / 7 / 3 | 6 / 4 / 7 / 3 | 6 / 4 / 7 / 3 |
| 分区计数 start / hub / other / end | 4 / 13 / 4 / 2 | 4 / 13 / 4 / 2 | 4 / 13 / 4 / 2 |
| 出生 600u 内补给数 / 占比 | 4 / 0.174 | 4 / 0.174 | 4 / 0.174 |
| 512u 最大聚集 / 最近邻中位 xy | 6 / 48.0u | 6 / 48.0u | 6 / 48.0u |
| 18 项结构/实体断言（含 Must Exist、点模板四槽、毒气类型、门永不反锁） | 全 true | 全 true | 全 true |

来源：`_r661_work\logs\gameplay_audit_r661.json`。三图开局可见补给 19 件，守点四奖励模板完成后使总数达到 23，故审计口径为 23、世界初始可见 19。

### 4.3 静态几何探针与 R660 结构回归

- `gameplay_geo_probe_r661.json`：`passed=true,totalErrors=0`。三图 `supply_count=23`、`supply_support_bad=0`、`supply_clearance_bad=0`、`zone_support_gap_u=0.0`、`zone_blocking_hits=0`、`hazard_solid_overlaps=0`、`vscripts_ok/template_ok/maker_ok` 全 true；内嵌 `metro_gameplay.nut` SHA256 与仓库一致 `97132736…a5987`。毒气体积实测 AABB：c1 `[[1093.03,1223.38,-364.0],[1321.03,1333.38,-252.0]]`；c2 `[[453.96,1350.2,-364.0],[681.96,1460.2,-252.0]]`；c3 `[[2127.18,-371.93,-364.0],[2355.18,-261.93,-252.0]]`。
- `r661_structure_probe.json`：`passed=true,totalErrors=0`。三图各 6 层，主梁 **31 / 33 / 32**、柱帽 **35 / 33 / 35**、跳过柱帽 **1 / 2 / 0**、c2 中庭暗边梁 **4**，最小梁底净空 **124u**、最小柱帽底净空 **102u**（阈值 96u），全部与 R660 结构口径一致，本轮玩法改动未破坏既有结构净空。

来源：`_r661_work\logs\gameplay_geo_probe_r661.json`、`_r661_work\logs\r661_structure_probe.json`。

### 4.4 NAV 重建、孤岛裁剪与 BSP 头对齐

| 地图 | raw 字节 | fixed 字节 | areas | 分量 | 主分量 | outside | hiding spots | header Δ 前→后 | fixed NAV SHA256 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| metro_c1 | 1,356,176 | 1,323,791 | 1577 | 1 | 100% | 0 | 334 | 211→0 | `fee2efbc591ac8d3e2e07380d8549b42f36066ac50ceef0bf31b73ba4ec15b26` |
| metro_c2 | 1,288,828 | 1,256,269 | 1525 | 1 | 100% | 0 | 349 | 210→0 | `6697176212fc734a5a961d0f9ed25292fdb6d6ab42b3b5872f3f52b67aba466f` |
| metro_c3 | 1,562,091 | 1,543,812 | 1702 | 1 | 100% | 0 | 376 | 216→0 | `3af4ae78c47824701a7c762c87856123ae3046cf8e578d4bc56131be2e0c7023` |

来源：`_r661_work\logs\nav_finish_r661.json`（`passed=true`，三图 `issues=[]`、`hiding_spot_unique=true`、`spot_dangling=0`、`bad_connections=0`、`encounter_bad_endpoints=0`）。

**覆盖边界（必须明示）**：`nav_coverage_r661.json` 标记 `inherited_r660_gap`——三图出生安全屋地板与 c2 终点安全屋地板在 raw NAV 中为孤立块，被裁剪后不在主连通块；其余玩法关键点 c1 11/12、c2 10/12、c3 11/12 全部主连通（含站台、两拐角、枢纽大厅、控制室、毒气侧巷安全区与奖励端、B2 守点区、B3 废车厢、终点月台补给）。该 JSON 的 `components_bfs` 为简化 BFS 非官方口径，官方连通分量以 `nav_finish_r661.json` 的 `components=1` 为准。根因是安全屋地板顶 z=−748 与站厅/月台 z=−724 相差单级 24u 高于引擎步高 18u，继承自 R660，已列 R662 修复。

### 4.5 成品 VPK 打包与差异核验

- 成品：`D:\L4D2_Work\_r661_work\out\out_metro_build_r661\metro_campaign.vpk`，**108,212,070 B**，SHA256 `c744ddd10598b5c04e9c210579bda1d045d7bf852331dcb9678c04ad76c9df3d`，**84 条目**，CRC 失败 0，`all_pass=true`，`mission_ok=true`。
- 对比 R660 旧包（108,177,033 B、83 条、SHA256 `7e49d9b8189dce45e6f1afe4a63720e9a1133031d049be32b799e823b47e25b1`）：`unchanged_count=77`、`changed_count=6`、`only_new=['scripts/vscripts/metro_gameplay.nut']`、`only_old=[]`；6 条变化全为 `maps/metro_c{1,2,3}.{bsp,nav}`，无其他资源漂移。
- VScript 全链一致：`vpk_sha256 = branch_sha256 = stage_all_match_branch` 均为 `97132736ecd0a86988b09ddb6cf2c15472b7465233c83229a875c69155aa5987`（9,076 B）；三图 BSP/NAV 条目 SHA256 与 staging 文件逐字节相等。VPK 内条目哈希：c1 BSP `04dfc665…29287` / NAV `fee2efbc…15b26`；c2 BSP `867c729b…e893` / NAV `66971762…a466f`；c3 BSP `f5b00d1b…ca9286` / NAV `3af4ae78…c7023`（完整值见 `verify_vpk_r661.json`）。

来源：`_r661_work\logs\verify_vpk_r661.json`、`_r661_work\logs\package_r661.log`。

## 5. 机关实机自动化测试（三场景全通过）

测试方法：`_r661_work\run_r661_mech_tests.py` 用临时独立测试包依序进入三张图，临时实机探针置位并读取信标/奖励/波次日志，按 `R661P_*` 与 `[R661][METRO]` 行断言；测试后自动恢复 addons 并检查残留进程。日志：`_r661_work\logs\mech_runner_r661.log`、`_r661_work\mech_tests\mech_tests_20261228_095950.json`（=`mech_tests_latest.json`）。

| 场景 | 地图 | 耗时 s | 检查通过 | 奖励实体日志 | 波次感染数实测 | 信标实测（signed int） | 结论 |
|---|---|---:|---|---|---|----|----|
| success_c1 | metro_c1 | 72.3 | 23/23 | `[4]`（完成后 0.8s 与 18s 均 4） | `[[40],[40]]` | standby −13590273 / active −13612801 / done −8847520 | PASS |
| reset_c2 | metro_c2 | 86.1 | 20/20 | 完成 `[4]`，复位后 `[0]` | 首轮 `[40]`；重试 `[40],[42]` | standby −13590273 / reset −13590273 / active_retry −13612801 / done −8847520 | PASS |
| success_c3 | metro_c3 | 72.1 | 23/23 | `[4]`（完成后 0.8s 与 18s 均 4） | `[[40],[40]]` | standby −13590273 / active −13612801 / done −8847520 | PASS |

- 三场景 `pass=true`，`residual_process=[]`，`addons_restored=13`；日志实际出现 `state=IDLE ready=1 center=<各自守点坐标> hold=16`、`state=ACTIVE hold=0 waves=0`、`wave=1 fired`、`wave=2 fired`、`state=DONE hold=16.1333 waves=2`、`state=DONE reward_spawn_requested=1 reward_entities=4 result=PASS`；reset 场景还实际出现 `state=RESET reason=left_zone resets=1` 与重入后的第二次 ACTIVE/DONE。
- 关键检查全为 true：`script_loaded / script_ready / zone_xy_match / pre_reward_zero / final_reward_ge4 / post_done_reward_ge4 / vs_reward_pass / beacon_rm5_br255 / standby_visible / done_green / beacon_all_visible`；reset 场景 `active_twice / reset_left_zone / reward_zero_after_reset / reset_back_amber / retry_active_red` 全部成立。
- 启动首帧探针曾出现一次 `R661P_FATAL host_missing`（首次 F10 过早），runner 自动重试后出现 `R661P_THINK_START` 并一路到 `R661P_DONE ok=1`，最终检查全过；这是测试探针时序而非地图脚本错误。
- 机关实拍 9 张 PNG 位于 `_r661_work\mech_tests\shots\`（每场景待机/激活/完成各 1 张，2,075,351–2,289,273 B），拼板 `_r661_work\preview\r661_mech_contact_sheet.jpg` 已 Read 目检：待机琥珀暖光、激活暖红、完成绿光并见 4 件奖励落地，复位重试状态可读。

## 6. 三关启动级复测（console，启动级而非整关走图）

只装本轮成品 VPK 依次启动三关，`console_retest_r661.json`：`all_pass=true`、`residual_process=[]`、`addons_restored=13`、`addons_missing_after=[]`。

| 地图 | 耗时 s | load / precheck / postcheck | console 告警 | Missing Hiding Spot | Corrupt navigation | script_loaded（含 final） | 截图字节 | console 日志实测脚本行 |
|---|---:|---|---:|---:|---:|---|---:|---|
| metro_c1 | 34.3 | 全 true | 0 | 0 | 0 | true | 2,124,786 | `script_loaded`、`state=IDLE ready=1 center=276.63,1524.56,-544 hold=16` |
| metro_c2 | 33.8 | 全 true | 0 | 0 | 0 | true | 2,100,253 | `script_loaded`、`state=IDLE ready=1 center=-388.93,1664.43,-544 hold=16` |
| metro_c3 | 34.0 | 全 true | 0 | 0 | 0 | true | 2,103,244 | `script_loaded`、`state=IDLE ready=1 center=1258.78,-44.66,-544 hold=16` |

来源：`_r661_work\logs\console_retest_r661.json`、`_r661_work\logs\console_metro_c{1,2,3}_r661.log`、`_r661_work\shots\metro_c{1,2,3}_r661.png`。三图实机截图拼板 `_r661_work\preview\r661_console_contact_sheet.jpg` 已 Read 目检：角色、手枪、红急救包与 HUD 均正常，`shot_metrics_r661_console.json all_ok=true`，亮度均值/标准差为 c1 123.43/37.55、c2 122.81/36.49、c3 123.25/37.40。注意：这是启动加载与脚本加载级复测，不等同完整通关走图。

## 7. 正式 30 张实拍与三轮取景迭代

- **v1 失败与归因**：首拍仅装 BSP/NAV 时，console 只打印脚本执行但无 `[R661]` 日志，判定游戏 `left4dead2\scripts\vscripts` 缺少新脚本；同时 CONTROL 机位被锁闭钢门/蓝色百叶占满画面，ALLEY 机位与南排黑色油桶同线被挡，B2STANDBY 俯角 7° 且机位过低使琥珀信标未入画。v1 全部归档 `_r661_work\shots\v1_archive_20261228_1016\`。
- **v2/v3 迭代**：拍摄包装临时装入 `metro_gameplay.nut` 到游戏 vscripts 并校验 SHA256，收尾回收到 `_r661_work\game_scripts_archive\` 并校验 `SCRIPT_CLEANED=True`、`NUT_LEFT=False`；CONTROL 机位移入室内西北角、ALLEY 改从侧巷西端安全缓冲向东看、B2STANDBY 东偏 70u 避绿植。c1 v2/v3 失败批次分别归档 `v2_archive_20261228_1024`、`v3_archive_20261228_1028`。
- **v4 定版**：计划生成器 `r661_gameplay_showcase_10_v4`，三图各 10 机位：`START / H1 / PRE / CONTROL / ALLEY / B2STANDBY / POST / B1 / B2UP / END`（START 看起点三枪+急救包，H1 站台柱帽与梁，PRE 前拐角弹药+管雷，CONTROL 控制室猎枪/止痛药/弹药，ALLEY 侧巷警戒带/毒气带砖/黑油桶/奖励，B2STANDBY 守点区琥珀光晕与长椅绿植，POST 后拐角沙漠步枪+弹药，B1 梁柱结构回归，B2UP 仰视梁柱帽，END 终点门外红急救包+弹药）。机位 JSON：`D:\L4D2_Work\_r661_work\plans\metro_c{1,2,3}.json`。

| 地图 | 实拍时间 | 张数 | 门禁 | 黑屏/过曝/抢前台 | 亮度均值范围 | 拼板 |
|---|---|---:|---|---|---:|---|
| metro_c1 | 10:29:44–10:31:14 | 10 | 10/10 pass | 0 / 0 / 0 | 85.3–143.3 | `_r661_work\preview\r661_metro_c1_sheet.jpg` |
| metro_c2 | 10:32:24–10:33:54 | 10 | 10/10 pass | 0 / 0 / 0 | 82.2–142.8 | `_r661_work\preview\r661_metro_c2_sheet.jpg` |
| metro_c3 | 10:34:31–10:36:02 | 10 | 10/10 pass | 0 / 0 / 0 | 83.8–125.0 | `_r661_work\preview\r661_metro_c3_sheet.jpg` |

来源：`_r661_work\logs\shot_metrics_r661.json`（`all_ok:true`；三图均 `total=10 ok=10 black=0 overexposed=0 contaminated=0`）、`_r661_work\logs\shoot_wrapper_c{1,2,3}.log`（三图 `SHOOT_EXIT=0`、`FORMAL_BSP_UNCHANGED=True`、`SHOTS_PNG=10 GATE=pass=True`、`SCRIPT_INSTALLED=True bytes=9076`、`SCRIPT_CLEANED=True`、`SCRIPT_LOG_LINES=2`）、文件实际尺寸 2560×1440 PNG（每图约 6.5–9.2 MB）。

**目检记录（Read 真图）**：c1 v4 分格全分辨率目检 CONTROL 见控制台屏幕+猎枪/止痛药/弹药完整落地，ALLEY 见两条琥珀警戒带、安全/毒气带地砖、右侧黑油桶与远端奖励，B2STANDBY 见暖琥珀光晕与绿植错开，START/PRE/POST/END 武器或补给可辨；c2、c3 最终拼板整体 Read 目检，START/H1/PRE/CONTROL/ALLEY/B2STANDBY/POST/B1/B2UP/END 十格均正常，c2/c3 的 CONTROL 见橙主题控制台三件奖励、ALLEY 见警戒带+黑油桶+蓝色海报墙、B2STANDBY 见琥珀光晕、END 可见红急救包与弹药。未只凭日志下结论。

## 8. 已知边界、未修项与交接

1. **继承自 R660 的 NAV 覆盖边界**：三图出生安全屋地板、c2 终点安全屋地板 24u 落差导致 raw NAV 孤岛被裁剪，已在 `nav_coverage_r661.json` 标注 `inherited_r660_gap=true`，非本轮玩法改动引入；请在 R662 修安全屋门槛/坡道桥接后重新验证。
2. **`tool/r458_elevator_fixer.py` 自检仍失败**：本轮未应用电梯门修正（三图 `ELEVFIX_FAIL exit=1` 为历史边界），电梯门保持基线；R662 待修。
3. **实机范围**：机关三场景实机自动化覆盖激活、两波、完成四奖励、离开复位与重试；console 为启动加载与脚本加载级复测，不是整关步行通关录像；正式 30 张实拍为关键点位静态目检，动态游玩仍建议后续人工或走图脚本整关验证。
4. **提交范围**：仅本地提交本轮 8 个文件（3 个修改源码 2 个 + 新增 `metro_gameplay.nut`、审计器、几何探针、规则文档、本报告与统计 JSON），**不 push**；既有 8 个未跟踪 `reports/r148_campaign_*.json` 不提交（其中 `r148_campaign_metro.json` 被本轮打包脚本刷新）。临时脚本、截图与日志全部留在 `D:\L4D2_Work\_r661_work\` 不入库。
5. **下一步队列**：R661 收口后依次推进 `R662`（`r458_elevator_fixer.py` 根因修复 + 安全屋地板 NAV 桥接验证），其后按 `QUEUE.md` 取下一个 READY。

## 9. 证据索引

- 规则与基线：`D:\L4D2_Work\repo\reports\r661_metro_gameplay_rules_sources.md`、`_r661_work\logs\gameplay_audit_r660_baseline.json`
- 最终审计/探针：`_r661_work\logs\gameplay_audit_r661.json`、`gameplay_geo_probe_r661.json`、`r661_structure_probe.json`
- 生成/编译/NAV/打包：`_r661_work\logs\compile_all_summary.txt`、`stage_packages_r661.json`、`nav_finish_r661.json`、`nav_coverage_r661.json`、`package_r661.log`、`verify_vpk_r661.json`
- 机关/console/实拍：`_r661_work\mech_tests\mech_tests_latest.json`、`_r661_work\logs\mech_runner_r661.log`、`console_retest_r661.json`、`shot_metrics_r661.json`、`shot_metrics_r661_console.json`、`shoot_wrapper_c{1,2,3}.log`
- 图表：`_r661_work\preview\r661_mech_contact_sheet.jpg`、`r661_console_contact_sheet.jpg`、`r661_metro_c{1,2,3}_sheet.jpg`
- 成品：`_r661_work\out\out_metro_build_r661\metro_campaign.vpk`（108,212,070 B）