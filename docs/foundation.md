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


## V0.7.0 — Núcleo de análise local (em desenvolvimento)

A V0.6.1 foi integrada à main e a CI pós-merge passou integralmente. A V0.7.0 inicia a primeira camada de inteligência local usando Ollama e o modelo padrão `qwen2.5-coder:3b`.

Escopo desta entrega:
- Classificação inicial em incidente, projeto, solicitação, informativo, notificação, administrativo ou ambíguo.
- Identificação de cliente apenas com evidência explícita; caso contrário, null.
- Identificação de necessidade de resposta.
- Resumo em português brasileiro.
- Uma chamada consolidada ao modelo por e-mail para limitar CPU/RAM.
- Execução assíncrona por RQ, com falha isolada da importação e recuperação de itens pendentes pelo Scheduler.
- Resultado validado por schema e persistido com versão de modelo e prompt.
- Idempotência por e-mail/modelo/versão do prompt.

A configuração `EMAIL_ANALYSIS_AUTO_ENQUEUE` habilita o agendamento automático (padrão true). A CI desabilita o agendamento em massa durante a POC de 100 arquivos e executa um teste de integração isolado do worker após carregar o modelo. Não representa a configuração padrão de produção.

Fora do escopo: geração de rascunhos, OpenAI, Outlook/Teams MCP, anexos, dashboard completo e retenção granular.

Metas preliminares de qualidade ainda não medidas: categoria correta >=85%; identificação de cliente >=90%; necessidade de resposta >=90% (com precisão/recall separados); fidelidade do resumo >=90%; validade estrutural 100%. A POC de avaliação deverá reservar 30 dos 100 e-mails para validação e registrar latência, RAM, CPU, versão do modelo e prompt.


## V0.8.0 — Inteligência de conversas (em desenvolvimento)

A V0.8.0 inicia a consolidação de mensagens em conversas, utilizando somente identificadores de thread fornecidos pela origem. JSON aceita `conversation_id`, `conversationId` e `thread_id`; EML aceita cabeçalhos de Conversation ID conhecidos. Mensagens sem identificador permanecem individuais e não são agrupadas por heurística.

A migration `0004` adiciona conversas, vínculo opcional em e-mails, dimensões configuráveis e valores sugeridos/manuais. Dimensões iniciais: cliente, projeto, sistema, prioridade, relevância e responsável, todas desabilitadas até seleção do usuário.

O resumo consolidado e as classificações são processados localmente via Ollama/RQ. Para respeitar a máquina limitada, a análise usa no máximo seis mensagens recentes, até 900 caracteres de corpo por mensagem, contexto 2048 e uma inferência consolidada por atualização da conversa. Correções manuais são preservadas quando a IA atualiza sugestões.

A V0.8.0 não sincroniza categorias com Outlook, não usa Outlook MCP, não chama OpenAI e não analisa anexos. Homologação funcional com e-mails profissionais reais ocorrerá apenas na V1.0.0.
