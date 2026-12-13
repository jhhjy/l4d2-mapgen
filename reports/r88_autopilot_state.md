# R88 Autopilot State

- 最新轮次：R500（2026-12-10 21:36–21:47，本地实机，离线全通）**NAV 零成本复用打通**：①源码确证 nav_generate 所有采样都用 `MASK_ZOMBIESOLID_BRUSHONLY`（16 处行号），BRUSHONLY 打不到模型 → prop_static/prop_physics 对 NAV 零影响，NAV 只由 brush 几何 + 8 类实体（func_simpleladder/func_elevator/func_nav_*/func_breakable/func_door/prop_door*/func_nav_*）决定；②新工具 `tool\r499_nav_reuse_decide.mjs`（22 个几何 lump 白名单 sha1 + 只比 NAV 相关实体，0=可复用 / 3=必须重跑）、`tool\r499_bsp_graft_pak.mjs`（原位替换 pak，输出可与 nav_generate 收口文件逐字节相同）；③判定三用例全对：同版 REUSE / 只改光配比 REUSE / 跨版加细节 NEED；④**字节级复现**：编译产物 + 旧合并 pak → 12,005,088 B，SHA256 09B9D2E3… 与原始定版完全相同（首版差 4 字节，是 lump40 头 fourCC 写成空格、navgen 写 0）；⑤结论：改光照/材质/装饰这类占多数改动可完全不启引擎，单图省约 800 s，15 图从约 200 分钟降到离线几十秒。未实机（几何未变时产物字节相同，行为等价直接可推）。报告 `reports\r500_nav_reuse_offline.md`。

