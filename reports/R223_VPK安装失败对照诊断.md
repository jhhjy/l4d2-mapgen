# R223：VPK 安装失败对照诊断，定版 loose 交付

## 结论

R222 的 VPK 失败**不是 R222 的 BSP 或打包脚本问题**。用同一套脚本把 R219 的已知可玩 BSP/NAV 重新打包，得到的 VPK 与历史可玩包**字节完全一致**：

- `16,052,296 B`
- SHA256 `FF8290FCD1F40B9B98D16039854FC8D44BD412EC2454EFE2626E01827F4945F7`

这个包在当前游戏会话里同样报 `Host_Error: CMapLoaderHelper::Init, unable to open maps/maze_alone.bsp`。因此问题落在本机当前的 VPK / addon 挂载环境，而不是地图内容。

本轮不再消耗在 VPK 上，R222 继续以 **loose 形式**交付并已恢复可玩。

## 对照实验

1. 只留 `maze_alone.vpk`，移走 `_old_builds`、`workshop` 与其他顶层 VPK：R219 包仍报同一 `Host_Error`。
2. 进一步移走 addons 根目录下所有 `.vpk.bak-*`、`.single.bak` 等备份文件，只留 `maze_alone.vpk` 与 `readme.txt`：仍报同一错误。
3. 同一时刻，把 R222 的 BSP/NAV 放回 `left4dead2\maps` 做 loose：正常进图、正常截图。
4. 用 `-secure` 启动：游戏仍弹出 “You have '-insecure' in the launch options” 警告；地图仍失败。
5. 读取 Steam `localconfig.vdf` 发现 L4D2 的 LaunchOptions 为：
   `-windowed -novid -console -condebug -w 1280 -h 720 +sv_cheats 1 +map wheat_c1 +setpos 2872 4100 620 +setang 12 90 0`

第 5 条只作证据记录，未修改 Steam 配置。`+map wheat_c1` 会与本次 `+map maze_alone` 抢启动指令，`-insecure` 警告说明当前启动环境并非干净状态；这两项都可能是 VPK 挂载异常的外部因素。

## 当前可玩状态

- 游戏 `left4dead2\maps\maze_alone.bsp` = `15,900,204 B`，SHA256 `DE60A5E621467C5675CD454B11299DA81FF84708DB7E4FADF38D46C86715A49E`。
- 游戏 `left4dead2\maps\maze_alone.nav` = `272,275 B`，头部 `bsp_size` 已同步。
- `addons` 内无 `maze_alone.vpk`、无 `maze_campaign.vpk`；其余原 addon 已恢复。
- 静态实拍 `reports\r223_final_loose.png`：走道、栏杆、12 级钢梯正常，画面与 R219 色调一致。

## 判定

- R222 几何有效，不需要回滚。
- VPK 打包链路冻结，后续轮次默认 loose 安装；只有等 Steam 启动项清理干净后再复测 VPK。
- 置信度：R222 几何有效 9/10；VPK 失败属于环境而非地图 8/10；具体是 `-insecure` 还是 `+map wheat_c1` 还是 addon 挂载上限，未定，5/10。

## 下一步

1. 建议手动清理 Steam 启动项：去掉 `-insecure` 与旧的 `+map wheat_c1 +setpos...`，只保留窗口/控制台参数，再复测一次 R219 与 R222 的 VPK。
2. 若清理后 VPK 正常，再把 R222 包正式装回 addons；若仍失败，保持 loose 交付，不再重复打包。
3. 地图侧下一轮回到 R222 的 BOT 卡点 `(2535.97, 1361.90, 72.03)`，确认是否由新走道改变了台板东侧导航连接。
