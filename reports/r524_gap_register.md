# r524 缺口登记表（无遗漏核查）

生成时间：2026-12-14 00:3x（Asia/Shanghai）　口径：只登记**本轮（r523/r524 通宵批次）没覆盖、但此前承诺或已暴露**的事项。
每条必须带证据或明确写"未复验/NOT_FOUND"，不留空。
**排期表（同批 18 行的窗口/依赖/排他/验收/逾期）：`r524_gap_schedule.md`；本表"计划时点"列已与其回填一致。**

## 0. 先纠三条与事实不符的"遗漏"
| 用户口径 | 实测 | 处理 |
|---|---|---|
| `reports\r517_pitfall_ledger.md` **缺失** | **存在**，17,026 B，2026-12-13 18:20 更新，含"铁律十二条" | 不是缺失，是**新坑未入账** → 本轮顺手补写（见第 8 项） |
| 3 张误入 Steam 截图未清理 | `left4dead2\screenshots` 与 `C:\Program Files (x86)\Steam\userdata\1588965629\760\remote\550\screenshots` 两处**当前均 0 个文件**（后者目录存在、时间戳 12-13 19:14） | 现无文件可清；改为登记"防再犯闸门"（见第 9 项） |
| 安全门"超宽 57u" | `opening_net_width=112.0u` 是**两垛外缘外宽**，真实**垛间净空 96.0u**；"55u"官方 NOT_FOUND | 见第 10 项，附口径裁定 |

---

## 1. 缺口清单（必含 11 项 + 补充 7 项，共 18 行）

