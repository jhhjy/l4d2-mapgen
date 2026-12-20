# -*- coding: utf-8 -*-
# =============================================================================
# tool/make_r580_neon.py —— R580 霓虹氛围贴图与材质生成器
# -----------------------------------------------------------------------------
# 生成内容（全部写入 repo/materials/coord2map 并镜像到游戏 left4dead2/materials/coord2map）：
#   ① 4 张霓虹灯管纹理（64×64 BGR888，中央白热芯 + 两侧饱和色晕）：
#        neon_tube_cyan / neon_tube_magenta / neon_tube_amber / neon_tube_violet
#   ② 5 张霓虹招牌纹理（512×128 BGR888，深色底板 + 描边 + 双层辉光字 + 中英双语）：
#        neon_sign_city   城市中心 / CITY CENTER   （青 + 品红）
#        neon_sign_night  夜市 / NIGHT MARKET      （琥珀 + 品红）
#        neon_sign_open   24H 便利店 / OPEN 24 HOURS（薄荷青 + 琥珀）
#        neon_sign_hotel  霓虹酒店 / NEON HOTEL      （品红 + 紫）
#        neon_sign_arcade 电玩城 / ARCADE            （紫 + 青）
#   ③ 对应 VMT 全部用 UnlitGeneric 自发光，不需要灯光烘焙即可读作霓虹灯；编译由 vrad 正常处理。
# 说明：本脚本不消耗任何随机数，不修改 VMF；由 city_tower.mjs 的 buildNeonAtmosphere 引用。
# =============================================================================
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

REPO_MAT = Path(r"D:\L4D2_Work\repo\materials\coord2map")
GAME_MAT = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
PREVIEW_DIR = Path(r"D:\L4D2_Work\_r580_neon\preview")


def write_vtf(path: Path, img: Image.Image) -> None:
    """srctools 写 VTF 7.4 未压缩 BGR888 + mip 链（与 R567 亮窗同口径，无 DXT 块痕）"""
    from srctools.vtf import VTF, VTFFlags, ImageFormats

    w, h = img.size
    vtf = VTF(w, h, version=(7, 4), flags=VTFFlags(0), fmt=ImageFormats.BGR888, bump_scale=1.0)
    frame = vtf.get()
    bgr = np.asarray(img.convert("RGB"), np.uint8)[:, :, ::-1].copy()
    frame.copy_from(bgr.tobytes(), ImageFormats.BGR888)
    vtf.compute_mipmaps()
    with open(path, "wb") as f:
        vtf.save(f)


def write_unlit_vmt(name: str, note: str) -> None:
    """写 UnlitGeneric 自发光 VMT；只引用同目录同名贴图，不依赖引擎光照"""
    body = (
        f'// {note}\n'
        '"UnlitGeneric"\n'
        '{\n'
        f'\t"$basetexture" "coord2map/{name}"\n'
        '\t"$surfaceprop" "glass"\n'
        '}\n'
    )
    for d in (REPO_MAT, GAME_MAT):
        (d / f"{name}.vmt").write_text(body, encoding="utf-8")


