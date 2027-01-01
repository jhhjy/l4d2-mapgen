# R722：守点机关验证边界补齐（cruise 两波/安全稳定窗/复位、skyisle c1/c2 两波、city Jockey 自然骑乘负例）

- 轮次时间：2027-01-01 12:12 开工，2027-01-01 12:58 收尾（Asia/Shanghai）
- 性质：**纯验证轮次**，未修改任何生成器、VScript、BSP/NAV 或正式 VPK；仅新增探针夹具、日志证据、学习线归档与本报告。
- 角色区分：用户要求=本机 Windows、质量优先、代码带中文注释、本地提交不 push、每轮至少一条只读学习线；主代理裁定=以“console 行序括号法 + 静态源码审计”替代跨脚本直读 `R656_*`，P3 七类特感同屏因 coop 同屏上限不硬做；学习线建议=Jockey 骑乘判据与 `script_loaded` 补 `settle=0.5` 标记（未改代码，转 R723）。

## 0. 结论摘要

| # | 探针 | 结果 | 关键数字（验证来源：`_r722_work/logs/*_probe_r722.json` 与同目录 console 日志） |
|---|---|---|---|
| 1 | cruise_c3 positive | **PASS** | `base_reward=0`；wave1 hold=1.0、wave2 hold=8.0；infected 32/32；DONE hold=16 waves=2；`reward_entities=4 nearby_total=4 result=PASS`；`script_errors=[]`、fallback=0、empty_spawn=0、too_soon=0 |
| 2 | cruise_c3 settle | **PASS** | 钉守 0x40 盒期间 pre-release fire=0；`RELEASE now=14.3333`（PIN 后 9.5333s）；wave1 落在 14.9333–15.0（延迟 **0.6000–0.6667s ≥ 0.5s**）；wave2 落在 18.0667–18.1333（间隔 **3.0667–3.2000s ≥ 3.05s**）；hold 10.0 / 13.1667；infected 10/32；DONE waves=2；奖励 4/4 PASS |
| 3 | cruise_c3 reset | **PASS** | 全员离开 7.3333s 后 6.2000–6.2667s 打 `state=RESET reason=left_zone resets=1`；离开前 wave1 hold=1.0、infected=32；离开后 wave2 未发；无脚本错误 |
| 4 | skyisle_c1 两波 | **PASS** | `director_ent=1`；S1/S2/S3 各 1 行；infected 30/30；DONE `seal=3 waves=2 hold=5.13333`；奖励 `reward_entities=4 nearby_total=4 result=PASS`（base=0） |
| 5 | skyisle_c2 两波 | **PASS** | `director_ent=1`；S1/S2/S3 各 1 行；infected 32/32；DONE `seal=3 waves=2 hold=5.13333`；奖励 4/4 PASS（base=0） |
| 6 | city_c3 Jockey 自然骑乘 | **PASS** | 自然 `z_spawn jockey`（非 `z_spawn_const_pos`）在出生区骑上宿主：`sv=0 apiok=1 hp=500 filter_live=0 parent=1 parent_sv=1`；骑乘持续 53 条探针行、unmounted=0；骑乘期不进 ACTIVE；移入守点后两波 1.0/8.03333s、infected 32/32、DONE waves=2、奖励 delta=4（base 1→nearby 5）PASS；17 条 diag Jockey 条目全部 `sv=0 par=1` |
| 7 | P3 七类特感同屏端到端 | **未做（按裁定不宣称）** | coop 同屏特感上限约 3 只；R721 已分 A/B2/J 三批覆盖 7 类，R722 仅补自然骑乘负例，不改变“分批覆盖”口径 |

静态审计 `_r722_work/logs/audit_r722.json`：`all_ok=true`；六份脚本字节/SHA 与 R721 基线完全一致；九套 `final_packages/*.vpk` 对 `SHA256SUMS.txt` 9/9 通过；八套含脚本 VPK 的内嵌 VScript 与候选脚本逐字节一致（maze 不含本轮脚本，整包哈希一致）。

