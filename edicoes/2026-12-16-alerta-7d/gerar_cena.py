#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 16/12/2026 para a janela 17/12–23/12.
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
DATA = "16/12/2026"
SEM = "17 A 23/12"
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
DIAS = [(date(2026, 12, 17) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
QUI, SEX, SAB, DOM, SEG, TER, QUA = range(7)

pontos = {tuple(q["p"]): q for q in G}
oeste_rs = pontos[-57.0, -30.0]
interior_ba = pontos[-42.0, -10.5]
interior_ce = pontos[-39.0, -6.0]
oeste_sc = pontos[-52.5, -27.0]
capitais = json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]
manaus = next(q for q in capitais if q["cap"] == "Manaus")
assert all(q["dias"][:7] == DIAS for q in (oeste_rs, manaus, interior_ba, interior_ce, oeste_sc))


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_rs, chuva_manaus = acumulado(oeste_rs), acumulado(manaus)
pico_rs = oeste_rs["chuva"][QUA]
calor = interior_ba["tmax"][QUI]
vento = interior_ce["raj"][QUI]
frio = oeste_sc["tmin"][QUI]
assert chuva_rs == semana["chuva_acumulada_top"][0][0] == 143.7
assert pico_rs == max(oeste_rs["chuva"][:7]) == 52.8
assert oeste_rs["chuva"][QUI] == 0 and oeste_rs["chuva"][SEX] > 0
assert chuva_manaus == 92.6 and manaus["chuva"][TER] == max(manaus["chuva"][:7])
assert calor == semana["calor_top"][0][0] == 41.1
assert vento == semana["rajada_top"][0][0] == 68.8
assert frio == semana["frio_top"][0][0] == 13.3

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
chuvas_sudeste = avisos[56731]
tempestades = [(avisos[56734], SEX, "SEX 18/12"), (avisos[56721], SAB, "SÁB 19/12")]
aviso_calor = avisos[56732]
assert chuvas_sudeste["descricao"] == "Chuvas Intensas" and chuvas_sudeste["severidade"] == "Perigo"
assert {"Minas Gerais", "Espírito Santo", "Rio de Janeiro"} == set(chuvas_sudeste["estados"].split(","))
assert chuvas_sudeste["inicio"].startswith(DIAS[QUI]) and chuvas_sudeste["fim"] == f"{DIAS[QUI]} 23:59"
assert not chuvas_sudeste["encerrado"]
for aviso, dia, _ in tempestades:
    assert aviso["descricao"] == "Tempestade" and aviso["severidade"] == "Perigo Potencial"
    assert aviso["inicio"].startswith(DIAS[dia]) and aviso["fim"] == f"{DIAS[dia]} 23:59"
    assert not aviso["encerrado"] and "Rio Grande do Sul" in aviso["estados"].split(",")
assert aviso_calor["descricao"] == "Onda de Calor" and aviso_calor["severidade"] == "Grande Perigo"
assert aviso_calor["fim"] == f"{DIAS[QUI]} 23:59" and not aviso_calor["encerrado"]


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

ABERTURA = (-55.0, -23.0, 4.85) if CANTO else (-54.8, -29.5, 4.85)
PANORAMA = (-55.5, -11.8, 3.15) if CANTO else (-55.5, -15.5, 3.20)
CALOR_OFICIAL = em("f6", "INMET")
visoes = [
    (0, ABERTURA),
    (ini("f2"), ABERTURA),
    (ini("f3"), (-44.0, -13.5 if CANTO else -19.3, 4.55)),
    (ini("f4"), (-54.0, -15.4 if CANTO else -22.3, 3.68)),
    (ini("f5"), (-60.0, 3.2 if CANTO else -3.1, 4.15)),
    (ini("f6"), (-42.0, -4.6 if CANTO else -10.5, 4.25)),
    (CALOR_OFICIAL, (-44.0, -6.0 if CANTO else -12.2, 3.75)),
    (ini("f7"), (-39.0, -.4 if CANTO else -6.0, 4.55)),
    (ini("f8"), (-51.5, -21.5 if CANTO else -26.8, 4.55)),
    (ini("f9"), PANORAMA),
]


def quadro(t, visao):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 15, "bearing": 0}


