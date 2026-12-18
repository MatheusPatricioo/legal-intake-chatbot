# Legal Intake Chatbot

An AI agent that does the first triage of consumer and labor complaints. It asks what happened,
with which company and when, classifies the case, tells the legal deadline when there is one,
and saves everything for the legal team.

Built with Python, [Google ADK](https://adk.dev), FastAPI and SQLAlchemy. It runs for free on a
local model (Ollama) and switches to Gemini or Vertex AI by configuration.

> A study project. It gives no legal advice, and the deadlines it knows are only the ones in
> articles 26 and 49 of the Brazilian Consumer Code (CDC).

## How a message flows

```mermaid
flowchart LR
  P["Chat platform"] -- "POST /webhooks/messages" --> W["Webhook<br/>token, validation"]
  W --> A["AnswerMessage<br/>masks personal data,<br/>answers each message once"]
  A --> G["ADK agent"]
  G <--> M["Model<br/>Ollama or Gemini"]
  G -- "update_report" --> R["RegisterCase"]
  G -- "check_deadline" --> D["ClaimDeadline"]
  R --> DB[("SQLite or PostgreSQL<br/>cases, sessions, messages")]
```

## Layers

Dependencies point inwards: infrastructure → application → domain.

| Layer | What it does |
| --- | --- |
| `domain` | The rules, in plain Python: case categories, missing details, deadlines, personal data masking |
| `application` | The use cases (`AnswerMessage`, `RegisterCase`) and the ports they need |
| `infrastructure` | ADK agent and tools, webhook, database, logs, settings |
| `main.py` | Puts the concrete pieces together |

## Decisions

- **The model talks, the code decides.** The model writes down each detail it hears
  (`update_report`); the code knows which one is missing and saves the case once it is complete.
  Dates are computed by the code, and the conversation a tool may change comes from the session.
- **The agent cannot state what is not true.** In the first real tests the model said a case was
  registered without saving it, and made up legal deadlines. Now each reply is checked against
  the session: the model gets one chance to correct it, and then the message is not sent.
- **Tool calls written as text are executed.** Small models sometimes write the call in the
  message. An ADK after-model callback turns it into a real one.
- **Each message is answered once.** Chat platforms deliver a message again on a timeout, so
  the reply is stored by `message_id`.
- **Failures answer 503**, so the platform tries again, and a loop of tool calls is interrupted.
- **Personal data (LGPD).** CPF, phone and e-mail are masked before the model, the database and
  the logs. Names and addresses are not detected: the agent is told not to ask for them.

## Running

Needs Python 3.12 and [Ollama](https://ollama.com) with `ollama pull qwen2.5:7b`. On Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e . --group dev
Copy-Item .env.example .env      # then fill in WEBHOOK_TOKEN
uvicorn --factory legal_intake_chatbot.main:create_app --port 8080
```

In another terminal, `python demo/chat.py` opens a chat. Or call the webhook directly:

```shell
curl http://127.0.0.1:8080/webhooks/messages \
  -H "X-Webhook-Token: $WEBHOOK_TOKEN" -H "Content-Type: application/json" \
  -d '{"message_id": "1", "conversation_id": "chat-1", "text": "Meu voo foi cancelado"}'
```

To use Gemini, change `MODEL_NAME` and the credentials in `.env` (see `.env.example`).

## Quality

```shell
pytest                          # a scripted model, no network
ruff check . && mypy
python -m evals.run_triage_eval # the real model, about a minute and a half
```

The evaluation runs 15 example conversations and checks the saved category, the deadline told to
the consumer, and that nothing is saved when there is no case yet. With `qwen2.5:7b`:

| Version | Right |
| --- | --- |
| First version | 8/15 |
| Clearer tool descriptions, written tool calls recovered | 10/15 |
| Worked example in the instructions (discarded) | 5/15 |
| The code decides when the case is complete | 11/15 |
| Invented deadlines sent back to the tool | 12/15 |

In the three mistakes left the model failed to finish the triage, and no false reply went out. The same
examples guided the changes, so expect a little less on new conversations.

## Deploying to Cloud Run

The `Dockerfile` reads the port from `PORT` and runs without root. A deploy needs `DATABASE_URL`
pointing to PostgreSQL (Cloud SQL), because the container's disk is temporary, and a hosted
model, because there is no Ollama there. Keep `WEBHOOK_TOKEN` in Secret Manager. This has not
been deployed yet.

## Known limits

- The webhook answers only after the model does. Under real load, accept the message at once,
  put it in a queue and send the reply through the platform's API.
- The reply check looks for known phrases, so an unusual wording may escape it.
- Tables are created at startup. Use Alembic once a column has to change.
- The payload is generic. Each platform (ChatGuru, Typebot) needs a small adapter for its format.
