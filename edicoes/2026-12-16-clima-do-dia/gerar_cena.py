#!/usr/bin/env python3
"""Clima do DIA 16/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "16/12/2026"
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
    assert aviso["inicio"] == f"2026-12-16 {inicio}" and aviso["fim"] == "2026-12-16 23:59"
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return {UFCOD[c[:2]] for c in codigos}


ufs_tempestade = municipios_alerta(56727, "Tempestade", "Perigo Potencial", 1886, "08:53")
ufs_chuva_intensa = municipios_alerta(56728, "Chuvas Intensas", "Perigo", 261, "08:58")
assert ufs_chuva_intensa == {"MG", "RJ", "SP"}

CORTE_CAPA = 2.0
# Longitude, latitude, zoom, inclinação e rotação por fala.
regioes = [
    (-46.65, -23.45, 5.3, 12, -5),  # Baixada Santista
    (-53.4, -14.0, 3.75, 5, -2),   # Brasil no IR
    (-45.2, -19.6, 4.35, 13, 2),   # SP e norte de MG
    (-55.6, -16.35, 5.0, 13, -5),  # centro-sul de MT
    (-60.4, -5.3, 4.0, 8, -4),    # PA, AC e centro-oeste do AM
    (-40.9, -9.9, 4.6, 10, 3),    # Bahia, Ceará e Pernambuco
    (-51.65, -29.0, 4.65, 12, -4), # RS e serras do Sul
    (-43.15, -22.2, 5.2, 10, 2),  # RJ
    (-50.4, -28.0, 4.65, 54, -15), # capitais do Sul
    (-52.9, -14.1, 3.6, 4, -3),   # tendência nacional
    (-54.0, -14.7, 3.45, 5, -3),  # pergunta
    (-54.2, -14.2, 3.35, 0, 0),   # CTA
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
    giro = 23 if fid == "f9" else 3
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


estados = [
    estado("baixada", "f1", ["SP"], AZUL, .34, inicio=CORTE_CAPA),
    estado("inmet-56727", "f2", ufs_tempestade - ufs_chuva_intensa, [248, 195, 48], .39),
    estado("inmet-56728", "f2", ufs_chuva_intensa, LAR, .56),
    estado("leste-paulista", "f3", ["SP"], AZUL, .30),
    estado("calor-mineiro", "f3", ["MG"], LAR, .30),
    estado("mato-grosso", "f4", ["MT"], AZUL, .34),
    estado("pancadas-norte", "f5", ["AC", "AM", "PA"], AZUL, .29),
    estado("bahia-seca", "f6", ["BA"], LAR, .30),
    estado("pancadas-ne", "f6", ["CE", "PE"], AZUL, .33),
    estado("serras-sul", "f7", ["RS", "SC"], [133, 199, 255], .24),
    estado("rio-temporal", "f8", ["RJ"], AZUL, .48),
    estado("retorno-da-chuva", "f9", ["RS", "SC", "PR"], AZUL, .24),
    estado("tendencia-bahia", "f10", ["BA"], LAR, .28),
]

# As colunas representam o acumulado previsto por ponto, de sexta a domingo.
PREV = json.loads((B / "openmeteo_capitais_3d.json").read_text())
CAPITAIS = [
    ("porto-alegre", "Porto Alegre", 22, [-51.23, -30.03], 21.9, [66, 193, 255]),
    ("curitiba", "Curitiba", 20, [-49.27, -25.43], 25.8, [75, 154, 255]),
    ("florianopolis", "Florianópolis", 21, [-48.55, -27.60], 15.1, [82, 224, 205]),
]
DIAS = ["2026-12-18", "2026-12-19", "2026-12-20"]
dados = []
for id_, _, posicao, ponto, total, cor in CAPITAIS:
    diaria = PREV[posicao]["daily"]
    inicio = diaria["time"].index(DIAS[0])
    assert diaria["time"][inicio:inicio + len(DIAS)] == DIAS
    assert round(sum(diaria["precipitation_sum"][inicio:inicio + len(DIAS)]), 1) == total
    dados.append(dict(id=id_, p=ponto, v=total, cor=cor))

COL_INI, COL_FIM = ini("f9"), fim("f9")
colunas = [dict(id="chuva-18-a-20", ini=COL_INI, fim=COL_FIM, dados=dados,
                cor=AZUL, escala=17500, raio=37000, varredura=.12,
                ordem={d["id"]: i for i, d in enumerate(dados)})]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=70):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "Baixada", "Baixada Santista", "CHUVA FORTE", -46.33, -23.96)
pin("f3", "paulista", "Leste paulista", "PANCADAS", -47.20, -23.28, em("f3", "Minas"))
pin("f3", "Minas", "Norte de Minas", "CALOR E POUCA CHUVA", -43.86, -16.73)
pin("f4", "Mato", "Centro-sul de Mato Grosso", "CUIABÁ · RONDONÓPOLIS · ITIQUIRA", -54.64, -16.47)
pin("f5", "Pará", "Pará", "PANCADAS ISOLADAS", -53.80, -4.30, em("f5", "Acre"))
pin("f5", "Acre", "Acre", "PANCADAS ISOLADAS", -67.81, -9.97, em("f5", "centro-oeste"))
pin("f5", "centro-oeste", "Centro-oeste do Amazonas", "PANCADAS ISOLADAS", -66.25, -4.85)
pin("f6", "Bahia", "Bahia", "POUCA CHUVA", -42.31, -12.15, em("f6", "Ceará"))
pin("f6", "Ceará", "Norte do Ceará", "CHUVA PONTUAL", -40.35, -3.70, em("f6", "leste"))
pin("f6", "leste", "Leste de Pernambuco", "CHUVA PONTUAL", -35.17, -8.22)
pin("f7", "Grande", "Rio Grande do Sul", "QUASE SEM CHUVA", -53.80, -29.68, em("f7", "serras"))
pin("f7", "serras", "Serras do Sul", "MÍNIMAS NA QUINTA", -49.92, -28.30)
pin("f8", "Rio", "Rio de Janeiro", "RISCO DE TEMPORAL ISOLADO", -43.26, -22.90)
pin("f10", "incluindo", "Bahia", "CHUVA ABAIXO DA MÉDIA", -42.31, -12.15)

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


painel("f1", "BAIXADA SANTISTA · PREVISÃO")
contador("f1", "30", 30, "mm", "#5ec8ff", faixa="PODE PASSAR DE 30 MM")
painel("f2", "NUVENS E PANCADAS", [("calor", "CALOR MAIS CONTIDO")])
contador("f2", "33", 33, "°C", "#ffad50", de=28, faixa="FAIXA DE 28 A 33 °C")
painel("f3", "SUDESTE · QUARTA", [("paulista", "PANCADAS NO LESTE PAULISTA")])
contador("f3", "40", 40, "°C", "#ffad50", de=35, faixa="CALOR NO NORTE DE MINAS")
painel("f4", "CENTRO-OESTE · QUARTA", [("força", "PANCADAS MAIS FORTES EM MT")])
painel("f5", "NORTE · QUARTA", [("pancadas", "CHUVA ISOLADA")])
painel("f6", "NORDESTE · QUARTA", [("seca", "POUCA CHUVA NA BAHIA")])
painel("f7", "SUL · MÍNIMA NA QUINTA", [("quinta", "PONTOS DAS SERRAS")])
contador("f7", "8", 8, "°C", "#96d2ff", de=6, faixa="FAIXA DE 6 A 8 °C")
painel("f8", "RIO DE JANEIRO · QUINTA", [("temporal", "RISCO DE TEMPORAL ISOLADO")])
comparacao = [
    ("chuva", f'<span style="color:rgb({r},{g},{b})">{nome}</span> · {total:.1f} mm'.replace(".", ","))
    for _, nome, _, _, total, (r, g, b) in CAPITAIS
]
painel("f9", "PREVISÃO · 18 A 20/12", comparacao, l="Open-Meteo")
painel("f10", "BRASIL · TENDÊNCIA", [("média", "CHUVA ABAIXO DA MÉDIA EM BOA PARTE DO PAÍS")])
contador("f10", "15", 15, "dias", "#5ec8ff")
painel("f11", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f12", "inema.club"), fim=DUR, a="APRENDA IA", b="inema.club")

fontes = [
    dict(ini=0, fim=CORTE_CAPA, html=MET),
    dict(ini=IR_INI, fim=IR_FIM,
         html="NOAA / GOES-19 · " + IR_JANELA
              + "<br>INMET · UFs com municípios sob aviso · amarelo 56727 · laranja 56728"),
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
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(ufs_tempestade | ufs_chuva_intensa)} UFs com municípios avisados · {len(colunas)} grupo de colunas')
