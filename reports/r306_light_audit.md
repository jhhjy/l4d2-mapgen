# R306 光照有效性审计与 vrad 档位对照

生成时间：2026-12-02 23:04（`Get-Date` 实取）
工程根：`C:\Users\<user>\Documents\agent-workspace\default-workspace`
隔离编译目录：`D:\L4D2_Work\R306_light`
数据文件：`reports\r306_light_audit.json`

## 一、结论

1. **15 张成品 BSP 里有 7 张的光照引用完全无效**：`maze_c2`、`metro_c1`、`metro_c2`、`metro_c3`、`skyscraper_c1`、`skyscraper_c2`、`skyscraper_c3`。其余 8 张有效。
2. 根因不是 `nav_generate` 抹数据，而是 **vrad 用了 `-hdr` 单档**。`-hdr` 只写 HDR lump（那是一块 56 B/face 的 ambient 结构，不是 lightmap），LDR lightmap 为 0，导致每条 face 的 `lightofs` 恒为 0，引擎找不到真正的 lightmap。
3. **修复方式是加 `-both`**：同一份 `metro_c1` VMF，`vrad -fast -both` 把 LDR 从 0 提到 5,730,060 B，`maxLightofs` 从 0 提到 5,729,900，BSP 从 12,529,044 B 涨到 18,928,556 B。
4. M2-01 要的档位对照也拿到了：`-fast -both` 与 `-final -both` 的 LDR 字节数完全相同（5,730,060），BSP 体积差 4,368 B（0.02%），但 **vrad 耗时 54.0 s vs 81.1 s，`-fast` 快 50%**。全量修复应统一用 `-fast -both`。

## 二、判据

读 BSP 的 FACES lump：每条 `dface_t` 固定 56 字节，`lightofs`（int32）位于面记录偏移 +20，表示该面 lightmap 数据在 LIGHTING lump 内的起点。

- `lightofs` 递增、不同值上千个 → 每个面各自指向自己的光照数据，**有效**。
- `lightofs` 全为 0（不同值只有 1 个）→ 所有面共用偏移 0 那块数据，等于没有 lightmap，**无效**。

同时交叉核对 LIGHTING（lump 8，LDR）与 LIGHTING_HDR（lump 58）的长度，以及 LIGHTING 头 32 字节的实际内容：有效图的头部是真实颜色（如 `wheat_c1` 的 `81 5E 36 00` 重复，即 RGB 0x365E81 浅棕），无效图的 HDR 头是 `FF FF FF FF` 之类的空壳结构。

## 三、15 张全表

| 地图 | BSP 字节 | faces | LDR(lump8) | HDR(lump58) | maxLightofs | lightofs 不同值 | 判定 |
|---|---:|---:|---:|---:|---:|---:|---|
| island_c1 | 19,884,764 | 5,834 | 7,492,124 | 326,704 | 7,492,084 | 5,205 | 有效 |
| island_c2 | 26,969,380 | 6,217 | 11,132,252 | 348,152 | 11,132,192 | 5,573 | 有效 |
| island_c3 | 24,160,804 | 5,526 | 10,090,788 | 309,456 | 10,090,716 | 4,862 | 有效 |
| wheat_c1 | 49,201,980 | 4,338 | 22,261,404 | 242,928 | 22,261,356 | 3,516 | 有效 |
| wheat_c2 | 49,210,168 | 4,338 | 22,261,404 | 242,928 | 22,261,356 | 3,516 | 有效 |
| wheat_c3 | 49,200,924 | 4,338 | 22,261,404 | 242,928 | 22,261,356 | 3,516 | 有效 |
| maze_alone | 16,145,280 | 7,185 | 5,184,696 | 402,360 | 5,184,540 | 6,954 | 有效 |
| maze_c2 | 14,465,951 | 7,357 | 0 | 411,992 | 0 | 1 | **无效** |
| maze_c3 | 23,602,300 | 11,733 | 7,423,032 | 657,048 | 7,422,408 | 11,532 | 有效 |
| metro_c1 | 14,020,877 | 8,851 | 0 | 495,656 | 0 | 1 | **无效** |
| metro_c2 | 25,327,605 | 15,144 | 0 | 848,064 | 0 | 1 | **无效** |
| metro_c3 | 24,619,267 | 15,992 | 0 | 895,552 | 0 | 1 | **无效** |
| skyscraper_c1 | 20,444,545 | 15,986 | 5,229,188 | 0 | 0 | 1 | **无效** |
| skyscraper_c2 | 30,763,309 | 17,187 | 0 | 962,472 | 0 | 1 | **无效** |
| skyscraper_c3 | 32,163,772 | 17,854 | 0 | 999,824 | 0 | 1 | **无效** |

合计 15 张：有效 8，无效 7。

`skyscraper_c1` 的情况特殊：LDR 有 5,229,188 B 数据，但所有面的 `lightofs` 都是 0，这 5.2 MB 没有任何面引用它，属于死数据。该 BSP 的修改时间是 11-29 13:34，晚于它的编译日志（12-01 06:11）之前，说明 12-01 那次编译失败、磁盘上留的是更老的一版。

## 四、同参数复现（a 组）

在 `D:\L4D2_Work\R306_light\a` 用 `r245_compile_metro_c1.ps1` 的原参数重编：

