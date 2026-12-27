# AP River Atlas

**Open the atlas:** https://ahmed7799.github.io/AP-River-Atlas/

## Run it
1. Open a terminal in the `app` folder.
2. Run `python -m http.server 8000`.
3. Open `http://localhost:8000`.

Opening `index.html` by double-click will not work, because browsers block local data files.
To put it on GitHub Pages, upload the contents of `app` to a repository and turn Pages on. No server code is needed.

## What is in the package
| Folder | Contents |
|---|---|
| `app` | The atlas: `index.html`, `atlas.css`, `atlas.js` and `data/*.json` |
| `gis` | GeoJSON for QGIS: all rivers, one file per basin, catchments, 28 districts, mandals, dams, reservoirs, canals |
| `csv` | Rivers, 40 basins, dams, confluences, districts and rivers, sources, discrepancies |
| `reports` | Completeness report and validation report |
| `scripts` | Python used to build the data |

## Change a fact
Edit `scripts/facts.py`. It holds the river facts, projects, sources and discrepancies. Each entry names its source. Then run `build.py` and `export.py`. The scripts use the paths `/home/claude/raw` and `/home/claude/data`, so change those first, and download the raw layers from the addresses in `csv/sources.csv`. Script order: `01_districts`, `03_mandals`, `05_net`, `07_canal`, `build`, `export`.
For a small correction, edit `app/data/rivers.json` or `dams.json` directly. Each record is on its own line.

## Field notes
`lv` 1 major river, 2 medium-length river, 3 minor river, 4 local stream. `bk` bank, facing downstream. `d` districts as [id, km, border]. `q` V verified, P partly verified, G course and name only.

## Licences
OpenStreetMap parts (districts, towns, some reservoirs, Polavaram left canal) are under ODbL: keep the credit. The India-WRIS, Bharatmaps and LGD layers come from a public mirror, which asks for credit to DataMeet and the government source.