def make_tube_image(rgb: tuple[int, int, int]) -> Image.Image:
    """64×64 竖直灯管横截面：u 方向中央白热芯 → 饱和色晕 → 深色玻璃边"""
    w, h = 64, 64
    x = np.linspace(-1.0, 1.0, w, dtype=np.float32)
    # 中央核心（|x|<0.10）近白热；0.1–0.45 饱和色；外缘渐暗到 12%
    core = np.exp(-(x / 0.10) ** 2)
    halo = np.exp(-(x / 0.42) ** 2)
    col = np.array(rgb, dtype=np.float32)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        # 先以饱和色 * 光晕打底，再叠加白热芯（白芯里三通道等量抬升）
        base = col[c] * (0.12 + 0.88 * halo)
        white = 255.0 * core * 0.92
        arr[:, :, c] = np.clip(base + white, 0, 255)[None, :]
    # 极轻微竖向呼吸纹理，避免大面积纯色导致色带
    yy = np.linspace(0.94, 1.0, h, dtype=np.float32)
    arr *= yy[:, None, None]
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def make_bar_image(rgb: tuple[int, int, int]) -> Image.Image:
    """64×64 横向灯带横截面：v 方向中央白热芯 → 饱和色晕 → 深色边；u 方向完全均匀，沿长度任意平铺无接缝"""
    w, h = 64, 64
    y = np.linspace(-1.0, 1.0, h, dtype=np.float32)
    core = np.exp(-(y / 0.10) ** 2)
    halo = np.exp(-(y / 0.42) ** 2)
    col = np.array(rgb, dtype=np.float32)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        base = col[c] * (0.12 + 0.88 * halo)
        white = 255.0 * core * 0.92
        arr[:, :, c] = np.clip(base + white, 0, 255)[:, None]
    # 沿长度方向轻微呼吸，避免纯色段太多；周期 8 像素，与 8u 平铺对齐
    xx = (0.96 + 0.04 * np.sin(np.arange(w, dtype=np.float32) * np.pi / 4.0))[None, :]
    arr *= xx[:, :, None]
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    """加载中文字体（微软雅黑粗体优先），失败再退回黑体/默认"""
    cands = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_centered(draw: ImageDraw.ImageDraw, y: int, text: str, font, fill) -> None:
    """在 512 宽画布上按像素宽度水平居中绘制一行字"""
    box = draw.textbbox((0, 0), text, font=font)
    tw = box[2] - box[0]
    draw.text(((512 - tw) // 2 - box[0], y - box[1]), text, font=font, fill=fill)


def make_sign_image(cn: str, en: str, col1: tuple[int, int, int], col2: tuple[int, int, int]) -> Image.Image:
    """512×128 深色灯箱招牌：外框霓虹双线 + 中文大字（主色）+ 英文副标题（辅色）+ 多层辉光"""
    W, H = 512, 128
    # ① 底色：深蓝黑渐变 + 细密扫描线，模拟亚克力灯箱
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[:, :, 0] = 6 + 8 * yy + 4 * xx
    bg[:, :, 1] = 8 + 8 * yy + 3 * xx
    bg[:, :, 2] = 16 + 14 * yy + 8 * xx
    scan = (np.sin(np.arange(H, dtype=np.float32) * np.pi / 2.0) * 0.5 + 0.5)[:, None]
    bg *= (0.86 + 0.14 * scan)[:, :, None]
    base = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # ② 文字层（透明底）：中文主标题 + 英文副标题
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    f_cn = load_font(56)
    f_en = load_font(24)
    # 主标题用主色（提亮到接近白热以便远处可读）
    c1 = tuple(min(255, int(v * 0.55 + 255 * 0.45)) for v in col1)
    c2 = tuple(min(255, int(v * 0.55 + 255 * 0.45)) for v in col2)
    draw_centered(d, 16, cn, f_cn, c1 + (255,))
    draw_centered(d, 86, en, f_en, c2 + (255,))

    # ③ 外框双线：外线辅色、内线主色，形成霓虹边框
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rectangle([7, 7, W - 8, H - 8], outline=col2 + (255,), width=3)
    fd.rectangle([16, 16, W - 17, H - 17], outline=col1 + (200,), width=1)

    # ④ 分别对文字与边框做小/大半径高斯辉光，再 screen 叠加到底板
    def glow(layer: Image.Image, radius: float, gain: float) -> Image.Image:
        blurred = layer.filter(ImageFilter.GaussianBlur(radius))
        a = np.asarray(blurred, dtype=np.float32) / 255.0
        rgb = a[:, :, :3] * gain
        return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB")

    def screen_over(dst: Image.Image, src_rgb: Image.Image) -> Image.Image:
        a = np.asarray(dst.convert("RGB"), dtype=np.float32) / 255.0
        b = np.asarray(src_rgb, dtype=np.float32) / 255.0
        return Image.fromarray(np.clip((1 - (1 - a) * (1 - b)) * 255.0, 0, 255).astype(np.uint8), "RGB")

    out = base.convert("RGB")
    for layer in (txt, frame):
        out = screen_over(out, glow(layer, 3.0, 1.0))
        out = screen_over(out, glow(layer, 9.0, 0.95))
        out = screen_over(out, glow(layer, 22.0, 0.60))
    # ⑤ 清晰的霓虹管字压在最上层（白热芯更亮）
    out = Image.alpha_composite(out.convert("RGBA"), frame)
    out = Image.alpha_composite(out, txt)
    return out.convert("RGB")


def main() -> None:
    for d in (REPO_MAT, GAME_MAT, PREVIEW_DIR):
        d.mkdir(parents=True, exist_ok=True)

    tubes = {
        "neon_tube_cyan": (24, 236, 255),
        "neon_tube_magenta": (255, 42, 214),
        "neon_tube_amber": (255, 172, 42),
        "neon_tube_violet": (150, 90, 255),
    }
    signs = {
        "neon_sign_city": ("城市中心", "CITY CENTER", (24, 236, 255), (255, 42, 214)),
        "neon_sign_night": ("夜市", "NIGHT MARKET", (255, 172, 42), (255, 42, 214)),
        "neon_sign_open": ("24H 便利店", "OPEN 24 HOURS", (60, 255, 214), (255, 172, 42)),
        "neon_sign_hotel": ("霓虹酒店", "NEON HOTEL", (255, 42, 214), (150, 90, 255)),
        "neon_sign_arcade": ("电玩城", "ARCADE", (150, 90, 255), (24, 236, 255)),
    }

    previews = {}
    for name, rgb in tubes.items():
        # 竖向灯管（横截面在 u 方向）与横向灯带（横截面在 v 方向）各生成一张，避免长条平铺成点阵
        for prefix, fn in (("neon_tube_", make_tube_image), ("neon_bar_", make_bar_image)):
            tex_name = name.replace("neon_tube_", prefix)
            img = fn(rgb)
            previews[tex_name] = img
            for d in (REPO_MAT, GAME_MAT):
                write_vtf(d / f"{tex_name}.vtf", img)
            write_unlit_vmt(tex_name, f"R580 霓虹灯 {'竖管' if prefix == 'neon_tube_' else '横带'} {tex_name}：UnlitGeneric 自发光，中央白热芯+两侧色晕")
    for name, (cn, en, c1, c2) in signs.items():
        img = make_sign_image(cn, en, c1, c2)
        previews[name] = img
        # 【R581 实拍复核修正】vmf.mjs 的 axesFor 给竖直墙面生成 u=右、v=+Z(向上) 的贴图轴，
        # 而 Source 纹理 v=0 在图片顶端，导致外立面灯箱上下颠倒（左右方向本身正确，R580 误做水平翻转反而转了 180°）；
        # 因此写入游戏/仓库的招牌 VTF 只做垂直翻转（上下镜像），u 方向保持正向，预览表仍保留正向可读版
        vflip = ImageOps.flip(img)
        for d in (REPO_MAT, GAME_MAT):
            write_vtf(d / f"{name}.vtf", vflip)
        write_unlit_vmt(name, f"R580 霓虹招牌 {name}：{cn} / {en}，UnlitGeneric 自发光（VTF 垂直翻转以抵消 v 轴向上映射）")

    # 生成预览联络表便于人工目视核对（不进入游戏包）
    sheet = Image.new("RGB", (1024, 660), (12, 12, 18))
    # 顶部 4 条灯管横向铺开
    for i, (name, img) in enumerate(previews.items()):
        if name.startswith("neon_tube"):
            strip = img.resize((256, 64), Image.NEAREST)
            sheet.paste(strip, (i * 256, 0))
    # 中间 5 张招牌：2 列 × 3 行
    for j, (name, (cn, en, c1, c2)) in enumerate(signs.items()):
        img = previews[name]
        px = (j % 2) * 512
        py = 80 + (j // 2) * 134
        sheet.paste(img, (px, py))
    sheet.save(PREVIEW_DIR / "neon_sheet.jpg", quality=92)
    print("R580_NEON_OK tubes=%d signs=%d" % (len(tubes), len(signs)))


if __name__ == "__main__":
    main()