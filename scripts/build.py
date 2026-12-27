import json,re,pickle,sys,math
import geopandas as gpd,pandas as pd,numpy as np,networkx as nx
from collections import defaultdict,Counter
from shapely.geometry import Point,LineString,MultiLineString,box,mapping
from shapely.ops import linemerge,unary_union,substring,polygonize
from shapely.strtree import STRtree
sys.path.insert(0,'/home/claude/src'); from facts import *
import warnings; warnings.filterwarnings('ignore')
RAW='/home/claude/raw/'; D='/home/claude/data/'; OUT='/home/claude/atlas/data/'
SOURCES['GEN']=('General reference knowledge used in some one-line notes','','-','Medium','Not individually cited. Quiz questions do not use these notes.')
UTM=7755
def km(g): return gpd.GeoSeries([g],crs=4326).to_crs(UTM).length.iloc[0]/1000
def kms(gs): return (gpd.GeoSeries(gs,crs=4326).to_crs(UTM).length/1000).round(1).tolist()
# ---------- districts
dd=gpd.read_file(D+'districts_raw.geojson'); short={'Dr. B.R. Ambedkar Konaseema':'Konaseema','Sri Potti Sriramulu Nellore':'Nellore','Krishna district':'Krishna'}
dd['full']=dd.name.replace({'Krishna district':'Krishna'}); dd['name']=dd.name.replace(short); dd=dd.sort_values('name').reset_index(drop=True); assert set(dd.name)==set(HQ)
AP=dd.union_all(); APb=AP.buffer(0.06); did={n:i for i,n in enumerate(dd.name)}
Dg=list(dd.geometry); DT=STRtree(Dg)
nb=gpd.read_file(D+'districts_raw.geojson')
# ---------- network with corrections
r=pickle.load(open(D+'net.pkl','rb')); N=len(r)
par=[None if pd.isna(x) else int(x) for x in r.par]; rev=list(r.rev); L=r.km.values
def find(name,near=None):
    c=r[r['name']==name]
    if near is not None: return min(c.index,key=lambda i:min(math.dist(r.s[i],near),math.dist(r.e[i],near)) - (0))
    return int(c.km.idxmax())
def P0(n,near=None): return find(n,near)
i_=lambda n,near=None:int(find(n,near))
for n in ['Palar','Gundlakamma','Ponnaiyar']: par[i_(n)]=None
rev[i_('Palar')]=False; rev[i_('Gundlakamma')]=True; rev[i_('Ponnaiyar')]=True
par[i_('Nallamada Vagu')]=None; rev[i_('Nallamada Vagu')]=False
par[i_('Vogaru Vagu')]=i_('Nallamada Vagu')
par[i_('Romperu R')]=None; rev[i_('Romperu R')]=False
par[i_('Ramperu Drain')]=None; rev[i_('Ramperu Drain')]=False
par[i_('Kunderu Drain')]=None; rev[i_('Kunderu Drain')]=False
par[i_('Uppeteru R_Bundala Kavla')]=None; rev[i_('Uppeteru R_Bundala Kavla')]=False
par[i_('Hindri')]=i_('Tungabhadra')
par[i_('Jayamangali')]=i_('Pennar'); 
par[i_('Yerra Kalava')]=i_('Errakalva'); par[i_('Errakalva')]=i_('Enamadurru Drain'); par[i_('Baineru Vagu')]=i_('Errakalva')
par[i_('Korttalaiyar')]=None
rev[i_('Bendi Gedda')]=True; rev[i_('Tullabhanga Drain')]=True
par[i_('Kaundinya')]=i_('Palar'); par[i_('Ponnai')]=i_('Palar')
# join the two WRIS halves of the Yerrakalva through the short Baineru link
def _j():
    a,b,l=i_('Yerra Kalava'),i_('Errakalva'),i_('Baineru Vagu')
    g=linemerge(r.geometry[l]); g=max(getattr(g,'geoms',[g]),key=lambda q:q.length)
    s0,s1=g.project(Point(r.e[a])),g.project(Point(r.s[b])); lk=substring(g,min(s0,s1),max(s0,s1))
    u=unary_union([r.geometry[a],lk,r.geometry[b]]); r.at[a,'geometry']=u if u.geom_type.startswith('Multi') else MultiLineString([u]); r.at[a,'e']=r.e[b]
    for k in range(N):
        if par[k]==b: par[k]=a
    par[a]=i_('Enamadurru Drain'); par[b]=None; return b
DROP=_j(); L=r.km.values.copy(); L[i_('Yerra Kalava')]=105
# break remaining cycles
for i in range(N):
    seen=[];j=i
    while j is not None and j not in seen: seen.append(j); j=par[j]
    if j is not None: 
        k=max(seen,key=lambda q:L[q]); par[k]=None
