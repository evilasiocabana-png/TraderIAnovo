# Real: originais e reforcos condicionados ao M29 da Demo

Missao 20261202_REAL_M29_SOURCE_PERMISSION. Pedido do usuario: a Real recebe
os sinais originais e os reforcos somente quando o M29 autoriza a mesma fonte
e ativo na Demo. Substitui a politica sem veto adicional de 2026-12-01.

## Comportamento

- Demo continua avaliando e executando suas regras existentes.
- Toda nova decisao M23 recebida pela Real exige a permissao patrimonial M29
  da curva original Demo de sua fonte/ativo. Originais M1/M2/M5/M7/M8/M10/M18/M20
  e copias M29 passam pelo mesmo criterio; M29 identifica a fonte pelo contrato
  `m23_m29_origin_source`. Permissao de um ativo/modelo nao libera outro.
- Trata-se da permissao patrimonial ja existente: alta confirmada ou rompimento
  superior em transicao ligam; rompimento inferior desliga. Nao e uma nova regra
  de entrar somente na transicao. Demais filtros de sinal/executor permanecem.
- Original e reforco nao precisam ser enviados como um par atomico. Cada sinal
  realmente produzido pela Demo e avaliado, com mapeamento de par preservado
  quando exigido pelo plano. Nao fabrica uma segunda ordem se faltar sinal.
- Leitura passiva de `m29_sequence.json`, com conta Demo confirmada e idade
  maxima de 60 segundos. Reaproveita calculos por observacao e fonte/ativo;
  nao abre outra conexao MT5 nem consulta a curva da Real para autorizar.
- Permissao negada/indisponivel grava `FILTERED` e nao recupera esse sinal
  antigo quando o canal liberar depois. Prova paralela mantem prazo de 3 s.
- O provider reconfirma prova, permissao e referencia imediatamente antes do
  envio; mudanca de referencia exige nova decisao. Nao confia em flag isolada
  inserida em um plano.
- A condicao vale na admissao de novas ordens. Nao cancela retroativamente
  ordens pendentes nem fecha posicoes existentes quando a permissao muda.
  Uma pendente aceita anteriormente pode ser executada depois pela corretora.
- Preservados: TP Real um tick mais proximo quando valido, ausencia de TP quando
  a fonte nao fornece, lotes 0,01/0,02, SL, margem, agenda, idempotencia,
  cesta Real e gestao de saida propria dos tickets existentes.

## Identificacao

- `real_entry_policy=DEMO_PARALLEL_M29_AUTHORIZED_SOURCE_V3`
- `real_equity_entry_filter=DEMO_M29_PERMISSION_REQUIRED`
- `real_additional_equity_filter=true`
- Plano Real registra `real_equity_gate` com fonte, ativo, permissao,
  referencia, quantidade de encerramentos e horario da observacao Demo.

## Validacao em 2026-12-02

119 testes direcionados passaram no workspace. Bateria ampliada encontrou
cinco falhas de testes Demo influenciados pelo runtime local; uma copia isolada
de HEAD com apenas os arquivos desta mudanca e sem `.traderia` passou em
235 testes e dois subtestes. Inclui prova vencida, separacao fonte/ativo,
original+M29 autorizado, ambos negados, evidencia ausente/vencida, mudanca de
referencia, nao reenvio, TP de um tick, sizing e saidas existentes.

Consulta passiva no snapshot corrente: M8/XAUUSD permitido; M7/M10/M18/M20
bloqueados. Primeira consulta por fonte ~25-70 ms; cache ~0,38 ms. Medicao local
do filtro, nao latencia completa de envio ou garantia de execucao.

## Ativacao

Codigo preparado; executor em funcionamento ainda identificado com politica V2
na verificacao de 2026-12-02 12:40 BRT. Nenhum reinicio ou ordem foi provocado
por esta missao. A nova politica so estara ativa apos reinicio e confirmacao
dos campos V3 no status. O script `scripts/restart_real_background.ps1` exige
ATIVAR e confirma politica M29, TP de um tick e gestao de saidas no novo processo.
Nao basta commit/push para afirmar ativacao.
