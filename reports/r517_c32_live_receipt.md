# r517_rp5_first_takeover_c32 live 验收回执（本批未通过：live NAV 被孤立清理压成 42B 空网）

> 时间盒内已完成：VMF 重出（实体命中核对）、三件套编译、完整 navgen 两遍对齐。
> 结果判定：**三件验收不齐**。关键异常——pass2 孤立清理后，工程侧最终落盘 NAV 仅 42 字节（空头、areas=0），
> 而 pass1 备份 NAV（3,713,322 B）里位是打上去的（analyzed=1、CP=4、NO_MOBS=4）。本批不写 15 图完成。

## 步骤1 VMF 重出 —— Grep 命中（产物 r517_rp5_first_takeover_c32.vmf）
- `func_nav_attribute_region` 命中 **4**（两间安全屋各一个 2048 CP 区 + 一个 8192 NO_MOBS 区）
- `prop_door_rotating_checkpoint` 命中 **2**
- `info_changelevel` 命中 2（旧 P2 实体仍在，未删）
- 参数与原图完全一致：`--no-osm --center 26.872605,100.230003 --radius 100 --seed 701 --relief terraced --compile --light`，产物名 `..._c32`。

## 步骤2 编译三件套（退出码/体积链）
- vbsp：日志 `✅ 编译通过`，编译回环后 `剩余 outside = 0 / 动态实体误用 = 0`（gen_c32.log:139-141）
- vvis `-fast`：`vvis -fast 完成（PVS 已写入 BSP）`（gen_c32.log:144）
- vrad：`-LDR 单遍 + HDR 补齐，与 -both 等价`（gen_c32.log:149 区块）
- 体积链：编译前 BSP 19,983,276 B → 引擎改写后 BSP 21,474,740 B（+1,491,464 B，全在 PAKFILE）。

## 步骤3 完整 navgen（quicksave 0 + view 2000，两遍对齐）
- pass1：NAV OK 3,713,322 B，sha=DA96F0E8…；pass2：BSP_AFTER DELTA=0，BSP/NAV 双侧哈希相等。
- `NAV_MAX_VIEW_DISTANCE=2000` 日志行在：报告日志 `navgen_..._c32_20261213-131927.log:7`。
- 孤立清理默认开（未加 -SkipOrphan），ORPHAN_MODE=auto_gen_cfg，ORPHAN_SELECTED_COUNT_403，ORPHAN_CLEAN_DONE。

## 步骤4 三件验收逐条 —— 不齐
1. **analyzed=1**：pass1 备份 NAV 解析 analyzed=1 ✅；但**最终落盘 live NAV = 42 B（空头、areas=0）**，pass2 写完被压空 ❌。
2. **nav_save 回读区数不变 + CHECKPOINT 0.1%–5%**：
   - 备份 pass1：CP(2048) n=4、NO_MOBS(8192) n=4、CP_area=5000.0、total=59,508,281.2、CP_pct=0.0084%（**低于 0.1% 下限**，即便用备份也不达标）。
   - live 空网：CP=0、NM=0 ❌。
3. **NO_MOBS 位在**：备份 NM=4；live 空网 NM=0 ❌。
- **BSP 时间戳晚于 navgen 开始**：NAVGEN_START=13:19:19.387，BSP_MTIME=13:21:50.113 ✅（满足）；NAV_MTIME=13:24:09.459。

## 孤立清理回读断言
- ps1 中仅有注释（117/506 行「再 nav_load 回读断言区数下降」），未见编码的 nav_load 断言日志行，本批无该行可贴。

## 体积账 / 哈希
- BSP：21,474,740 B，mtime 2026-12-13 13:21:50.113，SHA256=03624920E22D8E7F7972CAE88F2B6922097F59BE8A5EB16A061EEA2483C95E3D
- NAV（live 落盘）：42 B，mtime 2026-12-13 13:24:09.459，SHA256=10756ACB8DE49954A0B6F816B8DFA1C08C6478C8034A10A22DC48CC6684C511A
- 备份 pass1 NAV：3,713,322 B（`.nav.bak-20261213-132311`），解析 analyzed=1、areas=3177、CP=4、NO_MOBS=4。

## 阻塞点（待裁定32/下一批排查）
pass2 孤立清理执行链（nav_generate;nav_save;exec orphan_clean.cfg）跑完后，工程侧最终 NAV 被压成 42 B 空头。
离线复算：主分量=2774、cfg 选中集∩主分量=0（只选 403 个孤立），删除目标无误，故空网成因不在「误删主分量」，
疑为清理链时序 / nav_analyze 落盘环节，留待下一批定位。本批不宣称 CHECKPOINT 打通，不写 15 图完成。
