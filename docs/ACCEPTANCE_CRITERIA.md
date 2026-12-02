# Acceptance Criteria

## Modelos aposentados M24/M25

- M24 e M25 nao podem aparecer entre os modelos selecionaveis;
- estado persistido antigo com M24/M25 deve ser descartado com fallback seguro;
- o provider deve rejeitar qualquer nova ordem atribuida a M24/M25;
- operacoes antigas continuam identificadas corretamente no historico;
- graficos ativos nao exibem M24/M25 como modelos operacionais.

`M24_CONTRACT=M24_SETUP_V19_20260823; SHA256=d918353322bc17fd17e1c7d0ba47272cf19431ef2c60d9cd1686829f2802c05f`

`M25_CONTRACT=M25_XAU_SOURCES_V6_20260820; FINGERPRINT=d0d758099058ffde`

## Criterios Gerais

Toda mudanca deve:

- preservar abertura do app em `http://localhost:8532`;
- manter `.traderia/` fora do Git;
- ter validacao local minima;
- evitar ciclos automaticos bloqueantes;
- respeitar o limite read-only/demo do MT5;
- reler no provider a selecao persistida imediatamente antes de `order_send` e
  falhar fechado para qualquer modelo nao marcado;
- atualizar documentacao quando mudar fluxo operacional.

## MT5 Forex

Aceito quando:

- aba abre sem chamar leitura MT5 pesada por ciclo;
- mostra ultimo estado local ou snapshot disponivel;
- nao trava a UI quando MT5 esta lento;
- nao possui botao ou texto prometendo atualizacao automatica por ciclo;
- nao envia ordem real.

## Lab

Aceito quando:

- usa `.traderia/` local da TraderIA Novo;
- nao depende de `TraderIA_WDO`;
- `Atualizar calculos` roda localmente;
- se nao houver candles completos, preserva ultimo snapshot local valido;
- resultados pesados nao entram no Git.

## Relatorios

Aceito quando:

- carrega auditoria local ao abrir;
- guarda cache de sessao;
- atualiza por botao;
- mostra totais de registros, aceitos, auditados, conferencias e divergencias;
- nao reroda por fragmento/ciclo automatico.

## GitHub

Aceito quando:

- codigo e docs sao commitados;
- remoto `origin` aponta para `evilasiocabana-png/TraderIAnovo`;
- `.gitignore` protege runtime local;
- commits tem mensagens claras.

