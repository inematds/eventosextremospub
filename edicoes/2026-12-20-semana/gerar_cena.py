#!/usr/bin/env python3
"""Monta cena.js do "Alerta da semana + 15 dias" de 20/12/2026 a partir de tempos.json (palavras da narração),
da previsão de 16 dias do Open-Meteo (om/prev15_*.json) e dos avisos do INMET (pesquisa/bruto).
Semana = 21 a 27/12 (previsto); dias 8 a 15 = 28/12 a 04/01 (tendência).
Render: GEO=geo-br.js motor/montar.sh <esta pasta>
Com avatar: gerar_cena.py --canto usa avatar/tempos.json; depois GEO=geo-br.js LAYOUT=canto motor/compor_avatar.sh <esta pasta>"""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "20/12/2026"
SEM, TEND = "21 A 27/12", "28/12 A 04/01"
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
gs, gt = R["grade"]["semana"], R["grade"]["tendencia_8a15"]
assert (R["inicio"], R["fim"]) == ("2026-12-21", "2027-01-04")
assert gs["dias"] == "2026-12-21 a 2026-12-27" and gt["dias"] == "2026-12-28 a 2027-01-04"

RS = (-54.0, -31.5)
PR = (-54.0, -24.0)
MG = (-43.5, -19.5)
AM = (-60.0, -1.5)
MS = (-57.0, -19.5)
BA = (-43.5, -13.5)
RS_TEND = (-52.5, -31.5)
pontos = {tuple(p["p"]): p for p in G}


def soma(valores):
    return round(sum(x or 0 for x in valores), 1)


rs = soma(pontos[RS]["chuva"][:7])
natal_rs = pontos[RS]["chuva"][4]
pr = pontos[PR]["raj"][3]
mg = pontos[MG]["tmin"][5]
am = soma(pontos[AM]["chuva"][:7])
ms = pontos[MS]["tmax"][4]
ba = pontos[BA]["tmax"][4]
rs_tend = soma(pontos[RS_TEND]["chuva"][7:15])
assert (rs, natal_rs, pr, mg, am, ms, ba, rs_tend) == (155, 59.9, 72, 15.3, 126.1, 41.2, 40.8, 165.8)

avisos = json.loads((B / "resumo.json").read_text())["inmet_avisos"]
domingo = next(a for a in avisos["hoje"]["avisos"] if a["id"] == 56780)
segunda = next(a for a in avisos["futuro"]["avisos"] if a["id"] == 56774)
assert domingo["fim"] == "2026-12-20 23:59"
assert segunda["inicio"] == "2026-12-21 00:00" and segunda["fim"] == "2026-12-21 23:59"
assert all(a["sev"] == "Perigo Potencial" and a["desc"] == "Tempestade" for a in (domingo, segunda))
assert sum(segunda["ufs"].values()) == segunda["municipios"] == 1352


def cam(pos, zoom):
    return dict(lon=pos[0], lat=pos[1], zoom=zoom)


BR = cam((-54, -14), 3.45 if CANTO else 3.3)
regioes = [
    cam((-54, -20.5), 4.10) if CANTO else cam(RS, 3.85), cam(RS, 4.55), cam(PR, 4.52), cam(MG, 4.45),
    cam(AM, 4.38), cam(MS, 4.45), cam(BA, 4.45), BR,
    BR, cam(RS_TEND, 4.5), BR, BR,
]
camera = []
for i, regiao in enumerate(regioes, 1):
    inicio, final = ini(f"f{i}"), fim(f"f{i}")
    camera.append(dict(t=inicio, **regiao, pitch=16, bearing=0))
    foco = {**regiao, "zoom": regiao["zoom"] + .10}
    camera.append(dict(t=max((inicio + final) / 2, final - .75), **foco, pitch=20, bearing=1))
camera.append(dict(t=DUR, **BR, pitch=0, bearing=0))
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

SAT = {"base": "sat/web/mundo.jpg", "bbox": [-180, -60, 180, 75], "tint": [171, 185, 200]}


def est(nome, inicio, final, ufs, cor, alfa=.42):
    return dict(id=nome, ini=inicio, fim=final, ufs=sorted(ufs), cor=cor, alfa=alfa)


def ufs(periodo, campo, minimo, maximo=float("inf")):
    return [uf for uf, dados in periodo["por_uf"].items() if minimo <= dados[campo] < maximo]


domingo_fim = em("f8", "segunda")
estados = [
    est("chuva-semana", -1, ini("f3"), ufs(gs, "chuva_max", 65, 100), AZUL, .32),
    est("chuva-semana-alta", -1, ini("f3"), ufs(gs, "chuva_max", 100), AZUL, .56),
    est("vento", ini("f3"), ini("f4"), ["PR"], AMAR),
    est("minima", ini("f4"), ini("f5"), ["MG"], AZUL),
    est("chuva-norte", ini("f5"), ini("f6"), ufs(gs, "chuva_max", 65, 100), AZUL, .32),
    est("chuva-norte-alta", ini("f5"), ini("f6"), ufs(gs, "chuva_max", 100), AZUL, .56),
    est("calor", ini("f6"), ini("f8"), ufs(gs, "tmax", 38, 40), LARANJA, .37),
    est("calor-alto", ini("f6"), ini("f8"), ufs(gs, "tmax", 40), VERM, .55),
    est("aviso-domingo", ini("f8"), domingo_fim, domingo["ufs"], AMAR, .28),
    est("aviso-segunda", domingo_fim, ini("f9"), segunda["ufs"], AMAR, .36),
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
        ("semana-norte", ini("f5"), ini("f6"), semana_colunas),
        ("tendencia", ini("f9"), ini("f11"), colunas_chuva(7, 15)),
    ]
]


