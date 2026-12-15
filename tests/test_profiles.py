from pathlib import Path

import pytest
from pydantic import ValidationError

from job_scout.models import Salary
from job_scout.profiles import Profile, load_profile, matches
from tests.factories import make_job

EXAMPLE = Path(__file__).parent.parent / "profiles" / "example.yaml"


def profile(**overrides) -> Profile:
    data = {"name": "t", "telegram_chat_id": "1", "location": {"cities": ["Praha", "Prague"]}}
    data.update(overrides)
    return Profile.model_validate(data)


def test_example_profile_is_valid() -> None:
    assert load_profile(EXAMPLE).name == "example"


def test_typo_in_profile_is_an_error() -> None:
    with pytest.raises(ValidationError):
        profile(locaton={"cities": []})


def test_location() -> None:
    p = profile()
    assert matches(p, make_job(location="Praha, Česko"))
    assert matches(p, make_job(location="Prague, Czechia"))
    assert not matches(p, make_job(location="Brno, Česko"))
    assert matches(p, make_job(location="Berlin", remote=True))
    assert not matches(
        profile(location={"cities": ["Praha"], "remote_ok": False}),
        make_job(location="Berlin", remote=True),
    )


def test_keywords() -> None:
    p = profile(keywords={"include": ["python"], "exclude": ["senior"]})
    assert matches(p, make_job(title="Backend dev", text="Python, Django"))
    assert not matches(p, make_job(title="Backend dev", text="Java"))
    assert not matches(p, make_job(title="Senior Python dev"))


def test_salary() -> None:
    p = profile(min_salary={"amount": 70000, "currency": "CZK"})
    assert not matches(p, make_job(salary=Salary(min=40000, max=60000, currency="CZK")))
    assert matches(p, make_job(salary=Salary(min=60000, max=90000, currency="CZK")))
    assert matches(p, make_job(salary=None))  # unknown salary → let it through
    assert matches(p, make_job(salary=Salary(min=10, max=20, currency="EUR", period="hour")))
