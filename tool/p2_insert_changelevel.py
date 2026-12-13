# -*- coding: utf-8 -*-
# P2第1步：在现有 VMF 的每个 checkpoint_landmark(info_landmark) 实体旁，
# 按 coord2map.mjs 新逻辑补发一个类名为 info_changelevel 的实体（同 origin/targetname）。
# 背景：引擎 PostCustomAnalysis 只扫 info_changelevel 的 WorldSpaceAABB 打 SPAWN_CHECKPOINT
# （terrornav.cpp:4857-4862）；旧 info_landmark 不被 analyze 识别。
# 本脚本只做实体插入，不改任何 brush/几何，新 id 取全图最大 id 顺延，避免冲突。
import sys, re, io

src = r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover.vmf"

with io.open(src, "r", encoding="utf-8") as f:
    lines = f.readlines()

# 取全图最大实体 id，顺延分配新 id
max_id = 0
for ln in lines:
    m = re.search(r'"id" "(\d+)"', ln)
    if m:
        max_id = max(max_id, int(m.group(1)))

# 逐块解析 entity{ ... }：以行首 "entity" 起始、下一个平衡 "}" 结束
out = []
i = 0
n = len(lines)
next_new_id = max_id + 1
inserted = []
while i < n:
    out.append(lines[i])
    # 命中一个实体块开头
    if lines[i].strip() == "entity" and i + 1 < n and lines[i + 1].strip() == "{":
        block_start = i
        depth = 0
        j = i + 1
        # 从开括号开始数花括号深度，找到块的收尾 "}"
        while j < n:
            out.append(lines[j])
            s = lines[j].strip()
            if s == "{":
                depth += 1
            elif s == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        block_text = "".join(lines[block_start:j + 1])
        # 仅处理 targetname=checkpoint_landmark 的 info_landmark 块
        if ('"classname" "info_landmark"' in block_text
                and '"targetname" "checkpoint_landmark"' in block_text):
            om = re.search(r'"origin" "([^"]+)"', block_text)
            origin = om.group(1) if om else ""
            new_id = next_new_id
            next_new_id += 1
            # 按 VMF 既有 tab 缩进写 info_changelevel 块，origin 与 landmark 完全一致
            new_block = (
                "entity\n{\n"
                f'\t"id" "{new_id}"\n'
                '\t"classname" "info_changelevel"\n'
                f'\t"origin" "{origin}"\n'
                '\t"targetname" "checkpoint_landmark"\n'
                "\teditor\n"
                "\t{\n"
                '\t\t"color" "0 0 0"\n'
                '\t\t"visgroupshown" "1"\n'
                '\t\t"visgroupautoshown" "1"\n'
                f'\t\t"logicalpos" "[0 {new_id}]"\n'
                "\t}\n"
                "}\n"
            )
            out.append(new_block)
            inserted.append((new_id, origin))
        i = j + 1
        continue
    i += 1

with io.open(src, "w", encoding="utf-8", newline="") as f:
    f.writelines(out)

print("max_id=%d inserted=%d" % (max_id, len(inserted)))
for nid, ori in inserted:
    print("  info_changelevel id=%d origin=%s targetname=checkpoint_landmark" % (nid, ori))
if len(inserted) != 2:
    print("WARN: 预期插入2个（起点屋+救援屋），实际%d，请检查" % len(inserted))
    sys.exit(2)
