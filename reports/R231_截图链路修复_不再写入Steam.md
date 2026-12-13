# R231 截图链路修复：不再写入 Steam 图库

## 这轮为什么又出现 Steam 截图

不是 F12 复发，是收尾脚本 `tool/r204_static_view.ps1` 还在用 **F10** 触发游戏内 `jpeg`：

```text
bind F10 "jpeg r204_static_view"
Tap(0x79, 0x44)   # F10
```

本机 Steam 对 **F10** 也响应截图。不能从 Steam 配置里直接读出键位映射，但四个 Steam 文件与四次 F10 收尾秒级同时间；移除 F10 后对照测试为 0→0，已足够锁定这条路径。于是同一个 F10 事件同时做了两件事：

1. 游戏写出 `left4dead2\screenshots\r204_static_view.jpg`，脚本再复制成 `reports\*.png`；
2. Steam 在 `userdata\...\550\screenshots` 额外存一份 `2026..._1.jpg`。

历史记录 `reports\walk_run\截图存放说明.md` 曾记录 F12 被绑成机位键导致 4003 张 Steam 截图，后来改到 F4 并 `unbind F12`；但当时没有覆盖 **F10 的 jpeg 收尾路径**，所以这次从 F10 又漏进去了。

## 证据：四个 Steam 文件与四张报告图秒级同时间

| Steam 文件 | 对应报告图 | 时间 |
|---|---|---|
| `20261130161147_1.jpg` | `r227_supports_north.png` | 16:11:47 |
| `20261130161250_1.jpg` | `r227_final_check.png` | 16:12:50 |
| `20261130161949_1.jpg` | `r228_final_check.png` | 16:19:49 |
| `20261130162709_1.jpg` | `r229_final_check.png` | 16:27:09 |

`reports\r229_final_check.log` 也写着 `SHOT=r204_static_view.jpg -> r229_final_check.png`，与 `r204_static_view.ps1` 的 F10 路径吻合。

你截图里的“226 个录像及截图”是 Steam 图库的计数，不能等同于 L4D2 本轮新增；L4D2 自己的 Steam 截图目录当前已经是 **0 张**（只剩空 `thumbnails` 目录）。我没有删你的 Steam 文件。

## 修正

- `tool/r204_static_view.ps1`
  - F9 只负责 `noclip + setpos + setang + cl_showpos`；
  - 删除 `bind F10 "jpeg ..."` 和 `Tap(0x79, 0x44)`；
  - 截图改为 **PrintWindow** 直抓游戏窗口，直接写 `reports`。
- 新增 `tool/no_steam_capture.ps1`：共用 `Save-GameWindow`，不按 F10、不写游戏 `screenshots`、不写 Steam。
- `tool/r224_bot_stair.ps1`、`tool/r226_bot_stair_teleport.ps1`：移除 F10 jpeg 绑定，三次 BOT 抓图改用 `Save-GameWindow`。
- `reports/walk_run/截图存放说明.md`：增补 R231 复发点与修正，明确以后截图不再按 F10。

## 对照测试

用 `maze_alone` 原机位跑一次静态抓图：

```text
r204_static_view.ps1 -Map maze_alone -Pos "2380 1450 274" -Ang "6 118 0" -Out r231_no_steam_test.png
```

结果：

- Steam 截图文件：**0 → 0**
- 游戏 `left4dead2\screenshots`：**78 → 78**
- 新报告图：`reports\r231_no_steam_test.png`，2,064,799 B，1280×720
- 控制台：`reports\r231_no_steam_console.log`，7,587 B，`Map: maze_alone` 1 次，BAD 0
- 游戏/编译器进程已关闭，空闲内存约 4.27 GB

## 局限

- 只对 `r204` 静态机位路径做了实机 PrintWindow 对照测试；`r224/r226` BOT 脚本只做了语法检查，本轮没有再跑 60 秒 BOT 回归。
- 现有四张 Steam JPG 已不在 L4D2 截图目录，当前计数为 0；本轮没有删除任何 Steam 用户文件。
- 旧脚本里还有历史 F10 调用（如 ascent 探针），但不在 15 图当前链路；后续只改当前用到的采集脚本，避免大范围动旧工具。

## 清理

- 回收站 Shell 计数 61 项；`Clear-RecycleBin`（全盘与 C 盘）都返回 OK，但计数没有下降，记 `cleared=false`。
- 未删除活跃工程文件，未碰其他账号回收站。

## 下一步

R232 转 `island_c2`（173 个静态道具，15 图最低档）做贴地海岸细节，所有证据图走 PrintWindow，禁止 F10。
