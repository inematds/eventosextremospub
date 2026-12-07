#!/usr/bin/env python3
"""Clima no Mundo 07/12/2026. Adaptado do modelo 06/12: mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "07/12/2026"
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
    "equador": {"lon": -79.86, "lat": -2.10, "zoom": 3.05},
    "nepal": {"lon": 85.18, "lat": 28.04, "zoom": 3.1},
    "gaza": {"lon": 34.35, "lat": 31.4, "zoom": 3.1},
    "bolivia": {"lon": -66.17, "lat": -17.39, "zoom": 3.05},
    "japao": {"lon": 130.42, "lat": 33.58, "zoom": 3.15},
    "franca": {"lon": 2.4, "lat": 46.6, "zoom": 3.05},
    "amapa": {"lon": -51.08, "lat": 0.04, "zoom": 3.1},
}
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


fim_capa = max(3.0, em("f1", "Equador"))
gancho_japao = em("f1", "Japão")
gancho_amapa = em("f1", "Amapá")
tela("capa", 0, fim_capa + .12, selo="")
tela("equador", fim_capa, gancho_japao + .12)
tela("japao", gancho_japao, gancho_amapa + .10, fade=.13)
tela("amapa", gancho_amapa, fim("f1"), fade=.13)
eventos = [
    ("f2", "equador", "Guayas · Equador", "Chuvas e alagamentos", "SNGR · boletim 129 · 06/12"),
    ("f3", "nepal", "Vale do Trishuli · Nepal", "Cheia de agosto", "NDRRMA · decisão de 01/12"),
    ("f4", "gaza", "Faixa de Gaza", "Acampamentos alagados", "OCHA / UNICEF · Al Jazeera"),
    ("f5", "bolivia", "Cochabamba · Bolívia", "Seca nos vales e no oeste", "Defesa Civil · 02 e 03/12"),
    ("f6", "japao", "Fukuoka · Japão", "Recorde diário de dezembro", "JMA · estação de Fukuoka · 06/12"),
    ("f7", "amapa", "Macapá · Brasil", "Fogo e fumaça no Amapá", "Sema / AP · balanço de 04/12"),
    ("f8", "franca", "França metropolitana", "Estimativa anual de calor", "Météo-France · estimativa de 03/12"),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(1.75, (b - a) / 3)
    camera.extend([K(a + .55, localizacao), K(b - .12, localizacao)])
    tela(local, a + transicao, b - .03)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .42, "fim": a + transicao - .10, "h": 82})
camera.extend([K(ini("f9") + .65, {**MUNDO, "lon": -30}), K(fim("f9") - .1, {**MUNDO, "lon": -22}),
               K(ini("f10") + .65, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:77px">CHEIAS NO EQUADOR</div>'
            '<div class="t2" style="font-size:110px">178.979</div>'
            '<div class="t4">pessoas atingidas desde agosto<br>SNGR · boletim 129 · 06/12<br>'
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
    {**painel("f1", "178.979", 178979, 0, AZUL, "PESSOAS ATINGIDAS",
              "EQUADOR · TOTAL NACIONAL", "SNGR · boletim 129 · acumulado desde 29/08",
              visivel_desde=fim_capa), "fim": gancho_japao},
    {"ini": ini("f2") + 1.75, "fim": fim("f2"), "k": "EQUADOR · TOTAL DESDE AGOSTO",
     "itens": [{"t": em("f2", "domingo"), "txt": "178.979 pessoas atingidas até domingo"},
               {"t": em("f2", "Guayas"), "txt": "Guayas concentra o maior impacto"}]},
    painel("f3", "3.915", 3915, 0, AZUL, "VÍTIMAS RECONHECIDAS", "NEPAL · CHEIA DE AGOSTO",
           "NDRRMA · antes dadas como desaparecidas · decisão de 01/12"),
    painel("f4", "226", 226, 0, AZUL, "MIL PESSOAS ATINGIDAS", "GAZA · MAIS DE 226 MIL",
           "OCHA / UNICEF · desde o início das chuvas em novembro"),
    painel("f5", "182", 182, 0, LARANJA, "MIL FAMÍLIAS ATINGIDAS", "BOLÍVIA · SECA ATINGE MAIS DE 182 MIL",
           "Defesa Civil · dados divulgados em 02/12"),
    painel("f6", "105", 105, 0, AZUL, "MM DE CHUVA EM UM DIA", "FUKUOKA · RECORDE DE DEZEMBRO",
           "JMA · marca anterior: 79 mm em 04/12/2004"),
    painel("f7", "3.455", 3455, 0, LARANJA, "FOCOS DE FOGO EM 2026", "AMAPÁ · RECORDE ANUAL",
           "Sema · até 03/12 · marca anterior: 3.413 em 2004"),
    painel("f8", "15", 15, 1, LARANJA, "°C DE MÉDIA ANUAL ESTIMADA", "FRANÇA · RECORDE DE CALOR",
           "Météo-France · marca anterior: 14,5 °C em 2022"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "E AGORA? · PREVISÃO DA OMM",
     "itens": [{"t": em("f9", "El"), "txt": "El Niño deve continuar"},
               {"t": em("f9", "março"), "txt": "Pelo menos até março de 2027"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f10", "região"), "txt": "De que região você é?"},
               {"t": em("f10", "cidade"), "txt": "E de que cidade?"}]},
]
cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": 0, "fim": gancho_japao, "html": "Equador · SNGR · boletim 129 · 06/12"},
    {"ini": gancho_japao, "fim": gancho_amapa, "html": "Japão · JMA · 06/12"},
    {"ini": gancho_amapa, "fim": fim("f1"), "html": "Brasil · Sema / Amapá · 04/12"},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f9"), "fim": fim("f9"), "html": "OMM · perspectiva do El Niño · 03/12"},
    {"ini": ini("f10"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]
AM = "#FACC15"
CORES = {"vitimas": "#ff8c1a", "recorde": "#5ec8ff", "atingidas": "#5ec8ff",
         "atingidos": "#5ec8ff", "calor": "#ff8c1a", "chuvas": "#5ec8ff",
         "estimativa": "#ff8c1a"}
LUGAR = {"bolivia", "cochabamba", "nepal", "gaza", "equador", "japao", "fukuoka",
         "franca", "amapa", "guayas", "inema", "inemaclub", "regiao", "cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · JMA · SEMA · 07/12",
   "camera":camera,"sat":SAT,"telas":telas,"pinos":pinos,"hero":hero,
   "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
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
