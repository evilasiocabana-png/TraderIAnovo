# Rastreio leve dos canais patrimoniais

Missao 20261130_CHANNEL_HEALTH_TRACE autorizada em 2026-11-30: acompanhar os canais por fonte e ativo apos encerramentos, sem adicionar recalculo pesado ao caminho de decisao.

## Contrato

- O supervisor agendado usa a captura passiva m29_sequence, com identidade Demo e idade maxima de 180 segundos. Nao abre conexao MT5.
- Reconcilia encerramentos liquidos por fonte/ativo usando a continuidade autorizada. A assinatura nativa ignora patrimonio flutuante e precos de posicoes abertas; inclui os IDs abertos para nao antecipar encerramentos.
- Mantem cache local por referencia completa (IDs, horarios, valores ordenados). Historico inalterado reutiliza o canal; custos corrigidos tambem invalidam. Alteracao no codigo do calculo invalida o cache. Regressao de quantidade de encerramentos exige conciliacao.
- Compara canal completo: pivos, ancora, fim, inclinacao, bordas, estado, zona e permissao M29. Novo fechamento sem novo canal nao e erro. Sem canal formado e resultado legitimo.
- O robo Demo publica recibos dos calculos que JA realiza: avaliacao de referencia e revalidacao de reforco. O Relatorio publica apenas quando sua funcao de agrupamento e chamada pela pagina, nao durante a auditoria horaria.
- Recibos tem conta/fonte/ativo/etapa, referencia, geometria e horario. Fila em memoria coalescida com limite de 256 chaves por processo, lock nao bloqueante e escritor separado, em lotes a cada cinco segundos. Nenhuma escrita de disco ou novo calculo de canal no caminho operacional.
- Supervisor confronta recibos na rotina de um minuto. Pode agrupar varios encerramentos entre observacoes; nao promete auditoria sincrona a cada fechamento nem captura de todas as versoes intermediarias.
- Calculo do Relatorio conferido NAO comprova renderizacao do grafico no navegador. A tela usa apenas o ultimo canal; curvas agregadas continuam descritivas.
- Etapa ausente/observacoes de tempos diferentes ficam PENDING; nao sao consideradas divergencia comprovada. Sem candidato, a revalidacao de reforco pode continuar pendente normalmente. Referencia e geometria correspondentes confirmam a ultima avaliacao, nao envio de ordem.
- O supervisor exibe resumo e tabela por modelo/ativo. Divergencias geram FAIL e seguem o registro/alerta existente. O rastreio nao altera block_entries, blocked_symbols, selecao, lotes ou regras; nao aciona reparo/reinicio por falha de canal.
- Auditoria horaria passa a comparar sequencia liquida inteira e geometria completa, usando os dois calculos que ja existiam, em vez de apenas soma/quantidade/estado/zona.

## Escopo e limites

Rastreia a referencia patrimonial Demo dos reforcos, a revalidacao Demo e o calculo do Relatorio. O executor Real e suas ordens nao sao modificados; nao ha recibo novo de permissao Real nesta missao. Tambem nao mede slippage de execucao. A trilha e observacional; os gates existentes continuam responsaveis por impedir plano desatualizado.

Arquivos locais, fora do Git: runtime/supervisor_channel_health.json e runtime/supervisor_observations/channel_health_<pid>.json dentro de .traderia. Nao depende de reler o relatorio de aproximadamente 159 MB a cada minuto.

## Validacao

Bateria ampliada final: 167 testes aprovados, incluindo selecao dos recibos mais recentes e persistencia da falha quando historico regride ou um grupo desaparece. Cobre isolamento fonte/ativo, custos corrigidos, historico regressivo/incompleto, geometria divergente com mesmos agregados, ausencia legitima de canal, falta de recibo, concorrencia, fila limitada, identidade/idade e preservacao dos gates. Alteracao de versao do calculo tambem invalidada por teste adicional.

Benchmark offline com snapshot de 27 grupos: primeira conferencia ~1,28 s; repeticao sem mudanca ~90 ms e zero canais recalculados. Medicao da auditoria, nao latencia sinal-entrada. Valores variam com carga da maquina.


## Referencia leve na secao de canais

A ativacao revelou que M10, M18 e M20 XAUUSD no Relatorio ainda nao incorporavam um encerramento cada. A secao por fonte/ativo agora usa o snapshot compacto validado pelo supervisor, contendo a sequencia completa e a geometria atual. Valida conta, integridade da referencia, versao de calculo e frescor da captura nativa e da auditoria antes de usar. Se faltar evidencia recente, sinaliza explicitamente que o fallback e o Relatorio anterior. Nao muda os totais nem a atualizacao do relatorio completo. A auditoria horaria continua comparando esse relatorio independente com MT5.

Snapshot compacto medido ~573 KB; leitura e preparo dos 27 grupos ~57 ms. Nenhum recálculo de todos os canais na funcao de leitura do snapshot; o desenho do canal selecionado mantem o calculo visual existente. O tempo total da pagina nao foi medido nesta missao.

- Ativacao confirmada em 2026-11-30 por volta de 23:10 BRT: supervisor agendado e novo painel produzindo recibos; 27/27 grupos do calculo da secao de canais correspondem a referencia atual, sem divergencias. Demo concluiu ciclo posterior ao reinicio; executor Real original permaneceu ativo com TP um tick e gestao de saidas registrados. Selecao e estado online preservados byte a byte.
- Etapas sem candidato natural continuam PENDING; nenhuma entrada foi provocada para validar a trilha. Nao foi possivel inspecionar visualmente via CUA (timeout de service_info); confirmacao por recibos reais do processo da pagina, supervisor e estados de runtime. Latencia total da pagina/entrada nao foi medida.

O coletor le no maximo os 16 snapshots de processo mais recentes; nao apaga historico local.
