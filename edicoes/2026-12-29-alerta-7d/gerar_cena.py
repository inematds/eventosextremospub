#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 29/12/2026 para a janela 30/12–05/01.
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
DATA = "29/12/2026"
SEM = "30/12 A 05/01"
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
DIAS = [(date(2026, 12, 30) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
QUA, QUI, SEX, SAB, DOM, SEG, TER = range(7)
assert [date.fromisoformat(x).weekday() for x in DIAS] == [2, 3, 4, 5, 6, 0, 1]

pontos = {tuple(q["p"]): q for q in G}
oeste_am = pontos[-69.0, -4.5]
capitais = json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]
capital_sp = next(q for q in capitais if q["cap"] == "São Paulo")
assert oeste_am["dias"][:7] == capital_sp["dias"][:7] == DIAS and oeste_am["uf"] == "AM"


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_am = acumulado(oeste_am)
calor_sp = capital_sp["tmax"][QUI]
assert chuva_am == semana["chuva_acumulada_top"][0][0] == 187.9
assert calor_sp == max(capital_sp["tmax"][:7]) == 38.4

brutos = json.loads((B / "inmet_avisos_ativos.json").read_text())
avisos = {a["id"]: a for grupo in ("hoje", "futuro") for a in brutos[grupo]}
amarelo_qua, laranja_qua, amarelo_qui, onda_br, onda_norte = (avisos[x] for x in (56899, 56902, 56919, 56912, 56918))
for aviso, descricao, severidade, inicio_aviso, fim_aviso in [
    (amarelo_qua, "Tempestade", "Perigo Potencial", f"{DIAS[QUA]} 00:00", f"{DIAS[QUA]} 23:59"),
    (laranja_qua, "Tempestade", "Perigo", f"{DIAS[QUA]} 00:00", f"{DIAS[QUA]} 23:59"),
    (amarelo_qui, "Tempestade", "Perigo Potencial", f"{DIAS[QUI]} 00:00", f"{DIAS[QUI]} 23:59"),
    (onda_br, "Onda de Calor", "Grande Perigo", "2026-12-27 08:45", f"{DIAS[QUA]} 23:59"),
    (onda_norte, "Onda de Calor", "Grande Perigo", f"{DIAS[QUA]} 00:00", f"{DIAS[SEG]} 23:59"),
]:
    assert (aviso["descricao"], aviso["severidade"], aviso["inicio"], aviso["fim"]) == (descricao, severidade, inicio_aviso, fim_aviso)
    assert not aviso["encerrado"]
assert "queda de granizo" in laranja_qua["riscos"][0]
assert laranja_qua["estados"] == "Rio Grande do Sul"
CIDADES = {"Porto Alegre": ("RS", [-51.23, -30.03]), "Pelotas": ("RS", [-52.34, -31.77]),
           "Santa Maria": ("RS", [-53.81, -29.69])}
# Compara o nome inteiro: "Rio Branco" não pode casar com "Visconde do Rio Branco".
nomes = {x.split(" (")[0].strip() for x in laranja_qua["municipios"].split(",")}
assert all(f"{c} - {uf}" in nomes for c, (uf, _) in CIDADES.items())


def cidades(aviso):
    return len(set(aviso["geocodes"].split(",")))


n_lar, n_qui, n_calor, n_norte = (cidades(a) for a in (laranja_qua, amarelo_qui, onda_br, onda_norte))
n_rs = amarelo_qua["municipios"].count(" - RS (")  # aviso amarelo; o RS tem 497 municípios (IBGE)
assert (n_rs, n_lar, n_qui, n_calor, n_norte) == (497, 275, 552, 1940, 24)
assert set(laranja_qua["geocodes"].split(",")) <= set(amarelo_qua["geocodes"].split(","))
VENTO, CHUVA_3H = 130, 100  # MetSul, 29/12/2026 (pesquisa/noticias.md)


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
ABERTURA = (-53.3, -24.2, 4.9) if CANTO else (-53.3, -28.4, 5.3)
SUL = (-53.3, -29.4, 5.5) if CANTO else (-53.3, -29.8, 5.6)
INCL = 45
troca_f4 = em("f4", "Quaraí") - .6
troca_f6 = em("f6", "quinta") - .3
visoes = [
    (0, ABERTURA, 0),
    (ini("f2"), SUL, 0),
    (ini("f3"), (-53.6, -30.2, 5.8), 0),
    (ini("f4"), (-55.0, -30.0, 5.9), 0),
    (ini("f5"), (-52.0, -27.0, 5.3), 0),
    (ini("f6"), (-47.0, -17.0, 4.4), 0),
    (troca_f6, (-48.0, -22.6, 5.5), 0),
    (ini("f7"), (-57.2, -.4, 4.9), 0),
    (ini("f8"), (-66.5, -5.0, 4.7), INCL),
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

# O RS inteiro está no aviso amarelo; o laranja entra por cima, pela área oficial.
estados = [{"id": f"{uf}-{i}", "ini": inicio, "fim": final, "ufs": [uf], "cor": cor, "alfa": alfa}
           for i, (uf, cor, alfa, inicio, final) in enumerate([
               ("RS", AMAR, .50, -2, fim("f1")),
               ("RS", AMAR, .45, ini("f2"), fim("f4")),
               ("SP", VERM, .65, troca_f6, fim("f6")),
               ("AM", AZUL, .60, ini("f8"), fim("f8")),
           ])]

colunas = [{
    "id": f"chuva-{uf}", "ini": ini(fid), "fim": fim(fid),
    "dados": [{"id": f"{uf}-{i}", "p": q["p"], "v": acumulado(q), "cor": AMAR if q is alvo else AZUL}
              for i, q in enumerate(G) if q["uf"] == uf and acumulado(q) >= 60],
    "escala": 1300, "raio": 22000, "cor": AZUL, "varredura": 0, "brilho": 3.4,
} for uf, fid, alvo in (("AM", "f8", oeste_am),)]


def pino(nome, ponto, inicio, final, sub="Ponto da previsão", haste=28):
    lon, lat = ponto
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": haste}


pinos = [
    *[pino(nome, p, em("f2", nome.split()[-1]) - .6, fim("f2"), "Alerta laranja", h)
      for (nome, (uf, p)), h in zip(CIDADES.items(), (30, 30, 120))],
    pino("Quaraí", [-56.45, -30.39], troca_f4 + .1, fim("f4"), "Enchente", 50),
    pino("São Paulo", [-46.63, -23.55], troca_f6 + .4, fim("f6"), "Quinta 31/12", 60),
    pino("Oeste do Amazonas", oeste_am["p"], ini("f8") + .42, fim("f8"), "Soma até 05/01", 150),
]


def milhar(valor):
    return f"{valor:,}".replace(",", ".")


hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div class="t1" style="font-size:190px;color:{OURO}">{n_rs}<span style="font:900 78px Inter"> CIDADES</span></div>
<div style="font:900 50px/1.08 Inter;margin-top:10px;white-space:nowrap">EM ALERTA DE TEMPORAL</div>
<div style="font:900 50px/1.08 Inter;margin-top:6px;color:#ffd9b0;white-space:nowrap">AMANHÃ, QUARTA 30/12</div>
<div style="font:400 62px/1.02 'Archivo Black';color:#ff6a5f;margin-top:18px">O RIO GRANDE<br>DO SUL INTEIRO</div>""",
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
    painel("f2", "INMET · AMANHÃ, 30/12", n_lar, "CIDADES", "Alerta laranja · tempestade com granizo", LARANJA, 0),
    espera("f3", str(VENTO), "RIO GRANDE DO SUL · AMANHÃ", "Vento destrutivo", "Previsão da MetSul", LARANJA),
    painel("f3", "METSUL · AMANHÃ, 30/12", VENTO, "KM/H", "Vento máximo previsto, em alguns pontos", LARANJA, 0),
    espera("f4", str(CHUVA_3H), "RIO GRANDE DO SUL · AMANHÃ", "Chuva intensa", "Previsão da MetSul", GELO),
    painel("f4", "METSUL · AMANHÃ, 30/12", CHUVA_3H, "MM", "Máximo previsto em menos de 3 h, em algumas cidades", GELO, 0, final=troca_f4),
    texto(troca_f4, fim("f4"), "QUARAÍ · RIO GRANDE DO SUL", "Enchente", "Cerca de mil moradores fora de casa", GELO),
    espera("f5", str(n_qui), "INMET · QUINTA 31/12", "Véspera de Ano-Novo", "Alerta de tempestade", OURO),
    painel("f5", "INMET · QUINTA 31/12", n_qui, "CIDADES", "Alerta amarelo de tempestade · SC, RS e PR", OURO, 0),
    espera("f6", milhar(n_calor), "INMET · ATÉ AMANHÃ, 30/12", "Alerta vermelho", "Onda de calor", QUENTE),
    painel("f6", "INMET · ATÉ AMANHÃ, 30/12", n_calor, "CIDADES", "Alerta vermelho · onda de calor", QUENTE, 0, final=troca_f6),
    texto(troca_f6, round(em("f6", decimal(calor_sp)) - 1.1, 3), "SÃO PAULO · QUINTA 31/12", "Calor na véspera", "Previsão para a capital", QUENTE),
    painel("f6", "SÃO PAULO · QUINTA 31/12", calor_sp, "°C", "Máxima prevista na capital", QUENTE),
    painel("f7", "INMET · 30/12 A 04/01", n_norte, "CIDADES", "Alerta vermelho de calor · PA, RR, AM e AP", QUENTE, 0),
    espera("f8", decimal(chuva_am), "OESTE DO AMAZONAS", "Chuva todo dia", "Quarta 30/12 a terça 05/01", GELO),
    painel("f8", "OESTE DO AM · ATÉ 05/01", chuva_am, "MM", "Soma prevista no ponto em 7 dias"),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "SE PREPARE",
     "itens": [{"t": em("f9", "carro"), "txt": "Carro longe de árvore"},
               {"t": em("f9", "carregue"), "txt": "Celular carregado"},
               {"t": em("f9", "nunca"), "txt": "Não atravesse rua alagada"}], "borda": OURO},
    texto(ini("f10"), fim("f10"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]

VERMELHO, BORDA_V = (220, 34, 39, 205), (255, 123, 95, 255)
LARAN, BORDA_L = (255, 112, 20, 215), (255, 214, 10, 255)
AMARELO, BORDA_A = (250, 204, 21, 175), (255, 236, 140, 255)
imagens = [
    imagem_aviso(laranja_qua, -2, fim("f1"), LARAN, BORDA_L),  # já pintado no quadro 0
    imagem_aviso(laranja_qua, ini("f2"), fim("f4"), LARAN, BORDA_L),
    imagem_aviso(amarelo_qui, ini("f5"), fim("f5"), AMARELO, BORDA_A),
    imagem_aviso(onda_br, ini("f6"), troca_f6, VERMELHO, BORDA_V),
    imagem_aviso(onda_norte, ini("f7"), fim("f7"), VERMELHO, BORDA_V),
    imagem_aviso(amarelo_qua, ini("f9"), fim("f9"), AMARELO, BORDA_A),
    imagem_aviso(laranja_qua, ini("f9"), fim("f9"), LARAN, BORDA_L),
]
cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f2"), "html": INMET},
    {"ini": ini("f3"), "fim": troca_f4, "html": f"<b>MetSul</b> · previsão de {DATA}"},
    {"ini": troca_f4, "fim": fim("f4"), "html": "<b>MetSul</b> · publicado em 28/12/2026"},
    {"ini": ini("f5"), "fim": troca_f6, "html": INMET},
    {"ini": troca_f6, "fim": fim("f6"), "html": OM},
    {"ini": ini("f7"), "fim": fim("f7"), "html": INMET},
    {"ini": ini("f8"), "fim": fim("f8"), "html": OM},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil</b> e <b>INMET</b> · orientações"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagada": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "granizo": GELO, "vento": OURO, "vermelho": "#ff6659", "laranja": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"sul", "rio", "grande", "porto", "alegre", "pelotas", "santa", "maria", "quaraí", "paulista", "norte", "amazonas",
         "estado", "inteiro", "metsul", "amanhã", "quinta", "segunda", "inemaclub", "temporal", "enchente"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 30/12–05/01")
