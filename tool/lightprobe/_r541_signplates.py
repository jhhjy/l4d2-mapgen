# -*- coding: utf-8 -*-
"""R541-3：13 块 tile/yellow02 空白招牌薄板的普查与处理（**二进制安全版**）。

为什么重写：前一版用文本模式读写，Python 的通用换行会把只含 \\n 的行也写成 \\r\\n，
文件从 7.73 MB 膨胀到 8.08 MB（+349 KB）。VMF 必须逐字节可复现，所以这里全程 bytes。

流程：
1) 在 bytes 上做花括号配对，切出 world / entity 顶层块；
2) 块内找 solid 子块，读面材质与 plane 三点算包围盒；
3) --apply 时按块区间**原位删除**（仅删该 solid 的字节区间，其余字节零改动）。
用法: python tool/lightprobe/_r541_signplates.py <vmf> [--apply]
"""
import re
import shutil
import sys

TARGET = b"tile/yellow02"
SOLID_RE = re.compile(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{')
BLOCK_RE = re.compile(rb'(?m)^(world|entity)\s*\r?\n[ \t]*\{')


def match_brace(buf, start):
    """buf[start] == '{'，返回配对 '}' 的下标"""
    lvl = 0
    i = start
    while i < len(buf):
        c = buf[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("花括号不配对")


def main():
    vmf = sys.argv[1]
    apply = "--apply" in sys.argv
    buf = open(vmf, "rb").read()
    print("文件:", vmf)
    print("原始大小: %d B    %s 出现: %d 处" % (len(buf), TARGET.decode(), buf.count(TARGET)))

    hits = []
    for m in BLOCK_RE.finditer(buf):
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        cls = "worldbrush"
        if m.group(1) == b"entity":
            cm = re.search(rb'"classname"\s+"([^"]*)"', buf[lb:rb])
            cls = cm.group(1).decode() if cm else "?"
        pos = lb
        while True:
            sm = SOLID_RE.search(buf, pos, rb)
            if not sm:
                break
            slb = buf.index(b"{", sm.start())
            srb = match_brace(buf, slb)
            body = buf[slb:srb + 1]
            mats = re.findall(rb'"material"\s+"([^"]*)"', body)
            if mats and all(x == TARGET for x in mats):
                sid = re.search(rb'"id"\s+"(\d+)"', body)
                pts = re.findall(rb'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', body)
                xs, ys, zs = [], [], []
                for p in pts:
                    xs += [float(p[0]), float(p[3]), float(p[6])]
                    ys += [float(p[1]), float(p[4]), float(p[7])]
                    zs += [float(p[2]), float(p[5]), float(p[8])]
                hits.append({
                    "id": sid.group(1).decode() if sid else "?",
                    "cls": cls, "nface": len(pts),
                    "span": (sm.start(), srb + 1),
                    "dim": (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) if xs else (0, 0, 0),
                    "ctr": ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2) if xs else (0, 0, 0),
                    "zr": (min(zs), max(zs)) if zs else (0, 0),
                })
            pos = srb + 1

    print("整块全部为 %s 的 solid: %d 个（总面数 %d / %d）"
          % (TARGET.decode(), len(hits), sum(h["nface"] for h in hits), buf.count(TARGET)))
    for h in hits:
        print("  id=%-6s %-12s 面=%-2d 尺寸=(%.0f,%.0f,%.0f) 中心=(%.0f,%.0f,%.0f) z=(%.0f..%.0f)"
              % (h["id"], h["cls"], h["nface"], h["dim"][0], h["dim"][1], h["dim"][2],
                 h["ctr"][0], h["ctr"][1], h["ctr"][2], h["zr"][0], h["zr"][1]))

    if not apply:
        print("\n[普查模式] 未改动文件")
        return

    shutil.copy2(vmf, vmf + ".beforesign.bak")
    new = buf
    for h in sorted(hits, key=lambda x: -x["span"][0]):
        a, b = h["span"]
        new = new[:a] + new[b:]
    open(vmf, "wb").write(new)
    print("\n[已删除] %d 个 solid；新大小 %d B（减少 %d B）；剩余 %s 处 %d"
          % (len(hits), len(new), len(buf) - len(new), TARGET.decode(), new.count(TARGET)))
    print("花括号平衡: %d（应 0）" % (new.count(b"{") - new.count(b"}")))
    print("solid 块数: %d（原 %d）" % (len(SOLID_RE.findall(new)), len(SOLID_RE.findall(buf))))


if __name__ == "__main__":
    main()