# 从 VMF 中删掉指定 classname 的实体，用于崩溃二分测试。
# 用法：python _trim_vmf.py 源.vmf 目标.vmf prop_dynamic [prop_dynamic ...]
import re
import sys

def drop_entities(text, classes):
    out = []
    i = 0
    n = len(text)
    while i < n:
        # 实体在顶层以 entity 换行 { 开始；只匹配行首，避免误伤键值里的 entity 字样。
        m = re.compile(r'(?m)^entity\r?\n\{').search(text, i)
        if not m:
            out.append(text[i:])
            break
        out.append(text[i:m.start()])
        start = m.start()
        brace = text.find('{', m.start())
        depth = 0
        j = brace
        while j < n:
            ch = text[j]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            j += 1
        block = text[start:j]
        cm = re.search(r'"classname"\s+"([^"]*)"', block)
        cls = cm.group(1) if cm else ''
        if cls in classes:
            # 连同后面的换行一起丢掉
            if j < n and text[j] == '\r':
                j += 1
            if j < n and text[j] == '\n':
                j += 1
        else:
            out.append(block)
        i = j
    return ''.join(out)

src, dst = sys.argv[1], sys.argv[2]
classes = set(sys.argv[3:])
text = open(src, encoding='utf-8', errors='ignore').read()
res = drop_entities(text, classes)
open(dst, 'w', encoding='utf-8', newline='').write(res)
print(f'{src} -> {dst}，删除 {classes}；原 {len(text)} 字节，新 {len(res)} 字节')
