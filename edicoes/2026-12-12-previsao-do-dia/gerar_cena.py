#!/usr/bin/env python3
"""Previsão do Dia 12/12/2026. Gera cena.js; --canto usa avatar/tempos.json.
Fontes e rastreabilidade em pesquisa/boletim.md. TEMPOS=tempos.json permite validar --canto antes do avatar."""
import os
import difflib, json, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "12/12/2026"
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
SUL = {"PR", "SC", "RS"}
BR = (-53.0, -17.0, 3.85)
SUL_MAPA = (-52.7, -27.1, 4.85)
camera = [chave(0, *SUL_MAPA, 8, -5), chave(CAPA, *SUL_MAPA, 8, -5)]
for fid, regiao, pitch, bearing, giro in [
    ("f1", SUL_MAPA, 8, -5, 0),
    ("f2", (-53.1, -23.8, 4.55), 54, -15, 8),
    ("f3", (-54.9, -21.5, 4.65), 0, 0, 3),
    ("f4", (-54.8, -23.7, 5.1), 11, -7, 1),
    ("f5", (-54.4, -24.1, 4.92), 8, 1, -2),
    ("f6", (-52.75, -27.35, 5.42), 8, 0, 4),
    ("f7", (-53.1, -26.6, 5.05), 12, -6, 2),
    ("f8", (-52.45, -27.45, 4.82), 13, -5, 6),
    ("f9", BR, 0, 0, 0),
    ("f10", BR, 0, 0, 0),
]:
    if fid != "f1":
        camera.append(chave(ini(fid) + min(.85, (fim(fid) - ini(fid)) / 4),
                            *regiao, pitch, bearing))
    ultimo = min(fim(fid) - .08, FALA[fid]["palavras"][-1]["f"] + .2)
    if ultimo > camera[-1]["t"]:
        camera.append(chave(ultimo, *regiao, pitch, giro))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))


def brt(z):
    d = datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)
    return f"{d:%d/%m %Hh%M}"


TS = json.loads((AQUI / "sat/web/ir_tempos.json").read_text())
quadros = [AQUI / f"sat/web/ir{i:02d}-borda.webp" for i in range(len(TS))]
assert len(quadros) == 48 and all(p.is_file() for p in quadros)
assert (TS[0], TS[-1]) == ("2026-12-11T13:00:00Z", "2026-12-12T12:30:00Z")
horas = list(map(brt, TS))
GOES = f"NOAA/GOES-19 · IR · {horas[0]} a {horas[-1]} (Brasília)"
SAT = {
    "fundo": {"src": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [165, 165, 175]},
    "base": "sat/web/geocolor-borda.webp", "bbox": [-76, -35, -33, 7], "tint": [165, 165, 175],
    "ir": {"frames": [str(p.relative_to(AQUI)) for p in quadros], "tempos": horas,
           "ini": ini("f3"), "fim": fim("f3"), "dur": fim("f3") - ini("f3"),
           "alfa": .79, "rotulo": "GOES-19 · IR observado"},
}

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())
ibge = {"35": "SP", "41": "PR", "42": "SC", "43": "RS", "50": "MS"}


def conferir_aviso(grupo, id_, dia, hora_final, esperado):
    aviso = next(a for a in avisos[grupo] if a["id"] == id_)
    codigos = set(filter(None, aviso["geocodes"].split(",")))
    por_uf = Counter(ibge[c[:2]] for c in codigos)
    assert por_uf == esperado, por_uf
    assert (aviso["descricao"], aviso["severidade"]) == ("Tempestade", "Perigo")
    assert aviso["inicio"].startswith(f"2026-12-{dia} ")
    assert aviso["fim"] == f"2026-12-{dia} {hora_final}"
    return aviso, por_uf


hoje, cidades_uf = conferir_aviso(
    "hoje", 56675, "12", "23:59", {"PR": 399, "SC": 194, "RS": 130, "SP": 313, "MS": 58})
domingo, _ = conferir_aviso(
    "futuro", 56671, "13", "23:59", {"RS": 481, "SC": 117, "PR": 157, "MS": 14})
segunda, _ = conferir_aviso(
    "futuro", 56690, "14", "12:00", {"RS": 497, "SC": 206, "PR": 135})
