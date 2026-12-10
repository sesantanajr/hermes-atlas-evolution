![Atlas Evolution — Automelhoria causal, observabilidade sub-milissegundo da frota e cuidado reversível zero-conflito para o Hermes Agent](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/banner.jpg)

# Atlas Evolution

**Automelhoria causal, observabilidade sub-milissegundo de toda a frota e cuidado reversível zero-conflito para o Hermes Agent (`0.23.1` – `1.0.0+`).**
Transforma falhas repetidas e recuperações no mesmo turno em lições curtas e comprovadas estatisticamente, mede se cada perfil está evoluindo de verdade (`0–100`), preserva caches de prompt e rotas multiplex entre perfis, detecta deriva pós-atualização e mantém o gateway e o servidor saudáveis — com **zero telemetria, zero dependências externas e desfazer em um comando**.

[English](README.md) · **Português (Brasil)** · [Español](README.es.md) · [Documentação](docs/pt-BR/README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) · [Mudanças](CHANGELOG.pt-BR.md)

[![Checks](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml/badge.svg)](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml)
[![Versão](https://img.shields.io/github/v/tag/sesantanajr/hermes-atlas-evolution?label=vers%C3%A3o&sort=semver&color=2ea44f)](CHANGELOG.pt-BR.md)
[![Hermes Agent 0.23.1 - 1.0.0+](https://img.shields.io/badge/Hermes%20Agent-0.23.1%20%E2%80%93%201.0.0%2B-6f42c1)](https://github.com/NousResearch/hermes-agent)
![Varredura do Hermes: safe](https://img.shields.io/badge/Hermes%20install%20scan-safe-2ea44f)
![Python 3.11 a 3.14](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.14-3776ab)
![Sem dependências](https://img.shields.io/badge/depend%C3%AAncias-apenas%20stdlib-555)
![Telemetria: zero](https://img.shields.io/badge/telemetria-zero-2ea44f)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)](LICENSE)

---

## Por que usar o Atlas Evolution

Uma instalação do Hermes de longa duração acumula silenciosamente atritos entre perfis: erros repetidos de ferramentas, plugins conflitantes ou inativos, skills não usadas ou duplicadas, entradas de memória repetidas ou contraditórias em todos os prompts, sobreposições (`overlays`) ou stashes obsoletos após atualizar o Hermes, pressão de memória no gateway e patches de segurança do sistema operacional não aplicados.

Mesmo no **Hermes Agent 1.0 ("The Olympus Release")**, a revisão em segundo plano e o curador de skills nativos operam como heurísticas por sessão — sem medição estatística entre turnos, sem rastreamento causal do comando que resolveu a falha, sem visão de deriva da frota multiperfil e sem arbitragem cooperativa de hooks.

O **Atlas Evolution (`0.14.3`)** preenche todas essas lacunas de dentro do Hermes sem guardar texto de conversa:

| Pilar | O que a `0.14.3` entrega na prática |
|---|---|
| **Caminho quente sub-milissegundo** | Orçamento de `8 ms` nos ganchos SQLite WAL, lotes otimistas sem savepoints com drenagem líder-seguidor, pré-aquecimento assíncrono do AST em segundo plano (zero trava fria no turno) e leitura única `mode=ro` no prompt e no `status`. |
| **Aprendizado causal e amigo do cache** | Registra recuperações erro→sucesso no mesmo turno (`recovery_daily`), ignora saída `1` benigna de `grep`/`rg`/`diff`/`cmp`, ordena lições determinísticamente por `lesson.id` protegendo `prompt_caching.cache_ttl: auto`, e mede cada lição desde a primeira exposição real (`%/chamada` ou `/dia`). |
| **Hermes 1.0 multiplex e linhagem** | Propaga a linhagem dono/terceiro no gateway multiplex de processo único, rotas `profile_routes` de `advanced-delegation`, retomadas `delegation.auto_resume` (fallback somente-leitura no `state.db`), rotinas continuadas na Inbox, mensagens multimodais e drenagem educada (`polite drain`) do `hermes update`. |
| **Ecossistema zero-conflito** | `with_lesson` nunca toca em respostas `{"success": true}` e cede `transform_tool_result` (`return None`) quando um plugin posterior transforma erros naquela ferramenta, entregando a dica no `pre_llm_call`. O scanner AST de 51 hooks elimina falsos alertas com `atlas-token-cache`, `atlas-rtk`, `security-guidance` e builds `+local`. |
| **Índice de Evolução (`0–100`)** | Nota diária por perfil combinando **Ferramentas sem erro**, **Turnos fluidos**, **Sem retrabalho**, **Impacto das lições** (incluindo redução provisória `>= 50%` em 3+ dias) e **Saúde do ambiente** — agora com barras visuais das 5 partes e ações priorizadas. |
| **Rigor em memória, skills e experimentos** | Limpa duplicatas idênticas entre `MEMORY.md` e `USER.md` (com backup), aponta contradições numéricas (`conflict`) sem apagar sozinho, valida restaurações com o scanner de ameaças do Hermes 1.0, estratifica skills sobre turnos com ferramentas e marca mudanças simultâneas (`>= 5`) como `confounded`. |
| **Frota, doctor offline e deriva** | Todos os perfis numa única tabela, `fleet auto on|off`, memória do gateway vs. `agent_cache`, pinos SHA-256 em `overlay_pins`, vínculo `.git` (`drift_plugin_provenance`), `hermes doctor` offline isolado diário, detecção de lock compatível com OverlayFS e atualização `apt` segura para Debian/Ubuntu. |

---

## Tour Visual (`v0.14.3`)

### Painel Web — Visão Geral e Composição das 5 Partes do Índice de Evolução
![Visão Geral do painel na v0.14.3 mostrando Índice de Evolução 99/100, barras das 5 partes, análise dos números e aprovação de rascunho em quarentena](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-overview-pt.png)

### Painel Web — Frota Multiperfil, Atualização Hermes 1.0 e Modo Auto Global
![Aba Frota do painel na v0.14.3 com 5 perfis na 0.14.3, verificação pós-atualização 0.23.6 para 1.0.0 e controle Modo Auto para todos](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-fleet-pt.png)

### Painel Web — Lições Medidas por Chamada/Dia e Filtro Instantâneo
![Aba Lições na v0.14.3 com selos limpos de ferramentas, reduções comprovadas por chamada, medição provisória em andamento e rascunho do refletor](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-lessons-pt.png)

### Menu Interativo de Terminal (15 Telas)
![Menu interativo de 15 telas no terminal na v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-menu-pt.png)

Mais telas Retina da `0.14.3`: [Propostas](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-proposals-pt.png) · [Ambiente e Varredura Zero-Conflito](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-environment-pt.png) · [Configurações e `overlay_pins`](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-settings-pt.png) · [Saúde](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-health-pt.png) · [Frota no Terminal](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-fleet-pt.png) · [Ambiente no Terminal](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-environment-pt.png)

---

## Começo Rápido

Requer **Hermes Agent `>= 0.23.1`** (totalmente otimizado até a **`1.0.0+`**) e `git`. O Hermes carrega plugins por perfil (`-p <perfil>`).

```bash
# 1. Um perfil — pelo catálogo oficial do Hermes (pino revisado)
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# Ou direto do GitHub
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
```

```bash
# 2. Todos os perfis de uma vez — usando apenas comandos oficiais do Hermes via install.sh
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --install-missing             # pelo GitHub
sh hermes-atlas-evolution/install.sh --all --install-missing --catalog   # pelo catálogo do Hermes
```

A instalação entra em vigor a quente num gateway em execução sem reiniciar. Dois minutos após carregar (ou na hora com `hermes -p default evolution learn`), a primeira rodada lê até **14 dias** do histórico local `state.db` em modo somente leitura para já começar com notas e lições reais.

```bash
# 3. Inspecione toda a frota e ative o cuidado automático reversível
hermes -p default evolution                # menu interativo de 15 telas
hermes -p default evolution fleet          # todos os perfis, memória do gateway e deriva
hermes -p default evolution fleet auto on  # Modo Auto em todos os perfis (fleet auto off restaura tudo)
```

Próximos passos: [Primeiros Passos](docs/pt-BR/getting-started.md) · [Atualizar para a 0.14.3](docs/pt-BR/upgrading.md#atualizar-para-a-0143)

---

## Arquitetura Causal, Coexistência Zero-Conflito e Modos

```mermaid
flowchart LR
    H["Hooks Hermes 0.23-1.0 e Histórico 14d"] --> S["Sinais WAL Otimistas e Recuperações Causais"]
    S --> L["14 Padrões Fixos e Refletor em Quarentena"]
    L --> D["Prompt Amigo do Cache e Cessão Cooperativa"]
    S --> M["Avaliação Poisson / Provisória e Índice 5 Partes (0-100)"]
    R["Doctor 1.0 Offline, Deriva e AST de 51 Hooks"] --> P["Propostas e Cuidado Reversível"]
    M --> P
```

### Matriz de Coexistência Zero-Conflito

| Subsistema / Plugin Irmão | Como a `0.14.3` Convive Sem Conflito |
|---|---|
| **`atlas-token-cache` / `security-guidance` / `atlas-jev-research`** | Análise AST por desfecho (`ok` vs `error`) e `BoolOp` comprova conjuntos disjuntos; builds `+local` nunca recebem proposta de sobrescrita pelo catálogo. |
| **`atlas-rtk` / `rtk-rewrite`** | Hash do comando em `pre_tool_call` detecta reescritas (`rewritten_command`) e suprime falsas lições de `missing_dependency` para binários reescritores. |
| **`advanced-delegation` (`profile_routes` e `auto_resume`)** | Linhagem compartilhada no processo + fallback somente leitura no `state.db` preservam a confiança do dono entre perfis trabalhadores sem vazar para terceiros. |
| **`prompt_caching` (`cache_ttl: auto`)** | O manual e as lições do dono ordenam por `lesson.id` após a seleção top-K, mantendo o prefixo do prompt idêntico quando contadores empatam. |
| **Plugins posteriores em `transform_tool_result`** | Pré-aquecimento AST em background detecta transformações posteriores de erro e cede o slot (`return None`), entregando a dica no `pre_llm_call`. |
| **`hermes update` e drenagem educada** | O piloto automático detecta `gateway_state: "draining"` e marcadores `.updating`, adiando a rodada até a atualização terminar. |

### Modos de Autonomia

| Modo | Faz sozinho | Espera a sua decisão |
|---|---|---|
| **Assistido** *(padrão)* | Remove entradas repetidas palavra por palavra entre `MEMORY.md` e `USER.md` (guardando cópia antes). | Todo o resto. |
| **Auto** *(você liga)* | Também aposenta lições ineficazes/obsoletas, oferece lições comprovadas entre perfis (como candidatas), trava skills reescritas `>= 3` vezes pelo curador, move pastas `.install-*` quebradas para a lixeira (30 dias), repara o Python do serviço do gateway quando morto, roda `hermes pm gc` semanal (`>= 300 MB` livres) e instala o plugin pelo catálogo em perfis ativos que nunca o tiveram. | Desligar/remover/atualizar plugins, arquivar skills, resolver conflitos numéricos de memória, alterar configurações do Hermes ou atualizar o sistema operacional. |
| **Manual** | Nada — apenas mede e propõe. | Tudo. |

Toda mudança aprovada ou automática confere o disco novamente antes de agir e grava desfazer em um comando (`hermes -p <perfil> evolution decisions undo <id>`). Defina `fleet_managed: false` em qualquer perfil que o perfil principal não deva gerenciar.

---

## Comandos Principais e Configurações

Use `hermes -p <perfil> evolution <comando>` (`--lang pt|en` em todos; `--format md|json` em todos, exceto `menu`).

| Comando | O que faz |
|---|---|
| *(nenhum)*, `menu` | Menu interativo de 15 telas no seu terminal (num pipe ou shell do agente imprime `status`). |
| `status` | Itens de atenção, Índice de Evolução (`0–100`) em 5 partes e causas de variação, latência `p50`/`p95` dos ganchos e saúde. |
| `fleet [show \| check \| auto \| report \| schedule]` | Todos os perfis numa tabela, Modo Auto global, relatório de 24h e agendamento diário sem tokens. |
| `report [--days N]` | Resumo de N dias (padrão `7`) contra o período anterior: falhas, skills estratificadas, lições e custo das revisões. |
| `learn` | Executa uma rodada de aprendizado agora. |
| `lessons list \| review \| approve \| retire \| add \| export \| import` | Lista (`%/chamada` ou `/dia`), revisa, cria ou compartilha lições entre perfis. |
| `proposals list \| approve <id> \| reject <id>` | Fila de propostas (com detecção de confundimento); aplica via comando oficial do Hermes com desfazer. |
| `decisions list \| undo <id>` | Histórico completo de decisões e ações automáticas, com desfazer em um passo. |
| `environment [show \| scan \| catalog]` | Auditoria de plugins e skills da frota, análise AST de 51 hooks, proteção `+local` e doctor offline. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Saúde do Hermes, reparo com backup prévio, limpeza de ferramentas e reparo do serviço do gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Roda `plugins update` nos perfis escolhidos (alinhando cópias fixadas com `--ref` ao commit atual). |
| `system [check \| plan \| upgrade \| repair \| report]` | Planejamento, atualização isolada e reparo `apt`/`dpkg` em Debian/Ubuntu (iniciados por você como root). |
| `owner`, `skills`, `experiments`, `usage`, `schedule-digest` | Seus IDs nos chats, skills instáveis, vereditos antes/depois, uso/custo estimado e cron semanal escalonado. |

Principais opções em `plugins.entries.hermes-atlas-evolution.settings` no `config.yaml` (ou em **Evolution → Configurações**):
- `mode` (`assist` | `auto` | `manual`), `lessons` (`auto` | `suggest` | `off`), `language` (`auto` | `en` | `pt`)
- `fleet_managed` (`true`), `overlay_pins` (`["/caminho/build_overlay.py|docs/reconstruir.md"]`)
- `reflector` (`true`), `reflector_daily_limit` (`6`), `autopilot_minutes` (`60`), `runtime_guard` (`true`)
- `owner_sender_ids` (`[]`), `owner_platforms` (`[]`), `tool_hints` (`false`), `agent_tools` (`false`), `slow_turn_seconds` (`60`)

Opções que ampliam confiança ou ação (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_*`, `reflector_daily_limit > 6`, `overlay_pins`) valem **exclusivamente** no `config.yaml`, nunca em `<perfil>/evolution/settings.json`.

---

## Transparência (Regra 13 do Catálogo Hermes)

Conferido com o código da `0.14.3` ([modelo completo de ameaças em SECURITY.md](SECURITY.md)):

- **Rede:** Nenhum socket ou acesso próprio à rede, zero telemetria e zero auto-atualização. A rede só é usada por ferramentas externas quando acionadas: (1) `plugins install` / `plugins update` do Hermes (`evolution update`, `install.sh` ou instalação por nome do catálogo no Modo Auto), (2) `ctx.llm` do Hermes no refletor (`<= 6`/dia trechos de erro redigidos de `<= 300` caracteres, sempre em quarentena) e (3) `care doctor` ou `system plan|upgrade|repair` (`apt-get`) iniciados por você.
- **Leituras fora de `<perfil>/evolution/`:** Somente leitura, com limite de tamanho e sem bloqueio nos perfis da mesma raiz Hermes: `config.yaml` (com fallback stdlib `yaml_lite`; chaves nunca são salvas ou logadas), `state.db` (URI `?mode=ro`, Regra HX015 do Hermes), `logs/agent.log` e `logs/update_receipts/`, `memories/MEMORY.md` e `USER.md`, `skills/` e `.hub/lock.json`, `cron/jobs.json`, metadados de `plugins/` e até `4 MB` de `.py` analisados via `ast` (nunca importados), `cache/plugin-catalog.json`, `tools/facts.json`, estado/pid/batimento do gateway, scripts em `overlay_pins` (lidos, nunca executados) e `/proc` (incluindo `/proc/<pid>/fd`), `systemctl`, `loginctl`, `apt`/`dpkg` e `/etc/os-release` no Linux. **Nunca toca em `.env`, `*.env` ou `auth.json`.**
- **Gravações fora de `<perfil>/evolution/`:** Remoção de duplicata idêntica em `memories/MEMORY.md` (com backup em `memory-backups/` e varredura de ameaças do Hermes ao restaurar); pastas `plugins/.install-*` quebradas movidas para `evolution/trash/`; reparo de `ExecStart` da unidade systemd do gateway (com cópia `.bak` ao lado); `hermes config set` e scripts de resumo em `<perfil>/scripts/` a seu pedido; e, somente no `system upgrade|repair` rodado como root, `/var/lib/hermes-atlas-evolution/system/` (`0700`, últimas 5 execuções, incluindo tar `0600` de `/etc` com credenciais da máquina).
- **Comandos executados:** `hermes -p <perfil> …` por lista de argumentos sem shell e sem `HERMES_YOLO*` / `HERMES_ACP_AUTO_APPROVE`, `systemctl` no reparo do gateway, `git --no-optional-locks` somente leitura no checkout do Hermes, consultas `apt`/`dpkg` somente leitura e `apt-get` via `systemd-run` como root.
- **O que o agente vê:** Até 8 lições ativas (`<= 1.200` caracteres, ordenadas por `lesson.id`) no prompt de sistema; até 5 lições do dono em DMs (`<= 900` caracteres) na primeira mensagem do dono; dicas opcionais em falhas (`tool_hints`, com cessão cooperativa a plugins posteriores); recusas fixas da Proteção do Hermes (incluindo substituições aninhadas, kills/remoções em interpretadores inline e subcomandos mutáveis `hermes evolution`); e `hermes_atlas_evolution_lessons` quando `agent_tools` está ligado.
- **Segundo plano e dados guardados:** Thread de relógio (10 min), pré-aquecimento assíncrono de transformações e rodada de aprendizado com baixa prioridade de CPU (`autopilot_minutes`, padrão 60, adiada durante `hermes update`), snapshot horário de overlays no gateway e processo diário de 120s do `hermes doctor` offline (checagens de máquina rodam uma vez no perfil principal; pausado abaixo de 600 MB livres). Guarda apenas contadores, assinaturas filtradas, recuperações causais por programa (`recovery_daily`), hashes de sessão, lições, propostas, decisões, trechos redigidos do refletor (14d) e lixeira (30d) em `<perfil>/evolution/` e `<raiz>/evolution/` (`0700`/`0600`).

---

## Compatibilidade e Documentação

- **Hermes Agent:** `>= 0.23.1` até **`1.0.0+`** ("The Olympus Release" — gateway multiplex de processo único com 11+ perfis, `advanced-delegation` `profile_routes` e `auto_resume`, compatível com `plugins.isolation: host`, varredura `plugin-guard-v16` `safe`).
- **Python e Sistemas:** Python `3.11–3.14`, 100% biblioteca padrão (incluindo `yaml_lite` avulso). Testado no CI em Linux (`3.11–3.14`), macOS (`3.13`) e Windows (`3.13`).
- **Idiomas:** CLI, menu interativo e painel web em **Português (Brasil)** e **Inglês** (`install.sh` e a skill `evolution-review` também suportam **Espanhol**); documentação completa e Wiki em **Português (Brasil)**, **Inglês** e **Espanhol**.

| Idioma | README | Documentação | Mudanças | Wiki |
|---|---|---|---|---|
| **Português (Brasil)** | [README.pt-BR.md](README.pt-BR.md) | [docs/pt-BR/](docs/pt-BR/README.md) | [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md) | [Wiki (PT-BR)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) |
| **English** | [README.md](README.md) | [docs/en-US/](docs/en-US/README.md) | [CHANGELOG.md](CHANGELOG.md) | [Wiki (EN)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Getting-Started) |
| **Español** | [README.es.md](README.es.md) | [docs/es/](docs/es/README.md) | [CHANGELOG.es.md](CHANGELOG.es.md) | [Wiki (ES)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) |

## Contribuição, Segurança e Licença

- **Contribuir:** Veja [CONTRIBUTING.md](CONTRIBUTING.md). Os 880+ testes ficam no ramo `tests` e as capturas Retina no ramo `assets`, mantendo o clone em cada perfil leve e rápido.
- **Segurança:** Relate vulnerabilidades de forma privada conforme o [SECURITY.md](SECURITY.md).
- **Licença e Autor:** [MIT](LICENSE) · Criado por **Sérgio Sant'Ana Júnior** ([LinkedIn](https://www.linkedin.com/in/sergiosantanacloud/)).
