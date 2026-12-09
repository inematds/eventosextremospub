#!/usr/bin/env python3
"""Previsão do Dia 09/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "09/12/2026"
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
PR = (-53.0, -25.9, 5.7)
OESTE = (-53.2, -27.0, 5.5)
PARAGUAI = (-57.0, -25.1, 5.05)
ABRANGENCIA = (-52.2, -25.4, 4.75)
BR = (-53.0, -14.5, 4.1)

camera = [chave(0, *PR, 7, -8), chave(CAPA, *PR, 7, -8)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", PR, 8, -8, -4),
    ("f2", OESTE, 55, -20, 15),
    ("f3", PARAGUAI, 2, 0, -4),
    ("f4", OESTE, 7, 0, 4),
    ("f5", ABRANGENCIA, 0, 0, 3),
    ("f6", (-51.8, -28.0, 5.3), 10, 4, -5),
    ("f7", OESTE, 7, -4, 3),
    ("f8", (-52.7, -26.7, 5.8), 8, 5, 0),
    ("f9", (-53.7, -27.7, 5.7), 8, 0, -5),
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
assert len(quadros) == 46 and all(p.is_file() for p in quadros)
assert TS[0] == "2026-12-08T13:00:00Z" and TS[-1] == "2026-12-09T12:30:00Z"
horas = list(map(brt, TS))
IR_DE, IR_ATE = horas[0], horas[-1]
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f3"), "fim": fim("f3"), "dur": fim("f3") - ini("f3"),
           "alfa": .86, "rotulo": "GOES-19 · IR observado"},
}

UFS_SUL = {"RS", "SC", "PR"}
avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]
tempestade = next(a for a in avisos if a["id"] == 56646)
municipios = set(filter(None, tempestade["geocodes"].split(",")))
ibge = {"35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS"}
ufs_aviso = {ibge[c[:2]] for c in municipios}
assert len(municipios) == 1169 and ufs_aviso == set(ibge.values())
assert (tempestade["descricao"], tempestade["severidade"]) == ("Tempestade", "Perigo")
assert tempestade["inicio"] == "2026-12-09 09:00" and tempestade["fim"] == "2026-12-09 23:59"
INMET = f"INMET · aviso laranja {tempestade['id_aviso']} · até 23h59"
GOES = f"NOAA/GOES-19 · {IR_DE} a {IR_ATE} (Brasília)"

# A altura representa os limites da faixa regional, sem associar volumes a municípios.
colunas = [{
    "id": "acumulado-oeste", "ini": ini("f2") + .55, "fim": fim("f2"),
    "raio": 32000, "cor": AZUL, "escala": 1100, "varredura": 1,
    "dados": [{"p": [-54.15, -27.45], "v": 200, "id": "200", "cor": AZUL},
              {"p": [-52.3, -26.8], "v": 300, "id": "300", "cor": LAR}],
}]

granizo = em("f8", "granizo")
enxurradas = em("f9", "enxurradas")
fim_imagem = min(fim("f9"), FALA["f9"]["palavras"][-1]["f"] + .25)
assert granizo < em("f8", "vendavais") < fim("f8") and enxurradas < fim_imagem
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": 0, "zoom": 0},
    {"src": "capa-dia/temporal.png", "ini": granizo, "fim": fim("f8"),
     "fade": .001, "zoom": .04, "selo": "ilustração · granizo e vendaval"},
    {"src": "capa-dia/enxurrada.png", "ini": enxurradas, "fim": fim_imagem,
     "fade": .001, "zoom": .035, "selo": "ilustração · risco de enxurrada"},
]
assert all((AQUI / tela["src"]).is_file() for tela in telas)


def estado(id_, fid, ufs, cor, alfa=.29, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("sudoeste-pr", "f1", {"PR"}, AZUL, .35, inicio=CAPA),
    estado("acumulado-sul", "f2", UFS_SUL, AZUL),
    estado("temporais-hoje", "f4", UFS_SUL, LAR),
    estado("aviso-laranja", "f5", ufs_aviso, LAR, .37),
    estado("pancadas-quinta", "f6", UFS_SUL, AZUL),
    estado("pancadas-fim-de-semana", "f7", UFS_SUL, AZUL),
    estado("risco-temporais", "f8", UFS_SUL, LAR, termino=granizo),
    estado("risco-enxurradas", "f9", UFS_SUL, LAR, termino=enxurradas),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=28,
                ini=ini(fid)+.6 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Sudoeste do Paraná", "Até domingo · chuva prevista", -53.02, -25.95, "f1", inicio=CAPA+.12),
    pin("Paraguai", "Complexo de tempestades", -57.8, -24.6, "f3",
        inicio=em("f3", "Paraguai")-.2, termino=em("f3", "Argentina")-.1),
    pin("Norte da Argentina", "Faixa de instabilidade", -57.5, -27.1, "f3",
        inicio=em("f3", "Argentina")-.1),
    pin("Oeste e meio-oeste de SC", "Risco de temporal", -52.15, -27.1, "f4",
        inicio=em("f4", "oeste")-.15, termino=em("f4", "noroeste")-.1),
    pin("Noroeste do RS", "Risco de temporal", -54.0, -28.2, "f4",
        inicio=em("f4", "noroeste")-.1, termino=em("f4", "sudoeste")-.1),
    pin("Sudoeste do Paraná", "Risco de temporal", -53.02, -25.95, "f4",
        inicio=em("f4", "sudoeste")-.1),
    pin("Oeste do Sul", "Pancadas podem voltar", -53.3, -27.1, "f6"),
    pin("Oeste do Sul", "Pancadas a qualquer hora", -53.2, -26.9, "f7"),
    pin("Oeste do Sul", "Risco de tempo severo", -52.9, -26.9, "f8",
        inicio=ini("f8")+.3, termino=granizo),
    pin("Oeste do Sul", "Solo pode encharcar", -53.7, -27.7, "f9",
        inicio=ini("f9")+.3, termino=enxurradas),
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


volume = conta(300, "f2", "300", "MM", "#5ec8ff")
cidades = conta(len(municipios), "f5", "1.169", "CIDADES", "#ff8c1a")
paineis = [
    painel("f1", "SUDOESTE DO PR · ATÉ DOMINGO", ["Até 300 mm possíveis"],
           "Acumulado de chuva previsto", inicio=CAPA),
    painel("f2", "OESTE DO SUL · ATÉ DOMINGO", ["200 a 300 mm em pontos da região"],
           "Faixa prevista", termino=volume["ini"]),
    painel("f2", "OESTE DO SUL · CHUVA PREVISTA", ["Picos localizados"],
           "O ponto de maior chuva varia por modelo", inicio=volume["ini"], contador=volume),
    painel("f3", "INSTABILIDADE · PAÍSES VIZINHOS", ["Tempestades podem avançar para o Sul"]),
    painel("f4", "QUARTA · TARDE E NOITE", ["Risco de temporais"], "Oeste do Sul"),
    painel("f5", "HOJE · AVISO LARANJA", ["Tempestade"],
           "Áreas de MS, PR, RS, SC e SP", termino=cidades["ini"]),
    painel("f5", "HOJE · AVISO LARANJA", ["Tempestade"], "Municípios no aviso do INMET",
           inicio=cidades["ini"], contador=cidades),
    painel("f6", "QUINTA · 10/12", ["Frente fria se afasta"], "Pancadas podem voltar"),
    painel("f7", "SEXTA A DOMINGO · 11 A 13/12", ["Pancadas a qualquer hora"], "Com intervalos de tempo abafado"),
    painel("f8", "OESTE DO SUL · TEMPO SEVERO", ["Risco de granizo e vendavais"], termino=granizo),
    painel("f9", "ATÉ O FIM DE SEMANA", ["Solo pode encharcar"], termino=enxurradas),
    painel("f10", "COMENTA AQUI", termino=FALA["f10"]["palavras"][-1]["f"]+.18),
]
paineis[-1]["itens"] = [{"t": em("f10", "como"), "txt": "COMO ESTÁ O CLIMA"},
                         {"t": em("f10", "na"), "txt": "NA SUA CIDADE?"}]
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
paineis = [p for p in paineis if p["ini"] < p["fim"]]
for p in paineis:
    if "contador" in p:
        assert p["contador"]["ini"] + p["contador"]["dur"] < p["fim"], p

cta = {"img": True, "ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f3"), "html": MET},
    {"ini": ini("f3"), "fim": ini("f4"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f4"), "fim": ini("f5"), "html": MET},
    {"ini": ini("f5"), "fim": ini("f6"), "html": INMET},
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
