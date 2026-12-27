import json,geopandas as gpd,re
from shapely.geometry import LineString
from shapely.ops import polygonize,unary_union,linemerge
rows=[]
for f in ['osm_d1.json','osm_d2.json']:
    d=json.loads(json.load(open(f))['rawHtml'])
    for e in d['elements']:
        ls=[LineString([(p['lon'],p['lat']) for p in m['geometry']]) for m in e['members'] if m['type']=='way' and m.get('role') in('outer','inner','')]
        out=[LineString([(p['lon'],p['lat']) for p in m['geometry']]) for m in e['members'] if m['type']=='way' and m.get('role')!='inner']
        g=unary_union(list(polygonize(unary_union(out))))
        rows.append(dict(osm_id=e['id'],name=e['tags'].get('name:en') or e['tags']['name'],name_te=e['tags'].get('name:te'),geometry=g))
g=gpd.GeoDataFrame(rows,crs=4326); g['area_osm']=(g.to_crs(7755).area/1e6).round()
g.to_file('../data/districts_raw.geojson')
print(g.drop(columns='geometry').to_string()); print('sum',g.area_osm.sum(),'union',gpd.GeoSeries([g.union_all()],crs=4326).to_crs(7755).area.sum()/1e6)
