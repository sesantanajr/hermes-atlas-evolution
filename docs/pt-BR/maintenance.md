# Frota, Saúde e Servidor

[English](../en-US/maintenance.md) · **Português (Brasil)** · [Español](../es/maintenance.md) · [Início da Documentação](README.md)

Tudo o que o Atlas Evolution verifica na sua instalação Hermes (`0.23.1` – `1.0.0+`), memória do gateway, estado pós-atualização e servidor Linux — sem chamar o agente nem gastar tokens.

## 1. Visão Unificada da Frota, Memória do Gateway e Deriva Pós-Atualização (`0.14.0` – `0.14.3`)

Rode `hermes -p default evolution fleet` (ou `fleet check` para atualizar na hora) ou abra **Evolution → Frota**:

![Saída no terminal de hermes evolution fleet na v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-fleet-pt.png)

- **Matriz de perfis:** Versão, modo (`Auto` / `Assistido` / `Manual` / `config não lida` / `desligado`), idade da última rodada, lições ativas/pendentes, falhas em 7d, turnos em 7d (e lentos) e ações automáticas em 7d.
- **Respeito à drenagem educada (`polite drain`, `0.14.3`):** Durante atualizações do Hermes (`gateway_state: "draining"` ou marcadores `.updating`), o piloto automático adia a rodada para evitar contenção de banco ou subprocessos.
- **Memória do gateway vs. orçamento de cache (`gateway_memory.py`):** Compara `/proc/<pid>/status` (`VmRSS`, `RssAnon`), `MemoryHigh` / `MemoryMax` / `MemoryPeak` do systemd e cgroup v2 com o orçamento `agent_cache` do Hermes — recomendando limites exatos quando picos despejam conversas ativas.
- **Deriva pós-atualização (`drift.py`):**
  - **Sobreposições (`overlays`) desatualizadas:** Detecta módulos Python carregados de fora da árvore do Hermes (`runtime-overlays.json`) cujo arquivo original mudou numa versão nova.
  - **Pinos SHA-256 (`overlay_pins`):** Lê (sem nunca executar) seus scripts de overlay (`EXPECTED = "<sha256>"`) e avisa imediatamente quando o arquivo do Hermes mudou.
  - **Stashes git e plugins desligados:** Aponta modificações locais estacionadas pelo `hermes update` (`update_receipts/`) e plugins desativados na atualização.
  - **Vínculo `.git` de plugins (`drift_plugin_provenance`):** Lê recibos `plugin-check` e alerta quando a pasta de um plugin perdeu o `.git`, evitando que `plugins update` o pule em silêncio.
- **Sinais do log do Hermes (`logsignals.py`):** Resume avisos de `logs/agent.log` em contadores e picos claros (backups pré-atualização incompletos, travas do loop de eventos, portas recusadas no browser, negativas benignas `tools.override`, avisos de root e corridas conhecidas de fechamento SQLite).

## 2. Saúde do Hermes e Doctor Offline Diário (`0.14.3`)

![Aba Saúde na v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-health-pt.png)

| Checagem | Fonte | Alerta quando |
|---|---|---|
| **Gateway** | `gateway_state.json`, `state/gateway.heartbeat`, `gateway.pid`, `/proc/locks`, `/proc/<pid>/fd` (compatível com OverlayFS na `0.14.3`), systemd | Batimento > 3 min parado, processo caiu, Python de `ExecStart` removido (`gateway_program_deleted`), ou RSS > 2× mediana semanal (e > 512 MB). |
| **Banco de Sessões** | `state.db` (URI `?mode=ro`, Regra HX015), `state.db-wal` | Ilegível, `PRAGMA quick_check` semanal falha, ou WAL > `64 MB`. |
| **Disco e Crescimento** | `statvfs`, subpastas do perfil (`.env` / `auth.json` intocados) | `< 1 GB` livre (`< 256 MB` crítico), `< 14` dias para encher, ou pasta cresceu `>= 1 GB` e `>= 50%` em 7d. |
| **RAM, Swap e Carga** | `/proc/meminfo`, loadavg | `< 10%` RAM livre, `> 80%` swap em uso, ou carga 15m `> 2×` CPUs. |
| **Estoque de Ferramentas (`pm gc`)** | `tools/facts.json`, `/proc/*/exe`, unidades systemd | `>= 300 MB` de versões sem uso (bloqueia GC se qualquer serviço ou processo vivo ainda executa de pasta antiga). |
| **`hermes doctor` 1.0 Offline** | Processo isolado `python -I` 1×/dia por perfil ativo | Reconhece checagens do Hermes 1.0 (`custom_providers`, `retired_session_reset`, `dashboard_sign_in`), isola chaves de ferramentas em `tool_keys`, pula checagens de máquina nos perfis secundários e adota o `system_check` mais recente do líder em toda a frota. |

### Reparo do Interpretador do Serviço do Gateway (`care fix-gateway`)

Quando uma atualização do Hermes troca o Python embutido e o systemd falha com `status=203/EXEC`:

```bash
hermes -p default evolution care fix-gateway   # guarda cópia .atlas-<hora>-<rand>.bak, atualiza Exec*, recarrega e inicia
hermes -p default evolution care undo-gateway  # restaura a unidade anterior a partir de <raiz>/evolution/gateway-repair.json
```

Recusa com segurança sempre que qualquer gateway deste `HERMES_HOME` estiver rodando, iniciando ou parando. No Modo `Auto`, repara serviços de escopo do usuário parados no máximo uma vez por dia.

## 3. Atualizações Seguras do Linux (`system`)

Para **Ubuntu e Debian (`apt`)**, executado manualmente como `root` no seu próprio terminal (jamais pelo agente ou pelo Modo Auto):

```bash
hermes -p default evolution system check                   # somente leitura: pacotes pendentes, segurança, reboot, locks, holds
hermes -p default evolution system plan                    # apt-get update + simulação dry-run
hermes -p default evolution system upgrade --exclude nginx # atualização isolada via systemd com backup de /etc e pós-checagem
hermes -p default evolution system repair                  # recupera dpkg interrompido / holds após queda de energia
hermes -p default evolution system report                  # mostra o relatório da última atualização e comandos de downgrade
```

Garantias de segurança:
1. Recusa se houver outro lock `apt`/`dpkg` ativo ou se o perfil/plugin puder ser gravado por usuário não-root.
2. Salva manifesto de pacotes e cópia somente-root (`0700`/`0600`) de `/etc` em `/var/lib/hermes-atlas-evolution/system/<exec>/` (fora dos backups do Hermes; últimas 5 execuções mantidas).
3. Roda numa unidade systemd independente (`hermes-evolution-os-upgrade-<exec>`) com `--force-confold` e `NEEDRESTART_MODE=l` para que quedas de SSH ou reinício do gateway nunca corrompam o `dpkg`, conferindo os serviços ao final.
