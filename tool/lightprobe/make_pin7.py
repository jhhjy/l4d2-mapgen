# -*- coding: utf-8 -*-
"""R551：生成 `_r534_wedge_wall_pin7` —— 结构性修复（不是调参）。

三件事，一件不多：
  1) `_distance` 覆盖全部撤回：pin4b 的原值一律保留（185 个），只给缺失的 6 个补 `_distance 600`；
     不新增 `_fifty_percent_distance` / `_zero_percent_distance`（R550 的产物一并撤回）
  2) 只动两组亮度：6 个「原本缺 _distance」的 light 117→30（仍保持无衰减）；42 个 light_spot 144→100
  3) 给 D3_01 补 9 个本地灯（8 个环 + 1 个顶灯）

**写入纪律（R551 第 4 条）**：全程 bytes 模式，每个 keyvalue 独占一行，每行结束补 \\n。
上一版把 `"_lightHDR"` 与 `"_distance"` 拼成同一行，VMF 报 `Cannot have multiple names on the same line`。

基座：pin4b（tonemap 两条保留、日光 220、ambient 92、brick 0.25、无招牌、新屋面/新灰泥）。
用法: python tool/lightprobe/make_pin7.py
"""
import hashlib
import os
import re
import shutil
import time
from collections import Counter

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin4b"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin7"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin4b.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin7.vmf")

# D3_01 补光：圆心 (-4512.5, 1150.0, 303)，z 抬到 453，半径 200，每 45° 一个 + 正上方一盏
NEW_LIGHTS = [
    (-4312.5, 1150.0, 453.0), (-4371.1, 1291.4, 453.0),
    (-4512.5, 1350.0, 453.0), (-4653.9, 1291.4, 453.0),
    (-4712.5, 1150.0, 453.0), (-4653.9, 1008.6, 453.0),
    (-4512.5, 950.0, 453.0), (-4371.1, 1008.6, 453.0),
    (-4512.5, 1150.0, 523.0),
]


