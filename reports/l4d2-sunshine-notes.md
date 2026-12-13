# 后羿Sunshine 教程 3 集笔记

## #4 导航 nav mesh
- VMF 必须含 `info_director`，命名 `director`，否则导演/刷怪不工作
- nav 不能编译期生成：脚本保证可走区域几何正确 + 留 info_director
- 运行时：`sv_cheats 1` → `nav_mark_walkable`（关键高台/高低差平台单独打标）→ `nav_generate` → `nav_save`
- `nav_generate` 全图重建；`nav_generate_incremental` 只补空白
- 手动修复：`nav_add_2_selected_set + nav_connect`；`nav_begin_area/nav_end_area`；`nav_split`；`nav_build_ladder`（自动梯质量差，删除重建）
- 属性：empty（禁 idle common）/ no_mobs（禁 horde/tank）/ no_threat（禁 tank/witch），可叠加，clear_attribute 撤销
- 高台狙击点自动打 no_threat+no_mobs；单向落差用单向连接
- 随机图批量出图应内置控制台命令序列，生成后自检 nav island

## #20 过场动画
- 4×`info_survivor_position`（position_<幸存者名>，Survivor Name 小写，抬高 1 unit，可填 Intro Sequence）
- `prop_dynamic intro_camera`（World Model=ghostanim，Render Mode=Don't Render，attachment1 大写 A）
- 2×logic_relay（intro_relay / intro_relay_finish，收尾 delay 6-10s）+ `env_fade`（1s，Fade From）
- 4×`point_viewcontrol_survivor`（Parent=intro_camera，FOV 30-70，Change seconds=0，Set FOV）
- 连线：director OnGameplayStart→intro_relay；intro_relay→ForceSurvivorPositions/StartIntro、SetParentAttachment(attachment1)、fade、SetViewControl、SetAnimation(c4m1_intro)、finish Trigger；finish→StartMovement/Release/FinishIntro
- 防 Survival 卡 intro：info_gamemode OnSurvivalPostInitOutput→intro_* Kill

## #23 泄露 leak 排错
- 三类：世界几何有缝 / areaportal leak / 实体 origin 在虚空
- 编译报 leak → Map → Load Point File (.lin) → 彩线指肇事实体
- 补 nodraw brush 或加大 brush 封缝
- point entity origin 在外：用 skybox brush 包住；brush entity 右键 Center Origins
- 随机 vmf 必须自带 toolsskybox 封死大空心盒，把所有 brush/实体 origin 包内部
- func_areaportal 两侧 brush 不能形成环
- 生成器预防：封盒 + origin 不出盒；编译日志 grep leak 加载 pointfile
