# 仓库内置离线复现夹具（R647）

本目录保存默认中心 `22.8170,108.3665`、六类 18 图正式口径中唯一需要外界真实图层的
`wheat` 三关输入：3 份 OpenStreetMap Overpass 查询结果与 2 张 z15 DEM 瓦片。
夹具只读随源码分发，用于让干净克隆在没有 `tool/.cache`、没有网络的情况下仍能
逐字节复现 canonical 18 图 VMF/BSP；其余五类生成参数本身走 `--no-osm` 或程序化地形，不依赖本目录。

## 代码读取顺序

- `tool/lib/osm.mjs`：先查本目录 `osm-<query-sha256前16位>.json`；命中即返回 `fixture=true`，
  不再读 `tool/.cache`、不发起 Overpass 请求；未命中才退回旧缓存或网络。
- `tool/lib/dem.mjs`：`DemSampler.ensureTile()` 先查本目录 `dem/<z>_<x>_<y>.png`；
  命中只读解码、不在工作区创建 `.cache`；未命中才退回 `tool/.cache/dem` 或 AWS Terrarium 下载。
- 夹具损坏（JSON 不可解析、PNG 签名/体积异常）会硬报错，不静默联网或退回 0m 高程。

## 文件清单与 SHA256

| 文件 | 字节数 | SHA256 | 来源/署名 |
|---|---:|---|---|
| `osm-272f64132a03580d.json` | 36,261 | `F7E91C64C3F124270B3FAD7442971AEE813EAC34759E91F28B144175B52EE2ED` | OpenStreetMap Overpass（数据时间 2026-12-26T15:15:36Z；© OpenStreetMap contributors，ODbL 1.0） |
| `osm-4f858e010b3588cc.json` | 37,619 | `EDECC5A946D262E46FC2D8F80C7084C25CB58631BF2420987DA9F4112F4D1978` | OpenStreetMap Overpass（数据时间 2026-12-26T15:13:36Z；© OpenStreetMap contributors，ODbL 1.0） |
| `osm-bfc4909e9d3e982b.json` | 26,468 | `213DB3EA374591C86221CF65D849D132312FA801C57954F3ABD2B917CA70D9F2` | OpenStreetMap Overpass（数据时间 2026-12-26T15:13:36Z；© OpenStreetMap contributors，ODbL 1.0） |
| `dem/15_26247_14249.png` | 68,929 | `A650B467A60412C2BC2DA88E3BCA8F78CA651021A74AF619B27FB11C3CA829C3` | AWS Terrain Tiles（Terrarium z15/x26247/y14249，上游 Mapzen/Tilezen 等公开高程源） |
| `dem/15_26247_14250.png` | 71,256 | `94F518971DF32B397DB73944BA7958E3C8AEE1BFC1A3E14D2EE336C3E62FB412` | AWS Terrain Tiles（Terrarium z15/x26247/y14250，上游 Mapzen/Tilezen 等公开高程源） |

OSM 原始响应中的 `osm3s.copyright` 已注明 ODbL；DEM 瓦片按 AWS Open Data Terrain Tiles 公开数据集使用。
夹具不含 OSM 编辑者用户名；默认中心为生成器公开示例坐标，不含用户本机路径或账号信息。