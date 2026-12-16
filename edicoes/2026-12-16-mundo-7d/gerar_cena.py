#!/usr/bin/env python3
"""Clima no Mundo 16/12/2026. Mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "16/12/2026"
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
    "equador": {"lon": -79.41, "lat": -2.33, "zoom": 3.05},
    "nepal": {"lon": 85.32, "lat": 28.17, "zoom": 3.05},
    "etiopia": {"lon": 39.2, "lat": 9.0, "zoom": 2.95},
    "gaza": {"lon": 34.35, "lat": 31.40, "zoom": 3.05},
    "darwin": {"lon": 130.89, "lat": -12.42, "zoom": 3.05},
    "chicago": {"lon": -87.90, "lat": 41.98, "zoom": 3.05},
}
FONTE_EQUADOR = "SNGR · balanço de 16/12 às 10h30 locais"
FONTE_ETIOPIA = "Centro do Clima da Cruz Vermelha · 10/12"
FONTE_NEPAL = "UNU · 10/12 | Comissão de Planejamento do Nepal"
FONTE_DARWIN = "Bureau of Meteorology · estação 014015"
FONTE_CHICAGO = "National Weather Service Chicago · 14/12"
FONTE_GAZA = "OCHA · 10/12 | UNICEF · 12/12"
FONTE_ALERTA = "INAMHI · alerta vigente até 19/12"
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


gancho_nepal = em("f1", "Nepal")
fim_capa = min(4.7, max(3.4, em("f1", "Equador") + .35))
tela("capa", 0, fim_capa + .18, selo="")
tela("equador", fim_capa, gancho_nepal + .15)
tela("nepal", gancho_nepal, fim("f1"))
camera.extend([K(fim_capa, LOCAIS["equador"]), K(gancho_nepal + .34, LOCAIS["nepal"])])

eventos = [
    ("f2", "nepal", "Rasuwa · Nepal", "Cheia de agosto e reconstrução", FONTE_NEPAL),
    ("f3", "etiopia", "Etiópia", "Seca e apelo emergencial", FONTE_ETIOPIA),
    ("f4", "equador", "El Triunfo · Equador", "Novo transbordamento em Guayas", FONTE_EQUADOR),
    ("f5", "gaza", "Faixa de Gaza", "Alagamentos em áreas de acolhimento", FONTE_GAZA),
    ("f6", "darwin", "Darwin · Austrália", "Máxima de dezembro no aeroporto", FONTE_DARWIN),
    ("f7", "chicago", "Chicago · Estados Unidos", "Primeiros flocos da temporada", FONTE_CHICAGO),
    ("f8", "equador", "Guayas · Equador", "Alerta de chuva e cheias", FONTE_ALERTA),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(1.75, (b - a) / 3)
    camera.extend([K(a + .42, localizacao), K(b - .12, localizacao)])
    tela(local, a + transicao, b - .04)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .39, "fim": a + transicao + .10, "h": 82})
camera.extend([K(fim("f8"), LOCAIS["equador"]), K(ini("f9") + 1, MUNDO),
               K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:76px">CHUVAS NO EQUADOR</div>'
            '<div class="t2" style="font-size:110px">245.714</div>'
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


equador_transbordamentos = em("f4", "16") - .2
darwin_anterior = em("f6", "recorde") - .1
chicago_anterior = em("f7", "recorde") - .12
paineis = [
    painel("f1", "245", 245714, AZUL, "PESSOAS ATINGIDAS",
           "EQUADOR · TOTAL OFICIAL", "Chuvas desde 29/08", desde=fim_capa, ate=gancho_nepal),
    painel("f1", "4", 4, LARANJA, "MIL VÍTIMAS",
           "NEPAL · MAIS DE 4 MIL", "Cheia de Rasuwa · agosto", desde=gancho_nepal),
    painel("f2", "4.027", 4027, LARANJA, "VÍTIMAS",
           "NEPAL · CHEIA DE RASUWA", "Balanço consolidado pela UNU"),
    painel("f3", "6", 6, LARANJA, "MILHÕES DE PESSOAS",
           "ETIÓPIA · SECA", "Estimativa da Cruz Vermelha · mais de 90 distritos"),
    painel("f4", "63", 63, LARANJA, "VÍTIMAS DESDE AGOSTO",
           "EQUADOR · BALANÇO DE QUARTA", "Total nacional · SNGR", ate=equador_transbordamentos),
    painel("f4", "16", 16, AZUL, "CURSOS DE ÁGUA",
           "EQUADOR · TRANSBORDAMENTOS", "Monitoramento de 16/12", desde=equador_transbordamentos),
    painel("f5", "510", 510, AZUL, "LOCAIS COM DANOS",
           "GAZA · DANOS EM ABRIGOS", "Notificações de 2 a 7 de dezembro"),
    painel("f6", "37,7", 37.7, LARANJA, "°C",
           "DARWIN · MÁXIMA DE DEZEMBRO", "Aeroporto de Darwin · 12/12", ate=darwin_anterior, dec=1),
    painel("f6", "37,1", 37.1, AZUL, "°C",
           "DARWIN · MARCA ANTERIOR", "Aeroporto de Darwin · 09/12/2019", desde=darwin_anterior, dec=1),
    {"ini": em("f7", "primeira"), "fim": chicago_anterior, "k": "CHICAGO · PRIMEIROS FLOCOS",
     "itens": [{"t": em("f7", "14"), "txt": "14/12/2026 · nova marca"}], "l": "Primeira neve observada"},
    {"ini": chicago_anterior, "fim": fim("f7"), "k": "CHICAGO · MARCA ANTERIOR",
     "itens": [{"t": em("f7", "5"), "txt": "05/12/1999"}], "l": "Série histórica do NWS"},
    {"ini": em("f8", "alerta"), "fim": fim("f8"), "k": "PREVISÃO · EQUADOR",
     "itens": [{"t": em("f8", "cheias"), "txt": "Chuva forte e risco de cheias"}],
     "l": "INAMHI · até 19/12 às 18h locais"},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f9", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": em("f10", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": False}
fontes = [
    {"ini": 0, "fim": gancho_nepal, "html": FONTE_EQUADOR},
    {"ini": gancho_nepal, "fim": fim("f1"), "html": "Universidade das Nações Unidas · 10/12"},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f9"), "fim": DUR, "html": "INEMA · inema.club · mapa NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "seca": "#ff8c1a", "chuvas": "#5ec8ff",
         "transbordados": "#5ec8ff", "cheias": "#5ec8ff"}
LUGAR = {"etiopia", "nepal", "rasuwa", "gaza", "equador", "guayas", "rios",
         "darwin", "australia", "chicago", "inema", "inemaclub", "cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · UNU · OCHA · 16/12",
   "camera":camera,"sat":SAT,"telas":telas,"pinos":pinos,"hero":hero,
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
