#!/usr/bin/env python3
"""Previsão do Dia 17/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "17/12/2026"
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
BR = (-52.7, -14.8, 3.45)
SUL = (-51.6, -26.7, 4.15)
OESTE_SUL = (-54.3, -26.3, 4.55)
OESTE_RS = (-55.3, -29.8, 4.75)
CALOR = em("f4", "30")
INICIO_CALOR = min(em("f4", "interior"), CALOR - 1.0)
VOLUME = em("f8", "80")
ALAGAMENTOS = em("f9", "alagamentos")

camera = [chave(0, *BR), chave(CAPA, *BR), chave(fim("f1") - .1, *BR)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a = ini(fid)
    b = fim(fid)
    camera.extend([chave(a + min(.8, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", (-56.0, -17.0, 3.65), 11, -8, 3)
enquadrar("f3", (-44.8, -21.75, 4.75), 12, -8, 2)
enquadrar("f4", (-53.7, -21.5, 3.9), 10, -6, 3)
enquadrar("f5", (-49.8, -25.9, 5.35), 12, -7, 3)
enquadrar("f6", (-49.2, -22.35, 4.0), 11, -5, 3)
enquadrar("f7", OESTE_SUL, 15, -9, 6)
enquadrar("f8", OESTE_RS, 55, -20, 19)
enquadrar("f9", (-54.1, -29.75, 4.4), 12, -5, 4)
enquadrar("f10", SUL, 0, 0, 0)
camera.append(chave(DUR, *SUL))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 47 and all(p.is_file() for p in quadros)
assert (TS[0], TS[-1]) == ("2026-12-16T13:00:00Z", "2026-12-17T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [180, 180, 188]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [175, 175, 185],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f3"), "fim": fim("f3"), "dur": fim("f3") - ini("f3"),
           "alfa": .66, "rotulo": "GOES-19 · IR observado"},
}
assert (AQUI / SAT["base"]).is_file() and (AQUI / SAT["fundo"]["src"]).is_file()

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
ibge = {"11": "RO", "13": "AM", "15": "PA", "17": "TO", "21": "MA", "29": "BA",
        "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR", "42": "SC",
        "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}


def aviso(grupo, id_, numero, nivel, dia, inicio, total, ufs):
    item = next(a for a in avisos[grupo] if a["id"] == id_)
    cidades = set(filter(None, item["geocodes"].split(",")))
    cidades_uf = Counter(ibge[c[:2]] for c in cidades)
    assert (item["id_aviso"], item["descricao"], item["severidade"]) == (numero, "Tempestade", nivel)
    assert (item["inicio"], item["fim"]) == (f"2026-12-{dia} {inicio}", f"2026-12-{dia} 23:59")
    assert (len(cidades), len(cidades_uf)) == (total, ufs)
    return cidades_uf


sabado = aviso("futuro", 56742, 28912, "Perigo Potencial", 19, "00:00", 3372, 17)
quinta = aviso("hoje", 56739, 28909, "Perigo", 17, "08:50", 828, 4)
sexta = aviso("futuro", 56741, 28911, "Perigo", 18, "00:00", 900, 6)
INMET = "INMET · aviso amarelo 28912 · sábado, 19/12, 00h–23h59"

colunas = [{"id": "acumulado-gaucho-previsto", "ini": VOLUME - 1.0, "fim": fim("f8"),
            "raio": 32000, "cor": AZUL, "escala": 4300, "varredura": 0,
            "dados": [{"p": [-55.9, -29.25], "v": 80, "id": "oeste-rs"},
                      {"p": [-55.15, -30.65], "v": 80, "id": "sudoeste-rs"}]}]
telas = [{"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
         {"src": "capa-dia/alagamento.png", "ini": ALAGAMENTOS, "fim": fim("f9"),
          "fade": .15, "zoom": .04, "selo": "Ilustração"}]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino,
                ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("inmet-sabado", "f1", sabado, [250, 204, 21], .36, inicio=CAPA),
    estado("inmet-quinta", "f3", quinta, LAR, .30),
    estado("temporais-mt-ms", "f4", {"MT", "MS"}, LAR, .24, termino=INICIO_CALOR),
    estado("calor-sul", "f4", {"RS", "SC", "PR"}, [250, 204, 21], .20, inicio=INICIO_CALOR),
    estado("chuva-isolada", "f5", {"PR", "SC"}, AZUL, .18),
    estado("inmet-sexta", "f6", sexta, LAR, .28),
    estado("trovoadas-sul-sexta", "f6", {"PR", "SC", "RS"}, AZUL, .23),
    estado("temporais-oeste-sul", "f7", {"PR", "SC", "RS"}, LAR, .23),
    estado("acumulado-gaucho", "f8", {"RS"}, AZUL, .21),
    estado("tendencia-rs", "f9", {"RS"}, AZUL, .18),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Sul da Amazônia", "Ar quente e úmido em direção ao Sul", -56.2, -10.2, "f2"),
    pin("Sul de Minas", "Risco de temporais", -45.25, -21.7, "f3"),
    pin("Mato Grosso do Sul", "Risco de temporais isolados", -54.6, -20.45, "f4", termino=em("f4", "interior")),
    pin("Interior do Sul", "Pode passar de 30 °C", -53.4, -25.45, "f4", inicio=em("f4", "interior")),
    pin("Grande Curitiba", "Chuva passageira", -49.27, -25.43, "f5", termino=em("f5", "norte")),
    pin("Norte de Santa Catarina", "Chuva passageira", -49.5, -26.25, "f5", inicio=em("f5", "norte")),
    pin("Sul de Minas", "Chuva possível já de manhã", -45.4, -21.7, "f6", termino=em("f6", "tarde")),
    pin("Oeste do Sul", "Trovoadas à tarde e à noite", -53.5, -25.7, "f6", inicio=em("f6", "tarde")),
    pin("Oeste do Sul", "Trovoadas no fim de semana", -53.65, -27.0, "f7"),
    pin("Região de Santa Maria", "Risco de alagamentos · tendência", -53.8, -29.68, "f9", termino=ALAGAMENTOS),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, t, unid, cor):
    return {"de": 0, "ate": ate, "ini": t - 1.0, "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, titulo, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": titulo, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


previsao = json.loads((B / "previsao7d.json").read_text())
dias = [d for d in previsao["por_dia"] if "2026-12-18" <= d["dia"] <= "2026-12-20"]
assert len(dias) == 3
grafico = {
    "rotulos": [d["dia"][-2:] + "/12" for d in dias],
    "series": [{"nome": "Curitiba + Florianópolis + Porto Alegre", "cor": "#5ec8ff",
                "v": [d["por_regiao_mm"]["S"] for d in dias]}],
    "unid": "mm", "previsto_a_partir": 0, "ini": ini("f7") + .2, "dur": 1.25,
}
paineis = [
    painel("f1", "SÁBADO · AVISO AMARELO DE TEMPESTADE", ["3.372 municípios"],
           "UFs com municípios incluídos · válido até 23h59", inicio=CAPA),
    painel("f2", "BAIXA PRESSÃO GANHA FORÇA", ["Umidade da Amazônia favorece temporais no Sul"]),
    painel("f3", "QUINTA · RISCO DE TEMPORAIS", ["Tarde e noite no Sudeste"],
           "Em laranja, UFs com municípios no aviso do INMET"),
    painel("f4", "QUINTA · RISCO DE TEMPORAIS ISOLADOS", ["Mato Grosso e Mato Grosso do Sul"],
           termino=INICIO_CALOR),
    painel("f4", "QUINTA · TEMPERATURA PREVISTA", l="Interior do Sul · pode passar de 30 °C",
           inicio=INICIO_CALOR, contador=conta(30, CALOR, "°C", "#FACC15")),
    painel("f5", "QUINTA · CHUVA PASSAGEIRA", ["Grande Curitiba e norte catarinense"]),
    painel("f6", "SEXTA · TROVOADAS VOLTAM AO SUL", ["De manhã, chuva em áreas do Sudeste e GO"],
           "Laranja · UFs com municípios no aviso do INMET"),
    painel("f7", "FIM DE SEMANA · OESTE DO SUL", ["Risco de trovoadas"],
           "Chuva prevista · soma diária nas três capitais do Sul", grafico=grafico),
    painel("f8", "ACUMULADO PREVISTO · ATÉ",
           l="Oeste e sudoeste gaúcho · próximos dias",
           contador=conta(80, VOLUME, "MM", "#5ec8ff")),
    painel("f9", "TENDÊNCIA · ATÉ O FIM DO MÊS", ["Risco de alagamentos"], "Centro e oeste gaúcho"),
    painel("f10", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f10", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f10", "na"), "txt": "NA SUA CIDADE?"}]
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
for p in paineis:
    assert p["ini"] < p["fim"], p
    if "contador" in p:
        c = p["contador"]
        assert p["ini"] <= c["ini"] and c["ini"] + c["dur"] < p["fim"], p

cta = {"img": True, "ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f2"), "html": INMET},
    {"ini": ini("f2"), "fim": ini("f3"), "html": MET},
    {"ini": ini("f3"), "fim": ini("f4"), "html": f"{MET}<br>INMET · aviso 28909<br>{GOES}"},
    {"ini": ini("f4"), "fim": ini("f6"), "html": MET},
    {"ini": ini("f6"), "fim": ini("f7"), "html": f"{MET}<br>INMET · aviso 28911"},
    {"ini": ini("f7"), "fim": ini("f8"), "html": f"{MET}<br>Open-Meteo · previsão de {DATA}"},
    {"ini": ini("f8"), "fim": ini("f10"), "html": MET},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "alagamentos": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "curitiba", "campanha", "atlantico", "hoje", "amanha",
         "quarta", "quinta", "sexta", "sabado", "domingo", "inemaclub"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        prox = t["palavras"][i + 1]["w"] if i + 1 < len(t["palavras"]) else ""
        longo = sum(len(b["w"]) + 1 for b in bloco) + len(prox) > 20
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
