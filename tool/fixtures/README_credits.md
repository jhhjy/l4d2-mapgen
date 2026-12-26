# 控制台 `-Package` 终局地图夹具 credits.bsp（R649）

本目录的 `credits.bsp` 是《求生之路2》终局后进入的官方 `credits` 地图副本，供
`tool/build_type_campaign.ps1 -Package` 在游戏目录没有 loose `left4dead2\maps\credits.bsp`
时回退使用。真实 Steam 安装把官方地图打包在 VPK 内，通常不存在 loose 副本；如果
打包时漏掉该文件，只安装输出 VPK 的机器可能找不到终局目标地图。

## 读取顺序

1. `<GameDir>\left4dead2\maps\credits.bsp`（游戏侧 loose 副本，存在则优先）；
2. `tool\fixtures\credits.bsp`（本夹具，干净克隆默认命中）。

两种来源在复制进 staging 前都会校验 `VBSP` 魔数；`build_type_campaign.ps1` 报告会写入
`credits_bsp_source` 字段，验收脚本据此确认来源。

## 文件清单与 SHA256

| 文件 | 字节数 | SHA256 | 来源 |
|---|---:|---|---|
| `tool/fixtures/credits.bsp` | 1,398,632 | `CDDA253EE964D71554D7454C395BAC3F8DFAE3B9232833D024E37CFA952A19B7` | R634 从历史 all15 战役包中提取的官方 credits 地图（`r634_extracted_from_legacy_addon`），R631–R638 六套正式包与 R649 干净环境打包均使用同一份哈希 |