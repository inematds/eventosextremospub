#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 25/12/2026 para a janela 26/12–01/01.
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
DATA = "25/12/2026"
SEM = "26/12 A 01/01"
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
DIAS = [(date(2026, 12, 26) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
SAB, DOM, SEG, TER, QUA, QUI, SEX = range(7)
assert [date.fromisoformat(x).weekday() for x in DIAS] == [5, 6, 0, 1, 2, 3, 4]

pontos = {tuple(q["p"]): q for q in G}
oeste_rs = pontos[-55.5, -30.0]
interior_sp = pontos[-51.0, -21.0]
ponto_mt = pontos[-52.5, -13.5]
capitais = {q["cap"]: q for q in json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]}
cuiaba = capitais["Cuiabá"]
assert all(q["dias"][:7] == DIAS for q in (oeste_rs, interior_sp, ponto_mt, cuiaba))


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_rs = acumulado(oeste_rs)
chuva_seg = oeste_rs["chuva"][SEG]
calor_mt = cuiaba["tmax"][QUI]
calor_sp = interior_sp["tmax"][SEX]
vento_mt = ponto_mt["raj"][SEG]
assert chuva_rs == semana["chuva_acumulada_top"][0][0] == 270.8
assert max(oeste_rs["chuva"][:7]) == chuva_seg == 82.8
# "até quinta": depois de quinta 31/12 o ponto não soma mais chuva na janela.
assert oeste_rs["chuva"][SEX] == 0 and min(oeste_rs["chuva"][TER], oeste_rs["chuva"][QUA]) >= 70
assert calor_sp == semana["calor_top"][0][0] and vento_mt == semana["rajada_top"][0][0]
assert calor_mt == max(cuiaba["tmax"][:7]) == R["capitais"]["semana"]["calor_top"][0][0]
assert (calor_mt, calor_sp, vento_mt) == (41.2, 42.9, 71.3)

# Chuva já medida (CEMADEN, últimas 24 h até a coleta de 25/12/2026).
medido = json.loads((B / "resumo.json").read_text())["cemaden"]["top"][0]
assert (medido["cidade"], medido["uf"], medido["acc24"]) == ("Rosário Do Sul", "RS", 158.6)
chuva_medida = medido["acc24"]
ROSARIO = [-54.92, -30.25]

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
temporal_dom, onda = (avisos[x] for x in (56864, 56826))
for aviso, descricao, severidade, fim_aviso in [
    (temporal_dom, "Tempestade", "Perigo Potencial", f"{DIAS[DOM]} 23:59"),
    (onda, "Onda de Calor", "Grande Perigo", f"{DIAS[SEG]} 18:00"),
]:
    assert (aviso["descricao"], aviso["severidade"], aviso["fim"]) == (descricao, severidade, fim_aviso)
    assert not aviso["encerrado"]


def cidades(aviso):
    return len(set(aviso["geocodes"].split(",")))


n_dom, n_calor = cidades(temporal_dom), cidades(onda)
assert (n_dom, n_calor) == (2681, 2257)
assert len(temporal_dom["estados"].split(",")) == 14
assert temporal_dom["inicio"] == f"{DIAS[DOM]} 00:00"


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
# No canto a legenda fica mais alta: o RS precisa caber entre o quadro 0 e a legenda.
ABERTURA = (-53.6, -23.2, 5.2) if CANTO else (-53.6, -28.3, 5.7)
AVISO_CALOR = (-46.5, -6.0, 3.9) if CANTO else (-46.5, -10.7, 4.0)
AVISO_DOM = (-51.0, -11.5, 3.3) if CANTO else (-51.0, -15.5, 3.3)
troca_sp = em("f6", "sexta") - .3
INCL = 45
visoes = [
    (0, ABERTURA, INCL),
    (ini("f2"), (-54.6, -28.6, 5.9), INCL),
    (ini("f3"), (-54.6, -28.5, 5.7), INCL),
    (ini("f4"), AVISO_DOM, 0),
    (ini("f5"), AVISO_CALOR, 0),
    (ini("f6"), (-56.1, -14.0, 4.4), 0),
    (troca_sp, (-51.0, -19.6, 4.45), 0),
    (ini("f7"), (-52.5, -12.2, 4.4), 0),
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
    ("RS", "chuva_max", AZUL, -2, fim("f3")),  # quadro 0 já com o RS pintado (ini <= 0: sem fade)
    ("MT", "tmax", VERM, ini("f6"), troca_sp),
    ("SP", "tmax", VERM, troca_sp, fim("f6")),
    ("MT", "raj", AMAR, ini("f7"), fim("f7")),
]:
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    intensidade = (por_uf[uf][medida] - menor) / (maior - menor)
    estados.append({"id": f"{uf}-{medida}", "ini": inicio, "fim": final, "ufs": [uf],
                    "cor": cor, "alfa": round(.38 + .47 * intensidade, 3)})

colunas = [{
    "id": "chuva-acumulada-rs", "ini": -2, "fim": fim("f1"),  # f2 é chuva medida: sem colunas de previsão
    "dados": [{"id": f"chuva-{i}", "p": q["p"], "v": acumulado(q),
               "cor": AMAR if q is oeste_rs else AZUL}
              for i, q in enumerate(G) if q["uf"] == "RS" and acumulado(q) >= 60],
    "escala": 1000, "raio": 22000, "cor": AZUL, "varredura": 0, "brilho": 3.4,
}, {
    "id": "chuva-segunda-rs", "ini": ini("f3"), "fim": fim("f3"),
    "dados": [{"id": f"seg-{i}", "p": q["p"], "v": q["chuva"][SEG],
               "cor": AMAR if q is oeste_rs else AZUL}
              for i, q in enumerate(G) if q["uf"] == "RS" and q["chuva"][SEG] >= 15],
    "escala": 3300, "raio": 22000, "cor": AZUL, "varredura": 0, "brilho": 3.4,
}]


def pino(nome, ponto, inicio, final, sub="Ponto da previsão", haste=28):
    lon, lat = ponto
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": haste}


pinos = [
    # No canto não há espaço para a etiqueta entre o quadro 0 e a coluna amarela: fica só a coluna.
    *([] if CANTO else [pino("Oeste gaúcho", oeste_rs["p"], -2, fim("f1"), "Maior acumulado da grade", 150)]),
    pino("Rosário do Sul", ROSARIO, ini("f2") + .42, fim("f2"), "Chuva medida · Cemaden"),
    pino("Oeste gaúcho", oeste_rs["p"], ini("f3") + .42, fim("f3"), "Segunda 28/12", 150),
    pino("Cuiabá", [-56.10, -15.60], ini("f6") + .42, troca_sp, "Capital"),
    pino("Interior paulista", interior_sp["p"], troca_sp + .42, fim("f6")),
    pino("Mato Grosso", ponto_mt["p"], ini("f7") + .42, fim("f7")),
]


def milhar(valor):
    return f"{valor:,}".replace(",", ".")


hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div style="font:900 44px/1 Inter;color:{OURO};margin-bottom:-6px">MAIS DE</div>
<div class="t1" style="font-size:190px;color:{OURO}">{int(chuva_rs)}<span style="font:900 72px Inter"> MM</span></div>
<div style="font:900 50px/1.08 Inter;margin-top:10px;white-space:nowrap">DE CHUVA NO OESTE GAÚCHO</div>
<div style="font:800 27px/1.1 Inter;margin-top:12px;color:#cfe9ff;white-space:nowrap">PREVISTO ATÉ QUINTA 31/12 · O PIOR CHEGA NA SEGUNDA</div>
<div style="font:400 66px/1.02 'Archivo Black';color:#ff6a5f;margin-top:18px">RIO GRANDE DO SUL,<br>SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, casas=1, final=None):
    instante = em(fid, milhar(valor) if casas == 0 else decimal(valor, casas))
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