## 1. cruise_c3 三模式探针

### 1.1 夹具与判定方法

- 输入：R721 候选 stage `D:\L4D2_Work\_r721_work\vpk_stage_cruise_r721\maps\cruise_c3.bsp/.nav` 与 `scripts\vscripts\{gameplay_mech.nut,urban_random.nut}`；脚本 SHA256 `83099cd48dfb8ce4f0c29db409eb08d11b7c3e72ddeee3b28e6d638eb92cdec8`（19,256 B），与 R721 正式包内嵌脚本一致。
- 探针：`r722_cruise_probe.tmpl.nut`（模式 `positive|settle|reset`），驱动 `run_cruise_probe_r722.py`。探针 TICK 每 0.06s 打 `[R722C] TICK now=...`，在 settle 模式关键节点打 `RELEASE now=`，reset 模式打 `LEAVE_ALL now=`；驱动按 console 行号顺序求“事件行前后两个 TICK 的 `Time()` 括号”，下界取前值、上界取后值，括号宽 0.0667s。
- **跨脚本作用域事实**：cruise 脚本与探针是不同 `logic_script` 实体，各自私有 scope；探针直读 `R656_STATE/HOLD/SAFE_SINCE` 得到 `?`/`-999`，调 `R656_CruiseAllOutsideFinale()` 得到 `-1`。本轮裁定该读数仅作诊断、不作判据；判据全部来自 cruise 脚本自身输出的 `[R656][CRUISE]` 行和导演行，安全窗清零改由静态审计钉死（见 §4）。

### 1.2 positive（`logs/cruise_positive_probe_r722.json`）

- `script_loaded r718_guard=0x40boxes boxes=85 wave_gap=3.05 r720_survivor=1 r721_fix=1`；`state=IDLE ready=1 center=0,0,208 hold=16 base_reward=0`；`state=ACTIVE hold=0 waves=0`。
- `wave=1 fired hold=1`，`wave=2 fired hold=8`；`wave=1 infected=32`、`wave=2 infected=32`；`state=DONE hold=16 waves=2`；`reward_spawn_requested=1 reward_entities=4 nearby_total=4 result=PASS`。
- fallback 警告 0、`Empty spawn area set` 0、`too soon to restart a PanicEvent` 0、脚本错 0。

### 1.3 settle（`logs/cruise_settle_probe_r722.json`）

- 探针把 1 名 bot 钉在 0x40 盒内的 `(1040,0,644)`；`PIN_OK` 时 `now=4.8`，`RELEASE` 时 `now=14.3333`（钉住 9.5333s，期间 `pre_release_fire_count=0`），释放到 `(40,0,244)` 区外。
- 括号测试（`RELEASE now=14.3333`）：wave1 落在 TICK 14.9333–15.0，故释放→第 1 波安全窗延迟下界 0.6000s、上界 0.6667s，满足 ≥ `R656_SAFE_SETTLE` 0.5s；wave2 落在 18.0667–18.1333，两波括弧间隔下界 3.0667s、上界 3.2000s，满足 ≥ `R656_WAVE_GAP` 3.05s；脚本 hold 差 13.1667−10.0=3.1667s。
- 两波感染 10/32（第 1 波受刚释放时导演节流/刷怪窗口影响数量较少，但 >0）；DONE `hold=16 waves=2`；奖励 4/4 PASS；错误计数全 0。

### 1.4 reset（`logs/cruise_reset_probe_r722.json`）

- 探针 2.5s 后把 4 人移到 x≈−300 的区外；`LEAVE_ALL now=7.33333`，其后 6.2000–6.2667s 出现唯一一条 `state=RESET reason=left_zone resets=1`。
- 离开前 `wave=1 fired hold=1`、`wave=1 infected=32`；离开后无 wave2、无 DONE、无奖励发放；错误计数全 0。

