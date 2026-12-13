# R291 轮报告：再修 5 个模型路径，并查清"道具凭空消失"的第三类原因

日期：2026-12-02 17:05–17:30（Asia/Shanghai）｜执行环境：`client:<redacted>`

## 1. 本轮改动（只动 `tool\coord2map.mjs`，共 12 处）

延续 R290 的思路：把源码里指向不存在模型的路径换成 VPK 里确实存在的。5 组替换、12 处：

| 原路径 | 新路径 | 处数 | 依据 |
|---|---|---|---|
| `models/props_junk/wood_crate001a.mdl` | `.../wood_crate002a.mdl` | 8 | VPK 里 001a 只剩 chunk01~09 碎块，整箱只有 002a |
| `models/props_urban/street_lamp01.mdl` | `models/props_downtown/street_lamp01.mdl` | 1 | 同款路灯在 props_downtown 下 |
| `models/props_urban/bollards_512.mdl` | `models/props_street/bollards_512.mdl` | 1 | 系船柱在 props_street 下 |
| `models/props_urban/mall_pot_large01.mdl` | `models/props_foliage/mall_pot_large01.mdl` | 1 | 花盆在 props_foliage 下 |
| `models/props_plants/plantairport01_dead.mdl` | `models/props_plants/claypot03.mdl` | 1 | 全库搜不到 plantairport 同族，改用已验证的陶盆植物 |

- 文件 554,456 → 554,452 B（前四组净 +6，最后一组 −10）；
  CRLF 仍是 9,373、纯 LF 0；`node --check` 退出码 0。
- 改前备份：`D:\L4D2_Work\R291_backup\coord2map.mjs`（554,456 B / SHA256 `E97B324C…3FCB8`）。
- 全量复扫：源码里 168 个不同模型路径，只剩 1 个"缺失"——
  `models/props_foliage/wheat_field_s01.mdl`。这个**不是缺失**：它在
  `left4dead2\addons\overgrowth_assets.vpk` 和 `wheat_campaign.vpk` 里，
  是项目自己的附加包资产，扫描工具只看 `pak01_dir.vpk` 所以误报。

## 2. 验证（highrise 三关，只编译 c1 一张）

生成：`-Type highrise -Name r291_paths -Radius 110`，18 秒出 3 个 VMF
（4,290,931 / 4,674,321 / 4,536,020 B）。

编译：`vbsp.exe -game <...>\left4dead2 r291_paths_c1.vmf`，**退出码 0，5 秒**，
BSP `4,292,768 B`。日志 `D:\L4D2_Work\R291_e2e\r291_paths_c1.log`（2,002 B）：

- `LEAK` 0，`FATAL` 0，`Warning` 0
- 本轮修好的路灯：VMF 里 26 处，vbsp **没有为它报任何错**，说明路径确实通了
- 仍有 3 条模型错误，但**换了一个原因**（见下）

中间踩了个坑：第一次用 `Start-Process -ArgumentList @('-game',$game,$vmf)` 调 vbsp，
`$game` 路径里有空格没被引号包住，vbsp 直接报 `Unable to find gameinfo.txt`、退出码 1。
改成 PowerShell 直接调用 `& $vbsp '-game' $game $vmf` 就正常了。这条记下来，
以后调 Source 工具别用 `Start-Process` 传带空格路径。

## 3. 新发现：3 个模型只能做动态实体，被 vbsp 直接删掉

c1 日志原文：

```
Error! prop_static using model "models/props/de_prodigy/wood_pallet_01.mdl",
        which must be used on a dynamic entity (i.e. prop_physics). Deleted.
Error loading studio model "models/props/de_prodigy/wood_pallet_01.mdl"!
（plasticcrate01a、wood_pallet_debris_01 各一条，格式相同）
```

意思是：这三个模型在 QC 里没编 `$staticprop`，**只能当 `prop_physics` 用**。
生成器把它们和别的模型混在同一个 `prop_static` 列表里批量摆，vbsp 一律删除。

c1 里被删的数量：托盘 22 处、塑料箱 22 处、托盘碎片 17 处 —— 一张图 61 件近景杂物凭空消失。
这就是"广场/街面看着空"的一部分真因。

**顺带查清了 15 图为什么一直没这些东西**：`coord2map.mjs` 本身有编译回环
（L8716）会自动把这些模型整体剔除并写进 `tool/lib/material-blocklist.json`，
但战役构建器 `build_type_campaign.ps1` 传了 `--no-auto-clean`，回环没生效——
所以不是没生成，是每次编译都被静默删掉。

**同时解答了 R290 的疑问**：R290 说"island 三关托盘 0 次"，本轮 highrise c1 里托盘 22 处，
证明生成器确实会摆托盘；R290 那三关为 0 属于当轮随机/裁剪，与本轮无关。
（仍没查透，但已不影响结论：托盘摆出来也会被 vbsp 删。）

## 4. 资源与清理

- 内存：构建前后 5.59 GB → 5.56 GB（总 15.64 GB）
- 磁盘：C 126.8 GB / D 181.1 GB
- 残留进程：`left4dead2` / `vbsp` / `vvis` / `vrad` 全 0
- 清理：`.prt` 1 个 1,605,908 B；临时脚本 `r291_phycheck.py`
- 回收站 304 项，**只记录未代清**

## 5. 下一步

R292 首选：把 `wood_pallet_01`、`plasticcrate01a`、`wood_pallet_debris_01` 三个模型
从 `prop_static` 列表里拿出来，改成 `prop_physics`（保留外观），或换成静态可用的替代
（`props_crates/static_crate_40.mdl` 已在 15 图里当 prop_static 用了 149 次，是安全的）。
判据：highrise c1 再编译一次，日志里这 3 条 `must be used on a dynamic entity` 归零，
且 BSP 里能查到对应 static prop 数量。

次选：查清 island 三关托盘 0 次的随机原因（只读）。
排队：`clean_white_canopy.py` 位移面容错；wheat/maze 跑通编译；`vrad` 去 `-fast`。
