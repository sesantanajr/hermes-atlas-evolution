# Documentação do Atlas Evolution

[English](../en-US/README.md) · **Português (Brasil)** · [Español](../es/README.md) · [README do Projeto](../../README.pt-BR.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos)

Documentação enxuta, moderna e direta para o **Atlas Evolution `0.14.2`** (`hermes-atlas-evolution`) — automelhoria zero-conflito, observabilidade multiperfil da frota, detecção de deriva pós-atualização e cuidado reversível para o Hermes Agent.

![Visão Geral do painel na v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-overview-pt.png)

## Comece por Aqui

| Guia | Quando ler |
|---|---|
| [Primeiros Passos](getting-started.md) | Instalar num perfil ou na frota inteira, rodar a primeira passada, marcar quem é você nos chats e ligar o Modo Auto. |
| [Atualização e Migração](upgrading.md) | Atualizar todos os perfis (`evolution update`, `install.sh`, commits fixados `--ref`, builds `+local`) e conferir novidades da `0.14.2`. |
| [Solução de Problemas](troubleshooting.md) | Consulta rápida sintoma → causa → comando para reinício do gateway, commits fixados, painel somente leitura e Proteção do Hermes. |

## Arquitetura e Referência

| Guia | O que cobre |
|---|---|
| [Ciclo de Evolução e Referência](evolution-loop.md) | Sinais, 14 padrões fixos, refletor em quarentena, medição estatística, Índice de Evolução justo (`0–100`), modos, todos os comandos e configurações. |
| [Frota, Saúde e Servidor](maintenance.md) | Visão unificada da frota, memória do gateway vs. orçamento de cache, deriva pós-atualização (`overlay_pins`, stashes, vínculo `.git`), `hermes doctor` offline diário, reparo do gateway e `apt` no Debian/Ubuntu. |
| [Integração com o Hermes e Zero-Conflito](hermes-integration.md) | Hooks registrados, orçamentos SQLite (`35 ms` / `250 ms ro`), cessão cooperativa em `transform_tool_result`, analisador AST por desfecho, painel web e Proteção do Hermes. |

## Governança e Histórico

- [CHANGELOG.pt-BR.md](../../CHANGELOG.pt-BR.md) · [SECURITY.md](../../SECURITY.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md)
