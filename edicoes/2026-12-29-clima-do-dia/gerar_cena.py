#!/usr/bin/env python3
"""Clima do DIA 29/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "29/12/2026"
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


N_CALOR, N_LARANJA = 1940, 411
ufs_calor = municipios_alerta(56912, "Onda de Calor", "Grande Perigo", N_CALOR,
                              "2026-12-27 08:45", "2026-12-30 23:59")
ufs_laranja = municipios_alerta(56911, "Tempestade", "Perigo", N_LARANJA,
                                "2026-12-29 08:45", "2026-12-29 23:59")
ufs_tempestade = municipios_alerta(56895, "Tempestade", "Perigo Potencial", 790,
                                   "2026-12-29 00:00", "2026-12-29 23:59")
assert ufs_calor == {"GO", "RJ", "SP", "BA", "MG", "PI", "MT", "MS", "DF", "TO", "PR"}
assert ufs_laranja == {"RS", "SC"}
assert ufs_tempestade == {"RS", "SC", "PR", "MS"}

# Chuva prevista em 7 dias (29/12 a 04/01) nas capitais do Norte citadas pelo boletim.
PREV7 = json.loads((B / "previsao7d.json").read_text())
assert (PREV7["dias"][0], PREV7["dias"][-1]) == ("2026-12-29", "2027-01-04")
MM = {c: round(v) for c, v in PREV7["acumulado_7d_top"]}
assert MM["Manaus"] == 97

CORTE_CAPA = 2.0
# Uma parada por fala: (lon, lat, zoom, pitch, bearing)
regioes = {
    "f1": (-49.0, -17.4, 4.1, 10, -4),    # área do aviso de calor
    "f2": (-89.0, 1.0, 3.5, 4, 0),       # Pacífico junto ao Peru
    "f3": (-108.0, 5.0, 3.4, 2, 0),      # faixa quente do Pacífico
    "f4": (-45.2, -19.6, 4.7, 12, -4),    # Sudeste
    "f5": (-52.6, -29.0, 5.0, 12, 4),     # Sul
    "f6": (-63.6, -6.6, 4.4, 50, -10),    # colunas da chuva prevista: Norte
    "f7": (-51.5, -15.6, 4.3, 12, -4),    # Brasil Central
    "f8": (-48.6, -17.6, 4.1, 12, 5),     # Centro-Oeste e Sudeste
    "f9": (-42.4, -12.2, 5.2, 14, -5),    # Bahia e Irecê
    "f10": (-48.0, -7.0, 4.3, 12, 4),     # PA, TO, MA, PI
    "f11": (-54.1, -14.0, 3.6, 2, -2),    # comentário
    "f12": (-55.0, -14.0, 3.5, 0, 0),     # CTA
}
# Segunda parada dentro da mesma fala: (palavra, destino)
SEGUNDA = {
    "f4": ("em", (-41.5, -10.5, 4.6, 12, 4)),
    "f7": ("Sul", (-51.6, -28.2, 4.8, 12, 4)),
}
GIRO = {"f2": 0, "f3": 0, "f11": 0, "f12": 0}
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
        # parada curta (avatar fala mais rápido): giro proporcional ao tempo
        chave(saida, destino, 5 * min(1, saida - troca - .45), .06)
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
IR_INI, IR_FIM = ini("f5"), em("f5", "Rio")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · IR"))
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0),
    dict(src="capa-dia/chuva-sul.png", ini=em("f5", "Rio"), fim=fim("f5"),
         fade=.18, zoom=.03, selo="ilustração"),
    dict(src="capa-dia/seca.png", ini=em("f10", "Preocupa"), fim=em("f10", "Pará") - .1,
         fade=.18, zoom=.03, selo="ilustração"),
]
ANOMALIA_DATA = "28/12/2026"
anomalia = dict(src="sat/web/anomalia.png", bbox=[-180, -60, 180, 75],
                ini=ini("f2"), fim=fim("f3"), alfa=.84, fade=.45)

def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


AMARELO = [248, 195, 48]
SUL = {"RS", "SC", "PR"}
SUDESTE = {"SP", "RJ", "MG", "ES"}
CENTRO = {"MT", "MS", "GO", "DF"}
VERMELHO = [255, 60, 45]
estados = [
    estado("inmet-56912", "f1", ufs_calor - {"PR", "TO"}, VERMELHO, .36, inicio=CORTE_CAPA),
    estado("pouca-chuva-se", "f4", SUDESTE, LAR, .34),
    estado("pouca-chuva-ne", "f4", {"BA", "SE"}, LAR, .30, inicio=em("f4", "parte")),
    estado("inmet-56895", "f5", ufs_tempestade - {"RS"}, AMARELO, .22, final=IR_FIM),
    estado("inmet-56911", "f5", {"RS"}, LAR, .44, final=IR_FIM),
    estado("chuva-norte", "f6", {"AM", "AC", "RO"}, AZUL, .26),
    estado("calor-centro", "f7", CENTRO, LAR, .38, final=em("f7", "Sul")),
    estado("sul-esfria", "f7", SUL, AZUL, .36, inicio=em("f7", "Sul")),
    estado("chuva-co", "f8", CENTRO, AZUL, .34, inicio=em("f8", "chuva")),
    estado("chuva-se", "f8", SUDESTE, AZUL, .34, inicio=em("f8", "Sudeste")),
    estado("chuva-ba", "f9", {"BA"}, AZUL, .36),
    estado("falta-chuva", "f10", {"PA", "TO", "MA", "PI"}, LAR, .38),
]

# Colunas 3D: chuva PREVISTA (Open-Meteo); cada uma sobe na palavra do estado.
CID = {"Rio Branco": (-67.81, -9.97, "Acre"), "Porto Velho": (-63.90, -8.76, "Rondônia"),
       "Manaus": (-60.02, -3.10, "Amazonas")}
COL_INI, COL_FIM = ini("f6"), fim("f6")
VARRE = .45
colunas = [dict(id="semana", ini=COL_INI, fim=COL_FIM,
                dados=[dict(id=c, p=[lon, lat], v=MM[c], cor=[94, 200, 255]) for c, (lon, lat, _) in CID.items()],
                cor=AZUL, escala=9000, raio=55000, varredura=VARRE,
                ordem={c: (em("f6", pal) - COL_INI - .5) / VARRE for c, (_, _, pal) in CID.items()})]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=64):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "vermelho", "Onda de calor", "GRANDE PERIGO ATÉ 30/12", -47.5, -18.0)
pin("f2", "Peru", "Perto do Peru", "+4,8 °C", -84.0, -5.0)
pin("f3", "El", "El Niño", "COMEÇA A PERDER FORÇA", -118.0, 0)
pin("f4", "chuva", "Sudeste", "POUCA CHUVA ATÉ 5/01", -46.2, -20.6, em("f4", "parte"))
pin("f4", "parte", "Parte do Nordeste", "POUCA CHUVA ATÉ 5/01", -41.5, -11.0)
pin("f5", "cidades", "Rio Grande do Sul", "410 DAS 411 CIDADES", -53.4, -29.6, IR_FIM)
ALT = {"Rio Branco": 230, "Porto Velho": 330, "Manaus": 330}
for _c, (_lon, _lat, _pal) in CID.items():
    pin("f6", _pal, _c, f"{MM[_c]} mm", _lon, _lat, h=ALT[_c])
pin("f7", "Central", "Brasil Central", "CALOR ATÉ 7/01", -51.5, -15.6, em("f7", "Sul"))
pin("f7", "Sul", "Sul", "COMEÇA A ESFRIAR ANTES", -51.6, -27.9)
pin("f8", "Centro-Oeste", "Centro-Oeste", "CHUVA DEVE AUMENTAR", -54.0, -15.4)
pin("f8", "Sudeste", "Sudeste", "CHUVA DEVE AUMENTAR", -45.6, -20.4)
pin("f9", "inclusive", "Irecê", "CHUVA DEVE AUMENTAR", -41.86, -11.30)
for _pal, _nome, _lon, _lat in (("Pará", "Pará", -52.6, -4.2), ("Tocantins", "Tocantins", -48.3, -10.4),
                                ("Maranhão", "Maranhão", -45.4, -5.0), ("Piauí", "Partes do Piauí", -42.6, -8.4)):
    pin("f10", _pal, _nome, "", _lon, _lat)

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


painel("f1", "BRASIL · ALERTA VERMELHO DE CALOR", fim_painel=em("f1", "tempo") - .1, l="INMET · " + DATA)
contador("f1", "1.940", N_CALOR, "CIDADES", cor="#ff6a4d", de=1000, faixa="GRANDE PERIGO · ATÉ QUARTA, 30/12")
painel("f1", "O TEMPO DEVE VIRAR", [("virar", "ENTRE 4 E 6 DE JANEIRO")], inicio=em("f1", "tempo") - .1)
painel("f2", "PACÍFICO · PERTO DO PERU")
contador("f2", "4,8", 4.8, "°C", de=2, faixa="ACIMA DO NORMAL", dec=1)
painel("f3", "EL NIÑO", [("perder", "COMEÇA A PERDER FORÇA"), ("forte", "MUITO FORTE ATÉ MARÇO")])
painel("f4", "ATÉ 5 DE JANEIRO · PREVISÃO", [("chuva", "CHUVA AINDA NÃO GANHA CORPO"),
                                              ("Sudeste", "SUDESTE E PARTE DO NORDESTE")])
painel("f5", "SUL · ALERTA LARANJA DE TEMPESTADE", fim_painel=IR_FIM, l="INMET · " + DATA)
contador("f5", "411", N_LARANJA, "CIDADES", de=100, faixa="PERIGO · HOJE")
painel("f5", "RIO GRANDE DO SUL · JANEIRO", [("excesso", "EXCESSO DE CHUVA")], inicio=IR_FIM)
painel("f6", "NORTE · PREVISÃO", [("chover", "DEVE CHOVER BEM")], fim_painel=em("f6", "Manaus") - .1)
painel("f6", "MANAUS · PREVISÃO DE 7 DIAS", inicio=em("f6", "Manaus") - .1, l="Open-Meteo · " + DATA)
contador("f6", "97", MM["Manaus"], "mm", cor="#5ec8ff", faixa="DE 29/12 A 04/01")
painel("f7", "BRASIL CENTRAL · PREVISÃO", [("calor", "CALOR PREDOMINA"), ("7", "ATÉ 7 DE JANEIRO")],
       fim_painel=em("f7", "Sul"))
painel("f7", "SUL · PREVISÃO", [("esfriar", "COMEÇA A ESFRIAR ANTES")], inicio=em("f7", "Sul"))
painel("f8", "O PADRÃO MUDA · PREVISÃO", [("chuva", "CHUVA DEVE AUMENTAR"),
                                          ("calorão", "CALORÃO PERDE FORÇA")])
painel("f9", "BAHIA · PREVISÃO", [("chuva", "CHUVA DEVE AUMENTAR"), ("5", "DEPOIS DE 5 DE JANEIRO")])
painel("f10", "PRÓXIMOS 30 DIAS · PREVISÃO", [("falta", "FALTA DE CHUVA PREOCUPA")])
painel("f11", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club", img=False)

fontes = [
    dict(ini=CORTE_CAPA, fim=fim("f1"),
         html="INMET · Vermelho: DF e UFs com 10 ou mais cidades em aviso de onda de calor"),
    dict(ini=ini("f2"), fim=fim("f3"),
         html="Mapa: anomalia da temperatura do mar · NASA GIBS / GHRSST MUR · " + ANOMALIA_DATA),
    dict(ini=IR_INI, fim=IR_FIM,
         html="NOAA / GOES-19 · " + IR_JANELA
              + "<br>INMET · Laranja: perigo · Amarelo: UFs com perigo potencial"),
    dict(ini=COL_INI, fim=COL_FIM,
         html="Colunas: chuva prevista de 29/12 a 04/01 nas capitais · Open-Meteo"),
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
'marca':'INEMA · CLIMA DO DIA','selo':DATA + ' · Meteorologia', 'camera':camera,'sat':SAT,'imagens':[anomalia],'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'fontes':fontes,'legenda':legenda}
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
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(ufs_tempestade | ufs_calor | ufs_laranja)} UFs com municípios avisados')
