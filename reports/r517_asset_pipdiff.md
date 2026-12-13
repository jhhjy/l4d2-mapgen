# r517_asset_pipdiff —— 任务2：pip 层试用（srctools / ValveSMD）与逐字节 diff 结论

日期：2026-12-13 ｜ 范围：仅 pip 试用 + 比对，不替换写盘层 ｜ 资产状态：已编译、未实机目视

## 0. 装包清单（只许这两个，其余未装）

| 包 | 版本 | 协议 | 用途 | 来源 |
|---|---|---|---|---|
| srctools | 2.7.0 | MIT | 既有（预装），本批仅读源码 + 试导出 | site-packages 已在 |
| ValveSMD | 1.0.2 | GPLv3 | **仅 SMD 语法校验，不进主链**，不用于写盘 | 本次 pip 安装 |

ValveSMD 传递依赖 pyparsing 3.3.3、future 1.0.0（包自带，非另行选型）。
未安装任何 Blender 插件（BleST/SourceOps/SourceIO/MCP 端口均未碰，未联网下插件）。

## 1. 源码钉死点一：SMD 头版本号 = `version 1`（原文依据）

- 写出：`srctools/smd.py:534` → `file.write(b"version 1\nnodes\n")`
- 解析：`srctools/smd.py:333` → `if version != b'1': raise ParseError(...)`（非 1 直接报错）

自研写盘头同样为 `version 1`，此项一致。

## 2. 源码钉死点二：轴向（Z-up / Y-up）原文依据

srctools `smd.py` 的 `export()`（532–597 行）**不做任何轴向重排**：
- 顶点位置原样写出 `vert.pos.x, vert.pos.y, vert.pos.z`（`smd.py:587`）；
- 法线原样写出 `vert.norm.x, vert.norm.y, vert.norm.z`（`smd.py:588`）；
- 全文件无 Y-up→Z-up 的分量交换代码，srctools 自身不声明 Z-up 或 Y-up，坐标透传调用方。

轴向由 QC 层声明，不由 SMD 烘焙：官方样例
`sdk_content/modelsrc/props_breakable/wood_railing001.qc:4` → `$upaxis y`，
对应 SMD 头注释 `// UPAXIS=Y`（Maya Y-up 导出，studiomdl 按 QC 的 $upaxis 转换）。
我方几何按 Z-up 建模（高度在 z），如未来引入 Y-up 源，必须在 QC 用 `$upaxis` 显式声明，不能靠 srctools 转。

## 3. 逐字节 diff（同一立方体 r517_cube，12 三角 / 36 顶点行，拓扑相同）

产物：
- 自研版 `D:\r517_staging\pipdiff\self_r517_cube.smd`（2696 B，与磁盘既有 cube.smd SHA256 完全一致，复现通过）
- srctools 版 `D:\r517_staging\pipdiff\srctools_r517_cube.smd`（3063 B）

**same_bytes = false（非逐字节一致）。** 差异逐项：

| 项 | 自研 r517_smd_writer.py | srctools export | 一致？ |
|---|---|---|---|
| 头版本号 | `version 1` | `version 1`（smd.py:534） | ✅ |
| nodes 段 | `0 "root" -1` | `0 "root" -1`（smd.py:549） | ✅ |
| skeleton 段 | `time 0` 后 `0 0 0 0 0 0 0`（整数七零） | `time 0` 后 `0 0.000000 …` 六个 `%.6f`（smd.py:567） | ❌ 格式 |
| 顶点字段顺序 | `bone x y z u v nx ny nz weight` | `bone x y z nx ny nz u v`（smd.py:583–589） | ❌ 顺序 |
| 坐标/UV 小数位 | 4 位 `:.4f` | 6 位 `%.6f`（smd.py:583–589） | ❌ 精度 |
| 分隔符 | 空格 | Tab 分组（smd.py:583–585） | ❌ |
| 单骨权重 | 行尾带 `1.0000` | 单骨省略权重（smd.py:592–595） | ❌ |

顶点行样例：
- 自研：`0 -16.0000 -16.0000 0.0000 0.0000 0.0000 0.0000 0.0000 -1.0000 1.0000`
- srctools：`0\t-16.000000 -16.000000 0.000000\t0.000000 0.000000 -1.000000\t0.000000 0.000000`

## 4. 语法校验（ValveSMD 仅作校验，不进主链）

| 文件 | ValveSMD | srctools 解析 |
|---|---|---|
| 自研 self_r517_cube.smd | FAIL（`invalid literal for int(): b'1.0000'`，尾权重被当 link 骨号） | FAIL |
| srctools_r517_cube.smd | OK | OK |
| 官方 wood_railing001a_reference.smd（对照控制） | OK | OK（证明校验器对合法文件可用） |

## 5. 裁定

非逐字节一致（头/nodes 相同，skeleton 格式、顶点顺序、小数位、分隔符、权重均不同），
**不满足替换门槛，继续自研写盘层，不换 srctools。**

## 6. 待后续单独批次登记（本批不改、不重编译）

> 自研顶点把 UV 放在法线前（pos→UV→normal→weight），与官方 SMD / srctools / ValveSMD
> 的 pos→normal→UV 顺序不一致。studiomdl 容忍编译、ERROR=0，但两个严格解析器拒绝。
> 校正字段顺序会改动已编译九变体，需另立批次：改序 → 重编译 → 实机，本批不动。

## 7. 探针脚本（tool\blender\）

- `r517_smd_pipdiff.py`：生成双版 + 逐字节 diff + 双校验
- `r517_smd_pipdiff_control.py`：复现性哈希 + 官方对照 + 三角数统计

信心指数：9（版本号/轴向/差异项均有本机源码行号与文件实证；唯一未验证项是 studiomdl 内部对 UV/normal 的真实读取行为，未实机，标注为待观察）。
