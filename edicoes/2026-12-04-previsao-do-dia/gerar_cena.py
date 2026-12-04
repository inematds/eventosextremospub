#!/usr/bin/env python3
"""Previsão do Dia 04/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "04/12/2026"
MET = "Meteorologia · " + DATA
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / (os.environ.get("TEMPOS") or ("avatar/tempos.json" if AVATAR else "tempos.json"))).read_text())
B = AQUI / "pesquisa/bruto"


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
LAR, AMA, AZUL = [255, 140, 26], [250, 204, 21], [60, 150, 255]

def chave(t, lon, lat, zoom, pitch=0, bearing=0):
    return dict(t=t, lon=lon, lat=lat, zoom=zoom, pitch=pitch, bearing=bearing)


CAPA = 2.05
BR = (-53.0, -12.7, 4.55)
AM_MT = (-64.4, -9.8, 5.08)
SUL = (-51.8, -27.1, 5.38)
CO_SE = (-48.5, -18.7, 5.04)
OESTE = (-54.1, -26.7, 5.72)
LESTE = (-49.55, -26.1, 5.95)
PR_SC = (-51.4, -25.7, 5.65)

camera = [chave(0, *AM_MT, 12, -6), chave(CAPA, *AM_MT, 12, -6)]
for fid, regiao, pitch, bearing in [
    ("f1", AM_MT, 16, -5),
    ("f2", AM_MT, 54, 13),
    ("f3", BR, 6, 0),
    ("f4", CO_SE, 14, 0),
    ("f5", OESTE, 13, 1),
    ("f6", LESTE, 10, -1),
    ("f7", PR_SC, 11, 3),
    ("f8", SUL, 18, -6),
    ("f9", SUL, 28, 10),
    ("f10", PR_SC, 12, 0),
    ("f11", BR, 0, 0),
    ("f12", BR, 0, 0),
]:
    if fid != "f1":
        chegada = ini(fid) + min(.85, (fim(fid) - ini(fid)) / 4)
        camera.append(chave(chegada, *regiao, pitch, -14 if fid == "f2" else bearing))
    ultimo = min(fim(fid) - .08, FALA[fid]["palavras"][-1]["f"] + .2)
    if ultimo > camera[-1]["t"]:
        camera.append(chave(ultimo, *regiao, pitch, bearing))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 47 and all(p.is_file() for p in quadros)
horas = list(map(brt, TS))
IR_DE, IR_ATE = horas[0], horas[-1]
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f4"), "fim": fim("f4"), "dur": fim("f4") - ini("f4"),
           "alfa": .88, "rotulo": "GOES-19 · IR observado"},
}

UFS_SUL = {"RS", "SC", "PR"}
UFS_CO_SE = {"MT", "MS", "GO", "DF", "SP", "MG", "RJ", "ES"}
avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]}
laranja = avisos[56594]
amarelo = avisos[56592]
cod_laranja = set(filter(None, laranja["geocodes"].split(",")))
cod_amarelo = set(filter(None, amarelo["geocodes"].split(",")))
assert len(cod_laranja) == 94 and len(cod_amarelo) == 2368
assert cod_laranja <= cod_amarelo
assert (laranja["descricao"], laranja["severidade"]) == ("Tempestade", "Perigo")
assert (amarelo["descricao"], amarelo["severidade"]) == ("Tempestade", "Perigo Potencial")
assert all(a["fim"] == "2026-12-04 23:59" for a in (amarelo, laranja))
assert "50 e 100 mm/dia" in laranja["riscos"][0]
ufs = dict(zip(
    ("11", "12", "13", "15", "17", "21", "22", "23", "24", "25", "26", "29",
     "31", "32", "33", "35", "50", "51", "52", "53"),
    ("RO", "AC", "AM", "PA", "TO", "MA", "PI", "CE", "RN", "PB", "PE", "BA",
     "MG", "ES", "RJ", "SP", "MS", "MT", "GO", "DF"),
))
UFS_LARANJA = {ufs[c[:2]] for c in cod_laranja}
UFS_AMARELO = {ufs[c[:2]] for c in cod_amarelo}
assert UFS_LARANJA == {"AC", "AM", "MT", "PA", "RO"} and len(UFS_AMARELO) == 20
INMET_LAR = f"INMET · aviso laranja {laranja['id_aviso']} · 04/12 até 23h59"
INMET_AMA = f"INMET · aviso amarelo {amarelo['id_aviso']} · 04/12 até 23h59"
GOES = f"NOAA/GOES-19 · {IR_DE} a {IR_ATE} (Brasília)"

granizo = em("f2", "granizo")
# Altura proporcional ao limite inferior e superior do aviso regional.
colunas = [{
    "id": "faixa-inmet", "ini": ini("f2"), "fim": granizo,
    "raio": 48000, "cor": AZUL, "escala": 2800, "varredura": 1,
    "dados": [{"p": [-65.3, -9.1], "v": 50, "id": "50", "cor": AZUL},
              {"p": [-63.2, -9.1], "v": 100, "id": "100", "cor": LAR}],
}]
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/granizo.png", "ini": granizo, "fim": ini("f3"),
     "fade": .001, "zoom": .03, "selo": "ilustração · risco previsto"},
]
assert all((AQUI / tela["src"]).is_file() for tela in telas)


def estado(id_, fid, estados, cor, alfa=.29, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(estados), cor=cor, alfa=alfa)


estados = [
    estado("laranja", "f1", UFS_LARANJA, LAR, .40, inicio=CAPA, termino=granizo),
    estado("amarelo", "f3", UFS_AMARELO, AMA, .28),
    estado("pancadas-co-se", "f4", UFS_CO_SE, AZUL),
    estado("calor-sul", "f5", UFS_SUL, LAR),
    estado("chuvisco-leste", "f6", {"SC", "PR"}, AZUL),
    estado("pancadas-sabado", "f7", {"PR", "SC"}, AZUL),
    estado("baixa-domingo", "f8", UFS_SUL, AZUL, .36),
    estado("frente-fria", "f9", UFS_SUL, AZUL, .36),
    estado("tendencia-pr-sc", "f10", {"PR", "SC"}, AZUL, .34),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=32,
                ini=ini(fid)+.85 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Norte e MT", "Áreas em aviso laranja", -63.7, -8.1, "f1", inicio=CAPA+.2),
    pin("Centro-Oeste e Sudeste", "Pancadas com trovoadas", -47.2, -19.9, "f4"),
    pin("Oeste do Sul", "Calor previsto", -53.6, -25.8, "f5"),
    pin("Grande Curitiba", "Nuvens e chuviscos", -49.27, -25.43, "f6"),
    pin("Vale do Itajaí", "Chuviscos isolados", -49.05, -27.05, "f6"),
    pin("Norte do Paraná", "Pancadas de manhã", -51.16, -23.31, "f7"),
    pin("Chapecó", "Pancadas à tarde", -52.62, -27.10, "f7"),
    pin("Sul", "Risco maior à noite", -51.26, -26.95, "f8"),
    pin("Sul", "Frente fria · 09–10/12", -51.2, -26.65, "f9"),
    pin("Paraná", "Chuva mais volumosa", -51.5, -24.85, "f10"),
    pin("Santa Catarina", "Chuva mais volumosa", -50.4, -27.25, "f10"),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor="#ff8c1a"):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1.0,
            "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, k, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": k, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


gancho = conta(len(cod_laranja), "f1", "94", "CIDADES")
volume = conta(100, "f2", "100", "MM", "#5ec8ff")
total = conta(len(cod_amarelo), "f3", "2.368", "CIDADES", "#FACC15")
calor = conta(30, "f5", "30", "°C")
paineis = [
    painel("f1", "SEXTA 04 · AVISO LARANJA", ["Risco de tempestade"], "Áreas do Norte e do norte de MT",
           inicio=CAPA, contador=gancho),
    painel("f2", "NORTE E MT · CHUVA PREVISTA", ["De 50 a 100 mm no dia"], "Faixa do aviso laranja",
           termino=granizo, contador=volume),
    painel("f3", "BRASIL · AVISO AMARELO", ["Risco de tempestade"], "Municípios no aviso até 23h59",
           contador=total),
    painel("f4", "SUDESTE E CENTRO-OESTE", ["Pancadas com trovoadas"], "Previsão de sexta a domingo"),
    painel("f5", "SEXTA 04 · MÁXIMA PREVISTA", ["Pode passar deste valor"], "Oeste do Sul", contador=calor),
    painel("f6", "SEXTA 04 · LESTE DE PR E SC", ["Nuvens e chuviscos"], "Grande Curitiba e faixa leste de SC"),
    painel("f7", "SÁBADO 05 · PANCADAS", ["Norte do PR de manhã", "Chapecó à tarde"]),
    painel("f8", "DOMINGO 06 · SUL", ["Baixa pressão", "Risco de temporais à noite"]),
    painel("f9", "QUARTA 09 → QUINTA 10", ["Frente fria no Sul", "Possível ciclone extratropical"]),
    painel("f10", "12 A 14/12 · TENDÊNCIA", ["Chuva mais volumosa"], "Paraná e Santa Catarina",
           termino=FALA["f10"]["palavras"][-1]["f"]+.2),
    painel("f11", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f11", "onde"), "txt": "DE ONDE VOCÊ É?"},
                         {"t": em("f11", "tempo"), "txt": "COMO ESTÁ AÍ?"}]
for i, p in enumerate(paineis):
    if "contador" in p and p["contador"] is not gancho:
        p["ini"] = min(p["ini"], p["contador"]["ini"])
    if i:
        paineis[i - 1]["fim"] = min(paineis[i - 1]["fim"], p["ini"])
    assert p["ini"] < p["fim"], p
    if "contador" in p:
        assert p["contador"]["ini"] + p["contador"]["dur"] < p["fim"], p

cta = {"img": True, "ini": ini("f12"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f12", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f3"), "html": INMET_LAR},
    {"ini": ini("f3"), "fim": fim("f3"), "html": INMET_AMA},
    {"ini": ini("f4"), "fim": fim("f4"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f5"), "fim": paineis[-2]["fim"], "html": MET},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "granizo": "#ff8c1a", "vento": "#ff8c1a", "temporais": "#ff8c1a", "aviso": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "centrooeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "minas", "goias", "hoje", "amanha", "quinta",
         "sexta", "sabado", "domingo", "inemaclub", "onde"}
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
