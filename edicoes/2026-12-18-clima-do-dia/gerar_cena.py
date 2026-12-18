#!/usr/bin/env python3
"""Clima do DIA 18/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "18/12/2026"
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


ufs_tempestade = municipios_alerta(56754, "Tempestade", "Perigo Potencial", 2156,
                                    "2026-12-18 09:10", "2026-12-18 23:59")
ufs_perigo = municipios_alerta(56752, "Tempestade", "Perigo", 546,
                               "2026-12-18 09:00", "2026-12-18 23:59")
ufs_oeste = municipios_alerta(56766, "Tempestade", "Perigo", 178,
                              "2026-12-18 15:01", "2026-12-18 23:59")
assert ufs_perigo == {"MG", "ES", "RJ", "SP"} and ufs_oeste == {"RS"}

CORTE_CAPA = 2.0
# Longitude, latitude, zoom, inclinação e rotação por fala.
regioes = [
    (-41.9, -8.9, 4.55, 12, -6),   # Nordeste
    (-51.5, -17.0, 4.0, 7, -5),    # GO, MS e SP no IR
    (-55.2, -29.5, 5.0, 16, -8),   # oeste gaúcho
    (-48.8, -27.0, 5.2, 8, -3),    # Florianópolis e zoom de saída para o Brasil
    (-46.1, -21.5, 4.6, 10, -4),   # Sudeste
    (-53.2, -18.3, 4.8, 12, -6),   # leste de MS e sudoeste goiano
    (-62.0, -7.5, 4.35, 10, -4),   # Norte
    (-51.0, -27.0, 4.7, 22, -7),   # sábado e domingo no Sul
    (-52.3, -22.5, 3.9, 8, -4),    # tendência do RS e restante do país
    (-54.1, -14.0, 3.50, 2, -2),   # pergunta
    (-55.0, -14.0, 3.35, 0, 0),    # CTA
]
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
    if fid == "f4":
        virada = em(fid, "Brasil")
        inicio_giro = max(chegada + .02, virada - .7)
        fim_giro = min(saida - .02, virada + .65)
        if inicio_giro < fim_giro:
            chave(inicio_giro, loc)
            loc = (-53.5, -14.3, 3.55, 2, 1)
            chave(fim_giro, loc)
    chave(saida, loc, 5, .07)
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
assert len(TS) == 48 and TS == sorted(set(TS))
for i, z in enumerate(TS):
    src = web / f"ir{i:02d}.jpg"
    with Image.open(src) as img:
        if ImageStat.Stat(img.convert("L")).stddev[0] < 3:
            continue
    BONS.append(suavizar_borda(src, infravermelho=True))
    TS_VALIDOS.append(z)
assert len(TS_VALIDOS) == 48, "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f2"), fim("f2")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · INFRAVERMELHO"))
GRANIZO = em("f3", "granizo")
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0,
         selo="ILUSTRAÇÃO"),
    dict(src="capa-dia/temporal.png", ini=GRANIZO - .10, fim=fim("f3"),
         fade=.10, zoom=.025, selo="ILUSTRAÇÃO"),
]


def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


AMARELO = [248, 195, 48]
BRASIL = em("f4", "Brasil")
DOMINGO = em("f8", "Domingo")
estados = [
    estado("calor-nordeste", "f1", ["BA", "PE", "PI", "CE", "RN", "PB"], LAR, .30, inicio=CORTE_CAPA),
    estado("inmet-56754", "f2", ufs_tempestade - ufs_perigo, AMARELO, .31),
    estado("inmet-56752", "f2", ufs_perigo, LAR, .48),
    estado("inmet-56766", "f3", ufs_oeste, LAR, .34, final=GRANIZO),
    estado("florianopolis", "f4", ["SC"], [133, 199, 255], .36, final=BRASIL),
    estado("sudeste", "f5", ["SP", "RJ", "MG"], AZUL, .36),
    estado("centro-oeste", "f6", ["MS", "GO"], AZUL, .36),
    estado("norte", "f7", ["AM", "AC", "PA", "RO"], AZUL, .32),
    estado("fim-de-semana", "f8", ["RS", "SC", "PR"], AZUL, .44),
    estado("tendencia-rs", "f9", ["RS", "SC"], AZUL, .45),
]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=64):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "Nordeste", "Nordeste", "CALOR PONTUAL", -42.8, -11.0)
pin("f2", "Goiás", "Sudoeste de Goiás", "CHUVA NA MADRUGADA", -51.5, -17.8, em("f2", "interior"))
pin("f2", "interior", "Interior paulista", "TROVOADA EM BAURU", -49.06, -22.31)
pin("f3", "oeste", "Oeste gaúcho", "RISCO DE TROVOADA FORTE", -57.09, -29.75, GRANIZO)
pin("f4", "Florianópolis", "Florianópolis", "MÍNIMA DA MANHÃ", -48.55, -27.59, BRASIL)
pin("f5", "São", "São Paulo", "PANCADAS VOLTAM À TARDE", -47.5, -22.95, em("f5", "fluminense"))
pin("f5", "fluminense", "Norte fluminense", "PANCADAS", -41.32, -21.76, em("f5", "Zona"))
pin("f5", "Zona", "Zona da Mata", "PANCADAS", -43.34, -21.76)
pin("f6", "leste", "Leste de MS", "PANCADAS", -52.63, -18.79, em("f6", "sudoeste"))
pin("f6", "sudoeste", "Sudoeste de GO", "PANCADAS", -51.72, -17.87)
pin("f7", "Amazonas", "Amazonas", "PANCADAS ISOLADAS", -63.0, -5.4, em("f7", "Rondônia"))
pin("f7", "Rondônia", "Porto Velho", "PANCADAS ISOLADAS", -63.90, -8.76)
pin("f8", "gaúcho", "Norte do RS", "CHUVA PODE GANHAR FORÇA", -52.4, -28.26, em("f8", "Catarina"))
pin("f8", "Catarina", "Santa Catarina", "CHUVA FORTE EM PONTOS", -50.32, -27.81, DOMINGO)
pin("f8", "Domingo", "Centro-oeste do PR", "PANCADAS FORTES EM PONTOS", -52.42, -24.05)
pin("f9", "Grande", "Campanha Gaúcha", "CHUVA ACIMA DA MÉDIA", -54.05, -31.23, em("f9", "Brasil"))


paineis = []


def painel(fid, k, linhas=(), inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid, pal), txt=txt) for pal, txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))


def contador(fid, palavra, ate, unid, cor="#ffad50", de=0, faixa=None):
    chegada = em(fid, palavra)
    assert paineis[-1]["ini"] < chegada < paineis[-1]["fim"]
    dur = min(1., chegada - paineis[-1]["ini"])
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=chegada - dur, dur=dur,
                                   dec=0, cor=cor, unid=unid, faixa=faixa)


painel("f1", "NORDESTE · MÁXIMA PONTUAL")
contador("f1", "40", 40, "°C", de=35, faixa="PREVISÃO DE SEXTA")
painel("f2", "INSTABILIDADE · MADRUGADA",
       [("pancadas", "PANCADAS ISOLADAS")])
painel("f3", "OESTE GAÚCHO · SEXTA",
       [("oeste", "TARDE E NOITE"), ("granizo", "RISCO DE GRANIZO E VENTO")])
painel("f4", "FLORIANÓPOLIS · MÍNIMA", fim_painel=BRASIL)
contador("f4", "22", 22, "°C", "#96d2ff", de=18, faixa="OBSERVADA AO AMANHECER")
painel("f4", "BOA PARTE DO BRASIL · MÁXIMAS", inicio=BRASIL)
contador("f4", "33", 33, "°C", de=28, faixa="FAIXA DE 28 A 33 °C")
painel("f5", "SUDESTE · SEXTA", [("pancadas", "CHUVA VOLTA À TARDE EM SP")])
painel("f6", "CENTRO-OESTE · SEXTA", [("pancadas", "CHUVA IRREGULAR")])
painel("f7", "NORTE · SEXTA", [("pancadas", "PANCADAS ISOLADAS")])
painel("f8", "SUL · FIM DE SEMANA",
       [("chuva", "SÁBADO · CHUVA GANHA FORÇA"), ("Domingo", "DOMINGO · PANCADAS FORTES EM PONTOS")])
painel("f9", "TENDÊNCIA DE CHUVA",
       [("média", "ACIMA DA MÉDIA NO RS"), ("irregular", "IRREGULAR EM BOA PARTE DO BRASIL")])
contador("f9", "15", 15, "dias", "#5ec8ff")
painel("f10", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f11"), fim=DUR, a="APRENDA IA", b="inema.club", img=False)

fontes = [
    dict(ini=IR_INI, fim=IR_FIM,
         html="NOAA / GOES-19 · " + IR_JANELA
              + "<br>INMET · UFs com municípios sob aviso · amarelo 56754 · laranja 56752"),
    dict(ini=ini("f3"), fim=GRANIZO,
         html="INMET · UFs com municípios sob aviso · laranja 56766, a partir das 15h01"),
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
'marca':'INEMA · CLIMA DO DIA','selo':DATA + ' · Meteorologia', 'camera':camera,'sat':SAT,'colunas':[],'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'fontes':fontes,'legenda':legenda}
# Ajuste local de composição: capa limpa durante os dois segundos iniciais.
# O motor compartilhado permanece intacto; --canto recebe o mesmo comportamento.
AJUSTE = """
window.addEventListener('load', () => {
  const render = window.render;
  const paineisComContador = window.CENA.paineis.filter(p => p.contador);
  document.getElementById('marca').style.whiteSpace = 'nowrap';
  const vinheta = document.getElementById('vinheta');
  const camada = document.createElement('div');
  camada.style.cssText = 'position:absolute;inset:0 0 auto;height:220px;pointer-events:none;'
    + 'background:linear-gradient(#05080c 12%,rgba(5,8,12,.9) 45%,transparent)';
  vinheta.appendChild(camada);
  const sombraFoto = document.createElement('div');
  sombraFoto.style.cssText = 'position:absolute;inset:0;pointer-events:none;'
    + 'background:linear-gradient(180deg,rgba(5,8,12,.58),transparent 24%,'
    + 'transparent 46%,rgba(5,8,12,.44) 81%,rgba(5,8,12,.8))';
  window.render = async function(t) {
    await render(t);
    const fotoTemporal = document.querySelectorAll('#telas .tl')[1];
    if (!sombraFoto.parentNode) {
      fotoTemporal.firstChild.after(sombraFoto);
    }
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
  };
});
"""
for tela in telas:
    with Image.open(AQUI / tela["src"]) as img:
        assert img.size == (1080, 1920), (tela["src"], img.size)

(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';'+AJUSTE)
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(ufs_tempestade | ufs_perigo)} UFs com municípios avisados')
