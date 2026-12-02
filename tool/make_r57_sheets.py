"""第57轮田缘枯草带成品对比图生成脚本。
生成两张图：
1. r57_final_threechapters.jpg —— c1/c2/c3 三章低角度并排，确认三章一致。
2. r57_edgeweed_compare_final.jpg —— 第56轮裸草田缘 vs 第57轮矮版枯草带，同机位对比。
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WALK = ROOT / "reports" / "walk_run"
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"

HEADER_BG = (22, 22, 24)
LABEL_BG = (28, 28, 30)
TEXT = (245, 238, 220)
SUB = (208, 198, 176)


def font(size: int) -> ImageFont.FreeTypeFont:
    """读取微软雅黑，保证中文标签清晰。"""
    return ImageFont.truetype(FONT_PATH, size)


def draw_header(width: int, height: int, title: str, subtitle: str) -> Image.Image:
    """绘制顶部标题条。"""
    canvas = Image.new("RGB", (width, height), HEADER_BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((28, 12), title, font=font(30), fill=TEXT)
    draw.text((30, 52), subtitle, font=font(17), fill=SUB)
    return canvas


def fit(path: Path, width: int, height: int) -> Image.Image:
    """等比裁切到目标画幅，避免拉伸变形。"""
    img = Image.open(path).convert("RGB")
    scale = max(width / img.width, height / img.height)
    resized = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def three_chapters() -> None:
    """三章低角度田缘并排。"""
    names = ["wheat_c1", "wheat_c2", "wheat_c3"]
    tile_w, tile_h, label_h = 640, 360, 38
    header_h = 78
    out = Image.new("RGB", (tile_w * 3, header_h + tile_h + label_h * 2), (18, 18, 20))
    out.paste(
        draw_header(
            tile_w * 3,
            header_h,
            "第57轮 · 三章田缘枯草带（矮版 scale 0.50~0.72）",
            "同机位 c_nedge，眼高约 682、pitch 向下；每图外圈 154~157 个 weed_patch01",
        ),
        (0, 0),
    )
    for i, name in enumerate(names):
        x = i * tile_w
        out.paste(fit(WALK / f"r57final_{name[-2:]}_c_nedge.png", tile_w, tile_h), (x, header_h))
        draw = ImageDraw.Draw(out)
        draw.rectangle((x, header_h + tile_h, x + tile_w, header_h + tile_h + label_h), fill=LABEL_BG)
        draw.text((x + 14, header_h + tile_h + 7), f"{name} · 北田外缘", font=font(19), fill=TEXT)
        draw.text(
            (x + tile_w - 210, header_h + tile_h + 10),
            "154 丛" if name == "wheat_c3" else ("155 丛" if name == "wheat_c1" else "157 丛"),
            font=font(15),
            fill=SUB,
        )
    out.save(WALK / "r57_final_threechapters.jpg", quality=92)
    print("wrote", WALK / "r57_final_threechapters.jpg")


def compare() -> None:
    """同 farm 机位：第56轮裸草田缘 vs 第57轮矮版枯草带。"""
    width, height = 1280, 720
    header_h, label_h = 78, 40
    out = Image.new("RGB", (width, header_h + (height + label_h) * 2), (18, 18, 20))
    out.paste(
        draw_header(
            width,
            header_h,
            "田缘过渡对比 · 第56轮 vs 第57轮（矮版）",
            "同一 farm c_fieldW 机位，眼高 822；第57轮外圈铺 weed_patch01，scale 0.50~0.72",
        ),
        (0, 0),
    )
    rows = [
        ("第56轮：只有模型边缘羽化，田缘仍是裸草", "r56edge_c_fieldW.png"),
        ("第57轮：外圈枯草带，田缘出现贴地干草层", "r57edge3_c1_c_fieldW.png"),
    ]
    y = header_h
    for label, name in rows:
        out.paste(fit(WALK / name, width, height), (0, y))
        draw = ImageDraw.Draw(out)
        draw.rectangle((0, y + height, width, y + height + label_h), fill=LABEL_BG)
        draw.text((16, y + height + 8), label, font=font(21), fill=TEXT)
        y += height + label_h
    out.save(WALK / "r57_edgeweed_compare_final.jpg", quality=92)
    print("wrote", WALK / "r57_edgeweed_compare_final.jpg")


if __name__ == "__main__":
    three_chapters()
    compare()
