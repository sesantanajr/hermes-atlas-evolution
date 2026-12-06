# Ciclo de Evolução e Referência

[English](../en-US/evolution-loop.md) · **Português (Brasil)** · [Español](../es/evolution-loop.md) · [Início da Documentação](README.md)

Como o Atlas Evolution observa o Hermes, transforma falhas recorrentes em lições medidas, calcula o **Índice de Evolução (`0–100`)** e organiza cada comando e opção.

## 1. Arquitetura de Ponta a Ponta

```mermaid
flowchart LR
    A["Hooks do Hermes + Histórico 14d"] --> B["Assinaturas de Falha e Contadores Diários"]
    B --> C["14 Padrões Fixos"]
    B -.-> D["Refletor (<= 6/dia, Redigido)"]
    C --> E["Manual de Lições (Ativas / Candidatas)"]
    D -.->|"Quarentena"| E
    E --> F["Prompt de Sistema e Dicas Cooperativas"]
    B --> G["Medição Estatística e Índice de Evolução"]
    H["Doctor Offline, Deriva e Análise AST"] --> I["Propostas e Cuidado Auto Reversível"]
    G --> I
```

1. **Sinais sem conteúdo privado (`signals.py`, `experience.py`):** Chamadas que falham são reduzidas em memória a `(ferramenta, classe_de_falha, detalhe_curto_filtrado)` em 22 classes. Nenhum texto de conversa, prompt ou argumento bruto vai para o banco.
2. **Derivação de lições (`lessons.py`):** Quando uma assinatura se repete `>= 3` vezes em `>= 2` sessões ou dias (`MIN_OCCURRENCES = 3`), um padrão fixo gera uma frase curta (`active` em `lessons: auto` após 2 ocorrências em turnos seus; `candidate` em `suggest`). Recusas de aprovação (`approval_refused`) nunca viram lição.
3. **Refletor (`reflector.py`):** Em falhas suas sem padrão fixo, a tarefa auxiliar `evolution_reflector` do Hermes rascunha uma lição validada por esquema JSON a partir de um único trecho redigido de `<= 300` caracteres (`<= 6`/dia no padrão, `<= 3`/rodada). Rascunhos do refletor e do agente **ficam sempre em quarentena** até sua aprovação.
4. **Medição estatística (`lessons.py`):** Medida desde o instante exato em que o agente lê a lição pela primeira vez (`lesson_measure.first_shown`):
   - **Eficaz (`ajuda`):** A linha de base prevê `>= 3,0` falhas após exposição e as falhas caem com Poisson unilateral `p < 0,10`.
   - **Peso provisório (`0.14.2`):** Lições ativas lidas há `>= 3` dias que cortaram a taxa de falha em `>= 50%` somam peso `0,5` no Índice de Evolução enquanto acumulam amostra completa.
   - **Ineficaz (`aposentada` em `auto`):** A taxa de falha continua igual ou maior após `>= 30` chamadas, ou a ferramenta fica 30 dias sem uso.

![Aba Lições na v0.14.2 com filtro instantâneo e reduções medidas de falhas](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-lessons-pt.png)

## 2. O Índice de Evolução (`0–100`)

Calculado por perfil e por dia (`evolution_index.py`) quando ao menos 2 subnotas atingem amostra mínima nos últimos 7 dias:

| Componente | Peso Padrão | O que mede | Amostra mínima (7d) |
|---|---:|---|---|
| `tools` | `30%` | Proporção de chamadas de ferramentas sem falha (`tool_daily`). | `40` chamadas |
| `turns` | `25%` | Turnos interativos concluídos e sem lentidão (`turn_daily`). | `20` turnos |
| `feedback` | `15%` | Correções e perguntas repetidas vs. sinais positivos seus. | `20` turnos seus |
| `lessons` | `15%` | Lições comprovadas (`1,0`) + provisórias de 3 dias (`0,5`) vs. avaliadas. | `1` lição avaliada/provisória |
| `health` | `15%` | Gateway, integridade WAL do SQLite, sessões órfãs, contexto e plugins. | Leitura ativa de saúde |

