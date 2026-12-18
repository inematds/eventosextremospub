#!/usr/bin/env python3
"""Clima no Mundo 18/12/2026. Mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "18/12/2026"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda ou fala), mantendo os tempos."""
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
    chaves = {n(palavra)}
    if palavra == "inema":
        chaves.add("inemaclub")
    for p in FALA[fid]["palavras"]:
        if n(p["w"]) in chaves:
            achou += 1
            if achou == k:
                return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in FALA[fid]["palavras"]))


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.4, 2)

K = lambda t, r: {"t": round(t, 3), **r, "pitch": 0, "bearing": 0}
MUNDO = {"lon": 5, "lat": 12, "zoom": 1.45}
LOCAIS = {
    "equador": {"lon": -79.90, "lat": -2.19, "zoom": 2.9},
    "nepal": {"lon": 85.32, "lat": 28.17, "zoom": 3.05},
    "papua": {"lon": 143.8, "lat": -6.4, "zoom": 2.8},
    "gaza": {"lon": 34.35, "lat": 31.40, "zoom": 3.05},
    "darwin": {"lon": 130.89, "lat": -12.42, "zoom": 3.05},
    "chicago": {"lon": -87.90, "lat": 41.98, "zoom": 3.05},
    "diane": {"lon": -6.10, "lat": 43.68, "zoom": 3.0},
}
FONTE_EQUADOR = "SNGR · balanço 152 · 18/12"
FONTE_PAPUA = "Centro Nacional de Desastres de PNG e ONU · 16/12"
FONTE_NEPAL = "NDRRMA via AP · 03/12 | Nepal News · 16/12"
FONTE_DARWIN = "Bureau of Meteorology · estação 014015"
FONTE_CHICAGO = "National Weather Service Chicago · 14/12"
FONTE_GAZA = "UNICEF · 27/11 | WAFA · 17/12"
FONTE_GAZA_HOSPITAL = "WAFA · Al-Mawasi · 17/12"
FONTE_ALERTA = "AEMET · aviso especial de 18/12"
MAPA_BASE = "sat/mundo-integral.jpg"
SAT = {
    "base": MAPA_BASE, "bbox": [-180, -85.051129, 180, 85.051129], "tint": [200, 200, 200],
    "fundo": {"src": MAPA_BASE, "bbox": [180, -85.051129, 540, 85.051129], "tint": [200, 200, 200]},
}
camera = [K(0, MUNDO)]
telas = []


def tela(src, a, b, fade=.25, selo="ILUSTRAÇÃO"):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": round(a, 3), "fim": round(b, 3),
                  "fade": fade, "zoom": .025, "selo": selo})


gancho_gaza = em("f1", "Gaza")
fim_capa = min(5.4, max(4.3, em("f1", "Chuvas") + .55), gancho_gaza - .65)
tela("capa", 0, fim_capa + .18, selo="")
camera.extend([K(fim_capa, LOCAIS["equador"]), K(gancho_gaza + .75, LOCAIS["gaza"])])
tela("gaza", min(gancho_gaza + .55, fim("f1") - .45), fim("f1"))

eventos = [
    ("f2", "nepal", "Rasuwa · Nepal", "Reconstrução após a cheia", FONTE_NEPAL),
    ("f3", "papua", "Papua-Nova Guiné", "Seca · balanço nacional", FONTE_PAPUA),
    ("f4", "equador", "Guayaquil · Equador", "Chuvas e inundações", FONTE_EQUADOR),
    ("f5", "gaza", "Al-Mawasi · Faixa de Gaza", "Hospital de campanha alagado", FONTE_GAZA),
    ("f6", "darwin", "Darwin · Austrália", "Calor no aeroporto", FONTE_DARWIN),
    ("f7", "chicago", "Chicago · Estados Unidos", "Primeira neve observada", FONTE_CHICAGO),
    ("f8", "diane", "Galícia e costa cantábrica", "Previsão · tempestade Diane", FONTE_ALERTA),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(2.1, (b - a) / 3)
    camera.extend([K(a + .85, localizacao), K(b - .24, localizacao)])
    tela(local, a + transicao, b - .04)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .77, "fim": a + transicao + .12, "h": 82})
camera.extend([K(fim("f8"), LOCAIS["diane"]), K(ini("f9") + 1, MUNDO),
               K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:76px">CHUVAS NO EQUADOR</div>'
            '<div class="t2" style="font-size:110px">264.604</div>'
            '<div class="t4">pessoas atingidas · SNGR<br>'
            '<span class="selo-capa">ILUSTRAÇÃO</span></div>'
}]
AZUL = "#5ec8ff"
LARANJA = "#ff9b43"


def painel(fid, palavra, numero, cor, unidade, titulo, linha, desde=None, ate=None, dec=0):
    inicio = em(fid, palavra) - 1
    return {
        "ini": max(ini(fid) if desde is None else desde, inicio),
        "fim": fim(fid) if ate is None else ate, "k": titulo,
        "contador": {"de": 0, "ate": numero, "ini": inicio, "dur": 1, "dec": dec, "cor": cor, "unid": unidade},
        "l": linha,
    }


