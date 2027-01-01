#!/usr/bin/env python3
"""Gera a cena do Alerta da Semana de 01/01/2027 para a janela 02/01–08/01.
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
DATA = "01/01/2027"
SEM = "02/01 A 08/01"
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
DIAS = [(date(2027, 1, 2) + timedelta(days=i)).isoformat() for i in range(7)]
assert R["inicio"] == DIAS[0] and semana["dias"] == f"{DIAS[0]} a {DIAS[-1]}"
SAB, DOM, SEG, TER, QUA, QUI, SEX = range(7)
assert [date.fromisoformat(x).weekday() for x in DIAS] == [5, 6, 0, 1, 2, 3, 4]

pontos = {tuple(q["p"]): q for q in G}
oeste_ba, interior_rj = pontos[-43.5, -13.5], pontos[-43.5, -22.5]
capitais = {q["cap"]: q for q in json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]}
capital_sp, teresina = capitais["São Paulo"], capitais["Teresina"]
assert all(q["dias"][:7] == DIAS for q in (oeste_ba, interior_rj, capital_sp, teresina))
assert (oeste_ba["uf"], interior_rj["uf"]) == ("BA", "RJ")


def acumulado(ponto):
    return round(sum(ponto["chuva"][:7]), 1)


chuva_sp, chuva_the = acumulado(capital_sp), acumulado(teresina)
calor_ba, vento_rj = oeste_ba["tmax"][SAB], interior_rj["raj"][QUA]
assert (chuva_sp, chuva_the, calor_ba, vento_rj) == (90.9, 111.4, 39.7, 69.8)
assert chuva_the == max(acumulado(q) for q in capitais.values())
assert calor_ba == semana["calor_top"][0][0] and vento_rj == semana["rajada_top"][0][0]

brutos = json.loads((B / "inmet_avisos_releitura.json").read_text())
avisos = {a["id"]: a for grupo in ("hoje", "futuro") for a in brutos[grupo]}
sab_a, sab_b, laranja_sab, amarelo_dom, onda_norte = (avisos[x] for x in (56944, 56945, 56952, 56954, 56935))
for aviso, descricao, severidade, inicio_aviso, fim_aviso in [
    (sab_a, "Tempestade", "Perigo Potencial", f"{DIAS[SAB]} 00:00", f"{DIAS[SAB]} 23:59"),
    (sab_b, "Tempestade", "Perigo Potencial", f"{DIAS[SAB]} 00:00", f"{DIAS[SAB]} 23:59"),
    (laranja_sab, "Acumulado de Chuva", "Perigo", f"{DIAS[SAB]} 00:00", f"{DIAS[SAB]} 23:59"),
    (amarelo_dom, "Tempestade", "Perigo Potencial", f"{DIAS[DOM]} 00:00", f"{DIAS[DOM]} 23:59"),
    (onda_norte, "Onda de Calor", "Grande Perigo", "2026-12-30 00:00", f"{DIAS[TER]} 23:59"),
]:
    assert (aviso["descricao"], aviso["severidade"], aviso["inicio"], aviso["fim"]) == (descricao, severidade, inicio_aviso, fim_aviso)
    assert not aviso["encerrado"]
assert all("40-60 km/h" in a["riscos"][0] and "granizo" in a["riscos"][0] for a in (sab_a, sab_b))
assert "50 a 100 mm/dia" in laranja_sab["riscos"][0] and "deslizamentos" in laranja_sab["riscos"][0]
CIDADES = {"Joinville": ("SC", [-48.85, -26.30]), "Blumenau": ("SC", [-49.07, -26.92]),
           "Florianópolis": ("SC", [-48.55, -27.60])}
# Compara o nome inteiro: "Rio Branco" não pode casar com "Visconde do Rio Branco".
nomes = {x.split(" (")[0].strip() for x in laranja_sab["municipios"].split(",")}
assert all(f"{c} - {uf}" in nomes for c, (uf, _) in CIDADES.items())


def codigos(aviso):
    return set(aviso["geocodes"].split(","))


n_sab = len(codigos(sab_a) | codigos(sab_b))
n_ufs = len(set(re.findall(r" - ([A-Z]{2}) \(", sab_a["municipios"] + "," + sab_b["municipios"])))
n_dom, n_norte = len(codigos(amarelo_dom)), len(codigos(onda_norte))
assert (n_sab, n_ufs, n_dom, n_norte) == (2376, 24, 1401, 24)
assert (amarelo_dom["municipios"].count(" - GO ("), amarelo_dom["municipios"].count(" - SP (")) == (246, 643)
VENTO, CHUVA_DIA = 60, 100  # teto dos avisos do INMET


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
ABERTURA = (-52.0, -9.5, 3.3) if CANTO else (-52.0, -8.5, 3.35)
INCL = 45
troca_f2 = em("f2", "risco") - .3
troca_f5 = em("f5", "Teresina") - .5
visoes = [
    (0, ABERTURA, 0),
    (ini("f2"), PANORAMA, 0),
    (ini("f3"), (-49.0, -27.1, 6.9), 0),
    (ini("f4"), (-48.5, -17.5, 4.5), 0),
    (ini("f5"), (-46.6, -23.3, 5.0), INCL),
    (troca_f5, (-42.8, -5.6, 5.0), INCL),
    (ini("f6"), (-43.6, -21.8, 5.4), 0),
    (ini("f7"), (-43.0, -13.2, 5.2), 0),
    (ini("f8"), (-57.2, -.4, 4.9), 0),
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

estados = [{"id": f"{uf}-{i}", "ini": inicio, "fim": final, "ufs": [uf], "cor": cor, "alfa": alfa}
           for i, (uf, cor, alfa, inicio, final) in enumerate([
               ("SP", AZUL, .50, ini("f5"), troca_f5),
               ("PI", AZUL, .50, troca_f5, fim("f5")),
               ("RJ", AMAR, .50, ini("f6"), fim("f6")),
               ("BA", VERM, .60, ini("f7"), fim("f7")),
           ])]

# Capitais não trazem coordenada no arquivo da coleta.
CAP = {"São Paulo": [-46.63, -23.55], "Teresina": [-42.80, -5.09]}
colunas = [{
    "id": f"chuva-{nome}", "ini": inicio, "fim": final,
    "dados": [{"id": nome, "p": CAP[nome], "v": acumulado(capitais[nome]), "cor": AMAR}],
    "escala": 1300, "raio": 22000, "cor": AZUL, "varredura": 0, "brilho": 3.4,
} for nome, inicio, final in (("São Paulo", ini("f5"), troca_f5), ("Teresina", troca_f5, fim("f5")))]


def pino(nome, ponto, inicio, final, sub="Ponto da previsão", haste=28):
    lon, lat = ponto
    return {"nome": nome, "sub": sub, "lon": lon, "lat": lat,
            "ini": inicio, "fim": final, "h": haste}


pinos = [
    *[pino(nome, p, em("f3", nome) - .5, fim("f3"), "Alerta laranja", h)
      for (nome, (uf, p)), h in zip(CIDADES.items(), (90, 40, 8))],
    pino("São Paulo", CAP["São Paulo"], ini("f5") + .42, troca_f5, "Soma até 08/01", 150),
    pino("Teresina", CAP["Teresina"], troca_f5 + .42, fim("f5"), "Soma até 08/01", 150),
    pino("Interior do RJ", interior_rj["p"], ini("f6") + .42, fim("f6"), "Quarta 06/01", 60),
    pino("Oeste da Bahia", oeste_ba["p"], ini("f7") + .42, fim("f7"), "Sábado 02/01", 60),
]


def milhar(valor):
    return f"{valor:,}".replace(",", ".")


hero = [{
    "ini": -2, "fim": fim("f1"),
    "html": f"""
