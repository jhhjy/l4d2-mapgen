# R514：卡 NAV 的真正原因——字典写回被我们自己的杀进程砍掉了

## 一句话结论

不是「NAV 生成太慢」，而是**每次 NAV 一落盘就立刻 Stop-Process**，把紧随其后的
`Host_Changelevel` 与关卡卸载砍断；而 stringtable 字典只在关卡完全卸载时写回 BSP
（`engine\networkstringtable.cpp` `OnBSPFullyUnloaded → WriteDictionaryToBSP`）。
字典没写进 BSP，进图必然先补字典、再判 NAV 过期，于是自动 `nav_generate` 覆盖——看起来像「一直卡在 NAV」。

## 证据（本机实测，2026-12-11 11:59）

夹具 `all15_maze_c1`，注入 `sv_pausable 0;sv_cheats 1;host_framerate 0.1;nav_generate`：

| 时点 | BSP 字节 | 说明 |
|---|---|---|
| 装载前 | 14,622,456 | 夹具编译产物 |
| NAV 落盘瞬间（脚本探测到 211,567 B） | 16,114,224 | 已过第一次 Host_Changelevel，NAV 头记录的 bsp_size |
| 宽限 15 s 后 | 16,112,884 | 关卡真正卸载完毕，最终长度 |

- 日志 `D:\L4D2_Work\_r511\navharness_all15_maze_c1_20261211-115914.log`：
  `Generation complete! 5.6 seconds elapsed.` → `---- Host_Changelevel ----`（顺序固定）
- 字典检查：最终 BSP 字节流含 `stringtable_dictionary` → `dict_in_bsp=True`
- 留存产物：`D:\L4D2_Work\_r514\maze_c1\all15_maze_c1.dict.bsp`（16,112,884 B，
  SHA256 `763D25D8…1C6505`）、`all15_maze_c1.gen.nav`（211,567 B，头内 bsp_size 仍是
  16,114,224，需重补）

## 为什么之前那份「补头 NAV」必然失效

`_r513\maze_c1\all15_maze_c1.bsp` 与 `build_final\maze\all15_maze_c1.bsp` 同哈希
（`EA0E5635…57DF`，14,622,192 B），**两者都不含字典**——那是 vbsp 产出的干净 BSP，
不是跑过 nav_generate、被引擎回写过字典的那一份。补头只是把长度对齐到一份永远缺字典的 BSP，
所以加载时照样触发重建。

## 下一步（未做，留给下一轮）

1. 从 `all15_maze_c1.dict.bsp` 里把 `stringtable_dictionary.dct` 取出；
2. 注入正式 BSP（`build_final\maze\all15_maze_c1.bsp`），注入后长度会变；
3. 按新长度用 `tool/r512_nav_patch_bspsize.mjs` 重补 NAV 头；
4. 加载验证：console 不应再出现 `missing stringtable dictionary` 与
   `The nav mesh needs a full nav_analyze`，也不应出现 `Generating Navigation Mesh`。

注：`bspzip.exe` 在本机 `-dir/-extract` 均直接退出（exit=1，无输出），
Pak 读写要自己实现（可复用仓库里现成的 BSP lump 解析代码）。

## 工具改动

`tool/r511_navharness_run.ps1` 新增 `-GraceSeconds`（默认 12）：NAV 落盘后不立刻杀进程，
等关卡卸载把字典写回；并落盘 `POST_BSP_BYTES` / `dict_in_bsp` / `POST_NAV_BSP_SIZE` 三条证据。
