# R251 skyscraper_c2 屋顶检修台

本轮只改 `skyscraper_c2` 一处：出生屋顶西南角的混凝土检修台、两级踏步、屋顶空调、带防雨帽的排风立管，以及一盏工作灯。旧 BSP 独有的 `r128_manhole` 已补回；DCT 与 `city_asphalt_c3.vmt` 已保留。

## 改了什么

- 主台：`x -3141..-3055 / y -335..-236 / z 376..400`，高 24。
- 东侧踏步：`x -3067..-3055 / y -335..-236 / z 376..388`，高 12；从台面东侧上台。
- 北侧踏步：`x -3141..-3055 / y -236..-224 / z 376..388`，高 12；从北侧上台。
- 台面 `concrete/concrete_floor_01`，侧面 `coord2map/city_facade_concrete`。
- 台面静态空调：`air_conditioner001`，`-3117 -282 400`，`angles 0 90 0`，`modelscale 0.75`。
- 排风立管：`x -3078..-3062 / y -310..-294 / z 400..480`，防雨帽 `x -3082..-3058 / y -314..-290 / z 480..484`，材质 `coord2map/city_metal`。
- 灯具：`street_lamp01` 缩放到 0.75，`-3132 -245 400`；灯头暖光 `r251_roof_light` 220 亮度；台面补光 `r251_deck_fill` 800；台前洗墙光 `r251_deck_front_fill` 600。
- 所有新几何放进一个 `func_detail`，不改 NAV、天气、雾和换关。

## 旧 BSP 对账

- 改动前 VMF：5,414,675 B / `3A2D315710E1AE1D3A579B2FC7D3A39AB775EDFFF74AD92FE0131D677E502322`，1,851 实体 / 1,786 世界 brush / 666 静态 / 804 动态 / 36 `func_detail`。
- 旧 BSP：22,421,270 B / `B329D9BC9F1F15EEE88B0526DDCED23386FF12329DC82822E31AA6EE98993379`，1,150 实体 / 666 静态 / 805 动态。
- 旧 BSP 唯一独有动态实体：`r128_manhole`，`prop_dynamic_override`，`models/props_street/manhole_cover_surround.mdl`，`-2988 -110 377`。
- 补回后：新 BSP 动态 805、静态 668；`old_bsp_dynamic_only=0`、`old_bsp_static_only=0`、`manhole_in_new_bsp=1`。

## 编译与包

- 编译：VBSP / VVIS `-fast` / VRAD `-hdr -final` 全 0；日志仅 `Warning: Fell out of small block heap!`，无 error/leak/fatal。
- 最终 VMF：5,424,570 B / `5A18EEFD0D9CB1E414290F806CCAC6AC17B98EF01F1AC16159982A7E57729DDD`，1,858 实体 / 1,786 世界 solid / 668 静态 / 805 动态 / 37 `func_detail`。
- 最终 BSP：30,585,153 B / `48C8D238C6B9CEB1C7445448E11DB80E3AC498C26CCB1ADA17C1B1658427B41D`，VER_21，1,153 实体 / 668 静态 / 805 动态。
- PAK：offset 29,006,808 / length 1,578,345；4 条：两张 cubemap、`city_asphalt_c3.vmt` 174 B / `AACF0B457D1C6E79ABEB0ABA2DD355BE15C63419F25DF7F5FACF2341B30333D3`、`stringtable_dictionary.dct` 1,491,159 B / `64F1DA7B71C2190D75DA87E9ED27F98F631B5A1D8282BE6C64F44BE1DF1F2E82`；DCT 路径 bsp=2 / nav=1，无测试残留。
- BSP 比改前增加 8,163,883 B（约 +36.4%）；静态道具只多空调和街灯，动态实体不增，额外点实体是 3 盏灯。

## 安装与验证

- 工程 campaign BSP 与游戏 `left4dead2/maps/skyscraper_c2.bsp` 同哈希；游戏 addons 无 skyscraper VPK，运行时读 loose BSP。
- 同机位：脚底 `-3100 -110 376`，角度 `10 270 0`，1280×720；改前 console 6,191 B、改后 6,141 B；两轮均 `Map: skyscraper_c2` 1 次、脚本 load/think 各 1、`console_bad=[]`、pass=true。
- 对照图 `r251_skyscraper_c2_deck_compare.png`：上为改前空地面，下为改后台面、两级踏步、排风立管、空调和灯杆；局部裁切 `r251_skyscraper_c2_deck_after_crop.png` 650×560。
- 默认出生 smoke：`r251_skyscraper_c2_default.png` 1280×720 / `64A96071BB98E422FE60DBE20F4BD95530EBA26CD383F1EFFF452E7E52923279`；console 7,621 B / `B51986FAEBC8BD2C058E8BC71FD3B7BC6AD317C813AA818DC414411D342E2DCC`，Map 1、fatal 0、DCT 警告 0、`console_bad=[]`、pass=true。
- 终审：`reports/r251_skyscraper_c2_final_audit.json` pass=true；覆盖表 `reports/r251_15map_coverage.md`。

## 未完成与限制

- `skyscraper_c2.nav` 仍是旧文件 3,604,582 B / `8288302D31011EED6A2B3F517D9FBCFBC4C7BD347C7BE74B36D21DA6A17FBB11`；头部 `bsp_size=29,321,868`，与新 BSP 30,585,153 不一致，未 `nav_generate`。
- 未做 BOT、走台阶手感、战斗、换关回归；没有录视频。
- 台侧仍偏暗，灯具和排风管的观感需要用户视觉验收；没有加护栏。
- C 盘回收站已清空；D 盘回收站未清空。
- 临时相机 BSP/NAV、staging、诊断图和诊断脚本已删除 9 项 / 65,728,918 B；备份 `D:\L4D2_Work\r251_skyscraper_c2_roofdeck_20261201-131044` 保留。

## 数据来源

- `reports/r251_skyscraper_c2_roof_audit.json`
- `reports/r251_skyscraper_c2_pre_entity_audit.json`
- `reports/r251_skyscraper_c2_roofdeck_patch.json`
- `reports/r251_skyscraper_c2_light_patch.json`
- `reports/r251_skyscraper_c2_fill_light.json`
- `reports/r251_skyscraper_c2_front_fill.json`
- `reports/r251_skyscraper_c2_pak_dct.json`
- `reports/r251_skyscraper_c2_final_audit.json`
- `reports/r251_skyscraper_c2_camera_capture_before.json` / `_after.json`
- `reports/r251_skyscraper_c2_default_smoke.json`
- `reports/r251_skyscraper_c2_cleanup.json`
- `reports/r251_backup_final.json`
- `tool/r251_skyscraper_c2_roofdeck_patch.py`、`r251_skyscraper_c2_light_patch.py`、`r251_skyscraper_c2_fill_light.py`、`r251_skyscraper_c2_front_fill.py`、`r251_skyscraper_c2_pak_dct.py`、`r251_skyscraper_c2_final_audit.py`
