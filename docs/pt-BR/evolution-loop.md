# Ciclo de Evolução e Referência

[English](../en-US/evolution-loop.md) · **Português (Brasil)** · [Español](../es/evolution-loop.md) · [Início da Documentação](README.md)

Como o Atlas Evolution observa o Hermes (`0.23.1` – `1.0.0+`), rastreia recuperações causais, transforma falhas repetidas em lições medidas e amigas do cache de prompt, calcula o **Índice de Evolução** (`0–100`) em 5 partes e expõe cada comando e configuração.

## 1. Arquitetura Causal de Ponta a Ponta

```mermaid
flowchart LR
    A["Hooks do Hermes + Backfill 14d"] --> B["Assinaturas Limpas e Recuperações Causais"]
    B --> C["14 Padrões Fixos Concisos"]
    B -.-> D["Refletor (<= 6/dia, Prioridade Causal)"]
    C --> E["Manual Determinístico (Ordenado por ID)"]
    D -.->|"Quarentena"| E
    E --> F["Prompt Amigo do Cache e Dicas Cooperativas"]
    B --> G["Avaliação Poisson / Provisória e Índice 5 Partes"]
    H["Doctor 1.0 Offline, Deriva e AST de 51 Hooks"] --> I["Propostas e Ações Auto Reversíveis"]
    G --> I
```

1. **Sinais limpos e causais (`signals.py`, `experience.py`):**
   - Chamadas de ferramentas com erro viram em memória `(ferramenta, classe_de_falha, dica_curta_filtrada)` em 22 classes. Texto de conversa, prompts e argumentos brutos jamais são gravados.
   - Código de saída `1` benigno de `grep`/`egrep`/`fgrep`/`rg`/`diff`/`cmp` ("sem ocorrências" / "arquivos diferem") não conta como erro (saídas `>= 2` continuam contando), dicas `command_failed` incluem o programa CLI real (`git_exit_128`, `rg_exit_2`) e `manage_connections` não distorce latência.
   - **Recuperação causal no mesmo turno (`recovery_daily`):** Quando uma falha é seguida no mesmo turno por sucesso na mesma ferramenta, o `TurnTracker` grava `(assinatura, ferramenta, programa_que_funcionou)` para o refletor priorizar falhas que o agente já descobriu como consertar.
2. **Derivação de lições e preservação de cache de prompt (`lessons.py`):**
   - Quando uma assinatura repete `>= 3` vezes em `>= 2` sessões ou dias (`MIN_OCCURRENCES = 3`), um padrão fixo gera uma lição concisa (`<= 240` caracteres) de uma frase (`active` em `lessons: auto` após 2 ocorrências nos seus turnos; `candidate` em `suggest`). Plugins reescritores instalados (`atlas-rtk`, `rtk-rewrite`) suprimem falsas lições `missing_dependency` para seus binários, e recusas de aprovação (`approval_refused`) nunca viram lição.
   - **Ordem determinística para cache de prompt:** Após selecionar o top-K por evidência, tanto o manual no prompt quanto as lições do dono em DMs ordenam por `lesson.id`, evitando invalidação do prefixo `prompt_caching.cache_ttl: auto` quando contadores empatam.
3. **Refletor (`reflector.py`):** Para falhas do dono sem padrão fixo (priorizando as recuperadas causalmente), a tarefa auxiliar `evolution_reflector` redige uma lição validada em JSON a partir de um trecho redigido de `<= 300` caracteres (`<= 6`/dia por padrão). Rascunhos do refletor e do agente **ficam sempre em quarentena** até sua aprovação.
4. **Medição estatística e provisória (`lessons.py`):** Medida desde o instante exato da primeira leitura (`lesson_measure.first_shown`), informando explicitamente a `basis` (`failures_per_call` vs `failures_per_day`):
   - **Eficaz (`ajuda`):** A linha de base prevê `>= 3,0` falhas após a exposição e as falhas observadas caem com Poisson unilateral `p < 0,10`.
   - **Medição provisória ao vivo (`0.14.3`):** `evaluate()` persiste `rate_before`, `rate_after` e `basis` mesmo enquanto `verdict` é `None`. Lições ativas lidas há `>= 3` dias que cortaram a taxa de falha em `>= 50%` exibem progresso ao vivo `medindo (...)` e contribuem com peso `0,5` no Índice de Evolução (teto de `85` até haver uma lição formalmente `effective`).
   - **Ineficaz (`aposentada` em `auto`):** A taxa observada permanece `>= 90%` de uma linha de base positiva em `>= 3` falhas, ou a ferramenta fica sem uso por 30 dias.
5. **Contradições na memória, skills estratificadas e confundimento (`memory_care.py`, `skill_health.py`, `experiments.py`):**
   - `memory_care.review` aponta contradições numéricas de valor único (`conflict`, apenas consultivo, sem remoção automática) e consulta o scanner `_scan_memory_content` do Hermes 1.0 ao restaurar backups (`unsafe_content`).
   - `skill_outcomes` compara skills carregadas sobre turnos com uso de ferramentas (`with_tools`), evitando penalizar skills operacionais por turnos conversacionais.
   - `experiments` marca pacotes de `>= 5` mudanças simultâneas como `confounded`, reduzindo propostas `config_review` para risco `low`.

