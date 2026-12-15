# -*- coding: utf-8 -*-
"""R561b：补两条口径与一条反例进 r517_criteria.json。

新增：
  测量口径.截图亮度_R561    —— mean 用三通道等权、过曝用"三通道同时≥250"；gate 旧算法作废
  光照判据.过度补光反例_R561 —— D3_05 四盏 170 把 107.42 抬到 185 / 过曝 7.45%，灯被整块撤掉
用法: python write_criteria_r561b.py <json路径>
"""
import json
import shutil
import sys


def main():
    p = sys.argv[1]
    shutil.copyfile(p, p + '.bak_r561c')
    with open(p, 'r', encoding='utf-8') as fh:
        d = json.load(fh)

    d.setdefault('测量口径', {})
    d['测量口径']['截图亮度_R561'] = {
        '_一句话': '截图亮度只有一个口径：mean=三通道等权均值，过曝=三通道同时≥250 的像素占比',
        '统一后': 'gate.ps1 调 tool\\lightprobe\\shot_score.py（numpy，递归子目录），与 eval216/score_all 完全一致',
        '作废的旧实现': 'gate 原用 System.Drawing 逐像素 GetPixel + Rec.709 加权亮度 + 每 8 像素抽样',
        '偏差证据': '同一张 pin34_shot_D6_d：旧算法 mean=40.3（PASS）／新算法 39.67（FAIL），差 0.6 正好跨过 40 这条线',
        '为什么取等权': '历史 216 基线（pin25 94.88、pin30 101.78、pin32 105.41）全部按等权算出，换权重等于让旧基线失去可比性',
        '影响面': 'overexp 同样被修正：pin34 D3_05 右 旧 21.11% → 新 7.45%（旧算法把 Rec.709 高亮像素也算成过曝）',
    }

    light = d['光照判据']
    light['过度补光反例_R561'] = {
        '_一句话': '只给"真黑且没自发光"的机位补光；已经有自发光玻璃的巷子再加灯，是花钱买白墙',
        '反例': 'D3_05 那条玻璃巷，pin27 无补光时右向已有 107.42；pin32 加 4 盏 255 → 175 / 14.6%；'
                'pin34 降到 170 → 185 / 7.45%（灯与自发光玻璃叠加，亮度不降反升）',
        '处置': 'pin37 把 D3_05 四盏整块删掉，回到无补光状态（预期 ~107），灯数 243→239',
        '对照（正确用法）': 'D2_03 前 26.87→89、D4_05 左 51→84、D6_02 上 81→94 —— 这些机位原来确实黑，'
                            '且看的是混凝土/柏油不是自发光玻璃',
        '纪律': '补光前先问两句：这块面自己会不会发光？灯打在墙上的距离是不是小于巷宽的 1/2？',
    }

    rec = d.get('_版本记录')
    entry = {
        '版本': 'v1.4 · 2026-12-16 R561b',
        '变更': '截图亮度口径统一（gate 改调 shot_score.py）；新增过度补光反例；nav 通道与 PS5.1 坑记档',
        'sources': ['自定'],
        '登记线': 'r561b',
        '登记时间': '2026-12-16 02:45:00',
        'conflicts': ['gate 旧截图口径与 eval216 冲突，已统一到 eval216 口径'],
    }
    if isinstance(rec, list):
        rec.append(entry)
    else:
        d['_版本记录'] = [entry]

    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent='\t')
        fh.write('\n')
    print('已写 %s（备份 .bak_r561c），顶层键 %d' % (p, len(d)))
    return 0


if __name__ == '__main__':
    sys.exit(main())