## Validacao Minima

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m py_compile dashboard_app.py application\dashboard_service.py
```

## Validacao Funcional Recomendada

```powershell
python - <<'PY'
from application.dashboard_service import DashboardService
s = DashboardService()
print(len(s.get_mt5_research_constants().rows))
report = s.get_mt5_trade_audit_report()
print(report.total_local_records, report.total_audited, report.total_matched)
PY
```

## Modelo 24 XAU RSI50 Basket

Aceito quando:

- opera uma unica rota autonoma `M24_PROPRIO` somente em XAUUSD/M5; IDs de
  fontes M8, M10 e M18-M22 sao reconhecidos apenas em historico legado;
- nunca reutiliza precos/SL do XAUUSD para gerar candidato em outro simbolo;
- entrada inicial exige novo cruzamento do preco na SMA20 e novo cruzamento do
  RSI14 em 50 na mesma direcao; podem ocorrer em candles M5 diferentes, mas
  ambos devem existir e permanecer validos;
- a distancia `abs(SMA20-SMA50)/ATR14` pode ser exibida para auditoria, mas
  nao pode bloquear nenhuma entrada M24;
- entrada inicial entra a mercado com SL referenciado na vela que cruzou a
  SMA20: minima dessa vela menos `0,01` no BUY e maxima mais `0,01` no SELL;
- o SL inicial so avanca depois de rompimento estrutural: BUY rompe o topo
  anterior e protege abaixo do microfundo criado; SELL faz o inverso; nunca
  pode afrouxar;
- entrada principal nao exige SMA20 acima/abaixo da SMA50 e nao executa Full
  Exit quando essas duas medias invertem; BUY e SELL sao simetricos;
- reentrada nao exige novo cruzamento nem faixa de RSI: exige retorno a SMA20 e
  retomada pelo rompimento da maxima/minima do ultimo M5;
- antes do rompimento usa ordem Stop atualizada a cada novo candle; se o preco
  vivo ja ultrapassou o gatilho, entra a mercado;
- plano-base H1 sem gatilho nao bloqueia a materializacao do plano proprio M5
  do M24;
- o avaliador M24 aceita diretamente os objetos `Candle` canonicos recebidos do
  cache operacional, sem conversao manual de campos;
- a entrada inicial M24 envia TP pela projecao Fibonacci de 100% da ultima
  perna estrutural completa anterior; BUY soma a perna ao preco de entrada e
  SELL subtrai, sem fallback fixo;
- ao atingir RSI70 no BUY inicial ou RSI30 no SELL inicial, o Position Manager
  remove o TP e preserva a posicao ate o Full Exit no retorno do RSI;
- a reentrada exige TP Fibonacci de 100% da ultima perna estrutural completa;
- a reentrada exige SL em micro pivo 1+1 confirmado nos ultimos cinco
  candles M5 fechados;
- o SL da reentrada so avanca para um novo micro pivo favoravel e nunca
  afrouxa;
- depois de Full Exit BUY no retorno do RSI abaixo de 70 ou SELL no retorno
  acima de 30, a primeira reentrada valida na mesma direcao pode ser liberada;
- `CONTINUATION` e armada pelo TP Fibonacci aceito da `INITIAL`, uma unica vez
  por lado, em ordem Stop um pip alem do alvo para a `INITIAL` concluir primeiro;
- `CONTINUATION` usa `0,10` lote, sem TP individual e SL no extremo do ultimo M5
  fechado; o SL acompanha esse extremo somente a favor a cada candle novo;
- BUY `CONTINUATION` faz Full Exit ao RSI14 atingir 70 e SELL ao atingir 30;
- `LATERALIZATION` nunca abre ou aumenta posicao: uma `REENTRY` aberta que nao
  executou o TP Fibonacci e retornou ao range reposiciona TP no fechamento do
  microtopo anterior no BUY ou microfundo anterior no SELL e SL em RR `3:1`;
- o reposicionamento de range altera SL/TP juntos, preserva SL mais protetivo e
  mantem o volume original `0,10`; `0,10` e apenas classificacao reservada;
- existe no maximo uma posicao M24 aberta por papel (`INITIAL`, `REENTRY` e
  `CONTINUATION`) e lados opostos nunca coexistem;
- o Full Exit RSI50 da entrada inicial fica bloqueado nas duas primeiras velas
  M5 fechadas posteriores a entrada e e liberado a partir da terceira;
  reentrada/continuacao, retorno RSI 70/30, SL individual e cesta preservam
  suas regras; inversao SMA20/50 nao encerra nenhuma posicao M24;
- cesta fecha somente posicoes M24 em +US$1.000 liquidos;
- comentarios, estado, auditoria e relatorio distinguem M24 de M23;
- a tabela `Em negociacao` mostra `Tipo de entrada` antes de `Alvo`, usando
  `PRINCIPAL`, `REENTRADA` ou `CONTINUAÃ‡ÃƒO` somente quando o contrato persistido
  comprovar;
- testes nao conectam nem enviam ordem ao MT5.

## Modelo 25 - cesta das fontes XAU

Aceito quando:

- opera exclusivamente `XAUUSD/M5`;
- avalia exatamente M8, M10, M18, M19, M20, M21 e M22;
- copia sem recalculo direcao, candle, ordem, entrada, SL e TP da fonte;
- mantem estado, duplicidade e papeis `INITIAL/REENTRY` independentes por fonte;
- admite no maximo uma posicao de cada papel por fonte e bloqueia lados opostos;
- usa `0,10` lote na inicial e `0,10` na reentrada;
- nao inventa TP: preserva a ausencia de alvo ou o alvo estrutural da fonte;
- usa somente o snapshot M5 compartilhado e nao chama Lab pesado no runtime;
- mostra a distÃ¢ncia SMA20/SMA50 normalizada pelo ATR14 apenas para auditoria,
  sem bloquear entrada inicial ou reentrada;
- rejeita no Robo Demo e no provider qualquer simbolo diferente de XAUUSD;
- fecha somente a cesta M25 ao atingir `+US$1.000` liquidos;
- aparece no seletor, Entrada Teorica, Saida Teorica e Relatorio;
- nao entra em `Todos` nem se combina acidentalmente com M23/M24;
- preserva o historico V1 sem ler seu estado no roteamento V2;
- preserva bloqueio de conta real e testes nao enviam ordens ao MT5.

## Modelo 26 - continuidade e lateralizacao por candles XAUUSD/M5

Aceito quando:

- M25 permanece inalterado;
- opera exclusivamente `XAUUSD/M5` e somente em conta Demo;
- usa 200 candles fechados e ignora o candle atual na decisao;
- nao usa SMA; usa RSI14 somente nas faixas de cada rota;
- continuidade comprada usa movimento verde e pausa vermelha, com ordem Stop
  na extremidade da pausa; a venda usa a sequencia espelhada;
- continuidade arma Stop no extremo do candle contrario, usa lote `0,01`,
  move o SL apenas para proteger e faz Full Exit com dois candles contrarios;
- topo e fundo laterais sao marcados diretamente por `2 verdes + 2 vermelhos`
  e `2 vermelhos + 2 verdes`, respectivamente;
- lateralizacao BUY exige duas ou mais velas vermelhas e `50 < RSI14 <= 70`;
- lateralizacao SELL exige duas ou mais velas verdes e `30 <= RSI14 < 50`;
- BUY arma `BUY_STOP` na maxima da ultima vermelha, com SL `0,01` abaixo do
  fundo criado pela sequencia e TP no topo estrutural anterior;
- SELL arma `SELL_STOP` na minima da ultima verde, com SL `0,01` acima do topo
  criado pela sequencia e TP no fundo estrutural anterior;
- a rota lateral usa lote `0,02` e preserva o SL/TP estrutural;
- continuidade e lateralizacao podem gerar ordens simultaneas no mesmo ciclo;
- existe no maximo uma pendencia/posicao por rota, e a atualizacao de uma rota
  nunca substitui nem bloqueia a ordem da outra;
- Entrada Teorica e executor usam a mesma decisao do snapshot compartilhado;
- o comentario MT5 preserva `M26` e a saida teorica reconhece o modelo gravado;
- o modelo aparece no seletor, mas nao e marcado automaticamente;
- nao executa Lab pesado, nao faz leitura MT5 adicional e nao envia ordem em teste;
- testes de contrato, coexistencia das duas rotas, direcao, materializacao,
  volumes, Full Exit, SL movel e provider permanecem aprovados.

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