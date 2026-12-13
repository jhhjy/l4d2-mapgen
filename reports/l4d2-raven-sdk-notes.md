# raven67854 L4D2 SDK 系列笔记（8 集）

## T6 门与剪裁
- 门洞用剪裁工具切成独立 brush，避免 carve
- 门统一 `prop_door_rotating_checkpoint`：body=1、yaw 按朝向 ±180、嵌墙 flush
- 按 E 直接开，无需连线；门框 prop_static 装饰
- 高分辨率 baked shadow 会撑大 BSP，慎用

## T7 梯子与扩展
- 梯子 = `prop_static` 木梯模型 + 一块与模型等高宽贴墙 brush
- 除正面外全 nodraw，正面指定 ladder 攀爬纹理（invisibleladder 思路）
- 无需其他实体（不需要 func_ladder）
- 走廊端头预留双通道，供 Director 堵路

## T10 救援壁橱
- 主墙开 128×144×16 门洞 + 走道 + 封闭小隔间（墙/顶/地齐全）
- 室内固定 3 个 `info_survivor_rescue`
- 门用 `prop_door_rotating` + freezer door 模型，门缝 nodraw 封合
- 室内至少 1 盏 light(100)

## T17 特感梯子
- 特感侧路梯 = prop_static(gutterpipe256) + nodraw brush 套住 + 正面 `toolsclimb_versus1` + 整块 tie 成 `func_ladder`（四件缺一不可）
- `toolsclip` 只挡生还者，可做特感专用通道
- func_ladder 两端贴上下地面，供 nav 自动连边

## T20 常见问题
- 视口乱按 Ctrl+A 复位；先点目标视口再切 Texture Polygons
- 选择工具 vs 画刷工具（Shift+B）
- 每个 brush 必须 6 面 + 纹理面；零体积/空 brush 是致命错误

## T22 动态实体
- `prop_static` / `prop_dynamic` / `prop_physics` 三类
- `prop_dynamic` **必须写 default animation 序列名**（如 spin01），否则游戏里不动
- randomly animate 慎用；damage/lag compensation 不开

## T23 实例与车警报
- 重复逻辑打包 VMF 模板，地图放 `func_instance`
- 地图先保存才能引用实例；没 nav 时 car alarm 刷怪报错可忽略
- 随机惊吓车辆 = 按概率选 instance VMF 名

## T27 检查点房间
- 三件套：`prop_door_rotating_checkpoint`（Z 90）+ 一对同名 `info_landmark` + 覆盖房间的 `info_change_level` brush
- 分段：第0段 info_player_start，中间 checkpoint→checkpoint，末段 checkpoint→finale
- 门框 prop_static 微嵌墙
