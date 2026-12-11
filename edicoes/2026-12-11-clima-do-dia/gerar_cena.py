#!/usr/bin/env python3
"""Clima do DIA 11/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "11/12/2026"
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
    assert aviso["inicio"] == f"2026-12-11 {inicio}" and aviso["fim"] == "2026-12-11 23:59"
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return codigos


amarelo = municipios_alerta(56666, "Perigo Potencial", 2697, "00:01")
tempestade = municipios_alerta(56658, "Perigo", 659, "00:00")
ufs_amarelo = {UFCOD[c[:2]] for c in amarelo}
ufs_tempestade = {UFCOD[c[:2]] for c in tempestade}
assert ufs_tempestade == {"MS", "PR", "RS", "SC", "SP"}

CORTE_CAPA = 2.0
# Longitude, latitude, zoom, inclinação e rotação em cada fala.
regioes = [
    (-51.2, -26.1, 4.8, 9, -4),     # Santa Catarina e Paraná
    (-55.5, -23.85, 4.55, 8, -7),   # Paraguai e MS no IR
    (-51.65, -28.85, 4.65, 10, -4), # norte gaúcho e litoral sulista
    (-46.35, -22.5, 4.55, 8, 3),    # SP, sul de Minas, Baixada Santista
    (-54.1, -21.5, 4.6, 10, -5),    # sul e leste de MS
    (-42.4, -9.6, 4.5, 7, -4),      # Piauí e norte da Bahia
    (-53.4, -14.2, 3.55, 2, 0),     # avisos nacionais
    (-50.9, -27.8, 4.65, 10, 4),    # serra e interior do Sul
    (-49.8, -27.7, 4.65, 54, -8),   # colunas nas capitais
    (-53.1, -27.05, 4.6, 9, -5),    # oeste de SC, do PR e noroeste do RS
    (-54.0, -14.7, 3.45, 5, -3),    # pergunta
    (-54.2, -14.2, 3.35, 0, 0),     # CTA
]
mudancas = {
    "f5": ("Amazonas", (-57.9, -4.4, 4.25, 8, -5)),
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
    giro = 23 if fid == "f9" else 3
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
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0,
         selo="ILUSTRAÇÃO"),
]


def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


norte = em("f5", "Amazonas")
domingo = em("f8", "domingo")
estados = [
    estado("chuva-sc-pr", "f1", ["PR", "SC"], AZUL, .40),
    estado("instabilidade-ms-sul", "f2", ["MS", "PR", "SC"], AZUL, .18),
    estado("norte-rs-e-litoral", "f3", ["RS", "SC", "PR"], AZUL, .24),
    estado("pancadas-sudeste", "f4", ["SP", "MG"], AZUL, .32),
    estado("pancadas-ms", "f5", ["MS"], AZUL, .39, final=norte),
    estado("pancadas-norte", "f5", ["AM", "PA"], AZUL, .34, inicio=norte),
    estado("calor-ne", "f6", ["PI", "BA"], LAR, .32),
    estado("inmet-56666", "f7", ufs_amarelo - ufs_tempestade, [248, 195, 48], .48),
    estado("inmet-56658", "f7", ufs_tempestade, LAR, .63),
    estado("serra-sabado", "f8", ["SC", "RS"], [133, 199, 255], .25, final=domingo),
    estado("chuva-domingo", "f8", ["SC", "PR", "RS"], AZUL, .36, inicio=domingo),
    estado("risco-ate-terca", "f10", ["SC", "PR", "RS"], AZUL, .32),
]

# As colunas usam a previsão por ponto do Open-Meteo, de sexta a terça.
PREV = json.loads((B / "openmeteo_capitais_3d.json").read_text())
CAPITAIS = [
    ("porto-alegre", "Porto Alegre", 22, [-51.23, -30.03], 80.5, [66, 193, 255]),
    ("curitiba", "Curitiba", 20, [-49.27, -25.43], 44.5, [75, 154, 255]),
    ("florianopolis", "Florianópolis", 21, [-48.55, -27.60], 42.3, [82, 224, 205]),
]
DIAS = [f"2026-12-{dia}" for dia in range(11, 16)]
dados = []
for id_, _, posicao, ponto, total, cor in CAPITAIS:
    diaria = PREV[posicao]["daily"]
    assert diaria["time"][:5] == DIAS
    assert round(sum(diaria["precipitation_sum"][:5]), 1) == total
    dados.append(dict(id=id_, p=ponto, v=total, cor=cor))

COL_INI, COL_FIM = max(ini("f9"), em("f9", "80,5") - 1.2), fim("f9")
colunas = [dict(id="chuva-11-a-15", ini=COL_INI, fim=COL_FIM, dados=dados,
                cor=AZUL, escala=7100, raio=39000, varredura=.12,
                ordem={d["id"]: i for i, d in enumerate(dados)})]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=70):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "Santa", "Oeste catarinense", "RISCO DE CHUVA FORTE", -52.61, -27.09, em("f1", "Paraná"))
pin("f1", "Paraná", "Paraná", "RISCO DE CHUVA FORTE", -52.13, -24.54)
pin("f2", "Paraguai", "Paraguai e sul de MS", "NÚCLEOS DE INSTABILIDADE", -55.45, -23.34, em("f2", "pancadas"))
pin("f3", "norte", "Norte gaúcho", "PANCADAS NESTA SEXTA", -52.39, -28.25, em("f3", "litoral"))
pin("f3", "litoral", "Litoral sulista", "CHUVA DA TARDE À NOITE", -48.57, -27.66)
pin("f4", "Paulo", "São Paulo", "PANCADAS", -47.42, -23.49, em("f4", "Minas"))
pin("f4", "Minas", "Sul de Minas", "PANCADAS", -45.39, -22.23, em("f4", "Baixada"))
pin("f4", "Baixada", "Baixada Santista", "CALOR NO LITORAL", -46.33, -23.96)
pin("f5", "leste", "Sul e leste de MS", "MAIS INSTABILIDADE", -54.79, -22.22, norte)
pin("f5", "Amazonas", "Amazonas", "PANCADAS ISOLADAS", -60.02, -3.12, em("f5", "Pará"))
pin("f5", "Pará", "Pará", "PANCADAS ISOLADAS", -52.21, -3.21)
pin("f6", "Piauí", "Piauí", "CALOR FORTE", -42.49, -7.1, em("f6", "Bahia"))
pin("f6", "Bahia", "Norte da Bahia", "CALOR E POUCA CHUVA", -41.83, -10.1)
pin("f8", "serra", "Serra do Sul", "MANHÃ FRIA NO SÁBADO", -49.93, -28.28, domingo)
pin("f8", "interior", "Interior do Sul", "PANCADAS NO DOMINGO", -52.31, -27.54)
pin("f10", "catarinense", "Oeste catarinense", "CHUVA PERSISTENTE", -52.62, -27.1, em("f10", "paranaense"))
pin("f10", "paranaense", "Oeste paranaense", "CHUVA PERSISTENTE", -54.00, -24.88, em("f10", "gaúcho"))
pin("f10", "gaúcho", "Noroeste gaúcho", "CHUVA PERSISTENTE", -54.59, -28.30)

paineis = []


def painel(fid, k, linhas=(), inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid, pal), txt=txt) for pal, txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))


def contador(fid, palavra, ate, unid, cor="#ffad50", de=0, faixa=None, dec=0):
    chegada = em(fid, palavra)
    assert paineis[-1]["ini"] <= chegada < paineis[-1]["fim"]
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=chegada - 1, dur=1,
                                   dec=dec, cor=cor, unid=unid, faixa=faixa)


painel("f1", "SUL · SEXTA-FEIRA", [("forte", "RISCO DE CHUVA FORTE")])
painel("f2", "SATÉLITE · INFRAVERMELHO", [("carregadas", "NUVENS AVANÇAM PARA O SUL")], l="NOAA / GOES-19")
painel("f3", "SUL · PANCADAS", [("norte", "NORTE GAÚCHO"),
                                ("litoral", "LITORAL · TARDE E NOITE")])
painel("f4", "SUDESTE · PANCADAS E CALOR", [("pancadas", "SP E SUL DE MINAS")])
contador("f4", "35", 35, "°C", de=30, faixa="ATÉ 35 °C NA BAIXADA SANTISTA")
painel("f5", "CENTRO-OESTE", [("instáveis", "SUL E LESTE DE MS")], fim_painel=norte)
painel("f5", "NORTE", [("pancadas", "AMAZONAS E PARÁ")], inicio=norte)
painel("f6", "NORDESTE · CALOR", [("Piauí", "PIAUÍ"), ("Bahia", "NORTE DA BAHIA")])
painel("f7", "BRASIL · TEMPESTADE", [("laranja", "AVISO LARANJA")],
       l="INMET · até 23h59")
contador("f7", "659", len(tempestade), "municípios", "#FACC15")
painel("f8", "SÁBADO · MÍNIMA NA SERRA", fim_painel=domingo)
contador("f8", "13", 13, "°C", "#96d2ff", de=10, faixa="FAIXA DE 10 A 13 °C")
painel("f8", "DOMINGO · SUL", [("chuva", "PANCADAS NO INTERIOR")], inicio=domingo)
comparacao = []
for _, nome, _, _, total, (r, g, b) in CAPITAIS[1:]:
    valor = f"{total:.1f}".replace(".", ",")
    comparacao.append(("80,5", f'<span style="color:rgb({r},{g},{b})">{nome}</span>: {valor} mm'))
painel("f9", "PREVISÃO DE CHUVA · 11 A 15/12", comparacao, l="Open-Meteo")
contador("f9", "80,5", 80.5, "mm", "#5ec8ff", faixa="PORTO ALEGRE", dec=1)
painel("f10", "ATÉ TERÇA · SUL", [("transtornos", "RISCO DE TRANSTORNOS")])
painel("f11", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f12", "inema.club"), fim=DUR, a="APRENDA IA", b="inema.club")

fontes = [
    dict(ini=0, fim=CORTE_CAPA, html=MET),
    dict(ini=IR_INI, fim=IR_FIM, html="NOAA / GOES-19 · " + IR_JANELA),
    dict(ini=ini("f7"), fim=fim("f7"),
         html="INMET · Estados com municípios avisados · laranja 56658 · amarelo 56666"),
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
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(tempestade)} municípios no aviso de tempestade · {len(colunas)} grupo de colunas')