equador_vitimas = em("f4", "64") - .15
darwin_anterior = em("f6", "recorde") - .07
chicago_anterior = em("f7", "marca") - .09
paineis = [
    painel("f1", "264", 264604, AZUL, "PESSOAS ATINGIDAS",
           "EQUADOR · TOTAL OFICIAL", "Chuvas desde 29/08", desde=fim_capa, ate=gancho_gaza),
    {"ini": gancho_gaza + .2, "fim": fim("f1"), "k": "GAZA · AL-MAWASI",
     "itens": [{"t": em("f1", "hospital"), "txt": "Hospital de campanha alagado"}], "l": "Quinta-feira · 17/12"},
    painel("f2", "4.027", 4027, LARANJA, "VÍTIMAS",
           "NEPAL · CHEIA DE RASUWA", "Balanço de 03/12 · lado nepalês"),
    painel("f3", "1,82", 1.82, LARANJA, "MILHÃO DE PESSOAS",
           "PAPUA-NOVA GUINÉ · SECA", "Estimativa nacional de 16/12", dec=2),
    painel("f4", "264.604", 264604, AZUL, "PESSOAS ATINGIDAS",
           "EQUADOR · BALANÇO DE SEXTA", "Chuvas desde 29/08", ate=equador_vitimas),
    painel("f4", "64", 64, LARANJA, "VÍTIMAS DESDE AGOSTO",
           "EQUADOR · TOTAL NACIONAL", "SNGR · atualização de 18/12", desde=equador_vitimas),
    painel("f5", "226", 226, AZUL, "MIL PESSOAS",
           "GAZA · MAIS DE", "Chuvas desde 06/11 · balanço de 27/11"),
    painel("f6", "37,7", 37.7, LARANJA, "°C",
           "DARWIN · MÁXIMA DE DEZEMBRO", "Aeroporto de Darwin · 12/12", ate=darwin_anterior, dec=1),
    painel("f6", "37,1", 37.1, AZUL, "°C",
           "DARWIN · MARCA ANTERIOR", "Aeroporto de Darwin · 09/12/2019", desde=darwin_anterior, dec=1),
    {"ini": em("f7", "primeira"), "fim": chicago_anterior, "k": "CHICAGO · PRIMEIROS FLOCOS",
     "itens": [{"t": em("f7", "14"), "txt": "14/12/2026 · nova marca"}], "l": "Primeira neve observada"},
    {"ini": chicago_anterior, "fim": fim("f7"), "k": "CHICAGO · MARCA ANTERIOR",
     "itens": [{"t": em("f7", "5"), "txt": "05/12/1999"}], "l": "Série histórica do NWS"},
    painel("f8", "10", 10, AZUL, "METROS DE ALTURA",
           "DIANE · ONDAS DE ATÉ", "Previsão · norte da Espanha · sábado"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f9", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": em("f10", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": False}
fontes = [
    {"ini": 0, "fim": gancho_gaza, "html": FONTE_EQUADOR},
    {"ini": gancho_gaza, "fim": fim("f1"), "html": FONTE_GAZA_HOSPITAL},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f9"), "fim": DUR, "html": "INEMA · inema.club · mapa NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "seca": "#ff8c1a", "chuvas": "#5ec8ff",
         "cheias": "#5ec8ff"}
LUGAR = {"papuanova", "guine", "nepal", "rasuwa", "gaza", "equador", "guayaquil",
         "darwin", "australia", "chicago", "diane", "espanha", "almawasi", "inema", "inemaclub", "cidade"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff665d" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        nxt = len(t["palavras"][i + 1]["w"]) if i + 1 < len(t["palavras"]) else 0
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1 or sum(len(b["w"]) + 1 for b in bloco) + nxt > 18:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(max(a["fim"], b["ini"]), b["ini"])

C={"layout":"canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo":640 if CANTO else 820,
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · ONU · 18/12",
   "camera":camera,"sat":SAT,"uf_cor":[255,255,255,35],"telas":telas,"pinos":pinos,"hero":hero,
   "paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
ESTILO = """
body #telas .tl { inset: 134px 0 auto; height: 924px; }
body #telas .tl:first-child { inset: 0; height: auto; }
body #telas .tl .sl { top: 30px; }
body:not(.av):not(.cn) .painel { top: 1100px; }
body:not(.av):not(.cn) .painel .n { font-size: 114px; }
body #hero .t2 { color: #FACC15; }
body #hero .dt { font-size: 56px; }

body #hero .selo-capa {
    display: inline-block;
    background: #151b22;
    color: #e6e9ee;
    border-radius: 7px;
    padding: 3px 9px;
    margin-top: 7px;
    font: 800 24px Inter;
    letter-spacing: 1px;
}
body .painel .u { display: block; margin-left: 0; }
body.cn .painel { min-height: 0; }
body.cn .painel .n { font-size: 78px; }
body.cn #cta { min-height: 0; }
body.cn #fonte { font-size: 23px; }
body.cn .painel .u { margin-left: 0; }
body #marca { text-shadow: 0 2px 8px #05080c; }
body #leg:not(:empty) {
    width: fit-content;
    max-width: calc(100% - 80px);
    margin-inline: auto;
    padding: 10px 18px;
    border-radius: 14px;
    background: rgba(5, 8, 12, .82);
}
body #leg span[style*="rgba"] { color: #b5bcc5 !important; }
"""
C["estilo"] = ESTILO
(AQUI/"cena.js").write_text(
    "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
    "const estiloDaEdicao = document.createElement('style');\n"
    "estiloDaEdicao.textContent = window.CENA.estilo;\n"
    "document.head.append(estiloDaEdicao);\n"
)
print(f"cena.js: {DUR}s, {len(legenda)} blocos, zoom máximo {max(x['zoom'] for x in camera)}, {len(telas)} imagens")