def parts(g):
    m=linemerge(g) if g.geom_type.startswith('Multi') else g
    return list(getattr(m,'geoms',[m]))
geo=list(r.geometry)
# inland roots: snap to nearest river within 2.5 km
T=STRtree(geo)
B=gpd.read_file(RAW+'WRIS_Basin/WRIS_Basin.geojsonl'); land=B.buffer(0).buffer(0.01).union_all().buffer(-0.01); coast=land.boundary.intersection(box(79.5,11,86,20))
snapped=[]
for i in range(N):
    if par[i] is None and L[i]<90 and geo[i].intersects(AP):
        es=[Point(r.e[i]),Point(r.s[i])]
        if min(e.distance(coast) for e in es)<0.045: continue
        best=None
        for k,e in enumerate(es):
            for j in T.query(e.buffer(0.03)):
                if j!=i and L[j]>L[i]*0.5:
                    d=geo[j].distance(e)
                    if d<0.03 and (best is None or d<best[0]): best=(d,int(j),k)
        if best:
            j=best[1];q=j;ok=True
            while q is not None:
                if q==i: ok=False;break
                q=par[q]
            if ok: par[i]=j; rev[i]=bool(best[2]); snapped.append((r['name'][i],r['name'][j],round(best[0]*110,2)))
print('snapped',snapped)
# ---------- main path for each river
END={'Godavari':(82.26,16.71),'Krishna':(80.89,15.71)}
def mainpath(i):
    ps=parts(geo[i])
    if len(ps)==1: g=ps[0]
    else:
        G=nx.Graph(); 
        for k,p in enumerate(ps):
            a,b=p.coords[0][:2],p.coords[-1][:2]; 
            if G.has_edge(a,b) and G[a][b]['w']<=p.length: continue
            G.add_edge(a,b,w=p.length,k=k)
        nd=list(G.nodes)
        for a in nd:
            for b in nd:
                if a<b and not G.has_edge(a,b) and math.dist(a,b)<0.13: G.add_edge(a,b,w=math.dist(a,b)*1.5,k=None)
        s=min(nd,key=lambda n:math.dist(n,ps[max(range(len(ps)),key=lambda k:ps[k].length)].coords[0][:2])); 
        comp=[n for n in nd if nx.has_path(G,s,n)]
        t=END.get(r['name'][i]); 
        if t: e=min(comp,key=lambda n:math.dist(n,t))
        else:
            dist=nx.single_source_dijkstra_path_length(G,s,weight='w'); e=max(comp,key=lambda n:dist[n])
        path=nx.dijkstra_path(G,s,e,weight='w'); cs=[]
        for a,b in zip(path,path[1:]):
            k=G[a][b]['k']
            if k is None: c=[a,b]
            else: c=[x[:2] for x in ps[k].coords]; c=c if c[0]==a else c[::-1]
            cs+=c if not cs else c[1:]
        g=LineString(cs)
    g=LineString([c[:2] for c in g.coords]); return LineString(g.coords[::-1]) if rev[i] else g
MP=[mainpath(i) for i in range(N)]
# fix orientation using the junction: mouth must be the end nearer to the parent
for i in range(N):
    if par[i] is not None:
        a=Point(MP[i].coords[0]).distance(geo[par[i]]); b=Point(MP[i].coords[-1]).distance(geo[par[i]])
        if a<0.004 and b>0.02: MP[i]=LineString(MP[i].coords[::-1])
for i in range(N):
    if par[i] is None:
        a,b=Point(MP[i].coords[0]).distance(coast),Point(MP[i].coords[-1]).distance(coast)
        if a<b and min(a,b)<0.3: MP[i]=LineString(MP[i].coords[::-1]); rev[i]=not rev[i]
def bank(i):
    p=par[i]
    if p is None: return None,0
    q=MP[p]; me=MP[i]; v=0;n=0
    if q.distance(Point(me.coords[-1]))>0.05: # joins a side branch of the parent
        cand=[LineString([c[:2] for c in x.coords]) for x in parts(geo[p])]; q=min(cand,key=lambda x:x.distance(Point(me.coords[-1])))
        if rev[p]: q=LineString(q.coords[::-1])
    for k in (.012,.025,.04,.06,.08):
        if k>me.length: break
        u=me.interpolate(me.length-k); pr=q.project(u); a=q.interpolate(max(0,pr-.012)); b=q.interpolate(min(q.length,pr+.012)); c=q.interpolate(pr)
        v+=np.sign((b.x-a.x)*(u.y-c.y)-(b.y-a.y)*(u.x-c.x)); n+=1
    return ('L' if v>0 else 'R' if v<0 else None),abs(v)/max(n,1)
