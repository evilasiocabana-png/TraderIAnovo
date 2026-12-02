# Architecture

## Estado operacional M24/M25

Desde 2026-08-27, M24 e M25 estao aposentados. Eles nao aparecem no seletor,
nao participam do ciclo de avaliacao e nao podem originar novas ordens. Seus
IDs, contratos e leitores permanecem apenas para compatibilidade com negocios,
auditorias e relatorios historicos. A politica de dominio e o provider devem
falhar fechado caso um estado antigo tente reativa-los.

`M24_CONTRACT=M24_SETUP_V19_20260823; SHA256=d918353322bc17fd17e1c7d0ba47272cf19431ef2c60d9cd1686829f2802c05f`

`M25_CONTRACT=M25_XAU_SOURCES_V6_20260820; FINGERPRINT=d0d758099058ffde`

## Modelo 23

O M23 e o acumulador financeiro das entradas validas dos modelos selecionados e
pode operar sozinho ou junto com as ordens diretas dessas fontes. Ele copia os
SL/TP individuais e acrescenta somente o Full Exit coletivo a mercado quando a
cesta atingir +US$1.000 liquidos; nao usa stop ou trailing financeiro global.
Contrato completo em
`docs/architecture/OPERATIONAL_MODEL_23_ACCUMULATOR.md`.

O Replay tambem possui uma camada de classificacao para os sinais copiados pelo
M23. Ela cruza apenas negocios encerrados do contrato atual com o ultimo
contexto M5 fechado antes da entrada, separa descoberta, validacao e OOS e grava
o resultado em `.traderia/research/m23_pattern_filter/report.json`. O runtime
somente consulta esse artefato leve. Em `INDIVIDUAL_BLOCK_ONLY`, somente uma
regra `BLOCK` confirmada para a propria fonte impede a nova entrada antes do
provider. Nenhum modelo empresta evidencia a outro. Sinais permitidos preservam
lote, entrada, SL, TP e saida da fonte. O
contrato completo esta em
`docs/architecture/MODEL_23_PATTERN_FILTER.md`.

## Implantacao local com watcher desligado

O Streamlit operacional usa `server.fileWatcherType=none` para reduzir consumo de
CPU e memoria. Por isso, alteracoes de imports nao entram em um processo ja vivo.
Depois dessas alteracoes, o fluxo oficial deve reiniciar o TraderIAnovo por
`scripts/abrir_traderianovo.ps1` e validar `/_stcore/health` e a pagina principal.

## Modelos XAU de reentrada controlada

M18-M22 derivam de M8-M12 sem modificar suas origens. A diferenca operacional
esta limitada a uma reentrada por ciclo com TP de 7,50 pontos. A entrada inicial
permanece sem TP fixo e a saida dinamica original funciona como fallback. O
contrato detalhado esta em
`docs/architecture/OPERATIONAL_MODELS_M18_M22_XAU_REENTRY_TP75.md`.

## Visao Geral

TraderIA Novo e uma aplicacao local Streamlit com camadas de aplicacao,
dominio, infraestrutura e pesquisa. O GitHub guarda o codigo e a governanca. A
execucao operacional com MT5 e Lab pesado permanece local.

O mapa canonico das relacoes de ponta a ponta e
`docs/architecture/END_TO_END_OPERATIONAL_FLOW.md`. Toda mudanca que atravesse
Lab, Forex, modelos, Robo Demo, MT5, Position Manager ou Relatorio deve atualizar
esse mapa e validar todos os consumidores relacionados.

## Camadas

### UI

Arquivo principal:

```text
dashboard_app.py
```

Responsabilidade:

- renderizar Streamlit;
- escolher abas;
- chamar apenas a fachada de aplicacao;
- evitar logica pesada na renderizacao.

### Application

Pasta principal:

```text
application/
```

Responsabilidade:

- orquestrar casos de uso;
- expor `DashboardService`;
- converter dados para ViewModels;
- isolar UI de infraestrutura.

### Domain

Pasta principal:

```text
domain/
```

Responsabilidade:

- contratos e dataclasses estaveis;
- objetos de decisao, risco, execucao e resultado;
- regras independentes de UI e infraestrutura.

### Research / Lab

Pastas principais:

```text
research/
alpha/
strategies/
```

Responsabilidade:

- motores de pesquisa;
- alphas;
- calibracao e ranking;
- calculo local a partir de `.traderia/`.

#### Invariantes do Lab Forex

- M1 materializa direcao, timeframe, entrada, stop inicial, alvo e RR sem
  normalizacao posterior.
- M1 preserva o SL e o TP do plano vencedor ate o primeiro toque. O Position
  Manager apenas audita e nao move SL nem executa fechamento antecipado.
- Os resultados promovidos em 2026-07-22 substituem os modelos legados M2-M5.
  A promocao e congelada em
  `research/alpha_suggested/lab_operational_models_manifest.json`.
- M2 usa `ALPHA_SUGERIDA_001_PLUS`; M3 usa a selecao individual
  `ALPHA_SUGERIDA_002_PLUS`; M4 usa contexto causal M30/H1/H4; M5 delega ao
  melhor vencedor consolidado por par.
