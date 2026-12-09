#!/usr/bin/env python3
"""Gera as telas 1080x1920 de imgs/: fotos reais sobre fundo desfocado, ilustrações do Codex e mapas de relevo (NASA GIBS)."""
import io, math, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont

D = Path(__file__).resolve().parent / "imgs"
W, H = 1080, 1920
F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)


def cobrir(im, w, h, cx=.5, cy=.5):
    k = max(w / im.width, h / im.height)
    im = im.resize((math.ceil(im.width * k), math.ceil(im.height * k)), Image.LANCZOS)
    x, y = int((im.width - w) * cx), int((im.height - h) * cy)
    return im.crop((x, y, x + w, y + h))


def foto(nome, prop=1.2, cx=.5):
    """foto real inteira na faixa central (sem esticar), fundo = ela mesma desfocada."""
    im = Image.open(D / f"{nome}.orig.jpg").convert("RGB")
    fundo = ImageEnhance.Brightness(cobrir(im, W, H).filter(ImageFilter.GaussianBlur(30))).enhance(.38)
    h = int(W / min(prop, im.width / im.height))
    fundo.paste(cobrir(im, W, h, cx), (0, max(210, 760 - h // 2)))
    fundo.save(D / f"{nome}.jpg", quality=92)


foto("r_2025", 1.25, .72); foto("r_2025b", 1.15, .25); foto("r_jul25", 1.3, .55)
foto("r_cratera", 1.15, .05); foto("r_lumajang", 1.0); foto("r_2021", 1.3)
for n in ("capa", "fluxo", "vila"):
    cobrir(Image.open(D / f"codex_{n}.png").convert("RGB"), W, H).save(D / f"{n}.jpg", quality=92)

# mapa de relevo: ASTER GDEM sombreado pelo GIBS (API de clima liberada no projeto)
LON0, LON1, LAT1 = 112.72, 113.30, -7.88
LAT0 = LAT1 - (LON1 - LON0) * H / W
u = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?" + urllib.parse.urlencode(dict(
    SERVICE="WMS", REQUEST="GetMap", VERSION="1.1.1", LAYERS="ASTER_GDEM_Color_Shaded_Relief", STYLES="", SRS="EPSG:4326",
    BBOX=f"{LON0},{LAT0},{LON1},{LAT1}", WIDTH=W, HEIGHT=H, FORMAT="image/jpeg"))
base = Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=120).read())).convert("RGB")
base = ImageEnhance.Brightness(base).enhance(.72)
base.save(D / "relevo.orig.jpg", quality=92)

xy = lambda lon, lat: ((lon - LON0) / (LON1 - LON0) * W, (LAT1 - lat) / (LAT1 - LAT0) * H)
KM = (W / (LON1 - LON0)) / (111.32 * math.cos(math.radians(8.1)))  # px por km
TOPO = (112.922, -8.108)


def rotulo(d, p, texto, cor="white", s=38, dx=20, dy=-24):
    x, y = p[0] + dx, p[1] + dy
    cx0, cy0, cx1, cy1 = d.textbbox((x, y), texto, font=F(s))
    d.rounded_rectangle((cx0 - 12, cy0 - 10, cx1 + 12, cy1 + 10), 10, fill=(12, 12, 16, 225))
    d.text((x, y), texto, font=F(s), fill=cor)


def mapa(nome, zona):
    im = base.convert("RGBA"); c = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    t = xy(*TOPO)
    if zona:
        r = 5 * KM
        d.ellipse((t[0] - r, t[1] - r, t[0] + r, t[1] + r), fill=(255, 70, 50, 75), outline=(255, 90, 70, 255), width=6)
        fim = (t[0] + 13 * KM * math.cos(math.radians(45)), t[1] + 13 * KM * math.sin(math.radians(45)))
        d.line((t, fim), fill=(255, 150, 20, 215), width=44)
        rotulo(d, fim, "13 km · Besuk Kobokan", "#FACC15", 40, -230, 34)
        rotulo(d, (t[0] - r, t[1]), "raio de 5 km", "#ff9d90", 36, -190, -60)
    else:
        for nm, lon, lat, dx in (("Lumajang", 113.224, -8.133, -90), ("Pronojiwo", 112.944, -8.214, -40), ("Candipuro", 113.060, -8.190, 20)):
            p = xy(lon, lat); d.ellipse((p[0] - 12, p[1] - 12, p[0] + 12, p[1] + 12), fill="white", outline="black", width=4)
            rotulo(d, p, nm, s=36, dx=dx, dy=26)
    d.polygon([(t[0], t[1] - 30), (t[0] - 28, t[1] + 20), (t[0] + 28, t[1] + 20)], fill=(255, 60, 40, 255), outline="white")
    rotulo(d, t, "SEMERU 3.676 m", s=44, dx=-190, dy=-110)
    d.text((40, 1235), "esquema aproximado · relevo NASA/METI ASTER GDEM" if zona else "relevo NASA/METI ASTER GDEM", font=F(24), fill="white", stroke_width=3, stroke_fill="black")
    Image.alpha_composite(im, c).convert("RGB").save(D / f"{nome}.jpg", quality=92)


mapa("mapa_local", False); mapa("mapa_zona", True)
nomes = ["capa", "fluxo", "vila", "r_2025", "r_2025b", "r_jul25", "r_cratera", "r_lumajang", "r_2021", "mapa_local", "mapa_zona"]
S = Image.new("RGB", (360 * 6, 640 * 2))
for k, n in enumerate(nomes):
    S.paste(Image.open(D / f"{n}.jpg").resize((360, 640)), ((k % 6) * 360, (k // 6) * 640))
S.save(D / "folha_telas.jpg", quality=85)
