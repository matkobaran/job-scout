from datetime import UTC, datetime
from typing import Any

from job_scout.models import Job


def make_job(**overrides: Any) -> Job:
    data: dict[str, Any] = {
        "id": "test:1",
        "source": "test",
        "title": "Python Developer",
        "company": "ACME s.r.o.",
        "location": "Praha, Česko",
        "url": "https://example.com/jobs/1",
        "text": "We use Python and PostgreSQL.",
        "published_at": datetime(2026, 12, 1, 9, 0, tzinfo=UTC),
    }
    data.update(overrides)
    return Job(**data)
