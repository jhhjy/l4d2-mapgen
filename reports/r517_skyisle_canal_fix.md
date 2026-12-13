# R517 skyisle 水渠材质核对与修复

> 验收项：用户要求「skyisle 水渠材质名逐条核对 `left4dead2\materials\` 下 VMT 是否存在，不存在就换并记录替换表」
> 本轮结论：**不存在"材质名写错"，全部材质名都能在游戏资源里查到**；真正的问题是**水渠笔刷从来没被写进 VMF**，导致图上根本没有水。已定位根因并改掉生成器。

## 1. 核对结果（实测，不是目检）

工具：`tool\r517_material_check.py`（新写）
查法：`side` 块里的面材质 → 先判 loose 真文件 `left4dead2\materials\...`，再查 `pak01_dir.vpk` 内的 VMT 索引。

| 对象 | VMF 数 | 去重材质数 | 缺失 | 原始 JSON |
|---|---|---|---|---|
| 15 图定版（`_r511\build_final\<campaign>\*.vmf`） | 15 | 11–38 每图 | **0** | `D:\L4D2_Work\_r517\mat_check_15.json` |
| skyisle 修复版三关（`_r517\skyisle\*.vmf`） | 3 | 11 每图 | **0** | `D:\L4D2_Work\_r517\mat_check_skyisle_all.json` |
| skyisle 旧版（`R474_art\skyisle`、`R480_gen\skyisle`） | 4 | 10 每图 | **0** | `D:\L4D2_Work\_r517\mat_check_skyisle.json` |

skyisle 现用 10 个材质名（旧版，实测全部存在）：`concrete/concrete_floor_01`（VPK）、`concrete/concretewall007a`（VPK）、`coord2map/clouds_drift`（loose）、`coord2map/clouds_drift2`（loose）、`coord2map/rock_cliff`（loose）、`nature/ground_grass02`（VPK）、`plaster/plaster_ext_03`（VPK）、`tools/toolsnodraw`、`tools/toolsskybox`、`tools/toolstrigger`（均 VPK）。

## 2. 那为什么"水渠没水"——根因不是材质名

两条硬证据：

1. **三关 VMF 里水材质引用数 = 0**。`ocean_flat` 在 `all15_skyisle_r474s_c1/c2/c3` 与 `r480b_c1` 中出现次数都实测为 **0**（`Select-String` 全文件计数），而生成器 `gen_skyisle.mjs` 的水渠代码明明给 `top` 赋了 `MAT.water`。
2. **笔刷高度被栅格吸附成 0**。旧代码水渠盒 `z` 从 `t.z-8` 到 `t.z+4`，而台地高度 `TIER` 是 `96 / 192 / 288`，全是 16 的整数倍；`snap()` 是 `Math.round(v/16)*16`：
   - `snap(96-8)=snap(88)=96`，`snap(96+4)=snap(100)=96` → 两端同为 96，**高度 0**；
   - `lib/vmf.mjs` 的 `prism()` 里，零高度盒子的侧面三点共面、`side()` 判不出平面返回 null，`kept.length < 4` → `return null`，笔刷被**静默丢弃**。
   所以水渠从来没进过图，台上只剩石栏，看起来就是"水渠坏了 / 材质名不对"。

附带发现：`materials/coord2map/ocean_flat.vmt` 是生成物（loose，在游戏目录里），但**同目录没有 `ocean_flat.vtf`**（实测 `loose无`）。就算笔刷写进去了，进游戏也是粉黑格。这条是"材质名可用但材质不完整"的典型。

## 3. 修法（已改，已在生成器里）

改 `tool\gen_skyisle.mjs`：

- 水渠改成**台面上抬起的引水槽**（不再尝试在十二边形台地开槽——R354 已经踩过"非凸多边形导致 leak"）：槽壁 48 高、厚 16、净宽 96，水体 z 取 `t.z+16 … t.z+32`，全部是 16 的整数倍，吸附后高度恒为 16。
- 水体改走 **`func_water_analog` 笔刷实体**，材质换成官方流动水 `liquids/water_milltown_m2`（实测该 VMT 在 VPK 内，着色器是 `Water`，不是不透明贴图）。
- `MAT.water` 的旧值 `coord2map/ocean_flat` 作废（注释写在原位，说明为什么换）。

### 替换表

| 位置 | 旧值 | 新值 | 依据 |
|---|---|---|---|
| `MAT.water`（gen_skyisle.mjs:71 附近） | `coord2map/ocean_flat` | `liquids/water_milltown_m2` | 旧值只有 vmt 无 vtf（实测），新值在 `pak01_dir.vpk` 内、`Water` 着色器 |
| 水渠笔刷 | 世界笔刷（零高度，被丢弃） | `func_water_analog` 笔刷实体 + 槽壁石盒 | Source 水面必须是有 Water 着色器的笔刷实体 |

## 4. 编译验证

`all15_skyisle_r517fix_c2` 重新生成后直接过 vbsp：

- `vbsp exit=0`，耗时 1 s，`bsp=824,452 B`（`D:\L4D2_Work\_r517\skyisle\all15_skyisle_r517fix_c2.bsp`）
- 关键行：`Water found with no water_lod_control entity, creating a default one.` —— 说明 vbsp **真的识别到了水体**（旧版从来没有这行）
- 无 leak、无 `Brush N: no visible sides`
- VMF 内 `func_water_analog` 实体数：**8 个**（2 层 × 2 方向 × 2 条槽），材质核对 11 个去重材质、缺失 0

c1/c3 已用同一版生成器重出到 `D:\L4D2_Work\_r517\skyisle\`（各 1,230 次面材质引用、去重 11、缺失 0），**尚未跑 vvis/vrad/冒烟/实拍**。

## 5. 写工具时踩到的两个坑（都已在代码里注明）

1. `srctools.filesys.FileSystemChain` 遇到不存在文件时抛的是 `NotImplementedError`，链不会继续查下一层 → 第一版核对脚本把 **全部材质判成 MISS**。改成"先判 loose 真文件，再单独查 VPK"。
2. 全文件正则 `"material" "..."` 会把 **`func_breakable` 的整数键**当成贴图名（该键是 0–11 的碎块材质枚举），于是 maze c1/c2 被误报 `materials/1.vmt`、`materials/4.vmt` 缺失。改成只取 `side` 块内的 material 后，15 图缺失归 0。

## 6. 没做到的（如实列）

- skyisle 三关的 vvis / vrad / HDR 补齐 / game lump 闸门 / 冒烟 / C5 实拍**都没做**：游戏实例当前被光影修复批次独占，不能并发。
- 定版目录 `R480_gen\skyisle` 里的旧 VMF/BSP **没有替换**，修复版现在只落在 `_r517\skyisle`。
- 游戏目录里那个无 vtf 的 `materials\coord2map\ocean_flat.vmt` 还在（属遗留垃圾，建议走 `tool\recycle_delete.ps1` 清掉，本轮未动）。
- 抬起的引水槽只有 48u 高、玩家跨得过去，但与「台地边缘下沉水渠」的美术预期不完全一致；真要下沉就得把台地拆成环，那是另一轮几何改造。

信心指数：**7/10**。扣分：① 修复后只过了 vbsp，还没跑完整链路和进图；② 抬高水槽与原美术意图有偏差；③ 旧定版目录未替换。

产物路径：
- 报告：`reports\r517_skyisle_canal_fix.md`
- 修复版 VMF/BSP：`D:\L4D2_Work\_r517\skyisle\all15_skyisle_r517fix_c{1,2,3}.vmf` / `..._c2.bsp`
- 材质核对 JSON：`D:\L4D2_Work\_r517\mat_check_{15,skyisle,skyisle_all}.json`
- 工具：`tool\r517_material_check.py`
