#!/usr/bin/env python3
"""Monta cena.js do "Alerta da semana + 15 dias" de 29/11/2026 a partir de tempos.json (palavras da narração),
da previsão de 16 dias do Open-Meteo (om/prev15_*.json) e dos avisos do INMET (pesquisa/bruto).
Semana = 30/11 a 06/12 (previsto); dias 8 a 15 = 07 a 14/12 (tendência).
Render: GEO=geo-br.js motor/montar.sh <esta pasta>
Com avatar: gerar_cena.py --canto usa avatar/tempos.json; depois GEO=geo-br.js LAYOUT=canto motor/compor_avatar.sh <esta pasta>"""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "29/11/2026"
SEM, TEND = "30/11 A 06/12", "07 A 14/12"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())
B = AQUI / "pesquisa/bruto"


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda ou fala), mantendo os tempos."""
    tok, W = texto.split(), t["palavras"]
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

# As coordenadas identificam amostras da grade, em ordem longitude, latitude.
R = json.loads((AQUI / "om/prev15_resumo.json").read_text())
G = json.loads((AQUI / "om/prev15_grade.json").read_text())["pts"]
CAP = {c["cap"]: c for c in json.loads((AQUI / "om/prev15_capitais.json").read_text())["capitais"]}
gs, gt = R["grade"]["semana"], R["grade"]["tendencia_8a15"]
assert R["inicio"] == "2026-11-30" and R["fim"] == "2026-12-14"
assert gs["dias"] == "2026-11-30 a 2026-12-06" and gt["dias"] == "2026-12-07 a 2026-12-14"

SP = (-52.5, -22.5)
MS = (-57.0, -21.0)
AM = (-58.5, -3.0)
PI = (-42.0, -6.0)
RS = (-54.0, -31.5)
RJ = (-43.5, -22.5)
PV = (-63.90, -8.76)
BH = (-43.94, -19.92)
pontos = {tuple(p["p"]): p for p in G}


def soma(valores):
    return round(sum(x or 0 for x in valores), 1)


assert soma(pontos[SP]["chuva"][:7]) == 266.1 and pontos[SP]["chuva"][6] == 139.4
assert soma(pontos[MS]["chuva"][:7]) == 172.3 and pontos[MS]["chuva"][5] == 71.6
assert pontos[AM]["chuva"][3] == 99.6 and pontos[PI]["tmax"][6] == 41.8
assert pontos[RS]["tmin"][3] == 11.8 and pontos[RJ]["raj"][6] == 70.9
assert soma(CAP["Porto Velho"]["chuva"][7:15]) == 189.7
assert soma(CAP["Belo Horizonte"]["chuva"][7:15]) == 124.1

avisos = json.loads((B / "resumo.json").read_text())["inmet_avisos"]
vigente = next(a for a in avisos["hoje"]["avisos"] if a["id"] == 56536)
terca = next(a for a in avisos["futuro"]["avisos"] if a["id"] == 56546)
assert vigente["fim"] == "2026-11-30 09:00" and vigente["sev"] == "Perigo"
assert terca["fim"] == "2026-12-01 23:59" and terca["sev"] == "Perigo"


def cam(pos, zoom):
    return dict(lon=pos[0], lat=pos[1], zoom=zoom)


BR = cam((-53, -15), 3.7)
regioes = [cam(SP, 4.45), cam(SP, 5.1), cam(MS, 4.9), cam(AM, 5.05),
           cam(PI, 4.9), cam(RS, 4.9), cam(RJ, 5.0), cam((-50, -23), 4.3),
           BR, cam((-53.9, -14.0), 4.15), BR, BR]
camera = []
for i, regiao in enumerate(regioes, 1):
    fid = f"f{i}"
    inicio, final = ini(fid), fim(fid)
    camera.append(dict(t=inicio, **regiao, pitch=20, bearing=0))
    camera.append(dict(t=max((inicio + final) / 2, final - .22),
                       **{**regiao, "zoom": regiao["zoom"] + .08}, pitch=25, bearing=2))
camera.append(dict(t=DUR, **BR, pitch=0, bearing=0))
camera.sort(key=lambda quadro: quadro["t"])
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:]))

SAT = {
    "base": "sat/web/mundo.jpg",
    "bbox": [-180, -60, 180, 75],
    "tint": [180, 185, 196],
}


def est(nome, inicio, final, ufs, cor, alfa=.42):
    return dict(id=nome, ini=inicio, fim=final, ufs=sorted(ufs), cor=cor, alfa=alfa)


def ufs(periodo, campo, minimo, maximo=float("inf")):
    return [uf for uf, dados in periodo["por_uf"].items() if minimo <= dados[campo] < maximo]


estados = [
    est("chuva-semana", -1, ini("f5"), ufs(gs, "chuva_max", 100, 150), AZUL, .32),
    est("chuva-semana-alta", -1, ini("f5"), ufs(gs, "chuva_max", 150), AZUL, .56),
    est("calor", ini("f5"), ini("f6"), ufs(gs, "tmax", 38, 40), LARANJA, .35),
    est("calor-alto", ini("f5"), ini("f6"), ufs(gs, "tmax", 40), VERM, .54),
    est("frio", ini("f6"), ini("f7"), ["RS"], AZUL),
    est("vento", ini("f7"), ini("f8"), ["RJ"], AMAR),
    est("aviso-vigente", ini("f8"), fim("f8"), vigente["ufs"], LARANJA, .55),
    est("aviso-terca", em("f8", "terça")-.3, fim("f8"), terca["ufs"], LARANJA, .55),
    est("chuva-tendencia", ini("f9"), ini("f11"), ufs(gt, "chuva_max", 100), AZUL),
]


def colunas_chuva(inicio, final):
    dados = []
    for i, p in enumerate(G):
        chuva = soma(p["chuva"][inicio:final])
        if chuva >= 30:
            dados.append(dict(id=f"p{i}", p=p["p"], v=chuva, cor=AZUL))
    return dados


colunas = [
    dict(id="semana", ini=-.5, fim=ini("f5"), dados=colunas_chuva(0, 7), escala=850, raio=29000, cor=AZUL, varredura=0),
    dict(id="tendencia", ini=ini("f9"), fim=ini("f11"), dados=colunas_chuva(7, 15), escala=850, raio=29000, cor=AZUL, varredura=0),
]


def pin(fid, nome, sub, pos, atraso=.4):
    return dict(nome=nome, sub=sub, lon=pos[0], lat=pos[1], ini=ini(fid)+atraso, fim=fim(fid)-.08, h=65)


pinos = [
    pin("f2", "Oeste paulista", "Ponto da grade · SP", SP),
    pin("f3", "Sudoeste de MS", "Ponto da grade · MS", MS),
    pin("f4", "Perto de Itacoatiara", "Ponto da grade · AM", AM),
    pin("f5", "Interior do Piauí", "Ponto da grade · PI", PI),
    pin("f6", "Sul gaúcho", "Ponto da grade · RS", RS),
    pin("f7", "Interior do Rio", "Ponto da grade · RJ", RJ),
    pin("f10", "Porto Velho", "RO · tendência", PV),
    pin("f10", "Belo Horizonte", "MG · tendência", BH, .85),
]

hero = [dict(ini=0, fim=fim("f1") + .25, html=f'''
<div style="font:400 110px/1 'Archivo Black';margin-bottom:15px">{DATA}</div>
<div class="dt" style="font-size:37px;background:#ff2a1f;color:#fff">ALERTA DA SEMANA + 15 DIAS</div>
<div class="t1" style="font-size:121px;color:#ffad34">ATÉ 266,1 MM</div>
<div class="t4" style="font-size:62px">OESTE PAULISTA</div>
<div class="t4" style="font-size:35px">PREVISTO ATÉ DOMINGO · 06/12</div>
<div style="font:400 116px/1.01 'Archivo Black';margin-top:22px;color:#ffd23f">SUA RUA<br>ALAGA?</div>
''')]


def painel(fid, titulo, v, unid, palavra, desc, cor="#5ec8ff"):
    return dict(ini=ini(fid), fim=fim(fid), k=titulo, l=desc, borda=cor,
                contador=dict(de=0, ate=v, dec=1, ini=chega(fid, palavra), dur=1.0, cor=cor, unid=unid))


paineis = [
    painel("f2", "Oeste paulista · previsto domingo 06/12", 139.4, "MM", "139,4", "266,1 mm na semana · ponto da grade"),
    painel("f3", f"Sudoeste de MS · previsto {SEM}", 172.3, "MM", "172,3", "Ponto da grade · pico sábado, 05/12"),
    painel("f4", "Perto de Itacoatiara · previsto quinta 03/12", 99.6, "MM", "99,6", "Chuva em um ponto no Amazonas"),
    painel("f5", "Interior do Piauí · previsto domingo 06/12", 41.8, "°C", "41,8", "Temperatura máxima pontual", "#ff704d"),
    painel("f6", "Sul gaúcho · previsto quinta 03/12", 11.8, "°C", "11,8", "Temperatura mínima pontual", "#9fd8ff"),
    painel("f7", "Interior do RJ · previsto domingo 06/12", 70.9, "KM/H", "70,9", "Rajada máxima pontual", "#ffd23f"),
    dict(ini=ini("f8"), fim=fim("f8"), k="INMET · ALERTAS LARANJA",
         itens=[dict(t=ini("f8"), txt="Chuva em áreas de MG e RJ até segunda, 9h"),
                dict(t=em("f8", "terça"), txt="Terça · tempestade em áreas do Sul e de MS")],
         borda="#ff8c1a"),
    dict(ini=ini("f9"), fim=fim("f9"), k=f"TENDÊNCIA · {TEND}",
         itens=[dict(t=ini("f9"), txt="DIAS 8 A 15"), dict(t=ini("f9"), txt="PODE MUDAR")],
         borda="#ffd23f"),
    dict(ini=ini("f10"), fim=fim("f10"), k=f"TENDÊNCIA · {TEND} · PODE MUDAR",
         itens=[dict(t=em("f10", "Porto"), txt="Mais chuva em Porto Velho"),
                dict(t=em("f10", "Belo"), txt="Mais chuva em Belo Horizonte")],
         borda="#ffd23f"),
    dict(ini=ini("f11"), fim=fim("f11"), k="COMENTA AQUI",
         itens=[dict(t=em("f11", "região"), txt="Sua região"),
                dict(t=em("f11", "cidade"), txt="Sua cidade"),
                dict(t=em("f11", "tempo"), txt="Como está o tempo aí?")],
         borda="#ffd23f"),
]
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f12", "inema.club"), fim=DUR, a="inema.club", b="aprenda de graça sobre inteligência artificial")
OM = f"<b>Open-Meteo</b> · previsão lida em {DATA}"
fontes = [
    dict(ini=-.5, fim=ini("f8"), html=f"{OM} · grade de 1,5° · valores pontuais"),
    dict(ini=ini("f8"), fim=ini("f9"), html=f"<b>INMET</b> · avisos 56536 e 56546 · consulta em {DATA}"),
    dict(ini=ini("f9"), fim=ini("f11"), html=f"{OM} · <b>TENDÊNCIA 07–14/12 · PODE MUDAR</b>"),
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
    a["fim"] = min(max(a["fim"], b["ini"]), b["ini"])


C={"layout":"canto" if CANTO else "avatar" if AVATAR else "cheio","padding_baixo":640 if CANTO else 820,"padding_topo":560,"duracao":DUR,"marca":"INEMA · ALERTA DA SEMANA","selo":f"PREVISÃO · {SEM}","camera":camera,"sat":SAT,"estados":estados,"colunas":colunas,"pinos":pinos,"hero":hero,"paineis":paineis,"cta":cta,"club":club,"fontes":fontes,"legenda":legenda}
(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';')
print(f'cena.js ok · {DUR}s · {len(legenda)} legendas · semana {SEM} · tendência {TEND}')
