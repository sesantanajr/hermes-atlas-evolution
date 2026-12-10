# Documentação do Atlas Evolution

[English](../en-US/README.md) · **Português (Brasil)** · [Español](../es/README.md) · [README do Projeto](../../README.pt-BR.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos)

Documentação moderna, enxuta e direta para o **Atlas Evolution `0.14.3`** (`hermes-atlas-evolution`) — automelhoria causal, observabilidade sub-milissegundo da frota multiperfil, coexistência zero-conflito, detecção de deriva pós-atualização e cuidado reversível para o **Hermes Agent (`0.23.1` – `1.0.0+`)**.

![Visão Geral do painel na v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-overview-pt.png)

## Comece por Aqui

| Guia | Quando ler |
|---|---|
| [Primeiros Passos](getting-started.md) | Instalar num perfil ou na frota inteira, rodar a primeira passada, marcar quem é você nos chats e ligar o Modo Auto. |
| [Atualização e Migração](upgrading.md) | Atualizar todos os perfis (`evolution update`, `install.sh`, commits fixados `--ref`, builds `+local`) e conferir as novidades da `0.14.3`. |
| [Solução de Problemas](troubleshooting.md) | Consulta rápida sintoma → causa → comando para reinício do gateway, commits fixados, painel somente leitura e Proteção do Hermes. |

## Arquitetura e Referência

| Guia | O que cobre |
|---|---|
| [Ciclo de Evolução e Referência](evolution-loop.md) | Recuperações causais, 14 padrões fixos, refletor em quarentena, ordem determinística para cache de prompt, avaliação estatística e provisória (`%/chamada` vs `/dia`), Índice de Evolução em 5 partes (`0–100`), modos, comandos e configurações. |
| [Frota, Saúde e Servidor](maintenance.md) | Visão unificada da frota, memória do gateway vs. orçamento de cache, deriva pós-atualização (`overlay_pins`, stashes, vínculo `.git`), drenagem educada (`polite drain`), `hermes doctor` 1.0 offline diário, reparo do gateway compatível com OverlayFS e `apt` no Debian/Ubuntu. |
| [Integração com o Hermes e Zero-Conflito](hermes-integration.md) | Hooks registrados, lotes WAL otimistas de `8 ms`, pré-aquecimento AST em background, linhagem multiplex (`profile_routes` e `auto_resume`), scanner AST de 51 hooks, painel web e Proteção do Hermes reforçada. |

## Governança e Histórico

- [CHANGELOG.pt-BR.md](../../CHANGELOG.pt-BR.md) · [SECURITY.md](../../SECURITY.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md)
