# R438–R439 收口：现役 12 张 ALL15 全链重建

## 一、先修工具的两个根因（否则清洗本身会改坏图）

1. `tool\r437_vmf_hygiene.py` 改键时只看旧键，不看目标键是否已存在。
   `shadow_control` 的 `maxdistance` 改成 `distance` 后与既有 `distance 120` 重复，后者 3000 反把阴影距离放大；
   `env_fog_controller` 的 `fogenable2 0` 改成 `fogenable` 后与既有 `fogenable 1` 重复，后者 0 直接把雾关掉。
   现在统一规则：目标键已存在 → 删除旧键（保留引擎本来就在用的值）；不存在 → 改名。
2. 实体块删除只从 `{` 开始，VMF 是 `entity` + `{` 两行，删完整类实体会留下孤立 `entity` 关键字。
   现在块起点把紧邻的 `entity` 行一起纳入。

## 二、12 张现役 VMF 重清

12 张全部从 `D:\L4D2_Work\R437_vmf_backup` 回滚后用修正版重跑：
删假种子 6（wheat c2/c3 各 2、metro c2 2）、雾键 24、影子 12、太阳 10；重复键复检 0；孤立 `entity` 0。
报告 `reports\r437_vmf_hygiene.json`。

## 三、重编 12 张 BSP

12/12 出包。metro c2 撞上概率性 VBSP 堆溢出（`Fell out of small block heap` 后 0xC0000005），
同一 VMF 在独立 staging 目录第 3 次尝试通过，与 R402 记录一致（概率性，非布局必崩）。
BSP 尺寸：island 15,309,764 / 16,667,936 / 16,684,012；wheat 11,109,032 / 24,012,584 / 25,303,856；
metro 11,217,868 / 14,188,024 / 14,748,240；highrise 27,205,400 / 30,499,448 / 29,072,972 B。

## 四、NAV 头对齐与离线体检

12/12 的 NAV 头 offset 12 已对齐到新 BSP 长度（原文件备份 `D:\L4D2_Work\R438_nav_backup`），
报告 `reports\r438_nav_align.json`。
离线体检 `reports\r438_nav_lint.json`：corner 0、double 0、overlap 0 全 12 张；
orphan 17–402、comps 15–34 属这些程序化地图的既有形态，本轮未改动几何，不构成回归。

## 五、四类打包与安装

island 74,141,346 B、wheat 78,450,673 B、metro 55,909,273 B、highrise 110,920,301 B，
均已覆盖安装到 addons；四包各含 3 份 NAV（打包日志「全部进包」），三关 VScript 逐字节一致。

## 六、游戏内 smoke

`reports\r339_all15_r439_smoke.json`：12/12 `loaded=true`、`bad=[]`、12 张截图齐全（1.26–1.88 MB）。
抽看 metro c2 实拍 `D:\L4D2_Work\shots\r339_all15_metro_r426m_c2.png`：光照、纹理、三名 BOT 正常。
`steam_shot_sentinel -Mode Check` 判定干净（0 张截图、vdf 4 条有效）。

## 七、遗留

1. `uniformscale`（island 216/398/388、wheat 194/107/96、metro 28/4/13、highrise 157/162/212）
   与 `modelscale`（metro 18/18/24）仍未做 A/B。源码里 `scalevalue` 才是缩放键，二者高概率无效。
2. VPK 比旧包小 4.5 MB 左右：旧 BSP 是 `nav_generate` 改写过的（补了 stringtable），
   本次由 vbsp 直出再单独装 NAV，体积差主要来自这一段，不是内容缺失（四包 NAV 均 3/3 在包）。
3. maze / cruise / skyisle 五类未吃本轮键修复（maze 已在 R437 处理过弹药与种子，雾/影子/太阳键未清）。
