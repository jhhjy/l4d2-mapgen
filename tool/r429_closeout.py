# -*- coding: utf-8 -*-
"""R429 收口写盘：master 追加进度段、plan 追加收口、state 轮转摘要并更新 next_action。
行尾纪律：master 纯 LF；plan / state 纯 CRLF。写入后逐项断言字节与行尾计数。
"""
from __future__ import annotations

import io
import os

W = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports"
MASTER = os.path.join(W, "r88_master_plan.md")
PLAN = os.path.join(W, "r88_autopilot_plan.md")
STATE = os.path.join(W, "r88_autopilot_state.md")

MASTER_ADD = """
### M2-15 进度（R429 island c1 定格 0.72 + 整包重建，2026-12-06 00:54）

- **改动**：`tool\\build_type_campaign.ps1` 的 `$LevelExtraArgs` island c1 `--tone-min` 0.70→**0.72**（44,907→45,126 B，+219，纯 LF 834 行，Parser PARSE_OK；备份 `D:\\L4D2_Work\\R429_backup\\`）。依据 R428 探针（141.8/8.00、140.6/8.47）。
- **全量**：`-Type island -Name all15_island_r429i -OutDir D:\\L4D2_Work\\ALL15_gen\\island -Compile -NavGenerate -Package -Install -Force`，00:20:33→00:44:10，**EXIT=0，3/3 OK，23.6 分钟**（日志 `D:\\L4D2_Work\\R429_build\\campaign.log`，32,601 B）。
- **产物**：VMF 11,818,071 / 12,038,618 / 12,156,209 B（c1 比 0.70 版恰多 1 字节）；BSP **16,799,816 / 18,157,988 / 18,174,028 B**（与 r426i 逐字节同尺寸，几何确定）；NAV **5,129,543 / 6,145,701 / 5,438,706 B**；VPK **78,611,466 B** 已安装（旧 `all15_island_r426i_campaign.vpk` 78,606,486 B 归档 `D:\\L4D2_Work\\archive\\addons_dup\\R429\\`，addons 10）；`left4dead2\\maps` loose 0。
- **校验**：三关 vbsp/vvis/vrad 日志 **0 LEAK / 0 FATAL / 0 ERROR / 0 UNBOUNDED**（R427 的 3 条 srctools 清理告警本轮未出现）；NAV 阶段三关均触发「BSP 被 nav_generate 改写 1,490,004 / 1,490,004 / 1,489,964 B → 自动第二遍对齐」，工程/游戏 BSP 与 NAV 同哈希 6/6 True。
- **smoke（全名）**：3/3 `map_line=True`、`loaded=True`、`bad=[]`、`all_loaded=true`（报告 `reports\\r339_all15_island_r429i_smoke.json`，EXIT=0）。
- **出生机位曝光**：c1 基线 174.1/22.60% → 三帧 **131.8/8.13%、138.7/8.28%、132.8/8.15%**（裁剪降 63.4–64.0%，极差 0.15 点）；c2 131.3/12.25% → 139.7/12.39%；c3 110.0/2.07% → 110.3/2.14%（c2/c3 未加参数）。
- **关键结论（方法论）**：0.72 探针的 141.8/140.6 在整包重建后**没有复现**（三帧均值 134.4，与 0.70 版四测均值 136.5 在噪声内无差别）。0.02 的曝光步进小于 vrad 烘焙噪声 ±8 点，**单帧亮度无法区分 0.70/0.72**；能稳定区分的是裁剪（0.70 四测 6.90–8.53% vs 0.72 三测 8.13–8.28%）。要把亮度真正顶进 140–170，需要 0.75 级别（≥0.05）的步进。
- **判定**：M2-15 三类（wheat / metro / island）产物全部换装、裁剪判据 3/3 达标（63.4–64.0% ≥55%）；island c1 亮度 131.8–138.7 仍低于 140 下限，按「裁剪硬判据 + 亮度近似带」口径记为**裁剪达标、亮度差 2–8 点**，如实记录不夸大。
- **数据**：`D:\\L4D2_Work\\R429_build\\campaign.log`、`smoke.log`、`r429_island_exposure.json`、`r429_c1_frames.json`；图 `reports\\r339_all15_island_r429i_c{1,2,3}_smoke.png`、`D:\\L4D2_Work\\shots\\r429_c1_remeasure{1,2}.png`。
- **参考资料（用户 2026-12-06 提供）**：`https://github.com/dreadcraftteam/l4d2_src` —— L4D2 源码参考仓库，用于核对引擎实体与光照参数（如 `SetAutoExposureMin`）的真实语义；本机自动抓取被 robots.txt 拒绝，仅登记 URL，不复制其代码。
"""

