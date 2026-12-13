# r523 legF_cams 配额轮换器修复 + c32 24机位离线预算报告

时间：2026-12-13 ｜ 范围：配额器空目录修复（dry-run 取证）、c32 24机位 cfg/JSON/去重质检、预算与三级退出挂载；全程离线，未启 left4dead2、未占实例、原文件只读。

## 〇、结论先行

1. 配额轮换器空目录 bug 已修：新副本 r523_shotretain.ps1 所有 Get-ChildItem 结果统一 @() 包裹，空目录 count=0、退出码 0；三用例 dry-run（空目录 / 单文件 / 20 文件配额 5）全部出证据。
2. c32 24 机位已按 r518 口径离线产出 exec cfg 与机位清单 JSON；dupcheck 判 PASS：0 越阈值重复对、高差异位 8/8、24 格齐、命名 0 违规。最小夹角 2.25°（cam19↔cam21，相距 3275u，不触发）、最小距离 0.0u（cam01↔cam02 同点四向、夹角 45°，不触发）。
3. cfg 内 grep 不到 screenshot / bind screenshot 任何命中；抓图只走 tool\capture-game.ps1 的 PrintWindow 窗口抓取。
4. 本批不启游戏、不跑引擎、未碰当前在跑实例；三级退出脚本只在未来实机段由编排调用，本批不触发。

## 一、配额轮换器空目录修复（r523_shotretain.ps1）

### 1.1 bug 根因（探针实证，PS 5.1.26100.10248）
- r519 把 Get-ChildItem 结果裸赋值：目录存在但为空时管道不产出对象，变量落 $null；一旦被 @() 二次包裹（@($null).Count = 1）或在 Apply 段对 $null 做集合运算，空目录被误判成「有 1 个保留文件」。
- 探针复现：A 裸赋值空目录 → $null 调方法报错；C @($null).Count=1（误判来源）；B @() 包裹 → Count=0（正确）。

### 1.2 修法
- 所有可能为空的管道 / Get-ChildItem 结果统一 @(...) 包裹，空目录得到长度 0 的真实空数组，Count=0，绝不出现 $null。
- 体积求和对 $null 兜底为 0；新增 Get-RotationPlan 轮换核心（按 LastWriteTime 旧→新，保留最新 Q 张、最旧超量进 overflow），供主流程与纯检视复用。
- 退出码语义：0=正常（含空目录、DryRun、Inspect）；2=参数/用法错误。空目录本身是正常状态，不返非零。
- 原 r519_shotretain.ps1 一字未动，只写新副本。

### 1.3 三用例 dry-run 证据（-InspectDir 纯检视，只读不写）
证据全文落盘 legF_cams\r523_shotretain_dryrun_evidence.txt，退出码均为 0：

- CASE1 空目录：total=0，retained=0，overflow=0。
- CASE2 单文件：total=1，retained=1（one.txt），overflow=0。
- CASE3 20 文件 / 配额 5：total=20，retained=5（最新 f16–f20），overflow=15（最旧 f01–f15）。
- 主流程缺省 DryRun 快照同录：steam_count/game_tga/observe_cnt 全 0，无空引用，EXITCODE=0。

## 二、c32 24 机位产物（r523_c32_cams.cfg / r523_c32_cams.json）

### 2.1 数据源（只读）
- VMF：D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf（995 个带 origin 实体：info_player_start、info_landmark、info_survivor_position/rescue、weapon_*_spawn、info_zombie_spawn×44、trigger_once 等）。
- NAV：D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav（3177 区，z 1024–2605，四方向连接邻接）。
- 锚点：info_player_start [2325.17,-538.71,1312.0]（yaw 111.3°）；end checkpoint_landmark [-2578.75,-564.14,1280.0]；BFS 主路径链 18 区、累计 8680u。

### 2.2 六维取点（口径沿用 r518_cams.py）
- D1 出生点4向（01–04）：站 info_player_start，按实体朝向 0/+45/−45/180°。
- D2 主路径4段（05–08）：BFS 链累计长度四等分，段中点朝向下一区。
- D3 咽喉4处（09–12）：四方向邻接最窄 4 对，中点看窄口对面；09/10 俯 16°。
- D4 战斗防守4处（13–16）：物资点 300u 内僵尸刷新最多 4 处，朝最近刷新点。
- D5 垂直层4层（17–20）：z 四分桶，低层俯 18°、高层仰 12°。
- D6 边界近景4个（21–24）：两角朝外 + 两材质近景；21 仰 12°、23 俯 16°。
- 编号 D1(01-04)…D6(21-24)；stage：quick8=[1,2,3,4,9,10,17,18]，其余 rest16。

### 2.3 清单字段（r523_c32_cams.json）
每机位含 cam_id/name、pvc、dim、tag、origin[xyz]、angles[pitch,yaw,0]、pitch、yaw、fov=75、stage（所属段落）、route_seg、poi{name,xyz}、png_name；同时带 dupcheck 所需 xyz/pitch/yaw/fov/stage 字段，可直接喂 r518_cams_dupcheck.py。