def espera(fid, valor, titulo, linha, detalhe, cor):
    """Cartão de texto que segura a tela até o contador da mesma fala entrar."""
    return texto(ini(fid), max(ini(fid), round(em(fid, valor) - 1.1, 3)), titulo, linha, detalhe, cor)


paineis = [
    espera("f2", decimal(chuva_medida), "ROSÁRIO DO SUL · RS", "Já choveu muito", "Cemaden · chuva medida em 24 h", GELO),
    painel("f2", "ROSÁRIO DO SUL · MEDIDO EM 24 H", chuva_medida, "MM", f"Cemaden · leitura de {DATA}"),
    painel("f3", "OESTE GAÚCHO · SEGUNDA 28/12", chuva_seg, "MM",
           f"Previsto no dia · soma de {decimal(chuva_rs)} mm de 26/12 a 01/01"),
    espera("f4", milhar(n_dom), "INMET · DOMINGO 27/12", "Aviso de tempestade", "Perigo potencial · 14 estados", OURO),
    painel("f4", "INMET · DOMINGO 27/12 · 14 ESTADOS", n_dom, "CIDADES", "Aviso de tempestade · vento e granizo", OURO, 0),
    espera("f5", milhar(n_calor), "INMET · ATÉ SEGUNDA 28/12", "Aviso vermelho", "Onda de calor · grande perigo", QUENTE),
    painel("f5", "INMET · ATÉ SEGUNDA 28/12", n_calor, "CIDADES", "Aviso vermelho · onda de calor", QUENTE, 0),
    painel("f6", "CUIABÁ · QUINTA 31/12", calor_mt, "°C", "Máxima prevista", QUENTE, final=troca_sp),
    painel("f6", "INTERIOR DE SP · SEXTA 01/01", calor_sp, "°C", "Máxima prevista no ponto", QUENTE),
    painel("f7", "MATO GROSSO · SEGUNDA 28/12", vento_mt, "KM/H", "Rajada prevista no ponto", OURO),
    {"ini": ini("f8"), "fim": fim("f8"), "k": "SE PREPARE",
     "itens": [{"t": em("f8", "tire"), "txt": "Tire o carro de área que alaga"},
               {"t": em("f8", "atravesse"), "txt": "Evite vias alagadas"},
               {"t": em("f8", "beba"), "txt": "No calor, beba água"}], "borda": OURO},
    texto(ini("f9"), fim("f9"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

imagens = [
    imagem_aviso(temporal_dom, ini("f4"), fim("f4"), (255, 214, 10, 225), (255, 72, 48, 255)),
    imagem_aviso(onda, ini("f5"), fim("f5"), (220, 34, 39, 192), (255, 123, 95, 255)),
]
cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f1"), "html": OM},
    {"ini": ini("f2"), "fim": fim("f2"), "html": f"<b>Cemaden</b> · pluviômetros, leitura de {DATA}"},
    {"ini": ini("f3"), "fim": fim("f3"), "html": OM},
    {"ini": ini("f4"), "fim": fim("f5"), "html": INMET},
    {"ini": ini("f6"), "fim": fim("f7"), "html": OM},
    {"ini": ini("f8"), "fim": fim("f8"), "html": "<b>Defesa Civil</b> · orientações para temporais"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagadas": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "granizo": GELO, "vento": OURO, "vermelho": "#ff6659", "laranja": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"gaúcho", "cuiabá", "paulista", "rio", "grande", "sul", "rosário", "mato", "grosso", "inmet", "cemaden",
         "quinta", "sexta", "domingo", "segunda", "terça", "quarta", "inemaclub"}
LUGAR = {n(lugar) for lugar in LUGAR}


NUM = re.compile(r"\d")
UNIDADES = {"milimetros", "quilometros", "graus", "horas", "cidades", "estados"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 26/12–01/01")
