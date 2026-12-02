# Ouro: filtro na Demo antes do despacho paralelo

Em 02/12/2026 o usuario corrigiu o escopo: a Demo deve filtrar o sinal e a
Real acompanha essa decisao, sem repetir um veto de volatilidade independente.
Este contrato substitui `REAL_GOLD_VOLATILITY_FILTER.md`.

## Fluxo

1. A Demo gera um candidato de entrada de XAUUSD, original ou reforco.
2. O provider Demo consulta o filtro antes de alterar qualquer pendencia e
   revalida imediatamente antes de publicar o sinal compartilhado/enviar.
3. Bloqueado: rejeicao conhecida, sem envio Demo e sem publicacao para a Real.
4. Liberado: publica a mesma decisao validada e envia a ordem Demo. A Real
   consome o sinal em paralelo, sem aguardar aceite/preenchimento Demo.
5. A Real mantem TP um tick mais proximo quando existe alvo, seus lotes/cesta,
   protecoes locais e gestao de saidas. Preco/aceite do broker podem diferir.

## Regra e continuidade

O calculo da versao anterior nao mudou: M5 fechado em alta, amplitude >=3x
media das 12 anteriores; ATR14 Wilder anterior congelado; toque posterior na
SMA dos 20 fechamentos anteriores memorizado; liberacao com ATR fechado <=1,5x
referencia. O candle disparador nao libera a propria pausa, nem se troca a
referencia por um pico posterior. Continua usando somente candles fechados.

A referencia de novo sinal e o fechamento do candle do plano Demo: abertura
registrada em `candle_time` mais o timeframe, descontando o deslocamento do
relogio do broker. Exige fechamento **posterior** a liberacao. Um candidato
baseado no proprio candle que liberou o filtro aguarda o proximo sinal.

Sinais rejeitados sao gravados por ativo, lado, modelo, timeframe e candle,
sem guardar o plano inteiro. Nao sao reaproveitados ao liberar, desativar ou
reiniciar. Nao ha fila nem envio disparado por uma liberacao do filtro.
Um novo sinal deve vir da estrategia normal da Demo.

Posicoes e pendencias anteriores nao sao removidas pelo filtro; pendencias
existentes ainda podem executar durante uma pausa. SL, TP e fechamento de
posicao passam fora desse veto. Outros ativos nao passam pelo filtro.
O gate de volatilidade nao adiciona um segundo filtro patrimonial M29.

## Configuracao e observabilidade

Modulo: `application/demo_gold_volatility.py`, versao `DEMO_GOLD_CLOSED_M5_V2`.
Configuracao ausente = desligado. Conta/servidor Demo vinculados ao cadastro
passivo do supervisor e validados no provider quando ligado. Nenhuma troca de
login, terminal ou credencial. Conexao de leitura e a Demo ja existente.

Arquivos locais, fora do Git, em `.traderia/runtime/`:

- `gold_volatility_config.json`: solicitacao explicita e identidade Demo;
- `gold_volatility_state.json`: ATR, estado da pausa e janela;
- `gold_volatility_rejected.sqlite3`: sinais descartados sem replay;
- `gold_volatility_status.json`: ultima avaliacao real do gate e versao carregada.

Sem ativacao anterior e desligado: nao le mercado nem grava estado/journal.
Depois de existir sinal rejeitado, continua consultando o journal para impedir
replay mesmo com filtro desligado. Ligado: leitura incremental/cache por M5,
ate 5.000 candles inicialmente e 10.000 para recuperar lacuna. Erros de dados,
identidade ou persistencia bloqueiam ouro na Demo, antes de compartilhar o
sinal; nao bloqueiam gestao de saida nem outros ativos.

O formulario em **Contas MT5 â†’ Filtro de volatilidade â€” ouro na Demo e na Real**
salva a solicitacao, mas nunca inicia processos. Mostra separadamente a
solicitacao e a ultima avaliacao do gate. O ciclo Demo avalia cada novo M5 fechado
mesmo sem candidato. Falta de recibo recente indica acompanhamento ainda nao
confirmado, independentemente de haver sinal. Codigo em arquivo nao comprova
ativacao no processo.

