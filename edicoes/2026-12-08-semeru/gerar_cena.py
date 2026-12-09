#!/usr/bin/env python3
"""Semeru 08/12/2026 (avulso). Mapa do mundo até Java + telas (fotos reais datadas, mapas, ilustrações). --canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATA = "08/12/2026"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas da legenda, mantendo os tempos."""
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


ROT = {f["id"]: f["legenda"] for f in json.loads((AQUI / "falas.json").read_text())}
for t in T:
    t["palavras"] = roteiro(t, ROT[t["id"]])
FALA = {t["id"]: t for t in T}


def em(fid, palavra):
    for p in FALA[fid]["palavras"]:
        if n(p["w"]) == n(palavra):
            return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada")


ini = lambda f: FALA[f]["ini"]
fim = lambda f: FALA[f]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.4, 2)

telas = []


def tela(src, a, b, selo, fade=.22):
    assert 0 <= a < b, (src, a, b)
    assert (AQUI / f"imgs/{src}.jpg").is_file(), src
    telas.append({"src": f"imgs/{src}.jpg", "ini": round(a, 3), "fim": round(b, 3), "fade": fade, "zoom": .04, "selo": selo})


def seq(a, b, itens):
    """divide [a,b] igualmente entre as telas (troca sem buraco)."""
    d = (b - a) / len(itens)
    for k, (src, selo) in enumerate(itens):
        tela(src, a + k * d, a + (k + 1) * d + (.15 if k < len(itens) - 1 else 0), selo)


