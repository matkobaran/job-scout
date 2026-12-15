"""StartupJobs.cz — offers sitemap + schema.org JobPosting data on each offer page.

Why this way (checked 15. 12. 2026):
- www.startupjobs.cz/robots.txt allows everything except /admin; the candidate terms don't
  forbid automated reading.
- back.startupjobs.cz (their internal JSON API) has `Disallow: /` → we don't touch it.
- The sitemap is published *for* crawlers, and every offer page carries a JSON-LD
  `JobPosting` block (the structured data Google for Jobs reads), so we never parse
  visual HTML.

Politeness: one sitemap request, then only offers we haven't seen yet, newest first,
capped per run, with a pause between requests.
"""

import asyncio
import json
import logging
import re
import xml.etree.ElementTree as ET
from typing import Any

import httpx

from job_scout.models import Job, Salary
from job_scout.text import html_to_text

log = logging.getLogger(__name__)

NAME = "startupjobs"
SITEMAP_URL = "https://www.startupjobs.cz/sitemap/offers.xml"

_SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
_OFFER_ID = re.compile(r"/nabidka/(\d+)/")
_JSON_LD = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE
)
_PERIODS = {"HOUR": "hour", "MONTH": "month", "YEAR": "year"}


def parse_sitemap(xml: str) -> list[tuple[str, str]]:
    """Return (offer_id, url) pairs, newest (highest id) first."""
    root = ET.fromstring(xml)
    offers = []
    for loc in root.iterfind("sm:url/sm:loc", _SITEMAP_NS):
        url = (loc.text or "").strip()
        if match := _OFFER_ID.search(url):
            offers.append((match.group(1), url))
    return sorted(offers, key=lambda o: int(o[0]), reverse=True)


def _find_job_posting(html: str) -> dict[str, Any] | None:
    for block in _JSON_LD.findall(html):
        data = json.loads(block)
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes:
            if isinstance(node, dict) and node.get("@type") == "JobPosting":
                return node
    return None


def _first(value: Any) -> Any:
    return value[0] if isinstance(value, list) and value else value


def _salary(posting: dict[str, Any]) -> Salary | None:
    base = posting.get("baseSalary")
    if not isinstance(base, dict) or not base.get("currency"):
        return None
    value = base.get("value") or {}
    return Salary(
        min=value.get("minValue", value.get("value")),
        max=value.get("maxValue", value.get("value")),
        currency=base["currency"],
        period=_PERIODS.get(str(value.get("unitText", "")).upper(), "month"),
    )


def parse_offer(html: str, offer_id: str, url: str) -> Job | None:
    posting = _find_job_posting(html)
    if posting is None:
        return None
    address = (_first(posting.get("jobLocation")) or {}).get("address") or {}
    location = ", ".join(
        part for part in (address.get("addressLocality"), address.get("addressCountry")) if part
    )
    employment = posting.get("employmentType") or []
    return Job(
        id=f"{NAME}:{offer_id}",
        source=NAME,
        title=posting["title"],
        company=(posting.get("hiringOrganization") or {}).get("name", ""),
        location=location,
        remote=posting.get("jobLocationType") == "TELECOMMUTE" or None,
        salary=_salary(posting),
        url=posting.get("url") or url,
        text=html_to_text(posting.get("description") or ""),
        tags=[*(employment if isinstance(employment, list) else [employment])],
        published_at=posting["datePosted"],
    )


async def fetch(
    client: httpx.AsyncClient,
    known_ids: set[str],
    max_new: int = 40,
    delay: float = 1.0,
) -> list[Job]:
    response = await client.get(SITEMAP_URL)
    response.raise_for_status()
    new = [
        (oid, url) for oid, url in parse_sitemap(response.text) if f"{NAME}:{oid}" not in known_ids
    ]

    jobs: list[Job] = []
    for i, (offer_id, url) in enumerate(new[:max_new]):
        if i:
            await asyncio.sleep(delay)
        try:
            page = await client.get(url)
            if page.status_code == 404:  # offer removed between sitemap and now
                continue
            page.raise_for_status()
            job = parse_offer(page.text, offer_id, url)
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            # One broken offer (network hiccup, odd JSON-LD) must not lose the others.
            # It stays unknown, so the next run tries it again.
            log.warning("startupjobs offer %s skipped: %s", offer_id, exc)
            continue
        if job:
            jobs.append(job)
    return jobs
