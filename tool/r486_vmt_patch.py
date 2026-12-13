#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r486_vmt_patch.py —— 材质键值补丁器（字节级、可审计、只碰目标块）

为什么需要它：
  R485 核验 Source SDK 的 water.cpp 后确认，海面「远看糊成一片」有一条机制级原因——
  `$cheapwaterstartdistance` / `$cheapwaterenddistance` 默认只有 500 / 1000 单位，
  超过约 1000 单位就降级成「廉价水」（法线、折射、实时反射全部退出）。
  本图海面刷体 7200×7200，S2 机位看的全在 1000 单位外 → 之前调 $normalmap / $reflectamount
  在远海根本没参与。要把这条验证清楚，必须做「一次只改一组键」的 A/B，
  于是有了这个只改键值、不改结构、带字节增量和 SHA 记录的小工具。

边界（先说清，免得误用）：
  1) 只认 VMT/KeyValues 文本，不解析 $ 变量的语义，不校验键是否被引擎 hook；
  2) 只改「第一个名为 Water 的块」（或 --block 指定的块），块外一个字节都不动；
  3) 键已存在 → 就地换值（保留原缩进与引号风格）；不存在 → 插在块尾 `}` 之前；
  4) 默认不写盘，必须显式 --apply；写盘前自动生成 .bak.<时间戳> 备份；
  5) 行尾风格（CRLF / LF）与 BOM 原样保持，禁止把整个文件按文本模式重写。

用法：
  python -X utf8 tool\\r486_vmt_patch.py --vmt <路径> --set '$cheapwaterstartdistance=4000' --apply
  python -X utf8 tool\\r486_vmt_patch.py --vmt <路径> --set a=1 --set b=2 --dry-run
"""
import argparse
import hashlib
import os
import re
import shutil
import sys
from datetime import datetime


def read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def split_lines(text):
    """按行切成「保留各自行尾」的列表，并给出主行尾风格。

    实测本项目 VMT 存在混合行尾（正文 LF，尾部空行 CRLF），
    所以不能按单一分隔符 split，否则整个文件会被切成一行。
    """
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith(('\n', '\r')):
        lines[-1] = lines[-1] + ''  # 末行无行尾，保持原样
    crlf = text.count('\r\n')
    lf = text.count('\n') - crlf
    return lines, ('\r\n' if crlf > lf else '\n')


def strip_eol(line):
    """去掉行尾，返回 (内容, 行尾)。"""
    if line.endswith('\r\n'):
        return line[:-2], '\r\n'
    if line.endswith('\n') or line.endswith('\r'):
        return line[:-1], line[-1]
    return line, ''


def find_block(lines, block_name):
    """找到目标块的行号区间：返回 (块名行, 左花括号行, 右花括号行)；找不到抛异常。"""
    name_re = re.compile(r'^\s*"%s"\s*$' % re.escape(block_name), re.IGNORECASE)
    for i, ln in enumerate(lines):
        body, _eol = strip_eol(ln)
        if name_re.match(body):
            j = i + 1
            while j < len(lines) and strip_eol(lines[j])[0].strip() == '':
                j += 1
            if j >= len(lines) or strip_eol(lines[j])[0].strip() != '{':
                raise ValueError('块 %s 后面没有左花括号（第 %d 行）' % (block_name, i + 1))
            depth = 0
            for k in range(j, len(lines)):
                s = strip_eol(lines[k])[0]
                # 去掉行内注释后再判断花括号，避免注释里的 {} 干扰
                s_nc = re.sub(r'//.*$', '', s)
                depth += s_nc.count('{') - s_nc.count('}')
                if depth == 0:
                    return i, j, k
            raise ValueError('块 %s 的花括号没有闭合' % block_name)
    raise ValueError('找不到块 "%s"' % block_name)


def key_regex(key):
    # 键名里带 $ 与数字，按字面转义；允许值带或不带引号
    return re.compile(r'^(\s*)"%s"\s+(.*)$' % re.escape(key), re.IGNORECASE)


def main():
    ap = argparse.ArgumentParser(description='VMT 键值补丁器（字节级审计）')
    ap.add_argument('--vmt', required=True, help='目标 VMT 路径')
    ap.add_argument('--block', default='Water', help='块名，默认 Water')
    ap.add_argument('--set', action='append', default=[], metavar='KEY=VALUE',
                    help='要设置的键值，可重复；键名建议带 $ 前缀')
    ap.add_argument('--apply', action='store_true', help='真正写盘（默认只预览）')
    ap.add_argument('--dry-run', action='store_true', help='显式预览（与默认行为一致）')
    args = ap.parse_args()

    if not args.set:
        print('E_ARGS 至少要一个 --set KEY=VALUE', file=sys.stderr)
        return 2
    for kv in args.set:
        if '=' not in kv:
            print('E_ARGS 缺少等号：%s' % kv, file=sys.stderr)
            return 2

    path = os.path.abspath(args.vmt)
    raw = read_bytes(path)
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    lines, sep = split_lines(text)
    sha_before = hashlib.sha256(raw).hexdigest()
    size_before = len(raw)

    name_i, lbrace_i, rbrace_i = find_block(lines, args.block)
    print('BLOCK=%s 行 %d..%d（左括号 %d）文件 %d B sha256=%s'
          % (args.block, name_i + 1, rbrace_i + 1, lbrace_i + 1, size_before, sha_before[:16]))

    results = []
    for kv in args.set:
        key, value = kv.split('=', 1)
        key = key.strip()
        value = value.strip()
        quoted = ('"%s"' % value) if not (value.startswith('"') and value.endswith('"')) else value
        rx = key_regex(key)
        hit = None
        for i in range(lbrace_i + 1, rbrace_i):
            body, _eol = strip_eol(lines[i])
            m = rx.match(body)
            if m:
                hit = (i, m, _eol)
                break
        if hit:
            i, m, eol = hit
            old = m.group(2).strip()
            indent = m.group(1)
            lines[i] = '%s"%s"\t\t%s%s' % (indent, key, quoted, eol or sep)
            results.append(('replace', key, old, quoted, i + 1))
        else:
            # 插到右花括号前；保持一层 tab 缩进，与现有键对齐
            new_line = '\t"%s"\t\t%s%s' % (key, quoted, sep)
            lines.insert(rbrace_i, new_line)
            rbrace_i += 1  # 插入后右括号下移，后续插入仍落在块尾
            results.append(('insert', key, None, quoted, rbrace_i))

    for act, key, old, new, ln in results:
        if act == 'replace':
            print('  %-9s %-26s %s -> %s  (第 %d 行)' % (act, key, old, new, ln))
        else:
            print('  %-9s %-26s %s  (第 %d 行)' % (act, key, new, ln))

    new_text = ''.join(lines)
    new_raw = (b'\xef\xbb\xbf' if bom else b'') + new_text.encode('utf-8')
    sha_after = hashlib.sha256(new_raw).hexdigest()
    print('DELTA=%+d B  size %d -> %d  sha256=%s (BOM=%s, EOL=%s)'
          % (len(new_raw) - size_before, size_before, len(new_raw), sha_after[:16], bom,
             'CRLF' if sep == '\r\n' else 'LF'))

    if not args.apply or args.dry_run:
        print('PREVIEW_ONLY 未写盘（加 --apply 生效）')
        return 0

    ts = datetime.now().strftime('%Y%m%d-%H%M%S')
    bak = '%s.bak.%s' % (path, ts)
    shutil.copy2(path, bak)
    with open(path, 'wb') as f:
        f.write(new_raw)
    print('APPLIED backup=%s' % bak)
    return 0


if __name__ == '__main__':
    sys.exit(main())
