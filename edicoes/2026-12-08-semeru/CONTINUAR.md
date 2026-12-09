# Short avulso do Semeru (08/12/2026) — job #189856 do openpcbot v3

Ordem do Nei (08/12 18:18, Telegram): "pesquisa sobre a explosão desse vulcão E cria um vídeo E publique agora nos eventos
extremos do X3. consiga imagens completas e explique a situação localização e como está a população local".

Travas: só publica COM AVATAR (estúdio HeyGen, nunca API de criação; NUNCA reenviar: o id está em avatar/video_id.txt);
nunca "morte/mortos/morreu"; fatos só de pesquisa/noticias.md; nada de Vercel.

Feito: pesquisa, imagens, roteiro, cena, versão mapa e layout com avatar conferidos, avatar enviado ao estúdio
(serviço de usuário `semeru-terminar`, `terminar.sh` com SO_RENDER=1: baixa e renderiza, NÃO publica).

Falta (nesta pasta):
1. `terminar.log` diz "render pronto" → seguir. Diz "FALHOU" → ler `avatar.log` e `build-avatar.log`, corrigir a causa e
   rodar `SO_RENDER=1 bash terminar.sh` (reaproveita o avatar). Sem avatar não publica; avisar o motivo no v3.
2. Olhar `quadros/av_folha.jpg` (e extrair mais quadros se preciso): "ILUSTRAÇÃO" legível na capa; sem mapa-múndi entre
   o alerta de IA (f9) e a pergunta; painel sem cobrir o avatar; CTA do inema.club no fim. `lufs.txt` ~ -14.
3. A fala f3 termina em número ("até quatro"): conferir em `avatar/tempos.json` / transcrição do fim da f3 que o
   "quatro" saiu inteiro. Não reenviar o avatar por isso.
4. `bash publicar.sh` (NÃO rodar terminar.sh sem SO_RENDER: ele refaz o render). Publica na fila do x3, manda ao v3,
   commit e push.
5. O roteiro diz "nesta terça" e "desta noite". Se o horário do item na fila cair em 09/12, ver no yt-pub-x3 se dá para
   antecipar (`--quando "AAAA-MM-DD HH:MM"`); se não der, deixar e avisar a data.
6. Gravar `CONTINUAR.resultado` ("FEITO: …" ou "FALHOU: …") e dizer ao Nei no v3 o item e o horário; se está só na fila,
   não chamar de publicado.
Obs. ao Nei: o reel das fotos dele é conteúdo de IA, não é o Semeru; nenhuma retirada de moradores noticiada em 12/2026.
