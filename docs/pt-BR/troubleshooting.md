# Solução de Problemas

[English](../en-US/troubleshooting.md) · **Português (Brasil)** · [Español](../es/troubleshooting.md) · [Início da Documentação](README.md)

Comece sempre por `hermes -p <perfil> evolution status` ou `hermes -p default evolution fleet` — ambos listam no topo o que pede atenção já com o comando exato que resolve.

## Gateway e Atualizações

### O gateway não sobe após atualizar o Hermes (`status=203/EXEC` ou `gateway_program_deleted`)
- **Causa:** O Hermes trocou o Python interno, mas o `hermes-gateway.service` ainda aponta `ExecStart` para o caminho antigo removido.
- **Solução:**
  ```bash
  hermes -p default evolution care fix-gateway
  # Para desfazer, se algum dia precisar:
  hermes -p default evolution care undo-gateway
  ```
  *(Por segurança, recusa agir enquanto houver um gateway deste `HERMES_HOME` rodando; pare-o antes ou rode quando estiver parado.)*

### `hermes plugins update` responde `Plugin 'hermes-atlas-evolution' is pinned to <sha>`
- **Causa:** A cópia daquele perfil foi instalada com `--ref <sha-40-hex>`, e o Hermes trava atualizações comuns sobre cópias fixadas.
- **Solução:** Atualize primeiro o perfil líder não fixado (`default`) e alinhe os perfis fixados ao commit dele:
  ```bash
  hermes -p default plugins update hermes-atlas-evolution
  hermes -p default evolution update --all --yes
  ```

### `status` ou `fleet` avisa que o gateway em execução roda código antigo
- **Causa:** O `plugins update` na CLI atualiza os arquivos em disco, mas não recarrega um gateway que já estava em memória.
- **Solução:** Rode `hermes gateway restart` uma vez quando estiver ocioso (e reinicie `hermes-dashboard` se rodar o painel web como serviço separado).

### `fleet` aponta `Deriva de origem de plugin` (`drift_plugin_provenance`)
- **Causa:** A pasta do plugin em `<perfil>/plugins/<nome>` perdeu o diretório `.git`, fazendo o `hermes plugins update` pulá-lo.
- **Solução:** Confira `hermes -p <perfil> plugins list` e reinstale o plugin da origem desejada quando quiser voltar a receber atualizações.

---

## Painel Web, Permissões e Proteção

### O painel mostra `Somente leitura` ou `(texto oculto: leia no seu terminal)`
- **Causa:** O dashboard está sem login configurado (ou foi aberto com `HERMES_DASHBOARD_SESSION_TOKEN`). Como qualquer processo local — inclusive o terminal do próprio agente — pode acessar um painel aberto sem login, textos escritos de lições e botões de escrita ficam bloqueados.
- **Solução:** Ative o login do dashboard (`dashboard.public_url` / senha) ou decida no seu próprio terminal com `hermes -p <perfil> evolution`.

### Comando recusa rodar no "terminal de um agente"
- **Causa:** Aprovações, desfazer, `owner`, `update` e comandos de sistema verificam `HERMES_SESSION_ID`, `ATLAS_EVOLUTION_AGENT`, árvore de processos pais e cgroups do gateway (`/proc`) para impedir que o agente aprove propostas sozinho.
- **Solução:** Rode o comando diretamente na sua própria sessão SSH ou terminal local.

### Uma opção salva em `settings.json` foi ignorada
- **Causa:** Chaves que ampliam confiança ou ação (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_sender_ids`, `owner_platforms`, `reflector_daily_limit > 6`, `overlay_pins`) só valem no `config.yaml` do Hermes, pois o agente consegue gravar em `<perfil>/evolution/settings.json`.
- **Solução:** Configure com `hermes -p <perfil> config set plugins.entries.hermes-atlas-evolution.settings.<chave> <valor>` e rode `hermes gateway restart` para chaves de registro de hooks (`runtime_guard`, `tool_hints`, ligar `agent_tools` ou `reflector`).

### `fleet` ou `status` mostra `config não lida` (`O config.yaml não foi lido`)
- **Causa:** Execução avulsa via `python -m hermes_atlas_evolution` num Python sem `PyYAML`, ou erro de sintaxe no `config.yaml`. O plugin entra em modo `Manual` por segurança.
- **Solução:** Rode sempre via `hermes -p <perfil> evolution …` (usa o Python do Hermes com `PyYAML`) ou valide o arquivo com `hermes -p <perfil> config check`.

---

## Notas e Remoção

### O Índice de Evolução mostra `ainda não` / `precisa de alguns dias de uso`
- **Causa:** Pelo menos 2 componentes precisam atingir a amostra mínima de 7 dias (ex.: `>= 40` chamadas de ferramentas e `>= 20` turnos).
- **Solução:** O uso normal preenche automaticamente; veja as contagens atuais com `hermes -p <perfil> evolution status --format json`.

### Desinstalar por completo
```bash
hermes -p <perfil> plugins remove hermes-atlas-evolution
hermes gateway restart
```
Os dados em `<perfil>/evolution/` são preservados até que você apague essa pasta; o Modo Auto lembra onde o plugin foi removido e nunca o reinstala ali sozinho.

Continua com dúvida? Abra uma [issue](https://github.com/sesantanajr/hermes-atlas-evolution/issues) anexando `hermes -p <perfil> evolution status --format json` (não contém nenhum texto de conversa).
