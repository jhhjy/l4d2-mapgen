# -*- coding: utf-8 -*-
"""R111：生成旧/新材质与 c1 出生点前后地面对照图。只读输入。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"


def font(size: int):
    """优先微软雅黑，缺失时回退默认字体。"""
    for path in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arial.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def texture_pair(old_path: Path, new_path: Path, out_path: Path, old_label: str, new_label: str):
    """两张 512 材质并排，顶部放标签。"""
    old = Image.open(old_path).convert("RGB")
    new = Image.open(new_path).convert("RGB")
    top = 54
    canvas = Image.new("RGB", (1040, 512 + top), (24, 24, 24))
    canvas.paste(old, (0, top))
    canvas.paste(new, (528, top))
    d = ImageDraw.Draw(canvas)
    f = font(22)
    d.text((10, 12), old_label, fill=(230, 220, 200), font=f)
    d.text((538, 12), new_label, fill=(230, 220, 200), font=f)
    canvas.save(out_path)
    print(f"SAVED {out_path} {canvas.size}")


def frame_pair(before_path: Path, after_path: Path, out_path: Path):
    """两张 1280×720 游戏帧并排缩放，顶部标签。"""
    before = Image.open(before_path).convert("RGB").resize((640, 360), Image.LANCZOS)
    after = Image.open(after_path).convert("RGB").resize((640, 360), Image.LANCZOS)
    top = 40
    canvas = Image.new("RGB", (1280, 360 + top), (24, 24, 24))
    canvas.paste(before, (0, top))
    canvas.paste(after, (640, top))
    d = ImageDraw.Draw(canvas)
    f = font(22)
    d.text((10, 8), "BEFORE / dry soil platform", fill=(235, 225, 205), font=f)
    d.text((650, 8), "AFTER / wet soil platform", fill=(235, 225, 205), font=f)
    canvas.save(out_path)
    print(f"SAVED {out_path} {canvas.size}")


def main() -> None:
    texture_pair(
        REPORTS / "r111_before_wheat_stubble.png",
        REPORTS / "r111_stubble_new.png",
        REPORTS / "r111_stubble_compare.png",
        "OLD / dry stubble (mean 63.9/53.7/38.7)",
        "NEW / wet stubble + shallow water",
    )
    texture_pair(
        REPORTS / "r111_before_wheat_soil.png",
        REPORTS / "r111_soil_new.png",
        REPORTS / "r111_soil_compare.png",
        "OLD / dry soil (mean 52.6/43.0/33.6)",
        "NEW / wet soil, no puddles on raised pad",
    )
    frame_pair(
        REPORTS / "r111_c1_before_down.png",
        REPORTS / "r111_c1_final_down.png",
        REPORTS / "r111_c1_ground_compare.png",
    )


if __name__ == "__main__":
    main()