### 2.4 cfg（r523_c32_cams.cfg）
- 环境固定：sv_cheats 1、mat_setvideomode 1280 720 1、cl_drawhud 0、cl_crosshair 0、r_drawviewmodel 0、r_dynamic 0、r_drawparticles 0、cl_particles_default_enabled 0、fov 75。
- 逐机位 ent_fire <pvc> Enable / Disable 配对（48 条 = 24 Enable + 24 Disable），分 quick8 / rest16 两段注释。
- 闸门合规：cfg 内无 screenshot 命令、无 bind screenshot；抓图由外部 capture-game.ps1 PrintWindow 完成，不落游戏目录、不进 Steam 截图库。

## 三、dupcheck 质检（r523_cams_dupcheck.json）

- verdict=PASS；checks：cameras_24 / dupe_pairs_zero / elevation_ge8 / naming_clean / no_same_spot 全 true。
- 越阈值重复对（夹角<5° 且 距<64u）：0 对。
- 高差异位 8/8（俯 5：cam09/10/17/18/23；仰 3：cam19/20/21）。
- 极值：最小夹角 2.25°（cam19↔cam21，pvc_D5_03↔pvc_D6_01，相距 3275.1u，距离侧不满足，非重复）；最小距离 0.0u（cam01↔cam02，同点四向，夹角 45°，方向侧不满足，非重复）。
- 六维维度内冗余度全 0/6，同维中位距 / 中位角均不触发 same_spot；整图「6 格近似同一处」未触发。

## 四、拍摄墙钟预算（算法，未实测，实机以 console.log 校准）

### 4.1 引擎序列延迟和（r518_cams_exec.py 工程占位常量求和，非墙钟）
- SETTLE_DELAY=0.50；环境步 9 条 × ENV_STEP_DELAY=0.05；每机位 SLOT_DELAY=0.30 + ENABLE_TO_SHOT=0.10 + SHOT_TO_DISABLE=0.10 = 0.50。
- T_chain = 0.50 + 9×0.05 + 24×0.50 = 12.95s（≈13.0s，引擎 output delay 跨度，不等于墙钟）。

### 4.2 实机墙钟算法（占位，未实测）
- 每机位墙钟 ≈ 外部 PrintWindow 单拍耗时 + 画面稳定余量；capture-game.ps1 默认 IntervalSec=8s 为轮询上限。
- 保守带：下界 24×8s = 192s ≈ 3.2min（纯抓取间隔，不含稳定余量）；含余量取 5–8min；quick8 判读 / rest16 人工确认等待不计入自动墙钟。
- 说明：以上 delay 均为工程占位，本批不跑，实机按日志重算；不写成实测数。

## 五、三级退出挂载（沿用 r519_stop_instance.ps1，本批不调用）

挂接点（未来实机拍摄段由编排脚本调用，本批离线不触发）：
1. 一级 正常退出：拍完或超时由编排调 r519_stop_instance.ps1 -Pid <pid> -RunDir <rundir>；CloseMainWindow 发 WM_CLOSE，等 90s 回验进程 0、27015/27005 端口释放。
2. 二级 软杀：一级失败/无响应 ≥90s → Stop-Process 无 -Force，等 15s 回验；成功记 abort_reason=soft_kill。
3. 三级 强杀 + 清残三项：二级仍不干净 → Stop-Process -Force，随后：① 端口 27015/27005 回验，30s 重查仍占用报 PORT_STUCK 停线等人；② RunDir 内 .lock/.tmp/.pid 及 *_lock* 锁清单落盘 locks_to_clean.txt（按偏好不硬删，待人工送回收站）；③ run.json 写 abort_reason=force_kill + 时间 + 端口回验结果。
- 编排看门狗 90 分钟超时锁触发后统一走此脚本，脚本内部自行逐级降级，不跳级。

## 六、交付清单（D:\L4D2_Work\_r523\legF_cams\）

- r523_shotretain.ps1（10439 B）SHA256 D29463CB9E9C885E1D3ECF47DDC933C886E9BF62B8DCCDFC6804F20881AB74FD
- r523_c32_cams.cfg（4956 B）SHA256 376D728CCED4F93379E8D7BA4D6C081939474BFB1E0F067CA3D376406EB7EDA2
- r523_c32_cams.json（19967 B）SHA256 291BE903A95DE0ADB62B88EE7F1379864E5634372DBF4A9C7312C4F6E56095A9
- r523_cams_dupcheck.json（2522 B）SHA256 C16AA6DBF2C6C1E4E734251C10B2FE674E9E1A244714DAFAFDA238A59280F141
- 辅助：tool\r523_c32_cams_build.py（机位生成器）、tool\r523_cams_dupcheck_report.py（质检汇总）、r523_shotretain_dryrun_evidence.txt（三用例证据）、r523_run_dryrun_evidence.ps1（证据收集器）。

## 七、纪律留证

未启 left4dead2、未跑引擎/编译、未删改任何原文件（r519/r518 只读）、未建定时任务、当前在跑实例未触碰未 kill；全部新增代码中文注释；夹具仅在 D:\L4D2_Work\_r523\fixtures 内自建自用。
