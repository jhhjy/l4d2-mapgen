# L4D2 制图进阶原理笔记（Roflmahwafflz 7 集 + 三方图逆向）

## 1. 垂直通道（梯子，EP4）
- 沿梯子 prop 描 `toolsnodraw` brush，比模型外延几 units，上下贯通平台/地面，最小宽度 ≥28
- 双方梯：正面贴 `toolsinvisibleladder`；感染者梯：正面贴 `tools/toolsclimb` 或 `toolsclimbversus`，四周 nodraw
- 必须 Ctrl+T 成 `func_ladder`，否则 nav 生成器不认
- 队伍权限由 `nav_analyze` 按正面贴图推断：invisibleladder=双方，toolsclimb=仅感染者
- nav：准星对梯子正面（变绿）→ nav_build_ladder；梯口上下 nav_split；两梯不能共格；最后 nav_analyze
- **我们之前错**：整个 brush 都贴 invisibleladder，没有 nodraw 包裹 → 透明体堵路/穿帮

## 2. 门（EP5）
- 滑门：`func_movelinear`，Move Direction 精确角度，Speed 10，Move Distance=门宽（如 192）滑进墙槽，Block Damage 挡即杀
- 双开：左门 180°、右门 0°，同 speed/distance
- 按钮：外裹 `func_button` + prop_dynamic（prop_button_gate），Glow=该 prop，Delay Before Reset=-1，Speed=0，Don't Move
- 音效：elevator move loop / slam / stop
- 轰门：info_particle_system + ambient_generic + 按钮 Kill 门
- 二选一随机：logic_relay → logic_case TriggerRandom → 分别 Kill 按钮
- 门后 nav 必须重新 nav_analyze

## 3. 导航（EP2）
- 流程：seed → nav_generate → 修断连 → 修梯子 → mark → split → nav_analyze
- 红线：绝不要跑第二次 nav_generate（会毁掉手工修改）；补缺口用 nav_generate_incremental
- 每关标记：首关 nav_mark_player_start、中间 nav_mark_checkpoint、终点 nav_mark_finale + rescue_vehicle + battlefield
- 安全室每格都标 player_start/checkpoint/rescue_vehicle
- 梯口前 nav_split，蓝箭头对梯口；两梯不共用方块
- 无 nav 时丧尸不追击，可单独测刷怪

## 4. 刷怪（EP1）
- info_zombie_spawn（point，唯一命名）+ Population 资源名；trigger_multiple + filter_activator_team → OnTrigger→SpawnZombie
- logic_timer（Random 2~6s）→ OnTimer→SpawnZombie；按钮可绑延迟 20s 出 Tank
- 每图必备 info_director + info_player_start + info_survivor_position；director OnGameplayStart→Force Survivor Positions→0.1s 后 Release

## 5. 环境音（EP3）
- env_soundscape_triggerable（Name 填官方音效名）+ trigger_soundscape brush
- 通道类必须成对：内侧隧道音效、外侧街道音效；门口 trigger 填满门洞到天花板

## 6. 电梯（官方/三方逆向）
- 官方 c1m1：func_elevator 只有 6 块 8 厚地板拼块，井道墙/轿厢壁/门是旁边静止 brush
- Diescraper：func_elevator 11 块完整轿厢壁（4×116×152），按钮 parentname 电梯，门是两扇 func_door（spawnflags 393248）
- 正确做法：先建静态井道墙 + 每层门洞，再放移动轿厢；按钮 parentname 轿厢；门用 func_movelinear/func_door

## 7. 套用到 coord2map 的硬规则
1. 梯子 brush：nodraw 主体 + 正面 invisibleladder，宽≥28；禁止整体 invisibleladder
2. 电梯：静态井道 + 移动轿厢 + 双扇滑门 + 轿厢内 parentname 按钮
3. 门：func_movelinear 滑门 + func_button 包裹；不要用 func_door 冒充
4. 室内：每层楼板/天花/外墙/隔墙/门洞齐全，不能与室外连通
5. nav：生成后必须 nav_generate/nav_analyze（否则丧尸不动）；不能二次 nav_generate
6. 音效：街道/室内/通道成对 trigger_soundscape

