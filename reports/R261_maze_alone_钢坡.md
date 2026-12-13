# R261 maze_alone 楼梯井：12 级钢梯替换为连续钢坡

- 目标图：`maze_alone`；15/15 已建，15/15 有历史实质优化；本轮正式改动 **1/15**；其余 14 图未动。
- 结论：**坡体已进 world、进 BSP、生成坡面 NAV，BOT 从坡面可升到 z192 走道并通过**；但低区 z0 下方仍不是合法入口，低区起走的 BOT 仍会卡在坡体东侧，不能宣称“低区→走道全链路”完成。

## 1. 本轮唯一正式改动

把 `maze_alone` 楼梯井的 12 级窄踏步（solid `5896,5889,5882,5875,5868,5861,5854,5847,5840,5833,5826,5819`）删除，改为一个实体楔形钢坡 `6173`：

- bbox：`x2110..2174 / y1528..1810 / z0..192`；
- 坡面：南端 y1528 顶面 z1，y1792 到 z192，坡度 `35.89°`；
- 坡顶 y1792..1810 为 18 单位水平 landing，伸进 z192 走道，消除原先 12 单位的断口；
- 材质 `metal/metalfloor001a`，side 数 7（斜顶、水平顶盖、底面、南北立面、东西侧面）。

VMF：`1,870,415 B / EB275862EAC877AA0A89EC5D6032C1694C0A3FBE8548545B1291E4D7920A516A`，solid `1021→1010`。

## 2. 三次失败与修正（同类失败两次后换方案）

1. 第一次把 `6173` 插到 world 结束 `}` 之后，`srctools` 只解析到 `826` brush，BSP 中没有坡体；已回滚。
2. 第二次用 `rfind` 仍误插到 `viewsettings` 后；改为按行花括号配对定位 `world` 真正结束行，`6173` 才进入 world。
3. 第一次进 world 的坡体东西两侧点序反了，BSP 里 x 平面互斥成空体；按已验证的 `5791` 走道 brush 绕序修正为东面从 y1 起、西面从 y1 顶边起。
4. 坡顶与走道之间有 12 单位 NAV 缺口，BOT 停在 z144；给坡顶加 18 单位水平 landing，`deck_to_upper` 仍为 false（探测点在 z184 坡面），但 BOT 已能实际走到 z192。

## 3. 编译与 NAV

- 编译：`VBSP/VVIS/VRAD_EXIT=0`，无 leak/error；nav_generate 前 BSP `9,051,792 B`，最终 BSP `10,543,668 B / 381C39B0046D9D21D1F4A1C4D0BB9D004A72260807B88D6111F79B72A0696E9E`。
- NAV：`292,346 B / 5BFA7F178924AFC0B34F1C77E9E45B8F0426A1DA4B14B0AC9F032CAD0CEC7EDF`，头部 offset 12 = `10,543,668`；`nav_generate` 生成的 NAV 头原本仍是 9,051,792，已在脚本内改为最终 BSP 大小。
- NAV 查询（697 面）：
  - `ramp_low id=2151 c=2137.5,1587.5,44.4114`
  - `ramp_high id=2153 c=2137.5,1712.5,134.847`
  - `low_to_deck ok=true count=21`
  - `deck_control ok=true count=1`
  - `ramp_bottom` / `ramp_top` 仍 `null`（探测点落在 NAV 面边界外），不能写“坡面全段有面”。
- 正式文件：工程与游戏目录 BSP/NAV 同哈希；VMF 仅在工程。

## 4. BOT 实测

- 测试脚本：`tool/r253_bot_probe.nut`（临时探针，不属于正式地图）；主机钉在 `(2142,2000,192)`，BOT 投在坡面中段 `(2142,1587,45)` 等。
- 结果：`pass=true`；BOT `Rochelle` 71 个采样，`max_z=192.031`、最终 `(2132.85,1943.38,192.031)`、`on_deck=true`。
- 之前从低区 z0 `(2260,1600,1)` 起走仍失败：BOT 移动到 `(2190,1636,0)` 后卡在坡体东侧；日志 `ResolveStuckSituation ... at (2180,1600,0)`。低区 z0 是平台下方死角，不能作为上坡入口。
- 从 z96 平台投放也不通过：BOT 先到 `z106`，随后向东跑回 `z0`；平台与走道之间没有有效 NAV 路线。

## 5. 证据

- `reports/r253_maze_alone_bot_f12_75s.png`：1280×720，`1,699,641 B / E45F2B4F34D1481148C130FDC414972C8AD572AEBF35F9F7229F53110BFC0A18`，Rochelle 站在花纹钢坡/走道上。
- `reports/r261_maze_alone_formal_smoke.png`：1280×720，`1,629,448 B / 37FA342B2D0947D9D4FE5927897492679982C1830532CC68677791E9676B5CD8`，正式图出生点 smoke。
- `reports/r261_formal_smoke.json`：`loaded=true`、`bad=[]`、BSP/NAV 哈希同上。
- `reports/r253_bot_probe_f12_audit.json`：`pass=true`、`max_z=192.031`、`on_deck=true`。
- `reports/r261_nav_query_audit.json`：`low_to_deck=true count=21`、`ramp_low/ramp_high` 有面、`ramp_top=null`。
- `reports/r261_bsp_ramp_probe.json`：`brush_count=1010`、坡体 `idx=826`、bbox 与平面法线。
- `reports/r254_maze_alone_stairwell_compile.log`：最终编译日志；`reports/r261_nav_generate.log`：`NAV_HEADER_PATCHED=9051792->10543668`。
- 备份：`D:\L4D2_Work\r261_final_install_20261201-2235`（VMF/BSP/NAV 与游戏 BSP/NAV）。

## 6. 参考

- Valve Developer Wiki：`https://developer.valvesoftware.com/wiki/Nav_Mesh`
- Valve Developer Wiki：`https://developer.valvesoftware.com/wiki/Nav_Mesh_Editing/en`
- Valve Developer Wiki：`https://developer.valvesoftware.com/wiki/Nav_Mesh/Console_commands`
- Valve Developer Wiki：`https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes`

## 7. 欠账与下一步

- 低区 z0 到坡底的物理入口仍未解决：NAV 路径说 `low_to_deck=true`，但 BOT 在坡体东侧被实心坡侧挡住；要么给低区加真实侧向入口/踏步，要么承认楼梯井是“走道→低区”单向下行。
- `ramp_bottom`、`ramp_top` 探测点仍 `null`；下一步用 NAV 面中心而不是固定坐标复测，确认坡面首尾覆盖。
- R262 前补一次 15 图全量只读巡检；当前仍是 R247 的 89/90，不能写 90/90。
- `maze_c2` 1/3 BOT、`maze_c3` 西台、`metro_c1` PVS、`wheat_c2` DCT、`skyscraper_c1` 终审继续排队。

信心指数：**8/10**。坡体几何、BSP brush、NAV 面、BOT 到 z192、正式 smoke 都有硬证据；扣分项是低区入口仍未打通、`ramp_top=null` 与未做全图巡检。
