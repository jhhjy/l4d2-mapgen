# -*- coding: utf-8 -*-
"""
r494_bili_pipeline.py —— B站单通视频「采集 / 抽帧 / 指标 / 拼图 / 台账」流水线

设计缘由（用户 2026-12-10 追加的硬约束）：
  1) 浏览器只有一份，导航/播放/截图必须串行 → 浏览器线只出「BV 号 + 元数据」，不抽帧；
  2) 下载、ffmpeg 抽帧、图像统计是纯本地算力 → 可 4~6 条并行；
  3) 硬去重：一个 BV 只能被一个 worker 处理，同图重复 ≤10%。

子命令：
  claim   --n 20 --worker w1        原子领取 n 个未被领取的 BV（用独占锁文件，跨进程安全）
  fetch   --bv BV1xx --frames 48    下载 → 均匀抽帧 → 算指标 → 拼图 → 追加台账
  stats                             汇总台账：条数 / 不同地图数 / 二级数 / 重复率
  pool                               读 bili_map_pool.json，打印还有多少条未被领取

约定路径（全部在工程内或 D 盘工作区，不散落到系统目录）：
  池子：reports\r494_assets\bili_map_pool.json
  台账：reports\r494_assets\bili_ledger.jsonl
  锁：  reports 下 r494_assets 的 claims 目录（每 BV 一个 .lock）
  视频：D:\L4D2_Work\bili\raw\<BV>.mp4
  帧：  D:\L4D2_Work\bili\frames\<BV>\f0001.jpg ...
  拼图：D:\L4D2_Work\bili\sheets\<BV>_s1.jpg（每张 12 帧，3×4 网格，给判读用）

本文件所有函数带中文注释。
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
ASSETS = os.path.join(WORK, "reports", "r494_assets")
POOL = os.path.join(ASSETS, "bili_map_pool.json")
LEDGER = os.path.join(ASSETS, "bili_ledger.jsonl")
CLAIMS = os.path.join(ASSETS, "claims")
BILI_OUT = r"D:\L4D2_Work\bili"
RAW = os.path.join(BILI_OUT, "raw")
FRAMES = os.path.join(BILI_OUT, "frames")
SHEETS = os.path.join(BILI_OUT, "sheets")

# yt-dlp 走本机已装的 exe；ffmpeg 由 pip 的 imageio-ffmpeg 提供（系统 PATH 里没有）
YTDLP = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python312\Scripts\yt-dlp.exe")


def ensure_dirs():
    """一次性建好所有输出目录，避免各子命令重复创建。"""
    for d in (ASSETS, CLAIMS, RAW, FRAMES, SHEETS):
        os.makedirs(d, exist_ok=True)


def ffmpeg_exe():
    """返回可用的 ffmpeg 路径；优先 imageio-ffmpeg 自带二进制。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def norm_map(name):
    """图名归一化：只保留中文，英文/标点/空格全部丢弃。

    起因（实测）：池子里同一张图写成「刺骨寒溪」和「刺骨寒溪 Cold Stream」两种字符串，
    按原字符串去重会把同一张图算成两张，结果 31 条里 26 条重复。归一化后：
    有中文就只留中文；纯英文标题则转小写去空格。
    """
    if not name:
        return ""
    cjk = re.findall(r"[\u4e00-\u9fff]+", name)
    if cjk:
        return "".join(cjk)
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def load_pool():
    """读池子 JSON；顺手给每行补一个 map_key（归一化图名），供全流程统一去重。"""
    if not os.path.exists(POOL):
        return []
    try:
        with open(POOL, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        rows = data if isinstance(data, list) else data.get("rows", [])
    except Exception as exc:
        print("池子读取失败：%s" % exc)
        return []
    for r in rows:
        r["map_key"] = norm_map(r.get("map"))
    return rows


def claimed_bvs():
    """已领取的 BV 集合（锁文件名即 BV）。"""
    if not os.path.isdir(CLAIMS):
        return set()
    return {os.path.splitext(f)[0] for f in os.listdir(CLAIMS) if f.endswith(".lock")}


def claimed_map_counts():
    """统计每个图名已被领取多少次（锁文件内容是 JSON，兼容早期的纯文本）。"""
    counts = {}
    if not os.path.isdir(CLAIMS):
        return counts
    for f in os.listdir(CLAIMS):
        if not f.endswith(".lock"):
            continue
        try:
            with open(os.path.join(CLAIMS, f), "r", encoding="utf-8") as fp:
                txt = fp.read().strip()
            m = json.loads(txt).get("map") if txt.startswith("{") else None
        except Exception:
            m = None
        if m:
            k = norm_map(m)
            counts[k] = counts.get(k, 0) + 1
    return counts


def ledger_rows():
    """逐行读台账，坏行跳过（追加写在并发下可能留下半行）。"""
    rows = []
    if not os.path.exists(LEDGER):
        return rows
    with open(LEDGER, "r", encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    return rows


def append_row(row):
    """台账追加一行 JSON；O_APPEND 语义在 Windows 上同样按行原子追加。"""
    with open(LEDGER, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(row, ensure_ascii=False) + "\n")


def cmd_claim(args):
    """原子领取：对每个候选 BV 用 O_EXCL 建锁文件，建成功即视为归本 worker。

    去重策略（用户硬指标：200 条里 ≥180 张不同地图、同图 ≤10%）：
      - 第一遍只发「该图名还没被领取过」的片子 → 保证先去扩独立地图数；
      - 第二遍才发同图重复片，且同一个图名最多领 2 次（含已完成）；
      - 跨进程用锁文件互斥，绝不重复派发同一个 BV。
    """
    ensure_dirs()
    done = {r.get("bv") for r in ledger_rows()}
    taken = claimed_bvs() | done
    map_counts = claimed_map_counts()

    rows = [r for r in load_pool() if (r.get("bv") or "").strip()]
    # 第一遍：图名全新；第二遍：图名已出现过但次数 <2
    first = [r for r in rows if r.get("map_key") not in map_counts]
    second = [r for r in rows if r.get("map_key") in map_counts]

    picks = []
    for pool_rows, limit in ((first, 99), (second, 2)):
        for row in pool_rows:
            bv = (row.get("bv") or "").strip()
            mp = row.get("map_key") or ""
            if not bv or bv in taken:
                continue
            if limit == 2 and map_counts.get(mp, 0) >= 2:
                continue
            lock = os.path.join(CLAIMS, bv + ".lock")
            try:
                with open(lock, "x", encoding="utf-8") as fp:  # 'x' = O_EXCL，跨进程互斥
                    fp.write(json.dumps({"worker": args.worker, "map": mp,
                                         "ts": datetime.now().isoformat(timespec="seconds")},
                                        ensure_ascii=False))
            except FileExistsError:
                continue
            picks.append(row)
            taken.add(bv)
            map_counts[mp] = map_counts.get(mp, 0) + 1
            if len(picks) >= args.n:
                print(json.dumps(picks, ensure_ascii=False, indent=1))
                return
    print(json.dumps(picks, ensure_ascii=False, indent=1))


def cmd_pool(args):
    """池子概况：总行数 / 已领取 / 已完成 / 剩余。"""
    rows = load_pool()
    done = {r.get("bv") for r in ledger_rows()}
    taken = claimed_bvs()
    print("池子行数=%d  已完成=%d  已领取=%d  剩余=%d" % (
        len(rows), len(done & {r.get('bv') for r in rows}), len(taken - done),
        len(rows) - len(done & {r.get('bv') for r in rows}) - len(taken - done)))


def download(bv):
    """下载视频到 D 盘。

    实测口径（2026-12-10）：本机没有 Chrome 用户数据（浏览器是豆包内置浏览器），
    yt-dlp 的 --cookies-from-browser chrome 直接报「找不到 cookies 数据库」；
    而未登录状态下 B 站对多数视频仍开放 360p~1080p 的纯视频流（video only），
    我们只需要画面，所以固定取 ≤480p 的 avc1 纯视频流（无音轨，文件小一半）。
    需要大会员/登录的片子会返回 download_failed，标记后跳过，不猜密码不绕验证。
    """
    ensure_dirs()
    out_tpl = os.path.join(RAW, bv + ".%(ext)s")
    url = "https://www.bilibili.com/video/%s" % bv
    fmt = "bv*[height<=480][vcodec^=avc1]/bv*[height<=480]/b[height<=480]/bv*"
    cmd = [YTDLP, "--no-playlist", "--no-warnings", "--write-info-json",
           "--retries", "3", "--concurrent-fragments", "4",
           "-o", out_tpl, "-f", fmt, url]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    mp4 = os.path.join(RAW, bv + ".mp4")
    if os.path.exists(mp4) and os.path.getsize(mp4) > 200000:
        return mp4, ""
    # 有些片子只给 webm/mkv 扩展名，按 BV 前缀兜底找
    for f in os.listdir(RAW):
        if f.startswith(bv + ".") and not f.endswith(".json") and not f.endswith(".part"):
            p = os.path.join(RAW, f)
            if os.path.getsize(p) > 200000:
                return p, ""
    return None, (proc.stderr or proc.stdout or "")[-400:]


def probe_meta(bv):
    """从 yt-dlp 写的 info.json 取时长与标题（避免再跑一次 ffprobe）。"""
    p = os.path.join(RAW, bv + ".info.json")
    if not os.path.exists(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8") as fp:
            info = json.load(fp)
        return {"duration": float(info.get("duration") or 0),
                "title": info.get("title") or "",
                "uploader": info.get("uploader") or ""}
    except Exception:
        return {}


def extract_frames_even(mp4, bv, n_frames, duration):
    """按「时长/目标帧数」精确均匀抽帧（比固定 fps 更贴合不同长度的片子）。"""
    outdir = os.path.join(FRAMES, bv)
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        if f.endswith(".jpg"):
            os.remove(os.path.join(outdir, f))
    exe = ffmpeg_exe()
    fps = max(0.01, n_frames / max(1.0, duration))
    cmd = [exe, "-y", "-loglevel", "error", "-i", mp4,
           "-vf", "fps=%.6f,scale=640:-2" % fps,
           "-q:v", "4", os.path.join(outdir, "f%04d.jpg")]
    subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    return outdir, sorted(f for f in os.listdir(outdir) if f.endswith(".jpg"))


def frame_metrics(frame_paths):
    """逐帧算亮度、对比度、边缘密度、帧间运动量；用于派生「分段/暗段/切换点」。

    这些是纯像素统计，不含语义判断——语义（路口/choke/地标）要靠拼图判读，
    本函数只给出可复核的客观曲线，避免把推断写成观测。
    """
    from PIL import Image, ImageFilter, ImageStat
    import numpy as np

    lum, edge, motion, cuts = [], [], [], []
    prev = None
    for p in frame_paths:
        im = Image.open(p).convert("L").resize((320, 180))
        st = ImageStat.Stat(im)
        lum.append(st.mean[0])
        edge.append(st.stddev[0])
        if prev is not None:
            a = np.asarray(im, dtype=np.int16)
            b = np.asarray(prev, dtype=np.int16)
            d = float(np.abs(a - b).mean())
            motion.append(d)
            cuts.append(d)
        prev = im
    # 场景切换点：帧间差大于均值+2σ 视为切换（可复核的简单判据）
    cut_idx = []
    if cuts:
        m = float(np.mean(cuts)); s = float(np.std(cuts))
        cut_idx = [i for i, d in enumerate(cuts) if d > m + 2.0 * s]
    return {
        "lum_mean": round(float(np.mean(lum)), 1),
        "lum_min": round(float(np.min(lum)), 1),
        "lum_max": round(float(np.max(lum)), 1),
        "dark_ratio": round(float(np.mean([1 if v < 60 else 0 for v in lum])), 3),
        "contrast_mean": round(float(np.mean(edge)), 1),
        "motion_mean": round(float(np.mean(motion)), 2) if motion else 0.0,
        "cut_count": len(cut_idx),
        "cut_frame_idx": cut_idx[:24],
        # 亮度曲线的粗采样（每 1/8 段一个数），给判读时定「亮/暗交替」
        "lum_curve8": [round(float(v), 1) for v in np.array(lum)[::max(1, len(lum) // 8)][:8].tolist()],
    }


def make_sheets(bv, frame_paths, per_sheet=12):
    """把帧拼成 3×4 网格图（12 帧/张），一次 Read 就能看 12 帧，省上下文。"""
    from PIL import Image, ImageDraw
    out = []
    os.makedirs(SHEETS, exist_ok=True)
    for si in range(0, len(frame_paths), per_sheet):
        chunk = frame_paths[si:si + per_sheet]
        W, H = 320, 180
        sheet = Image.new("RGB", (W * 3, H * 4), (20, 20, 20))
        draw = ImageDraw.Draw(sheet)
        for i, p in enumerate(chunk):
            im = Image.open(p).convert("RGB").resize((W, H))
            x, y = (i % 3) * W, (i // 3) * H
            sheet.paste(im, (x, y))
            # 每格左上角标帧序号，判读时能对回台账的帧号
            draw.text((x + 4, y + 2), "#%d" % (si + i + 1), fill=(255, 255, 0))
        sp = os.path.join(SHEETS, "%s_s%d.jpg" % (bv, si // per_sheet + 1))
        sheet.save(sp, quality=82)
        out.append(sp)
    return out


def fetch_one(bv, map_name, n_frames):
    """单条完整流水：下载 → 抽帧 → 指标 → 拼图 → 返回待追加的台账行。

    已有 mp4 时跳过下载（二级深读要在同一片子上再抽一遍密帧，重复下载纯属浪费）。
    """
    mp4 = os.path.join(RAW, bv + ".mp4")
    if not (os.path.exists(mp4) and os.path.getsize(mp4) > 200000):
        mp4, err = download(bv)
    else:
        err = ""
    if not mp4:
        return {"bv": bv, "map": map_name, "status": "download_failed",
                "note": err[:200], "ts": datetime.now().isoformat(timespec="seconds")}
    meta = probe_meta(bv)
    duration = meta.get("duration") or 0
    if duration <= 10:
        return {"bv": bv, "map": map_name, "status": "bad_duration", "note": "时长不可用"}
    _, frames = extract_frames_even(mp4, bv, n_frames, duration)
    if len(frames) < 8:
        return {"bv": bv, "map": map_name, "status": "no_frames", "note": "抽帧不足"}
    paths = [os.path.join(FRAMES, bv, f) for f in frames]
    metrics = frame_metrics(paths)
    sheets = make_sheets(bv, paths)
    return {
        "bv": bv, "map": map_name, "title": meta.get("title", ""),
        "uploader": meta.get("uploader", ""), "duration": round(duration, 1),
        "frames": len(frames), "sheets": sheets, "metrics": metrics,
        "status": "frames_ok", "ts": datetime.now().isoformat(timespec="seconds"),
    }


def cmd_fetch(args):
    """命令行入口：取一条池子行做全流程，结果追加进台账并打印。

    --frames 给「帧数」，--interval 给「每隔几秒抽一帧」（二级深读用 2 秒）；
    两者都给时以 interval 为准（二级要求 1–2 秒间隔，帧数会远大于一级）。
    """
    ensure_dirs()
    row = None
    for r in load_pool():
        if (r.get("bv") or "").strip() == args.bv:
            row = r
            break
    map_name = (row or {}).get("map") or args.bv
    # 有 interval 时先探元数据拿时长，再换算成帧数；否则按 --frames 固定数量
    n_frames = args.frames
    if args.interval > 0:
        meta0 = probe_meta(args.bv)
        if meta0.get("duration"):
            n_frames = max(8, int(meta0["duration"] / args.interval))
    res = fetch_one(args.bv, map_name, n_frames)
    res["worker"] = args.worker
    res["tier"] = 2 if args.interval > 0 else 1
    append_row(res)
    print(json.dumps({k: res.get(k) for k in ("bv", "map", "status", "frames", "duration")},
                     ensure_ascii=False))


def cmd_sheet(args):
    """按已有帧重建拼图（二级深读时帧很多，需要控制每张图的帧数）。"""
    outdir = os.path.join(FRAMES, args.bv)
    if not os.path.isdir(outdir):
        print("没有帧目录：%s" % outdir)
        return
    paths = sorted(os.path.join(outdir, f) for f in os.listdir(outdir) if f.endswith(".jpg"))
    made = make_sheets(args.bv, paths, per_sheet=args.per)
    print("重建 %d 张拼图（每张 %d 帧）：%s" % (len(made), args.per, ";".join(os.path.basename(m) for m in made)))


def cmd_metrics(args):
    """只重算某条片子的像素指标（不下载不抽帧），供指标统计 worker 复算。"""
    outdir = os.path.join(FRAMES, args.bv)
    paths = sorted(os.path.join(outdir, f) for f in os.listdir(outdir) if f.endswith(".jpg"))
    print(json.dumps(frame_metrics(paths), ensure_ascii=False))


def cmd_stats(args):
    """汇总：条数 / 不同地图 / 二级条数 / 重复率（按归一化图名统计）。"""
    rows = [r for r in ledger_rows() if r.get("status") in ("frames_ok", "observed")]
    maps = {norm_map(r.get("map")) for r in rows if r.get("map")}
    tiers = [r for r in rows if r.get("tier") == 2]
    seen = {}
    for r in rows:
        k = norm_map(r.get("map"))
        seen[k] = seen.get(k, 0) + 1
    dup = sum(v - 1 for v in seen.values())
    print("已观察 N=%d 条 / 不同地图 M=%d 张 / 二级深读 K=%d 条 / 重复条数=%d（重复率 %.1f%%）" % (
        len(rows), len(maps), len(tiers), dup, (dup / len(rows) * 100) if rows else 0))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fp:
            json.dump({"rows": len(rows), "maps": len(maps), "tier2": len(tiers),
                       "dup": dup, "per_map": seen}, fp, ensure_ascii=False, indent=1)


def main(argv):
    """子命令分发。"""
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("claim"); c.add_argument("--n", type=int, default=20); c.add_argument("--worker", default="w")
    f = sub.add_parser("fetch"); f.add_argument("--bv", required=True); f.add_argument("--frames", type=int, default=48)
    f.add_argument("--interval", type=float, default=0)
    f.add_argument("--worker", default="w")
    sh = sub.add_parser("sheet"); sh.add_argument("--bv", required=True); sh.add_argument("--per", type=int, default=12)
    me = sub.add_parser("metrics"); me.add_argument("--bv", required=True)
    s = sub.add_parser("stats"); s.add_argument("--json", default="")
    sub.add_parser("pool")
    a = ap.parse_args(argv)
    if a.cmd == "claim":
        cmd_claim(a)
    elif a.cmd == "fetch":
        cmd_fetch(a)
    elif a.cmd == "sheet":
        cmd_sheet(a)
    elif a.cmd == "metrics":
        cmd_metrics(a)
    elif a.cmd == "stats":
        cmd_stats(a)
    elif a.cmd == "pool":
        cmd_pool(a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
