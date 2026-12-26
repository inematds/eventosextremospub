#!/usr/bin/env python3
"""Previsão do Dia 26/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "26/12/2026"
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
VERM = [255, 70, 45]
BRASIL = (-53.5, -14.5, 2.83)
AVISO = (-49.6, -23.6, 4.15)
RS = (-53.6, -30.4, 5.6)
CAMPANHA = (-54.0, -30.8, 6.85)
LESTE = (-49.9, -27.6, 5.0)
ROLANTE = (-50.8, -29.6, 6.4)
SUL = (-52.1, -27.9, 5.15)

camera = [chave(0, *AVISO, 0, -6), chave(CAPA, *AVISO, 0, -6), chave(fim("f1") - .1, *AVISO, 8, 4)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", SUL, 14, -6, 4)
enquadrar("f3", (-54.5, -30.2, 4.3), 8, -5, 5)
enquadrar("f4", CAMPANHA, 28, -8, 6)
enquadrar("f5", LESTE, 14, -6, 5)
enquadrar("f6", ROLANTE, 35, -10, 12)
enquadrar("f7", (-51.8, -26.9, 5.5), 12, 6, -4)
enquadrar("f8", SUL, 6, 4, -3)
enquadrar("f9", RS, 14, -6, 6)
enquadrar("f10", (-52.5, -28.6, 4.8), 0, -3, 3)
enquadrar("f11", BRASIL, 0, 0, 0)
enquadrar("f12", BRASIL, 0, 0, 0)
camera.append(chave(DUR, *BRASIL))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 47 and all(p.is_file() for p in quadros)
assert TS == sorted(set(TS))
assert (TS[0], TS[-1]) == ("2026-12-25T13:00:00Z", "2026-12-26T12:30:00Z")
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


# Aviso amarelo (Perigo Potencial) de tempestade: 2.128 cidades em nove estados, hoje até 23h59.
n_aviso, ufs_aviso = aviso(
    "hoje", 56869, 28993, "Tempestade", "Perigo Potencial", "2026-12-26 08:15", "2026-12-26 23:59", 2128,
    {"RS", "SC", "PR", "SP", "MG", "RJ", "MS", "MT", "GO"})
assert n_aviso == 2128
# MT e GO têm só 5 e 6 cidades no aviso: ficam fora da pintura para não sugerir o estado inteiro.
PINTA = ufs_aviso - {"MT", "GO"}
SUL_UFS = {"RS", "SC", "PR"}
colunas = []

gran = em("f2", "granizo") - .12
foto_fim = fim("f2") - .1
calor_ini = ini("f5") + .05
calor_fim = em("f5", "Na") - .1
assert ini("f2") < gran < foto_fim and calor_ini + .5 < calor_fim
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/granizo.png", "ini": gran, "fim": foto_fim, "fade": .12, "zoom": .04, "selo": "Ilustração"},
    {"src": "capa-dia/calor.png", "ini": calor_ini, "fim": calor_fim, "fade": .12, "zoom": .04, "selo": "Ilustração"},
]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=.29)


estados = [
    estado("aviso", "f1", PINTA, LAR, CAPA, fim("f2")),
    estado("frente", "f3", {"RS"}, AZUL),
    estado("severo", "f4", {"RS"}, VERM),
    estado("calor-leste", "f5", SUL_UFS, LAR),
    estado("rolante", "f6", {"RS"}, LAR),
    estado("tarde-noite", "f7", SUL_UFS, AZUL),
    estado("domingo", "f8", SUL_UFS, LAR),
    estado("semana", "f9", {"RS"}, AZUL),
    estado("virada", "f10", SUL_UFS, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


TS_ = ""  # o painel já diz "Pode ter tempo severo"; sem repetir, os rótulos não se cobrem
pinos = [
    pin("Frente fria", "Avança pelo Sul", -54.6, -30.6, "f3", inicio=em("f3", "frente")),
    pin("Bagé", TS_, -54.11, -31.33, "f4", inicio=em("f4", "Bagé")),
    pin("Alegrete", TS_, -55.79, -29.78, "f4", inicio=em("f4", "Alegrete")),
    pin("São Gabriel", TS_, -54.32, -30.34, "f4", inicio=em("f4", "São")),
    pin("Pelotas", TS_, -52.34, -31.77, "f4", inicio=em("f4", "Pelotas")),
    pin("Livramento", TS_, -55.53, -30.89, "f4", inicio=em("f4", "Livramento")),
    pin("Faixa leste do Sul", "Pode passar de 40 °C", -49.3, -27.9, "f5", inicio=em("f5", "faixa")),
    pin("Região de Rolante", "40 °C às 8h30", -50.57, -29.65, "f6", inicio=em("f6", "Rolante")),
    pin("Santa Catarina", "", -50.2, -27.2, "f7", inicio=em("f7", "Santa")),
    pin("Paraná", "", -51.6, -24.7, "f7", inicio=em("f7", "Paraná")),
    pin("Norte gaúcho", "", -53.0, -28.6, "f7", inicio=em("f7", "norte")),
    pin("Centro ao extremo sul gaúcho", "Pancadas quase todo dia", -53.6, -31.0, "f9", inicio=em("f9", "centro")),
    pin("Outra frente fria", "Por volta de 31/12", -53.4, -30.2, "f10", inicio=em("f10", "outra")),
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
paineis = [
    painel("f1", "AVISO DE TEMPESTADE · HOJE", ["2.128 CIDADES"], "INMET · amarelo · até 23h59", inicio=CAPA),
    painel("f2", "HOJE · TARDE E NOITE", ["Temporais com trovoadas"], "Previsão", termino=gran),
    painel("f3", "O MOTIVO", ["Frente fria + ar quente e úmido"], "Previsão · região Sul"),
    painel("f4", "RISCO MAIOR HOJE", ["Pode ter tempo severo"], "Centro ao extremo sul gaúcho"),
    painel("f5", "HOJE · FAIXA LESTE DO SUL", l="Previsão · pode passar de 40 °C", inicio=calor_fim,
           contador=conta(40, em("f5", "40"), "°C", VERMELHO, de=30)),
    painel("f6", "HOJE · 8H30 DA MANHÃ", l="Uma estação na região de Rolante (RS)",
           contador=conta(40, em("f6", "40"), "°C", VERMELHO, de=30)),
    painel("f7", "HOJE · SC, PR E NORTE DO RS", ["Pancada à tarde ou à noite"], "Previsão"),
    painel("f8", "AMANHÃ · DOMINGO, 27/12", l="Perto ou acima de 30 °C · novas pancadas",
           contador=conta(30, em("f8", "30"), "°C", AMARELO, de=20)),
    painel("f9", "SEGUNDA A QUARTA", ["Pancadas quase todo dia"], "Centro ao extremo sul gaúcho"),
    painel("f10", "PERTO DE 31/12", ["Outra frente fria"], "Previsão · novas tempestades"),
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


INMET = "INMET · aviso amarelo 28993 · tempestade · 26/12 8h15 a 23h59"
fontes = [
    fonte(CAPA, ini("f2"), INMET),
    fonte(ini("f2"), ini("f3"), MET),
    fonte(ini("f3"), ini("f4"), f"{MET}<br>{GOES}"),
    fonte(ini("f4"), fim("f10"), MET),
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
     "camera":camera,"sat":SAT,"colunas":colunas,"telas":telas,"estados":estados,"pinos":pinos,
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
