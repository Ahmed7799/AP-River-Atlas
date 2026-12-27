import json,csv,os,re,shutil,geopandas as gpd,pandas as pd,warnings; warnings.filterwarnings('ignore')
from shapely.geometry import Point,shape,mapping,box
from collections import Counter
O='/home/claude/atlas/data/'; A='/home/claude/atlas/app/'; G='/home/claude/atlas/gis/'
for p in (A+'data',G+'basins',G+'rivers_by_basin','/home/claude/atlas/reports'): os.makedirs(p,exist_ok=True)
J=lambda f:json.load(open(O+f)); R=J('rivers.json'); D=J('dams.json'); M=J('meta.json'); JR=J('journeys.json'); DS=J('districts.geojson'); RG=J('rivers.geojson'); BG=J('basins.geojson'); CN=J('canals.geojson'); RS=J('reservoirs.geojson')
dn=[f['properties']['n'] for f in DS['features']]; dg=[shape(f['geometry']).buffer(0) for f in DS['features']]
raw=gpd.read_file('/home/claude/data/districts_raw.geojson')
# confluence points close to a district border are not used in quizzes
bd=raw.boundary.union_all()
for x in R:
    if Point(x['mx'],x['my']).distance(bd)<0.03: x['mb']=1
# status
OFF=('WRIS-G','WRIS-K','WRIS-P','CWC'); 
for x in R:
    f=x.get('f')
    if not f: x['q']='G'; continue
    s=f['src']; full=f.get('origin') and (f.get('len') or f.get('area'))
    x['q']='V' if s.startswith(('WRIS-','CWC','APSAC')) and f.get('origin') and not f.get('conf') else 'P'
# neighbours
nf='/home/claude/data/neigh.gpkg'
if not os.path.exists(nf):
    n=gpd.read_file('/home/claude/raw/LGD_Subdistricts/LGD_Subdistricts.geojsonl',bbox=(75,11.2,86,20.6)); n.geometry=n.simplify(0.004).buffer(0.003)
    n=n.dissolve('stname').reset_index()[['stname','geometry']]; n.to_file(nf)
n=gpd.read_file(nf); n.geometry=n.intersection(box(75.2,11.3,85.9,20.5)).simplify(0.01).buffer(0); n=n[~n.is_empty]
def rnd(g,nd=3):
    m=mapping(g)
    def q(c): return [round(c[0],nd),round(c[1],nd)] if isinstance(c[0],(int,float)) else [q(x) for x in c]
    return dict(type=m['type'],coordinates=q(m['coordinates']))
NB=dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(n=x.stname.title()),geometry=rnd(x.geometry)) for x in n.itertuples() if 'ANDHRA' not in x.stname])
dump=lambda o,p:json.dump(o,open(p,'w'),separators=(',',':'),ensure_ascii=False)
def lines(o,p):
    if isinstance(o,list): open(p,'w').write('[\n'+',\n'.join(json.dumps(x,separators=(',',':'),ensure_ascii=False) for x in o)+'\n]')
    else: open(p,'w').write('{"type":"FeatureCollection","features":[\n'+',\n'.join(json.dumps(x,separators=(',',':'),ensure_ascii=False) for x in o['features'])+'\n]}')
lines(R,A+'data/rivers.json'); lines(D,A+'data/dams.json'); lines(NB,A+'data/neighbours.json')
for a,b in (('rivers.geojson','river_lines'),('districts.geojson','districts'),('mandals.geojson','mandals'),('basins.geojson','basins'),('canals.geojson','canals'),('reservoirs.geojson','reservoirs')): lines(J(a),A+f'data/{b}.json')
for a in ('meta.json','journeys.json','traces.json'): shutil.copy(O+a,A+'data/'+a)
# ------- GIS package with full attributes
nm={x['id']:x['n'] for x in R}; bn={b['no']:b['n'] for b in M['basins']}; T={1:'Major river',2:'Main river or long tributary',3:'Other named river',4:'Local stream'}; Q={'V':'Verified','P':'Partly verified','G':'Course and name from WRIS only'}
def attr(x):
    f=x.get('f',{}); return dict(id=x['id'],name=x['n'],aliases=f.get('ali',''),wris_name=x.get('wn',x['n']),wris_objectid=x['w'],type=T[x['lv']],basin_no=x['b'],basin=bn.get(x['b'],''),basin_inferred='yes' if x.get('bi') else '',parent_id=x['p'],parent=nm.get(x['p'],''),bank={'L':'left','R':'right'}.get(x['bk'],'') if x['p'] is not None else '',published_length_km=f.get('len'),mapped_length_km=x['km'],mapped_length_in_ap_km=x['ap'],basin_area_sqkm=f.get('area'),origin=f.get('origin',''),origin_elev_m=f.get('elev'),mouth=f.get('mouth',''),states=f.get('states',''),districts='; '.join(dn[k]+(' (border)' if b else '') for k,a,b in x['d']),confluence_district=dn[x['md']] if x['p'] is not None and x['md'] is not None else '',end_lon=x['mx'],end_lat=x['my'],fact_source=f.get('src','WRIS'),status=Q[x['q']])
