#!/usr/bin/env python3
"""Clima do DIA 17/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "17/12/2026"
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

def municipios_alerta(id_, descricao, nivel, contagem, inicio):
    aviso = avisos[id_]
    assert (aviso["descricao"], aviso["severidade"]) == (descricao, nivel)
    assert aviso["inicio"] == f"2026-12-17 {inicio}" and aviso["fim"] == "2026-12-17 23:59"
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return {UFCOD[c[:2]] for c in codigos}


ufs_tempestade = municipios_alerta(56729, "Tempestade", "Perigo Potencial", 2508, "00:01")
ufs_perigo = municipios_alerta(56739, "Tempestade", "Perigo", 828, "08:50")
assert ufs_perigo == {"MG", "ES", "RJ", "SP"}

CORTE_CAPA = 2.0
# Longitude, latitude, zoom, inclinação e rotação de cada tomada.
regioes = [
    (-41.4, -8.5, 4.65, 54, -16),   # Nordeste e coluna de chuva
    (-54.1, -13.4, 3.45, 0, 0),     # Brasil no IR
    (-62.9, -6.6, 4.5, 10, -6),    # AM e RO
    (-49.5, -18.0, 4.35, 10, -5),  # Centro-Oeste ao Sudeste
    (-47.1, -22.4, 5.05, 8, 0),    # São Paulo
    (-50.7, -27.8, 4.85, 12, -5),  # Sul e áreas altas de SC
    (-54.6, -29.3, 5.0, 12, -6),   # oeste gaúcho
    (-54.2, -30.7, 5.05, 22, -6),  # Campanha Gaúcha
    (-51.0, -13.2, 3.55, 4, -3),   # Brasil e Irecê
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
    if fid in {"f5", "f7"}:
        palavra = "Nordeste" if fid == "f5" else "sábado"
        virada = em(fid, palavra)
        destino = (-42.1, -9.7, 4.6, 12, 5) if fid == "f5" else (-49.1, -27.0, 5.3, 10, 2)
        inicio_giro = max(chegada + .02, virada - .6)
        fim_giro = min(saida - .02, virada + .65)
        if inicio_giro < fim_giro:
            chave(inicio_giro, loc)
            chave(fim_giro, destino)
            loc = destino
    chave(saida, loc, 24 if fid == "f1" else 3, .07)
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
assert len(TS) == 43 and TS == sorted(set(TS))
for i, z in enumerate(TS):
    src = web / f"ir{i:02d}.jpg"
    with Image.open(src) as img:
        if ImageStat.Stat(img.convert("L")).stddev[0] < 3:
            continue
    BONS.append(suavizar_borda(src, infravermelho=True))
    TS_VALIDOS.append(z)
assert len(TS_VALIDOS) == 43, "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f2"), fim("f2")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · INFRAVERMELHO"))
TEMPORAL = em("f7", "temporal")
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0,
         selo="ILUSTRAÇÃO"),
    dict(src="capa-dia/temporal.png", ini=TEMPORAL - .12, fim=fim("f7"),
         fade=.12, zoom=.025, selo="ILUSTRAÇÃO"),
]


def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


NORDESTE = ["MA", "PI", "CE", "RN", "PB", "PE", "AL", "SE", "BA"]
NE_CALOR = em("f5", "Nordeste")
SABADO = em("f7", "sábado")
estados = [
    estado("nordeste", "f1", NORDESTE, AZUL, .22, inicio=CORTE_CAPA),
    estado("inmet-56729", "f2", ufs_tempestade - ufs_perigo, [248, 195, 48], .39),
    estado("inmet-56739", "f2", ufs_perigo, LAR, .55),
    estado("norte", "f3", ["AM", "RO"], AZUL, .32),
    estado("centro-oeste", "f4", ["GO", "MT", "MS"], AZUL, .23),
    estado("sudeste", "f4", ["MG", "RJ"], AZUL, .33, inicio=em("f4", "Sudeste")),
    estado("sao-paulo", "f5", ["SP"], AZUL, .30, final=NE_CALOR),
    estado("calor-nordeste", "f5", ["BA", "PI", "PE", "MA"], LAR, .36, inicio=NE_CALOR),
    estado("sul", "f6", ["PR", "SC", "RS"], [133, 199, 255], .24),
    estado("oeste-gaucho", "f7", ["RS"], AZUL, .31, final=SABADO),
    estado("vale-itajai", "f7", ["SC"], AZUL, .48, inicio=SABADO),
    estado("campanha", "f8", ["RS"], AZUL, .40),
    estado("tendencia-bahia", "f9", ["BA"], LAR, .30),
]

# Marcador regional sobre o mar. O boletim indica máximos pontuais sem citar cidade.
COL_INI = max(CORTE_CAPA, em("f1", "50") - 1.2)
COL_FIM = fim("f1")
colunas = [dict(id="nordeste-ate-50", ini=COL_INI, fim=COL_FIM,
                dados=[dict(id="ate-50", p=[-35.2, -8.7], v=50)],
                cor=[70, 190, 255], escala=12500, raio=78000, varredura=0)]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=64):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "Nordeste", "Nordeste", "PANCADAS PONTUAIS", -43.6, -7.3)
pin("f3", "Amazonas", "Amazonas", "PANCADAS COM TROVOADAS", -63.8, -4.1, em("f3", "Porto"))
pin("f3", "Porto", "Porto Velho", "CHUVA FORTE PONTUAL", -63.90, -8.76)
pin("f4", "Goiás", "Centro-Oeste", "PANCADAS ISOLADAS", -53.8, -16.0, em("f4", "Triângulo"))
pin("f4", "Triângulo", "Triângulo Mineiro", "PANCADAS FORTES EM PONTOS", -48.2, -19.1, em("f4", "Rio"))
pin("f4", "Rio", "Rio de Janeiro", "PANCADAS FORTES EM PONTOS", -43.2, -22.9)
pin("f5", "São", "São Paulo", "MÁXIMA PREVISTA", -46.63, -23.55, NE_CALOR)
pin("f5", "baiano", "Interior da Bahia", "TEMPO SECO", -42.25, -11.3)
pin("f6", "Santa", "Áreas altas de SC", "MÍNIMAS DA MANHÃ", -49.85, -28.15)
pin("f7", "oeste", "Oeste gaúcho", "CHUVA NA SEXTA À TARDE", -56.5, -29.75, SABADO)
pin("f7", "sábado", "Vale do Itajaí", "RISCO DE TEMPORAL", -49.45, -27.05, TEMPORAL)
pin("f8", "Campanha", "Campanha Gaúcha", "TENDÊNCIA DE EXCESSO DE CHUVA", -54.05, -31.23)
pin("f9", "Irecê", "Irecê", "POUCA CHUVA ATÉ 31/12", -41.86, -11.30)

paineis = []


def painel(fid, k, linhas=(), inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid, pal), txt=txt) for pal, txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))


def contador(fid, palavra, ate, unid, cor="#ffad50", de=0, faixa=None):
    chegada = em(fid, palavra)
    assert paineis[-1]["ini"] <= chegada < paineis[-1]["fim"]
    dur = min(1., max(.04, chegada - paineis[-1]["ini"]))
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=chegada - dur, dur=dur,
                                   dec=0, cor=cor, unid=unid, faixa=faixa)


painel("f1", "NORDESTE · ATÉ")
contador("f1", "50", 50, "mm", "#5ec8ff", faixa="PREVISÃO PONTUAL PARA HOJE")
painel("f2", "BRASIL · PANCADAS IRREGULARES",
       [("nuvens", "NUVENS E ÁREAS DE INSTABILIDADE")], l="NOAA / GOES-19 · INFRAVERMELHO")
painel("f3", "NORTE · QUINTA", [("trovoadas", "PANCADAS COM TROVOADAS")])
painel("f4", "CENTRO-OESTE E SUDESTE · QUINTA",
       [("isoladas", "PANCADAS ISOLADAS"), ("fortes", "CHUVA FORTE EM PONTOS")])
painel("f5", "SÃO PAULO · MÁXIMA", fim_painel=NE_CALOR)
contador("f5", "25", 25, "°C", de=24, faixa="FAIXA DE 24 A 25 °C")
painel("f5", "NORDESTE · CALOR ACIMA DE", inicio=NE_CALOR)
contador("f5", "40", 40, "°C", de=35, faixa="EM PONTOS DA REGIÃO")
painel("f6", "ÁREAS ALTAS DE SC · MÍNIMA")
contador("f6", "10", 10, "°C", "#96d2ff", de=7, faixa="FAIXA DE 7 A 10 °C")
painel("f7", "SUL · PREVISÃO",
       [("sexta", "CHUVA VOLTA AO OESTE DO RS"), ("temporal", "RISCO NO VALE DO ITAJAÍ")])
painel("f8", "CAMPANHA GAÚCHA · TENDÊNCIA", [("excesso", "EXCESSO DE CHUVA")])
contador("f8", "15", 15, "dias", "#5ec8ff")
painel("f9", "BRASIL · ATÉ O FIM DE DEZEMBRO",
       [("média", "CHUVA ABAIXO DA MÉDIA EM BOA PARTE DO PAÍS")])
painel("f10", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f11"), fim=DUR, a="APRENDA IA", b="inema.club", img=False)

fontes = [
    dict(ini=IR_INI, fim=IR_FIM,
         html="NOAA / GOES-19 · " + IR_JANELA
              + "<br>INMET · UFs com municípios sob aviso · amarelo 56729 · laranja 56739"),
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
'marca':'INEMA · CLIMA DO DIA','selo':DATA + ' · Meteorologia', 'camera':camera,'sat':SAT,'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'fontes':fontes,'legenda':legenda}
# Ajuste local de composição: capa limpa durante os dois segundos iniciais.
# O motor compartilhado permanece intacto; --canto recebe o mesmo comportamento.
AJUSTE = """
window.addEventListener('load', () => {
  const render = window.render;
  const colunas = window.CENA.colunas[0];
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
    const entrada = Math.max(0, (t - colunas.ini + .5) * 2);
    const saida = Math.max(0, (colunas.fim + .5 - t) * 2);
    camada.style.opacity = Math.min(1, entrada, saida);
  };
});
"""
(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';'+AJUSTE)
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(ufs_tempestade | ufs_perigo)} UFs com municípios avisados · {len(colunas)} grupo de colunas')
