import asyncio

import httpx

from job_scout.http import make_client
from job_scout.sources import startupjobs


def test_startupjobs_sitemap_newest_first(fixture_text) -> None:
    offers = startupjobs.parse_sitemap(fixture_text("startupjobs_sitemap.xml"))
    assert [oid for oid, _ in offers] == ["34453", "34452", "21324"]
    assert offers[-1][1].startswith("https://www.startupjobs.cz/nabidka/21324/")


def test_startupjobs_offer_from_json_ld(fixture_text) -> None:
    url = "https://www.startupjobs.cz/nabidka/21324/key-account-manager-ka-software-vyvoj"
    job = startupjobs.parse_offer(fixture_text("startupjobs_offer.html"), "21324", url)
    assert job is not None
    assert job.id == "startupjobs:21324"
    assert job.company == "Zentity a.s."
    assert job.location == "Praha, Česko"
    assert job.salary is not None
    assert (job.salary.min, job.salary.max, job.salary.currency) == (80000, 150000, "CZK")
    assert job.salary.period == "month"
    assert "Key Account" in job.title


def test_startupjobs_offer_without_json_ld_is_skipped() -> None:
    assert startupjobs.parse_offer("<html></html>", "1", "https://x.cz/nabidka/1/a") is None


def test_startupjobs_fetch_only_requests_unknown_offers(fixture_text) -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(request.url.path)
        if request.url.path.endswith("offers.xml"):
            return httpx.Response(200, text=fixture_text("startupjobs_sitemap.xml"))
        if "/nabidka/34452/" in request.url.path:
            return httpx.Response(404)
        return httpx.Response(200, text=fixture_text("startupjobs_offer.html"))

    async def go():
        async with make_client(transport=httpx.MockTransport(handler)) as client:
            return await startupjobs.fetch(client, known_ids={"startupjobs:34453"}, delay=0)

    jobs = asyncio.run(go())
    offer_requests = [p for p in requested if "/nabidka/" in p]
    assert len(offer_requests) == 2  # 34453 was known → not requested
    assert len(jobs) == 1  # 34452 returned 404 → skipped


def test_startupjobs_one_broken_offer_does_not_lose_the_rest(fixture_text) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("offers.xml"):
            return httpx.Response(200, text=fixture_text("startupjobs_sitemap.xml"))
        if "/nabidka/34453/" in request.url.path:
            return httpx.Response(500)
        if "/nabidka/34452/" in request.url.path:
            return httpx.Response(200, text='<script type="application/ld+json">{bad json</script>')
        return httpx.Response(200, text=fixture_text("startupjobs_offer.html"))

    async def go():
        async with make_client(transport=httpx.MockTransport(handler)) as client:
            return await startupjobs.fetch(client, known_ids=set(), delay=0)

    assert [j.id for j in asyncio.run(go())] == ["startupjobs:21324"]
