## 2026-09-25 - Resumo simples do Aprendizado

Painel inicial com candidatos criados, em teste, filtros aplicados agora e
rejeitados/revertidos. Etapa e ultima mensagem/data, estado de novas copias
Demo e criterios de avancar. Contagens globais independentes da paginacao;
aplicado exige ponteiro ativo e baseline atual. Consulta SQLite somente leitura,
sem treino ou mutacao de admissao. Falha aparece indisponivel, nao zero.
Sete testes passaram incluindo renderizacao e filtro de baseline antigo.

## 2026-09-24 - Aprendizado persistente e M30 Demo

Coleta causal separada do runtime de mercado; baseline versionada preserva
Replay, setups e filtros M23. M30 adicional habilitado na mesma Demo hedging,
com identidade, pareamento e cesta independentes. Real permanece desligada.
Ciclo estatistico diario persistente: candidato congelado, validacao futura,
promocao somente M30 e reversao conservadora. Sem amostra, mantem baseline.
Validacao: 272 testes e dois subtestes; recarga controlada com health OK e
selecao, estado online e agenda byte-identicos. Aba Aprendizado confirmada
no navegador com 313 variantes (60 prospectivas), banco 4.44 MiB e consulta
local de aproximadamente 3 ms. Diario inicial INCONCLUSIVO. Nenhum par M30
natural confirmado ainda; nenhuma ordem forcada para testar. Proximo marco:
conciliar a primeira dupla natural e acumular evidencia futura suficiente.
Contrato: docs/architecture/OPERATIONAL_MODEL_30_LEARNING.md.

## 2026-09-23 - Canais visuais em todos os modelos

Canais paralelos por pivos confirmados habilitados por padrao em todos os
paineis individuais, historico proprio ou fontes M23. Inclui curva agregada
M23 sem faixa/tabela G/P, preservando a excecao anterior. Chaves visuais novas
substituem antigos defaults desligados. Nenhuma regra operacional alterada.
AppTest renderizou M10/M18/M23/M29 sem excecao com canais ativos.
Teste legado recebeu position nos dados simulados para o contrato historico.

Recarga concluida pelo launcher oficial. Health ok e pagina HTTP200;
selecao, estado online e agenda preservados por hash. Real DISABLED.
Construtor historico M29 aceita historical_alternations em processo novo;
a recarga remove a classe antiga em memoria observada no erro do relatorio.
Nenhuma ordem enviada para testar, nenhum ajuste de posicao executado.

## 2026-09-23 - Defesa inicial USD200 nas entradas diretas M23

Novas ordens diretas M23 recebem SL limitado a USD200 de perda bruta modelada
por order_calc_profit da corretora, com ativo, volume e preco do request.
Stops estruturais menores sao preservados; falhas bloqueiam envio. TP, RSI,
fontes, lotes e gestao existente preservados. Copias M29 mantem sua defesa
vigente separada. Nenhuma alteracao retroativa de posicoes ou pendentes.
Validacao: 241 testes e quatro subtestes aprovados, incluindo executor falso,
M18/M20 BUY/SELL, stops menores/maiores, falhas e saidas RSI50.
Contrato: docs/architecture/M23_FIXED_LOSS_DEFENSE.md.

## 2026-09-23 - Restauracao historica M29 e defesa fixa USD200

Usuario confirmou a referencia da operacao 5400 e autorizou o pacote completo.
Copias normais M8/M10/M18/M20 a 0.10; M7 por sequencia historica, espelho 0.20.
Canais deixam de comandar entradas. Defesa somente em novas copias normais
dessas quatro fontes via M23, mantendo TP e stop estrutural mais proximo.
Broker calcula risco bruto em USD; falha bloqueia entrada. Sem trailing.
Posicoes existentes e M7 espelhado fora da defesa; Real permanece desligada.
Validacao final: 248 testes e dois subtestes aprovados. Recarregado pelo
launcher oficial; health local ok, publico HTTP200, novo ciclo Demo
AGUARDANDO_PLANO/SEM_GATILHO_VALIDO e Real DISABLED confirmados.
Contrato e limitacoes: docs/architecture/M29_HISTORICAL_FIXED_DEFENSE.md.

## 2026-09-21 - Canais independentes M7, M8, M10, M18 e M20 no M29

Usuario autorizou ampliar normal/espelhado para M8, M10, M18 e M20.
Cada fonte usa apenas suas posicoes originais M23 encerradas no ouro.
Estado separado por fonte, conta e ativo; sem canal confirmado aguarda.
Mesma regra causal de tendencia e um fechamento fora; RR1 no espelho,
lote 0.20 espelhado e 0.10 normal. Dupla exige entrada original confirmada
do mesmo sinal e espera ambas encerrarem. Retry persistente legado segue
somente M7; demais fontes nao reutilizam confirmacoes historicas.
M1/M2/M5 normais, M21/M22 fora, Real desabilitada; sem alterar posicoes abertas.
Primeira regressao: 147 testes aprovados. Checagem final: 178 testes e dois
subtestes aprovados. Carregado pelo launcher oficial; health local ok e
site publico HTTP 200. Status Real DISABLED confirmado apos a recarga.

## 2026-09-21 - M7/M29: um encerramento fora do canal

Complemento autorizado: primeiro canal confirmado ou mudanca de tendencia
define NORMAL na alta e ESPELHADO na baixa. Um rompimento inferior antecipa
ESPELHADO; superior antecipa NORMAL. Reformar canal da mesma tendencia nao
desfaz essa antecipacao. No mesmo encerramento, rompimento tem precedencia.
Referencia M23/M7, sincronizacao e lotes preservados.

Complemento validado com 33 testes aprovados e carregado pelo launcher oficial.
Health local ok, site publico HTTP 200 e status Real DISABLED apos recarga.
Nao houve comando de encerramento de posicoes nem ativacao da Real.

Usuario autorizou um encerramento abaixo do piso para ESPELHADO e um acima
do teto para NORMAL. Referencia segue M23/M7 no ouro, pivos confirmados sem
futuro. Grafico canonico usa a mesma constante operacional. Formacao do canal
continua exigindo dois topos e dois fundos. Lotes normal 0.10 e espelhado 0.20,
sincronizacao, fontes e autorizacao Real nao alterados.

Validacao: 25 testes aprovados nos suites de canal M7, pivos, grafico operacional
e copia M23/M29. Primeira tentativa teve erros de permissao do TEMP; repeticao
isolada com basetemp novo passou. Painel recarregado pelo launcher oficial;
health local ok e site publico HTTP 200. Nenhum encerramento forcado.

## 2026-09-20 - Origem registrada na tabela de saidas

Modelo entrada prioriza envio Demo aceito com mesmo ticket e simbolo, em vez
do fallback TREND_MOMENTUM. Copias M29 incluem origem e modo registrado.
Leitura local limitada aos ultimos 2000 registros, com cache invalidado por mtime.
Sete verificacoes passaram: cinco posicoes de ouro e dois casos sem match.
Sem alteracao de sinais, posicoes ou autorizacao da Real.

## 2026-09-20 - Estado armado restaurado nos fragments

Corrigida sessao aberta antes da retomada semanal: fragments global e Forex
restauram o estado online persistido antes de consultar o snapshot do robo.
Antes, somente o layout completo fazia essa leitura, mantendo INATIVO/DISARMED
na tela enquanto o background ja monitorava. Nao altera agenda, sinais ou Real.
Tres testes especificos passaram. Suite facade: sete falhas preexistentes
reproduzidas tambem sem este patch; nao corrigidas nesta missao.

## 2026-09-18 - M7 somente ouro; Bitcoin retirado de novas entradas

Usuario reiterou retirar Bitcoin do M7. Escopo canonico passa a XAUUSD; universo
global de pesquisa mantem BTCUSD para outros modelos. Provider recusa M7 BTC
direto e copias M23/M29 antes de acessar terminal, inclusive plano antigo em cache.
Identidade legada M7 preservada para historico e gestao. Nao fecha posicoes, nao
apaga grafico/historico BTC e nao altera selecao, Real, agenda ou demais fontes.
Validacao: 93 testes passaram, incluindo escopo, barreira, copia e sincronizacao.
Catalogo consultado: M28 tem 3 candidatos BTC elegiveis, mas selecao salva contem
somente M23; nenhum modelo adicional foi ativado.

## 2026-09-18 - Graficos M7 separados: ouro e Bitcoin

Corrigida mistura da curva M23/M7: relatorio mostrava 46 XAUUSD e 20 BTCUSD
juntos. A vista agora tem dois graficos independentes, ambos lendo as posicoes
conciliadas pelo mesmo leitor do modo: ouro 46 / +US$3543.19; Bitcoin 21 /
-US$469.57 na verificacao. Custos entram uma vez por posicao; a diferenca de
US$16.10 do ouro no agregador antigo nao e herdada na nova vista. Agregador geral
legado nao foi alterado nesta missao. Historico completo por ativo, controles e
sequencias separados; uma leitura em cache abastece ambas as curvas. Falha de
leitura nao substitui silenciosamente a curva pelo relatorio misto.

Ancoras das duas bordas passam a aparecer tracejadas ate a confirmacao; projecoes
posteriores mantidas. Nao muda geometria operacional nem criterio de modo.
Somente ouro e referencia M29/M7; Bitcoin continua descritivo. Testes: 98 passaram,
incluindo isolamento por ativo, equivalencia com modo, schema e chaves unicas.
Selecao, Real, agenda, lotes, fontes e ordens preservados. Nenhum trade manual.

## 2026-09-18 - Canal por pivos operacional somente no M7 do M29

Usuario autorizou substituir o gatilho G/P por canal paralelo causal: dois
encerramentos consecutivos abaixo do piso ativam ESPELHADO, dois acima do teto
ativam NORMAL. Referencia M23 S7 liquidada, isolada por conta e ativo. Dois topos
e dois fundos confirmados formam o canal; todo encerramento pode romper, mesmo
sem novo pivo ou com resultado zero. Canal congelado durante a confirmacao;
geometria identica nao apaga contagem. Ausencia de estrutura/historico bloqueia
novo plano. Detalhes em docs/architecture/M29_M7_PIVOT_CHANNEL.md.

Fontes atuais, lotes, RR, sincronizacao, posicoes e selecao somente M23 preservados.
Real segue DISABLED. Painel mostra por padrao pivos para M23/M7, historico inteiro,
com controles apenas visuais. Dados/recortes visuais nao comandam o modo.

Validacao: 260 testes e 26 subtestes passaram; 47 prefixos dos 46 encerramentos
conciliados sem uso de futuro. Leitura atual Demo confirmada: modo NORMAL apos
os encerramentos 45 e 46 acima do teto. Estado recalculado pelo servico normal,
sem envio de ordens. Launcher oficial recarregou painel, health local OK e publico
HTTP 200; novo ciclo segue WEEKLY_WINDOW_CLOSED. Nenhum fechamento manual.
Tela autenticada nao inspecionada; schema do grafico validado em teste.
Proximo acompanhamento: observar ciclo automatico apos domingo 18:05 BRT sem
forcar entradas; criterio exploratorio nao comprova rentabilidade.

## 2026-09-18 - Historico completo de canais e resultados restaurado

Usuario rejeitou o recorte recente. Vista de canais agora inicia com todo o periodo selecionado, todos os canais e todos os pontos; tabela das tres ultimas operacoes permanece apenas como detalhe. Remocao das faixas/pivos sobrepostos preservada. Novo estado do controle evita herdar opcao antiga de recorte. 20 testes passaram. Nenhuma alteracao de calculo ou execucao.

## 2026-09-18 - Limpeza visual dos canais

Pedido do usuario: reduzir poluicao do estudo. Padrao mostra canal atual e anterior (anterior com menor opacidade), ultimas duas janelas de resultados e tres pontos recentes destacados. Removidas sobreposicoes de pivos/faixas estruturais apenas nesta vista; historico completo continua opcional. Calculo causal, confirmacoes e operacao do robo inalterados. 85 testes passaram, incluindo limites de linhas e schema Vega-Lite. Previa com dados do M7 inspecionada.

## 2026-09-18 - Canais paralelos descritivos no grafico M23/M7

Sobreposicao visual habilitada por padrao apenas no historico M23 fonte M7; opcional nos demais graficos. Janelas 8/12/18 e confirmacao 2/3, padrao 12/3. Canais robustos paralelos congelados ate rompimento confirmado, com tabela dos tres ultimos encerramentos e respectivas bordas anteriores. Modulo descritivo sem conexao com execucao, sem mudar modos, fontes, lotes, contas ou agenda. Validacao: 84 testes passaram, incluindo prefixos causais, paralelismo, terceira confirmacao, tabela e schema Vega-Lite. Painel recarregado pelo launcher oficial, health local/publico OK; ciclo 2026-09-18T23:29:47Z permanece WEEKLY_WINDOW_CLOSED. Validacao automatizada do grafico concluida; sessao autenticada do navegador nao inspecionada.

## 2026-09-18 - Restauracao das fontes historicas M29

Usuario autorizou restaurar fontes dos dias 15/16: M1, M2, M5, M7, M8, M10, M18 e M20. Whitelist, avaliacao, copia M29 para M23 e painel restaurados. M21/M22 continuam excluidos; somente M7 alterna NORMAL/ESPELHADO e mantem sincronizacao e duas regras simetricas confirmadas. Demais fontes normais com contratos e filtros existentes, sem canal financeiro novo. Selecao operacional somente M23 preservada; envio proprio M29 e Real nao ativados. Agenda semanal preservada. Validacao: 305 testes e 16 subtestes passaram; nenhuma ordem manual ou fechamento forcado. Painel recarregado pelo launcher oficial, novo PID 25904; health local e publico OK. Agenda permanece WEEKLY_WINDOW_CLOSED, retorno domingo 18:05 BRT; selecao salva inalterada.

## 2026-09-17 - Duas regras simetricas M7 confirmadas

Usuario confirmou: no ouro, NORMAL somente por GGGG ou GPGPGG; ESPELHADO por PPPP ou PGPGPP. Removidas transicoes PGPGGG e GPGPPP. Referencia continua nos encerramentos liquidos M23/M7; sincronizacao, lotes, selecoes e posicoes preservados. Validacao: 132 testes passaram, incluindo rejeicao das sequencias removidas e isolamento dos resultados M29. Painel recarregado pelo launcher oficial; health local/publico OK e novo ciclo online em 2026-09-18T01:02:27Z, aguardando plano. Estado observado permanece ESPELHADO. Nenhuma ordem manual ou fechamento forcado.

## 2026-09-17 - Ampliacao cancelada: somente M7 normal e espelhado

Por nova solicitacao explicita do usuario, a ampliacao para M1/M2/M8/M10/M18/M20 foi retirada. Restaurados whitelist M7, fluxo anterior de execucao, volume por modo e detector M7. Sincronizacao existente M23/M29 preservada, assim como fontes proprias M23, historico e selecao salva (somente M23). Removidos modulo e testes exclusivos do canal financeiro. Rotulos de origem e modo solicitados separadamente foram mantidos. Nao foram enviadas ordens nem fechadas posicoes. Validacao de regressao em andamento. Registros abaixo descrevem a implementacao cancelada, nao a configuracao efetiva.

## 2026-09-17 - Espelhos financeiros condicionais em implementacao (cancelado)

Resultado posterior da bateria ampliada: 327 testes e 16 subtestes passaram. `git diff --check` sem erros. Ainda nao houve commit, push ou recarga desta ampliacao; destino das ordens e acompanhamento de preenchimento de pendencias continuam pendentes.

Usuario autorizou M1, M2, M8, M10, M18 e M20: curva liquida de cada fonte dentro do M23, canal descendente confirmado, espelho apos ordem original executada, volume dobrado e RR 1:1. M7 permanece com sua regra existente. Codigo novo usa pivos causais, sensibilidade fixa 1.0 e historico broker disponivel desde julho/2026; recortes visuais nao alteram o gate. Rompimento superior, canal ausente, conta divergente, historico indisponivel ou dupla ocupada bloqueiam a nova perna. Provider revalida a curva e o original imediatamente antes do envio. M23 normal nao depende do sucesso do espelho.

NAO CARREGADO: selecao salva contem apenas M23; destino das novas pernas (proprias M29 ou copias dentro do M23) foi perguntado ao usuario antes de ativar, para nao ligar involuntariamente ordens proprias M7. Implementacao atual trata confirmacoes imediatas de mercado; preenchimentos posteriores de pendencias ainda precisam de acompanhamento antes da conclusao. Primeira bateria: 137 testes passaram; validacao ampliada em andamento. Nenhuma ordem ou encerramento forÃ§ado nesta implementacao.

## 2026-09-17 - M29 restrito a fonte M7

Novas entradas M29 aceitam somente M7, nos modos NORMAL e ESPELHADO. A lista de avaliacao e a whitelist compartilhada pelos preflights de mercado/pendentes foram restringidas. A copia de sinais M29 para M23 tambem recusa origens diferentes de M7; fontes proprias M23 permanecem inalteradas. Historico legado, posicoes existentes, regras de modo, lotes e sincronizacao foram preservados. Painel informa apenas M7.

Validacao: 129 testes passaram em integracao M29, cesta, sequencia M7, copia M23, retry, sincronizacao, identidade de saida e rotulo de modo. Nenhuma ordem foi enviada pelos testes. Proximo controle: observar o primeiro ciclo apos carregar o aplicativo; nao forcar entradas nem encerramentos.

## 2026-09-15 - Sincronizacao da dupla dentro do M23

M7 original e copia M29/M7 no M23 exigem ambos planos e ambas posicoes anteriores encerradas. Original precisa ser aceito antes da tentativa da copia no mesmo ciclo. Controles separados do envio proprio M29. Ordens enviadas sequencialmente; rejeicao da corretora pode deixar somente uma perna, sem prometer atomicidade.

## 2026-09-15 - Duas sequencias realizadas no titulo M23

M7 original separado do M7 originado no M29 e executado no M23. Ate sete fechamentos por grupo, conciliados por conta, origem, volume e custos. Nao usa simulacao nem resultado proprio M29 no grupo de copias. Leitura apenas.

## 2026-09-15 - Separacao setup M29 e envio proprio

Autorizado: com M23 habilitado, gerar o setup M29 mesmo com envio proprio M29 desmarcado. Copia M23 fonte M29 agora depende do plano validado e dos gates do M23, nao de uma ordem propria M29. Desmarcar ambos impede ambas as rotas. Modo continua no M23 S7; lotes 0.2 espelhado e 0.1 normal.

## 2026-09-15 - M23 incorpora sinal confirmado do M29

Autorizacao explicita: manter operacao propria M29 e acrescentar copia no M23. Copia somente de ordens M29 aceitas no ciclo, ouro, com origem S29 (nao S7), direcao/SL/TP preservados e lote 0.2 espelhado / 0.1 normal. Cesta M23 e gates normais continuam. Sem alimentacao circular: sequencia continua lendo exclusivamente M23 S7.

## 2026-09-15 - M29 somente ouro e lote por modo

Usuario autorizou novas entradas M29 somente XAUUSD. M7 espelhado usa 0.2; normal e demais fontes usam 0.1. Plano bloqueia demais ativos e provider valida ativo/lote antes do envio. Nao fecha posicoes existentes.

## 2026-09-15 - M29 referencia continua no M23

Autorizado pelo usuario: modo do M7 no M29 agora recalculado pelos encerramentos do M7 no M23 por ativo/conta. Alternancia de quatro seguida PP espelha; seguida GG normaliza. Resultados proprios M29 nao mudam o modo. Historico inicial preservado para exibicao, posicoes abertas intactas.

## 2026-09-14 - Entrada teorica M23 visivel

Secao M23 antes do M29 na aba MT5, com snapshot da avaliacao por fonte/ativo e sete resultados encerrados do M7 por ativo no titulo. Modo Normal explicito. Somente observabilidade, sem mudar aprovacao/envio. Sintaxe dos dois arquivos validada.

## 2026-09-14 - Modo por ativo no titulo M29

Titulo da entrada teorica MT5 acrescenta Normal/Espelhado apos a sequencia G/P de cada ativo, lendo o estado salvo da conta. Ausencia de modo e explicita. Alteracao somente de exibicao; sintaxe validada.

## 2026-09-14 - Leitura do titulo M29 corrigida

Servico UI desarmado nao expoe leitura externa. Consulta usa leitor MT5 sem armar execucao; validada com provedor desabilitado no ambiente real do painel, retornando sete resultados por ativo.

## 2026-09-14 - Sequencia M7 no titulo M29

Titulo MT5 mostra sete resultados por ativo: seed inicial congelado M23 e encerramentos proprios M29. Leitura conciliada por conta, cache 30s, sem modificar estado de espelhamento. G/P/E e ordem cronologica explicados.

## 2026-09-14 - Rotulo de modo M29/M7

Modelo/envio identifica M29 Normal ou Espelhado pelo modo registrado no plano de entrada, sem consultar o estado atual. Sem evidencia usa Modo nao registrado. Demais fontes preservadas.

## 2026-09-13 - Identidade M29 na saida teorica

Reconhecida variante M29_SOURCE antes do fallback M1. Modelo/envio/gestao preservam identidade M29; M1 permanece origem do setup. Sem alteracao de ordem, SL ou TP.

## 2026-09-13 - Entradas teoricas M29/M28 e relatorio M29

Secoes M29 e M28 adicionadas imediatamente apos M27 na aba MT5. M29 exibe ultima avaliacao real da rota em cache, incluindo bloqueios, modo e horario; nao reexecuta sinal na tela. M28 reutiliza reconhecimento ao vivo existente. Grafico individual M29 ja presente; corrigido filtro do grafico principal para reconhecer M29 sem agregar outros modelos. Testes M29/ciclo: 26 passaram.

## 2026-09-13 - Correcao da selecao M29 no ciclo automatico

O carregamento persistido do ciclo automatico agora inclui M29 junto ao M23. Antes descartava M29 mesmo selecionado; sincronizacao da interface ja o incluia. Preservadas selecoes, fontes, regras M7/espelhamento, risco e contas. Regressao isolada reproduziu falha anterior e validou M23+M29, M29 sozinho e M23 sozinho (4 testes). Nenhuma ordem de teste enviada.

## 2026-09-13 - Retirada da excecao BTCUSD

Por solicitacao do usuario, todos os ativos voltam a mesma janela:
domingo 18:05 ate sexta 17:30 BRT, incluindo BTCUSD. Removidos ciclo e
roteamento BTC_ONLY da Demo e Real; fechamento semanal nao exclui Bitcoin.
Contas, modelos e stops preservados. 16 testes de agenda e transporte passaram.
O painel estava sem processo; foi restaurado pelo launcher oficial e health
local/publico responderam OK. Sem envio de ordem de teste.

## 2026-09-12 - Agenda semanal com excecao BTCUSD

BTCUSD permanece elegivel no fim de semana nas contas ja autorizadas.
Outros ativos encerram sexta 17:30 BRT e retomam domingo 18:05 BRT.
Fechamento agendado exclui BTCUSD e cancela pendencias nao BTC do proprio robo.
Entrada revalidada por ativo no provider; saidas e SL/TP continuam permitidos.
Selecao de modelos, lotes e autorizacao Real preservadas. Usuario autorizou
concluir e ativar a excecao apos o bloqueio inicial da revisao de seguranca.
168 testes passaram com MT5 simulado; testes de agenda usam limites reais
de sexta/domingo e regressao geral isola o relogio via agenda desativada apenas
no processo de testes. Implantado pelo launcher oficial, health local/publico OK.
Painel confirmou monitoramento ativo; estado online BTCUSD e agenda BTC_ONLY.
Selecao M23/M28/M29 preservada por hash. Real permanece desautorizada.
Primeiro ciclo teve falha transitoria na sonda de posicoes; recuperou sem
fallback nem retirada de protecoes. Verificacao 20:16 BRT: online BTCUSD,
AGUARDANDO_PLANO / SEM_GATILHO_VALIDO. Agenda BTC_ONLY, nenhuma posicao
ou pendencia nao BTC restante. Nao foi forcada ordem para testar.

## 2026-09-12 - M29 independente, publicado e desmarcado

M29 recebe diretamente M1/M2/M5/M7/M8/M10/M18/M20, sem depender
do envio M23. Identidade, comentarios, deduplicacao, cesta e sequencia proprios.
M7 alterna normal/espelhado por ativo e conta: quatro resultados alternados
seguidos de duas perdas espelham; nova alternancia seguida de dois ganhos
normaliza. Bootstrap M23/fonte M7 somente na inicializacao; depois resultados
liquidos encerrados M29. SL original vira TP, stop simetrico e RR geometrico 1:1.
150 testes do recorte passaram. App publicado, health ok e selecao M23/M28
preservada. M29 desmarcado; Real nao autorizada nem ligada nesta entrega.
Ver docs/architecture/OPERATIONAL_MODEL_29_ACCUMULATOR.md. Proximo passo:
conferencia autenticada do painel e observacao controlada, sem assumir melhora
financeira comprovada e sem habilitar o M29 automaticamente.

## 2026-09-11 - M28 original com sincronizacao de candles

Usuario determinou preservar o setup original minerado e retirar o filtro contextual das 66 operacoes. Overlay realizado desativado para todos os registros, sem reaprender, alterar contratos minerados ou substituir por whitelist. Sincronizacao de dados mantida por solicitacao: leitura MT5 confirmada em ate 60s, sem cache somente restaurado, registro aquecido com horario/OHLC iguais a ultima M5 fechada. Rechecagem antes do executor impede plano envelhecido ou contexto/ocorrencia substituidos. Fontes M23 e suas regras permanecem preservadas. Ver docs/research/M28_ORIGINAL_CONTEXT_SYNC_2026-09-11.md.

## 2026-09-11 - Bloco separado de filtros adicionais M23

Usuario autorizou bloquear novas entradas nos tres contextos exatos de compra M23 originada no M7 no ouro. Catalogo independente em config/m23_additional_filters.json, modo BLOCK explicito, sem reaprender ou sobrescrever o filtro contextual original. Correspondencia exige contexto VALID e todos os sete campos iguais. Bloco de consulta apos Replay dos Sinais M23. Evidencias financeiras ficam apenas no runtime local, fora do Git. Ver docs/research/M23_ADDITIONAL_FILTERS_2026-09-11.md.

## 2026-09-11 - Sincronizacao do contexto M23

Correcao autorizada: contexto independente de contratos M28, candle fechado alinhado ao sinal, 200 fechadas deterministicas e leitura MT5 recente. Contexto ausente/invalido aguarda dados; NO_EVIDENCE com contexto valido preserva entrada. Regras congeladas e posicoes abertas preservadas. Identificadores de regra/contexto e fotografia auditavel separados. Ver docs/research/M23_CONTEXT_SYNC_2026-09-11.md. Replay financeiro integral nao certificado.


## 2026-09-10 - Reversao completa da trava nova de repeticao

A pedido do usuario, removida a chamada da trava nova do executor. M7 direto e M23 fonte M7 voltam ao comportamento anterior a essa trava. Filtro contextual anterior e atualizacao do relatorio preservados.

## 2026-09-10 - Reversao da trava de repeticao no M23

A pedido do usuario, retirada a rota M23 fonte M7 da trava de repeticao. M23 retorna ao comportamento anterior a essa trava; filtro contextual original preservado. M7 direto e atualizacao do relatorio mantidos. 11 testes focados aprovados para a reversao.

## 2026-09-10 - Protecao de repeticao M7 XAU e atualizacao de relatorios

Autorizado pelo usuario: M7 direto e M23 fonte M7 em XAUUSD bloqueiam repeticao na mesma direcao ate 60s da saida completa, sem novo M5 fechado. Rotas separadas por comentario/magic; falha de leitura suspende entrada abrangida. Demais fontes, BTC e saidas preservados. Relatorio mantem intervalo de 30s, independente da janela de entrada. Estudo retrospectivo nao equivale a replay de carteira. 11 testes focados aprovados antes da instalacao.

## 2026-09-08 - M28 contextual substitui lista de dois padroes

Metodo de contexto e evidencia do M23 aplicado ao M28: 66 contextos reconstruidos de candles atuais, 630 regras sem evidencia minima e zero bloqueios. Retirada a lista exclusiva BTCUSD/USDJPY. Sem evidencia preserva entrada; recalculo sob demanda. M23, lotes e saidas preservados. 37 testes aprovados. Ver docs/research/M28_CONTEXTUAL_FILTER_2026-09-08.md.


## 2026-09-08 - Filtro M28 por resultado executado Demo

Filtro de novas entradas implementado com lista de dois padroes versionados positivos nos dois recortes observados. Evidencia exploratoria pequena, sem promessa de lucro. M23 e gestao de posicoes preservados. 33 testes aprovados no codigo instalado; painel recarregado e health OK. Verificado em 2026-09-08T00:28:14.194137-03:00. Ver docs/research/M28_REALIZED_ENTRY_FILTER_2026-09-07.md.

# Execution Log

## 2026-09-06 - Indicadores Demo/Real e identidade no restart

- Separados estados por conta e identidade da fonte da analise no painel.
- Removida afirmacao global de impossibilidade de Real, incompativel com o
  controle adicional. Autorizacao Real nao foi alterada.
- Heartbeat antigo nao aparece como conexao/permissoes atuais; validade 90s,
  horarios BRT e estado desconhecido explicito. Renderizacao somente leitura.
- Causa da divergencia confirmada no processo: guardiao reiniciava Demo com
  MT5_PATH do terminal Real, sem login/servidor Demo fixados. Caminho corrigido.
- 29 testes focados aprovados, incluindo controles, isolamento, estado antigo,
  identidade divergente, permissoes e escape HTML; sintaxe Python/PowerShell OK.
- Nenhuma regra de setup, lote, filtro, SL/TP ou autorizacao modificada.

## 2026-09-05 - Documentacao da evolucao desde terca-feira

- Registrado marco fixo 01/09/2026 00:00 BRT, com dados Demo ate 04/09.
- Conferencia read-only: 1318 deals, 659 posicoes reconciliadas com log local;
  recorte de 295 encerramentos, dos quais 289 entradas posteriores ao marco.
- Resultado liquido principal +USD 1529.31; secundario +USD 2415.86;
  seis posicoes herdadas explicam +USD 886.55 de diferenca.
- Documento e JSON preservam metricas, fontes/hashes, curvas realizadas,
  contribuicoes por modelo/ativo, episodios de queda e limitacoes da amostra.
- Propostos checkpoints de 4/8/12 semanas e 6 meses. Sem garantia de
  consistencia pelo calendario e sem tratar copias de sinais como independentes.
- Nenhuma estrategia, configuracao, ordem, runtime ou agenda alterada;
  documentacao nao inicia coleta automatica. Nao reiniciado o painel.

## 2026-09-04 - Execucao Demo e Real independente

- Complemento de agenda: fechamento semanal Real restrito ao magic do robo;
  operacoes manuais excluidas. 43 testes de servicos/controle/isolamento
  aprovados apos essa verificacao. Processo Real recarregado desabilitado.

- Adicionado processo Real separado com mesmo motor de estrategia, snapshots
  operacionais separados e mutex do sistema operacional por conta.
- Demo principal no launcher, identidade 61551556 e terminal portable fixados.
- Checkbox Real funcional e persistido sem tocar no estado da Demo; desmarcar
  bloqueia novos envios de entrada e preserva gestao de posicoes autorizadas.
- Painel reiniciado oficialmente e DOM conferido: sem radio Demo/Real,
  checkbox adicional disponivel, desmarcado, status/permissoes Real visiveis.
- Leitura confirmou ambas as contas corretas. Demo Algotrading ligado,
  Real desligado e saldo Real informado pelo terminal 0.0.
- 124 testes/16 subtestes e 4 cenarios PowerShell aprovados. Segundo processo
  Real encerrou pelo lock; somente um loop permaneceu. Nenhuma ordem Real enviada.
- Regressao do painel 191 testes aprovados; suite de servicos/M28/controles
  70 aprovados apos adequar fake legado a identidade explicita de conta.

## 2026-09-04 - Painel recarregado e conferido

- Reiniciado somente o processo Streamlit da porta 8532, pelo inicializador
  oficial. Health respondeu ok; navegador confirmou ausencia do seletor antigo.
- Controle adicional Real aparece indisponivel, com motivo explicito.
- Mantido estado anterior Real desabilitado, agenda suspensa e robo desarmado.
  A Demo nao esta operando nesta sessao. Execucao simultanea segue pendente.
- Checagens Algotrading do transporte tambem carregadas neste reinicio.

## 2026-09-04 - Remocao do seletor exclusivo Demo/Real

- Retirado o radio e o handler que trocava a conta, desarmava o robo e
  suspendia a agenda. Renderizacao nao modifica autorizacoes ou estado Demo.
- Unico controle adicional Real fica explicitamente indisponivel enquanto
  faltarem os workers isolados. Pedido de simultaneidade ainda incompleto.
- 7 testes e 14 subtestes aprovados; sem acesso ao terminal nos testes.
- Mudanca ainda nao carregada pelo processo do painel (requer reinicio).

## 2026-09-04 - Permissoes Algotrading no transporte MT5

- Todo envio revalida conexao, Algotrading, API Python e permissoes de conta
  antes e depois de order_check. Metadado ausente bloqueia a chamada.
- Falhas de transporte incluem os status na mensagem mostrada pelo robo;
  logs de entrada e gestao registram snapshot de permissoes na falha.
- Testes isolados: 101 testes e 16 subtestes aprovados; inclui Demo/Real,
  permissao revogada durante preflight e todas as acoes de transporte.
- Nenhuma ordem enviada ao terminal nem permissao habilitada nos testes.
- Reinicio do processo do painel necessario para carregar o modulo alterado.

## 2026-09-04 - Atalho principal abre ambos os MT5

- Inicializador principal agora verifica Real e Demo pelo caminho exato.
- Abre somente a instancia ausente, com /portable na Demo e janelas visiveis.
- Testes PowerShell: nenhum aberto, somente Real, somente Demo e ambos abertos;
  quatro cenarios aprovados sem iniciar processos reais durante os testes.
- Nao alterado o destino do atalho principal, contas ou autorizacao de envio.

## 2026-09-04 - Segunda instancia MT5

- MT5 Demo portable instalado em LocalAppData/TraderIANovo/MT5-Demo usando
  binarios locais com assinatura MetaQuotes valida; original preservado.
- Dois atalhos identificados Real/Demo; dois processos confirmados abertos.
- Sonda read-only confirmou conta Real 51517136; Demo retornou IPC timeout.
- Nenhuma senha/cadastro de contas copiado; login Demo depende do usuario.
- MT5_PATH explicito agora impede fallback para executavel errado, e o
  transporte verifica o diretorio do terminal conectado.
- Envio simultaneo continua pendente; seletor atual continua exclusivo.

## 2026-09-04 - Executor MT5 Real e Demo

- Adicionado seletor Demo/Real dentro do bloco Robo MT5 da aba MT5 Forex.
- Aplicacao de conta exige consentimento Real, desarma e revoga executores
  anteriores. Interface testada isoladamente, sem chamar transporte MT5.
- Validacao da interface: 191 testes/44 subtestes de runtime e 94 testes/2
  subtestes de controles/provider aprovados. Painel recarregado com Real
  desabilitado e agenda automatica suspensa, sem confirmar nem armar Real.

- Adicionada selecao explicita de modo, login e servidor Real.
- Mesmo fluxo de setups, lotes, SL/TP e duplicidade para os dois modos.
- Falhas de conta, book e order_check bloqueiam o transporte.
- Removido limite diario implicito de 500; padrao agora 0, sem limite extra.
- Novos testes com MT5 fake verificam paridade de requests e conta divergente.
- Ambiente operacional nao foi ativado em Real nem reiniciado.
- Validacao: 423 testes e 48 subtestes passaram no conjunto provider,
  servico, M28 e runtime do painel. Rechecagem final do provider e novos
  cenarios: 91 testes e 2 subtestes passaram. py_compile e diff --check OK.

## 2026-08-27 - Modelo 28 Pattern Miner Operational Shadow

- criada ponte manual entre ranking do Replay e `OperationalPatternSpec`;
- especificacoes sao versionadas, persistidas atomicamente e iniciam como
  `OPERATIONAL_CANDIDATE`;
- M28 reutiliza os mesmos indicadores e detectores causais no live;
- `LivePatternTracker` acompanha multiplas maquinas de estado e gera somente
  `SignalCandidate` hipotetico;
- entrada, stop e target Shadow sao derivados das metricas First Passage;
- M28 permanece fora do provider, do robo e do Position Manager, com volume zero
  e envio de ordens bloqueado por contrato.

## 2026-08-27 - Aposentadoria operacional dos modelos 24 e 25

- removidos M24 e M25 do seletor, ciclo operacional e graficos ativos;
- selecoes persistidas antigas sao sanitizadas e nao reativam esses modelos;
- provider e politica de dominio classificam ambos como aposentados e bloqueiam
  novas ordens;
