# R254 15 图覆盖状态

本轮只做 `maze_alone` 钢梯楼梯井与 NAV 诊断；15/15 已建，R254 实质改动 1/15。未重跑 15 图全量巡检；R247 的 89/90 旧结论继续有效，下一次全量巡检仍排在 R262 前。

## 逐图状态

- `island_c1`：R248 湿沙材质；本轮未动。
- `island_c2`：R246 湿沙材质；本轮未动。
- `island_c3`：R237 海面/沙岸；本轮未动。
- `wheat_c1`：R238 长降雨；本轮未动。
- `wheat_c2`：R240 长降雨；本轮未动；DCT 警告仍未解决。
- `wheat_c3`：R239 长降雨；本轮未动。
- `maze_alone`：R254 开钢梯楼梯井；BSP `11,355,924 B` / `B470...`、NAV `298,980 B` / `2FDC...`；`low_to_hole` 通，`hole_to_deck` 不通；BOT `max_z=0`，`pass=false`。
- `maze_c2`：R249 U 型高台；NAV 旧头不匹配，未 BOT 回归。
- `maze_c3`：R250 错位低台；NAV 旧头不匹配，未 BOT 回归。
- `metro_c1`：R245 站台盲道钉；只拍 1 条长条。
- `metro_c2`：R244 站台盲道钉；只覆盖 8 条中的 1 条。
- `metro_c3`：R243 楼梯首级防滑条；只捕捉一段黄色条。
- `skyscraper_c1`：R171 消防栓等旧轮；缺近期终审。
- `skyscraper_c2`：R251 屋顶检修台；NAV 旧头不匹配，未 BOT 回归。
- `skyscraper_c3`：R242 杂草静态化；未做 fadedist 回归。

## 结论

- 15 图全部在册；本轮没有新增其他地图的几何/材质/天气改动。
- `maze_alone` 楼梯井几何已编译进 BSP，但 NAV 仍不给 1–12 级踏步生成可走面；不能记作“钢梯可通行”成功项。
- 失败方案已退役两条：`nav_mark_walkable + nav_generate_incremental`、`srctools` 导出 VMF 的 `toolsclip` 导步坡；下一轮不重复。
- 下一次全量只读巡检在 R262 前；在此之前继续单图单改动。

## 数据来源

- `reports/R254_maze_alone_钢梯楼梯井_NAV诊断.md`
- `reports/r253_bot_probe_f12_audit.json`
- `reports/r253_bot_probe_f12_console.log`
- `reports/r254_stairwell_carve.json`
- `reports/r247_15map_full_readonly_audit.json` / `.md`（89/90）
