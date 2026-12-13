# -*- coding: utf-8 -*-
"""
r494_tier1_append.py —— w2 一级观察记录追加工具

用法：
  python tool\r494_tier1_append.py <record.json>
读取 record.json（单条一级记录字典），追加一行 JSON 到 bili_tier1_w2.jsonl。
本脚本只写 w2 自己的产出文件，避免多 worker 并发覆盖。
所有代码带中文注释。
"""
import json
import os
import sys

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
OUT = os.path.join(WORK, "reports", "r494_assets", "bili_tier1_w2.jsonl")


def main(argv):
    """主入口：读入 JSON 文件，补 worker 字段，按行追加。"""
    if len(argv) < 2:
        print("用法: python r494_tier1_append.py <record.json>")
        return 1
    with open(argv[1], "r", encoding="utf-8") as fp:
        rec = json.load(fp)
    # 固定归属 w2
    rec["worker"] = "w2"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("已追加 seq=%s bv=%s" % (rec.get("seq"), rec.get("bv")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
