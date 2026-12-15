"""One place that builds the HTTP client, so every request is polite and identifiable."""

import httpx

from job_scout import __version__

USER_AGENT = (
    f"job-scout/{__version__} (personal job-search tool; +https://github.com/matkobaran/job-scout)"
)


def make_client(**kwargs: object) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        timeout=httpx.Timeout(20.0),
        follow_redirects=True,
        **kwargs,  # type: ignore[arg-type]  # tests pass transport=httpx.MockTransport(...)
    )