Quando a nota varia, `insights.py` aponta qual parte puxou a mudança (`ferramentas 92 → 62 · terminal +147 erros`), alerta picos no próprio dia e ordena até **3 ações prioritárias**.

## 3. Modos e Ações Automáticas

| Ação | Manual | Assistido *(padrão)* | Auto *(você liga)* | Como desfazer |
|---|---|---|---|---|
| Medir, pontuar, ler deriva e propor | Sim | Sim | Sim | — |
| Remover linha repetida idêntica entre `MEMORY.md` e `USER.md` | Proposta | **Automático** | **Automático** | Restaura cópia de `memory-backups/` |
| Aposentar lições derivadas ineficazes / sem uso | Proposta | Proposta | **Automático** | `evolution lessons approve <id>` |
| Oferecer lições comprovadas aos outros perfis | Exportar manual | Exportar manual | **Automático** *(chega esperando)* | `evolution lessons retire <id>` |
| Travar skill reescrita `>= 3` vezes em 7d pelo curador | Proposta | Proposta | **Automático** *(<= 3/rodada)* | `hermes -p <perfil> curator unlock <skill>` |
| Mover pasta quebrada `plugins/.install-*` para lixeira (30d) | Proposta | Proposta | **Automático** | `evolution decisions undo <id>` |
| Reparar Python removido do serviço systemd de usuário | `care fix-gateway` | `care fix-gateway` | **Automático** *(<= 1/dia, parado)* | `evolution care undo-gateway` |
| Instalar plugin pelo catálogo em perfil ativo sem ele | `update --install-missing` | Proposta | **Automático** *(líder de catálogo)* | `evolution decisions undo <id>` |
| Liberar versões antigas de ferramentas (`pm gc`, `>= 300 MB`) | `care gc` | Proposta | **Automático** *(<= 1/sem, livre)* | O Hermes baixa novamente se precisar |
| Desligar/remover/atualizar plugins, arquivar skills, `apt` | **Só você** | **Só você** | **Só você** | Indicado em cada proposta |

![Aba Propostas na v0.14.2 com filtro instantâneo, risco e Aplicar mudanças](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-proposals-pt.png)

## 4. Referência Completa de Comandos

Sintaxe: `hermes -p <perfil> evolution <comando> [--lang pt|en] [--format md|json]`

| Comando | Opções e comportamento |
|---|---|
| *(nenhum)*, `menu` | Menu interativo de 15 telas no seu terminal (num pipe ou shell do agente imprime `status`). |
| `status [--no-learn]` | O que pede atenção, Índice de evolução e causas, latência `p50`/`p95` dos ganchos, saúde e perfis. |
| `report [--days N]` | Resumo de `1–90` dias (padrão `7`) comparado ao período anterior. |
| `learn [--notify-only]` | Roda uma passada de aprendizado agora (`120 s` para histórico). |
| `lessons list [--status S]` | Lista lições (`active`, `candidate`, `quarantined`, `retired`). Omite textos escritos em shells do agente. |
| `lessons review` | Revisa lições pendentes uma a uma no terminal (`[a]provar`, `[r]ejeitar`, `[p]ular`, `[q]sair`). |
| `lessons approve <id> \| retire <id>` | Ativa uma lição pendente ou aposenta uma ativa (apenas no seu terminal). |
| `lessons add "<texto>" [--tool T] [--activate]` | Cria uma lição de `12–240` caracteres (`quarantined` salvo com `--activate`). |
| `lessons export --out F` / `import --from P\|F [--dry-run] [--activate]` | Exporta lições comprovadas ou importa de outro perfil/arquivo. |
| `proposals list [--status S]` | Lista propostas (`open`, `approved`, `rejected`, `done`), maior risco primeiro. |
| `proposals approve <id> \| reject <id> [--note N]` | Aplica mudança reversível com comando do Hermes (ou exibe comando manual) / dispensa por 30 dias. |
| `decisions list \| undo <id>` | Histórico auditável de decisões suas e do Modo Auto, e desfaz a ação `<id>`. |
| `fleet [show \| check]` | Todos os perfis, memória do gateway vs. cache, deriva pós-atualização e avisos (`check` relê na hora). |
| `fleet auto [status \| on \| off] [--profiles a,b] [--owner suggested]` | Liga Modo Auto nos perfis via `hermes config set`, guardando o estado anterior para `off`. |
| `fleet report [--hours N]` / `fleet schedule [--hour H] [--deliver C]` | Relatório multiperfil de 24h e agendamento diário `--no-agent` no Hermes. |
| `environment [show \| scan \| catalog]` | Auditoria de plugins/skills, detecção AST zero-conflito por desfecho e status do catálogo. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Saúde do Hermes, `doctor --fix` com backup prévio, `pm gc` seguro e reparo/desfazer do gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Roda `plugins update` por perfil; alinha cópias fixadas com `--ref` ao commit do perfil atual. |
| `system [check \| plan \| upgrade \| repair \| report] [--full] [--exclude pkg]` | Checagem, simulação, atualização isolada via systemd e reparo `dpkg` em Debian/Ubuntu. |
| `owner [list \| add <id> \| remove <id> \| add-platform <p> \| remove-platform <p>]` | Lista remetentes por canal e imprime os comandos `hermes config set`. |
| `skills` · `experiments` · `usage` · `schedule-digest [--deliver C]` | Skills instáveis, vereditos antes/depois, uso/custo estimado e cron semanal de segunda-feira (minutos escalonados `01–55` nos perfis nomeados na `0.14.2`). |

