# =============================================================================
# r508_vmf_bisect.py —— 对 metro c2 的 VMF 做实体级二分，定位触发 vbsp 崩溃的实体
#
# 做法：把 VMF 顶层 entity 块切开，保留 worldspawn + 指定子集，写成临时 VMF 交给 vbsp，
#       以「退出码是否 -1073741819 / 日志是否出现 unbounded volume」作为判定位。
# 用法：py -3 tool\r508_vmf_bisect.py <x.vmf> [--work D:\L4D2_Work\_r508\bisect]
# =============================================================================
import os
import re
import shutil
import subprocess
import sys

GAME = r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
VBSP = os.path.join(GAME, 'bin', 'vbsp.exe')
CRASH = -1073741819


def split_vmf(txt):
    """返回 (head, [entity_block_text])。entity 块按顶层大括号配对切。"""
    blocks = []
    pos = 0
    while True:
        m = re.search(r'^entity\s*$', txt[pos:], re.M)
        if not m:
            break
        start = pos + m.start()
        open_at = txt.find('{', start)
        depth, i = 1, open_at + 1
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
        blocks.append(txt[start:i])
        pos = i
    head = txt[:txt.find(blocks[0])] if blocks else txt
    tail = txt[pos:]
    return head, blocks, tail


def classify(block):
    m = re.search(r'"classname"\s+"([^"]+)"', block)
    return m.group(1) if m else '?'


def run(vmf_text, work, tag):
    """写临时 VMF 并跑 vbsp，返回 (是否崩溃, 是否出现 unbounded, 输出尾部)"""
    os.makedirs(work, exist_ok=True)
    p = os.path.join(work, f'{tag}.vmf')
    open(p, 'w', encoding='utf8').write(vmf_text)
    for ext in ('.bsp', '.prt', '.log'):
        q = os.path.join(work, tag + ext)
        if os.path.exists(q):
            os.remove(q)
    r = subprocess.run([VBSP, '-game', os.path.join(GAME, 'left4dead2'), p],
                       capture_output=True, text=True, errors='replace')
    out = (r.stdout or '') + (r.stderr or '')
    # Windows 上 Python 的 returncode 是无符号 32 位，崩溃码要按 0xC0000005 判定
    crashed = r.returncode in (CRASH, CRASH + 2 ** 32)
    return (crashed,
            'unbounded volume' in out,
            out.strip().splitlines()[-3:])


def build(head, blocks, tail, keep_idx):
    parts = [head]
    for i in keep_idx:
        parts.append(blocks[i])
    parts.append(tail)
    return '\n'.join(parts)


def main():
    path = sys.argv[1]
    work = sys.argv[sys.argv.index('--work') + 1] if '--work' in sys.argv else r'D:\L4D2_Work\_r508\bisect'
    txt = open(path, encoding='utf8', errors='replace').read()
    head, blocks, tail = split_vmf(txt)
    kinds = [classify(b) for b in blocks]
    print(f'实体块 {len(blocks)} 个；worldspawn 下标 {[i for i, k in enumerate(kinds) if k == "worldspawn"]}')

    ws = [i for i, k in enumerate(kinds) if k == 'worldspawn']
    others = [i for i in range(len(blocks)) if i not in ws]

    # 第一枪：只留 worldspawn
    c, u, tailout = run(build(head, blocks, tail, ws), work, 'only_world')
    print(f'[only_world] crash={c} unbounded={u}')
    for line in tailout:
        print('     ', line)
    if not c:
        print('结论：worldspawn 的刷体不是元凶，继续二分实体子集')
        lo, hi = 0, len(others)
        cur = others
        # 先整体确认一次
        c_all, u_all, _ = run(build(head, blocks, tail, range(len(blocks))), work, 'all_entities')
        print(f'[all_entities] crash={c_all} unbounded={u_all}')
        if not c_all:
            print('注意：去掉 head/tail 拼回后不再崩溃，说明问题在 head 或 tail 段（worldspawn 之外的结构）')
            return
        # 逐半剔除
        idxs = list(others)
        while len(idxs) > 1:
            mid = len(idxs) // 2
            a, b = idxs[:mid], idxs[mid:]
            ca, ua, _ = run(build(head, blocks, tail, ws + a), work, 'half_a')
            print(f'  剔除后半 {len(b)} 个 → crash={ca} unbounded={ua}')
            if ca:
                idxs = a
            else:
                cb, ub, _ = run(build(head, blocks, tail, ws + b), work, 'half_b')
                print(f'  剔除前半 {len(a)} 个 → crash={cb} unbounded={ub}')
                if cb:
                    idxs = b
                else:
                    print('  两侧都不再崩溃：需要两个以上实体共同作用，停止二分')
                    return
        i = idxs[0]
        print(f'嫌疑实体：下标 {i} classname={kinds[i]}')
        print(blocks[i][:600])


if __name__ == '__main__':
    main()

