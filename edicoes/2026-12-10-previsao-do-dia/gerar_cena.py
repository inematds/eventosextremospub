#!/usr/bin/env python3
"""Previsão do Dia 10/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "10/12/2026"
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
SC = (-49.05, -27.8, 6.25)
ATLANTICO = (-51.15, -34.5, 5.05)
TEMPORAIS = (-50.65, -22.55, 4.95)
OESTE = (-53.25, -26.65, 5.2)
RS = (-53.25, -29.8, 5.55)
SUL = (-51.95, -27.55, 4.9)
BR = (-53.0, -15.5, 4.0)
UFS_SUL = {"PR", "SC", "RS"}

camera = [chave(0, *SC, 6, -6), chave(CAPA, *SC, 6, -6)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", SC, 6, -6, -3),
    ("f2", (-49.25, -27.6, 6.35), 24, -12, 1),
    ("f3", ATLANTICO, 6, -3, 1),
    ("f4", TEMPORAIS, 7, -5, 2),
    ("f5", (-49.0, -22.0, 4.75), 4, 2, -2),
    ("f6", (-51.9, -27.6, 5.45), 8, 0, -4),
    ("f7", OESTE, 12, -5, 0),
    ("f8", OESTE, 55, -24, 14),
    ("f9", RS, 7, -4, 3),
    ("f10", SUL, 4, 2, 0),
    ("f11", BR, 0, 0, 0),
    ("f12", BR, 0, 0, 0),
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
assert TS[0] == "2026-12-09T13:00:00Z" and TS[-1] == "2026-12-10T12:30:00Z"
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR observado · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f4"), "fim": fim("f4"), "dur": fim("f4") - ini("f4"),
           "alfa": .79, "rotulo": "GOES-19 · IR observado"},
}

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]
ibge = {"31": "MG", "33": "RJ", "35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS"}


def aviso(id_, descricao, contagem, ufs_esperadas):
    a = next(a for a in avisos if a["id"] == id_)
    municipios = set(filter(None, a["geocodes"].split(",")))
    ufs = {ibge[c[:2]] for c in municipios}
    assert len(municipios) == contagem and ufs == ufs_esperadas
    assert (a["descricao"], a["severidade"]) == (descricao, "Perigo")
    assert (a["inicio"], a["fim"]) == ("2026-12-10 00:00", "2026-12-10 23:59")
    return len(municipios), ufs, f"INMET · aviso laranja {a['id_aviso']} · até 23h59"


total, ufs_tempestade, INMET_T = aviso(56654, "Tempestade", 1100, {"MG", "RJ", "SP", "PR", "SC", "MS"})
_, ufs_vendaval, INMET_V = aviso(56655, "Vendaval", 244, {"SC", "RS"})

# Alturas da projeção regional, sem atribuir valores a cidades específicas.
colunas = [{
    "id": "chuva-oeste", "ini": ini("f8") + .45, "fim": fim("f8"),
    "raio": 27000, "cor": AZUL, "escala": 1080, "varredura": 1.2,
    "dados": [{"p": [-54.3, -27.6], "v": 150, "id": "150", "cor": AZUL},
              {"p": [-53.05, -26.8], "v": 200, "id": "200", "cor": AZUL},
              {"p": [-51.9, -26.35], "v": 300, "id": "300", "cor": LAR}],
}]

rajadas = em("f3", "rajadas")
granizo = em("f6", "granizo")
enxurradas = em("f9", "enxurradas")
fim_granizo = max(fim("f6"), granizo + 1.25)
fim_enxurrada = fim("f9")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/vendaval.png", "ini": rajadas, "fim": fim("f3"),
     "fade": .001, "zoom": .035, "selo": "ilustração · vendaval"},
    {"src": "capa-dia/granizo.png", "ini": granizo, "fim": fim_granizo,
     "fade": .001, "zoom": .035, "selo": "ilustração · granizo"},
    {"src": "capa-dia/enxurrada.png", "ini": enxurradas, "fim": fim_enxurrada,
     "fade": .001, "zoom": .035, "selo": "ilustração · risco de enxurrada"},
]
assert all(t["ini"] < t["fim"] and (AQUI / t["src"]).is_file() for t in telas)
imagens = [{"src": "sat/web/anomalia-borda.webp", "bbox": [-62, -44, -38, -23], "alfa": .9,
            "ini": ini("f3"), "fim": rajadas, "fade": .25}]
MAR = json.loads((B / "anomalia_atlantico.json").read_text())
assert MAR["data"] == "2026-12-09"
MAR_FONTE = "NASA/GIBS · GHRSST MUR · 09/12/2026"


def estado(id_, fid, ufs, cor, alfa=.29, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("calor-sc", "f1", {"SC"}, LAR, .38, inicio=CAPA),
    estado("serra-sc", "f2", {"SC"}, LAR),
    estado("vendaval", "f3", ufs_vendaval, LAR, .35, termino=rajadas),
    estado("temporais-hoje", "f4", {"PR", "MS", "SP", "MG"}, AZUL, .25),
    estado("aviso-laranja", "f5", ufs_tempestade, LAR, .37),
    estado("pancadas-hoje", "f6", {"SC", "RS"}, AZUL, termino=granizo),
    estado("baixa-pressao", "f7", UFS_SUL, AZUL),
    estado("acumulado-previsto", "f8", UFS_SUL, AZUL),
    estado("domingo-rs", "f9", {"RS"}, LAR, termino=enxurradas),
    estado("tendencia", "f10", UFS_SUL, AZUL, .17),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=28,
                ini=ini(fid) + .6 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


valemar = MAR["faixa_c"]
pinos = [
    pin("Santa Catarina", "Até 38 °C previstos", -49.0, -27.9, "f1", inicio=CAPA + .1),
    pin("Litoral sul", "Calor hoje", -48.98, -28.45, "f2", termino=em("f2", "Vale")),
    pin("Vale do Itajaí", "Até 38 °C previstos", -49.32, -26.91, "f2", inicio=em("f2", "Vale")),
    pin("Atlântico Sul", valemar, MAR["lon"], MAR["lat"], "f3",
        inicio=em("f3", "ciclone"), termino=rajadas),
    pin("Centro-norte do PR", "Risco de temporal", -51.2, -23.5, "f4",
        inicio=em("f4", "Paraná") - .3, termino=em("f4", "Mato")),
    pin("Mato Grosso do Sul", "Risco de temporal", -54.35, -21.0, "f4",
        inicio=em("f4", "Mato"), termino=em("f4", "Paulo")),
    pin("SP e sul de MG", "Risco de temporal", -47.55, -22.2, "f4",
        inicio=em("f4", "Paulo")),
    pin("Norte gaúcho e SC", "Pancadas isoladas", -51.6, -27.75, "f6", termino=granizo),
    pin("Oeste do Sul", "Chuva volta a ganhar força", -53.45, -26.9, "f7"),
    pin("Rio Grande do Sul", "Chuva se espalha no domingo", -53.2, -29.7, "f9", termino=enxurradas),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1.0,
            "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, titulo, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": titulo, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


vento = conta(100, "f3", "100", "KM/H", "#ff8c1a")
cidades = conta(total, "f5", "1.100", "MUNICÍPIOS", "#ff8c1a")
volume = conta(300, "f8", "300", "MM", "#5ec8ff")
previsao = json.loads((B / "previsao7d.json").read_text())["por_dia"]
dias = [d for d in previsao if "2026-12-11" <= d["dia"] <= "2026-12-16"]
assert len(dias) == 6
grafico = dict(rotulos=[d["dia"][8:] for d in dias], previsto_a_partir=0,
               series=[dict(nome="Chuva prevista nas 3 capitais somada", cor="#5ec8ff",
                            v=[d["por_regiao_mm"]["S"] for d in dias])])
paineis = [
    painel("f1", "SANTA CATARINA · HOJE", ["Até 38 °C"], "Máxima prevista", inicio=CAPA),
    painel("f2", "VENTO DESCENDO A SERRA", ["Calor no leste catarinense"], "Litoral sul e Vale do Itajaí"),
    painel("f3", "ATLÂNTICO SUL · 09/12", ["Anomalia da temperatura do mar"],
           "No ponto marcado: " + valemar, termino=rajadas),
    painel("f3", "SUDESTE GAÚCHO · HOJE", ["Rajadas previstas"], "Ciclone extratropical",
           inicio=rajadas, contador=vento),
    painel("f4", "TEMPORAIS · HOJE", ["PR, MS, SP e sul de MG"], "Risco de chuva forte em áreas desses estados"),
    painel("f5", "INMET · AVISO LARANJA", ["Tempestade até 23h59"],
           "Partes de MG, RJ, SP, PR, SC e MS", termino=cidades["ini"]),
    painel("f5", "INMET · AVISO LARANJA", ["Tempestade até 23h59"],
           "Partes de MG, RJ, SP, PR, SC e MS", inicio=cidades["ini"], contador=cidades),
    painel("f6", "SC E NORTE GAÚCHO · HOJE", ["Pancadas isoladas"], termino=granizo),
    painel("f6", "RISCO PONTUAL · HOJE", ["Granizo"], inicio=granizo, termino=fim_granizo),
    painel("f7", "SEXTA E SÁBADO · OESTE DO SUL", ["A chuva deve ganhar força"], "Baixa pressão", inicio=fim_granizo),
    painel("f8", "OESTE DO SUL · ATÉ SEGUNDA", ["150 a 200 mm em áreas da região"],
           "Chuva acumulada prevista", termino=volume["ini"]),
    painel("f8", "OESTE DO SUL · ATÉ SEGUNDA", ["Picos localizados"],
           "Chuva acumulada prevista", inicio=volume["ini"], contador=volume),
    painel("f9", "DOMINGO · RIO GRANDE DO SUL", ["Chuva pode se espalhar"], termino=enxurradas),
    painel("f9", "RISCO NO OESTE DO SUL", ["Enxurradas"], inicio=enxurradas, termino=fim_enxurrada),
    painel("f10", "PREVISÃO · CAPITAIS DO SUL", l="Chuva diária somada (mm) · 11 a 16/12", inicio=fim_enxurrada, grafico=grafico),
    painel("f11", "COMENTA AQUI", termino=FALA["f11"]["palavras"][-1]["f"] + .18),
]
paineis[-1]["itens"] = [{"t": em("f11", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f11", "na"), "txt": "NA SUA CIDADE?"}]
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
paineis = [p for p in paineis if p["ini"] < p["fim"]]
for p in paineis:
    if "contador" in p:
        assert p["contador"]["ini"] + p["contador"]["dur"] < p["fim"], p

cta = {"img": True, "ini": ini("f12"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f12", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f3"), "html": MET},
    {"ini": ini("f3"), "fim": rajadas, "html": f"{MET}<br>{MAR_FONTE}"},
    {"ini": rajadas, "fim": ini("f4"), "html": f"{MET}<br>{INMET_V}"},
    {"ini": ini("f4"), "fim": ini("f5"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f5"), "fim": ini("f6"), "html": INMET_T},
    {"ini": ini("f6"), "fim": ini("f10"), "html": MET},
    {"ini": ini("f10"), "fim": ini("f11"), "html": f"{MET}<br>Open-Meteo · projeção para as capitais"},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "rajadas": "#ff8c1a", "calor": "#FACC15", "vendavais": "#ff8c1a", "granizo": "#ff8c1a", "temporais": "#ff8c1a",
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
     "camera":camera,"sat":SAT,"imagens":imagens,"colunas":colunas,"telas":telas,"estados":estados,"pinos":pinos,
     "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
# A abertura já traz a data em tela cheia; o cabeçalho volta com o mapa.
estilo_capa = 'body:has(#telas .tl:first-child[style*="opacity: 1"]) #topo{visibility:hidden}'
cena_js = "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
# O inventário do motor lê o JSON entre as primeiras e últimas chaves do arquivo.
estilo_js = json.dumps(estilo_capa).replace("{", r"\u007b").replace("}", r"\u007d")
cena_js += "document.head.appendChild(document.createElement('style')).textContent=" + estilo_js + ";\n"
(AQUI / "cena.js").write_text(cena_js)
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({horas[0]} a {horas[-1]}) · layout {C['layout']}")
