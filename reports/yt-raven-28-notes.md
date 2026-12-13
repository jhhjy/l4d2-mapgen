# raven67854《Left 4 Dead 2 SDK Mapping Tutorial》28 集学习笔记

来源播放列表：PL1cBWOFfRw5VMOL1z-EwXZe6ImM_YSkFw（28 集）
字幕：`reports/yt_subs/`（已下载 1–25、27 集英文字幕）

## 全部 28 集
1. Your First Room（第一个房间）
2. Static Props（静态道具）
3. Environment Cubemaps（环境立方体贴图）
4. Adding Weapons（放武器）
5. Carve Tool and Expanding（Carve 与扩展）
6. Clipping Tool and Doors（剪裁与门）
7. Ladders and Expanding（梯子与扩展）
8. Skyboxes（天空盒）
9. Skybox Lighting（天空盒光照）
10. Rescue Closets（救援壁橱）
11. Decals（贴花）
12. Overlays（覆盖层）
13. Tools Texture Block Light（Block Light）
14. Tools Texture Player Clip（玩家空气墙）
15. Terrain（地形）
16. Water（水）
17. Infected Ladders（特感梯子）
18. Vertex Tool（顶点工具）
19. Expanding（扩展）
20. Common Issues Part 1（常见问题）
21. Fog（雾）
22. Prop Dynamic（动态实体）
23. Instances and Car Alarms（实例与车警报）
24. Elevators（电梯）
25. Creating Rain With Sound（雨声）
26. Elevator Sounds（电梯声音）
27. Checkpoint Room（检查点房间）
28. Func_Detail and Visibility（func_detail 与可见性）

## 与本生成器直接相关的规则

### 24 电梯（官方 func_elevator 标准做法）
- 平台 brush：128×128×16，Ctrl+T → `func_elevator`，命名唯一
- 顶层位置：选中电梯时拖动 Top floor position 参考球到顶层停靠点；底层=brush 初始位置
- 护栏：宽 8、高 48 的 brush → `func_brush`，Parent=电梯，随平台动
- 按钮：贴墙 brush → `func_button`，Flags **Don't Move**（固定不随轿厢）
- 两个 `info_elevator_floor`：`elevator_1_bottom` / `elevator_1_top`
- IO：
  - button1 OnPressed → relay control_top Trigger
  - control_top OnTrigger → elevator MoveToFloor 参数 `elevator_1_top`
  - button2 → control_bottom → MoveToFloor `elevator_1_bottom`
- Speed=33、Acceleration=33
- 护栏必须 func_brush（有碰撞），不能并进 func_elevator
- 该集没有做封闭井道/电梯门

### 26 电梯声音
- func_elevator 属性底部三个字段：
  - StartMoveSound = elevator 分组里的 noisy move
  - StopMoveSound = 停靠 thud
  - DisabledSound = stuck

### 7 梯子
- 梯子 = prop_static 木梯模型 + 与模型等高宽贴墙 brush
- 除正面外全 nodraw，正面 ladder 攀爬纹理
- 不需要额外实体

### 22 Prop Dynamic
- prop_dynamic 必须写 default animation 序列名，否则游戏里不动
- 三类：prop_static / prop_dynamic / prop_physics
- randomly animate 慎用；damage/lag compensation 不开

### 23 实例与车警报
- 重复逻辑用 `func_instance` 引用 VMF 模板
- 地图先保存才能引用实例
- 随机车警报按概率选不同 instance

### 27 检查点房间
- `prop_door_rotating_checkpoint`（Z 90）
- 一对同名 `info_landmark`
- 覆盖房间体积的 `info_change_level` brush（Tools/Tigger）
- 第 0 段 info_player_start，中间 checkpoint→checkpoint，末段 checkpoint→finale

### 20 常见问题
- 视口乱按 Ctrl+A 复位
- 每个 brush 必须 6 面 + 纹理面，零体积/空 brush 致命
