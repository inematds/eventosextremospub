#!/usr/bin/env python3
"""Gera cena.js para a edição de 27/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
DATA = "27/12/2026"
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
CHILE = "us7000u8nl"
CHINA = "us7000u8mq"
AMBON = "us7000u8rs"
BANDA = "us7000u8pf"
COPIAPO = "us7000u83i"
H1918 = "iscgem913362"
EVENTOS = {eid: carregar(f"{eid}.geojson") for eid in (CHILE, CHINA, AMBON)}
EVENTOS[BANDA] = next(e for e in DIA if e["id"] == BANDA)
EVENTOS[COPIAPO] = next(e for e in SEM if e["id"] == COPIAPO)
EVENTOS[H1918] = next(e for e in carregar("chile-historico.geojson")["features"] if e["id"] == H1918)
# conferência do texto falado contra os feeds coletados
MAXD = max(DIA, key=lambda f: f["properties"]["mag"] or 0)
assert (len(DIA), len(SEM), MAXD["id"]) == (200, 85, BANDA), (len(DIA), len(SEM), MAXD["id"])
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
    profundidade = f"{round(prof(eid), 1):g}".replace(".", ",")
    return {"nome": nome, "sub": f"M {mag(eid)} · {profundidade} km · {hora(p['time'])} BRT",
            **local(eid), "ini": a, "fim": b, "h": altura}


def k(t, centro, zoom):
    return {"t": round(t, 3), **centro, "zoom": zoom, "pitch": 0}


def onda(eid, a, b, cor, raio):
    return {"id": eid, **local(eid), "ini": a, "fim": b, "cor": cor,
            "raio": raio, "periodo": 2.4}


def contornos(nome):
    dados = carregar(nome)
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
corte_ini = ini("f3")
intensidade = ini("f4")
cidades = em("f4", "Chañaral")
taltal = em("f4", "Taltal")
tsunami = ini("f5")
danos = em("f5", "defesa")
antes = ini("f6")
historico = em("f6", "Atacama")
china = ini("f7")
panorama = ini("f8")
conta24 = em("f8", "200") - 1.0
banda = em("f8", "5,5") - .3
fundo = em("f8", "639") - 1.0
ambon = ini("f9")
semana = ini("f10")
conta7 = em("f10", "85") - 1.0
pergunta = ini("f11")
fecho = ini("f12")

mundo = {"lon": 178, "lat": 4}
chile = local(CHILE)
costa = {"lon": 289.4, "lat": -26.45}
abertura = {**chile, "lat": chile["lat"] + (1.5 if CANTO else -.2)}
planos = [
    (0, abertura, 5.6, 5.6),
    (origem, chile, 7.3, 7.45),
    (intensidade, costa, 7.0, 7.1),
    (tsunami, chile, 6.4, 6.5),
    (antes, {"lon": 289.5, "lat": -27.2}, 6.5, 6.6),
    (china, local(CHINA), 4.6, 4.75),
    (panorama, mundo, .94, .94),
    (banda, local(BANDA), 4.6, 4.75),
    (ambon, local(AMBON), 7.1, 7.2),
    (semana, mundo, .94, .98),
    (pergunta, mundo, .94, .94),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    camera.extend([k(a, centro, z0), k(max(a, b - .04), centro, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": -2, "fim": panorama}, {"ini": banda, "fim": semana}]
# O relevo do atlas dá referência no interior. Os contornos vetoriais
# ficam nítidos acima dele.
relevo = [{"ini": -2, "fim": china, "src": sat["base"], "bbox": [180, -85.051129, 540, 85.051129],
           "tint": [150, 175, 190], "alfa": .32},
          {"ini": china, "fim": panorama, "src": sat["base"], "bbox": sat["bbox"],
           "tint": [150, 175, 190], "alfa": .42}]
placas = [{"ini": -2, "fim": china}, {"ini": panorama, "fim": fecho}]
ondas = [
    onda(CHILE, -2, corte_ini, [255, 201, 89], 125),
    onda(CHILE, intensidade, cidades, [255, 201, 89], 145),
    onda(CHILE, tsunami, antes, [255, 201, 89], 120),
    onda(H1918, historico, china, [255, 85, 74], 190),
    onda(CHINA, china, panorama, [255, 201, 89], 200),
    onda(BANDA, banda, ambon, [94, 200, 255], 220),
]
shake = [{"id": AMBON, "ini": ambon, "fim": semana,
          "linhas": contornos("us7000u8rs-mmi.json"), "passo": .30}]
corte = {
    "ini": corte_ini, "fim": intensidade, "titulo": "ONDE O TERREMOTO COMEÇOU",
    "max_km": 60, "crosta_km": 40, "passo_km": 10, "predios": [],
    "marcas": [{"nome": "USGS", "mag": mag(CHILE), "prof": prof(CHILE), "x": 370,
                "t": em("f3", "americano"), "cor": AM},
               {"nome": "REDE CHILENA", "mag": "5,0", "prof": 44, "x": 760,
                "t": em("f3", "chilena"), "cor": AZUL}],
}
tremor = [{"ini": .15, "dur": 1.3, "amp": 10}]
sismos = [
    {"id": "dia", "ini": panorama, "fim": banda, "dur": 3.2, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "sem", "ini": semana, "fim": pergunta, "dur": 3.0, "base": 6,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]


def cidade(nome, grau, lon, lat, a, b, h):
    return {"nome": nome, "sub": f"Intensidade {grau}", "lon": lon360(lon), "lat": lat, "ini": a, "fim": b, "h": h}


pinos = [
    {"nome": "CHAÑARAL · CHILE", **chile, "ini": -2, "fim": origem, "h": 55},
    pino(CHILE, "EPICENTRO · USGS", origem, corte_ini, 62),
    {"nome": "EPICENTRO", **chile, "ini": intensidade, "fim": cidades, "h": 55},
    cidade("CHAÑARAL", "V", -70.62, -26.35, cidades, tsunami, 55),
    cidade("CALDERA", "V", -70.82, -27.07, em("f4", "Caldera"), tsunami, 95),
    cidade("COPIAPÓ", "V", -70.33, -27.37, em("f4", "Copiapó"), tsunami, 25),
    cidade("TALTAL", "III", -70.48, -25.41, taltal, tsunami, 55),
    {"nome": "EPICENTRO NA COSTA", **chile, "ini": tsunami, "fim": antes, "h": 60},
    {"nome": "SUL DE COPIAPÓ", "sub": "23/12 · M 5,0 (CSN)", "lon": lon360(-70.203), "lat": -28.013,
     "ini": antes, "fim": china, "h": 60},
    {"nome": "ATACAMA · 1918", "sub": "04/12/1918 · M 8,0", **local(H1918),
     "ini": historico, "fim": china, "h": 70},
    {"nome": "LUXIAN · SICHUAN", "sub": "26/12 · 05h58 BRT", **local(CHINA), "ini": china, "fim": panorama, "h": 64},
    pino(BANDA, "INDONÉSIA", banda, ambon, 64),
    pino(AMBON, "PERTO DE AMBON", ambon, semana, 64),
]
hero = [{
    "ini": -1, "fim": origem,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:106px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="color:#FACC15;font-size:77px;margin-top:16px">MAGNITUDE {mag(CHILE)}</div>'
            '<div class="t4">Costa norte do Chile · 26/12<br>Sentido em 2 regiões</div>',
}]

paineis = [
    itens(origem, corte_ini, "CHAÑARAL · ATACAMA · CHILE",
          [(origem, "26/12 · 11h57"), (em("f2", "19"), "A 19 km de Chañaral")], "Mesmo horário em Brasília e no Chile"),
    itens(intensidade, cidades, "O QUE CADA MEDIDA MOSTRA",
          [(intensidade, "Magnitude · tamanho do abalo"),
           (em("f4", "Intensidade"), "Intensidade · tremor no local")]),
    itens(cidades, tsunami, "INTENSIDADE POR CIDADE",
          [(cidades, "V · Chañaral, Caldera, Copiapó"), (taltal, "III · Taltal")], "Senapred · escala Mercalli"),
    itens(tsunami, antes, "CHILE · ATÉ O FECHAMENTO",
          [(tsunami, "Sem condições para tsunami"), (danos, "Danos em avaliação"),
           (em("f5", "vítimas"), "Vítimas: sem confirmação")], "SHOA (Marinha) e Senapred"),
    painel(antes, historico, "AO SUL DE COPIAPÓ · 23/12", 5.0, 1, AZUL, "MAGNITUDE", "Rede chilena (CSN) · No USGS, 4,9"),
    painel(historico, china, "ATACAMA · 04/12/1918", 8.0, 1, VERM, "MAGNITUDE", "Catálogo histórico USGS / ISC-GEM"),
    itens(china, panorama, "SICHUAN · CHINA · 26/12",
          [(em("f7", "ferrovia"), "Trens parados para inspeção"), (em("f7", "4,5"), "M 4,5 · rede chinesa"),
           (em("f7", "5,1"), "M 5,1 · USGS")], "Tremor a 10 km de profundidade"),
    itens(panorama, conta24, "MUNDO · 24 HORAS", [(panorama, "Até 27/12 · 04h")], "USGS · horário de Brasília"),
    painel(conta24, banda, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · 26 a 27/12 · Coleta às 04h BRT", dur=1.0),
    painel(banda, fundo, "INDONÉSIA · 26/12", EVENTOS[BANDA]["properties"]["mag"], 1, AZUL,
           "MAGNITUDE", "USGS · o mais forte das 24 horas"),
    painel(fundo, ambon, "INDONÉSIA · MAGNITUDE 5,5", int(prof(BANDA)), 0, AZUL,
           "KM DE PROFUNDIDADE", "USGS · o mais forte das 24 horas", dur=1.0),
    itens(ambon, semana, "PERTO DE AMBON · INDONÉSIA",
          [(ambon, "M 5,4 · 27/12 · 01h03 BRT"), (em("f9", "10"), "Só 10 km de profundidade")],
          "ShakeMap USGS · intensidade estimada"),
    itens(semana, conta7, "MUNDO · 7 DIAS", [(semana, "De 20 a 27/12")], "USGS"),
    painel(conta7, pergunta, "MUNDO · ÚLTIMOS 7 DIAS", len(SEM), 0, "#fff",
           "DE M 4,5 OU MAIS", "USGS · 20 a 27/12", dur=1.0),
    itens(pergunta, fecho, "", [(pergunta, "Como está o clima na sua cidade?")]),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, origem, "USGS, CSN e Senapred · Ondas sísmicas esquemáticas"),
        (origem, corte_ini, "USGS · us7000u8nl | CSN · 19 km a noroeste de Chañaral"),
        (corte_ini, intensidade, "USGS · 35 km | CSN, Univ. do Chile · 44 km · Camadas ilustrativas"),
        (intensidade, tsunami, "Senapred, via imprensa chilena · Intensidade por cidade"),
        (tsunami, antes, "SHOA e Senapred, via imprensa chilena · 26/12"),
        (antes, historico, "CSN · Universidade do Chile · 23/12"),
        (historico, china, "USGS / ISC-GEM · iscgem913362"),
        (china, panorama, "Ferrovia de Chengdu, via The Paper · CENC · USGS us7000u8mq"),
        (panorama, banda, "USGS · Catálogo global de 24 h"),
        (banda, ambon, "USGS · us7000u8pf · Ondas esquemáticas"),
        (ambon, semana, "USGS · us7000u8rs · ShakeMap · Intensidade estimada"),
        (semana, pergunta, "USGS · Catálogo semanal · Placas PB2002"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"chanaral", "caldera", "copiapo", "taltal", "atacama", "chile", "china", "sichuan", "indonesia", "ambon",
         "epicentro", "tsunami", "inema", "inemaclub", "cidade", "brasilia", "nazca", "v", "iii"}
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
    "duracao": DUR, "marca": "INEMA · TERREMOTOS", "selo": f"EDIÇÃO · {DATA}",
    "camera": camera, "sat": sat, "vetor": vetor, "imagens": relevo, "repetir": True,
    "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta,
    "fontes": fontes, "legenda": legenda, "sismos": sismos, "ondas": ondas,
    "shake": shake, "placas": placas, "corte": corte, "tremor": tremor,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s · {len(legenda)} blocos de legenda · {len(shake)} ShakeMaps")
