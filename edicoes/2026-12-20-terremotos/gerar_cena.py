#!/usr/bin/env python3
"""Gera cena.js para a edição de 20/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/fontes"
DATA = "20/12/2026"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda), mantendo os tempos."""
    tok, W = texto.split(), t["palavras"]
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [n(x) for x in tok], [n(p["w"]) for p in W], autojunk=False).get_opcodes():
        if op == "equal":
            out += [{"w": tok[i1 + k], "t": W[j1 + k]["t"], "f": W[j1 + k]["f"]} for k in range(i2 - i1)]
        elif i2 > i1:
            a = W[j1]["t"] if j2 > j1 else (W[j1 - 1]["f"] if j1 else t["ini"])
            b = W[j2 - 1]["f"] if j2 > j1 else (W[j1]["t"] if j1 < len(W) else a + .3)
            d = (b - a) / (i2 - i1)
            out += [{"w": tok[i1 + k], "t": round(a + k * d, 3), "f": round(a + (k + 1) * d, 3)} for k in range(i2 - i1)]
    return out


ROT = {f["id"]: f.get("legenda") or f["fala"] for f in json.loads((AQUI / "falas.json").read_text())}
for t in T:
    t["palavras"] = roteiro(t, ROT[t["id"]])
FALA = {t["id"]: t for t in T}


def em(fid, palavra, k=1):
    achou = 0
    for p in FALA[fid]["palavras"]:
        if n(palavra) == n(p["w"]):
            achou += 1
            if achou == k:
                return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in FALA[fid]["palavras"]))


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.4, 2)

def carregar(nome):
    return json.loads((BR / nome).read_text())


def hora(ms):
    brasilia = dt.timezone(dt.timedelta(hours=-3))
    return dt.datetime.fromtimestamp(ms / 1000, brasilia).strftime("%d/%m %H:%M")


def lon360(lon):
    return lon % 360


def catalogo(nome):
    eventos = carregar(nome)["features"]
    return sorted(
        (f for f in eventos if f["properties"]["type"] == "earthquake"),
        key=lambda f: f["properties"]["time"],
    )


def pontos(eventos):
    if not eventos:
        return []
    primeiro = eventos[0]["properties"]["time"]
    ultimo = eventos[-1]["properties"]["time"]
    return [
        {
            "p": [round(lon360(lon), 3), round(lat, 3)],
            "m": f["properties"]["mag"] or 0,
            "prof": round(prof, 1),
            "tr": round((f["properties"]["time"] - primeiro) / max(1, ultimo - primeiro), 4),
            "h": hora(f["properties"]["time"]),
        }
        for f in eventos
        for lon, lat, prof in [f["geometry"]["coordinates"]]
    ]


DIA = catalogo("usgs_all_day.geojson")
SEM = catalogo("usgs_4.5_week.geojson")
VAN = "us7000u7bn"
SANDWICH = "us7000u7ci"
EVENTOS = {
    eid: json.loads((OFICIAL / f"{eid}.geojson").read_text())
    for eid in (VAN, SANDWICH)
}
VERM, AM, AZUL = "#ff554a", "#FACC15", "#5ec8ff"


def local(eid):
    lon, lat, _ = EVENTOS[eid]["geometry"]["coordinates"]
    return {"lon": lon360(lon), "lat": lat}


def mag(eid):
    return f"{EVENTOS[eid]['properties']['mag']:.1f}".replace(".", ",")


def prof(eid):
    return EVENTOS[eid]["geometry"]["coordinates"][2]


def pino(eid, nome, a, b, altura=72):
    p = EVENTOS[eid]["properties"]
    profundidade = f"{prof(eid):g}".replace(".", ",")
    return {"nome": nome, "sub": f"M {mag(eid)} · {profundidade} km · {hora(p['time'])} BRT",
            **local(eid), "ini": a, "fim": b, "h": altura}


def k(t, centro, zoom):
    return {"t": round(t, 3), **centro, "zoom": zoom, "pitch": 0}


def onda(eid, a, b, cor, raio):
    return {"id": eid, **local(eid), "ini": a, "fim": b, "cor": cor,
            "raio": raio, "periodo": 2.4}


def contornos(eid):
    dados = json.loads((OFICIAL / f"{eid}_mmi.json").read_text())
    linhas = []
    for f in dados["features"]:
        cor_hex = f["properties"]["color"]
        cor = [int(cor_hex[i:i + 2], 16) for i in (1, 3, 5)]
        segmentos = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "LineString":
            segmentos = [segmentos]
        for segmento in segmentos:
            linhas.append({
                "mmi": f["properties"]["value"], "cor": cor,
                "p": [[round(lon360(lon), 4), round(lat, 4)] for lon, lat in segmento],
            })
    return linhas


