#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 08/12/2026 para a janela 09/12–15/12.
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
DATA = "08/12/2026"
SEM = "09 A 15/12"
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
DIAS = [(date(2026, 12, 9) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"

QUA, QUI, SEX, SEG, TER = 0, 1, 2, 5, 6
pontos = {tuple(q["p"]): q for q in G}
oeste_pr = pontos[-54.0, -25.5]
oeste_sc = pontos[-52.5, -27.0]
noroeste_rs = pontos[-54.0, -28.5]
norte_ap = pontos[-51.0, 3.0]
leste_ms = pontos[-52.5, -21.0]
interior_pi = pontos[-42.0, -6.0]
serra_rs = pontos[-51.0, -28.5]
assert all(q["dias"][:7] == DIAS for q in (
    oeste_pr, oeste_sc, noroeste_rs, norte_ap, leste_ms, interior_pi, serra_rs,
))


def decimal(valor, casas=1):
    return f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


assert oeste_pr["uf"] == "PR" and oeste_pr["chuva"][QUA] == max(q["chuva"][QUA] for q in G) == 61.7
assert oeste_sc["uf"] == "SC" and oeste_sc["chuva"][SEX] == 65.5
assert noroeste_rs["uf"] == "RS" and noroeste_rs["chuva"][SEG] == 83.4
assert norte_ap["uf"] == "AP" and norte_ap["chuva"][SEG] == 53.4
assert leste_ms["uf"] == "MS" and leste_ms["raj"][SEG] == semana["rajada_top"][0][0] == 68.8
assert interior_pi["uf"] == "PI" and interior_pi["tmax"][SEG] == semana["calor_top"][0][0] == 42.1
assert serra_rs["uf"] == "RS" and serra_rs["tmin"][TER] == semana["frio_top"][0][0] == 13.7

avisos = {int(a["id"]): a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
aviso_qua, aviso_qui = avisos[56629], avisos[56641]
for aviso, dia in ((aviso_qua, QUA), (aviso_qui, QUI)):
    assert aviso["descricao"] == "Tempestade" and aviso["severidade"] == "Perigo" and not aviso["encerrado"]
    assert aviso["inicio"] == f"{DIAS[dia]} 00:00" and aviso["fim"] == f"{DIAS[dia]} 23:59"
    assert any("granizo" in risco.lower() for risco in aviso["riscos"])
total_qui = len(set(aviso_qui["geocodes"].split(",")))
assert total_qui == 366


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

ABERTURA = (-53.9, -18.9, 5.1) if CANTO else (-53.9, -26.6, 5.1)
PANORAMA = (-54, -15, 3.45)
visoes = [
    ABERTURA, (-53.3, -25.5, 4.35), (*oeste_sc["p"], 4.9), (*noroeste_rs["p"], 4.9),
    (*norte_ap["p"], 5.0), (*leste_ms["p"], 4.9), (*interior_pi["p"], 4.9),
    (*serra_rs["p"], 5.0), PANORAMA, PANORAMA, PANORAMA,
]
VISAO_QUINTA = (-52.3, -23.5, 4.6)
TROCA_AVISO = em("f2", "quinta")


def quadro(t, visao):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 19, "bearing": 0}


camera = [quadro(0, visoes[0])]
for i, (anterior, proxima) in enumerate(zip(visoes, visoes[1:]), start=2):
    if anterior != proxima:
        entrada = ini(f"f{i}")
        partida = VISAO_QUINTA if i == 3 else anterior
        camera.extend([quadro(entrada - .20, partida), quadro(entrada + .50, proxima)])
    if i == 2:
        camera.extend([quadro(TROCA_AVISO - .20, proxima), quadro(TROCA_AVISO + .50, VISAO_QUINTA)])
camera.append(quadro(DUR, visoes[-1]))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

LARANJA = "#ff8c41"
LARANJA_MAPA = [247, 112, 21]
estados = []
for fid, ponto, medida, cor in [
    ("f1", oeste_pr, "chuva_max", VERM),
    ("f3", oeste_sc, "chuva_max", LARANJA_MAPA),
    ("f4", noroeste_rs, "chuva_max", AZUL),
    ("f5", norte_ap, "chuva_max", AZUL),
    ("f6", leste_ms, "raj", AMAR),
    ("f7", interior_pi, "tmax", VERM),
    ("f8", serra_rs, "tmin", AZUL),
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
for fid, uf, dia, minimo, cor in [
    ("f1", "PR", QUA, 15, LARANJA_MAPA),
    ("f3", "SC", SEX, 15, LARANJA_MAPA),
    ("f4", "RS", SEG, 15, AZUL),
    ("f5", "AP", SEG, 10, AZUL),
]:
    dados = [
        {"id": f"{fid}-{i}", "p": q["p"], "v": q["chuva"][dia], "cor": cor}
        for i, q in enumerate(G) if q["uf"] == uf and q["chuva"][dia] >= minimo
    ]
    colunas.append({
        "id": fid, "ini": -2 if fid == "f1" else ini(fid), "fim": fim(fid), "dados": dados,
        "escala": 2300, "raio": 26000, "cor": cor, "ordem": {}, "varredura": 0,
    })


def pino(fid, nome, ponto):
    lon, lat = ponto["p"]
    return {"nome": nome, "sub": "Ponto da previsão", "lon": lon, "lat": lat,
            "ini": -2 if fid == "f1" else ini(fid) + .52, "fim": fim(fid), "h": 58}


pinos = [
    pino("f1", "Oeste do Paraná", oeste_pr),
    pino("f3", "Oeste de Santa Catarina", oeste_sc),
    pino("f4", "Noroeste gaúcho", noroeste_rs),
    pino("f5", "Norte do Amapá", norte_ap),
    pino("f6", "Leste de Mato Grosso do Sul", leste_ms),
    pino("f7", "Interior do Piauí", interior_pi),
    pino("f8", "Serra gaúcha", serra_rs),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#c12120;color:#fff;font-size:35px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 68px/1 'Archivo Black';margin-bottom:16px">{DATA}<span style="font:900 24px/1 Inter;color:{OURO};margin-left:24px">OPEN-METEO</span></div>
<div class="t1" style="font-size:180px;color:{OURO}"><span style="font:900 46px/1 Inter;margin-right:22px">ATÉ</span>{decimal(oeste_pr["chuva"][QUA])}<span style="font:900 62px/1 Inter;margin-left:16px">MM</span></div>
<div style="font:900 51px/1.08 Inter;margin-top:13px">NO OESTE DO PARANÁ</div>
<div style="font:900 34px/1.1 Inter;margin-top:8px">CHUVA PREVISTA AMANHÃ · QUA 09/12</div>
<div style="font:400 94px/1 'Archivo Black';color:#ff6659;margin-top:16px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1, entrada=None):
    inicio_contador = chega(fid, decimal(valor, casas))
    if entrada is None:
        entrada = max(ini(fid), inicio_contador)
    return {
        "ini": entrada, "fim": fim(fid), "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas,
                     "ini": inicio_contador, "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


paineis = [
    {"ini": ini("f2"), "fim": TROCA_AVISO, "k": "AVISO INMET · QUA 09/12",
     "itens": [{"t": ini("f2"), "txt": "Alerta laranja de tempestade"}],
     "l": "Áreas do Sul e de MS · risco de granizo", "borda": LARANJA},
    painel("f2", "AVISO INMET · QUI 10/12", total_qui, "",
           "Municípios em alerta laranja · SC, PR, MS e SP", LARANJA, casas=0, entrada=TROCA_AVISO),
    painel("f3", "OESTE DE SC · SEX 11/12", oeste_sc["chuva"][SEX], "MM",
           "Chuva prevista no ponto", LARANJA),
    painel("f4", "NOROESTE GAÚCHO · SEG 14/12", noroeste_rs["chuva"][SEG], "MM",
           "Chuva prevista no ponto em um dia"),
    painel("f5", "NORTE DO AMAPÁ · SEG 14/12", norte_ap["chuva"][SEG], "MM",
           "Chuva prevista no ponto"),
    painel("f6", "LESTE DE MS · SEG 14/12", leste_ms["raj"][SEG], "KM/H",
           "Rajada prevista no ponto", OURO),
    painel("f7", "INTERIOR DO PIAUÍ · SEG 14/12", interior_pi["tmax"][SEG], "°C",
           "Máxima prevista no ponto", "#ff6659"),
    painel("f8", "SERRA GAÚCHA · TER 15/12", serra_rs["tmin"][TER], "°C",
           "Mínima prevista no ponto"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "ALAGAMENTO E VENTO",
     "itens": [{"t": em("f9", "caminho"), "txt": "Mude de caminho se a rua alagar"},
               {"t": em("f9", "árvores"), "txt": "Com vento forte, evite árvores"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": ini("f10"), "txt": "Como está o clima na sua cidade?"}]},
]

cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f1"), "html": f"{OM} · ponto da grade"},
    {"ini": ini("f2"), "fim": fim("f2"), "html": f"<b>INMET</b> · avisos consultados em {DATA}"},
    {"ini": ini("f3"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil Nacional e INMET</b> · orientações de segurança"},
]
imagens = [
    imagem_aviso(aviso_qua, ini("f2"), TROCA_AVISO, (250, 103, 13, 222), (255, 202, 111, 255)),
    imagem_aviso(aviso_qui, TROCA_AVISO, fim("f2"), (250, 103, 13, 222), (255, 202, 111, 255)),
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "alagada": "#5ec8ff", "rajadas": "#facc15", "atingir": "#facc15",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "dispara": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f",
         "prepare": "#ff2a1f", "pior": "#ff2a1f", "comenta": "#facc15", "arvores": "#5ec8ff", "encosta": "#ff8c1a", "rio": "#5ec8ff"}
LUGAR = {"gaucho", "gaucha", "parana", "catarinense", "amapa", "piaui", "inmet",
         "sexta", "segunda", "terca", "quarta", "quinta", "amanha", "inemaclub"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 09/12–15/12")
