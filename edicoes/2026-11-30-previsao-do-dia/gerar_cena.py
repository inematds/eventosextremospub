#!/usr/bin/env python3
"""Previsão do Dia 30/11/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "30/11/2026"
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


CAPA = 2.15
BR = (-53.0, -15.0, 3.7)
CALOR = (-51.0, -21.3, 4.65)
RS = (-53.85, -30.05, 5.85)
SUL = (-52.3, -27.7, 5.1)
OESTE = (-53.1, -27.35, 5.8)
SERRA = (-49.8, -28.15, 6.4)
SUDESTE = (-45.3, -20.7, 5.0)

camera = [chave(0, *BR, 0, 0), chave(CAPA, *BR, 0, 0)]
for fid, regiao, pitch, bearing in [
    ("f1", BR, 0, 0),
    ("f2", (-52.5, -22.0, 4.65), 8, -3),
    ("f3", CALOR, 12, -5),
    ("f4", RS, 15, 0),
    ("f5", SUL, 16, -4),
    ("f6", OESTE, 54, -15),
    ("f7", SERRA, 17, -3),
    ("f8", SUL, 10, 0),
    ("f9", BR, 0, 0),
    ("f10", BR, 0, 0),
]:
    if fid != "f1":
        camera.append(chave(ini(fid) + .8, *regiao, pitch, bearing))
    if fid == "f8":
        sudeste = em(fid, "Sudeste")
        camera.append(chave(sudeste - .65, *SUL, 10, 0))
        camera.append(chave(sudeste + .95, *SUDESTE, 12, -3))
        regiao, pitch, bearing = SUDESTE, 12, -3
    camera.append(chave(fim(fid) - .15, *regiao, pitch, bearing + (30 if pitch >= 50 else 0)))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = sorted((AQUI / "sat/web").glob("ir[0-9][0-9]-borda.webp"))
assert len(quadros) == len(TS) >= 20
horas = [brt(TS[int(p.name[2:4])]) for p in quadros]
IR_DE, IR_ATE = horas[0], horas[-1]
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [170, 170, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [170, 170, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .9, "rotulo": "GOES-19 · IR observado · Brasília"},
}

# As duas colunas representam os limites da faixa regional, sem valor por cidade.
volumes = [(50, [-54.22, -27.15], AZUL), (60, [-52.0, -27.25], LAR)]
inicio_colunas = max(ini("f6"), em("f6", "50") - 1.2)
risco_enxurrada = em("f6", "encharcado")
colunas = [
    {"id": "faixa-prevista", "ini": inicio_colunas, "fim": risco_enxurrada,
     "raio": 23000, "cor": AZUL, "escala": 1950, "varredura": 1,
     "ordem": {str(v): max(0, em("f6", str(v)) - 1.2 - inicio_colunas)
               for v, _, _ in volumes},
     "dados": [{"p": pos, "v": v, "id": str(v), "cor": cor} for v, pos, cor in volumes]},
]
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/granizo.png", "ini": em("f5", "granizo"), "fim": fim("f5"),
     "fade": .12, "zoom": .035, "selo": "ilustração · risco previsto"},
    {"src": "capa-dia/enxurrada.png", "ini": risco_enxurrada, "fim": fim("f6"),
     "fade": .12, "zoom": .025, "selo": "ilustração · risco previsto"},
]

UF = {"11": "RO", "12": "AC", "13": "AM", "15": "PA", "31": "MG", "32": "ES",
      "33": "RJ", "35": "SP", "41": "PR", "42": "SC", "43": "RS",
      "50": "MS", "51": "MT", "52": "GO"}
SUL_UF = {"RS", "SC", "PR"}
SE_UF = {"SP", "MG", "RJ", "ES"}
CO_UF = {"MS", "MT", "GO", "DF"}
avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]}
aviso = avisos[56547]
codigos = set(filter(None, aviso["geocodes"].split(",")))
total = len(codigos)
assert total == 2866
assert sum(UF[c[:2]] in SUL_UF for c in codigos) == 1140
assert (aviso["descricao"], aviso["severidade"]) == ("Tempestade", "Perigo Potencial")
assert aviso["inicio"] == "2026-11-30 08:47" and aviso["fim"] == "2026-11-30 23:59"
potencial = {UF[c[:2]] for c in codigos}
INMET = f"INMET · aviso nº {aviso['id_aviso']} · cobertura parcial"

dias = json.loads((B / "previsao7d.json").read_text())["por_dia"]
assert [p["dia"] for p in dias] == ["2026-11-30", *(f"2026-12-{d:02d}" for d in range(1, 7))]
grafico = {
    "rotulos": [datetime.strptime(p["dia"], "%Y-%m-%d").strftime("%d/%m") for p in dias],
    "series": [{"nome": "Soma nas 3 capitais do Sul (mm)", "cor": "#5ec8ff",
                "v": [p["por_regiao_mm"]["S"] for p in dias]}],
    "ini": ini("f8") + .4, "dur": 1.4, "previsto_a_partir": 0,
    "marcar": [2], "marcar_x": [0, 2, 5, 6],
}


def estado(id_, fid, ufs, cor, alfa=.24, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("inmet-hoje", "f1", potencial, AMA, .45, inicio=CAPA),
    estado("pancadas-segunda", "f3", SUL_UF | SE_UF | CO_UF, LAR, .30),
    estado("pancadas-terca-rs", "f4", {"RS"}, LAR, .44),
    estado("frente-quarta", "f5", SUL_UF, LAR, .35),
    estado("chuva-oeste", "f6", SUL_UF, AZUL, .20),
    estado("quedas-serras", "f7", {"RS", "SC"}, AZUL, .38),
    estado("sul-seca", "f8", SUL_UF, AZUL, .21, termino=em("f8", "Sudeste")),
    estado("sudeste-fim-de-semana", "f8", SE_UF, LAR, .36, inicio=em("f8", "Sudeste")),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=34,
                ini=ini(fid)+1.0 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Centro-Oeste", "pancadas localizadas", -53.5, -17.0, "f3",
        inicio=em("f3", "Centro-Oeste"), termino=em("f3", "tarde")),
    pin("Sudeste", "temporais à tarde e à noite", -46.0, -20.4, "f3", inicio=em("f3", "tarde")),
    pin("Sudoeste gaúcho", "pancadas antes do meio-dia", -55.6, -30.1, "f4", inicio=em("f4", "sudoeste")),
    pin("Sul do Brasil", "frente fria na quarta", -51.8, -27.0, "f5",
        inicio=em("f5", "frente"), termino=em("f5", "granizo")),
    pin("Oeste do Sul", "50 a 60 mm previstos", -53.1, -25.75, "f6",
        inicio=em("f6", "60"), termino=risco_enxurrada),
    pin("Serra Catarinense", "baixadas altas", -49.8, -28.05, "f7", inicio=em("f7", "Serra")),
    pin("Sudeste", "temporais no fim de semana", -45.3, -20.0, "f8", inicio=em("f8", "Sudeste") + .9),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor="#ff8c1a"):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1,
            "dur": 1, "cor": cor, "unid": unid}


def painel(fid, k, itens=(), l="", **extra):
    return {"ini": ini(fid), "fim": fim(fid), "k": k,
            "itens": [{"t": ini(fid), "txt": x} for x in itens], "l": l, **extra}


# O valor do INMET aparece inteiro já na abertura.
gancho = {"de": total, "ate": total, "ini": CAPA, "dur": 1, "cor": "#FACC15", "unid": "CIDADES"}
paineis = [
    {**painel("f1", "BRASIL · ALERTA DE TEMPESTADE", ["Perigo potencial"],
              "UFs em amarelo têm municípios no aviso", contador=gancho), "ini": CAPA},
    painel("f2", "SEGUNDA 30 · CALOR + UMIDADE", ["Nuvens de tempestade"],
           f"IR observado · {IR_DE} a {IR_ATE}"),
    painel("f3", "SEGUNDA 30 · CALOR PREVISTO", ["Sul, Sudeste e Centro-Oeste"],
           "Perto ou acima de 30 °C", contador=conta(30, "f3", "30", "°C")),
    painel("f4", "TERÇA 01 · TEMPORAIS", ["Atenção no Rio Grande do Sul"],
           "Pancadas podem começar no sudoeste antes do meio-dia"),
    {**painel("f5", "QUARTA 02 · FRENTE FRIA", ["Chuva forte no Sul"],
              "Risco de granizo e vendavais"), "fim": em("f5", "granizo")},
    {**painel("f6", "QUARTA 02 · OESTE DO SUL", ["Faixa prevista"],
              "Colunas indicam 50 e 60 mm", contador=conta(60, "f6", "60", "MM", "#5ec8ff")),
     "fim": risco_enxurrada},
    painel("f7", "QUI 03 E SEX 04 · FRIO PREVISTO", ["Serra Catarinense"],
           "Perto de 5 °C nas baixadas altas", contador=conta(5, "f7", "5", "°C", "#5ec8ff")),
    painel("f8", "CHUVA PREVISTA NAS CAPITAIS DO SUL", l="Open-Meteo · 30/11 a 06/12", grafico=grafico),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f9", "onde"), "txt": "DE ONDE VOCÊ É?"},
               {"t": em("f9", "tempo"), "txt": "COMO ESTÁ AÍ?"}]},
]
for p in paineis:
    p["borda"] = "rgba(94,200,255,.8)"
    assert p["ini"] < p["fim"]
    if "contador" in p:
        c = p["contador"]
        assert p["ini"] <= c["ini"] <= p["fim"] - c["dur"] + 1e-6
assert all(a["fim"] <= b["ini"] for a, b in zip(paineis, paineis[1:]))
cta = {"img": True, "ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f10", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
GOES = f"NOAA/GOES-19 via NASA GIBS · IR observado {IR_DE} a {IR_ATE}"
fontes = [
    {"ini": CAPA, "fim": ini("f2"), "html": INMET},
    {"ini": ini("f2"), "fim": fim("f2"), "html": f"{MET} · INMET · {GOES}"},
    {"ini": ini("f3"), "fim": fim("f7"), "html": MET},
    {"ini": ini("f8"), "fim": fim("f8"), "html": MET + " · Open-Meteo"},
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "umidade": "#5ec8ff", "frio": "#5ec8ff",
    "granizo": "#ff8c1a", "vendavais": "#ff8c1a", "tempestade": "#ff8c1a",
    "tempestades": "#ff8c1a", "temporais": "#ff8c1a", "enxurradas": "#ff8c1a",
    "alerta": "#ff8c1a", "risco": "#ff8c1a", "calor": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "centrooeste", "oeste", "sudoeste", "gaucho",
         "serra", "catarinense", "hoje", "amanha", "segunda", "quarta", "quinta",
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
    a["fim"] = b["ini"]
# A arte de abertura já traz a manchete, a data e a fonte.
legenda = [{**b, "ini": max(CAPA, b["ini"])} for b in legenda if b["fim"] > CAPA]

C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo":640 if CANTO else 820,
     "padding_topo":220,"duracao":DUR,"marca":"INEMA · PREVISÃO DO DIA","selo":DATA,
     "camera":camera,"sat":SAT,"colunas":colunas,"telas":telas,"estados":estados,"pinos":pinos,
     "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({IR_DE} a {IR_ATE}) · layout {C['layout']}")
