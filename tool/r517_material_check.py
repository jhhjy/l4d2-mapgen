"""R517 材质名核对：VMF 里引用的每个材质，逐条在游戏资源里查是否存在。

为什么不用眼睛看：vbsp 对不存在的 $basetexture 不报错，只是贴图变粉黑格（checker），
进游戏才暴露。所以必须在编译前用 VPK 索引逐个核对。

查的顺序（和引擎一致）：loose 文件（left4dead2/materials/ 下真文件）优先，其次 pak01 VPK。
addons 里的自定义材质不查（那是第三方的，不在交付物责任范围内），但会单独标出。

用法：
  py -3 tool\r517_material_check.py --glob "D:\\L4D2_Work\\R480_gen\\skyisle\\*.vmf"
  py -3 tool\r517_material_check.py --glob "..." --json D:\\L4D2_Work\\_r517\\mat_check.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

import srctools.filesys as F

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
# 生成器自己产出的材质（tool\generated 下的 vmt），在游戏目录里查不到属正常，要单独认
GEN_HINTS = ("r5_", "gen_", "all15_")


def build_chain():
    """游戏目录 + pak01 VPK 的链式文件系统（等价于引擎的搜索顺序）。

    踩坑记录：srctools 的 FileSystem(open_bin) 对不存在文件抛的是 NotImplementedError，
    FileSystemChain 会把这种异常直接冒上来、不继续查下一层，导致"全部 MISS"的假结论。
    所以这里不靠链，改成自己在查表时先判 loose 再查 VPK。
    """
    return F.VPKFileSystem(str(GAME / "pak01_dir.vpk"))


def norm(mat):
    m = mat.strip().replace("\\", "/").lower()
    if not m.startswith("materials/"):
        m = "materials/" + m
    if not m.endswith(".vmt"):
        m = m + ".vmt"
    return m


def vmf_face_materials(text):
    """只取 side 块里的 material（面材质）。

    坑：VMF 里 `"material" "1"` 这种数字值是 func_breakable 的实体键（0–11 的碎块材质枚举，
    决定碎块音效/残骸类型），不是贴图名。第一版直接全文件正则，把 maze c1/c2 的 3 处
    func_breakable 误判成"缺材质 materials/1.vmt"，必须先切出 side 块再取。
    """
    mats = []
    for blk in re.findall(r"side\s*\{[^}]*\}", text):
        for m in re.finditer(r'"material"\s+"([^"]+)"', blk):
            mats.append(m.group(1))
    return mats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", required=True, help="VMF 路径通配")
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    # 用 glob.glob 而不是 Path.glob：Path 不接受带目录通配的绝对路径（`...\*\*.vmf` 会匹配不到）
    import glob as _glob
    vmfs = [Path(p) for p in sorted(_glob.glob(a.glob, recursive=True))]
    if not vmfs:
        print(f"没匹配到 VMF：{a.glob}")
        return 1

    chain = build_chain()
    result = {}
    for p in vmfs:
        t = p.read_text(encoding="utf-8", errors="replace")
        mats = vmf_face_materials(t)
        uniq = sorted({norm(m) for m in mats})
        rows = []
        for m in uniq:
            exist = False
            src = "MISS"
            # 先判 loose 真文件（生成器自己产的 vmt 就在这儿），再查 VPK
            if (GAME / m).exists():
                exist, src = True, "loose"
            else:
                try:
                    chain.open_bin(m).close()
                    exist, src = True, "vpk"
                except Exception:
                    exist, src = False, "MISS"
            gen = any(h in m for h in GEN_HINTS)
            rows.append({"material": m, "exists": exist, "source": src, "generator_local": gen})
        result[p.name] = {
            "refs": len(mats),
            "unique": len(uniq),
            "miss": [r["material"] for r in rows if not r["exists"]],
            "rows": rows,
        }
        print(f"\n== {p.name}：引用 {len(mats)} 次 / 去重 {len(uniq)} 个")
        for r in rows:
            flag = "OK " if r["exists"] else ("GEN" if r["generator_local"] else "MISS")
            print(f"   [{flag}] {r['material']:60s} {r['source']}")

    total_miss = sum(len(v["miss"]) for v in result.values())
    print(f"\n合计 VMF {len(vmfs)} 张，缺失材质 {total_miss} 个")
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print("JSON=" + a.json)
    return 0 if total_miss == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
