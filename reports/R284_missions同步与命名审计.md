# R284 missions 补入工程与命名审计

## 一句话结论
工程侧补齐 5 份 mission（5/5 与游戏侧同哈希），命名审计发现 2 份非法（metro / skyscraper），并查清"修它们只需改散装文件、完全不用动 VPK"。本轮是文件级交付链动作：不编译、不启动游戏、不改地图。

## 1. 前置检查（本轮开始）
- `reports\.r88_autopilot.lock`：不存在
- 残留进程 left4dead2 / vbsp / vvis / vrad：各 0 个
- 可用内存 6,652.7 / 16,010.8 MB；C 126.71 GB / D 181.39 GB
- 判定：资源充足，但本轮动作不需要编译

## 2. 改前备份
`D:\L4D2_Work\R284_missions_20261202-150748\game_missions\`
含 5 份正式 txt + 3 个历史 .bak 残留（`maze_alone_verify.txt.single.bak` 308 B、`maze_alone.txt.single.bak` 239 B、`skyscraper_campaign.txt.bak-oldformat` 257 B）。

## 3. 同步结果（字节级复制，两侧 SHA256 独立计算）

| 文件 | 字节 | 双侧同哈希 | SHA256 |
|---|---|---|---|
| island_campaign.txt | 748 | 是 | BF40CEBB…9FFD4DE8 |
| maze_campaign.txt | 461 | 是 | 34CDAA22…A5FD2CC140 |
| metro_campaign.txt | 700 | 是 | B678F1C0…A7732750 |
| skyscraper_campaign.txt | 991 | 是 | FAF02177…F7805DE |
| wheat_campaign.txt | 465 | 是 | CAA7D638…079DD7 |

`all_hash_equal=true`，来源 `reports\r284_missions_audit.json`。
工程此前**没有** `missions\` 目录，本轮新建；这是"源码仓库缺件"清单里的一件。

## 4. 命名审计（本轮最有价值的发现）

| 文件 | `"Name"` 值 | 纯字母数字 |
|---|---|---|
| island_campaign.txt | `islandcampaign` | 通过 |
| maze_campaign.txt | `mazecampaign` | 通过 |
| wheat_campaign.txt | `wheatcampaign` | 通过 |
| **metro_campaign.txt** | **`metro_campaign`** | **不通过** |
| **skyscraper_campaign.txt** | **`skyscraper_campaign`** | **不通过** |

引擎每次启动对后两份各告警 6 次（`Only alphanumeric characters allowed in mission name`）。

关键判断：**同一个 missions 目录里已经有先例**——三份合法文件都是"文件名保留下划线、只把 `"Name"` 值写成纯字母数字"。所以修复不是"重命名战役"，而是改两行 `"Name"` 的值，风险从高风险重构降为两行值编辑。

## 5. 包与散装对应关系（`reports\r284_vpk_missions.json`）

| 战役包 | 体积 | 是否装进 addons | 包内 mission | 散装 mission |
|---|---|---|---|---|
| island_campaign.vpk | 129,973,245 | 是 | 748 B | 748 B（一致） |
| wheat_campaign.vpk | 209,072,973 | 是 | 465 B | 465 B（一致） |
| maze_campaign.vpk | 84,671,826 | 否 | 461 B | 461 B（一致） |
| _pack_metro.vpk | 2,243,590 | 否 | 494 B | 700 B（**不一致**） |
| _pack_skyscraper.vpk | 7,296,743 | 否 | 596 B | 991 B（**不一致**） |

`left4dead2\addons\` 实装 5 个：island_campaign、wheat_campaign、overgrowth_assets、zz_theme_sky、zzz_wheat_tone。

由此得出一条能省下大量返工的结论：**maze / metro / skyscraper 三个包都没装 addon，它们的地图和 mission 全走散装文件**。因此改 metro / skyscraper 的 mission 名，只需编辑那 2 份散装 txt，不需要重打包、不需要重装 addon。

另记一笔欠账：两个旧壳包内 mission 与散装不一致（494 vs 700、596 vs 991），按既有 policy 不重打包、不删除，只记录。

## 6. 临时件清理与回收站（如实记录）

- **清理**：删除工程 `maps\` 递归下的全部 `.prt`（vvis 中间产物，下次编译自动再生）共 109 个、128,313,489 字节；游戏 `maps\` 下 4 个 `.prt` 一并清掉。工程内 `.prt` 现存 0 个。
- **真删证据**（重要，避免又变成"只是搬进回收站"）：清点回收站内 `$R*.prt` 共 106 个/125,463,578 B，修改时间区间 10-21 18:07 ~ 11-29 00:45，**今日新增 0 个**；同时 C 盘可用空间 126.71 → 126.81 GB。三条互证，本轮是真释放，不是搬运。
- **`.log` 未删**：历史编译/探针 log 多数被既往报告引用为证据，本轮只清 `.prt`，不销毁证据。
- **回收站：未清空**。`Clear-RecycleBin -DriveLetter C,D -Force` 0.6 秒返回且无异常，但调用前后完全一致（181 项 / 329,117,423 B），一个字节没少。底层计数 C 1,251 文件/259,260,204 B、D 142 文件/70,117,357 B。根因与 R282 结论一致：进程身份 <user> 但未提权（令牌无 `S-1-5-32-544`）。
- 说明：本轮未再尝试直接删 `$R/$I`。R282 已实证该路径全部 `Access denied`，重复尝试没有意义且违反 plan 第 56 行"永久退役"的约定。

## 7. 本轮边界（明确没做的事）
未编译任何图、未启动游戏、未改 VMF/BSP/NAV、未动任何 VPK、未创建定时任务、未改账号配置。

## 8. 下一步（state.next_action）
改 2 份散装 mission 的 `"Name"` 值：`metro_campaign` → `metrocampaign`、`skyscraper_campaign` → `skyscrapercampaign`。做法沿用字节级替换 + 改前备份 + 改后双侧哈希；验证方式为加载 `metro_c2` 读 console，看那 6 条 `Only alphanumeric characters allowed` 是否归零。

## 数据来源
- `reports\r284_missions_audit.json`（逐份 bytes / 双侧 SHA256 / mission_name / name_alnum_only）
- `reports\r284_vpk_missions.json`（installed_addons / packs[].mission_entries）
- 本轮 PowerShell 实测输出（内存、盘符、进程、`.prt` 计数、回收站前后对比）
