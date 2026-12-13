# R195：完整 BOT 路线验证（出生区 → 烧木闸 → 楼梯 → 128 台板）

## 结论先说

- **完整路线验证通过**：Ellis、Coach、Rochelle 三名 BOT 全部从出生区出发，走 `x=1920` 主路，经楼梯走上 128 台板。
- **R197 更正**：`maze_wood_gate_0` 的刷体在 `x=2666..2792, y=888..904`，不在 `x=1920` 主路上，是东侧支路木闸。原文“BOT 穿过被烧穿的木闸”不成立；BOT 没有必须穿这道闸，木闸只是并行触发。完整路线结论不受影响。
- 18 秒时 Coach、Rochelle 已在台面；40 秒时 Ellis 也到了，三人同框。
- 这一轮**没有改任何几何**：BSP、NAV、VMF 三个哈希与 R193/R194 完全一致。
- 同时抓到一个真实但非致命的问题：`logic_relay` 对两处 `env_fire` 发送 `Extinguish`，引擎报 `bad input/output link`，共 2 条。火本身 `health=10` 会自行烧完，所以没阻塞路线，但控制台不干净。

## 1. 怎么触发烧木闸

VMF 里真实链路：

```text
logic_relay(maze_wood_relay_0) OnTrigger
  -> func_breakable(maze_wood_gate_0) Break，延迟 10 秒
  -> env_fire(maze_wood_fire_0a/0b) Extinguish，延迟 10 秒
  -> point_servercommand 提示 WOOD GATE BURNED THROUGH
```

R195 用控制台 `ent_fire maze_wood_relay_0 Trigger` 触发同一个 relay，不绕过闸门逻辑：

```text
sv_cheats 1;setpos 1920 -200 32;sb_add;sb_add;sb_add;ent_fire maze_wood_relay_0 Trigger;setpos 2400 1935 132;setang 10 270;status;cl_showpos 1
```

玩家先站出生区让三个 BOT 生成，再瞬移到台板；BOT 只能自己走过闸门、楼梯、台面。

## 2. 实拍结果

| 时间 | 画面 | 证据 |
|---|---|---|
| 18 秒 | Coach、Rochelle 已站上 128 台板；左下提示 `WOOD GATE BURNED THROUGH` | `reports/r195_bot_fullroute_18s.png` |
| 40 秒 | Ellis、Coach、Rochelle 三人全部在台板 | `reports/r195_bot_fullroute_40s.png` |

`status` 里三个 BOT 均为 `active`：

```text
# 3 "Ellis" BOT active
# 4 "Coach" BOT active
# 5 "Rochelle" BOT active
```

这说明：

- 出生区到台板的主路 NAV 不是断的；
- 木闸在 `x=2666..2792` 的东侧支路，BOT 走的是 `x=1920` 主路，不依赖木闸；
- 台面南侧 16 级楼梯对 BOT 可用；
- R193 重建后的 NAV 确实在支撑整条主路。

## 3. 发现的 I/O 错误

控制台载入时刷：

```text
!! ERROR: bad input/output link:
!! env_fire(maze_wood_fire_0b,Extinguish) doesn't match type from logic_relay(maze_wood_relay_0)
!! ERROR: bad input/output link:
!! env_fire(maze_wood_fire_0a,Extinguish) doesn't match type from logic_relay(maze_wood_relay_0)
```

对应 VMF 第 52321、52322 行：

```text
"OnTrigger" "maze_wood_fire_0a Extinguish  10 -1"
"OnTrigger" "maze_wood_fire_0b Extinguish  10 -1"
```

判断：

- 两处 `env_fire` 的 `health` 都是 `10`，火烧 10 秒本来就会自己灭；
- 闸门 Break 也延迟 10 秒，所以这两条 `Extinguish` 是冗余输出；
- 不影响 BOT 路线，但会让每次载入刷两条 `!! ERROR`，不符合“日志干净”的要求。

候选修法：

1. 把 `Extinguish` 改成 `Kill`，让 relay 直接移除火实体；
2. 或删掉这两条冗余输出，只保留 `health=10` 自然烧完；
3. 改 VMF 后必须重编译，并重新 `nav_generate`，否则 NAV 会再次 stale。

## 4. 文件状态

| 文件 | 字节 | SHA256 | 是否改动 |
|---|---:|---|---|
| `maps/maze_route_shape.bsp` | 15,130,980 | `B72898D5...` | 否 |
| `maps/maze_route_shape.nav` | 229,070 | `3C291D3C...` | 否 |
| `maps/maze_route_shape.vmf` | 1,623,705 | `077507C5...` | 否 |

测试时临时移走 `bin\libcef.dll`，结束后已还原。

## 5. 局限

1. 烧木闸是 `ent_fire` 触发 relay，不是玩家按 E 的真实交互；下游 Break、火、提示链一致。
2. BOT 是否使用 teleport assist 未排除；画面看到的是三名 BOT 实际在台板上跑动/站立。
3. 本轮没有改几何，15 图 `75/75` 仍是 R192 巡检结论。
4. `env_fire` I/O 错误未修，留待下一轮。

## 6. 下一步

- 修 `env_fire` 的两条坏输出，优先用 `Kill` 或直接删冗余输出；改完重编译 + `nav_generate` + 重跑这三段 BOT 验证。
- 之后再做 VMF 编译期 NAV/stringtable 固化，避免每次重编译都回到 stale NAV。
- 15 图轮转继续，但不再往已密集的出生区堆小道具。

## 信心指数

**9/10**。三名 BOT 在 18 秒/40 秒同框上台板，日志有 `WOOD GATE BURNED THROUGH`，路线结论硬。扣分项是 BOT teleport assist 未排除、`ent_fire` 不是玩家按 E。
