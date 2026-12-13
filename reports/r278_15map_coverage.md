# R278 15 图覆盖表（2026-12-02 13:37）

| # | 地图 | 构建 | 本轮动作 | 阻塞/下一步 |
|---|---|---|---|---|
| 1 | island_c1 | 已建 | 未动 | 6 图之一：NAV 头仍在战役 VPK；海滩/浪线细节 |
| 2 | island_c2 | 已建 | 未动 | 同上；外侧海滩/泳池边 |
| 3 | island_c3 | 已建 | 未动 | 同上；海滩远景 |
| 4 | wheat_c1 | 已建 | 未动 | NAV 头在战役 VPK；田埂/灌溉 |
| 5 | wheat_c2 | 已建 | 未动 | NAV 头在战役 VPK；雷声人耳/闪电视角 |
| 6 | wheat_c3 | 已建 | 未动 | NAV 头在战役 VPK；通信节点周边 |
| 7 | maze_alone | 已建 | 未动 | 2/3 上台；PVS `-fast`、HDR 重焙待收口 |
| 8 | maze_c2 | 已建 | 未动 | 3/3 上 z32 已过；待正式人类带队/战斗/换关 |
| 9 | maze_c3 | 已建 | 未动 | BOT 0/3 未验证；fail_count=3 → 暂停 BOT，等确定性走行方法 |
| 10 | metro_c1 | 已建 | **本轮：工程 NAV 补齐 + 正式 smoke** | NAV 3,603,919 B / `3DEDD6...`，工程/游戏同哈希；PVS 2,358,668；下一步站台细节/BOT/换关 |
| 11 | metro_c2 | 已建 | 未动 | 工程 `maps/campaign/metro_c2.nav` 仍缺；站台细节 |
| 12 | metro_c3 | 已建 | 未动 | 工程 `maps/campaign/metro_c3.nav` 仍缺；其他站位 |
| 13 | skyscraper_c1 | 已建 | 未动 | 立面/屋顶层次 |
| 14 | skyscraper_c2 | 已建 | 未动 | `nav_txt_ok=false` 连续 2 次；BOT 3/3 已过 |
| 15 | skyscraper_c3 | 已建 | 未动 | 待补专项 |

- 覆盖：15/15 已建，15/15 有实质优化记录；整体发布仍 0/15。
- 本轮只点名 1 张图（`metro_c1`），未触碰其他 14 图。
- `metro_c1` 工程 NAV 缺口关闭；`metro_c2`/`metro_c3` 工程 NAV 仍缺；`maze_c3` fail_count=3 暂停 BOT。
