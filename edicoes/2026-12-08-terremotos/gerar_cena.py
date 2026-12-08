#!/usr/bin/env python3
"""Gera cena.js para a edição de 08/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/detalhes"
DATA = "08/12/2026"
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
CHILE, LOMBOK, TONGA, KOKOPO, FIJI, DORSAL, TOSYA = (
    "us6000ug9m", "us6000ugww", "us6000ugx6", "us6000ugxt",
    "us6000ufsm", "us6000ufvn", "us6000ufap",
)
EVENTOS = {
    eid: json.loads((OFICIAL / f"{eid}.json").read_text())
    for eid in (CHILE, LOMBOK, TONGA, KOKOPO, FIJI, DORSAL, TOSYA)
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


abre_fim = min(5.1, fim("f1"))
chile = ini("f2")
lombok = em("f2", "Lombok")
tonga = ini("f3")
kokopo = em("f3", "08/12")
panorama = ini("f4")
total_dia = max(panorama, em("f4", "224") - 1)
fortes = max(total_dia, em("f4", "15") - 1)
semana = ini("f5")
corte_ini = ini("f6")
mmi = ini("f7")
dorsal_shake = em("f7", "linhas")
turquia = ini("f8")
relatos = max(turquia + .4, em("f8", "14") - 1)
pergunta = ini("f9")
fecho = ini("f10")
mundo = {"lon": 194, "lat": -4}

# Cortes entre regiões e uma aproximação contínua em cada plano.
planos = [
    (0, mundo, .91, 1.02),
    (chile, CHILE, 5.55, 6.05),
    (lombok, LOMBOK, 5.55, 6.05),
    (tonga, TONGA, 5.45, 6.05),
    (kokopo, KOKOPO, 5.55, 6.05),
    (panorama, mundo, .95, 1.02),
    (semana, mundo, 1.02, 1.09),
    (corte_ini, mundo, 1.09, 1.09),
    (mmi, DORSAL, 4.9, 5.35),
    (dorsal_shake, DORSAL, 5.35, 5.8),
    (turquia, TOSYA, 5.55, 6.15),
    (pergunta, mundo, 1.02, 1.10),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    coord = local(centro) if isinstance(centro, str) else centro
    camera.extend([k(a, coord, z0), k(max(a, b - .04), coord, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": chile, "fim": panorama}, {"ini": mmi, "fim": pergunta}]
placas = [{"ini": -2, "fim": corte_ini}, {"ini": mmi, "fim": DUR + 1}]
ondas = [
    onda(eid, a, b, [255, 201, 89], raio)
    for eid, a, b, raio in (
        (CHILE, -2, chile, 90),
        (LOMBOK, -2, chile, 90),
        (TONGA, -2, chile, 90),
        (KOKOPO, -2, chile, 90),
        (CHILE, chile, lombok, 145),
        (LOMBOK, lombok, tonga, 125),
        (TONGA, tonga, kokopo, 145),
        (KOKOPO, kokopo, panorama, 145),
    )
]
shake = [
    {"id": eid, "ini": a, "fim": b, "linhas": contornos(eid), "passo": .22}
    for eid, a, b in (
        (DORSAL, dorsal_shake, turquia),
        (TOSYA, turquia + .3, pergunta),
    )
]
corte = {
    "ini": corte_ini, "fim": mmi, "titulo": "PROFUNDIDADE DO HIPOCENTRO",
    "max_km": 650, "crosta_km": 35, "passo_km": 100,
    "predios": [],
    "marcas": [
        {"nome": nome, "mag": mag(eid), "prof": prof(eid), "x": x, "t": tempo, "cor": cor}
        for eid, nome, x, tempo, cor in (
            (FIJI, "04/12 · FIJI", 292, em("f6", "Fiji"), LAR),
            (DORSAL, "05/12 · DORSAL", 726, em("f6", "Dorsal"), AZUL),
        )
    ],
}
sismos = [
    {"id": "dia", "ini": panorama, "fim": fortes, "dur": 3.0, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": fortes, "fim": semana, "dur": 1.15, "base": 8,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M 4,5+"},
    {"id": "sem", "ini": semana, "fim": corte_ini, "dur": 2.3, "base": 5.5,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]
pinos = [
    pino(CHILE, "NORTE DO CHILE", chile, lombok, 85),
    pino(LOMBOK, "LOMBOK · INDONÉSIA", lombok, tonga, 85),
    pino(TONGA, "AO LARGO DE TONGA", tonga, kokopo, 85),
    pino(KOKOPO, "PERTO DE KOKOPO", kokopo, panorama, 85),
    pino(DORSAL, "DORSAL DO PACÍFICO LESTE", mmi, turquia, 95),
    pino(TOSYA, "PERTO DE TOSYA · TURQUIA", turquia, pergunta, 95),
]
max_dia = max(f["properties"]["mag"] for f in DIA)
qtd_max = sum(f["properties"]["mag"] == max_dia for f in DIA)
mag_max = f"{max_dia:.1f}".replace(".", ",")
hero = [{
    "ini": -1, "fim": abre_fim,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:65px;margin-top:16px">{qtd_max} TREMORES DE MAGNITUDE {mag_max}</div>'
            '<div class="t4" style="font-size:38px">Últimas 24 horas · USGS</div>',
}]

nomes_sem = {FIJI: "04/12 · Fiji", DORSAL: "05/12 · Dorsal"}
paineis = [
    itens(abre_fim, chile, "4 TREMORES DE MAGNITUDE 5,0",
          [(abre_fim, "Chile · Indonésia · Tonga · Papua-Nova Guiné")],
          "USGS · 07/12 a 08/12 · Horário de Brasília"),
    painel(chile, lombok, "NORTE DO CHILE · 07/12", round(prof(CHILE)), 0, LAR,
           "KM DE PROFUNDIDADE", "10h12 BRT · Valor arredondado"),
    painel(lombok, tonga, "LOMBOK, INDONÉSIA · 07/12", prof(LOMBOK), 0, LAR,
           "KM DE PROFUNDIDADE", "22h03 BRT · Mesma magnitude do tremor no Chile"),
    itens(tonga, kokopo, "TONGA · 07/12",
          [(tonga, "M 5,0 · 180 km a sudeste de Hihifo")], "22h28 BRT · USGS"),
    itens(kokopo, panorama, "PAPUA-NOVA GUINÉ · 08/12",
          [(kokopo, "M 5,0 · 120 km a sul-sudoeste de Kokopo")], "02h12 BRT · USGS"),
    painel(total_dia, fortes, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · 07/12 a 08/12 · Coleta às 04h BRT", dur=1.0),
    painel(fortes, semana, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA_45), 0, VERM,
           "DE M 4,5 OU MAIS", "Traços laranja · Limites das placas tectônicas", dur=1.0),
    {"ini": semana, "fim": corte_ini, "k": f"7 DIAS · {len(SEM)} DE M 4,5+ · {len(SEM_60)} DE M 6+",
     "ranking": {"itens": [{"nome": nomes_sem[f["id"]], "v": f["properties"]["mag"]} for f in SEM_60],
                 "cor": LAR, "cor_top": VERM, "dec": 1, "ini": semana, "dur": 1.05},
     "l": "USGS · 01/12 a 08/12 · Barras em magnitude"},
    itens(mmi, dorsal_shake, "MAGNITUDE E INTENSIDADE",
          [(mmi, "Magnitude · Tamanho do terremoto"),
           (em("f7", "intensidade"), "Intensidade · Quanto o solo treme em cada lugar")],
          "Dorsal do Pacífico Leste · USGS"),
    itens(dorsal_shake, turquia, "DORSAL DO PACÍFICO LESTE · 05/12",
          [(dorsal_shake, "Contornos · Intensidade estimada")],
          "USGS ShakeMap · Escala Mercalli modificada"),
    itens(turquia, relatos, "TOSYA, TURQUIA · 03/12",
          [(turquia, "M 5,4 · 10 km de profundidade")], "USGS ShakeMap · Intensidade estimada"),
    painel(relatos, pergunta, "TOSYA, TURQUIA · 03/12", EVENTOS[TOSYA]["properties"]["felt"], 0, AZUL,
           "RELATOS DE PERCEPÇÃO", "USGS Did You Feel It? · Até a consulta", dur=1.0),
    itens(pergunta, fecho, "DE ONDE VOCÊ ASSISTE?",
          [(pergunta, "De que região e de que cidade você é?")]),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, chile, "USGS · Catálogo de 24 h · Ondas esquemáticas"),
        (chile, panorama, "USGS · Ondas esquemáticas · Horário de Brasília"),
        (panorama, semana, "USGS · Catálogo de 24 h · Placas PB2002"),
        (semana, corte_ini, "USGS · Catálogo dos últimos 7 dias · Horário de Brasília"),
        (corte_ini, mmi, "USGS · Corte esquemático · Profundidade em escala"),
        (mmi, turquia, "USGS ShakeMap · Dorsal · us6000ufvn"),
        (turquia, pergunta, "USGS ShakeMap e Did You Feel It? · us6000ufap"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
AM = "#FACC15"
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"chile", "lombok", "tonga", "kokopo", "indonesia", "papua", "guine",
         "tosya", "turquia", "fiji", "dorsal", "pacifico", "hipocentro",
         "epicentro", "inema", "inemaclub", "regiao", "cidade", "brasilia"}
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
