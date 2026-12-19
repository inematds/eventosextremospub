#!/usr/bin/env python3
"""Gera cena.js para a edição de 19/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/detalhes"
DATA = "19/12/2026"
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
JAPAO = "us7000u727"
ARGENTINA = "us7000u76t"
POSTERIOR = "us7000u75d"
EVENTOS = {
    JAPAO: carregar(f"{JAPAO}.geojson"),
    ARGENTINA: carregar(f"{ARGENTINA}.geojson"),
    POSTERIOR: next(f for f in DIA if f["id"] == POSTERIOR),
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
abertura_fim = min(5.8, origem - .3)
localizacao = max(abertura_fim + .1, em("f1", "epicentro"))
corte_ini = em("f2", "começou")
intensidade = ini("f3")
betsukai = em("f3", "Betsukai")
tsunami = ini("f4")
fim_ameaca = em("f4", "10h33")
danos = ini("f5")
impacto = em("f5", "modelo")
posterior = ini("f6")
aviso = em("f6", "agência")
historia = em("f6", "1963")
argentina = ini("f7")
panorama = ini("f8")
semana = em("f8", "12")
pergunta = ini("f9")
fecho = ini("f10")

mundo = {"lon": 178, "lat": 6}
hokkaido = {"lon": 145.9, "lat": 43.8}
hokkaido_abertura = {**hokkaido, "lat": 46.3} if CANTO else hokkaido
norte_japao = {"lon": 142.7, "lat": 40.6}

planos = [
    (0, hokkaido_abertura, 5.15, 5.15),
    (abertura_fim, hokkaido, 5.15, 5.35),
    (origem, hokkaido, 5.35, 5.55),
    (corte_ini, hokkaido, 5.55, 5.55),
    (intensidade, hokkaido, 5.95, 6.05),
    (tsunami, norte_japao, 4.85, 4.85),
    (danos, hokkaido, 5.3, 5.3),
    (posterior, hokkaido, 6.15, 6.15),
    (aviso, norte_japao, 4.85, 4.85),
    (argentina, ARGENTINA, 5.7, 6.15),
    (panorama, mundo, .94, 1.02),
    (pergunta, mundo, .94, .94),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    coord = local(centro) if isinstance(centro, str) else centro
    camera.extend([k(a, coord, z0), k(max(a, b - .04), coord, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": -2, "fim": panorama}]
imagens = [{"src": sat["base"], "bbox": sat["bbox"], "ini": -2, "fim": abertura_fim,
            "tint": [175, 183, 192], "alfa": .30}]
placas = [{"ini": -2, "fim": corte_ini}, {"ini": tsunami, "fim": fecho}]
ondas = [onda(JAPAO, -2, corte_ini, [255, 201, 89], 155)]
shake = [{"id": JAPAO, "ini": intensidade, "fim": tsunami,
          "linhas": contornos(JAPAO), "passo": .23}]
corte = {
    "ini": corte_ini, "fim": intensidade, "titulo": "ONDE O TERREMOTO COMEÇOU",
    "max_km": 120, "crosta_km": 20, "passo_km": 20, "predios": [],
    "marcas": [{"nome": "HOKKAIDO · JAPÃO", "mag": mag(JAPAO), "prof": prof(JAPAO),
                "x": 540, "t": corte_ini, "cor": AM}],
}
sismos = [
    {"id": "dia", "ini": panorama, "fim": semana, "dur": 3.2, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "sem", "ini": semana, "fim": pergunta, "dur": 3.0, "base": 6,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]
pinos = [
    {"nome": "EPICENTRO NO PACÍFICO",
     **local(JAPAO), "ini": -1, "fim": abertura_fim, "h": 78},
    pino(JAPAO, "A LESTE DE HOKKAIDO", localizacao, corte_ini),
    {"nome": "BETSUKAI", "sub": "Intensidade 5 forte · Escala JMA",
     "lon": 145.117, "lat": 43.394, "ini": betsukai, "fim": tsunami, "h": 55},
    {"nome": "EPICENTRO", **local(JAPAO), "ini": tsunami, "fim": danos, "h": 48},
    pino(POSTERIOR, "AO LARGO DE SHIKOTAN", posterior, aviso, 55),
    pino(ARGENTINA, "A OESTE DE EL AGUILAR", argentina, panorama, 68),
]
hero = [{
    "ini": -1, "fim": abertura_fim,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:106px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:68px;margin-top:16px">MAGNITUDE {mag(JAPAO)}</div>'
            '<div class="t4">A leste de Hokkaido, Japão · USGS</div>',
}]

paineis = [
    itens(abertura_fim, origem, "18/12 · NORTE DO JAPÃO",
          [(abertura_fim, "Tremor de magnitude 7,1"),
           (localizacao, "Epicentro ao largo de Hokkaido")]),
    itens(origem, corte_ini, "18/12 · A LESTE DE HOKKAIDO",
          [(origem, "09h54 em Brasília"), (em("f2", "Japão"), "21h54 no Japão")]),
    itens(intensidade, betsukai, "SHAKEMAP · HOKKAIDO",
          [(intensidade, "Intensidade estimada")], "Contornos USGS · Mercalli modificada"),
    itens(betsukai, tsunami, "MEDIÇÃO NO JAPÃO",
          [(betsukai, "Betsukai · 5 forte")], "Intensidade observada · Escala JMA"),
    itens(tsunami, danos, "BOLETIM DE TSUNAMI · 18/12",
          [(em("f4", "10h03"), "10h03 · Ameaça comunicada"),
           (fim_ameaca, "10h33 · Ameaça encerrada")], "Centro do Pacífico / NOAA · Horário de Brasília"),
    itens(danos, impacto, "BALANÇO DOS BOMBEIROS",
          [(danos, "Sem relatos de danos ou vítimas")], "3.º informe · 18/12 às 23h20 no Japão"),
    itens(impacto, posterior, "PAGER AMARELO · ESTIMATIVA",
          [(impacto, "Perdas econômicas")], "Modelo automático do USGS"),
    itens(posterior, aviso, "ABALO POSTERIOR · 18/12",
          [(posterior, "M 4,4 · Perto de Shikotan")], "USGS · 16h37 BRT"),
    itens(aviso, historia, "AVISO SÍSMICO NO JAPÃO",
          [(aviso, "Atenção a possíveis novos abalos")], "Agência Meteorológica do Japão · 19/12 às 00h15 locais"),
    itens(historia, argentina, "HISTÓRICO DA REGIÃO",
          [(historia, "1963 · Mw 7,0 e Mw 8,5"),
           (em("f6", "18"), "18 horas entre os dois abalos")], "Agência Meteorológica do Japão · Sudeste de Iturup"),
    painel(argentina, panorama, "ARGENTINA · 18/12", 5.1, 1, AM,
           "MAGNITUDE", "USGS · 19h38 BRT · 202,8 km de profundidade"),
    painel(panorama, semana, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · 18 a 19/12 · Coleta às 04h BRT",
           dur=1.0, inicio=max(panorama, em("f8", "206") - 1)),
    painel(semana, pergunta, "MUNDO · ÚLTIMOS 7 DIAS", len(SEM), 0, "#fff",
           "DE M 4,5 OU MAIS", "USGS · 12 a 19/12 · Maior: Hokkaido, M 7,1",
           dur=1.0, inicio=max(semana, em("f8", "119") - 1)),
    itens(pergunta, fecho, "COMO ESTÁ O CLIMA NA SUA CIDADE?", []),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, corte_ini, "USGS · us7000u727 · Ondas sísmicas esquemáticas"),
        (corte_ini, intensidade, "USGS · Profundidade 79,744 km · Corte esquemático"),
        (intensidade, betsukai, "USGS ShakeMap · Intensidade estimada"),
        (betsukai, tsunami, "JMA · Intensidade local observada / USGS · Contornos"),
        (tsunami, danos, "NOAA / PTWC · Boletins 1 e 2 · tsunami.gov"),
        (danos, impacto, "Agência de Gestão de Incêndios e Desastres do Japão"),
        (impacto, posterior, "USGS PAGER · Estimativa automática"),
        (posterior, aviso, "USGS · us7000u75d"),
        (aviso, argentina, "Agência Meteorológica do Japão"),
        (argentina, panorama, "USGS · us7000u76t"),
        (panorama, pergunta, "USGS · Catálogo global / Placas PB2002"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"hokkaido", "betsukai", "japao", "argentina", "shikotan", "epicentro",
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
