# -*- coding: utf-8 -*-
"""R429 一次性补丁：把 build_type_campaign.ps1 里 island c1 的曝光下限 0.70 改成 0.72。
字节级替换，保持文件原有 LF 行尾；改前已备份到 D:\\L4D2_Work\\R429_backup\\。
"""
import io
import os

P = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\build_type_campaign.ps1"

OLD = """    # 【R427 M2-15】island 出生机位过曝（普查 174.1/22.60%）：island 默认下限本就是 0.9，
    # 探针扫档 149.7/20.1% -> min 0.70 得 143.8/8.46%（裁剪降 57.9%）；c2 12.25%、c3 2.07% 不高，保持默认。
    'island' = @{
        1 = @('--tone-min', '0.70')
    }"""

NEW = """    # 【R429 M2-15】island 出生机位过曝（普查 174.1/22.60%）：island 默认下限本就是 0.9。
    # R427 先按 0.70 全量：裁剪达标（7.36%，降 67.4%），但亮度均值 136.5 偏低、同 BSP 四测 130.8–147.7（±8.5）。
    # R428 探针证明 0.72 两帧 141.8/140.6（裁剪 8.00/8.47%），亮度与裁剪同时入带且帧间更稳，故定 0.72。
    # c2 12.25%、c3 2.07% 本就不高，保持默认不加参数。
    'island' = @{
        1 = @('--tone-min', '0.72')
    }"""


def main():
    with open(P, "rb") as f:
        raw = f.read()
    before = len(raw)
    text = raw.decode("utf-8")
    assert "\r\n" not in text, "文件不应含 CRLF"
    old_b = OLD.encode("utf-8")
    assert text.count(OLD) == 1, "旧片段命中数不是 1：%d" % text.count(OLD)
    text = text.replace(OLD, NEW)
    out = text.encode("utf-8")
    with open(P, "wb") as f:
        f.write(out)
    print("BYTES %d -> %d (delta %+d)" % (before, len(out), len(out) - before))
    print("LF", text.count("\n"), "CRLF", text.count("\r\n"))


if __name__ == "__main__":
    main()
