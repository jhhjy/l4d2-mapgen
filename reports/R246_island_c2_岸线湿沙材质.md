# R246 island_c2 岸线湿沙材质

- 时间：2026-12-01 10:04–10:23（Asia/Shanghai）
- 目标图：`island_c2`
- 本轮实质改动：1/15（只改 `island_c2` 的沙面材质引用）
- 结论：把 `island_c2` 的 3,640 处 `coord2map/island_sand` 引用等长替换为已验证的 `coord2map/island_damp`；BSP 只改 `TEXDATA_STRING_DATA` 一个 lump，VPK 只变 `maps/island_c2.bsp`，正式 smoke 与同机位岸线实拍均通过。

## 为什么选这个改动

先做了岸线只读审计，结论和“加泡沫/调水体参数”的直觉不同：

- `island_c2` 有 1,058 个地形 solid、3,192 个 `island_sand` 面、1,040 个 `island_grass` 面、1,058 个 NODRAW 面。
- 按 solid 分组、排除 NODRAW、取法线 `|Z|` 最大的面后，只有 **18 个沙顶**，全部在西南侧 `x -4008..-2550 / y -4008..-2550` 一带；`zmin 28.35–85.04`、`zmax 56.69–113.39`，水线仅 `z=8`。
- 这说明 c2 的海岸是 20–100 单位高的沙崖/台地，没有贴水面的平沙滩；直接加泡沫 sprite 或再调 `$flow_bumpstrength`/`$fogend` 不会产生真实湿沙过渡。R235 已验证泡沫 sprite 与水参数收益不明显，R236/R237 已把海面铺到地平线；因此本轮不重复这些方案。

可复用的是 R133 在 `island_c3` 已经验证过的做法：`island_damp.vmt` 使用原沙底图/法线 + `$phong` + `$color2 0.40` 压暗 + `$phongboost 1.8`，用等长字符串替换把沙面换成湿沙。`island_damp.vmt` 就在 `island_campaign.vpk` 内，308 B，引用 `coord2map/island_sand` 和 `island_sand_n`。

## 改动内容

- `island_c2.bsp`：只改 `TEXDATA_STRING_DATA`（lump 43），`coord2map/island_sand\0 → coord2map/island_damp\0`。BSP 中该材质名只出现 1 次，不能按 VMF 的 3,640 处引用数去要求 BSP 出现 3,640 次。
- `island_c2.vmf`：同步把 3,640 处 `coord2map/island_sand` 写成 `coord2map/island_damp`；VMF 中没有 `island_sand_n` 引用，不存在“误伤法线”的 448 处。`r246_fix_sand_normal.py` 的假设错误，脚本在写入前抛错，未改文件。
- 未改：几何、实体、NAV、HDR、PVS、天气、海面、雾、换关。没有编译 VBSP/VVIS/VRAD。
- `island_damp.vmt` 从包内抽到工程源 `materials/coord2map/island_damp.vmt` 和游戏 loose 目录，308 B / `C7D9F00D684E85786B3DBBCB8B06CF119DB3AD36824A2F39FE29E75D112D525A`；VPK 内同名材质字节保持不变。

## 数据与哈希

| 对象 | 体积 | SHA256 |
|---|---:|---|
| `island_c2.vmf` | 2,532,451 B | `39FF956E4A0192B9D06F8B08439479CC0035F8FC4F3C76B67B9147372B0E2A82` |
| `island_c2.bsp` | 26,969,380 B | `7D5CB9AD5C65593B8B7BA434DB300E5DD49B24C0ACCD8A76F4C428C584097273` |
| `island_campaign.vpk` | 129,973,245 B | `A2773F09940ACE235020E2095F83A47C6B0757DDB2991F0B3BE1393901C62FA1` |
| `island_damp.vmt` | 308 B | `C7D9F00D684E85786B3DBBCB8B06CF119DB3AD36824A2F39FE29E75D112D525A` |
| `island_c2.nav`（未改） | 6,784,127 B | `452E24F37C143C762249872E29A59E1ECCF0666BC71547F7915293BA8E053E5B` |

