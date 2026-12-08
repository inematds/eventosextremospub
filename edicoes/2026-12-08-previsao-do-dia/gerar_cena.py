#!/usr/bin/env python3
"""Previsão do Dia 08/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "08/12/2026"
MET = "Meteorologia · " + DATA
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / (os.environ.get("TEMPOS") or ("avatar/tempos.json" if AVATAR else "tempos.json"))).read_text())
B = AQUI / "pesquisa/bruto"


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda ou fala), mantendo os tempos."""
    tok = texto.split()
    W = []
    for palavra in t["palavras"]:
        # O Whisper pode separar o milhar ou decimal em duas palavras: "1 .077", "38 ,8".
        if W and re.search(r"\d$", W[-1]["w"]) and re.match(r"^[.,]\d+", palavra["w"]):
            anterior = W[-1]
            W[-1] = {**anterior, "w": anterior["w"] + palavra["w"], "f": palavra["f"]}
        else:
            W.append(palavra)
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
assert [t["id"] for t in T] == list(ROT)
for t in T:
    t["palavras"] = roteiro(t, ROT[t["id"]])
FALA = {t["id"]: t for t in T}


def em(fid, palavra, k=1):
    achou = 0
    for p in FALA[fid]["palavras"]:
        if n(palavra) == n(p["w"]):
            achou += 1
            if achou == k:
                return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in FALA[fid]["palavras"]))


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.6, 2)
LAR, AZUL = [255, 140, 26], [60, 150, 255]

def chave(t, lon, lat, zoom, pitch=0, bearing=0):
    return dict(t=t, lon=lon, lat=lat, zoom=zoom, pitch=pitch, bearing=bearing)


CAPA = 2.1
BR = (-53.0, -13.5, 4.05)
OESTE = (-53.5, -26.6, 5.55)
SUL = (-52.6, -27.4, 5.15)
PANCADAS = (-52.4, -22.5, 5.12)
AVISO = (-51.7, -7.0, 4.8)
CORREDOR = (-54.9, -19.4, 4.65)

camera = [chave(0, *OESTE, 7, -8), chave(CAPA, *OESTE, 7, -8)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", OESTE, 10, -8, -4),
    ("f2", OESTE, 54, -16, 12),
    ("f3", SUL, 8, 0, 5),
    ("f4", PANCADAS, 3, 0, -4),
    ("f5", AVISO, 0, 0, 2),
    ("f6", SUL, 8, -3, 5),
    ("f7", CORREDOR, 9, 0, 2),
    ("f8", OESTE, 9, 0, -4),
    ("f9", OESTE, 8, -2, 2),
    ("f10", BR, 0, 0, 0),
    ("f11", BR, 0, 0, 0),
]:
    if fid != "f1":
        chegada = ini(fid) + min(.85, (fim(fid) - ini(fid)) / 4)
        camera.append(chave(chegada, *regiao, pitch, bearing))
    ultimo = min(fim(fid) - .08, FALA[fid]["palavras"][-1]["f"] + .2)
    if ultimo > camera[-1]["t"]:
        camera.append(chave(ultimo, *regiao, pitch, giro))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
assert TS[0] == "2026-12-07T13:00:00Z" and TS[-1] == "2026-12-08T12:30:00Z"
horas = list(map(brt, TS))
IR_DE, IR_ATE = horas[0], horas[-1]
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f4"), "fim": fim("f4"), "dur": fim("f4") - ini("f4"),
           "alfa": .88, "rotulo": "GOES-19 · IR observado"},
}

AMARELO = [250, 204, 21]
UFS_SUL = {"RS", "SC", "PR"}
avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]
chuvas = next(a for a in avisos if a["id"] == 56633)
municipios = set(filter(None, chuvas["geocodes"].split(",")))
ibge = {"13": "AM", "15": "PA", "17": "TO", "21": "MA", "51": "MT"}
ufs_aviso = {ibge[c[:2]] for c in municipios}
assert len(municipios) == 183 and ufs_aviso == set(ibge.values())
assert (chuvas["descricao"], chuvas["severidade"]) == ("Chuvas Intensas", "Perigo Potencial")
assert chuvas["inicio"] == "2026-12-08 08:55" and chuvas["fim"] == "2026-12-08 23:59"
INMET = f"INMET · aviso amarelo {chuvas['id_aviso']} · até 23h59"
GOES = f"NOAA/GOES-19 · {IR_DE} a {IR_ATE} (Brasília)"

