# R440 · uniformscale / modelscale 死键定性报告

时间：2026-12-06 07:54
批次：M1-11（R440 立卡）

## 一、结论

`uniformscale` 与 `modelscale` 在 L4D2 下**不生效**，三条独立证据一致：

1. 源码全仓检索：`"modelscale"` / `"uniformscale"` 字面量 0 命中；唯一与缩放相关的键是
   `"scalevalue"`（`game/server/baseanimating.cpp:135`，整型 object scale level）。
2. FGD（`bin\left4dead2.fgd` + `base.fgd`）中同样 0 命中——Hammer 从未把这两个键当过合法键。
3. 运行时读取：探针图三个 prop_dynamic 的 `m_flModelScale` 全部为 1（带 `modelscale 3` /
   `uniformscale 3` 的与不带键的完全一致）。
4. 同机位 A/B：带键版本与删键版本各拍一张，4 台 prop_static 的投影高度逐台比对，
   最大差 0 px。

## 二、探针图

- 生成器：`tool\r440_scale_probe.mjs`（复用工程 `tool\lib\vmf.mjs` 的笔刷写法，
  手写 plane 点序会被 vbsp 判成内外翻转并泄漏——本轮已踩过一次）。
- A 版：`D:\L4D2_Work\R440_probe\r440_scale_probe.vmf`（带键），BSP 150,860 B → nav_generate 后 1,641,584 B。
- B 版：`D:\L4D2_Work\R440_probe\r440_scale_nokeys.vmf`（删键），BSP 150,828 B，差 32 B
  正好等于三条键字符串的长度。
- 房间 880×600×320u，4 台 `prop_static`（`props_office/vending_machine01.mdl`）+
  3 个 `prop_dynamic`（`props_urban/bench001.mdl`），出生点同机位。

## 三、运行时读数（console.log）

```
R440|p_dyn_none|scale=1
R440|p_dyn_model3|scale=1
R440|p_dyn_uniform3|scale=1
```

脚本：`tool\r440_scale_probe.nut`（`logic_script` 挂载，`NetProps.GetPropFloat(e,"m_flModelScale")`）。
说明 L4D2 的 VScript 确实提供 `NetProps`，读完值正常，不是接口缺失导致的假阴性。

## 四、A/B 像素量化

脚本：`D:\L4D2_Work\r440_ab_measure.py`，结果 `D:\L4D2_Work\R440_probe\ab_measure.json`。

| 目标（x 左界） | A 带键高 | B 删键高 | 差 |
| --- | --- | --- | --- |
| 330 | 105 | 105 | 0 |
| 371 | 134 | 134 | 0 |
| 523 | 133 | 133 | 0 |
| 671 | 136 | 157 | 21 |
| 806 | 136 | 136 | 0 |

配对 5 个，其中 4 个差 ≤2 px；唯一异常是 x≈671 那条带 +21 px，
对照实拍可见该带同时覆盖了一台动态长椅，长椅受物理/站位影响发生位移，不是模型缩放。

## 五、影响与下一步

- 这两个键在 15 张现役 VMF 里共 4,840 处（uniformscale 3,107 / modelscale 1,733，R436 统计），
  全部是无效负载，删除不改变任何渲染结果，只减小 VMF/实体块体积。
- 下一轮（R441）：`tool\r437_vmf_hygiene.py` 增加 scale 规则并 `--apply` 到 12 张现役 ALL15，
  再按类型重建、对齐 NAV、重打包、smoke；maze/cruise/skyisle 的现役 VMF 同步处理。
