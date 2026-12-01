# Supervisao da memoria e recuperacao do painel

Missao 20261201_SUPERVISOR_RAM_HEALTH. O supervisor mede o RSS do processo Streamlit do projeto na porta 8532, confirma o guard PowerShell exato pelo argumento -File e cruza PID/inicio com o heartbeat atomico. Nao soma memoria do Chrome nem confunde processo da Real com painel.

A cada ciclo agendado, apresenta Memoria do painel, Protecao automatica de memoria e Recuperacao apos reinicio. Faixa preventiva: 80% do limite real do guard (hoje 1280 MB de 1600 MB). Medicao acima do limite fica FAIL; faixa preventiva fica PENDING. Mede variacao entre amostras somente do mesmo processo. Nenhum destes estados muda block_entries ou blocked_symbols nem aciona o reparador do supervisor.

O guard existente continua decidindo os reinicios por limite de RAM ou cinco falhas HTTP consecutivas. O heartbeat e atualizado antes/depois de Invoke-GuardCycle; conclusao recente e obrigatoria para marcar protecao ativa. Processo aberto com heartbeat ou conclusao atrasada em mais de 180 segundos fica sem confirmacao/FAIL. Uma nova instancia tem periodo inicial de aguardando conclusao. PID reutilizado, limite divergente ou acompanhamento de outro painel nao sao classificados como saudaveis.

Antes de iniciar recuperacao por ausencia, limite ou falhas HTTP, o guard grava motivo, instante e processo anterior. A chamada de inicio nao significa recuperacao concluida. Supervisor exige processo novo posterior a tentativa, HTTP confirmado, ciclo operacional recente posterior ao novo processo, guard ativo e RAM abaixo do limite. Nao exige nova ordem. Recuperacao confirmada vira registro historico enquanto as leituras atuais continuam independentes.

Arquivos locais fora do Git: .traderia/runtime/streamlit_ram_guard_state.json e secao memory de supervisor_state.json. Logs jsonl existentes preservados. Leitura de processos via psutil, sem acesso MT5 e sem subprocessos novos na checagem de RAM. Medicao local ~89 ms; nao mede tempo total de entrada ou pagina.

Ativacao de 2026-12-01: somente guard recarregado com os mesmos parametros e ambiente, painel e executor Real intactos. Heartbeat concluido e medicao ~1232 MB confirmados no supervisor. 67 testes passaram, incluindo identidade, concorrencia de processos, limites, ausencia de evidencias, recuperacao incompleta e preservacao dos gates; PowerShell validado por parser. Nenhum reinicio de painel foi provocado para teste. A interface genericamente renderiza os checks persistidos; nao requer recarga de codigo do painel para mostrar os novos itens.