- O consolidado operacional chama-se somente M5. Nao existe M5-P operacional.
- M3 opera exclusivamente XAUUSD/M5 sobre uma janela deslizante das ultimas
  200 velas fechadas: BUY exige RSI14
  fechado acima de 50 e fechamento acima da SMA20; SELL exige RSI14 abaixo de
  50 e fechamento abaixo da SMA20. O Full Exit continua sendo pelo RSI no lado
  oposto e a inversao ocorre no ciclo seguinte. Usa SL estrutural 2+2 e nao
  possui TP fixo.
- M6 cobre os nove pares adicionais do Lab Forex; M7 cobre XAUUSD e BTCUSD.
  Eles reutilizam resultado pesado persistido e nao recalculam pesquisa no ciclo leve.
- M1-M2 e M4-M7 preservam entrada, SL inicial, TP e RR fixos do plano de origem
  sob `RESEARCH_FIXED_SL_TP`; o M3 possui gestao propria pelo RSI14/50.
- Os IDs histÃ³ricos M8-M14 reutilizavam, respectivamente, as entradas M1-M7 e
  permanecem aposentados. Eles mudavam somente a
  gestao pos-entrada para `DYNAMIC_PROTECT_ONLY`.
- Nas variantes M8-M14, antes de 1,50R o SL inicial e preservado; depois, o
  Position Manager pode somente melhorar o SL por break-even ou ATR trailing.
  `EARLY_EXIT` e `FULL_EXIT` sao sempre proibidos.
- Com `TimeTradeServer` valido, o gate de rollover usa exclusivamente a janela
  de 5 minutos antes/depois da virada do dia do servidor. O horario UTC fixo e
  apenas fallback de seguranca quando o relogio MT5 estiver indisponivel.
- A entrada historica nasce apenas em transicao `WAIT -> BUY/SELL`.
- Um replay nao pode abrir nova entrada enquanto o trade teorico anterior do
  mesmo cenario estiver ativo.
- Resultado historico e definido pelo primeiro toque real em SL ou TP; candle
  que toca ambos e contabilizado conservadoramente como stop.
- Indicadores historicos devem ser calculados somente com informacao disponivel
  naquele candle.
- A aprovacao de entrada nao depende de uma politica Beta que nao tenha sido
  reproduzida pelo replay.
- Linha sem configuracao, sem gatilho ou com plano invalido pode ser exibida para
  diagnostico, mas nao pode chegar ao envio como plano executavel.
- A visao principal do Lab mostra uma configuracao vencedora para cada par
  analisado. O ICT aparece como referencia historica por linha; no contrato
  atual ele nao bloqueia Demo e nao pode ocultar Alpha, Beta, timeframe ou
  parametros. Tornar ICT bloqueante exige mudanca explicita de arquitetura.
- A prova de uma recomendacao pertence ao Replay: ela reexecuta exatamente o
  par, Alpha, timeframe, stop e RR persistidos sobre os 5.000 candles da base,
  sem recalcular o Lab nem participar do ciclo leve Forex.
- Alphas sugeridas por pesquisa automatizada usam namespace separado das Alphas
  oficiais, divisao cronologica com holdout fechado e permanecem nao
  operacionais ate aprovacao explicita. Resultado de treino ou validacao nao
  autoriza renomear, publicar no runtime nem enviar ordem.
- Somente linhas marcadas `demo_forward_enabled=true` no manifesto podem gerar
  plano. Linhas bloqueadas continuam visiveis, mas retornam `WAIT`.
- A pesquisa pesada permanece sob demanda. O ciclo Forex usa cache leve e nao
  recalcula os 5.000 candles.
- Modelos sao independentes, mas o provider bloqueia a duplicacao do mesmo
  plano exato e candle entre modelos.
- O provider permite no maximo uma posicao por modelo e dez posicoes por par
  no conjunto M1-M10.
- Conta real permanece bloqueada; a promocao autoriza somente forward Demo.

### MT5 / Infrastructure

Pastas principais:

```text
infrastructure/
mt5/
```

Responsabilidade:

- acesso externo;
- leitura MT5;
- provider de execucao demo;
- deteccao de caminho visual MT5.

## Runtime Local

Pasta:

```text
.traderia/
```

Conteudo esperado:

- snapshots do Lab;
- banco local SQLite;
- logs;
- jsonl de execucao demo;
- JSON visual MT5;
- arquivos de restauracao.

Essa pasta e ignorada pelo Git.

## Fluxo Das Abas

### MT5 Forex

- Abre com ultimo estado local/snapshot.
- Nao possui ciclo automatico bloqueante.
- Nao deve prender a UI em leitura MT5 longa.
- O Robo Demo online deve sobreviver a reruns do Streamlit. Se a sessao visual
  indica monitoramento online ativo, mas um `DashboardService` recem-criado
  aparece `DISARMED`, o ciclo pode rearmar o backend em memoria antes da
  avaliacao. Isso nao autoriza envio extra nem recalculo pesado; apenas preserva
  o contrato operacional ate que haja bloqueio real ou desarme explicito.

### Lab

- Usa o motor local da TraderIA Novo.
- Lida com `.traderia/mt5_research_snapshot.json`.
- Usa `.traderia/traderia_mt5_history.sqlite` como banco local.
- Auditoria completa fica sob demanda.

### Relatorios

- Audita `.traderia/mt5_demo_execution.jsonl` contra historico MT5/local.
- Carrega uma vez, cacheia na sessao e atualiza por botao.
- A leitura leve `positions_get` atualiza apenas posicoes abertas e nunca pode
  substituir o historico fechado usado nas curvas patrimoniais.
