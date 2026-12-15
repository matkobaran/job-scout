"""Per-person profile (profiles/<name>.yaml) and the cheap, non-LLM prefilter."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from job_scout.models import Job, SalaryPeriod


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a typo in YAML is an error, not silently ignored


class Location(_Strict):
    cities: list[str] = []  # empty = anywhere; list spelling variants: [Praha, Prague]
    remote_ok: bool = True


class Keywords(_Strict):
    include: list[str] = []  # empty = no keyword requirement
    exclude: list[str] = []  # matched against the title only


class MinSalary(_Strict):
    amount: float
    currency: str
    period: SalaryPeriod = "month"


class Profile(_Strict):
    name: str
    output_language: str = "en"
    location: Location = Location()
    keywords: Keywords = Keywords()
    min_salary: MinSalary | None = None
    cv_path: Path | None = None
    telegram_chat_id: str
    min_score: int = 7
    max_messages_per_run: int = 10


def load_profile(path: Path) -> Profile:
    return Profile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def load_profiles(directory: Path) -> list[Profile]:
    """All profiles except the committed example."""
    return [load_profile(p) for p in sorted(directory.glob("*.yaml")) if p.stem != "example"]


def _contains_any(haystack: str, needles: list[str]) -> bool:
    haystack = haystack.casefold()
    return any(n.casefold() in haystack for n in needles)


def matches(profile: Profile, job: Job) -> bool:
    """Cheap rules before any LLM call. When a job doesn't state something (no salary,
    no location), we let it through rather than drop a possibly good offer."""
    loc = profile.location
    in_city = not loc.cities or _contains_any(job.location, loc.cities)
    if not in_city and not (loc.remote_ok and job.remote):
        return False

    kw = profile.keywords
    if kw.include and not _contains_any(" ".join([job.title, job.text, *job.tags]), kw.include):
        return False
    if kw.exclude and _contains_any(job.title, kw.exclude):
        return False

    wanted, offered = profile.min_salary, job.salary
    if (
        wanted
        and offered
        and offered.currency == wanted.currency
        and offered.period == wanted.period
    ):
        top = offered.max if offered.max is not None else offered.min
        if top is not None and top < wanted.amount:
            return False
    return True