camera = [quadro(0, ABERTURA)]
for (_, anterior), (troca, proxima) in zip(visoes, visoes[1:]):
    camera.extend([quadro(troca - .15, anterior), quadro(troca + .42, proxima)])
camera.append(quadro(DUR, PANORAMA))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

LARANJA = "#ff8c41"
estados = []
for nome, ufs, medida, cor, inicio, final in [
    ("chuva-rs", ["RS"], "chuva_max", VERM, -2, fim("f2")),
    ("chuva-am", ["AM"], "chuva_max", AZUL, ini("f5"), fim("f5")),
    ("calor-ba", ["BA"], "tmax", VERM, ini("f6"), CALOR_OFICIAL),
    ("vento-ce", ["CE"], "raj", AMAR, ini("f7"), fim("f7")),
    ("frio-sc", ["SC"], "tmin", AZUL, ini("f8"), fim("f8")),
    ("chuva-br", [uf for uf, dados in por_uf.items() if dados["chuva_max"] >= 65],
     "chuva_max", AZUL, ini("f9"), fim("f11")),
]:
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    for uf in ufs:
        intensidade = (por_uf[uf][medida] - menor) / (maior - menor)
        if medida == "tmin":
            intensidade = 1 - intensidade
        estados.append({"id": f"{nome}-{uf}", "ini": inicio, "fim": final, "ufs": [uf],
                        "cor": cor, "alfa": round(.37 + .49 * intensidade, 3)})

colunas = []
for nome, dia, minimo, inicio, final, escala in [
    ("acumulado-rs", None, 60, -2, fim("f1"), 1550),
    ("quarta-rs", QUA, 14, ini("f2"), fim("f2"), 1600),
]:
    dados = []
    for i, q in enumerate(G):
        if q["uf"] != "RS":
            continue
        volume = acumulado(q) if dia is None else q["chuva"][dia]
        if volume >= minimo:
            dados.append({"id": f"{nome}-{i}", "p": q["p"], "v": volume,
                          "cor": AMAR if q is oeste_rs else AZUL})
    colunas.append({"id": nome, "ini": inicio, "fim": final, "dados": dados,
                    "escala": escala, "raio": 24000, "cor": AZUL,
                    "ordem": {}, "varredura": 0})


def pino(nome, coord, inicio, final, subtitulo="Ponto da previsão", altura=34):
    lon, lat = coord
    return {"nome": nome, "sub": subtitulo, "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": altura}