- O ultimo relatorio completo fica persistido em
  `.traderia/runtime/mt5_trade_audit_report.json`, permitindo restaurar os
  graficos apos reinicio mesmo quando o canal externo MT5 estiver ocupado.
- O snapshot e assinado pelas operacoes fechadas e so volta a ser gravado
  quando esse conjunto muda; ticks e lucro flutuante nao geram escrita.
- Uma sessao Streamlit que ainda retenha apenas linhas `ABERTA` ou
  `ORDEM_ABERTA` deve considerar esse cache incompleto e hidrata-lo
  automaticamente com o snapshot completo, sem exigir limpeza do navegador.
- A sonda completa continua isolada em subprocesso e aguarda somente uma
  janela curta pelo canal compartilhado; o ciclo de mercado permanece prioritario.
- As curvas operacionais ativas exibem M1-M22. M13-M17 aceitam somente os IDs
  atuais da familia Forex/M5 e os 17 pares canonicos, sem misturar contratos
  historicos que reutilizavam os numeros M13-M16. M18-M22 tambem exigem seus
  IDs operacionais completos para nao incorporar os contratos legados.

## Politica De Travamentos E Regressao De Velocidade

Todo travamento, congelamento, queda aparente do app, demora incomum ou
reinicio manual necessario deve ser tratado como evento arquitetural.

Cada evento deve ser registrado antes de seguir com novas mudancas, contendo:

- data e horario aproximado;
- aba ou fluxo afetado;
- sintoma observado;
- porta/processo envolvido quando disponivel;
- se o backend respondeu ou nao;
- causa provavel;
- acao corretiva aplicada;
- prevencao sugerida para nao repetir.

Guardrails:

- nao aceitar travamento como comportamento normal do Streamlit;
- nao resolver apenas reiniciando sem registrar;
- nao desarmar Robo Demo por leitura transitoria de backend recem-instanciado;
- nao desligar leitura de mercado essencial para mascarar lentidao;
- medir antes de otimizar quando a causa nao estiver clara;
- manter tabelas grandes paginadas;
- impedir leitura pesada do Lab dentro do ciclo leve;
- manter logs/snapshots leves para Position Manager e Relatorios.
- ciclos operacionais em background devem possuir registro singleton fora do
  script rerun do Streamlit; trocar de aba, atualizar a pagina ou reconectar a
  sessao nunca pode criar uma segunda thread Forex ou Robo Demo no processo.
- apenas um ciclo process-local pode consultar MT5 e executar Position Manager;
  sessoes Streamlit e abas devem consumir o snapshot compartilhado publicado
  por esse ciclo, sem repetir a leitura externa.
- o snapshot Forex compartilhado deve ser um
  `DashboardMT5ForexSignalViewModel` enriquecido pelas constantes do Lab. Uma
  leitura crua do provider nao pode substituir o snapshot usado pela UI ou pelo
  Robo Demo.
- ausencia de configuracao do Lab deve aparecer como `SEM_CONFIG_LAB`, manter o
  gate bloqueado e nunca ser mascarada por `ALPHA001`, `TREND_MOMENTUM` ou
  `BETA001` usados apenas como defaults tecnicos.
- `.traderia/mt5_operational_model.json` e a fonte compartilhada do seletor de
  novas entradas. Rerender passivo ou sessao antiga deve sincronizar com o
  arquivo, sem sobrescreve-lo. Reinicio do app ou do navegador restaura a
  ultima escolha explicita do usuario; `TODOS_MODELOS` nunca e imposto como
  valor de reinicio.
- mudar o modelo de novas entradas nao interrompe a gestao de posicoes abertas;
  o Position Manager continua independente da aba e do seletor atual.
- Lab e Replay classificam sessao pelo timestamp do candle historico. O horario
  vivo do servidor MT5 entra somente nos gates operacionais ao vivo; ele nao
  pode alterar resultado historico conforme a hora de execucao do teste.
- Timestamp Unix recebido do MT5 deve ser convertido diretamente para UTC. Ele
  nunca pode passar pelo fuso local e depois ser rotulado como UTC.
- A validacao viva da janela de entrada deve comparar a barra atual com
  `TimeTradeServer`/timestamp do tick MT5, mantendo os dois valores no mesmo
  relogio da corretora. O UTC da maquina e apenas fallback; ele nao pode
  invalidar como futura uma barra correta do servidor.
- Fim de semana, domingo antes da abertura, sexta no fechamento e rollover sao
  bloqueios operacionais duros, mesmo quando o filtro geral de sessao estiver
  desmarcado.
- o intervalo operacional de 10 segundos deve ser preservado; a otimizacao deve
  reduzir o trabalho dentro do ciclo, nunca ocultar a lentidao aumentando o
  intervalo nem removendo leitura necessaria para a gestao de posicao.
- arquivos de estado compartilhado em `.traderia` devem usar escrita atomica
  (`arquivo temporario` + `os.replace`) e lock process-local. Um ciclo com
  varias posicoes deve carregar e salvar o estado uma vez por lote.
- `runtime_lock.json` nunca pode derrubar a UI por `PermissionError` do
  OneDrive. A escrita usa lock process-local, arquivo temporario, replace e
  tentativas curtas; falha persistente bloqueia apenas o ciclo atual e preserva
  o ultimo Relatorio valido.
