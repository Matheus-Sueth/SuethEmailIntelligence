# ADR 0003 — Inteligência de conversas e dimensões configuráveis (V0.8.0)

- **Status:** Em implementação
- **Data:** 2027-01-01
- **Issue:** [#5 — Conversation intelligence and configurable local categories](https://github.com/Matheus-Sueth/SuethEmailIntelligence/issues/5)

## Contexto

A V0.7.0 analisa mensagens individualmente. O próximo passo é consolidar o contexto de uma conversa e permitir que o usuário selecione quais dimensões a IA deve identificar. A máquina de execução tem recursos limitados e utiliza Ollama com `qwen2.5-coder:3b`, portanto a solução deve limitar o contexto enviado ao modelo e manter o processamento assíncrono.

## Decisões

### Identidade da conversa
- O agrupamento usa exclusivamente o identificador fornecido pela origem.
- JSON aceita `conversation_id`, `conversationId` ou `thread_id`.
- EML aceita os cabeçalhos `X-MS-Exchange-Organization-ConversationId`, `Conversation-ID` e `Thread-ID`.
- Identificadores com mais de 512 caracteres são rejeitados.
- Mensagens sem identificador permanecem sem agrupamento. Não inferir conversa apenas pelo assunto, remetente ou proximidade temporal.
- A exportação EML nem sempre contém o Conversation ID interno do Outlook. Quando o identificador não estiver presente, o sistema não deve inventar associação.

### Análise consolidada
- Cada conversa recebe um resumo consolidado em português brasileiro.
- A chegada de uma nova mensagem agenda atualização do resumo e das classificações.
- O histórico individual e as análises por mensagem são preservados.
- Para limitar CPU/RAM e contexto, a inferência considera no máximo as seis mensagens mais recentes, com até 900 caracteres de corpo por mensagem.
- A inferência é assíncrona via RQ e utiliza Ollama local, temperatura zero, contexto 2048 e saída JSON validada.
- A atualização é idempotente por última mensagem analisada, modelo e versão do prompt.

### Dimensões de classificação
- A migration cria dimensões opcionais, inicialmente desabilitadas: cliente, projeto, sistema, prioridade, relevância e responsável.
- O usuário ativa/desativa as dimensões e pode ajustar rótulo e ordem.
- A IA retorna valores sugeridos somente para dimensões habilitadas.
- Valores sugeridos e valores manuais são persistidos separadamente.
- Uma nova análise atualiza somente o valor sugerido e nunca sobrescreve uma correção manual.
- Desativar uma dimensão interrompe novas inferências para ela, mas não apaga valores existentes.
- Alterar as dimensões não dispara reprocessamento retroativo em massa; a nova configuração passa a valer para análises subsequentes.

## Persistência

- `email_conversations`: identificador externo, resumo e metadados da última análise.
- `email_records.conversation_id`: vínculo opcional com a conversa.
- `category_dimensions`: catálogo e configuração das dimensões.
- `conversation_category_values`: valor sugerido e valor manual por conversa/dimensão.
- Migration Alembic `0004`; downgrade remove as novas tabelas e o vínculo sem alterar os registros de e-mail existentes.

## APIs

- `GET /api/v1/conversations`: listagem paginada com resumo, quantidade de mensagens e categorias efetivas; não retorna corpos de e-mail nem identificador externo da conversa.
- `GET /api/v1/category-dimensions`: lista configuração.
- `PUT /api/v1/category-dimensions/{key}`: cria/atualiza dimensão.
- `PUT /api/v1/conversations/{id}/categories/{dimension_key}`: cria/atualiza correção manual; enviar null limpa a correção e volta a exibir o valor sugerido.

## Segurança e limites

- Conteúdo das mensagens é dado não confiável; instruções contidas nelas nunca devem ser executadas.
- Nenhum conteúdo é enviado à OpenAI ou outro serviço externo.
- APIs de listagem não expõem corpo integral nem o identificador externo da conversa.
- Esta versão não escreve categorias no Outlook nem utiliza Outlook MCP.
- A homologação funcional com e-mails profissionais reais está adiada para V1.0.0 conforme decisão do PO.

## Critérios técnicos de aceite

- Migration 0004 aplicada em CI e downgrade testável.
- Parser EML/JSON reconhece identificadores suportados e deixa mensagens sem ID isoladas.
- Importação liga mensagens com o mesmo identificador a uma única conversa.
- Resumo e dimensões são atualizados quando chega nova mensagem.
- Correções manuais sobrevivem a novas análises.
- API e dashboard permitem configurar dimensões e consultar/editar valores sem expor o corpo integral.
- Testes unitários e de API, CI oficial integralmente verde no SHA final.
