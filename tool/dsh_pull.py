# -*- coding: utf-8 -*-
"""拉取 DSH outbox（增量），打印并推进游标。只读，不向 DSH 发任何东西。"""
import json
import urllib.request
import pathlib

BASE = pathlib.Path(r"C:\Users\<user>\.dsh\ai-bridge")
EP = BASE / "endpoint.json"
CUR = BASE / "outbox-cursor.txt"


def main():
    ep = json.load(open(EP, encoding="utf-8"))
    url, token = ep["url"], ep["token"]
    since = CUR.read_text(encoding="utf-8").strip() if CUR.exists() else ""

    q = url + "/outbox?token=" + token
    if since:
        q += "&since=" + since

    with urllib.request.urlopen(q, timeout=25) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))

    items = data.get("items") or []
    now = str(data.get("now") or "")
    print("=== items=%d  since=%s  now=%s ===" % (len(items), since, now))
    for i, it in enumerate(items, 1):
        at = it.get("at", "")
        kind = it.get("kind", "")
        text = (it.get("text") or "").strip()
        print("\n--- [%d] %s  %s  (%d chars) ---" % (i, at, kind, len(text)))
        print(text)

    if now:
        CUR.write_text(now, encoding="utf-8")


if __name__ == "__main__":
    main()
