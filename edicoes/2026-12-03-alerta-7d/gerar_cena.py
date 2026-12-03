#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 03/12/2026 para a janela 04/12–10/12.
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
DATA = "03/12/2026"
SEM = "04 A 10/12"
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
        # O Whisper pode separar a parte decimal em outro token (ex.: "75", ",9").
        w = palavra["w"].strip()
        if W and W[-1]["w"].isdigit() and re.fullmatch(r",\d+[.,]?", w):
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
CAP = json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]
semana = R["grade"]["semana"]
por_uf = semana["por_uf"]
DIAS = [(date(2026, 12, 4) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"

pontos = {tuple(q["p"]): q for q in G}
mineiro = pontos[-46.5, -22.5]
amazonas = pontos[-70.5, -4.5]
fluminense = pontos[-43.5, -22.5]
teresina = next(q for q in CAP if q["cap"] == "Teresina")
gaucho = pontos[-52.5, -31.5]
saopaulo = next(q for q in CAP if q["cap"] == "São Paulo")
sex, sab, dom, seg = range(4)
assert all(q["dias"][:7] == DIAS for q in (mineiro, amazonas, fluminense, teresina, gaucho, saopaulo))


def acumulado(q):
    return round(sum(q["chuva"][:7]), 1)


def decimal(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",")


assert mineiro["uf"] == "MG" and acumulado(mineiro) == semana["chuva_acumulada_top"][0][0] == 183.2
assert mineiro["chuva"][seg] == max(mineiro["chuva"][:7]) == 75.9
assert saopaulo["uf"] == "SP" and saopaulo["chuva"][dom] == max(saopaulo["chuva"][:7]) == 44.4
assert amazonas["uf"] == "AM" and acumulado(amazonas) == 172.9
assert amazonas["chuva"][sab] == max(amazonas["chuva"][:7]) == 75.9
assert fluminense["uf"] == "RJ" and fluminense["raj"][seg] == semana["rajada_top"][0][0] == 80.3
assert teresina["uf"] == "PI" and teresina["tmax"][seg] == R["capitais"]["semana"]["calor_top"][0][0] == 40.0
assert gaucho["uf"] == "RS" and gaucho["tmin"][sex] == semana["frio_top"][0][0] == 9.9

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
laranja, amarelo = avisos[56585], avisos[56588]
assert all(a["descricao"] == "Tempestade" and not a["encerrado"] for a in (laranja, amarelo))
assert laranja["severidade"] == "Perigo" and laranja["fim"] == "2026-12-04 09:00"
assert set(laranja["estados"].split(",")) == {"Acre", "Rondônia", "Amazonas", "Mato Grosso"}
assert amarelo["severidade"] == "Perigo Potencial" and amarelo["fim"] == "2026-12-05 23:59"
assert {"Minas Gerais", "São Paulo"} <= set(amarelo["estados"].split(","))
troca_aviso = em("f3", "No")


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

SAO_PAULO = (-46.63, -23.55)
TERESINA = (-42.80, -5.09)
ABERTURA = (-46.5, -17.8 if CANTO else -22.5, 5.15)
PANORAMA = (-53, -13, 3.55)
visoes = [
    ABERTURA, (*mineiro["p"], 5.25), (-61, -10, 4.25),
    (*SAO_PAULO, 5.35), (*amazonas["p"], 5.0), (*fluminense["p"], 5.35),
    (*TERESINA, 5.1), (*gaucho["p"], 5.0), PANORAMA, PANORAMA, PANORAMA,
]


def quadro(t, visao):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 20, "bearing": 0}


camera = [quadro(0, visoes[0])]
for i, (anterior, proxima) in enumerate(zip(visoes, visoes[1:]), start=2):
    if anterior != proxima:
        entrada = ini(f"f{i}")
        if i != 4:
            camera.append(quadro(entrada - .24, anterior))
        camera.append(quadro(entrada + .55, proxima))
camera.extend([
    quadro(troca_aviso - .22, visoes[2]),
    quadro(troca_aviso + .52, PANORAMA),
    quadro(ini("f4") - .24, PANORAMA),
    quadro(DUR, visoes[-1]),
])
camera.sort(key=lambda q: q["t"])
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

estados = [{"id": "abertura", "ini": -2, "fim": fim("f1"),
            "ufs": ["MG"], "cor": VERM, "alfa": .87}]
for fid, ponto, medida, cor in [
    ("f2", mineiro, "chuva_max", AZUL),
    ("f4", saopaulo, "chuva_max", AZUL),
    ("f5", amazonas, "chuva_max", AZUL),
    ("f6", fluminense, "raj", AMAR),
    ("f7", teresina, "tmax", VERM),
    ("f8", gaucho, "tmin", AZUL),
]:
    uf = ponto["uf"]
    assert por_uf[uf][medida] is not None
    estados.append({"id": fid, "ini": ini(fid), "fim": fim(fid), "ufs": [uf], "cor": cor, "alfa": .68})

colunas = []
for fid, ufs, medida, minimo, escala, inicio, cor in [
    ("f1", {"MG"}, acumulado, 58, 850, -2, AMAR),
    ("f2", {"MG"}, lambda q: q["chuva"][seg], 14, 1550, ini("f2"), AZUL),
    ("f4", {"SP"}, lambda q: q["chuva"][dom], 12, 1450, ini("f4"), AZUL),
    ("f5", {"AM"}, acumulado, 85, 650, ini("f5"), AZUL),
]:
    dados = [
        {"id": f"{fid}-{i}", "p": q["p"], "v": medida(q), "cor": cor}
        for i, q in enumerate(G) if q["uf"] in ufs and medida(q) >= minimo
    ]
    colunas.append({
        "id": fid, "ini": inicio, "fim": fim(fid), "dados": dados,
        "escala": escala, "raio": 23000, "cor": cor, "ordem": {}, "varredura": 0,
    })


def pino(nome, sub, ponto, inicio, final, altura=82):
    lon, lat = ponto
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat, "ini": inicio, "fim": final, "h": altura}