- identificacao e contratos foram preservados somente para historico e rollback;
- M23, M26 e M27 nao tiveram seus contratos operacionais alterados.

## 2026-08-27 - Modelo 27 espelho independente do M26

- criado o M27 em `XAUUSD/M5`, sem alterar o M26;
- cada BUY/SELL e tipo de ordem do M26 e invertido preservando o preco-gatilho;
- `TP_M27` usa o `SL_M26` e o novo SL e simetrico para RR `1:1`;
- lote fixo `0,03` para continuidade, lateralizacao e exaustao;
- selecao, comentarios MT5, provider Demo, auditoria visual e testes foram
  integrados; conta Real permanece bloqueada.

## 2026-08-26 - Lateralizacao M26 arma na segunda vela contraria

- removida a exigencia de uma terceira vela de retomada para criar a ordem;
- BUY lateral usa duas ou mais vermelhas, `50 < RSI14 <= 70`, `BUY_STOP` na
  maxima da ultima vermelha, SL `0,01` abaixo do fundo criado e TP no topo
  estrutural anterior;
- SELL lateral usa duas ou mais verdes, `30 <= RSI14 < 50`, `SELL_STOP` na
  minima da ultima verde, SL `0,01` acima do topo criado e TP no fundo
  estrutural anterior;
- sequencias maiores continuam reposicionando somente a pendencia da rota
  lateral, sem duplicar `modelo + tipo`;
- contrato promovido para `M26_CANDLE_SEQUENCE_V22_20260826` e validado por
  138 testes automatizados.

## 2026-08-26 - Alerta SELL de exaustao M26 deixa de ser bloqueado por BUY antigo

- identificado alerta BUY persistente como causa do sinal SELL perdido;
- RSI14 chegou a `74,49` no XAUUSD/M5 e duas velas vermelhas ocorreram depois,
  mas a trava mutua anterior nao permitiu armar a venda;
- o extremo oposto mais recente agora substitui o alerta obsoleto;
- a migracao para `M26_CANDLE_SEQUENCE_V18_20260826` reconcilia a janela de
  candles fechados e preserva o alerta ate aceite real do MT5;
- colecoes NumPy do `copy_rates_from_pos()` agora atravessam a avaliacao M26
  sem erro de valor booleano ambiguo;
- nenhuma ordem retroativa foi enviada e as demais rotas M26 foram mantidas.

## 2026-08-26 - SL lateral do M26 usa o topo/fundo real do padrao

- SELL lateral continua armando na minima da vermelha confirmadora, mas o SL
  passa a ficar `0,01` acima da maior maxima entre as duas verdes e a vermelha.
- BUY aplica o espelho: entrada na maxima da verde confirmadora e SL `0,01`
  abaixo da menor minima entre as duas vermelhas e a verde.
- Entrada, TP, RSI, continuidade e exaustao permanecem inalterados.
- Contrato promovido para `M26_CANDLE_SEQUENCE_V17_20260826`.

## 2026-08-26 - M23 tipa entradas e bloqueia duplicidade pela chave correta

- A coluna `Tipo entrada` deixou de mostrar `COPIADA` e agora exibe o tipo real
  herdado da fonte, como `PRINCIPAL`, `REENTRADA`, `CONTINUACAO`,
  `LATERALIZACAO`, `EXAUSTAO` ou o setup operacional correspondente.
- O Trade Plan M23 passou a persistir fonte, Alpha, setup e tipo da entrada.
- Posicoes e pendencias sao unicas por `modelo-fonte + tipo de entrada`.
  Tipos diferentes do mesmo modelo podem coexistir; o mesmo tipo nao pode ser
  repetido simultaneamente.
- Novas ordens M23 carregam no comentario MT5 o modelo-fonte e um token estavel
  do tipo. Tickets legados sao reconciliados pelo log de execucao e, quando
  ambiguos, falham fechados.
- Testes cobrem posicao, pendencia, reposicionamento, compatibilidade legada e
  exibicao do tipo real no Dashboard.

## 2026-08-25 - Continuidade M26 executada diretamente a mercado

- O fechamento confirmador do padrao `2+1+1` agora gera ordem `MARKET`.
- SELL preserva o SL `0,01` acima do microtopo anterior; BUY usa o espelho,
  `0,01` abaixo do microfundo anterior.
- A lateralizacao permanece independente, com ordens Limit e SL estrutural.

## 2026-08-25 - M26 separa entrada Limit do stop estrutural

- BUY LIMIT da lateralizacao passa a usar a maxima da vela vermelha que formou
  o fundo; o SL permanece `0,01` abaixo da minima estrutural.
- SELL LIMIT usa a minima da vela verde que formou o topo; o SL permanece
  `0,01` acima da maxima estrutural.
- Continuidade e lateralizacao continuam independentes e simultaneas.

## 2026-08-25 - M26 permite continuidade e lateralizacao simultaneas

- O avaliador M26 passou a publicar as duas rotas prontas no mesmo snapshot.
- O ciclo materializa um Trade Plan por rota, inclusive quando M23 copia M26.
- Comentarios MT5 usam `CONT` e `LAT`; substituicao, duplicidade e limite de
  posicao passaram a atuar por rota, sem uma cancelar ou bloquear a outra.
- Continua valendo o maximo de uma pendencia/posicao por rota e por simbolo.

## 2026-08-25 - M26 refeito por continuidade e lateralizacao M5

- O M26 opera `XAUUSD/M5` com janela deslizante de 200 candles fechados.
- SMA20, SMA50 e RSI14 foram removidos do contrato operacional do modelo.
- Continuidade usa sequencia `2+1+1`, ordem Stop, lote `0,01`, SL protetivo e
  Full Exit apos dois candles contrarios.
- Lateralizacao nao decide uma nova saida: tres marcacoes alternadas de topo e
  fundo `2+2` apenas escolhem a ordem Limit e os alvos estruturais ja definidos.
- A rota lateral usa lote `0,02`; as duas rotas podem coexistir.
- Entrada Teorica, Trade Plan, executor Demo, provider MT5, Position Manager,
  Relatorio e testes foram atualizados para o mesmo contrato.
- Corrigido o gate legado do M23 que aceitava somente fontes numeradas ate M22;
  o acumulador agora reconhece explicitamente a fonte M26 selecionada.
- A continuidade M26 passa a executar a mercado quando o candle de confirmacao
  ja atravessou o gatilho Stop; isso evita rejeicao de pendencia atras do preco.
- A persistencia da cesta M23 agora repete a troca atomica e usa gravacao direta
  como fallback quando o OneDrive bloqueia temporariamente o arquivo de estado;
  uma falha de sincronizacao nao interrompe mais o ciclo operacional.

## 2026-08-25 - M26 migrado de M5 para M1

- O contrato Smart Money do M26 passou a operar exclusivamente `XAUUSD/M1`.
- A janela permanece deslizante com 200 candles fechados mais o candle atual,
  que nao participa da decisao.
- O ciclo solicita e reutiliza o snapshot compartilhado M1; o M26 deixou de
  consumir ou ser aquecido pelo cache XAUUSD/M5.
- Entrada, SL estrutural, TP RR2 e lote Demo `0,01` foram preservados.
- O provider bloqueia qualquer ordem M26 fora de `XAUUSD/M1`.
- Contrato promovido para `M26_SMART_MONEY_V3_20260825`, fingerprint
  `4df7d17616d6a82e`.

## 2026-08-24 - Fontes internas do M23 reduzidas

- O M23 passa a receber novas entradas somente de M1, M2, M5, M7, M8, M10,
  M18 e M20.
- M16, M17, M19, M21 e M22 permanecem operacionais como modelos independentes,
  mas deixam de gerar copias dentro da cesta M23.
- Posicoes M23 abertas anteriormente continuam sob seus contratos gravados e
  nao sao alteradas ou encerradas por esta mudanca.

## 2026-08-20 - M25 restaurado como passagem direta das fontes

- Removida a leitura de distancia criada no proprio M25, inclusive da tabela.
- O M25 recebe a decisao executavel, entrada, ordem, SL e TP diretamente de M8,
  M10 e M18-M22, sem acrescentar filtro de entrada.
- Os criterios internos continuam sendo responsabilidade de cada modelo-fonte.
- Contrato promovido para `M25_XAU_SOURCES_V6_20260820`.

## 2026-08-20 - Remocao do filtro de distancia do M25

- A distÃ¢ncia SMA20/SMA50 normalizada pelo ATR14 permanece visÃ­vel na Entrada
  TeÃ³rica, mas deixou de bloquear entrada inicial e reentrada.
- O M25 voltou a preservar integralmente a decisÃ£o executÃ¡vel das sete fontes.
- Lotes `INITIAL` e `REENTRY` permanecem padronizados em `0,10`.
- Contrato promovido para `M25_XAU_SOURCES_V5_20260820`.

## 2026-08-20 - M25 com lote unico de 0,10

- Padronizadas todas as novas entradas M25 em `0,10` lote.
- A entrada inicial deixou de usar `0,20`; a reentrada permaneceu em `0,10`.
- PosiÃ§Ãµes abertas anteriormente nÃ£o tÃªm o volume alterado.
- Contrato promovido para `M25_XAU_SOURCES_V4_20260820`.

## 2026-08-20 - M25 com faixa operacional de distancia SMA20/SMA50

- novas entradas `INITIAL` e `REENTRY` do M25 exigem
  `0,25 <= abs(SMA20-SMA50)/ATR14 <= 0,50`;
- o calculo usa somente o ultimo M5 fechado da janela compartilhada de 200
  velas e fica em cache para as sete fontes do mesmo ciclo;
- fora da faixa, o M25 nao publica nem renova a ordem; a pendencia anterior
  expira pela validade do candle corrente;
- posicoes abertas, SL, TP, Full Exit de `+US$1.000` e modelos-fonte diretos
  permanecem inalterados.

## 2026-08-19 - M25 envia todas as fontes prontas no mesmo snapshot

- causa confirmada: o roteador encerrava a passagem com `return` logo apos o
  primeiro aceite M25, deixando as demais fontes para o ciclo seguinte;
- efeito observado: durante a espera, o preco podia atravessar o gatilho Stop e
  as fontes seguintes eram rejeitadas como ordem pendente ja rompida;
- o M25 agora percorre M8, M10 e M18-M22 no mesmo lote ja calculado, mantendo
  envios independentes, sequenciais e sem converter ordem Stop em mercado;
- deduplicacao, identidade da fonte, SL/TP herdados e defesa financeira da
  cesta permanecem inalterados;
- validacao: 8 testes M25 e 123 testes de execucao Demo/MT5, mais 2 subtestes,
  aprovados sem conexao nem envio real ao MT5.

## 2026-08-19 - M24 SL da INITIAL no M5 fechado anterior

- contrato promovido para `M24_SETUP_V5_20260819`;
- o cruzamento novo do preco com a SMA20 permanece integralmente como gatilho
  da `INITIAL`, junto do cruzamento RSI14/50 e do filtro de distancia;
- o SL deixou de usar o candle historico onde ocorreu o cruzamento e passou a
  usar o M5 fechado imediatamente anterior a entrada a mercado;
- BUY usa a minima desse candle menos `0,01`; SELL usa a maxima mais `0,01`;
- TP inicial, trailing SMA20, reentrada, continuacao, volumes e saidas nao
  foram alterados;
- validacao focada: 51 testes aprovados; conjunto ampliado M24/Position
  Manager/Robo Demo: 125 testes e 4 subtestes aprovados;
- gate critico: 203 testes aprovados; auditoria arquitetural: `OK`;
- nenhuma validacao conectou ou enviou ordem ao MT5.

## 2026-08-19 - M24 TP fixo na INITIAL e CONTINUATION

- contrato promovido para `M24_SETUP_V4_20260819`;
- `INITIAL` recebe TP a `0,25` do preco executavel da ordem a mercado;
- `CONTINUATION` recebe TP a `0,13`, nivel executavel mais proximo da metade
  de `0,25` para o tick size `0,01` do XAUUSD;
- SL da `CONTINUATION` passa a usar a minima do M5 fechado anterior menos um
  pip no BUY e a maxima mais um pip no SELL;
- reentrada preserva integralmente seu TP e SL estruturais 1+1;
- provider reancora somente os TPs fixos da `INITIAL`/`CONTINUATION` no tick
  executavel e mantem o alvo absoluto da ordem Stop de reentrada;
- ponto de restauracao: tag `restore-traderia-20260819-1705` e pacote local
  `.traderia/restore_points/20260819_170530`;
- validacao ampla: 374 testes e 45 subtestes aprovados; gate critico: 203
  testes aprovados, sem envio MT5.

## 2026-08-19 - M25 restrito a XAUUSD e agregado de sete fontes

- promovido o contrato `M25_XAU_SOURCES_V2_20260819` para operar somente
  XAUUSD/M5;
- fontes fixadas em M8, M10, M18, M19, M20, M21 e M22;
- entrada, candle, ordem, SL e TP passam a ser copiados literalmente do plano
  executavel de cada fonte, sem formula propria do M25;
- comentarios e variantes identificam a fonte (`M25 S8`, `SOURCE_M8`, etc.);
- duplicidade isolada por fonte e papel, com bloqueio global de lado oposto;
- adicionadas barreiras no Robo Demo e provider contra qualquer simbolo que
  nao seja XAUUSD;
- saida tecnica herdada da fonte e Full Exit adicional da cesta em +US$1.000;
- estado V1 deixou de participar do roteamento, mas logs e arquivos antigos
  foram preservados como historico;
- seletor tornou o M25 uma cesta exclusiva, fora de `Todos` e sem mistura
  acidental com M23/M24;
- validacao focada: 378 testes e 45 subtestes aprovados; gate critico: 203
  testes aprovados; auditoria arquitetural: `OK`;
- pendencias anteriores preservadas: `architecture_health` continua marcando
  a UI desacoplada como falha informativa e a analise estatica encontra BOM
  legado em `tests/test_demo_execution_service.py`; `pyflakes` nao esta
  instalado. Nenhuma dessas pendencias nasceu da alteracao M25;
- nenhuma ordem foi aberta, fechada, cancelada ou modificada na validacao.

## 2026-08-19 - M24 CONTINUATION apos TP da REENTRY

- removido o descarte automatico da primeira reentrada apos Full Exit RSI
  70/30; a primeira oportunidade valida do mesmo lado pode ser liberada;
- criado o papel `CONTINUATION`, sempre a mercado e com volume `0,40` lote;
- a entrada so e armada por uma `REENTRY` aceita com TP e falha fechado ate o
  historico read-only do MT5 confirmar o encerramento efetivo por esse TP;
- BUY exige preco acima do alvo anterior e RSI14 maior que 70; SELL aplica a
  regra espelhada abaixo do alvo e RSI14 menor que 30;
- o SL usa um pip alem do micro-pivo 1+1 anterior, sem TP individual;
- BUY faz Full Exit no retorno para RSI abaixo de 70 e SELL no retorno acima
  de 30; inversao SMA20/SMA50 permanece desativada;
- contrato promovido para `M24_SETUP_V3_20260819` e documentos ativos fixados
  ao fingerprint canonico.

## 2026-08-19 - Correcao do gatilho inicial M24 com dois cruzamentos

- a INITIAL volta a exigir novo cruzamento do preco pela SMA20 e novo
  cruzamento do RSI14 pelo nivel 50, ambos na mesma direcao;
- os eventos nao precisam ocorrer simultaneamente: podem estar em candles M5
  diferentes, desde que ambos tenham ocorrido e continuem validos;
- a ordem permanece bloqueada ate a distancia atual
  `abs(SMA20-SMA50)/ATR14` ser maior ou igual a `0,25`;
- micro-pivo inicial continua dispensado; SL, trailing, reentrada, TP e saidas
  nao foram alterados por esta correcao;
- contrato promovido para `M24_SETUP_V2_20260819` com novo fingerprint.

## 2026-08-19 - Contrato canonico M24 e protecao contra drift

- criada fonte unica e imutavel `application/model24_setup_contract.py`, com
  versao e fingerprint SHA-256 compartilhados pelo motor, tela, Trade Plan,
  runtime e documentos ativos;
- eliminados textos antigos da tabela M24: o setup atual nao exige cruzamento
  do RSI nem micro-pivo inicial, usa trailing SMA20 apos dois fechamentos,
  micro-pivo 1+1 no SL/TP da reentrada e RSI50 em `INITIAL` e `REENTRY`;
- documentos datados foram mantidos como historico; criterios, arquitetura,
  status e proxima missao agora declaram o contrato vigente explicitamente;
- corrigida a leitura de horario de registros MT5/numpy: o campo indexado
  `time` prevalece e o `memoryview` exposto por `.data` nunca vira identidade
  persistida do candle;
- estados legados contendo `<memory at 0x...>` sao sanitizados em leitura sem
  desligar a trava conservadora de primeira reentrada, e a migracao e gravada
  imediatamente com versao/fingerprint sem esperar nova operacao;
- testes falham quando constantes, tela, plano ou documentos ativos divergem
  da versao/fingerprint canonica;
- nenhuma ordem MT5 foi aberta, fechada, cancelada ou modificada nesta auditoria.

## 2026-08-19 - M24 inicial simplificada no preco/SMA20

- a entrada inicial M24 exige somente o cruzamento confirmado do preco com a
  SMA20, RSI14 atual do mesmo lado de 50 e distancia absoluta SMA20/SMA50 de no
  minimo `0,25 ATR`;
- removidas da entrada inicial as exigencias de novo cruzamento do RSI14 e de
  micro-pivo 1+1;
- o SL inicial usa um pip alem do extremo do candle que cruzou a SMA20;
- reentrada, SL/TP estrutural, volumes e saidas permaneceram inalterados;
- M25 preserva explicitamente seu contrato anterior.

## 2026-08-19 - M24 reentrada no rompimento sem gate de TP

- mantido o BUY_STOP na maxima e o SELL_STOP na minima do ultimo M5 fechado
  depois do recuo em direcao a SMA20;
- o TP estrutural deixou de ser requisito para publicar a reentrada;
- quando existir microtopo/microfundo lucrativo, seu fechamento continua sendo
  usado como TP; sem alvo valido, a ordem usa TP zero e sai por SL ou Full Exit;
- micro-pivo 1+1 continua obrigatorio para formar o SL da reentrada;
- mantida somente uma reentrada aberta por vez.

## 2026-08-19 - Correcao: TP estrutural obrigatorio na reentrada M24

- revertido o fallback temporario que permitia reentrada M24 com TP zero;
- toda nova reentrada exige fechamento valido de microtopo para BUY ou de
  microfundo para SELL, obrigatoriamente no lado lucrativo da entrada;
- sem esse alvo, o estado permanece
  `M24_REENTRY_AGUARDA_ALVO_ESTRUTURAL_VALIDO` e nenhuma ordem e publicada;
- entrada inicial simplificada, SL, volumes e Full Exit permanecem inalterados.

## 2026-08-18 - M24: TP no microtopo/microfundo mais recente

- O TP da reentrada usa o fechamento do microtopo (BUY) ou microfundo (SELL)
  confirmado 1+1 mais recente.
- O runtime nao recua para uma estrutura antiga quando esse fechamento ainda
  nao e valido em relacao a entrada pendente; nesse caso aguarda novo encaixe.
- A entrada INITIAL permanece unica por lado; repeticoes no mesmo lado sao
  classificadas como REENTRY pelo estado persistente.
- O SL da INITIAL e da REENTRY foi unificado: BUY fica um pip abaixo da minima
  do microfundo 1+1; SELL fica um pip acima da maxima do microtopo 1+1.
- O Position Manager aplica a mesma folga de um pip ao mover o SL e nunca o
  afasta contra a posicao.

## 2026-08-18 - Pip do SL por ativo no M25

- corrigido o SL inicial do M25 para usar um pip real do simbolo, em vez de
  reutilizar `0,01` do XAUUSD em todos os pares;
- Forex nao JPY usa `0,0001`; JPY, XAUUSD e BTCUSD usam `0,01`;
- BUY posiciona o SL um pip abaixo da minima de referencia e SELL um pip acima
  da maxima de referencia, na entrada inicial e na reentrada;
- preservado o TP estrutural no fechamento do topo anterior para BUY e no
  fechamento do fundo anterior para SELL;
- nenhuma ordem ou posicao aberta foi modificada durante a validacao.

## 2026-08-18 - Sincronizacao M25 entre seletor e ciclo de fundo

- Sintoma: M25 aparecia selecionado no painel local/publico, mas os ativos
  permaneciam em `M25_AGUARDA_VALIDACAO_LIVE_M5` apesar de o MT5 entregar 201
  velas M5 para todos os 19 simbolos.
- Causa: `_apply_persisted_operational_model_to_service()` validava a lista
  persistida somente contra as fontes historicas do M23; M25 era descartado
  antes de chegar ao `DashboardService` do ciclo background.
- Correcao: a restauracao de background passou a usar
  `MT5_ACTIVE_SOURCE_MODEL_IDS`, a mesma lista canonica do seletor visual.
- Correcao visual: o ciclo publica as 19 linhas M25 no registro process-local
  compartilhado e a tabela publica consome esse snapshot, sem recalcular em
  uma fachada separada nem realizar nova consulta ao MT5.
- Preservado: setup M24/M25, indicadores, entrada, reentrada, SL, TP, cesta,
  ordens e posicoes existentes.
- Validacao: leitura direta e provider retornaram 201/201 candles para 19/19
  ativos; 4 testes direcionados, 53 testes M5/M24/M25 e o gate critico com 197
  testes aprovados. Nenhuma ordem foi enviada, cancelada, fechada ou modificada.

## 2026-08-18 - Criacao operacional do M25 nos 19 ativos

- criado `MODELO_25_MULTI_ASSET_RSI50_BASKET` como copia independente da
  logica M24 para os 19 ativos canonicos, todos em M5;
- estado de entrada e reentrada e isolado por ativo, com no maximo uma posicao
  `INITIAL` e uma `REENTRY` por simbolo;
- volumes preservados em `0,20` e `0,10`, com tamanho de pip adaptado ao ativo;
- M25 reutiliza o snapshot compartilhado e nao chama Lab pesado no ciclo leve;
- Robo Demo, provider, Position Manager, MT5 Forex, Relatorio e politica de
  modelos reconhecem o novo contrato;
- cesta M25 fecha somente suas posicoes em `+US$1.000` liquidos;
- persistencia M25 recebeu escrita atomica tolerante ao OneDrive;
- testes automatizados nao conectam nem enviam ordem ao MT5.

## 2026-08-17 - M24 principal sem saida por inversao SMA20/50

- removido o Full Exit por inversao SMA20/SMA50 somente das posicoes M24
  classificadas como `PRINCIPAL`/`INITIAL`;
- preservados na principal o SL individual, o Full Exit RSI 70/30 confirmado
  no M5 e o Full Exit coletivo da cesta em +US$1.000 liquidos;
- reentradas M24 continuam fechando por inversao SMA20/50 ou perda do RSI50;
- M8-M22 diretos e demais modelos continuam com seus contratos inalterados;
- testes cobrem BUY e SELL principal, saida RSI preservada e reentrada com
  inversao SMA ainda ativa.

## 2026-08-13 - Sinal M5 volta a gerar ordem pendente e copia M23 independente

- corrigida a expiracao da ordem Stop: o timestamp do ultimo candle fechado e
  sua abertura, portanto a pendencia vale ate o fechamento do candle corrente;
- removida a falsa duplicidade entre a ordem direta e sua copia M23;
- mantida a deduplicacao do mesmo modelo/carteira no mesmo candle;
- confirmado no MT5 Demo que sinais diretos e M23 voltaram a receber
  `Request executed`, sem reaproveitar gatilho Stop ja rompido;
- ciclo leve verificado online, com leitura compartilhada de 200 velas e app
  saudavel na porta 8532.

## 2026-08-13 - Cruzamento inicial e reentradas ilimitadas da familia SMA20/50

- M7 permaneceu inalterado.
- Do M8 em diante, nos modelos baseados em SMA20/50 + RSI50, primeira entrada exige
  cruzamento novo no ultimo candle M5 fechado e os filtros proprios aprovados.
- Tendencia ja cruzada passa ao fluxo de reentrada, sem entrada imediata a mercado.
- Reentradas deixam de ter limite numerico: continuam exigindo posicao anterior
  encerrada, recuo estrutural, retomada e novo candle/plano nao duplicado.
- M23 herda o contrato da fonte e conserva como regra adicional somente o Full Exit
  coletivo de +US$1.000 sobre as suas proprias posicoes.

## 2026-08-13 - M23 passa a herdar tambem a saida dinamica da fonte

- removido o bloqueio que excluia tickets M23 do Position Manager;
- o registro da ordem M23 agora conserva modelo, politica e Beta nativos da fonte;
- cada posicao M23 continua com SL/TP individual e volta a obedecer ao Full Exit
  dinamico de sua origem;
- o Full Exit coletivo de +US$1.000 permanece como regra adicional e exclusiva
  da cesta M23;
- 12 vendas XAUUSD/M23 antigas, abertas pelas fontes M8/M10 e ja invalidadas
  pelo cruzamento SMA20/SMA50, foram encerradas na conta Pepperstone-Demo.

## 2026-08-13 - Janela deslizante canonica de 200 velas fechadas

- A janela anterior solicitava 52 registros e removia a vela atual, deixando
  apenas 51 velas fechadas para os indicadores.
- A auditoria de ordens confirmou `LOCAL_MT5_CANDLES_52` e encontrou leitura
  indicadora defasada em relacao ao horario de geracao do plano.
- O runtime agora solicita 201 registros, ordena e deduplica por timestamp,
  exclui a vela em formacao e calcula sobre exatamente 200 fechamentos.
- A regra foi aplicada ao fluxo principal, modelos M5, adaptadores do Lab,
  contextos e Position Manager. Os parametros do Lab permanecem congelados.
- A fonte nova e `LOCAL_MT5_CLOSED_CANDLES_200`; a fonte antiga permanece aceita
  apenas para compatibilidade de auditoria de ordens legadas.
- Testes provam que mudar a vela em formacao nao altera indicadores e que a
  janela so desliza quando surge um novo candle.

## 2026-08-12 - M23 habilitado junto com modelos diretos

- criado modo persistente `MODELOS_SELECIONADOS_COM_M23`;
- permitida selecao simultanea de fontes diretas e M23 no chaveamento;
- cada sinal aprovado pode gerar uma ordem direta e uma copia M23 auditavel;
- preservados entrada, SL, TP, candle e deduplicacao de cada rota;
- mantida uma unica leitura compartilhada do universo por ciclo;
- mantido como unica regra coletiva do M23 o Full Exit em +US$1.000 liquidos.

## 2026-08-12 - M23 simplificado para Full Exit unico

- removidos do caminho operacional o stop financeiro global e o trailing da cesta;
- removido o gate de orcamento agregado dos SL antes de novas entradas;
- mantidos os SL/TP individuais herdados de cada modelo-fonte;
- permitidas reentradas da mesma fonte/par quando houver novo sinal executavel;
- mantida a deduplicacao do mesmo plano no mesmo candle;
- definida como unica zeragem coletiva o Full Exit a mercado em +US$1.000 liquidos;
- estados persistidos pelas regras antigas sao migrados sem disparar fechamento.

## 2026-08-12 - M23 acumulador financeiro

- criado o roteamento exclusivo das entradas dos modelos ativos para M23;
- preservados os gates de cada fonte e removidos SL/TP individuais da cesta;
- implementado limite de uma posicao por modelo-fonte e par;
- implementados stop global em -US$300 e trailing apos +US$300 com recuo de 25%;
- definido Full Exit de toda a cesta **a mercado** ao atingir +US$1.000;
- adicionados estado persistente, auditoria, trava de zeragem e candle novo;
- isolado o M23 do Position Manager legado;
- adicionados seletor, status leve e curva M23 no Relatorio;
- validado sem envio ao MT5 real por testes automatizados.

## 2026-08-12 - Retirada operacional de M3, M4, M6, M13, M14 e M15

- M3, M4, M6, M13, M14 e M15 foram removidos do seletor, do radar de entrada
  MT5 e dos graficos e filtros ativos do Relatorio.
- O conjunto operacional passou a ser M1, M2, M5, M7, M8, M10 e M16-M22.
- O Robo Demo e o provider rejeitam qualquer nova ordem dos modelos retirados.
- Historico, comentarios MT5 e contratos de saida foram preservados para
  auditoria e gestao segura de posicoes abertas antes da retirada.
- M5 continua ativo e pode consultar evidencias historicas de M1-M4 sem
  reativar M3 ou M4 como modelos independentes.
- Selecionar internamente um numero retirado no filtro patrimonial agora retorna
  zero linhas, em vez de cair no conjunto de todos os modelos ativos.

## 2026-08-12 - Retirada operacional de M9, M11 e M12

- M9, M11 e M12 foram removidos da selecao de modelos, do radar de entrada
  MT5 e dos filtros e paineis individuais do Relatorio.
- Os tres IDs foram retirados da politica de novas entradas e nao podem mais
  produzir ordens.
- O historico foi preservado e continua reconhecendo os comentarios M9, M11 e
  M12 pelo numero exato, sem deslocamento causado pelas lacunas na lista ativa.
- Posicoes legadas continuam sob gestao ate o encerramento; retirar entrada nao
  pode abandonar uma posicao ja aberta.
- M19, M21 e M22 permanecem ativos e independentes. Suas definicoes matematicas
  podem consultar os contratos-base, mas nao reativam M9, M11 ou M12.

## 2026-08-12 - Graficos do Relatorio vazios apos reinicio

- Sintoma: a aba Relatorios mostrava posicoes abertas, mas todas as curvas
  patrimoniais tinham zero linhas.
- Causa: a sonda historica aguardava apenas 0,05 segundo pelo canal MT5; ao
  falhar, o relatorio leve de `positions_get` substituia um cache ainda vazio.
- Correcao: espera limitada de 2 segundos para a sonda completa e snapshot
  persistente do ultimo relatorio auditado em `.traderia/runtime`.
- Desempenho: assinatura das linhas encerradas impede regravar o snapshot de
  aproximadamente 16 MB durante atualizacoes de preco aberto.
- Guardrail: posicoes abertas podem atualizar o snapshot, mas nunca apagar as
  operacoes fechadas usadas nos graficos.
- Complemento: sessoes de navegador anteriores a correcao agora reconhecem o
  cache leve incompleto e restauram o historico automaticamente.

## 2026-08-12 - Curvas M18-M22 isoladas dos modelos legados

- Sintoma: os novos paineis M18-M22 exibiam resultados dos IDs antigos que
  reutilizavam os mesmos numeros.
- Causa: o filtro patrimonial usava somente o numero quando nao encontrava um
  contrato ativo protegido.
- Correcao: M18-M22 agora exigem correspondencia com o ID operacional completo;
  as curvas novas iniciam vazias e recebem somente negociacoes dos novos modelos.

## 2026-08-12 - Reinicio obrigatorio apos alteracao de imports

- Sintoma: `ImportError` para `MODEL_18_ID` mesmo com o simbolo presente no arquivo.
- Causa: Streamlit iniciado antes da alteracao com `server.fileWatcherType=none`.
- Correcao: encerrada somente a arvore antiga do TraderIAnovo e iniciada uma
  instancia limpa pela rotina `scripts/abrir_traderianovo.ps1`.
- Prevencao: manter o watcher desligado para preservar desempenho, mas reiniciar
  o processo do app depois de qualquer implantacao que altere imports ou contratos.

## 2026-08-12 - M18-M22 XAU Reentry TP75

- Criados M18<-M8, M19<-M9, M20<-M10, M21<-M11 e M22<-M12.
- M8-M12 preservados sem alteracao de contrato.
- Entrada inicial sem TP; uma reentrada por ciclo com TP de 7,50 pontos.
- SL estrutural e Full Exit de contingencia preservados.
- Provider Demo passou a enviar TP na ordem pendente dos novos modelos.
- Seletor, radar MT5 e Relatorio ampliados ate M22.
- IDs M18-M22 antigos permanecem apenas historicos.

## 2026-08-11 - Aquecimento imediato M8-M17 com 52 velas M5

- Sintoma: M13-M17 iniciavam em `AQUECENDO_0_DE_52_CANDLES` ou `Dados TF`,
  apesar de o historico local ja conter os pares e o MT5 estar aberto.
- Diagnostico: o lote externo dos 17 pares expirou inclusive com 60 segundos;
  a ponte Python ficou presa em `initialize()`, enquanto o terminal continuou
  visualmente responsivo.
- Correcao: M8-M17 restauram um cache atomico leve de 52 velas por ativo; na
  ausencia do cache, as 52 ultimas velas M5 do SQLite local pre-aquecem os
  indicadores.
- Seguranca: historico local recebe origem `LOCAL_HISTORY_SEED` e nunca libera
  ordem. Somente uma leitura MT5 valida troca a origem para `LIVE`.
- Resultado observado: 18/18 ativos com 52 velas; XAUUSD renovado como `LIVE`;
  17 pares Forex aquecidos e aguardando renovacao viva da ponte MT5.
- Validacao: compilacao aprovada, 53 testes focados aprovados e health HTTP
  `200` na porta 8532.
- Ajuste de memoria: a janela M5 operacional de M8-M17 tambem ficou limitada
  a 52 velas em RAM; ao receber a 53a, descarta a mais antiga. Teste unitario
  especifico aprovado em `tests/test_runtime_lightweight_io.py`.
- Incidente de fonte: uma janela XAUUSD misturou 45 velas de 05/08 com 7 velas
  de 11/08. A contagem 52 promoveu a serie prematuramente para `LIVE` e gerou
  uma BUY STOP M12 invalida quando a serie atual tinha SMA20 abaixo da SMA50.
- Correcao: cache restaurado sempre volta como semente; a promocao para `LIVE`
  exige um lote integral de 52 candles retornado pelo MT5. Alem disso, o
  provider de execucao rejeita M8-M17 sem fonte auditada no mesmo candle M5 do
  plano. Validacao focada: 69 testes aprovados.
- Decisao final do usuario: baixar exatamente 52 velas M5 do MT5 e calcular
  SMA20, SMA50, RSI14, ADX14, ATR14, distancia/ATR, inclinacao e pivo 2+2
  localmente. A fonte operacional passou a ser `LOCAL_MT5_CANDLES_52`.
- O lote XAUUSD atual permanece `LIVE`. Os 17 pares Forex continuam
  `LOCAL_HISTORY_SEED` porque tanto a ponte Python quanto a tentativa MQL5 de
  historico ficaram bloqueadas no terminal; nenhum desses pares foi promovido
  nem liberado falsamente.
- Validacao final: 139 testes focados aprovados; Streamlit reiniciado na porta
  8532 com health HTTP 200. Nenhuma ordem ou posicao foi alterada.

## 2026-08-10 - FamÃ­lia M8-M12 XAUUSD/M5, setups A-E

- M8 permanece como Setup A, a base SMA20/50 + nÃ­vel RSI50;
- criado M9/Setup B com ADX14 > 25;
- criado M10/Setup C com distÃ¢ncia SMA20/50 por ATR14 >= 0,25;
- criado M11/Setup D com inclinaÃ§Ã£o SMA50 de um candle por ATR14 >= 0,05;
- criado M12/Setup E exigindo simultaneamente os trÃªs filtros;
- cada modelo recebeu ID, Alpha, Beta, fonte, comentÃ¡rio e auditoria prÃ³prios;
- contratos antigos M8-M12 permanecem aposentados;
- validaÃ§Ã£o ocorreu sem iniciar MT5 ou enviar ordens reais/Demo.

## 2026-08-10 - Novo M8 XAUUSD/M5 por RSI50 e SMA20/50

- criado `MODELO_8_XAU_M5_SMA_RSI_REENTRY`, sem reativar os IDs M8 histÃ³ricos;
- SMA20/SMA50 simples funcionam como filtro direcional, nao como preco de entrada;
- entrada inicial ocorre a mercado quando o RSI14 fechado estÃ¡ do lado de 50 permitido pela direÃ§Ã£o das mÃ©dias;
- apÃ³s Full Exit extremo, a reentrada ocorre por Buy Stop/Sell Stop exatamente no extremo do Ãºltimo candle M5 fechado, mantendo RSI50 e direÃ§Ã£o SMA vÃ¡lidos;
- posiÃ§Ã£o originada por reentrada possui Full Exit adicional no cruzamento fechado do RSI50 contra sua direÃ§Ã£o;
- Full Exit por RSI exige confirmaÃ§Ã£o no fechamento M5: BUY cruza de 70 para baixo; SELL cruza de 30 para cima;
- SL inicial fica `0,01` alem do ultimo pivo M5 confirmado 2+2 e nao ha TP fixo;
- o Position Manager executa Full Exit se RSI14 perder 50 contra a posicao ou
  se SMA20/SMA50 inverterem;
- contrato restrito ao MT5 Demo; nenhuma ordem foi enviada durante a validacao.

