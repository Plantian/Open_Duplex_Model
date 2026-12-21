from __future__ import annotations

import asyncio
import time
from uuid import uuid4

from .harness import ActionPlan, BingAdapter

CANCEL = {"取消", "停止", "停"}


def control_preview(text: str) -> bool:
    value = text.strip().lower()
    return bool(value) and any(word.startswith(value) for word in CANCEL)


class Session:
    def __init__(self, model, browser, emit, debounce_ms: int = 100):
        self.model, self.browser, self.emit = model, browser, emit
        self.adapter = BingAdapter(browser)
        self.task_id = uuid4().hex
        self.plan = None
        self.last_executed_revision = 0
        self.debounce_ms = debounce_ms
        self.revision = 0
        self.prepared_revision = 0
        self.text = ""
        self.query = None
        self.sealed = False
        self.closed = False
        self.worker = None
        self.committer = None
        self.changed = asyncio.Event()
        self.flush = asyncio.Event()
        self.started = 0.0

    async def event(self, kind: str, **fields):
        await self.emit({"kind": kind, "revision": self.revision, **fields})

    async def receive(self, event: dict):
        kind, text = event.get("kind"), event.get("text", "")
        if not isinstance(text, str) or len(text) > 400:
            raise ValueError("input text must be at most 400 characters")
        if kind == "cancel" or (kind == "message" and text.strip().lower() in CANCEL):
            await self.cancel()
            return
        if kind not in {"input", "message"}:
            raise ValueError("unknown input event")
        if kind == "input" and control_preview(text):
            return
        if text == self.text and kind == "message":
            self.sealed = True
            self.flush.set()
            await self.event("message_received")
            self.start_execution()
            return
        if self.committer and not self.committer.done():
            self.committer.cancel()
        if self.worker and not self.worker.done():
            self.worker.cancel()
        self.revision += 1
        self.text = text
        self.query = None
        self.plan = None
        self.prepared_revision = 0
        self.sealed = kind == "message"
        self.started = time.perf_counter()
        self.flush.clear()
        self.changed.set()
        await self.event("input_received", text=text, client_seq=event.get("seq"))
        self.worker = asyncio.create_task(self.prepare(self.revision, text))
        if kind == "message":
            self.start_execution()

    def start_execution(self):
        if self.last_executed_revision == self.revision:
            return
        if self.committer is None or self.committer.done():
            self.committer = asyncio.create_task(self.confirm(self.revision))

    async def prepare(self, revision: int, text: str):
        current = lambda: not self.closed and self.revision == revision
        try:
            if not self.sealed:
                try:
                    await asyncio.wait_for(self.flush.wait(), timeout=self.debounce_ms / 1000)
                except TimeoutError:
                    pass
            if not current():
                return
            model_started = time.perf_counter()
            await self.event("model_started")
            draft = await self.model.extract(text)
            model_ms = (time.perf_counter() - model_started) * 1000
            if not current():
                return
            if draft.query is None:
                await self.event("no_search_intent", model_ms=model_ms, backend=draft.backend)
                return
            await self.event("prefill_started", query=draft.query, model_ms=model_ms, backend=draft.backend)
            plan = ActionPlan(self.task_id, revision, self.adapter.name, "search", draft.query)
            browser_ms = await self.adapter.prepare(plan, current)
            if not current() or browser_ms is None:
                return
            self.query = draft.query
            self.plan = plan
            self.prepared_revision = revision
            self.changed.set()
            await self.event("prefilled", query=draft.query, model_ms=model_ms,
                             browser_ms=browser_ms, server_ms=(time.perf_counter() - self.started) * 1000,
                             backend=draft.backend)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if current():
                await self.event("error", reason=str(exc)[:400])
        finally:
            if current():
                self.changed.set()

    async def confirm(self, revision: int):
        current = lambda: not self.closed and self.revision == revision
        started = time.perf_counter()
        try:
            await self.event("execution_requested")
            async with asyncio.timeout(15):
                while current() and self.prepared_revision != revision:
                    self.changed.clear()
                    if self.worker is None or self.worker.done():
                        await self.event("confirmation_refused", reason="当前请求没有可提交的搜索内容")
                        return
                    await self.changed.wait()
                if not current():
                    return
                url = await self.adapter.execute(self.plan, current)
                if url is not None and current():
                    self.sealed = False
                    self.last_executed_revision = revision
                    await self.event("submitted", query=self.query, url=url,
                                     confirm_ms=(time.perf_counter() - started) * 1000)
                    if hasattr(self.adapter, "observe"):
                        try:
                            evidence = await self.adapter.observe()
                            if current():
                                await self.event("search_results_observed", query=self.query, **evidence)
                        except Exception as exc:
                            if current():
                                await self.event("search_results_unavailable", reason=str(exc)[:300])
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if current():
                await self.event("error", reason=str(exc)[:400])

    async def cancel(self):
        self.revision += 1
        revision = self.revision
        self.query = None
        self.plan = None
        self.text = ""
        self.sealed = False
        self.prepared_revision = 0
        for task in [self.worker, self.committer]:
            if task and not task.done():
                task.cancel()
        self.changed.set()
        self.flush.set()
        await self.event("cancelled")
        self.worker = asyncio.create_task(self.adapter.reset(lambda: self.revision == revision))

    async def close(self):
        self.closed = True
        for task in [self.worker, self.committer]:
            if task and not task.done():
                task.cancel()
        await asyncio.gather(*(t for t in [self.worker, self.committer] if t), return_exceptions=True)
