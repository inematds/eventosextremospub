#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 05/12/2026 para a janela 06/12–12/12.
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
DATA = "05/12/2026"
SEM = "06 A 12/12"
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
DIAS = [(date(2026, 12, 6) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"

DOM, SEG, QUA, SAB = 0, 1, 3, 6
pontos = {tuple(q["p"]): q for q in G}
capitais = {q["cap"]: q for q in json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]}
parana = pontos[-54.0, -25.5]
minas = pontos[-46.5, -22.5]
ms = pontos[-52.5, -21.0]
rio = pontos[-43.5, -22.5]
bahia = pontos[-42.0, -10.5]
manaus = {**capitais["Manaus"], "p": [-60.02, -3.12]}
curitiba = {**capitais["Curitiba"], "p": [-49.27, -25.43]}
assert all(q["dias"][:7] == DIAS for q in (parana, minas, ms, rio, bahia, manaus, curitiba))


def acumulado(q):
    return round(sum(q["chuva"][:7]), 1)


def decimal(valor, casas=1):
    return f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


assert parana["uf"] == "PR" and acumulado(parana) == semana["chuva_acumulada_top"][0][0] == 162.8
assert parana["chuva"][SAB] == max(parana["chuva"][:7]) == 63.8
assert minas["uf"] == "MG" and acumulado(minas) == 151.6 and minas["chuva"][DOM] == max(minas["chuva"][:7])
assert ms["uf"] == "MS" and ms["chuva"][DOM] == max(q["chuva"][DOM] for q in G if q["uf"] == "MS") == 38.2
assert acumulado(manaus) == 89.3 and manaus["chuva"][DOM] == max(manaus["chuva"][:7])
assert rio["uf"] == "RJ" and rio["raj"][SEG] == semana["rajada_top"][0][0] == 74.5
assert bahia["uf"] == "BA" and bahia["tmax"][QUA] == semana["calor_top"][0][0] == 40.5
assert curitiba["tmin"][DOM] == min(curitiba["tmin"][:7]) == 14.1

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]
aviso_dom = next(a for a in avisos if int(a["id"]) == 56603)
assert aviso_dom["descricao"] == "Tempestade" and aviso_dom["severidade"] == "Perigo" and not aviso_dom["encerrado"]
assert aviso_dom["inicio"] == f"{DIAS[DOM]} 00:01" and aviso_dom["fim"] == f"{DIAS[DOM]} 23:59"
total_dom = len(set(aviso_dom["geocodes"].split(",")))
assert total_dom == 1256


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

ABERTURA = (-52.7, -16.8, 4.9) if CANTO else (-52.7, -28.4, 4.9)
PANORAMA = (-54, -16, 3.45)
visoes = [
    ABERTURA, (-49.5, -24.2, 4.55), (*minas["p"], 5.05),
    (*ms["p"], 4.85), (*manaus["p"], 4.85), (*rio["p"], 5.15),
    (*bahia["p"], 4.9), (*curitiba["p"], 5.0), PANORAMA, PANORAMA, PANORAMA,
]


def quadro(t, visao):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 19, "bearing": 0}


camera = [quadro(0, visoes[0])]
for i, (anterior, proxima) in enumerate(zip(visoes, visoes[1:]), start=2):
    if anterior != proxima:
        entrada = ini(f"f{i}")
        camera.extend([quadro(entrada - .20, anterior), quadro(entrada + .50, proxima)])
camera.append(quadro(DUR, visoes[-1]))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

LARANJA = "#ff8c41"
LARANJA_MAPA = [247, 112, 21]
estados = []
for fid, ponto, medida, cor in [
    ("f1", parana, "chuva_max", LARANJA_MAPA),
    ("f3", minas, "chuva_max", AZUL),
    ("f4", ms, "chuva_max", AZUL),
    ("f5", manaus, "chuva_max", AZUL),
    ("f6", rio, "raj", AMAR),
    ("f7", bahia, "tmax", VERM),
    ("f8", curitiba, "tmin", AZUL),
]:
    uf = ponto["uf"]
    valor = por_uf[uf][medida]
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    intensidade = (valor - menor) / (maior - menor) if maior > menor else 1
    if medida == "tmin":
        intensidade = 1 - intensidade
    estados.append({"id": fid, "ini": -2 if fid == "f1" else ini(fid), "fim": fim(fid),
                    "ufs": [uf], "cor": cor, "alfa": round(.53 + .35 * intensidade, 3)})