## 2026-08-07 - Atalho com supervisao do app e Cloudflare Tunnel

- o atalho `TraderIA Novo` passou a validar `/_stcore/health`, e nao apenas a
  existencia de um listener na porta 8532;
- um Streamlit travado e encerrado antes da inicializacao limpa, evitando que o
  Cloudflare publique uma origem sem resposta;
- o mesmo atalho inicia o tunnel nomeado por `--token-file`, sem duplicar
  processos existentes;
- o endereco publico e testado e um `cloudflared` vivo, mas desconectado, e
  reiniciado automaticamente;
- stdout e stderr do tunnel ficam em `logs/cloudflared-traderianovo.*.log`;
- as leituras MT5 voltaram a processos externos para impedir que uma chamada
  nativa bloqueante congele o Streamlit e derrube indiretamente o tunnel.

## 2026-08-06 - Aposentadoria operacional dos modelos M8-M16

- M8-M16 foram removidos do conjunto autorizado a criar novas ordens;
- o seletor e o funil da aba MT5 Forex agora exibem somente M1-M7;
- os controles e graficos individuais do Relatorio agora exibem somente M1-M7;
- selecoes persistidas de M8-M16 migram com seguranca para M1;
- a politica central rejeita M8-M16 mesmo em chamadas diretas;
- contratos, codigo de leitura e negocios historicos foram preservados para
  auditoria e compatibilidade, sem apagar resultados passados.

## 2026-08-06 - Modelo 16 XAUUSD/M5 por preco versus EMA20

- criado o M16 independente, exclusivo para XAUUSD/M5;
- preco acima da EMA20 prepara BUY STOP; abaixo prepara SELL STOP;
- entrada fica um pip alem do extremo anterior e o SL nasce no extremo oposto
  exato;
- nao existe TP fixo, EARLY_EXIT ou FULL_EXIT;
- Position Manager move o SL somente pelo candle M5 fechado e nunca o afasta;
- M16 usa o snapshot M5 compartilhado, persistencia compacta por mudanca e nao
  executa Lab pesado no ciclo leve;
- o antigo M16 `VWAP_MEAN_REVERSION` permanece aposentado no historico.

## 2026-08-05 - Modelo 15 XAUUSD/M5 por rompimento

- criado o M15 independente, exclusivo para XAUUSD no timeframe M5;
- EMA20 acima/abaixo da EMA50 define a direcao;
- entrada e stop inicial recebem margem de um pip (`0,01` no XAUUSD);
- removido TP fixo somente deste modelo;
- Position Manager move o SL pelo ultimo candle M5 fechado e nunca o afasta;
- `EARLY_EXIT` e `FULL_EXIT` permanecem fora do contrato M15;
- seletor, radar MT5 e graficos do Relatorio passaram a reconhecer o M15;
- validacao feita sem envio de ordem real ou Demo.

## 2026-08-05 - Travamento de inicializacao do Streamlit no OneDrive

- processos de teste interrompidos foram encerrados para eliminar concorrencia;
- confirmado que a porta 8532 aceitava conexao, mas nao respondia ao HTTP;
- o Streamlit basico respondeu normalmente em porta isolada;
- o guardiao passou a iniciar o app com `--server.fileWatcherType none`;
- o ciclo MT5, o intervalo de 10 segundos e a gestao de posicao nao foram alterados.

## 2026-08-05 - Independencia M8-M14 e rollover pelo servidor MT5

- confirmado que M8-M14 possuem chave de candle, identidade de plano,
  comentario MT5, limite de posicao e deduplicacao independentes dos M1-M7;
- o seletor persistido foi restaurado para `TODOS_MODELOS`;
- removido o bloqueio indevido da hora inteira das 21h UTC quando o horario do
  servidor MT5 esta disponivel;
- mantida a protecao de 5 minutos antes/depois da virada do dia do servidor;
- o horario UTC fixo permanece somente como fallback se o MT5 nao fornecer hora.
- M8 passou a repetir tambem o gate de regime do M1; M9-M14 preservam os gates
  canonicos das respectivas origens M2-M7, sem compartilhar estado de posicao.

## 2026-08-04 - Resultado bruto, custos e lucro liquido nos graficos MT5

- o antigo cartao `Patrimonio final` foi renomeado para `Lucro bruto`;
- cada painel M1-M22 e o grafico principal agora somam separadamente comissao,
  swap/rollover e fee informados pelos deals MT5;
- `Custos MT5` representa comissao + swap + fee; `Lucro liquido` representa
  lucro bruto + custos assinados;
- posicoes abertas e registros nao encontrados no MT5 permanecem fora dessa
  conta realizada; a curva azul continua sendo o lucro bruto acumulado.

## 2026-08-04 - Modelo 22 espelho independente do M9

- criado `MODELO_22_ESPELHO_M9`, comentario `TraderIA M22`;
- M22 usa o mesmo Trend Pullback M15/M1 e o mesmo candle fechado do M9;
- BUY/SELL sao invertidos e `TP_M22 = SL_M9`, `SL_M22 = TP_M9`;
- parametros derivados do M9: SL 2,5 ATR, alvo 1,25 ATR e RR 0,5;
- M9 permanece inalterado e ambos podem coexistir no mesmo par;
- seletor, monitor, Relatorio, provider e limite por par ampliados ate M22;
- Position Manager apenas audita e conta real continua bloqueada.

## 2026-08-04 - Modelo 21 espelho independente do M19

- criado `MODELO_21_ESPELHO_M19`, comentario `TraderIA M21`;
- M21 usa o mesmo gate ALPHA015 e candle M1 do M19, com BUY/SELL invertido;
- `TP_M21 = SL_M19` e `SL_M21 = TP_M19`;
- parametros derivados do M19 atual: SL 4 ATR, TP 2 ATR e RR 0,5;
- M19 permanece inalterado e ambos podem coexistir no mesmo par;
- seletor, monitor, Relatorio, provider e limite por par ampliados ate M21;
- Position Manager apenas audita e conta real continua bloqueada.

## 2026-08-01 - Modelos 11 a 20 para as Alphas oficiais restantes

- Criados dez modelos independentes, em sequencia, de M11/ALPHA001 ate
  M20/ALPHA016, cobrindo as Alphas ainda sem fluxo operacional proprio.
- Cada modelo cobre os oito pares, usa somente candle fechado e preserva SL/TP
  fixos do contrato congelado.
- Seletor, funil MT5 Forex, monitor de indicadores, Robo Demo, provider,
  comentarios MT5 e Relatorio foram ampliados ate M20.
- O limite passou a vinte posicoes por par, no maximo uma por modelo.
- Features sao compartilhadas por par/timeframe/candle; decisoes continuam
  independentes por modelo.
- Benchmark sintetico: 80 avaliacoes em 1,35 segundo, abaixo do gate de 3 s.
- Execucao continua exclusiva em MT5 Demo; conta real permanece bloqueada.
- Commit: pendente.

## 2026-07-31 - Agenda semanal obrigatoria do Robo Demo

- Definida janela `America/Sao_Paulo`: domingo 18:01 ate sexta 17:30.
- Dentro da janela, o robo e mantido sempre ligado.
- Sexta 17:30, o robo e desarmado e todas as posicoes MT5 Demo sao encerradas.
- Domingo 18:01, o robo e rearmado automaticamente; se o app iniciar depois
  desse horario, ele rearma no primeiro ciclo da agenda.
- Thread semanal independe do estado online anterior e persiste auditoria.
- Conta real permanece bloqueada pelo provider.
- Testes de fronteira temporal e zeramento Demo adicionados.
- Validacao real em 2026-07-31: transicao executada as 17:30 BRT, 11 posicoes
  Demo encontradas, 11 fechadas, 0 rejeitadas e 0 remanescentes.
- Estado final confirmado: robo offline, ciclo auxiliar offline, conta Demo
  zerada e Streamlit saudavel na porta 8532.
- Commit: pendente.

## 2026-07-31 - Pesquisa de stop/alvo M8-M10 na Replay

- Executada grade de 30 combinacoes de stop ATR x alvo R para M8, M9 e M10.
- Base: 5.000 candles locais por par, oito pares por modelo.
- A Replay passou a selecionar primeiro o modelo e exibir vencedor agregado,
  vencedor por par, mapa de calor e ranking completo.
- O calculo pesado gera JSON uma vez; a Replay faz somente leitura leve.
- Nenhum parametro foi promovido ao runtime porque todos os vencedores globais
  tiveram resultado agregado negativo.
- Testes: 3 testes do motor e 126 testes do dashboard aprovados.
- Commit: pendente.

## 2026-07-31 - Modelos 8, 9 e 10 por pares de timeframe

- Criados M8 H1->M5, M9 M15->M1 e M10 D1->M15 com a mesma formula mecanica do
  M2 Trend Pullback, sem alterar M2 nem os demais modelos.
- Cada modelo cobre os oito pares, usa candle fechado, SL fixo 1,25 ATR, TP 2R
  e identidade propria no Trade Plan, provider, MT5, funil visual e Relatorio.
- A coleta usa o cache compartilhado dos timeframes M1, M5, M15, H1 e D1; nao
  adiciona recalculo pesado do Lab por ciclo.
- O limite foi deliberadamente ampliado para dez posicoes por par, uma por
  modelo M1-M10. Execucao continua exclusiva em MT5 Demo.
- A liberacao operacional nao afirma vantagem estatistica. Replay e forward
  test por par permanecem como evidencia pendente.

## 2026-07-26 - Janela De Entrada M2-M4 Alinhada Ao Relogio MT5

- Auditoria confirmou que os modelos novos M2, M3 e M4 nao chegaram ao
  `mt5_demo_execution.jsonl`, embora o replay dos candles da semana tenha
  encontrado 12 sinais depois da promocao: 6 em M2, 4 em M3 e 2 em M4.
- MT5, oito pares e timeframes H1/M30/H4 estavam online e sem erro de leitura.
- Causa raiz: a janela viva de 120 segundos comparava a barra marcada no
  relogio Pepperstone com o UTC da maquina. A diferenca observada de cerca de
  tres horas classificava a barra correta como futura antes da criacao do
  Trade Plan.
- Correcao: `LabOperationalModelService` recebe o timestamp vivo do servidor
  MT5 e usa esse mesmo relogio para medir a idade da barra. UTC local permanece
  somente como fallback.
- O ciclo continua em 10 segundos; indicadores, manifestos, candles historicos,
  SL/TP e regras dos modelos nao foram alterados.
- Validacao: 101 testes de LabOperationalModelService e DashboardService
  aprovados, incluindo regressao explicita para servidor MT5 com deslocamento
  de tres horas.

## 2026-07-24 - Modelo 7 Trend Momentum Dinamico

- Criado `MODELO_7_TREND_MOMENTUM_DYNAMIC` como modelo independente, sem
  alterar o M6 fixo.
- A entrada preserva `ALPHA001/MARCO_ZERO_A3BC912`, M1, medias 20/50,
  momentum 10, volatilidade 20, RSI14, SL inicial por 2 ATR ou 0,10% e TP RR2.
- A saida possui identidade `BETA007_DYNAMIC_PROTECT_ONLY_V1`: abaixo de
  1,50R mantem o plano; depois permite somente break-even ou ATR trailing mais
  protetivo. `EARLY_EXIT` e `FULL_EXIT` permanecem proibidos.
- M7 foi integrado ao seletor individual/Todos, funil MT5 Forex, monitor,
  Robo Demo, provider `TraderIA M7`, Position Manager, Relatorio, historico e
  curvas patrimoniais.
- O limite passou a sete posicoes por par, no maximo uma por modelo M1-M7.
- A leitura de entrada M6/M7 e compartilhada por par/candle para nao duplicar
  consulta ao MT5 nem tornar o ciclo leve mais pesado.
- Validacao focada: 214 testes operacionais aprovados, mais contratos
  especificos M6/M7 aprovados.
- Os gates arquiteturais legados continuam com divergencias anteriores ao M7
  em imports da UI, persistencia direta, scripts de pesquisa e API freeze; o
  M7 nao adiciona acesso a conta real e permanece somente Demo.

## 2026-07-24 - Contrato Original De Saida Do M6 Restaurado

- Auditoria do Git confirmou que a configuracao ALPHA001 foi recuperada do
  TraderIA original, mas o adaptador M6 criado em 22/23 de julho anexou o
  wrapper global `BETA001_PROTECT_ONLY_V1` e `DYNAMIC_POSITION_MANAGER`.
- A partir de agora, M6 usa `BETA001_FIXED_SL_TP_RR2_V1` e
  `RESEARCH_FIXED_SL_TP`: SL inicial pela maior distancia entre 2 ATR e 0,10%
  do preco, TP RR2 e encerramento por primeiro toque.
- Break-even, trailing, `EARLY_EXIT` e `FULL_EXIT` ficam fora do M6.
- Snapshots antigos do M6 recebem bypass defensivo antes de qualquer comando do
  Position Manager. Posicoes abertas preservam o SL/TP que ja existe no MT5;
  nenhum stop e afastado ou restaurado.
- Validacao: 38 testes M6/Position Manager e 217 testes Dashboard aprovados;
  processo `traderiaianovo` reiniciado na porta 8532 e health check `ok`.

## 2026-07-23 - Snapshot Atomico Dos Graficos Patrimoniais

- Corrigida a divergencia visual em que o cartao do M6 mostrava 13 operacoes e
  patrimonio `-12,80`, mas a linha ja representava 20 operacoes e `100,61`.
- A conta MT5 estava correta; o problema era o reaproveitamento visual de
  elementos durante rerenders do fragmento da aba Relatorio.
- Patrimonio final, numero de operacoes e pontos do grafico agora nascem do
  mesmo snapshot imutavel.
- Cada painel e grafico possui identidade por modelo e uma versao derivada dos
  dados. Uma nova operacao substitui o desenho anterior em vez de mistura-lo.
- A correcao nao adiciona consulta MT5, leitura de JSONL, recalculo do Lab ou
  trabalho ao ciclo operacional.

## 2026-07-22 - M6 Trend Momentum Original Ativado

- O identificador operacional vigente passou a ser
  `MODELO_6_TREND_MOMENTUM_ORIGINAL`; o antigo
  `MODELO_6_ESPELHO_M5` migra no seletor, sem reescrever ordens historicas.
- A configuracao foi recuperada do marco `a3bc912`: M1, media simples 20/50,
  momentum 10, volatilidade 20, RSI14, corte de volatilidade `0.00001`, faixa
  RSI 30/70 e confianca base 55%.
- O sinal usa o ultimo candle M1 fechado e materializa a entrada no preco vivo
  seguinte. O risco inicial usa a maior distancia entre 2 ATR e 0,10% do
  preco, com alvo RR2.
- A saida declarada e `BETA001_PROTECT_ONLY_V1`: o Position Manager pode
  manter ou proteger o SL, mas o contrato M6 nao autoriza `FULL_EXIT`.
- M6 ficou disponivel sozinho e em `TODOS_MODELOS`, com uma posicao por par e
  comentario `TraderIA M6`. A execucao continua exclusiva em conta Demo.
- O monitor MT5 exibe MA20, MA50, momentum 10, volatilidade 20, RSI14 e ATR20
  reutilizando o snapshot do ciclo, sem nova leitura do MT5 nem Lab pesado.
- Validacao: compilacao aprovada e 263 testes focados de M6, ViewModel,
  interface, Robo Demo e provider aprovados.

## 2026-07-22 - Funil Visual Rastreavel M1-M5

- A tabela `Entrada Teorica MT5` passou a decompor o caminho de envio em
  modelo, liberacao Demo, dados do TF, candle fechado, indicadores, sinal,
  janela, Trade Plan, zona, filtro, regime, preco, tempo, duplicidade, posicao,
  Robo e MT5 Demo.
- A coluna `Envio` agora apresenta somente `PRONTO` ou o gargalo com etapa e
  motivo; as demais celulas permitem acompanhar simultaneamente todo o funil.
- M2-M5 deixam de herdar visualmente sinal, direcao, candle, entrada, SL e TP da
  linha M1 quando sua decisao propria ainda nao gerou gatilho.
- Corrigida a colisao de duas chaves `Zona`: o status permanece em `Zona` e a
  leitura tecnica passou para `Zona atual`.
- `NO_THEORETICAL_TRIGGER` no M1 passou a ser exibido como espera amarela, pois
  representa ausencia momentanea de gatilho e nao falha estrutural do plano.
- O diagnostico reutiliza o snapshot compacto do ciclo e o log de execucao e
  nao adiciona leitura MT5, recalculo do Lab ou novo loop.
- Escopo operacional preservado: a tabela observa o fluxo; Robo Demo,
  DemoExecutionService e Provider continuam sendo os responsaveis pelo envio.
- Validacao: `py_compile` aprovado; 236 testes de dashboard, ViewModel,
  LabOperationalModelService e Robo Demo passaram; navegador confirmou M1-M5,
  `Envio` amarelo para espera e separacao entre `Zona` e `Zona atual`.

## 2026-07-22 - Liberacao Demo De Todos Os Pares M2-M5

- Os oito pares foram liberados operacionalmente em M2, M3, M4 e M5.
- A decisao ficou separada em
  `research/alpha_suggested/lab_demo_forward_policy.json`.
- O manifesto preserva a evidencia estatistica original nos campos `evidence_*`.
- O escopo permanece exclusivamente Demo; conta real continua bloqueada.
- M1 permanece com os oito planos vigentes do Lab e M6 continua inativo.

## 2026-07-22

### Corte Patrimonial Exato Em 22/07/2026 04:30 Brasil

- O grafico principal e as curvas individuais passaram a converter a hora real
  de fechamento do MT5 para o fuso do Brasil, em vez de comparar a data UTC.
- O corte padrao e `22/07/2026 04:30` em `America/Sao_Paulo`; uma operacao
  realizada antes desse instante fica fora e um fechamento a partir dele entra.
- Timestamps ISO, ISO com `Z` e formato brasileiro sao aceitos. Registros sem
  horario confiavel ficam fora da curva quando existe corte ativo.
- Removido o segundo filtro por indice, que podia ocultar ou incluir um trecho
  diferente do solicitado e deixava a legenda `desde indice` ambigua.
- A data, a hora e o saldo inicial agora alimentam uma unica janela compartilhada
  pelo grafico principal e por M1-M6.
- A chave da hora foi versionada para impedir que uma sessao anterior restaure
  automaticamente o antigo valor `00:00`.

### Monitor Vivo De Indicadores M1-M5

- A aba MT5 Forex passou a apresentar `M1` a `M5` na primeira coluna e uma
  linha para cada indicador efetivamente usado pelo modelo em cada par/TF.
- A coluna `Movimento` compara o valor com o ciclo anterior e informa subida,
  queda, estabilidade ou mudanca categorica.
- O M4/M5 transporta tambem o contexto H1/H4 habilitado; paridades bloqueadas
  exibem somente seu bloqueio.
- A tela reutiliza o snapshot compacto `mt5_lab_operational_decisions`; o cache
  bruto de candles permanece no ciclo background e nao e copiado para a sessao.
- Nenhuma nova leitura MT5, novo loop ou recalculo pesado do Lab foi criado.
- Perfil real do ciclo quente identificou 113 mil normalizacoes repetidas de
  candles e montagem desnecessaria do dashboard completo durante o export MT5.
- O runtime passou a reutilizar candles normalizados pelo candle fechado,
  exportar diretamente o ViewModel Forex, compartilhar o horario do servidor
  no ciclo e publicar as decisoes que o Robo ja calculou.
- Medicao controlada caiu de `3,13 s` para `0,80 s` por ciclo quente, mantendo
  o intervalo operacional de 10 segundos e todas as leituras de M1 a M5.

### Promocao Dos Planos Do Lab Para Os Modelos MT5 M2-M5

- Os artefatos pesquisados foram confrontados com o contrato executavel e
  congelados em `research/alpha_suggested/lab_operational_models_manifest.json`.
- M2, M3, M4 e M5 agora usam as Alphas, timeframes, indicadores, filtros de
  sessao/dia, ATR, RR, SL e TP da pesquisa; os modelos operacionais antigos
  espelho/Price Action foram retirados desse caminho.
- O consolidado deixou de ser M5-P separado e passou a ser somente M5. M6 ficou
  inativo e fora do seletor, do modo Todos e do envio.
- M2-M5 operam por ultimo candle fechado e proximo preco vivo, com janela de
  120 segundos e `RESEARCH_FIXED_SL_TP`. O Position Manager acompanha e audita,
  mas nao move SL nem executa `FULL_EXIT` nesses planos.
- O provider passou a bloquear duplicata exata entre modelos no mesmo candle.
- A leitura suplementar M30/H1/H4 usa cache e atualizacao incremental; o Lab
  pesado nao entra no ciclo leve.
- Corrigida a conversao de timestamp do tick para UTC. Fim de semana e rollover
  agora sao bloqueios duros mesmo com filtro geral de sessao desmarcado.
- A auditoria visual encontrou e removeu o ultimo monitor M2 espelho e a legenda
  BETA2/RR1 que ainda eram montados pela UI. As tabelas exibidas agora refletem
  o manifesto M2-M5; contratos legados aparecem somente em posicoes/historico
  realmente abertos antes da promocao.
- Auditoria somente leitura confirmou MT5 Pepperstone Demo conectado, permissao
  algoritmica ativa, oito pares negociaveis e dados M1/M5/M30/H1/H4 presentes.
- Validacao: 363 testes aprovados e compilacao Python aprovada. Nenhuma ordem
  foi enviada durante a auditoria.
- A tentativa adicional de `unittest discover` global atingiu o timeout de 15
  minutos sem concluir ou emitir falha. O incidente foi registrado como
  `FLOW-009`; ele nao substitui os grupos criticos aprovados e exige futura
  divisao da suite por perfil de custo.
- Relatorio: `docs/research/LAB_MODELS_MT5_OPERATIONAL_PARITY_2026-07-22.md`.

### Graficos Do Relatorio Reiniciados Em 22/07/2026

- O grafico principal e as curvas individuais M1-M6 passaram a usar
  `22/07/2026` como data inicial padrao.
- O corte atua somente nas curvas patrimoniais; historico completo, ultima
  negociacao e tabelas de auditoria permanecem intactos.
- O seletor de data continua editavel e recebeu uma nova chave de sessao para
  nao restaurar o valor anterior de `01/07/2026` apos a atualizacao.

### Consolidacao Dos Melhores M1-M4 Como M5 De Pesquisa

- Criado `MODELO_5_PESQUISA_CONSOLIDADO`, exibido no Lab como M5-P e separado
  do `MODELO_5_PRICE_ACTION` operacional.
- O seletor compara uma candidata de M1, M2, M3 e M4-P por par, priorizando
  certificacao, custo estressado, cobertura de holdout, PF conservador, ICT,
  amostra e drawdown.
- Vencedores: M3 em AUDUSD, EURJPY, EURUSD, GBPUSD e NZDUSD; M1 em USDCAD e
  USDJPY; M4-P em USDCHF. O M2 participou, mas nao venceu nenhum par.
- O artefato local preserva todos os candidatos comparados e possui
  `operational=false`; nenhum runtime, gate, ordem ou Position Manager mudou.
- Relatorio: `docs/research/MODEL_5_BEST_M1_M4_2026-07-22.md`.
- Validacao inicial: compilacao aprovada e 18 testes focados aprovados.

## 2026-07-21

### Fronteira Contextual Salva Como Modelo 4 De Pesquisa

- Criado `MODELO_4_PESQUISA`, isolado do `MODELO_4_ESPELHO_M1` operacional.
- Avaliadas 19.065 combinacoes unicas em M30 com H1/H4 concluidos, forca
  relativa entre moedas, BUY/SELL assimetrico, percentil de volatilidade e
  entrada na proxima abertura.
- O contrato usou descoberta 60%, validacao 15%, embargo 5% e holdout 20%, com
  custo liquido e estresse.
- Nenhum par passou todos os gates. USDCHF SELL contextual e AUDUSD BUY por
  Liquidity Reclaim ficaram registrados como hipoteses promissoras com amostra
  insuficiente.
- O Lab ganhou tabela M4-P abaixo do M3, com pendencias e status explicitos.
- Nenhuma ordem, Trade Plan, gate ou componente MT5 foi alterado.
- Relatorio: `docs/research/MODEL_4_CONTEXTUAL_FRONTIER_2026-07-21.md`.

### Pesquisa Individual Da Alpha Sugerida 002+ Para M3

- Avaliados 144.000 candidatos em oito pares e tres timeframes, sobre 400.000
  candles cronologicos no total.
- Desenvolvimento, quatro blocos de estabilidade e holdout foram mantidos
  separados; custos de 1,5 bps e estresse de 2,5 bps foram descontados.
- O melhor cenario observado de cada par foi salvo em
  `.traderia/research/m3_alpha_sugerida_2_plus_best_by_pair.json`, sempre com
  `operational=false`.
- EURUSD M30 atingiu ICT B e passou o contrato completo para Replay; AUDUSD,
  EURJPY, GBPUSD, NZDUSD e USDCAD ficaram como promissores para Replay; USDCHF
  e USDJPY foram rejeitados por holdout.
- O Lab passou a exibir a tabela M3 imediatamente abaixo da tabela M2, sem
  acoplamento ao ciclo MT5 e com cache por data de modificacao.
- O M3 RR3 operacional, os gates e o envio de ordens permaneceram inalterados.
- Relatorio: `docs/research/ALPHA_SUGERIDA_002_PLUS_M3_INDIVIDUAL_2026-07-21.md`.
- Validacao: compilacao e 13 testes focados aprovados.

### Pesquisa Isolada Da Alpha Sugerida 1+

- Criado pesquisador reproduzivel em
  `research/alpha_suggested/alpha_suggested_1_plus_discovery.py`.
- A base foi ampliada em modo read-only para 20.000 candles H1 por par, cobrindo
  oito pares e 160.000 candles, sem alterar o snapshot operacional.
- Foram pesquisadas familias ineditas de compressao/expansao, impulso,
  rejeicao de pullback e varredura de liquidez, com sessao, eficiencia,
  inclinacao e regime ATR.
- O ranking foi congelado em treino + validacao antes da abertura do holdout.
- Nenhuma candidata atingiu ICT A no holdout. O identificador
  `ALPHA_SUGERIDA_001_PLUS` ficou reservado, sem promocao operacional.
- O M1 e o M2 permaneceram inalterados e nenhuma ordem foi autorizada.
- O Lab passou a exibir, abaixo da planilha operacional do M1, uma planilha
  separada com os oito resultados da pesquisa, todas as linhas identificadas
  como M2 e com qualificacao/ativacao explicitas. A leitura usa cache por data de
  modificacao do artefato e nao entra no ciclo MT5.
- Relatorio: `docs/research/ALPHA_SUGERIDA_001_PLUS_DISCOVERY_2026-07-21.md`.
- Validacao: compilacao do pesquisador, smoke test sobre a base ampliada e dois
  testes do contrato cronologico aprovados.

### Persistencia Da Ultima Selecao Operacional

- O seletor de modelos grava a ultima escolha explicita em
  `.traderia/mt5_operational_model.json`.
- Reinicio do Streamlit, navegador ou ciclo background restaura esse valor e
  nao impoe `TODOS_MODELOS`.
- Adicionada gravacao defensiva no render e regressao de partida fria para
  confirmar a restauracao de M1-M6 ou Todos conforme a ultima escolha.

### Incidente: Configuracoes Do Lab Sumiam No Monitor Do Robo

- Sintoma: o monitor mostrava todos os pares como H1, `TENDENCIA_MOMENTO`,
  `BETA001` e `PARADA_FIXA`, apesar de o indice runtime conter Alpha, setup e
  parametros diferentes por par.
- Causa raiz: os ciclos Forex e Robo Demo em segundo plano publicavam uma
  leitura MT5 crua em rotas que substituiam o ViewModel enriquecido. A UI entao
  preenchia defaults tecnicos, escondendo a perda do contrato do Lab.
- Correcao: ambos os ciclos passaram a publicar exclusivamente
  `DashboardService.get_mt5_forex_runtime_view_model()`, que combina leitura
  leve com constantes persistidas do Lab.
- Correcao visual defensiva: o monitor passou a exibir Alpha, setup, parametros,
  fonte e referencia ICT. Ausencia real agora aparece como `SEM_CONFIG_LAB`, nunca
  como uma configuracao generica aparentemente valida.
- Relacao adicional encontrada: uma sessao Streamlit antiga podia sobrescrever
  o seletor operacional no rerender. O estado atomico persistido tornou-se a
  fonte compartilhada; somente uma mudanca real do usuario e gravada.
- Arquitetura: criado
  `docs/architecture/END_TO_END_OPERATIONAL_FLOW.md` como mapa canonico e
  adicionadas invariantes em `docs/ARCHITECTURE.md`.
- Testes de regressao: enriquecimento do snapshot, publicacao nos dois ciclos,
  parametros no monitor, ausencia explicita de configuracao e sincronizacao do
  seletor entre sessoes.
- Falha relacionada encontrada pela suite completa: o Lab historico recebia o
  rollover vivo do servidor MT5 e os mesmos testes mudavam conforme a hora real.
  A classificacao foi separada: Lab/Replay usam o candle; apenas o fluxo ao vivo
  consulta o relogio do servidor. O caso foi registrado como `FLOW-004`.
- Correcao de visibilidade `FLOW-005`: o painel principal filtrava os sete pares
  abaixo de ICT 70 e mostrava somente USDCAD. A tabela agora exibe os oito pares.
- Correcao semantica `FLOW-006`: a UI chamava a faixa ICT de bloqueio operacional,
  embora Trade Plan e Robo Demo ja a tratassem como informativa. A tela agora
  exibe nota/status ICT sem afirmar que ela libera ou bloqueia a ordem.

### Auditoria E Recalculo Integral Do Modelo 1

- O M1 foi restaurado para receber sem alteracao direcao, timeframe, entrada,
  stop, alvo e RR do Research Lab; somente M4 adapta uma copia para o espelho.
- A base local foi corrigida e validada com 200.000 candles: 8 pares, 5
  timeframes e 5.000 candles por mercado.
- O Lab deixou de contar sinais sobrepostos e de inferir resultado por horizonte
  fixo. O replay `SCENARIO_TRADE_PLAN_REPLAY_V2` usa o primeiro toque em SL/TP,
  com ambiguidade resolvida pelo stop.
- A aprovacao de entrada foi separada da Beta. O snapshot final usa BETA001 como
  marcador do plano inicial; o Position Manager decide protecao depois da
  abertura.
- O historico realizado mostrou 252 M1 fechados, todos registrados em M1, com
  resultado bruto -157,63, custos -268,01 e liquido -425,64. O novo Lab escolheu
  H1, evidenciando que pratica e expectativa anteriores nao usavam o mesmo
  contrato.
- RecÃ¡lculo final: somente USDCAD H1 / ALPHA003 / RR1,5 / ATR1,5 passou o gate
  completo. Os outros sete pares permanecem visiveis e nao executaveis.
- Relatorio detalhado:
  `docs/research/MODEL_1_LAB_VS_REAL_AUDIT_2026-07-21.md`.
- Validacao focada: 169 testes aprovados.

### Restauracao: M1 Volta A Materializar Integralmente O Lab

- Decisao: a normalizacao RR1 aplicada ao M1 foi revertida. M1 volta a receber
  sem alteracao a entrada, o stop, o alvo e o RR produzidos pelo Lab.
- Apenas M4 se adapta: inverte a direcao, usa o stop do M1 como alvo e calcula
  stop proprio equidistante, com `RR=1.0`.
- O snapshot do Lab permanece fonte da verdade do M1.
- A secao historica "M1 E M4 Normalizados Para RR1" abaixo registra o estado
  temporario anterior e esta explicitamente superada por esta restauracao.

### Estado Historico Superado: Preflight Pareado M1/M4

Status: **SUPERADO** pelo contrato independente descrito na auditoria acima.

- Sintoma: historico mostrou resultados M1 `0.00`, `-0.10` e `-0.20`.
- Causa: havia M4 aberta no mesmo par; o fluxo enviava M1, recebia rejeicao da
  nova M4 e fechava M1 imediatamente por
  `MIRROR_PAIR_ROLLBACK_M4_NOT_ACCEPTED`.
- Impacto final antes do reinicio corrigido: 35 rollbacks, todos negativos apos
  custos, totalizando `-26.88` liquidos. O `0.00` visual era lucro bruto e escondia `-0.70` de
  comissao por operacao zerada no preco.
- A solucao pareada foi removida porque M1 e M4 devem operar de forma
  independente. Cada modelo consulta apenas seus proprios gates e uma rejeicao
  M4 nunca pode fechar nem impedir uma M1 ja aceita, e vice-versa.
- Historico antigo foi preservado; a correcao impede novos custos pela mesma
  causa sem apagar rastreabilidade.
- Validacao: 77 testes operacionais e 188 testes completos do dashboard foram
  aprovados.

### Ajuste Operacional: M1 E M4 Normalizados Para RR1

Status: **SUPERADO** pela restauracao do M1 ao contrato integral do Lab descrita
acima.

- Objetivo: tornar o resultado bruto do M4 simetrico ao M1 quando as duas pernas
  forem executadas com mesmo lote e niveis reciprocos.
- M1 preserva entrada e stop produzidos pelo Research Lab; o alvo operacional e
  recalculado para a mesma distancia do stop (`RR=1.0`).
- M4 inverte BUY/SELL do M1 RR1, usa o stop do M1 como alvo e o alvo operacional
  do M1 como stop; portanto tambem nasce com `RR=1.0`.
- O snapshot e o calculo pesado do Lab nao foram modificados. O plano enviado
  registra `rr_lab_original` e `rr_operacional=1.0000` para auditoria.
- Posicoes ja abertas nao foram alteradas; a regra vale para novas entradas.
- Validacao: 78 testes operacionais e 188 testes completos do dashboard foram
  aprovados.

### Incidente De Lentidao: Sessoes Repetindo MT5 E Escrita Concorrente

- Sintoma: porta `8532` responsiva, mas interface lenta; processo Streamlit com
  aproximadamente 1,2 GB de RAM e um nucleo de CPU ocupado continuamente.
- Evidencia: quatro conexoes Streamlit simultaneas, ciclo operacional concluindo
  em cerca de 20 a 27 segundos, 23 posicoes abertas e
  `.traderia/position_manager_current.json` com byte UTF-8 interrompido.
- Causa: cada sessao podia executar leitura MT5; o ciclo do Robo Demo contornava
  o lock do ciclo Forex; instancias concorrentes do Position Manager gravavam o
  mesmo snapshot diretamente; o JSONL de execucao era relido por inteiro.
- Correcao: ciclo MT5 com dono unico process-local, lock comum para Forex/Robo
  Demo, snapshot compartilhado para as abas, estado do Position Manager gravado
  atomicamente uma vez por lote e leitura incremental do JSONL.
- Preservado: intervalo de 10 segundos, leitura de mercado, gerenciamento de SL,
  modelos M1-M6, regras de entrada e envio demo.
- Aprendizado permanente: conexao de navegador nao e unidade de execucao. A UI
  observa snapshots; somente o runtime process-local consulta o MT5 e altera
  estado operacional.
- Resultado apos reinicio, com cinco conexoes Streamlit: RAM caiu de cerca de
  1,5 GB para aproximadamente 486 MB; o app consumiu 12,08 segundos de CPU em
  32,2 segundos observados, em vez de manter um nucleo continuamente ocupado.
- O ciclo online concluiu normalmente, preservou a espera de 10 segundos e o
  snapshot do Position Manager voltou a ser JSON UTF-8 valido.
- Validacao automatizada: suite focada com 80 testes e suite completa de
  dashboard com 187 testes, ambas aprovadas.

## 2026-07-20

### Incidente De Lentidao: Ciclos Background Duplicados

- Sintoma: TraderIA Novo lento mesmo com apenas um processo Streamlit e cerca
  de 303 MB de RAM.
- Fluxo afetado: ciclo automatico do Robo Demo, leitura MT5 e Position Manager
  na porta `8532`.
- Evidencia: o processo consumiu 11,72 segundos de CPU em uma janela de 20
  segundos; o heartbeat concluiu ciclos com apenas 7 segundos de separacao,
  apesar do `sleep` configurado de 10 segundos apos cada ciclo.
- Causa: os marcadores `MT5_*_BACKGROUND_THREAD_STARTED` pertenciam ao script
  rerun do Streamlit e podiam voltar a `False`, permitindo criar novas threads
  daemon no mesmo processo.
- Correcao: criado registro singleton process-local em
  `core/background_runtime_registry.py`; os ciclos Forex e Robo Demo agora
  reutilizam a thread viva registrada, inclusive apos rerun ou troca de aba.
- Preservado: intervalo de 10 segundos, leitura MT5, envio demo, estado armado
  persistido e gerenciamento do Position Manager.
- Resultado medido apos reinicio: heartbeat regular a cada aproximadamente
  13,5 segundos (duracao do trabalho mais 10 segundos de espera), RAM em 296 MB
  e consumo de CPU reduzido para 7,7 segundos em uma janela de 25 segundos.
