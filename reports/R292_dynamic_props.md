# R292 三个「凭空消失」的道具修好了

## 一句话

生成器里三个模型被 vbsp 判定只能做动态实体，却被当静态道具摆，每图被静默删掉 61 件。本轮把它们接到生成器已有的 `propEntity` 机制上改发 `prop_physics`，编译后 61 件全部进 BSP，日志零报错。

## 改动

文件 `tool\coord2map.mjs`，554,452 → 555,165 B，CRLF 9,373 → 9,384 根、纯 LF 仍 0，`node --check` exit 0。改前备份 `D:\L4D2_Work\R292_backup\coord2map.mjs`（554,452 B）。

一、`PHYSICS_ONLY_MODELS` 关键词表补三个模型并写中文注释：`wood_pallet_01`、`wood_pallet_debris_01`、`plasticcrate01a`。

二、三个直接写死 `prop_static` 的发射点改成走 `propEntity(模型)`，`solid` 按 `isPhysicsOnly` 在 6 与 2 之间选：地铁站厅 `_junk`（L3733）、广场近景 `_smallJunk`（L7683）、街面 `_junkModels`（L7737）。农场街景那处本来就走 `propEntity`，不用改。

## 一个更正（重要）

R291 判断「这三个模型没编 `$staticprop`」是错的。

新加的 `vpk_model_check.py --flags` 读 studiohdr 偏移 152 的 flags，三者都是 `0x00000011`，第 0x10 位（STUDIOHDR_FLAGS_STATIC_PROP）明明在。

真实表现是日志里两条成对出现：先是 `prop_static using model "X", which must be used on a dynamic entity (i.e. prop_physics). Deleted.`，紧跟一条 `Error loading studio model "X"!`。后者才是根因——vbsp 的模型加载器根本不收这类模型，唯一可用形态就是 `prop_physics`。

## 验证

生成：`build_type_campaign.ps1 -Type highrise -Name r292_paths -OutDir D:\L4D2_Work\R292_e2e -Radius 110`，18 秒出三关 VMF——c1 4,290,992 B / c2 4,674,371 B / c3 4,536,070 B。

编译：单独 vbsp 编 c1，退出码 0、5 秒、BSP 4,306,868 B（R291 同图 4,292,768 B，增 14,100 B）。

日志（`D:\L4D2_Work\R292_vbsp.log`，1,988 B 已逐行读过）：动态实体误用 0 条、`Error loading studio model` 0 条、LEAK 0、FATAL 0、Warning 0。

VMF 侧：`prop_static` 639 个、`prop_physics` 64 个；三个模型 22 + 17 + 22 = 61 处。

BSP 侧（新工具 `tool\bsp_entity_count.py`）：实体 lump 偏移 703,632、长 67,411 B、实体总数 402；`prop_physics` 64 个，三个模型 22 / 17 / 22 处，与 VMF 完全对上。`prop_static` 在实体文本里是 0——这是正常的，静态道具被烘焙进专门的静态道具 lump，不在 entity lump 里。

一点诚实说明：本轮 VMF 与 R291 不是同一个随机种子（c1 字节数差 61），所以是「同类结果复现」，不是严格同种子 A/B 对照。

## 风险

`prop_physics` 会参与物理模拟，落点朝向由引擎运行时解算。编译层只能证明「实体在、路径对、不被删」，证明不了「摆得好看、不抖、不穿地」。下一轮必须在游戏里实拍确认。

## 环境与清理

可用内存 6.62 → 6.56 GB；C 126.8 GB / D 181.1 GB。回收站 C 189 项 260,532,198 B、D 97 项 162,737,407 B——只记录未代清（用户说过自己清）。

删 `r292_paths_c1.prt` 1,605,908 B；删 4 个临时 py 探针和 1 个作废 ps1（Latin1 试错版）。vbsp / vvis / vrad / left4dead2 零残留。

## 踩坑记录

`coord2map.mjs` 是 UTF-8。用「Latin1 一字节对一字符」的通道做字节级替换时，原有中文能活着进出，但**新写进去的中文会被压成 `?`**（Latin1 装不下 U+4FEE 这类字符）。第一版就这么废了，回滚后改用 UTF-8 无 BOM 读写重做。以后改这个文件要么全程 UTF-8，要么新注释只写 ASCII。

## 下一步

游戏内实拍 highrise c1：确认 61 件托盘 / 塑料箱正常渲染、没有明显抖动或穿地；之后再补 c2 / c3 编译。