- historicos JSONL crescentes devem ser lidos incrementalmente a partir do
  ultimo offset conhecido. Reler o arquivo inteiro a cada ciclo e uma regressao
  de performance.
- caches de historico JSONL devem ser process-local e compartilhados entre
  sessoes Streamlit. Registros rejeitados podem permanecer compactados em
  memoria quando somente a contagem for necessaria; registros aceitos e seus
  planos continuam integrais para Relatorio e Position Manager.
- sessoes Streamlit nao podem criar uma `DashboardService` pesada por aba ou
  navegador. A fachada visual e compartilhada no processo; cada sessao guarda
  apenas a referencia e seus estados estritamente visuais.
- quando o ciclo do Robo Demo estiver ativo, o ciclo Forex inativo deve liberar
  sua fachada e os respectivos caches MT5. O intervalo de 10 segundos e a
  leitura operacional permanecem sob o unico dono ativo.
- o guardiao de RAM usa limite padrao de 1600 MB, verifica a cada 60 segundos e
  registra saude no maximo a cada 10 minutos. Ele exige tres falhas de health
  consecutivas e possui mutex unico por porta antes de reiniciar. O reinicio
  preserva o ultimo estado armado e nunca altera plano, ordem, SL ou TP.
  A descoberta da porta ocorre apenas quando o PID muda; entre verificacoes o
  guardiao consulta diretamente o processo ja rastreado.
- falha UTF-8/JSON em snapshot operacional deve ser recuperavel no ciclo
  seguinte e nunca pode derrubar o dashboard inteiro.

Incidentes recorrentes devem virar missao de arquitetura/performance antes de
novas funcionalidades que aumentem custo de renderizacao, leitura MT5 ou leitura
de arquivos `.traderia`.

Em producao local no OneDrive, o Streamlit deve iniciar com
`--server.fileWatcherType none`. A recarga automatica por varredura do repositorio
ja causou porta aberta sem resposta HTTP e reinicios sucessivos pelo guardiao.
Essa opcao nao altera o ciclo MT5 de 10 segundos nem a leitura de mercado.

## Fronteiras Criticas

- `dashboard_app.py` nao deve importar providers diretamente.
- MT5 real nao roda no Codespaces.
- GitHub nao armazena runtime local.
- Recalculo pesado precisa ser explicito.
- Execucao real nao e autorizada por padrao.

## Variantes Dinamicas M8-M14 (historico aposentado)

M8-M14 foram variantes independentes das entradas M1-M7, na mesma ordem. Desde
2026-08-06 nao podem abrir novas ordens e permanecem somente para auditoria. Elas
preservam Alpha, timeframe, sinal, entrada, SL inicial, TP e RR do modelo de
origem. Somente o contrato pos-entrada muda para `DYNAMIC_PROTECT_ONLY`.

O Position Manager preserva o plano antes de 1,50R e, depois, pode apenas mover
o SL para um nivel mais protetivo por break-even ou ATR trailing. `EARLY_EXIT`
e `FULL_EXIT` permanecem proibidos. A entrada fixa e a variante dinamica podem
coexistir para comparacao A/B; a mesma variante nao pode repetir o mesmo plano
no mesmo candle. Os contratos historicos que usavam os numeros M8-M22 ficam
aposentados para novas entradas. O contrato completo esta em
`docs/architecture/DYNAMIC_EXIT_MODELS_M8_M14.md`.

## Modelo M8 XAUUSD/M5 por SMA20/50 e RSI14

O contrato ativo `MODELO_8_XAU_M5_SMA_RSI_REENTRY` e isolado dos IDs M8
historicos. Opera somente XAUUSD/M5. SMA20 e SMA50 simples definem apenas a
direcao: BUY quando SMA20 > SMA50 e SELL quando SMA20 < SMA50. A entrada e a
mercado enquanto o RSI14 estiver do lado do nivel 50 correspondente a direcao autorizada.
O SL fica `0,01` alem do ultimo pivo M5 confirmado por dois candles de cada
lado e nao existe TP fixo. O Position Manager executa Full Exit se candle M5
fechado confirmar RSI14 de 70 para baixo em BUY ou de 30 para cima em SELL, ou
se SMA20/SMA50 inverterem. A reentrada usa Buy Stop/Sell Stop exatamente no
extremo do Ãºltimo candle M5 fechado, com RSI50 e direÃ§Ã£o das mÃ©dias vÃ¡lidos. Contrato completo em
`docs/architecture/OPERATIONAL_MODEL_M8_XAU_M5_SMA_RSI_REENTRY.md`.

## FamÃ­lia ativa M8-M12 â€” setups A-E

M8 Ã© o setup A sem filtro adicional. M9/Setup B acrescenta ADX14 > 25.
M10/Setup C acrescenta distÃ¢ncia `abs(SMA20-SMA50)/ATR14 >= 0,25`.
M11/Setup D acrescenta inclinaÃ§Ã£o direcional da SMA50 em um candle,
normalizada pelo ATR14, `>= 0,05`. M12/Setup E exige os trÃªs filtros ao mesmo
tempo. Entrada, SL estrutural e Full Exit permanecem iguais ao M8, mas cada
modelo possui identidade e auditoria prÃ³prias. Os IDs M8-M12 anteriores nÃ£o
foram reativados. Contrato completo em
`docs/architecture/OPERATIONAL_MODELS_M8_M12_XAU_TREND_FILTERS.md`.