# ---------- featured
F={}
for name,near,disp,ali,bno,fc in R:
    i=i_(name,near); assert i not in F,(name,disp); F[i]=dict(disp=disp,ali=ali,b=bno,**fc)
def clean(n):
    n=re.sub(r'_.*','',n); n=re.sub(r'\bR$|\bRvier$','',n).strip(); n=re.sub(r' N$',' Nala',n); return n.strip() or 'Unnamed stream'
# keep: intersects AP
keep=[i for i in range(N) if (geo[i].intersects(AP) and geo[i].intersection(AP).length>0.012) or i in F]; keep=[i for i in keep if i!=DROP]
# basin anchor
anchor={i:v['b'] for i,v in F.items()}
SB={'Godavari Lower':20,'Krishna Lower':25,'Krishna Middle':25,'Tungabhadra Lower':25,'Pennar Lower':34,'Pennar Upper':34}
extra={'Baineru Vagu':21,'Mehadri Gedda':12,'Pillaperu Vagu':31,'Ramperu Drain':26,'Kunderu Drain':26,'Bikkvolu Drain':19,'Eleru R':19}
for k,v in extra.items(): anchor[i_(k)]=v
def basin(i):
    j=i
    while j is not None:
        if j in anchor: return anchor[j]
        k=j; j=par[j]
    sb=r.sub_basin[k]
    if isinstance(sb,str) and sb in SB: return SB[sb]
    return 0
BAS={i:basin(i) for i in range(N)}
# ---------- watersheds -> basins
W=gpd.read_file(RAW+'WRIS_Watershed/WRIS_Watershed.geojsonl',bbox=AP.buffer(1.2).bounds); W.geometry=W.buffer(0)
bc=dict(zip(W.sbcode,W.bacode)); 
big={'Godavari':20,'Krishna':25,'Pennar':34}
Bn={b.bacode:str(b.ba_name) for b in B.itertuples()}; print({k:v for k,v in Bn.items() if v in big or 'East' in v})
wb=[]
Rt=STRtree(MP)
for w in W.itertuples():
    nm=Bn.get(w.bacode,'')
    if nm in big: wb.append(big[nm]); continue
    c=Counter()
    for j in Rt.query(w.geometry):
        if BAS[j]: c[BAS[j]]+=MP[j].intersection(w.geometry).length
    wb.append(c.most_common(1)[0][0] if c else -1)
W['b']=wb
W['km2']=W.to_crs(UTM).area/1e6
for i in W[W.b==-1].index:
    c=W.geometry[i].centroid; near=W[(W.b>0)&(~W.b.isin([20,25,34]))]; 
    if len(near) and near.distance(c).min()<0.2: W.loc[i,'b']=near.distance(c).idxmin() and near.b[near.distance(c).idxmin()]
bpoly=[]
for b,x in W[W.b>0].groupby('b'):
    g=x.union_all().buffer(0.001).buffer(-0.001); a=g.intersection(AP); bpoly.append(dict(b=int(b),area_ap=round(gpd.GeoSeries([a],crs=4326).to_crs(UTM).area.iloc[0]/1e6),area_seen=round(x.km2.sum()),geometry=a))
BP=gpd.GeoDataFrame(bpoly,crs=4326); print(BP.drop(columns='geometry').to_string())
MED={5,6,14,27,35,39,40}|{int(b.b) for b in BP.itertuples() if b.b not in(20,25,34) and b.area_seen>=2000}
def bcls(b): return 'Major' if b in(20,25,34) else 'Medium' if b in MED else 'Minor'
inferred=set()
WT=STRtree(list(W.geometry)); WB=W.b.tolist(); WG=list(W.geometry)
for i in keep:
    if BAS[i]==0:
        c=Counter()
        for k in WT.query(MP[i]):
            if WB[k]>0: c[WB[k]]+=MP[i].intersection(WG[k]).length
        if c: BAS[i]=c.most_common(1)[0][0]; inferred.add(i)
# ---------- towns
L_=lambda f:json.loads(json.load(open(RAW+f))['rawHtml'])['elements']
fixn={'Nandyala':'Nandyal','Rajampeta':'Rajampet','Amaravati Town':None,'Maharani Peta':None,'Mulagada':None,'Gopalapatnam':None,'Madhurawada':None,'Old Gajuwaka':None,'Vaddeswaram':None,'S.Mydukur':None,'Beerongi Kothakota':'B. Kothakota','Challavanipeta ( Challapeta )':None,'Sileru ( Upper Sileru )':'Sileru','Palasa - Kasibugga':'Palasa','Kasibugga':None,'Parchuru':'Parchur','Tadigadapa':None,'Ibrahimpatnam':None,'Pekeru':None,'Bolla Palle':None,'Govada':None,'Velpuru':None,'Tallapalem':None,'Gollaprolu':None}
towns={}
for e in L_('osm_towns.json'):
    n=e['tags'].get('name:en') or e['tags'].get('name')
    if not n: continue
    n=fixn.get(n,n)
    if not n: continue
    p=Point(e['lon'],e['lat']); d=[k for k in DT.query(p) if Dg[k].contains(p)]
    if not d: continue
    rank=1 if e['tags']['place']=='city' else 2
    key=(n,int(d[0]))
    if key in towns: continue
    towns[key]=dict(n=n,x=round(e['lon'],4),y=round(e['lat'],4),d=int(d[0]),r=rank)
