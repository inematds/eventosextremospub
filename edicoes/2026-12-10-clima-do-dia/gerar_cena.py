#!/usr/bin/env python3
"""Clima do DIA 10/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "10/12/2026"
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
    assert aviso["inicio"] == f"2026-12-10 {inicio}" and aviso["fim"] == "2026-12-10 23:59"
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return codigos


amarelo = municipios_alerta(56653, "Perigo Potencial", 2146, "00:00")
tempestade = municipios_alerta(56654, "Perigo", 1100, "00:00")
ufs_amarelo = {UFCOD[c[:2]] for c in amarelo}
ufs_tempestade = {UFCOD[c[:2]] for c in tempestade}
assert ufs_tempestade == {"MG", "MS", "PR", "RJ", "SC", "SP"}

CORTE_CAPA = 2.0
# Longitude, latitude, zoom, inclinação e rotação, em ordem de fala.
regioes = [
    (-52.0, -31.0, 4.85, 8, -4),     # sul gaúcho
    (-53.1, -32.6, 4.45, 13, -10),   # Uruguai e sul gaúcho
    (-49.0, -25.5, 4.65, 10, -2),    # faixa quente SP–PR–SC
    (-46.7, -22.2, 4.5, 8, 4),      # SP e centro-sul de MG
    (-53.0, -21.7, 4.65, 9, 7),     # leste de MS, depois Amazônia
    (-42.5, -8.7, 4.35, 7, -6),     # PI e Bahia
    (-54.0, -15.4, 3.55, 3, 0),     # avisos nacionais
    (-51.3, -27.7, 4.7, 54, -16),   # acumulado de sexta no Sul
    (-49.3, -27.5, 4.6, 8, 6),      # granizo e queda no litoral
    (-53.0, -27.8, 4.55, 10, 3),    # faixa de chuva de domingo
    (-54.0, -14.7, 3.45, 5, -3),    # pergunta
    (-54.2, -14.2, 3.35, 0, 0),     # CTA
]
mudancas = {
    "f2": ("Porto", (-51.9, -30.7, 4.65, 11, -3)),
    "f5": ("Norte", (-66.3, -7.1, 4.35, 8, -6)),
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
    giro = 27 if fid == "f8" else 3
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
assert len(TS) == 49 and TS == sorted(set(TS))
for i, z in enumerate(TS):
    src = web / f"ir{i:02d}.jpg"
    with Image.open(src) as img:
        if ImageStat.Stat(img.convert("L")).stddev[0] < 3:
            continue
    BONS.append(suavizar_borda(src, infravermelho=True))
    TS_VALIDOS.append(z)
assert len(TS_VALIDOS) >= 48, "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f2"), fim("f2")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · INFRAVERMELHO"))
GRANIZO_INI = em("f9", "granizo")
GRANIZO_FIM = em("f9", "litoral")
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0,
         selo="ILUSTRAÇÃO"),
    dict(src="capa-dia/granizo.png", ini=GRANIZO_INI, fim=GRANIZO_FIM, fade=.14,
         zoom=.03, selo="ILUSTRAÇÃO · RISCO DE GRANIZO"),
]


def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


norte = em("f5", "Norte")
minas = em("f4", "Minas")
bahia = em("f6", "Bahia")
estados = [
    estado("rajadas-rs", "f1", ["RS"], LAR, .43),
    estado("vento-rs", "f2", ["RS"], LAR, .28),
    estado("faixa-quente", "f3", ["SP", "PR", "SC"], LAR, .36),
    estado("pancadas-sp", "f4", ["SP"], AZUL, .40, final=minas),
    estado("pancadas-mg", "f4", ["MG"], AZUL, .38, inicio=minas),
    estado("pancadas-ms", "f5", ["MS"], AZUL, .40, final=norte),
    estado("pancadas-norte", "f5", ["AM", "AC"], AZUL, .40, inicio=norte),
    estado("chuva-pi", "f6", ["PI"], AZUL, .40, final=bahia),
    estado("bahia-pouca-chuva", "f6", ["BA"], LAR, .27, inicio=bahia),
    estado("inmet-56653", "f7", ufs_amarelo, [248, 195, 48], .34),
    estado("inmet-56654", "f7", ufs_tempestade, LAR, .62),
    estado("chuva-sexta", "f8", ["PR", "SC", "RS"], AZUL, .25),
    estado("litoral-sul-sexta", "f9", ["PR", "SC", "RS"], AZUL, .26),
    estado("chuva-domingo", "f10", ["PR", "SC", "RS"], AZUL, .40),
]

# O boletim informa um patamar regional, sem valor exato por ponto.
# A coluna representa 100 mm e fica no centro da faixa prevista.
COL_INI, COL_FIM = em("f8", "100") - 1.2, fim("f8")
colunas = [dict(id="patamar-sexta", ini=COL_INI, fim=COL_FIM,
                dados=[dict(id="patamar", p=[-51.9, -27.6], v=100, cor=AZUL)],
                cor=AZUL, escala=5250, raio=45500, varredura=.13,
                ordem={"patamar": 0})]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=48):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "sul", "Sul gaúcho", "RAJADAS NESTA QUINTA", -52.4, -31.55)
pin("f2", "ciclone", "Costa uruguaia", "ÁREA DO CICLONE", -53.1, -34.25, em("f2", "Porto"))
pin("f2", "Porto", "Porto Alegre", "VENTO FORTE", -51.23, -30.03, em("f2", "Pelotas"))
pin("f2", "Pelotas", "Pelotas", "VENTO FORTE", -52.34, -31.77)
pin("f3", "litoral", "Litoral sul de SP", "CALOR", -47.08, -24.9, em("f3", "catarinense"))
pin("f3", "catarinense", "Leste de SC", "CALOR", -48.8, -27.4)
pin("f4", "trovoadas", "São Paulo", "PANCADAS E TROVOADAS", -46.65, -23.55, minas)
pin("f4", "Belo", "BH a Juiz de Fora", "CHUVA FORTE PONTUAL", -43.93, -20.72)
pin("f5", "pancadas", "Leste de MS", "PANCADAS", -52.1, -21.15, norte)
pin("f5", "Amazonas", "Amazonas e Acre", "PANCADAS ISOLADAS", -67.9, -8.22)
pin("f6", "Piauí", "Norte do Piauí", "CHUVA FORTE PONTUAL", -42.1, -4.25, bahia)
pin("f6", "Bahia", "Bahia", "POUCA CHUVA", -41.4, -12.55)
pin("f9", "litoral", "Litoral do Sul", "QUEDA DA TEMPERATURA", -48.56, -27.71)
pin("f10", "gaúcho", "Centro-oeste do RS", "CHUVA FORTE NO DOMINGO", -54.1, -29.0, em("f10", "catarinense"))
pin("f10", "catarinense", "Centro-oeste de SC", "CHUVA FORTE NO DOMINGO", -51.8, -27.25, em("f10", "sudoeste"))
pin("f10", "sudoeste", "Sudoeste do PR", "CHUVA FORTE NO DOMINGO", -52.8, -26.04)

paineis = []


def painel(fid, k, linhas=(), inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid, pal), txt=txt) for pal, txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))


def contador(fid, palavra, ate, unid, cor="#ff8c1a", de=0, faixa=None):
    chegada = em(fid, palavra)
    assert paineis[-1]["ini"] <= chegada < paineis[-1]["fim"]
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=chegada - 1, dur=1,
                                   dec=0, cor=cor, unid=unid, faixa=faixa)


painel("f1", "SUL GAÚCHO · RAJADAS PREVISTAS")
contador("f1", "80", 80, "km/h", de=50, faixa="FAIXA: 50 A 80 KM/H")
painel("f2", "CICLONE PERTO DO URUGUAI", [("vento", "VENTO FORTE NO SUL GAÚCHO")])
painel("f3", "CALOR NO LITORAL · SP, PR E SC")
contador("f3", "38", 38, "°C", de=34, faixa="FAIXA: 34 A 38 °C")
painel("f4", "SUDESTE · PANCADAS", [("trovoadas", "SP · PANCADAS COM TROVOADAS"),
                                  ("forte", "MG · CHUVA FORTE PONTUAL")])
painel("f5", "CENTRO-OESTE", [("pancadas", "PANCADAS NO LESTE DE MS")], fim_painel=norte)
painel("f5", "NORTE", [("isoladas", "PANCADAS NO AMAZONAS E NO ACRE")], inicio=norte)
painel("f6", "NORDESTE · CHUVA IRREGULAR", [("forte", "NORTE DO PIAUÍ · CHUVA FORTE PONTUAL"),
                                           ("Bahia", "BAHIA · POUCA CHUVA")])
painel("f7", "BRASIL · AVISO DE TEMPESTADE", [("laranja", "LARANJA · PERIGO")],
       l="INMET · 56654 · até 23h59")
contador("f7", "1.100", len(tempestade), "municípios", "#FACC15")
painel("f8", "SEXTA · CHUVA PREVISTA NO SUL")
contador("f8", "100", 100, "mm", "#5ec8ff", faixa="PONTOS PODEM SUPERAR 100 MM")
painel("f9", "SEXTA · LITORAL DO SUL", [("temperatura", "A TEMPERATURA DEVE CAIR")],
       inicio=GRANIZO_FIM)
painel("f10", "DOMINGO · NOVA RODADA DE CHUVA", [("apertar", "CHUVA FORTE EM ÁREAS DO SUL")])
painel("f11", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f12", "inema.club"), fim=DUR, a="APRENDA IA", b="inema.club")

fontes = [
    dict(ini=0, fim=CORTE_CAPA, html=MET),
    dict(ini=IR_INI, fim=IR_FIM, html="NOAA / GOES-19 · " + IR_JANELA),
    dict(ini=GRANIZO_INI, fim=GRANIZO_FIM, html=MET),
    dict(ini=ini("f7"), fim=fim("f7"),
         html="INMET · Estados com municípios sob aviso · laranja 56654 · amarelo 56653"),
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
'marca':'INEMA · CLIMA DO DIA','selo':DATA + ' · Meteorologia', 'camera':camera,'sat':SAT,'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'club':club,'fontes':fontes,'legenda':legenda}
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
    if (naCapa) document.getElementById('fonte').style.opacity = '1';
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
    const entrada = Math.max(0, (t - colunas.ini + .5) * 2);
    const saida = Math.max(0, (colunas.fim + .5 - t) * 2);
    camada.style.opacity = Math.min(1, entrada, saida);
  };
});
"""
(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';'+AJUSTE)
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(tempestade)} municípios no aviso de tempestade · {len(colunas)} coluna de patamar')
