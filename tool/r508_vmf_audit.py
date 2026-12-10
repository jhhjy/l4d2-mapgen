# =============================================================================
# r508_vmf_audit.py —— 扫 VMF 里的可疑 solid（面数 <4、重复平面、退化尺寸）
#
# 背景：metro c2 的 vbsp 在 2.4 秒处 0xC0000005 崩溃，日志先报
#   WARNING: BSP node with unbounded volume (material: ...cinderwall02_3084_-1387_-702)
#   Warning: Fell out of small block heap!
# 「unbounded volume」意味着某个 brush 的平面没有围成有限体积，
# BSP 切分时会无限递归，最终爆内存/栈。本脚本用来定位到底哪个 solid 坏。
#
# 用法：py -3 tool\r508_vmf_audit.py <file.vmf> [--material <关键字>]
# =============================================================================
import re
import sys
from collections import Counter


def iter_solids(txt):
    """按配对大括号切出每个 solid 块的正文。"""
    for m in re.finditer(r'^(\t*)solid\s*$', txt, re.M):
        # 从 solid 自己的左大括号开始计深度（之前从 m.end() 起算会把整段都吞掉）
        open_at = txt.find('{', m.end())
        if open_at < 0:
            continue
        i = open_at + 1
        depth = 1
        while depth > 0:
            j = txt.find('{', i)
            k = txt.find('}', i)
            if k < 0:
                break
            if j >= 0 and j < k:
                depth += 1
                i = j + 1
            else:
                depth -= 1
                i = k + 1
        yield txt[open_at + 1:i]


def plane_of(side_body):
    m = re.search(r'"plane"\s+"([^"]+)"', side_body)
    return m.group(1) if m else None


def main():
    path = sys.argv[1]
    mat_filter = ''
    if '--material' in sys.argv:
        mat_filter = sys.argv[sys.argv.index('--material') + 1]

    txt = open(path, encoding='utf8', errors='replace').read()
    solids = list(iter_solids(txt))
    print(f'solid 总数 {len(solids)}')

    counts = Counter()
    bad_face = []
    dup_plane = []
    hit_mat = []
    for idx, body in enumerate(solids):
        sides = re.findall(r'^\t*side\s*$', body, re.M)
        n = len(sides)
        counts[n] += 1
        mats = re.findall(r'"material"\s+"([^"]+)"', body)
        if n < 4:
            bad_face.append((idx, n, mats[:2]))
        # 两条 side 用了完全相同的平面 → 体积不闭合的典型征兆
        planes = re.findall(r'"plane"\s+"([^"]+)"', body)
        if len(planes) != len(set(planes)):
            dup_plane.append((idx, n, len(planes) - len(set(planes)), mats[:1]))
        if mat_filter and any(mat_filter in m for m in mats):
            hit_mat.append((idx, n, sorted(set(mats))[:3]))

    print('面数分布', sorted(counts.items())[:12])
    print(f'面数<4 的 solid：{len(bad_face)}')
    for x in bad_face[:10]:
        print('   ', x)
    print(f'同块内重复平面的 solid：{len(dup_plane)}')
    for x in dup_plane[:10]:
        print('   ', x)
    if mat_filter:
        print(f'含材质 {mat_filter} 的 solid：{len(hit_mat)}')
        for x in hit_mat[:10]:
            print('   ', x)


if __name__ == '__main__':
    main()