## Modelo M15 XAUUSD/M5 (historico aposentado)

M15 foi aposentado para novas entradas em 2026-08-06. Seu contrato historico
permanece auditavel: operava somente XAUUSD/M5 e EMA20/50 definia a
direcao; a entrada fica um pip (`0,01`) alem do extremo do candle anterior
fechado e o SL inicial um pip alem do extremo oposto. O modelo nao possui TP
fixo. Depois da abertura, o Position Manager move o SL pelo ultimo candle M5
fechado somente quando o novo nivel for mais protetivo. O M15 nao usa
`EARLY_EXIT`, `FULL_EXIT` ou Lab pesado no runtime. O contrato completo esta em
`docs/architecture/OPERATIONAL_MODEL_M15_XAU_M5_BREAKOUT.md`.

## Modelo M16 XAUUSD/M5 (historico aposentado)

M16 foi aposentado para novas entradas em 2026-08-06. Seu contrato historico
permanece auditavel: era independente do M15 e operava somente XAUUSD/M5. O preco atual acima da
EMA20 prepara BUY STOP; abaixo da EMA20 prepara SELL STOP. A entrada fica um pip
alem do extremo do candle anterior, o SL nasce no extremo oposto exato e nao ha
TP fixo. Depois da abertura, o Position Manager move somente o SL pelo ultimo
candle fechado, sem EARLY_EXIT ou FULL_EXIT. Contrato oficial em
`docs/architecture/OPERATIONAL_MODEL_M16_XAU_M5_PRICE_EMA_BREAKOUT.md`.

## Regra De Correcao Interligada

## FamÃ­lia ativa M13-M17 â€” 17 pares Forex/M5

M13-M17 replicam os setups A-E de M8-M12 nos 17 pares Forex canÃ´nicos, com
buffer de um pip adaptado ao par e estado independente por modelo/par. Entrada
inicial, reentrada Stop, saÃ­da RSI 70/30, inversÃ£o SMA e filtros sÃ£o avaliados
em M5 fechado. XAUUSD/BTCUSD ficam fora do escopo e conta real segue bloqueada.
Contrato: `docs/architecture/OPERATIONAL_MODELS_M13_M17_FOREX_TREND_FILTERS.md`.

M8-M17 iniciam com 201 registros M5 por ativo: 200 velas fechadas e a vela
atual em formacao. A janela e deslizante tanto em RAM quanto no arquivo
persistido: a vela nova substitui uma vela do mesmo horario ou remove a mais
antiga, sem ultrapassar 201. Quando
o ultimo lote vivo ainda nao esta disponivel, o runtime pode preaquecer os
indicadores com os 201 registros mais recentes do banco local, mas marca a serie
como `LOCAL_HISTORY_SEED` e bloqueia qualquer Trade Plan. A primeira leitura
MT5 valida substitui a semente, muda a origem para `LIVE` e somente entao o
modelo pode liberar entrada. O cache fica em `.traderia/`, usa escrita atomica
e nunca e versionado.

Os indicadores de M8-M17 sao calculados localmente somente depois que o MT5
entrega um lote integral, atual e cronologicamente coerente de 201 registros M5.
A vela atual e excluida do calculo. O plano registra
`indicator_source=LOCAL_MT5_CLOSED_CANDLES_200` e o provider exige
`indicator_closed_candle_time` igual ao candle fechado do Trade Plan. Lote
parcial, semente local, mistura de periodos ou cache antigo podem ser exibidos
para diagnostico, mas nunca autorizam ordem. A janela continua deslizante: a
202a observacao remove a mais antiga e mantem exatamente 201 em RAM e no cache.

O mesmo contrato vale para os modelos materializados pelo Lab. O Lab congela
os parametros pesquisados; o runtime atualiza EMA, SMA, RSI, ATR, ADX, momentum,
volatilidade e demais leituras com os 200 fechamentos atuais, sem executar
backtest nem recalcular o Lab pesado.

## Regra De Correcao Interligada

Todo erro encontrado deve ser avaliado no fluxo completo descrito em
`docs/architecture/END_TO_END_OPERATIONAL_FLOW.md`. A correcao deve atingir a
origem, contratos, consumidores, persistencia, telas e testes aplicaveis. Um
ajuste somente visual nao encerra um erro de fluxo, e toda causa estrutural deve
ser registrada tambem em `docs/EXECUTION_LOG.md`.

## Pesquisa De Grade Multiativos

`ALPHA017_MULTI_CURRENCY_GRID_MEAN_REVERSION` e uma hipotese `RESEARCH_ONLY`.
Ela pode usar o Replay de posicao unica para selecionar entradas candidatas,
mas isso nao valida uma grade. Grade, progressao de lote, exposicao correlacionada
e encerramento por cesta exigem contratos proprios de portfolio e uma missao
Demo posterior. A simples inclusao da Alpha no Lab nunca cria modelo operacional,
Trade Plan, ordem MT5 ou permissao de conta real.

## Modelo 21 Espelho Do M19

