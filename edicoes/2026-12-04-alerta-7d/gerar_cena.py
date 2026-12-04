#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 04/12/2026 para a janela 05/12–11/12.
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
DATA = "04/12/2026"
SEM = "05 A 11/12"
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
semana = R["grade"]["semana"]
por_uf = semana["por_uf"]
DIAS = [(date(2026, 12, 5) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"

pontos = {tuple(q["p"]): q for q in G}
paulista = pontos[-49.5, -22.5]
mineiro = pontos[-46.5, -22.5]
amapa = pontos[-51.0, 3.0]
fluminense = pontos[-43.5, -22.5]
piauiense = pontos[-42.0, -6.0]
gaucho = pontos[-52.5, -30.0]
sab, dom, seg, ter = range(4)
assert all(q["dias"][:7] == DIAS for q in (paulista, mineiro, amapa, fluminense, piauiense, gaucho))


def acumulado(q):
    return round(sum(q["chuva"][:7]), 1)


def decimal(valor, casas=1):
    return f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


assert paulista["uf"] == "SP" and paulista["chuva"][sab] == 69.0
assert mineiro["uf"] == "MG" and acumulado(mineiro) == semana["chuva_acumulada_top"][0][0] == 184.4
assert mineiro["chuva"][dom] == max(mineiro["chuva"][:7]) == 64.1
assert amapa["uf"] == "AP" and acumulado(amapa) == 155.5
assert amapa["chuva"][seg] == max(amapa["chuva"][:7]) == 31.2
assert fluminense["uf"] == "RJ" and fluminense["raj"][seg] == semana["rajada_top"][0][0] == 78.1
assert piauiense["uf"] == "PI" and piauiense["tmax"][ter] == semana["calor_top"][0][0] == 41.5
assert gaucho["uf"] == "RS" and gaucho["tmin"][sab] == semana["frio_top"][0][0] == 12.9

avisos = {int(a["id"]): a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
aviso_sab, aviso_dom = avisos[56597], avisos[56603]


def municipios(aviso, dia):
    assert aviso["descricao"] == "Tempestade" and not aviso["encerrado"]
    assert aviso["severidade"] == "Perigo"
    assert aviso["inicio"] == f"{dia} 00:01" and aviso["fim"] == f"{dia} 23:59"
    return len(set(aviso["geocodes"].split(",")))


total_sab = municipios(aviso_sab, DIAS[sab])
total_dom = municipios(aviso_dom, DIAS[dom])
assert (total_sab, total_dom) == (813, 1256)
troca_aviso = em("f2", "domingo")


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

ABERTURA = (-49.2, -17.1, 4.68) if CANTO else (-49.2, -26.3, 5.10)
PANORAMA = (-54, -14, 3.45)
NORTE = (*amapa["p"], 4.85) if CANTO else (-51, -.6, 4.85)
visoes = [
    ABERTURA, (-48.5, -21, 4.72), (*paulista["p"], 5.1),
    (*mineiro["p"], 5.05), NORTE, (*fluminense["p"], 5.2),
    (*piauiense["p"], 4.95), (*gaucho["p"], 5.0), PANORAMA, PANORAMA, PANORAMA,
]


def quadro(t, visao):
    lon, lat, zoom = visao
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 19, "bearing": 0}


camera = [quadro(0, visoes[0])]
for i, (anterior, proxima) in enumerate(zip(visoes, visoes[1:]), start=2):
    if anterior != proxima:
        entrada = ini(f"f{i}")
        if i != 3:
            camera.append(quadro(entrada - .20, anterior))
        camera.append(quadro(entrada + .50, proxima))
visao_domingo = (-49.5, -24.1, 4.72)
camera.extend([
    quadro(troca_aviso - .18, visoes[1]),
    quadro(troca_aviso + .45, visao_domingo),
    quadro(ini("f3") - .20, visao_domingo),
    quadro(DUR, visoes[-1]),
])
camera.sort(key=lambda q: q["t"])
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

# As cores dos estados nos trechos do modelo usam a métrica semanal por UF.
estados = []
for fid, ponto, medida, cor in [
    ("f3", paulista, "chuva_max", AZUL),
    ("f4", mineiro, "chuva_max", AZUL),
    ("f5", amapa, "chuva_max", AZUL),
    ("f6", fluminense, "raj", AMAR),
    ("f7", piauiense, "tmax", VERM),
    ("f8", gaucho, "tmin", AZUL),
]:
    uf = ponto["uf"]
    assert por_uf[uf][medida] is not None
    estados.append({"id": fid, "ini": ini(fid), "fim": fim(fid), "ufs": [uf], "cor": cor, "alfa": .65})

colunas = []
for fid, uf, medida, minimo, escala in [
    ("f3", "SP", lambda q: q["chuva"][sab], 10, 1350),
    ("f4", "MG", acumulado, 50, 740),
    ("f5", "AP", acumulado, 55, 740),
]:
    dados = [
        {"id": f"{fid}-{i}", "p": q["p"], "v": medida(q), "cor": AZUL}
        for i, q in enumerate(G) if q["uf"] == uf and medida(q) >= minimo
    ]
    colunas.append({
        "id": fid, "ini": ini(fid), "fim": fim(fid), "dados": dados,
        "escala": escala, "raio": 21000, "cor": AZUL, "ordem": {}, "varredura": 0,
    })


def pino(fid, nome, ponto):
    lon, lat = ponto["p"]
    return {"nome": nome, "sub": "Ponto da previsão", "lon": lon, "lat": lat,
            "ini": ini(fid) + .55, "fim": fim(fid), "h": 70}


pinos = [
    pino("f3", "Interior de São Paulo", paulista),
    pino("f4", "Sul de Minas Gerais", mineiro),
    pino("f5", "Norte do Amapá", amapa),
    pino("f6", "Interior do Rio de Janeiro", fluminense),
    pino("f7", "Interior do Piauí", piauiense),
    pino("f8", "Rio Pardo · RS", gaucho),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#c12120;color:#fff;font-size:35px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 72px/1 'Archivo Black';margin-bottom:14px">{DATA}<span style="font:900 27px/1 Inter;color:#facc15;margin-left:24px">INMET</span></div>
<div class="t1" style="font-size:180px;color:{OURO}">{decimal(total_dom, 0)}</div>
<div style="font:900 53px/1.08 Inter;margin-top:12px">MUNICÍPIOS DO CENTRO-SUL</div>
<div style="font:900 40px/1.1 Inter;margin-top:8px">ALERTA DE TEMPESTADE · DOM 06/12</div>
<div style="font:400 93px/1 'Archivo Black';color:#ff6659;margin-top:14px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1, ate=None):
    return {
        "ini": ini(fid), "fim": fim(fid) if ate is None else ate, "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": casas,
                     "ini": chega(fid, decimal(valor, casas)), "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


LARANJA = "#ff8c41"
paineis = [
    painel("f2", "INMET · SÁB 05/12", total_sab, "", "Municípios em alerta laranja de tempestade",
           LARANJA, casas=0, ate=troca_aviso),
    {"ini": troca_aviso, "fim": fim("f2"), "k": "INMET · DOM 06/12",
     "itens": [{"t": troca_aviso, "txt": "Alerta laranja"}],
     "l": "Inclui áreas do PR e de SC", "borda": LARANJA},
    painel("f3", "INTERIOR PAULISTA · SÁB 05/12", paulista["chuva"][sab], "MM",
           "Chuva prevista no ponto", casas=0),
    painel("f4", "SUL DE MINAS · 05 A 11/12", acumulado(mineiro), "MM",
           "Chuva prevista no ponto · pico dom 06/12"),
    painel("f5", "NORTE DO AMAPÁ · 05 A 11/12", acumulado(amapa), "MM",
           "Chuva prevista no ponto · pico seg 07/12"),
    painel("f6", "INTERIOR DO RJ · SEG 07/12", fluminense["raj"][seg], "KM/H",
           "Rajada prevista no ponto", OURO),
    painel("f7", "INTERIOR DO PI · TER 08/12", piauiense["tmax"][ter], "°C",
           "Máxima prevista no ponto", "#ff6659"),
    painel("f8", "RIO PARDO · SÁB 05/12", gaucho["tmin"][sab], "°C",
           "Mínima prevista no ponto"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "SE HOUVER ALAGAMENTO",
     "itens": [{"t": em("f9", "caminho"), "txt": "Mude de caminho"},
               {"t": em("f9", "atravesse"), "txt": "Evite atravessar"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": ini("f10"), "txt": "De que cidade você é?"},
               {"t": em("f10", "tempo"), "txt": "Como está o tempo aí?"}]},
]

cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil Nacional</b> · orientação para alagamentos"},
]
preenchimento, contorno = (250, 103, 13, 222), (255, 202, 111, 255)
imagens = [
    imagem_aviso(aviso_dom, -2, fim("f1"), preenchimento, contorno),
    imagem_aviso(aviso_sab, ini("f2"), troca_aviso, preenchimento, contorno),
    imagem_aviso(aviso_dom, troca_aviso, fim("f2"), preenchimento, contorno),
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "alagada": "#5ec8ff", "rajadas": "#facc15", "atingir": "#facc15",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "dispara": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f",
         "prepare": "#ff2a1f", "pior": "#ff2a1f", "comenta": "#facc15", "arvores": "#5ec8ff", "encosta": "#ff8c1a", "rio": "#5ec8ff"}
LUGAR = {"amapa", "minas", "centrosul", "sul", "inmet", "domingo", "sabado", "sexta",
         "segunda", "terca", "paulo", "piaui", "parana", "pardo", "inemaclub"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 05/12–11/12")
