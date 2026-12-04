#!/usr/bin/env python3
"""Clima no Mundo 04/12/2026. Adaptado do modelo 03/12: mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "04/12/2026"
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
    "cabo": {"lon": 18.42, "lat": -33.92, "zoom": 3.05},
    "equador": {"lon": -79.75, "lat": -1.9, "zoom": 3.05},
    "seca-eua": {"lon": -91.13, "lat": 34.47, "zoom": 2.95},
    "gaza": {"lon": 34.35, "lat": 31.4, "zoom": 3.1},
    "franca": {"lon": 2.4, "lat": 46.6, "zoom": 3.05},
    "california": {"lon": -118.15, "lat": 33.82, "zoom": 3.05},
    "australia": {"lon": 118.63, "lat": -20.38, "zoom": 3.05},
}
SAT = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [200, 200, 200]}
# Mantém o recorte do Pacífico dentro dos limites da textura Blue Marble.
PACIFICO = {"lon": -123, "lat": 0, "zoom": 2.85}
fim_capa = max(3.0, em("f1", "Equador") - .15)
camera = [K(0, MUNDO)]
telas = []


def tela(src, a, b, fade=.25):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": a, "fim": b, "fade": fade, "zoom": .025,
                  "selo": "ILUSTRAÇÃO"})


troca_capa = max(3.0, em("f1", "represas") - .08)
if troca_capa < fim_capa - .5:
    tela("capa", 0, troca_capa, fade=.12)
    tela("cabo", troca_capa - .1, fim_capa)
else:
    tela("capa", 0, fim_capa, fade=.12)
tela("equador", fim_capa - .10, fim("f1") - .04)
eventos = [
    ("f2", "seca-eua", "Estados Unidos contíguos", "Seca · baixo Mississippi", "NOAA/NIDIS · boletim de 03/12 · dados de 01/12"),
    ("f3", "cabo", "Cidade do Cabo · África do Sul", "Restrições de uso de água", "Prefeitura da Cidade do Cabo · leitura de 04/12"),
    ("f4", "gaza", "Faixa de Gaza", "Abrigos alagados", "UNICEF · balanço de 27/11 | Associated Press · 04/12"),
    ("f5", "equador", "Guayas · Equador", "Chuvas e alagamentos", "SNGR · boletim 124 · corte de 04/12 às 10h locais"),
    ("f6", "franca", "França metropolitana", "Recorde anual de calor", "Météo-France · estimativa de 03/12 | balanço de 2022"),
    ("f7", "california", "Long Beach · Califórnia", "Recorde diário de chuva", "NOAA/NWS · aeroporto de Long Beach | NOAA/NCEI · série histórica"),
    ("f8", "australia", "Port Hedland · Austrália", "Mínima recorde de novembro", "BoM · balanço de novembro · Port Hedland Airport"),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(1.65, (b - a) / 3)
    camera.extend([K(a + .44, localizacao), K(b - .12, localizacao)])
    tela(local, a + transicao, b - .04)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .16, "fim": a + transicao, "h": 90})
camera.extend([K(ini("f9") + .6, PACIFICO), K(fim("f9") - .1, PACIFICO),
               K(ini("f10") + .7, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2
hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:80px">REPRESAS DO CABO</div>'
            '<div class="t2" style="font-size:118px">65,7%</div>'
            '<div class="t4">da capacidade em 04/12<br>Prefeitura da Cidade do Cabo<br>'
            '<span style="display:inline-block;background:#151b22;color:#fff;border-radius:7px;padding:3px 9px;margin-top:7px;font:800 25px Inter;letter-spacing:1px">ILUSTRAÇÃO</span></div>'
}]
AZUL = "#5ec8ff"
LARANJA = "#ff8c1a"


def painel(fid, palavra, numero, dec, cor, unidade, titulo, linha):
    inicio = em(fid, palavra) - 1
    return {
        "ini": max(ini(fid), inicio), "fim": fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": numero, "dec": dec, "ini": inicio, "dur": 1, "cor": cor, "unid": unidade},
        "l": linha,
    }


paineis = [
    painel("f2", "84,3", 84.3, 1, LARANJA, "MILHÕES EM ÁREAS DE SECA", "EUA · 48 ESTADOS CONTÍGUOS",
           "NOAA/NIDIS · seca moderada ou pior · dados de 01/12"),
    painel("f3", "65,7%", 65.7, 1, LARANJA, "% DA CAPACIDADE", "CIDADE DO CABO · REPRESAS",
           "Leitura de 04/12 · restrições desde 01/12"),
    painel("f4", "226", 226, 0, AZUL, "MIL PESSOAS ATINGIDAS, NO MÍNIMO", "FAIXA DE GAZA",
           "UNICEF · balanço de 27/11, desde as chuvas de 06/11"),
    painel("f5", "154.824", 154824, 0, AZUL, "PESSOAS ATINGIDAS", "EQUADOR · TOTAL NACIONAL",
           "SNGR · boletim 124 · acumulado desde 29/08"),
    painel("f6", "15", 15, 0, LARANJA, "°C DE MÉDIA ANUAL ESTIMADA", "FRANÇA · RECORDE DE CALOR",
           "Marca anterior · 14,5 °C em 2022 · série desde 1900"),
    painel("f7", "103", 103, 0, AZUL, "MILÍMETROS EM 01/12", "AEROPORTO DE LONG BEACH",
           "Recorde diário anterior · 100 mm em 2017"),
    painel("f8", "30,5", 30.5, 1, LARANJA, "°C DE TEMPERATURA MÍNIMA", "PORT HEDLAND · RECORDE DE NOVEMBRO",
           "Marca anterior de novembro · 29,9 °C em 1973"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "E AGORA? · PREVISÃO DA OMM",
     "itens": [{"t": em("f9", "Niño"), "txt": "El Niño no Pacífico Equatorial"},
               {"t": em("f9", "março"), "txt": "Persistência até março de 2027"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f10", "região"), "txt": "De que região você é?"},
               {"t": em("f10", "cidade"), "txt": "E de que cidade?"}]},
]
cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": 0, "fim": fim_capa, "html": "África do Sul · Prefeitura da Cidade do Cabo · 04/12"},
    {"ini": fim_capa, "fim": fim("f1"), "html": "Equador · SNGR · boletim 124 · 04/12"},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f9"), "fim": fim("f9"), "html": "OMM · atualização do El Niño de 03/12"},
    {"ini": ini("f10"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]
AM="#FACC15"
CORES={"vitimas":"#ff8c1a","recorde":"#5ec8ff","atingidas":"#5ec8ff","atingidos":"#5ec8ff","calor":"#ff8c1a","chuvas":"#5ec8ff","estimativa":"#ff8c1a","possivelmente":"#ff8c1a"}
LUGAR={"long","beach","california","port","hedland","estados","unidos","gaza","equador","peru","australia","guayas","cabo","africa","sul","franca","metropolitana","nino","inema","inemaclub","regiao","cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"CIDADE DO CABO · SNGR · 04/12",
   "camera":camera,"sat":SAT,"telas":telas,"pinos":pinos,"hero":hero,
   "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
ESTILO = """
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
