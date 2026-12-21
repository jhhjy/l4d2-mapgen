# -*- coding: utf-8 -*-
"""
R603 亮窗“逐间开灯”三档变体贴图生成器（R602b 落地）
=====================================================================
背景：现有 coord2map/window_lit_warm / window_lit_cool 只有“整幅均匀亮”一种状态，
夜里配楼像一块块发光的黄/蓝白板，缺真实办公楼“整层亮 / 半拉百叶调暗 / 只留台灯与显示器”
的层次。R602 研究计划（D:\\L4D2_Work\\_r602_study\\r602_city_night_plan.md §3②）要求新增
6 张不改旧名的变体：

  暖色（酒店/商业/居住气质）: window_lit_warm_hi / _dim / _sil
  冷色（办公/科技气质）      : window_lit_cool_hi / _dim / _sil

  hi  = 整间全亮：吊顶线性灯带 + 亮墙 + 办公桌/椅/显示器剪影（最亮档）
  dim = 半拉百叶 + 一侧隔断：上部百叶透光、下部只剩暖/冷漫射光（中亮档）
  sil = 只留局部光源：桌面台灯暖光池、显示器冷光/暖光小屏、窗边反光（暗档）

每张 1024×512（2 开间 × 1 层，宽高比≈2:1，贴近 196×130u 面板），全部 UnlitGeneric
自发光，不带 alpha。产出同时写回仓库 materials/coord2map 与游戏左4死2 materials/coord2map，
无需重打 VPK 即可被新编译 BSP 引用（旧名 window_lit_warm/cool 不动，避免影响合成楼）。

用法：
  python make_r603_litwindows.py            # 全量生成 + 入库 + 镜像游戏目录
  python make_r603_litwindows.py --no-deploy  # 只生成预览到 D:\\L4D2_Work\\_r603_litwin
"""
import os
import sys
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from srctools.vtf import VTF, ImageFormats

OUT_DIR = r"D:\L4D2_Work\_r603_litwin"
REPO_MAT = r"D:\L4D2_Work\repo\materials\coord2map"
GAME_MAT = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"

W, H = 1024, 512
# 两开间：每开间 512px 宽；窗框像素（顶框/底窗台/中竖梃/左右框）
FRAME_TOP, FRAME_BOT = 22, 26
BAY_W = W // 2
MULL = 14

# 暖 / 冷两套色板：顶棚灯带、墙面上/下、桌面漫射、桌面暗部
PAL = {
    "warm": {
        "tube": (255, 240, 206),
        "ceil": (250, 214, 158),
        "wall_hi": (242, 184, 112),
        "wall_lo": (156, 92, 46),
        "floor": (62, 38, 24),
        "desk": (40, 26, 16),
        "accent": (255, 176, 84),   # 台灯暖光
        "screen": (168, 206, 236),  # 显示器冷白光
        "blind": (206, 150, 86),
        "frame": (26, 22, 18),
    },
    "cool": {
        "tube": (222, 242, 255),
        "ceil": (190, 220, 250),
        "wall_hi": (166, 200, 236),
        "wall_lo": (74, 104, 138),
        "floor": (26, 36, 48),
        "desk": (16, 24, 34),
        "accent": (255, 214, 150),  # 加班台灯仍为暖色，形成冷暖对比
        "screen": (150, 224, 255),
        "blind": (140, 174, 206),
        "frame": (16, 20, 26),
    },
}


def _grad_v(h, top, bot, y0=0, y1=H):
    """竖直渐变：返回 (H, 3) 数组，y0..y1 区间从 top 渐变到 bot，区间外夹取值。"""
    ys = np.arange(h, dtype=np.float32)
    t = np.clip((ys - y0) / max(y1 - y0, 1), 0, 1)[:, None]
    return np.array(top, np.float32)[None, :] * (1 - t) + np.array(bot, np.float32)[None, :] * t


