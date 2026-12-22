#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 22/12/2026 para a janela 23/12–29/12.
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
DATA = "22/12/2026"
SEM = "23 A 29/12"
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
DIAS = [(date(2026, 12, 23) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
QUA, QUI, SEX, SAB, DOM, SEG, TER = range(7)

pontos = {tuple(q["p"]): q for q in G}
oeste_rs = pontos[-57.0, -30.0]
leste_mt = pontos[-51.0, -13.5]
capitais = {q["cap"]: q for q in json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]}
rio_branco, cuiaba, curitiba = (capitais[nome] for nome in ("Rio Branco", "Cuiabá", "Curitiba"))
assert all(q["dias"][:7] == DIAS for q in (oeste_rs, leste_mt, rio_branco, cuiaba, curitiba))


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_rs = acumulado(oeste_rs)
pico_rs = oeste_rs["chuva"][SAB]
chuva_ac = rio_branco["chuva"][DOM]
calor = cuiaba["tmax"][SAB]
vento = leste_mt["raj"][DOM]
frio = curitiba["tmin"][SEG]
assert chuva_rs == semana["chuva_acumulada_top"][0][0] == 112
assert pico_rs == max(oeste_rs["chuva"][:7]) == 72
assert chuva_ac == 33.5 and calor == 41.2 and vento == 72 and frio == 17.5

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
laranja = avisos[56808]
assert laranja["descricao"] == "Tempestade" and laranja["severidade"] == "Perigo"
assert laranja["inicio"] == f"{DIAS[QUA]} 00:00" and laranja["fim"] == f"{DIAS[QUA]} 23:59"
assert not laranja["encerrado"]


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


# Blue Marble é a base geográfica; as cores e colunas vêm da previsão.
SAT = {"base": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [129, 150, 170]}
PANORAMA = (-54.0, -12.8, 3.15) if CANTO else (-54.0, -16.5, 3.15)
ABERTURA = (-55.4, -23.9 if CANTO else -28.7, 4.45)
VISAO_AC = (-67.8, -9.7, 4.45)
visoes = [
    (0, ABERTURA, 0),
    (ini("f2"), (-53.0, -27.2, 4.15), 0),
    (ini("f3"), (-55.7, -29.0, 4.45), 16),
    (ini("f4"), VISAO_AC, 10),
    (ini("f5"), (-56.2, -15.3, 4.45), 12),
    (ini("f6"), (-51.2, -13.3, 4.45), 10),
    (ini("f7"), (-49.5, -25.2, 4.4), 10),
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
for nome, ufs, medida, cor, inicio, final in [
    ("abertura-rs", ["RS"], "chuva_max", VERM, -2, fim("f1")),
    ("chuva-rs", ["RS"], "chuva_max", AZUL, ini("f3"), fim("f3")),
    ("chuva-ac", ["AC"], "chuva_max", AZUL, ini("f4"), fim("f4")),
    ("calor-mt", ["MT"], "tmax", VERM, ini("f5"), fim("f5")),
    ("vento-mt", ["MT"], "raj", AMAR, ini("f6"), fim("f6")),
    ("min-pr", ["PR"], "tmin", AZUL, ini("f7"), fim("f7")),
]:
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    for uf in ufs:
        intensidade = (por_uf[uf][medida] - menor) / (maior - menor)
        if medida == "tmin":
            intensidade = 1 - intensidade
        estados.append({"id": f"{nome}-{uf}", "ini": inicio, "fim": final, "ufs": [uf],
                        "cor": cor, "alfa": round(.36 + .44 * intensidade, 3)})

colunas = []
for nome, uf, alvo, dia, minimo, inicio, final, escala in [
    ("sabado-rs", "RS", oeste_rs, SAB, 14, -2, fim("f1"), 850),
    ("semana-rs", "RS", oeste_rs, None, 60, ini("f3"), fim("f3"), 850),
]:
    dados = []
    for i, q in enumerate(G):
        if q["uf"] != uf:
            continue
        volume = acumulado(q) if dia is None else q["chuva"][dia]
        if volume >= minimo:
            dados.append({"id": f"{nome}-{i}", "p": q["p"], "v": volume,
                          "cor": AMAR if q is alvo else AZUL})
    colunas.append({"id": nome, "ini": inicio, "fim": final, "dados": dados,
                    "escala": escala, "raio": 23000, "cor": AZUL,
                    "varredura": 0, "brilho": 3.4})


def pino(nome, ponto, inicio, final):
    lon, lat = ponto["p"]
    return {"nome": nome, "sub": "Ponto da previsão", "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": 28}


pinos = [
    pino("Oeste gaúcho", oeste_rs, -2, fim("f1")),
    pino("Oeste gaúcho", oeste_rs, ini("f3") + .42, fim("f3")),
    pino("Rio Branco", {"p": [-67.81, -9.97]}, ini("f4") + .42, fim("f4")),
    pino("Cuiabá", {"p": [-56.10, -15.60]}, ini("f5") + .42, fim("f5")),
    pino("Leste de Mato Grosso", leste_mt, ini("f6") + .42, fim("f6")),
    pino("Curitiba", {"p": [-49.27, -25.43]}, ini("f7") + .42, fim("f7")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div class="t1" style="font-size:173px;color:{OURO}"><span style="font:900 56px Inter">ATÉ</span> {decimal(pico_rs, 0)}<span style="font:900 66px Inter"> MM</span></div>
<div style="font:900 52px/1.08 Inter;margin-top:10px">OESTE GAÚCHO · SÁBADO</div>
<div style="font:800 30px/1.1 Inter;margin-top:12px;color:#ffe2c2">CHUVA PREVISTA · 26/12</div>
<div style="font:400 86px/1 'Archivo Black';color:#ff6a5f;margin-top:18px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1):
    instante = em(fid, decimal(valor, casas))
    return {
        "ini": max(ini(fid), round(instante - 1.1, 3)),
        "fim": fim(fid),
        "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas, "ini": round(instante - 1, 3),
                     "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


def texto(inicio, final, titulo, linha, detalhe="", borda=LARANJA):
    return {"ini": inicio, "fim": final, "k": titulo,
            "itens": [{"t": inicio, "txt": linha}], "l": detalhe, "borda": borda}


paineis = [
    texto(ini("f2"), fim("f2"), "INMET · QUA 23/12", "Aviso laranja",
          "Tempestade e granizo em áreas de RS, SC e PR"),
    painel("f3", "OESTE GAÚCHO · 23 A 29/12", chuva_rs, "MM",
           "Acumulado previsto no ponto", casas=0),
    painel("f4", "RIO BRANCO · DOM 27/12", chuva_ac, "MM", "Chuva prevista no domingo"),
    painel("f5", "CUIABÁ · SÁB 26/12", calor, "°C", "Máxima prevista no sábado", QUENTE),
    painel("f6", "LESTE DE MT · DOM 27/12", vento, "KM/H",
           "Rajada prevista no ponto", OURO, casas=0),
    painel("f7", "CURITIBA · SEG 28/12", frio, "°C", "Mínima prevista na segunda"),
    {"ini": ini("f8"), "fim": fim("f8"), "k": "ANTES DE PEGAR A ESTRADA",
     "itens": [{"t": em("f8", "Confira"), "txt": "Confira os avisos"},
               {"t": em("f8", "atravesse"), "txt": "Evite vias alagadas"}], "borda": OURO},
    texto(ini("f9"), fim("f9"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

imagens = [imagem_aviso(laranja, ini("f2"), fim("f2"),
                        (245, 113, 26, 204), (255, 211, 112, 255))]
cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f1"), "html": OM},
    {"ini": ini("f2"), "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": fim("f7"), "html": OM},
    {"ini": ini("f8"), "fim": fim("f8"), "html": "<b>Defesa Civil</b> · orientações para alagamentos"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagadas": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"gaúcho", "acre", "cuiabá", "curitiba", "inmet",
         "amanhã", "terça", "quarta", "sábado", "domingo", "segunda", "natal", "inemaclub"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 23/12–29/12")
