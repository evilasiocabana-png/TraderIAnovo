# Filtro opcional de volatilidade do ouro na Real

**SUPERADO por correcao de escopo do usuario em 02/12/2026.** O filtro agora
pertence a Demo antes do despacho paralelo. Consultar
[contrato atual](DEMO_GOLD_VOLATILITY_FILTER.md). O restante deste documento e
registro historico da proposta exclusiva da Real, que nao deve ser ativada.

Missao `20261202_REAL_GOLD_VOLATILITY_FILTER`, autorizada para preparacao e testes.
**Nao ativado; nenhum painel, terminal ou executor foi reiniciado nesta missao.**
Versao: `REAL_GOLD_CLOSED_M5_V1`. Ausencia de configuracao significa desligado.

## Regra implementada

- Somente novos envios de `XAUUSD` na rota Real que acompanha a Demo, compras
  e vendas, originais e reforcos. A Demo nao recebe este filtro.
- Um M5 **fechado**, com fechamento maior que abertura, inicia a pausa quando
  `maxima - minima >= 3 * media(amplitude dos 12 M5 anteriores)`.
- Congela o ATR14 de Wilder do M5 anterior ao pico. O TR inclui a diferenca
  para o fechamento anterior; o primeiro ATR e a media dos primeiros 14 TRs.
- Depois do candle disparador, registra toque quando a faixa maxima/minima de
  um M5 fechado contem a SMA dos **20 fechamentos anteriores**. Essa SMA e a
  referencia disponivel no inicio do candle, sem usar candles futuros.
- O toque permanece registrado. Libera no fechamento de um M5 posterior quando
  o toque ja ocorreu e o ATR14 desse M5 esta em ate 1,5 vezes o ATR congelado,
  desde que esse candle nao seja outro pico de alta. Picos durante a pausa nao
  aumentam o ATR de referencia. O candle disparador nao libera a propria pausa.
- A liberacao apenas permite avaliar uma decisao Demo **criada depois** dela.
  Nenhuma ordem e gerada pela liberacao. Sinais bloqueados sao registrados como
  `FILTERED` (ou rejeicao definitiva na ultima verificacao), sem fila/reenvio.
- Nao cancela ordens pendentes nem fecha posicoes. Pendencias anteriores podem
  executar durante a pausa. Stops, TPs (inclusive o ajuste de um tick), lotes,
  cesta, regras de saida e outros ativos preservam seu comportamento.

## Integracao e custo

`application/real_gold_volatility.py` implementa estado incremental; o follower
confere antes de reservar/envia-lo. O provider confere novamente antes de uma
possivel substituicao de pendencia e antes do envio nativo. Fechamentos e
alteracoes de SL/TP nao passam por esse veto.

O executor chama primeiro a gestao existente de posicoes. Depois atualiza o
filtro e publica `gold_volatility_filter` no status. Isso nao cria outra rotina
de reinicio. O supervisor existente continua independente.

Configuracao pequena lida no maximo uma vez por segundo. Desligado nao consulta
candles/ticks nem grava estado de mercado. Ligado consulta a conexao Real ja
existente: ate 5.000 M5 na primeira carga, depois somente janela necessaria
(minimo 30) a cada novo fechamento. Mantem 20 candles e ATR em memoria/arquivo;
nao le o Relatorio pesado. Uma inicializacao pode reconstruir pausas ocorridas
antes da ativacao dentro dessa janela. Nao garante reconstruir um evento anterior
ao primeiro candle disponivel. Estado persistido preserva pausas mais longas.

O relogio do broker e inferido em horas inteiras a partir de tick recente e
comparado com o deslocamento persistido. Historico indisponivel, duplicado,
fora de ordem, OHLC invalido, ultimo M5 atrasado, divergencia da sobreposicao,
estado corrompido ou lacuna que exija mais de 10.000 candles bloqueiam apenas
novos envios de ouro. O estado nao e apagado para contornar o erro. Intervalos
sem candles preservam pausa/ATR; nao ha liberacao automatica por troca de dia.
Falhas sao expostas como `DATA_UNAVAILABLE`. Cache vence no limite exato do M5.

Runtime local, fora do Git:

- `.traderia/accounts/real-51618035/gold_volatility_config.json`
- `.traderia/accounts/real-51618035/gold_volatility_state.json`

