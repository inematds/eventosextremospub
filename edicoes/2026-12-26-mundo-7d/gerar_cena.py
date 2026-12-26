#!/usr/bin/env python3
"""Clima no Mundo 26/12/2026. Mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "26/12/2026"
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
    "kinshasa": {"lon": 15.31, "lat": -4.32, "zoom": 2.9},
    "paraguai": {"lon": -57.63, "lat": -25.29, "zoom": 2.8},
    "peru": {"lon": -70.40, "lat": -13.44, "zoom": 2.9},
    "equador": {"lon": -79.65, "lat": .96, "zoom": 2.85},
    "papua": {"lon": 143.8, "lat": -6.4, "zoom": 2.65},
}
FONTE_VITIMAS_EQ = "SNGR via El Universo · 26/12, 10h49"
FONTE_EQUADOR = "SNGR · informe 166 · 25/12"
FONTE_KIN = "Governo da RD Congo via Radio Okapi · 26/12"
FONTE_RIO = "ANNP · leitura das 14h · 26/12"
FONTE_PARAGUAI = "Governo do Paraguai via AFP e EFE · 25 e 26/12"
FONTE_PERU = "COER Puno · reporte 1012 · 25/12"
FONTE_PAPUA = "Centro Nacional de Desastres e ONU · 16/12"
FONTE_PREVISAO = "DMH Paraguai via La Nación · 25/12"
MAPA_BASE = "sat/mundo-integral.jpg"
SAT = {
    "base": MAPA_BASE, "bbox": [-180, -85.051129, 180, 85.051129],
    "tint": [200, 200, 200],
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


gancho_rio = em("f1", "rio")
fim_capa = max(3.0, gancho_rio - .55)
tela("capa", 0, fim_capa + .12, selo="")
camera.extend([K(fim_capa - .3, LOCAIS["equador"]), K(gancho_rio + .24, LOCAIS["paraguai"])])
tela("assuncao", min(gancho_rio + .4, fim("f1") - .6), fim("f1") - .03, selo="ILUSTRAÇÃO")

# (fala inicial, fala final, local no mapa, imagem, nome do pino, subtítulo, fonte, selo da imagem)
eventos = [
    ("f2", "f2", "equador", "esmeraldas", "Esmeraldas · Equador", "Deslizamentos de sexta, 25/12", FONTE_VITIMAS_EQ, "ILUSTRAÇÃO"),
    ("f3", "f3", "equador", "equador", "Equador", "Chuvas desde agosto", FONTE_EQUADOR, "ILUSTRAÇÃO"),
    ("f4", "f4", "kinshasa", "kinshasa", "Kinshasa · RD Congo", "Chuvas de 21 a 24/12", FONTE_KIN, "ILUSTRAÇÃO"),
    ("f5", "f5", "paraguai", "assuncao", "Assunção · Paraguai", "Rio Paraguai · novo recorde", FONTE_RIO, "ILUSTRAÇÃO"),
    ("f6", "f6", "paraguai", "alberdi", "Paraguai", "Enchentes do El Niño", FONTE_PARAGUAI, "ILUSTRAÇÃO"),
    ("f7", "f7", "peru", "peru", "San Gabán · Peru", "Puno · rodovia Interoceânica", FONTE_PERU, "ILUSTRAÇÃO"),
    ("f8", "f8", "papua", "papua", "Papua-Nova Guiné", "Seca do El Niño", FONTE_PAPUA, "ILUSTRAÇÃO"),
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
camera.extend([K(ini("f9") + .9, LOCAIS["paraguai"]), K(fim("f9") - .2, LOCAIS["paraguai"])])
tela("paraguai2", ini("f9") + 1.6, fim("f9") - .04, selo="ILUSTRAÇÃO · PREVISÃO")
camera.extend([K(ini("f10") + .85, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda quadro: quadro["t"])
assert max(quadro["zoom"] for quadro in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:76px">CHUVAS NO EQUADOR</div>'
            '<div class="t2" style="font-size:92px">106 VÍTIMAS</div>'
            '<div class="t4">Desde agosto · balanço deste sábado<br>'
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
    {"ini": gancho_rio, "fim": fim("f1"), "k": "ASSUNÇÃO · RIO PARAGUAI",
     "itens": [{"t": em("f1", "recorde") - .3, "txt": "Novo recorde: 9,11 metros"}], "l": "ANNP · 14h de 26/12"},
    {**painel("f2", "106", 106, LARANJA, "VÍTIMAS",
              "EQUADOR · DESDE AGOSTO", "Balanço de 26/12 · 10h49"),
     "fim": em("f2", "17") - .1},
    {"ini": em("f2", "17") - .1, "fim": fim("f2"), "k": "DENTRO DAS 106 VÍTIMAS",
     "itens": [{"t": em("f2", "17"), "txt": "17 em Esmeraldas e Atacames"}], "l": "Deslizamentos de sexta · 25/12"},
    painel("f3", "372", 372, AZUL, "MIL PESSOAS ATINGIDAS",
           "EQUADOR · MAIS DE", "372.017 · 24 províncias · 25/12"),
    painel("f4", "115", 115, LARANJA, "VÍTIMAS",
           "KINSHASA · PELO MENOS", "Balanço provisório · chuvas de 21 a 24/12"),
    {**painel("f5", "9,11", 9.11, AZUL, "METROS",
              "ASSUNÇÃO · RIO PARAGUAI", "14h de sábado · 26/12", dec=2),
     "fim": em("f5", "1983") - 1},
    painel("f5", "1983", 9.01, LARANJA, "METROS",
           "RECORDE ANTERIOR · MAIO DE 1983", "Superado em 10 centímetros", dec=2),
    {**painel("f6", "200", 200, AZUL, "MIL PESSOAS ATINGIDAS",
              "PARAGUAI · MAIS DE", "Balanço do governo"),
     "fim": em("f6", "sábado") - .3},
    {"ini": em("f6", "sábado") - .3, "fim": fim("f6"), "k": "ALBERDI · RETIRADA PREVENTIVA",
     "itens": [{"t": em("f6", "retirada"), "txt": "Plano: cerca de 2 mil famílias"}], "l": "Saída voluntária · EFE · 26/12"},
    painel("f7", "72", 72, LARANJA, "VÍTIMAS",
           "PERU · SAN GABÁN, PUNO", "Avalanche de 21/12 · balanço de 25/12"),
    painel("f8", "1,82", 1.82, LARANJA, "MILHÃO DE PESSOAS",
           "PAPUA-NOVA GUINÉ · CERCA DE", "Atingidas pela seca · balanço de 16/12", dec=2),
    {"ini": em("f9", "previsão"), "fim": fim("f9"), "k": "PARAGUAI · PREVISÃO",
     "itens": [{"t": em("f9", "chuva") - .3, "txt": "Mais chuva até 5 de janeiro"},
               {"t": em("f9", "9,50") - .4, "txt": "Assunção: entre 9,50 e 9,70 m"}], "l": "Projeção oficial"},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f10", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": em("f11", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": False}
fontes = [
    {"ini": 0, "fim": gancho_rio, "html": FONTE_VITIMAS_EQ},
    {"ini": gancho_rio, "fim": fim("f1"), "html": FONTE_RIO},
    *[{"ini": ini(e[0]), "fim": fim(e[1]), "html": e[6]} for e in eventos],
    {"ini": ini("f9"), "fim": fim("f9"), "html": FONTE_PREVISAO},
    {"ini": ini("f10"), "fim": DUR, "html": "INEMA · inema.club · mapa NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "seca": "#ff8c1a", "chuvas": "#5ec8ff",
         "cheias": "#5ec8ff"}
LUGAR = {"kinshasa", "congo", "peru", "gaban", "puno", "esmeraldas", "alberdi", "papuanova", "guine", "equador", "paraguai", "assuncao", "inema", "inemaclub", "cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · ANNP · 26/12",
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