![Aba Lições na v0.14.3 com selos limpos de ferramentas e efeitos medidos por chamada](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-lessons-pt.png)

## 2. O Índice de Evolução (`0–100`)

Calculado por perfil e dia (`evolution_index.py`) quando ao menos 2 partes atingem amostra mínima de 7 dias, exibido com barras das 5 partes na **Visão geral**:

| Parte | Peso Padrão | O que mede | Amostra mínima (7d) |
|---|---:|---|---|
| `tools` | `30%` | Proporção de chamadas de ferramentas sem erro (`tool_daily`). | `40` chamadas |
| `turns` | `25%` | Turnos interativos concluídos e sem lentidão (`turn_daily`). | `20` turnos |
| `you` | `20%` | Baixa necessidade de correções ou perguntas repetidas (`feedback_daily`). | `20` turnos interativos |
| `lessons` | `10%` | Lições eficazes (`1,0`) + reduções provisórias `>= 50%` em 3d (`0,5`). | `1,0` peso combinado |
| `health` | `15%` | Gateway, integridade SQLite WAL, disco/memória/swap e sistema operacional. | Leitura ativa de saúde |

Quando a nota varia, `insights.py` explica qual parte puxou a mudança, destaca picos de falhas do dia e sugere até **3 ações de maior impacto**.

## 3. Modos e Ações Automáticas

| Ação | Manual | Assistido *(padrão)* | Auto *(você liga)* | Desfazer |
|---|---|---|---|---|
| Medir, pontuar, checar deriva e propor | Sim | Sim | Sim | — |
| Remover linha duplicada idêntica em `MEMORY.md` e `USER.md` | Proposta | **Automático** | **Automático** | Restaura backup validado em `memory-backups/` |
| Apontar contradição numérica na memória (`conflict`) | Consultivo | Consultivo | Consultivo *(nunca apaga sozinho)* | Ajuste manual na tela 8 ou no arquivo |
| Aposentar lições derivadas ineficazes / sem uso | Proposta | Proposta | **Automático** | `evolution lessons approve <id>` |
| Oferecer lições comprovadas aos demais perfis | Exportar manual | Exportar manual | **Automático** *(chega aguardando)* | `evolution lessons retire <id>` |
| Travar skill reescrita `>= 3` vezes em 7d pelo curador | Proposta | Proposta | **Automático** *(<= 3/rodada)* | `hermes -p <perfil> curator unlock <skill>` |
| Mover pasta quebrada `plugins/.install-*` para lixeira (30d) | Proposta | Proposta | **Automático** | `evolution decisions undo <id>` |
| Reparar Python morto do serviço systemd do gateway | `care fix-gateway` | `care fix-gateway` | **Automático** *(<= 1/dia, se parado)* | `evolution care undo-gateway` |
| Instalar plugin pelo catálogo em perfil ativo | `update --install-missing` | Proposta | **Automático** *(líder via catálogo)* | `evolution decisions undo <id>` |
| Limpar ferramentas antigas (`hermes pm gc`, `>= 300 MB`) | `care gc` | Proposta | **Automático** *(<= 1/sem, se livres)* | Baixado novamente pelo Hermes sob demanda |
| Desligar/remover/atualizar plugins, arquivar skills, `apt` | **Só você** | **Só você** | **Só você** | Impresso em cada proposta |

![Aba Propostas na v0.14.3 com filtro instantâneo, selos de risco e Aplicar todas](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-proposals-pt.png)

## 4. Referência Completa da CLI

Sintaxe: `hermes -p <perfil> evolution <comando> [--lang pt|en] [--format md|json]`

