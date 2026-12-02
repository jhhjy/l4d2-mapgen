import re,os
root=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
for dirpath,_,files in os.walk(root):
    for fn in files:
        if fn.lower().endswith('.dll'):
            fp=os.path.join(dirpath,fn)
            try:
                b=open(fp,'rb').read()
            except Exception:
                continue
            if b'sb_add' in b.lower() or b'sb_all_bot_game' in b.lower():
                print(fp)
                for s in re.findall(rb'[\x20-\x7e]{4,}',b):
                    t=s.decode('ascii','ignore')
                    if 'sb_add' in t.lower() or 'sb_all_bot_game' in t.lower():
                        print(' ',t)
