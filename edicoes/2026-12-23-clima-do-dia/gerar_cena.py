#!/usr/bin/env python3
"""Clima do DIA 23/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "23/12/2026"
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


ufs_tempestade = municipios_alerta(56821, "Tempestade", "Perigo Potencial", 1629,
                                   "2026-12-23 09:00", "2026-12-23 23:59")
ufs_perigo = municipios_alerta(56808, "Tempestade", "Perigo", 405,
                               "2026-12-23 00:00", "2026-12-23 23:59")
ufs_norte = municipios_alerta(56819, "Tempestade", "Perigo Potencial", 154,
                              "2026-12-23 09:00", "2026-12-23 23:59")
ufs_calor = municipios_alerta(56826, "Onda de Calor", "Grande Perigo", 2257,
                              "2026-12-23 12:25", "2026-12-28 18:00")
assert ufs_tempestade == {"MG", "RJ", "SP", "PR", "SC", "RS"}
assert ufs_perigo == {"PR", "SC", "RS"}
assert ufs_norte == {"RO", "AC", "AM", "PA", "MT"}
assert ufs_calor == {"TO", "MA", "PI", "CE", "RN", "PB", "PE", "AL", "BA", "MG",
                     "ES", "RJ", "SP", "MS", "MT", "GO", "DF"}

CORTE_CAPA = 2.0
regioes = [
    (-48.7, -19.25, 5.0, 14, -5),  # Triângulo Mineiro
    (-53.0, -13.0, 3.5, 6, -2),    # Brasil
    (-54.7, -30.35, 5.0, 14, -5),  # Campanha e fronteira oeste
    (-53.5, -19.3, 4.0, 13, -6),   # MT, MS e SP
    (-44.8, -9.7, 4.5, 12, -4),    # PI, BA e TO
    (-62.4, -5.2, 3.85, 9, -4),    # Norte
    (-54.3, -30.6, 4.9, 15, -6),   # Campanha na previsão
    (-52.1, -20.6, 3.95, 8, -3),   # Cuiabá e Joinville
    (-50.1, -28.15, 5.1, 14, -5),  # Serra Catarinense
    (-54.1, -14.0, 3.6, 2, -2),    # comentário
    (-55.0, -14.0, 3.5, 0, 0),     # CTA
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
    saida = final - min(.35, (final - inicio) * .20)
    chave(chegada, loc)
    chave(saida, loc, 0 if i >= 10 else 5, .06)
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
assert len(TS_VALIDOS) == len(TS), "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f3"), fim("f3")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · IR"))
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0),
    dict(src="capa-dia/chuva.png", ini=em("f7", "vento"), fim=fim("f7"),
         fade=.18, zoom=.03, selo="ilustração"),
]

def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


AMARELO = [248, 195, 48]
estados = [
    estado("triangulo", "f1", {"MG"}, LAR, .34, inicio=CORTE_CAPA),
    estado("inmet-56826", "f2", ufs_calor, LAR, .28),
    estado("inmet-56821", "f3", ufs_tempestade - ufs_perigo, AMARELO, .28),
    estado("inmet-56808", "f3", ufs_perigo, LAR, .46),
    estado("centro-calor", "f4", {"MT", "MS"}, LAR, .32),
    estado("sp-pancadas", "f4", {"SP"}, AZUL, .34, inicio=em("f4", "São")),
    estado("trovoadas-divisa", "f5", {"BA", "TO"}, AZUL, .36, inicio=em("f5", "trovoadas")),
    estado("piaui-calor", "f5", {"PI"}, LAR, .32),
    estado("inmet-56819", "f6", ufs_norte, AMARELO, .27),
    estado("campanha-previsao", "f7", {"RS"}, AZUL, .35),
    estado("mt-natal", "f8", {"MT"}, LAR, .30, final=em("f8", "sábado")),
    estado("sc-sabado", "f8", {"SC"}, LAR, .36, inicio=em("f8", "sábado")),
    estado("sul-refresca", "f9", {"RS", "SC", "PR"}, AZUL, .34),
]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=64):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "Triângulo", "Triângulo Mineiro", "MÁXIMA PREVISTA", -48.3, -19.2)
pin("f3", "Campanha", "Campanha Gaúcha", "CHUVA E TROVOADAS", -54.2, -30.9, em("f3", "Quaraí"))
pin("f3", "Quaraí", "Quaraí", "CHUVA REGISTRADA", -56.45, -30.38)
pin("f4", "40", "Divisa MT–MS", "CALOR NESTA QUARTA", -54.5, -17.55, em("f4", "São"))
pin("f4", "São", "São Paulo", "PANCADA FORTE LOCALIZADA", -47.95, -22.5)
pin("f5", "Piauí", "Piauí", "CALOR NESTA QUARTA", -43.15, -7.35, em("f5", "trovoadas"))
pin("f5", "trovoadas", "Formosa do Rio Preto", "TROVOADAS PELA MANHÃ", -45.2, -11.05)
pin("f6", "Amazonas", "Amazonas e Acre", "PANCADAS", -67.3, -7.45, em("f6", "Pará"))
pin("f6", "Pará", "Pará", "CHUVA IRREGULAR", -52.65, -4.45)
pin("f7", "Campanha", "Campanha Gaúcha", "CHUVA FORTE PREVISTA", -54.1, -30.85, em("f7", "vento"))
pin("f8", "Cuiabá", "Cuiabá", "PREVISÃO PARA O NATAL", -56.10, -15.60, em("f8", "sábado"))
pin("f8", "Joinville", "Joinville", "PREVISÃO PARA SÁBADO", -48.85, -26.30)
pin("f9", "Serra", "Serra Catarinense", "MÍNIMA NA SEGUNDA", -49.6, -28.0)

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


painel("f1", "TRIÂNGULO MINEIRO · ATÉ")
contador("f1", "40", 40, "°C", de=35, faixa="MÁXIMA PREVISTA")
painel("f2", "BRASIL · VERANICO", [("veranico", "PAUSA NAS CHUVAS DE VERÃO"),
                                     ("calor", "CALOR E PANCADAS LOCALIZADAS")])
painel("f3", "QUARAÍ · CHUVA REGISTRADA", [("Campanha", "TROVOADAS NA CAMPANHA")])
contador("f3", "20", 20, "mm", cor="#5ec8ff")
painel("f4", "CENTRO-OESTE E SUDESTE", [("São", "SP · PANCADA FORTE LOCALIZADA")])
contador("f4", "40", 40, "°C", de=35, faixa="ATÉ 40 °C NA DIVISA MT–MS")
painel("f5", "PIAUÍ · ATÉ", [("trovoadas", "PI · BA · TO  |  TROVOADAS PELA MANHÃ")])
contador("f5", "40", 40, "°C", de=35)
painel("f6", "NORTE · PANCADAS", [("Amazonas", "AM E AC · PANCADAS"),
                                    ("Pará", "PA · CHUVA IRREGULAR")])
painel("f7", "CAMPANHA · QUINTA E NATAL", [("forte", "CHUVA FORTE"),
                                            ("vento", "VENTO FORTE NAS TROVOADAS")])
painel("f8", "CUIABÁ · NATAL · ATÉ", fim_painel=em("f8", "sábado"))
contador("f8", "41", 41, "°C", de=36)
painel("f8", "JOINVILLE · SÁBADO · ATÉ", inicio=em("f8", "sábado"))
contador("f8", "42", 42, "°C", de=37)
painel("f9", "SERRA CATARINENSE · ABAIXO DE", [("domingo", "QUEDA NO SUL A PARTIR DE DOMINGO")])
contador("f9", "10", 10, "°C", cor="#5ec8ff", de=15, faixa="MÍNIMA POSSÍVEL NA SEGUNDA")
painel("f10", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f11"), fim=DUR, a="APRENDA IA", b="inema.club", img=False)

fontes = [
    dict(ini=ini("f2"), fim=fim("f2"),
         html="INMET · Laranja: UFs com aviso local de onda de calor"),
    dict(ini=IR_INI, fim=IR_FIM,
         html="NOAA / GOES-19 · " + IR_JANELA
              + "<br>INMET · Avisos locais de tempestade · amarelo: perigo potencial · laranja: perigo"),
    dict(ini=ini("f6"), fim=fim("f6"),
         html="INMET · Amarelo: UFs com aviso local de tempestade"),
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
'marca':'INEMA · CLIMA DO DIA','selo':DATA + ' · Meteorologia', 'camera':camera,'sat':SAT,'imagens':[],'colunas':[],'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'fontes':fontes,'legenda':legenda}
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
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(ufs_tempestade | ufs_norte | ufs_calor | ufs_perigo)} UFs com municípios avisados')