## 2. skyisle_c1 / c2 两波探针

- 输入：R721 `skyisle_map_fix\after\skyisle_c{1,2}.bsp/.nav`（已补 `info_director targetname=director`）+ 候选 `skyisle_gameplay_mech.nut`（11,861 B，SHA256 `271809e5632562c5…b5e752a`）+ `urban_random.nut`；驱动 `run_skyisle_probe_r722.py --map skyisle_c1|skyisle_c2`（由 `transform_skyisle.py` 复用 R721 模板改造）。
- 结果：
  - c1：`[R721] READY ... director_ent=1`；`state=S1 seal=1 waves=0 deadline_set=1` → `state=S2 seal=2 waves=1` → `state=S3 seal=3 waves=2 hold=0`；`wave=1 infected=30`、`wave=2 infected=30`；`state=DONE seal=3 waves=2 hold=5.13333`；`reward_spawn_requested=1 reward_entities=4 nearby_total=4 result=PASS`（IDLE base_reward=0）。
  - c2：同样 S1/S2/S3 各 1 行；`wave=1 infected=32`、`wave=2 infected=32`；DONE `seal=3 waves=2 hold=5.13333`；奖励 4/4 PASS（base=0）。
  - 两图脚本错误、fallback、empty_spawn、too_soon 均为 0。结合 R721 c3 PASS，skyisle 三关动态两波覆盖 3/3。

## 3. city_c3 Jockey 自然骑乘负例

- 夹具：`r722_city_jockey.tmpl.nut`，驱动 `run_city_jockey_r722.py`；部署 `_r719_work\loose\city\maps\city_c3.bsp/.nav`（注入探针 `logic_script` 并调 `r512_nav_patch_bspsize.mjs` 对齐 NAV bspSize）、正式 `repo\tool\vscripts\city_gameplay.nut`（22,512 B，SHA256 `2ea5fe4750504a1a…1cbff4e2`）与 `urban_random.nut`。
- 生成方式：主机 `SetAngles(Vector(-60,0,0))` 低头，探针 `SendToConsole("z_spawn jockey")` 走正常视线落点（日志 `SPAWN_CMD class=jockey natural=1 const_pos=0`），**未使用 `z_spawn_const_pos`，也未改写 Jockey 坐标/父节点**。
- 骑乘态验证：`[R722J] RIDE_ON t=5 now=6.2`，Jockey 位于出生区 `(-999,-1556,483)`，`jockey_present=1 sv=0 apiok=1 hp=500 filter_live=0 parent=1 parent_is_host=0 parent_cls=player parent_model=models/survivors/survivor_coach.mdl parent_sv=1`。全回合 53 条探针行保持 `parent=1`、`unmounted_lines=0`；17 条完整 diag 中 Jockey 条目均为 `p?(sv=0,...,model=models/infected/jockey.mdl,zc=5,par=1)`，无 `sv=1`。
- 不误触发验证：`RIDE_ON` 行号 824 → `MOVE_IN` 行号 844（4 人+骑乘 Jockey 移入守点区）→ 首条 `state=ACTIVE` 行号 849，故骑乘态在守点区外停留约 1.5s 期间 `active_count=0`，进区后才进入 ACTIVE。
- 进区后：`wave=1 fired hold=1`、`wave=2 fired hold=8.03333`；infected 均 32；`state=DONE hold=16.0667 waves=2`；`reward_spawn_requested=1 reward_entities=4 nearby_total=5 result=PASS`（IDLE `base_reward=1`，delta=4）。`MOVE_IN` 后至 `DONE` 的日志均保持 `parent=1`，`mounted_at_done=true`；无脚本错、fallback、empty_spawn、too_soon。

## 4. 静态审计与正式包核对（`logs/audit_r722.json`）

### 4.1 六份脚本（与 R721 基线逐字节一致，本轮未改）