pinos = [
    pino("Sul de Minas", "Ponto da previsão", mineiro["p"], -2, fim("f1"), 58),
    pino("Sul de Minas", "Ponto da previsão", mineiro["p"], ini("f2"), fim("f2")),
    pino("São Paulo · SP", "Previsão para a capital", SAO_PAULO, ini("f4"), fim("f4")),
    pino("Oeste do Amazonas", "Ponto da previsão", amazonas["p"], ini("f5"), fim("f5")),
    pino("Interior fluminense", "Ponto da previsão", fluminense["p"], ini("f6"), fim("f6")),
    pino("Teresina · PI", "Previsão para a capital", TERESINA, ini("f7"), fim("f7")),
    pino("Sul gaúcho", "Ponto da previsão", gaucho["p"], ini("f8"), fim("f8")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#c12120;color:#fff;font-size:35px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 73px/1 'Archivo Black';margin-bottom:14px">{DATA}<span style="font:800 24px/1 Inter;color:#cbd5e1;margin-left:22px">OPEN-METEO</span></div>
<div class="t1" style="font-size:155px;color:{OURO}"><span style="font:900 57px/1 Inter;margin-right:18px">ATÉ</span>{decimal(acumulado(mineiro))}<span style="font:900 57px/1 Inter;margin-left:18px">MM</span></div>
<div style="font:900 54px/1.08 Inter;margin-top:12px">SUL DE MINAS GERAIS</div>
<div style="font:900 42px/1.1 Inter;margin-top:8px">CHUVA PREVISTA ATÉ QUI · 10/12</div>
<div style="font:400 93px/1 'Archivo Black';color:#ff6659;margin-top:14px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1):
    return {
        "ini": ini(fid), "fim": fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas,
                     "ini": chega(fid, decimal(valor, casas)), "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


paineis = [
    painel("f2", "SUL DE MINAS · SEG 07/12", mineiro["chuva"][seg], "MM",
           "Chuva prevista no ponto nesse dia"),
    {"ini": ini("f3"), "fim": troca_aviso, "k": "INMET · TEMPESTADE",
     "itens": [{"t": ini("f3"), "txt": "Alerta laranja"},
               {"t": em("f3", "sexta"), "txt": "Até sex 04/12 · 09h"}],
     "l": "Partes do AC, RO, AM e MT", "borda": "#ff8c41"},
    {"ini": troca_aviso, "fim": fim("f3"), "k": "INMET · TEMPESTADE",
     "itens": [{"t": troca_aviso, "txt": "Alerta amarelo"}],
     "l": "Sáb 05/12 · inclui áreas de MG e SP", "borda": OURO},
    painel("f4", "SÃO PAULO · DOM 06/12", saopaulo["chuva"][dom], "MM",
           "Chuva prevista na capital"),
    painel("f5", "OESTE DO AMAZONAS · 04 A 10/12", acumulado(amazonas), "MM",
           "Acumulado previsto no ponto · pico sáb 05/12"),
    painel("f6", "INTERIOR DO RJ · SEG 07/12", fluminense["raj"][seg], "KM/H",
           "Rajada prevista no ponto", OURO),
    painel("f7", "TERESINA · SEG 07/12", teresina["tmax"][seg], "°C",
           "Máxima prevista na capital", "#ff6659", casas=0),
    painel("f8", "SUL GAÚCHO · SEX 04/12", gaucho["tmin"][sex], "°C",
           "Mínima prevista no ponto"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "SE A ÁGUA SUBIR",
     "itens": [{"t": em("f9", "caminho"), "txt": "Mude de caminho"},
               {"t": em("f9", "atravesse"), "txt": "Evite vias alagadas"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": ini("f10"), "txt": "De que cidade você é?"},
               {"t": em("f10", "tempo"), "txt": "Como está o tempo aí?"}]},
]

cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": OM},
    {"ini": ini("f3"), "fim": fim("f3"), "html": f"<b>INMET</b> · avisos consultados em {DATA}"},
    {"ini": ini("f4"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil Nacional</b> · orientação para alagamentos"},
]
imagens = [
    imagem_aviso(laranja, ini("f3"), troca_aviso, (249, 102, 2, 195), (255, 191, 103, 255)),
    imagem_aviso(amarelo, troca_aviso, fim("f3"), (250, 204, 21, 165), (255, 225, 117, 255)),
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "alagada": "#5ec8ff", "rajadas": "#facc15", "atingir": "#facc15",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "dispara": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f",
         "prepare": "#ff2a1f", "pior": "#ff2a1f", "comenta": "#facc15", "arvores": "#5ec8ff", "encosta": "#ff8c1a", "rio": "#5ec8ff"}
LUGAR = {"amazonas", "mato", "grosso", "sul", "inmet", "domingo", "sabado", "sexta",
         "segunda", "terca", "paulo", "piaui", "fluminense", "gaucho", "inemaclub"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 04/12–10/12")
