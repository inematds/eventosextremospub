#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 21/12/2026 para a janela 22/12–28/12.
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
DATA = "21/12/2026"
SEM = "22 A 28/12"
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
DIAS = [(date(2026, 12, 22) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
TER, QUA, QUI, SEX, SAB, DOM, SEG = range(7)

pontos = {tuple(q["p"]): q for q in G}
sul_rs = pontos[-54.0, -31.5]
amazonas = pontos[-61.5, -1.5]
sul_go = pontos[-49.5, -18.0]
oeste_rn = pontos[-37.5, -6.0]
centro_mg = pontos[-43.5, -19.5]
assert all(q["dias"][:7] == DIAS for q in (sul_rs, amazonas, sul_go, oeste_rn, centro_mg))


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_rs, chuva_am = acumulado(sul_rs), acumulado(amazonas)
pico_rs = sul_rs["chuva"][QUI]
calor = sul_go["tmax"][SEG]
vento = oeste_rn["raj"][QUA]
frio = centro_mg["tmin"][QUI]
assert chuva_rs == semana["chuva_acumulada_top"][0][0] == 184.4
assert pico_rs == max(sul_rs["chuva"][:7]) == 62.4
assert chuva_am == 100.1 and amazonas["chuva"][SEX] == max(amazonas["chuva"][:7])
assert calor == semana["calor_top"][0][0] == 42.5
assert vento == semana["rajada_top"][0][0] == 69.5
assert frio == semana["frio_top"][0][0] == 15.6

avisos = {a["id"]: a for a in json.loads((B / "inmet_avisos_ativos.json").read_text())["futuro"]}
laranja, amarelo = (avisos[i] for i in (56793, 56795))
for aviso, dia, nivel in ((laranja, TER, "Perigo"), (amarelo, QUA, "Perigo Potencial")):
    assert aviso["descricao"] == "Tempestade" and aviso["severidade"] == nivel
    assert aviso["inicio"] == f"{DIAS[dia]} 00:00" and aviso["fim"] == f"{DIAS[dia]} 23:59"
    assert not aviso["encerrado"]
municipios = len(set(laranja["geocodes"].split(",")))
assert municipios == 831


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
ABERTURA = (-53.8, -23.9 if CANTO else -25.1, 4.25)
QUARTA_AVISO = em("f2", "quarta")
PICO_RS = max(ini("f3"), em("f3", "62,4") - 1)
visoes = [
    (0, ABERTURA, 0),
    (QUARTA_AVISO, PANORAMA, 0),
    (ini("f3"), (-54.5, -30.1, 4.4), 16),
    (ini("f4"), (-60.8, -2.2, 4.55), 12),
    (ini("f5"), (-49.9, -17.3, 4.45), 12),
    (ini("f6"), (-37.8, -5.7, 4.7), 10),
    (ini("f7"), (-43.9, -19.2, 4.45), 12),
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
for nome, ufs, medida, cor, inicio, final in [
    ("chuva-rs", ["RS"], "chuva_max", AZUL, ini("f3"), fim("f3")),
    ("chuva-am", ["AM"], "chuva_max", AZUL, ini("f4"), fim("f4")),
    ("calor-go", ["GO"], "tmax", VERM, ini("f5"), fim("f5")),
    ("vento-rn", ["RN"], "raj", AMAR, ini("f6"), fim("f6")),
    ("min-mg", ["MG"], "tmin", AZUL, ini("f7"), fim("f7")),
    ("chuva-br", [uf for uf, dados in por_uf.items() if dados["chuva_max"] >= 65],
     "chuva_max", AZUL, ini("f8"), DUR),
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
    ("semana-rs", "RS", sul_rs, None, 60, ini("f3"), PICO_RS, 1040),
    ("quinta-rs", "RS", sul_rs, QUI, 14, PICO_RS, fim("f3"), 1650),
    ("semana-am", "AM", amazonas, None, 36, ini("f4"), fim("f4"), 950),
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
    pino("Sul do RS", sul_rs, ini("f3") + .42, fim("f3")),
    {**pino("Ponto no Amazonas", amazonas, ini("f4") + .42, fim("f4")), "h": 82},
    {**pino("Manaus", {"p": [-60.02, -3.12]}, ini("f4") + .42, fim("f4")),
     "sub": "Referência geográfica"},
    pino("Sul de Goiás", sul_go, ini("f5") + .42, fim("f5")),
    pino("Oeste potiguar", oeste_rn, ini("f6") + .42, fim("f6")),
    pino("Centro de Minas", centro_mg, ini("f7") + .42, fim("f7")),
]

hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div class="t1" style="font-size:182px;color:{OURO}">{municipios}<span style="font:900 57px Inter"> MUNICÍPIOS</span></div>
<div style="font:900 49px/1.08 Inter;margin-top:10px">TEMPORAL AMANHÃ · SUL E MS</div>
<div style="font:800 29px/1.1 Inter;margin-top:12px;color:#ffe2c2">AVISO LARANJA · INMET · TERÇA 22/12</div>
<div style="font:400 86px/1 'Archivo Black';color:#ff6a5f;margin-top:18px">SE PREPARE</div>""",
}]


def painel(fid, titulo, valor, unid, detalhe, cor=GELO, inicio=None, final=None):
    instante = em(fid, decimal(valor))
    return {
        "ini": max(ini(fid) if inicio is None else inicio, round(instante - 1.1, 3)),
        "fim": fim(fid) if final is None else final,
        "k": titulo,
        "contador": {"de": 0, "ate": valor, "dec": 1, "ini": round(instante - 1, 3),
                     "dur": 1.0, "cor": cor, "unid": unid},
        "l": detalhe, "borda": cor,
    }


def texto(inicio, final, titulo, linha, detalhe="", borda=LARANJA):
    return {"ini": inicio, "fim": final, "k": titulo,
            "itens": [{"t": inicio, "txt": linha}], "l": detalhe, "borda": borda}


paineis = [
    texto(ini("f2"), QUARTA_AVISO, "INMET · TER 22/12", "Risco de granizo",
          "Aviso laranja · Sul e Mato Grosso do Sul"),
    texto(QUARTA_AVISO, fim("f2"), "INMET · QUA 23/12", "Aviso amarelo",
          "Tempestade em áreas do Acre ao Rio Grande do Sul", OURO),
    painel("f3", "SUL GAÚCHO · 22 A 28/12", chuva_rs, "MM",
           "Acumulado previsto no ponto", final=PICO_RS),
    painel("f3", "SUL GAÚCHO · QUI 24/12", pico_rs, "MM",
           "Chuva prevista na véspera de Natal", inicio=PICO_RS),
    painel("f4", "AMAZONAS · 22 A 28/12", chuva_am, "MM",
           "Acumulado previsto no ponto · pico na sexta, 25/12"),
    painel("f5", "SUL DE GOIÁS · SEG 28/12", calor, "°C", "Máxima prevista no ponto", QUENTE),
    painel("f6", "OESTE POTIGUAR · QUA 23/12", vento, "KM/H", "Rajada máxima prevista no ponto", OURO),
    painel("f7", "CENTRO DE MINAS · QUI 24/12", frio, "°C", "Mínima prevista no ponto"),
    {"ini": ini("f8"), "fim": fim("f8"), "k": "ANTES DE PEGAR A ESTRADA",
     "itens": [{"t": em("f8", "Confira"), "txt": "Confira os avisos"},
               {"t": em("f8", "mude"), "txt": "Se alagar, mude o trajeto"}], "borda": OURO},
    texto(ini("f9"), fim("f9"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

imagens = [
    imagem_aviso(laranja, -2, QUARTA_AVISO, (245, 113, 26, 204), (255, 211, 112, 255)),
    imagem_aviso(amarelo, QUARTA_AVISO, fim("f2"), (246, 173, 28, 179), (255, 225, 119, 255)),
]
cta = {"ini": ini("f10"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": fim("f7"), "html": OM},
    {"ini": ini("f8"), "fim": fim("f8"), "html": "<b>Defesa Civil</b> · orientações para alagamentos"},
    {"ini": ini("f9"), "fim": DUR, "html": f"{OM} · Destaques de chuva por UF"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagadas": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"gaúcho", "amazonas", "manaus", "goiás", "potiguar", "minas", "inmet",
         "amanhã", "terça", "quarta", "quinta", "sexta", "segunda", "natal", "inemaclub"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 22/12–28/12")