pinos = [
    pino("Sul de Uruguaiana (RS)", oeste_rs["p"], -2, fim("f2"), altura=64),
    pino("Manaus (AM)", [-60.0212, -3.11866], ini("f5") + .34, fim("f5"), "Previsão para a capital"),
    pino("Interior da Bahia", interior_ba["p"], ini("f6") + .34, CALOR_OFICIAL),
    pino("Interior do Ceará", interior_ce["p"], ini("f7") + .34, fim("f7")),
    pino("Oeste catarinense", oeste_sc["p"], ini("f8") + .34, fim("f8")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f'''
<div class="dt" style="background:#b92125;color:#fff;font-size:37px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 65px/1 'Archivo Black';margin-bottom:16px">{DATA}</div>
<div style="font:900 40px/1 Inter;color:{OURO}">ATÉ</div>
<div class="t1" style="font-size:182px;color:{OURO}">{decimal(chuva_rs)}<span style="font-size:77px"> MM</span></div>
<div style="font:900 45px/1.12 Inter;margin-top:8px">OESTE DO RS · 17 A 23/12</div>
<div style="font:800 27px/1.1 Inter;margin-top:10px;color:#e3edf7">CHUVA PREVISTA EM UM PONTO · OPEN-METEO</div>
<div style="font:400 94px/1 'Archivo Black';color:#ff675d;margin-top:20px">SE PREPARE</div>''',
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1, final=None):
    inicio_contador = chega(fid, decimal(valor, casas))
    return {
        "ini": max(ini(fid), inicio_contador - .25), "fim": final if final is not None else fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas, "ini": inicio_contador,
                     "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


def texto(inicio, final, titulo, linha, detalhe="", borda=LARANJA):
    return {"ini": inicio, "fim": final, "k": titulo,
            "itens": [{"t": inicio, "txt": linha}], "l": detalhe, "borda": borda}


paineis = [
    painel("f2", "OESTE DO RS · QUA 23/12", pico_rs, "MM",
           "Chuva prevista no ponto ao sul de Uruguaiana"),
    texto(ini("f3"), fim("f3"), "INMET · QUI 17/12", "Chuva intensa · aviso laranja",
          "Áreas de MG, ES e RJ", "#ff973e"),
    painel("f5", "MANAUS · 17 A 23/12", chuva_manaus, "MM",
           "Acumulado previsto · pico na terça, 22/12"),
    painel("f6", "INTERIOR DA BA · QUI 17/12", calor, "°C", "Máxima prevista no ponto",
           "#ff6659", final=CALOR_OFICIAL),
    texto(CALOR_OFICIAL, fim("f6"), "INMET · ATÉ QUI 17/12",
          "Onda de calor · aviso vermelho", "Áreas da Bahia e de outros estados", "#ff6659"),
    painel("f7", "INTERIOR DO CE · QUI 17/12", vento, "KM/H",
           "Rajada máxima prevista no ponto", OURO),
    painel("f8", "OESTE DE SC · QUI 17/12", frio, "°C", "Mínima prevista no ponto"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "SE A ÁGUA SUBIR",
     "itens": [{"t": em("f9", "rota"), "txt": "Mude a rota"},
               {"t": em("f9", "alagadas"), "txt": "Evite ruas alagadas"}]},
    texto(ini("f10"), fim("f10"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

imagens = [imagem_aviso(chuvas_sudeste, ini("f3"), fim("f3"),
                        (249, 126, 37, 190), (255, 196, 124, 255))]
virada = max(em("f4", "sábado"), (ini("f4") + fim("f4")) / 2)
for (aviso, _, rotulo), (inicio, final) in zip(
    tempestades, [(ini("f4"), virada), (virada, fim("f4"))]
):
    paineis.append(texto(inicio, final, f"INMET · {rotulo}", "Tempestade · aviso amarelo",
                         "Áreas do RS e de outros estados", OURO))
    imagens.append(imagem_aviso(aviso, inicio, final, (246, 173, 28, 172), (255, 225, 119, 255)))
imagens.append(imagem_aviso(aviso_calor, CALOR_OFICIAL, fim("f6"),
                            (233, 50, 48, 203), (255, 171, 156, 255)))

cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": OM},
    {"ini": ini("f3"), "fim": fim("f4"), "html": INMET},
    {"ini": ini("f5"), "fim": CALOR_OFICIAL, "html": OM},
    {"ini": CALOR_OFICIAL, "fim": fim("f6"), "html": INMET},
    {"ini": ini("f7"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil do Paraná</b> · orientações para alagamentos"},
    {"ini": ini("f10"), "fim": DUR, "html": "<b>Open-Meteo</b> · destaques de chuva por estado · 17 a 23/12"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagadas": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"gaúcho", "uruguaiana", "minas", "espírito", "janeiro", "manaus", "bahia", "ceará",
         "catarinense", "inmet", "quarta", "sexta", "sábado", "terça", "quinta", "inemaclub"}
LUGAR = {n(lugar) for lugar in LUGAR}


NUM = re.compile(r"\d")
UNIDADES = {"mm", "kmh", "c"}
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


C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo": 640 if CANTO else 820, "padding_topo": 240,
 "duracao": DUR,"marca":"INEMA · CLIMA","selo":f"ALERTA · {SEM}","camera":camera,"sat":SAT,"imagens":imagens,"estados":estados,"colunas":colunas,"pinos":pinos,"hero":hero,"paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 17/12–23/12")
