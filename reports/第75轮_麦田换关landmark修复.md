# 第75轮：麦田换关 landmark 修复

这一轮修的是一个实体级问题：c1/c2 的 `trigger_changelevel` 指向了目标地图里的 landmark，但源地图没有同名 `info_landmark`。FGD 明确要求这个 landmark 在两张地图里都要存在。

## 一、问题位置

`left4dead2.fgd` 的 `info_changelevel` 说明里写着：

- “Place an info_landmark in both maps that marks the 'same' location in each map.”

当前缺失：

- `wheat_c1` 的换关是 `map=wheat_c2`、`landmark=wheat_c2_start`，但 c1 没有 `wheat_c2_start`
- `wheat_c2` 的换关是 `map=wheat_c3`、`landmark=wheat_c3_start`，但 c2 没有 `wheat_c3_start`
- c2/c3 目标地图里已经有对应的 `wheat_c2_start` / `wheat_c3_start`

## 二、修复内容

换关小触发器中心在 `3146.41 1441.52 519`，这一轮补了两个实体：

- `wheat_c1`：新增 `info_landmark`，targetname `wheat_c2_start`，origin `3146.41 1441.52 519`
- `wheat_c2`：新增 `info_landmark`，targetname `wheat_c3_start`，origin `3146.41 1441.52 519`

只做 `vbsp -onlyents`，不重编几何、不重烘焙光照。

## 三、编译结果

- `wheat_c1.bsp`：`14,911,548 B`，SHA256 `FB293FAF2349662350030B2673AD9E140C47D95AE0652D5B750A770B55E38DCC`
- `wheat_c2.bsp`：`14,918,488 B`，SHA256 `A21FDFE9C2DF005B34D662CE4C29364D6F5C4891CF8467697DD7243A7244070D`
- c1 静态道具仍是 `1,634`
- c2 静态道具仍是 `1,658`
- c1/c2 光照块仍是 `5,711,740 B`，哈希都是 `ee8110cff0a6fe07`，确认这次只改实体，没有改光照
- 两个 `vbsp -onlyents` 返回 0，错误行为 0

## 四、安装结果

`wheat_campaign.vpk` 重新打包并安装：

- 新包：`50,105,720 B`
- SHA256：`06626CA7812E5353D1AB45DC00F96AF8E10D8770BF86CC2CE476585780FC356C`
- 工作区包和游戏 `addons` 副本哈希一致
- 从包内解出的 c1/c2 BSP 与源 BSP 哈希一致

旧包和旧 c1/c2 BSP 备份在 `maps/r74_landmark_before/`：

- 旧包：`50,012,644 B`，SHA256 `A775F12B057B0BD40F1C9516FB4E6412EF6D811C42F527F6539571E44DC1F238`

15 图静态道具总数仍是 `9,066`，第73轮审计 `mismatch=0`。

## 五、真实触发器测试

做了一个临时地图 `wheat_trigger`：

- 从 c1 复制 VMF/BSP
- 把 `info_player_start` 和四个 `info_survivor_position` 临时挪到换关触发器边缘
- 只做 `vbsp -onlyents`
- 直启进入后观察是否自动换到 c2

结果：

- 第一次把出生点放在触发器正中心，角色直接卡在 army truck 车厢里，截图 `r74_trigger.png`
- 第二次把出生点移到触发器边缘空地，角色站在卡车旁，截图 `r74_trigger2.png`
- 再用 W 前进 2 秒，截图仍是 c1 卡车旁，截图 `r74_trigger3.png`

结论：**“出生在触发器内部”没有自动触发换关**，可能因为 `trigger_changelevel` 需要玩家进入触发区的触发生效，而不是静止出生就算。这个测试不能证明真实触发器失败，也不能证明它成功；下一步必须让角色实际走进触发区。

临时地图 `wheat_trigger.bsp` 已从游戏 maps 删除，正式 c1/c2 只保留 landmark 修复。

## 六、当前状态

- c1/c2 缺失的换关 landmark 已补齐
- c1/c2 的静态道具数量和光照块完全没变
- 麦田包已重打并安装
- c1 -> c2 -> c3 的 `changelevel` 命令级加载路径此前已验证通过
- 真实 `trigger_changelevel` 走进触发区的回归还没完成

## 七、下一轮

1. 让角色从 c1 触发器边缘实际走进触发区，确认真实 `trigger_changelevel` 能换到 c2。
2. 用同样方式走 c2 -> c3。
3. 通过后再考虑继续补地图视觉，不再在换关链路没闭环时堆料。

## 八、验证来源

- `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd`
- `tool/add_r74_landmarks.py`
- `tool/make_trigger_test.py`
- `reports/compile_test/r74_landmarks/wheat_c1_onlyents.log`
- `reports/compile_test/r74_landmarks/wheat_c2_onlyents.log`
- `reports/compile_test/r74_trigger/vbsp_onlyents.log`
- `reports/walk_run/r74_trigger.png`
- `reports/walk_run/r74_trigger2.png`
- `reports/walk_run/r74_trigger3.png`
- `maps/r74_landmark_before/`

信心指数：8/10。landmark 缺失是 FGD 明确要求的结构问题，实体补齐和包安装都有实证；扣分项是真实触发器进入测试还没成功。
