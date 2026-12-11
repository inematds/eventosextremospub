#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 11/12/2026 para a janela 12/12–18/12.
Com --canto, usa os tempos da fala em avatar/tempos.json e o layout canto."""
import base64
import difflib
import io
import json
import math
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
DATA = "11/12/2026"
SEM = "12 A 18/12"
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


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
chega = lambda fid, palavra: round(em(fid, palavra) - 1.0, 3)  # contador chega ao número quando a palavra é dita (Lesson 13/10)
DUR = round(fim(T[-1]["id"]) + 1.6, 2)
AMAR, AZUL, VERM = [250, 204, 21], [60, 150, 255], [255, 64, 45]
GELO, OURO = "#5ec8ff", "#facc15"

R = json.loads((AQUI / "om/prev15_resumo.json").read_text())
G = json.loads((AQUI / "om/prev15_grade.json").read_text())["pts"]
semana = R["grade"]["semana"]
por_uf = semana["por_uf"]
DIAS = [(date(2026, 12, 12) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"

SAB, DOM, SEG, TER, _, QUI = range(6)
pontos = {tuple(q["p"]): q for q in G}
noroeste_rs = pontos[-54.0, -28.5]
leste_ap = pontos[-51.0, 3.0]
interior_pi = pontos[-42.0, -6.0]
serra_rs = pontos[-51.0, -28.5]
assert all(q["dias"][:7] == DIAS for q in (noroeste_rs, leste_ap, interior_pi, serra_rs))

acumulado = round(sum(noroeste_rs["chuva"][:7]), 1)
rajada = noroeste_rs["raj"][DOM]
chuva_ap = leste_ap["chuva"][TER]
calor = interior_pi["tmax"][QUI]
frio = serra_rs["tmin"][QUI]
assert acumulado == semana["chuva_acumulada_top"][0][0] == 188.5
assert noroeste_rs["chuva"][DOM] == max(noroeste_rs["chuva"][:7])
assert rajada == semana["rajada_top"][0][0] == 76.3
assert chuva_ap == max(leste_ap["chuva"][:7]) == 34.8
assert calor == semana["calor_top"][0][0] == 41.3
assert frio == semana["frio_top"][0][0] == 14.0

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
aviso_sab, aviso_dom, aviso_calor = (avisos[id_aviso] for id_aviso in (56675, 56671, 56663))


def municipios_temporal(aviso, dia):
    assert aviso["descricao"] == "Tempestade" and aviso["severidade"] == "Perigo"
    assert aviso["inicio"].split()[0] == DIAS[dia] and aviso["fim"] == f"{DIAS[dia]} 23:59"
    assert not aviso["encerrado"] and any("granizo" in risco.lower() for risco in aviso["riscos"])
    return len(set(filter(None, aviso["geocodes"].split(","))))


total_sab = municipios_temporal(aviso_sab, SAB)
total_dom = municipios_temporal(aviso_dom, DOM)
assert (total_sab, total_dom) == (1094, 769)
assert aviso_calor["descricao"] == "Onda de Calor" and aviso_calor["severidade"] == "Grande Perigo"
assert aviso_calor["inicio"] < DIAS[SAB] and aviso_calor["fim"] == f"{DIAS[SEG]} 23:59"
assert not aviso_calor["encerrado"]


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


# A base transparente preserva o polígono oficial sobre o mapa, sem satélite observado.
base_png = io.BytesIO()
Image.new("RGBA", (2, 2)).save(base_png, format="PNG")
SAT = {"base": "data:image/png;base64," + base64.b64encode(base_png.getvalue()).decode(),
       "bbox": [-82, -40, -28, 13]}

ABERTURA = (-52.1, -17.4, 4.35) if CANTO else (-52.1, -26.4, 4.45)
PANORAMA = (-54.0, -15.0, 3.35)
REGIAO_IJUI = (-54.1, -28.1, 4.75)
visoes = [
    (0, ABERTURA),
    (ini("f2"), REGIAO_IJUI),
    (ini("f3"), (-53.6, -28.2, 4.95)),
    (ini("f4"), (-53.2, -25.8, 4.45)),
    (ini("f5"), (-51.2, 2.9, 4.55)),
    (ini("f6"), (-44.7, -13.8, 4.05)),
    (ini("f7"), (-42.4, -6.25, 4.65)),
    (ini("f8"), (-51.25, -28.55, 4.75)),
    (ini("f9"), PANORAMA),
]


def quadro(t, visao):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 19, "bearing": 0}


camera = [quadro(0, ABERTURA)]
for (_, anterior), (troca, proxima) in zip(visoes, visoes[1:]):
    camera.extend([quadro(troca - .22, anterior), quadro(troca + .48, proxima)])
camera.append(quadro(DUR, PANORAMA))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

LARANJA = "#ff8c41"
estados = []
for fid, uf, medida, cor, inicio, final in [
    ("f2", "RS", "chuva_max", AZUL, ini("f2"), fim("f2")),
    ("f3", "RS", "raj", AMAR, ini("f3"), fim("f3")),
    ("f5", "AP", "chuva_max", AZUL, ini("f5"), fim("f5")),
    ("f7", "PI", "tmax", VERM, ini("f7"), fim("f7")),
    ("f8", "RS", "tmin", AZUL, ini("f8"), fim("f8")),
]:
    valor = por_uf[uf][medida]
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    intensidade = (valor - menor) / (maior - menor) if maior > menor else 1
    if medida == "tmin":
        intensidade = 1 - intensidade
    estados.append({"id": fid, "ini": inicio, "fim": final, "ufs": [uf],
                    "cor": cor, "alfa": round(.42 + .38 * intensidade, 3)})

colunas = []
for nome, uf, dia, minimo, inicio, final, cor in [
    ("acumulado", "RS", None, 35, ini("f2"), fim("f2"), AZUL),
    ("terca-ap", "AP", TER, 12, ini("f5"), fim("f5"), AZUL),
]:
    dados = []
    for i, q in enumerate(G):
        if q["uf"] != uf:
            continue
        volume = round(sum(q["chuva"][:7]), 1) if dia is None else q["chuva"][dia]
        if volume >= minimo:
            tom = AMAR if q is noroeste_rs or q is leste_ap else cor
            dados.append({"id": f"{nome}-{i}", "p": q["p"], "v": volume, "cor": tom})
    colunas.append({"id": nome, "ini": inicio, "fim": final, "dados": dados,
                    "escala": 1450, "raio": 23000, "cor": cor, "ordem": {}, "varredura": 0})


def pino(nome, ponto, inicio, final):
    lon, lat = ponto["p"]
    return {"nome": nome, "sub": "Ponto da previsão", "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": 58}


pinos = [
    pino("Região de Ijuí", noroeste_rs, ini("f2") + .32, fim("f3")),
    pino("Leste do Amapá", leste_ap, ini("f5") + .42, fim("f5")),
    pino("Interior do Piauí", interior_pi, ini("f7") + .40, fim("f7")),
    pino("Serra gaúcha", serra_rs, ini("f8") + .40, fim("f8")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#c12120;color:#fff;font-size:35px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 65px/1 'Archivo Black';margin-bottom:10px">{DATA}<span style="font:900 28px/1 Inter;color:{OURO};margin-left:26px">INMET</span></div>
<div class="t1" style="font-size:179px;color:{OURO}">{decimal(total_sab, 0)}</div>
<div style="font:900 52px/1.08 Inter;margin-top:8px">MUNICÍPIOS DO CENTRO-SUL</div>
<div style="font:900 33px/1.1 Inter;margin-top:10px;color:#ffbc74">AVISO LARANJA DE TEMPESTADE · SÁB 12/12</div>
<div style="font:400 88px/1 'Archivo Black';color:#ff6659;margin-top:16px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1, entrada=None, final=None):
    inicio_contador = chega(fid, decimal(valor, casas))
    if entrada is None:
        entrada = max(ini(fid), inicio_contador)
    return {
        "ini": entrada, "fim": fim(fid) if final is None else final, "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas, "ini": inicio_contador,
                     "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


paineis = [
    painel("f2", "NOROESTE DO RS · 12 A 18/12", acumulado, "MM",
           "Acumulado previsto no ponto · pico no domingo"),
    painel("f3", "NOROESTE DO RS · DOM 13/12", rajada, "KM/H",
           "Rajada máxima prevista no ponto", OURO),
    painel("f4", "INMET · TEMPESTADE · DOM 13/12", total_dom, "",
           "Municípios em aviso laranja · MS, PR, RS e SC", LARANJA, casas=0),
    painel("f5", "LESTE DO AMAPÁ · TER 15/12", chuva_ap, "MM",
           "Chuva prevista no ponto"),
    {"ini": ini("f6"), "fim": fim("f6"), "k": "INMET · ATÉ SEG 14/12",
     "itens": [{"t": em("f6", "vermelho"), "txt": "Aviso vermelho de onda de calor"}],
     "l": "Áreas de BA, GO, MG, PI e TO", "borda": "#ff6659"},
    painel("f7", "INTERIOR DO PIAUÍ · QUI 17/12", calor, "°C",
           "Máxima prevista no ponto", "#ff6659"),
    painel("f8", "SERRA GAÚCHA · QUI 17/12", frio, "°C",
           "Mínima prevista no ponto", casas=0),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "ALAGAMENTO E VENTO",
     "itens": [{"t": em("f9", "alagadas"), "txt": "Evite ruas alagadas"},
               {"t": em("f9", "árvores"), "txt": "Busque abrigo longe de árvores"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": ini("f10"), "txt": "Como está o clima na sua cidade?"}]},
]

cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f1"), "html": f"{INMET} · MS, PR, RS, SC e SP"},
    {"ini": ini("f2"), "fim": fim("f3"), "html": OM},
    {"ini": ini("f4"), "fim": fim("f4"), "html": INMET},
    {"ini": ini("f5"), "fim": fim("f5"), "html": OM},
    {"ini": ini("f6"), "fim": fim("f6"), "html": INMET},
    {"ini": ini("f7"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil RS</b> · orientações de segurança"},
]
imagens = [
    imagem_aviso(aviso_sab, -2, fim("f1"), (239, 98, 13, 245), (255, 198, 99, 255)),
    imagem_aviso(aviso_dom, ini("f4"), fim("f4"), (250, 103, 13, 222), (255, 202, 111, 255)),
    imagem_aviso(aviso_calor, ini("f6"), fim("f6"), (233, 50, 48, 222), (255, 171, 156, 255)),
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "alagada": "#5ec8ff", "rajadas": "#facc15", "atingir": "#facc15",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "dispara": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f",
         "prepare": "#ff2a1f", "pior": "#ff2a1f", "comenta": "#facc15", "arvores": "#5ec8ff", "encosta": "#ff8c1a", "rio": "#5ec8ff"}
LUGAR = {"gaucho", "gaucha", "parana", "catarinense", "amapa", "piaui", "inmet",
         "sexta", "sabado", "domingo", "segunda", "terca", "quinta", "amanha", "inemaclub"}
NUM = re.compile(r"\d")
UNIDADES = {"mm", "kmh", "c"}
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or ("#facc15" if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        proxima = t["palavras"][i + 1]["w"] if i + 1 < len(t["palavras"]) else ""
        quantidade = NUM.search(k) and n(proxima) in UNIDADES
        trecho = f"{w} {proxima}" if quantidade else w
        # Reserva espaço para a unidade junto ao número, mesmo na troca de bloco.
        largura = len(" ".join([x["w"] for x in bloco] + [trecho]))
        if bloco and (largura > 20 or (quantidade and len(bloco) == 2)):
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["t"], "palavras": bloco})
            bloco = []
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(a["fim"], b["ini"])


C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo": 640 if CANTO else 820, "padding_topo": 540,
 "duracao": DUR,"marca":"INEMA · CLIMA","selo":f"ALERTA · {SEM}","camera":camera,"sat":SAT,"imagens":imagens,"estados":estados,"colunas":colunas,"pinos":pinos,"hero":hero,"paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 12/12–18/12")
