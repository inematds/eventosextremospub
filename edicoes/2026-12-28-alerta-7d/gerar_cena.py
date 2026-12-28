#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 28/12/2026 para a janela 29/12–04/01.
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
DATA = "28/12/2026"
SEM = "29/12 A 04/01"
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
DIAS = [(date(2026, 12, 29) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
TER, QUA, QUI, SEX, SAB, DOM, SEG = range(7)
assert [date.fromisoformat(x).weekday() for x in DIAS] == [1, 2, 3, 4, 5, 6, 0]

pontos = {tuple(q["p"]): q for q in G}
sul_rs = pontos[-54.0, -31.5]
oeste_ba = pontos[-43.5, -13.5]
leste_ms = pontos[-52.5, -21.0]
sudoeste_am = pontos[-70.5, -4.5]
assert all(q["dias"][:7] == DIAS for q in (sul_rs, oeste_ba, leste_ms, sudoeste_am))
assert [q["uf"] for q in (sul_rs, oeste_ba, leste_ms, sudoeste_am)] == ["RS", "BA", "MS", "AM"]


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_am = acumulado(sudoeste_am)
calor_ba = oeste_ba["tmax"][QUA]
rajada_rs = sul_rs["raj"][QUA]
assert chuva_am == semana["chuva_acumulada_top"][0][0] == 147.7
assert calor_ba == semana["calor_top"][0][0] == 41.2
assert rajada_rs == semana["rajada_top"][0][0] == 90.7
assert leste_ms["tmax"][TER] < 40 and min(leste_ms["tmax"][QUA:SEX + 1]) > 40 and leste_ms["tmax"][SAB] < 40

brutos = json.loads((B / "inmet_avisos_ativos.json").read_text())
avisos = {a["id"]: a for grupo in ("hoje", "futuro") for a in brutos[grupo]}
onda_qua, onda_ter, laranja_ter, laranja_qua = (avisos[x] for x in (56904, 56876, 56896, 56902))
for aviso, descricao, severidade, inicio_aviso, fim_aviso in [
    (onda_qua, "Onda de Calor", "Grande Perigo", f"{DIAS[QUA]} 00:00", f"{DIAS[QUA]} 23:59"),
    (onda_ter, "Onda de Calor", "Grande Perigo", "2026-12-27 08:45", f"{DIAS[TER]} 23:59"),
    (laranja_ter, "Tempestade", "Perigo", f"{DIAS[TER]} 00:00", f"{DIAS[TER]} 23:59"),
    (laranja_qua, "Tempestade", "Perigo", f"{DIAS[QUA]} 00:00", f"{DIAS[QUA]} 23:59"),
]:
    assert (aviso["descricao"], aviso["severidade"], aviso["inicio"], aviso["fim"]) == (descricao, severidade, inicio_aviso, fim_aviso)
    assert not aviso["encerrado"]
assert "queda de granizo" in laranja_ter["riscos"][0]
assert laranja_qua["estados"] == "Rio Grande do Sul"
CIDADES = {"São Paulo": ("SP", [-46.63, -23.55]), "Rio de Janeiro": ("RJ", [-43.2, -22.9]),
           "Belo Horizonte": ("MG", [-43.94, -19.92]), "Brasília": ("DF", [-47.9, -15.8]),
           "Cuiabá": ("MT", [-56.1, -15.6])}
# Compara o nome inteiro: "Rio Branco" não pode casar com "Visconde do Rio Branco".
nomes = {x.split(" (")[0].strip() for x in onda_qua["municipios"].split(",")}
assert all(f"{c} - {uf}" in nomes for c, (uf, _) in CIDADES.items())


def cidades(aviso):
    return len(set(aviso["geocodes"].split(",")))


n_calor, n_calor_ter, n_lar, n_lar_qua = (cidades(a) for a in (onda_qua, onda_ter, laranja_ter, laranja_qua))
assert (n_calor, n_calor_ter, n_lar, n_lar_qua) == (2387, 1940, 501, 275)
assert laranja_ter["municipios"].count(" - RS (") == 440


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
ABERTURA = (-48.4, -5.8, 4.1) if CANTO else (-48.4, -14.0, 4.5)
CAPITAIS = (-49.2, -15.2, 5.1) if CANTO else (-49.2, -16.6, 5.1)
SUL = (-53.0, -28.0, 5.2) if CANTO else (-53.0, -28.6, 5.3)
INCL = 45
visoes = [
    (0, ABERTURA, 0),
    (ini("f2"), CAPITAIS, 0),
    (ini("f3"), (-44.5, -12.6, 4.8), 0),
    (ini("f4"), (-53.6, -19.6, 5.0), 0),
    (ini("f5"), SUL, 0),
    (ini("f6"), (-53.6, -29.6, 5.6), 0),
    (ini("f7"), (-54.2, -20.2, 4.9), 0),
    (ini("f8"), (-67.0, -5.0, 4.7), INCL),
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
for uf, medida, cor, inicio, final in [
    ("BA", "tmax", VERM, ini("f3"), fim("f3")),
    ("MS", "tmax", VERM, ini("f4"), fim("f4")),
    ("MS", "chuva_max", AZUL, ini("f7"), fim("f7")),
    ("AM", "chuva_max", AZUL, ini("f8"), fim("f8")),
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
} for uf, fid, alvo in (("AM", "f8", sudoeste_am),)]


def pino(nome, ponto, inicio, final, sub="Ponto da previsão", haste=28):
    lon, lat = ponto
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": haste}


pinos = [
    # SP, Rio e BH são vizinhas: hastes diferentes para as etiquetas não se cobrirem.
    *[pino(nome, p, em("f2", nome.split()[-1]) - .6, fim("f2"), "Alerta vermelho", h)
      for (nome, (uf, p)), h in zip(CIDADES.items(), (20, 60, 40, 40, 40))],
    pino("Oeste da Bahia", oeste_ba["p"], ini("f3") + .42, fim("f3"), "Quarta 30/12", 60),
    pino("Leste de MS", leste_ms["p"], ini("f4") + .42, fim("f4"), "Quarta a sexta", 60),
    pino("Sul gaúcho", sul_rs["p"], ini("f6") + .42, fim("f6"), "Quarta 30/12", 60),
    pino("Sudoeste do Amazonas", sudoeste_am["p"], ini("f8") + .42, fim("f8"), "Soma até 04/01", 150),
]


def milhar(valor):
    return f"{valor:,}".replace(",", ".")


hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div class="t1" style="font-size:176px;color:{OURO}">{milhar(n_calor)}<span style="font:900 66px Inter"> CIDADES</span></div>
<div style="font:900 50px/1.08 Inter;margin-top:10px;white-space:nowrap">EM ALERTA VERMELHO DE CALOR</div>
<div style="font:900 50px/1.08 Inter;margin-top:6px;color:#ffd9b0;white-space:nowrap">NA QUARTA, 30/12</div>
<div style="font:400 58px/1.02 'Archivo Black';color:#ff6a5f;margin-top:18px">A SUA CIDADE<br>ESTÁ NA LISTA?</div>""",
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
    painel("f2", "INMET · ATÉ AMANHÃ, 29/12", n_calor_ter, "CIDADES", "Alerta vermelho · onda de calor", QUENTE, 0,
           final=em("f2", "quarta") - .1),
    {"ini": em("f2", "quarta") - .1, "fim": fim("f2"), "k": "INMET · QUARTA 30/12",
     "contador": {"de": n_calor_ter, "ate": n_calor, "dec": 0, "ini": em("f2", "quarta"), "dur": 1.0,
                  "cor": QUENTE, "unid": "CIDADES"},
     "l": "O alerta vermelho cresce · onda de calor", "borda": QUENTE},
    espera("f3", decimal(calor_ba), "QUARTA 30/12", "O pico do calor", "Oeste da Bahia", QUENTE),
    painel("f3", "OESTE DA BAHIA · QUARTA 30/12", calor_ba, "°C", "Máxima prevista no ponto", QUENTE),
    {"ini": ini("f4"), "fim": fim("f4"), "k": "LESTE DE MS · MÁXIMA PREVISTA",
     "itens": [{"t": ini("f4") + i * .5, "txt": f'{dia}: {decimal(leste_ms["tmax"][d])} °C'}
               for i, (dia, d) in enumerate((("Quarta 30/12", QUA), ("Quinta 31/12", QUI), ("Sexta 01/01", SEX)))],
     "borda": QUENTE},
    espera("f5", str(n_lar), "INMET · AMANHÃ, 29/12", "Alerta laranja", "Tempestade com granizo", LARANJA),
    painel("f5", "INMET · AMANHÃ, 29/12", n_lar, "CIDADES", "Alerta laranja · 440 no Rio Grande do Sul", LARANJA, 0),
    espera("f6", decimal(rajada_rs), "INMET · QUARTA 30/12", "Alerta laranja", f"Tempestade em {n_lar_qua} cidades gaúchas", LARANJA),
    painel("f6", "SUL GAÚCHO · QUARTA 30/12", rajada_rs, "KM/H", "Rajada máxima prevista no ponto", LARANJA),
    texto(ini("f7"), fim("f7"), "QUINTA 31/12 · MATO GROSSO DO SUL", "Tempestade na véspera", "Frente fria · previsão do Cemtec", GELO),
    espera("f8", decimal(chuva_am), "SUDOESTE DO AMAZONAS", "Chuva todo dia", "Terça 29/12 a segunda 04/01", GELO),
    painel("f8", "SUDOESTE DO AM · ATÉ 04/01", chuva_am, "MM", "Soma prevista no ponto em 7 dias"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "SE PREPARE",
     "itens": [{"t": em("f9", "beba"), "txt": "Beba água"},
               {"t": em("f9", "evite"), "txt": "Evite sol das 10h às 16h"},
               {"t": em("f9", "carro"), "txt": "Carro longe de árvore"}], "borda": OURO},
    texto(ini("f10"), fim("f10"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

VERMELHO, BORDA_V = (220, 34, 39, 205), (255, 123, 95, 255)
LARAN, BORDA_L = (255, 112, 20, 215), (255, 214, 10, 255)
cresce = em("f2", "quarta")
imagens = [
    imagem_aviso(onda_qua, -2, fim("f1"), VERMELHO, BORDA_V),  # já pintado no quadro 0
    imagem_aviso(onda_ter, ini("f2"), cresce, VERMELHO, BORDA_V),
    imagem_aviso(onda_qua, cresce, fim("f2"), VERMELHO, BORDA_V),
    imagem_aviso(onda_qua, ini("f9"), fim("f9"), VERMELHO, BORDA_V),
    imagem_aviso(laranja_ter, ini("f5"), fim("f5"), LARAN, BORDA_L),
    imagem_aviso(laranja_qua, ini("f6"), fim("f6"), LARAN, BORDA_L),
]
cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": fim("f4"), "html": OM},
    {"ini": ini("f5"), "fim": fim("f5"), "html": INMET},
    {"ini": ini("f6"), "fim": fim("f6"), "html": f"<b>INMET</b> e <b>Open-Meteo</b> · lidos em {DATA}"},
    {"ini": ini("f7"), "fim": fim("f7"), "html": f"<b>Cemtec/MS</b> · previsão de {DATA}"},
    {"ini": ini("f8"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil</b> e <b>INMET</b> · orientações"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagada": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "granizo": GELO, "vento": OURO, "vermelho": "#ff6659", "laranja": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"sul", "gaúcho", "gaúchas", "bahia", "mato", "grosso", "amazonas", "são", "paulo", "rio", "janeiro", "belo", "horizonte",
         "brasília", "cuiabá", "amanhã", "inmet", "quinta", "sexta", "quarta", "inemaclub"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 29/12–04/01")
