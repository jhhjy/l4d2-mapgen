# R255 maze_c2 NAV 重建与 U 台 BOT 回归

- 轮次：R255（2026-12-01）
- 目标图：`maze_c2`
- 唯一正式改动：重建 `maze_c2.nav`，并把新 NAV 同步进 `maze_campaign.vpk`；正式 BSP/VMF/几何未改。

## 1. 结论

R249 留下的 U 型高台“几何已进 BSP、旧 NAV 不匹配”欠账，本轮完成 NAV 重建与 BOT 实测。

- 旧正式 NAV：`18,910 B` / `2E3B9B...`，头 offset 12=`15,505,004`，与新 BSP 不匹配。
- 新正式 NAV：`200,275 B` / `55CB5B84F558FD65EFB6A135B014BAF37B6CA45D877EA4BF213DEED35BB6CD58`，头 offset 12=`14,288,433`，与正式 BSP 一致。
- 正式 BSP：`14,288,433 B` / `10AD74DD9EB72188FBB6597EDF5186A9082FE189E6561D578214714301AAD7F9`，638 实体 / 243 静态道具；未改。
- 正式 VMF：`1,831,114 B` / `2B4F599C3A432D3CFC2E230405F45D5F72F8F7AB4A22CEF116724983F958C60A`；未改。

## 2. NAV 与 BOT 实测

测试载体是临时探针 `_r255_bot_probe`：在正式 BSP 上追加一个 `logic_script`（`vscripts r255_bot_probe`），不改正式几何。

- 探针 BSP：`14,288,617 B` / `86322861519CB424E0A164807B0CF76FCA29451CF5EB0E1665479996661A4215`，639 实体 / 243 静态道具。
- NAV 生成：`nav_generate;nav_save` 一次成功，最终 `R255_NAVCOUNT n=636`；探针 NAV `200,275 B` / `EAC4D72F...`，头 offset 12=`14,288,617`。
- NAV 查询：`ground` id=381 中心 `(1787.5,1325,0.03125)`；`deck` id=1268 中心 `(1875,1675,32.0313)`；`ground_to_deck ok=true count=6`，`deck_control ok=true count=1`。`step1/step2/step4` 精确点仍为 `null`，但 BOT 已实际经可走连接上台，不能再用“踏步点无面”直接判死。
- BOT 回归：3 名 BOT，2 名最终在 U 台 `z=32.0313`（坐标 `1786.59,1547.65` / `2015.67,1524.49`），1 名留在庭院地面 `z=0.03125`；`pass=true`。
- 主机钉在南横台 `(1920,1680,32)`，角度 `15 90 0`；脚本先 `Disable maze_center_panic`，避免尸群遮挡。

## 3. 取证

- 截图：`reports/r255_maze_c2_bot_30s.png`、`r255_maze_c2_bot_75s.png`，均 1280×720。
  - 30s：`1,458,138 B` / `A5BE425EF9D1604580438A602AC8F36325273823112300D0D616B293B0CD849A`
  - 75s：`1,445,313 B` / `7C1C6C4AFDDD76B3B9FDDC8EDF804603728F8BFAD27D1EDD50760025C3D13910`
- console：`reports/r255_maze_c2_bot_console.log`，`25,707 B`；`console_bad_pre=[]`、`console_bad_post=[]`；`Map: _r255_bot_probe` 出现 2 次（NAV 生成触发一次同图重载），`wrong_map=false`，未切到 `maze_c3`。
- 审计：`reports/r255_maze_c2_bot_audit.json`，`pass=true`，`bot_ids=[1,2,3]`，`host_final z=32`。
- 说明：`Host_Changelevel` 在 NAV 生成的同图重载阶段出现一次，不是切到别的关卡；最终仍在本图完成 BOT 采样。截图是主机在南横台的实拍帧，BOT 的坐标由 console 硬记录；画面本身没有把 BOT 模型放进中心构图，不能当“BOT 正脸验收”。

## 4. 战役 VPK 同步

