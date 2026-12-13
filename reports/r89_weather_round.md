# R89 天气推进：海岛热带阵雨 + 高楼城市雨

生成时间：2026-11-27 22:45（Asia/Shanghai）
本轮触发：用户“继续优化”。

## 结论先说

本轮把 **6 张室外图** 接上了真实降雨：

- `island_c1/c2/c3`：热带阵雨，保留蓝天和白天亮度；
- `skyscraper_c1/c2/c3`：城市室外雨，保留城市原天空；
- 加上此前已完成的 `wheat_c1/c2/c3`，现在 **9 张室外图全部有真实 type6 降雨**（island 3 + wheat 3 + skyscraper 3）。
- `maze_alone/c2/c3` 是带天花板的室内仓库，`metro_c1/c2/c3` 是地下图；这 6 张不做室外雨，符合“室内不落雨”的物理逻辑。

仍未完成：雷声游戏内人耳监听、`maze_c2`/`metro_c1` PVS 0、`metro_c3` 最终亮度、海岛/城市闪电点。

---

## 一、海岛热带阵雨

### 做法

- 不套麦田风暴模板，不改 `worldspawn skyname`、不改原 `env_fog_controller`；只加雨、雨声和 VScript。
- 雨刷使用 16 个 `3600×3600` 的 `func_precipitation` 分区，每个刷子复制自已验证的 `wheat_c2` 雨刷，再缩放到分区。
- 关键坑：**刷子实体 `origin` 必须是 `0 0 0`**。此前把实体 origin 设到分区中心时，BSP 里 bmodel 包围盒正常，但实拍完全无雨；origin 归零后才出现雨丝。
- 不使用 `env_wind`：曾加 `minwind=20/maxwind=45/mingust=40/maxgust=80` 的风，实拍发现地面树叶/杂物被吹满天空，已删除该实体。
- VScript `scripts/vscripts/r88_weather_island.nut`：clear/light/mid/heavy = 0/35/80/120，开局 mid=80；只有雨声，不加闪电/雷声。

### 数值（工程 BSP）

| 地图 | BSP 大小 | 实体 | 静态道具 | HDR | PVS |
|---|---:|---:|---:|---:|---:|
| island_c1 | 9,700,420 B | 1,160 | 616 | 3,023,328 | 1,000,919 |
| island_c2 | 10,247,450 B | 565 | 187 | 3,441,044 | 933,379 |
| island_c3 | 9,052,141 B | 549 | 184 | 3,113,932 | 596,761 |

包：`island_campaign.vpk` **86,734,103 B**，SHA256 `BB7E7FB32AC775AE217D9CCADD849BEC512E363A32D5C2B6CDB4259A3B920E0C`；已安装到游戏 addons，哈希核对一致。

### 实拍

- `reports/r89_island_c2_nowind.png`：蓝天、真实雨丝、无飞叶；这是本轮海岛的干净验收图。
- `reports/r89_island_c3_tropical.png`：c3 可加载，天空可见雨丝。
- `reports/r89_island_c1_tropical.png`：c1 可加载、有雨；机位外围能看到原图自带的悬浮植被，不是雨造成的，下一轮单独清。

---

## 二、高楼城市室外雨

### 做法

- 单块已验证的 `func_precipitation`（`preciptype=6`、stock `warp_rain2`、origin0），不套暗天空、不加风。
- VScript `scripts/vscripts/r88_weather_urban.nut`：clear/light/mid/heavy = 0/45/90/140，开局 mid=90。
- 三图 BSP 直接复制游戏 `left4dead2/maps/`；高楼没有战役 VPK，走 loose 地图。

### 数值

| 地图 | BSP 大小 | 实体 | 静态道具 | HDR | PVS |
|---|---:|---:|---:|---:|---:|
| skyscraper_c1 | 18,616,809 B | 1,118 | 653 | 5,229,188 | 3,168,927 |
| skyscraper_c2 | 20,332,193 B | 1,147 | 666 | 5,811,020 | 3,512,785 |
| skyscraper_c3 | 21,347,993 B | 1,133 | 737 | 6,176,144 | 3,604,630 |

### 实拍

- `reports/r89_skyscraper_c1_street.png`：楼体、窗光、街道雨丝均可见。
- `reports/r89_skyscraper_c2_street.png`：楼群与雨丝。
- `reports/r89_skyscraper_c3_street.png`：终局楼群与雨丝；楼体背光面本来就偏暗，不是本轮压黑。

---

## 三、对照与证据

- `reports/r89_wheat_c3_control.png`：麦田 c3 原雨仍正常，证明 stock type6 雨系统没有被本轮改坏。
- `reports/compile_test/r89_island_weather/*.json`：海岛三图 BSP/实体/雨量记录。
- `reports/compile_test/r89_urban_rain/*.json`：高楼三图 BSP/实体/雨量记录。
- 脚本：
  - `tool/r89_island_weather.py`（16 分区、origin0、无风）
  - `tool/r89_urban_rain.py`（单块城市雨）
  - `scripts/vscripts/r88_weather_island.nut`
  - `scripts/vscripts/r88_weather_urban.nut`

---

## 四、仍未收口 / 下一轮

1. **maze 补雨试点已回退**：maze 是带天花板的室内仓库，c3 实拍无雨符合室内逻辑；全量 vbsp 后 `maze_alone` 客户端加载失败，已回退 BSP/VMF，静态道具仍 243/243，`maze_alone` 复测 `LOADED=True`。不要重试把室外雨刷塞进室内迷宫。
2. **雷声**：仍只有 `reports/r88_thunder_levels.wav` 试听样本，没有游戏内枪声/雨声环境下的人耳监听或录音。
3. **PVS 0**：`maze_c2`、`metro_c1`。
4. **metro_c3** 补光 4/3/3/2 仍偏暗，未定版。
5. **闪电**：只有麦田 18 点；海岛/城市还没有闪电点，不能算“全室外图闪电”。
6. **海岛 c1/c3 悬浮植被**：与天气无关，属于地图原有细节/机位问题，需要单独清理。

## 五、数据来源

- 工程 BSP 直接解析：`srctools.bsp.BSP` 读取实体/静态道具/HDR/PVS。
- 实拍：`tool/r83_view.ps1`，1280×720，游戏单实例，加载后读 `console.log` 确认 `LOADED=True`、`CONSOLE_OK`。
- 哈希：PowerShell `Get-FileHash -Algorithm SHA256` 直接对工程包与游戏 addon 计算。
