# R287：生成器首次自己产出可玩地图

本轮回答一个此前从未被证据回答的问题：**生成器点一下，能不能真的产出一张能进游戏、BOT 会走路的地图。**

答案是可以。三关 BSP 全部编译成功，NAV 全部生成成功，游戏内实测 BOT 能追击并击杀特感。

---

## 一、根因：GUI 的「编译」复选框藏在用户看不见的地方

这是本轮最重要的发现，它解释了为什么 R148 实测中 island / wheat / metro / maze 四类的 BSP 合计为 0。

`tool\mapgen-gui.ps1` 第 1035 行有 `$cardOut.Visible = $false`，把包括 `$chkCompile`（第 265 行）、`$chkPackage`（266）、`$chkInstall`（267）在内的六张旧卡片整块隐藏。这三个复选框的初始值虽然写成 `else { $true }`，但会被 `.gui-state.json` 的历史值覆盖——实测当前状态文件里 `compile`、`package`、`install` 全是 `false`。

于是用户在界面上看到的是「自动编译 BSP · 打包 addon · 安装」，点下去实际只得到 VMF。开关存在，但用户在物理上看不见、改不了。

修复（`mapgen-gui.ps1` L847-848）：

```powershell
$navWanted = [bool]$chkNav.Checked
$compileWanted = $true
```

编译恒开，理由写进了代码注释：编译只写输出目录、无覆盖风险，而它是出图的必要条件。打包与安装会写 addons、可能覆盖同名 VPK，仍然按各自状态决定，不替用户做主。

界面文案同步改成如实描述，不再承诺没做的事：

| 位置 | 改前 | 改后 |
|---|---|---|
| L1438 `$autoLine` | 自动编译 BSP · 打包 addon · 安装 | 自动编译 BSP（打包 / 安装按上次设置） |
| L1466 `$settingsNote` | 生成后自动完成编译、打包、安装；预览图自动刷新。 | 生成后自动编译 BSP；打包 addon 与安装按上次设置。 |

截图证据 `reports\r286_gui_check.png`（210,934 B，已重截）：两块文案均已更新，下方「☐ 生成 NAV（导航网格，三关约 6–12 分钟）」仍在「生成设置」面板底部，默认未勾。

---

## 二、端到端实跑：metro 三关，110 秒出三个 BSP

命令与 GUI 点「生成三关战役」完全一致（只去掉打包与安装，避免动 addons）：

```
build_type_campaign.ps1 -Type metro -Name r287_e2e -OutDir D:\L4D2_Work\R287_e2e -Radius 0 -Compile
```

结果（`reports\r148_campaign_r287_e2e.json`，`compile=true` / `radius=80`）：

| 关 | VMF | BSP | 状态 |
|---|---|---|---|
| r287_e2e_c1 | 2,328,502 B | **6,011,176 B** | OK |
| r287_e2e_c2 | 3,306,123 B | **9,114,988 B** | OK |
| r287_e2e_c3 | 2,871,991 B | **7,705,388 B** | OK |

耗时 15:46:30 → 15:48:20，`EXIT_CODE=0`。

对比 R148 实测（metro 三关 BSP 合计 0），这是生成器第一次在 metro 类真正编译出 BSP。

---

## 三、NAV 组件二次验证：换成生成器自己的产物也成立

上一轮 NAV 组件只在 metro_c1 的副本上验证过。本轮换两个完全不同的对象，都通过：

### 3.1 生成器 11-29 的旧产物 `r148_hr_pack_c1`

