#!/usr/bin/env python3
"""Gera cena.js para a edição de 07/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/detalhes"
DATA = "07/12/2026"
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
SEM_60 = sorted(
    (f for f in SEM if (f["properties"]["mag"] or 0) >= 6),
    key=lambda f: -f["properties"]["mag"],
)
PAPUA, INDONESIA, CALEDONIA, FIJI, DORSAL, TOSYA, CHIAPAS = (
    "us6000ug3j", "us6000ug4r", "us6000ug3n", "us6000ufsm", "us6000ufvn",
    "us6000ufap", "us6000uei4",
)
EVENTOS = {
    eid: json.loads((OFICIAL / f"{eid}.json").read_text())
    for eid in (PAPUA, INDONESIA, CALEDONIA, FIJI, DORSAL, TOSYA, CHIAPAS)
}
VERM, LAR, AZUL = "#ff554a", "#ffac45", "#5ec8ff"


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


def painel(a, b, titulo, numero, dec, cor, unidade, linha, dur=0):
    return {
        "ini": a, "fim": b, "k": titulo, "l": linha,
        "contador": {"de": numero if not dur else 0, "ate": numero, "dec": dec, "ini": a,
                     "dur": dur or .1, "cor": cor, "unid": unidade},
    }


def itens(a, b, titulo, linhas, rodape=""):
    return {"ini": a, "fim": b, "k": titulo, "l": rodape,
            "itens": [{"t": tempo, "txt": texto} for tempo, texto in linhas]}


hipo = em("f2", "10")
panorama = ini("f3")
todos = max(panorama, em("f3", "216") - 1)
fortes = max(todos + 1, em("f3", "18") - 1)
indonesia = em("f3", "Indonésia")
caledonia = em("f3", "Nova")
corte_ini = ini("f4")
mmi = ini("f5")
dorsal_shake = em("f5", "linhas") - .3
turquia = ini("f6")
relatos = max(turquia + .5, em("f6", "14") - 1)
semana = ini("f7")
chiapas = em("f7", "O", 1)
pergunta = ini("f8")
fecho = ini("f9")
abre_fim = min(5.1, fim("f1"))
mundo = {"lon": 190, "lat": 11}

# Um corte entre regiões, com aproximação de sentido único dentro de cada plano.
planos = [
    (0, PAPUA, 5.7, 6.35),
    (hipo, PAPUA, 6.55, 7.1),
    (panorama, mundo, .93, 1.03),
    (indonesia, INDONESIA, 5.65, 6.0),
    (caledonia, CALEDONIA, 5.7, 6.0),
    (corte_ini, mundo, 1.0, 1.0),
    (mmi, DORSAL, 4.7, 5.1),
    (dorsal_shake, DORSAL, 5.6, 6.2),
    (turquia, TOSYA, 5.85, 6.5),
    (semana, mundo, .96, 1.08),
    (chiapas, CHIAPAS, 5.7, 6.25),
    (pergunta, mundo, 1.05, 1.13),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    coord = local(centro) if isinstance(centro, str) else centro
    camera.extend([k(a, coord, z0), k(max(a, b - .04), coord, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": -2, "fim": panorama}, {"ini": indonesia, "fim": corte_ini},
         {"ini": mmi, "fim": semana}, {"ini": chiapas, "fim": pergunta}]
placas = [{"ini": -2, "fim": corte_ini}, {"ini": mmi, "fim": DUR + 1}]
ondas = [onda(PAPUA, -2, hipo, [255, 201, 89], 140)]
shake = [
    {"id": eid, "ini": a, "fim": b, "linhas": contornos(eid), "passo": .22}
    for eid, a, b in (
        (PAPUA, hipo, panorama),
        (DORSAL, dorsal_shake, turquia),
        (TOSYA, turquia + .3, semana),
        (CHIAPAS, chiapas + .28, pergunta),
    )
]
corte = {
    "ini": corte_ini, "fim": mmi, "titulo": "PROFUNDIDADE DO HIPOCENTRO",
    "max_km": 650, "crosta_km": 35, "passo_km": 100,
    "predios": [],
    "marcas": [
        {"nome": nome, "mag": mag(eid), "prof": prof(eid), "x": x, "t": tempo, "cor": cor}
        for eid, nome, x, tempo, cor in (
            (FIJI, "04/12 · Fiji", 292, em("f4", "Fiji"), LAR),
            (DORSAL, "05/12 · Dorsal", 726, em("f4", "Dorsal"), AZUL),
        )
    ],
}
sismos = [
    {"id": "dia", "ini": panorama, "fim": fortes, "dur": 3.0, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": fortes, "fim": indonesia, "dur": 1.15, "base": 8,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M 4,5+"},
    {"id": "sem", "ini": semana, "fim": chiapas, "dur": 2.3, "base": 5.5,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]
pinos = [
    pino(PAPUA, "ILHAS D’ENTRECASTEAUX", abre_fim, panorama, 82),
    pino(INDONESIA, "PERTO DE BAA, INDONÉSIA", indonesia, caledonia, 95),
    pino(CALEDONIA, "A SUDESTE DE TADINE", caledonia, corte_ini, 95),
    pino(DORSAL, "DORSAL DO PACÍFICO LESTE", mmi, turquia, 100),
    pino(TOSYA, "PERTO DE TOSYA, TURQUIA", turquia, semana, 100),
    pino(CHIAPAS, "CHIAPAS, MÉXICO", chiapas, pergunta, 100),
]
hero = [{
    "ini": -1, "fim": abre_fim,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:86px;margin-top:16px">MAGNITUDE {mag(PAPUA)}</div>'
            '<div class="t4" style="font-size:38px">Papua-Nova Guiné · USGS</div>',
}]

nomes_sem = {CHIAPAS: "30/11 · Chiapas", FIJI: "04/12 · Fiji", DORSAL: "05/12 · Dorsal"}
paineis = [
    itens(abre_fim, hipo, "PAPUA-NOVA GUINÉ · 06/12",
          [(abre_fim, "Maior magnitude das últimas 24 horas")], "USGS · Ondas esquemáticas"),
    painel(hipo, panorama, "PAPUA-NOVA GUINÉ · 06/12", prof(PAPUA), 0, LAR,
           "KM DE PROFUNDIDADE", "09h21 BRT · USGS ShakeMap · Intensidade estimada"),
    painel(todos, fortes, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · 06/12 a 07/12 · Coleta às 04h BRT", dur=1.0),
    painel(fortes, indonesia, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA_45), 0, VERM,
           "DE M 4,5 OU MAIS", "Traços laranja · Limites das placas tectônicas", dur=1.0),
    itens(indonesia, caledonia, "INDONÉSIA · 06/12",
          [(indonesia, "M 5,2 · A noroeste de Baa")], "USGS · 14h33 BRT"),
    itens(caledonia, corte_ini, "NOVA CALEDÔNIA · 06/12",
          [(caledonia, "M 5,2 · Ao largo de Tadine")], "USGS · 09h47 BRT"),
    itens(mmi, dorsal_shake, "MAGNITUDE E INTENSIDADE",
          [(mmi, "Magnitude · Tamanho do terremoto"),
           (em("f5", "intensidade"), "Intensidade · Quanto o solo treme em cada lugar")],
          "Dorsal do Pacífico Leste · USGS"),
    itens(dorsal_shake, turquia, "DORSAL DO PACÍFICO LESTE · 05/12",
          [(dorsal_shake, "Contornos · Intensidade estimada")],
          "USGS ShakeMap · Escala Mercalli modificada"),
    itens(turquia, relatos, "TOSYA, TURQUIA · 03/12",
          [(turquia, "M 5,4 · 10 km de profundidade")], "USGS ShakeMap · Intensidade estimada"),
    painel(relatos, semana, "TOSYA, TURQUIA · 03/12", EVENTOS[TOSYA]["properties"]["felt"], 0, AZUL,
           "RELATOS DE PERCEPÇÃO", "USGS Did You Feel It? · Até a consulta", dur=1.0),
    {"ini": semana, "fim": chiapas, "k": f"7 DIAS · {len(SEM)} DE M 4,5+ · {len(SEM_60)} DE M 6+",
     "ranking": {"itens": [{"nome": nomes_sem[f["id"]], "v": f["properties"]["mag"]} for f in SEM_60],
                 "cor": LAR, "cor_top": VERM, "dec": 1, "ini": semana, "dur": 1.05},
     "l": "USGS · 30/11 a 07/12 · Horário de Brasília"},
    itens(chiapas, pergunta, "CHIAPAS, MÉXICO · 30/11",
          [(chiapas, "M 6,8 · Maior magnitude da semana")],
          "10h36 BRT · USGS ShakeMap · Intensidade estimada"),
    itens(pergunta, fecho, "DE ONDE VOCÊ ASSISTE?",
          [(pergunta, "De que região e de que cidade você é?")]),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, hipo, "USGS · Papua-Nova Guiné · Ondas esquemáticas"),
        (hipo, panorama, "USGS ShakeMap · Contornos modelados · us6000ug3j"),
        (panorama, indonesia, "USGS · Catálogo de 24 h · Placas PB2002"),
        (indonesia, corte_ini, "USGS · Horários de Brasília"),
        (corte_ini, mmi, "USGS · Corte esquemático · Profundidade em escala"),
        (mmi, turquia, "USGS ShakeMap · Dorsal · us6000ufvn"),
        (turquia, semana, "USGS ShakeMap e Did You Feel It? · us6000ufap"),
        (semana, chiapas, "USGS · Catálogo dos últimos 7 dias"),
        (chiapas, pergunta, "USGS ShakeMap · Chiapas · us6000uei4"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
AM = "#FACC15"
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"indonesia", "papuanovaguine", "dentrecasteaux", "tosya", "turquia", "mexico", "chiapas", "fiji", "dorsal", "pacifico", "hipocentro", "epicentro",
         "inema", "inemaclub", "regiao", "cidade", "brasilia"}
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
    "camera": camera, "sat": sat, "vetor": vetor, "repetir": True,
    "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta,
    "fontes": fontes, "legenda": legenda, "sismos": sismos, "ondas": ondas,
    "shake": shake, "placas": placas, "corte": corte,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s · {len(legenda)} blocos de legenda · {len(shake)} ShakeMaps")
