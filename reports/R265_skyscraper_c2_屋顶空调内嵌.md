# R265 skyscraper_c2 屋顶空调内嵌

时间：2026-12-02 03:28–04:04（Asia/Shanghai）
目标图：`skyscraper_c2`
本轮结论：z412.281 的 BOT 站立根因已消除，但只做到 2/3 BOT 在台面；不能宣称 3/3 或 NAV 全闭环。

## 1. 根因

- BOT1/BOT2 的 `z412.281` 与屋顶台面 `z400` 相差 12.25。
- 唯一可碰撞屋顶静态道具：`r251_skyscraper_c2_roof_ac`。
- 模型：`models/props_urban/air_conditioner001.mdl`。
- VMF：`origin -3117 -282 400`、`angles 0 90 0`、`solid 6`、`modelscale 0.75`。
- 模型 header hull：`min z=-40.25`、`max z=12.5`；BSP 实际 `scaling=1 1 1`，说明 `prop_static` 的 `modelscale` 未被 vbsp 采用。
- 因此空调底部在 359.75、顶盖在 412.5，仅顶盖露出台面，正好成为 BOT 可站立的窄台。

## 2. 两次落位

### 第一次：抬高到台面以上（不采纳）

- origin z：`400` → `440.25`，x 保持 `-3117`。
- VMF 字节级替换，`+3 B`，CRLF/LF 计数不变。
- 编译：VBSP/VVIS/VRAD 全 0；BSP `30,763,309 B`。
- BOT：3/3 回到 `z400.031`，`bots_on_deck=3`、`bots_on_top=3`，z412 根因消除。
- 问题：空调落在通道中央，明显挡路、不好看，不采纳。

### 第二次：西墙内嵌（本轮最终）

- origin x：`-3117` → `-3136`；z 保持 `440.25`。
- 空调西侧约 17 单位嵌入墙，东侧留约 74 单位通道。
- VMF：`5,437,011 B`，SHA256 `2E24033C3DB20DA8EE2BDDC3C3CC47348726481CC7127202CBA219D1634CBBFB`。
- 编译日志：`reports\r265_skyscraper_c2_compile.log`；`VBSP_EXIT=0`、`VVIS_EXIT=0`、`VRAD_EXIT=0`；无 leak/ERROR/FATAL；仅一条 `Merging details...Warning: Fell out of small block heap!`。
- BSP：`30,763,309 B`，SHA256 `8E693051BF3FD85E8021F3DD02B16E6A858732D399A6384F6847C33845152DE2`。
- NAV：`3,593,603 B`，SHA256 `00A12185323BDEBBE2DF509A0A66EBCBEFD3C9CE4B8F17B355E2E4379392A59F`；头 BSP 长度 30,763,309。
- 实体 1155、静态道具 668、动态道具 805。
- 补 DCT/VMT 后 PAK 4 条：DCT 1,491,159 B / `64F1DA7B...`，VMT 174 B，无测试残留。
- 工程与游戏 `left4dead2\maps` 的 BSP/NAV 同哈希（`reports\r265_install.json`）。

## 3. BOT 回归

来源：`reports\r265_deck_bot_audit.json`、`reports\r265_deck_bot_console.log`。

- `bots_on_deck=2`、`bots_on_top=2`。
- BOT2：`max_z=400.031`，55 个台面采样。
- BOT3：`max_z=400.031`，56 个台面采样。
- BOT1：停在北侧地面 `(-2870.51,-179.922,376.031)`，0 个台面采样。
- 三人 `max_z` 均不再出现 `412.281`；`bot_pass=true`，但 `pass=false`，仅因 `nav_txt_ok=false`。
- 结论：z412 根因已消除；不能宣称 3/3 全通过。`nav_txt_ok=false` 因 NAV 仍是 R260 内容、仅头长度对齐，未做全量 analyze。

## 4. 视觉/补光

- 空调内嵌后被墙体遮挡；固定相机在 `-3050`、`-3105` 面向西墙都只拍到砖墙，正常机位不可见。
- **未形成明显可见效果**。不能把“空调表面发黑”写成已修复。
- 尝试 `info_lighting` + `lightingorigin`（目标 `-3100 -300 430`，实体 id 991201），编译版 BSP SHA `4B196DE1...`；仍无可见效果，已回退到 `8E69...`。
- 补光前状态备份：`D:\L4D2_Work\r265c_skyscraper_c2_ac_light_20261202-035131`。

## 5. 资源与清理

- 开始可用内存约 5.06 GB，结束约 5.10 GB；无 `left4dead2/vbsp/vvis/vrad` 残留。
- C 盘空闲 `135,137,087,488 B`（125.86 GB）；D 盘空闲 `197,119,512,576 B`（183.58 GB）。
- 删除临时探针：`_r265_bot_probe.bsp`、`_r265_cam_before/after.bsp/.nav`、游戏 `_r265_cam_probe.bsp/.nav`、`r265_cam.nut`、`r265_bot.nav`、失败截图/JSON。
- 保留备份：`r265_skyscraper_c2_ac_20261202-032825`（改前）、`r265b_skyscraper_c2_ac_wall_20261202-034416`（第一次抬升）、`r265c_skyscraper_c2_ac_light_20261202-035131`（第二次墙内嵌/补光前）。
- 回收站：C 2,573 文件 / 917,786,615 B；D 966 文件 / 490,113,559 B；`Clear-RecycleBin C` 挂起超过 120 秒被停止，D 未执行；复核计数未变，**未清空**。

## 6. 下一步

- R266 转 `maze_c2` 1/3 BOT（或 `maze_c3` 西台）；先只读定位承载体，再决定几何/NAV/测试点。
- 至少一轮不再只做 `skyscraper_c2`；R258–R265 连续 8 轮围绕高楼三图，已记入覆盖风险。
- R266 之后安排发布卫生轮：7 图 NAV 头、6 图影子 BSP、6 图 DCT。

## 7. 信心指数

7.0/10。根因、三次编译、最终哈希、2/3 BOT 是硬证据；3/3 未达、`nav_txt_ok=false`、视觉不可见、正式 smoke 未单独做、回收站未清空是扣分项。
