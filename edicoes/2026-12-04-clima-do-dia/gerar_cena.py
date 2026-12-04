#!/usr/bin/env python3
"""Clima do DIA 04/12/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "04/12/2026"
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
    achou = 0
    for p in FALA[fid]["palavras"]:
        if n(palavra) == n(p["w"]) or (len(n(palavra)) > 3 and n(palavra) in n(p["w"])):
            achou += 1
            if achou == k:
                return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in FALA[fid]["palavras"]))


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

def municipios_alerta(id_, nivel, contagem):
    aviso = avisos[id_]
    assert aviso["descricao"] == "Tempestade" and aviso["severidade"] == nivel
    assert aviso["inicio"].startswith("2026-12-04 ") and aviso["fim"] == "2026-12-04 23:59"
    codigos = set(aviso["geocodes"].split(","))
    assert len(codigos) == contagem and all(re.fullmatch(r"\d{7}", c) for c in codigos)
    return codigos

potencial = municipios_alerta(56592, "Perigo Potencial", 2368)
perigo = municipios_alerta(56594, "Perigo", 94)
municipios = potencial | perigo
assert len(municipios) == 2368
ufs_potencial = {UFCOD[c[:2]] for c in potencial}
ufs_perigo = {UFCOD[c[:2]] for c in perigo}

CORTE_CAPA = 2
# Longitude, latitude, zoom, inclinação e rotação de cada fala.
regioes = [
    (-53.45, -31.15, 5.05, 6, -4),
    (-52.20, -30.55, 4.62, 9, 1),
    (-64.75, -7.45, 4.00, 9, -5),
    (-53.00, -13.60, 3.18, 4, 0),
    (-49.90, -19.55, 4.05, 8, -5),
    (-42.95, -8.60, 4.30, 10, 5),
    (-51.75, -19.00, 4.02, 10, -4),
    (-48.45, -22.50, 4.35, 54, -15),
    (-51.75, -26.55, 4.40, 9, 3),
    (-53.30, -14.20, 3.15, 0, -4),
    (-54.10, -15.00, 3.03, 0, 1),
]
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
    chave(saida, loc, 28 if i == 8 else 3, .07)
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
              selo=MET + " · ILUSTRAÇÃO")]

def estado(id_, fid, lista, cor=AZUL, alfa=.29):
    return dict(id=id_, ini=ini(fid), fim=fim(fid), ufs=sorted(lista), cor=cor, alfa=alfa)

estados = [
    estado("rio-grande-do-sul", "f1", ["RS"], [100, 205, 255]),
    estado("sul-campanha", "f2", ["RS"], [100, 205, 255], .18),
    estado("oeste-amazonia", "f3", ["AM", "AC", "RO"]),
    estado("inmet-56592", "f4", ufs_potencial, [248, 195, 48], .34),
    estado("inmet-56594", "f4", ufs_perigo, LAR, .46),
    estado("pancadas-isoladas", "f5", ["MT", "MS", "SP", "MG"]),
    estado("calor-nordeste", "f6", ["MA", "PI", "CE", "RN", "PB", "PE", "BA"], LAR, .32),
    estado("chuva-sabado", "f7", ["MT", "SP", "PR"]),
    estado("chuva-domingo", "f8", ["PR", "SP", "MG", "RJ"], AZUL, .20),
    estado("tendencia-sul", "f9", ["PR", "SC", "RS"], AZUL, .28),
]

om = json.loads((B / "openmeteo_capitais_3d.json").read_text())
capitais = [
    ("São Paulo", -46.64, -23.55),
    ("Rio de Janeiro", -43.20, -22.90),
    ("Campo Grande", -54.62, -20.45),
]
col = []
for nome, lon, lat in capitais:
    ponto = min(om, key=lambda d: (d["longitude"] - lon)**2 + (d["latitude"] - lat)**2)
    diaria = ponto["daily"]
    assert abs(ponto["latitude"] - lat) < .3 and abs(ponto["longitude"] - lon) < .3
    domingo = diaria["time"].index("2026-12-06")
    col.append(dict(id=nome, p=[lon, lat], v=diaria["precipitation_sum"][domingo]))
assert [c["v"] for c in col] == [20.6, 22.6, 14.1]
OM = "Open-Meteo · 06/12 · previsão pontual"
colunas = [dict(id="chuva-domingo", ini=em("f8", "forte"), fim=fim("f8"), dados=col,
                cor=AZUL, escala=28000, raio=43000, varredura=.12,
                ordem={c["id"]: i for i, c in enumerate(col)})]

pinos = []
def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=48):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))

pin("f1", "Pinheiro", "Pinheiro Machado (RS)", "MÍNIMA MEDIDA", -53.38, -31.58)
pin("f2", "Bagé", "Bagé (RS)", "GEADA NA REGIÃO", -54.11, -31.33)
pin("f3", "Acre", "Acre", "PANCADAS MAIS FORTES", -68.17, -9.24, em("f3", "Rondônia"))
pin("f3", "Rondônia", "Rondônia", "PANCADAS MAIS FORTES", -63.35, -10.78, em("f3", "partes"))
pin("f3", "partes", "Oeste do Amazonas", "PANCADAS MAIS FORTES", -66.3, -6.4)
pin("f5", "capital", "São Paulo (SP)", "MÁXIMA PREVISTA", -46.64, -23.55)
pin("f6", "Maranhão", "Norte do Maranhão", "CALOR À TARDE", -44.87, -4.40, em("f6", "Bahia"))
pin("f6", "Bahia", "Norte da Bahia", "CALOR À TARDE", -41.22, -10.78)
pin("f7", "Paraná", "Norte do Paraná", "CHUVA FORTE PONTUAL", -51.2, -23.3, em("f7", "centro-norte"))
pin("f7", "centro-norte", "Centro-norte paulista", "CHUVA FORTE PONTUAL", -48.0, -21.5, em("f7", "Mato"))
pin("f7", "Mato", "Mato Grosso", "CHUVA FORTE PONTUAL", -55.5, -14.5)
pin("f8", "capital", "São Paulo (SP)", "PREVISÃO DE DOMINGO", -46.64, -23.55, em("f8", "Grande"), h=26)
pin("f8", "Grande", "Grande Rio", "RISCO DE CHUVA FORTE", -43.20, -22.90, h=26)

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

painel("f1", "MÍNIMA MEDIDA · CAMPANHA GAÚCHA",
       inicio=max(CORTE_CAPA, em("f1", "1,3") - 1.18))
contador("f1", "1,3", 1.3, "°C", "#96d2ff", dec=1)
painel("f2", "SEXTA · RIO GRANDE DO SUL", [
    ("geada", "GEADA PERTO DE BAGÉ"),
    ("nuvens", "MAIS NUVENS NO LITORAL"),
])
painel("f3", "SEXTA · NORTE", [
    ("pancadas", "PANCADAS MAIS FORTES"),
    ("partes", "OESTE E SUDESTE DO AMAZONAS"),
])
painel("f4", "BRASIL · AVISOS DE TEMPESTADE",
       [("municípios", "AMARELO: POTENCIAL<br>LARANJA: PERIGO")],
       l="INMET · 56592 e 56594 · até 23h59")
contador("f4", "2.368", len(municipios), "municípios", "#ffcb4c")
painel("f5", "SEXTA · CENTRO-OESTE E SUDESTE",
       [("isoladas", "PANCADAS ISOLADAS")], fim_painel=em("f5", "capital"))
painel("f5", "SÃO PAULO · MÁXIMA PREVISTA", inicio=em("f5", "capital"))
contador("f5", "24", 24, "°C", de=22, faixa="22 A 24 °C")
painel("f6", "NORDESTE · MÁXIMA PREVISTA")
contador("f6", "39", 39, "°C", de=34, faixa="34 A 39 °C")
painel("f7", "SÁBADO · PREVISÃO", [
    ("forte", "CHUVA FORTE PONTUAL"),
    ("Paraná", "NORTE DO PR · CENTRO-NORTE DE SP · MT"),
])
mm = {c["id"]: f'{c["v"]:.1f}'.replace(".", ",") for c in col}
painel("f8", "DOMINGO · CHUVA PREVISTA", [
    ("forte", f'SÃO PAULO · {mm["São Paulo"]} MM'),
    ("litoral", f'CAMPO GRANDE · {mm["Campo Grande"]} MM'),
    ("Grande", f'RIO DE JANEIRO · {mm["Rio de Janeiro"]} MM'),
], l=OM)
painel("f9", "TENDÊNCIA ATÉ 18/12", [
    ("acima", "CHUVA ACIMA DA MÉDIA"),
    ("Sul", "EM BOA PARTE DO SUL"),
])
painel("f10", "COMENTA AQUI", [("onde", "DE ONDE VOCÊ É?"), ("tempo", "COMO ESTÁ AÍ?")], l="")
cta = dict(ini=ini("f11"), fim=DUR, a="APRENDA IA", b="inema.club")
club = dict(ini=em("f11", "inema.club"), fim=DUR, a="APRENDA IA", b="inema.club")

fontes = [
    dict(ini=IR_INI, fim=IR_FIM, html="NOAA / GOES-19 · " + IR_JANELA),
    dict(ini=ini("f4"), fim=fim("f4"), html="INMET · estados com municípios sob aviso de tempestade"),
    dict(ini=ini("f8"), fim=fim("f8"), html=MET + "<br>" + OM),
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
    a["fim"] = min(max(a["fim"], b["ini"]), b["ini"])

C = {'layout':'canto' if CANTO else 'avatar' if AVATAR else 'cheio','padding_baixo':640 if CANTO else 820,'padding_topo':290,'duracao':DUR,
'marca':'INEMA · CLIMA DO DIA','selo':'04/12 · Meteorologia', 'camera':camera,'sat':SAT,'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'club':club,'fontes':fontes,'legenda':legenda}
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
    for (const id of ['topo', 'leg']) {
      document.getElementById(id).style.opacity = t < 2 ? '0' : '1';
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
        unidade.textContent = 'FAIXA: ' + c.faixa;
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
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(municipios)} municípios INMET · {len(col)} colunas')