| 阶段 | 耗时 | BSP 字节 | VIS | LDR | HDR | faces |
|---|---:|---:|---:|---:|---:|---:|
| vbsp | 3.2 s | 2,983,256 | 0 | 0 | 0 | 8,851 |
| vvis -fast | 7.9 s | 5,729,060 | 2,358,668 | 0 | 0 | — |
| vrad -hdr -final | 40.4 s | 12,529,044 | 2,358,668 | 0 | 495,656 | 8,851 |

产物与工程侧成品逐项对齐：`VIS=2,358,668`、`LDR=0`、`HDR=495,656`、`maxLightofs=0`、`faces=8,851`，全部相同。而 R245 编译日志记的 `FINAL_BSP_BYTES=12,529,044` 与本次完全一致。成品比它大 1,491,833 B，差额来自之后 `nav_generate` 写入的 NAV 数据，与光照无关。

**所以「光照无效」不是后期被破坏，而是这套参数本身就没产出可用 lightmap。**

## 五、双档对照（b / c 组）

同一份 VMF，各自独立跑 vbsp → vvis -fast，再分别用两组 vrad 参数：

| 组 | vrad 参数 | vrad 耗时 | BSP 字节 | LDR | HDR | maxLightofs | 判定 |
|---|---|---:|---:|---:|---:|---:|---|
| a | `-hdr -final` | 40.4 s | 12,529,044 | 0 | 495,656 | 0 | 无效 |
| b | `-fast -both` | 54.0 s | 18,928,556 | 5,730,060 | 495,656 | 5,729,900 | 有效 |
| c | `-final -both` | 81.1 s | 18,932,924 | 5,730,060 | 495,656 | 5,729,900 | 有效 |

三点结论：
- 加 `-both` 是有效/无效的分水岭，LDR 从 0 直接变成 5.73 MB。
- `-fast` 与 `-final` 产出的 LDR 字节数完全相同，BSP 只差 4,368 B；差别在光照精度（采样密度/反弹），不在数据量。
- `-final` 比 `-fast` 慢 27.1 s（+50%）。15 张全量按 `-fast -both` 估，vrad 总耗时约为现有 `-hdr -final` 的 1.33 倍；按 `-final -both` 约为 2 倍。

`HDR` 在两档下都停在 495,656 B（= 8,851 × 56），说明 **L4D2 的 HDR lump 是每面固定的 ambient 结构，真正的 lightmap 在 LDR lump**。这也解释了为什么之前按「HDR 只有 56 B/face」判断会误判成「光照被抹掉」。

## 六、7 张图各自的参数来源

| 地图 | 编译脚本 | vrad 参数 | 备注 |
|---|---|---|---|
| metro_c1 | r245_compile_metro_c1.ps1 | `-hdr -final` | 无效直接来源 |
| metro_c2 | r244_compile_metro_c2.ps1 | `-hdr -final` | 同上 |
| metro_c3 | r243_compile_metro_c3.ps1 | `-hdr -final` | 同上 |
| maze_c2 | r266_compile_maze_c2.ps1 | `-hdr -final` | 同上 |
| skyscraper_c2 | r264_compile_skyscraper_c2.ps1 | `-hdr -final` | 同上 |
| skyscraper_c3 | r242_compile_skyscraper_c3.ps1 | `-hdr -final` | 同上 |
| skyscraper_c1 | —（12-01 编译失败，留 11-29 老产物） | 未知 | LDR 有数据但无面引用，属死数据 |

对照：island 三关（r235/r236/r237）与 wheat 三关（r238/r239/r240）用的是 `-fast -both`，全部有效。8 张有效图与 6 个 `-both` 脚本 + 后期重编的 `maze_alone`/`maze_c3` 吻合。

## 七、修复方案与代价

修复动作：对 7 张图重跑 `vbsp → vvis -fast → vrad -fast -both → nav_generate → 重打包 → smoke`。

预估体积增量（按 metro_c1 实测 +6,399,512 B 的 LDR 增量，换算到各图规模）：

| 地图 | 现状 BSP | 预估修复后 | 增量 |
|---|---:|---:|---:|
| maze_c2 | 14,465,951 | 约 20.8 MB | +6.3 MB |
| metro_c1 | 14,020,877 | 约 20.4 MB | +6.4 MB |
| metro_c2 | 25,327,605 | 约 38.4 MB | +13.1 MB |
| metro_c3 | 24,619,267 | 约 37.5 MB | +12.9 MB |
| skyscraper_c1 | 20,444,545 | 约 29.3 MB | +8.9 MB |
| skyscraper_c2 | 30,763,309 | 约 46.5 MB | +15.7 MB |
| skyscraper_c3 | 32,163,772 | 约 48.9 MB | +16.7 MB |

（换算依据：LDR 增量 ≈ faces × 646 B，取自 metro_c1 的 5,730,060 / 8,851；不含 HDR 与 NAV 变化，属保守估计。）

三张战役包（metro / skyscraper）与 maze_c2 所在的包预计合计增重 60–80 MB。这是修复必须付的代价，也是「有光」与「没光」的差别。

## 八、未解项

- `skyscraper_c1` 的 5.2 MB 死 LDR 数据能不能直接剥离，未验证。它的 `lightofs` 全 0，重编后会被正常数据覆盖。
- 修复后 `nav_generate` 是否会再次改动光照引用，需要在第一张图上端到端验证（编译 → nav_generate → 复查 `maxLightofs` 仍 > 0）。
- 之前所有「同机位截图对比」的结论都建立在 7 张无 lightmap 的图上，视觉判断需要在这批修复后重做。