towns=list(towns.values()); towns.append(dict(n='Anakapalli',x=83.0037,y=17.6910,d=did['Anakapalli'],r=2))
for dn,h in HQ.items():
    t=[t for t in towns if t['n']==h and t['d']==did[dn]] or [t for t in towns if t['n']==h]
    if not t: print('HQ missing',dn,h); continue
    t[0]['hq']=dn; t[0]['r']=0
TT=STRtree([Point(t['x'],t['y']) for t in towns])
def nearest(p,mx=0.35):
    k=TT.nearest(p); t=towns[k]; g=km(LineString([p,(t['x'],t['y'])])); return t['n'],round(g)
def dist_of(p,tol=0.02):
    k=[k for k in DT.query(p) if Dg[k].contains(p)]
    if k: return int(k[0])
    k=int(DT.nearest(p)); return k if Dg[k].distance(p)<tol else None
# ---------- river records
SIMP=0.0012
rid={i:n for n,i in enumerate(sorted(keep,key=lambda i:(0 if i in F else 1,-L[i])))}
inv={n:i for i,n in rid.items()}
def level(i):
    if i in F:
        n=r['name'][i]
        if n in('Godavari','Krishna','Pennar'): return 1
        if L[i]>=78 or par[i] is None and L[i]>85: return 2
        return 3
    return 4
rivers=[];geoms=[];geomdeg=[]
def districts(i):
    line=geo[i]; out=[]
    for k in DT.query(line.buffer(0.004)):
        ins=line.intersection(Dg[k]).length; near=line.intersection(Dg[k].buffer(0.0045)).length
        a=ins*108; b=near*108
        if a>=1.2 or b>=4: out.append((int(k),round(b if a<1.2 else a,1),bool(a<1.2 or (b-a)>max(4,0.5*a))))
    return out
def order(i,ds):
    q=MP[i]; o=[]
    for k,a,b in ds:
        x=q.intersection(Dg[k].buffer(0.0045)); 
        o.append((q.project(x.representative_point()) if False else min([q.project(Point(c)) for g in getattr(x,'geoms',[x]) if not g.is_empty and g.geom_type=='LineString' for c in (g.coords[0],g.coords[-1])] or [9e9]),k,a,b))
    return [[k,a,int(b)] for _,k,a,b in sorted(o)]
for n in range(len(inv)):
    i=inv[n]; f=F.get(i,{}); ds=order(i,districts(i)); mp=MP[i]; m=Point(mp.coords[-1]); s=Point(mp.coords[0])
    apk=round(km(mp.intersection(AP)),1) if mp.intersects(AP) else 0
    bk,conf=bank(i); pn=par[i]
    while pn is not None and pn not in rid: pn=par[pn]
    rec=dict(id=n,n=f.get('disp') or clean(r['name'][i]),lv=level(i),b=BAS[i],p=rid.get(pn) if pn is not None else None,bk=bk,km=round(km(mp),1),ap=apk,d=ds,sx=round(s.x,4),sy=round(s.y,4),mx=round(m.x,4),my=round(m.y,4),sd=dist_of(s),md=dist_of(m),w=int(r.objectid[i]))
    if i in inferred: rec['bi']=1
    if conf<0.6: rec['bc']=1
    if pn is None:
        rec['sea']=1 if m.distance(coast)<0.05 or r['name'][i] in('Godavari','Ponnaiyar') else 0
    if r['name'][i]!=rec['n']: rec['wn']=r['name'][i]
    if f:
        rec['f']={k:v for k,v in f.items() if k not in('disp','b') and v not in(None,'',[])}
    if re.search('Drain|Creek|Channel',rec['n']) or 'drain' in rec['n']: rec['dr']=1
    rivers.append(rec)
    g=geo[i]; 
    if i not in F: g=g.intersection(APb) if not APb.contains(g) else g
    geomdeg.append((g,mp))
