# -*- coding: utf-8 -*-
"""
r517_five_families_verify.py —— 五族产物验收闸门（只读，不写任何产物）

逐项核对：
  1) 23 关 BSP 全部可打开、0 失败（逐张打印 OK/FAIL）；
  2) family_models.csv 行数 >0，五族匹配模型路径可复核；
  3) ext.csv 前 10 列与原语料逐列一致，末尾为 family_tag；
  4) v2.csv = 原表 3271 行 + ext 31 行；
  5) 打印原 CSV 当前 mtime 供人工比对（本脚本不改文件）。
"""
import csv
import os
import sys

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOL_DIR)
from r517_five_families_scan import LEVELS, BSP_DIR, CLASSES, match_family

REPORT_DIR = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports"


def main():
    # 闸门1：23 关逐张打开
    ok = fail = 0
    from srctools.bsp import BSP
    for name in LEVELS:
        path = os.path.join(BSP_DIR, name + ".bsp")
        try:
            bsp = BSP(path)
            nfam = sum(1 for e in bsp.ents.entities
                       if e.get("classname") in CLASSES
                       and match_family(e.get("model", "")))
            ok += 1
            print("OK   %-28s family_instances=%d" % (name, nfam))
        except Exception as exc:
            fail += 1
            print("FAIL %-28s %s" % (name, exc))
    print("[闸门1] 成功 %d / 失败 %d" % (ok, fail))

    # 闸门2：family_models.csv
    fm = list(csv.DictReader(open(
        os.path.join(REPORT_DIR, "r517_bsp_family_models.csv"),
        encoding="utf-8-sig")))
    fams = sorted({r["family"] for r in fm})
    print("[闸门2] family_models 数据行=%d，含族=%s" % (len(fm), fams))

    # 闸门3：ext.csv 列名比对
    orig = next(csv.reader(open(
        os.path.join(REPORT_DIR, "r517_bsp_prop_corpus.csv"),
        encoding="utf-8-sig")))
    ext = next(csv.reader(open(
        os.path.join(REPORT_DIR, "r517_bsp_prop_corpus_ext.csv"),
        encoding="utf-8-sig")))
    print("[闸门3] ext 前10列与原表一致=%s；末尾列=%s；ext列数=%d" %
          (orig == ext[:10], ext[-1], len(ext)))

    # 闸门4：v2 行数
    v2 = list(csv.reader(open(
        os.path.join(REPORT_DIR, "r517_bsp_prop_corpus_v2.csv"),
        encoding="utf-8-sig")))
    print("[闸门4] v2 总行(含表头)=%d；数据行=%d（原表3271+ext31=3302）" %
          (len(v2), len(v2) - 1))

    # 闸门5：原 CSV mtime 快照（人工比对，不修改）
    src = os.path.join(REPORT_DIR, "r517_bsp_prop_corpus.csv")
    mt = os.path.getmtime(src)
    import datetime
    print("[闸门5] 原CSV mtime=%s size=%d" %
          (datetime.datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M:%S.%f"),
           os.path.getsize(src)))


if __name__ == "__main__":
    main()
