# Legal Intake Chatbot

[![CI](https://github.com/MatheusPatricioo/legal-intake-chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/MatheusPatricioo/legal-intake-chatbot/actions/workflows/ci.yml)

An AI agent that does the first triage of consumer and labor complaints, in Portuguese. It asks
what happened, with which company and when, classifies the case, tells the legal deadline and the
documents to gather, and hands everything to the right partner lawyer.

![A consumer case, a labor case, and what the lawyers receive](docs/demo.gif)

*A real run with a 7B model on a home GPU. Only the waiting times were shortened. The CPF typed in
the first message is fake, and it never reaches the model, the database or the logs.*

**The idea behind it: the model talks, the code decides.** A language model is good at
understanding "fui demitido e não me pagaram" and bad at dates, rules and saying only what is
true. So the model reads and writes, and plain, tested Python does the rest.

> A study project inspired by the intake of legal tech companies, and not linked to any of them.
> It gives no legal advice.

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
  R -- "outbound webhook" --> L["Partner lawyer<br/>consumer or labor"]
  G --> C["Reply check<br/>blocks what is not true"]
  C --> W
```

## Concepts, and how this project uses them

### Python service

**What it is.** A program that stays running and answers requests from other systems.

**Here.** FastAPI receives the messages, and [`main.py`](src/legal_intake_chatbot/main.py) puts the
pieces together. The rules are plain Python, with no framework, so they are easy to test.

### AI agent with tool calling (Google ADK)

**What it is.** A model alone only writes text. An agent also has tools: functions of our code that
it may ask to run. The model chooses the tool and its arguments, and our code does the work. ADK is
Google's library that runs this loop and keeps the conversation.

**Here.** There are two tools, in [`intake_tools.py`](src/legal_intake_chatbot/infrastructure/intake_tools.py):
`update_report` writes down what the person told, and `check_deadline` computes a legal deadline.
The agent is in [`adk_intake_agent.py`](src/legal_intake_chatbot/infrastructure/adk_intake_agent.py).

### Structured output

**What it is.** Making the model answer in a fixed JSON format instead of free text.

**Here.** The small model often forgot to call the tool. Until the case is saved, its first answer to
each message must be the report as JSON, and the code turns that into the tool call:
[`model_callbacks.py`](src/legal_intake_chatbot/infrastructure/model_callbacks.py).

### Guardrails

**What it is.** Checks in code between the model and the person, because a model can sound sure and
be wrong.

**Here.** [`reply_check.py`](src/legal_intake_chatbot/infrastructure/reply_check.py) stops a reply that
says a case was saved when it was not, or that invents a deadline.

### Evaluating the model

**What it is.** Normal tests check code, which always gives the same answer. An evaluation runs the
real model on example conversations and counts how many it gets right.

**Here.** [`evals/`](evals) has 32 conversations with the expected result. It shows whether a change
helped or hurt. The numbers are [below](#evaluation).

### Open-source model, self-hosted

**What it is.** Running the model on your own machine instead of paying for an API. The data stays
at home and it is free, but the model is smaller and makes more mistakes.

**Here.** `qwen2.5:7b` runs on Ollama. Changing `MODEL_NAME` switches to Gemini.
*Not done yet: a run with Gemini or Vertex AI.*

### REST, webhooks and JSON

**What it is.** With a REST API, one system asks another for something. With a webhook, the other
system warns you when something happens. Both usually carry JSON.

**Here.** The chat platform calls our webhook for each message, and we call the partner lawyer's
webhook for each finished case. `GET /cases` lists them. See
[`webhook_api.py`](src/legal_intake_chatbot/infrastructure/webhook_api.py) and
[`partner_lawyer_webhook.py`](src/legal_intake_chatbot/infrastructure/partner_lawyer_webhook.py).
A repeated message gets the same reply, because platforms send again after a timeout.
*Not done yet: an adapter for a real platform, such as ChatGuru or Typebot.*

### Relational database (SQL)

**What it is.** Data in tables, with keys that keep it consistent and indexes that make searches fast.

**Here.** One table has a case per conversation, with an index on the category, and another has the
answered messages: [`sql_database.py`](src/legal_intake_chatbot/infrastructure/sql_database.py). It runs on
SQLite. *Not done yet: a run with PostgreSQL, and migrations.*

### Personal data (LGPD)

**What it is.** The Brazilian data protection law. In practice: collect only what you need, and
protect it.

**Here.** CPF, phone and e-mail are masked before the model, the database and the logs:
[`personal_data.py`](src/legal_intake_chatbot/domain/personal_data.py). The bot never asks for them.
*Not done yet: names and addresses are not detected, and nothing deletes old data.*

### Docker and Google Cloud

**What it is.** Docker packs the program with everything it needs. Cloud Run runs that package and
starts more copies when there is more traffic. Cloud SQL is the managed database.

**Here.** The [`Dockerfile`](Dockerfile) reads the port from `PORT` and does not run as root, as Cloud
Run expects. *Not done yet: building the image and deploying it.*

### Safe changes: branches, pull requests and CI

**What it is.** Each change is made apart from the main code, and automatic checks run before it
gets in.

**Here.** The [CI](.github/workflows/ci.yml) runs tests, types, lint and security scans on each
[pull request](https://github.com/MatheusPatricioo/legal-intake-chatbot/pulls?q=is%3Apr). Settings and
secrets come from environment variables, never from the code.

## Layers

Dependencies point inwards: infrastructure → application → domain.

| Layer | What it does |
| --- | --- |
| `domain` | The rules, in plain Python: case categories and areas, missing details, deadlines, documents, personal data masking |
| `application` | The use cases (`AnswerMessage`, `RegisterCase`) and the ports they need |
| `infrastructure` | ADK agent and tools, webhooks, database, logs, settings |
| `main.py` | Puts the concrete pieces together |

The ports are what make the tests fast: a scripted model replaces the real one, and the real ADK
agent, tools and session run around it.

## What it triages

| Area | Cases |
| --- | --- |
| Consumer | Undue credit listing, improper charge, bank abuse, abusive collection, defective product, undelivered order, flight problem |
| Labor | Unpaid severance, unpaid wages or overtime, unregistered work, unsafe work, harassment |

Deadlines it knows, always computed by the code:

| Situation | Deadline | Source |
| --- | --- | --- |
| Return of an online purchase | 7 days | Consumer Code (CDC), art. 49 |
| Defect in a non-durable product | 30 days | CDC, art. 26, I |
| Defect in a durable product | 90 days | CDC, art. 26, II |
| Labor lawsuit after leaving the job | 2 years | Constitution, art. 7, XXIX |

## What went wrong, and what I did

Each rule below exists because the real model did the opposite in a test.

- **It chatted and forgot to write the case down.** Asking harder in the prompt only moved the
  failures around. Now, until the case is saved, the first answer to every message must follow
  a JSON schema, which a callback turns into the tool call. This took the evaluation from 15 to
  20 of 22.
- **It said "your case is registered" without saving it.** Each reply is checked against the
  session. The model gets one chance to correct itself, and a false reply is never sent.
- **It invented a legal deadline** ("30 days", when the law gives two years). The code now reads
  the date, computes the deadline and writes that sentence itself. A vague date gives no deadline.
- **It could not be trusted to know when a case is complete.** The code knows which detail is
  missing and saves the case when there is none.

Other decisions:

- **Each message is answered once.** Chat platforms deliver a message again on a timeout, so the
  reply is stored by `message_id`.
- **The case is saved before the handoff.** If the partner's system is down, the case is kept and
  the failure is logged.
- **Failures answer 503**, so the platform tries again, and a loop of tool calls is interrupted.

## Evaluation

```shell
python -m evals.run_triage_eval                                        # 22 conversations
python -m evals.run_triage_eval --examples evals/unseen_examples.json  # 10 more
```

Each conversation runs on the real model. It checks the saved category, the deadline told to the
person, and that nothing is saved when there is no case yet. With `qwen2.5:7b`, on the 22:

| Version | Right |
| --- | --- |
| Model free to choose when to call a tool | 17/22 |
| Missing details repeated in the instructions (discarded) | 15/22 |
| Report required by a JSON schema | 20/22 |
| Date read and deadline written by the code | 21/22 |

The mistake left is an insurance forced together with a loan, saved as an improper charge instead
of bank abuse: the right area, the wrong category.

Those 22 guided the changes, so they flatter the result. The other 10 were written afterwards, and
the first run got **9/10**. The miss was an invented deadline, which led to the last line of the
table; they now pass 10/10, but that second number is no longer a surprise test.

## Running

Needs Python 3.12 and [Ollama](https://ollama.com) with `ollama pull qwen2.5:7b`. On Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e . --group dev
Copy-Item .env.example .env      # then fill in WEBHOOK_TOKEN
uvicorn --factory legal_intake_chatbot.main:create_app --port 8080
```

In another terminal, `python demo/chat.py` opens a chat. Or call the API directly:

```shell
curl http://127.0.0.1:8080/webhooks/messages \
  -H "X-Webhook-Token: $WEBHOOK_TOKEN" -H "Content-Type: application/json" \
  -d '{"message_id": "1", "conversation_id": "chat-1", "text": "Meu voo foi cancelado"}'

curl "http://127.0.0.1:8080/cases?area=labor" -H "X-Webhook-Token: $WEBHOOK_TOKEN"
```

Set `PARTNER_WEBHOOK_URL` to send each finished case to another system. To use Gemini or
Vertex AI, change `MODEL_NAME` and the credentials in `.env` (see `.env.example`).

Checks: `pytest`, `ruff check .` and `mypy`. The tests use no network and no real model.

## Known limits

- **Not deployed.** The `Dockerfile` follows what Cloud Run expects (port from `PORT`, no root),
  but the image was never built or published. It would need PostgreSQL, a hosted model and the
  tokens in Secret Manager.
- **Gemini, Vertex AI and PostgreSQL were never tested here.** The code only has the switches.
- The webhook answers only after the model does. Under real load, accept the message at once, put
  it in a queue and send the reply through the platform's API.
- A failed handoff is logged but not sent again. An outbox table would fix it.
- One token protects both the chat webhook and the list of cases. Real use needs separate ones.
- Masking covers CPF, phone and e-mail. Names and addresses are not detected; the agent is told
  not to ask for them.
- The reply check looks for known phrases, so an unusual wording may escape it.
- The documents are a starting list I wrote, and the labor deadline ignores the notice period.
  Both need a lawyer's review.
- The payload is generic. Each platform (ChatGuru, Typebot) needs a small adapter.