Para reverter: desmarcar e salvar. As ordens existentes continuam e sinais
historicos descartados nao reaparecem. A configuracao exclusiva antiga da Real
foi desativada; seu codigo de veto foi retirado do follower e do worker.

## Validacao e ativacao

391 testes e 11 subtestes passaram em copia isolada, incluindo a fixture de
02/12, persistencia e replay, veto antes de publicacao, liberacao antes da
resposta Demo, saidas/SL/TP, ausencia de veto Real e ajuste de um tick.

Nenhuma ordem de teste e nenhum reinicio de painel/executor nesta migracao.
O usuario precisa carregar o novo processo Demo/painel; recarregar apenas a
pagina nao troca o codigo com o file watcher desligado. Reiniciar somente a
Real nao carrega este gate na Demo. Depois conferir versao/estado no recibo
da Demo e continuidade dos ciclos, sem provocar entrada para validar.

Os valores retroativos anteriores sao atribuicoes de operacoes ja existentes.
Filtrar agora a Demo pode mudar cestas, canais e reforcos futuros: aqueles
valores nao constituem uma simulacao completa desta nova operacao conjunta.

### 2026-12-02 17:00 BRT - Ativacao natural confirmada apos acao manual
- Usuario informou ter digitado ATIVAR na confirmacao. Guard recuperou painel Demo as 16:58; novo processo PID 31412. Ciclo Demo posterior confirmado as 17:00, mantendo as protecoes de posicoes existentes.
- Recibo real da Demo de 16:59:52 confirma DEMO_GOLD_CLOSED_M5_V2, enabled=true, READY, error=null e PID do painel atual. Toque SMA20 registrado; ATR14 3,1954 contra limite 6,3558 (referencia pre-pico 4,2372). Liberado para avaliar sinal NOVO, sem gerar ou reaproveitar ordem pela liberacao.
- Executor Real permaneceu PID 18240, politica paralela V2 sem veto adicional, TP um tick e RECORDED_SOURCE_EXITS_V1. Nao foi reiniciado nesta ativacao. Configuracao exclusiva antiga da Real permanece desligada.
- Confirmacao de configuracao/avaliacao em funcionamento, nao promessa de preenchimento ou de resultado financeiro. Nenhuma ordem foi provocada para teste.
## Acompanhamento periodico independente de candidato

`DashboardService.run_online_demo_robot_cycle` chama `periodic_check` no finally,
apos risco/saidas/avaliacao do ciclo, quando o provider Demo foi habilitado.
O ciclo existente (intervalo configurado, default 10 s, mais custo do ciclo) e o
agendador: nao e uma promessa de latencia zero na virada de M5. A primeira
passagem apos o fechamento avalia as novas barras. Admissao continua revalidando
antes de publicar/enviar, mesmo se a passagem periodica ainda nao ocorreu.

O mesmo guard e RLock atendem ambos os caminhos; sem recalculo dentro do M5.
Recuperacao percorre todos os candles fechados intermediarios, mantendo a pausa
persistida. Liberacao nunca cria sinal, fila ou ordem. Desligado por default nao
consulta mercado nem grava estado; se houver recibo antigo, confirma desligamento.

Recibo inclui `periodic_checked_at`, `checked_at` (ultima leitura de mercado) e
`last_closed_m5_utc` (abertura do ultimo candle fechado, convertido do broker).
Heartbeat gravado a cada 30 s e imediatamente apos nova leitura/erro/configuracao.
Supervisor valida heartbeat <=180 s, PID/configuracao e candle esperado. Registro
fresco com candle anterior ou sem evidencia periodica e PENDING, nunca READY
confirmado. Erro de dados e FAIL; nao aciona reinicio nem bloqueio global.
Quando Demo esta offline/agenda fechada, a checagem periodica nao roda; pendencia
nao deve ser interpretada como candidato ausente ou liberacao atual.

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
