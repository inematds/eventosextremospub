#!/usr/bin/env python3
"""Clima no Mundo 08/12/2026. Adaptado do modelo 07/12: mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "08/12/2026"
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
    "equador": {"lon": -80.41, "lat": -.59, "zoom": 3.05},
    "gaza": {"lon": 34.35, "lat": 31.40, "zoom": 3.1},
    "nepal": {"lon": 85.32, "lat": 28.17, "zoom": 3.1},
    "bolivia": {"lon": -66.17, "lat": -17.39, "zoom": 3.05},
    "japao": {"lon": 130.42, "lat": 33.58, "zoom": 3.15},
    "australia": {"lon": 150.93, "lat": -34.37, "zoom": 3.15},
    "kaani": {"lon": 80.1, "lat": 3.3, "zoom": 2.8},
}
FONTE_EQUADOR = "SNGR · boletim 131 · EFE em 08/12"
FONTE_GAZA = "OCHA / UNICEF · alagamentos: AP · 08/12"
FONTE_KAANI = "IMD · aviso do ciclone Kaani · 08/12"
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


fim_capa = min(5.0, max(3.0, em("f1", "chuvas")))
gancho_gaza = em("f1", "Gaza")
gancho_kaani = em("f1", "ciclone")
tela("capa", 0, fim_capa + .12, selo="")
tela("equador", fim_capa, gancho_gaza + .12)
tela("gaza", gancho_gaza, gancho_kaani + .10, fade=.13)
tela("kaani", gancho_kaani, fim("f1"), fade=.13)
eventos = [
    ("f2", "equador", "San Vicente · Equador", "Enxurrada em Manabí", "SNGR · boletim 131 · corte de 07/12 às 19h30"),
    ("f3", "gaza", "Faixa de Gaza", "Acampamentos alagados", FONTE_GAZA),
    ("f4", "nepal", "Rasuwa · Nepal", "Cheia de agosto", "NDRRMA / AP · confirmação de 03/12"),
    ("f5", "bolivia", "Vales · Bolívia", "Seca nos vales e no oeste", "Defesa Civil · La Razón e Bolivia TV"),
    ("f6", "japao", "Fukuoka · Japão", "Recorde diário de dezembro", "JMA · estação de Fukuoka · 06/12"),
    ("f7", "australia", "Bellambi · Austrália", "Calor na costa de Nova Gales do Sul", "Bureau of Meteorology · Bellambi AWS · 04/12"),
    ("f8", "kaani", "Oceano Índico", "Ciclone Kaani em mar aberto", FONTE_KAANI),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(1.85, (b - a) / 3)
    # Enquadra a costa australiana sem expor a borda da textura em 180°.
    enquadramento = {**localizacao, "lon": 134.0} if local == "australia" else localizacao
    camera.extend([K(a + .55, enquadramento), K(b - .12, enquadramento)])
    tela(local, a + transicao, b - .03)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .42, "fim": a + transicao - .10, "h": 82})
camera.extend([K(ini("f9") + .65, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:77px">CHEIAS NO EQUADOR</div>'
            '<div class="t2" style="font-size:106px">MAIS DE 180 MIL</div>'
            '<div class="t4">pessoas atingidas desde agosto<br>SNGR · balanço nacional<br>'
            '<span class="selo-capa">ILUSTRAÇÃO</span></div>'
}]
AZUL = "#5ec8ff"
LARANJA = "#ff8c1a"


def painel(fid, palavra, numero, dec, cor, unidade, titulo, linha, visivel_desde=None):
    inicio = em(fid, palavra) - 1
    return {
        "ini": max(ini(fid) if visivel_desde is None else visivel_desde, inicio),
        "fim": fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": numero, "dec": dec, "ini": inicio, "dur": 1, "cor": cor, "unid": unidade},
        "l": linha,
    }


paineis = [
    {**painel("f1", "180", 180, 0, AZUL, "MIL PESSOAS ATINGIDAS",
              "EQUADOR · MAIS DE 180 MIL", "SNGR · total nacional desde 29/08",
              visivel_desde=fim_capa), "fim": gancho_gaza},
    painel("f2", "180.026", 180026, 0, AZUL, "PESSOAS ATINGIDAS DESDE AGOSTO",
           "EQUADOR · TOTAL NACIONAL", "SNGR · boletim 131 · 07/12 às 19h30"),
    painel("f3", "226", 226, 0, AZUL, "MIL PESSOAS ATINGIDAS", "GAZA · MAIS DE 226 MIL",
           "OCHA / UNICEF · acumulado desde 06/11"),
    painel("f4", "3.915", 3915, 0, AZUL, "VÍTIMAS RECONHECIDAS", "NEPAL · CHEIA DE AGOSTO",
           "NDRRMA · antes dadas como desaparecidas · 03/12"),
    painel("f5", "182", 182, 0, LARANJA, "MIL FAMÍLIAS ATINGIDAS", "BOLÍVIA · MAIS DE 182 MIL",
           "Defesa Civil · corte de 30/11"),
    painel("f6", "105", 105, 0, AZUL, "MM DE CHUVA EM UM DIA", "FUKUOKA · RECORDE DE DEZEMBRO",
           "JMA · marca anterior de 79 mm em 04/12/2004"),
    painel("f7", "39,8", 39.8, 1, LARANJA, "°C DE MÁXIMA", "BELLAMBI · RECORDE DE DEZEMBRO",
           "BoM · marca anterior de 38,3 °C na mesma estação"),
    {"ini": ini("f8") + 1.85, "fim": fim("f8"), "k": "E AGORA? · PREVISÃO DO IMD",
     "itens": [{"t": em("f8", "Kaani"), "txt": "Kaani em mar aberto no Índico"},
               {"t": em("f8", "quarta"), "txt": "Deve ganhar força até quarta"}]},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f9", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": em("f10", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": False}
fontes = [
    {"ini": 0, "fim": gancho_gaza, "html": FONTE_EQUADOR},
    {"ini": gancho_gaza, "fim": gancho_kaani, "html": FONTE_GAZA},
    {"ini": gancho_kaani, "fim": fim("f1"), "html": FONTE_KAANI},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f9"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "calor": "#ff8c1a", "chuvas": "#5ec8ff",
         "estimativa": "#ff8c1a", "ciclone": "#5ec8ff"}
LUGAR = {"bolivia", "nepal", "rasuwa", "gaza", "equador", "japao", "fukuoka",
         "australia", "bellambi", "vicente", "kaani", "indico", "inema", "inemaclub", "cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · OCHA · JMA · 08/12",
   "camera":camera,"sat":SAT,"telas":telas,"pinos":pinos,"hero":hero,
   "paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
ESTILO = """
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
