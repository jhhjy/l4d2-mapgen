# R88 / 真实降雨 + 随机雷暴 + 海岛补景

日期：2026-11-27

## 1. 本轮做了什么

### 1.1 `maze_c2`：彻底拆掉屏幕贴图雨

删除了 `env_screenoverlay` 和 `logic_auto` 里的 `StartOverlays` 输出，VMF 与 BSP 重打包。

实拍证据：

- `reports/r88_maze_c2_no_screen_rain3.png`
- `reports/r88_maze_c2_no_screen_rain4.png`

结果：默认出生视角和墙边视角都不再出现屏幕白线；BSP 为 9,476,097 B / 633 ents / `screen_overlays=0`。

### 1.2 `wheat_c2`：真实世界空间雨

- `func_precipitation` 使用官方 `preciptype=6`（Particle Rain Storm）。
- 不覆盖 `rain.vmt` / `warp_rain2.vmt`，只用 stock 材质；此前自制的 `r88_weather.vpk`、`r88_weather2.vpk` 已移出加载目录。
- 雨实体初始 `renderamt=0`，由天气脚本动态拉起。
- 天空：`sky_l4d_c4m4_hdr`，深灰风暴天空。
- 雾：`fog_global`，`fogcolor/fogcolor2=70 82 92`，`fogstart=60`，`fogend=2400`，`fogmaxdensity=0.95`。
- 风：`env_wind r88_wind`，`angles 0 -135 0`，`windradius=-1`，`minwind 30 / maxwind 70`，`mingust 60 / maxgust 130`，`gustduration 5`，`gustdirchange 30`。

### 1.3 随机天气：改用 VScript，而不是 logic_timer 链

之前 `relay_init -> case -> timer -> relay_start` 实拍不起雨，只有手动 `ent_fire r88_relay_start trigger` 能起雨。本轮改为 `logic_script` + `r88_weather.nut`：

- 开局随机落在 clear / light / mid / heavy 任一阶段；
- 阶段时长随机：
  - clear 8–18 秒，`renderamt=0`
  - light 12–30 秒，`renderamt=60`
  - mid 18–40 秒，`renderamt=130`
  - heavy 45–80 秒，`renderamt=220`
- heavy 阶段每 5–12 秒触发一次雷击，每次随机 1–3 道闪电，每道闪电配随机远/中/近雷声；
- 雨声 `r88_rain_loop` 仅在降雨阶段播放，clear 阶段 `StopSound`。

控制台实测：

```text
[r88 weather] heavy renderamt=220 dur=66
[r88 storm] strike n=1
[r88 storm] strike n=1
[r88 storm] strike n=2
[r88 storm] strike n=3
```

来源：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log`

### 1.4 雷电：补上 `cpoint1` 后才可见

之前 `storm_lightning_02` 放在 z≈4180 没有闪电，根因不是高度，而是**缺少 `cpoint1` 落地目标**。官方 `c4m4_milltown_b.bsp` 的闪电实体写法是：

```text
effect_name=storm_lightning_02
cpoint1=fx_lightning_strike_impact_01
```

本轮在 `wheat_c2` 创建 6 组：

- `info_particle_system storm_bolt_1..6`，`storm_lightning_02`；
- 每组配一个 `info_particle_target` 作为 `cpoint1`，放在地面 z=100；
- 天空端 z=地图最高点-1200，覆盖出生点和地图四向。

实拍：

- `reports/r88_weather_heavy_bolt.png`：能看到两道白蓝色闪电柱。
- `reports/r88_weather_vscript_final.png`：随机进入 heavy，雨丝细、有斜向和前后层次。

### 1.5 海岛补景

`island_c1/c2/c3` 已补 `prop_dynamic` 枯树 / 棕榈 / 灌木 / 礁石，并重打包安装。

实拍：`reports/r88_island_c1.png`、`r88_island_c2.png`、`r88_island_c3.png`。

## 2. 数值与来源

| 项目 | 数值 | 来源 |
|---|---:|---|
| wheat_c2 BSP | 13,528,441 B | `maps/campaign/wheat_c2.bsp` |
| wheat_c2 entities | 1,006 | `reports/compile_test/r88_weather_vscript/wheat_c2.json` |
| wheat_c2 闪电系统 | 6 | 同上 |
| wheat_c2 HDR | 5,607,096 B | 同上 |
| wheat_c2 PVS | 437,259 B | 同上 |
| maze_c2 BSP | 9,476,097 B / 633 ents / 0 screen overlays | `reports/compile_test/r88_no_screen_rain.json` |
| wheat_campaign.vpk | 106,820,262 B / SHA256 `49A04BCAE4B1B59AD92C093A9DD8526ECE76669F40249BF728A674BCA2739405` | `maps/wheat_campaign.vpk` |
| maze_campaign.vpk | 91,634,869 B / SHA256 `C7824B4890BA1E381BCF429FD0939F1CF672764778204015F2BEBC897D73C04B` | `maps/maze_campaign.vpk` |
| island_campaign.vpk | 89,980,864 B / SHA256 `9AE0F0DED02ECF68C1333A6B0893E40749295A378147E098153DCA83FF8675BF` | `maps/island_campaign.vpk` |

## 3. 未完成 / 风险

- `maze_alone`、`maze_c3` 的 243 个静态道具仍未写回 BSP；两次 `VERIFY_FAILED`，当前 BSP 静态道具为 0。VMF 已转成 `prop_dynamic`，但 BSP 仍是旧版。
- 目前真实降雨只接入 `wheat_c2`；其余室外图尚未铺同款天气。
- 地铁 c3 出生点仍全黑；城市楼体仍是方盒；这两项与天气主线无关，未在本轮处理。
- 雷电闪光在部分视角可能落在画面外；当前用 6 个固定天空点覆盖主要朝向，不能保证每次都在镜头内。

## 4. 关键文件

- `tool/r88_weather_vscript.py`：最终天气构建脚本
- `scripts/vscripts/r88_weather.nut`：随机天气 VScript
- `tool/r88_remove_screen_rain.py`：迷宫拆屏幕雨
- `tool/r88_island_props.py`、`tool/compile_r88_island_entities.py`：海岛补景
- `reports/r88_allmaps/_contact.png`：15 图总览
- `reports/r88_pack_hashes.txt`：三包哈希