def _base_room(kind, level, rng):
    """绘制一间带进深的房间底图（不含窗框与家具）。

    level: 'hi' | 'dim' | 'sil'，决定亮度倍率与是否叠加百叶/局部光池。
    返回 float32 (H, W, 3) 数组。
    """
    p = PAL[kind]
    # 亮度倍率：hi 为完整照明，dim 压到约 72%，sil 压到约 26%（后面再叠加局部光池）
    k = {"hi": 1.0, "dim": 0.72, "sil": 0.26}[level]
    # 房间背景：顶棚 0~86px，墙面 86~430px，地面 430~H
    col_top = np.array(p["ceil"], np.float32) * k
    col_wall_hi = np.array(p["wall_hi"], np.float32) * k
    col_wall_lo = np.array(p["wall_lo"], np.float32) * k
    col_floor = np.array(p["floor"], np.float32) * (0.75 + 0.25 * k)
    g_ceil = _grad_v(H, col_top, col_top * 0.92, 0, 86)
    g_wall = _grad_v(H, col_wall_hi, col_wall_lo, 86, 430)
    g_floor = _grad_v(H, col_floor, col_floor * 0.72, 430, H)
    rows = np.zeros((H, 3), np.float32)
    rows[:86] = g_ceil[:86]
    rows[86:430] = g_wall[86:430]
    rows[430:] = g_floor[430:]
    arr = np.broadcast_to(rows[:, None, :], (H, W, 3)).astype(np.float32).copy()
    # 房间进深：中间略亮（顶灯投影中心），左右两侧压暗 ~10%，形成体积感
    xs = np.linspace(-1, 1, W, dtype=np.float32)
    depth = (1.0 - 0.10 * xs ** 2)[None, :, None]
    arr *= depth

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

    # ---- 百叶 / 隔断 ----
    dr = ImageDraw.Draw(img, "RGBA")
    if level == "dim":
        # 每开间百叶从顶部拉下一半左右（高度随机 42%~58%），横向叶片条纹
        for b in range(2):
            x0 = b * BAY_W + MULL // 2
            x1 = (b + 1) * BAY_W - MULL // 2
            drop = int(rng.uniform(0.34, 0.56) * (H - FRAME_TOP - FRAME_BOT))
            blind_h = drop + FRAME_TOP
            # 半透百叶底：透出后面的光，把上半截整体染成百叶色并轻微压暗
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov, "RGBA")
            od.rectangle([x0, FRAME_TOP, x1, blind_h], fill=tuple(p["blind"]) + (92,))
            for yy in range(FRAME_TOP + 6, blind_h, 8):
                od.rectangle([x0, yy, x1, yy + 2], fill=(20, 16, 12, 70))
            # 百叶下沿投下的阴影
            od.rectangle([x0, blind_h, x1, blind_h + 10], fill=(0, 0, 0, 60))
            img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
            dr = ImageDraw.Draw(img, "RGBA")
        # 一侧隔断：在其中一个开间靠边立一段暗色隔墙（房间被分成大小间）
        px = BAY_W + int(BAY_W * rng.uniform(0.28, 0.42))
        dr.rectangle([px, 118, px + 26, 430], fill=tuple(int(v * 0.55) for v in p["wall_lo"]) + (220,))
    elif level == "sil":
        # 暗档：只留局部光池（第 4 步叠加），背景更接近熄灯后的暗蓝灰，不是纯黑
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov, "RGBA")
        od.rectangle([0, 0, W, H], fill=(6, 10, 18, 105))  # 熄灯后的夜色玻璃反射压暗
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        dr = ImageDraw.Draw(img, "RGBA")
        # 熄灭的百叶全部拉下（暗色条纹），只从缝隙漏一点点外界反光
        for b in range(2):
            x0 = b * BAY_W + MULL // 2
            x1 = (b + 1) * BAY_W - MULL // 2
            for yy in range(FRAME_TOP + 4, H - FRAME_BOT, 10):
                dr.rectangle([x0, yy, x1, yy + 3], fill=(46, 54, 68, 76))
    return img, arr


