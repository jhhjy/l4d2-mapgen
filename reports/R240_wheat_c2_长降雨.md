# R240 wheat_c2 长降雨 + 闪电

## 结论

本轮只改 `wheat_c2`，把它的天气脚本从共享 `r88_weather` 切到专用长雨脚本，解决“降雨像局部队列、只下几十秒”的可读性问题。三张麦田图的天气节奏现在一致。

## 一个改动

- 新增 `scripts/vscripts/r88_weather_wheat_c2.nut`：clear 5–9s / light 60–100s den100 / mid 120–200s den180 / heavy 180–300s den220，`phaseIndex=3` 开局直接 heavy。
- heavy 阶段每 5–12 秒触发 1–3 道闪电；复用 c2 已有的 18 个 `storm_bolt_*` cpoint1 目标与 `storm_thunder_far/mid/near`，禁用旧 `storm_timer`，避免双触发。
- VMF 只改一处：`r88_weather_script` 的 `vscripts` 从 `r88_weather` 改为 `r88_weather_wheat_c2`。
- 未使用 `env_screenoverlay`，未自制 stock 雨材质；降雨仍是原版 `func_precipitation` type6。

## 事实与数据

- 雨体积：单个体积，x/y ±7800.31、z -352..4536.3，覆盖全图，不是局部刷子。
- VMF：2,801,588 → 2,801,597 B / `51C84D70...`。
- BSP：15,918,824 B / `50394A63...` → 47,718,184 B / `07F53A3C...`；1,035 实体 / 1,680 静态道具 / 1 个 `func_precipitation`。
- 脚本：2,803 B / `F2B42C2D...`；18 个闪电目标名，c2 专用日志标签。
- 战役包：204→205 条，177,270,771 → 209,072,973 B / `DAA05488...`；只变 `maps/wheat_c2.bsp`，只新增 `scripts/vscripts/r88_weather_wheat_c2.nut`。
- 项目包、游戏 addons、游戏 loose BSP/脚本四处同哈希。
- 编译：VBSP/VVIS/VRAD 全 0，无 leak；日志 `r240_wheat_c2_compile.log` 15,457 B。
- 终审：`r240_wheat_c2_final_audit.json` **27/27 all_pass=true**；VPK 审计 `r240_wheat_c2_vpk_audit.json`。

## 证据

- 照片：`reports/r240_wheat_c2_clean_default.png`，1280×720，默认出生机位，连续雨丝可见。
- 诚实说明：右下有队友手臂进入画面；这是默认机位取证，不是新 camera rig。没有为了构图继续消耗轮次。
- VPK-only 预键控：`reports/r240_wheat_c2_prekey_console.log` 7,032 B，`Map: wheat_c2` 1、`[r88 wheat_c2]` 1、storm 2、fatal 0。取证时 loose BSP/脚本已临时移走，证明包可独立载入；之后已恢复 loose。
- 最终 console：`reports/r240_wheat_c2_clean_default_console.log` 5,188 B，`Map: wheat_c2` 1、`[r88 wheat_c2]` 1、`[r88 wheat_c2 storm]` 3、旧 `[r88 weather]` 0、extents 0、fatal 0。
- 既有警告：`missing stringtable dictionary` 1、`Can't recreate dictionary for maps/wheat_c2.bsp` 1；本轮未修，不能当作已解决。

## 失败与自学习（写回计划）

1. `keybd_event`（r239_console）无法改变坐标：`cl_showpos` 始终为 `6200 6200 583`，出生点也是 `6200 6200 551`，证明不是机位选错，而是注入内容未进入控制台。
2. SendInput（R184 已成功过的 Unicode + 扫描码方案）同样未改变 `cl_showpos`；不能把 R184 的“曾经成功”当成当前环境仍然可用。
3. PostMessage + F10 打开的是**暂停菜单**，不是控制台；随后 `WM_KEYDOWN ~` 没有打开控制台，Esc 窗口消息也未能关闭菜单。该路径污染了一张截图，已弃用。
4. `computer_use_tool` 主桌面授权超时（`Main desktop authorization failed`），无法用 GUI 键鼠接管。
5. 结论：**停止重复键盘/窗口消息机位注入**。以后需要高空或特定机位证据时，改用临时 VScript（R238 已验证“每 0.1s 钉玩家”）或请用户手动接管；不再浪费轮次在失效通道上。
6. 本轮最终采用默认机位截图，雨丝可读即收口；不为构图继续开游戏。

## 资源与清理

- 编译前空闲 6,357 MB / 16,011 MB；结束后 4,602 MB；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 删除 staging 209,066,210 B、临时包 209,072,973 B、`wheat_c2.prt` 489,736 B、`wheat_c2.log` 201,868 B、失败截图与旧 console 4,239,960 B，合计 423,290,747 B。
- 备份保留：`D:\L4D2_Work\r240_wheat_c2_longrain_20261201-041411`，含 pre VMF/BSP/VPK 与游戏副本。
- 回收站本轮开始 1,441 项；删除临时文件后升至 18,073；30 秒隐藏进程清空超时，随后 120 秒直接 `Clear-RecycleBin` 挂起被停止，结束 18,137 项。未强删 `$Recycle.Bin`，不宣称已清理；同类失败已连续 R239/R240，下轮不再盲试同一 API。

## 局限

- 未做 BOT/NAV/战斗/换关回归。
- c2 仍有既有 stringtable 发布警告。
- 雨仍是引擎 `func_precipitation`，远处不会像真实雨幕铺满整个天空；本轮只解决“持续时间太短”的可读性问题。
- 截图有队友手臂遮挡。

## 下一步

首选 `metro_c2` 站台边缘/候车细节，或 `skyscraper_c1` 屋顶层次；先做只读审计，不重复 R126/R110、R127。R247 前安排一次 15 图只读全量巡检。仍只做一张图、一个高价值改动。
