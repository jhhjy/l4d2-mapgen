# [DSH-AUDIT-20261118]
# 用途：从 fgd 里抽出合法的 weapon_* 实体名，和 make_maze_alone.py 里实际用到的做对比，
#   列出"用了但 fgd 里没有"的武器名。这类名字会被 vbsp 静默忽略或报 missing class，
#   是"武器生成点凭空消失"的常见原因。
# 说明：L9-10 的 extra 白名单是手工补的（游戏里存在但 fgd 未列出），改名单要谨慎。
import io, re, sys, collections

f = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\make_maze_alone.py'
fgd = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\left4dead2.fgd'

src = io.open(f, encoding='utf-8').read()
ok = set(re.findall(r'=\s*(weapon_[a-z0-9_]+)\s*:', io.open(fgd, encoding='utf-8').read()))
# 游戏里存在但 FGD 未列出的（官方地图常用），手工白名单
extra = {'weapon_item_spawn', 'weapon_spawn', 'weapon_upgradepack_incendiary_spawn',
         'weapon_upgradepack_explosive_spawn', 'weapon_pipe_bomb_spawn'}
ok |= extra

used = collections.Counter(re.findall(r'"(weapon_[a-z0-9_]+)"', src))
bad = {k: v for k, v in used.items() if k not in ok}
print('distinct=%d  total=%d' % (len(used), sum(used.values())))
print('--- bad ---')
if bad:
    for k, v in sorted(bad.items()):
        print('  %-34s x%d' % (k, v))
else:
    print('  none')
print('--- all used ---')
for k, v in sorted(used.items()):
    print('  %-34s x%d' % (k, v), '*' if k not in ok else '')
