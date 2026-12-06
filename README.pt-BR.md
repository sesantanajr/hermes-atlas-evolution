![Atlas Evolution — Automelhoria, observabilidade da frota e cuidado reversível para o Hermes Agent](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/banner.jpg)

# Atlas Evolution

**Automelhoria zero-conflito, observabilidade de toda a frota e cuidado reversível para o Hermes Agent.**
Transforma falhas repetidas de ferramentas em lições curtas e medidas, acompanha se cada perfil está evoluindo (`0–100`), detecta deriva pós-atualização e mantém o gateway e o servidor saudáveis — sem telemetria, sem dependências externas e com desfazer passo a passo.

[English](README.md) · **Português (Brasil)** · [Español](README.es.md) · [Documentação](docs/pt-BR/README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) · [Mudanças](CHANGELOG.pt-BR.md)

[![Checks](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml/badge.svg)](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml)
[![Versão](https://img.shields.io/github/v/tag/sesantanajr/hermes-atlas-evolution?label=vers%C3%A3o&sort=semver&color=2ea44f)](CHANGELOG.pt-BR.md)
[![Hermes Agent >= 0.23.1](https://img.shields.io/badge/Hermes%20Agent-%E2%89%A5%200.23.1-6f42c1)](https://github.com/NousResearch/hermes-agent)
![Varredura do Hermes: safe](https://img.shields.io/badge/Hermes%20install%20scan-safe-2ea44f)
![Python 3.11 a 3.14](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.14-3776ab)
![Sem dependências](https://img.shields.io/badge/depend%C3%AAncias-apenas%20stdlib-555)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)](LICENSE)

---

## Por que usar o Atlas Evolution

Um Hermes que roda por semanas acumula atritos silenciosos nos perfis: o agente repete o mesmo erro de ferramenta, plugins brigam pelo mesmo hook ou ficam instalados sem carregar, skills acumulam sem uso, a memória repete textos em todo prompt, sobreposições (`overlays`) e stashes envelhecem após atualizar o Hermes, o gateway estoura o orçamento de memória e o servidor acumula correções de segurança.

O **Atlas Evolution** (`hermes-atlas-evolution`) observa todos os perfis de dentro do Hermes sem guardar texto de conversa, explica o que mudou e o que fazer primeiro, convive sem conflitos com qualquer outro plugin e executa apenas ações seguras e reversíveis sob o seu controle.

| Capacidade | O que entrega na prática |
|---|---|
| **Frota inteira numa visão só** | `hermes -p default evolution fleet` e a aba **Frota** reúnem versão, modo, última rodada, lições, falhas, turnos lentos, memória do gateway vs. cache, deriva pós-atualização e avisos dos logs. |
| **Lições medidas de verdade** | Erros recorrentes (`>= 3` vezes em `>= 2` sessões ou dias) viram lições de uma frase, medidas desde a primeira leitura (`p < 0,10` ou corte provisório >= 50% em 3+ dias) e aposentadas se não ajudarem. |
| **Coexistência zero-conflito** | `with_lesson` nunca toca em resultados `{"success": true}`; se um plugin carregado depois também transforma falhas naquela ferramenta, cede o `transform_tool_result` (`return None`) e entrega a dica no `pre_llm_call`. |
| **Índice de evolução (0–100)** | Nota diária por perfil combinando ferramentas, turnos, feedback, lições eficazes e saúde do Hermes — com tendência de 7 dias e até 3 ações priorizadas por impacto. |
| **Deriva pós-atualização** | Lê recibos de atualização do Hermes, pinos SHA-256 em `overlay_pins`, stashes pendentes, plugins desativados e perda de vínculo `.git` (`drift_plugin_provenance`). |
| **Doctor diário sem rede** | Roda os checks do próprio `hermes doctor` offline uma vez por dia em cada perfil em uso, repara o Python do serviço do gateway quando seguro e nunca toca em `.env` ou `auth.json`. |
| **Proteção do Hermes** | Barra comandos do agente que reiniciariam/matariam o gateway, apagariam o Python/Hermes ou alterariam este plugin. |
| **Servidor em dia** | Planejamento, atualização isolada via `systemd-run` com cópia de `/etc` e reparo de `dpkg` em Debian/Ubuntu (iniciados por você como root). |

---

## Tour Visual (`v0.14.2`)

### Painel Web — Visão Geral e Índice de Evolução
![Visão Geral do painel na v0.14.2 mostrando Índice de Evolução 98/100, lições ativas, aprovação de rascunho do refletor e comandos de compartilhamento](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-overview-pt.png)

### Painel Web — Frota Multiperfil, Memória do Gateway e Pós-Atualização
![Aba Frota do painel na v0.14.2 com 5 perfis, orçamento de memória do gateway, deriva pós-atualização, avisos nos logs e botão Modo Auto para todos](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-fleet-pt.png)

### Painel Web — Lições Medidas e Filtro Instantâneo (`0.14.2`)
![Aba Lições na v0.14.2 com busca instantânea, lições de padrão fixo com redução medida de falhas e rascunho do refletor](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-lessons-pt.png)

### Menu Interativo de Terminal (15 Telas) e Frota na CLI
![Menu interativo de 15 telas no terminal na v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-menu-pt.png)

Mais telas da `0.14.2`: [Propostas](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-proposals-pt.png) · [Ambiente e Varredura Zero-Conflito](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-environment-pt.png) · [Configurações e `overlay_pins`](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-settings-pt.png) · [Saúde](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-health-pt.png) · [Frota no Terminal](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-fleet-pt.png)

---

## Começo Rápido

Requer **Hermes Agent 0.23.1+** e `git`. O Hermes carrega plugins por perfil (`-p <perfil>`).

```bash
# 1. Um perfil — pelo catálogo de plugins do Hermes (versão revisada)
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

A instalação entra em vigor num gateway em execução sem precisar reiniciar. Na primeira rodada (2 minutos após carregar, ou na hora com `hermes -p default evolution learn`), o plugin lê até 14 dias do histórico local para já começar com métricas e lições.

```bash
# 3. Veja toda a frota e ative o cuidado automático reversível
hermes -p default evolution                # menu interativo de 15 telas
hermes -p default evolution fleet          # todos os perfis, memória do gateway e deriva
hermes -p default evolution fleet auto on  # Modo Auto em todos os perfis (fleet auto off restaura tudo)
```

Próximos passos: [Primeiros passos](docs/pt-BR/getting-started.md) · [Atualizar para a 0.14.2](docs/pt-BR/upgrading.md#atualizar-para-a-0142)

---

## Como Funciona e Modos

```mermaid
flowchart LR
    H["Hooks do Hermes e Histórico 14d"] --> S["Sinais Sem Texto Privado (SQLite WAL)"]
    S --> L["Padrões Fixos e Refletor em Quarentena"]
    L --> D["Entrega Zero-Conflito (Prompt / Cessão Cooperativa)"]
    S --> M["Medição Real e Índice de Evolução (0-100)"]
    R["Doctor Offline, Deriva e Frota"] --> P["Propostas e Cuidado Reversível"]
    M --> P
```

| Modo | Faz sozinho | Espera a sua decisão |
|---|---|---|
| **Assistido** *(padrão)* | Remove entradas repetidas palavra por palavra entre `MEMORY.md` e `USER.md` (guardando cópia antes). | Todo o resto. |
| **Auto** *(você liga)* | Também aposenta lições ineficazes/obsoletas, oferece lições comprovadas entre perfis, trava skills reescritas >= 3 vezes pelo curador, move pastas `.install-*` quebradas para a lixeira (30 dias), repara o Python do serviço do gateway quando morto, roda `hermes pm gc` semanal (>= 300 MB livres) e instala o plugin pelo catálogo em perfis ativos que nunca o tiveram. | Desligar/remover/atualizar plugins, arquivar skills, mudar configurações do Hermes ou atualizar o sistema operacional. |
| **Manual** | Nada — apenas mede e propõe. | Tudo. |

Toda mudança aprovada ou automática confere o disco novamente na hora de agir e fica registrada em `decisions` com comando de desfazer (`hermes -p <perfil> evolution decisions undo <id>`). Desligue `fleet_managed: false` em qualquer perfil que o perfil líder não deva gerenciar.

---

## Comandos Principais e Configurações

Use `hermes -p <perfil> evolution <comando>` (`--lang pt|en` em todos; `--format md|json` em todos, exceto `menu`).

| Comando | O que faz |
|---|---|
| *(nenhum)*, `menu` | Menu interativo de 15 telas no seu terminal (num pipe ou shell do agente, imprime `status`). |
| `status` | Itens de atenção, Índice de evolução (`0–100`) e causas de variação, latência `p50`/`p95` dos ganchos e saúde. |
| `fleet [show \| check \| auto \| report \| schedule]` | Todos os perfis numa tabela, Modo Auto global, relatório de 24h e agendamento diário sem tokens. |
| `report [--days N]` | Resumo de N dias (padrão `7`) contra o período anterior: falhas, skills, lições e custo das revisões. |
| `learn` | Executa uma rodada de aprendizado agora. |
| `lessons list \| review \| approve \| retire \| add \| export \| import` | Lista, revisa, cria ou compartilha lições entre perfis. |
| `proposals list \| approve <id> \| reject <id>` | Fila de propostas com risco, números e aplicação via comando oficial do Hermes com desfazer. |
| `decisions list \| undo <id>` | Histórico completo de decisões e ações automáticas, com desfazer em um comando. |
| `environment [show \| scan \| catalog]` | Auditoria de plugins e skills da frota, análise AST zero-conflito, proteção `+local` e doctor offline. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Saúde do Hermes, reparo com backup prévio, limpeza de ferramentas e reparo do serviço do gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Roda `plugins update` nos perfis escolhidos (alinhando cópias fixadas com `--ref` ao commit atual). |
| `system [check \| plan \| upgrade \| repair \| report]` | Planejamento, atualização isolada e reparo `apt`/`dpkg` em Debian/Ubuntu (como root). |
| `owner`, `skills`, `experiments`, `usage`, `schedule-digest` | Seus IDs nos chats, skills instáveis, vereditos antes/depois, uso/custo estimado e cron semanal. |

Principais opções em `plugins.entries.hermes-atlas-evolution.settings` no `config.yaml` (ou em **Evolution → Configurações**):
- `mode` (`assist` | `auto` | `manual`), `lessons` (`auto` | `suggest` | `off`), `language` (`auto` | `en` | `pt`)
- `fleet_managed` (`true`), `overlay_pins` (`["/caminho/build_overlay.py|docs/reconstruir.md"]`)
- `reflector` (`true`), `reflector_daily_limit` (`6`), `autopilot_minutes` (`60`), `runtime_guard` (`true`)
- `owner_sender_ids` (`[]`), `owner_platforms` (`[]`), `tool_hints` (`false`), `agent_tools` (`false`), `slow_turn_seconds` (`60`)

Opções que ampliam confiança ou ação (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_*`, `reflector_daily_limit > 6`) valem **exclusivamente** no `config.yaml`, nunca no `<perfil>/evolution/settings.json`.

---

## Transparência (Regra 13 do Catálogo Hermes)

Conferido com o código da `0.14.2` ([modelo completo de ameaças em SECURITY.md](SECURITY.md)):

- **Rede:** Nenhum socket ou acesso próprio à rede, zero telemetria e zero auto-atualização. A rede só é usada por ferramentas externas quando acionadas: (1) `plugins install` / `plugins update` do Hermes (`evolution update`, `install.sh` ou instalação por nome do catálogo no Modo Auto), (2) `ctx.llm` do Hermes no refletor (`<= 6`/dia trechos de erro redigidos de `<= 300` caracteres, sempre em quarentena) e (3) `care doctor` ou `system plan|upgrade|repair` (`apt-get`) iniciados por você.
- **Leituras fora de `<perfil>/evolution/`:** Somente leitura, com limite de tamanho e sem bloqueio nos perfis da mesma raiz Hermes: `config.yaml` (chaves nunca são salvas ou logadas), `state.db` (`mode=ro`), `logs/agent.log` e `logs/update_receipts/`, `memories/MEMORY.md` e `USER.md`, `skills/`, `cron/jobs.json`, metadados de `plugins/` e até `4 MB` de `.py` analisados via `ast` (nunca importados), `cache/plugin-catalog.json`, `tools/facts.json`, estado/pid/batimento do gateway, scripts em `overlay_pins` (lidos, nunca executados) e `/proc`, `systemctl`, `loginctl`, `apt`/`dpkg` e `/etc/os-release` no Linux. **Nunca toca em `.env`, `*.env` ou `auth.json`.**
- **Gravações fora de `<perfil>/evolution/`:** Remoção de duplicata idêntica em `memories/MEMORY.md` (com backup em `memory-backups/`); pastas `plugins/.install-*` quebradas movidas para `evolution/trash/`; reparo de `ExecStart` da unidade systemd do gateway (com cópia `.bak` ao lado); `hermes config set` e scripts de resumo em `<perfil>/scripts/` a seu pedido; e, somente no `system upgrade|repair` rodado como root, `/var/lib/hermes-atlas-evolution/system/` (`0700`, últimas 5 execuções, incluindo tar `0600` de `/etc` com credenciais da máquina).
- **Comandos executados:** `hermes -p <perfil> …` por lista de argumentos sem shell e sem `HERMES_YOLO*` / `HERMES_ACP_AUTO_APPROVE`, `systemctl` no reparo do gateway, `git --no-optional-locks` somente leitura no checkout do Hermes, consultas `apt`/`dpkg` somente leitura e `apt-get` via `systemd-run` como root.
- **O que o agente vê:** Até 8 lições ativas (`<= 1.200` caracteres) no prompt de sistema; até 5 lições do dono em DMs (`<= 900` caracteres) na primeira mensagem; dicas opcionais em falhas (`tool_hints`, com cessão cooperativa a plugins posteriores); recusas fixas da Proteção do Hermes; e `hermes_atlas_evolution_lessons` quando `agent_tools` está ligado.
- **Segundo plano e dados guardados:** Thread de relógio (10 min) e rodada de aprendizado com baixa prioridade de CPU (`autopilot_minutes`, padrão 60, uma por vez por processo), snapshot horário de overlays no gateway e processo diário de 120s do `hermes doctor` offline (pausado abaixo de 600 MB livres). Guarda apenas contadores, assinaturas filtradas, hashes de sessão, lições, propostas, decisões, trechos redigidos do refletor (14d) e lixeira (30d) em `<perfil>/evolution/` e `<raiz>/evolution/` (`0700`/`0600`).

---

## Compatibilidade e Documentação

- **Hermes Agent:** `>= 0.23.1` (validado até a `0.23.6`, gateway multiperfil com 11+ perfis, compatível com `plugins.isolation: host`, varredura `safe`).
- **Python e Sistemas:** Python `3.11–3.14`, apenas biblioteca padrão. Testado no CI em Linux (`3.11–3.14`), macOS (`3.13`) e Windows (`3.13`).
- **Idiomas:** CLI, menu interativo e painel web em **Português (Brasil)** e **Inglês**; documentação completa e Wiki em **Português (Brasil)**, **Inglês** e **Espanhol**.

| Idioma | README | Documentação | Mudanças | Wiki |
|---|---|---|---|---|
| **Português (Brasil)** | [README.pt-BR.md](README.pt-BR.md) | [docs/pt-BR/](docs/pt-BR/README.md) | [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md) | [Wiki (PT-BR)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) |
| **English** | [README.md](README.md) | [docs/en-US/](docs/en-US/README.md) | [CHANGELOG.md](CHANGELOG.md) | [Wiki (EN)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Getting-Started) |
| **Español** | [README.es.md](README.es.md) | [docs/es/](docs/es/README.md) | [CHANGELOG.es.md](CHANGELOG.es.md) | [Wiki (ES)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) |

## Contribuição, Segurança e Licença

- **Contribuir:** Veja [CONTRIBUTING.md](CONTRIBUTING.md). Os 850+ testes ficam no ramo `tests` e as capturas no ramo `assets`, mantendo o clone em cada perfil leve e rápido.
- **Segurança:** Relate vulnerabilidades de forma privada conforme o [SECURITY.md](SECURITY.md).
- **Licença e Autor:** [MIT](LICENSE) · Criado por **Sérgio Sant'Ana Júnior** ([LinkedIn](https://www.linkedin.com/in/sergiosantanacloud/)).
