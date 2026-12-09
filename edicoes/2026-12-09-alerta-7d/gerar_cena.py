#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 09/12/2026 para a janela 10/12–16/12.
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
DATA = "09/12/2026"
SEM = "10 A 16/12"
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
DIAS = [(date(2026, 12, 10) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"

QUI, SEX, SAB, DOM, SEG, TER, QUA = range(7)
pontos = {tuple(q["p"]): q for q in G}
oeste_rs = pontos[-55.5, -28.5]
centro_leste_rs = pontos[-52.5, -30.0]
interior_rj = pontos[-43.5, -22.5]
interior_pi = pontos[-42.0, -6.0]
serra_rs = pontos[-51.0, -28.5]
assert all(q["dias"][:7] == DIAS for q in (oeste_rs, centro_leste_rs, interior_rj, interior_pi, serra_rs))

acumulado = round(sum(oeste_rs["chuva"][:7]), 1)
assert acumulado == semana["chuva_acumulada_top"][0][0] == 171.6
assert oeste_rs["chuva"][SEX] == 60.3
assert centro_leste_rs["chuva"][DOM] == 88.8
assert interior_rj["chuva"][QUA] == 93.0
assert interior_pi["tmax"][SEG] == semana["calor_top"][0][0] == 41.3
assert serra_rs["tmin"][QUA] == semana["frio_top"][0][0] == 12.4

avisos = {int(a["id"]): a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
aviso_temporal, aviso_calor = avisos[56654], avisos[56663]
assert aviso_temporal["descricao"] == "Tempestade" and aviso_temporal["severidade"] == "Perigo"
assert aviso_temporal["inicio"] == f"{DIAS[QUI]} 00:00" and aviso_temporal["fim"] == f"{DIAS[QUI]} 23:59"
assert any("granizo" in risco.lower() and "alagamentos" in risco.lower() for risco in aviso_temporal["riscos"])
assert aviso_calor["descricao"] == "Onda de Calor" and aviso_calor["severidade"] == "Grande Perigo"
assert aviso_calor["inicio"] < DIAS[QUI] and aviso_calor["fim"] == f"{DIAS[SEG]} 23:59"
assert not aviso_temporal["encerrado"] and not aviso_calor["encerrado"]
total_temporal = len(set(filter(None, aviso_temporal["geocodes"].split(","))))
total_calor = len(set(filter(None, aviso_calor["geocodes"].split(","))))
assert (total_temporal, total_calor) == (1100, 147)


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

ABERTURA = (-55.6, -21.65, 4.58) if CANTO else (-55.6, -29.0, 4.85)
PANORAMA = (-54.0, -15.0, 3.35)
DOMINGO = em("f4", "domingo")
visoes = [
    (0, ABERTURA), (ini("f2"), (-51.0, -23.0, 4.15)),
    (ini("f3"), (-51.8, -31.0, 4.8)), (ini("f4"), (*oeste_rs["p"], 4.8)),
    (DOMINGO, (*centro_leste_rs["p"], 4.8)), (ini("f5"), (*interior_rj["p"], 5.0)),
    (ini("f6"), (-44.5, -13.7, 4.35)), (ini("f7"), (*interior_pi["p"], 4.8)),
    (ini("f8"), (*serra_rs["p"], 4.8)), (ini("f9"), PANORAMA),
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
LARANJA_MAPA = [247, 112, 21]
estados = []
for fid, uf, medida, cor in [
    ("f1", "RS", "chuva_max", VERM),
    ("f3", "RS", "raj", AMAR),
    ("f4", "RS", "chuva_max", AZUL),
    ("f5", "RJ", "chuva_max", AZUL),
    ("f7", "PI", "tmax", VERM),
    ("f8", "RS", "tmin", AZUL),
]:
    valor = por_uf[uf][medida]
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    intensidade = (valor - menor) / (maior - menor) if maior > menor else 1
    if medida == "tmin":
        intensidade = 1 - intensidade
    estados.append({"id": fid, "ini": -2 if fid == "f1" else ini(fid), "fim": fim(fid),
                    "ufs": [uf], "cor": cor, "alfa": round(.42 + .38 * intensidade, 3)})

colunas = []
for nome, uf, dia, minimo, inicio, final, cor in [
    ("acumulado", "RS", None, 70, -2, fim("f1"), LARANJA_MAPA),
    ("sexta", "RS", SEX, 20, ini("f4"), DOMINGO, AZUL),
    ("domingo", "RS", DOM, 20, DOMINGO, fim("f4"), AZUL),
    ("quarta", "RJ", QUA, 15, ini("f5"), fim("f5"), AZUL),
]:
    dados = []
    for i, q in enumerate(G):
        if q["uf"] != uf:
            continue
        volume = round(sum(q["chuva"][:7]), 1) if dia is None else q["chuva"][dia]
        if volume >= minimo:
            dados.append({"id": f"{nome}-{i}", "p": q["p"], "v": volume, "cor": cor})
    colunas.append({"id": nome, "ini": inicio, "fim": final, "dados": dados,
                    "escala": 1400, "raio": 20500, "cor": cor, "ordem": {}, "varredura": 0})


def pino(nome, ponto, inicio, final):
    lon, lat = ponto["p"]
    return {"nome": nome, "sub": "Ponto da previsão", "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": 58}


pinos = [
    pino("Oeste gaúcho", oeste_rs, -2, fim("f1")),
    {"nome": "Litoral sul e médio do RS", "sub": "Área do boletim",
     "lon": -51.6, "lat": -31.3, "ini": ini("f3") + .48, "fim": fim("f3"), "h": 58},
    pino("Oeste gaúcho", oeste_rs, ini("f4") + .48, DOMINGO),
    pino("Centro-leste gaúcho", centro_leste_rs, DOMINGO + .48, fim("f4")),
    pino("Interior do Rio de Janeiro", interior_rj, ini("f5") + .48, fim("f5")),
    pino("Interior do Piauí", interior_pi, ini("f7") + .48, fim("f7")),
    pino("Serra gaúcha", serra_rs, ini("f8") + .48, fim("f8")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#c12120;color:#fff;font-size:35px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 68px/1 'Archivo Black';margin-bottom:14px">{DATA}<span style="font:900 24px/1 Inter;color:{OURO};margin-left:24px">OPEN-METEO</span></div>
<div class="t1" style="font-size:177px;color:{OURO}"><span style="font:900 45px/1 Inter;margin-right:19px">ATÉ</span>{decimal(acumulado)}<span style="font:900 60px/1 Inter;margin-left:16px">MM</span></div>
<div style="font:900 54px/1.08 Inter;margin-top:12px">NO OESTE DO RS</div>
<div style="font:900 35px/1.1 Inter;margin-top:9px">CHUVA PREVISTA · {SEM}</div>
<div style="font:400 91px/1 'Archivo Black';color:#ff6659;margin-top:16px">SE PREPARE</div>""",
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
    painel("f2", "INMET · TEMPESTADE · QUI 10/12", total_temporal, "",
           "Municípios em alerta laranja · PR, SP, MG, MS, RJ e SC", LARANJA, casas=0),
    painel("f3", "LITORAL SUL E MÉDIO DO RS · QUI 10/12", 80, "KM/H",
           "Rajadas podem superar essa marca", OURO, casas=0),
    painel("f4", "OESTE GAÚCHO · SEX 11/12", oeste_rs["chuva"][SEX], "MM",
           "Chuva prevista no ponto", final=DOMINGO),
    painel("f4", "CENTRO-LESTE GAÚCHO · DOM 13/12", centro_leste_rs["chuva"][DOM], "MM",
           "Chuva prevista no ponto", entrada=DOMINGO),
    painel("f5", "INTERIOR DO RJ · QUA 16/12", interior_rj["chuva"][QUA], "MM",
           "Chuva prevista no ponto · pode mudar", casas=0),
    painel("f6", "INMET · ONDA DE CALOR · ATÉ SEG 14/12", total_calor, "",
           "Municípios em aviso vermelho · BA, GO, MG, PI e TO", "#ff6659", casas=0),
    painel("f7", "INTERIOR DO PIAUÍ · SEG 14/12", interior_pi["tmax"][SEG], "°C",
           "Máxima prevista no ponto", "#ff6659"),
    painel("f8", "SERRA GAÚCHA · QUA 16/12", serra_rs["tmin"][QUA], "°C",
           "Mínima prevista no ponto"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "ALAGAMENTO E VENTO",
     "itens": [{"t": em("f9", "caminho"), "txt": "Mude a rota se a rua alagar"},
               {"t": em("f9", "árvores"), "txt": "Com vento forte, evite árvores"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": ini("f10"), "txt": "Como está o clima na sua cidade?"}]},
]

cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f1"), "html": f"{OM} · ponto da grade"},
    {"ini": ini("f2"), "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": fim("f3"), "html": f"<b>Defesa Civil RS</b> · boletim de {DATA}"},
    {"ini": ini("f4"), "fim": fim("f5"), "html": OM},
    {"ini": ini("f6"), "fim": fim("f6"), "html": INMET},
    {"ini": ini("f7"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil e INMET</b> · orientações de segurança"},
]
imagens = [
    imagem_aviso(aviso_temporal, ini("f2"), fim("f2"), (250, 103, 13, 222), (255, 202, 111, 255)),
    imagem_aviso(aviso_calor, ini("f6"), fim("f6"), (233, 50, 48, 222), (255, 171, 156, 255)),
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "alagada": "#5ec8ff", "rajadas": "#facc15", "atingir": "#facc15",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "dispara": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f",
         "prepare": "#ff2a1f", "pior": "#ff2a1f", "comenta": "#facc15", "arvores": "#5ec8ff", "encosta": "#ff8c1a", "rio": "#5ec8ff"}
LUGAR = {"gaucho", "gaucha", "parana", "catarinense", "amapa", "piaui", "inmet",
         "sexta", "domingo", "segunda", "quarta", "quinta", "amanha", "inemaclub"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 10/12–16/12")
