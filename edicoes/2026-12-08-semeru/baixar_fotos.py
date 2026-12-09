#!/usr/bin/env python3
"""Baixa as fotos reais do Semeru do Wikimedia Commons para imgs/ e grava o crédito de cada uma."""
import io, json, time, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image

D = Path(__file__).resolve().parent / "imgs"; D.mkdir(exist_ok=True)
FOTOS = {
    "r_2025": "Mount Semeru eruption on November 19, 2025.jpg",
    "r_2025b": "Mount Semeru eruption view on November 19, 2025.jpg",
    "r_jul25": "Gunung Semeru erupsi 2025.jpg",
    "r_cratera": "Letusan periodik dari kawah gunung semeru 01.jpg",
    "r_lumajang": "Gunung Semeru dari Sudut Pandang Kabupaten Lumajang.jpg",
    "r_2021": "Aerial view of buried villages near Semeru after the 4th of December eruption.jpg",
}
UA = {"User-Agent": "media-fetch/1.0"}
cred = {}
for nome, titulo in FOTOS.items():
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(
        action="query", titles="File:" + titulo, prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=1920, format="json"))
    p = next(iter(json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))["query"]["pages"].values()))
    if "imageinfo" not in p:
        print("sem", titulo); continue
    i = p["imageinfo"][0]
    b = urllib.request.urlopen(urllib.request.Request(i.get("thumburl") or i["url"], headers=UA), timeout=120).read()
    im = Image.open(io.BytesIO(b)).convert("RGB"); im.thumbnail((2600, 2600)); im.save(D / f"{nome}.orig.jpg", quality=92)
    m = i["extmetadata"]
    cred[nome] = {"titulo": titulo, "autor": m.get("Artist", {}).get("value", ""), "licenca": m.get("LicenseShortName", {}).get("value"),
                  "data": m.get("DateTimeOriginal", {}).get("value", ""), "url": i["descriptionurl"]}
    print(nome, im.size, cred[nome]["licenca"])
    time.sleep(3)
(D / "creditos.json").write_text(json.dumps(cred, ensure_ascii=False, indent=1))
