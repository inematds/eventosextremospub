#!/usr/bin/env python3
"""Previsão do Dia 16/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "16/12/2026"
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
BR = (-53.8, -14.8, 3.65)
ATLANTICO = (-45.3, -29.3, 4.25)
CENTRO_SUDESTE = (-48.9, -21.7, 4.55)
LESTE_SUL = (-49.3, -26.15, 5.05)
SERRAS = (-50.9, -28.95, 4.85)
SUL = (-52.6, -27.8, 4.55)
OESTE_SUL = (-53.0, -26.7, 4.85)
CAMPANHA = (-54.8, -31.1, 4.8)
CALOR = em("f5", "30")
VOLUME = em("f8", "500")

camera = [
    chave(0, *BR, 0, 0),
    chave(CAPA, *BR, 0, 0),
    chave(fim("f1") - .1, *BR, 0, 0),
]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a = ini(fid)
    b = fim(fid)
    camera.extend([chave(a + min(.8, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", ATLANTICO, 9, -5, 4)
enquadrar("f3", CENTRO_SUDESTE, 8, -8, 1)
enquadrar("f4", LESTE_SUL, 12, -4, 5)
enquadrar("f5", SERRAS, 12, -5, 1)
enquadrar("f6", (-51.7, -23.7, 4.1), 12, -8, 2)
enquadrar("f7", OESTE_SUL, 16, -7, 4)
enquadrar("f8", CAMPANHA, 55, -20, 21)
enquadrar("f9", CAMPANHA, 13, -5, 4)
enquadrar("f10", BR, 0, 0, 0)
camera.append(chave(DUR, *BR, 0, 0))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
assert (TS[0], TS[-1]) == ("2026-12-15T13:00:00Z", "2026-12-16T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [180, 180, 188]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [175, 175, 185],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f3"), "fim": fim("f3"), "dur": fim("f3") - ini("f3"),
           "alfa": .78, "rotulo": "GOES-19 · IR observado"},
}
assert (AQUI / SAT["base"]).is_file() and (AQUI / SAT["fundo"]["src"]).is_file()

oceano = json.loads((B / "oisst_20261214_pino.json").read_text())
valor_oceano = f"{oceano['anomalia']:+.2f}".replace(".", ",").replace("-", "−")
ANOM_FONTE = f"NOAA/NCEI · OISST de {oceano['data']} · anomalia observada"
ANOM_SRC = "sat/web/anomalia.png"
assert (AQUI / ANOM_SRC).is_file()
imagens = [{"src": ANOM_SRC, "bbox": oceano["bbox"], "ini": ini("f2"), "fim": fim("f2"), "fade": .45}]

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
ibge = {"11": "RO", "12": "AC", "13": "AM", "15": "PA", "17": "TO", "31": "MG",
        "32": "ES", "33": "RJ", "35": "SP", "41": "PR", "50": "MS", "51": "MT",
        "52": "GO", "53": "DF"}
hoje = next(a for a in avisos["hoje"] if a["id"] == 56727)
codigos = set(filter(None, hoje["geocodes"].split(",")))
cidades_uf = Counter(ibge[c[:2]] for c in codigos)
assert (hoje["id_aviso"], hoje["descricao"], hoje["severidade"]) == (28902, "Tempestade", "Perigo Potencial")
assert (hoje["inicio"], hoje["fim"]) == ("2026-12-16 08:53", "2026-12-16 23:59")
assert len(codigos) == 1886 and len(cidades_uf) == 14
assert cidades_uf["MG"] == 750 and cidades_uf["SP"] == 477
INMET = "INMET · aviso amarelo 28902 · 16/12, 08h53–23h59"

colunas = [{"id": "cenario-fronteira", "ini": VOLUME - 1.0, "fim": fim("f8"),
            "raio": 35000, "cor": AZUL, "escala": 1050, "varredura": 0,
            "dados": [{"p": [-54.8, -31.15], "v": 500, "id": "fronteira"}]}]
telas = [{"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0}]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio, fim=fim(fid),
                ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("inmet-amarelo", "f1", cidades_uf, [250, 204, 21], .36, inicio=CAPA),
    estado("pancadas-centro-sudeste", "f3", {"SP", "MG", "MT", "MS"}, AZUL),
    estado("chuva-leste-sul", "f4", {"PR", "SC"}, AZUL, .20),
    estado("temperatura-sul", "f5", {"RS", "SC", "PR"}, LAR, .17),
    estado("risco-sexta", "f6", {"PR", "SC", "RS", "SP", "MG", "MT", "MS", "GO",
                                "RJ", "ES", "DF"}, LAR, .17),
    estado("risco-fim-de-semana", "f7", {"PR", "SC", "RS"}, LAR, .20),
    estado("tendencia-campanha", "f9", {"RS"}, AZUL, .18),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Atlântico Sudoeste", f"{valor_oceano} °C · anomalia do mar", oceano["lon"], oceano["lat"], "f2"),
    pin("São Paulo", "Pancadas mais fortes", -47.0, -22.25, "f3", termino=em("f3", "centro")),
    pin("Norte de Mato Grosso do Sul", "Pancadas mais fortes", -54.15, -19.25, "f3", inicio=em("f3", "centro")),
    pin("Grande Curitiba", "Chuva fraca e passageira", -49.27, -25.43, "f4", termino=em("f4", "catarinense")),
    pin("Leste catarinense", "Chuva fraca e passageira", -48.55, -27.35, "f4", inicio=em("f4", "catarinense")),
    pin("Serra catarinense", "Quinta de manhã · mais fresco", -49.6, -28.0, "f5", inicio=em("f5", "Amanhã")),
    pin("Oeste do Sul", "Risco de temporais · sábado e domingo", -53.05, -26.65, "f7"),
    pin("Campanha Gaúcha", "Chuva mais frequente · tendência", -54.1, -31.0, "f9"),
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
dias = [d for d in previsao["por_dia"] if "2026-12-17" <= d["dia"] <= "2026-12-20"]
assert len(dias) == 4
grafico = {
    "rotulos": [d["dia"][-2:] + "/12" for d in dias],
    "series": [{"nome": "Curitiba + Florianópolis + Porto Alegre", "cor": "#5ec8ff",
                "v": [d["por_regiao_mm"]["S"] for d in dias]}],
    "unid": "mm", "previsto_a_partir": 0, "ini": ini("f7") + .2, "dur": 1.25,
}
paineis = [
    painel("f1", "INMET · AVISO AMARELO DE TEMPESTADE", ["1.886 municípios"],
           "UFs com municípios incluídos · válido até 23h59", inicio=CAPA),
    painel("f2", "FRENTE FRIA NO ATLÂNTICO", ["Baixa pressão favorece chuva"],
           "Anomalia do mar · azul abaixo / vermelho acima da média"),
    painel("f3", "QUARTA · PANCADAS MAIS FORTES", ["SP, sul de MG e partes de MT e MS"],
           "Nuvens observadas no infravermelho"),
    painel("f4", "QUARTA · CHUVA FRACA", ["Grande Curitiba e leste de SC"]),
    painel("f5", "SUL · TEMPERATURA PREVISTA", l="Nesta tarde · perto ou acima de 30 °C",
           contador=conta(30, CALOR, "°C", "#FACC15")),
    painel("f6", "SEXTA · TARDE E NOITE", ["Trovoadas podem voltar ao Sul"],
           "Risco de temporais também no Sudeste e no Centro-Oeste"),
    painel("f7", "FIM DE SEMANA · OESTE DO SUL", ["Risco de temporais"],
           "Chuva prevista · soma nas três capitais do Sul", grafico=grafico),
    painel("f8", "ACUMULADO PREVISTO · CENÁRIO DE ATÉ",
           l="Faixa de fronteira gaúcha · até o fim do mês · volume incerto",
           contador=conta(500, VOLUME, "MM", "#5ec8ff")),
    painel("f9", "TENDÊNCIA · SEGUNDA QUINZENA", ["Chuva mais frequente na Campanha"],
           "Natal e Ano-Novo podem ter pancadas"),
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
    {"ini": ini("f2"), "fim": ini("f3"), "html": f"{MET}<br>{ANOM_FONTE}"},
    {"ini": ini("f3"), "fim": ini("f4"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f4"), "fim": ini("f7"), "html": MET},
    {"ini": ini("f7"), "fim": ini("f8"), "html": f"{MET}<br>Open-Meteo · previsão de 16/12/2026"},
    {"ini": ini("f8"), "fim": ini("f10"), "html": MET},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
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
     "camera":camera,"sat":SAT,"imagens":imagens,"colunas":colunas,"telas":telas,"estados":estados,"pinos":pinos,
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
