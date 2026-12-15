"""Source adapters. Each module has NAME and `async fetch(client, known_ids) -> list[Job]`.

`known_ids` lets expensive sources (one request per offer) skip offers already in the DB.
"""

from collections.abc import Awaitable, Callable

import httpx

from job_scout.models import Job
from job_scout.sources import startupjobs

Fetcher = Callable[[httpx.AsyncClient, set[str]], Awaitable[list[Job]]]

SOURCES: dict[str, Fetcher] = {
    startupjobs.NAME: startupjobs.fetch,
}