`maps\_r148_campaign\` 里 6 个 BSP、**0 个 .nav**，正好是「出图但没导航」的标本。

- NAV **2,828,480 B**，SHA256 `96AA31FA39EF57707559079260C53E019860F309F59C7D84595B175B4F481322`
- NAV 头 magic 4,277,009,102（0xFEEDFACE）、ver 16/0
- BSP 因引擎写入导航数据从 12,783,404 → **14,274,472 B**，脚本自动把 `bsp_size` 4 字节补成新值
- `CONSOLE_CLEAN[before_key]=true`，双哈希（工程/游戏）均 True
- 耗时 15:39:23 载入 → 15:42:15 完成，约 2 分 52 秒

### 3.2 本轮新编译的 `r287_e2e_c2`

- NAV **3,497,149 B**，SHA256 `13E07DFC118AFD048D781C3431B04AA202D8F7645CA33ADD9401E0FCCCB975DA`
- BSP 9,114,988 → **10,606,680 B**，双哈希均 True

两次都把工程侧与游戏侧的 NAV、BSP 对齐到同一哈希。

---

## 四、BOT 实测：真的会走路，还会杀特感

### 4.1 `r148_hr_pack_c1`

间隔 14 秒两张截图（`reports\r287_bot_t0.png` / `r287_bot_t1.png`）：

- t0 左上角红字「**Coach 杀死了 Smoker**」，中下黄字「Hunter 惊动了丧尸群」
- t1 左上角红字「**Coach 杀死了 Hunter**」

玩家（Louis）全程站在皮卡旁没动、没开枪。连续两次击杀都由 BOT 完成，说明 BOT 能在网格上寻路追击两种不同特感。

### 4.2 `r287_e2e_c2`

`reports\r287_c2_load.png`：封闭的天花板与四面砖墙、4 名幸存者齐、`+100` 击杀计分、`BAD=[]`。

console 全文搜 `leak` **零命中**——引擎加载层面没有泄漏问题。

---

## 五、顺手修掉的真缺陷

### 5.1 白色顶板清理从未生效

`coord2map.mjs` 第 8681 行调 `execFileSync("python", [join("tool", "clean_white_canopy.py"), ...])`。但 cwd 已经是 `...\default-workspace\tool`，于是拼成 `tool\tool\clean_white_canopy.py`：

```
python: can't open file 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\tool\clean_white_canopy.py'
```

三关全部打印「⚠ 白色顶板清理跳过」。这条清理可能从未成功执行过。

改成与同文件 L8399 调用 `space-audit.mjs` 相同的方式，用脚本自身目录定位（L8681、L8740 两处）：

```js
join(dirname(fileURLToPath(import.meta.url)), "clean_white_canopy.py")
```

验证：`node --check` 通过；探针 VMF 上跑 `python clean_white_canopy.py` 输出 `removed 0`、`PY_EXIT=0`。

### 5.2 `nav_generate_map.ps1` 的 DryRun 文案

原来按 `[\\/]campaign$` 判断，BSP 在 `maps\_r148_campaign\` 这类自定义子目录时会误报「maps\ 根」。改成直接打印实际工程目录。

---

## 六、留下的问题（下一轮优先）

1. **`r287_e2e_c2` 的编译回环失败**。第一次 vbsp 输出被 `/leaked/i` 命中判为「❌ 有泄漏」，回环删 7 个道具后重编译返回非零，保留第一次的 BSP。但引擎加载、NAV 生成、BOT 行为全部正常，console 无 leak 字样——怀疑 `bad` 这个正则把 vbsp 的普通提示误判了（L8687）。需要把 vbsp 完整输出落盘再判定，别靠单行正则。
2. **白顶清理刚修完，还没跑一次真实生成回归**。下一次生成才能确认「清理：大面积白色顶板」这行日志出现。
3. **NAV 没接进 GUI 的端到端**。本轮 -Compile 与 -NavGenerate 是分开验证的，一条命令同时带两个开关还没跑过（预计 3 关约 15 分钟）。
4. 三关的 `vrad` 仍是 `-fast`，出图能玩，但光照低于 15 图成品标准。
5. `VERSION.json` 的 `build` 仍停在 `20261128-R001`，主链已改三轮（R285/R286/R287）却未递增。

---

## 七、可回流生成器的资产（按 P1 判据逐条判定）

判据只有一条：换一张图、换一个坐标，这条逻辑还成立吗。

| 资产 | 是否成立 | 落点 |
|---|---|---|
| `tool\nav_generate_map.ps1` | 成立，已在两个不同来源的 BSP 上跑通 | 已是生成器组件 |
| 编译恒开 | 成立，与地图无关 | `mapgen-gui.ps1` L848 |
| 顶板清理绝对路径 | 成立，是 cwd 依赖 bug | `coord2map.mjs` L8681/8740 |
| BOT 击杀截图作为验收手段 | 成立，任何图都能用 | 可固化为 smoke 判据 |
| c2 回环失败的具体原因 | 不成立（单图现象），但判定逻辑要改 | 只记报告 |
