import asyncio
import json

import httpx
import pytest

from job_scout import telegram
from job_scout.http import make_client
from tests.factories import make_job


def test_format_escapes_untrusted_text() -> None:
    msg = telegram.format_job(make_job(title="<script>x</script> & co"))
    assert "<script>" not in msg
    assert "&lt;script&gt;" in msg


def run_with(handler, coro_fn):
    async def go():
        async with make_client(transport=httpx.MockTransport(handler)) as client:
            return await coro_fn(client)

    return asyncio.run(go())


def test_notify_sends_html_message() -> None:
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append((request.url.path, json.loads(request.content)))
        return httpx.Response(200, json={"ok": True, "result": {}})

    run_with(handler, lambda c: telegram.notify(c, "TOKEN", "42", make_job()))
    path, body = sent[0]
    assert path == "/botTOKEN/sendMessage"
    assert body["chat_id"] == "42" and body["parse_mode"] == "HTML"


def test_retries_once_on_rate_limit(monkeypatch) -> None:
    async def no_sleep(_):
        return None

    monkeypatch.setattr(telegram.asyncio, "sleep", no_sleep)
    responses = [
        httpx.Response(
            429, json={"ok": False, "error_code": 429, "parameters": {"retry_after": 1}}
        ),
        httpx.Response(200, json={"ok": True, "result": {}}),
    ]
    run_with(lambda r: responses.pop(0), lambda c: telegram.notify(c, "T", "1", make_job()))
    assert responses == []


def test_error_does_not_leak_token() -> None:
    def handler(request):
        return httpx.Response(401, json={"ok": False, "error_code": 401, "description": "nope"})

    with pytest.raises(telegram.TelegramError) as err:
        run_with(handler, lambda c: telegram.notify(c, "SECRET", "1", make_job()))
    assert "SECRET" not in str(err.value)