total_sul = sum(cidades_uf[uf] for uf in SUL)
assert total_sul == 723 and cidades_uf.total() == 1094
assert "50 e 100 mm/dia" in " ".join(hoje["riscos"])
INMET = f"INMET · aviso laranja {hoje['id_aviso']} · 12/12 até 23h59"

numero_chuva = em("f2", "100")
alagamento = em("f5", "alagamento")
orientacao = em("f5", "Se")
colunas = [{
    "id": "limite-do-aviso", "ini": numero_chuva - 1.2, "fim": fim("f2"),
    "raio": 29000, "cor": AZUL, "escala": 1350, "varredura": 0,
    "dados": [{"p": [-53.0, -24.65], "v": 100, "id": "limite"}],
}]
telas = [
    {"src": "capa-dia/abertura.png", "ini": 0, "fim": CAPA, "fade": .001, "zoom": 0},
    {"src": "capa-dia/alagamento.png", "ini": alagamento, "fim": fim("f5"),
     "fade": .001, "zoom": .035, "selo": "ILUSTRAÇÃO · RISCO DE ALAGAMENTO"},
]
assert all(t["ini"] < t["fim"] and (AQUI / t["src"]).is_file() for t in telas)


def estado(id_, fid, ufs, cor, alfa=.28, inicio=None, termino=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino, ufs=sorted(ufs), cor=cor, alfa=alfa)


estados = [
    estado("sul-sabado", "f1", SUL, LAR, .36, inicio=CAPA),
    estado("aviso-12", "f2", cidades_uf, LAR, .33),
    estado("faixa-de-chuva", "f4", {"PR", "MS"}, LAR),
    estado("pancadas-isoladas", "f6", {"SC", "RS"}, AZUL),
    estado("temporais-domingo", "f7", SUL, LAR),
    estado("frente-fria", "f8", SUL, AZUL),
]


def pin(nome, sub, lon, lat, fid, inicio=None, termino=None):
    return dict(nome=nome, sub=sub, lon=lon, lat=lat, h=28,
                ini=ini(fid) + .55 if inicio is None else inicio,
                fim=fim(fid) if termino is None else termino)


pinos = [
    pin("Região Sul", "Aviso laranja", -52.5, -27.05, "f1", inicio=CAPA + .15),
    pin("Baixa pressão", "Umidade da Amazônia", -54.6, -23.05, "f3"),
    pin("Oeste e noroeste do PR", "Possíveis trovoadas", -53.65, -24.45, "f4",
        termino=em("f4", "Mato")),
    pin("Sul e sudeste de MS", "Risco de chuva forte", -53.1, -22.65, "f4",
        inicio=em("f4", "Mato")),
    pin("Paraguai", "Risco de tempestade", -56.25, -24.3, "f4",
        inicio=em("f4", "Paraguai")),
    pin("Pancadas isoladas", "Oeste de SC e noroeste do RS", -53.3, -27.2, "f6",
        termino=em("f6", "noite")),
    pin("Norte do RS", "Possível reforço à noite", -52.05, -28.1, "f6",
        inicio=em("f6", "noite")),
    pin("Faixa de temporais", "Oeste do Sul · domingo", -53.0, -27.05, "f7"),
    pin("Oeste do Sul", "Frente fria · 14 e 15/12", -53.57, -27.05, "f8"),
]
assert all(p["ini"] < p["fim"] for p in pinos)


def conta(ate, fid, palavra, unid, cor):
    return {"de": 0, "ate": ate, "ini": em(fid, palavra) - 1.0,
            "dur": 1.0, "cor": cor, "unid": unid}


def painel(fid, titulo, itens=(), l="", inicio=None, termino=None, **extra):
    a = ini(fid) if inicio is None else inicio
    b = fim(fid) if termino is None else termino
    return {"ini": a, "fim": b, "k": titulo, "borda": "rgba(94,200,255,.8)",
            "itens": [{"t": a, "txt": x} for x in itens], "l": l, **extra}