<div class="dt" style="background:#b92125;color:#fff;font-size:38px">ALERTA · PRÓXIMOS 7 DIAS</div>
<div style="font:400 62px/1 'Archivo Black';margin-bottom:12px">{DATA}</div>
<div class="t1" style="font-size:230px;color:{OURO}">{milhar(n_sab)}</div>
<div style="font:900 62px/1.05 Inter;margin-top:8px;white-space:nowrap">CIDADES EM ALERTA</div>
<div style="font:900 62px/1.05 Inter;margin-top:4px;white-space:nowrap">DE TEMPORAL AMANHÃ</div>
<div style="font:400 62px/1.02 'Archivo Black';color:#ff6a5f;margin-top:16px">A SUA ESTÁ<br>NO CAMINHO?</div>""",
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
    painel("f2", "INMET · AMANHÃ, 02/01", n_ufs, "ESTADOS", "Alerta amarelo de tempestade", OURO, 0, final=troca_f2),
    texto(troca_f2, round(em("f2", str(VENTO)) - 1.1, 3), "INMET · AMANHÃ, 02/01", "Risco de granizo", "Alerta amarelo de tempestade", OURO),
    painel("f2", "INMET · AMANHÃ, 02/01", VENTO, "KM/H", "Vento máximo previsto no aviso", OURO, 0),
    espera("f3", str(CHUVA_DIA), "LESTE DE SANTA CATARINA", "Alerta laranja", "INMET · sábado 02/01", LARANJA),
    painel("f3", "INMET · AMANHÃ, 02/01", CHUVA_DIA, "MM/DIA", "Alerta laranja · risco de deslizamento", LARANJA, 0),
    espera("f4", milhar(n_dom), "INMET · DOMINGO 03/01", "Mais temporal", "Alerta amarelo de tempestade", OURO),
    painel("f4", "INMET · DOMINGO 03/01", n_dom, "CIDADES", "Alerta amarelo · Goiás inteiro e quase todo SP", OURO, 0),
    espera("f5", decimal(chuva_sp), "PREVISTO · 02 A 08/01", "Chuva insistente", "Soma de 7 dias", GELO),
    painel("f5", "SÃO PAULO · ATÉ 08/01", chuva_sp, "MM", "Soma prevista na capital em 7 dias", final=troca_f5),
    painel("f5", "TERESINA · ATÉ 08/01", chuva_the, "MM", "Maior soma prevista entre as capitais"),
    espera("f6", decimal(vento_rj), "INTERIOR DO RJ · QUARTA 06/01", "Vento forte", "Previsão Open-Meteo", OURO),
    painel("f6", "INTERIOR DO RJ · QUARTA 06/01", vento_rj, "KM/H", "Rajada máxima prevista no ponto", OURO),
    espera("f7", decimal(calor_ba), "OESTE DA BAHIA · AMANHÃ", "Calor extremo", "Previsão Open-Meteo", QUENTE),
    painel("f7", "OESTE DA BAHIA · SÁBADO 02/01", calor_ba, "°C", "Máxima prevista no ponto", QUENTE),
    painel("f8", "INMET · ATÉ TERÇA 05/01", n_norte, "CIDADES", "Alerta vermelho de calor · PA, RR, AM e AP", QUENTE, 0),
    {"ini": ini("f9"), "fim": fim("f9"), "k": "SE PREPARE",
     "itens": [{"t": em("f9", "longe"), "txt": "Longe de encostas"},
               {"t": em("f9", "carregue"), "txt": "Celular carregado"},
               {"t": em("f9", "nunca"), "txt": "Não atravesse rua alagada"}], "borda": OURO},
    texto(ini("f10"), fim("f10"), "COMENTA AQUI", "Como está o clima na sua cidade?", borda=OURO),
]
# Dois painéis da mesma fala nunca ficam juntos na tela.
for a, b in zip(paineis, paineis[1:]):
    a["fim"] = min(a["fim"], b["ini"])
assert all(p["fim"] > p["ini"] for p in paineis)

VERMELHO, BORDA_V = (220, 34, 39, 205), (255, 123, 95, 255)
LARAN, BORDA_L = (255, 112, 20, 215), (255, 214, 10, 255)
AMARELO, BORDA_A = (250, 204, 21, 220), (255, 236, 140, 255)
# Um PNG por aviso: cada id usa sempre a mesma cor.
imagens = [
    *[imagem_aviso(a, i, f, AMARELO, BORDA_A) for a in (sab_a, sab_b)
      for i, f in ((-2, fim("f2")), (ini("f9"), fim("f9")))],
    *[imagem_aviso(laranja_sab, i, f, LARAN, BORDA_L)
      for i, f in ((-2, fim("f2")), (ini("f3"), fim("f3")), (ini("f9"), fim("f9")))],
    imagem_aviso(amarelo_dom, ini("f4"), fim("f4"), AMARELO, BORDA_A),
    imagem_aviso(onda_norte, ini("f8"), fim("f8"), VERMELHO, BORDA_V),
]
cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
OM = f"<b>Open-Meteo</b>, previsão lida em {DATA}"
INMET = f"<b>INMET</b> · avisos consultados em {DATA}"
fontes = [
    {"ini": -2, "fim": fim("f4"), "html": INMET},
    {"ini": ini("f5"), "fim": fim("f7"), "html": OM},
    {"ini": ini("f8"), "fim": fim("f8"), "html": INMET},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "<b>Defesa Civil</b> e <b>INMET</b> · orientações"},
]


# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": GELO, "alagada": GELO, "rajada": OURO, "calor": "#ff6659",
         "alerta": LARANJA, "tempestade": LARANJA, "granizo": GELO, "vento": OURO, "vermelho": "#ff6659", "laranja": LARANJA, "atencao": "#ff6659",
         "prepare": "#ff6659", "comenta": OURO}
LUGAR = {"leste", "catarinense", "florianópolis", "joinville", "blumenau", "goiás", "são", "paulo", "paulista",
         "teresina", "rio", "janeiro", "oeste", "bahia", "norte", "amanhã", "domingo", "quarta", "sexta", "terça",
         "inemaclub", "temporal"}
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
print(f"cena.js ok: {DUR}s; {len(legenda)} blocos; {len(colunas)} camadas de chuva; previsão 02/01–08/01")
