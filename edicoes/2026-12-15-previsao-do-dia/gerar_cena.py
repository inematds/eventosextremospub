#!/usr/bin/env python3
"""Previsão do Dia 15/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "15/12/2026"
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
BR = (-53.5, -16.5, 3.65)
OESTE = (-53.1, -24.65, 5.25)
PARANA_LESTE = (-50.6, -25.2, 5.25)
SC_NORDESTE = (-48.9, -26.4, 5.55)
VOLUME_PR = em("f4", "80")
VOLUME_SC = em("f4", "70")
ENXURRADA = em("f3", "enxurradas")
SUDESTE = em("f6", "Sudeste")
SUL_PAULISTA = em("f7", "paulista")

camera = [chave(0, *OESTE, 54, -18), chave(CAPA, *OESTE, 54, -18)]


def enquadrar(t, regiao, pitch, bearing, giro, entrada=None):
    if entrada is not None:
        camera.append(chave(entrada, *regiao, pitch, bearing))
    camera.append(chave(t, *regiao, pitch, giro))


enquadrar(fim("f1") - .1, OESTE, 56, -18, 13)
enquadrar(fim("f2") - .1, (-54.25, -23.1, 4.75), 15, -9, 1, ini("f2") + .8)
enquadrar(fim("f3") - .1, OESTE, 12, -8, 2, ini("f3") + .7)
enquadrar(VOLUME_SC - 1.45, PARANA_LESTE, 55, -17, 7, ini("f4") + .65)
enquadrar(fim("f4") - .08, SC_NORDESTE, 55, 13, 26, VOLUME_SC - .55)
enquadrar(fim("f5") - .1, (-52.1, -23.75, 4.55), 12, -8, -2, ini("f5") + .8)
enquadrar(SUDESTE - .3, (-47.1, -23.75, 5.05), 12, -10, -4, ini("f6") + .65)
enquadrar(fim("f6") - .1, (-50.25, -18.9, 4.35), 12, -1, 5, SUDESTE + .55)
enquadrar(SUL_PAULISTA - .35, (-49.15, -25.75, 5.35), 13, -9, 1, ini("f7") + .6)
enquadrar(fim("f7") - .1, (-46.65, -23.1, 4.85), 12, 3, 9, SUL_PAULISTA + .55)
enquadrar(fim("f8") - .1, (-52.6, -25.7, 4.65), 12, -10, -3, ini("f8") + .75)
enquadrar(fim("f9") - .1, (-52.45, -27.65, 4.6), 18, -6, 7, ini("f9") + .75)
enquadrar(fim("f11"), BR, 0, 0, 0, ini("f10") + .7)
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
assert (TS[0], TS[-1]) == ("2026-12-14T13:00:00Z", "2026-12-15T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .79, "rotulo": "GOES-19 · IR observado"},
}
assert (AQUI / SAT["base"]).is_file() and (AQUI / SAT["fundo"]["src"]).is_file()

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
ibge = {"35": "SP", "41": "PR", "42": "SC", "50": "MS"}
hoje = next(a for a in avisos["hoje"] if a["id"] == 56712)
codigos = set(filter(None, hoje["geocodes"].split(",")))
cidades_uf = Counter(ibge[c[:2]] for c in codigos)
assert (hoje["id_aviso"], hoje["descricao"], hoje["severidade"]) == (28893, "Tempestade", "Perigo")
assert (hoje["inicio"], hoje["fim"]) == ("2026-12-15 08:45", "2026-12-15 23:59")
assert cidades_uf == {"PR": 313, "MS": 60, "SP": 59, "SC": 15} and len(codigos) == 447
INMET = f"INMET · aviso laranja {hoje['id_aviso']} · 15/12, 08h45–23h59"


def coluna(id_, p, mm, inicio, termino):
    return {"id": id_, "ini": inicio, "fim": termino, "raio": 45000, "cor": AZUL,
            "escala": 3300, "varredura": 0, "dados": [{"p": p, "v": mm, "id": id_}]}


colunas = [
    coluna("oeste-pr", [-53.38, -24.82], 100, CAPA, fim("f1")),
    coluna("centro-leste-pr", [-50.45, -25.25], 80, VOLUME_PR - 1.2, VOLUME_SC - .85),
    coluna("nordeste-sc", [-49.05, -26.43], 70, VOLUME_SC - 1.2, fim("f4")),
]
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/enxurrada.png", "ini": ENXURRADA, "fim": fim("f3"),
     "fade": .07, "zoom": .035, "selo": "ILUSTRAÇÃO · ENXURRADA"},
]
assert all(t["ini"] < t["fim"] and (AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("chuva-no-oeste", "f1", {"PR"}, AZUL, inicio=CAPA),
    estado("faixa-da-frente", "f2", {"MS", "PR"}, AZUL, .18),
    estado("risco-no-oeste", "f3", {"PR"}, LAR, termino=ENXURRADA),
    estado("chuva-centro-leste", "f4", {"PR"}, AZUL, termino=VOLUME_SC - .9),
    estado("chuva-nordeste-sc", "f4", {"SC"}, AZUL, inicio=VOLUME_SC - .9),
    estado("inmet-laranja", "f5", cidades_uf, LAR, .42),
    estado("pancadas-sp", "f6", {"SP"}, LAR, termino=SUDESTE),
    estado("trovoadas", "f6", {"DF", "GO", "MS", "MT", "ES", "MG", "RJ", "SP"},
           LAR, .24, inicio=SUDESTE),
    estado("chuva-quarta", "f7", {"PR", "SC", "SP", "MG"}, AZUL, .27),
    estado("pancadas-quinta-sexta", "f8", {"PR", "DF", "GO", "MS", "MT", "ES", "MG", "RJ", "SP"},
           AZUL, .22, inicio=em("f8", "Pancadas")),
    estado("temporais-fim-de-semana", "f9", SUL, LAR, .30),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .75 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Sul de Mato Grosso do Sul", "Faixa de instabilidade", -54.75, -22.35, "f2", inicio=em("f2", "Mato")),
    pin("Cascavel", "Risco de enxurrada", -53.46, -24.96, "f3", termino=ENXURRADA),
    pin("Sul de São Paulo", "Pancadas e temporais isolados", -47.62, -24.49, "f6", termino=SUDESTE),
    pin("Grande Curitiba", "Chuva forte na quarta", -49.27, -25.43, "f7", termino=SUL_PAULISTA),
    pin("Sul de Minas Gerais", "Chuva mais contínua na quarta", -46.42, -22.24, "f7",
        inicio=em("f7", "Minas")),
    pin("Oeste de Santa Catarina", "Períodos secos · quinta e sexta", -52.62, -27.10, "f8",
        termino=em("f8", "Pancadas")),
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


chuva_pr = conta(80, "f4", "80", "MM", "#5ec8ff")
chuva_sc = conta(70, "f4", "70", "MM", "#5ec8ff")
cidades = conta(len(codigos), "f5", "447", "MUNICÍPIOS", "#ff8c1a")
previsao = json.loads((B / "previsao7d.json").read_text())
dias = [d for d in previsao["por_dia"] if "2026-12-17" <= d["dia"] <= "2026-12-20"]
assert len(dias) == 4
grafico = {
    "rotulos": [d["dia"][-2:] + "/12" for d in dias],
    "series": [{"nome": "Soma nas 3 capitais do Sul", "cor": "#5ec8ff",
                "v": [d["por_regiao_mm"]["S"] for d in dias]}],
    "unid": "mm", "previsto_a_partir": 0, "ini": ini("f9") + .25, "dur": 1.3,
}
paineis = [
    painel("f1", "CHUVA PREVISTA · ATÉ QUARTA", ["Até 100 mm"], "Oeste do Paraná", inicio=CAPA),
    painel("f2", "FRENTE FRIA", ["Faixa de chuva entre MS e PR"], "A frente deve se afastar aos poucos"),
    painel("f3", "SOLO ENCHARCADO", ["Risco de enxurradas"], "Oeste do Paraná", termino=ENXURRADA),
    painel("f4", "CHUVA PREVISTA · ATÉ", l="Centro-leste do Paraná",
           inicio=chuva_pr["ini"], contador=chuva_pr),
    painel("f4", "CHUVA PREVISTA · ATÉ", l="Nordeste de Santa Catarina",
           inicio=chuva_sc["ini"], contador=chuva_sc),
    painel("f5", "AVISO LARANJA · TEMPESTADE", l="Partes de MS, PR, SC e SP · nesta terça",
           inicio=cidades["ini"], contador=cidades),
    painel("f6", "PANCADAS E TROVOADAS", ["Sudeste e Centro-Oeste"], "Temporais isolados no sul paulista"),
    painel("f7", "QUARTA-FEIRA · CHUVA", ["Grande Curitiba e nordeste de SC"], "Mais contínua no sul de SP e MG"),
    painel("f8", "QUINTA E SEXTA", ["Oeste de SC com períodos secos"]),
    painel("f9", "TEMPORAIS PODEM VOLTAR AO SUL", l="Chuva prevista · mm somados", grafico=grafico),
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
    {"ini": ini("f3"), "fim": ini("f5"), "html": MET},
    {"ini": ini("f5"), "fim": ini("f6"), "html": INMET},
    {"ini": ini("f6"), "fim": ini("f9"), "html": MET},
    {"ini": ini("f9"), "fim": ini("f10"), "html": f"{MET}<br>Open-Meteo · previsão de 15/12/2026"},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
    "enxurradas": "#ff8c1a", "deslizamentos": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "curitiba", "cascavel", "hoje", "amanha",
         "terca", "quarta", "quinta", "sexta", "inemaclub"}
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
