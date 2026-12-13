# R238 wheat_c1 长降雨与全图覆盖记录

## 目标

用户明确说过：允许长时间下雨、降雨不要局部。R238 只动 `wheat_c1` 一张图，只做一个高价值改动：把“雨太短”改成“进图就是长时间大雨”，不改 c2/c3，也不碰共享脚本 `r88_weather`。

## 根因

- `wheat_c1.vmf` 只有 1 个 `func_precipitation`，体积 x/y `±7800.31`、z `-352..4536.3`，`preciptype 6`、`targetname rain`。它已经覆盖全图，不是“只有出生点一小块”。
- 真正问题是它引用共享 `r88_weather`：clear 8–18 秒、light 12–30 秒、mid 18–40 秒、heavy 45–80 秒；雨幕短，远看就容易像局部阵雨。
- 引擎层面 `func_precipitation` 仍只渲染摄像机附近的粒子；远处雨幕不会无限铺开，这是引擎限制，不是体积没覆盖。

## 改动

- 新增 `scripts/vscripts/r88_weather_wheat_c1.nut`，只服务 c1：
  - clear 5–9 秒，den 0；
  - light 60–100 秒，den 100；
  - mid 120–200 秒，den 180；
  - heavy 180–300 秒，den 220；
  - 开局固定 `phaseIndex=3`，进图即 heavy，避免先空等晴天。
- `wheat_c1.vmf` 的 `r88_weather_script` 从 `vscripts r88_weather` 改为 `vscripts r88_weather_wheat_c1`。
- 重新编译 `wheat_c1.bsp`；`wheat_campaign.vpk` 替换 c1 BSP，并把 c1 专用脚本加入包内，装到别的机器也不依赖 loose 脚本。
- 没有改 `wheat_c2/c3` 的共享天气脚本，没有使用 `env_screenoverlay` 贴图雨，没有自制 stock 雨材质。

## 证据

- `reports/r238_wheat_c1_after10.png`：第一人称实拍，麦田上方能看到连续雨丝；为让降水在相机里显示，取证时临时把玩家钉在田地上空，终版 BSP 已移除相机/取证脚本。
- `reports/r238_wheat_c1_after4.png`：相机广角，田块、道路、树林整体关系。
- `reports/r238_wheat_c1_before.png`：改前出生木屋，室内看不到雨。
- `reports/r238_wheat_c1_final_spawn.png`：终包出生图，HUD 正常，无相机 rig。
- `reports/r238_wheat_c1_final_console.log`：`Map: wheat_c1` 1 次，`[r88 wheat_c1] heavy renderamt=220 dur=272`，extents 0、fatal 0、旧 `[r88 weather]` 0 次。
- 相机取证时还看到 `-2500,-2500,980` 附近一栋疑似悬空农舍，已存 `r238_wheat_c1_floating_house.png`，本轮不修，列为下一个 c1 候选。

## 数据

- VMF `2,652,087 B` / `BBE423D7A68245BF771FFD46584C7817DA4CF52B2109401963D768F6E9FFE29B`
- BSP `47,710,160 B` / `D0F43C4938FC01EA8DB7DEC217FB3909A65DA30B15556DACCCAD105AB466AC59`
- c1 脚本 `1,391 B` / `C1BFF8473045A919E9E7B034137BE33A4F1B8F8C085C47F540A8B6EA48BB9B84`
- `wheat_campaign.vpk` `112,345,156 B` / `7EF8D4DF...` → `144,806,265 B` / `5F6D4102...`
- VPK 条目 202 → 203，新增 `scripts/vscripts/r88_weather_wheat_c1.nut`，原有条目只变 `maps/wheat_c1.bsp`。
- 游戏 addons 包、游戏 loose BSP、项目包同哈希；游戏脚本同哈希。
- 编译：`VBSP_EXIT=0`、`VVIS_EXIT=0`、`VRAD_EXIT=0`，无 leak。

## 审计

`r238_wheat_c1_final_audit.json`：38/38 `all_pass=true`。终包 smoke 在移除 loose BSP 和 loose 脚本后，只靠 `wheat_campaign.vpk` 也能载入，console 仍出现 c1 长雨标记。

## 局限

- 雨仍是 `func_precipitation` 局部粒子，远处不可能像体积雾一样铺满；本轮只解决时长和开局可读性。
- 只改了 c1；`wheat_c2/c3` 仍用共享短天气脚本，三张麦田图的雨节奏不一致。
- 没有湿路、积水、屋檐滴水、雨声空间化；没有 BOT/NAV/战斗回归。
- 相机取证用的临时玩家钉住不是正常玩法；终版已拆除，不能把取证图当作实际出生视角。
- 疑似悬空农舍未确认实体、未修复。

## 全图覆盖

- R238 目标：`wheat_c1`（已改，已打包，已 smoke）。
- 海岛三章最近轮次：`island_c1` R235、`island_c2` R236、`island_c3` R237，均交付但用户未明确验收。
- 麦田：`wheat_c1` R238；`wheat_c2` R233 积水；`wheat_c3` 仅 R232 审计后未复检。
- 其余：`metro_c2`、`skyscraper_c1` 长期未动；`maze_*`、`metro_c1/c3`、`skyscraper_c2/c3` 仍是 R232 审计基线。
- 全图巡检：R232 是最近一次全量审计；按每 15 轮节奏，下一次全量巡检排在 R247 前。
- 下一轮优先：`wheat_c1` 悬空农舍，或长期未动的 `metro_c2`/`skyscraper_c1`；仍只做一张图一个改动。

## 收尾

- 编译 staging `D:\L4D2_Work\r238_stage_wheat_c1` 已删；临时 `r238_cam.nut` 已从游戏与工程移除，备份在 `D:\L4D2_Work\r238_wheat_c1_rain_20261201-023616\r238_cam_test.nut`。
- 游戏与编译器进程已关闭；回收站清空命令见资源记录。
- 备份：`D:\L4D2_Work\r238_wheat_c1_rain_20261201-023616\`（pre VMF/BSP/包、游戏包与 loose BSP、相机脚本备份）。
