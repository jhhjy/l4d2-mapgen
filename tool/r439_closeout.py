# -*- coding: utf-8 -*-
"""r439_closeout.py —— 把 R438–R439 的结论写进三份台账。

行尾口径（字节级）：
  master 纯 LF；plan / state 纯 CRLF。
时间戳一律取系统时钟，不手写。
"""
import re
import shutil
import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REP = ROOT / "reports"
BACKUP = Path(r"D:\L4D2_Work\R439_backup")
STAMP = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

MASTER = REP / "r88_master_plan.md"
PLAN = REP / "r88_autopilot_plan.md"
STATE = REP / "r88_autopilot_state.md"


def read(path):
    """按原始行尾读入（newline='' 才不会被自动转换）。"""
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(path, text):
    """按原始字节写回，不做任何行尾转换。"""
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def backup(path):
    """改前备份到 D 盘，同名只留一份（保留最早的那份基线）。"""
    BACKUP.mkdir(parents=True, exist_ok=True)
    dst = BACKUP / path.name
    if not dst.exists():
        shutil.copy2(path, dst)


# ---------------- master（纯 LF） ----------------
m = read(MASTER)
assert "\r\n" not in m, "master 必须是纯 LF"
if "### R438–R439 收口" not in m:
    block = (
        f"\n### R438–R439 收口：现役 12 张 ALL15 全链重建（{STAMP}）\n\n"
        "- 先修清洗器两个根因：①改键前先看目标键是否存在，存在就删旧键（原先会在同一实体写出两个\n"
        "  `distance` / 两个 `fogenable`，后者反而把雾关掉、把阴影距离放大到 3000）；②删整类实体时把\n"
        "  紧邻的 `entity` 关键字一起删（VMF 是 entity + { 两行，旧逻辑只删块会留孤立关键字）。\n"
        "- 12 张现役 VMF 从备份回滚后用修正版重清：删假种子 6、雾键 24、影子 12、太阳 10；重复键 0、\n"
        "  孤立 entity 0（`reports\\r437_vmf_hygiene.json`）。\n"
        "- 源头同步：`coord2map.mjs` / `coord2map.base.mjs` / `gen-basic-level.mjs` / `gen_cruise.mjs` /\n"
        "  `gen_skyisle.mjs` 删除 `nearz` / `fogenable2` / `maxdistance` 死键，`suncolor`→`rendercolor`；\n"
        "  `add_runtime_env.py` 同步删雾死键。Node 语法检查 5/5、py_compile 通过。\n"
        "- 12/12 BSP 重编完成；metro c2 是概率性 VBSP 堆溢出（small block heap → 0xC0000005），\n"
        "  独立 staging + 重试第 3 次通过（与 R402 结论一致）。\n"
        "- NAV 头 12/12 对齐新 BSP（`reports\\r438_nav_align.json`）；离线体检 corner/double/overlap 全 0，\n"
        "  orphan 17–402、comps 15–34 属程序化地图既有形态（`reports\\r438_nav_lint.json`）。\n"
        "- 四类重打包并安装：island 74,141,346 / wheat 78,450,673 / metro 55,909,273 /\n"
        "  highrise 110,920,301 B，各含 3 份 NAV，三关 VScript 逐字节一致。\n"
        "- 游戏内 smoke 12/12 `loaded=true`、`bad=[]`、截图 12 张（`reports\\r339_all15_r439_smoke.json`）；\n"
        "  Steam 截图哨兵判定干净。\n"
        "- 结论：这 12 张图的 M1 验收第 14 条（VMF→BSP→NAV→VPK 安装→smoke）在本轮重新成立；\n"
        "  遗留 `uniformscale`/`modelscale` A/B，以及 maze/cruise/skyisle 未吃本轮键修复。\n"
        f"- next_action：`uniformscale`/`modelscale` 做 1×/2× A/B（源码只有 `scalevalue`，二者高概率无效）。\n"
    )
    backup(MASTER)
    write(MASTER, m + block)
    print("master: 追加 R438–R439 段")

# ---------------- plan（纯 CRLF） ----------------
p = read(PLAN)
assert "\r\n" in p
if "## R439 收口" not in p:
    block = (
        "\r\n## R439 收口\r\n"
        f"- 时间：{STAMP}\r\n"
        "- 批次：M1 现役 12 张 ALL15 全链重建（承接 R437 的实体/键清洗结论）。\r\n"
        "- 工具修复：`r437_vmf_hygiene.py` ①目标键已存在则删旧键，不再重复写入；②实体块起点纳入 `entity` 行。\r\n"
        "- VMF：12 张回滚重清，删假种子 6 / 雾 24 / 影子 12 / 太阳 10，重复键 0、孤立 entity 0。\r\n"
        "- 源头：5 个生成器脚本删 `nearz`/`fogenable2`/`maxdistance`，`suncolor`→`rendercolor`；`add_runtime_env.py` 同步。\r\n"
        "- 编译：12/12 出 BSP；metro c2 概率性 vbsp 堆溢出，staging 重试第 3 次通过。\r\n"
        "- NAV：12/12 头对齐（`reports\\r438_nav_align.json`）；体检 corner/double/overlap 全 0。\r\n"
        "- 打包：island 74,141,346 / wheat 78,450,673 / metro 55,909,273 / highrise 110,920,301 B，均已安装。\r\n"
        "- smoke：12/12 loaded、bad=[]（`reports\\r339_all15_r439_smoke.json`），截图 12 张，哨兵干净。\r\n"
        "- 下一步：uniformscale/modelscale A/B；maze/cruise/skyisle 补键清洗。\r\n"
    )
    backup(PLAN)
    write(PLAN, p + block)
    print("plan: 追加 R439 收口")

