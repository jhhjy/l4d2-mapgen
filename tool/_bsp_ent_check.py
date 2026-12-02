# -*- coding: utf-8 -*-
# 用途：读 BSP 的 LUMP_ENTITIES（lump 0），确认编译后 info_player_start / info_survivor_position
#      仍在，并打印它们的 origin，验证 vbsp 没有把出生实体丢掉。
# BSP 头格式：int version; lump_t lumps[64]; 每个 lump_t = int fileofs; int filelen; int version; char fourCC[4]

import struct

BSP = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp"
LUMP_ENTITIES = 0


def main():
    with open(BSP, 'rb') as f:
        data = f.read()

    # L4D2 的 BSP 头：char ident[4]("VBSP") + int version + int mapRevision，共 12 字节，
    # lump 表从 offset 12 开始（少了 mapRevision 就会读到 ofs=0 这种假值）
    ident = data[0:4].decode('ascii', 'replace')
    version = struct.unpack_from('<i', data, 4)[0]
    revision = struct.unpack_from('<i', data, 8)[0]
    fileofs, filelen = struct.unpack_from('<ii', data, 12 + LUMP_ENTITIES * 16)
    print('BSP %d B  ident=%s  version=%d  revision=%d  entities lump: ofs=%d len=%d' % (
        len(data), ident, version, revision, fileofs, filelen))

    if filelen <= 0 or fileofs <= 0:
        print('entities lump 为空，异常')
        return

    text = data[fileofs:fileofs + filelen].decode('utf-8', 'replace')
    lines = text.splitlines()
    print('实体文本 %d 行' % len(lines))

    targets = ('info_player_start', 'info_survivor_position', 'info_director', 'info_landmark')
    print('\n--- 出生/导演/地标实体（原文配对）---')
    cls = None
    origin = None
    angles = None
    for ln in lines:
        s = ln.strip()
        if s.startswith('"classname"'):
            cls = s.split('"')[3] if len(s.split('"')) > 3 else None
            origin = None
            angles = None
        elif s.startswith('"origin"'):
            origin = s.split('"')[3] if len(s.split('"')) > 3 else None
        elif s.startswith('"angles"'):
            angles = s.split('"')[3] if len(s.split('"')) > 3 else None
        elif s == '}' and cls is not None:
            if cls in targets:
                print('  %-24s origin=%-28s angles=%s' % (cls, origin, angles))
            cls = None

    print('\n--- 计数 ---')
    for t in targets:
        n = text.count('"%s"' % t)
        print('  %-24s %d' % (t, n))

    print('\n--- setpos / maze_spawn_probe 相关 ---')
    for ln in lines:
        if 'maze_spawn_probe' in ln or 'setpos' in ln:
            # 用 repr 打，才能看见 0x1B 分隔符的真实位置，不被终端吃掉字符
            print('  ' + repr(ln.strip())[:160])

    print('\n--- info_player_start 完整实体块（原文）---')
    idx = text.find('"info_player_start"')
    if idx >= 0:
        start = text.rfind('{', 0, idx)
        depth = 0
        i = start
        while i < len(text):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        block = text[start:i + 1]
        for ln in block.splitlines():
            print('  ' + ln.rstrip())
    else:
        print('  没找到')


if __name__ == '__main__':
    main()
