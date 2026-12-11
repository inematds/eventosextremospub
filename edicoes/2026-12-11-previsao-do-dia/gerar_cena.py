#!/usr/bin/env python3
"""Previsão do Dia 11/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "11/12/2026"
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
OESTE = (-53.35, -26.45, 5.25)
SUL = {"PR", "SC", "RS"}
BR = (-53.0, -15.5, 3.9)
camera = [chave(0, *OESTE, 8, -6), chave(CAPA, *OESTE, 8, -6)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", OESTE, 8, -6, 0),
    ("f2", (-53.55, -26.7, 5.03), 4, 0, -4),
    ("f3", (-53.25, -25.12, 6.38), 12, -5, 1),
    ("f4", (-52.25, -28.0, 5.6), 10, 0, -4),
    ("f5", (-52.7, -25.2, 4.67), 5, 0, 3),
    ("f6", (-52.55, -27.2, 5.02), 10, 0, -7),
    ("f7", (-53.2, -26.85, 5.52), 55, -23, 6),
    ("f8", (-53.65, -27.0, 5.38), 8, -4, 4),
    ("f9", (-51.8, -27.5, 4.94), 6, -5, 0),
    ("f10", (-45.6, -22.1, 5.35), 10, 0, 3),
    ("f11", BR, 0, 0, 0),
    ("f12", BR, 0, 0, 0),
]:
    if fid != "f1":
        camera.append(chave(ini(fid) + min(.85, (fim(fid) - ini(fid)) / 4),
                            *regiao, pitch, bearing))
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
assert (TS[0], TS[-1]) == ("2026-12-10T13:00:00Z", "2026-12-11T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR observado · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .79, "rotulo": "GOES-19 · IR observado"},
}

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())["hoje"]
aviso = next(a for a in avisos if a["id"] == 56658)
municipios = set(filter(None, aviso["geocodes"].split(",")))
ibge = {"35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS"}
ufs_aviso = {ibge[c[:2]] for c in municipios}
assert len(municipios) == 659 and ufs_aviso == set(ibge.values())
assert (aviso["descricao"], aviso["severidade"]) == ("Tempestade", "Perigo")
assert (aviso["inicio"], aviso["fim"]) == ("2026-12-11 00:00", "2026-12-11 23:59")
INMET = f"INMET · aviso laranja {aviso['id_aviso']} · até 23h59"

# As colunas representam os valores do cenário regional, sem atribuição municipal.
colunas = [{
    "id": "chuva-oeste", "ini": em("f7", "200") - 1.2, "fim": fim("f7"),
    "raio": 26000, "cor": AZUL, "escala": 970,
    "ordem": {"200": 0, "300": 1}, "varredura": em("f7", "300") - em("f7", "200"),
    "dados": [{"p": [-54.35, -27.0], "v": 200, "id": "200", "cor": AZUL},
              {"p": [-52.55, -26.85], "v": 300, "id": "300", "cor": LAR}],
}]

enchente = em("f8", "enchente")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/enchente.png", "ini": enchente, "fim": fim("f8"),
     "fade": .001, "zoom": .035, "selo": "ilustração · risco de enchente"},
]
assert all(t["ini"] < t["fim"] and (AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.29, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


inicio_rs = em("f4", "norte")
estados = [
    estado("oeste-gancho", "f1", SUL, AZUL, .22, inicio=CAPA),
    estado("parana", "f3", {"PR"}, AZUL),
    estado("catarinense", "f4", {"SC"}, AZUL),
    estado("gaucho", "f4", {"RS"}, AZUL, inicio=inicio_rs),
    estado("aviso-laranja", "f5", ufs_aviso, LAR, .37),
    estado("fim-de-semana", "f6", SUL, AZUL),
    estado("volumes", "f7", SUL, AZUL),
    estado("risco", "f8", {"PR", "RS"}, LAR, termino=enchente),
    estado("frente", "f9", SUL, AZUL),
    estado("sudeste", "f10", {"SP", "MG", "RJ", "ES"}, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=28,
                ini=ini(fid) + .6 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Oeste do Sul", "Acumulado até terça", -53.28, -26.95, "f1", inicio=CAPA + .1),
    pin("Oeste do Sul", "Baixa pressão", -53.68, -27.25, "f2"),
    pin("Cascavel e Toledo", "Pancadas nesta sexta", -53.58, -24.99, "f3"),
    pin("Oeste catarinense", "Chuva nesta sexta", -52.58, -26.85, "f4", termino=inicio_rs),
    pin("Norte gaúcho", "Chuva mais tarde", -52.47, -28.52, "f4", inicio=inicio_rs),
    pin("Oeste do Sul", "Temporais isolados", -53.4, -27.2, "f6"),
    pin("Sudoeste do PR", "Risco de enxurradas", -52.6, -26.13, "f8",
        termino=em("f8", "gaúcho")),
    pin("Noroeste gaúcho", "Risco de enchentes", -54.0, -28.1, "f8",
        inicio=em("f8", "gaúcho"), termino=enchente),
    pin("Sudeste", "Acumulados localizados", -45.5, -22.3, "f10"),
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


cidades = conta(len(municipios), "f5", "659", "MUNICÍPIOS", "#ff8c1a")
chuva = conta(300, "f7", "300", "MM", "#ff8c1a")
sudeste = conta(100, "f10", "100", "MM", "#5ec8ff")
previsao = json.loads((B / "previsao7d.json").read_text())["por_dia"]
dias = [d for d in previsao if "2026-12-12" <= d["dia"] <= "2026-12-17"]
assert len(dias) == 6
grafico = dict(rotulos=[d["dia"][8:] for d in dias], previsto_a_partir=0,
               series=[dict(nome="Soma nas três capitais (mm)", cor="#5ec8ff",
                            v=[d["por_regiao_mm"]["S"] for d in dias])])

paineis = [
    painel("f1", "OESTE DO SUL · ATÉ TERÇA", ["Até 300 mm em pontos da região"],
           "Acumulado previsto", inicio=CAPA),
    painel("f2", "BAIXA PRESSÃO", ["Chuva em várias rodadas"], "Satélite observado"),
    painel("f3", "PARANÁ · NESTA SEXTA", ["Oeste e sudoeste"], "Previsão de pancadas"),
    painel("f4", "SC E RS · NESTA SEXTA", ["Chuva mais tarde no norte e oeste gaúcho"]),
    painel("f5", "INMET · AVISO LARANJA", ["Tempestade até 23h59"],
           "Partes de PR, SC, RS, SP e MS", termino=cidades["ini"]),
    painel("f5", "INMET · AVISO LARANJA", ["Tempestade até 23h59"],
           "Partes de PR, SC, RS, SP e MS", inicio=cidades["ini"], contador=cidades),
    painel("f6", "SÁBADO E DOMINGO", ["Temporais isolados"], "Pancadas intercaladas com sol"),
    painel("f7", "OESTE DO SUL · ATÉ TERÇA", ["Cenário de 200 mm"],
           "Acumulado previsto", termino=chuva["ini"]),
    painel("f7", "OESTE DO SUL · ATÉ TERÇA", ["Picos previstos"], "Um dos cenários",
           inicio=chuva["ini"], contador=chuva),
    painel("f8", "OESTE DO SUL", ["Áreas com risco de enxurrada"], termino=enchente),
    painel("f8", "RISCO NOS PRÓXIMOS DIAS", ["Enchente e deslizamento"], inicio=enchente),
    painel("f9", "FRENTE FRIA · SEGUNDA E TERÇA", l="Chuva diária prevista · capitais do Sul",
           grafico=grafico),
    painel("f10", "SUDESTE · ATÉ TERÇA", ["Partes de SP, MG, RJ e ES"],
           "Acumulado previsto", termino=sudeste["ini"]),
    painel("f10", "SUDESTE · ATÉ TERÇA", ["Picos localizados"],
           "Acumulado previsto", inicio=sudeste["ini"], contador=sudeste),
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
    {"ini": CAPA, "fim": ini("f2"), "html": MET},
    {"ini": ini("f2"), "fim": ini("f3"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f3"), "fim": ini("f5"), "html": MET},
    {"ini": ini("f5"), "fim": ini("f6"), "html": INMET},
    {"ini": ini("f6"), "fim": ini("f9"), "html": MET},
    {"ini": ini("f9"), "fim": ini("f10"), "html": f"{MET}<br>Open-Meteo · Curitiba, Florianópolis e Porto Alegre"},
    {"ini": ini("f10"), "fim": ini("f11"), "html": MET},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "enchente": "#ff8c1a", "temporais": "#ff8c1a", "enxurrada": "#ff8c1a",
    "deslizamento": "#ff8c1a", "tempestades": "#ff8c1a",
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
# A abertura já traz a data em tela cheia; o cabeçalho volta com o mapa.
estilo_capa = 'body:has(#telas .tl:first-child[style*="opacity: 1"]) #topo{visibility:hidden}'
cena_js = "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
# O inventário do motor lê o JSON entre as primeiras e últimas chaves do arquivo.
estilo_js = json.dumps(estilo_capa).replace("{", r"\u007b").replace("}", r"\u007d")
cena_js += "document.head.appendChild(document.createElement('style')).textContent=" + estilo_js + ";\n"
(AQUI / "cena.js").write_text(cena_js)
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({horas[0]} a {horas[-1]}) · layout {C['layout']}")
