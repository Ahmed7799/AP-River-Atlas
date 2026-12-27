import geopandas as gpd,pandas as pd,numpy as np,json,re
from shapely.ops import linemerge,unary_union
from shapely.geometry import Point
from shapely.strtree import STRtree
r=gpd.read_file('/home/claude/data/wris_rivers_ap.gpkg').reset_index(drop=True)
r['name']=r.rivname.fillna('').str.strip().str.replace(r'\s+',' ',regex=True)
def parts(g):
    m=linemerge(g) if g.geom_type.startswith('Multi') else g
    return list(getattr(m,'geoms',[m]))
P=[parts(g) for g in r.geometry]
def ends(ps):
    from collections import Counter
    c=Counter(); 
    for q in ps:
        c[q.coords[0][:2]]+=1; c[q.coords[-1][:2]]+=1
    return [k for k,v in c.items() if v==1]
E=[ends(p) for p in P]
main=[max(p,key=lambda q:q.length) for p in P]
T=STRtree(list(r.geometry)); TOL=0.004
def touch(i,pt):
    p=Point(pt); out=[]
    for j in T.query(p.buffer(TOL)):
        if j==i or r.geometry[j].distance(p)>TOL: continue
        # position of pt on j: near start, near end or interior
        ds=Point(main[j].coords[0]).distance(p); de=Point(main[j].coords[-1]).distance(p)
        out.append((int(j),'start' if ds<TOL*1.5 else 'end' if de<TOL*1.5 else 'mid'))
    return out
rows=[]
for i in range(len(r)):
    s,e=main[i].coords[0][:2],main[i].coords[-1][:2]
    # if multipart use the degree-1 end nearest digitised start / end
    if len(P[i])>1 and E[i]:
        s=min(E[i],key=lambda k:Point(k).distance(Point(s))); e=min(E[i],key=lambda k:Point(k).distance(Point(e)))
    rows.append((s,e,touch(i,s),touch(i,e)))
r['s']=[x[0] for x in rows]; r['e']=[x[1] for x in rows]; ts=[x[2] for x in rows]; te=[x[3] for x in rows]
par=[None]*len(r); rev=[False]*len(r); note=['']*len(r)
L=r.geometry.length.values
def pick(t,i):
    m=[j for j,k in t if k=='mid']; st=[j for j,k in t if k=='start']
    if m: return max(m,key=lambda j:L[j])
    if st: return max(st,key=lambda j:L[j])
    en=[j for j,k in t if k=='end' and L[j]>L[i]]   # joins where a longer one also ends (rev-digitised or node)
    return max(en,key=lambda j:L[j]) if en else None
for i in range(len(r)):
    a,b=pick(te[i],i),pick(ts[i],i)
    if a is not None: par[i]=a; note[i]='both' if b is not None else ''
    elif b is not None: par[i]=b; rev[i]=True
r['par']=par; r['rev']=rev; r['note']=note
# cycles
def root(i):
    seen=[]
    while par[i] is not None and i not in seen: seen.append(i); i=par[i]
    return i,(par[i] is not None)
R=[root(i) for i in range(len(r))]
r['root']=[x[0] for x in R]; r['cyc']=[x[1] for x in R]
r['km']=gpd.GeoSeries(r.geometry,crs=4326).to_crs(7755).length/1000
import pickle; pickle.dump(r,open('/home/claude/data/net.pkl','wb'))
print('cycles',r.cyc.sum(),'rev',r.rev.sum(),'both',(r.note=='both').sum(),'roots',(r.par.isna()).sum())
for i in r[r.par.isna()].sort_values('km',ascending=False).index: 
    n=(r.root==i).sum(); print(i,r.name[i] if False else r.loc[i,'name'],round(r.km[i]),'sys',n,'end',tuple(round(c,2) for c in r.e[i]),r.sub_basin[i])
print('cyc:',[(i,r.loc[i,'name'],r.loc[r.par[i],'name'] if par[i] is not None else None) for i in r[r.cyc].index][:40])
