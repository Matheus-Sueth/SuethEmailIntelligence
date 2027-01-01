# Fundação técnica V0.6.0 e importação V0.6.1

Este repositório é público. Regras de negócio sensíveis, decisões de arquitetura e evidências de aceite são mantidas no [Notion](https://app.notion.com/p/447c06b213568120bcfcd6943138837b?pvs=204).

## Fundação V0.6.0

Implementados: projeto Python, endpoints FastAPI de liveness/readiness/dependências, página bilíngue de status, modelos SQLModel e primeira migration Alembic, worker Redis/RQ com serialização JSON, heartbeat APScheduler, seis serviços Compose, override opcional para GPU NVIDIA, health checks Docker, testes e CI.

## Importação inicial V0.6.1

Implementados: parsing EML com o pacote padrão `email`, parsing JSON como objeto ou lista, normalização de datas para UTC, normalização de remetente/destinatários, fallback HTML para texto, deduplicação por fingerprint SHA-256, limite de arquivo de 10 MiB, limite de 1.000 mensagens por JSON, modelo SQLModel `EmailRecord`, migration Alembic `0002` e endpoint de corpo bruto `POST /api/v1/imports?filename=...`.

Anexos são ignorados, não extraídos. Ainda não há conexão Outlook/MCP nem processamento por IA. O contrato JSON é intencionalmente simples e será ampliado após revisão de arquivos de exemplo.

## Limitações e pendências

- Os pesos do modelo devem ser baixados explicitamente no volume Ollama.
- A CI executa uma POC sintética de 100 arquivos individuais (50 EML e 50 JSON), confere 100 registros no MySQL, verifica deduplicação, recria os seis containers e confirma persistência MySQL/Redis, além de executar inferência local com Qwen2.5-Coder 3B. Essa massa sintética valida o caminho técnico, mas não substitui a avaliação com amostras representativas anonimizadas nem medições na máquina de destino.
- Ainda não há medições de desempenho no computador de destino.
- As faixas de dependências Python e tags de imagens Docker precisam de lock/digest pinning antes de uma release destinada a deployments externos reproduzíveis.
- O Docker Compose é orientado a localhost, não um serviço público multiusuário.
- Extração de anexos, Outlook MCP, classificação, sumarização, prompts de IA, rascunhos gerados, OpenAI, Teams MCP e dashboard ainda não estão implementados.
- A revisão de privacidade/segurança do conteúdo de e-mails armazenado permanece pendente.
