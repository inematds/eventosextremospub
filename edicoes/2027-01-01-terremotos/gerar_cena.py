#!/usr/bin/env python3
"""Gera cena.js para a edição de 01/01/2027, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
DATA = "01/01/2027"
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


SEM = catalogo("usgs_4.5_week.geojson")
JAVA = "us7000u9hv"
ARG = "us7000u9d2"
EVENTOS = {eid: next(e for e in SEM if e["id"] == eid) for eid in (JAVA, ARG)}
# conferência do texto falado contra os feeds coletados
assert len(SEM) == 76, len(SEM)
assert {e["id"] for e in SEM if e["properties"]["mag"] >= 6} == {JAVA, ARG}
assert [round(EVENTOS[e]["geometry"]["coordinates"][2]) for e in (JAVA, ARG)] == [67, 187]
VERM, AM, AZUL = "#ff554a", "#FACC15", "#5ec8ff"


def local(eid):
    lon, lat, _ = EVENTOS[eid]["geometry"]["coordinates"]
    return {"lon": lon360(lon), "lat": lat}


def mag(eid):
    return f"{EVENTOS[eid]['properties']['mag']:.1f}".replace(".", ",")


def prof(eid):
    return EVENTOS[eid]["geometry"]["coordinates"][2]


def k(t, centro, zoom):
    return {"t": round(t, 3), **centro, "zoom": zoom, "pitch": 0}


def onda(eid, a, b, cor, raio):
    return {"id": eid, **local(eid), "ini": a, "fim": b, "cor": cor,
            "raio": raio, "periodo": 2.4}


def painel(a, b, titulo, numero, dec, cor, unidade, linha, dur=0, inicio=None):
    return {
        "ini": a, "fim": b, "k": titulo, "l": linha,
        "contador": {"de": numero if not dur else 0, "ate": numero, "dec": dec, "ini": a if inicio is None else inicio,
                     "dur": dur or .1, "cor": cor, "unid": unidade},
    }


def itens(a, b, titulo, linhas, rodape=""):
    return {"ini": a, "fim": b, "k": titulo, "l": rodape,
            "itens": [{"t": tempo, "txt": texto} for tempo, texto in linhas]}


origem, magnitudes, sentido, moradora, balanco, tsunami, argentina, provincias, corte_ini, semana, pergunta, fecho = (
    ini(f"f{i}") for i in range(2, 14))
trens = em("f6", "15") - .35
historico = em("f7", "1994") - .9
chile = em("f9", "Chile")
conta42, conta238, conta76 = em("f6", "42") - 1.0, em("f7", "238") - 1.0, max(semana, em("f11", "76") - 1.0)

mundo = {"lon": 178, "lat": 4}
java = local(JAVA)
arg = local(ARG)
H1994 = {"lon": 112.835, "lat": -10.477}  # USGS, 02/06/1994, M 7,8
planos = [
    (0, java, 5.2, 5.2),
    (origem, {"lon": 111.8, "lat": -8.9}, 5.5, 5.8),
    (magnitudes, {"lon": 111.8, "lat": -9.1}, 6.7, 6.8),
    (sentido, {"lon": 112.7, "lat": -8.7}, 6.45, 6.5),
    (moradora, java, 6.0, 6.0),
    (tsunami, {"lon": 111.9, "lat": -9.4}, 6.0, 6.15),
    (argentina, {"lon": 293.3, "lat": -24.0}, 4.9, 5.2),
    (provincias, {"lon": 292.2, "lat": -25.9}, 5.45, 5.55),
    (semana, mundo, .94, .98),
    (pergunta, mundo, .94, .94),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    camera.extend([k(a, centro, z0), k(max(a, b - .04), centro, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": -2, "fim": semana}]
# O relevo do atlas dá referência no interior. Os contornos vetoriais
# ficam nítidos acima dele.
relevo = [{"ini": -2, "fim": argentina, "src": sat["base"], "bbox": sat["bbox"],
           "tint": [150, 175, 190], "alfa": .42},
          {"ini": argentina, "fim": semana, "src": sat["base"], "bbox": [180, -85.051129, 540, 85.051129],
           "tint": [150, 175, 190], "alfa": .36}]
placas = [{"ini": -2, "fim": fecho}]

# ---------- imagens (Codex, selo ilustração) ----------
telas = []


def tela(src, a, b, fade=.25):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": round(a, 3), "fim": round(b, 3), "fade": fade, "zoom": .05, "selo": "ILUSTRAÇÃO"})


tela("casa", 0, origem, fade=.12)
tela("quarto", moradora, balanco)
tela("escola", balanco, trens)
tela("trem", trens, tsunami)

AMBAR = [255, 201, 89]
ondas = [
    onda(JAVA, origem, magnitudes, AMBAR, 330),
    onda(JAVA, magnitudes, sentido, AMBAR, 190),
    onda(JAVA, sentido, moradora, AMBAR, 380),
    onda(JAVA, tsunami, historico, AMBAR, 230),
    {"id": "h1994", **H1994, "ini": historico, "fim": argentina, "cor": [255, 85, 74], "raio": 380, "periodo": 2.4},
    onda(ARG, argentina, provincias, AMBAR, 480),
    onda(ARG, provincias, corte_ini, AMBAR, 560),
]
corte = {
    "ini": corte_ini, "fim": semana, "titulo": "ONDE CADA UM COMEÇOU",
    "max_km": 220, "crosta_km": 35, "passo_km": 40, "predios": [],
    "marcas": [{"nome": "JAVA", "mag": mag(JAVA), "prof": prof(JAVA), "x": 370,
                "t": em("f10", "Java") - .3, "cor": AM},
               {"nome": "ARGENTINA", "mag": mag(ARG), "prof": prof(ARG), "x": 760,
                "t": em("f10", "Argentina") - .3, "cor": AZUL}],
}
tremor = [{"ini": .15, "dur": 1.3, "amp": 10}, {"ini": argentina + .1, "dur": 1.0, "amp": 7}]
sismos = [
    {"id": "sem", "ini": semana, "fim": pergunta, "dur": 3.0, "base": 6,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]


def cidade(nome, sub, lon, lat, a, b, h):
    return {"nome": nome, "sub": sub, "lon": lon360(lon), "lat": lat, "ini": a, "fim": b, "h": h}


pinos = [
    {"nome": "SUL DE JAVA", "sub": "31/12 · 09h17 no local", **java, "ini": origem, "fim": magnitudes, "h": 70},
    {"nome": "EPICENTRO", "sub": "No mar", **java, "ini": magnitudes, "fim": moradora, "h": 60},
    cidade("YOGYAKARTA", "Sentido", 110.37, -7.80, em("f4", "Yogyakarta"), moradora, 60),
    cidade("BALI", "Sentido", 115.22, -8.65, em("f4", "Bali"), moradora, 60),
    cidade("TRENGGALEK", "Intensidade 4", 111.71, -8.05, em("f4", "Trenggalek"), moradora, 250),
    cidade("TULUNGAGUNG", "Intensidade 4", 111.90, -8.07, em("f4", "Tulungagung"), moradora, 160),
    cidade("MALANG", "Intensidade 4", 112.63, -7.98, em("f4", "Malang"), moradora, 65),
    {"nome": "31/12/2026", "sub": "Sem potencial de tsunami (BMKG)", **java, "ini": tsunami, "fim": argentina, "h": 120},
    {"nome": "02/06/1994", "sub": "M 7,8 · com tsunami", **H1994, "ini": historico, "fim": argentina, "h": 40},
    {"nome": "NORTE DA ARGENTINA", "sub": "30/12 · 10h08", **arg, "ini": argentina, "fim": provincias, "h": 75},
    cidade("JUJUY", "Intensidade 3", -65.30, -24.19, provincias + .4, corte_ini, 120),
    cidade("SALTA", "Intensidade 3", -65.41, -24.79, provincias + .8, corte_ini, 45),
    cidade("TUCUMÁN", "Intensidade 2 a 3", -65.22, -26.82, provincias + 1.2, corte_ini, 45),
    cidade("LA RIOJA", "Intensidade 2 a 3", -66.85, -29.41, provincias + 1.6, corte_ini, 45),
    cidade("ANTOFAGASTA", "Intensidade 4", -70.40, -23.65, em("f9", "Antofagasta"), corte_ini, 8),
    cidade("CALAMA", "Intensidade 3", -68.93, -22.46, em("f9", "Calama"), corte_ini, 50),
    {"nome": "JAVA", "sub": "M 6,0", **java, "ini": em("f11", "Java") - .2, "fim": pergunta, "h": 60},
    {"nome": "ARGENTINA", "sub": "M 6,0", **arg, "ini": em("f11", "Argentina") - .2, "fim": pergunta, "h": 60},
]
hero = [{
    "ini": -1, "fim": origem,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:106px">TERREMOTO<br>GRANDE</div>'
            '<div class="t2" style="color:#FACC15;font-size:77px;margin-top:16px">121 CASAS DANIFICADAS</div>'
            '<div class="t4">Java, Indonésia · 31/12/2026<br>Uma mulher gravemente ferida</div>',
}]

paineis = [
    itens(origem, magnitudes, "JAVA · INDONÉSIA",
          [(origem, "31/12 · 09h17 em Java"), (em("f2", "Brasil"), "30/12 · 23h17 em Brasília")], "Epicentro no mar"),
    itens(magnitudes, sentido, "MAGNITUDE",
          [(em("f3", "6,8"), "6,8 · primeira medição"), (em("f3", "6,4"), "6,4 · Indonésia, corrigida"),
           (em("f3", "6,0"), "6,0 · serviço americano")], "BMKG (Indonésia) e USGS"),
    itens(sentido, moradora, "ONDE FOI SENTIDO",
          [(em("f4", "Yogyakarta"), "De Yogyakarta a Bali"), (em("f4", "intensidade"), "Intensidade 4 no leste de Java")],
          "BMKG · escala Mercalli"),
    itens(moradora, balanco, "TULUNGAGUNG · JAVA",
          [(moradora, "Parede e telhado caíram"), (em("f5", "hospital"), "Moradora de 70 anos no hospital")],
          "Defesa civil de Java Oriental"),
    itens(balanco, conta42, "BALANÇO PROVISÓRIO", [(balanco, "121 casas danificadas")], "Defesa civil de Java Oriental"),
    painel(conta42, trens, "BALANÇO PROVISÓRIO", 42, 0, AM, "PRÉDIOS PÚBLICOS", "Além das 121 casas · Defesa civil", dur=1.0),
    painel(trens, tsunami, "FERROVIA · LESTE DE JAVA", 15, 0, AM, "TRENS PARADOS", "Inspeção dos trilhos · KAI"),
    itens(tsunami, historico, "JAVA · 31/12",
          [(tsunami, "Sem potencial de tsunami")], "BMKG"),
    itens(historico, conta238, "SUL DE JAVA · 02/06/1994",
          [(historico, "Magnitude 7,8"), (em("f7", "tsunami", 2), "Gerou um tsunami")], "NOAA"),
    painel(conta238, argentina, "SUL DE JAVA · 02/06/1994", 238, 0, VERM, "VÍTIMAS", "M 7,8 com tsunami · NOAA", dur=1.0),
    itens(argentina, provincias, "NORTE DA ARGENTINA",
          [(argentina, "30/12 · 10h08 em Brasília"), (em("f8", "6,0"), "6,0 · serviço americano"),
           (em("f8", "5,6"), "5,6 · rede argentina")], "USGS e INPRES"),
    itens(provincias, corte_ini, "ARGENTINA E CHILE",
          [(provincias, "Sentido em 4 províncias"), (chile, "E no norte do Chile"),
           (em("f9", "danos"), "Sem registro de danos")], "INPRES e imprensa local"),
    # no layout cheio o painel cobriria os rótulos do corte; no canto ele fica embaixo
    *([itens(corte_ini, semana, "PROFUNDIDADE",
             [(em("f10", "67") - .2, "Java · 67 km"), (em("f10", "187") - .2, "Argentina · 187 km")], "USGS")] if CANTO else []),
    itens(semana, conta76, "MUNDO · 7 DIAS", [(semana, "De 25/12 a 01/01")], "USGS"),
    painel(conta76, pergunta, "MUNDO · ÚLTIMOS 7 DIAS", len(SEM), 0, "#fff",
           "DE M 4,5 OU MAIS", "USGS · 25/12 a 01/01", dur=1.0),
    itens(pergunta, fecho, "", [(pergunta, "Como está o clima na sua cidade?")]),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, origem, "Imagem: ilustração · BPBD Java Oriental, via Suara e detik · Balanço provisório"),
        (origem, magnitudes, "USGS · us7000u9hv · Ondas sísmicas esquemáticas"),
        (magnitudes, sentido, "BMKG, via detik e Suara | USGS · us7000u9hv"),
        (sentido, moradora, "BMKG, via detik · Intensidade por cidade"),
        (moradora, trens, "BPBD Java Oriental, via Suara e detik · 31/12"),
        (trens, tsunami, "KAI Daop 8 Surabaya, via detik · 31/12"),
        (tsunami, historico, "BMKG e BNPB · 31/12"),
        (historico, argentina, "NOAA/NCEI · Banco histórico de tsunamis"),
        (argentina, provincias, "USGS · us7000u9d2 | INPRES, via El Litoral"),
        (provincias, corte_ini, "INPRES, via El Litoral | El Diario de Antofagasta"),
        (corte_ini, semana, "USGS · Camadas ilustrativas"),
        (semana, pergunta, "USGS · Catálogo semanal · Placas PB2002"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"indonesia", "java", "yogyakarta", "bali", "trenggalek", "tulungagung", "malang", "argentina", "chile",
         "antofagasta", "calama", "brasil", "tsunami", "inema", "inemaclub", "cidade"}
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
    "camera": camera, "sat": sat, "vetor": vetor, "imagens": relevo, "telas": telas, "repetir": True,
    "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta,
    "fontes": fontes, "legenda": legenda, "sismos": sismos, "ondas": ondas,
    "placas": placas, "corte": corte, "tremor": tremor,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s · {len(legenda)} blocos de legenda · {len(telas)} imagens")
