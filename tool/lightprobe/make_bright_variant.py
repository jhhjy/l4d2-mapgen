# -*- coding: utf-8 -*-
"""
R560 亮度变体生成器：把指定亮度档的灯整体改到另一个亮度，其余一个字节不动。

背景（为什么需要这个工具）
--------------------------
`D1_01下` 在 pin8 是 139.2 / 0.54%，在 pin13 是 230.0 / 34.84%。
主代理核过：**D1 地面点 700u 内的灯，pin8 与 pin13 完全同一批 13 盏，直接照度
算出来都是 492.0，一位不差。** 也就是说地面上没有任何新灯直照。
但画面里>=250 的像素从 0.00% 涨到 41.50%，整块地面被抬到 200–252。

结论只能落在 vrad 的间接光（radiosity）上：新加的 453 盏灯把全图辐射通量抬高，
地面把这份间接光几乎全吃下来了（朝天面），墙面只吃到一小部分（+12 ~ +24）。

所以唯一有效的杠杆是**总通量**，也就是新灯的亮度。本工具就是干这个的：
只改亮度档等于 `--from` 的那些灯的 `_light` 第 4 个分量，改成 `--to`。

安全性
------
- 用正则整块替换 `"classname" "light"` 实体的 `_light` 行，**不碰几何、不碰其它键**
- 落盘前断言：顶层 entity 数不变、light 数不变、花括号配平、改动盏数等于预期
- 支持 `--dist` 顺带改 `_distance`（默认不改）

用法
----
python make_bright_variant.py <in.vmf> <out.vmf> --from 70 --to 35 [--dist 350] [--expect 453]
"""
import hashlib
import re
import sys


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def mask_strings(text):
    return re.sub(r'"[^"]*"', lambda m: '"' + ' ' * (len(m.group(0)) - 2) + '"', text)


def count_top_entities(text):
    masked = mask_strings(text)
    out = []
    depth = 0
    start = None
    for i, ch in enumerate(masked):
        if ch == '{':
            if depth == 0:
                j = i - 1
                while j >= 0 and masked[j] in ' \t\r\n':
                    j -= 1
                k = j
                while k >= 0 and (masked[k].isalnum() or masked[k] == '_'):
                    k -= 1
                if masked[k + 1:j + 1].lower() == 'entity':
                    start = k + 1
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start is not None:
                blk = text[start:i + 1]
                m = re.search(r'"classname"\s+"([^"]*)"', blk)
                out.append(m.group(1) if m else '?')
                start = None
    return out


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]

    def arg(name, default=None, cast=float):
        return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

    frm = arg('--from', 70.0)
    to = arg('--to', 35.0)
    dist = arg('--dist', None, int)
    expect = arg('--expect', None, int)

    text = open(src, 'rb').read().decode('latin-1')
    changed = [0]

    def repl(m):
        """m.group(0) = 整个 entity 块；只重写 _light（和可选 _distance）。"""
        blk = m.group(0)
        if '"classname" "light"' not in blk:
            return blk

        hit = [False]   # 本块是否命中亮度档

        def fix_light(mm):
            parts = mm.group(2).split()
            if len(parts) != 4:
                return mm.group(0)
            if abs(float(parts[3]) - frm) > 1e-6:
                return mm.group(0)
            hit[0] = True
            changed[0] += 1
            # 保留原 RGB，只换第 4 个分量（亮度），避免顺带改色温
            return '%s"%s %s %s %d"' % (mm.group(1), parts[0], parts[1], parts[2], int(round(to)))

        out = re.sub(r'("_light"\s+)"([^"]*)"', fix_light, blk)
        # 只有本块命中过，才动 _distance —— 否则会把原灯射程一起改掉
        # （2026-12-15 pin18 事故：无条件下改，611 盏灯全变 150，整版作废）
        if dist is not None and hit[0]:
            out = re.sub(r'("_distance"\s+)"[^"]*"', lambda mm: mm.group(1) + '"%d"' % dist, out)
        return out

    out = re.sub(r'entity\s*\{.*?\n\}', repl, text, flags=re.S)

    # ---- 硬断言 ----
    before = count_top_entities(text)
    after = count_top_entities(out)
    brace_ok = mask_strings(out).count('{') == mask_strings(out).count('}')
    ok = (len(after) == len(before)
          and after.count('light') == before.count('light')
          and brace_ok
          and (expect is None or changed[0] == expect))

    print('改动 %d 盏（亮度 %.0f → %.0f）%s' % (changed[0], frm, to, '' if dist is None else '，射程 → %d' % dist))
    print('顶层实体 %d → %d   light %d → %d   花括号 %s'
          % (len(before), len(after), before.count('light'), after.count('light'),
             'OK' if brace_ok else 'FAIL'))
    if not ok:
        print('断言未通过，不落盘。')
        return 4

    open(dst, 'wb').write(out.encode('latin-1'))
    print('已写入', dst)
    print('大小   =', len(out.encode('latin-1')))
    print('sha256 =', sha256_of(dst))
    return 0


if __name__ == '__main__':
    sys.exit(main())