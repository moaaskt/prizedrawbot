<p align="center">
  <h1 align="center">🤖 prizedrawbot 1.0</h1>
  <p align="center">
    Automação resiliente de comentários no Instagram Web via Chrome DevTools Protocol
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12"/>
  <img src="https://img.shields.io/badge/Playwright-1.40+-2EAD33?logo=playwright&logoColor=white" alt="Playwright"/>
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker"/>
  <img src="https://img.shields.io/badge/OS-Linux%20%7C%20Pop!__OS-48B9C7?logo=pop!_os&logoColor=white" alt="Pop!_OS"/>
  <img src="https://img.shields.io/badge/License-MIT-yellow?logo=opensourceinitiative&logoColor=white" alt="MIT License"/>
</p>

---

## 📋 Sobre o Projeto

O **prizedrawbot* é uma ferramenta de automação em Python que processa lotes de comentários em publicações do Instagram Web de forma controlada e resiliente. Ele se conecta a uma instância real do Google Chrome já aberta na sua máquina via **CDP (Chrome DevTools Protocol)**, reaproveitando sessões de login existentes sem expor credenciais.

Projetado para rodar em ambiente conteinerizado via **Docker Compose** com `network_mode: "host"`, o bot mantém persistência de estado entre execuções e implementa validação ativa pós-envio para evitar falsos positivos.

---

## ✨ Recursos Principais

| Recurso | Descrição |
|---|---|
| **🔗 Conexão CDP Transparente** | Controla o navegador do sistema via `connect_over_cdp`, mantendo logins, cookies e dados de sessão ativos sem expor credenciais. |
| **💾 Persistência Anti-Duplicidade** | Salva cada lote confirmado em `ja_comentados.txt` em tempo real. Execuções futuras continuam exatamente de onde pararam. |
| **🛡️ Validação Anti-Falso-Positivo** | Monitora a limpeza do `textarea` pela SPA do Instagram e detecta modais de bloqueio/erro (`div[role="dialog"]`, `div[role="alert"]`) antes de confirmar o lote. |
| **⌨️ Digitação Humanizada** | Simula digitação caractere a caractere com delay aleatório entre 60ms e 150ms, com rate limiting de 45–90s entre lotes. |
| **⚙️ Arquitetura Desacoplada** | Campanhas, URLs e listas de usuários são gerenciadas externamente via `config.json`. O código não precisa ser alterado entre execuções. |
| **🐳 Conteinerização Pronta** | Execução isolada em Docker sem poluir o ambiente local com dependências Python. |

---

## 📁 Estrutura do Repositório

```
scrapbot/
├── bot_sorteio.py          # Script principal de automação
├── config.json             # Configuração da campanha (URL, IDs, endpoint CDP)
├── ja_comentados.txt       # Memória de estado (IDs já processados) ← .gitignore
├── requirements.txt        # Dependências Python (playwright>=1.40.0)
├── Dockerfile              # Imagem Python 3.12-slim com Playwright
├── docker-compose.yml      # Orquestração com network_mode: "host"
├── .gitignore              # Exclui .venv, perfis de navegador e estado local
├── perfil_instagram/       # Dados de sessão do Chrome ← .gitignore
└── README.md
```

---

## 📌 Pré-requisitos

| Dependência | Versão Mínima | Finalidade |
|---|---|---|
| **Google Chrome** | Qualquer versão estável | Navegador controlado via CDP |
| **Docker** | 20.10+ | Conteinerização do bot |
| **Docker Compose** | v2+ | Orquestração do container |
| **Python** *(somente para execução nativa)* | 3.12+ | Runtime do script |

> **Nota:** O Playwright é utilizado exclusivamente como cliente CDP para se conectar ao Chrome existente. Nenhum navegador headless é instalado dentro do container.

---

## 🚀 Como Usar

### Passo 1 — Iniciar o Chrome no Modo de Depuração

Feche **todas** as janelas do Chrome e inicie uma instância isolada com a porta CDP aberta:

```bash
google-chrome \
  --remote-debugging-port=9222 \
  --user-data-dir="./perfil_instagram"
```

