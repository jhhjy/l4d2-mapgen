# -*- coding: utf-8 -*-
"""R424：给 build_type_campaign.ps1 的 wheat 分支加 --tone-min 0.75（字节级替换，保持纯 LF）。"""
OLD = "          '--preset', 'dusk', '--weather', 'clear')"
NEW = ("          '--preset', 'dusk', '--weather', 'clear', '--tone-min', '0.75')"
       "  # 【R424 M2-15】麦田出生室内瓷砖与落日受光墙过曝：曝光下限 1.0→0.75"
       "（探针实测 174.3/29.8% → 156.7/8.6%）")

P = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\build_type_campaign.ps1'


def main() -> None:
    with open(P, 'rb') as f:
        raw = f.read()
    assert b'\r\n' not in raw, '必须是纯 LF'
    text = raw.decode('utf-8')
    assert text.count(OLD) == 1, text.count(OLD)
    text = text.replace(OLD, NEW)
    with open(P, 'wb') as f:
        f.write(text.encode('utf-8'))
    print('bytes', len(text.encode('utf-8')))


if __name__ == '__main__':
    main()