# Bases ilustram os limites da faixa regional, sem quantificar cidades.
colunas = [{
    "id": "acumulado-oeste", "ini": ini("f2") + .65, "fim": fim("f2"),
    "raio": 33500, "cor": AZUL, "escala": 1250, "varredura": 1,
    "dados": [{"p": [-53.9, -25.8], "v": 150, "id": "150", "cor": AZUL},
              {"p": [-52.1, -27.2], "v": 200, "id": "200", "cor": LAR}],
}]

granizo = em("f8", "granizo")
vendavais = em("f8", "vendavais")
enxurradas = em("f9", "enxurradas")
fim_imagem = min(fim("f9"), FALA["f9"]["palavras"][-1]["f"] + .25)
assert granizo < vendavais < fim("f8") and enxurradas < fim_imagem
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/temporal.png", "ini": granizo, "fim": fim("f8"),
     "fade": .001, "zoom": .04, "selo": "ilustração · granizo e vendaval"},
    {"src": "capa-dia/enxurrada.png", "ini": enxurradas, "fim": fim_imagem,
     "fade": .001, "zoom": .035, "selo": "ilustração · risco de enxurrada"},
]
assert all((AQUI / tela["src"]).is_file() for tela in telas)


def estado(id_, fid, estados, cor, alfa=.29, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(estados), cor=cor, alfa=alfa)