name={x['id']:x['n'] for x in rivers}
pickle.dump(dict(rid=rid,inv=inv,par=par,MP=MP,F=F,BAS=BAS),open(D+'state.pkl','wb'))
# ---------- dams
dm=gpd.read_file(RAW+'WRIS_Dams/WRIS_Dams.geojsonl'); wa=gpd.read_file(RAW+'WRIS_Anicuts/WRIS_Anicuts.geojsonl')
U=AP.buffer(0.03); dm=dm[dm.intersects(U)].reset_index(drop=True); wa=wa[wa.intersects(AP.buffer(0.08))].reset_index(drop=True)
osmD=[(e['tags'].get('name:en') or e['tags']['name'],e.get('lon') or e['center']['lon'],e.get('lat') or e['center']['lat']) for e in L_('osm_dams.json')]
osmT=STRtree([Point(x,y) for _,x,y in osmD])
rv=STRtree([geo[inv[n]] for n in range(len(inv))])
byname=defaultdict(list)
for x in rivers: byname[x['n']].append(x['id'])
used=set();dams=[];probs=[]
def link(p,want):
    c=[]
    for a in ([want] if want else []):
        for n in byname.get(a,[]): c.append((geo[inv[n]].distance(p)*108,n))
    if c: return min(c)
    j=rv.query(p.buffer(0.02)); c=[(geo[inv[n]].distance(p)*108,int(n)) for n in j]
    return min(c,key=lambda t:t[0]+0.3*(rivers[t[1]]['lv']==4)) if c else (None,None)
alias={'Pedda Gedda (Vegavathi)':('Pedda Gedda',),'Bugga Vanka':('Bugga Vanka',)}
strmap={}
for k,near,disp,ty,rn,st,tmc,ts,mw,yr,ay,pu,src,note in P:
    code=None;ht=ln=None;coordsrc='WRIS'
    if k[0] in 'DW' and k[1]==':':
        T_,col=(dm,'dm_name') if k[0]=='D' else (wa,'bwa_name'); q=k[2:]
        m=T_[T_[col].fillna('').str.startswith(q)]
        if not len(m): probs.append(('no match',disp)); continue
        x=m.iloc[0]; p=x.geometry; used.add((k[0],m.index[0])); code=x.strucode
        if k[0]=='D': ht,ln=x.dm_height,x.dm_length
        else: ln=x.bwa_len
    else: p=Point(near); coordsrc='OSM'
    off='off-river' in rn or 'tunnel' in rn; want=None if off or rn.startswith('?') else rn.replace(' (Vegavathi)','')
    d,n=(None,None) if off else link(p,want)
    if not off and (d is None or d>4): probs.append((disp,rn,d and round(d,1)))
    if want is None and not off and n is not None and d<=1.5: rn=name[n]
    elif want is None and not off: n=None
    if n is not None and d>6: n=None
    if k in('D:Varaha Dam','D:Pedderu Dam','D:Surampalem Dam','D:Bhupathipalem','D:Musurumilli','D:Buggavagu Dam','D:Jalleru Dam','D:Kovvadakalva','D:Mallimadugu Dam'): print('  LINK',disp,rn,n is not None and name[n],d)
    od=None; jj=osmT.query(p.buffer(0.05)); 
    if len(jj): od=round(min(math.dist((p.x,p.y),(osmD[j][1],osmD[j][2])) for j in jj)*108,1)
    di=dist_of(p); t=nearest(p)
    dams.append(dict(n=disp,t=ty,rv=n,rn=rn,off=int(off),st=st,x=round(p.x,4),y=round(p.y,4),d=di,town=t[0],tk=t[1],yr=yr,tmc=tmc,ts=ts,mw=mw,ay=ay,pu=pu,src=src,note=note,ht=None if ht is None or str(ht)=='nan' else float(ht),ln=None if ln is None or str(ln)=='nan' else float(ln),cs=coordsrc,rk=None if d is None else round(d,1),ok=od,cur=1,code=code))
def yr(v): 
    v=str(v); return v if re.match(r'1[6-9]\d\d|20\d\d',v) else None
for T_,kk,col in ((dm,'D','dm_name'),(wa,'W','bwa_name')):
    for i,x in T_.iterrows():
        if (kk,i) in used or not AP.buffer(0.004).contains(x.geometry): continue
        nm=re.sub(r'\s+',' ',x[col] if isinstance(x[col],str) else '').strip(); 
        if not nm: continue
        p=x.geometry; d,n=link(p,None); t=nearest(p)
        if n is not None and d>2: n=None
        dams.append(dict(n=nm,t='Dam' if kk=='D' and not re.search('Tank|Cheru',nm) else 'Tank' if kk=='D' else 'Barrage' if 'Barrage' in nm else 'Anicut',rv=n,rn=name.get(n) or (x.rivcode if isinstance(x.rivcode,str) and x.rivcode not in('-',) else None),off=0,st='WRIS: '+str((x.dm_status if kk=='D' else x.bwa_status) or 'not stated'),x=round(p.x,4),y=round(p.y,4),d=dist_of(p),town=t[0],tk=t[1],yr=yr(x.dm_cmp_yr if kk=='D' else x.bwa_cmp_yr),src='WRIS',ht=float(x.dm_height) if kk=='D' and str(x.dm_height) not in('nan','None') else None,ln=float(x.dm_length if kk=='D' else x.bwa_len) if str(x.dm_length if kk=='D' else x.bwa_len) not in('nan','None') else None,cs='WRIS',rk=None if d is None else round(d,1),cur=0,code=x.strucode))