- Validacao: testes focados do registro singleton e do estado persistido do
  Robo Demo passaram; compilacao de `dashboard_app.py` aprovada e health HTTP
  `200` confirmado.

## 2026-07-17

### Modelo Operacional: M6 Espelho Do M5

- Pedido: criar o `MODELO_6_ESPELHO_M5` usando o protocolo de criacao de
  modelo, sem alterar o M5 original.
- Regra: calcula o plano Price Action do M5; se M5 estiver pronto, inverte
  BUY/SELL, usa o stop original do M5 como alvo e o alvo original do M5 como
  stop.
- Identidade: Alpha `ALPHAPRICE6`, Beta `BETAPRICE6`, source
  `PRICE_ACTION_MODEL`, modelo operacional `MODELO_6_ESPELHO_M5`.
- Visual: M6 aparece no seletor, no modo Todos, na Entrada Teorica MT5, na
  Saida Teorica MT5, no relatorio e nos graficos patrimoniais por modelo.
- Guardrail: M6 e independente do M5 para selecao/envio, mas depende de um
  plano M5 valido para construir o espelho no ciclo atual.

### Correcao: Position Manager Por Ticket E Modelo

- Sintoma: auditoria do `EURJPY M15` em `MODELO_3_RR3` mostrou a ordem enviada
  com `BETA006 / CHANDELIER_STOP_MANAGER`, mas a leitura posterior do Position
  Manager aparecia como `BETA004 / BREAK_EVEN_MANAGER`.
- Causa: o ciclo do Position Manager era alimentado pelo JSON visual, que tem
  uma linha por par/sinal atual. Com varios modelos posicionados no mesmo par,
  isso podia associar a posicao aberta ao plano visual errado.
- Correcao aplicada: planos de posicoes abertas agora sao reconstruidos a partir
  das ordens aceitas em `.traderia/mt5_demo_execution.jsonl` e vinculados pelo
  `ticket` da posicao MT5.
- Impacto: M1, M2, M3, M4, M5 e M6 mantem Alpha/Beta/modelo/TF originais da ordem
  aceita durante a gestao de saida.
- Guardrail: se o ticket do plano nao existir mais no MT5, o Position Manager
  registra `POSITION_ABSENT` e nao mexe em outra posicao do mesmo par.
- Validacao: `py_compile` em `application/position_manager_service.py`,
  `application/demo_execution_service.py`,
  `infrastructure/execution/mt5_demo_execution_provider.py`,
  `application/dashboard_service.py` e `tests/test_position_manager_service.py`.
- Validacao: suite focada com 85 testes passou, incluindo regressao
  `test_plano_com_ticket_nao_usa_posicao_errada_do_mesmo_par`.

### Regra Operacional: Ultimo Comando Manual Mantem Robo Armado

- Sintoma: usuario relatou que o botao `Armar robo demo` voltava para desligado
  apos abrir pagina, trocar aba, reiniciar navegador ou reiniciar Streamlit.
- Regra definida: o estado armado/desarmado do Robo Demo deve seguir o ultimo
  comando manual do usuario.
- Correcao aplicada: falha transitoria do backend, leitura vazia, reload de
  pagina ou backend recem-instanciado nao persistem mais `online=false`.
- Novo comportamento: se o usuario armou o robo, o app mantem `online=true`,
  registra mensagem de reidratacao/bloqueio temporario e tenta rearmar no
  proximo ciclo leve.
- Unicas excecoes documentadas: botao `Desarmar robo` ou rollback/restauracao
  explicitamente solicitada pelo usuario.
- Politica registrada em
  `docs/architecture/RUNTIME_PRESERVATION_POLICY.md`.

### Operacao Assistida: Position Manager Move SL E Guardiao De RAM

- Decisao operacional: o Position Manager deve modificar SL em DEMO quando houver
  stop candidato mais protetivo, sem abrir nova ordem e sem fechar posicao por
  `FULL_EXIT`/`EARLY_EXIT`.
- Confirmacao tecnica: `SystemConfiguration.dynamic_exit_demo_sl_assisted_execution_enabled`
  esta com default `True`; quando a acao calculada e `PROTECT_POSITION` ou stop
  movel valido, `PositionManagerService` chama `modify_position_sl`.
- Estado atual observado: registros `HOLD_POSITION` continuam aparecendo como
  sem movimento porque nao ha `new_stop` candidato; isso e esperado e nao
  significa que a execucao assistida esta desligada.
- Acao aplicada: criado `scripts/traderianovo_ram_guard.ps1`, um supervisor
  externo leve para monitorar o Streamlit na porta `8532`.
- Guardiao de RAM: registra saude em
  `.traderia/runtime/streamlit_ram_guard.jsonl`, reinicia o app se o processo
  dono da porta `8532` atingir `3500 MB` e sobe o app com
  `TRADERIA_DEMO_EXECUTION_ENABLED=1` e `TRADERIA_MT5_INPROCESS_ENABLED=1`.
- Correcao no guardiao: o monitor considera apenas o processo que realmente esta
  em `Listen` na porta `8532`, ignorando processos auxiliares do PyManager que
  nao sao donos da porta.
- App reiniciado uma vez para assumir o supervisor e reduzir RAM. Processo ativo
  validado na porta `8532`.
- Validacao: `py_compile` em `application/position_manager_service.py`,
  `application/dashboard_service.py` e `dashboard_app.py`.
- Validacao: `python -m unittest tests.test_position_manager_service.PositionManagerServiceTest tests.test_demo_execution_service.DemoExecutionServiceTest tests.test_mt5_demo_execution_provider.MT5DemoExecutionProviderTest -v`
  executou 83 testes com sucesso.

### Detalhe Corrigido: `Invalid Stops` Sem Diagnostico Preventivo

- Sintoma: auditoria do log `.traderia/mt5_demo_execution.jsonl` encontrou
  rejeicoes recorrentes `Invalid stops`, principalmente em tentativas `SELL` de
  `USDCHF` e `NZDUSD`.
- Diagnostico: o provider ja validava se SL/TP estavam do lado correto do preco
  atual, mas ainda nao validava a distancia minima exigida pelo broker
  (`trade_stops_level` / `trade_freeze_level`).
- Acao aplicada: `MT5DemoExecutionProvider` agora consulta `symbol_info`, calcula
  a distancia minima em pontos e rejeita o plano antes do `order_send` quando SL
  ou TP ficam perto demais do preco atual.
- Guardrail: a correcao nao altera entrada, stop, alvo ou modelo. Ela apenas
  evita envio invalido ao MT5 e grava uma mensagem explicita para auditoria.
- Teste adicionado: provider bloqueia SL/TP abaixo da distancia minima do broker
  sem chamar `order_send`.
- Validacao: `python -m unittest tests.test_position_manager_service.PositionManagerServiceTest tests.test_demo_execution_service.DemoExecutionServiceTest tests.test_dashboard_app_runtime.DashboardAppRuntimeTest tests.test_mt5_demo_execution_provider.MT5DemoExecutionProviderTest -v`
  executou 183 testes com sucesso.

### Auditoria Operacional Completa Do Runtime MT5

- Escopo: fluxo do Robo Demo, ciclo online fora da aba MT5, Position Manager,
  logs locais, performance percebida e testes de regressao principais.
- Achado 1: o estado persistido em `.traderia/mt5_demo_robot_online_state.json`
  podia marcar `online=true` enquanto o backend recem-instanciado ainda estava
  `DISARMED`, gerando tela contraditoria: banner verde ativo com card
  `DISARMED`/`Envio MT5 DESLIGADO`.
- Correcao aplicada: a tela do Robo Demo agora reconfirma o backend quando
  `online=true`; se o backend aceita, reidrata o snapshot armado; se nao aceita,
  desliga o online persistido e remove o falso positivo visual.
- Achado 2: o dedupe do Position Manager podia usar o arquivo global
  `.traderia/position_manager_history_dedupe.json` mesmo quando o servico era
  instanciado com `log_path` isolado, mascarando registros em testes/caminhos
  alternativos.
- Correcao aplicada: o caminho de dedupe agora acompanha o `log_path` quando o
  servico usa diretorio customizado, preservando isolamento e rastreabilidade.
- Achado 3: o Position Manager esta monitorando posicoes, mas em estado atual
  aparece como `READ_ONLY`; ele calcula HOLD/PROTECT, mas nao envia modificacao
  de SL enquanto a execucao assistida nao estiver realmente habilitada no
  runtime.
- Achado 4: no arquivo `.traderia/mt5_demo_execution.jsonl`, a amostra recente
  mostrava muitas rejeicoes `Invalid stops`; a auditoria dedicada corrigiu a
  ausencia de preflight de distancia minima do broker.
- Achado 5: os arquivos quentes ficaram pequenos apos dedupe, mas o processo
  Streamlit ainda chegou a aproximadamente 1.2 GB durante a suite, entao a
  lentidao deve continuar como risco monitorado em abas com tabelas grandes.
- Validacao: `python -m py_compile dashboard_app.py application/dashboard_service.py
  application/position_manager_service.py tests/test_demo_execution_service.py
  tests/test_dashboard_app_runtime.py`.
- Validacao: `python -m unittest tests.test_position_manager_service.PositionManagerServiceTest
  tests.test_demo_execution_service.DemoExecutionServiceTest
  tests.test_dashboard_app_runtime.DashboardAppRuntimeTest -v` retornou 157
  testes OK.
- Pendencias recomendadas: decidir se
  `dynamic_exit_demo_sl_assisted_execution_enabled` deve ficar ativo para mover
  SL real em DEMO; monitorar memoria em uso prolongado do app.

### Correcao De Regra: M4 Independente Do M1

- Sintoma: usuario esclareceu que o M4 e espelho do M1, mas deve poder operar
  independentemente, inclusive quando apenas M4 estiver selecionado ou quando M1
  for rejeitado por gate/provider no mesmo ciclo.
- Diagnostico: havia trava temporaria `M4_AGUARDANDO_M1_ACEITO` que impedia o
  envio do M4 quando M1 nao fosse aceito antes no mesmo ciclo.
- Acao aplicada: removida dependencia de aceite do M1 para liberar M4.
- Regra atual: M4 usa o plano do M1 como fonte de espelho, mas passa por seus
  proprios gates de duplicidade, posicao, provider, MT5 e risco.
- Guardrail: M1 e M4 podem ser simultaneos por serem modelos diferentes; M4 nao
  deve ser bloqueado apenas porque M1 foi rejeitado ou nao foi enviado.

### Incidente De Performance: HOLD Repetido Do Position Manager

- Sintoma: usuario relatou nova lentidao apos o app ficar aberto.
- Fluxo afetado: TraderIA Novo local em `localhost:8532`, Relatorio e Saida
  Teorica MT5.
- Diagnostico:
  - processo Streamlit/Python chegou a aproximadamente 6.7 GB de RAM;
  - `.traderia/position_manager.jsonl` cresceu para aproximadamente 10.5 MB em
    poucas horas;
  - 7.912 de 8.495 registros analisados eram `HOLD_POSITION` repetido;
  - havia centenas de registros com a mesma assinatura operacional, por exemplo
    mesmo ticket, simbolo, politica, beta e estado.
- Causa raiz: o Position Manager atualizava corretamente o estado atual, mas
  tambem persistia leituras HOLD sem mudanca real no JSONL historico. Isso
  aumentava I/O, memoria e custo de auditoria/render com o app aberto.
- Acao aplicada:
  - mantido `position_manager_current.json` como fonte leve de estado atual;
  - criado indice persistente de deduplicacao para historico de baixo sinal;
  - `STOP_MOVED`, envio, rejeicao, erro, fechamento e eventos de alto sinal
    continuam sendo gravados sempre;
  - `HOLD_POSITION` e manutencoes sem mudanca real deixam de repetir no JSONL.
- Guardrail: leitura por ciclo pode atualizar estado atual, mas nao pode gravar
  historico repetitivo sem alteracao operacional relevante.
- Validacao: `py_compile` e suite completa
  `tests.test_position_manager_service.PositionManagerServiceTest`.

### Incidente De Performance: Log Quente Do Position Manager

- Sintoma: usuario relatou lentidao/travamento na aba Relatorio, especialmente
  ao rolar tabelas e acompanhar Saida Teorica MT5.
- Fluxo afetado: TraderIA Novo local em `localhost:8532`, aba Relatorio,
  Position Manager e ciclo leve MT5 Forex.
- Diagnostico:
  - processo Streamlit/Python ativo consumia aproximadamente 2.31 GB de RAM;
  - `.traderia/position_manager.jsonl` estava com aproximadamente 115 MB e
    mais de 100 mil linhas;
  - `.traderia/position_manager_current.json` ja existia como fonte leve para
    estado atual;
  - `load_mt5_forex_signals(timeframe="M1")` podia ficar pesado quando o rerun
    acionava export visual/Position Manager varias vezes no mesmo intervalo.
- Causa provavel: arquivo JSONL quente do Position Manager cresceu sem rotacao e
  passou a competir com renderizacao Streamlit, auditoria e leitura MT5.
- Acao aplicada:
  - arquivo quente arquivado como
    `.traderia/position_manager_20260717_002641.archive.jsonl`;
  - `PositionManagerService` passou a rotacionar automaticamente
    `position_manager.jsonl` quando exceder o limite configuravel;
  - limite padrao definido em 25 MB via
    `TRADERIA_POSITION_MANAGER_LOG_MAX_MB`;
  - export visual automatico MT5 passou a respeitar intervalo minimo padrao de
    5 segundos via `TRADERIA_MT5_VISUAL_AUTO_EXPORT_MIN_INTERVAL_SECONDS`.
- Resultado medido:
  - `load_mt5_forex_signals(timeframe="M1")` passou a responder em cerca de
    1.95 s na primeira leitura e 0.55 s na segunda leitura em cache quente;
  - `position_manager.jsonl` voltou para tamanho leve apos arquivamento.
- Guardrail: logs operacionais quentes nao podem crescer indefinidamente; o
  estado atual deve vir de snapshot leve e o JSONL deve ser tratado como trilha
  historica rotacionavel.
- Validacao: `py_compile` em `dashboard_app.py`,
  `application/dashboard_service.py` e `application/position_manager_service.py`;
  suite `tests.test_position_manager_service.PositionManagerServiceTest`; teste
  focado de sincronismo M4/M1 no Robo Demo.

## 2026-07-13

### Ajuste Operacional: BETA002 Protege Sem Full Exit

- Sintoma: usuario observou que as saidas nao alcancavam nem ganho cheio nem
  loss cheio.
- Diagnostico: os fechamentos `BETA_FULL_EXIT` recentes estavam concentrando
  perdas pequenas e impedindo que alguns trades respirassem ate TP/SL.
- Acao aplicada: `BETA002` passou a operar com `allow_full_exit=false`.
- Acao aplicada: protecao de SL do BETA002 passou a exigir pelo menos `1.0R`
  antes de mover stop.
- Comportamento esperado: entrada, stop inicial e alvo continuam vindos do Lab;
  Position Manager acompanha o mercado, preserva a posicao antes de 1R e, depois
  de 1R, pode proteger o SL quando houver enfraquecimento/defesa.
- Guardrail: nenhuma leitura pesada do Lab foi adicionada ao ciclo leve.

### Nova Alpha Experimental: ALPHA016 BETA002 Reversal Signal

- Hipotese: a leitura que tornava o `FULL_EXIT` ruim como saida pode ter valor
  como entrada contraria, quando tendencia previa perde continuidade e momentum
  vira contra o fluxo.
- Acao aplicada: criada `ALPHA016` com modelo `BETA002_REVERSAL_SIGNAL`.
- Escopo: somente comparacao no Lab; nao substitui Alphas atuais e nao reativa
  `FULL_EXIT`.
- Grade adicionada: 54 cenarios novos combinando EMA, ATR stop, RR e forca de
  reversao.
- Regra: tendencia `BAIXA` com momentum positivo suficiente gera candidato
  `BUY`; tendencia `ALTA` com momentum negativo suficiente gera candidato
  `SELL`.
- Validacao: testes focados confirmam registro na biblioteca, entrada na grade e
  decisao BUY/SELL reversa.

### Conferencia Visual: Entrada Teorica Versus Posicao Aberta

- Sintoma: usuario pediu para checar se entrada teorica estava batendo com a
  pratica.
- Diagnostico: algumas posicoes abertas pertenciam a planos anteriores, enquanto
  a leitura teorica atual ja estava em `WAIT` ou direcao oposta.
- Acao aplicada: tabela `Entrada Teorica MT5` passou a exibir `Posicao aberta`,
  `Direcao posicao`, `Alpha posicao`, `Sinal teorico atual` e `Confere posicao`.
- Resultado esperado: divergencias ficam visiveis como `BATE`,
  `DIVERGIU: sinal atual WAIT` ou `DIVERGIU: posicao X x sinal Y`.
- Guardrail: a conferencia usa dados ja presentes na linha da tabela; nao cria
  nova leitura pesada do MT5 no render.

### Aprendizado Operacional: Robo Demo Desarmava No Rerun Do Streamlit

- Sintoma: usuario informou que o TraderIA Novo nao estava enviando ordem,
  apesar de existirem candidatos com `PLANO_VALIDO`.
- Fluxo afetado: aba MT5 Forex, painel Robo Demo MT5, porta `8532`.
- Diagnostico:
  - MT5 conectado com `trade_allowed=True`, `trade_expert=True` e servidor
    `Pepperstone-Demo`;
  - `.traderia/mt5_demo_execution.jsonl` registrava ordens aceitas ate
    `2026-07-13 11:17`;
  - havia candidatos atuais com `PLANO_VALIDO` e `BETA002 ADAPTIVE_FULL_EXIT`;
  - `DashboardService.get_demo_robot_status()` retornava `DISARMED` e
    `MT5_DEMO_DISABLED` apos rerun/restart do Streamlit.
- Causa raiz: o estado online do Robo Demo ficava na sessao Streamlit, mas o
  `DashboardService` novo criado no rerun nascia sem memoria de que o robo
  estava armado. O ciclo online interpretava esse estado transitorio como
  bloqueio real e desligava antes de avaliar/enviar ordem.
- Acao aplicada: `_run_demo_robot_online_cycle_if_due()` passou a rearmar o
  backend em memoria quando a sessao Streamlit ainda esta online e a leitura
  inicial do servico vem `DISARMED`.
- Guardrail de velocidade: a correcao nao adiciona consulta pesada, nao
  recalcula Lab, nao reduz o intervalo do ciclo e nao inicia envio extra; apenas
  reidrata o estado do backend antes da avaliacao normal.
- Validacao: `python -m py_compile dashboard_app.py` e testes focados do ciclo
  online do Robo Demo passaram.
- Aprendizado: estado operacional confirmado pela sessao nao pode ser apagado
  por leitura transitoria de backend recem-instanciado. Desarmar robo deve ser
  acao explicita, bloqueio real de backend persistente ou flag demo desligada.

### Pendencia De Velocidade Registrada

- Usuario sinalizou que a velocidade do TraderIA Novo deve continuar no radar.
- Registrado em `docs/NEXT_MISSION.md` como parte da proxima missao de health
  check operacional e sentinela de velocidade.
- Pontos criticos a acompanhar: aba Relatorios, Saida Teorica MT5, leitura do
  Position Manager, historico MT5, paginacao de tabelas grandes e ausencia de
  leitura pesada do snapshot do Lab no ciclo leve.
- Guardrail: nao desligar leitura de mercado essencial do BETA002 apenas para
  ganhar velocidade; primeiro medir, localizar o gargalo e otimizar.

### Incidente Operacional: App Aparentemente Parado

- Sintoma: usuario informou que o app parou apos ajustes no BETA002.
- Fluxo afetado: TraderIA Novo local em `localhost:8532`.
- Diagnostico executado: processo Streamlit estava ativo; porta `8532`
  respondia `HTTP 200`; `get_light_dashboard_view_model()` retornou OK;
  `get_mt5_trade_audit_report()` retornou 171 registros.
- Causa provavel: congelamento/estado antigo da sessao do navegador ou sessao
  Streamlit travada no cliente, nao queda do backend.
- Acao aplicada: reinicio limpo do Streamlit na porta `8532`.
- Resultado: novo processo iniciado e `HTTP 200` confirmado.
- Prevencao registrada: todo travamento aparente deve ser tratado como evento
  arquitetural e registrado com aba afetada, sintoma, processo/porta, resposta
  backend, causa provavel e acao corretiva antes de novas mudancas.
- Arquitetura atualizada: `docs/ARCHITECTURE.md` recebeu a politica de
  travamentos e regressao de velocidade.

## 2026-07-07

### Estado Base Registrado

- Projeto assumido como `TraderIA Novo`.
- App local rodando em `http://localhost:8532`.
- Runtime local mantido em `.traderia/`.
- GitHub usado para codigo, documentacao e governanca.

### Ajustes Operacionais Recentes

- Titulo principal alterado para `TraderIA Novo`.
- Fast boot deixou de ser tela principal.
- MT5 Forex deixou de atualizar por ciclo automatico bloqueante.
- Lab passou a rodar localmente na propria pasta `traderiaianovo`.
- Relatorios passaram a carregar auditoria local ao abrir e atualizar por botao.

### Validacoes Observadas

- Lab local retornou 8 pares e 16956 cenarios a partir do snapshot local.
- Relatorios retornaram 102 registros locais, 100 aceitos, 100 auditados,
  100 conferem e 0 divergencias.
- App respondeu `HTTP 200` em `localhost:8532` apos reinicios.

### Commits Relevantes

- `a0629a4` - Run TraderIAnovo Lab from local runtime
- `a39252e` - Load reports tab from local audit cache

## Politica

Novas entradas devem registrar:

- data;
- missao;
- arquivos alterados;
- validacao executada;
- commit gerado;
- pendencias.

## 2026-08-10 - Integracao visual e relatorios M13-M17

- Sintoma: a aba MT5 ainda declarava M1-M12 e Relatorios oferecia somente os
  filtros M1-M12, apesar de a familia Forex M13-M17 existir no motor.
- Correcao: seletor, avisos, rotulos curtos e blocos de entrada MT5 passaram a
  expor M13-M17; o grafico principal e as curvas individuais passaram a usar
  M1-M17.
- Auditoria: M13-M17 foram separados por ID operacional atual e universo dos
  17 pares Forex, impedindo mistura com os contratos historicos M13-M16.
- Validacao: compilacao aprovada, 16 testes focados aprovados e conferencia
  visual confirmou os cinco blocos na aba MT5 e os cinco filtros em Relatorios.
- Runtime: Streamlit reiniciado na porta 8532; health HTTP 200 confirmado.
- Seguranca: nenhuma ordem foi enviada ou modificada durante a correcao.

## 2026-08-05 - Modelos M8-M14 com saida dinamica protect-only

- Missao: criar sete variantes independentes de M1-M7 sem alterar os modelos
  fixos existentes.
- Implementacao:
  - M8->M1, M9->M2, M10->M3, M11->M4, M12->M5, M13->M6 e M14->M7;
  - entrada, Alpha, timeframe, SL inicial, TP e RR preservados integralmente;
  - politica pos-entrada `DYNAMIC_PROTECT_ONLY`;
  - protecao liberada somente depois de 1,50R;
  - `EARLY_EXIT` e `FULL_EXIT` bloqueados inclusive quando a chave global esta
    ativa;
  - resultado de entrada do modelo de origem reutilizado no ciclo, sem Lab
    pesado nem consulta MT5 adicional;
  - coexistencia A/B entre modelo fixo e sua variante dinamica, mantendo a
    deduplicacao da mesma variante no mesmo plano/candle.
- Superacao historica: IDs antigos M8-M22 permanecem no historico e aposentados
  para novas entradas; somente os novos IDs canonicos M8-M14 estao ativos.
- Validacao inicial: testes de mapa, identidade, paridade do plano e movimento
  de SL protect-only aprovados.
- Commit: pendente de solicitacao explicita.

## 2026-08-04 - Auditoria e reducao de memoria do runtime

- Sintoma: app lento apos permanecer aberto; processo da porta `8532` usava
  aproximadamente 1707,9 MB de RAM de trabalho e 1966,4 MB de memoria privada.
- Causa principal: cada sessao Streamlit mantinha uma `DashboardService`
  pesada, enquanto ciclos Forex, Robo Demo e agenda mantinham outras fachadas;
  o historico JSONL de execucao era convertido novamente por fachada.
- Correcao:
  - fachada visual compartilhada entre sessoes do mesmo processo;
  - cache process-local incremental de `mt5_demo_execution.jsonl`;
  - rejeicoes antigas compactadas em memoria, preservando contagem;
  - operacoes aceitas preservadas integralmente para auditoria e Position
    Manager;
  - ciclo Forex libera caches quando o Robo Demo assume a leitura;
  - aviso repetitivo do seletor operacional removido.
- Resultado apos reinicio e sessao completa: 366,7 MB de RAM de trabalho e
  564,3 MB privada; apos 35 segundos e varios ciclos, aumento de apenas 1,66 MB.
- Operacao preservada: health `200`, MT5 `CONNECTED`, Robo Demo `online` em
  `TODOS`, ciclo de 10 segundos e `BATCH_COMPLETED` confirmados.
- Guardiao atualizado: limite 1600 MB, checagem a cada 60 segundos e log
  saudavel a cada 10 minutos. A descoberta do processo usa diretamente o PID
  em `LISTENING` retornado por `netstat`, sem consulta CIM bloqueante. O guardiao
  exige tres falhas consecutivas de health e usa mutex por porta para impedir
  supervisores duplicados.
- Validacao: 3 testes do registro de runtime, 15 testes de persistencia, teste
  incremental do JSONL e 10 testes focados de ciclos/chaveamento passaram.
- Incidente durante validacao: Relatorio recebeu `PermissionError` ao gravar
  `.traderia/runtime/runtime_lock.json` sob concorrencia do OneDrive. A origem
  foi corrigida com lock process-local, escrita atomica, tres tentativas curtas
  e fallback sem stacktrace; o ultimo cache do Relatorio e preservado.
## 2026-08-03 - ALPHA017 experimental de reversao multiativos

- adicionada `ALPHA017_MULTI_CURRENCY_GRID_MEAN_REVERSION` ao Lab/Replay;
- entrada exige Bollinger, Z-Score, RSI, ADX baixo e ATR valido;
- Replay usa SL/TP substitutos de posicao unica e nao representa uma grade;
- Alpha permanece `RESEARCH_ONLY`, sem modelo operacional e sem envio MT5;
- documentados limites de correlacao, exposicao de cesta e progressao de lote.

## 2026-08-03 - Sublaboratorio Multi EA Trading

- Missao: extrair hipoteses de setup a partir do CSV/PDF publico, usando a
  primeira amostra aprovada de 5.000 candles por serie e incluindo ouro.
- Seguranca inicial:
  - restore package local `20260803_202301` criado;
  - branch `codex/multi-ea-trading-lab` criada;
  - tag local `restore-traderia-20260803-2023` preservada;
  - estado anterior consolidado no commit `604c6f3`.
- Implementacao:
  - motor puro `research/multi_ea_trading_lab.py`;
  - adapter isolado `infrastructure/research/multi_ea_local_data_adapter.py`;
  - caso de uso sob demanda e fachada `DashboardService`;
  - painel `Multi EA Trading` dentro do Lab;
  - banco XAUUSD separado do historico operacional;
  - guardrail `operational_eligible=False` no Trade Plan e nos seletores do Lab.
- Dados executados:
  - 322 posicoes fechadas e cinco eventos Balance;
  - 25.000 candles XAUUSD baixados em M1/M5/M15/M30/H1;
  - 40 series completas, 200.000 candles e cobertura de 212/322 posicoes;
  - banco operacional preservado com data de modificacao 2026-07-21.
- Resultado:
  - EMA 20/50 liderou somente no treino (0,1703) e ficou instavel no holdout
    (0,0333); nenhuma regra global foi identificada como o setup original;
  - melhor aproximacao parcial do ouro: M15, Z-Score 20/1,5 e RSI14
    25/75 ou 30/70, classificada como `HOLDOUT_INCONCLUSIVO` por ter apenas
    quatro gatilhos no holdout;
  - ALPHA017 estrita classificada como `NAO_SUPORTADA_PELA_AMOSTRA`.
- Validacao:
  - 51 testes focados de sublab, adapter, API, painel e Trade Plan passaram;
  - 17 testes especificos passaram novamente apos o hardening do ouro;
  - `scripts/run_critical_ci.py`: 152 testes passaram;
  - `git diff --check` sem erro.
- Revisao cientifica final:
  - selecao e ordenacao passaram a usar somente o treino cronologico;
  - score recalibrado contra baseline aleatorio de 50%;
  - download de ouro falha fechado se qualquer um dos cinco timeframes tiver
    menos de 5.000 candles unicos efetivamente persistidos;
  - painel passou a exibir cobertura detalhada por timeframe e separar score
    de treino, holdout e amostra completa;
  - bootstrap limpo disponivel por `TRADERIA_MULTI_EA_POSITIONS_CSV`.
- Pendencias:
  - confirmar o fuso do CSV antes de tratar a associacao temporal como forte;
  - baixar os dez ativos ainda sem historico se for necessaria cobertura maior;
  - nao inferir regras de saida, grade ou lote sem dados adicionais.

## 2026-08-06 - Correcao de travamento por ciclo MT5 na interface

- Sintoma: porta 8532 iniciava, mas `/_stcore/health` deixava de responder apos
  uma sessao web reconectar, mesmo com uso de memoria proximo de 225 MB.
- Causa: fallbacks de `_maybe_run_mt5_forex_auto_cycle()` e
  `_maybe_run_demo_robot_global_cycle()` podiam executar leitura MT5 ou o ciclo
  completo do Robo Demo dentro do rerender Streamlit.
- Correcao: ciclos automaticos permanecem nos threads de fundo; Forex, demais
  abas e fragmentos apenas consomem o snapshot compartilhado.
- Seguranca: nenhuma regra de entrada, stop, alvo, modelo ou envio foi alterada.
- Uma segunda origem foi encontrada no exportador visual, que consultava
  `positions_get()` diretamente, e na auditoria do Relatorio, que consultava
  sessao, saldo e historico no processo Streamlit.
- Candles, posicoes visuais e Relatorio passaram a usar processos externos com
  timeout; `TRADERIA_MT5_INPROCESS_ENABLED=1` continua disponivel para os
  componentes operacionais que exigem a sessao persistente.
- Validacao final: 11 sondas consecutivas da rota de saude responderam em
  73-974 ms durante mais de 80 segundos, com ciclo Forex de fundo e Relatorio
  ativos, app em aproximadamente 270 MB de RAM e execucao desativada.
- Testes focados: 48 verificacoes do M15/runtime e 13 do exportador/runtime
  passaram; compilacao dos modulos alterados e `git diff --check` sem erro.
- No modo operacional completo, `list_open_positions()` do Position Manager foi
  a ultima chamada nativa bloqueante identificada. Lista de posicoes,
  duplicidade, preco e candles recentes passaram para sonda externa fail-closed;
  modificacao de SL e envio Demo permaneceram no provider operacional.
- Validacao operacional final: seis sondas consecutivas responderam em 45-153
  ms depois da inicializacao, com aproximadamente 191 MB de RAM; estado do robo
  preservado online e ultimo ciclo `NO_SIGNAL`, sem ordem enviada nesse ciclo.
- Mais 85 testes do provider, Position Manager e M15 passaram apos o isolamento.

## 2026-08-06 - Auditoria de RAM e rastreabilidade do M15

- RAM do Streamlit cresceu de aproximadamente 152 MB para 474 MB em pouco mais
  de duas horas; uma sonda de Relatorio consumia cerca de 130 MB e concorria
  com as leituras operacionais do MT5.
- O log `mt5_demo_execution.jsonl` atingiu aproximadamente 19,6 MB; leitores
  que precisavam somente dos ultimos 2.000 registros carregavam o arquivo todo.
- Foi criado um gate unico para os subprocessos MT5. Relatorio e visual agora
  preservam cache quando o ciclo operacional ocupa o gate.
- Cache read-only de posicoes e horario foi alinhado ao ciclo de 10 segundos.
- Leituras de duplicidade e da interface passaram a usar cauda binaria limitada.
- O M15 passou a gravar `.traderia/model15_runtime_state.json` somente quando
  candle ou decisao mudam, registrando EMA20/50, gatilho, stop e motivo atual.
- O guard de RAM passa a reiniciar preventivamente o Streamlit em 900 MB,
  preservando o estado persistido do robo e do modelo selecionado.

## 2026-08-06 - Preservacao visual das posicoes e entrada M15

- A ausencia intermitente da Saida Teorica foi rastreada a uma dependencia do
  Relatorio completo: quando a sonda de historico cedia o gate ao ciclo
  operacional, a interface interpretava a falta temporaria de resposta como
  ausencia de posicao.
- A interface passou a complementar o Relatorio com uma leitura leve de
  `positions_get()`, mesclada por ticket e preservando modelo/plano auditado.
- Falha transitoria da sonda mantem a ultima lista valida; ela nao apaga mais
  as posicoes exibidas.
- O M15 permanece independente no XAUUSD/M5. Seu estado compacto permite que a
  UI mostre candle fechado, EMA20/50, gatilho e stop mesmo sem carregar candles
  pesados na sessao Streamlit.
- Validacao: 43 posicoes abertas recuperadas da conta Demo e classificadas por
  comentario `TraderIA M#`; 52 testes focados passaram.

## 2026-08-10 - Correcao do monitor M8-M12

- A tabela de indicadores rotulava M8-M12 como M1 e mostrava pares Forex/H1.
- Causa: ausencia dos casos M8-M12 no rotulo curto e uso indevido do adaptador
  generico do Lab para uma familia exclusiva XAUUSD/M5.
- M8-M12 passaram a consumir o mesmo avaliador XAUUSD/M5 usado pelo executor,
  com uma unica linha por modelo e indicadores especificos de cada setup.
- Validacao visual confirmou a sequencia M8, M9, M10, M11 e M12 em M5.
- Compilacao e 24 testes focados passaram; app local e URL publica permaneceram
  online, sem envio ou modificacao de ordens durante a correcao.

## 2026-08-10 - Supervisor de RAM integrado ao inicializador

## 2026-08-10 - Modelos Forex M13-M17

- M13/Setup A criado nos 17 pares Forex/M5;
- M14 adiciona ADX; M15 distÃ¢ncia/ATR; M16 inclinaÃ§Ã£o SMA50; M17 combina os trÃªs;
- entrada inicial a mercado, reentrada Stop, SL no pivÃ´ 2+2, sem TP e Full Exit
  RSI 70/30 ou inversÃ£o SMA foram preservados;
- buffer adaptado para um pip e estado isolado por modelo/par;
- identidades histÃ³ricas M13-M16 preservadas somente para auditoria.

## 2026-08-10 - Supervisor de RAM integrado ao inicializador

- Auditoria operacional encontrou o Streamlit saudavel, mas com aproximadamente
  1,44 GB de RAM e sem processo persistente do supervisor de RAM.
- O limite preventivo de 900 MB ja existia em
  `scripts/traderianovo_ram_guard.ps1`, mas o inicializador nao o mantinha ativo.
- `scripts/abrir_traderianovo.ps1` passou a iniciar uma unica instancia do
  supervisor sempre que o app estiver saudavel.
- Na primeira ativacao, o supervisor reiniciou somente o Streamlit e reduziu o
  consumo para aproximadamente 113 MB. MT5, posicoes e estado online do Robo
  Demo foram preservados.
- O comando de recuperacao do supervisor foi alinhado ao inicializador oficial:
  escuta apenas em `127.0.0.1`, desativa telemetria do navegador e deixa a
  publicacao exclusivamente sob responsabilidade do tunnel HTTPS.
- App local e endereco publico responderam com HTTP 200 apos a recuperacao; a
  leitura direta confirmou MT5 conectado, negociacao permitida e candles M1.
# 2026-08-11 - Substituicao do M3 por XAUUSD/M5 RSI14=50

- criado `MODELO_3_XAU_M5_RSI50_FLIP` com RSI14 fechado: BUY acima de 50 e
  SELL abaixo de 50;
- Full Exit da posicao quando o RSI fecha no lado oposto e nova entrada
  contraria somente no ciclo posterior ao fechamento;
- SL estrutural 0,01 alem do pivo M5 2+2, sem TP fixo;
- antigo `MODELO_3_LAB_ALL_FOREX_WINNERS` aposentado para novas entradas e
  preservado por ID nos historicos;
- plano, gates, Robo Demo, Provider, Position Manager, monitor e curvas
  discriminam o novo ID;
- nenhuma ordem foi enviada durante a implementacao e o runtime nao foi
  reiniciado enquanto o Robo Demo poderia estar armado.
## 2026-08-11 - Diagnostico MT5: timeout do conector nao e terminal offline