cidades = conta(cidades_uf.total(), "f2", "1.094", "MUNICÍPIOS", "#ff8c1a")
chuva = conta(100, "f2", "100", "MM/DIA", "#5ec8ff")
paineis = [
    painel("f1", "AVISO LARANJA · SUL", ["723 cidades"], "Tempestade · até 23h59", inicio=CAPA),
    painel("f2", "AVISO LARANJA · BRASIL", ["Partes de PR, SC, RS, SP e MS"], termino=cidades["ini"]),
    painel("f2", "AVISO LARANJA · BRASIL", l="Tempestade · até 23h59",
           inicio=cidades["ini"], termino=chuva["ini"], contador=cidades),
    painel("f2", "PREVISÃO DO INMET · ATÉ", l="Em pontos da área do aviso",
           inicio=chuva["ini"], contador=chuva),
    painel("f3", "BAIXA PRESSÃO", ["Ar quente e úmido da Amazônia"], "Satélite observado"),
    painel("f4", "CHUVA FORTE · SÁBADO", ["Oeste e noroeste do PR", "Sul e sudeste de MS · Paraguai"]),
    painel("f5", "RISCO LOCALIZADO", ["Alagamento e enxurrada"], termino=alagamento),
    painel("f6", "PANCADAS ISOLADAS · SÁBADO", ["Oeste catarinense · Noroeste gaúcho"],
           "Pode chover mais no norte gaúcho à noite"),
    painel("f7", "TEMPORAIS · DOMINGO", ["Noroeste do RS · Oeste de SC", "Sudoeste e centro do PR"]),
    painel("f8", "FRENTE FRIA · 14 E 15/12", ["Chuva pode ganhar força no oeste do Sul"]),
    painel("f9", "COMENTA AQUI", termino=FALA["f9"]["palavras"][-1]["f"] + .18),
]
paineis[-1]["itens"] = [{"t": em("f9", "Como"), "txt": "COMO ESTÁ O CLIMA"},
                        {"t": em("f9", "na"), "txt": "NA SUA CIDADE?"}]
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
paineis = [p for p in paineis if p["ini"] < p["fim"]]
for p in paineis:
    if "contador" in p:
        assert p["ini"] + 1.0 < p["fim"], p

cta = {"img": True, "ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f10", "inema.club"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": CAPA, "fim": ini("f3"), "html": INMET},
    {"ini": ini("f3"), "fim": ini("f4"), "html": f"{MET}<br>{GOES}"},
    {"ini": ini("f4"), "fim": orientacao, "html": MET},
    {"ini": orientacao, "fim": fim("f5"), "html": "Defesa Civil Nacional · orientação em alagamentos"},
    {"ini": ini("f6"), "fim": ini("f7"), "html": MET},
    {"ini": ini("f7"), "fim": ini("f8"),
     "html": f"{MET}<br>INMET · aviso laranja {domingo['id_aviso']} · domingo até 23h59"},
    {"ini": ini("f8"), "fim": ini("f9"),
     "html": f"{MET}<br>INMET · aviso laranja {segunda['id_aviso']} · segunda até 12h"},
]

# ---------------------------------------------------------------- legenda
AM = "#FACC15"
CORES = {
    "chuva": "#5ec8ff", "pancadas": "#5ec8ff", "milimetros": "#5ec8ff",
    "alagamento": "#ff8c1a", "temporais": "#ff8c1a", "enxurrada": "#ff8c1a",
    "tempestades": "#ff8c1a",
    "comenta": AM, "inteligencia": AM, "artificial": AM,
}
LUGAR = {"brasil", "sul", "sudeste", "oeste", "sudoeste", "noroeste", "gaucho",
         "catarinense", "parana", "paraguai", "amazonia", "hoje", "amanha",
         "sabado", "domingo", "segunda", "terca", "inemaclub"}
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
     "camera":camera,"sat":SAT,"colunas":colunas,"telas":telas,"estados":estados,"pinos":pinos,
     "paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
# A abertura já traz a data em tela cheia; o cabeçalho volta com o mapa.
estilo_capa = 'body:has(#telas .tl:first-child[style*="opacity: 1"]) #topo{visibility:hidden}'
cena_js = "window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
# O inventário do motor lê o JSON entre as primeiras e últimas chaves do arquivo.
estilo_js = json.dumps(estilo_capa).replace("{", r"\u007b").replace("}", r"\u007d")
cena_js += "document.head.appendChild(document.createElement('style')).textContent=" + estilo_js + ";\n"
(AQUI / "cena.js").write_text(cena_js)
print(f"cena.js ok · duração {DUR} · IR {len(quadros)}/{len(TS)} ({horas[0]} a {horas[-1]}) · layout {C['layout']}")
