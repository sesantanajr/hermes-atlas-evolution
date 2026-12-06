# Integração com o Hermes e Arquitetura Zero-Conflito

[English](../en-US/hermes-integration.md) · **Português (Brasil)** · [Español](../es/hermes-integration.md) · [Início da Documentação](README.md)

Referência técnica de como o Atlas Evolution se integra ao Hermes Agent `>= 0.23.1`, garante ganchos sub-milissegundo sem bloqueio e elimina conflitos entre plugins.

## 1. Coexistência Zero-Conflito entre Plugins (`0.14.2`)

O Hermes executa callbacks de `transform_tool_result` na ordem de carga (`requires_plugins` e depois ordem alfabética) e **mantém apenas a primeira mudança não-`None`**. Na `0.14.2`, o Atlas Evolution elimina conflitos em tempo de execução e na análise estática:

```mermaid
sequenceDiagram
    participant T as Ferramenta com Falha
    participant AE as Atlas Evolution (with_lesson)
    participant LP as Plugin Posterior (transform_tool_result)
    participant LLM as Próximo pre_llm_call

    T->>AE: status in ("error", "blocked") e não {"success": true}
    alt Plugin ativo carregado depois também transforma falhas desta ferramenta
        AE-->>LP: return None (cede o slot de transformação!)
        LP-->>LLM: Transformação do plugin posterior preservada intacta
        AE->>LLM: Entrega a dica de lição de forma aditiva no pre_llm_call
    else Nenhum plugin posterior transforma falhas desta ferramenta
        AE-->>LLM: Anexa dica curta de 1 linha uma vez por sessão
    end
```

### Analisador Estático AST por Desfecho e Predicados (`environment.py`, `radar.py`)
`environment.code_hooks()` analisa até `4 MB` dos arquivos `.py` de cada plugin via `ast` (nunca importa nem executa código alheio):
- **Desembrulho de wrappers:** Segue wrappers como `measured("transform_tool_result", plugin.with_lesson)` e delegações `self.<helper>(tool_name)` / funções auxiliares do módulo.
- **Disjunção de desfechos (`ok` vs `error`):** Distingue callbacks exclusivos de sucesso (`status not in OK_SET`, `payload.get("success") is not True`, descarte de `"error" in parsed` → `outcomes = "ok"`) de callbacks exclusivos de falha (`outcomes = "error"`). Plugins só de sucesso (enriquecedores de pesquisa, caches de leitura, alertas de gravação) têm **zero sobreposição** com dicas só de erro.
- **Predicados regex e conjuntos compostos:** Avalia constantes `frozenset`/`set`/`tuple` e expressões `re.compile(...)` de permissão/veto (`VERBOS_LEITURA`, `VETO_EFEITO`) entre helpers, eliminando falsos alertas de risco alto entre caches de leitura e plugins de segurança em escrita.
- **Proteção de builds patchados (`+local`):** Versões com sufixo SemVer / PEP 440 `+local` (ex.: `0.8.0+atlas.1`) ou checkouts por symlink nunca entram em propostas de sobrescrita pelo catálogo.

![Aba Ambiente na v0.14.2 com doctor por perfil, separação de plugins integrados e detecção real de sobreposição](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-environment-pt.png)

## 2. Orçamentos de Latência, SQLite Somente-Leitura e Escopos Isolados

Todo gancho é cronometrado em `selfcost.py` (tempo real + CPU da thread) e falha aberto (`fail-open`):

| Caminho | Modo e Timeout SQLite | Otimização na `0.14.2` |
|---|---|---|
| Ganchos observadores (`post_tool_call`, `post_llm_call`, etc.) | Conexão WAL compartilhada, **`35 ms`** `busy_timeout`, fila assíncrona | Nunca trava um turno; `WAL` configurado uma vez por `(db_path, pid)`. |
| Prompt de sistema (`playbook_section`) e `HintIndex` | URI somente leitura (`?mode=ro`), **`250 ms`** `busy_timeout` | Cache de `60 s` + checagem `(COUNT(*), MAX(updated))` evita subconsultas quando nada mudou. |
| Comandos CLI e Painel Web | WAL leitura/escrita, **`5.000 ms`** `busy_timeout` | `p50`/`p95` do gateway quente isolados de chamadas frias avulsas na CLI. |
| Gateway multiperfil (`secret_scope`) | Guarda contra `ScopeSwitchRefused` | `_read_hermes_config` valida que `get_config_path()` pertence a `self.home` antes de `load_config_readonly()`. |

## 3. Ganchos Registrados, Painel e Proteção do Hermes

- **Ganchos (`plugin.yaml`):** `pre_tool_call` (Proteção do Hermes; omitido automaticamente em `plugins.isolation: host` para um host travado nunca bloquear ferramentas), `post_tool_call`, `transform_tool_result` (apenas com `tool_hints: true` e `lessons != "off"`), `pre_llm_call`, `post_llm_call`, `post_api_request`, `api_request_error`, `post_auxiliary_call`, `on_session_end`, `on_session_finalize`, `on_session_reset`, `on_session_delete`, `on_skill_lifecycle`, `subagent_start`, `post_compaction`, `on_kanban_dispatch_tick`.
- **Painel Web (`dashboard/`):** JavaScript puro sem etapa de build sobre elementos React do `window.__HERMES_PLUGIN_SDK__` (nunca usa `innerHTML` nem `eval`). Decisões exigem login verificado pelo Hermes ou credencial do Desktop mais cabeçalho `X-Atlas-Evolution: 1`.
- **Proteção do Hermes (`guard.py`):** Analisa até `20.000` caracteres e `8` níveis aninhados (`bash -c`, `$()`, `eval`, `watch`, `find -exec`, `python -c`, `busybox`) em `< 0,7 s`, barrando comandos que parariam/matariam o gateway, apagariam o Hermes/Python/perfil ou desativariam este plugin.
