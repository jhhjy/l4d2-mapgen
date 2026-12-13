# R239 `wheat_c3` 专用长降雨与闪电

日期：2026-12-01 03:43–04:05（Asia/Shanghai）  
目标图：`wheat_c3`  
结论：完成；核心审计 26/26，`all_pass=true`。  
本轮只改一张图、一个高价值改动：把 c3 从共享短天气切到专用长雨脚本，并在 heavy 阶段恢复 18 个 `cpoint1` 闪电点与 3 级雷声。

## 选题依据

R238 已在 `wheat_c1` 验证专用长雨脚本，但 `wheat_c2/c3` 仍引用共享 `r88_weather`：

- clear 8–18 秒
- light 12–30 秒
- mid 18–40 秒
- heavy 45–80 秒

`wheat_c3` 的雨体积只有一个 `func_precipitation`，x/y `±7800.31`、z `-352..4536.3`、`preciptype 6`、`targetname rain`，已经覆盖全图。问题不是“局部雨体积”，而是雨段太短、开局还可能先晴天。因此本轮只改阶段长度与开局相位。

## 改动

新增 `scripts/vscripts/r88_weather_wheat_c3.nut`：

| 阶段 | renderamt | 时长 |
|---|---|---|
| clear | 0 | 5–9 秒 |
| light | 100 | 60–100 秒 |
| mid | 180 | 120–200 秒 |
| heavy | 220 | 180–300 秒 |

- `phaseIndex = 3`，进图直接 heavy，不先空等晴天。
- heavy 阶段 `storm=true`，每 5–12 秒尝试 1–3 道闪电；复用 c3 已有的 18 个 `storm_bolt_*` 与 `storm_thunder_far/mid/near`。
- 禁用旧 `storm_timer`，避免双触发。
- 未使用 `env_screenoverlay` 贴图雨，未自制 stock 雨材质。
- VMF 中 `"vscripts" "r88_weather"` 改为 `"vscripts" "r88_weather_wheat_c3"`；只改这一处。

## 编译与打包

| 项目 | 前置 | 后置 |
|---|---|---|
| VMF | 2,780,505 B / `E446688F...` | 2,780,514 B / `9F32FC01...` |
| BSP | 15,247,360 B / `B55FA6FF...` | **47,709,028 B / `F76B5B34...`** |
| 脚本 | 无 | 2,799 B / `D1020B49...` |
| wheat VPK | 203 条 / 144,806,265 B / `5F6D4102...` | **204 条 / 177,270,771 B / `96D6E870...`** |

- 编译：VBSP → VVIS `-fast` → VRAD `-fast -both`；三个退出码均为 0，无 leak；日志有 57 条既有 `duplicate plane` 刷子警告，不是本轮新增。
- BSP：1,005 个实体、1,658 个静态道具、1 个 `func_precipitation`；新脚本引用 1 次，旧 `r88_weather` 引用 0 次。
- VPK 只变化 `maps/wheat_c3.bsp`，只新增 `scripts/vscripts/r88_weather_wheat_c3.nut`；项目包、游戏 addons、游戏 loose BSP/脚本同哈希。

## 实拍与 console

- 截图：`reports/r239_wheat_c3_rain_final.png`，1280×720，第一人称，画面中部与右侧麦田/卡车区域可见连续雨丝；未拍桌面其他窗口。
- 取证时临时移走游戏 loose `wheat_c3.bsp` 与 loose `r88_weather_wheat_c3.nut`，只保留 `wheat_campaign.vpk`；游戏仍正常载入，证明终包可独立工作。取证后已恢复 loose 文件，项目审计确认三处同哈希。
- console：`reports/r239_wheat_c3_final_console.log`，7,065 B。
  - `Map: wheat_c3` 1 次
  - `Map coordinate extents` 0
  - `FATAL ERROR` 0
  - `[r88 wheat_c3]` 1 次
  - `[r88 wheat_c3 storm]` 3 次
  - 旧 `[r88 weather]` 0 次
  - `This map is not final` 0
  - `Material not found` / `Error reading material` / `No Steam logon` / `Leak` 均 0
  - `SCRIPT PERF WARNING` 4 条，属于既有噪声
- 已知发布警告：`Map wheat_c3 missing stringtable dictionary, don't ship this way!!!` 1 条，以及 `Can't recreate dictionary for maps/wheat_c3.bsp` 1 条。R238 的 c1 终包也有同类警告；本轮未改 DCT，不能把它当成已修复。
- 终审：`reports/r239_wheat_c3_final_audit.json`，26/26，`all_pass=true`；VPK 审计：`reports/r239_wheat_c3_vpk_audit.json`。

## R238 疑似悬空农舍的复核

R238 留下的 `-2500,-2500,980` 附近“悬空农舍”是**假阳性**：

- 农舍位于 `wheat_soil` 地板笔刷 `x -3534.9..-3094.9 / y -2549.4..-2129.4 / z 503..523`；
- 田面 `wheat_stubble` 顶面 z 519；
- 地板底面 z 503 已埋入田面，顶面 523 仅比田面高 4 单位，且有 440×420×20 的完整地板，不是悬空。

本轮未改这栋农舍，也不再把“落地/加支撑”当作待办；后续若要提升，只会做门廊台阶或石质基座，先另立目标。

## 资源与清理

- 开始：空闲 6,118/16,011 MB；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 本轮结束：空闲 5,827/16,011 MB；游戏与编译进程均关闭；无 `vbsp/vvis/vrad` 残留。
- staging `D:\L4D2_Work\r239_stage_wheat_c3` 169.1 MB 与临时包 169.1 MB 已删；`wheat_c3.prt` 489,736 B、`wheat_c3.log` 169,739 B 已删（可再生成）。
- 回收站：开始 4,123 项；清理后计数反升到 4,351 项（本轮删除 staging/中间文件导致）。用隐藏子进程限时 30 秒执行 `Clear-RecycleBin`，超时被停止，计数未下降；未强删 `$Recycle.Bin` / 未动系统保护目录。此项仍未闭环。

## 当前覆盖

- 15/15 已建；R239 只动 `wheat_c3`，其余 14 图未动。
- 三张麦田图：c1 R238 长雨、c3 R239 长雨；c2 仍是共享短天气。
- 最近全图审计仍是 R232；下一次全量巡检排在 R247 前。

## 下一轮

首选 `wheat_c2`：复制 c1/c3 已验证的长雨相位，完成三张麦田图天气一致；风险最低、与用户“允许长时间下雨”的要求直接对应。  
备选：`metro_c2` 站台细节 / DCT 发布警告，或 `skyscraper_c1` 屋顶层次。

## 信心指数

**9/10**。扣分项：c3 仍有既有 `stringtable dictionary` 发布警告未修；未做 BOT/NAV/战斗回归；未做 8–15 秒视频，只有一张静帧。