def pin(fid, nome, sub, pos, inicio=None):
    return dict(nome=nome, sub=sub, lon=pos[0], lat=pos[1],
                ini=ini(fid) + .25 if inicio is None else inicio, fim=fim(fid), h=52)


pinos = [
    pin("f1", "Sul gaúcho", "Ponto da grade", RS, -.5),
    pin("f2", "Sul gaúcho", "Ponto da grade", RS),
    pin("f3", "Oeste do Paraná", "Rajada no ponto", PR),
    pin("f4", "Centro de Minas Gerais", "Mínima no ponto", MG),
    pin("f5", "Norte do Amazonas", "Chuva no ponto", AM),
    pin("f6", "Pantanal de MS", "Máxima no ponto", MS),
    pin("f7", "Oeste da Bahia", "Máxima no ponto", BA),
    pin("f10", "Sul gaúcho", "Outro ponto da grade", RS_TEND),
]

hero = [dict(ini=0, fim=fim("f1") + .30, html=f"""
<div style="font:400 92px/1 'Archivo Black';margin-bottom:14px">{DATA}</div>
<div class="dt" style="font-size:35px;background:#ff2a1f;color:#fff">ALERTA DA SEMANA + 15 DIAS</div>
<div class="t1" style="font-size:146px;color:#FACC15">ATÉ {rs:.0f} MM</div>
<div class="t4" style="font-size:60px">SUL GAÚCHO</div>
<div class="t4" style="font-size:32px">CHUVA PREVISTA ATÉ DOMINGO · 27/12</div>
<div style="font:400 84px/.98 'Archivo Black';margin-top:25px;color:#fff">NATAL DEBAIXO<br>D’ÁGUA?</div>
""")]


def br_num(valor, casas):
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def painel(fid, titulo, v, unid, desc, cor="#5ec8ff", casas=1, desde=None):
    contagem = chega(fid, br_num(v, casas))
    inicio = max(ini(fid), contagem - .3, desde if desde is not None else ini(fid))
    return dict(ini=inicio, fim=fim(fid), k=titulo, l=desc, borda=cor,
                contador=dict(de=0, ate=v, dec=casas, ini=contagem, dur=1.0, cor=cor, unid=unid))


paineis = [
    painel("f2", "Sul gaúcho · previsto 25/12", natal_rs, "MM", "Chuva no Natal · acumulado no ponto"),
    painel("f3", "Oeste do PR · previsto 24/12", pr, "KM/H", "Rajada na quinta · ponto da grade", "#ffd23f", casas=0),
    painel("f4", "Centro de MG · previsto 26/12", mg, "°C", "Mínima no sábado · ponto da grade", "#9fd8ff"),
    painel("f5", f"Norte do AM · previsto {SEM}", am, "MM", "Acumulado no ponto · pico na quinta"),
    painel("f6", "Pantanal de MS · previsto 25/12", ms, "°C", "Máxima no Natal · ponto da grade", "#ff8060"),
    painel("f7", "Oeste da BA · previsto 25/12", ba, "°C", "Máxima na sexta · ponto da grade", "#ff8060"),
    dict(ini=ini("f8"), fim=domingo_fim, k="INMET · AVISO AMARELO",
         itens=[dict(t=em("f8", "tempestade"), txt="Tempestade no domingo")],
         l="Aviso 56780 · até 23h59", borda="#ffd23f"),
    painel("f8", "INMET · aviso amarelo 21/12", segunda["municipios"], "",
           "Municípios no aviso de tempestade · 00h a 23h59", "#ffd23f", casas=0, desde=domingo_fim),
    dict(ini=ini("f9"), fim=fim("f9"), k=f"TENDÊNCIA · {TEND}",
         itens=[dict(t=ini("f9"), txt="Dias 8 a 15"), dict(t=em("f9", "tendência"), txt="Pode mudar")],
         l="Colunas azuis · chuva acumulada projetada", borda="#ffd23f"),
    painel("f10", f"Sul gaúcho · tendência {TEND}", rs_tend, "MM", "Chuva projetada em outro ponto · pode mudar", "#ffd23f"),
    dict(ini=ini("f11"), fim=fim("f11"), k="COMENTA AQUI",
         itens=[dict(t=em("f11", "clima"), txt="Como está o clima na sua cidade?")], borda="#ffd23f"),
]
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f12", "inema.club"), fim=DUR, a="inema.club", b="aprenda de graça sobre inteligência artificial")
OM = f"<b>Open-Meteo</b> · previsão lida em {DATA}"
fontes = [
    dict(ini=-.5, fim=ini("f3"), html=f"{OM} · azul: chuva acumulada · valores pontuais"),
    dict(ini=ini("f3"), fim=ini("f5"), html=f"{OM} · valores pontuais da grade"),
    dict(ini=ini("f5"), fim=ini("f6"), html=f"{OM} · azul: chuva acumulada · valores pontuais"),
    dict(ini=ini("f6"), fim=ini("f8"), html=f"{OM} · cores quentes: máximas a partir de 38 °C"),
    dict(ini=ini("f8"), fim=domingo_fim, html=f"<b>INMET</b> · consulta em {DATA} · estados com áreas em aviso"),
    dict(ini=domingo_fim, fim=ini("f9"), html=f"<b>INMET</b> · consulta em {DATA} · estados com áreas em aviso"),
    dict(ini=ini("f9"), fim=ini("f11"), html=f"<b>Open-Meteo</b> · {DATA} · <b>TENDÊNCIA {TEND} · PODE MUDAR</b>"),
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
