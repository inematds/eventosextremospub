#!/usr/bin/env python3
"""Gera motor-sismo/geo-mundo.js: países (Natural Earth 50m) + limites de placas (PB2002, Bird 2003).
Fontes em geo/mundo/ (baixadas do GitHub: nvkelso/natural-earth-vector v5.1.2 e fraxen/tectonicplates)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parent.parent
def arred(c):
    return [arred(x) for x in c] if isinstance(c[0], list) else [round(c[0], 3), round(c[1], 3)]
ne = json.loads((R / "geo/mundo/ne_50m_countries.geojson").read_text())
pb = json.loads((R / "geo/mundo/PB2002_boundaries.json").read_text())
paises = [{"type": "Feature", "properties": {"nome": f["properties"]["NAME"]},
           "geometry": {"type": f["geometry"]["type"], "coordinates": arred(f["geometry"]["coordinates"])}} for f in ne["features"]]
placas = [{"type": "Feature", "properties": {"nome": f["properties"]["Name"]},
           "geometry": {"type": f["geometry"]["type"], "coordinates": arred(f["geometry"]["coordinates"])}} for f in pb["features"]]
G = {"mun": {"type": "FeatureCollection", "features": []}, "uf": {"type": "FeatureCollection", "features": []},
     "rios": {"type": "FeatureCollection", "features": []},
     "paises": {"type": "FeatureCollection", "features": paises}, "placas": {"type": "FeatureCollection", "features": placas}}
(R / "motor-sismo/geo-mundo.js").write_text("window.GEO=" + json.dumps(G, separators=(",", ":")) + ";")
print("geo-mundo.js", len(paises), "países", len(placas), "limites de placas")