def painel(a, b, titulo, numero, dec, cor, unidade, linha, dur=0, inicio=None):
    return {
        "ini": a, "fim": b, "k": titulo, "l": linha,
        "contador": {"de": numero if not dur else 0, "ate": numero, "dec": dec, "ini": a if inicio is None else inicio,
                     "dur": dur or .1, "cor": cor, "unid": unidade},
    }


def itens(a, b, titulo, linhas, rodape=""):
    return {"ini": a, "fim": b, "k": titulo, "l": rodape,
            "itens": [{"t": tempo, "txt": texto} for tempo, texto in linhas]}


origem = ini("f2")
corte_ini = em("f2", "ruptura")
relatos = ini("f3")
intensidade = em("f3", "mapa")
pager = em("f4", "modelo")
buscas = ini("f5")
tsunami = em("f5", "terra")
replicas = ini("f6")
historico = em("f6", "região")
panorama = ini("f7")
atlantico = em("f7", "Atlântico")
semana = ini("f8")
pergunta = ini("f9")
fecho = ini("f10")

mundo = {"lon": 178, "lat": 6}
van = {"lon": 43.25, "lat": 38.82}
abertura = {**van, "lat": 40.8} if CANTO else van
sandwich = {"lon": 332, "lat": -53}
planos = [
    (0, abertura, 6.4, 6.4),
    (origem, van, 7.05, 7.15),
    (relatos, {"lon": 44.5, "lat": 39.4}, 7.1, 7.2),
    (intensidade, van, 8.8, 8.95),
    (buscas, van, 7.5, 7.6),
    (replicas, van, 8.7, 8.8),
    (panorama, mundo, .94, .94),
    (atlantico, sandwich, 3.6, 3.65),
    (semana, mundo, .94, 1.01),
    (pergunta, mundo, .94, .94),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    camera.extend([k(a, centro, z0), k(max(a, b - .04), centro, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": -2, "fim": panorama}, {"ini": atlantico, "fim": semana}]
imagens = []
placas = [{"ini": -2, "fim": corte_ini}, {"ini": buscas, "fim": panorama},
          {"ini": atlantico, "fim": fecho}]
ondas = [onda(VAN, -2, corte_ini, [255, 201, 89], 100),
         onda(SANDWICH, atlantico, semana, [94, 200, 255], 160)]
shake = [{"id": VAN, "ini": intensidade, "fim": buscas,
          "linhas": contornos(VAN), "passo": .10}]
corte = {
    "ini": corte_ini, "fim": relatos, "titulo": "ONDE O TERREMOTO COMEÇOU",
    "max_km": 30, "crosta_km": 31.5, "passo_km": 5, "predios": [],
    "marcas": [{"nome": "REGIÃO DE VAN", "mag": mag(VAN), "prof": prof(VAN),
                "x": 540, "t": corte_ini, "cor": AM}],
}
sequencia = []
for evento in json.loads((OFICIAL / "emsc.geojson").read_text())["features"]:
    p = evento["properties"]
    momento = dt.datetime.fromisoformat(p["time"])
    if p["mag"] >= 2.5 and momento.timestamp() > EVENTOS[VAN]["properties"]["time"] / 1000 + 10:
        sequencia.append({"properties": {"mag": p["mag"], "time": momento.timestamp() * 1000},
                          "geometry": {"coordinates": [p["lon"], p["lat"], p["depth"]]}})
sequencia.sort(key=lambda evento: evento["properties"]["time"])
sismos = [
    {"id": "replicas", "ini": replicas, "fim": historico, "dur": 4, "base": 6,
     "dados": pontos(sequencia), "relogio": "EMSC · ABALOS LOCAIS DE M 2,5+"},
    {"id": "dia", "ini": panorama, "fim": atlantico, "dur": 3.2, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "sem", "ini": semana, "fim": pergunta, "dur": 3.0, "base": 6,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]
pinos = [
    pino(VAN, "REGIÃO DE VAN", origem, corte_ini, 65),
    {"nome": "VAN", "sub": "Relatos de tremor", "lon": 43.38, "lat": 38.4942,
     "ini": relatos, "fim": intensidade, "h": 55},
    {"nome": "EREVAN", "lon": 44.51, "lat": 40.18, "ini": relatos, "fim": intensidade, "h": 55},
    {"nome": "EPICENTRO", **local(VAN), "ini": intensidade, "fim": buscas, "h": 57},
    {"nome": "REGIÃO DE VAN", **local(VAN), "ini": buscas, "fim": replicas, "h": 57},
    {"nome": "VAN · 23/10/2011", "sub": "M 7,1", "lon": 43.51, "lat": 38.72,
     "ini": historico, "fim": panorama, "h": 64},
    pino(SANDWICH, "SANDWICH DO SUL", atlantico, semana, 64),
]
hero = [{
    "ini": -1, "fim": origem,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:106px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:68px;margin-top:16px">MAGNITUDE {mag(VAN)}</div>'
            '<div class="t4">Região de Van, Turquia · USGS</div>',
}]

paineis = [
    itens(origem, corte_ini, "QUANDO O SOLO TREMEU",
          [(origem, "19/12 · 18h36 em Brasília"), (em("f2", "00h36"), "20/12 · 00h36 na Turquia")]),
    painel(relatos, intensidade, "RELATOS DE TREMOR", 12, 0, AZUL,
           "RELATOS", "USGS · Did You Feel It?"),
    itens(intensidade, ini("f4"), "SHAKEMAP · VAN",
          [(intensidade, "Intensidade estimada"), (em("f3", "8"), "Até VIII perto do epicentro")],
          "USGS · Escala Mercalli modificada"),
    itens(ini("f4"), pager, "MAGNITUDE E INTENSIDADE",
          [(ini("f4"), "Magnitude · tamanho do abalo"),
           (em("f4", "Intensidade"), "Intensidade · tremor em cada local")]),
    painel(pager, buscas, "PAGER AMARELO · ESTIMATIVA", 44, 0, AM,
           "MIL PESSOAS", "Exposição estimada a tremor muito forte ou severo"),
    itens(buscas, tsunami, "VERIFICAÇÃO EM CAMPO",
          [(buscas, "Equipes turcas mobilizadas")], "Sem balanço confirmado de danos e vítimas"),
    itens(tsunami, replicas, "EPICENTRO EM TERRA",
          [(tsunami, "Sem boletim de tsunami para este evento")], "Consulta · tsunami.gov"),
    itens(replicas, historico, "ABALOS APÓS O TERREMOTO",
          [(replicas, "Sequência perto do epicentro"), (em("f6", "3,6"), "M 3,6 · 19h17 BRT")], "EMSC · 19/12"),
    itens(historico, panorama, "HISTÓRICO DO LAGO VAN",
          [(historico, "23/10/2011 · Magnitude 7,1")], "USGS"),
    painel(panorama, atlantico, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · 19 a 20/12 · Coleta às 04h BRT", dur=1.0),
    painel(atlantico, semana, "ATLÂNTICO SUL · 19/12", 5.8, 1, AZUL,
           "MAGNITUDE", "USGS · Região das ilhas Sandwich do Sul"),
    painel(semana, pergunta, "MUNDO · ÚLTIMOS 7 DIAS", len(SEM), 0, "#fff",
           "DE M 4,5 OU MAIS", "USGS · 13 a 20/12 · Maior: Japão, dia 18", dur=1.0),
    itens(pergunta, fecho, "COMO ESTÁ O CLIMA NA SUA CIDADE?", []),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, corte_ini, "USGS · us7000u7bn · Ondas sísmicas esquemáticas"),
        (corte_ini, relatos, "USGS · Profundidade: 10 km · Corte esquemático"),
        (relatos, intensidade, "USGS · Relatos de percepção"),
        (intensidade, pager, "USGS ShakeMap · Intensidade estimada"),
        (pager, buscas, "USGS PAGER · Estimativa de exposição"),
        (buscas, tsunami, "AFAD · Declaração do Ministério do Interior"),
        (tsunami, replicas, "NOAA · tsunami.gov"),
        (replicas, historico, "EMSC · Catálogo sísmico regional"),
        (historico, panorama, "USGS · Terremoto de Van de 2011"),
        (panorama, pergunta, "USGS · Catálogo global / Placas PB2002"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"van", "erevan", "turquia", "armenia", "sandwich", "epicentro",
         "tsunami", "inema", "inemaclub", "cidade", "brasilia"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or (AM if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        nxt = len(t["palavras"][i + 1]["w"]) if i + 1 < len(t["palavras"]) else 0
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1 or sum(len(b["w"]) + 1 for b in bloco) + nxt > 18:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(a["fim"] + .16, b["ini"])

C = {
    "layout": "canto" if CANTO else "avatar" if AVATAR else "cheio",
    "padding_baixo": 640 if CANTO else 820, "padding_topo": 0 if AVATAR else 200,
    "duracao": DUR, "marca": "INEMA · TERREMOTOS", "selo": f"USGS · {DATA}",
    "camera": camera, "sat": sat, "vetor": vetor, "imagens": imagens, "repetir": True,
    "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta,
    "fontes": fontes, "legenda": legenda, "sismos": sismos, "ondas": ondas,
    "shake": shake, "placas": placas, "corte": corte,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s · {len(legenda)} blocos de legenda · {len(shake)} ShakeMaps")
