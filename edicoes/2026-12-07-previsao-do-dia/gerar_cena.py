#!/usr/bin/env python3
"""Previsão do Dia 07/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "07/12/2026"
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


CAPA = 2.05
BR = (-53.0, -13.5, 4.15)
OESTE = (-53.8, -26.9, 5.6)
SUL = (-52.0, -27.4, 5.12)
AVISO = (-51.8, -20.1, 4.95)
CO_SE = (-50.9, -19.6, 4.75)
CORREDOR = (-55.3, -18.2, 4.68)

camera = [chave(0, *OESTE, 12, -8), chave(CAPA, *OESTE, 12, -8)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", OESTE, 16, -8, -4),
    ("f2", OESTE, 55, -12, 10),
    ("f3", SUL, 8, 0, 5),
    ("f4", AVISO, 6, 0, -4),
    ("f5", CO_SE, 10, 0, 2),
    ("f6", CORREDOR, 13, -6, 5),
    ("f7", OESTE, 10, 0, -3),
    ("f8", OESTE, 12, -3, 5),
    ("f9", SUL, 8, 6, 0),
    ("f10", OESTE, 12, 0, -6),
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
assert len(quadros) == 47 and all(p.is_file() for p in quadros)
assert TS[0] == "2026-12-06T13:00:00Z" and TS[-1] == "2026-12-07T12:30:00Z"
horas = list(map(brt, TS))
IR_DE, IR_ATE = horas[0], horas[-1]
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f3"), "fim": fim("f3"), "dur": fim("f3") - ini("f3"),
           "alfa": .88, "rotulo": "GOES-19 · IR observado"},
}

UFS_SUL = {"RS", "SC", "PR"}
UFS_CO_SE = {"MT", "MS", "GO", "SP", "MG", "RJ", "ES"}
avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]
laranja = next(a for a in avisos if a["id"] == 56624)
cod_laranja = set(filter(None, laranja["geocodes"].split(",")))
ufs_ibge = {"31": "MG", "35": "SP", "41": "PR", "50": "MS", "51": "MT", "52": "GO"}
UFS_LARANJA = {ufs_ibge[c[:2]] for c in cod_laranja}
assert len(cod_laranja) == 832 and UFS_LARANJA == set(ufs_ibge.values())
assert (laranja["descricao"], laranja["severidade"]) == ("Tempestade", "Perigo")
assert laranja["inicio"] == "2026-12-07 09:00" and laranja["fim"] == "2026-12-07 23:59"
INMET = f"INMET · aviso laranja {laranja['id_aviso']} · até 23h59"
GOES = f"NOAA/GOES-19 · {IR_DE} a {IR_ATE} (Brasília)"

dias = json.loads((B / "previsao7d.json").read_text())["por_dia"]
assert [d["dia"] for d in dias] == [f"2026-12-{d:02d}" for d in range(7, 14)]
grafico_sul = {
    "rotulos": [d["dia"][-2:] for d in dias], "unid": "mm",
    "series": [{"nome": "3 capitais do Sul", "cor": "#5ec8ff",
                "v": [d["por_regiao_mm"]["S"] for d in dias]}],
    "previsto_a_partir": 0,
}

# A projeção informa uma faixa regional, sem lâmina pontual por município.
# As duas bases ficam no oeste do Sul e representam os limites da faixa.
colunas = [{
    "id": "acumulado-oeste", "ini": ini("f2"), "fim": fim("f2"),
    "raio": 43000, "cor": AZUL, "escala": 1900, "varredura": 1,
    "dados": [{"p": [-53.2, -25.75], "v": 200, "id": "200", "cor": AZUL},
              {"p": [-54.65, -28.15], "v": 300, "id": "300", "cor": LAR}],
}]
granizo = em("f8", "granizo")
vendavais = em("f8", "vendavais")
enxurradas = em("f10", "enxurradas")
assert granizo < vendavais < fim("f8")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/temporal.png", "ini": granizo, "fim": fim("f8"),
     "fade": .001, "zoom": .04, "selo": "ilustração · granizo e vendaval"},
    {"src": "capa-dia/enxurrada.png", "ini": enxurradas, "fim": FALA["f10"]["palavras"][-1]["f"] + .25,
     "fade": .001, "zoom": .035, "selo": "ilustração · risco de enxurrada"},
]
assert all((AQUI / tela["src"]).is_file() for tela in telas)


def estado(id_, fid, estados, cor, alfa=.29, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(estados), cor=cor, alfa=alfa)


estados = [
    estado("oeste-projecao", "f1", UFS_SUL, AZUL, .30, inicio=CAPA, termino=fim("f2")),
    estado("sul-hoje", "f3", UFS_SUL, AZUL, .24),
    estado("aviso-laranja", "f4", UFS_LARANJA, LAR, .40),
    estado("pancadas-terca", "f5", UFS_CO_SE | {"PR"}, AZUL, .34),
    estado("frente-e-umidade", "f6", UFS_SUL, AZUL, .32),
    estado("oeste-temporais", "f7", UFS_SUL, LAR, .23, termino=granizo),
    estado("pancadas-fim-de-semana", "f9", UFS_SUL, AZUL, .30),
    estado("enxurradas-oeste", "f10", UFS_SUL, LAR, .23, termino=enxurradas),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=25,
                ini=ini(fid)+.85 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Oeste do Sul", "Acumulado até 14/12", -54.0, -26.7, "f1", inicio=CAPA+.2),
    pin("Paraná", "Risco de temporal isolado", -51.8, -24.7, "f3", inicio=em("f3", "temporal")-.4),
    pin("PR, SP, MG, MS, MT e GO", "Áreas em aviso laranja", -50.9, -20.65, "f4"),
    pin("Norte do Paraná", "Pancadas com trovoadas", -51.5, -23.3, "f5", inicio=em("f5", "norte")-.5),
    pin("Fluxo da Amazônia", "Ar quente e úmido", -57.25, -11.5, "f6", inicio=em("f6", "quente")-.4),
    pin("Oeste gaúcho", "Temporais a partir de quarta", -55.0, -28.8, "f7",
        inicio=em("f7", "gaúcho")-.4, termino=em("f7", "catarinense")-.4),
    pin("Oeste e meio-oeste de SC", "Temporais a partir de quarta", -53.1, -26.9, "f7",
        inicio=em("f7", "catarinense")-.4, termino=em("f7", "sudoeste")-.2),
    pin("Sudoeste e oeste do PR", "Temporais a partir de quarta", -53.25, -24.8, "f7",
        inicio=em("f7", "sudoeste")-.2, termino=granizo),
    pin("Oeste do Sul", "Granizo e vendavais possíveis", -53.7, -26.7, "f8", inicio=ini("f8"), termino=granizo),
    pin("Região Sul", "Pancadas de sexta a domingo", -52.15, -27.65, "f9"),
    pin("Oeste do Sul", "Solo sujeito a encharcamento", -53.8, -26.8, "f10", termino=enxurradas),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor="#ff8c1a", dec=0):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1.0,
            "dur": 1.0, "cor": cor, "unid": unid, "dec": dec}


def painel(fid, k, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": k, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


def painel_com_contador(fid, k, itens, l, contador):
    inicio = contador["ini"]
    painel_numerico = painel(fid, k, itens, l, inicio=inicio, contador=contador)
    if inicio <= ini(fid):
        return [painel_numerico]
    return [painel(fid, k, itens, l, termino=inicio), painel_numerico]


volume = conta(300, "f2", "300", "MM", "#5ec8ff")
calor = conta(30, "f3", "30", "°C", "#ff8c1a")
municipios = conta(len(cod_laranja), "f4", "832", "CIDADES")
paineis = [
    painel("f1", "OESTE DO SUL · ATÉ 14/12", ["Até 300 mm de chuva"], "Acumulado previsto",
           inicio=CAPA),
    *painel_com_contador("f2", "OESTE DO SUL · PREVISÃO", ["Faixa de 200 a 300 mm"],
                        "Acumulado até 14/12", volume),
    *painel_com_contador("f3", "SUL · HOJE", ["Pancadas isoladas"], "Máximas previstas perto de 30 °C", calor),
    *painel_com_contador("f4", "HOJE · AVISO LARANJA", ["Risco de tempestade"],
                        "Municípios no aviso do INMET", municipios),
    painel("f5", "TERÇA 08 · PANCADAS", ["Sudeste e Centro-Oeste", "Norte do Paraná"]),
    painel("f6", "QUARTA 09 · SUL", ["Frente fria e ciclone", "Ar úmido da Amazônia"]),
    painel("f7", "OESTE DO SUL · A PARTIR DE QUARTA", ["Risco de temporais"]),
    painel("f8", "RISCO DE TEMPO SEVERO", ["Granizo e vendavais"], termino=granizo),
    painel("f9", "PREVISÃO DE CHUVA · 07–13/12", l="Soma diária em mm nas três capitais do Sul",
           grafico=grafico_sul),
    painel("f10", "FIM DE SEMANA · OESTE DO SUL", ["Risco de enxurradas", "Risco de deslizamentos"],
           termino=enxurradas),
    painel("f11", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f11", "onde"), "txt": "DE ONDE VOCÊ É?"},
                         {"t": em("f11", "tempo"), "txt": "COMO ESTÁ AÍ?"}]
for i, p in enumerate(paineis):
    if i:
        paineis[i - 1]["fim"] = min(paineis[i - 1]["fim"], p["ini"])
    assert p["ini"] < p["fim"], p
    if "contador" in p:
        assert p["contador"]["ini"] + p["contador"]["dur"] < p["fim"], p

cta = {"img": True, "ini": ini("f12"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f12", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f3"), "html": MET},
    {"ini": ini("f3"), "fim": ini("f4"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f4"), "fim": ini("f5"), "html": INMET},
    {"ini": ini("f5"), "fim": ini("f9"), "html": MET},
    {"ini": ini("f9"), "fim": ini("f10"), "html": f"{MET}<br>Open-Meteo · 3 capitais do Sul"},
    {"ini": ini("f10"), "fim": telas[-1]["fim"], "html": MET},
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
