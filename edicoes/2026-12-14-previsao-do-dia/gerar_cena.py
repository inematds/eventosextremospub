#!/usr/bin/env python3
"""Previsão do Dia 14/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "14/12/2026"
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
SUL = {"PR", "SC", "RS"}
BR = (-53.0, -17.0, 3.7)
OESTE = (-53.6, -27.0, 4.85)
tarde = em("f5", "tarde")
camera = [chave(0, *OESTE, 8, -5), chave(CAPA, *OESTE, 8, -5)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", OESTE, 8, -5, 0),
    ("f2", (-54.7, -24.1, 4.38), 12, -9, 1),
    ("f3", OESTE, 12, 1, 4),
    ("f4", (-51.4, -23.1, 4.28), 14, 0, 3),
    ("f5", (-46.43, -23.9, 5.04), 11, -9, -3),
    ("f6", OESTE, 10, 2, -4),
    ("f7", (-53.7, -27.1, 5.13), 54, -17, 15),
    ("f8", (-48.6, -23.4, 4.60), 9, -5, 2),
    ("f9", (-51.6, -24.6, 5.15), 10, 3, -4),
    ("f10", BR, 0, 0, 0),
    ("f11", BR, 0, 0, 0),
]:
    if fid != "f1":
        camera.append(chave(ini(fid) + min(.85, (fim(fid) - ini(fid)) / 4),
                            *regiao, pitch, bearing))
    ultimo = min(fim(fid) - .08, FALA[fid]["palavras"][-1]["f"] + .2)
    if fid == "f5":
        if camera[-1]["t"] < tarde < ultimo:
            camera.append(chave(tarde, *regiao, pitch, giro))
            regiao = (-49.8, -18.8, 4.30)
    if ultimo > camera[-1]["t"]:
        camera.append(chave(ultimo, *regiao, pitch, giro))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 47 and all(p.is_file() for p in quadros)
assert (TS[0], TS[-1]) == ("2026-12-13T13:00:00Z", "2026-12-14T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .79, "rotulo": "GOES-19 · IR observado"},
}

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
ibge = {"11": "RO", "31": "MG", "33": "RJ", "35": "SP", "41": "PR", "42": "SC",
        "43": "RS", "50": "MS", "51": "MT", "52": "GO"}


def conferir_aviso(grupo, id_, inicio, termino, severidade, esperado):
    aviso = next(a for a in avisos[grupo] if a["id"] == id_)
    codigos = set(filter(None, aviso["geocodes"].split(",")))
    por_uf = Counter(ibge[c[:2]] for c in codigos)
    assert por_uf == esperado, por_uf
    assert (aviso["descricao"], aviso["severidade"]) == ("Tempestade", severidade)
    assert (aviso["inicio"], aviso["fim"]) == (inicio, termino)
    return aviso, por_uf


hoje, cidades_uf = conferir_aviso(
    "hoje", 56705, "2026-12-14 09:46", "2026-12-14 23:59", "Perigo",
    {"RS": 457, "PR": 399, "SC": 295, "SP": 79, "MS": 30})
terca, cidades_terca = conferir_aviso(
    "futuro", 56698, "2026-12-15 00:01", "2026-12-15 23:59", "Perigo Potencial",
    {"SP": 645, "PR": 399, "RS": 385, "SC": 295, "MG": 219, "MT": 83, "MS": 79,
     "GO": 52, "RO": 29, "RJ": 18})
assert cidades_uf.total() == 1260 and cidades_terca.total() == 2204
INMET = f"INMET · aviso laranja {hoje['id_aviso']} · 14/12 até 23h59"

granizo = em("f3", "granizo")
enxurrada = em("f6", "enxurradas")
numero_chuva = em("f7", "150")
colunas = [{
    "id": "referencia-regional-chuva", "ini": numero_chuva - 1.2, "fim": fim("f7"),
    "raio": 41000, "cor": AZUL, "escala": 1950, "varredura": 0,
    "dados": [{"p": [-53.73, -27.2], "v": 150, "id": "oeste-do-sul"}],
}]
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/granizo.png", "ini": granizo,
     "fim": min(fim("f3"), granizo + 3.05),
     "fade": .05, "zoom": .035, "selo": "ILUSTRAÇÃO · GRANIZO"},
    {"src": "capa-dia/enxurrada.png", "ini": enxurrada, "fim": fim("f6"),
     "fade": .05, "zoom": .035, "selo": "ILUSTRAÇÃO · ENXURRADA"},
]
assert all(t["ini"] < t["fim"] and (AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("oeste-sul", "f1", SUL, LAR, .30, inicio=CAPA),
    estado("temporais-segunda", "f3", SUL, LAR, .34),
    estado("inmet-laranja", "f4", cidades_uf, LAR, .38),
    estado("sp-calor", "f5", {"SP"}, LAR, .35, termino=tarde),
    estado("temporais-mais-tarde", "f5", {"DF", "GO", "MS", "MT", "ES", "MG", "RJ", "SP"},
           LAR, .25, inicio=tarde),
    estado("janela-de-risco", "f6", SUL, LAR),
    estado("referencia-de-chuva", "f7", SUL, AZUL),
    estado("chuva-quarta", "f8", {"PR", "SC", "SP", "MG", "ES"}, AZUL),
    estado("chuva-sexta", "f9", {"PR"}, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=28,
                ini=ini(fid) + .55 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Oeste do Sul", "Rajadas · até terça", -53.6, -27.7, "f1", inicio=CAPA + .15),
    pin("Sul do Brasil", "Faixa de instabilidade", -53.4, -27.5, "f2"),
    pin("Oeste gaúcho", "Risco de granizo", -55.8, -29.15, "f3",
        inicio=telas[1]["fim"], termino=em("f3", "Paraná")),
    pin("Oeste de SC e PR", "Risco de granizo", -53.4, -25.85, "f3",
        inicio=max(telas[1]["fim"], em("f3", "Paraná") - .65)),
    pin("Litoral de São Paulo", "Calor previsto", -46.4, -24.02, "f5",
        termino=em("f5", "tarde")),
    pin("Oeste do Sul", "Noite e manhã de terça", -53.6, -27.7, "f6",
        termino=enxurrada),
    pin("Oeste do Sul", "Referência regional", -56.4, -29.8, "f7",
        inicio=numero_chuva),
    pin("Oeste de Santa Catarina", "Chuva perde força", -53.0, -27.1, "f8",
        termino=em("f8", "Paraná")),
    pin("Paraná e São Paulo", "Chuva pode ganhar força", -49.4, -24.55, "f8",
        inicio=em("f8", "Paraná")),
    pin("Paraná", "Pancadas a partir de sexta", -51.6, -24.9, "f9"),
]
pinos = [p for p in pinos if p["ini"] < p["fim"]]


def conta(ate, fid, palavra, unid, cor):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1.0,
            "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, titulo, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": titulo, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


cidades = conta(cidades_uf.total(), "f4", "1.260", "MUNICÍPIOS", "#ff8c1a")
calor = conta(37, "f5", "37", "°C", "#FACC15")
chuva = conta(150, "f7", "150", "MM", "#5ec8ff")
paineis = [
    painel("f1", "RAJADAS PREVISTAS", ["Podem passar de 100 km/h"], "Oeste do Sul · até terça", inicio=CAPA),
    painel("f2", "FRENTE FRIA", ["Ar quente e úmido da Amazônia"], "Nuvens observadas por satélite"),
    painel("f3", "RISCO DE GRANIZO", ["Oeste de RS, SC e PR"], inicio=telas[1]["fim"]),
    painel("f4", "AVISO LARANJA · TEMPESTADE", l="Partes de RS, SC, PR, SP e MS",
           inicio=cidades["ini"], contador=cidades),
    painel("f5", "CALOR PREVISTO · ATÉ", l="Litoral paulista", inicio=calor["ini"],
           termino=em("f5", "tarde"), contador=calor),
    painel("f5", "RISCO DE TEMPORAL", ["Sudeste e Centro-Oeste"], l="Pontos isolados · segunda à tarde", inicio=tarde),
    painel("f6", "RISCO DA NOITE À MANHÃ DE TERÇA", ["Oeste do Sul"], termino=enxurrada),
    painel("f7", "ACUMULADO PODE SUPERAR", l="Pontos do oeste do Sul · próximos dias",
           inicio=chuva["ini"], contador=chuva),
    painel("f8", "CHUVA · QUARTA-FEIRA", ["Perde força no oeste de SC", "Pode apertar em PR, SP e sul de MG"]),
    painel("f9", "PANCADAS · A PARTIR DE SEXTA", ["Podem ganhar força no Paraná"]),
    painel("f10", "COMENTA AQUI", termino=FALA["f10"]["palavras"][-1]["f"] + .18),
]
paineis[-1]["itens"] = [{"t": em("f10", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f10", "na"), "txt": "NA SUA CIDADE?"}]
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
paineis = [p for p in paineis if p["ini"] < p["fim"]]
for p in paineis:
    if "contador" in p:
        assert p["ini"] + 1.0 < p["fim"], p

cta = {"img": True, "ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f2"), "html": MET},
    {"ini": ini("f2"), "fim": ini("f3"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f3"), "fim": ini("f4"), "html": MET},
    {"ini": ini("f4"), "fim": ini("f5"), "html": INMET},
    {"ini": ini("f5"), "fim": ini("f6"), "html": MET},
    {"ini": ini("f6"), "fim": enxurrada,
     "html": f"{MET}<br>INMET · aviso amarelo {terca['id_aviso']} · 15/12"},
    {"ini": enxurrada, "fim": ini("f10"), "html": MET},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "alagamento": "#ff8c1a", "temporais": "#ff8c1a", "enxurrada": "#ff8c1a",
    "tempestades": "#ff8c1a", "rajadas": "#ff8c1a", "granizo": "#ff8c1a",
    "enxurradas": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "paraguai", "amazonia", "hoje", "amanha",
         "segunda", "terca", "quarta", "sexta", "inemaclub"}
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
# A abertura já traz a data em tela cheia; o cabeçalho volta com o mapa.
estilo_capa = ('body:has(#telas .tl:first-child[style*="opacity: 1"]) #topo{visibility:hidden}'
               '#marca{text-shadow:0 2px 8px #05080c,0 1px 3px #05080c}')
cena_js = "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
# O inventário do motor lê o JSON entre as primeiras e últimas chaves do arquivo.
estilo_js = json.dumps(estilo_capa).replace("{", r"\u007b").replace("}", r"\u007d")
cena_js += "document.head.appendChild(document.createElement('style')).textContent=" + estilo_js + ";\n"
(AQUI / "cena.js").write_text(cena_js)
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({horas[0]} a {horas[-1]}) · layout {C['layout']}")
