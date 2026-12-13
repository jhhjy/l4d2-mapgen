# r517_cams_exec_design.md —— 24 机位 zero-key 执行序列设计（R517 腿D）

> 本批离线：不启游戏、不占实例、不联网、不装库。本文说明
> `tool\r518_cams_exec.py` 产出的命令序列结构、zero-key 实体串法、失败回退与
> 实机执行前置条件；判据数值全部写死在脚本常量区，来源 `reports\r517_criteria.json`
> 「观察套件」段，不许改数。

## 一、产物（脚本离线生成，落 reports\）

对每个 `<map>` 出三份：

1. `r517_camseq_<map>_seq.txt` —— 扁平命令清单（审阅 / +exec 备选），逐条排好，
   `echo` 标记两段式分段；
2. `r517_camseq_<map>_vmf.txt` —— VMF 实体接线文本（logic_auto / logic_relay /
   point_servercommand 的 output delay 串），zero-key 生产形式；
3. `r517_camseq_<map>_seq.json` —— 机读步骤表（绝对延迟 / 目标 / 输入 / 参数），
   供下游拼版与留档。

输入：`reports\r517_shotplan_<map>.json`；找不到则回退
`reports\r517_shotplan_sample.json` 结构（SAMPLE_MODE，横幅标明非 24 格）。

## 二、命令序列结构

序列分三段，时间由 logic_relay 的 output delay 串驱动，不靠键盘：

### 2.1 环境块（序列开头设一次，不重复）
固定环境，按任务要求打头：

- `mat_setvideomode 1280 720 1`
- `cl_drawhud 0`
- `r_dynamic 0`
- `fov 75`（兜底；权威 FOV 75 写在每个 point_viewcontrol 的 fieldofview）
- 附带（随 plan.env）：`sv_cheats 1`、`cl_crosshair 0`、`r_drawviewmodel 0`、
  `r_drawparticles 0`、`cl_particles_default_enabled 0`。

### 2.2 quick8 段（8 格快筛）
`echo R517_Q8_BEGIN` 起，逐槽：

```
ent_fire pvc_<维度>_<序号> Enable
screenshot
ent_fire pvc_<维度>_<序号> Disable
```

`echo R517_Q8_END` 收尾。**quick8 结束后链条停止，不自动接 rest16**
（快筛不过即停，见第四节）。

### 2.3 rest16 段（16 格补拍，独立触发）
`echo R517_R16_BEGIN` 起，同构三槽；`echo R517_R16_END` 收尾。该段由独立
`r517_relay_r16` 承载，**不接 OnMapSpawn**，须人工确认 quick8 无整图黑/废后
单独触发。

## 三、zero-key 串法（已实证通道的扩展）

### 3.1 通道实证（不重复探测，证据留档）
`D:\L4D2_Work\_r517\reports\r517_p0_bypass_prep.md` §八（2026-12-13 15:48 实测）：
`logic_auto.OnMapSpawn → point_servercommand.Command(echo P0_B_PING)` 在引擎内执行，
`console.log` L206 `P0_B_PING2`、L207 `P0_B_PING` 回显，`Unknown command`=0，
FCVAR/权限拒绝=0。本批把这条 echo 通道扩展成 24 机位定时串。

### 3.2 实体三件套（vmf.txt 产出）
- `point_servercommand`，targetname=`r517_srv`：所有控制台命令的执行落点，
  输入 `Command <命令>`；
- `logic_auto`：`OnMapSpawn → r517_relay_q8,Trigger,,0.50,-1`（图载入即发，零键控）；
- `logic_relay r517_relay_q8` / `r517_relay_r16`：各自 `OnTrigger` 串接 output delay。

### 3.3 output delay 串（每槽三拍）
以 q8 relay 为例，`OnTrigger` 多条输出，延迟为自 relay 触发的绝对秒：

```
OnTrigger → r517_srv,Command,<环境命令>,<env_t>,-1      // 环境块
OnTrigger → pvc_D1_01,Enable,<t>,-1                    // 拍前接管
OnTrigger → r517_srv,Command,screenshot,<t+0.10>,-1    // 等2帧后截图
OnTrigger → pvc_D1_01,Disable,<t+0.20>,-1              // 拍完交还
OnTrigger → pvc_D1_02,Enable,<t+0.30>,-1               // 下一槽
...
```