# ---------------- state（纯 CRLF，只改活状态） ----------------
s = read(STATE)
assert "\r\n" in s
backup(STATE)

new_latest = (
    "- 最新轮次：R439 **现役 12 张 ALL15 全链重建完成（M1 第 14 条对这 12 张重新成立）**："
    "先修 `r437_vmf_hygiene.py` 两个根因（目标键已存在则删旧键、删整类实体连 `entity` 行一起删），"
    "12 张 VMF 回滚重清（假种子 6 / 雾 24 / 影子 12 / 太阳 10，重复键 0）；"
    "5 个生成器脚本同步删 `nearz`/`fogenable2`/`maxdistance`、`suncolor`→`rendercolor`；"
    "12/12 BSP 重编（metro c2 概率性 vbsp 堆溢出，staging 第 3 次通过）；"
    "NAV 12/12 头对齐；四包 island 74,141,346 / wheat 78,450,673 / metro 55,909,273 / highrise 110,920,301 B 已安装；"
    "smoke 12/12 `bad=[]`、截图 12 张、哨兵 0。"
)
new_prev = (
    "- 上一轮摘要：R438 **发现并清理真正的现役源**：`maps\\campaign\\*.vmf` 并非装包源，"
    "现役源是 `D:\\L4D2_Work\\ALL15_gen\\<type>\\all15_<type>_rNNN_c*.vmf`；"
    "对 island r429i / wheat r425w / metro r426m / highrise r423h 共 12 张完成清洗，"
    "并查出 VBSP 小堆崩溃与重复键/孤立 entity 两个工具缺陷（已在本轮修复）。"
)
new_prev2 = (
    "- 上两轮摘要：R437 **源码结论落地 + maze 重建**：`weapon_ammo`→`weapon_ammo_spawn`、"
    "删除 `nav_mark_walkable` 点实体、30 个脚本 35 处 `fadedist`→`fademaxdist`；"
    "16 张旧 VMF 清洗后非法类 38→0；maze 三关重建 VPK 60,770,473 B 已装、smoke 3/3。"
)
new_prev3 = (
    "- 上三轮摘要：R436 **源码通读 + 全量实体校验**：FGD 443 定义 + 引擎 1,702 类双名录扫 16 张 VMF 共 18,591 实体，"
    "查出 38 个非法 classname（`nav_mark_walkable` 18 / `camera` 12 / `weapon_ammo` 8）与 4 类死键。"
)
new_prev4 = (
    "- 上四轮摘要：R433 **M3-01 命名修复 + 三关换装 + c1 BOT 3/3（批次关闭）**："
    "`-Name` 默认按类型命名，maze 三关整类重跑，VPK 65,242,169 B 已装，smoke 3/3。"
)
new_prev5 = (
    "- 上五轮摘要：R432 **M3-01 三关全量构建 + smoke 3/3**：maze 新几何一次跑通（BSP 14.6/15.5/21.2 MB），"
    "但漏传 `-Name` 产出默认 `campaign` 包，已归档并回滚 addons。"
)

repl = [
    (r"^- 最新轮次：.*$", new_latest),
    (r"^- 上一轮摘要：.*$", new_prev),
    (r"^- 上两轮摘要：.*$", new_prev2),
    (r"^- 上三轮摘要：.*$", new_prev3),
    (r"^- 上四轮摘要：.*$", new_prev4),
    (r"^- 上五轮摘要：.*$", new_prev5),
]
# 注意：`$` 在 CRLF 文件里匹配到的是 \n 之前，`.*` 已经把行尾的 \r 吃掉了，
# 所以替换串必须自己补回 \r，否则这一行会退化成裸 LF。
for pat, new in repl:
    s2 = re.sub(pat, lambda m, _t=new.replace("\n", "\r\n") + "\r": _t, s, count=1, flags=re.M)
    if s2 == s:
        print("WARN: 未匹配", pat)
    s = s2

s = re.sub(r"^- 最近轮次收口：.*$",
           lambda m: f"- 最近轮次收口：R439（{STAMP}；12 张现役 ALL15 重清/重编/重打包/重装 + smoke 12/12）\r",
           s, count=1, flags=re.M)
s = re.sub(r"^- next_action：.*$",
           lambda m: ("- next_action：R440：`uniformscale`/`modelscale` 做 1×/2× A/B——先在 metro c1 单图复制成两份，"
                      "只改这两个键的量级，编译后同机位对比模型尺寸；源码只有 `scalevalue`，预期二者无效，"
                      "A/B 只为拿到可写进报告的实测证据，随后决定是否从 12 张 VMF 中清除。\r"),
           s, count=1, flags=re.M)

# 行尾自检：state 必须仍是纯 CRLF
assert "\n" not in s.replace("\r\n", ""), "state 出现裸 LF"
write(STATE, s)
print("state: 摘要轮换 + next_action 已更新")

# ---------------- 行尾复核 ----------------
for path, name in ((MASTER, "master"), (PLAN, "plan"), (STATE, "state")):
    t = read(path)
    lf_only = t.count("\n") - t.count("\r\n")
    crlf = t.count("\r\n")
    print(f"{name}: {path.stat().st_size} B, CRLF={crlf}, lf_only={lf_only}")
