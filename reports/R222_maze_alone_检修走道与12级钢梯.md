# R222：maze_alone 西墙悬挑检修走道 + 12 级钢梯

## 结论

- 几何改动已落地并编译通过：西墙外挂一条连续检修走道，南端 12 级实体钢梯落地，走道不再悬空。
- loose（BSP/NAV 直接放 `left4dead2\maps`）安装可正常进图，实拍与 BOT 回归均通过。
- VPK 安装版仍未通过，游戏报 `Host_Error: CMapLoaderHelper::Init, unable to open maps/maze_alone.bsp`；R222 因此以 **loose 形式**安装，VPK 产物仅保留作后续排查，不装进 addons。
- 其余原有 addon 已恢复；maze 的两个 VPK 均未装，避免覆盖 loose BSP。

## 几何

新增 23 个 brush，工程 VMF 从 782 增至 805 个 solid，材质统一 `metal/metalwall003a`。

- 走道板：`x 2110..2174 / y 1792..2048 / z 180..192`
- 墙托 3 个：`x 2050..2142`，y 分别为 `1820..1844`、`1920..1944`、`2016..2040`，`z 132..180`，向墙内嵌 60
- 通透栏杆：
  - 上横杆 `x 2168..2172 / z 248..252`
  - 中横杆 `z 212..216`
  - 立柱 y `1792 / 1856 / 1920 / 1984 / 2040`，各 8 厚，`z 192..252`
- 南端钢梯：12 级，`x 2110..2174`，每级深 22、升 15，从 `y 1792` 向南退到 `y 1528`，每级从地面砌到踏面，顶步与走道板同高 180

三个已修正的坑：

1. 初版走道板 `x 2048..2112`，实测西墙实体占 `x 2056..2104`，板几乎全埋进墙；外移到 `x 2110..2174` 才可见。
2. 初版外侧护栏是 60 高实体，近距离读成一堵粉墙；改成上下两根 4 厚横杆 + 5 根 8 厚立柱后才读成栏杆。
3. 早期实拍只看到 R219 旧几何，原因是 addons 里的旧 VPK 覆盖 loose BSP；移走 VPK 后新走道才真正出现。

## 编译与导航

- `vbsp`、`vvis -fast`、`vrad -ldr -final -StaticPropLighting -StaticPropPolys` 全部退出码 0。
- 最终 BSP：`15,900,204 B`，SHA256 `DE60A5E621467C5675CD454B11299DA81FF84708DB7E4FADF38D46C86715A49E`。
- NAV：`272,275 B`，SHA256 `E7EF5253EE9AFBB6A534918966F362A3323849B82765E28A081C72B6D6F90492`，头部 `bsp_size` 已同步为 15,900,204。
- 本轮未再执行 `nav_generate`：该步骤会给 BSP 自动补约 1.49MB 字典，把 15.9MB 推到 17.4MB，超过引擎单文件上限；几何未变，NAV 可复用，只同步头即可。
- 早期 LDR 无 `-final` 版本画面整体发白、天空发黑，已否决；最终回到 R219 同款 `-final` 链路，实拍色调与 R219 一致。

## 安装与验证

- 当前游戏 `left4dead2\maps\maze_alone.bsp/.nav` 与工程同哈希；`addons` 内无 `maze_alone.vpk`、无 `maze_campaign.vpk`。
- 静态实拍：`reports\r222_final_check.png`，同一机位可见连续走道、通透栏杆、南端 12 级钢梯。
- loose 专项：`reports\r222_load_loose.png`（走道 + 栏杆）、`reports\r222_stairs_loose.png`（12 级钢梯接走道）。
- BOT 40 秒：`reports\r222_bot_40s.png`，Coach / Ellis / Rochelle 三人到达 128 台板，路线未断。
- 控制台仍有 `ResolveStuckSituation ERROR ... (2535.97, 1361.90, 72.03)`，是 BOT 在台板东侧被卡后的自救失败记录，未影响三人上台板；留作 R223 观察项。

## VPK 失败证据

- R219 旧 VPK：BSP `15,795,259 B`，单独存在、无 loose 时可正常进图。
- R222 LDR 带字典：BSP `10,746,964 B`，同条件报 `Host_Error`。
- R222 LDR final 无字典：BSP `15,900,204 B`，同条件仍报 `Host_Error`；从干净目录重新打新包，结果相同。
- 部分运行还出现 `Exceeded limit of number of vpk files supported (512)!`。
- 已排除 16MB 单文件上限：10.7MB 版本同样失败。
- 目前不能归因到单一根因。较可信的方向是 VPK 只读挂载下引擎尝试重开 BSP 写入导航字符串表失败，其次是 VPK 文件/条目计数边界。信心 6/10，未验证。

## 产物

- `maps\maze_alone.vmf`（805 solid，R222 走道版）
- `maps\maze_alone.bsp`（15,900,204 B）
- `maps\maze_alone.nav`（272,275 B，头已同步）
- `maps\maze_alone.vpk`（16,173,140 B，未安装）
- `maps\maze_campaign.vpk`（80,545,893 B，未安装）
- `tool\r222_catwalk.py`、`tool\r222_repack.py`、`tool\r222_nav_generate.ps1`
- `reports\r222_repack_audit.json`、本报告

## 下一步

1. 把 23 个新增 brush 包成 `func_detail`，或只对大面积墙面提高 `lightmapscale`，把 raw BSP 压到 14.4MB 左右，使“带字典”的 BSP 仍低于 16MB，再重试 VPK。
2. 若体积压下来后 VPK 仍报同一错误，转向比对 R219 与 R222 BSP 的 lump 结构、pakfile 与 NAV 字符串表，定位 `CMapLoaderHelper::Init` 的具体失败条件。
3. 观察 BOT 在 `(2535.97, 1361.90, 72.03)` 的卡点，确认是否为新栏杆/楼梯改变了台板东侧的导航连接。
