"""R517 光影修复器：把 env_sun 补齐并与 light_environment 完全对齐。

修什么（两类缺陷，审计脚本 r517_light_audit.py 能复现）：
  1) 缺 env_sun  —— maze c1/c2/c3、highrise c3、island c3
  2) env_sun 存在但朝向错 —— highrise c1/c2、metro c1/c2/c3 的 env_sun yaw=200，
     而同图 light_environment 的 yaw=0，天上太阳和地面影子不在一条线上

做法：只改实体段键值，不动任何刷子。
  - 缺的：在实体段末尾追加 env_sun
  - 有的：把 env_sun 的 pitch / angle 改成与 light_environment 同值；
          若旧实体写的是 angles 三值，一并改成单值 angle（Source 的 env_sun 读 angle）

幂等：已经对齐的不再改，重复跑不会叠加实体。
备份：改之前写 .r517bak（同一目录），不覆盖已有备份。

用法：
  py -3 tool\r517_light_fix.py --apply --dir D:\L4D2_Work\_r511\build_final
  py -3 tool\r517_light_fix.py --dry   --dir ...        # 只报要改什么
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

SUN_COLOR = "255 214 166"   # 与 island c1 现成 env_sun 的暖白一致
SUN_SIZE = "16"
SUN_OVERLAY = "48"


def find_blocks(text, classname):
    """返回 [(start, end, kv)]，end 是实体块结束后的位置。"""
    out = []
    for m in re.finditer(r'entity\s*\{', text):
        depth = 0
        i = m.end() - 1
        while i < len(text):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        block = text[m.start():i + 1]
        if re.search(rf'"classname"\s+"{re.escape(classname)}"', block):
            kv = {}
            for k, v in re.findall(r'"([A-Za-z0-9_]+)"\s+"([^"]*)"', block):
                kv.setdefault(k, v)
            out.append((m.start(), i + 1, kv))
    return out


def yaw_of(kv):
    if "angle" in kv:
        try:
            return float(kv["angle"])
        except ValueError:
            pass
    if "angles" in kv:
        parts = kv["angles"].split()
        if len(parts) >= 2:
            return float(parts[1])
    return 0.0


def fix_vmf(path, apply):
    text = path.read_text(encoding="utf-8", errors="replace")
    les = find_blocks(text, "light_environment")
    if not les:
        return path.name, "无 light_environment，跳过", False
    le = les[0][2]
    le_pitch = le.get("pitch", "-30")
    le_yaw = yaw_of(le)
    suns = find_blocks(text, "env_sun")
    actions = []

    if not suns:
        # 追加实体：插在最后一个实体块之后（保持 entity 段在 cordons 之前）
        # id 必须给一个真唯一值：vbsp 对重复/非法 id 会直接判实体段损坏，别指望它自动重排
        ids = [int(x) for x in re.findall(r'"id"\s+"(-?\d+)"', text) if int(x) > 0]
        new_id = (max(ids) + 1) if ids else 1
        block = (
            "\nentity\n{\n"
            f'\t"id" "{new_id}"\n'
            '\t"classname" "env_sun"\n'
            f'\t"pitch" "{le_pitch}"\n'
            f'\t"angle" "{le_yaw:g}"\n'
            f'\t"rendercolor" "{SUN_COLOR}"\n'
            f'\t"size" "{SUN_SIZE}"\n'
            f'\t"overlaysize" "{SUN_OVERLAY}"\n'
            "}\n"
        )
        all_ents = find_blocks(text, "light_environment") + find_blocks(text, "env_fog_controller")
        insert_at = max([e for _, e, _ in find_blocks(text, "env_sun")] or
                        [e for _, e, _ in find_blocks(text, "env_fog_controller")] or
                        [e for _, e, _ in find_blocks(text, "light_environment")] or [0])
        text = text[:insert_at] + block + text[insert_at:]
        actions.append(f"补 env_sun(pitch={le_pitch} angle={le_yaw:g})")
    else:
        s_start, s_end, s_kv = suns[0]
        blk = text[s_start:s_end]
        s_pitch = s_kv.get("pitch", le_pitch)
        s_yaw = yaw_of(s_kv)
        if abs(float(s_pitch) - float(le_pitch)) > 1e-6 or abs(s_yaw - le_yaw) > 1e-6:
            new_blk = blk
            # pitch
            if re.search(r'"pitch"\s+"[^"]*"', new_blk):
                new_blk = re.sub(r'"pitch"\s+"[^"]*"', f'"pitch" "{le_pitch}"', new_blk, count=1)
            else:
                new_blk = new_blk.replace('"classname" "env_sun"',
                                          f'"classname" "env_sun"\n\t"pitch" "{le_pitch}"', 1)
            # angle（同时清掉旧的三值 angles，避免两个键打架）
            new_blk = re.sub(r'\n\t*"angles"\s+"[^"]*"', "", new_blk)
            if re.search(r'"angle"\s+"[^"]*"', new_blk):
                new_blk = re.sub(r'"angle"\s+"[^"]*"', f'"angle" "{le_yaw:g}"', new_blk, count=1)
            else:
                new_blk = new_blk.replace('"classname" "env_sun"',
                                          f'"classname" "env_sun"\n\t"angle" "{le_yaw:g}"', 1)
            text = text[:s_start] + new_blk + text[s_end:]
            actions.append(f"改朝向 pitch {s_pitch}->{le_pitch}、yaw {s_yaw:g}->{le_yaw:g}")
    if not actions:
        return path.name, "已对齐，跳过", False

    if apply:
        bak = path.with_suffix(path.suffix + ".r517bak")
        if not bak.exists():
            shutil.copy2(path, bak)
        path.write_text(text, encoding="utf-8")
    return path.name, "；".join(actions) + ("" if apply else "（预演）"), True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=r"D:\L4D2_Work\_r511\build_final")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    apply = a.apply and not a.dry
    files = sorted(Path(a.dir).rglob("*.vmf"))
    if not files:
        print(f"目录下没有 VMF：{a.dir}")
        return 1
    changed = 0
    for p in files:
        name, action, did = fix_vmf(p, apply)
        mark = "改" if did else "  "
        print(f"{mark} {name:32s} {action}")
        changed += 1 if did else 0
    print(f"\n本轮需要改 {changed} 张（{'已落盘' if apply else '预演未落盘'}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
