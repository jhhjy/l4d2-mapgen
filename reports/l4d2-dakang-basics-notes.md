# 大康233 L4D2 基础教程 7 集笔记

## P1 第一个地图
- VMF 空白起手、world 固体、info_player_start、F9 编译、密封

## P2 梯子
- 梯子 = 贴墙薄固体 → Ctrl+T 成 `func_ladder`
- 正对攀爬方向，上下两端对齐可站/可走 nav
- 放好梯子后需要重新 nav_generate

## P3 导航网格
- `nav_generate` 自动生成 / `nav_mark_walkable` 标脚下 / `nav_analyze` 分析
- 起点格 Player Start、安全室 Checkpoint
- 必须退出导航编辑模式才能转换关卡；不可走区域用 toolsclip 阻止 nav

## P4 安全室
- 安全门 `prop_door_rotating_checkpoint`（Filter=checkpoints，yaw -90/270 贴地）
- 门框用 prop_static 门框模型 + 墙抠洞
- 带 `_static` 的门静态不可开，不带可开
- 密封用 `tools/toolsblack`（门是实体不能密封）
- 转关：`info_landmark`（两关同名）+ 贴 toolsclip 的固体转 `info_change_level{newmapname, landmarkname}`
- 下一章删 info_change_level 放 info_player_start
- 地图外轮廓 toolsblack 密封防 leak；必须打光

## P5 室外场景
- 屋顶固体纹理换 `Tools/Toolsskybox`
- Map Properties → Skybox Texture Name `skyl4durban01hdr`
- 地形用 displacement：复制固体→面→Displacement→Create→Paint Geometry
- 泥土纹理 `dirtraindirtfloor01` / `dirtraingravelfloor01`
- 室外段导航起始格标 Checkpoint

## P6 场景组织
- 跨文件复制用 Window 选项卡；Ctrl+G/U 成组
- Selection Mode：Object 选组件、Solid 可单独选 func_detail 内梯级
- 固体模式复制会丢笔刷实体属性，需 Ctrl+T 重绑
- Vis Group 关掉的组不参与编译；编译前 Auto 连点两次确保全开
- func_detail 由多个 world 固体合并成单对象

## P7 空气墙
- 空气墙 = 贴 clip 纹理的普通 world 固体，无需实体类
- 只挡生还者：`tools/toolsplayerclip`
- 挡所有人（子弹可穿）：`tools/toolsclip`
- clip 块要有厚度、贴边密封，与 toolsblack 配合
- 地图外缘包一圈 toolsclip 挡人挡怪