M21 e um modelo Demo independente derivado do contrato M19/ALPHA015. Ele usa o
mesmo candle M1 e os mesmos indicadores compartilhados, inverte BUY/SELL e
troca diretamente os niveis (`TP_M21 = SL_M19`, `SL_M21 = TP_M19`). A derivacao
dos fatores de risco ocorre a partir dos parametros M19 para impedir drift.
M19 nao depende do M21; ambos possuem cache, Trade Plan, duplicidade, comentario
MT5 e historico proprios. O provider admite no maximo uma posicao por modelo e
22 por par. Position Manager apenas audita os dois contratos fixos e conta real
permanece bloqueada.

## Modelo 22 Espelho Do M9

M22 e um modelo Demo independente derivado do Trend Pullback M9. Ele le os
mesmos candles M15/M1 e o mesmo gatilho fechado, inverte BUY/SELL e troca os
niveis (`TP_M22 = SL_M9`, `SL_M22 = TP_M9`). Com o contrato M9 atual, o M22
usa SL 2,5 ATR, alvo 1,25 ATR e RR 0,5. M9 permanece inalterado; os dois modelos
possuem decisao, cache, Trade Plan, duplicidade, comentario e historico proprios.

### Sublaboratorio Multi EA Trading

O `Multi EA Trading` e um fluxo exploratorio independente dentro da aba Lab.
Ele consome o extrato de posicoes e caches locais somente quando o usuario
aciona a pesquisa. A UI recebe apenas o JSON compacto pela `DashboardService`;
nao le CSV, SQLite nem chama provider diretamente durante o render.

O cache Forex oficial e aberto em modo read-only. Ouro usa exclusivamente
`.traderia/research/multi_ea_trading/history.sqlite`, com 5.000 candles em M1,
M5, M15, M30 e H1. Essa separacao impede que XAUUSD altere a lista oficial de
pares ou seja apagado pela atualizacao do banco operacional.

Resultados com `research_only=true` ou `operational_eligible=false` podem ser
exibidos no ranking de pesquisa, mas devem falhar fechado em selecao de setup,
configuracao vencedora operacional e construcao de Trade Plan.

## Retirada operacional sem perda de rastreabilidade

M3, M4, M6, M9, M11, M12, M13, M14 e M15 estao retirados desde 2026-08-12. A
lista de modelos autorizados para novas entradas nao pode conter esses IDs, e a
UI MT5/Relatorio nao deve oferece-los como selecao ativa. Seus contratos e
registros nao sao apagados: continuam disponiveis para historico, auditoria e
gestao de posicao legada.

O conjunto operacional vigente e M1, M2, M5, M7, M8, M10 e M16-M22. M5 pode
consultar resultados historicos de M1-M4, mas essa composicao nao concede
permissao de entrada aos modelos retirados M3 e M4.

O mapeamento de comentarios MT5 usa o numero canonico do modelo, nunca o indice
na lista de modelos ativos. Isso evita que a ausencia de M9, M11 ou M12 associe
um comentario `M10`, `M13` ou posterior ao contrato errado.

M19, M21 e M22 sao modelos ativos independentes. A reutilizacao de calculos ou
parametros de M9, M11 e M12 e uma dependencia matematica somente; nao autoriza
novas ordens dos modelos-base retirados.

O ranking do sublaboratorio seleciona candidatos exclusivamente no treino
cronologico. Score, classificacao e desempenho do holdout nao participam da
ordenacao; o holdout e somente auditoria posterior. O score e ajustado contra
o baseline aleatorio de 50%. A cobertura detalhada deve permanecer visivel por
ativo e timeframe, pois uma mesma posicao pode gerar eventos nao independentes
em varias series.

O bootstrap do extrato e feito pela fachada com `source_path` ou, em instalacao
limpa, pela variavel `TRADERIA_MULTI_EA_POSITIONS_CSV`. A tela nao acessa o CSV
diretamente.

## Historico do pico intratrade

O maior lucro flutuante observado por ticket pertence a camada de auditoria,
nao a estrategia. A leitura leve de posicoes atualiza um acumulador monotono em
`.traderia/runtime/mt5_position_profit_peaks.sqlite3`; o Relatorio consulta esse
estado quando a ordem estiver aberta ou fechada. Essa telemetria nao pode abrir
ou fechar ordem, mover SL/TP, recalcular indicadores ou iniciar o Lab.

## Modelo 24

