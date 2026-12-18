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
from legal_intake_chatbot.infrastructure.sql_database import create_tables
from legal_intake_chatbot.infrastructure.sql_repositories import SqlCaseRepository
from legal_intake_chatbot.main import build_intake_agent

EXAMPLES_FILE = Path(__file__).parent / "triage_examples.json"


def read_examples() -> list[TriageExample]:
    return [
        TriageExample(**{**example, "messages": tuple(example["messages"])})
        for example in json.loads(EXAMPLES_FILE.read_text(encoding="utf-8"))
    ]


async def run_example(example: TriageExample, model_name: str) -> TriageOutcome:
    engine = create_async_engine("sqlite+aiosqlite://")
    await create_tables(engine)
    agent = build_intake_agent(model_name, engine)
    replies: list[str] = []
    for message in example.messages:
        try:
            replies.append(await agent.reply_to(example.name, message))
        except AgentUnavailableError as error:
            replies.append(f"[{error}]")
    saved_case = await SqlCaseRepository(engine).find(example.name)
    await engine.dispose()
    return TriageOutcome(saved_case.category if saved_case else None, tuple(replies))


async def run_eval(model_name: str) -> None:
    examples = read_examples()
    right_examples = 0
    for example in examples:
        outcome = await run_example(example, model_name)
        mistakes = mistakes_in(example, outcome)
        right_examples += not mistakes
        print(f"{'FAIL' if mistakes else 'ok':4} {example.name} {'; '.join(mistakes)}", flush=True)
        if mistakes:
            print(f"     last reply: {outcome.replies[-1]}", flush=True)
    print(f"{right_examples}/{len(examples)} right with {model_name}")


def main() -> None:
    load_dotenv()
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="ollama_chat/qwen2.5:7b")
    asyncio.run(run_eval(parser.parse_args().model))


if __name__ == "__main__":
    main()
