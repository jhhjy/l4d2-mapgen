# R260 15 图覆盖表

## 本轮覆盖

- 15/15 已建。
- 15/15 有历史实质优化记录。
- R260 正式改动 1/15，唯一图：`skyscraper_c2`。
- 本轮只做 `skyscraper_c2` 检修口视觉收口；其余 14 图未动。
- R260 最终 BSP `30,766,993 B / 39970...`；NAV `3,593,603 B / 79E93...`；VMF `5,437,007 B / E476...`。
- 15 图逐图状态与下轮优先级如下；不能把“已建/有历史记录”等同于“已完成验收”。

| # | 图 | 最近证据 | 状态/风险 | 下轮 |
|---|---|---|---|---|
| 1 | island_c1 | R248 湿沙岸线 | 历史视觉改动；无 R260 回归证据 | 保持观察 |
| 2 | island_c2 | R246 湿沙岸线 | 历史视觉改动；无 R260 回归证据 | 保持观察 |
| 3 | island_c3 | R237 海平线 | 历史视觉改动；无 R260 回归证据 | 保持观察 |
| 4 | wheat_c1 | R238 田块/道路/树林 | 历史视觉改动；无 R260 回归证据 | 保持观察 |
| 5 | wheat_c2 | R240 出生点降雨 | DCT 警告未解决；无 R260 回归证据 | R263+ 处理 DCT |
| 6 | wheat_c3 | R239 麦田雨丝 | 历史视觉改动；无 R260 回归证据 | 保持观察 |
| 7 | maze_alone | R254 楼梯井只读 | `hole_to_deck=false`、BOT `max_z=0`、`pass=false`；全图最弱 | 高优先，R264 前后 |
| 8 | maze_c2 | R255 BOT 30/75s | 1/3 BOT 留地面 | 高优先 |
| 9 | maze_c3 | R256 BOT 3/3 上桥/东台 | 西台 `westdeck_control=0`、`west_step2/3=null` | 中优先 |
| 10 | metro_c1 | R245 盲道/默认 smoke | PVS 仍 0 | 中优先 |
| 11 | metro_c2 | R244 盲道/站台细节 | 历史视觉改动；无 R260 回归证据 | 保持观察 |
| 12 | metro_c3 | R243 楼梯防滑条 | 历史视觉改动；无 R260 回归证据 | 保持观察 |
| 13 | skyscraper_c1 | R171 消防栓等 | 缺近期终审 | 中优先 |
| 14 | skyscraper_c2 | R260 门框/导轨 + BOT 回归 | BOT 1/3 严格上 z400、2/3 上 z412 上层沿；灯未形成可见光斑；正式图已安装 | R261 最高优先 |
| 15 | skyscraper_c3 | R242 装卸区 | 历史视觉改动；无 R260 回归证据 | 保持观察 |

## BOT 与质量状态

- `skyscraper_c2`：R260 `bots_on_deck=1`、`bots_on_top=2`、`pass=false`、`nav_txt_ok=false`；R259 曾 3/3 上 z400 主台，因此 R260 是回归，不能写通过。
- `maze_alone`：R254 `hole_to_deck=false`、BOT `max_z=0`、`pass=false`。仍是最弱。
- `maze_c2`：R255 1/3 BOT 留地面。
- `maze_c3`：R256 3/3 上中央桥/东台；西台控制面 0。
- `metro_c1`：PVS 仍为 0。
- `wheat_c2`：DCT 警告未解决。
- `skyscraper_c1`：缺近期终审。
- 其余图：无 R260 新回归，保持上一轮状态。

## 巡检

- R247 全量只读巡检 `89/90`。
- R256/R257/R258/R259/R260 未重跑全量，不能写 `90/90`。
- R262 前需要一次全图巡检；R260 本轮只做 `skyscraper_c2`，未把其余 14 图当作已验证。
- R260 本轮已点名目标图 `skyscraper_c2`，未长期跳过任何图；最弱图 `maze_alone` / `maze_c2` 仍排在下一轮候补。

## 下轮优先

1. R261：`skyscraper_c2` BOT 回归定位 + 检修灯可见光斑；先用 R259 正式 BSP 做同脚本对照。
2. R262：15 图全量只读巡检，更新 89/90 旧结论。
3. R263+：`maze_alone` 楼梯井 `hole_to_deck=false`，再做 `maze_c2` 1/3 BOT。
4. 后续：`maze_c3` 西台、`metro_c1` PVS、`wheat_c2` DCT、`skyscraper_c1` 终审。
