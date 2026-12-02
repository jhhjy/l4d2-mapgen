"""第58轮枯草地面成品图：
1. r58_ground_compare.jpg —— 第57轮绿色草皮 vs 第58轮自定义枯草地面，同 farm 机位。
2. r58_threechapters.jpg —— c1/c2/c3 三章同机位并排。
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
    return ImageFont.truetype(FONT_PATH, size)


def header(width: int, title: str, subtitle: str) -> Image.Image:
    img = Image.new("RGB", (width, 78), HEADER_BG)
    draw = ImageDraw.Draw(img)
    draw.text((28, 12), title, font=font(30), fill=TEXT)
    draw.text((30, 52), subtitle, font=font(17), fill=SUB)
    return img


def fit(path: Path, width: int, height: int) -> Image.Image:
    img = Image.open(path).convert("RGB")
    scale = max(width / img.width, height / img.height)
    resized = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def compare() -> None:
    w, h, label_h = 1280, 720, 40
    out = Image.new("RGB", (w, 78 + (h + label_h) * 2), (18, 18, 20))
    out.paste(header(w, "田块外围地面 · 第57轮 vs 第58轮", "同 farm c_fieldW 机位；第58轮把 ground_grass02 / grasswithered00 换成自定义 wheat/ground_drygrass"), (0, 0))
    rows = [
        ("第57轮：外围仍是偏绿草皮，和田块黄沙感脱节", "r57edge3_c1_c_fieldW.png"),
        ("第58轮：自定义枯草地面，外围变成黄褐干草与沙土", "r58final2_c1_c_fieldW.png"),
    ]
    y = 78
    for label, name in rows:
        out.paste(fit(WALK / name, w, h), (0, y))
        d = ImageDraw.Draw(out)
        d.rectangle((0, y + h, w, y + h + label_h), fill=LABEL_BG)
        d.text((16, y + h + 8), label, font=font(21), fill=TEXT)
        y += h + label_h
    out.save(WALK / "r58_ground_compare.jpg", quality=92)
    print("wrote", WALK / "r58_ground_compare.jpg")


def three() -> None:
    names = ["wheat_c1", "wheat_c2", "wheat_c3"]
    tw, th, lh, hh = 640, 360, 40, 78
    out = Image.new("RGB", (tw * 3, hh + th + lh * 2), (18, 18, 20))
    out.paste(header(tw * 3, "第58轮 · 三章枯草地面与田缘", "同 farm c_fieldW 机位；三章均使用 wheat/ground_drygrass，外围不再有鲜绿草皮"), (0, 0))
    for i, name in enumerate(names):
        x = i * tw
        out.paste(fit(WALK / f"r58final2_{name[-2:]}_c_fieldW.png", tw, th), (x, hh))
        d = ImageDraw.Draw(out)
        d.rectangle((x, hh + th, x + tw, hh + th + lh), fill=LABEL_BG)
        d.text((x + 14, hh + th + 9), f"{name} · 西田正视", font=font(20), fill=TEXT)
    out.save(WALK / "r58_threechapters.jpg", quality=92)
    print("wrote", WALK / "r58_threechapters.jpg")


if __name__ == "__main__":
    compare()
    three()

