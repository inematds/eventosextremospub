#!/usr/bin/env python3
"""Clima no Mundo 24/12/2026. Mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "24/12/2026"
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
    "paraguai": {"lon": -57.63, "lat": -25.29, "zoom": 2.8},
    "peru": {"lon": -70.40, "lat": -13.44, "zoom": 2.9},
    "equador": {"lon": -80.41, "lat": -.59, "zoom": 2.85},
    "gaza": {"lon": 34.35, "lat": 31.40, "zoom": 2.95},
}
FONTE_RIO = "ANNP · leitura das 17h · 24/12"
FONTE_PARAGUAI = "Decreto 7387 · balanço do governo via Infobae · 24/12"
FONTE_PERU = "Ministério Público via RPP e El Comercio · 24/12"
FONTE_EQUADOR = "SNGR · informe 163 · 23/12"
FONTE_GAZA = "ONU via AP e Anadolu · 23/12"
FONTE_PREVISAO = "DMH Paraguai · projeção de 23/12"
MAPA_BASE = "sat/mundo-integral.jpg"
SAT = {
    "base": MAPA_BASE, "bbox": [-180, -85.051129, 180, 85.051129],
    "tint": [200, 200, 200],
    "fundo": {"src": MAPA_BASE, "bbox": [180, -85.051129, 540, 85.051129], "tint": [200, 200, 200]},
}
camera = [K(0, MUNDO)]
telas = []
SELO_SAT = "SATÉLITE NASA · PUNO · 21/12"


def tela(src, a, b, fade=.25, selo="ILUSTRAÇÃO"):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": round(a, 3), "fim": round(b, 3),
                  "fade": fade, "zoom": .025, "selo": selo})


gancho_peru = em("f1", "Peru")
fim_capa = max(3.0, gancho_peru - .55)
tela("capa", 0, fim_capa + .12, selo="")
camera.extend([K(fim_capa - .3, LOCAIS["paraguai"]), K(gancho_peru + .24, LOCAIS["peru"])])
entrada_peru = min(gancho_peru + .4, fim("f1") - .25)
tela("peru", entrada_peru, fim("f1") - .03, selo=SELO_SAT)

# (fala inicial, fala final, local no mapa, imagem, nome do pino, subtítulo, fonte, selo da imagem)
eventos = [
    ("f2", "f2", "paraguai", "paraguai", "Assunção · Paraguai", "Rio Paraguai · recorde igualado", FONTE_RIO, "ILUSTRAÇÃO"),
    ("f3", "f3", "paraguai", "paraguai2", "Paraguai", "Catástrofe climática · 120 dias", FONTE_PARAGUAI, "ILUSTRAÇÃO"),
    ("f4", "f4", "peru", "peru", "San Gabán · Peru", "Puno · rodovia Interoceânica", FONTE_PERU, SELO_SAT),
    ("f5", "f6", "equador", "equador", "Equador", "Chuvas desde agosto", FONTE_EQUADOR, "ILUSTRAÇÃO"),
    ("f7", "f7", "gaza", "gaza", "Faixa de Gaza", "Abrigos alagados", FONTE_GAZA, "ILUSTRAÇÃO"),
]
pinos = []
for inicio, final, local, img, nome, sub, _, selo_img in eventos:
    a, b = ini(inicio), fim(final)
    transicao = min(1.65, (fim(inicio) - a) / 3)
    localizacao = LOCAIS[local]
    camera.extend([K(a + .65, localizacao), K(b - .20, localizacao)])
    tela(img, a + transicao, b - .04, selo=selo_img)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .55, "fim": a + transicao + .10, "h": 82})
camera.extend([K(ini("f8") + .7, LOCAIS["paraguai"]), K(fim("f8") - .2, LOCAIS["paraguai"])])
tela("paraguai", ini("f8") + 1.45, fim("f8") - .04, selo="ILUSTRAÇÃO · PREVISÃO")
camera.extend([K(ini("f9") + .85, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda quadro: quadro["t"])
assert max(quadro["zoom"] for quadro in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:76px">RIO PARAGUAI</div>'
            '<div class="t2" style="font-size:78px">IGUALA O RECORDE</div>'
            '<div class="t4">9,01 m em Assunção · marca de 1983<br>'
            '<span class="selo-capa">ILUSTRAÇÃO</span></div>'
}]
AZUL = "#5ec8ff"
LARANJA = "#ff9b43"


def painel(fid, palavra, numero, cor, unidade, titulo, linha, dec=0):
    chegada = em(fid, palavra)
    inicio = chegada - 1
    return {
        "ini": max(ini(fid), inicio), "fim": fim(fid),
        "k": titulo, "l": linha,
        "contador": {"de": 0, "ate": numero, "ini": inicio, "dur": 1, "dec": dec, "cor": cor, "unid": unidade},
    }


paineis = [
    painel("f1", "64", 64, LARANJA, "VÍTIMAS",
           "PERU · AVALANCHE DE LAMA", "Ministério Público · 24/12"),
    painel("f2", "9,01", 9.01, AZUL, "METROS",
           "ASSUNÇÃO · RIO PARAGUAI", "Igual ao recorde de maio de 1983", dec=2),
    {**painel("f3", "120", 120, LARANJA, "DIAS",
              "PARAGUAI · CATÁSTROFE CLIMÁTICA", "Decreto de quarta · 23/12"),
     "fim": em("f3", "200") - 1},
    painel("f3", "200", 200, AZUL, "MIL PESSOAS ATINGIDAS",
           "PARAGUAI · MAIS DE", "Balanço do governo · 23/12"),
    {"ini": max(em("f4", "segunda") - .3, ini("f4") + 1.9), "fim": em("f4", "64") - 1, "k": "PERU · NOITE DE SEGUNDA, 21/12",
     "itens": [{"t": em("f4", "avalanche"), "txt": "Avalanche de lama na rodovia Interoceânica"}],
     "l": "San Gabán · região de Puno"},
    painel("f4", "64", 64, LARANJA, "VÍTIMAS",
           "PERU · SAN GABÁN, PUNO", "Ministério Público · 24/12"),
    painel("f5", "357.798", 357798, AZUL, "PESSOAS ATINGIDAS",
           "EQUADOR · TOTAL NACIONAL", "Balanço de quarta · 23/12"),
    {**painel("f6", "89", 89, LARANJA, "VÍTIMAS",
              "EQUADOR · CHUVAS DESDE AGOSTO", "Balanço de quarta · 23/12"),
     "fim": em("f6", "3.480") - 1},
    painel("f6", "3.480", 3480, AZUL, "OCORRÊNCIAS",
           "EQUADOR · CHUVAS DESDE AGOSTO", "Balanço de quarta · 23/12"),
    painel("f7", "1,4", 1.4, AZUL, "MILHÃO DE PESSOAS",
           "FAIXA DE GAZA · QUASE", "Chuva e frio em abrigos · ONU", dec=1),
    {"ini": em("f8", "prevê"), "fim": fim("f8"), "k": "PARAGUAI · PREVISÃO",
     "itens": [{"t": em("f8", "9,50") - .4, "txt": "Rio pode chegar a 9,50 m em Assunção"}], "l": "Entre 26/12 e 5/1"},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f9", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": em("f10", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": False}
fontes = [
    {"ini": 0, "fim": gancho_peru, "html": FONTE_RIO},
    {"ini": gancho_peru, "fim": fim("f1"), "html": FONTE_PERU},
    *[{"ini": ini(e[0]), "fim": fim(e[1]), "html": e[6]} for e in eventos],
    {"ini": ini("f8"), "fim": fim("f8"), "html": FONTE_PREVISAO},
    {"ini": ini("f9"), "fim": DUR, "html": "INEMA · inema.club · mapa NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "seca": "#ff8c1a", "chuvas": "#5ec8ff",
         "cheias": "#5ec8ff"}
LUGAR = {"peru", "gaban", "puno", "gaza", "equador", "paraguai", "assuncao", "inema", "inemaclub", "cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"ANNP · SNGR · 24/12",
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
