# ===========================================================================
# inject_ascent_dict.py —— 把稳定版 BSP 里的 stringtable 字典补进新 BSP
# ===========================================================================
# L4D2 的 stringtable 字典不是普通 BSP lump，而是 BSP 末尾 PAKFILE（ZIP）
# 里的一个条目：stringtable_dictionary.dct。
# v13 稳定版是游戏内 nav_generate 时引擎自动写进去的，所以它的 PAKFILE
# 比现在用 -SkipNavGen 构建的 BSP 多 1.49MB。
#
# 本脚本不重新编译几何，只从 v13 稳定 BSP 中提取该条目，再追加到目标
# BSP 的 PAKFILE，最后用 srctools 写回。这样不会碰任何 brush/entity/
# lighting 数据，也不会改变 NAV。
# ===========================================================================
import io
import struct
import sys
import zipfile

import srctools.bsp as B

DICT_NAME = "stringtable_dictionary.dct"


def read_pak(bsp_path: str) -> bytes:
    """读取 BSP 的 PAKFILE lump 原始 ZIP 数据。"""
    bsp = B.BSP(bsp_path)
    return bytes(bsp.lumps[B.BSP_LUMPS.PAKFILE].data)


def inject(src_bsp: str, target_bsp: str, out_bsp: str) -> None:
    """从 src_bsp 取字典条目，追加到 target_bsp 的 PAKFILE 后另存。"""
    src_pak = read_pak(src_bsp)
    with zipfile.ZipFile(io.BytesIO(src_pak)) as zsrc:
        if DICT_NAME not in zsrc.namelist():
            raise RuntimeError(f"{src_bsp} 的 PAKFILE 里没有 {DICT_NAME}")
        dict_bytes = zsrc.read(DICT_NAME)

    bsp = B.BSP(target_bsp)
    old_pak = bytes(bsp.lumps[B.BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(old_pak)) as zold:
        names = zold.namelist()
        payloads = {name: zold.read(name) for name in names}

    # 用新 ZIP 重建，所有条目都保持 STORED（不压缩）。
    # L4D2 的 PAKFILE 读取器对 DEFLATE/data descriptor（flag 0x8）兼容很差，
    # v13 能正常识别的字典包就是 bspzip 写出的全 STORED ZIP。
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
        for name in names:
            if name == DICT_NAME:
                continue
            zout.writestr(name, payloads[name])
        zout.writestr(
            DICT_NAME,
            dict_bytes,
            compress_type=zipfile.ZIP_STORED,
        )

    bsp.lumps[B.BSP_LUMPS.PAKFILE].data = buf.getvalue()
    bsp.save(out_bsp)
    print(
        f"OK {out_bsp}: {len(dict_bytes)} bytes dict, "
        f"pak {len(old_pak)} -> {len(buf.getvalue())}"
    )


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(
            "用法: inject_ascent_dict.py <稳定版bsp> <目标bsp> <输出bsp>"
        )
    inject(sys.argv[1], sys.argv[2], sys.argv[3])
