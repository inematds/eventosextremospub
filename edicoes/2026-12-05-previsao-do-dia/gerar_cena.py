#!/usr/bin/env python3
"""Previsão do Dia 05/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "05/12/2026"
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
LAR, AMA, AZUL = [255, 140, 26], [250, 204, 21], [60, 150, 255]

def chave(t, lon, lat, zoom, pitch=0, bearing=0):
    return dict(t=t, lon=lon, lat=lat, zoom=zoom, pitch=pitch, bearing=bearing)


CAPA = 2.05
BR = (-53.0, -13.5, 4.5)
AVISO = (-50.2, -21.4, 5.15)
CO_SE = (-49.3, -18.7, 5.05)
OESTE = (-54.0, -26.7, 5.65)
SUL = (-51.8, -27.8, 5.36)
TERESINA = (-42.81, -5.09, 5.7)
UMIDADE = (-54.4, -17.4, 4.75)

camera = [chave(0, *AVISO, 12, -6), chave(CAPA, *AVISO, 12, -6)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", AVISO, 12, -6, -4),
    ("f2", AVISO, 55, -18, 22),
    ("f3", CO_SE, 10, 0, 3),
    ("f4", OESTE, 14, -4, 5),
    ("f5", TERESINA, 12, 0, 5),
    ("f6", SUL, 17, -3, 5),
    ("f7", CO_SE, 14, 1, 5),
    ("f8", OESTE, 20, -15, 8),
    ("f9", OESTE, 15, 8, 8),
    ("f10", UMIDADE, 8, 0, 4),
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
assert len(quadros) == 46 and all(p.is_file() for p in quadros)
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
laranja = next(a for a in avisos if a["id"] == 56608)
cod_laranja = set(filter(None, laranja["geocodes"].split(",")))
ufs_ibge = {"31": "MG", "33": "RJ", "35": "SP", "41": "PR", "50": "MS", "52": "GO"}
UFS_LARANJA = {ufs_ibge[c[:2]] for c in cod_laranja}
assert len(cod_laranja) == 1077 and UFS_LARANJA == set(ufs_ibge.values())
assert (laranja["descricao"], laranja["severidade"]) == ("Tempestade", "Perigo")
assert laranja["inicio"] == "2026-12-05 08:05" and laranja["fim"] == "2026-12-05 23:59"
assert "50 e 100 mm/dia" in laranja["riscos"][0]
INMET = f"INMET · aviso laranja {laranja['id_aviso']} · até 23h59"
GOES = f"NOAA/GOES-19 · {IR_DE} a {IR_ATE} (Brasília)"

dias = json.loads((B / "previsao7d.json").read_text())["por_dia"]
max_hoje, max_segunda = dias[0]["tmax_pico"], dias[2]["tmax_pico"]
assert dias[0]["dia"] == "2026-12-05" and max_hoje == [38.8, "Teresina"]
assert dias[2]["dia"] == "2026-12-07" and max_segunda == [40.2, "Teresina"]

colunas = [{
    "id": "faixa-inmet", "ini": ini("f2"), "fim": fim("f2"),
    "raio": 42000, "cor": AZUL, "escala": 2900, "varredura": 1,
    "dados": [{"p": [-51.2, -21.6], "v": 50, "id": "50", "cor": AZUL},
              {"p": [-48.8, -21.6], "v": 100, "id": "100", "cor": LAR}],
}]
vendavais = em("f9", "vendavais")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/temporal.png", "ini": vendavais, "fim": ini("f10"),
     "fade": .001, "zoom": .03, "selo": "ilustração · risco previsto"},
]
assert all((AQUI / tela["src"]).is_file() for tela in telas)


def estado(id_, fid, estados, cor, alfa=.29, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(estados), cor=cor, alfa=alfa)


estados = [
    estado("aviso-laranja", "f1", UFS_LARANJA, LAR, .39, inicio=CAPA, termino=fim("f2")),
    estado("pancadas-sabado", "f3", UFS_CO_SE | {"PR"}, AZUL),
    estado("pancadas-isoladas", "f4", UFS_SUL, AZUL, .22),
    estado("calor-teresina", "f5", {"PI"}, LAR, .32),
    estado("baixa-domingo", "f6", UFS_SUL, AZUL, .36),
    estado("pancadas-seg-ter", "f7", UFS_CO_SE, AZUL),
    estado("frente-fria", "f8", UFS_SUL, AZUL, .36, termino=vendavais),
    estado("tendencia", "f10", UFS_CO_SE | UFS_SUL, AZUL, .27),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=32,
                ini=ini(fid)+.85 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("SP, MG, RJ, GO, MS e PR", "Áreas em aviso laranja", -50.2, -21.85, "f1", inicio=CAPA+.2),
    pin("Norte do Paraná", "Pancadas previstas", -51.16, -23.31, "f3"),
    pin("Oeste do Sul", "Pancadas isoladas", -53.95, -27.05, "f4"),
    pin("Teresina", "Calor previsto", -42.81, -5.09, "f5"),
    pin("Região Sul", "Temporais localizados", -51.26, -28.3, "f6"),
    pin("Sudeste e Centro-Oeste", "Pancadas persistentes", -49.1, -19.2, "f7"),
    pin("Oeste do Sul", "Frente fria · 09–10/12", -53.8, -27.1, "f8", termino=vendavais),
    pin("Sul, Sudeste e Centro-Oeste", "Pancadas · 11–13/12", -52.9, -19.2, "f10"),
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


gancho = conta(len(cod_laranja), "f1", "1.077", "CIDADES")
volume = conta(100, "f2", "100", "MM NO DIA", "#5ec8ff")
calor_hoje = conta(max_hoje[0], "f5", "38,8", "°C", dec=1)
calor_segunda = conta(max_segunda[0], "f5", "40,2", "°C", dec=1)
paineis = [
    painel("f1", "SÁBADO 05 · AVISO LARANJA", ["Risco de tempestade"], "Municípios no aviso do INMET",
           inicio=CAPA, contador=gancho),
    painel("f2", "CHUVA PREVISTA NO AVISO", ["Faixa de 50 a 100 mm"], "Áreas sob aviso laranja",
           contador=volume),
    painel("f3", "SÁBADO 05 · PANCADAS", ["Sudeste e Centro-Oeste", "Norte do Paraná"]),
    painel("f4", "OESTE DO SUL · HOJE", ["Pancadas isoladas"], "Oeste de SC e RS · sudoeste do PR"),
    painel("f5", "TERESINA · MÁXIMA PREVISTA", ["Sábado 05"], contador=calor_hoje),
    painel("f5", "TERESINA · MÁXIMA PREVISTA", ["Segunda 07"], inicio=calor_segunda["ini"],
           contador=calor_segunda),
    painel("f6", "DOMINGO 06 · SUL", ["Baixa pressão", "Risco de temporais localizados"]),
    painel("f7", "SEGUNDA 07 E TERÇA 08", ["Sudeste e Centro-Oeste"], "Risco de temporais na terça"),
    painel("f8", "QUARTA 09 · OESTE DO SUL", ["Frente fria", "Possível ciclone extratropical"]),
    painel("f9", "ATÉ A MADRUGADA DE QUINTA 10", ["Risco de vendavais e chuva intensa"], termino=vendavais),
    painel("f10", "11 A 13/12 · TENDÊNCIA", ["Umidade da Amazônia", "Pancadas em áreas do Sul, Sudeste e Centro-Oeste"],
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
    {"ini": CAPA, "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": fim("f3"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f4"), "fim": fim("f4"), "html": MET},
    {"ini": ini("f5"), "fim": fim("f5"), "html": "Open-Meteo · previsão para Teresina"},
    {"ini": ini("f6"), "fim": paineis[-2]["fim"], "html": MET},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "vendavais": "#ff8c1a", "vento": "#ff8c1a", "temporais": "#ff8c1a", "aviso": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "centrooeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "minas", "goias", "hoje", "amanha", "quinta",
         "teresina", "quarta", "sexta", "sabado", "domingo", "inemaclub", "onde"}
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