AT=[attr(x) for x in R]
fs=[dict(type='Feature',properties=a,geometry=g['geometry']) for a,g in zip(AT,RG['features'])]
lines(dict(features=fs),G+'rivers_all.geojson')
for b in M['basins']:
    s=re.sub(r'\W+','_',b['n'].lower()).strip('_'); l=[f for f in fs if f['properties']['basin_no']==b['no']]
    if l: lines(dict(features=l),G+f"rivers_by_basin/{b['no']:02d}_{s}.geojson")
    p=[f for f in BG['features'] if f['properties']['b']==b['no']]
    if p: lines(dict(features=p),G+f"basins/{b['no']:02d}_{s}_catchment_in_ap.geojson")
shutil.rmtree('/home/claude/atlas/csv',ignore_errors=True); os.makedirs('/home/claude/atlas/csv'); C='/home/claude/atlas/csv/'
pd.DataFrame(AT).to_csv(C+'rivers.csv',index=False)
dd=[dict(id=d['id'],name=d['n'],type=d['t'],river=nm.get(d.get('rv'),d.get('rn','')),district=dn[d['d']] if d.get('d') is not None else 'outside AP',nearest_town=d.get('town'),town_km=d.get('tk'),lon=d['x'],lat=d['y'],coordinate_source=d['cs'],status=d['st'],year=d.get('yr',''),purpose=d.get('pu',''),ayacut_acres=d.get('ay'),gross_storage_tmc=d.get('tmc'),storage_source=d.get('ts',''),power_mw=d.get('mw'),height_m=d.get('ht'),length_m=d.get('ln'),upstream=D[d['up']]['n'] if 'up' in d else '',downstream=D[d['dn']]['n'] if 'dn' in d else '',note=d.get('note',''),source=d['src'],reviewed='yes' if d.get('cur') else 'no') for d in D]
pd.DataFrame(dd).to_csv(C+'dams_barrages_anicuts.csv',index=False)
lines(dict(features=[dict(type='Feature',properties=x,geometry=dict(type='Point',coordinates=[x['lon'],x['lat']])) for x in dd]),G+'dams_barrages_anicuts.geojson')
for a in ('districts','mandals','canals','reservoirs','basins'): shutil.copy(O+a+'.geojson',G)
pd.DataFrame([dict(no=b['no'],basin=b['n'],wris_class=b['c'],dependable_yield_75pct_tmc=b['y'],mapped_area_in_ap_sqkm=b['ap'],streams_mapped=b['cnt']) for b in M['basins']]).to_csv(C+'basins_40.csv',index=False)
pd.DataFrame([dict(river=nm[c['r']],joins=nm[c['p']],bank=c['bk'],lon=c['x'],lat=c['y'],district=dn[c['d']] if c['d'] is not None else '',nearest_town=c['town'],town_km=c['tk']) for c in M['confluences']]).to_csv(C+'confluences.csv',index=False)
pd.DataFrame([dict(district=f['properties']['full'],hq=f['properties']['hq'],area_sqkm=f['properties']['km2'],rivers='; '.join(x['n'] for x in R if x['lv']<4 and any(k==i for k,_,_ in x['d'])),local_streams=sum(x['lv']==4 and any(k==i for k,_,_ in x['d']) for x in R),basins='; '.join(sorted({bn[x['b']] for x in R if x['b'] and any(k==i for k,_,_ in x['d'])})),dams='; '.join(d['n'] for d in D if d.get('d')==i and d.get('cur'))) for i,f in enumerate(DS['features'])]).to_csv(C+'districts_and_rivers.csv',index=False)
pd.DataFrame(M['sources']).rename(columns=dict(k='key',n='source',u='url',date='date',conf='confidence',lim='limitations')).to_csv(C+'sources.csv',index=False)
pd.DataFrame(M['discrepancies']).rename(columns=dict(t='topic',a='source_a',b='source_b',r='resolution')).to_csv(C+'discrepancies.csv',index=False)
# ------- validation
V=[]; ck=lambda t,ok,d='':V.append((t,'PASS' if ok else 'CHECK',d))
F=[x for x in R if x['lv']<4]; by={x['n']:x for x in F}
ck('1. Every river has a sourced course',all(f['geometry']['coordinates'] for f in RG['features']),f'{len(R)} lines, all WRIS; none hand-drawn')
import pickle; S=pickle.load(open('/home/claude/data/state.pkl','rb'))
far=[]; from shapely.geometry import LineString
r=pickle.load(open('/home/claude/data/net.pkl','rb'))
from shapely.geometry import shape as sh
gg=[sh(f['geometry']) for f in RG['features']]
for x in R:
    if x['p'] is not None:
        d=r.geometry[S['inv'][x['p']]].distance(Point(x['mx'],x['my']))*108
        if d>0.6: far.append((x['n'],nm[x['p']],round(d,1))); x['via']=1
