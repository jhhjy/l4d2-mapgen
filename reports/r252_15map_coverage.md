# R252 15 图覆盖状态

本轮只改 `maze_alone` 的战役 VPK 一致性；15/15 已建，R252 实质改动 1/15。R247 全量只读巡检仍为 89/90，唯一失败项的 `pack_match` 已在定向审计中修复，但本轮没有重跑 15 图全量，不能直接宣称全量 90/90；下一次全量巡检仍在 R262 前。

## 逐图状态

- `island_c1`：R248 湿沙材质；本轮未动；NAV 未重建。
- `island_c2`：R246 湿沙材质；本轮未动；c1/c2/c3 未并排验收。
- `island_c3`：R237 海面/沙岸、R133 湿沙；本轮未动。
- `wheat_c1`：R238 长降雨；本轮未动；未做 BOT/战斗回归。
- `wheat_c2`：R240 长降雨；本轮未动；DCT 警告未解决。
- `wheat_c3`：R239 长降雨；本轮未动；未做 BOT/战斗回归。
- `maze_alone`：R241 钢构走道；R252 包内 BSP 11,364,143 B / `48D09...`、NAV 295,306 B / `85201...` 已与 loose/游戏对齐；临时包载入 pass；未做 BOT/走台阶；NAV 未 `nav_generate`。
- `maze_c2`：R249 U 型高台；本轮未动；NAV 未重建，未做 BOT/走台。
- `maze_c3`：R250 错位低台；本轮未动；NAV 旧头不匹配，未做 BOT/走台。
- `metro_c1`：R245 站台盲道钉；本轮未动；只拍 1 条长条；NAV 只同步头。
- `metro_c2`：R244 站台盲道钉；本轮未动；只覆盖 8 条中的 1 条；旧 4 个 `r126_detail_*` 未补回。
- `metro_c3`：R243 楼梯首级防滑条；本轮未动；只捕捉一段黄色条。
- `skyscraper_c1`：R171 消防栓等旧轮；本轮未动；缺近期终审。
- `skyscraper_c2`：R251 屋顶检修台 + 工作灯 + 旧井盖补回；本轮未动；台侧偏暗，NAV 旧头不匹配，未做 BOT/走台阶。
- `skyscraper_c3`：R242 杂草静态化；本轮未动；807 静态杂草 fadedist 未回归。

## 规则与结论

- 15 图全部在册；R252 只处理 `maze_alone`，其余 14 图未动。
- 本轮没有新增地图几何、灯光、天气或实体，只替换战役包内的 `maze_alone.bsp` 与 `.nav`。
- R247 的 89/90 结论继续有效；R252 只证明 `maze_alone` 的定向 `pack_match` 通过，不等于全量 90/90。
- 下一次全量只读巡检在 R262 前；在此之前继续单图单改动。
- `maze_alone` 的包内对齐完成，后续优先做钢构走道 BOT/走台阶或入口引导，不再重复打包。

## 数据来源

- `reports/r252_maze_alone_vpk_audit.json`
- `reports/r252_maze_alone_pack_audit.json`
- `reports/r252_maze_alone_cleanup.json`
- `reports/r252_15map_coverage.md`
- `reports/r247_15map_full_readonly_audit.json` / `.md`（89/90）
