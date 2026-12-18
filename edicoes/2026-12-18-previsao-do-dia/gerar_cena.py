#!/usr/bin/env python3
"""Previsão do Dia 18/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "18/12/2026"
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
SUL = (-52.3, -26.0, 4.55)
OESTE = (-54.4, -26.9, 4.85)
CENTRO_LESTE = (-50.5, -26.25, 4.65)
AVISO_SEXTA = em("f3", "449")
GRANIZO = em("f5", "granizo")
VOLUME = em("f8", "70")

camera = [chave(0, *OESTE), chave(CAPA, *OESTE), chave(fim("f1") - .1, *OESTE)]


def enquadrar(fid, regiao, pitch=10, bearing=-5, giro=5):
    a, b = ini(fid), fim(fid)
    camera.extend([chave(a + min(.85, (b - a) / 3), *regiao, pitch, bearing),
                   chave(b - .1, *regiao, pitch, giro)])


enquadrar("f2", (-55.7, -25.4, 3.95), 8, -8, 4)
enquadrar("f3", (-53.6, -23.8, 4.3), 8, -5, 5)
enquadrar("f4", (-45.8, -22.3, 4.8), 9, -7, 4)
enquadrar("f5", (-48.6, -23.9, 4.4), 5, -5, 2)
enquadrar("f6", OESTE, 12, -9, 4)
enquadrar("f7", CENTRO_LESTE, 8, -5, 5)
enquadrar("f8", (-54.6, -27.5, 5.0), 55, -18, 17)
enquadrar("f9", SUL, 10, -7, 4)
enquadrar("f10", SUL, 0, 0, 0)
camera.append(chave(DUR, *SUL))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 43 and all(p.is_file() for p in quadros)
assert TS == sorted(set(TS))
assert (TS[0], TS[-1]) == ("2026-12-17T15:30:00Z", "2026-12-18T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [180, 180, 188]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [175, 175, 185],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f2"), "fim": fim("f2"), "dur": fim("f2") - ini("f2"),
           "alfa": .66, "rotulo": "GOES-19 · IR observado"},
}
assert (AQUI / SAT["base"]).is_file() and (AQUI / SAT["fundo"]["src"]).is_file()

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
ibge = {"31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
        "42": "SC", "43": "RS", "50": "MS"}


def aviso(grupo, id_, numero, nivel, dia, inicio, total, ufs):
    item = next(a for a in avisos[grupo] if a["id"] == id_)
    cidades = set(filter(None, item["geocodes"].split(",")))
    cidades_uf = Counter(ibge[c[:2]] for c in cidades)
    assert (item["id_aviso"], item["descricao"], item["severidade"]) == (numero, "Tempestade", nivel)
    assert (item["inicio"], item["fim"]) == (f"2026-12-{dia} {inicio}", f"2026-12-{dia} 23:59")
    assert (len(cidades), set(cidades_uf)) == (total, ufs)
    return cidades_uf


sul_ms = aviso("hoje", 56751, 28916, "Perigo Potencial", 18, "15:00", 449, {"PR", "SC", "RS", "MS"})
sudeste = aviso("hoje", 56752, 28917, "Perigo", 18, "09:00", 546, {"SP", "MG", "RJ", "ES"})
sabado = aviso("futuro", 56764, 28924, "Perigo", 19, "00:00", 675, {"PR", "SC", "RS", "MS", "SP"})

colunas = [{"id": "faixa-prevista-oeste", "ini": VOLUME - 1.2, "fim": fim("f8"),
            "raio": 49000, "cor": AZUL, "escala": 4900, "varredura": 0,
            "dados": [{"p": [-54.95, -27.20], "v": 50, "id": "limite-inferior"},
                      {"p": [-53.85, -27.20], "v": 70, "id": "limite-superior"}]}]
telas = [{"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
         {"src": "capa-dia/granizo.png", "ini": GRANIZO - .12, "fim": fim("f5"),
          "fade": .12, "zoom": .04, "selo": "Ilustração"}]
assert all((AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino,
                ufs=sorted(ufs), cor=cor, alfa=alfa)


UFS_SUL = {"PR", "SC", "RS"}
AMARELO = [250, 204, 21]
estados = [
    estado("chuva-oeste", "f1", UFS_SUL, AZUL, .23, inicio=CAPA),
    estado("inmet-sul-ms", "f3", sul_ms, AMARELO, .32),
    estado("inmet-sudeste", "f4", sudeste, LAR, .33),
    estado("inmet-sabado", "f6", sabado, LAR, .30),
    estado("chuva-domingo", "f7", UFS_SUL, AZUL, .23),
    estado("acumulado-oeste", "f8", UFS_SUL, AZUL, .18),
    estado("trovoadas-inicio-semana", "f9", UFS_SUL, LAR, .20),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=30,
                ini=ini(fid) + .65 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Oeste do Sul", "Previsão até domingo", -53.7, -27.3, "f1", inicio=CAPA + .15),
    pin("Áreas de instabilidade", "Recorte do satélite", -56.7, -28.8, "f2"),
    pin("Mato Grosso do Sul", "Aviso de tempestade", -54.55, -21.3, "f3"),
    pin("Sul do Brasil", "Aviso de tempestade", -52.75, -26.7, "f3"),
    pin("São Paulo", "Risco de temporais", -47.50, -23.3, "f4", termino=em("f4", "sul")),
    pin("Sul de Minas", "Risco de temporais", -45.8, -21.9, "f4",
        inicio=em("f4", "sul"), termino=em("f4", "Rio")),
    pin("Rio de Janeiro", "Risco em áreas do estado", -43.2, -22.9, "f4", inicio=em("f4", "Rio")),
    pin("Oeste do Sul", "Pancadas possíveis a qualquer hora", -53.8, -27.2, "f6"),
    pin("Centro-leste do Sul", "Trovoadas à tarde e à noite", -49.9, -27.6, "f7",
        inicio=em("f7", "centro", 1)),
    pin("Sul do Brasil", "Trovoadas mais prováveis à tarde", -51.8, -27.4, "f9"),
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
    painel("f1", "ACUMULADO PREVISTO ATÉ DOMINGO", ["Até 70 mm no oeste do Sul"], inicio=CAPA),
    painel("f2", "BAIXA PRESSÃO SE APROXIMA", ["Calor e umidade favorecem pancadas fortes"]),
    painel("f3", "SEXTA · AVISO AMARELO DE TEMPESTADE",
           l="UFs com municípios incluídos · 15h–23h59", inicio=max(ini("f3"), AVISO_SEXTA - 1.3),
           contador=conta(449, AVISO_SEXTA, "MUNICÍPIOS", "#FACC15")),
    painel("f4", "SEXTA · RISCO DE TEMPORAIS", ["SP, sul de Minas e áreas do Rio"],
           "Laranja · UFs com municípios no aviso do INMET"),
    painel("f5", "SEXTA · DA METADE DA TARDE À NOITE", ["Risco de granizo e ventania"]),
    painel("f6", "SÁBADO · OESTE DO SUL", ["Pancadas possíveis desde a madrugada"],
           "Laranja · UFs com municípios no aviso do INMET"),
    painel("f7", "PREVISÃO DE CHUVA · CAPITAIS DO SUL", l="Soma diária prevista em mm", grafico=grafico),
    painel("f8", "ACUMULADO PREVISTO · ATÉ",
           l="Faixa de 50 a 70 mm · oeste do Sul até domingo",
           contador=conta(70, VOLUME, "MM", "#5ec8ff")),
    painel("f9", "INÍCIO DA SEMANA · TENDÊNCIA", ["Abafamento e trovoadas"], "Mais prováveis à tarde e à noite"),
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


def fonte(inicio, fim_, html):
    return {"ini": inicio, "fim": fim_, "html": html}


fontes = [
    fonte(CAPA, ini("f2"), MET),
    fonte(ini("f2"), ini("f3"), f"{MET}<br>{GOES}"),
    fonte(ini("f3"), ini("f4"), f"{MET}<br>INMET · aviso amarelo 28916"),
    fonte(ini("f4"), ini("f5"), f"{MET}<br>INMET · aviso laranja 28917"),
    fonte(ini("f5"), ini("f6"), MET),
    fonte(ini("f6"), ini("f7"), f"{MET}<br>INMET · aviso laranja 28924"),
    fonte(ini("f7"), ini("f8"), f"{MET}<br>Open-Meteo · previsão de {DATA}"),
    fonte(ini("f8"), ini("f10"), MET),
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
         "sabado", "domingo", "inemaclub"}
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
