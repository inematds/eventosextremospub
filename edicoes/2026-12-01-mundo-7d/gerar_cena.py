#!/usr/bin/env python3
"""Clima no Mundo 01/12/2026. Adaptado do modelo 30/11: mapa 9:16, imagens por evento, zoom <=3,2. --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "01/12/2026"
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
    "equador": {"lon": -80.46, "lat": -1.05, "zoom": 3.05},
    "eua": {"lon": -100, "lat": 37, "zoom": 2.45},
    "tailandia": {"lon": 100.52, "lat": 13.76, "zoom": 3.05},
    "gaza": {"lon": 34.35, "lat": 31.4, "zoom": 3.1},
    "peru": {"lon": -80.61, "lat": -5.17, "zoom": 3.05},
    "australia": {"lon": 113.58, "lat": -25.89, "zoom": 3.05},
    "los-angeles": {"lon": -118.24, "lat": 34.05, "zoom": 3.05},
}
SAT = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [200, 200, 200]}
fim_capa = em("f1", "mais") - .12
camera = [K(0, MUNDO), K(fim_capa + .6, LOCAIS["equador"])]
telas = []


def tela(src, a, b, fade=.25):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": a, "fim": b, "fade": fade, "zoom": .025,
                  "selo": "ILUSTRAÇÃO"})


tela("capa", 0, fim_capa, fade=.12)
tela("equador", fim_capa - .10, fim("f1") - .04)
eventos = [
    ("f2", "eua", "Estados Unidos", "Seca · NOAA/NIDIS", "NOAA/NIDIS · dados até 24/11, publicados em 25/11"),
    ("f3", "tailandia", "Tailândia", "Enchentes · NESDC", "NESDC · balanço até 10/11 | DDPM · auxílio de 27/11"),
    ("f4", "cabo", "Cidade do Cabo · África do Sul", "Restrições de água", "Prefeitura da Cidade do Cabo · regras em vigor desde 01/12"),
    ("f5", "gaza", "Faixa de Gaza", "Chuvas e abrigos · UNICEF", "UNICEF · situação dos abrigos em 27/11"),
    ("f6", "equador", "Manabí · Equador", "Chuvas e alagamentos", "SNGR · balanço nacional de 30/11 | Ecuavisa · Manabí em 01/12"),
    ("f7", "peru", "Piura · Peru", "Recorde de novembro · SENAMHI", "SENAMHI · estação Miraflores | COEN/INDECI · boletim 331"),
    ("f8", "australia", "Shark Bay · Austrália", "Recorde de novembro · BoM", "BoM · estação 006105 · 29/11 | série desde 2000"),
    ("f9", "los-angeles", "Sul da Califórnia · EUA", "Risco de enxurradas · NWS", "EUA · NOAA/NWS · previsão de 01/12"),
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
camera.extend([K(ini("f10") + .7, MUNDO), K(DUR, {**MUNDO, "lon": 10, "zoom": 1.55})])
camera.sort(key=lambda x: x["t"])
assert max(x["zoom"] for x in camera) <= 3.2
hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:76px">RESTRIÇÃO DE ÁGUA<br>NA CIDADE DO CABO</div>'
            '<div class="t2" style="font-size:98px">4,7 MILHÕES</div>'
            '<div class="t4">de moradores na cidade · África do Sul<br>Prefeitura do Cabo · Associated Press<br>'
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


it = lambda fid, pal, txt: {"t": em(fid, pal), "txt": txt}
paineis = [
    painel("f1", "136", 136, 0, AZUL, "MIL ATINGIDOS, NO MÍNIMO", "CHUVAS NO EQUADOR",
           "SNGR · balanço de 30/11 · desde 29/08"),
    painel("f2", "99,1", 99.1, 1, LARANJA, "MILHÕES EM ÁREAS SOB SECA", "ESTADOS UNIDOS",
           "NOAA/NIDIS · boletim de 25/11"),
    painel("f3", "6,8", 6.8, 1, AZUL, "MILHÕES DE ATINGIDOS", "TAILÂNDIA · ENCHENTES",
           "Estimativa até 10/11 · NESDC · auxílio em 27/11"),
    painel("f4", "10%", 10, 0, LARANJA, "% A MENOS NO CONSUMO", "CIDADE DO CABO · META",
           "Restrições de uso de água em vigor desde 01/12"),
    painel("f5", "226", 226, 0, AZUL, "MIL ATINGIDOS, NO MÍNIMO", "FAIXA DE GAZA",
           "Chuvas de novembro · atualização UNICEF, 27/11"),
    painel("f6", "136", 136, 0, AZUL, "MIL ATINGIDOS, NO MÍNIMO", "EQUADOR · TOTAL NACIONAL",
           "SNGR · SitRep 117 · 136.384 atingidos desde 29/08"),
    painel("f7", "143", 143, 0, AZUL, "MILÍMETROS EM 24 HORAS", "PIURA · RECORDE DE NOVEMBRO",
           "Marca anterior de novembro · 6,7 mm em 1982"),
    painel("f8", "45", 45, 0, LARANJA, "GRAUS CELSIUS", "SHARK BAY · RECORDE DE NOVEMBRO",
           "Marca anterior de novembro · 44,8 °C em 2015"),
    {"ini": ini("f9") + 1.4, "fim": fim("f9"), "k": "E AGORA? · PREVISÃO",
     "itens": [it("f9", "enxurradas", "Risco de enxurradas no sul da Califórnia")], "l": "EUA · NOAA/NWS · 01/12"},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [it("f10", "região", "De que região você é?"), it("f10", "cidade", "E de que cidade?")]},
]
paineis[0]["ini"] = max(paineis[0]["ini"], fim_capa + .16)
cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": 0, "fim": fim_capa, "html": "África do Sul · Prefeitura da Cidade do Cabo · AP"},
    {"ini": fim_capa, "fim": fim("f1"), "html": "Equador · SNGR · balanço nacional de 30/11"},
    *[{"ini": ini(fid), "fim": fim(fid), "html": fonte} for fid, _, _, _, fonte in eventos],
    {"ini": ini("f10"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]
AM="#FACC15"
CORES={"vitimas":"#ff8c1a","recorde":"#5ec8ff","atingidas":"#5ec8ff","atingidos":"#5ec8ff","calor":"#ff8c1a","chuvas":"#5ec8ff","estimativa":"#ff8c1a","possivelmente":"#ff8c1a"}
LUGAR={"eua","estados","unidos","gaza","equador","esmeraldas","peru","tailandia","piura","australia","shark","bay","california","manabi","cabo","africa","sul","inema","inemaclub","regiao","cidade"}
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
   "duracao":DUR,"padding_topo":0 if AVATAR else 200,"marca":"INEMA · CLIMA NO MUNDO","selo":"NOAA · SNGR · 01/12",
   "camera":camera,"sat":SAT,"telas":telas,"pinos":pinos,"hero":hero,
   "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js: {DUR}s, {len(legenda)} blocos, zoom máximo {max(x['zoom'] for x in camera)}, {len(telas)} imagens")
