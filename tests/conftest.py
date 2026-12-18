from datetime import UTC, datetime

import pytest

CURRENT_TIME = datetime(2026, 12, 18, 15, 0, tzinfo=UTC)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