- 上一轮摘要：R498（2026-12-10 21:18–21:26，本地实机，定时任务触发）**NAV 单遍收敛定案**：①逐 lump 实测证明 nav_generate 的 1,491,788 B BSP 增量**全部落在 lump 40 PAKFILE**（265,273→1,757,064 B，内容是 cfg/cpu_level_*.ekv、scripts/dsp_presets.txt 这类地图依赖脚本包，VTF 签名数不变=没加贴图），其余 63 个 lump 长度与 sha1 一字不差；②第一遍 .nav 头 bspSize 实测已是 12,005,088（= 改写后实际大小），**「首遍 NAV 与最终几何错配」前提不成立**；③两遍 NAV 长度同 935,775 B 但差 8,193 B / 3,700 区间（nav_generate 随机性），「跑第二遍对齐」在字节层从未真正对齐；④新闸门 `tool\r498_pass2_gate.mjs` 在 r490e_c3/r491f_c2/c3/r493_c1/c2 五个样本上判定 **5/5 = SKIP_PASS2**；⑤`nav_generate_map.ps1` 新增 `-SkipPass2IfGeometrySame`（默认关）+ 跑前 BSP 快照到 `D:\L4D2_Work\_r498pre\` + JSON 字段 `nav_pass2_gate`，语法 0 error、DryRun 通过。本轮未编译未启游戏（left4dead2 pid 28800 被另一条地图线占用，按 B-6 降级只读+代码）。报告 `reports\r498_nav_singlepass.md`。
- 初始化时间：2026-11-27 21:03（Asia/Shanghai）
- 定时任务：已创建，cron `3 * * * *`，本地运行；首次 2026-11-27 22:03，之后每小时第 3 分钟；无 deadline，只有用户明确说停才停止。
- 初始化自检：总内存 15.64 GB，可用 6.17 GB；无残留 left4dead2/vbsp/vrad 进程；回收站已清空。
- 最新轮次：R487（2026-12-10 15:30，本地实机）**海面定版一条改动 + 海天线探针**：①`$flow_bumpstrength` 5.0→**2.5** 是唯一确证有效的键（1.0 边缘 0.0106 太素 / 2.5 最佳 0.0164 / 3.5 蕾丝回归 / 5.0 编织袋 0.0197），R480 写死 5.0 即「海面太糟糕」第一元凶；②组合键（2d 天空反射 + 缓坡法线 + reflect 0.70）与基线同值，reflect 1.0 在 bump2.5 下也不抬边缘（0.0162）→ 之前的边缘增益全是蕾丝副产物；③透明雾带全线失败：自造 BGRA8888/DXT5 alpha 被当不透明、`$alphatest` 无效、`tools/fogvolume` 的 VTF 本机缺失（粉紫）、`sprites/light_glow02` 配 UnlitGeneric/LightmappedGeneric 皆不透明黑块、func_detail 与 func_brush 两载体皆然；④海面外扩 ±4000 编译验证「海天线含水的几何边缘剪影」，但会破旧 NAV offset12，未定版；⑤判据隐患：`边缘密度≥0.03` 在奖赏蕾丝噪声，建议改「低频结构 + 无自相关峰值」。定版 `ocean_deep.vmt` 2,097 B / `7A6559B1AEDD0C41`，试验 BSP 与 sea_haze 材质已删。详见 `reports\r487_sea_boundary.md`。
- 上一轮摘要：R486（2026-12-10 14:22，本地实机）**海面机制级排查 8 组 A/B，定版未改**：①`$cheapwater*` 4k/9k → S2 边缘 0.0199（死键，PC 默认昂贵水）；②水雾 → 整片米色平板 137.2/0.0116；③海面切 324 块 → 0.0192，且「网格+雾」与「不切+雾」完全同值 → 水雾无距离梯度；④反射 1.0/纯白 → 细节 +67%（0.0329）但船体无倒影，RT 为空；⑤`func_water_analog` 真水体 → 退化成纯青廉价水（0.0094），否定；⑥`$flow_normaluvscale`/`$flow_noise_scale`/`$scale` 三次同值 → 全死键；⑦`$reflect2dskybox 1` → +29%（0.0254）唯一正向；⑧自制低频缓坡法线 → 0.0167，蕾丝消失。定版 `ocean_deep.vmt` 复原 2,153 B / `7B39A281…`，试验 BSP 已删。详见 `reports\r486_sea_mechanisms.md`。
- 上一轮摘要（R480 代次，写于 plan）：cruise 三关官方天空 + 深海配色 + 涌浪法线 v2 + LUT 路径修复（S2 亮度 189.7→109.0、过裁 35.00%→0.02%）。
- 上一轮摘要（R472）**cruise 内容加密 + 模型库扩充（已安装并 smoke）**：用户指令「丰富一下内容，优化一下模型」，靶子取 R471 评分最低的三关（道具 64/85/26、模型 11/12/7 种）。`tool\gen_cruise.mjs` 新增第 7b 节（只加实体不动几何）：货舱中线两侧补木托盘 + 塑料箱（prop_physics）、舷侧补轮胎（prop_static，y=±688 避开内壁 ±744），露天甲板每 480u 补空调机组 + 两种大叶绿植（y=±660 / ±520），c3 舰桥补 3 组驾驶台 + 文件柜 + 绿植；烟囱 200u 与舰桥占地段程序内跳过。实测 VMF 道具 **108 / 129 / 55**（原 64 / 85 / 26）、模型种 **18 / 18 / 11**（原 11 / 12 / 7）。全链：vbsp 探针 0 错误 → 三关编译 + NAV 3/3 双端同哈希（c1/c3 各触发一次二遍对齐）→ VPK **24,341,140 B** → addons 装入（旧 r354full 包归档到 `D:\L4D2_Work\R472_backup\addons`，addons 仍 11 个）→ smoke 3/3 `all_loaded=true`、bad 空。评分器重跑（cruise 指向 r472v）：c2 50.2→**53.2**、c3 34.2→**44.8**、c1 46.8→46.8（密度 75→80 被 BSP 变大 2.8→4.3 MB 的性能扣分抵掉），三关均值 43.7→48.3。全链 1,246.8 s（编译+NAV）。遗留：材质 Top5 占比 96–97% 仍是观感短板，已立 M2-20。
- 当前状态：用户已追加“优化所有地图”。定时任务 query 已改为 15 图全覆盖；每轮点名目标图，每 15 轮全图巡检。**2026-12-03 追加：允许同时多个改动 + 允许多子代理 + 不限内存，但要求先有计划；执行环境默认本机。**
- 上两轮摘要：R470 **M4-02 交付面闭环（README / LICENSE / VERSION / 提交 / 推送）**：README 五处修订（7,213→8,948 B，LF）：新增桌面控制台 csc 构建命令、「8→11 个 VPK」、烘焙口径改 R397 定义（-fast -both 即正式档）、新增「仓库范围 R466–R470」说明 1,515 个历史脚本只出索引、许可证节改 MIT；新增 LICENSE（1,088 B）并在白名单 .gitignore 放行（1,889→1,899 B）；VERSION.json 升 1.2.0 / v1.2 / 20261207-R470，mapgen-gui.ps1 L35/L36 回退串同步；3 个提交（c73cac6 tool 35 改 + 98 新增、4c939f4 文档、f6c24b5 LICENSE）清零自 R381 起 84 轮欠账，tracked 1,426；gh 登录 jhhjy 后建私有仓库 https://github.com/jhhjy/l4d2-mapgen 并推送，local HEAD f6c24b5 == remote main f6c24b5、远端 blobs 1,426 == 本地 1,426。隐私：738/1,327 个跟踪文件含 C:\Users\<user> 绝对路径，故先 private，公开前须脱敏。工程侧未编译、未启游戏、零改动。
- 上两轮摘要：R469 **M4-02 交付缺口盘点（只读）**：核对 README / VERSION / 提交欠账，产出 `reports\r469_m4_02_gap.md`。已成立：README 点名的 12 个工具全部在库；`VERSION.json` 与 `mapgen-gui.ps1` 回退值同串（v1.1 / 20261202-R288），GUI 优先读 VERSION.json。缺口 7 条：P1×3（控制台 csc 构建命令未进 README、README 写 8 个 VPK 实测 11、未说明 1,515 个历史脚本已出库）、P2×3（build 串落后 181 轮、许可证待用户拍板、38 改 + 约 100 新增未提交）、P3×1（烘焙口径未同步 R397）。本轮零工程改动。
- 上四轮摘要：R468 **M4-02 全量二：下划线临时脚本出库，tracked 首次 ≤1,500**：`tool/_*` 357 个整类出库（与闭包交集 0；关键文件引用核对 113 个，唯一命中为 `r460_elevator_audit.py` 自身文件名里的 `_audit` 子串，属误匹配）→ `.gitignore` 加 `/tool/_*`（1,781→1,889 B）→ `git rm --cached` 357 → 提交 `35215c0`。tracked 1,684→**1,327**，达成 M4-02 验收口径①；0 文件删除、0 条重新变未跟踪、闭包 **60/60** 在库。R466–R468 累计出库 1,515 个（R1xx 520 + R2xx 638 + `_*` 357），全部只出索引、文件留盘；现役 15 图 / addons / 战役包零改动。
- 上五轮摘要：R467 **M4-02 全量一：R2xx 整类出库**：前置校验 R2xx 638 个与入口闭包 60 个交集为 0（仅 `r437_fix_sources.py` 历史源清单提到 r220/r242）→ `.gitignore` 加 `/tool/r2[0-9][0-9]*`（1,664→1,781 B）→ `git rm --cached` 638 个 → 提交 `2c8edc3`。tracked 2,322→**1,684**；出库文件磁盘 0 缺失、0 条重新变未跟踪。至此 R1xx+R2xx 共 1,158 个历史探针全部出库，本地文件一个没删；现役 15 图 / addons（11 VPK、0 navhold）/ 战役包 81,606,065 B 零改动。
- 上六轮摘要：R466 **M4-02 立卡 + 仓库只读盘点 + R1xx 出库样板**：新增 `tool/r466_repo_inventory.py`（引用图 / 入口可达闭包 / 孤儿清单，只读不改工程）→ 仓库面实测 2,945 文件 / 14.09 MB（tracked 2,833 + untracked 112），代码 2,817 里孤儿 2,325、悬空 560、入口闭包仅 **60**；`.git` 40 提交、无 remote、自 R381 起 84 轮未提交（43 改 + 111 新增）。据此立 M4-02 批次卡：白名单入库、**不删本地任何文件**、目标 ≤1,500 跟踪文件。样板 = R100–R199 整类出库：`git bundle` 备份 4,688,947 B → `.gitignore` 加 `/tool/r1[0-9][0-9]*` → `git rm --cached` **520** 个 → 提交 `bb21886`，tracked 2,833→2,313、0 文件被删、0 条重新变未跟踪；再补交闭包内 8 个 R381 后新增脚本 + 盘点器 → 提交 `9c8a376`，**闭包 60/60 在库**，tracked **2,322**。现役 15 图 / addons（11 VPK、0 navhold）/ 战役包 81,606,065 B 零改动。
- 上七轮摘要：R465 **门面判定从「静默猜」改成「显式不变量 + 拒绝猜」（M3-02b 关闭件）**：先做实证——把 `--door-side` 传成错误侧 `-y` 时，`r458_elevator_fixer.py` **静默接受并改写文件**（Δ+1,635 B，门开在空气里）；而四向 `floor_probe` 在 wheat c2 上是 **12/12/12/12 完全平票**，地板长度既选不出门面也拦不住错侧。 更根本的原因：R458 补竖井壁**之前**，输入 VMF 四个侧面本来就都没有遮挡，门面在这份几何里**不可观测**——它来自生成器的构造不变量（轿厢恒在楼梯井 +x 边缘，`_ecx = holeX1 - 72`），只能由知道机位的调用方显式给。 据此三处改动：① `auto` 分支直接拒绝（exit=1，不再按字典顺序猜一个侧面）；② 显式指定的侧面若 `floor_probe=0` 也拒绝（门前是空气）；③ 报告新增 `door_side_source`（explicit/auto）与 `door_side_floor_len`，把「门面怎么定的」留痕。 新增回归资产 `tool/r465_door_selftest.py`（5 项断言，约 10 秒）：auto 拒绝 / +x 成功且幂等 Δ+0 / 报告标 explicit / -y（无地面）拒绝 —— **5/5 PASS**。 生产路径复验：`build_type_campaign.ps1` 是唯一子进程调用方且固定传 `--door-side +x`，不受影响；`r460/r461/r462` 三个复用方只 import 解析函数（有 `__main__` 保护），照常。 现役 15 图、addons、战役包零改动。
- 上七轮摘要：R464 **闸门链补齐「可用路径」+ 119 B 疑点结案（M3-02b 收尾件）**：① 用 `tool/r463_gate_chain.ps1` 在现役 wheat c2 上跑「放行分支」（输入 `D:\L4D2_Work\ALL15_gen\wheat\all15_wheat_r425w_c2.vmf` 3,613,539 B / SHA 204A735D…）——编译 1 次 BSP 24,192,312（vvis/vrad 0）→ navgen 1 次（内部两遍对齐，NAV 3,693,927→3,691,492 B）→ 体检判 `elevator_0`（中心 -2585.73, -1906.91，z 540..890）**bottom=11 top=5 = usable → keep，VMF 字节零改动**（输出 SHA 与输入完全相同）→ 两遍日志 Floor=0 / no_matching=0 → 报告 `result=pass_clean`、删电梯=False。至此闸门链两条分支（R463 的 drop 路径、R464 的 keep 路径）都有干净证据。 ② 119 B 疑点**结案为「跨代输入差异、非回归」**：对同一份输入（4,192,591 B / SHA 2B019ED0…）分别用 `r461_drop_unusable.py --apply` 与 `r462_nav_gate.py --apply` 删除，两者产物**逐字节相同**（4,163,049 B / SHA 5F94D4AD…，均 17 块、Δ-29,542 B）；而 R462 当时的输入是 4,192,710 B（另一代布局，现已覆盖），其 Δ 同为 -29,542，输出 4,163,168 —— 4,192,710-29,542=4,163,168、4,192,591-29,542=4,163,049，两份产物文本 diff 有 1612 个 hunk 且全是 plane 坐标差（删除器不改坐标）→ 证明二者源布局不同代。证据文件 `reports/r464_deleter_equivalence.json`。 ③ 给 `build_type_campaign.ps1` 的 `-DropUnusable` 加了三条醒目黄底告警（代理判据已被反例证伪、权威判据是 r462 闸门、只允许人工确认场景临时启用）。 ④ `r463_gate_chain.ps1` 增加 `-Round` 参数（原先把 'R463' 写死在报告里，跨轮复用会标错）。 现役 15 图、addons、战役包零改动。
- 全图基线审计已完成（只读，未改 BSP）：15 图全部解析；结果 `reports/r88_allmaps/baseline.json` / `baseline.md`。
- 当前最弱项（R285 按新优先级重排：生成器在前、地图侧降为 P2）：（R297 更正：wheat 三关已走完 VMF→BSP→NAV→VPK→smoke，下列「NAV 零覆盖 / 四类只验到 VMF」对 wheat 不再成立；island/maze/highrise/metro 四类仍适用。R298 追加：wheat c2 电梯 `has no matching navigation areas` 仍 16 行，z-only 修补已证伪并回滚，转 M1-01f 竖井重做，属 M3 可用性缺陷、不阻断 M1。）**生成器三项**——① NAV 零覆盖（五类三关 `nav_generated` 全 false；R285 已造好 `tool\nav_generate_map.ps1` 但尚未接进 `build_type_campaign.ps1`）；② 四类只验到 VMF 层（island/wheat/metro/maze 从未在生成器里走完 编译+打包，R148 实测 BSP 合计 0）；③ 只跑 vrad `-fast`，光照低于 15 图成品。**地图侧旧项**：`maze_alone` BOT 到台 2/3 **已结案为已知限制**（R281：坡道 nav 30、唇口 nav ≈18、台面上限 32，三处都不给 32 碰撞盒留余量，需台面+梯段重设计），不再追查；`maze_c3` 西台 BOT 0/3、`fail_count=3` 同属"几何贴引擎下限"，一并等生成器宽度体检统一重做；`skyscraper_c2` NAV 已用 R279 API 关闭（`nav_api_ok=true`，`nav_txt_ok` 已退役），残余正式 smoke/战斗/换关/人类验收；**`metro_c2`/`metro_c3` 工程 NAV 已由 R282 补齐（metro 三图 6/6 齐全，此条关闭）**，下一步仅剩游戏内正式 smoke；**新最弱项一：回收站无法清空**（`Clear-RecycleBin` 空操作、`Remove-Item` 全 Access denied、进程未提权），197.8 MB 长期占着且历轮探针 BSP 堆积其中，需用户手动或以管理员身份清一次；**GitHub 源码仓库已于 R324 初始化**（`.git` + 首次提交 `a685740`，2,806 文件 / 13.17 MB；remote 未设、未 push），剩余为 README 扩写与按调用链白名单瘦身（M4-02）；**新最弱项三（R284 已补文件）**：`missions\` 5 份已进工程且 5/5 同哈希，仅剩 `metro_campaign`/`skyscraper_campaign` 的 `"Name"` 带下划线待改（next_action）；**已排除项：`Invalid counterterrorist spawnpoint` 是引擎噪声**（BSP 内 0 命中，其它图历史 console 同样有），不要为它改图；`maze_alone`/`maze_c3` PVS 仍 `-fast`、HDR 重焙让 BSP 变大（16.15 / 23.6 MB）；6 张 NAV 头（island_c1/c2/c3、wheat_c1/c2/c3）仍在战役 VPK；`_pack_metro.vpk` 是 743 KB 级旧壳包（非正式 BSP、未安装），不要当交付包。**新警示：`maze_alone` 的 BSP 源是 `maps\maze_alone.vmf`（1,878,825 B），不是 3,606,073 B 的 `maps\campaign\maze_alone.vmf`。**（R299 追加：电梯楼层 nav 标记归位样板无效，告警仍 16 行，已回滚；竖井重做转 M3-02，M1 下一批转 M1-02 maze，不再在电梯上抢跑。） **R387 更新**：maze 三关换关 3/3 已通（真因=出口触发体开局被 Disable + 必须沿薄轴 y 穿越），老五类换关 15/15 闭环；当前最弱项回到生成器侧 M1-05c（单命令全量入口的 c3 卡点未解）。 **R388 更新**：c3 卡点经代码核对确认为 R328 已闭环（B3 在 NAV 组件、B4 在主脚本）；wheat 单命令全链已用当前代码复验通过。下一项不是修卡点，而是 island/highrise/metro/maze 逐类复验，以及「全量 15 图单命令」的预算授权（约 75–85 分钟 > 单轮 55 分钟）。 **R389 更新**：c3 卡点确认为 R328 已闭环后，M1-05c 转为「逐类复验单命令全链」；wheat / island 两类已过，余 maze / highrise / metro。全量五类实测节奏 wheat 27:21 + island 23:11 ≈ 75–90 分钟，超单轮 55 分钟预算，「单命令 15 图」需用户授权延长或改后台长跑。 **R390 更新**：maze 断链已修（Python 解释器解析），复验 3/5 类（wheat/island/maze）；余 highrise / metro 两类。另记一条流程坑：接力轮 Beat 不改轮次号，必须 Release→Claim 才能换轮。 **R391 更新**：highrise 复验通过，M1-05c 复验累计 4/5 类（wheat/island/maze/highrise），仅余 metro；metro 单项约 23 分钟，下一轮可一次闭环。 **R392 更新**：时长上限已由用户取消（23:02），当前瓶颈转为长跑稳定性与收口校验；五类一条命令已跑到第 4 类。 **R392 更新**：单命令 15 图已 PASS（M1 第 14 条闭环）；新的最弱项＝① 15 图均未走 VPK 安装与游戏内 smoke（M1 DoD 仍缺这一段）；② 跨轮字节确定性未成立（wheat/island 超量抖动），需定位 nav_generate 随机源。 **R393 更新**：M1 已达成（安装+smoke 15/15）。当前最弱项转为 **M2 光照档次**：15 图仍是 vrad `-fast`，本轮抽检 metro_c3 默认机位几乎全黑（只有 HUD 与几块彩色面片，console 无材质错误），需提档到 `-final`（含 HDR）并做同机位前后对照。次弱项：跨轮字节确定性未成立（wheat/island 超量抖动，待定位 nav_generate 随机源）。 **R394 更新**：metro 三关暗场的根因已定位并修复（生成器把地下光源删光），样板 c3 亮度 8.9→100.5；当前最弱项转为 **metro 全量替换 + 出生点净空**：c1/c2 仍是无光旧产物，且 c3 出生机位贴床穿模。次弱项：M2 材质语言统一与浮空/纸片化巡检尚未开始。 **R398 更新**：M2-06 照明已关闭（c1 90.2 / c2 166.8 / c3 103.9），当前最弱项转为 **出生点净空**（c1 出生点与眼位落在建筑墙体 brush 内、c3 贴床穿模）以及 M2 的材质语言统一 / 浮空巡检尚未开始。 **R399 更新**：出生点净空已有生成器级修法（carveRoomInterior），metro_c1 样板通过点包含与 smoke，但引擎俯视视角与 2u 墙唇待解；下一轮先对照旧包 c1 的 ang，再改切分下沿到 z0+24，然后跑三关全量。 **R400 更新**：墙唇已消、c1/c3 通过；当前最弱项＝**c2 世界泄漏**（vbsp 回环两次仍泄漏、vvis 无 PVS），疑 carve 丢 <1u 薄片开缝；r400m 包未采用，addons 保持 12（r398m）。
- **R402 更新**：c2 已用 r397 可编译布局 + 180/900 灯光重建并安装（BSP 15,890,268 / NAV 2,065,292，smoke 3/3，亮度 166.1）；同一 VMF 两次编译一崩一过，确认 vbsp 崩溃是概率性堆溢出而非布局必崩，根因仍是 5 面路缘笔刷/重复盒，下一批做封闭六面 + 去重 + 编译重试。
- **R404 更新**：M2-08 主修法落地——路面改斜接折线，metro c2 / island c1 双样板 vbsp 各 3/3 exit 0（0 leak / 0 unbounded，旧 c2 同条件 28）；island 三关全量 VPK 79,745,470 B 已安装、smoke 3/3。当前最弱项转为：① metro 三关仍跑旧 r400m 布局（OSM 三镜像不可用，无法重建）；② 路面转角街面观感未实拍；③ addons 14 个（r398m/r400m/island_r404m 并存）待收敛。
- **R405 更新**：街面取证补到「1 张实拍 + 三图几何审计」——c1 折点1 实拍路缘连续；VMF 审计开放路段未覆盖 0，最大斜接比 ≤1.16；当前最弱项收敛为：① metro 三关仍跑旧 r400m 布局（OSM 三镜像仍 500/超时）；② 其余 5 个街面机位未拍（Steam 认证 failure code 8 外部阻塞）；③ addons 14 个并存包待用户拍板收敛。
- **R406 更新**：metro 三关已用斜接路面全量重建并安装（VPK 60,316,853 B、smoke 3/3、亮度 170.8/168.5/131.2）；addons 由 15 收敛到 10（4 个旧 metro 包 + 旧 island 包归档到 `addons_dup\R406`，可回滚）。当前最弱项收敛为：① 街面/转角实拍仍缺 5 个机位（Steam 认证 failure code 8 外部阻塞）；② c3 亮度跳变含布局随机因素，需一次受控对照；③ 其余五类（wheat/maze/skyscraper/cruise/skyisle）仍是 R404 之前产物，未吃到斜接路面修复。另：回收站实测 C 993 文件 / 718,382 B、D 194 文件 / 110,632,796 B（较 R405 的 1,745 / 1,232 文件大幅下降，用户已自行清理）。
- **R407 更新**：wheat 三关已用斜接路面全量重建并安装（VPK 82,951,281 B、smoke 3/3、亮度 172.7/174.4/174.9、vbsp 五类日志命中全 0）；受控 A/B 证明新旧路线/地形/OSM 计数完全一致，唯一变量是路面代码，几何审计未覆盖点 991/1805/7 → 1/2/2。当前最弱项收敛为：① highrise 与 maze/cruise/skyisle 尚未吃到斜接修复（highrise 可直接重建，另三类需先核对同源性）；② 同面重叠未清零（c3 879），vbsp 未再崩但属概率性，需继续观察；③ 街面转角实拍仍缺（wheat/highrise 各 0 张），smoke 机位拍不到路面。
- **R419 更新**：M2-11 关闭（几何 0 对；实拍证明不仅无闪烁，而是整类被埋）。当前最弱项转为 **M2-12 街道三件套贴地修正**（highrise 30/30、island_r404m 26/26 块斑马线被主路面压 14u / 2.0–33.7u，根因 `zt=H+4` 对 `ROAD_LIFT=20`），其次是 M2-10 wheat c1 空城、街面转角实拍缺口。
- **R420 更新**：M2-12 在 highrise 已闭环（斑马线从被压 14u 改为高出主路面 2u，实拍白条可见）；当前最弱项转为 **island（及 maze）全量验证 M2-12**——island 仅 VMF 评审、未编译未实拍，其次 M2-10 wheat c1 空城、街面转角实拍缺口。
- **R421 更新**：M2-12 关闭（highrise + island 两类 coord2map 图全链闭环；maze 走 make_maze_alone.py、cruise/skyisle 走 r354full，不同源、不受影响）。当前最弱项转为 **M2-10 wheat c1 空城**（`buildings=0` vs c2 36 / c3 61），其次是街面转角实拍缺口（wheat c2/c3、highrise 三关均 0 张）。
- **R422 更新**：M2-10 核实结案（wheat c1 非空城：2 谷仓 / 2 农舍 / 4 筒仓，实拍可见）；M2-13 街面转角补证 6 张（5 张可用）；**新最弱项＝M2-14 highrise 街面过曝**（裁剪 22.80%–55.03%、亮度 172.8–199.7），其次 c2 corner1 机位补拍、M3-01 maze 台面 / M3-02 电梯竖井。
- **R423 更新**：M2-14 结案（过曝上限不是旋钮、下限才是；c1 裁剪 46.86%→16.01%、亮度 190.4→145.3）。highrise 三关已换装 r423h（VPK 115,390,189 B）。当前最弱项转为 **验收口径与其余过曝图复核**（wheat c3 174.9 / metro c3 131.2 尚未受控对照），其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。
- **R424 更新**：M2-15 开工（wheat 定标 0.75，样板裁剪 27–29.8%→6.34%）。同时修复 smoke 图名缺陷，R421/R423 两轮 smoke 结论作废并已用全名重跑通过。当前最弱项＝wheat 三关尚未全量、metro c1/c2 与 island c1 尚未定标；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。
- **R425 更新**：wheat 三关全量达标（裁剪 24–27% → 5.65–7.03%，亮度 147.9–167.5），M2-15 完成 1/3 类型。当前最弱项＝metro c1/c2（171.4/20.20%、168.8/15.94%）与 island c1（174.1/22.60%）尚未定标；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。
- **R426 更新**：M2-15 完成 2/3 类型（wheat 三关 + metro c1/c2 达标）。当前最弱项＝island c1（基线 174.1/22.60%，探针定 min 0.70 → 143.8/8.46%）尚未重建；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。
- **R427 更新**：M2-15 三类全量完成（wheat / metro / island）。island c1 同 BSP 四测裁剪降幅 62.2–69.5% 稳定达标，亮度 130.8–147.7（均值 136.5）——单帧亮度噪声大，不能当硬判据（本轮实证：同图重复加载亮度极差 16.9 点，裁剪极差仅 1.63 点）。当前最弱项＝M2-15 口径收尾（是否接受 island c1 亮度均值 136.5）；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。
- **R428 更新**：island c1 用 0.72 两帧 141.8/140.6、裁剪 8.00/8.47%，亮度与裁剪双指标同时满足；并证实岛图几何确定、亮度噪声来自烘焙/曝光状态。当前最弱项＝把 0.72 落进构建脚本并整包重建 island 三关；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。
- **R429 更新**：M2-15 三类产物全部换装完成，island c1 定格 0.72（VPK 78,611,466 B）。裁剪判据 3/3 达标（63.4–64.0%）；c1 亮度三帧 131.8/138.7/132.8（均值 134.4）仍差 2–8 点未入 140–170，且 0.72 探针的 141.8/140.6 未复现 → 已证实 ±8 点 vrad 烘焙噪声大于 0.02 步进，单帧亮度不能当判据。当前最弱项＝island c1 亮度是否按 0.75 再重建一次（唯一干净解法，约 24 分钟）；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。
- **R430 更新**：M2-13 街面转角六机位缺口补齐（6/6），highrise c2 corner1 以 700u 后退站位取证成功。当前最弱项回到 M2-15 残留的 island c1 亮度（131.8–138.7，差 2–8 点，可选 0.75 重建）；其次 M3-01 maze 台面 / M3-02 电梯竖井未开工。
- **R431 更新**：M3-01 样板通过——旧梯段各伸出一格插进走廊墙是 BOT 2/3 的物理解释；新几何 8 级 × 224 深、台面 768×768，3-BOT 3/3 登台（max_z 96.03）。当前最弱项＝maze 三关战役图仍是旧几何（需全量重建），其次 M2-15 island c1 亮度 0.75 备选。
- **R432 更新**：三关全量已在新几何上跑通（c1 有台面、c2/c3 设计上无台面），但包名落成默认 `campaign`、未换装现役 maze 包——当前最弱项＝maze 战役包仍是 12-03 旧几何，需 R433 显式 `-Name maze` 复用/重跑；其次 M3-01 第③条 NAV 净宽仍只有行为学证据。
- **R433 更新**：M3-01 已关闭（命名修复 + maze_c1..c3 换装 + c1 BOT 3/3，VPK 65,242,169 B 已装）；第③条 NAV 净宽仍只有行为学证据。当前最弱项＝M3-02 电梯独立竖井（0 次尝试）、M1-01f 16 行告警未解；其次 island c1 亮度 0.75 备选。
- **R454 更新**：metro c2 样板以「整组移除电梯」闭环（12 行告警→0、包内 smoke 通过），并确立新判断口径「无二层或无门洞的电梯一律判不可用，不硬修」。当前最弱项转为 **M3-02b wheat c3 装饰塔电梯**（origin -2745.3,912.7,256、top 1038 为空气、z 440–1080 最近 nav 在 3,400u 外，需改址或新建顶层平台+nav），其次 **生成器选址规则缺失**（「无二层不放电梯」尚未写进 metro/OSM 链）、洞口护栏与登乘门槛未施工、c1/c3 现役仍为旧代次。
- **R455 更新**：wheat 三部电梯全部收口——c2 开门样板（64u 门洞 + 顶层门槛板，告警 0、双端 nav 齐备）、c3 判不可用整组移除（告警 8→0）、metro c2 已于 R454 移除。当前最弱项转为 **c2 登乘实走未验证**（本轮只证 nav 与 smoke，未做玩家/BOT 走进轿厢的实动测试），其次 **生成器未内置开门几何与「无二层不放电梯」规则**（coord2map / OSM 链仍会生成全封轿厢）、c1 仍旧代次。
- 全图覆盖：island 3/3 已建并接入热带阵雨、wheat 3/3 已建并接入真实雨、maze 3/3 已建（静态道具已回写）、metro 3/3 已建、skyscraper 3/3 已建并接入城市雨；15/15 已建，15/15 均有实质优化记录（不等于用户验收）。

## 归档指针（R312 起）

- 原 R89–R284 逐轮流水已整体移至 `D:\L4D2_Work\archive\r88_state_history_r89_r284.md`（456,383 B / 2407 行，逐字保留，未改写）。
- 需要旧轮细节时用 Grep 检索该归档，不要整篇读入上下文。
- 开轮读取口径：state 全文 + master 全文 + plan **只读尾部 100 行**（plan 历史段按需 Grep）。
- 顶部 index 6..11 仍是六条摘要（最新 / 上一 / 上两 / 上三 / 上四 / 上五），写入顺序与格式不变。
- index 13「当前最弱项」写于 R285–R299，其中 metro / wheat 的 NAV 与打包条目已由 R300–R311 关闭；更新时按「生成器三项 → 地图侧 → 回收站 / GitHub 仓库」重写，不要直接整段删除。
- 本文件自 R312 起不再追加逐轮流水：轮次详情写 plan，state 只维护活状态。
- 最近轮次收口：R470（2026-12-07 22:15；M4-02 交付面闭环，私有仓库已推送 f6c24b5）
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## 双会话手动接力约定（R315 起，用户明确要求「开双会话直接输入」）
- 抢锁：开工第一件事执行 `pwsh -File tool\r88_lock.ps1 -Action Claim -Round R<轮次>`。返回 `CLAIM_OK` 才开工；`exit 2`（另一会话持有）时，本轮只做只读或直接回一行「跳过：另一会话在跑」，不许强写。
- 心跳：每完成一个子项执行 `-Action Beat`，刷新内容里的 `beat=`；30 分钟无心跳视为死锁，允许后来者 `Claim` 接管。
- 释放：正常与异常收口都必须 `-Action Release`，同时把 next_action 写回本文件；不释放会让另一个会话空等。
- 交接：新会话只读本文件顶部六条摘要 + 最近一次收口 + next_action，再按需读 master 的「当前批次」；不要重读 master 全文。
- 硬闸门：`left4dead2` / `vbsp` / `vvis` / `vrad` 任一进程存在时，只做文本/审计类工作，不启游戏、不编译、不打包。
- 节拍：一棒一棒接力，A 收口后 B 上、B 收口后 A 上；严禁两边同时开工。
## R337 并行计划（用户 2026-12-03 授权：多改动并行 / 不限内存 / 允许多子代理）

分组原则：编译链（vbsp/vvis/vrad + 启游戏生成 NAV）**物理上只能独占一台机器**，这是硬约束不是政策；文本与文件治理类可以并行。

- **线 A｜统一入口全量 15 图（独占机器，本轮已启动）**：`build_all_15maps.ps1 -Tag r337full`，五类各三关全链（Compile + NavGenerate + Package），约 70–80 分钟，产物 `D:\L4D2_Work\ALL15_gen\<type>\`，汇总 `reports\all15_r337full.json`。这一条同时关闭 M1 验收第 4 条「单命令产出 15 图」。
- **线 B｜开源文档（可并行，纯文本）**：README 补「从零构建复现」章节（环境要求、五类一键命令、单类命令、产物目录、已知坑 B1/B3/B5）；`.gitignore` 白名单复核（`reports/` 是否入库待用户定）。
- **线 C｜工程治理（可并行，纯文件）**：`tool\` 下历轮 1,978 个 `.py` 分类与白名单（M4-02），保留活跃脚本、归档探针类。
- **线 D｜质量改进（必须等线 A 结束，逐项串行）**：① `-fast` → `-final` 提档（先 maze_c2 / metro 室内样板，室外不动）；② `-Install` 同名覆盖路径（先备份 `metro_campaign.vpk` 再覆盖）；③ VPK `resource/` 补齐对照实验（消 `missing stringtable dictionary`，只改打包器、不碰 addons）。
- **子代理约束**：子代理必须落在本机 `client:<redacted>`；若落到 `vm`（Linux 云主机，无 D 盘 / 无 L4D2 / 无工具链）立即停手汇报，不要空转。线 A 运行期间子代理只许做线 B/C 的文本与文件操作，禁止启游戏、禁止编译、禁止改 addons。

## R434 源码原理核查（已收口，2026-12-06 02:59）

- **源码**：`D:\L4D2_Work\l4d2_src\l4d2_src-main`（12,360 文件），来源 `github.com/dreadcraftteam/l4d2_src`，经 `gh-proxy.com` 镜像。
- **新工具**：`tool\nav_parser.py`（.nav v16/sub14 解析，精确 EOF）、`tool\r434_nav_deck_audit.py`（台面净宽/连通审计）。
- **实测**：maze_c1 台面主区域 725×750 → 净宽 **725**（≥96 达标），覆盖 94.79%，到坡底 4 跳、最大单跳 **40.0**（2 段需跳）；maze_alone 725 / 36.0。报告 `reports\r434_nav_deck_c1.json`、`r434_nav_deck_alone.json`。
- **机制结论**：① `nav_analyze` 从来不产 `_nav.txt`（只 `BeginAnalysis`，且需 nav_edit=1）；② 电梯告警来自 `nav_area.cpp:678`，匹配范围是 **func_elevator 碰撞包围盒** + 楼层 ±30，把楼层实体挪到井道外必然继续报；③ BOT 爬台面靠 JumpHeight 41.8 兜底，现阶梯粗化后高差 40、余量 1.8；④ 梯子只认 `func_simpleladder`。
- **文档**：`reports\r434_src_principles.md`（七节全文）；master 已追加 `### R434 源码原理核查`。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R435 引擎源码通读（已收口 2026-12-06 03:09）

