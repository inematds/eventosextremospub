#!/usr/bin/env python3
"""Clima no Mundo 12/12/2026. Adaptado do modelo 11/12: mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "12/12/2026"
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
    "etiopia": {"lon": 39.2, "lat": 9.0, "zoom": 3.05},
    "nepal": {"lon": 85.32, "lat": 28.17, "zoom": 3.10},
    "paraguai": {"lon": -57.63, "lat": -25.29, "zoom": 3.05},
    "gaza": {"lon": 34.35, "lat": 31.40, "zoom": 3.10},
    "equador": {"lon": -79.81, "lat": -1.83, "zoom": 3.05},
    "japao": {"lon": 130.42, "lat": 33.58, "zoom": 3.10},
    "australia": {"lon": 151.21, "lat": -33.87, "zoom": 3.05},
}
FONTE_ETIOPIA = "Centro do Clima da Cruz Vermelha · 10/12"
FONTE_EQUADOR = "SNGR · boletim 140 · 12/12 às 11h no Equador"
SAT = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [200, 200, 200]}
camera = [K(0, MUNDO)]
telas = []


def tela(src, a, b, fade=.25, selo="ILUSTRAÇÃO"):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": round(a, 3), "fim": round(b, 3),
                  "fade": fade, "zoom": .025, "selo": selo})


gancho_equador = em("f1", "chuvas")
gancho_etiopia = em("f1", "Etiópia")
fim_capa = min(5.2, max(3.1, gancho_equador))
tela("capa", 0, fim_capa + .18, selo="")
tela("equador", fim_capa, gancho_etiopia + .15)
tela("etiopia", gancho_etiopia, fim("f1"))
camera.extend([K(fim_capa, LOCAIS["equador"]), K(gancho_etiopia + .6, LOCAIS["etiopia"])])

eventos = [
    ("f2", "etiopia", "Etiópia", "Seca · apelo emergencial da IFRC", FONTE_ETIOPIA),
    ("f3", "nepal", "Rasuwa · Nepal", "Identificação após a cheia de agosto", "NDRRMA · AFP e Nepal News · 06–12/12"),
    ("f4", "paraguai", "Grande Assunção · Paraguai", "Temporal e interrupção do abastecimento", "Essap / AP · ABC Color · 09/12"),
    ("f5", "gaza", "Faixa de Gaza", "Alagamentos nos acampamentos", "OCHA · 10/12 | UNICEF · 27/11"),
    ("f6", "equador", "Guayas · Equador", "Rios ainda transbordados", FONTE_EQUADOR),
    ("f7", "japao", "Fukuoka · Japão", "Recorde diário de dezembro", "JMA · estação de Fukuoka · 06/12"),
    ("f8", "australia", "Sydney · Austrália", "Alerta de calor e previsão para segunda", "Bureau of Meteorology · MetEye"),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(2.1, (b - a) / 3)
    camera.extend([K(a + .45, localizacao), K(b - .12, localizacao)])
    tela(local, a + transicao, min(b - .03, b - 1.0 if fid == "f8" else b))
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .40, "fim": a + transicao - .05, "h": 82})
camera.extend([K(ini("f9") + .65, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:78px">CHUVAS NO EQUADOR</div>'
            '<div class="t2" style="font-size:106px">MAIS DE 225 MIL</div>'
            '<div class="t4">pessoas atingidas desde agosto<br>'
            '<span class="selo-capa">ILUSTRAÇÃO</span></div>'
}]
AZUL = "#5ec8ff"
LARANJA = "#ff9b43"


def painel(fid, palavra, numero, cor, unidade, titulo, linha, desde=None, ate=None):
    inicio = em(fid, palavra) - 1
    return {
        "ini": max(ini(fid) if desde is None else desde, inicio),
        "fim": fim(fid) if ate is None else ate, "k": titulo,
        "contador": {"de": 0, "ate": numero, "ini": inicio, "dur": 1, "cor": cor, "unid": unidade},
        "l": linha,
    }


gaza_novembro = em("f5", "novembro")
paineis = [
    painel("f1", "225", 225, AZUL, "MIL PESSOAS ATINGIDAS",
           "EQUADOR · MAIS DE 225 MIL", "SNGR · 225.132 no boletim de sábado",
           desde=fim_capa, ate=gancho_etiopia),
    painel("f1", "6", 6, LARANJA, "MILHÕES DE PESSOAS",
           "ETIÓPIA · ESTIMATIVA DA SECA", "Centro do Clima da Cruz Vermelha", desde=gancho_etiopia),
    painel("f2", "6", 6, LARANJA, "MILHÕES DE PESSOAS",
           "ETIÓPIA · ESTIMATIVA DA SECA", "Cerca de 6 milhões em mais de 90 distritos"),
    painel("f3", "3.915", 3915, AZUL, "VÍTIMAS RECONHECIDAS",
           "NEPAL · CHEIA DE RASUWA", "Grupo antes registrado como desaparecido"),
    painel("f4", "800", 800, AZUL, "MIL PESSOAS SEM ÁGUA",
           "PARAGUAI · ESTIMATIVA DA ESSAP", "Grande Assunção · impacto inicial"),
    painel("f5", "510", 510, AZUL, "LOCAIS COM ABRIGOS DANIFICADOS",
           "GAZA · RELATÓRIO DA OCHA", "Notificações de 2 a 7 de dezembro",
           ate=gaza_novembro),
    painel("f5", "226", 226, AZUL, "MIL PESSOAS ATINGIDAS",
           "GAZA · MAIS DE 226 MIL", "OCHA / UNICEF · balanço de novembro",
           desde=gaza_novembro),
    painel("f6", "60", 60, AZUL, "VÍTIMAS DESDE AGOSTO",
           "EQUADOR · BALANÇO DE SÁBADO", "Guayas: 54.345 pessoas atingidas"),
    painel("f7", "105", 105, AZUL, "MM DE CHUVA EM UM DIA",
           "FUKUOKA · RECORDE DE DEZEMBRO", "Marca anterior: 79 mm em 04/12/2004"),
    {"ini": em("f8", "alertas"), "fim": fim("f8") - .85, "k": "PREVISÃO · AUSTRÁLIA",
     "itens": [{"t": em("f8", "calor"), "txt": "Alertas de calor"},
               {"t": em("f8", "tempestade"), "txt": "Chance de tempestade em Sydney na segunda"}],
     "l": "Bureau of Meteorology · MetEye"},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f9", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": em("f10", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": False}
fontes = [
    {"ini": 0, "fim": fim_capa, "html": FONTE_EQUADOR},
    {"ini": fim_capa, "fim": gancho_etiopia, "html": FONTE_EQUADOR},
    {"ini": gancho_etiopia, "fim": fim("f1"), "html": FONTE_ETIOPIA},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f9"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "calor": "#ff8c1a", "chuvas": "#5ec8ff",
         "estimativa": "#ff8c1a", "ciclone": "#5ec8ff"}
LUGAR = {"etiopia", "paraguai", "assuncao", "nepal", "rasuwa", "gaza", "equador", "japao", "fukuoka",
         "australia", "sydney", "guayas", "inema", "inemaclub", "cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · OCHA · JMA · 12/12",
   "camera":camera,"sat":SAT,"telas":telas,"pinos":pinos,"hero":hero,
   "paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
ESTILO = """
body #telas .tl { inset: 134px 0 auto; height: 924px; }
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
body.cn .painel .n { font-size: 78px; }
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