- VMF：744 个实体（含 173 个 `prop_static`）、300 个顶层 brush；`damp_refs=3,640`、`sand_refs=0`。
- BSP：570 个实体、173 个静态道具、3 条 PAK 条目、无 DCT；`stringtable_damp=1`、`stringtable_sand=0`。
- 改前 BSP `33F057626CA6C8CB5EA9A5D4A8815CEA9A702FC87A0C60AAC559DC94B9FEBEBC`；与改后逐 lump 比较，只有 `BSP_LUMPS.TEXDATA_STRING_DATA` 变化。
- VPK：191 条，条目列表不变；相对改前只变 `maps/island_c2.bsp`，`materials/coord2map/island_damp.vmt` 未变；源包与游戏 `addons/island_campaign.vpk` 同哈希。
- 游戏 `left4dead2/maps/island_c2.bsp` 与源 BSP 同哈希；游戏 NAV 未改。
- NAV 旧头 `bsp_size=6,381,212`，与旧 BSP `26,969,380` 本来就不一致；本轮没有 `nav_generate`，不能宣称 NAV 路径重建。

验证来源：`reports/r246_island_c2_coast_audit.json`、`reports/r246_island_c2_faces.json`、`reports/r246_island_c2_wetsand_patch.json`、`reports/r246_island_c2_vpk_audit.json`、`reports/r246_island_c2_final_audit.json`。

## 证据

- 正式默认 smoke：`reports/r246_island_c2_default.png`，1280×720；console `reports/r246_island_c2_final_console.log` 7,444 B，`Map: island_c2` 1 次、fatal 0、extents 0、`console_bad=[]`；`missing stringtable dictionary` 1 条是 R236/R237 就有的既有警告，引擎随后 `Creating dictionary island_c2`，不阻断载入。
- 同机位岸线实拍：`reports/r246_island_c2_wetsand.png`，1280×720；临时 VScript 相机脚底 `-4100,-4100,248`、`ang 315`，client 显示 `pos -4100.00 -4100.00 305.10 / ang 0 -45 0`；相机 console 6,004 B，`R246_CAM_SCRIPT_LOAD` 1、`R246_CAM_POS` 1、`console_bad=[]`。
- 改动前对照：`reports/r236_c2_sea_cam_0.png` 是 R236 同岸线相机（海面铺到地平线、沙面仍是干沙）；`reports/r246_c2_wetsand_compare.png` 把 R236 干沙与 R246 湿沙上下对照，同一机位可见沙崖从浅米色变成暗褐湿沙色。
- 相机注入注意：`island_campaign.vpk` 内的正式 BSP 会压过游戏目录 loose BSP，只把相机 BSP 放 loose 不生效；本轮用最后加载的 `zzzz_r246_camera.vpk` 临时覆盖，拍完已删除，正式 BSP/NAV 已恢复。这是本轮新踩坑。
- 相机件清理：`reports/r246_island_c2_camera_cleanup.json` `pass=true`，无 `r246_camera.nut`、无相机 BSP/NAV/附加 VPK，源/游戏 BSP 同哈希，NAV 与备份同哈希。

## 视觉判断与局限

- 当前湿沙是“整片沙面压暗 + phong 高光”，不是按高度/潮线渐变的湿沙带；也没有几何泡沫线。看起来更像雨水打湿的沙崖，而不是退潮后的平沙滩。
- 这轮没有改变 `island_c1`（仍是干沙）；`island_c3` 早在 R133 已用同一材质，本轮只在 c2 复制，未逐图并排验收 c2/c3 一致性。
- 未做 BOT/NAV/战斗/换关回归；NAV 只保留旧文件，未 `nav_generate`。
- 未录 8–15 秒视频；证据为两张 1280×720 截图和一张上下对照图。
- 用户尚未验收 R222–R246。

## 资源与清理

- 开始可用内存 4,673.6/16,010.8 MB；测试后 4,517.3 MB，收尾复测 5,003.8/16,010.8 MB；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 本轮无编译，没有新增 `.prt/.log` 编译中间件；删除相机 staging `D:\L4D2_Work\r246_camera_stage` 与临时 `r246_camera_stage.vpk`，共 33,753,702 B；保留备份 `D:\L4D2_Work\r246_island_c2_wetsand_20261201-100421`。
- 回收站：开始 13,485 项 / 8,386,130,289 B；删除 staging 后 13,560 项 / 8,616,780,648 B；`Clear-RecycleBin -Force` 以 90 秒限时后台尝试，超时被停止，未清空；不宣称已清理。

## 下一步

R247 先做 15 图全量只读巡检（BSP/NAV/PAK/DCT/console/实体/哈希），再按最弱项选 1 个高价值改动：候选 `island_c1` 干沙/湿沙一致性、`maze_c2/c3` 中央直线路线、`skyscraper_c2` 屋顶/街面层次。仍单图单改动，不重复本轮字符串替换。

## 参考

本轮没有新增网页参考；未使用抖音内容；未下载无授权素材。湿沙依据来自本地 R133 `island_c3` 已验证记录与包内 `island_damp.vmt`。
