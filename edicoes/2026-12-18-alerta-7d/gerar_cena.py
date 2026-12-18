#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 18/12/2026 para a janela 19/12–25/12.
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
DATA = "18/12/2026"
SEM = "19 A 25/12"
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
R = json.loads((AQUI / "om/prev15_resumo.json").read_text())
G = json.loads((AQUI / "om/prev15_grade.json").read_text())["pts"]
semana = R["grade"]["semana"]
por_uf = semana["por_uf"]
DIAS = [(date(2026, 12, 19) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
SAB, DOM, SEG, TER, QUA, QUI, SEX = range(7)

pontos = {tuple(q["p"]): q for q in G}
sul_rs = pontos[-54.0, -31.5]
norte_ap = pontos[-51.0, 3.0]
norte_mg = pontos[-43.5, -15.0]
oeste_rs = pontos[-57.0, -30.0]
centro_mg = pontos[-43.5, -19.5]
assert all(q["dias"][:7] == DIAS for q in (sul_rs, norte_ap, norte_mg, oeste_rs, centro_mg))


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_rs, chuva_ap = acumulado(sul_rs), acumulado(norte_ap)
pico_rs = sul_rs["chuva"][QUI]
calor = norte_mg["tmax"][QUI]
vento = oeste_rs["raj"][QUI]
frio = centro_mg["tmin"][SEX]
assert chuva_rs == semana["chuva_acumulada_top"][0][0] == 186.5
assert pico_rs == max(sul_rs["chuva"][:7]) == 71.4
assert chuva_ap == 119.3 and norte_ap["chuva"][QUA] == max(norte_ap["chuva"][:7])
assert calor == semana["calor_top"][0][0] == 41.2
assert vento == semana["rajada_top"][0][0] == 68.4
assert frio == semana["frio_top"][0][0] == 15.2

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
tempestade_sab, tempestade_dom, aviso_calor = (avisos[i] for i in (56764, 56765, 56750))
for aviso, dia, nivel in ((tempestade_sab, SAB, "Perigo"), (tempestade_dom, DOM, "Perigo Potencial")):
    assert aviso["descricao"] == "Tempestade" and aviso["severidade"] == nivel
    assert aviso["inicio"] == f"{DIAS[dia]} 00:00" and aviso["fim"] == f"{DIAS[dia]} 23:59"
    assert not aviso["encerrado"]
assert aviso_calor["descricao"] == "Onda de Calor" and aviso_calor["severidade"] == "Grande Perigo"
assert aviso_calor["fim"] == f"{DIAS[SAB]} 23:59" and not aviso_calor["encerrado"]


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
ABERTURA = (-54.7, -24.2, 4.8) if CANTO else (-54.7, -30.3, 4.8)
CALOR_OFICIAL = em("f6", "Já")
visoes = [
    (0, ABERTURA, 17),
    (ini("f2"), (-54.8, -29.0, 4.6), 22),
    (ini("f3"), (-53.6, -25.1, 4.15), 0),
    (ini("f4"), (-51.8, -22.4, 4.0), 0),
    (ini("f5"), (-51.0, 2.2, 4.85), 17),
    (ini("f6"), (-43.5, -15.5, 4.75), 12),
    (CALOR_OFICIAL, (-44.9, -12.0, 4.0), 0),
    (ini("f7"), (-56.8, -29.3, 4.7), 14),
    (ini("f8"), (-43.5, -18.7, 4.75), 12),
    (ini("f9"), PANORAMA, 0),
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
    ("chuva-rs", ["RS"], "chuva_max", VERM, -2, fim("f2")),
    ("chuva-ap", ["AP"], "chuva_max", AZUL, ini("f5"), fim("f5")),
    ("calor-mg", ["MG"], "tmax", VERM, ini("f6"), CALOR_OFICIAL),
    ("vento-rs", ["RS"], "raj", AMAR, ini("f7"), fim("f7")),
    ("min-mg", ["MG"], "tmin", AZUL, ini("f8"), fim("f8")),
    ("chuva-br", [uf for uf, dados in por_uf.items() if dados["chuva_max"] >= 65],
     "chuva_max", AZUL, ini("f9"), DUR),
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
    ("semana-rs", "RS", sul_rs, None, 60, -2, fim("f1"), 1040),
    ("quinta-rs", "RS", sul_rs, QUI, 14, ini("f2"), fim("f2"), 1650),
    ("semana-ap", "AP", norte_ap, None, 36, ini("f5"), fim("f5"), 950),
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
    pino("Sul do RS", sul_rs, -2, fim("f2")),
    pino("Norte do Amapá", norte_ap, ini("f5") + .35, fim("f5")),
    pino("Norte de Minas", norte_mg, ini("f6") + .35, CALOR_OFICIAL),
    pino("Oeste do RS", oeste_rs, ini("f7") + .35, fim("f7")),
    pino("Centro de Minas", centro_mg, ini("f8") + .35, fim("f8")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f'''
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 66px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div style="font:900 43px/1 Inter;color:{OURO}">ATÉ</div>
<div class="t1" style="font-size:178px;color:{OURO}">{decimal(chuva_rs)}<span style="font-size:73px"> MM</span></div>
<div style="font:900 49px/1.06 Inter;margin-top:10px">SUL DO RS ATÉ O NATAL</div>
<div style="font:800 28px/1.1 Inter;margin-top:10px;color:#e3edf7">CHUVA PREVISTA EM UM PONTO · OPEN-METEO</div>
<div style="font:400 92px/1 'Archivo Black';color:#ff6a5f;margin-top:22px">SE PREPARE</div>''',
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, final=None):
    instante = em(fid, decimal(valor))
    return {
        "ini": max(ini(fid), instante - 1.28), "fim": fim(fid) if final is None else final,
        "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": 1, "ini": round(instante - 1, 3),
                     "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


def texto(inicio, final, titulo, linha, detalhe="", borda=LARANJA):
    return {"ini": inicio, "fim": final, "k": titulo,
            "itens": [{"t": inicio, "txt": linha}], "l": detalhe, "borda": borda}


paineis = [
    painel("f2", "SUL DO RS · QUI 24/12", pico_rs, "MM",
           "Chuva prevista no ponto na véspera de Natal"),
    texto(ini("f3"), fim("f3"), "INMET · SÁB 19/12", "Tempestade · aviso laranja",
          "Áreas de RS, SC, PR, MS e SP · pode cair granizo"),
    texto(ini("f4"), fim("f4"), "INMET · DOM 20/12", "Tempestade · aviso amarelo",
          "Áreas de GO, MG, PR, SC, SP, MS, RS e RJ", OURO),
    painel("f5", "NORTE DO AP · 19 A 25/12", chuva_ap, "MM",
           "Acumulado previsto no ponto · pico na quarta, 23/12"),
    painel("f6", "NORTE DE MG · QUI 24/12", calor, "°C", "Máxima prevista no ponto",
           "#ff6659", final=CALOR_OFICIAL),
    texto(CALOR_OFICIAL, fim("f6"), "INMET · ATÉ SÁB 19/12",
          "Onda de calor · aviso vermelho", "Áreas de BA, TO, PI, MG e GO", "#ff6659"),
    painel("f7", "OESTE DO RS · QUI 24/12", vento, "KM/H",
           "Rajada máxima prevista no ponto", OURO),
    painel("f8", "CENTRO DE MG · SEX 25/12", frio, "°C", "Mínima prevista no ponto"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "ANTES DE PEGAR A ESTRADA",
     "itens": [{"t": em("f9", "Confira"), "txt": "Confira os avisos"},
               {"t": em("f9", "mude"), "txt": "Se alagar, mude a rota"}], "borda": OURO},
    texto(ini("f10"), fim("f10"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

imagens = [
    imagem_aviso(tempestade_sab, ini("f3"), fim("f3"), (249, 126, 37, 196), (255, 199, 130, 255)),
    imagem_aviso(tempestade_dom, ini("f4"), fim("f4"), (246, 173, 28, 179), (255, 225, 119, 255)),
    imagem_aviso(aviso_calor, CALOR_OFICIAL, fim("f6"), (233, 50, 48, 203), (255, 171, 156, 255)),
]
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
    {"ini": ini("f10"), "fim": DUR, "html": f"{OM} · Destaques de chuva por UF"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagadas": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"gaúcho", "amapá", "minas", "inmet", "quarta", "sexta", "sábado",
         "domingo", "quinta", "natal", "inemaclub"}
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


C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo": 640 if CANTO else 820, "padding_topo": 150,
 "duracao": DUR,"marca":"INEMA · CLIMA","selo":f"ALERTA · {SEM}","camera":camera,"sat":SAT,"imagens":imagens,"estados":estados,"colunas":colunas,"pinos":pinos,"hero":hero,"paineis":paineis,"cta":cta,"fontes":fontes,"legenda":legenda}
(AQUI/"cena.js").write_text("window.CENA="+json.dumps(C,ensure_ascii=False)+";")
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 19/12–25/12")