- Confirmado que `terminal64.exe` (PID 3848) permaneceu aberto e responsivo, enquanto a leitura externa read-only expirava.
- O painel agora diferencia `CONNECTOR_TIMEOUT`/`AGUARDANDO_DADOS_MT5` de `DISCONNECTED`/`OFFLINE`.
- O gate visual passou a informar `AGUARDA: conector MT5 sem leitura`; o envio continua bloqueado ate haver candles M5 atuais.
- Streamlit reiniciado isoladamente na porta 8532, saude HTTP 200; terminal MT5 e posicoes nao foram reiniciados nem alterados.
- Validacao: 129 testes focados aprovados (2 de diagnostico + 127 da familia M8-M17/executor/position manager).

## 2026-08-11 - Janela M5 incremental de 52 velas

- Corrigido o warm cache operacional M8-M17 para preservar 51 velas anteriores e solicitar somente `count=1` no ciclo normal.
- A vela recebida substitui a vela em formacao do mesmo horario ou entra como a nova vela; a mais antiga e descartada, mantendo exatamente 52.
- Cache persistido com fonte `LIVE` continua vivo apos reinicio e nao exige novo lote de 52.
- Download completo de 52 fica restrito ao primeiro carregamento, cache com menos de 52 ou recuperacao de lacuna temporal real.
- Validacao: 68 testes de market data/cache/modelos + 83 testes de executor e position manager aprovados.

## 2026-08-11 - Recuperacao autorizada do IPC MT5

- Usuario autorizou reinicio do terminal com posicoes abertas.
- Leitor externo e painel foram encerrados antes do terminal; MT5 fechou normalmente por `CloseMainWindow()` e reabriu na mesma instalacao.
- Conta `61551556`/`Pepperstone-Demo` reconectada; `initialize()` e `CopyRates(EURUSD, M5, count=1)` retornaram sucesso.
- Confirmadas 18 posicoes preservadas no servidor; nenhuma ordem foi criada, fechada ou modificada.
- Streamlit religado na porta 8532 com saude HTTP 200.

## 2026-08-11 - Auditoria operacional e ativacao exclusiva M8-M17

- Criado o chaveamento persistente `MODELOS_8_A_17`; ele avalia e permite
  novas entradas somente para M8-M12 em XAUUSD/M5 e M13-M17 nos 17 pares
  Forex/M5. M1-M7 ficaram fora da fila de novas entradas, sem interferir na
  gestao das posicoes antigas.
- Eliminada a coexistencia de duas instancias Streamlit na porta 8532. O
  supervisor passou a manter uma unica instancia oficial saudavel.
- Cache auditado com exatamente 52 velas M5 `LIVE` em todos os 18 mercados.
- Corrigida a deduplicacao do executor para considerar M8-M17 modelos
  independentes. Planos A-E que compartilham par, candle, entrada e stop podem
  manter uma posicao separada por modelo, preservando a auditoria comparativa.
- MT5 `61551556`/`Pepperstone-Demo` confirmado conectado e com AlgoTrading
  liberado. A ativacao ao vivo abriu somente comentarios M8-M15; M16-M17
  permaneceram corretamente bloqueados pelos filtros do candle atual.
- Confirmadas posicoes separadas M8, M9, M10, M11 e M12 no XAUUSD e saidas
  automaticas `TraderIA PM EXIT` nas posicoes Forex M13-M15.
- O estado de reentrada Forex deixou de herdar `symbol: XAUUSD`; cada arquivo
  M13-M17 agora persiste o par Forex auditado, inclusive os estados EURNZD ja
  existentes.
- Validacao: 7 testes focados do chaveamento/deduplicacao e 137 testes da
  familia M8-M17, cache, executor e runtime aprovados; mais 75 testes passaram
  apos a correcao do estado de reentrada por par.

## 2026-08-11 - Recuperacao preventiva de RAM do painel

- O processo Streamlit da porta 8532 consumia 860,2 MB de RAM de trabalho e
  1.072,8 MB de memoria privada; o Windows estava com 92,1% da RAM em uso.
- Foram encontradas cinco abas duplicadas do painel MT5 Forex. Quatro copias
  foram fechadas e uma unica sessao visual foi preservada.
- Somente o processo Streamlit foi reiniciado pelo supervisor oficial. O
  terminal MT5, a conta Demo, as posicoes, as ordens e o cache local nao foram
  alterados.
- Depois da reconexao e de varios ciclos visuais, o painel estabilizou em
  aproximadamente 361 MB de RAM de trabalho; a memoria livre do Windows subiu
  de 1,25 GB para 2,66 GB.
- Validacao: porta 8532 com HTTP 200, uma unica instancia oficial, supervisor
  de RAM ativo, terminal64 preservado e selecao operacional M8-M17 mantida.
# 2026-08-12 - Rollover vivo e entradas teoricas M23

- restauradas as tabelas individuais de entrada teorica M1-M22 abaixo do consolidado M23, reutilizando o mesmo snapshot;
- eliminada a falsa janela de rollover de uma hora causada pelo horario do candle H1 quando a sonda do servidor estava ocupada;
- preservado e extrapolado o ultimo horario MT5 valido entre leituras transitorias;
- mantida a rejeicao final `Market closed` no provider MT5 para instrumentos realmente fechados;
- validacao focada: 42 testes aprovados para Camada Tempo, Robo Demo e cesta M23.

# 2026-08-13 - Pico de lucro aberto preservado no historico

- adicionado rastreamento monotonicamente crescente do maior `profit` MT5 por
  ticket aberto;
- persistencia local leve em SQLite, sem chamada adicional ao MT5 e sem Lab;
- historico fechado e CSV passam a informar pico e horario observado;
- dados anteriores a implantacao permanecem `N/D`, sem estimativa artificial;
- testes cobrem crescimento, nao regressao, tickets independentes e preservacao
  do pico apos o fechamento.
- auditoria posterior identificou fechamentos entre ciclos cujo resultado final
  superava o ultimo pico amostrado; para tickets ja monitorados, o fechamento
  agora eleva o pico ao valor realizado, sem preencher operacoes antigas.
- o launcher passou a restaurar o terminal MT5 antes do Streamlit quando ambos
  nao voltarem automaticamente depois de uma reinicializacao do computador.

## 2026-08-13 - Reentrada XAU condicionada ao recuo estrutural M5

- preservadas integralmente a primeira entrada, filtros, SL, TP e saidas;
- SELL agora exige dois candles fechados com maxima/minima ascendentes antes de
  armar SELL STOP na minima do ultimo candle M5 fechado;
- BUY aplica a regra oposta e arma BUY STOP na maxima do ultimo candle fechado;
- regra compartilhada por M8-M12, derivados M18-M22 e copias dessas fontes no M23;
- reentrada em tendencia reta, sem recuo oposto, passou a falhar fechada.

## 2026-08-13 - TP estrutural XAU no M23 e sincronismo do relogio MT5

- confirmada janela deslizante com 200 velas M5 fechadas mais a atual;
- indicadores continuam usando somente candles fechados;
- expiracao de pendencias passou a comparar com `tick.time` do servidor MT5,
  eliminando mistura com o UTC da maquina;
- reentrada SELL do XAU permanece `SELL_STOP` na minima do ultimo M5 fechado
  apos correcao ascendente; BUY aplica a regra oposta;
- M23 usa ultimo fundo confirmado como TP do SELL e ultimo topo confirmado como
  TP do BUY; sem estrutura valida, a rota M23 aguarda;
- novo candle fechado pode substituir o gatilho pendente da mesma estrategia;
- apos Full Exit RSI50 de uma reentrada, o estado volta a aguardar nova correcao
  e nao retorna indevidamente para entrada inicial a mercado;
- Full Exit coletivo do M23 permanece em +US$1.000 liquidos.
# 2026-08-13 - M18-M22 com TP estrutural e Full Exit RSI50

- A primeira entrada de M18-M22 permanece sem TP.
- Reentrada BUY exige RSI14 fechado acima de 50 e recebe TP no ultimo topo M5
  confirmado antes da correcao; SELL exige RSI14 abaixo de 50 e recebe TP no
  ultimo fundo M5 confirmado antes da correcao.
- Reentrada BUY executa Full Exit na perda fechada do RSI50; SELL executa Full
  Exit na retomada fechada acima de 50. Inversao SMA20/SMA50 tambem encerra.
- M23 herda entrada, SL, TP estrutural e Full Exit da fonte, mantendo como regra
  adicional exclusiva a zeragem das posicoes M23 ao atingir US$ 1.000 na cesta.
- Ordem Stop nao executada vale por um candle M5 e e substituida no fechamento
  seguinte pelo novo extremo, sem manter gatilho antigo congelado.
- IDs operacionais M18-M22 foram preservados para compatibilidade com historico
  e posicoes; novos Alpha/Beta/fonte declaram explicitamente o alvo estrutural.

# 2026-08-13 - Reconciliacao obrigatoria do cache operacional M5

- auditoria encontrou cache persistido `LIVE` divergente do lote atual do MT5
  depois de periodo offline, inclusive com fechamentos parciais antigos;
- todo cache M5 restaurado passou a ser somente aquecimento e exige substituicao
  integral pelas 201 barras do terminal antes de liberar sinal operacional;
- o ciclo leve passou a ler a barra fechada anterior e a barra atual, corrigindo
  o fechamento definitivo sem recalcular Lab;
- lacuna, retorno fora de ordem ou cauda incompleta acionam recuperacao integral
  e mantem a entrada bloqueada ate a reconciliacao;
- adicionados testes de regressao para reinicio, fechamento parcial e retorno do
  MT5 apos lacuna de varios candles.

# 2026-08-13 - Fundacao da refatoracao segura

- criado ponto Git `restore-traderia-20260813-2217` e pacote local sanitizado;
- criado worktree isolado `C:\Users\evcab\TraderIAnovo_Refactor_Safe` na branch
  `codex/safe-refactor-foundation`, sem runtime local e sem envio de ordens;
- auditoria arquitetural passou a aceitar fontes Python com BOM UTF-8;
- manifesto reconciliado com servico e contratos publicos ja presentes;
- caminhos obrigatorios de governanca em `AGENTS.md` corrigidos;
- criado contrato de equivalencia e baseline documental para impedir mudancas
  silenciosas em Lab, ciclo leve, modelos, M23, Position Manager e MT5;
- nenhuma alteracao funcional foi aplicada ao app operacional.

# 2026-08-13 - Fechamento do escape de IDs historicos

- IDs historicos `MODELO_8_TREND_PULLBACK_H1_M5`,
  `MODELO_21_ESPELHO_M19` e `MODELO_22_ESPELHO_M9` passaram a ser rejeitados
  explicitamente antes do fallback por numero;
- a mesma defesa foi aplicada a familia historica
  `MODELO_8_DYNAMIC_EXIT_FROM_M1` ate `MODELO_14_DYNAMIC_EXIT_FROM_M7`;
- IDs canonicos atuais M8, M21 e M22 permanecem ativos e independentes;
- o reparo atua somente sobre novas ordens com identificador historico e nao
  altera posicoes existentes, sinais, SL, TP ou modelos canonicos.

# 2026-08-13 - Reconciliacao da janela operacional 200+1

- testes de dados MT5 passaram a refletir 200 candles fechados para indicadores
  e um candle atual em formacao, totalizando 201 registros no ciclo leve;
- fixtures de pesquisa passaram a usar horarios unicos e preservam a prova de
  5.000 velas no fluxo pesado sob demanda;
- o diagnostico considera valida a relacao configurado 200 / solicitado 201;
- nenhum calculo de indicador, sinal ou ordem foi alterado.

# 2026-08-13 - Gate deterministico da refatoracao segura

- criado `scripts/run_safe_refactor_gate.py`, sem conexao MT5, ambiente externo
  ou Lab pesado;
- a UI deixou de importar `sqlite3`; erros da prova de replay passam pela
  excecao `DashboardServiceError` da fachada;
- gate final: 314 testes e 381 subtestes aprovados em 209,61 segundos;
- divergencias historicas de pandas offline e SQLite direto na fachada foram
  documentadas para missoes isoladas, sem mudar trading ou persistencia.

# 2026-08-17 - Criacao operacional do M24

- criado `MODELO_24_XAU_RSI50_BASKET` para XAUUSD/M5 com fontes M8, M10 e M18-M22;
- entrada inicial passou a exigir micropivo 1+1, RSI14 cruzando 50 e fechamento
  acima/abaixo da SMA20; a SMA50 nao participa dessa entrada;
- preservadas duas reentradas: Stop estrutural e RSI50 a mercado com SMA20/50;
- reentrada RSI50 usa SL no candle anterior e trailing monotono por candle M5;
- TP individual foi removido de todas as rotas M24; cesta isolada encerra em
  +US$1.000 liquidos sem tocar M23 ou modelos diretos;
- seletor, provider, Position Manager, dashboard, relatorio e politica de IDs
  passaram a reconhecer M24;
- nenhuma ordem foi enviada durante implementacao ou testes.

# 2026-08-17 - Incidente no seletor operacional apos M24

- sintoma: a aba MT5 Forex interrompia a renderizacao com
  `StreamlitDuplicateElementKey` na chave
  `mt5_operational_model_checkbox_todos`;
- causa: a chave de qualquer ID sem numero reconhecido reutilizava o sufixo
  reservado de `Todos`; um processo vivo com a politica anterior ao M24 podia
  interpretar M24 como desconhecido;
- correcao: `Todos` passou a ser tratado explicitamente e IDs desconhecidos
  recebem sufixo normalizado do proprio identificador;
- prevencao: teste simula o M24 nao reconhecido por uma politica antiga e exige
  unicidade de todas as chaves do seletor;
- validacao: 3 testes direcionados e 188 testes do gate critico aprovados;
- impacto operacional: nenhuma selecao persistida, setup ou ordem foi alterada.

# 2026-08-17 - Aplicar M24 nao atualizava o texto

- sintoma: M24 aparecia marcado no formulario, mas o resumo, o aviso e o arquivo
  persistido continuavam indicando M23;
- causa: no fragmento periodico, a gravacao dependia do valor retornado pelo
  botao depois da renderizacao e podia ser perdida antes do rerender;
- correcao: a persistencia passou para o callback do `form_submit_button`,
  executado antes da nova renderizacao;
- prova: teste Streamlit real trocou M23 por M24, confirmou o resumo `M24`,
  confirmou o aviso `M24 ativo` e a ausencia de `M23 ativo` na mesma tela;
- validacao: 4 testes direcionados, 1 teste real de interface e 188 testes do
  gate critico aprovados;
- seguranca: estado operacional original foi restaurado apos o teste; nenhuma
  conexao ou ordem MT5 foi executada pela validacao.
- apos a validacao, a intencao original do usuario foi reaplicada: somente M24
  ficou selecionado; a interface confirmou M24 marcado, M23 desmarcado, aviso
  `M24 ativo` presente e aviso `M23 ativo` ausente.

# 2026-08-17 - Tipo de entrada visivel em negociacao

- adicionada a coluna `Tipo de entrada` imediatamente antes de `Alvo` na tabela
  compacta de operacoes abertas;
- classificacao usa primeiro o papel persistido no snapshot do plano, incluindo
  `m24_entry_role=INITIAL`, `REENTRY` ou `STRUCTURAL_REENTRY`;
- valores visuais sao `PRINCIPAL`, `REENTRADA` e `N/D` quando nao ha prova;
- leitura do snapshot operacional atual confirmou a posicao M24 aberta como
  `REENTRADA`;
- gate critico: 188 testes aprovados;
- nenhuma regra de entrada, saida, cesta, stop, alvo ou envio foi modificada.

# 2026-08-17 - SL das reentradas M24 no micro pivo

- reentrada Stop estrutural deixou de herdar o pivo 2+2 da fonte;
- reentrada RSI50 a mercado deixou de usar o extremo do candle anterior;
- as duas reentradas agora exigem microfundo 1+1 no BUY ou microtopo 1+1 no
  SELL, confirmado nos ultimos cinco candles M5 fechados;
- sem micro pivo valido, a reentrada permanece bloqueada e informa a causa real;
- o Position Manager reconhece explicitamente as variantes M24 e so move o SL
  para um novo micro pivo mais favoravel, inclusive em contratos M24 existentes;
- validacao: 53 testes direcionados e 188 testes do gate critico aprovados;
- testes usaram provider local; nenhuma ordem, fechamento ou alteracao MT5 real
  foi executada.

# 2026-08-17 - Primeira reentrada M24 ignorada apos RSI extremo

- Full Exit BUY confirmado no retorno do RSI de 70 para baixo passa a armar o
  descarte da primeira reentrada BUY;
- Full Exit SELL confirmado no retorno do RSI de 30 para cima aplica a mesma
  regra para a primeira reentrada SELL;
- o estado e isolado por fonte M24 e direcao;
- reavaliacoes de 10 segundos na mesma vela usam a mesma chave e permanecem
  bloqueadas; somente uma nova oportunidade valida em outra vela M5 e liberada;
- a trava cobre reentrada Stop estrutural e reentrada RSI50 a mercado, sem
  alterar entrada principal, inversao SMA ou Full Exit da cesta;
- validacao: 56 testes direcionados e 188 testes do gate critico aprovados;
- nenhuma operacao MT5 real foi enviada, fechada ou modificada nos testes.

# 2026-08-17 - Entrada inicial mantida e reentrada pendente M24

- entrada inicial passou a memorizar separadamente o cruzamento do preco na
  SMA20 e do RSI14 no nivel 50; os dois podem ocorrer em velas M5 diferentes;
- a entrada so e liberada quando ambos permanecem do mesmo lado na direcao do
  sinal, com SL no micro pivo anterior mais proximo;
- reentrada deixou de exigir novo cruzamento e passou a gerar BUY_STOP/SELL_STOP
  na maxima/minima do ultimo M5 quando preco e RSI permanecem alinhados;
- a pendente usa SL no micro pivo 1+1 anterior mais proximo e continua sujeita
  ao descarte da primeira oportunidade depois do Full Exit RSI 70/30;
- escrita atomica do estado M24 passou a repetir bloqueios curtos do
  Windows/OneDrive, corrigindo o diagnostico intermitente `WinError 5`;
- corrigida a barreira que interrompia o ciclo no plano-base H1 antes de o M24
  materializar seu proprio plano M5; esse era o motivo de o sinal tecnico estar
  pronto sem produzir candidato operacional;
- corrigida a leitura do objeto `Candle` canonico: o runtime fornece
  `fechamento/maxima/minima/data`, enquanto o avaliador aceitava somente os
  aliases tecnicos em ingles e retornava `M24_DADOS_INVALIDOS`;
- prova operacional com provider local materializou uma ordem M24/M8 BUY, sem
  tocar no MT5;
- auditoria do primeiro ciclo real identificou que o plano XAU ainda era
  percorrido sobre linhas de outros pares; o provider rejeitou essas tentativas
  e nenhuma ordem nao-XAU foi aceita;
- adicionada trava antes da materializacao: M24 opera somente a linha XAUUSD;
- depois das correcoes, o ciclo Demo aceitou M24/M8 BUY em XAUUSD com entrada
  4417,64, SL 4416,53 e TP 0.0;
- o Position Manager fechou essa entrada 21 segundos depois por
  `M8_EXIT_INVERSAO_SMA_BUY`, pois SMA20 ainda estava abaixo da SMA50; esse Full
  Exit foi mantido por fazer parte da saida inicial solicitada;
- no ciclo seguinte, a reentrada foi confirmada no book como BUY_STOP M24/M8 em
  4418,17, SL 4416,53 e TP 0.0, sem posicao aberta naquele instante;
- validacao final: 77 testes direcionados e 188 testes criticos;
- nenhuma operacao MT5 real foi enviada, fechada ou modificada nos testes.
# 2026-08-17 - Limite simultaneo M24 por papel

- M24 passou a permitir somente uma posicao `INITIAL` e uma `REENTRY` abertas;
- a defesa foi colocada no provider, antes do envio ao MT5;
- comentarios novos identificam o papel e tickets legados usam o log local;
- a Saida Teorica deixou de rotular `ALPHA001 / TREND_MOMENTUM` legado como M24
  apenas porque M24 estava selecionado na tela.
# 2026-08-17 - M24 reentrada movel e INITIAL alternada

- A reentrada M24 agora exige correcao M5, usa RSI14 50-70 no BUY e 30-50 no SELL.
- A ordem pendente caminha para o extremo de cada novo M5 fechado depois da correcao.
- A entrada INITIAL passou a alternar globalmente BUY/SELL; o mesmo lado gera REENTRY.
- Estado persistente preserva a alternancia entre ciclos e reinicios.

# 2026-08-17 - Reparo do descarte da primeira reentrada M24

- a auditoria real encontrou Full Exit RSI 70/30 executado sem o marcador
  `skip_first_reentry_after_extreme` no estado persistente;
- causa: o Position Manager reconhecia o M24 somente pelo `operational_model`,
  mas o snapshot da ordem podia preservar M8/M10/M18-M22 como modelo-fonte;
- o M24 agora tambem e identificado por `ALPHA024`, politica de saida e
  parametros contratuais, inclusive na decisao e apos o fechamento aceito;
- o status sem trava pendente deixou de afirmar incorretamente que a segunda
  oportunidade havia sido liberada;
- teste de regressao reproduz o snapshot M24 reconstruido como M8.
- o inicializador oficial tambem foi corrigido para tratar timeout de saude
  local/publica como indisponibilidade recuperavel, permitindo limpar a porta
  travada e reiniciar Streamlit e Cloudflare em vez de abortar o atalho.

# 2026-08-17 - Transicao M24 sem hedge entre INITIAL e REENTRY

- a venda `INITIAL` M24 foi confirmada como correta; o conflito veio de
  reentradas BUY pendentes do movimento anterior;
- o provider passou a bloquear qualquer posicao M24 no lado oposto antes do
  novo envio, preservando a `INITIAL` para o ciclo posterior ao encerramento;
- pendencias M24 do lado anterior sao canceladas na mudanca de direcao;
- somente uma `REENTRY` pendente global e permitida entre todas as fontes M24;
- testes cobrem posicao oposta, pendencia oposta e concorrencia entre fontes.

# 2026-08-17 - Remocao da saida SMA20/SMA50 residual no M24

- auditoria do MT5 confirmou que a aparente compra apos uma SELL era o negocio
  de fechamento da venda, e nao nova posicao BUY;
- a SELL `360156043` abriu com preco abaixo da SMA20, mas foi fechada 13 segundos
  depois por `M8_EXIT_INVERSAO_SMA_SELL`, criterio antigo SMA20/SMA50;
- M24 INITIAL e REENTRY agora desabilitam integralmente a saida por relacao
  SMA20/SMA50; a direcao continua baseada no preco contra SMA20;
- Full Exits por RSI e o alvo financeiro da cesta permanecem ativos;
- modelos-fonte operados fora do M24 nao foram alterados.

# 2026-08-17 - TP estrutural nas reentradas M24

- a entrada `INITIAL` permanece sem TP individual;
- a reentrada BUY usa o topo anterior a correcao e a SELL usa o fundo anterior;
- o SL permanece no microfundo/microtopo confirmado e nunca e afrouxado;
- alvo ausente ou no lado incorreto bloqueia o plano antes do provider;
- o provider envia TP apenas para `REENTRY` M24 com contrato valido;
- a primeira oportunidade depois do Full Exit RSI 70/30 continua descartada;
- a cesta M24 continua com Full Exit financeiro em +US$1.000.

# 2026-08-17 - Identificacao do modelo real na Saida Teorica

- variantes M23/M24 com sufixo `SOURCE_M<n>` passaram a ser reconhecidas como
  modelos gravados na ordem;
- a tabela nao herda mais o seletor atual para uma posicao aberta de outro
  modelo;
- modelo, Alpha e setup de entrada agora permanecem vinculados ao ticket real;
- a correcao e apenas de leitura e nao altera a posicao aberta no MT5.
# 2026-08-17 - Tipo de entrada na Saida Teorica MT5

- A tabela `Saida Teorica MT5` passou a mostrar `Tipo entrada` como `PRINCIPAL` ou `REENTRADA`.
- A classificacao reutiliza o contrato persistido da ordem e nao adiciona nova leitura do MT5 ao ciclo leve.
# 2026-08-18 - Volume operacional por papel no M24

- Entrada `PRINCIPAL/INITIAL` do M24 usa `0,20` lote.
- Entrada `REENTRADA/REENTRY` do M24 usa `0,10` lote.
- O papel e o volume executado ficam persistidos no snapshot da ordem; os demais modelos preservam o volume anterior.
# 2026-08-18 - Reentrada M24 por vela fechada e transicao TP para Full Exit

- A pendencia M24 passa a usar o extremo da ultima vela M5 fechada e e reposicionada a cada novo fechamento.
- O SL inicial da reentrada usa o extremo oposto da mesma vela, com folga de `0,01` no XAUUSD.
- SELL exige RSI14 entre `30 e 50`; BUY exige RSI14 entre `50 e 70`.
- Ao atingir RSI extremo (`SELL <= 30`; `BUY >= 70`), o Position Manager remove o TP estrutural e preserva a posicao para o Full Exit confirmado no retorno do RSI.
- Auditoria operacional: a pendencia `360208525` expirou normalmente as `06:00` do servidor MT5; nao foi cancelada manualmente.
- A porta generica de alteracao de SL passou a inicializar o MT5 antes de localizar o ticket, evitando falso `posicao nao encontrada`.
## 2026-08-18 - M24: TP da reentrada no fechamento do candle estrutural

- A reentrada continua localizando o candle que formou o topo anterior no BUY
  ou o fundo anterior no SELL.
- O TP passa a usar o fechamento desse candle, em vez da maxima/minima.
- Gatilho pendente, SL da vela de entrada e Full Exit por RSI permanecem iguais.
## 2026-08-18 - M24: filtro absoluto de distancia SMA20/SMA50

- Entrada inicial e reentrada passam a exigir distancia minima de `0,25 ATR14`.
- Formula: `abs(SMA20 - SMA50) / ATR14`.
- O sinal da diferenca e ignorado: a distancia nao interfere na direcao propria
  do M24, servindo apenas como filtro de separacao das medias.
# 2026-08-18 - TP estrutural M24/M25 no fechamento do fundo principal

- auditoria do historico MT5 encontrou alvo legado em `4394,18`, coincidente
  com a minima da vela M5 cujo fechamento era `4395,07`;
- removida a selecao do menor/maior extremo das cinco velas recentes;
- M24 e M25 agora procuram o ultimo topo/fundo principal confirmado 2+2 na
  janela de ate 200 velas e enviam como TP exclusivamente o fechamento da vela
  estrutural;
- testes impedem regressao para a maxima/minima e comprovam a busca alem das
  cinco velas mais recentes.
# 2026-08-18 - Remocao de filtros contaminantes das fontes M24

- auditoria confirmou que o roteamento M24 reaplicava filtros ADX e inclinacao
  da SMA50 pertencentes a M19/M21/M22;
- as fontes M8, M10 e M18-M22 agora servem somente como identidade e auditoria;
- todas as variantes M24 usam o mesmo contrato, cujo unico filtro adicional e
  `abs(SMA20-SMA50)/ATR14 >= 0,25`;
- teste impede que o avaliador de filtros da fonte volte a participar do M24.
# 2026-08-18 - Tabela de contrato M24 alinhada ao executor

- removida da tabela MT5 a antiga `Reentrada 2` a mercado, inexistente no
  contrato operacional atual;
- a entrada inicial agora descreve os cruzamentos confirmados de preco/SMA20 e
  RSI14/50, que podem ocorrer em velas M5 diferentes, mais o micro-pivo 1+1;
- a unica reentrada exibida passa a ser a pendente no extremo do ultimo M5
  fechado, apos correcao e faixa RSI valida;
- SL, TP estrutural, saidas individuais e Full Exit financeiro de US$ 1.000
  ficam explicitados sem alterar calculo, ordem ou gerenciamento no MT5.
# 2026-08-18 - M24 transformado em modelo autonomo

- O runtime deixou de multiplicar o mesmo sinal XAUUSD/M5 pelas fontes M8,
  M10 e M18-M22.
- Novas decisoes usam uma unica identidade `MODELO_24_XAU_RSI50_BASKET`, uma
  unica candidata por ciclo e o estado `M24_PROPRIO`.
- SMA20, SMA50, RSI14, ATR14, distancia minima de 0,25 ATR, volumes, SL, TP e
  Full Exit de +US$1.000 foram preservados.
- Variantes e comentarios antigos `SOURCE_M<n>`/`M24 S<n>` continuam
  reconhecidos para historico e Position Manager.
# 2026-08-18 - M24 inicial sem gate de micro-pivo

- A entrada inicial do M24 deixou de exigir microfundo/microtopo 1+1.
- O gatilho inicial permanece baseado nos cruzamentos confirmados de preco/SMA20
  e RSI14/50, mantendo o filtro de distancia absoluta SMA20/SMA50 em ATR.
- O SL inicial passa a usar o extremo do candle M5 que cruzou a SMA20 mais
  `0,01` de protecao, sem transformar esse extremo em novo gate de entrada.
- Corrigido o roteamento autonomo: o M24 agora normaliza o envelope do ciclo
  para XAUUSD/M5 e produz somente um candidato por ciclo, independentemente da
  primeira linha recebida do monitor Forex.
- O M24 voltou a integrar explicitamente o aquecimento e a atualizacao da janela
  deslizante XAUUSD/M5; a separacao das fontes antigas nao deixa mais o cache
  operacional congelado.
- A janela operacional permanece em 201 registros: 200 M5 fechados para os
  indicadores e o candle corrente separado, substituindo o mais antigo a cada
  novo fechamento.
- O estado do ciclo passou a priorizar o diagnostico M24, impedindo que o WAIT
  generico do ultimo par H1 esconda o bloqueio real de distancia, RSI, preco ou
  pendencia.
- A entrada `INITIAL` do M24 passou a mover o SL pelos microfundos 1+1
  confirmados no BUY e microtopos 1+1 no SELL, com margem de `0,01`, somente a
  favor e sem afrouxar o risco.
- A tabela teorica M24 passou a mostrar `Envio` depois de `Timeframe` e o motivo
  completo do ultimo ciclo, reutilizando o estado de fundo sem nova leitura MT5.
# 2026-08-18 - M24: inversao RSI50 e validacao da troca de lado

- Auditada a venda XAUUSD encerrada pelo Position Manager no cruzamento do
  RSI14 para cima de 50.
- Corrigido o alcance da regra: o Full Exit por inversao RSI50 agora protege
  tanto posicoes iniciais quanto reentradas do M24/M25.
- Corrigido o validador Demo que rejeitava indevidamente a entrada inicial M24
  sem TP/RR, embora esse seja o contrato operacional do modelo.
- A entrada oposta somente e enviada em ciclo posterior ao fechamento, quando
  o novo gatilho M24 permanece valido.

- Corrigida a referencia do TP das reentradas: o alvo passa a usar o fechamento
  do microtopo/microfundo 1+1 mais recente, em vez de um pivo principal 2+2
  antigo.

# 2026-08-18 - M24: volume e protecao SMA20 da entrada inicial

- A entrada `INITIAL` continua limitada a uma vez por lado e preserva o alvo
  vigente do modelo.
- O SL nasce um pip alem do microfundo 1+1 no BUY ou do microtopo 1+1 no SELL.
- Depois de dois candles M5 fechados consecutivos acima da SMA20 no BUY ou
  abaixo da SMA20 no SELL, o Position Manager passa a usar a SMA20 como
  candidato de SL, sempre sem afrouxar o stop e sem atravessar o preco atual.
- A `REENTRY` permanece protegida pelos micro-pivos 1+1 mais recentes com
  margem de um pip; ela nao foi migrada para o trailing SMA20.
- Novas ordens M24 usam `0,30` lote na `INITIAL` e `0,20` lote na `REENTRY`.
- Validacao focada: 117 testes e 2 subtestes aprovados.
# 2026-08-19 - Regra sequencial de reentradas M24 consolidada

- confirmado que o M24 aceita varias reentradas ao longo da mesma perna;
- mantida a trava de somente uma posicao `REENTRY` aberta por vez;
- uma nova rodada e liberada quando a anterior encerra e surge uma oportunidade
  valida em novo candle;
- mantidas a pendencia unica por rodada e a idempotencia do mesmo sinal/candle;
- adicionado teste de regressao para bloqueio simultaneo e liberacao apos o
  encerramento da reentrada anterior.

# 2026-08-19 - M24 validado no runtime local

- M24 selecionado e robo Demo confirmado em `ARMED_WAITING` no ciclo leve;
- MT5 Pepperstone-Demo `61551556` conectado, com negociacao por Expert
  permitida;
- setup aguardando corretamente uma correcao M5 antes da reentrada, sem
  posicao aberta ou ordem pendente no momento da auditoria;
- estado legado foi normalizado e regravado com versao/fingerprint canonicos;
- nenhuma ordem foi aberta, fechada, cancelada ou modificada na validacao.
## 2026-08-19 - M24 INITIAL e CONTINUATION com alvo de 7,50 pontos

- TP fixo da `INITIAL` alterado de `0,25` para `7,50` pontos e TP fixo da
  `CONTINUATION` alterado de `0,13` para `7,50` pontos no preco do XAUUSD;
- ambas usam `preco executavel + 7,50` no BUY e `preco executavel - 7,50` no SELL;
- volume, SL, gatilho, saidas RSI e demais regras do M24 permanecem inalterados.
## 2026-08-19 - M24 INITIAL com SL e trailing por micro-pivo

- BUY `INITIAL` nasce um pip abaixo do microfundo 1+1 confirmado anterior;
- SELL `INITIAL` nasce um pip acima do microtopo 1+1 confirmado anterior;
- cada novo micro-pivo confirmado move o SL somente a favor ate o TP;
- trailing SMA20 foi removido da `INITIAL`; TP de `7,50` pontos foi preservado.
## 2026-08-20 - Lado das ordens pendentes na Saida Teorica

- Corrigida na origem a traducao dos tipos MT5 `BUY/SELL LIMIT`, `BUY/SELL STOP`
  e `BUY/SELL STOP LIMIT`.
- As ordens pendentes permanecem visiveis e deixam de apresentar lado `N/D`;
  a tela preserva os nomes operacionais `BUY STOP` e `SELL STOP`.
- O mapeamento ampliado vale somente para ordens; negocios `DEAL` preservam o
  contrato anterior para nao confundir eventos financeiros com trades.
- Nenhuma regra de trading, envio ou cancelamento de ordem foi alterada.

## 2026-08-25 - Criacao do M26 Smart Money XAUUSD/M5

- criado modelo independente `MODELO_26_XAU_M5_SMART_MONEY`, sem alterar M25;
- implementados os gates estrutura 2+2, varredura, BOS/deslocamento, FVG,
  Order Block e reteste;
- materializados entrada a mercado, SL estrutural, TP com RR minimo 2 e lote
  Demo de `0,10`;
- integrado ao seletor, snapshot compartilhado, Entrada Teorica, Saida Teorica,
  historico, Robot Service e provider;
- preservados candle atual fora da decisao, conta Real bloqueada e ausencia de
  ativacao automatica.
- o gate critico encontrou o snapshot da API do seletor desatualizado desde a
  inclusao anterior de `basket_models`; o teste foi sincronizado com a
  assinatura publica ja vigente, sem alterar comportamento.
## 2026-08-25 - M26 com reentradas independentes e saida por rota

- M26 voltou a operar `XAUUSD/M5` com SMA20/SMA50 e RSI14.
- Reentradas nao dependem de entrada inicial anterior.
- Uma vela de recuo usa ordem Stop sem TP e Full Exit por duas velas contrarias.
- Duas velas de recuo usam ordem Stop e TP no topo/fundo estrutural confirmado.
- A rota e gravada no Trade Plan e consumida pelo Position Manager.
- M8 permaneceu inalterado; lote M26 segue em `0,01` e conta Real bloqueada.

## 2026-08-26 - Gate de exaustao BUY nas reentradas M23

- auditadas 314 reentradas XAU/M5 M23 encerradas, agrupadas tambem em 73 sinais
  unicos para evitar inflacao por copias simultaneas;
- reentradas BUY entre o cruzamento do RSI14 acima de 70 e o retorno abaixo de
  50 somaram `-US$536,90`, enquanto as SELL equivalentes permaneceram positivas;
- novas reentradas BUY M23 passam a falhar fechadas nessa janela;
- SELL, modelos-fonte, posicoes abertas, SL/TP e Full Exit da cesta permanecem
  inalterados;
- o gate reutiliza o cache M5 do ciclo e nao acrescenta consulta ao MT5.

## 2026-08-26 - M26 exaustao nao pode ser bloqueada por falha da sonda

- confirmado SELL de exaustao XAUUSD/M5 pronto e robÃ´ online;
- identificada rejeicao anterior ao provider causada por falha transitoria da
  leitura externa, apresentada incorretamente como posicao duplicada;
