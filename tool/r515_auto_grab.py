# -*- coding: utf-8 -*-
"""
r515_auto_grab.py —— R515 线2：自动扫描已下载未抽帧的片，按比例抽 birth/mid/finale 三帧。

用法：python tool\\r515_auto_grab.py
扫描 reports\\r515_dl_list.json 中已存在本地 mp4、且 reports\\r515_frame_shots 下
尚无该 BV 帧图的条目，读取 info.json 实际时长，按 0.12/0.45/0.82 抽三帧落盘。
已抽过的 BV 跳过，可反复运行。
"""
import json
import os

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
RAW = r"D:\L4D2_Work\bili\raw"
SHOTS = os.path.join(WORK, "reports", "r515_shots_auto.json")
OUTDIR = os.path.join(WORK, "reports", "r515_frame_shots")


def main():
    dl = json.load(open(os.path.join(WORK, "reports", "r515_dl_list.json"), encoding="utf-8"))
    done = {f.split("_")[0] for f in os.listdir(OUTDIR) if f.endswith(".jpg")}
    shots = []
    for bv in dl:
        if bv in done:
            continue
        if not os.path.exists(os.path.join(RAW, bv + ".mp4")):
            continue
        info = os.path.join(RAW, bv + ".info.json")
        dur = json.load(open(info, encoding="utf-8")).get("duration", 0)
        if dur < 60:
            continue
        for frac, tag in [(0.12, "birth"), (0.45, "mid"), (0.82, "finale")]:
            shots.append({"bv": bv, "t": round(dur * frac), "note": tag})
    json.dump(shots, open(SHOTS, "w", encoding="utf-8"), ensure_ascii=False)
    print("待抽 %d 条片，生成 %d 帧点 -> %s" % (len({s['bv'] for s in shots}), len(shots), SHOTS))


if __name__ == "__main__":
    main()