def match_brace(b, s):
    lvl, i = 0, s
    while i < len(b):
        c = b[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("unbalanced")


def set_brightness(val: bytes, new_b: int):
    parts = val.split(b" ")
    if len(parts) != 4:
        return val, None
    old = parts[3]
    parts[3] = str(new_b).encode()
    return b" ".join(parts), old


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))

    ents = []
    for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', buf):
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        cm = re.search(rb'"classname"\s+"([^"]*)"', buf[lb:rb])
        ents.append((cm.group(1).decode() if cm else "?", m.start(), lb, rb))

    lights = [e for e in ents if e[0] in ("light", "light_spot")]
    print("点光源实体:", len(lights), Counter(e[0] for e in lights))

    out = buf
    n_add_dist = 0
    n_no_dist_bright = 0
    n_spot_bright = 0
    bright_log = Counter()

    # 从后往前改，避免下标位移
    for cls, start, lb, rb in sorted(lights, key=lambda x: -x[1]):
        body = out[lb:rb]
        kmap = dict((k.decode(), v.decode()) for k, v in re.findall(rb'"([^"]*)"\s+"([^"]*)"', body))
        has_dist = "_distance" in kmap

        # 1) 只给缺 _distance 的 6 个补 600
        if not has_dist:
            m = re.search(rb'"_lightHDR"\s+"[^"]*"', body)
            ins = b'\t"_distance" "600"\n'
            if m:
                body = body[:m.end()] + b"\n" + ins + body[m.end() + 1:]
            else:
                idx = body.rfind(b"}")
                body = body[:idx] + ins + body[idx:]
            n_add_dist += 1

            # 2a) 这 6 个亮度 117 → 30
            m2 = re.search(rb'"_light"\s+"([^"]*)"', body)
            if m2:
                nv, old = set_brightness(m2.group(1), 30)
                body = body[:m2.start(1)] + nv + body[m2.end(1):]
                n_no_dist_bright += 1
                bright_log[(old.decode() if old else "?", 30)] += 1
        elif cls == "light_spot":
            # 2b) 42 个 light_spot 144 → 100
            m2 = re.search(rb'"_light"\s+"([^"]*)"', body)
            if m2:
                nv, old = set_brightness(m2.group(1), 100)
                body = body[:m2.start(1)] + nv + body[m2.end(1):]
                n_spot_bright += 1
                bright_log[(old.decode() if old else "?", 100)] += 1

        out = out[:lb] + body + out[rb:]

    print("\n补 _distance 600 的实体: %d（应 6）" % n_add_dist)
    print("无衰减灯亮度改 30 的实体: %d（应 6）" % n_no_dist_bright)
    print("light_spot 亮度改 100 的实体: %d（应 42）" % n_spot_bright)
    print("亮度改动明细:")
    for (o, n), c in sorted(bright_log.items()):
        print("  %s → %d : %d 个" % (o, n, c))

    # 3) 追加 9 个新灯（放在文件末尾，顶层，不属于任何块）
    used_ids = [int(x) for x in re.findall(rb'"id"\s+"(\d+)"', out)]
    next_id = max(used_ids) + 1
    blocks = []
    for k, (x, y, z) in enumerate(NEW_LIGHTS):
        blocks.append(
            b'entity\n{\n'
            b'\t"id" "' + str(next_id + k).encode() + b'"\n'
            b'\t"classname" "light"\n'
            b'\t"origin" "' + ("%.2f %.2f %.2f" % (x, y, z)).encode() + b'"\n'
            b'\t"_light" "255 245 225 90"\n'
            b'\t"_lightHDR" "-1 -1 -1 1"\n'
            b'\t"_distance" "380"\n'
            b'}\n'
        )
    if not out.endswith(b"\n"):
        out += b"\n"
    out += b"\n".join(blocks)
    print("\n新增灯 %d 个，id %d..%d" % (len(blocks), next_id, next_id + len(NEW_LIGHTS) - 1))

    os.makedirs(DST_DIR, exist_ok=True)
    open(DST, "wb").write(out)
    st = os.stat(DST)
    print("\n落盘: %s" % DST)
    print("大小: %d B（源 %d B，差 %+d B）" % (st.st_size, len(buf), st.st_size - len(buf)))
    print("mtime: %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
    print("sha256: %s" % hashlib.sha256(out).hexdigest())

    chk = open(DST, "rb").read()

    # ---- 回读 1：_distance 各档计数 ----
    dist = Counter()
    bright = Counter()
    light_total = 0
    for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', chk):
        lb = chk.index(b"{", m.start())
        rb2 = match_brace(chk, lb)
        cm = re.search(rb'"classname"\s+"([^"]*)"', chk[lb:rb2])
        if not cm or cm.group(1) not in (b"light", b"light_spot"):
            continue
        light_total += 1
        body = chk[lb:rb2]
        dm = re.search(rb'"_distance"\s+"([^"]*)"', body)
        dist[dm.group(1).decode() if dm else "缺失"] += 1
        lm = re.search(rb'"_light"\s+"([^"]*)"', body)
        if lm:
            bright[lm.group(1).decode()] += 1

    print("\n[回读] 点光源总数: %d（应 200 = 191 + 9）" % light_total)
    print("[回读] _distance 各档计数:")
    for v, c in sorted(dist.items(), key=lambda x: (x[0] == "缺失", x[0])):
        print("  %-8s %3d" % (v, c))
    print("[回读] 亮度分布:")
    for v, c in bright.most_common():
        print("  %-24s %3d" % (v, c))
    print("[回读] _light 第四值 = 30 的实体数: %d（应 6）"
          % sum(1 for v in bright for _ in range(0) ) if False else
          "[回读] _light 第四值 = 30 的实体数: %d（应 6）"
          % sum(c for v, c in bright.items() if v.endswith(" 30")))
    print("[回读] _fifty_percent_distance: %d（应 0，R550 的产物已撤回）" % chk.count(b'"_fifty_percent_distance"'))
    print("[回读] _zero_percent_distance: %d（应 0）" % chk.count(b'"_zero_percent_distance"'))

    # ---- 回读 2：结构 & 单行双键检查 ----
    print("\n[结构] 花括号平衡 %d（应 0）；side %d（应 25,854）；solid %d（应 4,545）"
          % (chk.count(b"{") - chk.count(b"}"),
             len(re.findall(rb'(?m)^[ \t]*side[ \t]*\r?$', chk)),
             len(re.findall(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', chk))))
    bad = [i + 1 for i, line in enumerate(chk.split(b"\n")) if line.count(b'"') > 4]
    print("[单行双键检查] 引号>4 的行数: %d（应 0）" % len(bad))
    if bad:
        print("  前 5 行行号:", bad[:5])
    for pat in [b'"_light" "255 222 170 220"', b'"_ambient" "130 140 155 92"',
                b"SetTonemapRate,0.25,0,-1", b"SetTonemapPercentBrightPixels,5,0,-1",
                b"SetAutoExposureMin,1,0,-1", b"SetAutoExposureMax,1,0,-1"]:
        print("  %-38s %d（应 1）" % (pat.decode(), chk.count(pat)))

    stats = os.path.join(SRC_DIR, "golden_medium_wall_pin4b.gen.stats.json")
    if os.path.exists(stats):
        shutil.copy2(stats, os.path.join(DST_DIR, "golden_medium_wall_pin7.gen.stats.json"))


if __name__ == "__main__":
    main()