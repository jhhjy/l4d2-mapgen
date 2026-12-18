# -*- coding: utf-8 -*-
# R565 模仿对照板生成器
# 每组四联：[真实参考(CC0 实拍 Color) | 新 albedo | 新法线 | 游戏内试贴(占位)]
# 游戏内试贴面板在最小试贴测试图跑完实拍后回填；未回填前明确标「待拍」，不作为过检证据。
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PREVIEW = Path(r"D:\L4D2_Work\_r565_mat\previews_hq")
CC0 = REPO / "assets" / "r82_cc0"
OUT = REPO / "reports" / "r565_boards"
OUT.mkdir(parents=True, exist_ok=True)

PANEL = 300
GAP = 16
LABEL_H = 40
FONT = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 20)

# 五组：key, 标题, 参考图路径, albedo, 法线(可空), 备注
GROUPS = [
    ("brick", "1. 砖墙 brick",
     CC0 / "Bricks060" / "Bricks060_1K-JPG_Color.jpg",
     PREVIEW / "brick.png", PREVIEW / "brick_n.png",
     "错缝红砖、灰缝清晰、色差与污渍；近景看缝、中景不糊成一片"),
    ("facade_concrete", "2. 预制混凝土板 facade_concrete",
     CC0 / "Concrete034" / "Concrete034_1K-JPG_Color.jpg",
     PREVIEW / "facade_concrete.png", PREVIEW / "facade_concrete_n.png",
     "板缝分格、对拉螺栓孔、雨痕与返潮；控孔大小与对比度，避免点状花脸"),
    ("window", "3. 窗户 window_glass / lit / boarded",
     None,  # 窗景真实参考另补（CC0 集内无窗景）
     PREVIEW / "window_glass.png", PREVIEW / "window_glass_n.png",
     "净玻璃框格+反射；暖/冷亮窗 3 格亮 3 格暗；封板窗斜木板+钉点+裂纹"),
    ("shopfront", "4. 底商门面 shopfront",
     CC0 / "Metal032" / "Metal032_1K-JPG_Color.jpg",
     PREVIEW / "shopfront.png", PREVIEW / "shopfront_n.png",
     "竖向金属板缝、拉丝金属、底部污渍带；弱高光不塑料"),
    ("roof", "5. 屋面 roof",
     CC0 / "CorrugatedSteel009" / "CorrugatedSteel009_1K-JPG_Color.jpg",
     PREVIEW / "roof.png", PREVIEW / "roof_n.png",
     "横向波纹钢板、深灰、少量锈斑与积灰；近景波纹连续"),
]

HEADERS = ["真实参考(CC0)", "新 albedo", "新法线", "游戏内试贴"]


def load_panel(path: Path) -> Image.Image:
    if not path or not path.exists():
        img = Image.new("RGB", (PANEL, PANEL), (60, 60, 60))
        d = ImageDraw.Draw(img)
        d.text((20, PANEL // 2 - 10), "缺图", fill=(200, 200, 200), font=FONT)
        return img
    im = Image.open(path).convert("RGB")
    im.thumbnail((PANEL, PANEL), Image.Resampling.LANCZOS)
    bg = Image.new("RGB", (PANEL, PANEL), (30, 30, 30))
    bg.paste(im, ((PANEL - im.width) // 2, (PANEL - im.height) // 2))
    return bg


def placeholder_panel(text: str) -> Image.Image:
    img = Image.new("RGB", (PANEL, PANEL), (40, 44, 48))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, PANEL - 1, PANEL - 1], outline=(120, 120, 120), width=3)
    d.text((30, PANEL // 2 - 30), text, fill=(220, 220, 220), font=FONT)
    d.text((30, PANEL // 2 + 10), "待最小试贴图实拍回填", fill=(170, 170, 170), font=FONT)
    return img


def build_group(key, title, ref, alb, nrm, note) -> Path:
    panels = [load_panel(ref), load_panel(alb), load_panel(nrm),
              placeholder_panel("待试贴")]
    w = PANEL * 4 + GAP * 5
    h = PANEL + LABEL_H * 2 + GAP
    canvas = Image.new("RGB", (w, h), (24, 24, 24))
    d = ImageDraw.Draw(canvas)
    d.text((GAP, 8), title, fill=(255, 255, 255), font=FONT)
    d.text((GAP, 34), note, fill=(180, 180, 180), font=FONT)
    x = GAP
    for i, (p, head) in enumerate(zip(panels, HEADERS)):
        canvas.paste(p, (x, LABEL_H + GAP))
        d.text((x, LABEL_H + GAP + PANEL + 4), head, fill=(200, 200, 200), font=FONT)
        x += PANEL + GAP
    out = OUT / f"board_{key}.png"
    canvas.save(out)
    return out


def build_overview(boards: list[Path]) -> Path:
    groups_im = [Image.open(b) for b in boards]
    w = max(g.width for g in groups_im)
    h = sum(g.height for g in groups_im) + GAP * (len(groups_im) - 1)
    canvas = Image.new("RGB", (w, h), (24, 24, 24))
    y = 0
    for g in groups_im:
        canvas.paste(g, (0, y))
        y += g.height + GAP
    out = OUT / "board_overview.png"
    canvas.save(out)
    return out


def main() -> None:
    made = []
    for g in GROUPS:
        made.append(build_group(*g))
    ov = build_overview(made)
    print("分组板:", *[str(m) for m in made], sep="\n  ")
    print("总览:", ov)


if __name__ == "__main__":
    main()
