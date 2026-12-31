# Security baseline / Linha de base de segurança

- Public repository; never commit real email content, attachments, tokens, databases, dumps or production logs.
- Copy .env.example to .env, set unique random database passwords and keep it local.
- Do not publish database, Redis, Ollama ports; the web port is bound to 127.0.0.1.
- Queue jobs use RQ JSON serialization rather than accepting untrusted pickled payloads. Do not allow arbitrary job functions from user input.
- The only scheduler job in V0.6.0 is an infrastructure heartbeat. No access to Outlook.
- The application is single-user/local; localhost binding is not an authorization mechanism. Do not expose this prototype publicly.
- The model stays local in the MVP; external OpenAI support belongs to a later version.
- Notion stores technical decisions, not raw confidential email data.