PLAN_ADD = """
## R429 收口（约 34 分钟）

- **动作**：M2-15 island c1 曝光下限 0.70→0.72 落进构建脚本并整包重建三关。
- **改动**：`build_type_campaign.ps1` 44,907→45,126 B（+219，纯 LF 834 行，PARSE_OK）；备份 `D:\\L4D2_Work\\R429_backup\\`（脚本 + 三份文档 .pre）。
- **全量**：`all15_island_r429i`，00:20:33→00:44:10，EXIT=0，3/3 OK，23.6 分钟；BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,543 / 6,145,701 / 5,438,706 B、VPK 78,611,466 B 已装、addons 10、loose 0。
- **校验**：0 LEAK / 0 FATAL / 0 ERROR / 0 UNBOUNDED；双端同哈希 6/6；smoke 3/3 `map_line=True bad=[]`。
- **曝光**：c1 三帧 131.8/8.13、138.7/8.28、132.8/8.15（裁剪降 63.4–64.0%）；c2 139.7/12.39、c3 110.3/2.14。
- **结论**：0.72 探针优势未复现；vrad 噪声 ±8 点大于 0.02 步进 → 单帧亮度不能区分 0.70/0.72，裁剪才是硬判据。island c1 记为「裁剪达标、亮度差 2–8 点」。
- **链路终止原因**：00:53:53 已完成 smoke 与三帧复测，剩余预算不足以再跑一次 0.75 整包（约 24 分钟），按 26.4① 到点终止；next_action 已写入 state。
- **收口检查**：进程 0、addons 10、loose 0、截图哨兵「干净」（EXIT=0）；回收站 C 1,091 文件 / 5,637,753 B、D 276 文件 / 309,883,368 B（只记录不代清）。
"""

NEW_LATEST = "- 最新轮次：R429 **M2-15 island c1 定格 0.72 并整包重建（M2-15 三类收口）**：`$LevelExtraArgs` island c1 0.70→0.72（44,907→45,126 B，纯 LF 834 行，PARSE_OK）；`all15_island_r429i` 全链 3/3 OK（BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,543 / 6,145,701 / 5,438,706 B、VPK **78,611,466 B** 已装、vbsp 0 LEAK/0 FATAL/0 ERROR、双端同哈希 6/6、smoke 3/3 bad=[]）；c1 三帧 131.8 / 138.7 / 132.8（裁剪 8.13–8.28%，降 63.4–64.0%），亮度均值 134.4 **未入 140–170**；0.72 探针的 141.8/140.6 未在重建后复现 → **vrad 烘焙噪声 ±8 点远大于 0.02 步进，单帧亮度区分不了 0.70/0.72，裁剪才是硬判据**。"

R429_WEAK = "- **R429 更新**：M2-15 三类产物全部换装完成，island c1 定格 0.72（VPK 78,611,466 B）。裁剪判据 3/3 达标（63.4–64.0%）；c1 亮度三帧 131.8/138.7/132.8（均值 134.4）仍差 2–8 点未入 140–170，且 0.72 探针的 141.8/140.6 未复现 → 已证实 ±8 点 vrad 烘焙噪声大于 0.02 步进，单帧亮度不能当判据。当前最弱项＝island c1 亮度是否按 0.75 再重建一次（唯一干净解法，约 24 分钟）；其次 highrise c2 corner1 机位缺口、M3-01 maze 台面 / M3-02 电梯竖井。"

