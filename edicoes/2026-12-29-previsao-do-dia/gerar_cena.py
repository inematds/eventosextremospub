#!/usr/bin/env python3
"""Previsão do Dia 29/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "29/12/2026"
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
SUL_UFS = {"RS", "SC", "PR"}

def chave(t, lon, lat, zoom, pitch=0, bearing=0):
    return dict(t=t, lon=lon, lat=lat, zoom=zoom, pitch=pitch, bearing=bearing)


CAPA = 2.05
AMARELO = "#FACC15"
VERM = [255, 70, 45]
BRASIL = (-53.5, -14.5, 2.83)
RS = (-53.2, -30.0, 5.6)
SUL = (-52.1, -27.9, 5.15)
HOJE = (-52.2, -28.6, 5.4)
CALOR = (-50.4, -18.3, 4.6)
EXTREMO = (-53.2, -31.6, 6.4)
QUENTE = (-50.3, -28.6, 5.75)
SPMS = (-51.2, -21.6, 5.4)
LESTE = (-50.6, -27.6, 5.2)

camera = [chave(0, *RS, 0, -6), chave(CAPA, *RS, 0, -6), chave(fim("f1") - .1, *RS, 25, 6)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", SUL, 14, -6, 4)
enquadrar("f3", HOJE, 8, -5, 5)
enquadrar("f4", RS, 20, 6, -6)
enquadrar("f5", CALOR, 6, 4, -4)
enquadrar("f6", EXTREMO, 30, -8, 8)
enquadrar("f7", QUENTE, 16, 6, -5)
enquadrar("f8", SPMS, 8, -4, 4)
enquadrar("f9", SUL, 25, -10, 10)
enquadrar("f10", LESTE, 12, 5, -5)
enquadrar("f11", BRASIL, 0, 0, 0)
enquadrar("f12", BRASIL, 0, 0, 0)
camera.append(chave(DUR, *BRASIL))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
assert TS == sorted(set(TS))
assert (TS[0], TS[-1]) == ("2026-12-28T13:00:00Z", "2026-12-29T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [180, 180, 188]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [175, 175, 185],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f3"), "fim": fim("f3"), "dur": fim("f3") - ini("f3"),
           "alfa": .85, "rotulo": "GOES-19 · IR observado"},
}
assert (AQUI / SAT["base"]).is_file() and (AQUI / SAT["fundo"]["src"]).is_file()

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
IBGE = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
        "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
        "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
        "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}


def aviso(grupo, id_, numero, descricao, severidade, inicio, termino, total, ufs):
    a = next(a for a in avisos[grupo] if a["id"] == id_)
    cidades = {c.strip() for c in a["geocodes"].split(",") if c.strip()}
    ufs_aviso = {IBGE[c[:2]] for c in cidades}
    assert (a["id_aviso"], a["descricao"], a["severidade"]) == (numero, descricao, severidade)
    assert (a["inicio"], a["fim"]) == (inicio, termino)
    assert (len(cidades), ufs_aviso) == (total, ufs)
    return len(cidades), ufs_aviso


# Aviso laranja (Perigo) de tempestade, em vigor hoje: 410 cidades no RS e 1 em SC.
n_aviso, ufs_aviso = aviso(
    "hoje", 56911, 29014, "Tempestade", "Perigo", "2026-12-29 08:45", "2026-12-29 23:59", 411, {"RS", "SC"})
assert n_aviso == 411

tenda_ini = ini("f2") + .1
tenda_fim = em("f2", "Atenção") - .05
calor_ini = em("f8", "Sul") - .1
calor_fim = em("f8", "44") - 1.0
prat_ini = em("f9", "tempestades") - .1
prat_fim = em("f9", "superaquecidas") - .1
for a_, b_ in ((tenda_ini, tenda_fim), (calor_ini, calor_fim), (prat_ini, prat_fim)):
    assert a_ + .25 < b_, (a_, b_)
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/tenda.png", "ini": tenda_ini, "fim": tenda_fim, "fade": .12, "zoom": .04, "selo": "Ilustração"},
    {"src": "capa-dia/calor.png", "ini": calor_ini, "fim": calor_fim, "fade": .12, "zoom": .04, "selo": "Ilustração"},
    {"src": "capa-dia/prateleira.png", "ini": prat_ini, "fim": prat_fim, "fade": .12, "zoom": .04, "selo": "Ilustração"},
]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=.29)


estados = [
    estado("gancho", "f1", {"RS"}, VERM, CAPA, fim("f1")),
    estado("vendaval", "f2", {"RS"}, VERM),
    estado("hoje", "f3", {"RS", "SC"}, AZUL),
    estado("aviso", "f4", {"RS"}, LAR),
    estado("calorhoje", "f5", {"SP", "MG", "GO", "DF", "MT", "MS"}, VERM),
    estado("frente", "f6", {"RS"}, AZUL),
    estado("quente", "f7", {"RS", "SC"}, LAR),
    estado("pico", "f8", {"SP", "MS"}, VERM),
    estado("noite", "f9", {"RS", "SC"}, VERM),
    estado("virada", "f10", SUL_UFS, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Rio Grande do Sul", "Rajadas acima de 100 km/h", -53.4, -30.4, "f1", inicio=CAPA),
    pin("Rio Grande do Sul", "Chance alta de vendaval", -53.4, -30.2, "f2", inicio=tenda_fim),
    pin("Rio Grande do Sul", "", -53.6, -29.9, "f3", inicio=em("f3", "Rio")),
    pin("Santa Catarina", "", -50.6, -27.3, "f3", inicio=em("f3", "Santa")),
    pin("São Paulo", "", -48.8, -22.2, "f5", inicio=em("f5", "Paulo")),
    pin("Minas Gerais", "", -44.0, -18.9, "f5", inicio=em("f5", "Minas")),
    pin("Goiás", "", -49.6, -15.9, "f5", inicio=em("f5", "Goiás")),
    pin("Mato Grosso", "", -55.6, -13.4, "f5", inicio=em("f5", "Mato")),
    pin("São Paulo", "", -48.8, -22.2, "f8", inicio=em("f8", "Paulo"), termino=calor_ini),
    pin("São Paulo", "", -48.8, -22.2, "f8", inicio=calor_fim),
    pin("Mato Grosso do Sul", "", -54.8, -20.6, "f8", inicio=calor_fim),
    pin("Extremo sul gaúcho", "Chuva o dia todo", -53.1, -32.4, "f6", inicio=em("f6", "extremo")),
    pin("Grande Porto Alegre", "", -51.2, -29.95, "f7", inicio=em("f7", "Alegre")),
    pin("Vale do Itajaí", "", -49.2, -26.95, "f7", inicio=em("f7", "Itajaí")),
    pin("Centro-leste", "Pode ter pancadas", -50.2, -27.6, "f10", inicio=em("f10", "centroleste")),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, t, unid, cor, de=0):
    return {"de": de, "ate": ate, "ini": t - 1.0, "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, titulo, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": titulo, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


VERMELHO = "#ff4a2e"
LARANJA = "#ff8c1a"
paineis = [
    painel("f1", "AMANHÃ · QUARTA, 30/12", ["ACIMA DE 100 KM/H"], "Previsão · Rio Grande do Sul", inicio=CAPA),
    painel("f2", "QUARTA-FEIRA, 30/12", ["Chance alta de vendaval"], "Previsão · atenção com tendas", inicio=tenda_fim),
    painel("f3", "HOJE · TERÇA, 29/12", ["Chuva a qualquer momento"], "Baixa pressão · temporais isolados"),
    painel("f4", "AVISO LARANJA · TEMPESTADE", l="INMET · hoje, até 23h59",
           contador=conta(411, em("f4", "411"), "cidades", LARANJA)),
    painel("f5", "HOJE · CALOR", l="Previsão · SP, MG, GO, MT e MS",
           contador=conta(40, em("f5", "40"), "°C", VERMELHO, de=30)),
    painel("f6", "AMANHÃ · FRENTE FRIA", ["Chuva e trovoadas"], "Previsão · extremo sul gaúcho"),
    painel("f7", "QUARTA · CALOR NO SUL", l="Previsão · Porto Alegre e Itajaí",
           contador=conta(40, em("f7", "40"), "°C", VERMELHO, de=30)),
    painel("f8", "QUARTA · SP E MS", l="Previsão · 43 a 44 °C", inicio=calor_fim,
           contador=conta(44, em("f8", "44"), "°C", VERMELHO, de=30)),
    painel("f9", "ATÉ A NOITE DE QUARTA", ["Tempestades avançam"], "Previsão · risco de vendaval"),
    painel("f10", "QUINTA · VIRADA DO ANO", ["Pancadas até a noite"], "Previsão · mais no centro-leste"),
    painel("f11", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f11", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f11", "na"), "txt": "NA SUA CIDADE?"}]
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

cta = {"img": True, "ini": ini("f12"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f12", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}


def fonte(inicio, fim_, html):
    return {"ini": inicio, "fim": fim_, "html": html}


INMET = "INMET · aviso laranja 29014 · tempestade · 29/12, 8h45 a 23h59"
fontes = [
    fonte(CAPA, ini("f3"), MET),
    fonte(ini("f3"), ini("f4"), f"{MET}<br>{GOES}"),
    fonte(ini("f4"), ini("f5"), INMET),
    fonte(ini("f5"), fim("f10"), MET),
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
    "rajadas": "#ff8c1a", "vendaval": "#ff8c1a", "ventania": "#ff8c1a", "comenta": AM,
    "calor": "#ff8c1a", "granizo": "#5ec8ff", "pancada": "#5ec8ff", "severo": "#ff4a2e", "abafado": "#ff8c1a", "tempestades": "#ff8c1a", "vermelho": "#ff4a2e", "sensacao": "#ff8c1a",
    "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "parana", "rio", "hoje", "sexta",
         "terca", "quarta", "quinta", "sexta", "sabado", "domingo", "gaucho", "inemaclub",
         "segunda", "amanha", "bage", "cangucu", "livramento", "alegrete", "pelotas", "rolante", "bahia", "catarina", "goias", "minas", "centrooeste", "inmet"}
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
               '#telas .tl:nth-child(n+2)::after{content:"";position:absolute;inset:0 0 auto;height:130px;'
               'background:linear-gradient(rgba(5,8,12,.80),transparent)}')
cena_js = "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
# O inventário do motor lê o JSON entre as primeiras e últimas chaves do arquivo.
estilo_js = json.dumps(estilo_capa).replace("{", r"\u007b").replace("}", r"\u007d")
cena_js += "document.head.appendChild(document.createElement('style')).textContent=" + estilo_js + ";\n"
(AQUI / "cena.js").write_text(cena_js)
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({horas[0]} a {horas[-1]}) · layout {C['layout']}")
