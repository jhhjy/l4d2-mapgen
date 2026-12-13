# R206 maze_alone 侧路碰撞回归

- 结论：主路没有被 R205 新增静态件堵死；已实测的消防栓和木箱没有碰撞，玩家会直接穿过。其余 4 类侧路模型尚未逐件顶撞，不能判定 16 个全部无碰撞。
- 本轮没有改 BSP / NAV / VPK；地图仍是 R205 最终版：BSP `15,818,196 B` `870F0DFC28D7919A2C8868B139403E8026854310743A263DB90D17016E72FB8F`，NAV `259,017 B` `FDB57CE0DF73BC8CCD8DF4CA79E5DDBD9ED00ED3E99AD3187F3790F1D3149971`。

## 主路 BOT

- 完整路线：出生 `1920 -200 32`，F9 烧木闸后瞬移 `2400 1935 132` 到台板。
- 18 秒：Ellis、Rochelle 已在台板，Coach 未入画。
- 40 秒：Ellis、Rochelle 在台板，Coach 在左侧楼梯附近，三人 HUD 都存活。
- console 有两处 `env_fire(...Extinguish)` 与 `logic_relay(maze_wood_relay_0)` 类型不匹配的 bad link，但画面里木闸已打开，BOT 能继续上台板。
- 证据：`reports/r206_fullroute.log`、`reports/r206_fullroute_18s.png`、`reports/r206_fullroute_40s.png`。

## 侧路目标 BOT

- 第一次 `r206_bot_side.ps1` 的 cfg 用单引号 here-string，`$TargetPos/$TargetAng` 被原样写进配置，console 报 `Usage: setpos ...`，目标测试无效。
- 修复为字符串拼接后重跑：玩家落到 `3185 2442 62.08`，面向西，消防栓在正前方。
- 45 秒：消防栓居中、底座落地；Ellis 在左侧墙边，后方有一具 BOT 尸体。
- 90 秒：Ellis 仍在消防栓附近绕行，没有穿过消防栓。
- 证据：`reports/r206_side_bot2.log`、`reports/r206_side_45s.png`、`reports/r206_side_90s.png`；废测 `reports/r206_side_bot.log` 保留作对照。

## 玩家正面碰撞

- 消防栓：起点 `3185 2442`，yaw 180 朝西，按住 W 4 秒，终点 `2576.03 2442 62.03`。消防栓在 `3112 2442`，玩家向西越过约 536 单位，直接穿过去了。
- 木箱：起点 `196 878`，yaw 0 朝东，按住 W 3 秒，终点 `465.97 878 62.03`。木箱在 `296 878`，玩家越过木箱后停在东墙，也穿过去了。
- 证据：`reports/r206_collide_walk.log`、`reports/r206_collide_after.png`、`reports/r206_crate_walk.log`、`reports/r206_crate_after.png`。

## 原因与影响

- 至少 `firehydrant` 和 `static_crate_40` 这两个模型没有碰撞体；`prop_static` 只把它们烘进 staticprop lump，不会凭空生成碰撞。`garbage_can002`、`tire001`、`highway_barrel001`、`newspaper_dispensers` 四类还没逐一顶撞，不能当作已确认。
- R205 之前同一位置是 `prop_dynamic`，代码里明确写了 `solid="0"`，本来就不挡人。因此已实测的消防栓和木箱没有玩法回归，但 R205 的“静态件带碰撞”表述至少对这两类是错的，已把生成器注释改成“视觉密度，不挡路”。
- 影响：消防栓、木箱这类大体量物件看起来是实体，玩家却能穿过，不符合现实物理直觉；小轮胎、纸报箱穿过影响较小。

## 下一步

- 若要让消防栓、木箱、垃圾桶、油桶真正挡人，R207 优先给大体量件加 `toolsplayerclip` 包围盒，保留 `prop_static` 外观和静态计数；玩家会被挡住，BOT 走 NAV 不受影响。
- 或者改回 `prop_dynamic solid=6`，但会减少静态件数量，并需要重新 nav。
- 本轮不改包，等 R207 决定实体化方案后再统一编译、vvis、nav、打包和 15 图巡检。

## 信心指数

- 8/10。碰撞结论有 HUD 坐标和实拍双重证据；但只实测了消防栓、木箱两类代表模型，剩余 4 类未逐件验证，不能外推到 16 个全部无碰撞。