# drop WRIS leftovers within 1.2 km of a curated one (duplicates)
cu=[d for d in dams if d['cur']]; dams=cu+[d for d in dams if not d['cur'] and not any(abs(d['x']-c['x'])<.012 and abs(d['y']-c['y'])<.012 for c in cu)]
for i,d in enumerate(dams): d['id']=i
byriv=defaultdict(list)
for d in dams:
    if d['rv'] is not None and d['cur']: byriv[d['rv']].append((MP[inv[d['rv']]].project(Point(d['x'],d['y'])),d['id']))
for n,l in byriv.items():
    l.sort()
    for a,b in zip(l,l[1:]): dams[a[1]]['dn']=b[1]; dams[b[1]]['up']=a[1]
print('dam problems',probs); print('curated',len(cu),'all',len(dams)); print('OSM offset >3km',[(d['n'],d['ok']) for d in cu if d['ok'] and d['ok']>3])
# ---------- lifts
lf=gpd.read_file(RAW+'WRIS_Lift_Stations/WRIS_LIFT_Stations.geojsonl'); lifts=[]
for k,disp,rn,st,note,src in LIFTS:
    m=lf[lf.lft_name.fillna('').str.startswith(k)]
    if not len(m): print('lift?',k); continue
    p=m.geometry.iloc[0]; d,n=link(p,rn); lifts.append(dict(n=disp,rv=n,x=round(p.x,4),y=round(p.y,4),d=dist_of(p),st=st,note=note,src=src,town=nearest(p)[0]))
# ---------- reservoirs
def fc(rows,path): json.dump(dict(type='FeatureCollection',features=rows),open(OUT+path,'w'),separators=(',',':'),ensure_ascii=False)
def rnd(g,t,nd=4):
    g=g.simplify(t); m=mapping(g)
    def q(c): return [round(c[0],nd),round(c[1],nd)] if isinstance(c[0],(int,float)) else [q(x) for x in c]
    return dict(type=m['type'],coordinates=q(m['coordinates']))
rs=gpd.read_file(RAW+'WRIS_Reservoirs/WRIS_Reservoirs.geojsonl'); rs.geometry=rs.buffer(0); rs=rs[rs.intersects(AP)&(rs.area_ha>60)]
code={d['code']:d['id'] for d in dams if d.get('code')}; res=[]
used=[]
for x in rs.sort_values('area_ha',ascending=False).itertuples():
    di=code.get(x.strucode); nm=(dams[di]['n'] if di is not None else (x.wbname if isinstance(x.wbname,str) else '').strip()) or None
    if di is None:
        c=[d for d in dams if x.geometry.distance(Point(d['x'],d['y']))<0.006]; 
        if c: c.sort(key=lambda d:(-d['cur'],x.geometry.distance(Point(d['x'],d['y'])))); di=c[0]['id']; nm=c[0]['n']
    res.append([x.geometry,nm or 'Unnamed reservoir',di,round(x.area_ha/100,1),'WRIS'])
want={'Nallamala Sagar':None,'K L Rao Sagar':None,'Hiramandalam Reservoir':None,'Thotapalli Reservoir':None,'Gorakallu Balancing Reservoir':None,'Tammileru Reservoir':None,'Annamayya Reservoir':None,'Pulicat Lake':None,'Bugga Vagu Reservoir':None,'Meghadri Gedda Reservoir':None,'Nagarjuna Sagar tail pond':None,'Alaganuru Balancing Reservoir':None}
for e in L_('osm_water.json'):
    nm=e['tags'].get('name:en') or e['tags']['name']
    if nm not in want: continue
    try:
        from shapely.geometry import Polygon
        g=Polygon([(p['lon'],p['lat']) for p in e['geometry']]) if e['type']=='way' else unary_union(list(polygonize(unary_union([LineString([(p['lon'],p['lat']) for p in m['geometry']]) for m in e['members'] if m['type']=='way' and m.get('role')!='inner' and len(m.get('geometry',[]))>1]))))
        g=g.buffer(0)
    except Exception as ex: print(ex); continue
    ov=[q for q in res if g.intersection(q[0]).area>0.3*min(g.area,q[0].area)]
    if ov and nm not in('Nallamala Sagar','Thotapalli Reservoir'): print('  overlap',nm,[(q[1],q[3]) for q in ov]); continue
    if nm in('Nallamala Sagar','Thotapalli Reservoir'): res=[q for q in res if q not in ov]
    c=sorted([d for d in dams if d['cur'] and g.distance(Point(d['x'],d['y']))<0.03],key=lambda d:g.distance(Point(d['x'],d['y'])))
    di=c[0]['id'] if c and 'Lake' not in nm else None
    res.append([g,dams[di]['n'] if di is not None else nm,di,round(gpd.GeoSeries([g],crs=4326).to_crs(UTM).area.iloc[0]/1e6,1),'OSM'])
