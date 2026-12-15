from datetime import datetime

import pytest
from pydantic import ValidationError

from job_scout.models import Salary
from tests.factories import make_job


def test_valid_job_converts_types() -> None:
    job = make_job(published_at="2026-12-01T09:00:00Z")
    assert isinstance(job.published_at, datetime)
    assert job.published_at.tzinfo is not None
    assert job.salary is None


def test_naive_datetime_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_job(published_at=datetime(2026, 12, 1, 9, 0))


@pytest.mark.parametrize(
    "field,value", [("url", "not a url"), ("title", ""), ("id", "no-source-prefix")]
)
def test_invalid_fields_are_rejected(field: str, value: str) -> None:
    with pytest.raises(ValidationError):
        make_job(**{field: value})


def test_job_roundtrips_through_json() -> None:
    job = make_job(salary=Salary(min=60000, max=90000, currency="CZK"))
    assert type(job).model_validate_json(job.model_dump_json()) == job


def test_salary_str() -> None:
    assert str(Salary(min=60000, max=90000, currency="CZK")) == "60 000 – 90 000 CZK / month"
    assert str(Salary(min=500, currency="CZK", period="hour")) == "500 CZK / hour"
