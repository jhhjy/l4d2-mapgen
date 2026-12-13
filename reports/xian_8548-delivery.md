# xian_8548 最终交付

路径: D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\xian_8548.vpk
大小: 9288002 字节
SHA256: 9712F530A5114647A7E03EE1BEC814CFA1117D4237B0F075864D0035EDDCDF0B
内容: maps/xian_8548.bsp + maps/xian_8548.nav + missions/xian8548.txt + materials

## 验证
- vbsp/vvis/vrad 编译通过
- 空间自检: 道路断点/压路/楼体重叠/孤立/楼梯出楼体/无通道楼 全 0
- 电梯: func_elevator 4 台 + info_elevator_floor 8 + logic_relay 8 + trigger_push 4
- bot 实测: reports/elevator-bot-success.log（电梯把玩家从 z0 带到 z129.8）
- nav: 已生成并打包

## 备注
- SourceMod/MetaMod/测试插件已移出 addons