| # | 事项 | 现状证据 | 归属线 | 是否本轮做 | 计划时点 | 阻塞原因 |
|---|---|---|---|---|---|---|
| 1 | **既有资产错误未修**：`wood_pallet_01.mdl` / `wood_pallet_debris_01.mdl` 加载失败、`C_PhysPropClientside::PhysModelParseSolid failed`（entity 340/341）、`func_playerclip` unknown（4 处） | `D:\L4D2_Work\_r523\legG_nav\console_pre_20261213-223753.log` 计数：`wood_pallet` **1104 行**、`PhysModelParseSolid` **1160 行**、`func_playerclip` **1748 行** | 资产线 | 本轮做 | 12-14 下午 B 段 | 要动 entity 340/341 与 4 处 playerclip，等于改结构 → 必须编译+进图复验；本轮机位线正占单实例闸门。且需先判定"删引用"还是"换官方替代 mdl"（VPK 版本核对未做） |
| 2 | **安全屋体积缺失**：`func_saferoom` 在 L4D2 不存在，替代方案（trigger_multiple + 检测 / 仅靠门模型）未定 | console 归档 `func_saferoom` 命中 **0**；`r523_chain6.vmf` 中 `func_saferoom` 命中 **0** | nav/玩法线 | 本轮做定案 | 定案 12-14 深夜（离线）；实施 12-16 下午 | 需先定"只要视觉门"还是"要 director 判定真 safe room"；官方 c1m1 实例本地无 BSP（NOT_FOUND），无法照抄 |
| 3 | **台阶 #2/#5 接缝**：剥离旧试刷后 16u 栅格 0 空箱 | `D:\L4D2_Work\_r523\legA_steps\r523_steps_audit.json`：`#2` BLOCKED（gap 75.0u / dz 25.8 / `free_ge16=0`，被 solid 1553/1567/1588/2515/2533 叠占）；`#5` BLOCKED（gap 55.9u / dz −34.3 / `need_two_steps=true`，被 solid 1560 叠占）；`#4` 已落 1 级 PASS；verdict=`PARTIAL_PASS` | 结构/几何线 | 本轮不做 | 12-16 上午 | 要搬/切既有 solid 属**设计级改动**，会连带 nav 重生成；不是加一块砖能解决 |
| 4 | **relief 地形三层全断**（默认 off / 构建脚本不传参 / schema 无键） | `coord2map.mjs` L233 `relief: str(args.relief,"off")`；`build_type_campaign.ps1` 全文 `--relief` 命中 0；`r517_field_schema.json` 无该键（见 `r523_learn_trace.md` A 节） | 地形/构建线 | 本轮做 | 12-14 下午（离线） | 接入 relief 会改地形几何 → nav 全变，与正在跑的 nav 闭环/实拍抢资源 |
| 5 | **island 栈桥/沙滩缺口**（学习报告自述未补） | `r523_learn_trace.md` C 节标"未接入/未补"；本轮无新几何落盘 | 美术/几何线 | 本轮不做 | 12-18 下午 | 需要新的桥梁构造设计与参考图，属"先学后做"范畴，不能堆刷子充数 |
| 6 | **战役换关 campaign 未实现**（只灰底占位） | 构建脚本仅 `build_type_campaign.ps1` 单图流程；无 mapgroups/mission 产物；本轮未产出换关测试 | 构建线 | 本轮不做 | 12-18 上午 | 换关要 mapgroups + mission 文本 + 关卡衔接几何，工作量独立成批 |
| 7 | **36 点位 × 6 向 = 216 张拍摄体系 / AI 寻路实测 / 光源档位与透光缝 36 点位** | 本轮只做 D2 面验证机位（`camera_plan.json` 23 站，`--limit` 小样 2 张）；216 张、寻路实测、光照档位均无产物 | 机位/验收线 | 本轮不做 | 12-17 A/B/C 段（串行） | 216 张单次全跑需约 40 min+ 并独占游戏实例与闸门；寻路实测需 bot 实走剧本，与抓图抢同一实例 |
| 8 | **`r517_pitfall_ledger.md` 新坑未入账**（文件本身存在） | 文件 17,026 B 存在；本轮新踩 7 个坑（VMF BOM 卡死 vbsp、黑帧采样越界、Steam 截图禁用、`point_viewcontrol` 在 L4D2 不接管、trigger brush 缠绕致 `bmodel has no head node`、`capture_log.jsonl` BOM、90° UV 手性）原文无记载 | 文档线 | **顺手做（已完成）** | 本轮（见附录 A） | — |
| 9 | **Steam 截图目录防再犯**（3 张误入文件） | 两目录当前 0 文件（已核查）；抓图脚本只用全屏 `CopyFromScreen`，不调 Steam 截图键 | 机位/工具线 | 本轮做（脚本） | 脚本 12-15 下午；随 12-15 实拍验证 | 无可清理文件；防再犯需在 `r523_shot2_run.ps1` 增加"产物必须落在 `legM_shot2\shots_*`"断言 |
| 10 | **`checkpoint_doorframe_02.mdl` 未使用 + 门洞净宽 55u 未达** | 现状外宽 112.0u、垛间净空 96.0u；模型 `checkpoint_door_-02.mdl` 叶长 55.727u；`checkpoint_doorframe_02.mdl` 包络 y=70u/z=112u；两门 13 项文件级 PASS | 结构/门线 | 本轮做（分段） | 12-14 凌晨 C 段 → 12-15 上午 A/B 段 | **卡在口径**：乙=垛间净空 55u（139.70cm，推荐）／甲=外宽 55u（净空仅 39u=99.06cm，穿模）；另 doorB solid 8471 面板刷会伸进新开口，未复核收边 |
| 11 | **GitHub 源码交付（全中文注释、桌面控制台 C# GUI）** | 本轮 0 产物；无 repo 打包动作；GUI 仍为旧状况 | 交付线 | 本轮不做 | 12-19~20 | 几何/材质仍在迭代，过早仓库化会冻结结构；GUI 重构需全中文注释重写，属独立长批 |
| 12 | **nav 主连通 87.30% < 95% 硬门**（治本未实施） | `r523_chain4/5.nav`：3174 区 / 25 分量 / 主 2771 / 87.30%；孤儿 403 区，最大簇 222 区 z[2299.0,2515.9] | nav 线 | 本轮做 | 12-14 凌晨 A 段 | `func_nav_blocker` 只能运行时拦路、不删区（r524 学习结论）；治本要么封路上行路径重生成，要么 `nav_delete`+`nav_save`，都需实机且会重跑整条 nav 链 |
| 13 | **材质残余**：2 个不可拆块（solid 3679 / 4463）+ 40 面生成器原生 blend 墙面 | `r523_mat_round2_audit.json`：`unsolvable_blocks=2`（合计 812,144 u²≈6.09%）；指标 26.7%（已 ≤30%） | 材质线 | 本轮不做 | 12-15 下午（离线） | 4 面块需搬 2 面，但各自只有 1 面过 20,000u² 换材门槛；属**结构拆分**问题，不是材质轮换能解 |
| 14 | **chain6 编译 + nav + 实拍未回填** | 现已回填：`r523_chain6shot` vbsp rc=0、BSP 9.38 MB、**0 Error / 0 LEAK / 0 no-head**、world solid 1721 / side 10112（与 chain4 同值）；nav 复用 chain4 `bsp_size` 改写后进图无致命行；`r523_mat_round2.md` §8 已写实 | 机位/编译线 | **已完成（本轮）** | — | 已解除 |
| 15 | **方案验收产物 1 的 3 张特写未交付** | 已交付：`shots_chain6\CAM_24.png`（正视 d≈352u）/`CAM_25.png`（斜视 yaw=125）/`CAM_26.png`（近景 d≈100u，砖缝可数） | 机位线 | **已完成（本轮）** | — | 已解除 |
| 18 | **chain4 3 站目标面过曝**（CAM_01 24.3% / CAM_07 27.6% / CAM_08 42.4% 像素 ≥250） | `_peek\CAM_01.jpg`、`CAM_08.jpg` 目视中心纯白；`r524_shot_luma.py` 逐张亮度统计；根因为 151 个 light 实体直射叠加（`_light` 第 4 分量最高 320）在该面饱和，**非抓图失败、非材质错误**；chain6 全批仅 CAM_26 局部高光 7.1% | 机位/光照线 | 本轮做 | 12-14 凌晨 B 段 | 返工要"测图副本整体降光 0.45 重编 + 只重拍 3 站"，需再占一次单实例闸门；且降光会改变判读基准，需先裁定"是否接受测图光照≠成品光照" |
| 16 | **三条阈值未入册**：门净宽 55u、重复块 ≤30%、nav 主连通 ≥95% | `r517_criteria.json` 无 `door_net_width_u` / `repeat_block_share_max` 键；学习审计标 NOT_FOUND | 判据线 | 本轮做 | 12-14 凌晨（离线） | 阈值来源本身 NOT_FOUND（55u 官方无据、≤30% 是任务书口径），先裁定再入册，否则后面每份报告都在引用"未入册阈值" |
| 17 | **90° UV 旋转手性 bug（本轮已修）** | 构建器原写 `U'=V,V'=U`（镜像贴图）；已改 `U'=V,V'=−U` 并重落 `r523_chain6.vmf`；复核 9/9 面 U·n=0、V·n=0、手性与 chain4 一致 | 材质线 | **顺手做（已完成）** | 本轮 | — |