| Comando | Opções e comportamento |
|---|---|
| *(nenhum)*, `menu` | Menu interativo de 15 telas no seu terminal (`status` quando não interativo ou no shell do agente). |
| `status [--no-learn]` | Itens de atenção, Índice de Evolução em 5 partes, custo `p50`/`p95` dos ganchos, saúde e perfis. |
| `report [--days N]` | Resumo de `1–90` dias (padrão `7`) comparado aos `N` dias anteriores. |
| `learn [--notify-only]` | Roda uma rodada imediata de aprendizado (orçamento de `120 s` para backfill). |
| `lessons list [--status S]` | Lista lições (`active`, `candidate`, `quarantined`, `retired`) com `basis` (`failures_per_call` / `failures_per_day`). |
| `lessons review` | Revisa lições pendentes passo a passo no terminal (`[a]provar`, `[r]ecusar`, `[p]ular`, `[s]air`). |
| `lessons approve <id> \| retire <id>` | Ativa lição pendente ou aposenta lição ativa (exclusivo do terminal do operador). |
| `lessons add "<texto>" [--tool T] [--activate]` | Adiciona lição própria de `12–240` caracteres (`quarantined`, salvo com `--activate`). |
| `lessons export --out F` / `import --from P\|F [--dry-run] [--activate]` | Exporta lições comprovadas ou importa de outro perfil/arquivo. |
| `proposals list [--status S]` | Lista propostas (`open`, `approved`, `rejected`, `done`), maior risco primeiro. |
| `proposals approve <id> \| reject <id> [--note N]` | Executa comando reversível do Hermes (ou exibe comando manual) / dispensa por 30 dias. |
| `decisions list \| undo <id>` | Mostra trilha de auditoria e desfaz a decisão `<id>`. |
| `fleet [show \| check]` | Todos os perfis, memória do gateway vs. cache, deriva pós-atualização e avisos (`check` atualiza na hora). |
| `fleet auto [status \| on \| off] [--profiles a,b] [--owner suggested]` | Ativa Modo Auto nos perfis via `hermes config set`, guardando valores anteriores para `off`. |
| `fleet report [--hours N]` / `fleet schedule [--hour H] [--deliver C]` | Resumo de 24h entre perfis e tarefa cron diária `--no-agent`. |
| `environment [show \| scan \| catalog]` | Varredura de plugins/skills, análise AST de 51 hooks por desfecho e estado do catálogo. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Checagens de saúde, `doctor --fix` com backup, `pm gc` seguro e reparo/desfazer da unidade do gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Roda `plugins update` por perfil e alinha pinos `--ref` ao commit do perfil atual. |
| `system [check \| plan \| upgrade \| repair \| report] [--full] [--exclude pkg]` | Saúde `apt`, simulação, atualização isolada via systemd como root e reparo de `dpkg` em Debian/Ubuntu. |
| `owner [list \| add <id> \| remove <id> \| add-platform <p> \| remove-platform <p>]` | Inspeciona remetentes por canal e imprime comandos `hermes config set`. |
| `skills` · `experiments` · `usage` · `schedule-digest [--deliver C]` | Rotação do curador, vereditos antes/depois (`confounded`), uso/custo estimado e cron semanal escalonado. |

## 5. Referência de Configurações

Definidas no `config.yaml` em `plugins.entries.hermes-atlas-evolution.settings` ou em **Evolution → Configurações**:

![Aba Configurações na v0.14.3 mostrando Modo, fleet_managed e overlay_pins](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-settings-pt.png)

| Chave | Tipo e Padrão | Regra de Confiança e Efeito |
|---|---|---|
| `mode` | `"assist"` (`auto`, `assist`, `manual`) | Apenas `manual` vale no `settings.json`; `assist`/`auto` exigem `config.yaml`. |
| `lessons` | `"auto"` (`auto`, `suggest`, `off`) | `auto` ativa padrões fixos após 2 falhas nos seus turnos; `suggest` pede aprovação; `off` só mede. |
| `language` | `"auto"` (`auto`, `en`, `pt`) | Segue `HERMES_LANGUAGE` / `display.language` / locale do perfil quando `auto`. |
| `fleet_managed` | `true` (`bool`) | Em `false`, o perfil principal nunca instala nem limpa sobras neste perfil (`settings.json` só desliga). |
| `overlay_pins` | `[]` (`list[str]`, máx `8`) | Só no `config.yaml`. `"<builder.py>\|<guia.md>"` monitorado por SHA-256 após atualizar o Hermes. |
| `owner_sender_ids` | `[]` (`list[str]`) | Só no `config.yaml`. IDs de remetente tratados como você nos canais de chat. |
| `owner_platforms` | `[]` (`list[str]`) | Só no `config.yaml`. Plataformas privadas onde toda conversa é sua (ex.: `telegram` privado). |
| `reflector` | `true` (`bool`) | Liga rascunhos via `ctx.llm` (`evolution_reflector`). Ligar entra em vigor ao reiniciar. |
| `reflector_daily_limit` | `6` (`1–50`) | Acima de `6` vale somente no `config.yaml`. |
| `autopilot_minutes` | `60` (`0` ou `15–1440`) | Intervalo das rodadas automáticas (`0` = somente `evolution learn` manual). |
| `runtime_guard` | `true` (`bool`) | Só o `config.yaml` pode desligar. Barra comandos destrutivos contra gateway/Hermes/plugin. |
| `tool_hints` | `false` (`bool`) | Só o `config.yaml` pode ligar. Anexa dica em falhas (com cessão cooperativa a plugins posteriores). |
| `agent_tools` | `false` (`bool`) | Só o `config.yaml` pode ligar. Registra `hermes_atlas_evolution_lessons` para o agente. |
| `feedback_signals` | `true` (`bool`) | Conta correções, perguntas repetidas e elogios apenas como números. |
| `slow_turn_seconds` | `60` (`5–3600`) | Limite em segundos para contar um turno como lento. |