- 源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main`，只读，未复制进工程。
- 新增：`tool\r435_nav_lint.py`、`reports\r435_src_full_study.md`、`reports\r435_nav_lint_all.json`。
- 关键修正：JumpHeight 41.8 仅管跳连接生成，BOT 上限 57(+18)；R434 推断作废。
- 现役六图体检：单连通、0 问题；`maze_ascent` 80 longZ / 32 orphan；`elevator_test4` 3 连通块。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。
  落点区域在井道包围盒内且 z ±30；先离线预检，再进游戏确认 16 行告警消失。

## R436 剩余源码通读（已收口 2026-12-06 03:21）

- 新增：`tool\r436_symbol_scan.py`、`tool\r436_fgd_catalog.py`；
  `reports\r436_src_rest_study.md`、`r436_engine_entities.json`、`r436_fgd_catalog.json`、`r436_map_entity_check.json`。
- 校验：16 图 18,591 实体，非法类 38（nav_mark_walkable 18 / camera 12 / weapon_ammo 8）。
- 键级：fadedist 2,506 应改 fademindist/fademaxdist；fogenable2/nearz/maxdistance/suncolor 无效；
  itemN 合法；uniformscale/modelscale 高概率无效（待 A/B）。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。
  P1 雾键迁移；P2 scale A/B（同机位两张实拍）。

## R437 源码结论落地（已收口 2026-12-06 03:39）

- 源头：`make_maze_alone.py` 弹药 2 处改 `weapon_ammo_spawn`；`coord2map.mjs`、`patch_elevator_gen.mjs`
  删除 `nav_mark_walkable` 假种子；30 个脚本 35 处 `fadedist`→`fademaxdist`。
- 新增：`tool\r437_fix_sources.py`、`tool\r437_vmf_hygiene.py`、`reports\r437_fix_landing.md`、
  `reports\r437_vmf_hygiene.json`、`reports\r437_map_entity_check.json`。
- 16 图清洗：弹药 8、种子 18、fadedist 2,506、雾 24、影子 6、太阳 9；备份 `D:\L4D2_Work\R437_vmf_backup`。
- 复检：非法类 38→0（camera 12 按编辑器实体豁免）；非法键 10,519→7,974；实体 18,591→18,573。
- maze 重建：VPK 60,770,473 B 已装；smoke 3/3 `bad=[]`（`r339_r437_maze_smoke.json`）。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。
  `uniformscale/modelscale` 做同机位 1×/2× A/B；核对 VPK 体积差 4.47 MB 的条目去向。


## R449 收口（2026-12-06 12:52）

- 主线：M3-02 电梯独立竖井——wheat c2 样板用「凸棱柱开洞」把轿厢柱内 18 个楼板/踏步刷体切出 160×160 竖井通道。
- origin 实证：给 func_elevator 加 origin 后 BSP 模型包围盒由世界坐标变为 (-128,-128,-3)~(128,128,16)，世界位置不变 → MoveTo 可安全使用绝对楼层语义。
- 切洞结果：切 18 个刷体（其中 5 个 2D 完全落入洞口、整块删除）、新增 25 solid、world solids 1,394；VMF 3,599,625 B（+10,339）；洞口 z=545/600/700/735/750/800/830/870/885 九档逐点验证全空。
- 编译：BSP 24,180,076 B，vbsp/vvis/vrad 退出 0；日志 0 leak / 0 ERROR（噪声 5 条 node without a volume、1 条 small block heap，与基线一致）。
- NAV：两遍（首遍 nav_generate 改写 BSP +1,492,664 B，脚本自动重跑对齐）；NAV 3,672,395 B sha A30309BE2BA55509159B9E50FD0C05D7D239687F262192409406E2B4DC326151，工程/游戏 BSP+NAV 双同哈希。
- 游戏侧：loose BSP+NAV 装入 maps 后 smoke 载入成功、bad=[]、console 7,052 B，`has no matching navigation areas` **0 行**；截图 D:\L4D2_Work\shots\r339_all15_wheat_r425w_c2_holes.png（1,773,703 B）。
- 回收站（只记录不代清）：C 401 文件 / 45,601,083 B；D 388 文件 / 1,011,320,187 B（Shell COM 实取 12:51）。
- 收尾：11 个临时移走的 addons VPK 全部还原（*.navhold=0）、进程 0、哨兵干净；loose 测试文件保留在 maps 供下一轮实动测试（唯一图名，不与任何 VPK 冲突）。
- 未完成（事实）：仅证明「载入无告警」，未做电梯实际升降；洞口顶部无护栏/井壁；切洞与 origin 尚未并入 tool\coord2map.mjs；现役 addons 包仍是未切洞版本。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。


## R450 收口（2026-12-06 13:23）

- **实动测试方法**：给切洞版 VMF 临时注入 `logic_script`（vscripts=r450_elev_probe，id 20001，+107 B、纯 LF 不变），VScript 把主机放进轿厢后 `EntFire elevator_0 MoveToFloor top/bottom`，每 4–5s 采样轿厢 origin 与玩家 z。
- **PASS 证据**：`R450_ELEV_RESULT PASS final_z=540 final_x=-2585.73 final_y=-1906.91 player_z=556.031`；上行采样 540→646.15→813.35→890，下行 890→816.85→684.85→553.05→540；全程 x/y 恒定（零水平漂移），玩家 z 556→906→556 随行；`bad_console=[]`。JSON：`reports\r450_elev_probe.json`；截图 `D:\L4D2_Work\shots\r450_elev_inside.png`（516,917 B）/ `r450_elev_final.png`（1,148,353 B）。
- **v1→v2 修正（实证）**：Squirrel 无 `Math` 命名空间（`fabs` 才行）；350u 行程实测约 21s（≈16.7 u/s），判定窗口从 14s 放宽到 27s。v1 已抓到上行 540→890、x/y 零漂移、玩家 906，仅判定表达式报错。
- **生产化**：撤掉探针实体恢复纯切洞 VMF（3,599,625 B）干净重编，BSP 24,180,076 B（vvis/vrad 0，日志无 leak/ERROR）；NAV 3,672,395 B 头对齐到新 BSP；wheat 战役包重打 **80,204,652 B** 已装 addons（11 包、0 navhold）。
- **包内 smoke**：`all15_wheat_r425w_c2` loaded=true、`bad=[]`、console 8,131 B、`has no matching navigation areas` **0 行**；截图 `D:\L4D2_Work\shots\r339_all15_wheat_r425w_c2.png`（1,765,214 B）。噪声仅 20 条 spawnpoint + 1 条 stringtable（已知）。
- **回滚点**：`D:\L4D2_Work\R450_backup\`（before_probe VMF、pre_pack 三件套、`all15_wheat_r425w_campaign.before_r450` 81,542,908 B）；探针实体可用 `tool\r450_add_probe.py` 复现。
- **未完成（事实）**：洞口四周无护栏/登乘门槛板（玩家可从楼层落井）；切洞+origin 仍是「后处理脚本」，未并入 `tool\coord2map.mjs` 生成链；wheat c3 顶层虚构标高与 metro c2 未处理。
- 回收站（只记录不代清）：C 11 文件 / 180,889 B；D 6 文件 / 6,616,075 B（Shell COM 实取 13:22）。
- **补记（轿厢构成审计）**：func_elevator 只有 2 个 solid——128×128×16 开放平台（z 540–556）+ 256×256×2.5 碰撞垫（z 537–539.5），**没有四壁、没有门洞**；平台顶 556 比楼板顶 540 高 16u，平台边 ±64 与洞口边 ±80 之间有 16u 环缝。按钮/控制器均无 origin 键，登乘侧不能从 VMF 推断。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R451 收口（2026-12-06 13:30）——接力轮（R450→R451）

- **生成器补 origin**：`tool\coord2map.mjs` 的 func_elevator 块新增 `origin` 键（z 取厢体底面 `_ez0`），+628 B，`node --check` exit 0。用一次性名字 `r451_originprobe` 重生成三关（c1 1,437,335 / c2 3,590,023 / c3 4,181,013 B，纯 LF），c2 的 func_elevator 实读 `origin "-2585.73 -1906.91 540"`、top 890 —— 与现役 c2 完全一致，证明坐标可复现。
- **通用切洞工具**：新增 `tool\r451_cut_holes.py`（从 func_elevator 的 origin 取井位，`--half` 默认 80，z 范围 bottom+1..top-1，凸棱柱四边裁剪，全中文注释）。在全新生成的 c2 上：18 切 / 0 跳过 / +25 solid / 3,590,023→3,601,029 B（Δ+11,006 B），与 R449 手工切洞同规模。
- **构建器接线**：`tool\build_type_campaign.ps1` 新增 `-CutElevatorHoles`（默认关，15 图资产不受影响）；`r451_holeprobe` 实测 c2 复现 18 切/25 solid；c3 切 96 块（+172 KB），因竖井穿过楼梯段，属大改动。
- **未验证/风险**：c3 的 96 切会切开大量踏步，且 c3 top=1038 仍是虚构标高（R448 结论）；本轮未编译、未进游戏、未跑 NAV/smoke。生产 15 图与 addons 零改动。
- **链路终止原因**：剩余动作（编译+NAV+smoke 复测、护栏施工）都需实机且受单编译/单实例安全门约束，不在本链路预算内。
- **备份/暂存**：`D:\L4D2_Work\R451_backup\coord2map.mjs.before_origin`（593,573 B）、`gen_probe.out`、`gen_hole_probe.out`；`D:\L4D2_Work\R451_gen\`（探针 VMF）。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R452 收口（2026-12-06 13:50）——接力轮（R451→R452）

- **生成器补 256 碰撞垫**：`tool\coord2map.mjs` 的 func_elevator 改用 `brushEntityMulti`，同一实体挂 2 块 solid——128×128×16 平台 + 256×256×2.5 碰撞垫（z = 厢底-3 .. 厢底-0.5，材质同平台 metal/metalwall003a）。实体块实测 2 块 solid、`origin -2585.73 -1906.91 540`、z537 存在。
- **验证链（r452_padprobe_c2）**：生成（-CutElevatorHoles，18 切/0 跳过/+25 solid，VMF 3,602,699 B）→ 编译 BSP **24,433,556 B**、vvis/vrad 均 0、0 leak（日志唯一 ERROR 为已知 FindPortalSide 抑制噪声）→ nav_generate 两遍对齐，NAV **3,708,348 B**、工程/游戏 BSP+NAV 同哈希。
- **关键结果**：最终 navgen 日志 `has no matching navigation areas` = **0 行**、`Floor` = **0 行**；对照 R451 无垫版本同一位置为 **7 行**（`Floor 1 top ... at 540`）。→ 电梯顶层解析错位的根因在生成器层闭环。
- **噪声**：console 40 条 `Invalid counterterrorist spawnpoint`（R284 已认定引擎噪声，BSP 内 0 命中）+ ChromeHTML 访问提示，无 FATAL/Engine Error。
- **未做/风险**：未做游戏内 smoke 与实动复测（本轮只到 NAV）；c3 仍会切 96 块（楼梯段被打穿）未审；现役 15 图与 addons 零改动。
- **链路终止原因**：55 分钟预算到点（13:04→13:50），且下一步 smoke 需再起游戏实例。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R453 收口（2026-12-06 14:17）

- 单图 smoke：r452_padprobe_c2 loaded=true / bad=[] / console 7,022 B / 电梯告警 0 行 / 截图 1,774,583 B。
- 进现役：生成器版 c2（BSP 25,926,192 / NAV 3,708,348）替换 ALL15_gen\wheat 并重打包 **81,986,721 B** 安装；包内 c2 smoke 告警 0 行、截图 1,777,566 B；备份 `D:\L4D2_Work\R453_backup`。
- c3 审计：96 切 / 5 整块删除；柱心实心段 258–366、446–454、542–558、686–702、830–846；最近 nav 3,400u → 装饰塔，物理上无楼层可停，需改址或建顶层平台（M3-02b）。
- metro c2 审计：25 切 / 5 整块删除；bottom -764、top -270（全图 0 nav）；柱周真实楼层 nav 在 -637/-645/-676/-724（最近 28u）→ top 改成最近真实楼层即可可停。
- 新工具：`tool\r453_c3_cut_audit.py`（只读审计，支持 --origin/--top）；报告 `reports\r453_c3_cut_audit.json`、`reports\r453_metro_c2_cut_audit.json`。
- 未做：c3/metro 未编译；护栏未施工；c1/c3 现役仍旧代次。
- 链路终止原因（26.4②）：4 个子项闭环，context 已长，改 top + 重编 + navgen 留给下一轮。


- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R463 收口（2026-12-07 20:40）

- 工具：`tool\r463_gate_chain.ps1`（全中文注释）——闸门 + 编译 + navgen 串成一条可复跑链，任何一步失败即 throw，finally 还原 addons。
- 干净跑证据：编译 2 次（BSP 25,360,268 / 25,295,652，vvis/vrad 全 0）；navgen 4 遍（每轮 2 遍内部对齐）；体检 2 次（第 1 轮 exit=3 unusable、第 2 轮 exit=0 无电梯）；删电梯 1 次（17 块、Δ-29,542 B）。
- 最终产物：`D:\L4D2_Work\R463_gen\all15_wheat_r463c_c3.vmf` 4,163,049 B / SHA 5F94D4AD92D2B33345A2531CC10C6CA59411F3DB34F001FCE01AD64AAFB74940；BSP 26,789,148 B；NAV 4,173,157 B（sha 34F10513…）。
- 证据链闭合：删电梯后**真正重建**的 NAV 两遍日志（`navgen_…_203205.log` 188 行、`navgen_…_203611.log` 179 行）Floor=0 / no_matching=0；对照 R460 同图带电梯 13 行。
- 未核差异：本轮删电梯产物 4,163,049 B，比 R461/R462 同源删除的 4,163,168 B **少 119 B**（输入 VMF 也不同：4,192,591 vs 4,192,710）。要断言原因需做块级 diff，本轮未做。
- 未做：wheat c2「可用路径」未在链上跑（只该跑编译+navgen+体检、不删）；`build_type_campaign.ps1` 的 `-DropUnusable` 仍待标注「仅人工确认」。
- addons 收口：11 个 VPK / 0 个 `.navhold`；战役包 `all15_wheat_r425w_campaign.vpk` 81,606,065 B 未动。
- 回收站（只记录不代清）：59 项。

- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R464 收口（2026-12-07 20:56）

- 分支覆盖：闸门链在现役 wheat c2 上跑「keep」路径 → `pass_clean`、VMF 字节零改动（SHA 204A735D… 进出相同）、编译 1 次 / navgen 1 次 / 删电梯 False、两遍日志 Floor=0 no_matching=0。对照 R463 的 c3「drop」路径 `pass_clean`。两条分支都有干净证据，M3-02b 的工具链验证可视为闭合。
- 119 B 结案：同输入下 `r461_drop_unusable.py --apply` 与 `r462_nav_gate.py --apply` 产物**逐字节相同**（4,163,049 B / SHA 5F94D4AD…，17 块 / Δ-29,542）。R462 的 4,163,168 来自另一代输入（4,192,710 B，Δ 同为 -29,542），不是回归。证据 `reports/r464_deleter_equivalence.json`。
- 加固：`-DropUnusable` 启用即打三条黄底告警；`r463_gate_chain.ps1` 新增 `-Round` 参数（原先写死 R463）。
- 副产品现场：`D:\L4D2_Work\R464_gen\`（c2 探针 BSP 24,192,312 为 -fast 档，仅供体检，不入交付）；`eqtest_r461.vmf` 为等价性实验产物。
- addons 收口：11 VPK / 0 navhold；现役 15 图与战役包 81,606,065 B 未动。
- 回收站（只记录）：待本轮末实测。

- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R465 收口（2026-12-07 21:03）——M3-02b 关闭

- 实证（负结果，重要）：错误 `--door-side -y` 会被**静默接受**并改写文件（c2 Δ+1,635 B）；四向 floor_probe 在 c2 上 12/12/12/12 平票 → 地板长度既不能选侧也不能验侧。
- 根因：补井壁前输入 VMF 四侧都无遮挡，门面在本几何中不可观测，属生成器构造不变量（`_ecx = holeX1 - 72`）。
- 改动：① `auto` 拒绝（exit=1）；② 显式侧 floor=0 拒绝；③ 报告增 `door_side_source` / `door_side_floor_len`；④ 新增 `tool\r465_door_selftest.py`（5 项断言）。
- 验证：自测 5/5 PASS；生产调用点 `build_type_campaign.ps1` 固定传 `+x`，不受影响；三个 import 复用方照常。
- **M3-02b 关闭**：闸门链 drop/keep/no-elevator 三分支均有 pass_clean 证据；删除器同输入逐字节等价；门面判定从「静默猜」升级为「显式 + 自测守门」。
- 边界：现役 15 图 / addons（11 VPK、0 navhold）/ 战役包 81,606,065 B 零改动。
- 回收站（只记录）：78 项。

- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R477 收口（2026-12-09 17:18，中断）

- 海面 Water 材质与 c1 样板已落地（BSP 4,177,528 B，日志 0 错误）；A/B 证明关 HDR 更差，白天空疑为天空盒贴图偏亮。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R478 收口
- 本轮产出：海面三机位实拍（D:\L4D2_Work\shots\r478_sea_v3），定性两条硬结论（启动参数致黑屏 / noclip 切换），水材质配方按官方 Water 原文补全并做过红色标记验证。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R479 收口
- 本轮：加了 water_lod_control（12000/20000）并编译 r479s c1（0 错误），海面仍平坦；官方水材质逐键比对无缺项。
- 最弱项：cruise 海面观感（G-01 未达成）。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R480 收口（2026-12-09 18:36 起，Get-Date 实取）
- 六条摘要：①海面「平色布」的根因找到了三层（自制天空盒 HDR 解码失真 / 雾色近白 / 自带水法线全是高频噪声），不是材质缺键，也不是 cheap water。②自制天空盒已判死，cruise 改回官方等长天空名 `sky_l4d_c1_2_hdr`（16 字符，BSP 实体块长度不变）。③雾色 186/205/220 → 148/158/170，fogstart 800、maxdensity 0.55。④新建低频涌浪法线 `coord2map/ocean_swell_normal.vtf`（512×512，1,048,679 B），uvscale 定在 3.0、bump 5.0、reflect 0.62、skyboxonly 0。⑤`all15_cruise_r480b_c1` 重编完成，leak/Error/FATAL/unbound/Missing 命中 0。⑥L4D2 没有 r_water* cvar，别再在这条路上花时间。
- 量化：S2 开阔海同机位，平均亮度 189.7→109.0、过曝裁剪率 35.00%→0.02%、饱和度 0.146→0.302；涌浪版边缘密度 0.012→0.018（来源 `tool/r475_aesthetic_ruler.py`，JSON 在 `D:\L4D2_Work\reports\r480_ruler_sky.json`、`r480_ruler_swell.json`）。
- 最弱项：水体仍缺「涌浪几何起伏 + 船体接触泡沫」，靠法线与雾只能做到「有纹理的海」，离「有体积的海」还有距离。
- 覆盖率：cruise c1 已按 r480b 代次重编并实拍；c2/c3 正在同代次重编。
- 归档指针：历史见 `D:\L4D2_Work\archive\r88_state_history_r89_r284.md`；本轮细节见 plan 尾部「## R480 收口」。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R480 收口（第二轮补记，2026-12-09 19:00-20:40）
- 本轮补上两件事：①cruise 三关 NAV 全部生成并双侧哈希一致（c1 r480b NAV 558,736 B / c2 558,348 B / c3 374,493 B，exit 0）；②color_correction 的 `Missing` 修好——路径必须写全 `materials/correction/cc_c1_main.raw`，改写后 console.log 里该告警归零。
- 新实测证据：`$fogcolor` 在 `$fogenable 0` 下仍参与水面着色，改成场景雾色 148/158/170 会让整片海变灰白平板（两轮复现），回改 40/92/112 立刻恢复。
- 深海配色定版：reflect 0.50 / reflecttint 128,158,172 / refracttint 42,66,78；量化与上一版持平（`D:\L4D2_Work\reports\r480_ruler_deepsea.md`）。
- 产物：`all15_cruise_r480c_c1`（4,176,792 → nav 后 5,668,584 B + NAV 558,761 B）、c2/c3 为 r480b（5,495,120 / 5,359,168 + NAV），全部装回 `left4dead2\maps`。
- 最弱项：海仍是「贴图化水体」，没有几何起伏与船体接触泡沫；c2/c3 尚未套 LUT 修复。
- next_action：R487 立「海天线与接触泡沫」批次（G-01 第二子项）——①先把海面扩到与天空盒墙齐平（`gen_cruise.mjs` 的 `box(-3600…)` 改 ±4000，天空盒墙不动），编译 c1 拍 S2 对照，看硬边是否上移；②再在船舷水线做 8–16 单位高的「海雾带/泡沫带」：自制竖版渐变 UnlitGeneric（alpha 淡出）+ 沿船舷的低面数条带（贴水面 +2 单位），用 `r486_vmt_patch.py` 与 `r480_swell_vtf.mjs` 同款工具链生成贴图；③`$reflect2dskybox 1` 只允许与 `ocean_swell2_normal`（低频缓坡）同时上，单独上会把水面打碎成蕾丝（F1 证据）。

## R488（2026-12-10）邮轮外部体量扩建

- 诉求：船太简陋 → 更大 / 更多细节 / 更复杂结构。
- 做法：`tool\gen_cruise.mjs` §7 重写（7a 船首锥形艏部+舷墙+锚+艏旗杆 / 7b 尾横梁+尾封板+尾泳池+跳板+名牌 /
  7c 艏部直升机甲板 / 7d 水线带+两排真舷窗+散步长窗+甲板阴影线 / 7e 三级退台上层建筑+三面窗带+桥翼+雷达桅杆 /
  7f 四条 720×208 救生艇+吊架 / 7g 天窗+通风筒+缆桩 / 7h 阳台挑檐+球鼻艏）。
- 船长 5,120 → 6,640（球鼻艏到 3,560）；最高点 1,280 → 1,360。
- 坑 1：prism 顺时针 → vbsp `no visible sides` → 引擎报 `coordinate extents are too large`（误报）。
  已加 `ccw()` 统一点序，重编后 0 条。
- 坑 2：`glass/urban_glass_03` 在 5u 薄板上等于透明，舷窗全看不见 → 改「白框 + 深色金属窗芯」。
- 坑 3：`deck_wet.vmt` 的 `$color` 是死键（+2 级），已还原。
- 读数：BSP 5,513,432 → nav_generate 后 7,005,228 B；NAV 976,802 B；faces 2,904；leak 0。
- 实拍：`D:\L4D2_Work\shots\r488_ship6\frames\`（六机位）；对比基线 `r487_final\frames\S3_aerial.png`。
- 未完成：c2/c3 未重建；船壳材质仍偏「水泥感」；甲板偏黑；海天线硬切（G-01 子项二）。
- 报告：`reports\r488_ship_detail.md`。

## R489（2026-12-10）邮轮视觉批次：紫棋盘修复 / 船壳钢板方向 / 甲板提亮 / 海天线两连败

- 用户新指令：一批里必须完成多个指标，不要只做一两项就下一步；列的下一轮不许拖。
- M0 海面紫黑棋盘（r489a 实拍回归）：根因是 R488 清掉 `coord2map/sea_haze.vmt/.vtf` 后，
  gen_cruise 里 R487 的 4 面雾带 `func_brush` 还在 → 缺材质粉紫棋盘。加 `USE_SEA_HAZE=false` 停用，
  笔刷 2,880→2,856，BSP 5,510,948→5,498,468。S2 横带消失。
- M1 船壳「水泥/木板」：换材质无效（074a 是竖向条纹板，逆光把白船读成褐灰，已撤回）。
  真解在 UV——`vmf.mjs` 的 `axesFor()` 加 swap、`prism/box` 透传 `mats.uvSwap`、生成器加 `WALLH()`，
  套到两舷/首尾端壁/艏部棱柱/艉封板/两级上层建筑。梯度比 S1 1.94→0.50、S3 0.80→0.52（<1=水平钢板列）。
- M2 甲板偏暗：`$color2` 是活键（与 R488 的 `$color` 死键不同）。2.0 时 86.5→97.9；2.4 时 98.3（近饱和）。
  判据 100 差 1.7。
- M3 海天线：两次失败并记档。①env_fog 收紧（1800/5200/0.85）→ 跳变 61→72 更硬，且 4 km 外船尾糊白；
  **env 雾不作用于 Water 着色器**。②Water 自带 `$fogenable`（2600/5000/{150 164 174}）→ 天缝没了
  （158→165），但整片水洗成 165 灰（近水 174），是全局洗色不是距离渐变；`$lightmapwaterfog 0` 同样均匀。
  两条路全回滚（env 雾 1500/14000/0.7；ocean_deep 2,105 B / sha256 8934a6c16f2fc8dd）。
- M4 三关重编 + NAV：c1 5,509,212 → NAV 976,817（sha 37E26537…）；c2 5,335,600 → 6,827,436 / NAV 881,229
  （sha BD945848…）；c3 5,196,820 → 6,687,756 / NAV 706,145（sha 80EF2B59…，r489c 轮）。三关 leak 0。
- 下一轮（按用户「不许拖」要求，直接按顺序做）：
  1) 海天线改几何法：水缘内侧立「贴水色渐变」实体薄墙，或把天空盒墙脚压到水面下 200，让水接到雾色底边；
  2) 自造 `coord2map/hull_plate.vmt`（白漆底 + 水平板缝 + 水线脏污），替掉 stock metalwall；
  3) 甲板补最后 1.7 级（换更亮甲板材质或环境光 A/B）；
  4) c2/c3 六机位实拍 + 补 `correction/cc_c2_main`、`cc_c3_morning` LUT。
- 报告：`reports\r489_hull_deck_horizon.md`；实拍 `D:\L4D2_Work\shots\r489_final\frames\`（对比 `r488_ship6`）。

## R490（2026-12-10，多指标批次：钢板 + 海天线几何法 + 三关全链）

- 用户指令：继续完成多个任务，尽力跑，不要只做一两个就下一步。
- M1 海天线（几何法，成立）：水缘内侧 3904~3920 立 4 面 UnlitGeneric 渐变墙（z −110…+356，贴图 `coord2map/sea_gradient` 4×256）。
  三次实拍定版：r490a 倒置（跳变 65.5）→ r490b 光翻贴图仍 62.0 → r490c 用 `vaxis` texel 偏移把第 0 行钉在水线，且南北墙
  ±54.4 一次编译判别 → **+ 号正确**（北墙 − 号露硬边）→ r490d/e 把渐变到顶提前到 t=0.64、以上铺平天色。
  **S2 跳变 41.8 → 13.2 级**（c2 14.2 / c3 12.3）。
- M2 船壳钢板（自造材质，成立）：`tool\r490_mats.mjs` → `coord2map/hull_plate`（1024×512 白漆底 + 每 1/6 一条水平板缝 + 1 道纵焊缝 +
  纵向雨痕 + 水线锈污；`$phong 14/0.85` + `$envmap env_cubemap`）。`WALLH` 去掉 R489 的 `uvSwap`、改 `uv 0.75`（板缝每 64 单位）。
  r490d S1 曾读成「水泥砌块墙」（缝 6px 太宽且每行一样深），改 3px + 行号抖动 ±18 后消除。横/纵梯度比 S1 0.71 / S3 0.58。
- M3 VMF 写出器：`vmf.mjs` 的 `uaxis/vaxis` 第 4 个数（texel 偏移）打通（`axesFor(n,uvScale,swap,vShift)` → `side(...,uvShift)` → `prism` 读 `mats.vshift`）。
- M4 三关重编 + NAV + 部署：c1 5,175,224 → 6,667,016 / NAV 976,802；c2 4,998,752 → 6,490,588 / NAV 881,229；
  c3 4,849,636 → 6,340,572 / NAV 706,145。三关 leak 0、无 no visible sides，已部署进游戏 maps。
- M5 c2/c3 六机位实拍（R489 只拍过 c1）：`shots\r490e_c2`、`shots\r490e_c3` 各 6 张；读数 c2 S2 14.2 / 比 0.73·0.91·0.60 / 甲板 99.7，
  c3 S2 12.3 / 比 0.72·0.92·0.59 / 甲板 93.3。
- 附带核实：`materials\correction\cc_c1_main.raw`、`cc_c2_main.raw`、`cc_c3_morning.raw` **全部存在（各 98,304 B / 32³ RGB）**，
  R489「c2/c3 缺 LUT」的判断不成立，不需要自造 LUT。
- 下一轮清单：①海天墙顶边在高机位读出「远岸」（c3 的 S4 最明显）→ 降墙顶到 +120 或做起伏岸线；②甲板差 1~2 级到 100，
  `$color2` 已近饱和，需换自造亮甲板底图；③c3 烟囱间距与 c1/c2 不一致；④R488 扩建版仍未验收。
- 报告：`reports\r490_ship_horizon.md`；实拍 `D:\L4D2_Work\shots\r490e\frames\`（含 r490a~d 的失败链）。

## R491 收口摘要（2026-12-10 19:10）
- 已完成：邮轮船用细节 4 类（舷梯/锚链筒+链/烟囱汽笛/尾旗杆，+24 笔刷）、甲板底图提亮（S3 deck c1 89.2 / c3 97.2）、烟囱位置单一真源（c3 改 3 根）、三关重编+NAV+双端同哈希。
- 未完成：甲板判据 100 仍差（c1 −10.8 / c3 −2.8）；「远岸」仅在航拍机位可见，根治需放大世界（未做）；c2 本轮未拍六机位。
- 风险：R488 扩建版用户始终未验收，本轮细节均建在它上面（MAT 与 7i 可独立回滚）。
- 台账：queue/plan/state 均已回写；R491 锁已释放。
- next_action：做「世界放大到 9000」判别试验（SKY_HALF/SEA_HALF 4000→9000，一次编译 + S2/S3/S4 三机位），验证「远岸」横带是否消失、天空盒投影是否变形。

## R491f 收口（2026-12-10 19:50）
- 目标：根治「远岸」横带。真因=渐变墙立面（高 356）在 9000 外被压成 4–8px 横带，比落日侧天空暗 20–30 级。
- 解法：SKY_HALF/SEA_HALF 4000→9000；USE_SEA_GRAD=false（拆掉 4 面墙）。
- 判别：r491c（4000+墙）→ r491d（9000+墙）→ r491e/f（9000+无墙）；S3 夹层 band 45→6→6px，S2/S4 肉眼横带消失。
- 生产：c1 12,117,268/987,726、c2 11,938,444/893,107、c3 11,833,672/755,960；nav_pass 2 / bsp_delta 0；六文件哈希 SAME=True。
- 尺子：r489_measure.py 新增 band_scan（夹层厚度）；horizon_jump 对真地平线会「变差」（52.5），是假信号，已写明只作报警用。
- 报告：reports\r491f_sea_horizon_fix.md；截图：D:\L4D2_Work\shots\r491{f_c1,r491d,r491e,r491f_c2,r491f_c3}。
- next_action：重定甲板 M1 基线（ROI 随地平线偏移，原 100 阈值失效）+ 把 band_scan 的 S2 档改「颜色偏离」。

## R492 收口（2026-12-10 21:00，用户本轮指令：“优化”）
- 【重要】甲板判据 100 作废：旧 ROI (400,175,900,215) 上沿落在天空，读数 86.8 里三成是天空；真甲板 54.3。历史「差 2.8 到 100」全部作废。
- 甲板贴图重写（错缝/板间色差/长木纹/底 41→50）；进游戏只 +1.1 级（lightmap 压死）。
- $color2 2.4→2.15→2.55：新 ROI 54.3→55.4→57.6，已吃满。
- 新增 S7_deck 人眼机位（F5，pos -400 -420 700 / ang -10 0 0），首次拍到玩家尺度；暴露烟囱像铁罐、栏杆像白棍、花槽像白纸盒。
- 未改 BSP，三关仍 R491f 定版（12,117,268 / 11,938,444 / 11,833,672）。
- 报告：reports\r492_deck_metric_fix.md；截图：D:\L4D2_Work\shots\r492_deck*。
- next_action：按报告第六节推烟囱造型（四等径圆柱 → 三主两辅 + 黑顶环）与栏杆系统（扶手管+密立柱+踢脚板）。

## R498 收口补充（NAV 单遍）
- next_action：机器空闲（无 left4dead2 / vbsp / vrad 残留）时，用 pwsh -NoProfile -File tool\nav_generate_map.ps1 -Map all15_cruise_r497_c1 -SkipPass2IfGeometrySame 跑一次，确认日志出现 NAV_PASS2_GATED= 与 
av_pass 1、sp_delta 仍约 1.49 MB；随后 	ool\r478_sea_shots.ps1 实拍一次确认能进图、BOT 能出门。通过后再把该开关设为默认（15 图 NAV 预估省约 100 分钟）。

- next_action：把 tool\nav_reuse_or_generate.ps1 挂进 build_all_15maps.ps1 的编译段之后（每图编译完立即分流），跑一次全员构建，统计 NAV_REUSE / NEED_NAVGEN 计数，验收 G-10③。

- next_action（R503）：单图验证 -PublishBaseline（跑一次引擎生成 → 发基线 → 改纯视觉细节重跑），确认第二次走复用；随后把 nav_trouble_report 挂成质量闸门。

- next_action（R503b）：G-10 已闭环；下一步①把 nav_trouble_report 挂成闸门并在真会话里抓输出；②图名稳定化（吃到批量复用收益的前提）；③修 wheat_c2 换关指错图。

- 2026-12-10 22:40 next_action=R504 已提交（3701f28）；下一目标=按 r504_visual_audit_queue.md 从 V-03 起做氛围（纯实体改动，可复用 NAV），V-01 3D 天空盒另起一批统一重算基线。

- 2026-12-10 23:30 next_action=R505 已提交（31630cf）：maze 三关 env_fog_controller 落地（BSP 实体块与 vbsp 日志双向确认），LEAFS 移出几何白名单。下一目标=先建「可靠机位」再谈视觉验收：setpos 瞬移实拍全黑（leaf/PVS 空洞，HUD 正常），改用 VMF 预埋 point_viewcontrol + ent_fire 切机位；有了它再回头验收雾，然后 V-02 补 env_sun（显式关 sprite）。

## 2026-12-11 01:20 · R505 补充：HammeRR 离线相机跑通
- 截图里的「Hammer Pro」查证不实（无此 Source 编辑器）；真实项目是 HammeRR（nikooo777/HammeRR，Rust+wgpu+MCP，566 工具）。
- 三条硬坑全解：①命令行传 VMF 会开成空文档，改 MCP `open_document`；②我们的 VMF 对象 id 重复（7974 个 id 仅 6373 唯一），HammeRR 拒收 → 新增 `tool/vmf_renumber_ids.mjs`；③L4D2 材质在 pak01 VPK 里，视口全棋盘格 → 新增 `tool/hammerr_extract_mats.mjs` 抽出 VMT/VTF 组内容包。
- 结果：maze c1 离线出图带正确贴图（875 world brushes / 70 brush entities / 469 point entities），单次启动到出图约 20 秒，不必进游戏。
- 未通：`fog_preview` 能 prepare 成功（`environment_ready:true`，需去掉 toolsplayerclip 的 `%compilepassbullets`），但 render_view 不合成雾，四张对照图逐位相同 → 雾/光观感仍须游戏内实拍。
- 提交 `292a840`；报告 `reports/r505_hammerr_offline_camera.md`。

## 2026-12-11 · R508 收口：metro c2 定案 + A3 100%

- metro c2 的 vbsp 0xC0000005 是**编译器不稳定**：同文件三次跑崩两次成功一次，单线程也崩；切洞前后两版都崩；1,949 个刷体无退化几何。已在 `build_stage_compile.ps1` 加 `-VbspRetries`（只重试 0xC0000005）。
- A3 判据达成：15 图两遍冷构建，几何哈希 15/15 一致（100%，阈值 90%），两遍 BSP 字节数 15/15 相同；两遍墙钟 728.8 s / 724.3 s。
- VVIS++ `-fast` 同源闸门：maze_c1 不漏簇（PASS），highrise_c1 漏 3,553/3,769 簇（FAIL）→ 保持默认关闭，禁止用于高层图。
- next_action：转入**构建管线提速**——先把 `tool\nav_reuse_or_generate.ps1` 接进 `build_all_15maps.ps1` 的编译段（R498 已实现、未接线，全量构建每图省约 6–7 分钟）；再查 wheat 三关 vrad 203 s、island_c3 vrad 49 s 为何偏慢。

## 2026-12-11 · R509：管线内容哈希缓存

- `build_stage_compile.ps1` 加 `-SkipUnchanged`：VMF 指纹不变就跳过 vbsp/vis/vrad。实测 2 图首编 93.1 s → 无改动重跑 0.14 s；改一字节只重编该图（15.65 s）。
- 默认关闭；已知取舍：只认 VMF 字节，不认 `.assets` 目录变化。
- next_action：把 `-SkipUnchanged` 接进 `build_all_15maps.ps1`（默认关），并把 `.assets` 目录 mtime/哈希纳入指纹；之后再谈 NAV 复用接线。

## 2026-12-11 · R510：类型级缓存接进 15 图入口

- `build_all_15maps.ps1` 加类型级缓存（输入指纹=源码树+参数），`build_type_campaign.ps1` 加 `-SkipUnchanged` 三阶段缓存（含 assets 指纹与 vbsp 重试）。实测首轮 796 s → 复跑 1.01 s（15/15 图命中），默认路径行为未变（maze 45.8 s 真编、0 边车）。
- 已提交（见下条 git log）。报告 `reports\r510_pipeline_cache.md`。
- next_action：①把 `-NavReuse` 透传进 `build_all_15maps.ps1`，让 15 图全量带 NAV 时每图省 6–7 分钟；②用 `-ManifestPath` 重新生成现役 `build_manifest.json`（本轮首版测试曾覆盖它）；③NAV 0/15 仍是可玩性最大缺口，A4 九图 NAV 体检待跑；④G-06 metro c2 电梯门面（随机布局下 floor_probe=0.0）单列跟进。

## 2026-12-11 · R511：HDR 版本字定案（15 图此前不可加载）

- 事故与修复：R507 的 LDR→HDR 补齐把 LDR 的版本字搬进 HDR 槽，引擎 `Host_Error: Invalid worldlight lump version`；已修 `tool/bsp_ldr_to_hdr.mjs`（HDR_FOURCC 期望表 + 幂等判据纳入 header）。
- 验收：15/15 版本字合格；15 图重建 13 分 21 秒、编译日志 0 leak/0 Error/0 FATAL；load smoke 14/15 可加载（metro_c3 报 stringtable 字典缺失，单列）。现役清单 → `_r511\build`。
- navgen 受阻于环境：cfg 能被 +exec 读到，但 SendInput 返回 0、keybd_event 也无 echo → 需用户在场且桌面未锁定再跑。编排器 `tool/r511_navgen_batch.ps1`、加载冒烟 `tool/r511_load_smoke.ps1` 已入库。
- next_action：①用户在场时跑 9 图 navgen（island/metro/highrise ×3）并出连通性体检；②metro_c3 字典缺失立案（查 pakfile 内嵌资源/stringtable 参数）；③把 load smoke 纳入每批构建的固定闸门；④仍欠：-NavReuse 透传、G-06 metro_c2 电梯门面。

## 2026-12-11 · R511 补记（本轮结束时的未完成状态，务必先读）
- 事故链：R511 第一次干净重建（05:47–06:00，batch 20261211-060032）后做了 15 图加载冒烟（14/15 通过，metro_c3 报 stringtable 字典缺失）。随后为「把现役清单指回本批」又跑了一次带默认 ManifestPath 的构建——因中途改过 tool/*.ps1 导致类型缓存失效，这次变成全量重建（06:16–06:25），覆盖了 island×3 / wheat×3 / highrise c1-c2 的已验产物。
- 因此：`D:\L4D2_Work\_r511\build` 现在是「05:47 批 + 06:16 批」混合目录，冒烟结论只对 05:47 批成立，不能直接套到混合目录。`reports\build_manifest.json` 记的是混合目录（15 张、batch 20261211-060032），下一轮必须重扫/重建后再定版。
- 已另起干净重建 `D:\L4D2_Work\_r511\build_final`（日志 build_final.log），本轮预算耗尽时停在 metro c2/c3，未完成、未验证。
- 下一轮第一步：删/换 OutRoot 重跑 `build_all_15maps.ps1 -OutRoot D:\L4D2_Work\_r511\build_final -SkipUnchanged -NavGenerate:$false -ElevatorFixLenient -ManifestPath ...`，然后 `tool/r511_load_smoke.ps1` 15 图全跑，用新结果替换报告里的 14/15。

## 2026-12-11 · R511 定版：build_final 干净重建 15/15 可加载

- 续跑 metro 类（119 s，其余四类类型级缓存命中 0 s，总 2 分 0 秒）补出 metro_c2/c3；`build_final` 现 15/15 BSP，metro_c2 14,087,964 B、metro_c3 13,200,228 B，无中间件。
- 版本字复核：15/15 `--check` = `equal` + `header_ok=true`（header_bad=0）。
- 日志：`build_final.log`（14 次 vbsp）/`build_final_resume.log`（3 次）leak 0、Error/FATAL 0。
- 加载冒烟 15/15 `loaded=True`、0 Host_Error（16.9–39.4 s）。`all15_metro_c3` 在干净批可加载 → 先前 stringtable 字典报错是混合批污染，非布局缺陷；「14/15」结论正式作废。
- 现役清单已重写：`reports\build_manifest.json` ← `D:\L4D2_Work\_r511\build_final.json`（batch 20261211-064207）。
- next_action：①NAV 仍 0/15，先做一次键控探针（island_c1，看 KEY_ECHO_SEEN），通了就上 9 图 navgen 批；②把 `-NavReuse` 透传进 `build_all_15maps.ps1`；③把 load smoke 接成构建后的固定闸门（参数化，不默认开）；④G-06 metro_c2 电梯门面仍未解。

## 2026-12-11 · R512：NAV 暂停已解，瓶颈是帧率
- sv_pausable 0 注入命令串首位后，nav 采样不再冻结：20 分 05 秒累计 CPU 78.1 s（navharness2_run.log），R511 的「CPU 停在 24.5 s」不再复现。
- 提速三连败：engine_no_focus_sleep 0/1 均弹 Engine Error；-dedicated 进图后 CPU 冻结（navharness5_ded.log）；800×450 低于 VGA 也弹 Engine Error。
- 新增 tool/r512_nav_patch_bspsize.mjs（只改 NAV 头 offset12，自测 NAV_PATCH_OK=1 old=15309764 new=15309148）与 tool/r512_navgen_batch.ps1（9 图批量、可断点续跑）。
- NAV 仍 0/15；island_c1 单图在本机约 4% CPU 速率下 25 分钟未完成。
- next_action：用 host_framerate 0.002 夹具（navharness3，15,309,412 B）做一次 60 分钟长跑，验证能否在预算内产出首个 NAV；不行则改为「每轮一图、长时间窗」。

## 2026-12-11 · R513：NAV 首次推进到 custom analysis 后停住
- 夹具命令加 host_framerate 0.1 后，island_c1 走完采样/建面/连接/合并/light intensity，停在 Custom game-specific analysis... 0%；CPU 64.0 s(62 s) → 66.7 s(394 s)，NAV_READY=False（navharness_all15_island_c1_20261211-101628.log）。
- 专用服务器同停点：进图前 CPU 206.8，进图后 207→207.4（navharness5_ded.log）；engine_no_focus_sleep 0 走地图内命令通道无效（约 2.8% 单核）。
- 代码：r511_make_navharness.ps1 新增 -InjectCommand；build_all_15maps.ps1 新增 -NavReuse 透传并纳入缓存键（静态校验 0 错误，未实跑）。
- 下一步：用最小图 maze_c1 同法 15 分钟长跑，验证该通道能否产出第一个 NAV；若也停在 0% 则为死锁，需查 nav_max_view_distance/PVS 初始化。

## 2026-12-11 · R513 补记：首个 NAV（maze_c1 661 区域，主连通 100%）
- maze_c1 夹具 19 秒产出 NAV 211,567 B；补头到正式 BSP 14,622,192；审计 661 areas / 1 comp / main 100% / outside 0 / ladder 0。
- 新阻塞：正式 BSP 缺 stringtable dictionary，进图时引擎先补字典再判 NAV 过期并自动重生成；需先固化字典再补 NAV 头。
- next_action：①做一次「加载→等引擎回写 BSP→按新长度补 NAV→二次加载验不重生成」闭环（maze_c1）；②通过后批量跑 maze c2/c3 与 wheat 三关；③island 仍停在 custom analysis 0%，留待小图闭环后再攻。

## 2026-12-11 · R514：查到「卡 NAV」的真凶——字典写回被提前杀进程砍断
- 夹具 maze_c1 复跑（`-GraceSeconds 15` 新参数）：NAV 211,567 B、5.6 s 生成；随后 `---- Host_Changelevel ----`，BSP 由 14,622,456 → 16,114,224 →（宽限 15 s 后）16,112,884，字节流含 `stringtable_dictionary`（dict_in_bsp=True）。
- 之前 1/15 那份「补头 NAV」对的是 build_final 干净 BSP（与 _r513 副本同哈希 EA0E5635…，都不含字典），所以加载必被判过期并重生成——不是生成速度问题。
- 产物留存：`D:\L4D2_Work\_r514\maze_c1\all15_maze_c1.dict.bsp`（16,112,884 B）、`all15_maze_c1.gen.nav`（头内 bsp_size=16,114,224，待重补）。
- 工具：`tool\r511_navharness_run.ps1` 加 `-GraceSeconds`（默认 12）+ 三条证据落盘（POST_BSP_BYTES/dict_in_bsp/POST_NAV_BSP_SIZE）。
- next_action：①取出 dict 注入 build_final 正式 BSP；②按注入后长度重补 NAV 头；③加载复验「无 missing dictionary / 无 Generating Navigation Mesh」；④通了再把流程批量化到 15 图。bspzip 本机不可用（exit=1 无输出），Pak 读写需自实现。