| 键 | 文件 | 字节 | SHA256 |
|---|---|---:|---|
| city | `city_gameplay.nut` | 22,512 | `2ea5fe4750504a1a0fe1d7c8774397b86f247fe4f022105ae2de96e91cbff4e2` |
| metro | `metro_gameplay.nut` | 19,314 | `7675d3bf16a181021991f5acc54fc310cac28de7175ddc3c766c45a9ed84fc1d` |
| bridge | `bridge_gameplay.nut` | 17,982 | `6692303ae770bdff0d7a4028dcd92ec84317aa6e792df8c401e17906574a40b1` |
| outdoor | `outdoor_gameplay.nut` | 17,213 | `812c068b536038d14e1814d8bb0988adc6a0902de9b194c68623ce357e14bda8` |
| cruise | `cruise_gameplay_mech.nut` | 19,256 | `83099cd48dfb8ce4f0c29db409eb08d11b7c3e72ddeee3b28e6d638eb92cdec8` |
| skyisle | `skyisle_gameplay_mech.nut` | 11,861 | `271809e5632562c514305bbbe779bb6b013c171133191ac8823942d09b5e752a` |

### 4.2 关键静态事实（行号来自候选脚本）

- cruise：`R656_SAFE_SETTLE <- 0.5` L18；`R656_WAVE_GAP <- 3.05` L227；`R656_SAFE_SINCE = -1.0` 共 4 处：L311 初始化、L374 ACTIVE 入口（注释“新回合重新累计 0.5s 安全稳定窗”）、L402 RESET 分支（注释“复位清掉上一回合安全起始时刻”）、L422 非安全分支；稳定窗判据 L424 `local r656Settled = r656SafeNow && R656_SAFE_SINCE >= 0.0 && (now - R656_SAFE_SINCE) >= R656_SAFE_SETTLE;`，闸门 L426 `if (r656Settled && r656GapOk)`；奖励差值 L358 `local delta = total - R656_BASE_REWARD;`。因 `SAFE_SINCE` 为脚本私有作用域，动态 console 无法直接读“清零瞬间”，本轮以静态审计 4 处清零 + 动态 RESET/ACTIVE 行为闭环。
- city：`R720_IsLiveSurvivor` L90 定义；L97 `try { sv = p.IsSurvivor(); ... }` 主口径；L105–107 仅在异常时回退 `return team == 2;`；L118、L335 两处 player 遍历均先 `if (!R720_IsLiveSurvivor(p)) continue;`。

### 4.3 正式包与 SHA256SUMS（本轮未重打包）

- 九包对 `SHA256SUMS.txt` 校验 9/9 通过，字节数与 R721 发布完全一致：city 475,737,146 `59d1aef3…`；highrise 475,744,127 `237006ee…`；metro 116,202,123 `c0a9c719…`；bridge 51,635,132 `c33a1964…`；island 232,537,190 `d0036eb3…`；wheat 203,389,178 `349b4c89…`；cruise 48,068,844 `edf0ae57…`；skyisle 27,803,914 `06eddf69…`；maze 106,221,485 `2bba92c9…`。
- 内嵌脚本核对：city/highrise `city_gameplay.nut`、metro `metro_gameplay.nut`、bridge `bridge_gameplay.nut`、island/wheat `outdoor_gameplay.nut`、cruise/skyisle `gameplay_mech.nut` 均与上表候选脚本逐字节一致；maze 不含上述脚本，整包 SHA 与 SUMS 一致。
- 因正式包/脚本零改动，`final_packages/SHA256SUMS.txt` 不变；`final_packages/README.md` 仅把标题与验证说明更新到 R722（注明九包仍为 R721 产物）。

## 5. 实拍/截图目检

