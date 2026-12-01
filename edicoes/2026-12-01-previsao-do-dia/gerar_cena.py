#!/usr/bin/env python3
"""Previsão do Dia 01/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "01/12/2026"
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
BR = (-52.6, -20.0, 5.2)
CENTRO_SUL = (-52.0, -22.3, 4.65)
SUL = (-52.6, -27.7, 5.45)
OESTE_SUL = (-53.15, -27.75, 5.8)
CAMPANHA = (-54.2, -28.25, 5.75)
PR = (-52.4, -24.75, 6.3)
CO_SE = (-49.85, -18.3, 4.8)

camera = [chave(0, *SUL), chave(CAPA, *SUL)]
for fid, regiao, pitch, bearing in [
    ("f1", SUL, 0, 0),
    ("f2", CENTRO_SUL, 5, -3),
    ("f3", SUL, 10, 0),
    ("f4", CAMPANHA, 54, -15),
    ("f5", OESTE_SUL, 15, -4),
    ("f6", PR, 12, 0),
    ("f7", CO_SE, 8, -3),
    ("f8", SUL, 8, 0),
    ("f9", BR, 0, 0),
    ("f10", BR, 0, 0),
]:
    if fid != "f1":
        camera.append(chave(ini(fid) + .85, *regiao, pitch, bearing))
    ultimo = fim(fid) - .15
    if fid == "f8":
        ultimo = min(ultimo, FALA[fid]["palavras"][-1]["f"] + .15)
    camera.append(chave(ultimo, *regiao, pitch, bearing + (29 if fid == "f4" else 0)))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
# O último arquivo baixado às 13h UTC está preto. Só entram quadros com dados.
quadros = sorted((AQUI / "sat/web").glob("ir[0-9][0-9]-borda.webp"))
assert len(quadros) == len(TS) - 1 and quadros[-1].name == "ir47-borda.webp"
horas = [brt(TS[int(p.name[2:4])]) for p in quadros]
IR_DE, IR_ATE = horas[0], horas[-1]
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [170, 170, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [170, 170, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .9, "rotulo": "GOES-19 · IR observado"},
}

UFS_SUL = {"RS", "SC", "PR"}
UFS_QUINTA = {"MT", "MS", "GO", "MG", "RJ", "ES"}
avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]}
laranja, amarelo = avisos[56562], avisos[56556]
codigos = set(filter(None, laranja["geocodes"].split(",")))
assert len(codigos) == 692
assert len(set(filter(None, amarelo["geocodes"].split(",")))) == 2130
assert (laranja["descricao"], laranja["severidade"]) == ("Tempestade", "Perigo")
assert (laranja["inicio"], laranja["fim"]) == ("2026-12-01 09:28", "2026-12-01 23:59")
por_codigo = {"41": "PR", "42": "SC", "43": "RS"}
assert {por_codigo[c[:2]] for c in codigos} == UFS_SUL
assert "50 e 100 mm/dia" in laranja["riscos"][0] and "60-100 km/h" in laranja["riscos"][0]
INMET = f"INMET · aviso laranja nº {laranja['id_aviso']} · 01/12 até 23h59"

# Colunas são uma escala regional do aviso, sem atribuir um valor a cada município.
volumes = [(50, [-55.5, -28.45], AZUL), (100, [-52.9, -28.45], LAR)]
inicio_colunas = max(ini("f4"), em("f4", "50") - 1.2)
colunas = [
    {"id": "faixa-inmet", "ini": inicio_colunas, "fim": fim("f4"),
     "raio": 30000, "cor": AZUL, "escala": 3000, "varredura": 1,
     "ordem": {str(v): max(0, em("f4", str(v)) - 1.2 - inicio_colunas) for v, _, _ in volumes},
     "dados": [{"p": pos, "v": v, "id": str(v), "cor": cor} for v, pos, cor in volumes]},
]

granizo = em("f3", "granizo")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/granizo.png", "ini": granizo, "fim": fim("f3"),
     "fade": .14, "zoom": .04, "selo": "ilustração · risco previsto"},
]


def estado(id_, fid, ufs, cor, alfa=.24, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("inmet-laranja", "f1", UFS_SUL, LAR, .47, inicio=CAPA),
    estado("calor-terca", "f2", UFS_SUL | {"SP", "MG", "RJ", "ES", "MS", "MT", "GO", "DF"}, LAR, .18),
    estado("temporais-terca", "f3", UFS_SUL, LAR, .4, termino=granizo),
    estado("chuva-inmet", "f4", UFS_SUL, AZUL, .2),
    estado("frente-quarta", "f5", {"RS", "SC"}, LAR, .33),
    estado("parana-quarta", "f6", {"PR"}, LAR, .38),
    estado("pancadas-quinta", "f7", UFS_QUINTA, AZUL, .38),
    estado("sul-quinta", "f8", UFS_SUL, AZUL, .24, termino=em("f8", "domingo")),
    estado("sul-domingo", "f8", UFS_SUL, LAR, .31, inicio=em("f8", "domingo")),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=32,
                ini=ini(fid)+1.0 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Sul", "Municípios em aviso laranja", -52.4, -28.4, "f1", inicio=CAPA),
    pin("Sul", "Temporais localizados", -52.0, -28.15, "f3", termino=granizo),
    pin("Noroeste gaúcho", "Temporais na quarta", -54.32, -27.95, "f5",
        inicio=em("f5", "noroeste") - .2, termino=em("f5", "oeste") + .2),
    pin("Oeste e meio-oeste de SC", "Temporais na quarta", -52.6, -27.0, "f5",
        inicio=em("f5", "oeste") - .1),
    pin("Sudoeste do Paraná", "Risco na quarta", -53.0, -26.0, "f6",
        inicio=em("f6", "sudoeste") - .2, termino=em("f6", "centro-oeste") + .25),
    pin("Centro-Oeste do Paraná", "Risco na quarta", -52.8, -24.68, "f6",
        inicio=em("f6", "centro-oeste") - .1, termino=em("f6", "tarde")),
    pin("Centro-Oeste", "MT, MS e GO", -53.1, -17.5, "f7",
        inicio=em("f7", "Mato") - .3, termino=em("f7", "Minas")),
    pin("Sudeste", "MG, RJ e ES", -43.7, -20.0, "f7", inicio=em("f7", "Minas")),
    pin("Sul", "Temporais localizados no domingo", -51.5, -27.55, "f8",
        inicio=em("f8", "domingo")),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor="#ff8c1a"):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1,
            "dur": 1, "cor": cor, "unid": unid}


def painel(fid, k, itens=(), l="", **extra):
    return {"ini": ini(fid), "fim": fim(fid), "k": k,
            "itens": [{"t": ini(fid), "txt": x} for x in itens], "l": l, **extra}


# A manchete já exibe o máximo da faixa no quadro zero.
gancho = {"de": 100, "ate": 100, "ini": CAPA, "dur": 1, "cor": "#FACC15", "unid": "KM/H"}
paineis = [
    {**painel("f1", "TERÇA 01 · VENTO PREVISTO", ["Máxima da faixa no Sul"], contador=gancho,
              l="Aviso laranja em parte de RS, SC e PR"), "ini": CAPA},
    painel("f2", "TERÇA 01 · CALOR PREVISTO", ["Acima deste valor"],
           "Sul, Sudeste e Centro-Oeste", contador=conta(30, "f2", "30", "°C")),
    painel("f3", "TERÇA 01 · TEMPORAIS", ["Chuva forte e granizo"],
           "Risco localizado à tarde e à noite"),
    painel("f4", "TERÇA 01 · CHUVA PREVISTA", ["50 a 100 mm no dia"],
           "Faixa do aviso laranja do INMET", contador=conta(100, "f4", "100", "MM", "#5ec8ff")),
    painel("f5", "QUARTA 02 · FRENTE FRIA", ["Madrugada e manhã"],
           "Noroeste gaúcho, oeste e meio-oeste de SC"),
    painel("f6", "QUARTA 02 · PARANÁ", ["Temporais no interior"],
           "Temperatura pode cair à tarde"),
    painel("f7", "QUINTA 03 AO FIM DE SEMANA", ["Faixa de temporais"],
           "MT, MS, GO, MG, RJ e ES"),
    {**painel("f8", "SUL · PRÓXIMOS DIAS", ["Manhãs amenas na quinta e sexta"],
              "Domingo com risco de temporais isolados"),
     "fim": min(fim("f8"), FALA["f8"]["palavras"][-1]["f"] + .3)},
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
GOES = f"NOAA/GOES-19 · IR observado · {IR_DE} a {IR_ATE} (Brasília)"
fontes = [
    {"ini": CAPA, "fim": fim("f1"), "html": INMET},
    {"ini": ini("f2"), "fim": fim("f2"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f3"), "fim": fim("f3"), "html": MET},
    {"ini": ini("f4"), "fim": fim("f4"), "html": INMET},
    {"ini": ini("f5"), "fim": paineis[7]["fim"], "html": MET},
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "umidade": "#5ec8ff", "frio": "#5ec8ff",
    "granizo": "#ff8c1a", "vendavais": "#ff8c1a", "tempestade": "#ff8c1a",
    "tempestades": "#ff8c1a", "temporais": "#ff8c1a", "alagamentos": "#ff8c1a",
    "alerta": "#ff8c1a", "risco": "#ff8c1a", "calor": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "centrooeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "hoje", "amanha", "terca", "quarta", "quinta",
         "sexta", "domingo", "inemaclub", "onde"}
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
