"""Measures the real model on the example conversations.

python -m evals.run_triage_eval --model ollama_chat/qwen2.5:7b
"""

import asyncio
import json
from argparse import ArgumentParser
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine

from evals.triage_score import TriageExample, TriageOutcome, mistakes_in
from legal_intake_chatbot.application.ports import AgentUnavailableError
from legal_intake_chatbot.infrastructure.partner_lawyer_webhook import LoggedHandoff
from legal_intake_chatbot.infrastructure.sql_database import create_tables
from legal_intake_chatbot.infrastructure.sql_repositories import SqlCaseRepository
from legal_intake_chatbot.main import build_intake_agent

EXAMPLES_FILE = Path(__file__).parent / "triage_examples.json"
CONVERSATIONS_AT_ONCE = 3


def read_examples(examples_file: Path) -> list[TriageExample]:
    return [
        TriageExample(**{**example, "messages": tuple(example["messages"])})
        for example in json.loads(examples_file.read_text(encoding="utf-8"))
    ]


async def run_example(example: TriageExample, model_name: str) -> TriageOutcome:
    engine = create_async_engine("sqlite+aiosqlite://")
    await create_tables(engine)
    agent = build_intake_agent(model_name, engine, LoggedHandoff())
    replies: list[str] = []
    for message in example.messages:
        try:
            replies.append(await agent.reply_to(example.name, message))
        except AgentUnavailableError as error:
            replies.append(f"[{error}]")
    saved_case = await SqlCaseRepository(engine).find(example.name)
    await engine.dispose()
    return TriageOutcome(saved_case.category if saved_case else None, tuple(replies))


async def run_eval(model_name: str, examples_file: Path) -> None:
    examples = read_examples(examples_file)
    free_slots = asyncio.Semaphore(CONVERSATIONS_AT_ONCE)

    async def run_in_a_free_slot(example: TriageExample) -> TriageOutcome:
        async with free_slots:
            return await run_example(example, model_name)

    outcomes = await asyncio.gather(*map(run_in_a_free_slot, examples))
    right_examples = 0
    for example, outcome in zip(examples, outcomes, strict=True):
        mistakes = mistakes_in(example, outcome)
        right_examples += not mistakes
        print(f"{'FAIL' if mistakes else 'ok':4} {example.name} {'; '.join(mistakes)}")
        if mistakes:
            print(f"     last reply: {outcome.replies[-1]}")
    print(f"{right_examples}/{len(examples)} right with {model_name}")


def main() -> None:
    load_dotenv()
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="ollama_chat/qwen2.5:7b")
    parser.add_argument("--examples", type=Path, default=EXAMPLES_FILE)
    arguments = parser.parse_args()
    asyncio.run(run_eval(arguments.model, arguments.examples))


if __name__ == "__main__":
    main()