- Enable→截图 = 0.10s、截图→Disable = 0.10s、槽位间隔 = 0.30s，
  **均为工程占位（非判据）**，实机按帧与卡顿校准；判据只认
  「Enable→等2帧→截图→Disable」这一顺序，不认具体秒数。
- rest16 relay 同构，但无任何 OnMapSpawn/OnTrigger 自动连到它。

### 3.4 备选：扁平 +exec 链
seq.txt 同序命令可写成 cfg 由 `+exec` 加载（旧 selftest 链已跑通的路径），
作为 zero-key 实体接线不通时的 B 方案；生产形式仍以 vmf.txt 接线为准。

## 四、失败回退

1. **快筛黑/废**：q8 结束即停，**不触发 r517_relay_r16**，判读线确认后再议；
   符合两段式规则「快筛不过即停」。
2. **单格 pvc 缺失 / 叶无效**：跳过该槽、`echo R517_SLOT_SKIP_<pvc>` 留痕、
   续拍其余槽位，不删格（24 格不许减）。
3. **通道不通**：console.log 出现 `Unknown command` / FCVAR 拒绝 / 无回显时，
   原文抄回，退回 B 方案（+exec cfg 链），再不行退回旧键盘绑定链
   （`reports\r517_selftest_tool.md` §三已跑通）；不盲改判据。
4. **screenshot 未出图**：server 上下文截图是否落盘本批未验（p0_bypass 只证 echo）；
   实机先单格验一张，不出图则切 B 方案并登记缺口。

## 五、实机执行前置条件（本批不齐，留待实机）

1. **单实例闸门**：清残留 left4dead2 进程；本批不启实例。
2. **图与实体**：目标 BSP 内已注入 24 个 point_viewcontrol（`pvc_D1_01`…
   `pvc_D6_04`），`fieldofview=75`、origin/angles 与 shotplan 一致，无 setpos。
3. **计划齐备**：`reports\r517_shotplan_<map>.json` 24 条齐全；`r518_cams_dupcheck.py`
   跑无越阈值对子（夹角<5° 且距<64 u）、高差 ≥8（俯>15°/仰>10°）、命名合规
   `r517_<map>_shot_<维度>_<序号>_<x>_<y>_<z>.png`。
4. **启动参数**：`-console -condebug -novid`，独立 `-homedir`（cfg/console.log 不落
   主目录）；按旧链需要带 `-allow_point_servercommand always`（p0_bypass 实测 echo
   未依赖它，带上无害）。
5. **开机先读 console.log**：无硬错、见 `Map:` 行再谈后续；本批不键控、不读日志。
6. **落盘改名**：引擎截图自动序号命名，拍完由后处理按严格 `png_name` 重命名归档，
   再拼 6×4 contact sheet（不许省）。
7. **待验缺口**：① server 上下文 `screenshot` 是否出图；② output delay 实帧校准；
   ③ rest16 二次触发方式（人工 `ent_fire r517_relay_r16 Trigger` 或第二链路）。

## 六、写死判据（脚本常量，来源 criteria.json 观察套件）

| 项 | 值 | 来源 |
|---|---|---|
| 正式格数 | 24（6 维×4，缺格不合格，不许降 16/12） | 观察套件.每图 |
| 重复判据 | 夹角 <5° 且 距 <64 u | 观察套件.机位 |
| 高差 | ≥8 格（俯>15° / 仰>10°） | 观察套件.机位 |
| FOV | 75（写在 pvc fieldofview，序列开头 fov 75 兜底） | 观察套件.机位执行方式④ |
| 分辨率 | 1280×720（mat_setvideomode 1280 720 1） | 观察套件.机位执行方式④ |
| 拼版 | 6×4 contact sheet，不许省 | 观察套件.拼版自检 |
| 两段式 | quick8=[1,2,3,4,9,10,17,18]，rest16=其余 16 | 观察套件.机位执行方式⑤ |
