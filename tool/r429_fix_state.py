# -*- coding: utf-8 -*-
"""R429 修正：state 六条摘要的标签前缀没跟着轮转改（R428 还挂着「最新轮次」）。
从最后一条往前改，避免前一条改名后又被后面的规则命中。
"""
from __future__ import annotations

import os

P = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r88_autopilot_state.md"

with open(P, "rb") as f:
    t = f.read().decode("utf-8")
assert t.count("\r\n") == t.count("\n"), "state 行尾不一致"

pairs = [
    ("- 上四轮摘要：R424", "- 上五轮摘要：R424"),
    ("- 上三轮摘要：R425", "- 上四轮摘要：R425"),
    ("- 上两轮摘要：R426", "- 上三轮摘要：R426"),
    ("- 上一轮摘要：R427", "- 上两轮摘要：R427"),
    ("- 最新轮次：R428", "- 上一轮摘要：R428"),
]
for old, new in pairs:
    n = t.count(old)
    assert n == 1, "%s 命中 %d" % (old, n)
    t = t.replace(old, new)

with open(P, "wb") as f:
    f.write(t.encode("utf-8"))

lines = t.split("\r\n")
labels = [s[:12] for s in lines if s.startswith("- 最新轮次") or s.startswith("- 上一轮摘要")
          or s.startswith("- 上两轮摘要") or s.startswith("- 上三轮摘要")
          or s.startswith("- 上四轮摘要") or s.startswith("- 上五轮摘要")]
print("LABELS", labels)
print("BYTES", len(t.encode("utf-8")), "CRLF", t.count("\r\n"), "LF", t.count("\n"))
print("FIX_OK")
