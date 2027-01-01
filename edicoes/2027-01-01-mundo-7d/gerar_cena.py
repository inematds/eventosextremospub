#!/usr/bin/env python3
"""Clima no Mundo 01/01/2027. Mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "01/01/2027"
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
    "equador": {"lon": -79.9, "lat": -0.95, "zoom": 2.85},
    "paraguai": {"lon": -57.63, "lat": -25.29, "zoom": 2.8},
    "saopaulo": {"lon": -46.62, "lat": -23.50, "zoom": 2.8},
    "rs": {"lon": -51.20, "lat": -30.03, "zoom": 2.8},
    "california": {"lon": -119.0, "lat": 34.3, "zoom": 2.7},
    "franca": {"lon": 0.5, "lat": 46.8, "zoom": 2.8},
}
FONTE_RS = "Defesa Civil RS via Agora RS · 31/12"
FONTE_LUZ = "RGE e CEEE Equatorial via Canal Solar · 31/12"
FONTE_KIN = "Governo da RD Congo via EFE · 30/12"
FONTE_EQUADOR = "SNGR via EFE · 31/12"
FONTE_RIO = "ANNP via La Nación · 7h · 01/01"
FONTE_PARAGUAI = "Cecam via ABC Color · 30/12"
FONTE_SP = "Inmet via CNN Brasil · 30/12"
FONTE_CA = "NOAA / WPC · 01/01"
FONTE_ENEDIS = "Enedis via ICI · 19h · 01/01"
FONTE_FR = "Météo-France via ICI · 01/01"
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


gancho = em("f1", "França")
fim_capa = gancho - .35
tela("capa", 0, fim_capa + .12, selo="")
camera.extend([K(fim_capa - .3, LOCAIS["rs"]), K(gancho + .6, LOCAIS["franca"])])
tela("franca2", gancho + .7, fim("f1") - .03)

# (fala inicial, fala final, local no mapa, imagem, nome do pino, subtítulo, fonte, selo da imagem)
eventos = [
    ("f2", "f2", "rs", "rs", "Rio Grande do Sul", "Temporais de 30/12", FONTE_LUZ, "ILUSTRAÇÃO"),
    ("f3", "f3", "franca", "franca", "França", "Tempestade Éric · 01/01", FONTE_FR, "ILUSTRAÇÃO"),
    ("f4", "f4", "kinshasa", "kinshasa", "Kinshasa · RD Congo", "Chuvas de 20 a 24/12", FONTE_KIN, "ILUSTRAÇÃO"),
    ("f5", "f5", "equador", "equador", "Equador", "Chuvas desde agosto", FONTE_EQUADOR, "ILUSTRAÇÃO"),
    ("f6", "f6", "paraguai", "rio", "Assunção · Paraguai", "Rio Paraguai · novo recorde", FONTE_RIO, "ILUSTRAÇÃO"),
    ("f7", "f7", "paraguai", "abrigo", "Paraguai", "Cheia dos rios", FONTE_PARAGUAI, "ILUSTRAÇÃO"),
    ("f8", "f8", "saopaulo", "saopaulo", "São Paulo · Brasil", "Recorde de dezembro", FONTE_SP, "ILUSTRAÇÃO"),
    ("f9", "f9", "california", "california", "Califórnia · EUA", "Previsão até sábado", FONTE_CA, "ILUSTRAÇÃO · PREVISÃO"),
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
camera.extend([K(ini("f10") + .85, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda quadro: quadro["t"])
assert max(quadro["zoom"] for quadro in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:60px">RIO GRANDE DO SUL</div>'
            '<div class="t2" style="font-size:104px">880 MIL ATINGIDOS</div>'
            '<div class="t4">E 550 mil casas sem luz na França<br>'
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
    {**painel("f1", "550", 550, LARANJA, "MIL CASAS SEM LUZ", "FRANÇA · TEMPESTADE ÉRIC", "Noite de sexta, 01/01 · Enedis"),
     "ini": gancho + .2},
    {**painel("f2", "1,2", 1.2, LARANJA, "MILHÃO DE IMÓVEIS SEM LUZ", "RIO GRANDE DO SUL · MAIS DE", "Noite de quarta, 30/12", dec=1),
     "fim": em("f2", "Porto") - .1},
    {"ini": em("f2", "Porto"), "fim": fim("f2"), "k": "PORTO ALEGRE · 31/12",
     "itens": [{"t": em("f2", "Porto") + .1, "txt": "Situação de emergência"}], "l": "Vento acima de 100 km/h na quarta"},
    {**painel("f3", "140", 140, AZUL, "QUILÔMETROS POR HORA", "FRANÇA · RAJADAS ACIMA DE", "Brignogan-Plages, na Bretanha"),
     "fim": em("f3", "sudoeste") - .3},
    {"ini": em("f3", "sudoeste") - .2, "fim": fim("f3"), "k": "GIRONDA E LANDES",
     "itens": [{"t": em("f3", "alerta") - .3, "txt": "Alerta vermelho de enchente"}], "l": "Nível máximo da Météo-France"},
    {**painel("f4", "123", 123, LARANJA, "VÍTIMAS", "KINSHASA · BALANÇO DE 30/12", "Eram 115 em 24/12"),
     "fim": em("f4", "Oito") - .1},
    {"ini": em("f4", "Oito"), "fim": fim("f4"), "k": "KINSHASA · BALANÇO DE 30/12",
     "itens": [{"t": em("f4", "Oito"), "txt": "123 vítimas"},
               {"t": em("f4", "Oito") + .2, "txt": "8 desaparecidos"}], "l": "Chuvas de 20 a 24/12"},
    {**painel("f5", "114", 114, LARANJA, "VÍTIMAS", "EQUADOR · CHUVAS DO EL NIÑO", "Balanço oficial de 31/12"),
     "fim": em("f5", "403") - 1},
    painel("f5", "403", 403, AZUL, "MIL PESSOAS ATINGIDAS", "EQUADOR · MAIS DE", "Desde 29 de agosto"),
    {**painel("f6", "9,41", 9.41, AZUL, "METROS", "ASSUNÇÃO · RIO PARAGUAI", "7h de sexta · 01/01", dec=2),
     "fim": em("f6", "40") - 1},
    painel("f6", "40", 40, LARANJA, "CENTÍMETROS", "ACIMA DO RECORDE DE 1983", "Marca antiga: 9,01 metros"),
    painel("f7", "51", 51, AZUL, "MIL FAMÍLIAS ATINGIDAS", "PARAGUAI · MAIS DE", "51.248 famílias · balanço de 30/12"),
    painel("f8", "37,4", 37.4, LARANJA, "GRAUS", "SÃO PAULO · RECORDE DE DEZEMBRO", "Antes: 37,2 graus · medições desde 1943", dec=1),
    {"ini": ini("f9") + .3, "fim": fim("f9"), "k": "CALIFÓRNIA · PREVISÃO",
     "itens": [{"t": em("f9", "risco") - .3, "txt": "Risco alto de enchente"},
               {"t": em("f9", "mais") - .3, "txt": "Nível 4 de 4"}], "l": "Até a manhã de sábado, 02/01 · NOAA"},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f10", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": em("f11", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": False}
fontes = [
    {"ini": 0, "fim": gancho, "html": FONTE_RS},
    {"ini": gancho, "fim": fim("f1"), "html": FONTE_ENEDIS},
    *[{"ini": ini(e[0]), "fim": fim(e[1]), "html": e[6]} for e in eventos],
    {"ini": ini("f10"), "fim": DUR, "html": "INEMA · inema.club · mapa NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "seca": "#ff8c1a", "chuvas": "#5ec8ff",
         "cheias": "#5ec8ff"}
LUGAR = {"kinshasa", "congo", "california", "franca", "sao", "paulo", "equador", "paraguai", "assuncao", "rio", "grande", "sul", "gaucho", "porto", "alegre", "inema", "inemaclub", "cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · ENEDIS · NOAA · 01/01",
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