## 参考
- 逐字稿：`C:\Users\<user>\Doubao\chats\2026-10-08\new-chat-2\video-learn\`（豆包提供）
- 三方图逆向：`reports/sv_tower-reverse.md`、`reports/viennacalling-reverse.md`、`reports/bloodtracks-reverse.md`、`reports/diescraper-reverse.md`

## 8. 基础教程合辑（Raven67854 + av14886345）
- 封闭房间：地板 512×512、墙厚 16、grid 16；任何 playable area 必须被 brush 完全封闭，否则 leak。
- 出生点：info_player_start Z = 地板顶面 +1；每房 info_survivor_position + 一盏 light。
- 灯光：light Quadratic=1；每房中心 env_cubemap；可玩房间 2~3 盏灯，别贴顶。
- 救援：每图 info_player_start×1 + info_survivor_position + **info_survivor_rescue ×3**（少一个最多只能救 2 人）。
- 安全室门：动态 prop_rotating_door_checkpoint（Body=1、Start Closed、Z 180°），门框尺寸开洞，不要用 static 门。
- 高差：>64（建议 ≥128）；两层之间用高台 brush。
- 梯子三件套：prop_static 梯子模型（metalladder/military ladder）+ nodraw brush + 正面 ladder 材质 brush，Ctrl+T 成 func_ladder。
- 扩建/拼接所有 brush 按 16 grid 对齐；相邻共面墙重叠合并减少 brush。
- 物资：weapon_*_spawn 的 Name 写类名强制，留空随机；ammo_spawn、weapon_first_aid_spawn 等落点要贴桌面。

## 9. 实战全流程（废弃小屋 5 集）
- 层高住宅 128 units；窗户只做 3 种尺寸变体复制；门洞用 prop_static 门模型定宽高，BSP 墙贴合。
- 小装饰/屋顶斜面 Ctrl+T 成 func_detail，只有厚楼板/外墙留实体 BSP。
- 隐藏面/接触面/背面全部 toolsnodraw；玩家可见面才贴材质。
- 纹理统一：同族纹理复用，贴好一个线脚复制 UV；每主题 3~5 张调色板。
- 摆放 prop 网格=1 贴地；同类从第一个复制继承。
- 编译后 prop 消失 → 改 prop_physics；垃圾 prop 关 shadows。
- 地形：多个 BSP 笔刷 + Displacement，patch 顶点对齐缝合；可玩区低分辨率，外围粗放。
- 天空笔刷包住地形；栅栏环=可玩边界；植被 prop 关 collision/shadows。
- 光照：Skybox texture name + light_environment + env_sun 对齐 + env_fog_controller + env_tonemap_controller(HDR) + env_color_correction。
- 远景树线用 tree card 平面，不要堆 prop_static；边界用视觉路障 + toolsclip。

## 10. 救援关（3 集）
- trigger_finale 改 model=ham radio，命名 radio。
- 载具：prop_dynamic 船模型 + 船底 trigger brush Ctrl+T 成 func_tracktrain（No User Control / Fixed Orientation / Is Unblockable By Player），沿航线 3 个 path_track 首尾相接，末点留空，Orientation=Face Direction of Motion；船 Parent=boat_train。
- 逻辑：boat_spawn_trigger(trigger_multiple, Clients) → boat_spawn_continue_relay(Start Disabled) → boat_train:StartForward + radio:FinaleEscape；stop2 OnPass→boat_train:Stop + trigger Enable + radio:FinaleVehicleReadyForSurvivors；radio OnFinaleEscapeStarted→boat_start_relay→StartForward；2s 后 radio:FinaleEscapeRouteFinish。
- info_survivor_rescue×4 在 stop2 下方 no-draw 空心盒，命名 pos1..pos4、Order 1..4。
- nav：先 nav_generate_incremental；幸存者出生点 nav_select_radius 45 → Mark as Survivor Start；finale 区半径 15 → Mark as Finale；船甲板/登船点 Mark as Rescue Vehicle，并与岸 nav_connect；最后 nav_analyze。
