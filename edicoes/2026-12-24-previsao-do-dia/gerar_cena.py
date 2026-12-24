#!/usr/bin/env python3
"""Previsão do Dia 24/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "24/12/2026"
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
CALOR = (-50.5, -13.8, 3.0)
CENTRO = (-51.5, -18.2, 3.9)
SC = (-51.0, -27.3, 5.55)
CAMPANHA = (-54.0, -30.8, 5.1)
SUL = (-52.1, -27.9, 4.45)

sudeste = em("f7", "Em")
camera = [chave(0, *CALOR, 0, -4), chave(CAPA, *CALOR, 0, -4),
          chave(fim("f1") - .12, *CALOR, 0, 3)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", (-51.5, -14.5, 3.1), 0, -3, 3)
enquadrar("f3", CENTRO, 10, -6, 5)
enquadrar("f4", SC, 12, -6, 5)
enquadrar("f5", CAMPANHA, 12)
enquadrar("f6", (-51.5, -19.5, 3.45), 6, -4, 4)
# f7: primeiro o Sul (40 a 42 °C), depois Sudeste e Centro-Oeste (45 °C)
camera.extend([chave(ini("f7") + .85, *SUL, 12, -6), chave(sudeste - .15, *SUL, 12, 2),
               chave(sudeste + .95, -49.8, -19.0, 3.85, 28, -9), chave(fim("f7") - .1, -49.8, -19.0, 3.85, 28, 7)])
enquadrar("f8", (-48.8, -19.6, 4.05), 18, 7, -4)
enquadrar("f9", CAMPANHA, 13, -6, 6)
enquadrar("f10", SUL, 10, -7, 5)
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
assert (TS[0], TS[-1]) == ("2026-12-23T13:00:00Z", "2026-12-24T12:30:00Z")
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


# Aviso vermelho (Grande Perigo) de onda de calor: 16 estados + DF; não inclui RS, SC nem PR.
calor_count, calor_ufs = aviso(
    "hoje", 56826, 28966, "Onda de Calor", "Grande Perigo", "2026-12-23 12:25", "2026-12-28 18:00", 2257,
    {"TO", "MA", "PI", "CE", "RN", "PB", "PE", "AL", "BA", "MG", "ES", "RJ", "SP", "MS", "MT", "GO", "DF"})
assert len(calor_ufs - {"DF"}) == 16
SUL_UFS = {"RS", "SC", "PR"}
SE_CO = {"SP", "MG", "RJ", "ES", "MT", "MS", "GO", "DF"}

ventania = em("f9", "ventania")
foto_ini = ventania - .12
foto_fim = min(fim("f9") - .3, ventania + 2.3)
assert ini("f9") < foto_ini < foto_fim < fim("f9")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/temporal.png", "ini": foto_ini, "fim": foto_fim,
     "fade": .12, "zoom": .04, "selo": "Ilustração"},
]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=.29)


estados = [
    estado("aviso-calor", "f1", calor_ufs, VERM, CAPA),
    estado("aviso-calor-2", "f2", calor_ufs, VERM),
    estado("calor-hoje", "f3", {"MT", "MS", "GO", "SP", "MG"}, LAR),
    estado("calor-sc", "f4", {"SC"}, LAR),
    estado("temporal-gaucho", "f5", {"RS"}, AZUL),
    estado("calor-natal", "f6", calor_ufs | SUL_UFS, LAR),
    estado("calor-sabado", "f7", SUL_UFS, LAR, termino=sudeste),
    estado("calor-45", "f7", SE_CO, VERM, inicio=sudeste),
    estado("sensacao", "f8", SE_CO, VERM),
    estado("frente-fria", "f9", {"RS"}, AZUL),
    estado("proxima-semana", "f10", SUL_UFS, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Mato Grosso e MS", "38 a 40 °C previstos", -56.2, -13.6, "f3", inicio=em("f3", "Mato")),
    pin("Goiás e Minas", "38 a 40 °C previstos", -46.0, -18.4, "f3", inicio=em("f3", "Goiás")),
    pin("São Paulo", "38 a 40 °C previstos", -48.6, -22.6, "f3", inicio=em("f3", "São")),
    pin("Litoral de SC", "Pode bater 40 °C", -48.75, -27.2, "f4", inicio=em("f4", "litoral")),
    pin("Extremo oeste de SC", "Pode bater 40 °C", -53.5, -26.85, "f4", inicio=em("f4", "extremo")),
    pin("Centro ao extremo sul gaúcho", "Risco de temporais hoje", -53.6, -31.4, "f5"),
    pin("Região Sul", "40 a 42 °C previstos no sábado", -51.6, -27.6, "f7", termino=sudeste),
    pin("Sudeste", "Até 45 °C previstos no sábado", -44.6, -21.6, "f7", inicio=em("f7", "Sudeste")),
    pin("Centro-Oeste", "Até 45 °C previstos no sábado", -55.6, -14.2, "f7", inicio=em("f7", "Centro-Oeste")),
    pin("Centro e extremo sul gaúcho", "Frente fria no sábado", -53.6, -31.4, "f9", termino=foto_ini),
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
    painel("f1", "AVISO VERMELHO DO INMET", ["2.257 cidades · onda de calor"], "Válido até segunda, 28/12, 18h", inicio=CAPA),
    painel("f2", "ONDA DE CALOR · AVISO DO INMET", l="Onda de calor até segunda, 28/12 · inclui o DF",
           contador=conta(16, em("f2", "16"), "ESTADOS", AMARELO)),
    painel("f3", "HOJE · CALOR PREVISTO", l="MT, MS, GO, SP e MG · de 38 a 40 °C",
           contador=conta(40, em("f3", "40"), "°C", AMARELO, de=35)),
    painel("f4", "HOJE · SANTA CATARINA", ["Pode bater 40 °C"], "Litoral e extremo oeste"),
    painel("f5", "HOJE · RISCO DE TEMPORAIS", ["Centro ao extremo sul gaúcho"], "Pancadas com trovoadas"),
    painel("f6", "NATAL E SÁBADO · 25 E 26/12", ["Calor ainda mais forte"], "Previsão"),
    painel("f7", "SÁBADO · 26/12 · REGIÃO SUL", l="Maioria das cidades do Sul · de 40 a 42 °C", termino=sudeste,
           contador=conta(42, em("f7", "42"), "°C", AMARELO, de=38)),
    painel("f7", "SÁBADO · SUDESTE E CENTRO-OESTE", l="Previsão em algumas áreas", inicio=sudeste,
           contador=conta(45, em("f7", "45"), "°C", "#ff4a2e", de=40)),
    painel("f8", "SENSAÇÃO TÉRMICA · PREVISÃO", l="Pode passar de 60 °C · beba água, evite o sol forte",
           contador=conta(60, em("f8", "60"), "°C", "#ff4a2e", de=45)),
    painel("f9", "SÁBADO · FRENTE FRIA", ["Temporais com ventania"], "Centro e extremo sul gaúcho", termino=foto_ini),
    painel("f10", "DOMINGO · 27/12", ["Calor continua"], "Próxima semana: mais pancadas com trovoadas"),
    painel("f11", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f11", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f11", "na"), "txt": "NA SUA CIDADE?"}]
paineis[-2]["itens"].append({"t": em("f10", "Na"), "txt": "Pancadas mais frequentes"})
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


INMET = "INMET · aviso vermelho 28966 · onda de calor · 23/12 12h25 a 28/12 18h"
fontes = [
    fonte(CAPA, ini("f2"), INMET),
    fonte(ini("f2"), ini("f3"), f"{INMET}<br>{GOES}"),
    fonte(ini("f3"), fim("f10"), MET),
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
    "rajadas": "#ff8c1a", "vendaval": "#ff8c1a", "ventania": "#ff8c1a", "comenta": AM,
    "calor": "#ff8c1a", "vermelho": "#ff4a2e", "sensacao": "#ff8c1a",
    "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "parana", "rio", "hoje", "sexta",
         "terca", "quarta", "quinta", "sexta", "sabado", "domingo", "gaucho", "inemaclub",
         "segunda", "natal", "catarina", "goias", "minas", "centrooeste", "inmet"}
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
