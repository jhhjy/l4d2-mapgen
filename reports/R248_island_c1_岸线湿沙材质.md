# R248 island_c1 岸线湿沙材质

## 结论

R248 只做一件事：把 `island_c1` 海岸沙面由干沙 `coord2map/island_sand` 换成 R246 c2 / R133 c3 已验证的湿沙 `coord2map/island_damp`。VMF 同步 5,520 处；BSP 只改 `TEXDATA_STRING_DATA` 的 1 个字符串；未改几何、实体、NAV、HDR、PVS、天气、海面、雾、换关，未编译。

终审 21/21 `pass=true`。同机位岸线画面地形区域平均 RGB 由 R235 的 `84.9/87.0/54.5` 变为 `72.3/75.4/45.3`，左岸台地由 `107.7/108.3/83.0` 变为 `91.7/93.6/70.1`，约暗 15%。视觉仍偏米色，湿沙感偏弱；这是整面压暗，不是按潮线渐变的湿沙带。

## 改动与数据

- VMF：`maps/campaign/island_c1.vmf` 3,466,054 B / `C763D881AB88CA12D9AE058775A64CC8AA5F6D801522BB7FF47ABF085A11F06C`；1,771 实体、535 brush；`island_damp` 5,520 处，`island_sand` 0。
- BSP：`maps/campaign/island_c1.bsp` 19,884,764 B / `4CB1C262C7E7F71C600D98FC011867A2F8E2951FECAEE433DEB80470A3536BC0`；1,162 实体、606 静态道具、3 PAK 条目、无 DCT；字符串表 `island_damp=1`、`island_sand=0`、360 B；相对改前 `C2C2716A...` 只有 `BSP_LUMPS.TEXDATA_STRING_DATA` 变化。
- VPK：`maps/island_campaign.vpk` 129,973,245 B / `5CBF3D9A4A5B878258D6F98184D3765DA3C384A902BE12187E629454D3544073`；191 条，只变 `maps/island_c1.bsp`；c2/c3 BSP 与 `island_damp.vmt` 字节不变；源包与游戏 `addons/island_campaign.vpk` 同哈希。
- 材质：`materials/coord2map/island_damp.vmt` 308 B / `C7D9F00D684E85786B3DBBCB8B06CF119DB3AD36824A2F39FE29E75D112D525A`；源目录、游戏 loose、包内三者一致；`$color2 0.40`、`$phongboost 1.8`。
- NAV：游戏 `maps/island_c1.nav` 9,832,263 B / `000FD9DF6475E8BD95C77514B5899E9533059DAE76AE5D13E7705205B7C011DA`，未改；旧头 `bsp_size=6,071,008` 与 BSP 19,884,764 本就不一致，本轮未 `nav_generate`。

## 取证

- 正式 smoke：`reports/r248_island_c1_default.png` 1280×720；console `reports/r248_island_c1_final_console.log` 7,793 B，`Map: island_c1` 1、fatal 0、extents 0、`console_bad=[]`；`missing stringtable dictionary` 1 条为既有发布警告。
- 同机位相机：`reports/r248_island_c1_wetsand.png` 1280×720；脚本 `R248_CAM_POS -3000 -3000 200`、`R248_CAM_ANG 8 270 0`；client `pos -3000.00 -3000.00 255.32 / ang 8.00 -90.00 0.00`；相机 console 6,222 B，load/pos 各 1，`console_bad=[]`。
- 对照：`reports/r248_c1_wetsand_compare.png` 1280×1544，上 R235 干沙、下 R248 同机位湿沙；像素指标 `reports/r248_island_c1_pixel_compare.json`。
- 绑定诊断：临时粉色 `island_test` 材质在相机 BSP 中成功覆盖岸线台地，证明可见面确实绑定 `island_damp`；诊断后已删除临时 BSP/NAV/VPK/staging，正式 BSP/NAV 恢复且同哈希。

## 资源与清理

- 内存：开始 4,581/16,010.8 MB；收尾 6,175/16,010.8 MB；无 `left4dead2/vbsp/vvis/vrad` 残留；无编译，无新增 `.prt/.log`。
- 备份：`D:\L4D2_Work\r248_island_c1_wetsand_20261201-104622\`，含 pre VMF/BSP、game pre BSP/NAV、pre VPK、game pre VPK、pre VMT。
- 回收站：26,712 项 / 8,789,188,558 B；`Clear-RecycleBin` 90 秒超时，前后数量与体积未变，未清空，不宣称已清理。

## 局限

- 湿沙是整片压暗，不是潮线渐变，也没有泡沫线/湿沙带；c1 仍比 c2 偏亮，c2/c3 未并排验收。
- 未做 BOT/NAV/战斗/换关回归；NAV 仅旧文件，未 `nav_generate`。
- 未录 8–15 秒视频；用户未验收 R222–R248。
- R247 补做巡检 89/90；`maze_alone` 的旧 `maze_campaign.vpk` 与游戏 loose BSP 不一致，包内条目未同步；游戏按 loose BSP 读取，未在本轮修包。

## 下一步

R249 优先 `maze_c2`：只读审计中央直线路线，选一个折返/高差改动；不再重复 c1/c2/c3 湿沙整面压暗。下一次 15 图全量只读巡检排在 R262 前。
