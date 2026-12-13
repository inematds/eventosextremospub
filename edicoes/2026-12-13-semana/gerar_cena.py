#!/usr/bin/env python3
"""Monta cena.js do "Alerta da semana + 15 dias" de 13/12/2026 a partir de tempos.json (palavras da narração),
da previsão de 16 dias do Open-Meteo (om/prev15_*.json) e dos avisos do INMET (pesquisa/bruto).
Semana = 14 a 20/12 (previsto); dias 8 a 15 = 21 a 28/12 (tendência).
Render: GEO=geo-br.js motor/montar.sh <esta pasta>
Com avatar: gerar_cena.py --canto usa avatar/tempos.json; depois GEO=geo-br.js LAYOUT=canto motor/compor_avatar.sh <esta pasta>"""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "13/12/2026"
SEM, TEND = "14 A 20/12", "21 A 28/12"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())
B = AQUI / "pesquisa/bruto"


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda ou fala), mantendo os tempos."""
    tok, W = texto.split(), []
    for palavra in t["palavras"]:
        # O Whisper às vezes divide o decimal em duas palavras ("90", ",3").
        if W and W[-1]["w"].isdigit() and re.fullmatch(r"[,.]\d+", palavra["w"]):
            W[-1] = {**W[-1], "w": W[-1]["w"] + palavra["w"], "f": palavra["f"]}
        else:
            W.append(palavra)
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
AMAR, AZUL, VERM, LARANJA = [255, 210, 63], [60, 150, 255], [255, 42, 31], [255, 140, 26]

# Amostras da grade em ordem longitude, latitude.
R = json.loads((AQUI / "om/prev15_resumo.json").read_text())
G = json.loads((AQUI / "om/prev15_grade.json").read_text())["pts"]
CAP = {c["cap"]: c for c in json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]}
gs, gt = R["grade"]["semana"], R["grade"]["tendencia_8a15"]
assert (R["inicio"], R["fim"]) == ("2026-12-14", "2026-12-28")
assert gs["dias"] == "2026-12-14 a 2026-12-20" and gt["dias"] == "2026-12-21 a 2026-12-28"

PR = (-54.0, -25.5)
RS = (-53.5, -29.3)
BH = (-43.94, -19.92)
AM = (-69.0, -1.5)
BA = (-42.0, -10.5)
SC = (-49.5, -28.5)
MG = (-45.0, -16.5)
GO = (-48.0, -15.0)
pontos = {tuple(p["p"]): p for p in G}


def soma(valores):
    return round(sum(x or 0 for x in valores), 1)


pr = soma(pontos[PR]["chuva"][:7])
pr_ter = pontos[PR]["chuva"][1]
bh = soma(CAP["Belo Horizonte"]["chuva"][:7])
am = soma(pontos[AM]["chuva"][:7])
ba = pontos[BA]["tmax"][2]
sc = pontos[SC]["tmin"][3]
mg = pontos[MG]["raj"][3]
go, _, _, pos_go = gt["chuva_acumulada_top"][0]
assert tuple(pos_go) == GO and sum(pontos[GO]["chuva"][7:15]) >= go
assert (pr, pr_ter, bh, am, ba, sc, mg, go) == (191, 90.3, 79.5, 86.9, 41.1, 11.4, 72.7, 149.2)

avisos = json.loads((B / "resumo.json").read_text())["inmet_avisos"]
vermelho = next(a for a in avisos["hoje"]["avisos"] if a["id"] == 56696)
assert vermelho["inicio"] == "2026-12-13 21:00" and vermelho["fim"] == "2026-12-14 09:00"
assert vermelho["sev"] == "Grande Perigo" and vermelho["desc"] == "Tempestade"
assert vermelho["ufs"] == {"RS": vermelho["municipios"]} and vermelho["municipios"] == 145


def cam(pos, zoom):
    return dict(lon=pos[0], lat=pos[1], zoom=zoom)


BR = cam((-54, -14), 3.45 if CANTO else 3.3)
regioes = [
    cam((-54.0, -18.5) if CANTO else PR, 4.55), cam(PR, 4.72), cam(RS, 4.35), cam((-49.0, -19.5), 4.0),
    cam(AM, 4.5), cam(BA, 4.45), cam(SC, 4.65), cam(MG, 4.55),
    BR, cam(GO, 4.5), BR, BR,
]
camera = []
for i, regiao in enumerate(regioes, 1):
    fid = f"f{i}"
    inicio, final = ini(fid), fim(fid)
    camera.append(dict(t=inicio, **regiao, pitch=16, bearing=0))
    foco = cam(BH, 4.42) if fid == "f4" else {**regiao, "zoom": regiao["zoom"] + .10}
    if fid == "f4":
        camera.append(dict(t=em("f4", "quarta"), **regiao, pitch=16, bearing=0))
    camera.append(dict(t=max((inicio + final) / 2, final - .75), **foco, pitch=20, bearing=1))
camera.append(dict(t=DUR, **BR, pitch=0, bearing=0))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

SAT = {"base": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [171, 185, 200]}


def est(nome, inicio, final, ufs, cor, alfa=.42):
    return dict(id=nome, ini=inicio, fim=final, ufs=sorted(ufs), cor=cor, alfa=alfa)


def ufs(periodo, campo, minimo, maximo=float("inf")):
    return [uf for uf, dados in periodo["por_uf"].items() if minimo <= dados[campo] < maximo]


chuva = ufs(gs, "chuva_max", 65, 100)
chuva_alta = ufs(gs, "chuva_max", 100)
estados = [
    est("chuva-semana", -1, ini("f3"), chuva, AZUL, .32),
    est("chuva-semana-alta", -1, ini("f3"), chuva_alta, AZUL, .56),
    est("chuva-centro-norte", ini("f4"), ini("f6"), chuva, AZUL, .32),
    est("chuva-centro-norte-alta", ini("f4"), ini("f6"), chuva_alta, AZUL, .56),
    est("calor", ini("f6"), ini("f7"), ufs(gs, "tmax", 38, 40), LARANJA, .37),
    est("calor-alto", ini("f6"), ini("f7"), ufs(gs, "tmax", 40), VERM, .55),
    est("frio", ini("f7"), ini("f8"), ["SC"], AZUL),
    est("vento", ini("f8"), ini("f9"), ["MG"], AMAR),
    est("chuva-tendencia", ini("f9"), ini("f11"), ufs(gt, "chuva_max", 75, 100), AZUL, .32),
    est("chuva-tendencia-alta", ini("f9"), ini("f11"), ufs(gt, "chuva_max", 100), AZUL, .56),
]


def colunas_chuva(inicio, final):
    dados = []
    for i, p in enumerate(G):
        chuva = soma(p["chuva"][inicio:final])
        if chuva >= 30:
            dados.append(dict(id=f"p{i}", p=p["p"], v=chuva, cor=AZUL))
    return dados


semana_colunas = colunas_chuva(0, 7)
colunas = [
    dict(id=nome, ini=inicio, fim=final, dados=dados,
         escala=830, raio=29000, cor=AZUL, varredura=0)
    for nome, inicio, final, dados in [
        ("semana-sul", -.5, ini("f3"), semana_colunas),
        ("semana-centro-norte", ini("f4"), ini("f6"), semana_colunas),
        ("tendencia", ini("f9"), ini("f11"), colunas_chuva(7, 15)),
    ]
]


def pin(fid, nome, sub, pos, inicio=None):
    return dict(nome=nome, sub=sub, lon=pos[0], lat=pos[1],
                ini=ini(fid) + .25 if inicio is None else inicio, fim=fim(fid), h=52)


pinos = [
    pin("f1", "Oeste do Paraná", "Chuva prevista no ponto", PR, -.5),
    pin("f2", "Oeste do Paraná", "Chuva prevista no ponto", PR),
    pin("f3", "Rio Grande do Sul", "Aviso de tempestade em parte do estado", RS),
    pin("f4", "Belo Horizonte", "Chuva prevista na capital", BH, em("f4", "Belo") - .15),
    pin("f5", "Oeste do Amazonas", "Chuva prevista no ponto", AM),
    pin("f6", "Norte da Bahia", "Máxima prevista no ponto", BA),
    pin("f7", "Serra catarinense", "Mínima prevista no ponto", SC),
    pin("f8", "Norte de Minas", "Rajada prevista no ponto", MG),
    pin("f10", "Goiás", "Chuva no ponto · tendência", GO),
]

hero = [dict(ini=0, fim=fim("f1") + .30, html=f"""
<div style="font:400 92px/1 'Archivo Black';margin-bottom:14px">{DATA}</div>
<div class="dt" style="font-size:35px;background:#ff2a1f;color:#fff">ALERTA DA SEMANA + 15 DIAS</div>
<div class="t1" style="font-size:146px;color:#FACC15">ATÉ {pr:.0f} MM</div>
<div class="t4" style="font-size:60px">OESTE DO PARANÁ</div>
<div class="t4" style="font-size:34px">PREVISTO ATÉ DOMINGO · 20/12</div>
<div style="font:400 91px/1 'Archivo Black';margin-top:25px;color:#fff">SUA RUA ALAGA?</div>
""")]


def br_num(valor, casas):
    return f"{valor:.{casas}f}".replace(".", ",")


def painel(fid, titulo, v, unid, desc, cor="#5ec8ff", casas=1):
    contagem = chega(fid, br_num(v, casas))
    return dict(ini=max(ini(fid), contagem - .3), fim=fim(fid), k=titulo, l=desc, borda=cor,
                contador=dict(de=0, ate=v, dec=casas, ini=contagem, dur=1.0, cor=cor, unid=unid))


paineis = [
    painel("f2", "Oeste do Paraná · previsto 15/12", pr_ter, "MM", "Só na terça · acumulado no ponto"),
    painel("f3", "INMET · aviso vermelho", vermelho["municipios"], "", "Municípios do RS · tempestade<br>Dom 13/12, 21h → seg 14/12, 9h", "#ff5147", casas=0),
    dict(ini=ini("f4"), fim=em("f4", "quarta") + .25, k="INMET · FRENTE FRIA",
         itens=[dict(t=em("f4", "frente"), txt="Chuva pode se espalhar")],
         l="Centro-Oeste e Sudeste · terça e quarta", borda="#5ec8ff"),
    painel("f4", f"Belo Horizonte · previsto {SEM}", bh, "MM", "Chuva acumulada na capital"),
    painel("f5", f"Oeste do Amazonas · previsto {SEM}", am, "MM", "Acumulado no ponto · maior volume na quarta"),
    painel("f6", "Norte da Bahia · previsto 16/12", ba, "°C", "Máxima na quarta · ponto da grade", "#ff8060"),
    painel("f7", "Serra catarinense · previsto 17/12", sc, "°C", "Mínima na quinta · ponto da grade", "#9fd8ff"),
    painel("f8", "Norte de Minas · previsto 17/12", mg, "KM/H", "Rajada na quinta · ponto da grade", "#ffd23f"),
    dict(ini=ini("f9"), fim=fim("f9"), k=f"TENDÊNCIA · {TEND}",
         itens=[dict(t=ini("f9"), txt="Dias 8 a 15"), dict(t=em("f9", "tendência"), txt="Pode mudar")],
         l="Colunas azuis · chuva acumulada projetada", borda="#ffd23f"),
    painel("f10", f"Goiás · tendência {TEND}", go, "MM", "Chuva projetada no ponto · pode mudar", "#ffd23f"),
    dict(ini=ini("f11"), fim=fim("f11"), k="COMENTA AQUI",
         itens=[dict(t=em("f11", "clima"), txt="Como está o clima na sua cidade?")], borda="#ffd23f"),
]
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f12", "inema.club"), fim=DUR, a="inema.club", b="aprenda de graça sobre inteligência artificial")
OM = f"<b>Open-Meteo</b> · previsão lida em {DATA}"
fontes = [
    dict(ini=-.5, fim=ini("f3"), html=f"{OM} · azul: chuva acumulada · valores pontuais"),
    dict(ini=ini("f3"), fim=ini("f4"), html=f"<b>INMET</b> · aviso 56696 · consulta em {DATA}"),
    dict(ini=ini("f4"), fim=ini("f5"), html=f"{OM} · frente fria: INMET, 11/12"),
    dict(ini=ini("f5"), fim=ini("f6"), html=f"{OM} · azul: chuva acumulada · valores pontuais"),
    dict(ini=ini("f6"), fim=ini("f7"), html=f"{OM} · laranja e vermelho: calor · valores pontuais"),
    dict(ini=ini("f7"), fim=ini("f9"), html=f"{OM} · valores pontuais da grade"),
    dict(ini=ini("f9"), fim=ini("f11"), html=f"<b>Open-Meteo</b> · {DATA} · <b>TENDÊNCIA 21 A 28/12 · PODE MUDAR</b>"),
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
CORES = {"chuva": "#5ec8ff", "milimetros": "#5ec8ff", "frio": "#9fd8ff", "minima": "#9fd8ff", "maxima": "#9fd8ff", "despenca": "#9fd8ff",
         "graus": "#ff2a1f", "calor": "#ff2a1f", "alerta": "#ff8c1a", "tempestade": "#ff8c1a", "atencao": "#ff2a1f", "forte": "#ff2a1f",
         "disparar": "#5ec8ff", "acumulada": "#5ec8ff", "tendencia": "#ffd23f", "mudar": "#ffd23f", "comenta": "#ffd23f", "tregua": "#ff2a1f"}
LUGAR = {"brasil", "goias", "serra", "gaucha", "paulista", "nordeste", "piaui", "minas", "centrooeste", "parana", "mato", "grosso", "norte", "tocantins", "vitoria", "amazonia", "interior", "inemaclub", "cidade", "regiao", "cidades"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or ("#ffd23f" if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        # Três palavras longas podem ultrapassar 1080 px: quebrar antes de 16 caracteres.
        if bloco and sum(len(x["w"]) for x in bloco) + len(w) > 16:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": anterior_f + .12, "palavras": bloco})
            bloco = []
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        anterior_f = p["f"]
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(a["fim"], b["ini"])


C={"layout":"canto" if CANTO else "avatar" if AVATAR else "cheio","padding_baixo":640 if CANTO else 820,"padding_topo":560,"duracao":DUR,"marca":"INEMA · EVENTOS EXTREMOS","selo":f"PREVISÃO · {SEM}","camera":camera,"sat":SAT,"estados":estados,"colunas":colunas,"pinos":pinos,"hero":hero,"paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';')
print(f'cena.js ok · {DUR}s · {len(legenda)} legendas · semana {SEM} · tendência {TEND}')