Medicao offline: 3.444 candles processados em aproximadamente 22 ms; um novo
candle em 0,017 ms. Nao inclui IO/MT5, nem mede latencia total de uma entrada.

## Onde ativar e reverter

Depois de carregar a nova versao do painel e do executor por acao do usuario:

1. Abrir os controles **Contas MT5 / conta Real**.
2. Na secao **Filtro de volatilidade — ouro na Real**, marcar
   **Pausar novas entradas de XAUUSD apos pico de alta**.
3. Clicar **Salvar filtro do ouro**. Conferir a confirmacao do executor:
   `READY`, `PAUSED` ou `DATA_UNAVAILABLE`, com `enabled=true` e a versao acima.

Esse formulario nao inicia nem reinicia processos. Recusa ativacao enquanto o
status recente do executor nao confirmar que a implementacao foi carregada.
O atalho existente de reinicio da Real pode carregar o codigo, mas nao ativa
o filtro: o clique no formulario e separado. Nao executado nesta missao.
Como o painel atual nao recarrega codigo automaticamente, esta entrega nao
afirma que o novo controle ja esteja visivel no painel aberto.

Para reverter somente o filtro: desmarcar e salvar, aguardando `DISABLED` no
status. Nao requer novo reinicio depois que o codigo esta carregado. Sinais
historicos bloqueados continuam descartados. Para reverter a implementacao,
reverter o commit desta missao e carregar a versao anterior em janela autorizada.

## Evidencia offline e limites do estudo

- Fixture de 02/12/2026: 140 candles fechados do export salvo, mais estado
  inicial reconstruido com o historico anterior; hash de origem na fixture.
- Pausa confirmada as **10:35 BRT**; ate o fim da amostra, **11:43 BRT**, ainda
  ativa: toque ocorrido, ATR ainda acima do limite. Testes com todos os prefixos
  e com serializacao/reinicio confirmam ausencia de antecipacao de dados.
- `scripts/replay_real_gold_volatility.py` reutiliza o algoritmo de producao,
  recebe snapshot/CSV exportados e nunca importa/conecta MetaTrader.
- Na amostra congelada de 780 operacoes (600–1.379), atribuicao por horario de
  criacao das ordens: US$ 12.417,14 sem filtro; US$ 15.757,44 retidos; 51 ordens
  excluidas, incluindo 10 vencedoras. Nao reproduziu os US$ 15.538,34 informados
  para o prototipo externo. O prototipo de sete testes nao foi fornecido nesta
  pasta; nao foi presumido equivalente. Aqui o disparo espera M5 fechado e o
  toque na SMA anterior fica memorizado ate a contracao do ATR.
- Nao foi revalidado o valor de US$ 152,80 citado para a Real. Esta missao nao
  recalcula esse extrato nem promete aquela economia.
- Atribuicao preserva saidas/resultados realmente registrados: nao recalcula
  canais patrimoniais, cestas, pares, sinais contrafactuais, spread ou execucao
  Real. Nao e um backtest integral nem evidencia de ganho futuro.

Testes incluem padrao desligado, compras/vendas, original/reforco, fronteira M5,
pausa persistente, toque/ATR, rejeicao definitiva, saidas/SL/TP preservados,
configuracao UI explicita e recusa de ativacao em executor antigo. Bateria
ampliada isolada: 390 testes e 11 subtestes aprovados.

### 2026-12-02 16:39 BRT - Ativacao solicitada, carregamento pendente
- Usuario solicitou "Ative". Configuracao local do filtro salva com enabled=true e REAL_GOLD_CLOSED_M5_V1; runtime nao versionado.
- Precheck do atalho aprovado, sem encerrar/iniciar processos. Executor atual PID 18240 ainda nao publica gold_volatility_filter: configuracao preparada NAO equivale a filtro ativo.
- Proximo passo manual: executar TraderIA Real - Reiniciar com 1 tick e confirmar ATIVAR. Depois conferir novo processo, status recente, gold_volatility_filter.enabled=true, versao esperada e estado READY/PAUSED (DATA_UNAVAILABLE exige diagnostico). Confirmar tambem TP um tick e RECORDED_SOURCE_EXITS_V1.
- Nenhuma ordem enviada, nenhum processo reiniciado e nenhum teste financeiro provocado. Painel atual ainda requer carregar a versao nova para exibir o formulario. Reversao da solicitacao: set_enabled(False), ou desmarcar e salvar no formulario atualizado.