O contrato completo e vigente do M24 esta em
`docs/architecture/OPERATIONAL_MODEL_24_XAU_RSI50_BASKET.md`. O modelo reutiliza
o cache compartilhado XAUUSD/M5, mas possui identidade, estado, comentario MT5,
resultado financeiro e auditoria independentes do M23. A entrada inicial usa
TP Fibonacci de 100% da perna estrutural anterior, congelado como preco
absoluto; a reentrada exige TP no fechamento do microtopo/microfundo 1+1
lucrativo mais recente. A cesta liquida de +US$1.000
continua como alvo coletivo. A entrada inicial exige cruzamento do preco na
SMA20 e cruzamento do RSI14 em 50 na mesma direcao. Os eventos podem ocorrer
em M5 diferentes, mas ambos devem permanecer validos. A distancia
`abs(SMA20-SMA50)/ATR14` permanece somente como leitura informativa.
A `INITIAL` preserva esses cruzamentos como gatilho e usa a propria vela que
cruzou a SMA20 para o SL: BUY nasce um pip abaixo da minima dessa vela e SELL
um pip acima da maxima. Depois, o SL somente avanca quando o M5 rompe o
microtopo/microfundo anterior e confirma o novo fundo/topo de protecao; nunca
recua. O Full Exit RSI50 da `INITIAL` espera duas velas M5 fechadas posteriores
ao candle de entrada e fica liberado a partir da terceira.
A reentrada nao exige novo cruzamento nem faixa de RSI: depois do retorno a
SMA20, gera BUY_STOP/SELL_STOP na maxima/minima do ultimo M5. Se o preco vivo
ja rompeu o gatilho, a entrada ocorre a mercado. O SL usa o micro pivo 1+1
confirmado mais recente, limitado aos ultimos cinco M5 fechados, e o TP projeta
Fibonacci 100% da perna estrutural anterior.
M8, M10 e M18-M22 sao somente identidades historicas legadas: o M24 atual tem
uma unica rota autonoma e nao herda ADX, inclinacao da SMA50 nem filtro de
distancia entre medias.
O roteamento da cesta cria esse plano M5 antes da barreira do plano heuristico
H1; assim, `SEM_GATILHO_VALIDO` no plano-base nao impede a avaliacao do M24.
O Position Manager aceita somente novos micro pivos que apertem o stop. Depois
de Full Exit por retorno do RSI 70/30, a primeira reentrada valida do mesmo lado
nao e mais descartada. A `CONTINUATION` e liberada somente quando o historico
MT5 confirma que a `REENTRY` zerou pelo TP e o RSI cruza o extremo; entra a
mercado com `0,10` lote, sem TP individual e com SL exato no fundo/topo do M5
fechado anterior. Depois, a SMA20 pode apertar esse SL somente a favor. Nenhuma
posicao M24 fecha por inversao SMA20/SMA50.
`INITIAL`, `REENTRY` e `CONTINUATION` preservam as saidas RSI do contrato. Na
`INITIAL`, RSI70 BUY ou RSI30 SELL remove o TP; o retorno do extremo confirma o
Full Exit.
Se uma `REENTRY` aberta falhar o TP Fibonacci e retornar ao range, o Position
Manager nao abre nova ordem: reposiciona TP no fechamento do microextremo
favoravel anterior e SL em RR `3:1`, juntos e sem afrouxar o SL existente.

## Modelo 25

O contrato oficial esta em
`docs/architecture/OPERATIONAL_MODEL_25_MULTI_ASSET_RSI50_BASKET.md`. O M25
opera exclusivamente `XAUUSD/M5` como agregador independente de M8, M10 e
M18-M22. Ele nao recalcula setups: copia direcao, candle, tipo de ordem,
entrada, SL e TP do plano executavel de cada fonte e conserva sua identidade.
Cada fonte pode manter uma `INITIAL` e uma `REENTRY`; lados opostos nao
coexistem. O Full Exit adicional de `+US$1.000` considera somente posicoes M25.
Quando duas ou mais fontes ficam prontas no mesmo snapshot, o roteador percorre
todas no mesmo ciclo e envia cada ordem sequencialmente ao provider. Nenhuma
fonte ganha prioridade por encerrar antecipadamente a passagem do lote.
O contrato V2 nao le o estado de entrada/reentrada do antigo M25 multiativo,
mas preserva seus arquivos e logs como historico.
O contrato V5 mantÃ©m a distÃ¢ncia `abs(SMA20-SMA50)/ATR14` apenas como leitura
informativa no Ãºltimo M5 fechado da janela compartilhada de 200 velas. A
distÃ¢ncia nÃ£o bloqueia `INITIAL`, `REENTRY` ou plano-fonte.
### Saida teorica: lado de posicoes e ordens pendentes

A tabela `Saida Teorica MT5` pode manter visiveis posicoes `ABERTA` e ordens
pendentes `ORDEM_ABERTA`. A coluna de lado preserva o tipo nativo: posicoes
executadas aparecem como `COMPRAR`/`VENDER`, enquanto pendencias aparecem como
`BUY STOP`, `SELL STOP`, `BUY LIMIT`, `SELL LIMIT` ou suas variantes Stop Limit.
Codigos de `DEAL` nao podem reutilizar o mapa ampliado de ordens, evitando
classificar deposito, ajuste ou saldo como negociacao.

## Modelo 26

O contrato oficial esta em
`docs/architecture/OPERATIONAL_MODEL_26_XAU_M5_CANDLE_STRUCTURE.md`. O M26 e uma rota
independente em `XAUUSD/M5`, sem substituir o M8. Ele reutiliza a janela
compartilhada de 200 candles fechados mais o candle atual. Nao usa SMA; usa
RSI14 para enquadrar continuidade/lateralizacao e confirmar exaustao.
A rota de continuidade reconhece movimento, uma vela contraria de pausa e
arma ordem Stop na extremidade da pausa para executar somente na retomada.
O SL nasce alem do microfundo/microtopo formado pelo candle de recuo. A lateralizacao apenas
seleciona entrada e alvos: tres marcacoes alternadas formadas diretamente por
sequencias `2+2` armam ordem Limit entre as bordas confirmadas. As duas rotas
sao independentes e podem manter ordens simultaneas; cada Trade Plan grava
`CONT`, `LAT` ou `EXH`, de modo que provider e Position Manager nao misturem suas
pendencias, posicoes ou saidas. O modelo opera somente em Demo e nao recalcula
Lab pesado. Desde o contrato V21, a identidade da rota atravessa decisao,
Trade Plan, Robot Service e provider; a idempotencia do candle e isolada por
rota para uma avaliacao nao bloquear outra entrada valida.