- M26 agora deixa o provider atomico decidir ocupacao e duplicidade;
- comentarios `M26 CONT`, `M26 LAT` e `M26 EXH` passaram a distinguir as tres
  rotas no gate de posicoes;
- SL de exaustao validado na extremidade da ultima vela fechada anterior a
  entrada a mercado;
- validacao: 140 testes do M26, DemoExecutionService e provider aprovados.
## 2026-08-26 - M26 exaustao por retorno do RSI e SL estrutural

- BUY de exaustao passa a entrar a mercado no cruzamento do RSI14 de baixo para
  cima de 30; SELL usa o espelho no cruzamento de cima para baixo de 70.
- O SL inicial usa a minima/maxima do candle fechado do sinal.
- Ate o Full Exit, o Position Manager acompanha cada microfundo do BUY ou
  microtopo do SELL confirmado e move o SL somente para um nivel mais protetivo.
- Full Exit ocorre no retorno de 50 apos sua conquista ou no retorno de 70/30
  apos o extremo correspondente ter sido atingido.
- O provider permanece como autoridade atomica de duplicidade por rota; falha
  transitoria da sonda externa nao bloqueia EXHAUSTION como falsa duplicidade.
- Testes de regressao cobrem entrada BUY/SELL, os dois Full Exits e trailing
  estrutural espelhado.

## 2026-08-26 - M26 continuidade com retorno do RSI e trailing por pausa

- Mantido o Full Exit por dois candles M5 consecutivos contra a posicao.
- BUY tambem encerra quando o RSI14 supera 70 e retorna abaixo de 70; SELL usa
  o espelho ao perder 30 e retornar acima de 30.
- O trailing deixa de observar somente os dois ultimos candles e passa a usar
  a pausa de continuidade confirmada mais recente desde a entrada.
- Cada novo fundo do BUY ou topo do SELL gera candidato de SL; a protecao
  monotona do Position Manager impede qualquer afastamento do stop.
- Contrato promovido para `M26_CANDLE_SEQUENCE_V20_20260826`.

## 2026-08-26 - Refatoracao da identidade das rotas M26

- auditado um `BUY_STOP` de continuidade pronto no fechamento M5, cujo preco
  foi rompido no candle seguinte, sem tentativa registrada no provider;
- causa-raiz: o Robot Service deduplicava pelo modelo inteiro e permitia que
  outra rota M26 consumisse o mesmo candle antes da continuidade;
- `CONTINUATION`, `LATERALIZATION` e `EXHAUSTION` agora transportam identidade
  propria do Trade Plan ao robÃ´ e usam controle de candle independente;
- adicionada validacao central de entrada, SL, tipo de ordem e TP estrutural
  antes da materializacao do plano;
- nenhuma regra de mercado ou conta Real foi habilitada;
- contrato promovido para `M26_CANDLE_SEQUENCE_V21_20260826`.

## 2026-08-27 - M26: sinal visivel sem envio e instancia Streamlit duplicada

- reproduzido `SELL CONTINUATION` em `XAUUSD/M5`, com gatilho `4624,62`, SL
  `4627,51` e RSI14 `44,86`; o candle seguinte rompeu o gatilho, mas nao houve
  tentativa correspondente no log do provider;
- causa-raiz: dois processos Streamlit escutavam simultaneamente a porta
  `8532`, dividindo snapshot, deduplicacao e ciclo operacional em memorias
  diferentes;
- o guardiao de RAM agora identifica os proprietarios da porta, preserva a
  instancia oficial e encerra listeners adicionais do mesmo app;
- a rota de continuidade M26 permanece valida por um ciclo depois do rompimento
  confirmado; nesse caso o provider converte a ordem Stop ja atravessada em
  execucao a mercado, mantendo preflight atomico e bloqueio de duplicidade;
- o sinal historico perdido nao foi reenviado manualmente nem houve alteracao
  de posicao; validacao focada do M26: `41 passed`.

## 2026-08-27 - M26 deixa de sofrer bloqueio duplicado de regime

- Apos eliminar a instancia Streamlit duplicada, foi reproduzido outro caminho
  em que a continuidade M26 estava pronta, mas nenhuma tentativa chegava ao
  provider.
- Causa-raiz: o Robot Service reaplicava o regime legado depois de o adaptador
  canonico M26 ja ter validado sua propria sequencia de candles e RSI.
- M26 agora ignora somente essa segunda validacao de regime. Selecao
  operacional, horario, Trade Plan, duplicidade, posicao, SL/TP e provider MT5
  permanecem ativos.
- Validacao automatizada: `177 passed, 2 subtests passed` no conjunto do M26,
  Robot Service, DemoExecutionService e provider.
- Prova operacional Demo: no primeiro sinal valido apos o reinicio, o MT5
  aceitou `SELL STOP 4616,09`, SL `4620,41`, lote `0,01`, ticket `367179500`,
  comentario `TraderIA M26 CONT`. O gatilho nao foi rompido e a pendencia
  expirou no candle seguinte sem entrada a mercado, conforme o contrato.
- No sinal valido seguinte, o MT5 aceitou `SELL STOP 4618,42`, SL `4621,68`,
  lote `0,01`, ticket `367184020`; o rompimento ocorreu as `02:23:13` BRT e a
  pendencia virou posicao SELL com o mesmo ticket e comentario
  `TraderIA M26 CONT`.

## 2026-08-27 - Remocao do filtro adicional de exaustao do M23

- removido o gate exclusivo que bloqueava reentradas BUY XAU da cesta entre o
  cruzamento do RSI14 acima de 70 e o retorno abaixo de 50;
- o M23 volta a preservar integralmente a decisao de entrada de cada fonte;
- SL, TP, saidas nativas, deduplicacao, selecao operacional e Full Exit de
  +US$1.000 da cesta permanecem inalterados;
- o runtime deixa de recalcular RSI apenas para esse bloqueio adicional.

## 2026-08-27 - Replay/M28 protegido contra reruns concorrentes

- corrigido `RuntimeError: deque mutated during iteration` durante o Replay
  Maximum do Pattern Miner;
- causa-raiz: reset/processamento de lote podiam sobrepor a mutacao do estado
  causal em reruns ou sessoes Streamlit concorrentes;
- carga, start/pause/resume, reset, lote, Replay completo, cache e leitura de
  estado agora usam uma trava reentrante; a contagem usa snapshot imutavel dos
  tokens;
- teste de regressao concorrente adicionado;
- validacao real concluida com `99.999` candles, `300` candidatos e status
  `FINISHED`; bateria focada: `27 passed`.
- `Start` em velocidade Maximum agora restaura automaticamente cache validado
  pelo hash; quando precisa recalcular, avanca em lotes de 5.000 candles com
  progresso visivel e indicacao separada da etapa de mineracao/auditoria.

## 2026-08-28 - M28 reconhece e seleciona setup no mercado ao vivo

- a aba Replay restaura automaticamente o cache validado uma vez por sessao;
- 12 contratos passaram os gates e foram autorizados em Shadow: 9 BUY e os 3
  SELL disponiveis com ocorrencias, score, Validation e OOS positivos;
- o runtime M28 reutiliza o cache compartilhado XAUUSD/M5 e processa somente
  candles fechados novos, sem segunda leitura do MT5;
- maquinas de estado acompanham os contratos simultaneamente e o seletor
  escolhe a conclusao mais forte por score, Validation, OOS e amostra;
- setup vivo, direcao, confianca, horario e motivo da troca aparecem no Replay;
- Pattern Miner e M28 continuam sem dependencia de provider/executor e nao
  enviam ordens; a saida continua sendo SignalCandidate auditavel em Shadow;
- regressao focada cobre prioridade adaptativa e deduplicacao do mesmo candle.
# 2026-08-28 - M28 adaptativo operacional em MT5 Demo

- M28 promovido de monitor Shadow para modelo selecionavel no chaveamento.
- A ocorrencia causal escolhida ao vivo agora materializa entrada, SL e TP em
  Trade Plan rastreavel e segue o `MT5DemoRobotService`.
- Volume contratual fixado em `0.04` lote.
- Idempotencia baseada em `pattern_occurrence_id`, candle e versao do plano.
- Removida a reaplicacao do regime legado sobre o padrao ja validado.
- M28 permanece fora da cesta M23 e conta Real continua bloqueada.

## 2026-08-28 - Replay multiativo e M28 em 19 mercados

- Replay passou a exibir 19 analises independentes, uma por ativo, com dataset,
  cache, resumo, ranking, validacao e OOS isolados.
- Foram executados sequencialmente 19 replays Maximum de 99.999 candles cada,
  totalizando 1.899.981 candles fechados, sem paralelismo.
- Cada ativo produziu 100 itens no ranking; 12 contratos passaram os gates por
  mercado, exceto BTCUSD com 11, totalizando 227 contratos M28 Demo ativos.
- O runtime M28 deixou de ser fixo em XAUUSD e agora possui uma maquina leve por
  ativo/M5; candle, selecao e SignalCandidate nao atravessam mercados.
- O volume permanece fixo em 0,04 lote, a conta Real continua bloqueada e o
  runtime somente atualiza os mercados quando M28 estiver selecionado.
- Duplicidades antigas do registro XAU foram desativadas; validacao final:
  19 mercados ativos e 19 testes focados aprovados.

## 2026-08-28 - Correcao de falso MT5 offline e reinicio por RAM

- a sonda direta confirmou terminal Pepperstone Demo conectado, negociacao
  permitida e candles disponiveis enquanto a tela mostrava `MT5 OFFLINE`;
- a leitura de 19 pares no mesmo timeframe passou de sondas externas por par
  para um unico lote, reduzindo a leitura principal de aproximadamente 39,2
  segundos para cerca de 1,17 segundo;
- o snapshot primario online passou a ser publicado antes do aquecimento dos
  timeframes suplementares;
- o Position Manager deixou de materializar todo o arquivo
  `.traderia/mt5_demo_execution.jsonl` de aproximadamente 52 MB a cada ciclo;
  agora percorre o log do fim para o inicio e interrompe assim que encontra os
  tickets atualmente abertos;
- launcher e guardiao foram alinhados ao limite arquitetural de 1600 MB. O
  valor antigo de 900 MB reiniciava o processo durante o aquecimento normal de
  varias sessoes Streamlit e produzia a alternancia visual online/offline;
- validacao automatizada: `145 passed, 14 subtests passed` na suite de mercado
  MT5 e contrato do dashboard.
## 2026-09-14 - Resumo movel do ouro M23/M29

Titulos das sequencias M7 mostram somente XAUUSD e saldo liquido das mesmas
sete ultimas posicoes encerradas. Bitcoin retirado apenas desse resumo visual.
M29 preserva a origem inicial M23 declarada na legenda. Cache de 30 segundos
e fragmento automatico preservados. Dois testes isolados passaram, cobrindo
janela movel, saldo, exclusao visual do BTC e ausencia de resultados.
Nenhuma regra de entrada, permissao de conta ou ordem alterada nesta mudanca.
## 2026-09-14 - Comparacao somente com encerramentos proprios

M29 mostra ate sete encerramentos proprios M7/XAU, sem seed no saldo ou letras.
M23 mostra os ultimos N proprios, N limitado aos encerramentos M29 ate sete.
O bootstrap operacional permanece intacto. Seis testes passaram (4/7/8,
janela movel, exclusao do seed/BTC e ausencia de dados).
Auditoria MT5 somente leitura: duas perdas M29 vieram de compras espelhadas
encerradas no SL; a venda M23 do periodo ainda estava aberta. Ultimos N
encerramentos nao sao pares de sinais. Nenhuma regra operacional alterada.
## 2026-09-14 - Sincronizacao M7 ouro M23/M29

Por autorizacao do usuario, novas entradas M7/XAU do M29 exigem confirmacao
M23 no mesmo ciclo, candle e plano fonte. Fonte calculada uma vez para ambas
as rotas. Normal/espelhado preservados; em espelhado o TP confere com SL M23.
Somente uma tentativa por confirmacao; ticket M23 registrado no plano M29.
Com ambos selecionados, nova dupla aguarda ambas as posicoes M7/XAU encerrarem
e plano correspondente M29 pronto. Sem reentrada isolada, catch-up ou fechamento
forcado. Outras fontes e BTC permanecem independentes. Contas e selecao intactas.
67 testes do recorte passaram, incluindo fluxo completo com executor simulado.
A suite geral demo apresentou 9 falhas; uma foi reproduzida em memoria sem
as alteracoes de sincronizacao. Nao se declara a suite geral integralmente verde.
Ordens separadas nao sao atomicas: M29 ainda pode ser rejeitado apos aceite M23.
SL/TP e saidas nao foram sincronizados; RR1 nao garante resultados inversos.


## 15/09/2026 â€” Retomada da copia M29/M7 no M23

Confirmado pelo usuario: manter original aceita e repetir somente a rejeitada enquanto o mesmo plano for valido. Implementacao e limites em docs/M23_M29_REJECTED_LEG_RETRY.md. 198 testes e 2 subtestes passaram; falhas legadas M24/M25 reproduzidas sem a mudanca. Sem ordens de teste, commit ou push nesta etapa.


## 15/09/2026 â€” Continuidade visual M29 no titulo M23
Pedido autorizado: completar ate sete letras com encerramentos proprios antigos do M29/M7 ouro e continuar com as copias encerradas no M23. Origem e quantidade identificadas no titulo; apenas historico anterior a primeira entrada copiada encerrada entra como complemento. Sem sintetizar letras; com seis resultados mostra seis. Referencia original de espelhamento preservada. 13 testes passaram. Sem commit/push nesta etapa.


## 15/09/2026 â€” Gatilho adicional de quatro perdas M7 ouro
Usuario autorizou NORMAL -> ESPELHADO apos quatro perdas consecutivas encerradas do M7 original no M23/XAUUSD. Gatilho anterior de quatro alternados + PP preservado; retorno por quatro alternados + GG preservado. Perdas no modo ESPELHADO nao alternam modo repetidamente. Empate/ganho interrompe a sequencia; tickets duplicados nao contam. Aplicacao apenas ouro, sem mudar lotes, sincronizacao, stops ou posicoes abertas.
99 testes passaram. Historico nativo consultado: 42 encerramentos originais, maior sequencia de 9 perdas, liquido -1968.46. Reconstituicao do detector antigo e novo mudou para ESPELHADO na operacao 32 nos dois casos; nao e simulacao de lucro nem prova de execucao historica do espelho. Alteracao local, sem commit/push nesta etapa.


### Correcao imediata: apenas pesquisa, sem novo gatilho
O usuario esclareceu que estava apenas pesquisando. Removido imediatamente o gatilho de quatro perdas que havia sido interpretado como pedido de instalacao, restaurando o detector e sua chamada anteriores. O registro anterior de aplicacao esta supersedido por esta correcao. Pesquisa historica preservada separadamente. Sem alteracao solicitada no modo, lotes, sincronizacao ou posicoes.


## 15/09/2026 â€” Autorizacao explicita dos gatilhos adicionais simetricos
Apos esclarecer que a fala anterior era pesquisa, o usuario agora autorizou implementar: quatro perdas consecutivas -> ESPELHADO; quatro ganhos consecutivos -> NORMAL. Preservadas as alternativas existentes de quatro resultados alternados seguidos de PP/GG. Referencia exclusiva M7 original do M23/XAUUSD; resultados M29 e copias M23/S29 nao decidem modo. Ganho/perda oposto e empate interrompem a serie; fechamento duplicado nao conta. Mesmo modo nao dispara alternancia repetida. Ao mudar, janela reinicia como antes. Outros ativos mantem criterio anterior. Lotes e sincronizacao preservados.
106 testes passaram, incluindo todos os gatilhos, series interrompidas, nao alternancia repetitiva, execucao da dupla e retomada. Instalacao local autorizada; sem commit/push nesta etapa.


## 16/09/2026 â€” Encerramentos recentes omitidos na sequencia
Diagnostico: consulta m29_sequence terminava em now UTC, mas timestamps recentes do terminal estavam adiantados; encerramento real da copia M29/M7 no M23 com lote 0.2 e liquido -470.60 nao era retornado. Consulta limitada ao agora omitia; consulta estendida retornou. Corrigido limite superior para now UTC + 1 dia (somente deals ja existentes no MT5; nenhum resultado sintetico). Consumidores continuam excluindo posicoes abertas e conciliando volumes. Nova leitura nativa confirmou sequencia combinada PGGGGGP, incluindo a perda. Historico proprio M29 permanece independente. 61 testes passaram, incluindo regressao com fechamento em horario de servidor adiantado. Sem alteracao das regras, lotes ou ordens; sem commit/push nesta etapa.


## 16/09/2026 â€” Tabela de letras por fonte do M23 no Relatorio
Conforme esclarecimento do usuario, tabela somente com fonte do sinal e sequencia das ultimas sete operacoes encerradas em G/P (E para empate), abaixo da selecao dos modelos e antes do grafico principal. Sem valores financeiros nem contagens. Recorte usa data/hora inicial do relatorio; ordenacao cronologica existente, MT5 confirmado, deduplicacao de ticket. Letra considera lucro + comissao + swap + taxas. M29 apenas operacoes incorporadas ao M23; fontes desconhecidas identificadas sem adivinhar. Dois testes passaram cobrindo custos, duplicacao, posicoes abertas, corte em sete e fontes separadas. Sintaxe do painel validada. Sem alteracao de estrategia ou ordens; sem commit/push nesta etapa.


### 16/09/2026 â€” Ajuste solicitado da tabela M23
Agora apenas fontes ativas da cesta e fonte adicional M29, com sequencia completa de todas as operacoes encerradas no periodo selecionado e saldo liquido por fonte. Removido limite de sete. Fontes ativas sem encerramentos aparecem explicitamente com saldo zero. Custos incluidos, duplicados excluidos, tres testes passaram. Somente apresentacao.


## 16/09/2026 â€” Grafico unico por modelo e estrutura patrimonial
Um grafico por modelo no Relatorio. Se a fonte participa do M23, seletor alterna operacoes proprias e sinais executados pelo M23, sem concatenar ou somar os historicos. Historicos antigos continuam disponiveis. Curva principal agregada preservada.

Curvas individuais liquidas partem de zero no periodo selecionado: lucro, comissao, swap e taxas. Apenas encerramentos confirmados, deduplicados e ordenados; G verde, P vermelho, E cinza. Sequencia completa visivel com rolagem; zoom e seletor de trecho; saldo do periodo.

Estrutura descritiva por extremos confirmados: dois topos e fundos ascendentes definem Alta; ambos descendentes Baixa. Rompimento ou estrutura mista indica Transicao; dados insuficientes Formacao. Confirmacao requer reversao de 0.5, 1 ou 2 vezes a mediana absoluta das ultimas 20 operacoes nao nulas observadas. Padrao: 1. Os extremos ficam no ponto original, com momento de confirmacao no tooltip. Estado so muda na confirmacao, sem retroagir. Linhas tracejadas ligam extremos, nao projetam retornos.

Sete testes passaram: custos/deduplicacao/fontes, alta com perdas, baixa com ganhos, inversao, invariancia do prefixo e dados insuficientes. Streamlit AppTest renderizou os dois tipos de historico sem excecao; schemas Vega-Lite validados por Altair. Nenhuma regra de ordens, lotes, filtros ou espelhamento foi alterada.

Sem commit/push nesta etapa.

Esclarecimento final: grafico individual agregado do M23 preservado sem sequencia G/P, por combinar fontes. Estudos G/P permanecem nas fontes separadas. Sintaxe validada.

### 16/09/2026 â€” Correcao do grafico vazio
Reproduzido no navegador: selecao de zoom no nivel superior de camadas gerava Duplicate signal e impedia renderizacao. Zoom agora pertence apenas a camada da curva. Confirmado visualmente no navegador com dados sinteticos: curva e pontos verdes/vermelhos e letras visiveis; AppTest e schema tambem verificados. Sem alteracao financeira ou operacional.

### 16/09/2026 â€” Carga do relatorio completo no Chrome
Reproduzida falta de resposta do navegador com historico completo. Curva colorida antes criava faceta/grupo por operacao; alterada para marcas rule independentes com os mesmos pontos inicial/final, reduzindo grupos e dados duplicados sem descartar operacoes. AppTest/schema passaram. Validacao visual completa em andamento.

### 16/09/2026 â€” Restaurar todos os graficos individuais
Por solicitacao expressa, removido seletor que limitava a visualizacao a um modelo. Restaurado loop de todos os modelos do relatorio, preservando escolha de origem por modelo, curvas coloridas e excecao do M23 agregado. Mantidas correcoes de zoom e segmentos leves. Sintaxe validada; sem alteracao de regras de negociacao.


## 2026-09-29 â€” M30 independente por canal original M23/M7

Autorizado pelo usuario e implementado conforme docs/architecture/M30_INDEPENDENT_CHANNEL.md.
M30 recebe fontes originais independentemente do aceite M23, sem copiar M29.
Canal usa resultados encerrados originais M7 no M23: Alta abaixo do piso espelha, retorno normaliza; Baixa confirmada espelha.
Rascunho de curva propria M30 cancelado antes de instalar. HistÃ³ricos legados separados.
209 testes direcionados passaram; nenhuma ordem manual de teste. Consulta nativa confirmou modo NORMAL.
M23/M29 preservados; controles de conta Real desabilitados. Recarga pelo launcher oficial autorizada.


## 2026-09-29 â€” Comparacao M7/M29/M30 e seletor M30
Relatorio posiciona M29 e M30 imediatamente apos M7/Ouro, antes do Bitcoin, sem duplicar graficos. M30 incluido no filtro de historicos proprios. Formulario Aplicar modelos exibe M30 e controla a mesma autorizacao persistida usada em Aprendizado; Todos preserva a autorizacao individual M30. Usuario esclareceu que deve aparecer marcado: habilitacao restaurada, M23 preservado. Quatro validacoes direcionadas passaram. Suite ampla: 190 passaram e cinco falharam; expectativa da lista atualizada, demais falhas em fixtures/expectativas anteriores (position ausente, BTC M7 legado, lista sem M29, navegacao sem Aprendizado). Sem mudanca de estrategia ou posicoes.


## 2026-09-29 â€” Refatoracao da integracao das abas
Contrato compartilhado de apresentacao, catalogo e estado do M30; persistencia extraida sem migracao. Sincronizacao evita toggle antigo do Aprendizado sobrescrever escolha do MT5. Historico legado e politica atual identificados. 33 testes passaram. Ver docs/architecture/MODEL_UI_STATE.md. Sem alteracao de regras financeiras ou posicoes.


## 2026-09-30 â€” Graficos somente das politicas atuais
Relatorio M29 mostra somente M7 espelhado com m29_sequence_mode identificado; canal anterior, normais e gatilho desconhecido ficam fora. M30 mostra somente m30_policy atual. Filtro no snapshot, nunca por data presumida. Registros e execucao intactos. Dez testes passaram; recarga oficial preserva selecao, agenda e online.


## 2026-09-30 â€” Geral e M7 no mesmo periodo
Conforme esclarecimento final, M29 e M30 exibem Geral e M7 abaixo, ambos com o mesmo corte temporal do Relatorio e sem forcar quantidades iguais. M29 geral inclui demais fontes normais identificadas; M7 permanece espelhado por sequencia identificada. M30 geral contem todas as fontes da politica atual e M7 isola a fonte pelo snapshot. Doze testes passaram e Streamlit AppTest renderizou os quatro graficos sem erro de chaves duplicadas. Historicos e regras operacionais preservados.


## 2026-09-30 â€” Reforcos por canal da fonte original no M23

Autorizado: M29/M30 seguem a direcao original e suspendem novas entradas somente em canal de baixa confirmado da fonte/ativo no M23. Referencia inclui apenas encerramentos originais conciliados, com custos. Alta, lateral, transicao e formacao nao suspendem; falha de leitura/conta/conciliacao bloqueia. Sensibilidade operacional 1; os controles visuais nao mudam a regra. Planos de politicas antigas nao podem enviar novas ordens.

M23 original mantido com lote padrao 0,10. Pedido de 0,05 foi cancelado antes de implementacao. Ausencia de reforco nao impede o original M23; sincronizacao existente continua para duplas elegiveis. Fontes e ativos vigentes preservados. Defesa financeira vigente de US$200, TP/RSI e demais saidas preservados; sem alteracao ou fechamento de posicoes/pendentes existentes. Nao foram enviadas ordens de teste.

Validacao: suites locais de canais, segregacao por fonte/ativo, rejeicao de referencias antigas/falhas, defesa financeira, sincronizacao e interface. Regras anteriores continuam apenas no historico/estudo; relatorios correntes filtram identificadores da nova politica.


## 2026-09-30 â€” Resumo textual dos reforcos

Relatorio / Em negociacao: texto identifica fonte, ativo e rota M29/M30 das posicoes confirmadas da politica atual. Pendentes separados de posicoes abertas; ausencia nao significa suspensao pelo canal. Nenhuma mudanca de estrategia. Validacao: 12 testes passaram; recarga oficial com saude ok e selecao, agenda e estado online preservados.


## 2026-10-01 â€” Lote dos reforcos no ouro

Autorizado lote 0,20 para novas entradas M29/M30 XAUUSD, incluindo M29 executado pelo M23. Original M23 permanece 0,10. Outros ativos e posicoes/pendentes existentes inalterados. Validacao final recusa planos antigos de ouro em 0,10. Defesa financeira vigente precifica o novo lote sem afastar stops menores. 195 testes passaram sem ordens reais; painel recarregado pelo procedimento oficial, saude ok, selecao/agenda/estado online preservados.


## 2026-10-01 â€” Cancelar reforcos pendentes em baixa e defesa US$400

Autorizado cancelar somente ordens pendentes da politica atual M29/M30 (incluindo copias M29 no M23) quando o canal da fonte/ativo original no M23 confirmar Baixa. Lateral continua permitido. Confirmacao por conta Demo, ticket, magic, comentario, fonte e plano; pendencia relida antes de remover. Ordens originais M23 e posicoes abertas preservadas. Falha de historico nao provoca cancelamento cego.

Novos reforcos XAUUSD 0,20 recebem limite previsto US$400; original M23 0,10 permanece US$200. Stops menores, TP e saidas preservados. Outros ativos seguem limite US$200. Custos/gaps podem superar a perda modelada. Corrigida inicializacao Demo antes da verificacao M30; conexao Demo hedging confirmada sem ordem de teste. 148 testes passaram.


## 2026-10-01 â€” Fonte e canal na entrada no Relatorio

Posicoes abertas, historico compacto/detalhado e CSV exibem Fonte original e Canal na entrada. Usam exclusivamente metadados do plano persistido, sem recalcular o passado pelo canal atual. Registros antigos sem evidencia mostram Nao registrado. Canal e o estado registrado ao liberar o sinal/ordem, inclusive pendentes; nao garante estado na ativacao posterior. Regras, lotes, stops e posicoes preservados. Validacao: 28 testes passaram sem envio de ordens.


## 2026-10-01 â€” Canal atual do M23 nas abertas

Adicionada coluna Canal atual da fonte em Em negociacao, por origem/ativo usando os encerramentos originais M23. Consulta Demo com identidade/caminho explicitos e cache de 30 segundos. Canal na entrada continua imutavel e historico nao recebe estado atual retroativo. Falha de leitura mostra Indisponivel. 30 testes passaram; nenhuma regra operacional alterada.


## 2026-10-01 â€” Seis recortes para reforcos no ouro

Aplicados seis pares fonte/estrutura/faixa de GOLD_REINFORCEMENT_SIX_CONTEXTS.md somente a reforcos XAUUSD M29/M30 e M29 dentro do M23. Mesma matriz no envio e reavaliacao de pendentes identificadas. M23 original, posicoes abertas, outros ativos, lotes e limites financeiros preservados. Planos ouro anteriores sem versao bloqueados. 212 testes passaram; classificacao reproduziu 1809/1809 casos e 307 elegiveis. Politica exploratoria autorizada; sem promessa de resultado futuro.


## 2026-10-02 - Espelho RR1 por faixa nos reforcos do ouro

Autorizado: 18 recortes positivos no replay .20 com defesa USD400 e alvo ajustado para RR1; M10 excluido desta modalidade. Seis recortes normais preservados. Exige original M23 preenchido, mesmo sinal e conta; saida independente por SL/TP nos novos espelhos. M23 original e legados preservados. Relatorio identifica Espelhado. Validacao isolada: 396 testes e sete subtestes. Contrato: docs/architecture/GOLD_MIRROR_REINFORCEMENT_RR1.md. Instalacao concluida e recarga oficial com health OK; selecao, online e agenda byte-identicos, M30 habilitado preservado e Real DISABLED. Bateria instalada: 396 testes e sete subtestes. Nenhuma ordem de teste. Commit/push nao realizados: a base versionada ainda restringe copias a M7 e diverge de alteracoes locais anteriores nos mesmos trechos; patch isolado nao aplica. Alteracoes alheias preservadas, sem commit parcial.


## 2026-10-02 - Retirada dos espelhados por faixa

Por confirmacao explicita do usuario, os 18 recortes espelhados foram desativados para novas entradas. Permanecem somente os seis recortes normais da primeira implementacao. Planos espelhados sao rejeitados mesmo com execucao original confirmada; a versao da politica invalida planos antigos. Historico e gestao SL/TP das posicoes existentes foram preservados, assim como M23 original, lotes e protecoes financeiras. Validacao concluida: 396 testes e 7 subtestes passaram. Recarga pelo launcher oficial concluida, health OK; selecao, estado online e agenda preservados por hash. Nenhuma ordem de teste enviada. Alteracoes locais de outros trabalhos preservadas; sem novo commit ou push nesta retirada.

## 2026-10-02 - Lote dos reforcos no ouro 0,30
Pedido aplicado aos novos reforcos M29/M30: entry_volume e guarda final usam 0,30. Limite previsto mantido em USD400 (inclusive compatibilidade 0,20), sem afastar stops menores; M23 original e seis recortes normais preservados. Regressao: 395 passaram e uma expectativa antiga de lote corrigida; revalidacao dos 22 testes de copia e volume passou. Recarga oficial concluida, health OK, hashes de selecao/online/agenda preservados. Sem ordens de teste e sem alteracao de posicoes existentes. Sem commit/push desta alteracao.


## 2026-10-02 - Compatibilidade do comentario MT5
Diagnostico nativo somente order_check na Demo confirmou limite local de 29 caracteres; 30+ retornam Invalid comment argument. Afetava M23 fonte M29 origem M10 (30) e substituicao de pendentes M23 (33/34). Comentarios longos removem sufixos administrativos e, se necessario, prefixo de marca, preservando modelo, fonte, origem e token completo de setup; nenhum truncamento cego. Normalizacao na geracao e na guarda de transporte. Erro de order_check vazio inclui last_error. 146 testes e 2 subtestes passaram. Recarga oficial health OK; hashes de selecao/online/agenda preservados. Nenhuma ordem de teste enviada. Lote 0,30, teto USD400, seis recortes e posicoes preservados. Sem commit/push; demais alteracoes locais preservadas.


## 2026-10-02 - Reforcos somente XAUUSD
Usuario restringiu reforcos M29/M30 aos seis recortes vigentes no ouro. apply_filter bloqueia qualquer outro ativo; order_error bloqueia planos antigos fora do ouro antes da consulta de referencia, incluindo copia M29 executada no M23. Entradas originais M23 inalteradas. Reavaliacao existente de pendentes identificadas utiliza a mesma regra; gestao de posicoes abertas preservada. Lote ouro 0,30 e limite previsto USD400 mantidos. 152 testes passaram. Recarga oficial concluida health OK; hashes de selecao/online/agenda preservados. Nenhuma ordem de teste enviada; sem commit/push desta alteracao.


## 2026-10-02 â€” Excecao autorizada M7 ouro em alta
- Novos reforcos normais M7 permitidos somente com estrutura Alta e canal Alta confirmado da fonte original no M23, sem restricao por terco.
- M29: lote 0.20; M30: lote 0.30. Ambos com defesa financeira prevista de USD300 calculada pela corretora, preservando stops menores e TP.
- Seis recortes anteriores preservados com lote 0.30 e defesa USD400. M23 original e gestao de posicoes existentes preservados. Nao foram enviadas ordens de teste.
- 290 testes passaram (filtro, rotas, pendentes, lotes, defesa, comentarios MT5). Excecao M7 solicitada pelo usuario; nao representa aprovacao pelo criterio estatistico dos seis recortes.

## 2026-10-02 â€” Defesa financeira por lote, revisao final autorizada
- Novas ordens protegidas: lote 0.10 -> USD150; 0.20 -> USD300; 0.30 -> USD450. Substitui os limites anteriores, inclusive M23 original 0.10 e reforcos M7/M29/M30.
- Calculo pela corretora; stop estrutural menor preservado; TP e saidas antecipadas preservados. Sem alterar posicoes/pendentes existentes nem enviar ordens de teste. Execucao, gaps e custos podem exceder a perda modelada.
- Outros volumes nao especificados mantem o limite anterior. 290 testes passaram, com compra/venda, stops menores, limites e falha de calculo.

## 2026-10-21 - Recuperacao do historico dos Relatorios
Pedido direto: baixar historico MT5 e atualizar graficos. Chrome confirmou curvas gerais encerrando em 02/10 apesar de positions_get recente. Reconstrucao nativa Demo validada em arquivo separado: 12468 linhas, CONNECTED, 12,49s (sem contar importacao inicial), contra 10984 no snapshot anterior. Launcher limitava consulta externa a 8s. Prazo minimo da auditoria completa ampliado para 45s; snapshot antigo e fonte anterior preservados em TEMP/traderia_audit_oct21. CSV exportado. Snapshot reconstruido substituido atomicamente. Recarga pelo launcher oficial, health OK. Nenhuma ordem manual enviada; configuracoes de estrategia e posicoes nao alteradas. Validacao: 18 testes de historico/auditoria e 1 regressao do timeout passaram. Commit isolado bloqueado por divergencia do trecho em HEAD; nao incluir alteracoes locais alheias. Confirmacao visual final em andamento.

### Complemento - recuperacao de identidade e canais por ativo
- Historico MT5_ONLY preserva comentario de entrada mesmo apos saida SL/TP; recupera executor e fonte, inclusive M30, sem inferir canal/politica historicos ausentes.
- Curvas originais do M23 passaram a incluir os encerramentos recentes. M29/M30 recuperados sem evidencia da politica aparecem em curva separada, explicitamente sem filtro registrado.
- Adicionada consulta de canais por fonte/ativo no Relatorio (27 curvas com encerramentos), mantendo Transicao distinta de lateral confirmado e Formacao.
- Validacao: 22 testes passaram (21 auditoria/identidade/timeout e 1 separacao fonte/ativo); recompilacao Python OK. Recarga oficial realizada; health OK. Hashes de selecoes, robot_online e agenda identicos. Nenhuma ordem de teste.
- CSVs historico e canais em pasta temporaria traderia_audit_oct21. Confirmacao visual final em andamento; nao confundir timestamp de posicoes abertas com ultima data dos encerramentos.

### Complemento - custos reconciliados
- Corrigida dupla contagem de comissao de entrada quando ticket da ordem coincide com position_id: agora cada chave e mesclada uma vez por deal. Teste de regressao incluido.
- M29 nos seis recortes atuais: 64 posicoes, +US$ 783,63 liquidos; conferidos os 64 contra a conciliacao nativa, zero diferencas. Politicas antigas separadas.
- Aba restaura snapshot validado quando ciclo MT5 ocupado, sem marcar leitura nova como concluida. Teste de regressao passou. Total: 24 testes relevantes passaram ao longo da verificacao.
- Historico reimportado apos correcao (12.469 linhas de auditoria); CSV reexportado. Sem mudanca em regras/ordens. Validacao visual final ainda em andamento.

### Verificacao final e risco operacional separado
- Corrigida classificacao de ordens historicas sem deal (ORDEM_HISTORICA), que nao sao encerramentos realizados; ordens pendentes executadas passam a usar BUY/SELL, volume e preco do deal de entrada. Teste especifico passou. Total de 25 testes relevantes aprovados.
- Resultado dos seis recortes M29 conferido contra 64 posicoes nativas: +US$ 783,63; nenhuma diferenca apos custos.
- Pedido adicional: investigar se janela/curva antiga bloqueia entrada. source_channel_gate.reference_state consulta m29_sequence diretamente no MT5, nao snapshot de Relatorios. Ultimo contexto M7 XAUUSD alinhado (200 candles, gap zero).
- RISCO AINDA NAO CORRIGIDO: MT5DemoExecutionProvider._external_mt5_read retorna cached[1] sem idade maxima quando nao consegue slot ou subprocesso expira. Possivel uso operacional de dados vencidos; nao ha prova retrospectiva de impacto em entradas/prejuizos. Nao alterar logica operacional neste reparo de Relatorios.