- 旧包：`77,145,533 B` / `08AAAA377568D18B58DEBEF439FECA3919F70C010D01B3E7D7FF69B2C4D4CA58`，包内 c2 NAV 仍 `18,910 B`。
- 新包：`77,326,898 B` / `D263FC5A49760787B10A1B1D4649D6338DAF01CA842763EC0919B572B144635D`。
- 191 条不变；`changed` 仅 `maps/maze_c2.nav`；包内 c2 NAV 与正式文件同哈希 `55CB...`。
- 包内 c2 BSP 与正式 BSP 同哈希 `10AD...`，且本轮未变；c3 BSP、maze_alone BSP 未变。
- 审计：`reports/r255_maze_c2_vpk_audit.json`，`pass=true`。
- 游戏 `left4dead2/addons/maze_campaign.vpk` 仍不存在，运行时继续读 loose BSP；新 NAV 已复制到游戏 `left4dead2/maps/maze_c2.nav`。

## 5. 失败与退役

- `Disable trigger_changelevel`：验证会触发 `Host_Changelevel`，并曾写出 42 字节空 NAV；已恢复正式 NAV，列为死路。
- 西腿北缘 `(1800,1460,32)` 机位：1.25 秒后触发换关，不再使用。
- “不重跑 nav_generate、只用已生成 NAV 做纯回放”：BOT 生成时序不稳定（6 名 BOT、无人上台、`pass=false`）；不作为取证链路，继续使用已验证的“NAV 重建 + 固定三 BOT”链路。
- 以上均未重复第二次；本轮没有用 `env_screenoverlay` 或自制 stock 雨材质。

## 6. 资源与清理

- 开始可用内存 `7,056 MB`；回归后 `6,801 MB`；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 编译中间 staging `D:\L4D2_Work\r255_vpk_stage` 已删除（147.48 MB）。
- 探针编译物 `_r255_bot_probe.bsp/.nav/.prt/.log` 已归档到 `D:\L4D2_Work\r255_probe_archive`；探针 VMF 与脚本保留。
- 旧测试备份 `164101/164355/165000/165331` 已删除；保留 `r255_bot_backup_20261201-164610`（含恢复用旧 NAV）与 `...165610`（本轮最终测试备份）。
- 回收站：C 盘清理前可见文件 1,543，`Clear-RecycleBin -DriveLetter C -Force` 超时停止，直接删回收站内容仍剩 1,544 个文件；未清空，不宣称已清理。
- 备份：`D:\L4D2_Work\r255_maze_c2_nav_20261201-163741`（正式 BSP/VMF/NAV/VPK 旧副本）；`D:\L4D2_Work\r255_maze_c2_nav_vpk_20261201-165945\maze_campaign_pre.vpk`（本轮 VPK 旧包）。

## 7. 局限与下一步

- 只有 2/3 BOT 上台，1 名仍留地面；未做换关、战斗、完整通关回归。
- 截图没有 BOT 中心构图；用户视觉验收仍需补拍。
- `maze_c3` NAV 仍 `21,544 B / ECAD...` 头 `22,032,060` 与新 BSP `15,805,799` 不匹配；`skyscraper_c2` NAV 仍旧头；`maze_alone` 楼梯井 `hole_to_deck=false`。
- 下一轮优先：`maze_c3` 做 NAV 头同步 + BOT 低台回归；随后 `skyscraper_c2`；R262 前跑 15 图全量只读巡检（旧结论 89/90 不改成 90/90）。
- 信心指数：7/10（NAV 头一致性、BOT 上台、VPK 单条变更均有硬证据；缺 1 名 BOT 与视觉验收）。

## 8. 参考

本轮未新增网页检索，沿用 R254 已验证的 NAV 命令/编辑资料：

- https://developer.valvesoftware.com/wiki/Zh/Nav_Mesh_Editing
- https://developer.valvesoftware.com/wiki/Nav_Mesh/Console_commands/en
- https://developer.valvesoftware.com/wiki/Navigation_Mesh_Commands
- https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes
- https://developer.valvesoftware.com/wiki/Left_4_Dead_2/Script_Functions

