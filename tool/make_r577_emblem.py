# -*- coding: utf-8 -*-
"""make_r577_emblem.py —— 生成 1F 大堂地面青铜徽章贴花（infodecal，RGBA 半透明贴花）。

【R577 修正】首版用了 DecalModulate + 白底，实拍 b1 lobby 下视发现 DecalModulate 只乘光照图、
  不吃地面反照率，白底在大堂里显示成一整块刺眼的纯白方块（证据：_r577_c3/preview/b1/s3_lobby.jpg）。
  改为官方 rock 贴花同款的 VertexLitGeneric + $translucent 1 + $decal 1，RGBA8888 带 Alpha：
  背景 Alpha=0 完全不盖地面，只有青铜线条 Alpha≈0.92 叠在水磨石上。
  图案：双环 + 八向罗盘刻度 + 退台塔楼剪影 + 基准线，几何对称。
"""
from __future__ import annotations

import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw
from srctools.vtf import VTF, ImageFormats, VTFFlags

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
REPO_DEC = REPO / "materials" / "decals"
GAME_DEC = GAME / "materials" / "decals"
S = 1024  # 2x 超采样画布，最终缩到 512 防止锯齿


def ring(dr, r, w, col):
    """画同心圆环。"""
    dr.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), outline=col, width=w)


def main():
    # RGBA：背景 Alpha=0 完全透明（RGB 填青铜色，避免缩放产生黑边）
    clear = (140, 115, 85, 0)
    dark = (122, 98, 70, 235)    # 深青铜主线
    mid = (168, 140, 104, 215)   # 浅青铜细节
    img = Image.new("RGBA", (S, S), clear)
    dr = ImageDraw.Draw(img)
    c = S // 2

    # 外双环（粗外环 + 细内环）
    ring(dr, 430, 14, dark)
    ring(dr, 396, 5, mid)

    # 四向长刻度 + 四向短刻度（罗盘）
    for k in range(8):
        ang = k * math.pi / 4.0
        r0 = 348
        r1 = 396 if k % 2 == 0 else 374
        w = 12 if k % 2 == 0 else 7
        x0, y0 = c + r0 * math.cos(ang), c + r0 * math.sin(ang)
        x1, y1 = c + r1 * math.cos(ang), c + r1 * math.sin(ang)
        dr.line((x0, y0, x1, y1), fill=dark, width=w)

    # 内环
    ring(dr, 312, 7, dark)

    # 中央塔楼剪影（阶梯退台 + 顶部天线）
    dr.rectangle((c - 46, 360, c + 46, 680), fill=dark)       # 主塔身
    dr.rectangle((c - 30, 300, c + 30, 360), fill=dark)       # 退台 1
    dr.rectangle((c - 16, 246, c + 16, 300), fill=dark)       # 退台 2
    dr.rectangle((c - 5, 176, c + 5, 246), fill=dark)         # 天线/塔冠
    # 塔身两侧低层裙楼
    dr.rectangle((c - 138, 540, c - 52, 680), fill=mid)
    dr.rectangle((c + 52, 540, c + 138, 680), fill=mid)
    # 塔身横向窗带（透明镂空）与竖向中缝
    for yy in range(392, 660, 34):
        dr.rectangle((c - 34, yy, c + 34, yy + 10), fill=clear)
    dr.rectangle((c - 4, 372, c + 4, 668), fill=clear)
    # 裙楼横带
    for yy in range(568, 660, 28):
        dr.rectangle((c - 128, yy, c - 62, yy + 7), fill=clear)
        dr.rectangle((c + 62, yy, c + 128, yy + 7), fill=clear)

    # 底部基准线 + 底饰弧
    dr.rectangle((c - 250, 684, c + 250, 698), fill=dark)
    dr.arc((c - 300, c - 300, c + 300, c + 300), 62, 118, fill=mid, width=5)

    # 缩到 512 并写 RGBA8888 VTF
    out = img.resize((512, 512), Image.LANCZOS)
    REPO_DEC.mkdir(parents=True, exist_ok=True)
    GAME_DEC.mkdir(parents=True, exist_ok=True)
    vtf = VTF(512, 512, version=(7, 4), fmt=ImageFormats.RGBA8888, bump_scale=1.0)
    # 【R578 修正】必须显式置 EIGHTBITALPHA（0x2000）：srctools 保存头时 flags 默认 EMPTY，
    # 引擎把 RGBA8888 当无 Alpha 纹理采样，Alpha 全变 0 —— 实拍 lobby 下视变成整块黑底 + 爆点圆环。
    # 置位后 VTF 头 flags=0x2000，引擎按 8bit Alpha 混合，背景 Alpha=0 完全透出地面水磨石。
    vtf.flags |= VTFFlags.EIGHTBITALPHA
    frame = vtf.get()
    frame.copy_from(out.tobytes(), ImageFormats.RGBA8888)
    vtf.compute_mipmaps()
    with (REPO_DEC / "coord2map_tower_emblem.vtf").open("wb") as f:
        vtf.save(f)
    vmt = '''VertexLitGeneric
{
	"$basetexture" "decals/coord2map_tower_emblem"
	"$translucent" "1"
	"$decal" "1"
	"$decalscale" "0.45"
	"%keywords" "l4d2,city,decal"
}
'''
    (REPO_DEC / "coord2map_tower_emblem.vmt").write_text(vmt, encoding="ascii")
    for ext in ("vtf", "vmt"):
        shutil.copy2(REPO_DEC / f"coord2map_tower_emblem.{ext}", GAME_DEC / f"coord2map_tower_emblem.{ext}")
    # 额外落一张灰底合成预览供目视检查（写到工作盘，不污染仓库）
    prev = Image.new("RGBA", (512, 512), (188, 178, 162, 255))
    prev.alpha_composite(out)
    (Path(r"D:\L4D2_Work\_r577_c3") / "emblem_preview_rgba.png").parent.mkdir(parents=True, exist_ok=True)
    prev.convert("RGB").save(Path(r"D:\L4D2_Work\_r577_c3") / "emblem_preview_rgba.png")
    print("EMBLEM OK 512x512 RGBA8888(alpha decal) ->", GAME_DEC / "coord2map_tower_emblem.vtf")


if __name__ == "__main__":
    main()