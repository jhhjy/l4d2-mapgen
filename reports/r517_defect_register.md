# r517_defect_register.md —— 缺陷登记单（腿I 安全门审计，裁定47）

> 口径：每条给 编号 / 现象 / 证据（图路径或实体 id / 行号）/ 归口 / 状态 / 验收判据。
> 本单只登记与归口，不做美化；P0 阻断首图 PASS，P1 需返修不阻断。

## D1 · 门实体错误（P0，本次核心）

| 项 | 内容 |
|---|---|
| 编号 | D1 |
| 现象 | 安全室门实体放错：`prop_door_rotating_checkpoint` 的 origin 落在房间 paint 盒几何中心、不在铰链脚，缺官方字段（spawnflags/distance/hardware/speed/disableshadows/rendercolor/axis），门板未落进洞口；另有测试场样本完全无门实体。 |
| 样本口径 | **2 张图 / 4 处门洞：其中 2 处有 `prop_door_rotating`（首图 c32：门A id8441、门B id8469），2 处完全没有（光测试场 `r517_legH_light.vmf` 全图 `prop_door_rotating*` 计数=0，画面两个"门"只是墙上的洞，无门板/无铰链/无开合）。** 两样本同型同缺 → 系统性（生成器侧），非单件个案。 |
| 证据 | ① c32 VMF id8441（origin 2325.17 -538.71 1277）、id8469（origin -2578.75 -564.14 1277），字段缺省见 `reports\r517_saferoom_door_audit.md` §二/§四；② `D:\L4D2_Work\_r517\light_test\r517_legH_light.vmf` door 实体计数=0（脚本 `tool\r517_door_nodraw_check.py`，数据 `observe\saferoom_door\door_nodraw_check.json`）；③ 用户实拍帧 `_ref_attachment.png`（门板躺地、下沿插地、碰撞仍在）。 |
| 归口 | 门尺寸表 + 生成器修法（框刷 + 铰链 origin + 板在框内 + 字段补齐） |
| 状态 | 未修（本腿登记，修复另计） |
| 验收判据 | 实机取开态一张 / 关态一张 / 门槛地面近景一张；关态逐条判：门缝不漏光、不穿地、不偏轴（给数值或像素级描述）。修复三件齐全：门框刷 + 正确铰链 origin + 门板落在框内，只挪坐标不算修好。 |

## D2 · 贴图平铺接缝（P1）

| 项 | 内容 |
|---|---|
| 编号 | D2 |
| 现象 | 起点间墙面贴图平铺接缝明显、砖墙重复度高（用户实拍帧可见）。 |
| 证据 | 用户实拍帧 `_ref_attachment.png`；未做逐面 UV 测量。 |
| 归口 | `reports\r517_material_style_spec.md` 材质规范条目（本单不写材质方案） |
| 状态 | 未修（登记） |
| 验收判据 | 材质规范落实后抽查重复率与接缝，归材质腿判定。 |

## D3 · 光照层次缺失（P1）

| 项 | 内容 |
|---|---|
| 编号 | D3 |
| 现象 | 该片几乎没有光照层次（用户实拍帧），不靠"以后加雾"糊过去。 |
| 证据 | 用户实拍帧 `_ref_attachment.png`；未做亮度剖面测量。 |
| 归口 | `reports\r517_lighting_tiers.json` 光照档条目（本单不写光照方案） |
| 状态 | 未修（登记） |
| 验收判据 | 光照档落实后按档级亮度/层次判读，归光照腿判定。 |

## D4 · NODRAW 误用（P1，补证样本：光测试场顶棚）

| 项 | 内容 |
|---|---|
| 编号 | D4 |
| 现象 | 该有实体材质的地方给了 `TOOLS/TOOLSNODRAW`：`r517_legH_light.vmf` 有 5 块世界刷子六面全 NODRAW（id8/15/22/29，z32–420 周边围合块；id36 z396–420 全图覆盖顶棚）。 |
| 证据 | `door_nodraw_check.json` → `legH_light.all_nodraw_solids`（id36 bbox [-400,-1000,396]→[1400,1000,420]）。 |
| 归口 | 生成器材质发牌路径（室内盒顶棚必须发实体材质面，不许发 NODRAW） |
| 状态 | 未修（登记） |
| 验收判据 | 生成器复查：所有室内盒顶/墙可见面不得出现六面全 NODRAW 块。 |

### 门洞 NODRAW 子项核查结论（c32）
- 已查：起点洞口墙垛/过梁（id1798/1805/1812）与救援洞口（id1873/1880/1887）六面材质；每块仅 1 面 `TOOLS/TOOLSNODRAW`（常规底面），侧墙/过梁可见面为 `concrete/cinderwall02`，**c32 未发现"门洞四周 NODRAW"子项**。NODRAW 病根在 D4（legH_light 顶棚），不在 c32 门洞。
