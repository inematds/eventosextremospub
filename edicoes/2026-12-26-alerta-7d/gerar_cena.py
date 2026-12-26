#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 26/12/2026 para a janela 27/12–02/01.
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
DATA = "26/12/2026"
SEM = "27/12 A 02/01"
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
DIAS = [(date(2026, 12, 27) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
DOM, SEG, TER, QUA, QUI, SEX, SAB = range(7)
assert [date.fromisoformat(x).weekday() for x in DIAS] == [6, 0, 1, 2, 3, 4, 5]

pontos = {tuple(q["p"]): q for q in G}
oeste_rs = pontos[-57.0, -30.0]
interior_sp = pontos[-51.0, -21.0]
oeste_ac = pontos[-73.5, -7.5]
assert all(q["dias"][:7] == DIAS for q in (oeste_rs, interior_sp, oeste_ac))


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_rs, chuva_ac = acumulado(oeste_rs), acumulado(oeste_ac)
calor_sp = interior_sp["tmax"][QUI]
assert chuva_rs == semana["chuva_acumulada_top"][0][0] == 200.8
# "volta na segunda ... até quarta": só chove nesses três dias no ponto.
assert [i for i, v in enumerate(oeste_rs["chuva"][:7]) if v > 0] == [SEG, TER, QUA]
assert chuva_ac == semana["chuva_acumulada_top"][1][0] == 168.5
assert calor_sp == semana["calor_top"][0][0] == 42.8

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
laranja, temporal_seg, onda = (avisos[x] for x in (56870, 56850, 56826))
for aviso, descricao, severidade, inicio_aviso, fim_aviso in [
    (laranja, "Tempestade", "Perigo", f"{DIAS[DOM]} 11:00", f"{DIAS[DOM]} 23:59"),
    (temporal_seg, "Tempestade", "Perigo Potencial", f"{DIAS[SEG]} 00:00", f"{DIAS[SEG]} 23:59"),
    (onda, "Onda de Calor", "Grande Perigo", "2026-12-23 12:25", f"{DIAS[SEG]} 18:00"),
]:
    assert (aviso["descricao"], aviso["severidade"], aviso["inicio"], aviso["fim"]) == (descricao, severidade, inicio_aviso, fim_aviso)
    assert not aviso["encerrado"]
assert "ventos intensos (60-100 km/h), e queda de granizo" in laranja["riscos"][0]
CIDADES = {"Curitiba": ("PR", [-49.27, -25.43]), "Cascavel": ("PR", [-53.46, -24.96]),
           "Joinville": ("SC", [-48.85, -26.30]), "Blumenau": ("SC", [-49.07, -26.92])}
assert all(f"{c} - {uf} (" in laranja["municipios"] for c, (uf, _) in CIDADES.items())


def cidades(aviso):
    return len(set(aviso["geocodes"].split(",")))


n_lar, n_seg, n_calor = cidades(laranja), cidades(temporal_seg), cidades(onda)
assert (n_lar, n_seg, n_calor) == (553, 1526, 2257)
assert len(laranja["estados"].split(",")) == len(temporal_seg["estados"].split(",")) == 5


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
# No canto a legenda fica mais alta: PR e SC precisam caber entre o quadro 0 e a legenda.
ABERTURA = (-51.4, -20.9, 5.2) if CANTO else (-51.4, -25.6, 5.75)
AREA = (-51.0, -25.3, 5.6) if CANTO else (-51.0, -25.3, 5.8)
AVISO_SEG = (-53.0, -25.0, 4.55) if CANTO else (-53.0, -26.0, 4.65)
AVISO_CALOR = (-46.5, -6.0, 3.9) if CANTO else (-46.5, -10.7, 4.0)
INCL = 45
visoes = [
    (0, ABERTURA, 0),
    (ini("f2"), AREA, 0),
    (ini("f3"), (-54.6, -28.5, 5.7), INCL),
    (ini("f4"), AVISO_SEG, 0),
    (ini("f5"), AVISO_CALOR, 0),
    (ini("f6"), (-51.0, -19.6, 4.45), 0),
    (ini("f7"), (-70.0, -7.8, 5.0), INCL),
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
    ("RS", "chuva_max", AZUL, ini("f3"), fim("f3")),
    ("SP", "tmax", VERM, ini("f6"), fim("f6")),
    ("AC", "chuva_max", AZUL, ini("f7"), fim("f7")),
]:
    extremos = [dados[medida] for dados in por_uf.values()]
    menor, maior = min(extremos), max(extremos)
    intensidade = (por_uf[uf][medida] - menor) / (maior - menor)
    estados.append({"id": f"{uf}-{medida}", "ini": inicio, "fim": final, "ufs": [uf],
                    "cor": cor, "alfa": round(.38 + .47 * intensidade, 3)})

colunas = [{
    "id": f"chuva-{uf}", "ini": ini(fid), "fim": fim(fid),
    "dados": [{"id": f"{uf}-{i}", "p": q["p"], "v": acumulado(q), "cor": AMAR if q is alvo else AZUL}
              for i, q in enumerate(G) if q["uf"] == uf and acumulado(q) >= 60],
    "escala": 1300, "raio": 22000, "cor": AZUL, "varredura": 0, "brilho": 3.4,
} for uf, fid, alvo in (("RS", "f3", oeste_rs), ("AC", "f7", oeste_ac))]


def pino(nome, ponto, inicio, final, sub="Ponto da previsão", haste=28):
    lon, lat = ponto
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": haste}


pinos = [
    # Joinville e Blumenau são vizinhas: hastes diferentes para as etiquetas não se cobrirem.
    *[pino(nome, p, em("f2", nome) - .3, fim("f2"), f"Alerta laranja · {uf}", h)
      for (nome, (uf, p)), h in zip(CIDADES.items(), (120, 60, 60, 20))],
    pino("Oeste gaúcho", oeste_rs["p"], ini("f3") + .42, fim("f3"), "Soma até quarta 30/12", 150),
    pino("Interior paulista", interior_sp["p"], ini("f6") + .42, fim("f6"), "Quinta 31/12"),
    pino("Extremo oeste do Acre", oeste_ac["p"], ini("f7") + .42, fim("f7"), "Soma até sábado 02/01", 150),
]


def milhar(valor):
    return f"{valor:,}".replace(",", ".")


hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div class="t1" style="font-size:190px;color:{OURO}">{n_lar}<span style="font:900 72px Inter"> CIDADES</span></div>
<div style="font:900 50px/1.08 Inter;margin-top:10px;white-space:nowrap">EM ALERTA LARANJA AMANHÃ</div>
<div style="font:800 27px/1.1 Inter;margin-top:12px;color:#ffd9b0;white-space:nowrap">TEMPESTADE · VENTO DE ATÉ 100 KM/H · GRANIZO</div>
<div style="font:400 58px/1.02 'Archivo Black';color:#ff6a5f;margin-top:18px">PARANÁ E SANTA<br>CATARINA, SE PREPAREM</div>""",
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
    espera("f2", "100", "INMET · DOMINGO 27/12", "Alerta laranja", "Tempestade · das 11h às 23h59", LARANJA),
    painel("f2", "DOMINGO 27/12 · VENTO DE ATÉ", 100, "KM/H", "Alerta laranja do INMET · granizo", LARANJA, 0),
    espera("f3", decimal(chuva_rs), "OESTE GAÚCHO", "A chuva volta", "Segunda 28/12 a quarta 30/12", GELO),
    painel("f3", "OESTE GAÚCHO · ATÉ QUARTA 30/12", chuva_rs, "MM", "Soma prevista no ponto, a partir de segunda"),
    espera("f4", milhar(n_seg), "INMET · SEGUNDA 28/12", "Aviso de tempestade", "Perigo potencial · 5 estados", OURO),
    painel("f4", "INMET · SEGUNDA 28/12 · 5 ESTADOS", n_seg, "CIDADES", "Aviso de tempestade · vento e granizo", OURO, 0),
    espera("f5", milhar(n_calor), "INMET · ATÉ SEGUNDA 28/12", "Aviso vermelho", "Onda de calor · grande perigo", QUENTE),
    painel("f5", "INMET · ATÉ SEGUNDA 28/12", n_calor, "CIDADES", "Aviso vermelho · onda de calor", QUENTE, 0),
    espera("f6", decimal(calor_sp), "ÚLTIMO DIA DO ANO", "O calor dispara", "Quinta 31/12", QUENTE),
    painel("f6", "INTERIOR DE SP · QUINTA 31/12", calor_sp, "°C", "Máxima prevista no ponto", QUENTE),
    espera("f7", decimal(chuva_ac), "EXTREMO OESTE DO ACRE", "Chuva todo dia", "Domingo 27/12 a sábado 02/01", GELO),
    painel("f7", "OESTE DO ACRE · ATÉ SÁBADO 02/01", chuva_ac, "MM", "Soma prevista no ponto em 7 dias"),
    {"ini": ini("f8"), "fim": fim("f8"), "k": "SE PREPARE",
     "itens": [{"t": em("f8", "recolha"), "txt": "Recolha o que voa"},
               {"t": em("f8", "carro"), "txt": "Carro longe de árvore"},
               {"t": em("f8", "atravesse"), "txt": "Evite rua alagada"}], "borda": OURO},
    texto(ini("f9"), fim("f9"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

imagens = [
    imagem_aviso(laranja, -2, fim("f2"), (255, 112, 20, 215), (255, 214, 10, 255)),  # já pintado no quadro 0
    imagem_aviso(temporal_seg, ini("f4"), fim("f4"), (255, 214, 10, 205), (255, 72, 48, 255)),
    imagem_aviso(onda, ini("f5"), fim("f5"), (220, 34, 39, 192), (255, 123, 95, 255)),
]
cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": fim("f3"), "html": OM},
    {"ini": ini("f4"), "fim": fim("f5"), "html": INMET},
    {"ini": ini("f6"), "fim": fim("f7"), "html": OM},
    {"ini": ini("f8"), "fim": fim("f8"), "html": "<b>Defesa Civil</b> · orientações para temporais"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagada": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "granizo": GELO, "vento": OURO, "vermelho": "#ff6659", "laranja": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"gaúcho", "paraná", "santa", "catarina", "curitiba", "cascavel", "joinville", "blumenau", "acre", "amanhã", "paulista", "rio", "grande", "sul", "rosário", "mato", "grosso", "inmet", "cemaden",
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 27/12–02/01")
