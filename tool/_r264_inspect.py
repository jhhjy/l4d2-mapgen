# -*- coding: utf-8 -*-
from pathlib import Path
from srctools.bsp import BSP
import io, struct, zipfile
p=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c2.bsp")
b=BSP(p)
print("BYTES",p.stat().st_size,"ENTS",len(b.ents.entities),"PROPS",len(b.props))
print("LIGHT",[ (e.get("targetname"),e.get("origin"),e.get("_light"),e.get("_distance")) for e in b.ents.entities if e.get("targetname")=="R260_SERVICE_LIGHT"])
raw=p.read_bytes(); off,length,ver,four=struct.unpack_from("<iiii",raw,12+40*16); z=zipfile.ZipFile(io.BytesIO(raw[off:off+length])); print("PAK",length,z.namelist())
