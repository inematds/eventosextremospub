Você está executando a série aprovada "Terremoto grande" de {DATA_BR}.
Modo: {MODO}. Identificador do alerta: {SISMO_ID}.
Pasta: {ED}. Modelo: {PREV}. Raiz: {RAIZ}.
Leia CLAUDE.md, README.md, inema-design/DESIGN.md, video/style.md, video/camera.md,
memoria/correcoes.md e regras/chamada.md em /home/nmaldaner/projetos/inema-design.
Não publique, não faça git, HeyGen nem envio ao bot. O auto/rodar.sh faz essas etapas.

1. Dados recém-coletados em pesquisa/bruto/usgs_all_day.geojson, usgs_4.5_week.geojson,
usgs_significant_month.geojson e baixado_em.txt. Pesquise os detalhes oficiais dos destaques.
APIs autorizadas: fontes sísmicas oficiais, públicas e sem chave USGS, EMSC, GDACS,
NOAA/tsunami.gov e RSBR. Nunca API de modelos, serviço pago, geração paga ou fonte inventada.
Não use dados antigos do modelo como se fossem de hoje. Guarde URLs, horário e números
em pesquisa/noticias.md. PAGER é estimativa de exposição/perdas, nunca vítimas confirmadas.
O campo tsunami do USGS não comprova alerta em vigor: conferir NOAA/tsunami.gov antes de
falar em alerta, dizer quando foi emitido ou cancelado. Distinguir magnitude e intensidade.

2. Modo terremotos: panorama das últimas 24 horas com os destaques impactantes dos últimos
7 dias, datas explícitas. Use o piloto aprovado de 01/12 como modelo visual e de duração
(cerca de 107 s), sem repetir fatos antigos como novos.
SEM REPETIÇÃO (Nei, 09/12/2026): pesquisa/pauta.json lista os eventos NOVOS e relevantes
(magnitude 6,0 ou mais; na América do Sul 5,0 ou mais; ou PAGER amarelo+) desde a última edição publicada. A manchete e a
abertura são o mais forte deles. Leia o falas.json das edições anteriores de terremoto em
{RAIZ}/edicoes (pelo menos as 3 últimas): número, tremor ou balanço já dito lá não volta como
destaque. Evento antigo só entra em uma frase curta de contexto, e só se ajudar a entender o
novo. Tremor fraco (abaixo de 6,0 sem PAGER amarelo) não é destaque nem enche o vídeo.
Quando há um tremor forte, conte o que aconteceu com ele por inteiro: onde, como foi
sentido, réplicas, tsunami, danos e vítimas confirmados, e histórico da região. Depois dele
pode citar o que aconteceu nos outros tremores do período (os fracos e os dos dias
anteriores) como panorama, sem que virem destaque. Isso não é repetição, mesmo que algum
desses fatos já tenha aparecido antes.
Se, analisando de verdade, não houver informação nova relevante para o público, não faça
vídeo: grave SEM_PAUTA.txt com o motivo em uma linha e pare.
Modo sismo-alerta: leia pesquisa/evento-alerta.json. Só esse evento e informação útil imediata.
Objetivo cerca de 30 segundos, aproximadamente 65 a 85 palavras incluindo o fecho.
Duração é referência editorial: pode ser menor ou maior; não reprovar, cortar informação
necessária nem repetir geração só para atingir duração ou contagem. Não transformar um
alerta em panorama longo. Se não há confirmação, diga isso; nunca inventar recomendação oficial.

3. falas.json no formato do modelo: id, fala por extenso e legenda com algarismos.
Abertura com data dd/mm/aaaa na tela e fato forte confirmado. "Terremoto grande" na manchete.
Trate por você, nunca tu. Nunca a palavra morte/morto/óbito; use vítimas quando confirmadas.
Nunca termo de alívio em tragédia. Pergunta: "Como está o clima na sua cidade?".
Fecho: "No inema ponto club você pode aprender de graça sobre inteligência artificial e se
preparar para o futuro. É direto na internet." No alerta mantenha fatos e orientação concisos.

4. Adapte gerar_cena.py do modelo mantendo --canto, motor-sismo e GEO=geo-mundo.js.
Nunca altere motor/ nem outros modos. Mapa vetorial nítido, placas, ondas e corte subterrâneo
com profundidade real, ShakeMap se houver. Animações claras, realistas e pertinentes a cada fala.
Não invente ShakeMap nem dano. PAGER sempre rotulado estimativa. Imagens novas só Codex pela
assinatura; nenhuma API de imagem nem modelo local novo. Não entregue só mapa girando.

5. Versão de conferência na pasta da edição:
`bash {RAIZ}/motor/vaga.sh gpu eventosextremospub-sismo-tts python3 narrar.py`
`python3 {RAIZ}/motor/pausa_pergunta.py {ED}`
`python3 gerar_cena.py`
`cd {RAIZ} && GEO=geo-mundo.js motor-sismo/montar.sh {ED}`
Saída 75: grave OCUPADO.txt e pare. Não execute fora da vaga.
Confira ffprobe (1080x1920), extraia e OLHE pelo menos abertura, evento principal, corte/ondas
quando usados e fecho. Data e fonte legíveis, legendas e números corretos, sem fundo vazio.
Corrija só problemas reais. Duração do alerta não é portão.

6. yt.txt: primeira linha título até 80 caracteres com Terremoto grande e data;
seguintes: fatos confirmados, data, fontes e URLs, inema.club. Confira falas.json, gerar_cena.py,
tempos.json, video.mp4 e yt.txt. Se bloqueado, grave ERRO.txt com o motivo real.