wl=dict()
fc([dict(type='Feature',properties=dict(n=n,dam=d,km2=a,src=s,lake=int('Lake' in n)),geometry=rnd(g,0.0008)) for g,n,d,a,s in res],'reservoirs.geojson'); print('reservoirs',len(res),[x[1] for x in res if x[4]=='OSM'])
for g,n,d,a,s in res:
    if d is not None: dams[d]['km2']=max(a,dams[d].get('km2') or 0)
# ---------- canals
ca=gpd.read_file(D+'canals_ap.gpkg'); cl=[]
g2=defaultdict(list); 
for k,disp,pr in CANALS:
    m=ca[ca.canname.fillna('').str.strip()==k]
    for g in m.geometry: g2[(disp,pr)].append(g)
for e in L_('osm_canal.json'):
    n=e['tags'].get('name:en') or e['tags']['name']
    if 'Left' in n: g2[('Polavaram Left Main Canal','Polavaram')].append(LineString([(p['lon'],p['lat']) for p in e['geometry']]))
PLAN={'Veligonda Eastern Main Canal':'Part of a project still being completed','Polavaram Left Main Canal':'Godavari water released in 2026; end reaches under construction','Polavaram Right Main Canal':'Working; carries Pattisam lift water to the Krishna','Galeru-Nagari Phase II Canal':'Under construction','GNSS Flood Flow Canal':'Works ongoing (APSAC)','Handri-Neeva Main Canal':'Works ongoing (APSAC)'}
cf=[]
for i,((n,pr),gs) in enumerate(g2.items()):
    u=unary_union(gs); u=linemerge(u) if u.geom_type.startswith('Multi') else u
    ds=[[int(k),round(u.intersection(Dg[k]).length*108,1)] for k in DT.query(u) if u.intersection(Dg[k]).length>0.03]
    cf.append(dict(type='Feature',properties=dict(id=i,n=n,pr=pr,km=round(km(u)),d=ds,src='OSM' if n.startswith('Polavaram Left') else 'BM',note=PLAN.get(n)),geometry=rnd(u,0.0015)))
fc(cf,'canals.geojson')
# ---------- confluences
conf=[]
for x in rivers:
    if x['p'] is None: continue
    P_=rivers[x['p']]
    if (x['lv']<=3) or (x['km']>=30 and P_['lv']<=3):
        m=Point(x['mx'],x['my'])
        if not AP.buffer(0.03).contains(m): continue
        t=nearest(m); conf.append(dict(r=x['id'],p=x['p'],x=x['mx'],y=x['my'],d=x['md'],town=t[0],tk=t[1],bk=x['bk'],lv=x['lv']))
# ---------- towns on rivers, journeys
def dirs(a,b):
    return
jour={}
RTREE=STRtree([Point(d['x'],d['y']) for d in dams])
for x in rivers:
    if x['lv']>3: continue
    q=MP[inv[x['id']]]; tot=q.length; scale=x['km']/tot if tot else 0; ev=[]
    f=x.get('f',{}); ev.append((0,'origin',f.get('origin') or 'Start of the WRIS river line',None))
    # AP entry / district changes
    prev=None; step=max(0.01,tot/900); s=0; seq=[]
    while s<=tot:
        p=q.interpolate(s); k=[k for k in DT.query(p) if Dg[k].contains(p)]; k=int(k[0]) if k else None
        seq.append((s,k)); s+=step
    runs=[];
    for s,k in seq:
        if runs and runs[-1][1]==k: runs[-1][2]=s
        else: runs.append([s,k,s])
    runs=[u for u in runs if (u[2]-u[0])*108>3 or u is runs[0]]; seen=set(); first=True
    for u in runs:
        if u[1] is not None:
            if u[1] not in seen: ev.append((u[0],'district',('Enters Andhra Pradesh in ' if first and u[0]>0.03 else 'Starts in ' if first else 'Enters ')+dd.name[u[1]]+' district',u[1])); seen.add(u[1])
            first=False
    for t in towns:
        d=q.distance(Point(t['x'],t['y']))*108
        lim=6 if t['r']==0 else 4 if t['r']==1 else 3
        if d<=lim: ev.append((q.project(Point(t['x'],t['y'])),'town',t['n'],t['d']))
    x['tw']=[e[2] for e in sorted(ev) if e[1]=='town'] if True else []
    for o,di in byriv.get(x['id'],[]): ev.append((o,'dam',dams[di]['n'],di))
    for c in rivers:
        if c['p']==x['id'] and (c['lv']<=3 or c['km']>=32):
            m=Point(c['mx'],c['my']); ev.append((q.project(m),'conf',c['n'],c['id']))
    m=q.length; pr=x['p']
    ev.append((m,'mouth',('Joins the '+name[pr]) if pr is not None else (f.get('mouth') or ('Reaches the coast' if x.get('sea') else 'End of the mapped line')),pr))
    ev.sort(key=lambda e:(e[0],{'origin':0,'district':1,'mouth':9}.get(e[1],5)))
    jour[x['id']]=[[round(o*scale),k,t,i] for o,k,t,i in ev]
