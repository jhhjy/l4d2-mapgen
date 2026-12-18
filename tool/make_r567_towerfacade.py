# -*- coding: utf-8 -*-
"""
R567 第四批·塔楼外立面「含窗整幅幕墙贴图」生成器（主代理亲自版）
=====================================================================
为什么不是一扇窗一把刷子：b7 首试 958 个窗单元 func_detail 刷子把 L4D2 vbsp 的
MAX_MAP_BRUSHES（8192）撑爆（b6 已有 7769 把，只剩 423 把余量），vbsp 直接报
"Brush ...: nummapbrushes == MAX_MAP_BRUSHES"。设计文档 H3.2/H5.3 本来就写明：
「可只做近景 2–3 层，远景用材质窗格」——于是改为两级方案：
  ① 远景/中景：4 面外墙外贴 1 层 3u 厚的「整幅幕墙」刷子（共 6 把刷子），
     贴本脚本烘出的 2048² 大幅贴图：每 576u×576u 一循环 = 6 开间 × 4 层 = 24 扇窗
     （含预制混凝土板 + 螺栓孔 + 流挂 + 窗框玻璃百叶破窗 + 窗洞内阴影/窗台高光假体积）；
  ② 近景/夜景窗灯：在幕墙表面再叠真实几何「亮窗盒」（UnlitGeneric 自发光，
     tower_win_lit / tower_win_lit_cool，48×96×3u，凸出幕墙 2u），网格与贴图窗格
     逐像素对齐（同一套相位公式），数量 ~14%（≥ 设计 H5.3 的 10%）。

世界坐标相位（与 city_tower.mjs buildFacadeWindows 同一套公式，必须一致）：
  bay0 = -720；deltaX = mod(24 - cx - bay0, 48)（>24 取 -48）；deltaY 同理；
  +u 立面（南 u=+x、东 u=+y）窗心局部相位 c_mod = mod(cx + bay0 + deltaX, 96) = 24；
  -u 立面（北 u=-x、西 u=-y）用水平镜像版（局部相位 96-24=72 ↔ 世界 ≡24 ✓）；
  竖向：窗底世界 z ≡ gz+24 (mod 144) → 贴图局部 zb = (gz mod 144)+24 = 39，
  层内排布：每一格预制板 96u 宽 × 144u 高，窗 48×96 居中（左右各 24u、上下各 24u）。

产出（D:\\L4D2_Work\\_r567_towerfacade）：
  tower_facade_e.png      南/东立面（u 正方向）
  tower_facade_south.png  南立面（同 e，但首层主入口两侧 2 扇窗改为盲板，避开门洞）
  tower_facade_w.png      北/西立面（e 的水平镜像）
  + .vtf/.vmt 入库到 repo 与游戏目录 materials/coord2map
"""
import os
import sys
import hashlib
import numpy as np
from PIL import Image, ImageFilter

OUT = r"D:\L4D2_Work\_r567_towerfacade"
WIN_DIR = r"D:\L4D2_Work\_r567_towerwin"
REPO_MAT = r"D:\L4D2_Work\repo\materials\coord2map"
GAME_MAT = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map"

SIZE = 2048
PERIOD = 576.0                 # 世界单位：6 开间 × 96u = 4 层 × 144u
PPU = SIZE / PERIOD            # 3.5556 px/u
BAY, W_WIN, H_WIN, FLOOR = 96.0, 48.0, 96.0, 144.0
LUMA = np.array([0.299, 0.587, 0.114], np.float32)

# —— 24 格（4 行 × 6 开间）固化窗型排布：暗玻 17 / 半拉百叶 4 / 破窗 3 ——
#    （亮窗不烘进贴图：亮窗由 city_tower.mjs 的 UnlitGeneric 几何盒叠盖，这里对应格可任意）
PATTERN_E = [
    ["dark", "dark", "blind", "dark", "dark", "broken"],
    ["dark", "broken", "dark", "dark", "blind", "dark"],
    ["dark", "dark", "dark", "blind", "dark", "dark"],
    ["broken", "dark", "dark", "dark", "blind", "dark"],
]


def modf(x, n):
    return np.mod(x, n)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def periodic_noise(w, h, rng, beta=2.0, lo=1, hi=None):
    """周期随机场（FFT 1/f^beta，天然四方连续）"""
    wn = rng.standard_normal((h, w)).astype(np.float32)
    F = np.fft.fft2(wn)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = 1.0 / np.power(f, beta)
    if hi is not None:
        amp = amp * (f <= hi)
    amp = amp * (f >= lo)
    amp[0, 0] = 0.0
    out = np.real(np.fft.ifft2(F * amp)).astype(np.float32)
    out -= out.min()
    out /= max(out.max(), 1e-6)
    return out


