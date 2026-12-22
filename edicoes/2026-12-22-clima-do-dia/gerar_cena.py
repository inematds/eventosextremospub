#!/usr/bin/env python3
"""Clima do DIA 22/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "22/12/2026"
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


def aviso_hoje(id_, contagem, nivel="Perigo Potencial"):
    return municipios_alerta(id_, "Tempestade", nivel, contagem,
                             "2026-12-22 09:00", "2026-12-22 23:59")


ufs_tempestade = aviso_hoje(56809, 1978)
ufs_norte = aviso_hoje(56799, 143)
ufs_perigo = aviso_hoje(56810, 641, "Perigo")
ufs_chuva = municipios_alerta(56801, "Chuvas Intensas", "Perigo Potencial", 9,
                              "2026-12-22 00:00", "2026-12-23 23:59")
assert ufs_tempestade == {"SC", "RS", "SP", "PR", "MG", "RJ"}
assert ufs_perigo == {"RS", "SC"} and ufs_norte == {"AC", "AM", "MT", "PA", "RO"}
assert ufs_chuva == {"AP"}

prev_capitais = json.loads((B / "previsao7d.json").read_text())["por_dia"][0]
assert prev_capitais["dia"] == "2026-12-22"
assert prev_capitais["tmax_pico"] == [38.5, "Cuiabá"]
MAX_CAPITAIS = prev_capitais["tmax_pico"][0]
OM = "Open-Meteo · 22/12/2026"

CORTE_CAPA = 2.0
regioes = [
    (-44.25, -16.35, 5.15, 13, -4),  # norte de Minas
    (-140, 0, 4.12, 0, 0),           # Pacífico equatorial
    (-54.0, -30.25, 4.95, 15, -5),   # Campanha
    (-52.9, -17.6, 4.13, 12, -8),    # Centro-Oeste e Sudeste
    (-56.1, -15.6, 5.23, 15, -7),    # Cuiabá
    (-49.1, -8.0, 3.85, 8, 2),       # Bahia e Norte
    (-51.8, -28.15, 4.55, 18, -6),   # os três estados do Sul
    (-53.7, -22.0, 3.90, 6, -4),     # Sul ao Centro
    (-51.9, -17.2, 4.15, 10, -7),    # retorno no Centro-Oeste e Sudeste
    (-41.65, -11.35, 5.25, 14, -8),  # Irecê
    (-54.1, -14.0, 3.60, 2, -2),     # pergunta
    (-55.0, -14.0, 3.50, 0, 0),      # CTA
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
    chave(saida, loc, 0 if fid == "f2" else 5, .06)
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
assert len(TS_VALIDOS) == len(TS), "Sequência IR incompleta"

def brt(z):
    return (datetime.strptime(z, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=3)).strftime("%d/%m %Hh%M")

IR_JANELA = f"{brt(TS_VALIDOS[0])} a {brt(TS_VALIDOS[-1])} (Brasília)"
IR_INI, IR_FIM = ini("f3"), fim("f3")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180, -60, 180, 75], tint=[165, 165, 170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76, -35, -33, 7], tint=[170, 170, 175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=IR_INI,
                   fim=IR_FIM, dur=IR_FIM - IR_INI, alfa=.88, rotulo="GOES-19 · IR"))
telas = [dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0)]
ANOMALIA_DATA = "20/12/2026"
anomalia = dict(src="sat/web/anomalia.png", bbox=[-180, -59, -65, 59],
                ini=ini("f2"), fim=fim("f2"), alfa=.84, fade=.45)

def estado(id_, fid, lista, cor=AZUL, alfa=.29, inicio=None, final=None):
    return dict(id=id_, ini=ini(fid) if inicio is None else inicio,
                fim=fim(fid) if final is None else final, ufs=sorted(lista), cor=cor, alfa=alfa)


AMARELO = [248, 195, 48]
estados = [
    estado("veranico-mg", "f1", {"MG"}, LAR, .34, inicio=CORTE_CAPA),
    estado("inmet-56809", "f3", ufs_tempestade - ufs_perigo, AMARELO, .29),
    estado("inmet-56810", "f3", ufs_perigo, LAR, .48),
    estado("veranico", "f4", {"MT", "MS", "GO", "MG", "SP", "ES", "RJ"}, LAR, .30),
    estado("cuiaba", "f5", {"MT"}, LAR, .30),
    estado("bahia-seca", "f6", {"BA"}, LAR, .34),
    estado("inmet-norte", "f6", ufs_norte | ufs_chuva, AMARELO, .25, inicio=em("f6", "Norte")),
    estado("chuva-sul", "f7", {"RS", "SC"}, AZUL, .40),
    estado("chuva-pr", "f7", {"PR"}, AZUL, .19),
    estado("sul-refresca", "f8", {"RS", "SC", "PR"}, AZUL, .35),
    estado("centro-calor", "f8", {"MT", "MS", "GO"}, LAR, .28, inicio=em("f8", "centro")),
    estado("retorno-chuva", "f9", {"MT", "MS", "GO", "MG", "SP", "ES", "RJ"}, AZUL, .35),
    estado("irece", "f10", {"BA"}, AZUL, .28),
]

pinos = []


def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=64):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))


pin("f1", "Minas", "Norte de Minas", "VERANICO", -43.86, -16.00)
pin("f2", "3", "Niño 3.4", "ATÉ +3 °C · BOLETIM", -145, 0)
pin("f3", "Campanha", "Campanha Gaúcha", "CHUVA FORTE HOJE", -54.1, -30.9)
pin("f4", "veranico", "Brasil central", "PAUSA NA CHUVA", -51.9, -17.9)
pin("f5", "Cuiabá", "Cuiabá", "MÁXIMA PREVISTA", -56.10, -15.60)
pin("f6", "Bahia", "Bahia", "POUCA CHUVA", -42.25, -12.35)
pin("f6", "Norte", "Pará", "CHUVA IRREGULAR", -51.6, -4.8)
pin("f7", "gaúcho", "Centro-sul gaúcho", "CHUVA PERSISTE", -54.0, -30.85, em("f7", "Catarina"))
pin("f7", "Catarina", "Santa Catarina", "CHUVA PERSISTE", -50.75, -27.15, em("f7", "volumes"))
pin("f7", "volumes", "Paraná", "VOLUMES MENORES", -51.4, -24.7)
pin("f8", "Sul", "Sul", "TEMPERATURA EM QUEDA", -52.5, -29.0, em("f8", "centro"))
pin("f8", "centro", "Centro do país", "CALOR NO INÍCIO DE JANEIRO", -53.0, -17.9)
pin("f9", "voltar", "Centro-Oeste e Sudeste", "CHUVA VOLTA EM JANEIRO", -50.8, -18.6)
pin("f10", "Irecê", "Irecê", "RETORNO DA CHUVA", -41.86, -11.30)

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


painel("f1", "NORTE DE MINAS · ATÉ")
contador("f1", "12", 12, "dias", de=7, faixa="COM POUCA OU NENHUMA CHUVA")
painel("f2", "EL NIÑO · PACÍFICO EQUATORIAL")
contador("f2", "3", 3, "°C", "#ffad50", de=2, faixa="ATÉ 3 °C ACIMA DO NORMAL")
painel("f3", "CAMPANHA GAÚCHA", [("forte", "CHUVA FORTE VOLTA HOJE")])
painel("f4", "CENTRO-OESTE E SUDESTE", [("veranico", "PAUSA NA CHUVA")])
painel("f5", "CUIABÁ · MÁXIMA PREVISTA", l=OM)
contador("f5", "38,5", MAX_CAPITAIS, "°C", de=34, dec=1, faixa="MAIOR ENTRE AS 27 CAPITAIS")
painel("f6", "NORTE E NORDESTE",
       [("pouco", "POUCA CHUVA NA BAHIA"), ("irregular", "CHUVA IRREGULAR NO NORTE")])
painel("f7", "SUL · ATÉ 31/12",
       [("Catarina", "CHUVA NO RS E EM SC"), ("Paraná", "MENOS CHUVA NO PR")])
painel("f8", "TEMPERATURA · PRÓXIMA SEMANA",
       [("refrescar", "SUL DEVE REFRESCAR"), ("calor", "CALOR AINDA NO CENTRO")])
painel("f9", "JANEIRO · FIM DA PRIMEIRA SEMANA",
       [("voltar", "CHUVA DEVE VOLTAR AO CENTRO-OESTE E SUDESTE")])
painel("f10", "IRECÊ · CHUVA DEVE VOLTAR", [("4", "POR VOLTA DE 04/01")])
painel("f11", "COMO ESTÁ O CLIMA", [("Como", "NA SUA CIDADE?")], l="")
cta = dict(ini=ini("f12"), fim=DUR, a="APRENDA IA", b="inema.club", img=False)

fontes = [
    dict(ini=ini("f2"), fim=fim("f2"),
         html="Anomalia da superfície do mar · NASA GIBS / GHRSST MUR · " + ANOMALIA_DATA),
    dict(ini=IR_INI, fim=IR_FIM,
         html="NOAA / GOES-19 · " + IR_JANELA
              + "<br>INMET · UFs com avisos locais · amarelo: perigo potencial · laranja: perigo"),
    dict(ini=em("f6", "Norte"), fim=fim("f6"),
         html="INMET · amarelo: UFs com municípios sob aviso"),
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
'marca':'INEMA · CLIMA DO DIA','selo':DATA + ' · Meteorologia', 'camera':camera,'sat':SAT,'imagens':[anomalia],'colunas':[],'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'fontes':fontes,'legenda':legenda}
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
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(ufs_tempestade | ufs_norte | ufs_chuva | ufs_perigo)} UFs com municípios avisados')
