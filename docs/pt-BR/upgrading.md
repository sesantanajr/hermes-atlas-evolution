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
| Fixado com `--ref <sha>` | Alinha ao commit exato do perfil onde você rodou `evolution update` (`plugins install <url> --force --ref <sha>`) quando ambos vêm deste repositório; na `0.14.2`, perfis já no mesmo commit são reconhecidos como atuais sem reinstalar. |
| Sem o plugin (com `--install-missing`) | Instala a mesma origem/commit que o perfil atual está rodando. |
| Symlink de desenvolvimento ou fork externo | Nunca é tocado. |

Atualizações desassistidas ficam a cargo do próprio Hermes quando você ativa `hermes -p <perfil> config set plugins.auto_apply true` ou usa **Atualizar todos** no Hermes Desktop / Dashboard.

---

## Atualizar para a `0.14.2`

Atualize todos os perfis e reinicie `hermes-gateway` e `hermes-dashboard` uma vez. **Nenhuma migração manual é necessária.**

- **Runtime zero-conflito e limpeza automática de falsos positivos:** Rode `hermes -p default evolution environment scan` (ou aguarde a próxima rodada horária) — propostas antigas de falsos conflitos (`plugin_hints_overlap` contra plugins só de sucesso, `plugin_transform_overlap` falsos em caches de leitura, loops em perfis fixados e sobrescrita de builds `+local`) são encerradas automaticamente.
- **Orçamentos sub-milissegundo no SQLite:** Timeouts de `35 ms` nos ganchos, `250 ms` `mode=ro` no prompt e isolamento do `p50`/`p95` do gateway entram em vigor assim que o gateway reinicia.
- **Novidades no painel web:** Recarregue o navegador para usar as barras de busca instantânea em **Lições** e **Propostas** e o editor de `overlay_pins` em **Configurações**.

## Versões Anteriores (`0.11.0` – `0.14.0`)

- **`0.14.0`:** Adicionou `hermes evolution fleet`, `fleet auto on|off`, `fleet schedule`, orçamento de memória do gateway, explicações dos avisos do `agent.log`, `overlay_pins` e detecção de lançadores customizados do gateway.
- **`0.13.0`:** `mode` padrão passou de `auto` para `assist` (quem já definiu `mode: auto` mantém); zero consultas próprias de rede; limpeza de `HERMES_YOLO*` nos processos filhos.
- **`0.12.0`:** Adicionou `lesson_measure` (medição a partir da primeira leitura), `fleet_managed`, registro global `gateway-repair.json` e suporte ao lançador do Hermes `0.23.2+`.
- **`0.11.0`:** Removeu subcomandos legados `ops` / `tick` / notas da `0.1` (`status` mostra como exportar notas antigas se existirem). Histórico completo: [CHANGELOG.pt-BR.md](../../CHANGELOG.pt-BR.md).