NEW_CLOSE = "- 最近轮次收口：R429（2026-12-06 00:19–00:54；island c1 0.72 整包重建 + smoke 3/3，M2-15 三类收口，裁剪降 63.4–64.0%、亮度 131.8–138.7）"

NEW_NEXT = "- next_action：M2-15 已收口。下一轮优先做 highrise c2 corner1 机位补拍（stand_back 提到 700u，只读实拍，约 10 分钟）；若要继续压 island c1 亮度，改 `--tone-min 0.75` 并跑 `-Type island -Name all15_island_r430i -OutDir D:\\L4D2_Work\\ALL15_gen\\island -Compile -NavGenerate -Package -Install -Force`（约 24 分钟）。"


def read(p):
    with open(p, "rb") as f:
        return f.read().decode("utf-8")


def write(p, text):
    with open(p, "wb") as f:
        f.write(text.encode("utf-8"))


def assert_lf_only(t, name):
    assert "\r\n" not in t, name + " 应纯 LF"
    print(name, "BYTES", len(t.encode("utf-8")), "CRLF", t.count("\r\n"), "LF", t.count("\n"))


def assert_crlf(t, name):
    assert t.count("\r\n") == t.count("\n"), name + " 混入裸 LF"
    print(name, "BYTES", len(t.encode("utf-8")), "CRLF", t.count("\r\n"), "LF", t.count("\n"))


def do_master():
    t = read(MASTER)
    before = len(t.encode("utf-8"))
    assert "### M2-15 进度（R429" not in t
    t = t.rstrip("\n") + "\n" + MASTER_ADD.strip("\n") + "\n"
    write(MASTER, t)
    assert_lf_only(t, "master")
    print("master", before, "->", len(t.encode("utf-8")))


def do_plan():
    t = read(PLAN)
    before = len(t.encode("utf-8"))
    assert "## R429 收口" not in t
    add = PLAN_ADD.strip("\n").replace("\n", "\r\n")
    t = t.rstrip("\r\n") + "\r\n" + add + "\r\n"
    write(PLAN, t)
    assert_crlf(t, "plan")
    print("plan", before, "->", len(t.encode("utf-8")))


def do_state():
    t = read(STATE)
    before = len(t.encode("utf-8"))
    lines = t.split("\r\n")

    def idx(prefix):
        hits = [i for i, s in enumerate(lines) if s.startswith(prefix)]
        assert len(hits) == 1, prefix + " 命中 " + str(len(hits))
        return hits[0]

    i0 = idx("- 最新轮次：R428")
    i1 = idx("- 上五轮摘要：R423")
    old = lines[i0 : i1 + 1]
    assert len(old) == 6, "六条摘要行数异常：%d" % len(old)
    # 往下一格：旧[0..4] 变成新[1..5]，旧[5]（R423）淘汰
    new = [NEW_LATEST] + old[:5]
    lines[i0 : i1 + 1] = new

    # 最弱项区插入 R429 行（在 R428 更新之后）
    j = idx("- **R428 更新**")
    lines.insert(j + 1, R429_WEAK)

    # 收口与 next_action 整行替换
    k = idx("- 最近轮次收口：")
    lines[k] = NEW_CLOSE
    n = idx("- next_action：")
    lines[n] = NEW_NEXT

    t2 = "\r\n".join(lines)
    write(STATE, t2)
    assert_crlf(t2, "state")
    print("state", before, "->", len(t2.encode("utf-8")))


if __name__ == "__main__":
    do_master()
    do_plan()
    do_state()
    print("CLOSEOUT_OK")