> Navegue até o Instagram na janela que abrir e **confirme que a sua conta está logada**.

---

### Passo 2 — Configurar a Campanha (`config.json`)

Edite o arquivo `config.json` na raiz do projeto com a URL do post alvo e a lista de usernames:

```json
{
  "url_publicacao": "https://www.instagram.com/p/CODIGO_DO_POST/",
  "chrome_cdp_url": "http://localhost:9222",
  "ids_oficiais": [
    "usuario_1",
    "usuario_2",
    "usuario_3"
  ]
}
```

| Chave | Descrição |
|---|---|
| `url_publicacao` | URL completa da publicação do Instagram onde os comentários serão postados. |
| `chrome_cdp_url` | Endereço do endpoint CDP do Chrome. Manter `http://localhost:9222` para execuções locais e Docker com rede host. |
| `ids_oficiais` | Array de usernames do Instagram (sem o `@`). O bot adicionará o `@` automaticamente durante a formatação dos lotes. |

---

### Passo 3 — Executar

#### Opção A: Via Docker (Recomendado)

```bash
# Build + execução interativa (com acesso ao stdin para o ENTER de confirmação)
docker compose run --rm scrapbot
```

Ou, para ver os logs em tempo real sem interação:

```bash
docker compose up --build
```

#### Opção B: Execução Nativa (sem Docker)

```bash
# Criar e ativar o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instalar dependências
pip install -r requirements.txt

# Executar
python bot_sorteio.py
```

---

## 🧠 Memória e Controle de Fluxo

### Persistência de Estado

O bot mantém um arquivo `ja_comentados.txt` que funciona como memória persistente. A cada lote **confirmado com sucesso** pela validação pós-envio, os usernames são adicionados ao arquivo. Em uma nova execução, o bot carrega esse arquivo e **pula automaticamente** todos os IDs já processados.

```
# ja_comentados.txt (gerado automaticamente)
usuario_1
usuario_2
usuario_3
...
```

### Pause / Resume

- **Para pausar:** pressione `Ctrl + C` no terminal a qualquer momento. O progresso já salvo em `ja_comentados.txt` é mantido.
- **Para retomar:** execute o bot novamente. Ele lerá o arquivo de memória e continuará do próximo lote pendente.
- **Para resetar:** delete o arquivo `ja_comentados.txt` e o bot reprocessará todos os IDs do `config.json` desde o início.

### Validação Pós-Envio

O bot **não** marca um lote como enviado imediatamente após clicar em "Postar". Ele aguarda até **8 segundos** verificando duas condições em paralelo:

1. **O `textarea` foi limpo pela SPA do Instagram?** — Indicativo de aceitação do comentário.
2. **Existe algum modal/alerta de erro visível na tela?** — Busca em `div[role="dialog"]` e `div[role="alert"]` por padrões como *"não foi possível"*, *"action blocked"*, *"try again"*, etc.

Se qualquer erro for detectado **ou** o input não for limpo dentro do tempo limite, o lote retorna `False` e os IDs **não são salvos**, permanecendo pendentes para a próxima execução.

---

## ⚠️ Isenção de Responsabilidade

> **Este projeto é disponibilizado exclusivamente para fins educacionais e de estudo sobre automação de navegadores.**
>
> A utilização de bots e ferramentas de automação no Instagram viola os [Termos de Uso](https://help.instagram.com/581066165581870) da plataforma e pode resultar em restrições temporárias ou permanentes na sua conta, incluindo bloqueio, shadowban ou suspensão definitiva.
>
> Os autores e contribuidores deste repositório **não se responsabilizam** por qualquer consequência decorrente do uso desta ferramenta, incluindo, mas não limitado a:
> - Bloqueio ou suspensão de contas do Instagram.
> - Perda de dados ou acesso.
> - Violação de termos de serviço de terceiros.
>
> **Use por sua conta e risco.** Ao utilizar este software, você declara estar ciente dos riscos envolvidos e assume total responsabilidade pelas suas ações.

---

## 📄 Licença

Distribuído sob a licença **MIT**. Consulte o arquivo `LICENSE` para mais informações.
