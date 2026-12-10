# Integração com o Hermes e Arquitetura Zero-Conflito

[English](../en-US/hermes-integration.md) · **Português (Brasil)** · [Español](../es/hermes-integration.md) · [Início da Documentação](README.md)

Referência técnica de como o Atlas Evolution `0.14.3` se integra ao **Hermes Agent `0.23.1` – `1.0.0+` ("The Olympus Release")**, garante ganchos não bloqueantes sub-milissegundo, preserva linhagem de sessões no gateway multiplex e elimina conflitos entre plugins.

## 1. Coexistência Zero-Conflito entre Plugins (`0.14.3`)

O Hermes executa `transform_tool_result` na ordem de carga (`requires_plugins` e depois ordem alfabética) e **mantém apenas o primeiro retorno diferente de `None`** (além dos hooks `FIRST_WINS` `transform_api_error_classification` e `pre_verify` do Hermes 1.0). O Atlas Evolution `0.14.3` garante zero conflito tanto em tempo de execução quanto na análise estática:

```mermaid
sequenceDiagram
    participant T as Chamada com Falha
    participant AE as Atlas Evolution (with_lesson)
    participant LP as Plugin Posterior (transform_tool_result)
    participant LLM as Próximo pre_llm_call

    T->>AE: status in ("error", "blocked") e não {"success": true}
    alt Plugin posterior ativo também transforma erros nessa ferramenta (pré-aquecido)
        AE-->>LP: return None (cede o slot em ~0 ms!)
        LP-->>LLM: Transformação do plugin posterior preservada intacta
        AE->>LLM: Entrega a dica de forma aditiva no pre_llm_call
    else Nenhum plugin posterior transforma erros nessa ferramenta
        AE-->>LLM: Anexa dica concisa de 1 linha uma vez por sessão
    end
```

### Scanner AST Estático de 51 Hooks (`environment.py`, `radar.py`, `knowledge/`)
`environment.code_hooks()` analisa até `4 MB` dos arquivos `.py` de cada plugin irmão via `ast` do Python (sem nunca importar ou executar código):
- **Todos os 51 hooks do Hermes 1.0 e registro nomeado:** Reconhece `ctx.register_hook` posicional e por palavra-chave (`hook_name=..., handler=...`), desembrulha wrappers (`measured("transform_tool_result", plugin.with_lesson)`) e rastreia parâmetros reais de ferramentas (`_tool_vars_of`).
- **Disjunção por desfecho (`ok` vs `error`) e `BoolOp`:** Reconhece guardas `BoolOp(Or/And)` (`tool_name == "a" or tool_name == "b"`), cadeias `elif` achatadas, ramos de pré-processamento sem falso estreitamento de escopo e separação entre plugins só de sucesso e só de erro — produzindo **zero falsos positivos** com `atlas-token-cache`, `atlas-rtk`, `atlas-jev-research`, `security-guidance`, `skill-retrieval` e `agentmemory`.
- **Skills Hub, SemVer 2.0 e proteção `+local`:** Lê o `name:` no frontmatter de `SKILL.md` para cruzar com `.usage.json`, falha fechado se `.usage.json` estiver corrompido, ignora skills do Hub (`.hub/lock.json`) e `plan`, compara pré-releases SemVer 2.0 (`1.0.0-rc.1 < 1.0.0`) e preserva builds locais `+local` (`5.0.0+atlas.1`).

![Aba Ambiente na v0.14.3 mostrando doctor 1.0 offline, varredura zero-conflito e proteção de builds +local](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-environment-pt.png)

## 2. Orçamentos Sub-Milissegundo, Lotes Otimistas e Linhagem Multiplex

Cada callback de gancho é medido por `selfcost.py` (tempo real + CPU da thread) e falha aberto:

| Caminho | Modo SQLite e Orçamento | Otimização de Latência e Arquitetura (`0.14.3`) |
|---|---|---|
| Ganchos observadores (`post_tool_call`, `post_llm_call`, etc.) | Conexão WAL compartilhada, **`8 ms`** `busy_timeout` (`3 ms` de espera no lock), `PRAGMA synchronous=NORMAL` em Linux/Windows (`FULL` no macOS) | Lotes otimistas sem savepoints (replay com savepoint apenas se houver erro), drenagem líder-seguidor e flush diferido assíncrono `_drain_soon`. |
| `transform_tool_result` (`with_lesson`) | `HintIndex` em cache (`250 ms` `?mode=ro`) | Pré-aquecimento assíncrono de `compute_later_transforms()` em `_preload`; cessão conservadora se a config não foi lida — **zero AST síncrono no turno**. |
| Prompt (`playbook_section`) e `_owner_lessons` em DMs | URI somente leitura (`?mode=ro`), **`250 ms`** `busy_timeout` | Cache de `60 s` + revisão `(COUNT(*), MAX(updated))` + ordenação determinística por `lesson.id` para `prompt_caching.cache_ttl: auto`. |
| `status.build` e `/snapshot` do Painel | Conexão única somente leitura (`?mode=ro`) | Consultas consolidadas + adoção do `system_check` mais fresco do líder + `selfcost.summary` seguro em `readonly=True`. |
| Gateway multiplex, `profile_routes` e `auto_resume` | `_process_lineage` global no processo + fallback `mode=ro` no `state.db` | Propaga confiança dono/terceiro entre perfis trabalhadores e reinícios; turnos `cron`/`subagent` não contaminam `strangers` em rotinas continuadas da Inbox. |

## 3. Painel Web e Proteção do Hermes Reforçada

### O Painel Web
`dashboard/` é JavaScript puro sem etapa de build sobre elementos React de `window.__HERMES_PLUGIN_SDK__` (jamais `innerHTML` ou `eval`), com controle de sequência contra respostas antigas ao trocar de aba. Decisões exigem login verificado pelo Hermes ou concessão do Desktop mais o cabeçalho `X-Atlas-Evolution: 1`.

### A Proteção do Hermes (`guard.py`)
`guard.py` inspeciona até `20.000` caracteres e `8` níveis aninhados de shell/interpretador (`bash -c`, substituições de comando aninhadas balanceadas, `eval`, `watch`, `find -exec`, `busybox`) em `< 0,7 s`:
- Permite sondas benignas `kill -0` / `kill -s 0` de vivacidade enquanto bloqueia sinais letais ao gateway/Hermes.
- Inspeciona interpretadores inline (`python -c`, `node -e`, `ruby -e`, `perl -e`) contra chamadas letais `os.kill` / `os.killpg` / `process.kill` e remoções em caminhos protegidos (`shutil.rmtree`, `os.remove`, `os.unlink`, `Path.unlink`, `fs.rmSync`).
- Bloqueia subcomandos mutáveis `hermes evolution` / `python -m hermes_atlas_evolution` invocados pelo agente (`approve`, `retire`, `apply`, `undo`, `auto`, `fix`, `upgrade`, `update`, etc.), mantendo comandos de leitura (`status`, `report`, `lessons list`) livres.
- Desativada automaticamente sob `plugins.isolation: host` (indicada pelo selo `Proteção do Hermes desligada (plugin host)`) para que uma queda do host isolado nunca trave ferramentas.

### O que o Plugin Lê
Todos os arquivos externos do Hermes (`config.yaml` com fallback `yaml_lite`, `state.db` via `?mode=ro`, `logs/agent.log`, `logs/update_receipts/`, `memories/`, `skills/`, `plugins/`, `cron/jobs.json`, `tools/facts.json`, `overlay_pins`) são abertos em modo somente leitura, sem bloqueio e com teto de tamanho. **`.env`, `*.env` e `auth.json` nunca são tocados.**
