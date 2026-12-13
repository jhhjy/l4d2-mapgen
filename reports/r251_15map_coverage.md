# R251 15 图覆盖状态

本轮只改 `skyscraper_c2`；15/15 已建，R251 实质改动 1/15。R247 全量只读巡检仍为 89/90，唯一失败项是 `maze_alone` 旧 `maze_campaign.vpk` 与 R241 钢构走道后的 loose BSP 不一致；下一次全量巡检排在 R262 前。

## 逐图状态

- `island_c1`：R248 湿沙材质；本轮未动；NAV 未重建。
- `island_c2`：R246 湿沙材质；本轮未动；c1/c2/c3 未并排验收。
- `island_c3`：R237 海面/沙岸、R133 湿沙；本轮未动。
- `wheat_c1`：R238 长降雨；本轮未动；未做 BOT/战斗回归。
- `wheat_c2`：R240 长降雨；本轮未动；DCT 警告未解决。
- `wheat_c3`：R239 长降雨；本轮未动；未做 BOT/战斗回归。
- `maze_alone`：R241 钢构走道；本轮未动；旧 `maze_campaign.vpk` 与 loose BSP 不一致；R199 BOT 未上台板。
- `maze_c2`：R249 U 型高台；本轮未动；NAV 未重建，未做 BOT/走台。
- `maze_c3`：R250 错位低台；本轮未动；NAV 旧头不匹配，未做 BOT/走台。
- `metro_c1`：R245 站台盲道钉；本轮未动；只拍 1 条长条；NAV 只同步头。
- `metro_c2`：R244 站台盲道钉；本轮未动；只覆盖 8 条中的 1 条；旧 4 个 `r126_detail_*` 未补回。
- `metro_c3`：R243 楼梯首级防滑条；本轮未动；只捕捉一段黄色条。
- `skyscraper_c1`：R171 消防栓等旧轮；本轮未动；缺近期终审。
- `skyscraper_c2`：R251 屋顶检修台 + 工作灯 + 旧井盖补回；已改，默认 smoke 和同机位 pass；台侧偏暗，NAV 旧头 29,321,868 与新 BSP 30,585,153 不匹配，未做 BOT/走台阶。
- `skyscraper_c3`：R242 杂草静态化；本轮未动；807 静态杂草 fadedist 未回归。

## 规则与结论

- 15 图全部在册；R251 只改 `skyscraper_c2`，其余 14 图未动。
- 下一次全量只读巡检仍在 R262 前；R247 的 89/90 结论继续有效，不能宣称 15 图全绿。
- 不允许长期跳过同一张图；`skyscraper_c2` 已补，`maze_alone` 的 VPK/loose BSP 对齐是近期优先。
- 本轮没有复制其他高楼图的台子；`skyscraper_c2` 使用独立的 5 个 brush 检修台和 3 盏补光。

## 数据来源

- `reports/r251_skyscraper_c2_final_audit.json`（pass=true）
- `reports/r251_skyscraper_c2_default_smoke.json`（pass=true）
- `reports/r251_skyscraper_c2_camera_capture_before.json` / `_after.json`
- `reports/r251_skyscraper_c2_pak_dct.json`
- `reports/r251_skyscraper_c2_cleanup.json`
- `reports/r251_15map_coverage.md`
- `reports/r247_15map_full_readonly_audit.json` / `.md`（89/90）
