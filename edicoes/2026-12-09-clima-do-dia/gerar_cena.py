#!/usr/bin/env python3
"""Clima do DIA 09/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "09/12/2026"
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

def municipios_alerta(id_, nivel, contagem, inicio):
    aviso = avisos[id_]
    assert (aviso["descricao"], aviso["severidade"]) == ("Tempestade", nivel)
    assert aviso["inicio"] == f"2026-12-09 {inicio}" and aviso["fim"] == "2026-12-09 23:59"
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return codigos


amarelo = municipios_alerta(56637, "Perigo Potencial", 2095, "00:00")
tempestade = municipios_alerta(56646, "Perigo", 1169, "09:00")
ufs_amarelo = {UFCOD[c[:2]] for c in amarelo}
ufs_tempestade = {UFCOD[c[:2]] for c in tempestade}
assert ufs_tempestade == {"MS", "PR", "RS", "SC", "SP"}

CORTE_CAPA = 2.0
# Longitude, latitude, zoom, inclinação e rotação, em ordem de fala.
regioes = [
    (-51.4, -27.2, 4.45, 8, -4),    # Sul
    (-52.8, -24.9, 4.05, 13, -10),  # instabilidade sobre Sul, MS e SP
    (-51.5, -27.8, 4.65, 10, -2),   # norte gaúcho a Paraná
    (-54.0, -16.8, 3.55, 3, 0),     # aviso nacional
    (-51.1, -22.2, 4.38, 9, 7),    # MS, SP e sul de MG
    (-65.7, -6.9, 4.05, 7, -6),    # oeste amazônico, depois semiárido
    (-44.0, -12.7, 4.9, 9, 4),     # oeste baiano
    (-54.1, -13.5, 3.35, 3, 0),    # temperatura no Brasil
    (-51.1, -30.9, 4.8, 12, 8),    # litoral gaúcho, depois Rio
    (-51.1, -27.4, 4.72, 54, -16), # chuva prevista no Sul
    (-54.0, -14.7, 3.45, 5, -3),   # pergunta
    (-54.2, -14.2, 3.35, 0, 0),    # CTA
]
mudancas = {
    "f6": ("semiárido", (-40.2, -8.7, 4.85, 7, 4)),
    "f9": ("sexta", (-43.6, -22.2, 4.85, 8, -5)),
    "f10": ("Campanha", (-53.6, -30.0, 4.8, 9, 4)),
}
camera = []

def chave(t, loc, giro=0, zoom_extra=0):
    lon, lat, zoom, pitch, bearing = loc
    camera.append(dict(t=t, lon=lon, lat=lat, zoom=zoom + zoom_extra,
                       pitch=pitch, bearing=bearing + giro))

for i, loc in enumerate(regioes, 1):
    fid = f"f{i}"
    inicio, final = ini(fid), fim(fid)
    chegada = 0 if i == 1 else inicio + min(.32, (final - inicio) * .16)
    saida = final - min(.4, (final - inicio) * .20)
    chave(chegada, loc)
    giro = 27 if fid == "f10" else 3
    if fid in mudancas:
        palavra, destino = mudancas[fid]
        virada = min(saida - .55, max(chegada + .65, em(fid, palavra)))
        chave(virada - .55, loc, giro, .07)
        chave(virada + .45, destino)
        chave(saida, destino, 3, .07)
    else:
        chave(saida, loc, giro, .07)
chave(DUR, regioes[-1])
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
assert len(TS) == 47 and TS == sorted(set(TS))
for i, z in enumerate(TS):
    src = web / f"ir{i:02d}.jpg"
    with Image.open(src) as img:
        if ImageStat.Stat(img.convert("L")).stddev[0] < 3:
            continue
    BONS.append(suavizar_borda(src, infravermelho=True))
    TS_VALIDOS.append(z)
assert len(TS_VALIDOS) >= 46, "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f2"), fim("f2")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · INFRAVERMELHO"))
GRANIZO_INI = em("f3", "granizo")
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0,
         selo="ILUSTRAÇÃO"),
    dict(src="capa-dia/granizo.png", ini=GRANIZO_INI, fim=fim("f3"), fade=.15,
         zoom=.03, selo="ILUSTRAÇÃO · RISCO DE GRANIZO E RAJADAS"),
]

def estado(id_, fid, lista, cor=AZUL, alfa=.29):
    return dict(id=id_, ini=ini(fid), fim=fim(fid), ufs=sorted(lista), cor=cor, alfa=alfa)

estados = [
    estado("temporal-sul", "f1", ["RS", "SC", "PR"], AZUL, .40),
    estado("faixa-instavel", "f2", ["RS", "SC", "PR", "MS", "SP"], AZUL, .24),
    estado("risco-granizo", "f3", ["RS", "SC", "PR"], AZUL, .35),
    estado("inmet-56637", "f4", ufs_amarelo, [248, 195, 48], .34),
    estado("inmet-56646", "f4", ufs_tempestade, LAR, .62),
    estado("ms-sp-mg", "f5", ["MS", "SP", "MG"], AZUL, .40),
    dict(estado("oeste-amazonia", "f6", ["AM", "AC", "RO"], AZUL, .40),
         fim=em("f6", "semiárido")),
    dict(estado("pouca-chuva", "f6", ["BA", "PI", "PE", "PB", "CE", "RN"], LAR, .22),
         ini=em("f6", "semiárido")),
    estado("calor-bahia", "f7", ["BA"], LAR, .52),
    dict(estado("vento-rs", "f9", ["RS"], LAR, .34), fim=em("f9", "sexta")),
    dict(estado("chuva-rj", "f9", ["RJ"], AZUL, .46), ini=em("f9", "sexta")),
    estado("tendencia-sul", "f10", ["PR", "SC", "RS"], AZUL, .18),
]

previsao = json.loads((B / "previsao7d.json").read_text())
assert previsao["dias"] == [f"2026-12-{d:02d}" for d in range(9, 16)]
previsao_capitais = dict(previsao["acumulado_7d_top"])
capitais = [
    ("Curitiba", -49.27, -25.43, [171, 194, 255]),
    ("Porto Alegre", -51.23, -30.03, [75, 184, 255]),
    ("Florianópolis", -48.55, -27.59, [102, 220, 211]),
]
col = [dict(id=nome, p=[lon, lat], v=previsao_capitais[nome], cor=cor)
       for nome, lon, lat, cor in capitais]
assert [c["v"] for c in col] == [90.3, 73.4, 50.9]
OM = "Open-Meteo · 09 a 15/12 · previsão pontual"
COL_INI, COL_FIM = ini("f10"), em("f10", "Campanha")
colunas = [dict(id="chuva-ate-terca", ini=COL_INI, fim=COL_FIM, dados=col,
                cor=AZUL, escala=5700, raio=41000, varredura=.13,
                ordem={c["id"]: i for i, c in enumerate(col)})]

pinos = []

def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=48):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))

pin("f1", "Sul", "Sul do Brasil", "RISCO DE TEMPORAL", -51.2, -27.3)
pin("f3", "gaúcho", "Norte gaúcho", "CHUVA FORTE PONTUAL", -52.4, -28.18, em("f3", "Santa"))
pin("f3", "Santa", "Santa Catarina", "CHUVA FORTE PONTUAL", -50.6, -27.2, em("f3", "Paraná"))
pin("f3", "Paraná", "Paraná", "CHUVA FORTE PONTUAL", -51.1, -24.9, GRANIZO_INI)
pin("f5", "centro-sul", "Centro-sul de MS", "CHUVA FORTE PONTUAL", -54.65, -22.22, em("f5", "São"))
pin("f5", "São", "São Paulo", "PANCADAS", -49.25, -23.3, em("f5", "Minas"))
pin("f5", "Minas", "Sul de Minas", "PANCADAS", -46.55, -22.1)
pin("f6", "Amazonas", "Oeste do Amazonas", "PANCADAS ISOLADAS", -68.4, -5.95, em("f6", "Acre"))
pin("f6", "Acre", "Acre", "PANCADAS ISOLADAS", -68.1, -9.8, em("f6", "Rondônia"))
pin("f6", "Rondônia", "Oeste de Rondônia", "PANCADAS ISOLADAS", -64.6, -11.0, em("f6", "semiárido"))
pin("f7", "Bahia", "Oeste da Bahia", "CALOR NESTA QUARTA", -44.99, -12.15)
pin("f9", "litoral", "Litoral gaúcho", "VENTO FORTE NA QUINTA", -50.25, -30.25, em("f9", "sexta"))
pin("f9", "Rio", "Rio de Janeiro", "CHUVA AUMENTA NA SEXTA", -43.2, -22.9)
pin("f10", "Campanha", "Campanha Gaúcha", "CHUVA PODE GANHAR VOLUME", -54.1, -30.75)

paineis = []

def painel(fid, k, linhas=(), inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid, pal), txt=txt) for pal, txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))

def contador(fid, palavra, ate, unid, cor="#ff8c1a", de=0, faixa=None):
    chegada = em(fid, palavra)
    assert chegada < paineis[-1]["fim"]
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=chegada - 1, dur=1,
                                   dec=0, cor=cor, unid=unid, faixa=faixa)

painel("f1", "RISCO NESTA QUARTA", [("Sul", "TEMPORAL NO SUL")])
painel("f2", "INSTABILIDADE EM AVANÇO", [("trovoadas", "CHUVA E TROVOADAS")])
painel("f3", "CHUVA FORTE NO SUL", fim_painel=GRANIZO_INI)
painel("f4", "BRASIL · AVISO DE TEMPESTADE", [
    ("laranja", "LARANJA · PERIGO"),
], l="INMET · 56646 · até 23h59")
contador("f4", "1.169", len(tempestade), "municípios no aviso laranja", "#FACC15")
painel("f5", "CENTRO-SUL · PANCADAS", [
    ("forte", "CHUVA FORTE PONTUAL EM MS"),
    ("pancadas", "PANCADAS EM SP E NO SUL DE MG"),
])
painel("f6", "OESTE DA AMAZÔNIA", [("isoladas", "PANCADAS ISOLADAS")],
       fim_painel=em("f6", "semiárido"))
painel("f6", "SEMIÁRIDO", [("chove", "POUCA CHUVA")], inicio=em("f6", "semiárido"))
painel("f7", "OESTE DA BAHIA · MÁXIMAS")
contador("f7", "40", 40, "°C", de=35, faixa="35 A 40 °C")
painel("f8", "BOA PARTE DO BRASIL · MÁXIMAS")
contador("f8", "34", 34, "°C", de=29, faixa="29 A 34 °C")
painel("f9", "QUINTA · BAIXA PRESSÃO", [("vento", "VENTO FORTE NO LITORAL GAÚCHO")],
       fim_painel=em("f9", "sexta"))
painel("f9", "SEXTA · RIO DE JANEIRO", [("chuva", "CHUVA DEVE GANHAR FORÇA")],
       inicio=em("f9", "sexta"))
painel("f10", "SUL · CHUVA PREVISTA ATÉ TERÇA", [
    ("previsão", f'<span style="color:rgb({",".join(map(str, c["cor"]))})">'
                 f'{c["id"].upper()} · {str(c["v"]).replace(".", ",")} MM</span>') for c in col
], l=OM, fim_painel=COL_FIM)
painel("f10", "CAMPANHA GAÚCHA", [("seco", "DO TEMPO SECO À CHUVA EM EXCESSO")],
       inicio=COL_FIM)
painel("f11", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f12", "inema.club"), fim=DUR, a="APRENDA IA", b="inema.club")

fontes = [
    dict(ini=CORTE_CAPA, fim=fim("f1"), html=MET),
    dict(ini=IR_INI, fim=IR_FIM, html="NOAA / GOES-19 · " + IR_JANELA),
    dict(ini=GRANIZO_INI, fim=fim("f3"), html=MET),
    dict(ini=ini("f4"), fim=fim("f4"),
         html="INMET · Estados com municípios sob aviso · laranja 56646 · amarelo 56637"),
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
'marca':'INEMA · CLIMA DO DIA','selo':'09/12 · Meteorologia', 'camera':camera,'sat':SAT,'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'club':club,'fontes':fontes,'legenda':legenda}
# Ajuste local de composição: capa limpa durante os dois segundos iniciais.
# O motor compartilhado permanece intacto; --canto recebe o mesmo comportamento.
AJUSTE = """
window.addEventListener('load', () => {
  const render = window.render;
  const colunas = window.CENA.colunas[0];
  const paineisComContador = window.CENA.paineis.filter(p => p.contador);
  document.getElementById('marca').style.whiteSpace = 'nowrap';
  const estiloFoto = document.createElement('style');
  estiloFoto.textContent = '#telas .tl:nth-child(2)::after{content:"";position:absolute;inset:0;'
    + 'background:linear-gradient(rgba(5,8,12,.6),transparent 18%),'
    + 'linear-gradient(transparent 48%,rgba(5,8,12,.68) 61%,rgba(5,8,12,.68) 86%,transparent)}'
    + '#telas .tl:nth-child(2) .sl{z-index:1}';
  document.head.appendChild(estiloFoto);
  const vinheta = document.getElementById('vinheta');
  const camada = document.createElement('div');
  camada.style.cssText = 'position:absolute;inset:0 0 auto;height:220px;pointer-events:none;'
    + 'background:linear-gradient(#05080c 12%,rgba(5,8,12,.9) 45%,transparent)';
  vinheta.appendChild(camada);
  window.render = async function(t) {
    await render(t);
    const naCapa = t < window.CENA.telas[0].fim;
    document.querySelector('#telas .tl').style.opacity = naCapa ? '1' : '0';
    for (const id of ['topo', 'leg', 'pinos']) {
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
          numero.textContent = formatar(c.ate - 10 ** -c.dec);
        }
      }
      if (unidade && c.faixa && t >= c.ini + c.dur) {
        const faixa = document.createElement('div');
        faixa.className = 'k';
        faixa.textContent = 'FAIXA: ' + c.faixa;
        unidade.after(faixa);
      }
    }
    // Mantém a caixa inteira em tela sem mudar a posição geográfica do pino.
    for (const caixa of document.querySelectorAll('.pino .cx')) {
      const borda = caixa.getBoundingClientRect();
      const dx = borda.left < 28 ? 28 - borda.left : Math.min(0, 1052 - borda.right);
      caixa.style.transform = `translateX(${dx}px)`;
    }
    const entrada = Math.max(0, (t - colunas.ini + .5) * 2);
    const saida = Math.max(0, (colunas.fim + .5 - t) * 2);
    camada.style.opacity = Math.min(1, entrada, saida);
  };
});
"""
(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';'+AJUSTE)
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(tempestade)} municípios no aviso de tempestade · {len(col)} colunas')
