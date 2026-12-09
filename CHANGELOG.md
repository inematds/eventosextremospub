## 09/12/2026 — Terremoto só com novidade

- Pedido do Nei: "analise se você está repetindo fatos do terremoto; se não tem nenhuma informação nova relevante, ou seja, terremotos fracos, não publique no dia". Trava `auto/sismos.py --pauta` no `rodar.sh` (M ≥ 6,0, América do Sul ≥ 5,0, ou PAGER amarelo+ depois da última edição publicada; tremor forte pode ser contado por inteiro, com réplicas, danos e histórico, e depois dele os outros tremores entram como panorama) e regra de não repetição no `auto/roteiro-terremotos.md`, com saída `SEM_PAUTA.txt`.
- Simulação nos diários de 02 a 09/12: só o de 05/12 (Fiji 6,4) teria saído.

## 08/12/2026 — Um terremoto por dia

- Pedido do Nei: "nos eventos extremos eu quero apenas um terremoto por dia". O vigia não gera alerta se o diário do dia já começou ou se outro alerta do dia já está na fila; o diário das 04h pula se um alerta do dia já entrou na fila. Evento barrado fica marcado como visto.
- Testes novos em `auto/test_sismos.py` (10 passam).

## 01/12/2026 — Terremoto grande aprovado e automatizado

- Piloto com avatar aprovado, x3 4186, publicação a partir de 06:15 no lives10 e redes.
- Timer diário de geração às 04h e vigia USGS a cada 5 min; estado persistente, sem repetição, com retomada.
- Alertas emergenciais com meta de 30 s e sem bloqueio de duração. Motor sísmico separado e mapa mundial preservados.
- Testes de horários, gatilhos, escalada e falha sem consumo do alerta.

## 01/12/2026 — Piloto "Terremoto grande" (motor-sismo)

Novo modelo de terremotos a partir da proposta do Nei (PDF "eventosextremospub-terremotos"). Dados reais do USGS (feeds GeoJSON de 24 h e 7 dias, ShakeMap e PAGER do evento principal). Motor próprio `motor-sismo/` (cópia do `motor/`, que não muda): tremores surgindo em ordem cronológica com onda de choque, cor pela profundidade, anéis no epicentro, limites de placas (PB2002), contornos reais do ShakeMap, corte subterrâneo em escala real de profundidade, sismograma, tremor de tela, mundo centrado no Pacífico (`repetir`) e mapa vetorial escuro (`vetor`) para zoom regional sem borrar. 1ª edição: `edicoes/2026-12-01-terremotos` (M7,4 Aleutas + M6,8 Chiapas), só para o bot v3, aguardando aprovação.

## 16/11/2026 — Recuperação da transcrição do avatar

Reprocessa lacunas do Whisper com contexto anterior, sem trocar trechos por transcrição pior. Retempo canônico usado por auto/avatar.sh; preserva avatar já baixado e validação por fala. Três regressões passaram e o Alerta de 16/11 recuperou dez falas com 97% de semelhança.

## 15/11/2026 — Motores independentes por etapa

Configuração comentada para roteiros de oito modos, três correções e duas etapas Metricool. Operação por Codex assinatura; APIs de modelos desativadas. Mantidos avatar obrigatório, lives10 e validadores. Testes locais, execução real de agente isolada e leitura real do MCP passaram.

