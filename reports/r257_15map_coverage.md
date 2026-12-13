# R257 15 图覆盖状态

本轮只做 `skyscraper_c2` 检修台 NAV 诊断与探针验证；正式 BSP/VMF/NAV 未改。15/15 已建，R257 实质改动 0/15。未重跑 15 图全量巡检；R247 的 `89/90` 旧结论继续有效，下一次全量巡检排在 R262 前。

## 逐图状态

- `island_c1`：R248 湿沙材质；本轮未动。
- `island_c2`：R246 湿沙材质；本轮未动。
- `island_c3`：R237 海面/沙岸；本轮未动。
- `wheat_c1`：R238 长降雨；本轮未动。
- `wheat_c2`：R240 长降雨；本轮未动；DCT 警告仍未解决。
- `wheat_c3`：R239 长降雨；本轮未动。
- `maze_alone`：R254 开钢梯楼梯井；BSP `11,355,924 B` / `B470...`、NAV `298,980 B` / `2FDC...`；`low_to_hole` 通，`hole_to_deck` 不通；BOT `max_z=0`，`pass=false`；仍是最弱项。
- `maze_c2`：R255 重建 NAV；BSP `14,288,433 B` / `10AD...`、NAV `200,275 B` / `55CB...`（头 `14,288,433`）；BOT 2/3 上 U 台 `z=32.03`，`pass=true`；VPK 已只替换 c2 NAV。
- `maze_c3`：R256 重建 NAV；BSP `15,805,799 B` / `768A...`、NAV `211,177 B` / `43FF...`（头 `15,805,799`）；3/3 BOT 上低台/桥面；VPK 只替换 c3 NAV；西台控制面 `0` 未收口。
- `metro_c1`：R245 站台盲道钉；PVS 仍为 0，只拍 1 条长条。
- `metro_c2`：R244 站台盲道钉；只覆盖 8 条中的 1 条。
- `metro_c3`：R243 楼梯首级防滑条；只捕捉一段黄色条。
- `skyscraper_c1`：R171 消防栓等旧轮；缺近期终审。
- `skyscraper_c2`：R251 屋顶检修台；R257 诊断确认主台/北踏步在候选 NAV 中没有 NAV 面，最近面全指回 `z376.031` 屋顶地面或台下；踏步加深、移除空调、三级 8 高踏步、world brush 化四组探针均无效；BOT `pass=false`、`bots_on_deck=0`；正式 NAV 仍是 `3,604,582 B` / `8288...` 旧头，未写候选。
- `skyscraper_c3`：R242 杂草静态化；未做 fadedist 回归。

## 结论

- 15 图全部在册；R257 没有新增其他地图的几何/材质/天气改动。
- `skyscraper_c2` 是当前唯一“台面几何存在但 NAV 不采样”的硬阻塞；正式改动 0/15。
- `skyscraper_c2` 候选 NAV 生成完成后再保存仍 `3,378` 面，全图 `z>390` 的 NAV 面有 `56` 个，但检修台范围内一个都没有。
- 下一步优先“手工 NAV 面”或“把台面降到现有 NAV 地面”；在验证前不重复 `nav_generate` 探针。
- 下一次全量只读巡检在 R262 前；在此之前继续单图单改动。

## 数据来源

- `reports/R257_skyscraper_c2_检修台NAV诊断.md`
- `reports/r257_skyscraper_c2_bot_audit.json`
- `reports/r257_skyscraper_c2_retest_audit.json`
- `reports/r257_skyscraper_c2_setpos_audit.json`
- `reports/r257_nav_nearest_audit.json`
- `reports/r257_step_nav_audit.json`
- `reports/r257_noac_probe_audit.json`
- `reports/r257_stair_navgen_audit.json`
- `reports/r257_worlddeck_navgen_audit.json`
- `reports/r257_worlddeck_nav_nearest_console.log`
- `reports/r247_15map_full_readonly_audit.json` / `.md`（`89/90`）