json.dump(jour,open(OUT+'journeys.json','w'),separators=(',',':'),ensure_ascii=False)
# ---------- write
def flat(g):
    out=[]
    for q in getattr(g,'geoms',[g]):
        if q.geom_type!='LineString' or q.length<0.002: continue
        out.append(q)
    return MultiLineString(out)
for bno in [b[0] for b in BASINS]+[0]:
    pass
feat=[];trace={}
for x,(g,mp) in zip(rivers,geomdeg):
    g=g if g.geom_type.startswith(('Multi','Line')) else MultiLineString([q for q in g.geoms if q.geom_type=='LineString'])
    m=linemerge(g) if g.geom_type.startswith('Multi') else g
    fe=dict(type='Feature',properties=dict(id=x['id'],lv=x['lv'],b=x['b']),geometry=rnd(flat(m),SIMP if x['lv']<4 else 0.0018)); feat.append(fe)
    if x['lv']<4: trace[x['id']]=[[round(a,4),round(b,4)] for a,b in mp.simplify(0.002).coords]
fc(feat,'rivers.geojson'); json.dump(trace,open(OUT+'traces.json','w'),separators=(',',':'))
fc([dict(type='Feature',properties=dict(id=i,n=x['name'],full=x['full'],te=x['name_te'],hq=HQ[x['name']],km2=int(round(gpd.GeoSeries([x.geometry],crs=4326).to_crs(UTM).area.iloc[0]/1e6))),geometry=rnd(x.geometry,0.0025)) for i,x in dd.iterrows()],'districts.geojson')
md=gpd.read_file(D+'m_tmp.gpkg'); fc([dict(type='Feature',properties=dict(n=x.sdtname.title(),d=did.get(short.get(x.osm,x.osm))),geometry=rnd(x.geometry,0.004,3)) for x in md.itertuples()],'mandals.geojson')
bl=[]
yd={n:y for n,_,y in BASINS}; nmB={n:a for n,a,_ in BASINS}
for n,a,y in BASINS:
    s=BP[BP.b==n]; bl.append(dict(no=n,n=a,c=bcls(n),y=y,ap=int(s.area_ap.iloc[0]) if len(s) else None,main=[x['id'] for x in rivers if x['b']==n and x['lv']<=3][:1],cnt=sum(x['b']==n for x in rivers),poly=len(s)))
fc([dict(type='Feature',properties=dict(b=int(x.b),n=nmB[int(x.b)],c=bcls(int(x.b))),geometry=rnd(x.geometry,0.002)) for x in BP.itertuples()],'basins.geojson')
json.dump(rivers,open(OUT+'rivers.json','w'),separators=(',',':'),ensure_ascii=False)
for d in dams: d.pop('code',None)
json.dump([{k:v for k,v in d.items() if v not in(None,'')} for d in dams],open(OUT+'dams.json','w'),separators=(',',':'),ensure_ascii=False)
json.dump(dict(basins=bl,lifts=lifts,towns=towns,confluences=conf,sources=[dict(k=k,n=v[0],u=v[1],date=v[2],conf=v[3],lim=v[4]) for k,v in SOURCES.items()],discrepancies=[dict(t=a,a=b,b=c,r=d) for a,b,c,d in DISC]),open(OUT+'meta.json','w'),separators=(',',':'),ensure_ascii=False)
gx=[]
for y in range(1): pass
import os; print({f:round(os.path.getsize(OUT+f)/1e3) for f in os.listdir(OUT)}); print('rivers',len(rivers),Counter(x['lv'] for x in rivers),'basin0',[x['n'] for x in rivers if x['b']==0][:40])