## 2026-10-21 - Correcao autorizada de cache operacional vencido
- Causa: _external_mt5_read validava TTL no caminho normal, mas retornava cache sem verificar idade em slot ocupado ou timeout/OSError. Cache compartilhado tambem era recopiado com timestamp novo.
- Correcao: falha retorna ok=False/rows vazias com motivo e idade descartada; log warning identifica acao e causa. Cache compartilhado nao renova idade ao ser consultado. Proxima tentativa busca dado novo. Nao modifica filtros, lotes, stops ou selecoes.
- 29 testes passaram (6 regressao de frescor e integracao M29/M30). Consulta operacional real somente leitura: Demo confirmada, 16.582 deals, 1,26s, ok=True, nenhuma ordem enviada.
- Relatorio confirmado no Chrome: M23 3.628 encerramentos, ultima data presente no MT5; fontes M10/M18/M20 tambem mostram encerramentos recentes. 27 curvas separadas por fonte/ativo e CSV/HTML exportados.
- Limite da auditoria: nao foi demonstrado retrospectivamente que cache vencido causou entradas ou prejuizos. Lacuna de metadados historicos permanece explicitamente nao registrada.
- Recarga final para ativar correcao operacional em andamento.

- Recarga final concluida: health OK; hashes das selecoes, estado online e agenda preservados. Relatorio deixado aberto no Chrome. Correcao operacional instalada, sem ordem de teste. Registro de impacto retrospectivo permanece inconclusivo.


## 2026-10-23 - Auditoria semanal autorizada
Demo e health OK; 19 ativos LIVE com 201 candles unicos, contexto M7 alinhado. Consulta nativa 16742 deals; relatorio 12549 linhas, 8369 posicoes fechadas conciliadas sem diferenca de custos. Copia salva igual nos encerramentos; somente flutuante de 4 abertas mudou. 27 curvas. 13 testes passaram. Configuracoes e agenda 17h30 preservadas. Sem recarga, ordens ou mudanca de regras. Evidencias em TEMP/traderia_audit_oct23. Pendente: log local de envios termina em 14/10 apesar de entradas posteriores; causa nao comprovada, nao inventar metadados. Sem nova correcao de codigo nesta auditoria.



## 2026-10-27 - Historico de execucao local autorizado
Usuario alterou auditoria para diariamente 19h Brasilia e solicitou migracao para C local. Caminho ativo resolvido por core.execution_log_storage.execution_log_path, com marcador por runtime .traderia/execution_storage.json. Demo usa C:/Users/evcab/TraderIAnovo_Refactor_Safe/Historico/mt5_demo_execution.jsonl. Nao consultar apenas o arquivo antigo no OneDrive para diagnosticar gravaÃ§Ã£o. Runtime Real e caminhos explicitos preservados.
Original recusa append (Errno 22) e substituicao (WinError 5); causa de sistema operacional ainda indeterminada. Copia integral dos bytes antigos mais 384 registros alternativos deduplicados por event_id. Originais e backup mantidos. Journal de tentativas copiado. Escrita/fsync e leitura conferidas; 306 aceites conciliados no MT5; 8497 custos sem divergencia. 29 testes passaram; painel recarregado health 200. Nenhuma ordem de teste. Proxima gravacao natural no novo destino ainda precisa ser validada; nao afirmar que ocorreu.


## 2026-11-01 - Recuperacao autorizada da agenda e ciclos
Inicializacao interna no Streamlit pelo launcher e supervisores existentes, validando avanco real do ciclo; nao depende de navegador visivel. Recuperacao opt-in de rotinas encerradas, sem duplicar threads. Journal Demo impede repeticao de plano aceito e bloqueia fonte/ativo com resultado incerto ate conciliacao. Lock entre processos preserva exclusao. Real, regras e posicoes preservados. Corrigida falsa ausencia de listener quando HTTP responde. Backups em TEMP/traderia_recovery_nov01. 40 testes passaram; recarga oficial e sessao interna confirmaram ciclo novo. Conciliacao atual: 789 tentativas/resultados, 581 aceites nativos, zero nao conciliados. Nenhuma ordem de teste; operacao natural segue autorizada. Causa inicial da parada continua nao demonstrada; Windows desligado/suspenso e threads vivas travadas nao sao recuperados por este mecanismo. Commit isolado pendente: patch do launcher nao aplica em HEAD devido alteracoes anteriores; indice permaneceu intocado, nao incluir mudancas alheias.


## 2026-11-03 - Troca Demo e continuidade autorizada
Demo 61628148/Pepperstone-Demo substitui 61551556 no inicializador. Senha alterada pelo usuario no MT5; nenhum segredo copiado. Historico anterior preservado em Historico/conta-61551556. Continuidade explicita e exclusiva para a nova Demo das 27 curvas M23 por fonte/ativo, 3361 resultados encerrados conciliados na auditoria de 02/11. Identidades por conta evitam colisao de tickets; integridade por SHA256, corrupcao bloqueia a referencia. Nao transfere ordens ou posicoes antigas e nao inventa contexto de entrada. 44 testes passaram, 27 estados/faixas reproduzidos. Instalacao e validacao natural em andamento.


## 2026-11-03 - Validacao final da continuidade Demo
Continuidade autorizada restrita a conta Demo alvo, seed local validado por SHA256, identidades por conta. Relatorio exclui linhas anteriores ao corte da migracao para nao duplicar a copia salva; origem historica preservada. Arquivo real de 13154 linhas resulta nas mesmas 27 curvas e 3361 encerramentos arquivados. 46 testes passaram. Duas entradas naturais M23 (EURUSD e XAUUSD, 0.10) confirmadas como posicoes no MT5; nenhuma ordem de teste. Ciclo voltou a atualizar. Bootstrap reportou timeout antes do primeiro ciclo terminar; retificacao registrada. Controle do navegador indisponivel nesta verificacao final, portanto apresentacao visual nao confirmada. Historicos, configuracao local e credenciais excluidos do commit.


## 2026-11-03 - M29 alta/transicao em todos os ativos
Usuario autorizou substituir recortes M29 por estado patrimonial da mesma fonte/ativo: Alta ou Transicao com canal formado permitem; Baixa/Formacao/ausencia bloqueiam. Todos os ativos do universo e fontes ja atendidos pelo M29, lote 0.20, defesa 300 USD preservando SL menor. M23 selecionado executa copia M29 sem selecionar M29 independente; M30 preserva seis recortes/ouro/0.30 e excecao M7. Nova versao de filtro rejeita planos antigos. Validacao em geracao, envio e reavaliacao de pendentes por rota. 346 testes passaram; nenhum envio de teste. Backup em TEMP/traderia_m29_all_assets_nov03. Selecao apenas M23 e agenda preservadas por hash. Recarga oficial em verificacao. Commit isolado pendente devido dependencias locais anteriores nos mesmos arquivos; nao incluir mudancas alheias. Inicializador ignora listener residual com PID 0 (porta confirmou bind disponivel). Eventos simulados ticket 777 foram retificados no log.

Validacao de ativacao: processo novo carregado, health OK, ciclo atualizado apos recarga e SEM_GATILHO_VALIDO. Leitura de posicoes confirmada diretamente e pela sonda (duas posicoes); bloqueio transitorio de leitura cessou. Selecao somente M23 e agenda preservadas. Nova ordem natural sob a regra M29 ainda nao confirmada.


## 2026-11-04 - M29 somente alta confirmada
Usuario restringiu reforco M29/copia M23 a estrutura Alta E canal Alta, em todos ativos atendidos. Transicao, lateral, baixa, formacao e ausencia de canal bloqueiam. Lote 0.20, defesa 300 USD, fontes, M23 original e M30 preservados. Versao nova rejeita planos anteriores. 303 testes passaram. Backup TEMP/traderia_m29_up_only_nov04. Recarga em validacao; commit isolado ainda depende da separacao das alteracoes anteriores.


## 2026-11-04 - M29 alta ou rompimento superior com memoria
Usuario autorizou antecipar liberacao no primeiro resultado encerrado acima do teto em Transicao e manter ate rompimento inferior. Curva patrimonial da fonte/ativo M23, nao preco. Replay causal dos pivos/canais: Alta confirmada inicia, Acima em Transicao inicia, Dentro mantem, Abaixo bloqueia; alta estrutural inalterada nao rearma logo apos rompimento inferior. Lote 0.20 e defesa 300 preservados, todos ativos atendidos. Pendentes reavaliadas; posicoes abertas preservadas. Versao V3 rejeita planos anteriores. 296 testes passaram, nenhum envio de teste. Backup TEMP/traderia_m29_breakout_latch_nov04. Recarga em andamento; execucao natural da nova politica pendente.

Validacao apos recarga: ciclo atualizado e bloqueio transitorio de leitura cessou; ultima decisao observada rejeitada por limite de posicoes. Teste adicional comprova novo fechamento liquido altera referencia uma unica vez, excluindo abertas e outras fontes. 38 testes focados passaram (296 anteriores). Recalculo na proxima consulta operacional, cache curto de 2s por padrao; nao promessa de atualizacao instantanea. Nova ordem natural V3 e commit isolado permanecem pendentes.

## 2026-11-05 - Prioridade operacional sobre Relatorio MT5
Reproduzida contencao: leitura operacional aguardava 1s enquanto Relatorio podia manter trava por 45s. Relatorio agora usa concessao cancelavel, cede a consultas operacionais, encerra somente seu subprocesso de leitura e devolve fallback existente. Exclusao mutua preservada; dados vencidos continuam bloqueados na execucao. 12 testes passaram incluindo concorrencia real entre threads, cancelamento e regressao de cache. Backup TEMP/traderia_report_priority_nov05. Nenhuma ordem de teste. Causa historica especifica nao demonstrada. Recarga em validacao.

Ativacao validada: ciclo EXECUTED apos recarga; MT5 confirmou duas posicoes naturais EURJPY (.10 M23 e .20 M29). Bootstrap marcou timeout antes de observar o ciclo, mas avancou e foi confirmado depois, sem novo reinicio. Sem ordens de teste. Nao atribuir todo periodo sem entradas a contencao.

## 2026-11-08 - Identidade Demo na recuperacao automatica
Guard ainda tinha login da Demo anterior, divergente do launcher atual e terminal. Journal registrou 48 rejeicoes por conta divergente no domingo; nao era ausencia de sinais nem falha de inicializacao do servidor. Corrigida identidade autorizada no reinicio, mantendo checagem de conta e Real desabilitada. Teste compara login/servidor dos dois inicializadores. 11 testes passaram; backup TEMP/traderia_guard_account_nov08. Recarga em validacao, nenhuma ordem de teste.

Recarga confirmada: ciclo EXECUTED e tres posicoes naturais no MT5 (AUDUSD .10 M23 e .20 M29; USDJPY .10 M23). Rejeicao de conta divergente eliminada nos novos envios. Nao enviada ordem de teste. Auditoria ampliada para identidade dos inicializadores e motivos de rejeicao.


## 2026-11-09 - Auditoria: precisao temporal dos encerramentos
Encontrada divergencia descritiva no M18/XAUUSD: dois encerramentos no mesmo segundo eram ordenados por ticket no Relatorio, enquanto a referencia operacional preserva time_msc. Saldo e custos conferem; classificacao da curva diferia. Relatorio passa a preservar milissegundos dos deals, com fallback de segundos. Teste reproduz tickets 420314410/420299218 em ordem cronologica. Backup e evidencias em TEMP/traderia_audit_nov09_19h. Nenhuma ordem de teste, estrategia ou posicao alterada. Validacao do snapshot regenerado em andamento.

Validacao final: snapshot refeito por novo worker; 307 encerramentos e custos conciliados e 27 curvas com estado/faixa/saldo iguais a referencia operacional. 65 testes iniciais e 13 focados apos reparo passaram. Sem reinicio do robo ou ordens de teste. Pendentes conferencia visual e diagnostico causal de oito rejeicoes de gatilho/stop; protecoes preservadas.


## 2026-11-13 - Transporte do tunel Cloudflare
Imagem mostrou timeouts QUIC e DNS. No diagnostico inicial local/publico ja respondiam 200 e DNS resolvia. Tunel reiniciado isoladamente com --protocol http2, alternativa oficial para falhas UDP; quatro conexoes HTTP/2 registradas e precheck TCP/DNS passou. Inicializador preserva transporte HTTP/2. Nao reiniciado robo, nem alteradas contas/posicoes/agenda. Sintaxe PowerShell e teste de identidade passaram. Backup sem credenciais em TEMP/traderia_tunnel_nov13; causa de instabilidade da rede nao determinada, sem promessa de eliminar falhas DNS.


## 2026-11-20 - Versionamento do estado atual autorizado

Usuario solicitou commit e push das alteracoes acumuladas. Incluidos codigo, testes, contratos e governanca; excluidos runtime, credenciais novas e estudos com historicos de operacoes. Nenhuma recarga do robo, mudanca de configuracao ou ordem de teste nesta tarefa.

Validacao em copia isolada: 818 testes passaram, 44 subtestes passaram e 17 testes falharam. Bateria focada de integridade/agenda/curvas: 67 passaram. Sintaxe Python dos arquivos selecionados validada. Este registro e um checkpoint do estado existente, nao certificacao de conformidade completa. Pendencias: testes de interface, mensagens/contratos de espelhamento retirado, historico M29 sem canal e integracao de planos antigos. Proxima missao: investigar essas falhas contra os contratos atuais, sem alterar regras para satisfazer expectativas antigas.


## 2026-11-20 - Supervisor automatico passivo e reparador

Implementacao autorizada: tarefa Windows a cada minuto para saude/ciclo/journal, auditoria horaria offline e vigilancia independente a cada cinco minutos. Interface Sistema Forex com indicador desabilitado para edicao manual, verde apenas com evidencias recentes e completas, amarelo pendente e vermelho falha. Cada item informa checado/erro/corrigido.

Prioridade operacional: removida a proposta de nova leitura sincrona do supervisor por ordem; a validacao patrimonial existente permanece. Telemetria limitada em fila, sem chamadas adicionais MT5, sem espera por disco e descarte em saturacao. Auditoria usa copias de leituras reais; falta ou expiracao vira pendencia. Reparador do painel/ciclo aciona mecanismo existente no mesmo ciclo, confirma por nova observacao e limita repeticao a cinco minutos. Reparador do Relatorio reconstrui encerramentos de dados nativos capturados, preserva backup e valida custos; nao muda setups, conta, selecoes, stops, lotes ou posicoes. Falhas sem causa conhecida nao recebem reparo especulativo.

Validacao: 96 testes focados passaram; sem ordem de teste. Medicao local 10 mil chamadas: mediana 0,0009 ms no caminho limitado e 0,008 ms com fila cheia; nao equivale a garantia de latencia completa no broker. Tarefas instaladas e executadas; coleta real e ciclo apos recarga confirmados. Reparador conciliou 771 encerramentos sem diferenca de custos e 27 curvas sem diferenca de estado/faixa. Teste havia produzido observacao simulada no runtime: removida para evidencia fora da coleta, retificacao registrada e publicacao sob pytest desabilitada.

Pendencias explicitamente preservadas: duas linhas legadas de julho ilegÃ­veis foram isoladas pelo leitor, sem apagar original nem inventar conteudo; 27 aceites ainda exigem historico nativo de ordens (717 outros confirmados como ORDEM_HISTORICA na copia). Ausencia de deal nao prova falha, pois ordens podem ser canceladas. Estado geral nao certificado verde. Futuro fechamento semanal e reinicio de Windows ainda exigem observacao natural; processo Windows depende de sessao do usuario. Nao foram executadas sete auditorias horarias nem garantida ausencia total de falhas.

Validacao final local: AppTest do Streamlit renderizou o indicador e os detalhes sem excecoes; checkbox desabilitado e desmarcado enquanto existem pendencias. Conferencia visual pelo Chrome nao concluida por timeout do controle. Tarefas Windows retornaram codigo 0; ciclo real avancou apos recarga. Estado final da auditoria PENDING: custos e 27 curvas conformes, 27 aceites aguardam historico de ordens. Nao afirmar verde ou sete auditorias horarias.


## 2026-11-25 - Validacao diaria e reparo do snapshot do Relatorio

Revisao externa confirmou 2.093 aceites contra ordens/deals/posicoes nativas,
3.751 tentativas com resultado e nenhuma tentativa orfa. A identidade Demo foi
comparada com os inicializadores e o terminal; conta Real preservada.

O snapshot de exibicao ainda nao refletia oito encerramentos recentes. O
reparador existente foi executado com backup recuperavel e validacao de
persistencia. Depois do reparo, 1.075 encerramentos e 27 curvas conferiram com
a captura operacional, incluindo custos, quantidade, saldo, estado e faixa.
Nao houve alteracao de codigo, estrategia, lote, stop ou posicao nesta auditoria.

Validacao: 96 testes focados passaram em copia isolada, incluindo identidade de
reinicio, cache vencido, prioridade de consultas, agenda, canais e reparador.
Nenhuma ordem de teste foi enviada. As 19 janelas coincidiram com o terminal
nas duas leituras; nove instrumentos nao avancaram ticks tambem no MT5 durante
a amostra proxima ao rollover. Isso nao comprova atraso exclusivo do cache.

Pendencias: validar sessao/avanco posterior desses instrumentos, ambiente
interno efetivo do processo e cobertura integral dos sinais anteriores ao envio
(inclusive NO_NEW_CANDLE). Duas linhas legadas ilegiveis continuam preservadas.
Os 18 resultados rejeitados foram agrupados por motivo e horario, sem atribuir
causa nao comprovada nem modificar protecoes. Estado global permanece PENDING.

Evidencias, backup e testes: TEMP/traderia_audit_nov25_ekwqs5m8, somente local.
Inicio, itens e conclusao registrados via application.operational_audit.event.
Este registro atualiza a validacao; nao representa nova instalacao ou recarga.


## 2026-11-27 - Substituicao da identidade Real solicitada pelo usuario

Conta Real configurada para 51618035 / PepperstoneBS-MT5-Live01 conforme
cadastro fornecido. Atualizados modulo dual, launcher manual e descricao do
atalho. Runtime separado real-51618035; historico real-51517136 preservado,
sem migrar tickets ou curvas. Controle local enabled=false/authorized=false.
Demo, estrategias e posicoes nao foram alteradas. Nenhuma ordem enviada.

Validacao: 14 testes isolados passaram (dual, reinicio Demo e regressao da
troca de identidade). Suite ampliada apresentou 18 falhas tambem reproduzidas
com core/dual_mt5.py anterior a alteracao; nao declarada aprovada.
Autenticacao nativa pendente: MT5 retornou -7, Unsupported authorization mode,
OTP or certificate password needed. Necessaria autenticacao interativa pelo
usuario; nao foi comprovada conexao nem recarga do processo Real instalado.
Backup local sem credenciais: TEMP/traderia_real_account_51618035_to0xs__c.


## 2026-11-28 - Inicializacao da nova conta Real

Login nativo confirmado na conta autorizada 51618035 / PepperstoneBS-MT5-Live01,
com trade_mode Real e permissoes da corretora. Controle operacional permanece
desativado. Atalho MT5 REAL e iniciador principal passam /login:51618035 ao
abrir o terminal Real; terminal Demo preservado. Corrigidos textos antigos
no painel. Senha nao armazenada em scripts. Credencial salva pertence ao MT5.
15 testes isolados aprovados. Atalho relido e confirmado. Reinicio completo
nao executado; reconexao apos reinicio ainda requer validacao natural.


## 2026-11-28 - Lotes e cesta exclusivos da Real autorizados

Real usa 0.01 normal e 0.02 reforco M29, inclusive copia dentro do M23.
Alvo financeiro M23/M29 Real +USD100; Demo permanece +USD1000 com lotes
anteriores. Provider rejeita lote Real divergente, sem arredondar para cima;
gestao de posicoes existentes usa volume nativo. Controle Real habilitado
por pedido explicito. Conta correta confirmada nativamente, sem posicoes
nem pendentes antes da ativacao. Novo worker confirmou WEEKLY_WINDOW_CLOSED;
nenhuma entrada fora da agenda e nenhuma ordem de teste enviada.
41 testes isolados aprovados: dimensionamento, limiares financeiros, cestas,
agenda e identidade. Execucao natural na proxima janela permanece pendente.
Backup local: TEMP/traderia_real_sizing_zfg7acm4. Sem senha nos arquivos.


## 2026-11-28 - Identidades fixas nos dois terminais e recuperacao Real

Leitura nativa confirmou Real 51618035 / PepperstoneBS-MT5-Live01 e Demo
61628148 / Pepperstone-Demo. Atalhos e iniciador fixam /login para cada
terminal, mantendo Demo portable e Real no terminal original. Worker Real
inicializa com login/servidor explicitos; divergencia permanece bloqueada.
Rotina de recuperacao sem navegador garante worker Real somente quando
controle previamente autorizado, inclusive se ciclo Demo ja estiver recente.
15 testes isolados passaram; nenhuma ordem de teste. Reinicio Windows completo
nao realizado. Backup local TEMP/traderia_fixed_accounts_dcncnlrk.


## 2026-11-28 - Auditoria diaria apos fechamento semanal

Demo autorizada conferida nos scripts, ambiente efetivo do processo e MT5.
Agenda mantem novas entradas desligadas; ciclo e worker Real atualizam.
Persistem as mesmas 3 posicoes Demo XAUUSD da sexta, sem pendentes; Real sem
posicoes. Nao reenviado fechamento em mercado fechado nem alterada conta Real.
1230 encerramentos sem diferenca de custos; 27 curvas reconciliadas em
quantidade, saldo, estado e faixa. 4094 tentativas/resultados sem orfas;
2399 aceites confirmados em dados nativos. Sem novas tentativas em 24h;
30 rejeicoes desde sexta agrupadas em 11 motivos com horarios.
Duas leituras de 19 ativos: 18 coincidem no ultimo candle, sem avanco tambem
no MT5; BTCUSD avanca ticks nativos, com cache ainda de sexta e entradas
suspensas. Convergencia na reabertura permanece pendente, sem forcar envio.
142 testes focados passaram em copia isolada; persistencia isolada confirmada.
Nenhuma ordem de teste, estrategia, lote, stop, conta ou posicao alterados.
Pendentes: fechamento das 3 posicoes, calendario especial, retomada natural
domingo, reinicio Windows, cobertura integral pre-envio e 2 linhas legadas.
Supervisor horario PENDING por captura vencida; nao certificado verde.
Evidencias e conclusao por item: TEMP/traderia_audit_nov28_m2llqa4u.
Inicio e conclusao reais registrados via application.operational_audit.event.


## 2026-11-28 - Lotes e cestas nos quadros MT5

Quadros Demo e Real exibem lote normal M23, reforco M29 e alvo de lucro das cestas M23/M29. Demo: 0,10 / 0,20 e US$ 1.000 por cesta; Real: 0,01 / 0,02 e US$ 100 por cesta. Mudanca somente de apresentacao, sem alterar politica operacional. 23 testes de controles e renderizacao passaram em copia isolada. Expectativa legada do teste de inicializacao Demo atualizada para a identidade autorizada 61628148.


## 2026-11-29 - Auditoria diaria da reabertura

Abertura automatica registrada 18:05:04 BRT; ciclos Demo e Real avancando. Identidade Demo 61628148/Pepperstone-Demo conferida nos iniciadores, ambiente dos processos e terminal portable. Real 51618035 conectada, sem posicoes/pendentes, inalterada. 4094 tentativas/resultados sem orfas, 2399 aceites conciliados, 1230 encerramentos sem diferenca de custos, 27 curvas sem divergencia.

Leitura final 19:01:55 BRT: 6 ativos avancaram o candle nativo; cache alinhado em todos os 19. Ouro ainda sem nova cotacao. Correcao de codigo nao necessaria para esta convergencia; execucao natural permanece pendente.

110 testes focados passaram em copia isolada (incluindo restart_demo_account); persistencia isolada aprovada. Observacoes pre-envio deduplicadas registram filtros, NO_NEW_CANDLE e TEMPORAL_BLOCKED; cobertura de todos os sinais nao comprovada. Tres posicoes Demo XAUUSD de sexta ainda abertas; nenhuma ordem enviada ou posicao alterada. Duas linhas legadas ilegiveis preservadas. Sem reparo especulativo, reinicio ou alteracao de estrategia. Inicio, itens, conclusao com pendencias e atualizacao final registrados no log. Evidencias locais: C:\Users\evcab\AppData\Local\Temp\traderia_audit_nov29_t6yz1jiq.

Calendario consultado: https://pepperstone.com/en/about-us/trading-hours (GMT+2: Forex00:01 e Gold01:01 na segunda, equivalentes a domingo19:01/20:01 BRT). Especificacao individual no terminal e nova execucao natural permanecem pendentes. Auditoria diaria nao equivale a monitoramento continuo.


## 2026-11-29 - Real segue entradas Demo confirmadas

Pedido explicito: Demo como referencia unica dos sinais/canais; Real com lote normal 0,01, reforco 0,02 e cesta US$100. Causa da divergencia: gate patrimonial M29 recusava Real; trabalhador Real recalculava decisoes independentes. Nova rota consome journal Demo e evidencia nativa passiva recente, confirma preenchimento integral e posicao ainda aberta, sem conectar novamente ao terminal Demo. Gestao e protecoes Real preservadas. Sem copia de ordens anteriores a ativacao; prazo maximo de 120s; evidencia ausente/vencida bloqueia. Reserva SQLite persistida antes do envio, conciliacao de resultado incerto e nenhuma repeticao automatica; ticket da dupla M23/M29 traduzido para o ticket Real.

Testes: bateria ampliada 182 aprovados e dois subtestes; 16 testes especificos finais aprovados (incluem Real M29 sem recalcular curva propria e resposta inconclusiva). Testes antigos de lote Real atualizados ao contrato 0,01; teste do worker agora exige consumo da Demo e ausencia de avaliacao independente. Backup local TEMP/traderia_demo_follow_backup_abkuo5xk. Nenhuma ordem de teste. Nova execucao natural ainda pendente; precos, rejeicoes e resultados entre contas podem diferir.

Instalacao confirmada: worker Real recarregado, conta autorizada e FOLLOW_WAITING_DEMO com entry_source DEMO_CONFIRMED; ciclo avancou. Primeira copia natural permanece pendente.


## 2026-11-29 - Despacho paralelo autorizado Demo/Real

Usuario substituiu copia apos execucao Demo por despacho independente das duas contas a partir da mesma decisao validada na Demo. Publicacao duravel ocorre no limite final de transporte Demo apos identidade, permissoes, canal, SL/TP, margem e agenda, antes de order_send. Real consome sem esperar aceite Demo, preservando suas verificacoes locais e lotes 0,01/0,02/cesta100. Pode haver aceite em apenas uma conta ou precos diferentes; simultaneidade exata nao e prometida.

Fila SQLite com identidade, payload e correlacao; intencao repetida bloqueada, validade 3s, expiracao registrada sem reenvio. Reservas Real e conciliacao de incerteza persistem. Gestao das cestas mantida em ciclos de aproximadamente10s; entre ciclos a fila e consultada a cada50ms, sem consultas MT5 quando vazia. Removida geracao redundante de sinais da rota ativa Real.

166 testes e dois subtestes aprovados; depois do ajuste de fechamento das conexoes SQLite, 40 testes focados aprovados. Teste confirma consumo Real sem resposta Demo. Benchmark isolado de30 publicacoes: mediana7,49ms, maximo9,12ms; nao mede latencia broker nem garante sincronismo natural. Backup TEMP/traderia_parallel_backup_v5i3d7zq. Configuracao local ativada; Real e painel Demo recarregados. Nenhuma ordem de teste; primeira execucao natural e medicao do desvio de despacho pendentes.


## 2026-11-29 - Curva Real abaixo dos graficos Demo

Relatorio ganhou painel patrimonial Real abaixo do grafico principal, de cada modelo e de cada fonte/ativo. Historico Real completo separado, base zero, resultado liquido incluindo comissao/swap/taxas; apenas posicoes integralmente encerradas, deduplicadas por deal. Conta Real autorizada validada; leitura nativa em processo isolado e cache visual de60s. Nenhuma curva Demo/continuidade importada para a Real. Contribuicao M7 e metadados de filtro usam apenas registros Real disponiveis. Data do fechamento exibida no dominio da corretora.

Consulta indisponivel mostra aviso, nunca saldo zero fabricado. Sem encerramentos mostra mensagem e aguarda o primeiro fechamento. Leitura nativa confirmou duas posicoes Real abertas e zero encerramentos. 10 testes aprovados, incluindo renderizacao Streamlit com dados, sem dados e erro, separacao de ativo/fonte, custos/deduplicacao e rejeicao de conta Demo. Sintaxe do painel validada. Backup TEMP/traderia_real_chart_backup_7i4m45kw. Somente apresentacao/leitura, sem alterar sinais ou enviar ordens de teste.


## 2026-11-30 - Filtro patrimonial para todas as novas entradas Real

Usuario confirmou Demo inalterada e Real somente com permissao M29 da curva Demo por fonte/ativo. Implementado real_equity_entry_gate: consome observacao passiva m29_sequence da Demo autorizada, rejeita ausencia/erro/idade superior a180s/horario futuro/identidade divergente/fonte desconhecida. Recalcula a mesma permissao com memoria de rompimento; resultados reutilizados por versao da observacao e fonte. Sem consulta extra MT5 e sem alterar o envio Demo. Real normal0,01, reforco0,02 e cesta100 preservados; gestao de posicoes e pareamento original/reforco mantidos.

Follower registra FILTERED duravelmente e motivo no log, sem reproduzir posteriormente uma decisao bloqueada. Provider revalida permissao antes de enviar, inclusive dentro do bloqueio de envio existente. Decisoes aceitas guardam referencia e evidencias no plano. Nao cancela retroativamente pendentes nem fecha posicoes existentes.

Validacao isolada:182 testes e2 subtestes passaram. Primeira execucao dos testes no checkout teve5 falhas Demo ao ler configuracao operacional local; mesma bateria em copia sem runtime passou integralmente. Testes cobrem validade/identidade, canal ausente, memoria M29, origem do reforco, bloqueio persistente e revalidacao. Medicao local M18:121,4ms primeiro calculo,0,7ms cache; nao equivale a latencia broker.

Backup local: TEMP/traderia_real_gate_backup_tcvf_2_4. Recarregado somente worker Real, PID25604; status de13:33:49UTC confirmou REAL_DEMO_M29_PERMISSION_V1, conta51618035 e conexao autorizada. Demo avancou13:33:50UTC sem reinicio. Zero entregas inconclusivas antes da recarga. Nenhuma ordem de teste; primeira entrada natural com o filtro novo permanece pendente.

## 2026-11-30 - Graficos MT5 com marcacoes nativas

Pedido explicito do usuario: retirar TraderIAVisualSignals de todos os graficos da conta Real e impedir retorno automatico. Removidas instancias pela interface; autoanexacao desativada antes da retirada final. Codigo passa a iniciar com ShowVisualSignals=false, HideNativeTradeLevels=false e AutoAttachToOpenCharts=false. Com visual desligado, nenhuma politica de anexacao/ocultacao e aplicada e objetos proprios sao limpos. Template nao inclui mais o indicador customizado.

Exportacao de dados e gestao operacional Python preservadas: a rota legada de exportacao tambem aciona Position Manager, portanto nao foi desligada para uma mudanca de apresentacao. Indicador preserva exportacao nativa quando instalado explicitamente. Nenhuma ordem enviada ou modificada pelo agente.

Compilacao MetaEditor: zero erros e zero avisos. Tres testes existentes e quatro subtestes aprovados. EX5 e fonte instalados somente no terminal Real; hashes da compilacao e instalacao iguais. Backup local em TEMP/traderia_visual_native_20261130_171649/backup_real. Demo nao alterada. Proximo acompanhamento: eventual reaplicacao manual deve respeitar padrao sem overlay; nao e necessario reiniciar robo ou terminal.

## 2026-11-30 - Versionamento do TP Real um tick antecipado

Usuario solicitou commit e push do ajuste local ja existente. Para novas entradas Real oriundas do despacho paralelo Demo, TRADERIA_REAL_TP_ONE_TICK=1 aproxima TP positivo em um trade_tick_size (BUY subtrai; SELL soma). Preserva Demo, entradas sem TP, posicoes existentes, alteracoes de ordens, lote e SL. Confere identidade, alvo-fonte, grade, spread e distancias minimas/stops/freeze; se nao validar, preserva request original. Plano registra alvo original e aplicado. Ativacao continua opt-in; este versionamento nao reinicia nem ativa executor.

Validacao: 18 testes isolados com provider falso aprovados; diff sem erros de whitespace. Nenhuma ordem de teste enviada. Alteracoes de pesquisa e realized_equity_structure fora deste commit. Proximo acompanhamento: persistencia da ativacao em futuros reinicios depende do iniciador/configuracao utilizados.

## 2026-11-30 - Saidas nativas por modelo no executor Real paralelo

Corrigida omissao da rota ativa: apos gates das cestas e antes do follower, chama manage_mt5_open_execution_positions. O servico reconstrui planos apenas dos tickets abertos e aceitos no journal da propria conta e encaminha todos ao PositionManager existente. Preserva source_operational_model/source_stop_management (incluindo M18 sem TP), autorizacao da conta e configuracao assisted. Sem geracao de novas entradas, sem JSON visual e sem leitura de tickets da Demo. Excecao de gestao interrompe o ciclo antes de consumir novas entradas. Rotas de agenda, gestao sem entradas e alvos das cestas permanecem inalteradas.

Validacao em diretorios temporarios sem runtime: 19 testes da integracao/ciclo e 90 testes de regressao, mais 7 subtestes, aprovados. Casos cobrem M18 SELL sem TP com RSI/SMA/HOLD e assisted ligado/desligado, passagem de todos os planos sem filtro exclusivo M18, falha antes do follower e ausencia de geracao/exportacao visual. Saidas simuladas somente; nenhuma ordem de teste. Codigo salvo e publicado por pedido explicito. Processo Real existente NAO reiniciado: ativacao operacional requer reinicio pelo usuario; ate la o processo antigo nao possui esta chamada nova. Correcao nao garante igualdade temporal de saidas entre contas.

### 2026-11-30 - Inicio Real em segundo plano com um tick persistente
- Ambiente normal do executor Real preserva TRADERIA_REAL_TP_ONE_TICK=1.
- Status informa um tick ativo e versao da gestao de saidas registradas.
- Script restart_real_background.ps1 oferece CheckOnly sem mutacao e migracao manual: valida conta, servidor, status recente, PID, caminho e instante de criacao; aguarda encerramento; inicia oculto com logs separados; confirma novo PID e ambos os recursos pelo status.
- Bloqueio exclusivo existente do executor preservado contra duplicacao. Timeout exige inspecao, sem repetir automaticamente o reinicio.
- Validacao: 37 testes passaram (dual MT5, gestao de saidas registradas e um tick); precheck no processo atual aprovado. Atalho local atualizado com backup temporario.
- Executor em curso nao reiniciado pelo agente. Migracao depende da ativacao final pelo usuario; nao afirmar segundo plano ativo antes de verificar status novo.

### 2026-11-30 - Migracao em segundo plano confirmada
- Usuario executou a ativacao e fechou a janela do PowerShell.
- Verificacao posterior, somente leitura: unico executor Real ativo; status atualizado em duas leituras sucessivas; ajuste de um tick e gestao RECORDED_SOURCE_EXITS_V1 confirmados no novo processo.
- Registro de gestao de posicoes atualizado e log de erro do inicio em segundo plano vazio na verificacao.
- Migracao operacional concluida; nao depende de manter a janela PowerShell aberta. TraderIA e terminais continuam necessarios.

### 2026-11-30 - Correcao da montagem de canais do Relatorio
- Reproduzido ValueError na continuidade: registros sem horario N/D eram validados antes da selecao das fontes M23 e encerramentos confirmados.
- Filtro de fonte e encerramento movido antes da validacao temporal. Encerramento elegivel com horario invalido continua falhando explicitamente; nao inventa nem descarta silenciosamente evidencia relevante.
- 11 testes passaram; leitura offline do snapshot real montou 27 grupos em 0,82 s apos a correcao.
- Snapshot de cerca de 159 MB, com grande volume em plan_snapshot; leitura isolada medida em 5,9 s. Investigacao da lentidao geral permanece aberta.
- Endpoint local respondeu; endpoint publico recusou consulta sem sessao (403), sem comprovar indisponibilidade para usuario autenticado.
- Nao reiniciado executor nem enviadas ordens. Validacao visual no navegador e carregamento da correcao ainda pendentes; horario de gravacao do snapshot nao prova sozinho atraso pois assinatura considera historico fechado.

### 2026-11-30 - Relatorio sem blocos da conta Real
- A pedido do usuario, removidas as quatro chamadas de renderizacao da curva Real no Relatorio (grafico principal e secoes por modelo/fonte, inclusive estados vazios).
- Modulo de curva Real e historico preservados para futura aba especifica; nenhuma nova aba criada nesta etapa.
- Validacao: sintaxe Python e diff aprovados. Nenhuma alteracao de execucao, ordens ou dados financeiros.
- Removidas consultas/renderizacoes repetidas da Real nesta tela; ganho de desempenho e estado visual ainda nao medidos apos carregamento.

