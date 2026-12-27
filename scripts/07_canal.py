import geopandas as gpd,pandas as pd
ap=gpd.read_file('../data/districts_raw.geojson').union_all()
c=gpd.read_file('Bharatmaps_Canals_with_names/Bharatmaps_Canals_with_names.geojsonl',engine='pyogrio',bbox=ap.bounds)
c=c[c.intersects(ap)]; c['km']=c.to_crs(7755).length/1000; print(len(c)); c.to_file('../data/canals_ap.gpkg')
s=c.groupby(c.canname.fillna('').str.strip()).km.agg(['sum','count']).sort_values('sum',ascending=False); print('; '.join(f'{n} {a:.0f}/{b}' for n,(a,b) in s.head(170).iterrows()))
r=gpd.read_file('WRIS_Rivers/WRIS_Rivers.geojsonl',engine='pyogrio',bbox=(76.5,11.5,85,20))
n=r.rivname.fillna('')
for k in ['onn','osasth','usasth','ortal','ushas','Adayar','Suddag']: print(k,[(a,round(b/1000),t) for a,b,t in zip(n[n.str.contains(k)],r['st_length(shape)'][n.str.contains(k)],r.sub_basin[n.str.contains(k)])][:12])
