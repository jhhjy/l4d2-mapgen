# R494 · vrad 质量档 A/B（光影主线的第一步：先排除「烘焙精度」这个嫌疑）

- 时间：2026-12-10 20:29–20:38（本地实机，Get-Date 实取）
- 目的：用户问「光影问题能否解决」。第一个要排除的假设是——画面平是不是因为 vrad 一直跑 `-fast`（关掉光线反弹与超采样）。
- 做法：`tool\gen_cruise.mjs` 新增 `--lightq fast|final`，final = `vrad -final -bounce 2 -both`；同一份几何、同一套实体，只换 vrad 参数，编译出 `all15_cruise_r494_c1`，NAV 后用同一套七机位实拍。

## 结论（先说结果）

**vrad 质量档不是瓶颈。** 换成 final 后：

| 指标（r489_measure，1280×720） | r493 fast 基线 | r494 final | 差值 |
|---|---|---|---|
| S3_aerial deck（420,200)-(880,232) | 57.6 | 60.2 | **+2.6** |
| S1_waterline deck | 91.1 | 90.7 | −0.4 |
| S2_open_sea deck | 119.9 | 119.8 | −0.1 |
| S2 sea | 85.3 | 84.9 | −0.6 |
| S3 band | 9px | 9px | 0 |
| hull ratio（S3） | 0.62 | 0.60 | −0.02 |

**烘焙确实重算了，不是空转**：两份 BSP 的 LUMP_LIGHTING（offset 长度 3,840,176 相同）sha256 前 16 位
`af2d9ff26229a042`（fast） vs `534b256fe78bc938`（final），LUMP_LIGHTING_HDR（lump 53，同为 3,840,176 B）同源。
lightmap 分辨率（luxel 数）没变，只有烘焙值变了 → 说明 final 只改了「怎么算同一批 luxel」，没改密度。

换来的观感差异在 S7_deck 机位肉眼几乎看不出（两张图叠一起只有栏杆边缘的海面高光略有差别）。
所以：**继续加 vrad 精度没有收益**，画平的根因在光照设计（环境光:太阳配比、天空盒、材质），不在烘焙。

## 产物

- BSP：`D:\L4D2_Work\R494_gen\all15_cruise_r494_c1.bsp`（10,510,976 B，生成时）
- 工程侧：`maps\all15_cruise_r494_c1.bsp` → nav_generate 后 12,002,724 B；`maps\all15_cruise_r494_c1.nav` 935,775 B
- NAV 报告：`reports\navgen_all15_cruise_r494_c1_20261210-202908.json`（第一遍 BSP 被改写 1,491,748 B，自动重跑第二遍对齐；两遍 nav_pass，双端同哈希 True）
- 实拍：`D:\L4D2_Work\shots\r494_final_c1\frames\S1..S7`（七机位）
- 代码：`tool\gen_cruise.mjs` 第 1218–1242 行 `--lightq` 开关 + vrad 参数分支

## 附带的两个发现

1. **navgen 会改写 BSP**（本次 1,491,748 B），所以「首遍 NAV 与最终几何错配」是常态，脚本自动补第二遍是对的——这也解释了用户问的「NAV 为什么老不干净」里至少一半：不是失败，是两遍才收敛。
2. 实拍 console 末尾有 `CModelLoader::Map_IsValid: No such map 'maps/wheat_c2.bsp'` / `map load failed: wheat_c2`：换关触发器在 c1 末尾指向了 wheat_c2（战役链残留），不影响本图观感，但换关链需要单独核一次。
