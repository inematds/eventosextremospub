#!/usr/bin/env python3
"""Clima do DIA 07/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "07/12/2026"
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

def municipios_alerta(id_, descricao, nivel, contagem):
    aviso = avisos[id_]
    assert (aviso["descricao"], aviso["severidade"]) == (descricao, nivel)
    assert aviso["inicio"].startswith("2026-12-07 ") and aviso["fim"] == "2026-12-07 23:59"
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return codigos


chuvas_intensas = municipios_alerta(56622, "Chuvas Intensas", "Perigo Potencial", 2030)
tempestade = municipios_alerta(56624, "Tempestade", "Perigo", 832)
ufs_chuvas = {UFCOD[c[:2]] for c in chuvas_intensas}
ufs_tempestade = {UFCOD[c[:2]] for c in tempestade}
assert ufs_tempestade == {"GO", "MG", "MS", "MT", "PR", "SP"}

CORTE_CAPA = 2
# Longitude, latitude, zoom, inclinação e rotação de cada fala.
regioes = [
    (-42.1, -7.0, 4.75, 8, 0),        # Piauí
    (-54.0, -13.0, 3.55, 4, -3),     # faixa de instabilidade
    (-55.0, -3.8, 3.85, 6, -6),      # Amazonas a Amapá
    (-55.0, -17.6, 4.35, 10, -5),    # MT e MS
    (-48.2, -23.0, 4.72, 7, 4),      # SP, depois Brasil
    (-51.8, -27.6, 4.4, 9, -4),      # Paraná ao RS
    (-49.5, -27.9, 5.55, 10, 8),     # serra e litoral de SC
    (-51.3, -27.0, 4.78, 54, -15),   # colunas nas três capitais do Sul
    (-53.1, -14.0, 3.43, 4, -3),     # pergunta
    (-54.1, -14.0, 3.35, 0, 0),      # CTA
]
brasil = (-53.5, -13.4, 3.45, 3, 0)
camera = []

def chave(t, loc, giro=0, zoom_extra=0):
    lon, lat, zoom, pitch, bearing = loc
    camera.append(dict(t=t, lon=lon, lat=lat, zoom=zoom + zoom_extra,
                       pitch=pitch, bearing=bearing + giro))

for i, loc in enumerate(regioes, 1):
    fid = f"f{i}"
    inicio = ini(fid)
    final = fim(fid)
    chegada = 0 if i == 1 else inicio + min(.32, (final - inicio) * .16)
    saida = max(chegada + .02, final - min(.45, (final - inicio) * .20))
    chave(chegada, loc)
    if fid == "f5":
        virada = em(fid, "Brasil")
        chave(max(chegada + .02, virada - .65), loc, 3, .07)
        chave(virada + .55, brasil)
        chave(saida, brasil, 3, .07)
    else:
        chave(saida, loc, 27 if fid == "f8" else 3, .07)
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
assert len(TS_VALIDOS) >= 46, "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f3"), fim("f3")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · INFRAVERMELHO"))
telas = [dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0,
              selo="ILUSTRAÇÃO")]

def estado(id_, fid, lista, cor=AZUL, alfa=.29):
    return dict(id=id_, ini=ini(fid), fim=fim(fid), ufs=sorted(lista), cor=cor, alfa=alfa)

estados = [
    estado("calor-piaui", "f1", ["PI"], LAR, .48),
    estado("faixa-instavel", "f2", ["AM", "PA", "MT", "MS", "SP", "PR"], AZUL, .35),
    estado("calor-nordeste", "f2", ["PI", "BA", "CE", "PE"], LAR, .35),
    estado("pancadas-norte", "f3", ["AM", "PA", "AP"], AZUL, .32),
    estado("pancadas-centro-oeste", "f4", ["MT", "MS"], AZUL, .40),
    dict(estado("chuva-sao-paulo", "f5", ["SP"], AZUL, .42), fim=em("f5", "Brasil")),
    dict(estado("inmet-56622", "f5", ufs_chuvas, [248, 195, 48], .31), ini=em("f5", "Brasil")),
    dict(estado("inmet-56624", "f5", ufs_tempestade, LAR, .44), ini=em("f5", "Brasil")),
    estado("pancadas-parana", "f6", ["PR"], AZUL, .40),
    estado("frio-serra", "f7", ["SC"], [100, 205, 255], .32),
    estado("tendencia-sul", "f8", ["PR", "SC", "RS"], AZUL, .22),
]

previsao = json.loads((B / "previsao7d.json").read_text())
assert previsao["dias"] == [f"2026-12-{d:02d}" for d in range(7, 14)]
previsao_capitais = dict(previsao["acumulado_7d_top"])
capitais = [
    ("Porto Alegre", -51.23, -30.03, [75, 184, 255]),
    ("Florianópolis", -48.55, -27.59, [102, 220, 211]),
    ("Curitiba", -49.27, -25.43, [171, 194, 255]),
]
col = [dict(id=nome, p=[lon, lat], v=previsao_capitais[nome], cor=cor)
       for nome, lon, lat, cor in capitais]
assert [c["v"] for c in col] == [120.4, 47.4, 45.8]
OM = "Open-Meteo · 07 a 13/12 · previsão pontual"
COL_INI = em("f8", "previsão")
colunas = [dict(id="chuva-ate-domingo", ini=COL_INI, fim=em("f8", "15"), dados=col,
                cor=AZUL, escala=7200, raio=41000, varredura=.12,
                ordem={c["id"]: i for i, c in enumerate(col)})]

pinos = []
def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=48):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))

pin("f1", "Piauí", "Piauí", "CALOR NESTA SEGUNDA", -42.3, -7.1)
pin("f3", "Amazonas", "Amazonas", "CHUVA FORTE PONTUAL", -62.2, -5.5, em("f3", "Pará"))
pin("f3", "Pará", "Centro-sul do Pará", "CHUVA FORTE PONTUAL", -52.3, -7.0, em("f3", "Amapá"))
pin("f3", "extremo", "Extremo norte do Amapá", "CHUVA FORTE PONTUAL", -51.9, 3.6)
pin("f4", "centro", "Centro de Mato Grosso", "PANCADAS MAIS FORTES", -55.8, -14.2, em("f4", "leste"))
pin("f4", "leste", "Centro-leste de MS", "PANCADAS MAIS FORTES", -53.7, -20.1)
pin("f5", "oeste", "Oeste paulista", "CHUVA FORTE PONTUAL", -51.1, -21.8, em("f5", "capital"))
pin("f5", "capital", "São Paulo", "RISCO NA CAPITAL E NO LITORAL", -46.64, -23.55, em("f5", "Brasil"))
pin("f6", "Paraná", "Paraná", "PANCADAS NESTA SEGUNDA", -51.0, -24.6, em("f6", "boa"))
pin("f6", "Grande", "Rio Grande do Sul", "MAIORIA DAS ÁREAS SEM CHUVA", -53.4, -29.3)
pin("f7", "serra", "Serra catarinense", "MADRUGADA DE TERÇA", -49.65, -28.28, em("f7", "litoral"))
pin("f7", "Florianópolis", "Florianópolis", "AMANHECER DE TERÇA", -48.55, -27.59)

paineis = []
def painel(fid, k, linhas=(), inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid, pal), txt=txt) for pal, txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))

def contador(fid, palavra, ate, unid, cor="#ff8c1a", de=0, dec=0, faixa=None):
    chegada = em(fid, palavra)
    assert chegada < paineis[-1]["fim"]
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=chegada - 1, dur=1,
                                   dec=dec, cor=cor, unid=unid, faixa=faixa)

painel("f1", "PIAUÍ · MÁXIMA PREVISTA", [("Piauí", "PODE PASSAR DE 40 °C")])
painel("f2", "FAIXA DE INSTABILIDADE", [
    ("pancadas", "PANCADAS DO NORTE<br>AO CENTRO-SUL"),
    ("Nordeste", "MENOS CHUVA NO NORDESTE"),
])
contador("f2", "40", 40, "°C", de=35, faixa="35 A 40 °C")
painel("f3", "NORTE · CHUVA FORTE PONTUAL", [
    ("Amazonas", "PONTOS DO AMAZONAS"),
    ("Pará", "CENTRO-SUL DO PARÁ"),
    ("Amapá", "EXTREMO NORTE DO AMAPÁ"),
])
painel("f4", "CENTRO-OESTE · PANCADAS", [
    ("centro", "CENTRO DE MT"),
    ("leste", "CENTRO-LESTE DE MS"),
])
painel("f5", "SUDESTE · CHUVA FORTE PONTUAL", [
    ("oeste", "OESTE PAULISTA"),
    ("capital", "CAPITAL E LITORAL"),
], fim_painel=em("f5", "Brasil"))
painel("f5", "BRASIL · AVISO DE TEMPESTADE",
       [("municípios", "LARANJA: TEMPESTADE<br>AMARELO: CHUVAS INTENSAS")],
       inicio=em("f5", "Brasil"), l="INMET · 56624 e 56622 · até 23h59")
contador("f5", "832", len(tempestade), "municípios", "#FACC15")
painel("f6", "SUL · NESTA SEGUNDA", [
    ("Paraná", "PANCADAS NO PARANÁ"),
    ("seco", "TEMPO SECO EM BOA PARTE DO RS"),
])
painel("f7", "SERRA CATARINENSE · MÍNIMA", fim_painel=em("f7", "litoral"))
contador("f7", "8", 8, "°C", "#96d2ff", de=6, faixa="6 A 8 °C")
painel("f7", "FLORIANÓPOLIS · AMANHECER", inicio=em("f7", "litoral"))
contador("f7", "19", 19, "°C", "#96d2ff")
painel("f8", "SUL · CHUVA PREVISTA ATÉ DOMINGO", [
    ("previsão", f'<span style="color:rgb({",".join(map(str, c["cor"]))})">'
                 f'{c["id"].upper()} · {str(c["v"]).replace(".", ",")} MM</span>') for c in col
], l=OM, fim_painel=em("f8", "15"))
painel("f8", "SUL · TENDÊNCIA PARA 15 DIAS", [
    ("frequente", "CHUVA FREQUENTE"),
    ("atenção", "ATENÇÃO NO SUL"),
], inicio=em("f8", "15"))
painel("f9", "COMENTA AQUI", [("onde", "DE ONDE VOCÊ É?"), ("tempo", "COMO ESTÁ AÍ?")], l="")
cta = dict(ini=ini("f10"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f10", "inema.club"), fim=DUR, a="APRENDA IA", b="inema.club")

fontes = [
    dict(ini=IR_INI, fim=IR_FIM, html="NOAA / GOES-19 · " + IR_JANELA),
    dict(ini=em("f5", "Brasil"), fim=fim("f5"),
         html="INMET · As cores indicam estados com municípios sob aviso"),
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
'marca':'INEMA · CLIMA DO DIA','selo':'07/12 · Meteorologia', 'camera':camera,'sat':SAT,'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'club':club,'fontes':fontes,'legenda':legenda}
# Ajuste local de composição: capa limpa durante os dois segundos iniciais.
# O motor compartilhado permanece intacto; --canto recebe o mesmo comportamento.
AJUSTE = """
window.addEventListener('load', () => {
  const render = window.render;
  const colunas = window.CENA.colunas[0];
  const paineisComContador = window.CENA.paineis.filter(p => p.contador);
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