estados = [
    estado("oeste-de-sc", "f1", {"SC"}, AZUL, .4, inicio=CAPA),
    estado("oeste-projecao", "f2", UFS_SUL, AZUL, .30),
    estado("frente-quarta", "f3", UFS_SUL, AZUL, .23),
    estado("pancadas-terca", "f4", {"PR", "SP", "MS"}, AZUL, .20),
    estado("aviso-amarelo", "f5", ufs_aviso, AMARELO, .31),
    estado("frente-fria", "f6", UFS_SUL, AZUL, .31),
    estado("umidade-da-amazonia", "f7", UFS_SUL, AZUL, .28),
    estado("oeste-temporais", "f8", UFS_SUL, LAR, .28, termino=granizo),
    estado("enxurradas-oeste", "f9", UFS_SUL, LAR, .25, termino=enxurradas),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=25,
                ini=ini(fid)+.85 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Oeste de SC", "Chuva acumulada prevista", -52.45, -27.15, "f1", inicio=CAPA+.15),
    pin("Sudoeste do Paraná", "Chuva volumosa possível", -53.2, -26.05, "f2",
        inicio=em("f2", "sudoeste")-.2, termino=em("f2", "noroeste")-.16),
    pin("Noroeste do RS", "Chuva volumosa possível", -54.1, -28.15, "f2",
        inicio=em("f2", "noroeste")-.16),
    pin("Região Sul", "Frente fria prevista", -52.9, -29, "f3"),
    pin("Paraná", "Pancadas isoladas", -51.5, -24.4, "f4",
        inicio=em("f4", "Paraná")-.2, termino=em("f4", "São")-.1),
    pin("Sul de SP", "Pancadas isoladas", -48.45, -24.1, "f4",
        inicio=em("f4", "São")-.1, termino=em("f4", "sudoeste")-.1),
    pin("Sudoeste de MS", "Pancadas isoladas", -55.85, -22, "f4", inicio=em("f4", "sudoeste")-.1),
    pin("Tocantins e Pará", "Áreas no aviso do INMET", -50.7, -7.6, "f5", inicio=em("f5", "Tocantins")-.6),
    pin("Sul", "Chuva e trovoadas", -52.4, -28.3, "f6"),
    pin("Amazônia", "Fluxo de umidade rumo ao Sul", -55.1, -13.9, "f7", inicio=em("f7", "Amazônia")-.3),
    pin("Oeste do Sul", "Risco de tempo severo", -53.3, -27.4, "f8", termino=granizo),
    pin("Oeste do Sul", "Risco em solo encharcado", -53.2, -27.5, "f9",
        inicio=ini("f9")+.4, termino=enxurradas),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1.0,
            "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, k, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": k, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


volume = conta(200, "f2", "200", "MM", "#5ec8ff")
cidades = conta(len(municipios), "f5", "183", "CIDADES", "#FACC15")
paineis = [
    painel("f1", "OESTE DE SC · ATÉ DOMINGO", ["200 mm de chuva possíveis"],
           "Acumulado previsto · 09 a 13/12", inicio=CAPA),
    painel("f2", "OESTE DO SUL · CHUVA PREVISTA", ["Menor cenário: 150 a 200 mm"],
           "Acumulado entre quarta e domingo", termino=volume["ini"]),
    painel("f2", "OESTE DO SUL · CHUVA PREVISTA", ["Faixa de 150 a 200 mm"],
           "Acumulado entre quarta e domingo", inicio=volume["ini"], contador=volume),
    painel("f3", "QUARTA · MUDANÇA NO SUL", ["Baixa pressão e frente fria"]),
    painel("f4", "HOJE · TERÇA-FEIRA", ["Calor abafado e pancadas isoladas"],
           "Tarde e noite · PR, sul de SP e sudoeste de MS"),
    painel("f5", "HOJE · AVISO AMARELO", ["Chuvas intensas"],
           "Municípios em um aviso do INMET", inicio=cidades["ini"], contador=cidades),
    painel("f6", "QUARTA E QUINTA · SUL", ["Chuva, trovoadas e temporais isolados"]),
    painel("f7", "SEXTA A DOMINGO · OESTE DO SUL", ["Umidade da Amazônia reforça a chuva"]),
    painel("f8", "OESTE DO SUL · TEMPORAIS", ["Risco de granizo e vendavais"], termino=granizo),
    painel("f9", "OESTE DO SUL · SOLO ENCHARCADO", ["Enxurradas e deslizamentos possíveis"],
           termino=enxurradas),
    painel("f10", "COMENTA AQUI", termino=FALA["f10"]["palavras"][-1]["f"]+.18),
]
paineis[-1]["itens"] = [{"t": em("f10", "onde"), "txt": "DE ONDE VOCÊ É?"},
                         {"t": em("f10", "tempo"), "txt": "COMO ESTÁ AÍ?"}]
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
paineis = [p for p in paineis if p["ini"] < p["fim"]]
for p in paineis:
    if "contador" in p:
        assert p["contador"]["ini"] + p["contador"]["dur"] < p["fim"], p

cta = {"img": True, "ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f4"), "html": MET},
    {"ini": ini("f4"), "fim": cidades["ini"], "html": f"{MET}<br>{GOES}"},
    {"ini": cidades["ini"], "fim": fim("f5"), "html": INMET},
    {"ini": ini("f6"), "fim": fim_imagem, "html": MET},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "vendavais": "#ff8c1a", "granizo": "#ff8c1a", "temporais": "#ff8c1a",
    "enxurradas": "#ff8c1a", "deslizamentos": "#ff8c1a", "tempestades": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "centrooeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "minas", "goias", "hoje", "amanha", "quinta",
         "amazonia", "terca", "quarta", "sexta", "sabado", "domingo", "inemaclub", "onde"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        prox = t["palavras"][i + 1]["w"] if i + 1 < len(t["palavras"]) else ""
        longo = sum(len(b["w"]) + 1 for b in bloco) + len(prox) > 20   # "marcaram 500 milímetros" passava da borda
        if len(bloco) == 3 or longo or w[-1:] in ".?!,:;" or i == len(t["palavras"]) - 1:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(a["fim"] + .12, b["ini"])
# A arte de abertura já traz a manchete, a data e a fonte.
legenda = [{**b, "ini": max(CAPA, b["ini"])} for b in legenda if b["fim"] > CAPA]

C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo":640 if CANTO else 820,
     "padding_topo":220,"duracao":DUR,"marca":"INEMA · PREVISÃO DO DIA","selo":DATA,
     "camera":camera,"sat":SAT,"colunas":colunas,"telas":telas,"estados":estados,"pinos":pinos,
     "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({IR_DE} a {IR_ATE}) · layout {C['layout']}")
