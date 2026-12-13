# R237 `island_c3` 环岛海与沙岸

日期：2026-12-01
地图：`island_c3`（海岛战役第三章）
目标：让 c3 也能从海岸读出“海”，完成海岛三章的海面可读性。

## 为什么 c3 也需要外圈处理

c3 地形边缘高度 8~315，内部最高 1,176；西北/西南边缘低，但整圈仍被地形包住。原水体顶面 `z=-2`，比海岸低 10 单位，镜头里只有草坡和白色天空，没有海。照 c2 的环岛海方案处理。

## 本轮改动

- 删除 `func_detail 7501` 最外圈 192 个地形三角面，保留内圈 1,058 个。
- `func_water_analog island_sea` 顶面 `z=-2 → 8`，x/y `±4554.71 → ±7936`，底面 `z=-72` 不变。
- 旧天空盒 146 个碎 brush 全部删除，重建 6 面封闭盒：x/y `±8000`，内壁 z `-320..5600`，外壁 `-352..5632`。
- 30 个低海拔海岸草顶改为 `coord2map/island_sand`，岸边不再是一整片绿色竖墙。
- 临时自动相机只用于实拍，终版 VMF/BSP 已移除相机实体。

## 改前 / 改后

改前：同机位 `-4100 -4100 250`、`0 315 0`，只有草坡和白色天空。

![R237 c3 改前](r237_c3_sea_before_0.png)

改后：海面铺到连续海平线，左侧低沙岸，无白色天空楔。

![R237 c3 改后](r237_c3_sea_after_0.png)

第二帧：`r237_c3_sea_after_1.png`。最终包出生点截图：`r237_c3_final_spawn.png`。

## 验证

- `reports\r237_island_c3_final_audit.json`：31/31 `all_pass=true`。
- 终版 VMF：2,480,619 B，SHA256 `C7CDE41BBB5DA5E6D9CA1354418AD04DE656C1A17CF6A1DCF72BA1D97224E5E1`。
- 终版 BSP：24,160,804 B，SHA256 `65A40D10FE7F932B8C4DBEC653C395EBADAE3188476BB019B2E1A6820195B216`。
- `island_campaign.vpk`：129,973,245 B，SHA256 `CDEE123F718F10F46EB065C590225686B4965D7F4B36FA145D239A709FEAF260`，191 条，只变 `maps/island_c3.bsp`；项目包与游戏 addons、游戏 loose 同哈希。
- 编译：VBSP/VVIS/VRAD 全 0，`FINAL_SIZE=24,160,804`，无 leak。
- Console：`reports\r237_island_c3_console.log` 7,364 B，`Map: island_c3` 1 次，`Map coordinate extents` 0 次，`FATAL ERROR` / `Host_EndGame` 均 0。
- 资源：`reports\r237_resources.json`，空闲 6,104/16,011 MB，无 `left4dead2/vbsp/vvis/vrad` 残留；staging 与临时相机脚本已删。

## 局限

- 海面仍是纯青蓝平板，没有浪线/泡沫；三张岛图现在都只是“能读出是海”。
- 沙岸是保留三角面的低沙台，边缘有直切边，近看有棋盘沙纹。
- 删外圈三角面后，海岸碰撞/NAV/BOT 未做回归。
- 自动相机实拍是临时相机版 BSP；终版只移除相机实体，几何与材质未变。
- 只改 `island_c3`；`island_c1` 为 R235 版、`island_c2` 为 R236 版，三张岛图本轮都保留。

## 阶段结果

`island_c1`、`island_c2`、`island_c3` 三章现在都能从海岸读出“海”。R238 建议转 `wheat_c1`，检查长降雨是否覆盖主路线并补湿路/积水；或转长期未动的 `metro_c2` / `skyscraper_c1`。

信心指数：8/10。改前/改后同机位、打包与载入证据充分；海面真实感、海岸碰撞与 BOT/NAV 仍未经你验收。