IL = "ILUSTRAÇÃO"
R25 = "FOTO REAL DE 19/11/2025 · BNPB"
SEMERU = {"lon": 112.92, "lat": -8.11}
# f1: capa ilustrada e logo uma foto real
c = min(4.6, max(3.2, em("f1", "vulcão") + 1.6))
tela("capa", 0, c, IL, fade=.01)
seq(c - .1, fim("f1"), [("r_2025b", R25), ("r_jul25", "FOTO REAL DE 2025 · IKHSAN NURZAIN · CC BY-SA 4.0")])
# f2: mapa do mundo voa até Java, depois relevo e foto
K = lambda t, lon, lat, z: {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": z, "pitch": 0, "bearing": 0}
a2, voo = ini("f2"), ini("f2") + 2.8
camera = [K(0, 60, 5, 1.5), K(a2, 60, 5, 1.5), K(a2 + 2.0, 113, -7, 3.1), K(DUR, 113, -7, 3.15)]
pinos = [{"nome": "Semeru", "sub": "Java · Indonésia", **SEMERU, "ini": a2 + 1.2, "fim": voo, "h": 90}]
seq(voo, fim("f2"), [("mapa_local", ""), ("r_lumajang", "FOTO REAL DE 2023 · NOVEMBO N. AZIZ · CC0")])
seq(ini("f3"), fim("f3"), [("r_cratera", "FOTO DE ARQUIVO (2013) · CHAFIDWAHYU · CC BY-SA 4.0"),
                           ("r_jul25", "FOTO DE ARQUIVO (2025) · IKHSAN NURZAIN · CC BY-SA 4.0"),
                           ("capa", IL)])
seq(ini("f4"), fim("f4"), [("fluxo", IL), ("r_2025", R25)])
seq(ini("f5"), fim("f5"), [("mapa_zona", ""), ])
seq(ini("f6"), fim("f6"), [("r_lumajang", "FOTO REAL DE 2023 · LUMAJANG · CC0"), ("r_2025", R25), ("vila", IL)])
seq(ini("f7"), fim("f7"), [("mapa_local", ""), ("vila", IL)])
chuva = em("f8", "chuva")
tela("r_2021", ini("f8"), chuva, "FOTO REAL DE 2021 · BNPB")
tela("mapa_zona", chuva - .1, fim("f8"), "")
seq(ini("f9"), ini("f10") + .2, [("r_2025b", R25)])
seq(ini("f10"), fim("f10"), [("r_jul25", "FOTO REAL DE 2025 · IKHSAN NURZAIN · CC BY-SA 4.0")])
seq(ini("f11"), DUR, [("capa", IL)])

hero = [{"ini": 0, "fim": c, "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:92px">VULCÃO SEMERU</div>'
         '<div class="t2" style="font-size:112px">11 ERUPÇÕES</div><div class="t4">em pouco mais de 5 horas<br>Indonésia · fonte: BNPB<br>imagem: ILUSTRAÇÃO</div>'}]
VERM, LAR, AZ = "#ff665d", "#ff8c1a", "#5ec8ff"


def cont(fid, palavra, numero, cor, unid, k, linha, a=None, b=None):
    t0 = max(ini(fid), em(fid, palavra) - 1.0)
    return {"ini": t0 if a is None else a, "fim": fim(fid) if b is None else b, "k": k,
            "contador": {"de": 0, "ate": numero, "dec": 0, "ini": t0, "dur": 1.0, "cor": cor, "unid": unid}, "l": linha}


paineis = [
    cont("f1", "11", 11, VERM, "ERUPÇÕES", "HOJE · HORÁRIO LOCAL", "das 00h48 às 06h11 · BNPB", a=c),
    cont("f2", "3.676", 3676, AZ, "METROS", "O PONTO MAIS ALTO DE JAVA", "Lumajang e Malang", a=voo),
    cont("f3", "800", 800, LAR, "METROS DE CINZA", "COLUNAS DE 200 A 800 M", "acima do topo · BNPB · 08/12",
         b=em("f3", "alerta")),
    {"ini": em("f3", "alerta"), "fim": fim("f3"), "k": "NÍVEL DE ALERTA",
     "itens": [{"t": em("f3", "alerta"), "txt": "Nível 3 de 4 (Siaga)"}]},
    cont("f4", "quilômetros", 5, VERM, "KM ENCOSTA ABAIXO", "SÁBADO · 05/12", "fluxo piroclástico · posto de observação"),
    cont("f5", "13", 13, LAR, "KM PROIBIDOS", "AO LONGO DO BESUK KOBOKAN", "+ 500 m das margens · BNPB"),
    {"ini": ini("f6"), "fim": fim("f6"), "k": "E A POPULAÇÃO? · 05/12",
     "itens": [{"t": em("f6", "avalanche"), "txt": "Área já interditada"}, {"t": em("f6", "moradores"), "txt": "Rotina mantida"},
               {"t": em("f6", "plantão"), "txt": "Plantão 24 h"}]},
    {"ini": ini("f7"), "fim": fim("f7"), "k": "NESTE MÊS · ATÉ 08/12",
     "itens": [{"t": em("f7", "anúncio"), "txt": "Sem retirada anunciada"}, {"t": em("f7", "rotas"), "txt": "Conheça as rotas de fuga"}]},
    {"ini": ini("f8"), "fim": fim("f8"), "k": "O PERIGO TEM MEMÓRIA",
     "itens": [{"t": em("f8", "2021"), "txt": "2021: vilas cobertas"}, {"t": chuva, "txt": "Chuva: risco de lahar"}]},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "ATENÇÃO",
     "itens": [{"t": ini("f9"), "txt": "Há vídeo feito com IA"}, {"t": em("f9", "Confira"), "txt": "Confira antes"}]},
    {"ini": ini("f10"), "fim": fim("f10"), "k": "COMENTA AQUI",
     "itens": [{"t": em("f10", "clima"), "txt": "Como está o clima na sua cidade?"}]},
]
cta = {"ini": ini("f11"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club", "img": True}
f = lambda a, b, h: {"ini": a, "fim": b, "html": h}
fontes = [f(0, fim("f1"), "BNPB via ANTARA · 08/12"), f(ini("f2"), fim("f2"), "PVMBG · mapa: NASA"),
          f(ini("f3"), fim("f3"), "BNPB via ANTARA · 08/12"), f(ini("f4"), fim("f4"), "Posto de observação · Liputan6 · 05/12"),
          f(ini("f5"), fim("f5"), "BNPB · 08/12 · PVMBG"), f(ini("f6"), fim("f6"), "BPBD Lumajang · Liputan6 · 05/12"),
          f(ini("f7"), fim("f7"), "BNPB · busca na imprensa até 08/12"), f(ini("f8"), fim("f8"), "BNPB · 2021 e 08/12"),
          f(ini("f9"), DUR, "INEMA · inema.club")]

AM = "#FACC15"
LUGAR = {"semeru", "indonesia", "java", "lumajang", "malang", "besuk", "kobokan", "inemaclub", "cidade"}
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = (AM if k in LUGAR else None) or (VERM if re.search(r"\d", k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        nxt = len(t["palavras"][i + 1]["w"]) if i + 1 < len(t["palavras"]) else 0
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1 or sum(len(b["w"]) + 1 for b in bloco) + nxt > 18:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(max(a["fim"], b["ini"]), b["ini"])

C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo": 640 if CANTO else 820,
     "duracao": DUR, "padding_topo": 0 if AVATAR else 200, "marca": "INEMA · EVENTOS EXTREMOS", "selo": "BNPB · BPBD · 08/12",
     "camera": camera, "sat": {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [200, 200, 200]},
     "telas": telas, "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta, "fontes": fontes, "legenda": legenda}
ESTILO = """
body .painel .u { display: block; margin-left: 0; }
body.cn .painel .n { font-size: 92px; }
body.cn .painel .u { margin-left: 0; }
body #marca { text-shadow: 0 2px 8px #05080c; }
body #leg:not(:empty) { width: fit-content; max-width: calc(100% - 80px); margin-inline: auto; padding: 10px 18px; border-radius: 14px; background: rgba(5,8,12,.82); }
body #leg span[style*="rgba"] { color: #b5bcc5 !important; }
"""
C["estilo"] = ESTILO
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";\n"
    "const estiloDaEdicao = document.createElement('style');\nestiloDaEdicao.textContent = window.CENA.estilo;\ndocument.head.append(estiloDaEdicao);\n")
print(f"cena.js: {DUR}s, {len(legenda)} blocos, {len(telas)} telas")