def vband_noise(w, h, rng, beta=1.6, fy_max=4.0):
    """竖向条带噪声（只留沿 z 很低频、沿 x 全频 → 竖向水洗带，周期）"""
    wn = rng.standard_normal((h, w)).astype(np.float32)
    F = np.fft.fft2(wn)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    f = np.sqrt(fx * fx + fy * fy); f[0, 0] = 1.0
    amp = (1.0 / np.power(f, beta)) * (np.abs(fy) <= fy_max) * (f >= 1)
    amp[0, 0] = 0.0
    out = np.real(np.fft.ifft2(F * amp)).astype(np.float32)
    out -= out.min()
    out /= max(out.max(), 1e-6)
    return out


def blur2d(a, r):
    lo, hi = float(a.min()), float(a.max())
    if hi - lo < 1e-9:
        return a.copy()
    u = ((a - lo) / (hi - lo) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(u, "L").filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0 * (hi - lo) + lo


def phases(cx, cy, gz):
    """与 city_tower.mjs 完全一致的相位推导"""
    mod = lambda a, n: ((a % n) + n) % n
    bay0 = -720
    dx = mod(24 - cx - bay0, 48)
    dy = mod(24 - cy - bay0, 48)
    if dy > 24:
        dy -= 48
    c_mod = mod(cx + bay0 + dx, 96)      # +u 立面窗心局部相位（city_c1 = 24）
    fz = mod(gz, 144)                     # 层板线局部相位（city_c1 = 15）
    return dx, dy, c_mod, fz


def sample_bilinear(src, sx, sy):
    """src: (h,w,3) float；sx,sy: float 坐标数组（已保证在界内）"""
    h, w = src.shape[:2]
    sx = np.clip(sx, 0, w - 1.001); sy = np.clip(sy, 0, h - 1.001)
    x0 = np.floor(sx).astype(np.int32); y0 = np.floor(sy).astype(np.int32)
    fx = (sx - x0)[..., None]; fy = (sy - y0)[..., None]
    a = src[y0, x0]; b = src[y0, x0 + 1]; c = src[y0 + 1, x0]; d = src[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def build_base(rng, c_mod, fz):
    """预制板立面底图（含板色差/板缝/螺栓孔/流挂/水渍），返回 (alb, U, Z, pu, pz)"""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    U = (xx + 0.5) / PPU
    Z = (SIZE - (yy + 0.5)) / PPU
    alb = np.ones((SIZE, SIZE, 3), np.float32) * np.array([0.600, 0.594, 0.578], np.float32)

    # 1) 大/中/细尺度水洗与抹面
    band = vband_noise(SIZE, SIZE, rng, beta=1.6, fy_max=4.0)
    macro = periodic_noise(SIZE, SIZE, rng, beta=2.3, lo=1, hi=10)
    mid = periodic_noise(SIZE, SIZE, rng, beta=1.9, lo=9, hi=48)
    fine = periodic_noise(SIZE, SIZE, rng, beta=0.9, lo=140)
    alb *= (0.79 + 0.42 * band)[..., None]
    alb *= (0.93 + 0.14 * macro)[..., None]
    alb *= (0.93 + 0.14 * mid)[..., None]

    # 面板局部坐标：板 96u 宽（以窗心为中心） × 144u 高（以楼层为单元，板界在层下 15u）
    panel_x0 = c_mod - BAY / 2           # 24-48 = -24 → 板界模 96 = 72
    pu = modf(U - panel_x0, BAY)         # 0..96，窗心 pu=48
    pz = modf(Z - fz, FLOOR)             # 0..144，窗 24..120
    pc = np.floor(modf(U - panel_x0, PERIOD) / BAY).astype(np.int32)   # 0..5
    pr = np.floor(modf(Z - fz, PERIOD) / FLOOR).astype(np.int32)       # 0..3

    # 2) 每块板独立色差（±8.5% 明度 + 冷暖倾向）
    tint_tbl = rng.uniform(-0.085, 0.085, (4, 6)).astype(np.float32)
    warm_tbl = rng.uniform(-1.0, 1.0, (4, 6)).astype(np.float32)
    tint = tint_tbl[pr, pc]; wu = warm_tbl[pr, pc]
    alb *= (1.0 + tint)[..., None]
    alb[..., 0] *= (1.0 + 0.020 * wu); alb[..., 2] *= (1.0 - 0.022 * wu)

    # 3) 板间色差后叠加细颗粒
    alb *= (0.97 + 0.06 * fine)[..., None]

    # 4) 板缝（复刻 v5 凹缝剖面：暗槽 + 一侧受光崩边）
    prof = [(-3.6, 1.0), (-2, 0.68), (-1, 0.42), (0, 0.26), (1, 0.46), (2, 0.80), (3, 1.08), (3.6, 1.0)]
    px_u = PERIOD * 0  # unused
    bw = BAY * PPU; bh = FLOOR * PPU
    lup = pu * PPU; lzp = pz * PPU
    sd_u = np.where(lup < bw / 2, lup, lup - bw)             # 距竖缝带符号像素距离（负=左）
    sd_z = np.where(lzp < bh / 2, lzp, lzp - bh)
    alb *= np.interp(sd_u, [p[0] for p in prof], [p[1] for p in prof])[..., None]
    alb *= np.interp(sd_z, [p[0] for p in prof], [p[1] for p in prof])[..., None]

    # 5) 对拉螺栓孔：每板 4 个靠角（板内 10u/86u，纵向 10u/134u），d≈2.6u≈9px
    for (hx, hz) in ((10.0, 10.0), (86.0, 10.0), (10.0, 134.0), (86.0, 134.0)):
        du = pu - hx; dz = pz - hz
        # 周期近邻（板界处 wrap 不需要：孔在板内 10u，半径 1.5u 不会跨板）
        dpx = np.sqrt((du * PPU) ** 2 + (dz * PPU) ** 2)
        r = 5.2
        hole = dpx <= r
        ring = (dpx > r) & (dpx <= r + 2.4)
        # 孔内：中心最暗；孔下缘（pz 小 = 世界低）受光略亮
        shade = 0.44 - 0.10 * (dz / 2.0) - 0.08 * np.clip(1 - dpx / r, 0, 1)
        m = np.where(hole, shade, 1.0)
        ringv = np.where(dz < 0, 1.10, 0.82)
        m = np.where(ring, ringv, m)
        alb *= m[..., None]

    # 6) 流挂：从每个螺栓孔向下、从窗台两角向下拖细水痕（世界 z 减小方向 = dz<0）
    st_rng = np.random.default_rng(4242)
    streak = np.zeros((SIZE, SIZE), np.float32)     # 0..1 水痕强度
    for (hx, hz) in ((10.0, 10.0), (86.0, 10.0), (10.0, 134.0), (86.0, 134.0)):
        for _ in range(2):
            ox = hx + st_rng.uniform(-1.6, 1.6)
            length = st_rng.uniform(26, 96)
            wpx = st_rng.uniform(2.2, 4.6)
            amp = st_rng.uniform(0.10, 0.20)
            du = modf(U - (panel_x0 + ox) + 48, BAY) - 48
            dzs = pz - hz
            # 只向下：dzs in [-length, 0]；自孔下缘起
            t = np.clip(-dzs / length, 0, 1)
            along = np.where((dzs <= 0.4) & (dzs >= -length), (1 - t) ** 1.35 * smoothstep(0.0, 0.06, -dzs + 0.04), 0.0)
            across = np.exp(-(du * PPU / wpx) ** 2 * 1.6)
            streak = np.maximum(streak, (along * across * amp).astype(np.float32))
    # 窗台两角向下水痕（世界向下 = pz 减小；窗底 pz=24）
    for ox in (25.5, 46.5, 70.5):
        for _ in range(1):
            length = st_rng.uniform(14, 46)
            wpx = st_rng.uniform(3.0, 6.0)
            amp = st_rng.uniform(0.12, 0.22)
            du = modf(U - (panel_x0 + ox) + 48, BAY) - 48
            dzs = pz - 24.0
            t = np.clip(-dzs / length, 0, 1)
            along = np.where((dzs <= 0.5) & (dzs >= -length), (1 - t) ** 1.5, 0.0)
            across = np.exp(-(du * PPU / wpx) ** 2 * 1.6)
            streak = np.maximum(streak, (along * across * amp).astype(np.float32))
    streak = blur2d(streak, 0.8)
    # 水痕颜色：压暗 + 微暖（水泥/锈水）
    alb *= (1 - 0.80 * streak)[..., None]
    alb += streak[..., None] * np.array([0.055, 0.045, 0.032], np.float32)

    # 7) 窗下沿积灰带（窗台下方 24u 内自上而下淡出）
    under = np.where((pz < 24.0) & (pu > 24.0) & (pu < 72.0), ((pz / 24.0) ** 2.2) * 0.22, 0.0).astype(np.float32)
    alb *= (1 - under)[..., None]
    alb += under[..., None] * np.array([0.30, 0.27, 0.23], np.float32) * 0.35

    # 8) 板底缘污渍：每块板最下 6u 轻微压暗（滴水线）
    bot = np.where(pz < 6.0, (1 - pz / 6.0) * 0.10, 0.0).astype(np.float32)
    alb *= (1 - bot)[..., None]
    return alb, U, Z, pu, pz


def paint_windows(alb, U, Z, pu, pz, c_mod, fz, pattern, srcs):
    """把 24 格窗贴图按相位采样进整幅贴图，并叠加窗洞内阴影 / 窗台高光"""
    H, W = SIZE, SIZE
    for r in range(4):
        for b in range(6):
            v = pattern[r][b]
            if v == "blank":
                continue
            src = srcs[v]
            uc = c_mod + BAY * b                    # 窗心局部 U
            zc = fz + 24.0 + FLOOR * r + H_WIN / 2  # 窗中心局部 Z
            du = modf(U - uc + PERIOD / 2, PERIOD) - PERIOD / 2   # -288..288
            dz = modf(Z - zc + PERIOD / 2, PERIOD) - PERIOD / 2
            inside = (np.abs(du) <= W_WIN / 2) & (np.abs(dz) <= H_WIN / 2)
            rows = np.where(inside.any(axis=1))[0]
            cols = np.where(inside.any(axis=0))[0]
            r0, r1 = rows.min(), rows.max() + 1
            c0, c1 = cols.min(), cols.max() + 1
            du_s = du[r0:r1, c0:c1]; dz_s = dz[r0:r1, c0:c1]
            m = inside[r0:r1, c0:c1]
            sx = (du_s + W_WIN / 2) / W_WIN * src.shape[1] - 0.5
            sy = (H_WIN / 2 - dz_s) / H_WIN * src.shape[0] - 0.5
            samp = sample_bilinear(src, sx, sy)
            # —— 窗洞内凹阴影（贴图顶层/左/右内沿压暗，模拟窗洞进深投影）——
            dtop = (H_WIN / 2) - dz_s            # 自窗顶向下 u
            dleft = du_s + W_WIN / 2
            dright = W_WIN / 2 - du_s
            dbot = (H_WIN / 2) + dz_s            # 自窗底向上 u
            sh = 1.0
            sh = sh * (1.0 - 0.44 * np.clip(1 - dtop / 5.0, 0, 1) ** 1.5)
            sh = sh * (1.0 - 0.17 * np.clip(1 - dleft / 1.7, 0, 1) ** 1.4)
            sh = sh * (1.0 - 0.13 * np.clip(1 - dright / 1.7, 0, 1) ** 1.4)
            sh = sh * (1.0 - 0.10 * np.clip(1 - dbot / 1.2, 0, 1) ** 1.4)
            samp = samp * sh[..., None]
            sub = alb[r0:r1, c0:c1]
            sub[m] = samp[m]
    # —— 窗台外沿高光 + 窗台下方投影线（在混凝土上，仅对真实窗格区域生效）——
    # 判定每个像素是否属于某扇非盲板窗的正下方 1.2u 条带：用 pu/pz 面板局部坐标（窗心 pu=48，窗底 pz=24）
    inwin_u = np.abs(pu - 48.0) <= 24.0
    sill_hi = inwin_u & (pz >= 22.4) & (pz < 24.0)
    sill_sh = inwin_u & (pz >= 21.2) & (pz < 22.4)
    alb[sill_hi] *= 1.13
    alb[sill_sh] *= 0.80
    # 窗上方过梁下沿微暗（渲染“板顶有挑檐感”）
    lintel = inwin_u & (pz > 120.0) & (pz <= 121.2)
    alb[lintel] *= 0.90
    return np.clip(alb, 0, 1)


def write_vtf(path, img):
    from srctools.vtf import VTF, VTFFlags, ImageFormats
    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), flags=VTFFlags(0), fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    bgr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    frame.copy_from(bgr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


VMT_TMPL = '''"LightmappedGeneric"
{
\t"$basetexture" "coord2map/%s"
\t"$surfaceprop" "concrete"
\t"$phong" "1"
\t"$phongexponent" "14"
\t"$phongboost" "0.06"
\t"$phongtint" "[0.72 0.72 0.70]"
\t"$phongfresnelranges" "[0.12 0.4 0.9]"
\t"%%keywords" "l4d2,city,facade,tower"
}
'''


def primary(alb):
    l = (alb @ LUMA).reshape(-1) * 255.0
    q = np.percentile(l, [5, 50, 95])
    return dict(mean=round(float(l.mean()), 1), p5=round(float(q[0]), 1), p50=round(float(q[1]), 1),
                p95=round(float(q[2]), 1), span=round(float(q[2] - q[0]), 1))


def main():
    os.makedirs(OUT, exist_ok=True)
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    # 【R567-b11】默认值对齐当前 city_c1 实际塔心/塔基（b9 塔基抬到 gz=483 后必须按 483 重烘，
    # 否则 fz=15 vs 实际 51 会让烘焙窗格与亮窗盒错位 36u；b11 已按 gz=483 重烘并更新 bakeFz=51）
    cx = float(pos[0]) if len(pos) > 0 else -3404.4094440067556
    cy = float(pos[1]) if len(pos) > 1 else -3370.0
    gz = float(pos[2]) if len(pos) > 2 else 483.0
    deploy = "--no-deploy" not in sys.argv
    dx, dy, c_mod, fz = phases(cx, cy, gz)
    print(f"phases: deltaX={dx} deltaY={dy} c_mod={c_mod} fz={fz}")

    rng = np.random.default_rng(20267)
    alb, U, Z, pu, pz = build_base(rng, c_mod, fz)
    srcs = {k: np.asarray(Image.open(os.path.join(WIN_DIR, f"tower_win_{k}.png")).convert("RGB"), np.float32) / 255.0
            for k in ("dark", "blind", "broken")}

    # 南立面盲板：世界 F1-a 窗行（4 行图案里的第 r0 行；city_c1 为 r=3）中，
    # 与主入口门洞（世界 x∈[cx-29,cx+29]，门洞世界坐标 = cx + 局部）有交叠的开间置空白混凝土。
    # 注意 22.8 入口坐标 cx=-3404.409（非整数），门洞 = [-3433.41, -3375.41]。
    r0 = int(round((gz - fz) / 144.0)) % 4
    pat_south = [row[:] for row in PATTERN_E]
    blanks = []
    for j in range(6):
        uc = c_mod + BAY * j
        hit = False
        for k in range(-8, 9):
            if (uc - 24 + PERIOD * k) < cx + 29 and (uc + 24 + PERIOD * k) > cx - 29:
                hit = True; break
        if hit:
            pat_south[r0][j] = "blank"
            blanks.append(j)
    print(f"south blanks: row r={r0} bays {blanks}")

    img_e = paint_windows(alb.copy(), U, Z, pu, pz, c_mod, fz, PATTERN_E, srcs)
    img_s = paint_windows(alb.copy(), U, Z, pu, pz, c_mod, fz, pat_south, srcs)
    img_w = img_e[:, ::-1].copy()          # 水平镜像：-u 立面（北/西）

    outs = [("tower_facade_e", img_e), ("tower_facade_south", img_s), ("tower_facade_w", img_w)]
    for name, arr in outs:
        im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        im.save(os.path.join(OUT, name + ".png"))
        st = primary(arr)
        print(f"{name:20s} {st}")
        write_vtf(os.path.join(OUT, name + ".vtf"), im)
        with open(os.path.join(OUT, name + ".vmt"), "w", encoding="ascii") as f:
            f.write(VMT_TMPL % name)
        if deploy:
            os.makedirs(REPO_MAT, exist_ok=True); os.makedirs(GAME_MAT, exist_ok=True)
            for ext in ("vtf", "vmt"):
                for dst in (REPO_MAT, GAME_MAT):
                    with open(os.path.join(OUT, f"{name}.{ext}"), "rb") as fi, open(os.path.join(dst, f"{name}.{ext}"), "wb") as fo:
                        fo.write(fi.read())
            md5 = hashlib.md5(open(os.path.join(OUT, name + ".vtf"), "rb").read()).hexdigest().upper()
            print(f"   deployed {name}.vtf md5={md5}")

    # 预览：整幅缩 1024 + 1:1 局部（含 2×2 扇窗）
    Image.fromarray((np.clip(img_e, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "_prev_full.jpg"), quality=90)
    crop = (np.clip(img_e, 0, 1) * 255).astype(np.uint8)[700:1500, 500:1400]
    Image.fromarray(crop).save(os.path.join(OUT, "_prev_crop.png"))
    # 平铺自检 2×2（缩 512）
    tile = np.tile((np.clip(img_e, 0, 1) * 255).astype(np.uint8)[::4, ::4], (2, 2, 1))
    Image.fromarray(tile).save(os.path.join(OUT, "_tile2x2.jpg"), quality=85)
    print("previews ->", OUT)


if __name__ == "__main__":
    main()