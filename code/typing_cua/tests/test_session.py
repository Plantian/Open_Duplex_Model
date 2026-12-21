import asyncio

import pytest

from typing_cua.model import Draft, parse_draft
from typing_cua.session import Session


class Desktop:
    def __init__(self):
        self.value = None
        self.submissions = []

    async def prefill(self, query, revision, current):
        if current():
            self.value = query
            return 1

    async def submit(self, query, revision, current):
        if current():
            self.submissions.append(query)
            return "https://example.test/search"

    async def reset(self, current):
        if current():
            self.value = None


async def setup(model):
    browser, events = Desktop(), []

    async def emit(event):
        events.append(event)

    return Session(model, browser, emit, debounce_ms=0), browser, events


@pytest.mark.asyncio
async def test_enter_waits_for_the_final_model_result_and_only_submits_once():
    release = asyncio.Event()

    class Model:
        async def extract(self, text):
            await release.wait()
            return Draft(text, "delayed-test")

    session, browser, events = await setup(Model())
    await session.receive({"kind": "message", "text": "北京天气"})
    await asyncio.sleep(.01)
    assert browser.submissions == []
    release.set()
    await session.worker
    await session.committer
    assert browser.submissions == ["北京天气"]
    await session.receive({"kind": "message", "text": "北京天气"})
    assert browser.submissions == ["北京天气"]
    await session.close()


@pytest.mark.asyncio
async def test_old_model_response_is_ignored_even_if_it_ignores_cancellation():
    old_started, old_release = asyncio.Event(), asyncio.Event()

    class Model:
        async def extract(self, text):
            if text == "旧内容":
                old_started.set()
                try:
                    await old_release.wait()
                except asyncio.CancelledError:
                    await old_release.wait()
            return Draft(text, "stale-test")

    session, browser, _ = await setup(Model())
    await session.receive({"kind": "input", "text": "旧内容"})
    old_worker = session.worker
    await old_started.wait()
    await session.receive({"kind": "message", "text": "新内容"})
    await session.worker
    old_release.set()
    await old_worker
    assert browser.value == "新内容"
    await session.close()


@pytest.mark.asyncio
async def test_typing_does_not_submit_and_cancel_revokes_enter_request():
    release = asyncio.Event()

    class Model:
        async def extract(self, text):
            await release.wait()
            return Draft(text, "test")

    session, browser, _ = await setup(Model())
    await session.receive({"kind": "input", "text": "搜索测试"})
    revision = session.revision
    assert session.revision == revision and not browser.submissions
    await session.receive({"kind": "message", "text": "搜索测试"})
    await session.receive({"kind": "cancel"})
    release.set()
    await asyncio.sleep(.01)
    assert not browser.submissions
    await session.close()


@pytest.mark.asyncio
async def test_prepared_input_executes_on_single_enter():
    class Model:
        async def extract(self, text):
            return Draft(text, "test")

    session, browser, _ = await setup(Model())
    await session.receive({"kind": "input", "text": "测试查询"})
    await session.worker
    assert browser.value == "测试查询" and not browser.submissions
    await session.receive({"kind": "message", "text": "测试查询"})
    await session.committer
    assert browser.submissions == ["测试查询"]
    await session.close()


def test_model_cannot_invent_future_query_or_extra_action_fields():
    with pytest.raises(ValueError):
        parse_draft('{"query":"北京天气明天"}', "搜索北京天气", "test")
    with pytest.raises(ValueError):
        parse_draft('{"query":"北京天气","submit":true}', "搜索北京天气", "test")
