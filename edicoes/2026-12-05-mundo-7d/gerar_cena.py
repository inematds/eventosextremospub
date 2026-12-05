#!/usr/bin/env python3
"""Clima no Mundo 05/12/2026. Adaptado do modelo 04/12: mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "05/12/2026"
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
    for p in FALA[fid]["palavras"]:
        if n(palavra) in n(p["w"]):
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
    "seca-eua": {"lon": -91.13, "lat": 34.47, "zoom": 2.95},
    "nepal": {"lon": 85.15, "lat": 28.01, "zoom": 3.1},
    "gaza": {"lon": 34.35, "lat": 31.4, "zoom": 3.1},
    "equador": {"lon": -79.65, "lat": .25, "zoom": 3.05},
    "franca": {"lon": 2.4, "lat": 46.6, "zoom": 3.05},
    "amapa": {"lon": -51.50, "lat": 1.20, "zoom": 3.1},
}
SAT = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [200, 200, 200]}
camera = [K(0, MUNDO)]
telas = []


def tela(src, a, b, fade=.25):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": round(a, 3), "fim": round(b, 3),
                  "fade": fade, "zoom": .025, "selo": "ILUSTRAÇÃO"})


fim_capa = em("f1", "Nepal")
tela("capa", 0, fim_capa + .13)
tela("nepal", fim_capa - .12, fim("f1"))
eventos = [
    ("f2", "seca-eua", "Estados Unidos contíguos", "Seca · baixo Mississippi", "NOAA/NIDIS · boletim de 03/12"),
    ("f3", "nepal", "Vale do Trishuli · Nepal", "Revisão da cheia de agosto", "NDRRMA · AP e Reuters · balanço de 03/12"),
    ("f4", "gaza", "Faixa de Gaza", "Acampamentos alagados", "Governo local / Al Jazeera · 05/12 | OCHA / UNICEF · 27/11"),
    ("f5", "equador", "Esmeraldas · Equador", "Chuvas e rios em alta", "SNGR · boletim 125 · corte de 04/12 às 15h locais"),
    ("f6", "franca", "França metropolitana", "Recorde anual de calor", "Météo-France · estimativa de 03/12 | balanço de 2022"),
    ("f7", "amapa", "Amapá · Brasil", "Recorde anual de focos de fogo", "Sema/AP e INPE · balanço divulgado em 04/12"),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(1.6, (b - a) / 3)
    camera.extend([K(a + .52, localizacao), K(b - .12, localizacao)])
    tela(local, a + transicao, b - .03)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .34, "fim": a + transicao, "h": 82})
camera.extend([K(ini("f8") + .58, LOCAIS["equador"]), K(fim("f8") - .1, LOCAIS["equador"]),
               K(ini("f9") + .65, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:79px">ENCHENTE EM GAZA</div>'
            '<div class="t2" style="font-size:118px">12</div>'
            '<div class="t4">acampamentos alagados<br>Governo local / Al Jazeera · 05/12<br>'
            '<span class="selo-capa">ILUSTRAÇÃO</span></div>'
}]
AZUL = "#5ec8ff"
LARANJA = "#ff8c1a"


def painel(fid, palavra, numero, dec, cor, unidade, titulo, linha, ate=None):
    inicio = em(fid, palavra) - 1
    return {
        "ini": max(ini(fid), inicio), "fim": ate if ate is not None else fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": numero, "dec": dec, "ini": inicio, "dur": 1, "cor": cor, "unid": unidade},
        "l": linha,
    }


paineis = [
    painel("f1", "3.915", 3915, 0, AZUL, "VÍTIMAS RECONHECIDAS", "NEPAL · NOVO BALANÇO",
           "NDRRMA · cheia de agosto · revisão em 03/12"),
    painel("f2", "84,3", 84.3, 1, LARANJA, "MILHÕES EM ÁREAS DE SECA", "EUA · 48 ESTADOS CONTÍGUOS",
           "NOAA/NIDIS · seca moderada ou pior · dados de 01/12"),
    painel("f3", "3.915", 3915, 0, AZUL, "VÍTIMAS RECONHECIDAS", "NEPAL · CHEIA DE AGOSTO",
           "NDRRMA · revisão de 03/12 · recuperação em andamento"),
    painel("f4", "4", 4, 0, AZUL, "MIL ATINGIDOS, NO MÍNIMO", "GAZA · NESTE SÁBADO",
           "Governo local / Al Jazeera · 05/12", ate=em("f4", "226") - 1),
    painel("f4", "226", 226, 0, AZUL, "MIL ATINGIDOS, NO MÍNIMO", "GAZA · BALANÇO DE NOVEMBRO",
           "OCHA / UNICEF · balanço de 27/11 · chuvas desde 06/11"),
    painel("f5", "155.560", 155560, 0, AZUL, "PESSOAS ATINGIDAS", "EQUADOR · TOTAL NACIONAL",
           "SNGR · boletim 125 · acumulado desde 29/08"),
    painel("f6", "15", 15.0, 1, LARANJA, "°C DE MÉDIA ANUAL ESTIMADA", "FRANÇA · RECORDE DE CALOR",
           "Marca anterior · 14,5 °C em 2022 · série desde 1900"),
    painel("f7", "3.455", 3455, 0, LARANJA, "FOCOS DE FOGO EM 2026", "AMAPÁ · RECORDE ANUAL",
           "Marca anterior · 3.413 em 2004 · corte de 03/12"),
    {"ini": ini("f8"), "fim": fim("f8"), "k": "E AGORA? · PREVISÃO DO INAMHI",
     "itens": [{"t": em("f8", "chuvas"), "txt": "Chuvas e trovoadas no Equador"},
               {"t": em("f8", "segunda"), "txt": "Aviso vigente até 22h de segunda (hora local)"}]},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f9", "região"), "txt": "De que região você é?"},
               {"t": em("f9", "cidade"), "txt": "E de que cidade?"}]},
]
cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f10", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": 0, "fim": fim_capa, "html": "Faixa de Gaza · governo local / Al Jazeera · 05/12"},
    {"ini": fim_capa, "fim": fim("f1"), "html": "Nepal · NDRRMA / AP e Reuters · 03/12"},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f8"), "fim": fim("f8"), "html": "INAMHI · aviso meteorológico 92 · válido até 07/12 às 22h locais"},
    {"ini": ini("f9"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]
AM="#FACC15"
CORES={"vitimas":"#ff8c1a","recorde":"#5ec8ff","atingidas":"#5ec8ff","atingidos":"#5ec8ff","calor":"#ff8c1a","chuvas":"#5ec8ff","estimativa":"#ff8c1a","possivelmente":"#ff8c1a"}
LUGAR={"estados","unidos","mississippi","nepal","trishuli","gaza","equador","esmeraldas","franca","amapa","brasil","inema","inemaclub","regiao","cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"AL JAZEERA · AP · 05/12",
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
