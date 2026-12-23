#!/usr/bin/env python3
"""Previsão do Dia 23/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "23/12/2026"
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
CHUVA = "#5ec8ff"
BRASIL = (-53.5, -14.5, 2.83)
SUL = (-52.1, -27.9, 4.45)
CAMPANHA = (-54.2, -30.6, 5.05)

camera = [chave(0, *SUL, 9, -7), chave(CAPA, *SUL, 9, -7),
          chave(fim("f1") - .12, *SUL, 9, 5)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", (-55.9, -32.7, 4.65), 10, -8, 6)
enquadrar("f3", (-52.0, -27.8, 4.65), 12, -6, 5)
enquadrar("f4", (-52.4, -30.6, 5.1), 12)
enquadrar("f5", SUL, 8)
enquadrar("f6", (-52.0, -27.0, 5.6), 12)
enquadrar("f7", CAMPANHA, 13)
enquadrar("f8", SUL, 13, -9, 7)
enquadrar("f9", BRASIL, 0, 0, 0)
enquadrar("f10", BRASIL, 0, 0, 0)
camera.append(chave(DUR, *BRASIL))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 47 and all(p.is_file() for p in quadros)
assert TS == sorted(set(TS))
assert (TS[0], TS[-1]) == ("2026-12-22T13:00:00Z", "2026-12-23T12:30:00Z")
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


sul_count, sul_ufs = aviso("hoje", 56808, 28952, "Perigo", "2026-12-23 00:00",
                          "2026-12-23 23:59", 405, {"PR", "RS", "SC"})

granizo = em("f4", "granizo")
foto_ini = granizo - .12
foto_fim = min(fim("f4") - .25, max(granizo + 1.55, em("f4", "ventania") + .55))
assert ini("f4") < foto_ini < foto_fim < fim("f4")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/temporal.png", "ini": foto_ini, "fim": foto_fim,
     "fade": .12, "zoom": .04, "selo": "Ilustração"},
]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, inicio=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid), ufs=sorted(ufs), cor=cor, alfa=.29)


estados = [
    estado("calor-sul", "f1", sul_ufs, LAR, CAPA),
    estado("calor-quarta", "f3", sul_ufs, LAR),
    estado("temporal-gaucho", "f4", {"RS"}, AZUL),
    estado("inmet-sul", "f5", sul_ufs, LAR),
    estado("pancadas-sc", "f6", {"SC"}, AZUL),
    estado("natal-rs", "f7", {"RS"}, AZUL),
    estado("frente-fria", "f8", sul_ufs, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Oeste gaúcho", "Pode beirar 40 °C", -55.2, -28.35, "f3", termino=em("f3", "leste")),
    pin("Leste do Sul", "Pode beirar 40 °C em pontos isolados", -49.5, -28.15, "f3", inicio=em("f3", "leste")),
    pin("Extremo sul gaúcho", "Granizo e ventania isolados", -53.1, -31.75, "f4", termino=foto_ini),
    pin("Grande Porto Alegre", "Risco de temporal", -51.22, -30.03, "f4", inicio=foto_fim),
    pin("Oeste catarinense", "Pancadas na madrugada", -52.43, -26.88, "f6"),
    pin("Campanha Gaúcha", "Risco de temporal no Natal", -54.14, -31.33, "f7"),
    pin("Norte gaúcho, SC e PR", "Risco de temporais", -52.2, -27.3, "f8"),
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
    painel("f1", "CALOR PREVISTO ATÉ SÁBADO", ["Sul pode beirar 40 °C"], inicio=CAPA),
    painel("f2", "CALOR E UMIDADE", ["Massa de ar quente"], "Nuvens carregadas no extremo sul gaúcho"),
    painel("f3", "HOJE · CALOR PREVISTO", l="Oeste gaúcho e pontos do leste do Sul", termino=ini("f4") + .8,
           contador=conta(40, em("f3", "40"), "°C", AMARELO, de=35)),
    painel("f4", "HOJE · RISCO DE TEMPORAL", ["Centro ao extremo sul gaúcho"], inicio=ini("f4") + .8, termino=foto_ini),
    painel("f5", "HOJE · AVISO LARANJA DO INMET", l="Tempestade · RS, SC e PR",
           contador=conta(sul_count, em("f5", "405"), "MUNICÍPIOS", AMARELO)),
    painel("f6", "VÉSPERA DE NATAL · 24/12", ["Pancadas isoladas na madrugada"], "Centro e oeste de SC"),
    painel("f7", "NATAL · TEMPORAIS NA CAMPANHA", ["35 a 38 °C até sábado"], "Previsão para a maioria das cidades do Sul"),
    painel("f8", "SÁBADO E DOMINGO · 26–27/12", ["Frente fria e risco de temporais"], "Norte gaúcho, SC e PR"),
    painel("f9", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f9", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f9", "na"), "txt": "NA SUA CIDADE?"}]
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

cta = {"img": True, "ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f10", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}


def fonte(inicio, fim_, html):
    return {"ini": inicio, "fim": fim_, "html": html}


fontes = [
    fonte(CAPA, ini("f2"), MET),
    fonte(ini("f2"), ini("f3"), f"{MET}<br>{GOES}"),
    fonte(ini("f3"), ini("f5"), MET),
    fonte(ini("f5"), ini("f6"), "INMET · aviso laranja 28952 · 23/12/2026 · 00h a 23h59"),
    fonte(ini("f6"), fim("f8"), MET),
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
        unidade_na_frente = bool(NUM.search(k)) and prox.rstrip(".?!,") == "°C"
        if not unidade_na_frente and (
            len(bloco) >= 3 or longo or w[-1:] in ".?!,:;" or i == len(t["palavras"]) - 1
        ):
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
