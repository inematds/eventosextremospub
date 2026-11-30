#!/usr/bin/env python3
"""Clima do DIA 30/11/2026. Boletim como fonte da previsão; --canto usa tempos do avatar."""
import os
import difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "30/11/2026"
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

# Aviso nacional de tempestade vigente no dia. A geometria do motor é estadual.
AV = json.loads((B / "inmet_avisos_ativos.json").read_text())
aviso = next(a for a in AV["hoje"] if a["id"] == 56547)
assert aviso["descricao"] == "Tempestade" and aviso["severidade"] == "Perigo Potencial"
assert aviso["inicio"] == "2026-11-30 08:47" and aviso["fim"] == "2026-11-30 23:59"
municipios = set(aviso["geocodes"].split(","))
assert len(municipios) == 2866 and all(re.fullmatch(r"\d{7}", c) for c in municipios)
UFCOD = dict(zip(
    "11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 31 32 33 35 41 42 43 50 51 52 53".split(),
    "RO AC AM RR PA AP TO MA PI CE RN PB PE AL SE BA MG ES RJ SP PR SC RS MS MT GO DF".split(),
))
ufs_aviso = {UFCOD[c[:2]] for c in municipios}

CORTE_CAPA = 2
# lon, lat, zoom, inclinação e rotação. Na versão canto o motor desloca o mapa para cima.
regioes = [
    (-48.9, -22.8, 4.32, 8, -5),
    (-53.9, -15.4, 3.25, 1, 0),
    (-65.5, -8.0, 4.05, 8, -4),
    (-42.2, -10.1, 4.05, 10, 3),
    (-48.7, -21.9, 4.44, 10, -5),
    (-51.4, -27.4, 4.32, 9, 1),
    (-54.7, -30.8, 4.85, 13, -8),
    (-49.2, -27.0, 4.22, 55, -13),
    (-51.4, -28.9, 4.75, 13, -5),
    (-47.6, -26.6, 4.15, 10, 2),
    (-53.0, -14.3, 3.20, 0, 0),
    (-53.0, -14.3, 3.20, 0, 0),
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
    chave(saida, loc, 26 if i == 8 else 3 if i < 11 else 0, .07 if i < 11 else 0)
chave(DUR, regioes[-1])
assert all(a["t"] < b["t"] for a, b in zip(camera, camera[1:])), camera

from PIL import Image, ImageChops, ImageStat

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
IR_FIM = fim("f2")
SAT = dict(fundo=dict(src="sat/web/mundo.jpg", bbox=[-180,-60,180,75], tint=[165,165,170]),
           base=suavizar_borda(web / "geocolor.jpg"), bbox=[-76,-35,-33,7], tint=[170,170,175],
           ir=dict(frames=BONS, tempos=[brt(z) for z in TS_VALIDOS], ini=CORTE_CAPA,
                   fim=IR_FIM, dur=IR_FIM - CORTE_CAPA, alfa=.88, rotulo="GOES-19 · NUVENS FRIAS (IR)"))
VENTO = em("f10", "vento")
VENTO_FIM = min(VENTO + 3.0, fim("f10"))
telas = [
    dict(src="capa-dia/abertura.png", ini=0, fim=CORTE_CAPA, fade=0, zoom=0, selo=MET),
    dict(src="capa-dia/vento-sul.png", ini=VENTO, fim=VENTO_FIM, fade=0, zoom=.04, selo="ILUSTRAÇÃO"),
]
# Vento de trovoada tem duração curta e caráter local. A foto mostra o vento costeiro
# previsto para quinta e sexta, no trecho que menciona esse fenômeno.

def estado(id_, fid, lista, cor=AZUL, alfa=.30):
    return dict(id=id_, ini=ini(fid), fim=fim(fid), ufs=sorted(lista), cor=cor, alfa=alfa)

estados = [
    estado("sp", "f1", ["SP"]),
    estado("inmet-56547", "f2", ufs_aviso, [241,199,44], .32),
    estado("oeste-amazonia", "f3", ["AM","AC","RO"]),
    estado("calor-nordeste", "f4", ["PI","CE","RN","PB","PE"], LAR, .30),
    estado("faixa-paulista", "f5", ["MS","SP","MG"]),
    estado("chuva-sul", "f6", ["PR","SC","RS"]),
    estado("campanha", "f7", ["RS"]),
    estado("acumulados", "f8", ["MS","SP","PR","SC","RS"], AZUL, .21),
    estado("frente-fria", "f9", ["RS","SC","PR","SP"], [95,175,255], .32),
]

om = json.loads((B / "openmeteo_capitais_3d.json").read_text())
capitais = [("São Paulo",-46.64,-23.55), ("Curitiba",-49.27,-25.43),
            ("Porto Alegre",-51.23,-30.03)]
col = []
for nome, lon, lat in capitais:
    ponto = min(om, key=lambda d: (d["longitude"] - lon)**2 + (d["latitude"] - lat)**2)
    diaria = ponto["daily"]
    assert abs(ponto["latitude"] - lat) < .3 and abs(ponto["longitude"] - lon) < .3
    assert diaria["time"][:3] == ["2026-11-30","2026-12-01","2026-12-02"]
    col.append(dict(id=nome, p=[lon, lat], v=round(sum(diaria["precipitation_sum"][:3]), 1)))
assert [c["v"] for c in col] == [32.3, 25.2, 27.4]
OM = "Open-Meteo · previsão por ponto de 30/11 a 02/12"
colunas = [dict(id="chuva-ate-quarta", ini=ini("f8")+.28, fim=fim("f8"), dados=col,
                cor=AZUL, escala=15000, raio=41000, varredura=.13,
                ordem={c["id"]: i for i,c in enumerate(col)})]

pinos = []
def pin(fid, palavra, nome, sub, lon, lat, fim_pin=None, h=58):
    instante = em(fid, palavra)
    fim_pin = fim(fid) if fim_pin is None else fim_pin
    assert instante < fim_pin, (fid, palavra, instante, fim_pin)
    pinos.append(dict(nome=nome, sub=sub, lon=lon, lat=lat, ini=instante, fim=fim_pin, h=h))

pin("f1","interior","Interior paulista","CHUVA FORTE PONTUAL",-49.06,-22.31)
pin("f3","oeste","Oeste do Amazonas","PANCADAS MAIS FORTES",-67.4,-5.8,em("f3","Acre"))
pin("f3","Acre","Acre","PANCADAS MAIS FORTES",-68.4,-9.15,em("f3","Porto"))
pin("f3","Porto","Porto Velho","PANCADAS MAIS FORTES",-63.90,-8.76)
pin("f4","Piauí","Piauí","CALOR NO NORDESTE",-42.6,-7.9,em("f4","Bahia"))
pin("f4","Bahia","Bahia","TEMPO SECO EM BOA PARTE",-42.6,-12.5)
pin("f5","Ourinhos","Ourinhos","CHUVA FORTE PONTUAL",-49.87,-22.98,em("f5","Campinas"))
pin("f5","Campinas","Campinas","CHUVA FORTE PONTUAL",-47.06,-22.90,em("f5","Bauru"))
pin("f5","Bauru","Bauru","CHUVA FORTE PONTUAL",-49.06,-22.31,em("f5","Triângulo"))
pin("f5","Triângulo","Triângulo Mineiro","PANCADAS PREVISTAS",-48.27,-19.02)
pin("f6","Paraná","Centro-norte do Paraná","PANCADAS À TARDE E À NOITE",-51.6,-24.0,em("f6","Catarina"))
pin("f6","Catarina","Santa Catarina","PANCADAS À TARDE E À NOITE",-51.4,-27.2,em("f6","Grande"))
pin("f6","Grande","Rio Grande do Sul","PANCADAS EM PARTE DO ESTADO",-52.8,-29.5)
pin("f7","Campanha","Campanha gaúcha","CHUVA NA TERÇA",-54.1,-31.3)
pin("f9","Serra","Serra Gaúcha","MÍNIMA NA SEXTA",-50.9,-28.65)
pin("f10","litoral","Costa Sul e paulista","VENTO SUL · QUI E SEX",-48.12,-26.7)

paineis = []
def painel(fid, k, linhas, inicio=None, fim_painel=None, l=MET):
    paineis.append(dict(ini=max(CORTE_CAPA, ini(fid)) if inicio is None else inicio,
                        fim=fim(fid) if fim_painel is None else fim_painel,
                        k=k, itens=[dict(t=em(fid,pal),txt=txt) for pal,txt in linhas],
                        l=l, borda="rgba(60,150,255,.8)"))

def contador(fid, palavra, ate, unid, cor="#ff8c1a", de=0):
    paineis[-1]["contador"] = dict(de=de, ate=ate, ini=em(fid,palavra)-1, dur=1,
                                   dec=0, cor=cor, unid=unid)

painel("f1","SEGUNDA · INTERIOR PAULISTA",[("chuva","RISCO DE CHUVA FORTE")])
painel("f2","INSTABILIDADE NO CENTRO-SUL",[("trovoada","VENTO FORTE PONTUAL")],
       fim_painel=em("f2","INMET"))
painel("f2","AVISO DE TEMPESTADE",[("INMET","2.866 MUNICÍPIOS NO BRASIL")],
       inicio=em("f2","INMET"), l="INMET · perigo potencial · até 23h59")
painel("f3","NORTE · SEGUNDA",[("Amazonas","OESTE E SUL DO AMAZONAS"),("Acre","ACRE E PORTO VELHO")])
painel("f4","NORDESTE · MÁXIMA PREVISTA",[],fim_painel=em("f4","Bahia"))
contador("f4","40",40,"°C · ATÉ, SOBRETUDO NO PI",de=35)
painel("f4","BAHIA",[("seca","TEMPO SECO EM BOA PARTE")],inicio=em("f4","Bahia"))
painel("f5","CHUVA FORTE EM SP",[("Ourinhos","OURINHOS · BAURU · CAMPINAS")])
painel("f6","SUL · SEGUNDA",[("tarde","PANCADAS À TARDE E À NOITE")])
painel("f7","TERÇA · RIO GRANDE DO SUL",[("Campanha","CHUVA NA CAMPANHA")])
painel("f8","CHUVA PREVISTA ATÉ QUARTA",[
    ("acumular","SÃO PAULO 32,3 MM"),
    ("Paulo","CURITIBA 25,2 MM · PORTO ALEGRE 27,4 MM"),
], l=OM)
painel("f9","FRENTE FRIA · QUINTA",[("quinta","TEMPERATURA CAI NO CENTRO-SUL")],
       fim_painel=em("f9","sexta"))
painel("f9","SEXTA · MÍNIMA NA SERRA",[],inicio=em("f9","sexta"))
contador("f9","7",7,"°C · ENTRE 5 E 7","#96d2ff",de=5)
painel("f10","QUINTA E SEXTA",[("vento","VENTO SUL MAIS FORTE"),("navegação","ATENÇÃO NA COSTA")])
painel("f11","COMENTA AQUI",[("onde","DE ONDE VOCÊ É?"),("tempo","COMO ESTÁ AÍ?")],l="")
cta = dict(ini=ini("f12"),fim=DUR,a="APRENDA IA",b="inema.club")
club = dict(ini=em("f12","inema.club"),fim=DUR,a="APRENDA IA",b="inema.club")

INMET = "INMET · estados com municípios sob aviso de tempestade"
fontes = [
    dict(ini=CORTE_CAPA,fim=ini("f2"),html=MET+"<br>NOAA / GOES-19 · "+IR_JANELA),
    dict(ini=ini("f2"),fim=IR_FIM,html=INMET+"<br>NOAA / GOES-19 · "+IR_JANELA),
    dict(ini=ini("f3"),fim=ini("f8"),html=MET),
    dict(ini=ini("f8"),fim=fim("f8"),html=MET+"<br>"+OM),
    dict(ini=ini("f9"),fim=fim("f10"),html=MET),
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
'marca':'INEMA · CLIMA DO DIA','selo':'30/11 · Meteorologia', 'camera':camera,'sat':SAT,'colunas':colunas,'telas':telas,'estados':estados,'pinos':pinos,'paineis':paineis,'cta':cta,'club':club,'fontes':fontes,'legenda':legenda}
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
      if (numero && t < c.ini + c.dur && Number(numero.textContent) === c.ate) {
        numero.textContent = String(c.ate - 1);
      }
    }
    const entrada = Math.max(0, (t - colunas.ini + .5) * 2);
    const saida = Math.max(0, (colunas.fim + .5 - t) * 2);
    camada.style.opacity = Math.min(1, entrada, saida);
  };
});
"""
(AQUI/'cena.js').write_text('window.CENA='+json.dumps(C,ensure_ascii=False)+';'+AJUSTE)
print(f'cena.js ok · {DUR}s · {len(BONS)} quadros IR · {len(municipios)} municípios INMET · {len(col)} colunas')
