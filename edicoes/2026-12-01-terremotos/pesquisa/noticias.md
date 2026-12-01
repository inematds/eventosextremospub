# Terremotos — edição de 01/12/2026 (piloto do modelo "Terremoto grande")

Dados baixados do USGS (feeds GeoJSON públicos) em 01/12/2026 02:56 (Brasília) = `pesquisa/bruto/baixado_em.txt`.
Horários convertidos para Brasília (UTC−3).

| Fato | Número | Fonte |
|---|---|---|
| Tremores no mundo nas últimas 24 h | 289 (22 com M ≥ 4,5) | USGS all_day.geojson (`bruto/usgs_all_day.geojson`) |
| M7,4 Ilhas Rat/Aleutas, Alasca | 30/11 00:07 (03:07 UTC), 10 km, us6000uee5 | USGS https://earthquake.usgs.gov/earthquakes/eventpage/us6000uee5 |
| Alerta de tsunami emitido e cancelado; sem relatos de danos | — | CNN https://www.cnn.com/2026/11/30/us/alaska-earthquake-california-aftershocks-cnn-hnk · ABC https://abcnews.com/US/magnitude-75-earthquake-alaskas-aleutian-islands-prompts-tsunami/story?id=138523925 |
| Réplica M6,0 cinco minutos depois | 30/11 00:12, us6000uee7 | USGS 4.5_week |
| Tremores a < 250 km do M7,4 nas últimas 24 h | 80 (12 com M ≥ 4,5; máx. 5,4) | USGS all_day (contagem própria) |
| M6,8 Chiapas, México | 30/11 10:36, 138,6 km, us6000uei4 | USGS https://earthquake.usgs.gov/earthquakes/eventpage/us6000uei4 |
| Mais de 40 imóveis danificados (escolas, hospitais, casas, igrejas) | 40+ | Protección Civil Chiapas via Diario Cambio 22 https://diariocambio22.mx/proteccion-civil-registra-mas-de-40-inmuebles-danados-causados-por-del-sismo-de-magnitud-6-8-en-chiapas/ |
| Catedral de Tuxtla Gutiérrez e rodovia federal 200 com danos | — | Nación321 https://www.nacion321.com/estados/2026/11/30/reportan-danos-en-edificios-iglesias-y-carreteras-de-chiapas-tras-sismo-de-68/ |
| População exposta a tremor leve a moderado (MMI IV–V) | 2.442.362 (900.493 + 1.541.869) | USGS PAGER `bruto/us6000uei4_pager_exp.json` (estimativa) |
| Contornos de intensidade | cont_mmi | USGS ShakeMap `bruto/us6000uei4_cont_mmi.json` |
| M6,7 Kamchatka, Rússia | 28/11 (sáb) 10:15, 191 km | USGS us6000ue3p |
| M5,0 Manhattan Beach (Los Angeles) | 28/11 14:30; 29.027 relatos "Você sentiu?" | USGS ci41581136 (DYFI) |
| Semana (M ≥ 4,5) | 103, 5 com M ≥ 6 | USGS 4.5_week.geojson |

Feridos em Chiapas (7) só em uma fonte (Billie Parker Noticias): ficou fora.
Limites de placas: PB2002 (Bird, 2003), via github.com/fraxen/tectonicplates. Fronteiras: Natural Earth 110m.

## Confirmação EMSC (01/12/2026, `bruto/emsc_m6.json`, seismicportal.eu FDSN)
- 30/11 03:07:41 UTC · M7,4 mw · 10 km · RAT ISLANDS, ALEUTIAN ISLANDS (bate com o USGS)
- 30/11 03:12:52 UTC · M6,0 mb · 15 km · RAT ISLANDS (réplica 5 min depois: bate)
- 30/11 13:36:01 UTC · M6,8 mw · 141,6 km · CHIAPAS, MEXICO (USGS: 138,6 km; o vídeo usa o USGS e cita a fonte)
- GDACS: a consulta à API (geteventlist) não devolveu JSON; fica para a próxima edição.
