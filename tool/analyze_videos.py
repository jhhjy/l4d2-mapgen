"""对重点参考视频做全帧扫描 + 2fps 色彩统计 + 24 帧接触表。

说明：
- cap.grab() 会逐帧解码但不转 RGB，保证“每一帧都被扫过”；
- 每 0.5 秒取一帧做统计，避免漏掉短暂镜头；
- 每条约 24 张均匀采样帧拼成 6×4 接触表，供人眼核对。
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "references" / "bili"
DEEP = REF / "deep"
OUT_SHEETS = REF / "deep_sheets"
OUT_FRAMES = REF / "deep_frames"
META = json.loads((REF / "up_collection.json").read_text(encoding="utf-8"))
TITLES = {v["bvid"]: v["title"] for v in META}


def frame_stats(frame: np.ndarray) -> tuple[float, float, float, float, float]:
    h, w = frame.shape[:2]
    # 去掉 HUD 底部 12%，左右各 4%
    crop = frame[int(h * 0.04):int(h * 0.88), int(w * 0.04):int(w * 0.96)]
    a = cv2.resize(crop, (160, 90), interpolation=cv2.INTER_AREA)
    b, g, r = a[..., 0].astype(np.float32), a[..., 1].astype(np.float32), a[..., 2].astype(np.float32)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    warm = float(((r > b + 12) & (r > 55) & (lum > 45)).mean())
    green = float(((g > r + 8) & (g > b + 6) & (lum > 25)).mean())
    sky = float(((b >= r - 4) & (lum > 110)).mean())
    dark = float((lum < 45).mean())
    return warm, green, sky, dark, float(lum.mean())


def process(video: Path, label: str, title: str) -> dict | None:
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        print("OPEN FAIL", video)
        return None
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    step = max(1, int(fps / 2))
    want = 24
    times = [int(total * i / want) for i in range(want)] if total else []
    want_set = set(times)
    vals = []
    picks = []
    idx = 0
    next_pick = 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if idx % step == 0:
            ok, frame = cap.retrieve()
            if ok and frame is not None:
                vals.append(frame_stats(frame))
                if next_pick < want and idx >= times[next_pick]:
                    picks.append((idx, frame.copy()))
                    next_pick += 1
        idx += 1
    cap.release()
    if not vals:
        return None
    arr = np.asarray(vals, dtype=np.float32)
    warm, green, sky, dark, lum = arr.mean(axis=0)
    score = warm * 2.0 - green * 1.2 - dark * 1.5 + (lum / 255.0) * 0.6
    OUT_FRAMES.mkdir(parents=True, exist_ok=True)
    thumbs = []
    for i, (fi, frame) in enumerate(picks):
        p = OUT_FRAMES / f"{label}_{i:02d}.jpg"
        cv2.imwrite(str(p), frame, [cv2.IMWRITE_JPEG_QUALITY, 88])
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb).resize((320, 180), Image.Resampling.LANCZOS)
        thumbs.append((fi, im))
    cols, rows = 6, 4
    sheet = Image.new("RGB", (cols * 320, rows * 210), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for i, (fi, im) in enumerate(thumbs[:cols * rows]):
        x, y = (i % cols) * 320, (i // cols) * 210
        sheet.paste(im, (x, y))
        d.text((x + 4, y + 182), f"{fi/fps/60:.1f}min", fill=(235, 235, 235))
    OUT_SHEETS.mkdir(parents=True, exist_ok=True)
    sheet_path = OUT_SHEETS / f"{label}.jpg"
    sheet.save(sheet_path, quality=90)
    print(f"{label}: frames={idx} samples={len(vals)} fps={fps:.2f} dur={total/fps:.0f}s "
          f"warm={warm:.2f} green={green:.2f} dark={dark:.2f} lum={lum:.0f} score={score:.3f}")
    return {
        "bvid": label, "title": title, "file": str(video), "fps": fps,
        "frame_count": idx, "duration": round(total / fps, 1), "samples": len(vals),
        "warm": round(float(warm), 4), "green": round(float(green), 4),
        "sky": round(float(sky), 4), "dark": round(float(dark), 4),
        "lum": round(float(lum), 1), "score": round(float(score), 4),
        "sheet": str(sheet_path.relative_to(ROOT)),
    }


def main() -> int:
    vids = []
    main_video = REF / "deadcenter28.f30032.mp4"
    if main_video.exists():
        vids.append(("MAIN_DEADCENTER28", main_video, "死亡中心：28年后（主参考）"))
    for p in sorted(DEEP.glob("*.mp4")):
        label = p.stem
        vids.append((label, p, TITLES.get(label, label)))
    rows = []
    for label, path, title in vids:
        r = process(path, label, title)
        if r:
            rows.append(r)
    (REF / "video_metrics.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("done", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
