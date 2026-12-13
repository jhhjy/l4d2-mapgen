# 首图 BSP 加载失败根因：手写刷块非法导致世界包围盒退化成 ±99999

日期：2026-12-13　执行：主代理（OrganizerAgent）亲自实测

## 一、现象

`r517_rp5_first_takeover_c32` 起图时引擎报：

```
Map r517_rp5_first_takeover_c32 missing stringtable dictionary, don't ship this way!!!
Host_EndGame: Map coordinate extents are too large!!
```

对应源码 `engine\world.cpp:64`（`SV_ClearWorld`）：世界模型的 `mins/maxs` 任一轴越出 ±16384 即抛该句。

## 二、实测数据（本次全部为本机实读）

| BSP | 来源 | MODELS 段 model0 mins | maxs | vbsp rc |
|---|---|---|---|---|
| 3,989,732 B（maps 旧件） | 含 3 块手写接缝刷 | (-99999,-99999,-99999) | (99999,99999,99999) | 0 |
| 3,989,940 B（repo 18:54 件） | 同上 | (-99999,-99999,-99999) | (99999,99999,99999) | 0 |
| 对照：剔掉 3 块刷 | `_runs\r521_nav\r521_c32_noins.bsp` | (-4321,-4321,-416) | (4321,4321,6944.5) | 0 |
| 旧一轮 p0_seq | 无这 3 块刷 | (-4321,-4321,-416) | (4321,4321,6944.5) | — |
| 修复后 | `_runs\r521_nav\c32_tplfix.bsp`（4,001,200 B） | (-4321,-4321,-416) | (4321,4321,6944.5) | 0 |

逐块甄别（每次只保留一块刷，其余剔掉）：`only_s2` / `only_s1` / `only_s3` 三次都得到 ±99999，
说明**三块刷各自都会把世界包围盒打成哨兵值**，不是某一块的偶发问题。

## 三、根因定位

1. vbsp 日志（`rp5_takeover\r517_rp5_first_takeover_c32.log`，L232–240）紧跟 `Loading ...vmf` 之后出现
   `Brush 12808: no visible sides on brush`（每块刷 3 次，12815/12822 同理）。
   该告警出现在**刷面装载阶段**，表示该刷六个面全部被判为「不可见」，刷构建失败。
2. 手写刷块的外法线方向是对的（`tool\r521_brush_norm.py` 逐面核算：三块刷共 18 面，
   指内面 0，法线分别为 ±X/±Y/±Z 各一），所以不是朝向翻转的老问题。
3. 空域对照实验（`tool\r521_void_test.py`）：把「手写 6 面盒」和「既有世界刷 id=2 的平移克隆」
   一起放进地图外的空气里编译——
   - 手写盒 900001：仍然报 `no visible sides on brush`；
   - 既有刷克隆 900101：**零告警**。
   → 结论：不是位置被吃掉，而是**手写平面点序/写法不合 vbsp 口味**，刷被判非法。
4. 非法刷进入世界刷列表后，vbsp 把它的包围盒按哨兵值 ±99999 计入世界范围，
   于是 model0 越界，引擎 `SV_ClearWorld` 直接 `Host_EndGame`。此前所有 42 B 空网都是这个后果——
   地图根本没加载成，`nav_generate` 无事可做。

## 四、修复办法（`tool\r521_brush_tpl.py`）

不再手写平面点，改为**以图内已有的合法 6 面轴向刷（id=386）为模板**：

- 记录模板每个平面点在各轴上是取模板包围盒的 min 还是 max；
- 把该「min/max 标记」套到目标盒的 min/max 上重新生成点坐标；
- 这是正交正比例仿射变换，面序、法线方向、绕向全部原样保留，几何必然合法。

结果：

- `no visible sides` 告警 **9 → 0**；
- 世界包围盒回到 (-4321,-4321,-416) … (4321,4321,6944.5)；
- vbsp rc=0，BSP 4,001,200 B（已装 `left4dead2\maps\r517_rp5_first_takeover_c32.bsp`）；
- 三块刷落地坐标（z 取整以避免小数吸附）：

| 刷 | id | x | y | z | 材质 |
|---|---|---|---|---|---|
| S2_step | 12808 | -3000…-2988 | 1900…1925 | 1400…1547 | concrete/concrete_floor_01 |
| S1_platform | 12815 | -1910…-1846 | 1125…1175 | 2369…2420 | concrete/blacktop_ext_02 |
| S3_tread | 12822 | -1450…-1425 | 975…1000 | 2400…2440 | concrete/blacktop_ext_02 |

## 五、连带影响（同批别的腿也中招）

兄弟会话的画面腿用 UV 修复后的同一份几何重编了 `r529_first_uvfix`，起图时报**同一句**
`Map coordinate extents are too large!!`（console.log 19:18:14 段）。
原因是那份 VMF 里同样带着这三块非法刷。**凡是从这份 c32 VMF 派生的图，都必须改用模板法重写这三块刷后再编**。

## 六、复现与验收命令

```powershell
# 1) 读世界包围盒（model0 前 24 字节 = mins/maxs 六个 float）
py -3 -c "import srctools.bsp as B,numpy as np;b=B.BSP(r'<bsp>');b.read();LM=b.lumps[B.BSP_LUMPS.MODELS].data;print(np.frombuffer(LM[:24],'<f4').round(1))"

# 2) 逐块甄别（哪块刷把包围盒打成 ±99999）
py -3 tool\r521_brush_blame.py

# 3) 空域对照（手写块 vs 既有刷克隆）
py -3 tool\r521_void_test.py

# 4) 模板法重建三块刷 + 重编 + 自检
py -3 tool\r521_brush_tpl.py
```

验收判据：`no visible sides` 告警 = 0，且 model0 mins/maxs 落在 ±16384 内。
