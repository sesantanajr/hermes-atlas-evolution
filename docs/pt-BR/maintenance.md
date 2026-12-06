# Frota, Saúde e Cuidado do Servidor

[English](../en-US/maintenance.md) · **Português (Brasil)** · [Español](../es/maintenance.md) · [Início da Documentação](README.md)

Tudo o que o Atlas Evolution acompanha na sua instalação Hermes, na memória do gateway, no pós-atualização e no servidor Linux — sem acionar o agente nem gastar tokens.

## 1. Visão da Frota, Memória do Gateway e Deriva Pós-Atualização (`0.14.0–0.14.2`)

Rode `hermes -p default evolution fleet` (`fleet check` para reler agora) ou abra **Evolution → Frota**:

![Saída no terminal de hermes evolution fleet na v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-fleet-pt.png)

- **Matriz de perfis:** Versão, modo (`Auto` / `Assistido` / `Manual` / `config não lida` / `desligado`), idade da última rodada (destaca atrasos), lições ativas/esperando, falhas 7d, turnos 7d (e lentos) e ações automáticas 7d.
- **Memória do gateway vs. orçamento do cache (`gateway_memory.py`):** Compara `/proc/<pid>/status` (`VmRSS`, `RssAnon`), `MemoryHigh` / `MemoryMax` / `MemoryPeak` do systemd e cgroup v2 com o orçamento `agent_cache` do Hermes — sugerindo valores exatos quando picos despejam conversas da memória.
- **Deriva pós-atualização (`drift.py`):**
  - **Sobreposições (`overlays`) desatualizadas:** Detecta módulos Python carregados fora da árvore do Hermes (`runtime-overlays.json`) cujo arquivo original mudou na atualização.
  - **Pinos SHA-256 de geradores (`overlay_pins`):** Lê (nunca executa) scripts geradores (`EXPECTED = "<sha256>"`) e avisa quando o arquivo do Hermes não bate mais com o hash fixado.
  - **Stashes guardados e plugins desligados:** Lista mudanças locais estacionadas em stash pelo `hermes update` (`update_receipts/`) e plugins desativados na atualização.
  - **Deriva de origem de plugin (`drift_plugin_provenance`, novidade na `0.14.2`):** Lê recibos `plugin-check` e avisa quando a pasta de um plugin perdeu o `.git`, fazendo o `plugins update` pulá-lo silenciosamente.
- **Avisos do Hermes nos logs (`logsignals.py`):** Traduz avisos do `logs/agent.log` em contagens e picos claros (backup pré-atualização incompleto, travas no event loop, portas do navegador recusadas, `tools.override` negado por segurança padrão, execução como root e corrida conhecida `#94736` no SQLite).

## 2. Saúde do Hermes e Doctor Diário Offline

![Aba Saúde na v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-health-pt.png)

| Leitura | Origem | Pede atenção quando |
|---|---|---|
| **Gateway** | `gateway_state.json`, `state/gateway.heartbeat`, `gateway.pid`, `/proc/locks`, systemd | Batimento com mais de 3 min, processo morto, Python de `ExecStart` apagado (`gateway_program_deleted`) ou RSS > 2× mediana semanal (e > 512 MB). |
| **Banco de sessões** | `state.db` (`mode=ro`), `state.db-wal` | Ilegível, `PRAGMA quick_check` semanal falha ou WAL > `64 MB`. |
| **Disco e pastas** | `statvfs`, subpastas do perfil (sem tocar em `.env` ou `auth.json`) | `< 1 GB` livre (`< 256 MB` crítico), enche em `< 14` dias ou pasta cresceu `>= 1 GB` e `>= 50%` em 7d. |
| **RAM, Swap e Carga** | `/proc/meminfo`, loadavg | `< 10%` de RAM livre, `> 80%` de swap em uso ou carga de 15m `> 2×` CPUs. |
| **Ferramentas (`pm gc`)** | `tools/facts.json`, `/proc/*/exe`, unidades systemd | `>= 300 MB` sem uso (bloqueia o GC se qualquer serviço ou processo ainda usa uma pasta antiga). |
| **`hermes doctor` offline** | Processo isolado `python -I` 1×/dia por perfil ativo | Pula rede/SSH/containers, impõe limite de `120 s` e piso de `600 MB` de RAM livre, convertendo achados em propostas claras. |

### Reparo do Serviço do Gateway (`care fix-gateway`)

Quando uma atualização do Hermes substitui o Python interno e o systemd falha com `status=203/EXEC`:

```bash
hermes -p default evolution care fix-gateway   # salva cópia .atlas-<hora>-<rand>.bak, ajusta Exec*, recarrega e inicia
hermes -p default evolution care undo-gateway  # restaura o arquivo anterior pelo histórico <raiz>/evolution/gateway-repair.json
```

Recusa com segurança caso qualquer gateway deste `HERMES_HOME` esteja rodando, subindo ou parando. No Modo `Auto`, repara serviços de usuário mortos no máximo uma vez por dia.

## 3. Atualização Segura do Sistema Operacional (`system`)

Para **Ubuntu e Debian (`apt`)**, iniciada manualmente como `root` no seu próprio terminal (nunca pelo agente nem pelo Modo Auto):

```bash
hermes -p default evolution system check                   # só leitura: pacotes, segurança, reboot, travas e holds
hermes -p default evolution system plan                    # apt-get update + simulação sem instalar nada
hermes -p default evolution system upgrade --exclude nginx # atualização em unidade systemd própria com cópia de /etc
hermes -p default evolution system repair                  # recupera dpkg interrompido e libera holds após queda de energia
hermes -p default evolution system report                  # exibe o último relatório e comandos de reversão de versão
```

Garantias de segurança:
1. Recusa se outra trava `apt`/`dpkg` estiver ativa ou se o perfil/plugin pertencer a usuário não-root.
2. Salva lista de pacotes e backup `0600` de `/etc` em `/var/lib/hermes-atlas-evolution/system/<run>/` (`0700`, fora de backups do Hermes, últimas 5 execuções).
3. Executa em unidade systemd isolada (`hermes-evolution-os-upgrade-<run>`) com `--force-confold` e `NEEDRESTART_MODE=l` (queda de SSH nunca interrompe o `dpkg`) e confere todos os serviços ao terminar.
