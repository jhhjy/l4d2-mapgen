# -*- coding: utf-8 -*-
"""
r494_nav_gate.py —— NAV 连通性闸门（把「生成成功」和「走得通」分开判）

为什么需要它：
  现有流水线（tool/nav_generate_map.ps1 + build_all_15maps.ps1）的 NAV 验收是
  「nav_pass / 双端哈希一致 / console 无告警行」。这三条只能证明引擎确实写出了
  .nav，不能证明这张图是连通的。实测（2026-12-10）：
    官方 c2m1_highway.nav      6461 区域 / 1 个连通块 / 主块 100.0%
    all15_metro_r426m_c1.nav   2861 区域 / 33 块 / 主块 86.2%（394 区域走不到）
    all15_cruise_r493_c1.nav   1518 区域 / 50 块 / 主块 82.6%（264 区域走不到）
  也就是说：船上的上层建筑顶、直升机甲板、各层小舱室各自成了孤岛，
  玩家和 BOT 都进不去——这类问题和「有没有源码」无关，是判据没写进去。

判据（两条阈值，都可调）：
  1) 主块占比 >= 0.95（outside_main / areas <= 0.05）：允许少量装饰性残留
     区域（官方图也有 0~2% 的非主块区域），但不允许成规模的孤岛。
  2) 连通块数 <= 8：官方三张抽样图分别是 1 / 3 / 6 块，取 8 作上限留余量。

用法：
  python tool/r494_nav_gate.py <a.nav> [<b.nav> ...] [--main 0.95] [--comps 8] [--json out.json]
  退出码：0 = 全过；1 = 有图不合格；2 = 参数/文件错。
本文件所有函数带中文注释。
"""
import json
import os
import sys
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r494_nav_conn_audit as audit  # noqa: E402  复用连通块审计，避免重复实现


def judge(result: Dict[str, Any], min_main_share: float, max_comps: int) -> Dict[str, Any]:
    """对单张图的审计结果下判定，返回是否通过 + 不合格的具体理由。"""
    if "error" in result:
        return {"file": result["file"], "pass": False, "reason": "解析失败：" + result["error"]}

    reasons = []
    if result["main_share"] < min_main_share:
        reasons.append("主块占比 %.1f%% < 阈值 %.1f%%（%d 个区域走不到）" % (
            result["main_share"] * 100, min_main_share * 100, result["outside_main"]))
    if result["components"] > max_comps:
        reasons.append("连通块 %d > 阈值 %d" % (result["components"], max_comps))

    return {
        "file": result["file"],
        "pass": not reasons,
        "areas": result["areas"],
        "components": result["components"],
        "main_share": result["main_share"],
        "outside_main": result["outside_main"],
        # 不合格时给出最大的几个孤岛，直接指到 Hammer 里该看的位置
        "worst_blocks": result["detail"][1:4] if reasons else [],
        "reason": "；".join(reasons) if reasons else "通过",
    }


def main(argv: List[str]) -> int:
    """命令行入口：批量判定并汇总，任一不合格即返回 1。"""
    files: List[str] = []
    out_json = None
    min_main = 0.95
    max_comps = 8
    i = 1
    while i < len(argv):
        tok = argv[i]
        if tok == "--json" and i + 1 < len(argv):
            out_json = argv[i + 1]; i += 2
        elif tok == "--main" and i + 1 < len(argv):
            min_main = float(argv[i + 1]); i += 2
        elif tok == "--comps" and i + 1 < len(argv):
            max_comps = int(argv[i + 1]); i += 2
        else:
            files.append(tok); i += 1

    if not files:
        print("用法：python tool/r494_nav_gate.py <a.nav> [...] [--main 0.95] [--comps 8] [--json out.json]")
        return 2

    verdicts = [judge(audit.audit_one(f), min_main, max_comps) for f in files]

    fails = 0
    print("%-46s %5s %5s %7s %8s  %s" % ("file", "areas", "comps", "main%", "outside", "判定"))
    for v in verdicts:
        name = os.path.basename(v["file"])
        if "areas" not in v:
            print("%-46s  %s" % (name, v["reason"]))
            fails += 1
            continue
        print("%-46s %5d %5d %7.1f %8d  %s" % (
            name, v["areas"], v["components"], v["main_share"] * 100,
            v["outside_main"], "PASS" if v["pass"] else "FAIL " + v["reason"]))
        if not v["pass"]:
            fails += 1

    if out_json:
        with open(out_json, "w", encoding="utf-8") as fp:
            json.dump(verdicts, fp, ensure_ascii=False, indent=1)
        print("\n已写出：%s" % out_json)

    print("\n合计 %d 张：通过 %d，不合格 %d" % (len(verdicts), len(verdicts) - fails, fails))
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
