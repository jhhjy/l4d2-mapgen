# R289 轮报告：修掉 5.1 中断，island 首次跑通三关编译

日期：2026-12-02 16:15–16:25（Asia/Shanghai）｜执行环境：`client:<redacted>`
本轮只改 1 个文件（构建器），未改任何地图几何、未打包、未安装、未启动游戏。

## 1. 本轮改动

**文件**：`tool\build_type_campaign.ps1`（23,524 → 24,969 B）

**问题**：该脚本 L48 设 `$ErrorActionPreference = 'Stop'`。Windows PowerShell 5.1 在这个偏好下，
会先把原生命令写入 stderr 的内容包装成 `NativeCommandError`，再按"终止错误"处理。
`coord2map.mjs` 会往 stderr 打一句诊断 `EXTRA_LEN 0`，于是整批构建在写完第一关 VMF 之前就中止。

首跑证据（16:16:04 起，6 秒退出）：

```
node.exe : EXTRA_LEN 0
At ...\tool\build_type_campaign.ps1:276 char:13
+             & $Node @argv 2>&1 | ForEach-Object { Write-Host $_ }
    + CategoryInfo          : NotSpecified: (EXTRA_LEN 0:String) [], RemoteCommandError
```

主日志停在"海岛静态阴影：62 个 prop_static 补 disableshadows"，三关一个 BSP 都没出。

**修法**：新增 `Invoke-Native` 封装。调用外部程序期间临时把 `$ErrorActionPreference` 降为
`Continue`，把 stdout/stderr 合并转发到日志，退出码通过返回对象交回调用方判断；
`finally` 里恢复原偏好，不影响调用方语义。替换全部 5 处外部调用：

| 位置 | 调用 | 改后 |
|---|---|---|
| L224（迷宫分支） | `python <脚本>` | `Invoke-Native -Exe 'python' -Argv @($py)` |
| L254 | `vbsp.exe` | `-Capture -Quiet`，错误行仍可取回用于报错 |
| L262 | `vrad.exe -fast` | `-Quiet`，输出丢弃 |
| L311（coord2map 分支） | `node coord2map.mjs` | 输出转发，退出码取自返回值 |
| L488（打包） | `vpk.exe .` | 同上 |

校验：5.1 `[Parser]::ParseFile` → **ERRORS=0**；`^\s*&` 残留调用只剩封装函数内部两行。

## 2. 验证结果

命令（用 **Windows PowerShell 5.1** 跑，即桌面启动器 `地图生成器.exe` 实际调用的解释器）：

```
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tool\build_type_campaign.ps1 ^
  -Type island -Name r289_e2e -OutDir D:\L4D2_Work\R289_e2e -Radius 0 -Compile
```

| 关卡 | VMF | BSP | 状态 |
|---|---|---|---|
| r289_e2e_c1 | 11,792,189 B | 11,085,672 B | OK |
| r289_e2e_c2 | 12,028,635 B | 11,597,620 B | OK |
| r289_e2e_c3 | 12,159,609 B | 11,640,496 B | OK |

- 耗时：16:17:35 → 16:19:40，**125 秒**（三关串行，单进程）。
- 主日志 `leak|LEAK` **0 命中**；三张 vbsp 日志均无 LEAK。
- 预算占用（vbsp 自报）：brushes 400/480/554 上限 8192（4.9%–6.8%），brushsides 3,812–5,013 上限 65,536。
- 报告：`reports\r148_campaign_r289_e2e.json`，`compile=true`、`radius=110`、三关 `status=OK`。
- 一次多余启动：16:18:47 有第二个进程在 VMF 守卫处（"已存在，拒绝覆盖"）立即退出，
  未编译任何一张，未产生副作用；正式那次全程单进程串行。

## 3. 同轮查出的两个新缺陷（未在本轮修）

### 3.1 生成器用了 L4D2 不存在的模型（P0，下轮首选）

三关 vbsp 日志各报 4 条：

```
Error loading studio model "models/props_de_prodigy/concretebags.mdl"!
Error loading studio model "models/props_de_prodigy/concretebags2.mdl"!
Error loading studio model "models/props_de_prodigy/concretebags3.mdl"!
Error loading studio model "models/props_de_prodigy/wood_pallet_01.mdl"!
```

核查：游戏侧 `left4dead2\models\props_de_prodigy\` **目录不存在**，四个模型全部 `Test-Path=False`。
`props_de_prodigy` 是 Portal 2 的素材集，L4D2 没有。

影响：
- 生成器每图注入 14 / 16 / 16 处这种引用 → 进游戏这些道具**静默不渲染**（不是报错崩，是消失）。
- 15 图现有 VMF 里同样累计用到：`concretebags` 70 次、`concretebags2` 49 次、`concretebags3` 50 次、
  `wood_pallet_01` 21 次（扫 39 份 VMF 统计）。也就是说沙袋堆/托盘在这些图里一直是空的。

替代候选（从项目内 232 个已用模型中筛，均已被现有地图使用过）：
- `props_junk/wood_pallet001a.mdl` —— 已用 57 次，最接近原 `wood_pallet_01`。
- `props_crates/static_crate_40.mdl`（149 次）、`props_junk/wood_crate001a.mdl`（16 次）可作水泥袋替代。

源码位置：`tool\coord2map.mjs` L7525-7527（三个 concretebags）、L7661（wood_pallet_01）。

### 3.2 白色顶板清理脚本在 island 崩

```
⚠ 白色顶板清理跳过：Command failed: python ...\tool\clean_white_canopy.py ...r289_e2e_c3.vmf ...
ValueError: Displacement array for triangle_tags in side 7, row 0 must have a length of 16, not 18!
```

R287 修的"路径拼接"确实生效了（脚本被找到并执行），但脚本本身假定位移面每行 16 个元素，
island 的地形出现了 18 个，于是抛异常、整张图的清理被跳过。需要加容错（跳过长度不符的面，或按实际长度处理）。

## 4. 资源与清理

| 项 | 值 |
|---|---|
| 可用内存（构建前 → 后） | 6.14 GB → 5.44 GB（总 15.64 GB） |
| 磁盘可用 | C 126.7 GB / D 181.3 GB |
| 残留进程 | `left4dead2` / `vbsp` / `vvis` / `vrad` 均 0 |
| 清理 `.prt` | 3 个，合计 2.74 MB（可再生成） |
| 回收站 | 287 项，**只记录未代清**（按用户此前明确说明"我会清理"；且本进程未提权，Clear-RecycleBin 在本机为空操作） |
| 改前备份 | `D:\L4D2_Work\R289_backup\build_type_campaign.ps1` |

## 5. 下一步

**R290 首选**：把 `coord2map.mjs` 里 4 个不存在的 `props_de_prodigy` 模型换成项目内已验证模型
（`props_junk/wood_pallet001a.mdl` 等），再单图编译确认 vbsp 不再报 `Error loading studio model`。
这比继续扩类型更有价值——现在每张新图都会带 14–16 个隐形道具。

**次选**：`clean_white_canopy.py` 加位移面容错。
**排队**：wheat / maze 两类跑通编译；`vrad` 从 `-fast` 升到正式光照。
