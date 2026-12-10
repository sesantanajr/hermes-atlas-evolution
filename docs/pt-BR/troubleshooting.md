# Solução de Problemas

[English](../en-US/troubleshooting.md) · **Português (Brasil)** · [Español](../es/troubleshooting.md) · [Início da Documentação](README.md)

Comece com `hermes -p <perfil> evolution status` ou `hermes -p default evolution fleet` — ambos listam os problemas ativos no topo junto com o comando exato para resolvê-los.

## Gateway e Atualizações

### Gateway falha após atualizar o Hermes (`status=203/EXEC` ou `gateway_program_deleted`)
- **Causa:** O Hermes trocou o Python embutido enquanto `hermes-gateway.service` ainda aponta `ExecStart` para o caminho removido.
- **Solução:**
  ```bash
  hermes -p default evolution care fix-gateway
  # Desfazer, se precisar:
  hermes -p default evolution care undo-gateway
  ```
  *(Recusa com segurança se houver gateway deste `HERMES_HOME` rodando; pare-o antes ou rode após ele encerrar.)*

### `hermes plugins update` diz `Plugin 'hermes-atlas-evolution' is pinned to <sha>`
- **Causa:** Esse perfil foi instalado com `--ref <sha-40-hex>`, que o Hermes trava durante `plugins update` comuns.
- **Solução:** Atualize primeiro seu perfil principal não fixado (`default`) e depois alinhe os perfis fixados ao commit do `default`:
  ```bash
  hermes -p default plugins update hermes-atlas-evolution
  hermes -p default evolution update --all --yes
  ```

### `status` ou `fleet` avisa que o gateway em execução roda versão antiga do plugin
- **Causa:** `plugins update` atualiza os arquivos no disco sem recarregar processos já abertos.
- **Solução:** Rode `hermes gateway restart` uma vez quando ocioso (e reinicie `hermes-dashboard` se rodar separado).

### `fleet` aponta `Deriva de origem de plugin` (`drift_plugin_provenance`)
- **Causa:** A pasta `<perfil>/plugins/<nome>` perdeu o diretório `.git`, fazendo `hermes plugins update` pulá-la.
- **Solução:** Confira `hermes -p <perfil> plugins list` e reinstale o plugin da fonte desejada quando quiser voltar a atualizá-lo.

---

## Painel Web, Permissões e Proteção

### Painel mostra `Somente leitura` ou `(texto oculto: leia no seu terminal)`
- **Causa:** O dashboard está sem login configurado (ou foi aberto com `HERMES_DASHBOARD_SESSION_TOKEN`). Como qualquer programa local — incluindo o terminal do agente — alcança um dashboard sem senha, textos privados e ações de escrita ficam bloqueados.
- **Solução:** Configure login no dashboard (`hermes dashboard` / `dashboard.public_url`) ou decida no seu terminal com `hermes -p <perfil> evolution`.

### Comando recusa rodar no "terminal do agente" (ou a Proteção do Hermes bloqueia `hermes evolution`)
- **Causa:** Decisões do operador (`approve`, `retire`, `apply`, `undo`, `fleet auto`, `owner`, `update`, `care fix`, `system`) conferem `HERMES_SESSION_ID`, `ATLAS_EVOLUTION_AGENT`, árvore `/proc` e cgroup do gateway — e na `0.14.3` o guardião também barra subcomandos mutáveis `hermes evolution` direto em `pre_tool_call` (mantendo comandos de leitura como `status`, `report` e `lessons list` liberados).
- **Solução:** Rode comandos de alteração diretamente na sua sessão SSH / terminal local.

### Restauração de memória avisa bloqueio pelo scanner de ameaças do Hermes (`unsafe_content`)
- **Causa:** Na `0.14.3`, `memory_care.restore` valida o texto no `_scan_memory_content` do Hermes 1.0 para impedir que textos suspeitos em backups antigos voltem ao `MEMORY.md`.
- **Solução:** Inspecione a cópia em `<perfil>/evolution/memory-backups/` manualmente e adicione apenas fatos limpos.

### Opção alterada em `settings.json` foi ignorada
- **Causa:** Chaves que ampliam confiança (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_sender_ids`, `owner_platforms`, `reflector_daily_limit > 6`, `overlay_pins`) são lidas **somente** do `config.yaml` do Hermes, pois as ferramentas de arquivo do agente podem escrever em `<perfil>/evolution/settings.json`.
- **Solução:** Defina com `hermes -p <perfil> config set plugins.entries.hermes-atlas-evolution.settings.<chave> <valor>` e rode `hermes gateway restart` para chaves registradas na carga (`runtime_guard`, `tool_hints`, ligar `agent_tools` ou `reflector`).

### `fleet` ou `status` mostra `config não lida` (`config unread`)
- **Causa:** A `0.14.3` inclui fallback YAML na biblioteca padrão (`yaml_lite.py`) mesmo sem `PyYAML`, então `config não lida` indica erro de sintaxe YAML ou permissão no `config.yaml`. O plugin entra em modo `Manual` por segurança.
- **Solução:** Valide o `config.yaml` com `hermes -p <perfil> doctor` ou `hermes -p <perfil> config check`.

---

## Notas e Remoção

### Índice de Evolução mostra `ainda não` / `precisa de alguns dias de uso`
- **Causa:** Ao menos 2 subnotas precisam atingir a amostra mínima de 7 dias (ex.: `>= 40` chamadas de ferramentas e `>= 20` turnos).
- **Solução:** O uso normal preenche automaticamente; veja as contagens brutas com `hermes -p <perfil> evolution status --format json`.

### Desinstalar de forma limpa
```bash
hermes -p <perfil> plugins remove hermes-atlas-evolution
hermes gateway restart
```
Os dados em `<perfil>/evolution/` permanecem intactos até você apagar a pasta manualmente; o Modo Auto lembra perfis removidos e nunca reinstala ali sozinho.

Ainda com dúvida? Abra uma [issue](https://github.com/sesantanajr/hermes-atlas-evolution/issues) anexando `hermes -p <perfil> evolution status --format json` (zero texto de conversa).
