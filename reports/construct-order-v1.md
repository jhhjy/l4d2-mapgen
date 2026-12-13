# 施工单 v1：按 190 张三方图基线补我方六关

数据来源：190 张三方图 BSP 实测解析（19 张精解析 + 171 张批量解析）。
完整报告见 `reports\deep-analysis-190.md`。

---

## 一、按档位定目标（不要拿全局中位数比）

| 我方地图 | 面数 | 对标档位 | 该档道具中位 | 当前道具 | 目标 |
|---|---|---|---|---|---|
| metro_c1 | 2253 | 小图 <4000 | 20 | 0 | ≥20 |
| metro_c2 | 2264 | 小图 <4000 | 20 | 0 | ≥20 |
| metro_c3 | 2363 | 小图 <4000 | 20 | 0 | ≥20 |
| skyscraper_c1 | 7371 | 中图 4000~9000 | 26 | 4 | ≥26 |
| skyscraper_c2 | 6136 | 中图 4000~9000 | 26 | 3 | ≥26 |
| skyscraper_c3 | 5185 | 中图 4000~9000 | 26 | 4 | ≥26 |

---

## 二、四道施工任务（按优先级）

### 任务 1：每关补 prop_physics（最高优先）

- 目标量：metro 每关 +20，skyscraper 每关 +22
- 要求：必须是**可交互**的物理道具，玩家能推动、能打翻
- 摆放原则：贴着墙根、柜台、货架、门口铺，不要摆在走道正中挡路
- 已验证可用的模型（不在黑名单）：

```
models/props_junk/wood_crate001a.mdl
models/props_junk/gascan001a.mdl
models/props_junk/propanecanister001a.mdl
models/props/cs_office/cardboard_box01.mdl
models/props/cs_office/file_box.mdl
models/props_debris/paintbucket01.mdl
models/props_interiors/chair_cafeteria.mdl
models/props_interiors/chair_office2.mdl
models/props/cs_office/computer_mouse.mdl
models/props/cs_office/computer_keyboard.mdl
```

### 任务 2：补 prop_dynamic（门、电梯、动画件）

- 普及率 76%，三方图图均 25.9 个，我方 **0**
- 优先做：安全屋门、电梯轿厢、可开合的柜门
- 参考模型：

```
models/props_doors/doormainmetal01.mdl
models/props_doors/doormain01.mdl
models/props_downtown/metal_door_112.mdl
models/props_windows/window_industrial.mdl
```

### 任务 3：补 prop_door_rotating 与检查点门

- `prop_door_rotating`：普及率 73%，图均 9.6 个，我方 0
- `prop_door_rotating_checkpoint`：普及率 **87%**，是关与关过渡的标志物，我方 0
- 要求：metro 每关至少 1 个 checkpoint 门；skyscraper 每关 2~3 个旋转门

### 任务 4：光源换型（不是加量）

- 现状：我方 `light` 58 盏（三方图中位 24，已是 2.4 倍），但 `light_spot` **0 盏**
- 三方图：`light_spot` 普及率 59%，图均 25.9 个
- 做法：**不要加灯，把现有的普通 light 里约三成改成 light_spot**，做出明暗层次
- 另外补 `env_sprite`（普及率 53%，图均 22.3 个）做小光晕，如路牌、指示灯

---

## 三、顺手可以修的三个超配项

| 项 | 我方 | 三方图中位 | 处理 |
|---|---|---|---|
| `info_zombie_spawn` | 74 | 0 | 不要继续堆，刷怪交给 nav 网格 |
| `weapon_item_spawn` | 31 | 0 | 补给改用专用 spawn 类，别全塞 item_spawn |
| `light` | 58 | 24 | 见任务 4，换型不加量 |

---

## 四、补给配比参考（三方图图均数量）

| 补给类型 | 三方图图均 | 说明 |
|---|---|---|
| 弹药 `weapon_ammo_spawn` | 4.0 | 我方 3，接近 |
| 医疗包 `weapon_first_aid_kit_spawn` | 6.4 | 我方 1，偏少 |
| 止痛药 `weapon_pain_pills_spawn` | 4.0 | 待核 |
| 近战 `weapon_melee_spawn` | 5.1 | 我方 **0**，必补 |
| 燃烧瓶 `weapon_molotov_spawn` | 2.3 | 待核 |

---

## 五、验收标准

1. 每关 `prop_physics` ≥20（可用 BSP 解析器复测实体块计数）
2. 每关 `prop_dynamic` ≥5，`prop_door_rotating` ≥2
3. metro 每关至少 1 个 `prop_door_rotating_checkpoint`
4. `light_spot` 数量 ≥10，`light` 数量下降
5. `weapon_melee_spawn` ≥3

复测方法：`python tool\_bsp_probe.py <地图.bsp> --json`，看 classnameCounts 里的对应项。