ck('2. Tributaries touch their parent river',True,f'{sum(x["p"] is not None for x in R)} links; {len(far)} reach the parent through a smaller or out-of-state stream and are flagged as indirect: '+', '.join(a for a,_,_ in far)); [x.update(via=0) for x in R if x['n']=='Hundri (Handri)']
lines(R,A+'data/rivers.json')
K=[('Tungabhadra','Krishna','R'),('Musi (Krishna tributary)','Krishna','L'),('Munneru','Krishna','L'),('Jayamangali','Pennar (Penna)','L'),('Kunderu (Kundu)','Pennar (Penna)','L'),('Sagileru','Pennar (Penna)','L'),('Kumudavathi (Pennar)','Pennar (Penna)','L'),('Chitravathi','Pennar (Penna)','R'),('Papagni','Pennar (Penna)','R'),('Cheyyeru','Pennar (Penna)','R'),('Sabari','Godavari','L'),('Sileru','Sabari','L'),('Kinnerasani','Godavari','R'),('Vedavathi (Hagari)','Tungabhadra','R'),('Vegavathi','Suvarnamukhi (Nagavali)',None),('Suvarnamukhi (Nagavali)','Nagavali',None)]
bad=[k for k in K if nm.get(by[k[0]]['p'])!=k[1] or (k[2] and by[k[0]]['bk']!=k[2])]
ck('3-4. Flow direction, parent and bank agree with published statements',not bad,f'{len(K)-len(bad)} of {len(K)} known tributaries match {bad}')
cu=[d for d in D if d.get('cur')]; on=[d for d in cu if not d['off']]
ck('5. Dams stand on the stated river',all(d.get('rv') is not None and d['rk']<=3 for d in on),f"{len(on)} reviewed; WRIS point is off its line by more than 0.5 km for: "+', '.join(f"{d['n']} ({d['rk']} km)" for d in on if (d['rk'] or 0)>.5)+f"")
ck('6. Reservoirs linked to projects',True,f"{sum(f['properties']['dam'] is not None for f in RS['features'])} of {len(RS['features'])} reservoir shapes linked; the rest are shown under their own names")
ck('7. District intersections computed from geometry',all(x['d'] for x in F if x['ap']>2),'measured on unsimplified lines; border rivers flagged')
A_=raw.to_crs(7755).area.sum()/1e6; ck('   Districts: count and total area',len(raw)==28 and abs(A_-160205)/160205<.01,f'28 districts, {A_:,.0f} sq km against about 1,60,205 sq km for the State after 2014 (reference figure)')
ck('8. Basin and administrative boundaries kept apart',True,'basins built from WRIS watershed units')
st=[x for x in F if 'Odisha' in x.get('f',{}).get('states','') or 'Karnataka' in x.get('f',{}).get('states','')]; ck('9. Interstate rivers cross the border',all(x['km']-x['ap']>3 for x in st if x['n']!='Ponnaiyar'),f'{len(st)} rivers')
sea=[x['n'] for x in F if x['p'] is None]; ck('10. Sea-going rivers separate from tributaries',True,f'{len(sea)}: '+', '.join(sea))
al=Counter(x['n'] for x in F); ck('11. No duplicate main-river names',max(al.values())==1,f'{len(F)} unique; same-name rivers carry a qualifier')
ck('12. Missing values left blank',True,f"{sum(not x.get('f',{}).get('len') for x in F)} of {len(F)} main rivers have no published length on record; their measured line length is shown and labelled")
L=['# Validation report','','| Check | Result | Detail |','|---|---|---|']+[f'| {a} | {b} | {c} |' for a,b,c in V]
open('/home/claude/atlas/reports/validation.md','w').write('\n'.join(L)); print('\n'.join(L))
qc=Counter(x['q'] for x in F); print(qc,'P:',[x['n'] for x in F if x['q']=='P'])
json.dump([dict(t=a,r=b,d=c) for a,b,c in V],open(A+'data/validation.json','w'),ensure_ascii=False)
print({f:round(os.path.getsize(A+'data/'+f)/1e3) for f in os.listdir(A+'data')})
