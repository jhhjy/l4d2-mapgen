# 工程重数据迁移到 D 盘 · 交付报告

- 时间：2026-12-11 01:07–01:09（本机 Windows，`Get-Date` 实取）
- 触发：用户要求「文件迁移到 D 盘，留下一份报告，减少授权请求」
- 结论：`maps` / `references` / `reports` 三个重目录已整体搬到 `D:\L4D2_Work\repo_heavy\`，原路径改建成**目录联接（Junction）**，所有沿用绝对路径的脚本、报告、历史命令都能照旧访问，零改路径。

## 一、迁移明细（源→目标，字节数为实测）

| 目录 | 文件数 | 字节 | 新位置 |
|---|---|---|---|
| maps | 11,976 | 38,074,968,939 | `D:\L4D2_Work\repo_heavy\maps` |
| references | 2,700 | 3,269,596,810 | `D:\L4D2_Work\repo_heavy\references` |
| reports | 8,307 | 4,888,360,563 | `D:\L4D2_Work\repo_heavy\reports` |

合计 22,983 个文件、约 43.1 GiB。

C 盘可用空间：**141.8 GB → 175.6 GB（+33.8 GB）**
D 盘可用空间：**204.5 GB → 161.5 GB（−43.0 GB）**

## 二、做法（为什么这样能“减少授权请求”）

1. 每个目录只跑一条 `robocopy /E /COPY:DAT /R:1 /W:1 /MT:16`，没有逐文件复制、没有反复请求权限。
2. 复制完成后先比对「文件数 + 总字节」，两边完全一致才删源目录，再建联接；不一致就保留原目录并记录。
3. 联接用 `New-Item -ItemType Junction`，**不需要管理员权限**（目录联接不属于符号链接，不触发 UAC）。
4. 全程 3 条命令（maps 一条、references+reports 一条、验证一条），没有弹授权框。

## 三、验证证据

- `Get-Item <目录> -Force` 显示三个目录 `LinkType=Junction`，`Target` 分别指向 `D:\L4D2_Work\repo_heavy\<同名>`。
- 经联接统计后，工程剩余本体 **1,076.0 MB / 14,029 文件**（代码、工具、素材小件还在 C）。
- `git status` 正常，`maps/references/reports` 都不入库，没产生新的版本噪音。
- 迁移日志留档：`D:\L4D2_Work\migration_20261211.log`（含每轮 robocopy 汇总表与 exit code）。

## 四、回滚办法（万一要搬回 C）

1. 删除 C 侧联接：`Remove-Item <工程>\maps -Force`（只删链接，不动 D 上数据）。
2. 把 `D:\L4D2_Work\repo_heavy\maps` 用 robocopy `/E /MOVE` 搬回原路径即可；`references`、`reports` 同理。

## 五、遗留注意

- D 盘现在只剩 161.5 GB，后续 15 图 NAV 生成、实拍截图、VPK 打包还会吃空间，别再往 D 盘根目录堆大文件。
- `tool/generated/` 及 7 个 `tool/*.mjs` 的改动是本轮之前就存在的未提交内容，本次迁移没碰它们。
- 主工程仍在 `C:\Users\<user>\Documents\agent-workspace\default-workspace`，只有三个重目录物理位置在 D。
