# maze_alone 可玩性验证记录

时间：2026-11-19 23:21
结论：迷宫图从「能进图」推进到「能玩」。玩家可正常出生、站立、移动、与特感交战。

## 根因（一条）

不是出生点坐标不对，是 **nav 缺覆盖**。

旧的 maze_alone.nav 是 11-18 生成的 157,744 B，入口安全屋那一块没有被导航网格覆盖。
director 找不到可用的生成位置，玩家就一直停在 state=spawning，世界里没有有效玩家实体。
表现是：

- status 打出 `state spawning`，等了 35 秒仍是 spawning
- 三条 getpos 探针（delay 3 / 8 / 重复触发）全部读到 `0 0 0`
- 加 `+setpos 2432 128 32` 也无效——玩家还没被放下，传送当然推不动

## 修法（两步，缺一不可）

第一步，重建导航网格。
进图后按 `v`（sv_cheats 1）→ `y`（nav_generate）→ 等 45 秒 → `j`（nav_save）。
文件从 157,744 B 变成 270,106 B，console 完整打出 Generating → Creating → Connecting → Merging → saved。

第二步，进图后按一下 Enter。
L4D2 进图会停在等待输入的状态，不按键玩家不会真正进入游戏。
这一步是之前一直漏掉的，老脚本 play_maze_probe.ps1 里本来就有（Tap 0x0D, 0x1C）。

## 实测证据

出生点回到设计位置 (2432, -200, 32)（入口安全屋），重新编译装机后：

    setpos 2432.000000 -200.000000 62.031250;setang 83.539932 0.312782
    # 2 1 "怀抱伊蕾娜" ... 00:07 36 2 active
    # 3 Rochelle BOT active
    # 4 Ellis BOT active
    # 5 Coach BOT active

delay=6 那一刻就是 active，不再是 spawning。三个 bot 队友全部就位，还生成了 Spitter / Charger。

按 l 摆正视角、按住 W 两秒后：

    setpos 2681.427979 -16.031248 62.031250;setang 17.418507 59.571262

从 (2432, -200) 走到 (2681, -16)，位移约 302 单位，z 稳定在 62（眼睛高度，脚底贴地）。
撞到 gate 右侧墙体后停下，说明碰撞正常。

## 当前三件套

    maze_alone.vmf   492,348 B
    maze_alone.bsp   22,211,984 B（LDR + HDR 双光照，vrad -both）
    maze_alone.nav   270,106 B（重建后）

全部已复制到游戏目录，SHA256 一致。

## 还没做

- 完整玩法链路未跑通：灌三桶油 → 发电机 → 开出口门 → 走迷宫出口触发 changelevel
- 移动墙、节奏地刺、单向门、Tank/Witch 均未实机验证
- skyscraper 三关、metro 三关的可玩性未验证
- skyscraper 起始房间贴脸问题（站位矩形 180×130 + 玩家高 42 俯视）未修

## 新增/改动的脚本

- tool\_maze_set_spawn.py：按实体块花括号配对改出生点和队友站位，参数化传坐标
- tool\_maze_wake_player.ps1：激活窗口 + 点鼠标 + 按 Enter，让玩家真正 spawn
- tool\_maze_tap_getpos.ps1：按 p 读真实坐标、按 o 读 status
- tool\_maze_face_and_walk.ps1：按 l 摆正视角 + 按 W 走两秒 + 按 p 读坐标
- tool\_maze_nav_rebuild.ps1：按 v 开作弊 + 按 y 生成 nav + 等 45 秒 + 按 j 存盘
- cfg\navgen.cfg：v / y / j 三个绑定，不碰验收依赖的 probe.cfg
