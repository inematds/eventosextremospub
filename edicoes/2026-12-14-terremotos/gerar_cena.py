#!/usr/bin/env python3
"""Gera cena.js para a edição de 14/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/detalhes"
DATA = "14/12/2026"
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
DIA_45 = [f for f in DIA if (f["properties"]["mag"] or 0) >= 4.5]
CHINA = "us7000u61t"
HISTORICO = "us7000ljvg"
DORSAL = "us6000uh7x"
EVENTOS = {
    CHINA: json.loads((OFICIAL / f"{CHINA}.json").read_text()),
    DORSAL: json.loads((OFICIAL / f"{DORSAL}.json").read_text()),
    HISTORICO: {
        "geometry": {"coordinates": [102.8272, 35.7432, 10]},
        "properties": {"mag": 5.9},
    },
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


abertura_fim = 5.0
origem = ini("f2")
brasilia = em("f2", "Brasília")
medicoes = em("f2", "rede")
corte_ini = ini("f3")
sentido = em("f3", "Baiyin")
lanzhou = em("f3", "Lanzhou")
dingxi = em("f3", "Dingxi")
intensidade = ini("f4")
impacto = em("f4", "modelo")
replicas = ini("f5")
replicas_contador = max(replicas, em("f5", "47") - 1)
tsunami = em("f5", "terremoto")
historia = ini("f6")
panorama = ini("f7")
dia_contador = max(panorama, em("f7", "217") - 1)
dia45 = max(panorama + 1.4, em("f7", "17") - 0.75)
semana = ini("f8")
semana_contador = max(semana, em("f8", "104") - 1)
dorsal = em("f8", "maior")
pergunta = ini("f9")
fecho = ini("f10")
mundo = {"lon": 178, "lat": 2}
asia = {"lon": 108, "lat": 36}
gansu = {"lon": 104.8, "lat": 35.95}
passado = {"lon": 104, "lat": 35.8}

# Satélite para o panorama. O zoom regional usa a base vetorial.
planos = [
    (0, CHINA, 5.2, 5.65),
    (origem, CHINA, 6.05, 6.65),
    (corte_ini, CHINA, 5.2, 5.2),
    (sentido, gansu, 6.8, 7.15),
    (intensidade, CHINA, 7.75, 8.0),
    (replicas, CHINA, 7.5, 7.8),
    (tsunami, asia, 4.85, 4.85),
    (historia, passado, 6.8, 7.1),
    (panorama, mundo, .94, 1.02),
    (semana, mundo, .94, 1.02),
    (dorsal, DORSAL, 3.65, 3.9),
    (pergunta, asia, 1.4, 1.4),
    (fecho, asia, 1.4, 1.4),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    coord = local(centro) if isinstance(centro, str) else centro
    camera.extend([k(a, coord, z0), k(max(a, b - .04), coord, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": -2, "fim": panorama}, {"ini": dorsal - .2, "fim": pergunta}]
imagens = [
    {"src": sat["base"], "bbox": sat["bbox"], "ini": -2, "fim": origem + .8,
     "tint": [175, 183, 192], "alfa": .46},
    {"src": sat["base"], "bbox": sat["bbox"], "ini": origem, "fim": panorama,
     "tint": [175, 183, 192], "alfa": .25},
]
placas = [{"ini": -2, "fim": corte_ini}, {"ini": tsunami, "fim": fecho}]
ondas = [
    onda(CHINA, -2, corte_ini, [255, 201, 89], 125),
    onda(DORSAL, dorsal, pergunta, [94, 200, 255], 275),
]
shake = [{"id": CHINA, "ini": intensidade, "fim": replicas,
          "linhas": contornos(CHINA), "passo": .23}]
corte = {
    "ini": corte_ini, "fim": sentido, "titulo": "ONDE O TERREMOTO COMEÇOU",
    "max_km": 60, "crosta_km": 48, "passo_km": 10,
    "predios": [[215, 60, 62], [285, 45, 81], [780, 68, 58], [870, 46, 74]],
    "marcas": [{"nome": "GANSU · CHINA", "mag": mag(CHINA), "prof": prof(CHINA),
                "x": 530, "t": corte_ini, "cor": AM}],
}
sismos = [
    {"id": "dia", "ini": panorama, "fim": dia45, "dur": 3.2, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": dia45, "fim": semana, "dur": 1.2, "base": 7,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M 4,5+"},
    {"id": "sem", "ini": semana, "fim": dorsal, "dur": 2.5, "base": 6,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]
pinos = [
    {"nome": "GANSU · CHINA", "sub": "Epicentro segundo o USGS",
     **local(CHINA), "ini": -1, "fim": origem, "h": 70},
    pino(CHINA, "PERTO DE DINGXI · CHINA", origem, corte_ini, 94),
    {"nome": "EPICENTRO · USGS", **local(CHINA), "ini": sentido, "fim": intensidade, "h": 63},
    *[
        {"nome": nome, "lon": lon, "lat": lat, "ini": a, "fim": intensidade, "h": 40}
        for nome, lon, lat, a in (
            ("BAIYIN", 104.2, 36.5, sentido),
            ("LANZHOU", 103.9, 36.0, lanzhou),
            ("DINGXI", 104.6, 35.6, dingxi),
        )
    ],
    {"nome": "EPICENTRO · USGS", **local(CHINA), "ini": replicas, "fim": historia, "h": 70},
    {"nome": "JISHISHAN · GANSU", "sub": "18/12/2023 · M 5,9 · 10 km",
     **local(HISTORICO), "ini": historia, "fim": panorama, "h": 115},
    pino(DORSAL, "DORSAL ÍNDICO-ANTÁRTICA", dorsal, pergunta, 85),
]
hero = [{
    "ini": -1, "fim": abertura_fim,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:110px">TERREMOTO<br>GRANDE</div>'
            '<div class="t2" style="font-size:65px;margin-top:16px">61 VÍTIMAS NA CHINA</div>'
            '<div class="t4">Gansu · Balanço das 13h locais</div>',
}]

paineis = [
    itens(abertura_fim, origem, "BALANÇO CONFIRMADO · GANSU E NINGXIA",
          [(abertura_fim, "61 vítimas"),
           (max(abertura_fim, em("f1", "121")), "121 feridos")],
          "Autoridades locais · 14/12, às 13h na China"),
    itens(origem, medicoes, "HUINING · NOROESTE DA CHINA",
          [(origem, "14/12 · 05h13 na China"), (brasilia, "13/12 · 18h13 em Brasília")]),
    itens(medicoes, corte_ini, "MEDIÇÕES DO MESMO TERREMOTO",
          [(medicoes, "M 5,8 · Rede sísmica chinesa"),
           (em("f2", "Serviço"), "M 5,4 · USGS")]),
    itens(sentido, intensidade, "ONDE O ABALO FOI SENTIDO",
          [(sentido, "Forte em Baiyin"),
           (lanzhou, "Sentido em Lanzhou e Dingxi")],
          "Instituto Sísmico de Gansu"),
    itens(intensidade, impacto, "SHAKEMAP · HUINING",
          [(intensidade, "Intensidade estimada")],
          "Contornos USGS · Escala Mercalli modificada"),
    painel(impacto, replicas, "PAGER AMARELO · ESTIMATIVA", 44, 0, AM,
           "MIL PESSOAS", "Exposição aproximada a tremor forte · USGS"),
    painel(replicas, tsunami, "INSTITUTO SÍSMICO DE GANSU", 47, 0, AM,
           "RÉPLICAS", "Até as 08h locais de 14/12", dur=1.0, inicio=replicas_contador),
    itens(tsunami, historia, "EPICENTRO EM TERRA",
          [(tsunami, "Sem boletim para Gansu na consulta")], "NOAA · tsunami.gov"),
    itens(historia, panorama, "OUTRO TERREMOTO EM GANSU",
          [(historia, "Jishishan · 18/12/2023")], "Histórico · GDACS/ECHO"),
    painel(panorama, dia45, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · 13 a 14/12 · Coleta às 04h BRT", dur=1.0, inicio=dia_contador),
    painel(dia45, semana, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA_45), 0, VERM,
           "DE M 4,5 OU MAIS", "Linhas laranja · Limites das placas", dur=.75),
    painel(semana, dorsal, "MUNDO · ÚLTIMOS 7 DIAS", len(SEM), 0, "#fff",
           "DE M 4,5 OU MAIS", "USGS · 07 a 14/12 · Horário de Brasília", dur=1.0, inicio=semana_contador),
    itens(dorsal, pergunta, "PANORAMA · 07 A 14/12",
          [(dorsal, "Maior do período · M 5,9")], "USGS · Dorsal Índico-Antártica Ocidental"),
    itens(pergunta, fecho, "COMO ESTÁ O CLIMA NA SUA CIDADE?", []),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, origem, "Autoridades de Huining e Xiji via Xinhua · Epicentro USGS"),
        (origem, corte_ini, "Rede sísmica chinesa (CENC) · USGS · Ondas esquemáticas"),
        (corte_ini, sentido, "USGS e CENC · Corte esquemático · Crosta aproximada"),
        (sentido, intensidade, "Instituto Sísmico de Gansu · Informe das 06h42 locais"),
        (intensidade, impacto, "USGS ShakeMap · Intensidade estimada · us7000u61t"),
        (impacto, replicas, "USGS PAGER · Estimativa de exposição · us7000u61t"),
        (replicas, tsunami, "Instituto Sísmico de Gansu · Informe das 09h25 locais"),
        (tsunami, historia, "Consulta em 14/12 · NOAA / tsunami.gov"),
        (historia, panorama, "GDACS / ECHO · Terremoto de 18/12/2023"),
        (panorama, dorsal, "USGS · Feed público global · Limites de placas PB2002"),
        (dorsal, pergunta, "USGS · us6000uh7x · Ondas esquemáticas"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"gansu", "huining", "baiyin", "lanzhou", "dingxi", "china", "jishishan",
         "indico", "antartida", "hipocentro", "epicentro", "replicas", "tsunami",
         "inema", "inemaclub", "cidade", "brasilia"}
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