- 已亲自 `Read` 五张探针截图：`_r722_work\shots\cruise_r722\cruise_settle.png`、`...\cruise_positive.png`、`...\cruise_reset.png`、`_r722_work\shots\skyisle_r722\skyisle_c1_wave_r722.png`、`_r722_work\shots\city_r722\city_jockey_ride.png`。
- 截图抓到游戏窗口与 console 叠加，但桌面其他窗口遮挡了部分区域，画面仅能确认游戏已进入对应地图/console 有探针输出，**不作为主判据**；本轮判据以 console 日志行序与 JSON 为准，如实记录该证据强度限制。

## 6. 学习线归档（只读，未启动游戏/未改代码）

- 归档：`repo/reports/r722_study_jockey_ride_and_cruise_safe_window.md`（41,175 B）、`repo/reports/r722_study_sources.json`（27,368 B，35 个来源文件 SHA256+逐字引文），原件在 `D:\L4D2_Work\_r722_study\`；综合信心 8.5/10。
- 关键结论：
  1. Jockey 骑乘是**真父节点**：`OnLeptOnSurvivor` 0.4s 后 `SetAbsOrigin(theirOrigin) → SetParent(pVictim)`；`GetOrigin` 为世界坐标、`SetOrigin` 写局部坐标（两者不对称），且 Jockey 属 TEAM_ZOMBIE，骑乘不改队伍，故 `IsSurvivor()` 恒为 0；R720 过滤口径与引擎真闸一致。
  2. 每个 `logic_script` 实体执行 VScript 时有私有 scope，顶层 `<-` 变量不在 roottable，所以跨脚本裸读 `R656_*` 必得 `-999`，`R656_CruiseAllOutsideFinale()` 调用也失败；本轮 console 括号法与此结论一致，下轮如需动态直读可用 `GetScriptScope()` 按表键读取。
  3. `R656_SAFE_SETTLE=0.5` 的 0.5s 是覆盖 `UpdateLastKnownArea` 瞬移感知延迟的安全垫；实测 RELEASE→wave1 0.6–0.67s、两波 3.07–3.20s 落在此前推导窗内。
  4. 学习线建议（未采纳为代码改动）：cruise `script_loaded` 行补 `settle=0.5` 标记对齐 city（需改脚本并重打包才生效）；探针 diag 增加 `parent/parent_is_host/parent_cls`（本轮 Jockey 探针已自带）；可选 LATE 变体覆盖 `r656WaitWave2` 顺延路径。上述转 R723 TODO。

## 7. 未完成/风险/下一步

- 未做：P3 7 类特感同屏端到端（coop 同屏上限约 3 只；R721 A/B2/J 三批已覆盖全部 7 类，本轮不虚报同屏）。
- 风险/边界：cruise settle 时间测量依赖 0.06s TICK 行序，括号宽 0.0667s；结论对“≥0.5s、≥3.05s”为稳健下界，但无法给出亚 0.0667s 精度。`R656_SAFE_SINCE` 清零仅静态审计覆盖，跨脚本动态直读留待 R723 用 `GetScriptScope()` 补强。截图受桌面遮挡仅作辅助。
- 下一步：R723 候选=①（可选）cruise `script_loaded` 补 `settle=0.5` 与 `GetScriptScope()` 直读验证 + LATE 顺延分支；② 继续 R706 视频精看：用户在 2027-01-01 12:24 左右两次表示“换网可以看视频了”，原 14:00 后下载窗口的限制按用户最新指示解除；R722 收尾后已同锁内续跑 P4，新写 notes 6 条（全队列 236/685=34.5%，P4 53/502，提交 `bc4eade`），详见 `repo/reports/r706_video_watch_notes_p4b.md`。

## 8. 信心指数

- 综合信心：**8.8/10**。静态哈希/包完整性/六个探针 JSON 与 console 证据闭环充分；扣分项为截图被桌面遮挡、`SAFE_SINCE` 清零仅有静态证据、P3 同屏未做、时间判据受 0.0667s 括号宽度限制。
