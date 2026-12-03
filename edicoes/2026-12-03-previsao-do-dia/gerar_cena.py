#!/usr/bin/env python3
"""Previsão do Dia 03/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "03/12/2026"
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


CAPA = 2.1
SE = (-43.55, -20.2, 5.55)
SUL = (-51.4, -27.1, 5.45)
OESTE_SUL = (-53.25, -27.55, 5.65)
CO = (-54.5, -16.1, 5.1)
SERRAS = (-50.6, -28.1, 6.15)
SP_MG = (-46.2, -22.05, 5.75)
PARANA = (-51.6, -24.75, 5.85)
BR = (-49.0, -11.8, 5.55)

camera = [chave(0, *SE, 54, -14), chave(CAPA, *SE, 54, -14)]
for fid, regiao, pitch, bearing in [
    ("f1", SE, 54, 16),
    ("f2", SUL, 8, -3),
    ("f3", SE, 9, 0),
    ("f4", SUL, 10, 0),
    ("f5", CO, 9, -4),
    ("f6", SERRAS, 12, -2),
    ("f7", OESTE_SUL, 8, 0),
    ("f8", OESTE_SUL, 7, 0),
    ("f9", BR, 0, 0),
    ("f10", BR, 0, 0),
]:
    if fid != "f1":
        chegada = ini(fid) + min(.8, (fim(fid) - ini(fid)) / 4)
        camera.append(chave(chegada, *regiao, pitch, bearing))
    if fid == "f6":
        troca = em(fid, "tarde")
        camera.append(chave(troca - .32, *SERRAS, 12, -2))
        camera.append(chave(troca + .65, *SP_MG, 12, 2))
        regiao, bearing = SP_MG, 2
    if fid == "f8":
        troca = em(fid, "Até")
        camera.append(chave(troca - .30, *OESTE_SUL, 7, 0))
        camera.append(chave(troca + .65, *PARANA, 8, 0))
        regiao, pitch = PARANA, 8
    ultimo = min(fim(fid) - .1, FALA[fid]["palavras"][-1]["f"] + .3)
    if ultimo > camera[-1]["t"]:
        camera.append(chave(ultimo, *regiao, pitch, bearing))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
horas = list(map(brt, TS))
IR_DE, IR_ATE = horas[0], horas[-1]
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .88, "rotulo": "GOES-19 · IR observado"},
}

UFS_SUL = {"RS", "SC", "PR"}
UFS_CO = {"MT", "MS", "GO"}
avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]}
laranja = avisos[56584]
norte_mt = avisos[56585]
codigos = set(filter(None, laranja["geocodes"].split(",")))
codigos_norte = set(filter(None, norte_mt["geocodes"].split(",")))
assert len(codigos) == 438 and len(codigos_norte) == 122
assert len(codigos | codigos_norte) == 560
assert (laranja["descricao"], laranja["severidade"]) == ("Tempestade", "Perigo")
assert (laranja["inicio"], laranja["fim"]) == ("2026-12-03 09:20", "2026-12-03 23:59")
por_codigo = {"31": "MG", "32": "ES", "33": "RJ"}
UFS_AVISO = {por_codigo[c[:2]] for c in codigos}
assert UFS_AVISO == {"MG", "ES", "RJ"}
assert "50 e 100 mm/dia" in laranja["riscos"][0]
INMET = f"INMET · aviso laranja {laranja['id_aviso']} · 03/12 até 23h59"
GOES = f"NOAA/GOES-19 · {IR_DE} a {IR_ATE} (Brasília)"

# As colunas representam os dois extremos da faixa do aviso.
# São uma escala visual regional, sem valor pontual para a posição da coluna.
colunas = [{
    "id": "faixa-inmet", "ini": CAPA - 1.2, "fim": fim("f1"),
    "raio": 36000, "cor": AZUL, "escala": 2450, "varredura": 1,
    "dados": [{"p": [-45.3, -18.8], "v": 50, "id": "50", "cor": AZUL},
              {"p": [-42.6, -18.8], "v": 100, "id": "100", "cor": LAR}],
}]

granizo = em("f3", "granizo")
tarde = em("f6", "tarde")
dia16 = em("f8", "Até")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/granizo.png", "ini": granizo, "fim": fim("f3"),
     "fade": .12, "zoom": .035, "selo": "ilustração · risco previsto"},
]


def estado(id_, fid, ufs, cor, alfa=.24, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("aviso-laranja", "f1", UFS_AVISO, LAR, .28, inicio=CAPA),
    estado("instabilidade-sul", "f2", {"RS", "SC"}, AZUL, .23),
    estado("aviso-438", "f3", UFS_AVISO, LAR, .4, termino=granizo),
    estado("chuva-sul", "f4", UFS_SUL, AZUL, .29),
    estado("pancadas-co", "f5", UFS_CO, LAR, .38),
    estado("serras", "f6", {"SC", "RS"}, AZUL, .26, termino=tarde),
    estado("calor-sp-mg", "f6", {"SP", "MG"}, LAR, .33, inicio=tarde),
    estado("oeste-sabado", "f7", UFS_SUL, LAR, .27),
    estado("baixa-domingo", "f8", UFS_SUL, AZUL, .28, termino=dia16),
    estado("parana-tendencia", "f8", {"PR"}, AZUL, .4, inicio=dia16),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=32,
                ini=ini(fid)+.9 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Sudeste", "Faixa do aviso em MG, ES e RJ", -42.3, -22.6, "f1", inicio=CAPA),
    pin("Norte gaúcho e SC", "Faixa de baixa pressão", -51.25, -28.7, "f2"),
    pin("MG · ES · RJ", "Áreas em aviso laranja", -43.15, -21.75, "f3", termino=granizo),
    pin("PR e SC", "Pancadas e temporais isolados", -51.65, -26.25, "f4",
        termino=em("f4", "Grande")),
    pin("Rio Grande do Sul", "Chuva passageira", -53.55, -30.0, "f4",
        inicio=em("f4", "Grande")),
    pin("Centro-Oeste", "MT, MS e GO", -54.2, -17.55, "f5"),
    pin("Serras gaúcha e catarinense", "Frio na sexta cedo", -50.6, -29.0, "f6", termino=tarde),
    pin("SP e MG", "Calor na sexta à tarde", -46.7, -23.45, "f6", inicio=tarde+.65),
    pin("Oeste do Sul", "Temporais de verão no sábado", -53.4, -28.65, "f7"),
    pin("Oeste do Sul", "Baixa pressão no domingo", -53.45, -29.25, "f8", termino=dia16),
    pin("Paraná", "Volumes altos até 16/12", -51.4, -25.55, "f8", inicio=dia16+.65),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor="#ff8c1a"):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1,
            "dur": 1, "cor": cor, "unid": unid}


def painel(fid, k, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": k, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


prev = json.loads((B / "previsao7d.json").read_text())
grafico = {
    "rotulos": [f"{d[8:10]}/{d[5:7]}" for d in prev["dias"]],
    "series": [{"nome": "Chuva somada nas 3 capitais do Sul (mm)",
                "cor": "#5ec8ff", "v": [d["por_regiao_mm"]["S"] for d in prev["por_dia"]]}],
    "unid": "mm", "previsto_a_partir": 0, "dur": 1.2,
}

# A capa já mostra a cifra durante a fala. O mapa assume o mesmo contador no corte.
gancho = conta(100, "f1", "100", "MM", "#FACC15")
frio = conta(10, "f6", "10", "°C", "#5ec8ff")
calor = conta(30, "f6", "30", "°C")
contagem = conta(len(codigos), "f3", "438", "CIDADES")
paineis = [
    painel("f1", "QUINTA 03 · CHUVA PREVISTA", ["Faixa de 50 a 100 mm no dia"],
           "Aviso laranja em áreas de MG, ES e RJ", inicio=CAPA, contador=gancho),
    painel("f2", "QUINTA 03 · SUL", ["Faixa de baixa pressão"],
           "Nuvens carregadas entre o norte gaúcho e SC"),
    painel("f3", "SUDESTE · AVISO LARANJA", ["MG, ES e RJ"], "Municípios abrangidos hoje",
           inicio=min(ini("f3"), contagem["ini"]), termino=granizo, contador=contagem),
    painel("f4", "QUINTA 03 · SUL", ["Temporais isolados em PR e SC"],
           "Chuva passageira no RS"),
    painel("f5", "QUINTA 03 · CENTRO-OESTE", ["Risco de pancadas fortes"], "MT, MS e GO"),
    painel("f6", "SEXTA 04 · MÍNIMA PREVISTA", ["Abaixo deste valor"],
           "Serras gaúcha e catarinense", termino=tarde, contador=frio),
    painel("f6", "SEXTA 04 · CALOR PREVISTO", ["Acima deste valor"],
           "São Paulo e Minas Gerais", inicio=tarde, contador=calor),
    painel("f7", "SÁBADO 05 · OESTE DO SUL", ["Temporais de verão"],
           "Oeste de PR e SC · noroeste do RS"),
    painel("f8", "CAPITAIS DO SUL · CHUVA PREVISTA", l="Open-Meteo · valores arredondados",
           termino=dia16, grafico=grafico),
    painel("f8", "ATÉ 16/12 · TENDÊNCIA", ["Volumes altos no Paraná"],
           "Acompanhe as próximas atualizações", inicio=dia16),
    painel("f9", "COMENTA AQUI", termino=min(fim("f9"), FALA["f9"]["palavras"][-1]["f"]+.3)),
]
# Preserve o segundo que antecede o número mesmo com o avatar mais rápido.
paineis[1]["fim"] = min(paineis[1]["fim"], paineis[2]["ini"])
paineis[-1]["itens"] = [{"t": em("f9", "onde"), "txt": "DE ONDE VOCÊ É?"},
                         {"t": em("f9", "tempo"), "txt": "COMO ESTÁ AÍ?"}]
for p in paineis:
    assert p["ini"] < p["fim"], p
    if "contador" in p:
        c = p["contador"]
        assert c["ini"] <= p["fim"] - c["dur"] + 1e-6, p
        assert c is gancho or p["ini"] <= c["ini"], p
assert all(a["fim"] <= b["ini"] for a, b in zip(paineis, paineis[1:]))

cta = {"img": True, "ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f10", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": fim("f1"), "html": INMET},
    {"ini": ini("f2"), "fim": paineis[1]["fim"], "html": f"{MET}<br>{GOES}"},
    {"ini": paineis[2]["ini"], "fim": fim("f3"), "html": INMET},
    {"ini": ini("f4"), "fim": dia16, "html": MET},
    {"ini": dia16, "fim": min(fim("f8"), FALA["f8"]["palavras"][-1]["f"]+.3), "html": MET},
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