## 5. Referência de Configurações

Em `config.yaml` sob `plugins.entries.hermes-atlas-evolution.settings` ou em **Evolution → Configurações**:

![Aba Configurações na v0.14.2 com Modo, fleet_managed e overlay_pins](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-settings-pt.png)

| Chave | Tipo e Padrão | Regra de Confiança e Efeito |
|---|---|---|
| `mode` | `"assist"` (`auto`, `assist`, `manual`) | No `settings.json` só vale `manual`; `assist`/`auto` exigem `config.yaml`. |
| `lessons` | `"auto"` (`auto`, `suggest`, `off`) | `auto` ativa padrões fixos após 2 falhas suas; `suggest` pede aprovação; `off` só mede. |
| `language` | `"auto"` (`auto`, `en`, `pt`) | Segue `HERMES_LANGUAGE` / `display.language` / locale quando `auto`. |
| `fleet_managed` | `true` (`bool`) | `false` impede o perfil líder de instalar ou mover itens à lixeira aqui (`settings.json` só desliga). |
| `overlay_pins` | `[]` (`list[str]`, máx. `8`) | Só `config.yaml`. `"<builder.py>\|<guia.md>"` vigiado para deriva SHA-256 após atualizar o Hermes. |
| `owner_sender_ids` | `[]` (`list[str]`) | Só `config.yaml`. Seus IDs de remetente nos canais de chat. |
| `owner_platforms` | `[]` (`list[str]`) | Só `config.yaml`. Canais privados onde todo chat conta como seu (ex.: bot privado `telegram`). |
| `reflector` | `true` (`bool`) | Ativa rascunhos por IA via `ctx.llm` (`evolution_reflector`). Ligar vale após reiniciar. |
| `reflector_daily_limit` | `6` (`1–50`) | Acima de `6` só vale pelo `config.yaml`. |
| `autopilot_minutes` | `60` (`0` ou `15–1440`) | Intervalo da rodada em segundo plano (`0` = apenas manual). |
| `runtime_guard` | `true` (`bool`) | Só `config.yaml` pode desligar. Barra comandos destrutivos do agente no terminal. |
| `tool_hints` | `false` (`bool`) | Só `config.yaml` pode ligar. Anexa dica em falhas de ferramenta (com cessão cooperativa). |
| `agent_tools` | `false` (`bool`) | Só `config.yaml` pode ligar. Libera a ferramenta `hermes_atlas_evolution_lessons` ao agente. |
| `feedback_signals` | `true` (`bool`) | Conta correções, perguntas repetidas e agradecimentos apenas como números. |
| `slow_turn_seconds` | `60` (`5–3600`) | Segundos a partir dos quais um turno conta como lento. |