---

## 2. 窗口归属（与 `r524_gap_schedule.md` 一一对应）

**12-14 凌晨（第一波，独占串行）**：#12 nav 治本 → #18 过曝返工 → #10 门净宽落地（前段）；离线并行 #16 阈值入册。
**12-14 下午（第二波）**：独占串行 #1 资产修复；离线并行 #4 relief dry-run、#2 安全屋定案。
**12-15**：#10 门框重建 + 净空/穿模实测 + 门区实拍；离线 #13 材质残余、#9 截图闸门脚本。
**12-16**：#3 台阶 #2/#5（上午，独占）→ #2 安全屋实施（下午，独占）。
**12-17**：#7a 216 张 → #7b AI 寻路 → #7c 光源档位（三段独占串行）。
**12-18**：#6 campaign 换关（上午，独占）→ #5 island 栈桥/沙滩（下午，独占）。
**12-19~20**：#11 GitHub 冻结交付（离线为主 + 一次最终编译进图验收）。

不在上述窗口的项即"未排入 12-14"，原因写在各行"阻塞原因"列；依赖未达成的（#7b 寻路、#13 结构拆分、#10 零穿模）在排期表第 2 节标"阻塞待解锁"，不写死日期。

## 3. 本轮已顺手做掉（有产物）
- `r524_learn_blockers.md`（4 卡点学习合并稿，含出处→结论→改字段→预期数值→验证状态）。
- `r523_nav_report.md` §4 更正：断开区并非全在 z≥1563（#09 3 区 z=1091、#11 2 区 z=1024）。
- `r523_chain6.vmf` 90° 手性修复 + 9/9 面复核重落。
- 附录 A：`r517_pitfall_ledger.md` 补写本批 8 个新坑（19318 B）。
- Steam 两处截图目录核查（0 文件）。
- chain4 23/23 + chain6 26/26 实拍完成，`r523_mat_round2.md` §8 已回填（含过曝登记）。

---

## 附录 A：补入 `r517_pitfall_ledger.md` 的本批新坑

（已追加至该文件"r523/r524 新坑"节，末条附证据路径）

1. **VMF 带 UTF-8 BOM → vbsp 卡死在 "Loading ...vmf"**（4 分钟 100% CPU 无进展）。根因：`Set-Content -Encoding utf8`（PS5.1）写 BOM。防呆：一律 `[IO.File]::WriteAllText($p,$t,[Text.UTF8Encoding]::new($false))`，并在 build 后剥 BOM。
2. **抓图黑帧采样越界 → 全站 failed 且不落 PNG**。8×8 采样在 `ix/iy=7` 时 `x/y == Width/Height`，`GetPixel` 抛错。防呆：采样点边界钳制到 `Width-1/Height-1`，`failed` 必带平均亮度 reason。
3. **`point_viewcontrol` 在 L4D2 不接管视角**（HL2 类，L4D2 FGD 未收录）；且 `logic_auto OnMapSpawn` 的 activator 是 NULL，relay 只透传不造人。正解：`point_viewcontrol_multiplayer`（Enable 默认全员）或 `point_viewcontrol_survivor` + 玩家 activator。
4. **trigger brush 三点缠绕错 → `bmodel 1 has no head node` + leak**。`(p2−p1)×(p3−p1)` 必须指向外法向，否则 vbsp 拿到反向/退化平面。
5. **`capture_log.jsonl` 首行 BOM**（`Add-Content` 造成）→ 解析必须 `utf-8-sig`。
6. **`navhook_timer` 不关 → `nav_generate` 无限重跑**（引擎重载地图→实体状态重置→定时器重跑），抢编译/启动槽位；识别引擎自报 `Navigation map '<map>.nav'` 即收工杀进程（chain5 全链约 50s）。
7. **UV 90° 旋转必须 `U'=V、V'=−U`**，写成 `U'=V、V'=U` 会镜像贴图（手性翻转）；`plane`/`lightmapscale`/`rotation` 显示字段一律不动。

---

信心指数：**8/10**。1–11 项均有计数或文件级证据，纠正了 3 条与事实不符的口径（坑账"缺失"、Steam 截图"未清"、门"超宽 57u"）；扣分项：#7 与 #11 无本地可查文件（依据为任务书/会话口径），#2 官方实例 NOT_FOUND。