def _draw_furniture(img, kind, level, rng, bay):
    """在单个开间内画室内剪影与光源（桌面、显示器、椅子、顶灯、台灯等）。"""
    p = PAL[kind]
    dr = ImageDraw.Draw(img, "RGBA")
    x0 = bay * BAY_W + MULL // 2 + 8
    x1 = (bay + 1) * BAY_W - MULL // 2 - 8
    wbay = x1 - x0

    # 1) 吊顶线性灯带：hi 整条亮；dim 隔一盏亮（部分灯管关掉）；sil 全关（只留微弱反光）
    #    位置：y 约 46..66，中间 70% 宽度，再画两侧反光晕
    ty0, ty1 = 46, 64
    lx0 = x0 + int(wbay * 0.12)
    lx1 = x1 - int(wbay * 0.12)
    if level == "hi":
        # 灯带本体接近纯白（带冷/暖色温），外圈柔光
        halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo, "RGBA")
        hd.rounded_rectangle([lx0 - 10, ty0 - 12, lx1 + 10, ty1 + 14], radius=20, fill=tuple(p["tube"]) + (110,))
        halo = halo.filter(ImageFilter.GaussianBlur(12))
        img.alpha_composite(halo) if img.mode == "RGBA" else img.paste(Image.alpha_composite(img.convert("RGBA"), halo).convert("RGB"))
        dr = ImageDraw.Draw(img, "RGBA")
        dr.rounded_rectangle([lx0, ty0, lx1, ty1], radius=4, fill=tuple(p["tube"]) + (255,))
        # 灯带下沿墙面洗亮一条
        dr.rectangle([lx0, ty1 + 4, lx1, ty1 + 20], fill=tuple(p["tube"]) + (46,))
    elif level == "dim":
        # 只有一半灯管亮（隔一段亮一段），亮度也降一档
        seg_w = (lx1 - lx0) // 4
        for i in range(0, 4, 2):
            a = lx0 + i * seg_w
            b = a + seg_w - 10
            dr.rounded_rectangle([a, ty0 + 2, b, ty1 - 2], radius=3, fill=tuple(int(v * 0.84) for v in p["tube"]) + (210,))
        # 另两段是熄灭的灯管：暗灰线条
        for i in range(1, 4, 2):
            a = lx0 + i * seg_w
            b = a + seg_w - 10
            dr.rounded_rectangle([a, ty0 + 5, b, ty1 - 5], radius=3, fill=(36, 34, 32, 180))
    else:
        # sil：灯带熄灭，只留极暗的灯具轮廓
        dr.rounded_rectangle([lx0, ty0 + 4, lx1, ty1 - 4], radius=3, fill=(40, 44, 50, 150))

    # 2) 后墙装饰：一块深色吸音板/书架轮廓，打破纯色墙
    px0 = x0 + int(wbay * rng.uniform(0.05, 0.12))
    px1 = px0 + int(wbay * rng.uniform(0.24, 0.36))
    py0 = 108 + int(rng.uniform(0, 14))
    py1 = 250 + int(rng.uniform(0, 26))
    shade = {"hi": 0.62, "dim": 0.58, "sil": 0.5}[level]
    dr.rectangle([px0, py0, px1, py1], fill=tuple(int(v * shade) for v in p["wall_lo"]) + (140,))
    # 板内二三道横隔线（书架层板）
    for yy in range(py0 + 24, py1 - 8, 26):
        dr.line([(px0 + 6, yy), (px1 - 6, yy)], fill=(20, 18, 16, 90), width=3)

    # 3) 办公桌：靠窗一排长桌（深色剪影），高度 y 约 342..360，桌腿落至地面 430
    desk_y = 346 + int(rng.uniform(-4, 6))
    dx0 = x0 + int(wbay * 0.06)
    dx1 = x1 - int(wbay * 0.06)
    # 桌面稍微反光：hi/dim 顶边加一条受光高光
    desk_col = tuple(int(v) for v in p["desk"])
    dr.rectangle([dx0, desk_y, dx1, desk_y + 14], fill=desk_col + (240,))
    for lx in (dx0 + 12, dx1 - 22):
        dr.rectangle([lx, desk_y + 14, lx + 10, 430], fill=desk_col + (235,))
    if level in ("hi", "dim"):
        hc = tuple(int(v) for v in (p["wall_hi"] if kind == "warm" else p["tube"]))
        dr.rectangle([dx0 + 2, desk_y, dx1 - 2, desk_y + 4], fill=hc + (110,))

    # 4) 显示器 / 笔记本 + 椅子剪影：每开间 1~2 个工位，位置与开关机状态由 rng 决定
    n_work = 1 if level == "sil" else 2
    for wi in range(n_work):
        cw = dx0 + int((wi + 0.5) / n_work * (dx1 - dx0) + rng.uniform(-26, 26))
        mw, mh = 40, 28
        my1 = desk_y - 2
        my0 = my1 - mh
        # 显示器外框与支架
        dr.rectangle([cw - mw // 2, my0, cw + mw // 2, my1], fill=(18, 20, 24, 245))
        dr.rectangle([cw - 4, my1, cw + 4, my1 + 10], fill=(18, 20, 24, 245))
        # 屏幕是否点亮：hi 两台都亮；dim 亮一台；sil 只亮一台且更小更暗
        screen_on = (level == "hi") or (level == "dim" and wi == 0) or (level == "sil" and wi == 0)
        if screen_on:
            sc = np.array(p["screen"], np.float32)
            if level == "sil":
                sc = sc * 0.85
            elif level == "dim":
                sc = np.array(p["screen"], np.float32) * 0.7 + np.array(p["accent"], np.float32) * 0.3
            scr = tuple(int(v) for v in sc) + (235,)
            dr.rectangle([cw - mw // 2 + 4, my0 + 4, cw + mw // 2 - 4, my1 - 4], fill=scr)
            # 屏幕里一两行更亮的窗口/文档条
            dr.rectangle([cw - mw // 2 + 8, my0 + 8, cw + mw // 2 - 12, my0 + 12], fill=(250, 252, 255, 200))
        # 办公椅：靠背+坐垫，位于显示器前方（向下偏移）
        cx = cw + rng.uniform(16, 28) * (1 if rng.random() < 0.5 else -1)
        seat_y = desk_y + 40
        dr.rounded_rectangle([cx - 20, seat_y, cx + 20, seat_y + 12], radius=4, fill=(16, 18, 22, 230))
        dr.rounded_rectangle([cx - 18, seat_y - 46, cx + 18, seat_y], radius=8, fill=(20, 22, 26, 225))

    # 5) 暗档局部光源：台灯暖光池 + 显示器屏幕光晕（让 sil 读成“有人加班”而非整间黑掉）
    if level == "sil":
        lx = x0 + int(wbay * rng.uniform(0.28, 0.68))
        ly = desk_y - 26
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow, "RGBA")
        # 大范围柔光（桌面台灯照亮周围墙面与桌面）
        gd.ellipse([lx - 110, ly - 96, lx + 110, ly + 104], fill=tuple(p["accent"]) + (120,))
        gd.ellipse([lx - 46, ly - 42, lx + 46, ly + 46], fill=tuple(p["accent"]) + (150,))
        gd.ellipse([lx - 12, ly - 20, lx + 12, ly + 6], fill=(255, 240, 210, 230))
        glow = glow.filter(ImageFilter.GaussianBlur(18))
        img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
        dr = ImageDraw.Draw(img, "RGBA")
        # 灯罩剪影 + 灯杆
        dr.polygon([(lx - 16, ly + 2), (lx + 16, ly + 2), (lx + 10, ly - 16), (lx - 10, ly - 16)], fill=tuple(p["desk"]) + (235,))
        dr.line([(lx, ly + 2), (lx, ly + 30)], fill=tuple(p["desk"]) + (235,), width=4)
        # 桌面被台灯照亮的暖色光斑
        dr.ellipse([lx - 70, desk_y - 6, lx + 70, desk_y + 12], fill=(255, 206, 130, 80))
    return img


def make_window(kind, level, seed):
    """生成一张 1024×512 的亮窗变体，返回 PIL RGB 图与亮度统计。"""
    rng = np.random.default_rng(seed)
    # 先画房间背景（含暗档百叶/夜色）
    img, _ = _base_room(kind, level, rng)
    img = img.convert("RGB")
    # 两个开间分别画家具与灯
    for bay in range(2):
        img = _draw_furniture(img, kind, level, rng, bay).convert("RGB")
    # ---- 窗框：左右/中竖梃/顶框/底窗台（深色铝框，阻断发光面） ----
    dr = ImageDraw.Draw(img, "RGBA")
    fc = tuple(PAL[kind]["frame"]) + (255,)
    dr.rectangle([0, 0, W, FRAME_TOP], fill=fc)                     # 顶框
    dr.rectangle([0, H - FRAME_BOT, W, H], fill=fc)                 # 底窗台
    dr.rectangle([0, 0, MULL, H], fill=fc)                          # 左框
    dr.rectangle([W - MULL, 0, W, H], fill=fc)                      # 右框
    dr.rectangle([BAY_W - MULL // 2, 0, BAY_W + MULL // 2, H], fill=fc)  # 中竖梃
    # 每个开间上部还有一道细横梃（上亮子/遮阳卷帘盒）
    for b in range(2):
        x0 = b * BAY_W + MULL
        x1 = (b + 1) * BAY_W - MULL
        dr.rectangle([x0, 86, x1, 96], fill=fc)
        # 铝框受光边：极细一道高光，避免框完全是死黑
        dr.line([(x0 + 2, 97), (x1 - 2, 97)], fill=(120, 120, 118, 80), width=1)
    arr = np.asarray(img, np.float32)
    return img, arr


def write_vtf(path, img):
    """用 srctools 写 VTF 7.4（DXT1 + mip 链），与现有 window_lit 同口径。"""
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), fmt=ImageFormats.DXT1)
    frame = vtf.get()
    frame.copy_from(img.convert("RGBA").tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


VMT_TPL = '''"UnlitGeneric"
{{
\t"$basetexture" "coord2map/{name}"
\t"$surfaceprop" "glass"
\t"%keywords" "l4d2,city,facade,window"
}}
'''


def main():
    deploy = "--no-deploy" not in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    jobs = [
        ("window_lit_warm_hi", "warm", "hi", 6301),
        ("window_lit_warm_dim", "warm", "dim", 6302),
        ("window_lit_warm_sil", "warm", "sil", 6303),
        ("window_lit_cool_hi", "cool", "hi", 6311),
        ("window_lit_cool_dim", "cool", "dim", 6312),
        ("window_lit_cool_sil", "cool", "sil", 6313),
    ]
    sheet_cells = []
    for name, kind, level, seed in jobs:
        img, arr = make_window(kind, level, seed)
        png = os.path.join(OUT_DIR, name + ".png")
        img.save(png)
        g = arr.reshape(-1, 3).mean(axis=1)
        p5, p50, p95 = np.percentile(g, [5, 50, 95])
        print(f"{name:24s} mean={g.mean():6.1f} rgb={arr.reshape(-1,3).mean(0).round(1)} p5={p5:5.1f} p50={p50:5.1f} p95={p95:5.1f} max={g.max():.0f}", flush=True)
        sheet_cells.append(img.resize((384, 192), Image.LANCZOS))
        write_vtf(os.path.join(OUT_DIR, name + ".vtf"), img)
        with open(os.path.join(OUT_DIR, name + ".vmt"), "w", encoding="ascii") as f:
            f.write(VMT_TPL.format(name=name))
        if deploy:
            for dst in (REPO_MAT, GAME_MAT):
                os.makedirs(dst, exist_ok=True)
                for ext in ("vtf", "vmt"):
                    with open(os.path.join(OUT_DIR, f"{name}.{ext}"), "rb") as fi, open(os.path.join(dst, f"{name}.{ext}"), "wb") as fo:
                        fo.write(fi.read())
            md5 = hashlib.md5(open(os.path.join(OUT_DIR, name + ".vtf"), "rb").read()).hexdigest().upper()
            print(f"   deployed {name} md5={md5}", flush=True)
    # 3×2 预览拼板（上排暖、下排冷；列：hi/dim/sil）
    sheet = Image.new("RGB", (384 * 3 + 16, 192 * 2 + 8), (24, 24, 24))
    for i, c in enumerate(sheet_cells):
        r, k = divmod(i, 3)
        sheet.paste(c, (k * 392, r * 200))
    sp = os.path.join(OUT_DIR, "_sheet.jpg")
    sheet.save(sp, quality=93)
    print("sheet ->", sp)


if __name__ == "__main__":
    main()