### 2026-11-30 - Exibir somente ultimo canal no Relatorio
- Usuario solicitou retirar canais historicos do desenho. Renderizador seleciona o segmento atual antes do recorte e desenha somente suas duas bordas e bases, sem substituir por canal antigo quando o atual acaba de formar.
- Calculo mantem historico completo; parametros visuais fixados em pivos, confirmacao 1 e sensibilidade 1, como referencia das fontes M23. Curvas agregadas permanecem identificadas como descritivas, nao equivalem a referencia operacional por fonte e ativo.
- Historico financeiro e regras de execucao preservados. Retirados controles de canais historicos e parametros de estudo divergentes.
- Validacao de canais, pivos, esquema Vega e agrupamento por fonte executada; ganho de desempenho visual ainda requer medicao no navegador.

### 2026-11-30 - Leitura de risco aguarda consulta concorrente com prazo total limitado
- Diagnostico: logs MT5_READ_BUSY; consulta isolada de quatro posicoes respondeu em 0,55-0,56 s. Nao comprovada desconexao do terminal.
- Leitura positions pode aguardar slot ate o prazo configurado, em vez do limite fixo de 1 s. Espera e subprocesso compartilham um unico deadline; dados vencidos continuam descartados e entrada bloqueada quando nao confirmada.
- 12 testes passaram: prioridade operacional, cache vencido, recuperacao, orcamento restante e nao iniciar sonda apos prazo esgotado.
- Painel anterior reiniciado com autorizacao; confirmada visualmente remocao dos blocos Real e texto de ultimo canal. Processo Real preservado. Retomada Demo confirmou falha de concorrencia e motivou este ajuste.
- Validacao natural apos carregamento e latencia completa de reforcos ainda pendentes; nao equivalem aos testes unitarios.

### 2026-11-30 - Validacao natural apos ajuste da leitura
- Processo do painel iniciado apos a correcao; novo ciclo Demo concluido as 22:33 BRT com AGUARDANDO_PLANO / SEM_GATILHO_VALIDO, sem M23_RISK_READ_ERROR nesse ciclo.
- Navegador integrado confirmou Relatorio completo, ausencia dos blocos patrimoniais Real e legenda de ultimo canal.
- Isto confirma recuperacao observada, nao ausencia de reincidencia nem latencia ate proxima entrada natural de reforco. Executor Real nao reiniciado.


### 2026-11-30 - Rastreio leve dos canais patrimoniais
- Missao 20261130_CHANNEL_HEALTH_TRACE, autorizada pelo usuario. Supervisor passivo acompanha referencias por fonte/ativo, invalida apenas historico alterado ou versao do calculo e compara pivos, limites, inclinacao, estado, zona e permissao do ultimo canal.
- Recibos assincronos dos calculos ja existentes na avaliacao Demo, revalidacao de reforcos e secao de canais do Relatorio. Pendencia nao vira sucesso nem falha inventada; ausencia de candidato pode manter etapa sem evidencia. Sem novas leituras MT5, ordens, bloqueios ou reparos automaticos por divergencia de canal.
- Auditoria horaria ampliada para sequencia liquida completa e geometria, preservando conciliacao independente do Relatorio. Executor Real e regras operacionais preservados.
- Validacao final: 167 testes passaram. Com 27 grupos, conferencia inicial entre 0,96 e 1,48 s; repeticao sem alteracao entre 78 e 235 ms, zero canais recalculados. Custos de auditoria; nao representam latencia ate entrada.
- Rastreio detectou tres curvas do Relatorio com um encerramento atrasado (M10/M18/M20 XAUUSD). Secao por fonte/ativo passa a usar referencia operacional compacta e recente do supervisor, com aviso explicito e fallback historico quando indisponivel. Leitura/preparo dos 27 grupos ~57 ms, snapshot ~573 KB; relatorio completo e seus totais mantem ciclo proprio. Nao e validacao visual de todos os graficos.
- Contrato: docs/architecture/CHANNEL_HEALTH_TRACE.md. Runtime local permanece fora do Git; pesquisas anteriores nao entram nesta missao.

- Ativacao confirmada em 2026-11-30 por volta de 23:10 BRT: supervisor agendado e novo painel produzindo recibos; 27/27 grupos do calculo da secao de canais correspondem a referencia atual, sem divergencias. Demo concluiu ciclo posterior ao reinicio; executor Real original permaneceu ativo com TP um tick e gestao de saidas registrados. Selecao e estado online preservados byte a byte.
- Etapas sem candidato natural continuam PENDING; nenhuma entrada foi provocada para validar a trilha. Nao foi possivel inspecionar visualmente via CUA (timeout de service_info); confirmacao por recibos reais do processo da pagina, supervisor e estados de runtime. Latencia total da pagina/entrada nao foi medida.


### 2026-12-01 - Supervisor acompanha memoria e protecao RAM
- Missao 20261201_SUPERVISOR_RAM_HEALTH, solicitada e ativada pelo usuario. Checagem passiva independente de RSS do painel e identidade do guard, integrada ao supervisor de um minuto. Aviso preventivo em 80% do limite ativo (1280/1600 MB); limite de reinicio existente preservado.
- Guard publica heartbeat atomico no inicio/fim de cada ciclo, identidade com PID e inicio do processo e tentativa de recuperacao antes de parar/iniciar painel. Nao basta processo aberto: heartbeat e conclusao precisam ser recentes. Reinicio so e confirmado pelo supervisor com novo painel, resposta, ciclo posterior e memoria abaixo do limite; confirmacao historica preservada separadamente da saude atual.
- Monitor nao envia ordens, nao reinicia processos nem muda gates de entrada. Rotinas automaticas anteriores permanecem ativas; nao foi adicionado outro mecanismo de reinicio. psutil ja instalado passa a constar em requirements.txt.
- Validacao: 67 testes passaram; sintaxe PowerShell aprovada. Medicao independente em cerca de 89 ms. Ativacao reiniciou SOMENTE o guard; painel e executor Real mantiveram PID e instante de inicio. Heartbeat novo concluido e itens de memoria/protecao publicados no supervisor; consumo observado ~1232 MB, abaixo de 1600 MB.
- Nao provocado reinicio por excesso de memoria: confirmacao completa de uma nova recuperacao aguardara ocorrencia natural. Outras pendencias do supervisor nao foram mascaradas. Interface existente le a lista de checks do estado e recebe os novos itens sem reiniciar o painel.


### 2026-12-01 - Real segue decisao Demo sem veto patrimonial adicional
- Missao 20261201_REAL_FOLLOW_DEMO_POLICY. Usuario autorizou explicitamente a Real seguir em paralelo a decisao validada da Demo e retirar somente o filtro patrimonial adicional M29 da Real. Esta decisao substitui a politica adicional de 2026-11-30; as regras de canal e transicao aplicadas pela propria Demo permanecem iguais.
- Follower e revalidacao no provider deixam de chamar real_equity_entry_gate. Contrato ativo DEMO_VALIDATED_PARALLEL_NO_EXTRA_EQUITY_V2; status real_equity_entry_filter=DISABLED_FOLLOW_DEMO. Decisao publicada no limite de envio Demo, sem esperar aceite da corretora Demo; validade de 3 s, identidade, prova do payload, idempotencia, conciliacao e mapeamento de pares preservados. Registros FILTERED antigos nao sao reenviados.
- TP da Real permanece um tick mais proximo quando valido; sem TP continua sem TP. Lotes Real 0,01/0,02, cesta de USD 100, stops, agenda, margem, limites de posicoes e saidas proprias dos modelos preservados. Despacho paralelo nao garante aceite, preco ou instante identicos nas duas contas.
- Validacao: 105 testes direcionados passaram. Bateria ampliada no workspace teve cinco falhas de testes Demo sensiveis a configuracao local; a mesma bateria em copia isolada dos arquivos atuais, sem runtime operacional, passou com 253 testes e dois subtestes. Testes cobrem fontes M1/M2/M5/M7/M8/M10/M18/M20/M29, prova vencida, politica no status e ausencia de reenvio dos filtrados historicos.
- Ativacao autorizada confirmada em 2026-12-01 19:31 BRT: reiniciado somente executor Real, de PID 25428 para 19080, apos status recente de espera e nenhuma entrega CLAIMED. Novo status confirmou politica V2, filtro adicional desligado, TP um tick e RECORDED_SOURCE_EXITS_V1. Processo unico em segundo plano; nao reiniciados painel, Demo ou terminais, nem provocadas ordens de teste. Confirmacao de configuracao em execucao, sem afirmar preenchimento natural posterior.
- Proximo acompanhamento: observar naturalmente a proxima decisao compartilhada e resultados independentes das corretoras, sem disparar ordens para teste. Outras alteracoes locais de memoria/supervisor e pesquisas fora desta missao permanecem excluidas do commit.

### 2026-12-02 - Restauracao da Real paralela a Demo
- Missao 20261202_RESTORE_REAL_DEMO_FOLLOW, autorizada pelo usuario com "Restaura". Revertido ff8ead2, restaurando a politica anterior de 98105e8: DEMO_VALIDATED_PARALLEL_NO_EXTRA_EQUITY_V2 e DISABLED_FOLLOW_DEMO. Original e M29 acompanham as decisoes validadas da Demo, sem permissao patrimonial adicional na Real.
- Preservados TP um tick mais proximo quando aplicavel, ausencia de TP nos planos sem alvo, gestao de saidas RECORDED_SOURCE_EXITS_V1, lotes e cesta proprios da Real, idempotencia, TTL, agenda, margem e demais protecoes. Entregas historicas FILTERED nao sao reenviadas. Nenhuma ordem foi enviada para teste.
- Validacao isolada sem runtime operacional: 218 testes e dois subtestes passaram em 19,26 s. Atalho de reinicio atualizado para confirmar explicitamente V2, filtro desligado, um tick e saidas registradas antes de anunciar sucesso.
- Estado observado em 2026-12-02 12:59 BRT: executor PID 27412 ainda publica V3/DEMO_M29_PERMISSION_REQUIRED com um tick ativo. Restauracao do codigo concluida; ativacao no processo Real PENDENTE. O usuario deve executar o atalho TraderIA Real - Reiniciar com 1 tick e confirmar ATIVAR. Apos isso, conferir status recente V2/DISABLED_FOLLOW_DEMO; nao confundir commit com ativacao. Painel, Demo, terminais e posicoes nao foram alterados nesta restauracao.
- Alteracoes locais de memoria/supervisor e pesquisas nao relacionadas foram preservadas e excluidas desta missao.
### 2026-12-02 - Filtro opcional de volatilidade XAUUSD Real (preparado, desligado)
- Missao 20261202_REAL_GOLD_VOLATILITY_FILTER. Usuario autorizou implementar/testar, proibindo ativacao e reinicio da Real. Default desligado; nenhuma configuracao operacional foi habilitada. A restauracao anterior V2 foi confirmada ativa pelo usuario e por status recente em 13:02/13:06 BRT, PID 18240, TP um tick e gestao de saidas preservados.
- Implementado REAL_GOLD_CLOSED_M5_V1: pausa novas entradas originais/reforcos de ouro na Real apos M5 fechado em alta >=3x media das 12 amplitudes anteriores; congela ATR14 Wilder pre-pico. Registra toque posterior na SMA20 anterior; libera somente com ATR14 fechado <=1,5x referencia e apenas para novos sinais. Sem reenvio de bloqueados, cancelamento de pendencias ou interferencia nas saidas.
- Estado incremental persistente, cache por M5, revalidacao no transporte. Desligado sem leituras de mercado; erros com filtro ligado vetam apenas ouro. UI separada com salvamento explicito, default desligado e confirmacao de versao carregada. Reversao por desmarcar e salvar. Formulario nao inicia/reinicia executor.
- Testes offline isolados: 390 testes e 11 subtestes aprovados; fixture de 02/12 com 140 prefixos causais e reinicios. Custo CPU ~22 ms para 3444 candles e 0,017 ms incremental; nao inclui consulta MT5 nem latencia operacional completa.
- Atribuicao exploratoria das operacoes 600-1379 resultou US$ 15757,44 versus US$ 12417,14 sem filtro; 51 excluidas, 10 vencedoras. Nao reproduz US$ 15538,34 do prototipo externo e nao valida a estimativa de US$ 152,80 na Real. Sem backtest integral de cestas/canais nem promessa de ganho. Dados pesados e resultados locais fora do Git.
- Contrato, ativacao, reversao e limites em docs/architecture/REAL_GOLD_VOLATILITY_FILTER.md. PENDENTE: usuario carregar versao do painel/executor e decidir ativacao; nenhuma confirmacao de funcionamento ao vivo deste filtro. Alteracoes locais preexistentes de memoria/supervisor e pesquisas excluidas do commit.
### 2026-12-02 16:39 BRT - Ativacao solicitada, carregamento pendente
- Usuario solicitou "Ative". Configuracao local do filtro salva com enabled=true e REAL_GOLD_CLOSED_M5_V1; runtime nao versionado.
- Precheck do atalho aprovado, sem encerrar/iniciar processos. Executor atual PID 18240 ainda nao publica gold_volatility_filter: configuracao preparada NAO equivale a filtro ativo.
- Proximo passo manual: executar TraderIA Real - Reiniciar com 1 tick e confirmar ATIVAR. Depois conferir novo processo, status recente, gold_volatility_filter.enabled=true, versao esperada e estado READY/PAUSED (DATA_UNAVAILABLE exige diagnostico). Confirmar tambem TP um tick e RECORDED_SOURCE_EXITS_V1.
- Nenhuma ordem enviada, nenhum processo reiniciado e nenhum teste financeiro provocado. Painel atual ainda requer carregar a versao nova para exibir o formulario. Reversao da solicitacao: set_enabled(False), ou desmarcar e salvar no formulario atualizado.
### 2026-12-02 - Correcao de escopo: volatilidade na Demo antes de compartilhar
- Usuario confirmou "E assim que eu quero": filtrar XAUUSD na Demo e compartilhar apenas a decisao liberada com a Real em paralelo. Substitui a proposta exclusiva da Real. Contrato atual: docs/architecture/DEMO_GOLD_VOLATILITY_FILTER.md.
- Removidos os vetos de volatilidade do follower/worker Real. Provider Demo verifica antes de substituir pendencia e imediatamente antes de publicar/enviar; bloqueio impede tanto a ordem Demo quanto o sinal Real. Original e reforcos, BUY/SELL. Real mantem TP um tick quando houver, lotes/cesta e saidas existentes.
- Regra M5/ATR/SMA preservada. Journal pequeno descarta sinais bloqueados inclusive apos liberar, desativar e reiniciar. Sinal novo exige candle fechado posterior a liberacao. Posicoes, pendencias existentes, SL/TP e outros ativos preservados; sem fila ou envio automatico na liberacao.
- Validacao isolada: 391 testes e 11 subtestes passaram. Inclui veto antes do despacho, liberacao antes do aceite Demo, ausencia de segundo veto Real, fixture causal 02/12, saidas/SL/TP e um tick. Nao foi executado backtest completo da nova politica conjunta de cestas/canais.
- Configuracao antiga exclusiva Real desativada. Solicitacao local Demo salva enabled=true, DEMO_GOLD_CLOSED_M5_V2, conta Demo do supervisor. Ainda SEM comprovacao de carregamento no processo Demo (recibo inexistente as 16:47 BRT). Nao confundir configuracao com ativacao. Nenhum processo reiniciado e nenhuma ordem enviada para teste. O antigo passo de reiniciar SOMENTE a Real esta superado; e necessario carregar a versao nova no painel/processo Demo.
- Arquivos runtime permanecem fora do Git. Alteracoes locais preexistentes de memoria/supervisor e pesquisas preservadas e excluidas da missao.
### 2026-12-02 - Confirmacao manual para carregar filtro Demo
- Solicitacao de ativacao reiterada. Filtro Demo segue configurado ligado, mas recibo de avaliacao ainda ausente. Criado scripts/carregar_filtro_demo.ps1: valida identidade do unico painel na porta 8532 e guard recente; exige ATIVAR antes de encerrar somente o painel e aguarda recuperacao pelo guard existente. Nao inicia outro executor nem encerra Real/MT5.
- Sintaxe PowerShell e modo -CheckOnly aprovados. Nenhum reinicio executado pelo agente. Janela interativa preparada para a acao final do usuario; novo painel saudavel nao equivale a confirmacao do filtro. Conferir ciclo Demo e recibo de avaliacao apos carregar a sessao.
### 2026-12-02 - Mensagens do supervisor para o filtro de ouro
- Usuario solicitou incluir o filtro nas mensagens de checagem. Novo observador passivo le configuracao/recibo pequenos, valida identidade Demo, versao, configuracao, PID do painel e idade da evidencia. Sem consulta MT5, recalculo, ativacao, desativacao ou reinicio.
- Item "Filtro de volatilidade do ouro - Demo e Real" distingue desligado, solicitado sem confirmacao, PAUSED saudavel (toque SMA20, ATR e limite), READY para novo sinal, dados indisponiveis e evidencia antiga. Ausencia de candidato/recibo recente e PENDING, nao falha inventada. Nao adiciona bloqueio global nem reparo automatico; o veto operacional continua exclusivamente na Demo antes do compartilhamento.
- Mensagem de eventos inclui a explicacao do filtro e registra mudanca de estado mesmo quando a cor geral do supervisor nao muda. Alertas de falha usam o canal local existente, sem destinatarios externos.
- Validacao isolada: 79 testes passaram. Checagem agendada de 16:55 BRT ja publicou o item PENDING: solicitado ligado, ainda sem avaliacao Demo registrada. Isso confirma integracao no supervisor, NAO ativacao do filtro no executor. Nenhuma ordem ou reinicio para teste.
- Alteracoes anteriores nao relacionadas em supervisor/memoria foram preservadas no workspace e excluidas do commit por selecao dos trechos desta missao.
### 2026-12-02 17:00 BRT - Ativacao natural confirmada apos acao manual
- Usuario informou ter digitado ATIVAR na confirmacao. Guard recuperou painel Demo as 16:58; novo processo PID 31412. Ciclo Demo posterior confirmado as 17:00, mantendo as protecoes de posicoes existentes.
- Recibo real da Demo de 16:59:52 confirma DEMO_GOLD_CLOSED_M5_V2, enabled=true, READY, error=null e PID do painel atual. Toque SMA20 registrado; ATR14 3,1954 contra limite 6,3558 (referencia pre-pico 4,2372). Liberado para avaliar sinal NOVO, sem gerar ou reaproveitar ordem pela liberacao.
- Executor Real permaneceu PID 18240, politica paralela V2 sem veto adicional, TP um tick e RECORDED_SOURCE_EXITS_V1. Nao foi reiniciado nesta ativacao. Configuracao exclusiva antiga da Real permanece desligada.
- Confirmacao de configuracao/avaliacao em funcionamento, nao promessa de preenchimento ou de resultado financeiro. Nenhuma ordem foi provocada para teste.
### 2026-12-02 - Checagem periodica M5 do filtro de ouro
- Missao 20261202_DEMO_GOLD_PERIODIC_M5, autorizada pelo usuario. Ciclo online Demo chama a observacao ao terminar, inclusive sem candidato ou apos retorno antecipado da gestao de risco. Usa o mesmo guard, lock, estado e cache da admissao; nao cria processo, conexao ou emissor de ordens adicional.
- A cada novo M5 fechado, processa incrementalmente os candles ainda nao avaliados; dentro do mesmo M5 reutiliza o calculo. Recibo compacto no maximo a cada 30 s, ou imediatamente quando a leitura/estado muda. Registra heartbeat periodico, instante da consulta e ultimo M5 fechado em UTC. Candle em formacao ignorado; faltas de dados continuam vetando ouro antes do despacho.
- Supervisor exige evidencias recentes do ciclo periodico e do ultimo M5 fechado; falta de candidato deixa de justificar atraso. Sem novo reparo automatico, bloqueio global ou envio de ordens. Real, TP um tick, saidas, lotes e estrategia do filtro preservados.
- Validacao isolada: 60 testes direcionados aprovados. Ampliada: 276 testes e 397 subtestes aprovados, quatro falhas reproduzidas na baseline HEAD sem a mudanca (Research Constants, dois contratos antigos M29 e snapshot da API). Nao alterados esses contratos fora do escopo. Testes sem conexao operacional ou ordens reais.
- Codigo concluido; carregamento no processo Demo e evidencia periodica ao vivo ainda pendentes nesta etapa. Alteracoes preexistentes de memoria/supervisor e pesquisas preservadas fora do commit.

### 2026-12-02 17:22 BRT - Checagem periodica carregada e confirmada
- Recarga autorizada do painel Demo: precheck validou listener exclusivo e guard recente; encerrado apenas PID 31412. Guard existente recuperou painel PID 8896 as 17:19. Sessao local recarregada; Real permaneceu PID 18240 com TP um tick e RECORDED_SOURCE_EXITS_V1.
- Recibo DEMO_CYCLE de 17:21:25 e 17:22:05 confirmou periodic_checked_at renovado e ultimo M5 fechado 17:15-17:20 BRT; leitura de mercado permaneceu a mesma dentro desse M5 (cache). Filtro READY, sem erro, ATR14 3,053149; referencia pre-pico preservada 4,237193. Supervisor agendado de 17:21:43 confirmou item OK.
- Demo retomou ciclo normal: ACCEPTED em 17:21:25 e REJECTED por posicoes existentes em 17:22:21. Nenhuma ordem foi provocada para teste; sao resultados do fluxo operacional ja autorizado. Acompanhamento periodico nao publica sinais nem envia ordens. Fechamento do proximo M5 ainda nao observado ao registrar esta nota; comportamento da virada coberto nos testes offline.

### 2026-12-02 - Reparo leve automatico do filtro M5 na Demo
- Missao 20261202_GOLD_FILTER_LOCAL_RECOVERY, autorizada pelo usuario. Falha observada: fechamento salvo do M5 17:20-17:25 BRT 3665,39 versus 3664,87 no MT5; abertura/maxima/minima iguais. Releitura simples nunca conciliava o estado e manteve o ouro bloqueado. Leitura por horario local podia tratar a barra indice zero como fechada antes da virada efetiva do terminal.
- Provider do filtro passa a consultar somente barras fechadas (indice 1), com identidade Demo na sonda, cache isolado e limite total de 2 s por consulta incluindo espera. Na primeira falha de janela/continuidade tenta imediatamente uma releitura sem cache, limitada a 200 barras. Repeticao de reparo malsucedido tem intervalo de 5 min persistido; leituras ordinarias podem confirmar recuperacao antes disso. Nunca reinicia painel/MT5/executor para reparar o filtro.
- Mantem tres checkpoints compactos; reexecuta somente o trecho posterior ao checkpoint verificavel. Estado legado sem checkpoint aceita apenas revisao do ultimo fechamento quando abertura/maxima/minima e classificacao altista sao identicas, preservando ATR/episodio e recomputando a continuacao. Revisao fora do trecho comprovavel, identidade errada, dados incompletos ou persistencia falha mantem bloqueio; nao apaga pausa, ancora pre-pico ou journal de sinais descartados.
- Tentativa, falha e confirmacao ficam em JSON/JSONL locais. Supervisor exige recibo atual e M5 atual; depois de confirmar, mostra OK/CORRIGIDO SIM e substitui o erro vigente. Historico do incidente permanece. Regras do filtro, sinais paralelos, lotes, SL/TP, um tick na Real e gestao de saida preservados.
- Validacao: 231 testes e 2 subtestes passaram; apos otimizar checkpoints no aquecimento, 82 testes direcionados passaram. Copia isolada do incidente com dados atuais: 44 barras lidas, 1 fechamento reconciliado e 17 barras avancadas, ~14 ms incluindo calculo/persistencia local. Exclui IO MT5; estado operacional original permaneceu intacto no teste. Nenhuma ordem de teste.
- Recarga unica do painel Demo solicitada explicitamente com Recarregue. Confirmacao ao vivo ainda pendente nesta nota. Recuperacao automatica nao depende da auditoria horaria ou do assistente das 19h. Automacao diaria consultada, sem alterar horario; ferramenta disponivel nao oferece disparo por evento externo.

### 2026-12-02 18:56 BRT - Reparo automatico validado na Demo em execucao
- Usuario autorizou Recarregue; encerrado somente painel Demo PID 8896 apos precheck de identidade/guard. Guard existente recuperou painel PID 39044. Executor Real permaneceu PID 18240, politica paralela V2, TP um tick e RECORDED_SOURCE_EXITS_V1.
- Proprio ciclo Demo executou recuperacao automatica as 18:55:31: CONFIRMED, 45 barras lidas, 1 candle reconciliado, 18 candles subsequentes calculados em 794,4 ms incluindo a releitura/persistencia do reparo. Nao foi editado manualmente o estado operacional. ATR14 2,528888, referencia pre-pico 4,237193 preservada, ultimo M5 18:50-18:55 BRT, estado READY/error=null.
- Ciclo posterior AGUARDANDO_PLANO/SEM_GATILHO_VALIDO, nao bloqueado por erro do filtro. Supervisor agendado as 18:55:42 confirmou item OK, CHECADO SIM, ERRO NAO, CORRIGIDO SIM; falha vigente substituida pela recuperacao, auditoria historica preservada. Outros itens pendentes do supervisor nao foram mascarados.
- Nenhuma ordem foi enviada para teste nem houve reinicio da Real ou dos MT5. A leitura visual do Chrome nao confirmou o painel autenticado (tela de acesso protegido), e a reconexao do navegador integrado demorou; validacao de ativacao por recibos produzidos pelo processo Demo e pelo supervisor agendado.


### 2026-12-02 - Cotacao do ouro no supervisor e revisao horaria do assistente
- A checagem diaria das 19h foi substituida na automacao existente por revisao horaria no minuto 20 (Brasilia), verificando pelo menos cinco minutos desde finished_at da auditoria horaria. Sem falha persistente, termina sem intervencao; havendo falha, audita, aplica reparo autorizado e valida. Agendamento por horario, nao evento; execucao depende do aplicativo/computador disponivel.
- Supervisor diferencia erro de tick/relogio de pausa por ATR e explica que 200 candles alinhados nao comprovam cotacao atual. Recibo do filtro registra idade estimada do tick e horario da leitura ja feita pelo ciclo Demo, sem consulta adicional nem alteracao do limite de 30 segundos, filtros ou ordens.
- Leitura nativa isolada confirmou MT5 Demo conectado, XAUUSD parado no mesmo tick enquanto EURUSD avancava. Horario coincide com intervalo publicado para Gold pela Pepperstone (01:01-23:59 servidor, https://pepperstone.com/en/about-us/trading-hours); isso e evidencia de intervalo de sessao, nao classificacao automatica implementada. Nao foram inventadas cotacoes nem liberadas entradas vencidas. Supervisor continua exigindo confirmacao e nao recomenda reinicio para intervalo de mercado.
- Validacao direcionada: 79 testes passaram, incluindo tick vencido, telemetria sem releitura, retorno de tick atual, recibo antigo/ausente e relogio inconsistente. Recarga do painel Demo autorizada para carregar a telemetria; registro de ativacao sera acrescentado apos evidencia do novo processo.

- Ativacao confirmada no painel Demo recarregado: novo processo publicou quote no ciclo natural, tick com 644 segundos de idade na leitura das 19h09. Recibo bloqueou por falta de cotacao recente e nao por ATR; estado persistido do filtro/ancora mantido em disco, sem sobrescrita durante falta de dados. Executor Real permaneceu no mesmo processo. Sessao interna do painel retomada pelo mecanismo existente sem acionar inicializacao da Real.


### 2026-12-02 21h20 BRT - Relogio Windows corrigido e filtro ouro recuperado
- Causa comprovada do tick negativo: relogio Windows ~35,24 s atrasado, sem sincronizacao desde 20/11; consultas diretas a time.windows.com e time.cloudflare.com concordaram. MT5 conectado, ticks de ouro/euro atuais com mesmo deslocamento. Nao era pausa por ATR.
- Usuario autorizou reparo e confirmou elevacao do Windows. Resync simples falhou por ausencia de dados; backup da configuracao e alternativa NTP aplicados ao servico W32Time, mas sincronizacao automatica nao confirmada. Nao foram alteradas regras de firewall ou seguranca.
- Ajuste pontual elevado validou tres amostras de cada fonte, concordancia <=0,5 s e limite de correcao <=120 s antes de Set-Date. Aplicado +35,243735 s; validacao posterior: -0,001414 s na Microsoft e +0,007297 s na Cloudflare. Evidencias e scripts pontuais em .traderia/runtime (fora do Git).
- Sem reiniciar painel Demo, executor Real ou MT5, ciclo natural as 21h19m38 registrou READY/error=null, tick com 0,804 s, releitura valida de 36 barras e avanco de 9 candles, recovery CONFIRMED/NEXT_VALID_READ. ATR pre-pico 4,237193 preservado. Executor Real no mesmo processo, TP 1 tick e gestao original mantidos; nenhuma ordem de teste.
- Pendencia explicita: ajuste pontual nao comprova saude da sincronizacao automatica W32Time. Serviço ainda sem fonte NTP confirmada; necessario acompanhar/diagnosticar recepcao NTP do servico para prevenir deriva futura. Nao ampliar tolerancia do filtro para mascarar desvio de relogio.


### 2026-12-02 - Filtro ouro usa sequencia MT5, sem relogio civil para admitir sinais
- Pedido explicito: usar o candle anterior fechado e a cotacao MT5, retirando o relogio do computador da decisao do filtro. O fechamento e confirmado pelo candle anterior nativo, candle atual nativo e bucket M5 do tick; nao por comparacao de precos ou hora civil. Intervalos de sessao nao fabricam candles ausentes.
- Ao iniciar/reiniciar exige avanco entre ticks observados. Depois mede tempo sem avanco por contador monotonico, independente de NTP/Set-Date, retendo entrada apos 30 s sem progresso ou regressao/incompatibilidade. Reutiliza ciclo/terminal Demo; consulta dois candles apenas na mudanca de M5 ou recuperacao; historico completo nao e recalculado por tick.
- Recibo e supervisor usam a mesma referencia MT5 e contador monotonico; nao comparam candle com relogio civil. Hora civil permanece somente para registro humano. Migracao preserva modelo, ATR pre-pico, checkpoints e journal descartado; sinais/retomada comparados no mesmo dominio bruto MT5, sem offset estimado do PC.
- Preservados regras 3x amplitude/12 barras, SMA20, ATR14<=1,5x ancora, TP 1 tick, gestao de saida, paralelo Demo/Real e ausencia de replay. Nenhuma ordem de teste. Backoff de reparo tambem usa duracao monotonica.
- Validacao isolada: 252 testes e 2 subtestes passaram. Cenarios incluem saltos civis +/-35 s, +/-1 h, +/-1 dia, startup/restart, ticks congelados/regressivos, lacunas de sessao, M5 incompleto e migracao. Leitura real em copia isolada do estado, com horario simulado +/-1 h: READY em 0,209 s, ancora e episodio preservados, ultimo M5 nativo correspondente. Isso nao mede latencia total de entrada.
- Backup local restrito criado antes da recarga da Demo. Ativacao sera confirmada por recibo do novo processo e supervisor. W32Time continua pendente de sincronizacao automatica; esta alteracao elimina sua dependencia na validacao de mercado deste filtro, nao modifica agenda e outras rotinas do sistema.

- Ativacao confirmada as 21h32 BRT: novo painel Demo PID 17208 publicou MT5_SEQUENCE_MONOTONIC_V1, READY/error=null, candle anterior nativo correspondente e avanco de ticks confirmado. ATR 4,107607 e ancora 4,237193 preservados. Supervisor agendado as 21h32m26 confirmou OK e informa explicitamente referencia MT5/duracao monotonica, sem dependencia do relogio civil. Executor Real permaneceu PID 18240, TP um tick e RECORDED_SOURCE_EXITS_V1. Sinal ja descartado continuou rejeitado; nenhuma ordem de teste nem replay. Confirma ativacao e ciclo, nao latencia completa ate nova ordem.


### 2026-12-02 - Encerramento do escopo de sincronizacao Windows por decisao do usuario
- Usuario determinou nao continuar ajustes ou investigacao da sincronizacao automatica do Windows. Esta frente esta encerrada por decisao de escopo, nao marcada como tecnicamente corrigida; nao retomar reparos desse servico sem nova solicitacao explicita.
- Mantido filtro de ouro ativo com referencia MT5 e contador monotonico, com ativacao e supervisor OK ja confirmados. Mantidos envio paralelo Demo/Real, TP 1 tick e gestao de saida. Nenhuma nova alteracao de processo, conta ou ordem nesta etapa.
- Codigo e validacao do filtro ja publicados. Este registro formaliza a orientacao mais recente e substitui a recomendacao anterior de continuar o reparo W32Time.


### 2026-12-02 - Gatilho do ouro nos dois sentidos preparado, recarga manual pendente
- Filtro unico na Demo antes do compartilhamento com a Real: candle M5 fechado nao neutro, de alta ou baixa, com amplitude >=3x a media dos 12 anteriores. Nenhum filtro adicional na Real. SMA20, ATR14<=1,5x referencia pre-pico, pausa existente, ancora congelada, sinais descartados e protecoes de dados preservados.
- Reconciliacao de estado legado sem checkpoint exige classe alta/baixa/neutro identica; as seis mudancas entre classes sao recusadas sem alterar estado. Revisao de fechamento na mesma direcao permanece permitida quando os demais dados conferem.
- Painel passa a explicar os dois sentidos. Recibo inclui trigger_rule=CLOSED_M5_BOTH_DIRECTIONS_3X_V1 para distinguir codigo preparado de regra carregada no processo.
- Validacao offline: 75 testes direcionados; bateria ampliada em copia isolada passou em 267 testes e 2 subtestes. Inclui 3x exato nos dois sentidos, neutro, abaixo do limite, candle em formacao, persistencia/retomada e protecoes de relogio, envio paralelo, TP 1 tick e saidas. Historico congelado de 02/12 detecta adicionalmente pico de baixa de amplitude 14,13 / media 4,0125 = 3,52x, com retomada posterior; episodio de alta e sua ancora continuam iguais. Nao e novo estudo de lucro.
- Carregador manual agora resolve argumento relativo do painel pelo diretorio real do proprio processo, exigindo o dashboard exato deste checkout. Checagem somente leitura PRECHECK_OK; quatro casos offline confirmaram caminhos relativo/absoluto corretos e rejeicao de outro projeto/arquivo.
- NAO ATIVADO nesta tarefa: painel Demo PID 17208 ainda publicou READY sem trigger_rule as 22h51 BRT. Nenhum processo reiniciado, ordem-teste enviada ou lote/saida/posicao/pendente modificado.
- Etapa manual: executar scripts/carregar_filtro_demo.ps1 no PowerShell e digitar ATIVAR; atualizar o painel local depois da recuperacao. Nao usar o atalho de reinicio da Real de 1 tick. Confirmar no novo processo Demo recibo recente com trigger_rule acima, candle fechado atual e ausencia de erro; somente entao declarar carregado. Preservar estado/journal na recarga, sem apagar pausas.


### 2026-12-02 22h55 BRT - Regra bidirecional carregada na Demo com autorizacao
- Usuario autorizou executar a recarga antes manual. Precheck de painel/guard aprovado; backup local dos recibos/configuracao/estado em .traderia/runtime/activation_both_directions_20261202_225328, fora do Git. Carregador encerrou somente painel Demo PID 17208; recuperacao existente iniciou PID 18896.
- Sessao interna do painel retomada sem chamar inicializador da Real. Ciclo Demo as 22h55m23 publicou trigger_rule=CLOSED_M5_BOTH_DIRECTIONS_3X_V1, enabled=true, READY/error=null, evaluation_source=DEMO_CYCLE e ultimo M5 fechado igual ao esperado pelo tick MT5. Isso confirma carregamento da regra testada nos dois sentidos, nao exige nem simula envio de ordem.
- Ancora 4,237193311491358, triggered_at, released_at, touched e estado liberado preservados entre backup e novo estado. Nao foi apagado estado/journal. ATR corrente 6,741720: ATR isolado acima da ancora nao cria nova pausa; gatilho continua amplitude 3x em candle nao neutro.
- Supervisor agendado as 22h55m40 confirmou item do filtro OK/READY. Executor Real permaneceu PID 18240 com mesma criacao, DEMO_VALIDATED_PARALLEL_NO_EXTRA_EQUITY_V2, real_tp_one_tick=true e RECORDED_SOURCE_EXITS_V1. Nenhuma ordem de teste ou alteracao manual de lotes/posicoes/pendentes/saidas. Status global do supervisor nao e inferido a partir deste item.
