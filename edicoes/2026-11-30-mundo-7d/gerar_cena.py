#!/usr/bin/env python3
"""Clima no Mundo 30/11/2026. Adaptado do modelo 29/11: mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "30/11/2026"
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
    "equador": {"lon": -79.55, "lat": -1.8, "zoom": 3.0},
    "eua": {"lon": -100, "lat": 37, "zoom": 2.45},
    "tailandia": {"lon": 100.52, "lat": 13.76, "zoom": 3.05},
    "gaza": {"lon": 34.35, "lat": 31.4, "zoom": 3.1},
    "peru": {"lon": -80.61, "lat": -5.17, "zoom": 3.05},
    "australia": {"lon": 113.58, "lat": -25.89, "zoom": 3.05},
    "indonesia": {"lon": 101.2, "lat": -.9, "zoom": 3.0},
}
SAT = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [200, 200, 200]}
fim_capa = em("f1", "Austrália") - .15
camera = [K(0, MUNDO), K(fim_capa + .6, LOCAIS["australia"])]
telas = []


def tela(src, a, b, fade=.25):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": a, "fim": b, "fade": fade, "zoom": .025,
                  "selo": "ILUSTRAÇÃO"})


tela("capa", 0, fim_capa, fade=.12)
tela("australia", fim_capa - .10, fim("f1") - .04)
eventos = [
    ("f2", "eua", "Estados Unidos", "Seca · NOAA/NIDIS", "NOAA/NIDIS · dados até 24/11, publicados em 25/11"),
    ("f3", "tailandia", "Tailândia", "Enchentes · NESDC", "NESDC · balanço até 10/11 | DDPM · auxílio de 27/11"),
    ("f4", "gaza", "Faixa de Gaza", "Chuvas e abrigos · OCHA / UNICEF", "OCHA · estimativa de 20/11 | UNICEF · abrigos em 27/11"),
    ("f5", "equador", "Los Ríos · Equador", "Chuvas · SNGR", "Equador · SNGR · SitRep 116 · 30/11 às 12h15 locais"),
    ("f6", "peru", "Piura · Peru", "Recorde de novembro · SENAMHI", "SENAMHI · estação Miraflores | COEN/INDECI · boletim 331"),
    ("f7", "australia", "Shark Bay · Austrália", "Recorde de novembro · BoM", "BoM · estação 006105 · 29/11 | série histórica desde 2000"),
    ("f8", "indonesia", "Sumatra · Indonésia", "Previsão de chuva · BMKG", "BMKG · previsão publicada em 30/11 · chuva forte de 1 a 3/12"),
]
pinos = []
for fid, local, nome, sub, _ in eventos:
    a, b = ini(fid), fim(fid)
    localizacao = LOCAIS[local]
    transicao = min(1.65, (b - a) / 3)
    camera.extend([K(a + .44, localizacao), K(b - .12, localizacao)])
    tela(local, a + transicao, b - .04)
    pinos.append({"nome": nome, "sub": sub, "lon": localizacao["lon"], "lat": localizacao["lat"],
                  "ini": a + .22, "fim": a + transicao + .15, "h": 90})
camera.extend([K(ini("f9") + .7, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2
hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:76px">CHUVAS NO<br>EQUADOR</div>'
            '<div class="t2" style="font-size:94px">MAIS DE 136 MIL</div>'
            '<div class="t4">Pessoas atingidas desde agosto<br>SNGR · SitRep 116<br><span style="display:inline-block;background:#151b22;color:#fff;border-radius:7px;padding:3px 9px;margin-top:7px;font:800 25px Inter;letter-spacing:1px">ILUSTRAÇÃO</span></div>'
}]
AZUL = "#5ec8ff"
LARANJA = "#ff8c1a"


def painel(fid, palavra, numero, dec, cor, unidade, titulo, linha):
    inicio = em(fid, palavra) - 1
    return {
        "ini": max(ini(fid), min(ini(fid) + 1.65, inicio)), "fim": fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": numero, "dec": dec, "ini": inicio, "dur": 1, "cor": cor, "unid": unidade},
        "l": linha,
    }


it = lambda fid, pal, txt: {"t": em(fid, pal), "txt": txt}
paineis = [
    painel("f2", "99,1", 99.1, 1, LARANJA, "MILHÕES EM ÁREAS SOB SECA", "ESTADOS UNIDOS",
           "NOAA/NIDIS · dados até 24/11"),
    painel("f3", "6,8", 6.8, 1, AZUL, "MILHÕES DE ATINGIDOS", "TAILÂNDIA · ENCHENTES",
           "Estimativa até 10/11 · NESDC · auxílio em 27/11"),
    painel("f4", "226", 226, 0, AZUL, "MIL POSSIVELMENTE ATINGIDOS", "FAIXA DE GAZA",
           "Estimativa OCHA para 6–8/11 · UNICEF, 27/11"),
    painel("f5", "136.370", 136370, 0, AZUL, "PESSOAS ATINGIDAS", "EQUADOR · CHUVAS DESDE 29/08",
           "SNGR · SitRep 116 de 30/11 · total nacional"),
    painel("f6", "143", 143, 0, AZUL, "MILÍMETROS EM 24 HORAS", "PIURA · RECORDE DE NOVEMBRO",
           "Marca anterior de novembro · 6,7 mm em 1982"),
    painel("f7", "45", 45, 0, LARANJA, "GRAUS CELSIUS", "SHARK BAY · RECORDE DE NOVEMBRO",
           "Marca anterior de novembro · 44,8 °C em 2015"),
    {"ini": ini("f8") + 1.4, "fim": fim("f8"), "k": "E AGORA? · PREVISÃO",
     "itens": [it("f8", "chuva", "Chuva forte em partes de Sumatra"),
               it("f8", "dezembro", "De 1 a 3 de dezembro")], "l": "Indonésia · BMKG · 30/11"},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [it("f9", "região", "De que região você é?"), it("f9", "cidade", "E de que cidade?")]},
]
cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f10", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": 0, "fim": fim_capa, "html": "Equador · SNGR · SitRep 116 de 30/11"},
    {"ini": fim_capa, "fim": fim("f1"), "html": "Austrália · BoM · Shark Bay Airport · 29/11"},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f9"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]
AM="#FACC15"
CORES={"vitimas":"#ff8c1a","recorde":"#5ec8ff","atingidas":"#5ec8ff","atingidos":"#5ec8ff","calor":"#ff8c1a","chuvas":"#5ec8ff","estimativa":"#ff8c1a","possivelmente":"#ff8c1a"}
LUGAR={"eua","estados","unidos","gaza","equador","esmeraldas","peru","tailandia","piura","australia","shark","bay","sumatra","indonesia","inema","inemaclub","regiao","cidade"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        nxt = len(t["palavras"][i + 1]["w"]) if i + 1 < len(t["palavras"]) else 0
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1 or sum(len(b["w"]) + 1 for b in bloco) + nxt > 18:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(max(a["fim"], b["ini"]), b["ini"])

C={"layout":"canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo":640 if CANTO else 820,
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"SNGR · BoM · 30/11",
   "camera":camera,"sat":SAT,"telas":telas,"pinos":pinos,"hero":hero,
   "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js: {DUR}s, {len(legenda)} blocos, zoom máximo {max(x['zoom'] for x in camera)}, {len(telas)} imagens")