colunas = []
for fid, uf, medida, minimo, escala, cor in [
    ("f1", "PR", acumulado, 65, 1100, LARANJA_MAPA),
    ("f3", "MG", acumulado, 50, 740, AZUL),
    ("f4", "MS", lambda q: q["chuva"][DOM], 12, 1600, AZUL),
    ("f5", "AM", acumulado, 50, 740, AZUL),
]:
    dados = [
        {"id": f"{fid}-{i}", "p": q["p"], "v": medida(q), "cor": cor}
        for i, q in enumerate(G) if q["uf"] == uf and medida(q) >= minimo
    ]
    colunas.append({
        "id": fid, "ini": -2 if fid == "f1" else ini(fid), "fim": fim(fid), "dados": dados,
        "escala": escala, "raio": 24000, "cor": cor, "ordem": {}, "varredura": 0,
    })


def pino(fid, nome, ponto, sub="Ponto da previsão"):
    lon, lat = ponto["p"]
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat,
            "ini": -2 if fid == "f1" else ini(fid) + .55, "fim": fim(fid), "h": 58}


pinos = [
    pino("f1", "Oeste do Paraná", parana),
    pino("f3", "Sul de Minas", minas),
    pino("f4", "Leste de Mato Grosso do Sul", ms),
    pino("f5", "Manaus · AM", manaus, "Previsão na capital"),
    pino("f6", "Interior do Rio de Janeiro", rio),
    pino("f7", "Interior da Bahia", bahia),
    pino("f8", "Curitiba · PR", curitiba, "Previsão na capital"),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#c12120;color:#fff;font-size:35px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 68px/1 'Archivo Black';margin-bottom:22px">{DATA}<span style="font:900 24px/1 Inter;color:#facc15;margin-left:24px">OPEN-METEO</span></div>
<div style="font:900 37px/1 Inter;color:{OURO};margin-bottom:6px">ATÉ</div>
<div class="t1" style="font-size:173px;color:{OURO}">{decimal(acumulado(parana))}<span style="font:900 62px/1 Inter;margin-left:16px">MM</span></div>
<div style="font:900 47px/1.08 Inter;margin-top:15px">NO OESTE DO PARANÁ</div>
<div style="font:900 35px/1.1 Inter;margin-top:8px">PREVISTOS ATÉ SÁBADO · 12/12</div>
<div style="font:400 84px/1 'Archivo Black';color:#ff6659;margin-top:17px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1):
    inicio_contador = chega(fid, decimal(valor, casas))
    return {
        "ini": max(ini(fid), inicio_contador), "fim": fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas,
                     "ini": inicio_contador, "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


paineis = [
    painel("f2", "INMET · DOM 06/12", total_dom, "",
           "Municípios em alerta laranja de tempestade", LARANJA, casas=0),
    painel("f3", f"SUL DE MINAS · {SEM}", acumulado(minas), "MM",
           "Acumulado previsto · pico dom 06/12"),
    painel("f4", "LESTE DE MS · DOM 06/12", ms["chuva"][DOM], "MM",
           "Chuva prevista no ponto"),
    painel("f5", f"MANAUS · {SEM}", acumulado(manaus), "MM",
           "Acumulado previsto · pico dom 06/12"),
    painel("f6", "INTERIOR DO RJ · SEG 07/12", rio["raj"][SEG], "KM/H",
           "Rajada prevista no ponto", OURO),
    painel("f7", "INTERIOR DA BA · QUA 09/12", bahia["tmax"][QUA], "°C",
           "Máxima prevista no ponto", "#ff6659"),
    painel("f8", "CURITIBA · DOM 06/12", curitiba["tmin"][DOM], "°C",
           "Mínima prevista na capital"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "RUA ALAGADA",
     "itens": [{"t": em("f9", "caminho"), "txt": "Mude de caminho"},
               {"t": em("f9", "atravesse"), "txt": "Evite atravessar"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": ini("f10"), "txt": "De que cidade você é?"},
               {"t": em("f10", "tempo"), "txt": "Como está o tempo aí?"}]},
]

cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f1"), "html": f"{OM} · ponto da grade"},
    {"ini": ini("f2"), "fim": fim("f2"), "html": f"<b>INMET</b> · aviso consultado em {DATA}"},
    {"ini": ini("f3"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil Nacional</b> · orientação para alagamentos"},
]
imagens = [imagem_aviso(aviso_dom, ini("f2"), fim("f2"), (250, 103, 13, 222), (255, 202, 111, 255))]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "alagada": "#5ec8ff", "rajadas": "#facc15", "atingir": "#facc15",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "dispara": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f",
         "prepare": "#ff2a1f", "pior": "#ff2a1f", "comenta": "#facc15", "arvores": "#5ec8ff", "encosta": "#ff8c1a", "rio": "#5ec8ff"}
LUGAR = {"minas", "centrosul", "inmet", "domingo", "sabado", "segunda", "quarta",
         "parana", "manaus", "curitiba", "fluminense", "bahia", "inemaclub"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or ("#facc15" if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        # Texto largo não cabe só pelo limite de três palavras (ex.: CTA).
        if bloco and len(" ".join(x["w"] for x in bloco) + " " + w) > 20:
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 06/12–12/12")
