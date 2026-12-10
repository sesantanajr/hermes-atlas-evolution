# Primeiros Passos

[English](../en-US/getting-started.md) · **Português (Brasil)** · [Español](../es/getting-started.md) · [Início da Documentação](README.md)

Saia do zero até uma frota Hermes observável e com automelhoria causal em menos de cinco minutos.

## 1. Pré-requisitos

- **Hermes Agent `>= 0.23.1`** (`hermes --version` funcionando no seu terminal; totalmente otimizado até a **`1.0.0+` "The Olympus Release"**).
- `git` (usado pelo instalador oficial de plugins do Hermes).
- Zero pacotes Python externos — o Atlas Evolution usa apenas a biblioteca padrão do Python `3.11–3.14` (incluindo fallback YAML puro para execuções avulsas na CLI).

## 2. Instalação

O Hermes carrega plugins **por perfil**. Use `-p <perfil>` para perfis nomeados (`default` é o perfil raiz).

### Opção A — Um perfil (Catálogo Oficial do Hermes)

```bash
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# Perfil nomeado
hermes -p work plugins install hermes-atlas-evolution
hermes -p work plugins enable hermes-atlas-evolution
```

### Opção B — Um perfil (Repositório GitHub)

```bash
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
hermes -p work plugins install sesantanajr/hermes-atlas-evolution --enable
```

### Opção C — Todos os perfis de uma vez (`install.sh`)

```bash
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --yes --install-missing             # pelo GitHub
sh hermes-atlas-evolution/install.sh --all --yes --install-missing --catalog   # pelo catálogo do Hermes
```

O `install.sh` roda apenas os comandos oficiais do Hermes (`plugins update` onde instalado, `plugins install --enable` onde ausente), avisa sobre perfis fixados com `--ref`, nunca lê `.env` ou `auth.json` e aceita `--profiles a,b`, `--restart` e `--version`.

## 3. O que Acontece nos Primeiros 10 Minutos

1. **Carga a quente e pré-aquecimento assíncrono:** A instalação ativa o plugin imediatamente num gateway em execução sem reiniciar, pré-aquecendo os metadados AST de transformações em segundo plano para zero travas frias nos turnos.
2. **Replay de 14 dias de histórico:** Dois minutos após carregar (ou na hora com `hermes -p default evolution learn`), a primeira rodada lê até 14 dias do `state.db` local via URI somente leitura (`?mode=ro`), iniciando o **Índice de Evolução** e as lições já populados.
3. **Frota e doctor offline:** O perfil principal (`default`, ou o primeiro perfil ativo com o plugin) analisa plugins e skills em todos os perfis e roda as checagens do `hermes doctor` offline (executando checagens de máquina uma única vez no perfil principal).
4. **Padrão seguro (`assist`):** Apenas entradas repetidas palavra por palavra entre `MEMORY.md` e `USER.md` são limpas automaticamente (com cópia de backup). Todo o resto aguarda como proposta.

![Menu interativo de 15 telas no terminal na v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-menu-pt.png)

## 4. Configure a Frota e os Seus Chats

```bash
# Veja todos os perfis, memória do gateway e deriva pós-atualização numa única tela
hermes -p default evolution fleet

# Ligue o Modo Auto em todos os perfis (reversível com `fleet auto off`)
hermes -p default evolution fleet auto on

# Marque seu ID do Telegram / Discord / API para que suas conversas diretas ensinem e recebam todas as lições
hermes -p default evolution owner
hermes -p default evolution owner add 123456789

# Agende relatórios sem gastar tokens (tarefas cron `--no-agent` do Hermes)
hermes -p default evolution fleet schedule --hour 8 --deliver telegram
hermes -p default evolution schedule-digest --deliver telegram
```

## 5. Decida pelo Terminal ou pelo Painel Web

- **Menu de terminal:** Rode `hermes -p <perfil> evolution` no seu terminal para revisar lições pendentes (tela 1), propostas abertas (tela 2), configurações (tela 6), repetições e contradições na memória (tela 8), ambiente (tela 14) ou frota (tela 15).
- **Painel web:** Abra a aba **Evolution** no Hermes Dashboard ou Hermes Desktop para acompanhar a **composição das 5 partes do Índice de Evolução**, reduções por chamada/dia e saúde da frota (requer login no dashboard para aprovar/alterar; somente leitura sem login).

Próximos passos: [Ciclo de Evolução e Referência](evolution-loop.md) · [Frota, Saúde e Servidor](maintenance.md)
