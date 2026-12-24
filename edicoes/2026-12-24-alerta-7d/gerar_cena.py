#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 24/12/2026 para a janela 25/12–31/12.
Com --canto, usa os tempos da fala em avatar/tempos.json e o layout canto."""
import difflib
import json
import math
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
DATA = "24/12/2026"
SEM = "25 A 31/12"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())
B = AQUI / "pesquisa/bruto"


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """Aplica a legenda escrita aos tempos das palavras transcritas."""
    tok = texto.split()
    W = []
    for palavra in t["palavras"]:
        # O Whisper pode separar a parte decimal ou o milhar em outro token.
        w = palavra["w"].strip()
        if W and W[-1]["w"].isdigit() and re.fullmatch(r"(?:,\d+|\.\d{3})[.,]?", w):
            W[-1] = {**W[-1], "w": W[-1]["w"] + w, "f": palavra["f"]}
        else:
            W.append({**palavra, "w": w})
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


def ini(fid):
    return FALA[fid]["ini"]


def fim(fid):
    return FALA[fid]["fim"]


DUR = round(fim(T[-1]["id"]) + 1.6, 2)
AMAR, AZUL, VERM = [250, 204, 21], [60, 150, 255], [255, 64, 45]
GELO, OURO, LARANJA = "#5ec8ff", "#facc15", "#ff8c41"
QUENTE = "#ff6659"
R = json.loads((AQUI / "om/prev15_resumo.json").read_text())
G = json.loads((AQUI / "om/prev15_grade.json").read_text())["pts"]
semana = R["grade"]["semana"]
por_uf = semana["por_uf"]
DIAS = [(date(2026, 12, 25) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
SEX, SAB, DOM, SEG, TER, QUA, QUI = range(7)

pontos = {tuple(q["p"]): q for q in G}
oeste_rs = pontos[-57.0, -30.0]
interior_sp = pontos[-49.5, -21.0]
ponto_rj = pontos[-43.5, -22.5]
capitais = {q["cap"]: q for q in json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]}
cuiaba = capitais["Cuiabá"]
assert all(q["dias"][:7] == DIAS for q in (oeste_rs, interior_sp, ponto_rj, cuiaba))


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_rs = acumulado(oeste_rs)
calor_mt = cuiaba["tmax"][SAB]
calor_sp = interior_sp["tmax"][QUI]
vento_rj = ponto_rj["raj"][QUI]
assert chuva_rs == semana["chuva_acumulada_top"][0][0] == 194.7
assert max(oeste_rs["chuva"][:7]) == oeste_rs["chuva"][QUI]
assert calor_sp == semana["calor_top"][0][0] and vento_rj == semana["rajada_top"][0][0]
assert (calor_mt, calor_sp, vento_rj) == (40.7, 41.4, 73.8)

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
temporal_dom, laranja_rs, onda = (avisos[x] for x in (56845, 56840, 56826))
for aviso, descricao, severidade, fim_aviso in [
    (temporal_dom, "Tempestade", "Perigo Potencial", f"{DIAS[DOM]} 23:59"),
    (laranja_rs, "Tempestade", "Perigo", f"{DIAS[SEX]} 23:59"),
    (onda, "Onda de Calor", "Grande Perigo", f"{DIAS[SEG]} 18:00"),
]:
    assert (aviso["descricao"], aviso["severidade"], aviso["fim"]) == (descricao, severidade, fim_aviso)
    assert not aviso["encerrado"]


def cidades(aviso):
    return len(set(aviso["geocodes"].split(",")))


n_dom, n_rs, n_calor = cidades(temporal_dom), cidades(laranja_rs), cidades(onda)
assert (n_dom, n_rs, n_calor) == (2266, 80, 2257)
assert len(temporal_dom["estados"].split(",")) == 9
assert temporal_dom["inicio"] == f"{DIAS[DOM]} 00:00" and laranja_rs["inicio"] == f"{DIAS[SEX]} 00:00"


def decimal(valor, casas=1):
    return f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


def mercator(lat):
    return math.asinh(math.tan(math.radians(lat)))


def imagem_aviso(boletim, inicio, final, cor, contorno):
    """Desenha somente a área do aviso oficial e preserva os furos."""
    poligono = json.loads(boletim["poligono"])
    assert poligono["type"] == "Polygon"
    exterior, *furos = poligono["coordinates"]
    oeste = min(lon for lon, _ in exterior) - .10
    leste = max(lon for lon, _ in exterior) + .10
    sul = min(lat for _, lat in exterior) - .10
    norte = max(lat for _, lat in exterior) + .10
    tamanho = 1000
    baixo, alto = mercator(sul), mercator(norte)

    def pixels(anel):
        return [((lon - oeste) / (leste - oeste) * (tamanho - 1),
                 (alto - mercator(lat)) / (alto - baixo) * (tamanho - 1))
                for lon, lat in anel]

    imagem = Image.new("RGBA", (tamanho, tamanho))
    desenho = ImageDraw.Draw(imagem)
    desenho.polygon(pixels(exterior), fill=cor, outline=contorno, width=4)
    for furo in furos:
        desenho.polygon(pixels(furo), fill=(0, 0, 0, 0))
    arquivo = AQUI / "pesquisa" / f'aviso-inmet-{boletim["id"]}.png'
    imagem.save(arquivo)
    return {"src": arquivo.as_uri(), "bbox": [oeste, sul, leste, norte],
            "ini": inicio, "fim": final, "fade": .25}


# Blue Marble é a base geográfica; as áreas vêm dos avisos oficiais e da previsão.
SAT = {"base": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [129, 150, 170]}
PANORAMA = (-54.0, -12.8, 3.15) if CANTO else (-54.0, -16.5, 3.15)
ABERTURA = (-50.0, -17.0, 4.4) if CANTO else (-50.0, -21.0, 4.7)
AVISO_CALOR = (-46.5, -6.0, 3.9) if CANTO else (-46.5, -10.7, 4.0)
troca_sp = em("f6", "interior") - .3
visoes = [
    (0, ABERTURA, 0),
    (ini("f3"), (-54.0, -27.6, 4.45), 0),
    (ini("f4"), (-55.3, -27.9, 4.45), 0),
    (ini("f5"), AVISO_CALOR, 0),
    (ini("f6"), (-56.1, -14.0, 4.4), 0),
    (troca_sp, (-49.5, -19.6, 4.45), 0),
    (ini("f7"), (-43.5, -21.2, 4.45), 0),
    (ini("f8"), PANORAMA, 0),
]


def quadro(t, visao, pitch):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": pitch, "bearing": 0}


camera = [quadro(*visoes[0])]
for (tempo_anterior, anterior, pitch_anterior), (troca, proxima, pitch) in zip(visoes, visoes[1:]):
    transicao = min(.36, (troca - tempo_anterior) / 4)
    camera.extend([quadro(troca - transicao, anterior, pitch_anterior), quadro(troca + transicao, proxima, pitch)])
camera.append(quadro(DUR, PANORAMA, 0))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

estados = []
for uf, medida, cor, inicio, final in [
    ("RS", "chuva_max", AZUL, ini("f4"), fim("f4")),
    ("MT", "tmax", VERM, ini("f6"), troca_sp),
    ("SP", "tmax", VERM, troca_sp, fim("f6")),
    ("RJ", "raj", AMAR, ini("f7"), fim("f7")),
]:
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    intensidade = (por_uf[uf][medida] - menor) / (maior - menor)
    estados.append({"id": f"{uf}-{medida}", "ini": inicio, "fim": final, "ufs": [uf],
                    "cor": cor, "alfa": round(.38 + .47 * intensidade, 3)})

colunas = [{
    "id": "chuva-acumulada-rs", "ini": ini("f4"), "fim": fim("f4"),
    "dados": [{"id": f"chuva-{i}", "p": q["p"], "v": acumulado(q),
               "cor": AMAR if q is oeste_rs else AZUL}
              for i, q in enumerate(G) if q["uf"] == "RS" and acumulado(q) >= 85],
    "escala": 600, "raio": 26000, "cor": AZUL, "varredura": 0, "brilho": 3.4,
}]


def pino(nome, ponto, inicio, final, sub="Ponto da previsão"):
    lon, lat = ponto
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": 28}


pinos = [
    pino("Oeste gaúcho", oeste_rs["p"], ini("f4") + .42, fim("f4"), "Maior acumulado da grade"),
    pino("Cuiabá", [-56.10, -15.60], ini("f6") + .42, troca_sp, "Capital"),
    pino("Interior paulista", interior_sp["p"], troca_sp + .42, fim("f6")),
    pino("Estado do Rio", ponto_rj["p"], ini("f7") + .42, fim("f7")),
]


def milhar(valor):
    return f"{valor:,}".replace(",", ".")


hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div class="t1" style="font-size:176px;color:{OURO}">{milhar(n_dom)}<span style="font:900 62px Inter"> CIDADES</span></div>
<div style="font:900 42px/1.08 Inter;margin-top:10px">ALERTA DE TEMPESTADE · DOMINGO 27/12</div>
<div style="font:800 30px/1.1 Inter;margin-top:12px;color:#ffe2c2">DO RIO GRANDE DO SUL A MINAS GERAIS · AVISO DO INMET</div>
<div style="font:400 66px/1.02 'Archivo Black';color:#ff6a5f;margin-top:18px">A SUA CIDADE ESTÁ<br>NO CAMINHO?</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1, final=None):
    instante = em(fid, decimal(valor, casas))
    return {
        "ini": max(ini(fid), round(instante - 1.1, 3)),
        "fim": final or fim(fid),
        "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas, "ini": round(instante - 1, 3),
                     "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


def texto(inicio, final, titulo, linha, detalhe="", borda=LARANJA):
    return {"ini": inicio, "fim": final, "k": titulo,
            "itens": [{"t": inicio, "txt": linha}], "l": detalhe, "borda": borda}


paineis = [
    {"ini": ini("f2"), "fim": fim("f2"), "k": "INMET · DOMINGO 27/12 · 9 ESTADOS",
     "itens": [{"t": em("f2", "50") - .2, "txt": "Chuva: até 50 mm no dia"},
               {"t": em("f2", "60") - .2, "txt": "Vento: até 60 km/h"},
               {"t": em("f2", "granizo") - .2, "txt": "Granizo"}],
     "l": "Aviso de tempestade · perigo potencial", "borda": OURO},
    painel("f3", "RS · SEXTA 25/12 · NATAL", n_rs, "CIDADES", "Aviso laranja de tempestade · vento até 100 km/h", LARANJA, 0),
    painel("f4", "OESTE GAÚCHO · PREVISTO 25 A 31/12", chuva_rs, "MM", "Chuva somada · quinta 31 é o dia mais chuvoso"),
    texto(ini("f5"), max(ini("f5"), round(em("f5", milhar(n_calor)) - 1.1, 3)), "INMET · ATÉ SEGUNDA 28/12",
          "Aviso vermelho", "Onda de calor · grande perigo", QUENTE),
    painel("f5", "INMET · ATÉ SEGUNDA 28/12", n_calor, "CIDADES", "Aviso vermelho · onda de calor", QUENTE, 0),
    painel("f6", "CUIABÁ · SÁBADO 26/12", calor_mt, "°C", "Máxima prevista", QUENTE, final=troca_sp),
    painel("f6", "INTERIOR DE SP · QUINTA 31/12", calor_sp, "°C", "Máxima prevista no ponto", QUENTE),
    painel("f7", "ESTADO DO RIO · QUINTA 31/12", vento_rj, "KM/H", "Rajada prevista no ponto", OURO),
    {"ini": ini("f8"), "fim": fim("f8"), "k": "SE PREPARE",
     "itens": [{"t": em("f8", "guarde"), "txt": "Guarde o que o vento leva"},
               {"t": em("f8", "atravesse"), "txt": "Evite vias alagadas"},
               {"t": em("f8", "beba"), "txt": "No calor, beba água"}], "borda": OURO},
    texto(ini("f9"), fim("f9"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

imagens = [
    {**imagem_aviso(temporal_dom, -2, fim("f2"), (255, 214, 10, 225), (255, 72, 48, 255)), "fade": 0},
    imagem_aviso(laranja_rs, ini("f3"), fim("f3"), (245, 113, 26, 204), (255, 211, 112, 255)),
    imagem_aviso(onda, ini("f5"), fim("f5"), (220, 34, 39, 192), (255, 123, 95, 255)),
]
cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f3"), "html": INMET},
    {"ini": ini("f4"), "fim": fim("f4"), "html": OM},
    {"ini": ini("f5"), "fim": fim("f5"), "html": INMET},
    {"ini": ini("f6"), "fim": fim("f7"), "html": OM},
    {"ini": ini("f8"), "fim": fim("f8"), "html": "<b>Defesa Civil</b> · orientações para temporais"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagadas": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "granizo": GELO, "vento": OURO, "vermelho": "#ff6659", "laranja": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"gaúcho", "gaúchas", "cuiabá", "paulista", "rio", "grande", "sul", "minas", "gerais", "inmet",
         "amanhã", "quinta", "sábado", "domingo", "segunda", "natal", "inemaclub"}
LUGAR = {n(lugar) for lugar in LUGAR}


NUM = re.compile(r"\d")
UNIDADES = {"milimetros", "quilometros", "graus"}
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (OURO if k in LUGAR or NUM.search(k) else None)
        proxima = t["palavras"][i + 1]["w"] if i + 1 < len(t["palavras"]) else ""
        quantidade = NUM.search(k) and n(proxima) in UNIDADES
        trecho = f"{w} {proxima}" if quantidade else w
        # Reserva espaço para a unidade junto ao número, mesmo na troca de bloco.
        largura = len(" ".join([x["w"] for x in bloco] + [trecho]))
        if bloco and (largura > 20 or (quantidade and len(bloco) == 2)):
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["t"], "palavras": bloco})
            bloco = []
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        if len(bloco) == 3 or (not quantidade and w[-1:] in ".?!,:") or i == len(t["palavras"]) - 1:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(a["fim"], b["ini"])


C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo": 640 if CANTO else 820, "padding_topo": 150,
 "duracao": DUR,"marca":"INEMA · CLIMA","selo":f"ALERTA · {SEM}","camera":camera,"sat":SAT,"imagens":imagens,"estados":estados,"colunas":colunas,"pinos":pinos,"hero":hero,"paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 25/12–31/12")
