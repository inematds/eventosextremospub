#!/usr/bin/env python3
"""Previsão do Dia 22/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "22/12/2026"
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


CAPA = 2.05
AMARELO = "#FACC15"
TEMPORAL = "#ff8c1a"
CHUVA = "#5ec8ff"
BRASIL = (-53.5, -14.5, 2.83)
NOROESTE_RS = (-53.55, -27.85, 5.10)
LITORAL = (-47.8, -25.0, 4.75)
GRANDE_POA = (-51.1, -29.5, 4.75)
porto_alegre = em("f7", "Nordeste")

camera = [chave(0, *NOROESTE_RS, 12, -8), chave(CAPA, *NOROESTE_RS, 12, -8),
          chave(fim("f1") - .12, *NOROESTE_RS, 12, 4)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", (-55.6, -27.5, 4.22), 8, -4, 5)
enquadrar("f3", (-53.55, -27.25, 5.1), 13, -7, 5)
enquadrar("f4", (-59.1, -8.8, 3.5), 8, -5, 4)
enquadrar("f5", (-54.1, -30.55, 5.0), 14, -10, 7)
enquadrar("f6", (-51.65, -27.4, 4.55), 11, -4, 5)
camera.extend([
    chave(ini("f7") + .85, *LITORAL, 15, -6),
    chave(porto_alegre - .25, *LITORAL, 15, 2),
    chave(porto_alegre + .85, *GRANDE_POA, 15, 5),
    chave(fim("f7") - .1, *GRANDE_POA, 15, 7),
])
enquadrar("f8", (-55.2, -17.3, 4.32), 16, -8, 7)
enquadrar("f9", (-52.7, -28.35, 4.25), 20, -12, 10)
enquadrar("f10", BRASIL, 0, 0, 0)
enquadrar("f11", BRASIL, 0, 0, 0)
camera.append(chave(DUR, *BRASIL))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
assert TS == sorted(set(TS))
assert (TS[0], TS[-1]) == ("2026-12-21T13:00:00Z", "2026-12-22T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [180, 180, 188]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [175, 175, 185],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .85, "rotulo": "GOES-19 · IR observado"},
}
assert (AQUI / SAT["base"]).is_file() and (AQUI / SAT["fundo"]["src"]).is_file()

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
IBGE = {"11": "RO", "12": "AC", "13": "AM", "15": "PA", "41": "PR",
        "42": "SC", "43": "RS", "51": "MT"}


def aviso(grupo, id_, numero, severidade, inicio, termino, total, ufs):
    a = next(a for a in avisos[grupo] if a["id"] == id_)
    cidades = {c.strip() for c in a["geocodes"].split(",") if c.strip()}
    ufs_aviso = {IBGE[c[:2]] for c in cidades}
    assert (a["id_aviso"], a["descricao"], a["severidade"]) == (numero, "Tempestade", severidade)
    assert (a["inicio"], a["fim"]) == (inicio, termino)
    assert (len(cidades), ufs_aviso) == (total, ufs)
    return len(cidades), ufs_aviso


norte_count, norte_ufs = aviso("hoje", 56799, 28947, "Perigo Potencial", "2026-12-22 09:00",
                               "2026-12-22 23:59", 143, {"AC", "AM", "MT", "PA", "RO"})
sul_count, sul_ufs = aviso("futuro", 56808, 28952, "Perigo", "2026-12-23 00:00",
                           "2026-12-23 23:59", 405, {"PR", "RS", "SC"})

vento = em("f3", "vendaval")
vento_ini = vento - .12
vento_fim = vento + 1.55
assert ini("f3") < vento_ini < vento_fim < fim("f3")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/vendaval.png", "ini": vento_ini, "fim": vento_fim,
     "fade": .12, "zoom": .04, "selo": "Ilustração"},
]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid), ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("rajadas-rs", "f1", {"RS"}, LAR, .35, inicio=CAPA),
    estado("linha-instavel", "f3", {"RS", "SC"}, AZUL, .28, inicio=vento_fim),
    estado("inmet-norte", "f4", norte_ufs, [250, 204, 21], .26),
    estado("campanha", "f5", {"RS"}, AZUL, .28),
    estado("inmet-sul", "f6", sul_ufs, LAR, .36),
    estado("calor-litoral", "f7", {"RS", "SC", "PR", "SP"}, LAR, .26),
    estado("calor-interior", "f8", {"MT", "MS"}, LAR, .32),
    estado("frente-fria", "f9", {"RS", "SC", "PR"}, AZUL, .28),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .55 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


troca_pino = (vento_fim + fim("f3")) / 2
pinos = [
    pin("Noroeste gaúcho", "Rajadas fortes nesta terça", -53.93, -27.46, "f1", inicio=CAPA + .1),
    pin("Noroeste gaúcho", "Risco de temporal", -53.93, -27.46, "f3", inicio=vento_fim, termino=troca_pino),
    pin("Oeste catarinense", "Risco de temporal", -53.01, -26.75, "f3", inicio=troca_pino),
    pin("Campanha Gaúcha", "Temporais na quinta", -54.11, -31.33, "f5"),
    pin("Litoral Sul e paulista", "Calor na quinta e na sexta", -47.88, -25.32, "f7", termino=porto_alegre),
    pin("Grande Porto Alegre", "Pode chegar perto de 40 °C", -51.22, -30.03, "f7", inicio=porto_alegre),
    pin("Mato Grosso e MS", "Calor no interior", -55.64, -17.70, "f8"),
    pin("Sul do Brasil", "Frente fria · 26 a 27/12", -52.87, -28.76, "f9"),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, t, unid, cor, de=0):
    return {"de": de, "ate": ate, "ini": t - 1.0, "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, titulo, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": titulo, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


paineis = [
    painel("f1", "HOJE · RAJADAS PREVISTAS", ["Podem passar de 100 km/h"], "Picos isolados no RS", inicio=CAPA),
    painel("f2", "BAIXA PRESSÃO", ["Linha de tempestades"], "Umidade da Amazônia alimenta as nuvens"),
    painel("f3", "HOJE · RAJADAS PREVISTAS", l="Faixa de 50 a 80 km/h · RS e SC", inicio=vento_fim,
           contador=conta(80, em("f3", "80"), "KM/H", CHUVA, de=50)),
    painel("f4", "TERÇA · AVISO AMARELO", l="Tempestade · AC, AM, PA, RO e MT",
           contador=conta(norte_count, em("f4", "143"), "MUNICÍPIOS", AMARELO)),
    painel("f5", "QUARTA E QUINTA · RIO GRANDE DO SUL",
           ["Centro ao extremo sul"], "Quinta · maior atenção à Campanha Gaúcha"),
    painel("f6", "QUARTA · AVISO LARANJA", l="Tempestade · RS, SC e PR",
           contador=conta(sul_count, em("f6", "405"), "MUNICÍPIOS", TEMPORAL)),
    painel("f7", "QUINTA E SEXTA · PODE PASSAR DE", l="Litoral de SC, PR e SP · Nordeste do RS e Grande Porto Alegre perto da marca",
           contador=conta(40, em("f7", "40"), "°C", AMARELO)),
    painel("f8", "QUINTA E SEXTA · PODE CHEGAR A", l="Áreas de Mato Grosso e Mato Grosso do Sul",
           contador=conta(44, em("f8", "44"), "°C", AMARELO)),
    painel("f9", "SÁBADO E DOMINGO", ["Frente fria no Sul"], "Risco de novos temporais", termino=em("f9", "voltar") + .45),
    painel("f10", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f10", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f10", "na"), "txt": "NA SUA CIDADE?"}]
# Exiba o contexto do contador antes do início da animação.
com_contagem = []
for p in paineis:
    c = p.get("contador")
    if c and p["ini"] < c["ini"]:
        anterior = {k: v for k, v in p.items() if k != "contador"} | {"fim": c["ini"]}
        anterior["k"] = anterior["k"].removesuffix(" DE").removesuffix(" A")
        com_contagem.append(anterior)
        p["ini"] = c["ini"]
    elif c:
        p["ini"] = c["ini"]
    com_contagem.append(p)
paineis = com_contagem
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
for p in paineis:
    assert p["ini"] < p["fim"], p
    if "contador" in p:
        c = p["contador"]
        assert p["ini"] <= c["ini"] and c["ini"] + c["dur"] < p["fim"], p

cta = {"img": True, "ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f11", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}


def fonte(inicio, fim_, html):
    return {"ini": inicio, "fim": fim_, "html": html}


fontes = [
    fonte(CAPA, ini("f2"), MET),
    fonte(ini("f2"), ini("f3"), f"{MET}<br>{GOES}"),
    fonte(ini("f3"), ini("f4"), MET),
    fonte(ini("f4"), ini("f5"), "INMET · aviso amarelo 28947 · 22/12/2026 · 09h a 23h59"),
    fonte(ini("f5"), ini("f6"), MET),
    fonte(ini("f6"), ini("f7"), "INMET · aviso laranja 28952 · 23/12/2026 · 00h a 23h59"),
    fonte(ini("f7"), fim("f9"), MET),
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
    "rajadas": "#ff8c1a", "vendaval": "#ff8c1a", "comenta": AM,
    "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "parana", "rio", "hoje", "sexta",
         "terca", "quarta", "quinta", "sexta", "sabado", "domingo", "gaucho", "inemaclub"}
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
     "camera":camera,"sat":SAT,"telas":telas,"estados":estados,"pinos":pinos,
     "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
# A abertura já traz a data em tela cheia; o cabeçalho volta com o mapa.
estilo_capa = ('body:has(#telas .tl:first-child[style*="opacity: 1"]) #topo{visibility:hidden}'
               '#marca{text-shadow:0 2px 8px #05080c,0 1px 3px #05080c}'
               '#telas .tl:nth-child(2)::after{content:"";position:absolute;inset:0 0 auto;height:130px;'
               'background:linear-gradient(rgba(5,8,12,.80),transparent)}')
cena_js = "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
# O inventário do motor lê o JSON entre as primeiras e últimas chaves do arquivo.
estilo_js = json.dumps(estilo_capa).replace("{", r"\u007b").replace("}", r"\u007d")
cena_js += "document.head.appendChild(document.createElement('style')).textContent=" + estilo_js + ";\n"
(AQUI / "cena.js").write_text(cena_js)
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({horas[0]} a {horas[-1]}) · layout {C['layout']}")
