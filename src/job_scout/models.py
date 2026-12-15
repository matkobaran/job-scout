"""The one shape every job offer gets, whatever source it came from."""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, HttpUrl

SalaryPeriod = Literal["hour", "month", "year"]


class Salary(BaseModel):
    min: float | None = None
    max: float | None = None
    currency: str  # ISO 4217, e.g. "CZK", "EUR"
    period: SalaryPeriod = "month"

    def __str__(self) -> str:
        if self.min is not None and self.max is not None and self.min != self.max:
            amount = f"{self.min:,.0f} – {self.max:,.0f}"
        else:
            amount = f"{self.min if self.min is not None else self.max:,.0f}"
        return f"{amount.replace(',', ' ')} {self.currency} / {self.period}"


class Job(BaseModel):
    # "<source>:<id inside that source>" — stable across fetches and unique across sources,
    # so it can be the primary key for deduplication.
    id: str = Field(pattern=r"^[a-z0-9_]+:.+$")
    source: str
    title: str = Field(min_length=1)
    company: str
    location: str = ""
    remote: bool | None = None  # None = the source doesn't say
    salary: Salary | None = None
    url: HttpUrl
    text: str = ""  # plain-text description (HTML stripped)
    tags: list[str] = []
    published_at: AwareDatetime  # timezone required: naive datetimes are rejected
