import re,os
root=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
for dirpath,_,files in os.walk(root):
    for fn in files:
        if fn.lower().endswith('.dll'):
            fp=os.path.join(dirpath,fn)
            try: b=open(fp,'rb').read()
            except Exception: continue
            for s in re.findall(rb'[\x20-\x7e]{4,}',b):
                t=s.decode('ascii','ignore')
                if 'SendToConsole' in t or 'Script_Send' in t or 'ClientCommand' in t or 'Script_Client' in t:
                    print(fp, '|', t)
