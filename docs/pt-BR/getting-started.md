# Primeiros Passos

[English](../en-US/getting-started.md) · **Português (Brasil)** · [Español](../es/getting-started.md) · [Início da Documentação](README.md)

Do zero a uma frota Hermes observável e em evolução contínua em menos de cinco minutos.

## 1. Pré-requisitos

- **Hermes Agent `>= 0.23.1`** (`hermes --version` funcionando no terminal; validado até a `0.23.6`).
- `git` (usado pelo instalador oficial de plugins do Hermes).
- Nenhuma dependência Python adicional — usa exclusivamente a biblioteca padrão do Python `3.11–3.14`.

## 2. Instalação

O Hermes carrega plugins **por perfil**. Use `-p <perfil>` nos perfis nomeados (`default` é o perfil raiz).

### Opção A — Um perfil (Catálogo de Plugins do Hermes)

```bash
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# Perfil nomeado
hermes -p trabalho plugins install hermes-atlas-evolution
hermes -p trabalho plugins enable hermes-atlas-evolution
```

### Opção B — Um perfil (Direto do GitHub)

```bash
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
hermes -p trabalho plugins install sesantanajr/hermes-atlas-evolution --enable
```

### Opção C — Todos os perfis de uma vez (`install.sh`)

```bash
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --yes --install-missing             # pelo GitHub
sh hermes-atlas-evolution/install.sh --all --yes --install-missing --catalog   # pelo catálogo do Hermes
```

O `install.sh` executa apenas comandos oficiais do Hermes (`plugins update` onde já existe, `plugins install --enable` onde falta), preserva cópias fixadas com `--ref` mostrando o comando exato, nunca toca em `.env` ou `auth.json`, e aceita `--profiles a,b`, `--restart` e `--version`.

## 3. O que Acontece nos Primeiros 10 Minutos

1. **Carga a quente:** Instalar ativa o plugin num gateway em execução sem precisar reiniciar.
2. **Releitura de 14 dias:** Dois minutos após carregar (ou na hora com `hermes -p default evolution learn`), a primeira rodada lê até 14 dias do `state.db` em modo somente leitura para que o **Índice de Evolução** e as lições não comecem do zero.
3. **Frota e doctor offline:** O perfil líder (`default`, ou o primeiro perfil ativo com o plugin) analisa plugins e skills de todos os perfis e roda as checagens do `hermes doctor` sem usar a rede.
4. **Padrão seguro (`assist`):** Sozinho, remove apenas linhas idênticas palavra por palavra entre `MEMORY.md` e `USER.md` (guardando cópia antes). Todo o resto aguarda você como proposta.

![Menu interativo de 15 telas no terminal na v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-menu-pt.png)

## 4. Configure a Frota e os Seus Chats

```bash
# Veja todos os perfis, memória do gateway e deriva pós-atualização numa tela só
hermes -p default evolution fleet

# Ligue o Modo Auto em todos os perfis (reversível com `fleet auto off`)
hermes -p default evolution fleet auto on

# Marque seu ID do Telegram / Discord / API para suas conversas diretas ensinarem e receberem todas as lições
hermes -p default evolution owner
hermes -p default evolution owner add 123456789

# Agende relatórios sem agente e sem gastar tokens (cron `--no-agent` do Hermes)
hermes -p default evolution fleet schedule --hour 8 --deliver telegram
hermes -p default evolution schedule-digest --deliver telegram
```

## 5. Decida pelo Terminal ou pelo Painel Web

- **Menu do terminal:** Rode `hermes -p <perfil> evolution` no seu próprio terminal para revisar lições pendentes (opção 1), propostas abertas (opção 2), configurações (opção 6), ambiente (opção 14) ou frota (opção 15).
- **Painel web:** Abra a aba **Evolution** no Hermes Dashboard ou Hermes Desktop (exige login no painel para aprovar ou salvar ajustes; sem login fica somente leitura).

Próximos passos: [Ciclo de Evolução e Referência](evolution-loop.md) · [Frota, Saúde e Servidor](maintenance.md)
