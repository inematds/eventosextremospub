#!/usr/bin/env python3
"""Clima do DIA 28/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "28/12/2026"
MET = "Meteorologia · " + DATA
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / (os.environ.get("TEMPOS") or ("avatar/tempos.json" if AVATAR else "tempos.json"))).read_text())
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
    palavras = FALA[fid]["palavras"]
    chave = n(palavra)
    exatas = [p["t"] for p in palavras if n(p["w"]) == chave]
    if len(exatas) < k:
        raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in palavras))
    return exatas[k - 1]


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.6, 2)
LAR, AZUL = [255, 140, 26], [60, 150, 255]

# A camada estadual indica presença de municípios avisados, não área integral.
AV = json.loads((B / "inmet_avisos_ativos.json").read_text())
avisos = {a["id"]: a for a in AV["hoje"]}
UFCOD = dict(zip(
    "11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 31 32 33 35 41 42 43 50 51 52 53".split(),
    "RO AC AM RR PA AP TO MA PI CE RN PB PE AL SE BA MG ES RJ SP PR SC RS MS MT GO DF".split(),
))

def municipios_alerta(id_, descricao, nivel, contagem, inicio, final):
    aviso = avisos[id_]
    assert (aviso["descricao"], aviso["severidade"]) == (descricao, nivel)
    assert (aviso["inicio"], aviso["fim"]) == (inicio, final)
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return {UFCOD[c[:2]] for c in codigos}


N_CALOR = 1940
ufs_tempestade = municipios_alerta(56897, "Tempestade", "Perigo Potencial", 1245,
                                   "2026-12-28 00:00", "2026-12-28 23:59")
ufs_calor = municipios_alerta(56876, "Onda de Calor", "Grande Perigo", N_CALOR,
                              "2026-12-27 08:45", "2026-12-29 23:59")
assert ufs_tempestade == {"RS", "SC", "PR", "SP", "MS"}
assert ufs_calor == {"GO", "RJ", "SP", "BA", "MG", "PI", "MT", "MS", "DF", "TO", "PR"}

# Chuva somada de hoje a domingo (28/12 a 03/01) nas capitais das áreas citadas pelo boletim.
PREV7 = json.loads((B / "previsao7d.json").read_text())
assert (PREV7["dias"][0], PREV7["dias"][-1]) == ("2026-12-28", "2027-01-03")
MM = {c: round(v) for c, v in PREV7["acumulado_7d_top"]}

CORTE_CAPA = 2.0
# Uma parada por fala: (lon, lat, zoom, pitch, bearing)
regioes = {
    "f1": (-51.0, -21.4, 4.9, 12, -4),    # São Paulo e Mato Grosso do Sul
    "f2": (-48.4, -20.6, 5.2, 12, 4),     # centro-norte paulista
    "f3": (-52.0, -28.6, 4.8, 12, -4),    # Sul
    "f4": (-53.4, -29.7, 5.4, 14, 4),     # Rio Grande do Sul
    "f5": (-50.0, -27.3, 6.0, 16, -5),    # Santa Catarina
    "f6": (-51.9, -24.9, 5.3, 10, 3),     # Paraná no satélite
    "f7": (-43.6, -22.5, 5.7, 14, -5),    # Rio de Janeiro
    "f8": (-51.6, -28.2, 4.8, 12, 4),     # frente fria no Sul
    "f9": (-51.0, -26.6, 4.8, 50, -12),   # colunas da chuva prevista: Sul
    "f10": (-41.2, -8.6, 4.6, 12, -3),    # Nordeste
    "f11": (-54.1, -14.0, 3.6, 2, -2),    # comentário
    "f12": (-55.0, -14.0, 3.5, 0, 0),     # CTA
}
# Segunda parada dentro da mesma fala: (palavra, destino)
SEGUNDA = {
    "f2": ("calor", (-43.0, -12.6, 4.2, 10, -4)),   # norte de Minas e Nordeste
    "f3": ("Hoje", (-49.6, -28.0, 6.0, 30, 8)),     # Morro da Igreja
    "f7": ("leste", (-52.9, -20.7, 5.4, 14, 5)),    # leste de Mato Grosso do Sul
    "f8": ("centro", (-50.8, -16.4, 4.3, 10, -4)),  # centro do país
    "f9": ("Amazonas", (-63.6, -6.6, 4.4, 50, 6)),  # colunas: Amazonas, Acre e Rondônia
}
GIRO = {"f11": 0, "f12": 0}
camera = []


def chave(t, loc, giro=0, zoom_extra=0):
    lon, lat, zoom, pitch, bearing = loc
    camera.append(dict(t=t, lon=lon, lat=lat, zoom=zoom + zoom_extra,
                       pitch=pitch, bearing=bearing + giro))


for i, (fid, loc) in enumerate(regioes.items()):
    inicio, final = ini(fid), fim(fid)
    chegada = 0 if i == 0 else inicio + min(.32, (final - inicio) * .16)
    saida = final - min(.35, (final - inicio) * .20)
    chave(chegada, loc)
    if fid in SEGUNDA:
        palavra, destino = SEGUNDA[fid]
        troca = em(fid, palavra)
        chave(troca - .35, loc, 3, .04)
        chave(troca + .45, destino)
        chave(saida, destino, 5, .06)
    else:
        chave(saida, loc, GIRO.get(fid, 5), .06)
chave(DUR, regioes["f12"])
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera


def suavizar_borda(src, infravermelho=False):
    """Transição geográfica da imagem regional para o fundo global."""
    destino = src.with_name(src.stem + "-camada.webp")
    if not destino.exists() or destino.stat().st_mtime < src.stat().st_mtime:
        with Image.open(src) as original:
            img = original.convert("RGBA")
        w, h = img.size
        margem = .15 if infravermelho else .25
        mx, my = round(w * margem), round(h * margem)
        x, y = Image.new("L", (w, 1)), Image.new("L", (1, h))
        x.putdata([round(255 * min(1, i / mx, (w-1-i) / mx)) for i in range(w)])
        y.putdata([round(255 * min(1, i / my, (h-1-i) / my)) for i in range(h)])
        borda = ImageChops.multiply(x.resize((w, h)), y.resize((w, h)))
        if infravermelho:
            # A paleta GOES realça as nuvens frias em cores. Torna o fundo
            # cinza transparente para manter a continuidade com o mapa.
            r, g, b, _ = img.split()
            amplitude = ImageChops.subtract(ImageChops.lighter(ImageChops.lighter(r, g), b),
                                            ImageChops.darker(ImageChops.darker(r, g), b))
            opacidade = amplitude.point([min(255, max(0, (v-12)*7)) for v in range(256)])
            img.putalpha(ImageChops.multiply(borda, opacidade))
        else:
            img.putalpha(borda.point(lambda v: round(v * .48)))
        img.save(destino, quality=88)
    return str(destino.relative_to(AQUI))

web = AQUI / "sat/web"
TS = json.loads((web / "ir_tempos.json").read_text())
BONS, TS_VALIDOS = [], []
assert len(TS) == 49 and TS == sorted(set(TS))
for i, z in enumerate(TS):
    src = web / f"ir{i:02d}.jpg"
    with Image.open(src) as img:
        if ImageStat.Stat(img.convert("L")).stddev[0] < 3:
            continue
    BONS.append(suavizar_borda(src, infravermelho=True))
    TS_VALIDOS.append(z)
assert len(TS_VALIDOS) == len(TS), "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f6"), fim("f6")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · IR"))
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0),
    dict(src="capa-dia/granizo.png", ini=em("f4", "granizo"), fim=fim("f4"),
         fade=.18, zoom=.03, selo="ilustração"),
    dict(src="capa-dia/enxurrada.png", ini=em("f5", "bomba"), fim=em("f5", "região") - .1,
         fade=.18, zoom=.03, selo="ilustração"),
]

def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


AMARELO = [248, 195, 48]
SUL = {"RS", "SC", "PR"}
estados = [
    estado("sp-ms-quarta", "f1", {"SP", "MS"}, LAR, .36, inicio=CORTE_CAPA),
    estado("sp-hoje", "f2", {"SP"}, LAR, .36, final=em("f2", "calor")),
    estado("inmet-56876", "f2", ufs_calor - {"PR", "TO"}, LAR, .32, inicio=em("f2", "calor")),
    estado("sul-sabado", "f3", SUL, LAR, .34, final=em("f3", "Hoje")),
    estado("sul-hoje", "f3", {"SC"}, AZUL, .32, inicio=em("f3", "Hoje")),
    estado("rs-trovoada", "f4", {"RS"}, AZUL, .36),
    estado("sc-pancadas", "f5", {"SC"}, AZUL, .34),
    estado("inmet-56897", "f6", ufs_tempestade, AMARELO, .20),
    estado("rj-terca", "f7", {"RJ"}, LAR, .38, final=em("f7", "leste")),
    estado("ms-terca", "f7", {"MS"}, LAR, .38, inicio=em("f7", "leste")),
    estado("sul-frente", "f8", SUL, AZUL, .36, final=em("f8", "centro")),
    estado("centro-quente", "f8", {"GO", "DF", "MT", "MS"}, LAR, .36, inicio=em("f8", "centro")),
    estado("chuva-semana", "f9", SUL | {"AM", "AC", "RO"}, AZUL, .26),
    estado("chuva-janeiro", "f10", {"BA", "SE", "AL", "PE", "PB", "RN", "CE", "PI", "MA"}, AZUL, .32),
]

# Colunas 3D: chuva PREVISTA (Open-Meteo) nas capitais das áreas do boletim; cada uma sobe na palavra da área.
CID = {"Porto Alegre": (-51.23, -30.03, "chuva"), "Curitiba": (-49.27, -25.43, "chuva"),
       "Manaus": (-60.02, -3.10, "Amazonas"), "Rio Branco": (-67.81, -9.97, "Acre"),
       "Porto Velho": (-63.90, -8.76, "Rondônia")}
COL_INI, COL_FIM = ini("f9"), fim("f9")
VARRE = .45
colunas = [dict(id="semana", ini=COL_INI, fim=COL_FIM,
                dados=[dict(id=c, p=[lon, lat], v=MM[c], cor=[94, 200, 255]) for c, (lon, lat, _) in CID.items()],
                cor=AZUL, escala=11000, raio=55000, varredura=VARRE,
                ordem={c: (em("f9", pal) - COL_INI - .5) / VARRE for c, (_, _, pal) in CID.items()})]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=64):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "Paulo", "São Paulo", "MAIS DE 40 °C NA QUARTA", -48.6, -21.4)
pin("f1", "Mato", "Mato Grosso do Sul", "MAIS DE 40 °C NA QUARTA", -54.6, -20.6, h=190)
pin("f2", "paulista", "Centro-norte paulista", "34 A 39 °C HOJE", -48.6, -21.2, em("f2", "calor"))
pin("f2", "Minas", "Norte de Minas", "CALOR FORTE", -43.9, -16.3)
pin("f2", "Nordeste", "Nordeste", "CALOR FORTE", -41.0, -8.6)
pin("f3", "Morro", "Morro da Igreja", "9,8 °C HOJE", -49.48, -28.13)
pin("f4", "Rio", "Rio Grande do Sul", "TROVOADA À TARDE E À NOITE", -53.4, -29.6, em("f4", "granizo"))
pin("f5", "Ituporanga", "Ituporanga", "BOMBA D'ÁGUA ONTEM", -49.60, -27.41)
pin("f6", "oeste", "Sul e oeste do Paraná", "CHUVA CONCENTRADA", -53.0, -25.7)
pin("f6", "norte", "Norte do Paraná", "PODE CAIR FORTE", -51.2, -23.3, h=120)
pin("f7", "Rio", "Rio de Janeiro", "35 A 38 °C NA TERÇA", -43.25, -22.88, em("f7", "leste"))
pin("f7", "leste", "Leste de MS", "ATÉ 40 °C NA TERÇA", -52.2, -20.8)
pin("f8", "Sul", "Sul", "TEMPERATURA CAI NA QUINTA", -51.6, -27.9, em("f8", "centro"))
pin("f8", "centro", "Centro do país", "CONTINUA QUENTE", -51.5, -16.2)
ALT = {"Porto Alegre": 260, "Curitiba": 200, "Manaus": 190, "Rio Branco": 230, "Porto Velho": 410}
for _c, (_lon, _lat, _pal) in CID.items():
    pin("f9", _pal, _c, f"{MM[_c]} mm", _lon, _lat, em("f9", "Amazonas") if _pal == "chuva" else None, h=ALT[_c])
pin("f10", "Nordeste", "Nordeste", "CHUVA DEVE AUMENTAR", -41.0, -8.6)

paineis = []


def painel(fid, k, linhas=(), inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid, pal), txt=txt) for pal, txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))


def contador(fid, palavra, ate, unid, cor="#ffad50", de=0, faixa=None, dec=0):
    chegada = em(fid, palavra)
    assert paineis[-1]["ini"] < chegada < paineis[-1]["fim"]
    dur = min(1., chegada - paineis[-1]["ini"])
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=chegada - dur, dur=dur,
                                   dec=dec, cor=cor, unid=unid, faixa=faixa)


painel("f1", "SÃO PAULO E MATO GROSSO DO SUL · MAIS DE")
contador("f1", "40", 40, "°C", de=35, faixa="PREVISÃO PARA QUARTA, 30/12")
painel("f2", "CENTRO-NORTE PAULISTA · HOJE · ATÉ", fim_painel=em("f2", "calor"))
contador("f2", "39", 39, "°C", de=34, faixa="MÁXIMA PREVISTA HOJE")
painel("f2", "BRASIL · AVISO DE ONDA DE CALOR", inicio=em("f2", "calor"), l="INMET · " + DATA)
contador("f2", "Minas", N_CALOR, "CIDADES", cor="#ff6a4d", de=1000, faixa="GRANDE PERIGO · ATÉ TERÇA, 29/12")
painel("f3", "SUL · SÁBADO · CHEGOU A", fim_painel=em("f3", "Hoje"))
contador("f3", "42", 42, "°C", de=36, faixa="CALOR DE SÁBADO, 26/12")
painel("f3", "MORRO DA IGREJA (SC) · HOJE", inicio=em("f3", "Hoje"))
contador("f3", "9,8", 9.8, "°C", cor="#96d2ff", de=18, faixa="TEMPERATURA REGISTRADA", dec=1)
painel("f4", "RIO GRANDE DO SUL · HOJE", [("trovoada", "CHUVA COM TROVOADA"),
                                           ("tarde", "PRINCIPALMENTE À TARDE E À NOITE"),
                                           ("granizo", "PODE TER GRANIZO E VENTO")])
painel("f5", "SANTA CATARINA · ONTEM", [("bomba", "BOMBA D'ÁGUA COM PREJUÍZO"),
                                         ("Ituporanga", "REGIÃO DE ITUPORANGA")], fim_painel=em("f5", "Hoje"))
painel("f5", "SANTA CATARINA · HOJE", [("pode", "PODE OCORRER ALGO PARECIDO")], inicio=em("f5", "Hoje"))
painel("f6", "PARANÁ · HOJE", [("sul", "CHUVA NO SUL E NO OESTE"),
                                ("forte", "PODE CAIR FORTE NO NORTE")])
painel("f7", "CIDADE DO RIO · TERÇA · ATÉ", fim_painel=em("f7", "leste"))
contador("f7", "38", 38, "°C", de=33, faixa="PREVISÃO PARA 29/12")
painel("f7", "LESTE DE MATO GROSSO DO SUL · TERÇA · ATÉ", inicio=em("f7", "leste"))
contador("f7", "40", 40, "°C", de=35, faixa="PREVISÃO PARA 29/12")
painel("f8", "SUL · QUINTA, 31/12", [("frente", "FRENTE FRIA"),
                                      ("temperatura", "TEMPERATURA DEVE CAIR")], fim_painel=em("f8", "centro"))
painel("f8", "CENTRO DO PAÍS · QUINTA", [("quente", "CONTINUA QUENTE")], inicio=em("f8", "centro"))
painel("f9", "ATÉ DOMINGO, 03/01 · PREVISÃO", [("chuva", "CHUVA MAIS SIGNIFICATIVA"),
                                                ("Sul", "SUL, AMAZONAS, ACRE E RONDÔNIA")],
       l="Meteorologia · Open-Meteo · " + DATA)
painel("f10", "NORDESTE · PREVISÃO", [("chuva", "CHUVA DEVE AUMENTAR"),
                                       ("5", "A PARTIR DE 5 OU 6 DE JANEIRO")])
painel("f11", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club", img=False)

fontes = [
    dict(ini=em("f2", "calor"), fim=fim("f2"),
         html="INMET · Laranja: DF e UFs com 10 ou mais cidades em aviso de onda de calor"),
    dict(ini=IR_INI, fim=IR_FIM,
         html="NOAA / GOES-19 · " + IR_JANELA
              + "<br>INMET · Amarelo: UFs com aviso local de tempestade (perigo potencial)"),
    dict(ini=COL_INI, fim=COL_FIM,
         html="Colunas: chuva prevista de 28/12 a 03/01 nas capitais · Open-Meteo"),
]

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "chove": "#5ec8ff", "umidade": "#5ec8ff", "pancadas": "#5ec8ff", "pancadao": "#5ec8ff", "toro": "#5ec8ff",
         "frio": "#96d2ff", "amanhecer": "#96d2ff", "graus": "#ff2a1f", "granizo": "#ff2a1f", "tempestade": "#ff2a1f", "sobe": "#ff2a1f",
         "alerta": "#ff8c1a", "vento": "#ff8c1a", "calor": "#ff8c1a", "acima": "#ff2a1f", "abaixo": "#ff8c1a", "baixa": "#ff8c1a",
         "comenta": AM, "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "sao", "paulo", "minas", "brasil", "nordeste", "piaui", "serra", "curitiba", "porto", "alegre", "oeste", "paulista",
         "rio", "sertao", "maranhao", "pernambuco", "paraiba", "bahia", "amazonia", "pais", "inemaclub", "onde"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    assert t["palavras"], t["id"]
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        if bloco and len(" ".join(b["w"] for b in bloco) + " " + w) > 19:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": t["palavras"][i - 1]["f"] + .12, "palavras": bloco})
            bloco = []
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(a["fim"], b["ini"])

C = {'layout':'canto' if CANTO else 'avatar' if AVATAR else 'cheio','padding_baixo':640 if CANTO else 820,'padding_topo':290,'duracao':DUR,
'marca':'INEMA · CLIMA DO DIA','selo':DATA + ' · Meteorologia', 'camera':camera,'sat':SAT,'imagens':[],'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'fontes':fontes,'legenda':legenda}
# Ajuste local de composição: capa limpa durante os dois segundos iniciais.
# O motor compartilhado permanece intacto; --canto recebe o mesmo comportamento.
AJUSTE = """
window.addEventListener('load', () => {
  const render = window.render;
  const paineisComContador = window.CENA.paineis.filter(p => p.contador);
  document.getElementById('marca').style.whiteSpace = 'nowrap';
  if (window.CENA.layout === 'canto') {
    document.getElementById('fonte').style.fontSize = '21px';
  }
  const vinheta = document.getElementById('vinheta');
  const camada = document.createElement('div');
  camada.style.cssText = 'position:absolute;inset:0 0 auto;height:220px;pointer-events:none;'
    + 'background:linear-gradient(#05080c 12%,rgba(5,8,12,.9) 45%,transparent)';
  vinheta.appendChild(camada);
  window.render = async function(t) {
    await render(t);
    const naCapa = t < window.CENA.telas[0].fim;
    document.querySelector('#telas .tl').style.opacity = naCapa ? '1' : '0';
    for (const id of ['topo', 'leg', 'pinos', 'vinheta']) {
      document.getElementById(id).style.opacity = naCapa ? '0' : '1';
    }
    const painel = paineisComContador.find(p => t >= p.ini && t <= p.fim);
    if (painel) {
      const c = painel.contador;
      const numero = document.querySelector('#painel .n');
      const unidade = document.querySelector('#painel .u');
      if (numero && unidade && t < c.ini) {
        numero.style.display = 'none';
        unidade.style.display = 'none';
      }
      if (numero && t < c.ini + c.dur) {
        const formatar = (valor) => valor.toLocaleString('pt-BR', {
          minimumFractionDigits: c.dec, maximumFractionDigits: c.dec
        });
        if (numero.textContent === formatar(c.ate)) {
          numero.textContent = formatar(c.ate - Math.sign(c.ate - c.de) * 10 ** -c.dec);
        }
      }
      if (unidade && c.faixa && t >= c.ini + c.dur) {
        const faixa = document.createElement('div');
        faixa.className = 'k';
        faixa.textContent = c.faixa;
        unidade.after(faixa);
      }
    }
    // Mantém a caixa inteira em tela sem mudar a posição geográfica do pino.
    for (const caixa of document.querySelectorAll('.pino .cx')) {
      const borda = caixa.getBoundingClientRect();
      const dx = borda.left < 28 ? 28 - borda.left : Math.min(0, 1052 - borda.right);
      caixa.style.transform = `translateX(${dx}px)`;
    }
  };
});
"""
for tela in telas:
    with Image.open(AQUI / tela["src"]) as img:
        assert img.size == (1080, 1920), (tela["src"], img.size)

(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';'+AJUSTE)
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(ufs_tempestade | ufs_calor)} UFs com municípios avisados')
