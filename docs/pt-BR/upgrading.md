# Atualização e Migração

[English](../en-US/upgrading.md) · **Português (Brasil)** · [Español](../es/upgrading.md) · [Início da Documentação](README.md)

O Atlas Evolution nunca se atualiza sozinho e não abre conexões próprias de rede — toda atualização passa pelos comandos oficiais `plugins update` e `plugins install` do Hermes.

## 1. Atualize Todos os Perfis

```bash
# Confira versão instalada, commit SHA e pino --ref em todos os perfis
hermes -p default evolution update --list

# Atualize todos os perfis instalados (roda o comando do Hermes em cada perfil, este primeiro)
hermes -p default evolution update --all

# Ou a partir de um clone do repositório sem carregar o plugin
sh install.sh --all --yes --restart

# Reinicie o gateway uma vez para carregar o código novo em memória
hermes gateway restart
```

| Situação do perfil | O que `evolution update` faz |
|---|---|
| Instalado pelo catálogo do Hermes | Roda `hermes -p <perfil> plugins update hermes-atlas-evolution` (avança para o pino revisado do catálogo). |
| Instalado pelo GitHub | Roda `hermes -p <perfil> plugins update hermes-atlas-evolution` (faz fast-forward do ramo git). |
| Fixado com `--ref <sha>` | Alinha ao commit exato do perfil onde você rodou `evolution update` (`plugins install <url> --force --ref <sha>`) quando ambos vêm deste repositório; perfis já no mesmo commit são reconhecidos como atuais sem reinstalar. |
| Sem o plugin (com `--install-missing`) | Instala a mesma origem/commit que o perfil atual está rodando. |
| Symlink de desenvolvimento ou fork externo | Nunca é tocado. |

Atualizações desassistidas ficam a cargo do próprio Hermes quando você ativa `hermes -p <perfil> config set plugins.auto_apply true` ou usa **Atualizar todos** no Hermes Desktop / Dashboard.

---

## Atualizar para a `0.14.3`

Atualize todos os perfis e reinicie `hermes-gateway` (e `hermes-dashboard`, se separado) uma vez. **Nenhuma migração manual de banco ou configuração é necessária** — tabelas aditivas (`recovery_daily`) e colunas novas são criadas automaticamente ao abrir.

- **Ambiente zero-conflito limpo e `hermes doctor` 1.0:** Rode `hermes -p default evolution learn` e `hermes -p default evolution environment scan`. Propostas antigas de falsos positivos de `plugin_transform_overlap` (como guardas `BoolOp` em `atlas-token-cache`), vazamento de chaves de ferramentas em `custom_providers` e alertas antigos de `os_reboot_required` em perfis secundários são encerrados automaticamente.
- **Caminho quente sub-milissegundo e proteção de cache de prompt:** Lotes otimistas de `8 ms` sem savepoints, pré-aquecimento AST em background, leitura única `mode=ro` em `status`/`/snapshot` e ordenação determinística por `lesson.id` entram em vigor assim que o gateway reinicia.
- **Recuperações causais e taxas provisórias ao vivo:** As lições ativas passam a mostrar unidade explícita (`%/chamada` ou `/dia`) e progresso `medindo (...)` em **Evolution → Lições**, junto com o novo cartão das **5 partes do Índice de Evolução** na **Visão geral**.

## Versões Anteriores (`0.11.0` – `0.14.2`)

- **`0.14.2`:** Cessão cooperativa em `transform_tool_result`, análise AST por desfecho (`ok` vs `error`), proteção de builds `+local`, `drift_plugin_provenance`, crons semanais escalonados e documentação/Wiki trilingues.
- **`0.14.0`:** Adicionou `hermes evolution fleet`, `fleet auto on|off`, `fleet schedule`, orçamento de memória do gateway, explicações dos avisos do `agent.log` e `overlay_pins`.
- **`0.13.0`:** `mode` padrão passou de `auto` para `assist` (quem já definiu `mode: auto` mantém); zero consultas próprias de rede; limpeza de `HERMES_YOLO*` nos processos filhos.
- **`0.12.0`:** Adicionou `lesson_measure` (medição a partir da primeira leitura), `fleet_managed`, registro global `gateway-repair.json` e suporte ao lançador do Hermes `0.23.2+`.
- **`0.11.0`:** Removeu subcomandos legados `ops` / `tick` / notas da `0.1`. Histórico completo: [CHANGELOG.pt-BR.md](../../CHANGELOG.pt-BR.md).
