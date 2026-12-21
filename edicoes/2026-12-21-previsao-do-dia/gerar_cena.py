#!/usr/bin/env python3
"""Previsão do Dia 21/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "21/12/2026"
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
AMARELO = [250, 204, 21]
CALOR = "#FACC15"
CHUVA = "#5ec8ff"
BRASIL = (-53.5, -14.5, 2.83)
CENTRO = (-55.6, -17.7, 4.25)
SUDESTE = (-45.1, -21.3, 4.5)
GAUCHO = (-54.0, -31.1, 5.0)

camera = [chave(0, *CENTRO), chave(CAPA, *CENTRO),
          chave(fim("f1") - .12, *CENTRO)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", (-54.5, -14.0, 3.75), 0, -3, 3)
enquadrar("f3", (-54.5, -22.4, 3.65), 10, -6, 6)
enquadrar("f4", SUDESTE)
enquadrar("f5", (-46.8, -22.2, 4.17))
enquadrar("f6", SUDESTE)
enquadrar("f7", GAUCHO, 15, -10, 5)
enquadrar("f8", CENTRO, 15, -10, 8)
enquadrar("f9", (-54.7, -30.8, 4.8), 19, -10, 12)
enquadrar("f10", GAUCHO, 55, -18, 17)
enquadrar("f11", BRASIL, 0, 0, 0)
enquadrar("f12", BRASIL, 0, 0, 0)
camera.append(chave(DUR, *BRASIL))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
assert TS == sorted(set(TS))
assert (TS[0], TS[-1]) == ("2026-12-20T13:00:00Z", "2026-12-21T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [180, 180, 188]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [175, 175, 185],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .53, "rotulo": "GOES-19 · IR observado"},
}
assert (AQUI / SAT["base"]).is_file() and (AQUI / SAT["fundo"]["src"]).is_file()

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
sudeste = next(a for a in avisos["hoje"] if a["id"] == 56786)
cidades = set(filter(None, sudeste["geocodes"].split(",")))
ibge = {"31": "MG", "33": "RJ", "35": "SP"}
ufs_aviso = Counter(ibge[c[:2]] for c in cidades)
assert (sudeste["id_aviso"], sudeste["descricao"], sudeste["severidade"]) == (28939, "Tempestade", "Perigo")
assert (sudeste["inicio"], sudeste["fim"]) == ("2026-12-21 12:00", "2026-12-21 23:59")
assert (len(cidades), set(ufs_aviso)) == (575, {"SP", "MG", "RJ"})

volume = em("f10", "300")
granizo = em("f6", "granizo")
colunas = [{"id": "faixa-prevista-rs", "ini": volume - 1.0, "fim": fim("f10"),
            "raio": 24000, "cor": AZUL, "escala": 1750, "varredura": 0,
            "dados": [{"p": [-54.65, -30.75], "v": 200, "id": "limite-inferior"},
                      {"p": [-53.43, -31.32], "v": 300, "id": "limite-superior"}]}]
telas = [{"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
         {"src": "capa-dia/temporal.png", "ini": granizo - .12,
          "fim": fim("f6"),
          "fade": .12, "zoom": .04, "selo": "Ilustração"}]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid), ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("pico-calor", "f1", {"MT", "MS"}, LAR, .3, inicio=CAPA),
    estado("calor-hoje", "f3", {"MT", "RS", "SC", "PR"}, LAR, .25),
    estado("calor-capitais", "f4", {"MG", "RJ"}, LAR, .28),
    estado("inmet-sudeste", "f5", ufs_aviso, LAR, .37),
    estado("trovoadas", "f7", {"RS"}, AZUL, .27),
    estado("calor-quinta", "f8", {"MT", "MS"}, LAR, .36),
    estado("temporais-rs", "f9", {"RS"}, AZUL, .30),
    estado("acumulado-rs", "f10", {"RS"}, AZUL, .21),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .55 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("MT e norte de MS", "Véspera de Natal", -55.7, -17.6, "f1", inicio=CAPA + .1),
    pin("Sul do Brasil", "Máximas perto de 35 °C", -52.3, -27.2, "f3", termino=em("f3", "Cuiabá")),
    pin("Perto de Cuiabá", "Calor nesta segunda", -56.1, -15.6, "f3", inicio=em("f3", "Cuiabá")),
    pin("Belo Horizonte", "Máxima prevista de 33 °C", -43.94, -19.92, "f4", termino=em("f4", "Rio")),
    pin("Rio de Janeiro", "Máxima prevista de 35 °C", -43.2, -22.91, "f4", inicio=em("f4", "Rio")),
    pin("Sudeste", "UFs com municípios no aviso", -46.4, -22.5, "f5"),
    pin("Rio Grande do Sul", "Madrugada e manhã de terça", -53.4, -30.6, "f7"),
    pin("Mato Grosso", "Pico previsto na quinta", -55.65, -14.2, "f8", termino=em("f8", "norte")),
    pin("Norte de MS", "Pico previsto na quinta", -54.35, -18.1, "f8", inicio=em("f8", "norte")),
    pin("Sul gaúcho", "Temporais entre quinta e sexta", -53.8, -31.2, "f9"),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, t, unid, cor):
    return {"de": 0, "ate": ate, "ini": t - 1.0, "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, titulo, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": titulo, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


paineis = [
    painel("f1", "VÉSPERA DE NATAL · PREVISÃO", ["Até 46 °C no Centro-Oeste"], inicio=CAPA),
    painel("f2", "ONDA DE CALOR", ["A circulação em altitude sustenta o calor"], "Calor e umidade favorecem pancadas"),
    painel("f3", "SEGUNDA · MÁXIMAS PREVISTAS", ["Sul perto de 35 °C"], "Região de Cuiabá",
           contador=conta(40, em("f3", "40"), "°C", CALOR)),
    painel("f4", "SEGUNDA · SUDESTE", ["Belo Horizonte até 33 °C"], "Rio de Janeiro · máxima prevista",
           contador=conta(35, em("f4", "35"), "°C", CALOR)),
    painel("f5", "HOJE · AVISO LARANJA", ["Tempestade em áreas de SP, MG e RJ"], "INMET · 12h às 23h59",
           contador=conta(len(cidades), em("f5", "575"), "MUNICÍPIOS", "#ff8c1a")),
    painel("f6", "PANCADAS DE VERÃO", ["Granizo e ventania"], "Fim da tarde e noite", termino=granizo - .12),
    painel("f7", "TERÇA · BAIXA PRESSÃO", ["Trovoadas no RS"], "Da madrugada à manhã"),
    painel("f8", "CALOR SOBE NA QUARTA", ["Quinta · até 46 °C"], "Áreas de MT e norte de MS"),
    painel("f9", "TEMPORAIS NO SUL GAÚCHO", ["De quinta para sexta"], "Frente fria no fim de semana"),
    painel("f10", "ACUMULADO PREVISTO · ATÉ",
           ["Do centro ao extremo sul gaúcho"], "Faixa prevista de 200 a 300 mm até 01/01",
           contador=conta(300, volume, "MM", CHUVA)),
    painel("f11", "COMENTA AQUI"),
]
paineis[-1]["itens"] = [{"t": em("f11", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f11", "na"), "txt": "NA SUA CIDADE?"}]
# Antes da animação, mantenha o texto do painel sem exibir zero como previsão.
com_contagem = []
for p in paineis:
    c = p.get("contador")
    if c and p["ini"] < c["ini"]:
        com_contagem.append({k: v for k, v in p.items() if k != "contador"} | {"fim": c["ini"]})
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


fontes = [
    fonte(CAPA, ini("f2"), MET),
    fonte(ini("f2"), ini("f3"), f"{MET}<br>{GOES}"),
    fonte(ini("f3"), ini("f5"), MET),
    fonte(ini("f5"), ini("f6"), "INMET · aviso laranja 28939 · 21/12/2026"),
    fonte(ini("f6"), ini("f11"), MET),
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "temporais": "#ff8c1a", "tempestade": "#ff8c1a", "trovoadas": "#ff8c1a",
    "granizo": "#ff8c1a", "ventania": "#ff8c1a", "comenta": AM,
    "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "parana", "rio", "hoje", "sexta",
         "segunda", "terca", "quarta", "quinta", "natal", "cuiaba", "inemaclub"}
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
