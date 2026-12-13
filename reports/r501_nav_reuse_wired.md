# R501 · NAV 复用接入流水线（同名端到端已通，BSP 与 NAV 双字节一致）

- 时间：2026-12-10 21:48–22:00（Get-Date 实取）
- 性质：G-10 验收①（分流器存在且 DryRun 通过）+ ②（一张图走完整链后与定版 SHA 相同）
- 全程离线，未启动游戏。

## 交付

`tool\nav_reuse_or_generate.ps1` —— 编译完 BSP 之后的第一道分流：

1. 调 `r499_nav_reuse_decide.mjs` 判定（22 个几何 lump 白名单 + NAV 相关实体）
2. 判 REUSE → 调 `r499_bsp_graft_pak.mjs` 原位移植旧 pak
3. 复写 `.nav`，只改头 offset 12 的 `bspSize`（数据区一个字节不动）
4. 自检 magic 与 bspSize，通过才输出 `REUSE_OK`
5. 判 NEED → `exit 3`，交回 `nav_generate_map.ps1`

退出码：0 复用成功 / 3 必须跑 navgen / 2 参数或前置错误。

## 同名端到端验证（决定性的一次）

输入：r497 定版 BSP（12,005,088 B）+ r497 编译产物（10,513,300 B）

```
REUSE_OK
产物：all15_cruise_r497_c1.bsp  12,005,088 B
     all15_cruise_r497_c1.nav    935,775 B
```

| 比对项 | 结果 |
|---|---|
| BSP SHA256 vs 定版 | **True** |
| NAV SHA256 vs 定版 | **True** |
| NAV 头 bspSize | 已等于新 BSP 大小，无需改 |

即：**不启动引擎，产出的 BSP 与 NAV 与跑过 nav_generate 的结果完全相同**，不是"近似"，是逐字节。

## 跨名移植被拒（新增的守卫）

第一版测试我拿 r496 的 pak 移植到 r497 的编译产物，大小对得上但 SHA 不同。原因：pak 里带**以地图名命名的条目**（`s/<map>/…` 的 cubemap 补丁 vmt），搬家后名字对不上。

据此在分流器加了硬守卫：`-Map`、`-PrevBsp`、`-NewBsp` 三者的文件名主干必须一致，否则 `exit 2` 并说明原因。反向验证已跑：跨名请求被正确拒绝；同名请求正常通过。

这条限制在实际流水线里天然满足——我们每轮编译的都是同一张图的同名产物，版本号只用在归档目录上。

## 顺带修掉的一个 PowerShell 坑

`0xFEEDFACE` 超过 `Int32` 上限，`-ne 0xFEEDFACE` 在 PS 里会被当成负数比较，导致合法 NAV 被判成"magic 异常"。改成 `[uint32]4277009102` 后正常。

## 现状与剩余

- G-10 验收① ✅ 分流器存在、语法 0 error、DryRun 通过
- G-10 验收② ✅ 同名端到端 BSP/NAV 双字节一致
- G-10 验收③ ⬜ 还没接进 `build_all_15maps.ps1`，也没跑过"一次全 15 图构建里 navgen 启动次数 = 几何变更图数"

下一步：把分流器挂到构建脚本的编译段之后，跑一次全员构建，统计 `NAV_REUSE` 与 `NEED_NAVGEN` 的计数。
