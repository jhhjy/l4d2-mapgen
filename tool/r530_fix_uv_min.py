# r530_fix_uv_min.py —— 最小侵入式纹理轴修正：只改与法线平行的轴，其它一律不动
import re, sys, math

SIDE_RE = re.compile(r'(?s)(side\r?\n\t\t\{\r?\n)(.*?)(\r?\n\t\t\})')
PLANE_RE = re.compile(r'"plane"\s+"\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)'
                      r'\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)'
                      r'\s+\(([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)"')
AXIS_RE = re.compile(r'("(u|v)axis"\s+")(.*?)(")')
BODY_RE = re.compile(r'\[([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\]\s*([-\d.eE]+)')

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

def unit(v):
    l=math.sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2])
    if l<1e-9: return (0.0,0.0,1.0)
    return (v[0]/l, v[1]/l, v[2]/l)

def normal_of(p0,p1,p2):
    return unit(cross((p0[0]-p1[0],p0[1]-p1[1],p0[2]-p1[2]), (p2[0]-p1[0],p2[1]-p1[1],p2[2]-p1[2])))

def basis(n):
    ref=(0.0,1.0,0.0) if abs(n[2])>0.9 else (0.0,0.0,1.0)
    u=unit(cross(ref,n))
    v=unit(cross(n,u))
    return u,v

def num(x):
    s='%.6f'%x
    return s

def main(src,dst):
    text=open(src,'r',encoding='utf-8',errors='replace').read()
    stat={'side':0,'fixed_u':0,'fixed_v':0,'skip':0}
    def do(m):
        stat['side']+=1
        head,body,tail=m.group(1),m.group(2),m.group(3)
        pm=PLANE_RE.search(body)
        if not pm:
            stat['skip']+=1
            return m.group(0)
        pts=[tuple(float(pm.group(i+k)) for k in (0,1,2)) for i in (1,4,7)]
        n=normal_of(pts[0],pts[1],pts[2])
        u,v=basis(n)
        for key,vec,label in (('u',u,'fixed_u'),('v',v,'fixed_v')):
            am=AXIS_RE.search(body)
        # 分别处理 u / v
        for key,vec,label in (('u',u,'fixed_u'),('v',v,'fixed_v')):
            am=re.search(r'("%saxis"\s+")(.*?)(")'%key, body)
            if not am: continue
            bm=BODY_RE.search(am.group(2))
            if not bm: continue
            old=(float(bm.group(1)),float(bm.group(2)),float(bm.group(3)))
            o=unit(old)
            if abs(o[0]*n[0]+o[1]*n[1]+o[2]*n[2])<0.9:
                continue
            scale=bm.group(5)
            new='[%s %s %s 0] %s'%(num(vec[0]),num(vec[1]),num(vec[2]),scale)
            body=body[:am.start(2)]+new+body[am.end(2):]
            stat[label]+=1
        return head+body+tail
    out=SIDE_RE.sub(do,text)
    open(dst,'w',encoding='utf-8').write(out)
    print('sides=%d fixed_u=%d fixed_v=%d skip=%d'%(stat['side'],stat['fixed_u'],stat['fixed_v'],stat['skip']))

if __name__=='__main__':
    main(sys.argv[1],sys.argv[2])