Nos relatorios e monitores, a identidade do modelo deve ser reconhecida pelo
token numerico completo. Prefixos parciais sao proibidos: `M26` corresponde
somente ao `MODELO26` e nunca pode ser classificado como `M2`. O mesmo contrato
vale para os proximos modelos adicionados ao catalogo operacional.


## Politica ativa em 2026-12-01: decisao Demo paralela, sem segundo filtro patrimonial

A rota independente da Real consome a decisao validada pela Demo imediatamente
antes do envio ao broker Demo, sem aguardar sua resposta. O filtro patrimonial
adicional da Real foi retirado por autorizacao do usuario. As regras da Demo,
inclusive os criterios M29 de canal/transicao para reforcos, nao foram alteradas.
O modulo real_equity_entry_gate permanece apenas como legado, fora dessa rota.

A ordem Real registra real_entry_policy=DEMO_VALIDATED_PARALLEL_NO_EXTRA_EQUITY_V2
e real_additional_equity_filter=false. O status publica a mesma politica e
real_equity_entry_filter=DISABLED_FOLLOW_DEMO. Prova de origem e conteudo, TTL de
3 s, reserva antes do envio, conciliacao de resultados incertos e mapeamento de
pares continuam obrigatorios. Entradas historicas filtradas nao sao recuperadas.

Permanecem os lotes e objetivo financeiro proprios da Real, TP um tick mais
proximo quando aplicavel, stop e gestao de saidas registradas por modelo. Sem TP
individual nao se inventa alvo. Identidade da conta, margem, agenda, limites de
posicoes e demais verificacoes locais ainda podem impedir um envio; paralelismo
nao promete execucao identica pelas corretoras. Nao sao recalculados sinais de
entrada na Real. Validacao: 253 testes e dois subtestes em checkout isolado,
incluindo idempotencia, expiracao, saidas, sizing, um tick e despacho paralelo.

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
### 2026-12-02 - Correcao de escopo: volatilidade na Demo antes de compartilhar
- Usuario confirmou "E assim que eu quero": filtrar XAUUSD na Demo e compartilhar apenas a decisao liberada com a Real em paralelo. Substitui a proposta exclusiva da Real. Contrato atual: docs/architecture/DEMO_GOLD_VOLATILITY_FILTER.md.
- Removidos os vetos de volatilidade do follower/worker Real. Provider Demo verifica antes de substituir pendencia e imediatamente antes de publicar/enviar; bloqueio impede tanto a ordem Demo quanto o sinal Real. Original e reforcos, BUY/SELL. Real mantem TP um tick quando houver, lotes/cesta e saidas existentes.
- Regra M5/ATR/SMA preservada. Journal pequeno descarta sinais bloqueados inclusive apos liberar, desativar e reiniciar. Sinal novo exige candle fechado posterior a liberacao. Posicoes, pendencias existentes, SL/TP e outros ativos preservados; sem fila ou envio automatico na liberacao.
- Validacao isolada: 391 testes e 11 subtestes passaram. Inclui veto antes do despacho, liberacao antes do aceite Demo, ausencia de segundo veto Real, fixture causal 02/12, saidas/SL/TP e um tick. Nao foi executado backtest completo da nova politica conjunta de cestas/canais.
- Configuracao antiga exclusiva Real desativada. Solicitacao local Demo salva enabled=true, DEMO_GOLD_CLOSED_M5_V2, conta Demo do supervisor. Ainda SEM comprovacao de carregamento no processo Demo (recibo inexistente as 16:47 BRT). Nao confundir configuracao com ativacao. Nenhum processo reiniciado e nenhuma ordem enviada para teste. O antigo passo de reiniciar SOMENTE a Real esta superado; e necessario carregar a versao nova no painel/processo Demo.
- Arquivos runtime permanecem fora do Git. Alteracoes locais preexistentes de memoria/supervisor e pesquisas preservadas e excluidas da missao.
### 2026-12-02 - Mensagens do supervisor para o filtro de ouro
- Usuario solicitou incluir o filtro nas mensagens de checagem. Novo observador passivo le configuracao/recibo pequenos, valida identidade Demo, versao, configuracao, PID do painel e idade da evidencia. Sem consulta MT5, recalculo, ativacao, desativacao ou reinicio.
- Item "Filtro de volatilidade do ouro - Demo e Real" distingue desligado, solicitado sem confirmacao, PAUSED saudavel (toque SMA20, ATR e limite), READY para novo sinal, dados indisponiveis e evidencia antiga. Ausencia de candidato/recibo recente e PENDING, nao falha inventada. Nao adiciona bloqueio global nem reparo automatico; o veto operacional continua exclusivamente na Demo antes do compartilhamento.
- Mensagem de eventos inclui a explicacao do filtro e registra mudanca de estado mesmo quando a cor geral do supervisor nao muda. Alertas de falha usam o canal local existente, sem destinatarios externos.
- Validacao isolada: 79 testes passaram. Checagem agendada de 16:55 BRT ja publicou o item PENDING: solicitado ligado, ainda sem avaliacao Demo registrada. Isso confirma integracao no supervisor, NAO ativacao do filtro no executor. Nenhuma ordem ou reinicio para teste.
- Alteracoes anteriores nao relacionadas em supervisor/memoria foram preservadas no workspace e excluidas do commit por selecao dos trechos desta missao.