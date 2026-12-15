# -*- coding: utf-8 -*-
"""R561：把本轮四条新判据/口径写进 r517_criteria.json（唯一真源）。

写入内容：
  1) 光照判据.数量杠杆_R561   —— 补光灯总数上限 80 → 90 的实测依据与四栏
  2) 光照判据.整组亮度_R561   —— 216 全量 94.88 → 点对点补光 + _lightscaleHDR 的演进
  3) 测量口径.qprobe门净宽_R561 —— qprobe 沿门洞穿透方向量的口径 bug（R561 定因）
  4) 版本记录追加 v1.3

用法: python write_criteria_r561.py <json路径>
"""
import json
import shutil
import sys


def main():
    p = sys.argv[1]
    shutil.copyfile(p, p + '.bak_r561b')
    with open(p, 'r', encoding='utf-8') as fh:
        d = json.load(fh)

    light = d['光照判据']
    light['数量杠杆_R561'] = {
        '_一句话': '补光灯总量不是爆图原因，"单盏亮度 × 离墙距离 × 巷道宽度"才是；上限从 80 放到 90',
        '变更项': '补光灯总数上限',
        '原标准': '≤80 盏（R560，黑区机位最近 K 盏并集，K=6，共 71 盏）',
        '新标准': '≤90 盏；单站 ≤4 盏；单盏亮度 ≤320；判废看实测 any250 ≤25%',
        '依据': {
            '71→79 盏': 'D1 六向只动 +0.20~+1.00（D1 距最近补光点 >800u）',
            '79→83 盏': 'D1 六向 +0.20~+0.60；D2_03 院子由 26.87 抬到 89（关键增量）',
            '反例': 'pin13 的 453 盏是把灯成片撒在 D1 周围才炸（D1_下 230.0 / 34.84%）',
            '单盏上界': 'D3_05 四盏 255 把右向打到 175（过曝 14.6%）→ 降到 170 后回到正常，说明要控单盏不控总数',
        },
        '实测链': {
            'pin20': '39 盏，D1_下 132.5 / 0.00%',
            'pin21': '71 盏，D1_下 132.5 / 0.00%',
            'pin30': '79 盏 + lightscale 1.15，36 张整组 101.78，最暗 38.38',
            'pin32': '83 盏，24 张整组 105.41，最暗 39.23，D3_05右 175/14.6%',
            'pin34': '84 盏（D3_05 与 D2_08 各降亮度、D6_02 加 1 盏低位），待 216 复核',
        },
    }

    light['整组亮度_R561'] = {
        '_一句话': '_ambient 对街道立面几乎无效，真正的全局杠杆是 _lightscaleHDR；点对点补光负责"抬谷底"',
        '216_全量_pin25': '整组 mean 94.88 / 中位 94.64 / 最暗 26.70，单张 <40 三张（D2_03前 26.70、D4_05下 35.80、D6_02下 36.71）',
        '证伪_ambient': 'pin29 把 _ambient 92→118，按坐标配对的 24 张平均只 +2.22（D2_03 六向 +0.00~+0.23），判死',
        '证伪_skylight单变量': 'pin28（引擎线的 skylight 刷）7 张整组 90.60：D3 三向 +35 左右，但 200~300u 宽的 D2 玻璃巷只 +3',
        '有效_lightscaleHDR': '1→1.15：pin30 36 张整组 101.78（判据 [100,160] PASS），D1 六向仍 101~162、过曝 ≤4.84%',
        '有效_点对点补光': 'D2_03 前 26.87→89、D4_05 左 51.21→84、D6_02 上 81.31→94',
        '待办': 'pin34 的 216 全量出来后回填本键的最终数字',
    }

    d.setdefault('测量口径', {})
    d['测量口径']['qprobe门净宽_R561'] = {
        '_一句话': 'qprobe 的门净宽是沿"门洞穿透方向 Y"量的，不是宽度方向 X；40u / 104u 都不是净宽',
        '症状': 'gate geometry.door_clear 报 min=40.0u / 2 门 NOT_MET，但设计线逐面核对：两扇门洞口都是 56.00u',
        '定因': 'qprobe.py 第 403-437 行 rad = radians(yaw-90)，yaw=0 时 right=(0,-1,0) 即 Y 方向；'
                'D1 门的 pos 面落在 trigger_once（TOOLS/TOOLSTRIGGER 不可见触发体）近面 y=-2014.88，'
                'D2 门的 pos 面落在门前一块 z 71..89 的地面片，两者都不是门垛',
        '处置': 'gate 走 .gen.stats.json 的 doorClearWidth 作权威、qprobe 只做交叉校验（gate 原设计如此）；'
                '同时删掉 D1 门口那笔 12u 宽共面砖基带（#580，4 个面与相邻混凝土块重合，z-fighting 配方）',
        '未做': '没有改 qprobe.py 的口径 bug —— 15 张批量前必须修，否则每张图的 door_clear 都不可信',
        '验证': 'pin31/pin34：authority=56.0u / qprobe=56.0u / Δ=0.0u / 3 门',
    }

    # _版本记录 是"记录列表"，不是字典：追加一条即可
    rec = d.get('_版本记录')
    entry = {
        '版本': 'v1.3 · 2026-12-16 R561',
        '变更': '数量杠杆上限 80→90（附四栏）；新增整组亮度链；新增 qprobe 门净宽口径 bug 定因',
        'sources': ['自定'],
        '登记线': 'r561',
        '登记时间': '2026-12-16 01:20:00',
        'conflicts': ['qprobe.door_clear 与 .gen.stats.json doorClearWidth 冲突，已按 gate 原设计取 sidecar 为权威'],
    }
    if isinstance(rec, list):
        rec.append(entry)
    else:
        d['_版本记录'] = [entry]

    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent='\t')
        fh.write('\n')
    print('已写 %s（备份 .bak_r561b）' % p)
    print('顶层键 %d：%s' % (len(d), '、'.join(list(d.keys()))))
    return 0


if __name__ == '__main__':
    sys.exit(main())