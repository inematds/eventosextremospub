## 01/12/2026 — Piloto "Terremoto grande" (motor-sismo)

Novo modelo de terremotos a partir da proposta do Nei (PDF "eventosextremospub-terremotos"). Dados reais do USGS (feeds GeoJSON de 24 h e 7 dias, ShakeMap e PAGER do evento principal). Motor próprio `motor-sismo/` (cópia do `motor/`, que não muda): tremores surgindo em ordem cronológica com onda de choque, cor pela profundidade, anéis no epicentro, limites de placas (PB2002), contornos reais do ShakeMap, corte subterrâneo em escala real de profundidade, sismograma, tremor de tela, mundo centrado no Pacífico (`repetir`) e mapa vetorial escuro (`vetor`) para zoom regional sem borrar. 1ª edição: `edicoes/2026-12-01-terremotos` (M7,4 Aleutas + M6,8 Chiapas), só para o bot v3, aguardando aprovação.

## 16/11/2026 — Recuperação da transcrição do avatar

Reprocessa lacunas do Whisper com contexto anterior, sem trocar trechos por transcrição pior. Retempo canônico usado por auto/avatar.sh; preserva avatar já baixado e validação por fala. Três regressões passaram e o Alerta de 16/11 recuperou dez falas com 97% de semelhança.

## 15/11/2026 — Motores independentes por etapa

Configuração comentada para roteiros de oito modos, três correções e duas etapas Metricool. Operação por Codex assinatura; APIs de modelos desativadas. Mantidos avatar obrigatório, lives10 e validadores. Testes locais, execução real de agente isolada e leitura real do MCP passaram.

