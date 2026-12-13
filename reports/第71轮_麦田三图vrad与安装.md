# 第71轮：麦田三图 vrad 安装与出生区验收

第71轮把第70轮只做样本的麦田 c1 vrad 扩展到 c2/c3，并把三张 vrad 输出装进源 BSP、游戏 loose 地图和 `wheat_campaign.vpk`。这轮完成了编译和安装闭环，但田面实机机位仍没拍成，只验收到出生区。

## 一、三图 vrad

编译目录：`reports/compile_test/r71_wheat_vrad/`

- `wheat_c1`：26 秒，`1,634` 条静态道具，输出 `14,865,820 B`
- `wheat_c2`：28 秒，`1,635` 条静态道具，输出 `14,869,396 B`
- `wheat_c3`：27 秒，`1,636` 条静态道具，输出 `14,863,180 B`
- 三图 `vbsp` 的 `Error!` 计数都是 0，`vrad` 的 `Error/Warning` 计数也是 0
- 三图静态道具数量与 VMF、源 BSP 完全一致，没有丢小麦或杂草变体

光照块的变化：

- vrad 前三图 `LIGHTING` 块哈希都是 `608c6106a512`
- vrad 后：c1 `de35bd4ed84e`、c2 `7182fcdd1955`、c3 `3609eb063245`
- 块长度都是 `5,711,740 B`，哈希变化说明这次 vrad 确实重新烘焙了光照，不是只改文件头

## 二、安装结果

三张 vrad 输出已经写回：

- `maps/campaign/wheat_c1.bsp`：`14,865,820 B`，SHA256 `A186FD834D6FDB92DDFC76BC11F7FCE243D6C981F9B7904169BA5380CBC8AB13`
- `maps/campaign/wheat_c2.bsp`：`14,869,396 B`，SHA256 `881340C4FF5B83D29209CCED8A4999380859C6CBA5397514910096097279147A`
- `maps/campaign/wheat_c3.bsp`：`14,863,180 B`，SHA256 `EBDBD2EEE16057B9D272D95DF463CFDC9DB72324FAF95C7EDB0DEC55CAEE7403`

游戏 loose 地图 `left4dead2/maps/wheat_c1/c2/c3.bsp` 三张哈希均与源 BSP 一致。

`wheat_campaign.vpk` 重打后：

- 体积：`50,010,900 B`
- SHA256：`D136A8053BC416AE010A6978C2B3B5B9CCD496899FF066F782CEDC968FA29A21`
- 安装副本哈希一致

重打前包为 `50,543,808 B`，SHA256 `AEE418F1...66BE540`；旧 BSP、旧包和游戏配置备份都在 `maps/r71_wheat_bsp_backup/`。

## 三、实机出生区

用直启 `left4dead2.exe` 进入 `wheat_c1`，截图：

- `reports/walk_run/r71_wheat_launch.png`

画面能看到四名角色、混凝土出生区地面和武器，光照正常，没有黑屏或材质丢失。说明 vrad 后的三图 BSP 至少能正常进图。

田面没有拍到：尝试了 `+setpos`、F10/F11、`autoexec.cfg` 绑定 q、`+exec` 启动配置，但游戏启动时会重写 `config.cfg`，控制台/机位命令没有落到地图里。最后停在出生区，所以这轮只能算“安装 + 进图正常”，不能算“麦田田面视觉验收”。

临时改过的游戏 `config.cfg` 已从备份恢复，哈希与恢复前一致：

- 备份：`maps/r71_wheat_bsp_backup/config.cfg.r71bak`
- 当前 `config.cfg` SHA256：`A47D3813C32300EF45DBE249923C6691F88CD43C36DA3791EDD08C3C9DAF961E`
- 临时 `r71_wheat_view.cfg`、`autoexec.cfg` 已删除，`config.cfg` 已恢复只读

## 四、当前状态

- 15 图静态道具审计仍是 `mismatch=0`
- 麦田三图 vrad 已完成并安装，静态道具 `1,634 / 1,635 / 1,636` 未丢失
- `wheat_campaign.vpk` 已更新，安装副本哈希一致
- 迷宫 c1 碎石已实拍；麦田田面还未拍到
- 第69轮 Steam 启动参数覆盖地图的问题仍然存在，后续验收继续用直启 exe

## 五、下一轮

1. 用更可靠的方式拍麦田田面：优先在 VMF 里临时加 `point_viewcontrol` 或可执行的相机 rig，不再依赖游戏键位配置。
2. 拍 `wheat_c1` 田面后，再抽查 `wheat_c2/c3` 出生区和换关入口。
3. 如果田面光照出现过暗/过亮，直接用 `maps/r71_wheat_bsp_backup/` 回退并重打旧包。

## 六、验证来源

- `reports/compile_test/r71_wheat_vrad/wheat_c1/vbsp.log`
- `reports/compile_test/r71_wheat_vrad/wheat_c1/vrad.log`
- `reports/compile_test/r71_wheat_vrad/wheat_c2/vbsp.log`
- `reports/compile_test/r71_wheat_vrad/wheat_c2/vrad.log`
- `reports/compile_test/r71_wheat_vrad/wheat_c3/vbsp.log`
- `reports/compile_test/r71_wheat_vrad/wheat_c3/vrad.log`
- `reports/walk_run/r71_wheat_launch.png`
- `maps/r71_wheat_bsp_backup/`

信心指数：8/10。vrad、静态道具计数、安装哈希和出生区进图都有实证；田面视觉验收未完成，所以不是最终视觉闭环。
