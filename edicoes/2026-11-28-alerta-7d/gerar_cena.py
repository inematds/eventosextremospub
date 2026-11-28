#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 28/11/2026 para a janela 29/11–05/12.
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
DATA = "28/11/2026"
SEM = "29/11 A 05/12"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())
B = AQUI / "pesquisa/bruto"


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda ou fala), mantendo os tempos."""
    tok, W = texto.split(), t["palavras"]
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
DIAS = [(date(2026, 11, 29) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"

pontos = {tuple(q["p"]): q for q in G}
amazonas = pontos[-60, -1.5]
piaui = pontos[-42, -6]
goias = pontos[-48, -16.5]
gaucho = pontos[-52.5, -31.5]
campo = next(q for q in CAP if q["cap"] == "Campo Grande")
qui, sex, sab = 4, 5, 6
assert all(q["dias"][:7] == DIAS for q in (amazonas, campo, piaui, goias, gaucho))


def acumulado(q):
    return round(sum(q["chuva"][:7]), 1)


def decimal(valor):
    return f"{valor:.1f}".replace(".", ",")


assert amazonas["uf"] == "AM" and acumulado(amazonas) == semana["chuva_acumulada_top"][0][0] == 185.8
assert amazonas["chuva"][sab] == max(amazonas["chuva"][:7]) == 67.8
assert campo["uf"] == "MS" and campo["chuva"][qui] == max(campo["chuva"][:7]) == 40.8
assert piaui["uf"] == "PI" and piaui["tmax"][sex] == semana["calor_top"][0][0] == 40.7
assert goias["uf"] == "GO" and goias["raj"][qui] == semana["rajada_top"][0][0] == 63.4
assert gaucho["uf"] == "RS" and gaucho["tmin"][sex] == semana["frio_top"][0][0] == 11.7

avisos = json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]
boletim = next(a for a in avisos if a["id"] == 56526)
assert boletim["descricao"] == "Acumulado de Chuva" and boletim["severidade"] == "Perigo"
assert boletim["aviso_cor"] == "#F96602"
assert boletim["inicio"] == f"{DIAS[0]} 00:00" and boletim["fim"] == f"{DIAS[0]} 23:59"


def mercator(lat):
    return math.asinh(math.tan(math.radians(lat)))


def imagem_aviso():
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
    desenho.polygon(pixels(exterior), fill=(249, 102, 2, 188),
                    outline=(255, 191, 103, 255), width=4)
    for furo in furos:
        desenho.polygon(pixels(furo), fill=(0, 0, 0, 0))
    arquivo = AQUI / "pesquisa" / "aviso-inmet-56526.png"
    imagem.save(arquivo)
    return {"src": arquivo.as_uri(), "bbox": [oeste, sul, leste, norte],
            "ini": ini("f3"), "fim": fim("f3"), "fade": .35}


# A base transparente preserva o polígono oficial sobre o mapa, sem satélite observado.
base_png = io.BytesIO()
Image.new("RGBA", (2, 2)).save(base_png, format="PNG")
SAT = {"base": "data:image/png;base64," + base64.b64encode(base_png.getvalue()).decode(),
       "bbox": [-82, -40, -28, 13]}

CAMPO_GRANDE = (-54.62, -20.47)
ABERTURA = (-61.2, 3.5 if CANTO else -1.5, 5.15)
PANORAMA = (-53, -13, 3.55)
visoes = [
    ABERTURA, (-60.5, -1.5, 5.6), (-46.6, -21.7, 4.65),
    (*CAMPO_GRANDE, 5.0), (*piaui["p"], 5.1), (*goias["p"], 5.1),
    (*gaucho["p"], 5.1), PANORAMA, PANORAMA, PANORAMA,
]


def quadro(t, visao):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 20, "bearing": 0}


camera = [quadro(0, visoes[0])]
for i, (anterior, proxima) in enumerate(zip(visoes, visoes[1:]), start=2):
    if anterior != proxima:
        entrada = ini(f"f{i}")
        camera.append(quadro(entrada - .24, anterior))
        camera.append(quadro(entrada + .55, proxima))
camera.append(quadro(DUR, visoes[-1]))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

estados = [{"id": "abertura", "ini": -2, "fim": fim("f1"),
            "ufs": ["AM"], "cor": VERM, "alfa": .80}]
for fid, ponto, medida, cor in [
    ("f2", amazonas, "chuva_max", AZUL),
    ("f4", campo, "chuva_max", AZUL),
    ("f5", piaui, "tmax", VERM),
    ("f6", goias, "raj", AMAR),
    ("f7", gaucho, "tmin", AZUL),
]:
    uf = ponto["uf"]
    assert por_uf[uf][medida] is not None
    estados.append({"id": fid, "ini": ini(fid), "fim": fim(fid), "ufs": [uf], "cor": cor, "alfa": .60})
estados.append({
    "id": "panorama", "ini": ini("f8"), "fim": fim("f9"),
    "ufs": [uf for uf, dados in por_uf.items() if dados["chuva_max"] >= 100],
    "cor": AZUL, "alfa": .48,
})

colunas = []
for fid, ufs, medida, minimo, escala, inicio, cor in [
    ("f1", {"AM", "AC", "RO"}, acumulado, 60, 640, -2, AMAR),
    ("f2", {"AM", "AC", "RO"}, lambda q: q["chuva"][sab], 12, 1500, ini("f2"), AZUL),
    ("f4", {"MS"}, lambda q: q["chuva"][qui], 12, 1700, ini("f4"), AZUL),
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
    pino("Norte de Manaus · AM", "Ponto da previsão", amazonas["p"], -2, fim("f2"), 82),
    pino("Campo Grande · MS", "Previsão para a capital", CAMPO_GRANDE, ini("f4"), fim("f4")),
    pino("Interior do Piauí", "Ponto da previsão", piaui["p"], ini("f5"), fim("f5")),
    pino("Leste de Goiás", "Ponto da previsão", goias["p"], ini("f6"), fim("f6")),
    pino("Sul gaúcho", "Ponto da previsão", gaucho["p"], ini("f7"), fim("f7")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#c12120;color:#fff;font-size:35px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 73px/1 'Archivo Black';margin-bottom:14px">{DATA}</div>
<div class="t1" style="font-size:155px;color:{OURO}"><span style="font:900 57px/1 Inter;margin-right:18px">ATÉ</span>{decimal(acumulado(amazonas))}<span style="font:900 57px/1 Inter;margin-left:18px">MM</span></div>
<div style="font:900 54px/1.08 Inter;margin-top:12px">NORTE DE MANAUS · AM</div>
<div style="font:900 41px/1.1 Inter;margin-top:8px">CHUVA PREVISTA ATÉ SÁB · 05/12</div>
<div style="font:400 93px/1 'Archivo Black';color:#ff6659;margin-top:14px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO):
    return {
        "ini": ini(fid), "fim": fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": 1,
                     "ini": chega(fid, decimal(valor)), "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


paineis = [
    painel("f2", "NORTE DE MANAUS · SÁB 05/12", amazonas["chuva"][sab], "MM",
           "Chuva prevista no ponto · pico da semana"),
    {"ini": ini("f3"), "fim": fim("f3"), "k": "INMET · DOM 29/11",
     "itens": [{"t": em("f3", "laranja"), "txt": "Aviso laranja de chuva acumulada"},
               {"t": em("f3", "alagamentos"), "txt": "Risco de alagamentos e deslizamentos"}],
     "l": "Em áreas de SP, MG e RJ", "borda": "#ff8c41"},
    painel("f4", "CAMPO GRANDE · QUI 03/12", campo["chuva"][qui], "MM",
           "Chuva prevista na capital"),
    painel("f5", "INTERIOR DO PIAUÍ · SEX 04/12", piaui["tmax"][sex], "°C",
           "Máxima prevista no ponto", "#ff6659"),
    painel("f6", "LESTE DE GOIÁS · QUI 03/12", goias["raj"][qui], "KM/H",
           "Rajada prevista no ponto", OURO),
    painel("f7", "SUL GAÚCHO · SEX 04/12", gaucho["tmin"][sex], "°C",
           "Mínima prevista no ponto"),
    {"ini": ini("f8"), "fim": fim("f8"), "k": "SE CHOVER FORTE",
     "itens": [{"t": em("f8", "abrigo"), "txt": "Procure abrigo seguro"},
               {"t": em("f8", "atravesse"), "txt": "Evite vias alagadas"}]},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "COMENTA AQUI",
     "itens": [{"t": ini("f9"), "txt": "De que cidade você é?"},
               {"t": em("f9", "tempo"), "txt": "Como está o tempo aí?"}]},
]

cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": OM},
    {"ini": ini("f3"), "fim": fim("f3"), "html": f"<b>INMET</b> · aviso 56526 consultado em {DATA}"},
    {"ini": ini("f4"), "fim": fim("f7"), "html": OM},
    {"ini": ini("f8"), "fim": fim("f8"), "html": "<b>Defesa Civil de SP</b> · orientação para chuvas fortes"},
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "alagada": "#5ec8ff", "rajadas": "#facc15", "atingir": "#facc15",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "dispara": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f",
         "prepare": "#ff2a1f", "pior": "#ff2a1f", "comenta": "#facc15", "arvores": "#5ec8ff", "encosta": "#ff8c1a", "rio": "#5ec8ff"}
LUGAR = {"amazonas", "manaus", "inmet", "norte", "domingo", "sabado", "quintafeira",
         "sextafeira", "centrooeste", "campo", "grande", "goias", "piaui", "gaucho", "inemaclub"}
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
 "duracao": DUR,"marca":"INEMA · CLIMA","selo":f"ALERTA · {SEM}","camera":camera,"sat":SAT,"imagens":[imagem_aviso()],"estados":estados,"colunas":colunas,"pinos":pinos,"hero":hero,"paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 29/11–05/12")
