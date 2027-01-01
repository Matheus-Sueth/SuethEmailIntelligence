# Sueth Email Intelligence

[English](README.md) · [Documentação oficial no Notion](https://app.notion.com/p/447c06b213568120bcfcd6943138837b?pvs=204)

Aplicação local de inteligência de e-mail, inicialmente para um usuário. **A V0.6.0 estabeleceu a fundação técnica e a V0.6.1 adiciona a importação inicial de arquivos EML/JSON. A V0.7.0 adiciona classificação, resumo local, consulta paginada e reprocessamento manual. A V0.8.0 está em desenvolvimento com agrupamento de conversas, resumos consolidados e dimensões de classificação configuráveis.** A integração Outlook MCP e a homologação funcional com e-mails reais permanecem para avaliação/validação futura.

A importação recebe bytes de um arquivo por `POST /api/v1/imports?filename=mail.eml` (ou `.json`). O limite é 10 MiB por arquivo e 1.000 mensagens por JSON. A CI executa uma POC sintética de 100 arquivos (50 EML e 50 JSON), incluindo deduplicação e persistência após recriação dos containers. Anexos não são extraídos nesta versão.

## Stack

Python 3.12, FastAPI, SQLModel, Alembic, MySQL, Redis/RQ, APScheduler, Ollama e seis containers Docker Compose. O aplicativo, o worker e o scheduler compartilham o mesmo projeto Python. A interface mínima de status é server-side; Bootstrap, HTMX, Chart.js e SweetAlert2 serão incorporados na entrega de dashboard.

## Inicialização

1. Copie `.env.example` para `.env`. Configure senhas fortes e diferentes para MySQL.
2. Execute `docker compose up --build -d`.
3. Execute `docker compose exec ollama ollama pull qwen2.5-coder:3b` para baixar o modelo.
4. Acesse http://127.0.0.1:8000 e consulte `/health/live`, `/health/ready` e `/health/dependencies`.
5. Verifique logs com `docker compose logs -f app worker scheduler`.

A porta web é publicada somente em localhost. Redis, MySQL e Ollama ficam na rede Docker. A aplicação inicia mesmo antes do modelo ser baixado, pois a prontidão exige apenas MySQL e Redis.

GPU NVIDIA é opcional, mediante suporte do Docker/WSL2. Consulte `compose.gpu.yaml` e a documentação oficial do Ollama.

## Testes

```sh
python -m pip install -e ".[dev]"
ruff check .
pytest -q
```

A CI valida Python, Compose, os seis containers, migration, importação sintética, persistência MySQL/Redis após recriação dos containers e inferência local do modelo. Ainda é necessária homologação na máquina de destino e avaliação de desempenho com a configuração real.

O **Notion é a fonte de verdade** para regras de negócio, arquitetura, roadmap e evidências. Não publique e-mails, anexos, credenciais ou logs reais no GitHub. O MCP Outlook continua em investigação. OpenAI e rascunhos automáticos estão fora do MVP.

Licença MIT.
