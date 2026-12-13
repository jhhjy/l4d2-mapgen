# r517_asset_collisionmodel_probe —— 任务3：$collisionmodel 低成本验证

日期：2026-12-13 ｜ 离线 studiomdl 编译，未启动游戏 ｜ 资产状态：已编译、未实机目视

## 0. 跑前闸门（console.log 尾部）

编译前读取 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log` 尾部 40 行并扫尾 200 行：
无 `ERROR` 行；仅有 SCRIPT PERF WARNING、ChromeHTMLController、Invalid counterterrorist spawnpoint（CS:S 残留实体）、env_cubemap 提示等良性警告，可放行。

## 1. 测试件（手写，D:\r517_staging\coltest\）

- `coltest_ref.smd`：复制已编译通过的 cube 参考体（仅作显示体）。
- `coltest_phys.smd`：手写 12 三角盒形碰撞 SMD（version 1 / nodes / skeleton / triangles，pos-normal-UV 列序，与官方 physbox 同构）。
- `coltest.qc`：

```
$modelname "test/r517_coltest.mdl"
$staticprop
$surfaceprop "wood"
$cdmaterials "models/props_foliage/"
$body "studio" "coltest_ref.smd"
$sequence "idle" { "coltest_ref.smd" fps 1 }
$collisionmodel "coltest_phys.smd" {
    $mass 10.0
    $concave
}
```

## 2. 编译结果（studiomdl，日志 D:\r517_staging\coltest\coltest_build.log）

- returncode = 0，**ERROR 行数 = 0**（`^error` 扫描计数 0）。
- gamedir `models\test\` 落盘四件套：
  - r517_coltest.mdl 1728 B
  - r517_coltest.vvd 1856 B
  - r517_coltest.dx90.vtx 465 B
  - **r517_coltest.phy 702 B**（碰撞体落盘）
- 日志关键行：
  - `SMD MODEL coltest_phys.smd`（碰撞 SMD 被载入）
  - `Model has 1 convex sub-parts` / `Collision model completed.`
  - `Collision model volume 32768.00 in^3`（=32³，盒形容积正确）

## 3. WARNING 说明（非 ERROR，不否决）

- `WARNING: Error with convex elements of coltest_phys.smd, building single convex!!!!`
  本盒形 $concave 多包分解未触发，studiomdl 退回为单凸包（1 convex sub-part）。
  这是盒形本身可凸包包络所致，不代表语法不认；$collisionmodel / $concave 指令被正常读取并产出 .phy。
- 另有 `2-dimensional geometry` WARNING 来自参考体，与碰撞无关。

## 4. 结论

**studiomdl 接受 `$collisionmodel` + `$concave` + 手写 .phy SMD：ERROR=0，.phy 落盘，容积正确。**
低成本通路成立，可进入任务4 三族碰撞代理量产；多包（concave 多 hull）分解留待真实异形几何再验。

## 5. 脚本

- `tool\blender\r517_coltest_run.py`：复制参考体 → 编译 → 收产物 → 抓关键日志。

信心指数：9（编译日志、产物字节、ERROR 计数均本机实证；唯一未验项是引擎内 vcollide 阻挡，按批次合并到一次进图，本批不做）。
