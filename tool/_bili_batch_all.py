# -*- coding: utf-8 -*-
"""批量抓取 B 站 L4D2 三方图实况视频的完整内容（简介 + 热门评论）。
用途：支撑"近五年视频都看完"——不只看标题，而是逐条读 UP 主简介里写的关卡结构、
      机关类型、时长，以及评论区玩家真正吐槽/夸的点。

设计要点：
  1) 从 reports/bili-thirdmap-index.json 读索引，只取 2021 年以后的样本（近五年）。
  2) 输出 JSONL（每行一条），支持断点续传：已抓过的 bvid 自动跳过。
  3) 每次请求间隔 0.9~1.5 秒随机，规避 B 站风控；失败重试 2 次。
  4) 评论按热度取前 15 条，过滤纯表情与过短内容。
"""
import json
import os
import random
import time
import urllib.request
import urllib.parse

# ---- 路径配置 ----
WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
IDX = os.path.join(WS, "reports", "bili-thirdmap-index.json")      # 输入：99 条索引
OUT = os.path.join(WS, "reports", "bili-all-detail.jsonl")          # 输出：逐条详情（JSONL）
LOG = os.path.join(WS, "reports", "bili-all-detail.log")            # 输出：抓取日志

# ---- 请求头：B 站接口需要 UA + Referer，否则会 412 ----
HEAD = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
}

# 近五年的起点：2021-01-01 的 Unix 时间戳
SINCE = int(time.mktime(time.strptime("2021-01-01", "%Y-%m-%d")))


def get_json(url, retry=2):
    """带 UA 请求 B 站接口；失败时退避重试，最终失败返回 None。"""
    for attempt in range(retry + 1):
        try:
            req = urllib.request.Request(url, headers=HEAD)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if attempt < retry:
                time.sleep(2 + attempt * 2)   # 递增退避
                continue
            write_log("请求失败 %s：%s" % (url[:80], e))
            return None


def write_log(msg):
    """追加一行日志并立刻打印，便于观察长任务进度。"""
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_done():
    """读取已抓取的 bvid 集合，实现断点续传。"""
    done = set()
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    done.add(json.loads(line)["bvid"])
                except Exception:
                    pass
    return done


def main():
    idx = json.load(open(IDX, encoding="utf-8"))
    # 只保留 2021-01-01 之后的条目
    todo = [x for x in idx if x["pubdate"] >= SINCE]
    todo.sort(key=lambda x: x["pubdate"])        # 按发布时间升序，便于看出年份演进
    done = load_done()
    write_log("索引 %d 条，近五年 %d 条，已完成 %d 条，本轮待抓 %d 条"
              % (len(idx), len(todo), len(done), len([x for x in todo if x["bvid"] not in done])))

    for n, x in enumerate(todo, 1):
        bv = x["bvid"]
        if bv in done:
            continue

        # 1) 视频基础信息（简介是核心：UP 主通常会在里面写关卡结构）
        v = get_json("https://api.bilibili.com/x/web-interface/view?bvid=%s" % bv)
        if not v or v.get("code") != 0:
            write_log("[%d/%d] %s 基础信息失败，跳过" % (n, len(todo), bv))
            # 记一条占位，避免下轮重复请求
            rec = {"bvid": bv, "title": x.get("title"), "pubdate": x["pubdate"],
                   "duration": x.get("duration"), "author": x.get("author"),
                   "play": x.get("play"), "failed": True}
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            continue

        d = v["data"]
        rec = {
            "bvid": bv,
            "aid": d["aid"],
            "title": d["title"],
            "pubdate": d["pubdate"],
            "pubY": time.strftime("%Y", time.localtime(d["pubdate"])),
            "duration": d["duration"],
            "author": d["owner"]["name"],
            "desc": d.get("desc", ""),
            "stat": {k: d["stat"].get(k) for k in ("view", "danmaku", "reply", "favorite", "coin", "like", "share")},
            "videos": d.get("videos", 1),        # 分 P 数
            "tname": d.get("tname", ""),
            "kw": x.get("kw", ""),
            "topReplies": [],
        }

        # 2) 热门评论（sort=2 按热度），取前 15 条
        try:
            c = get_json("https://api.bilibili.com/x/v2/reply?type=1&oid=%d&sort=2&ps=20" % d["aid"])
            if c and c.get("code") == 0 and c.get("data") and c["data"].get("replies"):
                for rp in c["data"]["replies"]:
                    msg = (rp.get("content", {}).get("message") or "").strip()
                    if len(msg) >= 6:
                        rec["topReplies"].append({"like": rp.get("like", 0), "msg": msg[:300]})
                    if len(rec["topReplies"]) >= 15:
                        break
        except Exception as e:
            write_log("%s 评论抓取异常：%s" % (bv, e))

        # 3) 逐条落盘，抓一条写一条，中断也不丢
        with open(OUT, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        write_log("[%d/%d] %s %s | %d秒 | 简介%d字 | 评论%d条"
                  % (n, len(todo), bv, rec["title"][:26], rec["duration"],
                     len(rec["desc"]), len(rec["topReplies"])))

        # 4) 随机间隔，规避风控
        time.sleep(random.uniform(0.9, 1.5))

    write_log("全部完成，输出 %s" % OUT)


if __name__ == "__main__":
    main()
