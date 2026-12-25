#!/usr/bin/env python3
"""Previsão do Dia 25/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "25/12/2026"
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
CAMPANHA = (-54.0, -30.75, 6.5)
RS = (-53.6, -30.4, 4.9)
LITORAL = (-48.0, -25.7, 5.6)
SUL = (-52.1, -27.9, 4.45)
CALOR = (-49.5, -15.2, 3.6)

mato = em("f6", "De", 2)  # o 1º "de" é o de "passar de 40 °C"
camera = [chave(0, *CAMPANHA, 52, -18), chave(CAPA, *CAMPANHA, 52, -18),
          chave(fim("f1") - .12, *CAMPANHA, 55, 2), chave(fim("f2") - .1, *CAMPANHA, 55, 24)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f3", (-53.9, -31.0, 5.9), 30, 14, 6)
enquadrar("f4", RS, 8, -5, 5)
enquadrar("f5", LITORAL, 12, -6, 5)
# f6: primeiro o oeste do Sul, depois de Mato Grosso à Bahia
camera.extend([chave(ini("f6") + .85, -53.2, -26.6, 4.7, 12, -6), chave(mato - .15, -53.2, -26.6, 4.7, 12, 2),
               chave(mato + .95, *CALOR, 22, -8), chave(fim("f6") - .1, *CALOR, 22, 6)])
enquadrar("f7", (-49.6, -28.2, 4.9), 16, 7, -4)
enquadrar("f8", SUL, 12, -6, 6)
enquadrar("f9", SUL, 6, 4, -3)
enquadrar("f10", (-52.5, -24.5, 3.7), 0, -3, 3)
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
assert (TS[0], TS[-1]) == ("2026-12-24T15:00:00Z", "2026-12-25T14:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [180, 180, 188]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [175, 175, 185],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f4"), "fim": fim("f4"), "dur": fim("f4") - ini("f4"),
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


# Aviso vermelho (Grande Perigo) de acumulado de chuva: 20 cidades do sul do RS, hoje até 23h59.
chuva_count, chuva_ufs = aviso(
    "hoje", 56858, 28986, "Acumulado de Chuva", "Grande Perigo", "2026-12-25 09:12", "2026-12-25 23:59", 20, {"RS"})
assert chuva_count == 20
SUL_UFS = {"RS", "SC", "PR"}
QUENTE = {"MT", "MS", "GO", "DF", "SP", "MG", "BA"}

# Colunas 3D: o limiar do aviso vermelho (acima de 100 mm/dia) em cidades do aviso. Não é volume medido.
CIDADES = [("Santana do Livramento", -55.53, -30.89), ("Dom Pedrito", -54.67, -30.98), ("São Gabriel", -54.32, -30.34),
           ("Bagé", -54.11, -31.33), ("Caçapava do Sul", -53.49, -30.51), ("Pinheiro Machado", -53.38, -31.58),
           ("Piratini", -53.10, -31.45), ("Canguçu", -52.68, -31.39)]
nomes_aviso = next(a for a in avisos["hoje"] if a["id"] == 56858)["municipios"]
assert all(f"{c} - RS" in nomes_aviso for c, _, _ in CIDADES)
COL_INI = max(CAPA, em("f1", "100") - 1.2)
colunas = [dict(id="aviso-100mm", ini=COL_INI, fim=fim("f2"),
                dados=[dict(id=c, p=[lon, lat], v=100, cor=AZUL) for c, lon, lat in CIDADES],
                cor=AZUL, escala=700, raio=7000, varredura=.1, ordem={c: i for i, (c, _, _) in enumerate(CIDADES)})]

alag = em("f3", "alagamentos")
foto_ini = alag - .12
foto_fim = fim("f3") - .15
assert ini("f3") < foto_ini < foto_fim <= fim("f3")
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/alagamento.png", "ini": foto_ini, "fim": foto_fim,
     "fade": .12, "zoom": .04, "selo": "Ilustração"},
]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=.29)


estados = [
    estado("aviso-chuva", "f1", {"RS"}, VERM, CAPA, fim("f3")),
    estado("baixa-pressao", "f4", {"RS"}, AZUL),
    estado("calor-litoral", "f5", {"SC", "PR", "SP"}, LAR),
    estado("calor-oeste", "f6", SUL_UFS, LAR, termino=mato),
    estado("calor-45", "f6", QUENTE, VERM, inicio=mato),
    estado("calor-sabado", "f7", SUL_UFS, VERM),
    estado("frente-fria", "f8", SUL_UFS, AZUL),
    estado("domingo", "f9", SUL_UFS, AZUL),
    estado("proxima-semana", "f10", SUL_UFS, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Bagé", "Aviso vermelho", -54.11, -31.33, "f2", inicio=em("f2", "Bagé")) | {"h": 110},
    pin("Livramento", "Aviso vermelho", -55.53, -30.89, "f2", inicio=em("f2", "Santana")),
    pin("Canguçu", "Aviso vermelho", -52.68, -31.39, "f2", inicio=em("f2", "Canguçu")),
    pin("Centro ao extremo sul gaúcho", "Pancadas com trovoadas", -53.6, -31.2, "f4"),
    pin("Litoral de SC", "38 a 40 °C previstos", -48.7, -27.9, "f5", inicio=em("f5", "Santa")),
    pin("Litoral do PR", "38 a 40 °C previstos", -48.5, -25.6, "f5", inicio=em("f5", "Paraná")),
    pin("Litoral de SP", "38 a 40 °C previstos", -45.9, -23.8, "f5", inicio=em("f5", "São")),
    pin("Oeste do Sul", "Pode passar de 40 °C", -53.6, -26.6, "f6", termino=mato),
    pin("Mato Grosso", "Até 45 °C previstos", -57.6, -14.4, "f6", inicio=em("f6", "Mato")),
    pin("Bahia", "Até 45 °C previstos", -41.4, -11.6, "f6", inicio=em("f6", "Bahia")),
    pin("Faixa litorânea do Sul", "Pode passar de 43 °C amanhã", -48.9, -27.9, "f7", inicio=em("f7", "faixa")),
    pin("Região Sul", "Frente fria · risco de tempestades", -52.4, -28.4, "f8", inicio=em("f8", "frente")),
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
    painel("f1", "AVISO VERMELHO DO INMET · HOJE", l="Sul do RS · acima de 100 mm/dia · limiar do aviso", inicio=CAPA,
           contador=conta(100, em("f1", "100"), "mm", "#5ec8ff", de=40)),
    painel("f2", "AVISO VERMELHO · CHUVA", l="Sul do RS · hoje até 23h59",
           contador=conta(20, em("f2", "20"), "CIDADES", AMARELO)),
    painel("f3", "RISCO HOJE · SUL DO RS", ["Grandes alagamentos"], "Rios podem transbordar", termino=foto_ini),
    painel("f4", "BAIXA PRESSÃO", ["Pancadas com trovoadas"], "Centro ao extremo sul gaúcho"),
    painel("f5", "HOJE · LITORAL DE SC, PR E SP", l="Previsão · de 38 a 40 °C", inicio=em("f5", "Hoje"),
           contador=conta(40, em("f5", "40"), "°C", AMARELO, de=35)),
    painel("f6", "HOJE · OESTE DO SUL", ["Pode passar de 40 °C"], "Previsão", termino=mato),
    painel("f6", "HOJE · DE MATO GROSSO À BAHIA", l="Previsão", inicio=mato,
           contador=conta(45, em("f6", "45"), "°C", "#ff4a2e", de=40)),
    painel("f7", "AMANHÃ · SÁBADO, 26/12", l="Faixa litorânea do Sul · pode passar de 43 °C",
           contador=conta(43, em("f7", "43"), "°C", "#ff4a2e", de=38)),
    painel("f8", "AMANHÃ · FRENTE FRIA", ["Risco de tempestades aumenta"], "Toda a região Sul"),
    painel("f9", "DOMINGO · 27/12", ["Calor diminui um pouco"], "Previsão de chuva"),
    painel("f10", "PRÓXIMA SEMANA", ["Pancadas de verão"], "Previsão"),
    painel("f11", "COMENTA AQUI"),
]
paineis.insert(4, painel("f5", "ONDA DE CALOR", ["Continua no resto do país"], "Previsão", termino=em("f5", "Hoje")))
paineis[-1]["itens"] = [{"t": em("f11", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f11", "na"), "txt": "NA SUA CIDADE?"}]
paineis[-2]["itens"].append({"t": em("f10", "nova"), "txt": "Nova frente fria perto de 31/12"})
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


INMET = "INMET · aviso vermelho 28986 · acumulado de chuva · 25/12 9h12 a 23h59"
fontes = [
    fonte(CAPA, ini("f4"), INMET),
    fonte(ini("f4"), ini("f5"), f"{MET}<br>{GOES}"),
    fonte(ini("f5"), fim("f10"), MET),
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
    "rajadas": "#ff8c1a", "vendaval": "#ff8c1a", "ventania": "#ff8c1a", "comenta": AM,
    "calor": "#ff8c1a", "alagamentos": "#5ec8ff", "tempestades": "#ff8c1a", "vermelho": "#ff4a2e", "sensacao": "#ff8c1a",
    "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "parana", "rio", "hoje", "sexta",
         "terca", "quarta", "quinta", "sexta", "sabado", "domingo", "gaucho", "inemaclub",
         "segunda", "amanha", "bage", "cangucu", "livramento", "bahia", "catarina", "goias", "minas", "centrooeste", "inmet"}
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
               '#telas .tl:nth-child(2)::after{content:"";position:absolute;inset:0 0 auto;height:130px;'
               'background:linear-gradient(rgba(5,8,12,.80),transparent)}')
cena_js = "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
# O inventário do motor lê o JSON entre as primeiras e últimas chaves do arquivo.
estilo_js = json.dumps(estilo_capa).replace("{", r"\u007b").replace("}", r"\u007d")
cena_js += "document.head.appendChild(document.createElement('style')).textContent=" + estilo_js + ";\n"
(AQUI / "cena.js").write_text(cena_js)
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({horas[0]} a {horas[-1]}) · layout {C['layout']}")
