import json,re,geopandas as gpd,pandas as pd
from rapidfuzz import fuzz,process
m=json.load(open('wiki_m.json'))['markdown']; m=re.sub(r'\(https?://[^)]*\)+','',m)
rows=[];rd=d=None
for l in m.split('\n'):
    if not l.startswith('| ['): continue
    c=[re.sub(r'[\[\]\\]','',x).strip() for x in l.strip('| ').split('|')]
    if len(c)==3: rd,d=c[1],c[2]
    elif len(c)==2: rd=c[1]
    rows.append((c[0],rd,d))
w=pd.DataFrame(rows,columns=['mandal','rdiv','district']); print(len(w),w.district.value_counts().to_dict())
D=gpd.read_file('../data/districts_raw.geojson'); g=gpd.read_file('ap_mandals.geojsonl').to_crs(4326); g.geometry=g.buffer(0)
pt=gpd.GeoDataFrame(g[['OBJECTID']],geometry=g.representative_point(),crs=4326)
j=gpd.sjoin(pt,D[['name','geometry']],how='left',predicate='within').drop_duplicates('OBJECTID'); g['osm']=g.OBJECTID.map(j.set_index('OBJECTID').name)
fix={'Ananthapuramu':'Anantapuramu','Krishna':'Krishna district','Dr. B. R. Ambedkar Konaseema':'Dr. B.R. Ambedkar Konaseema'}
w['district']=w.district.replace(fix); print(set(w.district)-set(D.name),set(D.name)-set(w.district))
n=lambda s:re.sub(r'[^a-z]','',s.lower()).replace('th','t').replace('dh','d').replace('ee','i').replace('oo','u').replace('aa','a').replace('v','w')
w['k']=w.mandal.map(n)
bad=[]
for i,r in g.iterrows():
    c=w[w.district==r.osm]; q=process.extractOne(n(r.sdtname),c.k.tolist(),scorer=fuzz.ratio) if len(c) else None
    if not q or q[1]<78:
        q2=process.extract(n(r.sdtname),w.k.tolist(),scorer=fuzz.ratio,limit=2)
        bad.append((r.sdtname,r.dtname,r.osm,q and (c.iloc[q[2]].mandal,round(q[1])),[(w.iloc[x[2]].mandal,w.iloc[x[2]].district,round(x[1])) for x in q2],round(r.shape_Area/1e6)))
print(len(bad)); [print(b) for b in bad]
g['okm']=g.shape_Area/1e6; print(g.groupby('osm').agg(n=('okm','size'),a=('okm','sum')))
g.to_file('../data/m_tmp.gpkg'); w.to_csv('../data/w_tmp.csv',index=False)
